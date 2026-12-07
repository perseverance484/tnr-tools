#!/usr/bin/env python3
"""Christmas caches for the White Christmas Tree (sector 555): 10 new holiday items and 3 weighted caches, all HIDDEN.

    python3 push/730_xmas_caches.gen.py          # writes push/730_xmas_caches_ut.json (needs state/xmas_upload/uploaded.json)
    python3 push/730_xmas_caches.gen.py --gate   # writes a gate copy with the engine default image, for validate/plan

Design of record: /mnt/project-files/tnr/events/christmas_caches/sheet.json + DESIGN.md (director's picks Dec 7:
items BOTH incl. Krampus' Draught, meals not tradable, items and caches only, no quests or event window yet).
Every item is cloned from a live base record read Dec 7 (state/xmas_caches_bases/), with only the named changes.
Caches use the rc335 weighted-cache chassis (push/rc335_A2_create_caches_ut.json).
Icons: art/xmas_caches/*.webp, uploaded to the director's UploadThing by .github/workflows/xmas_upload.yml.
"""
import copy
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASES = os.path.join(ROOT, "state/xmas_caches_bases")
ART = "art/xmas_caches"
UPLOADED = os.path.join(ROOT, "state/xmas_upload/uploaded.json")
PLACEHOLDER = "https://uploadthing.b-cdn.net/f/630cf6e7-c152-4dea-a3ff-821de76d7f5a_default.webp"  # engine default (45e)
GATE = "--gate" in sys.argv

SCHEMA = json.load(open(os.path.join(ROOT, "skills/building-tnr-content/data/45d_DATA_entity_schemas.json")))
ITEM_FIELDS = SCHEMA["entities"]["item"]["fields"]


def base(name):
    return json.load(open(os.path.join(BASES, name)))


MEALS = base("meals_effects.json")

# ---------------------------------------------------------------------------------------------------------------
# Live ids of existing items in the caches (captures/holiday_twins_2026-12-06.md, read live Dec 6)
# ---------------------------------------------------------------------------------------------------------------
LIVE = {
    "Winter's Blessing": "KjILRzjRiluByp7pxif4R",
    "Festive Firecrackers": "AzBj2uMXW9cIn-zr_DMCP",
    "Frostlight Chakra Pill": "qGPxP5CoclNUUXU2AFmUZ",
    "Winter's Edge Kunai": "d0HAKgfZvnea1jLP4Vvls",
    "Blizzard Smoke Bomb": "emxSRqcexHz4dWT7SKkNT",
    "Dr. Kim's Holiday Miracle": "NgPS24eHepNM2pCfsWxT0",
    "Hollythorn Kunai": "tC9kL6Js3dIXkZr3EBWPd",
    "Winterstride Pill": "l3HgihzhNwnwolStam4kQ",
    "Winterstride Pill II": "Dr_nruehvVnpZpmf91Q-5",
    "Frostlight Chakra Pill II": "SsvsigPXq9r28GltQsPuW",
    "Dr. Kim's Hollybane Potion": "ZlwowGm7ittOjJDgYXFJq",
    "Dr. Kim's Holiday Havoc": "fHWcV6dKsYqeP77Qm7TjQ",
    "Frostbite Needles": "UN-cPlHQW2TNz5o1uVYXt",
    "Little Yuletide Remedy": "nMG-wMhRRXYmmN4EQA5je",
}

FILES = {
    "xmas_apple_pie": "xmas_yuletide_apple_pie_a.webp",
    "xmas_crepes": "xmas_gingerbread_crepes_a.webp",
    "xmas_stew": "xmas_fireside_mulled_stew_a.webp",
    "xmas_eggnog": "xmas_eggnog_rice_pudding_a.webp",
    "xmas_snowball": "xmas_packed_snowball_a.webp",
    "xmas_coal": "xmas_lump_of_coal_a.webp",
    "xmas_k_chakra": "xmas_krampus_chakra_pill_a.webp",
    "xmas_k_stamina": "xmas_krampus_stamina_pill_a.webp",
    "xmas_k_draught": "xmas_krampus_draught_a.webp",
    "xmas_stocking": "xmas_holiday_stocking_a.webp",
    "xmas_gift_box": "xmas_yuletide_gift_box_a.webp",
    "xmas_stash": "xmas_krampus_secret_stash_a.webp",
}


def sha(path):
    return hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest()


def upload_list():
    return {"_note": "Job 730: the 12 Christmas cache icons for the director's own UploadThing.",
            "files": [{"srcId": s, "file": f, "path": f"{ART}/{f}", "sha256": sha(f"{ART}/{f}")} for s, f in FILES.items()]}


def image(src):
    if GATE:
        return PLACEHOLDER
    up = json.load(open(UPLOADED))["files"]
    rec = up[src]
    assert rec["sha256"] == sha(f"{ART}/{FILES[src]}"), f"{src}: uploaded file is not the committed one"
    return rec["url"]


# ---------------------------------------------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------------------------------------------
def clone(rec, src, name, description, rarity, **over):
    d = {k: copy.deepcopy(v) for k, v in rec.items() if k in ITEM_FIELDS}
    d.update({
        "name": name, "description": description, "rarity": rarity, "image": image(src),
        "hidden": True, "inShop": False, "isEventItem": False,
        "canBeTraded": False, "auctionMinPrice": None, "auctionMaxPrice": None,
        "canBeCrafted": False, "canBeImbued": False, "canBeHunted": False, "canBeGathered": False,
        "purchaseLimit": None, "purchaseLimitPeriod": "NONE", "expireFromStoreAt": None,
        "battleUsageType": "BOTH", "craftingRequirements": [], "parentItemId": None,
    })
    d.update(over)
    return {"name": name, "entity": "item", "slot": "create", "srcId": src, "phase": 1, "data": d}


def eff(e, **over):
    e = copy.deepcopy(e)
    e.update(over)
    return e


PIE = base("apple_pie.json")
CREPES = base("berry_crepes.json")
FIRE = base("festive_firecrackers.json")
FCP2 = base("frostlight_chakra_pill_ii.json")
WS = base("winterstride_pill.json")
SNOW = base("snowball.json")
POT = base("pve_potion_bottle.json")

STEW = MEALS["Hearty Beef Stew"]
PUD = MEALS["Snowdrift Rice Pudding"]

ITEMS = [
    clone(PIE, "xmas_apple_pie", "Yuletide Apple Pie",
          "A golden lattice pie of spiced apples, still warm from the hearth and dusted with holiday sugar.", "RARE",
          mealDurationSeconds=3600,
          effects=[eff(PIE["effects"][0], description="Increases damage dealt by 2.5% for 2 rounds.")]),
    clone(CREPES, "xmas_crepes", "Gingerbread Crêpes",
          "Thin gingerbread crêpes folded around cinnamon cream and drizzled with warm molasses.", "EPIC",
          mealDurationSeconds=3600,
          effects=[eff(CREPES["effects"][0], description="Increases the power of direct-damage effects on jutsu you use by 3.")]),
    clone(PIE, "xmas_stew", "Fireside Mulled Stew",
          "A thick winter stew simmered all night over the fire with mulled spices and root vegetables.", "RARE",
          mealDurationSeconds=3000, canStack=STEW["canStack"], stackSize=STEW["stackSize"],
          effects=[eff(STEW["effects"][0], description="Increases your regeneration by 10.")]),
    clone(PIE, "xmas_eggnog", "Eggnog Rice Pudding",
          "Creamy rice pudding slow-cooked in spiced eggnog and finished with a pinch of nutmeg.", "EPIC",
          mealDurationSeconds=10800, canStack=PUD["canStack"], stackSize=PUD["stackSize"],
          effects=[eff(PUD["effects"][0], description="Increases the power of healing effects on jutsu you use by 5%.")]),
    clone(SNOW, "xmas_snowball", "Packed Snowball",
          "Snow packed hard and tight until it is more ice than fluff. It stings.", "RARE",
          battleDescription="%user hurls a hard-packed snowball at %target, landing with a sharp, icy crack.",
          effects=[eff(SNOW["effects"][0], power=30, description="Deals damage to the target.")]),
    clone(FIRE, "xmas_coal", "Lump of Coal",
          "A smouldering lump of coal from Krampus' sack, saved for the very naughtiest.", "EPIC",
          battleDescription="%user hurls a smouldering lump of coal at %target; it bursts into a cloud of burning embers.",
          effects=[eff(FIRE["effects"][0], power=25, description="The target takes an extra 25% of incoming damage as afterburn for 2 rounds."),
                   eff(FIRE["effects"][1], description="The target takes 15% more damage for 2 rounds.")]),
    clone(FCP2, "xmas_k_chakra", "Krampus' Chakra Pill",
          "A pitch-black pill from Krampus' stash that burns with a cold, wicked chakra.", "LEGENDARY",
          canBeTraded=False,
          battleDescription="%user swallows Krampus' Chakra Pill, and a cold, wicked surge of chakra floods through them.",
          effects=[eff(FCP2["effects"][0], power=20, description="Increases damage dealt by 20% for 2 rounds."),
                   eff(FCP2["effects"][1], description="Increases damage dealt by a further 15% for 2 rounds.")]),
    clone(WS, "xmas_k_stamina", "Krampus' Stamina Pill",
          "A gnarled, bark-brown pill from Krampus' stash. Bitter, but it hardens the body like old oak.", "LEGENDARY",
          battleDescription="%user swallows Krampus' Stamina Pill, and their body hardens like old oak.",
          effects=[eff(WS["effects"][0], power=25, description="Reduces damage taken by 25% for 2 rounds."),
                   eff(WS["effects"][1], description="Reduces chakra and stamina costs by 30% for 2 rounds.")]),
    clone(POT, "xmas_k_draught", "Krampus' Draught",
          "A dark, bubbling draught brewed in Krampus' cauldron. It restores health, chakra and stamina.", "EPIC",
          battleDescription="%user drains Krampus' Draught in one gulp, restoring their health, chakra and stamina.",
          effects=[eff(POT["effects"][0], power=35, description="Restores 35% of health, chakra and stamina.")]),
]

# ---------------------------------------------------------------------------------------------------------------
# Caches (rc335 chassis)
# ---------------------------------------------------------------------------------------------------------------
RC = json.load(open(os.path.join(ROOT, "push/rc335_A2_create_caches_ut.json")))["items"][1]["data"]
NEW = {it["data"]["name"]: f"@item:{it['srcId']}" for it in ITEMS}
COLORS = {"Common": "#9ca3af", "Rare": "#3b82f6", "Epic": "#a855f7", "Legendary": "#f59e0b"}


def pct(bp):
    s = f"{bp / 100:.2f}".rstrip("0").rstrip(".")
    return s + "%"


def cache(src, name, flavor, rarity, rolls, tiers):
    wc_tiers, lines = [], []
    assert sum(p for _, p, _ in tiers) == 10000, name
    for tname, prob, entries in tiers:
        wc_tiers.append({"name": tname, "probability": prob,
                         "entries": [{"items": [{"itemId": LIVE.get(n) or NEW[n], "quantity": q}]} for n, q in entries]})
        names = [f"{n} ×{q}" for n, q in entries]
        listed = ", ".join(names[:-1]) + " or " + names[-1] if len(names) > 1 else names[0]
        each = f" <i>({pct(prob / len(entries))} each)</i>" if len(entries) > 1 else ""
        lines.append(f'<span style="color:{COLORS[tname]}">◆</span> <b>{tname} {pct(prob)}</b> · {listed}{each}')
    desc = f"<i>{flavor}</i><br><br>{rolls} rolls. <b>Each roll:</b><br>" + "<br>".join(lines)
    d = copy.deepcopy(RC)
    e = d["effects"][0]
    e["description"] = f"{name}: {rolls} rolls"
    e["weightedCache"] = {"version": 1, "displayName": name, "rolls": [{"count": rolls, "probability": 10000}], "tiers": wc_tiers}
    d.update({"name": name, "description": desc, "image": image(src), "rarity": rarity, "hidden": True})
    return {"name": name, "entity": "item", "slot": "create", "srcId": src, "phase": 2, "data": d}


CACHES = [
    cache("xmas_stocking", "Holiday Stocking",
          "A red felt stocking hung by the White Christmas Tree, stuffed with treats and winter gear.", "COMMON", 2, [
              ("Common", 5000, [("Winter's Edge Kunai", 10), ("Winterstride Pill II", 3)]),
              ("Rare", 4500, [("Yuletide Apple Pie", 2), ("Fireside Mulled Stew", 2), ("Packed Snowball", 5),
                              ("Hollythorn Kunai", 10), ("Frostlight Chakra Pill II", 3)]),
              ("Epic", 500, [("Gingerbread Crêpes", 2), ("Eggnog Rice Pudding", 1)]),
          ]),
    cache("xmas_gift_box", "Yuletide Gift Box",
          "A gift box wrapped in silver paper and tied with a green ribbon. Something rattles inside.", "RARE", 2, [
              ("Rare", 8000, [("Little Yuletide Remedy", 5), ("Festive Firecrackers", 5), ("Dr. Kim's Hollybane Potion", 3),
                              ("Frostlight Chakra Pill", 5), ("Winterstride Pill", 3)]),
              ("Epic", 2000, [("Blizzard Smoke Bomb", 2), ("Dr. Kim's Holiday Havoc", 2), ("Eggnog Rice Pudding", 2)]),
          ]),
    cache("xmas_stash", "Krampus' Secret Stash",
          "A soot-black sack torn from Krampus himself. Whatever the naughty lost this year ended up in here.", "EPIC", 3, [
              ("Rare", 5000, [("Winter's Blessing", 3)]),
              ("Epic", 3500, [("Lump of Coal", 5), ("Krampus' Draught", 3)]),
              ("Legendary", 1500, [("Krampus' Chakra Pill", 3), ("Krampus' Stamina Pill", 3),
                                   ("Dr. Kim's Holiday Miracle", 1), ("Frostbite Needles", 2)]),
          ]),
]

# Renderer keys newer than Forge's pinned key set (3314d122): Forge refuses them, but the live item.update schema
# (read Dec 7 2026) accepts them on afterburn/damage/increasedamagegiven. They are stripped here and written back after
# the create by a direct full-record item.update (FOLLOWUP), read back first.
POST_PIN = ("animationOffsetY", "projectileScale", "projectileAnimation")
FOLLOWUP = {}
for it in ITEMS:
    for i, e in enumerate(it["data"]["effects"]):
        extra = {k: e.pop(k) for k in POST_PIN if k in e}
        if extra:
            FOLLOWUP.setdefault(it["srcId"], {})[i] = extra

ALL = ITEMS + CACHES
NOTE = ("Job 730: Christmas caches for the White Christmas Tree (sector 555). 9 new holiday items + Eggnog Rice Pudding "
        "(phase 1) and 3 weighted caches (phase 2), all created HIDDEN; they stay hidden until the event opens. "
        "Icons on the director's UploadThing (state/xmas_upload). Generated by push/730_xmas_caches.gen.py; do not hand-edit.")

if __name__ == "__main__":
    json.dump(upload_list(), open(os.path.join(ROOT, "state/xmas_upload/upload_list.json"), "w"), indent=1, ensure_ascii=False)
    m = {"_note": NOTE + (" GATE COPY: engine default image, never run." if GATE else ""), "dedupNames": True, "items": ALL,
         "capture": {"after": [{"proc": "item.getItemWithCraftingRequirements", "input": {"id": f"@item:{it['srcId']}"}} for it in ALL]}}
    json.dump(FOLLOWUP, open(os.path.join(ROOT, "state/xmas_upload/art_followup.json"), "w"), indent=1)
    out = sys.argv[sys.argv.index("-o") + 1] if "-o" in sys.argv else os.path.join(ROOT, "push/730_xmas_caches_ut.json")
    json.dump(m, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {out}: {len(ITEMS)} items, {len(CACHES)} caches")
    for c in CACHES:
        print(" ", c["name"], "|", c["data"]["description"].split("<br><br>")[1].replace("<br>", "\n    "))
