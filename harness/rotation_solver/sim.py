"""rsolve sim adapter: run whole lines in the offline sim (harness/combat_sim, engine pin e96c577) with the
real War Commander and the real player build, and read every hit back from the step log.

run(boss, lines, seeds=1, maxR=None) -> {label: {'seeds': [(seed, outcome, rounds, cmdHP, playerHP)],
    'kill': round or None (seed 1), 'hits': [(round, action, hit, afterburn)], 'reflect': {round: dmg},
    'cmd': [(round, move)], 'cached': bool}}

Results are cached on disk, keyed by a hash of: engine pin, harness code, game data, the player build
(jutsu, gear, tree, meal, items), the line, seeds and the round cap. Nothing in the game is changed.
"""
import os, sys, json, re, copy, hashlib, glob
from concurrent.futures import ThreadPoolExecutor

OPTD = os.environ.get('RS_OPTD', '/home/user/opt_work/opt10')
SIMROOT = os.environ.setdefault('SIMROOT', '/home/user/simwt2')
os.environ.setdefault('ENGAPP', '/home/user/engine2/app')
CACHE = os.environ.get('RSOLVE_CACHE', '/home/user/rsolve_cache')
os.makedirs(CACHE, exist_ok=True)
sys.path.insert(0, OPTD)
_cwd = os.getcwd(); os.chdir(OPTD)
import lopt as L
os.chdir(_cwd)

_BUILD = {}


# lopt.mbatch deletes its result file; keep ours (FXDUMP*) so the trace can be read. Patched once, not per
# thread: a per-thread patch raced (one thread restored os.remove while another's run was still going).
_REAL_RM = os.remove
def _keep_fxdump(p, *a, **k):
    if 'FXDUMP' in str(p) and str(p).endswith('.result.json'):
        return None
    return _REAL_RM(p, *a, **k)
os.remove = _keep_fxdump


def build(boss):
    """the player build the calibration used: SY = the 3-round card build, Kings = the reference player"""
    if boss in _BUILD:
        return _BUILD[boss]
    g = {'__name__': 'rsolve_cfg'}
    cwd = os.getcwd(); os.chdir(OPTD)
    try:
        if boss == 'sy':
            exec(open('sy_val.py').read().split('if __name__')[0], g)
        else:
            exec(open('mega.py').read().split('R1=')[0], g)
    finally:
        os.chdir(cwd)
    _BUILD[boss] = (g['c'], g['LO'])
    return _BUILD[boss]


def _h(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()[:24]


_VER = None


def versions():
    """content hashes of what decides a sim number"""
    global _VER
    if _VER:
        return _VER
    hz = hashlib.sha256()
    for f in sorted(glob.glob(f'{SIMROOT}/harness/combat_sim/engine/*.ts') + glob.glob(f'{SIMROOT}/harness/combat_sim/*.sh')):
        hz.update(open(f, 'rb').read())
    hd = hashlib.sha256()
    for f in sorted(glob.glob(f'{SIMROOT}/harness/combat_sim/data/live/2026-12-14/**/*.json', recursive=True)):
        hd.update(f.encode()); hd.update(str(os.path.getsize(f)).encode())
    pin = open(f'{SIMROOT}/harness/combat_sim/ENGINE_PIN').read().strip() if os.path.exists(f'{SIMROOT}/harness/combat_sim/ENGINE_PIN') else 'e96c577'
    lo = hashlib.sha256(open(f'{OPTD}/lopt.py', 'rb').read()).hexdigest()[:12]
    _VER = dict(engine=pin, harness=hz.hexdigest()[:12], data=hd.hexdigest()[:12], lopt=lo)
    return _VER


def simname(n):
    return 'clear' if n == 'Clear' else n


def _jutsu(line):
    import kit
    return {n for r in line for n in r if n in kit.JUTSU}


def _items(c, lines):
    it = copy.deepcopy(c['items'])
    have = {(v if isinstance(v, str) else (v or {}).get('id')) for v in it.values()}
    need = {n for ln in lines for r in ln for n in r if n in L.REC and L.REC[n].get('itemType')
            and L.REC[n].get('itemType') not in ('WEAPON', 'ARMOR', 'ACCESSORY', 'KEYSTONE') and n not in have}
    free = [f'ITEM_{i}' for i in range(1, 7) if f'ITEM_{i}' not in it]
    used = {n for ln in lines for r in ln for n in r}
    for n in sorted(need):
        if not free:
            for s in [f'ITEM_{i}' for i in range(6, 0, -1)]:
                v = it.get(s); vn = v if isinstance(v, str) else (v or {}).get('id')
                if vn not in used and s not in free:
                    free.append(s); break
        if not free:
            raise RuntimeError('no item slot for ' + n)
        it[free.pop()] = {'id': n, 'quantity': 30}
    return it


NUMRE = r'([\d.]+)'


def parse(tr):
    hits, refl, cmd = [], {}, []
    for st, tx in zip(tr['steps'], tr['texts']):
        mm = re.match(r'r(\d+) w\d+ (.+?): (.+?) \{', st)
        if not mm:
            continue
        r = int(mm[1]); txt = ' | '.join(tx)
        act = L.ID2N.get(mm[3].split(' @')[0], mm[3].split(' @')[0])
        if 'Commander' in mm[2]:
            cmd.append((r, act))
            rf = sum(float(x) for x in re.findall(r'War Commander takes ([\d.]+) reflect damage', txt))
            if rf:
                refl[r] = refl.get(r, 0) + rf
            continue
        h = sum(float(x) for x in re.findall(r'War Commander takes ([\d.]+) damage', txt))
        ab = sum(float(x) for x in re.findall(r'War Commander takes ([\d.]+) afterburn damage', txt))
        hits.append((r, 'Clear' if act == 'clear' else act, h, ab))
    return hits, refl, cmd


def run(boss, lines, seeds=1, maxR=None, tag='rs', threads=4, build_override=None):
    c, LO = build_override or build(boss)
    ver = versions()
    out, todo = {}, {}
    for lab, ln in lines.items():
        ln = [[n for n in r if n != 'basicAttack'] for r in ln]
        R = maxR or len(ln)
        key = _h(ver, c, LO, ln, seeds, R)
        f = f'{CACHE}/{boss}_{key}.json'
        if os.path.exists(f) and not os.environ.get('RS_TRACE'):
            out[lab] = dict(json.load(open(f)), cached=True)
        else:
            todo[lab] = (ln, R, f)
    if not todo:
        return out
    # group lines with the same round cap into players of <= 15 jutsu
    groups = []
    for lab, (ln, R, f) in todo.items():
        need = _jutsu(ln) - set(c.get('injected', []))
        for g in groups:
            if g['R'] == R and len(g['js'] | need) <= 15 and len(g['labs']) < 60:
                g['js'] |= need; g['labs'].append(lab); break
        else:
            groups.append(dict(R=R, js=set(need), labs=[lab]))

    def go(gi):
        g = groups[gi]
        cc = copy.deepcopy(c)
        cc['jutsu'] = sorted(g['js'])
        cc['items'] = _items(c, [todo[l][0] for l in g['labs']])
        P, spec, rows = L.player(cc, LO, f'{tag}{gi}')
        cands = {}
        for lab in g['labs']:
            ln = todo[lab][0]
            sch = {str(r + 1): [({'id': n, 'at': 'toward'} if (n in L.REC and L.ismove(n)) else simname(n)) for n in acts] for r, acts in enumerate(ln)}
            cands[lab] = ('p', sch, [])
        t = f'FXDUMP{tag}_{gi}_{os.getpid()}'
        res = None
        try:
            o = L.mbatch(P, {'p': (spec, rows)}, cands, seeds, g['R'], t, trace=False)
            res = json.load(open(f'{L.W}/{t}.result.json'))
        finally:
            if os.path.exists(f'{L.W}/{t}.result.json'):
                _REAL_RM(f'{L.W}/{t}.result.json')
        trs = {k.split('/')[0]: v for k, v in (res.get('tracesFirstSeed') or {}).items()}
        got = {}
        for lab in g['labs']:
            seedsv = o[lab]['seeds']
            hits, refl, cmd = parse(trs[lab]) if lab in trs else ([], {}, [])
            s1 = [s for s in seedsv if s[0] == min(x[0] for x in seedsv)][0]
            kill = s1[2] if (s1[3] is not None and s1[3] <= 0) else None
            d = dict(seeds=seedsv, kill=kill, hits=hits, reflect=refl, cmd=cmd, missing=[n for n in g['js'] if n not in P[3]],
                     versions=ver)
            if os.environ.get('RS_TRACE'):
                d['trace'] = trs.get(lab)
            json.dump(d, open(todo[lab][2], 'w'))
            got[lab] = dict(d, cached=False)
        return got

    with ThreadPoolExecutor(min(threads, len(groups))) as ex:
        for d in ex.map(go, range(len(groups))):
            out.update(d)
    return out
