"""rsolve copy of the solver thread's cpmodel.py, patched so the model never guesses below the sim:
K_scale, gear afterburn, our increasestat, elementaldamage in the player's elements, a reflect allowance,
per-action corrections learned from misses, and an optimism factor opt on every hit.

CP-SAT model of the paper fight (fight.py rules), for a fixed number of rounds T.

It lists lines that kill the War Commander by round T under the paper model.
Within a round it assumes the best order (potency, seals and afterburn
sources first), so the model is never worse than the evaluator; every line
it returns is re-scored by fight.Fight.run, which picks real orders.
"""
R1_WALK_AP = 80   # see the closeness note in the Model
import math
from ortools.sat.python import cp_model
from kit import HIT_TYPES

SCALE = 2000  # log units per 1.0


def lg(x):
    return int(round(SCALE * math.log(x)))


class Model:
    def __init__(self, F, T, allowed=None, forbid=(), force=(), swipe=None, margin_frac=0.0,
                 K_scale=1.0, gear_ab=0, player_elements=None, opt=1.006, reflect=0, stat_slope=0.75, corr=None,
                 guard=None, swipe2=None, movers=(), static_f=1.0, cross_slack=100):
        corr = corr or {}
        self.F, self.T = F, T
        m = self.m = cp_model.CpModel()
        A = [a for n, a in F.A.items() if (allowed is None or n in allowed) and n not in forbid]
        self.acts = A
        R = range(1, T + 1)
        x = self.x = {(a.name, r): m.NewBoolVar(f'x[{a.name},{r}]') for a in A for r in R}
        for n, r in force:
            m.Add(x[n, r] == 1)

        def win(a, tag, r0):
            return F.window(a, tag, r0)

        # ---- cooldowns
        for a in A:
            cd = max(1, a.cd)
            for r in R:
                m.Add(sum(x[a.name, k] for k in range(r, min(T, r + cd - 1) + 1)) <= 1)
        # ---- shared cooldown tags
        for tt, n in F.shared.items():
            group = [a for a in A if any(t.type == tt for t in a.tags)]
            if len(group) < 1:
                continue
            for r in R:
                m.Add(sum(x[a.name, k] for a in group for k in range(r, min(T, r + n - 1) + 1)) <= 1)
        # ---- jutsu slots
        used = {}
        for a in A:
            if a.is_jutsu:
                u = used[a.name] = m.NewBoolVar('u' + a.name)
                for r in R:
                    m.AddImplication(x[a.name, r], u)
        m.Add(sum(used.values()) <= F.max_jutsu)
        # his rule: only one forbidden jutsu at a time
        fb = [u for n, u in used.items() if getattr(F.A[n], 'jtype', '') == 'FORBIDDEN']
        if len(fb) > 1:
            m.Add(sum(fb) <= 1)
        # the game's other equip limits (caps.py, live read)
        import caps, model as _model
        inj = set(_model.injected_of(getattr(F, 'boss', None)))
        for k, lim in caps.LIMITS.items():
            us = [u for n, u in used.items() if n not in inj and k in caps.flags(n)]
            if len(us) > lim:
                m.Add(sum(us) <= lim)

        # ---- time dilation and AP
        dil_src = {}  # element -> list of actions giving dilation
        for a in A:
            for t in a.tags:
                if t.type == 'timedilation':
                    for e in t.elements:
                        dil_src.setdefault(e, []).append(a)
        for r in R:
            terms = []
            for a in A:
                cost = a.ap
                if a.is_jutsu and r > 1 and a.elem in dil_src:
                    srcs = dil_src[a.elem]
                    d = m.NewBoolVar('')
                    m.AddMaxEquality(d, [x[s.name, r - 1] for s in srcs])
                    y = m.NewBoolVar('')
                    m.AddMultiplicationEquality(y, [x[a.name, r], d])
                    terms.append(cost * x[a.name, r] - min(F.dil, cost) * y)
                else:
                    terms.append(cost * x[a.name, r])
            m.Add(sum(terms) <= F.ap)

        # ---- potency state (instant window, at most one source active by shared cd)
        pot_srcs = [a for a in A if any(t.type == 'increasepotency' for t in a.tags)]
        potA = {}
        for p in pot_srcs:
            tag = [t for t in p.tags if t.type == 'increasepotency'][0]
            for r in R:
                ks = [k for k in R if win(p, tag, k)[0] <= r <= win(p, tag, k)[1]]
                v = m.NewBoolVar('')
                m.Add(v == sum(x[p.name, k] for k in ks))
                potA[p.name, r] = v
        # variants: c[a,r,s] cast of a at r in potency state s
        self.c = c = {}
        for a in A:
            srcs = [p.name for p in pot_srcs if p.name != a.name and a.is_jutsu and
                    any(p.name in t.values and t.values[p.name] != t.values[None] for t in a.tags)]
            for r in R:
                zs = []
                for s in srcs:
                    z = m.NewBoolVar('')
                    m.AddMultiplicationEquality(z, [x[a.name, r], potA[s, r]])
                    c[a.name, r, s] = z
                    zs.append(z)
                plain = m.NewBoolVar('')
                m.Add(plain == x[a.name, r] - sum(zs))
                c[a.name, r, None] = plain
        self.variants = {a.name: [s for (n, r, s) in c if n == a.name and r == 1] for a in A}

        def val(a, t, s):
            return t.values.get(s, t.values[None]) if a.is_jutsu else t.values[None]

        # ---- seal indicator
        sealed = {}
        for r in R:
            ex = []
            for a in A:
                for t in a.tags:
                    if t.type == 'seal' and t.who == 'C':
                        for k in R:
                            s0, s1 = win(a, t, k)
                            if s0 <= r <= s1:
                                ex.append(x[a.name, k])
            v = m.NewBoolVar('')
            m.Add(v == sum(ex))
            sealed[r] = v

        # ---- afterburn percent per round (sum, capped)
        abp = {}
        for r in R:
            ex = []
            for a in A:
                for t in a.tags:
                    if t.type == 'afterburn' and t.who == 'C':
                        for k in R:
                            s0, s1 = win(a, t, k)
                            if s0 <= r <= s1:
                                for s in self.variants[a.name]:
                                    ex.append(int(round(val(a, t, s))) * c[a.name, k, s])
            tot = m.NewIntVar(0, 1000, '')
            m.Add(tot == sum(ex) + int(gear_ab))
            capv = m.NewIntVar(0, F.ab_cap, '')
            m.AddMinEquality(capv, [tot, F.ab_cap])
            abp[r] = capv

        # ---- crossing / heal
        cr = {k: m.NewBoolVar(f'cross{k}') for k in range(1, T)}
        m.Add(sum(cr.values()) <= 1)
        clear_acts = [a for a in A if any(t.type == 'clear' for t in a.tags)]
        hdr = {}
        for r in R:
            gs = []
            for k in range(1, T):
                if k + 1 <= r <= k + F.heal_rounds:
                    ac = sum(x[a.name, j] for a in clear_acts for j in range(k + 1, r + 1))
                    g = m.NewBoolVar('')
                    m.Add(g >= cr[k] - ac)
                    m.Add(g <= cr[k])
                    m.Add(g <= 1 - ac) if clear_acts else None
                    gs.append(g)
            v = m.NewBoolVar('')
            m.Add(v == sum(gs))
            hdr[r] = v

        # ---- swipe (optional): factor on hits in given rounds unless debuff prevent covers given rounds
        sw = {}
        if swipe:
            f, hit_rounds, need_rounds = swipe
            dp_acts = [(a, t) for a in A for t in a.tags if t.type == 'debuffprevent' and t.who == 'P']
            prot = []
            for r in need_rounds:
                ex = [x[a.name, k] for a, t in dp_acts for k in R if win(a, t, k)[0] <= r <= win(a, t, k)[1]]
                v = m.NewBoolVar('')
                m.Add(v == sum(ex)) if ex else m.Add(v == 0)
                prot.append(v)
            hitme = m.NewBoolVar('swipe_lands')
            for pv in prot:
                m.Add(hitme >= 1 - pv)
            m.Add(hitme <= sum(1 - pv for pv in prot)) if prot else None
            for r in hit_rounds:
                sw[r] = (hitme, lg(f))

        # ---- measured commander reactions (fight2): guard when R1 has no move, Swipe after his walk-in
        # guard=(formula factor, static factor, rounds); swipe2=(formula factor, close round, far round)
        far = None
        if guard or swipe2:
            # measured (Dec 16, sim cache): close after R1 if R1 has a move or spends 80 AP or less (model.r1_close)
            mv = [x[n, 1] for n in movers if (n, 1) in x]
            ap1 = sum(a.ap * x[a.name, 1] for a in A if (a.name, 1) in x and a.name not in ('basicAttack', 'move'))
            low = m.NewBoolVar('r1_low_ap')
            m.Add(ap1 <= R1_WALK_AP).OnlyEnforceIf(low)
            m.Add(ap1 >= R1_WALK_AP + 1).OnlyEnforceIf(low.Not())
            close = m.NewBoolVar('close')
            m.AddMaxEquality(close, mv + [low])
            far = m.NewBoolVar('far')
            m.Add(far == 1 - close)
        swv = {}
        if swipe2:
            sf, rc, rf = swipe2
            dp_acts = [(a, t) for a in A for t in a.tags if t.type == 'debuffprevent' and t.who == 'P']
            def prot_at(rr):
                ex = [x[a.name, k] for a, t in dp_acts for k in R if win(a, t, k)[0] <= rr <= win(a, t, k)[1]]
                v = m.NewBoolVar('')
                if ex:
                    m.AddMaxEquality(v, ex)
                else:
                    m.Add(v == 0)
                return v
            pc, pf = prot_at(rc), prot_at(rf)
            for r in R:
                terms = []
                if rc + 1 <= r <= rc + 2:
                    v = m.NewBoolVar('')   # close and not protected
                    m.AddBoolAnd([far.Not(), pc.Not()]).OnlyEnforceIf(v)
                    m.AddBoolOr([far, pc]).OnlyEnforceIf(v.Not())
                    terms.append(v)
                if rf + 1 <= r <= rf + 2:
                    v = m.NewBoolVar('')
                    m.AddBoolAnd([far, pf.Not()]).OnlyEnforceIf(v)
                    m.AddBoolOr([far.Not(), pf]).OnlyEnforceIf(v.Not())
                    terms.append(v)
                if terms:
                    swv[r] = terms
        self.far = far

        # ---- hits, grouped by multiplier profile (hit elements, skips BL cut)
        self.hitvars = []
        round_direct = {r: [] for r in R}
        tick_terms = {r: [] for r in R}
        blf = 1 + F.bl_idg / 100
        EXP = 10000
        prof_E = {}

        def profile_E(els, ignore_bl, r, static=False):
            key = (frozenset(els), ignore_bl, r, static)
            if key in prof_E:
                return prof_E[key]
            const = lg(F.K * K_scale * opt * (static_f if static else 1.0)) + (lg(blf) if els & F.bl_elems else 0)
            var_terms = []
            for b in A:
                for bt in b.tags:
                    if bt.type == 'increasestat' and bt.who == 'P':
                        for k in R:
                            s0, s1 = win(b, bt, k)
                            if s0 <= r <= s1:
                                for s in self.variants[b.name]:
                                    v = val(b, bt, s)
                                    if v:
                                        var_terms.append((lg(1 + stat_slope * v / 100), c[b.name, k, s]))
                        continue
                    if not ((bt.type == 'increasedamagegiven' and bt.who == 'P') or
                            (bt.type == 'increasedamagetaken' and bt.who == 'C')):
                        continue
                    if bt.elements and not (set(bt.elements) & els):
                        continue
                    for k in R:
                        s0, s1 = win(b, bt, k)
                        if not (s0 <= r <= s1):
                            continue
                        for s in self.variants[b.name]:
                            v = val(b, bt, s)
                            if v:
                                var_terms.append((lg(1 + v / 100), c[b.name, k, s]))
            if not ignore_bl:
                const += lg(1 - F.bl_dr)
                var_terms.append((-lg(1 - F.bl_dr), sealed[r]))
            var_terms.append((lg(1 - F.heal_dr), hdr[r]))
            if guard and r in guard[2]:
                var_terms.append((lg(guard[1] if static else guard[0]), far))
            if not static:
                for v in swv.get(r, []):
                    var_terms.append((lg(swipe2[0]), v))
            if r in sw:
                var_terms.append((sw[r][1], sw[r][0]))
            lo = const + sum(min(0, w) for w, _ in var_terms)
            hi = const + sum(max(0, w) for w, _ in var_terms)
            L = m.NewIntVar(lo, hi, '')
            m.Add(L == const + sum(w * v for w, v in var_terms))
            chi = min(hi, lg(2500))      # K*mult cap: 2,500 per power point
            clo = min(max(lo, lg(0.5)), chi)
            Lc = m.NewIntVar(clo, chi, '')
            t1 = m.NewIntVar(min(lo, chi), chi, '')
            m.AddMinEquality(t1, [L, m.NewConstant(chi)])
            m.AddMaxEquality(Lc, [t1, m.NewConstant(clo)])
            # piecewise-linear exp through breakpoints (chords lie on or above exp: optimistic by < 0.3%)
            step = int(SCALE * 0.15)
            bps = list(range(clo, chi, step)) + [chi]
            if len(bps) == 1:
                bps = [clo, clo + 1]
            ev = [int(round(EXP * math.exp(b / SCALE))) for b in bps]
            E = m.NewIntVar(ev[0] - 1, ev[-1] + 1, '')
            segs = []
            for j in range(len(bps) - 1):
                a_, b_ = bps[j], bps[j + 1]
                ea, eb = ev[j], ev[j + 1]
                sj = m.NewBoolVar('')
                segs.append(sj)
                m.Add(Lc >= a_).OnlyEnforceIf(sj)
                m.Add(Lc <= b_).OnlyEnforceIf(sj)
                w = b_ - a_
                expr = w * E - (eb - ea) * Lc
                c0 = ea * w - (eb - ea) * a_
                m.Add(expr >= c0 - w).OnlyEnforceIf(sj)
                m.Add(expr <= c0 + w).OnlyEnforceIf(sj)
            m.AddExactlyOne(segs)
            prof_E[key] = E
            return E

        for a in A:
            for t in a.tags:
                if t.type not in HIT_TYPES:
                    continue
                els = set(t.elements) if t.elements else {a.elem}
                if t.type == 'elementaldamage' and player_elements:
                    els = els | set(player_elements)
                for r in R:
                    E = profile_E(els, t.ignore_bl, r, getattr(t, 'calc', '') == 'static')
                    Pmax = max(val(a, t, s) for s in self.variants[a.name])
                    D = m.NewIntVar(0, int(Pmax * corr.get(a.name, 1.0) * 2500) + 1, f'D[{a.name},{r}]')
                    m.Add(D == 0).OnlyEnforceIf(self.x[a.name, r].Not())
                    for s in self.variants[a.name]:
                        P = val(a, t, s)
                        Pi = int(round(P * corr.get(a.name, 1.0) * 100))
                        # EXP*100*D <= Pi*E < EXP*100*(D+1)
                        m.Add(EXP * 100 * D <= Pi * E).OnlyEnforceIf(c[a.name, r, s])
                        m.Add(EXP * 100 * D >= Pi * E - EXP * 100 + 1).OnlyEnforceIf(c[a.name, r, s])
                    round_direct[r].append(D)
                    self.hitvars.append((a.name, r, D))
                    for wt in a.tags:
                        if wt.type != 'wound':
                            continue
                        w = int(round(max(val(a, wt, s) for s in self.variants[a.name])))
                        W = m.NewIntVar(0, int(Pmax * corr.get(a.name, 1.0) * 2500 * w / 100) + 1, '')
                        m.Add(100 * W <= w * D)
                        m.Add(100 * W >= w * D - 99)
                        for rr in range(r + 1, r + wt.rounds + 1):
                            if rr in tick_terms:
                                tick_terms[rr].append(W)
        round_terms = {}
        for r in R:
            Dr = m.NewIntVar(0, 10 ** 7, f'Dr{r}')
            m.Add(Dr == sum(round_direct[r]))
            prod = m.NewIntVar(0, 10 ** 7 * F.ab_cap, '')
            m.AddMultiplicationEquality(prod, [Dr, abp[r]])
            AB = m.NewIntVar(0, 10 ** 7, f'AB{r}')
            m.Add(100 * AB <= prod)
            m.Add(100 * AB >= prod - 99)
            round_terms[r] = [Dr, AB]
        S = {0: 0}
        Sp = {}   # dealt when his turn starts in round r: before that round's wound ticks (measured order)
        self.S = S
        for r in R:
            sp = m.NewIntVar(0, 10 ** 7, f'Sp{r}')
            m.Add(sp == S[r - 1] + sum(round_terms[r]) + int(reflect))
            Sp[r] = sp
            s = m.NewIntVar(0, 10 ** 7, f'S{r}')
            m.Add(s == sp + sum(tick_terms[r]))
            S[r] = s
        need_half = F.hp - F.half + 1  # dealt >= this means HP < half
        for k in range(1, T):
            # he heals on his turn in round k if he starts it under half (first such round)
            m.Add(Sp[k] >= need_half).OnlyEnforceIf(cr[k])
            nb = m.NewBoolVar('')
            m.Add(nb == 1 - sum(cr[j] for j in range(1, k + 1)))
            # the bound runs above the sim, so a bound past half does not mean the sim is past half: he is only
            # forced to have healed once even cross_slack% of the bound is past half (cross_slack from the
            # lowest sim/bound ratio seen on big hits; 100 = trust the bound)
            m.Add(cross_slack * Sp[k] <= 100 * (need_half - 1)).OnlyEnforceIf(nb)
        self.cr, self.hdr, self.sealed, self.abp = cr, hdr, sealed, abp
        heal2 = int(round(2 * F.heal))
        self.margin = m.NewIntVar(-10 ** 7, 10 ** 7, 'margin')
        m.Add(self.margin == 2 * S[T] - 2 * F.hp - heal2 * sum(cr.values()))
        self.min_margin = -int(2 * F.hp * margin_frac)
        m.Add(self.margin >= self.min_margin)

    def line(self, solver):
        return [[a.name for a in self.acts if solver.Value(self.x[a.name, r])] for r in range(1, self.T + 1)]

    def solve_top(self, n=10, time_limit=60, workers=4, maximize=True, log=False):
        m = self.m
        if maximize:
            m.Maximize(self.margin)
        out = []
        for i in range(n):
            s = cp_model.CpSolver()
            s.parameters.max_time_in_seconds = time_limit
            s.parameters.num_workers = workers
            s.parameters.log_search_progress = log
            s.parameters.max_memory_in_mb = 9000
            st = s.Solve(m)
            if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                out.append(dict(status=s.StatusName(st)))
                break
            ln = self.line(s)
            out.append(dict(status=s.StatusName(st), line=ln, margin=s.Value(self.margin) / 2,
                            bound=s.BestObjectiveBound() / 2 if maximize else None,
                            cross=[k for k in self.cr if s.Value(self.cr[k])]))
            # no-good cut on this exact line
            on = [self.x[a.name, r] for a in self.acts for r in range(1, self.T + 1) if s.Value(self.x[a.name, r])]
            m.Add(sum(on) <= len(on) - 1)
        return out


def add_hint(M, line):
    """Hint the solver with a known line (list of rounds, each a list of action names)."""
    on = {(n, r + 1) for r, acts in enumerate(line) for n in acts}
    for (n, r), v in M.x.items():
        M.m.AddHint(v, 1 if (n, r) in on else 0)
