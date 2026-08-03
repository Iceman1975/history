# Lernhilfe Geschichte — 8. Klasse Gymnasium Bayern

Vorbereitung auf eine Nachprüfung. Jede Einheit besteht aus einem
**Wissensteil zum Anhören** und einem anschließenden **Fragenteil**, dessen
Freitextantworten gegen einen hinterlegten Erwartungshorizont geprüft werden.

Der Stoff reicht von der Aufklärung bis zum Ersten Weltkrieg und ist auf
weitere Jahrgangsstufen erweiterbar. Neben Freitextaufgaben gibt es
Multiple-Choice und Zuordnungsaufgaben, die der Server ohne Sprachmodell
sofort auswertet.

---

## Schnellstart

```bash
pip install -r requirements.txt
```

Dann `.env.example` nach `.env` kopieren und die Schlüssel eintragen.
Die Datei wird von `lernhilfe.py` **selbst gelesen** — du musst sie nicht
in die Shell laden, weder unter Windows noch unter Linux.

```bash
python lernhilfe.py check     # zeigt, was gefunden wurde
python lernhilfe.py web       # content.js erzeugen
python lernhilfe.py serve     # http://localhost:8000
```

Ohne Audiodateien liest der Browser mit seiner eigenen Stimme vor. Das
funktioniert sofort, klingt aber deutlich hölzerner als die gerenderten MP3s.

### Wenn etwas nicht läuft

`python lernhilfe.py check` ist die erste Anlaufstelle. Es zeigt den
Projektordner, ob die `.env` gefunden wurde, welche Schlüssel gesetzt sind
(gekürzt dargestellt) und wie viele Inhalte geladen wurden.

Alle Pfade sind relativ zu `lernhilfe.py`, nicht zum Arbeitsverzeichnis —
der Aufruf funktioniert also auch aus einem anderen Ordner heraus.

## Sprachausgabe erzeugen

```bash
python lernhilfe.py voices                    # eigene Sammlung
python lernhilfe.py voices --library          # Gemeinschaftsbibliothek, deutsch
python lernhilfe.py sample --voice <ID>       # Testsatz rendern, ~260 Zeichen
```

In der Standardsammlung ist meist nur **eine** deutsche Stimme enthalten
(Sabrina, `cqPdIo76zSHFDcSZpFov`). Mit `--library` durchsuchst du die
Gemeinschaftsbibliothek nach weiteren — im kostenlosen Tarif ist die über
die Schnittstelle allerdings gesperrt; dann auf elevenlabs.io unter
*Voices → Explore* aussuchen und der eigenen Sammlung hinzufügen.

`eleven_multilingual_v2` lässt **jede** Stimme Deutsch sprechen. Eine
englischsprachige Stimme trägt dabei aber ihren Akzent mit — für Lerntexte
lohnt eine deutsche Stimme mit erzählender Färbung.

Der `sample`-Befehl rendert einen Testsatz mit den vier Aussprachefallen des
Stoffs: Reichsdeputationshauptschluss (Kompositum), Montgelas (französisch),
Ancien Régime (Nasal) und „17. Juni 1789" (Datum statt Ziffernfolge). Ein
Aufruf kostet fast nichts und beantwortet die Stimmfrage schneller als eine
ganze Lektion.

```bash
python lernhilfe.py audio --lesson l-01-02    # dann eine Lektion probehören
python lernhilfe.py audio                     # dann alles
python lernhilfe.py web                       # Manifest ins content.js einarbeiten
```

Erneutes Rendern überspringt unveränderte Abschnitte. Der Vergleich läuft
über einen Hash aus Text, Modell und Stimme. Korrigierst du einen Satz,
wird nur dieser eine Abschnitt neu erzeugt.

**Abbrüche sind unkritisch.** Das Manifest wird nach jedem Abschnitt
gesichert, Dateien werden erst vollständig geschrieben und dann umbenannt.
Bricht der Lauf ab — Verbindungsfehler, Strg+C, Stromausfall —, ruf einfach
denselben Befehl erneut auf. Bereits Gerendertes wird übersprungen, es
werden keine Credits doppelt verbraucht.

Bei Verbindungsabbrüchen mitten in der Übertragung wiederholt das Skript
bis zu viermal mit wachsender Wartezeit. Jede Antwort wird auf eine gültige
MP3-Kennung geprüft, damit keine abgebrochene Übertragung als fertige Datei
im Manifest landet.

**Teilweise gerendert ist nutzbar.** Abschnitte mit Aufnahme werden
abgespielt, Abschnitte ohne vom Browser vorgelesen — innerhalb derselben
Lektion. `python lernhilfe.py web` meldet, wie viele Abschnitte verknüpft
wurden.

Nach jedem Rendern **muss** `python lernhilfe.py web` laufen. Sonst kennt
das Frontend die neuen Dateien nicht und nimmt weiter die Browserstimme.

**Aussprache prüfen.** Erfahrungsgemäß problematisch: Montgelas (französisch),
Reichsdeputationshauptschluss, Ancien Régime, Kiautschou, Gavrilo Princip.
Bei Bedarf lässt sich in ElevenLabs ein Aussprachewörterbuch hinterlegen und
über `pronunciation_dictionary_locators` einbinden.

## Spracheingabe bei Freitextaufgaben

Der "Sprechen"-Knopf bei Freitextaufgaben nutzt, wo verfügbar,
`window.SpeechRecognition` - live, kostenlos, direkt im Browser (Chrome,
Edge, die meisten Android-Browser). **Safari unter iOS und macOS
implementiert dieses Web-API bis heute nicht.** Ohne Fallback bliebe dort
nur Tippen.

Deshalb nimmt das Frontend dort stattdessen über `MediaRecorder` (von iOS
Safari seit Version 14.3 unterstützt) eine Audiodatei auf und schickt sie
an `POST /api/speech-to-text`. Der Server transkribiert sie über
ElevenLabs Scribe (`ELEVENLABS_API_KEY` - dieselbe Variable wie für die
Sprachausgabe) und schickt nur den erkannten Text zurück; die Aufnahme
selbst wird nicht gespeichert. Fehlt der Schlüssel, meldet der Endpunkt
das klar zurück, statt den Server abstürzen zu lassen - `need()` (das bei
CLI-Befehlen wie `audio` per `sys.exit()` abbricht) wird im Request-Handler
bewusst nicht verwendet.

Welcher Weg greift, entscheidet `speechInputSupported()` beim Rendern der
Aufgabe: `window.SpeechRecognition` zuerst, sonst `getUserMedia` +
`MediaRecorder`, sonst gar keine Spracheingabe (Mikrofonzugriff verweigert
oder Browser ohne beides). Verlässt man die Frage mitten in einer
Aufnahme, bricht `stopMicCapture()` sie sauber ab - kein hängender
Mikrofonzugriff, keine verspätete Transkription in der falschen Frage.

## Konten und Lernstand

`python lernhilfe.py serve` verlangt jetzt eine Anmeldung. Beim ersten
Aufruf legt man sich über "Registrieren" ein Konto an (Benutzername,
Passwort mit mindestens 8 Zeichen) — praktisch für Geschwister oder eine
ganze Klasse, jede Person bekommt ihren eigenen Fortschritt.

Passwörter liegen gehasht (PBKDF2) in `data/lernhilfe.db`, einer
SQLite-Datei, die beim ersten Start entsteht und **nicht** im Repository
landet. Jeder Aufgabenversuch, jeder gehörte Wissenstext und jede
ausgelöste Wiederholungskarte wird dort dem angemeldeten Konto zugeordnet
— nicht mehr nur im `localStorage` des Browsers. Ein Rechnerwechsel oder
gelöschte Browserdaten kosten damit keinen Fortschritt mehr.

Über den Knopf **Lernstand** auf der Startseite öffnet sich ein Dashboard:
Fortschritt je Kapitel, offene Wiederholungskarten, durchschnittliche
Trefferquote und die letzten Versuche.

Jede Aufgabe bringt Punkte: Multiple-Choice 1 Punkt, Zuordnung 1 Punkt je
Paar, Freitext die Summe der Aspektgewichte aus dem Erwartungshorizont.
`lernhilfe.py web` berechnet daraus je Kapitel die insgesamt erreichbare
Punktzahl (`counts.maxPoints`); der Server liefert zu jeder Aufgabe das
beste bisher erzielte Ergebnis. Aus erreichten zu erreichbaren Punkten
ergibt sich eine Note (Notenschlüssel: ab 92 % Note 1, ab 81 % Note 2, ab
67 % Note 3, ab 50 % Note 4, ab 30 % Note 5, darunter Note 6 — eine grobe
Orientierung, keine echte Schulnote). Punktestand und Note stehen sowohl
auf der Startseite als auch im Lernstand-Dashboard, jeweils zusammen mit
den passenden Mitschrift-Seiten des Kapitels.

### Admin-Konto

Ein Konto mit dem Benutzernamen exakt `admin` bekommt einen zusätzlichen
Knopf **Admin** auf der Startseite. Dahinter liegt eine Übersicht aller
angelegten Konten (gehörte Wissenstexte, bearbeitete Aufgaben, Ø Quote,
Note, offene Wiederholungskarten, letzte Aktivität) und, pro Klick auf
einen Namen, der volle Verlauf: bei Freitextaufgaben der eingereichte
Antworttext samt Aspekt-für-Aspekt-Bewertung, bei Multiple-Choice die
gewählte gegen die richtige Option, bei Zuordnung welche Paare falsch
zugeordnet wurden. Das beantwortet nicht nur "wie gut", sondern "woran
genau" es noch hakt.

Es gibt bewusst keine eigene Rollenverwaltung — ein einzelner
Klassen-/Familienserver braucht keine, der Benutzername selbst ist die
Berechtigung. Die Prüfung sitzt serverseitig (`_require_admin` in
`lernhilfe.py`), nicht nur im Frontend versteckt.

### Frage des Tages

Auf der Startseite erscheint eine Karte mit einer täglich wechselnden
Verständnisfrage — ausschließlich aus Freitextaufgaben (AFB II/III, per KI
bewertet) zu bereits gehörten Wissenstexten, nie aus Multiple-Choice oder
Zuordnung. Die Auswahl ist deterministisch aus Benutzername und
Kalendertag abgeleitet: an einem Tag für dieselbe Person stabil, am
nächsten Tag und für andere Personen unterschiedlich. Ohne mindestens
einen gehörten Wissenstext bleibt die Karte leer — es gibt ja noch nichts
zu wiederholen. Die Beantwortung läuft über denselben `/api/evaluate`-Weg
wie jede andere Freitextaufgabe; es gibt dafür keine separate Logik.

### Wusstest du schon?

Direkt darunter zeigt eine zweite Karte einen kurzen, sachlich geprüften
Fakt - einen je Kapitel-Thema, in `FUN_FACTS` in `web/index.html` hinterlegt
(aktuell 34 Fakten über alle sieben Kapitel verteilt). Anders als die Frage
des Tages ist das kein personalisierter Lerninhalt, sondern für alle
Nutzer am selben Kalendertag derselbe Fakt - die Auswahl wechselt einmal
täglich der Reihe nach durch die Liste, ohne Wiederholung, bis sie von
vorn beginnt. Neue Fakten einfach am Ende von `FUN_FACTS` ergänzen.

### Lernplan

Über den Knopf **Lernplan** auf der Startseite öffnet sich ein fester
Zeitplan für die Nachprüfung Geschichte, Bayern, 8. Klasse Gymnasium: vom
3. August bis zum 9. September, Woche für Woche ein bis zwei Kapitel,
dazwischen zwei Zwischentests (30 Minuten) und am Ende der Übungstest zur
Nachprüfung selbst (60 Minuten). Der Zeitplan steht als `LERNPLAN`-Konstante
in `web/index.html` — Daten und Kapitelzuordnung dort anpassen, falls sich
der tatsächliche Prüfungstermin ändert.

Ein Test zieht per Zufall eine Mischung aus Freitext-, Multiple-Choice- und
Zuordnungsaufgaben aus den angegebenen Kapiteln (unabhängig davon, ob die
zugehörigen Wissenstexte schon gehört wurden — ein Übungstest soll ja
gerade prüfen, was noch fehlt) und läuft mit sichtbarem Countdown. Läuft
die Zeit ab, endet der Test automatisch und zeigt das Fazit mit dem, was
bis dahin bearbeitet war. Jede einzelne Antwort läuft über dieselben
`/api/evaluate`- und `/api/quiz/check`-Endpunkte wie sonst auch und zählt
genauso zu Punkten, Note und der Admin-Ansicht — nur das grüne Häkchen
"erledigt" in der Planübersicht selbst ist rein lokal (`localStorage`) und
nicht Teil des serverseitig gespeicherten Lernstands.

### Startseite als Dashboard

Die Startseite begrüßt namentlich und zeigt direkt zwei Karten: wo man
gerade im Lernplan steht (aktuelle Woche oder anstehender Test, plus
Countdown bis zur Nachprüfung) und den Lernfortschritt insgesamt (gehörte
Wissenstexte, Punkte, Gesamtnote) — beide verlinken auf die volle Ansicht.
Jedes Kapitel hat außerdem ein eigenes farbiges Icon (`CHAPTER_STYLE` in
`web/index.html`) statt der schlichten Kapitelnummer, zur schnelleren
Orientierung und damit die Seite für die Zielgruppe (8. Klasse) weniger
nach Verwaltungssoftware aussieht.

## Docker

```bash
docker compose up --build
```

Audio wird bewusst **nicht im Image gerendert** — das kostet Geld und gehört
einmalig auf den Entwicklungsrechner, aufgerufen wird dabei nur die
ElevenLabs-API. Die fertigen MP3-Dateien liegen als normale Dateien im
Repository und werden beim Bauen mitkopiert; `web/audio` lässt sich beim
Start trotzdem als Volume einhängen, um sie ohne Neubau zu aktualisieren.
`data/` immer als Volume einhängen, sonst verliert der Container bei jedem
Neustart alle Konten und den gespeicherten Lernstand.

**CI:** `.github/workflows/docker-image.yml` baut bei jedem Push auf `main`
automatisch ein Image für `linux/amd64` und `linux/arm64` und veröffentlicht
es nach `ghcr.io/iceman1975/history` (Tags `latest` und die volle Commit-SHA).
Kein zusätzliches Secret nötig — der Workflow nutzt den von GitHub Actions
automatisch bereitgestellten `GITHUB_TOKEN` mit Paketschreibrechten. Fertiges
Image ziehen:

```bash
docker pull ghcr.io/iceman1975/history:latest
```

Das Paket ist standardmäßig privat, solange das Repository es ist. Es unter
GitHub → Packages → history → Package settings sichtbar/öffentlich zu
machen, ist ein bewusster, separater Schritt.

### Produktivbetrieb mit eigener Domain und TLS-Zertifikat

`compose.yaml` ist für die lokale Entwicklung gedacht: Es baut das Image
selbst und liefert nur über `http://localhost:8000`, ohne Zertifikat.

Für einen Server mit eigener Domain liegt `compose.prod.yaml` bei. Es zieht
das von der CI veröffentlichte Image (statt selbst zu bauen) und stellt
zusätzlich [nginx-proxy-manager](https://nginxproxymanager.com/) davor, das
sich um das TLS-Zertifikat kümmert — kostenlos über Let's Encrypt, inklusive
automatischer Verlängerung, ganz ohne eigene nginx- oder certbot-Konfiguration:

```bash
cp .env.example .env   # ausfüllen
docker compose -f compose.prod.yaml up -d
```

Danach unter `http://<server>:81` in der NPM-Oberfläche einen Proxy Host
anlegen (Domain → weiterleiten an `app:8000`) und im SSL-Tab ein
Let's-Encrypt-Zertifikat anfordern. Genaueres steht im Kopfkommentar von
`compose.prod.yaml`. Voraussetzung: Die Domain zeigt per DNS bereits auf den
Server, sonst schlägt die Let's-Encrypt-Validierung fehl. Port 81 nach der
Einrichtung per Firewall auf die eigene IP einschränken.

---

## Aufbau

```
content/     Fachinhalte als YAML — die eigentliche Substanz des Projekts
content/quellen/  Rohtext der Unterrichtsmitschriften (Markdown)
web/         Statisches Frontend, keine Abhängigkeiten außer Google Fonts
web/quellen/ Aus content/quellen/ erzeugte Lesefassung, nicht im Repo
docs/        Entwurfsentscheidungen und Prompt-Vorlagen
lernhilfe.py Audio-Rendering, content.js-Erzeugung, Entwicklungsserver
db.py        Benutzer, Sitzungen und Lernfortschritt (SQLite)
data/        lernhilfe.db — wird beim ersten "serve" angelegt, nicht im Repo
```

### Die drei Ebenen der Inhalte

**Wissenskapitel** (`wissenskapitel-*.yaml`) sind fürs Hören geschrieben:
kurze Hauptsätze, keine Abkürzungen. Jeder Abschnitt trägt ein Feld `teaches`,
das auf die Aspekte verweist, die er vermittelt. Dadurch kann die App nach dem
Fragenteil zu genau der Passage zurückspringen, die eine Lücke erklärt.

**Aufgaben** sind nach Anforderungsbereichen gestuft:

| AFB | Art | Bewertung |
|-----|-----|-----------|
| I | Fakten, Begriffe, Daten | Multiple-Choice oder Karteikarten |
| II | Zusammenhänge erklären | Aspekte mit Gewichten, oder Zuordnung |
| III | Urteilen, Stellung nehmen | Argumentationsstruktur, **kein** vorgegebenes Ergebnis |

Freitext (`free_text_tasks`) geht über `/api/evaluate` ans Sprachmodell.
Multiple-Choice (`multiple_choice_tasks`) und Zuordnung (`matching_tasks`)
prüft der Server deterministisch über `/api/quiz/check` - kein
Sprachmodell nötig, kostet nichts und antwortet sofort. Karteikarten
(`cards`) und Reihenfolge-Aufgaben (`sequence_tasks`) liegen ebenfalls in
den YAML-Dateien, werden im Frontend aber noch nicht ausgespielt.

Bei Multiple-Choice und Zuordnung gilt dasselbe Prinzip wie beim Freitext:
Die Lösung steht nicht in `content.js`. Bei der Zuordnung bekommen linke
und rechte Spalte absichtlich unabhängig verteilte Kennungen (siehe
`_matching_layout` in `lernhilfe.py`) - sonst ließe sich die richtige
Zuordnung allein aus den IDs ablesen.

**Quellen.** Zu manchen Lektionen gehört eine echte Unterrichtsmitschrift
(`content/quellen/`). `python lernhilfe.py web` rendert sie zu statischem
HTML unter `web/quellen/`; ein Link "📄 ... ansehen" führt direkt aus der
Lektion dorthin. Die Hörtexte sind trotzdem keine Kopie der Mitschrift,
sondern eigens für die Sprachausgabe geschriebene Lerntexte auf ihrer
Grundlage.

**Längsschnitte** laufen quer zu den Kapiteln. Der Bayern-Längsschnitt
(`kapitel-03`) dupliziert nichts, sondern verweist über `references` auf
Items aus den Kapiteln 1, 2, 4 und 5. Kapitel sind deshalb ein Graph,
kein Baum.

---

## Wichtige Entwurfsentscheidungen

**Der Erwartungshorizont bleibt auf dem Server.** `content.js` enthält nur
Lerntexte und Fragestellungen. Die Aspekte kommen erst mit der
Bewertungsantwort zurück. Stünden sie im Frontend, wären die Musterlösungen
mit zwei Klicks in den Entwicklertools lesbar.

**Das Modell erkennt, es bewertet nicht.** Es entscheidet je Aspekt nur
`erfuellt` / `teilweise` / `fehlt` und muss dafür ein wörtliches Belegzitat
aus der Schülerantwort liefern. Die Punktzahl rechnet Python aus Status und
Gewicht. Sprachmodelle sind gut im Erkennen und schlecht im Zählen.

**Fehlkonzepte kosten keine Punkte.** Sie lösen eine Wiederholungskarte aus.
„Der Sturm auf die Bastille löste die Revolution aus" ist ein
Verständnisfehler, kein Betrug — Abzug bestraft, die Karte behebt.

**AFB III hat keine richtige Antwort.** Bewertet wird die Struktur: Argument,
Gegenargument, Beleg, begründetes Urteil. Wäre eine Position hinterlegt,
würde die App Meinungsanpassung trainieren statt Urteilsfähigkeit — und in
der echten Prüfung punktet das Gegenteil.

**Vorgerendertes Audio statt Sprachsynthese im Browser.** Die Lerntexte sind
fester Inhalt, also reicht einmaliges Rendern. Damit funktionieren Pause,
Sprung und Tempo über ein normales `<audio>`-Element korrekt. Die
Web Speech API bleibt nur Rückfallebene — und dort wird bewusst **nicht**
`speechSynthesis.pause()` verwendet, weil das in Chromium unzuverlässig ist
und teilweise `onend` auslöst.

---

## Stand der Inhalte

| Kapitel | Karten | Aufgaben | Lektionen | Abschnitte |
|---------|-------:|---------:|----------:|-----------:|
| 0 Die Aufklärung | 0 | 12 | 3 | 12 |
| 1 Französische Revolution | 11 | 13 | 5 | 25 |
| 2 Restauration und Revolution | 11 | 15 | 4 | 20 |
| 3 Längsschnitt Bayern | 5 | 3 | 2 | 10 |
| 4 Industrialisierung | 11 | 10 | 3 | 15 |
| 5 Kaiserreich | 12 | 13 | 4 | 18 |
| 6 Imperialismus und Weltkrieg | 13 | 11 | 4 | 20 |
| **Summe** | **63** | **77** | **25** | **120** |

Kapitel 0 ist das erste Kapitel, das aus einer echten Unterrichtsmitschrift
entstanden ist (`content/quellen/aufklaerung/`), nicht nur aus dem
Schulbuch. Die Mitschrift deckt inhaltlich auch die Kapitel 1, 2, 4, 5 und
6 ab; ihre Inhalte und die Liste bekannter Übertragungsfehler sind
inzwischen vollständig eingearbeitet - als zusätzliche Lektionsabschnitte,
neue Aufgaben und verlinkte Quellenseiten (`web/quellen/`).

Der Stoff ist damit inhaltlich vollständig. Die Schreibregeln für weitere
Lektionen stehen als Kommentarblock oben in `wissenskapitel-01.yaml`.

`python lernhilfe.py check` prüft alle `teaches`-Verweise gegen die
tatsächlichen Aufgaben-IDs und meldet Abschnitte mit auffälliger Länge.
Ein Tippfehler in einem Verweis schaltet sonst still den Knopf
„Abschnitt anhören" ab, ohne dass es jemandem auffällt.

## Kalibrierung

Vor jeder Änderung am Bewertungs-Prompt: je Aufgabentyp fünf feste
Testantworten durchlaufen lassen (gut, mittelmäßig, falsch, thematisch
daneben, leer) und die Quoten vergleichen. Sollwerte und Vorgehen stehen in
`docs/bewertungs-prompt.md`. Ohne diesen Test verschiebt sich die
Bewertungshärte unbemerkt — und das merkst du erst, wenn jemand
demotiviert aufhört.

## Offene Punkte

- Die Anmeldung ist bewusst einfach gehalten: ein Benutzername, ein
  Passwort, keine E-Mail-Verifizierung, kein Passwort-Reset. Für den
  Einsatz im offenen Internet (statt im Heim- oder Klassennetz) fehlt
  außerdem HTTPS — der Entwicklungsserver liefert nur HTTP, das
  Sitzungscookie reist also unverschlüsselt.
- Der Lernplan ist ein fest verdrahteter Kalender, kein echter
  Terminplaner: Verschiebt sich der tatsächliche Prüfungstermin, muss die
  `LERNPLAN`-Konstante von Hand angepasst werden. Auch kein klassisches
  Spaced Repetition - die Wiederholungskarten aus Fehlkonzepten laufen
  unabhängig vom Kalender weiter, statt gezielt vor die Prüfung gelegt zu
  werden.
- Der "erledigt"-Haken bei den Lernplan-Tests liegt nur im `localStorage`
  des Browsers, nicht in der Datenbank - auf einem anderen Gerät oder nach
  gelöschten Browserdaten fehlt er wieder, obwohl die einzelnen
  Testantworten selbst serverseitig erhalten bleiben.
- Karteikarten (`cards`) und Reihenfolge-Aufgaben (`sequence_tasks`) liegen
  in den YAML-Dateien, werden im Frontend aber noch nicht ausgespielt.
  Zuordnung (`matching_tasks`) und Multiple-Choice sind es inzwischen.
- Karteikarten (`cards`) und Reihenfolge-Aufgaben (`sequence_tasks`) fließen
  deshalb auch nicht in `counts.maxPoints` und die Note ein.
