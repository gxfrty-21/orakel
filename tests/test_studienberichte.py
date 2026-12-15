"""Tests für die K&H-Referenzen in den beiden Studienberichten.

Beide Skripte weisen neben der rohen Marktrendite eine reine Deckel-Referenz
und die gedeckelte Referenz mit Zeit im Markt aus. Die Tests halten die
Trennung der beiden Zahlen fest.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL / "scripts"))


def _lade(name: str):
    spec = importlib.util.spec_from_file_location(
        name, WURZEL / "scripts" / f"{name}.py"
    )
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


LEVEL = _lade("level_reentry_pruefung")
DECKEL = _lade("deckel_festparameter")


def test_level_studie_weist_die_drei_kh_referenzen_aus(monkeypatch):
    fake = SimpleNamespace(
        parameter={"lookback": 20}, urteil="bestanden", gruende=[], erfuellt=[],
        holdout={
            "von": "a", "bis": "b", "bestanden": True, "gruende": [],
            "kennzahlen": {
                "trades": 5, "netto": 1.0, "rendite_pct": 10.0,
                "zeit_im_markt_pct": 25.0,
            },
            "kaufen_halten_pct": 20.0,
        },
        out_of_sample={"trades": 6, "netto": 2.0, "rendite_pct": 8.0},
        robustheit_anteil=0.5, zufall_p_wert=0.01, monte_carlo_dd_p95=3.0,
        walk_forward_bestanden=0.7, walk_forward_folds=[], holdout_ab="x",
    )
    monkeypatch.setattr(LEVEL, "beurteile_walk_forward", lambda *a, **k: fake)
    monkeypatch.setattr(LEVEL, "pruefe_holdout", lambda *a, **k: None)
    monkeypatch.setattr(LEVEL, "_kosten_stress", lambda *a, **k: [])

    eintrag = LEVEL.pruefe_symbol(
        pd.DataFrame({"ts": ["a", "b"], "close": [1.0, 2.0]}), "TEST",
        SimpleNamespace(name="level_reentry"),
        {"risiko": {"max_position_pct": 20.0}}, None, None,
    )

    # Roh: 20 %. Nur Deckel: 20 % × 20 % = 4 %. Mit Zeit: 4 % × 25 % = 1 %.
    assert eintrag["holdout"]["kaufen_halten_pct"] == 20.0
    assert eintrag["holdout"]["kaufen_halten_nur_deckel_pct"] == 4.0
    assert eintrag["holdout"]["kaufen_halten_gedeckelt_pct"] == 1.0
    assert eintrag["holdout"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"] == 6.0
    assert eintrag["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"] == 9.0


def test_deckel_studie_trennt_deckel_referenz_und_marktzeit():
    referenzen = DECKEL.holdout_referenzen(
        20.0, deckel_pct=20.0, zeit_im_markt_pct=50.0,
    )

    assert referenzen["kaufen_halten_pct"] == 20.0
    assert referenzen["kaufen_halten_nur_deckel_pct"] == 4.0
    assert referenzen["kaufen_halten_gedeckelt_pct"] == 2.0
    assert DECKEL.holdout_referenzen(
        20.0, deckel_pct=100.0, zeit_im_markt_pct=50.0,
    ) == {
        "kaufen_halten_pct": 20.0,
        "kaufen_halten_nur_deckel_pct": 20.0,
        "kaufen_halten_gedeckelt_pct": 10.0,
    }


def _level_bericht() -> dict:
    return {
        "strategie": "level_reentry",
        "datenquelle": "Test",
        "stand": "2026-12-14T00:00:00",
        "zusammenfassung": {
            "kandidaten": 1, "symbole": 1, "bestanden": 0, "abgelehnt": 1,
            "ohne_parameter": 0, "achtfach_holdout_positiv": 0,
            "schlaegt_kaufen_halten": 0,
            "schlaegt_kaufen_halten_nur_deckel": 1,
            "schlaegt_kaufen_halten_gedeckelt": 0,
            "walk_forward_trades": 5,
        },
        "kandidaten": [{
            "symbol": "TEST", "kerzen": 100, "parameter": {"lookback": 20},
            "walk_forward": {
                "trades": 5, "rendite_pct": 1.0, "profit_factor": 1.2,
                "max_drawdown_pct": 2.0,
            },
            "holdout": {
                "kennzahlen": {
                    "trades": 5, "rendite_pct": 1.0, "profit_factor": 1.1,
                },
                "kaufen_halten_pct": 10.0,
                "kaufen_halten_nur_deckel_pct": 2.0,
                "kaufen_halten_gedeckelt_pct": 1.0,
                "mehrwert_gegen_kaufen_halten_gedeckelt_pct": 0.0,
            },
            "urteil": "abgelehnt", "gruende": ["x"], "kosten_stress": [],
        }],
    }


def test_level_studie_rendert_die_referenzspalten():
    text = LEVEL.rendere_markdown(_level_bericht())

    assert "K&H nur Deckel %" in text
    assert "K&H gedeckelt %" in text
    assert "**1** nur mit Deckel" in text


def _deckel_bericht() -> dict:
    return {
        "stand": "2026-12-14T00:00:00",
        "quelle": "q.json",
        "ausgabe": "ausgabe",
        "datenquelle": "Test",
        "deckel": {
            "quelle": 20.0, "vergleich": 100.0,
            "namen": ["deckel_20", "deckel_100"],
        },
        "zusammenfassung": {
            "kandidaten": 1, "kandidaten_gesamt": 1,
            "rendite_mittel": {"deckel_20": 1.0, "deckel_100": 5.0},
            "faktor": 5.0,
            "schlaegt_kh": {"deckel_20": 0, "deckel_100": 1},
            "schlaegt_kh_nur_deckel": {"deckel_20": 1, "deckel_100": 1},
            "schlaegt_kh_gedeckelt": {"deckel_20": 0, "deckel_100": 0},
            "dd_ueber_10": {"deckel_20": 0, "deckel_100": 1},
            "gleiche_trades": 1, "reproduziert": 1, "wf_reproduziert": 1,
            "je_strategie": [{
                "strategie": "x", "kandidaten": 1,
                "rendite_mittel": {"deckel_20": 1.0, "deckel_100": 5.0},
                "schlaegt_kh": {"deckel_20": 0, "deckel_100": 1},
                "schlaegt_kh_nur_deckel": {"deckel_20": 1, "deckel_100": 1},
                "schlaegt_kh_gedeckelt": {"deckel_20": 0, "deckel_100": 0},
            }],
        },
        "kandidaten": [{
            "strategie": "x", "symbol": "TEST", "parameter": {"lookback": 20},
            "kaufen_halten_pct": 20.0, "delta_pct": 4.0, "gleiche_trades": True,
            "holdout": {
                "deckel_20": {
                    "trades": 5, "rendite_pct": 1.0, "max_drawdown_pct": 2.0,
                    "kaufen_halten_nur_deckel_pct": 4.0,
                    "kaufen_halten_gedeckelt_pct": 2.0,
                },
                "deckel_100": {
                    "trades": 5, "rendite_pct": 5.0, "max_drawdown_pct": 12.0,
                    "kaufen_halten_nur_deckel_pct": 20.0,
                    "kaufen_halten_gedeckelt_pct": 10.0,
                },
            },
        }],
    }


def test_deckel_studie_rendert_die_referenztabelle():
    text = DECKEL.rendere_markdown(_deckel_bericht())

    assert "### Referenzen für Kaufen und Halten" in text
    assert "| K&H nur Deckel | 1 | 1 |" in text
    assert "| K&H gedeckelt (Deckel × Zeit im Markt) | 0 | 0 |" in text
    assert "K&H nur Deckel 20 %" in text
    assert "K&H gedeckelt 20 %" in text


def test_schlaegt_referenz_zaehlt_die_rohe_referenz_pro_lauf():
    eintraege = [
        {"holdout": {"x": {"rendite_pct": 90.15, "kaufen_halten_pct": 57.99}}},
        {"holdout": {"x": {"rendite_pct": 25.02, "kaufen_halten_pct": 57.99}}},
    ]

    assert DECKEL.schlaegt_referenz(eintraege, "x", "kaufen_halten_pct") == 1


def test_schlaegt_referenz_zaehlt_nur_kandidaten_mit_zahlen():
    eintraege = [
        {"holdout": {"x": {"rendite_pct": 3.0, "marke": 2.0}}},
        {"holdout": {"x": {"rendite_pct": 1.0, "marke": 2.0}}},
        {"holdout": {"x": {"rendite_pct": None, "marke": 2.0}}},
        {"holdout": {"x": {"rendite_pct": 5.0, "marke": None}}},
    ]

    assert DECKEL.schlaegt_referenz(eintraege, "x", "marke") == 1
