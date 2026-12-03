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
