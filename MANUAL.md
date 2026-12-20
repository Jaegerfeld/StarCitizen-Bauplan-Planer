# SC Blueprint Planner – Manual

## Quick guide

The Blueprint Planner lists all craftable Star Citizen blueprints with recipe and source. You pick blueprints and get a procurement list with the total material needs.

### Areas

- **Header:** language **DE | EN**, **Light / Dark**, **What’s new?** (changelog) and **Load latest build (GitHub)**. Until you choose one, the page follows your browser's language.
- **Catalog** (right): one tile per blueprint with image, subcategory, size · grade · class, recipe chips (quantity × material, **Q≥** = minimum quality) and origin: a line “Source: organisation · system · from rank · contracts · 1 of n in the pool” that folds out into all groups and contract titles. If you aligned your reputation in the trade planner or the cockpit, it says “✓ unlocked” or “≈ n XP to go”.
- **Filter bar:** search field (name, material, category, size such as `s2`), plus **all categories**, **all subcategories**, **all sizes**, **all grades**, **all classes**. Each field opens a checkbox list, and you can tick several values. With nothing ticked, "all" applies.
- **all / owned only / not owned only:** filters by the blueprints you have.
- **Owned blueprints** (since 1.15.0, above the selection bar): **📜 Read from Game.log** takes your blueprints from the game logs; afterwards the button is called **🔄 Read logs again**. Under **More** you choose another log folder or import an SCDL file. Owned blueprints the catalog does not know are listed below.
- **I have it** (on every tile): marks a blueprint as owned by hand or removes the mark.
- **Name A–Z / fewest materials:** sort order of the catalog.
- **selected only:** shows only your selected blueprints. The other filters still apply.
- **Selection bar** (above the catalog): your selected blueprints with **−**, **+** and **✕**.
- **Procurement list** (top left): **Material** and **need**. Once you enter stock, the column **left** is added.
- **Where to mine?** (from 1.14.0): under each material, “⛏ Mining” names the kind (ship, ROC, hand) and the three best places. Unfolded, it lists all places per system. The number is the share of rock types at the place that contain the ore; it says nothing about yield or quality. Equal Lagrange points of one planet are grouped (“ARC L1–5”). Carinite, Jaclium, Saldynium and Sadaryx come from the own guides (“own guide”).
- **Inventory** (from 1.11.0): if you keep an inventory in the trade planner or the player cockpit (Cargo → Inventory), the procurement list shows the column **Inventory** and under each material where it is (e.g. “Levski 20 · Area 18 10”). **left** counts the inventory and your stock here together. With a minimum quality (Q≥500) a quality band counts only when its lower bound reaches it; entries without a band then appear as “+N without quality” and do not count. Q≥1 means any quality. The switch **Include inventory** turns it off.
- **Missing as reminders** (from 1.12.0, only in the player cockpit): turned on, every material still missing appears in the cockpit under **To do**, with the cheapest buy place and price from the trade planner (15 of the 23 materials have one), and in the cargo ledger at that place. The reminders follow the list by themselves: new gaps are added, covered ones go; ticked ones stay ticked.
- **Available resources** (bottom left): enter what you already own. **reset** sets everything back to 0.

### Frequent actions

- Select a blueprint: enter the quantity in the field at the bottom of the tile, then click **+**.
- Share the list: **📋 Copy**, **⬇ .txt** or **⬇ .csv**.
- Keep selection and stock: under **Selection & stock** click **💾 Save** (JSON file), and bring it back later with **📂 Load**.
- More results: click **… show N more** at the bottom of the catalog.

### Data and storage

- Recipes come from [star-head.de](https://star-head.de); blueprints missing there, names and categories come from the game data (since 1.16.0, `bauplaene_spiel.json`). The origin comes from Star Citizen's game data: which contract gives a blueprint from which pool (`bauplan_quellen.json`, rebuilt on each patch). “1 of 16 in the pool” means the contract gives one blueprint from a pool of 16; whether blueprints you already know are left out is not verified. Without an origin in the game data, the star-head source is shown with “according to star-head”. The data depends on the patch, so check it in game.
- Images come from the [Star Citizen Wiki](https://starcitizen.tools/) and are loaded from there when you view them. Offline, the tiles show no images.
- The page also works as an offline copy (`SC_Bauplan_Planer.html`) with the data built in.
- **Load latest build (GitHub)** fetches the data set that is built every day. If you already have it, the page tells you.
- Selection, stock, owned blueprints, language, light/dark and the **selected only** toggle are stored only in your browser (localStorage). Search and filters are not stored.

## Tutorial: Plan materials

Goal: you want to craft two armor pieces and find out which materials you still need.

1. Open the planner. On a phone, tap the **Catalog** tab at the top.
2. Click **all categories** and tick **Armor**. Click next to the list to close it.
3. Narrow it down further with **all subcategories** if you like, for example to **Light armor**.
4. Type the name of the piece into the search field. The number of results is shown on the right of the filter bar.
5. Enter the quantity at the bottom of the tile (default is 1) and click **+**. The blueprint appears in the selection bar above the catalog.
6. Repeat this for the second piece. Use **−** and **+** in the selection bar to change the quantity, and **✕** to remove a blueprint.
7. Look at the **Procurement list** on the left. It adds up **Material** and **need** across all selected blueprints. The same material with different minimum qualities gets separate rows.
8. Under **Available resources**, enter what you already own. Materials your selection needs are highlighted there.
9. The procurement list now shows the column **left**. A **✓** means your stock is enough.
10. Click **📋 Copy** to put the list on the clipboard, or download it with **⬇ .txt** or **⬇ .csv**.

### Tips

- With **selected only**, the catalog shows just your selection. If other filters hide selected blueprints, the catalog offers **Reset filters**.
- Materials are refined commodities. Buy them at refineries or the TDD, or refine them yourself.
- The .csv file has the columns Material, MinQuality, Need, Stock and Left.

## Tutorial: Owned blueprints

Goal: you want to see which blueprints you are still missing and continue on another device.

1. Above the catalog, click **📜 Read from Game.log**. If you already chose a log folder in the Trade Planner or the Player Cockpit, the planner uses that one; the browser asks for permission at most.
2. Otherwise choose the folder **StarCitizen** (or **LIVE** inside it). The planner reads `Game.log` and all backups in `logbackups`. The files stay on your computer.
3. The line next to it shows the progress and then how many blueprints you have and from how many logs.
4. Owned blueprints now carry the badge **✓ owned** and a green left edge. Hover over the badge to see where the mark comes from.
5. If a blueprint is missing because its old log is gone, click **I have it** on its tile.
6. Choose **not owned only** in the filter bar and combine it with category, size or grade. On a phone you find the field under **More filters**. The source line on the tile names the contracts that give the blueprint.
7. Under **Selection & stock**, click **💾 Save**. You get the file `SC_Bauplan_Zustand.json` with selection, stock and owned blueprints.
8. Open the planner on the other device or in another browser and click **📂 Load**. Choose the saved file.
9. Selection, stock and owned blueprints are back.

### Tips

- Blueprints that everyone has from the start always count as owned.
- New blueprints show up by themselves while you play, as long as the page is open and the browser may read the folder (Chrome, Edge). In Firefox you choose the folder every time.
- Your own mark wins over log and file. A new SCDL file only replaces the previous SCDL file.
- Logs of the test server (PTU) do not count.
- **📂 Load** replaces your current selection and stock with the content of the file.
- If a selected blueprint is no longer in the catalog after a data update, it is struck through in the selection bar and not counted in the totals.

## Blueprint Tracker: which mission gives which blueprint?

The Blueprint Tracker is a page of its own next to the planner: <https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/tracker.html>. It shows which missions can give a blueprint. The missions come from the game data.

1. **Blueprints:** The blueprints are grouped by type (armor, helmets, FPS weapons …), below that by sub-type (for example heavy armor, power plant) and for ship components by grade (A to D, sorted by size within). Open the levels, or search by name, type, sub-type, mission or organisation; a search opens every level. Click a blueprint to see its missions with organisation, system, minimum rank and “1 of n in the pool”.
2. **Missions:** This view shows, per mission, every blueprint it can give and how many of them you already own. With “most missing blueprints” the missions that help you most come first.
3. **Filters:** type, organisation, system, “missing only” and “with mission only” (on at the start).
4. **Mission text and place:** **“📄 Mission text”** on every mission opens its description from the game, in all three views. A mission with several texts shows them as variants one below the other. **“📍 Offered in”** names where the game offers the mission, for example “Hurston and surroundings (Stanton)” or “the whole Nyx system”; the text window lists every place the game data give for it. That is what the game data say (a condition of the contract); it is not yet checked in the game. Where the contract itself names no system, the tracker takes it from this place.
   - The texts are built in as the English originals. On the German page the tracker can show the texts of a translation: from the language file you chose in the reputation tab, or choose it in the text window with **“Choose language file”**.

The tracker takes owned blueprints from the planner (tutorial above) and your reputation from the reputation tab. It needs the same browser for that. With a reputation stand the rank shows “✓ unlocked” or “≈ … XP to go”.

### My list

1. Under “Blueprints”, find a blueprint you want, open it and tap **“☆ I want this”**. The tracker keeps the blueprint and every mission that can give it. A single mission you keep with **“＋ keep”**, in both views.
2. The **“My list”** tab shows the kept missions. The state is at the top; each mission shows the wanted blueprints it was kept for.
3. **“📜 Read Game.log”** reads your logs, on your computer only. The first time you choose the folder `StarCitizen\LIVE`; it is the same for the planner and the cockpit. After that a mission shows “▶ accepted” while it is open in the running game, and “✓ completed n×”. Counting starts when you kept it. Abandoned and failed contracts do not count.
4. If something is off, correct it by hand: **“＋1 done”**, **“reset”** (counts anew from now), note, **“✕ remove”**.
5. Whether a blueprint is owned the tracker takes from the planner. Read your logs there or tick it off there. Once every wanted blueprint of a mission is owned, the list says so; you remove it yourself.

Whether a mission really gives you a blueprint is up to the game: a mission gives one blueprint of its pool, “1 of n”.

## FAQ

### Why do some tiles have no image?

Not every item has an image in the wiki. Offline, no images are loaded at all.

### Why does the planner not find all my blueprints?

It only sees what is in the logs. After a reinstall or on a new computer old logs are missing; mark those blueprints with **I have it**. Logs of an English game and of a game with the German translation are recognised. If a blueprint is listed as missing from the catalog, it was recognised, but the catalog does not list it yet, for example shortly after a new patch.

### Do I need the SC-Deutsch-Launcher?

No. If you use it, you can also import its file `sc_bp_erledigt.json` under **More**.

### Why is **selected only** locked?

You have not selected any blueprint yet. When the last selection is removed, the toggle switches itself off.

### Are the recipes correct?

The data comes from star-head.de and depends on the patch. Check quantities and sources in game.

### Do I lose my selection if I clear the browser storage?

Yes. Save it as a file with **💾 Save** first.
