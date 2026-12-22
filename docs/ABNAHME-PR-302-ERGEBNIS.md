# Ergebnis der Windows-/MT5-Abnahme zu PR #441 (22.12.2026)

**Gegenstand:** Windows-Transportclient, Intraday-Wächter und Task-Scheduler aus PR #441 auf dem Abnahmerechner HPGIANLUCA. Grundlage ist der [Ablaufplan](ABNAHME-PR-302.md).

**Gesamtergebnis:** **nicht vollständig bestanden, Abnahme offen.** Die lokal ausführbaren Fälle sind bestanden; die reale Abnahme-Serverstrecke, die zeitgebundenen Fälle und der Schlaf-/Aufwachtest S7 fehlen. PR #441 wurde nicht gemergt.

## Umgebung und Sicherheitsgrenzen

- Rechner: HPGIANLUCA, Benutzer HPGIANLUCA\\Gianluca, kein Administrator.
- Windows: 10.0.26300 (Build 26300), Windows PowerShell 5.1.26100.10248.
- MetaTrader 5: Version 5.0.0.6416, MetaQuotes-Demo, Symbole EURUSD und US500, Serverzeitzone Europe/Athens (EET, UTC+2), lokale Zeitzone W. Europe Standard Time (CET, UTC+1). Aktive Handelssitzung am 22.12.2026 mit frischen M15-Kerzen.
- Kein freigegebener Abnahme-Server und kein Abnahme-Token vorhanden. Alle HTTP-Prüfungen liefen gegen den lokalen Loopback-Stub auf `127.0.0.1:18080`; die Produktionsinstanz wurde nicht kontaktiert.
- Alle Zustände, Konfigurationen und Nachweise liegen isoliert unter `%LOCALAPPDATA%\Orakel\Abnahme`. Die produktiven Tasks blieben unverändert (`Ready`), die vier Abnahmetasks wurden vollständig entfernt.
- Der Transport-Token wurde nie ausgegeben oder in Dateien, Logs, Statusdateien oder Task-XML geschrieben. Die Benutzerumgebungsvariable war bereits vor Beginn mit demselben Wert wie die Sitzungsvariable gesetzt; sie wurde nicht neu gesetzt und nicht verändert (`tokenUserGesetzt=false`).
- Paper-only; Paper-Sperre, `order_freigabe` und Risikogrenzen wurden nicht angefasst. Keine fremden uncommitteten Änderungen wurden übernommen.

## Befunde und Korrekturen

1. **Intraday-Export enthielt die laufende M15-Kerze.** I2 erzeugte vor der Korrektur innerhalb derselben M15-Kerze neue Hashes und einen zweiten Upload, weil Close und Tick-Volumen der laufenden Kerze sich änderten. Fix in `scripts/transport_client.py`: Es werden nur Kerzen exportiert, deren Schlusszeit erreicht ist (`kerze.zeit + 15 Minuten <= Serverzeit`). Regressionstest in `tests/test_transport_client.py`, Beschreibung in `docs/TRANSPORT-WINDOWS.md` nachgezogen. I1/I2/I3 wurden danach mit leerem Zustand wiederholt und bestanden.
2. **Scheduler-Skripte ohne UTF-8-BOM.** Windows PowerShell 5.1 las `scripts/windows_transport_task.ps1` ohne BOM als ANSI und erzeugte dadurch verstümmelte Tasknamen mit Umlauten; S2/S3 schlugen zunächst fehl. Beide Skripte (`windows_transport_task.ps1`, `windows_transport_run.ps1`) haben jetzt UTF-8-BOM; ein Regressionstest prüft das. Die fehlerhafte Registrierung wurde entfernt, danach liefen S2–S6 mit korrekten Namen.
3. **CRLF in PowerShell-Konfigurationsregexen.** Die Regexe in `docs/ABNAHME-PR-302.md` verwenden jetzt `\r?$`, damit sie auch auf CRLF-Konfigurationsdateien (wie `scripts/transport_client.example.toml`) greifen.
4. **Hinweis zur Principal-Prüfung in S3.** Windows normalisiert den interaktiven Principal in `Principal.UserId` zu `Gianluca` (produktive Tasks zeigen dasselbe); die Task-XML enthält die SID des angemeldeten Benutzers, die mit der aktuellen Benutzer-SID übereinstimmt. Die Abnahme akzeptiert diese Normalisierung und prüft zusätzlich die SID.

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
| I5 | — | — | nicht eingetreten | — | Kein erfolgreicher Tagesblock für den 22.12. vorhanden |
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

**Offene Fälle wegen fehlender Abnahme-Serverinstanz:** A1, A2, A3 sowie die Server-Ledger-Nachweise zu I1/I2/I3. Der lokale Stub belegt nur das Clientverhalten, nicht die Buchung auf der Abnahme-Serverinstanz.

**Offene Fälle wegen der 4-h-Frischegrenze:** Der letzte abgeschlossene Handelstag ist der 21.12.2026 mit letzter Kerze 23:45 Serverzeit; am 22.12.2026 gegen 10:xx Serverzeit ist ein Tagesblock älter als 4 Stunden. Deshalb wurden N1–N14, der Retry-Budgetfall 6.4, F2, der Tagesblock-Teil von S4 und ein I5-Tagesblock nicht ausgeführt. Ein Lauf würde vor dem HTTP-Pfad mit `daten_veraltet` stoppen. Diese Fälle brauchen ein Zeitfenster nach Servermitternacht, solange der letzte abgeschlossene Handelstag frisch ist.

**Weitere offene Fälle:** I4 und die W6-Variante ausserhalb der Sitzung brauchen ein sitzungsfreies Zeitfenster ohne frische Ticks. S7 (Schlaf/Aufwachen) braucht ein Wartungsfenster, Administratorrechte für die vollständige `powercfg`-Prüfung und eine funktionierende Hardware-Weckquelle; der Test wurde nicht durchgeführt und ist nicht bestanden.

## Nachweise

Die Rohnachweise liegen lokal unter `%LOCALAPPDATA%\Orakel\Abnahme\evidenz` (je Fall Status-, Zustands- und Logdateien, Stub-Logs, CSV-Dateien mit SHA-256, Task-XMLs, Scheduler-Ausgaben, powercfg-Ausgaben) sowie in den Transcripts `%LOCALAPPDATA%\Orakel\Abnahme\abnahme-transcript.txt` und `%LOCALAPPDATA%\Orakel\Abnahme\abnahme-scheduler-transcript.txt`. Eine Prüfung auf den Tokenwert in allen Evidenzdateien und Transcripts ergab keine Treffer. Die Rohdateien wurden nicht versioniert; dieser Bericht fasst die geprüften Ergebnisse zusammen.

## Was für den Abschluss benötigt wird

1. Eine ausdrücklich freigegebene Abnahme-Serverinstanz mit Abnahme-Token/Key-ID, aktiviertem Transport und gesetztem Bootstrap-Marker für die reale Strecke A1/A2/A3 sowie die Server-Ledger-Prüfung zu I1/I2/I3.
2. Ein Zeitfenster nach Servermitternacht innerhalb der 4-h-Frischegrenze für N1–N14, 6.4, F2, den Tagesblock-Teil von S4 und I5.
3. Ein sitzungsfreies Zeitfenster für I4 und W6 sowie ein Wartungsfenster mit Administratorrechten und Weck-Hardware für S7.
