"""Tests für die Mehrfachtest-Auswertung im Sammelbericht."""
from __future__ import annotations

import importlib.util
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "strategiensatz_pruefung", WURZEL / "scripts" / "strategiensatz_pruefung.py"
)
assert SPEC is not None and SPEC.loader is not None
MODUL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODUL)

P_WERTE = (
    [0.0] * 17
    + [0.05] * 4
    + [0.10] * 3
    + [0.15, 0.20, 0.25, 0.25, 0.25, 0.30, 0.40, 0.50, 0.60, 1.0]
)


def test_mehrfachtest_zaehlt_holm_und_bh():
    ergebnis = MODUL.mehrfachtest(P_WERTE, 0.10)

    assert ergebnis["tests"] == 34
    assert ergebnis["holm_bestanden"] == 17
    assert ergebnis["bh_bestanden"] == 21
    assert ergebnis["holm_schwelle"] == 0.10 / 34


def test_mehrfachtest_ohne_p_werte():
    ergebnis = MODUL.mehrfachtest([], 0.10)

    assert ergebnis == {
        "tests": 0,
        "alpha": 0.10,
        "holm_schwelle": None,
        "holm_bestanden": 0,
        "bh_bestanden": 0,
    }


def test_mehrfachtest_alle_bestehen():
    ergebnis = MODUL.mehrfachtest([0.001, 0.002], 0.10)

    assert ergebnis["tests"] == 2
    assert ergebnis["holm_bestanden"] == 2
    assert ergebnis["bh_bestanden"] == 2


def test_mehrfachtest_satz_nennt_die_p_0_grenze():
    text = MODUL.mehrfachtest_satz({
        "tests": 34,
        "parameterkombinationen": 152,
        "zufallslaeufe": 20,
        "holm_schwelle": 0.10 / 34,
    })

    assert "nur p = 0" in text
    assert "34 p-Tests" in text
    assert "152 Kombinationen" in text


def test_mehrfachtest_satz_bleibt_bei_teilauswertung_korrekt():
    text = MODUL.mehrfachtest_satz({
        "tests": 1,
        "parameterkombinationen": 2,
        "zufallslaeufe": 20,
        "holm_schwelle": 0.10,
    })

    assert "nur p = 0" not in text
    assert "p-Werte bis 0.10" in text
    assert "1 p-Tests" in text
    assert "2 Kombinationen" in text
