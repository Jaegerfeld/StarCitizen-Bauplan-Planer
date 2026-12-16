# StarCitizen Bauplan-Planer

Ein Standalone-HTML-Tool (offline lauffähig), das **alle craftbaren Star-Citizen-Baupläne** auflistet, den Materialbedarf jedes Bauplans zeigt und aus deiner Auswahl eine exportierbare **Beschaffungsliste** baut — Layout und Bedienung wie beim [StarCitizen Wikelo-Planer](https://github.com/Jaegerfeld/StarCitizen-Wikelo-Planer).

**🌐 Online-Version:** im SC Cockpit: https://jaegerfeld.github.io/sc-cockpit/#/werkstatt/bauplan · Einzelseite: https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/app.html

## Funktionen

- **Kompletter Katalog** aller craftbaren Baupläne von [star-head.de](https://star-head.de) und aus den Spieldaten (~1640), je mit Rezept (Material × Menge, Mindestqualität). Seit 1.13.0 kommt die Herkunft aus den Spieldaten (`py werkzeuge/spieldaten/bauplan_quellen_bauen.py --p4k "<…\StarCitizen\LIVE\Data.p4k>"`, bei jedem Patch neu bauen und `bauplan_quellen.json` committen): Organisation, System, Mindest-Rang, Auftragstitel und Pool-Größe, abgeglichen mit dem Ruf aus Handels-Planer und Cockpit.
- **Layout wie der Wikelo-Planer:** links die **verfügbaren Ressourcen** eingeben, rechts die **Baupläne auswählen**.
- **Zweistufiger Kategoriefilter mit Mehrfachauswahl:** Klasse (Rüstung, Helme, FPS-Waffen, Schiffswaffen, Schiffskomponenten, Werkzeuge …) → abhängige Unterklasse (Leichte/Schwere Rüstung, Pistole, Gewehr …); ebenso Größe, Grade und Klasse – jeweils mehrere Werte ankreuzbar.
- **Erworbene Baupläne aus dem Game.log:** liest erhaltene Baupläne aus den Spiel-Logs (englisches Spiel oder deutsche Übersetzung), lokal im Browser; weitere von Hand markieren, nach erworben / nicht erworben filtern.
- **Nur ausgewählte:** Schalter in der Filterleiste zeigt nur die gewählten Baupläne; die übrigen Filter gelten weiter.
- **Bilder in den Kacheln:** Vorschaubilder aus dem [Star Citizen Wiki](https://starcitizen.tools/) und dem [deutschen Star-Citizen-Wiki](https://star-citizen.wiki/) (verlinkt, Bilder und Spielinhalte © CIG), eigene Aufnahmen im Ordner `bilder/` haben Vorrang – Format siehe [`bilder/LIESMICH.md`](bilder/LIESMICH.md). Offline bleiben die Kacheln ohne Bild.
- **Beschaffungsliste:** Materialbedarf über die Auswahl summiert, abzüglich Bestand („noch benötigt"); Export als Text/CSV, Zustand als JSON.
- **SCDL-Import (optional):** erworbene Baupläne aus dem [SC-Deutsch-Launcher](https://sc-deutsch.de) (`sc_bp_erledigt.json`) einlesen und markieren.
- Zweisprachig (DE/EN), Hell/Dunkel, localStorage-Persistenz.
- **Täglich frische Daten:** die Online-Version wird jeden Tag neu gebaut (GitHub Actions, 05:00 UTC). Der Knopf „Neuesten Stand laden (GitHub)“ in der App holt die `data.json` dieses Builds von GitHub Pages – auch aus einer Offline-Kopie heraus – statt star-head direkt abzufragen.

## Nutzung

- **Einfach benutzen:** die Online-Version oben öffnen oder `SC_Bauplan_Planer.html` doppelklicken (läuft komplett offline).
- **Mit frischen Daten neu bauen:** `Bauplan_Planer_aktualisieren.bat` (Windows) / `.sh` (Linux) / `.command` (macOS) starten, oder:
  ```
  python bauplan_planer_bauen.py
  ```
  Das zieht die Baupläne von star-head.de und backt sie in `SC_Bauplan_Planer.html`. Es wird nur die Python-Standardbibliothek benötigt.

## Wie es funktioniert

`bauplan_planer_bauen.py` lädt `https://api.star-head.de/blueprint`, ordnet jedes Item über `bauplaene_spiel.json` (Spieldaten) einer Klasse/Unterklasse zu und backt alles als JSON in eine einzige HTML-Datei. Die gesamte UI-Logik liegt in dieser HTML.

## Daten & Credits

- Baupläne / Rezepte: **star-head.de**
- Herkunft der Baupläne: **Spieldaten von Star Citizen** (`Game2.dcb`, nur Zahlen, Kennungen und Namen)
- Abbau-Orte der Erze (ab 1.14.0): **Spieldaten von Star Citizen** (`Game2.dcb` und Objektcontainer, `py werkzeuge/spieldaten/erze_bauen.py --patch <Patch> --p4k "<…\StarCitizen\LIVE\Data.p4k>"`, bei jedem Patch neu bauen und `erze_spiel.json` committen); vier ortsgebundene Erze aus den eigenen Guides
- Bildadressen: **Star Citizen Wiki API**, Bilder aus den Wikis (© CIG)
- Namen, Kategorien und bei star-head fehlende Baupläne: **Spieldaten von Star Citizen** (`bauplaene_spiel.json`, je Patch neu: `py werkzeuge/spieldaten/bauplaene_bauen.py --p4k "<…\StarCitizen\LIVE\Data.p4k>" --patch <Version>`)
- Wirkung der Materialqualität auf Schiffsteile und deren Normalwerte: **Spieldaten von Star Citizen** (`qualitaet_spiel.json`, je Patch neu: `py werkzeuge/spieldaten/qualitaet_bauen.py --p4k "<…\StarCitizen\LIVE\Data.p4k>" --patch <Version>`). Diese Seite nutzt die Datei noch nicht; je eine Kopie gehört in den Schiffskauf-Planer und den Handels-Planer
- Import-Format der erworbenen Baupläne: SC-Deutsch-Launcher `sc_bp_erledigt.json`

Rezepte und Preise sind patch-abhängig. This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved. Alle Quellen mit Bedingungen: [QUELLEN.md](QUELLEN.md).

## Lizenz

BSD-3-Clause — siehe [LICENSE](LICENSE).
