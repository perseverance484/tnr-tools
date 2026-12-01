# Timeforged Enigma: jutsu text (DRAFT)

- **Ask:** the director, 2026-12-01: "fitting jutsu and battle descriptions" for Timeforged Enigma's jutsu.
- **Source:** live records read 2026-12-01 ~09:35Z (all hidden, push/701). Effects at level 25.
- **Voice (2026-12-01, the director):** no element lists; effects come through in flavour, matched to live bloodline jutsu (e.g. Queen's Benediction, Ring of Spilled Blood, Phantom Slash, Chrono Stasis): one-sentence descriptions, image then effect as consequence.
- **Voice (base):** `docs/design/jutsu_overhaul/WRITING_STYLE.md` (signature tier: two-sentence battle lines). No numbers,
  no `%jutsu`, no gendered placeholders, `%target` only on OPPONENT jutsu.
- **Status:** DRAFT; final prose is the director's. Nothing written live.

## Paradox Veil (`STLSKJOxjUl6eAPIxtY-Z`), GROUND spiral, range 5
*Live:* user takes 20% less damage; user deals 30% more fire/light/lightning/non-elemental damage; 2 rounds.
*Old text claimed enemy debuffs the jutsu does not apply.*

**Description:** The user winds time into an endless loop around themselves, blunting the blows that reach them and giving their own strikes the weight of a moment landed twice.

**Battle line:** %user bends a band of iron time into an endless loop, and every second around them circles back on itself. Blows aimed at %user arrive late and blunted, while every strike they throw lands twice over.

## Temporal Overclock (`IYv3EwVsJ5xj64vIBXBjj`), SELF
*Live:* 30% more damage given, 20% less damage taken, 2 rounds; Light jutsu cost 10 less AP, 1 round.

**Description:** The user drives the gears of their own time until they run white-hot, hitting harder, shrugging off blows and casting their next technique a beat sooner.

**Battle line:** %user forces the gears of their own time past their limit until they glow white-hot. Teal sparks trail every movement as %user slips between seconds, each strike landing heavier and each incoming blow arriving a moment too late.

## Echo of Tomorrow (`bAfTdgpxBym6Xz_xspifY`), OPPONENT, range 4
*Live:* 40 Light damage; afterburn 30%, 2 rounds; target's Earth/Fire/Lightning/Water/Wind jutsu cost 10 more AP, 1 round.

**Description:** The user's forge hammer lands before it is swung, leaving a burn that flares with every blow and a weight of time that slows the target's next technique.

**Battle line:** %user raises a forge hammer, and %target is already reeling from its echo before the blow is struck. The burn flares again with every hit that follows, while time hardens around %target like cooling iron.

## Event Horizon Grip (`Q8fSfLu4f1FzJ1CqKrgp1`), OPPONENT, range 4
*Live:* 50 Light damage; pull 3 tiles toward the user; wound 25%, 2 rounds.

**Description:** A black singularity hooks the target and drags them to the user, its crushing grip leaving a wound that keeps tearing at them.

**Battle line:** %user closes a fist, and the teal hooks of a black singularity clamp onto %target and drag them toward %user. When the grip lets go, the warped gravity stays lodged in the wound, tearing at %target as time refuses to heal it.

## Chronolock (the director's pick 2026-12-01; record still "Chains of the Lost Hour", rename waits on go) (`EtGuJMgfsYp_YmQad6BQC`), OPPONENT, range 4
*Live:* 40 Light damage; stun 1 round (40 AP); push 4 tiles.
*Old text claimed the target is "weakened and vulnerable" (no such debuff) and left out the push.*

**Description:** The user locks the target inside frozen time, stunning them until the lock bursts and hurls them back across the field.

**Battle line:** %user snaps a molten iron lock shut around %target, and the clock stops dead inside it. When the lock breaks open, time rushes back all at once and hurls %target across the field, still dazed by the moment they lost.

## Bloodline description (extra; the record still says "New bloodline description")
*Live:* +25% fire/light/lightning/non-elemental damage; +10% wind damage taken; -15% fire damage taken.

**Description:** The Timeforged carry a heart like a cracked iron pocket watch, forged in fire and wound with stolen time. Their strikes land heavier and flame struggles to take hold of them, but a sharp wind cuts straight through their iron.

## Event Horizon Grip pull order (checked 2026-12-01, no write)
The director asked for the pull before the damage. The engine already does that whatever the authored tag order:
effects sort by type rank (`util.ts` sortEffects, EFFECT_SORT_RANK: redirection before damage; same type keeps
authored order only), so reordering changes nothing. Damage still lands on the moved target. A barrier between
caster and target at cast still cuts the instant hit by its absorbPercentage (`actions.ts` getBarriersBetween on the
cast-time shortest path, before the pull); the caster's own barriers don't count. Source: studie-tech/TheNinjaRPG
@ 29cd91b5 (engine map pin).

### Follow-up: can the hit skip the wall? (checked 2026-12-01, no write)
No tag setup makes the cast-round hit skip an enemy wall. `actions.ts` ~1079 computes `totalAbsorb` per tile at cast
and stamps it on every effect (`realizeTag`, ~1146). `tags.ts` damageUser ~1452 cuts only instant damage
(`castThisRound && rounds 0`); pierce resolves through the same path (`BARRIER_DAMAGE_TAG_TYPES` = damage, pierce).
Wound (~1783) sizes its ticks from this action's post-absorb damage, so it shrinks too. Every pull-and-hit jutsu
shares this path. Only uncut option: damage with rounds > 0 (residual, not cut, `tags.ts` ~1451), which ticks on the
target's later actions, not on the cast. That is a balance change and the director's call.
