#!/usr/bin/env python3
"""Prüft die Kopfzahlen des Review-Dossiers gegen die Messung.

Verglichen werden die bestandene Testzahl, die Python-Zeilen und die
versionierten Dateien. Die Testzahl kommt aus dem JUnit-Bericht des
pytest-Laufs; übersprungene Tests zählen damit nicht als bestanden und lösen
keine falsche Drift aus. Der Lauf braucht keine Coverage-Evidenz.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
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


def bestandene_aus_junit(pfad: Path) -> int:
    """Summiert bestandene Tests aus JUnit; übersprungene und fehlerhafte nicht."""
    try:
        wurzel = ET.parse(pfad).getroot()  # noqa: S314 - eigener JUnit-Bericht aus dem CI-Lauf
    except FileNotFoundError as fehler:
        raise ValueError(f"JUnit-Bericht fehlt: {pfad}") from fehler
    suiten = [wurzel] if wurzel.tag == "testsuite" else wurzel.findall("testsuite")
    if not suiten:
        raise ValueError(f"JUnit-Bericht enthält keine testsuite: {pfad}")
    bestanden = 0
    for suite in suiten:
        tests = int(suite.get("tests") or 0)
        nicht_bestanden = (int(suite.get("failures") or 0)
                           + int(suite.get("errors") or 0)
                           + int(suite.get("skipped") or 0))
        bestanden += max(0, tests - nicht_bestanden)
    return bestanden


def git(*argumente: str) -> str:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", *argumente],  # noqa: S607 - Programmname fest verdrahtet
        cwd=WURZEL, capture_output=True, text=True, check=True).stdout


def messe_dateien() -> list[str]:
    return [pfad for pfad in git("ls-files", "-z").split("\0") if pfad]


def messe_python_zeilen(dateien: list[str]) -> int:
    return sum((WURZEL / pfad).read_bytes().count(b"\n")
               for pfad in dateien if pfad.endswith(".py"))


def vergleiche(dossier: dict[str, int], ist: dict[str, int]) -> list[str]:
    """Liefert je abweichender Kennzahl eine Meldung."""
    return [
        f"{NAMEN[schluessel]}: Dossier {dossier[schluessel]}, "
        f"gemessen {ist[schluessel]}"
        for schluessel in NAMEN
        if dossier[schluessel] != ist[schluessel]
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--junit", required=True,
        help="JUnit-Bericht des pytest-Laufs (z. B. artifacts/pytest/junit.xml)",
    )
    args = parser.parse_args(argv)
    dossier = dossier_zahlen(DOSSIER.read_text(encoding="utf-8"))
    dateien = messe_dateien()
    ist = {
        "tests": bestandene_aus_junit(Path(args.junit)),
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
