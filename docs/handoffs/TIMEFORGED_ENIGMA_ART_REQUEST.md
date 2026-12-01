# Art request: Timeforged Enigma bloodline image and 5 jutsu icons

- **For:** the director's image-generation sessions (ChatGPT), one asset per new conversation
- **From:** Claude, at the director's request (2026-12-01: "Lets make art for the time forged enigma bloodline and its jutsu")
- **Status:** PROPOSAL. 2026-12-01: all 6 images received and exported (0 preflight errors): bloodline, Temporal Overclock, Paradox Veil, Echo of Tomorrow, Event Horizon Grip, and the padlock for Chains of the Lost Hour (working rename "Lock of the Lost Hour", the director's call to use a Lock name). Awaiting the director's go. Nothing uploaded.
- **Protocol:** `docs/workflows/ISOLATED_ART_GENERATION.md`. Spec: `skills/producing-tnr-art/data/25x_DATA_art_spec.json`
  (bloodline image = `ICON`, transparent; jutsu icons = `JUTSU_ICON`, designed opaque background allowed).
- **Live-game requests/writes:** read-only (records read 2026-12-01 ~09:35Z). Nothing uploads until the director says go.
- **Delivery:** raws to `art/timeforged_enigma/raws/`, exports to `art/timeforged_enigma/exports/`.

## 1. Why

Timeforged Enigma (`mOBVl90uPlid84d4p2Ovg`, hidden, rank A) still uses the default bloodline image. Its 5 jutsu
(recreated hidden 2026-12-01, push/701) borrow the icons of their twins on the Forsaken King's King's Time Dial path,
which match the King's radiant gold art. The director wants Timeforged to have its own identity, not the King's look.

## 2. Theme (proposal): the Timeforge

Time hammered like hot iron. The Timeforged strike moments on an anvil: blackened iron clockwork with molten forge-orange
seams, struck through by cold teal time-light (the enigma). Fits the record: the bloodline boosts fire, light and
lightning, resists fire, and every jutsu deals Light damage.

- **Palette:** blackened iron `#1c1f24` / gunmetal `#3a3f47`; forge orange `#ff6a1a` with white-hot cores; teal
  time-light `#2ee6d6` over deep teal-black `#0b1a1e`.
- **Never (keeps it apart from the King and Sands of Time):** gold metal or gold glow, diamond/rhombus glyphs, filigree,
  hourglasses, sand, eyes, clock numerals, text, kanji, runes, frames, borders, people, faces, hands.

## 3. Targets and reserved silhouettes

| # | Record (id) | What it does at level 25 (live) | Reserved silhouette | Filename |
|---|---|---|---|---|
| 0 | Timeforged Enigma bloodline (`mOBVl90uPlid84d4p2Ovg`) | +25% fire/light/lightning/non-elemental damage; +10% wind damage taken; -15% fire damage taken | a cracked blackened-iron pocket watch, lid open, teal light for a face, impossible hands | `bloodline_timeforged_enigma_v1.webp` |
| 1 | Paradox Veil (`STLSKJOxjUl6eAPIxtY-Z`) | ground spiral; user: 20% less damage taken, 30% more fire/light/lightning/non-elemental damage, 2 rounds | a Möbius loop of teal time-light with a forged iron edge | `timeforged_paradox_veil_jutsu_icon_v1.webp` |
| 2 | Temporal Overclock (`IYv3EwVsJ5xj64vIBXBjj`) | self: 30% more damage given, 20% less damage taken, 2 rounds; Light jutsu cost 10 less AP, 1 round | one overheated iron gear, teeth glowing molten, ghosted teal clock hands | `timeforged_temporal_overclock_jutsu_icon_v1.webp` |
| 3 | Echo of Tomorrow (`bAfTdgpxBym6Xz_xspifY`) | target: 40 Light damage, afterburn 30% 2 rounds, their Earth/Fire/Lightning/Water/Wind jutsu cost 10 more AP, 1 round | diagonal: a raised forge hammer over an anvil already glowing and throwing sparks, a teal ghost of the hammer resting on it (hammer-and-anvil chosen 2026-12-01 after two spears, a rewind arc and a meteor concept were rejected) | `timeforged_echo_of_tomorrow_jutsu_icon_v1.webp` |
| 4 | Event Horizon Grip (`Q8fSfLu4f1FzJ1CqKrgp1`) | target: 50 Light damage, pulled 3 tiles toward the user, wound 25% 2 rounds | round: a black singularity with a thin molten rim and teal hooks (kept 2026-12-01: reads apart from Temporal Overclock at 32 px by its black centre; sideways-tear prompt is the fallback) | `timeforged_event_horizon_grip_jutsu_icon_v1.webp` |
| 5 | Chains of the Lost Hour (`EtGuJMgfsYp_YmQad6BQC`) | target: 40 Light damage, stunned 1 round (40 AP), pushed 4 tiles | front-on symmetrical iron padlock with molten cracks, a frozen clock hand sealed in teal light where the keyhole would be (redo 2026-12-01; first try rejected as a jumble; rename "Lock of the Lost Hour" offered) | `timeforged_lock_of_the_lost_hour_jutsu_icon_v1.webp` |

Every prompt carries the other five silhouettes as text exclusions. Never attach the King's Time Dial icons or any
Forsaken King art to a generation.

## 4. Order and references

1. Bloodline image first, no reference. Once approved it is the identity reference.
2. Temporal Overclock second (the most concrete object), attaching the approved bloodline image as **palette and
   material only**. Once approved it locks the jutsu-icon rendering.
3. The other four, each in a new conversation, attaching the bloodline image (palette/material only) and the approved
   Temporal Overclock icon (rendering only).

The copy-ready prompts are in `TIMEFORGED_ENIGMA_PROMPTS.md` next to this file.
