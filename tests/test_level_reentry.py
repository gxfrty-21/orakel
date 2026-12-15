from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from orakel.kern.backtest import backtest
from orakel.config import RisikoGrenzen
from orakel.kern.strategies import Signalplan, kandidaten, strategien


def level_kerzen(n: int = 40) -> pd.DataFrame:
    """Leichter H1-Aufwärtstrend; das Tief der letzten fünf Kerzen liegt stets unter dem Bar.

    Damit berührt keine Ruhigkerze das Level. Erst ein Absacker auf das
    N-Kerzen-Tief löst einen Einstieg aus.
    """
    i = np.arange(n, dtype=float)
    close = 100.0 + 0.1 * i
    return pd.DataFrame({
        "ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
        "open": close,
        "high": close + 1.0,
        "low": close - 0.5,
        "close": close,
        "volume": [100.0] * n,
    })


def mit_h1_raster(cfg):
    cfg._d.setdefault("basis", {})["richter_zeitrahmen"] = "H1"
    cfg._d["research"].update({
        "level_reentry_lookback": [5],
        "level_reentry_stop_puffer_pct": [0.01],
        "level_reentry_abstand_atr": [1.0],
    })
    return cfg


def parameter() -> dict:
    return {"lookback": 5, "stop_puffer_pct": 0.01, "abstand_atr": 1.0}


def absacker(df: pd.DataFrame, bar: int, tief: float) -> None:
    """Berührung an ``bar`` mit Schluss auf dem normalen Aufwärtstrend."""
    df.loc[bar, "low"] = tief
    df.loc[bar, "high"] = df.loc[bar, "close"] + 0.3


def test_level_reentry_kauft_an_der_unterstuetzung_mit_stop_und_ziel(cfg):
    df = level_kerzen()
    # Level unten bei Bar 10 ist 100.5; Bar 15 unterschreitet es und schliesst darüber.
    absacker(df, 15, 100.4)

    plan = strategien(mit_h1_raster(cfg))["level_reentry"].signale(df, parameter())

    assert isinstance(plan, Signalplan)
    assert plan.reentry_sperre is False
    assert np.all(plan.ziel[:15] == 0.0)
    assert plan.ziel[15] == 1.0
    assert plan.stop[15] == pytest.approx(100.4 * 0.99)
    assert plan.ziel[16] == 1.0
    assert plan.stop[16] == pytest.approx(100.4 * 0.99)  # Stop wird mitgetragen
    assert np.all(np.isnan(plan.stop[:15]))


def test_level_reentry_ohne_bestaetigung_kein_signal(cfg):
    df = level_kerzen()
    # Berührung, aber der Schluss bleibt unter dem Level.
    df.loc[15, ["high", "low", "close"]] = [101.6, 100.4, 100.3]

    plan = strategien(mit_h1_raster(cfg))["level_reentry"].signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_level_reentry_ziel_beendet_die_position(cfg):
    df = level_kerzen()
    absacker(df, 15, 100.4)
    # Schluss auf dem oberen Level (102.4 aus Bar 14).
    df.loc[17, ["high", "low", "close"]] = [102.6, 101.5, 102.5]

    plan = strategien(mit_h1_raster(cfg))["level_reentry"].signale(df, parameter())

    assert plan.ziel[15] == 1.0
    assert plan.ziel[16] == 1.0
    assert plan.ziel[17] == 0.0
    assert np.isnan(plan.stop[17])  # Stop nur an Bars mit positivem Ziel


def test_level_reentry_nach_stop_erst_am_naechsten_level(cfg):
    df = level_kerzen()
    absacker(df, 15, 100.4)
    # Bar 16 reisst den Stop (100.4 * 0.99 = 99.396).
    df.loc[16, ["low", "close"]] = [99.0, 100.5]
    # Bar 23 berührt das neue Level 101.3; das liegt weniger als ein ATR
    # vom gescheiterten Level 100.5 entfernt und bleibt gesperrt.
    absacker(df, 23, 100.4)
    # Danach ein klar tieferes Level bei 94; Bar 25 bestätigt es.
    df.loc[24:28, ["open", "high", "low", "close"]] = [94.5, 95.0, 94.0, 94.5]

    plan = strategien(mit_h1_raster(cfg))["level_reentry"].signale(df, parameter())

    assert plan.ziel[16] == 0.0
    assert plan.ziel[23] == 0.0  # gleiches Umfeld nach dem Stop: gesperrt
    assert plan.ziel[25] == 1.0  # nächstes Level, mehr als ein ATR entfernt
    assert plan.stop[25] == pytest.approx(94.0 * 0.99)


def test_level_reentry_levelbruch_beendet_und_sperrt_das_level(cfg):
    df = level_kerzen()
    absacker(df, 15, 100.4)
    # Schluss unter dem Level, aber über dem Stop: Ausstieg über den Levelbruch.
    df.loc[16, ["low", "close"]] = [100.3, 100.4]
    # Bar 23 berührt mit 101.3 ein Level, das weniger als ein ATR entfernt ist.
    absacker(df, 23, 100.4)

    plan = strategien(mit_h1_raster(cfg))["level_reentry"].signale(df, parameter())

    assert plan.ziel[15] == 1.0
    assert plan.ziel[16] == 0.0
    assert np.isnan(plan.stop[16])
    assert plan.ziel[23] == 0.0  # gescheitertes Level sperrt die Nähe


def test_level_reentry_nach_ziel_hebt_die_levelsperre_auf(cfg):
    df = level_kerzen()
    absacker(df, 15, 100.4)
    df.loc[16, ["low", "close"]] = [99.0, 100.5]  # Stop, Level 100.5 gescheitert
    # Tieferes Level 95.5: Bar 18 steigt ein (Abstand 5 > ein ATR).
    df.loc[17:19, ["open", "high", "low", "close"]] = [96.0, 97.0, 95.5, 96.0]
    # Bar 20 erreicht das Ziel 102.6 und hebt die Sperre auf.
    df.loc[20, ["open", "high", "low", "close"]] = [102.0, 103.5, 102.0, 103.0]
    # Ruhige Bars, danach Bar 25 auf dem alten Niveau (99), nur 1.5 vom
    # gescheiterten Level 100.5 entfernt: ohne Aufhebung gesperrt.
    df.loc[21:24, ["open", "high", "low", "close"]] = [100.0, 101.0, 99.0, 100.0]
    df.loc[25, ["open", "high", "low", "close"]] = [100.0, 100.5, 98.8, 100.0]

    plan = strategien(mit_h1_raster(cfg))["level_reentry"].signale(df, parameter())

    assert plan.ziel[18] == 1.0
    assert plan.ziel[20] == 0.0  # Ziel: Sperre wird aufgehoben
    assert plan.ziel[25] == 1.0
    assert plan.stop[25] == pytest.approx(98.8 * 0.99)


def test_level_reentry_wird_erst_im_h1_raster_aktiv(cfg):
    assert "level_reentry" not in strategien(cfg)
    mit_raster = mit_h1_raster(cfg)
    assert "level_reentry" in strategien(mit_raster)
    assert "level_reentry" in strategien(mit_raster, zeitrahmen="H1")
    assert any(s.name == "level_reentry" for s, _ in kandidaten(mit_raster))

    mit_raster._d["basis"]["richter_zeitrahmen"] = "M15"
    assert "level_reentry" not in strategien(mit_raster)
    assert "level_reentry" not in strategien(mit_raster, zeitrahmen="H1")


def test_level_reentry_plan_wird_zur_folgekerze_ausgefuehrt(cfg):
    df = level_kerzen()
    absacker(df, 15, 100.4)
    cfg = mit_h1_raster(cfg)
    plan = strategien(cfg)["level_reentry"].signale(df, parameter())

    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))

    assert erg.trades
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[16])[:19]
