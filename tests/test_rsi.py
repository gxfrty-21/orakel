"""Randfälle des Wilder-RSI in orakel.kern.strategies._rsi."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from orakel.kern.strategies import _rsi


def test_rsi_ohne_verlust_aber_mit_gewinn_ist_100():
    steigend = pd.Series(np.arange(1.0, 31.0))

    rsi = _rsi(steigend, 14)

    assert rsi.iloc[-1] == pytest.approx(100.0)


def test_rsi_warmup_bleibt_50():
    steigend = pd.Series(np.arange(1.0, 31.0))

    rsi = _rsi(steigend, 14)

    assert (rsi.iloc[:14] == 50.0).all()


def test_rsi_flach_ist_50():
    flach = pd.Series(np.full(30, 100.0))

    assert _rsi(flach, 14).iloc[-1] == pytest.approx(50.0)


def test_rsi_nur_verluste_ist_0():
    fallend = pd.Series(np.arange(30.0, 0.0, -1.0))

    assert _rsi(fallend, 14).iloc[-1] == pytest.approx(0.0)


def test_rsi_bleibt_zwischen_0_und_100():
    gemischt = pd.Series([
        100.0, 101.0, 100.5, 102.0, 101.0, 103.0, 102.0, 104.0,
        103.0, 105.0, 104.0, 106.0, 105.0, 107.0, 106.0, 108.0,
        107.0, 109.0, 108.0, 110.0, 109.0, 111.0, 110.0, 112.0,
    ])

    rsi = _rsi(gemischt, 14)

    assert rsi.notna().all()
    assert (rsi >= 0.0).all() and (rsi <= 100.0).all()
