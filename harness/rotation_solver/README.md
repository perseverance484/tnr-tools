# rotation_solver (research build, not review-ready)

Finds the fastest rotation for a PvE boss (built on the War Commander): a guided annealing search and a CP-SAT
bound model propose lines, the offline combat sim (`harness/combat_sim`, engine pin e96c577) checks every one,
and each miss is fixed at its cause. Procedure and rules: `SKILL_DRAFT.md`. Research: the War Commander
solver_research notes.

## Files
- `kit.py` jutsu/item records to actions (tags, potency groups, potency-tag types only)
- `fight.py`, `fight2.py`, `model.py` the round model (realistic and bound modes); `survive.py` player HP
- `cpm.py` CP-SAT bound model (heal crossing, DR walls, wound ticks, dilation, AP, equip caps)
- `heur.py` guided annealing starters (smart ordering, warm starts); `prune.py`, `pools.py`
- `caps.py` the game's jutsu equip limits (live read Dec 16)
- `sim.py` sim runner and cache (keyed by engine, harness and data hashes); `php.py` player HP from traces
- `loop.py` branch and check; `run1.py` entry point; `bench_guide.py` ordering benchmark

## Not reproducible from this repo yet (known debt)
- `sim.py` drives the optimizer layer `lopt.py` (with `core`, `eng`, `catalog`, the live record folder and the
  skill library) from a container folder (`RS_OPTD`), and the combat_sim harness from `SIMROOT`. Those are
  not in this commit. Moving them in is the next Lane A step.
- Paths default to the research container (`/home/user/...`); set `RS_OPTD`, `SIMROOT`, `ENGAPP`,
  `RSOLVE_CACHE`.
- No golden test suite yet (SKILL_DRAFT.md lists the three cases).
