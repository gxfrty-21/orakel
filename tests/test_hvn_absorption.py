from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from orakel.kern.strategies import Signalplan, _hvn_zone, kandidaten, strategien


def hvn_kerzen(n: int = 160) -> pd.DataFrame:
    """Ruhiger Aufwärtstrend mit einem Volumen-Schwerpunkt um 100,4."""
    close = np.full(n, 101.0)
    return pd.DataFrame({
        "ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
        "open": close - 0.8,
        "high": close,
        "low": close - 1.0,
        "close": close,
        "volume": np.full(n, 100.0),
        "spread": np.full(n, 0.01),
    })


def mit_hvn_raster(cfg):
    cfg._d.setdefault("basis", {})["richter_zeitrahmen"] = "H1"
    cfg._d["research"].update({
        "hvn_profil_fenster": [20],
        "hvn_zone_atr": [0.75],
        "hvn_absorp_vol": [1.01],
        "hvn_imbalance_body": [0.55],
        "hvn_absorp_body": [0.50],
        "hvn_absorp_wick": [0.20],
        "hvn_setup_fenster": [5],
        "hvn_touch_fenster": [20],
        "hvn_min_touches": [2],
        "hvn_stop_puffer_atr": [0.25],
        "hvn_tp_r": [2.0],
        "hvn_max_hold": [3],
    })
    return cfg


def parameter() -> dict:
    return {
        "profil_fenster": 20,
        "zone_atr": 0.75,
        "absorp_vol": 1.01,
        "imbalance_body": 0.55,
        "absorp_body": 0.50,
        "absorp_wick": 0.20,
        "setup_fenster": 5,
        "touch_fenster": 20,
        "min_touches": 2,
        "stop_puffer_atr": 0.25,
        "tp_r": 2.0,
        "max_hold": 3,
    }


def setup(df: pd.DataFrame) -> None:
    """Bärischer Impuls in die Zone, dann Absorption an Bar 130."""
    df.loc[128, ["open", "high", "low", "close"]] = [101.5, 101.6, 100.2, 100.4]
    df.loc[130, ["open", "high", "low", "close", "volume"]] = [
        100.2, 100.8, 99.8, 100.5, 500.0,
    ]


def test_hvn_zone_ist_deterministisch_und_nutzt_nur_das_fenster():
    hoch = np.array([101.0] * 20 + [200.0])
    tief = np.array([100.0] * 20 + [1.0])
    volumen = np.array([100.0] * 20 + [1_000_000.0])

    zone = _hvn_zone(hoch, tief, volumen, 20, 20, 0.75)

    assert zone is not None
    assert zone[0] < zone[1]
    assert zone[1] <= 102.0  # Die Ausreisser-Kerze am Ende zählt nicht.


def test_hvn_absorption_kauft_mit_stop_und_ziel(cfg):
    df = hvn_kerzen()
    setup(df)
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert isinstance(plan, Signalplan)
    assert plan.reentry_sperre is False
    assert np.all(plan.ziel[:130] == 0.0)
    assert plan.ziel[130] == 1.0
    assert plan.stop[130] == pytest.approx(99.53928571428571)
    assert plan.ziel[131] == 1.0
    assert plan.stop[131] == pytest.approx(99.53928571428571)


def test_hvn_absorption_schmale_spanne_verfaelscht_docht_nicht(cfg):
    """Extrem schmale Spanne: der untere Docht bleibt 0,3 statt 0,000..."""
    df = hvn_kerzen()
    setup(df)
    low = 100.4
    open_ = low
    for _ in range(6):
        open_ = float(np.nextafter(open_, np.inf))
    close = open_
    for _ in range(4):
        close = float(np.nextafter(close, np.inf))
    high = close
    for _ in range(10):
        high = float(np.nextafter(high, np.inf))
    df.loc[130, ["open", "high", "low", "close", "volume"]] = [
        open_, high, low, close, 500.0,
    ]

    plan = strategien(mit_hvn_raster(cfg))["hvn_absorption"].signale(df, parameter())

    assert plan.ziel[130] == 1.0


def test_hvn_absorption_ziel_beendet_die_position(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[131, ["open", "high", "low", "close"]] = [100.6, 103.5, 100.5, 103.0]
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert plan.ziel[130] == 1.0
    assert plan.ziel[131] == 0.0
    assert np.isnan(plan.stop[131])


def test_hvn_absorption_ohne_volumenspike_kein_signal(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[130, "volume"] = 100.0
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_hvn_absorption_ohne_docht_kein_signal(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[130, ["open", "high", "low", "close"]] = [100.2, 100.8, 100.2, 100.5]
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_hvn_absorption_spread_filter_blockiert(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[130, "spread"] = 1.0
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_hvn_absorption_stop_beendet_die_position(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[131, ["open", "high", "low", "close"]] = [100.5, 100.6, 99.0, 99.4]
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert plan.ziel[130] == 1.0
    assert plan.ziel[131] == 0.0
    assert np.isnan(plan.stop[131])


def test_hvn_absorption_max_hold_beendet_die_position(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[131:135, ["open", "high", "low", "close"]] = [100.5, 101.0, 100.4, 100.8]
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert plan.ziel[130] == 1.0
    assert plan.ziel[131] == 1.0
    assert plan.ziel[132] == 1.0
    assert plan.ziel[133] == 0.0


def test_hvn_absorption_wird_erst_im_h1_raster_aktiv(cfg):
    assert "hvn_absorption" not in strategien(cfg)

    mit_raster = mit_hvn_raster(cfg)
    assert "hvn_absorption" in strategien(mit_raster)
    assert "hvn_absorption" in strategien(mit_raster, zeitrahmen="H1")
    assert any(s.name == "hvn_absorption" for s, _ in kandidaten(mit_raster))

    mit_raster._d["basis"]["richter_zeitrahmen"] = "M15"
    assert "hvn_absorption" not in strategien(mit_raster)
    assert "hvn_absorption" not in strategien(mit_raster, zeitrahmen="H1")

def test_hvn_absorption_braucht_vorherigen_schluss_ueber_zone(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[129, "close"] = 100.3
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_hvn_absorption_zu_grosser_koerper_kein_signal(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[130, ["open", "high", "low", "close", "volume"]] = [
        99.8, 100.6, 99.4, 100.5, 500.0,
    ]
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_hvn_absorption_schwarze_kerze_kein_signal(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[130, ["open", "high", "low", "close", "volume"]] = [
        100.7, 100.8, 99.8, 100.5, 500.0,
    ]
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert np.all(plan.ziel == 0.0)


def test_hvn_absorption_volumenspike_haengt_am_parameter(cfg):
    df = hvn_kerzen()
    setup(df)
    df.loc[130, "volume"] = 120.0
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    schwach = parameter()
    schwach["absorp_vol"] = 1.01
    assert strategie.signale(df, schwach).ziel[130] == 1.0

    stark = parameter()
    stark["absorp_vol"] = 1.50
    assert np.all(strategie.signale(df, stark).ziel == 0.0)


def test_hvn_absorption_nutzt_tick_volume_fallback(cfg):
    df = hvn_kerzen()
    setup(df)
    df["tick_volume"] = df.pop("volume")
    strategie = strategien(mit_hvn_raster(cfg))["hvn_absorption"]

    plan = strategie.signale(df, parameter())

    assert plan.ziel[130] == 1.0


def test_hvn_zone_beginnt_bei_mehr_als_200_feldern(cfg):
    hoch = np.linspace(100.0, 200.0, 20)
    tief = hoch - 1.0
    volumen = np.full(20, 100.0)

    zone = _hvn_zone(hoch, tief, volumen, 20, 20, 0.01)

    assert zone is not None
    assert zone[1] - zone[0] == pytest.approx(0.5, abs=0.01)


def test_hvn_raster_hat_sechs_kombinationen(cfg):
    raster = mit_hvn_raster(cfg)
    raster._d["research"]["hvn_profil_fenster"] = [20, 40, 80]
    raster._d["research"]["hvn_absorp_vol"] = [1.01, 1.5]

    parameter_saetze = [
        p for strategie, p in kandidaten(raster)
        if strategie.name == "hvn_absorption"
    ]

    assert len(parameter_saetze) == 6
    assert {p["profil_fenster"] for p in parameter_saetze} == {20, 40, 80}
    assert {p["absorp_vol"] for p in parameter_saetze} == {1.01, 1.5}
