from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

PFAD = Path(__file__).resolve().parents[1] / "scripts" / "pruefe_dossier_zahlen.py"
_spezifikation = importlib.util.spec_from_file_location("pruefe_dossier_zahlen", PFAD)
modul = importlib.util.module_from_spec(_spezifikation)
assert _spezifikation.loader is not None
_spezifikation.loader.exec_module(modul)

BEISPIEL = """| Tests | **884 bestanden**, 0 fehlgeschlagen, 0 übersprungen |
| Statements gesamt (`orakel/` + `scripts/`) | 15.730 |
| Coverage gesamt (Linux/CI) | **77,31 %** |
| Coverage gesamt (Windows/lokal) | **77,34 %** |
| Coverage der vier Kernmodule zusammen | **93,71 %** |
| Versionierte Dateien (Mess-Commit) | 313 |
| Python-Dateien | 160 |
| Python-Zeilen | 48.082 |
| Testdateien | 80 |
| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | 20 / 12 |
"""


def _coverage_bericht(pfad: Path) -> Path:
    pfad.write_text(json.dumps({
        "totals": {"num_statements": 200, "missing_lines": 46},
        "files": {
            "orakel/kern/paper.py": {"summary": {
                "num_statements": 100, "missing_lines": 5}},
            "orakel/kern/risk.py": {"summary": {
                "num_statements": 50, "missing_lines": 5}},
            "orakel/kern/backtest.py": {"summary": {
                "num_statements": 50, "missing_lines": 0}},
            "orakel/kern/judge.py": {"summary": {
                "num_statements": 30, "missing_lines": 10}},
        },
    }), encoding="utf-8")
    return pfad


def test_liest_die_drei_kopfzahlen():
    assert modul.dossier_zahlen(BEISPIEL) == {
        "tests": 884, "python_zeilen": 48082, "dateien": 313,
    }


def test_meldet_jede_abweichung_einzeln():
    dossier = modul.dossier_zahlen(BEISPIEL)

    abweichungen = modul.vergleiche(
        dossier, {"tests": 885, "python_zeilen": 48082, "dateien": 314})

    assert len(abweichungen) == 2
    assert "Testzahl: Dossier 884, gemessen 885" in abweichungen
    assert "Versionierte Dateien: Dossier 313, gemessen 314" in abweichungen


def test_gleiche_zahlen_melden_nichts():
    dossier = modul.dossier_zahlen(BEISPIEL)

    assert modul.vergleiche(dossier, dossier) == []


def test_fehlende_angabe_ist_ein_fehler():
    with pytest.raises(ValueError, match="Python-Zeilen"):
        modul.dossier_zahlen("| Tests | **884 bestanden** |")


def test_liest_die_strukturzahlen():
    assert modul.dossier_struktur(BEISPIEL) == {
        "python_dateien": 160, "testdateien": 80, "js": 20, "mjs": 12,
    }


def test_zaehlt_die_struktur_aus_der_dateiliste():
    dateien = [
        "orakel/a.py", "orakel/b.py", "tests/test_a.py",
        "tests/fixtures/hilfe.py", "orakel/web/static/js/kern/x.js",
        "orakel/web/static/js/y.js", "scripts/werkzeug.mjs",
        "docs/README.md", "orakel/web/static/css/s.css",
    ]

    assert modul.messe_struktur(dateien) == {
        "python_dateien": 4, "testdateien": 2, "js": 2, "mjs": 1,
    }


def test_meldet_abweichende_strukturzahlen():
    abweichungen = modul.vergleiche(
        modul.dossier_struktur(BEISPIEL),
        {"python_dateien": 160, "testdateien": 81, "js": 21, "mjs": 12})

    assert abweichungen == [
        "Testdateien: Dossier 80, gemessen 81",
        "JavaScript-Dateien (.js): Dossier 20, gemessen 21",
    ]


def test_fehlende_strukturangabe_ist_ein_fehler():
    ohne_testdateien = BEISPIEL.replace("| Testdateien | 80 |\n", "")

    with pytest.raises(ValueError, match="Testdateien"):
        modul.dossier_struktur(ohne_testdateien)


def test_junit_zaehlt_uebersprungene_nicht_als_bestanden(tmp_path):
    bericht = tmp_path / "junit.xml"
    bericht.write_text(
        '<testsuites>'
        '<testsuite tests="10" failures="1" errors="0" skipped="2"/>'
        '<testsuite tests="5" failures="0" errors="1" skipped="0"/>'
        '</testsuites>',
        encoding="utf-8",
    )

    # 10 - 1 - 2 = 7, 5 - 1 = 4; die Summe der tests-Angaben (15) wäre falsch.
    assert modul.bestandene_aus_junit(bericht) == 11


def test_fehlender_junit_bericht_ist_ein_fehler(tmp_path):
    with pytest.raises(ValueError, match="JUnit-Bericht fehlt"):
        modul.bestandene_aus_junit(tmp_path / "fehlt.xml")


def test_liest_statements_und_beide_coverage_werte():
    werte = modul.dossier_coverage(BEISPIEL, "Coverage gesamt (Linux/CI)")

    assert werte == {"statements": 15730, "prozent": 77.31,
                     "kern_prozent": 93.71}


def test_nutzt_gemeinsame_windows_toleranz():
    assert modul.WINDOWS_TOLERANZ == 0.1


def test_meldet_coverage_abweichungen():
    dossier = modul.dossier_coverage(BEISPIEL, modul.coverage_label())

    abweichungen = modul.vergleiche_coverage(
        dossier, {"statements": 15731, "prozent": 77.50, "kern_prozent": 93.71})

    assert len(abweichungen) == 2
    assert "Statements: Dossier 15730, gemessen 15731" in abweichungen
    assert abweichungen[1] == (f"{modul.coverage_label()}: Dossier "
                              f"{dossier['prozent']:.2f} %, gemessen 77.50 %")


def test_coverage_bericht_liefert_statements_und_kern(tmp_path):
    werte = modul.messe_coverage(_coverage_bericht(tmp_path / "coverage.json"))

    # 200 Statements, 46 verfehlt -> 77,0 %; Kern 230 Statements, 20 verfehlt.
    assert werte == {"statements": 200, "prozent": 77.0, "kern_prozent": 91.3}


def test_fehlender_coverage_bericht_ist_ein_fehler(tmp_path):
    with pytest.raises(ValueError, match="Coverage-Bericht fehlt"):
        modul.messe_coverage(tmp_path / "fehlt.json")


def test_fehlendes_kernmodul_ist_ein_fehler(tmp_path):
    pfad = tmp_path / "coverage.json"
    pfad.write_text(json.dumps({
        "totals": {"num_statements": 10, "missing_lines": 1},
        "files": {},
    }), encoding="utf-8")

    with pytest.raises(ValueError, match="orakel/kern/paper.py"):
        modul.messe_coverage(pfad)
