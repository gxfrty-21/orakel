from __future__ import annotations

import json

import pandas as pd
import pytest

from orakel.config import RisikoGrenzen
from orakel.kern.data import synthetische_kerzen
from orakel.kern.db import Facts
from orakel.strategiebericht import (
    _kennzahl,
    erstelle_bericht,
    kaufen_halten_pct,
    rendere_markdown,
    schreibe_bericht,
)


@pytest.fixture(scope="module")
def bericht(tmp_path_factory):
    from orakel.config import Config

    daten = {
        "basis": {
            "start_kapital": 100000.0, "waehrung": "USD", "zeitzone": "Europe/Zurich",
            "daten_ordner": "daten", "vault_ordner": "vault", "db_pfad": "orakel.db",
            "datenquelle": "synthetisch", "bars_pro_jahr": 24960,
        },
        "risiko": {
            "risk_per_trade_pct": 1.0, "max_drawdown_pct": 10.0, "max_open_positions": 15,
            "max_daily_loss_pct": 10.0, "max_gross_exposure_pct": 100.0,
            "max_position_pct": 20.0, "min_cash_pct": 10.0, "max_correlation": 0.85,
            "correlation_lookback": 60, "atr_stop_multiple": 2.0,
        },
        "kosten": {"commission_per_share": 0.0, "min_commission": 0.0, "slippage_bps": 0.0},
        "daten": {"min_kerzen": 100, "max_luecke_pct": 5.0, "max_sprung_pct": 25.0,
                  "max_alter_tage": 5},
        "validierung": {
            "train_anteil": 0.7, "walk_forward_fenster": 3, "holdout_anteil": 0.15,
            "min_fold_bars": 50, "min_fold_profitabel": 0.6, "min_train_trades": 5,
            "min_walk_forward_trades": 5, "min_holdout_trades": 5,
            "monte_carlo_laeufe": 30, "zufallslaeufe": 3, "min_profit_factor": 1.15,
            "min_sharpe": 0.3, "max_drawdown_oos_pct": 10.0, "min_robustheit": 0.5,
            "max_zufall_p": 0.10,
        },
        "research": {
            "ema_fast": [10, 20], "ema_slow": [50], "donchian": [20],
            "rsi_buy": [30], "rsi_exit": [65], "roc_period": [20],
        },
    }
    daten["basis"]["db_pfad"] = str(tmp_path_factory.mktemp("bericht") / "orakel.db")
    config = Config(daten, None)
    df = synthetische_kerzen("TEST", kerzen=700, seed=5)
    return erstelle_bericht(
        {"TEST": df}, config, RisikoGrenzen.aus_config(config),
        quelle="synthetisch (Test)", commit="0" * 40,
        db=Facts(config.db_pfad), lauf="test",
    )


def test_strategie_bericht_liest_den_richter_zeitrahmen(cfg, tmp_path, monkeypatch):
    import argparse

    from orakel import __main__ as cli
    from orakel.kern.data import synthetische_kerzen
    from orakel.kern.db import Facts
    import orakel.strategiebericht as strategiebericht

    cfg._d["basis"]["richter_zeitrahmen"] = "H1"
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(
        "TEST", "H1",
        synthetische_kerzen("TEST", kerzen=50, seed=2, timeframe_minuten=60),
    )
    db.kerzen_speichern_df("TEST", "M15", synthetische_kerzen("TEST", kerzen=700, seed=3))
    aufruf = {}

    def fake_bericht(daten, config, grenzen, *, quelle, commit, db, lauf):
        aufruf["daten"] = daten
        aufruf["config"] = config
        return {"zusammenfassung": {
            "kandidaten": 0, "bestanden": 0, "abgelehnt": 0,
            "ohne_ausreichende_daten": 0,
        }}

    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    monkeypatch.setattr(strategiebericht, "erstelle_bericht", fake_bericht)
    monkeypatch.setattr(
        strategiebericht, "schreibe_bericht",
        lambda _bericht, _ordner: (tmp_path / "out.json", tmp_path / "out.md"),
    )
    args = argparse.Namespace(config="unbenutzt", db=None, quelle="Test",
                              symbol=None, ausgabe=str(tmp_path / "out"))

    assert cli.cmd_strategie_bericht(args) == 0
    # 50 H1-Bars liegen über der skalierten Grenze (25), aber unter der rohen
    # M15-Grenze (100); die Auswahl muss trotzdem H1 statt M15 verwenden.
    assert len(aufruf["daten"]["TEST"]) == 50
    assert aufruf["config"].bars_pro_jahr == 6240
    assert aufruf["config"]["daten"]["min_kerzen"] == 25
    assert cfg.bars_pro_jahr == 24960
    assert cfg["daten"]["min_kerzen"] == 100


def test_bericht_nennt_den_h1_zeitrahmen_in_json_und_markdown(cfg, tmp_path):
    cfg._d["basis"]["richter_zeitrahmen"] = "H1"
    urteil_cfg = cfg.fuer_zeitrahmen("H1")
    df = synthetische_kerzen("TEST", kerzen=700, seed=5, timeframe_minuten=60)

    bericht = erstelle_bericht(
        {"TEST": df}, urteil_cfg, RisikoGrenzen.aus_config(urteil_cfg),
        quelle="synthetisch (H1-Test)", commit="0" * 40,
        db=Facts(cfg.db_pfad), lauf="h1-test",
    )
    assert bericht["zeitrahmen"] == "H1"

    json_pfad, md_pfad = schreibe_bericht(bericht, tmp_path / "out")
    assert json.loads(json_pfad.read_text(encoding="utf-8"))["zeitrahmen"] == "H1"
    assert "Zeitrahmen: **H1**" in md_pfad.read_text(encoding="utf-8")


def test_bericht_friert_kandidaten_ohne_validierung_ein(cfg):
    db = Facts(cfg.db_pfad)
    df = synthetische_kerzen("TEST", kerzen=700, seed=7)
    db.kerzen_speichern_df("TEST", "M15", df)

    bericht = erstelle_bericht(
        {"TEST": df}, cfg, RisikoGrenzen.aus_config(cfg),
        quelle="Test", commit="0" * 40, db=db, lauf="L1",
    )

    kandidaten = db.schatten_kandidaten()
    assert len(kandidaten) == len(bericht["kandidaten"]) == 5
    assert all(k["validierung_id"] is None for k in kandidaten)
    assert all(k["herkunft"] == "bericht" for k in kandidaten)
    assert bericht["zusammenfassung"]["schattenkandidaten"] == 5
    assert bericht["zusammenfassung"]["schattenfehler"] == 0
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0] == 0

    zweit = erstelle_bericht(
        {"TEST": df}, cfg, RisikoGrenzen.aus_config(cfg),
        quelle="Test", commit="0" * 40, db=db, lauf="L2",
    )

    assert len(db.schatten_kandidaten()) == 5
    assert zweit["zusammenfassung"]["schattenkandidaten"] == 5


def test_kaufen_halten_rechnet_ueber_den_zeitraum():
    df = pd.DataFrame({"ts": ["a", "b", "c"], "close": [100.0, 110.0, 120.0]})

    assert kaufen_halten_pct(df, 0, 3) == 20.0
    assert kaufen_halten_pct(df, 1, 3) == pytest.approx(9.09, abs=0.01)
    assert kaufen_halten_pct(df, 3, 3) == 0.0


def test_bericht_enthaelt_jede_strategie_mit_holdout(bericht):
    strategien = [e["strategie"] for e in bericht["kandidaten"]]

    assert sorted(strategien) == ["donchian", "ema_cross", "momentum", "rsi_reversion",
                                  "trend_regime"]
    for eintrag in bericht["kandidaten"]:
        assert eintrag["urteil"] in {"bestanden", "abgelehnt", "zu wenig Daten"}
        assert "kennzahlen" in eintrag["holdout"]
        assert "kaufen_halten_pct" in eintrag["walk_forward"]
        assert "kaufen_halten_pct" in eintrag["entwicklung"]
        assert eintrag["parameterkombinationen"] >= 1


def test_zusammenfassung_zaehlt_dieselben_kandidaten(bericht):
    z = bericht["zusammenfassung"]

    assert z["kandidaten"] == len(bericht["kandidaten"])
    assert z["bestanden"] + z["abgelehnt"] + z["ohne_ausreichende_daten"] == z["kandidaten"]
    assert z["parameterkombinationen"] == sum(
        e["parameterkombinationen"] for e in bericht["kandidaten"])


def test_p_wert_bonferroni_ist_nie_groesser_als_eins(bericht):
    for eintrag in bericht["kandidaten"]:
        p = eintrag["zufall_p_wert_bonferroni"]
        if p is not None:
            assert 0.0 <= p <= 1.0


def test_kostentest_rechnet_vier_stufen_und_kontrolliert_einfach(bericht):
    mit_stufen = 0
    for eintrag in bericht["kandidaten"]:
        stufen = eintrag["kosten_stress"]
        if not stufen:
            # Ohne gewaehlten Parameter gibt es keine Testfenster; der Bericht
            # erfindet dann keine Kostentest-Zeile.
            assert eintrag["parameter"] == {}
            continue
        mit_stufen += 1
        assert [stufe["faktor"] for stufe in stufen] == [1.0, 2.0, 4.0, 8.0]
        einfach = stufen[0]
        # Der Faktor 1.0 ist die Kontrolle: Er muss die normalen Zahlen treffen.
        assert einfach["walk_forward"]["netto"] == pytest.approx(
            _kennzahl(eintrag, "walk_forward", "netto") or 0.0, abs=0.02)
        assert einfach["holdout"]["netto"] == pytest.approx(
            (eintrag["holdout"]["kennzahlen"] or {}).get("netto") or 0.0, abs=0.02)
        for abschnitt, quelle in (
            ("walk_forward", eintrag["walk_forward"]["kennzahlen"] or {}),
            ("holdout", eintrag["holdout"]["kennzahlen"] or {}),
        ):
            for name in ("profit_factor", "rendite_pct"):
                erwartet = quelle.get(name)
                if erwartet is None:
                    assert einfach[abschnitt][name] is None
                else:
                    assert einfach[abschnitt][name] == pytest.approx(
                        float(erwartet), abs=0.01)
    assert mit_stufen >= 1


def test_kostentest_senkt_das_holdout_netto_bei_achtfachen_kosten(bericht):
    for eintrag in bericht["kandidaten"]:
        stufen = {stufe["faktor"]: stufe for stufe in eintrag["kosten_stress"]}
        if 1.0 not in stufen or stufen[1.0]["holdout"]["trades"] == 0:
            continue
        assert stufen[8.0]["holdout"]["netto"] <= stufen[1.0]["holdout"]["netto"] + 0.01


def test_markdown_nennt_kostentest_und_einordnung(bericht):
    text = rendere_markdown(bericht)

    assert "## Kostentest" in text
    assert "8×" in text
    assert "messbaren Kandidaten" in text
    assert "WF Gebühren" in text
    assert "Robustheitslesung" in text
    assert "Kaufen" not in text or "K&H" in text
    assert "Bonferroni" in text
    assert "keine Marktaussage" in text
    assert "Schattenbuch" in text
    for eintrag in bericht["kandidaten"]:
        assert eintrag["strategie"] in text


def test_schreibe_bericht_legt_json_und_markdown_ab(bericht, tmp_path):
    json_pfad, md_pfad = schreibe_bericht(bericht, tmp_path / "out")

    assert json_pfad.exists() and md_pfad.exists()
    assert '"schema": "strategie-bericht.v1"' in json_pfad.read_text(encoding="utf-8")
    assert md_pfad.read_text(encoding="utf-8").startswith("# Strategie-Bericht")
