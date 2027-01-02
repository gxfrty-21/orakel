# Orakel Trading-Engine

[![CI: Tests](https://github.com/gxfrty-21/orakel/actions/workflows/tests.yml/badge.svg)](https://github.com/gxfrty-21/orakel/actions/workflows/tests.yml)

Paper-Trading-System mit Richter, Research, Paper-Takt und Web-Dashboard.
Grundlage ist dein Meister-Prompt (Abschnitte 1–12) und dein Orakel-Design.

**Dieses Projekt handelt ausschliesslich Paper.** Der Paper-Takt rechnet direkt
in SQLite; es gibt keinen Broker-Aufruf und keinen Codepfad zu einer echten
Broker-Order. `[paper] order_freigabe` bleibt als harte Policy-Sperre auf
`false`.

**Raumschiff-Doku:** [docs/raumschiff/README.md](docs/raumschiff/README.md)
— Planung und aktueller 2D-Agenten-Querschnitt (103 Räume, elf Abteilungen, Zoom/Pan, Detailspalte).

**Architektur:** [docs/ARCHITEKTUR-KERN.md](docs/ARCHITEKTUR-KERN.md)
— Grenze zwischen Handelskern (`orakel/kern/`) und Oberfläche, Prüfung in der
CI und Feature-Stopp für Agenten und Raumschiff.

## Schnellstart

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# 1) Daten: synthetisch (Test der Abläufe) ...
.venv/bin/python -m orakel daten --kerzen 6000
# ... oder echte MT5-Historie importieren (mehrere Dateien und Blöcke erlaubt):
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15_2020.csv daten/EURUSD_M15_2021.csv

# 2) Vollständiger Lauf: Daten → Research → Richter → Risiko → Plan → Bericht
.venv/bin/python -m orakel pruefen

# 3) Dashboard-Vorschau (arbeitet immer auf einer Kopie der orakel.db)
bash scripts/vorschau.sh --port 8000

# 4) Company-Schicht (Phase 1): 103 Profile, Queue, Policy, Audit-Kette
.venv/bin/python -m orakel unternehmen --status
.venv/bin/python -m orakel unternehmen
```

### Vorschau auf einer Kopie

Für die lokale Vorschau gilt: `scripts/vorschau.sh` startet `orakel serve`
**nie** direkt auf `orakel.db`. Das Skript kopiert die Datenbank zuerst mit der
SQLite-Backup-API in ein temporäres Verzeichnis und startet `orakel serve`
anschliessend ausschliesslich mit `ORAKEL_DB_PFAD` auf dieser Kopie. Die
Originaldatei wird nur zum Kopieren gelesen. Die Kopie wird beim normalen
Beenden gelöscht; nach einem harten Abbruch kann sie im Temp-Verzeichnis
liegen bleiben. `--port` ist optional, Standard ist `8000`.

Die Backup-API ist bewusst gewählt: Ein einfaches Kopieren der Datei kann bei
aktiver WAL unvollständig sein. Das Skript prüft die Kopie vor dem Start mit
`PRAGMA integrity_check`.

Alle Befehle und Optionen stehen in [docs/CLI-REFERENZ.md](docs/CLI-REFERENZ.md);
`python -m orakel --help` zeigt dieselbe Liste direkt aus dem Parser.

### Lange Läufe

«Lauf starten» blockiert nicht mehr. `POST /api/lauf` legt nur einen Auftrag an
und antwortet sofort mit `202` und `{"id": …}`; der Hintergrund-Loop (der
Takt-Scheduler aus `orakel/scheduler.py`) führt ihn aus. `GET /api/lauf/{id}` liefert `status` (`offen`, `aktiv`, `fertig`,
`fehler`) sowie bei Erfolg die Zusammenfassung aus Dauer, Validierungen, Plan
und Fehlern. Das Dashboard fragt alle zwei Sekunden nach und lädt den Bericht
erst danach neu.

Solange ein Auftrag offen oder aktiv ist, legt ein weiteres `POST /api/lauf`
keinen zweiten an: Die Antwort ist `409` mit `{"id": …}` des laufenden Laufs
und seinem `status`. Mehrfaches Klicken reiht deshalb keine Backtests
hintereinander ein; das Dashboard hängt sich an die bestehende ID und wartet
auf deren Ergebnis. Erst nach `fertig` oder `fehler` startet ein neuer Klick
einen neuen Auftrag.

Bleibt ein Auftrag nach einem Absturz auf `aktiv` stehen, markiert ihn der
Hintergrund-Loop beim nächsten Start als `fehler` mit «Beim Neustart
abgebrochen; ein neuer Lauf startet sauber» (`zuruecksetzen` in
`orakel/lauf_queue.py`). Beim Start hält kein Prozess mehr einen Auftrag; ein
Wiederanlauf wäre eine Annahme, kein belegter Zustand. `beendet` wird gesetzt,
ein Ereignis protokolliert die abgebrochenen IDs einmal; erst danach beginnt
die Schleife. Ein Auftrag, der einen Absturz auslöst, läuft deshalb nicht in
einer Absturzschleife weiter. Hängt ein Auftrag dagegen im laufenden Betrieb
länger als 60 Minuten (`HAENGE_GRENZE`), beendet ihn die Schleife ebenfalls als
`fehler`; der Fehlertext nennt die Grenze. Danach ist die Warteschlange in
beiden Fällen frei für einen neuen Auftrag.

Der frühere Versuchszähler (`versuche`, Migration
`0005_laeufe_versuche.sql`) wird beim Beanspruchen weiterhin hochgezählt und
bleibt aus Kompatibilitätsgründen erhalten. `MAX_VERSUCHE` steuert seit der
Hintergrund-Härtung keinen erneuten Anlauf mehr: Jeder Absturzrest wird sofort
als abgebrochen verbucht, unabhängig von der Zahl früherer Versuche.

Abgeschlossene Aufträge (`fertig`, `fehler`) bleiben 30 Tage (`AUFBEWAHRUNG`)
und werden dann gelöscht; die Aufbewahrung läuft beim Start und im
Dauerbetrieb höchstens stündlich (`AUFBEWAHRUNG_TAKT`). Offene und laufende
Aufträge bleiben unberührt, ebenso Einträge ohne Endzeit. Die Frist hängt an
`beendet`, nicht an `erstellt` — ein langer Lauf behält seine Frist nach dem
Ende.

Die Company-Schicht ist additiv und standardmäßig **nicht** in den laufenden
Paper-Takt eingebunden (`[unternehmen] aktiv = false`). Sie enthält noch keine
3D-Welt, keine LLM-Anbindung und keine echten Orders.

### Company-API

Die Phase-2-Endpunkte liegen geschützt unter `/api/company`. Lese-Endpunkte
liefern ausschließlich Daten aus SQLite; Schreib-Endpunkte validieren jeden
Entwurf, protokollieren ihn in der Audit-Kette und starten keine Handler:

- `GET /api/company/overview` — Kennzahlen, Agentenstatus, Abteilungen, letzte
  Konferenz, offene Entscheidungen und die zehn wichtigsten offenen Aufgaben.
- `GET /api/company/agents` — alle 103 Profile mit Status, offenen Aufgaben und
  letzter Aufgabe.
- `GET /api/company/agents/{id}` — Profil, Historie, aktuelle Aufgabe,
  Nachrichten und persönliche Erinnerungen eines Agenten.
- `GET /api/company/tasks` — Aufgabenqueue; standardmäßig nur offene Aufgaben,
  filterbar mit `dept`, `state` (`offen`, `alle` oder ein Zustand), `mindestprioritaet`
  und `limit`.
- `GET /api/company/paper-guard` — aktueller Paper-only-Status mit Broker,
  Order-Freigabe und Policy-Entscheidung; rein lesend.
- `GET /api/company/messages` — Nachrichten und Threads, filterbar mit `agent`,
  `dept`, `thread_id`, `seit`, `nur_offen` und `limit`.
- `GET /api/company/messages/{id}` — eine Nachricht mit Belegen und Quittung.
- `POST /api/company/messages` — direkte, Abteilungs- oder Broadcast-Nachricht;
  Empfänger werden serverseitig geprüft, jede Nachricht erhält einen Thread.
- `POST /api/company/messages/{id}/ack` — Nachricht als ihr Empfänger quittieren.
- `GET /api/company/agents/{id}/memories` — persönliche Erinnerungen, optional
  nach `scope` gefiltert.
- `POST /api/company/agents/{id}/memories` — persönlichen Eintrag anlegen oder
  aktualisieren; Scope und Schlüssel werden validiert.
- `GET /api/company/rooms` — 2D-Raumregister mit Abteilungen,
  Gemeinschafts- und Agentenräumen sowie dynamischem Raumstatus.
- `GET /api/company/conference/latest` — letzte Konferenz mit Teilnahme,
  Beiträgen, Abstimmungen, Entscheidungen und Massnahmen.
- `GET /api/company/stream` — SSE-Snapshots für Übersicht, Aufgaben,
  Nachrichten und Konferenz (8-Sekunden-Takt).

Jede Antwort nennt `data_state` (`live`/`empty`), `generated_at` in UTC und
`source_refs`. Fehlende Daten bleiben leer; es gibt keine Ersatzzahlen. Die
Raumschiff-Ansicht liest Übersicht, Agentenstatus und offene Aufgaben aus diesen
Endpunkten und aktualisiert sie alle 30 Sekunden, solange sie geöffnet ist. In der
Agenten-Detailspalte stehen zusätzlich Nachrichten und persönliche Erinnerungen;
Nachrichten lassen sich dort senden, eingehende Nachrichten quittieren.

Nachrichten sind auf direkte Kontakte, Abteilungsziele (`dept:A`) und Broadcasts
(`all`, nur A1/S1–S3) begrenzt. Abteilungsziele dürfen Leitung und Sekretariat
setzen; ein Agent kann sich nicht selbst adressieren. Jede Nachricht und jede
Gedächtnisänderung erzeugt ein Audit-Event. Persönliche Erinnerungen sind über
`agent_id`, `scope` und `key` getrennt und werden als JSON gespeichert.

Broadcasts haben einen persistenten Cooldown und ein 24-Stunden-Limit pro
Absender (`broadcast_cooldown_sekunden`, Standard 900 s;
`broadcast_max_pro_tag`, Standard 10 in 24 h; beide in `company_policies`).
Eine Überschreitung liefert HTTP 429 mit `Retry-After`; direkte und
Abteilungsnachrichten bleiben davon unberührt. Offene Quittungen werden nach
`ack_erinnerung_nach_minuten` (Standard 30) automatisch im ursprünglichen
Thread erinnert (`ack_erinnerung_wiederholen_minuten`, Standard 120;
`ack_erinnerungen_max`, Standard 1). Erinnerungen sind selbst nicht
quittungspflichtig und werden über eigene
`message_reminder`-Audit-Events genau einmal gezählt. Sie laufen im Company-Lauf
und im Hintergrund-Takt; ein Lauf ohne offene Quittungen schreibt nichts.

### Fehlerantworten

Jede Fehlerantwort trägt `ok: false`, einen Text in `fehler` und einen stabilen
`code`. Eingabefehler (`eingabe`) nennen den Grund im Klartext, weil der Text
bewusst formuliert ist. Interne Fehler (`interner_fehler`) zeigen nur eine
Fehler-ID im Text; der vollständige Ausnahmetext – samt Pfaden, SQL oder
Konfigurationswerten – bleibt im Log und lässt sich über die ID dort
wiederfinden. Clients prüfen deshalb `code`, nicht den Text.

## Dauerbetrieb mit Login und HTTPS

Fertige Docker-Konfiguration mit Caddy (automatisches TLS), HTTP-Basic-Login und
persistentem SQLite-Speicher im `/data`-Volume (Standardpfad
`/data/orakel.db`, per `ORAKEL_DB_PFAD` überschreibbar): siehe
[DEPLOY.md](DEPLOY.md). Die vollständige Liste der Umgebungsvariablen steht in
[docs/UMGEBUNG.md](docs/UMGEBUNG.md).

Der Container bindet `0.0.0.0`; `ORAKEL_AUTH_USER` und `ORAKEL_AUTH_PASS`
sind deshalb **Pflicht**. Fehlen sie, bricht der Containerstart mit
`orakel-entrypoint: FEHLER: ORAKEL_AUTH_USER und ORAKEL_AUTH_PASS muessen gesetzt sein.`
ab. Ohne Login läuft der Server ausschliesslich auf Loopback; ein externer
Bind wird auch bei einem Neustart mit der Altlast `ORAKEL_ALLOW_NO_AUTH=1`
abgelehnt. Der sichere lokale Startbefehl für den normalen Serverbetrieb
(nicht für die Vorschau) ist:

```bash
.venv/bin/python -m orakel serve --host 127.0.0.1 --port 8000
```

Für einen externen Start müssen `ORAKEL_AUTH_USER` und `ORAKEL_AUTH_PASS`
gesetzt sein, etwa über die ignorierte `.env`:

```bash
set -a; . ./.env; set +a
.venv/bin/python -m orakel serve --host 0.0.0.0 --port 8000
```

Für Railway ohne eigenen Server, Caddy oder eigene Domain: siehe
[RAILWAY.md](RAILWAY.md). Für Northflank als Ausweichlösung (Sandbox, ein
Dienst plus Volume): siehe [docs/NORTHFLANK.md](docs/NORTHFLANK.md).

### Phase 8: Dauerbetrieb und Monitoring

Der Hintergrund-Takt ist bewusst **opt-in** (`serve --takt` oder
`ORAKEL_TAKT=1`). Er plant Paper-Takt, Konferenz, Spider (standardmäßig alle
sechs Stunden), Intelligence, Missionen und optional die Company-Schicht. Im
laufenden Takt werden zusätzlich offene Quittungen nach Frist erinnert
(`[unternehmen] erinnerungen_intervall_minuten`).

Takt und Lauf-Warteschlange teilen sich denselben Thread (`Takt` in
`orakel/scheduler.py`): Je Runde läuft erst der Betriebstakt, dann genau ein
Auftrag aus der Warteschlange. Ohne `--takt` läuft derselbe Loop im
Sekundentakt nur für die Warteschlange, damit ein gestarteter Lauf auch ohne
Dauerbetrieb abgearbeitet wird. `python -m orakel daemon` nutzt denselben
Arbeiter-Lock und bedient die Warteschlange ebenfalls; ein parallel gestarteter
Web-Takt bleibt passiv.
Fehler erhalten einen persistenten exponentiellen Backoff; DB-, RSS- und
Speichergrenzen pausieren schreibintensive Jobs, statt den Prozess volllaufen
zu lassen. Jeder Lauf wird in `betrieb_laeufe` protokolliert.

Der Plan enthält ausserdem die tägliche SQLite-Sicherung (`sicherung`). Sie
nutzt die Online-Backup-API, prüft `PRAGMA integrity_check` und vergleicht die
Zeilenzahlen mit der laufenden Datenbank. War die Quelle während der Sicherung
unverändert, verlangt die Prüfung gleiche Zeilenzahlen. Wurde parallel
geschrieben, darf die Sicherung weniger Zeilen haben, aber nie mehr. Sie liegt
standardmässig unter `<Datenbankordner>/backups` und läuft beim ersten Takt
sowie danach alle 24 Stunden. Vor der Reserveprüfung räumt sie alte
Tagesstände (älter als `sicherung_tage`), überzählige Wochenstände und alte
Migrations-Backups auf; erst danach prüft sie den freien Platz gegen
Datenbankgrösse plus `min_freier_speicher_mb` und sichert. Reicht der Platz
trotzdem nicht, lautet die Meldung «Zu wenig Platz für die Sicherung» mit
freiem Platz, Datenbankgrösse, Reserve und dem durch das Aufräumen
freigegebenen Platz. Migrations-Backups neben der Datenbank bleiben eine
Gnadenfrist von sieben Tagen liegen; das neueste bleibt immer erhalten. Das
Ergebnis nennt unter `freigabe` je Regel (Tagesstände, Wochenstände,
Migrationsbackups) die entfernten Dateien und Bytes sowie `freigegeben_bytes`
gesamt; im Jobprotokoll stehen die Bytes je Regel als
`freigabe_tagesstaende_bytes`, `freigabe_wochenstaende_bytes` und
`freigabe_migrationsbackups_bytes`. Steuerung in `[betrieb]`: `sicherung_aktiv`,
`sicherung_ordner`
(relativ zur Datenbank), `sicherung_tage`, `sicherung_wochen`. Ergebnis und
Dauer stehen als Job `sicherung` in `betrieb_laeufe` und in der Betriebsansicht.

```bash
python -m orakel betrieb           # Plan, Backoff, Ressourcen, letzte Läufe
python -m orakel betrieb --json    # vollständige Monitoringdaten
```

Im Dashboard gibt es dafür den Punkt **Betrieb**; die geschützte API liegt
unter `GET /api/betrieb`. `/api/health` bleibt offen und nennt eine kompakte
Betriebszeile sowie die Schiffs-Kennzahlen (11 Cluster, 103 Agenten). Details
und ehrliche Grenzen:
[docs/spider/PHASE-8.md](docs/spider/PHASE-8.md).

### Fehlerüberwachung mit Sentry

Fehler aus CLI und Dashboard gehen an Sentry, sobald `SENTRY_DSN` gesetzt ist.
Die DSN kommt lokal aus der ignorierten `.env` (laden mit
`set -a; . ./.env; set +a`) und in Produktion aus den Service-Variablen
(Railway) oder `.env` (Docker Compose). Ohne `SENTRY_DSN` bleibt die
Überwachung aus. Lokal werden Tracing und Profiling mit 100 % erfasst; mit
`SENTRY_ENVIRONMENT=production` liegt der Standard bei 10 % und lässt sich
über `SENTRY_TRACES_SAMPLE_RATE` überschreiben. Logs ab WARNUNG werden
gesendet, ERROR-Logmeldungen zusätzlich als Ereignisse. `SENTRY_RELEASE` setzt
die Release-Kennung; ohne Angabe wird im Container
`RAILWAY_GIT_COMMIT_SHA` genutzt.

Für die Zuordnung zu Commits legt der Workflow
`.github/workflows/sentry-release.yml` bei jedem Push auf `main` (und manuell
für `main`) eine Sentry-Release mit dem vollständigen Commit-Hash `github.sha`
an, ordnet den Commit aus der lokalen Git-Historie zu und schließt die Release
ab. Voraussetzung ist das GitHub-Repository-Secret `SENTRY_AUTH_TOKEN` mit
Schreibrecht für Releases im Projekt `orakel`; empfohlen ist ein eigenes
Sentry-Organisations-Token nur für die CI. Ohne Secret bricht der Workflow mit
einer klaren Meldung ab. Organisation `gianluca-lb` und Projekt `orakel`
stehen fest im Workflow. Railway liefert denselben Commit aus `main` aus und
setzt ihn als `RAILWAY_GIT_COMMIT_SHA`; die Release-Kennung ist deshalb der
vollständige Hash und keine Versionsnummer.

### Warnung bei fehlgeschlagenem Betriebsjob

Geht ein Betriebsjob (`paper`, `sicherung`, `spider`, …) auf `fehler`, sendet
Orakel ein Sentry-Ereignis mit Jobname, Jobtitel, Fehlertext, Zeitpunkt des
Fehlers, Beginn der Fehlerstrecke und Versuchszahl. Das Ereignis trägt den Tag
`betrieb.job`, den Kontext `betrieb` und den Fingerprint `betrieb-job` plus
Jobname. Die erste Meldung geht sofort raus; solange der Job weiter scheitert,
höchstens einmal pro 24 Stunden. Ein erfolgreicher Lauf setzt Fehlerstrecke
und Tagesgrenze zurück, der nächste Fehler meldet sich wieder sofort. Die
Jobfehler stehen im Serverlog als Warnung mit Stacktrace, damit die
Sentry-Logging-Integration nicht bei jedem Wiederholungsversuch ein eigenes
Ereignis erzeugt. Zusätzlich zeigt das Dashboard unter der Kopfzeile auf jeder
Ansicht eine rote Warnleiste mit Jobname und «seit wann»; kompakt stehen die
Daten unter `betrieb.job_warnungen` in `GET /api/health`, vollständig unter
`GET /api/betrieb`.

Damit die Warnung auch ausserhalb der App ankommt:

1. `SENTRY_DSN` muss im Dienst gesetzt sein (Railway-Service-Variable oder
   `.env`). Ohne DSN wird nichts gesendet und `betrieb.job_warnungen` bleibt die
   einzige Warnung.
2. Im Sentry-Konto die E-Mail-Adresse bestätigen und unter **User Settings →
   Notifications** E-Mail für Issue-Alerts einschalten.
3. Im Projekt `orakel` unter **Alerts → Create Alert → Issues** eine Regel
   anlegen (z. B. «Orakel Jobfehler»): Filter Projekt `orakel` (optional
   Environment `production` oder Tag `betrieb.job`), Bedingung «A new issue is
   created», Aktion «Email» an die eigene Adresse. Soll Sentry nach dem ersten
   Ereignis täglich erinnern, eine zweite Issue-Alert-Regel mit
   Häufigkeitsbedingung anlegen (z. B. «The issue is seen more than 0 times in
   24 hours»; die Bezeichnung hängt von der Sentry-Version ab) und ebenfalls
   per E-Mail zustellen. Orakel sendet ohnehin höchstens ein Ereignis je Job
   und Tag. Alternativ die Sentry-App auf dem Smartphone installieren und
   Push-Benachrichtigungen erlauben.

Ohne Alert-Regel landet das Ereignis nur in Sentry und im Dashboard; Orakel
selbst verschickt keine E-Mails.

### Stufen-Latenz

Seit Migration 0014 misst der Betrieb vier Stufen mit echten Zeitstempeln:
**Artikel-Abruf** (RSS, je Quelle), **Intel-Weiterleitung** (Schreiben),
**Paper-Entscheidung** (ab Taktbeginn) und **Paper-Order** (Buchung).
`python -m orakel betrieb` zeigt je Stufe `n`, `p50` und `p95`; dieselben
Werte stehen unter `GET /api/betrieb` im Block `latenz`. Die Dauer kommt aus
`time.perf_counter()`; der Endzeitpunkt wird direkt am Stufenende als
UTC-Zeitstempel mit Mikrosekunden erfasst, nicht erst beim Protokollieren.
Gemessen wird die Rechenzeit im Prozess, nicht die Wartezeit bis zum nächsten
Takt. Der offene Health-Check liest für die vier Stufen höchstens die neuesten
2.000 Messungen, liefert keine Ketten und markiert eine Kürzung mit
`gekuerzt`.

Ausgewiesen werden nur echte Ketten: Artikel-Abruf bis Intel-Weiterleitung,
Crawler-Seite bis Intel-Weiterleitung und Paper-Entscheidung bis Paper-Order.
Die Paper-Kette rechnet Order-Ende minus Entscheidungsbeginn und enthält damit
auch die Lücke zwischen Entscheidung und Buchung. Die Crawler-Kette endet mit
dem Eintrag; der Commit der Transaktion ist nicht Teil der Messung. Zwischen
Intel-Weiterleitung und Paper-Takt gibt es keinen kausalen Pfad; die Kette
Artikel bis Paper-Order steht deshalb ausdrücklich als «nicht messbar» da,
statt eine Zahl zu erfinden. Werden im 24-Stunden-Fenster mehr als 20.000 Messungen geschrieben,
wertet die Übersicht die neuesten 20.000 aus und weist die Kürzung aus. Die
Messung ändert keine Handelsregel, keine Menge und keine Paper-Grenze;
`order_freigabe` bleibt unverändert `false`.

### Backoff-Fehlerfall

Der separate deterministische Fehlerfall prüft zwei aufeinanderfolgende
Spider-Fehler: 60 s Backoff, 120 s nach dem zweiten Fehler, kein Lauf bei
+180 s und ein erfolgreicher Retry bei +182 s. Ablauf und Kriterien stehen im
[Backoff-Bericht der Soak-Abnahme](docs/spider/SOAK-ABNAHME.md#23-separater-backoff-fehlerfall);
der erzeugte Rohbericht liegt nach dem Lauf unter
`artifacts/backoff-fehlerfall/report.md`.

## Was hier schon echt funktioniert

| Baustein | Zustand |
|---|---|
| Fakten-Datenbank (SQLite) | Kerzen, Validierungen, Trades, Entscheide, Ereignisse, Konto, Agentenläufe, Konferenzen |
| Datenprüfung | Lücken, Doppelungen, unmögliche Hoch/Tief, Preissprünge, Mindestmenge, Zeitrahmen-Abstand |
| Backtest | Kerze für Kerze, Ausführung zur Folge-Eröffnung, ATR-Stop, Gaps, Kommission, Slippage |
| Richter | Rollierende Walk-Forward-Fenster, versiegelter Holdout, Monte-Carlo, Nachbar-Parameter, Zufallsvergleich |
| Risiko | 1 % je Trade bis Stop, 10 % Not-Stop, max. 15 Positionen, Engagement, Bargeld, Korrelation |
| Paper-Takt | direkte SQLite-Simulation aus Kerzen; kein Broker-Aufruf, keine echten Orders |
| Agenten | 80 bestehende Agenten in 8 Abteilungen, jeder mit echter Aufgabe und Ergebnis in der DB |
| Company-Schicht | Phase 1: 103 Profile, SQLite-Queue mit Lease/Retry, Policy-Engine, Audit-Kette; Company-API für Übersicht, Agenten, Aufgaben, Details, Nachrichten, Räume und Konferenz; Agentenkommunikation mit Threads/Ack und persönliche Gedächtnisse; 2D-Agenten-Querschnitt mit 103 Räumen; Selbstlernschleife in Research (Backtest-P&L, Gewichte, Heatmap, Brain, Lernstufen), Trade-Marker in Strategien, HUD und Comms im Schiff; 3D noch nicht |
| Konferenz | 00:00 Europe/Zurich, Nachholen verpasster Termine, Protokoll im Vault |
| Wissenszentrum | Obsidian-Vault mit Frontmatter, Tags, `[[Links]]` |
| Dashboard | Orakel-Design, 12 Ansichten, Live-Polling, 2D-Agenten-Querschnitt, «Lauf starten» |
| Cockpit | Bot-Zustand, Kontostand, Gewinn/Verlust (heute, 7 Tage, 1 Monat) und offene Positionen mit letztem Kurs, alles aus SQLite |
| Dauerbetrieb | persistenter Plan, Backoff, Ressourcenlimits, Jobprotokoll, Betriebsansicht und tägliche SQLite-Sicherung mit Restore-Prüfung |

Der Richter schreibt jede Bewertung mit ihren Trades in die Fakten-DB. Läuft er über unveränderte Kerzen erneut, entsteht kein zweiter Datensatz: gleiche Konfiguration, gleiche Trades und dasselbe Urteil werden erkannt und dem aktuellen Lauf zugeordnet, wobei Erstellungszeitpunkt und Lauf gemeinsam wandern. Ein geändertes Urteil bleibt eine eigene Zeile; die frühere Bewertung wird nicht überschrieben. Sonst würde jede Auswertung dieselben Trades mehrfach zählen, und `trades` wüchse mit jedem Takt.

Seit dem Walk-Forward-Umbau prüft der Richter je Strategie und Symbol genau einen Kandidaten: den Parameter wählt er in den Trainingsfenstern selbst, statt mehrere Rasterpunkte nacheinander zu bewerten. Ein vollständiger Lauf erzeugt damit eine Zeile je Paar — mit den fünf Strategien und den zwei Symbolen des Seeds sind das zehn Zeilen. Der mitgelieferte Seed enthält noch die acht Zeilen des Laufs vom 26.11. (vier Strategien); ein neuer Lauf ergänzt `trend_regime` je Symbol. Ältere Stände mit 24 Zeilen stammten aus dem Raster, das je Strategie zwei bis vier Punkte einzeln bewertete.

Seit Migration 0015 trägt jede vom Richter neu gespeicherte Bewertung einen **Prüfpass**: Datenfingerabdruck, Zeitraum, Kerzenzahl, Config-Hash, Commit und Strategieversion. Er wird beim Speichern geschrieben und mit `python -m orakel validierung --pruefen <id>` rein lesend nachgerechnet; eine veränderte oder gelöschte Kerze im Zeitraum liefert Exitcode 1. Der Lesebefehl öffnet die Datenbank mit `mode=ro` und wendet keine Migration an. Regeln, Feldnamen und Abnahmekriterien stehen in [docs/EVIDENZ-SCHEMA.md](docs/EVIDENZ-SCHEMA.md). Bestandszeilen und Seed-/Fixture-Zeilen ohne Prüfpass gelten ausdrücklich nicht als belegt.

Das **Holdout-Protokoll** (Migration 0016) hält seit Dezember 2026 jede Öffnung des versiegelten Holdouts in `holdout_zugriffe` fest: Lauf, Symbol, Strategie, Parameter-Hash, Datenfingerabdruck, Zweck, Zeitpunkt und Ergebnis, auch wenn die Prüfung mit einem Fehler endet. Die Zeile entsteht beim Öffnen mit `validierung_id = NULL` und vorläufig `ergebnis = 'fehler'`, wird nach der Prüfung abgeschlossen und nach dem Speichern an die Validierung gebunden; ist sie nicht schreibbar, gilt der Holdout als nicht belegt. Der Strategie-Bericht nennt die Zahl der Öffnungen getrennt nach Pipeline und Bericht. Der **Holdout-Bericht** (`python -m orakel holdout --bericht --db <pfad>`, auch `GET /api/holdout/bericht`) zählt die Öffnungen je Familie und warnt ab fünf Öffnungen; er blockiert nichts.

Im Seed besteht keine Strategie: alle acht Kandidaten sind abgelehnt, die Auswahl ist leer. Die Ansichten sind darauf vorbereitet und verlangen keine gewählte Strategie. Die Übersicht nennt «0 ausgewählt» und «Keine Strategie ausgewählt»; die Strategien-Ansicht schreibt «Der Richter hat keine Strategie freigegeben. Deshalb wird nicht gehandelt.»; das Lab listet die acht abgelehnten Kandidaten mit Begründung, Kennzahlen und Kurve, und ein leerer Filter (etwa «Bestanden») erklärt im Detail, warum dort nichts steht; die Labor-Abteilung des Raumschiffs und der Betrieb zeigen weiterhin ihre Agenten und Jobs aus SQLite. Fehlende Grundlagen bleiben leer — es werden keine Kurven, Kennzahlen oder Auswahlen ergänzt. Der Seed ist ein Ein-Lauf-Stand: Er enthält nur die Zeilen des Laufs vom 26.11.; Ereignisse, Konferenzprotokolle, Agentenläufe, Konto, Paper-Tick sowie Spider- und Intel-Daten älterer Läufe entfernt `orakel-seed --ein-lauf` beim Neuaufbau. Die Konferenz-Ansicht zeigt deshalb «Noch keine Konferenz abgehalten», die Ereignisliste nur den Abschluss des letzten Laufs. Den aus dem Seed reproduzierbaren Strategie-Befund hält [docs/STRATEGIE-BEFUND.md](docs/STRATEGIE-BEFUND.md) fest.

### Navigation und Deep-Links

Die zehn Sidebar-Bereiche sind echte Links mit stabilen Hash-Routen, etwa
`#/lab` oder `#/spider`. Ein direkter Aufruf oder ein Reload öffnet den
gewählten Bereich; Zurück und Vorwärts folgen dem Browser-Verlauf. Der aktive
Eintrag trägt `aria-current="page"`, der Dokumenttitel nennt den Bereich, und
nach einem Wechsel liegt der Fokus auf dessen Überschrift. Der Skip-Link
«Zum Inhalt» ist die erste Tastaturstation und springt zu `main#inhalt`.
Danach folgen die Aktion der Kopfzeile, die zehn Sidebar-Links und der
Hauptinhalt; kein ausgeblendeter Link und kein unsichtbares Bedienelement
wird per Tab fokussiert. Unbekannte oder nicht sichtbare Bereiche fallen
auf «Übersicht» zurück.
Auf schmalen Viewports hält die Navigation den aktiven Eintrag automatisch
im sichtbaren Ausschnitt. Per Tab und Shift+Tab bleibt auch der fokussierte
Eintrag im horizontalen Ausschnitt; ein Fokus-Scroll hält ihn aus den
Rand-Fades. Die Rand-Fades erscheinen nur in die Richtung, in der weitere
Bereiche liegen; am jeweiligen Ende und beim aktiven Eintrag entfällt die
Ausblendung. Mit «Bewegung reduzieren» bleiben Fades, Scrollen und
Fokusführung unverändert; die Navigation nutzt keine Animationen oder
Übergänge. Auf Desktop bleibt die Linkliste beim
Scrollen langer Ansichten sichtbar; bei kurzen Viewports scrollt sie
intern. Ihre Höhe ergibt sich aus dem festen Layoutabstand der Sidebar
unter Kopfzeile und Banner, und der aktive Link wird auch dort sichtbar
gehalten. Bei überlaufender Desktop-Liste zeigen dezente Fades an den
Enden weiteren Inhalt an; die Liste scrollt ohne sichtbaren Scrollbalken.
Per Tab und Shift+Tab bleiben die fokussierten Links in der Liste und im
Viewport sichtbar; ein Scroll-Abstand hält Fokusrahmen aus den Fade-Zonen.
Im Querformat wird die Navigation beim Verlassen des Raumschiffs wieder
geöffnet.

Der Browser-Test dafür ist
`node scripts/pruefe-sidebar-navigation.mjs --url http://127.0.0.1:3000`.
Er prüft die zehn unveränderten Einträge, Deep-Links, Reload, den
Browser-Verlauf, `aria-current`, Skip-Link, die Fokusführung, die
responsive Sichtbarkeit, die richtungsabhängigen Ränder, die mitscrollende
Desktop-Sidebar auf langen Ansichten, den aktiven Link bei
1280/1024 × 500 px (Deep-Link und Zurück), echte Resize-Übergänge
1024 × 500 → 1280 × 800 → 1024 × 500, Tab und Shift+Tab durch alle zehn
Links bei 1024/1280 × 500 px mit sichtbarem Fokus in Liste und Viewport
sowie bei 360/768 px im horizontalen Ausschnitt und ausserhalb der
Rand-Fades, die vollständige Tab-Reihenfolge bei 360/1024 px (Skip-Link,
Kopfzeilen-Aktion, zehn Sidebar-Links, Hauptinhalt) ohne ausgeblendete
oder unsichtbare Stopps, den Querformat-Grenzfall 901 × 500, eine explizite
Header-Höhenänderung, Überlauf und beide Enden der vertikalen
Scroll-Affordanz, das Verhalten bei reduzierter Bewegung (Fades,
Scrollen, Fokus, keine Animationen oder Übergänge) sowie das
Querformat-Verhalten.

Der Holdout ist der letzte Datenblock und wird erst nach der Walk-Forward-Auswahl einmal geöffnet; scheitert er, gibt es keinen Ersatzkandidaten. Im Lab zeigt ein Chart die aggregierte Kapitalkurve der Testfenster; beim Überfahren nennt ein Tooltip Kapitalstand, Veränderung seit dem Start in Prozent, Datum sowie den bisherigen Höchststand mit Abstand in Prozent; per Tastatur (Tab, Pfeiltasten, Home/Ende) ist dieselbe Anzeige erreichbar. Solange der Tastaturfokus im sichtbaren Lab-Detail liegt, pausiert der Auto-Refresh nur den Ansichts-Render, damit die Anzeige beim Ablesen nicht neu aufgebaut wird; Daten und Kopfzeile werden weiter aktualisiert; ein Status in der Listenkopfzeile (`#labNeu`, höfliche Live-Region) zeigt «Neue Daten verfügbar», und beim Verlassen des Details wird sofort neu gezeichnet statt auf den nächsten Takt zu warten. Ein Fokus auf der Lab-Liste oder einem anderen Lab-Element blockiert den Render nicht; ein ausgeblendetes Lab ebenfalls nicht. Der Refresh baut die Liste nicht neu auf: Vorhandene Einträge werden über eine stabile Kandidatenkennung in die neue Reihenfolge gebracht, Auswahl, Fokus und Scrollposition bleiben erhalten. Jede Kandidatenzeile hält Symbol, Strategie und Parameter links sowie Urteil und Profit Factor rechts; bei schmaler Breite schrumpft der linke Block, und wenn beide Spalten nicht mehr nebeneinander passen, rückt die Statusspalte rechtsbündig unter den Text. Der Acht-Sekunden-Takt startet keinen zweiten Aufruf, solange eine Antwort läuft, pausiert im Hintergrundtab und lädt beim Zurückkehren sofort nach. Dort und in der Strategien-Ansicht lässt sich zudem bei jedem Kandidaten die Liste der Walk-Forward-Fenster aufklappen: Trainings- und Testblock, gewählter Parameter, Trades, Profit Factor und Netto je Fenster.

Der isolierte [Monte-Carlo-Perturbationstest](docs/ROBUSTHEIT.md) prüft einen bereits festgelegten Kandidaten zusätzlich gegen kleine Preis- und Parameteränderungen. Er ist nicht Teil des Richters und ändert weder Risiko noch Paper-Sperre.

Der H1-Retest mit bestätigtem Retest und Re-Entry-Sperre ist als [Signalplan und H1-Strategie](docs/H1-RETEST.md) im Backtest umgesetzt. Die [bestätigte Kurzfassung mit den offenen Backtest- und Paper-Punkten](docs/H1-RETEST-SPEZIFIKATION.md) hält den Entscheidungsstand fest. Die H1-Parameter stehen im `[research]`-Raster; die Strategie wird nur bei `richter_zeitrahmen = "H1"` aktiv und bei M15 nicht mitbewertet. Richter, Risikogrenzen und Paper-Sperre bleiben unverändert.

Das Cockpit oben in der Übersicht zeigt vier Zahlen aus derselben Datenbank: Bot-Zustand (letzter Paper-Takt, Risikostopp), Kontostand, Gewinn/Verlust und offene Positionen. Der Zeitraum lässt sich zwischen heute, 7 Tagen und 1 Monat umschalten; «heute» beginnt um 00:00 Uhr Europe/Zurich, und der Verlauf ist auf 120 Punkte ausgedünnt. Fehlt eine Grundlage, steht «–», und ein leerer Verlauf wird als solcher benannt. Als «steht» gilt der Bot, wenn seit drei Takten (mindestens drei Minuten) kein Paper-Takt mehr lief; ein gesetzter Risikostopp hat Vorrang und zeigt seinen Grund. Die offenen Positionen erscheinen darunter mit Einstieg, letztem M15-Kurs, Stop und unrealisiertem Ergebnis.

## Kursdaten aus MT5

In MT5 das Symbol im gewünschten Chart öffnen, `Bars` (Strg+B) → `Save as`
und als CSV speichern. Der Import erkennt Tabulator, Semikolon und Komma;
mehrere Dateien dürfen Teilzeiträume sein:

```bash
# ein Block, Symbol und Zeitrahmen aus dem Dateinamen (EURUSD_M15.csv)
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15.csv

# mehrere Jahre in Blöcken; überlappende Zeitstempel werden ersetzt, nicht doppelt gezählt
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15_2020.csv daten/EURUSD_M15_2021.csv daten/EURUSD_M15_2022.csv

# Serverzeit des Brokers nach UTC umrechnen (Sommerzeit inklusive)
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15.csv --server-zeitzone Europe/Athens

# oder mit festem Broker-Versatz, wenn der Server keine Sommerzeit kennt (z. B. UTC+3)
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15.csv --server-versatz-stunden 3

# ohne Zeitrahmen im Dateinamen: Symbol und Rahmen vorgeben (nur bei einer Datei)
.venv/bin/python -m orakel daten --csv daten/export.csv --symbol EURUSD --zeitrahmen M15

# nur frische Dateien: eine zu alte jüngste Kerze wird vor dem Schreiben abgelehnt
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15.csv --frisch

# eigene Frischegrenze statt der Grenze aus config.toml
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15.csv --frisch --max-alter-stunden 6

# danach der vollständige Lauf: Research → Richter → Risiko → Plan
.venv/bin/python -m orakel pruefen
```

Jede CSV wird über ihre SHA-256-Prüfsumme und ihr Ziel (Symbol, Zeitrahmen,
Zeitzone und Broker-Versatz) genau einmal gebucht. Ein erneuter Import
derselben unveränderten Datei wird übersprungen und endet mit Exit-Code 0;
eine geänderte Datei hat eine neue Prüfsumme und wird wieder importiert. Die
Buchungen stehen in der Tabelle `datenimporte`, damit ein abgebrochener oder
wiederholter Transport nicht zu doppelten Importen führt. Die Frischeprüfung
prüft die jüngste Kerze **der Datei** gegen `max_kurs_alter_stunden_<tf>` bzw.
den Rückfall `max_alter_tage`; mit `--frisch` wird eine zu alte Datei vor dem
Commit abgelehnt und schreibt keine Kerzen. Historische Blöcke werden ohne
`--frisch` weiterhin importiert; danach prüft der Befehl wie bisher die
zusammengeführte Reihe.

Unterstützte Spalten (Groß-/Kleinschreibung egal, mit oder ohne spitze Klammern):

| MT5-Kopfzeile | Bedeutung | Pflicht |
|---|---|---|
| `<DATE>` + `<TIME>` (auch `date` + `time`, `datum` + `zeit`) | Zeitstempel, getrennt oder in einer Spalte (`datetime`) | ja |
| `<OPEN>` `<HIGH>` `<LOW>` `<CLOSE>` (auch `open`, `high`, `low`, `close`, `eröffnung`, `hoch`, `tief`, `schluss`) | Kurse | ja |
| `<TICKVOL>` (auch `tickvol`, `volume`, `volumen`, `vol`) | Volumen; fehlt die Spalte, steht 0 | nein |
| `<VOL>`, `<SPREAD>` | echtes Volumen und Spread | werden ignoriert |

Zeitstempel: MT5 schreibt `YYYY.MM.DD HH:MM[:SS]`, zusätzlich wird ISO 8601 mit
Uhrzeit gelesen. Eine Tag/Monat-Vertauschung wird nicht geraten, und ein Datum
ohne Uhrzeit wird abgelehnt (daraus würde eine falsche Mitternachtskerze) —
unbekannte Formen brechen mit Meldung ab.

MT5 exportiert Serverzeit ohne Zeitzone. Ohne Zonenangabe in Konfiguration und
CLI gilt sie als UTC. In der mitgelieferten `config.toml` ist für die
MetaQuotes-Demo `[daten] server_zeitzone = "Europe/Athens"` gesetzt; mit
`--server-zeitzone Europe/Athens` (oder `[daten] server_zeitzone` in
`config.toml`) wird sie als Ortszeit dieser IANA-Zone gelesen und nach UTC
umgerechnet — inklusive Sommerzeitwechsel über mehrere Jahre. Bei der
Rückstellung im Herbst wiederholen sich Uhrzeiten: Die frühere Fassung gilt als
Sommerzeit, die spätere als Standardzeit, sodass beide Stunden erhalten bleiben.
Eine absteigend sortierte Datei dreht diese Reihenfolge; der Import erkennt die
Richtung am ersten und letzten Zeitstempel und ordnet die Fassungen entsprechend
zu. Besteht eine Datei nur aus dem Herbstpaar, sind erster und letzter
Zeitstempel gleich; dann ist keine Richtung erkennbar und der Import nimmt
aufsteigend an (Sommerzeit zuerst). Das gilt innerhalb einer Datei; wird die
wiederholte Stunde über zwei Dateien verteilt, greift die Dublettenregel. Führt
der Broker dauerhaft einen festen Versatz ohne Sommerzeit, verschiebt
`--server-versatz-stunden 3` (oder
`[daten] server_versatz_stunden` in `config.toml`) die Serverzeit um drei
Stunden nach UTC; negative Werte sind erlaubt. Als Kurzform akzeptiert der
Import auch `--server-versatz +03:00` oder `--server-versatz -05:00`
(negativ auch mit Gleichheitszeichen: `--server-versatz=-05:00`); die Angabe
schliesst `--server-zeitzone` und `--server-versatz-stunden` aus. Zone und fester Versatz zusammen werden mit
einer Meldung abgelehnt, weil sonst unklar wäre, welche gilt. Preise brauchen einen Dezimalpunkt; `1,035` wird
abgelehnt statt still zu fehlen. Doppelte Zeitstempel gewinnen mit der letzten
Zeile, die Reihe wird aufsteigend sortiert. Kodierung: UTF-8 (auch mit BOM)
oder cp1252. Grosse Dateien (mehrere Jahre M1) werden tageweise blockweise
gelesen und in einer Transaktion geschrieben: Der Speicherbedarf beim Lesen und
Schreiben bleibt flach, bei einem Fehler bleibt die Datei unverändert, und
geprüft wird weiterhin die zusammengeführte Reihe. Die Datei muss nach Datum
und innerhalb eines Tages chronologisch sortiert sein (auf- oder absteigend).
Bei der Herbst-Rückstellung ist genau ein Rücksprung um die wiederholte Stunde
erlaubt. Alle Tagesläufe müssen dieselbe Richtung haben. Verschränkte Tage,
gemischte Tagesrichtungen oder anders gemischte Zeilen innerhalb eines Tages
brechen mit einer Meldung ab, statt die Herbststunden falsch zuzuordnen.

Zeitrahmen: importiert werden `M1`, `M5`, `M15`, `H1`. Der Zeitrahmen wird
an beliebiger Stelle im Dateinamen erkannt (`EURUSD_H1_2020.csv`,
`EURUSD_2020_H1.csv`) oder über `--zeitrahmen` gesetzt; ein Jahres-Suffix wie
`2020` wird ignoriert. Unbekannte Zeitrahmen-Tokens wie `H4` werden mit Meldung
abgelehnt, statt still als M15 gelesen zu werden. **Paper liest M15**; der
Richter bewertet `[basis] richter_zeitrahmen` (Standard `M15`, z. B. `H1`).
`bars_pro_jahr` gilt für M15 und wird für andere Zeitrahmen umgerechnet (H1:
6240 statt 24 960); `min_kerzen` folgt derselben Basis (H1: 300 statt 1200).
Der Ordner-Import über `[basis] datenquelle = "csv"` liest `daten/*.csv`,
importiert M15 und den Richter-Zeitrahmen; bekannte, nicht benötigte
Zeitrahmen werden mit Ereignis im Protokoll übersprungen. Ein unbekannter
Zeitrahmen bricht den Ordner-Import vor dem ersten Schreiben ab. Der Import
läuft in einer gemeinsamen Transaktion: `datenquelle = "csv"` wird erst nach
bestandener Reihenprüfung gesetzt, und ein Fehler in einer Datei rollt alle
Dateien dieses Imports zurück. Ist der Ordner leer, bricht der Lauf ohne
vorhandene Datenbankkerzen mit Meldung ab, statt synthetische Kerzen zu
erzeugen; vorhandene Datenbankkerzen werden mit einer Warnung weiterverwendet.
Der Ordner-Import nutzt dasselbe Prüfsummen-Register wie `daten --csv`: Eine
unveränderte Datei wird beim nächsten Lauf übersprungen, eine geänderte Datei
erhält eine neue Prüfsumme und wird wieder importiert. Mit
`orakel pruefen --frisch` (oder `--max-alter-stunden`) gilt auch hier das
Frische-Gate: Ist die jüngste Kerze der zusammengeführten Reihe je Symbol und
Zeitrahmen älter als
`max_kurs_alter_stunden_<tf>` bzw. `max_alter_tage`, wird der gesamte
Ordner-Import vor dem Commit abgelehnt und zurückgerollt. Ohne `--frisch` wird
eine Überschreitung nur als Warnung protokolliert und blockiert den Lauf nicht.
Die Frischegrenzen bleiben
je Zeitrahmen getrennt (`max_kurs_alter_stunden_h1` usw.), auch wenn der
Paper-Takt M15 liest.

Der Import ist nicht auf `EURUSD` und `US500` begrenzt: Das Kürzel kommt aus
dem Dateinamen, etwa `GER40_M15.csv`, `AAPL_M15.csv` oder `XAUUSD_M15.csv`.
Jedes Symbol mit ausreichend M15-Kerzen nimmt am Research- und Paper-Lauf
teil und erscheint mit seinem eigenen Kürzel im Dashboard. Fehlen Kerzen,
bleibt das Instrument aussen vor; es werden keine Kurse oder Trades
erfunden. Indizes, Aktien und Rohstoffe nutzen dasselbe Kostenmodell wie
andere Symbole ohne eigenes Profil.

### Direkter Abruf aus dem Terminal (Windows)

Statt von Hand zu exportieren, holt `scripts/mt5_abruf.py` die Historie direkt
aus dem laufenden Terminal. Das Paket `MetaTrader5` gibt es nur für Windows
(64-Bit-Python), es spricht per IPC mit dem Terminal und steht deshalb bewusst
nicht in `requirements.txt`:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install MetaTrader5
.\.venv\Scripts\python.exe scripts\mt5_abruf.py --symbol EURUSD --zeitrahmen M15 --von 2020-01-01
```

Geschrieben wird die Datei daten/EURUSD_M15.csv im selben Format wie `Save as`
(`<DATE> <TIME> <OPEN> …`), monatsweise abgefragt, überlappend zusammengeführt
und aufsteigend sortiert.
Zusammengeführt wird nur, was in Zeit und Werten gleich ist — die doppelte
Stunde der Herbst-Rückstellung bleibt deshalb vollständig erhalten.
Tick-Daten holt derselbe Abruf mit `--format ticks`:

```powershell
.\\.venv\\Scripts\\python.exe scripts\\mt5_abruf.py --symbol EURUSD --format ticks --von 2025-01-01
```

Geschrieben wird die Datei daten/EURUSD_ticks.csv mit
`<DATE> <TIME> <MSEC> <BID> <ASK> <LAST> <VOLUME> <VOLUME_REAL> <FLAGS>`,
ebenfalls monatsweise abgefragt, aufsteigend nach Serverzeit und Millisekunde
sortiert und von exakten Dubletten befreit. `--zeitrahmen` gilt nur für Kerzen;
ohne `--format` entsteht unverändert das Kerzen-CSV. Die Tick-Datei ist ein
eigenes Archivformat und wird von `orakel daten --csv` nicht gelesen.

Danach wie oben importieren, inklusive `--server-zeitzone` oder
`--server-versatz`. Voraussetzung: Das
Terminal läuft, ist angemeldet und das Symbol steht im Market Watch;
Zugangsdaten braucht das Skript nicht, und es gibt keinen Weg zu einer Order.

Broker-Symbole mit Suffix werden nicht automatisch umbenannt. Die explizite
Zuordnung steht in `[daten.symbol_map]` (zum Beispiel `EURUSDm = "EURUSD"`)
und gilt für den CSV-Import und den HTTPS-Transport. Ohne Eintrag bleibt der
Broker-Name unverändert. Die Orderplanung (`orakel/kern/mt5_orders.py`) prüft
Volumenschritt, Stop-Level und Risikobudget und baut einen MT5-Request, sendet
ihn aber nie; die Paper-Sperre bleibt bestehen. Details und die ehrliche
Abnahmelage: [docs/MT5-ORDERPFAD.md](docs/MT5-ORDERPFAD.md).

### Automatischer HTTPS-Transport zum Server

Der Server-Endpunkt `POST /api/daten/import` ist gemergt.
Der Windows-Client und der Task-Scheduler sind implementiert; die
Inbetriebnahme mit echtem MT5 steht noch aus. Der Windows-Client sendet im
Standardmodus abgeschlossene Tagesblöcke (`--once`) und mit `--intraday`
aktuelle M15-Schnappschüsse des laufenden Server-Handelstags; der Scheduler
registriert dafür einen eigenen Intraday-Task und einen versetzten
Intraday-Wächter, der nur in der Handelssitzung und nicht im Schlaf prüft.
Frischegrenze,
Bootstrap-Marker, Datenqualität und Paper-Sperre bleiben für beide Wege
unverändert. Anleitung: [docs/TRANSPORT-WINDOWS.md](docs/TRANSPORT-WINDOWS.md).

Der Endpunkt nimmt rohe MT5-CSV-Daten als `text/csv` oder
`application/octet-stream` an. Er ist standardmässig deaktiviert und braucht
folgende Server-Variablen (Railway: Service-Variablen, lokal: `.env`):

| Variable | Bedeutung |
|---|---|
| `ORAKEL_TRANSPORT_AKTIV` | `1` aktiviert den Endpunkt; ohne `1` antwortet er `503` |
| `ORAKEL_TRANSPORT_TOKEN` | langer, zufälliger Bearer-Token (mindestens 32 Zeichen); niemals ins Repository |
| `ORAKEL_TRANSPORT_KEY_ID` | erwartete `X-Orakel-Key-Id`, z. B. `windows-1` |
| `ORAKEL_TRANSPORT_SYMBOLE` | optionale Allowlist, kommagetrennt (z. B. `EURUSD,US500`); ohne Angabe gelten die bereits in der DB vorhandenen Symbole |
| `ORAKEL_TRANSPORT_MAX_MB` | maximale Upload-Grösse in MiB (Standard 5) |

Pflicht-Header:

```text
Authorization: Bearer <ORAKEL_TRANSPORT_TOKEN>
X-Orakel-Key-Id: windows-1
X-Orakel-Content-SHA256: <SHA-256 des Bodys, 64 Hexzeichen>
X-Orakel-Dateiname: EURUSD_M15_20251126.csv
Content-Type: text/csv
```

Der Dateiname muss `SYMBOL_TF_JJJJMMTT.csv` entsprechen; erlaubt sind `M15`
und der konfigurierte Richter-Zeitrahmen (`[basis] richter_zeitrahmen`). Der
Server berechnet den SHA-256 selbst und vergleicht ihn mit dem Header. Er
akzeptiert regulär nur serverseitig bekannte Reihen mit gültigem
Bootstrap-Marker; das kann ein abgeschlossener Tagesblock oder ein aktueller
M15-Schnappschuss desselben Tages sein. Auch ein Teilblock durchläuft die
Prüfung der gesamten zusammengeführten Reihe samt Frischegrenze; ohne
Bootstrap-Marker antwortet der Endpunkt weiter mit `409 bootstrap_erforderlich`.
Eine exakt gebuchte Datei darf nach Totalverlust ausnahmsweise ihren eigenen
Block reparieren (siehe unten). Die Datei wird zuerst als `.part` unter
daten/inbox/ geschrieben und erst nach erfolgreichem Import nach
daten/SYMBOL_TF_JJJJMMTT.csv verschoben; bei einem Fehler bleiben Kerzen und
Ledger unverändert.

Vor dem ersten automatischen Upload die Historie kontrolliert über die CLI
importieren und den Bootstrap-Marker setzen:

```bash
.venv/bin/python -m orakel daten --csv daten/EURUSD_M15_2020.csv daten/EURUSD_M15_2021.csv
.venv/bin/python -m orakel pruefen --frisch
.venv/bin/python -m orakel transport-bootstrap --symbol EURUSD --zeitrahmen M15
```

Ohne Marker antwortet der Endpunkt mit `409 bootstrap_erforderlich`. Der
Marker wird bei einer materiell verkürzten Kerzenreihe ungültig; ein Duplikat
prüft zusätzlich den Ledger gegen die tatsächlichen Kerzen und importiert den
Block bei fehlenden Zeilen erneut. Nach einem Totalverlust darf eine exakt
gebuchte Datei ihren eigenen Block auch dann wiederherstellen, wenn die
Gesamtreihe dadurch noch unter `min_kerzen` bleibt (etwa ein Tagesblock mit 96
M15-Kerzen). Die Antwort nennt die Teilwiederherstellung als Warnung; der
Marker bleibt ungültig und neue Deltas werden weiter mit `409` abgewiesen, bis
die Reihe die Mindesthistorie und den gespeicherten Endpunkt wieder deckt.
Erfolgreiche Importe und Ablehnungen stehen im Ereignisprotokoll; der Token
wird nie protokolliert.

Grenzen: Es kommen nur Kerzen, die das Terminal geladen hat — „Max. bars in
chart" und die Broker-Historie begrenzen die Tiefe, fehlende Bereiche werden
übersprungen statt erfunden. Der Intraday-Modus sendet nur den heutigen
M15-Block bis jetzt und nur innerhalb der bestehenden Frischegrenze (Standard
vier Stunden); ausserhalb der Handelssitzung oder bei zu alten Kerzen
überspringt er den Lauf. Verpasste oder ältere Blöcke holt er nicht nach; dafür bleibt der
Tagesblock-Transport mit seinen Prüfungen zuständig. Broker-Symbole können
abweichen (`EURUSD.a`), und der Server-Endpunkt, der Windows-Client und der
Task-Scheduler stehen bereit. Details:
[docs/TRANSPORT-WINDOWS.md](docs/TRANSPORT-WINDOWS.md).

Nach dem Import prüft der Befehl die **zusammengeführte** Reihe je Symbol und
Zeitrahmen (einzelne Blöcke dürfen kürzer als `min_kerzen` sein): Mindestzahl
Kerzen (`min_kerzen` gilt für M15 — 1200 Kerzen sind zwei Wochen — und wird für
andere Raster umgerechnet, z. B. 300 für H1), doppelte oder unsortierte Zeitstempel, unmögliches Hoch/Tief, Preise
≤ 0, Lücken über dem Dreifachen des Median-Abstands und Sprünge über
`max_sprung_pct`. Bei mehreren Jahren zeigt der Import die Kerzen je
Kalenderjahr nach UTC-Zeitstempel (`Abdeckung: 2023: 24960, 2024: 24960, …`)
und warnt, wenn
zwischen erstem und letztem Jahr ein ganzes Jahr ohne Kerzen bleibt — etwa wenn
die Broker-Historie abgeschnitten ist. Diese Warnung blockiert den Lauf nicht,
weil die vorhandene Reihe weiter verwendbar ist; die Jahresabdeckung und die
Warnung stehen auch im Datenqualitätsblock des Berichts. Trifft ein erneuter Import auf denselben
Zeitstempel mit anderen OHLC-Werten, nennt er die Zahl der abweichenden Kerzen
und ein Beispiel; ersetzt wird weiterhin, aber nicht mehr still. Der häufigste
Abstand muss ausserdem zum
angegebenen Zeitrahmen passen (M1/M5/M15/H1), damit auch Zwischenraster wie M20
oder M45 auffallen: Eine als M15 benannte H1-Datei wird mit Meldung abgelehnt,
statt still als M15 zu gelten. Geprüft wird vor dem Schreiben — die
falsch getakteten Zeilen landen gar nicht erst in der Tabelle. Die Vorprüfung
puffert zeilenbasiert höchstens 10 000 Zeilen; dünne Dateien werden vollständig
gepuffert und noch vor dem Schreiben geprüft. Wochenenden, Feiertage und
Handelspausen sind einzelne lange Abstände und verschieben den häufigsten
Abstand nicht; sie gelten nicht als Rasterfehler. Der Median bleibt nur für die
Lückenschwelle maßgeblich. Fehler und Warnungen stehen im Terminal und im Ereignisprotokoll;
bei einem Fehler endet der Befehl mit Exit-Code 1, importiert bleibt die Reihe
trotzdem.

### Datenakte und Daten-Gate je Symbol und Zeitrahmen

Jedes Paar aus Symbol und Zeitrahmen bekommt in der Tabelle `datenakten` eine
Datenakte. Sie hält Kerzen-Hash, Kerzenzahl, Zeitraum, den Qualitätsblock aus
`pruefe_daten`, die geltenden Regeln aus `[daten]` und die Importbuchungen aus
`datenimporte` fest. Eine Akte gilt nur für genau dieses Paar; ein Fehler in
einem Paar sperrt die anderen Paare nicht.

Das Daten-Gate prüft fail-closed: Ohne Akte, bei gesperrter Qualität, bei
geänderten Kerzen oder geänderten Qualitätsregeln ist das Paar gesperrt.
Es prüft die Qualität bei jedem Aufruf neu an der aktuellen Kerzenreihe und
vergleicht die SQL-Spalten der Akte mit ihrem JSON; Widersprüche oder
ungültige Fehlerlisten sperren ebenfalls. Warnungen aus `pruefe_daten`
(etwa eine alte jüngste Kerze, Lücken oder
Kurssprünge) sperren nicht, weil die bestehenden Datenregeln sie ebenfalls
als Warnung führen. Die Frischeregeln des Paper-Takts, die Risikogrenzen und
`order_freigabe = false` bleiben unverändert; weder Datenakte noch Gate
enthalten Zugangsdaten oder legen Orders an.

Das Gate ist mit den Datenverbrauchspfaden verdrahtet: Pipeline (Richter,
Holdout, Validierung, Auswahl, Plan), Paper-Takt (neue Einstiege), Schattenbuch
(Vorwärtsauswertung), `strategie-bericht`, `robustheit`, Marktaufträge der
Intelligence und die Markt-Handler der Company lesen Kerzen nur bei freier
Akte. Gesperrte Paare werden übersprungen; der Grund steht im Bericht,
Ereignisprotokoll oder auf `stderr`. Ein Daten-Gate-Fehler löst im Paper-Modus
den bestehenden Risikostopp aus. Offene Paper-Positionen behalten für Stop und
Signal die unveränderten Paper-Regeln; läuft eine Bestandsposition auf einem
gesperrten Paar, sind neue Einstiege gesperrt und das Paar fließt nicht in die
Korrelation ein. Neue Einstiege benötigen eine freie Akte. Nach jedem
erfolgreichen Datenimport baut Orakel die Datenakte der betroffenen Paare
automatisch neu: der CSV-Import (`orakel daten`, auch wenn eine Datei bereits
gebucht ist), die CSV-Ordnerquelle für tatsächlich neu importierte Paare und
der HTTPS-Transport. Die Akte wird
dabei genauso geprüft wie mit `orakel datenakte`; ein Qualitäts- oder
Regelbefund sperrt das Paar weiterhin. Der Transport nennt das Ergebnis im
Feld `datenakte` der Antwort. Nach einer Kerzenänderung ausserhalb eines
Imports muss die Akte weiterhin mit `orakel datenakte` neu gebaut werden,
auch für Altbestände ohne Akte. Auch die Nexus-Prognoseprüfung liest nur
freie Paare; ohne Konfiguration prüft sie keine Marktprognosen.

```bash
# Datenakte für alle vorhandenen Paare bauen und das Gate prüfen
.venv/bin/python -m orakel datenakte

# nur ein Paar, ohne die Akte neu zu bauen
.venv/bin/python -m orakel datenakte --symbol EURUSD --zeitrahmen M15 --nur-pruefen

# vollständige Ergebnisse als JSON
.venv/bin/python -m orakel datenakte --json
```

Mit `--symbol` und `--zeitrahmen` wird auch ein Paar ohne Kerzen als gesperrte
Akte angelegt; ein einzelner Filter (`--symbol` oder `--zeitrahmen`) wählt nur
vorhandene Kerzenreihen aus.

Der Windows-Client und der automatische
Transportlauf sind implementiert; die manuelle Windows-Abnahme steht aus. Die
automatische Erkennung der Broker-Zeitzone (sie muss als IANA-Zone oder fester
Versatz angegeben werden), Tick-Daten, Dezimalkommas und eine Bewertung anderer Zeitrahmen
als M15 im Paper-Takt; der Richter kann über `[basis] richter_zeitrahmen`
auch H1 lesen, wobei `bars_pro_jahr` umgerechnet wird.

## Risikogrenzen (deine Vorgaben)

```toml
risk_per_trade_pct = 1.0     # Obergrenze bis zum Stop
max_drawdown_pct   = 10.0    # Not-Stop
max_open_positions = 15      # harter Deckel
```

Zusätzlich konservativ: 10 % Tagesverlust, 100 % Gesamtengagement (kein Hebel),
20 % max. Positionsgrösse und 10 % Mindest-Bargeld. Die 1 % sind eine
**Obergrenze**, keine Zielgrösse: Bei einem engen Stop erlaubte das Risikobudget
deutlich mehr Stück, der 20-%-Deckel lässt aber höchstens ein Fünftel des
Kontos als Nominal zu. Ohne Hebel hängt die tatsächliche Risikohöhe deshalb am
Stop: 0.5 % Stop-Abstand ergeben 0.1 %, 1 % ergibt 0.2 %, 2 % ergeben 0.4 % des
Kontos. Die vollen 1 % erreicht eine Position erst ab etwa 5 % Stop-Abstand;
mehr als 1 % sind nie möglich.

## Kostenmodell

Das Instrument wählt Modell und Pip-Grösse: `orakel/kern/kosten.py` leitet die
Klasse aus dem Symbol ab. Nur Devisenpaare haben ein Profil (zwei bekannte
Währungscodes; Broker-Suffixe wie `EURUSDm`, `EURUSD_RAW` oder `EURUSD.pro`
werden ignoriert, JPY-Paare enden auf `JPY`): EURUSD rechnet mit 0.0001 je Pip,
USDJPY mit 0.01.
Indizes wie `US500` haben kein Profil und laufen wie andere unbekannte Symbole
über `[kosten]`. Backtest und Paper-Takt nutzen dieselbe Formel:

- `stueck` (Standard): Kommission je Stück, mindestens `min_commission` — für
  Aktien und andere Stück-Instrumente.
- `spread`: halber quotierter Spread je Seite, also `menge × spread_pips ×
  pip_groesse / 2` — für Devisen und andere Symbole mit `modell = "spread"`.
  Eine Kommission fällt dabei nicht an.

Beispiel EURUSD: 1 Pip = 0.0001, Spread 1.0 Pip. Bei 18'500 Einheiten kostet
eine Seite 0.93 USD. Das Stück-Modell mit 0.005 je Einheit verlangte 92.50 USD
je Seite, rund 46 Basispunkte — damit wäre jede Forex-Strategie nach Kosten
unrentabel. Der Spread fällt in der Kurswährung des Paares an: Bei USDJPY sind
die 92.5 JPY je Seite durch den Kurs zu teilen, bei 157 also rund 0.59 USD;
EURUSD notiert bereits in USD und bleibt bei 0.93. Für Paare ohne Kurs zur
Kontowährung (etwa EURGBP bei USD-Konto) bricht die Kostenrechnung mit einer
Meldung ab, statt eine falsche Währung zu buchen. `[kosten]` (inklusive
`modell`) gilt als Rückfall für unbekannte Symbole wie Aktien und Indizes; nur
Devisenpaare bringen ihr Profil mit, für sie muss in `config.toml` nichts je
Symbol eingestellt werden.

Optional bucht `finanzierung_bps_pro_tag` Finanzierungskosten pro UTC-Kalendertag
auf das Einstiegsnotional; der Default ist `0` (deaktiviert). Die Kennzahl
`finanzierung` steht im Backtest-Ergebnis getrennt von `gebuehren`. Der Bericht
führt den Tagessatz additiv unter `kosten.finanzierung_bps_pro_tag`; Lab und
Strategien zeigen die gebuchten Finanzierungskosten getrennt von den Gebühren.
Das Berichtsschema bleibt bei 2, neue Felder sind für bestehende Leser additiv.

## Aufbau

```
orakel/
  config.py      Konfiguration + Risikogrenzen
  db.py          Fakten-Datenbank (einzige Wahrheit)
  data.py        CSV-Import, Datenprüfung, synthetische Kerzen
  strategies.py  Bausteine + freigegebenes Parameter-Raster
  backtest.py    Kerze-für-Kerze-Engine
  metrics.py     Kennzahlen
  judge.py       Richter (keine KI)
  risk.py        Risikomanager + Positionsgrösse
  agents.py      Roster, Aufgaben, Mitternachtskonferenz
  knowledge.py   Obsidian-Vault
  report.py      Bericht im Schema 2 (dein Dashboard-Format)
  pipeline.py    kompletter Lauf
  web.py         FastAPI + Dashboard
tests/           Risiko, Backtest, Daten, Bericht
```

## Noch offen (nächste Phasen)

1. **Echte Daten**: CSV-Import und direkter Abruf aus dem Terminal auf deinem
Windows-Rechner stehen (siehe [Kursdaten aus MT5](#kursdaten-aus-mt5)); der
HTTPS-Endpunkt mit Bootstrap und Ledger-Reconciliation steht; der
Windows-Client und der Task-Scheduler stehen; die manuelle Windows-Abnahme steht aus.
2. **Spider Intelligence**: Netz-Recherche mit Quellenprüfung, robots.txt und Limits.
3. **3D-Ausbau**: begehbare Decks und First-Person-Navigation sind zurückgestellt;
   die aktuelle 2D-Welt ist umgesetzt und an echte Daten gekoppelt.
4. **Dauerbetrieb aktivieren**: Der 24-Stunden-Soak ist noch nicht abgeschlossen.
   Ablauf und Abnahmekriterien stehen in
   [SOAK-ABNAHME.md](docs/spider/SOAK-ABNAHME.md). Der externe Watchdog ist in
   `.github/workflows/watchdog.yml` angelegt und prüft nach dem Push auf `main`
   den Takt alle fünf Minuten. Vorübergehende Abruffehler wiederholt er bis zu
   dreimal mit 45 Sekunden Zeitlimit und trennt sie von einem stehenden Takt.
5. **Selbstlernen**: Auswertung abgeschlossener Backtest-Trades aus Validierungen und Richter-Ergebnisse ist additiv umgesetzt (`orakel/company/learning.py`, Gewichte nur als Rangfolge unter bestandenen Kandidaten). Eine breitere Fehleranalyse je Trade bleibt offen; Richter und Risikogrenzen werden nicht verändert.

## Grundsätze im Code

- Kein Look-Ahead: Signal an Kerze *i*, Ausführung zur Eröffnung von *i+1*.
- Kosten und Slippage in jedem Backtest.
- Der Richter ist fest verdrahtet; keine KI ändert seine Regeln.
- Jede Zahl im Dashboard stammt aus SQLite — nichts wird geschätzt oder erfunden.

## Aktueller Messstand

Die folgenden Zahlen stehen zusätzlich im [Review-Dossier](docs/REVIEW-DOSSIER.md).
Die Tabelle erzeugt `scripts/generiere_messzahlen.py` aus JUnit- und
Coverage-Bericht; der Coverage-Job der CI prüft sie. Den Windows-Wert
prüft zusätzlich der wöchentliche Workflow `Windows-Messung`.

`scripts/pruefe_doku_drift.py` vergleicht beide Tabellen; eine Abweichung ist
Drift und wird mit Datei und Zeile gemeldet.

| Kennzahl | Wert |
|---|---|
| Tests | **1.920 bestanden** |
| Python-Zeilen | 111.183 |
| Statements gesamt (`orakel/` + `scripts/`) | 35.218 |
| Coverage gesamt (Linux) | **72,38 %** |
| Coverage gesamt (Windows/lokal) | **72,43 %** |
| Coverage der vier Kernmodule zusammen | **93,97 %** |
| Versionierte Dateien (Mess-Commit) | 522 |
| Python-Dateien | 275 |
| Testdateien | 133 |
| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | 26 / 17 |

Der Linux-Wert **72,38 %** stammt aus dem CI-Coverage-Lauf am 02.01.2027
(Ubuntu 24.04, Python 3.12.16) mit denselben Coverage-Optionen für `orakel/`
und `scripts/` wie im Coverage-Job. Der Windows-Wert **72,43 %** und die
übrigen Zahlen stammen aus der Windows-Messung der CI am 02.01.2027
(Arbeitsstand dieses Pull Requests, ohne `daten/` und `artifacts/`). Die Testzahl zählt
die dort bestandenen Tests; 18 Integrationstests werden ohne `daten/` und
`artifacts/` übersprungen (1.938 gesammelt, 1.920 bestanden).

## Qualitätstor

Drei eigene CI-Jobs prüfen den Code: `ruff` (blinde Fänge `BLE001`, stille
Fehlerschlucker `S110`, Sicherheitsregeln `S`), `mypy` für die vier
Kernmodule (`paper`, `risk`, `backtest`, `judge`) und die vier Evidenzmodule
(`evidenz`, `holdout`, `evidenz_takt`, `experimente`) sowie `Coverage
Handelskern` mit einer Untergrenze von 85 % für dieselben vier Kernmodule.
Regeln, Ausnahmen für den Altbestand und die lokalen Befehle stehen in
[docs/QUALITAET.md](docs/QUALITAET.md).

## Abhängigkeits-Audit

`python scripts/pruefe_abhaengigkeiten.py` prüft die **installierten**
Python-Abhängigkeiten mit `pip-audit` gegen bekannte Sicherheitslücken. Der
Befehl ändert nichts und macht keine Upgrades. Exit 0 heißt sauber, Exit 1
bedeutet mindestens einen Fund; ein fehlendes Prüfwerkzeug endet mit Exit 2.
Lokal einmalig installieren:

```bash
python -m pip install pip-audit==2.10.1
python scripts/pruefe_abhaengigkeiten.py
```

Der eigene CI-Job `Abhängigkeits-Audit` läuft mit `continue-on-error`; ein Fund
ist als fehlgeschlagener Job sichtbar, blockiert aber die bestehenden Checks
nicht. Der Bericht nennt den Fund und die Entscheidung, ob ein reines
Patch-Update ohne Verhaltensänderung sofort erfolgt oder offen bleibt.

## Reproduzierbare Synthetik-Messung

`scripts/messe_synthetisch.py` erzeugt eine deterministische Fünfjahresreihe
und misst Import und Richterlauf getrennt (Wanduhrzeit und Spitzen-RSS) in einer
eigenen, isolierten SQLite-Datenbank. Aufruf, Isolationsgarantie und Grenzen:
[docs/BENCHMARK.md](docs/BENCHMARK.md).

## Review-Paket

`scripts/baue_review_paket.py` nimmt nur auf, was in
`scripts/review-paket-freigabe.json` freigegeben ist. Ins Paket gehören Code
(`orakel/`), Tests (`tests/`), Doku (`docs/`, `README.md`, `AGENTS.md`,
`DEPLOY.md`, `RAILWAY.md`), Prüf- und Evidenzskripte (`scripts/`), die
Konfiguration, die das Verhalten bestimmt (`config.toml`, `seed/`,
`requirements*`), die Prüfregeln (`ruff.toml`, `mypy.ini`, `.importlinter`,
`.githooks/pre-commit`), die CI-Workflows und die Deployment-Dateien
(`Dockerfile`, `docker-compose.yml`, `docker-entrypoint.sh`, `deploy/`).

### Bau und Prüfung

Die Reihenfolge ist fest; Zwischen-Builds sind nicht nötig:

```bash
python scripts/baue_review_paket.py --evidenz   # Nachweise messen, Dokumente erzeugen, Manifest und ZIP bauen
python scripts/erzeuge_review_dokumente.py      # Dokumente aus dem Manifest byte-gleich neu schreiben
python scripts/baue_review_paket.py --pruefen   # Manifest, ZIP, Dokumente und Hashes prüfen
```

Der Evidenz-Build erzeugt die Begleitdokumente vor Manifest und ZIP; nur so
stehen ihre Hashes im Manifest und die Dateien im ZIP. Der Generator liest
den fertigen Dateisatz und ändert nichts, solange der Stand aus dem Manifest
kommt. `--pruefen` bestätigt danach ohne weiteren Build Hashes, ZIP-Inhalt und
die Zahlen in den Dokumenten. Dazu gehören auch deutsche Testzahlen wie
«N bestanden» in Testzeilen (Zeilen mit «Test», «Tests» oder «Testzahl»)
aller Markdown-Dateien; sie müssen mit `EVIDENZ.json` übereinstimmen.
Verhältnisse wie «3/3 bestanden» oder «3 von 3 bestanden» zählen nicht.
Der Evidenz-Build misst ausserdem Coverage, Statements und Zeilenzahlen und
vergleicht sie mit den Tabellen im Dossier. Im CI übernimmt er den
Coverage-Bericht (`--coverage-bericht`) aus dem Coverage-Job und verlangt ihn
mit `--coverage-pflicht`; fehlt er, bricht der Lauf ab. Ohne diese Pflicht
entfällt die Coverage-Teilprüfung mit Hinweis, Zeilenzahlen werden weiterhin
geprüft. Weil einzelne Plattformzweige die Gesamt-Coverage um wenige
Hundertstel verschieben, führt das Dossier den CI- und den lokalen Wert
getrennt; geprüft wird der zur Laufzeit passende. Ein einzelner Evidenz-Build ohne anschliessende
Prüfung reicht für den Bau, aber nicht als Nachweis.

Reine Meta-Dateien bleiben draußen: `.gitignore` und `.dockerignore` regeln
Repository- und Build-Hygiene, `.env.example` ist eine Platzhalter-Vorlage (die
wirksame Konfiguration steht in `config.toml`), `railway.json` beschreibt die
Plattform und ist über `DEPLOY.md` und das Dockerfile abgedeckt. Sie stehen mit
Begründung unter `ausnahmen`, und der Bericht des Pakets weist sie aus.
`tests/test_review_paket.py` verlangt für jede Wurzeldatei entweder einen Platz
im Paket oder eine begründete Ausnahme; Code, Tests, Doku, Skripte und CI
lassen sich nicht ausnehmen.

## Doku-Prüfung

`python scripts/pruefe_doku.py` prüft die versionierten Markdown-Dateien auf
relative Links, vorhandene Überschriften-Anker, Pfade in Backticks, veraltete
Deck- und Navigationsbegriffe sowie englische Altnamen der Agentenabteilungen.
Jeder relative Pfad wird vom jeweiligen Dokument aus aufgelöst; externe URLs
werden übersprungen. Relative Links mit `#Sprungmarke` werden zusätzlich gegen
die aus Markdown-Überschriften erzeugten GitHub-Anker und explizite
`id`-Attribute in HTML-Überschriften (`<h1>`–`<h6>`) geprüft, auch reine
Sprungmarken innerhalb derselben Datei. Der Lauf schlägt fehl, wenn ein Ziel
oder ein Anker fehlt, ein alter Deck- oder Navigationsbegriff auftaucht oder
ein englischer Altname einer Agentenabteilung erscheint. Ebenso schlägt er
fehl, wenn ein Pfad in Inline-Code (Backticks) auf keine vorhandene Datei und
kein vorhandenes Verzeichnis zeigt.

Geprüft werden nur Repo-Pfade mit «/», deren erstes Segment im
Wurzelverzeichnis existiert. Reine Dateinamen, URLs, absolute Pfade,
Platzhalter, Pytest-Knoten-IDs und Pfade in Codeblöcken bleiben aussen vor,
weil sie je nach Dokument relativ oder symbolisch gemeint sind; einen
Abfrage-Anhang wie `?raw=1` trennt die Prüfung vorher ab. Satzzeichen am
Pfadende und doppelte Schrägstriche normalisiert sie, und denselben
fehlenden Pfad meldet ein Dokument nur einmal. Datiert
dokumentierte Phasen- und Plandokumente wie `docs/spider/PHASE-3.md` stehen
in einer Ausnahmeliste im Skript, weil ihre Pfade den damaligen Aufbau
beschreiben; neue datierte Dokumente kommen erst hinein, wenn sie alte
Pfade nennen. Dasselbe gilt für einen Pfad, den ein Dokument ausdrücklich
als fehlend nennt (`RAILWAY.md`). Die Erfolgszeile nennt zusätzlich die
Zahl der datierten Dokumente, die von der Pfadprüfung ausgenommen waren;
ein grüner Lauf meldet damit nicht mehr geprüft, als er geprüft hat.

Der Normallauf verlangt ausserdem mindestens einen gültigen Ankerlink; sonst
würde eine stillschweigend entfernte Sprungmarkenprüfung auffallen. Die
historischen Planungsdokumente `MASTERPLAN.md` und `RAUMBUCH.md` sind
ausgenommen, weil sie den früheren 3D-Prototyp und die damaligen Raumnamen
dokumentieren. `--negativtest` erzeugt absichtlich einen kaputten Link, drei
fehlende Backtick-Pfade, vier falsche Anker, mehrere alte Deck- und
Navigationsangaben sowie neun englische Altnamen; alles muss erkannt werden.
Der eigene CI-Job `doku` führt beide Läufe aus, sobald Markdown-Dateien oder
das Prüfskript geändert wurden; andernfalls wird er übersprungen. Zusätzlich
verlangt der Lauf, dass `README.md` die Schutz-Dokumentation
[docs/pr-schutz.md](docs/pr-schutz.md) verlinkt; sonst schlägt er fehl, damit
die Datei nicht unbemerkt verwaist.

### Doku-Drift gegen den Code

`python scripts/pruefe_doku_drift.py` vergleicht die Dokumentation mit dem
Code: CLI-Befehle und Optionen in [docs/CLI-REFERENZ.md](docs/CLI-REFERENZ.md),
die `python -m orakel`-Beispiele in dieser Datei, API-Routen und Methoden in
[docs/WEB-ROUTEN.md](docs/WEB-ROUTEN.md), die Umgebungsvariablen in
[docs/UMGEBUNG.md](docs/UMGEBUNG.md) sowie die Kopfzahlen im Dossier und in
der Tabelle «Aktueller Messstand». Jeder Befund nennt Datei und Zeile; Exit 1
heißt Drift. Der eigene CI-Job `Doku-Drift` startet zuerst den Negativtest:

```bash
python scripts/pruefe_doku_drift.py --negativtest
python scripts/pruefe_doku_drift.py
```

Der Negativtest arbeitet nur mit erfundenen Prüfdaten im Speicher und muss
eine fehlende Option, einen unbekannten Befehl, eine fehlende und eine
unbekannte Route, eine fehlende und eine unbekannte Umgebungsvariable sowie
eine abweichende README-Zahl erkennen.

### Schutz von `main`

`main` ist durch ein Repository-Ruleset geschützt: Änderungen laufen
ausschliesslich über Pull Requests, und sechs Required Checks müssen grün sein.
Die aktuelle Liste der Checks, das Skip-Verhalten der Doku-Prüfung und die
Bypass-Regeln stehen in [docs/pr-schutz.md](docs/pr-schutz.md); diese Datei ist
der verbindliche Stand und wird bei Änderungen am Ruleset mitgepflegt.

### Lokaler Pre-Commit-Hook

Der versionierte Hook `.githooks/pre-commit` startet die Doku-Prüfung, sobald
Markdown-Dateien oder `scripts/pruefe_doku.py` gestaged sind. Ist das Prüfskript
selbst gestaged, führt er zusätzlich den Negativtest `--negativtest` aus. Einmalig
im Repository aktivieren:

```sh
git config core.hooksPath .githooks
```

Ohne relevante Änderungen beendet sich der Hook sofort.

## CI-Trigger für Feature-Branches

Ein Pull Request führt den vollen Workflow `Tests` aus (`pull_request`); ein
Push auf `main` ebenfalls, damit Railway sein "Wait for CI" erkennt.
Feature-Branch-Pushes ohne offenen Pull Request starten den schlanken Workflow
`Branch-Smoke`: Er prüft Python-Syntax, Doku-Links und die Syntax der
Prüfskripte. Sobald ein Pull Request offen ist, überspringt `Branch-Smoke` seine
Prüfschritte, weil der volle PR-Lauf übernimmt – pro Commit läuft damit genau
ein vollständiger Satz Jobs.

Bewusst keine Concurrency-Cancellation zwischen Push- und PR-Lauf: Ein
abgebrochener Lauf hinterlässt `cancelled`-Check-Kontexte auf demselben
Head-Commit, die als nicht erfolgreich gelten und den Pull Request blockieren.
`Branch-Smoke` hat einen eigenen Check-Namen und ist kein Required Check; die
Job-Namen und `needs`-Ketten aus `tests.yml` bleiben unverändert.

## Manuelle iPhone-Safari-Prüfung

Für die Abnahme der Schiffsansicht auf echter Safari-Hardware:
[Checkliste für Pan, Pinch und Tippen](docs/raumschiff/IPHONE-SAFARI-CHECKLISTE.md).
Sie ergänzt den automatisierten Touch-Test und deckt Porträt, Querformat,
Safari-Seitenzoom und die Legendenbedienung ab. Der Touch-Test prüft zusätzlich den
2400-px-Grossmodus bei 1100 px Breite. Die Ergebnisse des letzten
Chromium-Emulationslaufs stehen in
[TOUCH-EMULATION.md](docs/raumschiff/TOUCH-EMULATION.md).

## Trade- und Lern-Panel-Browser-Test

`scripts/pruefe-trade-panel.mjs` prüft den Trade-Marker in Strategien und die
Heatmap in Research gegen drei echte Seed-Kopien: eine ohne offene Positionen,
eine mit genau einem Backtest-Trade und ohne Positionen sowie eine mit zwei
Paper-Positionen aus `scripts/seed_trade_panel.py`. Der Marker zeigt
ausschliesslich das Paper-Konto: Status, Equity, Cash, offene Positionen und
letzten Takt aus `/api/report`. Der einzelne Backtest-Trade der zweiten Kopie
darf weder als Zahl noch als Chart, Kürzel oder Liste erscheinen. Die belegte
Kopie enthält zusätzlich 134 Backtest-Trades; der Browser vergleicht die
Tabellenzeilen mit `cockpit.positionen`, prüft den Paper-Status, die vier
Kennzahlen, lesbare Schriftgrössen und den ehrlichen Leerzustand. Ein eigener
Zustand mit gestubtem Paper-Konto prüft Equity, Cash sowie frischen, 23 h
alten, zukünftigen, 2020er, gestoppten und fehlenden Takt; bei 240 px müssen die
Positionskarten ohne Beschnitt lesbar bleiben, ebenso ein 40-Zeichen-Symbol und
eine 60-Zeichen-Strategie. Bei 280 px und 250 % prüft er den Positionskopf auf
Wortrisse und die Karten auf Überlauf. Der
Test stellt ausserdem sicher, dass die Heatmap als `TREFFERQUOTEN-HEATMAP` mit
Prozentwerten und ohne Live-Signal-Behauptung erscheint. Der Grenzlauf prüft bei 1099 px, dass HUD und Comms im Raumschiff
ausgeblendet sind, während die Trade-Tabelle in Strategien sichtbar bleibt,
und bei exakt 1100 px, dass HUD und Comms sichtbar sind und alle sechs
Tabellenspalten sichtbar sind, nicht überlappen und die Tabelle ohne
horizontalen Überlauf in ihren Scrollbereich passt. Dabei prüft er im HUD die
vier Zellen ohne P&L, im Trade-Panel `PAPER-KONTO · 2 OFFEN`, in den Comms
`BACKTEST-TRADE` und einen Datenstatus statt `LIVE`. In Research prüft er die Karte `BACKTEST-P&L (USD)` mit der
Netto-Summe des letzten abgeschlossenen Laufs, der Gesamtsumme aller Trades,
der Gewinn-/Verlust-Aufteilung und dem kumulierten Verlauf; Beschriftung,
Basis, Wert, Meta, Gesamtsumme, Aufteilung und Kurven-Caption dürfen nicht
beschnitten werden. Die P&L stammt aus dem letzten deduplizierten
Backtest-Lauf. Außerdem prüft er beim verzögerten Lernstand den
Ladezustand, bei HTTP 500 den Fehlerzustand und nach einem fehlgeschlagenen
Neuberechnen den veralteten Stand der Karte. Zusätzlich prüft er,
dass `/` mit `Cache-Control: no-cache` antwortet und die versionierten
Asset-URLs tatsächlich geladen werden. Der Lauf ist als CI-Job
`Trade- und Lern-Panel-Test` verdrahtet; lokal werden drei Dashboards
parallel gestartet und das Skript mit `--url-leer`, `--url-chart` und
`--url-positionen` aufgerufen. Die Produktionsdatenbank wird nie verwendet;
alle drei Datenbanken entstehen als Kopien von `seed/orakel-seed.db`.

### Backtest-P&L in Research und Gesamtsumme prüfen

Die P&L-Karte in Research zeigt als Hauptzahl nur den **letzten
abgeschlossenen Lauf** aus `zustand.letzter_lauf_id`. Innerhalb dieses Laufs
werden inhaltsgleiche Validierungen (Symbol, Strategie, Schlüssel, Urteil und
Trade-Liste) einmal gezählt; die jüngste Zeile bleibt erhalten. Ist kein
Abschluss vorhanden, bleibt die Hauptzahl leer, statt ersatzweise die
Gesamtsumme zu zeigen. Fehlen zum markierten Lauf passende Validierungen,
nennt die Karte den Lauf «Unvollständiger Lauf». Daneben stehen die
Gesamtsumme aller Trades, die Aufteilung Gewinn/Verlust und der kumulierte
Verlauf aus `quellen` und `verlauf`. Die Kurve ist auf die letzten 200 Punkte
begrenzt, die Werte bleiben aber über alle Trades kumuliert. Beim Laden nennt
die Karte «Lernstand wird geladen»; bei einem API-Fehler zeigt sie «Lern-API
nicht erreichbar» oder kennzeichnet den letzten geladenen Stand als veraltet.
Das Schiff-HUD trägt diese Zahlen nicht mehr.

Der schreibgeschützte Befehl `hud-pnl` (der Name bleibt historisch) zeigt
HUD-Lauf und Gesamtsumme getrennt und
markiert `ALT` (nicht die jüngste Zeile derselben Symbol/Strategie/Schlüssel-
Kombination), `DOPPELT` (gleiche Trade-Liste wie eine andere Zeile) und
`VERWAIST` (Trades ohne vorhandene Validierung):

```bash
.venv/bin/python -m orakel hud-pnl
.venv/bin/python -m orakel hud-pnl --db seed/orakel-seed.db --alle
.venv/bin/python -m orakel hud-pnl --json
```

Der Befehl öffnet die Datenbank mit `mode=ro` und `query_only`, führt keine
Migration aus und ändert keine Zeile. `--alle` zeigt auch Validierungen ohne
Trades; ohne den Schalter erscheinen nur die Zeilen des HUD-Laufs. `HUD-Abgleich`
muss die HUD-Summe und `Gesamt-Abgleich` die Summe aller Trades exakt bestätigen.

## Widerspruch von der API bis in die Karte

`scripts/pruefe-widerspruch-e2e.mjs` prüft einen Widerspruch nicht an
injizierten DOM-Daten, sondern am echten Weg: Der Seed legt zwei gegenläufige
Meldungen über den Nexus-Pfad in einer Kopie der Seed-Datenbank an. Die
Spider-Ansicht lädt anschließend den echten `/api/nexus/status`-Response; der
Browser vergleicht Grund, Widerspruchssicherheit, Quellen und normalisierte
bp-Werte mit der gerenderten Widerspruchskarte. Erwartungen und
API-Vertragsprüfung liegen gemeinsam in `scripts/widerspruch-api-pruefung.mjs`;
`tests/test_widerspruch_api_pruefung.py` prüft denselben Vertrag ohne Browser und
schlägt bei fehlender, falscher oder doppelter Widerspruchszeile an. Mit
`--url http://127.0.0.1:3300` holt das Skript die Antwort selbst von der
laufenden API; `tests/test_api_vertrag_live.py` startet dafür eine
geseedete Kopie und prüft einmal den angelegten Widerspruch und einmal dessen
Fehlen in einer frischen Seed-Datenbank — Node genügt, Playwright ist nicht
nötig.

Derselbe Modus deckt den Bericht ab: `scripts/report-api-pruefung.mjs --url
http://127.0.0.1:3300` prüft, dass `/api/report` Cockpit (Konto,
Gewinnfenster heute/7 T/1 M), Papier- und Spider-Abschnitt in der Form liefert,
auf die die Ansichten zugreifen. Beträge und Equity dürfen `null` sein, die
Struktur nicht; ohne erreichbare API schlägt der Prüfer anstatt still zu
bestehen. `tests/test_api_vertrag_live.py` führt ihn gegen eine frische
Seed-Kopie aus.

Dasselbe gilt für die Company-Übersicht: `scripts/company-api-pruefung.mjs
--url http://127.0.0.1:3300` prüft an `/api/company/overview` die Zahlen, die im
Raumschiff stehen — Agentenzahl, Statuszähler, Abteilungen und offene Aufgaben —
und dass `aufgaben.offen` zu den offenen Einzelstaaten passt. Geprüft wird die
Struktur, nicht ein bestimmter Wert; eine frische Datenbank hat null offene
Aufgaben. Auch dieser Prüfer schlägt ohne erreichbare API an, statt still zu
bestehen.

```bash
cp seed/orakel-seed.db /tmp/orakel-widerspruch.db
python scripts/seed_widerspruch.py /tmp/orakel-widerspruch.db

# Dashboard in einem zweiten Terminal starten:
ORAKEL_DB_PFAD=/tmp/orakel-widerspruch.db python -m orakel serve --host 127.0.0.1 --port 3300

# Im ersten Terminal:
node scripts/pruefe-widerspruch-e2e.mjs --url http://127.0.0.1:3300

# Negativtest: verfälscht im DOM den Widerspruchsgrund, entfernt danach
# die Widerspruchszeile und entfernt sie zusätzlich aus einer Kopie der
# API-Antwort; alle drei Fälle müssen als Fehler erkannt werden.
node scripts/pruefe-widerspruch-e2e.mjs --url http://127.0.0.1:3300 --negativtest
```

Der Negativtest verändert keine Datenbank und keine echte API-Antwort. Er prüft,
dass derselbe Kartenprüfer eine falsche Widerspruchszeile und eine fehlende
Widerspruchszeile zuverlässig ablehnt und dass der API-Prüfer eine aus der
API-Antwort entfernte Widerspruchszeile erkennt. Der eigene CI-Job
`Widerspruch-E2E 3/3` führt den positiven Test und den Negativtest auf einer
frischen Seed-Kopie aus. Sein stabiler Check-Name ist `Widerspruch-E2E 3/3`;
bei Erfolg lädt er `lauf.log` und `negativtest.log` als Artefakt
`widerspruch-e2e-3-3-erfolg` hoch; zusätzlich erscheint
`Widerspruch-E2E-Negativtest: 3/3 bestanden` im Job-Log und in der
Job-Zusammenfassung. Das Seed-Skript verweigert eine fehlende
Zieldatenbank, damit es nicht versehentlich eine neue Produktionsdatenbank
anlegt.

## Dashboard-Browser-Check

`scripts/pruefe-dashboard.mjs` öffnet die Übersicht des Dashboards in einem
echten Chromium (Playwright). Der Test legt eine isolierte SQLite-Testdatenbank
im temporären Verzeichnis an, startet darauf den Orakel-Server nur auf
`127.0.0.1` mit einem freien Port, öffnet die Seite, speichert einen
Screenshot und räumt Server und Testdatenbank danach wieder auf. Er benutzt
weder `daten/` noch `orakel.db` noch den Seed.

Geprüft werden:

- Laden der Seite und sichtbare Übersicht ohne JavaScript-Fehler (inklusive
  `console.error`) und ohne fehlgeschlagene lokale Requests,
- Bot-Zustand aus `zustand.paper_letzter_tick`,
- Kontostand und Bargeld aus der letzten `konto`-Zeile,
- Risiko-Status und Drawdown aus dem Verhältnis von Höchststand zu Equity,
- Gewinn/Verlust in «Heute», «7 Tage» und «1 Monat» mit Betrag und Prozent,
- offene Positionen mit letztem M15-Kurs, Einstieg, Stop, Ergebnis und Summe,
- Validierungs-KPI, Kandidatenzahl sowie Auswahl mit Symbol und Profit Factor
  aus SQLite.

Die erwarteten Zahlen liest der Test direkt aus der Test-SQLite, nicht aus
`/api/report`. Eine interne Negativprobe verfälscht den Kontostand im echten
DOM und verlangt, dass derselbe Vergleich sie ablehnt.

Voraussetzungen: Python mit `requirements.txt`, Node.js >= 20 sowie einmalig
Playwright und Chromium:

```bash
npm ci --prefix scripts
npm --prefix scripts exec playwright install chromium

node scripts/pruefe-dashboard.mjs \
  --screenshot artifacts/dashboard-check/dashboard.png \
  --ergebnis artifacts/dashboard-check/ergebnis.json
```

Ohne Optionen schreibt der Lauf den Screenshot nach
`artifacts/dashboard-check/dashboard.png`; `--ergebnis` schreibt ein
maschinenlesbares Ergebnis. Der CI-Job `Dashboard-Browser-Check` führt denselben
Lauf aus und lädt Screenshot und Ergebnis als Artefakt
`dashboard-browser-check` hoch.

## Browser-Prüfung bei grosser Schrift

`scripts/pruefe-text250.mjs` skaliert die Schrift im Dashboard auf 250 %
(Faktor 2,5 auf berechnete Schriftgrössen und Zeilenhöhen). Der 250-%-Lauf
prüft ausschliesslich 360, 320 und 280 px und misst dort, ob Inhalte seitlich
aus ihrem Kasten oder aus dem Viewport laufen. Davon getrennt prüft der Lauf
alle zwölf Ansichten bei 240 px ausschliesslich in normaler Schrift sowie die
Kernaussagen-Karte und die Kopf- und Navigationsleiste. Die vier KPI-Kacheln
und das Claim-Grid wechseln auf eine Spalte, die Quellenzeile bleibt im
Panel. Kopf und Navigation brechen kompakt um; die Seite scrollt dort nicht
horizontal. **240 px wird ausschliesslich in normaler Schrift geprüft; der
12/12-Nachweis gilt nur dafür. Der 250-%-Lauf läuft ausschliesslich bei 360,
320 und 280 px. Ein voller 250-%-Lauf bei 240 px ist nicht Teil der Zusage.
240 px ist die untere geprüfte Breite, darunter gibt es keine Layoutzusage.**

Die 240-px-Prüfung misst alle zwölf Ansichten in normaler Schrift bei
240 × 900 px. Jede Zeile prüft Seiten-, Kopf- und Navigationsbreite:

| Ansicht | Scrollbreite | Ergebnis |
| --- | ---: | --- |
| Übersicht | 240 px | OK |
| Risiko & Daten | 240 px | OK |
| Lab | 240 px | OK |
| Strategien | 240 px | OK |
| Research | 240 px | OK |
| Weltkugel | 240 px | OK |
| Betrieb | 240 px | OK |
| Raumschiff | 240 px | OK |
| Spider | 240 px | OK |
| Wissensbank | 240 px | OK |
| Agentenraum | 240 px | OK |
| Konferenz | 240 px | OK |

Der erfolgreiche [text250-CI-Lauf](https://github.com/gxfrty-21/orakel/actions/runs/43811966526/job/133115401944)
bestätigt diesen 12/12-Nachweis für normale Schrift bei 240 px. Der CI-Schritt
prüft dafür die expliziten Fall-IDs `text250.240.<ansicht>` aus dem
maschinenlesbaren Ergebnis.

Der spätere erfolgreiche [CI-Lauf 43939906217](https://github.com/gxfrty-21/orakel/actions/runs/43939906217)
auf PR-Head `5f21361` bestätigt diese Prüfung ebenfalls; alle sechs Jobs waren
erfolgreich.

### Belastbarkeitsgrenze bei 240 px

Die Kernaussagen-Karte ist bei 240 px in normaler Darstellung tragfähig:

- `#bewertungPanel` ist 208 px breit (206 px Innenbreite) und bleibt zwischen
  16 und 224 px im Viewport.
- Die Quellenzeile ist 178 px breit, bricht zweizeilig um und bleibt mit
  `scrollWidth === clientWidth === 178` im Panel.
- KPI-Kacheln und Claim-Grid wechseln auf eine Spalte; die Claim-Liste bleibt
  intern scrollbar.
- Die Seite bleibt mit `scrollWidth === clientWidth === 240` ohne horizontalen
  Überlauf. Kopf und Navigation umbrechen kompakt und bleiben jeweils innerhalb
  ihrer 240-px-Container.

Die 240-px-Prüfung umfasst alle zwölf Ansichten in normaler Schrift
(`240px: 12/12`). Der 250-%-Lauf läuft ausschliesslich bei 360, 320 und
280 px; 240 px ist nicht Teil davon.
Der gezielte Spider-Lauf prüft die Karte zusätzlich bei 240 px, auch wenn
240 px nicht in `--breiten` steht:

```bash
node scripts/pruefe-text250.mjs --ansichten spider --breiten 240 \
  --url http://127.0.0.1:3400
```

Erwartet werden Exit-Code 0, `240px/spider: OK · Seite 240px · Kopf 240/240 ·
Navigation 240/240`, `240px: 1/1 Ansichten ohne horizontalen Überlauf` und
`Claims 1× geprüft`. Der Standardlauf mit `--breiten 360,320,280` prüft die
Karte zusätzlich bei 240 px in normaler Schrift und meldet `Claims 4× geprüft`.

**240 px ist die untere geprüfte Breite.** Darunter gibt es keine Layoutzusage,
weder für die Karte noch für die übrigen Ansichten.

Die feste Pixel-Art des Raumschiffs ist von der Textskalierung
ausgenommen; die Agentendetails in der rechten Spalte skalieren mit. Tabellen werden zusätzlich mit langen deutschen Komposita belastet und
als Karten geprüft. Im Lab überfährt er ausserdem die Kapitalkurve und prüft
den Tooltip (Kapitalstand, Datum, Lage im Kasten, Verschwinden von Tooltip und
Live-Region beim Verlassen, Wiederkommen nach erneutem Überfahren mit demselben
Kapitalstand, Datum, Prozentwert und Abstand zum Hoch, dazu ein Punkt unter dem
Hoch mit positivem Abstand, der aus Kapitalstand und Hochstand nachgerechnet
wird, am Hochpunkt selbst 0 %); der Hinweis unter der
Kurve führt ← und → als
kbd-Tasten. Geprüft wird die Tastaturbedienung
(Durchtabben von oben bis zur Kurve, Fokusring auf der Kurve, Shift+Tab zurück,
Tab zum nächsten Element mit sichtbarem Fokusring, Fokusring verschwindet nach
dem Verlassen,
Pfeiltasten, Home/Ende,
aria-label nennt Pfeiltasten, Home und Ende, der Accessibility-Snapshot führt die
Live-Region als Status mit ihrem Text und aktualisiert ihn bei Pfeil rechts,
Start/Tief/Hoch/Ende stimmen mit der
Fusszeile überein, Tief/Hoch auch mit den Extremwerten aus den API-Daten, die
gezeichnete Punktzahl mit deren Ausdünnung sowie Start, Viertel, Mitte,
Dreiviertel und Ende mit den API-Zeitstempeln und -Werten, jeweils in Tooltip
und Live-Region — per Maus und nochmals über Home, Pfeil rechts und Ende per
Tastatur, samt nachgerechnetem Prozentwert ab Start, Abstand zum Hoch
und angezeigtem Hochstand (Tooltip und Live-Region gegen das fortgeschriebene
API-Hoch),
Start/Ende auch mit den Tooltips bei Home/Ende, genau
eine Live-Region je Kurve,
die visuell verborgen bleibt, role=status sowie aria-live=polite trägt, nicht
aria-hidden ist und in keinem display:none- oder visibility:hidden-Vorfahren
liegt).
Exit-Code 1 bei einem Befund.

Die früheren 24 Lab-Befunde im 250-%-Lauf, ihre Zuordnung zu 360 px und die Ursache im Auto-Refresh sind in [PHASE-3](docs/spider/PHASE-3.md) dokumentiert.

Der Standardlauf prüft bei 1440 px zusätzlich die kompakte
Abteilungslegende: offen, elf Einträge, kompakter Kopf und kein horizontaler
Überlauf. Die Zusammenfassung meldet `Desktop-Legende 1× geprüft`.

Der Standardlauf prüft zusätzlich die drei Company-Schreibwege über die
Web-API: eine direkte Nachricht senden, sie als Empfänger quittieren und einen
persönlichen Gedächtniseintrag anlegen sowie aktualisieren. Die Prüfung nutzt
eindeutige Testwerte; in der CI schreibt sie ausschliesslich in die Seed-Kopie.

Im Spider-Tab rendert der Standardlauf ausserdem deterministische
Claim-Metadaten im Browser: Zeitraum, Bedingung und Extraktionssicherheit sowie
Widerspruchsdetails mit Grund, Widerspruchssicherheit, normalisierten
Vergleichswerten in bp und den beteiligten Quellen.
Dabei prüft er, ob die Karte,
ihre Metadaten und Widerspruchszeilen seitlich aus dem Viewport oder ihrem
Kasten laufen. Zusätzlich werden vier bewusst lange Quellenfälle geprüft – zwei
überlange Hostpaare, ein einzelner sehr langer Host mit Punkten und Bindestrichen
sowie ein langer Host ganz ohne Punkt oder Bindestrich. Beim Extremfall ohne
Punkt oder Bindestrich bleiben die Quellenzeilen in normaler Darstellung ohne
Überlauf; die konkreten Breiten sind:

| Viewport | Quellenzeile | Host-Spanne | Zeilen des 114-Zeichen-Hosts |
| ---: | ---: | ---: | ---: |
| 360 px | 298 px | 294 px | 3 |
| 320 px | 258 px | 252 px | 4 |
| 280 px | 218 px | 217 px | 4 |
| 240 px | 178 px | 175 px | 5 |

`scrollWidth` und `clientWidth` der Quellenzeile stimmen in allen vier Breiten
überein; der Trenner `↔` bleibt jeweils in der Quellenzeile.
Die Testdaten werden nur ins DOM injiziert und nicht in SQLite geschrieben. Die
Zusammenfassung meldet `Claims 4× geprüft` (250 % bei 360, 320 und 280 px
sowie zusätzlich 240 px in normaler Schrift) sowie
`Langhost 114 (114 Zeichen) 4× geprüft`. Beide Klartextzähler stehen in
derselben Zusammenfassungszeile, sind nur für Menschen lesbar und kein
CI-Gate.
Verbindlich sind die Zähler `claims: 4` und `langhost114: 4` im Check-Manifest
sowie die expliziten IDs `text250.claims.<breite>` und
`text250.langhost114.<breite>` im maschinenlesbaren Ergebnis. Damit ist der
Extremfall ohne Punkt oder Bindestrich unabhängig von der Claim-Zusammenfassung
im Ergebnis nachweisbar.

Gezielt nur die Spider-Quellenzeile prüfen:

```bash
node scripts/pruefe-text250.mjs --ansichten spider --breiten 360,320,280
```

Der Aufruf prüft die vier Langhost-Fälle bei 360, 320 und 280 px sowie die
zusätzliche 240-px-Claim-Prüfung in normaler Schrift. Erwartet werden Exit-Code 0,
`Claims 4× geprüft`, `Langhost 114 (114 Zeichen) 4× geprüft` und die Zeile
`240px/spider: OK · Seite 240px · Kopf 240/240 · Navigation 240/240`.
Die Belastbarkeitsgrenze und der separate 240-px-Aufruf sind oben dokumentiert.

Zusätzlich prüft der Lauf bei 240, 280 und 360 px in jeder Ansicht die
Geometrie: Steuerelemente mit verstecktem Überlauf dürfen ihren Inhalt nicht
abschneiden, statisch positionierte Steuerelemente innerhalb desselben
Bausteins dürfen sich nicht überlappen, und der Tastaturfokus muss einen
sichtbaren Ring zeigen. Gemessen werden DOM-Rechtecke
und berechnete Stile; Screenshot-Goldens werden dafür nicht verwendet. Die
Fälle `text250.geometrie.<breite>` und der Manifest-Zähler `geometrie`
(36 im Profil `voll`, 6 im Seed-Profil) belegen, dass die Prüfung tatsächlich
lief.

Für Strategien, Research, das Raumschiff, Agentenraum und Konferenz gleicht der
Lauf zusätzlich die Kerndaten mit `/api/report` ab: Zahl und Namen der
bestandenen Strategien, markierte Auswahl, fünf KPIs und die fünf Kernzeilen;
die sechs Research-Stationen mit ihren Nummern und den aus dem Bericht
berechneten Zahlen; die elf sichtbaren Schiffsabteilungscluster A–J und S samt
Vollständigkeit und erwarteter Agentenzahl (A–J je zehn, S drei); die acht
Tabs der bisherigen Agentenraum-Inhaltsprüfung (nicht die elf Schiffsabteilungen) mit Agentenzahl, Kopfzeile
und den letzten 40 Aktivitäten; schliesslich die Konferenz: im Seed den Leerzustand «Noch keine Konferenz
abgehalten», bei vorhandenem Protokoll die vier Panels mit Beschluss, Modus,
Berichten, Diskussion und Massnahmentabelle. Bei den Massnahmen vergleicht er
jede Zelle mit dem API-Feld, damit auch ein bewusst leerer Verantwortlicher
korrekt als leer erkannt wird. Die Zusammenfassung meldet
`Inhalte 15× geprüft` (fünf Ansichten × drei Breiten).

Der separate Aufruf `--negativtest` lädt die betroffenen sechs Ansichten, prüft
zuerst den sauberen Zustand und schreibt dann absichtlich falsche Kerndaten
ins DOM: einen falschen Strategie-KPI, eine falsche Research-Kandidatenzahl,
eine falsche Agenten-Kopfzahl, einen entfernten Abteilungstab im Agentenraum,
einen entfernten sichtbaren Schiffsabteilungscluster, einen geleerten
Schiffscluster, einen fehlenden Agenten in einem Schiffscluster, einen
zusätzlichen Agenten in einem zweiten Schiffscluster, eine doppelte Agenten-ID
über Cluster hinweg, eine doppelte Agenten-ID im selben Cluster bei
unveränderter Agentenzahl, einen verfälschten Konferenz-Leerzustand sowie in der
Claim-Karte einen entfernten Widerspruchsgrund und eine entfernte
Widerspruchssicherheit. Drei weitere Fälle prüfen die Geometrie am
Agentenraum: abgeschnittener Inhalt, überlappende statische Steuerelemente und
ein fehlender Fokusring müssen jeweils den passenden Befund auslösen. Jeder
Fall läuft unter einer stabilen Fall-ID und muss einen Befund auslösen; der
unveränderte Zustand davor muss dagegen ohne Befund bleiben. Die CI verlangt
deshalb `Negativtest OK: 16/16` sowie die Zähler `negativtest: 16` und
`negativFehler: 0` aus dem Manifest, damit weder ein
übersprungener noch ein durch einen anderen ersetzter Fall und auch kein
Prüfer, der unveränderte Zustände als Befund meldet, grün durchgeht.

### Reproduktion des 16/16-Negativtests

Der Lauf braucht eine frische Seed-Kopie, ein laufendes Dashboard und
Playwright-Chromium. Er verändert nur das DOM; die Seed-Kopie und die
API-Antworten werden nicht verändert. Im ersten Terminal:

```bash
cp seed/orakel-seed.db /tmp/orakel-negativtest.db
ORAKEL_DB_PFAD=/tmp/orakel-negativtest.db \
  python -m orakel serve --host 127.0.0.1 --port 3400
```

Im zweiten Terminal aus dem Repository-Wurzelverzeichnis:

```bash
npm ci --prefix scripts
npm --prefix scripts exec playwright install chromium

node scripts/pruefe-text250.mjs --negativtest \
  --url http://127.0.0.1:3400
```

Der Lauf muss mit Exit-Code 0 enden und folgende Zeile ausgeben:

```text
Negativtest OK: 16/16 falsche Inhalte erkannt
```

Fehlen lokal die Chromium-Systembibliotheken, kann zuerst das
[lokale Playwright-Setup](#lokales-playwright-setup-ohne-systemrechte)
ausgeführt und die Umgebung mit `source .playwright-local/env.sh` aktiviert
werden. Der Negativtest benötigt keine zusätzliche Testdatenbank und schreibt
keine Daten in die Seed-Kopie.

Der Standardlauf umfasst alle zwölf Ansichten inklusive der weiterhin geprüften
Inhaltsansichten Agentenraum, Konferenz und Raumschiff. Der CI-Job
`text250` setzt auf dem `ubuntu-24.04`-Image auf: Chromium wird ohne
`--with-deps` installiert, die nötigen Systembibliotheken kommen aus dem Image.
Auch ein leerer Playwright-Cache funktioniert; der Browser wird dann frisch
geladen. Installation und Prüflauf haben je ein Step-Timeout von 5 Minuten; das
Job-Limit liegt bei 15 Minuten. Serverlog und Screenshots lädt der Job auch bei
Fehlschlag, Abbruch oder Timeout hoch und bewahrt sie 7 Tage auf. Screenshots
entstehen nur bei Befunden. Ein eigener Step `Seed-Tastaturlauf` startet eine
frische Seed-Kopie auf Port 3100 und prüft die fünf Stichproben bei 360, 320
und 280 px ausschliesslich über Home, Pfeil rechts und Ende. Zusätzlich prüft er
die elf Schiffscluster samt erwarteter Agentenzahl, die Gesamtsumme von 103
Agenten, eindeutige Agenten-IDs und die Ops-Abteilungslegende (elf Einträge,
kompakter Kopf, eingeklappt und per Tastatur aufklappbar). Er verlangt in der
Ausgabe `Tastatur 3× geprüft`, `Inhalte 3× geprüft`, `Agenten 3× geprüft`,
`Legende 3× geprüft` und `Desktop-Legende 1× geprüft`, damit ein stilles
Überspringen als Fehler auffällt.

```bash
# Dashboard mit Beispieldaten starten, ohne die eigene DB anzufassen
cp seed/orakel-seed.db /tmp/orakel-text250.db
ORAKEL_DB_PFAD=/tmp/orakel-text250.db python -m orakel serve --port 3000

# Einmalig: Abhängigkeit und Browser installieren
npm ci --prefix scripts
npm --prefix scripts exec playwright install chromium

# Prüfen (alle zwölf Ansichten, drei Breiten)
node scripts/pruefe-text250.mjs
```

### Lokales Playwright-Setup ohne Systemrechte

In einer frischen Ubuntu-24.04-Umgebung (amd64) fehlen Chromium oft die
nötigen Laufzeitbibliotheken und Fonts. Das Setup-Skript lädt die Pakete als
`.deb` herunter, entpackt sie in das ignorierte Verzeichnis `.playwright-local/`
und richtet `LD_LIBRARY_PATH` sowie Fontconfig ein. Es installiert nichts
systemweit, benötigt kein `sudo` und prüft am Ende den Chromium-Start und die
geladenen Font-Metriken:

```bash
bash scripts/setup-playwright-local.sh
source .playwright-local/env.sh
```

Die Aktivierung mit `source` erfolgt aus dem Projektverzeichnis. Das Skript
erwartet `apt-get`, `dpkg-deb`, `npm` und Node.js >= 20. Die heruntergeladenen
Pakete liegen nur in `.playwright-local/`; dieses Verzeichnis wird nicht
versioniert.

Die Kapitalkurve der neuesten US500-Validierungen im Seed beginnt mit zwei
unterschiedlichen Punkten (USD 99'994.89 und 100'004.70). Damit prüft der
Status-Test bei Pfeil rechts im CI eine echte Textänderung.

Einschränken lässt sich der Lauf mit `--ansichten lab,kb --breiten 360,280`,
die Adresse mit `--url http://127.0.0.1:8000`, Tabellen mit `--ohne-tabellen`.
Mit `--bilder <verzeichnis>` schreibt der Lauf bei Befunden je Ansicht und
Breite einen Screenshot, den HTML-Zustand der betroffenen Ansicht und die
konkreten Befunde in `text250-befunde.txt`. Mit
`--bild-praefix <name>` erhalten diese Dateien einen Namenspräfix; der
Seed-Tastaturlauf nutzt `seed-tastatur-`, damit seine Diagnosen im gemeinsamen
Artefakt nicht die Namen des Hauptlaufs überschreiben. Schiffscluster-Befunde
erhalten eigene Bildnamen wie
`320px-ship-cluster-01-abteilung-b-hat-11-statt-10-agenten.png`; mit Präfix
entsprechend `seed-tastatur-320px-ship-cluster-01-...png`. Ein CI-Selbsttest
entfernt absichtlich Cluster S und einen Agenten aus Cluster A, erzeugt damit
mehrere gleichzeitige Cluster-Befunde, schreibt seine Diagnose mit dem Präfix
`selbsttest-` und verlangt für jeden Befund einen eigenen, nicht leeren
Screenshot mit eindeutigem Namen sowie die Befunde in
`selbsttest-text250-befunde.txt`. Ein eigener CI-Schritt prüft zusätzlich, dass
mindestens zwei Clusterbefunde im selben Lauf eigene, nicht-leere
Screenshotdateien mit eindeutigen Namen erhalten haben. Ein zweiter Selbsttest (`--selbsttest-agent`)
entfernt gezielt einen Agenten aus Cluster A und verlangt den Befund samt Screenshot
`selbsttest-agent-...-abteilung-a-hat-9-statt-10-agenten.png`. In GitHub Actions
läuft derselbe Prüflauf als eigener
Job `text250` der Workflow-Datei `.github/workflows/tests.yml`; bei Erfolg lädt
er `lauf.log`, `negativtest.log` und das maschinenlesbare `ergebnis.json`
kompakt als Artefakt `text250-laufprotokoll` hoch. Schlägt er fehl, lädt er
Bilder, Befundtexte und HTML als Artefakt `text250-diagnose` und das
Serverprotokoll als `text250-serverlog` hoch (je 7 Tage).

Der Lauf schreibt mit `--ergebnis artifacts/text250/ergebnis.json` ein
JSON-Ergebnis mit stabilen Fall-IDs und den tatsächlichen Zählern im Feld
`counters`. Enthält der Seed-Bericht keine Validierungen, bricht der Lauf vor
der Inhaltsprüfung mit Exit-Code 1 ab, statt leer zu bestehen; die Meldung nennt
`ORAKEL_DB_PFAD` und die Seed-Datenbank als Prüfpunkte. CI prüft es mit `scripts/pruefe-text250-ergebnis.mjs` gegen das
Check-Manifest `scripts/text250-required-checks.json` (Schema
`text250-check-manifest.v2`). Das Manifest nennt je Profil – `voll`,
`seed-tastatur`, `negativtest`, `selbsttest-cluster` und `selbsttest-agent` –
die erwarteten Zähler, die Pflichtfall-IDs und optional erlaubte Skips. CI
vergleicht jeden erwarteten Zähler mit dem tatsächlichen Wert (zum Beispiel
`refresh: 2` oder `langhost114: 4`) und scheitert ausserdem an fehlenden
Pflichtfällen und an jedem unerwarteten Skip, also einem Fall mit
`status: skipped`, den das Profil nicht ausdrücklich in `allow_skips` nennt.
Der Checker sichert diese Logik mit `--selbsttest` selbst ab: Ein Skip aus
`allow_skips` muss akzeptiert, ein Skip ausserhalb der Liste muss als
unerwartet erkannt werden; der text250-CI-Job führt den Selbsttest vor der
Manifestprüfung aus.
Zu den Pflichtfällen des Profils `voll` gehören die zwölf 240-px-Ansichten,
die vier Claim-Breiten, der 114-Zeichen-Langhost ohne Punkt oder Bindestrich,
der Lab-Auto-Refresh bei 360 und 280 px mit HTTP 200, sichtbarem Kopfmarker,
unverändert gezeichneter Lab-Liste und erneutem Rendern nach Fokusverlust, die
beiden Lab-Fokus-Varianten sowie die direkte Guard-Prüfung, der Pausenhinweis,
die Listen-Umsortierung und der Refresh-Takt. Die Klartextzeilen im Laufprotokoll wie
`Claims 4×` oder `Refresh 2×` sind nur für Menschen lesbar und kein Gate.

### CI auf Feature-Branches ohne Pull Request

Ein Push auf einen Branch startet den Workflow `Tests` direkt; ein offener Pull
Request ist dafür nicht nötig. `main` bleibt eingeschlossen, damit Railway sein
"Wait for CI" weiterhin erkennt. Bei Branches mit offenem Pull Request entsteht
dadurch zusätzlich zum PR-Lauf ein Push-Lauf. Zusätzlich ist der Workflow
manuell startbar, sobald diese Fassung auf `main` und im gewählten Branch
liegt:

```bash
gh workflow run tests.yml --ref ci/negativtest-13
```

GitHub bietet `workflow_dispatch` erst an, wenn die Workflow-Datei auf dem
Default-Branch existiert; auch der gewählte Branch muss den Trigger enthalten.
Für bereits gepushte Commits löst der neue Push-Trigger nicht rückwirkend aus.
Der manuelle Lauf testet die Spitze des angegebenen Branches.

Nach einem fehlgeschlagenen, abgebrochenen oder abgelaufenen Lauf. Die Befehle
setzen eine angemeldete GitHub CLI voraus (`gh auth login`):

```bash
# Letzte Läufe des Workflows anzeigen
gh run list --workflow tests.yml --limit 5

# Serverlog und Diagnose (Screenshots + Befunde + HTML) des gewünschten Laufs herunterladen
gh run download <run-id> -n text250-serverlog -D "artifacts/text250-ci-<run-id>"
gh run download <run-id> -n text250-diagnose -D "artifacts/text250-ci-<run-id>"

# Vollständiges Job-Log anzeigen (alle Jobs, inklusive text250)
gh run view <run-id> --log

# Job-ID des text250-Jobs ermitteln und nur dessen Log ansehen
gh run view <run-id> --json jobs --jq '.jobs[] | select(.name=="text250") | .databaseId'
gh run view <run-id> --job <job-id> --log

# Nur fehlgeschlagene Schritte dieses Jobs ansehen
gh run view <run-id> --job <job-id> --log-failed
```

Die Dateien landen im laufspezifischen Verzeichnis
`artifacts/text250-ci-<run-id>`; Screenshots gibt es nur bei Befunden.
Vorhandene ältere Downloads unter `artifacts/text250-ci/` sind mit
`VERALTET.md` markiert und kein aktueller Beleg.

## Phase 5–11: was jetzt zusätzlich läuft

### Spider Intelligence (Phase 5)

```bash
python -m orakel spider          # RSS-Quellen abrufen und prüfen
```

- Prüft **robots.txt** vor jedem Abruf, hält `min_abstand_sekunden` pro Host ein.
- Nur frei zugängliche RSS-Feeds (Notenbanken, Presse, Marktnachrichten) — keine Paywalls,
  keine Umgehung von Nutzungsbedingungen.
- Quellenqualität als **offengelegte Heuristik** (Domain, Textlänge, Zahlen, Sensationswörter),
  keine KI-Bewertung.
- Dubletten über URL **und** Titel-Hash; jeder Artikel behält Quelle und Link.
- Ohne Netzwerkzugang bricht nichts: Der Lauf meldet Fehler und arbeitet weiter.

### Spider-Crawler (Schritt 1–7: Abruf, Extraktion, Routing, Netzansicht, Weiterleitung, Betrieb, Termine)

```bash
python -m orakel crawler start          # neuer Lauf ab [crawler] start_urls
python -m orakel crawler start -v --start-url https://de.wikipedia.org/wiki/Leitzins --max-seiten 5
python -m orakel crawler fortsetzen     # letzten offenen Lauf weiterführen
python -m orakel crawler stand          # Zähler des letzten Laufs
python -m orakel crawler freigaben      # offene Fälle für Menschen
python -m orakel crawler freigabe --id 3 --antwort ja --von NAME
python -m orakel crawler weiterleiten   # Entschiedenes an die Abteilungen
```

Der Crawler ergänzt den RSS-Spider: Er folgt von den Start-URLs aus Links bis
`max_tiefe`, aber **nur auf Hosts aus `host_whitelist`**. Fremde Verweise
bleiben als Kante gespeichert und werden nie abgerufen. Grundlage ist die
[Crawler-Spezifikation](docs/spider/crawler/SPEZIFIKATION.md). Abweichend von deren Stack nutzt
der Crawler nur die Standardbibliothek (`urllib`, `html.parser`): keine neuen
Abhängigkeiten. Code: `orakel/crawler/`; der Handelskern darf ihn nicht
importieren (`.importlinter`).

- **robots.txt** je Host vor dem ersten Abruf; `Disallow` und `Crawl-delay`
  (auch mit Nachkommastellen) gelten. Ist die Datei nicht lesbar (401/403,
  429, 5xx, Zeitüberschreitung), wird der Host in diesem Lauf nicht abgerufen.
- **Abstand** je Host: der grössere Wert aus `min_abstand_sekunden` und
  `Crawl-delay`. Grenzen: `timeout_sekunden`, `max_bytes`, `max_seiten`,
  `zeitlimit_minuten`.
- **Fehler**: Timeout, Verbindungsfehler und 5xx werden bis `max_versuche` mit
  Backoff wiederholt; 429 pausiert den Host gemäss `Retry-After` (länger als
  `max_pause_sekunden` = Fehler); andere 4xx sind endgültig. Weiterleitungen
  reiht der Crawler als eigene Seite ein (höchstens fünf hintereinander), damit
  Whitelist und robots.txt auch für das Ziel gelten. Binärdateien wie PDFs
  werden nur mit Typ vermerkt, nicht gelesen.
- **Dubletten**: URLs werden normalisiert (ohne `www.`, Fragment,
  Tracking-Parameter wie `utm_*`, Standardport; Parameter sortiert). Jede
  normalisierte URL wird je Lauf höchstens einmal abgerufen.
- **Fortsetzen**: Die Warteschlange liegt in SQLite (`crawler_seiten`,
  Migration 0009). Nach Abbruch, Budgetende oder Absturz macht
  `crawler fortsetzen` dort weiter, ohne fertige Seiten erneut zu holen.
  Jede Anfrage steht in `crawler_abrufe`. Der stündliche Takt setzt einen
  offenen Lauf nach Zeitlimit oder Abbruch selbst fort (mit den gespeicherten
  Einstellungen) und reiht dabei neue Spider-Artikel ein. Ein Lauf mit
  `budget_erreicht` gilt als abgeschlossen: Ein neuer Lauf mit frischem
  Seitenbudget beginnt, statt die grosse wartende Frontier eines alten Laufs
  abzuarbeiten, die den Lauf stark vergrössern würde.
- **Aufbewahrung**: `[crawler] max_laeufe` (Standard 3) begrenzt die
  gespeicherten Läufe. Nach jedem Crawler-Lauf werden ältere Läufe samt
  Seiten, Kanten, Texten, Zitaten, Entscheidungen, Freigaben, Abrufen und
  Weiterleitungen gelöscht (Fremdschlüssel-Kaskade). So bleibt die Datenbank
  im Dauerbetrieb stabil; die Daten der neuesten Läufe bleiben für
  Netzansicht und Weiterleitung erhalten. Offene Freigaben älterer Läufe
  werden mitgelöscht; für den Bedarf an älterer Historie `max_laeufe` erhöhen.
- **Kontakt im User-Agent**: nur über die Umgebungsvariable
  `ORAKEL_CRAWLER_KONTAKT` (z. B. in der `.env`), nie im Repository.
- **Extraktion** (Schritt 2, `orakel/crawler/extraktion.py`): Je Seite werden
  Titel, Haupttext, Sprache, Verweise und Zitate gespeichert (Migration 0010).
  Der Haupttext kommt aus `<main>`, sonst `<article>`, sonst `<body>`, ohne
  Navigation, Kopf- und Fusszeile, Seitenleisten, Skripte und «Bearbeiten»-Links;
  er liegt in `crawler_texte`, ab `max_text_zeichen` gekürzt.
- **Zitate**: Wörtliche Zitate (`<blockquote>`, `<q>`) mit Position und
  Absatz im Haupttext sowie Belege aus Einzelnachweis-Listen, je mit
  Quell-URL, in `crawler_zitate`. Verweise aus Zitaten und Belegen sind Kanten
  der Art `zitat` und werden wie Links verfolgt.
- **Sprache**: `lang`-Attribut der Seite, sonst eine offengelegte Heuristik
  über häufige Wörter (de, en, fr, it); ist sie unsicher, bleibt das Feld leer.
- **Inhalts-Duplikate**: Gleicher Haupttext (Gross-/Kleinschreibung und
  Leerraum egal) wie eine frühere Seite desselben Laufs ergibt
  `duplikat_von`; die Verweise eines Duplikats werden nicht erneut eingereiht.

- **Routing** (Schritt 3, `orakel/crawler/routing.py`, Migration 0011): Jede
  Entscheidung bekommt vier Teilwerte (Relevanz, Belegtheit, Mehrdeutigkeit,
  Freigabeverdacht), daraus einen Rohwert und eine Konfidenz `p`; Gewichte,
  Schwellen und das Laufziel (`stichworte`) stehen in `[crawler.routing]`. Jede
  Entscheidung steht vollständig in `crawler_entscheidungen` (Merkmale,
  Teilwerte, Rohwert, `p`, Schwelle, Route, Begründung, `regel_version`).
  - `link_folgen`: Neue Linkziele werden nach `p` priorisiert (Fachlinks vor
    Navigation); unter `schwelle_verwerfen` wird nicht gefolgt. Ziele, die
    `robots.txt` sperrt, bewertet das Routing nicht.
  - `daten_uebernehmen`: Je Seite ab `schwelle_deterministisch` übernehmen,
    unter `schwelle_verwerfen` verwerfen, dazwischen entscheidet ein Mensch.
  - Freigabeverdacht (Login, Kaufen, Löschen, Bearbeiten …) geht immer an
    einen Menschen. Offene Freigaben bleiben `pending`, bis jemand mit
    `crawler freigabe` antwortet; ein Ja zu einem Link reiht ihn ein,
    `crawler fortsetzen` holt ihn dann.
  - **Kein Sprachmodell:** Anders als die Spezifikation (Route `claude`) ruft
    der Crawler kein Modell auf; Unsicheres geht an Menschen. `kalibriert: nein`
    bleibt stehen, bis eine gemessene Kalibrierung in `kalibrierung` eingetragen
    ist.

- **Netzansicht** (Schritt 4): Das Panel «Crawler-Netz» in `#/spider` zeigt
  einen Lauf als Netz: Seiten sind Knoten, Verweise Fäden (Link dünn, Zitat
  kräftig, Canonical gestrichelt, Weiterleitung gepunktet), die wartende
  Frontier blass. Die Farbe zeigt Status und Datenentscheidung (übernommen,
  offen, verworfen, Fehler). Daten kommen nur aus `GET /api/spider/crawler`
  (`orakel/crawler/netz.py`), also aus SQLite: Neuladen ergibt denselben
  Graphen. Die Ansicht startet keinen Crawl; ohne gespeicherten Lauf bleibt sie
  im ruhigen Leerzustand. Einen Lauf erzeugt nur
  `python -m orakel crawler start` oder der stündliche Takt, wenn
  `[crawler] aktiv = true` gilt und der Server mit `ORAKEL_TAKT=1` läuft.
  Der Knopf «Recherche starten» startet nur den RSS-Spider, nicht diesen Lauf.
  Läuft ein Lauf, lädt die Ansicht alle 2,5 s nach, und eine Spinne
  spinnt die neuen Fäden in Abrufreihenfolge; «Abspielen» spinnt einen
  gespeicherten Lauf nach. Zoom mit dem Mausrad, Ziehen verschiebt, ein Klick
  zeigt die Seite im Detail. Bei «Bewegung reduzieren» im Betriebssystem gibt
  es keine Animation. Offene Freigaben stehen nur lesend darunter; beantwortet
  werden sie mit `crawler freigabe`. Höchstens 600 Knoten je Ansicht.
  Beschriftungen überlappen sich nie (`crawler-beschriftung.js`): Auswahl,
  Startseite, weitergeleitete und zuletzt abgerufene Seiten zuerst, je in
  einem dunklen Kasten direkt am Knoten oder mit feiner Führungslinie etwas
  weiter weg; was keinen freien Platz findet, entfällt (Klick zeigt den Namen).
  Geprüft mit `node scripts/pruefe-crawler-beschriftung.mjs`.

- **Textlauf** (Schritt 5): Das Panel «Textlauf» in `#/spider` lässt eine
  Metallspinne über den gespeicherten Haupttext einer gecrawlten Seite laufen.
  Der Textlauf startet keinen Crawl; die Spinne ist nur die Darstellung.
  Der Text kommt aus `crawler_texte`, markiert werden ausschliesslich
  wörtliche Zitate mit Zeichenstelle aus `crawler_zitate`; Belege ohne
  Textstelle werden nur gezählt. Daten liefert
  `GET /api/spider/crawler/text` (`textlauf` in `orakel/crawler/netz.py`), also
  nur SQLite: keine Zufallszahlen, keine geschätzten Grössen, höchstens 12.000
  Zeichen je Seite (an der Wortgrenze gekürzt und als gekürzt gekennzeichnet).
  Ohne gespeicherten Seitentext zeigt das Panel einen ruhigen Leerzustand; die
  Steuerung ist dann deaktiviert.
  Tempo 1–350 Wörter je Sekunde mit Voreinstellungen, «Pause» und «Neu», die
  Seite ist wählbar. Bei «Bewegung reduzieren» steht das Bild still; am
  Seitenende kehrt der Text an den Anfang zurück, damit die ganze Seite mit
  ihren Markierungen lesbar bleibt.

- **Weiterleitung** (Schritt 5, `orakel/crawler/weiterleitung.py`,
  Migration 0012): Nach jedem `crawler start`/`fortsetzen` und nach jedem
  `crawler freigabe` gehen die neu entschiedenen Seiten an die Abteilungen –
  nur Seiten mit `daten_uebernehmen` = `uebernehmen` oder mit einer Freigabe
  «ja»; offene, verworfene, abgelehnte Fälle und Inhalts-Duplikate nicht. Der
  Weg ist derselbe wie beim RSS-Spider: je Lauf und Thema ein Eintrag in
  `intel_weiterleitungen` (Kennung `WL-…`, Absender `B:Spider-Crawler`, Status
  `neu`) mit URLs, Titeln, Hosts und Entscheidungs-IDs; er erscheint in
  `#/spider` unter den Weiterleitungen. Das Thema zählt die Stichworte aus
  `orakel/intel.py` (Titel dreifach) und bestimmt die Abteilung (Makro, Markt,
  Unternehmen → Trading Floor; Risiko → Risikomanagement; Strategie → Labor;
  Studien → Forschungsabteilung; sonst Wissenszentrum). `crawler_weiterleitungen`
  hält fest, welche Seite mit welcher Kennung hinausging: jede Seite höchstens
  einmal. Das Netz-Detail zeigt, wohin eine Seite weitergeleitet wurde.

- **Echte Quellen und Dauerbetrieb** (Schritt 6), in zwei Stufen:
  - *Schnell:* Der RSS-Spider läuft alle 15 Minuten statt alle 6 Stunden
    (`[betrieb] spider_intervall_minuten`) und liest zusätzlich SNB
    (Geldpolitik, Ad-hoc, Medienmitteilungen), Bundesbank, SEC EDGAR (neueste
    8-K), BLS, BEA und Destatis. Bereits gespeicherte Artikel werden **vor** der
    Auswahl aussortiert, damit neue Meldungen bei häufigen Läufen nicht hinter
    alten Einträgen verschwinden. Den Kontakt im User-Agent (von der SEC
    verlangt) setzt nur `ORAKEL_CRAWLER_KONTAKT` in der `.env`.
  - *Tief:* Mit `[crawler] aktiv = true` läuft der Crawler im Dauerbetrieb
    stündlich (`[betrieb] crawler_intervall_minuten`, `orakel/crawler/stuendlich.py`)
    ab den Start-URLs (Pressebereiche von SNB, Bundesbank, Fed, EZB, Bank of
    England, BLS; Wikipedia) und ab den neuen Spider-Artikeln auf
    Whitelist-Hosts; danach leitet er Entschiedenes weiter. `zeitlimit_minuten = 3`
    hält den Takt kurz. Die Aufbewahrungsgrenze aus dem Abschnitt
    «Aufbewahrung» hält die Datenbank im Dauerbetrieb stabil.
  - Ein Mensch wird je Bezug nur einmal gefragt, auch über Läufe hinweg; eine
    Seite geht erst mit geändertem Text erneut an die Abteilungen. Beides gilt
    für die aufbewahrten Läufe; ältere löscht `max_laeufe` samt Freigaben.
  - Gemessen am 05.12.2026 (Windows, Probelauf mit 15 Seiten gegen die echten
    Start-URLs): 33 s, 0 Fehler, 2 Seiten weitergeleitet; 23 offene Freigaben
    im ersten, 0 im zweiten Lauf.
  - Krypto-Quelle CoinDesk aus dem Nexus-Register entfernt (der Bot handelt
    kein Krypto).

- **Veröffentlichungstermine** (Schritt 7, «Pünktlich», `orakel/termine.py`,
  Migration 0013): Mit `[termine] aktiv = true` lädt der Dauerbetrieb einmal
  täglich die offiziellen iCal-Kalender aus `[[termine.kalender]]` (SNB 2026
  und 2027, BLS, BEA) und speichert die Termine von gestern bis 60 Tage voraus
  in `veroeffentlichungstermine` (Zeitzonen nach UTC umgerechnet, ganztägige
  Einträge und Zeiten ohne Zone weggelassen, robots.txt geprüft). Ab Termin +
  `verzoegerung_sekunden` fragt der Job `termine` in jedem Takt nur die Feeds
  dieser Quelle ab, frühestens alle `abstand_sekunden`, bis eine neue Meldung
  da ist oder `fenster_minuten` vorbei sind. Neue Meldungen gehen im selben
  Takt an die Abteilungen. Der Teillauf überschreibt die Quellenübersicht des
  vollen Spider-Laufs nicht (`spider_termin_lauf`).
  - Gemessen am 05.12.2026 (Windows, echte Kalender): 27 Termine im Fenster
    geladen, Uhrzeiten korrekt (SNB 10.12. 08:30 UTC, US-CPI 13:30 UTC).
  - Eurostat, Destatis und BFS bieten keinen iCal-Kalender an; ihre Feeds
    laufen weiter im 15-Minuten-Takt des Spiders.

Grenzen bis hier: Unter Windows läuft der Dauerbetrieb nur, solange
`python -m orakel daemon` bzw. `serve --takt` läuft. Ein Termin, den der
Betrieb verpasst, wird als «verpasst» abgeschlossen und nicht nachgeholt; der
nächste volle Spider-Lauf liest die Meldung trotzdem.

### Paper-Trading im Dauerbetrieb (Phase 7)

```bash
python -m orakel paper           # ein Takt
python -m orakel daemon          # Dauerbetrieb (Takt + Mitternachtskonferenz)
python -m orakel serve --takt    # Dashboard + Takt im Hintergrund
```

Der Takt führt ein **virtuelles Konto in SQLite**: Einstiege über die ausgewählten Strategien,
Stops innerhalb der Kerze, Ausstieg per Signal, Kommission und Slippage, Kontostand je Takt.
Ein Symbol, das in einem Takt per Stop geschlossen wurde, wird in diesem Takt nicht sofort
wieder gekauft. Es verlässt keine Order den Rechner.

### Familienregister (Forschung)

```bash
python -m orakel familie            # Familien aus gespeicherten Validierungen
python -m orakel familie --json     # vollständige Ausgabe
```

Eine Familie ist Symbol × Zeitrahmen × Datenzeitraum. Der Befehl zählt je
Familie die Validierungen mit vollständigem Prüfpass, die Kandidaten mit
gemähltem Parameter, die Strategien und die Urteile. Er nennt den höchsten
Profit Factor des Walk-Forward-Testteils mit seinem Kandidaten. Familien mit
mehreren Datenfingerabdrücken werden gezählt, aber nicht gerankt. Das Register
liest nur
`validierungen`; es schreibt keine Zeile in `validierungen`, `trades`,
`entscheide` oder `auswahl` und ändert keine Order, keine Auswahl und keine
Grenze. Zeilen ohne vollständigen Prüfpass oder ohne Zeitrahmen werden
übersprungen und separat gezählt.

### Holdout-Bericht (nur lesend)

```bash
python -m orakel holdout --bericht --db /pfad/orakel.db
python -m orakel holdout --bericht --db /pfad/orakel.db --json
```

Der Bericht zählt die Holdout-Öffnungen je Familie (Symbol × Zeitrahmen ×
Datenzeitraum), getrennt nach Pipeline und Bericht. Er nennt die Zahl der
verschiedenen Kandidaten, die Datenfingerabdrücke, den Zeitraum und die letzte
Öffnung. Ab fünf Öffnungen je Familie warnt er; die Warnung blockiert nichts
und ist keine Mehrfachtest-Korrektur. Öffnungen ohne belegte Familie stehen
separat mit Fingerabdruck; dort fehlt der Zeitraum. Der Befehl öffnet die
Datenbank mit `mode=ro`, wendet keine Migration an und ändert keine Order,
keine Auswahl und keine Grenze. Fehlt das Evidenz-Schema, endet er mit
Exitcode 2.

### Schattenbuch (eingefrorene Kandidaten)

```bash
python -m orakel schattenbuch            # offene Kandidaten vorwärts auswerten
python -m orakel schattenbuch --json     # vollständige Ausgabe
```

Jede im Richter-Lauf bewertete Strategie wird im Urteilszeitpunkt mit
Parameter, Strategieversion und Datenfingerabdruck eingefroren. Ohne gewählten
Parameter entsteht ein Eintrag mit Status `ohne_parameter`, der nicht vorwärts
ausgewertet wird. Der Strategie-Bericht friert seine Kandidaten ebenfalls ein,
ohne eine Validierung zu speichern; ein Kandidat wird über seine Daten- und
Logikbasis einmal geführt. Die Auswertung
nutzt nur Kerzen nach diesem Zeitpunkt, bucht keine Order und schreibt nur die
Schattentabellen. Das Fenster endet nach 25 Schatten-Trades oder sechs Monaten;
dann steht auch die Falschnegativrate fest.

### Paper-Nachweis (vorab registriert)

```bash
python -m orakel paper-nachweis --registrieren --strategie 'name|parameter' \
  --symbol SYMBOL --mindest-effekt 0.002 --sigma 0.01
python -m orakel paper-nachweis            # Status und LLR
python -m orakel paper-nachweis --json     # vollständige Ausgabe
```

Der Nachweis friert Alpha, Beta, Mindesteffekt, Mindeststichprobe, `sigma` und
die SPRT-Grenzen ein, **bevor** der erste Paper-Trade gebucht ist. Eine spätere
Registrierung lehnt der Befehl ab. Ein `stop` ist erst zulässig, wenn
mindestens `min_trades` Paper-Trades vorliegen und sechs Monate seit dem
ersten Paper-Trade vergangen sind. Die Auswertung liest nur gespeicherte

Paper-Trades und schreibt nur die Evidenztabelle; sie ändert keine Order,
keinen Stop, keine Menge und keine Risikogrenze.

### Experiment- und Evidenzregister

```bash
python -m orakel experiment --registrieren --symbol EURUSD --strategie ema_cross \
  --parameter '{"fast":10,"slow":50}' --holdout-budget 1
python -m orakel experiment            # Register und Evidenz je Kandidat
python -m orakel experiment --json     # vollständige Ausgabe
```

Das Register führt je Kandidat (`Symbol`, `Strategie`, `Parameter-Hash`) eine
unveränderliche Zeile in `experimente`. Bei der Registrierung werden die
Validierungs-Gates aus `[validierung]` als Momentaufnahme samt Hash und das
Holdout-Budget eingefroren. Die Kandidatenidentität ist `(Symbol, Strategie,
Parameter-Hash)` wie im Evidenz-Schema; der Zeitrahmen wird gespeichert und
angezeigt, ist aber nicht Teil der Identität, weil Holdout- und
Paper-Schlüssel keinen Zeitrahmen tragen. Eine zweite Registrierung desselben
Kandidaten lehnt der Befehl ab; SQLite-Trigger verweigern UPDATE, DELETE und
REPLACE. Die Auswertung verbindet je Kandidat die Holdout-Öffnungen, die
Schattenkandidaten und die Paper-Nachweise. Sie nennt Status, Gründe,
Restbudget und die Evidenzeinträge; Evidenz ohne registrierten Kandidaten steht
als Zählwert unter `nicht_registriert`. Der Status ist `gueltig` nur solange
Gates und Hash unverändert sind, das Budget nicht überschritten ist und keine
Evidenz vor der Registrierung entstanden ist sowie alle Evidenzzeitstempel
lesbar sind; sonst steht `gesperrt` mit Grundcode (`gates_beschaedigt`,
`gates_geaendert`, `holdout_budget_ueberschritten`,
`evidenz_vor_registrierung`, `evidenzzeit_nicht_lesbar`). Das Holdout-Budget
ist eine Registergrenze und sperrt keine Holdout-Öffnung im Richter- oder
Protokollpfad; Holdout-Protokoll und Richter-Regeln bleiben unverändert. Der
Bericht schreibt keine Anwendungszeile (ausstehende Migrationen kann das
Öffnen der Datenbank wie bei anderen Befehlen anwenden) und ändert keine
Richter-Regel, keine Order, keine Auswahl, keine Grenze und nicht
`order_freigabe`.

### Automatische Evidenz-Auswertung

Im Dauerbetrieb hängt der Job `evidenz` im bestehenden Takt. Sobald die
Pipeline den Daten- und Validierungsteil eines Laufs abgeschlossen und
`letzter_lauf_id` gesetzt hat, wertet er einmalig das Schattenbuch vorwärts
aus, prüft die registrierten Paper-Nachweise und liest das Familienregister.
Den Fortschritt merkt er sich in `evidenz_letzte_lauf_id`; derselbe Datenlauf
wird nicht erneut ausgewertet. Der Job schreibt nur `schatten_kandidaten`,
`schatten_trades` und `paper_nachweis` sowie die beiden Zustandsschlüssel; das
Familienregister liest nur. Fehler eines Auswertungsteils werden bei der
nächsten Prüfung als Betriebsfehler protokolliert, der Marker bleibt stehen
und der Takt wiederholt den Job mit Backoff. Fehler einzelner Schattenkandidaten stehen
als Warnung in `ereignisse` und blockieren den Marker nicht. Intervall und
Ressourcenschutz stehen unter `[betrieb]` (`evidenz_intervall_minuten`,
`evidenz_warte_sekunden`, `evidenz_max_sekunden`,
`evidenz_max_kandidaten`). Der Job prüft jede Minute und wartet höchstens
`evidenz_warte_sekunden` auf die Auswertung; danach läuft sie im Hintergrund
weiter und das Ergebnis steht bei der nächsten Prüfung bereit. Ein langer
Schatten-Backtest blockiert den Paper-Takt damit nicht. Die Schattenauswertung
prüft höchstens `evidenz_max_kandidaten` und endet nach
`evidenz_max_sekunden`; `evidenz_letzte_lauf_id` wird erst nach einem
vollständigen Durchgang gesetzt, den Rest holt die nächste Prüfung nach. Die
Grenze greift zwischen zwei Kandidaten, und höchstens ein Evidenzlauf läuft je
Prozess.

### Read-only Paper-Diagnose

```bash
python -m orakel paper-diagnose            # Tabelle je Strategie
python -m orakel paper-diagnose --json     # vollständige Ausgabe
```

Die Diagnose liest geschlossene Paper-Runden aus der Entscheidungshistorie
(`entscheide`: Kauf -> Verkauf) und die gespeicherten Walk-Forward-Trades der
Validierungen als Referenz. Steht im Verkauf eine `validierung_id`, wird genau
diese autorisierende Validierung verwendet; sonst die neueste je Symbol und
Strategieschlüssel. Sie öffnet die SQLite-Datei nur lesend
(`mode=ro`), legt also auch auf einer leeren Datei keine Tabellen an und ändert
weder Orders noch Risikostopps oder Positionen. Bei einer WAL-Datenbank kann
SQLite leere `-wal`/`-shm`-Sidecars anlegen; die Datenbank selbst bleibt
unverändert.

Je Strategie erscheinen drei Kennzahlen:

- **PSR** (Probabilistic Sharpe Ratio) im rollierenden Fenster von 30 Trades:
  Wahrscheinlichkeit, dass die wahre Sharpe-Ratio über null liegt. Der JSON-
  Verlauf `psr_verlauf` zeigt alle bisherigen Fenster, nicht nur den letzten.
- **CUSUM** der Paper-Renditen gegen die Backtest-Erwartung: höher bedeutet
eine stärkere Unterperformance.
- **Bayes** mit skeptischem Prior: Wahrscheinlichkeit „Edge > 0“ nach den
  bisherigen Paper-Trades unter einem Normalmodell, das die Backtest-Streuung
  als bekannte Breite verwendet.

Die Schwellen kommen nicht aus dem Reel, sondern aus der Verteilung der
Backtest-Trades: PSR und Bayes vergleichen gegen das 5-%-Quantil, CUSUM gegen
das 95-%-Quantil der rollierenden Backtest-Fenster. Bei weniger als 30
Paper-Trades bleiben die Werte leer (`-`). Für eine belastbare Schwelle braucht
es mindestens zehn rollierende Backtest-Fenster; bei 30 Paper-Trades sind das
mindestens 39 Backtest-Trades. Reicht die Referenz nicht, bleiben Werte und
Schwellen leer und der Status nennt den Grund. Paper läuft immer M15. Steht `richter_zeitrahmen` auf
H1, liefert die Diagnose bewusst keine M15-Referenz, statt H1- und
M15-Renditen zu mischen. Validierungen speichern ihren Zeitrahmen im Bericht;
ältere Zeilen ohne diesen Marker werden nicht als Referenz verwendet. Die
Diagnose ist beobachtend und löst keinen Risikostopp aus.

### Weltkugel und Raumschiff (Phase 10–11)

Zwei neue Ansichten im Dashboard, vollständig aus echten Daten:

- **Weltkugel**: Handelsplätze je Symbol, Kurs, 24-h-Änderung, ATR, Regime und Korrelationen
  (letzte 500 Kerzen). Die Landpunkte stammen aus Natural Earth 1:110m
  (Public Domain) und liegen lokal unter `orakel/web/static/data/world-land.json`;
  die Zahlen kommen aus SQLite. Die Abteilungsliste zählt die im gewählten
  Zeitraum tatsächlich zugeordneten Einträge (Informationen, Aufträge,
  Weiterleitungen, dargestellte Marktknoten und Vault-Notizen), nicht die Zahl
  der Agentenläufe; Tooltip und Detail nennen zusätzlich aktive Agenten und
  Läufe. Ein Klick oder Enter auf eine Abteilungszeile öffnet das Detail.
  Scientific Research (ScienceDaily), Books & Publications (Guardian Books),
  Video Intelligence (Vimeo Staff Picks) und External Research (NBER) sind
  über eigene, robots.txt-geprüfte RSS-Feeds angebunden; die Quellenliste
  zeigt ihren Datenstatus statt «kein Feed konfiguriert».
- **Raumschiff**: Pixel-Art-Agenten-Querschnitt mit 103 Company-Agentenräumen in elf
  Abteilungen (A–J und S), Zoom/Pan und rechter Detailspalte. Ein Klick öffnet Rolle,
  Status und Aufgabe; Agentenraum und Konferenz liegen als Gemeinschaftsräume im
  Schiff, die bisherigen Panels bleiben eingeklappt erhalten. Unter 1100 px
  Viewportbreite gilt die kompakte 1500-px-Bühne, ab 1100 px der 2400-px-Grossmodus
  mit 150/180/270 px hohen Räumen, 48-px-Türen und der reicheren Anhang-Pixelkunst.
  Beim Wechsel wird das Schiff neu gezeichnet und neu eingepasst.

### Grenzen dieser Phasen (ehrlich)

- Der Spider bewertet Quellen nach Heuristik, **nicht** inhaltlich durch ein Sprachmodell.
  Er sammelt und ordnet; er zieht keine Handelsentscheidung daraus.
- Die 2D-Welt ist eine Datenansicht, **kein** 3D-Spiel. Der Meister-Prompt erlaubt das
  ausdrücklich, wenn 3D mit den Ressourcen nicht sinnvoll ist.
- Das Paper-Konto ist eine Simulation in SQLite. Echte Kurse und echte Ausführung kommen
  erst über MT5 auf deinem Windows-Rechner.
