# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       16.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Baut qualitaet_spiel.json: Wie stark die Qualität des Materials die Werte
#   eines gecrafteten Schiffsteils ändert. Quelle sind die Baupläne der
#   Spieldaten (Game2.dcb). Jeder Materialplatz wirkt für sich auf einen oder
#   mehrere Werte; 500 ist überall der Normalwert, das prüft das Skript.
#
#   Ergebnis:
#     muster  Liste der Wirkungsmuster. Ein Muster ist eine Liste von Plätzen:
#             [Platzname, [[Eigenschaft, Art, Bereiche], …]]
#             Die Platznamen sind im Spiel auch auf Deutsch englisch.
#             Art "x": Faktor, "+": ganze Punkte zum Wert dazu.
#             Bereich: [von, bis, Wert bei von, Wert bei bis], dazwischen linear.
#     teile   Kennung des Gegenstands (gid) -> [Nummer des Musters, [Material je Platz],
#             Klassenname, {Eigenschaft: Normalwert}]
#             Normalwerte in der Einheit, in der das Spiel sie am Teil anzeigt
#             (Beispiel: Schild WEB, Integrität 150 und Schildstärke 2160). Den
#             Waffenschaden zeigt das Spiel als Änderung in Prozent, er hat keinen
#             Normalwert.
#   Teile, deren Werte nicht von der Qualität abhängen, fehlen in "teile".
#
#   Die Datei brauchen der Komponenten-Planer (Repo StarCitizen-Schiffskauf-Planer)
#   und das Inventar (Repo StarCitizen-Handels-Planer): nach dem Bauen dorthin kopieren.
#
#   Aufruf (bei jedem neuen Patch einmal, dann die JSON in allen drei Repos committen):
#     py werkzeuge/spieldaten/qualitaet_bauen.py --p4k "F:\...\StarCitizen\LIVE\Data.p4k" --patch 4.10.3
#     py werkzeuge/spieldaten/qualitaet_bauen.py --ordner "E:\ssc data\_claude_extrakt" --patch 4.10.3
#
#   Benötigt: Python 3.14+ (für die p4k).
# =============================================================================
"""Build qualitaet_spiel.json (effect of material quality on crafted ship parts) from the game data."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
import dcb as dcbmod  # noqa: E402
from bauplaene_bauen import Blueprints, clean  # noqa: E402
from bauplan_quellen_bauen import Reader, ini  # noqa: E402

OUT = ROOT / "qualitaet_spiel.json"
#: Quality at which a part has its normal values.
NORMAL = 500
MODIFIERS = "CraftingCostContext_ResultGameplayPropertyModifiers"
RANGE = "CraftingGameplayPropertyModifierValueRange_"
#: Shown by the game as a change in percent, so there is no normal value.
PERCENT = {"gpp_weapon_damage"}


class Quality:
    """Effect of every material slot of the ship part blueprints."""

    def __init__(self, rd: Reader, en: dict[str, str]):
        self.rd, self.en = rd, en
        self.bp = Blueprints(rd, en)

    def ranges(self, mod: dict) -> tuple[str, list]:
        """Kind ("x" factor, "+" whole points) and value ranges of one modifier."""
        kinds, out = set(), []
        for name, r in self.rd.items(mod["valueRanges"], 5, True):
            if not name.startswith(RANGE):
                raise ValueError(f"unbekannte Art von Bereich: {name}")
            kind = "+" if "Integer" in name else "x"
            key = "additiveModifierAt" if kind == "+" else "modifierAt"
            a, b = r[f"{key}Start"], r[f"{key}End"]
            kinds.add(kind)
            out.append([r["startQuality"], r["endQuality"], *(round(x, 4) if kind == "x" else round(x) for x in (a, b))])
        if len(kinds) != 1:
            raise ValueError(f"gemischte Arten: {kinds}")
        return kinds.pop(), sorted(out)

    def slot(self, sel: dict) -> tuple[list, str]:
        """One material slot: ``[name, effects]`` and its material."""
        info = sel["nameInfo"]
        info = self.rd.ptr(info, 3) if isinstance(info, tuple) else info
        key = str(info.get("displayName") or "").lstrip("@").lower()
        en = clean(self.en.get(key)) or str(info.get("debugName") or "").title()
        eff = []
        for name, ctx in self.rd.items(sel["context"], 6, True):
            if name != MODIFIERS:
                continue
            for _, m in self.rd.items(self.rd.ptr(ctx["gameplayPropertyModifiers"], 6)["gameplayPropertyModifiers"], 6, True):
                eff.append([self.rd.fname(m["gameplayPropertyRecord"]), *self.ranges(m)])
        mats = [self.bp.cost(n, o)["n"] for n, o in self.rd.items(sel["options"], 5, True)]
        if len(mats) != 1 or not mats[0]:
            raise ValueError(f"Platz {en}: Material nicht eindeutig: {mats}")
        return [en, eff], mats[0]

    def base(self, ref) -> tuple[str, dict[str, float]]:
        """Class name and normal values of a part, in the units the game shows (its CraftingDisplayTransformation scales)."""
        rd, r = self.rd, self.rd.rec(ref)
        comps = dict(rd.items(rd.db.read(r["struct"], r["inst"], 4)["Components"], 7, True))
        out = {}

        def put(prop: str, v: float | None, scale: float = 1) -> None:
            if v:
                out[prop] = float(f"{v * scale:.7g}")

        put("gpp_health_maxhealth", (comps.get("SHealthComponentParams") or {}).get("Health"))
        put("gpp_shield_maxhealth", (comps.get("SCItemShieldGeneratorParams") or {}).get("MaxShieldHealth"))
        for st in rd.items((comps.get("ItemResourceComponentParams") or {}).get("states"), 6):
            for _, d in rd.items(st["deltas"], 7, True):
                gen = d.get("generation") or {}
                amount = rd.ptr(gen.get("resourceAmountPerSecond"), 3) or {}
                if gen.get("resource") == "Power":
                    put("gpp_itemresource_powergeneration", amount.get("units"))
                elif gen.get("resource") == "Coolant":
                    put("gpp_itemresource_coolantgeneration", amount.get("standardResourceUnits"))
        qd = comps.get("SCItemQuantumDriveParams")
        if qd:
            put("gpp_quantum_speed", qd["params"]["driveSpeed"], 1e-6)
            put("gpp_quantum_fuelrequirement", qd["quantumFuelRequirement"], 1000)
        aim = (comps.get("SCItemRadarComponentParams") or {}).get("aimAssist")
        if aim:
            put("gpp_radar_minaimassistdistance", aim["distanceMinAssignment"])
            put("gpp_radar_maxaimassistdistance", aim["distanceMaxAssignment"])
        for n, f in rd.items((comps.get("SCItemWeaponComponentParams") or {}).get("fireActions"), 6, True):
            if n == "SWeaponActionFireTractorBeamParams":
                put("gpp_weapon_tractor_force", f["maxForce"])
                put("gpp_weapon_tractor_maxdist", f["maxDistance"])
                put("gpp_weapon_tractor_fullstrengthdist", f["fullStrengthDistance"])
                put("gpp_weapon_tractor_maxvolume", f["maxVolume"], 1e-4)
        for n, m in rd.items((comps.get("EntityComponentAttachableModifierParams") or {}).get("modifiers"), 7, True):
            if n == "ItemWeaponModifiersParams":
                s = m["weaponModifier"]["weaponStats"]["salvageModifier"]
                put("gpp_weapon_hullscraping_speed", s["salvageSpeedMultiplier"])
                put("gpp_weapon_hullscraping_radius", s["radiusMultiplier"])
                put("gpp_weapon_hullscraping_efficiency", s["extractionEfficiency"])
        return r["name"].split(".")[-1], out

    def all(self) -> dict[str, tuple[list, list, str, dict]]:
        """gid -> (slots, materials, class name, normal values) of every ship part whose values depend on the quality."""
        out = {}
        for r in self.rd.recs:
            if r["sname"] != "CraftingBlueprintRecord" or "/vehiclegear/" not in r["file"]:
                continue
            b = self.rd.ptr(self.rd.db.read(r["struct"], r["inst"], 4)["blueprint"])
            ec = (self.rd.ptr(b["processSpecificData"], 3) or {}).get("entityClass")
            tiers = self.rd.items(b["tiers"], 5)
            if not self.rd.rec(ec) or not tiers:
                continue
            costs = self.rd.ptr(self.rd.ptr(tiers[0]["recipe"], 5)["costs"], 5)["mandatoryCost"]
            slots = [self.slot(o) for n, o in self.rd.items(self.rd.ptr(costs, 6)["options"], 6, True)
                     if n == "CraftingCost_Select"]
            if any(s[1] for s, _ in slots):
                cls, norm = self.base(ec)
                used = dict.fromkeys(p for s, _ in slots for p, *_ in s[1])
                out[ec[1]] = ([s for s, _ in slots], [m for _, m in slots], cls, {p: norm[p] for p in used if p in norm})
        return out


def value(ranges: list, q: int) -> float | None:
    """Modifier at quality ``q`` (linear within a range); None if no range covers it."""
    for a, b, x, y in ranges:
        if a <= q <= b:
            return x + (y - x) * (q - a) / (b - a) if b > a else x
    return None


def check(slots: list) -> list[str]:
    """Faults of one pattern: not neutral at the normal quality, gaps, points that are not constant in a range."""
    bad = []
    for en, eff in slots:
        for prop, kind, rs in eff:
            if value(rs, NORMAL) != (1 if kind == "x" else 0):
                bad.append(f"{en}/{prop}: bei {NORMAL} nicht neutral")
            if any(value(rs, q) is None for q in range(1001)):
                bad.append(f"{en}/{prop}: Lücke zwischen den Bereichen")
            if kind == "+" and any(x != y for *_, x, y in rs):
                bad.append(f"{en}/{prop}: Punkte ändern sich innerhalb eines Bereichs")
    return bad


def load(a: argparse.Namespace) -> tuple[bytes, str]:
    """Game2.dcb and the English global.ini, from a folder or the game's Data.p4k."""
    if a.ordner:
        return ((a.ordner / "Game2.dcb").read_bytes(),
                (a.ordner / "global_en.ini").read_text(encoding="utf-8-sig", errors="replace"))
    import p4k
    names = ["Data\\Game2.dcb", "Data\\Localization\\english\\global.ini"]
    got = p4k.get(a.p4k, names)
    return got[names[0]], got[names[1]].decode("utf-8-sig", "replace")


def main(argv: list[str]) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--p4k", type=Path, help="Data.p4k von Star Citizen (LIVE)")
    src.add_argument("--ordner", type=Path, help="Ordner mit Game2.dcb und global_en.ini")
    ap.add_argument("--patch", required=True, help="Spielversion der Daten, z. B. 4.10.3")
    a = ap.parse_args(argv)
    dcb_bytes, en = load(a)
    parts = Quality(Reader(dcbmod.DCB(dcb_bytes)), ini(en)).all()
    patterns: dict[str, int] = {}
    teile = {}
    for gid, (slots, mats, cls, norm) in sorted(parts.items()):
        bad = check(slots) + [f"{p}: kein Normalwert" for s in slots for p, *_ in s[1] if p not in norm and p not in PERCENT]
        if bad:
            print(f"Abbruch, {cls}: " + "; ".join(bad))
            return 1
        teile[gid] = [patterns.setdefault(json.dumps(slots, ensure_ascii=False), len(patterns)), mats, cls, norm]
    if not teile:
        print("Abbruch: keine Baupläne mit Qualitätswirkung gefunden.")
        return 1
    out = {"stand": date.today().isoformat(), "patch": a.patch,
           "quelle": "Spieldaten (Baupläne aus Game2.dcb, Namen aus der englischen global.ini)",
           "normal": NORMAL, "muster": [json.loads(p) for p in patterns], "teile": teile}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"Geschrieben: {OUT.name} – {len(teile)} Teile, {len(patterns)} Muster, bei allen ist {NORMAL} normal.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
