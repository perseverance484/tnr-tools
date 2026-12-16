"""rsolve starter: the old search folded into the solver. Simulated annealing over whole lines, scored by the
realistic model (fight order chosen per round), gives the CP a good first line to start from (a hint).
It only seeds the CP; it proves nothing and its lines are still checked in the sim like any other.
"""
import random, math
import model


def dealt(G, line):
    """damage by the end of the line (no early stop), and the kill round"""
    hp, half = G.hp, G.half
    G.half = 10 ** 9 - (hp - half); G.hp = 10 ** 9
    try:
        res = G.run(line)
    finally:
        G.hp, G.half = hp, half
    tot, kill, need, healed = 0, None, hp, False
    by = {}
    for x in res['log']:
        if len(x) == 4:
            by[x[0]] = by.get(x[0], 0) + x[2] + x[3]
        elif x[1] == 'wound tick':
            by[x[0]] = by.get(x[0], 0) + x[2]
        elif x[1] == 'his heal':
            healed = True
    for r in sorted(by):
        tot += by[r]
    tot -= (G.heal if healed else 0)
    if getattr(G, 'boss', None) == 'kings':
        # the player has 5,050 HP: a line he dies in is worth nothing, however much it deals (survive.py; 500 HP margin: the estimate ran up to 360 high)
        import survive
        cur = survive.player_curve(G, res['line'], res)
        low = min(cur.values()) if cur else 0
        if low <= 500:
            tot -= 40000 + 10 * (500 - low)
    return tot


def anneal(G, T, actions, iters=20000, seed=1, start=None, forbid=(), target=None, guide=0.5):
    rnd = random.Random(seed)
    acts = [a for a in actions if a not in forbid and a != 'basicAttack']
    line = [list(r) for r in start][:T] if start else []
    line += [[] for _ in range(T - len(line))]
    line = [[a for a in r if a in acts] for r in line]
    if G.check(line):
        line = [[] for _ in range(T)]
    cur = dealt(G, line)
    best, bl = cur, [list(r) for r in line]
    # smart ordering: each (action, round) that has been part of a new best line gets weight; half of all
    # proposals draw from those weights, the other half stay uniform so nothing is ever ruled out.
    wt = [{a: 1.0 for a in acts} for _ in range(T)]

    def bump(ln):
        for rr, xs in enumerate(ln):
            for a in xs:
                if a in wt[rr]:
                    wt[rr][a] += 1.0

    def pick(rr):
        if guide and rnd.random() < guide:
            ks = list(wt[rr]); return rnd.choices(ks, weights=[wt[rr][k] for k in ks])[0]
        return rnd.choice(acts)
    bump(bl)
    for i in range(iters):
        t = 1.0 - i / iters
        temp = 8000 * t * t + 1
        cand = [list(r) for r in line]
        r = rnd.randrange(T)
        op = rnd.random()
        if op < 0.45 and cand[r]:
            cand[r][rnd.randrange(len(cand[r]))] = pick(r)
        elif op < 0.75:
            cand[r].append(pick(r))
        elif op < 0.9 and cand[r]:
            cand[r].pop(rnd.randrange(len(cand[r])))
        else:
            r2 = rnd.randrange(T)
            if cand[r]:
                cand[r2].append(cand[r].pop(rnd.randrange(len(cand[r]))))
        if any(len(set(x)) != len(x) for x in cand) or G.check(cand):
            continue
        v = dealt(G, cand)
        if v >= cur or rnd.random() < math.exp((v - cur) / temp):
            line, cur = cand, v
            if v > best:
                best, bl = v, [list(x) for x in cand]
                bump(bl)
                if target is not None and best >= target:
                    break     # good enough to send to the sim: stop early (the sim decides, the CP still proves)
    return best, bl


def _one(args):
    boss, T, names, iters, seed, forbid, corr, target, start, guide = args
    return anneal(model.make(boss, 'realistic', corr), T, names, iters=iters, seed=seed, forbid=forbid, target=target,
                  start=start, guide=guide)


def squeeze(line, T):
    """fit a longer known line into T rounds: drop empty rounds first, then fold the last rounds forward"""
    ln = [list(r) for r in line if r]
    while len(ln) > T:
        last = ln.pop()
        ln[-1] = ln[-1] + [a for a in last if a not in ln[-1]]
    return ln


def starters(boss, T, pool_names, n=4, iters=1000000, forbid=(), corr=None, log=print, procs=4, target=None,
             starts=(), guide=0.5):
    """n annealing runs in parallel (fixed seeds 1..n, so the same request gives the same starters).
    starts: known lines (e.g. the T+1 kill); runs 1..len(starts) begin from them, squeezed to T rounds."""
    from concurrent.futures import ProcessPoolExecutor
    st = [squeeze(x, T) for x in starts]
    jobs = [(boss, T, list(pool_names), iters, s + 1, tuple(forbid), corr, target,
             st[s] if s < len(st) else None, guide) for s in range(n)]
    with ProcessPoolExecutor(procs) as ex:
        out = list(ex.map(_one, jobs))
    hp = model.make(boss, 'realistic').hp
    for i, (v, ln) in enumerate(out):
        log(f'   starter {i + 1}: model damage by R{T} {v:.0f} of {hp}: {ln}')
    out.sort(key=lambda x: -x[0])
    return out
