"""Paper fight: deterministic evaluator of a line against the War Commander.

Rules (from source notes and checked against the SY and Kings cards):
- hit = K_base * P * prod(1+v/100) over active player damage-given tags and
  commander damage-taken tags whose elements match (empty = all), times the
  bloodline damage-given passive when elements match, times 0.6 for his
  bloodline cut unless the tag skips it or he is sealed, times 0.6 while his
  heal cut is up (cleared by Clear).
- afterburn = hit * min(60, sum of active afterburn %) / 100, lands at once.
- wound ticks = hit * wound% at r+1..r+n, not cut by DR or later debuffs.
- windows: buffs/debuffs r+1..r+n; seal, potency and jutsu afterburn are
  instant r..r+n; time dilation r+1 only.
- he heals 2,292.5 on the round he first ends under 22,925 (after our hits),
  and takes 40% less for r+1..r+4. Player acts first; a kill on our turn
  stops the heal.
"""
import math, itertools
from kit import HIT_TYPES

INSTANT = ('seal', 'increasepotency')


class Fight:
    def __init__(self, actions, K_base, bl_idg, bl_elems, hp=45850, half=22925,
                 heal=2292.5, heal_dr=0.4, heal_rounds=4, bl_dr=0.4, ap=100, dil=10,
                 ab_cap=60, shared=None, max_jutsu=15, swipe=None):
        self.A = {a.name: a for a in actions}
        self.K, self.bl_idg, self.bl_elems = K_base, bl_idg, set(bl_elems)
        self.hp, self.half, self.heal, self.heal_dr = hp, half, heal, heal_dr
        self.heal_rounds, self.bl_dr, self.ap, self.dil, self.ab_cap = heal_rounds, bl_dr, ap, dil, ab_cap
        self.shared = shared or {}
        self.max_jutsu = max_jutsu

    # -------- windows
    def window(self, a, tag, r):
        n = tag.rounds
        if tag.type == 'timedilation':
            return (r + 1, r + 1)
        if tag.type in INSTANT or (tag.type == 'afterburn' and a.is_jutsu):
            return (r, r + n)
        return (r + 1, r + n)

    def dilated_cost(self, a, dil_elems):
        if dil_elems and a.is_jutsu and a.elem in dil_elems:
            return max(0, a.ap - self.dil)
        return a.ap

    # -------- legality
    def check(self, line):
        errs = []
        last = {}
        tag_last = {}
        jutsu_used = set()
        for r, acts in enumerate(line, 1):
            dil_elems = set()
            if r > 1:
                for n in line[r - 2]:
                    for t in self.A[n].tags:
                        if t.type == 'timedilation':
                            dil_elems |= set(t.elements)
            cost = sum(self.dilated_cost(self.A[n], dil_elems) for n in acts)
            if cost > self.ap:
                errs.append(f'R{r} AP {cost}')
            for n in acts:
                a = self.A[n]
                if a.is_jutsu:
                    jutsu_used.add(n)
                if n in last and r - last[n] < max(1, a.cd):
                    errs.append(f'R{r} {n} on cooldown')
                last[n] = r
                for tt in set(t.type for t in a.tags):
                    if tt in self.shared:
                        if tt in tag_last and tag_last[tt][1] != (n, r) and r - tag_last[tt][0] < self.shared[tt]:
                            errs.append(f'R{r} {n} shared {tt}')
                        tag_last[tt] = (r, (n, r))
        if len(jutsu_used) > self.max_jutsu:
            errs.append('too many jutsu')
        return errs

    # -------- evaluation
    def run(self, line, verbose=False, order='best', heal_at=None):
        """heal_at: force his heal to that round (the sim's), 0 = never; None = from the model's own HP"""
        eff = []          # (type, value, elements, start, end, who)
        ticks = {}        # round -> damage
        hp = self.hp
        healed_at = None
        cleared_from = None
        log = []
        for r, acts in enumerate(line, 1):
            perms = [acts] if order == 'given' else list(itertools.permutations(acts))
            best = None
            for p in perms:
                res = self._round(r, p, eff, healed_at, cleared_from)
                if best is None or res[0] > best[0]:
                    best = res
            dmg, new_eff, hits, new_ticks, clr = best
            eff = new_eff
            if clr is not None:
                cleared_from = clr if cleared_from is None else cleared_from
            for rr, v in new_ticks.items():
                ticks[rr] = ticks.get(rr, 0) + v
            for h in hits:
                hp -= h[1] + h[2]
                log.append((r, h[0], h[1], h[2]))
                if hp <= 0:
                    return dict(win=r, hp=hp, log=log)
            # his turn (measured, Kings sim seed 1): he heals if he starts his turn under half, then his wound
            # ticks land; a tick that takes him under half is seen on his next turn
            if healed_at is None and (hp < self.half if heal_at is None else heal_at == r):
                healed_at = r
                hp = min(self.hp, hp + self.heal)
                log.append((r, 'his heal', self.heal))
            t = ticks.get(r, 0)
            if t:
                hp -= t
                log.append((r, 'wound tick', t))
                if hp <= 0:
                    return dict(win=r, hp=hp, log=log)
            log.append((r, 'end HP', hp))
        return dict(win=None, hp=hp, log=log)

    def _active(self, eff, r, typ, who):
        return [e for e in eff if e[0] == typ and e[5] == who and e[3] <= r <= e[4]]

    def _round(self, r, order, eff, healed_at, cleared_from):
        eff = list(eff)
        hits = []
        new_ticks = {}
        clr = None
        total = 0
        for n in order:
            a = self.A[n]
            # potency active now (instant, any earlier cast incl. this round)
            pot = [e for e in eff if e[0] == 'increasepotency' and e[3] <= r <= e[4]]
            src = pot[0][6] if pot else None
            def val(tag):
                return tag.values.get(src, tag.values[None]) if a.is_jutsu else tag.values[None]
            # register non-hit effects first (instant ones apply to own hit)
            for tag in a.tags:
                if tag.type in HIT_TYPES or tag.type == 'wound':
                    continue
                if tag.type == 'clear':
                    clr = r
                    continue
                s, e_ = self.window(a, tag, r)
                eff.append((tag.type, val(tag), tag.elements, s, e_, tag.who, a.name))
            cleared = cleared_from is not None or clr is not None
            for tag in a.tags:
                if tag.type not in HIT_TYPES:
                    continue
                P = val(tag)
                els = set(tag.elements) if tag.elements else {a.elem}
                m = 1.0
                for e in self._active(eff, r, 'increasedamagegiven', 'P'):
                    if not e[2] or set(e[2]) & els:
                        m *= 1 + e[1] / 100
                for e in self._active(eff, r, 'increasedamagetaken', 'C'):
                    if not e[2] or set(e[2]) & els:
                        m *= 1 + e[1] / 100
                if els & self.bl_elems:
                    m *= 1 + self.bl_idg / 100
                sealed = bool(self._active(eff, r, 'seal', 'C'))
                if not tag.ignore_bl and not sealed:
                    m *= 1 - self.bl_dr
                if healed_at is not None and healed_at + 1 <= r <= healed_at + self.heal_rounds and not cleared:
                    m *= 1 - self.heal_dr
                hit = math.floor(self.K * P * m)
                ab = sum(e[1] for e in self._active(eff, r, 'afterburn', 'C'))
                abd = math.floor(hit * min(self.ab_cap, ab) / 100)
                hits.append((a.name, hit, abd))
                total += hit + abd
                for wt in a.tags:
                    if wt.type == 'wound':
                        w = math.floor(hit * val(wt) / 100)
                        for rr in range(r + 1, r + wt.rounds + 1):
                            new_ticks[rr] = new_ticks.get(rr, 0) + w
        return total, eff, hits, new_ticks, clr
