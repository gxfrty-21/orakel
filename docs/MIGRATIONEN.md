# Datenbankmigrationen

Das Schema der Fakten-Datenbank liegt nicht mehr als Python-String im Code,
sondern in nummerierten Dateien unter `orakel/migrations/`. Angewendet wird
ausschliesslich beim Start; die Historie steht in der Tabelle
`schema_migrationen`.

## Dateien

| Datei | Inhalt |
|---|---|
| `0001_basis.sql` | Grundschema: Kerzen, Artikel, Trades, Ereignisse, Nexus, Intel |
| `0002_company.sql` | Agenten, Aufgaben, Ereignisse, Sitzungen der Company-Schicht |
| `0003_spalten_nachziehen.sql` | Spalten, die ältere Datenbanken noch nicht haben |
| `0004_laeufe.sql` | Warteschlange für lange Engine-Läufe |
| `0005_laeufe_versuche.sql` | Versuchszähler gegen Absturzschleifen |
| `0006_datenimporte.sql` | Prüfsummen-Register für den CSV-Import |
| `0007_lernen.sql` | Momentaufnahmen der Selbstlernschleife |
| `0008_datenimporte_nachziehen.sql` | Prüfsummen-Register für Bestände mit abweichender Nummer 6 |
| `0009_crawler.sql` | Spider-Crawler: Läufe, Seiten (Warteschlange), Kanten, Abrufprotokoll, robots.txt je Host |
| `0010_crawler_inhalt.sql` | Spider-Crawler: Haupttext je Seite, Zitate und Belege, Duplikat-Verweis (`duplikat_von`) |
| `0011_crawler_routing.sql` | Spider-Crawler: Entscheidungen mit Protokoll, offene Freigaben, Priorität der Warteschlange |
| `0012_crawler_weiterleitung.sql` | Spider-Crawler: welche Seite mit welcher Weiterleitung an eine Abteilung ging (jede Seite höchstens einmal) |
| `0013_veroeffentlichungstermine.sql` | Veröffentlichungstermine aus offiziellen iCal-Kalendern: Zeitpunkt (UTC), Versuche, Ergebnis der Abfrage zum Termin |
| `0014_latenz.sql` | Stufen-Latenz: Messungen je Stufe mit UTC-Zeitstempeln, p50/p95; genauer Abrufzeitpunkt der Artikel; Index für die Crawler-Abrufzeit der Kette |
| `0015_evidenz.sql` | Prüfpass: Datenfingerabdruck, Zeitraum, Kerzenzahl, Config-Hash, Commit und Strategieversion je Validierung; Index auf dem Fingerabdruck |
| `0016_holdout.sql` | Holdout-Protokoll: jede Öffnung mit Lauf, Symbol, Strategie, Parameter-Hash, Datenfingerabdruck, Zweck, Zeitpunkt, Ergebnis und Grund; Index auf Datenbasis und Validierung |
| `0017_paper_nachweis.sql` | Paper-Nachweis: vorab registrierte SPRT-Grenzen je Paper-Schlüssel und Symbol samt LLR, Status, Entscheidung und Begründung; eindeutig je Schlüssel und Symbol |
| `0018_schattenbuch.sql` | Schattenbuch: eingefrorene Kandidaten je Validierung mit Parameter, Strategieversion, Datenfingerabdruck, Regeln und Vorwärtskennzahlen sowie getrennte Schatten-Trades |
| `0019_schattenbuch_ohne_parameter.sql` | Schattenbuch: Status `ohne_parameter` für Urteile ohne gewählten Parameter; die Kandidatentabelle wird dafür neu aufgebaut, IDs und Trades bleiben erhalten |
| `0020_schattenbuch_bericht.sql` | Schattenbuch: Kandidaten des Strategie-Berichts ohne Validierung (`validierung_id = NULL`, `herkunft = 'bericht'`), Identität je Datenbasis, Parameter und Strategieversion |
| `0021_paper_nachweis_min_monate.sql` | Paper-Nachweis: eingefrorene Mindestdauer von sechs Monaten ab dem ersten Paper-Trade; ein `stop` ist erst nach `min_trades` und Frist zulässig |
| `0022_datenakten.sql` | Datenakte je Symbol und Zeitrahmen: Status, Kerzen-Hash, Regeln und Qualitätsblock für das Daten-Gate; eindeutig je Paar |
| `0023_experimentregister.sql` | Experiment- und Evidenzregister: vorab eingefrorene Validierungs-Gates, Gates-Hash und Holdout-Budget je Kandidat; unveränderlich durch Trigger gegen UPDATE und DELETE |
| `NNNN_name.down.sql` | Rückweg einer Migration (Pflicht für jeden Downgrade) |

Eine Migration läuft genau einmal. Die Nummer muss vierstellig und eindeutig
sein; `migrationen.dateien()` bricht bei doppelten Nummern ab. Jede Datei wird
in einer eigenen Transaktion ausgeführt: Schlägt eine Anweisung fehl, wird die
komplette Datei zurückgerollt, und die Datenbank bleibt auf dem Stand davor.
`PRAGMA`-Zeilen in einer Datei werden übersprungen; WAL und `foreign_keys`
setzt der Aufrufer vor der Transaktion.

## Ablauf beim Start

`orakel/kern/db.initialisiere()` ruft einmal pro Prozess und Datenbankpfad
`migrationen.anwenden()` auf. Der Ablauf:

1. `schema_migrationen` anlegen (falls nötig) und den Stand lesen.
2. Eine Datenbank aus der Zeit vor dieser Tabelle wird normal durchmigriert:
   `0001` und `0002` legen nur an, was fehlt, und `0003` ergänzt fehlende
   Spalten. Bestehende Zeilen bleiben dabei erhalten.
3. Vor jedem Lauf, der auf einer bestehenden Datenbank tatsächlich etwas
   ändert, entsteht per SQLite-Online-Backup eine Sicherung
   `<db>.vor-migration-JJJJMMTT-HHMMSS.bak` neben der Datenbank. Die neueste
   Sicherung bleibt immer erhalten. Weitere Sicherungen entfernt Orakel erst,
   wenn ihr Zeitstempel älter als die Gnadenfrist von sieben Tagen ist
   (`BACKUPS_BEHALTEN = 1`, `BACKUPS_ALTER_TAGE = 7` in
   `orakel/kern/migrationen.py`). Vor einer neuen Sicherung werden nur solche
   Altbestände reduziert; ein Löschfehler bricht den Lauf nicht ab und wird als
   Warnung protokolliert. Die tägliche SQLite-Sicherung räumt dieselben alten
   Migrations-Backups vor ihrer Reserveprüfung auf und weist die freigegebenen
   Bytes je Regel in ihrem Ergebnis aus. `.gitignore` schliesst
   `*.vor-migration-*.bak*` samt `-shm`/`-wal`-Begleitdateien aus.
4. Jede offene Migration wird ausgeführt und mit Nummer, Name und Zeitpunkt in
   `schema_migrationen` eingetragen. `PRAGMA user_version` spiegelt danach die
   höchste angewendete Nummer.

## Abweichende Nummern im Bestand

`schema_migrationen` hält nur Nummern fest, und `migrationen.anwenden()`
vergleicht ausschliesslich Nummern. Eine Datei, deren Nummer im Bestand schon
verbucht ist, läuft nicht erneut — auch wenn dort früher eine andere Migration
unter dieser Nummer stand. Für den Zielhost betrifft das Nummer 6: Sie ist
dort seit dem 22.11.2026 als `position_margin` verbucht, sodass
`0006_datenimporte.sql` nie lief und die Tabelle `datenimporte` fehlte. Jeder
CSV- und jeder Transport-Import scheiterte dort an
`no such table: datenimporte`.

`0008_datenimporte_nachziehen.sql` legt Tabelle und Indizes deshalb idempotent
(`CREATE TABLE IF NOT EXISTS`) erneut an. Vorhandene Zeilen und Indizes bleiben
unberührt; auf Beständen, in denen 0006 normal lief, ist der Lauf ein
Nachtrag ohne Wirkung. Der Rückfall entfernt nur das Prüfsummen-Register,
nicht die Kerzen.

`ADD COLUMN` auf einer Spalte, die es schon gibt, wird bewusst übersprungen:
SQLite kennt kein `ADD COLUMN IF NOT EXISTS`, und auf einer frischen Datenbank
sind die Spalten aus `0003` bereits in `0001`/`0002` enthalten. Alle anderen
Fehler brechen ab und rollen zurück.

## Sehr alte Bestände

Reicht das Nachziehen nicht, weil eine Tabelle schon existiert, aber anders
aufgebaut ist, hilft kein weiteres `ALTER TABLE`: `CREATE TABLE IF NOT EXISTS`
lässt die vorhandene Tabelle unverändert, und ein `CREATE INDEX` auf eine
fehlende Spalte scheitert. `anwenden()` bricht dann mit `AltesSchemaFehler`
(einer Unterklasse von `MigrationsFehler`) ab und nennt Datei, Index, Tabelle
und Spalte — statt eines nackten `no such column`. Die Transaktion ist
zurückgerollt, die Datenbank bleibt unverändert, die Sicherung von Schritt 3
liegt daneben.

Beim Start prüft jeder Befehl, der die Datenbank anfasst (`serve`, `pruefen`,
`konferenz`, `unternehmen`, `daten`), das Schema vorab. Ein solcher Bestand
beendet den Prozess deshalb mit einer eigenen Meldung statt mit einem
Traceback aus dem Lifespan von uvicorn: je Punkt eine Zeile mit dem Präfix
`orakel:` — Fehler, zurückgerollter Stand, die vorhandene Sicherungsdatei und
der Verweis auf diesen Abschnitt. Der Prozess endet mit Exit-Code 2. Im
Container gilt das ohne Zusatz, weil `docker-entrypoint.sh` `python -m orakel …
serve` startet; der Seed-Schritt davor rührt ein vorhandenes Schema nicht an.
Eine eigene App-Instanz (`create_app(...)` direkt) prüft erst im Lifespan — also
beim ersten Request — und meldet den Fehler dort als Serverfehler.

Der Weg führt über Export und Import in ein frisches Schema:

```bash
# 1. Datei sichern (die Migration legt zusätzlich eine .bak an)
cp orakel.db orakel.db.vor-umbau

# 2. Daten exportieren (vollständiger, lesbarer SQL-Export)
sqlite3 orakel.db '.dump' > orakel-export.sql

# 3. Alte Datei weglegen und die Anwendung einmal starten;
#    sie legt das neue Schema vollständig an
mv orakel.db orakel.db.alt

# 4. Daten der Tabellen übernehmen, deren Spalten beide Stände teilen
```

Für Schritt 4 zählt man die gemeinsamen Spalten beider Stände aus
(`PRAGMA table_info`) und kopiert sie mit `ATTACH` und
`INSERT INTO neu.tabelle (spalten) SELECT spalten FROM alt.tabelle`. Spalten,
die es nur im neuen Schema gibt, bleiben auf ihrem Default; Zeilen ohne
Pflichtspalte werden nicht erfunden, sondern bleiben weg. Fehlt eine Tabelle
im Bestand, entsteht sie beim Start leer.

## Stand und Rückweg

```bash
# Stand anzeigen — rein lesend, ändert nichts
.venv/bin/python -m orakel migration --status

# Auf Stand 0002 zurückrollen (führt 0003_*.down.sql aus)
.venv/bin/python -m orakel migration --zurueck 2 --bestaetigen
```

Der Datenbankpfad kommt aus `config.toml` (`[basis] db_pfad`); `ORAKEL_DB_PFAD`
sticht ihn. Für einen anderen Bestand davor `--config` setzen:
`python -m orakel --config pfad/zu/config.toml migration --status`. Beide
Schalter schliessen sich aus; ohne Angabe nennt der Befehl die Möglichkeiten.

`--status` öffnet die Datenbank nicht schreibend und legt sie nicht an: Fehlt
die Datei, endet der Befehl mit Hinweis und Exit-Code 1. `--zurueck N` zeigt
Stand und geplante Schritte, führt ohne `--bestaetigen` aber nichts aus (Exit
1). Fehlt für einen geplanten Schritt die `.down.sql`, bricht er vor jeder
Änderung ab und nennt die Nummern. Nach dem Lauf stehen die zurückgerollten
Migrationen, der Sicherungspfad und der neue Stand in der Ausgabe. Der Befehl
startet bewusst keine App: `Facts` würde beim Öffnen die Migrationen sofort
wieder anwenden.

Der Rückweg löscht Daten der betroffenen Migrationen. Fehlt eine
`.down.sql`-Datei, bricht `zurueckrollen()` ab, **bevor** etwas geändert wird,
und nennt die Nummern. Vor dem ersten Rückrollschritt entsteht eine Sicherung.

## Tests

`tests/test_migrationen.py` deckt die drei geforderten Fälle und die
Betriebswege ab:

- leere Datenbank: alle Migrationen laufen, Historie ist vollständig,
- Teilststand auf 0003: nur die danach hinzugekommene Migration läuft, die
  Stände 0001 bis 0003 bleiben unangetastet,
- fehlerhafte Migration: Rollback, Tabelle aus der kaputten Datei fehlt,
  vorherige Migration und ihre Historie bleiben,
- uralter Bestand, dessen `artikel`-Tabelle die Spalte `titel_hash` nicht hat:
  `AltesSchemaFehler` mit Datei, Index, Tabelle, Spalte und Export/Import-Weg,
  Datenbank unverändert, Sicherung vorhanden,
- Sicherung vor der Migration enthält die vorhandenen Zeilen,
- Downgrade entfernt Eintrag und Spalten, ohne die früheren Migrationen
  anzufassen,
- Bestandsdatenbank ohne Historie wird durchmigriert: Zeilen bleiben,
  fehlende Spalten kommen hinzu, und vorher entsteht eine Sicherung,
- ältere Migrations-Backups werden erst nach Ablauf der siebentägigen
  Gnadenfrist entfernt; das neueste bleibt erhalten, junge Stände bleiben
  liegen, fremde Dateien und die aktuelle Datenbank bleiben unberührt,
- `raeume_alte_backups` meldet entfernte Dateien und freigegebene Bytes für die
  tägliche Sicherung.
