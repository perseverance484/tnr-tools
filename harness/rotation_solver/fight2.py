"""Paper fight with the sim-measured timing fixes (refinement 2). Subclass of the solver's fight.Fight;
the solver's code/ is not changed.

Measured in the sim (checks/calibration_sy.json, calibration_kings.json, engine e96c577):
- jutsu afterburn applies from the round after the cast (r+1 .. r+rounds), never to its own hit or to
  later hits that round; item afterburn the same (already r+1 in the base model);
- far start (player 6+ hexes away at the commander's R1 pick): he casts Brutal Bastion (-30% damage taken)
  and AI Chakra Overflow (+20% stats) for R2-R3: our formula hits x0.6125, static hits x0.70;
- his Brutal Swipe (player stats -30%, 2 rounds) lands after our action in its round; our formula hits do
  x0.775 for the next 2 rounds; static hits are not changed; an active player debuffprevent blocks it;
- an always-on afterburn from equipped gear (Kings' Afterburn Crystal: +10% on every hit, basics too).
- our own increasestat buffs (Prismatic Infusion +25%): formula hits x(1 + 0.75 * v/100), next 2 rounds.
- elemental damage (Elemental Kunai) lands in the player's own elements, so the bloodline element bonus
  applies when they match (SY: sim x1.405 of the base model, = its 40% bonus).
- K_scale: Kings' K is 3.8% high in the base model (sim hit 0.962 of model on every jutsu).
start: 'far' or 'close'; 'auto' = close if an R1 action moves the player (a move tag, e.g. Wind Release,
Phantom Step), else far. swipe_round: the round he lands Swipe (close walk-in: 3; far: 4), None = off.
"""
import math
import fight
import kit
from kit import HIT_TYPES

GUARD_FORMULA, GUARD_STATIC = 0.6125, 0.70
SWIPE_FORMULA = 0.775
STAT_SLOPE = 0.75   # Prismatic +25% stats -> x1.1875 (= 1 + 0.75*0.25); Swipe -30% -> x0.775 (= 1 - 0.75*0.30)


class Fight2(fight.Fight):
    def __init__(self, *a, start='far', swipe_round='auto', gear_afterburn=0, player_elements=None, K_scale=1.0, **k):
        super().__init__(*a, **k)
        self.start0, self.swipe0 = start, swipe_round
        self.gear_ab = gear_afterburn
        self.p_elems = set(player_elements or [])
        self.K *= K_scale

    def run(self, line, verbose=False, order='best', heal_at=None):
        st = self.start0
        if st == 'auto':
            r1 = line[0] if line else []
            # measured: the player is close after R1 if R1 has a move, or anything aimed at him (the sim walks in to cast it; Dec 16: Mighty Gust, Chakra Edge)
            mv = any(n == 'move' or any(e.get('type') == 'move' for e in (kit.JUTSU.get(n) or {}).get('effects', []))
                     or (n in self.A and any(t.who == 'C' for t in self.A[n].tags))
                     for n in r1)
            st = 'close' if mv else 'far'
        self.start = st
        self.swipe_round = (4 if st == 'far' else 3) if self.swipe0 == 'auto' else self.swipe0
        return super().run(line, verbose, order, heal_at=heal_at)

    def window(self, a, tag, r):
        if tag.type == 'afterburn':
            return (r + 1, r + tag.rounds)
        return super().window(a, tag, r)

    def _ctx(self, r, eff, static):
        m = 1.0
        if self.start == 'far' and r in (2, 3):
            m *= GUARD_STATIC if static else GUARD_FORMULA
        # our own offensive stat buffs (Prismatic Infusion +25%) and Swipe's -30% stats add up in the stat,
        # then the stat moves formula hits by 0.75 per point (measured: +25 alone x1.1875, -30 alone x0.775,
        # both x0.9625 = 1 + 0.75 * (25 - 30)/100, sim 9,585 vs 9,168 multiplied)
        if not static:
            S = sum(e[1] for e in self._active(eff, r, 'increasestat', 'P'))
            sw = self.swipe_round
            if sw and sw + 1 <= r <= sw + 2:
                blocked = any(e[0] == 'debuffprevent' and e[5] == 'P' and e[3] <= sw <= e[4] for e in eff)
                if not blocked:
                    S -= (1 - SWIPE_FORMULA) / STAT_SLOPE * 100
            m *= 1 + STAT_SLOPE * S / 100
        return m

    def _round(self, r, order, eff, healed_at, cleared_from):
        # same as fight.Fight._round, plus the round context factor and the gear afterburn
        eff = list(eff)
        hits, new_ticks, clr, total = [], {}, None, 0
        for n in order:
            a = self.A[n]
            pot = [e for e in eff if e[0] == 'increasepotency' and e[3] <= r <= e[4]]
            src = pot[0][6] if pot else None

            def val(tag):
                return tag.values.get(src, tag.values[None]) if a.is_jutsu else tag.values[None]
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
                if tag.type == 'elementaldamage' and self.p_elems:
                    els = set(self.p_elems)   # elemental damage lands in the player's own elements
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
                m *= self._ctx(r, eff, getattr(tag, 'calc', '') == 'static')
                hit = math.floor(self.K * P * m)
                ab = sum(e[1] for e in self._active(eff, r, 'afterburn', 'C')) + self.gear_ab
                abd = math.floor(hit * min(self.ab_cap, ab) / 100)
                hits.append((a.name, hit, abd))
                total += hit + abd
                for wt in a.tags:
                    if wt.type == 'wound':
                        w = math.floor(hit * val(wt) / 100)
                        for rr in range(r + 1, r + wt.rounds + 1):
                            new_ticks[rr] = new_ticks.get(rr, 0) + w
        return total, eff, hits, new_ticks, clr


def from_fight(F, cls=Fight2, **k):
    """copy a built pools Fight into a Fight2 with the same actions and constants"""
    G = cls(list(F.A.values()), F.K, F.bl_idg, F.bl_elems, hp=F.hp, half=F.half, heal=F.heal,
            heal_dr=F.heal_dr, heal_rounds=F.heal_rounds, bl_dr=F.bl_dr, ap=F.ap, dil=F.dil,
            ab_cap=F.ab_cap, shared=F.shared, max_jutsu=F.max_jutsu, **k)
    return G
