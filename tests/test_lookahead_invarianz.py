from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from orakel.kern.strategies import Signalplan, strategien

Detektor = Callable[[pd.DataFrame], Signalplan | np.ndarray]


def _ausgabe_teile(ausgabe: Signalplan | np.ndarray) -> tuple[np.ndarray, ...]:
    """Vergleichbare Zahlenreihen: Ziel und Stop beim Signalplan, sonst der Vektor."""
    if isinstance(ausgabe, Signalplan):
        ziel = np.asarray(ausgabe.ziel, dtype=float)
        stop = (
            np.asarray(ausgabe.stop, dtype=float)
            if ausgabe.stop is not None
            else np.full(len(ziel), np.nan, dtype=float)
        )
        return ziel, stop
    return (np.asarray(ausgabe, dtype=float),)


def lookahead_verletzungen(detektor: Detektor, df: pd.DataFrame) -> list[int]:
    """Prüft die Kausalität über alle Präfixe ``bars[:i+1]``.

    Eine Regel darf nur Daten bis zur aktuellen Kerze nutzen. Deshalb muss das
    Ergebnis auf ``bars[:i+1]`` für alle Kerzen ``<= i`` exakt gleich dem
    Ergebnis auf der Vollreihe sein. Jeder Index, an dem das nicht gilt, ist
    eine Verletzung. Ein leeres Ergebnis bedeutet: Präfix-invariant.
    """
    voll = _ausgabe_teile(detektor(df))
    n = len(df)
    if len(voll[0]) != n:
        raise ValueError("Detektor muss je Kerze genau einen Wert liefern")
    verletzungen: list[int] = []
    for i in range(n):
        praefix = _ausgabe_teile(detektor(df.iloc[: i + 1].copy()))
        if len(praefix) != len(voll) or len(praefix[0]) != i + 1:
            raise ValueError("Detektor muss je Kerze genau einen Wert liefern")
        gleich = all(
            np.array_equal(p, v[: i + 1], equal_nan=True)
            for p, v in zip(praefix, voll)
        )
        if not gleich:
            verletzungen.append(i)
    return verletzungen


def _hat_signal(ausgabe: Signalplan | np.ndarray) -> bool:
    ziel = ausgabe.ziel if isinstance(ausgabe, Signalplan) else ausgabe
    return bool(np.any(np.asarray(ziel, dtype=float) > 0.0))


def _h1_cfg(cfg: Any, forschung: dict[str, Any]) -> Any:
    cfg._d.setdefault("basis", {})["richter_zeitrahmen"] = "H1"
    cfg._d["research"].update(forschung)
    return cfg


def _level_kerzen(n: int = 40) -> pd.DataFrame:
    i = np.arange(n, dtype=float)
    close = 100.0 + 0.1 * i
    df = pd.DataFrame({
        "ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
        "open": close,
        "high": close + 1.0,
        "low": close - 0.5,
        "close": close,
        "volume": [100.0] * n,
    })
    # Bar 15 berührt das Tief der letzten fünf Kerzen und schliesst darüber.
    df.loc[15, "low"] = 100.4
    df.loc[15, "high"] = float(df.loc[15, "close"]) + 0.3
    return df


def _retest_kerzen(n: int = 40) -> pd.DataFrame:
    close = np.full(n, 100.0)
    high = close + 1.0
    low = close - 1.0
    open_ = close.copy()
    close[10], high[10], low[10] = 105.0, 106.0, 100.0
    close[11], high[11], low[11] = 102.0, 103.0, 100.5
    close[12], high[12], low[12] = 104.0, 105.0, 101.0
    return pd.DataFrame({
        "ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": [100.0] * n,
    })


def _of1_kerzen(n: int = 120, signal_bar: int = 60) -> pd.DataFrame:
    open_ = np.full(n, 100.0)
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    close = np.full(n, 100.0)
    open_[signal_bar] = 99.5
    high[signal_bar] = 100.5
    low[signal_bar] = 98.6
    close[signal_bar] = 100.0
    return pd.DataFrame({
        "ts": pd.date_range("2023-11-20", periods=n, freq="1h", tz="UTC"),
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": [100.0] * n,
    })


def _trend_kerzen(n: int = 40) -> pd.DataFrame:
    close = 100.0 + np.arange(n, dtype=float)
    return pd.DataFrame({
        "ts": pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC"),
        "open": close,
        "high": close + 0.5,
        "low": close - 0.5,
        "close": close,
        "volume": [100.0] * n,
    })


def test_level_reentry_besteht_lookahead_invarianz(cfg):
    cfg = _h1_cfg(cfg, {
        "level_reentry_lookback": [5],
        "level_reentry_stop_puffer_pct": [0.01],
        "level_reentry_abstand_atr": [1.0],
    })
    strategie = strategien(cfg)["level_reentry"]
    parameter = {"lookback": 5, "stop_puffer_pct": 0.01, "abstand_atr": 1.0}
    df = _level_kerzen()
    voll = strategie.signale(df, parameter)

    assert _hat_signal(voll)
    assert lookahead_verletzungen(
        lambda d: strategie.signale(d, parameter), df,
    ) == []


def test_h1_retest_besteht_lookahead_invarianz(cfg):
    cfg = _h1_cfg(cfg, {
        "h1_retest_lookback": [5],
        "h1_retest_fenster": [5],
        "h1_retest_stop_puffer_pct": [0.01],
    })
    strategie = strategien(cfg)["h1_retest"]
    parameter = {"lookback": 5, "retest_fenster": 5, "stop_puffer_pct": 0.01}
    df = _retest_kerzen()
    voll = strategie.signale(df, parameter)

    assert _hat_signal(voll)
    assert lookahead_verletzungen(
        lambda d: strategie.signale(d, parameter), df,
    ) == []


def test_of1_sweep_besteht_lookahead_invarianz(cfg):
    cfg = _h1_cfg(cfg, {})
    strategie = strategien(cfg, mit_of=True)["of1_sweep"]
    parameter = {"L": 20}
    df = _of1_kerzen()
    voll = strategie.signale(df, parameter)

    assert _hat_signal(voll)
    assert lookahead_verletzungen(
        lambda d: strategie.signale(d, parameter), df,
    ) == []


def test_donchian_besteht_lookahead_invarianz(cfg):
    strategie = strategien(cfg)["donchian"]
    df = _trend_kerzen()

    assert _hat_signal(strategie.signale(df, {"lookback": 5}))
    assert lookahead_verletzungen(
        lambda d: strategie.signale(d, {"lookback": 5}), df,
    ) == []


def _detektor_mit_zukunft(df: pd.DataFrame) -> np.ndarray:
    """Absichtlich fehlerhaft: Bar i schaut auf den Schlusskurs von Bar i+1."""
    close = df["close"].to_numpy(dtype=float)
    ziel = np.zeros(len(close), dtype=float)
    if len(close) > 1:
        ziel[:-1] = (close[1:] > close[:-1]).astype(float)
    return ziel


def test_zukunftsschauender_detektor_faellt_durch():
    df = pd.DataFrame({"close": 100.0 + np.arange(20, dtype=float)})

    voll = _detektor_mit_zukunft(df)
    verletzungen = lookahead_verletzungen(_detektor_mit_zukunft, df)

    assert np.any(voll > 0.0)
    assert verletzungen, "Lookahead-Test muss Future-Leak erkennen"
    assert verletzungen[0] == 0
