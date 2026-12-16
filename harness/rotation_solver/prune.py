"""Drop an action when at least k others dominate it (cost, cooldown, every useful tag)."""
from kit import HIT_TYPES
SHARED_KEYS=None
USE=('increasedamagegiven','increasedamagetaken','afterburn','wound','seal','increasepotency','timedilation','clear')+HIT_TYPES

def utags(a):
    return [t for t in a.tags if t.type in USE and not (t.type in ('increasedamagegiven',) and t.who!='P') and not (t.type in ('increasedamagetaken','afterburn','seal') and t.who!='C')]

def covers(tb, ta, a, b):
    if tb.type!=ta.type or tb.who!=ta.who or tb.rounds<ta.rounds: return False
    if ta.type in HIT_TYPES:
        ea=set(ta.elements) if ta.elements else {a.elem}
        eb=set(tb.elements) if tb.elements else {b.elem}
        if ea!=eb or (ta.ignore_bl and not tb.ignore_bl): return False
    else:
        if tb.elements and (not ta.elements or not set(ta.elements)<=set(tb.elements)): return False
    if ta.type in ('increasepotency','timedilation'):
        if set(tb.aff_els or tb.elements)!=set(ta.aff_els or ta.elements): return False
    for s,v in ta.values.items():
        if tb.values.get(s,tb.values[None]) < v: return False
    return True

def dominates(b,a,shared):
    if b.name==a.name or b.is_jutsu!=a.is_jutsu or b.ap>a.ap or b.cd>a.cd: return False
    if b.elem!=a.elem and a.is_jutsu: return False
    sb={t.type for t in b.tags if t.type in shared}; sa={t.type for t in a.tags if t.type in shared}
    if not sb<=sa: return False
    if b.jtype=='FORBIDDEN' and a.jtype!='FORBIDDEN': return False
    for ta in utags(a):
        if not any(covers(tb,ta,a,b) for tb in utags(b)): return False
    return True

def prune(F,k=3,keep=()):
    acts=list(F.A.values())
    out={}
    for a in acts:
        n=sum(1 for b in acts if dominates(b,a,F.shared))
        if n<k or a.name in keep: out[a.name]=a
    return out
