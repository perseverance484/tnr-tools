"""Player survival estimate for the realistic model (Kings: 5,050 HP; the player dies in lines the damage model calls kills).

Measured in the Kings sim (seed 1 traces, Dec 16):
- his attacks, close start, per round with no player protection (largest seen): R1 Piledriver + Stormrender 1,143;
  R2 Hook + Aetherion 1,538; R3 Swipe + basic (+ his afterburn) 1,638; then basic attacks ~365 a round;
  R7 Stormrender + basic 565; R8 Piledriver again. No attack in the round he heals.
- Phantom Step's ground DR 20% cut Piledriver 790.33 -> 632.26 (x0.80). Jewel of the Dragon's Neck's 10% never
  changed a number (790.33 with and without), so it is left out.
- recoil: the active rate x each hit (DKI with Enjin 30%: Decapitating Slash 4,150 -> 1,245 recoil).
- lifesteal: 5% of every hit (gear), plus active lifesteal tags; vamp (Ink of the Void 20%) on its own hit.
"""
from kit import HIT_TYPES
BASE = {1: 1143, 2: 1538, 3: 1638, 4: 365, 5: 365, 6: 365, 7: 565, 8: 1143, 9: 1538, 10: 1638}
NO_EFFECT = {"Colored Jewel of the Dragon's Neck"}
GEAR_STEAL = 0.05


def player_curve(G, line, res, H0=5050):
    acts = [(k, n) for k, r in enumerate(line, 1) for n in r]
    def active(r, typ):
        out = []
        for k, n in acts:
            a = G.A.get(n)
            if a is None or n in NO_EFFECT:
                continue
            for t in a.tags:
                if t.type == typ and t.who == 'P':
                    s0, s1 = G.window(a, t, k)
                    if typ == 'decreasedamagetaken':
                        s0 = k          # cast before his turn: covers his attacks that round (Phantom R1 x0.80)
                    if s0 <= r <= s1:
                        out.append(max(t.values.values()) if typ == 'recoil' else t.values[None])
        return out
    healed = {x[0] for x in res['log'] if x[1] == 'his heal'}
    hits = {}
    for x in res['log']:
        if len(x) == 4:
            hits.setdefault(x[0], []).append((x[1], x[2]))
    hp, curve = H0, {}
    for r in range(1, len(line) + 1):
        rec = sum(active(r, 'recoil')) / 100
        ls = GEAR_STEAL + sum(active(r, 'lifesteal')) / 100
        for n, h in hits.get(r, []):
            a = G.A.get(n)
            vamp = sum(t.values[None] for t in a.tags if t.type == 'vamp') / 100 if a else 0
            hp += h * (ls + vamp) - h * rec
        if r not in healed:
            m = 1.0
            for v in active(r, 'decreasedamagetaken'):
                m *= 1 - v / 100
            for v in active(r, 'increasedamagetaken'):
                m *= 1 + v / 100
            hp -= BASE.get(r, 1638) * m
        hp = min(hp, H0)
        curve[r] = round(hp)
        if hp <= 0:
            break
    return curve
