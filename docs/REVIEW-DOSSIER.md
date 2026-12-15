# Review-Dossier Orakel

**Stand:** 15. Dezember 2026, Windows-Messstand auf dem zusammengeführten Stand
dieses Branches (lokaler Branch und `origin/codex/dashboard-ansichten-pruefung`)
mit den Sentry-Änderungen (`orakel/monitoring.py`, `tests/test_monitoring.py`,
`.github/workflows/sentry-release.yml`), der Datenakte (`orakel/datenakte.py`,
`orakel/migrations/0022_datenakten.sql`, `tests/test_datenakte.py`), dem
Experimentregister (`orakel/experimente.py`,
`orakel/migrations/0023_experimentregister.sql`,
`tests/test_experimente.py`) sowie der Verdrahtung des Daten-Gates mit den
Datenverbrauchspfaden. Der Linux-Wert ist aus dem Windows-Lauf um fünf
plattformbedingte fehlende Statements fortgeschrieben.
**Zweck:** Eine externe KI soll das Repository realistisch einschätzen und die
schwächsten Bereiche identifizieren. Dieses Dossier liefert dafür Architektur,
Randbedingungen, gemessene Zahlen, Dateipfade und konkrete Prüfaufträge.
**Keine Note, keine Selbstbewertung:** Die Rangfolge in Abschnitt 6 ist eine
belegte Kandidatenliste, keine feststehende Wahrheit. Prüfe sie gegen den Code.

> **Aktualisierung 27.11.2026:** Dieses Dossier beschreibt den Messstand
> `0624727` (Branch `ci/coverage-artefakt`, PR #315). Gegenüber `af08c7f`
> liefert der Coverage-Job seinen JSON-Bericht als Artefakt an das
> Review-Paket; dadurch greifen Statements- und Coverage-Prüfung auch im CI
> bei übernommenem pytest-Protokoll. Deutsche Testzahlen werden weiterhin nur
> in Testzeilen geprüft. Die Begleitdokumente entstehen weiterhin vor Manifest
> und ZIP; die fachlichen Änderungen aus `b1857c6` (atomare Paper-Buchungen,
> Stop-Pflicht im Risiko, gesperrter MT5-Orderpfad, Symbolzuordnung,
> `trend_regime`) bleiben gültig. Der Strategie-Befund mit zehn Kandidaten und
> null Bestandenen steht in [STRATEGIE-BEFUND.md](STRATEGIE-BEFUND.md).

> **Nachmessung 04.12.2026:** 908 Tests, 15.888 Statements, 77,35 % Coverage
> unter Windows, 77,32 % im Linux-CI und 93,71 % in den vier Kernmodulen bei
> 48.866 Python-Zeilen. Der Stand ist `main` (`ca25740`) nach dem Merge von
> #345 bis #348: Migration 0008 und Import-Register für Altbestände (#345),
> Beleg für den Mischbetrieb von CLI-Import und Transport (#346), Vorwarnung
> der Betriebsseite vor der Frischegrenze (#347) und die Dossier-Prüfung gegen
> JUnit- und Coverage-Bericht (#348); #349 und #350 zogen Dossier-Zahlen und
> JavaScript-Zählung nach. Diese Änderung prüft zusätzlich die Strukturzahlen
> aus Abschnitt 4.3 und bringt eigene Tests mit, deshalb steigen Testzahl,
> Statements und Python-Zeilen. Der Branch steht auf dem Stand nach #351 und
> bringt zusätzlich die Spider-Spezifikation als drei Dokumente und den
> Netz-Snapshot aus den gespeicherten Artikeln in der Spider-Ansicht (#352);
> auch diese Tests und Module heben Testzahl, Statements und Zeilen. Der
> Windows-Wert stammt aus dem lokalen Lauf
> mit `--junitxml` und Coverage-JSON, der Linux-CI-Wert aus dem Coverage-Job
> zu diesem Branch; beide Berichte vergleicht die Dossier-Prüfung im CI.

> **Nachtrag 04.12.2026 (Weiterleitungen ohne Obergrenze):** Die Grenze von
> sechs Weiterleitungen je Spider-Lauf ist entfallen; ein neuer Test belegt,
> dass jede Gruppe ankommt. Lokal unter Windows gemessen: 900 Tests,
> 15.810 Statements, 77,33 % Coverage, 48.621 Python-Zeilen. Der Linux-Wert
> wird im Coverage-Job dieses Pull Requests geprüft.

> **Nachtrag 04.12.2026 (Spider-Crawler, Schritt 1):** Neues Paket
> `orakel/crawler/`, Migration 0009 und 41 Tests. Lokal unter Windows
> gemessen (nach Zusammenführung mit #351/#352): 949 Tests, 16.677
> Statements, 78,15 % Coverage, 50.478 Python-Zeilen, 342 versionierte Dateien.
> Im Linux-CI dieses Pull Requests gemessen: 78,12 % Coverage.
>
> **Nachtrag 04.12.2026 (Spider-Crawler, Schritt 2):** Extraktion
> (`orakel/crawler/extraktion.py`: Haupttext, Zitate und Belege, Sprache,
> Inhalts-Duplikate), Migration 0010 und 15 weitere Tests. Lokal unter Windows
> gemessen: 964 Tests, 16.858 Statements, 78,38 % Coverage, 50.904
> Python-Zeilen, 345 versionierte Dateien. Im Linux-CI dieses Pull Requests
> gemessen: 78,35 % Coverage.
>
> **Nachtrag 04.12.2026 (Spider-Crawler, Schritt 3):** Confidence-Routing ohne
> Sprachmodell (`orakel/crawler/routing.py`), offene Freigaben für Menschen,
> Priorität der Warteschlange, Migration 0011 und 27 weitere Tests. Lokal unter
> Windows gemessen: 991 Tests, 17.156 Statements, 78,75 % Coverage, 51.791
> Python-Zeilen, 349 versionierte Dateien. Im Linux-CI dieses Pull Requests
> gemessen: 78,72 % Coverage.
>
> **Nachtrag 04.12.2026 (Spider-Crawler, Schritt 4):** Netzansicht des
> Crawlers in `#/spider` (`orakel/crawler/netz.py`, `GET /api/spider/crawler`,
> `orakel/web/static/js/ansichten/crawler-netz.js`) mit Live-Nachladen,
> Abspielen und 5 weiteren Tests. Lokal unter Windows gemessen: 996 Tests,
> 17.210 Statements, 78,82 % Coverage, 51.999 Python-Zeilen, 352 versionierte
> Dateien. Im Linux-CI dieses Pull Requests gemessen: 78,79 % Coverage.
>
> **Nachtrag 05.12.2026 (Spider-Crawler, Schritt 5):** Weiterleitung
> übernommener und freigegebener Crawler-Seiten an die Abteilungen über
> `intel_weiterleitungen` (`orakel/crawler/weiterleitung.py`, Migration 0012)
> und 7 weitere Tests. Lokal unter Windows gemessen: 1.003 Tests, 17.274
> Statements, 78,90 % Coverage, 52.294 Python-Zeilen, 356 versionierte Dateien.
> Im Linux-CI dieses Pull Requests gemessen: 78,87 % Coverage.
>
> **Nachtrag 05.12.2026 (Spider-Crawler, Schritt 6):** Echte Quellen und
> Dauerbetrieb: RSS-Spider alle 15 Minuten mit acht neuen offiziellen Feeds,
> Dubletten vor der Auswahl aussortiert, stündlicher Crawler-Lauf
> (`orakel/crawler/stuendlich.py`), Rückfragen und Weiterleitungen über Läufe
> hinweg nur einmal, 8 weitere Tests. Lokal unter Windows gemessen: 1.011 Tests,
> 17.323 Statements, 78,94 % Coverage, 52.562 Python-Zeilen, 358 versionierte
> Dateien. Im Linux-CI dieses Pull Requests gemessen: 78,91 % Coverage.
>
> **Nachtrag 05.12.2026 (Spider-Crawler, Schritt 7):** Veröffentlichungstermine:
> offizielle iCal-Kalender (SNB, BLS, BEA) täglich laden, Feeds genau zum Termin
> gezielt abfragen (`orakel/termine.py`, Migration 0013), Spider-Teillauf ohne
> Überschreiben der Quellenübersicht, 8 weitere Tests. Lokal unter Windows
> gemessen: 1.019 Tests, 17.504 Statements, 79,04 % Coverage, 53.056
> Python-Zeilen, 362 versionierte Dateien. Im Linux-CI dieses Pull Requests
> gemessen: 79,01 % Coverage.
>
> **Nachtrag 05.12.2026 (Crawler-Netz, Beschriftungen):** Beschriftungen im
> Netz überlappen sich nicht mehr (`crawler-beschriftung.js`, Führungslinien,
> Node-Prüfung `scripts/pruefe-crawler-beschriftung.mjs` im CI). Python-Zahlen
> unverändert; 364 versionierte Dateien, 25 JavaScript-Dateien, 15 ES-Module.
>
> **Nachtrag 05.12.2026 (Textlauf):** Das Panel «Textlauf» in `#/spider` zeigt
> den gespeicherten Haupttext einer gecrawlten Seite und markiert
> ausschliesslich echte wörtliche Zitate (`GET /api/spider/crawler/text`,
> `textlauf` in `orakel/crawler/netz.py`, Chips nur bei Zeichenstelle aus
> `crawler_zitate`). 4 neue Tests. Lokal unter Windows gemessen: 1.023 Tests,
> 17.551 Statements, 79,08 % Coverage, 53.193 Python-Zeilen, 365 versionierte
> Dateien, 26 JavaScript-Dateien, 15 ES-Module. Im Linux-CI dieses Pull
> Requests gemessen: 79,05 % Coverage.
>
> **Nachtrag 05.12.2026 (Auswertung eines Crawler-Laufs):**
> `scripts/crawler_auswertung.py` wertet einen Lauf nur lesend aus (geholt,
> verworfen mit Gründen, Listen statt Artikel als benannte Näherung) und
> ändert Tiefe und Budget nicht; 6 neue Tests in
> `tests/test_crawler_auswertung.py` gegen einen echten Fixture-Lauf. Lokal
> unter Windows gemessen: 1.029 Tests, 17.660 Statements, 79,20 % Coverage,
> 53.532 Python-Zeilen, 367 versionierte Dateien, 184 Python-Dateien,
> 89 Testdateien, 26 JavaScript-Dateien, 15 ES-Module. Im Linux-CI dieses
> Pull Requests gemessen: 79,17 % Coverage.
>
> **Nachtrag 06.12.2026 (Doku-Gate für Backtick-Pfade):**
> `scripts/pruefe_doku.py` prüft jetzt Pfade in Inline-Code gegen das
> Repository. Ausgenommen sind die datierten Phasen- und Plandokumente
> (Liste im Skript) und Pfade, die ein Dokument ausdrücklich als fehlend
> nennt; ein veralteter
> Verweis in `docs/raumschiff/README.md` (`001_company.sql` →
> `0002_company.sql`) ist korrigiert, `--negativtest` deckt zwei fehlende
> Backtick-Pfade ab, Abfrage-Anhänge wie `?raw=1` trennt er vorher ab. Lokal
> unter Windows gemessen: 1.029 Tests, 17.707 Statements, 79,06 % Coverage,
> 53.659 Python-Zeilen, 367 versionierte Dateien, 184 Python-Dateien,
> 89 Testdateien. Im Linux-CI dieses Pull Requests gemessen: 79,04 %
> Coverage.
>
> **Nachtrag 06.12.2026 (Kanten im Doku-Gate):** Drei Randfälle sind
> geschlossen: Satzzeichen am Ende eines Code-Spans, doppelte
> Schrägstriche und doppelte Meldungen für denselben Pfad je Dokument.
> `--negativtest` zählt dafür 11 Backtick-Pfade und erwartet drei
> Meldungen. Lokal unter Windows gemessen: 1.029 Tests, 17.713 Statements,
> 79,04 % Coverage, 53.680 Python-Zeilen, 367 versionierte Dateien,
> 184 Python-Dateien, 89 Testdateien. Zuletzt im Linux-CI gemessen: 79,02 %
> Coverage.

> **Nachtrag 06.12.2026 (Abteilungszahlen der Weltkugel):** Die rechte
> Abteilungsliste zählt jetzt die im gewählten Zeitraum tatsächlich
> zugeordneten Einträge (Informationen, Aufträge, Weiterleitungen,
> dargestellte Marktknoten und Vault-Notizen) statt nur Agentenläufe; aktive Agenten und
> Läufe stehen im Tooltip und Detail. Zwei neue Tests decken die Trennung von
> Einträgen und Läufen sowie das 24-Stunden-Fenster für Marktnoten ab. Lokal
> unter Windows gemessen: 1.031 Tests, 17.739 Statements, 79,07 % Coverage,
> 53.785 Python-Zeilen, 368 versionierte Dateien, 184 Python-Dateien,
> 89 Testdateien. Der Linux-CI-Wert wurde für diesen Arbeitsstand nicht neu
> gemessen; der letzte CI-Stand lag bei 79,02 %.

> **Nachtrag 06.12.2026 (Crawler-Leerzustand):** Crawler-Netz und Textlauf
> starten keinen Crawl, sondern zeigen ausschliesslich gespeicherte Daten.
> Ohne Lauf zeigen beide Canvas-Flächen einen ruhigen Leerzustand, die Steuerung ist deaktiviert
> und der Textlauf zeigt keine laufende Spinne; die Hinweise nennen den
> Startbefehl. Mit gespeichertem Seitentext läuft die Spinne wie bisher, Pause
> stoppt die Animation. Das Canvas-Label beschreibt in beiden Zuständen den
> aktuellen Inhalt; ein Lauf ohne Seiten wird von «kein Lauf» unterschieden.
> Die Steuerung ist bereits im HTML deaktiviert und wird erst mit Daten
> freigegeben. Geprüft mit `tests/test_crawler_netz.py` (9 Tests),
> `scripts/pruefe-text250.mjs` (Spider bei 240 px, inklusive Leerzustand und
> Stillstand) und `scripts/pruefe-crawler-beschriftung.mjs`; ein separater
> Browserlauf mit einem Fixture-Crawl prüfte aktive Animation und Pause.

> **Nachtrag 06.12.2026 (Stufen-Latenz):** Migration 0014 speichert je Stufe
> (Artikel-Abruf je RSS-Quelle, Intel-Weiterleitung, Paper-Entscheidung,
> Paper-Order) beginn, ende, dauer_ms und eine gemeinsame Spur; der
> Endzeitpunkt entsteht direkt am Stufenende, p50/p95 aus den echten Messungen
> im 24-Stunden-Fenster. `GET /api/betrieb` und `python -m orakel betrieb`
> zeigen die Stufen und die belegten Ketten; die Paper-Kette rechnet
> Order-Ende minus Entscheidungsbeginn. Die Crawler-Weiterleitung misst jede
> Gruppe ab ihrem eigenen Start; RSS-Abrufzeiten werden blockweise gelesen,
> damit auch große Ketten die Übersicht nicht verlieren. `/api/health` liest
> nur die neuesten 2.000 Stufenmessungen ohne Ketten. Die Kette Artikel bis
> Paper-Order bleibt
> ausdrücklich «nicht messbar», weil zwischen Weiterleitung und Paper-Takt
> kein kausaler Pfad besteht. Paper-Grenzen, Mengen und `order_freigabe` sind
> unverändert. Neue Tests in `tests/test_latenz.py`; die Rückrolltests der
> Migrationen leiten ihre Erwartung jetzt aus den vorhandenen Nummern ab.

> **Nachtrag 06.12.2026 (Gesamtstand der offenen Arbeitsstände):** Latenz,
> Paper-Diagnose, Weltkugel-Abteilungszahlen und Crawler-Leerzustand liegen
> gemeinsam auf einem Branch. Der lokale Lauf mit JUnit- und Coverage-Bericht
> ergibt 1.074 bestandene Tests, 18.421 Statements, 79,13 % Coverage unter
> Windows, 93,45 % in den vier Kernmodulen, 56.019 Python-Zeilen und 374
> versionierte Dateien (188 Python-, 91 Testdateien, 26 JavaScript-Dateien,
> 16 ES-Module). Der Linux-CI-Wert wurde im Coverage-Job dieses Branches
> gemessen. Die sechs neuen Pfade stehen in `scripts/review-paket-freigabe.json`,
> damit das Review-Paket sie nicht still verliert.

> **Nachtrag 07.12.2026 (Prüfpass):** Migration 0015 bindet jede neue
> Validierung an Datenfingerabdruck, Zeitraum, Kerzenzahl, Config-Hash, Commit
> und Strategieversion; `python -m orakel validierung --pruefen <id>` rechnet
> den Prüfpass mit `mode=ro` und ohne Migration nach. Unvollständige
> Prüfpässe werden abgelehnt; die Deduplizierung trennt Fingerabdruck,
> Config-Hash, Strategieversion und Zeitrahmen, auch im Seed-Aufräumer. Das
> Evidenz-Schema mit den Abnahmekriterien
> für Holdout-Protokoll, Schattenbuch und Paper-Nachweis steht in
> [EVIDENZ-SCHEMA.md](EVIDENZ-SCHEMA.md). Lokal unter Windows gemessen:
> 1.109 bestandene Tests, 18.696 Statements, 79,42 % Coverage, 93,45 % in den
> vier Kernmodulen, 57.233 Python-Zeilen und 380 versionierte Dateien
> (191 Python-, 93 Testdateien, 26 JavaScript-Dateien, 16 ES-Module,
> 45 Markdown-Dateien). Im Linux-CI dieses Pull Requests gemessen:
> 79,39 % Coverage.

> **Nachtrag 07.12.2026 (Holdout-Protokoll):** Migration 0016 hält jede
> Öffnung des versiegelten Holdouts in `holdout_zugriffe` fest: Lauf, Symbol,
> Strategie, Parameter-Hash, Datenfingerabdruck, Zweck, Zeitpunkt, Ergebnis
> und Grund, auch bei einem Fehler. Die Zeile entsteht mit
> `validierung_id = NULL` und wird nach dem Speichern gebunden; ist sie nicht
> schreibbar, gilt der Holdout als nicht belegt. Der Strategie-Bericht nennt
> die Zahl der Öffnungen getrennt nach Pipeline und Bericht. Lokal unter
> Windows gemessen: 1.125 bestandene Tests, 18.815 Statements, 79,72 %
> Coverage, 93,74 % in den vier Kernmodulen, 57.949 Python-Zeilen und 384
> versionierte Dateien (193 Python-, 94 Testdateien, 26 JavaScript-Dateien,
> 16 ES-Module, 45 Markdown-Dateien).

> **Nachtrag 08.12.2026 (Backup-Test am festen Anker):** Der Test
> `test_backup_entfernt_alte_dateien` setzt die mtime des Alt-Backups jetzt
> relativ zu `JETZT` statt zur Wanduhr. Zuvor kippte er am 08.12.2026 um
> 02:30 UTC, als die reale Zeit den festen Anker überholte und die Datei
> dadurch jünger als die Behaltefrist wirkte; `main` war seither rot. Der
> Produktivcode in `orakel/nexus/nacht.py` war korrekt und bleibt unverändert,
> die Testzahl bleibt 1.125. Lokal unter Windows gemessen: 18.815 Statements,
> 79,72 % Coverage, 93,74 % in den vier Kernmodulen, 57.951 Python-Zeilen und
> 384 versionierte Dateien.

> **Nachtrag 08.12.2026 (Dossier-Abgleich und Gegenprobe):** Die Abschnitte 3
> und 4.2 nennen wieder den Stand dieses Branches: sechs mypy-Module,
> 304 Backtick-Pfade, 1.125 Tests und ein einheitliches Messdatum; auch §6.5
> (`orakel/kern/db.py`, 1.831 Zeilen) und der Merge-Stand in §4.4 (#376 bis
> #378) folgen der Messung. Der Backup-Test prüft jetzt beide Seiten der
> Behaltefrist: 30 Tage alter und 25 Stunden alter Bestand verschwindet,
> 24 Stunden alter und 23 Stunden alter bleibt stehen; alle Zeitstempel
> hängen an `JETZT`, nicht an der Wanduhr. Lokal unter Windows gemessen:
> 1.125 bestandene Tests, 18.815 Statements, 79,72 % Coverage, 93,74 % in
> den vier Kernmodulen, 57.957 Python-Zeilen und 384 versionierte Dateien.

> **Nachtrag 09.12.2026 (Web-/API-Härtung):** JSON-Bodies sind auf 64 KiB
> begrenzt; größere Anfragen enden mit **413** `koerper_zu_gross`, bevor ein
> Handler sie liest. Jede API-Antwort trägt `Cache-Control: no-store`, jede
> Antwort `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` und
> `Referrer-Policy: no-referrer`. Die Listenlimits von `/api/vault/suche` und
> `/api/sitzung/protokolle` liegen zwischen 1 und 200, und jede
> Fehlerantwort trägt genau einen `code` (sechs doppelte `code`-Schlüssel in
> `orakel/web.py` sind entfernt). Unerwartete Fehler nennen nur noch die
> Fehler-ID, nicht den Klassennamen. Lokal unter Windows gemessen: 1.165
> bestandene Tests, 18.949 Statements, 80,66 % Coverage, 93,74 % in den vier
> Kernmodulen, 58.643 Python-Zeilen und 386 versionierte Dateien (195
> Python-, 95 Testdateien). Im Linux-CI dieses Pull Requests gemessen:
> 80,63 % Coverage.

> **Nachtrag 09.12.2026 (Paper-Nachweis):** Migration `0017_paper_nachweis.sql`
> und `orakel/paper_nachweis.py` setzen den in
> [EVIDENZ-SCHEMA.md](EVIDENZ-SCHEMA.md) §8 festgelegten, vorab registrierten
> SPRT-Nachweis um: Alpha 0,05, Beta 0,20, Mindeststichprobe 25, Grenzen A und
> B eingefroren vor dem ersten Paper-Trade. Die Auswertung
> (`python -m orakel paper-nachweis`) schreibt nur die Evidenztabelle, keine
> Order, keinen Stop, keine Menge und keine Risikogrenze. Eine Registrierung
> nach dem ersten Paper-Trade lehnt der Befehl ab (N1). Die
> Sechs-Monats-Untergrenze war damals bewusst nicht umgesetzt (überholt durch
> den Nachtrag 10.12.2026). Lokal unter Windows
> gemessen: 1.181 bestandene Tests, 19.173 Statements, 80,68 % Coverage,
> 93,74 % in den vier Kernmodulen, 59.400 Python-Zeilen und 390 versionierte
> Dateien (197 Python-, 96 Testdateien). Der Linux-CI-Wert wird im
> Coverage-Job dieses Pull Requests gemessen.

> **Nachtrag 09.12.2026 (Schattenbuch, teilweise umgesetzt; Stand korrigiert
> am 10.12.2026):** Migration
> `0018_schattenbuch.sql` und `orakel/schattenbuch.py` setzen §7 teilweise um:
> Jede im Richter-Lauf bewertete Strategie wird im Urteilszeitpunkt mit
> Parameter, Strategieversion und Datenfingerabdruck eingefroren. Die
> Vorwärtsauswertung nutzt nur Kerzen nach dem Urteil, schreibt nur die
> Schattentabellen und bucht keine Order. Das Fenster endet nach 25
> Schatten-Trades oder sechs Monaten; dann steht die Falschnegativrate fest.
> **S1 gilt nur für gespeicherte Pipeline-Urteile mit gewähltem Parameter:**
> Der Strategie-Bericht legt keine Kandidaten an, und ein Urteil vor der
> Parameterwahl erhält keinen Eintrag. Die Simulation nutzt die aktuellen
> Kosten- und Risikowerte (als Grenze dokumentiert). §7 ist damit nicht
> vollständig umgesetzt. Lokal unter
> Windows gemessen: 1.198 bestandene Tests, 19.454 Statements, 80,75 % Coverage,
> 93,74 % in den vier Kernmodulen, 60.421 Python-Zeilen und 394 versionierte
> Dateien (199 Python-, 97 Testdateien). Der Linux-CI-Wert wird im Coverage-Job
> dieses Pull Requests gemessen.

> **Nachtrag 10.12.2026 (Familienregister):** `orakel/familie.py` wertet
> `validierungen` familienweise aus: Symbol × Zeitrahmen × Datenzeitraum. Es
> zählt belegte Zeilen mit vollständigem Prüfpass, Kandidaten, Strategien,
> Urteile sowie die Vielfalt von Datenfingerabdrücken, Config-Hashes und
> Strategieversionen; dazu nennt es den höchsten Profit Factor des
> Walk-Forward-Teils mit seinem Kandidaten. `python -m orakel familie` liest
> nur und schreibt keine Zeile in `validierungen`, `trades`, `entscheide` oder
> `auswahl`. Zeilen ohne Prüfpass oder Zeitrahmen werden übersprungen und
> separat gezählt; das Register ersetzt keine Mehrfachtest-Korrektur. Lokal
> unter Windows gemessen: 1.213 bestandene Tests, 19.579 Statements, 80,84 %
> Coverage, 93,74 % in den vier Kernmodulen, 60.994 Python-Zeilen und 396
> versionierte Dateien (201 Python-, 98 Testdateien). Familien mit mehreren
> Datenfingerabdrücken werden gezählt, aber nicht gerankt; Zeilen ohne
> gewählten Parameter zählen nicht als Kandidat. Im Linux-CI gemessen:
> 80,81 % Coverage.

> **Nachtrag 10.12.2026 (Schattenbuch S1 ohne Parameter):** Migration
> `0019_schattenbuch_ohne_parameter.sql` und `orakel/schattenbuch.py` frieren
> auch ein Urteil ohne gewählten Parameter ein. Der Eintrag steht auf
> `ohne_parameter`, wird nie vorwärts ausgewertet und zählt nicht in die
> Falschnegativrate; `pipeline.lauf` ruft `friere_ein` deshalb für jede
> gespeicherte Validierung auf. Die Migration baut die Kandidatentabelle neu
> auf, weil SQLite den CHECK nicht ändern kann; IDs und Schatten-Trades bleiben
> erhalten, der Rückweg setzt `ohne_parameter` auf `offen`. Keine Order, kein
> Stop, keine Menge und keine Risikogrenze ändert sich. Lokal unter Windows
> gemessen: 1.219 bestandene Tests, 19.585 Statements, 80,88 % Coverage,
> 93,74 % in den vier Kernmodulen, 61.237 Python-Zeilen und 398 versionierte
> Dateien (201 Python-, 98 Testdateien). Im Linux-CI gemessen: 80,85 %
> Coverage.

> **Nachtrag 10.12.2026 (Schattenbuch: Berichtskandidaten):** Migration
> `0020_schattenbuch_bericht.sql` friert auch die Kandidaten des
> Strategie-Berichts ein. Sie haben `validierung_id = NULL` und
> `herkunft = 'bericht'`; es wird keine Validierung gespeichert. Ein Kandidat
> wird über Symbol, Strategie, Datenfingerabdruck, Parameter-Hash und
> Strategieversion einmal geführt. Ein zweiter Berichtslauf erzeugt keinen
> neuen Eintrag; der erste Einfrierzeitpunkt und das erste Urteil bleiben
> stehen. Eine spätere Pipeline-Validierung verknüpft nur die Validierung,
> nicht Urteil oder Zeitpunkt. Keine Order, kein Stop, keine Menge und keine
> Risikogrenze ändert sich. Lokal unter Windows gemessen: 1.225 bestandene
> Tests, 19.627 Statements, 80,89 % Coverage, 93,74 % in den vier
> Kernmodulen, 61.592 Python-Zeilen und 400 versionierte Dateien (201
> Python-, 98 Testdateien). Im Linux-CI gemessen: 80,87 % Coverage.

> **Nachtrag 10.12.2026 (Paper-Nachweis: Mindestdauer):** Migration
> `0021_paper_nachweis_min_monate.sql` friert die Sechs-Monats-Untergrenze je
> Registrierung ein. Ein `stop` ist erst zulässig, wenn `min_trades`
> Paper-Trades vorliegen und sechs Monate seit dem ersten Paper-Trade
> vergangen sind; vorher bleibt der Nachweis `weiter` oder `unklar`, auch wenn
> der LLR eine Grenze überschreitet. Ist der Registrierungs- oder
> Einstiegszeitpunkt nicht lesbar, bleibt der Nachweis `unklar` und es gibt
> keinen Stop. Der Bericht nennt `frist_ende` und
> `mindestdauer_erreicht`; die Auswertung schreibt weiterhin nur
> `paper_nachweis`. Keine Order, kein Stop, keine Menge und keine Risikogrenze
> ändert sich. Lokal unter Windows gemessen: 1.233 bestandene Tests, 19.706
> Statements, 80,90 % Coverage, 93,74 % in den vier Kernmodulen, 61.903
> Python-Zeilen und 402 versionierte Dateien (201 Python-, 98 Testdateien).
> Im Linux-CI gemessen: 80,87 % Coverage.

> **Nachtrag 10.12.2026 (Automatischer Evidenzlauf):** Der Betriebsjob
> `evidenz` (`orakel/evidenz_takt.py`) hängt im bestehenden Takt und wertet
> höchstens einmal je Datenlauf das Schattenbuch vorwärts aus, prüft die
> Paper-Nachweise und liest das Familienregister. Maßgeblich ist
> `letzter_lauf_id`; `evidenz_letzte_lauf_id` verhindert die doppelte
> Auswertung. Geschrieben werden nur `schatten_kandidaten`,
> `schatten_trades` und `paper_nachweis` sowie zwei Zustandsschlüssel; das
> Familienregister liest nur. Fehler eines Auswertungsteils werden gesammelt,
> als Betriebsfehler protokolliert und mit Backoff wiederholt; der Marker
> bleibt dabei stehen. Fehler einzelner Schattenkandidaten protokolliert das
> Schattenbuch als Warnung; sie blockieren den Marker nicht. Der Takt wartet
> höchstens `evidenz_warte_sekunden`; danach läuft die Auswertung im
> Hintergrund weiter und das Ergebnis steht bei der nächsten Prüfung bereit.
> Zeit- und Mengenbudget (`evidenz_max_sekunden`, `evidenz_max_kandidaten`)
> begrenzen den Aufruf; erst ein vollständiger Durchgang setzt den Marker, den
> Rest holt die nächste Prüfung nach.
> Keine Order, kein Stop, keine Menge, keine Auswahl und keine Risikogrenze
> ändert sich. Lokal unter Windows gemessen: 1.248 bestandene Tests, 19.853
> Statements, 81,02 % Coverage, 93,74 % in den vier Kernmodulen, 62.750
> Python-Zeilen und 406 versionierte Dateien (203 Python-, 99 Testdateien).
> Im Linux-CI gemessen: 81,00 % Coverage.

> **Nachtrag 15.12.2026 (Datenakte und Daten-Gate):** Migration
> `0022_datenakten.sql` und `orakel/datenakte.py` führen je Symbol und
> Zeitrahmen eine Datenakte in `datenakten` und ein fail-closed Gate. Die Akte
> hält Kerzen-Hash, Kerzenzahl, Zeitraum, den Qualitätsblock aus `pruefe_daten`,
> die geltenden Regeln aus `[daten]` und die passenden Importbuchungen aus
> `datenimporte` fest. Das Gate gibt nur frei, wenn Akte, Kerzen-Hash und
> Regeln zur aktuellen Reihe passen und die Qualität bestanden ist; es prüft
> die Qualität bei jedem Lauf neu an der aktuellen Reihe und gleicht die
> SQL-Spalten gegen das JSON ab. Widersprüche und ungültige Fehlerlisten
> sperren. Warnungen sperren nicht, weil die bestehenden Datenregeln sie als
> Warnung führen.
> `orakel datenakte` baut und prüft die Akten, optional je Paar mit `--symbol`
> und `--zeitrahmen` oder nur prüfend mit `--nur-pruefen`. Keine Order-, Stop-,
> Mengen-, Risiko-, Paper- oder Freigaberegel ändert sich; die Akte enthält
> keine Zugangsdaten. Lokal unter Windows gemessen: 1.415 bestandene Tests,
> 22.460 Statements, 80,20 % Coverage, 93,88 % in den vier Kernmodulen, 72.175
> Python-Zeilen und 442 versionierte Dateien (227 Python-, 111 Testdateien). Im
> Linux-CI wird der Wert aus dem Windows-Lauf um fünf plattformbedingte
> fehlende Statements fortgeschrieben: 80,17 %.

> **Nachtrag 15.12.2026 (Daten-Gate verdrahtet):** Das Daten-Gate aus
> `orakel/datenakte.py` ist mit den bestehenden Datenverbrauchspfaden verbunden:
> Pipeline, Schattenbuch, Paper-Takt, Strategie-Bericht, Robustheit, Intel,
> Company-Marktzeilen und Nexus-Kalibrierung lesen nur noch freie Paare. Ist
> ein Paar gesperrt, entfällt es aus Richter, Holdout, Plan, Korrelation und
> neuen Einstiegen; offene Paper-Positionen behalten für Stop, Signal und
> Bewertung die unveränderten Paper-Regeln, sperren aber neue Einstiege
> global und fliessen nicht in die Korrelation ein. Das Schattenbuch bewahrt
> bestehende Trades, Kennzahlen und Auswertungszeitpunkt bei einer
> Gate-Sperre. Die Nexus-Kalibrierung verlangt eine Konfiguration und prüft
> ohne sie keine Marktprognosen (fail-closed). Richter-, Risiko-, Freigabe-,
> Policy-, Audit- und Paper-Regeln sind unverändert; `order_freigabe` bleibt
> `false`. Tests: 16 Datenakte- und Gate-Tests in `tests/test_datenakte.py` sowie 14
> weitere Gate- und Negativtests in `tests/test_pipeline.py`,
> `tests/test_paper_datenqualitaet.py`, `tests/test_schattenbuch.py`,
> `tests/test_robustheit_cli.py`, `tests/test_strategiebericht.py`,
> `tests/test_intel.py`, `tests/test_company.py` und
> `tests/test_nexus_kalibrierung.py`. Lokal unter Windows gemessen: 1.430
> bestandene Tests, 22.581 Statements, 80,31 % Coverage, 93,97 % in den vier
> Kernmodulen, 72.829 Python-Zeilen und 442 versionierte Dateien (227 Python-,
> 111 Testdateien). Die Datenakte umfasst 139 Statements bei 98 % (drei
> fehlende Zeilen). Im Linux-CI wird der Wert aus dem Windows-Lauf um fünf
> plattformbedingte fehlende Statements fortgeschrieben: 80,28 % (4.452
> fehlende von 22.581 ergeben 80,2843 %).

> **Nachtrag 15.12.2026 (Experiment- und Evidenzregister):** Migration
> `0023_experimentregister.sql` und `orakel/experimente.py` frieren je
> Kandidat (`Symbol`, `Strategie`, `Parameter-Hash`) die Gates aus
> `[validierung]` samt Hash und ein Holdout-Budget ein. Die Zeile in
> `experimente` ist eindeutig und durch SQLite-Trigger gegen UPDATE, DELETE und
> REPLACE geschützt; der ganze Abschnitt `[validierung]` wird samt unbekannter
> numerischer Schlüssel eingefroren. `python -m orakel experiment` verbindet je
> Kandidat die Holdout-Öffnungen, das Schattenbuch und den Paper-Nachweis,
> zeigt Restbudget, Status und Grundcodes und zählt Evidenz ohne registrierten
> Kandidaten unter `nicht_registriert`. Geänderte oder manipulierte Gates, ein
> überschrittenes Budget, Evidenz vor der Registrierung und nicht lesbare
> Evidenzzeitstempel sperren fail-closed. Der Zeitrahmen ist beschreibend und
> nicht Teil der Kandidatenidentität; das Budget ist eine Registergrenze und
> sperrt keine Holdout-Öffnung im Richter- oder Protokollpfad. Richter-Regeln,
> Paper-Sperre, Order-, Auswahl- und Risikopfade bleiben unverändert;
> `order_freigabe` bleibt `false`. Tests: `tests/test_experimente.py`.
> Lokal unter Windows gemessen: 1.453 bestandene Tests, 22.910 Statements,
> 80,53 % Coverage, 93,97 % in den vier Kernmodulen, 74.383 Python-Zeilen und
> 446 versionierte Dateien (229 Python-, 112 Testdateien). Die 219 Statements
> des Registers liegen bei 94,5 % (12 fehlende Zeilen). Im Linux-CI wird der Wert
> aus dem Windows-Lauf um fünf plattformbedingte fehlende Statements
> fortgeschrieben: 80,51 % (4.465 fehlende von 22.910 ergeben 80,5107 %).

## 0. Auftrag an die reviewende KI

Lies zuerst dieses Dossier, dann die in Abschnitt 7 genannten Dateien. Bewerte
**nicht** nach Eindruck, sondern nach:

1. **Korrektheit und Risiko:** Kann ein Fehler Geld, Daten oder Vertrauen
   beschädigen?
2. **Evidenz:** Ist der Bereich durch automatisierte Tests, echte Hardware
   oder nur durch Behauptungen abgesichert?
3. **Änderungsrisiko:** Wie groß ist die Fläche, die ein Eingriff berührt?
4. **Betriebsrisiko:** Was passiert bei Absturz, Neustart, Netzfehler,
   Gleichzeitigkeit und falscher Konfiguration?

Liefere pro Befund: Datei und Zeile, Beobachtung, Severity (`S1` kritisch bis
`S4` kosmetisch), Konfidenz, kleinste sinnvolle Korrektur, notwendigen Test und
verbleibendes Risiko. Trenne ausdrücklich zwischen **belegt**, **plausibel** und
**ungeprüft**. Übernimm keine Zahl aus diesem Dossier ungeprüft; die
Reproduktionsbefehle stehen in Abschnitt 8.

## 1. Harte Randbedingungen

Diese Grenzen sind Projektregeln und dürfen durch Verbesserungen nicht
abgeschwächt werden (vollständig in [AGENTS.md](../AGENTS.md)):

- **Paper-only.** Es gibt keinen Codepfad zu einer echten Broker-Order;
  `order_freigabe` bleibt `false`. Fehlende Broker-Orders sind kein Mangel.
- **SQLite ist die einzige Wahrheit** für Zahlen. Fehlende Daten bleiben leer
  und werden nicht geschätzt oder erfunden.
- Kein Look-Ahead, Kosten und Slippage in Backtests, fest verdrahteter Richter.
- Oberflächentexte und Dokumentation sind deutsch.
- Keine Secrets, Tokens oder Zugangsdaten in Code, Doku, Commits oder Logs.
- Bestehende Tests nicht abschwächen, nicht überspringen und nicht mit
  Unterdrückungen grün machen. Ursache beheben.
- Keine Commits, Pushes, Merges oder Deployments ohne ausdrückliche Anweisung.
- `main` ist geschützt; Änderungen laufen über Branch und Pull Request.

## 2. System in Kurzform

Orakel ist eine Paper-Trading-Engine mit SQLite-Faktenbasis, Handelskern,
Web-Dashboard und mehreren additiven Schichten:

| Schicht | Pfad | Aufgabe |
|---|---|---|
| Handelskern | `orakel/kern/` | Daten, Backtest, Richter, Risiko, Paper-Takt, Metriken |
| Datenakte | `orakel/datenakte.py` | Datenakte und Daten-Gate je Symbol und Zeitrahmen, additiv |
| Evidenzregister | `orakel/experimente.py` | Experiment- und Evidenzregister: vorab Gates und Holdout-Budget, Evidenz je Kandidat |
| Konfiguration | `orakel/config.py` | TOML, Grenzen, Laufzeitpfade |
| Oberfläche | `orakel/web.py`, `orakel/web/` | FastAPI-Endpunkte, Dashboard, Statik |
| Betrieb | `orakel/betrieb.py`, `orakel/scheduler.py`, `orakel/watchdog.py` | Takt, Wartung, Wächter |
| Company | `orakel/company/` | Agenten, Aufgaben, Nachrichten, Audit |
| Nexus/Spider | `orakel/nexus/`, `orakel/spider.py` | Research, Feeds, Claim-Bewertung |
| Zulieferung | `orakel/pipeline.py`, `orakel/intel.py`, `orakel/seed.py` | Daten und Research |
| Datentransport | `scripts/transport_client.py`, `orakel/transport.py` | CSV-Export aus MT5 und Server-Import |

Der Datenfluss ist im Kern:

```text
MT5/CSV -> datenimport -> SQLite (kerzen, datenimporte)
        -> Strategien -> Backtest -> Richter -> Risiko -> Paper-Takt
        -> Bericht/Dashboard
```

Die Architekturgrenze ist erzwungen: Der Kern darf nur `orakel.kern.*`, die
gemeinsame Basis `orakel.config` und für das Daten-Gate `orakel.datenakte`
importieren. Geprüft wird sie durch `.importlinter` im CI-Job **Architektur**
und zusätzlich durch `tests/test_architektur.py`.
Details: [ARCHITEKTUR-KERN.md](ARCHITEKTUR-KERN.md).

## 3. Messumgebung

| Feld | Wert |
|---|---|
| Betriebssystem | Windows 11 (Build 10.0.26300), AMD64 |
| Python | 3.12.10 im lokalen `.venv` |
| CPUs | 14 |
| Messzeitpunkt | 15.12.2026, Windows lokal; Linux aus dem Windows-Lauf fortgeschrieben |
| Suite | 1.453 Tests, 591,40 s Wanduhrzeit (Lauf mit Coverage) |
| Datenbank | SQLite, WAL, ein schreibender Prozess |

Die Laufzeit ist maschinen- und cacheabhängig. Sie ist keine Zusage für CI
oder Produktion.

## 4. Gemessene Fakten

Die Test- und Coverage-Werte wurden am 15.12.2026 mit den Befehlen aus
Abschnitt 8 auf dem zusammengeführten Stand dieses Branches mit den
Sentry-Änderungen, der Datenakte, dem Experimentregister und der Verdrahtung
des Daten-Gates erhoben; Sentry-Modul, Datenakte, Experimentregister,
Daten-Gate-Verdrahtung und ihre Tests sind enthalten. Die
Strukturzahlen in Abschnitt 4.3 beziehen sich auf den Stand nach Übernahme der
acht neuen Dateien aus Datenakte und Experimentregister in die Versionierung;
solange sie nur im Arbeitsbaum liegen, zählt `git ls-files` sie noch nicht.
Die Python-Zeilen messen deren Dateiinhalt. Der Windows-Wert stammt aus dem
lokalen Lauf mit JUnit- und Coverage-Bericht; der Linux-Wert ist nicht neu
gemessen, sondern aus dem Windows-Lauf um fünf plattformbedingte fehlende
Statements fortgeschrieben. Coverage zählt Statements, nicht Verhalten.

### 4.1 Tests und Coverage

| Kennzahl | Wert |
|---|---|
| Tests | **1.453 bestanden**, 0 fehlgeschlagen, 0 übersprungen |
| Testdateien | 112 |
| Statements gesamt (`orakel/` + `scripts/`) | 22.910 |
| Coverage gesamt (Linux/CI) | **80,51 %** |
| Coverage gesamt (Windows/lokal) | **80,53 %** |
| Coverage der vier Kernmodule zusammen | **93,97 %** |
| CI-Untergrenze Kern | 85 % |
| Skip-/Xfail-Marker in Tests | 0 |

Der Windows-Wert (80,53 %) stammt aus dem lokalen Lauf mit JUnit- und
Coverage-Bericht auf dem zusammengeführten Stand dieses Branches mit den
Sentry-Änderungen, der Datenakte, dem Experimentregister und der
Daten-Gate-Verdrahtung; gezählt werden nur versionierte Dateien und die acht
Projektdateien aus Datenakte und Experimentregister, das fremde unversionierte
lokale Skript `scripts/mt5_stufe1.py` bleibt aussen vor. 4.460 von 22.910
Statements fehlen (107 im Belastbarkeitsskript). Das Sentry-Modul umfasst 34
Statements bei 100 % Coverage, die Datenakte 139 Statements bei 98 % (drei
fehlende Zeilen), das Experimentregister 219 Statements bei 94,5 % (12 fehlende
Zeilen). Acht Sentry-Tests, sechzehn Datenakte-Tests und 23 Register-Tests
kommen hinzu; die Gate-Verdrahtung bringt 15 weitere neue Tests. Der
Linux-Wert (80,51 %) ist aus dem Windows-Lauf um die bekannten fünf
plattformbedingten fehlenden Statements fortgeschrieben: 4.465 fehlende von
22.910 ergeben 80,5107 %. Der nächste Coverage-Job bestätigt den Wert. Die
kleine Differenz ist plattformbedingt und selbst ein Prüfpunkt; geprüft wird
der zur Laufzeit passende Wert.

Kernmodule im Einzelnen:

| Modul | Coverage | Statements |
|---|---:|---:|
| `orakel/kern/paper.py` | 94,5 % | 327 |
| `orakel/kern/risk.py` | 87,9 % | 99 |
| `orakel/kern/backtest.py` | 96,9 % | 160 |
| `orakel/kern/judge.py` | 93,9 % | 343 |

Niedrige Coverage außerhalb des Kerns (nur Dateien ab 40 Statements):

| Datei | Coverage | Statements | fehlende Zeilen |
|---|---:|---:|---:|
| `scripts/backoff_fehlerfall.py` | 0,0 % | 86 | 86 |
| `scripts/seed_trade_panel.py` | 0,0 % | 85 | 85 |
| `scripts/seed_widerspruch.py` | 0,0 % | 53 | 53 |
| `scripts/strategiensatz_pruefung.py` | 26,7 % | 292 | 214 |
| `scripts/deckel_festparameter.py` | 30,9 % | 236 | 163 |
| `scripts/messe_synthetisch.py` | 50,0 % | 274 | 137 |
| `scripts/pruefe_doku.py` | 50,5 % | 390 | 193 |
| `scripts/soak_abnahme.py` | 50,6 % | 261 | 129 |
| `orakel/watchdog.py` | 54,8 % | 93 | 42 |
| `scripts/level_reentry_pruefung.py` | 55,1 % | 138 | 62 |
| `scripts/gewinner_belastbarkeit.py` | 59,8 % | 266 | 107 |
| `orakel/sekretariat.py` | 60,8 % | 457 | 179 |
| `scripts/soak_startklar.py` | 64,3 % | 115 | 41 |
| `orakel/company/handlers.py` | 74,6 % | 252 | 64 |
| `orakel/web.py` | 71,3 % | 777 | 223 |
| `orakel/agents.py` | 74,3 % | 268 | 69 |
| `scripts/soak_monitor.py` | 74,6 % | 276 | 70 |
| `scripts/transport_client.py` | 76,7 % | 970 | 226 |
| `orakel/scheduler.py` | 77,3 % | 88 | 20 |
| `orakel/pipeline.py` | 83,3 % | 330 | 55 |
| `orakel/transport.py` | 85,6 % | 277 | 40 |

Fünf Dateien mit mindestens 40 Statements liegen unter 50 % Coverage.

### 4.2 Statische Prüfungen

| Prüfung | Ergebnis |
|---|---|
| `ruff check .` | **All checks passed** (Exit 0) |
| `mypy` | **Success: no issues found in 8 source files** (Exit 0) |
| Doku-Prüfung | **OK**: 54 Dateien inkl. diesem Dossier, 153 relative Links, 10 Ankerlinks, 381 Backtick-Pfade, 12 datierte Dokumente ohne Pfadprüfung, 0 Befunde |
| `gitleaks detect --redact=100` | **No leaks found** (653 Commits, Ausgabe redigiert) |
| `pip-audit -r requirements-dev.txt` | **No known vulnerabilities found** |
| `npm audit` | **0 vulnerabilities** |
| `git diff --check` | Exit 0 |

Die grünen Prüfungen sind kein Beweis für Typ- oder Fehlerfreiheit:

- mypy prüft nur die vier entscheidenden Kernmodule (`paper.py`, `risk.py`,
  `backtest.py`, `judge.py`) und die vier Evidenzmodule (`evidenz.py`,
  `holdout.py`, `evidenz_takt.py`, `experimente.py`) samt deren Kernimporten.
  Web, Company, Nexus, Scheduler und Skripte bleiben außen vor.
- ruff nutzt eine **Schuldenliste**: 24 `per-file-ignores`-Einträge (19
  Module in `orakel/`, 4 Soak-Skripte, `tests/**`) sowie 134
  `noqa`-Kommentare. Neue blinde Fänge außerhalb der Liste lassen die CI
  scheitern; der Altbestand bleibt erlaubt.
- Die CI prüft die gesperrten Python-Abhängigkeiten mit `pip-audit==2.10.1`
  und die npm-Prüfwerkzeuge unter `scripts/` mit `npm audit`. Gitleaks scannt
  die vollständige Git-Historie und redigiert seine Ausgabe; die fünf
  historischen Test-/Doku-Platzhalter sind in `.gitleaksignore` dokumentiert.
  Siehe [QUALITAET.md](QUALITAET.md).

### 4.3 Struktur und Größe

| Kennzahl | Wert |
|---|---|
| Versionierte Dateien (Mess-Commit) | 446 |
| Python-Dateien | 229 |
| Python-Zeilen | 74.383 |
| Testdateien | 112 |
| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | 26 / 16 |
| CSS / HTML | 10 / 11 (von den 11 HTML-Dateien sind 10 Test-Fixtures unter `tests/fixtures/crawler_site/`; Anwendungscode ist nur `orakel/web/static/index.html`) |
| SQL-Migrationen | 46 (23 hoch, 23 zurück) |
| Markdown-Dateien (Mess-Commit) | 54 |

Der pytest-Job vergleicht die Zeilen zu Python-, Test- und
JavaScript-Dateien sowie Python-Zeilen und versionierten Dateien mit
`scripts/pruefe_dossier_zahlen.py` gegen `git ls-files`; eine Abweichung lässt
die CI scheitern.

Größte Python-Dateien:

| Datei | Zeilen |
|---|---:|
| `orakel/kern/db.py` | 2.204 |
| `orakel/__main__.py` | 1.884 |
| `orakel/web.py` | 1.370 |
| `scripts/transport_client.py` | 1.349 |
| `scripts/baue_review_paket.py` | 1.312 |
| `tests/test_data.py` | 1.218 |
| `scripts/strategiensatz_pruefung.py` | 968 |
| `tests/test_schattenbuch.py` | 959 |
| `orakel/company/learning.py` | 907 |
| `orakel/betrieb.py` | 878 |
| `tests/test_company.py` | 828 |

Die beiden Paketskripte haben 1.312 (`scripts/baue_review_paket.py`) und
281 (`scripts/erzeuge_review_dokumente.py`) Zeilen, zusammen 1.593.

Längste Funktionen (nur `orakel/`):

| Funktion | Zeilen | Ort |
|---|---:|---|
| `create_app()` | 996 | `orakel/web.py:375` |
| `baue_globe()` | 421 | `orakel/globe.py:266` |
| `tick()` | 373 | `orakel/kern/paper.py:276` |
| `lauf()` | 359 | `orakel/pipeline.py:244` |
| `baue_parser()` | 273 | `orakel/__main__.py:1600` |
| `rendere_markdown()` | 246 | `orakel/strategiebericht.py:535` |
| `berechne()` | 228 | `orakel/company/learning.py:586` |
| `backtest()` | 223 | `orakel/kern/backtest.py:28` |
| `diagnose()` | 199 | `orakel/paper_diagnose.py:466` |
| `validierungs_pnl()` | 197 | `orakel/company/learning.py:346` |

52 Funktionen in `orakel/` sind mindestens 80 Zeilen lang.

### 4.4 CI und Repository-Zustand

- CI-Jobs in `.github/workflows/tests.yml`: `pytest`, `architektur`, `doku`,
  `doku_drift`, `pip_audit`, `review_paket`, `docker`, `text250`,
  `widerspruch_e2e`, `touch`, `trade_panel`, `ruff`, `mypy`, `coverage`,
  `gitleaks`, `abhaengigkeiten` (plus `changes`).
- Der PR #310 hatte auf `4747a80` alle erforderlichen Check-Runs erfolgreich
  (25 Checks grün). Auf `main` @ `af08c7f` ist der Tests-Workflow erfolgreich
  (Lauf `46064791081`).
- PR #312 ergänzte die Prüfung deutscher Testzahlen, PR #314 die Messwerte im
  Dossier und PR #315 den Coverage-Bericht im CI; der letzte Check-Lauf steht
  im jeweiligen Pull Request.
- Offene GitHub-Issues: **eines** (#383, Stand 10.12.2026).
- Der aktuelle Messstand liegt auf `main`, dem Stand nach den Merges #379
  bis #388 (zuletzt `63dcacf`); dieser Arbeitsstand ist PR #389. Die
  Check-Runs dazu stehen in den Pull Requests. Der frühere Mess-Commit
  `67153fb` liegt auf `main`, `f3298d4` auf dem Branch
  `feature/trade-panel-verlauf`.

## 5. Was belastbar abgesichert ist

Diese Bereiche sind nicht perfekt, aber deutlich besser belegt als der Rest:

- **Handelskern:** 93,97 % Coverage, mypy, Architekturvertrag und gezielte
  Tests für Backtest, Richter, Risiko und Paper-Takt.
- **Datenbankmigrationen:** Anwenden, Teilstände, Rollback, Sicherung und
  Altbestände sind in [MIGRATIONEN.md](MIGRATIONEN.md) und
  `tests/test_migrationen.py` beschrieben.
- **Container und Login:** Der Docker-Job baut das Image, startet es, prüft
  `/api/health` und dass `/` ohne Zugangsdaten `401` und mit Zugangsdaten
  `200` liefert.
- **Oberfläche:** `text250` prüft 250-%-Schrift und lange Komposita,
  `widerspruch_e2e` prüft einen Drei-Fall-Negativtest, `touch` prüft
  Ein-Finger-Pan, Pinch und Tippen per CDP.
- **Doku und Review-Paket:** Relative Links, Anker und Begriffe werden
  geprüft; das Review-Paket wird byteweise gegen den Commit verifiziert.

Wichtig: Das sind automatisierte Nachweise. Sie ersetzen **keine** echte
Windows-/MT5-Hardware und keinen echten Broker-Export.

## 6. Kandidaten für die schwächsten Bereiche

Reihenfolge nach Schaden bei Fehlverhalten, Größe der unbelegten Fläche und
Änderungsrisiko. Die Einschätzung ist bewusst konservativ; prüfe jede Zeile.

### 6.1 Reale Datenstrecke Windows/MT5 — höchstes Risiko

**Befund:** Der Transportclient ist mit 1.349 Zeilen und 970 Statements der
zweitgrößte Python-Baustein, hat 76,7 % Coverage und ist nur mit Fake-MT5,
injiziertem HTTP und einem Loopback-Stub getestet. Die reale Abnahme auf
Windows mit MT5, Broker-Symbolen, Zeitzonen und Abnahme-Server ist **nicht
ausgeführt**. Das steht offen in [ABNAHME-PR-302.md](ABNAHME-PR-302.md).

**Warum kritisch:** Ohne verlässlichen Tagesimport hat der Rest des Systems
keine echten Daten. Fehler in Retry, Zustand, Quarantäne, Zeitzone oder
Scheduler führen nicht zu einem Absturz, sondern zu fehlenden oder falschen
Blöcken — und damit zu falschen Kennzahlen.

**Belege:** `scripts/transport_client.py`, `scripts/windows_transport_task.ps1`,
`tests/test_transport_client.py`, `tests/test_transport_client_state.py`,
`tests/test_windows_transport_task.py`, [TRANSPORT-WINDOWS.md](TRANSPORT-WINDOWS.md).

**Konkrete Prüffragen:**

- Sind alle Zustandsübergänge (`vorbereitet`, `wartend`, `erfolgreich`,
  `erfolgreich_degraded`, `blockiert`, `quarantaene`) idempotent und
  crash-sicher?
- Kann ein halber Tag, ein falscher Tag oder ein doppelter Block hochgeladen
  werden? Was verhindert das genau?
- Stimmen Zeitumrechnung, Sommerzeit und `server_versatz_stunden` in allen
  Pfaden überein?
- Ist das Retry-Budget (2 pro Lauf, 6 insgesamt) unterbrochen werden sicher?
- Was passiert bei `401`, `409`, `429`, `503`, `500` und Verbindungsabbruch —
  jeweils mit Zustand, Exit-Code und Datei?
- Ist der Scheduler-Trockenlauf (`-WhatIf`) wirklich frei von Nebenwirkungen?

### 6.2 Web-/UI-Schicht — große Fläche, wenig direkte Tests

**Befund:** `orakel/web.py` hat 1.370 Zeilen, 777 Statements und 71,3 %
Coverage. `create_app()` ist mit 996 Zeilen die längste Funktion im Projekt.
Die UI-Tests laufen mit Chromium/CDP; echte Safari-/iPad-Hardware ist laut
[IPHONE-SAFARI-CHECKLISTE.md](raumschiff/IPHONE-SAFARI-CHECKLISTE.md) weiterhin
manuell offen.

**Warum wichtig:** Die Web-Schicht enthält Authentifizierung, schreibende
API-Endpunkte, SSE und die Darstellung aller Kennzahlen. Ein Fehler hier kann
Daten offenlegen, Aktionen auslösen oder Zahlen falsch anzeigen.

**Belege:** `orakel/web.py`, `orakel/web/static/`, `tests/test_web.py`,
`tests/test_company_api.py`, `tests/test_api_vertrag_live.py`.

**Konkrete Prüffragen:**

- Welche Routen sind ohne Login erreichbar, welche nicht? Ist jeder
  schreibende Endpunkt serverseitig validiert und protokolliert?
- Gibt es CSRF-, XSS-, Session- oder Pfad-Traversal-Lücken?
- Werden Fehler intern vollständig, nach außen aber ohne Pfade/SQL/Secrets
  ausgegeben?
- Ist `create_app()` sinnvoll zerlegbar, ohne Verhalten zu ändern, und welche
  Tests sichern die Zerlegung?
- Sind die UI-Aussagen durch die Seed-Daten gedeckt, oder können leere Daten
  als echte Kennzahlen erscheinen?

### 6.3 Hintergrundbetrieb und Company-Lauf — schwache Coverage

**Befund:** `orakel/scheduler.py` hat 77,3 %, `orakel/sekretariat.py` 60,8 %,
`orakel/company/handlers.py` 74,6 % Coverage. Der Betrieb läuft im
Hintergrund, schreibt in SQLite und muss Absturz, Neustart, Doppelstart und
Backoff aushalten.

**Warum wichtig:** Fehler treten hier zeitversetzt und ohne Nutzerinteraktion
auf. Ein doppelter Lauf, ein verlorener Auftrag oder eine nicht atomare
Buchung ist schwer zu bemerken und schwer zu reparieren.

**Belege:** `orakel/scheduler.py`, `orakel/lauf_queue.py`,
`orakel/sekretariat.py`, `tests/test_lauf_queue.py`, `tests/test_betrieb.py`.

**Konkrete Prüffragen:**

- Wie wird verhindert, dass zwei Prozesse denselben Auftrag ausführen?
- Was passiert bei Absturz mitten in einer Buchung oder zwischen zwei
  Tabellenupdates? Wo liegt die Transaktionsgrenze?
- Sind Zeitpläne, Backoff und Aufbewahrung unter Sommerzeit und Neustart
  korrekt?
- Ist die Audit-Kette lückenlos, auch bei Fehlern?

### 6.4 Typ- und Lint-Schulden außerhalb des Kerns

**Befund:** mypy prüft acht Dateien: die vier Kernmodule und die vier
Evidenzmodule (`evidenz.py`, `holdout.py`, `evidenz_takt.py`, `experimente.py`).
24 `per-file-ignores`-Einträge und 134 `noqa`-Kommentare
erlauben breite Fänge und stilles Schlucken im Altbestand.
Das ist bewusst als Schuldenliste dokumentiert, aber es verdeckt Fehler.

**Warum wichtig:** Genau die Module mit schwacher Coverage (Web, Scheduler,
Sekretariat) sind auch typ- und lint-mäßig kaum abgesichert. Fehler werden
dort später und teurer gefunden.

**Belege:** `mypy.ini`, `ruff.toml`, [QUALITAET.md](QUALITAET.md).

**Konkrete Prüffragen:**

- Welche der 24 Ausnahmen verdecken echte Fehlerpfade, welche sind berechtigt?
- Welche Module würden von einer schrittweisen Typisierung am meisten
  profitieren?
- Gibt es `except Exception`-Pfade, die einen Fehler loggen, aber den Lauf
  fälschlich als Erfolg beenden?

### 6.5 Hotspots und Kopplung

**Befund:** `orakel/kern/db.py` hat 2.204 Zeilen, `transport_client.py` 1.349,
`web.py` 1.370. Die längsten Funktionen liegen bei 996, 421 und 373 Zeilen.
Große Dateien sind nicht automatisch schlecht, erschweren aber Review,
Testisolation und sichere Änderungen.

**Belege:** Tabelle in Abschnitt 4.3; `git log` ist squash-geprägt, daher sind
Hotspots nicht über Commit-Häufigkeit gemessen.

**Konkrete Prüffragen:**

- Welche Verantwortlichkeiten in `db.py` und `web.py` sind vermischt?
- Welche Zerlegung bringt Testbarkeit, ohne öffentliche APIs zu brechen?
- Wo sind Globals, Caches oder implizite Reihenfolgen die eigentliche Gefahr?

### 6.6 Skalierung und Performance — nur synthetisch belegt

**Befund:** [BENCHMARK.md](BENCHMARK.md) beschreibt reproduzierbare
Synthetik-Messungen, aber keine echte Marktlast. [ROBUSTHEIT.md](ROBUSTHEIT.md)
nennt 516 s für 500 Läufe mit 100.000 Kerzen (rund 8,6 min) und eine nahezu
lineare Skalierung. Der vollständige Lauf mit echten Daten, vielen Symbolen
und Richter-Kandidaten ist nicht gemessen.

**Warum wichtig:** Langsame oder speicherhungrige Pfade können den Tageslauf
in den nächsten Tag schieben; ein voller Takt mit echten Daten ist der
Realbetrieb.

**Belege:** `scripts/messe_synthetisch.py`, `docs/BENCHMARK.md`,
`docs/ROBUSTHEIT.md`, `orakel/kern/robustheit.py`.

**Konkrete Prüffragen:**

- Welche Abfragen scannen große Tabellen ohne Index?
- Wo wird die gesamte Kerzenreihe oder ein DataFrame unnötig kopiert?
- Ist der Speicherbedarf bei 2,1 Mio. Zeilen und mehreren Symbolen tragbar?
- Welche Messung fehlt, um die Behauptung „linear“ zu widerlegen?

### 6.7 Lieferkette und Abhängigkeiten

**Befund:** Die Abhängigkeiten sind exakt gepinnt; die CI prüft die Python-
und npm-Abhängigkeiten mit `pip-audit` und `npm audit`. Container-Images und
Betriebssystem-Pakete bleiben ungeprüft. Details stehen in
[QUALITAET.md](QUALITAET.md).

**Konkrete Prüffragen:**

- Welche gepinnten Versionen haben bekannte CVEs?
- Welche Abhängigkeit ist für die Kernfunktion wirklich nötig?
- Wie würde ein Update ohne vollständige Suite abgesichert?

### 6.8 Doku-Drift — kleines, aber reales Prozessrisiko

**Befund:** Die Doku-Prüfung kontrolliert Links, Anker und Begriffe, aber
nicht, ob genannte Commit-Hashes, CI-Zahlen oder erwartete Werte noch zum
Code passen. Genau dort war die N9-Abweichung (`server_code`) zuletzt
auffällig.

**Konkrete Prüffragen:**

- Welche Doku nennt konkrete Hashes, Testzahlen oder CI-Ergebnisse?
- Welche davon sind reproduzierbar und welche nur historisch?
- Lohnt ein Prüfskript für erwartete Werte aus Code und Doku?

## 7. Empfohlene Lesereihenfolge

1. [AGENTS.md](../AGENTS.md) und [README.md](../README.md) — Grenzen und
   Systemüberblick.
2. [ARCHITEKTUR-KERN.md](ARCHITEKTUR-KERN.md) — erzwungene Trennung.
3. `orakel/kern/backtest.py`, `orakel/kern/judge.py`,
   `orakel/kern/risk.py`, `orakel/kern/paper.py` — Handelslogik.
4. `scripts/transport_client.py` und [TRANSPORT-WINDOWS.md](TRANSPORT-WINDOWS.md)
   — reale Datenstrecke.
5. `orakel/web.py` und `orakel/web/static/js/` — Oberfläche und Auth.
6. `orakel/scheduler.py`, `orakel/lauf_queue.py`, `orakel/sekretariat.py` —
   Hintergrundbetrieb.
7. `orakel/evidenz.py`, `orakel/holdout.py`, `orakel/evidenz_takt.py`,
   `orakel/experimente.py`, [EVIDENZ-SCHEMA.md](EVIDENZ-SCHEMA.md),
   `orakel/kern/db.py`, `orakel/kern/migrationen.py`,
   [MIGRATIONEN.md](MIGRATIONEN.md) — Prüfpass, Holdout-Protokoll,
   Experimentregister, Datenwahrheit und Schema.
8. [QUALITAET.md](QUALITAET.md), [ROBUSTHEIT.md](ROBUSTHEIT.md),
   [BENCHMARK.md](BENCHMARK.md) — was das Qualitätstor nicht prüft.

## 8. Reproduktion der Messwerte

Windows (Git Bash, Projektwurzel):

```bash
.venv/Scripts/python.exe -m pytest -q tests --junitxml=artifacts/pytest/junit.xml \
  --cov=orakel --cov=scripts --cov-report=json:artifacts/coverage/coverage.json
.venv/Scripts/python.exe scripts/pruefe_dossier_zahlen.py \
  --junit artifacts/pytest/junit.xml --coverage artifacts/coverage/coverage.json
.venv/Scripts/python.exe -m ruff check .
.venv/Scripts/python.exe -m mypy
.venv/Scripts/python.exe scripts/pruefe_doku.py
git diff --check
```

Linux/macOS im Projekt:

```bash
.venv/bin/python -m pytest -q tests --junitxml=artifacts/pytest/junit.xml \
  --cov=orakel --cov=scripts --cov-report=json:artifacts/coverage/coverage.json
.venv/bin/python scripts/pruefe_dossier_zahlen.py \
  --junit artifacts/pytest/junit.xml --coverage artifacts/coverage/coverage.json
.venv/bin/python -m ruff check .
.venv/bin/python -m mypy
.venv/bin/python scripts/pruefe_doku.py
git diff --check
```

Erwartete Größenordnung auf dieser Maschine: 1.453 Tests in rund 591 s,
Gesamt-Coverage 80,53 % unter Windows, Kern 93,97 %; für Linux aus dem
Windows-Lauf 80,51 % fortgeschrieben. Liegt das fremde, unversionierte lokale
Skript `scripts/mt5_stufe1.py` im Arbeitsbaum, den Lauf mit einer temporären
Coverage-Konfiguration `[run] omit = */scripts/mt5_stufe1.py` starten
(`--cov-config=...`); die Dossier-Zahlen zählen nur die Projektdateien.
Die Dossier-Prüfung meldet `Dossier-Zahlen OK`; sie vergleicht Testzahl,
Python-Zeilen, versionierte Dateien und die Strukturzahlen aus Abschnitt 4.3
(Python-, Test- und JavaScript-Dateien). Abweichungen sind möglich und selbst
ein Prüfpunkt.

## 9. Offene Datenlücken

Diese Punkte konnte oder sollte dieses Dossier nicht belegen:

- **Keine reale Windows-/MT5-Abnahme:** Hardware, Brokerdaten,
  Abnahme-Server und Token fehlen; der Scheduled Task wurde nur mit `-WhatIf`
  geprüft. Siehe [ABNAHME-PR-302.md](ABNAHME-PR-302.md).
- **Keine Safari-/iPad-Hardware:** Chromium- und WebKit-Emulation sind kein
  Ersatz; die Checkliste bleibt offen.
- **Keine Produktionslast:** Alle Performancewerte sind synthetisch.
- **Keine Prüfung von Container-Images und Betriebssystem-Paketen.**
- **Keine Aussage über Strategiequalität:** Das Dossier bewertet Technik und
  Evidenz, nicht Rentabilität. Der Strategie-Nachweis ist ein eigenes,
  offenes Ziel ([ARCHITEKTUR-KERN.md](ARCHITEKTUR-KERN.md), Abschnitt
  „Feature-Stopp“).
- **Keine echte Issue-Historie:** Es gibt derzeit ein offenes Issue (#383);
  das ist kein Beweis für Fehlerfreiheit.

## 10. Was nicht als Schwäche zählt

Damit die Bewertung nicht an bewussten Entscheidungen vorbeigeht:

- Paper-only und fehlende Broker-Orders sind Absicht, kein Rückstand.
- SQLite und eine einzelne Instanz sind bewusst gewählt; horizontale
  Skalierung ist ausdrücklich ausgeschlossen ([DEPLOY.md](../DEPLOY.md)).
- Fehlende 3D-Welt, LLM-Anbindung und echte Orders sind bekannte Grenzen.
- Deutsche Oberfläche und deutsche Doku sind Projektvorgabe.
- Fehlende Daten werden leer angezeigt; das ist korrekt und keine
  „fehlende Kreativität“.
