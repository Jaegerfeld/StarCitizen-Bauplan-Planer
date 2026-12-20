#!/usr/bin/env python3
# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       27.09.2026
# Geändert:       15.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Generator des SC Bauplan-Planers. Lädt alle craftbaren Baupläne samt Rezepten
#   (Material, Menge, Mindestqualität) und Beschaffungsquellen (Kontrakte mit
#   Drop-Chance) von der star-head.de-API (https://api.star-head.de/blueprint) und
#   reduziert sie auf ein schlankes App-Schema. Kontraktnamen mit Platzhaltern oder
#   rohen Übersetzungs-Keys werden lesbar gemacht; Größe, Grad und Klasse kommen aus
#   der Item-Beschreibung.
#
#   Die Einordnung in eine zweistufige Kategorie (Klasse -> Unterklasse), die Namen
#   wie im Spiel und die Baupläne, die star-head nicht führt, kommen aus den
#   Spieldaten (bauplaene_spiel.json aus werkzeuge/spieldaten/bauplaene_bauen.py)
#   und der Taxonomie TAXO; unbekannte Typen landen unter „Sonstiges“.
#
#   Kachel-Bilder: eigene Aufnahmen in bilder/<gameId>.webp|png|jpg haben Vorrang,
#   sonst Vorschaubilder aus der Star-Citizen-Wiki-API (starcitizen.tools vor
#   star-citizen.wiki), die nur verlinkt und nie ins Repo kopiert werden. Der
#   Bild-Cache führt die lokale und die veröffentlichte data.json zusammen (der
#   jüngere Eintrag gewinnt); ohne Bild wird nach 7 Tagen erneut gefragt, mit Bild
#   nach 30 Tagen aufgefrischt, höchstens 150 Auffrischungen je Lauf (schont die
#   Wiki-API).
#
#   Ergebnisse: SC_Bauplan_Planer.html (eine offline lauffähige Seite mit
#   eingebackenen Daten, gameId weggelassen, Wiki-Thumbs gekürzt), data.json
#   (derselbe Stand plus Bild-Cache; der tägliche GitHub-Build veröffentlicht sie auf
#   GitHub Pages, der Knopf „Neuesten Stand laden“ in der App holt sie von dort statt
#   direkt von star-head) und bilder_fehlend.csv (Arbeitsliste der Baupläne ohne
#   Bild). Kopfzeile, „Was ist neu?“-Dialog und Design kommen aus kopfzeile.py und
#   sc_design.py, der Changelog aus CHANGELOG.md.
#
#   Aufruf (überall lauffähig, Pfade relativ zum Skript):
#       python bauplan_planer_bauen.py
# =============================================================================
"""Build script for the SC Blueprint Planner: fetches data and writes the offline page."""
from __future__ import annotations

import concurrent.futures as cf
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import changelog_en as ce
import kopfzeile as kz
import sc_design as sd
import tracker_seite as ts
from version import VERSION

#: star-head.de endpoint that returns all blueprints with recipes and reward sources.
BLUEPRINT_URL = "https://api.star-head.de/blueprint"
#: Folder of this script; all inputs and outputs are resolved relative to it.
HERE = Path(__file__).parent
#: Where blueprints come from, from the game data (werkzeuge/spieldaten/bauplan_quellen_bauen.py).
QUELLEN = HERE / "bauplan_quellen.json"
#: All blueprints of the game: names, types, those star-head lacks (werkzeuge/spieldaten/bauplaene_bauen.py).
SPIEL = HERE / "bauplaene_spiel.json"
#: Where each ore is mined, from the game data (werkzeuge/spieldaten/erze_bauen.py).
ERZE = HERE / "erze_spiel.json"
#: Game version of the trade planner next door; erze_spiel.json is compared with it (E3).
HANDELS_VERSION = HERE.parent / "StarCitizen-Handels-Planer" / "version.py"
#: The generated offline page.
OUT_HTML = HERE / "SC_Bauplan_Planer.html"
#: The same data set as a separate file (plus image cache) for the in-app refresh.
OUT_JSON = HERE / "data.json"
#: The Blueprint Tracker page (tracker_seite.py); on GitHub Pages it is tracker.html.
OUT_TRACKER = HERE / "SC_Blueprint_Tracker.html"
#: Published data set (daily GitHub build); source for the refresh button in the app.
DATA_URL = "https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/data.json"

# Tile images: own captures take priority, otherwise a thumbnail from the Star Citizen Wiki.
# The images are only linked (hotlinked), never copied into the repo.
#: Own images: bilder/<gameId>.webp|png|jpg.
OWN_DIR = HERE / "bilder"
#: Star Citizen Wiki API v2 item endpoint (append the gameId).
WIKI_ITEM_URL = "https://api.star-citizen.wiki/api/v2/items/"
#: Accepted image sources in order of preference, mapped to their short code on the page.
WIKI_SOURCES = {"starcitizen.tools": "w", "star-citizen.wiki": "c"}
#: Width of the thumbnails in pixels.
THUMB_PX = 160
#: Days after which an item without a wiki image is looked up again.
IMG_MISS_DAYS = 7
#: Days after which a found wiki image is refreshed ...
IMG_HIT_DAYS = 30
#: ... but at most this many refreshes per run (spares the wiki API).
IMG_REFRESH_MAX = 150
#: Size segment of a MediaWiki thumbnail path (e.g. "/320px-").
_THUMB_RE = re.compile(r"/(\d+)px-")
#: Original file URL on starcitizen.tools: host, hash dirs a and ab, file name.
_MEDIA_RE = re.compile(r"^(https://media\.starcitizen\.tools)/([0-9a-f])/([0-9a-f]{2})/([^/?]+)")

#: Two-level taxonomy: fine item type of the game data -> (class, subclass), German labels.
TAXO = {
    "Light Armor": ("Rüstung", "Leichte Rüstung"),
    "Medium Armor": ("Rüstung", "Mittlere Rüstung"),
    "Heavy Armor": ("Rüstung", "Schwere Rüstung"),
    "Core Armor": ("Rüstung", "Rüstungskern"),
    "Undersuit": ("Rüstung", "Undersuit"),
    "Backpack": ("Rüstung", "Rucksack"),
    "Light Helmet": ("Helme", "Leichter Helm"),
    "Medium Helmet": ("Helme", "Mittlerer Helm"),
    "Heavy Helmet": ("Helme", "Schwerer Helm"),
    "Helmet": ("Helme", "Helm"),
    "Char_Clothing_Torso_0": ("Kleidung", "Oberkörper"),
    "Char_Clothing_Torso_1": ("Kleidung", "Oberkörper"),
    "Char_Clothing_Legs": ("Kleidung", "Beine"),
    "Char_Clothing_Feet": ("Kleidung", "Füße"),
    "FPS, Pistol": ("FPS-Waffen", "Pistole"),
    "FPS, Rifle": ("FPS-Waffen", "Gewehr"),
    "FPS, SMG": ("FPS-Waffen", "SMG"),
    "FPS, Shotgun": ("FPS-Waffen", "Schrotflinte"),
    "FPS, Sniper": ("FPS-Waffen", "Scharfschützengewehr"),
    "FPS, LMG": ("FPS-Waffen", "LMG"),
    "FPS Weapon": ("FPS-Waffen", "Sonstige Waffe"),
    "Magazine": ("Magazine", "Magazin"),
    "Optic": ("Waffenzubehör", "Visier"),
    "Barrel Attachment": ("Waffenzubehör", "Laufaufsatz"),
    "Underbarrel": ("Waffenzubehör", "Unterlauf"),
    "Laser Cannon": ("Schiffswaffen", "Laser-Kanone"),
    "Laser Repeater": ("Schiffswaffen", "Laser-Repeater"),
    "Laser Gatling": ("Schiffswaffen", "Laser-Gatling"),
    "Ballistic Cannon": ("Schiffswaffen", "Ballistik-Kanone"),
    "Ballistic Gatling": ("Schiffswaffen", "Ballistik-Gatling"),
    "Ballistic Repeater": ("Schiffswaffen", "Ballistik-Repeater"),
    "Mass Driver": ("Schiffswaffen", "Mass Driver"),
    "Neutron Cannon": ("Schiffswaffen", "Neutronen-Kanone"),
    "Scatter Gun": ("Schiffswaffen", "Scattergun"),
    "Dist. Cannon": ("Schiffswaffen", "Distortion-Kanone"),
    "Dist. Repeater": ("Schiffswaffen", "Distortion-Repeater"),
    "Ship Weapon": ("Schiffswaffen", "Sonstige Waffe"),
    "Power Plant": ("Schiffskomponenten", "Kraftwerk"),
    "Cooler": ("Schiffskomponenten", "Kühler"),
    "Shield": ("Schiffskomponenten", "Schild"),
    "Radar": ("Schiffskomponenten", "Radar"),
    "Quantum Drive": ("Schiffskomponenten", "Quantum-Antrieb"),
    "Mining Laser": ("Werkzeuge", "Mining-Laser"),
    "Salvage Head": ("Werkzeuge", "Salvage-Kopf"),
    "Salvage Modifier": ("Werkzeuge", "Salvage-Modul"),
    "Tractor Beam": ("Werkzeuge", "Traktorstrahl"),
    "Fuel Nozzle": ("Werkzeuge", "Tankdüse"),
    "Mining Module": ("Werkzeuge", "Mining-Modul"),
    "Mining Gadget": ("Werkzeuge", "Mining-Gadget"),
    "Ore Pod": ("Werkzeuge", "Erzbehälter"),
    "Mission Item": ("Sonstiges", "Missionsgegenstand"),
}
#: English display names for the German class and subclass labels in TAXO (data values stay German).
#: Unknown fine types that fall through as their own subclass are shown unchanged.
CAT_EN = {
    "Rüstung": "Armor", "Leichte Rüstung": "Light armor", "Mittlere Rüstung": "Medium armor",
    "Schwere Rüstung": "Heavy armor", "Rüstungskern": "Core armor", "Undersuit": "Undersuit", "Rucksack": "Backpack",
    "Helme": "Helmets", "Leichter Helm": "Light helmet", "Mittlerer Helm": "Medium helmet",
    "Schwerer Helm": "Heavy helmet", "Helm": "Helmet",
    "Kleidung": "Clothing", "Oberkörper": "Torso", "Beine": "Legs", "Füße": "Feet",
    "FPS-Waffen": "FPS weapons", "Pistole": "Pistol", "Gewehr": "Rifle", "SMG": "SMG", "Schrotflinte": "Shotgun",
    "Scharfschützengewehr": "Sniper rifle", "LMG": "LMG", "Sonstige Waffe": "Other weapon",
    "Magazine": "Magazines", "Magazin": "Magazine",
    "Waffenzubehör": "Weapon attachments", "Visier": "Optic", "Laufaufsatz": "Barrel attachment",
    "Unterlauf": "Underbarrel",
    "Schiffswaffen": "Ship weapons", "Laser-Kanone": "Laser cannon", "Laser-Repeater": "Laser repeater",
    "Laser-Gatling": "Laser gatling", "Ballistik-Kanone": "Ballistic cannon", "Ballistik-Gatling": "Ballistic gatling",
    "Ballistik-Repeater": "Ballistic repeater", "Mass Driver": "Mass driver", "Neutronen-Kanone": "Neutron cannon",
    "Scattergun": "Scattergun", "Distortion-Kanone": "Distortion cannon", "Distortion-Repeater": "Distortion repeater",
    "Schiffskomponenten": "Ship components", "Kraftwerk": "Power plant", "Kühler": "Cooler", "Schild": "Shield",
    "Radar": "Radar", "Quantum-Antrieb": "Quantum drive",
    "Werkzeuge": "Tools", "Mining-Laser": "Mining laser", "Salvage-Kopf": "Salvage head",
    "Salvage-Modul": "Salvage modifier", "Traktorstrahl": "Tractor beam", "Tankdüse": "Fuel nozzle",
    "Mining-Modul": "Mining module", "Mining-Gadget": "Mining gadget",
    "Erzbehälter": "Ore pod", "Missionsgegenstand": "Mission item",
    "Sonstiges": "Other",
}
#: Order of the classes in the category filter.
CLASS_ORDER = [
    "Rüstung", "Helme", "Kleidung", "FPS-Waffen", "Magazine", "Waffenzubehör",
    "Schiffswaffen", "Schiffskomponenten", "Werkzeuge", "Sonstiges",
]

#: Game placeholder in contract names, e.g. "~mission(Location)".
_PLACEHOLDER = re.compile(r"~\w+\([^)]*\)")
#: Untranslated localisation key (lower case, digits and underscores only).
_RAWKEY = re.compile(r"^[a-z0-9_]+$")
#: Raw key of the Black Box Recovery contracts; the group is the faction/variant.
_BLACKBOX = re.compile(r"blackbox_recover_title_([a-z]+)_")


def get_json(url: str, timeout: int = 60):
    """
    Fetch and decode JSON from a URL.

    Sends a browser User-Agent header, because star-head sometimes blocks requests
    without one.

    Args:
        url:     Address to fetch.
        timeout: Socket timeout in seconds.

    Returns:
        The decoded JSON value.

    Raises:
        urllib.error.URLError: On network or HTTP errors.
        json.JSONDecodeError: If the response is not valid JSON.
    """
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed URL)
        return json.loads(r.read().decode("utf-8"))


class GameData:
    """Blueprints of the game data (SPIEL): names as the game shows them, types, missing blueprints."""

    def __init__(self, path: Path = SPIEL):
        raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if not raw:
            print(f"  Hinweis: {path.name} fehlt -> Klasse 'Sonstiges', nur Baupläne von star-head.")
        self.patch = raw.get("patch", "")
        self.items: dict[str, list] = raw.get("items", {})
        self.by_name = {n.lower(): t for n, t in self.items.values() if n}
        self.extra: list[dict] = raw.get("extra", [])
        self.fix: dict[str, dict] = raw.get("fix", {})

    def name(self, gid: str, name: str) -> str:
        """Name as in the game (the log uses it too); raw keys without a game name become readable."""
        return self.items.get(gid, [""])[0] or re.sub(r"(?i)^item_name_?", "", name).replace("_", " ")

    def fine_type(self, gid: str, name: str) -> str:
        """Fine item type of a blueprint's item, by id or else by name."""
        return (self.items.get(gid, ["", ""])[1] or self.by_name.get(name.lower(), "")) or "Sonstiges"

    def correct(self, entry: dict) -> None:
        """Replace a recipe known to be wrong at star-head, as long as star-head still delivers it.

        The star-head recipe stays in ``shc`` (data.json) for the next comparison.
        """
        f = self.fix.get(entry["gid"])
        if f and sorted(map(str, f["sh"])) == sorted(map(str, entry["costs"])):
            entry["shc"], entry["costs"] = entry["costs"], f["neu"]

    def missing(self, entries: list[dict]) -> list[dict]:
        """Entries for the blueprints star-head does not list (marked with ``sp``)."""
        gids, names = {e["gid"] for e in entries}, {e["name"].lower() for e in entries}
        out = []
        for x in self.extra:
            if x["gid"] in gids or x["name"].lower() in names:
                continue
            cls, sub = categorize(self.fine_type(x["gid"], x["name"]))
            out.append({**x, "cls": cls, "sub": sub, "src": [], "def": 0, "sp": 1})
        return out


def clean_source(name: str) -> str:
    """
    Make a contract name from star-head readable.

    Game placeholders such as ``~mission(...)`` become "(Ort)"; raw localisation
    keys (lower case and underscores only) are turned into title case, with the
    Black Box Recovery keys mapped to "Black Box Recovery (XYZ)".

    Args:
        name: Contract name as delivered by the API.

    Returns:
        The cleaned display name.
    """
    name = _PLACEHOLDER.sub("(Ort)", name).strip()
    if _RAWKEY.fullmatch(name):
        m = _BLACKBOX.match(name)
        if m:
            return f"Black Box Recovery ({m.group(1).upper()})"
        return name.replace("_", " ").title()
    return name


def categorize(fine_type: str) -> tuple[str, str]:
    """
    Map a fine item type to its (class, subclass) pair via TAXO.

    Args:
        fine_type: Item type from the game data.

    Returns:
        (class, subclass); unknown types become ("Sonstiges", fine_type).
    """
    return TAXO.get(fine_type, ("Sonstiges", fine_type or "Sonstiges"))


def spec_fields(desc: str) -> dict:
    """
    Extract size, grade and class from an item description (e.g. 'S1 · A · Civilian').

    star-head delivers the description with literal '\\n' sequences and partly with
    non-breaking spaces; both are normalised before the three lines are read.

    Args:
        desc: Item description text.

    Returns:
        Dict with the keys ``sz`` (size without the leading "S"), ``gr`` and
        ``kl``; only fields that are present are included.
    """
    text = (desc or "").replace("\\n", "\n").replace("\xa0", " ")
    out = {}
    for key, short in (("Size", "sz"), ("Grade", "gr"), ("Class", "kl")):
        m = re.search(r"(?mi)^" + key + r":\s*(.+?)\s*$", text)
        if m:
            val = m.group(1).strip()
            if short == "sz":
                val = val.lstrip("Ss").strip()  # 'S0' -> '0'
            if val:
                out[short] = val
    return out


def thumb_url(url: str) -> str:
    """
    Turn a wiki image URL into a small thumbnail URL (THUMB_PX wide).

    For starcitizen.tools an existing thumbnail path is resized to THUMB_PX, or a
    MediaWiki thumbnail path is built from the original file URL. URLs from other
    sources are returned unchanged.

    Args:
        url: Image URL from the wiki API.

    Returns:
        The thumbnail URL.
    """
    if "/thumb/" in url and _THUMB_RE.search(url):
        return _THUMB_RE.sub(f"/{THUMB_PX}px-", url, count=1)
    m = _MEDIA_RE.match(url)
    if m:
        host, a, ab, fn = m.groups()
        tail = ".webp" if not fn.lower().endswith(".webp") else ""
        return f"{host}/thumb/{a}/{ab}/{fn}/{THUMB_PX}px-{fn}{tail}"
    return url


def wiki_image(gid: str) -> tuple[str, str]:
    """
    Look up the thumbnail of one item in the Star Citizen Wiki API.

    Args:
        gid: The item's gameId.

    Returns:
        (thumbnail URL, source code from WIKI_SOURCES), or ("", "") if the item
        has no image from an accepted source or the lookup fails.
    """
    try:
        d = get_json(WIKI_ITEM_URL + gid, timeout=30).get("data") or {}
    except Exception:  # noqa: BLE001 (404 = item missing from the wiki)
        return "", ""
    imgs = d.get("images") or []
    for wanted in WIKI_SOURCES:               # starcitizen.tools first
        for im in imgs:
            if im.get("source") == wanted and im.get("thumbnail_url"):
                return thumb_url(im["thumbnail_url"]), WIKI_SOURCES[wanted]
    return "", ""


def load_img_cache() -> dict[str, list]:
    """
    Merge the image cache from the local and the published data.json.

    For each gameId the younger entry wins. This way the daily build only asks
    the wiki about new or due items. Unreadable or unreachable sources are skipped.

    Returns:
        Cache mapping ``{gameId: [url, source, ISO date of the check]}``; the URL
        is empty if the wiki had no image.
    """
    cache: dict[str, list] = {}
    sources = []
    if OUT_JSON.exists():
        try:
            sources.append(json.loads(OUT_JSON.read_text(encoding="utf-8")))
        except Exception:  # noqa: BLE001
            pass
    try:
        sources.append(get_json(DATA_URL, timeout=30))
    except Exception:  # noqa: BLE001
        print("  Hinweis: veröffentlichte data.json nicht erreichbar – Bild-Cache nur lokal.")
    for src in sources:
        for gid, val in (src.get("imgCache") or {}).items():
            if gid not in cache or val[2] > cache[gid][2]:
                cache[gid] = val
    return cache


def own_images() -> dict[str, str]:
    """
    List the own images in the bilder/ folder.

    Returns:
        Mapping ``{lower-cased gameId: relative path "bilder/<file>"}`` for all
        .webp, .png, .jpg and .jpeg files.
    """
    out = {}
    if OWN_DIR.is_dir():
        for p in sorted(OWN_DIR.iterdir()):
            if p.suffix.lower() in (".webp", ".png", ".jpg", ".jpeg"):
                out[p.stem.lower()] = f"bilder/{p.name}"
    return out


def attach_images(entries: list[dict]) -> dict[str, list]:
    """
    Attach a tile image to every blueprint, in place.

    Own images win; otherwise the cached wiki thumbnail is used. Items that are
    new to the cache are looked up in the wiki, plus the oldest due entries
    (IMG_MISS_DAYS / IMG_HIT_DAYS, at most IMG_REFRESH_MAX per run).

    Args:
        entries: Blueprint entries from build_data(); each gets ``img`` (URL or
            path) and ``imgs`` ("e" own, "w"/"c" wiki) if an image exists.

    Returns:
        The image cache reduced to the gameIds still in use, for data.json.
    """
    own = own_images()
    cache = load_img_cache()
    today = date.today()
    due_new, due_old = [], []
    for gid in sorted({e["gid"] for e in entries if e["gid"]} - set(own)):
        hit = cache.get(gid)
        if not hit:
            due_new.append(gid)
            continue
        age = (today - date.fromisoformat(hit[2])).days
        if (not hit[0] and age >= IMG_MISS_DAYS) or (hit[0] and age >= IMG_HIT_DAYS):
            due_old.append((hit[2], gid))
    due = due_new + [g for _, g in sorted(due_old)[:IMG_REFRESH_MAX]]
    if due:
        print(f"  Wiki-Bilder: {len(due_new)} neu, {len(due) - len(due_new)} aufzufrischen ...")
        with cf.ThreadPoolExecutor(4) as ex:
            for gid, (url, src) in zip(due, ex.map(wiki_image, due), strict=True):
                cache[gid] = [url, src, today.isoformat()]
    n_own = n_wiki = 0
    for e in entries:
        gid = e["gid"].lower()
        if gid in own:
            e["img"], e["imgs"] = own[gid], "e"
            n_own += 1
        elif cache.get(e["gid"], ["", ""])[0]:
            e["img"], e["imgs"] = cache[e["gid"]][0], cache[e["gid"]][1]
            n_wiki += 1
    print(f"  Bilder: {n_own} eigene, {n_wiki} aus dem Wiki, "
          f"{len(entries) - n_own - n_wiki} ohne Bild.")
    used = {e["gid"] for e in entries}
    return {g: v for g, v in cache.items() if g in used}


#: A thumbnail URL built by thumb_url() for starcitizen.tools, which the page can rebuild.
_SCT_THUMB = re.compile(
    r"^https://media\.starcitizen\.tools/thumb/([0-9a-f]/[0-9a-f]{2})/([^/]+)/"
    + str(THUMB_PX) + r"px-\2\.webp(\?\w+)?$")
#: Worklist of blueprints without an image (basis for own captures).
MISSING_CSV = HERE / "bilder_fehlend.csv"


def compact_entry(e: dict) -> dict:
    """
    Shrink a blueprint entry for embedding in the page.

    Drops the gameId and the build marks (``sp``, ``shc``) and shortens a starcitizen.tools thumbnail to '~a/ab/file?q';
    the page rebuilds the full URL in imgUrl().

    Args:
        e: Blueprint entry from build_data().

    Returns:
        A new, compacted entry dict.
    """
    out = {k: v for k, v in e.items() if k not in ("gid", "sp", "shc")}
    m = _SCT_THUMB.match(out.get("img", ""))
    if m:
        out["img"] = "~" + m.group(1) + "/" + m.group(2) + (m.group(3) or "")
    return out


def write_missing_list(entries: list[dict]) -> None:
    """
    Write MISSING_CSV, the worklist of blueprints without an image.

    Semicolon-separated (gameId;name;kategorie), sorted by class and name, UTF-8
    with BOM so that Excel opens it correctly.

    Args:
        entries: Blueprint entries after attach_images().
    """
    rows = sorted((e["cls"], e["name"], e["gid"]) for e in entries if not e.get("img"))
    lines = ["gameId;name;kategorie"] + [f"{g};{n};{c}" for c, n, g in rows]
    MISSING_CSV.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    print(f"Geschrieben: {MISSING_CSV.name} ({len(rows)} Baupläne ohne Bild)")


def attach_sources(entries: list[dict]) -> tuple[list, dict, str]:
    """
    Attach the origin from the game data (QUELLEN) to the blueprint entries.

    Equal groups (organisation, system, minimum rank, pool size, chance, titles) are stored
    once in a shared list; each entry gets ``q`` = indices into it (decisions B1–B5,
    06.12.2026). Without the file nothing is attached and the page shows the star-head sources.

    Args:
        entries: Blueprint entries from build_data(); changed in place.

    Returns:
        (group list, organisation -> ladder shown in the mobiGlas, data stand).
    """
    if not QUELLEN.exists():
        print("  Hinweis: bauplan_quellen.json fehlt – Herkunft nur von star-head.")
        return [], {}, ""
    q = json.loads(QUELLEN.read_text(encoding="utf-8"))
    groups: list = []
    index: dict[str, int] = {}
    for e in entries:
        idx = []
        for g in q.get("src", {}).get(e["gid"], []):
            k = json.dumps(g, ensure_ascii=False)
            if k not in index:
                index[k] = len(groups)
                groups.append(g)
            idx.append(index[k])
        if idx:
            e["q"] = idx
    n = sum(1 for e in entries if e.get("q"))
    print(f"  Herkunft aus den Spieldaten: {n} Baupläne, {len(groups)} Gruppen ({q.get('stand', '')}).")
    return groups, q.get("main", {}), q.get("stand", "")


def ore_key(name: str) -> str:
    """Matching key of a material or ore name (the page uses the same rule in oreKey)."""
    s = re.sub(r"\s*\((ore|raw|r)\)", "", name.strip().lower())
    return re.sub(r"^raw\s+", "", s).replace("aluminium", "aluminum").strip()


def attach_ores() -> tuple[dict, str, str]:
    """
    Load erze_spiel.json: where each ore is mined (decisions E1–E6, 07.12.2026).

    Places are kept per mining kind (S ship, R ROC, H hand) as ``[place, system, weight]``;
    weight is the share of rock types at the place that contain the ore, ``None`` for the
    hand-kept location-bound ores. If the file's patch differs from the trade planner's
    PATCH, the file is used anyway and the build warns (E3).

    Returns:
        (ore key -> {"n": name, "m": {kind: places}}, data stand, patch of the file).
    """
    if not ERZE.exists():
        print("  Hinweis: erze_spiel.json fehlt – keine Abbau-Orte.")
        return {}, "", ""
    e = json.loads(ERZE.read_text(encoding="utf-8"))
    patch = e.get("patch", "")
    if HANDELS_VERSION.exists():
        m = re.search(r'^PATCH\s*=\s*"([^"]+)"', HANDELS_VERSION.read_text(encoding="utf-8"), re.M)
        if m and m.group(1).split("-")[0] != patch:
            print(f"  WARNUNG: erze_spiel.json ist für Patch {patch}, das Spiel steht auf {m.group(1)} "
                  "– Datei wird trotzdem genutzt; erze_bauen.py neu laufen lassen.")
    out = {ore_key(n): {"n": n, "m": m} for n, m in e.get("erze", {}).items()}
    print(f"  Abbau-Orte aus den Spieldaten: {len(out)} Erze (Patch {patch}, Stand {e.get('stand', '')}).")
    return out, e.get("stand", ""), patch


def build_data() -> dict:
    """
    Fetch all blueprints and reduce them to the lean app schema.

    Blueprints without a name or without a recipe are skipped. Per contract only
    the highest drop chance is kept. Each entry carries name, class/subclass,
    costs (``n`` material, ``q`` quantity, ``mq`` minimum quality), sources
    (``c`` contract, ``p`` drop chance in %), ``def`` (granted by default), the
    gameId and the spec fields; images are attached at the end.

    Returns:
        Data set with ``blueprints``, ``imgCache``, ``classOrder``, ``generated``
        (UTC timestamp) and ``n``.

    Raises:
        urllib.error.URLError: If star-head cannot be reached.
    """
    print("Lade Baupläne (star-head.de) ...")
    bp = get_json(BLUEPRINT_URL)
    print(f"  {len(bp)} Baupläne empfangen.")
    game = GameData()

    out = []
    for b in bp:
        gid = str((b.get("item") or {}).get("gameId") or "")
        name = str(b.get("name", "")).strip()
        if not name:
            continue
        name = game.name(gid, name)
        costs = []
        for c in (b.get("costs") or []):
            cn = (c.get("commodity") or {}).get("name")
            if not cn:
                continue
            costs.append({"n": cn, "q": c.get("quantity") or 0, "mq": c.get("minQuality") or 0})
        if not costs:
            continue
        src: dict[str, int] = {}
        for r in (b.get("rewards") or []):
            cnm = clean_source(str(r.get("contractName") or ""))
            if not cnm:
                continue
            ch = int(r.get("dropChance") or 0)
            if cnm not in src or ch > src[cnm]:
                src[cnm] = ch
        sources = [{"c": k, "p": v} for k, v in sorted(src.items())]
        cls, sub = categorize(game.fine_type(gid, name))
        entry = {
            "name": name,
            "cls": cls,
            "sub": sub,
            "costs": costs,
            "src": sources,
            "def": 1 if b.get("grantedByDefault") else 0,
            "gid": gid,
        }
        entry.update(spec_fields((b.get("item") or {}).get("description") or ""))
        game.correct(entry)
        out.append(entry)

    extra = game.missing(out)
    out += extra
    print(f"  Aus den Spieldaten ergänzt: {len(extra)} Baupläne, berichtigte Rezepte: "
          f"{sum(1 for e in out if 'shc' in e)} (Patch {game.patch}).")
    out.sort(key=lambda x: x["name"].lower())
    qg, qmain, qstand = attach_sources(out)
    n_src = sum(1 for x in out if x["src"])
    mats = {c["n"] for x in out for c in x["costs"]}
    print(f"  {len(out)} Baupläne mit Rezept, {n_src} mit Quelle, {len(mats)} Materialien.")
    img_cache = attach_images(out)
    erz, erz_stand, erz_patch = attach_ores()
    print(f"  Materialien mit Abbau-Ort: {sum(1 for m in mats if ore_key(m) in erz)} von {len(mats)}.")
    return {
        "blueprints": out,
        "qg": qg,
        "qmain": qmain,
        "qstand": qstand,
        "erz": erz,
        "erzStand": erz_stand,
        "erzPatch": erz_patch,
        "imgCache": img_cache,
        "classOrder": CLASS_ORDER,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "n": len(out),
    }


def fill_header(html: str, tracker: bool = False) -> str:
    """
    Insert the shared header, design assets, "What's new?" dialog and changelog.

    Replaces the placeholders <!--FH_HEADER-->, /*FH_CSS*/, /*FH_JS*/,
    <!--SD_FONTS--> and <!--FH_DIALOG--> with output from kopfzeile.py and
    sc_design.py; the changelog is read from CHANGELOG.md.

    Args:
        html: The page template.
        tracker: Header of the Blueprint Tracker page instead of the planner (no data refresh button).

    Returns:
        The template with all shared parts filled in.
    """
    b = kz.bi
    if tracker:
        head = kz.header_html(
            "bauplan",
            eyebrow=("Crafting · Missionen", "Crafting · Missions"),
            title=("SC Blueprint Tracker", "SC Blueprint Tracker"),
            lede=("Welche Mission gibt welchen Bauplan? Alle Baupläne nach Art, mit den Missionen aus den "
                  "Spieldaten – patch-abhängig, im Spiel gegenprüfen.",
                  "Which mission gives which blueprint? All blueprints by type, with the missions from the game "
                  "data – patch-dependent, verify in game."),
            version=VERSION)
        html = html.replace("<!--FH_HEADER-->", head)
        html = html.replace("/*FH_CSS*/", kz.CSS + sd.CSS).replace("/*FH_JS*/", kz.JS + sd.JS)
        html = html.replace("<!--SD_FONTS-->", sd.FONTS)
        return html.replace("<!--FH_DIALOG-->", ce.whats_new("bauplan", VERSION, HERE))
    refresh = ('<button class="btn fh-btn" id="refreshBtn" type="button" title="Neuesten täglich gebauten Datenstand von GitHub laden / Load the latest daily data build from GitHub">'
               f'🔄 {b("Neuesten Stand laden (GitHub)", "Load latest build (GitHub)")}</button>')
    head = kz.header_html(
        "bauplan",
        eyebrow=("Crafting · Materialplanung", "Crafting · Material planning"),
        title=("SC Bauplan-Planer", "SC Blueprint Planner"),
        lede=("Baupläne wählen, Materialbedarf sehen, Beschaffung planen. Rezepte von star-head.de, "
              "Herkunft aus den Spieldaten – patch-abhängig, im Spiel gegenprüfen.",
              "Pick blueprints, see the material needs, plan the procurement. Recipes from star-head.de, "
              "origin from the game data – patch-dependent, verify in game."),
        version=VERSION, refresh=refresh,
        data='<span id="buildStat"></span>')
    html = html.replace("<!--FH_HEADER-->", head)
    html = html.replace("/*FH_CSS*/", kz.CSS + sd.CSS).replace("/*FH_JS*/", kz.JS + sd.JS)
    html = html.replace("<!--SD_FONTS-->", sd.FONTS)
    return html.replace("<!--FH_DIALOG-->", ce.whats_new("bauplan", VERSION, HERE))


def main() -> int:
    """
    Build the data set and write the page, data.json and the missing-image list.

    Returns:
        Exit code: 0 on success, 1 if the blueprints could not be fetched.
    """
    try:
        data = build_data()
    except Exception as e:  # noqa: BLE001
        print(f"FEHLER: Baupläne nicht erreichbar: {e}", file=sys.stderr)
        return 1
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")  # no premature </script>
    # The image cache (check data per gameId) belongs in data.json only, not in the page;
    # in the page the gameIds are dropped and wiki thumbnail URLs shortened (see imgUrl in JS).
    page = {k: v for k, v in data.items() if k != "imgCache"}
    page["blueprints"] = [compact_entry(e) for e in data["blueprints"]]
    write_missing_list(data["blueprints"])
    page_payload = json.dumps(page, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    missing = sorted({x for pair in TAXO.values() for x in pair} - CAT_EN.keys())
    assert not missing, f"CAT_EN fehlt: {missing}"
    html = (fill_header(HTML_TEMPLATE).replace("/*__DATA__*/{}", page_payload)
            .replace("/*__CAT_EN__*/{}", json.dumps(CAT_EN, ensure_ascii=False)))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Geschrieben: {OUT_HTML} ({OUT_HTML.stat().st_size // 1024} KB)")
    tdata = ts.tracker_data(data, QUELLEN)
    OUT_TRACKER.write_text(ts.tracker_html(fill_header(ts.TEMPLATE, tracker=True), tdata, CAT_EN), encoding="utf-8")
    print(f"Geschrieben: {OUT_TRACKER} ({OUT_TRACKER.stat().st_size // 1024} KB, {len(tdata['M'])} Missionen)")
    # Same data set as a separate file: the "Load latest build" button in the
    # app fetches it from GitHub Pages instead of calling star-head directly.
    OUT_JSON.write_text(payload, encoding="utf-8")
    print(f"Geschrieben: {OUT_JSON} ({OUT_JSON.stat().st_size // 1024} KB)")
    return 0


# ============================================================ HTML template
#: The page template; main() replaces the placeholder /*__DATA__*/{} with the JSON data
#: set and fill_header() inserts the shared parts.
HTML_TEMPLATE = r"""<!DOCTYPE html>
<!-- SC Bauplan-Planer (SC Blueprint Planner) - generated by bauplan_planer_bauen.py, do not edit by hand. -->
<html lang="de" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SC Bauplan-Planer</title>
<meta name="description" content="Alle craftbaren Star-Citizen-Baupläne: Materialbedarf, Bestandsabgleich und exportierbare Beschaffungslisten.">
<!--SD_FONTS-->
<style>
  :root{
    --bg:#f4f6f8; --panel:#ffffff; --panel2:#eef1f5; --ink:#141922; --muted:#5a6472;
    --line:#d5dbe3; --accent:#0e7c86; --accent2:#c9822a; --ok:#2e8b57; --bad:#b3452f;
    --glow:rgba(14,124,134,.16); --shadow:0 2px 10px rgba(20,25,34,.08);
    --disp:'Exo 2',system-ui,sans-serif; --body:'Rajdhani',system-ui,sans-serif;
  }
  :root[data-theme="dark"]{
    --bg:#0a0e14; --panel:#121822; --panel2:#0e131c; --ink:#e8edf4; --muted:#8b97a8;
    --line:#243040; --accent:#3fd0dd; --accent2:#f0a94a; --ok:#57c98a; --bad:#e8785c;
    --glow:rgba(63,208,221,.14); --shadow:0 4px 20px rgba(0,0,0,.4);
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.45;-webkit-font-smoothing:antialiased}
  .hazard{height:5px;background:repeating-linear-gradient(45deg,var(--accent2) 0 14px,transparent 14px 28px);opacity:.9}
  .wrap{max-width:1360px;margin:0 auto;padding:0 14px 60px}
  h1{font-family:var(--disp);font-weight:800;font-size:clamp(22px,3.5vw,32px);margin:0;letter-spacing:.01em}
  .eyebrow{font-family:var(--disp);font-weight:600;letter-spacing:.24em;text-transform:uppercase;color:var(--accent);font-size:11px;margin:0 0 4px}
  header{padding:22px 0 6px}
  .toolbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:14px 0 4px}
  .btn{font-family:var(--disp);font-weight:600;font-size:13px;letter-spacing:.04em;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px 13px;cursor:pointer;transition:.15s}
  .btn:hover{border-color:var(--accent);color:var(--accent)}
  .btn.pri{background:var(--accent);color:var(--bg);border-color:var(--accent)}
  .btn.pri:hover{filter:brightness(1.08);color:var(--bg)}
  .spacer{flex:1 1 auto}
  .stat{font-family:var(--disp);font-size:12px;color:var(--muted);letter-spacing:.04em}

  .cols{display:grid;grid-template-columns:360px 1fr;gap:16px;margin-top:14px;align-items:start}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow)}
  .left{position:sticky;top:12px;display:flex;flex-direction:column;gap:14px;max-height:calc(100vh - 24px);overflow:auto}
  .ph{font-family:var(--disp);font-weight:800;font-size:15px;letter-spacing:.02em;padding:12px 14px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:8px}
  .ph .n{margin-left:auto;font-size:12px;color:var(--muted);font-weight:600}
  .pbody{padding:10px 14px}

  /* left: resources */
  .restools{display:flex;gap:6px;padding:8px 14px 0}
  .resgrid{display:grid;grid-template-columns:1fr 74px;gap:4px 8px;padding:8px 14px 12px;font-size:13.5px;align-items:center}
  .resgrid label{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .resgrid label.hot{color:var(--accent2);font-weight:700}
  input[type=number]{font-family:var(--body);font-size:14px;background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:7px;padding:6px 8px;width:100%}
  input[type=search],select{font-family:var(--body);font-size:15px;background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px 10px}
  select{cursor:pointer}
  /* Multi-select filter: looks like a select, opens a checkbox list */
  .ms{position:relative}
  .ms>summary{list-style:none;font-family:var(--body);font-size:15px;background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px 30px 8px 10px;min-height:40px;cursor:pointer;white-space:nowrap;max-width:240px;overflow:hidden;text-overflow:ellipsis;position:relative;box-sizing:border-box}
  .ms>summary::-webkit-details-marker{display:none}
  .ms>summary::after{content:'▾';position:absolute;right:10px;top:50%;transform:translateY(-50%);color:var(--muted)}
  .ms[open]>summary::after{content:'▴'}
  .ms>summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .ms.has>summary{border-color:var(--accent);color:var(--accent);font-weight:600}
  .mspanel{position:absolute;z-index:40;top:calc(100% + 4px);left:0;min-width:240px;max-height:360px;overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:10px;box-shadow:var(--shadow);padding:6px}
  .mspanel label{display:flex;gap:8px;align-items:center;min-height:34px;padding:4px 8px;border-radius:6px;cursor:pointer;font-size:14.5px;white-space:nowrap}
  .mspanel label:hover{background:var(--panel2)}
  .mspanel input{width:16px;height:16px;margin:0;accent-color:var(--accent);flex:0 0 auto}
  .mspanel .grp{font-family:var(--disp);font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);padding:8px 8px 2px}
  .mspanel .msclear{width:100%;margin:0 0 4px;min-height:34px}
  .mspanel .msclear:disabled{opacity:.45;cursor:default}

  table.mat{width:100%;border-collapse:collapse;font-size:14px}
  table.mat th,table.mat td{text-align:left;padding:5px 6px;border-bottom:1px solid var(--line)}
  table.mat th{font-family:var(--disp);font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
  table.mat td.num{text-align:right;font-variant-numeric:tabular-nums;font-family:var(--disp);font-weight:700}
  table.mat td.need{color:var(--accent2)}
  table.mat td.done{color:var(--ok)}
  .invpl{font-size:11.5px;color:var(--muted);margin-top:2px}.invnq{color:var(--accent2)}
  table.mat details.mine{font-size:12px;color:var(--muted);margin-top:2px}
  table.mat details.mine summary{cursor:pointer;list-style:none;min-height:24px;display:flex;align-items:center}
  table.mat details.mine summary::-webkit-details-marker{display:none}
  table.mat details.mine summary::before{content:'▸\00a0';}
  table.mat details.mine[open] summary::before{content:'▾\00a0';}
  table.mat details.mine .mk{margin:3px 0 0 14px}
  table.mat details.mine .mk b{color:var(--ink)}
  table.mat details.mine .mhint{margin:4px 0 0 14px;font-style:italic}
  .invsw{display:flex;align-items:center;gap:6px;font-size:12.5px;color:var(--muted);margin:0 0 6px;min-height:24px;cursor:pointer}
  .qbadge{font-size:10px;color:var(--accent2);border:1px solid var(--accent2);border-radius:10px;padding:0 5px;margin-left:5px}
  .warnbar{background:rgba(179,69,47,.12);color:var(--bad);border:1px solid var(--bad);border-radius:8px;padding:7px 10px;font-size:13px;margin-bottom:8px}
  .expbar{display:flex;gap:6px;flex-wrap:wrap;padding:10px 14px;border-top:1px solid var(--line)}
  .note{font-size:12.5px;color:var(--muted);padding:0 14px 12px}

  /* right: filters + catalog */
  .filters{display:flex;gap:8px;flex-wrap:wrap;padding:14px;border-bottom:1px solid var(--line);align-items:center}
  .filters input[type=search]{flex:1 1 220px;min-width:150px}
  .filters .fx{font-size:12.5px;color:var(--muted);font-family:var(--disp);margin-left:auto}
  .selbar{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px;border-bottom:1px solid var(--line);align-items:center;min-height:44px}
  .selchip{display:inline-flex;align-items:center;gap:6px;background:var(--panel2);border:1px solid var(--line);border-radius:20px;padding:3px 6px 3px 10px;font-size:13px}
  .selchip.miss{border-color:var(--bad);color:var(--bad);text-decoration:line-through}
  .selchip b{font-family:var(--disp)}
  .selchip .sx{cursor:pointer;border:none;background:none;color:var(--bad);font-size:15px;line-height:1;padding:0 2px}
  .selchip .st{cursor:pointer;border:none;background:none;color:var(--muted);font-weight:700;font-size:14px;padding:0 3px}
  .selempty{color:var(--muted);font-size:13.5px}

  .list{max-height:78vh;overflow:auto;padding:12px;display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px;align-content:start}
  .bp{display:flex;flex-direction:column;gap:7px;padding:13px 14px;border:1px solid var(--line);border-left:3px solid var(--line);border-radius:12px;background:var(--panel);box-shadow:var(--shadow);transition:.15s}
  .bp:hover{border-color:var(--accent);transform:translateY(-2px)}
  .bp.insel{border-color:var(--accent);border-left-color:var(--accent);background:rgba(63,208,221,.05)}
  .bp.own{border-left-color:var(--ok)}
  .bp .hd{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
  .bp .top{display:flex;gap:10px;align-items:flex-start}
  .bp .top .hd{flex:1;min-width:0}
  .bp .pic{flex:0 0 72px;width:72px;height:72px;border-radius:8px;background:var(--panel2);border:1px solid var(--line);display:flex;align-items:center;justify-content:center;overflow:hidden}
  .bp .pic img{width:100%;height:100%;object-fit:contain;display:block}
  .bp .pic.none{display:none}
  .bp .pic .ph{font-family:var(--disp);font-size:10px;color:var(--muted);text-align:center;line-height:1.1;padding:2px}
  .bp .nm{font-family:var(--disp);font-weight:700;font-size:16px}
  .bp .badge{font-family:var(--disp);font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--accent);border:1px solid var(--line);border-radius:20px;padding:1px 8px;margin-left:8px;white-space:nowrap}
  .bp .owned{color:var(--ok);border-color:var(--ok)}
  .bp .recipe{display:flex;gap:6px;flex-wrap:wrap;margin-top:2px}
  .chip{font-size:13px;background:var(--panel2);border:1px solid var(--line);border-radius:7px;padding:2px 8px;white-space:nowrap}
  .chip .q{color:var(--accent2);font-weight:700}
  .bp .spec{font-size:12px;color:var(--accent);font-family:var(--disp);font-weight:600;letter-spacing:.04em}
  .bp .srcline{font-size:12.5px;color:var(--muted);margin-top:1px}
  .bp .srcline .none{color:var(--bad)}
  .bp details.srcline summary{cursor:pointer;list-style:none;min-height:24px}
  .bp details.srcline summary::-webkit-details-marker{display:none}
  .bp details.srcline summary::before{content:'▸ ';}
  .bp details.srcline[open] summary::before{content:'▾ ';}
  .bp .qg{margin:4px 0 0 14px}
  .bp .qg b{font-weight:600;color:var(--ink)}
  .bp .qg ul{margin:2px 0 0;padding-left:16px}
  .bp .qok{color:var(--ok);font-weight:600}
  .bp .qhint{margin:4px 0 0 14px;font-style:italic}
  .scrollcap{max-height:33vh;overflow:auto}
  a.btn{text-decoration:none;display:inline-flex;align-items:center}
  .btn.swap{border-color:var(--accent2);color:var(--accent2)}
  .btn.swap:hover{background:var(--accent2);color:var(--bg)}
  .btn.onlysel{min-height:36px}
  .btn.onlysel[aria-pressed="true"]{background:var(--accent);color:var(--bg);border-color:var(--accent)}
  .btn.onlysel[aria-pressed="true"]:hover{filter:brightness(1.08);color:var(--bg)}
  .btn.onlysel:disabled{opacity:.45;cursor:not-allowed}
  .ownbar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:10px 12px;border-bottom:1px solid var(--line)}
  .ownbar>b{font-family:var(--disp);font-size:13px;letter-spacing:.04em}
  .ownbar .btn,.ownbar summary{min-height:36px}
  .ownbar summary{cursor:pointer;display:flex;align-items:center;font-size:13px;color:var(--accent)}
  .ownbar summary::before{content:'▸';margin-right:5px} .ownbar details[open]>summary::before{content:'▾'}
  .ownmore[open],.ownmiss{flex:1 1 100%} .ownmore[open]{order:9} .ownmore p{margin:6px 0 0} .ownmiss p{margin:0 0 4px;font-size:12.5px;color:var(--muted)}
  .ownbtn{font-family:var(--disp);font-weight:600;font-size:13px;min-height:34px;background:transparent;color:var(--muted);border:1px solid var(--line);border-radius:8px;padding:5px 10px;cursor:pointer}
  .ownbtn:hover{border-color:var(--ok);color:var(--ink)} .ownbtn[aria-pressed="true"]{color:var(--ok);border-color:var(--ok)}
  .addbox{display:flex;align-items:center;gap:6px;margin-top:auto;padding-top:6px;border-top:1px solid var(--line)}
  .addbox input{width:56px;text-align:center}
  .addbtn{font-family:var(--disp);font-weight:700;font-size:14px;background:var(--accent);color:var(--bg);border:none;border-radius:8px;padding:8px 14px;cursor:pointer}
  .addbtn:hover{filter:brightness(1.08)}
  .morebtn{grid-column:1/-1;display:block;width:100%;margin:4px 0;text-align:center}
  .empty{color:var(--muted);font-size:14px;padding:16px}

  footer{margin-top:26px;padding-top:14px;border-top:1px solid var(--line);color:var(--muted);font-size:12.5px}
  .toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:10px 18px;border-radius:10px;font-family:var(--disp);font-weight:600;opacity:0;pointer-events:none;transition:.25s;z-index:50}
  .toast.show{opacity:1}
  .en{display:none}
  [data-lang="en"] .de{display:none}
  [data-lang="en"] .en{display:revert}

  @media(max-width:920px){
    .cols{grid-template-columns:1fr}
    .left{position:static;max-height:none}
    .list{max-height:none}
  }
  .ldstat{font-size:12.5px;color:var(--muted);overflow-wrap:anywhere}
  .statebar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;padding:8px 14px 12px;border-top:1px dashed var(--line)}
  .statebar .statelbl{font-family:var(--disp);font-weight:700;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-right:4px}
  .cols>*{min-width:0}
  .statebar .statelbl{flex:1 1 100%;margin:0 0 2px}
  .fmorebtn{display:none}
  @media(max-width:919px){.left{gap:0}.left .card{margin-bottom:0}}
  @media(max-width:600px){.fmorebtn{display:inline-flex;align-items:center;gap:4px}.filters:not(.showmore) .fopt{display:none}.filters{padding:10px}.filters input[type=search]{flex:1 1 100%}.list{grid-template-columns:1fr;max-height:none;padding:10px}}
/*FH_CSS*/
</style>
</head>
<body>
<div class="hazard"></div>
<div class="wrap">
<!--FH_HEADER-->

  <div class="sc-ptabs" id="bpTabs"></div>
  <div class="cols">
    <!-- LEFT: PROCUREMENT (top, scrollable) + RESOURCES -->
    <div class="left">
      <div class="card" id="cardList">
        <div class="ph"><span class="de">Beschaffungsliste</span><span class="en">Procurement list</span><span class="n" id="matN"></span></div>
        <div class="pbody scrollcap" id="matBody"></div>
        <p class="note"><span class="de">Materialien sind raffinierte Rohstoffe – kaufbar an Raffinerien/TDD oder selbst raffinieren.</span><span class="en">Materials are refined commodities – buy at refineries/TDD or refine them yourself.</span></p>
        <div class="expbar">
          <button class="btn pri" id="copyBtn" type="button">📋 <span class="de">Kopieren</span><span class="en">Copy</span></button>
          <button class="btn" id="txtBtn" type="button">⬇ .txt</button>
          <button class="btn" id="csvBtn" type="button">⬇ .csv</button>
        </div>
        <div class="statebar">
          <span class="statelbl"><span class="de">Auswahl &amp; Bestand</span><span class="en">Selection &amp; stock</span></span>
          <button class="btn" id="stateBtn" type="button" title="Auswahl + Bestand als JSON speichern / Save selection + stock as JSON">💾 <span class="de">Speichern</span><span class="en">Save</span></button>
          <button class="btn" id="loadStateBtn" type="button" title="Gespeicherten Zustand laden">📂 <span class="de">Laden</span><span class="en">Load</span></button>
          <span class="ldstat" id="stateStat" role="status"></span>
        </div>
      </div>

      <div class="card" id="cardRes">
        <div class="ph"><span class="de">Verfügbare Ressourcen</span><span class="en">Available resources</span><span class="n" id="resN"></span></div>
        <div class="restools">
          <button class="btn" id="resClear" type="button" style="padding:4px 9px;font-size:12px"><span class="de">alle 0</span><span class="en">reset</span></button>
          <span class="stat" style="align-self:center"><span class="de">Bestand, den du schon hast</span><span class="en">what you already own</span></span>
        </div>
        <div class="resgrid" id="resGrid"></div>
      </div>
    </div>

    <!-- RIGHT: FILTERS + SELECTION + CATALOG -->
    <div class="card" id="cardCat">
      <div class="filters">
        <input type="search" id="q" placeholder="Suchen … (Name / Material)" data-i18n-ph="searchPh" autocomplete="off">
        <details class="ms" id="fClass"></details>
        <details class="ms" id="fSub"></details>
        <button class="btn fmorebtn" id="fMoreBtn" type="button" aria-expanded="false"><span class="de">Weitere Filter</span><span class="en">More filters</span> <span id="fMoreN"></span></button>
        <details class="ms fopt" id="fSize"></details>
        <details class="ms fopt" id="fGrade"></details>
        <details class="ms fopt" id="fKls"></details>
        <select id="fOwned" class="fopt">
          <option value="all" data-i18n="ownAll">alle</option>
          <option value="yes" data-i18n="ownYes">nur erworben</option>
          <option value="no" data-i18n="ownNo">nur nicht erworben</option>
        </select>
        <select id="fSort" class="fopt">
          <option value="name" data-i18n="sortName">Name A–Z</option>
          <option value="mats" data-i18n="sortMats">wenigste Materialien</option>
        </select>
        <button class="btn onlysel" id="onlySel" type="button" aria-pressed="false"><span id="onlySelBox">☐</span> <span data-i18n="onlySel">nur ausgewählte</span> <span id="onlySelN"></span></button>
        <span class="fx"><span id="catCount"></span></span>
      </div>
      <div class="ownbar">
        <b><span class="de">Erworbene Baupläne</span><span class="en">Owned blueprints</span></b>
        <button class="btn" id="ownLog" type="button"></button>
        <details class="ownmore"><summary><span class="de">Mehr</span><span class="en">More</span></summary><div>
          <button class="btn" id="ownDir" type="button">📁 <span class="de">Log-Ordner wählen …</span><span class="en">Choose log folder …</span></button>
          <button class="btn" id="scdlBtn" type="button">📥 <span class="de">SCDL-Datei einlesen …</span><span class="en">Import SCDL file …</span></button>
          <p class="ldstat" id="ownHint" data-i18n="ownHint"></p></div></details>
        <span class="ldstat" id="ownStat" role="status"></span>
        <details class="ownmiss" id="ownMiss" hidden><summary></summary><p></p></details>
      </div>
      <div class="selbar" id="selBar"></div>
      <div class="list" id="list"></div>
    </div>
  </div>

  <footer>
    <p><span class="de">Daten: star-head.de (Baupläne/Rezepte) · Herkunft und Abbau-Orte: Spieldaten von Star Citizen (Aufträge, Bauplan-Pools, Lagerstätten; Game2.dcb und Objektcontainer) · Namen, Kategorien und fehlende Baupläne: Spieldaten. Erworbene Baupläne aus dem eigenen Game.log. Rezepte patch-abhängig.</span><span class="en">Data: star-head.de (blueprints/recipes) · origin and mining places: Star Citizen game data (contracts, blueprint pools, deposits; Game2.dcb and object containers) · names, categories and missing blueprints: game data. Owned blueprints from your own Game.log. Recipes patch-dependent.</span></p>
    <p><span class="de">Bilder: <a href="https://starcitizen.tools/" target="_blank" rel="noopener">Star Citizen Wiki</a> und <a href="https://star-citizen.wiki/" target="_blank" rel="noopener">deutsches Star-Citizen-Wiki</a> (verlinkt, werden beim Ansehen von dort geladen) und eigene Aufnahmen · Spielinhalte © Cloud Imperium Games. Ohne Internet bleiben die Kacheln ohne Bild.</span><span class="en">Images: <a href="https://starcitizen.tools/" target="_blank" rel="noopener">Star Citizen Wiki</a> and the <a href="https://star-citizen.wiki/" target="_blank" rel="noopener">German Star Citizen wiki</a> (linked, loaded from there when viewed) and own captures · game content © Cloud Imperium Games. Offline, tiles show no images.</span></p>
    <p><span id="footStat"></span> · <span class="de">This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved. Alle Angaben ohne Gewähr.</span><span class="en">This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved. No guarantee.</span> · <a href="https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer/blob/main/QUELLEN.md" target="_blank" rel="noopener"><span class="de">alle Quellen</span><span class="en">all sources</span></a></p>
  </footer>
</div>

<input type="file" id="fileScdl" accept=".json" hidden>
<input type="file" id="fileLogs" webkitdirectory hidden>
<input type="file" id="fileState" accept=".json" hidden>
<div class="toast" id="toast"></div>

<script>
const RAW = /*__DATA__*/{};
// English display names of the German category labels (filled in by the build script).
const CAT_EN = /*__CAT_EN__*/{};
// Category or subcategory label in the current language; data values stay German.
const catL = c => LANG==='en' ? (CAT_EN[c]||c) : c;
const DATA_URL='https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/data.json';
let CUR_GEN=RAW.generated||'';
</script>
<script>
"use strict";
/* ---------- i18n ---------- */
const I18N={
  de:{ownAll:'alle',ownYes:'nur erworben',ownNo:'nur nicht erworben',sortName:'Name A–Z',sortMats:'wenigste Materialien',
    mine:'Abbau',mineS:'Schiff',mineR:'ROC',mineH:'Hand',mineGuide:'eigener Guide',mineMore:n=>`+${n} weitere`,mineHint:'Zahl = Anteil der Gesteinsarten am Ort, die das Erz enthalten – keine Fundmenge. Aus den Spieldaten; im Spiel gegenprüfen.',
    src:'Quelle',srcNone:'Quelle unbekannt',qFrom:'ab',qNoMin:'ohne Mindeststufe',qNoOrg:'ohne Organisation',qUnl:'freigeschaltet',qLeft:n=>`noch ≈ ${n} XP`,qCal:'laut letztem Abgleich',qJobs:n=>n===1?'1 Auftrag':`${n} Aufträge`,qPool:n=>`1 von ${n} im Pool`,qChance:p=>`${p} % Bauplan-Chance`,qMore:n=>`+${n} weitere`,qSh:'laut star-head – in den Spieldaten nicht gefunden',qHint:'Ein Auftrag gibt einen Bauplan aus seinem Pool. Ob schon gelernte ausgenommen sind, ist nicht geprüft.',mat:'Material',need:'benötigt',left:'noch',inv:'Inventar',invUse:'Inventar einbeziehen',merkUse:'Fehlendes als Merker',merkTip:'Was noch fehlt, steht im Cockpit unter „Zu erledigen“ und am günstigsten Kaufort im Fracht-Logbuch. Die Merker folgen der Liste von selbst; abgehakte bleiben abgehakt.',invNoQ:n=>`+${n} ohne Qualität`,invTip:'Bestand aus dem Inventar des Handels-Planers bzw. Cockpits (Fracht → Inventar). Ressourcen zählen, wenn ihr Qualitätsband die Mindestqualität erreicht.',allClass:'alle Kategorien',allSub:'alle Unterkategorien',allSize:'alle Größen',allGrade:'alle Grade',allKls:'alle Klassen',
    selEmpty:'Noch keine Baupläne gewählt – im Katalog „+" klicken.',matEmpty:'Wähle Baupläne, um den Materialbedarf zu sehen.',
    owned:'erworben',added:'hinzugefügt',copied:'in Zwischenablage kopiert',have:'Bestand',
    orphan:'nicht im Katalog',orphanWarn:n=>`⚠ ${n} gewählte(r) Bauplan/Baupläne nicht im Katalog – nicht in der Summe enthalten.`,
    scdlOk:n=>`${n} Baupläne aus der SCDL-Datei übernommen.`,
    have1:'habe ich',ownSet:n=>`${n}: als erworben markiert`,ownUnset:n=>`${n}: nicht mehr als erworben markiert`,
    logFirst:'Aus Game.log lesen',logAgain:'Logs neu lesen',logBusy:(i,n)=>`Lese Log ${i} von ${n} …`,logNew:n=>n?`${n} ${n===1?'neuer Bauplan':'neue Baupläne'} gefunden`:'Keine neuen Baupläne',
    logNone:d=>`⚠ Im Ordner „${d}“ liegen keine Logs. Wähl unter „Mehr“ den Ordner StarCitizen oder LIVE.`,logBad:n=>`⚠ ${n} ${n===1?'Log war':'Logs waren'} nicht lesbar`,logErr:e=>`⚠ Logs nicht lesbar (${e}). Wähl den Ordner unter „Mehr“ neu.`,
    logPerm:d=>`⚠ Kein Zugriff auf „${d}“. Klick noch einmal und erlaub den Zugriff im Browser.`,logTest:d=>`⚠ „${d}“ ist ein Testserver. Baupläne von dort zählen nicht für LIVE. Wähl unter „Mehr“ den Ordner StarCitizen oder LIVE.`,
    ldFirst:'Das Spiel schreibt jeden erhaltenen Bauplan ins Log. Wähl einmal den Ordner StarCitizen; gelesen wird nur auf deinem Rechner.',
    ldLog:(n,f,d,t)=>`✓ ${n} erworben · ${f} ${f===1?'Log':'Logs'} aus „${d}“, ${t}`,ldLog0:(f,d)=>`Keine Bauplan-Meldung in ${f} ${f===1?'Log':'Logs'} aus „${d}“. Erkannt werden Logs eines englischen oder deutschen Spiels.`,
    ownMissN:n=>`${n} ${n===1?'erworbener Bauplan fehlt':'erworbene Baupläne fehlen'} im Katalog`,ownHint:'Der Ordner gilt auch für Sitzungen, Inventar und Ruf. Fehlen alte Logs, setz auf der Kachel „habe ich“. Den SCDL brauchst du nicht.',
    whyLog:d=>`aus dem Game.log, ${d}`,whyDef:'hat jeder von Anfang an',whyScdl:'aus der SCDL-Datei',whyMan:'von dir markiert',scdlErr:'Datei nicht lesbar (sc_bp_erledigt.json erwartet).',
    ldOwn:(f,d,n)=>`SCDL-Datei „${f}“ (${d}): ${n}`,ldState:(f,d)=>`✓ Geladen: „${f}“ (${d})`,ldBad:f=>`⚠ „${f}“ nicht lesbar`,
    refOk:'Neuester Stand geladen.',refErr:'GitHub nicht erreichbar – bestehende Daten bleiben.',refSame:'Du hast bereits den neuesten Stand.',stateOk:'Zustand geladen.',stateErr:'Zustand nicht lesbar.',
    results:'Treffer',more:n=>`… ${n} weitere anzeigen`,
    onlySel:'nur ausgewählte',onlySelTip:'Katalog auf die gewählten Baupläne beschränken (andere Filter gelten weiter)',
    onlySelHidden:n=>`Die übrigen Filter blenden ${n} gewählte(n) Bauplan/Baupläne aus.`,resetFilters:'Filter zurücksetzen',msClear:'Auswahl löschen (alle)',searchPh:'Suchen … (Name / Material)',
    imgWiki:'Bild: Star Citizen Wiki (starcitizen.tools) · © CIG',imgWikiDe:'Bild: deutsches Star-Citizen-Wiki (star-citizen.wiki) · © CIG',imgOwn:'Bild: eigene Aufnahme · © CIG'},
  en:{ownAll:'all',ownYes:'owned only',ownNo:'not owned only',sortName:'Name A–Z',sortMats:'fewest materials',
    mine:'Mining',mineS:'ship',mineR:'ROC',mineH:'hand',mineGuide:'own guide',mineMore:n=>`+${n} more`,mineHint:'Number = share of rock types at the place that contain the ore – not a yield. From the game data; verify in game.',
    src:'Source',srcNone:'source unknown',qFrom:'from',qNoMin:'no minimum rank',qNoOrg:'no organisation',qUnl:'unlocked',qLeft:n=>`≈ ${n} XP to go`,qCal:'as of the last alignment',qJobs:n=>n===1?'1 contract':`${n} contracts`,qPool:n=>`1 of ${n} in the pool`,qChance:p=>`${p} % blueprint chance`,qMore:n=>`+${n} more`,qSh:'according to star-head – not found in the game data',qHint:'A contract gives one blueprint from its pool. Whether blueprints you already know are left out is not verified.',mat:'Material',need:'need',left:'left',inv:'Inventory',invUse:'Include inventory',merkUse:'Missing as reminders',merkTip:'What is still missing appears in the cockpit under “To do” and at the cheapest buy place in the cargo ledger. The reminders follow the list by themselves; ticked ones stay ticked.',invNoQ:n=>`+${n} without quality`,invTip:'Stock from the inventory of the trade planner or cockpit (Cargo → Inventory). Resources count when their quality band reaches the minimum quality.',allClass:'all categories',allSub:'all subcategories',allSize:'all sizes',allGrade:'all grades',allKls:'all classes',
    selEmpty:'No blueprints selected yet – click “+” in the catalog.',matEmpty:'Select blueprints to see the material needs.',
    owned:'owned',added:'added',copied:'copied to clipboard',have:'stock',
    orphan:'not in catalog',orphanWarn:n=>`⚠ ${n} selected blueprint(s) not in catalog – excluded from totals.`,
    scdlOk:n=>`${n} blueprints taken from the SCDL file.`,
    have1:'I have it',ownSet:n=>`${n}: marked as owned`,ownUnset:n=>`${n}: no longer marked as owned`,
    logFirst:'Read from Game.log',logAgain:'Read logs again',logBusy:(i,n)=>`Reading log ${i} of ${n} …`,logNew:n=>n?`${n} new ${n===1?'blueprint':'blueprints'} found`:'No new blueprints',
    logNone:d=>`⚠ No logs in the folder “${d}”. Under “More”, choose the folder StarCitizen or LIVE.`,logBad:n=>`⚠ ${n} ${n===1?'log':'logs'} could not be read`,logErr:e=>`⚠ Logs not readable (${e}). Choose the folder again under “More”.`,
    logPerm:d=>`⚠ No access to “${d}”. Click again and allow access in the browser.`,logTest:d=>`⚠ “${d}” is a test server. Its blueprints do not count for LIVE. Under “More”, choose the folder StarCitizen or LIVE.`,
    ldFirst:'The game logs every blueprint you receive. Choose the StarCitizen folder once; it is read only on your computer.',
    ldLog:(n,f,d,t)=>`✓ ${n} owned · ${f} ${f===1?'log':'logs'} from “${d}”, ${t}`,ldLog0:(f,d)=>`No blueprint message in ${f} ${f===1?'log':'logs'} from “${d}”. Logs of an English or German game are recognised.`,
    ownMissN:n=>`${n} owned ${n===1?'blueprint is':'blueprints are'} missing from the catalog`,ownHint:'The folder also serves sessions, inventory and reputation. If old logs are gone, tick “I have it” on the tile. You do not need the SCDL.',
    whyLog:d=>`from Game.log, ${d}`,whyDef:'everyone has it from the start',whyScdl:'from the SCDL file',whyMan:'marked by you',scdlErr:'File not readable (expected sc_bp_erledigt.json).',
    ldOwn:(f,d,n)=>`SCDL file “${f}” (${d}): ${n}`,ldState:(f,d)=>`✓ Loaded: “${f}” (${d})`,ldBad:f=>`⚠ “${f}” not readable`,
    refOk:'Latest build loaded.',refErr:'GitHub unreachable – keeping current data.',refSame:'You already have the latest build.',stateOk:'State loaded.',stateErr:'State not readable.',
    results:'results',more:n=>`… show ${n} more`,
    onlySel:'selected only',onlySelTip:'Limit the catalog to your selected blueprints (other filters still apply)',
    onlySelHidden:n=>`The other filters hide ${n} selected blueprint(s).`,resetFilters:'Reset filters',msClear:'Clear selection (all)',searchPh:'Search … (name / material)',
    imgWiki:'Image: Star Citizen Wiki (starcitizen.tools) · © CIG',imgWikiDe:'Image: German Star Citizen wiki (star-citizen.wiki) · © CIG',imgOwn:'Image: own capture · © CIG'}
};
const LS={merk:'scbp_merk',inv:'scbp_inv',lang:'scbp_lang',theme:'scbp_theme',sel:'scbp_sel',stock:'scbp_stock',owned:'scbp_owned',ownMeta:'scbp_ownmeta',onlySel:'scbp_onlysel'};
const root=document.documentElement;
// Until a language has been chosen, follow the browser: German for German browsers, English for all others.
let LANG=load(LS.lang)||(/^de/i.test(navigator.language||'')?'de':'en'); if(LANG!=='en') LANG='de';
// Look up a UI string (or string function) in the current language.
function t(k){return I18N[LANG][k];}

/* ---------- state ---------- */
let BP=[], CLASS_ORDER=[], SUBS={}, MATS=[], SIZES=[], GRADES=[], KLS=[], QG=[], QMAIN={}, ERZ={};
const MOPEN=new Set();   // materials whose mining places are unfolded (kept while the page is open)
const QOPEN=new Set();   // blueprints whose origin list is unfolded (kept while the page is open)
const GRADE_RANK={A:0,B:1,C:2,D:3};
// Inventory of the trade planner / cockpit (same origin): English name, count in cSCU, quality band, place.
// G3-D1: it counts on top of the stock entered here (switch, on); D2: a band counts when its lower bound reaches the
// minimum quality, entries without a band are shown apart; D4: the places per material. Q≥1 (1371 of the recipe
// lines) means any quality: there every band and entries without a band count; real minimums are Q≥500 (9 lines).
let INVUSE=load(LS.inv)!==false, MERK=load(LS.merk)===true;
// Cheapest buy place per commodity from the trade planner's published data (same origin, also in the cockpit);
// offline or unreachable: reminders go without a place. kp = aUEC per SCU, ko = shop (place), ks = system.
let KAUF=null, KAUFP=null;
function kaufLoad(cb){if(KAUF){cb&&cb(); return;} if(!KAUFP) KAUFP=fetch(location.origin+'/StarCitizen-Handels-Planer/data.json').then(r=>r.ok?r.json():null)
  .then(d=>{KAUF=new Map(); for(const w of (d&&Array.isArray(d.wares)?d.wares:[])) if(w&&w.w&&w.ko&&w.kp>0) KAUF.set(String(w.w).toLowerCase().replace(/[^a-z0-9]/g,''),w);}).catch(()=>{KAUF=new Map();});
  KAUFP.then(()=>cb&&cb());}
const kaufOf=n=>KAUF?KAUF.get(String(n||'').toLowerCase().replace(/[^a-z0-9]/g,''))||null:null;
// G3-D5: missing materials as reminders (only inside the cockpit, where window.SCData keeps them: "To do" and at
// the place in the cargo ledger). They follow the procurement list: new gaps come, covered ones go, ticked ones stay.
function syncMerk(list){if(!window.SCData) return; if(!MERK){SCData.syncAuto('bp',null,[]); return;}
  if(!KAUF){kaufLoad(()=>renderMats()); return;}
  SCData.syncAuto('bp',null,list.map(r=>{const k=kaufOf(r.n); return {key:r.n+'|'+r.mq,
    text:`${r.n}${r.mq>1?` (Q≥${r.mq})`:''}: ${LANG==='de'?'noch':'left'} ${r.left.toLocaleString()} cSCU · ${LANG==='de'?'Bauplan-Planer':'Blueprint planner'}`,
    ...(k?{shop:`${k.ko} (${k.ks})`,price:Math.round(k.kp*r.left/100)}:{})};}));}
const invNorm=s=>String(s||'').toLowerCase().replace(/[^a-z0-9]/g,'');
function invRead(){try{const o=JSON.parse(localStorage.getItem('sc_inventar_v1')||'null'); return o&&Array.isArray(o.items)?o.items:[];}catch(e){return [];}}
// Per row (material, minimum quality): inventory counted, without quality, places. Rows of one material share the
// stock: the highest minimum quality takes the best bands first, so nothing counts twice.
function invAlloc(rows){const out=new Map(); if(!INVUSE) return out; const by={};
  for(const y of invRead()){if(!(y.c>0)) continue; (by[invNorm(y.en)]=by[invNorm(y.en)]||[]).push({c:y.c,lo:y.b?y.b[0]:null,ln:y.ln||''});}
  for(const r of [...rows].sort((a,b)=>b.mq-a.mq)){const pool=by[invNorm(r.n)]; if(!pool) continue; let need=r.q, got=0; const pl={};
    for(const e of pool.filter(e=>e.lo!=null&&(r.mq<=1||e.lo>=r.mq)).sort((a,b)=>b.lo-a.lo).concat(r.mq<=1?pool.filter(e=>e.lo==null):[])){
      if(need<=0) break; const d=Math.min(e.c,need); if(d<=0) continue; e.c-=d; need-=d; got+=d; pl[e.ln]=(pl[e.ln]||0)+d;}
    const noq=r.mq>1?pool.filter(e=>e.lo==null).reduce((a,e)=>a+e.c,0):0;
    out.set(r.n+'|'+r.mq,{got,noq,pl:Object.entries(pl).sort((a,b)=>b[1]-a[1])});}
  return out;}
let SEL=load(LS.sel)||{}, STOCK=load(LS.stock)||{}, OWNED=load(LS.owned)||{}, OWNMETA=load(LS.ownMeta)||null;
let renderCap=150;

/* ---------- helpers ---------- */
// Read a JSON value from localStorage; null if missing, unreadable or storage blocked.
function load(k){try{const v=localStorage.getItem(k);return v?JSON.parse(v):null;}catch(e){return null;}}
// Write a JSON value to localStorage; failures (private mode, quota) are ignored.
function save(k,v){try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}}
// Escape text for use in HTML content and attribute values.
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
// Show a short status message at the bottom of the page for about two seconds.
function toast(m){const el=document.getElementById('toast');el.textContent=m;el.classList.add('show');clearTimeout(el._t);el._t=setTimeout(()=>el.classList.remove('show'),2200);}
// Offer text as a file download via a temporary object URL.
function down(name,text,type){const b=new Blob([text],{type:type||'text/plain'});const u=URL.createObjectURL(b);const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1500);}
// JS twin of clean_source() in the build script (readable contract names); currently not called by the page.
function cleanSrc(s){s=String(s).replace(/~\w+\([^)]*\)/g,'(Ort)').trim();if(/^[a-z0-9_]+$/.test(s)){const m=s.match(/blackbox_recover_title_([a-z]+)_/);if(m)return'Black Box Recovery ('+m[1].toUpperCase()+')';return s.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase());}return s;}
// JS twin of spec_fields() in the build script (size/grade/class from a description); currently not called by the page.
function specOf(desc){desc=String(desc||'').replace(/\\n/g,'\n').replace(/ /g,' ');const g=k=>{const m=desc.match(new RegExp('^'+k+':\\s*(.+?)\\s*$','mi'));return m?m[1].trim():'';};const o={};let s=g('Size').replace(/^s/i,'').trim();if(s)o.sz=s;const gr=g('Grade');if(gr)o.gr=gr;const kl=g('Class');if(kl)o.kl=kl;return o;}

// Load a data set: build the search text per blueprint, work out which ones are owned and derive the filter value lists and status lines.
function ingest(raw){
  QG=raw.qg||[]; QMAIN=raw.qmain||{}; ERZ=raw.erz||{};
  BP=(raw.blueprints||[]).map(b=>{
    const s=(b.name+' '+(b.cls||'')+' '+(b.sub||'')+' '+(CAT_EN[b.cls]||'')+' '+(CAT_EN[b.sub]||'')+' '+(b.sz?'s'+b.sz:'')+' '+(b.gr||'')+' '+(b.kl||'')+' '+b.costs.map(c=>c.n).join(' ')).toLowerCase();
    return Object.assign({},b,{_s:s});
  });
  ownInit(); ownDerive();
  const present=new Set(BP.map(b=>b.cls));
  CLASS_ORDER=(raw.classOrder||[]).filter(c=>present.has(c));
  [...present].forEach(c=>{if(!CLASS_ORDER.includes(c))CLASS_ORDER.push(c);});
  SUBS={};
  for(const b of BP){(SUBS[b.cls]=SUBS[b.cls]||new Set()).add(b.sub);}
  for(const k in SUBS)SUBS[k]=[...SUBS[k]].sort((a,b)=>a.localeCompare(b));
  MATS=[...new Set(BP.flatMap(b=>b.costs.map(c=>c.n)))].sort((a,b)=>a.localeCompare(b));
  SIZES=[...new Set(BP.map(b=>b.sz).filter(Boolean))].sort((a,b)=>(parseInt(a,10)||0)-(parseInt(b,10)||0));
  GRADES=[...new Set(BP.map(b=>b.gr).filter(Boolean))].sort((a,b)=>((GRADE_RANK[a]??9)-(GRADE_RANK[b]??9))||a.localeCompare(b));
  KLS=[...new Set(BP.map(b=>b.kl).filter(Boolean))].sort((a,b)=>a.localeCompare(b));
  document.getElementById('buildStat').textContent=(raw.source||'')+' '+(raw.generated||'');
  footStat();
}
function footStat(){document.getElementById('footStat').textContent=BP.length+' '+(LANG==='de'?'Baupläne':'blueprints')+' · '+MATS.length+' '+(LANG==='de'?'Materialien':'materials');}

/* ---------- filters ---------- */
const qEl=document.getElementById('q'), fClass=document.getElementById('fClass'),
      fSub=document.getElementById('fSub'), fOwned=document.getElementById('fOwned'),
      fSort=document.getElementById('fSort'), listEl=document.getElementById('list'),
      fSize=document.getElementById('fSize'), fGrade=document.getElementById('fGrade'), fKls=document.getElementById('fKls');

/* ---------- Multi-select (details/summary + checkboxes) ----------
   Empty selection = all. Values as a Set in MS[id].sel; changes fire 'mschange' on the element. */
const MS={};
// Turn a <details> element into a multi-select filter; only one panel is open at a time.
function msInit(el,allKey){
  MS[el.id]={el,sel:new Set(),items:[],allKey};
  el.innerHTML='<summary></summary><div class="mspanel" role="group"></div>';
  el.addEventListener('change',e=>{
    const i=e.target; if(!i.matches('input[type=checkbox]')) return;
    const m=MS[el.id]; if(i.checked) m.sel.add(i.value); else m.sel.delete(i.value);
    msLabel(el.id); el.querySelector('.msclear').disabled=!m.sel.size;
    el.dispatchEvent(new Event('mschange'));
  });
  el.addEventListener('click',e=>{
    if(!e.target.closest('.msclear')) return;
    MS[el.id].sel.clear(); msRender(el.id); el.dispatchEvent(new Event('mschange'));
  });
  el.addEventListener('toggle',()=>{if(el.open) Object.values(MS).forEach(m=>{if(m.el!==el) m.el.open=false;});});
}
// Set the options of a multi-select; selected values that no longer exist are dropped.
function msSet(id,items){   // items: [{v,label,grp?}]
  const m=MS[id]; m.items=items; const ok=new Set(items.map(x=>x.v));
  [...m.sel].forEach(v=>{if(!ok.has(v)) m.sel.delete(v);}); msRender(id);
}
// Draw the checkbox list, with group headings when the options span several groups.
function msRender(id){
  const m=MS[id]; let grp=null, html=`<button class="btn msclear" type="button"${m.sel.size?'':' disabled'}>${t('msClear')}</button>`;
  const grouped=new Set(m.items.map(x=>x.grp||'')).size>1;
  for(const x of m.items){
    if(grouped && x.grp!==grp){grp=x.grp; html+=`<div class="grp">${esc(grp)}</div>`;}
    html+=`<label><input type="checkbox" value="${esc(x.v)}"${m.sel.has(x.v)?' checked':''}>${esc(x.label)}</label>`;
  }
  m.el.querySelector('.mspanel').innerHTML=html; msLabel(id);
}
// Update the summary text: placeholder, up to two names, or first name plus count.
function msLabel(id){
  const m=MS[id], n=m.sel.size, lab=v=>(m.items.find(x=>x.v===v)||{label:v}).label;
  const vals=m.items.filter(x=>m.sel.has(x.v)).map(x=>x.v);
  const txt=!n?t(m.allKey):n<=2?vals.map(lab).join(', '):lab(vals[0])+' +'+(n-1);
  const s=m.el.querySelector('summary'); s.textContent=txt; s.title=n?vals.map(lab).join(', '):t(m.allKey);
  m.el.classList.toggle('has',n>0);
}
document.addEventListener('click',e=>{Object.values(MS).forEach(m=>{if(m.el.open&&!m.el.contains(e.target)) m.el.open=false;});});
document.addEventListener('keydown',e=>{if(e.key==='Escape') Object.values(MS).forEach(m=>{if(m.el.open){m.el.open=false;m.el.querySelector('summary').focus();}});});
[[fClass,'allClass'],[fSub,'allSub'],[fSize,'allSize'],[fGrade,'allGrade'],[fKls,'allKls']].forEach(([el,k])=>msInit(el,k));

// Fill the category filter and rebuild the dependent filters.
function buildClassFilter(){
  msSet('fClass',CLASS_ORDER.map(c=>({v:c,label:catL(c)})));
  buildSubFilter();
  buildSpecFilters();
}
// Fill the size, grade and class filters from the current data.
function buildSpecFilters(){
  msSet('fSize',SIZES.map(s=>({v:s,label:'S'+s})));
  msSet('fGrade',GRADES.map(s=>({v:s,label:s})));
  msSet('fKls',KLS.map(s=>({v:s,label:s})));
}
// Fill the subcategory filter with the subcategories of the chosen categories (none chosen: all), grouped by category.
function buildSubFilter(){
  const cl=MS.fClass.sel;
  const items=CLASS_ORDER.filter(c=>!cl.size||cl.has(c)).flatMap(c=>(SUBS[c]||[]).slice().sort((x,y)=>catL(x).localeCompare(catL(y))).map(s=>({v:c+'|'+s,label:catL(s),grp:catL(c)})));
  msSet('fSub',items);
}
const onlySelBtn=document.getElementById('onlySel');
let ONLY_SEL=load(LS.onlySel)===true;
// Number of selected blueprints that exist in the current catalog.
function selCount(){return Object.keys(SEL).filter(n=>BP.some(x=>x.name===n)).length;}
// Sync the selected-only toggle with the selection; switches it off when nothing is selected.
function syncOnlySel(){
  const n=selCount();
  if(!n&&ONLY_SEL){ONLY_SEL=false;save(LS.onlySel,false);}   // no selection, no empty catalog
  onlySelBtn.setAttribute('aria-pressed',ONLY_SEL?'true':'false');
  document.getElementById('onlySelBox').textContent=ONLY_SEL?'☑':'☐';   // second signal besides the colour
  onlySelBtn.disabled=!n;
  onlySelBtn.title=t('onlySelTip');
  document.getElementById('onlySelN').textContent=n?'('+n+')':'';
}
// Clear search and all filters and redraw the catalog.
function resetFilters(){qEl.value='';Object.keys(MS).forEach(id=>MS[id].sel.clear());buildSubFilter();Object.keys(MS).forEach(msRender);fOwned.value='all';renderCap=150;renderList();}
// Apply search and filters to the catalog and sort it.
function filtered(){
  const q=qEl.value.trim().toLowerCase(), ow=fOwned.value,
        cl=MS.fClass.sel, su=MS.fSub.sel, sz=MS.fSize.sel, gr=MS.fGrade.sel, kl=MS.fKls.sel;
  let arr=BP.filter(b=>{
    if(ONLY_SEL && !SEL[b.name]) return false;
    if(q && !b._s.includes(q)) return false;
    if(cl.size && !cl.has(b.cls)) return false;
    if(su.size && !su.has(b.cls+'|'+b.sub)) return false;
    if(sz.size && !sz.has(b.sz)) return false;
    if(gr.size && !gr.has(b.gr)) return false;
    if(kl.size && !kl.has(b.kl)) return false;
    if(ow==='yes' && !OWNED[b.name]) return false;
    if(ow==='no' && OWNED[b.name]) return false;
    return true;
  });
  if(fSort.value==='mats') arr.sort((a,b)=>a.costs.length-b.costs.length||a.name.localeCompare(b.name));
  else arr.sort((a,b)=>a.name.localeCompare(b.name));
  return arr;
}
// Recipe as chips: quantity, material and minimum-quality badge.
function recipeChips(b){
  return b.costs.map(c=>`<span class="chip"><span class="q">${c.q}×</span> ${esc(c.n)}${c.mq>0?`<span class="qbadge">Q≥${c.mq}</span>`:''}</span>`).join('');
}
// Spec line (size, grade, class); empty if the item has none.
function specBadge(b){
  const p=[]; if(b.sz)p.push('S'+b.sz); if(b.gr)p.push(b.gr); if(b.kl)p.push(b.kl);
  return p.length?`<div class="spec">${esc(p.join(' · '))}</div>`:'';
}
// Reputation from the trade planner / cockpit in the same browser: organisation -> {ladder ('' = main) -> {xp, cal}}.
// The cockpit's summary (estimate with the logs) first, else the last alignment of the reputation tab (lower bound).
function rufState(){const out={};
  try{const d=JSON.parse(localStorage.getItem('sc_cockpit_ruf')||'null');
    if(d&&Array.isArray(d.o)) for(const r of d.o){const o=r[0], sc=r[8]||''; (out[o]=out[o]||{})[sc]={xp:(r[5]+r[6])/2,cal:false};}}catch(e){}
  try{const st=JSON.parse(localStorage.getItem('scha_rep_v1')||'null');
    for(const [o,os] of Object.entries((st&&st.orgs)||{})){const last=c=>c&&c.length?c[c.length-1].xp:null;
      const put=(sc,x)=>{if(x==null) return; out[o]=out[o]||{}; if(!out[o][sc]) out[o][sc]={xp:x,cal:true};};
      put('',last(os.cals)); for(const [sc,v] of Object.entries(os.sc||{})) put(sc,last(v&&v.cals));}}catch(e){}
  return out;}
// Status of one origin group against the reputation: [html, order] – unlocked first, then by XP still missing.
function qStatus(g,R){const [org,,min,,,msc]=g; if(min==null) return ['',0];
  const sc=msc&&QMAIN[org]===msc?'':msc, s=R[org]&&(R[org][sc]||(!msc&&R[org]['']));
  if(!s) return ['',1e9+min];
  if(s.xp>=min) return [` <span class="qok">✓ ${t('qUnl')}</span>`,0];
  const left=Math.round(min-s.xp).toLocaleString(LANG==='en'?'en-GB':'de-DE');
  return [` · ${t('qLeft')(left)}${s.cal?` (${t('qCal')})`:''}`,min-s.xp];}
// One origin group as text: organisation · system · minimum rank [status] · contracts · pool.
// Rank names are proper names of the game: always the English original (de only when the game data has none).
function qText(g,st){const [org,sys,min,de,en,,n,ch,titles]=g, rank=en||de;
  const parts=[`<b>${esc(org||t('qNoOrg'))}</b>`]; if(sys) parts.push(esc(sys));
  parts.push(min==null?t('qNoMin'):`${t('qFrom')} ${esc(rank||String(min))}`);
  return parts.join(' · ')+st+` · ${t('qJobs')(titles.length)} · ${t('qPool')(n)}${ch<1?` · ${t('qChance')(Math.round(ch*100))}`:''}`;}
// Source line: origin groups from the game data (B1–B5) in a fold-out; without them the star-head contracts.
function srcLine(b){
  if(b.q&&b.q.length&&QG.length){const R=rufState();
    const gs=b.q.map(i=>QG[i]).filter(Boolean).map(g=>{const s=qStatus(g,R); return {g,st:s[0],o:s[1]};})
      .sort((x,y)=>x.o-y.o||(x.g[2]||0)-(y.g[2]||0));
    if(gs.length){const more=gs.length>1?` <span class="more">${t('qMore')(gs.length-1)}</span>`:'';
      const body=gs.map(x=>`<div class="qg">${qText(x.g,x.st)}<ul>${x.g[8].map(tt=>`<li>${esc(tt)}</li>`).join('')}</ul></div>`).join('');
      return `<details class="srcline" data-q="${esc(b.name)}"${QOPEN.has(b.name)?' open':''}><summary>${t('src')}: ${qText(gs[0].g,gs[0].st)}${more}</summary>${body}<div class="qhint">${t('qHint')}</div></details>`;}}
  if(!b.src||!b.src.length) return `<div class="srcline"><span class="none">✖ ${t('srcNone')}</span></div>`;
  const parts=b.src.slice(0,3).map(s=>esc(s.c)+(s.p<100?` (${s.p}%)`:''));
  return `<div class="srcline">▸ ${t('src')}: ${parts.join(' · ')}${b.src.length>3?` +${b.src.length-3}`:''} <small>(${t('qSh')})</small></div>`;
}
/* Tile image: own image (bilder/<gameId>) or thumbnail from the Star Citizen Wiki (linked).
   Loads only when scrolled into view; if loading fails (offline, image removed), the frame disappears. */
const IMG_SRC={e:'imgOwn',w:'imgWiki',c:'imgWikiDe'};
// Expand the shortened wiki thumbnail from the build script back into a full starcitizen.tools URL.
function imgUrl(s){   // '~a/ab/Datei?q' -> starcitizen.tools-Thumb (160 px); volle URLs bleiben
  if(!s||s[0]!=='~') return s||'';
  const m=/^~([0-9a-f]\/[0-9a-f]{2})\/([^?]+)(\?.*)?$/.exec(s); if(!m) return '';
  return `https://media.starcitizen.tools/thumb/${m[1]}/${m[2]}/160px-${m[2]}.webp${m[3]||''}`;
}
// Tile image markup with source tooltip; lazy-loaded, hidden on load error.
function picHtml(b){
  if(!b.img) return '';
  const tip=t(IMG_SRC[b.imgs]||'imgWiki');
  return `<div class="pic" title="${esc(tip)}"><img src="${esc(imgUrl(b.img))}" alt="${esc(b.name)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.parentNode.classList.add('none')"></div>`;
}
// Draw the catalog tiles up to renderCap, with a show-more button and a hint when filters hide selected items.
function renderList(){
  syncOnlySel(); syncMoreN();
  const arr=filtered();
  document.getElementById('catCount').textContent=arr.length+' '+t('results');
  const slice=arr.slice(0,renderCap);
  let html=slice.map(b=>`
    <div class="bp${SEL[b.name]?' insel':''}${OWNED[b.name]?' own':''}" data-nm="${esc(b.name)}">
      <div class="top">${picHtml(b)}<div class="hd"><span class="nm">${esc(b.name)}</span><span class="badge">${esc(catL(b.sub))}</span>${OWNED[b.name]?`<span class="badge owned" title="${esc(ownWhy(b.name))}">✓ ${t('owned')}</span>`:''}</div></div>
      ${specBadge(b)}
      <div class="recipe">${recipeChips(b)}</div>
      ${srcLine(b)}
      <div class="addbox"><button class="ownbtn" type="button" aria-pressed="${!!OWNED[b.name]}">${OWNED[b.name]?'☑':'☐'} ${t('have1')}</button><span style="flex:1"></span><input type="number" min="1" value="1" aria-label="qty"><button class="addbtn" type="button">+</button></div>
    </div>`).join('');
  if(arr.length>renderCap) html+=`<button class="btn morebtn" id="moreBtn" type="button">${t('more')(arr.length-renderCap)}</button>`;
  // With "selected only": say when the other filters hide selected blueprints
  const hidden=ONLY_SEL?selCount()-arr.length:0;
  if(hidden>0) html=`<div class="empty" style="grid-column:1/-1">${t('onlySelHidden')(hidden)} <button class="btn" id="resetF" type="button">${t('resetFilters')}</button></div>`+html;
  listEl.innerHTML=html||`<div class="empty">—</div>`;
}

/* ---------- selection ---------- */
// Add a quantity of a blueprint to the selection and redraw.
function addSel(name,qty){SEL[name]=(SEL[name]||0)+Math.max(1,qty|0);save(LS.sel,SEL);renderSel();renderMats();renderList();toast(t('added'));}
// Set the quantity of a selected blueprint; 0 or less removes it.
function setSel(name,qty){if(qty<=0)delete SEL[name];else SEL[name]=qty;save(LS.sel,SEL);renderSel();renderMats();renderList();}
// Draw the selection chips; blueprints missing from the catalog are struck through.
function renderSel(){
  if(window.BP_TABS) BP_TABS.count('list',Object.keys(SEL).length);
  const keys=Object.keys(SEL);
  const bar=document.getElementById('selBar');
  if(!keys.length){bar.innerHTML=`<span class="selempty">${t('selEmpty')}</span>`;return;}
  bar.innerHTML=keys.sort((a,b)=>a.localeCompare(b)).map(n=>{
    const miss=!BP.find(x=>x.name===n);
    return `<span class="selchip${miss?' miss':''}" data-nm="${esc(n)}" title="${miss?esc(t('orphan')):''}">
      <button class="st dec" type="button">−</button><b>${SEL[n]}×</b> ${esc(n)}<button class="st inc" type="button">+</button><button class="sx" type="button" title="entfernen">✕</button></span>`;
  }).join('');
}

/* ---------- material aggregation ---------- */
// Sum the materials of all selected blueprints, separately per minimum quality, largest first.
function aggregate(){
  const agg={};
  for(const [nm,cnt] of Object.entries(SEL)){
    const b=BP.find(x=>x.name===nm); if(!b)continue;
    for(const c of b.costs){const k=c.n+'|'+c.mq;(agg[k]=agg[k]||{n:c.n,mq:c.mq,q:0}).q+=c.q*cnt;}
  }
  return Object.values(agg).sort((a,b)=>b.q-a.q||a.n.localeCompare(b.n));
}
// Matching key of a material name (same rule as ore_key in bauplan_planer_bauen.py).
function oreKey(n){return String(n).trim().toLowerCase().replace(/\s*\((ore|raw|r)\)/g,'').replace(/^raw\s+/,'').replace('aluminium','aluminum').trim();}
const SYS_ORDER=['Stanton','Pyro','Nyx'];
// Where a material is mined (E1, 07.12.2026): folded line with the best places, unfolded per mining kind and system.
function mineLine(n){
  const e=ERZ[oreKey(n)]; if(!e) return '';
  const kinds=['S','R','H'].filter(k=>(e.m[k]||[]).length);
  const best=[]; for(const p of kinds.flatMap(k=>e.m[k]).sort((a,b)=>(b[2]??-1)-(a[2]??-1))) if(!best.includes(p[0])) best.push(p[0]);
  const all=new Set(kinds.flatMap(k=>e.m[k].map(p=>p[0])));
  const sum=`⛏ ${t('mine')} (${kinds.map(k=>t('mine'+k)).join(' · ')}): ${best.slice(0,3).map(esc).join(', ')}${all.size>3?' '+t('mineMore')(all.size-3):''}`;
  const pct=w=>`${String(w).replace('.',LANG==='de'?',':'.')} %`;
  const body=kinds.map(k=>{const bySys={}, lp={};
    for(const [pl,sy,w] of e.m[k]){const m=/^(\S+) L(\d)$/.exec(pl);
      if(m&&w!=null){const key=sy+'|'+m[1]+'|'+w; if(!lp[key]){lp[key]=[]; (bySys[sy]=bySys[sy]||[]).push(lp[key]);} lp[key].push(m[2]); lp[key].label=m[1]; lp[key].w=w; continue;}
      (bySys[sy]=bySys[sy]||[]).push(w==null?`${esc(pl)} (${t('mineGuide')})`:`${esc(pl)} ${pct(w)}`);}
    for(const sy in bySys) bySys[sy]=bySys[sy].map(x=>{if(typeof x==='string') return x; const n=x.map(Number).sort();
      const run=n.length>2&&n[n.length-1]-n[0]===n.length-1; return `${esc(x.label)} L${run?n[0]+'–'+n[n.length-1]:n.join('·')} ${pct(x.w)}`;});
    return `<div class="mk"><b>${t('mine'+k)}</b> – ${Object.entries(bySys).sort((a,b)=>SYS_ORDER.indexOf(a[0])-SYS_ORDER.indexOf(b[0])).map(([sy,l])=>`${esc(sy)}: ${l.join(', ')}`).join(' · ')}</div>`;}).join('');
  return `<details class="mine" data-m="${esc(n)}"${MOPEN.has(n)?' open':''}><summary>${sum}</summary>${body}<div class="mhint">${t('mineHint')}</div></details>`;
}
// Draw the procurement table; the remaining column appears only when stock is entered.
function renderMats(){
  const rows=aggregate();
  const miss=Object.keys(SEL).filter(n=>!BP.find(x=>x.name===n));
  const warn=miss.length?`<div class="warnbar">${t('orphanWarn')(miss.length)}</div>`:'';
  document.getElementById('matN').textContent=rows.length?rows.length+' '+t('mat'):'';
  const body=document.getElementById('matBody');
  if(!rows.length){body.innerHTML=warn||`<div class="empty" style="padding:6px 0">${t('matEmpty')}</div>`;syncMerk([]);return;}
  const inv=invAlloc(rows), hasInv=[...inv.values()].some(v=>v.got>0||v.noq>0), hasStock=hasInv||rows.some(r=>(STOCK[r.n]||0)>0);
  const sw=(invRead().length?`<label class="invsw" title="${esc(t('invTip'))}"><input type="checkbox" id="invUse"${INVUSE?' checked':''}> ${t('invUse')}</label>`:'')
    +(window.SCData?`<label class="invsw" title="${esc(t('merkTip'))}"><input type="checkbox" id="merkUse"${MERK?' checked':''}> ☑ ${t('merkUse')}</label>`:'');
  const gaps=[];
  let h='<table class="mat"><thead><tr><th>'+t('mat')+'</th><th style="text-align:right">'+t('need')+'</th>';
  if(hasInv)h+='<th style="text-align:right">'+t('inv')+'</th>';
  if(hasStock)h+='<th style="text-align:right">'+t('left')+'</th>';
  h+='</tr></thead><tbody>';
  for(const r of rows){
    const iv=inv.get(r.n+'|'+r.mq)||{got:0,noq:0,pl:[]}, have=(STOCK[r.n]||0)+iv.got, leftv=Math.max(0,r.q-have);
    const pl=iv.pl.length||iv.noq?`<div class="invpl">${iv.pl.map(([l,n])=>`${esc(l)} ${n.toLocaleString()}`).join(' · ')}${iv.noq?`${iv.pl.length?' · ':''}<span class="invnq">${t('invNoQ')(iv.noq.toLocaleString())}</span>`:''}</div>`:'';
    h+=`<tr><td>${esc(r.n)}${r.mq>0?`<span class="qbadge">Q≥${r.mq}</span>`:''}${pl}${mineLine(r.n)}</td><td class="num">${r.q.toLocaleString()}</td>`;
    if(hasInv)h+=`<td class="num">${iv.got?iv.got.toLocaleString():'–'}</td>`;
    if(hasStock)h+=`<td class="num ${leftv>0?'need':'done'}">${leftv>0?leftv.toLocaleString():'✓'}</td>`;
    h+='</tr>'; if(leftv>0) gaps.push({n:r.n,mq:r.mq,left:leftv});
  }
  body.innerHTML=warn+sw+h+'</tbody></table>'; syncMerk(gaps);
}
// Draw the stock inputs for all materials; materials needed by the selection are highlighted.
function renderRes(){
  document.getElementById('resN').textContent=MATS.length;
  const need=new Set(aggregate().map(r=>r.n));
  document.getElementById('resGrid').innerHTML=MATS.map(m=>
    `<label class="${need.has(m)?'hot':''}" title="${esc(m)}">${esc(m)}</label><input type="number" min="0" data-mat="${esc(m)}" value="${STOCK[m]||''}" placeholder="0">`).join('');
}

/* ---------- export ---------- */
// Procurement list as plain text (blueprints, then materials with stock and remainder).
function exportText(){
  const rows=aggregate(), d=new Date().toISOString().slice(0,10);
  let s=`SC Beschaffungsliste — ${d}\n\n`+(LANG==='de'?'Baupläne:':'Blueprints:')+'\n';
  for(const [n,c] of Object.entries(SEL).sort((a,b)=>a[0].localeCompare(b[0]))) s+=`  ${c}× ${n}\n`;
  s+='\n'+(LANG==='de'?'Materialien:':'Materials:')+'\n';
  const inv=invAlloc(rows);
  for(const r of rows){const have=(STOCK[r.n]||0)+((inv.get(r.n+'|'+r.mq)||{}).got||0),leftv=Math.max(0,r.q-have);
    s+=`  ${r.q}× ${r.n}${r.mq>0?` (Q≥${r.mq})`:''}${have?`  [${t('have')} ${have} → ${t('left')} ${leftv}]`:''}\n`;}
  return s;
}
// Material totals as CSV (material, minimum quality, need, stock, remainder).
function exportCsv(){
  let s='Material,MinQuality,Need,Stock,Left\n';
  const rows=aggregate(), inv=invAlloc(rows);
  for(const r of rows){const have=(STOCK[r.n]||0)+((inv.get(r.n+'|'+r.mq)||{}).got||0),leftv=Math.max(0,r.q-have);
    s+=`"${r.n}",${r.mq},${r.q},${have},${leftv}\n`;}
  return s;
}

/* ---------- owned blueprints: game log, by hand, SCDL file ---------- */
// OWNMETA keeps where ownership comes from; OWNED (catalog name -> 1) is derived from it, so a name the catalog
// learns later counts without reading again:
//   log  {name as the game wrote it: first time}   man {catalog name: true|false, wins over the rest}
//   scdl {name in the SCDL file: 1}                file/ts: that file   logT/logN/logDir: last read of the logs
function ownInit(){const m=OWNMETA;
  if(m&&m.v===2) return;
  // Up to 1.14.1 only the SCDL import (or a saved state) filled the list.
  const scdl={}; if(m){const def=new Set(BP.filter(b=>b.def).map(b=>b.name)); for(const n in OWNED) if(!def.has(n)) scdl[n]=1; for(const n of m.unmatched||[]) scdl[n]=1;}
  OWNMETA={v:2,log:{},man:{},scdl,file:m&&m.file||'',ts:m&&m.ts||''};}
// Same key for the catalog and the log. The German translation adds to names: "WEB (Civ/1/C)",
// "… (30 Schuss)", once "Defiant (S0 B Industrial)".
const bpKey=n=>String(n).replace(/\s*\((?:[^()\/]*\/\d+\/[^()]*|S\d+ [A-D] \w+)\)\s*$/,'').replace(/\((\d+) Schuss\)/,'($1 cap)').replace(/\s+/g,' ').trim().toLowerCase();
let OWNWHY={}, OWNMISS=[];   // catalog name -> source for the badge; names of the log or SCDL file the catalog lacks
function ownDerive(){const names=new Map(BP.map(b=>[bpKey(b.name),b.name])), miss=new Map(); OWNED={}; OWNWHY={};
  BP.forEach(b=>{if(b.def){OWNED[b.name]=1; OWNWHY[b.name]={k:'def'};}});
  const put=(n,why)=>{const real=names.get(bpKey(n)); if(real){OWNED[real]=1; OWNWHY[real]=why;} else miss.set(bpKey(n),n);};
  for(const n in OWNMETA.scdl) put(n,{k:'scdl'});
  for(const n in OWNMETA.log) put(n,{k:'log',t:OWNMETA.log[n]});
  for(const n in OWNMETA.man){if(OWNMETA.man[n]){OWNED[n]=1; OWNWHY[n]={k:'man'};} else {delete OWNED[n]; delete OWNWHY[n];}}
  OWNMISS=[...miss.values()].sort((a,b)=>a.localeCompare(b));}
function ownSave(){ownDerive(); save(LS.owned,OWNED); save(LS.ownMeta,OWNMETA); renderList(); renderLd();}
// Tile button: the player's own word wins over log and file; back to what those say removes it again.
function ownToggle(n){const want=!OWNED[n]; delete OWNMETA.man[n]; ownDerive(); if(!!OWNED[n]!==want) OWNMETA.man[n]=want; ownSave(); toast(t(want?'ownSet':'ownUnset')(n));}
// Import owned blueprints from the SCDL export sc_bp_erledigt.json (list or {blueprints}); entries with
// isDone false are skipped. A new file replaces the one before; log finds and own ticks stay.
function importScdl(obj,file){
  const list=Array.isArray(obj)?obj:(obj&&obj.blueprints);
  if(!Array.isArray(list)) throw new Error('bad');
  const scdl={};
  for(const e of list){
    if(e&&typeof e==='object'&&e.isDone===false)continue;
    const key=(typeof e==='string'?e:(e&&(e.key||e.name)||'')).trim();
    if(key) scdl[key]=1;
  }
  Object.assign(OWNMETA,{scdl,file:file||'',ts:new Date().toISOString()});
  delete LDERR.own; ownSave();
  toast(t('scdlOk')(Object.keys(scdl).length));
}

/* Reading the logs. The game writes: <time> … "Received Blueprint: <name>: " [67]. The remembered folder is the one
   of the trade planner and the cockpit (same origin, database scha_sessions), so it is chosen only once. */
const BPMARK=['Received Blueprint: ','Bauplan erhalten: '], GAMELOG=/^Game ?\(\d+\)\.log$|^Game\.log$/i, TESTDIR=/^(E?PTU|TECH-?PREVIEW)$/i;
const DIR_OK=typeof window.showDirectoryPicker==='function', SEENKEY='scbp_logscan';
let LOGDIR=null, LOGPERM=false, LOGBUSY=false, LOGMSG='', LOGCUR='';
function bpFind(text,out){let n=0;
  for(const mark of BPMARK) for(let i=text.indexOf(mark);i>=0;i=text.indexOf(mark,i+mark.length)){
    const from=i+mark.length, end=text.indexOf(': " [',from), nl=text.indexOf('\n',from); if(end<0||(nl>=0&&end>nl)||text[i-1]!=='"') continue;
    const name=text.slice(from,end).trim(), ls=text.lastIndexOf('\n',i)+1, m=/^<(\d{4}-\d\d-\d\dT[\d:.]+Z)>/.exec(text.slice(ls,ls+40));
    if(!name) continue; const tm=m?m[1]:''; if(!(name in out)){out[name]=tm; n++;} else if(tm&&(!out[name]||tm<out[name])) out[name]=tm;}
  return n;}
function ldb(){return new Promise((res,rej)=>{const r=indexedDB.open('scha_sessions',1); r.onupgradeneeded=()=>r.result.createObjectStore('h'); r.onsuccess=()=>res(r.result); r.onerror=()=>rej(r.error);});}
async function ldbGet(){try{const db=await ldb(); return await new Promise(res=>{const r=db.transaction('h').objectStore('h').get('dir'); r.onsuccess=()=>res(r.result||null); r.onerror=()=>res(null);});}catch(e){return null;}}
async function ldbSet(v){try{const db=await ldb(); await new Promise(res=>{const tx=db.transaction('h','readwrite'); tx.objectStore('h').put(v,'dir'); tx.oncomplete=res; tx.onerror=res;});}catch(e){}}
// Where the logs are: the chosen folder itself or LIVE below it. Test servers (PTU) have blueprints of their own.
async function liveDir(d){
  try{for await (const [n,h] of d.entries()) if((h.kind==='file'&&GAMELOG.test(n))||(h.kind==='directory'&&n==='logbackups')) return d;}catch(e){}
  try{return await d.getDirectoryHandle('LIVE');}catch(e){return d;}}
// [{name, cur, get()}] of a folder; get() gives the file only when needed (hundreds of backups).
async function logsOfDir(d){const out=[];
  for await (const [n,h] of d.entries()) if(h.kind==='file'&&GAMELOG.test(n)) out.push({name:n,cur:true,get:()=>h.getFile()});
  try{const b=await d.getDirectoryHandle('logbackups'); for await (const [n,h] of b.entries()) if(h.kind==='file'&&n.endsWith('.log')) out.push({name:n,cur:false,get:()=>h.getFile()});}catch(e){}
  return out;}
// The same from a folder upload (browsers without a folder picker, e.g. Firefox).
function logsOfList(list){const out=[];
  for(const f of list){const p=(f.webkitRelativePath||f.name).split('/'), n=p.pop(), bak=p[p.length-1]==='logbackups', dir=bak?p.slice(0,-1):p;
    if(dir.length>2||(dir.length===2&&dir[1]!=='LIVE')) continue;
    if(bak?n.endsWith('.log'):GAMELOG.test(n)) out.push({name:n,cur:!bak,get:async()=>f});}
  return out;}
// Chrome refuses to read a file that changed after getFile() (the running game writes Game.log): take it afresh.
async function logRead(x){for(let k=0;;k++){try{return await (await x.get()).text();}catch(e){if(k>=3) throw e; await new Promise(r=>setTimeout(r,200));}}}
// A click reads every log (a loaded state or backup may know less than this browser has read); quiet, in the
// background, reads only new backups and the current Game.log and shows no toast for "nothing new".
async function ownScan(logs,dir,quiet){
  let seen=new Set(load(SEENKEY)||[]); const todo=quiet?logs.filter(x=>x.cur||!seen.has(x.name)):logs, before=Object.keys(OWNMETA.log).length; let bad=0, i=0, last=0;
  const keep=()=>{save(SEENKEY,[...seen]); save(LS.ownMeta,OWNMETA);};
  if(!logs.length){LOGMSG=t('logNone')(dir); renderLd(); return;}
  for(const x of todo){i++;
    if(Date.now()-last>150){last=Date.now(); if(!quiet||todo.length>5){LOGMSG=t('logBusy')(i,todo.length); renderLd();} await new Promise(r=>setTimeout(r,0));}
    try{bpFind(await logRead(x),OWNMETA.log); if(!x.cur) seen.add(x.name);}catch(e){bad++;}
    if(i%50===0) keep();}
  // Forget names of backups that are gone, so the list does not grow for ever.
  const there=new Set(logs.map(x=>x.name)); seen=new Set([...seen].filter(n=>there.has(n)));
  const all=Object.keys(OWNMETA.log).length, neu=all-before;
  Object.assign(OWNMETA,{logT:new Date().toISOString(),logN:logs.length,logDir:dir}); LOGMSG=bad?t('logBad')(bad):''; keep();
  if(neu||!quiet) ownSave(); else renderLd();
  if(neu||!quiet) toast(t('logNew')(neu));}
async function ownRun(job){if(LOGBUSY) return; LOGBUSY=true; renderLd(); try{await job();}catch(e){LOGMSG=t('logErr')(e&&e.name||'Error');} finally{LOGBUSY=false; renderLd();}}
async function scanDir(quiet){const d=await liveDir(LOGDIR);
  if(TESTDIR.test(d.name)){LOGMSG=t('logTest')(d.name); return;}
  const logs=await logsOfDir(d);
  if(quiet){ // only when the current log grew or a new backup came
    const sig=[]; for(const x of logs) if(x.cur){const f=await x.get(); sig.push(f.name+f.size+'|'+f.lastModified);} sig.push(logs.length); const s=sig.join(';'); if(s===LOGCUR) return; LOGCUR=s;}
  await ownScan(logs,d===LOGDIR?d.name:LOGDIR.name+'\\'+d.name,quiet);}
// Main button: the remembered folder, else let the player choose one.
async function ownFromLogs(){
  if(!DIR_OK){document.getElementById('fileLogs').click(); return;}
  if(!LOGDIR) LOGDIR=await ldbGet();
  if(!LOGDIR) return ownPick();
  try{LOGPERM=(await LOGDIR.requestPermission({mode:'read'}))==='granted';}catch(e){LOGPERM=false;}
  if(!LOGPERM){LOGMSG=t('logPerm')(LOGDIR.name); renderLd(); return;}
  ownRun(()=>scanDir(false));}
async function ownPick(){
  if(!DIR_OK){document.getElementById('fileLogs').click(); return;}
  let d; try{d=await window.showDirectoryPicker({id:'sc-logs',mode:'read'});}catch(e){return;}
  LOGDIR=d; LOGPERM=true; LOGCUR=''; await ldbSet(d); ownRun(()=>scanDir(false));}
// New blueprints while playing: look again when the page is visible, once the logs have been read on a click.
async function ownAuto(){if(LOGBUSY||document.hidden||!OWNMETA.logT||!DIR_OK) return;
  if(!LOGDIR) LOGDIR=await ldbGet(); if(!LOGDIR) return;
  try{LOGPERM=(await LOGDIR.queryPermission({mode:'read'}))==='granted';}catch(e){LOGPERM=false;}
  if(LOGPERM&&!LOGBUSY){LOGBUSY=true; try{await scanDir(true);}catch(e){} finally{LOGBUSY=false; renderLd();}}}
// Lasting lines next to the controls: which file was loaded, and when (browsers give no full path).
const LDKEY='scbp_laststate';
function fmtD(s){const d=new Date(s);return isNaN(d)?'':d.toLocaleString(LANG==='en'?'en-GB':'de-DE',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});}
// Source of an owned mark, as tooltip of the badge.
function ownWhy(n){const w=OWNWHY[n]; return !w?'':w.k==='log'?t('whyLog')(fmtD(w.t)):t({def:'whyDef',scdl:'whyScdl',man:'whyMan'}[w.k]);}
// A failed load stays visible at its control until a file there loads fine.
const LDERR={};
function renderLd(err){if(err) Object.assign(LDERR,err); const o=document.getElementById('ownStat'),s=document.getElementById('stateStat'),ls=load(LDKEY);
  const nl=Object.keys(OWNMETA.log).length, n=Object.keys(OWNED).length, parts=[];
  if(LDERR.own) parts.push(t('ldBad')(LDERR.own));
  if(LOGMSG) parts.push(LOGMSG);
  if(!LOGBUSY){if(OWNMETA.logT) parts.push(nl?t('ldLog')(n,OWNMETA.logN,OWNMETA.logDir,fmtD(OWNMETA.logT)):t('ldLog0')(OWNMETA.logN,OWNMETA.logDir));
    if(OWNMETA.file) parts.push(t('ldOwn')(OWNMETA.file,fmtD(OWNMETA.ts),Object.keys(OWNMETA.scdl).length));
    if(!parts.length) parts.push(t('ldFirst'));}
  o.textContent=parts.join(' · ');
  const lb=document.getElementById('ownLog'); lb.textContent=(OWNMETA.logT?'🔄 ':'📜 ')+t(OWNMETA.logT?'logAgain':'logFirst'); lb.disabled=LOGBUSY; lb.classList.toggle('pri',!OWNMETA.logT);
  document.getElementById('ownDir').disabled=LOGBUSY;
  const ms=document.getElementById('ownMiss'); ms.hidden=!OWNMISS.length; ms.querySelector('summary').textContent=t('ownMissN')(OWNMISS.length); ms.querySelector('p').textContent=OWNMISS.join(' · ');
  s.textContent=LDERR.state?t('ldBad')(LDERR.state):ls&&ls.f?t('ldState')(ls.f,fmtD(ls.t)):'';}

/* ---------- refresh ---------- */
// Refresh button: replace the embedded data with the latest published data.json.
async function refresh(){
  // Loads the data set last built on GitHub (daily). No direct access to
  // star-head from the browser any more - this spares the community API.
  const btn=document.getElementById('refreshBtn'); if(btn.dataset.busy)return;
  btn.dataset.busy='1'; btn.disabled=true;
  try{
    const r=await fetch(DATA_URL,{cache:'no-store'}); if(!r.ok)throw new Error('HTTP '+r.status);
    const raw=await r.json();
    if(!raw||!Array.isArray(raw.blueprints)||!raw.blueprints.length)throw new Error('leer');
    if(raw.generated&&raw.generated===CUR_GEN){toast(t('refSame'));return;}
    CUR_GEN=raw.generated||'';
    ingest(Object.assign({},raw,{source:'GitHub'}));
    buildClassFilter();renderRes();renderList();renderSel();renderMats();
    toast(t('refOk'));
  }catch(e){toast(t('refErr'));}
  finally{btn.dataset.busy='';btn.disabled=false;}
}

/* ---------- events ---------- */
let qt=null;
qEl.addEventListener('input',()=>{clearTimeout(qt);qt=setTimeout(()=>{renderCap=150;renderList();},130);});
fClass.addEventListener('mschange',()=>{buildSubFilter();renderCap=150;renderList();});
[fSub,fSize,fGrade,fKls].forEach(el=>el.addEventListener('mschange',()=>{renderCap=150;renderList();}));
[fOwned,fSort].forEach(el=>el.addEventListener('change',()=>{renderCap=150;renderList();}));
document.getElementById('fMoreBtn').addEventListener('click',e=>{const f=e.currentTarget.closest('.filters');const on=f.classList.toggle('showmore');e.currentTarget.setAttribute('aria-expanded',on?'true':'false');});
// Show how many of the filters behind More filters are active (narrow screens).
function syncMoreN(){const n=['fSize','fGrade','fKls'].reduce((a,k)=>a+(MS[k]&&MS[k].sel.size?1:0),0)+(fOwned.value!=='all'?1:0);document.getElementById('fMoreN').textContent=n?'('+n+')':'';}
onlySelBtn.addEventListener('click',()=>{ONLY_SEL=!ONLY_SEL;save(LS.onlySel,ONLY_SEL);renderCap=150;renderList();});
listEl.addEventListener('click',e=>{if(e.target.closest('#resetF'))resetFilters();});
listEl.addEventListener('toggle',e=>{const d=e.target; if(d.dataset&&d.dataset.q!=null){if(d.open) QOPEN.add(d.dataset.q); else QOPEN.delete(d.dataset.q);}},true);
document.getElementById('matBody').addEventListener('toggle',e=>{const d=e.target; if(d.dataset&&d.dataset.m!=null){if(d.open) MOPEN.add(d.dataset.m); else MOPEN.delete(d.dataset.m);}},true);
listEl.addEventListener('click',e=>{
  if(e.target.id==='moreBtn'){renderCap+=200;renderList();return;}
  const ob=e.target.closest('.ownbtn'); if(ob){const n=ob.closest('.bp').dataset.nm; ownToggle(n); const again=[...listEl.querySelectorAll('.bp')].find(x=>x.dataset.nm===n); if(again) again.querySelector('.ownbtn').focus({preventScroll:true}); return;}
  const add=e.target.closest('.addbtn'); if(add){const row=add.closest('.bp');addSel(row.dataset.nm,parseInt(row.querySelector('input').value,10)||1);}
});
document.getElementById('selBar').addEventListener('click',e=>{
  const chip=e.target.closest('.selchip'); if(!chip)return; const nm=chip.dataset.nm;
  if(e.target.classList.contains('inc'))setSel(nm,(SEL[nm]||0)+1);
  else if(e.target.classList.contains('dec'))setSel(nm,(SEL[nm]||0)-1);
  else if(e.target.classList.contains('sx'))setSel(nm,0);
});
document.getElementById('resGrid').addEventListener('input',e=>{
  const m=e.target.dataset.mat; if(!m)return; const v=parseInt(e.target.value,10)||0;
  if(v>0)STOCK[m]=v;else delete STOCK[m]; save(LS.stock,STOCK);renderMats();
});
// Inventory switch and live updates (other tab: storage event; inside the cockpit: sc:inventar).
document.addEventListener('change',e=>{if(e.target&&e.target.id==='invUse'){INVUSE=e.target.checked;save(LS.inv,INVUSE);renderMats();}
  if(e.target&&e.target.id==='merkUse'){MERK=e.target.checked;save(LS.merk,MERK);renderMats();}});
window.addEventListener('storage',e=>{if(e.key==='sc_inventar_v1')renderMats();});
window.addEventListener('sc:inventar',()=>renderMats());
document.getElementById('resClear').addEventListener('click',()=>{STOCK={};save(LS.stock,STOCK);renderRes();renderMats();});
document.getElementById('copyBtn').addEventListener('click',()=>{const s=exportText();navigator.clipboard?.writeText(s).then(()=>toast(t('copied')),()=>down('SC_Beschaffungsliste.txt',s));});
document.getElementById('txtBtn').addEventListener('click',()=>down('SC_Beschaffungsliste.txt',exportText()));
document.getElementById('csvBtn').addEventListener('click',()=>down('SC_Beschaffungsliste.csv',exportCsv(),'text/csv'));
document.getElementById('stateBtn').addEventListener('click',()=>down('SC_Bauplan_Zustand.json',JSON.stringify({schema:'scbp1',sel:SEL,stock:STOCK,owned:OWNED,ownMeta:OWNMETA},null,1),'application/json'));
document.getElementById('loadStateBtn').addEventListener('click',()=>document.getElementById('fileState').click());
document.getElementById('scdlBtn').addEventListener('click',()=>document.getElementById('fileScdl').click());
document.getElementById('ownLog').addEventListener('click',ownFromLogs);
document.getElementById('ownDir').addEventListener('click',ownPick);
document.getElementById('fileLogs').addEventListener('change',e=>{const l=[...e.target.files]; e.target.value=''; if(!l.length) return; const dir=(l[0].webkitRelativePath||'').split('/')[0];
  if(TESTDIR.test(dir)){LOGMSG=t('logTest')(dir); renderLd(); return;} ownRun(()=>ownScan(logsOfList(l),dir,false));});
window.addEventListener('focus',ownAuto); setInterval(ownAuto,60000);
document.getElementById('refreshBtn').addEventListener('click',refresh);
document.getElementById('fileScdl').addEventListener('change',e=>{const f=e.target.files[0];if(!f)return;const rd=new FileReader();rd.onload=()=>{try{importScdl(JSON.parse(rd.result),f.name);}catch(err){toast(t('scdlErr'));renderLd({own:f.name});}};rd.readAsText(f);e.target.value='';});
document.getElementById('fileState').addEventListener('change',e=>{const f=e.target.files[0];if(!f)return;const rd=new FileReader();rd.onload=()=>{try{const o=JSON.parse(rd.result);SEL=o.sel||{};STOCK=o.stock||{};if(o.owned){OWNED=o.owned;OWNMETA=o.ownMeta||{};ownInit();ownDerive();}save(LS.sel,SEL);save(LS.stock,STOCK);save(LS.owned,OWNED);save(LS.ownMeta,OWNMETA);renderRes();renderList();renderSel();renderMats();save(LDKEY,{f:f.name,t:new Date().toISOString()});delete LDERR.state;renderLd();toast(t('stateOk'));}catch(err){toast(t('stateErr'));renderLd({state:f.name});}};rd.readAsText(f);e.target.value='';});

document.getElementById('langBtn').addEventListener('click',e=>{
  const lb=e.target.closest('[data-lang]'); if(!lb||lb.dataset.lang===LANG) return;
  LANG=lb.dataset.lang; save(LS.lang,LANG);
  root.setAttribute('data-lang',LANG); root.setAttribute('lang',LANG);
  applyI18n();footStat();buildClassFilter();renderRes();renderList();renderSel();renderMats();renderLd();
});
document.getElementById('themeBtn').addEventListener('click',()=>{
  const next=root.getAttribute('data-theme')==='dark'?'light':'dark';
  root.setAttribute('data-theme',next);save(LS.theme,next);
});
// Translate all elements marked with data-i18n.
function applyI18n(){document.querySelectorAll('[data-i18n]').forEach(el=>{el.textContent=t(el.dataset.i18n);});document.querySelectorAll('[data-i18n-ph]').forEach(el=>{el.placeholder=t(el.dataset.i18nPh);});}

/* ---------- Tabs on narrow screens (catalog first) ---------- */
window.BP_TABS=scPanels(document.getElementById('bpTabs'),[
  {key:'kat',label:'<span class="de">Katalog</span><span class="en">Catalog</span>',els:[document.getElementById('cardCat')]},
  {key:'list',label:'<span class="de">Beschaffung</span><span class="en">Procurement</span>',els:[document.getElementById('cardList')]},
  {key:'res',label:'<span class="de">Bestand</span><span class="en">Stock</span>',els:[document.getElementById('cardRes')]}],'kat');
/* ---------- init ---------- */
(function init(){
  const th=load(LS.theme); if(th)root.setAttribute('data-theme',th);
  root.setAttribute('data-lang',LANG); root.setAttribute('lang',LANG);
  ingest(RAW);
  applyI18n();buildClassFilter();renderRes();renderList();renderSel();renderMats();renderLd(); ownAuto();
})();
/*FH_JS*/
</script>
<!--FH_DIALOG-->
</body>
</html>
"""

if __name__ == "__main__":
    raise SystemExit(main())
