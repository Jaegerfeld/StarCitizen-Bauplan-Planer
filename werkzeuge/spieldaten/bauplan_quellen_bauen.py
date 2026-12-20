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
#     mis   Missionen für den Blueprint Tracker (seit 20.12.2026):
#           [[Organisation, System, Mindest-XP|None, Rang DE, Rang EN, Leiter,
#             [Titel …], [[Pool-Index, Chance], …], [Auftrags-Schlüssel …],
#             [Angebotsort-Index …], [Text-Schlüssel …]], …]
#           Eine Mission = Organisation · System · Mindest-Rang · Titel
#           (Entscheidung T2). Auftrags-Schlüssel = letzte 8 Zeichen der
#           Auftrags-ID ohne Bindestriche, wie im Ruf-Reiter (contractDefinitionId
#           im Game.log).
#     pools [[Pool-Name, [gid …]], …]  Baupläne je Pool (Index aus mis)
#     orte  [[Systeme, Ortsname], …]  Angebotsorte (seit 20.12.2026): die Bedingung
#           „localityAvailable“/„locationAvailable“ eines Auftrags (missiondata/
#           pu_missionlocality bzw. ein Ort der Sternenkarte) – dort bietet das Spiel den
#           Auftrag an. Ortsname = Planeten und Stationen des Gebiets, leer = ganzes System
#     texte Text-Schlüssel -> englische Missionsbeschreibung (global.ini, © CIG); dieselben
#           Schlüssel wie im Ruf-Reiter des Handels-Planers, damit eine deutsche Sprachdatei
#           des Spielers sie ersetzen kann. Eine Beschreibung, die nur aus dem Platzhalter
#           ~mission(Contractor|Tag) besteht, wird zu den Texten des Auftraggebers unter dem Tag
#
#   Lücken werden aus den Spieldaten selbst gefüllt, nie geraten:
#     Titel        vom Hauptauftrag, sonst vom Generator (stringParamOverrides);
#                  „~mission(Contractor|Tag)“ = alle Titel, die der Auftraggeber
#                  (missiondata/pu_organizations) unter diesem Tag führt
#     Organisation aus dem Ruf-Ergebnis, sonst Fraktion des Generators, sonst
#                  Fraktion des Auftraggebers, sonst der Anzeigename „Contractor“
#                  des Generators, wenn er eine bekannte Organisation ist
#     System       aus dem internen Auftragsnamen, sonst aus dem Namen oder dem
#                  Dateinamen des Generators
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
RE_SYS = re.compile(r"(?:^|[_/ ])(Stanton|Pyro|Nyx)(?:[_/. ]|$)", re.I)
RE_CTAG = re.compile(r"~mission\(Contractor\|([^)]+)\)", re.I)
RE_TAGS = re.compile(r"<[^>]+>|\[BP\]\*?|\*")
RE_ONLY_CTAG = re.compile(r"\s*~mission\(Contractor\|([^)]+)\)\s*", re.I)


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

    INHERIT = ("name", "title", "orgs", "min", "minname", "minscope", "pools", "corgs", "desc", "where")

    def __init__(self, rd: Reader, en: dict[str, str]):
        self.rd, self.en = rd, en
        self.scope_of = rank_scopes(rd)
        self.out: dict[str, dict] = {}

    def sparam(self, params, name: str) -> str:
        """English text of a string parameter (Title, Contractor) of a parameter block ('' when missing)."""
        for sp in self.rd.items((params or {}).get("stringParamOverrides")):
            if isinstance(sp, dict) and sp.get("param") == name:
                return self.en.get(str(sp.get("value") or "").lstrip("@").lower(), "")
        return ""

    def title(self, c: dict) -> str:
        return self.sparam(c.get("paramOverrides"), "Title")

    def skey(self, params, name: str) -> str:
        """Localisation key (lower case, without @) of a string parameter ('' when missing)."""
        for sp in self.rd.items((params or {}).get("stringParamOverrides")):
            if isinstance(sp, dict) and sp.get("param") == name:
                return str(sp.get("value") or "").lstrip("@").lower()
        return ""

    def where(self, c: dict) -> list:
        """Records where the game offers a contract (prerequisites localityAvailable / locationAvailable)."""
        out = []
        for it in self.rd.items(c.get("additionalPrerequisites"), 4, named=True):
            name, p = it if isinstance(it, tuple) else ("", it)
            if name in ("ContractPrerequisite_Locality", "ContractPrerequisite_Location") and isinstance(p, dict):
                r = self.rd.rec(p.get("localityAvailable") or p.get("locationAvailable"))
                if r and r["guid"] not in out:
                    out.append(r["guid"])
        return out

    def variants(self, tag: str, corgs: list) -> list[tuple[str, str]]:
        """(Key, English text) of every string a contractor keeps under a tag of its stringVariants."""
        out = []
        for ref in corgs:
            o = self.rd.obj(ref, 5) or {}
            for v in self.rd.items((o.get("stringVariants") or {}).get("variants"), 3):
                tr = self.rd.rec(v.get("tag")) if isinstance(v, dict) else None
                tn = str(self.rd.db.read(tr["struct"], tr["inst"], 1).get("tagName") or "") if tr else ""
                k = str(v.get("string") or "").lstrip("@").lower()
                if tn.lower() == tag.lower() and self.en.get(k) and (k, self.en[k]) not in out:
                    out.append((k, self.en[k]))
        return out

    def descs(self, key: str, corgs: list) -> list[str]:
        """Text keys of a description: a bare contractor placeholder becomes the contractor's texts."""
        m = RE_ONLY_CTAG.fullmatch(self.en.get(key, "")) if key else None
        if not m:
            return [key] if key and self.en.get(key) else []
        return [k for k, _t in self.variants(m.group(1), corgs)]

    def contractors(self, params) -> list:
        """Contractor records (missiondata/pu_organizations) named by a parameter block."""
        out = []
        for p in self.rd.items((params or {}).get("propertyOverrides"), 3):
            if not (isinstance(p, dict) and p.get("extendedTextToken") == "Contractor"):
                continue
            val = self.rd.ptr(p.get("value"), 4) if isinstance(p.get("value"), tuple) else p.get("value")
            for _n, mc in self.rd.items((val or {}).get("matchConditions"), 3, named=True):
                for ref in self.rd.items((mc or {}).get("organizations")):
                    if self.rd.rec(ref) and ref not in out:
                        out.append(ref)
        return out

    def titles(self, title: str, corgs: list) -> list[str]:
        """Possible titles: a contractor placeholder becomes every title the contractor keeps under that tag."""
        m = RE_CTAG.search(title or "")
        if not m:
            return [title] if title else []
        out = []
        for _k, t in self.variants(m.group(1), corgs):
            t = RE_CTAG.sub("", title.replace(m.group(0), t)).strip()
            if t not in out:
                out.append(t)
        return out or [title]

    def contractor_orgs(self, corgs: list) -> list:
        """Faction files of contractor records."""
        out = []
        for ref in corgs:
            f = self.rd.fname((self.rd.obj(ref, 2) or {}).get("factionReputation"))
            if f and f not in out:
                out.append(f)
        return out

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

    def walk(self, c, par=None, gscope=None, gorg=None, gen=None):
        if not isinstance(c, dict):
            return
        gen = gen or {}
        orgs, pools = self.results(c)
        mn, mname, mscope = self.standing(c.get("minStanding"), gscope)
        e = {"name": c.get("debugName") or "", "title": self.title(c), "orgs": orgs or ([gorg] if gorg else []),
             "min": mn, "minname": mname, "minscope": mscope, "pools": pools,
             "corgs": self.contractors(c.get("paramOverrides")),
             "desc": self.skey(c.get("paramOverrides"), "Description"), "where": self.where(c)}
        if par:
            for k in self.INHERIT:
                if not e[k] and e[k] != 0:
                    e[k] = par[k]
        if not e["title"]:
            e["title"] = gen.get("title", "")
        if not e["corgs"]:
            e["corgs"] = gen.get("corgs", [])
        if not e["desc"]:
            e["desc"] = gen.get("desc", "")
        if not e["orgs"]:
            e["orgs"] = self.contractor_orgs(e["corgs"])
        e["cname"] = gen.get("contractor", "")
        e["gname"] = gen.get("name", "")
        e["titles"] = self.titles(e["title"], e["corgs"])
        e["texts"] = self.descs(e["desc"], e["corgs"])
        if c.get("id"):
            self.out[c["id"]] = e
        for sub in self.rd.items(c.get("subContracts")):
            self.walk(sub, e, gscope, gorg, gen)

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
                cp = g.get("contractParams")
                gen = {"title": self.sparam(cp, "Title"), "contractor": self.sparam(cp, "Contractor").strip(),
                       "desc": self.skey(cp, "Description"),
                       "corgs": self.contractors(cp), "name": f'{g.get("debugName") or ""} {r["file"]}'}
                for key in ("contracts", "introContracts", "legacyContracts"):
                    for c in self.rd.items(g.get(key)):
                        self.walk(c, None, gscope, gorg, gen)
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


RE_PLACE_SYS = re.compile(r"(stanton|pyro|nyx)", re.I)
RE_REGION = re.compile(r"pyro_regions/region|/stanton\d\.xml$|/pyro\d\.xml$")


def place(rd: Reader, en: dict[str, str], guid: str) -> tuple[str, str]:
    """(Systems, place name) of a record where a contract is offered; an empty name means the whole system.

    A mission locality lists its locations: the place name is their planets and stations (moons, Lagrange
    points, clinics and asteroid bases left out). A location of the star map names itself.
    """
    r = rd.by_guid[guid]
    path = r["file"].lower()
    fname = path.rsplit("/", 1)[-1][:-4]
    o = rd.db.read(r["struct"], r["inst"], 2)
    def nm(x):
        return en.get(str(x.get("name") or "").lstrip("@").lower(), "").strip().replace("\xa0", " ")
    if "/pu_missionlocality/" in path:
        members = []
        for ref in rd.items(o.get("availableLocations")):
            mr = rd.rec(ref)
            if mr:
                members.append((mr["file"].lower(), nm(rd.db.read(mr["struct"], mr["inst"], 1))))
    else:
        members = [(path, nm(o))]
    systems = []
    for f, _n in members + [(fname, "")]:
        for s in RE_PLACE_SYS.findall(f.rsplit("/", 1)[-1] if "/system/" not in f else f.split("/system/")[1]):
            if s.capitalize() not in systems:
                systems.append(s.capitalize())
    whole = any(f.endswith("solarsystem.xml") or n.endswith(" System") or n in systems for f, n in members)
    if whole or not members:
        return ", ".join(systems), ""
    names = []
    for f, n in members:
        if not n or n.startswith("<") or "clinic" in f:
            continue
        planet = re.search(r"/system/[^/]+/([^/]+)/\1\.xml$", f)  # e.g. system/pyro/pyro1/pyro1.xml
        station = "/station/" in f or "landingzone" in f
        if (planet or station or "/pu_missionlocality/" not in path) and n not in names:
            names.append(n)
    if not names:  # no planet or station listed: the first named places
        names = [n for _f, n in members if n and not n.startswith("<")][:3]
    return ", ".join(systems), ", ".join(names)


def rank_de(ruf: dict, org: str, mscope: str | None, xp) -> str:
    """German rank name of the Ruf table for a threshold on the given ladder ('' when unknown)."""
    if xp is None:
        return ""
    if mscope and ruf.get("scopes", {}).get(org) == mscope:
        lad = ruf.get("ladders", {}).get(org, [])
    else:
        lad = (ruf.get("sladders", {}).get(mscope or "", {}) or {}).get("r", [])
    return next((r[1] for r in lad if r[0] == xp), "")


def ckey(cid: str) -> str:
    """Contract key as the reputation tab uses it: last 8 characters of the id without hyphens."""
    return str(cid or "").replace("-", "")[-8:]


def mission_rows(rd: Reader, en: dict[str, str], ruf: dict, missions: dict, pidx: dict) -> tuple[list, list, dict]:
    """Rows of ``mis``, the places they point to and the English texts they use."""
    mis, places, pl_idx, texts = [], [], {}, {}
    for (org, sysn, mn, msc, tits), ms in missions.items():
        pl = [[pidx[p], round(ch or 0, 2)] for p, ch in sorted(ms["pools"].items()) if p in pidx]
        if pl:
            where = []
            for g in ms["where"]:
                pv = place(rd, en, g)
                if pv not in pl_idx:
                    pl_idx[pv] = len(places)
                    places.append(list(pv))
                if pl_idx[pv] not in where:
                    where.append(pl_idx[pv])
            for k in ms["texts"]:
                texts[k] = en[k]
            mis.append([org, sysn, mn, rank_de(ruf, org, msc, mn), ms["en"], msc or "", list(tits), pl,
                        sorted(ms["ids"]), where, ms["texts"]])
    return mis, places, texts


def build(rd: Reader, en: dict[str, str], ruf: dict) -> tuple[dict, dict, list, list, list, dict]:
    names = org_names(rd, en)
    known = set(names.values())
    cons = Contracts(rd, en).all()
    pools: dict[str, list] = {}
    groups: dict[tuple, dict] = {}
    missions: dict[tuple, dict] = {}
    stats = {"auftraege": 0}
    for cid, e in cons.items():
        if not e["pools"]:
            continue
        stats["auftraege"] += 1
        m = RE_SYS.search(e["name"]) or RE_SYS.search(e["gname"])
        sysn = m.group(1).capitalize() if m else ""
        onames = [names.get(f, "") for f in e["orgs"]] if e["orgs"] else []
        if not any(onames) and e["cname"] in known:
            onames = [e["cname"]]
        tits = sorted({norm_title(t) for t in e["titles"]} - {""})
        for org in onames or [""]:
            mk = (org, sysn, e["min"], e["minscope"], tuple(tits))
            ms = missions.setdefault(mk, {"en": e["minname"] or "", "pools": {}, "ids": [], "where": [], "texts": []})
            if ckey(cid) not in ms["ids"]:
                ms["ids"].append(ckey(cid))
            for x, y in (("where", e["where"]), ("texts", e["texts"])):
                ms[x].extend(v for v in y if v not in ms[x])
            for chance, pref in e["pools"]:
                pn = rd.fname(pref) or ""
                if pn not in pools:
                    pools[pn] = pool_items(rd, pref)
                items = pools[pn]
                ms["pools"].setdefault(pn, chance)
                for gid in items:
                    key = (gid, org, sysn, e["min"], e["minscope"], pn)
                    g = groups.setdefault(key, {"chance": chance, "n": len(items), "titles": [],
                                                "en": e["minname"] or ""})
                    for t in tits:
                        if t not in g["titles"]:
                            g["titles"].append(t)
    src: dict[str, list] = {}
    for (gid, org, sysn, mn, msc, _pn), g in groups.items():
        src.setdefault(gid, []).append([org, sysn, mn, rank_de(ruf, org, msc, mn), g["en"], msc or "",
                                        g["n"], round(g["chance"] or 0, 2), sorted(g["titles"])])
    for v in src.values():
        v.sort(key=lambda x: (x[0], x[2] if x[2] is not None else -1, x[1]))
    pnames = sorted(p for p in pools if pools[p])
    pidx = {p: i for i, p in enumerate(pnames)}
    mis, places, texts = mission_rows(rd, en, ruf, missions, pidx)
    mis.sort(key=lambda x: (x[0] == "", x[0], x[1], x[2] if x[2] is not None else -1, x[6]))
    stats.update(pools=len(pools), gegenstaende=len(src), missionen=len(mis),
                 mit_text=sum(1 for m in mis if m[10]), mit_ort=sum(1 for m in mis if m[9]), texte=len(texts))
    return src, stats, mis, [[p, pools[p]] for p in pnames], places, dict(sorted(texts.items()))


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
        if re.fullmatch(r"\d+\.\d+\.\d+", a.ordner.name):  # extract folder named after the patch
            build_info = f"LIVE {a.ordner.name}"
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
    src, st, mis, pls, orte, texte = build(rd, ini(en_t), ruf)
    out = {"stand": date.today().isoformat(),
           "quelle": "Spieldaten" + (f" {build_info}" if build_info else "") +
                     " (Auftragsgeneratoren, Bauplan-Pools, Game2.dcb; Titel und Missionstexte aus global.ini)",
           "main": ruf.get("scopes", {}), "src": src, "mis": mis, "pools": pls, "orte": orte, "texte": texte}
    a.aus.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Geschrieben: {a.aus.name} – {st['gegenstaende']} Gegenstände aus {st['auftraege']} Aufträgen "
          f"und {st['pools']} Pools, {st['missionen']} Missionen ({st['mit_text']} mit Missionstext, "
          f"{st['mit_ort']} mit Angebotsort; {st['texte']} Texte).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
