#!/usr/bin/env python3
"""Führt den Soak-Vorstart in einem Lauf aus: Backup, Restore-Probe, Startklarheit.

Das Skript ruft auf dem Railway-Zielhost ``/app/scripts/pruefe_backup.py``
zuerst zum Anlegen des Tagesstandes und danach mit ``--pruefen`` für die
Restore-Probe auf. Anschliessend läuft ``scripts/soak_startklar.py`` mit
denselben Prüfungen wie beim Einzelaufruf: Backup-Fenster, Speicherpuffer,
Windows-Update-Pause und Netzstrom des Messrechners.

Es startet keinen Soak und legt ausser dem neuen Tagesstand auf dem Zielhost
nichts an. Ein Abbruch nach Schritt 1 verhindert die Startklar-Prüfung, weil
sie ohne frisches Backup nur alte Stände bewerten würde.

Exit-Codes:
    0  startklar
    1  Restore-Probe fehlerhaft oder mindestens eine Bedingung offen
    2  Abbruch vor der Startklar-Prüfung: Backup nicht angelegt oder
       Zielhost/CLI nicht erreichbar
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import soak_startklar  # noqa: E402 - Pfad oben ergänzt
from soak_monitor import railway_befehl  # noqa: E402 - Pfad oben ergänzt

DB_PFAD = "/data/orakel.db"
BACKUP_ORDNER = "/data/backups"
PRUEFSKRIPT = "/app/scripts/pruefe_backup.py"
# Aufbewahrung auf dem Zielhost: Das Trial-Volume hat 433 MiB nutzbar und
# verlangt 256 MiB freien Puffer, deshalb passen nur drei Tagesstaende ohne
# Wochenstand. Das neue Backup entsteht vor jeder Loeschung und wird nie
# entfernt; ohne diese Grenzen gilt der Standard 7 + 4 Staende.
TAGESSTAENDE = 3
WOCHENSTAENDE = 0
PYTHON = "python"
TIMEOUT_SEKUNDEN = 180.0
# Railway druckt bei jedem SSH-Aufruf einen Hinweis zu railway.json. Er ist
# keine Fehlermeldung und soll die Fehlerausgabe nicht überdecken.
RAILWAY_HINWEIS = ("Config as Code", "railway config migrate", "Migrate:",
                   "Existing files keep working")

SICHERUNG = re.compile(
    r"Sicherung: (?P<pfad>\S+) \((?P<bytes>\d+) Bytes, integrity (?P<integrity>\S+)\)"
)
RESTORE = re.compile(
    r"Restore-Probe: (?P<pfad>\S+) · integrity (?P<integrity>\S+) · "
    r"(?P<tabellen>\d+) Tabellen · (?P<status>OK|ABWEICHUNGEN)"
)


def fern_ausfuehren(argumente: list[str], timeout: float) -> tuple[int, str, str]:
    """Führt ``pruefe_backup.py`` mit ``argumente`` auf dem Zielhost aus.

    Liefert ``(exit_code, stdout, stderr)``. Fehlende CLI (127) und
    Zeitüberschreitung (124) bekommen eigene Codes, damit der Aufrufer sie von
    einem fachlichen Fehler des Backup-Skripts unterscheiden kann.
    """
    try:
        befehl = railway_befehl(PYTHON, PRUEFSKRIPT, *argumente)
        proc = subprocess.run(  # noqa: S603 - feste Argumentliste, ohne Shell
            befehl,
            capture_output=True,
            encoding="utf-8",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 124, "", f"Zeitüberschreitung nach {timeout:g} s"
    except (OSError, RuntimeError) as fehler:
        return 127, "", str(fehler)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def sicherung_lesen(ausgabe: str) -> dict[str, Any] | None:
    """Liest die Zeile des Backup-Skripts; ohne Treffer gibt es keinen Nachweis."""
    treffer = SICHERUNG.search(ausgabe)
    if treffer is None:
        return None
    return {
        "pfad": treffer["pfad"],
        "bytes": int(treffer["bytes"]),
        "integrity": treffer["integrity"],
    }


def restore_lesen(ausgabe: str) -> dict[str, Any] | None:
    """Liest die Restore-Probe samt Tabellenzahl und Ergebnis des Zeilenvergleichs."""
    treffer = RESTORE.search(ausgabe)
    if treffer is None:
        return None
    return {
        "pfad": treffer["pfad"],
        "integrity": treffer["integrity"],
        "tabellen": int(treffer["tabellen"]),
        "status": treffer["status"],
    }


def _zeige(ausgabe: str) -> None:
    for zeile in (ausgabe or "").strip().splitlines():
        print(f"  {zeile}")


def _fehlertext(stderr: str) -> str:
    zeilen = [
        zeile for zeile in (stderr or "").strip().splitlines()
        if zeile.strip() and not any(hinweis in zeile for hinweis in RAILWAY_HINWEIS)
    ]
    return " | ".join(zeilen[-3:])


def _melde(stufe: str, text: str) -> None:
    print(f"[{stufe:<5}] {text}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT_SEKUNDEN,
        help="Zeitgrenze je Zielhost-Aufruf in Sekunden",
    )
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout muss positiv sein")

    jetzt = datetime.now(timezone.utc)
    print(f"SOAK-VORSTART {jetzt:%Y-%m-%dT%H:%M:%SZ}")
    print(f"ZIELHOST orakel/production · DB {DB_PFAD} · BACKUPS {BACKUP_ORDNER}")
    print()

    print("SCHRITT 1/3 Backup auf dem Zielhost")
    code, ausgabe, fehler = fern_ausfuehren(
        [
            "--db", DB_PFAD,
            "--ordner", BACKUP_ORDNER,
            "--tage", str(TAGESSTAENDE),
            "--wochen", str(WOCHENSTAENDE),
        ],
        args.timeout,
    )
    _zeige(ausgabe)
    backup = sicherung_lesen(ausgabe)
    if code != 0 or backup is None or backup["integrity"] != "ok":
        grund = _fehlertext(fehler) or "Ausgabe ohne Sicherungszeile"
        _melde("FEHLER", f"Backup nicht angelegt (Exit {code}): {grund}")
        print()
        print(
            "ERGEBNIS: VORSTART ABGEBROCHEN — ohne frisches Backup entfällt "
            "die Startklar-Prüfung; Zielhost, Datenbank und SSH-Zugang prüfen."
        )
        return 2
    _melde(
        "OK",
        f"Backup: {backup['pfad']} ({backup['bytes']} Bytes, "
        f"integrity {backup['integrity']})",
    )

    print()
    print("SCHRITT 2/3 Integrität und Restore-Probe")
    code, ausgabe, fehler = fern_ausfuehren(
        ["--db", DB_PFAD, "--ordner", BACKUP_ORDNER, "--pruefen"], args.timeout
    )
    _zeige(ausgabe)
    restore = restore_lesen(ausgabe)
    restore_ok = (
        code == 0
        and restore is not None
        and restore["integrity"] == "ok"
        and restore["status"] == "OK"
    )
    if restore is None:
        grund = _fehlertext(fehler) or "Ausgabe ohne Restore-Zeile"
        _melde("FEHLER", f"Restore-Probe nicht auswertbar (Exit {code}): {grund}")
    elif restore_ok:
        _melde(
            "OK",
            f"Restore: {restore['pfad']}, {restore['tabellen']} Tabellen, "
            f"integrity {restore['integrity']}",
        )
    else:
        _melde(
            "OFFEN",
            f"Restore: integrity {restore['integrity']}, Zeilenvergleich "
            f"{restore['status']}, {restore['tabellen']} Tabellen (Exit {code})",
        )

    print()
    print("SCHRITT 3/3 Startklar-Prüfung")
    startklar_code = soak_startklar.main()

    print()
    if startklar_code == 0 and restore_ok:
        print("ERGEBNIS: STARTKLAR — der 24-Stunden-Soak kann begonnen werden.")
        return 0
    print("ERGEBNIS: NICHT STARTKLAR")
    if not restore_ok:
        print("  - Restore-Probe: die frische Sicherung ist nicht als lesbar bestätigt")
    if startklar_code != 0:
        print("  - Startklar-Prüfung: siehe [OFFEN]-Punkte oben")
    return 1


if __name__ == "__main__":
    sys.exit(main())
