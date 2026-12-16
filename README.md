# StarCitizen Bauplan-Planer (Blueprint Planner)

A single-file, offline HTML tool that lists **every craftable Star Citizen blueprint**, shows the materials each one needs, and builds an exportable **procurement list** from your selection — layout and workflow mirror the [StarCitizen Wikelo-Planer](https://github.com/Jaegerfeld/StarCitizen-Wikelo-Planer).

**🌐 Online version:** in the SC Cockpit: https://jaegerfeld.github.io/sc-cockpit/#/werkstatt/bauplan · single page: https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/app.html
*(German README: [README.de.md](README.de.md))*

## Features

- **Full catalog** of all craftable blueprints from [star-head.de](https://star-head.de) and the game data (~1640), each with its recipe (material × quantity, minimum quality). Since 1.13.0 the origin comes from the game data (`py werkzeuge/spieldaten/bauplan_quellen_bauen.py --p4k "<…\StarCitizen\LIVE\Data.p4k>"`, rebuild on each patch and commit `bauplan_quellen.json`): organisation, system, minimum rank, contract titles and pool size, checked against the reputation from the trade planner and the cockpit.
- **Wikelo-style layout:** enter the resources you already have on the **left**, pick blueprints on the **right**.
- **Two-level category filter with multi-select:** class (Armor, Helmets, FPS weapons, Ship weapons, Ship components, Tools …) → dependent subclass (Light/Heavy Armor, Pistol, Rifle …); size, grade and class too – tick several values each. *(Category labels are in German even in EN mode; blueprint and material names come from star-head in English.)*
- **Owned blueprints from Game.log:** reads the blueprints you received from the game logs (English game or German translation), locally in the browser; tick others by hand, filter by owned / not owned.
- **Selected only:** a toggle in the filter bar shows just your selected blueprints; the other filters still apply.
- **Tile images:** thumbnails from the [Star Citizen Wiki](https://starcitizen.tools/) and the [German Star Citizen wiki](https://star-citizen.wiki/) (linked, images and game content © CIG); own captures in `bilder/` take precedence – format in [`bilder/LIESMICH.md`](bilder/LIESMICH.md) (German). Offline, tiles show no image.
- **Procurement list:** material needs summed across your selection, minus your stock ("still needed"); export as text/CSV, save state as JSON.
- **SCDL import (optional):** also load owned blueprints from the [SC-Deutsch-Launcher](https://sc-deutsch.de) export (`sc_bp_erledigt.json`) to mark what you already have.
- Bilingual (DE/EN), light/dark, localStorage persistence.
- **Daily data:** the online version is rebuilt every day (GitHub Actions, 05:00 UTC). The in-app button "Load latest build (GitHub)" fetches that build's `data.json` from GitHub Pages — also from an offline copy — instead of hitting star-head directly.

## Usage

- **Just use it:** open the online version above, or double-click `SC_Bauplan_Planer.html` (works fully offline).
- **Rebuild with fresh data:** run `Bauplan_Planer_aktualisieren.bat` (Windows) / `.sh` (Linux) / `.command` (macOS), or:
  ```
  python bauplan_planer_bauen.py
  ```
  This fetches the blueprints from star-head.de and bakes them into `SC_Bauplan_Planer.html`. Only the Python standard library is required.

## How it works

`bauplan_planer_bauen.py` pulls `https://api.star-head.de/blueprint`, maps each item to a class/subclass via `bauplaene_spiel.json` (game data), and bakes everything as JSON into a self-contained HTML file. All UI logic lives in that HTML.

## Data & credits

- Blueprints / recipes: **star-head.de**
- Blueprint origin and, from 1.14.0, where each ore is mined: **Star Citizen game data** (`Game2.dcb` and object containers; `py werkzeuge/spieldaten/erze_bauen.py --patch <patch> --p4k "<…\StarCitizen\LIVE\Data.p4k>"`, rebuild on each patch and commit `erze_spiel.json`); four location-bound ores from the own guides
- Names, categories and blueprints missing at star-head: **Star Citizen game data** (`bauplaene_spiel.json`, rebuild on each patch: `py werkzeuge/spieldaten/bauplaene_bauen.py --p4k "<…\StarCitizen\LIVE\Data.p4k>" --patch <version>`)
- Effect of material quality on ship parts and their normal values: **Star Citizen game data** (`qualitaet_spiel.json`, rebuild on each patch: `py werkzeuge/spieldaten/qualitaet_bauen.py --p4k "<…\StarCitizen\LIVE\Data.p4k>" --patch <version>`). This page does not use the file yet; a copy each belongs in the Ship Purchase Planner and the Trade Planner
- Owned-blueprint import format: SC-Deutsch-Launcher `sc_bp_erledigt.json`

Recipes and prices are patch-dependent. This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved. All sources with their terms: [QUELLEN.md](QUELLEN.md).

## License

BSD-3-Clause — see [LICENSE](LICENSE).
