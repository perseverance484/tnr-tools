#!/usr/bin/env python3
"""The Ghost Ship: this weekend's two Watch Log pages (Dec 5 to 7, 2026), back aboard the Wrecks. HIDDEN until release.

    python3 push/ghost_ship_pages.gen.py create              -> push/700: create both pages, HIDDEN (chained, L03)
    python3 push/ghost_ship_pages.gen.py open --from <700 results bundle>
                                                               -> push/701: every order open at once, still HIDDEN
    python3 push/ghost_ship_pages.gen.py release --from <700 results bundle>
                                                               -> push/702: RELEASE ONLY, with the director's go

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


HIGH = {"key": "high", "srcId": "gs700_page_high", "name": "The Watch Log: The Ghost Ship",
        "entries": page_high, "level": (81, 100),
        "hook": ("The next page was never torn out. It hangs from a nail by the Captain's door, and the ink is still "
                 "wet. Someone aboard is still keeping the watch."),
        "levels_line": "For level 81 and up; levels 30 to 80 have their own page.",
        "success": ("Page complete. The Salvager reads it twice. \"He's still keeping the watch. Somebody ought to "
                    "tell him the ship went down.\"")}
LOW = {"key": "low", "srcId": "gs700_page_low", "name": "The Watch Log: The Ghost Ship (Shallows)",
       "entries": page_low, "level": (30, 80),
       "hook": ("The tide brought the bottom of a page up onto her beach, the ink still wet. The Wreck is back on the "
                "water, and someone aboard is still writing."),
       "levels_line": "For levels 30 to 80; level 81 and up has its own page.",
       "success": "Page complete. She folds it into her coat with the others. \"He's writing faster.\""}
PAGES = [HIGH, LOW]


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
    ids = {}
    for e in b.get("entries", []):
        if e.get("state") == "ok" and e.get("slot") == "create" and e.get("entity") == "quest":
            for p in PAGES:
                if e.get("name") == p["name"] or e.get("srcId") == p["srcId"]:
                    ids[p["key"]] = e["id"]
    assert set(ids) == {"high", "low"}, ids
    return ids


def main():
    for p in PAGES:
        check(p)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "create":
        items = []
        for p in PAGES:
            d = data(p)
            d["content"]["objectives"] = chained(d["content"]["objectives"])
            items.append({"entity": "quest", "slot": "create", "srcId": p["srcId"], "phase": 1, "name": p["name"],
                          "data": d})
        write(700, "ghost_ship_pages_create", "push/700, HIDDEN: create this weekend's two Watch Log pages, The "
              "Ghost Ship (81+) and The Ghost Ship (Shallows, 30 to 80). Chained for Forge L03; push/701 opens "
              "every order at once, still hidden.", items)
        return
    bundle = sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else ""
    assert bundle, "--from <push/700 results bundle> required"
    ids = created(bundle)
    if mode == "open":
        items = [{"entity": "quest", "slot": "edit", "targetId": ids[p["key"]], "phase": 1,
                  "name": f"{p['name']}: every order open (hidden)",
                  "data": dict(data(p), consecutiveObjectives=False, hidden=True)} for p in PAGES]
        write(701, "ghost_ship_pages_open", "push/701, HIDDEN: both Ghost Ship pages with consecutiveObjectives "
              "false so every order is open at once (RUL-2026-11-08-139). Still hidden, no window.", items)
        return
    if mode == "release":
        items = [{"entity": "quest", "slot": "edit", "targetId": ids[p["key"]], "phase": 1,
                  "name": f"{p['name']}: publish",
                  "data": dict(data(p), consecutiveObjectives=False, hidden=False, startsAt=START, endsAt=END)}
                 for p in PAGES]
        write(702, "ghost_ship_pages_release", "push/702, RELEASE ONLY (with the director's go): unhide both Ghost "
              f"Ship pages, window {START} to {END} (closes Monday 6 PM Central). Run with push/703 (both Wrecks "
              "open) and the Wreck gate save (push/704 plan). Re-read both records before running.", items,
              {"_release_only": True})
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
