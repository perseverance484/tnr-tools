#!/usr/bin/env python3
"""Ghost Ship (Skyglass) pyramids -> special quests started by using their chart. HIDDEN BUILD: run only on the
director's go card for this job.

    python3 push/ghost_ship_special.gen.py --live DIR [--only QUEST_ID ...] [--out PATH]
        -> push/731_ghost_ship_special_quests.json (default)

Ask (dauntless, 2026-12-10 02:29Z): "change all ghost ship pyramids to special quests that are taken by consuming the
item. Will have to figure out what to do about the core rot interaction".

DIR holds fresh, full, unfiltered live reads taken under the run lock right before the run, one file per record:
quest_<id>.json (quests.get) for every run in RUNS and both steep quests, and item_<id>.json (item.get) for every
trigger item. Every edit is rebuilt from those reads, so nothing a read did not show is overwritten. Reads older than
the last edit to any of these records are stale: take them again.

What it writes (in place, no new records):
  phase 1  every trigger item: itemType CONSUMABLE, destroyOnUse true, one noncombatquest effect that starts its run,
           and one line added to its description saying how to start it. Until phase 2 lands, using one is refused
           before anything is spent (routers/item.ts: "This item must grant an existing Special quest"), and the
           Battle Arena still starts the run with the chart as its entry item.
  phase 2  every run in RUNS: questType battlepyramid -> special, content.isolated -> false, and its trigger item taken
           out of content.entryItems (using the item already spends one; leaving it would charge two). Any other entry
           item stays (Spoiled Hold's 2 Core Rot, the Mother's other three shards).
  phase 3  both old steep quests hidden, full content resent as live has it (their charts no longer start them).

Core Rot (option C, the director's pick 2026-12-10 02:49Z: "Drop steeping. Proceed"): the Last Heading and the
Reliquary Seal can carry only one quest effect (routers/item.ts: "questEffects.length > 1" is refused), and today that
effect starts steeping. It now starts the run instead, like every other chart, and both steep quests are hidden. The
tainted charts (The Rotted Heading, the Rotted Reliquary Seal) then come only from drops.
Do not hand-edit the output.
"""
import argparse
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(ROOT, "push", "731_ghost_ship_special_quests.json")
ROT = "KuqLeFB12BdB-0s5O1udk"  # Core Rot

# quest id: (run name, trigger item id, trigger item name). Live list read 2026-12-10 ~02:40Z (quests.getAll, 25 visible
# battlepyramids; each entry item checked by item.get). Hidden test copies (The Whole Wreck, The Mother of Echoes
# (Practice), Okabe Hull Test) are left alone.
RUNS = {
    "BDUY4nScGzYiZoHGkmkxP": ("The Broken Stern", "KR5-rVmqtAWeMzpE52aE7", "Chart of the Broken Stern"),
    "ktVUByCZUfREmWYsvPtzQ": ("The Split Hold", "I09yVwwnSQK8YE2vkdl1l", "Chart of the Split Hold"),
    "pCFFWT8ZNDMfXCrvR-0hk": ("The Drowned Cradle", "oQcPHpr0sqmWHfaJPR4T_", "Chart of the Drowned Cradle"),
    "dnzL-bDrAEVXrKB5xariu": ("The Night Watch", "yE8TwzygWZSNoZD5x97rW", "Watch Roster"),
    "pFQBaJxU_8RSvSi4Kir1Z": ("The Low Tide Run", "H1s2IwtZ5JqgPEoJ55IVj", "Tide Chart"),
    "x7ByC_5ssbpibxTB60Ag1": ("The Rotted Galley", "rztQVUjxTLRpyEPb3yrr6", "Chart of the Rotted Galley"),
    "CgwAVCyZLgNQtEnqgLxxv": ("The Buried Cache", "nbLC37UzBamthKXvZsgQB", "Chart of the Buried Cache"),
    "-_1MdlGp-gxdiWKb6Bf3V": ("The Flooded Stores", "FuQzaFNlpyOUGlO5BtjyX", "Chart of the Flooded Stores"),
    "-bZ_ZoI6yrUJ_LKT9R5zm": ("The Quarantined Archive", "cRZT41zm5vhPTQwwn8vtv", None),
    "iRMyb0WN_ip--EDbvAgLc": ("The Spoiled Hold", "7tC2tkIuOJpMZ_YkMYDKv", "Chart of the Spoiled Hold"),
    "liljq0yVXWTSna4X6dZE1": ("The Captain's Watch", "aHFNuo5RkKpDcaOBLIKiu", None),
    "UGHSuhi83C3wRtH3FD4Eu": ("The Drowned Foundry", "pY-0O5Gs2n89pf0kYb5J2", "Chart of the Drowned Foundry"),
    "0_wTZMTqvxM-gvl_s1s7c": ("The Trophy Hold", "JvrytTOdR1voVCoo3fckK", "Ledger Page: The Trophy Hold"),
    "5y9wAYELSdNa8Jgim1sgD": ("The Overgrown Stores", "nLG6TK48xlyZ_t9R28QsY", "Stores Manifest: The Overgrown Stores"),
    "C1JPScsgSMcVXQUfuFgcs": ("The Ore Vault", "9j4IErGW1gmZ-5FNjZMEQ", "Stores Manifest: The Ore Vault"),
    "UO65dN640MgAbNBBopTVI": ("The Bloom Cellar", "7Sz2ttMScKH8b10XYS12I", "Stores Manifest: The Bloom Cellar"),
    "vMh6SDID0XTrVJ0f1QmFD": ("The Snare Room", "6QgcnW0v6gZeHY474BjR0", "Ledger Page: The Snare Room"),
    "ww_baSsbBet0mx7MK52yI": ("The Bone Store", "uu6ETQimuBJ69jwr76IIi", "Ledger Page: The Bone Store"),
    # Four shards enter; one has to be the one used. Draft pick: the Crown (Crownhold drops it 100%, the last run
    # before her). The other three stay entry items.
    "IBPNwhAzlAJPXoeEnp8gW": ("The Mother of Echoes", "4UNvgWIDGD9QpNVtLr1aM", "Shard of the Crown"),
    "F2eGqpysfQ02E6pXvKqJJ": ("The Glass Nursery", "VuTcs22ieSdQY0cEu8Fyt", "Chart of the Glass Nursery"),
    "fqqpkcp_L4oOsC6yyodlk": ("Crownhold", "jCJv4N3JSiihuqnK0jJ7t", "Lastlight Lantern"),
    "FsuXzvaqr_R25p8cEkxoK": ("The Rotted Reliquary", "2sGi5SZXh2UutHmM-mIMD", "Rotted Reliquary Seal"),
    "H9YInJtnzKCOEMv-sNgzP": ("The Fall", "s1mYHuKqw2YuzIzxVwU-_", "The Last Heading"),
    "ozDN-G6nGFXGgKuPZ04Gr": ("The Burning Heading", "U2yJbBM6_N1xBBf0ez96F", "The Rotted Heading"),
    "yZoR_dPSdg8ksO77gDH_A": ("The Sealed Reliquary", "sVqDdYUJIxxRYbmKbbxo0", "Reliquary Seal"),
}
# run quest id: (steep quest id, tainted chart id). Read 2026-12-10: each chart's one effect starts its steep quest.
STEEP = {
    "H9YInJtnzKCOEMv-sNgzP": ("4-17vMCMer_Zzjcc9xNa6", "U2yJbBM6_N1xBBf0ez96F"),
    "yZoR_dPSdg8ksO77gDH_A": ("BJS92SXdrLa213PgnGs0V", "2sGi5SZXh2UutHmM-mIMD"),
}
ENTRY_NAMES = {ROT: "Core Rot", "uKnlqlfyE_k1QjLuaVml_": "Shard of the Keel", "KHGZAfQFosLQJ29AN2ymC": "Shard of the Tide",
               "cGrmhfe88ACBvFk2XqvSu": "Shard of the Ledger", "4UNvgWIDGD9QpNVtLr1aM": "Shard of the Crown"}
OLD_STEEP_LINE = "<br><b>Steep it:</b> use it from your inventory: 3 Core Rot → a Legendary chart."


def load(d, kind, rid):
    p = os.path.join(d, f"{kind}_{rid}.json")
    if not os.path.exists(p):
        sys.exit(f"missing live read {p}")
    with open(p, encoding="utf-8") as f:
        rec = json.load(f)
    if rec.get("id") != rid:
        sys.exit(f"{p}: id {rec.get('id')!r} is not {rid}")
    return rec


def quest_effect(template, quest_id, quest_name):
    e = copy.deepcopy(template)
    e.update({"type": "noncombatquest", "questId": quest_id, "description": f"Starts {quest_name}"})
    return e


# The live effect shape on the Last Heading and the Reliquary Seal (item.get 2026-12-10), questId swapped per item.
EFFECT_TEMPLATE = {"type": "noncombatquest", "power": 1, "target": "INHERIT", "questId": "", "appearSfx": "",
                   "direction": "offence", "calculation": "static", "description": "", "disappearSfx": "",
                   "powerPerLevel": 0, "animationScale": 1, "appearAnimation": "", "staticAnimation": "",
                   "staticAssetPath": "", "disappearAnimation": ""}


def take_trigger(entry, trigger, where):
    """Drop one unit of the trigger from entryItems; every other entry stays as live has it."""
    out, hit = [], 0
    for g in entry:
        ids = g.get("ids") or []
        if trigger in ids:
            if ids != [trigger]:
                sys.exit(f"{where}: trigger {trigger} shares an entry group with {ids}; rebuild by hand")
            hit += 1
            n = int(g.get("number", 1)) - 1
            if n > 0:
                out.append({**g, "number": n})
            continue
        out.append(copy.deepcopy(g))
    if hit != 1:
        sys.exit(f"{where}: trigger {trigger} found in {hit} entry groups, expected 1")
    return out


def build(live, only):
    items_q, items_i, items_h = [], [], []
    for qid, (qname, trig, _tname) in RUNS.items():
        if only and qid not in only:
            continue
        q = load(live, "quest", qid)
        it = load(live, "item", trig)
        where = f"{qname} ({qid})"
        if q.get("name") != qname:
            sys.exit(f"{where}: live name is {q.get('name')!r}")
        if q.get("questType") != "battlepyramid":
            sys.exit(f"{where}: questType is {q.get('questType')!r}, not battlepyramid (already converted?)")
        if q.get("consecutiveObjectives") is not True:
            sys.exit(f"{where}: consecutiveObjectives is not true")
        content = copy.deepcopy(q["content"])
        content["isolated"] = False
        content["entryItems"] = take_trigger(content.get("entryItems") or [], trig, where)
        steep = None
        if qid in STEEP:
            steep = load(live, "quest", STEEP[qid][0])
            if steep.get("questType") != "special":
                sys.exit(f"{steep.get('name')}: steep quest is {steep.get('questType')!r}, not special")
            if content["entryItems"]:
                sys.exit(f"{where}: unexpected other entry items {content['entryItems']}")
        notes = ["isolation off", f"{it.get('name')} out of entry"]
        if steep:
            notes.append("its chart no longer steeps")
        items_q.append({"entity": "quest", "slot": "edit", "targetId": qid, "phase": 2,
                        "name": f"{qname}: battlepyramid -> special; " + "; ".join(notes),
                        "data": {"questType": "special", "content": content}})

        # The item that starts it.
        iwhere = f"{it.get('name')} ({trig})"
        if steep:
            fx = it.get("effects") or []
            if it.get("itemType") != "CONSUMABLE" or len(fx) != 1 or fx[0].get("questId") != STEEP[qid][0]:
                sys.exit(f"{iwhere}: expected one effect starting {STEEP[qid][0]}")
        else:
            if it.get("itemType") != "OTHER" or (it.get("effects") or []):
                sys.exit(f"{iwhere}: expected an OTHER item with no effects, live is {it.get('itemType')} "
                         f"with {len(it.get('effects') or [])} effect(s)")
        for k, want in (("target", "SELF"), ("method", "SINGLE"), ("preventBattleUsage", True)):
            if it.get(k) != want:
                sys.exit(f"{iwhere}: {k} is {it.get(k)!r}; a quest item needs {want!r}")
        desc = it.get("description") or ""
        rest = [ENTRY_NAMES.get(g["ids"][0], g["ids"][0]) + (f" ×{g['number']}" if g["number"] > 1 else "")
                for g in content["entryItems"]]
        line = "<br><b>Use it</b> from your inventory to start the run" + (
            f"; it also takes {', '.join(rest)}." if rest else ".")
        if steep:
            if OLD_STEEP_LINE not in desc:
                sys.exit(f"{iwhere}: the old steep line is not in the description; rewrite it by hand")
            desc = desc.replace(OLD_STEEP_LINE, line)
        else:
            desc += line
        items_i.append({"entity": "item", "slot": "edit", "targetId": trig, "phase": 1,
                        "name": f"{it.get('name')}: use starts {qname}",
                        "data": {"itemType": "CONSUMABLE", "destroyOnUse": True,
                                 "effects": [quest_effect(EFFECT_TEMPLATE, qid, qname)], "description": desc}})
        if steep:
            items_h.append({"entity": "quest", "slot": "edit", "targetId": STEEP[qid][0], "phase": 3,
                            "name": f"{steep.get('name')}: hide (its chart now starts {qname}; steeping dropped)",
                            "data": {"hidden": True, "content": copy.deepcopy(steep["content"])}})
    return items_i + items_q + items_h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--only", nargs="*", default=None, help="limit to these run quest ids (tests)")
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    only = set(a.only) if a.only else None
    items = build(a.live, only)
    note = ("push/731, LIVE when run (in-place edits, nothing created): Ghost Ship pyramids become special quests "
            "started by using their chart; steeping dropped, both steep quests hidden (Core Rot option C, "
            "the director's pick). Run only on the director's go card. Built from live reads in " + os.path.basename(
                os.path.normpath(a.live)) + ". Generated by push/ghost_ship_special.gen.py; do not hand-edit.")
    if only:
        note = "TEST BUILD (--only), NOT FOR RUNNING. " + note
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"_note": note, "items": items}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{a.out}: {len(items)} items")


if __name__ == "__main__":
    main()
