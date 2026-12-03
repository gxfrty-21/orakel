from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

PFAD = Path(__file__).resolve().parents[1] / "scripts" / "pruefe_dossier_zahlen.py"
_spezifikation = importlib.util.spec_from_file_location("pruefe_dossier_zahlen", PFAD)
modul = importlib.util.module_from_spec(_spezifikation)
assert _spezifikation.loader is not None
_spezifikation.loader.exec_module(modul)

BEISPIEL = """| Tests | **884 bestanden**, 0 fehlgeschlagen, 0 übersprungen |
| Versionierte Dateien (Mess-Commit) | 313 |
| Python-Zeilen | 48.082 |
"""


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
