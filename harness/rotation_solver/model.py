"""rsolve model: the solver thread's paper fight (fight.py, pools.py, kit.py) with the sim-measured fixes
(fight2.Fight2) and two scoring modes.

realistic(line): the best guess of what the sim does (auto start, guard, Swipe, learned corrections).
bound(line):     an upper bound the sim must never beat (the measured guard and Swipe, every hit
                 x OPT, learned upward corrections, reflect allowance each round). cpm.Model maximises
                 the same bound over all lines, so "no line reaches HP 0 by round T" in the CP means the
                 sim cannot kill by T either, provided bound() was never below the sim on the checks.

The sim adds one basic attack in any round where the player has 20+ AP left and is in range (the
driver's suffix); both modes add it the same way. The basic attack is fitted as a formula hit of
power BASIC_P[boss] (the highest ratio seen in calibration, so the bound stays above the sim).
"""
import math, copy, json, os
import kit, pools, fight, fight2
from kit import HIT_TYPES

OPT = 1.006   # covers the floors and the worst measured under-guess (+0.30%)
BOSS = {
    'sy': dict(pool=pools.sy, player_elements=['Fire', 'Water'], gear_afterburn=0, K_scale=1.0, basic_p=18.3,
               reflect=150, static_f=0.0800),
    'kings': dict(pool=pools.kings, player_elements=None, gear_afterburn=10, K_scale=0.9619, basic_p=16.5,
                  reflect=150, static_f=0.0570),
}


def basic_action(p):
    return kit.Action(name='basicAttack', is_jutsu=False, jtype='BASIC', ap=20, cd=0, elem='None', imbue=None,
                      tags=[kit.Tag(type='damage', values={None: float(p)}, elements=['None'], rounds=0, who='C',
                                    ignore_bl=False, aff_els=[], calc='formula')])


_INJ = {}


def injected_of(boss):
    if boss is None:
        return ()
    if boss not in _INJ:
        import sim
        _INJ[boss] = tuple(sim.build(boss)[0].get('injected', []))
    return _INJ[boss]


class Fight3(fight2.Fight2):
    """Fight2 plus: per-action corrections, optimism factor, reflect per round, Clear only removes a heal
    wall it comes after, and the sim's automatic basic attack."""

    def __init__(self, *a, corr=None, opt=1.0, reflect=0, static_f=1.0, **k):
        super().__init__(*a, **k)
        self.static_f = static_f
        self.corr = dict(corr or {})
        self.opt = opt
        self.reflect = reflect

    def _ctx(self, r, eff, static):
        return super()._ctx(r, eff, static) * self.opt * (self.static_f if static else 1.0)

    def check(self, line):
        errs = super().check(line)
        fb = {n for r in line for n in r if getattr(self.A.get(n), 'jtype', '') == 'FORBIDDEN'}
        if len(fb) > 1:
            errs.append('more than one forbidden jutsu: ' + ', '.join(sorted(fb)))
        import caps
        js = {n for r in line for n in r if getattr(self.A.get(n), 'is_jutsu', False)}
        for k, v in caps.over(js, injected_of(getattr(self, 'boss', None))).items():
            errs.append(f'equip limit: {v} {k} jutsu (the game allows {caps.LIMITS[k]})')
        return errs

    def complete(self, line):
        """add the driver's basic attack where 20+ AP is left (and the player is in range)"""
        out = []
        for r, acts in enumerate(line, 1):
            acts = [n for n in acts if n != 'basicAttack']
            dil = set()
            if r > 1:
                for n in out[r - 2]:
                    for t in self.A[n].tags:
                        if t.type == 'timedilation':
                            dil |= set(t.elements)
            cost = sum(self.dilated_cost(self.A[n], dil) for n in acts)
            in_range = r > 1 or self._close(line)
            out.append(acts + (['basicAttack'] if cost <= self.ap - 20 and in_range else []))
        return out

    def _close(self, line):
        r1 = line[0] if line else []
        return self.start0 == 'close' or (self.start0 == 'auto' and r1_close(self.A, r1))

    def run(self, line, verbose=False, order='best', heal_at=None):
        line = self.complete(line)
        res = super().run(line, verbose, order, heal_at=heal_at)
        res['line'] = line
        if self.reflect:
            # reflect allowance: re-walk the log adding self.reflect each round (bound mode only)
            hp, out, win = self.hp, [], None
            healed = False
            for x in res['log']:
                out.append(x)
            res = self._with_reflect(line, res)
        return res

    def _with_reflect(self, line, res):
        # simple and safe: credit reflect as extra damage at the end of each round; recompute kill round
        hp = self.hp
        healed = False
        R = len(line)
        by_r = {}
        for x in res['log']:
            if len(x) == 4:
                by_r.setdefault(x[0], 0)
                by_r[x[0]] += x[2] + x[3]
            elif x[1] == 'wound tick':
                by_r.setdefault(x[0], 0)
                by_r[x[0]] += x[2]
        res = dict(res)
        res['reflect_added'] = self.reflect
        dealt = 0
        res['win'] = None
        for r in range(1, R + 1):
            dealt += by_r.get(r, 0) + self.reflect
            if dealt >= self.hp + (self.heal if healed else 0):
                res['win'] = r
                break
            if not healed and self.hp - dealt < self.half:
                healed = True
        return res

    def _round(self, r, order, eff, healed_at, cleared_from):
        # Clear removes the heal wall only when it comes after the heal
        if cleared_from is not None and healed_at is not None and cleared_from <= healed_at:
            cleared_from = None
        saved = {}
        for n, f in self.corr.items():
            a = self.A.get(n)
            if a is None or f == 1.0:
                continue
            saved[n] = a
            b = copy.copy(a)
            b.tags = []
            for t in a.tags:
                t2 = copy.copy(t)
                if t.type in HIT_TYPES:
                    t2.values = {k: v * f for k, v in t.values.items()}
                b.tags.append(t2)
            self.A[n] = b
        try:
            return super()._round(r, order, eff, healed_at, cleared_from)
        finally:
            self.A.update(saved)


_GEAR = {}
def item_ok(boss, n):
    """a jutsu that needs a bloodline item casts only with that item in the build's gear or items"""
    need = (kit.JUTSU.get(n) or {}).get('requiredBloodlineItemId')
    if not need:
        return True
    if boss not in _GEAR:
        import sim
        c, LO = sim.build(boss)
        ids = set()
        def walk(v):
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    if k2 == 'id' and isinstance(v2, str): ids.add(v2)
                    walk(v2)
            elif isinstance(v, list):
                for v2 in v: walk(v2)
            elif isinstance(v, str):
                ids.add(v)
        walk(LO.get('gear')); walk(LO.get('items')); walk(c.get('items')); walk(c.get('gear'))
        _GEAR[boss] = ids | {(sim.L.REC.get(x) or {}).get('id') for x in list(ids)}
    return need in _GEAR[boss]


def make(boss, mode='realistic', corr=None, basic_p=None, extra=None):
    cfg = BOSS[boss]
    F = cfg['pool']()
    F.A['basicAttack'] = basic_action(basic_p or cfg['basic_p'])
    kw = dict(player_elements=cfg['player_elements'], gear_afterburn=cfg['gear_afterburn'], K_scale=cfg['K_scale'],
              static_f=cfg['static_f'])
    for n in [n for n in F.A if not item_ok(boss, n)]:
        del F.A[n]
    if mode == 'bound':
        kw.update(start='auto', swipe_round='auto', opt=OPT, reflect=cfg['reflect'],
                  corr={n: f for n, f in (corr or {}).items() if f > 1})
    else:
        kw.update(start='auto', swipe_round='auto', corr=corr or {})
    kw.update(extra or {})
    G = fight2.from_fight(F, cls=Fight3, **kw)
    G.boss = boss
    return G


def _is_move(n):
    return n == 'move' or any(e.get('type') == 'move' for e in (kit.JUTSU.get(n) or {}).get('effects', []))


R1_WALK_AP = 80


def r1_close(A, r1):
    """measured (Dec 16, sim cache, 82 runs over Kings and SY): the player is close after R1 (he attacks in R1 and
    Swipes in R3) if R1 has a move, or if R1 spends 80 AP or less, because the sim walks the spare AP toward him (10 AP
    a hex) and he closes the rest. Only a full 100 AP R1 with no move leaves him walking in and Swiping in R4. An
    effect aimed at him does not by itself matter (R1 Limit Breaker + Prismatic Infusion + Saki stays far)."""
    if any(_is_move(n) for n in r1):
        return True
    return sum((A[n].ap or 0) for n in r1 if n in A and n not in ('basicAttack', 'move')) <= R1_WALK_AP


def movers(G):
    """actions that leave the player close after R1 by themselves: a move"""
    return [n for n in G.A if _is_move(n)]


def cp_kwargs(boss, corr=None, G=None):
    cfg = BOSS[boss]
    # the CP multiplies stat terms; Swipe adds into the stat, so its CP factor is taken at the most stat the
    # pool can stack (two Prismatic windows, +50): (1 + 0.75*(50-30)/100)/(1 + 0.75*0.50) = 0.8378, never below
    S = 2 * max([t.values[None] for a in (G.A.values() if G is not None else []) for t in a.tags
                 if t.type == 'increasestat' and t.who == 'P'] or [0])
    swf = (1 + fight2.STAT_SLOPE * (S - 30) / 100) / (1 + fight2.STAT_SLOPE * S / 100)
    return dict(guard=(fight2.GUARD_FORMULA, fight2.GUARD_STATIC, (2, 3)), swipe2=(swf, 3, 4),
                movers=movers(G) if G is not None else [],K_scale=cfg['K_scale'], gear_ab=cfg['gear_afterburn'], player_elements=cfg['player_elements'],
                opt=OPT, reflect=cfg['reflect'], static_f=cfg['static_f'], corr={n: f for n, f in (corr or {}).items() if f > 1})


def order_line(G, line):
    """pick each round's cast order (greedy, round by round, as fight.Fight does) and return the ordered
    line; the sim casts in the order given, so every line sent to the sim goes through this first"""
    import itertools
    fixed = []
    for r, acts in enumerate(line):
        best, bo = None, list(acts)
        for p in itertools.permutations(acts):
            trial = fixed + [list(p)] + [list(x) for x in line[r + 1:r + 1]]
            res = G.run(trial[:r + 1], order='given')
            dealt = G.hp - res['hp'] if res['win'] is None else 10 ** 9 - r
            if best is None or dealt > best:
                best, bo = dealt, list(p)
        fixed.append(bo)
    return fixed
