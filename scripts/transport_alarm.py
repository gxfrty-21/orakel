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
import time as time_mod
from collections.abc import Callable, Sequence
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transport_client as client  # noqa: E402

WEBHOOK_ENV = "ORAKEL_ALARM_WEBHOOK_URL"
HINWEIS_ENV = "ORAKEL_ALARM_HINWEIS"
INTRADAY_STATUS_DATEI = "status_intraday.json"
INTRADAY_TICK_MAX_ALTER_MINUTEN = 5.0
INTRADAY_STATUS_ZUSCHLAG_MINUTEN = 5
INTRADAY_NACHHOL_FRIST_SEKUNDEN = 20.0


def _status_lesen(cfg: client.ClientKonfiguration,
                  dateiname: str = "status.json") -> dict[str, Any] | None:
    pfad = cfg.state.pfad / dateiname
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


def _schreibe_alarm(root: Path, eintrag: dict[str, Any]) -> None:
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


def alarm_ausloesen(root: Path, grund: str, text: str, *,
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
    _schreibe_alarm(root, eintrag)
    return eintrag


def alarm_senden(cfg: client.ClientKonfiguration, grund: str, text: str, *,
                 jetzt: datetime | None = None,
                 hinweis: Callable[[str], Any] | None = None,
                 sender: Any = None) -> dict[str, Any]:
    return alarm_ausloesen(
        cfg.state.pfad, grund, text, jetzt=jetzt, hinweis=hinweis, sender=sender,
    )


def _fallback_pfad() -> Path:
    basis = os.environ.get("LOCALAPPDATA", "").strip()
    if basis:
        return Path(basis) / "Orakel" / "Transport"
    return Path.home() / ".orakel" / "Transport"


def _wandle_serverzeit(server_zeit: str) -> time:
    try:
        wandzeit = time.fromisoformat(server_zeit)
    except ValueError as exc:
        raise ValueError("erwartet-serverzeit muss HH:MM sein.") from exc
    if wandzeit.tzinfo is not None:
        raise ValueError("erwartet-serverzeit muss HH:MM ohne Zeitzone sein.")
    return wandzeit


def _erwartete_zeiten(server_zeiten: str | Sequence[str]) -> list[str]:
    if isinstance(server_zeiten, str):
        teile = [teil.strip() for teil in server_zeiten.split(",")]
    else:
        teile = [str(teil).strip() for teil in server_zeiten]
    if not teile or any(not teil for teil in teile):
        raise ValueError("erwartet-serverzeit muss mindestens eine HH:MM-Zeit nennen.")
    for teil in teile:
        _wandle_serverzeit(teil)
    return teile


def letzte_erwartete_zeit(cfg: client.ClientKonfiguration, server_zeit: str,
                          jetzt: datetime) -> datetime:
    wandzeit = _wandle_serverzeit(server_zeit)
    zone = client._zone(cfg)
    lokal = jetzt.astimezone(zone)
    kandidat = datetime.combine(lokal.date(), wandzeit, tzinfo=zone)
    if kandidat > lokal:
        kandidat = datetime.combine(lokal.date() - timedelta(days=1), wandzeit, tzinfo=zone)
    return kandidat.astimezone(timezone.utc)


def _letzte_erwartete_aus_liste(cfg: client.ClientKonfiguration,
                                server_zeiten: str | Sequence[str],
                                jetzt: datetime, *,
                                schonfrist_minuten: int = 15) -> tuple[datetime, str]:
    # Ein Wächterlauf um 00:15 prüft den 23:15-Lauf des Vortags; der
    # gleichzeitig startende Hauptlauf 00:15 ist noch nicht abschliessbar.
    bezug = jetzt - timedelta(minutes=schonfrist_minuten)
    paare = [
        (letzte_erwartete_zeit(cfg, zeit, bezug), zeit)
        for zeit in _erwartete_zeiten(server_zeiten)
    ]
    return max(paare, key=lambda paar: paar[0])


def _ereignis_seit(cfg: client.ClientKonfiguration, erwartet: datetime,
                   ereignis: str) -> bool:
    pfad = cfg.state.pfad / "logs" / "transport.jsonl"
    try:
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return False
    for zeile in reversed(zeilen):
        try:
            eintrag = json.loads(zeile)
        except json.JSONDecodeError:
            continue
        if not isinstance(eintrag, dict) or eintrag.get("ereignis") != ereignis:
            continue
        try:
            zeit = datetime.fromisoformat(str(eintrag.get("ts")))
        except ValueError:
            continue
        if zeit.tzinfo is None:
            zeit = zeit.replace(tzinfo=timezone.utc)
        if zeit >= erwartet:
            return True
    return False


def _lauf_bereits_aktiv_seit(cfg: client.ClientKonfiguration,
                             erwartet: datetime) -> bool:
    return _ereignis_seit(cfg, erwartet, "lauf_bereits_aktiv")


def _status_zeit(status: dict[str, Any]) -> datetime | None:
    roh = status.get("aktualisiert")
    try:
        aktualisiert = datetime.fromisoformat(str(roh))
    except ValueError:
        return None
    if aktualisiert.tzinfo is None:
        aktualisiert = aktualisiert.replace(tzinfo=timezone.utc)
    return aktualisiert.astimezone(timezone.utc)


def _intraday_lauf_aktiv(cfg: client.ClientKonfiguration) -> bool:
    """Prüft, ob ein Transportlauf die gemeinsame Sperre hält."""
    try:
        sperre = client.Dateisperre(cfg.state.pfad / "lock")
        if sperre.erwerben():
            sperre.freigeben()
            return False
        return True
    except client.ZustandsFehler:
        # Ein nicht prüfbarer Lock darf den Wächter nicht stumm schalten; der
        # Statusbefund wird dann wie ohne laufenden Vorgang gemeldet.
        return False


def _intraday_status_befund(cfg: client.ClientKonfiguration, zeitpunkt: datetime,
                            intervall_minuten: int) -> tuple[str, str] | None:
    """Liefert Grund und Text eines Intraday-Befunds oder None, wenn alles frisch ist."""
    status = _status_lesen(cfg, INTRADAY_STATUS_DATEI)
    schwelle = timedelta(minutes=intervall_minuten + INTRADAY_STATUS_ZUSCHLAG_MINUTEN)
    erwartet = zeitpunkt - schwelle

    def aktiv_seit() -> bool:
        return (_intraday_lauf_aktiv(cfg)
                or _ereignis_seit(cfg, erwartet, "intraday_lauf_bereits_aktiv"))

    if status is None:
        if aktiv_seit():
            return None
        return (
            "intraday_lauf_ausgeblieben",
            f"Intraday-Lauf in der Handelssitzung ausgeblieben: {INTRADAY_STATUS_DATEI} fehlt "
            f"(Intervall {intervall_minuten} Minuten).",
        )
    aktualisiert = _status_zeit(status)
    if aktualisiert is None or aktualisiert < erwartet:
        if aktiv_seit():
            return None
        letzter = aktualisiert.isoformat() if aktualisiert is not None else "unbekannt"
        return (
            "intraday_lauf_ausgeblieben",
            f"Intraday-Lauf in der Handelssitzung ausgeblieben: letzter Status {letzter} "
            f"ist älter als {intervall_minuten + INTRADAY_STATUS_ZUSCHLAG_MINUTEN} Minuten.",
        )
    if status.get("status") != "erfolg":
        return (
            "intraday_kein_erfolg",
            f"Letzter Intraday-Lauf nicht erfolgreich: Status "
            f"{status.get('status') or 'unbekannt'}, Grund {status.get('grund') or '-'}.",
        )
    return None


def _intraday_sitzung_aktiv(cfg: client.ClientKonfiguration, mt5: Any,
                            jetzt: datetime, *,
                            max_alter_minuten: float = INTRADAY_TICK_MAX_ALTER_MINUTEN) -> bool:
    """Erkennt die Handelssitzung anhand frischer MT5-Ticks der konfigurierten Symbole."""
    for symbol in cfg.export.symbole:
        try:
            if not mt5.symbol_select(symbol, True):
                continue
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                continue
            zeit = client._zeitstempel(client._feld(tick, "time"))
            tick_zeit = client._als_utc(zeit, cfg)
        except (AttributeError, OSError, RuntimeError, TypeError, ValueError, OverflowError):
            continue
        alter = (jetzt - tick_zeit).total_seconds() / 60.0
        if -max_alter_minuten <= alter <= max_alter_minuten:
            return True
    return False


def watchdog(cfg: client.ClientKonfiguration,
             erwartet_serverzeit: str | Sequence[str] = "00:15", *,
             jetzt: datetime | None = None,
             hinweis: Callable[[str], Any] | None = None,
             sender: Any = None) -> dict[str, Any] | None:
    jetzt = jetzt or datetime.now(timezone.utc)
    erwartet, letzte_zeit = _letzte_erwartete_aus_liste(cfg, erwartet_serverzeit, jetzt)
    status = _status_lesen(cfg)
    if status is None:
        if _lauf_bereits_aktiv_seit(cfg, erwartet):
            return None
        return alarm_senden(
            cfg, "lauf_ausgeblieben",
            f"Erwarteter Lauf um {letzte_zeit} Serverzeit hat keine status.json geschrieben.",
            jetzt=jetzt, hinweis=hinweis, sender=sender,
        )
    aktualisiert = _status_zeit(status)
    if aktualisiert is None or aktualisiert < erwartet:
        if _lauf_bereits_aktiv_seit(cfg, erwartet):
            return None
        return alarm_senden(
            cfg, "lauf_ausgeblieben",
            f"Erwarteter Lauf um {letzte_zeit} Serverzeit hat keinen neuen Status geschrieben.",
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


def watchdog_intraday(cfg: client.ClientKonfiguration,
                      intervall_minuten: int = 15, *,
                      jetzt: datetime | None = None,
                      mt5: Any = None,
                      hinweis: Callable[[str], Any] | None = None,
                      sender: Any = None,
                      warte: Callable[[float], None] | None = None) -> dict[str, Any] | None:
    """Meldet ausgebliebene oder fehlerhafte Intraday-Läufe nur in der Sitzung.

    Die Sitzung wird anhand frischer MT5-Ticks erkannt. Ausserhalb der Sitzung,
    bei fehlendem/stalem Feed oder nicht verfügbarem MT5 wird still übersprungen.
    Vor einem Ausbleiben-Alarm wird eine kurze Nachholfrist abgewartet, damit
    ein gerade gestarteter oder nach dem Aufwachen nachgeholter Lauf nicht als
    Ausfall gilt.
    """
    if (isinstance(intervall_minuten, bool) or not isinstance(intervall_minuten, int)
            or not 1 <= intervall_minuten <= 60):
        raise ValueError("intraday-intervall-minuten muss zwischen 1 und 60 liegen.")
    zeitpunkt = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    mt5_obj = mt5
    gestartet = False
    try:
        if mt5_obj is None:
            try:
                mt5_obj = client._terminal()
                client._starte_mt5(mt5_obj, cfg)
                gestartet = True
            except client.Mt5Fehler as exc:
                print(f"WARNUNG Intraday-Wächter: {exc.text}", file=sys.stderr)
                return None
        if not _intraday_sitzung_aktiv(cfg, mt5_obj, zeitpunkt):
            return None
        befund = _intraday_status_befund(cfg, zeitpunkt, intervall_minuten)
        if befund is None:
            return None
        if befund[0] == "intraday_lauf_ausgeblieben":
            (warte or time_mod.sleep)(INTRADAY_NACHHOL_FRIST_SEKUNDEN)
            zeitpunkt = (jetzt if jetzt is not None
                         else datetime.now(timezone.utc)).astimezone(timezone.utc)
            if not _intraday_sitzung_aktiv(cfg, mt5_obj, zeitpunkt):
                return None
            befund = _intraday_status_befund(cfg, zeitpunkt, intervall_minuten)
            if befund is None:
                return None
        return alarm_senden(
            cfg, befund[0], befund[1],
            jetzt=zeitpunkt, hinweis=hinweis, sender=sender,
        )
    finally:
        if gestartet and mt5_obj is not None:
            try:
                mt5_obj.shutdown()
            except (OSError, RuntimeError):
                pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Pfad zur TOML-Konfiguration")
    auswahl = parser.add_mutually_exclusive_group(required=True)
    auswahl.add_argument("--exit-code", type=int, metavar="CODE",
                         help="Exit-Code des soeben gelaufenen Transportclients")
    auswahl.add_argument("--watchdog", action="store_true",
                         help="prüft, ob der erwartete Lauf einen Erfolg geschrieben hat")
    auswahl.add_argument("--intraday-watchdog", action="store_true",
                         help="prüft in der Handelssitzung, ob der Intraday-Task erfolgreich war")
    parser.add_argument("--erwartet-serverzeit", default="00:15",
                        metavar="HH:MM[,HH:MM...]",
                        help="Server-Wandzeit(en) der erwarteten Läufe, kommagetrennt")
    parser.add_argument("--intraday-intervall-minuten", type=int, default=15,
                        metavar="MINUTEN",
                        help="Wiederholungsabstand des Intraday-Tasks in Minuten, Standard 15")
    parser.add_argument("--intraday", action="store_true",
                        help="bei --exit-code den Status aus status_intraday.json lesen")
    args = parser.parse_args(argv)
    if args.intraday and (args.watchdog or args.intraday_watchdog):
        print("FEHLER --intraday ist nur mit --exit-code erlaubt.", file=sys.stderr)
        return 2

    try:
        cfg = client.load_config(args.config)
    except client.KonfigurationsFehler as exc:
        if args.exit_code == 0:
            print(f"FEHLER {exc.text}", file=sys.stderr)
            return 3
        if args.intraday_watchdog:
            label = "Orakel Transport Intraday-Wächter"
        else:
            label = "Orakel Transport Intraday" if args.intraday else "Orakel Transport"
        text = f"{label} meldet Konfigurationsfehler: {exc.text}"
        if args.exit_code is not None:
            text = f"{label} endete mit Exit-Code {args.exit_code}; " + text
        alarm_ausloesen(_fallback_pfad(), "konfiguration", text)
        print(f"FEHLER {exc.text}", file=sys.stderr)
        return 3

    if args.exit_code is not None:
        if args.exit_code == 0:
            return 0
        status = _status_lesen(
            cfg, INTRADAY_STATUS_DATEI if args.intraday else "status.json",
        )
        zustand = status.get("status") if status else None
        grund = status.get("grund") if status else None
        label = "Orakel Transport Intraday" if args.intraday else "Orakel Transport"
        text = f"{label} endete mit Exit-Code {args.exit_code}."
        if zustand or grund:
            text += f" Status: {zustand or '-'}, Grund: {grund or '-'}."
        alarm_senden(cfg, "task_fehler", text)
        return 0

    if args.intraday_watchdog:
        try:
            watchdog_intraday(cfg, args.intraday_intervall_minuten)
        except ValueError as exc:
            alarm_senden(cfg, "konfiguration", f"Intraday-Wächterzeit ungültig: {exc}")
            print(f"FEHLER {exc}", file=sys.stderr)
            return 3
        return 0

    try:
        watchdog(cfg, args.erwartet_serverzeit)
    except ValueError as exc:
        alarm_senden(cfg, "konfiguration", f"Wächterzeit ungültig: {exc}")
        print(f"FEHLER {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
