#!/usr/bin/env python3
"""Prüft die Kopfzahlen des Review-Dossiers gegen die Messung.

Verglichen werden je nach Evidenz:

* ``--junit``: bestandene Testzahl (übersprungene und fehlerhafte Tests zählen
  nicht), Python-Zeilen und versionierte Dateien sowie die Strukturzahlen aus
  Abschnitt 4.3: Python-, Test- und JavaScript-Dateien (``.js``/``.mjs``).
* ``--coverage``: Statements und Coverage aus dem JSON-Bericht des
  Coverage-Jobs, inklusive der vier Kernmodule. Geprüft wird der zur Plattform
  passende Wert (Windows/lokal bzw. Linux/CI).

Mindestens eine Evidenz ist Pflicht; fehlt sie, bricht die Prüfung ab, statt
still zu schätzen.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from messzahlen_toleranz import WINDOWS_TOLERANZ  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1]
DOSSIER = WURZEL / "docs" / "REVIEW-DOSSIER.md"

MUSTER_TESTS = re.compile(r"\*\*(\d[\d.]*) bestanden\*\*")
MUSTER_PYTHON = re.compile(r"\|\s*Python-Zeilen\s*\|\s*([\d.]+)\s*\|")
MUSTER_DATEIEN = re.compile(
    r"\|\s*Versionierte Dateien \(Mess-Commit\)\s*\|\s*([\d.]+)\s*\|")
MUSTER_PYTHON_DATEIEN = re.compile(r"\|\s*Python-Dateien\s*\|\s*([\d.]+)\s*\|")
MUSTER_TESTDATEIEN = re.compile(r"\|\s*Testdateien\s*\|\s*([\d.]+)\s*\|")
MUSTER_JAVASCRIPT = re.compile(
    r"\|\s*JavaScript-Dateien \(`\.js`\) / ES-Module \(`\.mjs`\)\s*\|"
    r"\s*([\d.]+)\s*/\s*([\d.]+)\s*\|")
MUSTER_STATEMENTS = re.compile(
    r"^\|\s*Statements gesamt[^|]*\|\s*([\d.]+)\s*\|", re.MULTILINE)

NAMEN = {
    "tests": "Testzahl",
    "python_zeilen": "Python-Zeilen",
    "dateien": "Versionierte Dateien",
    "python_dateien": "Python-Dateien",
    "testdateien": "Testdateien",
    "js": "JavaScript-Dateien (.js)",
    "mjs": "ES-Module (.mjs)",
}

KERNMODULE = ("paper", "risk", "backtest", "judge")


def _zahl(wert: str) -> int:
    return int(str(wert).replace(".", ""))


def _prozent(wert: str) -> float:
    return float(str(wert).replace(",", "."))


def coverage_label() -> str:
    """Dossier-Zeile des Werts, der auf dieser Plattform gemessen wird."""
    if sys.platform == "win32":
        return "Coverage gesamt (Windows/lokal)"
    return "Coverage gesamt (Linux/CI)"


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


def dossier_struktur(text: str) -> dict[str, int]:
    """Liest Python-, Test- und JavaScript-Zahlen aus Abschnitt 4.3."""
    werte: dict[str, int] = {}
    for schluessel, muster in (
        ("python_dateien", MUSTER_PYTHON_DATEIEN),
        ("testdateien", MUSTER_TESTDATEIEN),
    ):
        treffer = muster.search(text)
        if treffer is None:
            raise ValueError(f"Dossier nennt {NAMEN[schluessel]} nicht.")
        werte[schluessel] = _zahl(treffer.group(1))
    javascript = MUSTER_JAVASCRIPT.search(text)
    if javascript is None:
        raise ValueError("Dossier nennt die JavaScript-Zählung nicht.")
    werte["js"] = _zahl(javascript.group(1))
    werte["mjs"] = _zahl(javascript.group(2))
    return werte


def dossier_coverage(text: str, label: str | None = None) -> dict[str, float]:
    """Liest Statements, Coverage und Kern-Coverage aus dem Dossier."""
    statements = MUSTER_STATEMENTS.search(text)
    if statements is None:
        raise ValueError("Dossier nennt Statements gesamt nicht.")
    werte: dict[str, float] = {"statements": float(_zahl(statements.group(1)))}
    for schluessel, name in (("prozent", label or coverage_label()),
                             ("kern_prozent",
                              "Coverage der vier Kernmodule zusammen")):
        treffer = re.search(
            rf"^\|\s*{re.escape(name)}\s*\|\s*\*\*([\d,]+)\s*%\*\*\s*\|",
            text, re.MULTILINE)
        if treffer is None:
            raise ValueError(f"Dossier nennt {name} nicht.")
        werte[schluessel] = _prozent(treffer.group(1))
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


def _prozentwert(statements: int, verfehlt: int) -> float:
    if not statements:
        return 0.0
    return round((statements - verfehlt) / statements * 100, 2)


def messe_coverage(pfad: Path) -> dict[str, float]:
    """Liest Statements, Coverage und Kern-Coverage aus ``coverage.json``."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except FileNotFoundError as fehler:
        raise ValueError(f"Coverage-Bericht fehlt: {pfad}") from fehler
    except (OSError, json.JSONDecodeError) as fehler:
        raise ValueError(f"Coverage-Bericht nicht lesbar: {pfad} ({fehler})") from fehler
    totals = daten.get("totals") or {}
    try:
        statements = int(totals["num_statements"])
        verfehlt = int(totals["missing_lines"])
    except (KeyError, TypeError, ValueError) as fehler:
        raise ValueError(f"Coverage-Bericht {pfad} nennt keine Statements.") from fehler
    dateien = {str(name).replace("\\", "/"): eintrag
               for name, eintrag in (daten.get("files") or {}).items()}
    kern_statements = kern_verfehlt = 0
    for name in KERNMODULE:
        summary = (dateien.get(f"orakel/kern/{name}.py") or {}).get("summary") or {}
        try:
            kern_statements += int(summary["num_statements"])
            kern_verfehlt += int(summary["missing_lines"])
        except (KeyError, TypeError, ValueError) as fehler:
            raise ValueError(f"Coverage-Bericht {pfad} nennt kein Modul "
                             f"orakel/kern/{name}.py.") from fehler
    return {
        "statements": statements,
        "prozent": _prozentwert(statements, verfehlt),
        "kern_prozent": _prozentwert(kern_statements, kern_verfehlt),
    }


def git(*argumente: str) -> str:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", *argumente],  # noqa: S607 - Programmname fest verdrahtet
        cwd=WURZEL, capture_output=True, text=True, check=True).stdout


def messe_dateien() -> list[str]:
    return [pfad for pfad in git("ls-files", "-z").split("\0") if pfad]


def messe_python_zeilen(dateien: list[str]) -> int:
    return sum((WURZEL / pfad).read_bytes().count(b"\n")
               for pfad in dateien if pfad.endswith(".py"))


def messe_struktur(dateien: list[str]) -> dict[str, int]:
    """Zählt Python-, Test- und JavaScript-Dateien wie in Abschnitt 4.3."""
    python_dateien = [pfad for pfad in dateien if pfad.endswith(".py")]
    return {
        "python_dateien": len(python_dateien),
        "testdateien": sum(1 for pfad in python_dateien
                           if pfad.split("/")[0] == "tests"),
        "js": sum(1 for pfad in dateien if pfad.endswith(".js")),
        "mjs": sum(1 for pfad in dateien if pfad.endswith(".mjs")),
    }


def vergleiche(dossier: dict[str, int], ist: dict[str, int]) -> list[str]:
    """Liefert je abweichender Kennzahl eine Meldung."""
    return [
        f"{NAMEN[schluessel]}: Dossier {dossier[schluessel]}, "
        f"gemessen {ist[schluessel]}"
        for schluessel in ist
        if dossier.get(schluessel) != ist[schluessel]
    ]


def vergleiche_coverage(dossier: dict[str, float],
                        ist: dict[str, float]) -> list[str]:
    """Meldet abweichende Statements und Prozentwerte.

    Unter Windows gilt 0,1 Prozentpunkte Toleranz: Der CI-Runner trifft
    einzelne Zeilen anders als der lokale Messrechner. Der Linux-Wert wird
    im selben CI-Lauf gemessen und bleibt exakt (0,005).
    """
    toleranz = WINDOWS_TOLERANZ if sys.platform == "win32" else 0.005
    abweichungen = []
    if dossier["statements"] != ist["statements"]:
        abweichungen.append(
            f"Statements: Dossier {int(dossier['statements'])}, "
            f"gemessen {int(ist['statements'])}")
    for schluessel, name in (("prozent", coverage_label()),
                             ("kern_prozent",
                              "Coverage der vier Kernmodule zusammen")):
        if abs(dossier[schluessel] - ist[schluessel]) > toleranz:
            abweichungen.append(
                f"{name}: Dossier {dossier[schluessel]:.2f} %, "
                f"gemessen {ist[schluessel]:.2f} %")
    return abweichungen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--junit",
        help="JUnit-Bericht des pytest-Laufs (z. B. artifacts/pytest/junit.xml)",
    )
    parser.add_argument(
        "--coverage",
        help="Coverage-JSON des Coverage-Jobs (z. B. artifacts/coverage/coverage.json)",
    )
    args = parser.parse_args(argv)
    if not args.junit and not args.coverage:
        parser.error("--junit oder --coverage angeben")
    text = DOSSIER.read_text(encoding="utf-8")
    abweichungen: list[str] = []
    geprueft: list[str] = []
    if args.junit:
        dateien = messe_dateien()
        ist = {
            "tests": bestandene_aus_junit(Path(args.junit)),
            "python_zeilen": messe_python_zeilen(dateien),
            "dateien": len(dateien),
        }
        abweichungen += vergleiche(dossier_zahlen(text), ist)
        struktur = messe_struktur(dateien)
        abweichungen += vergleiche(dossier_struktur(text), struktur)
        geprueft.append(f"{ist['tests']} Tests, {ist['python_zeilen']} "
                        f"Python-Zeilen, {ist['dateien']} Dateien")
        geprueft.append(f"{struktur['python_dateien']} Python-Dateien, "
                        f"{struktur['testdateien']} Testdateien, "
                        f"{struktur['js']}/{struktur['mjs']} JS/MJS")
    if args.coverage:
        ist_coverage = messe_coverage(Path(args.coverage))
        abweichungen += vergleiche_coverage(dossier_coverage(text), ist_coverage)
        geprueft.append(f"{int(ist_coverage['statements'])} Statements, "
                        f"{ist_coverage['prozent']:.2f} % Coverage, "
                        f"{ist_coverage['kern_prozent']:.2f} % Kern")
    if abweichungen:
        print("Dossier-Zahlen weichen ab:", file=sys.stderr)
        for zeile in abweichungen:
            print(f"  - {zeile}", file=sys.stderr)
        return 1
    print("Dossier-Zahlen OK: " + ", ".join(geprueft) + ".")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
