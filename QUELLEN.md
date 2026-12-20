# Quellen und Drittanbieter · Sources and third parties

Stand 06.12.2026. Der Bauplan-Planer holt fremde Daten **beim Bau** (Python-Skripte, `urllib`) und legt sie in die Seite; im Browser lädt er zur Laufzeit nur, was unter „Zur Laufzeit nachgeladen“ steht.

**Spalte „Bedingungen“:** „nicht geprüft“ = keine Nutzungsbedingungen gefunden oder nicht gelesen (Stand 06.12.2026).

## Daten

| Quelle | Was | Weg | Bedingungen |
|---|---|---|---|
| [star-head.de](https://star-head.de) (API `api.star-head.de/blueprint`) | Baupläne mit Rezepten, Quellen laut star-head (Rückfall) | `bauplan_planer_bauen.py` beim Bau | nicht geprüft |
| Spieldaten von Star Citizen (`Data.p4k` → `Game2.dcb`) | Welcher Auftrag welchen Bauplan-Pool belohnt, wo das Spiel ihn anbietet und seine englische Beschreibung aus der `global.ini` (`bauplan_quellen.json`, Missionstexte im Blueprint Tracker mit Hinweis „© Cloud Imperium Games“) | `werkzeuge/spieldaten/bauplan_quellen_bauen.py`, vom eigenen Spielordner | © Cloud Imperium Games; übernommen sind nur Zahlen, Kennungen und Namen |
| Spieldaten von Star Citizen (`Data.p4k` → `Game2.dcb` und Objektcontainer) | Wo ein Erz abgebaut wird: Lagerstätten, Gesteine, Orte (`erze_spiel.json`) | `werkzeuge/spieldaten/erze_bauen.py`, vom eigenen Spielordner | © Cloud Imperium Games; übernommen sind nur Zahlen, Kennungen und Namen |
| Eigene Guides (Hathor OLP, QV Breaker Stations) | Orte von Carinite, Jaclium, Saldynium, Sadaryx | von Hand in `erze_bauen.py` | eigene Arbeit |
| [SCMDB](https://scmdb.net) | nur zum Gegenprüfen der Erzorte von Hand, nichts übernommen | – | CC BY-NC-ND 4.0 |
| [Star Citizen Wiki API](https://api.star-citizen.wiki) | Bildadressen der Gegenstände | `bauplan_planer_bauen.py` beim Bau | nicht geprüft |
| Spieldaten von Star Citizen (`Game2.dcb`, englische `global.ini`) | Namen und Kategorien aller Baupläne, Rezepte der bei star-head fehlenden (`bauplaene_spiel.json`) | `werkzeuge/spieldaten/bauplaene_bauen.py`, vom eigenen Spielordner | © Cloud Imperium Games; nur Zahlen, Kennungen und Namen |
| Spieldaten von Star Citizen (`Game2.dcb`, englische `global.ini`) | Wirkung der Materialqualität auf gecraftete Schiffsteile und deren Normalwerte (`qualitaet_spiel.json`, genutzt vom Komponenten-Planer im Schiffskauf-Planer und vom Inventar im Handels-Planer) | `werkzeuge/spieldaten/qualitaet_bauen.py`, vom eigenen Spielordner | © Cloud Imperium Games; nur Zahlen, Kennungen und Namen |

## Bilder

Kachelbilder aus dem [Star Citizen Wiki](https://starcitizen.tools) (`media.starcitizen.tools`, rund 1.000 Dateien) und dem [deutschen Star-Citizen-Wiki](https://star-citizen.wiki) (`cdn.star-citizen.wiki`, 78 Dateien); eigene Aufnahmen im Ordner `bilder/` haben Vorrang.

**Bilder und Spielinhalte © CIG, Herkunft: Star Citizen Wiki.** Die Bilder zeigen Gegenstände aus dem Spiel (Screenshots und Freisteller davon) und werden beim Ansehen vom Wiki geladen (verlinkt, nicht kopiert).

Zur Einordnung: Das Wiki führt viele dieser Dateien als „Own work“ unter CC BY-SA 4.0 oder CC0 (Abfrage aller Dateien am 06.12.2026: 606 × CC BY-SA, 236 × CC0, 205 × CIG/RSI, 24 ohne Angabe). Wir gehen davon aus, dass ein bloßer Screenshot oder Freisteller keine eigenen Rechte des Hochladers begründet und die Rechte bei Cloud Imperium Games liegen (Einschätzung, keine Rechtsauskunft). Wer als Urheber eines Bildes eine Nennung wünscht, meldet sich über ein Issue in diesem Repo.


## Zur Laufzeit nachgeladen

| Was | Von | Lizenz | Hinweis |
|---|---|---|---|
| Schriften Exo 2 und Rajdhani | Google Fonts (`fonts.googleapis.com`, `fonts.gstatic.com`) | SIL Open Font License | ohne Verbindung Systemschriften; Google sieht dabei deine IP-Adresse |

## Marke und Fan-Hinweis

Hinweis im Wortlaut, den CIG für Fan-Werke vorgibt (Fankit Agreement, Ziff. 2.7):

> This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved.

Kostenlos, ohne Werbung, ohne Gebühren. Die Tools nutzen kein Material aus dem Fankit; Spielbilder sind von CIG geduldet, eine ausdrückliche Erlaubnis gibt es dafür nicht (Einschätzung, siehe RSI-Nutzungsbedingungen Abschnitt XIII).

---

## English

Third-party data is fetched **at build time** and baked into the page: star-head.de, Star Citizen game data (blueprint origin, names, categories, recipes missing at star-head) and the Star Citizen Wiki API (image addresses). Terms of use of these sources were not checked. Images come from the Star Citizen Wiki (starcitizen.tools and the German star-citizen.wiki); images and game content © CIG. Many of these files are labelled CC BY-SA or CC0 “own work” on the wiki; we assume a bare screenshot or cut-out gives the uploader no rights of their own (assessment, not legal advice). Run-time downloads: Google Fonts (OFL). This site is not endorsed by or affiliated with the Cloud Imperium or Roberts Space Industries group of companies. All game content and materials are copyright Cloud Imperium Rights LLC and Cloud Imperium Rights Ltd. Star Citizen®, Squadron 42®, Roberts Space Industries®, and Cloud Imperium® are registered trademarks of Cloud Imperium Rights LLC. All rights reserved. Free, no ads, no fees; no Fankit material is used.
