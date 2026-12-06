# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       06.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Baut bauplan_quellen.json: woher ein Bauplan kommt, aus den Spieldaten von
#   Star Citizen (Game2.dcb). Kette: Auftrag eines Auftragsgenerators
#   (libs/foundry/records/contracts/contractgenerator) -> Ergebnis
#   „BlueprintRewards“ (chance, blueprintPool) -> Pool (Baupläne mit weight)
#   -> Bauplan -> entityClass = Kennung des Gegenstands (gid im Planer).
#   Entscheidungen B1–B5 des Konzepts „Bauplan-Herkunft“ (06.12.2026).
#
#   Ergebnis:
#     src   gid -> [[Organisation, System, Mindest-XP|None, Rang DE, Rang EN,
#                    Leiter der Mindeststufe, Pool-Größe, Chance, [Titel …]], …]
#           je Organisation · System · Mindeststufe · Pool eine Gruppe
#     main  Organisation -> Leiter, die das mobiGlas für sie zeigt (aus der
#           Ruf-Tabelle des Handels-Planers)
#
#   Deutsche Rangnamen und die Leiter je Organisation kommen aus der
#   Ruf-Tabelle des Handels-Planers (Standard: ../StarCitizen-Handels-Planer/
#   ruf_tabelle.json), damit sie mit dem Ruf-Reiter übereinstimmen.
#
#   Aufruf (bei jedem neuen Patch einmal, dann die JSON committen):
#     py werkzeuge/spieldaten/bauplan_quellen_bauen.py --p4k "F:\...\StarCitizen\LIVE\Data.p4k"
#     py werkzeuge/spieldaten/bauplan_quellen_bauen.py --ordner "E:\ssc data\_claude_extrakt"
#
#   p4k.py und dcb.py sind Kopien aus dem Handels-Planer (werkzeuge/spieldaten).
#   Benötigt: Python 3.14+ (für die p4k).
# =============================================================================
"""Build bauplan_quellen.json (where a blueprint comes from) from Star Citizen's game data."""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import dcb as dcbmod  # noqa: E402

OUT = ROOT / "bauplan_quellen.json"
RUF = ROOT.parent / "StarCitizen-Handels-Planer" / "ruf_tabelle.json"
GEN_DIR = "/contracts/contractgenerator/"
RE_SYS = re.compile(r"(?:^|_)(Stanton|Pyro|Nyx)(?:_|$)", re.I)
RE_TAGS = re.compile(r"<[^>]+>|\[BP\]\*?|\*")


def ini(text: str) -> dict[str, str]:
    """Key (lower case, without @) -> value of a global.ini."""
    out = {}
    for line in text.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.lower().split(",")[0].lstrip("\ufeff")] = v
    return out


def norm_title(title: str) -> str:
    """Title without markup; mission placeholders ~mission(X) become [X]."""
    t = re.sub(r"\s+", " ", RE_TAGS.sub(" ", title)).strip()
    return re.sub(r"~mission\(([^)|]*)(?:\|[^)]*)?\)", r"[\1]", t)


class Reader:
    """Record access on top of dcb.DCB: references, arrays and polymorphic pointers."""

    def __init__(self, db):
        self.db = db
        self.recs = list(db.records())
        self.by_guid = {r["guid"]: r for r in self.recs}
        self._cache: dict[str, dict | None] = {}

    def rec(self, ref):
        return self.by_guid.get(ref[1]) if isinstance(ref, tuple) and ref and ref[0] == "ref" else None

    def obj(self, ref, depth: int = 2):
        r = self.rec(ref)
        if not r:
            return None
        if r["guid"] not in self._cache:
            self._cache[r["guid"]] = self.db.read(r["struct"], r["inst"], depth)
        return self._cache[r["guid"]]

    def fname(self, ref):
        r = self.rec(ref)
        return r["file"].rsplit("/", 1)[-1][:-4] if r else None

    def ptr(self, v, depth: int = 4):
        """Values behind a pointer value ("ptr", struct, index)."""
        if isinstance(v, tuple) and v and v[0] == "ptr" and v[1] != 0xFFFFFFFF:
            return self.db.read(v[1], v[2], depth)
        return None

    def items(self, v, depth: int = 2, named: bool = False) -> list:
        if not (isinstance(v, tuple) and v and v[0] == "arr"):
            return []
        db = self.db
        _, t, cnt, first, psi = v
        out = []
        for i in range(cnt):
            if t == 0x10:
                out.append(db.read(psi, first + i, depth))
            elif t in (0x110, 0x210):
                p, s = db.arr["st" if t == 0x110 else "w"]
                si, ii = struct.unpack_from("<II", db.d, p + (first + i) * s)
                if si != 0xFFFFFFFF:
                    o = db.read(si, ii, depth)
                    out.append((db.bstr(db.structs[si][0]), o) if named else o)
            elif t == 0x310:
                p, s = db.arr["r"]
                out.append(("ref", dcbmod.guid(db.d[p + (first + i) * s + 4:p + (first + i) * s + 20])))
        return out


def org_names(rd: Reader, en: dict[str, str]) -> dict[str, str]:
    """Faction file name -> English display name."""
    out = {}
    for r in rd.recs:
        if "/factionreputation/" in r["file"]:
            o = rd.db.read(r["struct"], r["inst"])
            k = str(o.get("displayName") or "").lstrip("@").lower()
            if en.get(k):
                out[r["file"].rsplit("/", 1)[-1][:-4]] = en[k].strip()
    return out


def rank_scopes(rd: Reader) -> dict[str, set]:
    """Rank record (guid) -> ladders (scope file names) that list it (same reading as ruf_bauen.scope_ladders)."""
    out: dict[str, set] = {}
    for r in rd.recs:
        if "/reputation/scopes/" not in r["file"]:
            continue
        o = rd.db.read(r["struct"], r["inst"], 3)
        sc = r["file"].rsplit("/", 1)[-1][:-4]
        for ref in rd.items((o.get("standingMap") or {}).get("standings")):
            if isinstance(ref, tuple) and ref[0] == "ref":
                out.setdefault(ref[1], set()).add(sc)
    return out


class Contracts:
    """Contracts of the contract generators with their blueprint rewards."""

    INHERIT = ("name", "title", "orgs", "min", "minname", "minscope", "pools")

    def __init__(self, rd: Reader, en: dict[str, str]):
        self.rd, self.en = rd, en
        self.scope_of = rank_scopes(rd)
        self.out: dict[str, dict] = {}

    def title(self, c: dict) -> str:
        for sp in self.rd.items((c.get("paramOverrides") or {}).get("stringParamOverrides")):
            if isinstance(sp, dict) and sp.get("param") == "Title":
                return self.en.get(str(sp.get("value") or "").lstrip("@").lower(), "")
        return ""

    def results(self, c: dict) -> tuple[list, list]:
        """Organisations paying reputation, and blueprint rewards as (chance, pool reference)."""
        cres = c.get("contractResults") or {}
        items = self.rd.items(cres.get("contractResults"), depth=4, named=True) if isinstance(cres, dict) else []
        orgs, pools = [], []
        for name, cr in items:
            if not isinstance(cr, dict):
                continue
            if name == "BlueprintRewards" and cr.get("blueprintPool"):
                pools.append((cr.get("chance"), cr.get("blueprintPool")))
            ra = cr.get("contractResultReputationAmounts")
            if isinstance(ra, dict) and ra.get("reward"):
                f = self.rd.fname(ra.get("factionReputation"))
                if f and f not in orgs:
                    orgs.append(f)
        return orgs, pools

    def standing(self, ref, gscope):
        o = self.rd.obj(ref)
        if not o:
            return None, None, None
        k = str(o.get("displayName") or "").lstrip("@").lower()
        r = self.rd.rec(ref)
        sc = self.scope_of.get(r["guid"], set()) if r else set()
        scope = gscope if (not sc or gscope in sc) else sorted(sc)[0]
        return o.get("minReputation"), self.en.get(k, "").strip(), scope

    def walk(self, c, par=None, gscope=None, gorg=None):
        if not isinstance(c, dict):
            return
        orgs, pools = self.results(c)
        mn, mname, mscope = self.standing(c.get("minStanding"), gscope)
        e = {"name": c.get("debugName") or "", "title": self.title(c), "orgs": orgs or ([gorg] if gorg else []),
             "min": mn, "minname": mname, "minscope": mscope, "pools": pools}
        if par:
            for k in self.INHERIT:
                if not e[k] and e[k] != 0:
                    e[k] = par[k]
        if c.get("id"):
            self.out[c["id"]] = e
        for sub in self.rd.items(c.get("subContracts")):
            self.walk(sub, e, gscope, gorg)

    def all(self) -> dict:
        for r in self.rd.recs:
            if GEN_DIR not in r["file"]:
                continue
            o = self.rd.db.read(r["struct"], r["inst"])
            for g in self.rd.items(o.get("generators")):
                if not isinstance(g, dict):
                    continue
                gscope = self.rd.fname(g.get("reputationScope"))
                gorg = self.rd.fname(g.get("factionReputation"))
                for key in ("contracts", "introContracts", "legacyContracts"):
                    for c in self.rd.items(g.get(key)):
                        self.walk(c, None, gscope, gorg)
        return self.out


def pool_items(rd: Reader, ref) -> list[str]:
    """Item ids (entityClass of the blueprint) of a blueprint pool."""
    o = rd.obj(ref, 3) or {}
    out = []
    for it in rd.items(o.get("blueprintRewards"), depth=3):
        br = rd.rec(it.get("blueprintRecord")) if isinstance(it, dict) else None
        if not br:
            continue
        b = rd.db.read(br["struct"], br["inst"], 4)
        psd = (rd.ptr(b.get("blueprint")) or {}).get("processSpecificData")
        ec = (rd.ptr(psd, 3) or {}).get("entityClass")
        if isinstance(ec, tuple) and ec[0] == "ref":
            out.append(ec[1])
    return out


def rank_de(ruf: dict, org: str, mscope: str | None, xp) -> str:
    """German rank name of the Ruf table for a threshold on the given ladder ('' when unknown)."""
    if xp is None:
        return ""
    if mscope and ruf.get("scopes", {}).get(org) == mscope:
        lad = ruf.get("ladders", {}).get(org, [])
    else:
        lad = (ruf.get("sladders", {}).get(mscope or "", {}) or {}).get("r", [])
    return next((r[1] for r in lad if r[0] == xp), "")


def build(rd: Reader, en: dict[str, str], ruf: dict) -> tuple[dict, dict]:
    names = org_names(rd, en)
    cons = Contracts(rd, en).all()
    pools: dict[str, list] = {}
    groups: dict[tuple, dict] = {}
    stats = {"auftraege": 0}
    for e in cons.values():
        if not e["pools"]:
            continue
        stats["auftraege"] += 1
        m = RE_SYS.search(e["name"])
        sysn = m.group(1).capitalize() if m else ""
        for org_f in e["orgs"] or [""]:
            org = names.get(org_f, "")
            for chance, pref in e["pools"]:
                pn = rd.fname(pref) or ""
                if pn not in pools:
                    pools[pn] = pool_items(rd, pref)
                items = pools[pn]
                for gid in items:
                    key = (gid, org, sysn, e["min"], e["minscope"], pn)
                    g = groups.setdefault(key, {"chance": chance, "n": len(items), "titles": [],
                                                "en": e["minname"] or ""})
                    t = norm_title(e["title"])
                    if t and t not in g["titles"]:
                        g["titles"].append(t)
    src: dict[str, list] = {}
    for (gid, org, sysn, mn, msc, _pn), g in groups.items():
        src.setdefault(gid, []).append([org, sysn, mn, rank_de(ruf, org, msc, mn), g["en"], msc or "",
                                        g["n"], round(g["chance"] or 0, 2), sorted(g["titles"])])
    for v in src.values():
        v.sort(key=lambda x: (x[0], x[2] if x[2] is not None else -1, x[1]))
    stats.update(pools=len(pools), gegenstaende=len(src))
    return src, stats


def main(argv: list[str]) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--p4k", type=Path, help="Data.p4k von Star Citizen (LIVE)")
    ap.add_argument("--ordner", type=Path, help="Ordner mit Game2.dcb und global_en.ini")
    ap.add_argument("--ruf", type=Path, default=RUF, help="ruf_tabelle.json des Handels-Planers")
    ap.add_argument("--aus", type=Path, default=OUT, help="Zieldatei (Standard: bauplan_quellen.json)")
    a = ap.parse_args(argv)
    build_info = ""
    if a.ordner:
        dcb_bytes = (a.ordner / "Game2.dcb").read_bytes()
        en_t = (a.ordner / "global_en.ini").read_text(encoding="utf-8-sig", errors="replace")
    elif a.p4k:
        import p4k
        got = p4k.get(a.p4k, ["Data\\Game2.dcb", "Data\\Localization\\english\\global.ini"])
        dcb_bytes = got["Data\\Game2.dcb"]
        en_t = got["Data\\Localization\\english\\global.ini"].decode("utf-8-sig", "replace")
        man = a.p4k.parent / "build_manifest.id"
        if man.exists():
            try:
                m = json.loads(man.read_text(encoding="utf-8"))["Data"]
                build_info = f'{m.get("Branch", "")} {m.get("Version", "")}'.strip()
            except (ValueError, KeyError):
                pass
    else:
        ap.error("--p4k oder --ordner angeben")
    ruf = json.loads(a.ruf.read_text(encoding="utf-8")) if a.ruf.exists() else {}
    if not ruf:
        print(f"Hinweis: {a.ruf} fehlt – Rangnamen nur englisch, keine Leiter je Organisation.")
    rd = Reader(dcbmod.DCB(dcb_bytes))
    src, st = build(rd, ini(en_t), ruf)
    out = {"stand": date.today().isoformat(),
           "quelle": "Spieldaten" + (f" {build_info}" if build_info else "") +
                     " (Auftragsgeneratoren, Bauplan-Pools, Game2.dcb; Titel aus global.ini)",
           "main": ruf.get("scopes", {}), "src": src}
    a.aus.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Geschrieben: {a.aus.name} – {st['gegenstaende']} Gegenstände aus {st['auftraege']} Aufträgen "
          f"und {st['pools']} Pools.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
