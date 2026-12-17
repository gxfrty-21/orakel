<#
.SYNOPSIS
Registriert den täglichen Orakel-Transporttask für ein angemeldetes Windows-Konto.

.DESCRIPTION
Der Task startet den Client täglich zur Haupt-Uploadzeit und zu den Frühschluss-
Uploadzeiten. Er läuft nur bei angemeldetem Benutzer, hat ein Ausführungslimit
von 15 Minuten und höchstens zwei native Neustarts im Abstand von 30 Minuten.
Der Token wird nicht als Argument oder in der Task-XML gespeichert; er kommt aus
der Benutzerumgebungsvariable des Kontos.

.PARAMETER Config
TOML-Konfiguration des Clients.

.PARAMETER ServerZeitzone
IANA-Zone der im Client konfigurierten Serverzeit, z. B. Europe/Athens.

.PARAMETER UploadStart
Server-Wandzeit des täglichen Hauptlaufs, Standard 00:15.

.PARAMETER EarlyUploadStarts
Server-Wandzeiten zusätzlicher täglicher Frühschluss-Läufe, Standard 13:15, 17:15 und 23:15.

.PARAMETER WatchdogDelayMinutes
Abstand in Minuten nach dem Hauptlauf, zu dem der Wächtertask prüft.

.PARAMETER Remove
Entfernt beide Tasks, statt sie anzulegen.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$Config = (Join-Path $env:LOCALAPPDATA "Orakel\Transport\transport.toml"),
    [string]$Python = "python.exe",
    [string]$TaskName = "Orakel Transport",
    [string]$WatchdogTaskName = "",
    [string]$ServerZeitzone = "Europe/Athens",
    [string]$UploadStart = "00:15",
    [string[]]$EarlyUploadStarts = @("13:15", "17:15", "23:15"),
    [int]$WatchdogDelayMinutes = 60,
    [switch]$Remove
)

$ErrorActionPreference = "Stop"
$Client = Join-Path $PSScriptRoot "transport_client.py"
$Alarm = Join-Path $PSScriptRoot "transport_alarm.py"
$Runner = Join-Path $PSScriptRoot "windows_transport_run.ps1"
$Root = Split-Path -Parent $PSScriptRoot
if (-not $WatchdogTaskName) {
    $WatchdogTaskName = "$TaskName Wächter"
}

function Resolve-ServerZeitzone {
    param([string]$Zone)

    try {
        return [TimeZoneInfo]::FindSystemTimeZoneById($Zone)
    } catch [System.TimeZoneNotFoundException] {
        # Windows PowerShell 5.1 kennt oft nur Windows-IDs. Die häufigsten
        # IANA-Zonen der Betriebsdoku werden hier eindeutig übersetzt.
        $iana = @{
            "Europe/Athens" = "GTB Standard Time"
            "Europe/Berlin" = "W. Europe Standard Time"
            "Europe/Zurich" = "W. Europe Standard Time"
            "Europe/Vienna" = "W. Europe Standard Time"
            "UTC" = "UTC"
        }
        if (-not $iana.ContainsKey($Zone)) {
            throw "Zeitzone '$Zone' ist unter Windows PowerShell nicht bekannt. Bitte eine Windows-Zeitzonen-ID oder eine der dokumentierten IANA-Zonen verwenden."
        }
        return [TimeZoneInfo]::FindSystemTimeZoneById($iana[$Zone])
    }
}

function Get-LokaleStartzeit {
    param([string]$Zone, [string]$Start)

    if ($Start -notmatch '^([01]\d|2[0-3]):([0-5]\d)$') {
        throw "Startzeit muss HH:MM sein, z. B. 00:15."
    }
    $teile = $Start.Split(':')
    $versatz = New-TimeSpan -Hours ([int]$teile[0]) -Minutes ([int]$teile[1])
    $tz = Resolve-ServerZeitzone -Zone $Zone
    $serverJetzt = [TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, $tz)
    $serverTag = $serverJetzt.Date
    if ($serverJetzt.TimeOfDay -ge $versatz) {
        $serverTag = $serverTag.AddDays(1)
    }
    $serverWand = [DateTime]::SpecifyKind($serverTag.Add($versatz), [DateTimeKind]::Unspecified)
    $utc = [TimeZoneInfo]::ConvertTimeToUtc($serverWand, $tz)
    return [TimeZoneInfo]::ConvertTimeFromUtc($utc, [TimeZoneInfo]::Local)
}

function Get-ServerZeitPlus {
    param([string]$Start, [int]$Minuten)

    if ($Start -notmatch '^([01]\d|2[0-3]):([0-5]\d)$') {
        throw "Startzeit muss HH:MM sein, z. B. 00:15."
    }
    $teile = $Start.Split(':')
    $gesamt = (([int]$teile[0] * 60 + [int]$teile[1] + $Minuten) % 1440 + 1440) % 1440
    return ("{0:D2}:{1:D2}" -f [int][Math]::Floor($gesamt / 60), ($gesamt % 60))
}

if ($Remove) {
    foreach ($name in @($TaskName, $WatchdogTaskName)) {
        if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
            if ($PSCmdlet.ShouldProcess($name, "Task entfernen")) {
                Unregister-ScheduledTask -TaskName $name -Confirm:$false
                Write-Output "Task '$name' entfernt."
            }
        } else {
            Write-Output "Task '$name' existiert nicht."
        }
    }
    return
}

if ($env:USERNAME -ieq "SYSTEM" -or $env:USERNAME -ieq "LocalSystem") {
    throw "Der Transporttask darf nicht als SYSTEM laufen; MT5 braucht den angemeldeten Desktop."
}
if (-not (Test-Path -LiteralPath $Config -PathType Leaf)) {
    throw "Konfiguration fehlt: $Config"
}
if (-not (Test-Path -LiteralPath $Client -PathType Leaf)) {
    throw "Client fehlt: $Client"
}
if (-not (Test-Path -LiteralPath $Alarm -PathType Leaf)) {
    throw "Alarmmelder fehlt: $Alarm"
}
if (-not (Test-Path -LiteralPath $Runner -PathType Leaf)) {
    throw "Runner fehlt: $Runner"
}
if (-not (Get-Command $Python -ErrorAction SilentlyContinue)) {
    throw "Python nicht gefunden: $Python"
}
$PythonExe = (Get-Command $Python).Source
$PowerShellExe = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"

$check = & $Python $Client --config $Config --check-config
if ($LASTEXITCODE -ne 0) {
    throw "Konfiguration ungültig: $check"
}

$zeiten = @($UploadStart)
foreach ($start in $EarlyUploadStarts) {
    if ($start -and ($start -ne $UploadStart) -and ($zeiten -notcontains $start)) {
        $zeiten += $start
    }
}
$lokalZeiten = @()
foreach ($zeit in $zeiten) {
    $lokalZeiten += Get-LokaleStartzeit -Zone $ServerZeitzone -Start $zeit
}
$argumente = "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Runner`" -Config `"$Config`" -Python `"$PythonExe`""
$action = New-ScheduledTaskAction -Execute $PowerShellExe -Argument $argumente -WorkingDirectory $Root
$trigger = @()
for ($i = 0; $i -lt $zeiten.Count; $i++) {
    $trigger += New-ScheduledTaskTrigger -Daily -At $lokalZeiten[$i]
}
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -WakeToRun `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 15) `
    -RestartCount 2 `
    -RestartInterval (New-TimeSpan -Minutes 30) `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive -RunLevel Limited
$watchdogServerZeiten = @()
$watchdogLokalZeiten = @()
foreach ($zeit in $zeiten) {
    $watchdogServer = Get-ServerZeitPlus -Start $zeit -Minuten $WatchdogDelayMinutes
    $watchdogServerZeiten += $watchdogServer
    $watchdogLokalZeiten += Get-LokaleStartzeit -Zone $ServerZeitzone -Start $watchdogServer
}
$watchdogArgumente = "`"$Alarm`" --config `"$Config`" --watchdog --erwartet-serverzeit `"$($zeiten -join ',')`""
$watchdogAction = New-ScheduledTaskAction -Execute $PythonExe -Argument $watchdogArgumente -WorkingDirectory $Root
$watchdogTrigger = @()
for ($i = 0; $i -lt $watchdogLokalZeiten.Count; $i++) {
    $watchdogTrigger += New-ScheduledTaskTrigger -Daily -At $watchdogLokalZeiten[$i]
}

Write-Output ("Geplant: {0} Serverzeit = {1} lokale Zeit; nur bei angemeldetem Benutzer {2}\{3}." `
    -f $UploadStart, $lokalZeiten[0].ToString("yyyy-MM-dd HH:mm"), $env:USERDOMAIN, $env:USERNAME)
for ($i = 1; $i -lt $zeiten.Count; $i++) {
    Write-Output ("Frühschluss-Lauf: {0} Serverzeit = {1} lokale Zeit." `
        -f $zeiten[$i], $lokalZeiten[$i].ToString("yyyy-MM-dd HH:mm"))
}
for ($i = 0; $i -lt $watchdogServerZeiten.Count; $i++) {
    Write-Output ("Wächter: {0} Serverzeit = {1} lokale Zeit." `
        -f $watchdogServerZeiten[$i], $watchdogLokalZeiten[$i].ToString("yyyy-MM-dd HH:mm"))
}

if ($PSCmdlet.ShouldProcess($TaskName, "täglichen Transporttask registrieren")) {
    Register-ScheduledTask `
        -TaskName $TaskName `
        -Action $action `
        -Trigger $trigger `
        -Settings $settings `
        -Principal $principal `
        -Description "Orakel: abgeschlossene MT5-Tagesblöcke zu den geplanten Zeiten hochladen; kein Bootstrap, keine Broker-Order." `
        -Force | Out-Null
    Register-ScheduledTask `
        -TaskName $WatchdogTaskName `
        -Action $watchdogAction `
        -Trigger $watchdogTrigger `
        -Settings $settings `
        -Principal $principal `
        -Description "Orakel: prüft, ob der erwartete Transportlauf einen Erfolg geschrieben hat." `
        -Force | Out-Null
    $task = Get-ScheduledTask -TaskName $TaskName
    $info = Get-ScheduledTaskInfo -TaskName $TaskName
    Write-Output "Task '$TaskName' registriert; Status: $($task.State); letzter Lauf: $($info.LastRunTime)."
    $watchdogTask = Get-ScheduledTask -TaskName $WatchdogTaskName
    Write-Output "Task '$WatchdogTaskName' registriert; Status: $($watchdogTask.State)."
}