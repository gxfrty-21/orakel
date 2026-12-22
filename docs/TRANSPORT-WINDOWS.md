# Windows-Client und Scheduler für den Datentransport

Der Windows-Rechner lädt nach dem Handelsschluss einen abgeschlossenen
MT5-Server-Kalendertag über `POST /api/daten/import` hoch. Zusätzlich sendet er
während der Handelssitzung aktuelle M15-Schnappschüsse desselben Tages, damit
der Server und das Cockpit frische Kurse sehen. Der Server bleibt die
Wahrheit: Er prüft Bootstrap-Marker, Hash, Datenqualität und Frische und führt
Kerzen und Ledger in einer Transaktion. Der Client ist kein Broker-Zugang und
erzeugt keine Order; das Projekt bleibt Paper-only.

Die verbindlichen Grenzen stehen in [AGENTS.md](../AGENTS.md) und in der
[Transportdokumentation des Servers](../README.md#automatischer-https-transport-zum-server).
Dieses Dokument beschreibt nur die Windows-Inbetriebnahme.

## Voraussetzungen

- Windows 10 oder Windows Server 2016 oder neuer (wegen `RestartCount`).
- 64-Bit-Python 3.12 im venv, mit `MetaTrader5` aus dem Windows-Paket.
- Ein laufendes, angemeldetes MT5-Terminal mit dem konfigurierten Symbol im
  Market Watch. Der Client startet MT5 nicht selbst.
- Ein dediziertes lokales Standardbenutzerkonto, unter dem MT5 angemeldet ist.
  Kein SYSTEM, kein Dienstkonto und kein gespeichertes Kontopasswort.
- Der Server-Transport ist aktiviert und der Bootstrap-Marker wurde serverseitig
  gesetzt (siehe README).

## Dateien

| Datei | Zweck |
|---|---|
| `scripts/transport_client.py` | eigenständiger Client, Tagesblock mit `--once`, M15-Schnappschuss mit `--intraday` |
| `scripts/transport_client.example.toml` | Beispielkonfiguration ohne Secrets |
| `scripts/transport_alarm.py` | Fehleralarm, optionaler Webhook und Wächterprüfung |
| `scripts/transport_nachholung.py` | manuelle Nachholung eines verpassten Tagesblocks mit Manifest |
| `scripts/transport_nyse_kalender.py` | Abgleich des US500-Kalenders mit der offiziellen NYSE-Seite |
| `scripts/windows_transport_run.ps1` | Task-Runner: Clientlauf (Tagesblock oder Intraday), Alarmierung, Exit-Code |
| `scripts/windows_transport_task.ps1` | Installer/Deinstaller von Tagesblock-, Wächter-, Intraday- und Intraday-Wächter-Task |
| `tests/test_transport_client.py` | Export-, HTTP-, Retry- und Intraday-Tests |
| `tests/test_transport_client_state.py` | Fail-closed-, Intraday-State- und Neustarttests |
| `tests/test_transport_betrieb.py` | Alarm-, Wächter-, Intraday-Wächter- und Nachholtests |

## Konfiguration

Die Beispielkonfiguration nach `%LOCALAPPDATA%\Orakel\Transport\transport.toml`
kopieren und anpassen. Wichtig sind die tatsächlichen Broker-Symbolnamen
(inklusive Suffix), die Serverzeitzone und die Mindestzahl Kerzen pro Tag.

```toml
[endpoint]
url = "https://orakel.example/api/daten/import"
key_id = "windows-1"
token_env = "ORAKEL_TRANSPORT_TOKEN"

[export]
symbole = ["EURUSD", "US500"]
zeitrahmen = ["M15"]
server_zeitzone = "Europe/Athens"
terminal_pfad = "C:/Program Files/MetaTrader 5/terminal64.exe"
min_kerzen_pro_tag = { M15 = 90, H1 = 20 }
max_alter_stunden = { M15 = 4, H1 = 24 }

# Optional: symbol-spezifische Mindestkerzen pro Tag.
[export.min_kerzen_pro_symbol]
US500 = { M15 = 70 }

# Optional: Frühschluss-Kalender je Symbol (Datum in Serverzeit).
[export.fruehschluss.US500]
"2026-12-24" = { schluss = "21:00" }
"2026-12-25" = { schluss = "21:00" }
"2027-01-01" = { schluss = "21:00" }
"2027-01-18" = { schluss = "21:00" }
"2027-02-15" = { schluss = "21:00" }
"2027-03-26" = { schluss = "17:00", mindest_kerzen = { M15 = 60 } }
"2027-05-31" = { schluss = "21:00" }
"2027-06-18" = { schluss = "21:00" }
"2027-07-05" = { schluss = "21:00" }
"2027-09-06" = { schluss = "21:00" }
"2027-11-25" = { schluss = "21:00" }
"2027-11-26" = { schluss = "21:00" }
"2027-12-24" = { schluss = "21:00" }
"2028-01-17" = { schluss = "21:00" }
"2028-02-21" = { schluss = "21:00" }
"2028-04-14" = { schluss = "17:00", mindest_kerzen = { M15 = 60 } }
"2028-05-29" = { schluss = "21:00" }
"2028-06-19" = { schluss = "21:00" }
"2028-07-03" = { schluss = "21:00" }
"2028-07-04" = { schluss = "21:00" }
"2028-09-04" = { schluss = "21:00" }
"2028-11-23" = { schluss = "21:00" }
"2028-11-24" = { schluss = "21:00" }
"2028-12-25" = { schluss = "21:00" }

[state]
pfad = "%LOCALAPPDATA%/Orakel/Transport"

[retry]
http_versuche = 2
basis_sekunden = 60
retry_after_max_sekunden = 120
jitter_sekunden = 2
```

Regeln:

- Nur HTTPS; `http://127.0.0.1` ist ausschliesslich für lokale Tests erlaubt.
- Der Token steht **nicht** in der TOML. Er kommt aus der Umgebungsvariable, die
  im Konto des Tasks gesetzt ist; die Beispielkonfiguration nennt nur den Namen.
- `M15` muss immer enthalten sein. `H1` nur ergänzen, wenn der serverseitige
  Richter-Zeitrahmen `H1` ist.
- `server_zeitzone` und `server_versatz_stunden` schliessen sich aus. Die Werte
  müssen zur Serverkonfiguration passen; eine Änderung erzeugt einen neuen
  Konfigurationsfingerabdruck und blockiert den alten lokalen Zustand. Genau
  einer der beiden Werte ist Pflicht; der Client rät keine Zeitzone.
- Die Mindestzahlen sind eine lokale Vorprüfung. Die endgültige Entscheidung
  bleibt beim Server.
- `min_kerzen_pro_symbol` ist optional und überschreibt `min_kerzen_pro_tag`
  je Symbol und Zeitrahmen; nur konfigurierte Symbole und Zeitrahmen sind dort
  erlaubt. US500 hat kürzere Handelstage als Devisen (z. B. freitags 88 Bars,
  an Feiertagen 76–77); dafür ist `US500 = { M15 = 70 }` hinterlegt.
- `fruehschluss` ist optional und nennt je Symbol die Tage mit erwartetem
  früherem Handelsschluss (Datum in Serverzeit). `schluss` ist die Zeitgrenze:
  Der Client behandelt den heutigen Tag nur dann als Tagesblock, wenn die
  Serverzeit `schluss` erreicht hat und die letzte Kerze davor liegt. So wird
  ein normaler Handelstag nicht vorzeitig hochgeladen. Die Frischeprüfung
  bleibt unverändert: Der Block muss innerhalb von `max_alter_stunden` nach der
  letzten Kerze ankommen, sonst blockiert der Client. `mindest_kerzen` ist je
  Datum optional und eine Tabelle je Zeitrahmen (nur konfigurierte Zeitrahmen,
  z. B. `{ M15 = 60 }` für einen sauberen Halbtag); andere Zeitrahmen und alle
  anderen Tage behalten ihr Symbol-/Zeitrahmen-Minimum. Ein Datumseintrag ist
  ein Kandidat aus dem US-Börsenkalender; er greift nur, wenn die Kerzenlage
  den frühen Schluss bestätigt. Der Kalender ist Betriebsplanung und nicht Teil
  des Konfigurationsfingerabdrucks; neue Termine lassen sich ohne
  Zustandsreset ergänzen. `tests/test_transport_client.py` prüft, dass der
  Kalenderblock hier und in der Beispielkonfiguration gleich bleibt.

### Intraday-M15-Schnappschüsse

Der Modus `--intraday` nutzt dieselbe Konfiguration, denselben Endpunkt,
dieselben Header und denselben Zustandsordner wie der Tagesblock. Er ändert
keine Serverregel und keine Frischegrenze:

- Er liest den heutigen Server-Kalendertag aus den MT5-Daten und exportiert den
  M15-Block von Tagesbeginn bis zur jüngsten abgeschlossenen Kerze. Die noch
  laufende M15-Kerze wird nicht exportiert, damit derselbe Block innerhalb des
  Intervalls einen stabilen Hash behält. Der Block darf
  kürzer als `min_kerzen_pro_tag` sein; Tageszugehörigkeit, OHLC-Werte,
  Dateigrösse und mindestens eine Kerze werden geprüft.
- Die jüngste Kerze muss innerhalb von `max_alter_stunden.M15` liegen
  (Standard 4 Stunden). Ist der Block leer oder zu alt, wird **nichts** an den
  Server gesendet; der Lauf endet mit Exit-Code `0` und protokolliert
  `intraday_uebersprungen` mit Grund `keine_kerzen` oder `daten_veraltet`.
  Die Grenze wird weder erhöht noch umgangen.
- Ist der Block frisch, sendet der Client `SYMBOL_M15_JJJJMMTT.csv` mit dem
  SHA-256 des aktuellen Blocks. Der Server prüft weiterhin Bootstrap-Marker,
  zusammengeführte Reihe, Datenqualität und Frische. `409
  bootstrap_erforderlich` und `409 daten_veraltet` blockieren den Upload wie
  beim Tagesblock (Exit-Code `3`, kein automatischer Bootstrap, kein Retry).
- Pro Handelstag und Symbol merkt sich der Client im getrennten Bereich
  `intraday` von `state.json` den letzten Schnappschuss. Ist der SHA-256
  unverändert und erfolgreich gebucht, sendet er nicht doppelt
  (`intraday_unveraendert`). Ändert sich der Block, wird die Datei unter
  `intraday/` atomar ersetzt und der neue Hash gesendet. Fehlgeschlagene
  transiente Versuche bleiben wie beim Tagesblock `wartend` und werden beim
  nächsten Lauf mit demselben Hash fortgesetzt; blockierte Hashes werden nicht
  blind wiederholt.
- Hat der Tagesblock für denselben Tag bereits erfolgreich gelegen (etwa an
  einem Frühschluss-Tag), überspringt der Intraday-Lauf den Tag ohne weiteren
  Upload (`tagesblock_bereits_erfolgreich`). Der Tagesblock-Transport bleibt in
  jedem Fall bestehen und läuft unabhängig weiter.
- Der Server speichert jede neue SHA-256-Buchung im Ledger `datenimporte`;
  die Serverdatei `SYMBOL_M15_JJJJMMTT.csv` im Datenordner enthält jeweils den
  zuletzt importierten Stand und wird vom vollständigen Tagesblock abgelöst. Die
  SQLite-Datenbank bleibt die Wahrheit.
- Der Intraday-Modus ist auf M15 beschränkt. H1-Blöcke werden weiterhin nur
  über den Tagesblockmodus exportiert. Ältere oder verpasste Blöcke werden im
  Intraday-Modus nicht nachgeholt.

### NYSE-Kalender abgleichen

`scripts/transport_nyse_kalender.py` ruft die offizielle NYSE-Seite zu
Feiertagen und Handelszeiten ab und vergleicht die dort genannten Termine ab
einem Stichtag mit `[export.fruehschluss.US500]`. Fehlende oder zusätzliche
Termine werden gemeldet; die Konfiguration wird nicht automatisch geändert.
Verglichen wird nur das Datum, nicht der brokerspezifische `schluss` oder
`mindest_kerzen`. Frühere Termine als der Stichtag bleiben aussen vor.

```powershell
.\venv\Scripts\python.exe scripts\transport_nyse_kalender.py `
    --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml"
```

Standardstichtag ist das heutige Datum in der Serverzeitzone; für eine
historische Prüfung `--ab-datum YYYY-MM-DD` angeben. Exit-Code `0` bedeutet
Übereinstimmung, `1` meldet Abweichungen und `2` bedeutet Abruf-, Parser- oder
Konfigurationsfehler. Nach der jährlichen NYSE-Ankündigung oder vor einem
Frühschluss den Abgleich ausführen und gemeldete Termine manuell in die
Konfiguration übernehmen.

## Einrichtung

1. Im venv `MetaTrader5` installieren (nur Windows, 64-Bit):

   ```powershell
   .\venv\Scripts\python.exe -m pip install MetaTrader5
   ```

2. Token im Task-Konto als Benutzerumgebungsvariable setzen. Nicht in eine
   Datei im Repository schreiben und nicht als Task-Argument übergeben:

   ```powershell
   [Environment]::SetEnvironmentVariable(
       "ORAKEL_TRANSPORT_TOKEN", "<Token aus dem Server-Secret>", "User")
   ```

3. Konfiguration prüfen, ohne MT5 oder HTTP zu starten:

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_client.py `
       --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" --check-config
   ```

4. Einmalig den leeren lokalen Zustand anlegen. Das ist nur erlaubt, wenn
   `staging/`, `sent/` und `intraday/` leer sind. Der Befehl lädt nichts hoch:

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_client.py `
       --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" --init-state
   ```

5. Vor dem Scheduler einen manuellen Tagesblocklauf mit `--once` ausführen und
   Log sowie `status.json` prüfen. Der Server-Bootstrap muss bereits gesetzt
   sein. Danach während einer Handelssitzung einen manuellen Intraday-Lauf
   ausführen und `status_intraday.json` prüfen:

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_client.py `
       --config "$env:LOCALAPPDATA%\Orakel\Transport\transport.toml" --once --intraday
   ```

   Erwartung: Exit-Code `0`; bei frischen heutigen M15-Kerzen steht in
   `status_intraday.json` `status = "erfolg"`, `details.modus = "intraday"`,
   und `state.json` enthält unter `intraday` den Eintrag
   `<SYMBOL>|M15|<JJJJ-MM-TT>` mit Status `erfolgreich` (oder
   `erfolgreich_degraded`). Ausserhalb der Sitzung oder bei zu alten Kerzen
   bleibt der Lauf bei Exit-Code `0` und überspringt den Upload; das Log nennt
   `intraday_uebersprungen`. Der Bootstrap-Marker muss weiterhin gesetzt sein,
   sonst blockiert der Server mit `409 bootstrap_erforderlich`.

6. Tasks und Wächter zunächst mit `-WhatIf` planen, dann registrieren:

   ```powershell
   .\scripts\windows_transport_task.ps1 -Config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" `
       -Python ".\venv\Scripts\python.exe" -ServerZeitzone "Europe/Athens" -UploadStart "00:15" -WhatIf

   .\scripts\windows_transport_task.ps1 -Config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" `
       -Python ".\venv\Scripts\python.exe" -ServerZeitzone "Europe/Athens" -UploadStart "00:15"
   ```

   Windows PowerShell 5.1 kennt nicht alle IANA-Zonen. Der Installer übersetzt
   die dokumentierten Zonen `Europe/Athens`, `Europe/Berlin`, `Europe/Zurich`,
   `Europe/Vienna` und `UTC`; alternativ eine Windows-Zeitzonen-ID übergeben.
   `-ServerZeitzone` muss zu `server_zeitzone` in der TOML passen; der Installer
   liest die TOML nicht. Der Aufruf registriert zusätzlich den Intraday-Task
   `Orakel Transport Intraday` (Standard: ab `00:05` Serverzeit alle 15 Minuten,
   ohne den Rechner zu wecken) und den versetzten Intraday-Wächter
   `Orakel Transport Intraday Wächter` (Standard: ab `00:12` Serverzeit, alle
   15 Minuten, ohne `WakeToRun` und ohne `StartWhenAvailable`). Mit `-NoIntraday`
   werden Intraday-Task und Intraday-Wächter nicht registriert; `-IntradayStart`,
   `-IntradayIntervalMinutes` und `-IntradayWatchdogOffsetMinutes` passen den
   Intraday-Plan an (der Versatz ist standardmässig 7 Minuten bzw. höchstens
   `Intervall - 1`, wenn das Intervall kürzer ist). `-WhatIf` plant alle vier
   Tasks nur und registriert keinen.

7. Tasks und Wächter entfernen:

   ```powershell
   .\scripts\windows_transport_task.ps1 -Remove
   ```

   Das entfernt Tagesblock-, Wächter-, Intraday- und Intraday-Wächter-Task.

## HTTPS-Abnahmelauf gegen eine Abnahmeinstanz

Dieser Lauf nutzt den echten Windows-Client mit MT5 und HTTPS. Er ist nur
gegen eine ausdrücklich freigegebene Abnahme-Serverinstanz erlaubt. Niemals
Produktionsdatenbank, Produktions-Ledger oder Produktions-Token verwenden.
Die Abnahmeinstanz muss getrennt von Produktion laufen und Folgendes
bereitstellen:

- HTTPS-Endpunkt mit gültigem Zertifikat,
- `ORAKEL_TRANSPORT_AKTIV=1`, `ORAKEL_TRANSPORT_KEY_ID` und
  `ORAKEL_TRANSPORT_TOKEN` (mindestens 32 Zeichen),
- optional `ORAKEL_TRANSPORT_SYMBOLE` als kommagetrennte Allowlist (z. B.
  `EURUSD,US500`); ohne Angabe gelten die bereits in der Abnahmedatenbank
  vorhandenen Symbole,
- in der Serverkonfiguration `[daten] server_zeitzone = "Europe/Athens"`
  passend zum Client,
- einen gültigen Bootstrap-Marker für jedes Symbol-/Zeitrahmen-Paar,
- einen vollständigen, abgeschlossenen Handelstag innerhalb der Frischegrenze
  (M15: 4 Stunden nach der letzten Kerze),
- den Ledger-Fix aus diesem Branch (oder neuer), damit `datenimporte.datei` den
  endgültigen Dateinamen statt `.part` speichert.

Schritte auf dem Windows-Rechner:

1. Den getrennten Abnahmeordner anlegen und die Beispielkonfiguration
   hineinkopieren:

   ```powershell
   $abnahme = Join-Path $env:LOCALAPPDATA "Orakel\Abnahme"
   New-Item -ItemType Directory -Force -Path $abnahme | Out-Null
   Copy-Item -Path "scripts\transport_client.example.toml" -Destination (Join-Path $abnahme "transport.toml")
   ```

   In `transport.toml` `[endpoint].url` und `[endpoint].key_id` der
   Abnahmeinstanz eintragen, `[export].server_zeitzone = "Europe/Athens"`
   setzen und `[state].pfad` auf den getrennten Ordner
   `%LOCALAPPDATA%/Orakel/Abnahme/state` (absoluter Pfad mit Forward Slashes;
   z. B. `(Join-Path $abnahme "state") -replace '\\', '/'`) zeigen lassen.
   Keine Produktionskonfiguration und keinen Produktionszustand verwenden.
2. Den Token nur in der aktuellen PowerShell-Sitzung und ohne Klartextanzeige
   setzen:

   ```powershell
   $secure = Read-Host -Prompt "Transport-Token der Abnahmeinstanz" -AsSecureString
   $env:ORAKEL_TRANSPORT_TOKEN = [System.Net.NetworkCredential]::new("", $secure).Password
   $secure = $null
   if (($env:ORAKEL_TRANSPORT_TOKEN).Length -lt 32) { throw "Token ist kürzer als 32 Zeichen." }
   ```

   `-AsSecureString` verbirgt die Eingabe; der Token gilt nur für diese Sitzung
   und wird an gestartete Kindprozesse vererbt. Er darf nicht in der TOML, im
   Repository, in Logs oder in Prozessargumenten stehen.
3. Konfiguration ohne MT5- oder HTTP-Aktion prüfen:

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_client.py `
       --config "$env:LOCALAPPDATA\Orakel\Abnahme\transport.toml" --check-config
   ```

   Erwartung: Exit-Code `0`.
4. Einen leeren, getrennten Abnahmezustand anlegen:

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_client.py `
       --config "$env:LOCALAPPDATA\Orakel\Abnahme\transport.toml" --init-state
   ```

   Erwartung: Exit-Code `0`; es wird nichts hochgeladen. `status.json` enthält
   danach `status = "erfolg"`, aber nur `details.hinweis = "leerer Zustand
   angelegt"` – das ist **kein** Abnahmeerfolg.
5. Nach einem vollständigen, abgeschlossenen und frischen Handelstag den
   eigentlichen Lauf starten. Für den M15-Block eines Handelstags ist der
   Block ab `00:00` Serverzeit des Folgetags vollständig (Scheduler-Standard
   `00:15`); die Frischegrenze endet 4 Stunden nach der letzten M15-Kerze, bei
   regulärem Schluss um 23:45 Serverzeit also um `03:45` Serverzeit. Beispiel
   Montagsblock: Dienstag `00:00–03:45` Serverzeit (`Europe/Athens`), das sind
   Montag `22:00` bis Dienstag `01:45` UTC.

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_client.py `
       --config "$env:LOCALAPPDATA\Orakel\Abnahme\transport.toml" --once
   $code = $LASTEXITCODE
   ```

   Erwartung: Exit-Code `0`. Am Montagmorgen ist der Freitagsblock zu alt;
   `daten_veraltet` (Exit-Code `3`) ist dann korrekt und darf nicht umgangen
   werden.
6. Das Ergebnis erkennen und prüfen:

   - `status.json` im Abnahmezustand nach `--once`: `status` ist `erfolg`,
     `grund` ist `null`, `details.codes` ist vorhanden und enthält für jede
     Serie `0` (Liste ohne Symbolzuordnung), und je Serie
     `details.serien["<SYMBOL>|<TF>"].letzter_erfolgreicher_handelstag` ist
     der erwartete Handelstag (z. B. `"2026-12-21"`), ebenso
     `letzte_server_sha256`. Ein `status.json` nur mit `details.hinweis`
     stammt von `--init-state`.
   - `state.json`: `uploads["<SYMBOL>|<TF>|<JJJJ-MM-TT>"]` hat `status`
     `erfolgreich` (oder `erfolgreich_degraded`), `grund = null`,
     `http_status = 200`, `server_code` `importiert` oder
     `bereits_vorhanden`, `staged_path` `sent/<SYMBOL>_<TF>_<JJJJMMTT>.csv`;
     der SHA-256 stimmt mit der Datei in `sent/` überein. `staging/` ist leer;
     `serien["<SYMBOL>|<TF>"].letzter_erfolgreicher_handelstag` nennt denselben
     Handelstag.
   - Auf dem Abnahmeserver im Ledger `datenimporte`: der endgültige Dateiname
     (nicht `.part`), SHA-256, Symbol, Zeitrahmen, `zeitzone=Europe/Athens`,
     Kerzenzahl sowie `von` und `bis` stehen korrekt; das Daten-Gate ist frei
     oder eine dokumentierte Warnung liegt vor; im Ereignisprotokoll steht
     `Transport` mit `ok`.
   - Evidenz sichern: Datum und Uhrzeit in UTC, Commit, Host des Endpunkts
     (ohne Token), Exit-Code, `status.json`, Upload-Zusammenfassung aus
     `state.json`, Datei-SHA-256 aus `sent/`, Ledger-Zeile und Serverantwort.
7. Bei Exit-Code `3`, `4` oder `5` oder bei HTTP `4xx`/`5xx` sofort abbrechen,
   Evidenz sichern und die Ursache mit der Exit-Code- und HTTP-Tabelle oben
   klären. Keine Sperre, Frischegrenze, Prüfung oder Serverregel umgehen.

Der Task-Scheduler ist nicht Teil dieses manuellen Abnahmelaufs. Erst nach
bestandenem `--once`-Lauf und ausdrücklicher Freigabe registrieren.

## Task-Scheduler

Der Installer registriert vier Tasks im angemeldeten Benutzerkonto:

- den Transporttask mit einem täglichen Trigger zu `-UploadStart`, umgerechnet
  in lokale Windows-Zeit (Hauptlauf, Standard `00:15` Serverzeit), und
- zusätzlichen täglichen Triggern zu `-EarlyUploadStarts` (Standard `13:15`,
  `17:15` und `23:15` Serverzeit), damit Frühschluss-Blöcke noch innerhalb der
  4-Stunden-Frischegrenze ankommen; `-EarlyUploadStarts @()` deaktiviert sie,
  eine eigene Liste ersetzt die Standardzeiten vollständig,
- den Wächtertask mit einem täglichen Trigger je Uploadzeit plus
  `-WatchdogDelayMinutes` (Standard 60 Minuten): mit den Standardzeiten also
  `01:15`, `14:15`, `18:15` und `00:15` Serverzeit. Jeder Wächterlauf prüft
  den zuletzt vor mindestens 15 Minuten fälligen Upload aus der an ihn
  übergebenen Zeitliste; dadurch überschneidet sich der Wächter um `00:15`
  nicht mit dem gleichzeitig startenden Hauptlauf,
- den Intraday-Task `Orakel Transport Intraday` mit einem `-Once`-Trigger ab
  `-IntradayStart` (Standard `00:05` Serverzeit) und unbegrenzter Wiederholung
  alle `-IntradayIntervalMinutes` (Standard 15 Minuten). PowerShell 5.1 erlaubt
  die Wiederholung nicht direkt am `-Daily`-Umschalter; der `-Once`-Trigger
  ohne `-RepetitionDuration` wiederholt sich unbegrenzt. Der Start um `:05`
  liegt bewusst neben den Tagesblockzeiten `:15`, damit sich die Läufe in der
  Regel nicht überlappen. Mit `-NoIntraday` wird dieser Task nicht angelegt.
- den Intraday-Wächter `Orakel Transport Intraday Wächter` mit einem
  `-Once`-Trigger ab `-IntradayStart` plus `-IntradayWatchdogOffsetMinutes`
  (Standard automatisch 7 Minuten, bei Intervallen unter 8 Minuten höchstens
  `Intervall - 1`; bei 15 Minuten also ab `00:12` Serverzeit) und unbegrenzter
  Wiederholung alle `-IntradayIntervalMinutes`. Der Versatz lässt dem
  Intraday-Task Zeit, den Status zu schreiben, bevor der Wächter prüft.

Der Transporttask startet nicht direkt den Client, sondern
`windows_transport_run.ps1`. Der Runner führt `transport_client.py --once` aus
und übergibt den Exit-Code an `transport_alarm.py`; der ursprüngliche Exit-Code
bleibt das Ergebnis des Tasks. Für den Intraday-Task führt er
`transport_client.py --once --intraday` aus und übergibt dem Alarmmelder
zusätzlich `--intraday`, damit dieser `status_intraday.json` liest. Tagesblock-
und Wächtertask haben:

- `StartWhenAvailable` für einen verpassten Lauf nach Login oder Boot,
- `WakeToRun`, damit Windows den Rechner aus Standby oder Ruhezustand weckt,
  wenn Hardware und Energierichtlinie Weckzeitgeber zulassen,
- `MultipleInstances = IgnoreNew`,
- ein Ausführungslimit von 15 Minuten,
- höchstens zwei native Neustarts im Abstand von 30 Minuten,
- Start auch im Akkubetrieb; ein Wechsel auf Akku stoppt den Lauf nicht.

Der Intraday-Task hat bewusst **kein** `WakeToRun`, damit der Rechner nicht
alle 15 Minuten aus dem Standby geweckt wird. Er hat `StartWhenAvailable`,
`IgnoreNew`, ein Ausführungslimit von 10 Minuten, höchstens zwei native
Neustarts im Abstand von 5 Minuten sowie Start- und Weiterlauf im Akkubetrieb.
Der Intraday-Wächter hat weder `WakeToRun` noch `StartWhenAvailable`, dazu
`IgnoreNew`, ein Ausführungslimit von 5 Minuten, höchstens einen nativen Neustart
im Abstand von 2 Minuten sowie Start- und Weiterlauf im Akkubetrieb. Damit läuft
er im Schlaf nicht und holt verpasste Prüfungen nach dem Aufwachen nicht nach.
Alle vier Tasks laufen nur bei angemeldetem Benutzer und mit demselben
Konfigurations- und Zustandsordner.

### Schlaf, Ruhezustand und Abmeldung

- Ein gesperrter Desktop ist zulässig; der Benutzer muss angemeldet bleiben.
- Im Standby oder Ruhezustand weckt `WakeToRun` den Rechner zum Trigger, sofern
  das Mainboard/BIOS Weckzeitgeber erlaubt und in den Windows-Energieoptionen
  „Wecker zulassen“ aktiv ist. Vor der Inbetriebnahme prüfen:

  ```powershell
  powercfg /devicequery wake_armed
  powercfg /waketimers
  powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE
  ```

  Erscheint kein weckfähiges Gerät, kann der Rechner nicht aufgeweckt werden.
  In der `RTCWAKE`-Abfrage müssen sowohl die Wechselstrom- als auch die
  Gleichstromeinstellung auf `0x00000001` (Aktivieren) stehen. Steht
  Gleichstrom auf `0x00000000`, wacht ein Laptop im Akkubetrieb trotz
  `WakeToRun` und `-AllowStartIfOnBatteries` nicht aus dem Schlaf; dann den
  Laptop nachts am Netz lassen oder die Einstellung in den erweiterten
  Energieoptionen ändern. Nach dem Aufwachen braucht das Netz manchmal einige
  Sekunden; die zwei Task-Neustarts im Abstand von 30 Minuten und der Alarm
  decken das ab.
- Ein vollständig heruntergefahrener Rechner wird nicht aufgeweckt. Verpasste
  Läufe holt `StartWhenAvailable` erst beim nächsten Login nach; das reicht
  wegen der 4-Stunden-Frischegrenze meist nicht für den Hauptlauf.
- Bei abgemeldetem Konto laufen Transport-, Wächter-, Intraday- und
  Intraday-Wächter-Task nicht, weil MT5 eine angemeldete Desktop-Sitzung
  braucht. `StartWhenAvailable` startet Tagesblock-, Wächter- und Intraday-Task
  beim nächsten Login nach; der Tagesblock-Wächter meldet dann den
  ausgebliebenen Tagesblocklauf. Der Intraday-Wächter hat bewusst kein
  `StartWhenAvailable` und läuft erst wieder zu seinem nächsten regulären
  Trigger. Für die nächtliche Abdeckung muss das Task-Konto angemeldet bleiben.
- Der Intraday-Task weckt den Rechner nicht. Schläft der Rechner während der
  Handelssitzung, werden keine Zwischenschnappschüsse gesendet; nach dem
  Aufwachen sendet der nächste reguläre Lauf den dann aktuellen M15-Block,
  sofern er noch innerhalb der 4-Stunden-Frischegrenze liegt. Verpasste
  Zwischenschnappschüsse werden nicht nachgespielt.
- Der Intraday-Wächter weckt den Rechner nicht und hat kein
  `StartWhenAvailable`; im Schlaf läuft er nicht und erzeugt keine Fehlalarme.
  Zusätzlich erkennt er die Handelssitzung nur an frischen MT5-Ticks (siehe
  unten). Nach dem Aufwachen prüft er erst wieder zum nächsten regulären
  Trigger; der Intraday-Task holt seinen verpassten Lauf über
  `StartWhenAvailable` nach.
- Auto-Login ist optional und nur mit BitLocker/TPM und kontrolliertem
  physischem Zugang sinnvoll; es ist nicht Teil des Installers.

Abdeckungsgrenze der Trigger: Ein Lauf um `13:15` erfasst nur Blöcke, deren
letzte Kerze nach `09:15` Serverzeit liegt; `17:15` nur nach `13:15`; `23:15`
nur nach `19:15`; der Hauptlauf `00:15` nur nach `20:15` des Vortags. Ein noch
früherer Schluss oder ein verpasster Lauf kann die 4-Stunden-Frischegrenze
daher nicht mehr einhalten. Für solche Fälle sind weitere Triggerzeiten über
`-EarlyUploadStarts` oder ein angepasster Laufzeitplan nötig; die
Frischeprüfung wird dafür nicht gelockert.

Der Client schläft nie über Minuten und plant keine eigenen Retry-Timer. Die
HTTP-Ebene hat höchstens zwei Versuche pro Lauf; die Scheduler-Ebene höchstens
zwei folgenlose Restarts. Jeder Versuch sendet denselben Hash. Tagesblock und
Intraday teilen sich die Dateisperre im Zustandsordner; ein Lauf, der die Sperre
nicht bekommt, beendet sich ohne Upload (Tagesblock protokolliert
`lauf_bereits_aktiv`, Intraday `intraday_lauf_bereits_aktiv`).

## Fehleralarm und Wächter

Jeder Exit-Code ungleich `0` erzeugt über `transport_alarm.py` einen Alarm:

- `logs/alarms.jsonl` erhält eine Zeile je Alarm, `alarm.json` den letzten Stand,
- auf Windows erscheint zusätzlich ein Balloon-Hinweis (`ORAKEL_ALARM_HINWEIS=0`
  schaltet ihn ab),
- optional wird ein Webhook per HTTPS aufgerufen, wenn die
  Benutzerumgebungsvariable `ORAKEL_ALARM_WEBHOOK_URL` gesetzt ist. Die URL gilt
  als Secret und wird nie in TOML, Task-Argumente, Repo, Status oder Logs
  geschrieben. Ungeschützte HTTP-Ziele ausser `127.0.0.1`/`::1` werden
  abgelehnt; der HTTP-Status wird nur als Zahl vermerkt.

Der Wächtertask prüft nach jedem erwarteten Upload, ob `status.json` nach dem
zuletzt fälligen Lauf aus `-UploadStart` und `-EarlyUploadStarts` aktualisiert
wurde und ob der Status `erfolg` ist. Fehlt der Lauf oder endet er ohne Erfolg,
schreibt er einen Alarm mit Grund `lauf_ausgeblieben` oder `kein_erfolg`. Ein
`lauf_bereits_aktiv`-Eintrag im Transportlog nach der erwarteten Zeit gilt als
laufender Vorgang und nicht als Ausfall. Der Wächter liest nur `status.json`
und das Transportlog und löst keinen Upload aus; Frische- und
Mindestkerzenprüfung bleiben unverändert.

Der Intraday-Task schreibt seinen Status getrennt nach `status_intraday.json`;
sein Runner alarmiert bei jedem Exit-Code ungleich `0` über
`transport_alarm.py --intraday`. Zusätzlich prüft der Intraday-Wächter im
Intervall des Intraday-Tasks (`--intraday-intervall-minuten`, Standard 15):

- Die Handelssitzung gilt als aktiv, wenn mindestens ein konfiguriertes Symbol
  einen MT5-Tick liefert, dessen Zeit höchstens 5 Minuten von der aktuellen
  Zeit abweicht. Ist kein Tick frisch oder ist MT5 nicht verfügbar, schweigt der
  Wächter. So entstehen ausserhalb der Sitzung, an Feiertagen und bei fehlendem
  Feed keine Fehlalarme.
- Innerhalb der Sitzung muss `status_intraday.json` höchstens
  `Intervall + 5 Minuten` alt sein (Standard 20 Minuten). Fehlt sie oder ist sie
  zu alt, prüft er vor einem Alarm nach einer kurzen Nachholfrist von 20 Sekunden
  erneut, damit ein gerade gestarteter oder nach dem Aufwachen nachgeholter Lauf
  nicht als Ausfall gilt. Bleibt der Befund, meldet er
  `intraday_lauf_ausgeblieben`; bei Status ungleich `erfolg` meldet er sofort
  `intraday_kein_erfolg` mit Status und Grund.
- Bei fehlender oder zu alter Statusdatei gilt eine belegte Transport-Sperre
  (`lock`) oder ein `intraday_lauf_bereits_aktiv`-Eintrag im Transportlog
  innerhalb der Zeitspanne als laufender Vorgang und nicht als Ausfall; die
  gemeinsame Sperre kann auch ein Tagesblocklauf halten. Ist die Sperre selbst
  nicht prüfbar, behandelt der Wächter sie nicht als laufenden Vorgang. Der
  tägliche Wächter bewertet weiterhin `status.json`, der Intraday-Wächter
  `status_intraday.json`; beide lesen das gemeinsame Transportlog.
- Der Intraday-Wächter hat kein `WakeToRun` und kein `StartWhenAvailable`;
  im Schlaf läuft er nicht und holt verpasste Prüfungen nicht nach. Er löst
  keinen Upload aus und verändert keine Frische- oder Mindestkerzenprüfung.

Ist die Konfiguration selbst unlesbar,
schreibt der Alarm einen Fallback-Eintrag unter
`%LOCALAPPDATA%\Orakel\Transport`, damit der Fehler nicht in einer versteckten
Task stumm bleibt. Eine manuelle Prüfung ist möglich mit:

```powershell
.\venv\Scripts\python.exe scripts\transport_alarm.py `
    --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" --watchdog `
    --erwartet-serverzeit "00:15,13:15,17:15,23:15"

# Intraday-Wächter (nur in der Handelssitzung) manuell prüfen
.\venv\Scripts\python.exe scripts\transport_alarm.py `
    --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" `
    --intraday-watchdog --intraday-intervall-minuten 15

# Intraday-Abschlussmeldung mit Intraday-Status prüfen
.\venv\Scripts\python.exe scripts\transport_alarm.py `
    --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" --exit-code 0 --intraday
```

## Zustand und Fail-closed

Der Zustandsordner enthält:

```text
%LOCALAPPDATA%\Orakel\Transport\
  state.json
  state.json.bak
  status.json
  status_intraday.json
  lock
  staging\
  sent\
  intraday\
  quarantine\
  logs\
```

`state.json` wird über `state.json.tmp` und `os.replace` atomar ersetzt;
`state.json.bak` ist die letzte gültige Sicherung. Der Server-Ledger bleibt die
Wahrheit, der lokale Zustand ist nur ein Intent-Journal. Tagesblöcke stehen
unter `uploads`, Intraday-Schnappschüsse getrennt unter `intraday`; ältere
Zustandsdateien ohne `intraday` bleiben lesbar und werden beim Laden um einen
leeren Bereich ergänzt. Die lokale Intraday-Datei liegt unter `intraday/` und
wird nie mit `sent/` oder `staging/` des Tagesblocks vermischt; die Aufbewahrung
löscht abgelaufene Intraday-Dateien entsprechend `sent_aufbewahrung_tage`.
Offene Intraday-Records werden von der Aufbewahrung geschützt; ein Intraday-Lauf
schliesst offene Records vergangener Tage als `blockiert` (`nicht_mehr_aktuell`)
und bei leerem oder veraltetem Block als `keine_kerzen` bzw. `daten_veraltet`,
damit ein transienter Fehlschlag am Sitzungsende den Zustand nicht dauerhaft
sperrt. Ein offener Intraday-Record darf nur auf `intraday/` zeigen.

Bei folgenden Befunden wird **kein HTTP-Request und kein neuer MT5-Export**
ausgeführt:

- `state.json` fehlt oder ist unlesbar, während `staging/`, `sent/` oder
  `intraday/` eine Datei enthält,
- die Sperrdatei nicht geöffnet oder gesperrt werden kann (`lock_fehler`),
- der SHA-256 einer Staging-, Sent- oder Intraday-Datei weicht vom Zustand ab,
- eine im Zustand referenzierte offene Datei fehlt.

Der Lauf endet mit Exit 5, schreibt `status=state_reparatur_erforderlich` und
den Grund (`state_fehlt`, `state_unlesbar`, `hash_mismatch`, `datei_fehlt`,
`lock_fehler`) in die Statusdatei des Laufs (`status.json` beim Tagesblock,
`status_intraday.json` beim Intraday-Lauf). `.bak` wird **nicht automatisch**
übernommen und Dateien werden nicht automatisch verschoben oder gelöscht.

### Bedieneraktion bei Fail-closed

1. Task deaktivieren, damit keine weiteren No-Op-Läufe starten.
2. `state.json`, `.bak`, `status.json`, `status_intraday.json` (falls vorhanden), Logs und die betroffenen Dateien sichern.
3. Im serverseitigen Ledger (DB/CLI) prüfen, ob die Datei bereits gebucht ist.
4. `.bak` nur übernehmen, wenn sie gültig ist, zum aktuellen Schema und
   Konfigurationsfingerabdruck passt, alle Datei-Hashes bestätigt und der
   Server-Ledger die Einträge deckt.
5. Bei einem Hash-Mismatch die Datei als beschädigt behandeln und nicht senden.
   Ist der alte Hash serverseitig gebucht, den lokalen Status auf die
   Serverwahrheit zurücksetzen; sonst die Datei nach
   `quarantine/manual_<zeitstempel>/` verschieben und keinen neuen Export
   automatisch starten.
6. Ohne sichere Rekonstruktion alle verwaisten Dateien nach
   `quarantine/manual_<zeitstempel>/` verschieben und einen leeren Zustand nur
   mit ausdrücklicher Freigabe über `--init-state` anlegen.
7. Erst nach einem manuellen `--once`-Testlauf den Task wieder aktivieren und den
   Vorfall im Log dokumentieren.

Sind `staging/`, `sent/` und `intraday/` leer, verlangt der Client trotzdem eine
bewusste Initialisierung mit `--init-state`; ein fehlender Zustand wird nie
stillschweigend als leerer Zustand behandelt.

## Exit-Codes

| Code | Bedeutung |
|---|---|
| `0` | Erfolg, bereits erledigt, Lauf bereits aktiv oder Intraday ohne frische Kerzen übersprungen |
| `2` | transient; Scheduler darf erneut starten |
| `3` | Bedienerentscheidung nötig (Bootstrap, veraltet, Auth, Konfiguration) |
| `4` | MT5 nicht verfügbar oder keine Daten |
| `5` | lokaler Zustand oder Lock beschädigt; Fail-closed |

## HTTP-Klassifikation

- `200 importiert`: Erfolg.
- `200 bereits_vorhanden`: idempotenter Erfolg.
- `200` mit Warnung `Teilwiederherstellung`: Erfolg für den Block, Status
  `erfolgreich_degraded`; der Bootstrap-Marker bleibt ungültig.
- `409 bootstrap_erforderlich`: blockiert, kein automatischer Bootstrap.
- `409 daten_veraltet`: blockiert, kein Retry. (Die lokale Intraday-Vorprüfung
  überspringt einen zu alten Block bereits vor dem HTTP-Aufruf mit Exit-Code
  `0`; der Server lehnt einen zu alten Block weiterhin mit `409` ab.)
- `409 import_belegt`: genau ein Retry mit `Retry-After` (maximal 120 s).
- `400`/`413`/`415`/`401`/`403`/`503 transport_deaktiviert`: blockiert oder
  Quarantäne; kein blinder Retry.
- `500`/`507`/Netzwerkfehler: höchstens zwei Versuche, danach `wartend`.

Der Authorization-Header und der Token werden nicht in `state.json`,
`status.json` oder Logs geschrieben.

Nach einem erfolgreichen Upload baut der Server die Datenakte des Paars
automatisch neu und nennt das Ergebnis im Feld `datenakte` der Antwort
(`status`, `kerzen`, `daten_hash`). Ein Qualitätsbefund sperrt das Paar
weiterhin; schlägt der Neuaufbau unerwartet fehl, bleibt die Antwort Erfolg
und nennt eine Warnung, bis `orakel datenakte` den Stand nachzieht.

## Diagnose

```powershell
Get-ScheduledTask -TaskName "Orakel Transport"
Get-ScheduledTaskInfo -TaskName "Orakel Transport"
Get-ScheduledTask -TaskName "Orakel Transport Wächter"
Get-ScheduledTask -TaskName "Orakel Transport Intraday"
Get-ScheduledTaskInfo -TaskName "Orakel Transport Intraday"
Get-ScheduledTask -TaskName "Orakel Transport Intraday Wächter"
Get-ScheduledTaskInfo -TaskName "Orakel Transport Intraday Wächter"
Get-Content "$env:LOCALAPPDATA\Orakel\Transport\status.json"
Get-Content "$env:LOCALAPPDATA\Orakel\Transport\status_intraday.json"
Get-Content "$env:LOCALAPPDATA\Orakel\Transport\alarm.json"
Get-Content "$env:LOCALAPPDATA\Orakel\Transport\logs\transport.jsonl" -Tail 50
Get-Content "$env:LOCALAPPDATA\Orakel\Transport\logs\alarms.jsonl" -Tail 20
```

## Mischbetrieb mit dem CSV-Import

CLI-Importe (`orakel daten --csv`) und Transport dürfen parallel laufen. Ein
zusätzlicher Import nach gesetztem Bootstrap-Marker macht den Marker nicht
ungültig: `bootstrap_gesetzt` verlangt nur die gespeicherte Mindestkerzenzahl
und einen Endpunkt, den die Reihe noch erreicht (`MAX(ts) >= bis`), keine
Gleichheit. Der Server prüft außerdem keinen Anschluss an den letzten
Endpunkt; ein Tagesblock, der vor oder nach dem CLI-Fenster liegt, wird
gebucht. Überlappende Zeitstempel werden ersetzt, `datenimporte` erhält eine
Zeile je Datei und SHA-256.

Belegt durch `tests/test_transport.py::test_cli_import_nach_bootstrap_blockiert_den_tagesblock_nicht`
(Marker setzen → 50 Kerzen per CLI → Tagesblock mit 96 Kerzen).

Die drei Gates prüfen die gesamte zusammengeführte Reihe, nicht nur den
hochgeladenen Block:

| Gate | Grenze | Antwort bei Verstoß |
|---|---|---|
| Frische | jüngste Kerze höchstens 4 h alt (`max_kurs_alter_stunden_m15`) | 409 `daten_veraltet` |
| Lücken | höchstens 5 % der Abstände über dem Dreifachen des Medians (`max_luecke_pct`) | 400 `datenqualitaet` |
| Sprünge | Preissprung höchstens 25 % (`max_sprung_pct`) | 400 `datenqualitaet` |

Gemeinsame Datenquelle: CLI-Export und Tagesblock müssen aus derselben
MT5-Instanz mit derselben Serverzeitzone (`server_zeitzone`) und demselben
Versatz (`server_versatz_stunden`) stammen. Ein zweiter Feed liefert
abweichende Zeitstempel und Preise; der zuletzt importierte Wert gewinnt, und
die Sprungprüfung kann den Transport blockieren.

## Kontrollierte Nachholung verpasster Blöcke

Ein verpasster Tagesblock wird nicht automatisch nachgeholt. Für einen
ausdrücklich freigegebenen Einzelfall gibt es das manuelle Skript
`scripts/transport_nachholung.py`:

1. Vor der Nachholung im Server-Ledger prüfen, ob der Tag schon gebucht ist.
2. Auf dem Windows-Rechner mit laufendem MT5 den Tag exportieren und
   bestätigen:

   ```powershell
   .\venv\Scripts\python.exe scripts\transport_nachholung.py `
       --config "$env:LOCALAPPDATA\Orakel\Transport\transport.toml" `
       --datum "2026-12-16" `
       --grund "Task wegen Abmeldung ausgeblieben, Ledger geprüft" `
       --bestaetigen
   ```

   Ohne `--bestaetigen`, mit leerem `--grund`, mit heutigem oder zukünftigem
   Datum oder bei bereits vorhandenem Zielordner bricht das Skript ab. Es
   exportiert alle konfigurierten Symbole und Zeitrahmen über dieselben
   MT5-Funktionen wie der Client und prüft jeden Block mit denselben
   Tagesregeln (Datum, OHLC, Mindestkerzen inklusive Frühschluss-Minimum).
   Die Frischeprüfung wird nicht angewendet; der Export ist ausdrücklich
   historisch. Der Clientzustand, `staging/`, `sent/`, der HTTP-Endpunkt und
   der Transport-Token bleiben unberührt.

   Ergebnis ist ein getrennter Ordner
   `%LOCALAPPDATA%\Orakel\Transport\nachholung\YYYYMMDD` mit einer CSV je
   Symbol/Zeitrahmen und `manifest.json`. Das Manifest nennt Datum, Grund,
   Bestätigung, Erstellzeit, Config-Hash, Kerzenzahl, ersten und letzten
   Zeitstempel, Mindestkerzen, SHA-256, den Arbeitsordner und die Argumente für
   den bestehenden Server-CLI-Import. Es wird erst geschrieben, wenn alle
   Blöcke geprüft sind.

3. Ordner auf den Server übertragen und dort mit dem bestehenden CLI ohne
   `--frisch` importieren. Beispiel für Railway:

   ```powershell
   railway volume files upload "$env:LOCALAPPDATA\Orakel\Transport\nachholung\20261216" /nachholung/20261216
   ```

   ```bash
   railway ssh -- sh -c 'cd /app && ORAKEL_DB_PFAD=/data/orakel.db python -m orakel daten \
     --csv /data/nachholung/20261216/EURUSD_M15_20261216.csv \
           /data/nachholung/20261216/US500_M15_20261216.csv \
     --server-zeitzone Europe/Athens'
   ```

   Die Dateiliste und die Zeitzonenargumente stehen im Manifest unter
   `cli_import.argumente`; `--frisch` darf nicht ergänzt werden. Der Import
   nutzt den vorhandenen CLI-Importpfad, bucht die SHA-256 in `datenimporte`
   und baut die Datenakte neu. Ein zweiter Lauf mit demselben SHA-256 wird als
   bereits importiert übersprungen.

4. Nach dem Import Ledger und Datenakte prüfen (`datenimporte`, `orakel
   datenakte`), Ergebnis und Manifest aufbewahren. Der Ordner `nachholung/`
   liegt ausserhalb von `sent/` und wird von der automatischen Aufbewahrung
   nicht gelöscht.

Die Nachholung ersetzt keinen automatischen Lauf und lockert keine
Serverprüfung für den HTTPS-Endpunkt. Sie ist nur für vollständige
Tagesblöcke gedacht, die nachweislich nicht gebucht sind; unvollständige
Blöcke oder fehlende Symbole brechen ab.

## Grenzen

- Die automatisierte Prüfung deckt den Client mit Fake-MT5 und injiziertem
  HTTP-Transport ab. Ein echter Lauf mit dem Broker-Terminal, Task Scheduler
  nach Reboot, Netzwerkausfall und ein vollständiger Bootstrap-Zyklus bleiben
  eine manuelle Windows-Abnahme. Verfahren und Abbruchkriterien stehen in der
  [Abnahme-Checkliste für PR #302](ABNAHME-PR-302.md).
- Ein verpasster Tag kann nach Ablauf der Frischegrenze nicht als neuer
  Delta-Upload nachgeholt werden. Für einen vollständigen, nachweislich nicht
  gebuchten Tagesblock gibt es die manuelle Nachholung über den getrennten
  Ordner und den bestehenden Server-CLI-Import ohne `--frisch` (siehe oben);
  automatische Trigger und der HTTPS-Endpunkt bleiben unverändert streng.
  Exakt gebuchte Altblöcke nur im Rahmen der serverseitigen
  Ledger-Reparatur wieder einspielen.
- Frühschluss-Tage müssen im lokalen `fruehschluss`-Kalender stehen; der Client
  errät sie nicht aus fehlenden Kerzen. Fehlt ein Termin, greift für diesen Tag
  die normale Frischeprüfung. Der Kalender ist jährlich bzw. nach Ankündigung
  des Brokers zu pflegen. Ein datumsbezogenes `mindest_kerzen` muss zur erwarteten
  verkürzten Sitzung passen und darf nicht zum Hochladen unvollständiger Blöcke
  verwendet werden.
- Der Client startet MT5 nicht und speichert kein Kontopasswort.
- Die Aufbewahrung löscht nur abgelaufene `sent/`-, `intraday/`-, `quarantine/`- und Logdateien.
  Den Zustand selbst löscht der Client nicht automatisch.
- Der Intraday-Modus liefert nur aktuelle M15-Kerzen innerhalb der
  konfigurierten Frischegrenze (Standard 4 Stunden). Er ersetzt keinen Tagesblock, lockert keinen
  Bootstrap und keine Paper-Sperre und holt keine verpassten Zwischenschnappschüsse
  nach. Für jeden neuen Snapshot entsteht eine Ledger-Zeile in `datenimporte`.