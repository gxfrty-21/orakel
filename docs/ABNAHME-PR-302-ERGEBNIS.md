# Ergebnis der Windows-/MT5-Abnahme zu PR #441 (22.12.2026)

**Gegenstand:** Windows-Transportclient, Intraday-Wächter und Task-Scheduler aus PR #441 auf dem Abnahmerechner HPGIANLUCA. Grundlage ist der [Ablaufplan](ABNAHME-PR-302.md).

**Gesamtergebnis:** **nicht vollständig bestanden, Abnahme offen.** Die lokal ausführbaren Fälle sind bestanden, einschliesslich der ergänzenden Netzwerk-/Retry-Fälle N1–N14 und 6.4 im Intraday-Modus; die reale Abnahme-Serverstrecke, die Tagesblock-Varianten der Netzwerkfälle, die zeitgebundenen Fälle und der Schlaf-/Aufwachtest S7 fehlen. PR #441 wurde nicht gemergt.

## Umgebung und Sicherheitsgrenzen

- Rechner: HPGIANLUCA, Benutzer HPGIANLUCA\\Gianluca, kein Administrator.
- Windows: 10.0.26300 (Build 26300), Windows PowerShell 5.1.26100.10248.
- MetaTrader 5: Version 5.0.0.6416, MetaQuotes-Demo, Symbole EURUSD und US500, Serverzeitzone Europe/Athens (EET, UTC+2), lokale Zeitzone W. Europe Standard Time (CET, UTC+1). Aktive Handelssitzung am 22.12.2026 mit frischen M15-Kerzen.
- Kein freigegebener Abnahme-Server vorhanden. Alle HTTP-Prüfungen liefen gegen den lokalen Loopback-Stub auf `127.0.0.1:18080`; die Produktionsinstanz wurde nicht kontaktiert. Die Token-Umgebungsvariable ist gesetzt; ohne freigegebene Abnahme-Serverinstanz mit passender Key-ID, aktiviertem Transport und gesetztem Bootstrap-Marker ist die reale Strecke nicht ausführbar.
- Alle Zustände, Konfigurationen und Nachweise liegen isoliert unter `%LOCALAPPDATA%\Orakel\Abnahme`. Die produktiven Tasks blieben unverändert (`Ready`), die vier Abnahmetasks wurden vollständig entfernt.
- Der Transport-Token wurde nie ausgegeben oder in Dateien, Logs, Statusdateien oder Task-XML geschrieben. Die Benutzerumgebungsvariable war bereits vor Beginn mit demselben Wert wie die Sitzungsvariable gesetzt; sie wurde nicht neu gesetzt und nicht verändert (`tokenUserGesetzt=false`).
- Paper-only; Paper-Sperre, `order_freigabe` und Risikogrenzen wurden nicht angefasst. Keine fremden uncommitteten Änderungen wurden übernommen.

## Befunde und Korrekturen

1. **Intraday-Export enthielt die laufende M15-Kerze.** I2 erzeugte vor der Korrektur innerhalb derselben M15-Kerze neue Hashes und einen zweiten Upload, weil Close und Tick-Volumen der laufenden Kerze sich änderten. Fix in `scripts/transport_client.py`: Es werden nur Kerzen exportiert, deren Schlusszeit erreicht ist (`kerze.zeit + 15 Minuten <= Serverzeit`). Regressionstest in `tests/test_transport_client.py`, Beschreibung in `docs/TRANSPORT-WINDOWS.md` nachgezogen. I1/I2/I3 wurden danach mit leerem Zustand wiederholt und bestanden.
2. **Scheduler-Skripte ohne UTF-8-BOM.** Windows PowerShell 5.1 las `scripts/windows_transport_task.ps1` ohne BOM als ANSI und erzeugte dadurch verstümmelte Tasknamen mit Umlauten; S2/S3 schlugen zunächst fehl. Beide Skripte (`windows_transport_task.ps1`, `windows_transport_run.ps1`) haben jetzt UTF-8-BOM; ein Regressionstest prüft das. Die fehlerhafte Registrierung wurde entfernt, danach liefen S2–S6 mit korrekten Namen.
3. **CRLF in PowerShell-Konfigurationsregexen.** Die Regexe in `docs/ABNAHME-PR-302.md` verwenden jetzt `\r?$`, damit sie auch auf CRLF-Konfigurationsdateien (wie `scripts/transport_client.example.toml`) greifen.
4. **Hinweis zur Principal-Prüfung in S3.** Windows normalisiert den interaktiven Principal in `Principal.UserId` zu `Gianluca` (produktive Tasks zeigen dasselbe); die Task-XML enthält die SID des angemeldeten Benutzers, die mit der aktuellen Benutzer-SID übereinstimmt. Die Abnahme akzeptiert diese Normalisierung und prüft zusätzlich die SID.
5. **Statusdetails bei globalem Stopp im Intraday-Modus angeglichen.** Der Client schreibt bei `auth` und `transport_deaktiviert` im Intraday-Modus jetzt `details={"modus":"intraday"}` ohne `codes`; im Tagesblock bleibt es bei `details={}`. Der parametrisierte Regressionstest `test_intraday_globaler_stopp_schreibt_modus_ohne_codes` prüft 401/`auth` und 503/`transport_deaktiviert` (Exit 3, ein Request, Status blockiert, `details={"modus":"intraday"}`, kein `codes`). N9 und N10 wurden am 22.12.2026 um 10:33 lokal erneut gegen den Stub geprüft; beide bestanden, Evidenz unter `evidenz\N9-N10-intraday-20261222-103346`. Die fokussierten Transporttests liefen mit 83 bestandenen Tests.

## Ergebnisse der lokalen Abnahme

Zeiten sind lokale Zeit (CET), sofern nicht anders angegeben. Serverzeit ist eine Stunde voraus.

| ID | Zeit | Exit | Status / Record | Requests | SHA-256 / Ergebnis |
|---|---|---:|---|---:|---|
| Setup | 22.12.2026 09:07 | 0 | `--check-config` gültig; `--init-state`: `erfolg`, `grund=null`, Hinweis `leerer Zustand angelegt` | 0 | `state.json` vorhanden, `status_intraday.json` fehlt, `staging/`, `sent/`, `intraday/` leer |
| S1 | 09:07 und erneut 09:26 | 0 | `-WhatIf` normal und `-NoIntraday`; 0 Tasks registriert | 0 | 4 Tasks geplant; lokale Zeiten: 00:15 Server = 23:15 lokal, Frühschluss 12:15/16:15/22:15 lokal, Intraday 23:05 lokal, Intraday-Wächter 23:12 lokal; mit `-NoIntraday` keine Intraday-Zeilen |
| S2 | 09:23 | 0 | 4 reale Tasks registriert | 0 | `Orakel Transport Abnahme`, `... Wächter`, `... Intraday`, `... Intraday Wächter`; Status `Ready` |
| S3 | 09:23 | 0 | Trigger, Settings, Principal und XML geprüft | 0 | Tagesblock/Wächter je 4 Trigger; Intraday/Wächter je 1 Trigger mit `PT15M` ohne Dauer; Abstand Intraday zu Intraday-Wächter 7 Minuten; `Interactive`/`Limited`, SID des Benutzers; XML ohne Token, `Authorization` oder `Bearer` |
| S4 | 09:23–09:24 | teilweise | Tagesblock-Task: Exit 3, `blockiert`, `grund=null`, `details.codes=[3,3]`; Intraday-Task: Exit 0, `erfolg`; Wächter-Task: Exit 0, Alarm `kein_erfolg` (1→2); Intraday-Wächter-Task: Exit 0, Alarme unverändert (2→2) | 2 (Stub, Intraday) | Tagesblock wegen `daten_veraltet` (letzte Kerze 21.12. 23:45 Serverzeit, 4-h-Frischegrenze) **nicht bestanden**; Intraday-Task: `intraday_upload_erfolg` für EURUSD/US500, letzte Kerze 10:00 Serverzeit, `details.codes=[0,0]`, Exit 0; Intraday-Wächter ohne neuen Alarm. S4 insgesamt offen |
| S5 | 09:24 | 0 | Entfernen und Registrierung mit `-NoIntraday` | 0 | Nur die zwei Tagesblock-Tasks vorhanden; Intraday-Task und Intraday-Wächter fehlen |
| S6 | 09:24–09:25 | 0 | Alle vier Abnahmetasks entfernt; Abschlussprüfung: 0 Abnahmetasks | 0 | Produktive Tasks unverändert `Ready`; Benutzer-Token unverändert |
| S7 | 09:26 | — | nicht durchgeführt | — | Offen: keine Adminrechte für `powercfg /waketimers` (Exit 1), `RTCWAKE` im Netzbetrieb `0` (DC deaktiviert), S3-Standby nicht verfügbar, aktive Handelssitzung. `powercfg /devicequery wake_armed` nennt HP 4G Cat19, USB4, Fingerprint und Intel Wi-Fi. Evidenz unter S7 |
| A1/A2/A3 | — | — | nicht durchgeführt | — | Keine freigegebene Abnahme-Serverinstanz und kein Abnahme-Token; kein Server-Ledger-Nachweis |
| I1 | 09:11:47 | 0 | `erfolg`, `grund=null`, `details.modus=intraday`, `details.codes=[0,0]`; 2 Records `erfolgreich`, HTTP 200, `server_code=importiert`, `versuche=1`, `staged_path=intraday/...` | 2 | Je Symbol ein Request: EURUSD `bb62baf8b3df8075d9b517e93bd4cfb348a519404e7c424b5858b9d5b6c0b04a`, US500 `d3f409b1519026ba2c268b8746758cdfcdc59926dec3eab1dd526fa3788e9866`; letzte enthaltene abgeschlossene Kerze 09:45 Serverzeit |
| I2 | 09:11:49 | 0 | `erfolg`, Record unverändert, Log `intraday_unveraendert` | 0 | Beide SHA-256 unverändert; kein neuer Upload, Datei unter `intraday/` unverändert |
| I3 | 09:15:04 | 0 | `erfolg`, `details.codes=[0,0]`, 2 neue Records `erfolgreich`, HTTP 200, `importiert`, `versuche=1` | 2 | Neue SHA-256 nach Schluss der 10:00-Kerze: EURUSD `0a7f91bc79e1e91c41c95d4cdab90230a0f32363b20fc83241372a8126a49327`, US500 `8e74bcf5d366d5af03aab2523b1ddce489a52510fdd1e1970f8e02713cba84c1`; Datei-SHAs stimmen; Log `intraday_upload_erfolg`; `sent/` leer |
| I4 | — | — | nicht durchgeführt | — | Aktive Handelssitzung; der Fall verlangt eine Zeit ausserhalb der Sitzung bzw. ohne frische Kerzen. Offen |
| I5 | — | — | nicht eingetreten | — | Kein erfolgreicher Tagesblock mit `handelstag` = heutigem Server-Handelstag vorhanden; nach Servermitternacht bucht der S4-Tagesblock den Vortag, daher laut Ablaufplan kein I5-Lauf und keine same-day-Variante vorgesehen |
| W1 | 09:12:56 | 0 | Fixture frischer Erfolg; 0→0 Alarme | 0 | Kein neuer Alarm, Laufzeit 0,33 s |
| W2 | 09:13:17 | 0 | Statusdatei fehlt; 0→1 Alarm | 0 | `intraday_lauf_ausgeblieben`, Text nennt `status_intraday.json` und `15 Minuten`; Laufzeit 20,36 s |
| W3 | 09:13:37 | 0 | Fixture 30 Minuten alt; 1→2 Alarme | 0 | `intraday_lauf_ausgeblieben`, Text nennt Alter über 20 Minuten; Laufzeit 20,59 s |
| W4 | 09:13:38 | 0 | Frischer Fehlerstatus; 2→3 Alarme | 0 | `intraday_kein_erfolg`, Text `Status transient, Grund netzwerk`; Laufzeit 0,36 s |
| W5 | 09:13:38 | 0 | Statusdatei fehlt, Log `intraday_lauf_bereits_aktiv`; 3→3 Alarme | 0 | Kein neuer Alarm, keine Wartezeit, Laufzeit 0,31 s |
| W6 | 09:13:39 | 0 | ohne MT5 (falscher `terminal_pfad`), Datei fehlt; 0→0 Alarme | 0 | Warnung `WARNUNG Intraday-Wächter: ...` auf stderr, Exit 0, kein Alarm; Variante **ausserhalb der Sitzung** nicht durchgeführt und offen |
| W7 | 09:13:39 | 0 | Runner-Alarm bei Exit-Code 2; 3→4 Alarme | 0 | `task_fehler`, Text nennt `Orakel Transport Intraday`, `Exit-Code 2`, `Status: transient`, `Grund: netzwerk` |
| N15 | 09:16:44 | 3 | `status_intraday.json` `blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday`; Record `blockiert`, `grund=bootstrap`, `versuche=1` | 1 | Stub `bootstrap`, HTTP 409; `uploads` leer |
| N16 | 09:16:46 | 3 | `status_intraday.json` `blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday`; Record `blockiert`, `grund=daten_veraltet`, `versuche=1` | 1 | Stub `veraltet`, HTTP 409; `uploads` leer |
| F1 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=state_fehlt` | 0 | Staging-Datei unverändert |
| F2 | — | — | nicht durchgeführt | — | Offen: braucht einen frischen Tagesblock für die Staging-Vorbereitung |
| F3 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=lock_fehler` | 0 | Lock-Verzeichnis; kein Request |
| F4 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=state_unlesbar` | 0 | Kein Request |
| F5 | 22.12.2026 | 3 | `--check-config` ohne Pflichtzeitzone | 0 | Fehlermeldung nennt `server_zeitzone`/`server_versatz_stunden`; keine MT5-/HTTP-Aktion, kein Status geschrieben |
| F6 | 22.12.2026 | 3 | `blockiert`, `grund=auth` | 0 | Token fehlt; kein Request, kein Tokenwert ausgegeben |
| F7 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=state_fehlt_init` | 0 | Kein Zustand automatisch angelegt |
| F8 | 22.12.2026 | 4 | `mt5_nicht_verfuegbar`, `grund=mt5_start` | 0 | Falscher `terminal_pfad`; kein Request |
| F9 | 22.12.2026 | 5 | `status_intraday.json`: `state_reparatur_erforderlich`, `grund=state_fehlt`; kein `status.json` | 0 | Intraday-Datei unverändert |

**Hinweis zu den Request-Zahlen:** Die Intraday-Konfiguration enthält zwei Symbole (EURUSD, US500); deshalb erzeugt ein neuer Intraday-Schnappschuss je Lauf zwei Requests (I1, I3, S4-Intraday). Die Netzwerk-Testkonfiguration für N15/N16 wurde auf EURUSD reduziert, damit die erwartete Zahl von genau einem Request je Fall gilt.

## Ergänzende Netzwerk-/Retry-Fälle im Intraday-Modus (N1–N14, 6.4)

**Abgrenzung:** Diese Läufe prüfen die gemeinsame HTTP-/Retry-Logik ergänzend im Intraday-Modus (`--once --intraday`) gegen den lokalen Loopback-Stub auf `127.0.0.1:18080`. Sie sind **keine** Tagesblock-Abnahme: Die Tagesblock-Varianten von N1–N14 und 6.4 bleiben wegen der 4-h-Frischegrenze offen (siehe unten). Zeitpunkt des Ergänzungslaufs: 22.12.2026, 09:57 lokal. Verwendet wurde `transport-netz.toml` mit `symbole=["EURUSD"]`, `timeout_sekunden=1`, `basis_sekunden=0`, `jitter_sekunden=0`, `retry_after_max_sekunden=1`, Zustand `state-netz`, Status `status_intraday.json` und Records unter `state.json` → `intraday`; vor jedem Fall wurde der Zustand zurückgesetzt. Kein Produktionsserver wurde kontaktiert.

Für N1/N2 wurde die URL vor dem Zustands-Reset auf `http://127.0.0.1:18081/api/daten/import` bzw. `https://nicht-vorhanden.invalid/api/daten/import` geändert und danach wieder auf den Stub-Endpunkt zurückgesetzt. „Requests“ zählt Stub-Anfragen; bei N1/N2 protokolliert der Stub 0 Anfragen, der Record zeigt 2 Client-Verbindungsversuche.

| ID | Exit | Requests | `status_intraday.json` | Intraday-Record | Ergebnis |
|---|---:|---:|---|---|---|
| N1 | 2 | 0 (2 Client-Versuche) | `transient`, `grund=null`, `details.modus=intraday`, `codes=[2]` | `wartend`, `grund=netzwerk`, `server_code=netzwerk`, `versuche=2`, `http_status=null` | bestanden; Verbindung zu Port 18081 abgelehnt |
| N2 | 2 | 0 (2 Client-Versuche) | wie N1 | wie N1 | bestanden; DNS-Auflösung für `.invalid` schlägt fehl |
| N3 | 2 | 2 | wie N1 | `wartend`, `grund=netzwerk`, `server_code=netzwerk`, `versuche=2`, `http_status=null`; Laufzeit 2,39 s | bestanden; 2 × Timeout (1 s) |
| N4 | 2 | 2 | wie N1 | `wartend`, `grund=netzwerk`, `server_code=netzwerk`, `versuche=2`, `http_status=null` | bestanden; 2 × Verbindungsreset |
| N5 | 2 | 2 | `transient`, `grund=null`, `details.modus=intraday`, `codes=[2]` | `wartend`, `grund=server_500`, `server_code=server_500`, `http_status=500`, `versuche=2` | bestanden |
| N6 | 2 | 2 | wie N5 | `wartend`, `grund=server_507`, `server_code=server_507`, `http_status=507`, `versuche=2` | bestanden |
| N7 | 2 | 2 | wie N5 | `wartend`, `grund=server_429`, `server_code=server_429`, `http_status=429`, `versuche=2` | bestanden; Abstand der beiden Stub-Anfragen 1 s (`Retry-After: 1`) |
| N8 | 2 | 2 | wie N5 | `wartend`, `grund=import_belegt`, `server_code=import_belegt`, `http_status=409`, `versuche=2` | bestanden; Abstand der beiden Stub-Anfragen 1 s (`Retry-After: 1`) |
| N9 | 3 | 1 | `blockiert`, `grund=auth`, `details={"modus":"intraday"}` (ohne `codes`) | `blockiert`, `grund=auth`, `server_code=token_ungueltig`, `http_status=401`, `versuche=1` | bestanden; globaler Stopp, kein Retry (neu geprüft 10:33) |
| N10 | 3 | 1 | `blockiert`, `grund=transport_deaktiviert`, `details={"modus":"intraday"}` (ohne `codes`) | `blockiert`, `grund=transport_deaktiviert`, `server_code=transport_deaktiviert`, `http_status=503`, `versuche=1` | bestanden; globaler Stopp, kein Retry (neu geprüft 10:33) |
| N11 | 3 | 1 | `blockiert`, `grund=null`, `details.modus=intraday`, `codes=[3]` | `quarantaene`, `grund=hash_mismatch`, `server_code=hash_mismatch`, `http_status=400`, `versuche=1`, `staged_path=quarantine/EURUSD_M15_20261222.csv`; `.error.json` vorhanden | bestanden |
| N12 | 0 | 1 | `erfolg`, `grund=null`, `details.modus=intraday`, `codes=[0]` | `erfolgreich`, `grund=null`, `server_code=importiert`, `http_status=200`, `versuche=1`; Datei unter `intraday/` | bestanden |
| N13 | 0 | 1 | wie N12 | `erfolgreich_degraded`, `grund=null`, `server_code=importiert`, `http_status=200`, `versuche=1`; Warnung `Teilwiederherstellung: Stub-Test` | bestanden |
| N14 | 0 | 1 | wie N12 | `erfolgreich`, `grund=null`, `server_code=bereits_vorhanden`, `http_status=200`, `versuche=1` | bestanden |

**Hinweise zu den Intraday-Abweichungen:** Im Intraday-Modus bleibt die erfolgreiche Datei unter `intraday/` (nicht `sent/`; die `sent/`-Ablage gehört zum Tagesblock und ist auch bei I1–I3 leer). Bei den globalen Stopps N9/N10 schreibt der Client `status_intraday.json` nach der Angleichung mit `details={"modus":"intraday"}` und ohne `codes`; der frühere Lauf um 09:57 zeigte noch `details={}`. Im Tagesblock bleibt bei globalen Stopps `details={}` ohne `modus` und ohne `codes`. Bei allen Fällen mit Stub-Anfragen war die Request-ID je Record und Anfrage identisch; `uploads` blieb leer. Die Abstände in N7/N8 wurden aus dem sekundengenauen Stub-Log gelesen.

### 6.4 Retry-Budget, Request-ID und Retry-After (Intraday)

Ausgangszustand mit `Reset-NetzState`, Stub `--modus 500`; vier Läufe `--once --intraday` ohne Zustands-Reset. Alle vier Läufe lagen im selben M15-Schnappschuss (SHA-256 `d7bcf0a17eb212ac57f1a94461bfab79ad3fb59ed8a8d9719382bffaeffce221`, letzte Kerze `2026-12-22T10:30:00`).

| Lauf | Exit | `versuche` | Stub-Requests gesamt | `status_intraday.json` | Intraday-Record |
|---|---:|---:|---:|---|---|
| 1 | 2 | 2 | 2 | `transient`, `grund=null`, `details.modus=intraday`, `codes=[2]` | `wartend`, `grund=server_500` |
| 2 | 2 | 4 | 4 | wie Lauf 1 | `wartend`, `grund=server_500` |
| 3 | 2 | 6 | 6 | wie Lauf 1 | `wartend`, `grund=server_500` |
| 4 | 3 | 6 | 6 | `blockiert`, `grund=null`, `details.modus=intraday`, `codes=[3]` | `blockiert`, `grund=budget`; kein weiterer Request |

Die Request-ID `a5f4739ea748418bb375460ca14f7463` ist in allen sechs Stub-Anfragen und im Upload-Record identisch. Insgesamt sah der Stub genau 6 Requests. Der Retry-After-Abstand wurde in N7/N8 mit 1 s je Anfragepaar geprüft. Ergebnis: **6.4 im Intraday-Modus bestanden.**

**Offene Fälle wegen fehlender Abnahme-Serverinstanz:** A1, A2, A3 sowie die Server-Ledger-Nachweise zu I1/I2/I3. Der lokale Stub belegt nur das Clientverhalten, nicht die Buchung auf der Abnahme-Serverinstanz.

**Offene Fälle wegen der 4-h-Frischegrenze:** Der letzte abgeschlossene Handelstag ist der 21.12.2026 mit letzter Kerze 23:45 Serverzeit; am 22.12.2026 gegen 10:xx Serverzeit ist ein Tagesblock älter als 4 Stunden. Deshalb wurden die Tagesblock-Varianten von N1–N14 und 6.4, F2 und der Tagesblock-Teil von S4 nicht ausgeführt. I5 wird nach Servermitternacht nicht ausgeführt, sondern laut Ablaufplan als „nicht eingetreten“ dokumentiert (S4-Tagesblock = Vortag). Die ergänzenden Intraday-Läufe zu N1–N14 und 6.4 (eigener Abschnitt) belegen die gemeinsame Netzwerk-/Retry-Logik, ersetzen aber die Tagesblock-Abnahme nicht. Ein Lauf würde vor dem HTTP-Pfad mit `daten_veraltet` stoppen. Diese Fälle brauchen ein Zeitfenster nach Servermitternacht, solange der letzte abgeschlossene Handelstag frisch ist.

**Vorbereitung für das Fenster nach Servermitternacht:** Das lokale Harness `%LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py` ist bereit. Die Vorprüfung prüft Konfigurationen (nur `127.0.0.1`), Ports, Benutzer-Token, fehlende Abnahmetasks und die MT5-Frische für EURUSD und US500 und bricht bei stale Daten mit Exit 2 ohne Änderungen ab. Aktueller Stand (22.12.2026, 10:32 lokal): letzte Kerze 21.12. 23:45 Serverzeit, 11,8 h alt, beide Symbole `daten_veraltet`, daher nicht bereit. Der Aufruf im Fenster ist `.venv\Scripts\python.exe %LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py --vorpruefung` und danach ohne `--vorpruefung`. Ein voller Lauf führt N1–N14 und 6.4 im Tagesblock gegen den Stub aus, prüft F2 mit korrupter Staging-Datei, registriert die vier Abnahmetasks mit sicheren 06:00-Trigern für den S4-Tagesblock-Teil und den Tagesblock-Wächter und entfernt sie danach wieder; produktive Tasks werden nicht angefasst. Die Scheduler-Registrierung und -Entfernung wurde am 22.12.2026 um 10:32 lokal mit `--aufgaben-probe` bestanden. I5 prüft zuerst die dokumentierte Vorbedingung: Nach Servermitternacht gehört der S4-Tagesblock zum Vortag, während der Intraday-Tag der neue Tag ist; dann gilt I5 laut Ablaufplan verbindlich als `nicht_eingetreten` (keine separate same-day-Variante). Für den Skip-Zweig läuft zusätzlich eine isolierte, synthetische `I5-Fixture` auf `state-i5` (rein ergänzende lokale Prüfung des Skip-Zweigs, keine zusätzliche Pflichtabnahme und kein Ersatz für einen echten Tagesblock-Lauf); sie wurde am 22.12.2026 um 10:35 lokal bestanden (Exit 0, `details.modus=intraday`, `codes=[0,0]`, 0 Requests, 2 Skip-Ereignisse). Die Evidenz des vollen Laufs landet unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\Tagesblock-<Zeitstempel>`.

**Weitere offene Fälle:** I4 und die W6-Variante ausserhalb der Sitzung brauchen ein sitzungsfreies Zeitfenster ohne frische Ticks. S7 (Schlaf/Aufwachen) braucht ein Wartungsfenster, Administratorrechte für die vollständige `powercfg`-Prüfung und eine funktionierende Hardware-Weckquelle; der Test wurde nicht durchgeführt und ist nicht bestanden.

## Nachweise

Die Rohnachweise liegen lokal unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz` (je Fall Status-, Zustands- und Logdateien, Stub-Logs, CSV-Dateien mit SHA-256, Task-XMLs, Scheduler-Ausgaben, powercfg-Ausgaben) sowie in den Transcripts `%LOCALAPPDATA%\Orakel\Abnahme\abnahme-transcript.txt` und `%LOCALAPPDATA%\Orakel\Abnahme\abnahme-scheduler-transcript.txt`. Die ergänzenden Intraday-Netzwerkfälle liegen unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\N1-N14-intraday` und `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\6.4-intraday` (je Fall Status-, Zustands- und Logdateien, Stub-Log, CSV-Kopien und `ergebnis.json`, für 6.4 zusätzlich `lauf1` bis `lauf4`). Eine Prüfung auf den Tokenwert in allen Evidenzdateien und Transcripts ergab keine Treffer (einschliesslich der 229 Dateien der neuen Netzwerk-Evidenz). Die Rohdateien wurden nicht versioniert; dieser Bericht fasst die geprüften Ergebnisse zusammen.

## Was für den Abschluss benötigt wird

1. Eine ausdrücklich freigegebene Abnahme-Serverinstanz mit Abnahme-Token/Key-ID, aktiviertem Transport und gesetztem Bootstrap-Marker für die reale Strecke A1/A2/A3 sowie die Server-Ledger-Prüfung zu I1/I2/I3.
2. Ein Zeitfenster nach Servermitternacht innerhalb der 4-h-Frischegrenze für die Tagesblock-Varianten von N1–N14 und 6.4, F2 und den Tagesblock-Teil von S4; das Harness unter `%LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py` ist dafür vorbereitet. I5 gilt nach Servermitternacht laut Ablaufplan als „nicht eingetreten“, weil der S4-Tagesblock den Vortag bucht; eine same-day-Variante ist nicht vorgesehen.
3. Ein sitzungsfreies Zeitfenster für I4 und W6 sowie ein Wartungsfenster mit Administratorrechten und Weck-Hardware für S7.

## Abnahme-Fahrplan für die offenen Fälle

Voraussetzung für die Serverfälle: eine ausdrücklich freigegebene Abnahme-Serverinstanz mit Abnahme-Token/Key-ID, aktiviertem Transport und gesetztem Bootstrap-Marker.

| Zeitfenster | Fälle | Ablauf und Nachweise |
|---|---|---|
| **Nach Servermitternacht:** 00:00–03:45 Serverzeit (23:00–02:45 lokale CET; Server Europe/Athens UTC+2) | Tagesblock-Varianten N1–N14 und 6.4, F2 und Tagesblock-Teil S4 (Loopback-Stub); I5 dokumentieren | Zuerst `.venv\Scripts\python.exe %LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py --vorpruefung` aufrufen; nur bei Exit 0 weiter. Das Fenster endet früher, wenn die letzte M15-Kerze älter ist. Danach der volle Harness-Lauf. I5 ist kein eigener Lauf: „nicht eingetreten“ mit Handelstag aus `S4/ergebnis.json` und Intraday-Handelstag aus der I5-Vorprüfung belegen. Nachweise: `evidenz\Tagesblock-<Zeitstempel>`, Status- und State-Dateien, S4-Ergebnis, Vorprüfungsausgabe. |
| **Nach Servermitternacht** (gleiches Fenster, freigegebener Abnahme-Server) | A1 und A2 auf dem Abnahme-Server | Frischen Tagesblock voraussetzen. A1: genau eine Server-Ledger-Buchung mit passendem Symbol, Zeitrahmen und `bis`; Datei-SHA-256 prüfen. A2 direkt danach: Exit 0, kein neuer Upload und keine zweite Ledger-Zeile, Log `tag_bereits_erfolgreich`. Nachweise: `status.json`, State-Record, CSV-SHA-256, Ledger-Abfrage vor/nach A2, Token-Scan ohne Treffer. |
| **Laufende Handelssitzung** mit frischen M15-Kerzen für EURUSD und US500 (z. B. Vormittag bis Abend lokal) | A3 und I1–I3 auf dem Abnahme-Server; Server-Ledger-Nachweise | Vorher frische Kerzen und Ticks prüfen. A3 nur, wenn der Server den kontrollierten Fehlerzustand anbietet. Nachweise: `status.json`/`status_intraday.json`, State-Records, CSV-SHA-256, Server-Ledger-Abfrage mit genau einer Buchung bzw. unverändertem Ledger bei Wiederholung, Token-Scan ohne Treffer. |
| **Sitzungsfreies Fenster:** Wochenende oder nach Handelsschluss; letzte M15 älter als 4 h und kein Tick jünger als 5 min | I4 und W6 ausserhalb der Sitzung | Mit den isolierten Zuständen `state-intraday` und `state-watchdog` laufen lassen. Nachweise: Log `intraday_uebersprungen` mit Grund, unveränderter Status, keine HTTP-Anfrage, W6 ohne neuen Alarm, Zeitstempel und Sitzungszustand dokumentieren. |
| **Wartungsfenster mit Administratorrechten:** Phase A ausserhalb der Handelssitzung möglich (z. B. Wochenende); Phase B in aktiver Handelssitzung mit frischem MT5-Tick und mindestens 30 Minuten Schlaf | S7 Schlaf/Aufwachen: Phase A Tagesblock/Tagesblock-Wächter weckt, Phase B Intraday-Task/-Wächter wecken nicht | Ablauf nach Abschnitt 5.7 in [ABNAHME-PR-302.md](ABNAHME-PR-302.md). Vorab `powercfg /devicequery wake_armed`, `powercfg /waketimers` und `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE` prüfen; S3-Schlaffähigkeit herstellen (laut Ergebnisbericht derzeit nicht verfügbar). Phase A: Tagesblock in 10–15 Minuten planen, Rechner schlafen, Aufwachen und Task-Lauf prüfen. Phase B: Intraday-Trigger in 10–15 Minuten planen, mindestens 30 Minuten schlafen; kein Lauf, kein Wecktimer und keine Statusänderung durch Intraday-Task/-Wächter; nach manuellem Aufwachen darf der Intraday-Task einmal nachholen, der Wächter nicht. Nachweise: `powercfg`-Ausgaben, `Get-ScheduledTaskInfo`, Task-Verlauf, Systemereignisprotokoll, `powercfg /lastwake`, Statuszeitstempel; Einstellungen und Tasks danach zurückstellen. Kann die Hardware nicht wecken, bleibt S7 offen. |
| **Abschluss** | Merge-Freigabe | Ergebnisse in diesem Bericht mit Datum, Exit-Codes und Evidenzpfaden nachtragen und auf dem PR-Branch committen. Danach CI vollständig grün abwarten, besonders `Windows-Messung`, und Review einholen. |

Die Roh-Evidenz bleibt lokal unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz`; in den versionierten Bericht kommen nur die geprüften Ergebnisse und Pfade, keine Tokens.

## Durchführungsstand der Fortsetzung (22.12.2026)

Geprüft am 22.12.2026 um 11:34 lokal (12:34 Serverzeit). Ergebnis: Kein Fahrplanpunkt war in diesem Moment ausführbar; die Abnahme bleibt offen.

| Fahrplanpunkt | Status | Grund und nächste Möglichkeit |
|---|---|---|
| Tagesblock-Stubfälle N1–N14, 6.4, F2, S4-Tagesblock und I5 | **nicht ausgeführt; Fenster zu** | `abnahme_tagesblock.py --vorpruefung` endete mit Exit 2: Letzte M15-Kerze 21.12.2026 23:45 Serverzeit, Alter 12,8 h (Grenze 4 h); Tagesblock-Fenster nicht offen. Nächste Gelegenheit: 23.12.2026 00:00–03:45 Serverzeit (22.12.2026 23:00–23.12.2026 02:45 lokal), nur wenn die Vorprüfung Exit 0 liefert. I5 bleibt „nicht eingetreten“ und wird mit den Handelstagen aus S4-Evidenz und I5-Vorprüfung belegt. Der Lauf startet nicht automatisch: Bitte im Fenster die Vorprüfung und danach den vollen Lauf anstossen oder mich im Fenster beauftragen. |
| A1/A2/A3 und Server-Ledger zu I1–I3 | **nicht ausgeführt; Abnahme-Server fehlt** | Alle Abnahme-Konfigurationen (`transport.toml`, `transport-intraday.toml`, `transport-netz.toml`, `transport-watchdog.toml`) zeigen auf Loopback; es ist keine freigegebene Abnahme-Serverinstanz mit aktivem Transport und Bootstrap-Marker eingerichtet. Die Token-Umgebungsvariable ist gesetzt. Benötigt: freigegebene Abnahme-Server-URL, passende Key-ID, Token weiterhin nur in der Umgebungsvariable, aktivierter Transport, gesetzter Bootstrap-Marker; für A3 ein kontrollierter Fehlerzustand. A1/A2 nur im Mitternachtsfenster, A3 und I1–I3 während aktiver Handelssitzung. |
| I4 und W6 ausserhalb der Sitzung | **nicht ausgeführt; Sitzung aktiv** | Am 22.12.2026 um 12:34 Serverzeit lagen frische Ticks für EURUSD und US500 vor (12:34:36–12:34:38 Serverzeit) und die aktuelle M15-Kerze begann 12:30 Serverzeit. I4 braucht eine letzte M15-Kerze älter als 4 h, W6 keinen Tick jünger als 5 min. Nächste Gelegenheit: sitzungsfreies Fenster am Wochenende oder nach Handelsschluss, z. B. ab Samstag 26.12.2026 00:00 Serverzeit; vorher Tick- und Kerzenalter prüfen. Keine Server- oder Token-Voraussetzung. |
| S7 Phase A und Phase B | **nicht ausgeführt; Adminrechte fehlen, S3 nicht verfügbar** | Der aktuelle Benutzer ist kein Administrator; `powercfg /waketimers` endete mit Exit 1 (Adminrechte erforderlich). `powercfg /a` meldet S3 als nicht verfügbar (Firmware unterstützt nicht; Device Guard deaktiviert); verfügbar sind S0-Leerlauf und Ruhezustand. RTCWAKE: Wechselstrom 1 (aktiv), Gleichstrom 0 (deaktiviert); `wake_armed` nennt HP 4G, USB4, Fingerprint und Intel Wi-Fi. Benötigt: erhöhte Admin-Sitzung und Wartungsfenster; ausserdem Klärung, ob S0-Leerlauf oder Ruhezustand als Schlafphase für S7 genügt oder eine Maschine mit S3/Weckfunktion bereitsteht. Phase B braucht eine aktive Handelssitzung mit frischem MT5-Tick. |
