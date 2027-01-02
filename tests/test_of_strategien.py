from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from orakel.config import RisikoGrenzen
from orakel.kern.backtest import backtest
from orakel.kern.strategies import (
    Signalplan,
    _hvn_zone,
    _lvn_zone,
    _lvn_zonen_vektorisiert,
    atr,
    kandidaten,
    of_strategien,
    strategien,
)


def mit_h1(cfg):
    cfg._d.setdefault("basis", {})["richter_zeitrahmen"] = "H1"
    return cfg


def of_raster(cfg):
    return strategien(mit_h1(cfg), mit_of=True)


def of1_strategie(cfg):
    return of_raster(cfg)["of1_sweep"]


def of2_strategie(cfg):
    return of_raster(cfg)["of2_lvn"]


def of1_kerzen(n: int = 120, *, signal_bar: int = 60, setup: bool = True) -> pd.DataFrame:
    ts = pd.date_range("2023-11-20", periods=n, freq="1h", tz="UTC")
    open_ = np.full(n, 100.0)
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    close = np.full(n, 100.0)
    if setup:
        open_[signal_bar] = 99.5
        high[signal_bar] = 100.5
        low[signal_bar] = 98.6
        close[signal_bar] = 100.0
    return pd.DataFrame({
        "ts": ts, "open": open_, "high": high, "low": low, "close": close,
        "volume": np.full(n, 100.0),
    })


def of1_erwartung(df: pd.DataFrame, bar: int = 60) -> tuple[float, float]:
    atr_wert = float(atr(df, 14).iloc[bar])
    stop = float(df["low"].iloc[bar]) - 0.25 * atr_wert
    ziel = float(df["close"].iloc[bar]) + 2.0 * (
        float(df["close"].iloc[bar]) - stop
    )
    return stop, ziel


def of2_kerzen(n: int = 160, *, signal_bar: int = 100, setup: bool = True) -> pd.DataFrame:
    ts = pd.date_range("2023-11-20", periods=n, freq="1h", tz="UTC")
    open_ = np.full(n, 100.0)
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    close = np.full(n, 100.0)
    close[signal_bar - 1] = 100.8
    tick_volume = np.full(n, 100.0)
    if setup:
        open_[signal_bar] = 99.8
        high[signal_bar] = 100.4
        low[signal_bar] = 98.6
        close[signal_bar] = 100.0
        tick_volume[signal_bar] = 100.0
    return pd.DataFrame({
        "ts": ts, "open": open_, "high": high, "low": low, "close": close,
        "tick_volume": tick_volume, "spread": np.full(n, 0.01),
    })


def of2_parameter() -> dict:
    return {"profil_fenster": 20, "zone_atr": 0.75}


def test_of_strategien_nur_explizit_im_h1_raster_mit_gebundenen_varianten(cfg):
    assert "of1_sweep" not in strategien(cfg)
    assert "of2_lvn" not in strategien(cfg)

    h1 = mit_h1(cfg)
    # Das alte Stufe-1-H1-Raster bleibt ohne ausdrueckliche OF-Auswahl unveraendert.
    assert "of1_sweep" not in strategien(h1)
    assert "of2_lvn" not in strategien(h1)
    assert all(s.name not in {"of1_sweep", "of2_lvn"} for s, _ in kandidaten(h1))

    raster = strategien(h1, mit_of=True)
    assert set(of_strategien(h1)) == {"of1_sweep", "of2_lvn"}
    assert "of1_sweep" in raster
    assert "of2_lvn" in raster
    assert list(raster["of1_sweep"].grid) == [
        {"L": 20}, {"L": 40}, {"L": 55},
    ]
    assert list(raster["of2_lvn"].grid) == [
        {"profil_fenster": 20, "zone_atr": 0.75},
        {"profil_fenster": 40, "zone_atr": 0.75},
        {"profil_fenster": 80, "zone_atr": 0.75},
    ]
    assert len([p for s, p in kandidaten(h1, mit_of=True) if s.name == "of1_sweep"]) == 3
    assert len([p for s, p in kandidaten(h1, mit_of=True) if s.name == "of2_lvn"]) == 3

    assert "of1_sweep" in strategien(h1, mit_of=True, zeitrahmen="H1")
    assert "of2_lvn" in strategien(h1, mit_of=True, zeitrahmen="H1")
    assert "of1_sweep" not in strategien(h1, mit_of=True, zeitrahmen="M15")
    assert "of2_lvn" not in strategien(h1, mit_of=True, zeitrahmen="M15")

    h1._d["basis"]["richter_zeitrahmen"] = "M15"
    assert of_strategien(h1) == {}
    assert "of1_sweep" not in strategien(h1, mit_of=True, zeitrahmen="H1")
    assert "of2_lvn" not in strategien(h1, mit_of=True, zeitrahmen="H1")


def test_lvn_zone_waehlt_kleinstes_positives_feld_und_ignoriert_nullfelder(cfg):
    hoch = np.array([0.4, 4.0, 0.4, 0.4])
    tief = np.array([0.0, 3.5, 0.0, 0.0])
    volumen = np.array([10.0, 5.0, 10.0, 10.0])

    zone = _lvn_zone(hoch, tief, volumen, 4, 4, 1.0)

    assert zone == pytest.approx((3.0, 4.0))
    assert _lvn_zone(hoch, tief, np.zeros(4), 4, 4, 1.0) is None
    assert _hvn_zone(hoch, tief, volumen, 4, 4, 1.0) == pytest.approx((0.0, 1.0))


def test_lvn_zonen_vektorisiert_stimmt_mit_lvn_zone_ueberein():
    rng = np.random.default_rng(41)
    n = 140
    close = 100.0 + np.cumsum(rng.normal(0.0, 0.7, size=n))
    high = close + rng.uniform(0.05, 1.2, size=n)
    low = close - rng.uniform(0.05, 1.2, size=n)
    volume = rng.integers(0, 200, size=n).astype(float)
    atr_werte = atr(
        pd.DataFrame({"high": high, "low": low, "close": close}), 14,
    ).to_numpy(dtype=float)
    for N in (5, 20, 40):
        idx = np.arange(N, n, dtype=int)
        zu, zo, ok = _lvn_zonen_vektorisiert(
            high, low, volume, atr_werte, idx, N, 0.75,
        )
        for k, i in enumerate(idx):
            referenz = _lvn_zone(high, low, volume, int(i), N, 0.75 * float(atr_werte[i - 1]))
            if referenz is None:
                assert not bool(ok[k])
                assert np.isnan(float(zu[k])) and np.isnan(float(zo[k]))
            else:
                assert bool(ok[k])
                assert (float(zu[k]), float(zo[k])) == referenz
    # Auch die Kappung auf 200 Felder bleibt identisch.
    atr_eng = np.full(n, 0.01)
    idx = np.array([80, 100], dtype=int)
    zu, zo, ok = _lvn_zonen_vektorisiert(high, low, volume, atr_eng, idx, 20, 0.75)
    for k, i in enumerate(idx):
        referenz = _lvn_zone(high, low, volume, int(i), 20, 0.75 * 0.01)
        assert bool(ok[k]) and referenz is not None
        assert (float(zu[k]), float(zo[k])) == referenz


def test_lvn_zone_gleichstand_gewinnt_tieferes_feld(cfg):
    hoch = np.array([0.4, 4.0, 0.4, 0.4])
    tief = np.array([0.0, 2.9, 0.0, 0.0])
    volumen = np.array([10.0, 2.0, 10.0, 10.0])

    zone = _lvn_zone(hoch, tief, volumen, 4, 4, 1.0)

    assert zone == pytest.approx((2.0, 3.0))


def test_of1_sweep_kauft_mit_stop_und_ziel(cfg):
    df = of1_kerzen()
    plan = of1_strategie(cfg).signale(df, {"L": 20})
    stop_soll, ziel_soll = of1_erwartung(df, 60)

    assert isinstance(plan, Signalplan)
    assert plan.reentry_sperre is False
    assert np.all(plan.ziel[:60] == 0.0)
    assert plan.ziel[60] == 1.0
    assert plan.stop[60] == pytest.approx(stop_soll)
    assert stop_soll < float(df["close"].iloc[60]) < ziel_soll
    assert plan.ziel[61] == 1.0
    assert plan.stop[61] == pytest.approx(stop_soll)


@pytest.mark.parametrize("fall", ["kein_sweep", "kein_schluss_ueber_level"])
def test_of1_braucht_sweep_und_schluss_ueber_level(cfg, fall):
    df = of1_kerzen(setup=False)
    if fall == "kein_sweep":
        df.loc[60, ["open", "high", "low", "close"]] = [99.5, 100.5, 99.0, 100.0]
    else:
        df.loc[60, ["open", "high", "low", "close"]] = [99.5, 100.5, 98.6, 99.0]

    plan = of1_strategie(cfg).signale(df, {"L": 20})

    assert np.all(plan.ziel == 0.0)
    assert np.all(np.isnan(plan.stop))


def test_of1_ohne_gueltigen_stop_kein_signal(cfg):
    df = of1_kerzen(setup=False)
    df.loc[59, ["open", "high", "low", "close"]] = [100.0, 10_000.0, 99.0, 100.0]
    df.loc[60, ["open", "high", "low", "close"]] = [99.5, 100.5, 98.6, 100.0]

    plan = of1_strategie(cfg).signale(df, {"L": 20})

    assert np.all(plan.ziel == 0.0)
    assert np.all(np.isnan(plan.stop))


def test_of1_offene_position_blockiert_neue_signale(cfg):
    df = of1_kerzen()
    df.loc[65, ["open", "high", "low", "close"]] = [99.5, 100.5, 98.3, 100.0]
    plan = of1_strategie(cfg).signale(df, {"L": 20})
    stop_soll, _ = of1_erwartung(df, 60)

    assert plan.ziel[60] == 1.0
    assert plan.ziel[65] == 1.0
    assert plan.stop[65] == pytest.approx(stop_soll)
    assert plan.ziel[83] == 1.0
    assert plan.ziel[84] == 0.0


def test_of1_ziel_nutzt_signal_schluss_und_backtest_naechste_eroeffnung(cfg):
    df = of1_kerzen()
    strategie = of1_strategie(cfg)
    plan = strategie.signale(df, {"L": 20})
    stop_soll, ziel_preis = of1_erwartung(df, 60)
    assert plan.stop[60] == pytest.approx(stop_soll)
    df.loc[61, ["open", "high", "low", "close"]] = [
        102.0, 104.5, 101.5, ziel_preis + 0.1,
    ]
    df.loc[62, ["open", "high", "low", "close"]] = [104.0, 104.5, 103.5, 104.0]

    plan = strategie.signale(df, {"L": 20})

    assert plan.ziel[60] == 1.0
    assert plan.ziel[61] == 0.0
    assert np.isnan(plan.stop[61])
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["grund"] == "Signal"
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[61])[:19]
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[62])[:19]
    assert erg.trades[0]["netto"] > 0


def test_of1_max_hold_24_kerzen_und_backtest(cfg):
    df = of1_kerzen()
    plan = of1_strategie(cfg).signale(df, {"L": 20})

    assert plan.ziel[83] == 1.0
    assert plan.ziel[84] == 0.0
    assert np.isnan(plan.stop[84])
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[61])[:19]
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[85])[:19]
    assert erg.trades[0]["bars"] == 24


def test_of1_stop_hat_vorrang_und_gap_unter_stop(cfg):
    df = of1_kerzen()
    _, ziel_preis = of1_erwartung(df, 60)
    df.loc[61, ["open", "high", "low", "close"]] = [100.1, 100.6, 99.5, 100.2]
    df.loc[62, ["open", "high", "low", "close"]] = [
        90.0, ziel_preis + 1.0, 89.0, ziel_preis + 0.5,
    ]
    plan = of1_strategie(cfg).signale(df, {"L": 20})

    assert plan.ziel[60] == 1.0
    assert plan.ziel[62] == 0.0
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["grund"] == "Stop"
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[61])[:19]
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[62])[:19]


def test_of1_stop_ueber_fill_verhindert_einstieg(cfg):
    df = of1_kerzen()
    df.loc[61, ["open", "high", "low", "close"]] = [95.0, 96.0, 94.0, 95.5]
    plan = of1_strategie(cfg).signale(df, {"L": 20})

    assert plan.ziel[60] == 1.0
    assert plan.ziel[61] == 0.0
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert erg.trades == []
    assert any("nicht unter dem Einstieg" in w for w in erg.warnungen)


def test_of1_kein_lookahead(cfg):
    strategie = of1_strategie(cfg)
    df = of1_kerzen()
    voll = strategie.signale(df, {"L": 20})
    prefix = strategie.signale(df.iloc[:61].reset_index(drop=True), {"L": 20})

    np.testing.assert_array_equal(voll.ziel[:61], prefix.ziel)
    np.testing.assert_allclose(voll.stop[:61], prefix.stop, equal_nan=True)


def test_of2_lvn_kauft_mit_zone_stop_und_ziel(cfg):
    df = of2_kerzen()
    plan = of2_strategie(cfg).signale(df, of2_parameter())
    atr_wert = float(atr(df, 14).iloc[100])
    stop_soll = min(float(df["low"].iloc[100]), 99.0) - 0.25 * atr_wert

    assert isinstance(plan, Signalplan)
    assert plan.reentry_sperre is False
    assert np.all(plan.ziel[:100] == 0.0)
    assert plan.ziel[100] == 1.0
    assert plan.stop[100] == pytest.approx(stop_soll)
    assert plan.ziel[101] == 1.0
    assert plan.stop[101] == pytest.approx(stop_soll)


def test_of2_lvn_schmale_spanne_behaelt_dochtanteil(cfg):
    """Extrem schmale Spanne darf den Docht nicht durch 1e-12 verwaessern."""
    df = of2_kerzen()
    low = 99.4
    open_ = low
    for _ in range(6):
        open_ = float(np.nextafter(open_, np.inf))
    close = open_
    for _ in range(4):
        close = float(np.nextafter(close, np.inf))
    high = close
    for _ in range(10):
        high = float(np.nextafter(high, np.inf))
    df.loc[100, ["open", "high", "low", "close"]] = [open_, high, low, close]

    plan = of2_strategie(cfg).signale(df, of2_parameter())

    assert plan.ziel[100] == 1.0


def test_of2_stop_nutzt_tiefere_aus_zone_und_tief(cfg):
    df = of2_kerzen()
    df.loc[100, ["open", "high", "low", "close"]] = [99.8, 100.4, 99.4, 100.0]
    plan = of2_strategie(cfg).signale(df, of2_parameter())
    atr_wert = float(atr(df, 14).iloc[100])
    stop_soll = 99.0 - 0.25 * atr_wert

    assert plan.ziel[100] == 1.0
    assert plan.stop[100] == pytest.approx(stop_soll)


@pytest.mark.parametrize(
    "fall", ["kein_docht", "durchlauf", "keine_ankunft", "zu_hoher_schluss"],
)
def test_of2_lvn_setup_bedingungen(cfg, fall):
    df = of2_kerzen()
    if fall == "kein_docht":
        df.loc[100, ["open", "high", "low", "close"]] = [100.2, 100.4, 99.8, 99.9]
    elif fall == "durchlauf":
        df.loc[100, ["open", "high", "low", "close"]] = [100.0, 100.2, 98.2, 98.5]
    elif fall == "zu_hoher_schluss":
        df.loc[100, ["open", "high", "low", "close"]] = [99.8, 101.4, 98.6, 101.2]
    else:
        df.loc[99, "close"] = 100.4

    plan = of2_strategie(cfg).signale(df, of2_parameter())

    assert np.all(plan.ziel[:101] == 0.0)
    assert np.isnan(plan.stop[100])


def test_of2_ungueltiger_stop_kein_signal(cfg):
    df = of2_kerzen()
    df.loc[100, ["open", "high", "low", "close"]] = [99.8, 140.0, 1.0, 100.0]

    plan = of2_strategie(cfg).signale(df, of2_parameter())

    assert np.all(plan.ziel[:101] == 0.0)
    assert np.isnan(plan.stop[100])


def test_of2_ohne_positive_lvn_kein_signal_und_spread_aus(cfg):
    strategie = of2_strategie(cfg)
    zero = of2_kerzen()
    zero.loc[80:99, "tick_volume"] = 0.0
    assert np.all(strategie.signale(zero, of2_parameter()).ziel == 0.0)

    mit_spread = of2_kerzen()
    mit_spread["spread"] = 999.0
    plan = strategie.signale(mit_spread, of2_parameter())
    assert plan.ziel[100] == 1.0


def test_of2_nutzt_tick_volume_mit_volume_fallback(cfg):
    df = of2_kerzen().rename(columns={"tick_volume": "volume"})

    plan = of2_strategie(cfg).signale(df, of2_parameter())

    assert plan.ziel[100] == 1.0


def test_of2_ziel_nutzt_signal_schluss_und_backtest_naechste_eroeffnung(cfg):
    df = of2_kerzen()
    strategie = of2_strategie(cfg)
    plan = strategie.signale(df, of2_parameter())
    stop_soll = float(plan.stop[100])
    ziel_preis = 100.0 + 2.0 * (100.0 - stop_soll)
    df.loc[101, ["open", "high", "low", "close"]] = [
        102.0, 104.5, 101.5, ziel_preis + 0.1,
    ]
    df.loc[102, ["open", "high", "low", "close"]] = [104.0, 104.5, 103.5, 104.0]

    plan = strategie.signale(df, of2_parameter())

    assert plan.ziel[100] == 1.0
    assert plan.ziel[101] == 0.0
    assert np.isnan(plan.stop[101])
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["grund"] == "Signal"
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[101])[:19]
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[102])[:19]
    assert erg.trades[0]["netto"] > 0


def test_of2_max_hold_24_kerzen_und_backtest(cfg):
    df = of2_kerzen()
    plan = of2_strategie(cfg).signale(df, of2_parameter())
    stop_soll = float(plan.stop[100])

    assert np.all(plan.ziel[100:124] == 1.0)
    assert np.allclose(plan.stop[100:124], stop_soll)
    assert plan.ziel[123] == 1.0
    assert plan.ziel[124] == 0.0
    assert np.isnan(plan.stop[124])
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[101])[:19]
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[125])[:19]
    assert erg.trades[0]["bars"] == 24


def test_of2_intrabar_ziel_ohne_schluss_bleibt_position(cfg):
    df = of2_kerzen()
    strategie = of2_strategie(cfg)
    plan = strategie.signale(df, of2_parameter())
    stop_soll = float(plan.stop[100])
    ziel_preis = 100.0 + 2.0 * (100.0 - stop_soll)
    df.loc[101, ["open", "high", "low", "close"]] = [
        100.5, ziel_preis + 5.0, 100.0, ziel_preis - 0.5,
    ]

    plan = strategie.signale(df, of2_parameter())

    assert plan.ziel[101] == 1.0
    assert plan.stop[101] == pytest.approx(stop_soll)
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["grund"] == "Signal"
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[125])[:19]


def test_of2_stop_hat_vorrang_und_gap_unter_stop(cfg):
    df = of2_kerzen()
    strategie = of2_strategie(cfg)
    plan = strategie.signale(df, of2_parameter())
    stop_soll = float(plan.stop[100])
    ziel_preis = 100.0 + 2.0 * (100.0 - stop_soll)
    df.loc[101, ["open", "high", "low", "close"]] = [100.1, 100.6, 99.5, 100.2]
    df.loc[102, ["open", "high", "low", "close"]] = [
        90.0, ziel_preis + 1.0, 89.0, ziel_preis + 0.5,
    ]

    plan = strategie.signale(df, of2_parameter())

    assert plan.ziel[100] == 1.0
    assert plan.ziel[102] == 0.0
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert len(erg.trades) == 1
    assert erg.trades[0]["grund"] == "Stop"
    assert erg.trades[0]["einstieg"] == str(df["ts"].iloc[101])[:19]
    assert erg.trades[0]["ausstieg"] == str(df["ts"].iloc[102])[:19]


def test_of2_stop_ueber_fill_verhindert_einstieg(cfg):
    df = of2_kerzen()
    strategie = of2_strategie(cfg)
    plan = strategie.signale(df, of2_parameter())
    stop_soll = float(plan.stop[100])
    df.loc[101, ["open", "high", "low", "close"]] = [
        stop_soll - 1.0, stop_soll - 0.5, stop_soll - 1.5, stop_soll - 0.8,
    ]

    plan = strategie.signale(df, of2_parameter())

    assert plan.ziel[100] == 1.0
    assert plan.ziel[101] == 0.0
    erg = backtest(df, plan, cfg, RisikoGrenzen.aus_config(cfg))
    assert erg.trades == []
    assert any("nicht unter dem Einstieg" in w for w in erg.warnungen)


def test_of2_kein_lookahead(cfg):
    strategie = of2_strategie(cfg)
    df = of2_kerzen()
    voll = strategie.signale(df, of2_parameter())
    prefix = strategie.signale(
        df.iloc[:101].reset_index(drop=True), of2_parameter(),
    )

    np.testing.assert_array_equal(voll.ziel[:101], prefix.ziel)
    np.testing.assert_allclose(voll.stop[:101], prefix.stop, equal_nan=True)
