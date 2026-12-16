import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model, prune, heur, loop
from concurrent.futures import ProcessPoolExecutor
boss, T, iters = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
st = loop.load_state(boss)
G0 = model.make(boss, 'bound', st['corr'])
names = list(prune.prune(G0, 3, keep={'Clear'}).keys())
hp = model.make(boss, 'realistic').hp
def job(a):
    g, seed = a
    t = time.time()
    G = model.make(boss, 'realistic', st['corr'])
    n = [0]
    orig = heur.dealt
    def cnt(G_, l):
        n[0] += 1; return orig(G_, l)
    heur.dealt = cnt
    v, ln = heur.anneal(G, T, names, iters=iters, seed=seed, target=hp * 1.03, guide=g)
    return g, seed, v >= hp * 1.03, n[0], round(time.time() - t, 1)
jobs = [(g, s) for g in (0.0, 0.5) for s in range(1, 9)]
with ProcessPoolExecutor(4) as ex:
    out = list(ex.map(job, jobs))
for g in (0.0, 0.5):
    rs = [o for o in out if o[0] == g]
    print(boss, T, 'guide', g, 'hit', sum(o[2] for o in rs), '/', len(rs), 'evals', sorted(o[3] for o in rs), 'secs', sorted(o[4] for o in rs))
