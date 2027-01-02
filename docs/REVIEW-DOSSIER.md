# Review-Dossier Orakel

**Stand:** 2. Januar 2027, Windows-Messung der CI; der Linux-Wert kommt aus einem Linux-Lauf.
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
> ändert sich. Die gemessenen Werte stehen in Abschnitt 4.1.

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
> Warnung führen. `orakel datenakte` baut und prüft die Akten, optional je Paar
> mit `--symbol` und `--zeitrahmen` oder nur prüfend mit `--nur-pruefen`. Keine
> Order-, Stop-, Mengen-, Risiko-, Paper- oder Freigaberegel ändert sich; die
> Akte enthält keine Zugangsdaten. Die Messwerte stehen in Abschnitt 4.1.

> **Nachtrag 16.12.2026 (Datenakte nach Import):** Nach jedem erfolgreichen
> Datenimport baut Orakel die Datenakte des betroffenen Paars automatisch neu:
> beim CSV-Import (`orakel daten`, auch bei bereits gebuchter Datei), in der
> CSV-Ordnerquelle für neu importierte Paare und beim HTTPS-Transport. Der Neuaufbau nutzt dieselbe
> Prüfung wie `orakel datenakte`; Qualitäts- oder Regelbefunde sperren das Paar
> weiterhin. Der Transport nennt das Ergebnis im Feld `datenakte` der Antwort;
> nach Kerzenänderungen ausserhalb eines Imports bleibt der manuelle Aufruf
> nötig. Keine Order-, Stop-, Mengen-, Risiko-, Paper- oder Freigaberegel
> ändert sich.
>
> **Nachtrag 15.12.2026 (Daten-Gate verdrahtet):** Das Daten-Gate aus
> `orakel/datenakte.py` ist mit den bestehenden Datenverbrauchspfaden
> verbunden: Pipeline, Schattenbuch, Paper-Takt, Strategie-Bericht, Robustheit,
> Intel, Company-Marktzeilen und Nexus-Kalibrierung lesen nur noch freie Paare.
> Ist ein Paar gesperrt, entfällt es aus Richter, Holdout, Plan, Korrelation und
> neuen Einstiegen; offene Paper-Positionen behalten für Stop, Signal und
> Bewertung die unveränderten Paper-Regeln, sperren aber neue Einstiege global
> und fliessen nicht in die Korrelation ein. Das Schattenbuch bewahrt bestehende
> Trades, Kennzahlen und Auswertungszeitpunkt bei einer Gate-Sperre. Die
> Nexus-Kalibrierung verlangt eine Konfiguration und prüft ohne sie keine
> Marktprognosen (fail-closed). Richter-, Risiko-, Freigabe-, Policy-, Audit-
> und Paper-Regeln sind unverändert; `order_freigabe` bleibt `false`. Tests:
> `tests/test_datenakte.py` sowie Gate- und Negativtests in
> `tests/test_pipeline.py`, `tests/test_paper_datenqualitaet.py`,
> `tests/test_schattenbuch.py`, `tests/test_robustheit_cli.py`,
> `tests/test_strategiebericht.py`, `tests/test_intel.py`, `tests/test_company.py`
> und `tests/test_nexus_kalibrierung.py`.

> **Nachtrag 15.12.2026 (Experiment- und Evidenzregister):** Migration
> `0023_experimentregister.sql` und `orakel/experimente.py` frieren je Kandidat
> (`Symbol`, `Strategie`, `Parameter-Hash`) die Gates aus `[validierung]` samt
> Hash und ein Holdout-Budget ein. Die Zeile in `experimente` ist eindeutig und
> durch SQLite-Trigger gegen UPDATE, DELETE und REPLACE geschützt; der ganze
> Abschnitt `[validierung]` wird samt unbekannter numerischer Schlüssel
> eingefroren. `python -m orakel experiment` verbindet je Kandidat die
> Holdout-Öffnungen, das Schattenbuch und den Paper-Nachweis, zeigt Restbudget,
> Status und Grundcodes und zählt Evidenz ohne registrierten Kandidaten unter
> `nicht_registriert`. Geänderte oder manipulierte Gates, ein überschrittenes
> Budget, Evidenz vor der Registrierung und nicht lesbare Evidenzzeitstempel
> sperren fail-closed. Der Zeitrahmen ist beschreibend und nicht Teil der
> Kandidatenidentität; das Budget ist eine Registergrenze und sperrt keine
> Holdout-Öffnung im Richter- oder Protokollpfad. Richter-Regeln, Paper-Sperre,
> Order-, Auswahl- und Risikopfade bleiben unverändert; `order_freigabe` bleibt
> `false`. Tests: `tests/test_experimente.py`.

> **Nachtrag 18.12.2026 (Stufe-1-A-Lauf und Dossier-Nachzug):** Das Dossier
> und die Freigabeliste sind auf den Branch `werkzeug/stufe1-a-lauf` nachgezogen.
> Der Prüfplan liegt in `041163a` (PR #431 gegen `main`, offen und nicht
> gemergt); das Laufwerkzeug `scripts/stufe1_a_lauf.py` und seine Tests
> `tests/test_stufe1_a_lauf.py` sind mit `6bf1b83` und `8670ba3` auf dem Branch
> ergänzt. Ein lokales Run-Manifest bindet Commit, Werkzeug-Hash, Plan,
> Konfiguration, Universum und Kandidaten der Seite A. Der vollständige
> A-Lauf läuft seit 18.12.2026 und ist noch nicht abgeschlossen; Seite B und
> der Holdout bleiben versiegelt. Einzelheiten und der aktuelle Journalstand
> stehen in Abschnitt 4.5. Die Linux-Coverage misst der Coverage-Job der CI
> für diesen Branch mit 80,46 % (Lauf vom 18.12.2026 zu `08f4e9c`).

> **Nachtrag 20.12.2026 (UTC und Level-Reentry):** Der Branch
> `werkzeug/stufe1-utc-level-reentry` (PR #434) stellt die Stufe-1-Studien
> auf die manifestgebundene UTC-Datenversion `h1-utc` um und versiegelt den
> Level-Reentry-Bericht mit fester Holdout-Grenze `2023-12-31`. Der
> vollständige A-UTC-Lauf ergänzt 758 Kandidaten (darunter 162 bestandene
> `level_reentry`); der versiegelte Level-Reentry-Bericht umfasst 1.206
> Symbole, 162 bestandene, 1.044 abgelehnte, 417 ohne Parameter und 82.398
> Walk-Forward-Trades, mit 0 Abweichungen zu `lauf-A-utc.json`. Holdout und
> Seite B blieben versiegelt. Die Messzahlen in Abschnitt 4 wurden am
> 20.12.2026 nachgezogen; der Linux-Wert stammt aus einem lokalen Lauf in
> einer Ubuntu-24.04-VM. Die Messumgebung steht in Abschnitt 3.
> Einzelheiten stehen in [STUFE1-A-UTC-LOADER.md](STUFE1-A-UTC-LOADER.md) und
> [LEVEL-REENTRY-SPEZIFIKATION.md](LEVEL-REENTRY-SPEZIFIKATION.md).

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
| Betriebssystem | Windows (GitHub-Runner `windows-latest`); Linux: Ubuntu 24.04 (CI-Coverage-Job) |
| Python | 3.12.10 im Windows-CI-Job; 3.12.16 im Linux-CI-Coverage-Job |
| CPUs | GitHub-gehostete Runner (Windows und Linux); CPU-Zahl nicht erhoben |
| Messzeitpunkt | 02.01.2027, Windows-Messung der CI; Linux aus einem Linux-Lauf |
| Suite | 1.920 Tests, 437,09 s JUnit-Testzeit (Lauf mit Coverage) |
| Datenbank | SQLite, WAL, ein schreibender Prozess |

Die Laufzeit ist maschinen- und cacheabhängig. Sie ist keine Zusage für CI
oder Produktion. Die Suite-Zeit 437,09 s gilt für die Windows-Messung der CI
mit Coverage; der Linux-CI-Lauf brauchte 171,70 s (JUnit-Testzeit).

Der Linux-Wert **72,38 %** in Abschnitt 4.1 stammt aus dem CI-Coverage-Lauf am
02.01.2027 (Ubuntu 24.04, Python 3.12.16) auf dem Arbeitsstand dieses Pull
Requests mit denselben Coverage-Optionen für `orakel/` und `scripts/` wie im
Coverage-Job der CI. Dort werden 1.938 Tests gesammelt, 18 wegen fehlender
lokaler Bestände und Artefakte übersprungen und 1.920 bestanden. Der
Windows-Wert und die übrigen Messwerte stammen aus der Windows-Messung der CI
am 02.01.2027 (Arbeitsstand dieses Pull Requests, ohne `daten/` und
`artifacts/`); dort werden ebenfalls 1.938 Tests gesammelt und 18 übersprungen.
Alle versionierten Dateien
einschliesslich `scripts/mt5_stufe1.py` wurden gemessen; eine `omit`-Option war
nicht nötig.

## 4. Gemessene Fakten

Alle Werte wurden mit den Befehlen aus Abschnitt 8 erhoben. Der Windows-Wert
stammt aus der Windows-Messung der CI mit JUnit- und Coverage-Bericht, der
Linux-Wert aus dem CI-Coverage-Lauf.
Coverage zählt Statements, nicht Verhalten.

### 4.1 Tests und Coverage

| Kennzahl | Wert |
|---|---|
| Tests | **1.920 bestanden**, 0 fehlgeschlagen, 0 übersprungen |
| Testdateien | 133 |
| Statements gesamt (`orakel/` + `scripts/`) | 35.218 |
| Coverage gesamt (Linux) | **72,38 %** |
| Coverage gesamt (Windows/lokal) | **72,43 %** |
| Coverage der vier Kernmodule zusammen | **93,97 %** |
| CI-Untergrenze Kern | 85 % |
| Übersprungene Tests im CI (lokale Daten/Artefakte fehlen) | 18 |

Der Windows-Wert (72,43 %) stammt aus der Windows-Messung der CI mit JUnit- und
Coverage-Bericht, der Linux-Wert aus dem CI-Coverage-Lauf. Die
Windows-Werte und die übrigen Zahlen wurden am 02.01.2027 in der
Windows-Messung der CI auf dem Arbeitsstand dieses Pull Requests (ohne `daten/`
und `artifacts/`) gemessen. Dort werden 18 Integrationstests wegen fehlender
lokaler Bestände und Artefakte übersprungen; von 1.938 gesammelten Tests zählt
die Tabelle deshalb 1.920 bestandene. Der Linux-Wert **72,38 %** stammt aus dem
CI-Coverage-Lauf am 02.01.2027 (Ubuntu 24.04, Python 3.12.16) mit denselben
Coverage-Optionen für `orakel/` und `scripts/`; auch dort werden von 1.938
gesammelten Tests 18 übersprungen und 1.920 bestehen.
Geprüft wird der zur
Laufzeit passende Wert. Den Windows-Wert misst der Workflow `Windows-Messung`
nach (wöchentlich und bei Änderungen an den Messdateien); dabei sind 0,1
Prozentpunkte Abweichung erlaubt, weil der Runner einzelne Zeilen anders trifft
als der lokale Rechner.

Kernmodule im Einzelnen:

| Modul | Coverage | Statements |
|---|---:|---:|
| `orakel/kern/paper.py` | 94,5 % | 327 |
| `orakel/kern/risk.py` | 87,9 % | 99 |
| `orakel/kern/backtest.py` | 96,9 % | 160 |
| `orakel/kern/judge.py` | 93,9 % | 360 |

Niedrige Coverage außerhalb des Kerns (nur Dateien ab 40 Statements):

| Datei | Coverage | Statements | fehlende Zeilen |
|---|---:|---:|---:|
| `orakel/demo_order.py` | 0,0 % | 47 | 47 |
| `orakel/mt5_konto.py` | 0,0 % | 128 | 128 |
| `scripts/backoff_fehlerfall.py` | 0,0 % | 86 | 86 |
| `scripts/mt5_stufe1.py` | 0,0 % | 575 | 575 |
| `scripts/seed_trade_panel.py` | 0,0 % | 85 | 85 |
| `scripts/seed_widerspruch.py` | 0,0 % | 53 | 53 |
| `scripts/stufe1_laufmanifest_utc.py` | 0,0 % | 131 | 131 |
| `scripts/of_holdout.py` | 11,5 % | 976 | 864 |
| `scripts/deckel_festparameter.py` | 31,5 % | 241 | 165 |
| `scripts/of_entwicklung.py` | 36,9 % | 743 | 469 |
| `scripts/strategiensatz_pruefung.py` | 43,8 % | 345 | 194 |
| `scripts/messe_synthetisch.py` | 50,0 % | 274 | 137 |
| `scripts/v1b_har_rv.py` | 50,1 % | 794 | 396 |
| `scripts/v_kalibrierung.py` | 50,1 % | 1022 | 510 |
| `scripts/pruefe_doku.py` | 50,5 % | 390 | 193 |
| `scripts/of_setup_haeufigkeit.py` | 51,9 % | 776 | 373 |
| `scripts/ausstieg_nachpruefung.py` | 56,5 % | 789 | 343 |
| `scripts/stufe1_umrechnung.py` | 57,1 % | 1033 | 443 |
| `scripts/soak_probe.py` | 57,4 % | 68 | 29 |
| `scripts/soak_abnahme.py` | 58,4 % | 315 | 131 |
| `orakel/nexus/__main__.py` | 58,9 % | 180 | 74 |
| `scripts/gewinner_belastbarkeit.py` | 59,8 % | 276 | 111 |
| `scripts/baue_review_paket.py` | 60,5 % | 777 | 307 |
| `orakel/sekretariat.py` | 60,8 % | 457 | 179 |
| `scripts/level_reentry_versiegelt.py` | 63,1 % | 306 | 113 |
| `scripts/generiere_messzahlen.py` | 63,8 % | 480 | 174 |
| `orakel/web.py` | 71,3 % | 777 | 223 |
| `scripts/stufe1_universum.py` | 71,9 % | 320 | 90 |
| `scripts/soak_monitor.py` | 74,6 % | 276 | 70 |
| `orakel/__main__.py` | 75,0 % | 1292 | 323 |
| `scripts/stufe1_datenversion.py` | 76,4 % | 611 | 144 |
| `scripts/stufe1_a_lauf.py` | 78,3 % | 706 | 153 |
| `orakel/spider.py` | 80,7 % | 384 | 74 |
| `scripts/transport_client.py` | 82,2 % | 1195 | 213 |

Die Tabelle nennt alle Dateien ab 40 Statements unter 61 % Coverage sowie
die zehn Dateien unter 86 % mit den meisten fehlenden Zeilen. Alle vier
Spalten prüft `scripts/generiere_messzahlen.py` gegen die Messung. Für die
fehlenden Zeilen sind fünf Zeilen Abweichung erlaubt; mehr Unterschied zwischen
Windows und Linux gab es am 13.12.2026 in keiner Datei (grösster Fall:
`orakel/arbeiter_lock.py`, 18 zu 23).

11 Dateien mit mindestens 40 Statements liegen unter 50 % Coverage.

### 4.2 Statische Prüfungen

| Prüfung | Ergebnis |
|---|---|
| `ruff check .` | **All checks passed** (Exit 0) |
| `mypy` | **Success: no issues found in 8 source files** (Exit 0) |
| Doku-Prüfung | **OK**: 76 Dateien inkl. diesem Dossier, 216 relative Links, 10 Ankerlinks, 553 Backtick-Pfade, 12 datierte Dokumente ohne Pfadprüfung, 0 Befunde |
| Doku-Drift | **OK**: CLI, API-Routen, Umgebungsvariablen und Kopfzahlen stimmen überein |
| `pip-audit` | **No known vulnerabilities found** (Exit 0) |
| `git diff --check` | Exit 0 |

Die grünen Prüfungen sind kein Beweis für Typ- oder Fehlerfreiheit:

- mypy prüft nur die vier entscheidenden Kernmodule (`paper.py`, `risk.py`,
  `backtest.py`, `judge.py`) und die vier Evidenzmodule (`evidenz.py`,
  `holdout.py`, `evidenz_takt.py`, `experimente.py`) samt deren Kernimporten.
  Web, Company, Nexus, Scheduler und Skripte bleiben außen vor.
- ruff nutzt eine **Schuldenliste**: 24 `per-file-ignores`-Einträge (19
  Module in `orakel/`, 4 Soak-Skripte, `tests/**`) sowie 331
  `noqa`-Kommentare.
  Neue blinde Fänge außerhalb der Liste lassen die CI scheitern; der
  Altbestand bleibt erlaubt.
- Die Abhängigkeitsprüfung ist ein eigener, nicht blockierender CI-Job
  (`pip-audit` mit `continue-on-error`); sie ändert keine Pakete. Das lokale
  Qualitätstor bleibt davon getrennt, siehe [QUALITAET.md](QUALITAET.md).

### 4.3 Struktur und Größe

| Kennzahl | Wert |
|---|---|
| Versionierte Dateien (Mess-Commit) | 522 |
| Python-Dateien | 275 |
| Python-Zeilen | 111.183 |
| Testdateien | 133 |
| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | 26 / 17 |
| CSS / HTML | 10 / 11 (von den 11 HTML-Dateien sind 10 Test-Fixtures unter `tests/fixtures/crawler_site/`; Anwendungscode ist nur `orakel/web/static/index.html`) |
| SQL-Migrationen | 46 (23 hoch, 23 zurück) |
| Markdown-Dateien (Mess-Commit) | 76 |

Der pytest-Job vergleicht die Zeilen zu Python-, Test- und
JavaScript-Dateien sowie Python-Zeilen und versionierten Dateien mit
`scripts/pruefe_dossier_zahlen.py` gegen `git ls-files`; eine Abweichung lässt
die CI scheitern.

Größte Python-Dateien:

| Datei | Zeilen |
|---|---:|
| `scripts/of_holdout.py` | 2.386 |
| `orakel/kern/db.py` | 2.204 |
| `orakel/__main__.py` | 2.154 |
| `scripts/v_kalibrierung.py` | 2.104 |
| `scripts/stufe1_umrechnung.py` | 1.943 |
| `scripts/transport_client.py` | 1.775 |
| `scripts/of_entwicklung.py` | 1.622 |
| `scripts/ausstieg_nachpruefung.py` | 1.515 |
| `scripts/v1b_har_rv.py` | 1.486 |
| `scripts/of_setup_haeufigkeit.py` | 1.409 |
| `orakel/web.py` | 1.370 |
| `scripts/stufe1_a_lauf.py` | 1.370 |
| `scripts/baue_review_paket.py` | 1.323 |

Die beiden Paketskripte haben 1.323 (`scripts/baue_review_paket.py`) und
281 (`scripts/erzeuge_review_dokumente.py`) Zeilen, zusammen 1.604.

Längste Funktionen (nur `orakel/`):

| Funktion | Zeilen | Ort |
|---|---:|---|
| `create_app()` | 996 | `orakel/web.py:375` |
| `baue_globe()` | 421 | `orakel/globe.py:266` |
| `tick()` | 373 | `orakel/kern/paper.py:276` |
| `lauf()` | 359 | `orakel/pipeline.py:250` |
| `baue_parser()` | 335 | `orakel/__main__.py:1808` |
| `trockenlauf()` | 253 | `orakel/stufe2_trockenlauf.py:852` |
| `rendere_markdown()` | 246 | `orakel/strategiebericht.py:537` |

65 Funktionen in `orakel/` sind mindestens 80 Zeilen lang.

### 4.4 CI und Repository-Zustand

- CI-Jobs in `.github/workflows/tests.yml`: `pytest`, `architektur`, `doku`,
  `doku_drift`, `review_paket`, `docker`, `text250`, `widerspruch_e2e`, `touch`,
  `trade_panel`, `dashboard_browser`, `ruff`, `mypy`, `coverage` (plus `changes`).
- Der Workflow `Windows-Messung` (`.github/workflows/windows-messung.yml`)
  läuft wöchentlich und bei Änderungen an den Messdateien; er prüft den
  Windows-Coverage-Wert und die Tabellen.
- Der PR #310 hatte auf `4747a80` alle erforderlichen Check-Runs erfolgreich
  (25 Checks grün). Auf `main` @ `af08c7f` ist der Tests-Workflow erfolgreich
  (Lauf `46064791081`).
- PR #312 ergänzte die Prüfung deutscher Testzahlen, PR #314 die Messwerte im
  Dossier und PR #315 den Coverage-Bericht im CI; der letzte Check-Lauf steht
  im jeweiligen Pull Request.
- Offene GitHub-Issues: **eines** (#432 „[Watchdog] Orakel-Takt steht“,
  Stand 20.12.2026).
- PR #431 (Prüfplan), PR #433 (Stufe-1-A-Lauf) und PR #434/#435 (UTC-Datenversion
  und versiegelter Level-Reentry-Lauf) sowie PR #436, #437 und #438 sind in
  `main` gemergt; `main` steht auf `812e30c`. Der Branch
  `werkzeug/stufe1-europe-athens` stellt `config.toml` auf `Europe/Athens` um
  und erneuert die Stufe-1-A-UTC-Bindung.
- Die Tabellen in Abschnitt 4 messen den Stand der CI-Messung vom 02.01.2027
  (Windows- und Linux-Lauf): Der Windows-Wert stammt aus der Windows-Messung
  der CI, der Linux-Wert aus dem CI-Coverage-Lauf. Die Testzahl zählt die
  bestandenen Tests; 18 Integrationstests werden ohne lokale Daten und
  Artefakte übersprungen.

### 4.5 Stufe-1-Stand (25.12.2026)

Der Stufe-1-Plan (`041163a`, PR #431), der erste A-Lauf (PR #433) und die
getrennte UTC-Datenversion `h1-utc` samt versiegeltem Level-Reentry-Lauf
(PR #434/#435) sind in `main` gemergt. Auf dem Branch
`werkzeug/stufe1-europe-athens` wird `config.toml` für die MetaQuotes-Demo auf
`Europe/Athens` umgestellt und die Stufe-1-A-UTC-Bindung samt Laufmanifest,
Bericht, Tests und Dokumentation neu ausgestellt. Das Laufmanifest samt Sidecar
und der Level-Reentry-Bericht sind versioniert; Log und Sicherungen bleiben lokal
und nicht im Review-Paket.

- **UTC-Datenversion:** Profil `config/stufe1-utc.toml` und
  Umrechnungsmanifest `daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json`
  (SHA-256 `47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65`)
  binden Seite A; `config.toml` steht seit dem 21.12.2026 für die
  MetaQuotes-Demo auf `[daten] server_zeitzone = "Europe/Athens"` (SHA-256
  LF-normalisiert
  `fd94383c6fddabc74034917e9544da55e0e1dc612e8bb12f12918e1dbec353cc`). Das
  Manifest `run-manifest-A-utc.json` (ursprüngliche Versiegelung
  `704a3551495459944882df467dabbe5ac71a6ac5f85ebcdd35bc60645a147037`; aktuelle
  Neubindung vom 25.12.2026 siehe Level-Reentry) und
  der Qualitätsbericht `qualitaet-A-utc.json`
  (`0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8`) sind
  versiegelt: `holdout_geoeffnet=false`, `seite_b_geoeffnet=false` und
  `holdout_preise_an_richter=false`; `O-pre` bleibt `UNVERIFIED`.
- **A-UTC-Lauf:** 1.206 Seite-A-Symbole mit 8 Strategien, 9.648 Paare,
  758 Kandidaten und 8.890 abgelehnte Paare. Je Strategie: `donchian` 138,
  `ema_cross` 160, `level_reentry` 162, `momentum` 73, `rsi_reversion` 159,
  `trend_regime` 66, `h1_retest` 0 und `hvn_absorption` 0 Kandidaten. Die
  Kandidatenliste `kandidaten-A-utc.json` hat SHA-256
  `8ceae296326c5a3dc23fa19513f4f1e14b3d2f6900b99836a7b81e01e760da42`, der
  A-Bericht `lauf-A-utc.json` SHA-256
  `9aab56cc8b68a69e4a6487d6a9a836ae7efef12bc2af3a748a042268e898ee00`; alle
  Werte nur aus Entwicklung bis `2023-12-31`.
- **Level-Reentry:** `scripts/level_reentry_versiegelt.py` erzeugt den
  Bericht `artifacts/level-reentry-utc/level-reentry-pruefung.json`
  (SHA-256 `ee1587e6826e81b3cc6fa8c0dfe36770dd89a2c8f87d820cccc073329d948823`)
  und `.md`
  (SHA-256 `182ffc185ce0943df94cb4c5664fb2cfad7f4b834f15131f0fabb1da8d535e7c`)
  für 1.206 Symbole: 162 bestanden, 1.044 abgelehnt, 417 ohne Parameter und
  82.398 Walk-Forward-Trades; 0 Abweichungen zu `lauf-A-utc.json`. Der Holdout
  bleibt versiegelt, Seite B wurde nicht gelesen. Werkzeugbindung
  `text_sha256_lf`
  `71a95bcaf76e60969c8c634f30e77d5cea473c5cb7680db4d16c2412b0e07431`. Das
  Werkzeug schreibt JSON und Markdown atomar als Paar, lehnt Manifestpfade
  ausserhalb des Repos ab und prüft die Markdown-Anpassungen vor dem Schreiben.
  Nach der Umstellung von `config.toml` auf `[daten] server_zeitzone =
  "Europe/Athens"` wurde das damals lokale Manifest auf Basis `bef5505` neu erzeugt
  (SHA-256 `711e0003…`, 184 Dateien) und der Bericht ohne Holdout-Öffnung neu
  gebunden (JSON `d56ea268356f3a9333f5d4e441d9fe5169fbf28dc2d32cbf819019ae2472a869`, MD `ec3142109ddea71ee29c17492d1507a498ae077150c01287d2c93468af0be95d`, Stand `2026-12-21T11:24:42+01:00`).
  Nach der OF-Erweiterung in `orakel/kern/strategies.py` wurde das Manifest am
  25.12.2026 erneut bewusst gebunden (SHA-256 `802976bd…`, 190 Dateien,
  Basis-Commit `53a435f`, `arbeitsbaum_uncommittet=true`) und der Bericht ohne
  Holdout-Öffnung neu erzeugt (JSON `9270f9457c15551c0701f54bf3ed8dca433561b347c5b6afe7f454318acaece7`,
  MD `6f6a5e79c5aae902d194935db6a3d7588f86bda8316ada173fb881c1cdd65050`, Stand
  `2026-12-25T15:23:41+01:00`); Kandidaten und Zahlen blieben identisch. Die
  genannten Hashes `704a…`, `55c3879…`, `3c597b9…`, `190cbe65…`,
  `97254193…`/`1db43753…`, `711e0003…` und `d56ea268…`/`ec314210…`
  dokumentieren die früheren Läufe; die historischen A-Artefakte
  `lauf-A-utc.json` und `paare-A-utc.json` bleiben an `704a…` gebunden. Holdout
  und Seite B blieben versiegelt.
  Nach der RSI-Korrektur in `orakel/kern/strategies.py` wurde das Manifest am
  25.12.2026 gegen den Commit-Codebaum neu gebunden (SHA-256 `9802939e…`, 190
  Dateien) und der Bericht ohne Holdout-Öffnung an das neue Manifest neu
  gebunden (JSON
  `ee1587e6826e81b3cc6fa8c0dfe36770dd89a2c8f87d820cccc073329d948823`, MD
  `182ffc185ce0943df94cb4c5664fb2cfad7f4b834f15131f0fabb1da8d535e7c`, Stand
  `2026-12-25T18:49:34+01:00`); Kandidaten und Zahlen blieben identisch. Die
  OF-Holdout-Artefakte blieben unangetastet und historisch. Die zuvor genannten
  Hashes `802976bd…` und `9270f945…`/`6f6a5e79…` dokumentieren den Stand vor
  der RSI-Korrektur.
- **Offene Punkte:** Das Laufmanifest `artifacts/stufe1-pruefung/run-manifest-A-utc.json`
  samt Sidecar `run-manifest-A-utc.sha256` und der Level-Reentry-Bericht
  (`artifacts/level-reentry-utc/level-reentry-pruefung.json` und `.md`) sind seit
  dem Commit `60ae723` versioniert. Die Tests prüfen Bindung und Zahlen, sofern
  die benötigten lokalen Daten und Artefakte vorhanden sind; in der CI werden
  die datenabhängigen Tests übersprungen. Die übrigen UTC-Artefakte (u. a.
  `qualitaet-A-utc.json`, `universum-A-utc.json`, `kandidaten-A-utc.json`,
  `lauf-A-utc.json` und `paare-A-utc.json`) bleiben lokal und nicht versioniert.
  Holdout und Seite B bleiben ohne dokumentierte Freigabe versiegelt.
  Einzelheiten stehen in [STUFE1-A-UTC-LOADER.md](STUFE1-A-UTC-LOADER.md) und
  [LEVEL-REENTRY-SPEZIFIKATION.md](LEVEL-REENTRY-SPEZIFIKATION.md).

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

**Befund:** Der Transportclient ist mit 1.775 Zeilen und 1.195 Statements der
zweitgrößte Python-Baustein (nach Statements), hat 82,2 % Coverage und ist nur
mit Fake-MT5, injiziertem HTTP und einem Loopback-Stub automatisiert getestet.
Die lokale Windows-/MT5-Abnahme lief gegen den Loopback-Stub; die reale Strecke
zum Abnahme-Server ist **nicht ausgeführt** und steht offen in
[ABNAHME-PR-302.md](ABNAHME-PR-302.md) und
[ABNAHME-PR-302-ERGEBNIS.md](ABNAHME-PR-302-ERGEBNIS.md).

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
`orakel/company/handlers.py` 73,8 % Coverage. Der Betrieb läuft im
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
Evidenzmodule (`evidenz.py`, `holdout.py`, `evidenz_takt.py`,
`experimente.py`). 24 `per-file-ignores`-Einträge und 331 `noqa`-Kommentare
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

**Befund:** `orakel/kern/db.py` hat 2.204 Zeilen, `orakel/__main__.py` 1.907,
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

**Befund:** Die Abhängigkeiten sind exakt gepinnt, aber es gibt keine
automatisierte Schwachstellenprüfung. Das steht offen in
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
.venv/Scripts/python.exe scripts/generiere_messzahlen.py \
  --junit artifacts/pytest/junit.xml --coverage artifacts/coverage/coverage.json --schreiben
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
.venv/bin/python scripts/generiere_messzahlen.py \
  --junit artifacts/pytest/junit.xml --coverage artifacts/coverage/coverage.json --schreiben
.venv/bin/python scripts/pruefe_dossier_zahlen.py \
  --junit artifacts/pytest/junit.xml --coverage artifacts/coverage/coverage.json
.venv/bin/python -m ruff check .
.venv/bin/python -m mypy
.venv/bin/python scripts/pruefe_doku.py
git diff --check
```

Die aktuellen Werte stehen in Abschnitt 4.1. `scripts/generiere_messzahlen.py`
schreibt sie mit `--schreiben` aus dem JUnit- und Coverage-Bericht neu und
prüft ohne den Schalter alle Tabellen; die CI führt die Prüfung im
Coverage-Job aus. Die Dossier-Prüfung (`pruefe_dossier_zahlen.py`) meldet
`Dossier-Zahlen OK` für die Kopfzahlen.

Die Messung vom 22.12.2026 umfasste alle versionierten Dateien;
`scripts/mt5_stufe1.py` ist versioniert und wurde mitgemessen.

## 9. Offene Datenlücken

Diese Punkte konnte oder sollte dieses Dossier nicht belegen:

- **Reale Abnahme-Serverstrecke und zeitgebundene Fälle offen:** Die lokale
  Windows-/MT5-Abnahme am 22.12.2026 bestand Setup, S1–S3, S5/S6, I1–I3,
  W1–W5, W7, W6 ohne MT5, N15/N16 sowie F1 und F3–F9; S4 bestand den
  Intraday-Teil, der Tagesblock-Teil scheiterte an `daten_veraltet`. Offen
  bleiben A1–A3 mit Server-Ledger-Nachweisen zu I1–I3, die Tagesblock-Varianten
  von N1–N14 und 6.4, F2 und der Tagesblock-Teil von S4, I4, W6 ausserhalb der
  Sitzung und S7. Die lokalen Netzwerkfälle liefen gegen den Loopback-Stub;
  Abnahme-Serverinstanz, Token und Bootstrap-Marker fehlen. I5 gilt nach
  Servermitternacht verbindlich als „nicht eingetreten“. Siehe
  [ABNAHME-PR-302-ERGEBNIS.md](ABNAHME-PR-302-ERGEBNIS.md) und
  [ABNAHME-PR-302.md](ABNAHME-PR-302.md).
- **Keine Safari-/iPad-Hardware:** Chromium- und WebKit-Emulation sind kein
  Ersatz; die Checkliste bleibt offen.
- **Keine Produktionslast:** Alle Performancewerte sind synthetisch.
- **Keine Schwachstellenprüfung der Abhängigkeiten.**
- **Keine Aussage über Strategiequalität:** Das Dossier bewertet Technik und
  Evidenz, nicht Rentabilität. Der Strategie-Nachweis ist ein eigenes,
  offenes Ziel ([ARCHITEKTUR-KERN.md](ARCHITEKTUR-KERN.md), Abschnitt
  „Feature-Stopp“).
- **Keine echte Issue-Historie:** Es gibt derzeit ein offenes Issue (#432,
  „[Watchdog] Orakel-Takt steht“, Stand 18.12.2026); das ist kein Beweis für
  Fehlerfreiheit.

## 10. Was nicht als Schwäche zählt

Damit die Bewertung nicht an bewussten Entscheidungen vorbeigeht:

- Paper-only und fehlende Broker-Orders sind Absicht, kein Rückstand.
- SQLite und eine einzelne Instanz sind bewusst gewählt; horizontale
  Skalierung ist ausdrücklich ausgeschlossen ([DEPLOY.md](../DEPLOY.md)).
- Fehlende 3D-Welt, LLM-Anbindung und echte Orders sind bekannte Grenzen.
- Deutsche Oberfläche und deutsche Doku sind Projektvorgabe.
- Fehlende Daten werden leer angezeigt; das ist korrekt und keine
  „fehlende Kreativität“.
