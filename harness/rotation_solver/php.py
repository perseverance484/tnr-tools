"""player HP per round from a sim trace's own text lines (damage, recoil, afterburn, diffuse taken; health stolen/healed)"""
import re
ME = 'Standard Jonin'
def player_hp(trace, H0=5050):
    hp, out, cur = H0, {}, None
    for s, txts in zip(trace['steps'], trace['texts']):
        r = int(re.match(r'r(\d+)', s).group(1))
        for t in txts:
            m = re.match(rf'{ME} takes ([\d.]+) (?:\w+ )?damage', t)
            if m: hp -= float(m.group(1)); continue
            m = re.match(rf'{ME} (?:steals|heals|recovers) ([\d.]+)', t)
            if m: hp += float(m.group(1)); continue
        out[r] = round(hp, 1)
    return out
