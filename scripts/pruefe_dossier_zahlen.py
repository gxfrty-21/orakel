#!/usr/bin/env python3
"""Prüft die Kopfzahlen des Review-Dossiers gegen die Messung.

Verglichen werden die bestandene Testzahl, die Python-Zeilen und die
versionierten Dateien. Der Lauf braucht keine Coverage-Evidenz und läuft in der
CI vor der Suite; die exakte Prüfung gegen JUnit bleibt beim Review-Paket.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
DOSSIER = WURZEL / "docs" / "REVIEW-DOSSIER.md"

MUSTER_TESTS = re.compile(r"\*\*(\d[\d.]*) bestanden\*\*")
MUSTER_PYTHON = re.compile(r"\|\s*Python-Zeilen\s*\|\s*([\d.]+)\s*\|")
MUSTER_DATEIEN = re.compile(
    r"\|\s*Versionierte Dateien \(Mess-Commit\)\s*\|\s*([\d.]+)\s*\|")

NAMEN = {
    "tests": "Testzahl",
    "python_zeilen": "Python-Zeilen",
    "dateien": "Versionierte Dateien",
}


def _zahl(wert: str) -> int:
    return int(str(wert).replace(".", ""))


def dossier_zahlen(text: str) -> dict[str, int]:
    """Liest Testzahl, Python-Zeilen und Dateizahl aus dem Dossier."""
    werte: dict[str, int] = {}
    for schluessel, muster in (
        ("tests", MUSTER_TESTS),
        ("python_zeilen", MUSTER_PYTHON),
        ("dateien", MUSTER_DATEIEN),
    ):
        treffer = muster.search(text)
        if treffer is None:
            raise ValueError(f"Dossier nennt {NAMEN[schluessel]} nicht.")
        werte[schluessel] = _zahl(treffer.group(1))
    return werte


def git(*argumente: str) -> str:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", *argumente],  # noqa: S607 - Programmname fest verdrahtet
        cwd=WURZEL, capture_output=True, text=True, check=True).stdout


def messe_dateien() -> list[str]:
    return [pfad for pfad in git("ls-files", "-z").split("\0") if pfad]


def messe_python_zeilen(dateien: list[str]) -> int:
    return sum((WURZEL / pfad).read_bytes().count(b"\n")
               for pfad in dateien if pfad.endswith(".py"))


def messe_testzahl() -> int:
    ausgabe = subprocess.run(  # noqa: S603 - fester Programmaufruf, keine Shell
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],  # noqa: S607 - voller Pfad
        cwd=WURZEL, capture_output=True, text=True, check=True).stdout
    treffer = re.search(r"(\d+) tests? collected", ausgabe)
    if treffer is None:
        raise ValueError("pytest --collect-only nennt keine Testzahl.")
    return int(treffer.group(1))


def vergleiche(dossier: dict[str, int], ist: dict[str, int]) -> list[str]:
    """Liefert je abweichender Kennzahl eine Meldung."""
    return [
        f"{NAMEN[schluessel]}: Dossier {dossier[schluessel]}, "
        f"gemessen {ist[schluessel]}"
        for schluessel in NAMEN
        if dossier[schluessel] != ist[schluessel]
    ]


def main() -> int:
    dossier = dossier_zahlen(DOSSIER.read_text(encoding="utf-8"))
    dateien = messe_dateien()
    ist = {
        "tests": messe_testzahl(),
        "python_zeilen": messe_python_zeilen(dateien),
        "dateien": len(dateien),
    }
    abweichungen = vergleiche(dossier, ist)
    if abweichungen:
        print("Dossier-Zahlen weichen ab:", file=sys.stderr)
        for zeile in abweichungen:
            print(f"  - {zeile}", file=sys.stderr)
        return 1
    print(f"Dossier-Zahlen OK: {ist['tests']} Tests, "
          f"{ist['python_zeilen']} Python-Zeilen, {ist['dateien']} Dateien.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
