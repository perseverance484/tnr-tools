# Board render request: Branks vs Luminous on the game's own battle screen

Paste everything below the line into Claude Code in the tnr-tools repo.

---

Render 8 actions of the Branks vs Luminous war fight on The Ninja RPG's own battle screen (the game's Pixi combat scene), the same way the Ashutosh vs ShisuiUchiha replay was made. Work on branch `claude/project-thread-g18t87` (pull it first). Push only to that branch, never to main.

## What's already on the branch

- `practice/replays/highlight_2026-11-28_branks_vs_luminous/`
  - `entries.json`: the battle's 35 log entries, as `combat.getBattleEntries` returned them (flavour text trimmed).
  - `frames.json`: the board state after every action (index 0 = start): each fighter's tile, HP, ground zones and the logged lines. Use these HP values and tiles as they are. Don't recalculate any damage.
  - `picks.json`: the 8 actions to render, with their frame index, round, actor, action name, action id and target tile.
  - `visuals.json`: each picked action's animations (appear, static and disappear sheets, frame counts, speed 50 ms, animationScale and animationOffsetY), icons and the two avatars.
  - `fighters.json`, `clip.json`, `move_action_ids.json`: start tiles (Branks G3, Luminous D3), sides, names and the actions that move the caster.
  - `reference/`: the current highlight video and two stills, to show the pacing and what the result is used for.
- `practice/images/highlight_2026-11-28/`: all the art: `fx/` (18 animation sheets, vertical strips with 128 px frames), `icons/` (8), `avatars/` (Branks.gif, Luminous.png).

## How to render

1. If you still have the Ashutosh replay's renderer (renderer.zip from the replay proposal package), start from it. Otherwise clone `https://github.com/studie-tech/TheNinjaRPG` (current main), install its packages, and build a small local page that mounts `createCombatScene` from `app/src/libs/rendering/scenes/combat.ts` with `interactive: false`, `seed` = the battle id `LhD5LAcjVkuL06iQmyHO-`, `viewport.width` 720 and the `advance` preview clock, so every frame is captured at an exact time.
2. Build each step's battle object (`ReturnedBattle`, see `app/src/libs/combat/types.ts`) from `frames.json`: both fighters on their tiles with their HP, the game's default 12 x 10 PvP grid (the log doesn't record the size; every logged tile, columns B to J and rows 1 to 7, fits inside it; A is column 0 and row 1 is latitude 0, as in the Ashutosh replay), background "ground", no weather, noon light. Feed consecutive states so the game's own playback (`app/src/libs/combat/playback.ts`) draws the walks, strikes, hit numbers and HP changes. Attach each picked action's effects with the asset ids and settings in `visuals.json`.
3. Serve every image from the local files above: map each asset's original address to its local copy. Don't load anything from the game's servers, don't call the game's API, and don't sign in anywhere. Everything needed is on the branch.
4. Fighters: the dressed character sprites aren't available (they come from each fighter's looks and gear at battle start, which aren't public). Use the game's own portrait-marker path with the two avatars, as the Ashutosh replay did.
5. Capture with headless Chromium (Playwright) at 20 fps, 720 px wide, transparent-free (the game's own background):
   - `start.png`: the board at frame 0.
   - For each picked action, in order: a folder `NN_<action-slug>/` of PNGs, 2.8 s each (56 frames). Start from the state before the action (`frames[index-1]`) and end on the state after it (`frames[index]`). Let the game play the action's animations at their own speed inside that window.
   - For the last action (Stormblade Arc), add 3.4 s (68 frames) more holding the knockout as the game shows it.
6. Keep the game's own hit numbers, HP bars and labels exactly as the game draws them. Don't add titles, captions or any text of your own; I add the intro, section titles and captions afterwards.

## Output and push

Save everything under `practice/replays/highlight_2026-11-28_branks_vs_luminous/board/`, plus:
- `board.json`: fps, frame size, and for each folder the action name, frame count and the frame where the hit lands.
- `NOTES.md`: a short list of anything you had to assume or reconstruct (grid size, effect timing, facing), and the game commit you rendered with.

If the PNGs together pass 60 MB, also save each folder as a lossless `NN_<action-slug>.mp4` (libx264, crf 0) and commit those instead of the PNGs.

Commit with the message `Board render for Branks war highlight` and push to `claude/project-thread-g18t87`. Then print the folder list with frame counts and anything that didn't work.
