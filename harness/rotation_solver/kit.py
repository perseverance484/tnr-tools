"""Kit builder for the War Commander paper model.

Reads jutsu and item records (data only) and turns each usable action into
a list of tags with final values, per the rules checked against the SY and
Kings cards (see FINDINGS / working notes):
  value = power + 25*powerPerLevel (jutsu only)
        + max(tree potency, jutsu potency)   (jutsu only)
        + pie 5 on damage and increasedamagegiven tags (jutsu only)
  % tags cap at 100.
"""
import json, glob, os, math

DATA = os.path.join(os.path.dirname(__file__),
                    'simwt/harness/combat_sim/data/live/2026-12-14')
INV = '/mnt/project-files/tnr/war_commander/bloodlines/inventory'

HIT_TYPES = ('damage', 'elementaldamage')
PCT_TYPES = ('increasedamagegiven', 'increasedamagetaken', 'afterburn', 'wound',
             'decreasedamagetaken', 'decreasedamagegiven')


POTENCY_TAGS = {"damage", "increasedamagegiven", "decreasedamagegiven", "increasedamagetaken", "decreasedamagetaken",
                "afterburn", "lifesteal", "reflect", "recoil", "parry", "curse", "increaseheal", "heal", "vamp", "absorb",
                "consume", "siphon", "shield", "pierce", "drain", "poison"}


def _load(dirname):
    out = {}
    for f in glob.glob(os.path.join(DATA, dirname, '*.json')):
        d = json.load(open(f))
        d = d.get('data', d)
        if isinstance(d, dict) and 'name' in d:
            out[d['name']] = d
    return out


JUTSU = _load('jutsu')
ITEMS = _load('items')
# items that only live in user_items
for f in glob.glob(os.path.join(DATA, 'user_items', '*.json')):
    d = json.load(open(f)); d = d.get('data', d)
    lst = d if isinstance(d, list) else d.get('items', [d])
    for it in lst:
        it2 = it.get('item', it) if isinstance(it, dict) else None
        if it2 and 'name' in it2 and it2['name'] not in ITEMS:
            ITEMS[it2['name']] = it2


class Tag:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        return f"{self.type}:{self.values}{'/'+','.join(self.elements) if self.elements else ''}"


class Action:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        return self.name


def recipient(jt_target, eff_target):
    """'P' player or 'C' commander."""
    if eff_target == 'SELF':
        return 'P'
    if jt_target in ('SELF', 'EMPTY_GROUND', 'CHARACTER'):
        return 'P'
    return 'C'


def build_action(name, cfg, imbue=None):
    """cfg: tree_pot {element: points}, pie bool, potency_sources list."""
    is_j = name in JUTSU
    rec = JUTSU[name] if is_j else ITEMS[name]
    elem = rec.get('elementClassification') or 'None'
    jt_target = rec.get('target')
    tags = []
    effs = list(rec['effects'])
    if imbue:
        effs += [e for e in ITEMS[imbue]['effects'] if e['type'] != 'visual']
    for e in effs:
        t = e['type']
        if t == 'visual':
            continue
        p = float(e.get('power') or 0)
        if is_j:
            p += 25 * float(e.get('powerPerLevel') or 0)
        els = e.get('elements') or []
        pot_els = els if els else [elem]
        # tree potency: + points for each maniac element in pot_els
        # potency (tree or jutsu) only moves the tag types the engine lists (validators/combat.ts
        # PotencyTagTypes; potency.ts skips any other tag): wound, stats, seal, dilation are never boosted
        potok = t in POTENCY_TAGS
        tree = sum(v for k, v in cfg['tree_pot'].items() if k in pot_els) if (is_j and potok) else 0
        pie = 5 if (is_j and cfg.get('pie') and t in HIT_TYPES + ('increasedamagegiven',)) else 0
        # values per potency source (None = no jutsu potency active)
        values = {None: p + tree + pie}
        if is_j and potok:
            for src in cfg.get('potency_sources', []):
                ps = JUTSU[src]
                for pe in ps['effects']:
                    if pe['type'] != 'increasepotency':
                        continue
                    aff_tag = pe.get('affectedTag') or 'none'
                    aff_el = pe.get('affectedElements') or []
                    if aff_tag not in ('none', '') and not (aff_tag == 'damage' and t in HIT_TYPES):
                        continue
                    if aff_el and not set(aff_el) & set(pot_els):
                        continue
                    jp = float(pe['power'])
                    values[src] = p + max(tree, jp) + pie
        cap = 100 if e.get('calculation') == 'percentage' else None
        if cap:
            values = {k: min(v, cap) for k, v in values.items()}
        tags.append(Tag(type=t, values=values, elements=els, rounds=int(e.get('rounds') or 0),
                        who=recipient(jt_target, e.get('target')),
                        ignore_bl=(t in HIT_TYPES and e.get('allowBloodlineDamageDecrease') is False),
                        aff_els=e.get('affectedElements') or [],
                        calc=e.get('calculation')))
    return Action(name=name, is_jutsu=is_j, jtype=rec.get('jutsuType', 'ITEM'),
                  ap=int(rec.get('actionCostPerc') or 0), cd=int(rec.get('cooldown') or 0),
                  elem=elem, tags=tags, imbue=imbue)


def clear_action():
    return Action(name='Clear', is_jutsu=False, jtype='BASIC', ap=60, cd=10, elem='None',
                  tags=[Tag(type='clear', values={None: 100}, elements=[], rounds=0, who='C',
                            ignore_bl=False, aff_els=[], calc='static')], imbue=None)


USEFUL = set(HIT_TYPES) | {'increasedamagegiven', 'increasedamagetaken', 'afterburn', 'wound',
                           'seal', 'increasepotency', 'timedilation'}


def useful(a):
    for t in a.tags:
        if t.type in HIT_TYPES:
            return True
        if t.type == 'increasedamagegiven' and t.who == 'P':
            return True
        if t.type in ('increasedamagetaken', 'afterburn', 'wound', 'seal') and t.who == 'C':
            return True
        if t.type in ('increasepotency', 'timedilation'):
            return True
    return False


def general_names(slug):
    inv = json.load(open(os.path.join(INV, slug + '.json')))
    locked = [j['name'] for j in inv['locked_jutsu']]
    gen = [j['name'] for j in inv['general_jutsu']]
    return locked, gen, inv['bloodline']['passives']
