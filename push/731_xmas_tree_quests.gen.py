#!/usr/bin/env python3
"""Christmas Tree quests: the White Christmas Tree's daily quests, all HIDDEN until the event opens.

    python3 push/731_xmas_tree_quests.gen.py build                               # write push/731: create both quests (hidden)
    python3 push/731_xmas_tree_quests.gen.py attach --stocking <id> --snowball <id>   # write push/731_tree_pool_upsert.json

Design of record: /mnt/project-files/tnr/events/christmas_caches/DESIGN.md section 4 (Stocking Stuffers daily, level 1+,
collect ornaments, Holiday Stocking; Snowball Fight daily, level 50+, throw a Snowball in battle, Yuletide Gift Box;
The Naughty List weekly, level 70+, defeat Krampus, Krampus' Secret Stash). The director, 2026-12-07: "Need to attach
the quests to the christmas tree". The Naughty List waits on the Krampus AI, which is not built yet.

Source pin 2544f85:
- collect_item completes on arrival even with collectItemIds [] (libs/quest.ts ~912: an empty array is truthy, and
  add_item of [] grants nothing), so the ornaments are quest markers only, no item.
- use_specific_item_combat counts +1 per battle per distinct item used, on any outcome (libs/combat/settlement.ts
  ~1229 and the tracker note there). value 3 = a Snowball thrown in 3 fights.
- A hidden quest is skipped for normal players when an NPC rolls its pool (libs/quest/availability.ts hideCheck), so
  attaching the hidden quests to the live tree changes nothing players see until they are unhidden.

Flagged for the director: pool 50/35 (the remaining 15 is reserved for The Naughty List, so until it exists 15% of
rolls give nothing); reward_exp 0 (caches only); Snowball Fight needs 3 fights, either the shop Snowball or the
event's Packed Snowball counts; scene "Frozen Village Square" and the ornament map marker (Holiday Stocking icon) are
PLACEHOLDERS, no tree art exists. Do not hand-edit the output.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NANO = re.compile(r"^[A-Za-z0-9_-]{21}$")

PLACEMENT = "N96HuqxVcbjJ9rmenJxP_"  # White Christmas Tree, sector 555 (live read 2026-12-07)
TREE_AI = "4lX7yOmI-UDRJs_fOzvBC"
SECTOR = 555
SCENE = "avDeI_BKTzCclqDx1BZD6"  # PLACEHOLDER: "Frozen Village Square" (TheSilentBellsofWinter)
STOCKING = "AA4Z3RgEfgkvpDWfyMsVx"  # job 730, hidden
GIFTBOX = "DcclX2E-WaaCgdJL8wHsR"  # job 730, hidden
STOCKING_ICON = "https://bbenpyo9uu.ufs.sh/f/0tzd8oDeiVIzjkwoLmImc39ZTe6WMYKBx5v7QSbuFdLykit8"
GIFTBOX_ICON = "https://bbenpyo9uu.ufs.sh/f/0tzd8oDeiVIzEllnoM7jK2JvnHgLOldXB4NmbqQcF6a89ZUi"
SNOWBALL_SHOP = "Hr6o8rw1_J5V4u05mjsI5"  # live shop Snowball
SNOWBALL_PACKED = "wVsAsp1Hrgz8BiAb5g5X-"  # job 730, hidden
POOL = {"stocking": 50, "snowball": 35}  # 15 reserved for The Naughty List
THROWS = 3
LIVE_PLACEMENT = {"id": PLACEMENT, "updatedAt": "2026-12-04T18:56:58.235Z", "aiTemplateUserId": TREE_AI,
                  "interactionType": "FRIENDLY", "isActive": True, "sectorType": "specific",
                  "locationType": "specific", "sectorList": [], "sector": SECTOR, "longitude": 13, "latitude": 13,
                  "wanderRadius": 0, "spawnCount": 1, "groupMin": 1, "groupMax": 1, "habitats": [],
                  "wildOnly": False, "mapScale": 135, "questPool": []}  # live read 2026-12-07


def ornament(i, nxt, text):
    return {"id": f"c{i}", "task": "collect_item", "item_name": "Fallen Ornament", "collectItemIds": [],
            "delete_on_complete": False, "collect_time_minutes": 0, "sectorType": "specific",
            "locationType": "random", "sector": SECTOR, "longitude": 0, "latitude": 0, "sectorList": [],
            "hideLocation": False, "image": STOCKING_ICON, "sceneBackground": SCENE, "sceneCharacters": [],
            "description": text, "nextObjectiveId": nxt}


def stocking_objectives():
    return [
        {"id": "d_ask", "task": "dialog", "sceneBackground": SCENE, "sceneCharacters": [],
         "overworldPlacementId": PLACEMENT,
         "description": "The wind came through the square last night and shook the White Christmas Tree. Three of its "
         "ornaments are lying somewhere in the snow nearby, and a stocking hangs from the lowest branch, waiting for "
         "whoever brings them back.",
         "nextObjectiveId": [{"text": "Find the ornaments", "nextObjectiveId": "c1"}]},
        ornament(1, "c2", "A glass ornament glints in the snow, still in one piece."),
        ornament(2, "c3", "The second one has rolled under a bench. It is a little chipped, but it still shines."),
        ornament(3, "w_done", "The last ornament is the star's little cousin, half buried in a drift."),
        {"id": "w_done", "task": "win_quest", "sceneBackground": SCENE, "sceneCharacters": [],
         "description": "You hang the ornaments back where they belong, and the tree glows a little brighter. The "
         "stocking on the lowest branch is yours.",
         "reward_exp": 0, "reward_items": [{"ids": [STOCKING], "number": 100, "quantity": 1}]},
    ]


def snowball_objectives():
    return [
        {"id": "d_ask", "task": "dialog", "sceneBackground": SCENE, "sceneCharacters": [],
         "overworldPlacementId": PLACEMENT,
         "description": "A gift box sits under the White Christmas Tree with a tag on it: for whoever starts the "
         f"best snowball fight. Throw a Snowball in {THROWS} fights and it is yours.",
         "nextObjectiveId": [{"text": "Grab a snowball", "nextObjectiveId": "s_throw"}]},
        {"id": "s_throw", "task": "use_specific_item_combat", "useItemIds": [SNOWBALL_SHOP, SNOWBALL_PACKED],
         "value": THROWS, "sceneBackground": SCENE, "sceneCharacters": [],
         "description": f"Throw a Snowball in {THROWS} fights. Any fight counts, win or lose.",
         "nextObjectiveId": "w_done"},
        {"id": "w_done", "task": "win_quest", "sceneBackground": SCENE, "sceneCharacters": [],
         "description": "Your sleeves are soaked and your cheeks are red, and the gift box under the tree has your "
         "name on it now.",
         "reward_exp": 0, "reward_items": [{"ids": [GIFTBOX], "number": 100, "quantity": 1}]},
    ]


def quest_data(name, desc, success, icon, level, objs):
    return {
        "name": name, "description": desc, "image": icon, "questType": "overworld", "questRank": "D",
        "successDescription": success,
        "retryDelay": "daily", "attemptDelay": "none", "consecutiveObjectives": True, "hidden": True,
        "requiredLevel": level, "maxLevel": 100, "maxAttempts": 100, "maxCompletes": 20,
        "prerequisiteQuestId": None, "tierLevel": None, "requiredVillage": None, "requiredBloodlineId": None,
        "startsAt": None, "endsAt": None,
        "content": {"objectives": objs, "sceneBackground": SCENE, "sceneCharacters": [],
                    "entryItems": [], "isolated": False, "rewardMode": "all", "rewardPickCount": 1, "reward": {}}}


STOCKING_DESC = ("The wind has shaken three ornaments off the White Christmas Tree. Find them in the snow around the "
                 "tree and hang them back up, and the stocking on the lowest branch is yours.<br><br><i>Ask at the "
                 "White Christmas Tree (sector 555). Once a day.</i>")
SNOWBALL_DESC = (f"The White Christmas Tree has a gift box for whoever starts the best snowball fight. Throw a Snowball "
                 f"in {THROWS} fights, win or lose.<br><br><i>Ask at the White Christmas Tree (sector 555). Once a day, "
                 "from level 50.</i>")


def check_graph(objs):
    ids = [o["id"] for o in objs]
    assert len(ids) == len(set(ids))
    by, seen, todo = {o["id"]: o for o in objs}, set(), [objs[0]["id"]]
    while todo:
        i = todo.pop()
        if i in seen:
            continue
        seen.add(i)
        nxt = by[i].get("nextObjectiveId")
        nx = [x["nextObjectiveId"] for x in nxt] if isinstance(nxt, list) else ([nxt] if nxt else [])
        for n in nx:
            assert n in by, (i, n)
            todo.append(n)
    assert seen == set(ids), set(ids) - seen
    assert objs[0]["task"] == "dialog" and objs[0]["overworldPlacementId"] == PLACEMENT
    assert objs[-1]["task"] == "win_quest"
    for o in objs:
        assert "—" not in o["description"] and "–" not in o["description"], o["id"]


def write(path, m):
    with open(path, "w") as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(os.path.relpath(path, ROOT))


def main():
    for v in [PLACEMENT, TREE_AI, SCENE, STOCKING, GIFTBOX, SNOWBALL_SHOP, SNOWBALL_PACKED]:
        assert NANO.match(v), v
    check_graph(stocking_objectives())
    check_graph(snowball_objectives())
    for t in (STOCKING_DESC, SNOWBALL_DESC):
        assert "—" not in t and "–" not in t
    assert sum(POOL.values()) <= 100
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "build":
        items = [
            {"entity": "quest", "slot": "create", "srcId": "xt731_stocking", "phase": 1, "name": "Stocking Stuffers",
             "data": quest_data("Stocking Stuffers", STOCKING_DESC, "The tree's ornaments are back where they belong.",
                                STOCKING_ICON, 1, stocking_objectives())},
            {"entity": "quest", "slot": "create", "srcId": "xt731_snowball", "phase": 1, "name": "Snowball Fight",
             "data": quest_data("Snowball Fight", SNOWBALL_DESC, "You started the best snowball fight in the square.",
                                GIFTBOX_ICON, 50, snowball_objectives())},
        ]
        write(os.path.join(ROOT, "push", "731_xmas_tree_quests.json"),
              {"_note": "push/731, HIDDEN: create the White Christmas Tree's two daily quests (Stocking Stuffers, "
                        "Snowball Fight) as overworld quests. Then run push/731_tree_pool_upsert.json to attach them "
                        "to the tree. Generated by push/731_xmas_tree_quests.gen.py; do not hand-edit.",
               "dedupNames": True, "items": items})
        return
    if mode == "attach":
        sid = sys.argv[sys.argv.index("--stocking") + 1]
        bid = sys.argv[sys.argv.index("--snowball") + 1]
        assert NANO.match(sid) and NANO.match(bid)
        keep = ["aiTemplateUserId", "interactionType", "sectorType", "locationType", "sector", "longitude", "latitude",
                "sectorList", "isActive", "wanderRadius", "spawnCount", "groupMin", "groupMax", "habitats",
                "wildOnly", "mapScale"]
        data = {k: LIVE_PLACEMENT[k] for k in keep}
        data["quests"] = [{"questId": sid, "chance": POOL["stocking"]}, {"questId": bid, "chance": POOL["snowball"]}]
        write(os.path.join(ROOT, "push", "731_tree_pool_upsert.json"),
              {"_note": "push/731 step 2: overworldAi.upsertPlacement for the White Christmas Tree. Pool Stocking "
                        "Stuffers 50, Snowball Fight 35 (both hidden, so players still see nothing). Every other field "
                        "is the 2026-12-07 live read. Re-read the placement first (overworldAi.getPlacementsForAi) and "
                        "stop if anything differs; read it back after. Generated by push/731_xmas_tree_quests.gen.py; "
                        "do not hand-edit.",
               "endpoint": "overworldAi.upsertPlacement", "input": {"id": PLACEMENT, "data": data}})
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
