"""rsolve loop (refinement 3, learn from every miss): branch and check.

  1. cpm.Model proposes the lines with the best upper-bound margin at round T (bound mode, learned fixes).
  2. Each line gets its cast order (model.order_line), the driver's basic attacks, and a legality check.
  3. Every proposal is run in the sim (seed 1, capped at T). Hits are compared one by one:
       sim hit > bound hit  -> a miss: raise that action's correction to cover it, log the cause, re-build
                               the CP (the bound must never be below the sim again);
       sim reflect > allowance -> raise the allowance.
     Lines the sim kills by T are re-run on 10 seeds. Lines that fail are cut from the CP.
  4. Stop when a line kills by T on every seed (found), or the CP has no line left that reaches 0 HP by T
     (no kill by T: proved only if the bound was never below the sim on any check, and every cut line was
     simmed), or the time runs out (open).
State (corrections, reflect allowance, miss log) is kept per boss in the cache folder, keyed by versions.
"""
import os, json, time, copy
import model, cpm, sim, prune, heur
from ortools.sat.python import cp_model

STATE_DIR = sim.CACHE


def state_file(boss):
    v = sim.versions()
    return f"{STATE_DIR}/state_{boss}_{v['engine']}_{v['harness']}_{v['data']}.json"


def load_state(boss):
    f = state_file(boss)
    if os.path.exists(f):
        return json.load(open(f))
    return dict(corr={}, reflect=model.BOSS[boss]['reflect'], misses=[], checks=0, worst_over=None, worst_under=None)


def save_state(boss, st):
    json.dump(st, open(state_file(boss), 'w'), indent=1)


def compare(boss, st, ln, simres, log):
    """per-hit compare of the sim with bound (same order); returns True if the model had to change"""
    G = model.make(boss, 'bound', st['corr'])
    G.reflect = 0
    G.half = 10 ** 9 - (G.hp - G.half); G.hp = 10 ** 9     # no early kill: every hit gets compared
    # compare at the sim's heal timing: the bound's own HP runs ahead of the sim, so it can heal a round early
    # and put a heal wall on hits the sim made before he healed
    sh = [r for r, a in simres.get('cmd', []) if 'Heal' in str(a)]
    b = G.run(ln, order='given', heal_at=(min(sh) if sh else 0))
    bh = {}
    for x in b['log']:
        if len(x) == 4:
            bh[(x[0], x[1])] = bh.get((x[0], x[1]), 0) + x[2] + x[3]
    changed = False
    st['checks'] += 1
    for r, n, h, ab in simres['hits']:
        if not h or r > len(ln):
            continue
        s = h + ab
        m = bh.get((r, n))
        if not m:
            if r <= len(ln):
                st['misses'].append(dict(kind='unmodelled hit', round=r, action=n, sim=s, line=ln))
                log(f'   miss: R{r} {n} sim {s:.0f}, model has no hit')
            continue
        ratio = s / m
        if st['worst_under'] is None or ratio > st['worst_under'][0]:
            st['worst_under'] = [ratio, r, n]
        if st['worst_over'] is None or ratio < st['worst_over'][0]:
            st['worst_over'] = [ratio, r, n]
        if ratio > 1.0:
            f = st['corr'].get(n, 1.0) * ratio * 1.003
            st['corr'][n] = f
            st['misses'].append(dict(kind='under-guess', round=r, action=n, sim=s, bound=m, ratio=ratio,
                                     new_corr=f, line=ln))
            log(f'   miss: R{r} {n} sim {s:.0f} above bound {m:.0f} (x{ratio:.4f}); correction now x{f:.4f}')
            changed = True
    for r, v in simres['reflect'].items():
        if v > st['reflect']:
            st['misses'].append(dict(kind='reflect', round=int(r), sim=v, allowance=st['reflect']))
            log(f'   miss: reflect R{r} {v:.0f} above allowance {st["reflect"]}; raised')
            st['reflect'] = int(v * 1.25) + 1
            changed = True
    return changed


def check_lines(boss, T, st, lines, seeds_final, log):
    """order, legality, sim (seed 1 capped at T), per-hit compare, then 10 seeds for sim winners.
    Returns (found or None, list of failed lines to cut)."""
    R = model.make(boss, 'realistic', st['corr'])
    ordered, tried = {}, []
    for lab, ln in lines.items():
        ol = model.order_line(R, ln)
        errs = R.check(ol)
        if errs:
            log(f'   cut (illegal {errs}): {ol}')
            tried.append(ln)
            continue
        ordered[lab] = ol
    if not ordered:
        return None, tried
    res = sim.run(boss, ordered, seeds=1, maxR=T)
    winners = []
    for lab, ol in ordered.items():
        d = res[lab]
        real = R.run(ol, order='given')
        sd = d["seeds"][0]
        dead = sd[4] is not None and sd[4] <= 0
        log(f'   {lab}: sim kill {d["kill"]} (his HP {sd[3]}{", player died R%s" % sd[2] if dead else ""}), model kill {real["win"]}: {ol}')
        if dead:
            st.setdefault('deaths', []).append(dict(round=sd[2], line=ol))
        if compare(boss, st, ol, d, log):
            log('   model changed (a miss was fixed)')
        if d['kill'] and d['kill'] <= T:
            winners.append(lab)
        else:
            tried.append(ol)
    save_state(boss, st)
    found = None
    if winners:
        res10 = sim.run(boss, {w: ordered[w] for w in winners}, seeds=seeds_final, maxR=T)
        for w in winners:
            wins = sum(1 for x in res10[w]['seeds'] if x[3] is not None and x[3] <= 0)
            log(f'   {w}: {wins}/{seeds_final} seeds kill by R{T}')
            if wins == seeds_final and not found:
                found = dict(line=ordered[w], seeds=res10[w]['seeds'], label=w)
            elif wins < seeds_final:
                tried.append(ordered[w])
    return found, tried


def solve(boss, T, n=6, time_limit=120, workers=4, hints=(), forbid=(), allowed=None, prune_k=3,
          max_rounds_of_learning=8, seeds_final=10, budget=3600, log=print, starter_iters=1000000, n_starters=4,
          starts=(), guide=0.5):
    t0 = time.time()
    st = load_state(boss)
    tried = []              # ordered lines simmed and failed (cut)
    found = None
    status = 'open'
    hints = list(hints)
    if n_starters:
        G0 = model.make(boss, 'bound', st['corr'])
        names = list(prune.prune(G0, prune_k, keep={'Clear'}).keys()) if prune_k else list(G0.A)
        if allowed is not None:
            names = [x for x in names if x in allowed]
        log(f'[{boss} T={T}] starters: {n_starters} annealing runs over {len(names)} actions')
        # fast stage: each starter stops as soon as its line reaches the kill with 3% to spare; the sim checks them.
        # If none kills in the sim, the full-length stage runs. Either way the CP after it is the complete check.
        hp = model.make(boss, 'realistic').hp
        sts = heur.starters(boss, T, names, n=n_starters, iters=starter_iters, forbid=forbid, corr=st['corr'], log=log,
                            target=hp * 1.03, starts=starts, guide=guide)
        found, st_tried = check_lines(boss, T, st, {f'f{i}': ln for i, (v, ln) in enumerate(sts) if v >= hp * 1.03},
                                      seeds_final, log) if any(v >= hp * 1.03 for v, _ in sts) else (None, [])
        tried += st_tried
        if not found and not all(v >= hp * 1.03 for v, _ in sts):
            pass   # some starters ran full length already and are in sts
        if not found:
            sts2 = heur.starters(boss, T, names, n=n_starters, iters=starter_iters, forbid=forbid, corr=st['corr'],
                                 log=log, starts=starts, guide=guide) if all(v >= hp * 1.03 for v, _ in sts) else []
            sts = sorted(sts + sts2, key=lambda x: -x[0])
            rest = {f's{i}': ln for i, (v, ln) in enumerate(sts) if ln not in st_tried}
            found, t3 = check_lines(boss, T, st, rest, seeds_final, log) if rest else (None, [])
            tried += t3
        if found:
            return dict(boss=boss, T=T, status='found', found=found, tried=len(tried), state=st,
                        seconds=round(time.time() - t0), by='starter')
        hints += [ln for v, ln in sts[:1]]
    pk = prune_k
    for it in range(max_rounds_of_learning):
        if time.time() - t0 > budget:
            break
        G = model.make(boss, 'bound', st['corr'])
        if pk:
            keep = {nm for h in hints for r in h for nm in r} | {'basicAttack', 'Clear'}
            G.A = prune.prune(G, pk, keep=keep)
        kw = model.cp_kwargs(boss, st['corr'], G); kw['reflect'] = st['reflect']
        # bound runs up to ~1% above the sim on big hits (Dec 16 checks, opt 1.006); 97 leaves room for that
        kw['cross_slack'] = st.get('cross_slack', 97)
        M = cpm.Model(G, T, allowed=allowed, forbid=forbid, margin_frac=1.0, **kw)
        for ln in tried:
            on = [M.x[nm, r + 1] for r, acts in enumerate(ln) for nm in acts if (nm, r + 1) in M.x]
            if on:
                M.m.Add(sum(on) <= len(on) - 1)
        for h in hints:
            cpm.add_hint(M, h)
        log(f'[{boss} T={T} pass {it + 1}] pool {len(M.acts)} actions; solving (top {n}, {time_limit}s each)')
        props = M.solve_top(n=n, time_limit=time_limit, workers=workers)
        for p in props:
            if 'line' in p:
                log(f"   CP {p['status']}: bound margin {p['margin']:.0f} (best possible {p['bound']:.0f})")
        if props and props[0].get('status') == 'OPTIMAL' and props[0]['margin'] < 0:
            log(f'   CP proved: best bound margin at R{T} is {props[0]["margin"]:.0f} < 0')
            if pk:   # a pruned pool proves nothing about the actions it dropped: prove it again on the full pool
                log('   that was the pruned pool; checking the full pool before calling the wall')
                pk = 0
                continue
            status = 'no kill by T (model)'
            break
        lines = [p['line'] for p in props if 'line' in p and p['margin'] >= 0]
        if not lines:
            s = props[0]['status'] if props else 'none'
            log(f'   CP: no line reaches 0 HP by R{T} ({s})')
            if s == 'INFEASIBLE' and pk:
                log('   that was the pruned pool; checking the full pool before calling the wall')
                pk = 0
                continue
            status = 'no kill by T (model)' if s == 'INFEASIBLE' else f'no line found ({s})'
            break
        f2, t2 = check_lines(boss, T, st, {f'p{it}_{i}': ln for i, ln in enumerate(lines)}, seeds_final, log)
        tried += t2
        if f2:
            found = f2
            status = 'found'
            break
    return dict(boss=boss, T=T, status=status, found=found, tried=len(tried), state=st,
                seconds=round(time.time() - t0))
