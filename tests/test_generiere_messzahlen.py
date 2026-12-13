from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

PFAD = Path(__file__).resolve().parents[1] / "scripts" / "generiere_messzahlen.py"
_spezifikation = importlib.util.spec_from_file_location("generiere_messzahlen", PFAD)
modul = importlib.util.module_from_spec(_spezifikation)
sys.modules["generiere_messzahlen"] = modul
assert _spezifikation.loader is not None
_spezifikation.loader.exec_module(modul)


def _datei(statements: int, verfehlt: int, prozent: float) -> dict[str, float]:
    return {"num_statements": statements, "missing_lines": verfehlt,
            "percent_covered": prozent}


def _coverage(dateien: dict[str, dict[str, float]]) -> modul.Coverage:
    return modul.Coverage(0, 0.0, 0.0, dateien)


def test_formatiert_zahlen_und_prozente():
    assert modul.zahl(1321) == "1.321"
    assert modul.zahl(999) == "999"
    assert modul.prozent1(81.44) == "81,4"
    assert modul.prozent2(81.375) == "81,38"


def test_waehlt_niedrige_coverage_nach_regel():
    cov = _coverage({
        "orakel/kern/paper.py": _datei(100, 10, 90.0),
        "orakel/klein.py": _datei(10, 10, 0.0),
        "orakel/a.py": _datei(100, 100, 0.0),
        "orakel/b.py": _datei(100, 50, 50.0),
        "orakel/c.py": _datei(100, 39, 61.0),
        "orakel/d.py": _datei(100, 20, 80.0),
    })

    auswahl = modul.niedrige_zeilen(cov)

    pfade = [eintrag[0] for eintrag in auswahl]
    assert "orakel/kern/paper.py" not in pfade
    assert "orakel/klein.py" not in pfade
    assert pfade == ["orakel/a.py", "orakel/b.py", "orakel/c.py", "orakel/d.py"]


def test_liest_und_ersetzt_zeilen():
    text = "| Tests | **1.000 bestanden** |\n| Python-Zeilen | 10 |"
    neu = "| Tests | **1.321 bestanden** |"

    assert modul.pruefe_zeile(text, "| Tests | ", neu)
    ersetzt = modul.ersetze_zeile(text, "| Tests | ", neu)
    assert modul.pruefe_zeile(ersetzt, "| Tests | ", neu) == []


def test_ersetzt_und_prueft_tabelle():
    text = "| Datei | Zeilen |\n|---|---:|\n| `a.py` | 1 |\n\nEnde"
    block = "| Datei | Zeilen |\n|---|---:|\n| `a.py` | 2 |"

    assert modul.pruefe_block(text, "| Datei | Zeilen |", block)
    ersetzt = modul.ersetze_block(text, "| Datei | Zeilen |", block)
    assert modul.pruefe_block(ersetzt, "| Datei | Zeilen |", block) == []
    assert "| `a.py` | 2 |" in ersetzt


def test_coverage_tabelle_mit_toleranz():
    text = ("| Datei | Coverage | Statements | fehlende Zeilen |\n"
            "|---|---:|---:|---:|\n"
            "| `a.py` | 50,0 % | 100 | 50 |\n"
            "| `b.py` | 61,0 % | 100 | 39 |")
    soll = [("a.py", 50.0, 100, 50), ("b.py", 63.0, 100, 39)]

    assert modul.pruefe_coverage_block(text, modul.NIEDRIG_KOPF, soll, 2.0) == []
    assert modul.pruefe_coverage_block(text, modul.NIEDRIG_KOPF, soll, 0.5)


def test_meldet_unsortierte_coverage_tabelle():
    text = ("| Datei | Coverage | Statements | fehlende Zeilen |\n"
            "|---|---:|---:|---:|\n"
            "| `a.py` | 70,0 % | 100 | 30 |\n"
            "| `b.py` | 50,0 % | 100 | 50 |")
    soll = [("a.py", 70.0, 100, 30), ("b.py", 50.0, 100, 50)]

    fehler = modul.pruefe_coverage_block(text, modul.NIEDRIG_KOPF, soll, 2.0)

    assert any("sortiert" in meldung for meldung in fehler)


def test_prueft_und_schreibt_auswahlregel():
    assert modul._regel_pruefen(modul.REGEL_NEU) == []
    assert modul._regel_pruefen(modul.REGEL_ALT)
    assert modul._regel_schreiben(modul.REGEL_ALT) == modul.REGEL_NEU
    assert modul._regel_schreiben(modul.REGEL_NEU) == modul.REGEL_NEU


def test_zaehlt_markdown_dateien():
    dateien = ["README.md", "docs/A.md", "docs/B.markdown", "orakel/kern/paper.py"]

    werte = modul.struktur(dateien)

    assert werte["markdown"] == 2
    assert werte["python_dateien"] == 1


def test_messzahlen_nennen_markdown_zahl():
    werte = {"dateien": 3, "python_dateien": 1, "testdateien": 0,
             "python_zeilen": 10, "js": 0, "mjs": 0, "markdown": 2}

    zeilen = dict(modul._soll_zeilen(None, None, werte))

    assert zeilen["| Markdown-Dateien (Mess-Commit) | "] == (
        "| Markdown-Dateien (Mess-Commit) | 2 |")
