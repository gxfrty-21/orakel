"""Tests für die Mehrfachtest-Auswertung im Sammelbericht."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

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


def test_mehrfachtest_familie_152_ist_konservativ():
    ergebnis = MODUL.mehrfachtest_familie(P_WERTE, 0.10, 152)

    assert ergebnis["familie"] == 152
    assert ergebnis["gemessene_p_werte"] == 34
    assert ergebnis["fehlende_p_werte"] == 118
    assert ergebnis["tests"] == 152
    assert ergebnis["holm_bestanden"] == 17
    assert ergebnis["bh_bestanden"] == 17
    assert ergebnis["holm_schwelle"] == 0.10 / 152
    assert ergebnis["methode"] == "fehlende_p_als_1"
    assert ergebnis["vollstaendig"] is False
    assert ergebnis["untere_schranke"] is True


def test_mehrfachtest_familie_ohne_fehlende_ist_gleich():
    klein = MODUL.mehrfachtest(P_WERTE, 0.10)
    familie = MODUL.mehrfachtest_familie(P_WERTE, 0.10, 34)

    assert familie["fehlende_p_werte"] == 0
    assert familie["holm_bestanden"] == klein["holm_bestanden"]
    assert familie["bh_bestanden"] == klein["bh_bestanden"]


def test_mehrfachtest_familie_zu_klein_ist_fehler():
    with pytest.raises(ValueError):
        MODUL.mehrfachtest_familie(P_WERTE, 0.10, 33)


def test_mehrfachtest_zusammenfassung_enthaelt_familie():
    ergebnis = MODUL.mehrfachtest_zusammenfassung(P_WERTE, 0.10, 152, 20)

    assert ergebnis["tests"] == 34
    assert ergebnis["parameterkombinationen"] == 152
    assert ergebnis["zufallslaeufe"] == 20
    assert ergebnis["familie"]["familie"] == 152
    assert ergebnis["familie"]["methode"] == "fehlende_p_als_1"


def test_mehrfachtest_abschnitt_zeigt_beide_familien():
    mehrfach = MODUL.mehrfachtest_zusammenfassung(P_WERTE, 0.10, 152, 20)
    text = "\n".join(MODUL.mehrfachtest_abschnitt(mehrfach))

    assert "| 34 gemessene p-Werte | 34 | 17 | 21 |" in text
    assert "| 152 Kombinationen (fehlende p = 1) | 152 | 17 | 17 |" in text
    assert "Über alle 152 Kombinationen" in text


def test_mehrfachtest_abschnitt_ohne_p_werte_ist_leer():
    assert MODUL.mehrfachtest_abschnitt(MODUL.mehrfachtest([], 0.10)) == []


def _bericht_fuer_markdown(mehrfach: dict) -> dict:
    """Minimaler Bericht, der den Markdown-Renderer ohne Datenbank trägt."""
    return {
        "datenquelle": "Testdaten",
        "stand": "2026-12-13",
        "zusammenfassung": {
            "symbole": 1,
            "strategien": 1,
            "kandidaten": 1,
            "bestanden": 0,
            "abgelehnt": 1,
            "holdout_positiv": 0,
            "holdout_schlaegt_kaufen_halten": 0,
            "je_strategie": [{
                "strategie": "ema_cross",
                "kandidaten": 1,
                "bestanden": 0,
                "holdout_positiv": 0,
                "holdout_mit_zahlen": 0,
                "holdout_schlaegt_kaufen_halten": 0,
                "achtfach_holdout_positiv": 0,
                "walk_forward_trades": 0,
            }],
            "mehrfachtest": mehrfach,
        },
        "kandidaten": [{
            "strategie": "ema_cross",
            "symbol": "AAPL",
            "parameter": None,
            "urteil": "abgelehnt",
            "gruende": [],
            "holdout": {
                "kennzahlen": {
                    "trades": 0,
                    "rendite_pct": None,
                    "profit_factor": None,
                    "zeit_im_markt_pct": None,
                },
                "kaufen_halten_pct": None,
                "mehrwert_gegen_kaufen_halten_pct": None,
            },
            "walk_forward": {
                "kennzahlen": {"trades": 0},
                "fenster_bestanden_pct": 0,
            },
            "beschreibung": "Teststrategie",
            "kosten_stress": [],
        }],
    }


def test_rendere_markdown_zeigt_den_mehrfachtest_abschnitt():
    mehrfach = MODUL.mehrfachtest_zusammenfassung(P_WERTE, 0.10, 152, 20)
    text = MODUL.rendere_markdown(_bericht_fuer_markdown(mehrfach))

    assert "## Mehrfachtest" in text
    assert "zählen **34** p-Werte" in text
    assert "**152** Parameterkombinationen" in text
    assert "| 34 gemessene p-Werte | 34 | 17 | 21 |" in text
    assert "| 152 Kombinationen (fehlende p = 1) | 152 | 17 | 17 |" in text
    assert "BH (q = 0.10): **21 von 34**" in text
    assert "Über alle 152 Kombinationen" in text
    assert "untere Schranke" in text


def test_rendere_markdown_ohne_p_werte_hat_keinen_mehrfachtest():
    leer = MODUL.mehrfachtest([], 0.10)
    text = MODUL.rendere_markdown(_bericht_fuer_markdown(leer))

    assert "## Mehrfachtest" not in text


def test_mehrfachtest_tabelle_zeigt_beide_familien():
    mehrfach = MODUL.mehrfachtest(P_WERTE, 0.10)
    mehrfach["familie"] = MODUL.mehrfachtest_familie(P_WERTE, 0.10, 152)

    zeilen = MODUL.mehrfachtest_tabelle(mehrfach)

    assert zeilen[2] == "| 34 gemessene p-Werte | 34 | 17 | 21 |"
    assert zeilen[3] == "| 152 Kombinationen (fehlende p = 1) | 152 | 17 | 17 |"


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


def test_mehrfachtest_satz_nennt_die_152er_schranke():
    text = MODUL.mehrfachtest_satz({
        "tests": 34,
        "parameterkombinationen": 152,
        "zufallslaeufe": 20,
        "holm_schwelle": 0.10 / 34,
        "holm_bestanden": 17,
        "bh_bestanden": 21,
        "familie": {
            "familie": 152,
            "holm_bestanden": 17,
            "bh_bestanden": 17,
        },
    })

    assert "Über alle 152 Kombinationen" in text
    assert "Holm 17" in text
    assert "BH 17" in text
    assert "untere Schranke" in text
    assert "keine Holdout-p-Werte" in text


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
