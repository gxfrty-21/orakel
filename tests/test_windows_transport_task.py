"""Statische Prüfung der Scheduler-Registrierung (ohne echte Task-Anlage)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_task_hat_haupt_und_fruehschluss_trigger_und_zwei_begrenzte_restarts():
    text = (ROOT / "scripts" / "windows_transport_task.ps1").read_text(encoding="utf-8")

    assert text.count("New-ScheduledTaskTrigger -Daily") == 2
    assert ("New-ScheduledTaskTrigger -Once -At $intradayLokalStart "
            "-RepetitionInterval (New-TimeSpan -Minutes $IntradayIntervalMinutes)") in text
    assert ("$intradayWatchdogTrigger = New-ScheduledTaskTrigger -Once -At $intradayWatchdogLokalStart "
            "-RepetitionInterval (New-TimeSpan -Minutes $IntradayIntervalMinutes)") in text
    assert text.count("New-ScheduledTaskTrigger -Once") == 2
    assert "-RepetitionDuration (New-TimeSpan" not in text
    assert "-StartWhenAvailable" in text
    assert text.count("-StartWhenAvailable") == 2  # Tagesblock und Intraday; Intraday-Wächter bewusst nicht
    assert "-WakeToRun" in text
    assert text.count("-WakeToRun") == 1  # nur der Tagesblock-Task weckt den Rechner
    assert "-MultipleInstances IgnoreNew" in text
    assert "-ExecutionTimeLimit (New-TimeSpan -Minutes 15)" in text
    assert "-ExecutionTimeLimit (New-TimeSpan -Minutes 10)" in text
    assert "-RestartCount 2" in text
    assert "-RestartInterval (New-TimeSpan -Minutes 30)" in text
    assert "-RestartInterval (New-TimeSpan -Minutes 5)" in text
    assert "-AllowStartIfOnBatteries" in text
    assert "-DontStopIfGoingOnBatteries" in text
    assert '[string[]]$EarlyUploadStarts = @("13:15", "17:15", "23:15")' in text
    assert "foreach ($start in $EarlyUploadStarts)" in text
    assert "-ne $UploadStart" in text
    assert "-notcontains $start" in text
    assert "$trigger = @()" in text
    assert "$trigger += New-ScheduledTaskTrigger -Daily -At $lokalZeiten[$i]" in text
    assert '[string]$IntradayStart = "00:05"' in text
    assert "[int]$IntradayIntervalMinutes = 15" in text
    assert '[string]$IntradayWatchdogTaskName = ""' in text
    assert "[int]$IntradayWatchdogOffsetMinutes = -1" in text
    assert "$IntradayWatchdogOffsetMinutes = [Math]::Min(7, $IntradayIntervalMinutes - 1)" in text
    assert ("if (-not $NoIntraday -and $IntradayWatchdogOffsetMinutes -ge "
            "$IntradayIntervalMinutes)") in text
    assert "[switch]$NoIntraday" in text


def test_task_skripte_sind_fuer_windows_powershell_utf8_mit_bom():
    for name in ("windows_transport_task.ps1", "windows_transport_run.ps1"):
        roh = (ROOT / "scripts" / name).read_bytes()
        assert roh.startswith(b"\xef\xbb\xbf"), name
    text = (ROOT / "scripts" / "windows_transport_task.ps1").read_bytes().decode("utf-8-sig")
    assert '$WatchdogTaskName = "$TaskName Wächter"' in text


def test_task_nutzt_runner_und_registriert_waechter_und_intraday():
    text = (ROOT / "scripts" / "windows_transport_task.ps1").read_text(encoding="utf-8")

    assert "windows_transport_run.ps1" in text
    assert "transport_alarm.py" in text
    assert '-File `"$Runner`"' in text
    assert "--watchdog --erwartet-serverzeit" in text
    assert "$watchdogTrigger = @()" in text
    assert ("$watchdogTrigger += New-ScheduledTaskTrigger -Daily -At $watchdogLokalZeiten[$i]"
            in text)
    assert "$watchdogServer = Get-ServerZeitPlus -Start $zeit -Minuten $WatchdogDelayMinutes" in text
    assert "$watchdogServerZeiten += $watchdogServer" in text
    assert "$($zeiten -join ',')" in text
    assert "Register-ScheduledTask `" in text
    assert "-TaskName $WatchdogTaskName `" in text
    assert "-TaskName $IntradayTaskName `" in text
    assert "$intradayAction" in text
    assert '-Intraday"' in text
    assert "$intradaySettings" in text
    assert ("$intradayWatchdogServerStart = Get-ServerZeitPlus -Start $IntradayStart "
            "-Minuten $IntradayWatchdogOffsetMinutes") in text
    assert ("--intraday-watchdog --intraday-intervall-minuten $IntradayIntervalMinutes"
            in text)
    assert "$intradayWatchdogAction" in text
    assert "$intradayWatchdogTrigger" in text
    assert "$intradayWatchdogSettings" in text
    assert "-TaskName $IntradayWatchdogTaskName `" in text
    assert ("foreach ($name in @($TaskName, $WatchdogTaskName, $IntradayTaskName, "
            "$IntradayWatchdogTaskName))" in text)
    assert "$NoIntraday" in text
    assert "Get-ServerZeitPlus" in text


def test_task_startet_keinen_systemdienst_und_uebergibt_kein_secret():
    text = (ROOT / "scripts" / "windows_transport_task.ps1").read_text(encoding="utf-8")
    runner = (ROOT / "scripts" / "windows_transport_run.ps1").read_text(encoding="utf-8")
    alarm = (ROOT / "scripts" / "transport_alarm.py").read_text(encoding="utf-8")
    nachholung = (ROOT / "scripts" / "transport_nachholung.py").read_text(encoding="utf-8")

    assert "-LogonType Interactive" in text
    assert "-RunLevel Limited" in text
    assert "SYSTEM" in text
    for inhalt in (text, runner, alarm, nachholung):
        assert "ORAKEL_TRANSPORT_TOKEN" not in inhalt
        assert "Authorization" not in inhalt


def test_runner_gibt_exit_code_weiter_und_startet_alarm():
    text = (ROOT / "scripts" / "windows_transport_run.ps1").read_text(encoding="utf-8")

    assert "[switch]$Intraday" in text
    assert "--once" in text
    assert "--once --intraday" in text
    assert "--exit-code $Code" in text
    assert "--exit-code $Code --intraday" in text
    assert "exit $Code" in text
    assert "$LASTEXITCODE" in text
