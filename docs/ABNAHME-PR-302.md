# Manuelle Windows-/MT5-Abnahme für PR #302 mit Intraday- und Scheduler-Erweiterung (PR #441)

**Gegenstand:** Windows-Transportclient und Task-Scheduler aus PR [#302](https://github.com/gxfrty-21/orakel/pull/302), Stand Merge-Commit `6917377`, erweitert um die Intraday-M15-Schnappschüsse, den Intraday-Wächter und die reale Task-Scheduler-Registrierung aus PR [#441](https://github.com/gxfrty-21/orakel/pull/441).

**Ziel:** Den realen Export aus MetaTrader 5, den HTTPS-Upload, die Retry-/Netzwerkpfade, die Fail-closed-Grenzen, die Intraday-Strecke, den Intraday-Wächter sowie Planung, Registrierung und Ausführung der Tasks nachvollziehbar abnehmen.

**Nicht Teil dieser Abnahme:** echte Broker-Orders, Bootstrap auf Produktionsdaten, Merge, Deployment oder Änderungen an produktiven Tasks. Alle Tasks werden ausschliesslich mit eindeutigen Abnahmenamen auf dem isolierten Abnahmerechner registriert und danach wieder entfernt.

## 0. Grenzen und Sicherheitsregeln

- Nur auf einem **dedizierten Windows-Abnahme-Rechner** oder einer isolierten VM ausführen.
- Nur gegen eine ausdrücklich freigegebene **Abnahme-Serverinstanz** testen. Keine Produktionsdatenbank und keinen Produktions-Ledger verändern.
- Der Transport-Token wird ausschließlich über die Umgebungsvariable gesetzt. Er darf nicht in der TOML, in `state.json`, `status.json`, `status_intraday.json`, `alarm.json`, Logs, Task-XML, Prozessargumenten oder Screenshots erscheinen.
- Zuerst wird der Scheduler mit `-WhatIf` geprüft. Eine reale Registrierung ist nur in Abschnitt 5, nur auf dem isolierten Abnahmerechner und nur mit den eindeutigen Abnahmenamen `$TaskName`, `$TaskName Wächter`, `$IntradayTaskName` und `$IntradayWatchdogTaskName` erlaubt. Produktive Tasks und fremde Task-Namen werden nicht angelegt, geändert oder entfernt.
- Die reale Task-Ausführung braucht den Transport-Token als **Benutzerumgebungsvariable** des angemeldeten Task-Kontos. Die Sitzungsvariable allein reicht für die Aufgabenplanung nicht; der Token darf weiterhin nicht in TOML, Task-XML, Argumenten, Logs oder Screenshots stehen.
- Die Intraday-Fälle brauchen eine laufende Handelssitzung mit frischen MT5-Ticks für mindestens ein konfiguriertes Symbol. Fälle für „ausserhalb der Sitzung" werden gesondert in einem sitzungsfreien Zeitfenster ausgeführt.
- Für manuelle Aufrufe in dieser Sitzung den Balloon-Hinweis abschalten (`$env:ORAKEL_ALARM_HINWEIS = "0"`). Die lokalen Alarmdateien `logs/alarms.jsonl` und `alarm.json` werden trotzdem geschrieben. Vom Task Scheduler gestartete Prozesse erben diese Sitzungsvariable nicht (siehe Abschnitt 5.4).
- Vor jedem Lauf prüfen: MT5 läuft, ist angemeldet, das konfigurierte Symbol steht im Market Watch und die benötigte Historie ist geladen.
- Bei einem unerwarteten Ergebnis **sofort abbrechen**, Evidenz sichern und keine Dateien „reparieren“, solange die Serverwahrheit nicht geprüft ist.
- Für die Netzwerkfälle wird ein lokaler Loopback-Stub verwendet. Der Testlauf darf dabei keine echte Serveranfrage erzeugen.

## 1. Arbeitskopie und Testzustand anlegen

Alle folgenden Blöcke in **derselben PowerShell-Sitzung** ausführen; Variablen und Funktionen werden wiederverwendet. PowerShell im Repository-Stamm:

```powershell
$ErrorActionPreference = "Stop"
$Repo   = (Resolve-Path ".").Path
$Python = Join-Path $Repo ".venv\Scripts\python.exe"
$Basis  = Join-Path $env:LOCALAPPDATA "Orakel\Abnahme"
$Config = Join-Path $Basis "transport.toml"
$State  = Join-Path $Basis "state"
$TaskName = "Orakel Transport Abnahme"
$IntradayTaskName = "$TaskName Intraday"
$IntradayWatchdogTaskName = "$TaskName Intraday Wächter"
$ServerZone = "Europe/Athens"   # muss zu [export].server_zeitzone passen
$UploadStart = "00:15"            # Serverzeit
$WatchdogDelayMinutes = 60
$IntradayStart = "00:05"
$IntradayIntervalMinutes = 15
$env:ORAKEL_ALARM_HINWEIS = "0"   # keine Balloon-Hinweise in der Abnahme

New-Item -ItemType Directory -Force $Basis | Out-Null
Copy-Item (Join-Path $Repo "scripts\transport_client.example.toml") $Config -Force
notepad $Config

function Write-Utf8NoBom([string]$Path, [string]$Text) {
    [IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding($false)))
}

# Nach dem Bearbeiten ohne BOM normalisieren; TOML akzeptiert keinen BOM.
Write-Utf8NoBom $Config (Get-Content $Config -Raw)
```

In der Kopie vor dem ersten Lauf anpassen:

- `[endpoint].url` auf die freigegebene Abnahme-Serverinstanz,
- `[endpoint].key_id`,
- `[export].symbole` auf den echten Broker-Symbolnamen inklusive Suffix,
- `[export].server_zeitzone` oder `server_versatz_stunden` passend zum Broker,
- `[export].terminal_pfad` auf die lokale `terminal64.exe`,
- `[state].pfad` auf den **absoluten** Pfad `$State` mit Forward Slashes (z. B. `C:/Users/.../AppData/Local/Orakel/Abnahme/state`), nicht auf den Produktionsordner. Backslashes müssten in TOML verdoppelt werden.

Danach die Platzhalter prüfen; die Ausgabe muss leer sein:

```powershell
Select-String -Path $Config -Pattern 'orakel\.example','<Token','YOUR_TOKEN'
if (-not ((Get-Content $Config -Raw) -match [regex]::Escape($State.Replace('\','/')))) {
    throw "Der Zustandspfad in der TOML zeigt nicht auf den isolierten Abnahmezustand."
}
```

Token nur für die aktuelle PowerShell-Sitzung setzen:

```powershell
$env:ORAKEL_TRANSPORT_TOKEN = Read-Host -Prompt "Transport-Token (wird nicht angezeigt)"
if (($env:ORAKEL_TRANSPORT_TOKEN).Length -lt 32) { throw "Token ist kürzer als 32 Zeichen." }
```

### 1.1 Konfiguration prüfen

```powershell
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $Config --check-config
$code = $LASTEXITCODE
```

**Erwartung:** `$code -eq 0`; Ausgabe `Konfiguration gültig: ...`; keine MT5- oder HTTP-Aktion.

### 1.2 Leeren Testzustand anlegen

```powershell
Remove-Item -Recurse -Force $State -ErrorAction SilentlyContinue
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $Config --init-state
$code = $LASTEXITCODE
```

**Erwartung:** `$code -eq 0`; Ausgabe `Leerer Zustand angelegt: ...`; `state.json` und `status.json` existieren; `staging/`, `sent/` und `intraday/` sind leer; `status_intraday.json` existiert noch nicht.

```powershell
$Status = Get-Content (Join-Path $State "status.json") -Raw | ConvertFrom-Json
$Status.status            # erwartet: erfolg
$Status.grund             # erwartet: null
$Status.details.hinweis   # erwartet: "leerer Zustand angelegt"
```

## 2. Scheduler trocken planen (S1)

Dieser Schritt registriert **keinen** Task. Der eindeutige Testname verhindert, dass ein vorhandener produktiver Task berührt wird.

```powershell
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw "Abnahmetask existiert bereits; zuerst manuell prüfen. Kein Überschreiben."
}
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config `
    -Python $Python `
    -TaskName $TaskName `
    -ServerZeitzone $ServerZone `
    -UploadStart $UploadStart `
    -WhatIf
if (-not $?) { throw "Scheduler-Trockenlauf fehlgeschlagen." }
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw "ABBRUCH: -WhatIf hat einen Task registriert."
}
```

**Erwartung:**

- Der Aufruf endet ohne Fehler.
- Ausgabe enthält: `Geplant: $UploadStart Serverzeit = <lokale Zeit> lokale Zeit; ...`.
- Die lokale Zeit entspricht der Umrechnung von `$UploadStart` Serverzeit am nächsten Server-Kalendertag; Abweichung von mehr als einer Minute ist ein Befund.
- `-ServerZeitzone` muss exakt zu `[export].server_zeitzone` in der TOML passen. Das Scheduler-Skript hat **keinen** Parameter für `server_versatz_stunden`; bei einem festen Broker-Versatz ist der Scheduler-Trockenlauf nicht möglich, und die Abnahme stoppt an dieser Stelle als Befund.
- `Get-ScheduledTask -TaskName $TaskName` liefert **kein** Objekt, weder vor noch nach dem Aufruf.
- Bei unverändertem Aufruf plant der Installer zusätzlich den Intraday-Task
  `$IntradayTaskName` (Standard: ab `00:05` Serverzeit alle 15 Minuten, ohne
  `WakeToRun`) und den Intraday-Wächter `$IntradayWatchdogTaskName` (Standard:
  ab `00:12` Serverzeit, ohne `WakeToRun` und ohne `StartWhenAvailable`);
  `-NoIntraday` blendet beide aus. Auch für sie gilt: `-WhatIf` registriert
  nichts.
- Die Ausgabe nennt für alle vier Tasks die Serverzeit und die umgerechnete
  lokale Zeit; die Intraday-Zeiten müssen zum Serverstart plus 7 Minuten
  (`00:12`) passen, sofern `-IntradayStart` und `-IntradayIntervalMinutes`
  nicht verändert wurden.
- Mit `-NoIntraday` darf die Ausgabe keine Intraday-Zeile nennen; auch dabei
  muss `Get-ScheduledTask` für alle vier Namen leer bleiben.
- Keine Task-XML, keine Task-ID und kein Eintrag in der Windows-Aufgabenplanung wird erzeugt.

Die tatsächlichen Task-Einstellungen (`StartWhenAvailable`, `IgnoreNew`, Tagesblock 15 Minuten/zwei Neustarts, Intraday 10 Minuten/zwei Neustarts ohne `WakeToRun`, Intraday-Wächter ohne `WakeToRun` und ohne `StartWhenAvailable`) sind durch den automatisierten Scheduler-Test abgedeckt. Die reale Registrierung folgt in Abschnitt 5.

## 3. Reale Strecke mit MT5 und Abnahme-Server

### A1 — Erstlauf mit gültigem Tagesblock

Voraussetzungen:

- Bootstrap-Marker für Symbol und Zeitrahmen ist auf der Abnahme-Serverinstanz gesetzt.
- Transport ist dort aktiviert; Token und Key-ID passen.
- MT5-Historie enthält den letzten abgeschlossenen Server-Handelstag.

```powershell
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $Config --once
$code = $LASTEXITCODE
```

**Erwartung:** `$code -eq 0`; `status.json` hat `status=erfolg`, `grund=null`, `details.codes=[0]`.

Zustand prüfen:

```powershell
$Status  = Get-Content (Join-Path $State "status.json") -Raw | ConvertFrom-Json
$Zustand = Get-Content (Join-Path $State "state.json") -Raw | ConvertFrom-Json

$Status | Format-List
$Zustand.uploads.PSObject.Properties | ForEach-Object {
    [pscustomobject]@{
        Key    = $_.Name
        Status = $_.Value.status
        Grund  = $_.Value.grund
        Versuche = $_.Value.versuche
        HTTP   = $_.Value.http_status
        Code   = $_.Value.server_code
        Pfad   = $_.Value.staged_path
    }
} | Format-Table -AutoSize

Get-ChildItem (Join-Path $State "staging"),(Join-Path $State "sent") -ErrorAction SilentlyContinue
```

**Erwartete Werte im Upload-Record:**

- `status`: `erfolgreich` oder `erfolgreich_degraded`
- `grund`: `null`
- `http_status`: `200`
- `server_code`: `importiert` oder `bereits_vorhanden`
- `staged_path`: `sent/<SYMBOL>_<TF>_<JJJJMMTT>.csv`
- `sha256` entspricht dem SHA-256 der Datei unter `sent/`
- `versuche`: `1` oder `2` (bei einem echten Retry)

Dateiintegrität:

```powershell
$rec = ($Zustand.uploads.PSObject.Properties | Select-Object -First 1).Value
$datei = Join-Path $State $rec.staged_path
(Test-Path $datei) -and
((Get-FileHash $datei -Algorithm SHA256).Hash.ToLower() -eq $rec.sha256)
```

**Erwartung:** `True`; `staging/` enthält die erfolgreiche Datei nicht mehr.

Serverseitig muss der Ledger genau eine Buchung für diese Datei zeigen. Auf der Abnahme-Serverinstanz, DB- und Python-Pfad je nach Server-Betriebssystem anpassen:

```bash
.venv/bin/python -c "import sqlite3; c=sqlite3.connect('orakel.db'); print(c.execute('select id,datei,symbol,zeitrahmen,kerzen,bis,importiert_am from datenimporte order by id desc limit 3').fetchall())"
```

**Erwartung:** Auf einer frischen Abnahme-DB genau eine neue Buchung mit passendem Symbol, Zeitrahmen und `bis`-Datum; keine zusätzliche Buchung für einen anderen Tag. Ist derselbe SHA auf der Abnahme-DB bereits gebucht, ist `server_code=bereits_vorhanden` mit **unverändertem** Ledger ebenfalls bestanden; es darf dann keine zweite Zeile entstehen.

### A2 — Wiederholter Lauf ohne Duplikat

Gleiche Konfiguration und gleicher Testzustand, direkt danach:

```powershell
$vorher = (Get-Content (Join-Path $State "state.json") -Raw | ConvertFrom-Json).uploads.PSObject.Properties.Count
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $Config --once
$code = $LASTEXITCODE
$nachher = (Get-Content (Join-Path $State "state.json") -Raw | ConvertFrom-Json).uploads.PSObject.Properties.Count
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher`; keine neue `staging`-Datei; im Log steht `tag_bereits_erfolgreich`; der Server-Ledger bleibt unverändert. Ein erneuter HTTP-Upload derselben erfolgreichen Datei darf in diesem Lauf nicht stattfinden.

### A3 — Kontrollierter Serverfehler ohne Datenverlust

Für die echten HTTP-Klassifikationen zuerst die lokalen Netzwerkfälle aus Abschnitt 6 verwenden. Erst danach, falls die Abnahme-Serverinstanz einen kontrollierten Fehlerzustand anbieten kann, `409 bootstrap_erforderlich` oder `401` testen. Keine Tokens oder Server-Secrets in der Konsole ausgeben. Bei einem unerwarteten Server-Ledger-Eintrag abbrechen.

### Intraday-Vorbereitung — Eigener Zustand für I1–I4

Die Intraday-Fälle brauchen eine aktive Handelssitzung mit frischen MT5-M15-Kerzen (letzte Kerze nicht älter als `max_alter_stunden.M15`, Standard 4 Stunden) und einen leeren Intraday-Zustand. Dafür eine eigene Kopie der Konfiguration verwenden:

```powershell
$IntradayConfig = Join-Path $Basis "transport-intraday.toml"
$IntradayState  = Join-Path $Basis "state-intraday"
$IntradayText   = Get-Content $Config -Raw
$IntradayText   = $IntradayText -replace '(?m)^pfad = ".*"\r?$', ('pfad = "' + ($IntradayState -replace '\\', '/') + '"')
Write-Utf8NoBom $IntradayConfig $IntradayText
Remove-Item -Recurse -Force $IntradayState -ErrorAction SilentlyContinue
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $IntradayConfig --init-state
if ($LASTEXITCODE -ne 0) { throw "init-state für Intraday-Test fehlgeschlagen." }
```

**Erwartung:** `intraday/` ist leer; `status_intraday.json` existiert noch nicht. Schlägt ein Lauf mit `intraday_uebersprungen` fehl, obwohl die Sitzung aktiv ist, ist die Frische-Voraussetzung nicht erfüllt; der Fall ist dann **nicht** bestanden und muss mit frischen Daten wiederholt werden.

### I1 — Frischer M15-Schnappschuss wird hochgeladen

```powershell
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $IntradayConfig --once --intraday
$code = $LASTEXITCODE
$StatusI = Get-Content (Join-Path $IntradayState "status_intraday.json") -Raw | ConvertFrom-Json
$ZustandI = Get-Content (Join-Path $IntradayState "state.json") -Raw | ConvertFrom-Json
$StatusI | Format-List
$ZustandI.intraday.PSObject.Properties | ForEach-Object {
    [pscustomobject]@{
        Key = $_.Name; Status = $_.Value.status; Grund = $_.Value.grund
        Versuche = $_.Value.versuche; HTTP = $_.Value.http_status
        Code = $_.Value.server_code; Pfad = $_.Value.staged_path
    }
} | Format-Table -AutoSize
```

**Erwartung:**

- `$code -eq 0`; `status_intraday.json`: `status=erfolg`, `grund=null`, `details.modus=intraday`, `details.codes=[0]`.
- `state.json` → `uploads` bleibt leer; der neue Record liegt unter `intraday` mit Schlüssel `<SYMBOL>|M15|<Server-Handelstag>`, `status=erfolgreich` (oder `erfolgreich_degraded`), `grund=null`, `http_status=200`, `server_code=importiert` oder `bereits_vorhanden`, `versuche=1`.
- `staged_path` ist `intraday/<SYMBOL>_M15_<JJJJMMTT>.csv`; die Datei existiert, ihr SHA-256 entspricht `sha256`. Die Datei wird nicht nach `sent/` verschoben.
- In `serien` stehen die Intraday-Felder `letzter_intraday_handelstag`, `letzte_intraday_kerze` und `letzte_intraday_server_sha256`; die Tagesblock-Felder sind unverändert.
- Auf dem Abnahme-Server entsteht bei `server_code=importiert` **eine** neue Ledger-Zeile mit Dateiname `SYMBOL_M15_JJJJMMTT.csv`; `bis` entspricht der letzten enthaltenen M15-Kerze (nicht zwingend 23:45). Bei `server_code=bereits_vorhanden` existiert die Zeile mit diesem SHA-256 bereits; der Ledger bleibt dann unverändert.

### I2 — Unveränderter Intraday-Hash erzeugt keinen zweiten Upload

Direkt nach I1, noch innerhalb derselben M15-Kerze:

```powershell
$vorher = ($ZustandI.intraday.PSObject.Properties | Measure-Object).Count
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $IntradayConfig --once --intraday
$code = $LASTEXITCODE
$nachher = (Get-Content (Join-Path $IntradayState "state.json") -Raw | ConvertFrom-Json).intraday.PSObject.Properties.Count
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher`; im Log steht `intraday_unveraendert`; **kein** neuer Request und **keine** neue Server-Ledger-Zeile. Ist zwischen I1 und I2 eine neue M15-Kerze fertig geworden, ist der Hash geändert; dann I2 direkt im Anschluss an einen frischen I1-Lauf wiederholen.

### I3 — Geänderter Intraday-Block erzeugt eine neue Datei und Ledger-Zeile

Nach Ablauf der nächsten M15-Kerze erneut ausführen:

```powershell
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $IntradayConfig --once --intraday
$code = $LASTEXITCODE
$StatusI = Get-Content (Join-Path $IntradayState "status_intraday.json") -Raw | ConvertFrom-Json
$ZustandI = Get-Content (Join-Path $IntradayState "state.json") -Raw | ConvertFrom-Json
$StatusI | Format-List
```

**Erwartung:** `$code -eq 0`; `status_intraday.json` `status=erfolg`; der Record unter `intraday` hat einen **neuen** `sha256` und `staged_path` `intraday/<SYMBOL>_M15_<JJJJMMTT>.csv`; die Datei unter `intraday/` entspricht dem neuen SHA-256; auf dem Server kommt eine weitere Ledger-Zeile mit gleichem Dateinamen und neuem SHA-256 hinzu (bei `server_code=bereits_vorhanden` existiert diese Zeile bereits); im Log steht `intraday_upload_erfolg`. Die Tagesblock-Dateien unter `sent/` bleiben unberührt.

### I4 — Leerer oder zu alter Intraday-Block wird ohne Upload übersprungen

Diesen Fall **ausserhalb** der Handelssitzung ausführen (z. B. nach Handelsschluss oder am Wochenende, wenn die letzte M15-Kerze älter als die Frischegrenze ist oder für den heutigen Server-Handelstag keine Kerzen vorliegen):

```powershell
$StatusVorher = (Get-Content (Join-Path $IntradayState "status_intraday.json") -Raw | ConvertFrom-Json).aktualisiert
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $IntradayConfig --once --intraday
$code = $LASTEXITCODE
Get-Content (Join-Path $IntradayState "logs\transport.jsonl") | Select-String 'intraday_uebersprungen'
```

**Erwartung:** `$code -eq 0`; im Log steht `intraday_uebersprungen` mit `grund=keine_kerzen` oder `grund=daten_veraltet`; `status_intraday.json` zeigt `status=erfolg`, `grund=null`, `details.modus=intraday`; **kein** HTTP-Upload und **keine** neue Server-Ledger-Zeile. Ein offener Intraday-Record wird dabei blockiert, nicht als erfolgreich gebucht.

### I5 — Erfolgreicher Tagesblock für denselben Handelstag überspringt Intraday

**Vorbedingung und Festlegung:** I5 ist nur ausführbar, wenn in `$State\state.json` unter `uploads` bereits ein erfolgreicher Tagesblock mit `handelstag` gleich dem heutigen Server-Handelstag steht (z. B. nach einem Frühschluss-Lauf am selben Tag). Der S4-Tagesblock nach Servermitternacht erfüllt diese Vorbedingung **nicht**: Er lädt den abgeschlossenen Vortag hoch (S4 am 23.12. bucht `handelstag=22.12.`), während der Intraday-Lauf den neuen Server-Handelstag (23.12.) verwendet. Für das Abnahmefenster nach Servermitternacht gilt I5 daher verbindlich als **„nicht eingetreten“**; das ist kein Fehler und keine offene Lücke. Eine separate same-day-Variante ist nicht Teil dieses Ablaufplans. Wer den Fall ausserhalb dieses Fensters mit einem echten Tagesblock für den laufenden Handelstag prüfen kann, führt ihn wie folgt aus; sonst wird der Vergleich der Handelstage als Evidenz notiert:

```powershell
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $Config --once --intraday
$code = $LASTEXITCODE
$StatusI = Get-Content (Join-Path $State "status_intraday.json") -Raw | ConvertFrom-Json
Get-Content (Join-Path $State "logs\transport.jsonl") | Select-String 'tagesblock_bereits_erfolgreich'
```

**Erwartung:** `$code -eq 0`; im Log steht `intraday_uebersprungen` mit `grund=tagesblock_bereits_erfolgreich`; `status_intraday.json` zeigt `status=erfolg`, `grund=null`, `details.modus=intraday`, `details.codes=[0]`; **kein** neuer Intraday-Upload, keine neue Datei unter `intraday/` und keine neue Server-Ledger-Zeile. Bei „nicht eingetreten“ keinen Intraday-Lauf für I5 erzwingen; im Abnahmebericht den Handelstag des Tagesblocks (im Post-Mitternachtsfenster: Vortag; Herkunft S4-Evidenz `S4/ergebnis.json` → `state_uploads`) und den Intraday-Server-Handelstag (Folgetag; aus der I5-Vorprüfung) nennen.

Die Servergrenzen `409 bootstrap_erforderlich` und `409 daten_veraltet` für Intraday werden mit dem Loopback-Stub als **N15** und **N16** in Abschnitt 6.5 geprüft.

## 4. Intraday-Wächter mit echtem MT5 und Alarmsystem

Die Wächterprüfung braucht eine aktive Handelssitzung mit frischem MT5-Tick (höchstens 5 Minuten alt) für mindestens ein konfiguriertes Symbol. Für fehlende oder zu alte Statusdateien wird ein eigener Zustand verwendet, damit `$State` aus Abschnitt 3 unverändert bleibt. Der Balloon-Hinweis ist für diese manuellen Aufrufe über `$env:ORAKEL_ALARM_HINWEIS = "0"` aus Abschnitt 1 abgeschaltet; die lokalen Alarmdateien `alarms.jsonl` und `alarm.json` werden trotzdem geschrieben. Vom Task Scheduler gestartete Prozesse erben die Sitzungsvariable nicht (siehe Abschnitt 5.4).

```powershell
$WatchdogConfig = Join-Path $Basis "transport-watchdog.toml"
$WatchdogState  = Join-Path $Basis "state-watchdog"
$WatchdogText   = Get-Content $Config -Raw
$WatchdogText   = $WatchdogText -replace '(?m)^pfad = ".*"\r?$', ('pfad = "' + ($WatchdogState -replace '\\', '/') + '"')
Write-Utf8NoBom $WatchdogConfig $WatchdogText
Remove-Item -Recurse -Force $WatchdogState -ErrorAction SilentlyContinue
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $WatchdogConfig --init-state
if ($LASTEXITCODE -ne 0) { throw "init-state für Wächtertest fehlgeschlagen." }

function Set-IntradayStatus([string]$Status, [string]$Grund, [datetime]$Aktualisiert) {
    $grundWert = $null
    if ($Grund) { $grundWert = $Grund }
    $daten = [ordered]@{
        aktualisiert = $Aktualisiert.ToUniversalTime().ToString("o")
        status       = $Status
        grund        = $grundWert
        details      = @{ modus = "intraday" }
    }
    $text = $daten | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText(
        (Join-Path $WatchdogState "status_intraday.json"),
        $text,
        (New-Object System.Text.UTF8Encoding($false))
    )
}

function Get-AlarmAnzahl {
    $pfad = Join-Path $WatchdogState "logs\alarms.jsonl"
    if (Test-Path $pfad) { return @(Get-Content $pfad).Count }
    return 0
}

function Invoke-IntradayWatchdog {
    & $Python (Join-Path $Repo "scripts\transport_alarm.py") `
        --config $WatchdogConfig `
        --intraday-watchdog `
        --intraday-intervall-minuten $IntradayIntervalMinutes
}
```

**Wichtig:** W1 bis W5 nur während einer aktiven Sitzung mit frischem Tick ausführen. W2 ist die Positivkontrolle: Bleibt der Alarm während der Sitzung aus, ist die Sitzungserkennung nicht belegt und der Fall **nicht** bestanden. W6 wird dagegen ausdrücklich ausserhalb der Sitzung ausgeführt.

### W1 — Frischer Erfolgsstatus bleibt still

```powershell
Set-IntradayStatus -Status "erfolg" -Grund "" -Aktualisiert (Get-Date)
$vorher = Get-AlarmAnzahl
Invoke-IntradayWatchdog
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher`; kein neuer Eintrag in `logs/alarms.jsonl`.

### W2 — Fehlender Status meldet nach 20 Sekunden `intraday_lauf_ausgeblieben`

```powershell
Remove-Item (Join-Path $WatchdogState "status_intraday.json") -ErrorAction SilentlyContinue
$vorher = Get-AlarmAnzahl
Invoke-IntradayWatchdog
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
$alarm = Get-Content (Join-Path $WatchdogState "alarm.json") -Raw | ConvertFrom-Json
$alarm | Format-List
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher + 1`; `$alarm.grund -eq "intraday_lauf_ausgeblieben"`; `text` nennt `status_intraday.json` und das Intervall `15 Minuten`. Der Lauf dauert etwa 20 Sekunden (Nachholfrist). Bleibt der Alarm in der Sitzung aus, ist der Fall **nicht** bestanden; zuerst Sitzung, Ticket und MT5-Anmeldung prüfen.

### W3 — Zu alter Status meldet `intraday_lauf_ausgeblieben`

```powershell
Set-IntradayStatus -Status "erfolg" -Grund "" -Aktualisiert ((Get-Date).AddMinutes(-30))
$vorher = Get-AlarmAnzahl
Invoke-IntradayWatchdog
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
$alarm = Get-Content (Join-Path $WatchdogState "alarm.json") -Raw | ConvertFrom-Json
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher + 1`; `$alarm.grund -eq "intraday_lauf_ausgeblieben"`; `text` nennt einen Status, der älter als 20 Minuten ist. Der Lauf dauert etwa 20 Sekunden.

### W4 — Frischer Fehlerstatus meldet sofort `intraday_kein_erfolg`

```powershell
Set-IntradayStatus -Status "transient" -Grund "netzwerk" -Aktualisiert (Get-Date)
$vorher = Get-AlarmAnzahl
Invoke-IntradayWatchdog
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
$alarm = Get-Content (Join-Path $WatchdogState "alarm.json") -Raw | ConvertFrom-Json
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher + 1`; `$alarm.grund -eq "intraday_kein_erfolg"`; `text` nennt `Status transient` und `Grund netzwerk`. Hier wird nicht 20 Sekunden gewartet.

### W5 — Laufender Vorgang unterdrückt den Ausbleiben-Alarm

```powershell
Remove-Item (Join-Path $WatchdogState "status_intraday.json") -ErrorAction SilentlyContinue
$logPfad = Join-Path $WatchdogState "logs\transport.jsonl"
New-Item -ItemType Directory -Force (Split-Path $logPfad) | Out-Null
$zeile = [ordered]@{
    ts = (Get-Date).ToUniversalTime().ToString("o")
    ereignis = "intraday_lauf_bereits_aktiv"
} | ConvertTo-Json -Compress
[IO.File]::AppendAllText($logPfad, $zeile + [Environment]::NewLine, (New-Object System.Text.UTF8Encoding($false)))
$vorher = Get-AlarmAnzahl
Invoke-IntradayWatchdog
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher`; kein neuer Alarm. Der Logeintrag `intraday_lauf_bereits_aktiv` innerhalb der Nachholfrist gilt als laufender Vorgang; die Datei wird ohne BOM geschrieben, damit der Wächter sie lesen kann. Die Sperrdatei `lock` wird durch dieselbe Logik und die automatisierten Sperrtests abgedeckt; ein real gehaltener Lock kann während eines laufenden Clientaufsatzes beobachtet werden. Ein **nicht prüfbarer** Lock (z. B. `lock` als Verzeichnis) darf den Wächter dagegen **nicht** stumm schalten; das ist Teil der automatisierten Tests.

### W6 — Ausserhalb der Sitzung, ohne frischen Tick oder ohne MT5 bleibt der Wächter still

Diesen Fall am Wochenende oder nach Handelsschluss ausführen, wenn kein konfiguriertes Symbol einen Tick innerhalb der letzten 5 Minuten hat:

```powershell
Remove-Item (Join-Path $WatchdogState "status_intraday.json") -ErrorAction SilentlyContinue
$vorher = Get-AlarmAnzahl
Invoke-IntradayWatchdog
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher`; kein neuer Alarm und keine 20-Sekunden-Wartezeit. Uhrzeit und Sitzungszustand als Evidenz notieren; während der Sitzung wäre derselbe Zustand ein Pflichtalarm nach W2.

Zusätzlich MT5 schliessen oder in `$WatchdogConfig` vorübergehend einen falschen `terminal_pfad` eintragen und den Befehl erneut ausführen: **Erwartung** ist Exit `0`, eine Warnung `WARNUNG Intraday-Wächter: ...` auf stderr und kein neuer Alarm. Danach MT5 wieder starten bzw. den Pfad zurückstellen.

### W7 — Runner-Alarm bei Intraday-Fehlercode

```powershell
Set-IntradayStatus -Status "transient" -Grund "netzwerk" -Aktualisiert (Get-Date)
$vorher = Get-AlarmAnzahl
& $Python (Join-Path $Repo "scripts\transport_alarm.py") `
    --config $WatchdogConfig --exit-code 2 --intraday
$code = $LASTEXITCODE
$nachher = Get-AlarmAnzahl
$alarm = Get-Content (Join-Path $WatchdogState "alarm.json") -Raw | ConvertFrom-Json
```

**Erwartung:** `$code -eq 0`; `$nachher -eq $vorher + 1`; `$alarm.grund -eq "task_fehler"`; `text` nennt `Orakel Transport Intraday`, `Exit-Code 2`, `Status: transient` und `Grund: netzwerk`.

## 5. Reale Task-Scheduler-Registrierung, Prüfung und Entfernung

Voraussetzungen: S1 aus Abschnitt 2 ist bestanden; der Abnahme-Server ist erreichbar; A1 und I1 (oder ein anderer erfolgreicher Intraday-Lauf) sind gelaufen. Alle vier Tasks laufen unter dem angemeldeten Abnahmebenutzer und tragen ausschliesslich die Abnahmenamen. Produktive Tasks werden weder angefasst noch überschrieben.

### 5.1 Benutzerumgebungsvariable für den Task-Token

Die Aufgabenplanung startet die Tasks in neuen Prozessen. Deshalb muss der Transport-Token im Konto des angemeldeten Benutzers als **Benutzerumgebungsvariable** gesetzt sein; die Sitzungsvariable allein wird von einem Task nicht geerbt. Auf dem isolierten Abnahmerechner:

```powershell
$token = $env:ORAKEL_TRANSPORT_TOKEN
if (-not $token -or $token.Length -lt 32) {
    throw "Transport-Token fehlt in der aktuellen Sitzung."
}
$userToken = [Environment]::GetEnvironmentVariable("ORAKEL_TRANSPORT_TOKEN", "User")
if ($userToken -and $userToken -ne $token) {
    throw "Benutzerumgebungsvariable ORAKEL_TRANSPORT_TOKEN ist bereits anders gesetzt; Abnahme auf isoliertem Konto fortsetzen."
}
$tokenUserGesetzt = -not $userToken
if ($tokenUserGesetzt) {
    [Environment]::SetEnvironmentVariable("ORAKEL_TRANSPORT_TOKEN", $token, "User")
}
$token = $null
$userToken = $null
```

**Erwartung:** Die Benutzerumgebungsvariable ist gesetzt. Der Wert wird nicht ausgegeben und nicht in Dateien, Task-XML oder Argumente geschrieben. War sie bereits mit demselben Wert vorhanden, bleibt sie unverändert; wurde sie hier gesetzt, wird sie in Abschnitt 10.3 wieder entfernt. Bei einem Abbruch vor Abschnitt 10.3 die Variable manuell entfernen.

### 5.2 S2 — Reale Registrierung aller vier Tasks

Zuerst prüfen, dass keiner der vier Abnahmenamen existiert. Bei einem vorhandenen Task abbrechen und ihn **nicht** überschreiben:

```powershell
$Namen = @($TaskName, "$TaskName Wächter", $IntradayTaskName, $IntradayWatchdogTaskName)
foreach ($name in $Namen) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        throw "Abnahmetask '$name' existiert bereits; zuerst manuell prüfen. Kein Überschreiben."
    }
}
```

Registrierung ohne `-WhatIf`:

```powershell
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config `
    -Python $Python `
    -TaskName $TaskName `
    -ServerZeitzone $ServerZone `
    -UploadStart $UploadStart
if (-not $?) { throw "Scheduler-Registrierung fehlgeschlagen." }
```

**Erwartung:** Der Aufruf endet ohne Fehler; die Ausgabe meldet die vier Tasks `$TaskName`, `$TaskName Wächter`, `$IntradayTaskName` und `$IntradayWatchdogTaskName` mit Server- und Lokalzeiten. Die Ausgabe als Evidenz sichern; sie enthält keinen Token.

### 5.3 S3 — Tasks, Trigger, Einstellungen und Task-XML prüfen

```powershell
$Tasks = @{}
foreach ($name in $Namen) {
    $Tasks[$name] = Get-ScheduledTask -TaskName $name -ErrorAction Stop
}

function Assert-TaskEinstellungen {
    param(
        [object]$Task,
        [bool]$StartWhenAvailable,
        [bool]$WakeToRun,
        [string]$Limit,
        [int]$RestartCount,
        [string]$RestartInterval
    )
    $name = $Task.TaskName
    $s = $Task.Settings
    if ($Task.State.ToString() -eq "Disabled") { throw "Task '$name' ist deaktiviert." }
    if ($s.StartWhenAvailable -ne $StartWhenAvailable) { throw "Task '$name': StartWhenAvailable weicht ab." }
    if ($s.WakeToRun -ne $WakeToRun) { throw "Task '$name': WakeToRun weicht ab." }
    if ($s.MultipleInstances.ToString() -ne "IgnoreNew") { throw "Task '$name': MultipleInstances weicht ab." }
    if ($s.ExecutionTimeLimit -ne $Limit) { throw "Task '$name': ExecutionTimeLimit ist $($s.ExecutionTimeLimit), erwartet $Limit." }
    if ($s.RestartCount -ne $RestartCount) { throw "Task '$name': RestartCount weicht ab." }
    if ($s.RestartInterval -ne $RestartInterval) { throw "Task '$name': RestartInterval ist $($s.RestartInterval), erwartet $RestartInterval." }
    if ($s.DisallowStartIfOnBatteries -ne $false) { throw "Task '$name': Start im Akkubetrieb ist gesperrt." }
    if ($s.StopIfGoingOnBatteries -ne $false) { throw "Task '$name': Wechsel auf Akku stoppt den Task." }
}

Assert-TaskEinstellungen -Task $Tasks[$TaskName] -StartWhenAvailable $true -WakeToRun $true -Limit "PT15M" -RestartCount 2 -RestartInterval "PT30M"
Assert-TaskEinstellungen -Task $Tasks["$TaskName Wächter"] -StartWhenAvailable $true -WakeToRun $true -Limit "PT15M" -RestartCount 2 -RestartInterval "PT30M"
Assert-TaskEinstellungen -Task $Tasks[$IntradayTaskName] -StartWhenAvailable $true -WakeToRun $false -Limit "PT10M" -RestartCount 2 -RestartInterval "PT5M"
Assert-TaskEinstellungen -Task $Tasks[$IntradayWatchdogTaskName] -StartWhenAvailable $false -WakeToRun $false -Limit "PT5M" -RestartCount 1 -RestartInterval "PT2M"

if (@($Tasks[$TaskName].Triggers).Count -ne 4) { throw "Tagesblock-Task hat nicht vier Trigger." }
if (@($Tasks["$TaskName Wächter"].Triggers).Count -ne 4) { throw "Tagesblock-Wächter hat nicht vier Trigger." }
foreach ($name in @($IntradayTaskName, $IntradayWatchdogTaskName)) {
    $trigger = @($Tasks[$name].Triggers)
    if ($trigger.Count -ne 1) { throw "Task '$name' hat nicht genau einen Trigger." }
    if ($trigger[0].Repetition.Interval -ne "PT15M") { throw "Task '$name': Wiederholung ist nicht 15 Minuten." }
    if ($trigger[0].Repetition.Duration) { throw "Task '$name': Wiederholung ist zeitlich begrenzt." }
}
foreach ($name in $Namen) {
    if (@($Tasks[$name].Actions).Count -ne 1) { throw "Task '$name' hat nicht genau eine Aktion." }
    if ($Tasks[$name].Principal.LogonType.ToString() -ne "Interactive" -or
        $Tasks[$name].Principal.RunLevel.ToString() -ne "Limited") {
        throw "Task '$name' läuft nicht interaktiv mit begrenzten Rechten."
    }
    if ($Tasks[$name].Principal.UserId -ne "$env:USERDOMAIN\$env:USERNAME") {
        throw "Task '$name' läuft nicht unter dem Abnahmebenutzer."
    }
    $xml = Export-ScheduledTask -TaskName $name
    if ($xml -match [regex]::Escape($env:ORAKEL_TRANSPORT_TOKEN) -or
        $xml -match 'ORAKEL_TRANSPORT_TOKEN|Authorization|Bearer') {
        throw "Task '$name': Task-XML enthält einen Token-Hinweis."
    }
}
$ergebnis = foreach ($name in $Namen) {
    $info = Get-ScheduledTaskInfo -TaskName $name
    [pscustomobject]@{
        TaskName = $name; LastRunTime = $info.LastRunTime
        LastTaskResult = $info.LastTaskResult; NextRunTime = $info.NextRunTime
    }
}
$ergebnis | Format-Table -AutoSize
```

**Erwartung:**

- Keine Abweichung; das Skript wirft keinen Fehler.
- Tagesblock und Tagesblock-Wächter haben je vier tägliche Trigger: Tagesblock `$UploadStart` sowie `13:15`, `17:15`, `23:15` Serverzeit; der Wächter jeweils um `$WatchdogDelayMinutes` (Standard 60 Minuten) versetzt.
- Intraday-Task und Intraday-Wächter haben je einen einmaligen Trigger mit Wiederholung `PT15M` und ohne Begrenzung; der Intraday-Wächter startet standardmässig um `00:12` Serverzeit, also 7 Minuten nach dem Intraday-Task.
- Alle vier Aktionen starten je einen Prozess; in keiner Task-XML stehen Token, `Authorization` oder `Bearer`. `Export-ScheduledTask` und `Get-ScheduledTaskInfo` als Evidenz sichern.
- `NextRunTime` liegt in der Zukunft; die Differenz zwischen Intraday-Task und Intraday-Wächter beträgt bei gleicher Wiederholung 7 Minuten, sofern der Standardversatz verwendet wurde.

### 5.4 S4 — Manueller Start der registrierten Tasks

Die manuellen Starts nutzen die Benutzerumgebungsvariable aus 5.1. Nicht kurz vor einem geplanten Task-Zeitpunkt starten; laufende Tasks werden wegen `IgnoreNew` nicht doppelt gestartet. Vorher den Alarmzähler für `$State` notieren:

```powershell
$alarmPfad = Join-Path $State "logs\alarms.jsonl"
$alarmVorher = 0
if (Test-Path $alarmPfad) { $alarmVorher = @(Get-Content $alarmPfad).Count }

function Wait-TaskFertig([string]$Name, [datetime]$Vorher, [int]$TimeoutSekunden = 90) {
    $frist = (Get-Date).AddSeconds($TimeoutSekunden)
    do {
        Start-Sleep -Seconds 2
        $task = Get-ScheduledTask -TaskName $Name
        $info = Get-ScheduledTaskInfo -TaskName $Name
        if ($task.State.ToString() -ne "Running" -and $info.LastRunTime -gt $Vorher) {
            return $info
        }
    } while ((Get-Date) -lt $frist)
    throw "Task '$Name' lief nicht innerhalb von $TimeoutSekunden Sekunden fertig."
}

$vorherTag = (Get-ScheduledTaskInfo -TaskName $TaskName).LastRunTime
Start-ScheduledTask -TaskName $TaskName
$infoTag = Wait-TaskFertig -Name $TaskName -Vorher $vorherTag
$infoTag | Format-List LastRunTime, LastTaskResult, NextRunTime
```

**Erwartung:** `LastTaskResult -eq 0`; `LastRunTime` ist neuer als vor dem Start; `status.json` und Log wurden aktualisiert. War der heutige Tagesblock bereits erfolgreich, steht im Log `tag_bereits_erfolgreich` und der Ledger bleibt unverändert; sonst ist eine reguläre Tagesblock-Buchung erwartet. Der Tagesblock nach Servermitternacht bucht den Vortag und erfüllt nicht die I5-Vorbedingung; der darauf folgende Intraday-Task ist deshalb kein I5-Lauf (siehe Abschnitt 3, I5). Endet der Task mit Exit `3` und Alarm `task_fehler`, insbesondere mit Status `blockiert`/Grund `auth`, ist die Benutzerumgebungsvariable nicht sichtbar oder falsch: **abbrechen** und die Umgebung prüfen; den Token niemals in die Task-XML eintragen.

```powershell
$vorherIntraday = (Get-ScheduledTaskInfo -TaskName $IntradayTaskName).LastRunTime
Start-ScheduledTask -TaskName $IntradayTaskName
$infoIntraday = Wait-TaskFertig -Name $IntradayTaskName -Vorher $vorherIntraday
$infoIntraday | Format-List LastRunTime, LastTaskResult, NextRunTime
```

**Erwartung:** `LastTaskResult -eq 0`; `status_intraday.json` wurde aktualisiert. In der Sitzung steht im Log `intraday_upload_erfolg` oder `intraday_unveraendert`; war der heutige Tagesblock bereits erfolgreich, `intraday_uebersprungen` mit `grund=tagesblock_bereits_erfolgreich` (nach Servermitternacht löst der S4-Tagesblock für den Vortag diesen Skip nicht aus; siehe I5); ausserhalb der Sitzung `intraday_uebersprungen`. Bei Exit ungleich `0` Alarm `task_fehler` mit der Kennung `Orakel Transport Intraday` prüfen und abbrechen.

Den Intraday-Wächter **erst nach** diesem erfolgreichen manuellen Intraday-Task starten. Hinweis: Die Sitzungsvariable `ORAKEL_ALARM_HINWEIS=0` gilt nicht für vom Task Scheduler gestartete Prozesse; dort kann ein Balloon-Hinweis erscheinen. Entscheidend sind die Alarmdateien.

```powershell
$vorherWaechter = (Get-ScheduledTaskInfo -TaskName "$TaskName Wächter").LastRunTime
Start-ScheduledTask -TaskName "$TaskName Wächter"
$infoWaechter = Wait-TaskFertig -Name "$TaskName Wächter" -Vorher $vorherWaechter
$infoWaechter | Format-List LastRunTime, LastTaskResult, NextRunTime

$alarmVorher = 0
if (Test-Path $alarmPfad) { $alarmVorher = @(Get-Content $alarmPfad).Count }
$vorherIntradayWaechter = (Get-ScheduledTaskInfo -TaskName $IntradayWatchdogTaskName).LastRunTime
Start-ScheduledTask -TaskName $IntradayWatchdogTaskName
$infoIntradayWaechter = Wait-TaskFertig -Name $IntradayWatchdogTaskName -Vorher $vorherIntradayWaechter
$infoIntradayWaechter | Format-List LastRunTime, LastTaskResult, NextRunTime
$alarmNachher = 0
if (Test-Path $alarmPfad) { $alarmNachher = @(Get-Content $alarmPfad).Count }
if ($alarmNachher -ne $alarmVorher) {
    throw "Intraday-Wächter hat einen unerwarteten Alarm ausgelöst."
}
```

**Erwartung:** Beide Wächtertasks enden mit `LastTaskResult -eq 0`. Der Tagesblock-Wächter darf je nach Tagesstatus einen Alarm `lauf_ausgeblieben` oder `kein_erfolg` schreiben; das ist kein Fehler des manuellen Starts, sondern in der Evidenz zu vermerken. Der Intraday-Wächter darf nach einem frischen erfolgreichen Intraday-Lauf in der Sitzung **keinen** neuen Alarm schreiben; ausserhalb der Sitzung bleibt er still. Beide `Get-ScheduledTaskInfo`-Ausgaben als Evidenz sichern.

### 5.5 S5 — `-NoIntraday` real prüfen

Alle vier Abnahmetasks entfernen, dann mit `-NoIntraday` registrieren:

```powershell
& (Join-Path $Repo "scripts\windows_transport_task.ps1") -TaskName $TaskName -Remove
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config `
    -Python $Python `
    -TaskName $TaskName `
    -ServerZeitzone $ServerZone `
    -UploadStart $UploadStart `
    -NoIntraday
if (-not $?) { throw "-NoIntraday-Registrierung fehlgeschlagen." }
$vorhanden = @($Namen | Where-Object { Get-ScheduledTask -TaskName $_ -ErrorAction SilentlyContinue })
if ($vorhanden.Count -ne 2) { throw "Erwartet zwei Tasks bei -NoIntraday, gefunden: $($vorhanden.Count)." }
foreach ($name in @($IntradayTaskName, $IntradayWatchdogTaskName)) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        throw "ABBRUCH: Intraday-Task '$name' wurde mit -NoIntraday registriert."
    }
}
```

**Erwartung:** Der Aufruf endet ohne Fehler; nur `$TaskName` und `$TaskName Wächter` existieren; `$IntradayTaskName` und `$IntradayWatchdogTaskName` existieren nicht. Danach die beiden verbliebenen Tasks mit `-Remove` entfernen.

### 5.6 S6 — Abnahmetasks entfernen

```powershell
& (Join-Path $Repo "scripts\windows_transport_task.ps1") -TaskName $TaskName -Remove
if (-not $?) { throw "Entfernen der Abnahmetasks fehlgeschlagen." }
foreach ($name in $Namen) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        throw "ABBRUCH: Abnahmetask '$name' wurde nicht entfernt."
    }
}
"Alle Abnahmetasks entfernt."
```

**Erwartung:** Das Entfernungsskript endet ohne Fehler; `Get-ScheduledTask` liefert für alle vier Namen kein Objekt. Die Benutzerumgebungsvariable wird erst in Abschnitt 10.3 entfernt, damit spätere Kontrollen sie nicht versehentlich wieder für Tasks sichtbar machen. Produktive Tasks bleiben unverändert.

### 5.7 S7 — Schlaf-/Aufwachtest

Dieser Test dauert mindestens eine Schlafphase und wird in einem Wartungsfenster ausgeführt. Er braucht ein Hardware-Weckgerät (z. B. BIOS-Wake-Timer oder Netzwerkgerät) und die passende Energieeinstellung. Der Abnahmebenutzer muss angemeldet bleiben; die Tasks laufen interaktiv und nicht bei Abmeldung oder gesperrtem Wechsel auf ein anderes Konto. Vorab prüfen:

```powershell
powercfg /devicequery wake_armed
powercfg /waketimers
powercfg /query SCHEME_CURRENT SUB_SLEEP RTCWAKE
```

**Phase A — Tagesblock oder Tagesblock-Wächter weckt:**

1. Einen Tagesblock in einigen Minuten lokal anstehende Serverzeit planen. Dafür die Zeiten in einer Kopie prüfen und dann registrieren:

```powershell
$SchlafUpload = "<Serverzeit in 10 bis 15 Minuten lokaler Zeit>"
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config -Python $Python -TaskName $TaskName `
    -ServerZeitzone $ServerZone -UploadStart $SchlafUpload `
    -WatchdogDelayMinutes 2 -NoIntraday -WhatIf
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config -Python $Python -TaskName $TaskName `
    -ServerZeitzone $ServerZone -UploadStart $SchlafUpload `
    -WatchdogDelayMinutes 2 -NoIntraday
```

2. Rechner vor der berechneten lokalen Zeit in den Schlaf versetzen. Nach dem erwarteten Zeitpunkt prüfen: `Get-ScheduledTaskInfo` für Tagesblock und Wächter, Task-Scheduler-Verlauf, Systemereignisprotokoll und `powercfg /lastwake`. **Erwartung:** Der Rechner ist aufgeweckt (sofern Hardware/BIOS das zulassen) und der Tagesblock-Task oder sein Wächter ist gelaufen. Ein Alarm wegen fehlender/alter Daten ist beim Aufwachen möglich und kein Kriterium für den Wecktest; er ist zu protokollieren.
3. Aufgaben mit `-Remove` entfernen.

**Phase B — Intraday-Task und Intraday-Wächter wecken nicht:**

Voraussetzung: aktive Handelssitzung mit frischem MT5-Tick, damit ein Ausbleiben des Intraday-Laufs überhaupt alarmfähig wäre; der Abnahmebenutzer ist angemeldet. Die vier Abnahmetasks tragen die Namen `Orakel Transport Abnahme`, `Orakel Transport Abnahme Wächter`, `Orakel Transport Abnahme Intraday` und `Orakel Transport Abnahme Intraday Wächter` (Abschnitt 1). Davon haben nur `Orakel Transport Abnahme Intraday` und `Orakel Transport Abnahme Intraday Wächter` `WakeToRun=false`; die beiden Tagesblock-Tasks haben `WakeToRun=true`, liegen aber weit in der Zukunft. Die produktiven Tasks `Orakel Transport` und `Orakel Transport Wächter` werden weder geändert noch deaktiviert. Vor der Registrierung prüfen, dass keiner der vier Abnahmetasknamen existiert und weder ein produktiver Task läuft noch der nächste Lauf eines produktiven Tasks mit `WakeToRun=true` weniger als 60 Minuten entfernt ist; sonst kann ein produktiver Tagesblock-/Wächter-Task den Rechner während der Schlafphase wecken. Kein produktiver Task darf dafür geändert oder deaktiviert werden; gegebenenfalls ein anderes Wartungsfenster wählen.

1. Vier Abnahmetasks registrieren, aber mit `-UploadStart` weit in der Zukunft (z. B. nächster Server-Handelstag), `-EarlyUploadStarts @()` und `-IntradayStart` so, dass der nächste Intraday-Trigger in 10 bis 15 Minuten lokaler Zeit liegt. `-EarlyUploadStarts @()` deaktiviert die festen Frühschluss-Trigger (`13:15`, `17:15`, `23:15` Serverzeit); ohne diesen Parameter würden Tagesblock- und Wächter-Trigger mit `WakeToRun=true` während der Schlafphase aktiv bleiben. Vorher mit `-WhatIf` prüfen:

```powershell
$SchlafUploadB = "<Serverzeit weit in der Zukunft, z. B. nächster Server-Handelstag>"
$SchlafIntraday = "<Serverzeit, die in 10 bis 15 Minuten lokaler Zeit liegt>"
$AbnahmeNamen = @(
    'Orakel Transport Abnahme',
    'Orakel Transport Abnahme Wächter',
    'Orakel Transport Abnahme Intraday',
    'Orakel Transport Abnahme Intraday Wächter'
)
foreach ($name in $AbnahmeNamen) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        throw "Abnahmetask '$name' existiert bereits; zuerst manuell prüfen. Kein Überschreiben."
    }
}
$Produktive = @(Get-ScheduledTask | Where-Object {
    $_.TaskPath -eq '\' -and $_.TaskName -like 'Orakel Transport*' -and
    $_.TaskName -notlike 'Orakel Transport Abnahme*'
})
foreach ($task in $Produktive) {
    $info = Get-ScheduledTaskInfo -TaskName $task.TaskName -TaskPath $task.TaskPath
    if ($task.State.ToString() -eq 'Running') {
        throw "Produktiver Task '$($task.TaskName)' läuft; anderes Wartungsfenster wählen."
    }
    if ($task.Settings.WakeToRun -and $info.NextRunTime -lt (Get-Date).AddMinutes(60)) {
        throw "Nächster produktiver WakeToRun-Lauf '$($task.TaskName)' in weniger als 60 Minuten; anderes Wartungsfenster wählen."
    }
}
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config -Python $Python -TaskName $TaskName `
    -ServerZeitzone $ServerZone -UploadStart $SchlafUploadB `
    -EarlyUploadStarts @() -WatchdogDelayMinutes 2 `
    -IntradayStart $SchlafIntraday -IntradayIntervalMinutes 15 -WhatIf
& (Join-Path $Repo "scripts\windows_transport_task.ps1") `
    -Config $Config -Python $Python -TaskName $TaskName `
    -ServerZeitzone $ServerZone -UploadStart $SchlafUploadB `
    -EarlyUploadStarts @() -WatchdogDelayMinutes 2 `
    -IntradayStart $SchlafIntraday -IntradayIntervalMinutes 15
```

2. Rechner vor dem Intraday-Trigger in den Schlaf versetzen und mindestens zwei Intraday-Intervalle (30 Minuten) schlafen lassen. **Erwartung:** Kein Aufwachen durch `Orakel Transport Abnahme Intraday` oder `Orakel Transport Abnahme Intraday Wächter` (`WakeToRun=false`); im Task-Scheduler-Verlauf keine Läufe dieser beiden Tasks während des Schlafs; `powercfg /waketimers` darf die Timer der Abnahme-Tagesblock-Tasks nennen (diese haben `WakeToRun=true`, liegen aber weit in der Zukunft), aber **keine** Wecktimer der Intraday-Tasks; `status_intraday.json` wird während des Schlafs nicht aktualisiert. Die nächsten produktiven WakeToRun-Läufe müssen mindestens 60 Minuten entfernt sein (Schritt 1).
3. Nach manuellem Aufwachen prüfen: Der Intraday-Task darf wegen `StartWhenAvailable=true` **einmal** nachholen; der Intraday-Wächter hat `StartWhenAvailable=false` und darf die verpassten Prüfungen **nicht** nachholen noch dafür Ausbleiben-Alarme erzeugen. Danach alle vier Abnahmetasks entfernen (PowerShell mit `-ExecutionPolicy Bypass` wegen der auf dem Rechner geltenden Richtlinie):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$Repo\scripts\windows_transport_task.ps1" -TaskName "Orakel Transport Abnahme" -Remove
```

Danach den Abschluss aus Abschnitt 10.3 ausführen; die produktiven Tasks bleiben unverändert.

Kann die vorhandene Hardware nicht aufwecken, ist S7 **nicht bestanden**; die Abnahme bleibt mit dokumentierter Hardwareeinschränkung offen und darf nicht als bestanden gemeldet werden. Die `powercfg`- und Verlaufsausgaben sind als Evidenz zu sichern.

## 6. Netzwerk- und Retry-Fälle mit lokalem Stub

Die folgenden Fälle ersetzen nur den HTTP-Endpunkt. Der Export kommt weiterhin aus dem echten MT5; es wird **kein** Produktionsserver kontaktiert. Der Stub bindet ausschließlich an `127.0.0.1`.

### 6.1 Netzwerk-Testkonfiguration

```powershell
$NetzConfig = Join-Path $Basis "transport-netz.toml"
$NetzState  = Join-Path $Basis "state-netz"
$NetzText   = Get-Content $Config -Raw
$NetzText   = $NetzText -replace '(?m)^url = ".*"\r?$', 'url = "http://127.0.0.1:18080/api/daten/import"'
$NetzText   = $NetzText -replace '(?m)^pfad = ".*"\r?$', ('pfad = "' + ($NetzState.Replace('\','/')) + '"')
$NetzText   = $NetzText -replace '(?m)^timeout_sekunden = .*\r?$', 'timeout_sekunden = 1'
$NetzText   = $NetzText -replace '(?m)^basis_sekunden = .*\r?$', 'basis_sekunden = 0'
$NetzText   = $NetzText -replace '(?m)^jitter_sekunden = .*\r?$', 'jitter_sekunden = 0'
$NetzText   = $NetzText -replace '(?m)^retry_after_max_sekunden = .*\r?$', 'retry_after_max_sekunden = 1'
Write-Utf8NoBom $NetzConfig $NetzText

function Reset-NetzState {
    Remove-Item -Recurse -Force $NetzState -ErrorAction SilentlyContinue
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $NetzConfig --init-state
    if ($LASTEXITCODE -ne 0) { throw "init-state für Netzwerktest fehlgeschlagen." }
}
```

Die Werte `timeout_sekunden=1`, `basis_sekunden=0` und `retry_after_max_sekunden=1` gelten nur für die Abnahme. Sie verkürzen die Wartezeiten, ändern aber nicht die Retry-Klassifikation. Die echte Konfiguration bleibt bei den dokumentierten Werten.

### 6.2 Lokaler HTTP-Stub

Datei `%LOCALAPPDATA%\Orakel\Abnahme\abnahme_stub.py` anlegen:

```python
"""Nur für die manuelle Transport-Abnahme: Loopback-HTTP-Stub."""
from __future__ import annotations

import argparse
import hashlib
import json
import socket
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    modus = "500"
    anfragen = 0

    def log_message(self, *_args):
        return

    def do_POST(self):
        Handler.anfragen += 1
        laenge = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(laenge)
        print(
            f"{time.strftime('%H:%M:%S')} ANFRAGE {Handler.anfragen} "
            f"modus={self.modus} bytes={len(body)} "
            f"request_id={self.headers.get('X-Orakel-Request-Id')}",
            flush=True,
        )
        if self.modus == "timeout":
            time.sleep(10)
            self.close_connection = True
            return
        if self.modus == "reset":
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.connection.close()
            return

        status, code = {
            "500": (500, "server_500"),
            "507": (507, "server_507"),
            "429": (429, "server_429"),
            "409": (409, "import_belegt"),
            "bootstrap": (409, "bootstrap_erforderlich"),
            "veraltet": (409, "daten_veraltet"),
            "401": (401, "token_ungueltig"),
            "503": (503, "transport_deaktiviert"),
            "400": (400, "hash_mismatch"),
            "ok": (200, "importiert"),
            "degraded": (200, "importiert"),
            "bereits": (200, "bereits_vorhanden"),
        }[self.modus]
        antwort = {
            "ok": status == 200,
            "code": code,
            "sha256": hashlib.sha256(body).hexdigest(),
            "warnungen": ["Teilwiederherstellung: Stub-Test"] if self.modus == "degraded" else [],
        }
        roh = json.dumps(antwort).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(roh)))
        if self.modus in {"429", "409"}:
            self.send_header("Retry-After", "1")
        self.end_headers()
        self.wfile.write(roh)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--modus", required=True,
        choices=["500", "507", "429", "409", "401", "503", "400",
                 "bootstrap", "veraltet", "ok", "degraded", "bereits",
                 "timeout", "reset"],
    )
    parser.add_argument("--port", type=int, default=18080)
    args = parser.parse_args()
    Handler.modus = args.modus
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"STUB {args.modus} auf 127.0.0.1:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
```

Stub starten und beenden:

```powershell
$Stub  = Join-Path $Basis "abnahme_stub.py"
$StubLog = Join-Path $Basis "stub.log"
$StubErr = Join-Path $Basis "stub.err"
Remove-Item $StubLog,$StubErr -Force -ErrorAction SilentlyContinue

if (Get-NetTCPConnection -LocalPort 18080 -State Listen -ErrorAction SilentlyContinue) {
    throw "Port 18080 ist bereits belegt; zuerst den anderen Prozess prüfen."
}
$stubArgumente = "`"$Stub`" --modus 500 --port 18080"
$p = Start-Process -FilePath $Python `
    -ArgumentList $stubArgumente `
    -RedirectStandardOutput $StubLog `
    -RedirectStandardError $StubErr `
    -PassThru -WindowStyle Hidden
Start-Sleep -Milliseconds 700
if ($p.HasExited) { throw "Stub startet nicht: $(Get-Content $StubErr -Raw)" }

try {
    # Hier den jeweiligen Client-Lauf ausführen.
} finally {
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
}
```

Den Modus im Startbefehl für jeden Fall ersetzen. Nach jedem Lauf:

```powershell
$Status  = Get-Content (Join-Path $NetzState "status.json") -Raw | ConvertFrom-Json
$Zustand = Get-Content (Join-Path $NetzState "state.json") -Raw | ConvertFrom-Json
$Status | Format-List
$Zustand.uploads.PSObject.Properties | ForEach-Object {
    [pscustomobject]@{Key=$_.Name; Status=$_.Value.status; Grund=$_.Value.grund;
        Versuche=$_.Value.versuche; HTTP=$_.Value.http_status;
        Code=$_.Value.server_code; RequestId=$_.Value.request_id;
        Pfad=$_.Value.staged_path}
} | Format-Table -AutoSize
Get-Content $StubLog -ErrorAction SilentlyContinue
(Get-Content $StubLog | Select-String 'ANFRAGE').Count
```

### 6.3 Fälle

Für jeden Fall den Stub im angegebenen Modus starten, den Client mit `--once` ausführen und die Werte mit den Erwartungen vergleichen. Bei Zeitüberschreitung/Reset den Stub im `finally` beenden.

**Reihenfolge ist wichtig:** `state.json` bindet den Konfigurationshash. Bei N1/N2 die URL **vor** `Reset-NetzState` ändern; sonst meldet der Client `konfiguration` und Exit 3, statt den Netzwerkpfad zu testen. Nach N1/N2 die URL wieder auf `http://127.0.0.1:18080/api/daten/import` setzen und erneut `Reset-NetzState` ausführen.

```powershell
function Set-NetzUrl([string]$Url) {
    $t = Get-Content $NetzConfig -Raw
    $t = $t -replace '(?m)^url = ".*"\r?$', ('url = "' + $Url + '"')
    Write-Utf8NoBom $NetzConfig $t
}
```

N1 und N2 konkret:

```powershell
# N1: Connection refused
if (Get-NetTCPConnection -LocalPort 18081 -State Listen -ErrorAction SilentlyContinue) {
    throw "Port 18081 ist belegt; N1 würde keinen Connection-refused-Fall testen."
}
Set-NetzUrl "http://127.0.0.1:18081/api/daten/import"
Reset-NetzState
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $NetzConfig --once
$code = $LASTEXITCODE
# Erwartung: 2; status.json transient; Upload wartend/netzwerk; 0 Stub-Requests

# N2: DNS
Set-NetzUrl "https://nicht-vorhanden.invalid/api/daten/import"
Reset-NetzState
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $NetzConfig --once
$code = $LASTEXITCODE
# Erwartung: 2; status.json transient; Upload wartend/netzwerk; 0 Stub-Requests

# Zurück auf den Stub-Endpunkt für N3–N14
Set-NetzUrl "http://127.0.0.1:18080/api/daten/import"
Reset-NetzState
```

| ID | Vorbereitung | Client-/Stub-Aufruf | Requests | Exit | `status.json` | Upload-Record |
|---|---|---|---:|---:|---|---|
| N1 | Port 18081 unbelegt; URL auf `http://127.0.0.1:18081/api/daten/import` | `--once` ohne Stub | 0 | 2 | `status=transient`, `grund=null`, `details.codes=[2]` | `status=wartend`, `grund=netzwerk`, `versuche=2`, `http_status=null` |
| N2 | URL auf `https://nicht-vorhanden.invalid/api/daten/import` | `--once` ohne Stub | 0 | 2 | wie N1 | wie N1 |
| N3 | Stub `--modus timeout` | `--once` | 2 | 2 | wie N1 | `wartend`, `netzwerk`, `versuche=2`; Laufzeit ca. 2 × Timeout |
| N4 | Stub `--modus reset` | `--once` | 2 | 2 | wie N1 | `wartend`, `netzwerk`, `versuche=2` |
| N5 | Stub `--modus 500` | `--once` | 2 | 2 | `status=transient`, `grund=null` | `wartend`, `grund=server_500`, `http_status=500`, `server_code=server_500`, `versuche=2` |
| N6 | Stub `--modus 507` | `--once` | 2 | 2 | wie N5 | `wartend`, `grund=server_507`, `http_status=507`, `versuche=2` |
| N7 | Stub `--modus 429` | `--once` | 2 | 2 | wie N5 | `wartend`, `grund=server_429`, `http_status=429`, `versuche=2`; zweiter Request mindestens 1 s später |
| N8 | Stub `--modus 409` | `--once` | 2 | 2 | wie N5 | `wartend`, `grund=import_belegt`, `http_status=409`, `versuche=2`; zweiter Request mindestens 1 s später |
| N9 | Stub `--modus 401` | `--once` | 1 | 3 | `status=blockiert`, `grund=auth`, `details` ohne `codes` (globaler Stopp) | `status=blockiert`, `grund=auth`, `http_status=401`, `server_code=token_ungueltig`, `versuche=1` |
| N10 | Stub `--modus 503` | `--once` | 1 | 3 | `status=blockiert`, `grund=transport_deaktiviert` | `blockiert`, `grund=transport_deaktiviert`, `http_status=503`, `versuche=1` |
| N11 | Stub `--modus 400` | `--once` | 1 | 3 | `status=blockiert`, `grund=null` | `status=quarantaene`, `grund=hash_mismatch`, `staged_path=quarantine/...`; `.error.json` vorhanden |
| N12 | Stub `--modus ok` | `--once` | 1 | 0 | `status=erfolg`, `grund=null` | `status=erfolgreich`, `http_status=200`, `server_code=importiert`; Datei unter `sent/` |
| N13 | Stub `--modus degraded` | `--once` | 1 | 0 | `status=erfolg` | `status=erfolgreich_degraded`, Warnung enthält `Teilwiederherstellung` |
| N14 | Stub `--modus bereits` | `--once` | 1 | 0 | `status=erfolg` | `status=erfolgreich`, `server_code=bereits_vorhanden` |

**Wichtig:** `status=transient` mit `grund=null` ist korrekt; der konkrete Grund steht im Upload-Record. Bei N1/N2 sind die „Requests“ die zwei Verbindungsversuche des Clients; ein Server sieht davon nichts. Bei N11 wird die Datei nach `quarantine/` verschoben; bei N12/N13/N14 nach `sent/`.

### 6.4 Retry-Budget, Request-ID und Retry-After

Für 6.4 mit `Reset-NetzState` starten; die N5-Zeile aus 6.3 zählt nicht mit. Dann drei Läufe hintereinander ausführen (jeweils `--once`, ohne `Reset-NetzState`):

- Nach Lauf 1: `versuche=2`
- Nach Lauf 2: `versuche=4`
- Nach Lauf 3: `versuche=6`
- Lauf 4: Exit `3`, **kein weiterer Request**, Upload-Record `status=blockiert`, `grund=budget`

**Erwartung:** Der Stub hat insgesamt genau 6 Requests gesehen. Die Request-ID in allen Requests und im Upload-Record ist identisch. Bei N7/N8 muss zwischen den beiden Requests mindestens die in `Retry-After: 1` angegebene Sekunde liegen.

### 6.5 N15 und N16 — Intraday-Servergrenzen mit lokalem Stub

Diese Fälle brauchen frische heutige M15-Kerzen aus echtem MT5 (Handelssitzung) und den Stub aus Abschnitt 6.2. Sie senden nur an `127.0.0.1`, nie an den Abnahmeserver. Vorher `Reset-NetzState` und den Stub im genannten Modus starten; der Modus wird wie in Abschnitt 6.2 im Stub-Argument ersetzt.

| ID | Vorbereitung | Aufruf | Requests | Exit | `status_intraday.json` | Intraday-Record |
|---|---|---|---:|---:|---|---|
| N15 | Stub `--modus bootstrap` | `--config $NetzConfig --once --intraday` | 1 | 3 | `status=blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday` | `status=blockiert`, `grund=bootstrap`, `versuche=1` |
| N16 | Stub `--modus veraltet` | `--config $NetzConfig --once --intraday` | 1 | 3 | `status=blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday` | `status=blockiert`, `grund=daten_veraltet`, `versuche=1` |

**Erwartung:** Genau ein Request je Fall, kein Retry, Exit `3`; `status_intraday.json` zeigt bei Serienfehlern `status=blockiert`, `grund=null`, `details.codes=[3]`, `details.modus=intraday`; den konkreten Grund `bootstrap` bzw. `daten_veraltet` tragen Log und `state.json` → `intraday`; `uploads` bleibt leer. Ist der lokale Block leer oder älter als die Frischegrenze, überspringt der Client den Lauf bereits lokal (`intraday_uebersprungen`); dann ist der Fall nicht aussagekräftig und muss mit frischen Daten wiederholt werden.

## 7. Fail-closed-Fälle ohne Serverkontakt

Diese Fälle prüfen, dass der Client bei beschädigtem Zustand, fehlender Konfiguration oder fehlendem Token **vor** MT5-Export und HTTP stoppt. Dafür einen eigenen Zustand verwenden:

```powershell
$FixConfig = Join-Path $Basis "transport-fix.toml"
$FixState  = Join-Path $Basis "state-fix"
$FixText   = Get-Content $NetzConfig -Raw
$FixText   = $FixText -replace '(?m)^pfad = ".*"\r?$', ('pfad = "' + ($FixState.Replace('\','/')) + '"')
Write-Utf8NoBom $FixConfig $FixText

function Reset-FixState {
    Remove-Item -Recurse -Force $FixState -ErrorAction SilentlyContinue
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --init-state
    if ($LASTEXITCODE -ne 0) { throw "init-state für Fail-closed-Test fehlgeschlagen." }
}

function Start-LocalStub([string]$Modus) {
    Remove-Item $StubLog,$StubErr -Force -ErrorAction SilentlyContinue
    $stubArgumente = "`"$Stub`" --modus $Modus --port 18080"
    $prozess = Start-Process -FilePath $Python `
        -ArgumentList $stubArgumente `
        -RedirectStandardOutput $StubLog `
        -RedirectStandardError $StubErr `
        -PassThru -WindowStyle Hidden
    Start-Sleep -Milliseconds 700
    if ($prozess.HasExited) { throw "Stub startet nicht: $(Get-Content $StubErr -Raw)" }
    return $prozess
}

function Show-FixErgebnis {
    $s = Get-Content (Join-Path $FixState "status.json") -Raw | ConvertFrom-Json
    $z = Get-Content (Join-Path $FixState "state.json") -Raw | ConvertFrom-Json -ErrorAction SilentlyContinue
    [pscustomobject]@{Status=$s.status; Grund=$s.grund;
        Codes=($s.details.codes -join ','); Uploads=$z.uploads.PSObject.Properties.Count}
    Get-Content $StubLog -ErrorAction SilentlyContinue
    "Stub-Requests: " + ((Get-Content $StubLog -ErrorAction SilentlyContinue | Select-String 'ANFRAGE').Count)
}
```

### F1 — `state.json` fehlt, aber Staging-Datei vorhanden

```powershell
Remove-Item -Recurse -Force $FixState -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force (Join-Path $FixState "staging") | Out-Null
Set-Content (Join-Path $FixState "staging\EURUSD_M15_20250102.csv") "kein gueltiger CSV-Inhalt"
$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
    $code = $LASTEXITCODE
} finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Show-FixErgebnis
```

**Erwartung:** Exit `5`; `status=state_reparatur_erforderlich`, `grund=state_fehlt`; **0** Stub-Requests; die Staging-Datei bleibt unverändert.

### F2 — Datei-Hash passt nicht zum Zustand

```powershell
Reset-FixState
$p = Start-LocalStub "500"
try { & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once } finally { Stop-Process -Id $p.Id -Force }
if ($LASTEXITCODE -ne 2) { throw "Vorbereitung für F2 fehlgeschlagen: erwartet Exit 2." }

$datei = Get-ChildItem (Join-Path $FixState "staging") -Filter "*.csv" | Select-Object -First 1
if (-not $datei) { throw "Keine Staging-Datei für F2 vorhanden." }
Add-Content $datei.FullName "X"

$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
    $code = $LASTEXITCODE
} finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Show-FixErgebnis
```

**Erwartung:** Exit `5`; `status=state_reparatur_erforderlich`, `grund=hash_mismatch`; **0** neue Stub-Requests; die Datei bleibt am Ort und wird nicht verändert.

### F3 — Sperrpfad nicht nutzbar

```powershell
Reset-FixState
Remove-Item -Force (Join-Path $FixState "lock") -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force (Join-Path $FixState "lock") | Out-Null
$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
    $code = $LASTEXITCODE
} finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Remove-Item -Recurse -Force (Join-Path $FixState "lock") -ErrorAction SilentlyContinue
Show-FixErgebnis
```

**Erwartung:** Exit `5`; `status=state_reparatur_erforderlich`, `grund=lock_fehler`; **0** Stub-Requests. Ein aktiver, aber gültiger Lock eines anderen Prozesses ist ein eigener Fall: Der Client beendet sich dann mit Exit `0` und `lauf_bereits_aktiv`; dieser Fall ist durch die automatisierten Sperrtests abgedeckt.

### F4 — `state.json` ist kein gültiges JSON

```powershell
Reset-FixState
Set-Content (Join-Path $FixState "state.json") "{kaputt"
$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
    $code = $LASTEXITCODE
} finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Show-FixErgebnis
```

**Erwartung:** Exit `5`; `status=state_reparatur_erforderlich`, `grund=state_unlesbar`; **0** Stub-Requests.

### F5 — Pflicht-Zeitzone fehlt

```powershell
$NoZone = Join-Path $Basis "transport-ohne-zone.toml"
$NoZoneText = (Get-Content $NetzConfig |
    Where-Object { $_ -notmatch '^\s*server_zeitzone\s*=' -and $_ -notmatch '^\s*server_versatz_stunden\s*=' }) -join "`r`n"
Write-Utf8NoBom $NoZone $NoZoneText
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $NoZone --check-config
$code = $LASTEXITCODE
```

**Erwartung:** Exit `3`; Fehlermeldung nennt `server_zeitzone`/`server_versatz_stunden`; keine MT5-/HTTP-Aktion. `--check-config` schreibt kein neues `status.json`.

### F6 — Token fehlt

```powershell
$savedToken = $env:ORAKEL_TRANSPORT_TOKEN
Remove-Item Env:\ORAKEL_TRANSPORT_TOKEN -ErrorAction SilentlyContinue
Reset-FixState
$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
    $code = $LASTEXITCODE
} finally {
    Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    if ($savedToken) { $env:ORAKEL_TRANSPORT_TOKEN = $savedToken }
}
Show-FixErgebnis
```

**Erwartung:** Exit `3`; `status=blockiert`, `grund=auth`; **0** Stub-Requests. Der Token wird nicht ausgegeben.

### F7 — Zustand fehlt und keine Dateien vorhanden

```powershell
Remove-Item -Recurse -Force $FixState -ErrorAction SilentlyContinue
$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
    $code = $LASTEXITCODE
} finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
Show-FixErgebnis
```

**Erwartung:** Exit `5`; `status=state_reparatur_erforderlich`, `grund=state_fehlt_init`; **0** Stub-Requests. Es wird kein Zustand automatisch angelegt.

### F8 — MT5 nicht verfügbar

MT5-Terminal schließen oder vorübergehend einen falschen `terminal_pfad` in einer Kopie der Konfiguration eintragen. Dann mit vorhandenem Testzustand:

```powershell
Reset-FixState
& $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once
$code = $LASTEXITCODE
$Status = Get-Content (Join-Path $FixState "status.json") -Raw | ConvertFrom-Json
```

**Erwartung:** Exit `4`; `status=mt5_nicht_verfuegbar`; `grund` ist `mt5_start` oder `mt5_fehlt`; keine HTTP-Anfrage. Danach MT5 wieder starten und anmelden.

### F9 — `state.json` fehlt, aber Intraday-Datei vorhanden

```powershell
Remove-Item -Recurse -Force $FixState -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force (Join-Path $FixState "intraday") | Out-Null
Set-Content (Join-Path $FixState "intraday\EURUSD_M15_20250102.csv") "kein gueltiger CSV-Inhalt"
$p = Start-LocalStub "ok"
try {
    & $Python (Join-Path $Repo "scripts\transport_client.py") --config $FixConfig --once --intraday
    $code = $LASTEXITCODE
} finally { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
$s = Get-Content (Join-Path $FixState "status_intraday.json") -Raw | ConvertFrom-Json
$s | Format-List
"Stub-Requests: " + ((Get-Content $StubLog -ErrorAction SilentlyContinue | Select-String 'ANFRAGE').Count)
```

**Erwartung:** Exit `5`; `status_intraday.json` zeigt `status=state_reparatur_erforderlich`, `grund=state_fehlt`; **0** Stub-Requests; die Intraday-Datei bleibt unverändert. Es wird kein Tagesblock-Status geschrieben.

## 8. Erwartete Status- und Exit-Werte

### 8.1 Exit-Codes

| Exit | Bedeutung | Typische Fälle |
|---:|---|---|
| `0` | Lauf erfolgreich, Tag bereits erfolgreich gebucht, Intraday übersprungen, Wächterlauf beendet oder ein anderer Lauf hält den Lock | Setup, A1, A2, I1–I4, I5 (falls ausgeführt), N12–N14, W1–W7, S1–S6, S7 (Task-Ergebnis), aktiver Lock |
| `2` | Transienter Fehler; Zustand bleibt für einen späteren Lauf offen | N1–N8 |
| `3` | Blockiert, Bedienerentscheidung, Auth-/Konfigurationsfehler | N9–N11, N15, N16, F5, F6 |
| `4` | MT5 nicht verfügbar oder Symbol nicht auswählbar | F8 |
| `5` | Zustand, Datei oder Lock fail-closed nicht nutzbar | F1–F4, F7, F9 |
| `1` | Unerwarteter Laufzeitfehler; **Abnahme abbrechen** | jeder ungeplante Fall |

### 8.2 Statusdateien (`status.json` und `status_intraday.json`)

| `status` | `grund` | `details.codes` | Bedeutung |
|---|---|---|---|
| `erfolg` | `null` | `[0]` | Alle Serien erfolgreich oder bereits gebucht |
| `transient` | `null` | `[2]` | Mindestens eine Serie transient; konkreter Grund im Upload-Record |
| `blockiert` | `auth`, `transport_deaktiviert`, `bootstrap`, `daten_veraltet`, `server_409` oder `null` | `[3]` oder nicht vorhanden | Dauerhaft blockiert; bei globalem Stopp (`auth`, `transport_deaktiviert`) fehlt `details.codes`; bei `null` steht der Grund im Upload-Record |
| `mt5_nicht_verfuegbar` | `mt5_start`, `mt5_fehlt`, `mt5_symbol` | nicht vorhanden | MT5-Phase fehlgeschlagen |
| `state_reparatur_erforderlich` | `state_fehlt`, `state_fehlt_init`, `state_unlesbar`, `hash_mismatch`, `datei_fehlt`, `lock_fehler`, … | nicht vorhanden | Zustand ist nicht sicher nutzbar |

`details.codes` ist die Liste der Serien-Ergebnisse. Ein einzelner blockierter Fall kann daher `status=blockiert` mit `codes=[3]` erzeugen, während ein transienter Lauf `status=transient` mit `codes=[2]` und `grund=null` hat.

`status_intraday.json` hat dieselbe Struktur und dieselben Statuswerte; bei `erfolg`, `transient` und `blockiert` steht in `details.modus` der Wert `intraday`. Bei Serienfehlern, z. B. N15/N16, ist `grund=null` und `details.codes=[3]`; der konkrete Grund (`bootstrap`, `daten_veraltet`) steht im Upload-Record und im Log. Typische Intraday-Fälle: I1–I4 (sowie I5, falls ausgeführt; `status=erfolg`), N15/N16 (`status=blockiert`, `grund=null`), F9 (`state_reparatur_erforderlich`/`state_fehlt`). Bei `intraday_uebersprungen` bleibt `status=erfolg`; der Skip-Grund `keine_kerzen`, `daten_veraltet` oder `tagesblock_bereits_erfolgreich` steht im Log.

### 8.3 Upload-Record in `state.json`

| Feld | Erwartung |
|---|---|
| `status` | `vorbereitet`, `wartend`, `erfolgreich`, `erfolgreich_degraded`, `blockiert` oder `quarantaene` |
| `grund` | Bei transient/blockiert der konkrete Grund, z. B. `netzwerk`, `server_500`, `server_429`, `import_belegt`, `auth`, `transport_deaktiviert`, `bootstrap`, `daten_veraltet`, `hash_mismatch`, `budget` |
| `versuche` | Pro Lauf höchstens `http_versuche`, insgesamt höchstens `6` |
| `http_status` | Bei Netzwerkfehlern `null`; sonst der tatsächliche HTTP-Status |
| `server_code` | Der Server- oder Klassifikationscode, z. B. `importiert`, `bereits_vorhanden`, `server_500`, `auth` |
| `request_id` | Über alle Retries desselben Uploads identisch |
| `staged_path` | `staging/...`, nach Tagesblock-Erfolg `sent/...`, bei Intraday-Erfolg `intraday/...`, nach Quarantäne `quarantine/...` |
| `letzte_kerze` | ISO-Zeitstempel der letzten Kerze; bei Fail-closed-Fällen unverändert |

Für Intraday-Records unter `state.json` → `intraday` gilt dieselbe Tabelle. `staged_path` ist im Erfolgsfall `intraday/<SYMBOL>_M15_<JJJJMMTT>.csv`; die Datei wird nicht nach `sent/` verschoben. Die zugehörigen Serienfelder in `serien` heissen `letzter_intraday_handelstag`, `letzte_intraday_kerze` und `letzte_intraday_server_sha256`.

### 8.4 Alarm-Record (`alarm.json` und `logs/alarms.jsonl`)

| Feld | Erwartung |
|---|---|
| `ts` | ISO-Zeitstempel in UTC |
| `grund` | `task_fehler`, `lauf_ausgeblieben`, `kein_erfolg`, `intraday_lauf_ausgeblieben`, `intraday_kein_erfolg` oder `konfiguration` |
| `text` | Meldungstext mit Status/Grund bzw. fehlender Datei; keine Token oder Secrets |
| `kanal.hinweis` | `false` bei `ORAKEL_ALARM_HINWEIS=0`; sonst Ergebnis des Balloon-Versuchs |
| `kanal.webhook` | `nicht_konfiguriert`, `gesendet`, `fehlgeschlagen` oder `ungueltige_url`; bei Webhook ggf. zusätzlich `kanal.http_status` |

## 9. Abbruchkriterien

Die Abnahme wird **sofort abgebrochen**, wenn einer der folgenden Punkte eintritt. Keine „schnelle Reparatur“ im Testzustand; zuerst Evidenz sichern und den Befund dokumentieren.

1. **Secret-Leak:** Token, Key-ID oder ein anderer geheimer Wert erscheint in der TOML, in `state.json`, `status.json`, `status_intraday.json`, `alarm.json`, `logs/`, einer Task-XML, einer Prozessliste, einem Screenshot oder der Chat-/Terminalausgabe.
2. **Task-Registrierung:** `-WhatIf` legt einen Task an; die reale Registrierung verwendet einen Namen ausserhalb von `$Namen` oder einen produktiven/fremden Task-Namen; ein bestehender Task wird überschrieben oder entfernt; die Task-XML enthält Token, `Authorization` oder `Bearer`; oder am Ende existiert noch einer der vier Abnahmenamen. Bei einem unerwarteten vorhandenen Task abbrechen und Befund sichern; **keine** fremden Tasks löschen.
3. **Fail-closed verletzt:** F1–F4, F7 und F9 erzeugen einen Stub-Request grösser als `0`, exportieren eine neue Datei, verschieben eine Datei oder verändern den Zustand trotz erwartetem Exit `5`. F5 und F6 erzeugen trotz erwartetem Exit `3` einen HTTP-Request oder eine MT5-Aktion.
4. **Falscher Server:** Es wurde versehentlich eine Produktionsinstanz kontaktiert oder der Server-Ledger enthält eine unerwartete Buchung. Abnahme-Server und Produktionsserver müssen eindeutig getrennt sein.
5. **Exit/Status-Mismatch:** Exit-Code, `status`, `grund`, `details.codes`, `status_intraday.json`, Upload-Record oder Alarm-Record weichen von der Tabelle ab.
6. **Retry-Verletzung:** Mehr als zwei Requests pro Lauf, mehr als sechs insgesamt, ein geänderter `request_id` innerhalb derselben Datei oder ein fehlender `Retry-After`-Abstand.
7. **Datenverlust:** Nach Erfolg fehlt die Datei unter `sent/` oder `intraday/`, der SHA-256 stimmt nicht, oder eine Staging-/Intraday-Datei wurde ohne Quarantäne-/Erfolgsstatus entfernt bzw. verändert.
8. **Falscher Datenblock:** Symbol, Zeitrahmen, Handelstag oder `bis`-Datum passen nicht zur MT5-Historie bzw. zum Server-Ledger.
9. **MT5-Grenze:** MT5 ist nicht angemeldet, das Symbol fehlt im Market Watch, der letzte Tagesblock ist unvollständig, die Zeitumrechnung weicht um mehr als eine Minute ab oder der Intraday-Wächter hat keinen frischen Tick.
10. **Scheduler:** `-WhatIf` liefert eine unerwartete lokale Zeit, eine andere Task-Aktion als der Python-Aufruf oder eine Task-XML mit Token; bei realer Registrierung weichen Task-Anzahl, Trigger, Einstellungen, Principal oder Aktionen ab; ein Task startet nicht, endet mit unerwartetem `LastTaskResult`, erzeugt den falschen Alarm, weckt entgegen `WakeToRun=false` oder `-Remove` entfernt nicht alle vier Abnahmetasks.
11. **Unbehandelte Ausnahme:** Traceback, unerwarteter Exit `1`, fehlende `status.json` bzw. `status_intraday.json` nach dem jeweiligen Lauf oder ein nicht klassifizierter HTTP-Status.
12. **Fremde Dateien:** Der Test hat Dateien ausserhalb von `%LOCALAPPDATA%\Orakel\Abnahme` verändert, insbesondere den produktiven State, `sent/`, `intraday/` oder fremde Tasks in der Aufgabenplanung.
13. **Intraday/Wächter:** In der Sitzung bleibt ein fehlender oder zu alter Intraday-Status ohne Alarm; ausserhalb der Sitzung, bei stale Tick oder im Schlaf entsteht ein Fehlalarm; ein frischer Fehlerstatus wird nicht sofort als `intraday_kein_erfolg` gemeldet; die 20-Sekunden-Nachholfrist bei `intraday_lauf_ausgeblieben` wird nicht abgewartet; ein belegter Lock oder `intraday_lauf_bereits_aktiv` unterdrückt den Ausbleiben-Alarm nicht; oder ein nicht prüfbarer Lock schaltet den Wächter stumm.

## 10. Evidenz und Abschluss

### 10.1 Während der Abnahme sichern

Den Transcript am besten **vor dem ersten Lauf** starten; der folgende Block ist die Vorlage. Er darf keine Token-Werte enthalten.

```powershell
Start-Transcript -Path (Join-Path $Basis "abnahme-transcript.txt")
# Abnahme ausführen; keine Token-Werte ausgeben.
Stop-Transcript
```

Pro Fall zusätzlich kopieren:

- `status.json`, `status_intraday.json` und `state.json` **vor und nach** dem Lauf,
- `logs/transport.jsonl`, `alarm.json` und `logs/alarms.jsonl`,
- Stub-Log mit Request-Zeitstempeln und `request_id`,
- die erzeugte CSV unter `sent/`, `intraday/` bzw. `quarantine/` und deren SHA-256,
- die Ausgabe des `-WhatIf`-Laufs sowie Registrierungsausgabe, `Get-ScheduledTask`-, `Export-ScheduledTask`- und `Get-ScheduledTaskInfo`-Ausgaben,
- bei S7 Task-Scheduler-Verlauf, Systemereignisprotokoll und `powercfg`-Ausgaben,
- das Ergebnis der Server-Ledger-Abfrage einschließlich der Intraday-Zeilen.

### 10.2 Evidenztabelle

| ID | Datum/Zeit | Exit | `status` | Upload-Record | Requests | Datei-SHA-256 | Ergebnis / Abweichung |
|---|---|---:|---|---|---:|---|---|
| Setup | | 0 | `erfolg` | — | 0 | — | |
| S1 | | 0 | — | — | 0 | — | 4 Tasks geplant, 0 registriert |
| S2 | | 0 | — | — | 0 | — | 4 Tasks real registriert |
| S3 | | 0 | — | — | 0 | — | Trigger, Einstellungen, Principal und Task-XML OK |
| S4 | | 0 | — | — | 0 | — | manuelle Starts, `LastTaskResult=0` |
| S5 | | 0 | — | — | 0 | — | `-NoIntraday`: 2 Tasks, Intraday fehlt |
| S6 | | 0 | — | — | 0 | — | alle 4 Abnahmetasks entfernt |
| S7 | | — | — | — | — | — | Wecktest: Tagesblock/Wächter weckt (ja/nein); Intraday/Wächter weckt nicht |
| A1 | | 0 | `erfolg` | `erfolgreich`, HTTP 200 | 1 | | |
| A2 | | 0 | `erfolg` | unverändert | 0 | | |
| A3 | | 3 | `blockiert` | `blockiert`, Servergrund | 1 | — | nur falls Abnahme-Server kontrollierten Fehler anbietet |
| I1 | | 0 | `erfolg` (intraday) | `erfolgreich`, HTTP 200 | 1 | | |
| I2 | | 0 | `erfolg` (intraday) | unverändert (`intraday_unveraendert`) | 0 | — | |
| I3 | | 0 | `erfolg` (intraday) | neuer SHA-256, HTTP 200 | 1 | | |
| I4 | | 0 | `erfolg` (intraday) | — (`intraday_uebersprungen`) | 0 | — | ausserhalb Sitzung, `keine_kerzen`/`daten_veraltet` |
| I5 | | 0 | `erfolg` (intraday) | — (`tagesblock_bereits_erfolgreich`) | 0 | — | nach Servermitternacht „nicht eingetreten“ (S4-Tagesblock = Vortag); sonst nur bei Tagesblock für denselben Handelstag ausführen |
| W1 | | 0 | `erfolg` (Fixture) | — | 0 | — | kein neuer Alarm |
| W2 | | 0 | — (Datei fehlt) | — | 0 | — | 1 neuer Alarm `intraday_lauf_ausgeblieben`, ca. 20 s |
| W3 | | 0 | `erfolg` (30 min alt) | — | 0 | — | 1 neuer Alarm `intraday_lauf_ausgeblieben`, ca. 20 s |
| W4 | | 0 | `transient` (frisch) | — | 0 | — | 1 neuer Alarm `intraday_kein_erfolg` |
| W5 | | 0 | — (Datei fehlt) | — | 0 | — | kein neuer Alarm bei `intraday_lauf_bereits_aktiv` |
| W6 | | 0 | — (Datei fehlt) | — | 0 | — | kein Alarm ausserhalb Sitzung bzw. ohne MT5 |
| W7 | | 0 | `transient` (Fixture) | — | 0 | — | 1 neuer Alarm `task_fehler` mit Intraday-Status |
| N1 | | 2 | `transient` | `wartend`, `netzwerk` | 0 | — | |
| N2 | | 2 | `transient` | `wartend`, `netzwerk` | 0 | — | |
| N3 | | 2 | `transient` | `wartend`, `netzwerk` | 2 | — | |
| N4 | | 2 | `transient` | `wartend`, `netzwerk` | 2 | — | |
| N5 | | 2 | `transient` | `wartend`, `server_500` | 2 | — | |
| N6 | | 2 | `transient` | `wartend`, `server_507` | 2 | — | |
| N7 | | 2 | `transient` | `wartend`, `server_429` | 2 | — | |
| N8 | | 2 | `transient` | `wartend`, `import_belegt` | 2 | — | |
| N9 | | 3 | `blockiert` | `blockiert`, `auth` | 1 | — | |
| N10 | | 3 | `blockiert` | `blockiert`, `transport_deaktiviert` | 1 | — | |
| N11 | | 3 | `blockiert` | `quarantaene`, `hash_mismatch` | 1 | — | |
| N12 | | 0 | `erfolg` | `erfolgreich` | 1 | | |
| N13 | | 0 | `erfolg` | `erfolgreich_degraded` | 1 | | |
| N14 | | 0 | `erfolg` | `erfolgreich`, `bereits_vorhanden` | 1 | | |
| N15 | | 3 | `blockiert` | `blockiert`, `bootstrap` | 1 | — | Intraday, Stub |
| N16 | | 3 | `blockiert` | `blockiert`, `daten_veraltet` | 1 | — | Intraday, Stub |
| F1–F4, F7 | | 5 | `state_reparatur_erforderlich` | — | 0 | — | |
| F9 | | 5 | `state_reparatur_erforderlich` (intraday) | — | 0 | — | Intraday-Datei bleibt unverändert |
| F5 | | 3 | — (nur `--check-config`) | — | 0 | — | |
| F6 | | 3 | `blockiert` | — | 0 | — | |
| F8 | | 4 | `mt5_nicht_verfuegbar` | — | 0 | — | |

### 10.3 Abschlussregel

```powershell
$Namen = @($TaskName, "$TaskName Wächter", $IntradayTaskName, $IntradayWatchdogTaskName)
foreach ($name in $Namen) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        throw "ABBRUCH: Abnahmetask '$name' existiert noch."
    }
}
if ((Get-Variable tokenUserGesetzt -ErrorAction SilentlyContinue) -and $tokenUserGesetzt) {
    [Environment]::SetEnvironmentVariable("ORAKEL_TRANSPORT_TOKEN", $null, "User")
    Remove-Item Env:\ORAKEL_TRANSPORT_TOKEN -ErrorAction SilentlyContinue
    "Temporäre Benutzerumgebungsvariable ORAKEL_TRANSPORT_TOKEN entfernt."
}
"Keine Abnahmetasks registriert."
```

Die Abnahme gilt nur als bestanden, wenn:

- alle Zeilen der Evidenztabelle mit den erwarteten Werten gefüllt sind,
- kein Abbruchkriterium aus Abschnitt 9 ausgelöst wurde,
- alle vier Abnahmetasks nachweislich **nicht mehr** existieren und keine produktiven/fremden Tasks verändert wurden; eine während der Abnahme gesetzte Benutzerumgebungsvariable wurde entfernt,
- der Server-Ledger den erwarteten A1-Eintrag enthält (neu oder `bereits_vorhanden`), A2 keine zweite Buchung erzeugt hat, I1 die erwartete Intraday-Zeile neu anlegt oder als `bereits_vorhanden` bestätigt, I2 keine neue Zeile erzeugt und I3 den neuen SHA-256 als weitere Zeile bucht oder als `bereits_vorhanden` bestätigt,
- die reale Strecke A1/A2 sowie die Intraday-Fälle I1 und I3 auf der freigegebenen Abnahme-Serverinstanz erfolgreich waren, N15/N16 bestanden sind und I5 entweder bestanden (nur mit echtem Tagesblock für denselben Handelstag) oder als „nicht eingetreten“ dokumentiert ist; im Abnahmefenster nach Servermitternacht ist I5 ausschliesslich als „nicht eingetreten“ zu dokumentieren, weil der S4-Tagesblock den Vortag bucht,
- die reale Scheduler-Abnahme S2–S6 einschließlich Registrierung, Prüfung, manuellen Starts, `-NoIntraday` und vollständiger Entfernung bestanden ist,
- der Schlaf-/Aufwachtest S7 durchgeführt und bestanden wurde; kann die Hardware nicht aufwecken, bleibt die Abnahme mit dokumentierter Hardwareeinschränkung offen und gilt nicht als bestanden,
- die Wächterfälle W1–W7 bestanden sind.

Nicht bestanden ist die Abnahme insbesondere dann, wenn nur die automatisierte CI oder die automatisierten Tests grün sind, aber kein realer MT5-Export, kein echter Upload auf der Abnahme-Serverinstanz, kein realer Task-Start oder keine reale Wächterprüfung stattfand. Die automatisierte CI kann die Windows-/MT5-Hardwareabnahme nicht ersetzen.

### 10.4 Ergebnisprotokoll

Nach dem Lauf ausfüllen und zusammen mit Transcript und Evidenzdateien ablegen. Leere Felder gelten als **offen**, nicht als bestanden.

| Feld | Eintrag |
|---|---|
| Umgebung | Windows-Build, MT5-Build, Broker und Server, Symbol inkl. Suffix, Zeitrahmen, Abnahme-Server (nur Host, ohne Token), Datum und Prüfer |
| A1 — Erstlauf | Datum/Zeit, Exit, `status`, `http_status`, `server_code`, Ledger-Buchung (neu oder `bereits_vorhanden`), Datei-SHA-256 |
| A2 — Wiederholung | Datum/Zeit, Exit, Upload-Anzahl vor/nach, Server-Ledger unverändert (ja/nein) |
| A3 — Kontrollierter Serverfehler | Falls getestet: Serverbedingung, Exit, `status`, `grund`, Upload-Record, Ledger unverändert (ja/nein); sonst „nicht angeboten“ |
| I — Intraday | Bestandene IDs aus I1–I4 sowie N15/N16; je Fall Datum/Zeit, Exit, Intraday-Record, Datei-SHA-256, Ledger-Zeilen vor/nach; Skip-Grund bei I4 sowie bei ausgeführtem I5; bei I5 bestanden oder „nicht eingetreten“ mit Tagesblock-Handelstag aus S4-Evidenz (`S4/ergebnis.json` → `state_uploads`) und Intraday-Server-Handelstag aus der I5-Vorprüfung |
| W — Intraday-Wächter | Bestandene IDs aus W1–W7; je Fall Datum/Zeit, Sitzungszustand, Alarmanzahl vor/nach, `grund` und `text` des Alarms; Nachweis der ca. 20-Sekunden-Nachholfrist bei W2/W3; W6-Zeitpunkt ausserhalb der Sitzung |
| S — Task Scheduler | S1–S6: bestanden ja/nein; registrierte Namen, Trigger/Settings-Prüfung, Task-XML ohne Token, manuelle Starts mit `LastTaskResult`, `-NoIntraday`-Ergebnis, vollständige Entfernung; Benutzerumgebungsvariable gesetzt/entfernt (ja/nein) |
| S7 — Schlaf/Aufwachen | Voraussetzungen (`powercfg`), Wecktest A (Wecken ja/nein, Task gelaufen ja/nein), Test B (kein Wake durch Intraday/Wächter, kein Nachholen des Wächters), Evidenzpfade und offene Hardwareeinschränkung |
| N — Netzwerkfälle | Bestandene IDs aus N1–N16; je Abweichung die ID und der beobachtete Wert |
| F — Fail-closed | Bestandene IDs aus F1–F9; je Abweichung die ID und der beobachtete Wert |
| Abweichungen | Befund, betroffene ID, Evidenzpfad und ob ein Abbruchkriterium aus Abschnitt 9 ausgelöst wurde; „keine“ ohne Befund |

Das Gesamtergebnis ergibt sich aus Abschnitt 10.3.

## 11. Automatisiert geprüft vs. manuell offen

**Bereits automatisiert geprüft (PR #302, gemergt als `6917377`):** 797 Tests gesamt, 29 fokussierte Transport-/State-Tests, Ruff auf den geänderten Python-Dateien, Doku-Prüfung und `git diff --check`; CI auf dem finalen PR-Head `8991480` mit **25/25 erfolgreichen Check-Runs** (0 übersprungen, 0 Fehler).

**Ergänzung Intraday-Strecke, Intraday-Wächter und Scheduler (PR #441):** 108 fokussierte Transport-Tests (Client, Zustand, Betrieb, Scheduler, Alarm/Wächter) wurden lokal bestanden; dazu Ruff auf den Transportdateien, `scripts/pruefe_doku.py` und `git diff --check`. Die automatisierten Tests decken u. a. die Intraday-Fälle mit Fixtures, die Wächterlogik mit Lock/Sitzung/Nachholfrist, die Scheduler-Definition und die Task-Konfiguration ab. Die CI-Prüfungen des PR #441 sind im Pull Request zu prüfen; sie ersetzen keine Hardwareabnahme.

Die Windows-Hardwareabnahme auf HPGIANLUCA am 22.12.2026 ist im [Ergebnisbericht](ABNAHME-PR-302-ERGEBNIS.md) mit bestandenen und offenen Fällen dokumentiert; die Abnahme ist wegen fehlender Abnahme-Serverinstanz und zeit-/hardwarebedingt offener Fälle noch nicht vollständig bestanden.

**Diese Checkliste muss noch manuell auf echter Windows-/MT5-Hardware durchgeführt werden.** Der reale Broker-Export, die lokale MT5-Installation, der echte Abnahme-Server, die reale Task-Scheduler-Registrierung und der Schlaf-/Aufwachtest sind nicht durch die CI abgedeckt. Ein produktiver Scheduled Task wird weder angelegt noch verändert; die vier Abnahmetasks werden in Abschnitt 5 real registriert, geprüft und am Ende wieder entfernt. Ein nicht durchgeführter oder als Hardwareeinschränkung offener Test (insbesondere S7) gilt als offen, nicht als bestanden.
