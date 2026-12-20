# Changelog

All notable changes to this project. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), versions follow [SemVer](https://semver.org/). German version: [CHANGELOG.md](CHANGELOG.md).

## [1.22.0] – 2026-12-20

### Added
- **Blueprint Tracker: mission text and place.** Every mission now has **“📄 Mission text”**, in the Blueprints, Missions and My list views. The button opens the description from the game in a window; a mission with several texts shows them as variants one below the other. 540 of the 545 missions have a text.
- **“📍 Offered in”** names where the game offers a mission, for example “Hurston and surroundings (Stanton)”, “Levski (Nyx)” or “the whole Nyx system”. The text window lists every place the game data give for it (Lagrange points, moons, stations). It comes from the game data (a condition of the contract) and covers 343 missions; it is not yet checked in the game. The search finds these places too.
- Where a mission had no system so far, the tracker now takes it from this place: 36 of the 150 missions with “system open” now have a system, in the filter as well.
- The texts are built in as the English originals (© Cloud Imperium Games). On the German page the tracker can show the texts of a translation.
- Kept missions stay valid: a mission's key does not change.

## [1.21.0] – 2026-12-20

### Changed
- **Blueprint Tracker: finer grouping.** Below each type you can now open the sub-types, for example "heavy armor" or "power plant". A type with a single sub-type skips this level. Ship components are grouped below that by grade (A to D, then Bespoke and no grade), sorted by size within a grade. Size and grade are shown on every component, for example "S2 · A".
- The search now also finds types and sub-types. "Power plant", for example, shows all 75 power plants.

## [1.20.0] – 2026-12-20

### Added
- **Blueprint Tracker – my list:** a third tab “My list” next to “Blueprints” and “Missions”.
  - **“☆ I want this”** on a blueprint keeps it as wanted, together with every mission that can give it. **“＋ keep”** keeps a single mission.
  - The list shows the state at the top, for example “3 wanted blueprints · 1 owned · 9 missions kept”. Each mission shows which wanted blueprints it was kept for and which of them you already own.
  - **Ticked off from Game.log:** “📜 Read Game.log” finds accepted and completed contracts by their id from the game data. A kept mission shows “▶ accepted” while it is open in the current log, and “✓ completed n×” from the moment you kept it. Abandoned and failed contracts do not count. The log folder is the same as in the planner and the cockpit. While you play, the page reads new lines when you come back to it.
  - **By hand:** “＋1 done”, “reset”, a note per mission, “✕ remove”. Without a log folder everything works by hand.
  - Once you own every wanted blueprint of a mission, the list says so. It does not remove the mission by itself.

## [1.19.0] – 2026-12-20

### Added
- **Blueprint Tracker:** a new page that shows which mission gives which blueprint. Online as `tracker.html` next to the planner.
  - **Blueprints:** grouped by type and subtype, searchable. Each blueprint lists its missions with organisation, system, minimum rank and “1 of n in the pool”.
  - **Missions:** per mission the blueprints it can give and how many of them you already own, sortable by “most missing blueprints”.
  - **Filters:** type, organisation, system, owned or missing, “with mission only”.
  - The tracker reads owned blueprints and your reputation stand from the planner and the reputation tab in the same browser.
  - The data come from Star Citizen 5.0: 545 missions for 800 blueprints.

## [1.18.1] – 2026-12-20

### Changed
- **More precise blueprint sources.** Where the game data name the contractor, the title or the system only indirectly, the planner now takes them from the record of the contractor or of the contract generator. 104 source entries now show the organisation, 124 the system. The placeholder “[Contractor]” is replaced everywhere by the real contract titles, for example “Bleeding Edge Tech”, “Turning the Tables” and “Upgrade Grab” for Bit Zeros. Where the game picks one of several titles at random, all of them are listed.
- The source file now also holds a list of the missions with their contract ids. This is the basis for the upcoming Blueprint Tracker.

## [1.18.0] – 2026-12-19

### Changed
- **Game data of Star Citizen 5.0.** Blueprints, sources and mining locations now come from patch 5.0.0. 87 blueprints are new, now 1,720 in the game. A source is known for 800 items, up from 703. “Calculate with quality” uses the base values of 5.0: the shield strength of 62 shields and the aim-assist range of 11 radars have changed.
- **New category “Weapon attachments”** with optic, barrel attachment and underbarrel. The 27 new attachments in 5.0 (scopes, suppressors, flashlights) would otherwise have shown under “Magazines”.
- **Mining gadgets** (BoreMax, OptiMax, Okunis, Sabir, Stalwart, Waveshift) can be crafted from 5.0 and show under “Tools → Mining gadget”.

## [1.17.1] – 2026-12-15

### Changed
- **Starts in your browser's language.** On the first visit the page now appears in the language of your browser: German for a German browser, otherwise English. A choice with **DE | EN** still applies and stays saved.

## [1.17.0] – 2026-12-15

### Added
- **“What's new?” in English.** In the English view the changelog now reads in English, all versions back to 1.0.0. The link at the bottom leads to the English file on GitHub.

## [1.16.1] – 2026-12-15

### Changed
- **English view:** the footer with the number of blueprints follows the language, and two hints on buttons are now in English too.

## [1.16.0] – 2026-12-15

### Added
- **56 more blueprints in the catalog,** now 1,641. They are in the game data but missing at star-head.de: mining modules, fuel nozzles, ore containers, the Monolith, Palatino and Corbel armor in more colours, weapons in “Raider Camo” and more.

### Changed
- **Names as in the game.** Blueprints that used to carry raw names such as `item_Name_GRIN_utility_medium_arms_03_05_16` now have their proper name, here “Strata Arms Levski Edition”. That also lets the planner recognise them in the Game.log.
- **Categories from the game data.** About 50 blueprints are now in the right category instead of under “Other” or “Other weapon”. The SC-Deutsch-Launcher is no longer needed for this either.

### Fixed
- **FoxFire:** the recipe listed Tungsten twice and Laranite; according to the game data Torite, Tungsten and Beryl are correct.

## [1.15.0] – 2026-12-15

### Added
- **Owned blueprints from the Game.log.** One click on **Read from Game.log** above the catalog, and the planner knows which blueprints you have. It reads all logs of the game, in English or with the German translation, only on your computer. It takes over the log folder from the trade planner and the player cockpit. While the page is open, new blueprints are added by themselves (Chrome, Edge).
- **“I have it” on every tile.** Use it to mark blueprints by hand, for example if old logs are gone.
- Owned blueprints the catalog does not know are now shown as a list.

### Changed
- The SC-Deutsch-Launcher is no longer needed. The import of its file is now under **More**; a list already read in is kept.

## [1.14.1] – 2026-12-10

### Changed
- **Rank names always in the English original.** In the origin of a blueprint (“from rank …”) the rank is now in English in the German view too, as in the game (for example “Jr. Contractor” instead of “Auftragnehmer Junior”) – in line with trade planner 1.65.0, no more mix of German and English names.

## [1.14.0] – 2026-12-07

### Added
- **Where to mine?** (concept “Ore deposits from the game data”, decisions E1–E6 of 7 Dec 2026). Below every material in the procurement list there is a foldout row “⛏ Mining”: ship, ROC or hand, plus the places per system (planets, moons, Lagrange points, asteroid fields) with the share of rock types that contain the ore. Equivalent Lagrange points of a planet are listed together (“ARC L1–5”). 35 of the 36 materials have a place; Pressurized Ice is not a mining ore.
- The new script `werkzeuge/spieldaten/erze_bauen.py` reads the deposits and rocks from `Game2.dcb` and their places from the object containers in `Data.p4k`. It writes `erze_spiel.json` (patch 4.10.3: 45 deposits, 80 places, 37 ores).
- Carinite, Jaclium, Saldynium and Sadaryx are in no object container; they come by hand from our own guides (Hathor OLP, QV Breaker Stations) and are marked “own guide”.
- If the patch of the file does not match the trade planner's game version, the build uses it anyway and warns.

### Known
- The number is a frequency among the rocks, not a yield and not a quality. Quality distributions per system follow later (E4).
- Two deposits (`HPP_Lagrange_G`, `HPP_Lagrange_Occupied`) are not tied to a fixed place and are missing.
- “Terminus (Ring)”: the container of Terminus names the deposit of the Yela ring; whether Terminus has the same ring has not been checked in the game.
- Checked in the browser (DE, EN), not in the game.

## [1.13.2] – 2026-12-06

### Changed
- The fan notice now uses the wording CIG requires for fan works (Fankit Agreement, section 2.7: “This site is not endorsed by or affiliated with …”) instead of a sentence of our own; it names the rights holders Cloud Imperium Rights LLC and Ltd.

## [1.13.1] – 2026-12-06

### Changed
- Sources brought up to date: new file `QUELLEN.md` (data, pictures, fonts); the README names the game data and the wiki API. Footer with a fan notice in the wording of the RSI terms of service and a link to the sources.
- Picture note: the 78 pictures from the German Star Citizen wiki now carry its name instead of “starcitizen.tools”; pictures and game content remain © CIG.

## [1.13.0] – 2026-12-06

### Added
- **Blueprint origin from the game data** (concept “Blueprint origin”, decisions B1–B5 of 6 Dec 2026). The new script `werkzeuge/spieldaten/bauplan_quellen_bauen.py` reads from `Game2.dcb` which contract rewards which blueprint pool and writes `bauplan_quellen.json` (patch 4.10.3: 1,741 contracts, 127 pools, an origin for 662 blueprints of the catalog – all 644 with a star-head source and 18 more). The tile shows the origin summarised by organization · system · minimum rank, with the number of contracts and the size of the pool (“1 of 16 in the pool”) instead of “100%”; expanded it shows all groups with the contract titles. Titles that star-head only delivered as raw keys (for example `Foxwell_DefendEntitesAndEscort_H_Title`) are now readable.
- **Matched with your reputation:** if the same browser holds a reputation state (the cockpit's summary or the last alignment in the trade planner), the group says “✓ unlocked” or “≈ n XP to go”; the same origin puts unlocked groups first.
- star-head remains the fallback: if an origin is missing in the game data, the star-head source is shown with “according to star-head – not found in the game data”.
- `p4k.py` and `dcb.py` as copies from the trade planner.

### Known
- Whether a contract draws exactly one blueprint from the pool and leaves out those already learned has not been checked; that is why there is no percentage of our own.
- 49 pools have no contract in the contract generators; where they are rewarded has not been looked into yet.
- Checked in the browser (DE, EN, phone width) with test reputation, not in the game.

## [1.12.0] – 2026-12-02

### Added
- **What is missing as reminders (rest of stage G3):** a switch in the procurement list, only in the player cockpit because only there are reminders kept. Every missing material becomes a reminder: “Iron: 140 cSCU to go · Blueprint Planner”, with the cheapest place to buy (place and system) and price (aUEC/SCU × amount / 100) from the trade planner's published data. For 15 of the 23 materials there is a place to buy. The reminders are under “To do” and at the place to buy in the cargo ledger. They follow the list like the component planner's purchase reminders (`SCData.syncAuto`): new ones are added, covered ones disappear, ticked ones stay. Switching it off removes the open reminders.

## [1.11.0] – 2026-12-01

### Added
- **Include inventory (stage G3 of the “items” concept):** the procurement list reads the inventory of the trade planner or cockpit (`sc_inventar_v1`, same origin jaegerfeld.github.io, in the cockpit the same storage). New column **Inventory**, the places per material, and what is **still** needed takes inventory and your own stock into account together. This also applies to the text and CSV export.
  - Quality: a band counts for a minimum quality if its lower bound reaches it. Rows of the same material share the stock, the highest minimum quality takes the best bands first, nothing counts twice. Entries without a band stand next to it as “+N without quality” if there is a real minimum quality.
  - **Q≥1** (1,371 recipe rows) counts as “any quality”, otherwise the band 0–399 would not count. There is a real minimum quality only at Q≥500 (9 rows).
  - Switch **Include inventory** (default: on); it appears as soon as there is an inventory. Changes in the inventory show up at once, also from another tab.

## [1.10.0] – 2026-11-30

### Changed
- **After loading you can see what was loaded.** Next to the filter “owned”, after the SCDL import it says “✓ Owned from “sc_bp_erledigt.json” (30.11., 21:10): … recognised”, next to **Load** “✓ Loaded: “SC_Bauplan_Zustand.json” (…)”. Both stay after reloading the page; an unreadable file is listed there with ⚠ and its name. No browser shows a full path; what you see is the file name.

## [1.9.2] – 2026-11-26

### Changed
- **This tool's address now redirects to the SC Cockpit.** The Blueprint Planner has moved into the [SC Cockpit](https://jaegerfeld.github.io/sc-cockpit/): Workshop (Blueprints). If you open https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/, you land in the matching area there; online your data is the same because cockpit and tool use the same browser storage.
- This page itself can still be reached: https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/app.html. Nothing has changed in the tool.

## [1.9.1] – 2026-11-22

### Fixed
- English view: categories and subcategories (filters, group headings, label on the tile) and the placeholder in the search field now appear in English; the search finds both languages. The data stays German, saved filters remain valid.

## [1.9.0] – 2026-11-21

### Added
- **“Manual + how-to” button in the header** (before “What's new?”): opens a dialog with tabs – quick guide, step-by-step tutorials and questions – in German and English; it follows the language setting even while it is open. The texts are in `ANLEITUNG.md` and `MANUAL.md` and are baked into the page like the changelog, so they also work in the offline copy.
- Shared header kit 4 (`kopfzeile.py`, byte-identical in all five tools); the small Markdown reader now also knows numbered lists.

## [1.8.2] – 2026-11-10

### Changed
- **“More tools” now also lists the new ship purchase planner.** The shared files `kopfzeile.py` and `sc_design.py` now apply to five tools.

## [1.8.1] – 2026-11-01

### Changed
- **Comments and docstrings** follow the standard of [situation-report](https://github.com/Jaegerfeld/situation-report): a header block with author, license and purpose in every source file, English docstrings in Google style with `Args`/`Returns`/`Raises`, `#:` comments on constants, one sentence above every JavaScript function of the page. Nothing changes in behaviour.
- New file `CONTRIBUTING.md` with the shared rules of all four SC tools (checks, comments, versions, shared files).

## [1.8.0] – 2026-11-01

### Added
- **Shared design** of all four SC tools in `sc_design.py` (identical in all four repositories, like `kopfzeile.py`): colours for light and dark, fonts (Rajdhani for headings, Exo 2 for text), buttons, input fields, focus frames, delete button style.
- **Phone and tablet:** on narrow screens (below 920 px) tools with several areas show tabs at the top instead of columns side by side; the main content comes first. On touch devices buttons, fields and checkboxes are at least 44 px. No more sideways scrolling at 390 px width; wide tables only scroll inside their frame.
- More compact header on the phone: the one-liner is cut to two lines, “More tools” folds out.
- Tabs on the phone: **Catalog · Procurement (number) · Stock**. On the phone “More filters” shows and hides size, grade, class, owned and sorting.

### Changed
- “Save” and “Load” (selection & stock) are now at the procurement list instead of in the header.
- Fonts as in the other tools: headings Rajdhani, text Exo 2 (previously the other way round).

## [1.7.0] – 2026-11-01

### Added
- **“What's new?”** in the header: shows this changelog in a dialog, with the current version in the title and a link to the file on GitHub. The text is taken from `CHANGELOG.md` at build time and also works in the offline copy. Close it with Esc, a click outside or ✕.

### Changed
- **Uniform header** in all four SC tools (blueprint, Wikelo and trade planner, screenshot reader): kicker, title with version, one-liner, action row (language DE | EN with the active language visible, light/dark, “What's new?”, tool actions, “Load latest build”), a separate row “More tools” with the same targets in the same order, data line. The source is `kopfzeile.py`, identical in all four repositories.
- The version is now next to the title; the header has a one-liner like the other tools.

## [1.6.0] – 2026-11-01

### Changed
- **Multiple choice in the filters** category, subcategory, size, grade and class: every field folds out a list with checkboxes, for example “armor + helmets” or “S1–S3”. Without a tick “all” applies. The field names the selection (“Armor, Helmets”, from three entries on “S1 +2”) and gets a coloured border. Subcategories are grouped by category and follow the choice of category; if a category is deselected, its subcategories drop out of the selection. “Clear selection” at the top of every list; close with a click outside or Esc.
- “all / owned only” and the sorting remain single choice.

## [1.5.0] – 2026-11-01

### Added
- **Pictures in the tiles:** every tile shows a small picture of the item (72 × 72 px). The source is the preview picture from the **Star Citizen Wiki**, matched through the game ID (`gameId`) from star-head; the pictures are only linked, not copied into the repository. State of the first run: 1,312 of 1,585 blueprints with a picture. Armor parts (core/arms/legs) mostly show the picture of the whole set.
- **Your own pictures** in the folder `bilder/` (`<gameId>.webp`) take precedence over the wiki; format and credits in `bilder/LIESMICH.md`. The build writes the work list `bilder_fehlend.csv` with all blueprints without a picture.
- Pictures only load when scrolled into view; if a picture does not load (for example offline), the tile stays without a picture frame. Source note in the tooltip and in the footer.

### Changed
- The build remembers the wiki matches in `data.json` (`imgCache`) and afterwards only asks for new items; where there is no picture it looks again after 7 days, hits are refreshed after 30 days (at most 150 per run).

## [1.4.0] – 2026-11-01

### Added
- **“selected only” switch** in the filter bar: limits the catalog to the chosen blueprints, with the number in the switch. The other filters (search, category, size …) still apply; if they hide chosen blueprints, the catalog says so and offers “Reset filters”. Without a selection the switch is locked; if the last selection is removed, it turns itself off. The state stays saved in the browser.

## [1.3.1] – 2026-10-25

### Added
- Header: links to the **trade planner** and the **guide overview** (jaegerfeld.github.io/sc-guides), so that you can get back to the overview page from every planner.

## [1.3.0] – 2026-10-25

### Changed
- **Updates run through GitHub:** the online version is rebuilt daily (05:00 UTC) with GitHub Actions; next to the HTML this creates a `data.json` with the same data.
- **Button “Refresh” → “Load latest build (GitHub)”:** loads the `data.json` of the last build from GitHub Pages instead of `api.star-head.de/blueprint` directly from the browser. That spares the community API (one request per day instead of one per click). It also works from the offline copy. It tells you if you are already up to date.
- The filter “alle Erworben” is now called “alle” (DE) and “all” (EN) – it means all blueprints, whether owned or not.

## [1.2.0] – 2026-09-27

### Added
- **Classification of components/weapons** (size · grade · class, for example “S1 · A · Civilian”) from the star-head description — shown on every tile and filterable through three new **filters** (size, grade, class).
- **Switch button** in the header to the [Wikelo resource planner](https://jaegerfeld.github.io/StarCitizen-Wikelo-Planer/) (and back).

### Changed
- The **procurement list** is now **above** the available resources and can be scrolled (at most about ⅓ of the screen height) — you need the list more often than the stock input.
- **Save/Load** (state) moved to the central header next to “Refresh” and named clearly.
- Category filter renamed to “Category/Subcategory” (frees “Class” for the component class).

## [1.1.0] – 2026-09-27

### Changed
- **Catalog (right column) as a grid of tiles/cards** instead of a list of rows — looks like the Wikelo planner: responsive grid (auto-fill), each card with name + subclass badge, recipe chips, source and a “+” button at the bottom; coloured accent on the left (selected = teal, owned = green).

## [1.0.0] – 2026-09-27

### Added
- First version of the **SC Blueprint Planner** (standalone HTML, runs offline).
- Catalog of all craftable blueprints from [star-head.de](https://star-head.de) (~1585) with recipe (material × amount, minimum quality) and source contract.
- **Layout like the Wikelo planner:** enter the available resources on the left, choose the blueprints on the right.
- **Two-level category filter:** class (armor, helmets, FPS weapons, ship weapons, ship components, tools …) → dependent subclass (light/heavy armor, pistol, rifle …).
- Filter “owned only / not owned only” after importing your own blueprints.
- **Procurement list:** material needs added up over the selection, minus your stock (“still needed”); export as text/CSV, state as JSON.
- **SCDL import:** read in owned blueprints from the SC-Deutsch-Launcher (`sc_bp_erledigt.json`) and mark them.
- Bilingual (DE/EN), light/dark, in-app refresh (reload blueprints live), kept in localStorage.

[1.1.0]: https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer/releases/tag/v1.1.0
[1.0.0]: https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer/releases/tag/v1.0.0
