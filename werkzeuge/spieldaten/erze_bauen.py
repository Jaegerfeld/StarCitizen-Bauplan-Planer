# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       07.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Baut erze_spiel.json: wo ein Erz abgebaut wird, aus den Spieldaten von
#   Star Citizen. Konzept „Erzvorkommen aus den Spieldaten“ (07.12.2026),
#   Entscheidungen E1–E6.
#
#   Kette in Game2.dcb: HarvestableProviderPreset (Lagerstätte) -> Gruppen
#   Schiff / ROC / Hand -> HarvestablePreset (Gesteinsart, relatives Gewicht)
#   -> Gesteins-Entität -> MineableComposition -> MineableElement ->
#   ResourceType (Name aus global.ini).
#
#   Wo eine Lagerstätte liegt, steht nicht in Game2.dcb, sondern in den
#   Objektcontainern (.socpak) in Data.p4k: Der Container eines Körpers
#   (stanton1a.socpak = Arial), eines Lagrange-Punkts (stanton1_l1.socpak mit
#   seinen Gaswolken) oder eines Felds (aaronhalo.socpak) nennt die GUID seiner
#   Lagerstätte. Die Container sind nicht verschlüsselt; ein Container, der
#   nicht als ZIP beginnt, wird übersprungen und nicht weiter untersucht.
#
#   Gewicht = Anteil der Gesteinsarten (nach ihrem relativen Gewicht) in der
#   Abbau-Gruppe eines Orts, deren Zusammensetzung das Erz enthält, in Prozent.
#   Das ist eine Häufigkeit unter den Gesteinen, keine Fundmenge.
#
#   Ortsgebundene Erze (Carinite, Jaclium, Saldynium, Sadaryx) stehen in keinem
#   Objektcontainer; sie kommen nach E5 von Hand aus den eigenen Guides
#   (HANDLISTE).
#
#   Aufruf (bei jedem neuen Patch einmal, dann erze_spiel.json committen):
#     py werkzeuge/spieldaten/erze_bauen.py --patch 4.10.3 --p4k "F:\...\StarCitizen\LIVE\Data.p4k"
#
#   p4k.py und dcb.py sind Kopien aus dem Handels-Planer (werkzeuge/spieldaten).
#   Benötigt: Python 3.14+ (für die p4k).
# =============================================================================
"""Build erze_spiel.json (where each ore is mined) from Star Citizen's game data."""
from __future__ import annotations

import argparse
import io
import json
import re
import struct
import sys
import zipfile
import zlib
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "erze_spiel.json"
sys.path.insert(0, str(HERE))
import dcb as dcbmod  # noqa: E402
import p4k  # noqa: E402

#: Mining groups of a deposit -> short key in the output (S ship, R ROC/ground vehicle, H hand).
GROUPS = {"SpaceShip_Mineables": "S", "GroundVehicle_Mineables": "R", "FPS_Mineables": "H"}
#: Systems whose object containers are read.
SYSTEMS = ("stanton", "pyro", "nyx")
CONTAINERS = "Data\\ObjectContainers\\PU\\system\\"
#: Field containers without a star map body of their own -> global.ini key of their name.
FIELDS = {"aaronhalo.socpak": "AaronHalo", "akirocluster.socpak": "Pyro_asteroidbeltA",
          "glaciem_gascloud_gen.socpak": "Nyx_AsteroidBelt1", "keeger_gascloud_gen.socpak": "Nyx_AsteroidBelt2"}
RE_BODY = re.compile(r"^(stanton|pyro|nyx)\\((?:stanton|pyro|nyx)\d+[a-z]?)\.socpak$")
RE_LAGRANGE = re.compile(r"^(stanton|pyro)\\lagrangepoints\\((?:stanton|pyro)\d_l\d)\.socpak$")
RE_CHILD = re.compile(rb"ObjectContainers/[A-Za-z0-9_/\-]+\.socpak", re.I)

#: Ores placed per location, not by a deposit (E5): from the own guides (Hathor OLP, QV Breaker Stations).
HANDLISTE = {
    "Carinite": {"H": [["Hathor-Höhlen über Aberdeen und Daymar (vom Laser freigelegt)", "Stanton", None]],
                 "R": [["Hathor-Höhlen über Aberdeen und Daymar (vom Laser freigelegt)", "Stanton", None]]},
    "Jaclium": {"H": [["Hathor-Höhlen über Aberdeen und Daymar", "Stanton", None]]},
    "Saldynium": {"H": [["Hathor-Höhlen über Aberdeen und Daymar", "Stanton", None]]},
    "Sadaryx": {"H": [["QV Breaker Stations", "Nyx", None]]},
}

KEY = {0x1: "bool", 0x2: "i8", 0x3: "i16", 0x4: "i32", 0x5: "i64", 0x6: "u8", 0x7: "u16", 0x8: "u32",
       0x9: "u64", 0xB: "f", 0xC: "d", 0xE: "g", 0xA: "s", 0xD: "l", 0xF: "en", 0x110: "st", 0x210: "w",
       0x310: "r"}


def ini(text: str) -> dict[str, str]:
    """Key (lower case, without @ and without a ``,P`` suffix) -> value of a global.ini."""
    out = {}
    for line in text.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip().lower().split(",")[0]] = v.strip()
    return out


def ore_name(label: str) -> str:
    """Plain ore name as the blueprints use it: 'Iron (Ore)' -> 'Iron', 'Raw Ice' -> 'Ice'."""
    s = re.sub(r"\s*\((Ore|Raw|R)\)", "", label.strip())
    return re.sub(r"^Raw\s+", "", s).strip()


class Reader:
    """Game2.dcb with arrays, pointers and references resolved."""

    def __init__(self, data: bytes):
        self.db = dcbmod.DCB(data)
        self.recs = list(self.db.records())
        self.by_guid = {r["guid"]: r for r in self.recs}
        self.by_name = {r["name"]: r for r in self.recs}

    def _elem(self, t, psi, i, depth):
        if t == 0x10:
            return self.expand(self.db.read(psi, i), depth)
        off, sz = self.db.arr[KEY[t]]
        return self._deref(self.db._scalar(t, off + i * sz), depth)

    def _deref(self, v, depth):
        if isinstance(v, tuple) and v and v[0] == "ptr":
            si, ii = v[1], v[2]
            if si == 0xFFFFFFFF or depth <= 0:
                return None
            return {"_type": self.db.bstr(self.db.structs[si][0]), **self.expand(self.db.read(si, ii), depth - 1)}
        if isinstance(v, tuple) and v and v[0] == "ref":
            r = self.by_guid.get(v[1])
            return ("ref", r["name"] if r else None)
        return v

    def expand(self, o: dict, depth: int = 4) -> dict:
        out = {}
        for k, v in o.items():
            if isinstance(v, tuple) and v and v[0] == "arr":
                _, t, cnt, first, psi = v
                out[k] = [self._elem(t, psi, first + j, depth - 1) for j in range(cnt)] if depth > 0 else []
            elif isinstance(v, dict):
                out[k] = self.expand(v, depth)
            else:
                out[k] = self._deref(v, depth)
        return out

    def full(self, name: str, depth: int = 4) -> dict | None:
        r = self.by_name.get(name)
        return self.expand(self.db.read(r["struct"], r["inst"]), depth) if r else None


def ores_of_preset(rd: Reader, preset: str, names: dict[str, str], cache: dict) -> list[str]:
    """Ore names in the rock composition a harvestable preset spawns."""
    if preset in cache:
        return cache[preset]
    found: list[str] = []
    p = rd.full(preset, 2) or {}
    ec = p.get("entityClass")
    if isinstance(ec, tuple) and ec[1]:
        m = re.search(r"MineableComposition\.[A-Za-z0-9_]+", json.dumps(rd.full(ec[1], 4), default=str))
        if m:
            for e in (rd.full(m.group(), 3) or {}).get("compositionArray", []):
                el = rd.full(e["mineableElement"][1], 2) or {}
                rt = rd.full((el.get("resourceType") or ("", ""))[1] or "", 1) or {}
                label = names.get(str(rt.get("displayName", "")).lstrip("@").lower())
                if label:
                    n = ore_name(label)
                    if n not in found:
                        found.append(n)
    cache[preset] = found
    return found


def deposits(rd: Reader, names: dict[str, str]) -> dict[str, dict[str, dict[str, float]]]:
    """Deposit GUID -> group key -> ore -> weight in percent."""
    out = {}
    cache: dict = {}
    for r in rd.recs:
        if r["sname"] != "HarvestableProviderPreset":
            continue
        o = rd.expand(rd.db.read(r["struct"], r["inst"]), 3)
        res: dict[str, dict[str, float]] = {}
        for g in o.get("harvestableGroups", []):
            key = GROUPS.get(g.get("groupName"))
            if not key:
                continue
            items = g.get("harvestables", [])
            total = sum(h["relativeProbability"] for h in items) or 1.0
            share: dict[str, float] = {}
            for h in items:
                if not h["harvestable"][1]:
                    continue
                for ore in ores_of_preset(rd, h["harvestable"][1], names, cache):
                    share[ore] = share.get(ore, 0.0) + h["relativeProbability"] / total * 100
            if share:
                res[key] = share
        if res:
            out[r["guid"]] = res
    return out


def members(blob: bytes):
    """Contents of the files inside a .socpak (ZIP whose names use backslashes)."""
    z = zipfile.ZipFile(io.BytesIO(blob))
    for i in z.infolist():
        o = i.header_offset
        n, e = struct.unpack_from("<HH", blob, o + 30 - 4)
        raw = blob[o + 30 + n + e:o + 30 + n + e + i.compress_size]
        if i.compress_type == 0:
            yield raw
        elif i.compress_type == 8:
            yield zlib.decompress(raw, -15)


def guid_bytes(guids):
    """Both spellings a GUID can have inside a container."""
    return {g: (g.encode(), g.upper().encode()) for g in guids}


def place_providers(f, ents: dict, path: str, gb: dict, depth: int) -> set[str]:
    """Deposit GUIDs a container names, following child containers ``depth`` levels deep."""
    found: set[str] = set()
    ent = ents.get(path.lower())
    if not ent:
        return found
    blob = p4k.read(f, ent)
    if blob[:2] != b"PK":
        return found
    children = set()
    for d in members(blob):
        for g, (lo, up) in gb.items():
            if lo in d or up in d:
                found.add(g)
        if depth > 0:
            children.update(m.decode() for m in RE_CHILD.findall(d))
    for c in children:
        cp = "data\\" + c.replace("/", "\\").lower()
        if cp != path.lower():
            found |= place_providers(f, ents, cp, gb, depth - 1)
    return found


def build(p4k_path: Path, patch: str) -> dict:
    with open(p4k_path, "rb") as f:
        ents = {e[0].lower(): e for e in p4k.entries(f)}
        got = p4k.get(p4k_path, ["Data\\Game2.dcb", "Data\\Localization\\english\\global.ini"])
        names = ini(got["Data\\Localization\\english\\global.ini"].decode("utf-8-sig", "replace"))
        rd = Reader(got["Data\\Game2.dcb"])
        deps = deposits(rd, names)
        gb = guid_bytes(deps)
        star = {r["name"].split(".", 1)[1].lower(): r for r in rd.recs if r["sname"] == "StarMapObject"}

        def label(rec: str) -> str:
            o = star.get(rec.lower())
            key = (rd.db.read(o["struct"], o["inst"], 1).get("name") or "") if o else ""
            return names.get(key.lstrip("@").lower()) or rec

        places = []  # (container path, system, name, child depth)
        base = CONTAINERS.lower()
        for p in ents:
            if not (p.startswith(base) and p.endswith(".socpak")):
                continue
            rel = p[len(base):]
            if m := RE_BODY.match(rel):
                places.append((p, m.group(1), label(m.group(2)), 0))
            elif m := RE_LAGRANGE.match(rel):
                places.append((p, m.group(1), label(m.group(2).replace("_l", "_L")), 2))
            elif rel.split("\\")[0] in SYSTEMS and rel.rsplit("\\", 1)[-1] in FIELDS:
                places.append((p, rel.split("\\")[0], names.get(FIELDS[rel.rsplit("\\", 1)[-1]].lower(), rel), 1))
        ores: dict[str, dict[str, dict[str, list]]] = {}
        unplaced = set(deps)
        for path, system, name, depth in sorted(places):
            for g in place_providers(f, ents, path, gb, depth):
                unplaced.discard(g)
                dep_name = rd.by_guid[g]["name"].split(".", 1)[1]
                where = f"{name} (Ring)" if dep_name.lower().endswith("_belt") else name
                for grp, share in deps[g].items():
                    for ore, w in share.items():
                        slot = ores.setdefault(ore, {}).setdefault(grp, {})
                        k = (where, system.capitalize())
                        slot[k] = max(slot.get(k, 0.0), w)
    out = {}
    for ore in sorted(ores):
        out[ore] = {grp: sorted(([w, s, round(v, 1)] for (w, s), v in lst.items()), key=lambda x: (-x[2], x[1], x[0]))
                    for grp, lst in sorted(ores[ore].items())}
    for ore, entry in HANDLISTE.items():
        out.setdefault(ore, {}).update({g: v for g, v in entry.items() if g not in out.get(ore, {})})
    print(f"  {len(deps)} Lagerstätten mit Bergbau, {len(places)} Orte, {len(out)} Erze "
          f"({len(HANDLISTE)} von Hand).")
    if unplaced:
        print("  Ohne Ort (nicht in der Ausgabe): "
              + ", ".join(sorted(rd.by_guid[g]["name"].split(".", 1)[1] for g in unplaced)))
    return {"patch": patch, "stand": date.today().isoformat(),
            "quelle": "Spieldaten von Star Citizen (Lagerstätten und Gesteine in Game2.dcb, Orte aus den "
                      "Objektcontainern, Namen aus global.ini); Carinite, Jaclium, Saldynium, Sadaryx "
                      "aus den eigenen Guides",
            "gewicht": "Anteil der Gesteinsarten am Ort, die das Erz enthalten, in Prozent – keine Fundmenge",
            "erze": out}


def main(argv: list[str]) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--patch", required=True, help="Spielstand, z. B. 4.10.3")
    ap.add_argument("--p4k", type=Path, required=True, help="Data.p4k von Star Citizen (LIVE)")
    ap.add_argument("--aus", type=Path, default=OUT, help="Zieldatei (Standard: erze_spiel.json)")
    a = ap.parse_args(argv)
    data = build(a.p4k, a.patch)
    a.aus.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Geschrieben: {a.aus}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
