# =============================================================================
# Autor:          Robert Seebauer
# Repository:     https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer
# KI-Unterstützung: Erstellt mit Unterstützung von Claude (Anthropic)
# Erstellt:       20.12.2026
# Lizenz:         BSD-3-Clause (siehe LICENSE)
#
# Fachliche Funktion:
#   Seite „SC Blueprint Tracker“ (Konzept Blueprint Tracker, Schritt 2,
#   Entscheidungen T1–T6 = A vom 20.12.2026): welche Mission welchen Bauplan
#   gibt. Zwei Ansichten:
#     Baupläne   nach Art → Unterart gegliedert, durchsuchbar; je Bauplan die
#                Missionen aus den Spieldaten mit Rang und Ruf-Stand
#     Missionen  je Mission die Baupläne, die sie geben kann, und wie viele
#                davon schon erworben sind; sortierbar nach „meiste fehlende“
#     Merkliste  (Schritt 3) Wunsch-Baupläne und gemerkte Missionen; abgehakt
#                aus dem Game.log über die Auftrags-Kennung (contractDefinitionId
#                in den Zielmarken, Ergebnis aus <EndMission> CompletionType),
#                gezählt ab dem Merken; von Hand korrigierbar
#   Missionstext und Ort (1.22.0, 20.12.2026): „📄 Missionstext“ an jeder Mission
#   öffnet ein Fenster mit der Beschreibung (englisches Original gepackt in der
#   Seite; deutsch aus der Sprachdatei des Spielers, gewählt hier oder im
#   Ruf-Reiter des Handels-Planers, IndexedDB scbt_texts / scha_rep_texts).
#   „📍 Angebot in“ = Angebotsorte aus den Spieldaten (orte, Feld 9 der Mission);
#   fehlt das System einer Mission, kommt es von dort (Feld 1 bleibt der Schlüssel).
#   Daten: data.json des Planers (Baupläne, Arten) und bauplan_quellen.json
#   (mis, pools). Erworbene Baupläne (scbp_owned) und Ruf (sc_cockpit_ruf,
#   scha_rep_v1) liest die Seite aus dem Browserspeicher, wie der Planer.
#   Die Seite wird von bauplan_planer_bauen.py mitgebaut (SC_Blueprint_Tracker.html,
#   auf Pages als tracker.html).
# =============================================================================
"""Page of the SC Blueprint Tracker: which mission gives which blueprint."""
from __future__ import annotations

import base64
import json
import zlib
from pathlib import Path


def tracker_data(data: dict, quellen: Path) -> dict:
    """Reduce the planner's data set and the missions of the game data to what the tracker page needs.

    Args:
        data: Data set of the planner (``build_data()``), blueprints still with ``gid``.
        quellen: Path of ``bauplan_quellen.json``.

    Returns:
        ``{"B", "P", "M", "L", "TX", "TXS", "qmain", "stand", "classOrder", "generated"}``: blueprints as
        ``[name, class, subclass, granted by default, size, grade]``, pools as lists of blueprint indices,
        missions as in ``mis`` (pool indices into ``P``), the ladder the mobiGlas shows per
        organisation, and the stand of the game data. ``L`` are the places where the game offers a
        mission ``[systems, short name, [all places]]`` (index in field 9 of a mission), ``TX`` the English mission texts
        (field 10 holds their keys) as base64 of a zlib stream, ``TXS`` their source. Without the file
        the lists are empty.
    """
    bps = data["blueprints"]
    out = {"B": [[b["name"], b["cls"], b["sub"], b.get("def", 0), b.get("sz", ""), b.get("gr", "")] for b in bps],
           "P": [], "M": [], "L": [], "TX": "", "TXS": "",
           "qmain": data.get("qmain", {}), "stand": "", "classOrder": data.get("classOrder", []),
           "generated": data.get("generated", "")}
    if not quellen.exists():
        return out
    q = json.loads(quellen.read_text(encoding="utf-8"))
    index = {b["gid"]: i for i, b in enumerate(bps) if b.get("gid")}
    out["P"] = [[index[g] for g in gids if g in index] for _name, gids in q.get("pools", [])]
    out["M"] = [m for m in q.get("mis", []) if any(out["P"][pi] for pi, _ch in m[7])]
    out["stand"] = q.get("stand", "")
    out["L"] = q.get("orte", [])
    used = {k for m in out["M"] for k in (m[10] if len(m) > 10 else [])}
    texts = {k: v for k, v in q.get("texte", {}).items() if k in used}
    if texts:
        raw = json.dumps(texts, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        out["TX"] = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
        out["TXS"] = q.get("quelle", "").split(" (")[0].replace("Spieldaten", "").strip()
    return out


def tracker_html(template_filled: str, tdata: dict, cat_en: dict) -> str:
    """Insert the data into the filled page template.

    Args:
        template_filled: ``TEMPLATE`` with the shared header parts filled in.
        tdata: Result of ``tracker_data``.
        cat_en: English names of the German category labels.

    Returns:
        The finished page.
    """
    payload = json.dumps(tdata, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (template_filled.replace("/*__DATA__*/{}", payload)
            .replace("/*__CAT_EN__*/{}", json.dumps(cat_en, ensure_ascii=False)))


TEMPLATE = r"""<!DOCTYPE html>
<!-- SC Blueprint Tracker - generated by bauplan_planer_bauen.py (tracker_seite.py), do not edit by hand. -->
<html lang="de" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SC Blueprint Tracker</title>
<meta name="description" content="Welche Mission gibt welchen Star-Citizen-Bauplan? Alle Baupläne nach Art, mit den Missionen aus den Spieldaten.">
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
  .btn{font-family:var(--disp);font-weight:600;font-size:13px;letter-spacing:.04em;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px 13px;min-height:36px;cursor:pointer;transition:.15s}
  .btn:hover{border-color:var(--accent);color:var(--accent)}
  .card{background:var(--panel);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow);margin-top:14px}
  input[type=search],select{font-family:var(--body);font-size:15px;background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:8px 10px;min-height:40px}
  select{cursor:pointer}
  /* Multi-select filter: looks like a select, opens a checkbox list (as in the planner) */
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
  .mspanel .msclear{width:100%;margin:0 0 4px;min-height:34px}
  .mspanel .msclear:disabled{opacity:.45;cursor:default}

  /* view switch */
  .views{display:flex;gap:0;margin:14px 0 0;border:1px solid var(--line);border-radius:10px;overflow:hidden;max-width:520px}
  .views button{flex:1 1 0;font-family:var(--disp);font-weight:700;font-size:15px;background:var(--panel);color:var(--muted);border:0;padding:10px 8px;min-height:46px;cursor:pointer}
  .views button+button{border-left:1px solid var(--line)}
  .views button[aria-selected="true"]{background:var(--accent);color:var(--bg)}
  .views .n{font-size:12px;font-weight:600;margin-left:6px;opacity:.85}

  .filters{display:flex;gap:8px;flex-wrap:wrap;padding:14px;border-bottom:1px solid var(--line);align-items:center}
  .filters input[type=search]{flex:1 1 240px;min-width:160px}
  .filters .fx{font-size:12.5px;color:var(--muted);font-family:var(--disp);margin-left:auto}
  .chk{display:inline-flex;align-items:center;gap:6px;font-size:14px;min-height:40px;cursor:pointer;padding:0 4px}
  .chk input{width:17px;height:17px;accent-color:var(--accent)}
  .fmorebtn{display:none}
  .hide{display:none!important}

  .body{padding:10px 14px 14px}
  .note{font-size:12.5px;color:var(--muted);margin:2px 0 10px}
  .empty{color:var(--muted);font-size:14px;padding:16px 4px}
  /* groups (art, organisation) */
  details.grp{border:1px solid var(--line);border-radius:10px;margin:0 0 8px;background:var(--panel)}
  details.grp>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px;min-height:46px;padding:8px 12px;font-family:var(--disp);font-weight:700;font-size:15.5px}
  details.grp>summary::-webkit-details-marker{display:none}
  details.grp>summary::before{content:'▸';color:var(--muted);width:12px}
  details.grp[open]>summary::before{content:'▾'}
  details.grp>summary .n{margin-left:auto;font-size:12.5px;font-weight:600;color:var(--muted)}
  details.grp>summary:focus-visible,details.row>summary:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
  .gbody{padding:0 12px 10px}
  .gbody details.grp{background:var(--panel2);margin:0 0 6px;border-radius:8px}
  .gbody details.grp>summary{font-size:14px;min-height:42px;padding:6px 10px}
  .gbody .gbody{padding:0 10px 8px}
  .tag.spec{color:var(--muted)}
  .sub{font-family:var(--disp);font-size:11.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:10px 0 4px}
  /* rows (blueprint, mission) */
  details.row{border-top:1px solid var(--line)}
  details.row>summary{list-style:none;cursor:pointer;display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;min-height:40px;padding:6px 4px}
  details.row>summary::-webkit-details-marker{display:none}
  details.row>summary::before{content:'▸';color:var(--muted);width:12px}
  details.row[open]>summary::before{content:'▾'}
  div.row{border-top:1px solid var(--line);display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;min-height:40px;padding:6px 4px 6px 26px}
  .nm{font-family:var(--disp);font-weight:700}
  .meta{font-size:13px;color:var(--muted)}
  .tag{font-family:var(--disp);font-size:11px;letter-spacing:.05em;text-transform:uppercase;border:1px solid var(--line);border-radius:20px;padding:1px 8px;white-space:nowrap;color:var(--accent)}
  .tag.own{color:var(--ok);border-color:var(--ok)}
  .tag.none{color:var(--muted)}
  .tag.miss{color:var(--accent2);border-color:var(--accent2)}
  .rbody{padding:2px 4px 10px 20px;font-size:14px}
  .mline{margin:6px 0 0}
  .mline b{font-weight:700}
  .mline ul{margin:2px 0 0;padding-left:18px}
  .qok{color:var(--ok);font-weight:600}
  .gap{color:var(--muted);font-style:italic}
  .bplist{list-style:none;margin:6px 0 0;padding:0;columns:2 280px;column-gap:24px}
  .bplist li{break-inside:avoid;padding:2px 0}
  .bplist .own{color:var(--ok)}
  .bplist .art{font-size:12px;color:var(--muted)}
  .hint{font-size:12.5px;color:var(--muted);font-style:italic;margin:8px 0 0}
  .morebtn{display:block;width:100%;margin:8px 0 0}
  /* reminder list (step 3) */
  .act{font-family:var(--disp);font-weight:600;font-size:13px;min-height:36px;background:transparent;color:var(--accent);border:1px solid var(--line);border-radius:8px;padding:5px 10px;cursor:pointer}
  .act:hover{border-color:var(--accent)}
  .act[aria-pressed="true"]{color:var(--accent2);border-color:var(--accent2)}
  .act.quiet{color:var(--muted)}
  .act.quiet:hover{color:var(--bad);border-color:var(--bad)}
  .actrow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:6px 0 2px}
  .mline .act{margin-left:6px;min-height:32px;padding:3px 9px}
  .tag.want{color:var(--accent2);border-color:var(--accent2)}
  .tag.run{color:var(--accent);border-color:var(--accent)}
  .logbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px 14px;border-bottom:1px solid var(--line)}
  .logbar .btn.pri{background:var(--accent);color:var(--bg);border-color:var(--accent)}
  .logbar details>summary{cursor:pointer;color:var(--accent);font-size:13px;min-height:36px;display:flex;align-items:center}
  .logbar details[open]{flex:1 1 100%}
  .ldstat{font-size:12.5px;color:var(--muted);flex:1 1 100%;overflow-wrap:anywhere}
  .lhead{font-family:var(--disp);font-weight:700;font-size:15px;margin:4px 0 10px}
  .wishes{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}
  .wchip{display:inline-flex;align-items:center;gap:6px;background:var(--panel2);border:1px solid var(--line);border-radius:20px;padding:3px 4px 3px 10px;font-size:13.5px}
  .wchip.own{border-color:var(--ok);color:var(--ok)}
  .wchip button{border:none;background:none;color:var(--muted);font-size:15px;cursor:pointer;min-width:28px;min-height:28px;border-radius:14px}
  .wchip button:hover{color:var(--bad)}
  .where{font-size:13px;margin:3px 0 0;color:var(--ink)}
  .tdlg{width:min(720px,94vw);max-height:88vh;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
  .tdlg::backdrop{background:rgba(0,0,0,.55)}
  .tdlg .thead{display:flex;gap:10px;align-items:flex-start;justify-content:space-between}
  .tdlg h2{font-family:var(--disp);font-size:18px;margin:4px 0 0}
  .tdlg .ttexts{max-height:58vh;overflow:auto;margin:10px 0 0}
  .tdlg .ttext{white-space:pre-wrap;font-size:15px;line-height:1.45;margin:0}
  .tdlg .ttext+.tvar{border-top:1px dashed var(--line);margin-top:12px;padding-top:10px}
  .tdlg .tvar{font-family:var(--disp);font-size:12.5px;color:var(--muted);margin:0 0 4px}
  .lrow{border-top:1px solid var(--line);padding:10px 4px}
  .lrow .top{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px}
  .lrow .for{font-size:13.5px;margin:4px 0 0}
  .lrow .for .own{color:var(--ok)}
  .lrow .spacer{flex:1 1 auto}
  .lrow input.note{font-family:var(--body);font-size:14px;background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:6px 8px;min-height:36px;flex:1 1 200px;max-width:420px}
  .toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);width:max-content;max-width:90vw;text-align:center;background:var(--ink);color:var(--bg);padding:10px 18px;border-radius:10px;font-family:var(--disp);font-weight:600;opacity:0;pointer-events:none;transition:.25s;z-index:50}
  .toast.show{opacity:1}

  footer{margin-top:26px;padding-top:14px;border-top:1px solid var(--line);color:var(--muted);font-size:12.5px}
  footer a{color:var(--accent)}
  .en{display:none}
  [data-lang="en"] .de{display:none}
  [data-lang="en"] .en{display:revert}
  @media(max-width:600px){
    .fmorebtn{display:inline-flex;align-items:center;gap:4px}
    .filters:not(.showmore) .fopt{display:none}
    .filters{padding:10px}
    .filters input[type=search]{flex:1 1 100%}
    .btn,.act,details.grp>summary,details.row>summary,.chk,.views button,.lrow input.note{min-height:44px}
    .tdlg{padding:12px}
    .body{padding:8px}
    .rbody{padding-left:8px}
  }
/*FH_CSS*/
</style>
</head>
<body>
<div class="hazard"></div>
<div class="wrap">
<!--FH_HEADER-->

  <div class="views" role="tablist" aria-label="Ansicht / View">
    <button type="button" role="tab" data-v="bp" aria-selected="true"><span class="de">Baupläne</span><span class="en">Blueprints</span><span class="n" id="vnBp"></span></button>
    <button type="button" role="tab" data-v="mis" aria-selected="false"><span class="de">Missionen</span><span class="en">Missions</span><span class="n" id="vnMis"></span></button>
    <button type="button" role="tab" data-v="list" aria-selected="false"><span class="de">Merkliste</span><span class="en">My list</span><span class="n" id="vnList"></span></button>
  </div>

  <div class="card">
    <div class="filters" id="filters">
      <input type="search" id="q" data-i18n-ph="searchPh" autocomplete="off" aria-label="Suchen / Search">
      <details class="ms" id="fArt"></details>
      <details class="ms" id="fOrg"></details>
      <button class="btn fmorebtn" id="fMoreBtn" type="button" aria-expanded="false"><span class="de">Weitere Filter</span><span class="en">More filters</span> <span id="fMoreN"></span></button>
      <details class="ms fopt" id="fSys"></details>
      <select id="fOwned" class="fopt" aria-label="Erworben / Owned">
        <option value="all" data-i18n="ownAll"></option>
        <option value="no" data-i18n="ownNo"></option>
        <option value="yes" data-i18n="ownYes"></option>
      </select>
      <label class="chk fopt" id="onlyMisBox"><input type="checkbox" id="onlyMis" checked> <span data-i18n="onlyMis"></span></label>
      <select id="fSort" class="fopt hide" aria-label="Sortierung / Sort">
        <option value="miss" data-i18n="sortMiss"></option>
        <option value="org" data-i18n="sortOrg"></option>
      </select>
      <span class="fx" id="count" role="status"></span>
    </div>
    <div class="logbar hide" id="logBar">
      <button class="btn pri" id="logRead" type="button"></button>
      <details id="logMore"><summary><span class="de">Mehr</span><span class="en">More</span></summary>
        <button class="btn" id="logDir" type="button">📁 <span class="de">Log-Ordner wählen …</span><span class="en">Choose log folder …</span></button>
        <p class="ldstat" data-i18n="logHint"></p></details>
      <span class="ldstat" id="logStat" role="status"></span>
    </div>
    <div class="body" id="body"></div>
  </div>

  <footer>
    <p><span class="de">Daten: Missionen, Bauplan-Pools und Ränge aus den Spieldaten von Star Citizen (Auftragsgeneratoren, Game2.dcb; Titel aus global.ini), Baupläne und Arten wie im Bauplan-Planer. Erworbene Baupläne und Ruf aus dem Bauplan-Planer und dem Ruf-Reiter in diesem Browser. Patch-abhängig, im Spiel gegenprüfen.</span><span class="en">Data: missions, blueprint pools and ranks from Star Citizen's game data (contract generators, Game2.dcb; titles from global.ini), blueprints and types as in the Blueprint Planner. Owned blueprints and reputation from the Blueprint Planner and the reputation tab in this browser. Patch-dependent, verify in game.</span></p>
    <p><span id="footStat"></span> · This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved. <span class="de">Alle Angaben ohne Gewähr.</span><span class="en">No guarantee.</span> · <a href="https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer/blob/main/QUELLEN.md" target="_blank" rel="noopener"><span class="de">alle Quellen</span><span class="en">all sources</span></a></p>
  </footer>
</div>

<input type="file" id="fileLogs" webkitdirectory hidden>
<div class="toast" id="toast" role="status"></div>
<dialog class="tdlg" id="txtDlg" aria-labelledby="txtH">
  <div class="thead"><h2 id="txtH"></h2><button type="button" class="act" id="txtClose" data-i18n="txtClose"></button></div>
  <p class="where" id="txtWhere"></p>
  <div class="ttexts" id="txtBody" aria-live="polite"></div>
  <p class="hint" id="txtNote"></p>
</dialog>
<input type="file" id="fileIni" accept=".ini" hidden>
<script>
const RAW = /*__DATA__*/{};
// English display names of the German category labels (filled in by the build script).
const CAT_EN = /*__CAT_EN__*/{};
</script>
<script>
"use strict";
/* ---------- i18n ---------- */
const I18N={
  de:{searchPh:'Suchen … (Bauplan, Mission, Organisation)',allArt:'alle Arten',allOrg:'alle Organisationen',allSys:'alle Systeme',
    msClear:'Auswahl aufheben (alle)',ownAll:'erworben und fehlend',ownNo:'nur fehlende',ownYes:'nur erworbene',onlyMis:'nur mit Mission',
    sortMiss:'meiste fehlende Baupläne',sortOrg:'nach Organisation',sysNone:'System offen',
    nBp:(n,m)=>n===m?`${nf(n)} Baupläne`:`${nf(n)} Baupläne · ${nf(m)} mit Mission`,nMis:n=>`${nf(n)} ${n===1?'Mission':'Missionen'}`,
    grpBp:(n,m)=>n===m?nf(n):`${nf(n)} · ${nf(m)} mit Mission`,grpMis:n=>`${nf(n)} ${n===1?'Mission':'Missionen'}`,
    own:'erworben',noMis:'keine Mission bekannt',misN:n=>`${n} ${n===1?'Mission':'Missionen'}`,
    qFrom:'ab',qNoMin:'ohne Mindestrang',qNoOrg:'Organisation unbekannt',qUnl:'freigeschaltet',qLeft:n=>`noch ≈ ${n} XP`,qCal:'laut letztem Abgleich',
    qPool:n=>`1 von ${n} im Pool`,qChance:p=>`${p} % Bauplan-Chance`,noTitle:'ohne Titel in den Spieldaten',
    ownOf:(k,n)=>`${k} von ${n} erworben`,missing:n=>`${nf(n)} fehlen`,allOwn:'alle erworben',
    jobs:n=>`${n} ${n===1?'Auftrag':'Aufträge'} in den Spieldaten`,
    hintPool:'Eine Mission gibt einen Bauplan aus ihrem Pool. Ob schon gelernte ausgenommen sind, steht nicht in den Spieldaten – im Spiel nicht geprüft.',
    hintNoMis:'Für diese Baupläne steht in den Spieldaten von 5.0 keine Mission. Manche gibt es von Anfang an, andere vielleicht über Ereignisse oder Beute.',
    emptyHit:'Keine Treffer.',reset:'Filter zurücksetzen',more:n=>`${n} weitere zeigen`,
    stat:(b,m,s)=>`${b} Baupläne · ${m} Missionen · Spieldaten Stand ${s}`,
    ph:{Location:'(Ort)',DefendLocationWrapperLocation:'(Ort)',TargetName:'(Ziel)',Objects:'(Objekte)',Ship:'(Schiff)',Danger:'(Gefahr)',ReputationRank:'(Rang)',CargoGradeToken:'(Frachtstufe)'},
    phOther:'(…)',grade:g=>g?`Gütegrad ${g}`:'ohne Gütegrad',
    want:'☆ Will ich',wanted:'★ Will ich – entfernen',wantTip:n=>`merkt alle ${n} Missionen für diesen Bauplan`,
    keep:'＋ merken',kept:'✓ gemerkt',tagWant:'★ gewünscht',tagKept:'★ gemerkt',
    lHead:(w,o,m)=>`${w?`${nf(w)} Wunsch-${w===1?'Bauplan':'Baupläne'} · ${nf(o)} erworben · `:''}${nf(m)} ${m===1?'Mission':'Missionen'} gemerkt`,
    lEmpty:'Noch nichts gemerkt. Tipp in „Baupläne“ bei einem Bauplan auf „☆ Will ich“ – dann stehen hier alle Missionen, die ihn geben. Einzelne Missionen merkst du mit „＋ merken“.',
    toBp:'Zu den Bauplänen',stOpen:'offen',stRun:'▶ angenommen',stDone:n=>`✓ ${n}× abgeschlossen`,
    forW:'Für',givesN:(n,k)=>`gibt ${nf(n)} ${n===1?'Bauplan':'Baupläne'}, ${k?`${nf(k)} davon ${k===1?'fehlt':'fehlen'} dir`:'alle erworben'}`,allWish:'Alle Wunsch-Baupläne dieser Mission sind da. Du kannst sie entfernen.',
    plus1:'＋1 erledigt',resetM:'zurücksetzen',remove:'✕ entfernen',notePh:'Notiz',gone:'Nicht mehr in den Spieldaten (neuer Patch?)',
    unwant:n=>`${n} nicht mehr wünschen`,
    logFirst:'📜 Aus Game.log lesen',logAgain:'📜 Logs neu lesen',logBusy:(i,n)=>`Lese Log ${i} von ${n} …`,
    logNone:d=>`In „${d}“ liegt kein Game.log. Wähl unter „Mehr“ den Ordner StarCitizen\\LIVE.`,logPerm:d=>`„${d}“ ist gemerkt, der Browser braucht deine Erlaubnis: noch einmal auf „Aus Game.log lesen“.`,
    logTest:d=>`„${d}“ ist ein Testserver. Die Merkliste liest nur LIVE.`,logErr:e=>`Lesen fehlgeschlagen (${e}).`,logBad:n=>`${n} ${n===1?'Log':'Logs'} nicht lesbar.`,
    logStat:(d,n,k,w)=>`Gelesen ${d} · ${nf(n)} ${n===1?'Log':'Logs'} · ${nf(k)} ${k===1?'Auftrag':'Aufträge'} mit Bauplan erkannt${w?`, ${nf(w)} davon zu gemerkten Missionen`:''}.`,
    logNever:'Noch nicht gelesen. Der Tracker liest deine Game.logs nur auf deinem Rechner und hakt gemerkte Missionen ab: angenommen, abgeschlossen (gezählt ab dem Merken).',
    logHint:'Der Ordner gilt auch für den Bauplan-Planer, die Sitzungen und den Ruf. Erworbene Baupläne („Bauplan erhalten“) liest der Tracker aus denselben Logs und übernimmt dazu die Haken aus dem Bauplan-Planer.',
    logNew:n=>n?`${n} ${n===1?'neuer Auftrag':'neue Aufträge'} mit Bauplan im Log`:'Nichts Neues im Log',
    ownFrom:(d,n)=>`Erworbene Baupläne: aus dem Bauplan-Planer${d?` (Logs dort zuletzt gelesen ${d})`:''}${n?` und ${nf(n)} aus den Logs hier`:''}.`,
    added:n=>`${n}: gemerkt`,removed:n=>`${n}: entfernt`,
    txtBtn:'📄 Missionstext',txtClose:'✕ Schließen',txtRead:'Lese Missionstext …',txtNone:'Zu dieser Mission gibt es in den Spieldaten keinen Text.',
    txtFail:'Der Missionstext ließ sich in diesem Browser nicht entpacken.',txtVar:(i,n)=>`Variante ${i} von ${n}`,
    offerIn:'Angebot in',around:'und Umgebung',wholeSys:s=>`ganzes System ${s}`,placeMore:n=>`+${n} ${n===1?'weiterer Ort':'weitere Orte'}`,
    txtSrc:s=>`Englischer Originaltext aus den Spieldaten${s?` (${s})`:''} · © Cloud Imperium Games`,
    txtEnDe:'Für deutsche Texte wähl die Sprachdatei deiner Übersetzung (LIVE\\data\\Localization\\<Sprache>\\global.ini):',
    txtRuf:'Deutscher Text aus der Sprachdatei, die du im Ruf-Reiter gewählt hast.',txtOwn:'Deutscher Text aus deiner gewählten Sprachdatei.',
    txtMixed:'Fehlende Texte im englischen Original.',txtPick:'Sprachdatei wählen',txtPickAgain:'Sprachdatei neu wählen',
    txtNoIni:f=>`„${f}“ enthält keine Missionstexte. Gesucht ist LIVE\\data\\Localization\\<Sprache>\\global.ini.`,
    txtSaved:n=>`${nf(n)} Missionstexte gespeichert.`,txtBad:'Die Datei ließ sich nicht lesen.',noTexts:'kein Missionstext'},
  en:{searchPh:'Search … (blueprint, mission, organisation)',allArt:'all types',allOrg:'all organisations',allSys:'all systems',
    msClear:'Clear selection (all)',ownAll:'owned and missing',ownNo:'missing only',ownYes:'owned only',onlyMis:'with mission only',
    sortMiss:'most missing blueprints',sortOrg:'by organisation',sysNone:'system open',
    nBp:(n,m)=>n===m?`${nf(n)} blueprints`:`${nf(n)} blueprints · ${nf(m)} with mission`,nMis:n=>`${nf(n)} ${n===1?'mission':'missions'}`,
    grpBp:(n,m)=>n===m?nf(n):`${nf(n)} · ${nf(m)} with mission`,grpMis:n=>`${nf(n)} ${n===1?'mission':'missions'}`,
    own:'owned',noMis:'no mission known',misN:n=>`${n} ${n===1?'mission':'missions'}`,
    qFrom:'from',qNoMin:'no minimum rank',qNoOrg:'organisation unknown',qUnl:'unlocked',qLeft:n=>`≈ ${n} XP to go`,qCal:'as of the last alignment',
    qPool:n=>`1 of ${n} in the pool`,qChance:p=>`${p} % blueprint chance`,noTitle:'no title in the game data',
    ownOf:(k,n)=>`${k} of ${n} owned`,missing:n=>`${nf(n)} missing`,allOwn:'all owned',
    jobs:n=>`${n} ${n===1?'contract':'contracts'} in the game data`,
    hintPool:'A mission gives one blueprint from its pool. Whether blueprints you already know are left out is not in the game data – not checked in game.',
    hintNoMis:'For these blueprints the game data of 5.0 name no mission. Some are there from the start, others may come from events or loot.',
    emptyHit:'No matches.',reset:'Reset filters',more:n=>`Show ${n} more`,
    stat:(b,m,s)=>`${b} blueprints · ${m} missions · game data as of ${s}`,
    ph:{Location:'(place)',DefendLocationWrapperLocation:'(place)',TargetName:'(target)',Objects:'(objects)',Ship:'(ship)',Danger:'(danger)',ReputationRank:'(rank)',CargoGradeToken:'(cargo grade)'},
    phOther:'(…)',grade:g=>g?`Grade ${g}`:'no grade',
    want:'☆ I want this',wanted:'★ Wanted – remove',wantTip:n=>`keeps all ${n} missions for this blueprint`,
    keep:'＋ keep',kept:'✓ kept',tagWant:'★ wanted',tagKept:'★ kept',
    lHead:(w,o,m)=>`${w?`${nf(w)} wanted ${w===1?'blueprint':'blueprints'} · ${nf(o)} owned · `:''}${nf(m)} ${m===1?'mission':'missions'} kept`,
    lEmpty:'Nothing kept yet. Under “Blueprints”, tap “☆ I want this” on a blueprint – then every mission that gives it shows up here. Single missions you keep with “＋ keep”.',
    toBp:'To the blueprints',stOpen:'open',stRun:'▶ accepted',stDone:n=>`✓ completed ${n}×`,
    forW:'For',givesN:(n,k)=>`gives ${nf(n)} ${n===1?'blueprint':'blueprints'}, ${k?`you lack ${nf(k)}`:'all owned'}`,allWish:'You own every wanted blueprint of this mission. You can remove it.',
    plus1:'＋1 done',resetM:'reset',remove:'✕ remove',notePh:'Note',gone:'No longer in the game data (new patch?)',
    unwant:n=>`stop wanting ${n}`,
    logFirst:'📜 Read Game.log',logAgain:'📜 Read logs again',logBusy:(i,n)=>`Reading log ${i} of ${n} …`,
    logNone:d=>`There is no Game.log in “${d}”. Under “More”, choose the folder StarCitizen\\LIVE.`,logPerm:d=>`“${d}” is remembered; the browser needs your permission: click “Read Game.log” once more.`,
    logTest:d=>`“${d}” is a test server. The list reads LIVE only.`,logErr:e=>`Reading failed (${e}).`,logBad:n=>`${n} ${n===1?'log':'logs'} unreadable.`,
    logStat:(d,n,k,w)=>`Read ${d} · ${nf(n)} ${n===1?'log':'logs'} · ${nf(k)} ${k===1?'contract':'contracts'} with a blueprint found${w?`, ${nf(w)} of them for kept missions`:''}.`,
    logNever:'Not read yet. The tracker reads your Game.logs only on your computer and ticks off kept missions: accepted, completed (counted from when you kept them).',
    logHint:'The folder is the same for the Blueprint Planner, the sessions and the reputation. Owned blueprints (“Received Blueprint”) the tracker reads from the same logs, and it takes over the ticks of the Blueprint Planner as well.',
    logNew:n=>n?`${n} new ${n===1?'contract':'contracts'} with a blueprint in the log`:'Nothing new in the log',
    ownFrom:(d,n)=>`Owned blueprints: from the Blueprint Planner${d?` (logs read there ${d})`:''}${n?` and ${nf(n)} from the logs here`:''}.`,
    added:n=>`${n}: kept`,removed:n=>`${n}: removed`,
    txtBtn:'📄 Mission text',txtClose:'✕ Close',txtRead:'Reading mission text …',txtNone:'The game data has no text for this mission.',
    txtFail:'The mission text could not be unpacked in this browser.',txtVar:(i,n)=>`Variant ${i} of ${n}`,
    offerIn:'Offered in',around:'and surroundings',wholeSys:s=>`the whole ${s} system`,placeMore:n=>`+${n} more ${n===1?'place':'places'}`,
    txtSrc:s=>`Original text from the game data${s?` (${s})`:''} · © Cloud Imperium Games`,
    txtEnDe:'',txtRuf:'',txtOwn:'',txtMixed:'',txtPick:'Choose language file',txtPickAgain:'Choose language file again',
    txtNoIni:f=>`“${f}” holds no mission texts. Wanted: LIVE\\data\\Localization\\<language>\\global.ini.`,
    txtSaved:n=>`${nf(n)} mission texts saved.`,txtBad:'The file could not be read.',noTexts:'no mission text'}
};
// Storage: language and theme shared with the planner; owned blueprints are the planner's (read only here).
const LS={lang:'scbp_lang',theme:'scbp_theme',owned:'scbp_owned',ownMeta:'scbp_ownmeta',view:'scbt_view',onlyMis:'scbt_onlymis',
  list:'scbt_list_v1',log:'scbt_log_v1'};
function load(k){try{const v=localStorage.getItem(k);return v?JSON.parse(v):null;}catch(e){return null;}}
function save(k,v){try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
const root=document.documentElement;
let LANG=load(LS.lang)||(/^de/i.test(navigator.language||'')?'de':'en'); if(LANG!=='en') LANG='de';
const t=k=>I18N[LANG][k];
const nf=n=>Number(n).toLocaleString(LANG==='en'?'en-GB':'de-DE');
const catL=c=>LANG==='en'?(CAT_EN[c]||c):c;

/* ---------- data ---------- */
// B: [name, class, subclass, default]; P: pools as blueprint indices; M: missions
// [org, system, min XP, rank de, rank en, ladder, [titles], [[pool, chance]], [contract keys], [places], [text keys]].
// L: places where the game offers a mission [systems, short name, [all places]] (empty name = the whole system).
const B=RAW.B||[], P=RAW.P||[], M=RAW.M||[], L=RAW.L||[], QMAIN=RAW.qmain||{}, ORDER=RAW.classOrder||[];
const MBP=M.map(m=>{const s=new Set(); for(const [pi] of m[7]) for(const bi of (P[pi]||[])) s.add(bi); return [...s];});
const BPM=B.map(()=>[]); MBP.forEach((l,mi)=>l.forEach(bi=>BPM[bi].push(mi)));
// Pool size and chance of a mission for one blueprint (smallest pool holding it).
function poolOf(mi,bi){let best=null; for(const [pi,ch] of M[mi][7]){const p=P[pi]||[]; if(p.includes(bi)&&(!best||p.length<best[0])) best=[p.length,ch];} return best||[0,1];}
let OWNED=load(LS.owned)||{};
const owned=bi=>!!(OWNED[B[bi][0]]||(LOG.bp&&LOG.bp[B[bi][0]]));
function toast(m){const el=document.getElementById('toast'); el.textContent=m; el.classList.add('show'); clearTimeout(el._t); el._t=setTimeout(()=>el.classList.remove('show'),2200);}

/* ---------- reminder list (step 3) ----------
   LIST.want: blueprint name -> {t}; LIST.mis: mission key -> {t (counted from), man (kept by hand), by (wanted
   blueprints it was kept for), m (completions ticked by hand), note}. A mission key survives a rebuild of the data
   as long as organisation, system, minimum rank and titles stay. */
const mkey=m=>[m[0],m[1],m[2]==null?'':m[2],m[6].join(' / ')].join('|');
const MKEY={}; M.forEach((m,mi)=>{MKEY[mkey(m)]=mi;});
const KEYMAP={}; M.forEach((m,mi)=>m[8].forEach(k=>{KEYMAP[k]=mi;}));
const BIDX={}; B.forEach((b,bi)=>{BIDX[b[0]]=bi;});
let LIST=load(LS.list)||{}; LIST.want=LIST.want||{}; LIST.mis=LIST.mis||{};
const now=()=>new Date().toISOString();
const listSave=()=>save(LS.list,LIST);
const wanted=bi=>!!LIST.want[B[bi][0]];
const kept=mi=>!!LIST.mis[mkey(M[mi])];
function wantToggle(bi){const n=B[bi][0];
  if(LIST.want[n]){delete LIST.want[n];
    for(const [k,e] of Object.entries(LIST.mis)){e.by=(e.by||[]).filter(x=>x!==n); if(!e.by.length&&!e.man) delete LIST.mis[k];}
    toast(t('removed')(n));}
  else{LIST.want[n]={t:now()};
    for(const mi of BPM[bi]){const k=mkey(M[mi]), e=LIST.mis[k]||(LIST.mis[k]={t:now(),man:false,by:[],m:0,note:''}); if(!e.by.includes(n)) e.by.push(n);}
    toast(t('added')(n));}
  listSave(); render();}
function keepToggle(mi){const k=mkey(M[mi]), tt=M[mi][6].map(title).join(' / ')||M[mi][0];
  if(LIST.mis[k]){delete LIST.mis[k]; toast(t('removed')(tt));}
  else{LIST.mis[k]={t:now(),man:true,by:[],m:0,note:''}; toast(t('added')(tt));}
  listSave(); render();}

/* ---------- log reading: missions of the game log ----------
   The remembered folder is the one of the planner, the trade planner and the cockpit (same origin, database
   scha_sessions). Per mission id: contract key (contractDefinitionId of the objective markers), first time,
   end time and result (<EndMission> CompletionType Complete/Fail/Abandon), and whether it is in the current
   Game.log. Only missions with a blueprint (KEYMAP) are kept. */
const GAMELOG=/^Game ?\(\d+\)\.log$|^Game\.log$/i, TESTDIR=/^(E?PTU|TECH-?PREVIEW)$/i, DIR_OK=typeof window.showDirectoryPicker==='function';
const RX={note:/^<([^>]+)> \[Notice\] <SHUDEvent_OnNotification> Added notification "[^"]*" \[\d+\] to queue\. New queue size: \d+, MissionId: \[([0-9a-f-]{36})\]/gm,
  end:/^<([^>]+)> \[Notice\] <EndMission> Ending mission for player\. MissionId\[([0-9a-f-]{36})\].*?CompletionType\[(\w+)\]/gm,
  mark:/missionId \[([0-9a-f-]{36})\], generator name \[[^\]]*\], contract \[[^\]]*\](?:\[[0-9a-f-]*\])?, contractDefinitionId\[([0-9a-f-]{36})\]/g};
let LOG=load(LS.log)||{}; LOG.runs=LOG.runs||{}; LOG.seen=LOG.seen||[]; LOG.bp=LOG.bp||{};
let LOGDIR=null, LOGBUSY=false, LOGMSG='', LOGCUR='';
const ckey=id=>String(id||'').replace(/-/g,'').slice(-8);
function allOf(re,text){re.lastIndex=0; const out=[]; let m; while((m=re.exec(text))) out.push(m); return out;}
const BPMARK=['Received Blueprint: ','Bauplan erhalten: '];
function bpFind(text){
  for(const mark of BPMARK) for(let i=text.indexOf(mark);i>=0;i=text.indexOf(mark,i+mark.length)){
    const from=i+mark.length, end=text.indexOf(': " [',from), nl=text.indexOf('\n',from); if(end<0||(nl>=0&&end>nl)||text[i-1]!=='"') continue;
    const name=text.slice(from,end).trim(), ls=text.lastIndexOf('\n',i)+1, m=/^<(\d{4}-\d\d-\d\dT[\d:.]+Z)>/.exec(text.slice(ls,ls+40));
    if(name&&BIDX[name]!=null){const tm=m?m[1]:''; if(!(name in LOG.bp)||(tm&&tm<LOG.bp[name])) LOG.bp[name]=tm;}}}
function misScan(text,cur){bpFind(text); const first={}, ck={}; let n=0;
  for(const m of allOf(RX.note,text)) if(!first[m[2]]) first[m[2]]=m[1];
  for(const m of allOf(RX.mark,text)){const k=ckey(m[2]); if(KEYMAP[k]!=null&&!ck[m[1]]) ck[m[1]]=k;}
  const ends={}; for(const m of allOf(RX.end,text)){ends[m[2]]=[m[1],m[3]]; const r=LOG.runs[m[2]]; if(r&&!ck[m[2]]){r[2]=m[1]; r[3]=m[3];}}
  for(const [id,k] of Object.entries(ck)){const r=LOG.runs[id], e=ends[id]||[];
    if(!r){LOG.runs[id]=[k,first[id]||e[0]||'',e[0]||'',e[1]||'',cur?1:0]; n++;}
    else{if(first[id]&&(!r[1]||first[id]<r[1])) r[1]=first[id]; if(e[1]){r[2]=e[0]; r[3]=e[1];} if(cur) r[4]=1;}}
  return n;}
function ldb(){return new Promise((res,rej)=>{const r=indexedDB.open('scha_sessions',1); r.onupgradeneeded=()=>r.result.createObjectStore('h'); r.onsuccess=()=>res(r.result); r.onerror=()=>rej(r.error);});}
async function ldbGet(){try{const db=await ldb(); return await new Promise(res=>{const r=db.transaction('h').objectStore('h').get('dir'); r.onsuccess=()=>res(r.result||null); r.onerror=()=>res(null);});}catch(e){return null;}}
async function ldbSet(v){try{const db=await ldb(); await new Promise(res=>{const tx=db.transaction('h','readwrite'); tx.objectStore('h').put(v,'dir'); tx.oncomplete=res; tx.onerror=res;});}catch(e){}}
async function liveDir(d){
  try{for await (const [n,h] of d.entries()) if((h.kind==='file'&&GAMELOG.test(n))||(h.kind==='directory'&&n==='logbackups')) return d;}catch(e){}
  try{return await d.getDirectoryHandle('LIVE');}catch(e){return d;}}
async function logsOfDir(d){const out=[];
  for await (const [n,h] of d.entries()) if(h.kind==='file'&&GAMELOG.test(n)) out.push({name:n,cur:true,get:()=>h.getFile()});
  try{const b=await d.getDirectoryHandle('logbackups'); for await (const [n,h] of b.entries()) if(h.kind==='file'&&n.endsWith('.log')) out.push({name:n,cur:false,get:()=>h.getFile()});}catch(e){}
  return out;}
function logsOfList(list){const out=[];
  for(const f of list){const p=(f.webkitRelativePath||f.name).split('/'), n=p.pop(), bak=p[p.length-1]==='logbackups', dir=bak?p.slice(0,-1):p;
    if(dir.length>2||(dir.length===2&&dir[1]!=='LIVE')) continue;
    if(bak?n.endsWith('.log'):GAMELOG.test(n)) out.push({name:n,cur:!bak,get:async()=>f});}
  return out;}
async function logRead(x){for(let k=0;;k++){try{return await (await x.get()).text();}catch(e){if(k>=3) throw e; await new Promise(r=>setTimeout(r,200));}}}
// A click reads every log; quiet (in the background) only new backups and the current Game.log.
async function logScan(logs,dir,quiet){
  if(!logs.length){LOGMSG=t('logNone')(dir); renderLog(); return;}
  const seen=new Set(LOG.seen), todo=quiet?logs.filter(x=>x.cur||!seen.has(x.name)):logs; let bad=0, i=0, last=0, neu=0;
  for(const r of Object.values(LOG.runs)) r[4]=0;
  for(const x of todo){i++;
    if(Date.now()-last>150){last=Date.now(); if(!quiet||todo.length>5){LOGMSG=t('logBusy')(i,todo.length); renderLog();} await new Promise(r=>setTimeout(r,0));}
    try{neu+=misScan(await logRead(x),x.cur); if(!x.cur) seen.add(x.name);}catch(e){bad++;}}
  const there=new Set(logs.map(x=>x.name));
  Object.assign(LOG,{seen:[...seen].filter(n=>there.has(n)),t:now(),n:logs.length,dir});
  LOGMSG=bad?t('logBad')(bad):''; save(LS.log,LOG);
  if(neu||!quiet) toast(t('logNew')(neu));
  render();}
async function logRun(job){if(LOGBUSY) return; LOGBUSY=true; renderLog(); try{await job();}catch(e){LOGMSG=t('logErr')(e&&e.name||'Error');} finally{LOGBUSY=false; renderLog();}}
async function scanDir(quiet){const d=await liveDir(LOGDIR);
  if(TESTDIR.test(d.name)){LOGMSG=t('logTest')(d.name); return;}
  const logs=await logsOfDir(d);
  if(quiet){const sig=[]; for(const x of logs) if(x.cur){const f=await x.get(); sig.push(f.name+f.size+'|'+f.lastModified);} sig.push(logs.length);
    const s=sig.join(';'); if(s===LOGCUR) return; LOGCUR=s;}
  await logScan(logs,d===LOGDIR?d.name:LOGDIR.name+'\\'+d.name,quiet);}
async function logFromDir(){
  if(!DIR_OK){document.getElementById('fileLogs').click(); return;}
  if(!LOGDIR) LOGDIR=await ldbGet();
  if(!LOGDIR) return logPick();
  let ok=false; try{ok=(await LOGDIR.requestPermission({mode:'read'}))==='granted';}catch(e){}
  if(!ok){LOGMSG=t('logPerm')(LOGDIR.name); renderLog(); return;}
  logRun(()=>scanDir(false));}
async function logPick(){
  if(!DIR_OK){document.getElementById('fileLogs').click(); return;}
  let d; try{d=await window.showDirectoryPicker({id:'sc-logs',mode:'read'});}catch(e){return;}
  LOGDIR=d; LOGCUR=''; await ldbSet(d); logRun(()=>scanDir(false));}
// While playing: look again when the page is visible, once the logs have been read on a click.
async function logAuto(){if(LOGBUSY||document.hidden||!LOG.t||!DIR_OK) return;
  if(!LOGDIR) LOGDIR=await ldbGet(); if(!LOGDIR) return;
  let ok=false; try{ok=(await LOGDIR.queryPermission({mode:'read'}))==='granted';}catch(e){}
  if(ok&&!LOGBUSY){LOGBUSY=true; try{await scanDir(true);}catch(e){} finally{LOGBUSY=false; renderLog();}}}
// State of a kept mission: completions since it was kept (log + by hand), accepted (in the current Game.log, no end).
function misState(e,mi){const runs=Object.values(LOG.runs).filter(r=>KEYMAP[r[0]]===mi);
  const done=runs.filter(r=>r[3]==='Complete'&&(r[2]||r[1])>=e.t).length+(e.m||0);
  return {done,run:runs.some(r=>r[4]&&!r[3])};}

/* ---------- reputation (same reading as the planner) ---------- */
function rufState(){const out={};
  try{const d=JSON.parse(localStorage.getItem('sc_cockpit_ruf')||'null');
    if(d&&Array.isArray(d.o)) for(const r of d.o){const o=r[0], sc=r[8]||''; (out[o]=out[o]||{})[sc]={xp:(r[5]+r[6])/2,cal:false};}}catch(e){}
  try{const st=JSON.parse(localStorage.getItem('scha_rep_v1')||'null');
    for(const [o,os] of Object.entries((st&&st.orgs)||{})){const last=c=>c&&c.length?c[c.length-1].xp:null;
      const put=(sc,x)=>{if(x==null) return; out[o]=out[o]||{}; if(!out[o][sc]) out[o][sc]={xp:x,cal:true};};
      put('',last(os.cals)); for(const [sc,v] of Object.entries(os.sc||{})) put(sc,last(v&&v.cals));}}catch(e){}
  return out;}
let REP=rufState();
// Status of a mission against the reputation: text after the rank ('' without a stand).
function repStatus(m){const [org,,min,,,msc]=m; if(min==null) return '';
  const sc=msc&&QMAIN[org]===msc?'':msc, s=REP[org]&&(REP[org][sc]||(!msc&&REP[org]['']));
  if(!s) return '';
  if(s.xp>=min) return ` <span class="qok">✓ ${t('qUnl')}</span>`;
  return ` · ${t('qLeft')(nf(Math.round(min-s.xp)))}${s.cal?` (${t('qCal')})`:''}`;}

/* ---------- text helpers ---------- */
// Placeholders of the game ([Location]) as readable words; proper names stay English.
const title=s=>String(s).replace(/\[([^\]]+)\]/g,(_,k)=>t('ph')[k]||t('phOther'));
const titles=m=>m[6].length?m[6].map(title):[];
const titleLine=m=>m[6].length?esc(titles(m).join(' / ')):`<span class="gap">${t('noTitle')}</span>`;
const orgName=m=>m[0]?esc(m[0]):`<span class="gap">${t('qNoOrg')}</span>`;
// System of a mission: from its contract names, else from the places that offer it (field 1 stays the key).
const sysOf=m=>m[1]?[m[1]]:[...new Set((m[9]||[]).flatMap(li=>String((L[li]||[''])[0]).split(', ').filter(Boolean)))];
const sysName=m=>{const s=sysOf(m); return s.length?esc(s.join(' / ')):`<span class="gap">${t('sysNone')}</span>`;};
// Where the game offers a mission (prerequisite of the contract in the game data).
// Short: the planets of an area ("and surroundings" when it holds more); full: every place the game data list.
function places(m){return (m[9]||[]).map(li=>{const [s,n,all]=L[li]||['','',[]];
  return n?`${n}${(all||[]).length>n.split(', ').length?' '+t('around'):''} (${s})`:t('wholeSys')(s);});}
function placesFull(m){return (m[9]||[]).map(li=>{const [s,n,all]=L[li]||['','',[]]; return n?`${s}: ${(all&&all.length?all:[n]).join(', ')}`:t('wholeSys')(s);});}
function whereLine(m){const p=places(m); if(!p.length) return '';
  return `<div class="where">📍 ${t('offerIn')}: ${esc(p.slice(0,3).join(' · '))}${p.length>3?' '+esc(t('placeMore')(p.length-3)):''}</div>`;}
const textBtn=mi=>(M[mi][10]||[]).length?`<button type="button" class="act" data-act="text" data-mi="${mi}">${t('txtBtn')}</button>`:'';
// Rank names are proper names of the game: the English original (German only when the game data have none).
const rankText=m=>m[2]==null?t('qNoMin'):`${t('qFrom')} ${esc(m[4]||m[3]||String(m[2]))}`;
const lower=s=>String(s||'').toLowerCase();

/* ---------- multi-select (as in the planner) ---------- */
const MS={};
function msInit(el,allKey){
  MS[el.id]={el,sel:new Set(),items:[],allKey};
  el.innerHTML='<summary></summary><div class="mspanel" role="group"></div>';
  el.addEventListener('change',e=>{const i=e.target; if(!i.matches('input[type=checkbox]')) return;
    const m=MS[el.id]; if(i.checked) m.sel.add(i.value); else m.sel.delete(i.value);
    msLabel(el.id); el.querySelector('.msclear').disabled=!m.sel.size; el.dispatchEvent(new Event('mschange'));});
  el.addEventListener('click',e=>{if(!e.target.closest('.msclear')) return; MS[el.id].sel.clear(); msRender(el.id); el.dispatchEvent(new Event('mschange'));});
  el.addEventListener('toggle',()=>{if(el.open) Object.values(MS).forEach(m=>{if(m.el!==el) m.el.open=false;});});}
function msSet(id,items){const m=MS[id]; m.items=items; const ok=new Set(items.map(x=>x.v)); [...m.sel].forEach(v=>{if(!ok.has(v)) m.sel.delete(v);}); msRender(id);}
function msRender(id){const m=MS[id]; let html=`<button class="btn msclear" type="button"${m.sel.size?'':' disabled'}>${t('msClear')}</button>`;
  for(const x of m.items) html+=`<label><input type="checkbox" value="${esc(x.v)}"${m.sel.has(x.v)?' checked':''}>${esc(x.label)}</label>`;
  m.el.querySelector('.mspanel').innerHTML=html; msLabel(id);}
function msLabel(id){const m=MS[id], n=m.sel.size, lab=v=>(m.items.find(x=>x.v===v)||{label:v}).label;
  const vals=m.items.filter(x=>m.sel.has(x.v)).map(x=>x.v);
  const s=m.el.querySelector('summary'); s.textContent=!n?t(m.allKey):n<=2?vals.map(lab).join(', '):lab(vals[0])+' +'+(n-1);
  s.title=n?vals.map(lab).join(', '):t(m.allKey); m.el.classList.toggle('has',n>0);}
document.addEventListener('click',e=>{Object.values(MS).forEach(m=>{if(m.el.open&&!m.el.contains(e.target)) m.el.open=false;});});
document.addEventListener('keydown',e=>{if(e.key==='Escape') Object.values(MS).forEach(m=>{if(m.el.open){m.el.open=false;m.el.querySelector('summary').focus();}});});

/* ---------- state ---------- */
const $=id=>document.getElementById(id);
const qEl=$('q'), fOwned=$('fOwned'), fSort=$('fSort'), onlyMis=$('onlyMis'), body=$('body');
[['fArt','allArt'],['fOrg','allOrg'],['fSys','allSys']].forEach(([id,k])=>msInit($(id),k));
let VIEW=['mis','list'].includes(load(LS.view))?load(LS.view):'bp';
if(load(LS.onlyMis)===false) onlyMis.checked=false;
const OPEN=new Set();      // open groups and rows (kept while the page is open)
let cap=100;               // rows of the flat mission list drawn at once
const SYS_NONE='\u0000';   // filter value for "system open"
function buildFilters(){
  msSet('fArt',ORDER.filter(c=>B.some(b=>b[1]===c)).map(c=>({v:c,label:catL(c)})));
  const orgs=[...new Set(M.map(m=>m[0]))].sort((a,b)=>(a==='')-(b==='')||a.localeCompare(b));
  msSet('fOrg',orgs.map(o=>({v:o,label:o||t('qNoOrg')})));
  const syss=[...new Set(M.flatMap(m=>{const s=sysOf(m); return s.length?s:[''];}))].sort((a,b)=>(a==='')-(b==='')||a.localeCompare(b));
  msSet('fSys',syss.map(s=>({v:s||SYS_NONE,label:s||t('sysNone')})));}
const sel=id=>MS[id].sel;
// Does a mission pass the organisation and system filters?
function misOk(mi){const m=M[mi], o=sel('fOrg'), s=sel('fSys');
  const ms=sysOf(m); return (!o.size||o.has(m[0]))&&(!s.size||(ms.length?ms.some(x=>s.has(x)):s.has(SYS_NONE)));}
const ownOk=bi=>fOwned.value==='all'||(fOwned.value==='yes')===owned(bi);
const artOk=bi=>!sel('fArt').size||sel('fArt').has(B[bi][1]);
const misFilter=()=>sel('fOrg').size||sel('fSys').size;

/* ---------- view: blueprints ---------- */
function bpHits(){const q=lower(qEl.value.trim()), out=[];
  for(let bi=0;bi<B.length;bi++){
    if(!artOk(bi)||!ownOk(bi)) continue;
    const ms=BPM[bi].filter(misOk);
    if((onlyMis.checked||misFilter())&&!ms.length) continue;
    if(q&&!lower(B[bi][0]).includes(q)&&!lower(catL(B[bi][2]||'')).includes(q)&&!lower(catL(B[bi][1])).includes(q)&&!ms.some(mi=>lower(M[mi][0]).includes(q)||M[mi][6].some(x=>lower(title(x)).includes(q)))) continue;
    out.push([bi,ms]);}
  return out;}
// Size and grade of ship components ("S2 · A"); empty for everything else.
const spec=bi=>[B[bi][4]?'S'+B[bi][4]:'',B[bi][5]||''].filter(Boolean).join(' · ');
function bpRow(bi,ms){const b=B[bi], key='b'+bi, own=owned(bi), sp=spec(bi);
  const tags=(sp?`<span class="tag spec">${esc(sp)}</span>`:'')+(own?`<span class="tag own">✓ ${t('own')}</span>`:'')+(wanted(bi)?`<span class="tag want">${t('tagWant')}</span>`:'')+(ms.length?`<span class="tag">${t('misN')(ms.length)}</span>`:`<span class="tag none">${t('noMis')}</span>`);
  if(!ms.length) return `<div class="row"><span class="nm">${esc(b[0])}</span>${tags}</div>`;
  const open=OPEN.has(key);
  return `<details class="row" data-k="${key}" data-bi="${bi}"${open?' open':''}><summary><span class="nm">${esc(b[0])}</span>${tags}</summary><div class="rbody">${open?bpBody(bi,ms):''}</div></details>`;}
function keepBtn(mi){const on=kept(mi); return `<button type="button" class="act" data-act="keep" data-mi="${mi}" aria-pressed="${on}">${t(on?'kept':'keep')}</button>`;}
function bpBody(bi,ms){const w=wanted(bi);
  const head=`<div class="actrow"><button type="button" class="act" data-act="want" data-bi="${bi}" aria-pressed="${w}" title="${esc(t('wantTip')(BPM[bi].length))}">${t(w?'wanted':'want')}</button></div>`;
  const rows=ms.map(mi=>{const m=M[mi], [n,ch]=poolOf(mi,bi);
    return `<div class="mline"><b>${orgName(m)}</b> · ${sysName(m)} · ${rankText(m)}${repStatus(m)} · ${t('qPool')(n)}${ch<1?` · ${t('qChance')(Math.round(ch*100))}`:''}${keepBtn(mi)}${textBtn(mi)}<ul><li>${titleLine(m)}</li></ul>${whereLine(m)}</div>`;});
  return head+rows.join('')+`<p class="hint">${t('hintPool')}</p>`;}
function renderBp(){const hits=bpHits(), q=qEl.value.trim();
  $('count').textContent=t('nBp')(hits.length,hits.filter(h=>h[1].length).length);
  if(!hits.length) return empty();
  const by=new Map(); for(const h of hits){const c=B[h[0]][1]; if(!by.has(c)) by.set(c,[]); by.get(c).push(h);}
  let html='';
  for(const c of ORDER.concat([...by.keys()].filter(k=>!ORDER.includes(k)))){const list=by.get(c); if(!list) continue;
    html+=grp('a'+c,esc(catL(c)),list,()=>artBody(list,c));}
  if(!onlyMis.checked&&hits.some(h=>!h[1].length)) html+=`<p class="hint">${t('hintNoMis')}</p>`;
  body.innerHTML=html;}
// Levels below a type: sub-type, and for ship components the grade. Every level is a group that draws its
// content when it opens; a search or a mission filter opens all of them. A type with a single sub-type skips that level.
const searching=()=>!!qEl.value.trim()||misFilter();
const GRADES=['A','B','C','D'];
const SUBN={}; {const seen={}; for(const b of B){(seen[b[1]]=seen[b[1]]||new Set()).add(b[2]||'');} for(const c in seen) SUBN[c]=seen[c].size;}
function grp(key,label,list,inner){const open=OPEN.has(key)||searching(), withM=list.filter(h=>h[1].length).length;
  return `<details class="grp" data-k="${esc(key)}"${open?' open':''}><summary>${label}<span class="n">${t('grpBp')(list.length,withM)}</span></summary><div class="gbody">${open?inner():''}</div></details>`;}
function rowsBody(list){
  return [...list].sort((a,b)=>(+B[a[0]][4]||0)-(+B[b[0]][4]||0)||B[a[0]][0].localeCompare(B[b[0]][0])).map(h=>bpRow(h[0],h[1])).join('');}
function subBody(list,c,s){
  if(!list.some(h=>B[h[0]][5])) return rowsBody(list);
  const by=new Map(); for(const h of list){const g=B[h[0]][5]||''; if(!by.has(g)) by.set(g,[]); by.get(g).push(h);}
  const order=[...by.keys()].sort((a,b)=>(a===''?9:GRADES.indexOf(a)>=0?GRADES.indexOf(a):8)-(b===''?9:GRADES.indexOf(b)>=0?GRADES.indexOf(b):8)||a.localeCompare(b));
  return order.map(g=>grp(`g${c}|${s}|${g}`,esc(t('grade')(g)),by.get(g),()=>rowsBody(by.get(g)))).join('');}
function artBody(list,c){const subs=new Map();
  for(const h of list){const s=B[h[0]][2]||''; if(!subs.has(s)) subs.set(s,[]); subs.get(s).push(h);}
  if(SUBN[c]===1){const [s,l]=[...subs.entries()][0]; return subBody(l,c,s);}
  return [...subs.entries()].sort((a,b)=>catL(a[0]).localeCompare(catL(b[0]))).map(([s,l])=>grp(`s${c}|${s}`,esc(catL(s)||'–'),l,()=>subBody(l,c,s))).join('');}

/* ---------- view: missions ---------- */
function misHits(){const q=lower(qEl.value.trim()), out=[];
  for(let mi=0;mi<M.length;mi++){
    if(!misOk(mi)) continue;
    const bps=MBP[mi].filter(bi=>artOk(bi)&&ownOk(bi)); if(!bps.length) continue;
    const m=M[mi];
    if(q&&!lower(m[0]).includes(q)&&!m[6].some(x=>lower(title(x)).includes(q))&&!bps.some(bi=>lower(B[bi][0]).includes(q))&&!places(m).some(x=>lower(x).includes(q))) continue;
    const all=MBP[mi].filter(artOk), got=all.filter(owned).length;
    out.push({mi,bps,all:all.length,got,miss:all.length-got});}
  return out;}
function misRow(h,withOrg){const m=M[h.mi], key='m'+h.mi, open=OPEN.has(key);
  const st=(h.miss?`<span class="tag miss">${t('missing')(h.miss)}</span>`:`<span class="tag own">✓ ${t('allOwn')}</span>`)+(kept(h.mi)?`<span class="tag want">${t('tagKept')}</span>`:'');
  return `<details class="row" data-k="${key}" data-mi="${h.mi}"${open?' open':''}><summary><span class="nm">${titleLine(m)}</span>${st}`+
    `<span class="meta">${withOrg?orgName(m)+' · ':''}${sysName(m)} · ${rankText(m)}${repStatus(m)} · ${t('ownOf')(nf(h.got),nf(h.all))}</span></summary>`+
    `<div class="rbody">${open?misBody(h):''}</div></details>`;}
function misBody(h){const m=M[h.mi];
  const pools=m[7].map(([pi,ch])=>`${t('qPool')(nf((P[pi]||[]).length))}${ch<1?` (${t('qChance')(Math.round(ch*100))})`:''}`);
  const list=[...h.bps].sort((a,b)=>owned(a)-owned(b)||B[a][0].localeCompare(B[b][0]));
  return `<div class="actrow">${keepBtn(h.mi)}${textBtn(h.mi)}</div>${whereLine(m)}<div class="meta">${[...new Set(pools)].join(' · ')} · ${t('jobs')(m[8].length)}</div>`+
    `<ul class="bplist">${list.map(bi=>`<li${owned(bi)?' class="own"':''}>${owned(bi)?'✓ ':''}${esc(B[bi][0])} <span class="art">${esc(catL(B[bi][1]))}${B[bi][2]?' · '+esc(catL(B[bi][2])):''}${spec(bi)?' · '+esc(spec(bi)):''}</span></li>`).join('')}</ul>`+
    `<p class="hint">${t('hintPool')}</p>`;}
// Missions of one organisation: by system, then by minimum rank.
function sortOrg(list){list.sort((a,b)=>(M[a.mi][1]||'~').localeCompare(M[b.mi][1]||'~')||(M[a.mi][2]??-1)-(M[b.mi][2]??-1));}
function renderMis(){const hits=misHits(), q=qEl.value.trim();
  $('count').textContent=t('nMis')(hits.length);
  if(!hits.length) return empty();
  if(fSort.value==='miss'){
    hits.sort((a,b)=>b.miss-a.miss||b.all-a.all||(M[a.mi][0]||'~').localeCompare(M[b.mi][0]||'~'));
    const slice=hits.slice(0,cap);
    body.innerHTML=slice.map(h=>misRow(h,true)).join('')+(hits.length>cap?`<button class="btn morebtn" type="button" id="moreBtn">${t('more')(nf(Math.min(100,hits.length-cap)))}</button>`:'');
    return;}
  const by=new Map(); for(const h of hits){const o=M[h.mi][0]; if(!by.has(o)) by.set(o,[]); by.get(o).push(h);}
  const searching=!!q||misFilter()||sel('fArt').size; let html='';
  for(const o of [...by.keys()].sort((a,b)=>(a==='')-(b==='')||a.localeCompare(b))){const list=by.get(o), key='o'+o, open=OPEN.has(key)||searching;
    sortOrg(list);
    html+=`<details class="grp" data-k="${esc(key)}"${open?' open':''}><summary>${o?esc(o):`<span class="gap">${t('qNoOrg')}</span>`}<span class="n">${t('grpMis')(list.length)}</span></summary><div class="gbody">${open?list.map(h=>misRow(h,false)).join(''):''}</div></details>`;}
  body.innerHTML=html;}

/* ---------- view: reminder list ---------- */
function renderLog(){const b=$('logRead'); if(!b) return; b.textContent=t(LOG.t?'logAgain':'logFirst'); b.disabled=LOGBUSY;
  const k=Object.keys(LOG.runs).length, w=Object.values(LOG.runs).filter(r=>LIST.mis[mkey(M[KEYMAP[r[0]]])]).length;
  const om=load(LS.ownMeta), od=om&&om.logT?fmtD(om.logT):'';
  $('logStat').textContent=(LOGMSG?LOGMSG+' · ':'')+(LOG.t?t('logStat')(fmtD(LOG.t),LOG.n||0,k,w):t('logNever'))+' '+t('ownFrom')(od,Object.keys(LOG.bp).length);}
function fmtD(s){const d=new Date(s); return isNaN(d)?'':d.toLocaleString(LANG==='en'?'en-GB':'de-DE',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});}
function renderList(){
  const ws=Object.keys(LIST.want), wo=ws.filter(n=>BIDX[n]!=null&&owned(BIDX[n])).length, ks=Object.keys(LIST.mis);
  $('count').textContent='';
  if(!ws.length&&!ks.length){body.innerHTML=`<p class="empty">${t('lEmpty')}</p><button class="btn" type="button" data-act="tobp">${t('toBp')}</button>`; return;}
  let html=`<p class="lhead">${t('lHead')(ws.length,wo,ks.length)}</p>`;
  if(ws.length) html+=`<div class="wishes">${ws.sort((a,b)=>a.localeCompare(b)).map(n=>{const o=BIDX[n]!=null&&owned(BIDX[n]);
    return `<span class="wchip${o?' own':''}">${o?'✓ ':'★ '}${esc(n)}<button type="button" data-act="unwant" data-n="${esc(n)}" aria-label="${esc(t('unwant')(n))}" title="${esc(t('unwant')(n))}">✕</button></span>`;}).join('')}</div>`;
  const rows=ks.map(k=>{const e=LIST.mis[k], mi=MKEY[k];
    if(mi==null) return {k,e,mi,o:9,html:''};
    const st=misState(e,mi), wish=(e.by||[]).filter(n=>LIST.want[n]), left=wish.filter(n=>BIDX[n]==null||!owned(BIDX[n]));
    const lack=MBP[mi].filter(bi=>!owned(bi)).length;
    return {k,e,mi,st,wish,left,lack,o:st.run?0:left.length?1:wish.length?3:lack?2:3};});
  rows.sort((a,b)=>a.o-b.o||(b.left?b.left.length:0)-(a.left?a.left.length:0)||String(a.k).localeCompare(String(b.k)));
  html+=rows.map(r=>{const ek=esc(r.k);
    if(r.mi==null) return `<div class="lrow"><div class="top"><span class="nm">${esc(r.k.split('|')[3]||r.k)}</span><span class="gap">${t('gone')}</span><span class="spacer"></span><button type="button" class="act quiet" data-act="drop" data-k="${ek}">${t('remove')}</button></div></div>`;
    const m=M[r.mi], st=r.st.run?`<span class="tag run">${t('stRun')}</span>`:r.st.done?`<span class="tag own">${t('stDone')(r.st.done)}</span>`:`<span class="tag none">${t('stOpen')}</span>`;
    const forLine=r.wish.length?`${t('forW')}: ${r.wish.map(n=>{const o=BIDX[n]!=null&&owned(BIDX[n]); return `<span${o?' class="own"':''}>${o?'✓':'★'} ${esc(n)}</span>`;}).join(', ')}`:t('givesN')(MBP[r.mi].length,r.lack);
    return `<div class="lrow"><div class="top"><span class="nm">${titleLine(m)}</span>${st}<span class="meta">${orgName(m)} · ${sysName(m)} · ${rankText(m)}${repStatus(m)}</span></div>`+
      `<div class="for">${forLine}</div>${whereLine(m)}${r.wish.length&&!r.left.length?`<p class="hint">${t('allWish')}</p>`:''}`+
      `<div class="actrow"><button type="button" class="act" data-act="plus" data-k="${ek}">${t('plus1')}</button><button type="button" class="act" data-act="reset" data-k="${ek}">${t('resetM')}</button>${textBtn(r.mi)}`+
      `<input class="note" type="text" data-note="${ek}" value="${esc(r.e.note||'')}" placeholder="${esc(t('notePh'))}" aria-label="${esc(t('notePh'))}" maxlength="200">`+
      `<span class="spacer"></span><button type="button" class="act quiet" data-act="drop" data-k="${ek}">${t('remove')}</button></div></div>`;}).join('');
  body.innerHTML=html;}

/* ---------- mission texts ---------- */
/* The English originals of the game data are packed into the page (deflate, base64) and unpacked on first use.
   German page: a translation's text where the player chose its language file, here or in the reputation tab
   (same keys, IndexedDB scha_rep_texts); missing ones in the English original, with a note. */
let ENMAP=null, TXMI=null, TXOWN;
async function enTexts(){if(ENMAP) return ENMAP; if(!RAW.TX) return ENMAP={};
  const b=Uint8Array.from(atob(RAW.TX),c=>c.charCodeAt(0));
  return ENMAP=JSON.parse(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).text());}
function idb(name){return new Promise(res=>{let r; try{r=indexedDB.open(name,1);}catch(e){return res(null);}
  r.onupgradeneeded=()=>r.result.createObjectStore('t'); r.onsuccess=()=>res(r.result); r.onerror=()=>res(null);});}
async function idbGet(name){const db=await idb(name); if(!db) return null;
  return new Promise(res=>{try{const q=db.transaction('t').objectStore('t').get('map'); q.onsuccess=()=>res(q.result||null); q.onerror=()=>res(null);}catch(e){res(null);}});}
async function idbPut(name,v){const db=await idb(name); if(!db) return;
  await new Promise(res=>{try{const tx=db.transaction('t','readwrite'); tx.objectStore('t').put(v,'map'); tx.oncomplete=res; tx.onerror=res;}catch(e){res();}});}
const isEn=l=>/^english/i.test(l||'');
// Ini value as plain text: "\n" to line breaks, markup removed, the system filled in, other placeholders shortened.
function iniText(v,m){const s=sysOf(m).join(' / ');
  return String(v||'').replace(/\\n/g,'\n').replace(/<\/?[A-Za-z][^>]*>/g,'').replace(/~mission\(System\)/gi,s||'[System]')
    .replace(/~mission\(Contractor\|SignOff\)/gi,'').replace(/~mission\(([^)|]*)(?:\|[^)]*)?\)/g,'[$1]').replace(/\n{3,}/g,'\n\n').trim();}
async function showText(mi){const m=M[mi], dlg=$('txtDlg'), box=$('txtBody'), note=$('txtNote'); TXMI=mi;
  $('txtH').textContent=titles(m).join(' / ')||t('noTitle');
  const p=placesFull(m); $('txtWhere').textContent=[m[0],sysOf(m).join(' / ')].filter(Boolean).join(' · ')+(p.length?` · 📍 ${t('offerIn')}: ${p.join(' · ')}`:'');
  box.textContent=t('txtRead'); note.textContent=''; if(!dlg.open) dlg.showModal();
  let en; try{en=await enTexts();}catch(e){box.textContent=t('txtFail'); return;}
  if(TXOWN===undefined) TXOWN=await idbGet('scbt_texts');
  const ruf=LANG==='de'?await idbGet('scha_rep_texts'):null;
  const srcs=LANG==='de'?[['own',TXOWN],['ruf',ruf]].filter(([,v])=>v&&v.map&&!isEn(v.lang)):[];
  const got=(m[10]||[]).map(k=>{for(const [n,v] of srcs) if(v.map[k]) return {t:v.map[k],src:n}; return en[k]?{t:en[k],src:'en'}:null;}).filter(Boolean);
  if(TXMI!==mi) return;
  if(!got.length){box.textContent=t('txtNone'); return;}
  box.innerHTML=got.map((g,i)=>(got.length>1?`<p class="tvar">${esc(t('txtVar')(i+1,got.length))}</p>`:'')+
    `<p class="ttext"${g.src==='en'?' lang="en"':''}>${esc(iniText(g.t,m))}</p>`).join('');
  const usedEn=got.some(g=>g.src==='en'), usedDe=got.find(g=>g.src!=='en'), parts=[];
  if(usedDe) parts.push(esc(t(usedDe.src==='own'?'txtOwn':'txtRuf'))+(usedEn?' '+esc(t('txtMixed')):''));
  if(usedEn) parts.push(esc(t('txtSrc')(RAW.TXS||'')));
  if(LANG==='de'&&usedEn&&!usedDe) parts.push(esc(t('txtEnDe')));
  if(LANG==='de') parts.push(pickBtn());
  note.innerHTML=parts.join('<br>');}
const pickBtn=()=>`<button type="button" class="act" id="txtPick">${esc(t(TXOWN?'txtPickAgain':'txtPick'))}</button>`;
// A language file the player picked: keep the texts the tracker knows (only their keys).
async function pickedIni(f){const note=$('txtNote'); if(!f) return; let map={};
  try{const need=new Set(Object.keys(await enTexts()));
    for(const line of (await f.text()).split(/\r?\n/)){const i=line.indexOf('='); if(i<0) continue;
      const k=line.slice(0,i).split(',')[0].replace(/^\uFEFF/,'').toLowerCase(); if(need.has(k)) map[k]=line.slice(i+1);}}
  catch(e){note.innerHTML=esc(t('txtBad'))+' '+pickBtn(); return;}
  const n=Object.keys(map).length; if(!n){note.innerHTML=esc(t('txtNoIni')(f.name))+' '+pickBtn(); return;}
  TXOWN={map,lang:'',t:f.lastModified,saved:new Date().toISOString()}; await idbPut('scbt_texts',TXOWN);
  toast(t('txtSaved')(n)); if(TXMI!=null) showText(TXMI);}
$('txtClose').addEventListener('click',()=>$('txtDlg').close());
$('txtDlg').addEventListener('click',e=>{if(e.target.id==='txtPick') $('fileIni').click();});
$('fileIni').addEventListener('change',e=>{const f=e.target.files[0]; e.target.value=''; pickedIni(f);});

/* ---------- common ---------- */
function empty(){body.innerHTML=`<p class="empty">${t('emptyHit')} <button class="btn" type="button" id="resetBtn">${t('reset')}</button></p>`;}
function resetFilters(){qEl.value=''; ['fArt','fOrg','fSys'].forEach(id=>{MS[id].sel.clear(); msRender(id);}); fOwned.value='all'; onlyMis.checked=true; save(LS.onlyMis,true); render();}
function syncMoreN(){const n=(sel('fSys').size?1:0)+(fOwned.value!=='all'?1:0)+(VIEW==='bp'&&!onlyMis.checked?1:0); $('fMoreN').textContent=n?'('+n+')':'';}
function render(){
  document.querySelectorAll('.views [data-v]').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.v===VIEW)));
  $('onlyMisBox').classList.toggle('hide',VIEW!=='bp'); fSort.classList.toggle('hide',VIEW!=='mis');
  $('filters').classList.toggle('hide',VIEW==='list'); $('logBar').classList.toggle('hide',VIEW!=='list');
  $('vnList').textContent=nf(Object.keys(LIST.mis).length);
  syncMoreN(); if(VIEW==='bp') renderBp(); else if(VIEW==='mis') renderMis(); else{renderLog(); renderList();}}
function counts(){$('vnBp').textContent=nf(B.length); $('vnMis').textContent=nf(M.length);
  $('footStat').textContent=t('stat')(nf(B.length),nf(M.length),RAW.stand||'–');}
function applyI18n(){document.querySelectorAll('[data-i18n]').forEach(el=>{el.textContent=t(el.dataset.i18n);});
  document.querySelectorAll('[data-i18n-ph]').forEach(el=>{el.placeholder=t(el.dataset.i18nPh);});}

/* ---------- events ---------- */
let qt=null;
qEl.addEventListener('input',()=>{clearTimeout(qt); qt=setTimeout(()=>{cap=100; render();},150);});
['fArt','fOrg','fSys'].forEach(id=>$(id).addEventListener('mschange',()=>{cap=100; render();}));
[fOwned,fSort].forEach(el=>el.addEventListener('change',()=>{cap=100; render();}));
onlyMis.addEventListener('change',()=>{save(LS.onlyMis,onlyMis.checked); render();});
$('fMoreBtn').addEventListener('click',e=>{const on=$('filters').classList.toggle('showmore'); e.currentTarget.setAttribute('aria-expanded',on?'true':'false');});
document.querySelector('.views').addEventListener('click',e=>{const b=e.target.closest('[data-v]'); if(!b||b.dataset.v===VIEW) return;
  VIEW=b.dataset.v; save(LS.view,VIEW); cap=100; render();});
body.addEventListener('click',e=>{if(e.target.id==='resetBtn') return resetFilters(); if(e.target.id==='moreBtn'){cap+=100; render(); return;}
  const a=e.target.closest('[data-act]'); if(!a) return; const k=a.dataset.k, en=LIST.mis[k];
  switch(a.dataset.act){
    case 'want': wantToggle(+a.dataset.bi); break;
    case 'keep': keepToggle(+a.dataset.mi); break;
    case 'unwant': {const bi=BIDX[a.dataset.n]; if(bi!=null) wantToggle(bi); else{delete LIST.want[a.dataset.n]; listSave(); render();} break;}
    case 'plus': if(en){en.m=(en.m||0)+1; listSave(); render();} break;
    case 'reset': if(en){en.t=now(); en.m=0; listSave(); render();} break;
    case 'drop': if(en){delete LIST.mis[k]; listSave(); toast(t('removed')(k.split('|')[3]||k)); render();} break;
    case 'text': showText(+a.dataset.mi); break;
    case 'tobp': VIEW='bp'; save(LS.view,VIEW); render(); break;}});
body.addEventListener('change',e=>{const k=e.target.dataset&&e.target.dataset.note; if(k==null||!LIST.mis[k]) return; LIST.mis[k].note=e.target.value.trim(); listSave();});
$('logRead').addEventListener('click',logFromDir);
$('logDir').addEventListener('click',logPick);
$('fileLogs').addEventListener('change',e=>{const l=[...e.target.files]; e.target.value=''; if(!l.length) return; const dir=(l[0].webkitRelativePath||'').split('/')[0];
  if(TESTDIR.test(dir)){LOGMSG=t('logTest')(dir); renderLog(); return;} logRun(()=>logScan(logsOfList(l),dir,false));});
// Groups and rows draw their content when they open; the open state survives a redraw.
body.addEventListener('toggle',e=>{const d=e.target; if(!d.dataset||!d.dataset.k) return; const k=d.dataset.k;
  if(!d.open){OPEN.delete(k); return;} OPEN.add(k); const box=d.querySelector(':scope>.gbody,:scope>.rbody'); if(!box||box.innerHTML) return;
  if(d.dataset.bi!=null){const bi=+d.dataset.bi; box.innerHTML=bpBody(bi,BPM[bi].filter(misOk));}
  else if(d.dataset.mi!=null){const h=misHits().find(x=>x.mi===+d.dataset.mi); if(h) box.innerHTML=misBody(h);}
  else if(k[0]==='a'){const c=k.slice(1); box.innerHTML=artBody(bpHits().filter(h=>B[h[0]][1]===c),c);}
  else if(k[0]==='s'){const [c,s]=k.slice(1).split('|'); box.innerHTML=subBody(bpHits().filter(h=>B[h[0]][1]===c&&(B[h[0]][2]||'')===s),c,s);}
  else if(k[0]==='g'){const [c,s,g]=k.slice(1).split('|'); box.innerHTML=rowsBody(bpHits().filter(h=>B[h[0]][1]===c&&(B[h[0]][2]||'')===s&&(B[h[0]][5]||'')===g));}
  else if(k[0]==='o'){const o=k.slice(1), list=misHits().filter(h=>M[h.mi][0]===o); sortOrg(list); box.innerHTML=list.map(h=>misRow(h,false)).join('');}},true);
// Owned blueprints or reputation changed in another tab or in the cockpit.
window.addEventListener('storage',e=>{if(e.key===LS.owned){OWNED=load(LS.owned)||{}; render();}
  if(e.key==='sc_cockpit_ruf'||e.key==='scha_rep_v1'){REP=rufState(); render();}});
// Inside the cockpit the planner runs in the same page (no storage event): look on focus and once a minute.
function ownedCheck(){const o=load(LS.owned)||{}; if(JSON.stringify(o)!==JSON.stringify(OWNED)){OWNED=o; render();}}
window.addEventListener('focus',()=>{ownedCheck(); logAuto();});
setInterval(()=>{ownedCheck(); logAuto();},60000);
$('langBtn').addEventListener('click',e=>{const lb=e.target.closest('[data-lang]'); if(!lb||lb.dataset.lang===LANG) return;
  LANG=lb.dataset.lang; save(LS.lang,LANG); root.setAttribute('data-lang',LANG); root.setAttribute('lang',LANG);
  applyI18n(); buildFilters(); counts(); render();});
$('themeBtn').addEventListener('click',()=>{const next=root.getAttribute('data-theme')==='dark'?'light':'dark'; root.setAttribute('data-theme',next); save(LS.theme,next);});

/* ---------- init ---------- */
(function init(){const th=load(LS.theme); if(th) root.setAttribute('data-theme',th);
  root.setAttribute('data-lang',LANG); root.setAttribute('lang',LANG);
  applyI18n(); buildFilters(); counts(); render(); logAuto();})();
/*FH_JS*/
</script>
<!--FH_DIALOG-->
</body>
</html>
"""
