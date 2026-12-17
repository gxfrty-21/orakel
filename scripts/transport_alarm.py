#!/usr/bin/env python3
"""Fehleralarm und Wächter für den Windows-Transport.

Der Alarm schreibt immer einen lokalen Datensatz, zeigt auf Windows einen
Hinweis und sendet optional einen Webhook. Die Webhook-URL kommt nur aus der
Umgebungsvariable ``ORAKEL_ALARM_WEBHOOK_URL`` und wird nie in Dateien oder
Logs geschrieben. Der Transport-Token wird nicht gelesen.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transport_client as client  # noqa: E402

WEBHOOK_ENV = "ORAKEL_ALARM_WEBHOOK_URL"
HINWEIS_ENV = "ORAKEL_ALARM_HINWEIS"


def _zone(cfg: client.ClientKonfiguration):
    if cfg.export.server_zeitzone:
        return ZoneInfo(cfg.export.server_zeitzone)
    if cfg.export.server_versatz_stunden is not None:
        return timezone(timedelta(hours=cfg.export.server_versatz_stunden))
    raise ValueError("Serverzeitzone fehlt in der Konfiguration.")


def _status_lesen(cfg: client.ClientKonfiguration) -> dict[str, Any] | None:
    pfad = cfg.state.pfad / "status.json"
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return daten if isinstance(daten, dict) else None


def _standard_hinweis(text: str) -> bool:
    """Zeigt auf Windows einen Balloon-Hinweis; sonst oder auf Wunsch aus."""
    if os.name != "nt" or os.environ.get(HINWEIS_ENV, "1").strip() == "0":
        return False
    skript = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Warning; "
        "$n.BalloonTipTitle = 'Orakel Transport'; "
        "$n.BalloonTipText = $env:ORAKEL_ALARM_TEXT; "
        "$n.Visible = $true; "
        "$n.ShowBalloonTip(10000); "
        "Start-Sleep -Seconds 6; "
        "$n.Dispose()"
    )
    umgebung = os.environ.copy()
    umgebung["ORAKEL_ALARM_TEXT"] = str(text)[:500]
    systemroot = os.environ.get("SystemRoot", r"C:\Windows")
    powershell = Path(systemroot) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    try:
        ergebnis = subprocess.run(  # noqa: S603 - fester Programm- und Argumentpfad
            [str(powershell), "-NoProfile", "-NonInteractive", "-WindowStyle",
             "Hidden", "-Command", skript],
            env=umgebung, capture_output=True, timeout=15, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return ergebnis.returncode == 0


def _webhook_ziel(url: str) -> str | None:
    geparst = urlparse(url)
    if geparst.scheme not in {"https", "http"} or not geparst.netloc:
        return None
    if geparst.username is not None or geparst.password is not None:
        return None
    if geparst.scheme == "http" and geparst.hostname not in {"127.0.0.1", "::1"}:
        return None
    return url


def _sende_webhook(url: str, nachricht: dict[str, Any],
                   sender: Any = None) -> tuple[str, int | None]:
    ziel = _webhook_ziel(url)
    if ziel is None:
        return "ungueltige_url", None
    koerper = json.dumps({
        "text": nachricht["text"],
        "content": nachricht["text"],
        "grund": nachricht["grund"],
        "ts": nachricht["ts"],
        "quelle": "orakel-transport",
    }, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Content-Length": str(len(koerper)),
    }
    try:
        antwort = (sender or client.HttpSender()).send(ziel, koerper, headers, 10.0)
    except client.NetzwerkFehler:
        return "fehlgeschlagen", None
    if 200 <= antwort.status < 300:
        return "gesendet", antwort.status
    return "fehlgeschlagen", antwort.status


def _schreibe_alarm(cfg: client.ClientKonfiguration, eintrag: dict[str, Any]) -> None:
    root = cfg.state.pfad
    try:
        logs = root / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        with (logs / "alarms.jsonl").open("a", encoding="utf-8") as datei:
            datei.write(json.dumps(eintrag, ensure_ascii=False, sort_keys=True) + "\n")
        tmp = root / "alarm.json.tmp"
        tmp.write_text(
            json.dumps(eintrag, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, root / "alarm.json")
    except OSError as exc:
        print(f"WARNUNG Alarm konnte nicht gespeichert werden: {exc}", file=sys.stderr)


def alarm_senden(cfg: client.ClientKonfiguration, grund: str, text: str, *,
                 jetzt: datetime | None = None,
                 hinweis: Callable[[str], Any] | None = None,
                 sender: Any = None) -> dict[str, Any]:
    zeit = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    eintrag: dict[str, Any] = {
        "ts": zeit.isoformat(),
        "grund": grund,
        "text": text,
        "kanal": {"hinweis": False, "webhook": "nicht_konfiguriert"},
    }
    notifier = _standard_hinweis if hinweis is None else hinweis
    try:
        eintrag["kanal"]["hinweis"] = bool(notifier(text))
    except OSError:
        eintrag["kanal"]["hinweis"] = False
    webhook = os.environ.get(WEBHOOK_ENV, "").strip()
    if webhook:
        status, http_status = _sende_webhook(webhook, eintrag, sender)
        eintrag["kanal"]["webhook"] = status
        if http_status is not None:
            eintrag["kanal"]["http_status"] = http_status
    _schreibe_alarm(cfg, eintrag)
    return eintrag


def letzte_erwartete_zeit(cfg: client.ClientKonfiguration, server_zeit: str,
                          jetzt: datetime) -> datetime:
    try:
        wandzeit = time.fromisoformat(server_zeit)
    except ValueError as exc:
        raise ValueError("erwartet-serverzeit muss HH:MM sein.") from exc
    if wandzeit.tzinfo is not None:
        raise ValueError("erwartet-serverzeit muss HH:MM ohne Zeitzone sein.")
    zone = _zone(cfg)
    lokal = jetzt.astimezone(zone)
    kandidat = datetime.combine(lokal.date(), wandzeit, tzinfo=zone)
    if kandidat > lokal:
        kandidat = datetime.combine(lokal.date() - timedelta(days=1), wandzeit, tzinfo=zone)
    return kandidat.astimezone(timezone.utc)


def watchdog(cfg: client.ClientKonfiguration, erwartet_serverzeit: str = "00:15", *,
             jetzt: datetime | None = None,
             hinweis: Callable[[str], Any] | None = None,
             sender: Any = None) -> dict[str, Any] | None:
    jetzt = jetzt or datetime.now(timezone.utc)
    erwartet = letzte_erwartete_zeit(cfg, erwartet_serverzeit, jetzt)
    status = _status_lesen(cfg)
    if status is None:
        return alarm_senden(
            cfg, "lauf_ausgeblieben",
            f"Erwarteter Lauf um {erwartet_serverzeit} Serverzeit hat keine status.json geschrieben.",
            jetzt=jetzt, hinweis=hinweis, sender=sender,
        )
    roh = status.get("aktualisiert")
    try:
        aktualisiert = datetime.fromisoformat(str(roh))
    except ValueError:
        aktualisiert = None
    if aktualisiert is not None and aktualisiert.tzinfo is None:
        aktualisiert = aktualisiert.replace(tzinfo=timezone.utc)
    if aktualisiert is None or aktualisiert < erwartet:
        return alarm_senden(
            cfg, "lauf_ausgeblieben",
            f"Erwarteter Lauf um {erwartet_serverzeit} Serverzeit hat keinen neuen Status geschrieben.",
            jetzt=jetzt, hinweis=hinweis, sender=sender,
        )
    if status.get("status") != "erfolg":
        return alarm_senden(
            cfg, "kein_erfolg",
            f"Letzter Transportlauf nicht erfolgreich: Status {status.get('status') or 'unbekannt'}, "
            f"Grund {status.get('grund') or '-'}.",
            jetzt=jetzt, hinweis=hinweis, sender=sender,
        )
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Pfad zur TOML-Konfiguration")
    auswahl = parser.add_mutually_exclusive_group(required=True)
    auswahl.add_argument("--exit-code", type=int, metavar="CODE",
                         help="Exit-Code des soeben gelaufenen Transportclients")
    auswahl.add_argument("--watchdog", action="store_true",
                         help="prüft, ob der erwartete Lauf einen Erfolg geschrieben hat")
    parser.add_argument("--erwartet-serverzeit", default="00:15", metavar="HH:MM",
                        help="Server-Wandzeit des erwarteten Hauptlaufs (Standard 00:15)")
    args = parser.parse_args(argv)

    try:
        cfg = client.load_config(args.config)
    except client.KonfigurationsFehler as exc:
        print(f"FEHLER {exc.text}", file=sys.stderr)
        return 3

    if args.exit_code is not None:
        if args.exit_code == 0:
            return 0
        status = _status_lesen(cfg)
        zustand = status.get("status") if status else None
        grund = status.get("grund") if status else None
        text = f"Orakel Transport endete mit Exit-Code {args.exit_code}."
        if zustand or grund:
            text += f" Status: {zustand or '-'}, Grund: {grund or '-'}."
        alarm_senden(cfg, "task_fehler", text)
        return 0

    try:
        watchdog(cfg, args.erwartet_serverzeit)
    except ValueError as exc:
        print(f"FEHLER {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
