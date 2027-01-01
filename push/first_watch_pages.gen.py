#!/usr/bin/env python3
"""The First Watch (Ghost Ship weekend, Fri Jan 1 to Mon Jan 4 2027, 6 PM Central to 6 PM Central).

    python3 push/first_watch_pages.gen.py --live DIR build                 -> push/706: both Watch Log pages, HIDDEN
    python3 push/first_watch_pages.gen.py --live DIR build --pages HI LO   -> also both Wreck Sighted copies, HIDDEN, and
                                                                              push/707: every order open at once
    python3 push/first_watch_pages.gen.py --live DIR build --pages HI LO --ws HI LO
                                                                           -> also push/708: the opening list
    python3 push/first_watch_pages.gen.py --live DIR readback KEY FILE     -> compare a live read to the built record

DIR holds full live reads (quests.get, 2026-12-30) of the two Captain's Watch copies and At the Salvager's Fire, the
base every text edit asserts against. The director, 2026-12-30: "Set up the ghost ship for this weekend. Need a log
for each level band and all that." Rewards are PROPOSED (past page packages), his call.

What changed since push/ghost_ship_pages.gen.py (Dec 5), read in theninjarpg@bef8bee and live on 2026-12-30:
  * A dungeon battle returns before the quest trackers (libs/combat/database.ts, `if (curBattle.extraState.dungeon)`),
    so a Wreck boss win can never credit a page. It was already so on Dec 5: that page's orders 1 and 2 could not be
    finished. No order here asks for a Wreck win.
  * Chart runs are `special` quests started by using the chart from the inventory (Dec 10), and that path checks
    questRank: a Chunin starts D, C and B runs only. The 30 to 80 page asks only for D, C and B runs.
  * The Core Rot steeping quests are hidden (Dec 10); tainted charts drop from the Spoiled Hold and The Fall (5%), the Archive and the Captain's Watch (1%).
  * startsAt/endsAt are UTC days, checked on assignment: 2027-01-02 is Friday Jan 1, 6 PM Central, 2027-01-05 is
    Monday Jan 4, 6 PM Central.
Pages: every order open at once (RUL-2026-11-08-139), no win node, 3 Wreck Salvage on each order, a Token for all five.
"""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = {
    "broken_stern": "BDUY4nScGzYiZoHGkmkxP", "split_hold": "ktVUByCZUfREmWYsvPtzQ", "night_watch": "dnzL-bDrAEVXrKB5xariu",
    "low_tide": "pFQBaJxU_8RSvSi4Kir1Z", "rotted_galley": "x7ByC_5ssbpibxTB60Ag1", "buried_cache": "CgwAVCyZLgNQtEnqgLxxv",
    "flooded_stores": "-_1MdlGp-gxdiWKb6Bf3V", "archive": "-bZ_ZoI6yrUJ_LKT9R5zm", "spoiled_hold": "iRMyb0WN_ip--EDbvAgLc",
    "captains_watch": "liljq0yVXWTSna4X6dZE1", "foundry": "UGHSuhi83C3wRtH3FD4Eu",
    "drowned_cradle": "pCFFWT8ZNDMfXCrvR-0hk", "glass_nursery": "F2eGqpysfQ02E6pXvKqJJ", "crownhold": "fqqpkcp_L4oOsC6yyodlk",
    "rotted_reliquary": "FsuXzvaqr_R25p8cEkxoK", "the_fall": "H9YInJtnzKCOEMv-sNgzP", "burning_heading": "ozDN-G6nGFXGgKuPZ04Gr",
    "sealed_reliquary": "yZoR_dPSdg8ksO77gDH_A", "mother_of_echoes": "IBPNwhAzlAJPXoeEnp8gW",
}
RARE = ["buried_cache", "foundry", "archive", "captains_watch", "spoiled_hold", "broken_stern", "flooded_stores"]
DEEP = ["glass_nursery", "sealed_reliquary", "the_fall", "drowned_cradle", "rotted_reliquary", "burning_heading",
        "crownhold", "mother_of_echoes"]
HAUL = ["0_wTZMTqvxM-gvl_s1s7c", "5y9wAYELSdNa8Jgim1sgD", "C1JPScsgSMcVXQUfuFgcs", "UO65dN640MgAbNBBopTVI",
        "vMh6SDID0XTrVJ0f1QmFD", "ww_baSsbBet0mx7MK52yI"]
DECK, HOLD, SEALED, LANTERN = ("zYhkIQeVGNUMljwev3-ud", "OCrpmCXlh1v9CnQPzDRpj", "oMBY3r0XiSZ_2HaJN0L39",
                               "26MTz1wdUuKbfm1nPQNGU")
DAILIES = ["5faJqlDvs8jXTv1zN8B8m", "5ZksRGBaMmzG49EtzugNX", "ejD1-13fEZupXUU8tf8Au", "sbssALiuyJVTApe8ZpLvp",
           "Gqbnq2LVtIVBlLYlAnam1"]
MATE = ["Ys9d_kNoBoVaAsFfh6_DN", "veKt6fjJqqdDBRJyYiTOT"]        # Galley Mate (shore), Quartermaster's Mate (her stores)
DECKHAND = ["mm3C1bhpSuturfXR1hyPS", "MVy7rX2FW9mvGQJNXUKCH"]    # Foraging Deckhand (shore), Looting Deckhand (stores)
I = {
    "medicine_inro": ("ixEKlJ0MmDrX7JoMNJVhi", "a Medicine Inro"),
    "archive_chart_case": ("B48dTRsoLJGKBWIUbeUoG", "an Archive Chart Case"),
    "skyglass_coffer": ("THo7rfzP-S82_43aN8fs3", "a Skyglass Coffer"),
    "sealed_treasury": ("Ma8S90Nmbi0Xvm4u4FzJh", "a Sealed Treasury"),
    "galley_stores": ("D-QTnbjgTyIVc593zzdSB", "Galley Stores"),
    "cache_chart": ("nbLC37UzBamthKXvZsgQB", "a Chart of the Buried Cache"),
}
SALVAGE, TOKEN = "mW6_ZGtGcCSuXGPhn-H4o", "nzCW7A-_AuYMzBs2wClnM"
SALVAGER, BG = "Xugt7415D3-tepLfxpwM5", "rX78pJPETsUL2JrsSvGHn"
ICON = "https://ui0arpl8sm.ufs.sh/f/G7m7lRtuN6-aC2n2QyP3b.png"
WATCH_CHART, ROSTER = "aHFNuo5RkKpDcaOBLIKiu", "yE8TwzygWZSNoZD5x97rW"
OLD_WS = {"high": "Lvi-sLKkoHGG9TcWplAp7", "low": "o6KnZ4dhJUCsuGQ-LX2qR"}
OLD_PAGE = {"high": "VBF5bvA-vtFV7XYGE2VvK", "low": "YEHXOQi5BqA6aOp4px1kc"}
FIRE = "lEg5pVXqA8lzJpIPrykNi"
WRECK = {"high": ("RHqzYdY4EAQA9HwsBKWDS", "Skyglass Wreck"), "low": ("j4QEUtjbK_lbOYUPVoidk", "Faded Skyglass Wreck")}
START, END = "2027-01-02", "2027-01-05"
NOWHERE = 9999


def entry(oid, task, voice, plain, rew, success, **fields):
    item, label = I[rew]
    return {"id": oid, "task": task,
            "description": f"{voice}<br><br>{plain} Reward when you claim it: {label} and 3 Wreck Salvage.",
            "successDescription": success,
            "reward_items": [{"ids": [item], "number": 100, "quantity": 1},
                             {"ids": [SALVAGE], "number": 100, "quantity": 3}], **fields}


def beat(*ais):
    return {"opponentAIs": [{"ids": list(ais), "number": 1, "quantity": 1}], "completionOutcome": "Win",
            "sectorType": "specific", "locationType": "specific", "sector": NOWHERE, "latitude": 13, "longitude": 13,
            "hideLocation": True, "opponent_scaled_to_user": True}


def done(*qids, value=1):
    return {"completeQuestIds": list(qids), "value": value}


def page_high():
    return [
        entry("fw_night", "complete_specific_quest", "Take the first watch of the year.",
              "<b>Win The Night Watch once.</b> The Watch Roster from Wreck Sighted opens it.",
              "medicine_inro", "The watch is stood. The bell stays quiet.", **done(RUN["night_watch"])),
        entry("fw_mate", "defeat_opponents", "Somebody is still drawing rations.",
              "<b>Beat a Galley Mate once.</b> One works the beach in sector 210, and Short Rations ends with one.",
              "galley_stores", "One less name on the ration list.", **beat(*MATE)),
        entry("fw_trade", "complete_specific_quest", "Settle last year's debts before the new one opens.",
              "<b>Trade the Salvager for a hold chart, a sealed chart or the Lantern once.</b> Hold Charts cost the "
              "least, 10 salvage.",
              "archive_chart_case", "She weighs the salvage and calls it even.", **done(HOLD, SEALED, LANTERN)),
        entry("fw_rare", "complete_specific_quest", "Walk two of their charts below the waterline.",
              "<b>Win any 2 Rare chart runs.</b> The Buried Cache, Drowned Foundry, Quarantined Archive, Captain's "
              "Watch, Spoiled Hold, Broken Stern and Flooded Stores all count, and the same one can count twice.",
              "skyglass_coffer", "Two charts walked, and the water is still going down.",
              **done(*[RUN[r] for r in RARE], value=2)),
        entry("fw_deep", "complete_specific_quest", "Go past the doors the crew sealed.",
              "<b>Win any Epic or Legendary chart run once.</b> Haul pages and Crownhold count. The Salvager's Hold "
              "Charts sell one, the Glass Nursery.",
              "sealed_treasury", "You shut the door behind you. Something on the other side latches it.",
              **done(*[RUN[r] for r in DEEP], *HAUL)),
    ]


def page_low():
    return [
        entry("fws_night", "complete_specific_quest", "Take the first watch of the year.",
              "<b>Win The Night Watch once.</b> The Watch Roster from Wreck Sighted opens it.",
              "medicine_inro", "The watch is stood. The bell stays quiet.", **done(RUN["night_watch"])),
        entry("fws_crew", "defeat_opponents", "The crew came ashore hungry.",
              "<b>Beat a Foraging Deckhand or a Galley Mate once.</b> They work the beach in sector 210, and turn up "
              "in Short Rations.",
              "galley_stores", "The crate hits the sand. Nobody comes back for it.", **beat(*DECKHAND, *MATE)),
        entry("fws_trade", "complete_specific_quest", "Settle up with her before the new year gets going.",
              "<b>Make any trade with the Salvager once.</b> Deck Charts cost the least, 4 salvage.",
              "cache_chart", "She weighs the salvage and calls it even.", **done(DECK, HOLD, SEALED, LANTERN)),
        entry("fws_cache", "complete_specific_quest", "Dig up what they meant to come back for.",
              "<b>Win The Buried Cache once.</b> The trade above pays its chart, and Deck Charts sell it too.",
              "skyglass_coffer", "They never came back for it. You did.", **done(RUN["buried_cache"])),
        entry("fws_dailies", "complete_specific_quest", "Work her shore while the new year's tide is in.",
              "<b>Finish any 3 of the Salvager's dailies.</b> Find her in sector 210, by the Wrecks.",
              "sealed_treasury", "Three tides worked, and the year is only days old.", **done(*DAILIES, value=3)),
    ]


PAGES = {
    "high": {"srcId": "fw706_page_high", "name": "The Watch Log: The First Watch", "entries": page_high,
             "level": (81, 100),
             "hook": ("On the last night of the year the Wreck's bell rang sixteen times: eight for the year going out, "
                      "eight for the year coming in. Nobody living was aboard to pull the rope. By morning a new log "
                      "had washed up, with one page written."),
             "levels_line": "For level 81 and up; levels 30 to 80 have their own page.",
             "success": ("Page complete. The Salvager turns to the next leaf. It's blank. \"One watch down,\" she says. "
                         "\"She's got a whole year left to fill.\"")},
    "low": {"srcId": "fw706_page_low", "name": "The Watch Log: The First Watch (Shallows)", "entries": page_low,
            "level": (30, 80),
            "hook": ("The bell carried all the way to the shallows on the last night of the year. Sixteen strokes. In "
                     "the morning a page lay on the sand, the first of a new log, with the watch already set."),
            "levels_line": "For levels 30 to 80; level 81 and up has its own page.",
            "success": ("Page complete. She tucks it into her coat and listens. The bell stays quiet. \"That'll hold "
                        "her till the next one.\"")},
}


def page_text(page, objs):
    lines = []
    for i, o in enumerate(objs, 1):
        plain, rew = o["description"].split("<br><br>", 1)[1].split(" Reward when you claim it: ")
        lines.append(f"{i}. {plain} <i>Reward: {rew.rstrip('.')}.</i>")
    return (f"<i>{page['hook']}</i><br><br><b>This weekend's challenges</b><br>" + "<br>".join(lines) +
            "<br><b>All five:</b> a Skyglass Token.<br><br><b>Rules</b><br>" + page["levels_line"] +
            " Only wins after you take this page count. Do them in any order, and claim each reward from its card in the "
            "Logbook. The page closes Monday at 6 PM Central (00:00 UTC Tuesday).")


def page_data(key, chained=False):
    """chained: the create shape Forge's L03 asks for; push/707 then opens every order at once (as push/700 and 701)."""
    p = PAGES[key]
    objs = p["entries"]()
    if chained:
        for x, y in zip(objs, objs[1:]):
            x["nextObjectiveId"] = y["id"]
    lo, hi = p["level"]
    return {"name": p["name"], "description": page_text(p, objs), "image": ICON, "questType": "event", "questRank": "D",
            "successDescription": p["success"], "retryDelay": "none", "attemptDelay": "none",
            "consecutiveObjectives": chained, "hidden": True, "requiredLevel": lo, "maxLevel": hi, "maxAttempts": 1,
            "maxCompletes": 1, "prerequisiteQuestId": None, "tierLevel": None, "requiredVillage": None,
            "requiredBloodlineId": None, "startsAt": START, "endsAt": END,
            "content": {"objectives": objs, "sceneBackground": BG, "sceneCharacters": [SALVAGER], "entryItems": [],
                        "isolated": False, "reward": {"reward_items": [{"ids": [TOKEN], "number": 100, "quantity": 1}]}}}


# ---------------------------------------------------------------- Wreck Sighted copies and At the Salvager's Fire
# (node, old, new): each old text occurs exactly once in that node. Shared by the copies and the Fire.
SWAPS = [
    ("d_open", "Above her, lamps burn along the Wreck's rail again. \"Another one come to pick her bones. She's awake "
               "tonight. Sit, then. Ask.\"",
     "Above her the Wreck's bell is still swinging, with nobody at the rope. \"Another one come to pick her bones. And "
     "the year hardly begun. Sit, then. Ask.\""),
    # Fixes: charts are used from the inventory since Dec 10
    ("a_drift", "<i>Every chart opens a run you take alone, from the Battle Arena.</i>",
     "<i>Every chart opens a run you take alone. Use the chart from your inventory to start it.</i>"),
    ("c_once", "Take a chart to the <b>Battle Arena</b> and run it alone; claim any waiting reward first.",
     "<b>Use a chart from your inventory</b> to start its run, alone; claim any waiting reward first."),
    ("m_mender", "a Legendary run for level 81 and up, alone, in the Battle Arena.",
     "a Legendary run for level 81 and up, alone."),
    ("s_below", "One of each shard opens <b>The Mother of Echoes</b>, the last fight, in the Battle Arena.",
     "Carry one of each shard and use the Shard of the Crown to open <b>The Mother of Echoes</b>, the last fight."),
]
TEXTS = {
    "w_board": ("\"I keep their <b>watch log</b>. It washes up a page at a time. I dry one each weekend and hand it to "
                "whoever comes down to look.\"<br><br><i>There are two pages each weekend: one for levels 30 to 80, one for "
                "81 and up. Your band's Wreck Sighted puts yours in your Logbook. Take it first: only what you do while you "
                "carry it counts.</i>"),
    "p_rot": ("\"Some charts come up already soaked in <b>Core Rot</b>. The rot remembers the place worse.\"<br><br><i>"
              "A tainted chart opens a harder run of The Sealed Reliquary or The Fall, where you pick 2 rewards. They "
              "drop now and then from the Spoiled Hold and The Fall, and rarely from the Quarantined Archive and the "
              "Captain's Watch. The Spoiled Hold takes its chart and 2 Core Rot to enter. Core Rot drops from the "
              "endgame Wreck and the low-tide runs.</i>"),
    "n_week": ("She looks up at the Wreck. Nothing moves at the bell rope. \"Sixteen,\" she says. \"I counted.\"<br><br>"
               "<i>This weekend on her shore. Pick one.</i>"),
    "n_qm": ("\"Nobody living. The rope's rotted through. I've seen it.\" She keeps her voice down. \"Eight bells ends a "
             "watch. Last night of the year, a ship rings sixteen. Eight for the old one, eight for the new. Somebody "
             "up there still keeps the count.\""),
    "n_eat": ("\"First watch of the year, and the Deck Warden's short a hand. There's a gap on the roster about your "
              "size.\"<br><br><i><b>The Night Watch</b> is the first challenge on both of this weekend's pages, from "
              "level 30. The <b>Watch Roster</b> opens it: use it from your inventory.</i>"),
}
RATIONS_OLD = "beat 3 Looting Deckhands and a Quartermaster's Mate for"
RATIONS_NEW = "beat 3 Foraging Deckhands and their Galley Mate for"
LABELS = [("d_menu", "The Wreck's lamps are lit.", "The Wreck's bell rang."),
          ("n_week", "Who lit the lamps?", "Who rang the bell?"), ("n_week", "The Captain", "The First Watch")]
CHART_OLD = ("She pulls a chart from under a stone by the fire, dry when nothing else is. \"Washed up under the lamps last "
             "night. His own watch, drawn in his own hand.\"<br><br><i>The <b>Chart of the Captain's Watch</b> opens The "
             "Captain's Watch, from level 30. ")
CHART_NEW = ("She pulls a sheet from under a stone by the fire, dry when nothing else is. \"Came in on the bell. The Deck "
             "Warden's new roster. There's a name at the bottom I don't know.\"<br><br><i>The <b>Watch Roster</b> opens "
             "The Night Watch, from level 30. Use it from your inventory. ")
WS = {"high": {"srcId": "fw706_ws_high", "name": "Wreck Sighted: The First Watch (Level 81 and up)"},
      "low": {"srcId": "fw706_ws_low", "name": "Wreck Sighted: The First Watch (Levels 30 to 80)"}}
# Director 2027-01-01: "lets put the first quest straight in players logbooks, not wake island. Send them to the wreck
# right away". Publishing an event quest inserts it for every player active in the last 7 days whose rank is within the
# quest's rank (S covers all five; eventAssignment.ts, quests.ts update), and each player only sees their own band's.
WS_DONE = ("The Wreck is open to you, and you have your first chart. Use it from your inventory to start its run. This "
           "weekend's watch log page is in your Logbook. Salvage trades are on the Wake Island board, and her shore work "
           "is in sector 210, by the Wrecks.")
WRECK_TILE = {"high": (21, 6), "low": (7, 1)}
WS_DESC = {k: (f"On the last night of the year the Ghost Ship's bell rang sixteen times, and nobody living was aboard. Go "
               f"straight to the {WRECK[k][1]} in sector 210 ({x}/{y}) and hear out the Salvager on the beach below it. She "
               f"gives you your first chart and this weekend's watch log page for {band}, and the Wreck opens to you.")
           for k, (x, y), band in (("high", WRECK_TILE["high"], "level 81 and up"), ("low", WRECK_TILE["low"], "levels 30 to 80"))}
FIELDS = ["name", "description", "successDescription", "image", "questType", "questRank", "requiredLevel", "maxLevel",
          "tierLevel", "prerequisiteQuestId", "requiredVillage", "requiredBloodlineId", "consecutiveObjectives",
          "maxAttempts", "maxCompletes", "retryDelay", "attemptDelay", "startsAt", "endsAt", "hidden", "content"]
TEXT_FIXES = [
    ("dungeon", WRECK["high"][0], "Skyglass Wreck", "The Crowned Captain waits on the last.",
     "The Captain and the Sealwright wait on the last."),
    ("dungeon", WRECK["high"][0], "Skyglass Wreck", "Each chart recovered here opens a treasure run in the Battle Arena.",
     "Each chart recovered here opens a treasure run: use it from your inventory to start."),
    ("dungeon", WRECK["low"][0], "Faded Skyglass Wreck", "Charts salvaged here open treasure runs in the Battle Arena.",
     "Charts salvaged here open treasure runs: use one from your inventory to start."),
    ("item", "KuqLeFB12BdB-0s5O1udk", "Core Rot",
     "<br><b>Steeping:</b> use an Epic chart from your inventory and pay 3 Core Rot. Win the fight for a Legendary chart; "
     "lose and the chart comes back, the Rot spent.", ""),
    ("item", "FuQzaFNlpyOUGlO5BtjyX", "Chart of the Flooded Stores", "<b>The Flooded Stores</b> \u00b7 Battle Arena \u00b7 Level 30+",
     "<b>The Flooded Stores</b> \u00b7 Level 30+"),
]
LIVE = None


def go_to_wreck(key):
    x, y = WRECK_TILE[key]
    return {"id": "m_wreck", "task": "move_to_location",
            "description": f"<b>Go to the {WRECK[key][1]}</b> (sector 210, {x}/{y}). The Salvager keeps a fire on the beach "
                           "below it, and she heard the bell too.",
            "successDescription": "The Salvager looks up from her fire. Open your Logbook to hear her out.",
            "sectorType": "specific", "locationType": "specific", "sector": 210, "longitude": x, "latitude": y,
            "hideLocation": False, "nextObjectiveId": "d_open", "sceneBackground": BG, "sceneCharacters": []}


def live(qid):
    d = json.load(open(os.path.join(LIVE, f"quest_{qid}.json")))
    return json.loads(d[0]["text"]) if isinstance(d, list) else d


def node(objs, nid):
    hits = [o for o in objs if o["id"] == nid]
    assert len(hits) == 1, nid
    return hits[0]


def swap(n, old, new):
    assert n["description"].count(old) == 1, (n["id"], old[:50])
    n["description"] = n["description"].replace(old, new)


def topics(objs):
    for nid, old, new in SWAPS:
        swap(node(objs, nid), old, new)
    for nid, text in TEXTS.items():
        node(objs, nid)["description"] = text
    for nid, old, new in LABELS:
        hits = [o for o in node(objs, nid)["nextObjectiveId"] if o["text"] == old]
        assert len(hits) == 1, (nid, old)
        hits[0]["text"] = new


def ws_data(key, page_id):
    base = live(OLD_WS[key])
    d = {k: copy.deepcopy(base[k]) for k in FIELDS}
    d.update(name=WS[key]["name"], hidden=True, startsAt=START, successDescription=WS_DONE, description=WS_DESC[key])
    objs = d["content"]["objectives"]
    topics(objs)
    swap(node(objs, "n_rations"), RATIONS_OLD, RATIONS_NEW)
    swap(node(objs, "z_chart"), CHART_OLD, CHART_NEW)
    swap(node(objs, "z_chart"), "Trades and the watch log page are on the Wake Island board.", "Trades are on the Wake Island board.")
    g, w = node(objs, "k_grant"), node(objs, "w_done")
    assert g["newQuestIds"] == [OLD_PAGE[key]]
    g["newQuestIds"] = [page_id]
    assert w["reward_items"] == [{"ids": [WATCH_CHART], "number": 100, "quantity": 1}]
    w["reward_items"] = [{"ids": [ROSTER], "number": 100, "quantity": 1}]
    touched = {s[0] for s in SWAPS} | set(TEXTS) | {l[0] for l in LABELS} | {"n_rations", "z_chart", "k_grant", "w_done"}
    lint(d, base, touched)
    objs.insert(0, go_to_wreck(key))
    return d


def fire_data():
    base = live(FIRE)
    d = {k: copy.deepcopy(base[k]) for k in FIELDS}
    topics(d["content"]["objectives"])
    lint(d, base, {s[0] for s in SWAPS} | set(TEXTS) | {l[0] for l in LABELS})
    return d


def lint(d, base, touched):
    s = json.dumps(d, ensure_ascii=False)
    for bad in ("\u2014", "\u2013", "Battle Arena", "relieved", "lamps", "Captain's Watch (", "steep"):
        assert bad not in s, bad
    objs, old = d["content"]["objectives"], {o["id"]: o for o in base["content"]["objectives"]}
    assert [o["id"] for o in objs] == list(old)
    for o in objs:
        if o["id"] not in touched:
            assert o == old[o["id"]], o["id"]
        nxt = o.get("nextObjectiveId")
        for t in [nxt] if isinstance(nxt, str) else [x["nextObjectiveId"] for x in nxt or []]:
            assert t in old, (o["id"], t)


DEFAULTS = {"image": "", "attackers": [], "locationName": "", "locationDescription": "", "successDescription": "",
            "structureScale": 1, "structureAssetId": "", "attackers_scale_gains": 1, "attackers_max_per_battle": 1,
            "attackers_scaled_to_user": False, "reward_rank": "NONE", "reward_village_membership": "NONE",
            "reward_hunter_items": False, "reward_gathering_items": False}


def compact(d):
    """Leave out what the server fills in by itself, so one record fits one connector call."""
    d = copy.deepcopy(d)

    def slim(o):
        for k in list(o):
            if (k in DEFAULTS and o[k] == DEFAULTS[k]) or (k.startswith("reward_") and o[k] in (0, [], False)):
                del o[k]
        return o
    for o in d["content"]["objectives"]:
        slim(o)
    slim(d["content"]["reward"])
    return d


def is_default(k, v):
    return v in (None, "", 0, [], False) or (k in DEFAULTS and v == DEFAULTS[k]) or v == "NONE"


def diff(want, got, path=""):
    out = []
    if isinstance(want, dict) and isinstance(got, dict):
        for k in want:
            out += diff(want[k], got[k], f"{path}.{k}") if k in got else (
                [] if is_default(k, want[k]) else [f"{path}.{k} missing"])
        return out
    if isinstance(want, list) and isinstance(got, list) and len(want) == len(got):
        for i, (a, b) in enumerate(zip(want, got)):
            out += diff(a, b, f"{path}[{i}]")
        return out
    return [] if want == got else [f"{path}: want {str(want)[:90]!r} got {str(got)[:90]!r}"]


def extras(want, got, path=""):
    """Fields the live record has that we did not send: they must be plain defaults."""
    out = []
    for w, g in zip(want["content"]["objectives"], got["content"]["objectives"]):
        for k, v in g.items():
            if k not in w and not is_default(k, v):
                out.append(f"{w['id']}.{k} = {str(v)[:60]}")
    return out


def items(args):
    out = [("page_high", page_data("high")), ("page_low", page_data("low"))]
    if args.get("pages"):
        out += [("ws_high", ws_data("high", args["pages"][0])), ("ws_low", ws_data("low", args["pages"][1]))]
    return dict(out)


def main():
    global LIVE
    a = sys.argv[1:]
    LIVE = a[a.index("--live") + 1]
    args = {k: a[a.index("--" + k) + 1:a.index("--" + k) + 3] for k in ("pages", "ws") if "--" + k in a}
    got = items(args)
    for k in ("high", "low"):
        s = json.dumps(page_data(k), ensure_ascii=False)
        assert "\u2014" not in s and "\u2013" not in s and PAGES[k]["name"].startswith("The Watch Log")
        assert len({o["id"] for o in page_data(k)["content"]["objectives"]}) == 5
    if "readback" in a:
        key, f = a[a.index("readback") + 1:a.index("readback") + 3]
        d = json.load(open(f))
        d = json.loads(d[0]["text"]) if isinstance(d, list) else d
        d = d.get("result", d)
        want = got[key]
        if "--visible" in a:
            want["hidden"] = False
        probs = diff(want, d) + extras(want, d)
        print(key, d["id"], "OK" if not probs else probs)
        sys.exit(bool(probs))
    src = {"page_high": PAGES["high"], "page_low": PAGES["low"], "ws_high": WS["high"], "ws_low": WS["low"]}
    m = {"_note": "push/706, HIDDEN: this weekend's two Watch Log pages (The First Watch, 81 and up; Shallows, 30 to 80), "
                  "chained for Forge L03 (push/707 opens every order at once), then two Wreck Sighted copies that grant them and the Watch Roster. Dated "
                  "2027-01-02 to 2027-01-05 UTC. Fields equal to their schema defaults are left out. Generated by "
                  "push/first_watch_pages.gen.py; do not hand-edit.", "dedupNames": True,
         "items": [{"entity": "quest", "slot": "create", "srcId": src[k]["srcId"], "phase": 1 if k[:4] == "page" else 2,
                    "name": src[k]["name"], "data": compact(page_data(k[5:], True) if k[:4] == "page" else d)}
                   for k, d in got.items()]}
    write("706_first_watch_hidden.json", m)
    if args.get("pages"):
        write("707_first_watch_open_orders.json", {
            "_note": "push/707, still HIDDEN: every order on both pages open at once (RUL-2026-11-08-139). Generated by "
                     "push/first_watch_pages.gen.py; do not hand-edit.",
            "items": [{"entity": "quest", "slot": "edit", "targetId": args["pages"][i], "phase": 1,
                       "name": PAGES[k]["name"], "data": compact(page_data(k))} for i, k in enumerate(("high", "low"))]})
    if args.get("ws"):
        hi, lo = args["ws"]
        q = lambda t, n, d: {"entity": "quest", "slot": "edit", "targetId": t, "phase": 1, "name": n, "data": d}
        rel = [q(args["pages"][0], "Unhide " + PAGES["high"]["name"], {"hidden": False}),
               q(args["pages"][1], "Unhide " + PAGES["low"]["name"], {"hidden": False}),
               q(hi, "Unhide " + WS["high"]["name"], {"hidden": False}),
               q(lo, "Unhide " + WS["low"]["name"], {"hidden": False}),
               {"entity": "dungeon", "slot": "edit", "targetId": WRECK["high"][0], "phase": 1,
                "name": f"{WRECK['high'][1]}: needs {WS['high']['name']}", "data": {"requirements": {"prerequisiteQuestId": hi}}},
               {"entity": "dungeon", "slot": "edit", "targetId": WRECK["low"][0], "phase": 1,
                "name": f"{WRECK['low'][1]}: needs {WS['low']['name']}", "data": {"requirements": {"prerequisiteQuestId": lo}}},
               q(OLD_WS["high"], "Hide Wreck Sighted: The Captain's Watch (81 and up)", {"hidden": True}),
               q(OLD_WS["low"], "Hide Wreck Sighted: The Captain's Watch (30 to 80)", {"hidden": True}),
               q(FIRE, "At the Salvager's Fire: this weekend's topics, chart use fixes", compact(fire_data()))]
        # Text that sends players to the Battle Arena or explains steeping (both gone since Dec 10). `swap` = [old, new],
        # each old text read live 2026-12-30 and present exactly once in that record's description.
        for ent, tid, name, old, new in TEXT_FIXES:
            rel.append({"entity": ent, "slot": "edit", "targetId": tid, "phase": 1, "name": f"{name}: text fix",
                        "data": {"description": {"swap": [old, new]}}})
        rel.append({"entity": "quest", "slot": "create", "srcId": "fw708_lantern", "phase": 1,
                    "name": "The Salvager's Trade: The Lantern (fresh copy for the weekend, then hide the old one)",
                    "data": {"copyOf": LANTERN, "startsAt": START,
                             "note": "Director 2026-11-13: '1 lantern per' weekend. The live record sells one per player EVER "
                                     "(retryDelay none, maxCompletes 1) and was to be re-issued each Friday; it never was "
                                     "since Nov 14. ASKED: fresh copy (then add its id to both trade orders) or weekly."}})
        write("708_first_watch_opening.json", {
            "_note": "push/708, NEEDS THE DIRECTOR'S GO: the opening list for the weekend. A plan of field changes: every "
                     "write reads the live record first and sends it back whole with only these fields changed. The Friday "
                     "6 PM Central release check reopens both Wrecks (expiresAt). Generated by "
                     "push/first_watch_pages.gen.py; do not hand-edit.", "items": rel})


def write(name, m):
    with open(os.path.join(ROOT, "push", name), "w") as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(name, [(i["name"], len(json.dumps(i["data"], ensure_ascii=False))) for i in m["items"]])


if __name__ == "__main__":
    main()
