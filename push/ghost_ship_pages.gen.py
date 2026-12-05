#!/usr/bin/env python3
"""The Captain's Watch (Ghost Ship weekend): this weekend's two Watch Log pages (Dec 5 to 7, 2026), back aboard the Wrecks. HIDDEN until release.

    python3 push/ghost_ship_pages.gen.py create              -> push/700: both pages (chained, L03) and both new
                                                                  Wreck Sighted copies, all HIDDEN. Browser Forge: each
                                                                  copy carries ~75 KB of content (push/649 note)
    python3 push/ghost_ship_pages.gen.py open --from <700 results bundle>
                                                               -> push/701: every order open at once, still HIDDEN
    python3 push/ghost_ship_pages.gen.py gates --from <700 results bundle>
                                                               -> push/704: Wreck gates to the new copies (direct save plan)
    python3 push/ghost_ship_pages.gen.py release --from <700 results bundle>
                                                               -> push/702: RELEASE ONLY, with the director's go

The director, 2026-12-05 17:27Z: "Need a new wreck sighted and to delete the old pages/wreck sighted quests." So this
weekend gets its own two Wreck Sighted copies (Wreck Sighted is once per player), each granting its band's Ghost Ship
page and the Chart of the Captain's Watch (aHFNuo5RkKpDcaOBLIKiu, Rare, read live 2026-12-05; proposed), and the Wreck
gates move to them. Deletes of old records are a separate list for his per-record yes, not in these files.

Copy base: the live Stolen Stores copies equal push/674's full records plus hidden false (updatedAt 2026-11-21 00:40Z,
node ids and the story v2 n_eat text checked live 2026-12-05). The Fire's base is push/650's record (updatedAt
2026-11-21 00:41Z, n_eat checked live). Re-read all three before the run; every edit asserts the text it replaces.

Asked for by the director 2026-12-05 17:03Z ("Let's make a ghost ship page for this weekend"). Live read
2026-12-05 ~17:10 to 17:40Z: no Watch Log page has run since Stolen Stores (Nov 21 to 24), and both Wrecks have been
closed since 2026-11-24T00:00Z. These pages take players back aboard: the Wreck bosses, the chart runs, the
Salvager's trades and dailies. Every record the orders count is live and unhidden; nothing new is built.

Same pattern as push/stolen_stores_pages.gen.py: each order pays its reward plus 3 Wreck Salvage, the whole page pays
a Skyglass Token, the Salvager's scene. Rewards below repeat the Stolen Stores packages (PROPOSED, the director's call).

Engine facts (theninjarpg@3314d122, read, not run; see push/stolen_stores_pages.gen.py):
  * complete_specific_quest credits one per successful resolution of any listed quest while the page is held.
  * defeat_opponents credits a win over any listed AI in any fight when the page has no entryItems and is not
    isolated. The Wreck floors are coop dungeon battles; libs/combat/database.ts updateUser runs the same tracker for
    every non-summon opponent of a battle, so a Wreck win should count. NOT yet seen live: flagged for the director.
  * The create needs consecutiveObjectives true (Forge L03); push/701 turns it off (RUL-2026-11-08-139).

Validator deviation (same as push/641): "battle node without failObjectiveId" on the defeat_opponents orders is
expected; they have no location (sector 9999), so nothing re-arms.
Do not hand-edit the output.
"""
import copy
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NANO = re.compile(r"^[A-Za-z0-9_-]{21}$")

# Wreck bosses, names and levels read live 2026-12-05 (profile.getAi)
CAPTAIN, CORE_HORROR = "QY69h271Nx9uHrBeR6jwW", "AQi-bHJ-5tHXtxrnc0P9E"  # Skyglass Wreck last floor / floor 4, L100
FADED_CAPTAIN, FADED_HORROR = "nR5okP-MiRsnSpiJQ8CM-", "XCDMY6jeLu4XXC71eVxYP"  # Faded Skyglass Wreck, L50

# Skyglass chart runs, unhidden, read live 2026-12-05 (quests.getAll battlepyramid)
RUNS_30 = ["BDUY4nScGzYiZoHGkmkxP",  # The Broken Stern
           "ktVUByCZUfREmWYsvPtzQ",  # The Split Hold
           "dnzL-bDrAEVXrKB5xariu",  # The Night Watch
           "pFQBaJxU_8RSvSi4Kir1Z",  # The Low Tide Run
           "x7ByC_5ssbpibxTB60Ag1",  # The Rotted Galley
           "CgwAVCyZLgNQtEnqgLxxv",  # The Buried Cache
           "-_1MdlGp-gxdiWKb6Bf3V",  # The Flooded Stores
           "-bZ_ZoI6yrUJ_LKT9R5zm",  # The Quarantined Archive
           "iRMyb0WN_ip--EDbvAgLc",  # The Spoiled Hold
           "liljq0yVXWTSna4X6dZE1",  # The Captain's Watch
           "UGHSuhi83C3wRtH3FD4Eu"]  # The Drowned Foundry
RUNS_81 = ["pCFFWT8ZNDMfXCrvR-0hk",  # The Drowned Cradle
           "F2eGqpysfQ02E6pXvKqJJ",  # The Glass Nursery
           "fqqpkcp_L4oOsC6yyodlk",  # Crownhold
           "FsuXzvaqr_R25p8cEkxoK",  # The Rotted Reliquary
           "H9YInJtnzKCOEMv-sNgzP",  # The Fall
           "ozDN-G6nGFXGgKuPZ04Gr",  # The Burning Heading
           "yZoR_dPSdg8ksO77gDH_A"]  # The Sealed Reliquary
# Her four trades, as the Rotted Heading (Shallows) "any trade" order counted them (live read 2026-12-05)
TRADES = ["zYhkIQeVGNUMljwev3-ud",  # Deck Charts
          "OCrpmCXlh1v9CnQPzDRpj",  # Hold Charts
          "oMBY3r0XiSZ_2HaJN0L39",  # A Sealed Chart
          "26MTz1wdUuKbfm1nPQNGU"]  # The Lantern
DAILIES = ["5faJqlDvs8jXTv1zN8B8m", "5ZksRGBaMmzG49EtzugNX", "ejD1-13fEZupXUU8tf8Au", "sbssALiuyJVTApe8ZpLvp",
           "Gqbnq2LVtIVBlLYlAnam1"]  # the four shore dailies and Short Rations

I = {
    "flooded_chart": ("FuQzaFNlpyOUGlO5BtjyX", "a Chart of the Flooded Stores"),
    "medicine_inro": ("ixEKlJ0MmDrX7JoMNJVhi", "a Medicine Inro"),
    "archive_chart_case": ("B48dTRsoLJGKBWIUbeUoG", "an Archive Chart Case"),
    "skyglass_coffer": ("THo7rfzP-S82_43aN8fs3", "a Skyglass Coffer"),
    "sealed_treasury": ("Ma8S90Nmbi0Xvm4u4FzJh", "a Sealed Treasury"),
    "galley_stores": ("D-QTnbjgTyIVc593zzdSB", "Galley Stores"),
}
SALVAGE = "mW6_ZGtGcCSuXGPhn-H4o"
TOKEN = "nzCW7A-_AuYMzBs2wClnM"
SALVAGER = "Xugt7415D3-tepLfxpwM5"
BG = "rX78pJPETsUL2JrsSvGHn"
ICON = "https://ui0arpl8sm.ufs.sh/f/G7m7lRtuN6-aC2n2QyP3b.png"  # the Ghost Ship icon the Wreck Sighted copies carry
COPY_BASE = {"low": "VRibCq0gip_otYBbWEX4J", "high": "tYNgqctjx_5KIKbbOyApH"}  # live Stolen Stores copies
OLD_PAGE = {"low": "qOhvkP3aPCPH88wI7-IZW", "high": "AgGR962c3XNo6Pr0up2qT"}
FIRE = "lEg5pVXqA8lzJpIPrykNi"
FLOODED_CHART, WATCH_CHART = "FuQzaFNlpyOUGlO5BtjyX", "aHFNuo5RkKpDcaOBLIKiu"
DUNGEON = {"low": ("j4QEUtjbK_lbOYUPVoidk", "Faded Skyglass Wreck", 30), "high": ("RHqzYdY4EAQA9HwsBKWDS", "Skyglass Wreck", 81)}
START, END = "2026-12-05", "2026-12-08"  # lists from today; closes 00:00 UTC Tuesday (Monday 6 PM Central)
NOWHERE = 9999  # no sector has this id (0..1943): a kill order never places a fight

WHERE_SG = "the Skyglass Wreck, from level 81"
WHERE_FADED = "the Faded Skyglass Wreck, from level 30"


def entry(oid, task, voice, plain, rew, success, **fields):
    item, label = I[rew]
    o = {"id": oid, "task": task,
         "description": f"{voice}<br><br>{plain} Reward when you claim it: {label} and 3 Wreck Salvage.",
         "successDescription": success, "sceneBackground": "", "sceneCharacters": [],
         "reward_items": [{"ids": [item], "number": 100, "quantity": 1},
                          {"ids": [SALVAGE], "number": 100, "quantity": 3}]}
    o.update(fields)
    return o


def beat(*ais):
    return {"opponentAIs": [{"ids": list(ais), "number": 1, "quantity": 1}], "completionOutcome": "Win",
            "sectorType": "specific", "locationType": "specific", "sector": NOWHERE, "latitude": 0, "longitude": 0,
            "hideLocation": True, "opponent_scaled_to_user": True}


def done(*qids, value=1):
    return {"completeQuestIds": list(qids), "value": value}


TRADE_PLAIN = ("<b>Make any trade with the Salvager once.</b> Deck Charts, Hold Charts, A Sealed Chart and The "
               "Lantern all count.")
DAILY_PLAIN = "<b>Finish any 3 of the Salvager's dailies.</b> Find her in sector 210, by the Wrecks."


def page_high():
    return [
        entry("gs_horror", "defeat_opponents", "Go back down to the heart of her.",
              f"<b>Beat the Core Horror once.</b> It waits on the fourth floor of {WHERE_SG}.",
              "skyglass_coffer", "The glass stops singing, for a moment.", **beat(CORE_HORROR)),
        entry("gs_captain", "defeat_opponents", "Knock on the Captain's door.",
              f"<b>Beat The Captain once.</b> He holds the last floor of {WHERE_SG}.",
              "sealed_treasury", "He sits back down at his table. The page by his door is still unsigned.",
              **beat(CAPTAIN)),
        entry("gs_runs", "complete_specific_quest", "Follow two of her charts all the way down.",
              "<b>Win any 2 Skyglass chart runs.</b> Every chart run counts.",
              "archive_chart_case", "Two charts walked to the end. Both ended at the same door.",
              **done(*RUNS_30, *RUNS_81, value=2)),
        entry("gs_trade", "complete_specific_quest", "Trade her what the sea gave you.", TRADE_PLAIN,
              "flooded_chart", "She takes the salvage without counting it.", **done(*TRADES)),
        entry("gs_dailies", "complete_specific_quest", "Work the shore while the Wreck is up.", DAILY_PLAIN,
              "galley_stores", "Three tides worked. The ship hasn't moved.", **done(*DAILIES, value=3)),
    ]


def page_low():
    return [
        entry("gss_horror", "defeat_opponents", "Something faded still beats in her hold.",
              f"<b>Beat the Faded Core Horror once.</b> It waits on the fourth floor of {WHERE_FADED}.",
              "medicine_inro", "The beating stops. The hold goes quiet.", **beat(FADED_HORROR)),
        entry("gss_captain", "defeat_opponents", "Find who still gives the orders down there.",
              f"<b>Beat the Faded Captain once.</b> He holds the last floor of {WHERE_FADED}.",
              "sealed_treasury", "He salutes nobody, and sinks into the floor.", **beat(FADED_CAPTAIN)),
        entry("gss_run", "complete_specific_quest", "Follow one of her charts all the way down.",
              "<b>Win any Skyglass chart run once.</b> Every chart run counts.",
              "archive_chart_case", "One chart walked to the end.", **done(*RUNS_30, *RUNS_81)),
        entry("gss_trade", "complete_specific_quest", "Trade her what the sea gave you.", TRADE_PLAIN,
              "flooded_chart", "She takes the salvage without counting it.", **done(*TRADES)),
        entry("gss_dailies", "complete_specific_quest", "Work the shore while the Wreck is up.", DAILY_PLAIN,
              "galley_stores", "Three tides worked. The ship hasn't moved.", **done(*DAILIES, value=3)),
    ]


HIGH = {"key": "high", "srcId": "gs700_page_high", "name": "The Watch Log: The Captain's Watch",
        "entries": page_high, "level": (81, 100),
        "hook": ("The next page was never torn out. It hangs from a nail by the Captain's door, and the ink is still "
                 "wet. Someone aboard is still keeping the watch."),
        "levels_line": "For level 81 and up; levels 30 to 80 have their own page.",
        "success": ("Page complete. The Salvager reads it twice. \"He's still keeping the watch. Somebody ought to "
                    "tell him the ship went down.\"")}
LOW = {"key": "low", "srcId": "gs700_page_low", "name": "The Watch Log: The Captain's Watch (Shallows)",
       "entries": page_low, "level": (30, 80),
       "hook": ("The tide brought the bottom of a page up onto her beach, the ink still wet. The Wreck is back on the "
                "water, and someone aboard is still writing."),
       "levels_line": "For levels 30 to 80; level 81 and up has its own page.",
       "success": "Page complete. She folds it into her coat with the others. \"He's writing faster.\""}
PAGES = [HIGH, LOW]


# ---------------------------------------------------------------- Wreck Sighted: The Ghost Ship, and the Fire's topics
COPY = {"low": {"srcId": "gs700_ws_low", "name": "Wreck Sighted: The Captain's Watch (Levels 30 to 80)"},
        "high": {"srcId": "gs700_ws_high", "name": "Wreck Sighted: The Captain's Watch (Level 81 and up)"}}
CREATE_FIELDS = ["name", "description", "successDescription", "image", "questType", "questRank", "requiredLevel",
                 "maxLevel", "tierLevel", "prerequisiteQuestId", "requiredVillage", "requiredBloodlineId",
                 "consecutiveObjectives", "maxAttempts", "maxCompletes", "retryDelay", "attemptDelay", "startsAt",
                 "endsAt", "hidden", "content"]

# (node, old text, new text): each old text must occur exactly once in that node.
TOPIC_SWAPS = [
    ("d_open", 'Crates lie split open along the tideline behind her. "Another one come to pick her bones. Mind the '
               'sand tonight. Sit, then. Ask."',
     'Above her, lamps burn along the Wreck\'s rail again. "Another one come to pick her bones. She\'s awake tonight. '
     'Sit, then. Ask."'),
    ("a_drift", "Battle Arena. New this weekend: <b>The Flooded Stores</b>, open from level 30.", "Battle Arena."),
]
BOARD_OLD, BOARD_NEW = "The tide's been busy.", "The Wreck's lamps are lit."
# node: (old label on the n_week hub, new label, new text). n_rations (Short Rations, still a daily) stays as it is.
WEEK_NEW = {
    "n_qm": ("The Quartermaster", "Who lit the lamps?",
             '"Nobody living." She doesn\'t look away from the rail. "Last week the page by the Captain\'s door was '
             'blank. This morning it was full, and the ink still wet."'),
    "n_eat": ("What's eating the stores?", "The Captain",
              '"He keeps the log himself. Same watch, every night, longer than anyone remembers. Go and knock, if '
              'you\'ve the nerve."<br><br><i><b>The Captain</b> holds the last floor of the Skyglass Wreck, from level '
              '81. The <b>Faded Captain</b> holds the Faded Skyglass Wreck, from level 30. Neither Wreck can be '
              'entered alone.</i>'),
}
HUB_NEW = ('She looks up at the Wreck. Lamps burn along her rail, every one of them. "She\'s awake."<br><br>'
           '<i>This weekend on her shore. Pick one.</i>')
GRANT_OLD = ('She pulls a chart from a dented ration tin, still smelling of salt and old biscuit. "Took this off one of '
             'the crew on the sand last night. The Quartermaster\'s issue sheet. He signs for everything."<br><br><i>The '
             '<b>Chart of the Flooded Stores</b> opens The Flooded Stores, from level 30. ')
GRANT_NEW = ('She pulls a chart from under a stone by the fire, dry when nothing else is. "Washed up under the lamps last '
             'night. His own watch, drawn in his own hand."<br><br><i>The <b>Chart of the Captain\'s Watch</b> opens '
             'The Captain\'s Watch, from level 30. ')


def node(objs, nid):
    hits = [o for o in objs if o["id"] == nid]
    assert len(hits) == 1, (nid, len(hits))
    return hits[0]


def swap(text, old, new, where):
    assert text.count(old) == 1, (where, old[:60], text.count(old))
    return text.replace(old, new)


def relabel(opts, old, new, where):
    hits = [o for o in opts if o["text"] == old]
    assert len(hits) == 1, (where, old)
    hits[0]["text"] = new


def topics(content):
    objs = content["objectives"]
    for nid, old, new in TOPIC_SWAPS:
        n = node(objs, nid)
        n["description"] = swap(n["description"], old, new, nid)
    relabel(node(objs, "d_menu")["nextObjectiveId"], BOARD_OLD, BOARD_NEW, "d_menu")
    hub = node(objs, "n_week")
    hub["description"] = HUB_NEW
    for nid, (old_label, new_label, text) in WEEK_NEW.items():
        relabel(hub["nextObjectiveId"], old_label, new_label, "n_week")
        node(objs, nid)["description"] = text


def base_copy(key):
    for i in json.load(open(os.path.join(ROOT, "push", "674_stolen_stores_story_v2.json")))["items"]:
        if i.get("targetId") == COPY_BASE[key]:
            return copy.deepcopy(i["data"])
    raise SystemExit("push/674 base missing " + key)


def base_fire():
    for i in json.load(open(os.path.join(ROOT, "push", "650_wreck_sighted_stolen_stores_release.json")))["items"]:
        if i.get("targetId") == FIRE:
            return copy.deepcopy(i["data"])
    raise SystemExit("push/650 Fire base missing")


def build_copy(key, page_ref):
    live = base_copy(key)
    data = {k: copy.deepcopy(live[k]) for k in CREATE_FIELDS}
    data["name"], data["hidden"] = COPY[key]["name"], True
    c = data["content"]
    topics(c)
    objs = c["objectives"]
    z = node(objs, "z_chart")
    z["description"] = swap(z["description"], GRANT_OLD, GRANT_NEW, "z_chart")
    grant = node(objs, "k_grant")
    assert grant["newQuestIds"] == [OLD_PAGE[key]], grant["newQuestIds"]
    grant["newQuestIds"] = [page_ref]
    done_ = node(objs, "w_done")
    assert done_["reward_items"] == [{"ids": [FLOODED_CHART], "number": 100, "quantity": 1}], done_["reward_items"]
    done_["reward_items"] = [{"ids": [WATCH_CHART], "number": 100, "quantity": 1}]
    check_dialog(live, data, extra={"z_chart", "k_grant", "w_done"})
    s = json.dumps(data, ensure_ascii=False)
    assert FLOODED_CHART not in json.dumps(node(objs, "w_done")) and s.count(WATCH_CHART) == 1, "chart swap"
    return data


def build_fire():
    live = base_fire()
    content = copy.deepcopy(live["content"])
    topics(content)
    check_dialog(live, {"content": content}, extra=set())
    return {"content": content}


def check_dialog(live, new, extra):
    s = json.dumps(new, ensure_ascii=False)
    assert "—" not in s and "–" not in s, "dash"
    objs = new["content"]["objectives"]
    ids = [o["id"] for o in objs]
    assert ids == [o["id"] for o in live["content"]["objectives"]], "node set moved"
    for o in objs:
        nxt = o.get("nextObjectiveId") or []
        for opt in [nxt] if isinstance(nxt, str) else nxt:
            target = opt if isinstance(opt, str) else opt["nextObjectiveId"]
            assert target in ids, (o["id"], opt)
    touched = {e[0] for e in TOPIC_SWAPS} | {"d_menu", "n_week"} | set(WEEK_NEW) | extra
    before = {o["id"]: o for o in live["content"]["objectives"]}
    for nid, o in before.items():
        if nid not in touched:
            assert node(objs, nid) == o, nid


def challenge_text(page, objs):
    lines = []
    for i, o in enumerate(objs, 1):
        plain, rew = o["description"].split("<br><br>", 1)[1].split(" Reward when you claim it: ")
        lines.append(f"{i}. {plain} <i>Reward: {rew.rstrip('.')}.</i>")
    return (f"<i>{page['hook']}</i><br><br>"
            "<b>This weekend's challenges</b><br>" + "<br>".join(lines) +
            "<br><b>All five:</b> a Skyglass Token.<br><br>"
            f"<b>Rules</b><br>{page['levels_line']} Only wins after you take this page count. Do them in any order, "
            "and claim each reward from its card in the Logbook. The page closes at the end of Monday (00:00 UTC "
            "Tuesday).")


def chained(objs):
    for a, b in zip(objs, objs[1:]):
        a["nextObjectiveId"] = b["id"]
    return objs


def data(page):
    objs = page["entries"]()
    lo, hi = page["level"]
    return {"name": page["name"], "description": challenge_text(page, objs),
            "image": ICON, "questType": "event", "questRank": "D", "successDescription": page["success"],
            "retryDelay": "none", "attemptDelay": "none", "consecutiveObjectives": True, "hidden": True,
            "requiredLevel": lo, "maxLevel": hi, "maxAttempts": 1, "maxCompletes": 1,
            "prerequisiteQuestId": None, "tierLevel": None, "requiredVillage": None, "requiredBloodlineId": None,
            "startsAt": None, "endsAt": None,
            "content": {"objectives": objs, "sceneBackground": BG, "sceneCharacters": [SALVAGER], "entryItems": [],
                        "isolated": False, "reward": {"reward_items": [{"ids": [TOKEN], "number": 100,
                                                                        "quantity": 1}]}}}


def check(page):
    objs = page["entries"]()
    assert len(objs) == 5 and len({o["id"] for o in objs}) == 5
    s = json.dumps(data(page), ensure_ascii=False)
    assert "—" not in s and "–" not in s, "dash"
    assert page["name"].startswith("The Watch Log"), "routines match the prefix"
    for o in objs:
        if o["task"] == "defeat_opponents":
            assert [a["number"] for a in o["opponentAIs"]] == [1], o["id"]  # law 44: a count
            assert o["sector"] == NOWHERE and o["hideLocation"] is True, o["id"]
        else:
            assert o["task"] == "complete_specific_quest" and o["value"] >= 1 and o["completeQuestIds"], o["id"]
            assert len(set(o["completeQuestIds"])) == len(o["completeQuestIds"]), o["id"]
        assert o["reward_items"][-1] == {"ids": [SALVAGE], "number": 100, "quantity": 3}, o["id"]
    ids = [x for o in objs for x in o.get("completeQuestIds", [])]
    ids += [i for o in objs for a in o.get("opponentAIs", []) for i in a["ids"]]
    for v in ids + [TOKEN, SALVAGER, BG, SALVAGE] + [v[0] for v in I.values()]:
        assert NANO.match(v), v


def write(num, slug, note, items, extra=None):
    m = {"_note": note + " Generated by push/ghost_ship_pages.gen.py; do not hand-edit.", "dedupNames": True}
    m.update(extra or {})
    m["items"] = items
    path = os.path.join(ROOT, "push", f"{num}_{slug}.json")
    with open(path, "w") as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(os.path.relpath(path, ROOT), len(items), "items")


def created(bundle):
    b = json.load(open(bundle if os.path.isabs(bundle) else os.path.join(ROOT, bundle)))
    want = {p["srcId"]: ("page", p["key"]) for p in PAGES}
    want.update({c["srcId"]: ("ws", k) for k, c in COPY.items()})
    names = {p["name"]: ("page", p["key"]) for p in PAGES}
    names.update({c["name"]: ("ws", k) for k, c in COPY.items()})
    ids = {}
    for e in b.get("entries", []):
        if e.get("state") == "ok" and e.get("slot") == "create" and e.get("entity") == "quest":
            hit = want.get(e.get("srcId")) or names.get(e.get("name"))
            if hit:
                ids[hit] = e["id"]
    assert len(ids) == 4, ids
    return ids


def gate(key, prereq):
    did, name, lvl = DUNGEON[key]
    return {"entity": "dungeon", "slot": "edit", "targetId": did, "phase": 1,
            "name": f"{name}: needs {COPY[key]['name']}",
            "data": {"requirements": {"retryDelay": "daily", "maxAttempts": None, "attemptDelay": "none",
                                      "maxCompletes": 100, "requiredLevel": lvl, "requiredItemId": None,
                                      "requiredItemQuantity": 1, "prerequisiteQuestId": prereq}}}


def main():
    for p in PAGES:
        check(p)
    for k, p in (("low", LOW), ("high", HIGH)):
        build_copy(k, "@quest:" + p["srcId"])
    build_fire()
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "create":
        items = []
        for p in PAGES:
            d = data(p)
            d["content"]["objectives"] = chained(d["content"]["objectives"])
            items.append({"entity": "quest", "slot": "create", "srcId": p["srcId"], "phase": 1, "name": p["name"],
                          "data": d})
        for k, p in (("low", LOW), ("high", HIGH)):
            items.append({"entity": "quest", "slot": "create", "srcId": COPY[k]["srcId"], "phase": 2,
                          "name": COPY[k]["name"], "data": build_copy(k, "@quest:" + p["srcId"])})
        write(700, "ghost_ship_pages_create", "push/700, HIDDEN (browser Forge, the copies are ~75 KB each): create "
              "this weekend's two Watch Log pages, The Captain's Watch (81+) and The Captain's Watch (Shallows, 30 to 80), "
              "chained for Forge L03, then this weekend's two Wreck Sighted copies, each granting its band's page and "
              "the Chart of the Captain's Watch. push/701 opens every page order at once, still hidden.", items)
        return
    bundle = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else ""
    assert bundle, "--from <push/700 results bundle> required"
    ids = created(bundle)
    if mode == "open":
        items = [{"entity": "quest", "slot": "edit", "targetId": ids[("page", p["key"])], "phase": 1,
                  "name": f"{p['name']}: every order open (hidden)",
                  "data": dict(data(p), consecutiveObjectives=False, hidden=True)} for p in PAGES]
        write(701, "ghost_ship_pages_open", "push/701, HIDDEN: both Captain's Watch pages with consecutiveObjectives "
              "false so every order is open at once (RUL-2026-11-08-139). Still hidden, no window.", items)
        return
    if mode == "gates":
        m = {"_note": "push/704, RELEASE ONLY, NOT a Forge file (Forge refuses dungeon edits): both Wreck gates move to "
                      "this weekend's Wreck Sighted copies. Send as coop.dungeon.save {id, content} built from a fresh "
                      "coop.dungeon.getAll with requirements replaced by the object below and content.expiresAt set as "
                      "in push/703, in one save per Wreck. Live read 2026-12-05: the gates still need the hidden Nov 13 "
                      "copies (IZgCt17ReC_0vtUG-GNRl, -UjsbiBbaSyPtZ4zAH10A). Generated by push/ghost_ship_pages.gen.py; "
                      "do not hand-edit.",
             "items": [gate(k, ids[("ws", k)]) for k in ("low", "high")]}
        out = os.path.join(ROOT, "push", "704_wreck_gates_ghost_ship_direct_save.json")
        json.dump(m, open(out, "w"), indent=1, ensure_ascii=False)
        print(os.path.relpath(out, ROOT), 2, "items")
        return
    if mode == "release":
        items = [{"entity": "quest", "slot": "edit", "targetId": ids[("page", p["key"])], "phase": 10,
                  "name": f"{p['name']}: publish",
                  "data": dict(data(p), consecutiveObjectives=False, hidden=False, startsAt=START, endsAt=END)}
                 for p in PAGES]
        for k in ("low", "high"):
            items.append({"entity": "quest", "slot": "edit", "targetId": ids[("ws", k)], "phase": 20,
                          "name": COPY[k]["name"] + ": unhide", "data": {"hidden": False}})
            items.append({"entity": "quest", "slot": "edit", "targetId": COPY_BASE[k], "phase": 30,
                          "name": base_copy(k)["name"] + " (last copy): hide", "data": {"hidden": True}})
        items.append({"entity": "quest", "slot": "edit", "targetId": FIRE, "phase": 40,
                      "name": "At the Salvager's Fire: Captain's Watch topics", "data": build_fire()})
        write(702, "ghost_ship_pages_release", "push/702, RELEASE ONLY (with the director's go): publish both Ghost "
              f"Ship pages (window {START} to {END}, closes Monday 6 PM Central), unhide this weekend's two Wreck "
              "Sighted copies, hide the Stolen Stores copies, give At the Salvager's Fire the Captain's Watch topics. Run "
              "with push/703 (both Wrecks open) and push/704 (gates). Re-read the Fire before running (its content "
              "goes whole).", items, {"_release_only": True})
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
