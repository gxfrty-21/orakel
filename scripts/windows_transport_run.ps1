<#
.SYNOPSIS
Startet den Windows-Transportclient einmal und meldet Fehler über den Alarmkanal.

.DESCRIPTION
Der Task führt dieses Skript aus, damit jeder Exit-Code ungleich 0 einen Alarm
auslöst. Der ursprüngliche Exit-Code bleibt das Ergebnis des Tasks. Der Token
wird weder übergeben noch protokolliert.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Config,
    [string]$Python = "python.exe"
)

$ErrorActionPreference = "Continue"
$Client = Join-Path $PSScriptRoot "transport_client.py"
$Alarm = Join-Path $PSScriptRoot "transport_alarm.py"

& $Python $Client --config $Config --once
if ($null -eq $LASTEXITCODE) {
    $Code = 1
} else {
    $Code = [int]$LASTEXITCODE
}

& $Python $Alarm --config $Config --exit-code $Code
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Alarmmelder endete mit Exit-Code $LASTEXITCODE."
}

exit $Code
