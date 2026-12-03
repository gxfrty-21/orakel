#!/usr/bin/env python3
"""Startklar-Prüfung für den 24-Stunden-Soak.

Das Skript prüft in einem Lauf die vier Startbedingungen:

- Backup-Fenster auf dem Zielhost (Alter des neuesten Backups),
- Speicherpuffer auf dem Zielhost,
- Windows-Update-Pause für die geplante Laufzeit,
- Netzstrom des Messrechners.

Es startet keinen Soak und verändert nichts. Exit-Code 0 bedeutet startklar,
1 bedeutet mindestens eine offene Bedingung.
"""

from __future__ import annotations

import ctypes
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from soak_abnahme import (
    MAX_BACKUP_ALTER_SEKUNDEN,
    MAX_DB_MB,
    MAX_RSS_MB,
    MIN_FREIER_SPEICHER_MB,
)
from soak_monitor import vorstart_probe

DAUER_STUNDEN = 24.0
PROBE_TIMEOUT_SEKUNDEN = 75.0
UNBEKANNT = 255


class _PowerStatus(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("Reserved1", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def _zahl(wert: object) -> float | None:
    return float(wert) if isinstance(wert, (int, float)) else None


def _zeitpunkt(roh: str) -> datetime | None:
    try:
        return datetime.strptime(roh, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def backup_fenster(alter_s: float, jetzt: datetime) -> tuple[bool, datetime]:
    """Prüft das Backup-Alter gegen die 48-h-Grenze der Abnahme.

    Liefert ``(ok, spätester Start)``. ``ok`` ist falsch, wenn das Backup
    schon jetzt für einen vollen Lauf zu alt wäre.
    """
    rest = MAX_BACKUP_ALTER_SEKUNDEN - alter_s - DAUER_STUNDEN * 3600
    return rest >= 0, jetzt + timedelta(seconds=rest)


def netzstrom_pruefen() -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "nur unter Windows prüfbar"
    status = _PowerStatus()
    try:
        erfolg = ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status))  # type: ignore[attr-defined]
    except OSError as exc:
        return False, f"Abfrage fehlgeschlagen: {exc}"
    if not erfolg:
        return False, "Abfrage fehlgeschlagen (GetSystemPowerStatus)"
    if status.ACLineStatus == 1:
        return True, "am Netzstrom"
    if status.ACLineStatus == 0:
        akku = (
            ""
            if status.BatteryLifePercent == UNBEKANNT
            else f", Akku {status.BatteryLifePercent} %"
        )
        return False, f"im Akkubetrieb{akku} — Netzteil anschliessen"
    return False, "Stromstatus unbekannt"


def update_pause_pruefen(ende: datetime) -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "nur unter Windows prüfbar"
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\WindowsUpdate\UX\Settings",
        ) as schluessel:
            roh, _ = winreg.QueryValueEx(schluessel, "PauseUpdatesExpiryTime")
    except OSError:
        return False, "keine Update-Pause gesetzt"
    ablauf = _zeitpunkt(str(roh))
    if ablauf is None:
        return False, f"Pause-Zeitstempel unlesbar ({roh!r})"
    if ablauf < ende:
        return False, (
            f"Pause endet {ablauf.strftime('%Y-%m-%dT%H:%M:%SZ')}, "
            f"zu früh für einen Lauf bis {ende.strftime('%Y-%m-%dT%H:%M:%SZ')}"
        )
    return True, f"aktiv bis {ablauf.strftime('%Y-%m-%dT%H:%M:%SZ')}"


def zielhost_pruefen(jetzt: datetime) -> list[tuple[str, bool, str]]:
    ergebnis = vorstart_probe(PROBE_TIMEOUT_SEKUNDEN)
    if not ergebnis.get("ok"):
        fehler = ergebnis.get("fehler") or "unbekannt"
        return [
            ("Backup-Fenster", False, f"Vorstart-Probe fehlgeschlagen: {fehler}"),
            ("Speicherpuffer", False, "ohne Probe nicht messbar"),
        ]
    daten = ergebnis.get("daten")
    if not isinstance(daten, dict):
        return [
            ("Backup-Fenster", False, "Tiefen-Sample ohne Daten"),
            ("Speicherpuffer", False, "Tiefen-Sample ohne Daten"),
        ]

    backup = daten.get("backup") if isinstance(daten.get("backup"), dict) else {}
    ressourcen = daten.get("ressourcen") if isinstance(daten.get("ressourcen"), dict) else {}

    alter = _zahl(backup.get("alter_s"))
    lesbar = (
        backup.get("ok") is True
        and backup.get("integrity") == "ok"
        and backup.get("restore_ok") is True
    )
    if not lesbar or alter is None:
        backup_ok = False
        backup_text = (
            "Backup unbrauchbar: "
            f"{backup.get('fehler') or 'Integrität oder Restore-Probe fehlt'}"
        )
    else:
        backup_ok, spaetester_start = backup_fenster(alter, jetzt)
        rest_stunden = (spaetester_start - jetzt).total_seconds() / 3600
        if backup_ok:
            fenster = (
                f"Start bis {spaetester_start.strftime('%Y-%m-%dT%H:%M:%SZ')} "
                f"möglich (Restlaufzeit {rest_stunden:.2f} h)"
            )
        else:
            fenster = (
                f"zu alt für einen Lauf von {DAUER_STUNDEN:g} h "
                f"(Restlaufzeit {rest_stunden:.2f} h)"
            )
        bytes_anzahl = int(_zahl(backup.get("bytes")) or 0)
        backup_text = (
            f"{backup.get('pfad')} ({bytes_anzahl} B), Alter {alter / 3600:.2f} h, "
            f"integrity ok, Restore ok; {fenster}"
        )

    frei = _zahl(ressourcen.get("freier_speicher_mb"))
    db = _zahl(ressourcen.get("db_mb"))
    rss = _zahl(ressourcen.get("rss_mb"))
    if frei is None:
        speicher_ok = False
        speicher_text = "freier Speicher nicht messbar"
    else:
        teile = [f"{frei:.1f} MB frei (> {MIN_FREIER_SPEICHER_MB:g})"]
        speicher_ok = frei > MIN_FREIER_SPEICHER_MB
        if db is not None:
            teile.append(f"DB {db:.2f} MB (< {MAX_DB_MB:g})")
            speicher_ok = speicher_ok and db < MAX_DB_MB
        if rss is not None:
            teile.append(f"RSS {rss:.1f} MB (< {MAX_RSS_MB:g})")
            speicher_ok = speicher_ok and rss < MAX_RSS_MB
        speicher_text = "; ".join(teile)

    return [
        ("Backup-Fenster", backup_ok, backup_text),
        ("Speicherpuffer", speicher_ok, speicher_text),
    ]


def main() -> int:
    jetzt = datetime.now(timezone.utc)
    ende = jetzt + timedelta(hours=DAUER_STUNDEN)
    print(f"SOAK-STARTKLAR-PRUEFUNG {jetzt.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    print(
        f"GEPLANTER LAUF {DAUER_STUNDEN:g} h bis "
        f"{ende.strftime('%Y-%m-%dT%H:%M:%SZ')}"
    )
    print()

    pruefungen = zielhost_pruefen(jetzt)
    pruefungen.append(("Update-Pause", *update_pause_pruefen(ende)))
    pruefungen.append(("Netzstrom", *netzstrom_pruefen()))

    for name, ok, text in pruefungen:
        marke = "OK   " if ok else "OFFEN"
        print(f"[{marke}] {name}: {text}")

    offen = [(name, text) for name, ok, text in pruefungen if not ok]
    print()
    if offen:
        print(f"ERGEBNIS: NICHT STARTKLAR ({len(offen)} von {len(pruefungen)} offen)")
        for name, text in offen:
            print(f"  - {name}: {text}")
        return 1
    print("ERGEBNIS: STARTKLAR — der 24-Stunden-Soak kann begonnen werden.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
