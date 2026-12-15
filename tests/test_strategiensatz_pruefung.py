"""Tests für die Mehrfachtest-Auswertung im Sammelbericht."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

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


def _zaehl_eintrag(
    netto: float, mehrwert: float, gedeckelt: float | None,
    nur_deckel: float | None,
) -> dict:
    return {
        "strategie": "x",
        "urteil": "abgelehnt",
        "parameter": {},
        "holdout": {
            "kennzahlen": {"trades": 5, "netto": netto, "rendite_pct": 1.0},
            "mehrwert_gegen_kaufen_halten_pct": mehrwert,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": nur_deckel,
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": gedeckelt,
        },
        "walk_forward": {"kennzahlen": {"trades": 3}},
        "kosten_stress": [],
    }


def test_pruefe_symbol_nutzt_je_abschnitt_die_richtige_marktzeit(monkeypatch):
    fake = SimpleNamespace(
        parameter={"lookback": 20},
        urteil="bestanden", gruende=[], erfuellt=[],
        holdout={
            "von": "a", "bis": "b", "bestanden": True, "gruende": [],
            "kennzahlen": {"trades": 5, "netto": 1.0, "rendite_pct": 10.0,
                           "zeit_im_markt_pct": 25.0},
            "kaufen_halten_pct": 20.0,
        },
        out_of_sample={"trades": 6, "netto": 2.0, "rendite_pct": 8.0,
                       "zeit_im_markt_pct": 50.0},
        kaufen_halten_oos_pct=16.0,
        robustheit_anteil=0.5, zufall_p_wert=0.01, monte_carlo_dd_p95=3.0,
        walk_forward_bestanden=0.7, walk_forward_folds=[], holdout_ab="x",
    )
    monkeypatch.setattr(MODUL, "beurteile_walk_forward", lambda *a, **k: fake)
    monkeypatch.setattr(MODUL, "pruefe_holdout", lambda *a, **k: None)
    monkeypatch.setattr(MODUL, "_kosten_stress", lambda *a, **k: [])

    eintrag = MODUL.pruefe_symbol(
        pd.DataFrame({"close": [1.0, 2.0]}), "TEST",
        SimpleNamespace(name="ema_cross"),
        {"risiko": {"max_position_pct": 20.0}}, None, None,
    )

    # Walk-Forward: 16 % × 20 % × 50 % = 1.6; Holdout: 20 % × 20 % × 25 % = 1.0.
    assert eintrag["walk_forward"]["kaufen_halten_gedeckelt_pct"] == 1.6
    assert eintrag["holdout"]["kaufen_halten_gedeckelt_pct"] == 1.0
    # Ohne Zeit: 16 % × 20 % = 3.2 bzw. 20 % × 20 % = 4.0.
    assert eintrag["walk_forward"]["kaufen_halten_nur_deckel_pct"] == 3.2
    assert eintrag["holdout"]["kaufen_halten_nur_deckel_pct"] == 4.0
    assert eintrag["walk_forward"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"] == 4.8
    assert eintrag["holdout"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"] == 6.0
    assert eintrag["walk_forward"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"] == 6.4
    assert eintrag["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"] == 9.0


def test_fazit_bezichtigt_das_gate_nicht_falsch():
    kandidat = {
        "strategie": "ema_cross", "symbol": "TEST", "parameter": {},
        "urteil": "bestanden", "gruende": [],
        "holdout": {
            "kennzahlen": {"trades": 5, "netto": 1.0, "rendite_pct": -5.0},
            "kaufen_halten_pct": -10.0,
            "kaufen_halten_nur_deckel_pct": -2.0,
            "kaufen_halten_gedeckelt_pct": -1.0,
            "mehrwert_gegen_kaufen_halten_pct": 5.0,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": -3.0,
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": -4.0,
        },
        "robustheit_anteil": 0.5,
    }
    bericht = {
        "kandidaten": [kandidat],
        "zusammenfassung": {
            "bestanden": 1, "kandidaten": 1, "abgelehnt": 0,
            "holdout_schlaegt_kaufen_halten": 1,
            "holdout_schlaegt_kaufen_halten_nur_deckel": 0,
            "holdout_schlaegt_kaufen_halten_gedeckelt": 0,
            "holdout_positiv": 1,
        },
    }

    text = "\n".join(MODUL._fazit(bericht))

    assert "Bestanden: 1 von 1" in text
    assert "0 von 1" in text
    assert "nur mit Deckel sind es 0, roh 1" in text
    assert "Pflicht-Gate ist" not in text
    assert "Das ist kein Vorsprung gegen den gedeckelten Vergleich" in text


def test_fazit_nennt_roh_und_deckel_referenz_neben_gedeckelt():
    kandidat = {
        "strategie": "ema_cross", "symbol": "TEST",
        "parameter": {"fast": 10},
        "urteil": "abgelehnt", "gruende": [],
        "holdout": {
            "kennzahlen": {"trades": 5, "netto": 1.0, "rendite_pct": 10.0},
            "kaufen_halten_pct": 20.0,
            "kaufen_halten_nur_deckel_pct": 4.0,
            "kaufen_halten_gedeckelt_pct": 2.0,
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": 8.0,
        },
    }
    bericht = {
        "kandidaten": [kandidat],
        "zusammenfassung": {
            "bestanden": 0, "kandidaten": 1, "abgelehnt": 1,
            "holdout_schlaegt_kaufen_halten": 0,
            "holdout_schlaegt_kaufen_halten_nur_deckel": 1,
            "holdout_schlaegt_kaufen_halten_gedeckelt": 1,
            "holdout_positiv": 1,
        },
    }

    text = "\n".join(MODUL._fazit(bericht))

    assert "Roh schlagen 0 von 1" in text
    assert "die reine Deckel-Referenz 1 von 1" in text


def test_zusammenfassung_trennt_rohe_und_gedeckelte_benchmark():
    zusammenfassung = MODUL.zusammenfassung_strategie([
        _zaehl_eintrag(1.0, 2.0, -0.5, -3.0),
        _zaehl_eintrag(1.0, -1.0, 0.5, 3.0),
        _zaehl_eintrag(1.0, -1.0, None, None),
    ])

    assert zusammenfassung["holdout_schlaegt_kaufen_halten"] == 1
    assert zusammenfassung["holdout_schlaegt_kaufen_halten_nur_deckel"] == 1
    assert zusammenfassung["holdout_schlaegt_kaufen_halten_gedeckelt"] == 1
    assert zusammenfassung["mehrwert_mittel_pct"] == 0.0
