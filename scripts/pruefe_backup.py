#!/usr/bin/env python3
"""Sichert die SQLite-Datenbank online und prüft die Wiederherstellung.

Der Online-Backup der SQLite-Bibliothek ist auch bei laufender App konsistent
(anders als das Kopieren der Datei, das mit WAL unvollständig sein kann). Nach
jeder Sicherung wird geprüft: ``PRAGMA integrity_check`` ist ``ok`` und die
Zeilenzahlen aller Tabellen stimmen mit der Quelle überein. Die
Wiederherstellungsprüfung öffnet die Sicherung ausschliesslich lesend mit
``mode=ro&immutable=1``; dadurch entstehen neben dem Backup keine
``-wal``/``-shm``-Dateien.

Die Kernfunktionen liegen in ``orakel/sicherung.py``; dieses Skript ist der
Aufruf für Konsole, Docker und den Soak.

Aufrufe:
    python scripts/pruefe_backup.py --db orakel.db --ordner backups
    python scripts/pruefe_backup.py --db orakel.db --ordner backups --pruefen

Standard-Aufbewahrung: 7 Tagesstände und 4 Wochenstände.
"""
from __future__ import annotations

import argparse
import sqlite3  # noqa: F401 - der Test patcht sqlite3.connect über dieses Modul
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orakel.sicherung import (  # noqa: E402
    TAGES_PRAEFIX,
    WOCHEN_PRAEFIX,
    integritaet,
    neuestes_backup,
    pruefe_restore,
    sichere,
    taegliche_sicherung,
    zeilenzahlen,
)

__all__ = [
    "TAGES_PRAEFIX", "WOCHEN_PRAEFIX", "integritaet", "neuestes_backup",
    "pruefe_restore", "sichere", "taegliche_sicherung", "zeilenzahlen",
]


def main() -> int:
    ap = argparse.ArgumentParser(description="SQLite-Backup sichern und prüfen.")
    ap.add_argument("--db", required=True, help="Pfad zur laufenden Datenbank")
    ap.add_argument("--ordner", default="backups", help="Zielordner der Sicherungen")
    ap.add_argument("--pruefen", action="store_true",
                    help="nur die neueste Sicherung gegen die Quelle prüfen")
    ap.add_argument("--tage", type=int, default=7)
    ap.add_argument("--wochen", type=int, default=4)
    args = ap.parse_args()

    db_pfad = Path(args.db)
    ordner = Path(args.ordner)
    if not db_pfad.exists():
        print(f"FEHLER: Datenbank fehlt: {db_pfad}", file=sys.stderr)
        return 2

    try:
        if args.pruefen:
            backup = neuestes_backup(ordner)
            if backup is None:
                print(f"FEHLER: keine Sicherung in {ordner}", file=sys.stderr)
                return 1
            ergebnis = pruefe_restore(db_pfad, backup)
            print(f"Restore-Probe: {backup.name} · integrity {ergebnis['integrity']} · "
                  f"{ergebnis['tabellen']} Tabellen · "
                  f"{'OK' if ergebnis['ok'] else 'ABWEICHUNGEN'}")
            for abweichung in ergebnis["abweichungen"]:
                print(f"  {abweichung['tabelle']}: Quelle {abweichung['quelle']}, "
                      f"Sicherung {abweichung['sicherung']}")
            return 0 if ergebnis["ok"] else 1
        ergebnis = sichere(db_pfad, ordner, tage=args.tage, wochen=args.wochen)
    except (OSError, sqlite3.Error, RuntimeError, ValueError) as fehler:
        print(f"FEHLER: {fehler}", file=sys.stderr)
        return 1
    print(f"Sicherung: {ergebnis['pfad']} ({ergebnis['bytes']} Bytes, "
          f"integrity {ergebnis['integrity']})")
    if ergebnis["entfernt"]:
        print("Entfernt: " + ", ".join(ergebnis["entfernt"]))
    freigabe = ergebnis.get("freigabe") or {}
    teile = []
    for schluessel, titel in (("tagesstaende", "Tagesstände"),
                              ("wochenstaende", "Wochenstände"),
                              ("migrationsbackups", "Migrationsbackups")):
        eintrag = freigabe.get(schluessel) or {}
        if eintrag.get("dateien"):
            teile.append(f"{titel} {eintrag['bytes']} Bytes")
    if teile:
        print("Freigegeben: " + ", ".join(teile)
              + f" (gesamt {ergebnis['freigegeben_bytes']} Bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
