# Ergebnis der Windows-/MT5-Abnahme zu PR #441 (22.12.2026)

**Gegenstand:** Windows-Transportclient, Intraday-Wächter und Task-Scheduler aus PR #441 auf dem Abnahmerechner HPGIANLUCA. Grundlage ist der [Ablaufplan](ABNAHME-PR-302.md).

**Gesamtergebnis:** **nicht vollständig bestanden, Abnahme offen.** Die lokal ausführbaren Fälle sind bestanden, einschliesslich der ergänzenden Netzwerk-/Retry-Fälle N1–N14 und 6.4 im Intraday-Modus, der Tagesblock-Varianten N1–N14, 6.4, F2 und des Tagesblock-Teils von S4 im Fenster nach Servermitternacht am 22.12.2026 23:03–23:04 lokal sowie I4 und W6 (einschliesslich der Variante ohne MT5) im sitzungsfreien Fenster am 25.12.2026; I5 ist dort verbindlich als „nicht eingetreten“ dokumentiert. Offen bleiben die reale Abnahme-Serverstrecke (A1/A2/A3 und Server-Ledger zu I1–I3) sowie der Schlaf-/Aufwachtest S7. PR #441 wurde nicht gemergt.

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
| S4 | 09:23–09:24 und 23:03 | bestanden | Intraday-Teil 09:23: Exit 0, `erfolg`, `details.codes=[0,0]`; Wächter-Task Exit 0, Alarm `kein_erfolg` (1→2); Intraday-Wächter-Task Exit 0, Alarme unverändert (2→2). Tagesblock-Teil 23:03: Task Exit 0, `erfolg`, `grund=null`, `details.codes=[0,0]`, 2 Records `erfolgreich`; Wächter-Task Exit 0, Alarme 0→0 | 2 (Intraday) + 2 (Stub, Tagesblock) | Intraday: `intraday_upload_erfolg` für EURUSD/US500, letzte Kerze 10:00 Serverzeit. Tagesblock: `handelstag=2026-12-22`, letzte Kerze 23:45 Serverzeit, HTTP 200, `importiert`, `versuche=1`, `sent/`-Dateien mit passendem SHA-256; alle vier Abnahmetasks danach entfernt; produktive Tasks unverändert `Ready` |
| S5 | 09:24 | 0 | Entfernen und Registrierung mit `-NoIntraday` | 0 | Nur die zwei Tagesblock-Tasks vorhanden; Intraday-Task und Intraday-Wächter fehlen |
| S6 | 09:24–09:25 | 0 | Alle vier Abnahmetasks entfernt; Abschlussprüfung: 0 Abnahmetasks | 0 | Produktive Tasks unverändert `Ready`; Benutzer-Token unverändert |
| S7 | 09:26 | — | nicht durchgeführt | — | Offen: keine Adminrechte für `powercfg /waketimers` (Exit 1), `RTCWAKE` im Netzbetrieb `0` (DC deaktiviert), S3-Standby nicht verfügbar, aktive Handelssitzung. `powercfg /devicequery wake_armed` nennt HP 4G Cat19, USB4, Fingerprint und Intel Wi-Fi. Evidenz unter S7 |
| A1/A2/A3 | — | — | nicht durchgeführt | — | Keine freigegebene Abnahme-Serverinstanz und kein Abnahme-Token; kein Server-Ledger-Nachweis |
| I1 | 09:11:47 | 0 | `erfolg`, `grund=null`, `details.modus=intraday`, `details.codes=[0,0]`; 2 Records `erfolgreich`, HTTP 200, `server_code=importiert`, `versuche=1`, `staged_path=intraday/...` | 2 | Je Symbol ein Request: EURUSD `bb62baf8b3df8075d9b517e93bd4cfb348a519404e7c424b5858b9d5b6c0b04a`, US500 `d3f409b1519026ba2c268b8746758cdfcdc59926dec3eab1dd526fa3788e9866`; letzte enthaltene abgeschlossene Kerze 09:45 Serverzeit |
| I2 | 09:11:49 | 0 | `erfolg`, Record unverändert, Log `intraday_unveraendert` | 0 | Beide SHA-256 unverändert; kein neuer Upload, Datei unter `intraday/` unverändert |
| I3 | 09:15:04 | 0 | `erfolg`, `details.codes=[0,0]`, 2 neue Records `erfolgreich`, HTTP 200, `importiert`, `versuche=1` | 2 | Neue SHA-256 nach Schluss der 10:00-Kerze: EURUSD `0a7f91bc79e1e91c41c95d4cdab90230a0f32363b20fc83241372a8126a49327`, US500 `8e74bcf5d366d5af03aab2523b1ddce489a52510fdd1e1970f8e02713cba84c1`; Datei-SHAs stimmen; Log `intraday_upload_erfolg`; `sent/` leer |
| I4 | 25.12.2026 10:16 | 0 | `erfolg`, `grund=null`, `details.modus=intraday`, `details.codes=[0,0]`; EURUSD `daten_veraltet`, US500 `keine_kerzen` | 0 | Evidenz `Fenster-20261225-20261225-101627-312201`; `status_intraday.json` neu geschrieben; `uploads`/`intraday` und Dateien unter `intraday/`, `staging/`, `sent/` unverändert; bestanden |
| I5 | 22.12.2026 23:04 | — | `nicht eingetreten` | — | S4-Tagesblock bucht `handelstag=2026-12-22`; I5-Vorprüfung ergibt Intraday-Server-Handelstag `2026-12-23` für EURUSD und US500; kein same-day-Lauf, keine separate Variante. Isolierte, synthetische `I5-Fixture` bestand (Exit 0, `details.modus=intraday`, `codes=[0,0]`, 0 Requests, 2 Skip-Ereignisse) |
| W1 | 09:12:56 | 0 | Fixture frischer Erfolg; 0→0 Alarme | 0 | Kein neuer Alarm, Laufzeit 0,33 s |
| W2 | 09:13:17 | 0 | Statusdatei fehlt; 0→1 Alarm | 0 | `intraday_lauf_ausgeblieben`, Text nennt `status_intraday.json` und `15 Minuten`; Laufzeit 20,36 s |
| W3 | 09:13:37 | 0 | Fixture 30 Minuten alt; 1→2 Alarme | 0 | `intraday_lauf_ausgeblieben`, Text nennt Alter über 20 Minuten; Laufzeit 20,59 s |
| W4 | 09:13:38 | 0 | Frischer Fehlerstatus; 2→3 Alarme | 0 | `intraday_kein_erfolg`, Text `Status transient, Grund netzwerk`; Laufzeit 0,36 s |
| W5 | 09:13:38 | 0 | Statusdatei fehlt, Log `intraday_lauf_bereits_aktiv`; 3→3 Alarme | 0 | Kein neuer Alarm, keine Wartezeit, Laufzeit 0,31 s |
| W6 | 09:13:39 und 25.12.2026 10:16 | 0 | 22.12.: ohne MT5 (falscher `terminal_pfad`), Datei fehlt, 0→0 Alarme; 25.12.: ausserhalb der Sitzung in `state-watchdog-w6` und erneut ohne MT5, jeweils 0→0 Alarme | 0 | 25.12.: beide Varianten bestanden; Warnung `WARNUNG Intraday-Wächter: ...` nur bei falschem `terminal_pfad`; Evidenz `Fenster-20261225-20261225-101627-312201` |
| W7 | 09:13:39 | 0 | Runner-Alarm bei Exit-Code 2; 3→4 Alarme | 0 | `task_fehler`, Text nennt `Orakel Transport Intraday`, `Exit-Code 2`, `Status: transient`, `Grund: netzwerk` |
| N15 | 09:16:44 | 3 | `status_intraday.json` `blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday`; Record `blockiert`, `grund=bootstrap`, `versuche=1` | 1 | Stub `bootstrap`, HTTP 409; `uploads` leer |
| N16 | 09:16:46 | 3 | `status_intraday.json` `blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday`; Record `blockiert`, `grund=daten_veraltet`, `versuche=1` | 1 | Stub `veraltet`, HTTP 409; `uploads` leer |
| F1 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=state_fehlt` | 0 | Staging-Datei unverändert |
| F2 | 22.12.2026 23:03 | 5 | `state_reparatur_erforderlich`, `grund=hash_mismatch` | 0 | Vorbereitungslauf Exit 2 mit einer Staging-Datei; korrupte Staging-Datei (angehängtes Byte, SHA-256 `59fa765b9328d893216be918fb2ac3c4b92a13e9f2b5761cf2328f1b5974acb0`) blieb unverändert; kein Request, kein `details`; bestanden |
| F3 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=lock_fehler` | 0 | Lock-Verzeichnis; kein Request |
| F4 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=state_unlesbar` | 0 | Kein Request |
| F5 | 22.12.2026 | 3 | `--check-config` ohne Pflichtzeitzone | 0 | Fehlermeldung nennt `server_zeitzone`/`server_versatz_stunden`; keine MT5-/HTTP-Aktion, kein Status geschrieben |
| F6 | 22.12.2026 | 3 | `blockiert`, `grund=auth` | 0 | Token fehlt; kein Request, kein Tokenwert ausgegeben |
| F7 | 22.12.2026 | 5 | `state_reparatur_erforderlich`, `grund=state_fehlt_init` | 0 | Kein Zustand automatisch angelegt |
| F8 | 22.12.2026 | 4 | `mt5_nicht_verfuegbar`, `grund=mt5_start` | 0 | Falscher `terminal_pfad`; kein Request |
| F9 | 22.12.2026 | 5 | `status_intraday.json`: `state_reparatur_erforderlich`, `grund=state_fehlt`; kein `status.json` | 0 | Intraday-Datei unverändert |

**Hinweis zu den Request-Zahlen:** Die Intraday-Konfiguration enthält zwei Symbole (EURUSD, US500); deshalb erzeugt ein neuer Intraday-Schnappschuss je Lauf zwei Requests (I1, I3, S4-Intraday). Die Netzwerk-Testkonfiguration für N15/N16 wurde auf EURUSD reduziert, damit die erwartete Zahl von genau einem Request je Fall gilt.

## Ergänzende Netzwerk-/Retry-Fälle im Intraday-Modus (N1–N14, 6.4)

**Abgrenzung:** Diese Läufe prüfen die gemeinsame HTTP-/Retry-Logik ergänzend im Intraday-Modus (`--once --intraday`) gegen den lokalen Loopback-Stub auf `127.0.0.1:18080`. Zeitpunkt des Ergänzungslaufs: 22.12.2026, 09:57 lokal. Die Tagesblock-Varianten von N1–N14 und 6.4 wurden später im Fenster nach Servermitternacht ausgeführt und bestanden (siehe Abschnitt „Tagesblock-Abnahme nach Servermitternacht“); die Intraday-Läufe bleiben eine ergänzende Prüfung der gemeinsamen Logik. Verwendet wurde `transport-netz.toml` mit `symbole=["EURUSD"]`, `timeout_sekunden=1`, `basis_sekunden=0`, `jitter_sekunden=0`, `retry_after_max_sekunden=1`, Zustand `state-netz`, Status `status_intraday.json` und Records unter `state.json` → `intraday`; vor jedem Fall wurde der Zustand zurückgesetzt. Kein Produktionsserver wurde kontaktiert.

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

## Tagesblock-Abnahme nach Servermitternacht (22.12.2026 23:03–23:04 lokal)

**Vorprüfung:** Aufruf am 22.12.2026 um 23:02 lokal (23.12.2026 00:02 Serverzeit) mit `.venv\Scripts\python.exe %LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py --vorpruefung`; Exit 0. Letzte M15-Kerze für EURUSD und US500: `2026-12-22T23:45:00` Serverzeit (96 bzw. 92 Kerzen, Alter 0,31 h, Grenze 4 h), Zieltag `2026-12-22`. Alle Konfigurationen zeigten auf `127.0.0.1`, die vier Abnahmetasks existierten nicht, Ports 18080/18081 waren frei, Benutzer-Token war gesetzt. Danach voller Harness-Lauf um 23:03–23:04 lokal (Serverzeit 00:03–00:04) mit Exit 0, `fehler_gesamt=[]`. Alle HTTP-Prüfungen liefen gegen den Loopback-Stub, kein Produktionsserver wurde kontaktiert.

Für N1–N14, 6.4 und F2 wurde `transport-netz.toml` mit `symbole=["EURUSD"]`, `timeout_sekunden=1`, `basis_sekunden=0`, `jitter_sekunden=0`, `retry_after_max_sekunden=1` und isoliertem Zustand `state-netz` verwendet; vor jedem Fall wurde der Zustand zurückgesetzt. „Requests“ zählt Stub-Anfragen.

| ID | Exit | Requests | `status.json` | Upload-Record | Ergebnis |
|---|---:|---:|---|---|---|
| N1 | 2 | 0 (2 Client-Versuche) | `transient`, `grund=null`, `codes=[2]` | `wartend`, `grund=netzwerk`, `server_code=netzwerk`, `versuche=2`, `http_status=null` | bestanden; Verbindung zu Port 18081 abgelehnt |
| N2 | 2 | 0 (2 Client-Versuche) | wie N1 | wie N1 | bestanden; DNS-Auflösung für `.invalid` schlägt fehl |
| N3 | 2 | 2 | `transient`, `grund=null`, `codes=[2]` | `wartend`, `grund=netzwerk`, `server_code=netzwerk`, `versuche=2`, `http_status=null`; Laufzeit 2,34 s | bestanden; 2 × Timeout (1 s), Request-ID in beiden Anfragen und Record identisch |
| N4 | 2 | 2 | wie N3 | `wartend`, `grund=netzwerk`, `server_code=netzwerk`, `versuche=2`, `http_status=null` | bestanden; 2 × Verbindungsreset |
| N5 | 2 | 2 | `transient`, `grund=null`, `codes=[2]` | `wartend`, `grund=server_500`, `server_code=server_500`, `http_status=500`, `versuche=2` | bestanden |
| N6 | 2 | 2 | wie N5 | `wartend`, `grund=server_507`, `server_code=server_507`, `http_status=507`, `versuche=2` | bestanden |
| N7 | 2 | 2 | wie N5 | `wartend`, `grund=server_429`, `server_code=server_429`, `http_status=429`, `versuche=2` | bestanden; Abstand der beiden Stub-Anfragen 1 s (`Retry-After: 1`) |
| N8 | 2 | 2 | wie N5 | `wartend`, `grund=import_belegt`, `server_code=import_belegt`, `http_status=409`, `versuche=2` | bestanden; Abstand der beiden Stub-Anfragen 1 s (`Retry-After: 1`) |
| N9 | 3 | 1 | `blockiert`, `grund=auth`, `details={}` (ohne `modus`, ohne `codes`) | `blockiert`, `grund=auth`, `server_code=token_ungueltig`, `http_status=401`, `versuche=1` | bestanden; globaler Stopp, kein Retry |
| N10 | 3 | 1 | `blockiert`, `grund=transport_deaktiviert`, `details={}` (ohne `modus`, ohne `codes`) | `blockiert`, `grund=transport_deaktiviert`, `server_code=transport_deaktiviert`, `http_status=503`, `versuche=1` | bestanden; globaler Stopp, kein Retry |
| N11 | 3 | 1 | `blockiert`, `grund=null`, `codes=[3]` | `quarantaene`, `grund=hash_mismatch`, `server_code=hash_mismatch`, `http_status=400`, `versuche=1`, `staged_path=quarantine/EURUSD_M15_20261222.csv`; `.error.json` vorhanden | bestanden |
| N12 | 0 | 1 | `erfolg`, `grund=null`, `codes=[0]` | `erfolgreich`, `grund=null`, `server_code=importiert`, `http_status=200`, `versuche=1`; Datei unter `sent/` | bestanden |
| N13 | 0 | 1 | wie N12 | `erfolgreich_degraded`, `grund=null`, `server_code=importiert`, `http_status=200`, `versuche=1`; Warnung `Teilwiederherstellung: Stub-Test` | bestanden |
| N14 | 0 | 1 | wie N12 | `erfolgreich`, `grund=null`, `server_code=bereits_vorhanden`, `http_status=200`, `versuche=1` | bestanden |

**6.4 Retry-Budget (Tagesblock):** Ausgangszustand mit leerem `state-netz`, Stub `--modus 500`; vier Läufe `--once` ohne Zustands-Reset, alle im selben Schnappschuss (`EURUSD_M15_20261222.csv`, letzte Kerze `2026-12-22T23:45:00`, SHA-256 `5822bff61a39a598ca32d280a162489752721a00c92515334bbfaa53f8b82e34`).

| Lauf | Exit | `versuche` | Stub-Requests gesamt | `status.json` | Upload-Record |
|---|---:|---:|---:|---|---|
| 1 | 2 | 2 | 2 | `transient`, `grund=null`, `codes=[2]` | `wartend`, `grund=server_500` |
| 2 | 2 | 4 | 4 | wie Lauf 1 | `wartend`, `grund=server_500` |
| 3 | 2 | 6 | 6 | wie Lauf 1 | `wartend`, `grund=server_500` |
| 4 | 3 | 6 | 6 | `blockiert`, `grund=null`, `codes=[3]` | `blockiert`, `grund=budget`; kein weiterer Request |

Die Request-ID `15dad3079e3b4d9a8913cb9a5105ef9c` ist in allen sechs Stub-Anfragen und im Upload-Record identisch. Insgesamt sah der Stub genau 6 Requests. Ergebnis: **6.4 im Tagesblock bestanden.**

**F2 (Tagesblock):** Vorbereitungslauf mit Stub `--modus 500` endete mit Exit 2, `transient` und einer Staging-Datei `staging/EURUSD_M15_20261222.csv`. Danach wurde die Staging-Datei um ein Byte `X` verlängert (SHA-256 `59fa765b9328d893216be918fb2ac3c4b92a13e9f2b5761cf2328f1b5974acb0`). Der Lauf mit Stub `--modus ok` endete mit Exit 5, `state_reparatur_erforderlich`, `grund=hash_mismatch`, `details={}`, 0 Requests; die korrupte Staging-Datei blieb bytegleich. Ergebnis: **F2 bestanden.**

**S4 Tagesblock-Teil:** Das Harness registrierte die vier Abnahmetasks mit sicheren 06:00-Triggern (Serverzeit), startete den Tagesblock-Task manuell gegen den Loopback-Stub (`--modus ok`) und entfernte danach alle vier Tasks wieder. Der Task endete mit `LastTaskResult=0` (Laufzeitpunkt 22.12.2026 23:03:55 lokal); `status.json` zeigte `erfolg`, `grund=null`, `details.codes=[0,0]`. Zwei Records (`EURUSD|M15|2026-12-22`, `US500|M15|2026-12-22`) waren `erfolgreich`, HTTP 200, `server_code=importiert`, `versuche=1`, Ablage unter `sent/` mit passendem SHA-256 (EURUSD `5822bff61a39a598ca32d280a162489752721a00c92515334bbfaa53f8b82e34`, US500 `ba61b9f316731faa13cb7fac841c98020ad8618e9af2585eb98fc1445286021f`), letzte Kerze 23:45 Serverzeit; der Stub sah 2 Requests, `staging/` war leer. Der Tagesblock-Wächter-Task endete mit `LastTaskResult=0` (23:03:59 lokal) und schrieb keinen neuen Alarm (0→0). Nach dem Lauf waren 0 Abnahmetasks vorhanden; die produktiven Tasks waren vorher und nachher unverändert `Ready` (`Orakel Transport`, `Orakel Transport Wächter`). Damit ist S4 insgesamt bestanden.

**I5 (nicht eingetreten):** Der S4-Tagesblock bucht `handelstag=2026-12-22`; die I5-Vorprüfung nach dem Lauf ergab für EURUSD und US500 den Intraday-Server-Handelstag `2026-12-23` und keinen erfolgreichen Tagesblock-Record für diesen Tag. Daher wurde kein I5-Lauf erzwungen; I5 gilt laut Ablaufplan verbindlich als `nicht eingetreten`. Der isolierte Skip-Zweig wurde zusätzlich mit der synthetischen `I5-Fixture` auf `state-i5` geprüft: Exit 0, `status=erfolg`, `grund=null`, `details.modus=intraday`, `codes=[0,0]`, 0 Stub-Requests, 2 Skip-Ereignisse `grund=tagesblock_bereits_erfolgreich` (EURUSD, US500), keine Änderung an `uploads` oder `intraday`-Dateien. Die Fixture ist eine ergänzende lokale Prüfung und kein Ersatz für einen natürlichen I5-Lauf.

**Evidenz:** `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\Tagesblock-20261222-230319` (229 Dateien: `vorpruefung.json`, `ergebnis.json`, je Fall Status-, State-, Log- und Stub-Dateien, `S4` mit Aufgaben- und Wächter-Evidenz, `I5` mit Vorprüfung, `I5-Fixture`). Der Token-Scan des Harness über 228 Evidenzdateien vor dem abschließenden Zusammenfassungs-JSON ergab 0 Treffer. Rohdaten blieben lokal und wurden nicht gelöscht oder versioniert.

**Offene Fälle wegen fehlender Abnahme-Serverinstanz:** A1, A2, A3 sowie die Server-Ledger-Nachweise zu I1/I2/I3. Der lokale Stub belegt nur das Clientverhalten, nicht die Buchung auf der Abnahme-Serverinstanz.

**Harness und Einordnung:** Das lokale Harness `%LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py` prüft vor dem Lauf Konfigurationen (nur `127.0.0.1`), Ports, Benutzer-Token, fehlende Abnahmetasks und die MT5-Frische für EURUSD und US500 und bricht bei stale Daten mit Exit 2 ohne Änderungen ab. Am 22.12.2026 um 23:02 lokal lieferte `--vorpruefung` Exit 0; der volle Lauf um 23:03–23:04 lokal endete mit Exit 0. Die frühere Sperre wegen der 4-h-Frischegrenze (letzte Kerze 21.12.2026 23:45 Serverzeit) ist für die Tagesblock-Fälle damit aufgelöst. I5 prüft zuerst die dokumentierte Vorbedingung: Nach Servermitternacht gehört der S4-Tagesblock zum Vortag, während der Intraday-Tag der neue Tag ist; dann gilt I5 laut Ablaufplan verbindlich als `nicht_eingetreten` (keine separate same-day-Variante). Für den Skip-Zweig lief ergänzend die isolierte, synthetische `I5-Fixture`; sie ist keine zusätzliche Pflichtabnahme und kein Ersatz für einen echten Tagesblock-Lauf.

**Weitere offene Fälle (Stand 22.12.2026):** I4 und die W6-Variante ausserhalb der Sitzung brauchten ein sitzungsfreies Zeitfenster ohne frische Ticks; beide wurden am 25.12.2026 bestanden (siehe Abschnitt „I4/W6-Abnahme am 25.12.2026: bestanden“). S7 (Schlaf/Aufwachen) braucht weiterhin ein Wartungsfenster, Administratorrechte für die vollständige `powercfg`-Prüfung und eine funktionierende Hardware-Weckquelle; der Test wurde nicht durchgeführt und ist nicht bestanden.

## Nachweise

Die Rohnachweise liegen lokal unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz` (je Fall Status-, Zustands- und Logdateien, Stub-Logs, CSV-Dateien mit SHA-256, Task-XMLs, Scheduler-Ausgaben, powercfg-Ausgaben) sowie in den Transcripts `%LOCALAPPDATA%\Orakel\Abnahme\abnahme-transcript.txt` und `%LOCALAPPDATA%\Orakel\Abnahme\abnahme-scheduler-transcript.txt`. Die ergänzenden Intraday-Netzwerkfälle liegen unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\N1-N14-intraday` und `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\6.4-intraday` (je Fall Status-, Zustands- und Logdateien, Stub-Log, CSV-Kopien und `ergebnis.json`, für 6.4 zusätzlich `lauf1` bis `lauf4`). Eine Prüfung auf den Tokenwert in allen Evidenzdateien und Transcripts ergab keine Treffer (einschliesslich der 229 Dateien der neuen Netzwerk-Evidenz). Die Tagesblock-Evidenz liegt unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\Tagesblock-20261222-230319` (229 Dateien mit Vorprüfung, Ergebnis, Stub-Logs, Status-/State-Kopien, S4-Aufgaben- und Wächter-Evidenz, I5-Vorprüfung und I5-Fixture); der Token-Scan des Harness über 228 Dateien vor dem abschließenden Zusammenfassungs-JSON ergab 0 Treffer. Die Rohdateien wurden nicht gelöscht und nicht versioniert; dieser Bericht fasst die geprüften Ergebnisse zusammen.

## Was für den Abschluss benötigt wird

1. Eine ausdrücklich freigegebene Abnahme-Serverinstanz mit Abnahme-Token/Key-ID, aktiviertem Transport und gesetztem Bootstrap-Marker für die reale Strecke A1/A2/A3 sowie die Server-Ledger-Prüfung zu I1/I2/I3. A1/A2 brauchen ein Mitternachtsfenster mit frischem Tagesblock; A3 und I1–I3 brauchen eine aktive Handelssitzung.
2. Ein Wartungsfenster mit Administratorrechten und funktionierender Hardware-Weckquelle für S7. Nach der S7-Klärung ist Ruhezustand (S4) im Netzbetrieb die empfohlene Schlafphase; falls S4 auf der Hardware nicht weckt, muss Gianluca entscheiden, ob S0-Leerlauf im Netzbetrieb als Ausweichvariante genügt.

I4 und W6 (einschliesslich der Variante ohne MT5) sind am 25.12.2026 bestanden; siehe Abschnitt „I4/W6-Abnahme am 25.12.2026: bestanden“.

## Abnahme-Fahrplan für die offenen Fälle

Voraussetzung für die Serverfälle: eine ausdrücklich freigegebene Abnahme-Serverinstanz mit Abnahme-Token/Key-ID, aktiviertem Transport und gesetztem Bootstrap-Marker.

| Zeitfenster | Fälle | Ablauf und Nachweise |
|---|---|---|
| **Erledigt am 22.12.2026 23:03–23:04 lokal:** Nach Servermitternacht 00:00–03:45 Serverzeit (23:00–02:45 lokale CET; Server Europe/Athens UTC+2) | Tagesblock-Varianten N1–N14 und 6.4, F2 und Tagesblock-Teil S4 (Loopback-Stub); I5 dokumentiert | Vorprüfung Exit 0 um 23:02 lokal; voller Harness-Lauf Exit 0; alle Fälle bestanden, I5 `nicht_eingetreten`; Nachweise unter `evidenz\Tagesblock-20261222-230319`. Ablauf: zuerst `.venv\Scripts\python.exe %LOCALAPPDATA%\Orakel\Abnahme\abnahme_tagesblock.py --vorpruefung` aufrufen; nur bei Exit 0 weiter; danach der volle Harness-Lauf. I5 ist kein eigener Lauf: „nicht eingetreten“ mit Handelstag aus `S4/ergebnis.json` und Intraday-Handelstag aus der I5-Vorprüfung belegen. |
| **Nach Servermitternacht** (gleiches Fenster, freigegebener Abnahme-Server) | A1 und A2 auf dem Abnahme-Server | Frischen Tagesblock voraussetzen. A1: genau eine Server-Ledger-Buchung mit passendem Symbol, Zeitrahmen und `bis`; Datei-SHA-256 prüfen. A2 direkt danach: Exit 0, kein neuer Upload und keine zweite Ledger-Zeile, Log `tag_bereits_erfolgreich`. Nachweise: `status.json`, State-Record, CSV-SHA-256, Ledger-Abfrage vor/nach A2, Token-Scan ohne Treffer. |
| **Laufende Handelssitzung** mit frischen M15-Kerzen für EURUSD und US500 (z. B. Vormittag bis Abend lokal) | A3 und I1–I3 auf dem Abnahme-Server; Server-Ledger-Nachweise | Vorher frische Kerzen und Ticks prüfen. A3 nur, wenn der Server den kontrollierten Fehlerzustand anbietet. Nachweise: `status.json`/`status_intraday.json`, State-Records, CSV-SHA-256, Server-Ledger-Abfrage mit genau einer Buchung bzw. unverändertem Ledger bei Wiederholung, Token-Scan ohne Treffer. |
| **Erledigt am 25.12.2026 10:16 lokal:** Sitzungsfreies Fenster; letzte M15 älter als 4 h und kein Tick jünger als 5 min | I4 und W6 einschliesslich der Variante ohne MT5 | Bestanden mit Exit 0; Nachweise unter `evidenz\Fenster-20261225-20261225-101627-312201`: Logs `intraday_uebersprungen` (EURUSD `daten_veraltet`, US500 `keine_kerzen`), neu geschriebener Status, keine HTTP-Anfrage, W6 in `state-watchdog-w6` 0→0 Alarme, Variante mit falschem `terminal_pfad` mit erwarteter Warnung und 0→0 Alarmen; `state-watchdog` blieb unangetastet. |
| **Wartungsfenster mit Administratorrechten:** Phase A ausserhalb der Handelssitzung möglich (z. B. Wochenende); Phase B in aktiver Handelssitzung mit frischem MT5-Tick und mindestens 30 Minuten Schlaf | S7 Schlaf/Aufwachen: Phase A Tagesblock/Tagesblock-Wächter weckt, Phase B Intraday-Task/-Wächter wecken nicht | Ablauf nach Abschnitt 5.7 in [ABNAHME-PR-302.md](ABNAHME-PR-302.md). Vorab `powercfg /devicequery wake_armed`, `powercfg /waketimers` und `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE` prüfen; Schlafphase nach Abschnitt „S7-Klärung“ (primär Ruhezustand S4 im Netzbetrieb, S0-Leerlauf nur als Ausweichvariante); S3 ist nicht verfügbar. Phase A: Tagesblock in 10–15 Minuten planen, Rechner schlafen, Aufwachen und Task-Lauf prüfen. Phase B: Intraday-Trigger in 10–15 Minuten planen, mindestens 30 Minuten schlafen; kein Lauf, kein Wecktimer und keine Statusänderung durch Intraday-Task/-Wächter; nach manuellem Aufwachen darf der Intraday-Task einmal nachholen, der Wächter nicht. Nachweise: `powercfg`-Ausgaben, `Get-ScheduledTaskInfo`, Task-Verlauf, Systemereignisprotokoll, `powercfg /lastwake`, Statuszeitstempel; Einstellungen und Tasks danach zurückstellen. Kann die Hardware nicht wecken, bleibt S7 offen. |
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

## Durchführung Tagesblock-Fenster (22.12.2026 23:03–23:04 lokal)

Geprüft am 22.12.2026 um 23:02 lokal (23.12.2026 00:02 Serverzeit). Die Vorprüfung endete mit Exit 0; der volle Harness-Lauf um 23:03–23:04 lokal endete mit Exit 0. Die Einzelergebnisse stehen im Abschnitt „Tagesblock-Abnahme nach Servermitternacht“.

| Fahrplanpunkt | Status | Ergebnis und Nachweise |
|---|---|---|
| Tagesblock-Stubfälle N1–N14, 6.4, F2, S4-Tagesblock und I5 | **erledigt; bestanden** | N1–N14 (14 Fälle), 6.4, F2 und S4-Tagesblock-Teil bestanden; I5 verbindlich als „nicht eingetreten“ dokumentiert (S4-Handelstag `2026-12-22`, Intraday-Handelstag `2026-12-23`), isolierte I5-Fixture bestanden. Evidenz: `%LOCALAPPDATA%\Orakel\Abnahme\evidenz\Tagesblock-20261222-230319`, Token-Scan 0 Treffer, 0 Abnahmetasks übrig, produktive Tasks unverändert `Ready`. |
| A1/A2/A3 und Server-Ledger zu I1–I3 | **offen; Abnahme-Server fehlt** | Keine freigegebene Abnahme-Serverinstanz mit aktivem Transport und Bootstrap-Marker; alle Konfigurationen zeigen weiterhin auf Loopback. Der lokale Stub belegt nur das Clientverhalten. Gianluca muss die freigegebene Serverinstanz, passende Key-ID und den Bootstrap-Marker bereitstellen; der Token bleibt in der Umgebungsvariable. A1/A2 brauchen ein Mitternachtsfenster mit frischem Tagesblock, A3 und I1–I3 eine aktive Handelssitzung. |
| I4 und W6 ausserhalb der Sitzung | **offen; Sitzung aktiv** | Am 22.12.2026 um 23:03 lokal lagen frische M15-Kerzen vor (letzte Kerze 23:45 Serverzeit); die Handelssitzung war aktiv. I4 braucht eine letzte M15-Kerze älter als 4 h, W6 keinen Tick jünger als 5 min. Nächste Gelegenheit: sitzungsfreies Fenster am Wochenende oder nach Handelsschluss; vorher Kerzen- und Tickalter prüfen. |
| S7 Phase A und Phase B | **offen; Adminrechte fehlen, S3 nicht verfügbar** | Keine Änderung gegenüber dem Stand um 11:34 lokal: kein Administrator, S3 nicht verfügbar, RTCWAKE im Netzbetrieb deaktiviert. Benötigt: erhöhte Admin-Sitzung und Wartungsfenster; ausserdem Klärung, ob S0-Leerlauf oder Ruhezustand als Schlafphase genügt oder eine Maschine mit S3/Weckfunktion bereitsteht. Phase B braucht eine aktive Handelssitzung mit frischem MT5-Tick. |

## Vorbereitungsstand und S7-Klärung (Stand 23.12.2026)

Geprüft am 23.12.2026 lokal. Die Abnahme bleibt offen; A1/A2/A3, die Server-Ledger-Nachweise zu I1–I3, I4, W6 und S7 wurden nicht ausgeführt. Die lokalen Loopback-Stub-Fälle I1–I3 waren bereits bestanden; offen bei I1–I3 ist nur die Buchung auf dem Abnahme-Server. Die Vorbereitung liegt ausschliesslich unter `%LOCALAPPDATA%\Orakel\Abnahme` und enthält keine Tokens. Die bisherigen Loopback-Zustände und Rohdaten blieben unverändert.

| Fahrplanpunkt | Status | Vorbereitung und nächster Schritt |
|---|---|---|
| A1/A2/A3 und Server-Ledger zu I1–I3 | **offen; Abnahme-Server fehlt** | Drei TOML-Vorlagen ohne Token angelegt: `transport-server.vorlage.toml` für A1/A2 mit Zustand `state-server`, `transport-server-a3.vorlage.toml` für A3 mit getrenntem Zustand `state-server-a3` und `transport-intraday-server.vorlage.toml` für I1–I3 mit Zustand `state-intraday-server`. Die Platzhalter `PLATZHALTER_ABNAHME_SERVER_URL` und `PLATZHALTER_KEY_ID` sind absichtlich ungültig; `--check-config` endet damit mit Exit 3. Die drei Zustände existieren noch nicht. Benötigt: freigegebene HTTPS-URL in der Form `https://.../api/daten/import`, gültige Key-ID, passendes Token nur in `ORAKEL_TRANSPORT_TOKEN`, aktivierter Transport, gesetzter Bootstrap-Marker, Lesen des Server-Ledgers und für A3 ein kontrollierter Fehlerzustand. Danach Werte einsetzen, Platzhalter- und Token-Suche sowie `--check-config` ausführen, Zustände per `--init-state` leer anlegen und die Fälle im jeweiligen Zeitfenster nach Ablaufplan prüfen (A1/A2 im Mitternachtsfenster, A3 und I1–I3 in aktiver Handelssitzung). Die konkreten Befehle stehen in `VORBEREITUNG-OFFEN.md`. |
| I4 und W6 ausserhalb der Sitzung | **offen; Fenster nicht offen, nicht ausgeführt** | Das Fenster-Skript `abnahme_fenster_20261225.py` und der Ablauf `FENSTER-20261225.md` sind für 25.–27.12.2026 vorbereitet (Vorschlag Freitag 25.12.2026 10:00 lokal). Der Lauf prüft Datumsfenster, Konfigurationen, Token-Präsenz, Port 18080 und MT5 read-only und startet nur bei sitzungsfreiem Feed. I4 nutzt `transport-intraday.toml` und den unveränderten Zustand `state-intraday`; W6 nutzt `transport-watchdog-w6.toml` und den leeren Zustand `state-watchdog-w6` ohne `status_intraday.json`. Die alte W1–W7-Evidenz in `state-watchdog` bleibt unangetastet. Das Skript sichert Evidenz, zählt unerwartete HTTP-Anfragen an einer lokalen Sperre auf `127.0.0.1:18080` und prüft, dass `status_intraday.json` in diesem Lauf neu geschrieben wurde. Getestet am 23.12.2026: `--vorpruefung` und `--lauf` enden ausserhalb des Datumsfensters mit Exit 2 ohne Lauf und ohne Evidenz; die MT5-Sitzungsprobe erkennt die aktive Sitzung korrekt; der Lauf-Zweig bestand am 23.12.2026 mit dem aktuellen Skriptstand einen Smoke-Test mit temporären Zuständen und simulierten Antworten. Der echte I4-/W6-Lauf mit den echten Skripten wurde nicht ausgeführt. Nächster Schritt: im sitzungsfreien Fenster 25.–27.12. `--vorpruefung` ausführen und nur bei Exit 0 `--lauf` starten; MT5 muss laufen. |
| S7 Phase A und Phase B | **offen; nicht ausgeführt und nicht bestanden** | Keine Adminrechte, `powercfg /waketimers` daher nicht prüfbar; S3 ist nicht verfügbar, S0-Leerlauf und Ruhezustand sind verfügbar; RTCWAKE AC=1, DC=0. Die S7-Klärung liegt in `S7-KLAERUNG.md` und ist unten zusammengefasst. Für die Durchführung braucht Gianluca eine erhöhte Admin-Sitzung, ein Wartungsfenster, Netzbetrieb und für Phase B eine aktive Handelssitzung mit frischem MT5-Tick. |

### S7-Klärung

S0-Leerlauf (Modern Standby) und Ruhezustand (S4) sind nach Microsoft-Dokumentation beide Schlafzustände. Modern Standby bleibt in S0 und erlaubt Hintergrundaktivität; Microsoft setzt es konzeptionell mit dem klassischen S3-Schlaf gleich. Im Ruhezustand werden Geräte ausgeschaltet und der Speicherinhalt wird in eine Hibernationsdatei geschrieben.

**Empfehlung:** Ruhezustand (S4) im Netzbetrieb als primäre Schlafphase für S7. Dort ist die Rechenleistung tatsächlich aus, und `WakeToRun` muss einen echten Firmware-/Hardware-Weckpfad nutzen. `WakeToRun` weckt laut Microsoft aus Sleep- oder Hibernate-Zuständen, garantiert aber keinen Hardware-Wake. Auf Modern-Standby-Systemen mit Ruhezustand verlangt Microsoft eine ACPI-Time-and-Alarm-Device-(TAD-)Umsetzung mit getrennten AC-/DC-Timern; die Firmware muss den Resume-Timer unterstützen.

**Ausweichvariante:** S0-Leerlauf im Netzbetrieb ist nur dann als Schlafphase vertretbar, wenn die Modern-Standby-/AOAC-Voraussetzungen und die Wake-Timer-Freigabe belegt sind. Microsoft nennt für geplante Wakes aus Connected Standby eine AOAC-fähige Maschine; im Akkubetrieb ist RTCWAKE derzeit deaktiviert (`DC=0`). Für S7 müsste dann zusätzlich über Task-Verlauf und `status_intraday.json` belegt werden, dass Intraday-Task und -Wächter während der Schlafphase nicht liefen. Die Entscheidung, ob diese Ausweichvariante genügt, liegt bei Gianluca; S7 bleibt bis zur Durchführung offen.

Vor dem Wartungsfenster in der Admin-Sitzung prüfen: `powercfg /a`, `powercfg /devicequery wake_armed`, `powercfg /waketimers`, `powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE`, Task-XML (`WakeToRun=true` für Tagesblock/Tagesblock-Wächter, `WakeToRun=false` für Intraday/Intraday-Wächter), Netzteil angeschlossen und Abnahmebenutzer angemeldet.

Quellen (Microsoft Learn): [System power states](https://learn.microsoft.com/en-us/windows/win32/power/system-power-states), [Modern Standby](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby), [Modern Standby vs. S3](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby-vs-s3), [System sleeping states](https://learn.microsoft.com/en-us/windows-hardware/drivers/kernel/system-sleeping-states), [WakeToRun](https://learn.microsoft.com/en-us/windows/win32/taskschd/taskschedulerschema-waketorun-settingstype-element), [Allow wake timers (RTCWAKE)](https://learn.microsoft.com/en-us/windows-hardware/customize/power-settings/sleep-settings-automatically-wake-for-tasks), [Platform design for Modern Standby](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/platform-design-for-modern-standby), [Modern Standby Wake Sources](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/modern-standby-wake-sources) und [Automatic maintenance (Task Scheduler)](https://learn.microsoft.com/en-us/windows/win32/taskschd/task-maintenence).

Weitere vorbereitete Dateien unter `%LOCALAPPDATA%\Orakel\Abnahme`: `VORBEREITUNG-OFFEN.md`, `FENSTER-20261225.md`, `S7-KLAERUNG.md`, `transport-watchdog-w6.toml` und `abnahme_fenster_20261225.py`. Die Server-Vorlagen und das Fenster-Skript wurden auf Abwesenheit des Tokenwerts geprüft (Token-Scan 0 Treffer). A1/A2/A3, die Server-Ledger-Nachweise zu I1–I3, I4, W6 und S7 bleiben offen; PR #441 bleibt ungemergt.

## Vorbereitungsstand S7 Phase B und I4/W6 (Stand 24.12.2026)

**Hinweis (Stand 24.12.2026 abends):** Die S7-Zeitangaben und der S7-Ablauf in
diesem Abschnitt sind überholt; der Versuch vom 24.12.2026 wurde abgebrochen,
neuer Termin ist Montag 28.12.2026 18:30. Maßgeblich ist der Abschnitt „Stand
24.12.2026 abends“ am Ende dieses Berichts.

Dieser Abschnitt ergänzt den Vorbereitungsstand vom 23.12.2026. Am 24.12.2026
lokal geprüft (S7-Prüfstand: 13:34–13:35 lokal); die Abnahme bleibt offen. Es
wurden keine Tasks geändert und kein Schlaf-/Aufwachtest gestartet. Die
Vorbereitung liegt unter `%LOCALAPPDATA%\Orakel\Abnahme`.

### S7 Phase B

Der Ablaufplan in [ABNAHME-PR-302.md](ABNAHME-PR-302.md) Abschnitt 5.7 ist
nachgezogen. Phase A und Phase B von S7 sind weiterhin **nicht durchgeführt
und nicht bestanden**; Phase B ist vorbereitet (`S7-PHASE-B-BEREITSTELLUNG.md`,
`S7-KLAERUNG.md`, `s7_phase_b_bereitstellung.ps1`).

**Empfohlenes Wartungsfenster:** Donnerstag **24.12.2026, 18:20–19:00 lokal**
(CET, UTC+1) = 19:20–20:00 Serverzeit (Europe/Athens, UTC+2). Es liegt zwischen
den produktiven WakeToRun-Läufen um 17:15 und 22:15 lokal: 65 Minuten nach
17:15, bei Aufwachen um 19:00 noch 3 Stunden 15 Minuten bis 22:15; `-Apply` um
18:20 liegt 3 Stunden 55 Minuten vor dem nächsten produktiven Lauf.
**Ausweichfenster:** 24.12.2026 14:20–15:00 lokal und Montag 28.12.2026
10:20–11:00 lokal; aktive Sitzung vorher per Sitzungsprobe bestätigen.

Die Handelssitzung muss zum Testzeitpunkt aktiv sein: frische MT5-Ticks
(≤ 5 Minuten) für EURUSD und US500. Die read-only Sitzungsprobe am 24.12.2026
um 13:35:06 lokal (14:35:07 Serverzeit) zeigte für EURUSD und US500 frische
Ticks mit einem Alter von jeweils 0,117 Minuten; die letzten abgeschlossenen
M15-Kerzen lagen bei 14:15 Serverzeit (EURUSD, 0,335 h alt) und 14:00
Serverzeit (US500, 0,585 h alt). Damit war die Sitzung aktiv
(`sitzung_frei=false`, Exit `2`); direkt vor dem Test erneut prüfen. Der
US500-Frühschluss liegt am 24.12.2026 laut `transport.toml` um 21:00
Serverzeit = 20:00 lokal; das Testende um 19:00 lokal liegt eine Stunde davor.

**Read-only-Prüfung vom 24.12.2026 (Prüfstand 13:34–13:35 lokal):** Die
Prüfung erfolgte gegen 13:34–13:35 lokal: Taskbestand und Netzbetrieb um
13:35:03, die MT5-Sitzungsprobe um 13:35:06 und die freigegebene Admin-Abfrage
von `powercfg /waketimers` und `powercfg /requests` um 13:35:45. Die
Energiezustände (`powercfg /a`, `RTCWAKE`) wurden gegen 13:34 lokal abgefragt.
Keine Task- oder Einstellungsänderung, kein Schlaf-/Aufwachtest; für die
13:35-Prüfung wurden keine Evidenzdateien angelegt. Die frühere
Admin-Prüfung vom 24.12.2026 (Taskbestand um 11:37:44 lokal, Weckzeitgeber
12:14:30) ist überholt; ihre Rohausgaben liegen in
`evidenz\S7-Adminpruefung-20261224\PRUEFUNG.md`.

- **Tasks:** genau zwei Orakel-Tasks, beide `Ready`, aktiviert,
  `WakeToRun=true`, `StartWhenAvailable=true` und nicht laufend; keine
  `Orakel Transport Abnahme*`-Tasks. `Orakel Transport`: letzter Lauf
  12:15:01 lokal mit Ergebnis `0`, nächster Lauf 16:15; Trigger 12:15, 16:15,
  22:15, 23:15. `Orakel Transport Wächter`: letzter Lauf 13:15:00 lokal mit
  Ergebnis `0`, nächster Lauf 17:15; Trigger 00:15, 13:15, 17:15, 23:15.
  Beide mit 0 verpassten Läufen, Konto `Gianluca` (`Interactive`/`Limited`).
- `powercfg /waketimers`: genau ein sichtbarer Weckzeitgeber, Ablauf
  **16:14:31** am 24.12.2026 lokal, gesetzt von `svchost.exe`
  (`SystemEventsBroker`) für die geplante Aufgabe `NT TASK\Orakel Transport`
  (produktiver Lauf um 16:15 lokal). Er liegt ausserhalb des S7-Fensters
  18:20–19:00 lokal. Weitere Weckzeitgeber waren nicht sichtbar; Windows zeigt
  gegebenenfalls nur den nächsten. Die Abfrage ist unmittelbar vor dem
  Schlafversuch zu wiederholen.
- `powercfg /requests`: keine Anforderungen in `DISPLAY`, `SYSTEM`,
  `AWAYMODE`, `PERFBOOST` oder `ACTIVELOCKSCREEN`; eine
  `AUSFÜHRUNG`/`EXECUTION`-Anforderung von Freebuff Desktop (`Freebuff.exe`,
  Electron). Keine fremde Anwendung und kein fremder Dienst mit
  Energieanforderung. Die Anforderung verhindert automatisches Einschlafen
  durch Leerlauf; ein ausdrücklich gestarteter Ruhezustand S4 wird davon
  normalerweise nicht blockiert (nicht durch einen Schlafversuch bestätigt).
  Bei S0-Leerlauf im Netzbetrieb kann sie den Niedrigenergieübergang verzögern
  oder blockieren; für einen S0-Test Freebuff vorher beenden. Für S4 ist
  Freebuff der erste Verdächtige, falls der Rechner nicht in den Ruhezustand
  geht.
- **Energiezustand:** Netzbetrieb aktiv; `powercfg /a` meldet S0-Leerlauf
  (Netzwerk verbunden) und Ruhezustand S4 als verfügbar; S3 und hybrider
  Standbymodus sind nicht verfügbar. Schnellstart ist per Systemrichtlinie
  deaktiviert. `RTCWAKE` ist im Netzbetrieb aktiviert (`AC=1`) und im
  Akkubetrieb deaktiviert (`DC=0`).

**Offene Punkte:**

- Admin-Sitzung für `-Apply` und `s7_evidenz_vorpruefung.ps1`; Stand 13:35
  lokal genau zwei produktive Tasks `Orakel Transport` und
  `Orakel Transport Wächter` (beide `Ready`, `WakeToRun=true`), keine
  Abnahmetasks; nächste Läufe 16:15 und 17:15, letzte Ergebnisse `0`;
  `-Apply` nicht ausgeführt.
- Entscheidung S4/S0 (bei Gianluca): primär Ruhezustand S4 im Netzbetrieb.
  S0-Leerlauf im Netzbetrieb nur als Ausweichvariante, falls S4 nicht aufwacht
  und Modern-Standby-/AOAC- sowie Wake-Timer-Voraussetzungen (`RTCWAKE`)
  belegt sind; für S0 zusätzlich Task-Verlauf und `status_intraday.json`
  auswerten. Hardware-Wake aus S4 (BIOS/Firmware RTC/TAD) ist nicht
  nachgewiesen; S3 ist nicht verfügbar, S0-Leerlauf und Ruhezustand S4 sind
  verfügbar. Netzbetrieb ist aktiv, `RTCWAKE` AC=1, DC=0.
- Aktive Handelssitzung mit frischen Ticks für EURUSD und US500 direkt vor dem
  Test; Stand 13:35 lokal aktiv, direkt vor `-Apply` erneut per
  `--sitzungsprobe` prüfen. S7 bleibt offen und nicht bestanden.

**Ablauf vor dem Schlafversuch (Admin-Sitzung):**

- Ca. 18:20–18:26 lokal nach `-Apply`: `powercfg /waketimers` und
  `powercfg /requests` wiederholen, Freebuff-Entscheidung dokumentieren,
  Taskbestand prüfen (vier Abnahmetasks; Intraday-Tasks `WakeToRun=false`;
  Begleittasks `WakeToRun=true` mit Trigger ca. 21:20 bzw. 21:22;
  Weckzeitgeber nur von Orakel-Tasks und keiner in der Schlafphase) und die
  Sitzungsprobe erneut ausführen (aktive Sitzung: `sitzung_frei=false`,
  Exit `2` erwartet; Tick-Zeiten auswerten).
- Schlafphase ca. 18:26–18:56 lokal (mindestens 30 Minuten, vor dem ersten
  Intraday-Trigger ca. 18:32); Aufwachen bis 19:00 lokal. Danach kurze
  Nachkontrolle und alle vier Abnahmetasks vor **21:15 lokal** entfernen; der
  Abnahme-Tagesblock mit `WakeToRun=true` würde sonst ca. 21:20 lokal fällig
  und läge nur 55 Minuten vor dem produktiven Lauf um 22:15.

### I4 und W6 ausserhalb der Sitzung

I4 und die W6-Variante ausserhalb der Sitzung sind weiterhin **nicht
durchgeführt und offen**. Für das sitzungsfreie Fenster **25.–27.12.2026**
sind unter `%LOCALAPPDATA%\Orakel\Abnahme` vorbereitet:
`FENSTER-20261225.md`, `abnahme_fenster_20261225.py` und
`transport-watchdog-w6.toml`. Vorschlag: **Freitag 25.12.2026, 10:00 lokal**
(11:00 Serverzeit). `--vorpruefung` endet nur im Datumsfenster und bei
`sitzung_frei=true` mit Exit `0`: kein frischer Tick (≤ 5 Minuten) und letzte
abgeschlossene M15-Kerze fehlt oder ist älter als 4 Stunden; MT5 muss laufen.
`--lauf` wiederholt die Vorprüfung und startet nur nach bestandener
Vorprüfung. Scheitert die Vorprüfung, ist am 26. oder 27.12.2026 auszuweichen.

I4 nutzt `transport-intraday.toml` und den unveränderten Zustand
`state-intraday`; W6 nutzt `transport-watchdog-w6.toml` und den leeren Zustand
`state-watchdog-w6` ohne `status_intraday.json`; die alte W1–W7-Evidenz in
`state-watchdog` bleibt unangetastet. Kein Serverkontakt nötig; die
Tokenvariable wird nur auf Präsenz geprüft (Wert nicht ausgeben). Der Lauf
wurde am 24.12.2026 nicht gestartet; die Sitzungsprobe zeigte eine aktive
Sitzung (`sitzung_frei=false`). `--vorpruefung` und `--sitzungsprobe` schreiben
keine Evidenz; Evidenz erzeugt nur `--lauf` (`vorpruefung.json`,
`ergebnis.json` und Zustands-/Logkopien). Nach erfolgreichem Lauf diese
Evidenz sichern und den Abschluss in diesem Bericht nachtragen.

## Stand 24.12.2026 abends: S7 auf 28.12. verschoben, I4/W6-Fenster frei

Dieser Abschnitt ergänzt den Bericht. Die Abschnitte zu S7 und I1/I4/W6 oben
beschreiben den früheren Stand vom 24.12.2026; die S7-Zeitangaben dort sind
überholt. Es wurden keine Abnahmefälle neu gestartet und keine Evidenz
überschrieben.

### S7 Phase B auf Montag 28.12.2026 verschoben

Der für 24.12.2026 18:20 geplante S7-Lauf startete um 17:55:01 mit Prepare,
registrierte um 18:20:45 die vier Abnahmetasks und brach um 18:21:26 ab: Die
Evidenzvorprüfung nach Apply wertete den Exit-0-Lauf wegen eines leeren
Status fälschlich als Fehler („Evidenz Exit 0, Status leer, Aufgaben 6“). Die
vier Abnahmetasks wurden um 18:21:19 automatisch wieder entfernt; ein
Schlaf-/Aufwachtest lief nicht und es entstand keine S7-Evidenz. Die Automatik
wurde nachgebessert: Das Warten auf
das Freebuff-Ende prüft Freebuff-Prozesse und `powercfg /requests` (weich ab
19:00, hart ab 19:25), der Evidenz-Parser erkennt den Sammelstatus auch ohne
Doppelpunkt, die Postcheck-Marker sind gehärtet, und der SelfTest prüft die
Kalenderlage. Der SelfTest am 24.12.2026 um 19:53 lokal war grün
(`Today=2026-12-28`, `RunDir=S7-S0-Auto-20261228`, Trockenlauf Exit 0,
0 Abnahmetasks, 2 produktive Fingerprints unverändert).

Neuer Termin: **Montag 28.12.2026, 18:30 lokal** (Weihnachten hat keine
frischen MT5-Ticks; die Historie vom 25.12.2025 enthält 0 M15-Kerzen).
Zeitplan: Start 18:30, Freebuff bis 19:00, weiche Wartezeit bis 19:25,
Registrierung 19:30, Wecken 20:10–20:20, Notfall-Aufräumen bis 21:25. Die
Hilfsaufgaben sind für 28.12.2026 registriert: `Orakel S7 S0 Ablauf` 18:30,
`Orakel S7 S0 Nachkontrolle` 20:10 (PT2M/PT30M) und
`Orakel S7 S0 Aufraeumen` 20:55 (PT5M/PT30M); alle `Ready`,
`WakeToRun=False`, `StartWhenAvailable=True`, RunLevel Highest. Die alten
Hilfsaufgaben für den 25.12. sind entfernt; es gibt keinen 10:00-Trigger.
Für den Lauf gilt der registrierte Ablauf mit S0-Schlaf („Energie sparen“);
die frühere S4-Empfehlung ist mit der Entscheidung vom 24.12.2026 erledigt.
Offen bleibt, ob der Lauf am 28.12.2026 durchgeht (frische Ticks,
Freebuff-Ende, Adminrechte vor Ort). Details: `S7-AUTO-20261228.md` und
`S7-AUTO-HEUTE.html` unter `%LOCALAPPDATA%\Orakel\Abnahme`.

### I4/W6: Fenster 25.–27.12.2026 frei, noch nicht gelaufen

Am 24.12.2026 lokal geprüft: `--check-config` ist für
`transport-intraday.toml` und `transport-watchdog-w6.toml` gültig (Loopback
`127.0.0.1:18080`, Zustände `state-intraday` und `state-watchdog-w6`);
`ORAKEL_TRANSPORT_TOKEN` ist in der Umgebung gesetzt (Wert nicht ausgegeben);
kein Orakel-Task hat einen 10:00-Trigger. Der Lauf wurde nicht gestartet:
`--vorpruefung` und `--lauf` starten nur im Datumsfenster 25.–27.12.2026 und
bei `sitzung_frei=true`. Der Vorschlag bleibt **Freitag 25.12.2026, 10:00
lokal**; ohne Startfreigabe oder wenn die Sitzungsprobe scheitert, ist am
26. oder 27.12. auszuweichen.

### Serverstrecke A1/A2/A3 und I1–I3 weiter offen

Die drei TOML-Vorlagen für die isolierte Abnahme-Serverinstanz sind
unverändert vorbereitet (`transport-server.vorlage.toml`,
`transport-server-a3.vorlage.toml`, `transport-intraday-server.vorlage.toml`)
und enthalten absichtlich Platzhalter. Es gibt weiterhin keine Serverinstanz,
keine URL, keine Key-ID, keinen Server-Ledger und keinen kontrollierten
Fehlerzustand für A3. Die Vorbereitung steht in
`%LOCALAPPDATA%\Orakel\Abnahme\VORBEREITUNG-OFFEN.md`.

### PR-Status

PR #441 (`werkzeug/transport-intraday-waechter`) ist am 24.12.2026 offen,
nicht gemergt, HEAD `53a435fc6cfc2224c55e4cbcc9e3d0c8edc2cc78`; alle 38
GitHub-Checks auf diesem Stand sind grün (`mergeStateStatus=CLEAN`). Die
Video-Auswertungen bleiben unverändert und uncommittet.

## I4/W6-Abnahme am 25.12.2026: bestanden

**Durchführung:** Freitag 25.12.2026 im freigegebenen Fenster 25.–27.12.2026,
lokal 10:13–10:17 (CET), Serverzeit 11:13–11:17 (Europe/Athens). Die
read-only-Vorprüfung wurde um 10:13:05 und nach Ergänzung der W6-Variante ohne
MT5 um 10:16:21 lokal ausgeführt; beide Läufe endeten mit Exit 0,
`bestanden=true` und `sitzung_frei=true`. Der Lauf startete um 10:16:26 lokal
und endete mit Exit 0 und `bestanden=true`.

**Vorprüfung (`--vorpruefung`, read-only):**

- Zeit: `lokal=2026-12-25T10:16:21.230903+01:00`,
  `zeit_utc=2026-12-25T09:16:21.230903+00:00`,
  `serverzeit=2026-12-25T11:16:21.582916+02:00`.
- Konfigurationen: `transport-intraday.toml` → `state-intraday`,
  `transport-watchdog-w6.toml` → `state-watchdog-w6`,
  `transport-watchdog-ohne-mt5.toml` → `state-watchdog-w6`; alle Loopback
  `http://127.0.0.1:18080/api/daten/import`, `ORAKEL_TRANSPORT_TOKEN` gesetzt,
  Port 18080 frei, `config_hash` jeweils
  `e8a8ac2b85068360880684d94b1422c5a9497fdc35995ea95edf86014cd7087d`. Der
  falsche `terminal_pfad` `C:/nicht/vorhanden/terminal64.exe` existiert nicht.
- EURUSD: Server-Handelstag 2026-12-25, 1 M15-Kerze (abgeschlossen), letzte
  Kerze `2026-12-25T00:00:00` Serverzeit, Alter 11,273 h (Grenze 4 h) →
  `i4_grund=daten_veraltet`; letzter Tick `2026-12-24T22:05:02+00:00`,
  Tickalter 671,326 min, `tick_frisch=false`.
- US500: 0 M15-Kerzen, `letzte_kerze=null`, `i4_grund=keine_kerzen`; letzter
  Tick `2026-12-24T18:14:44+00:00`, Tickalter 901,626 min,
  `tick_frisch=false`.
- `sitzung_frei=true`, `fehler=[]`, `bestanden=true`.

Die erste Vorprüfung um 10:13:05 lokal (Exit 0, `sitzung_frei=true`) ist nicht
separat als Datei gespeichert; die Evidenz enthält die wiederholte Vorprüfung
um 10:16:21 (`vorpruefung.json`), die dieselben Werte lieferte.

**Evidenzstand vor dem Lauf:** Unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz`
lagen 744 Dateien (2,4 MB); der letzte alte Ordner war
`S7-Vorpruefung-20261224-182053-23060`. `state-intraday` enthielt die alte
I1–I3-Evidenz (zwei Intraday-CSV, Status, Log) und `state-watchdog` die alte
W1–W7-Evidenz (4 Alarme, `alarm.json`, alte `transient`-Statusdatei). Der
vorbereitete W6-Zustand `state-watchdog-w6` war leer (nur `lock`, `state.json`,
`status.json`; keine `status_intraday.json`, keine Alarme). Alle Hashes von
`state-watchdog` und `state-watchdog-w6` waren nach dem Lauf unverändert;
`state-watchdog` blieb unangetastet.

**Lauf und Evidenz:** Laufzeit 10:16:27–10:16:28 lokal; Evidenzordner
`%LOCALAPPDATA%\Orakel\Abnahme\evidenz\Fenster-20261225-20261225-101627-312201`
mit 24 Dateien (`vorpruefung.json`, `ergebnis.json`,
Vorher-/Nachher-Kopien und Prozessausgaben). `ergebnis.json` hat SHA-256
`3afbf5a85674b77db0af5b4bb4634f8a7c57a75c13415a437fed859b458066c7`;
`token_scan_treffer=0`, `http_anfragen_gesamt=0`.

- **I4:** Exit 0, Dauer 0,297 s; `state-intraday\status_intraday.json` neu
  geschrieben (`2026-12-25T09:16:27.606702+00:00`) mit `status=erfolg`,
  `grund=null`, `details.modus=intraday`, `details.codes=[0,0]`; neue
  Logzeilen `intraday_uebersprungen` für EURUSD (`daten_veraltet`) und US500
  (`keine_kerzen`). `uploads`, `intraday`-Records sowie Dateien unter
  `intraday/`, `staging/`, `sent/` unverändert; keine HTTP-Anfrage.
- **W6 (ausserhalb der Sitzung):** Exit 0, Dauer 0,328 s; im vorbereiteten
  isolierten Zustand `state-watchdog-w6`; Alarme 0→0, keine neue Logzeile,
  kein `alarm.json`, keine `status_intraday.json`, kein stderr, keine
  HTTP-Anfrage; Zustand unverändert. Der Nutzer nannte `state-watchdog`; W6
  lief bewusst in `state-watchdog-w6`, weil die alte W1–W7-Evidenz und die
  alte `transient`-Statusdatei in `state-watchdog` sonst gelöscht oder
  verändert worden wären; `state-watchdog` blieb bytegleich.
- **W6 ohne MT5 (falscher `terminal_pfad`):** Konfiguration
  `transport-watchdog-ohne-mt5.toml` mit `C:/nicht/vorhanden/terminal64.exe`;
  Exit 0, Dauer 0,313 s; Warnung
  `WARNUNG Intraday-Wächter: MT5-Terminal nicht erreichbar oder nicht angemeldet.`
  auf stderr; Alarme 0→0, keine neue Logzeile, keine Statusdatei, keine
  HTTP-Anfrage; Zustand unverändert.

**Grenzen und offene Punkte:** Nur Paper; `order_freigabe=false`, Tasks,
Risikogrenzen und Sperren blieben unverändert; kein Commit und kein Push. Der
Lauf änderte nur `state-intraday\status_intraday.json` und
`state-intraday\logs\transport.jsonl`; alte Evidenz und `orakel.db` blieben
unberührt. Für diese I4/W6-Abnahme fehlt von Gianluca nichts. Die
Gesamtabnahme bleibt offen wegen der realen Abnahme-Serverstrecke A1/A2/A3
und der Server-Ledger-Nachweise zu I1–I3 sowie S7 (geplant 28.12.2026); PR
#441 ist weiterhin nicht gemergt.
