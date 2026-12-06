# Quellen und Drittanbieter · Sources and third parties

Stand 06.12.2026. Der Bauplan-Planer holt fremde Daten **beim Bau** (Python-Skripte, `urllib`) und legt sie in die Seite; im Browser lädt er zur Laufzeit nur, was unter „Zur Laufzeit nachgeladen“ steht.

**Spalte „Bedingungen“:** „nicht geprüft“ = keine Nutzungsbedingungen gefunden oder nicht gelesen (Stand 06.12.2026).

## Daten

| Quelle | Was | Weg | Bedingungen |
|---|---|---|---|
| [star-head.de](https://star-head.de) (API `api.star-head.de/blueprint`) | Baupläne mit Rezepten, Quellen laut star-head (Rückfall) | `bauplan_planer_bauen.py` beim Bau | nicht geprüft |
| Spieldaten von Star Citizen (`Data.p4k` → `Game2.dcb`) | Welcher Auftrag welchen Bauplan-Pool belohnt (`bauplan_quellen.json`) | `werkzeuge/spieldaten/bauplan_quellen_bauen.py`, vom eigenen Spielordner | © Cloud Imperium Games; übernommen sind nur Zahlen, Kennungen und Namen |
| [Star Citizen Wiki API](https://api.star-citizen.wiki) | Bildadressen der Gegenstände | `bauplan_planer_bauen.py` beim Bau | nicht geprüft |
| [SC-Deutsch-Launcher](https://sc-deutsch.de) | Typentabelle der Gegenstände (`bp_item_types_v3.json`, mitgeliefert) | im Repo | nicht geprüft |

## Bilder

Kachelbilder aus dem [Star Citizen Wiki](https://starcitizen.tools) (`media.starcitizen.tools`, rund 1.000 Dateien) und dem [deutschen Star-Citizen-Wiki](https://star-citizen.wiki) (`cdn.star-citizen.wiki`, 78 Dateien); eigene Aufnahmen im Ordner `bilder/` haben Vorrang.

**Bilder und Spielinhalte © CIG, Herkunft: Star Citizen Wiki.** Die Bilder zeigen Gegenstände aus dem Spiel (Screenshots und Freisteller davon) und werden beim Ansehen vom Wiki geladen (verlinkt, nicht kopiert).

Zur Einordnung: Das Wiki führt viele dieser Dateien als „Own work“ unter CC BY-SA 4.0 oder CC0 (Abfrage aller Dateien am 06.12.2026: 606 × CC BY-SA, 236 × CC0, 205 × CIG/RSI, 24 ohne Angabe). Wir gehen davon aus, dass ein bloßer Screenshot oder Freisteller keine eigenen Rechte des Hochladers begründet und die Rechte bei Cloud Imperium Games liegen (Einschätzung, keine Rechtsauskunft). Wer als Urheber eines Bildes eine Nennung wünscht, meldet sich über ein Issue in diesem Repo.


## Zur Laufzeit nachgeladen

| Was | Von | Lizenz | Hinweis |
|---|---|---|---|
| Schriften Exo 2 und Rajdhani | Google Fonts (`fonts.googleapis.com`, `fonts.gstatic.com`) | SIL Open Font License | ohne Verbindung Systemschriften; Google sieht dabei deine IP-Adresse |

## Marke und Fan-Hinweis

Inoffizielle Fan-Seite, nicht mit Cloud Imperium Games verbunden (Hinweis nach Abschnitt XIII der [RSI-Nutzungsbedingungen](https://robertsspaceindustries.com/en/tos), Stand 30.10.2026). Star Citizen® ist eine Marke von Cloud Imperium Games. Kostenlos, ohne Werbung, ohne Gebühren.

---

## English

Third-party data is fetched **at build time** and baked into the page: star-head.de, Star Citizen game data (blueprint origin), the Star Citizen Wiki API (image addresses) and the SC-Deutsch-Launcher item types. Terms of use of these sources were not checked. Images come from the Star Citizen Wiki (starcitizen.tools and the German star-citizen.wiki); images and game content © CIG. Many of these files are labelled CC BY-SA or CC0 “own work” on the wiki; we assume a bare screenshot or cut-out gives the uploader no rights of their own (assessment, not legal advice). Run-time downloads: Google Fonts (OFL). This is an unofficial Fansite, not affiliated with Cloud Imperium Games; Star Citizen® is a trademark of CIG; game content © CIG. Free, no ads, no fees.
