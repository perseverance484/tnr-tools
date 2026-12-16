import kit, fight, json
SHARED={d['tag']:d['rounds'] for d in json.load(open(kit.DATA+'/runtime/shared_cooldowns.json'))['data']}
ITEMS=['Saki','Chakra Pill','Chakra Pill II','Paper Bombs','Elemental Kunai',"Colored Jewel of the Dragon's Neck"]

def build(slug, cfg, K, extra_items=(), forbid=(), weapons=(), extra_jutsu=(), keep_always=()):
    locked, gen, passives = kit.general_names(slug)
    bl = [p for p in passives if p['type']=='increasedamagegiven'][0]
    forb=[n for n,d in kit.JUTSU.items() if d['jutsuType']=='FORBIDDEN']
    names=[n for n in locked+gen+forb+list(extra_jutsu) if n in kit.JUTSU and n not in forbid]
    pot=[n for n in names if any(e['type']=='increasepotency' for e in kit.JUTSU[n]['effects'])]
    cfg=dict(cfg,potency_sources=pot)
    acts=[]
    for n in names:
        a=kit.build_action(n,cfg)
        if kit.useful(a) or n in keep_always: acts.append(a)
    for n in list(ITEMS)+list(extra_items):
        a=kit.build_action(n,cfg)
        if kit.useful(a): acts.append(a)
    for w,imb in weapons:
        a=kit.build_action(w,cfg,imbue=imb); acts.append(a)
    acts.append(kit.clear_action())
    F=fight.Fight(acts,K,bl['power'],bl['elements'],shared=SHARED)
    return F

SY_CFG=dict(tree_pot={'Water':5,'Fire':5,'Lightning':5,'Wind':5},pie=True,potency_sources=['Enjin','Limit Breaker'])
SY_K=13.22604
K_CFG=dict(tree_pot={},pie=True,potency_sources=['Enjin','Limit Breaker'])
K_K=13.09974
def sy(): return build('shiroi-youso',SY_CFG,SY_K)
def kings(): return build('eyes-of-the-forsaken-king',K_CFG,K_K,forbid=('Gaze into Yomi',),weapons=[('Ink of the Void','Afterburn Crystal')],extra_jutsu=('Prismatic Infusion',),keep_always=('Seal of Nullification',))
