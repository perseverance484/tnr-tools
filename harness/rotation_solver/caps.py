"""The game's jutsu equip limits (live misc.getJutsuEquipLimits, read Dec 16; unranked column, War Commander is
unranked). The combat lobby drops jutsu past a cap (combat.ts computeJutsuLoadoutCapAssignments), so a line that
needs more than a cap allows cannot be brought into the fight. Jutsu the tree injects are not equipped and do not count."""
import kit

LIMITS = {'40 AP': 8, 'barrier': 1, 'consume': 1, 'event': 2, 'forbidden': 1, 'heal': 3, 'parry': 1,
          'poison': 1, 'residual': 4, 'seal': 1, 'shield': 2, 'siphon': 1, 'stun': 2, 'summon': 1}


def flags(name):
    rec = kit.JUTSU.get(name)
    if not rec:
        return set()
    eff = rec.get('effects') or []
    f = {e.get('type') for e in eff} & set(LIMITS)
    if int(rec.get('actionCostPerc') or 0) == 40:
        f.add('40 AP')
    if any(e.get('residualModifier') for e in eff):
        f.add('residual')
    jt = rec.get('jutsuType')
    if jt == 'FORBIDDEN':
        f.add('forbidden')
    if jt == 'EVENT':
        f.add('event')
    return f


def over(names, injected=()):
    """categories the set of jutsu names exceeds"""
    cnt = {}
    for n in set(names) - set(injected):
        for k in flags(n):
            cnt[k] = cnt.get(k, 0) + 1
    return {k: v for k, v in cnt.items() if v > LIMITS[k]}
