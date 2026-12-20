# 24-Stunden-Soak – Abnahmekriterien und Bericht

**Stand:** 20. Dezember 2026 (Speicherwarnung ergänzt am 16. Dezember 2026; Zeitplan-Kriterien der Simulation an die Config-Intervalle angepasst)
**Geltung:** Dauerbetrieb der Orakel-Engine
**Werkzeuge:** `scripts/soak_monitor.py`, `scripts/soak_abnahme.py`,
`scripts/soak_auto_abnahme.py`, `scripts/soak_startklar.py`,
`scripts/soak_vorstart.py`, `scripts/pruefe_backup.py`

---

## 1. Zweck und Grenze

Der Soak beantwortet eine andere Frage als die Testsuite: Bleibt der Betrieb
über einen vollständigen Tag stabil, ohne dass Takt, Jobs, Speicher oder
Datenbank unbemerkt aus dem Rahmen laufen?

Es gibt zwei getrennte Nachweise:

| Nachweis | Was er zeigt | Was er nicht zeigt |
|---|---|---|
| **Simulation** (`--simulieren`) | Scheduler, Persistenz, Backoff und Ressourcenlogik über 24 h virtuelle Zeit | Keine Wanduhr-, Netzwerk- oder Prozessstabilität |
| **Wanduhr-Soak** (`soak_monitor.py`) | Echtes Verhalten über 24 h mit Health- und Tiefen-Samples | Keine vollständige Code-/Sicherheitsprüfung |

**Nur der abgeschlossene Wanduhr-Soak ist eine Betriebsabnahme.** Die
Simulation ist ein reproduzierbarer Vorabtest und darf nicht als echter
24-Stunden-Lauf bezeichnet werden.

**Scope:** Der Soak prüft den Company-/Engine-Betrieb auf dem deployten
Zielhost. Er führt keine Orders aus und ruft keinen Broker auf; Paper-only
bleibt unverändert. Ein bestandener Soak ist keine Freigabe für Live-Trading.

## 2. Reproduktion

### 2.1 Simulation ohne Wartezeit

```bash
python scripts/soak_abnahme.py --simulieren \
  --output-dir artifacts/soak-simulation
```

Erzeugt:

- `artifacts/soak-simulation/report.md`
- `artifacts/soak-simulation/messwerte.json`

Die Simulation verwendet eine virtuelle Uhr, 288 Fünf-Minuten-Takte und
deterministische Stub-Jobs. Sie öffnet keine Netzwerkverbindung und ruft keinen
Broker auf. Der Bericht wird nur bei vollständiger Erfüllung aller Kriterien
mit `BESTANDEN` abgeschlossen.

### 2.2 Echter 24-Stunden-Lauf

Voraussetzungen:

1. Der gewünschte Commit ist deployt.
2. `ORAKEL_TAKT=1` ist auf dem Zielhost gesetzt; `/api/health` meldet den Takt.
3. Railway-/SSH-Zugang für die Tiefen-Samples ist vorhanden.
4. Unter `/data/backups` liegt ein lesbares SQLite-Backup
   (`orakel-*.db`); der Monitor prüft eine Kopie und die Integrität. Vor dem
   Start wird es nach dem Vorstart-Ablauf unten erneuert. Zusätzlich legt
   der Betrieb seit dem Sicherungsjob täglich ein Backup an; die frische
   Probe vor dem Soak bleibt Pflicht.
5. Es werden keine Zugangsdaten, Tokens oder personenbezogenen Daten in den
   Bericht übernommen.

Vor dem Start zusätzlich prüfen:

- Das Ausgabeverzeichnis ist neu oder leer. Eine vorhandene `health.jsonl`
  oder `monitor-status.json` markiert einen abgeschlossenen oder
  abgebrochenen Lauf; der Monitor verweigert dann den Start, statt anzuhängen.
- Der deployte Commit stimmt mit dem geplanten Commit überein und bleibt für
  die gesamte Laufzeit unverändert.
- `/api/health` liefert `status: laeuft`, einen plausiblen `paper_tick` und
  den erwarteten Commit.
- Auf dem Zielhost ist genug freier Speicher für Backups und Probe-Restore
  vorhanden; die DB liegt unter dem 512-MB-Limit.
- Die Railway-CLI wird vom Monitor auf `5.77.0` gepinnt über `npx` geladen.
  Der Monitor sucht den Starter über den `PATH` und findet damit unter Windows
  auch `npx.cmd`. Der erste Tiefen-Abruf kann dadurch etwas länger dauern.
- Der Monitor prüft vor dem ersten Health-Sample mit einem Tiefen-Sample, ob
  Railway-/SSH-Zugang und Probe funktionieren; der Sample wird nicht in die
  Messreihe übernommen. Bei Fehlschlag endet er mit Exit-Code 1, ohne
  `health.jsonl` oder `monitor-status.json` anzulegen. Die inhaltliche Abnahme
  der Tiefenwerte bleibt dem 24-Stunden-Lauf vorbehalten.

**Vorstart-Ablauf: Backup erneuern, Integrität und Restore prüfen,
Startklarheit herstellen**

Seit dem Einbau des Sicherungsjobs legt der Betrieb beim ersten Takt und danach
alle 24 Stunden ein SQLite-Backup an (`sicherung` in `orakel/betrieb.py`,
Modul `orakel/sicherung.py`). Auf dem Zielhost gibt es weiterhin keinen
Cron-Daemon und keinen systemd-Timer; der Job läuft im bestehenden
Takt-Thread. Der Vorstart-Ablauf unten bleibt trotzdem Pflicht: Er erneuert
den Stand unmittelbar vor dem Soak und prüft Integrität und Restore. Ein
vorhandenes automatisches Backup ersetzt diese frische Probe nicht. Der
Nachtlauf mit Backup bleibt zusätzlich als manueller CLI-Aufruf verfügbar
(`python -m orakel.nexus nacht`). Vor jedem Soak ist dieser Ablauf zu
wiederholen:

**Kurzweg: alle drei Schritte in einem Lauf**

```bash
python scripts/soak_vorstart.py
```

Das Skript legt den Tagesstand über Railway-SSH an, prüft Integrität und
Restore (Zeilenzahlen aller Tabellen gegen die laufende Datenbank) und ruft
danach die Startklar-Prüfung auf. Exit-Code `0` bedeutet startklar, `1` eine
fehlerhafte Restore-Probe oder eine offene Bedingung, `2` einen Abbruch vor
der Startklar-Prüfung, weil kein Backup angelegt wurde oder der Zielhost
nicht erreichbar ist. Es startet keinen Soak. Die Einzelschritte unten
bleiben der manuelle Weg, wenn ein Schritt genauer untersucht werden soll.

1. **Backup erneuern.** Das Image enthält `pruefe_backup.py` unter
   `/app/scripts/`. Der Aufruf nutzt die SQLite-Online-Backup-API und ist damit
   auch bei laufender App konsistent (WAL):

   ```bash
   npx --yes @railway/cli@5.77.0 ssh --service orakel \
     --environment production -- \
     python /app/scripts/pruefe_backup.py \
     --db /data/orakel.db --ordner /data/backups --tage 2 --wochen 0
   ```

   Erwartet: `Sicherung: /data/backups/orakel-<JJJJ-MM-TT>.db (... Bytes,
   integrity ok)` und Exit-Code 0. `--tage 2 --wochen 0` begrenzt die
   Aufbewahrung auf **den heutigen Tagesstand und die zwei Tage davor** ohne
   Wochenstand: Das Trial-Volume hat 433 MiB nutzbar und verlangt 192 MiB
   freien Puffer, mehr passt nicht.
   Gelöscht wird erst nach erfolgreichem `integrity_check` und nur nach
   Dateialter; die frisch erzeugte Sicherung bleibt immer stehen. Der
   Vorstart reicht dieselben Grenzen durch, ein Tagesstand desselben Tages
   wird überschrieben. Ohne die Flags gilt der Standard von
   `pruefe_backup.py` (7 Tages- und 4 Wochenstände).

2. **Integrität und Restore prüfen.** Derselbe Aufruf mit `--pruefen` öffnet
   die neueste Sicherung nur lesend (`mode=ro&immutable=1`) und vergleicht die
   Zeilenzahlen aller Tabellen mit der laufenden Datenbank:

   ```bash
   npx --yes @railway/cli@5.77.0 ssh --service orakel \
     --environment production -- \
     python /app/scripts/pruefe_backup.py \
     --db /data/orakel.db --ordner /data/backups --pruefen
   ```

   Erwartet: `Restore-Probe: orakel-<JJJJ-MM-TT>.db · integrity ok · <n>
   Tabellen · OK` und Exit-Code 0. Eine Abweichung oder ein anderer
   Integritätswert blockiert den Start; die Ursache ist vor einem neuen Backup
   zu klären.

3. **Startklarheit prüfen.** Auf dem Messrechner:

   ```bash
   python scripts/soak_startklar.py
   ```

   Das Skript liest das neueste Backup über die Tiefen-Probe und prüft
   Backup-Fenster (Alter ≤ 48 h), Speicherpuffer (> 192 MB),
   Windows-Update-Pause und Netzstrom des Messrechners. Exit-Code 0 bedeutet
   startklar; jeder `[OFFEN]`-Punkt muss vor dem Start behoben sein. Es startet
   keinen Lauf und verändert nichts. Nach einem frischen Backup liegt der
   späteste Start bei Backup-Zeitpunkt + 24 h (48-h-Grenze minus 24-h-Lauf);
   die Ausgabe nennt diesen Zeitpunkt und die Restlaufzeit in Stunden
   (`Start bis … möglich (Restlaufzeit 23.98 h)`).

Start:

```bash
python scripts/soak_monitor.py \
  --duration-hours 24 \
  --interval-seconds 60 \
  --deep-interval-seconds 600 \
  --output-dir artifacts/soak-24h
```

Der Monitor schreibt fortlaufend, setzt einen beendeten Lauf aber **nicht**
fort. Eine vorhandene `health.jsonl` oder `monitor-status.json` im
Ausgabeverzeichnis wird abgelehnt; für einen neuen Lauf ist ein neues
Verzeichnis zu verwenden.

Erzeugt:

- `artifacts/soak-24h/health.jsonl`
- `artifacts/soak-24h/betrieb.jsonl`
- `artifacts/soak-24h/summary.md`
- `artifacts/soak-24h/monitor-status.json` beim Ende, mit `regulaer`,
  `abbruch`, `abbruch_grund` und der gemessenen Dauer

Ein fehlgeschlagener Tiefen-Abruf wird nach 15 s einmal wiederholt. Das
Sample protokolliert `versuche` und bei einem erfolgreichen Retry den
ursprünglichen `erster_fehler`.

Für eine automatische Abnahme nach dem Monitor-Ende kann ein separater
Watcher gestartet werden. Er setzt POSIX-Prozessprüfungen voraus und bricht
unter nativem Windows mit Exit-Code `2` ab; unter Linux/WSL wartet er auf die
Monitor-PID und ruft danach `soak_abnahme.py` auf:

```bash
MONITOR_PID=<pid-des-monitors>
nohup python scripts/soak_auto_abnahme.py \
  --monitor-pid "$MONITOR_PID" \
  --verzeichnis artifacts/soak-24h \
  > artifacts/soak-24h/abnahme-watcher.log 2>&1 &
```

Der Watcher schreibt `abnahme-status.json` mit `exit_code`, `bestanden` und
den Pfaden zu Bericht und Messwerten. Sein Exit-Code entspricht dem der
Abnahme; ohne bestandene Abnahme ist er `1`.

Der Watcher unterscheidet ein **reguläres Ende** von einem **vorzeitigen
Abbruch**:

- Bei einem regulären Ende startet er die Abnahme und setzt
  `monitor_ausgang: "regulaer"` sowie `abnahme_gestartet: true`.
- Bei einem vorzeitigen Monitor-Ende setzt er
  `monitor_ausgang: "abgebrochen"`, `abnahme_gestartet: false` und
  `exit_code: 1`. Die Abnahme wird dann nicht gestartet; der Grund steht in
  `monitor_abbruch_grund`.
- Für ältere Monitore ohne `monitor-status.json` schätzt der Watcher die
  Laufzeit aus `health.jsonl` und wertet einen zu kurzen Lauf als Abbruch.

Die Tiefen-Samples werden mit `scripts/soak_probe.py` auf dem Zielhost
erzeugt. Die Probe liest nur; sie prüft Audit-Kette, Company-Queue und eine
Kopie des neuesten Backups in einem temporären Verzeichnis.

Nach dem Lauf:

```bash
python scripts/soak_abnahme.py --verzeichnis artifacts/soak-24h
```

Er erzeugt `artifacts/soak-24h/report.md` und `messwerte.json`. Der Exit-Code ist
`0`, wenn alle Kriterien bestanden sind, sonst `1`.

### 2.3 Separater Backoff-Fehlerfall

Der Backoff-Mechanismus wird absichtlich mit zwei aufeinanderfolgenden
kontrollierten Fehlern geprüft. Dieser Lauf ist **kein Teil der sauberen
Soak-Abnahme** und verändert weder `artifacts/soak-24h/` noch deren Kriterien:

```bash
python scripts/backoff_fehlerfall.py \
  --output-dir artifacts/backoff-fehlerfall
```

Er erzeugt `report.md` und `messwerte.json`. Der Bericht zeigt:

- erster Spider-Lauf scheitert,
- Backoff wird auf 60 s gesetzt,
- bei +30 s läuft der Job nicht,
- bei +61 s scheitert auch der zweite Lauf,
- der Backoff verdoppelt sich auf 120 s,
- bei +180 s läuft der Job noch nicht,
- bei +182 s läuft er erfolgreich,
- der Fehlerzähler wird zurückgesetzt.

Der Exit-Code ist `0`, wenn diese Erwartung vollständig erfüllt ist.

## 3. Abnahmekriterien

Alle Kriterien sind **harte Kriterien**. Ein einzelner Fehler führt zu
`NICHT BESTANDEN`; Durchschnittswerte dürfen einen Ausfall nicht verdecken.

### 3.1 Wanduhr-Soak

| Kriterium | Schwelle | Begründung |
|---|---:|---|
| Laufzeit | ≥ 23,5 h | Ein 24-h-Lauf darf nicht als Kurztest durchgehen |
| Health-Samples | ≥ 1380 | Bei 60-s-Intervall fehlen höchstens ca. 60 Samples |
| Health-Fehler | ≤ 5 | Einzelne Netz-Hänger sind tolerierbar, kein Dauerausfall |
| Maximale Health-Lücke | ≤ 180 s | Der Takt darf nicht länger unbemerkt stehen |
| Taktstatus | durchgehend `laeuft` | Kein `aus` oder `ueberfaellig` nach dem Start |
| Commit | genau 1 Commit, in jedem Health-Sample vorhanden | Kein unbemerkter Wechsel und keine Lücke in der Commit-Angabe |
| Paper-Ticks | ≥ 288 verschiedene Zeitpunkte | Mindestens ein Takt alle fünf Minuten |
| Letzter Paper-Tick | ≤ 300 s vor dem letzten Health-Sample | Der Takt darf am Ende nicht stehen |
| Tiefen-Samples | ≥ 140 und alle erfolgreich | Bei 10-min-Intervall über 24 h sind ca. 144 Samples zu erwarten; Audit-, Queue- und Backup-Prüfung brauchen vollständige Daten |
| Job-Fehler | 0 | Kein Job darf in den Backoff laufen |
| Job-Backoff | 0 s | Kein verdeckter Fehler-/Wartezyklus |
| Ressourcen-Skips | 0 | Kein Job darf wegen DB/RSS/Speicher pausiert werden |
| Fehlerhafte Jobläufe | 0 | Keine `fehler`-Einträge im Jobprotokoll |
| Audit-Kette | alle Tiefen-Samples `ok` | Keine unbemerkte Manipulation oder Lücke |
| Company-Queue | 0 Dead-Letter, 0 Blocked, max. Alter ≤ 3600 s | Queue darf nicht dauerhaft verstopfen |
| Spider-Läufe | ≥ 3 erfolgreiche Läufe, wenn Spider konfiguriert ist | Der konfigurierte Spider muss gemäss `spider_intervall_minuten` mehrfach erfolgreich gelaufen sein; ohne Spider-Konfiguration entfällt das Kriterium |
| Backup-Restore | Backup vorhanden, `integrity_check` ok, Probe-Restore ok, Alter ≤ 48 h | Sicherung ist lesbar und aktuell |
| DB-Grösse | < 512 MB | Produktives `max_db_mb`-Limit; zusätzlich werden Start, Ende und Delta berichtet |
| Prozess-RSS | < 768 MB | Produktives `max_rss_mb`-Limit |
| Freier Speicher | > 192 MB | Produktives `min_freier_speicher_mb`-Limit; die Frühwarnung bei 208 MB pausiert keine Jobs |

Die Frühwarnung `warn_freier_speicher_mb` (Wert in `config.toml`: 208 MB) ist
kein hartes Abbruchkriterium und kein Ressourcen-Skip: Sie pausiert keine Jobs und lässt
die Abnahmekriterien unverändert. Fällt der freie Speicher in ihren Bereich,
listet `scripts/soak_monitor.py` sie unter „Auffälligkeiten“ und
`GET /api/betrieb` nennt den Grund. Für einen unauffälligen Soak sollte vor
dem Start genug Platz für Backups geschaffen werden, zum Beispiel durch
Entfernen alter Migrations-Backups.

### 3.2 Abbruchkriterien

Der Monitor bricht nicht automatisch ab. Ein vorzeitiges Ende wird vom
Watcher als Abbruch gewertet und löst keine Abnahme aus. Manuell abzubrechen
ist angezeigt, wenn:

- der Taktstatus länger als 180 s nicht `laeuft` ist oder Health-Abrufe
  dauerhaft fehlschlagen,
- der deployte Commit während des Laufs wechselt,
- die DB das 512-MB-Limit erreicht, der RSS das 768-MB-Limit überschreitet
  oder der freie Speicher unter 192 MB fällt,
- Audit-Kette, Company-Queue oder Backup-Restore wiederholt fehlerhaft sind,
- der Zielhost oder die Messstrecke nicht mehr verlässlich erreichbar ist.

Nach einem Abbruch werden Verzeichnis und Grund gesichert. Der Lauf wird
**nicht** im selben Verzeichnis fortgesetzt; für die Wiederholung ist ein
neues Ausgabeverzeichnis zu verwenden.

### 3.3 Simulation

Die Simulation prüft zusätzlich deterministisch:

| Kriterium | Schwelle |
|---|---:|
| Virtuelle Dauer | 24,00 h |
| Takte | exakt 288 |
| Taktstatus | 288/288 `ok` |
| Takt-Monitor | `laeuft` |
| Job-Fehler / Backoff / Skips | je 0 |
| DB / RSS / freier Speicher | innerhalb der produktiven Grenzen |
| Job-Plan | aktive Jobs und Intervalle entsprechen `config.toml` |
| Spider-Zeitplan | alle Läufe gemäss `spider_intervall_minuten` im 5-Minuten-Raster; nicht aktiv: keine Läufe |
| Job-Zeitpläne (ohne Spider) | Läufe und Zeitpunkte je konfiguriertem Intervall im 5-Minuten-Raster |
| Health-Simulation | 1440 Samples, maximale Lücke 60 s |

Die Soll-Zeitpläne werden aus den aktiven Jobs und Intervallen in `config.toml`
berechnet und gegen die tatsächlichen Aufrufzeitpunkte geprüft. Der erste Takt
ist sofort fällig, danach der erste Takt ab Laufzeit + Intervall. Jobs mit
Intervall 0 oder höchstens 5 Minuten laufen in jedem der 288 Takte; längere
Intervalle laufen entsprechend seltener.

Die Queue-Altersmessung der Simulation verwendet einen **absichtlich offenen
synthetischen Task**. Der Wert zeigt, dass die Alterskennzahl funktioniert; er
ist kein Nachweis über eine reale Produktionsqueue. Der Wanduhr-Monitor erfasst
die echte Company-Queue in jedem Tiefen-Sample. Die Simulation prüft die
Audit-Kette, aber keinen Backup-Restore.

## 4. Bericht und Nachweise

Ein abgeschlossener Wanduhr-Soak wird mit folgenden Dateien abgelegt:

```text
artifacts/soak-24h/
  health.jsonl
  betrieb.jsonl
  summary.md
  report.md
  messwerte.json
```

Der Bericht enthält:

- Ergebnis `BESTANDEN` oder `NICHT BESTANDEN`
- Commit und Messzeitraum
- eine Tabelle aller Kriterien mit Messwert und Status
- die Rohwerte als JSON
- die Grenzen der Aussage

`summary.md` bleibt die ausführliche Verlaufsdarstellung; `report.md` ist die
formale Abnahme. Beide werden nicht versioniert, weil sie Messdaten und
Laufzeitinformationen enthalten können. `report.md` weist zusätzlich
Health-Lücken, Backoff, Audit-Status, offene Queue-Aufgaben, Queue-Alter,
Backup-Integrität, Spider-Läufe sowie DB-Start, DB-Ende und DB-Delta aus.

Pflichtangaben im Bericht:

- Ergebnis, Modus, Commit, Start und Ende,
- die vollständige Kriterientabelle mit Messwert und Status,
- Health- und Tiefen-Sample-Zahlen,
- `queue_offen`, Dead-Letter, Blocked und maximales Queue-Alter,
- DB-Start, DB-Ende, DB-Delta und DB-Maximum,
- Spider-Läufe und ob Spider konfiguriert war,
- die Grenzen der Aussage gemäß Abschnitt 5.

## 5. Was der Soak nicht abdeckt

- **Audit-Kette:** Sie wird in jedem Tiefen-Sample geprüft, aber nicht bei
  jedem Health-Abruf.
- **Company-Queue:** Dead-Letter, Blocked und das maximale Alter offener
  Aufgaben sowie die Zahl offener Aufgaben werden geprüft; Lease-Recovery und
  einzelne Retry-Pfade nicht.
- **Backoff-Fehlerfall:** Der gezielte Fehlerfall in
  `artifacts/backoff-fehlerfall/` belegt zwei aufeinanderfolgende Fehler und
  die Verdopplung des Backoffs, ist aber kein Teil der sauberen
  24-Stunden-Abnahme.
- **Backup und Restore:** Der Soak prüft eine Kopie des neuesten Backups
  (`integrity_check` und Lesbarkeit); der Vorstart-Ablauf vergleicht zusätzlich
  die Zeilenzahlen mit der laufenden Datenbank. Ein vollständiges Live-Rollback
  oder ein Restore-Test mit Dienstneustart ist damit nicht bewiesen.
- **Broker/Order:** Es gibt keinen Broker-Aufruf; Paper-only wird durch die
  bestehenden Invariantentests geschützt.
- **Externe Dienste:** Ein Ausfall von Railway, GitHub oder Healthchecks ist
  kein Beweis für einen Fehler der Engine, verhindert aber die Abnahme.
- **Safari/Hardware:** Der Soak ist kein Browser- oder Gerätetest.

## 6. Umgang mit einem Fehlschlag

1. `report.md` und die fehlgeschlagenen Kriterien sichern.
2. Ursache aus `summary.md`, `health.jsonl` und `betrieb.jsonl` bestimmen.
3. Keine Kriterien nachträglich lockern, um den Lauf zu retten.
4. Fix umsetzen und den **vollständigen** 24-Stunden-Lauf wiederholen.
5. Erst danach `BESTANDEN` dokumentieren.

Ein Lauf mit fehlenden Tiefen-Samples ist nicht bestanden, auch wenn die
Health-Werte gut aussehen. Ohne Tiefen-Samples sind Job-Fehler, Backoff,
Ressourcen-Skips, Audit-Kette, Company-Queue und Backup-Restore nicht belegbar.
