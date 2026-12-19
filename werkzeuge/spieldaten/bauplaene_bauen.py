# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       15.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Baut bauplaene_spiel.json: alle Baupläne aus den Spieldaten von Star Citizen
#   (Game2.dcb, libs/foundry/records/crafting/blueprints/crafting). Der Planer
#   nimmt die Baupläne weiter von star-head.de und ergänzt damit, was dort fehlt
#   oder nur einen Rohnamen hat. Die Kategorien kommen ganz von hier.
#
#   Ergebnis:
#     items  Kennung des Gegenstands (gid) -> [Name wie im Spiel ('' = keiner), feiner Typ
#            (Schlüssel der Taxonomie TAXO im Seitenbau)]
#     extra  Baupläne, die star-head nicht führt: gid, name, costs wie im Planer,
#            dazu Größe, Grad und Klasse
#     fix    gid -> {"sh": Rezept von star-head, "neu": Rezept der Spieldaten}, wo
#            beide voneinander abweichen. Der Seitenbau berichtigt nur, solange
#            star-head noch dasselbe abweichende Rezept liefert.
#
#   Mengen: standardCargoUnits × 1000, Gegenstände in Stück; so führt sie auch star-head
#   (geprüft an 1.575 gemeinsamen Bauplänen). Baupläne ohne Namen im Spiel
#   (Platzhalter) kommen nicht als Ergänzung in den Katalog.
#
#   Aufruf (bei jedem neuen Patch einmal, dann die JSON committen; vorher den
#   Planer einmal bauen, damit data.json den aktuellen Stand von star-head hat):
#     py werkzeuge/spieldaten/bauplaene_bauen.py --p4k "F:\...\StarCitizen\LIVE\Data.p4k" --patch 4.10.3
#     py werkzeuge/spieldaten/bauplaene_bauen.py --ordner "E:\ssc data\_claude_extrakt" --patch 4.10.3
#
#   Benötigt: Python 3.14+ (für die p4k).
# =============================================================================
"""Build bauplaene_spiel.json (all craftable blueprints) from Star Citizen's game data."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import dcb as dcbmod  # noqa: E402
from bauplan_quellen_bauen import Reader, ini  # noqa: E402

from bauplan_planer_bauen import OUT_JSON, SPIEL, TAXO, spec_fields  # noqa: E402

NONE = 0xFFFFFFFF
#: Attach type of the item -> fine type, where the type alone decides.
TYPES = {
    "Char_Armor_Undersuit": "Undersuit", "Char_Armor_Backpack": "Backpack", "Cooler": "Cooler", "Shield": "Shield",
    "PowerPlant": "Power Plant", "QuantumDrive": "Quantum Drive", "Radar": "Radar", "SalvageHead": "Salvage Head",
    "SalvageModifier": "Salvage Modifier", "TractorBeam": "Tractor Beam", "WeaponMining": "Mining Laser",
    "MiningModifier": "Mining Module", "Container": "Ore Pod", "DockingCollar": "Fuel Nozzle",
    "WeaponAttachment": "Magazine", "Misc": "Mission Item", "Cargo": "Mission Item",
}
#: Subtype of a weapon attachment -> fine type; any other subtype stays "Magazine".
ATTACH = {"IronSight": "Optic", "Barrel": "Barrel Attachment", "BottomAttachment": "Underbarrel"}
#: "Item Type" / "Class" line of a weapon's description -> fine type.
WEAPONS = {
    "Distortion Cannon": "Dist. Cannon", "Distortion Repeater": "Dist. Repeater", "Mass Driver Cannon": "Mass Driver",
    "Ballistic Scattergun": "Scatter Gun", "Laser Scattergun": "Scatter Gun", "Plasma Scattergun": "Scatter Gun",
    "Assault Rifle": "FPS, Rifle", "Rifle": "FPS, Rifle", "LMG": "FPS, LMG", "SMG": "FPS, SMG",
    "Shotgun": "FPS, Shotgun", "Sniper Rifle": "FPS, Sniper", "Pistol": "FPS, Pistol", "Frag Pistol": "FPS, Pistol",
}
RE_LINE = re.compile(r"(?:Item Type|Type|Class):\s*(.+)")


def clean(text: str | None) -> str:
    """Name without literal line breaks and surrounding blanks; placeholders count as no name."""
    t = re.sub(r"\s+", " ", (text or "").replace("\\n", " ").replace("\xa0", " ")).strip()
    return "" if "PLACEHOLDER" in t else t


def fine_type(kind: str, sub: str, desc: str) -> str:
    """Fine item type (key of TAXO) from the attach type, its subtype and the description; '' if unknown."""
    if kind == "WeaponAttachment" and sub in ATTACH:
        return ATTACH[sub]
    if kind in TYPES:
        return TYPES[kind]
    if kind == "Char_Armor_Helmet":
        return f"{sub} Helmet" if sub in ("Light", "Medium", "Heavy") else "Helmet"
    if kind == "Gadget" and "Mining Gadget" in desc:
        return "Mining Gadget"
    if kind.startswith("Char_Armor_"):
        return f"{sub} Armor" if sub in ("Light", "Medium", "Heavy") else "Core Armor"
    if kind in ("WeaponGun", "WeaponPersonal"):
        m = RE_LINE.search(desc.replace("\\n", "\n").replace("\xa0", " "))
        line = m.group(1).strip() if m else ""
        fine = WEAPONS.get(line, line)
        return fine if fine in TAXO else ("Ship Weapon" if kind == "WeaponGun" else "FPS Weapon")
    return kind if kind in TAXO else ""


class Blueprints:
    """Blueprint records with the item they make and their recipe."""

    def __init__(self, rd: Reader, en: dict[str, str]):
        self.rd, self.en = rd, en

    def text(self, key) -> str:
        return self.en.get(str(key or "").lstrip("@").lower(), "")

    def attach(self, ref) -> dict:
        """Attachment data (type, subtype, names) of an item."""
        o = self.rd.obj(ref, 3) or {}
        for name, comp in self.rd.items(o.get("Components"), 4, True):
            if name == "SAttachableComponentParams":
                return comp.get("AttachDef") or {}
        return {}

    def leaves(self, ptr) -> list[tuple[str, dict]]:
        """Single costs below the nested selections of a recipe."""
        if not (isinstance(ptr, tuple) and ptr[0] == "ptr" and ptr[1] != NONE):
            return []
        stack = [(self.rd.db.bstr(self.rd.db.structs[ptr[1]][0]), self.rd.ptr(ptr, 5))]
        out = []
        while stack:
            name, o = stack.pop(0)
            if name == "CraftingCost_Select":
                stack[:0] = self.rd.items(o.get("options"), 5, True)
            else:
                out.append((name, o))
        return out

    def cost(self, name: str, o: dict) -> dict:
        """One cost in the planner's schema: material, quantity, minimum quality."""
        if name == "CraftingCost_Item":
            loc = self.attach(o["entityClass"]).get("Localization") or {}
            # star-head writes the ore Saldynium without the suffix; its name is the planner's material key
            return {"n": re.sub(r"\s*\(Ore\)$", "", clean(self.text(loc.get("Name")))), "q": o["quantity"], "mq": o["minQuality"]}
        res = self.rd.obj(o["resource"], 3) or {}
        q = o["quantity"]
        q = self.rd.ptr(q) if isinstance(q, tuple) else q
        return {"n": clean(self.text(res.get("displayName"))), "q": round(q["standardCargoUnits"] * 1000), "mq": o["minQuality"]}

    def all(self) -> dict[str, dict]:
        """gid -> {name, type, desc, costs} of every blueprint that makes an item."""
        out = {}
        for r in self.rd.recs:
            if r["sname"] != "CraftingBlueprintRecord":
                continue
            p = self.rd.db.read(r["struct"], r["inst"], 4)["blueprint"]
            if self.rd.db.bstr(self.rd.db.structs[p[1]][0]) != "CraftingBlueprint":
                continue
            b = self.rd.ptr(p)
            ec = (self.rd.ptr(b["processSpecificData"], 3) or {}).get("entityClass")
            tiers = self.rd.items(b["tiers"], 5)
            if not self.rd.rec(ec) or not tiers:
                continue
            ad = self.attach(ec)
            loc = ad.get("Localization") or {}
            desc = self.text(loc.get("Description"))
            costs = (self.rd.ptr(self.rd.ptr(tiers[0]["recipe"], 5)["costs"], 5) or {}).get("mandatoryCost")
            out[ec[1]] = {"name": clean(self.text(loc.get("Name"))), "desc": desc,
                          "type": fine_type(str(ad.get("Type") or ""), str(ad.get("SubType") or ""), desc),
                          "costs": [self.cost(n, o) for n, o in self.leaves(costs)]}
        return out


def key(costs: list[dict]) -> list[tuple]:
    """Recipe in comparable form."""
    return sorted((c["n"], c["q"], c["mq"]) for c in costs)


def compare(game: dict[str, dict], sh: list[dict]) -> tuple[list, dict]:
    """Blueprints star-head lacks, and recipes that differ.

    Args:
        game: Result of Blueprints.all().
        sh: Blueprints of data.json (entries added from the game data earlier carry ``sp`` and are ignored).

    Returns:
        (extra entries, gid -> {"sh", "neu"}).
    """
    sh = [e for e in sh if not e.get("sp")]
    gids, names = {e["gid"] for e in sh}, {e["name"].lower() for e in sh}
    extra = [{"gid": g, "name": x["name"], "costs": x["costs"], **spec_fields(x["desc"])}
             for g, x in game.items()
             if g not in gids and x["name"] and x["name"].lower() not in names and x["costs"]
             and all(c["n"] for c in x["costs"])]
    fix = {e["gid"]: {"sh": e.get("shc") or e["costs"], "neu": game[e["gid"]]["costs"]} for e in sh
           if e["gid"] in game and key(e.get("shc") or e["costs"]) != key(game[e["gid"]]["costs"])}
    return sorted(extra, key=lambda e: e["name"].lower()), fix


def main(argv: list[str]) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--p4k", type=Path, help="Data.p4k von Star Citizen (LIVE)")
    ap.add_argument("--ordner", type=Path, help="Ordner mit Game2.dcb und global_en.ini")
    ap.add_argument("--patch", required=True, help="Spielversion der Daten, z. B. 4.10.3")
    a = ap.parse_args(argv)
    if a.ordner:
        dcb_bytes = (a.ordner / "Game2.dcb").read_bytes()
        en_t = (a.ordner / "global_en.ini").read_text(encoding="utf-8-sig", errors="replace")
    elif a.p4k:
        import p4k
        got = p4k.get(a.p4k, ["Data\\Game2.dcb", "Data\\Localization\\english\\global.ini"])
        dcb_bytes = got["Data\\Game2.dcb"]
        en_t = got["Data\\Localization\\english\\global.ini"].decode("utf-8-sig", "replace")
    else:
        ap.error("--p4k oder --ordner angeben")
    game = Blueprints(Reader(dcbmod.DCB(dcb_bytes)), ini(en_t)).all()
    extra, fix = compare(game, json.loads(OUT_JSON.read_text(encoding="utf-8"))["blueprints"])
    out = {"stand": date.today().isoformat(), "patch": a.patch,
           "quelle": "Spieldaten (Baupläne aus Game2.dcb, Namen aus der englischen global.ini)",
           "items": {g: [x["name"], x["type"]] for g, x in sorted(game.items())}, "extra": extra, "fix": fix}
    SPIEL.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
    print(f"Geschrieben: {SPIEL.name} – {len(game)} Baupläne, {len(extra)} davon fehlen bei star-head, "
          f"{len(fix)} abweichende Rezepte.")
    for g, x in game.items():
        if not x["type"]:
            print(f"  Ohne Kategorie: {x['name'] or g}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
