# Board render notes: Branks vs Luminous

Rendered with the game's own combat scene (`createCombatScene`, `app/src/libs/rendering/scenes/combat.ts`) from `studie-tech/TheNinjaRPG` main at commit `ad349da8e17d62763126857d12fcc8278328671b` (2026-11-27). The game's source was not modified. The Ashutosh renderer was not available, so a small local page was built around the scene. No game server, API or sign-in was used.

## Setup

- Scene: `interactive: false`, seed `LhD5LAcjVkuL06iQmyHO-`, viewport width 720, noon light (`cycleEnabled: false`, `lightDate: null`), no weather, background `ground`, sound off.
- Frames are 720 x 467 PNGs (the field's own height for a 12 x 10 grid) at 20 fps.
- **Clock: Playwright's virtual clock instead of `advance`.** With `advance` set, the scene treats playback as instant and draws no hit numbers (`combat.ts`: `instant = … || !!options.advance`, and hits only when `!options.advance`). So the scene ran on its normal live path, and Playwright's clock was paused and moved forward exactly 50 ms per captured frame. The game draws at a 16 ms cadence inside each step, so every frame is still taken at an exact scene time.
- Each clip is a fresh scene. It opens on `frames[index-1]`, settles for 2.5 s, then captures. At frame 6 (0.3 s) the next state `frames[index]` arrives with one playback step (`battle.playback`, as the server sends it), and the game's own playback draws the walk, strike, hit numbers and HP change.

## Assumed or reconstructed

- **Grid:** 12 x 10, the game's default PvP size (`getDefaultBattleSizes`). Column A = 0, row 1 = latitude 0.
- **Fighters:** the game's marker-and-avatar path, since dressed sprites aren't public. The marker ring is black because the battle has no village data. Chakra and stamina aren't in the log, so those bars are shown full. HP and tiles come from `frames.json` unchanged.
- **Facing:** left to the game. A marker fighter's avatar faces `avatarFacing: "left"` and the game flips it when it moves.
- **Strike cue:** jutsu use `spellcast` and items (Bloodthorn Kunai, Night's Testament) use `thrust`. Marker fighters have no cue animation, so in the game the hit lands as soon as the fighter has finished moving.
- **Hit numbers:** taken from the action's own log lines ("X takes N damage" / "X heals N HP"), one number per line, the way the game shows logged lines. Nothing was recalculated.
- **Effects:** each picked action's sheets from `visuals.json`, as game assets of 50 ms frames, with its `animationScale` and `animationOffsetY`.
  - Damage-type effects (damage, elemental damage, pierce) play their appear sheet once on the victim's tile.
  - Lasting effects (stun, afterburn, wound, damage-given buff, reflect) sit on their fighter as the appear sheet followed by the loop. Self buffs (Voltari's damage boost, Stormblade Arc's reflect) go on the caster; the rest go on the victim.
  - A lasting effect stays from its cast until the rounds in its log line run out (all say 2 rounds). So earlier picks' loops show in later clips: Lightning Release's stun in Voltari and Great Fire Annihilation; Element Divine, Bloodthorn Kunai and Shrapnel Clone Barrage loops in the killcam clips. The tags in `frames.json` can't tell which action a stacked tag came from, so they weren't used for this.
  - No disappear sheet plays, because no lasting effect ends inside a clip window.
- **Only picked actions' visuals are drawn.** Effects from actions that aren't in the 8 picks (for example the decrease-damage zone on E4) have no art data and aren't shown.
- **Terrain art:** 17 of the game's terrain material and scenery textures aren't in the repo, so they weren't loaded. The game then uses its built-in fallback colours for those materials and leaves out the scenery props. The tile layout (grass, sand, water) is still the game's own, from the seed. The marker, avatar mask, tombstone and default avatar images came from `practice/images/` in this repo (branch `claude/project-thread-8m5wqv`).
- **Knockout:** Stormblade Arc's folder has 124 frames: the 56-frame clip plus 68 frames holding the knockout (from frame 56) as the game shows it, with Luminous at 0 HP.
- **Files:** the PNG frames came to 193 MB, so each clip is committed as a lossless MP4 instead (`NN_<action-slug>.mp4`, libx264 `-crf 0`, 20 fps). Pixel format `yuv444p` keeps full colour resolution, but the RGB to YUV conversion can shift a colour value by about one step. `start.png` is a PNG.
