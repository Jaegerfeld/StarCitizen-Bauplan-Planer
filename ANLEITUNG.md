# SC Bauplan-Planer – Anleitung

## Kurzanleitung

Der Bauplan-Planer zeigt alle craftbaren Baupläne aus Star Citizen mit Rezept und Quelle. Du wählst Baupläne aus und bekommst eine Beschaffungsliste mit dem summierten Materialbedarf.

### Bereiche

- **Kopfzeile:** Sprache **DE | EN**, **Hell / Dunkel**, **Was ist neu?** (Changelog) und **Neuesten Stand laden (GitHub)**. Solange du nichts gewählt hast, gilt die Sprache deines Browsers.
- **Katalog** (rechts): eine Kachel je Bauplan mit Bild, Unterkategorie, Größe · Grade · Klasse, Rezept-Chips (Menge × Material, **Q≥** = Mindestqualität) und Herkunft: eine Zeile „Quelle: Organisation · System · ab Rang · Aufträge · 1 von n im Pool“, aufklappbar mit allen Gruppen und Auftragstiteln. Hast du im Handels-Planer oder im Cockpit deinen Ruf abgeglichen, steht dabei „✓ freigeschaltet“ oder „noch ≈ n XP“.
- **Filterleiste:** Suchfeld (Name, Material, Kategorie, Größe wie `s2`), dazu **alle Kategorien**, **alle Unterkategorien**, **alle Größen**, **alle Grade**, **alle Klassen**. Jedes Feld klappt eine Häkchen-Liste auf, mehrere Werte sind möglich. Ohne Haken gilt „alle“.
- **alle / nur erworben / nur nicht erworben:** filtert nach den Bauplänen, die du hast.
- **Erworbene Baupläne** (ab 1.15.0, über der Auswahlleiste): **📜 Aus Game.log lesen** holt deine Baupläne aus den Spiel-Logs, danach heißt der Knopf **🔄 Logs neu lesen**. Unter **Mehr** wählst du einen anderen Log-Ordner oder liest eine SCDL-Datei ein. Erworbene Baupläne, die der Katalog nicht kennt, stehen darunter als Liste.
- **habe ich** (auf jeder Kachel): markiert einen Bauplan von Hand als erworben oder nimmt die Markierung weg.
- **Name A–Z / wenigste Materialien:** Sortierung des Katalogs.
- **nur ausgewählte:** zeigt nur deine gewählten Baupläne. Die anderen Filter gelten weiter.
- **Auswahlleiste** (über dem Katalog): deine gewählten Baupläne mit **−**, **+** und **✕**.
- **Beschaffungsliste** (links oben): Material und **benötigt**. Hast du Bestand eingetragen, kommt die Spalte **noch** dazu.
- **Wo abbauen?** (ab 1.14.0): Unter jedem Material steht „⛏ Abbau“ mit Abbauart (Schiff, ROC, Hand) und den drei besten Orten. Aufgeklappt stehen alle Orte je System. Die Zahl ist der Anteil der Gesteinsarten am Ort, die das Erz enthalten; sie sagt nichts über Fundmenge oder Qualität. Gleichwertige Lagrange-Punkte eines Planeten stehen zusammen („ARC L1–5“). Carinite, Jaclium, Saldynium und Sadaryx kommen aus den eigenen Guides („eigener Guide“).
- **Inventar** (ab 1.11.0): Führst du im Handels-Planer oder im Spieler-Cockpit ein Inventar (Fracht → Inventar), zeigt die Beschaffungsliste die Spalte **Inventar** und unter jedem Material, wo es liegt (z. B. „Levski 20 · Area 18 10“). **noch** rechnet Inventar und deinen Bestand hier zusammen. Bei einer Mindestqualität (Q≥500) zählt ein Qualitätsband nur, wenn seine Untergrenze reicht. Einträge ohne Band stehen dann als „+N ohne Qualität“ daneben und zählen nicht mit. Q≥1 heißt „jede Qualität“. Der Schalter **Inventar einbeziehen** schaltet das ab.
- **Fehlendes als Merker** (ab 1.12.0, nur im Spieler-Cockpit): Schaltest du das ein, steht jedes Material, das noch fehlt, im Cockpit unter **Zu erledigen**, mit günstigstem Kaufort und Preis aus dem Handels-Planer (für 15 der 23 Materialien gibt es einen). Im Fracht-Logbuch erscheint es an diesem Ort. Die Merker folgen der Liste von selbst: Neues Fehlendes kommt dazu, was gedeckt ist, verschwindet. Abgehakte bleiben abgehakt.
- **Verfügbare Ressourcen** (links unten): trage hier ein, was du schon hast. **alle 0** setzt alles zurück.

### Häufige Aktionen

- Bauplan wählen: Anzahl im Feld unten auf der Kachel eintragen, dann **+** klicken.
- Liste weitergeben: **📋 Kopieren**, **⬇ .txt** oder **⬇ .csv**.
- Auswahl und Bestand sichern: unter **Auswahl & Bestand** auf **💾 Speichern** (JSON-Datei), später mit **📂 Laden** zurückholen.
- Mehr Treffer: unten im Katalog auf **… N weitere anzeigen** klicken.

### Daten und Speicherung

- Rezepte kommen von [star-head.de](https://star-head.de); Baupläne, die dort fehlen, sowie Namen und Kategorien aus den Spieldaten (ab 1.16.0, `bauplaene_spiel.json`). Die Herkunft kommt aus den Spieldaten von Star Citizen: welcher Auftrag einen Bauplan aus welchem Pool gibt (`bauplan_quellen.json`, bei jedem Patch neu gebaut). „1 von 16 im Pool“ heißt: Der Auftrag gibt einen Bauplan aus einem Pool mit 16 Bauplänen; ob schon gelernte ausgenommen sind, ist nicht geprüft. Fehlt die Herkunft in den Spieldaten, steht die Quelle von star-head mit dem Zusatz „laut star-head“. Die Angaben sind patch-abhängig, prüfe sie im Spiel nach.
- Bilder kommen aus dem [Star Citizen Wiki](https://starcitizen.tools/) und werden beim Ansehen von dort geladen. Ohne Internet bleiben die Kacheln ohne Bild.
- Die Seite läuft auch als Offline-Kopie (`SC_Bauplan_Planer.html`), die Daten sind eingebacken.
- **Neuesten Stand laden (GitHub)** holt den täglich gebauten Datenstand. Ist er schon aktuell, sagt die Seite das.
- Auswahl, Bestand, erworbene Baupläne, Sprache, Hell/Dunkel und der Schalter **nur ausgewählte** bleiben nur in deinem Browser (localStorage). Suche und Filter werden nicht gespeichert.

## Tutorial: Materialbedarf planen

Ziel: Du willst zwei Rüstungsteile bauen und wissen, welche Materialien dir noch fehlen.

1. Öffne den Planer. Am Handy tippst du oben auf den Reiter **Katalog**.
2. Klicke auf **alle Kategorien** und setze den Haken bei **Rüstung**. Klicke daneben, um die Liste zu schließen.
3. Grenze bei Bedarf mit **alle Unterkategorien** weiter ein, zum Beispiel auf **Leichte Rüstung**.
4. Tippe den Namen des Teils ins Suchfeld. Die Trefferzahl steht rechts in der Filterleiste.
5. Trage auf der Kachel unten die Anzahl ein (Standard ist 1) und klicke **+**. Der Bauplan erscheint in der Auswahlleiste über dem Katalog.
6. Wiederhole das für das zweite Teil. Mit **−** und **+** in der Auswahlleiste änderst du die Anzahl, mit **✕** entfernst du einen Bauplan.
7. Sieh dir links die **Beschaffungsliste** an. Sie summiert Material und **benötigt** über alle gewählten Baupläne. Gleiches Material mit unterschiedlicher Mindestqualität steht in eigenen Zeilen.
8. Trage unter **Verfügbare Ressourcen** ein, was du schon hast. Materialien, die deine Auswahl braucht, sind dort farbig hervorgehoben.
9. Jetzt zeigt die Beschaffungsliste die Spalte **noch**. Ein **✓** heißt: dein Bestand reicht.
10. Klicke **📋 Kopieren**, um die Liste in die Zwischenablage zu legen, oder lade sie mit **⬇ .txt** oder **⬇ .csv** herunter.

### Tipps

- Mit **nur ausgewählte** siehst du im Katalog nur deine Auswahl. Blenden andere Filter gewählte Baupläne aus, bietet der Katalog **Filter zurücksetzen** an.
- Materialien sind raffinierte Rohstoffe. Du kaufst sie an Raffinerien oder im TDD oder raffinierst sie selbst.
- Die .csv-Datei hat die Spalten Material, MinQuality, Need, Stock und Left.

## Tutorial: Erworbene abgleichen

Ziel: Du willst sehen, welche Baupläne dir noch fehlen, und deinen Stand auf einem anderen Gerät weiterführen.

1. Klicke über dem Katalog auf **📜 Aus Game.log lesen**. Hast du im Handels-Planer oder im Spieler-Cockpit schon einen Log-Ordner gewählt, nimmt der Planer diesen; der Browser fragt höchstens nach der Erlaubnis.
2. Sonst wähle den Ordner **StarCitizen** (oder **LIVE** darin). Der Planer liest `Game.log` und alle Sicherungen in `logbackups`. Die Dateien bleiben auf deinem Rechner.
3. Die Zeile daneben zeigt den Fortschritt und danach, wie viele Baupläne du hast und aus wie vielen Logs das kommt.
4. Erworbene Baupläne tragen jetzt das Abzeichen **✓ erworben** und einen grünen Rand links. Fährst du mit der Maus über das Abzeichen, siehst du, woher die Angabe kommt.
5. Fehlt ein Bauplan, weil das alte Log nicht mehr da ist, klicke auf seiner Kachel auf **habe ich**.
6. Wähle in der Filterleiste **nur nicht erworben** und kombiniere das mit Kategorie, Größe oder Grade. Am Handy findest du das Feld unter **Weitere Filter**. Die Quellenzeile der Kachel nennt die Aufträge, die den Bauplan geben.
7. Klicke unter **Auswahl & Bestand** auf **💾 Speichern**. Du bekommst die Datei `SC_Bauplan_Zustand.json` mit Auswahl, Bestand und erworbenen Bauplänen.
8. Öffne den Planer auf dem anderen Gerät oder in einem anderen Browser und klicke **📂 Laden**. Wähle die gespeicherte Datei.
9. Auswahl, Bestand und erworbene Baupläne sind wieder da.

### Tipps

- Baupläne, die jeder von Anfang an hat, zählen immer als erworben.
- Neue Baupläne erscheinen beim Spielen von selbst, solange die Seite offen ist und der Browser Zugriff auf den Ordner hat (Chrome, Edge). In Firefox wählst du den Ordner jedes Mal neu.
- Deine eigene Markierung gilt vor Log und Datei. Eine neue SCDL-Datei ersetzt nur die vorige SCDL-Datei.
- Logs vom Testserver (PTU) zählen nicht.
- **📂 Laden** ersetzt deine aktuelle Auswahl und deinen Bestand durch den Inhalt der Datei.
- Ist ein gewählter Bauplan nach einer Datenaktualisierung nicht mehr im Katalog, ist er in der Auswahlleiste durchgestrichen und zählt nicht in der Summe.

## Blueprint Tracker: welche Mission gibt welchen Bauplan?

Der Blueprint Tracker ist eine eigene Seite neben dem Planer: <https://jaegerfeld.github.io/StarCitizen-Bauplan-Planer/tracker.html>. Er zeigt, welche Missionen einen Bauplan geben können. Die Missionen stammen aus den Spieldaten.

1. **Baupläne:** Die Baupläne sind nach Art gegliedert (Rüstung, Helme, FPS-Waffen …), darunter nach Unterart (zum Beispiel Schwere Rüstung, Kraftwerk) und bei Schiffskomponenten nach Gütegrad (A bis D, innerhalb nach Größe). Klapp die Ebenen auf oder such nach Name, Art, Unterart, Mission oder Organisation; eine Suche öffnet alle Ebenen. Ein Klick auf einen Bauplan zeigt seine Missionen mit Organisation, System, Mindestrang und „1 von n im Pool“.
2. **Missionen:** Diese Ansicht zeigt je Mission alle Baupläne, die sie geben kann, und wie viele davon du schon hast. Mit „meiste fehlende Baupläne“ steht oben, was dir am meisten bringt.
3. **Filter:** Art, Organisation, System, „nur fehlende“ und „nur mit Mission“ (ist am Anfang an).
4. **Missionstext und Ort:** **„📄 Missionstext“** an jeder Mission öffnet ihre Beschreibung aus dem Spiel, in allen drei Ansichten. Hat eine Mission mehrere Texte, stehen sie als Varianten untereinander. **„📍 Angebot in“** nennt, wo das Spiel die Mission anbietet, zum Beispiel „Hurston und Umgebung (Stanton)“ oder „ganzes System Nyx“; im Textfenster stehen alle Orte, die die Spieldaten dazu nennen. Das steht so in den Spieldaten (Bedingung des Auftrags) und ist im Spiel noch nicht gegengeprüft. Fehlt das System im Auftrag selbst, nimmt der Tracker es von diesem Ort.
   - Die Texte sind im englischen Original eingebaut. Für deutsche Texte nutzt der Tracker die Sprachdatei deiner Übersetzung: die, die du im Ruf-Reiter gewählt hast, oder du wählst sie im Textfenster mit **„Sprachdatei wählen“** (`StarCitizen\LIVE\data\Localization\<Sprache>\global.ini`). Fehlende Texte bleiben englisch, mit Hinweis.

Erworbene Baupläne übernimmt der Tracker aus dem Planer (Tutorial oben), deinen Ruf aus dem Ruf-Reiter. Er braucht dafür denselben Browser. Mit einem Ruf-Stand steht beim Rang „✓ freigeschaltet“ oder „noch ≈ … XP“.

### Merkliste

1. Such in „Baupläne“ einen Bauplan, den du willst, klapp ihn auf und tipp auf **„☆ Will ich“**. Der Tracker merkt den Bauplan und alle Missionen, die ihn geben können. Eine einzelne Mission merkst du mit **„＋ merken“**, in beiden Ansichten.
2. Im Reiter **„Merkliste“** stehen die gemerkten Missionen. Oben steht der Stand, je Mission die Wunsch-Baupläne, für die sie gemerkt ist.
3. **„📜 Aus Game.log lesen“** liest deine Logs, nur auf deinem Rechner. Beim ersten Mal wählst du den Ordner `StarCitizen\LIVE`; er gilt auch für den Planer und das Cockpit. Danach zeigt eine Mission „▶ angenommen“, solange sie im laufenden Spiel offen ist, und „✓ n× abgeschlossen“. Gezählt wird ab dem Zeitpunkt, an dem du sie gemerkt hast. Abgebrochene und gescheiterte Aufträge zählen nicht.
4. Stimmt etwas nicht, korrigierst du es von Hand: **„＋1 erledigt“**, **„zurücksetzen“** (zählt ab jetzt neu), Notiz, **„✕ entfernen“**.
5. Ob ein Bauplan erworben ist, übernimmt der Tracker aus dem Planer. Lies dort die Logs ein oder hak ihn dort ab. Sind alle Wunsch-Baupläne einer Mission da, sagt die Liste das; entfernen musst du sie selbst.

Ob du einen Bauplan aus einer Mission wirklich bekommst, entscheidet das Spiel: Eine Mission gibt einen Bauplan aus ihrem Pool, „1 von n“.

## Fragen

### Warum sind manche Kacheln ohne Bild?

Nicht jeder Gegenstand hat ein Bild im Wiki. Offline werden gar keine Bilder geladen.

### Warum findet der Planer nicht alle meine Baupläne?

Er sieht nur, was in den Logs steht. Nach einer Neuinstallation oder auf einem neuen Rechner fehlen alte Logs; markiere die Baupläne dann mit **habe ich**. Erkannt werden Logs eines englischen Spiels und eines Spiels mit deutscher Übersetzung. Steht ein Bauplan unter „fehlen im Katalog“, wurde er erkannt, aber der Katalog führt ihn noch nicht, zum Beispiel kurz nach einem neuen Patch.

### Brauche ich den SC-Deutsch-Launcher?

Nein. Nutzt du ihn, kannst du seine Datei `sc_bp_erledigt.json` zusätzlich unter **Mehr** einlesen.

### Warum ist **nur ausgewählte** gesperrt?

Du hast noch keinen Bauplan gewählt. Wird die letzte Auswahl entfernt, schaltet sich der Schalter selbst aus.

### Stimmen die Rezepte?

Die Daten kommen von star-head.de und hängen vom Patch ab. Prüfe Mengen und Quellen im Spiel nach.

### Geht meine Auswahl verloren, wenn ich den Browser-Speicher lösche?

Ja. Sichere sie vorher mit **💾 Speichern** als Datei.
