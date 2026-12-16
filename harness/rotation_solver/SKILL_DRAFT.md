---
name: solving-tnr-rotations
description: Finds the fastest TNR boss-fight rotation for a given bloodline, gear, skill tree and meal. A guided search and a CP-SAT model propose lines, the offline combat sim checks every one, and each miss fixes the model at its cause. Returns one line, says whether it was found or proved fastest, and gives the model's error both ways. Use when dauntless asks to solve, optimize or shorten a rotation, find the kill round or fastest clear for the War Commander or another PvE boss, compare gear or tree picks for a boss, or asks whether a kill by round N is possible. Zero live requests.
---

# Solving TNR rotations

Draft (Dec 16). Code: `rsolve/` (to move to tnr-tools `harness/rotation_solver/`, Lane A). Research behind it:
`solver_research/SKILL_RESEARCH.md`. Sim procedure: the simulating-tnr-combat skill.

## Rules (his words, not negotiable)

- The game code is never changed or asked to change. The sim runs the pinned engine; it is never patched.
- "Please verify all statements, claims or assumptions against source." Every number on a card is a sim number.
  "We present the numbers as they appear": no model numbers, no formula maths, on a card.
- Locks from the request are hard: the player's own tree unless he unlocks it ("I told you no skill tree
  rework"), forbidden jutsu (no Gaze into Yomi in Kings lines), no defensive tree boosts, no sloth.
- "Just give me the card without the tree": a tree the solver picked is marked as the suggested tree, never
  shown as the player's build.
- Every card compares round by round with the reference log, read from the log itself, and has a
  "Changes from your log" line. A rotation that matches the log is never called new.
- No damage into his heal wall without a Clear first, no dead rounds, no wasted AP. Every action in the line
  must be needed: the ablation step below drops any that aren't.
- The player survives: "Never send me into battle missing hp". A line the player dies in is not a line.

## Game limits the solver enforces

- Jutsu equip limits, read live from `misc.getJutsuEquipLimits` (unranked, Dec 16): 40 AP 8, barrier 1,
  consume 1, event 2, forbidden 1, heal 3, parry 1, poison 1, residual 4, seal 1, shield 2, siphon 1, stun 2,
  summon 1. The combat lobby drops jutsu past a cap. Jutsu the tree injects do not count. (`caps.py`)
- "Forbidden" is the jutsu record's own `jutsuType: FORBIDDEN`.
- Jutsu that need a bloodline item the build doesn't carry are dropped (`model.item_ok`).
- Shared cooldown and potency groups (tree potency and jutsu potency keep the larger; meals add on top).

## Procedure

1. Write the request: boss, build (gear, items, tree locked or free, meal), forbidden jutsu, round cap T.
2. `python3 run1.py <boss> <T> <n> <cp_seconds> [hint]` with `RS_STARTS` set to known lines (for example the
   T+1 kill) to warm-start the search. It runs, in order:
   - **Guided starters** (`heur.py`): simulated annealing over whole lines, scored by the realistic model and
     player survival. Half of all moves draw actions by weight: each (action, round) that has been part of a
     new best line gains weight; the other half stay uniform, so nothing is ruled out. Starters stop as soon
     as a line reaches the kill with 3% to spare and go straight to the sim.
   - **CP-SAT** (`cpm.py`): an optimistic bound model proposes the top lines at round T, hinted with the best
     starter, every simmed failure cut. A pruned pool is tried first; a "no kill by T" from the pruned pool
     is always re-run on the full pool before the wall is called.
   - **Sim check** (`sim.py`): seed 1 capped at T; a kill goes to 10 seeds. Hits are compared one by one; a
     sim hit above the bound is a miss and is fixed at its cause (`loop.py`), never by tuning a factor.
3. Ablate the found line: remove each action in turn and re-sim (3 seeds, cap T). Drop any action whose
   removal still kills by T and doesn't cost survival. Report what each kept action is for.
4. Compare round by round with the reference log (re-read the log; never from memory or a scratch file).
5. Report: the line, the kill round, seeds, player HP left, found or proved, and the model's worst over- and
   under-guess against the sim.

## Found vs proved

"Proved fastest at T" needs all of: the bound never fell below the sim on any check (worst under-guess
< 1.0), the full-pool CP returned OPTIMAL with no line reaching 0 HP at T-1, and the sim confirms the kill at
T on 10 seeds. Otherwise it is "found", with the gap stated.

## Measured facts the model relies on (War Commander, engine e96c577)

- Heal 2,292.5 plus 40% DR for 4 rounds, on his turn when he starts it under half; ticks land after the heal
  check, so a tick that crosses half is seen next round.
- Guard with no R1 mover; Swipe close R3 / far R4, -30% stats added inside the stat with stat buffs.
- Afterburn from the next round; recoil = active rate x hit; lifesteal 5% from gear, Ink of the Void 20%.
- Potency only boosts the engine's potency tag types; wound is not boosted.
- Static hits: sim/model ratio fitted per boss (`static_f`).
- The sim spends spare R1 AP walking toward him (10 AP a hex). R1 with a move, or 80 AP or less, means he attacks in R1 and Swipes in R3; a full 100 AP R1 with no move means he walks in and Swipes in R4 (82 of 82 cached runs). What R1 aims at him does not matter.
- Compare model and sim at the sim's own heal round (`heal_at`). A bound model that heals a round early shows false misses; fix the round, not the factor.

## Test cases (before any write-up)

1. SY, T=3: returns a line the sim kills in R3, 10/10.
2. Kings, Yomi barred: returns a line no slower than R7, 10/10, player alive.
3. Kings, T=5: "no line found" or a proof, never a fake kill.
