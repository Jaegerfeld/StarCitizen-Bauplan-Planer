# Changelog

Alle nennenswerten Änderungen an diesem Projekt. Format nach [Keep a Changelog](https://keepachangelog.com/de/1.0.0/), Versionierung nach [SemVer](https://semver.org/lang/de/).

## [1.22.0] – 2026-12-20

### Hinzugefügt
- **Blueprint Tracker: Missionstext und Ort.** An jeder Mission steht jetzt **„📄 Missionstext“**, in den Ansichten Baupläne, Missionen und Merkliste. Der Knopf öffnet die Beschreibung aus dem Spiel in einem Fenster; hat eine Mission mehrere Texte, stehen sie als Varianten untereinander. 540 der 545 Missionen haben einen Text.
- **„📍 Angebot in“** nennt, wo das Spiel eine Mission anbietet, zum Beispiel „Hurston und Umgebung (Stanton)“, „Levski (Nyx)“ oder „ganzes System Nyx“. Im Textfenster stehen alle Orte, die die Spieldaten dazu nennen (Lagrange-Punkte, Monde, Stationen). Das kommt aus den Spieldaten (Bedingung des Auftrags) und gilt für 343 Missionen; im Spiel ist es noch nicht gegengeprüft. Die Suche findet auch diese Orte.
- Fehlte bisher das System einer Mission, nimmt der Tracker es jetzt von diesem Ort: 36 der 150 Missionen mit „System offen“ haben jetzt ein System, auch im Filter.
- Die Texte sind im englischen Original eingebaut (© Cloud Imperium Games). Für deutsche Texte nutzt der Tracker die Sprachdatei einer Übersetzung: die im Ruf-Reiter gewählte oder eine, die du im Textfenster wählst. Fehlende Texte bleiben englisch, mit Hinweis.
- Gemerkte Missionen bleiben gültig: Die Kennung einer Mission ändert sich nicht.

## [1.21.0] – 2026-12-20

### Geändert
- **Blueprint Tracker: feinere Gliederung.** Unter jeder Art lassen sich jetzt die Unterarten aufklappen, zum Beispiel „Schwere Rüstung“ oder „Kraftwerk“. Hat eine Art nur eine Unterart, entfällt diese Ebene. Schiffskomponenten sind darunter nach Gütegrad gegliedert (A bis D, dann Bespoke und ohne Gütegrad), innerhalb eines Gütegrads nach Größe sortiert. Größe und Gütegrad stehen an jeder Komponente, zum Beispiel „S2 · A“.
- Die Suche findet jetzt auch Arten und Unterarten. „Kraftwerk“ zeigt zum Beispiel alle 75 Kraftwerke.

## [1.20.0] – 2026-12-20

### Hinzugefügt
- **Blueprint Tracker – Merkliste:** ein dritter Reiter „Merkliste“ neben „Baupläne“ und „Missionen“.
  - **„☆ Will ich“** bei einem Bauplan merkt ihn als Wunsch und dazu alle Missionen, die ihn geben können. **„＋ merken“** merkt eine einzelne Mission.
  - Die Merkliste zeigt oben den Stand, zum Beispiel „3 Wunsch-Baupläne · 1 erworben · 9 Missionen gemerkt“. Je Mission steht, für welche Wunsch-Baupläne sie gemerkt ist und welche davon du schon hast.
  - **Abhaken aus dem Game.log:** „📜 Aus Game.log lesen“ erkennt angenommene und abgeschlossene Aufträge über ihre Kennung aus den Spieldaten. Eine gemerkte Mission zeigt „▶ angenommen“, solange sie im laufenden Log offen ist, und „✓ n× abgeschlossen“ ab dem Zeitpunkt, an dem du sie gemerkt hast. Abgebrochene und gescheiterte Aufträge zählen nicht. Der Log-Ordner ist derselbe wie im Planer und im Cockpit. Während du spielst, liest die Seite neue Zeilen nach, wenn du zu ihr zurückkehrst.
  - **Von Hand:** „＋1 erledigt“, „zurücksetzen“, eine Notiz je Mission, „✕ entfernen“. Ohne Log-Ordner geht alles von Hand.
  - Sind alle Wunsch-Baupläne einer Mission erworben, sagt die Liste das. Sie entfernt die Mission nicht von selbst.

## [1.19.0] – 2026-12-20

### Hinzugefügt
- **Blueprint Tracker:** eine neue Seite, die zeigt, welche Mission welchen Bauplan gibt. Online unter `tracker.html` neben dem Planer.
  - **Baupläne:** nach Art und Unterart gegliedert und durchsuchbar. Je Bauplan stehen die Missionen mit Organisation, System, Mindestrang und „1 von n im Pool“ da.
  - **Missionen:** je Mission die Baupläne, die sie geben kann, und wie viele davon du schon hast, sortierbar nach „meiste fehlende Baupläne“.
  - **Filter:** Art, Organisation, System, erworben oder fehlend, „nur mit Mission“.
  - Erworbene Baupläne und den Ruf-Stand liest der Tracker aus dem Planer und dem Ruf-Reiter im selben Browser.
  - Die Daten stammen aus Star Citizen 5.0: 545 Missionen für 800 Baupläne.

## [1.18.1] – 2026-12-20

### Geändert
- **Genauere Herkunft der Baupläne.** Wo die Spieldaten den Auftraggeber, den Titel oder das System nur indirekt nennen, holt der Planer sie jetzt aus dem Datensatz des Auftraggebers oder des Auftragsgenerators. Bei 104 Herkunftsangaben steht jetzt die Organisation dabei, bei 124 das System. Der Platzhalter „[Contractor]“ ist überall durch die echten Auftragstitel ersetzt, zum Beispiel „Bleeding Edge Tech“, „Turning the Tables“ und „Upgrade Grab“ bei Bit Zeros. Dort, wo das Spiel einen von mehreren Titeln auswürfelt, stehen alle.
- Die Herkunftsdatei enthält jetzt zusätzlich eine Liste der Missionen mit ihren Auftrags-Kennungen. Das ist die Grundlage für den kommenden Blueprint Tracker.

## [1.18.0] – 2026-12-19

### Geändert
- **Spieldaten von Star Citizen 5.0.** Baupläne, Herkunft und Abbau-Orte kommen jetzt aus Patch 5.0.0. 87 Baupläne sind neu, jetzt 1.720 im Spiel. Für 800 Gegenstände ist eine Herkunft bekannt, bisher 703. Für „Rechnen mit Qualität“ gelten die Grundwerte aus 5.0: geändert haben sich die Schildstärke von 62 Schilden und die Zielhilfe-Reichweite von 11 Radaren.
- **Neue Kategorie „Waffenzubehör“** mit Visier, Laufaufsatz und Unterlauf. Die 27 neuen Aufsätze aus 5.0 (Zielfernrohre, Schalldämpfer, Lampen) standen sonst unter „Magazine“.
- **Mining-Gadgets** (BoreMax, OptiMax, Okunis, Sabir, Stalwart, Waveshift) sind ab 5.0 herstellbar und stehen unter „Werkzeuge → Mining-Gadget“.

## [1.17.1] – 2026-12-15

### Geändert
- **Startsprache nach Browser.** Beim ersten Besuch erscheint die Seite jetzt in der Sprache deines Browsers: Deutsch bei einem deutschen Browser, sonst Englisch. Eine Wahl über **DE | EN** gilt weiter und bleibt gespeichert.

## [1.17.0] – 2026-12-15

### Hinzugefügt
- **„Was ist neu?“ auf Englisch.** In der englischen Ansicht steht das Changelog jetzt auf Englisch, alle Versionen bis zurück zu 1.0.0. Der Link unten führt dort auf die englische Datei auf GitHub.

## [1.16.1] – 2026-12-15

### Geändert
- **Englische Ansicht:** Die Fußzeile mit der Zahl der Baupläne wechselt mit der Sprache, und zwei Hinweise an Knöpfen stehen jetzt auch auf Englisch da.

## [1.16.0] – 2026-12-15

### Hinzugefügt
- **56 Baupläne mehr im Katalog,** jetzt 1.641. Sie stehen in den Spieldaten, fehlen aber bei star-head.de: Mining-Module, Tankdüsen, Erzbehälter, die Rüstungen Monolith, Palatino und Corbel in weiteren Farben, Waffen in „Raider Camo“ und mehr.

### Geändert
- **Namen wie im Spiel.** Baupläne, die bisher Rohnamen wie `item_Name_GRIN_utility_medium_arms_03_05_16` trugen, heißen jetzt richtig, hier „Strata Arms Levski Edition“. Dadurch erkennt der Planer sie auch im Game.log.
- **Kategorien aus den Spieldaten.** Rund 50 Baupläne stehen jetzt in der richtigen Kategorie statt unter „Sonstiges“ oder „Sonstige Waffe“. Der SC-Deutsch-Launcher wird auch dafür nicht mehr gebraucht.

### Behoben
- **FoxFire:** Das Rezept nannte Tungsten doppelt und Laranite; richtig sind laut Spieldaten Torite, Tungsten und Beryl.

## [1.15.0] – 2026-12-15

### Hinzugefügt
- **Erworbene Baupläne aus dem Game.log.** Ein Klick auf **Aus Game.log lesen** über dem Katalog, und der Planer weiß, welche Baupläne du hast. Er liest alle Logs des Spiels, auf Englisch oder mit deutscher Übersetzung, nur auf deinem Rechner. Den Log-Ordner aus Handels-Planer und Spieler-Cockpit nimmt er mit. Solange die Seite offen ist, kommen neue Baupläne von selbst dazu (Chrome, Edge).
- **„habe ich“ auf jeder Kachel.** Damit markierst du Baupläne von Hand, zum Beispiel wenn alte Logs fehlen.
- Erworbene Baupläne, die der Katalog nicht kennt, stehen jetzt als Liste da.

### Geändert
- Der SC-Deutsch-Launcher ist nicht mehr nötig. Der Import seiner Datei steht jetzt unter **Mehr**; eine schon eingelesene Liste bleibt erhalten.

## [1.14.1] – 2026-12-10

### Geändert
- **Rangnamen immer im englischen Original.** In der Herkunft eines Bauplans („ab Rang …“) steht der Rang jetzt auch in der deutschen Ansicht englisch, wie im Spiel (z. B. „Jr. Contractor“ statt „Auftragnehmer Junior“) – passend zum Handels-Planer 1.65.0, keine Mischung aus deutschen und englischen Namen mehr.

## [1.14.0] – 2026-12-07

### Hinzugefügt
- **Wo abbauen?** (Konzept „Erzvorkommen aus den Spieldaten“, Entscheidungen E1–E6 vom 07.12.2026). Unter jedem Material der Beschaffungsliste steht eine aufklappbare Zeile „⛏ Abbau“: Schiff, ROC oder Hand, dazu die Orte je System (Planeten, Monde, Lagrange-Punkte, Asteroidenfelder) mit dem Anteil der Gesteinsarten, die das Erz enthalten. Gleichwertige Lagrange-Punkte eines Planeten stehen zusammen („ARC L1–5“). 35 der 36 Materialien haben einen Ort; Pressurized Ice ist kein Abbau-Erz.
- Das neue Skript `werkzeuge/spieldaten/erze_bauen.py` liest die Lagerstätten und Gesteine aus `Game2.dcb` und ihre Orte aus den Objektcontainern in `Data.p4k`. Es schreibt `erze_spiel.json` (Patch 4.10.3: 45 Lagerstätten, 80 Orte, 37 Erze).
- Carinite, Jaclium, Saldynium und Sadaryx stehen in keinem Objektcontainer; sie kommen von Hand aus den eigenen Guides (Hathor OLP, QV Breaker Stations) und sind als „eigener Guide“ gekennzeichnet.
- Passt der Patch der Datei nicht zum Spielstand des Handels-Planers, nutzt der Bau sie trotzdem und warnt.

### Bekannt
- Die Zahl ist eine Häufigkeit unter den Gesteinen, keine Fundmenge und keine Qualität. Qualitätsverteilungen je System folgen später (E4).
- Zwei Lagerstätten (`HPP_Lagrange_G`, `HPP_Lagrange_Occupied`) hängen an keinem festen Ort und fehlen.
- „Terminus (Ring)“: Der Container von Terminus nennt die Lagerstätte des Yela-Rings; ob Terminus denselben Ring trägt, ist nicht im Spiel geprüft.
- Geprüft im Browser (DE, EN), nicht im Spiel.

## [1.13.2] – 2026-12-06

### Geändert
- Fan-Hinweis jetzt im Wortlaut, den CIG für Fan-Werke vorgibt (Fankit Agreement, Ziff. 2.7: „This site is not endorsed by or affiliated with …“), statt des eigenen Satzes; nennt die Rechteinhaber Cloud Imperium Rights LLC und Ltd.

## [1.13.1] – 2026-12-06

### Geändert
- Quellenangaben nachgezogen: neue Datei `QUELLEN.md` (Daten, Bilder, Schriften); README nennt Spieldaten und Wiki-API. Fuß mit Fan-Hinweis im Wortlaut der RSI-Nutzungsbedingungen und Link auf die Quellen.
- Bildhinweis: Die 78 Bilder aus dem deutschen Star-Citizen-Wiki tragen jetzt dessen Namen statt „starcitizen.tools“; Bilder und Spielinhalte bleiben © CIG.

## [1.13.0] – 2026-12-06

### Hinzugefügt
- **Bauplan-Herkunft aus den Spieldaten** (Konzept „Bauplan-Herkunft“, Entscheidungen B1–B5 vom 06.12.2026). Das neue Skript `werkzeuge/spieldaten/bauplan_quellen_bauen.py` liest aus `Game2.dcb`, welcher Auftrag welchen Bauplan-Pool belohnt, und schreibt `bauplan_quellen.json` (Patch 4.10.3: 1.741 Aufträge, 127 Pools, Herkunft für 662 Baupläne des Katalogs – alle 644 mit star-head-Quelle und 18 weitere). Die Kachel zeigt die Herkunft zusammengefasst nach Organisation · System · Mindest-Rang, mit Zahl der Aufträge und Pool-Größe („1 von 16 im Pool“) statt „100 %“; aufgeklappt alle Gruppen mit den Auftragstiteln. Titel, die star-head nur als Rohschlüssel lieferte (z. B. `Foxwell_DefendEntitesAndEscort_H_Title`), stehen jetzt lesbar da.
- **Ruf-Abgleich:** Liegt im selben Browser ein Ruf-Stand vor (Cockpit-Kurzstand oder letzter Abgleich im Handels-Planer), steht an der Gruppe „✓ freigeschaltet“ oder „noch ≈ n XP“; gleiche Herkunft sortiert freigeschaltete Gruppen nach vorn.
- star-head bleibt Rückfall: Fehlt eine Herkunft in den Spieldaten, steht die star-head-Quelle mit „laut star-head – in den Spieldaten nicht gefunden“.
- `p4k.py` und `dcb.py` als Kopie aus dem Handels-Planer.

### Bekannt
- Ob ein Auftrag genau einen Bauplan aus dem Pool auswürfelt und schon gelernte ausnimmt, ist nicht geprüft; deshalb keine selbst gerechnete Prozentzahl.
- 49 Pools haben keinen Auftrag in den Auftragsgeneratoren; woher sie belohnt werden, ist noch nicht gesucht.
- Geprüft im Browser (DE, EN, Handybreite) mit Probe-Ruf, nicht im Spiel.

## [1.12.0] – 2026-12-02

### Hinzugefügt
- **Fehlendes als Merker (Rest von Stufe G3):** Ein Schalter in der Beschaffungsliste, nur im Spieler-Cockpit, weil nur dort Merker geführt werden. Jedes fehlende Material wird ein Merker: „Iron: noch 140 cSCU · Bauplan-Planer“, mit günstigstem Kaufort (Ort und System) und Preis (aUEC/SCU × Menge / 100) aus den veröffentlichten Daten des Handels-Planers. Für 15 der 23 Materialien gibt es dort einen Kaufort. Die Merker stehen unter „Zu erledigen“ und am Kaufort im Fracht-Logbuch. Sie folgen der Liste wie die Kaufmerker des Komponenten-Planers (`SCData.syncAuto`): Neues kommt dazu, Gedecktes verschwindet, Abgehaktes bleibt. Ausschalten nimmt die offenen Merker weg.

## [1.11.0] – 2026-12-01

### Hinzugefügt
- **Inventar einbeziehen (Stufe G3 des Konzepts „Gegenstände“):** Die Beschaffungsliste liest das Inventar des Handels-Planers bzw. Cockpits (`sc_inventar_v1`, gleiche Herkunft jaegerfeld.github.io, im Cockpit derselbe Speicher). Neue Spalte **Inventar**, je Material die Orte, und **noch** rechnet Inventar und eigenen Bestand zusammen. Das gilt auch für Text- und CSV-Export.
  - Qualität: Ein Band zählt für eine Mindestqualität, wenn seine Untergrenze sie erreicht. Zeilen desselben Materials teilen sich den Bestand, die höchste Mindestqualität nimmt sich die besten Bänder zuerst, nichts zählt doppelt. Einträge ohne Band stehen bei echter Mindestqualität als „+N ohne Qualität“ daneben.
  - **Q≥1** (1.371 Rezeptzeilen) gilt als „jede Qualität“, sonst würde das Band 0–399 nicht zählen. Echte Mindestqualität gibt es nur bei Q≥500 (9 Zeilen).
  - Schalter **Inventar einbeziehen** (vorgegeben: an), er erscheint, sobald ein Inventar da ist. Änderungen im Inventar erscheinen sofort, auch aus einem anderen Tab.

## [1.10.0] – 2026-11-30

### Geändert
- **Nach dem Laden steht da, was geladen wurde.** Neben dem Filter „erworben“ steht nach dem SCDL-Import „✓ Erworbene aus „sc_bp_erledigt.json“ (30.11., 21:10): … erkannt“, neben **Laden** „✓ Geladen: „SC_Bauplan_Zustand.json“ (…)“. Beides bleibt auch nach dem Neuladen der Seite stehen; eine unlesbare Datei steht dort mit ⚠ und ihrem Namen. Einen vollständigen Pfad zeigt kein Browser an, sichtbar ist der Dateiname.

## [1.9.2] – 2026-11-26

### Geändert
- **Die Adresse dieses Tools leitet ins SC Cockpit weiter.** Der Bauplan-Planer ist ins [SC Cockpit](https://jaegerfeld.github.io/sc-cockpit/) eingezogen: Werkstatt (Baupläne). Wer https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/ öffnet, landet dort im passenden Bereich; online sind deine Daten dieselben, weil Cockpit und Tool denselben Browser-Speicher nutzen.
- Diese Seite selbst bleibt erreichbar: https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/app.html. Am Tool hat sich nichts geändert.

## [1.9.1] – 2026-11-22

### Behoben
- Englische Ansicht: Kategorien und Unterkategorien (Filter, Gruppenköpfe, Kachel-Schild) und der Platzhalter im Suchfeld erscheinen jetzt auf Englisch; die Suche findet beide Sprachen. Die Daten bleiben deutsch, gespeicherte Filter gelten weiter.

## [1.9.0] – 2026-11-21

### Hinzugefügt
- **Knopf „Anleitung + How-To“ in der Kopfzeile** (vor „Was ist neu?“): öffnet einen Dialog mit Reitern – Kurzanleitung, Tutorials Schritt für Schritt und Fragen –, auf Deutsch und Englisch; er folgt der Sprachwahl, auch wenn er offen ist. Die Texte stehen in `ANLEITUNG.md` und `MANUAL.md` und werden wie das Changelog in die Seite eingebacken, gehen also auch in der Offline-Kopie.
- Gemeinsame Kopfzeile Kit 4 (`kopfzeile.py`, byte-gleich in allen fünf Tools); der kleine Markdown-Leser kennt jetzt auch nummerierte Listen.

## [1.8.2] – 2026-11-10

### Geändert
- **„Weitere Tools“ nennt jetzt auch den neuen Schiffskauf-Planer.** Die gemeinsamen Dateien `kopfzeile.py` und `sc_design.py` gelten nun für fünf Tools.

## [1.8.1] – 2026-11-01

### Geändert
- **Kommentare und Docstrings** nach dem Standard von [situation-report](https://github.com/Jaegerfeld/situation-report): Kopfblock mit Autor, Lizenz und fachlicher Funktion in jeder Quelldatei, englische Docstrings im Google-Stil mit `Args`/`Returns`/`Raises`, `#:`-Kommentare an Konstanten, ein Satz über jeder JavaScript-Funktion der Seite. Am Verhalten ändert sich nichts.
- Neue Datei `CONTRIBUTING.md` mit den gemeinsamen Regeln aller vier SC-Tools (Prüfungen, Kommentare, Versionen, gemeinsame Dateien).

## [1.8.0] – 2026-11-01

### Hinzugefügt
- **Gemeinsames Design** aller vier SC-Tools in `sc_design.py` (in allen vier Repos identisch, wie `kopfzeile.py`): Farben für Hell und Dunkel, Schriften (Rajdhani für Überschriften, Exo 2 für Text), Knöpfe, Eingabefelder, Fokusrahmen, Lösch-Knopf-Stil.
- **Handy und Tablet:** Auf schmalen Bildschirmen (unter 920 px) zeigen Tools mit mehreren Bereichen oben Reiter statt nebeneinanderliegender Spalten; der Hauptinhalt kommt zuerst. Auf Touch-Geräten sind Knöpfe, Felder und Häkchen mindestens 44 px groß. Kein seitliches Scrollen mehr bei 390 px Breite; breite Tabellen scrollen nur in ihrem Rahmen.
- Kopfzeile am Handy kompakter: Einzeiler auf zwei Zeilen gekürzt, „Weitere Tools“ klappt auf.
- Reiter am Handy: **Katalog · Beschaffung (Anzahl) · Bestand**. Am Handy blendet „Weitere Filter“ Größe, Grade, Klasse, Erworben und Sortierung ein und aus.

### Geändert
- „Speichern“ und „Laden“ (Auswahl & Bestand) stehen jetzt an der Beschaffungsliste statt in der Kopfzeile.
- Schriften wie in den anderen Tools: Überschriften Rajdhani, Text Exo 2 (vorher umgekehrt).

## [1.7.0] – 2026-11-01

### Hinzugefügt
- **„Was ist neu?“** in der Kopfzeile: zeigt dieses Changelog in einem Dialog, mit der aktuellen Version im Titel und einem Link auf die Datei auf GitHub. Der Text wird beim Bauen aus `CHANGELOG.md` übernommen und funktioniert auch in der Offline-Kopie. Schließen per Esc, Klick daneben oder ✕.

### Geändert
- **Einheitliche Kopfzeile** in allen vier SC-Tools (Bauplan-, Wikelo-, Handels-Planer, Screenshot-Auswerter): Kicker, Titel mit Version, Einzeiler, Aktionszeile (Sprache DE | EN mit sichtbarer aktiver Sprache, Hell/Dunkel, „Was ist neu?“, Tool-Aktionen, „Neuesten Stand laden“), eigene Zeile „Weitere Tools“ mit denselben Zielen in derselben Reihenfolge, Datenzeile. Quelle ist `kopfzeile.py`, in allen vier Repos identisch.
- Die Version steht jetzt am Titel; die Kopfzeile hat einen Einzeiler wie die anderen Tools.

## [1.6.0] – 2026-11-01

### Geändert
- **Mehrfachauswahl in den Filtern** Kategorie, Unterkategorie, Größe, Grade und Klasse: Jedes Feld klappt eine Häkchen-Liste auf, z. B. „Rüstung + Helme“ oder „S1–S3“. Ohne Haken gilt „alle“. Das Feld nennt die Auswahl („Rüstung, Helme“, ab drei Einträgen „S1 +2“) und bekommt einen farbigen Rand. Unterkategorien sind nach Kategorie gruppiert und folgen der Kategorieauswahl; wird eine Kategorie abgewählt, fallen ihre Unterkategorien aus der Auswahl. „Auswahl löschen“ oben in jeder Liste, Schließen per Klick daneben oder Esc.
- „alle / nur erworben“ und die Sortierung bleiben Einfachauswahl.

## [1.5.0] – 2026-11-01

### Hinzugefügt
- **Bilder in den Kacheln:** Jede Kachel zeigt ein kleines Bild des Gegenstands (72 × 72 px). Quelle ist das Vorschaubild aus dem **Star Citizen Wiki**, zugeordnet über die Spiel-Kennung (`gameId`) aus star-head; die Bilder werden nur verlinkt, nicht ins Repo kopiert. Stand des ersten Laufs: 1.312 von 1.585 Bauplänen mit Bild. Rüstungsteile (Core/Arms/Legs) zeigen meist das Bild des ganzen Sets.
- **Eigene Bilder** im Ordner `bilder/` (`<gameId>.webp`) haben Vorrang vor dem Wiki; Format und Nachweis in `bilder/LIESMICH.md`. Der Build schreibt die Arbeitsliste `bilder_fehlend.csv` mit allen Bauplänen ohne Bild.
- Bilder laden erst beim Hineinscrollen; lädt ein Bild nicht (z. B. offline), bleibt die Kachel ohne Bildrahmen. Quellenvermerk im Tooltip und in der Fußzeile.

### Geändert
- Der Build merkt sich die Wiki-Zuordnung in `data.json` (`imgCache`) und fragt danach nur neue Gegenstände ab; ohne Bild wird nach 7 Tagen erneut geschaut, Treffer werden nach 30 Tagen aufgefrischt (höchstens 150 pro Lauf).

## [1.4.0] – 2026-11-01

### Hinzugefügt
- **Schalter „nur ausgewählte“** in der Filterleiste: beschränkt den Katalog auf die gewählten Baupläne, mit Anzahl im Schalter. Die übrigen Filter (Suche, Kategorie, Größe …) gelten weiter; blenden sie gewählte Baupläne aus, sagt der Katalog das und bietet „Filter zurücksetzen“ an. Ohne Auswahl ist der Schalter gesperrt; wird die letzte Auswahl entfernt, schaltet er sich aus. Der Zustand bleibt im Browser gespeichert.

## [1.3.1] – 2026-10-25

### Hinzugefügt
- Kopfzeile: Links zum **Handels-Planer** und zur **Guides-Übersicht** (jaegerfeld.github.io/sc-guides), damit man von jedem Planer zurück zur Übersichtsseite kommt.

## [1.3.0] – 2026-10-25

### Geändert
- **Aktualisierung läuft über GitHub:** Die Online-Version wird täglich (05:00 UTC) per GitHub Actions neu gebaut; dabei entsteht neben der HTML eine `data.json` mit demselben Datenstand.
- **Knopf „Aktualisieren“ → „Neuesten Stand laden (GitHub)“:** lädt die `data.json` des letzten Builds von GitHub Pages statt `api.star-head.de/blueprint` direkt aus dem Browser. Das schont die Community-API (eine Abfrage pro Tag statt eine pro Klick). Funktioniert auch aus der Offline-Kopie. Meldet, wenn der Stand schon aktuell ist.
- Filter „alle Erworben“ heißt jetzt „alle“ (DE) bzw. „all“ (EN) – er meint alle Baupläne, ob erworben oder nicht.

## [1.2.0] – 2026-09-27

### Hinzugefügt
- **Klassifizierung von Komponenten/Waffen** (Größe · Grade · Klasse, z. B. „S1 · A · Civilian") aus der star-head-Beschreibung — auf jeder Kachel angezeigt und über drei neue **Filter** (Größe, Grade, Klasse) filterbar.
- **Wechsel-Button** in der Kopfzeile zum [Wikelo-Ressourcen-Planer](https://jaegerfeld.github.io/StarCitizen-Wikelo-Planer/) (und umgekehrt).

### Geändert
- **Beschaffungsliste** steht jetzt **über** den verfügbaren Ressourcen und ist scrollbar (max. ~⅓ Bildschirmhöhe) — man braucht die Liste öfter als die Bestandseingabe.
- **Speichern/Laden** (Zustand) in die zentrale Kopfzeile neben „Aktualisieren" verschoben und klar benannt.
- Kategorie-Filter umbenannt zu „Kategorie/Unterkategorie" (macht „Klasse" für die Komponenten-Klasse frei).

## [1.1.0] – 2026-09-27

### Geändert
- **Katalog (rechte Spalte) als Kachel-/Karten-Raster** statt Zeilenliste — Optik wie der Wikelo-Planer: responsives Grid (auto-fill), jede Karte mit Name + Unterklassen-Badge, Rezept-Chips, Quelle und „+"-Button unten; farbiger linker Akzent (Auswahl = Teal, erworben = Grün).

## [1.0.0] – 2026-09-27

### Hinzugefügt
- Erste Version des **SC Bauplan-Planers** (Standalone-HTML, offline lauffähig).
- Katalog aller craftbaren Baupläne von [star-head.de](https://star-head.de) (~1585) mit Rezept (Material × Menge, Mindestqualität) und Quell-Kontrakt.
- **Layout wie der Wikelo-Planer:** links die verfügbaren Ressourcen eingeben, rechts die Baupläne auswählen.
- **Zweistufiger Kategoriefilter:** Klasse (Rüstung, Helme, FPS-Waffen, Schiffswaffen, Schiffskomponenten, Werkzeuge …) → abhängige Unterklasse (Leichte/Schwere Rüstung, Pistole, Gewehr …).
- Filter „nur erworben / nur nicht erworben" nach Import der eigenen Baupläne.
- **Beschaffungsliste:** Materialbedarf über die Auswahl summiert, mit Bestandsabzug („noch benötigt"); Export als Text/CSV, Zustand als JSON.
- **SCDL-Import:** erworbene Baupläne aus dem SC-Deutsch-Launcher (`sc_bp_erledigt.json`) einlesen und markieren.
- Zweisprachig (DE/EN), Hell/Dunkel, In-App-Refresh (Baupläne live neu laden), localStorage-Persistenz.

[1.1.0]: https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer/releases/tag/v1.1.0
[1.0.0]: https://github.com/Jaegerfeld/StarCitizen-Bauplan-Planer/releases/tag/v1.0.0
