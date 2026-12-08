#!/usr/bin/env python3
"""Krampus and The Naughty List: the White Christmas Tree's weekly boss quest, all HIDDEN until the event opens.

    python3 push/732_krampus.gen.py                         # push/732: Krampus' 4 jutsu (hidden)
    python3 push/732_krampus.gen.py --ids <732 bundle>      # push/733: Krampus AI + The Naughty List (hidden)
    python3 push/732_krampus.gen.py --dry                   # 733 with stand-in jutsu ids, to /tmp, validate only
    python3 push/732_krampus.gen.py attach --naughty <id>   # push/733_tree_pool_upsert.json (50/35/15)

Design of record: /mnt/project-files/tnr/events/christmas_caches/krampus/DESIGN_KRAMPUS.md (sim run i: pools 2,
Into the Sack 240, Coal for the Naughty 80, Checking It Twice +10%, window +25% for 2 rounds). The director froze it
2026-12-08 04:09 UTC: "Build Krampus." Every number below is the tested one; the sim records in
krampus/sim/build_sim.py are the same kit.

Source pin 2544f85:
- opponent_scaled_to_user sets the AI's level to the player's level and rescales stats and pools
  (validators/objectives.ts:608, libs/combat.ts:3140 scaleUserStats(..., "ai")).
- has_effect with threshold 1 sums the marker's power (power 1), so rule 1 and 2 only pass on the marked turn.
- A hidden quest is skipped for normal players when the tree rolls its pool (libs/quest/availability.ts hideCheck).

Placeholders (art): Krampus has no avatar (default), the four jutsu use the default icon and no animations, and the
quest scene is "Frozen Village Square" like the other tree quests. reward_exp 0 (caches only). Do not hand-edit the
output.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "building-tnr-content")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

from factory import Factory  # noqa: E402

CTORS = os.path.join(ROOT, "45c_DATA_constructors.json")
ENTS = os.path.join(SKILL, "data", "45d_DATA_entity_schemas.json")
CHECKS = os.path.join(ROOT, "45g_DATA_checks.json")
OUT_J = os.path.join(ROOT, "push", "732_krampus_jutsu.json")
OUT_A = os.path.join(ROOT, "push", "733_krampus_ai_quest.json")
OUT_P = os.path.join(ROOT, "push", "733_tree_pool_upsert.json")
NANO = re.compile(r"^[A-Za-z0-9_-]{21}$")

P = "kr732"
DEFAULT_ICON = "https://uploadthing.b-cdn.net/f/630cf6e7-c152-4dea-a3ff-821de76d7f5a_default.webp"
MARK = "increasecooldown"  # marker tag, outside the shared-cooldown list (live table read 2026-12-07)

# Tuned numbers (sim run i, frozen 2026-12-08)
SACK, WINDOW, CLOCK, COAL = 240, 25, 10, 80
LEVEL, POOLS, STATS = 75, 2, 3
QUEST_LEVEL = 70

PLACEMENT = "N96HuqxVcbjJ9rmenJxP_"  # White Christmas Tree, sector 555
TREE_AI = "4lX7yOmI-UDRJs_fOzvBC"
SCENE = "avDeI_BKTzCclqDx1BZD6"  # PLACEHOLDER: "Frozen Village Square"
# "Krampus" is a player's username (KRAMPUS, level 4, read 2026-12-08 via profile.searchUsers): push/733's
# updateAi was refused "Username already taken". Usernames are shared by players and AIs, so the AI is
# "The Krampus" (free on the same search). Quest prose keeps "Krampus".
AI_NAME = "The Krampus"
RESUME_AI = None  # set by --resume-ai: push/733 created ekxO2D4qhJZ2N0o8TKzVU, then its fill was refused
STASH = "RjuNtOL3eSKFYOSU2dfg0"  # Krampus' Secret Stash, job 730, hidden
STASH_ICON = "https://bbenpyo9uu.ufs.sh/f/0tzd8oDeiVIzgKxlU8Scr3oOmAWxUNbREgn16fIK4YXGkvBi"
STOCKING_Q = "HM45j6bI33q-gRzH7CZk6"  # job 731
SNOWBALL_Q = "Pti8MxRT-LMQvLAKdJ08Z"  # job 731
POOL = {"stocking": 50, "snowball": 35, "naughty": 15}
IDS = {}


def fx(f, t, power, rounds=None, target="INHERIT", **kw):
    vals = {"power": power, "target": target}
    if rounds is not None:
        vals["rounds"] = rounds
    if t == "damage":
        vals.update(calculation="formula", statTypes=["Highest"], generalTypes=["Highest"], elements=[])
    vals.update(kw)
    return f.tag(t, **vals)


def jutsu(f, key, name, desc, battle, target, rng, cd, ap, effects):
    return f.entry("jutsu", "create", name=name, srcId=f"{P}_j_{key}", data={
        "name": name, "description": desc, "battleDescription": battle,
        "jutsuType": "AI", "jutsuRank": "S", "requiredRank": "STUDENT", "requiredLevel": 1,
        "jutsuWeapon": "NONE", "target": target, "method": "SINGLE", "range": rng, "cooldown": cd,
        "actionCostPerc": ap, "healthCost": 0, "chakraCost": 0, "staminaCost": 0, "extraBaseCost": 0,
        "healthCostReducePerLvl": 0, "chakraCostReducePerLvl": 0, "staminaCostReducePerLvl": 0,
        "battleUsageType": "PVE", "elementClassification": "None", "statClassification": "Highest",
        "effects": effects, "hidden": True, "injectableInBattle": False, "bloodlineId": "", "villageId": "",
        "image": DEFAULT_ICON, "requiredBloodlineItemId": None, "requiredStrength": None, "requiredSpeed": None,
        "requiredIntelligence": None, "requiredWillpower": None,
        **{f"required{m}Mastery": None for m in ("Bloodline", "Bukijutsu", "Genjutsu", "Ninjutsu", "Sage", "Taijutsu")},
    })


def build_jutsu(f):
    return {
        "rattle": jutsu(f, "rattle", "Rattling Chains",
                        "Krampus rattles his chains and opens his sack. Whoever is closest is going in it next.",
                        "%user rattles his chains and opens his sack. Someone is going in it.",
                        "SELF", 0, 3, 40,
                        [fx(f, MARK, 1, 1, target="SELF", calculation="static", actionsAffected=[])]),
        "sack": jutsu(f, "sack", "Into the Sack",
                      "Krampus stuffs the closest naughty child into his sack and gives it a beating. Tying it off "
                      "leaves him open for a moment.",
                      "%user stuffs %target into his sack and beats it with a birch switch. He stops to tie it off.",
                      "OPPONENT", 2, 3, 60,
                      [fx(f, "damage", SACK),
                       fx(f, "increasedamagetaken", WINDOW, 2, target="SELF", friendlyFire="ALL")]),
        "check": jutsu(f, "check", "Checking It Twice",
                       "Krampus checks the Naughty List again. Every name he finds makes him angrier.",
                       "%user unrolls the Naughty List and checks it twice.",
                       "SELF", 0, 4, 40,
                       [fx(f, "increasedamagegiven", CLOCK, 99, target="SELF", friendlyFire="ALL")]),
        "coal": jutsu(f, "coal", "Coal for the Naughty",
                      "A lump of coal, thrown hard, for everyone on the list.",
                      "%user hurls a lump of coal at %target. Naughty.",
                      "OPPONENT", 5, 2, 60, [fx(f, "damage", COAL)]),
    }


def livefix_jutsu(entry):
    """Live jutsu.update drift (connector read 2026-11-25, as push/622): statClassification None, no statTypes,
    animationScale on every effect."""
    d = entry["data"]
    d["statClassification"] = "None"
    for e in d["effects"]:
        e.pop("statTypes", None)
        e.setdefault("animationScale", 1)
    return entry


def build_ai(f, J):
    jid = lambda k: IDS[J[k]["srcId"]]  # noqa: E731
    near = lambda v: f.condition("distance_lower_than", value=v, target="CLOSEST_OPPONENT")  # noqa: E731
    marked = lambda: f.condition("has_effect", effectType=MARK, threshold=1)  # noqa: E731
    use = lambda k, tgt: f.action("use_specific_jutsu", jutsuId=jid(k), target=tgt)  # noqa: E731
    rules, _ = f.rules(
        f.rule(marked(), near(3), action=use("sack", "CLOSEST_OPPONENT")),
        f.rule(marked(), action=f.action("move_towards_opponent", target="CLOSEST_OPPONENT")),
        f.rule(action=use("rattle", "SELF")),
        f.rule(action=use("check", "SELF")),
        f.rule(near(6), action=use("coal", "CLOSEST_OPPONENT")),
        f.rule(near(2), action=f.action("use_specific_jutsu", jutsuId="basicAttack", target="CLOSEST_OPPONENT")),
        f.rule(action=f.action("move_towards_opponent", target="CLOSEST_OPPONENT")),
    )  # the factory treats the unconditional move as terminal (law 41), so the sim's end_turn tail is dropped
    # Factory has no "ai" entity (enemy.py builds AI entries as plain dicts, as push/623 did); the shape below is
    # The Gobblefather's create from push/623, which ran CONFIRMED.
    e = {"name": AI_NAME, "entity": "ai", "slot": "create", "srcId": f"{P}_ai_krampus", "data": {
        "username": AI_NAME, "level": LEVEL, "rank": "JONIN", "regeneration": 60,
        "poolsMultiplier": POOLS, "statsMultiplier": STATS, "isSummon": False, "hidden": True,
        "primaryElement": "None", "secondaryElement": "",
        "jutsus": [jid(k) for k in ("rattle", "sack", "check", "coal")],
        "rules": rules, "includeDefaultRules": False,
        "strength": 100, "intelligence": 100, "willpower": 100, "speed": 100,
        "ninjutsuMastery": 150, "genjutsuMastery": 150, "taijutsuMastery": 300, "bukijutsuMastery": 150,
        "bloodlineMastery": 10, "sageMastery": 10, "offence": 100, "defence": 100,
        "preferredGeneral1": "Strength", "preferredGeneral2": "Speed", "gender": "Male",
    }}
    if RESUME_AI:  # push/733b: fill the AI record push/733 created before its rename refusal
        e["slot"], e["targetId"] = "edit", RESUME_AI
    return e


REWARD0 = {"reward_hunter_items": False, "reward_gathering_items": False}


def objectives():
    return [
        {"id": "d_ask", "task": "dialog", "sceneBackground": SCENE, "sceneCharacters": [],
         "overworldPlacementId": PLACEMENT,
         "description": "Chains rattle somewhere behind the White Christmas Tree. A tall shape with horns steps out "
         "of the snow, a sack over one shoulder and a long list in his hand. Your name is on it.",
         "nextObjectiveId": [{"text": "Face Krampus", "nextObjectiveId": "b_krampus"}],
         **REWARD0},
        {"id": "b_krampus", "task": "start_battle", "sceneBackground": SCENE, "sceneCharacters": [],
         "description": "", "completionOutcome": "Win",
         "failDescription": "You failed to defeat the opponent", "fleeDescription": "You fled from the opponent",
         "drawDescription": "The battle ended in a draw", "scaleGains": 1, "allyAIs": [],
         "opponentAIs": [{"ids": [RESUME_AI or f"@ai:{P}_ai_krampus"], "number": 1, "quantity": 1}],
         "opponent_scaled_to_user": True, "keepOriginalPools": False,
         "nextObjectiveId": "w_done", "failObjectiveId": "r_lost", "applyBuffs": [], "applyDebuffs": [],
         **REWARD0},
        {"id": "r_lost", "task": "reset_quest", "resetObjectiveId": "d_ask", "sceneBackground": SCENE,
         "sceneCharacters": [],
         "description": "You wriggle out of the sack and run. Krampus is still waiting by the tree, list in hand.",
         **REWARD0},
        {"id": "w_done", "task": "win_quest", "sceneBackground": SCENE, "sceneCharacters": [],
         "description": "Krampus drops his sack and disappears into the snow, chains and all. Whatever he took from "
         "the naughty children this year is still in the sack, and now it is yours.",
         "reward_exp": 0, "reward_items": [{"ids": [STASH], "number": 100, "quantity": 1}], **REWARD0},
    ]


DESC = ("Krampus has come to the White Christmas Tree with his sack and the Naughty List, and your name is on it. "
        "Beat him and take what is in his sack.<br><br><i>Ask at the White Christmas Tree (sector 555). Once a week, "
        "from level 70.</i>")


def quest():
    return {"entity": "quest", "slot": "create", "srcId": f"{P}_quest", "phase": 2, "name": "The Naughty List",
            "data": {
                "name": "The Naughty List", "description": DESC, "image": STASH_ICON, "questType": "overworld",
                "questRank": "C", "successDescription": "Krampus ran off without his sack.",
                "retryDelay": "weekly", "attemptDelay": "none", "consecutiveObjectives": True, "hidden": True,
                "requiredLevel": QUEST_LEVEL, "maxLevel": 100, "maxAttempts": 100, "maxCompletes": 20,
                "prerequisiteQuestId": None, "tierLevel": None, "requiredVillage": None, "requiredBloodlineId": None,
                "startsAt": None, "endsAt": None,
                "content": {"objectives": objectives(), "sceneBackground": SCENE, "sceneCharacters": [],
                            "entryItems": [], "isolated": False, "rewardMode": "all", "rewardPickCount": 1,
                            "reward": {}}}}


def check_graph(objs):
    ids = [o["id"] for o in objs]
    assert len(ids) == len(set(ids))
    by = {o["id"]: o for o in objs}
    edges = []
    for o in objs:
        n = o.get("nextObjectiveId")
        edges += [c["nextObjectiveId"] for c in n] if isinstance(n, list) else ([n] if n else [])
        if o.get("failObjectiveId"):
            edges.append(o["failObjectiveId"])
        if o["task"] == "reset_quest":
            assert by[o["resetObjectiveId"]]["task"] == "dialog"
        for d in ("—", "–"):
            assert d not in o.get("description", ""), o["id"]
    assert not set(edges) - set(ids), set(edges) - set(ids)
    assert [i for i in ids if i not in edges] == ["d_ask"]
    assert objs[0]["overworldPlacementId"] == PLACEMENT
    b = by["b_krampus"]
    assert b["failObjectiveId"] and b["opponent_scaled_to_user"] is True
    gates = [o for o in objs if isinstance(o.get("nextObjectiveId"), list)
             and any(c["nextObjectiveId"] == "b_krampus" for c in o["nextObjectiveId"])]
    assert gates and all(g["task"] == "dialog" for g in gates)


def verify_ai(e):
    d = e["data"]
    assert d["hidden"] is True and d["includeDefaultRules"] is False and len(d["rules"]) <= 12
    for r in d["rules"]:
        j = r["action"].get("jutsuId")
        assert j is None or j == "basicAttack" or j in d["jutsus"], j
        for c in r["conditions"]:
            if c["type"] == "has_effect":
                assert c["threshold"] >= 1
    assert d["rules"][-1]["action"]["type"] == "move_towards_opponent"


def write(path, m):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(os.path.relpath(path, ROOT) if path.startswith(ROOT) else path)


def main():
    args = sys.argv[1:]
    for v in (PLACEMENT, TREE_AI, SCENE, STASH, STOCKING_Q, SNOWBALL_Q):
        assert NANO.match(v), v
    assert sum(POOL.values()) == 100
    check_graph(objectives())
    for t in (DESC,):
        assert "—" not in t and "–" not in t

    if args[:1] == ["attach"]:
        nid = args[args.index("--naughty") + 1]
        assert NANO.match(nid)
        live = json.load(open(os.path.join(ROOT, "state", "xmas_tree", "placement_after_2026-12-07.json")))["record"]
        keep = ["aiTemplateUserId", "interactionType", "sectorType", "locationType", "sector", "longitude", "latitude",
                "sectorList", "isActive", "wanderRadius", "spawnCount", "groupMin", "groupMax", "habitats",
                "wildOnly", "mapScale"]
        data = {k: live[k] for k in keep}
        data["quests"] = [{"questId": STOCKING_Q, "chance": POOL["stocking"]},
                          {"questId": SNOWBALL_Q, "chance": POOL["snowball"]},
                          {"questId": nid, "chance": POOL["naughty"]}]
        write(OUT_P, {"_note": "push/733 step 2: overworldAi.upsertPlacement for the White Christmas Tree. Pool "
                               "Stocking Stuffers 50, Snowball Fight 35, The Naughty List 15 (all hidden, so players "
                               "still see nothing). Every other field is the 2026-12-07 read-back after push/731. "
                               "Re-read the placement first (overworldAi.getPlacementsForAi) and stop if anything "
                               "differs; read it back after. Generated by push/732_krampus.gen.py; do not hand-edit.",
                      "endpoint": "overworldAi.upsertPlacement", "input": {"id": PLACEMENT, "data": data}})
        return

    f = Factory(ctors=CTORS, entities=ENTS, checks=CHECKS)
    J = build_jutsu(f)
    if not args:
        man = f.manifest(list(J.values()))
        items = [livefix_jutsu(i) for i in man["items"]]
        assert all(i["data"]["hidden"] is True for i in items)
        write(OUT_J, {"_note": "push/732: Krampus (The Naughty List) step 1 of 2, 4 AI jutsu, HIDDEN. Keep the "
                               "results bundle: push/733 (AI + quest) is built from it with --ids. Generated by "
                               "push/732_krampus.gen.py; do not hand-edit.",
                      "dedupNames": True, "items": items})
        led = os.path.join(ROOT, "state", "validate_exceptions", "732_krampus_jutsu.json")
        with open(led, "w", encoding="utf-8") as fh:
            json.dump({
                "manifest": "push/732_krampus_jutsu.json",
                "ruling": "Director's freeze and go for Krampus, 2026-12-08 04:09 UTC ('Build Krampus'). Contract-pin "
                          "gaps only, listed so the run is not blocked.",
                "reason": "(1) Law 6 (power caps at 100 per row) does not hold for damage at the game pin: "
                          "validators/combat.ts DamageTag takes PowerAttributes, power min 0 with no max (2544f85), "
                          "and the live jutsu.update schema (getEndpointSchema 2026-12-08) gives damage power "
                          "minimum 0 and no maximum. Into the Sack's 240 is the sim-tested number. (2) Law 4 / L06: "
                          "the live jutsu.update damage variant has generalTypes and no statTypes (same read, and "
                          "push/622 ran this shape); the generator strips statTypes after construction. The law "
                          "text needs the law-reconciliation pass (Lane A, not done here).",
                "sha256": hashlib.sha256(open(OUT_J, "rb").read()).hexdigest(),
                "accepted": [
                    "ERROR  [jutsu:Into the Sack]: law 6: effect 'damage' power 240 exceeds the cap of 100 (rows are "
                    "rounded down)",
                    "ERROR  [jutsu:Into the Sack]: law 4: formula effect 'damage' requires BOTH statTypes AND "
                    "generalTypes; an empty one silently zeroes the damage",
                    "ERROR  [jutsu:Coal for the Naughty]: law 4: formula effect 'damage' requires BOTH statTypes AND "
                    "generalTypes; an empty one silently zeroes the damage"]}, fh, indent=1)
            fh.write("\n")
        print(os.path.relpath(led, ROOT))
        return
    global RESUME_AI, OUT_A
    if "--resume-ai" in args:
        k = args.index("--resume-ai"); RESUME_AI = args[k + 1]; del args[k:k + 2]
        OUT_A = os.path.join(ROOT, "push", "733b_krampus_ai_quest.json")
    if args[0] == "--ids":
        im = dict(json.load(open(args[1])).get("idmap") or {})
        missing = [j["srcId"] for j in J.values() if j["srcId"] not in im]
        if missing:
            raise SystemExit(f"bundle has no id for {missing}: run push/732 first")
        IDS.update({j["srcId"]: im[j["srcId"]] for j in J.values()})
        out = OUT_A
    elif args[0] == "--dry":
        IDS.update({j["srcId"]: "DRY" + format(n, "018d") for n, j in enumerate(J.values())})
        out = "/tmp/733_krampus_ai_quest.dry.json"
    else:
        raise SystemExit(__doc__)
    ai = build_ai(f, J)
    verify_ai(ai)
    ai_items = [ai]
    q = quest()
    man = {"_note": "push/733: Krampus (The Naughty List) step 2 of 2, the Krampus AI (rules on the AI, literal "
                    "jutsu ids from push/732) and The Naughty List quest, HIDDEN. Then run "
                    "push/733_tree_pool_upsert.json (attach mode) to put the quest on the tree at 15. 733b fills the AI push/733 created (rename refused: Krampus is a player name). Generated by "
                    "push/732_krampus.gen.py --ids; do not hand-edit.",
           "dedupNames": True, "items": ai_items + [q]}
    for i in man["items"]:
        assert i["data"]["hidden"] is True
    write(out, man)
    if out == OUT_A:
        led = os.path.join(ROOT, "state", "validate_exceptions", os.path.basename(out))
        with open(led, "w", encoding="utf-8") as fh:
            json.dump({"manifest": os.path.relpath(out, ROOT), "ruling": "RUL-2026-10-25-009",
                       "reason": "validate.py law 14 / L05 demands preferredStat on an AI create; the game's AI "
                                 "schema no longer has preferredStat (removed upstream) and Forge refuses the key",
                       "sha256": hashlib.sha256(open(out, "rb").read()).hexdigest(),
                       "accepted": [f"ERROR  [ai:{AI_NAME}]: law 14: AI create missing required field 'preferredStat' "
                                    "(builder lint L05 rejects this)"]}, fh, indent=1)
            fh.write("\n")
        print(os.path.relpath(led, ROOT))


if __name__ == "__main__":
    main()
