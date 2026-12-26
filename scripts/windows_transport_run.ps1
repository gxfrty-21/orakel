<#
.SYNOPSIS
Startet den Windows-Transportclient einmal und meldet Fehler über den Alarmkanal.

.DESCRIPTION
Der Task führt dieses Skript aus, damit jeder Exit-Code ungleich 0 einen Alarm
auslöst. Ohne -Intraday läuft der Tagesblockmodus (--once) mit status.json;
mit -Intraday der M15-Intradaymodus (--once --intraday) mit
status_intraday.json. Der ursprüngliche Exit-Code bleibt das Ergebnis des Tasks.
Der Token wird weder übergeben noch protokolliert.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Config,
    [string]$Python = "python.exe",
    [switch]$Intraday
)

$ErrorActionPreference = "Continue"
$Client = Join-Path $PSScriptRoot "transport_client.py"
$Alarm = Join-Path $PSScriptRoot "transport_alarm.py"

if ($Intraday) {
    & $Python $Client --config $Config --once --intraday
} else {
    & $Python $Client --config $Config --once
}
if ($null -eq $LASTEXITCODE) {
    $Code = 1
} else {
    $Code = [int]$LASTEXITCODE
}

if ($Intraday) {
    & $Python $Alarm --config $Config --exit-code $Code --intraday
} else {
    & $Python $Alarm --config $Config --exit-code $Code
}
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Alarmmelder endete mit Exit-Code $LASTEXITCODE."
}

exit $Code
