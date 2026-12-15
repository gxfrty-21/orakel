"""Tests für die Belastbarkeitsprüfung der Gewinner."""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

WURZEL = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "gewinner_belastbarkeit",
    WURZEL / "scripts" / "gewinner_belastbarkeit.py",
)
assert SPEC is not None and SPEC.loader is not None
MODUL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODUL)


def _df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts": pd.to_datetime(
                [
                    "2024-01-01 00:00",
                    "2024-01-01 01:00",
                    "2024-01-01 02:00",
                    "2024-01-01 03:00",
                    "2024-01-01 04:00",
                    "2024-01-01 05:00",
                ],
                utc=True,
            ),
            "open": [100.0, 100.0, 102.0, 104.0, 103.0, 105.0],
            "close": [100.0, 101.0, 103.0, 105.0, 102.0, 106.0],
        }
    )


def test_gate_aus_grund_ordnet_die_bekannten_gründe():
    assert MODUL.gate_aus_grund(
        "Profit Factor Holdout ≥ 1.15 — Profit Factor 1.08"
    ) == "holdout_pf"
    assert MODUL.gate_aus_grund(
        "Versiegelter Holdout: Holdout schlägt Kaufen-und-Halten — "
        "Strategie 1.37 % vs. Kaufen-und-Halten 89.30 %"
    ) == "kh"
    assert MODUL.gate_aus_grund(
        "Holdout-Netto positiv — Netto -2852.36"
    ) == "holdout_netto"
    assert MODUL.gate_aus_grund(
        "Mindestens 10 Holdout-Trades — 5 Trades"
    ) == "holdout_trades"
    assert MODUL.gate_aus_grund(
        "Mindestens 25 Walk-Forward-Trades — 5 Trades"
    ) == "wf_trades"
    assert MODUL.gate_aus_grund("Nicht robust: nur 0 % der Nachbarn") == "robustheit"
    assert MODUL.gate_aus_grund("Unbekannter Grund") == "sonstiges"


def test_gate_set_zaehlt_kh_nicht_doppelt():
    kandidat = {
        "gruende": [
            "Versiegelter Holdout: Holdout schlägt Kaufen-und-Halten — "
            "Strategie 1 % vs. 2 %"
        ],
        "holdout": {
            "gruende": ["Holdout schlägt Kaufen-und-Halten — Strategie 1 % vs. 2 %"]
        },
    }
    assert MODUL.gate_set(kandidat) == {"kh"}


def _kandidat(
    strategie: str,
    symbol: str,
    *,
    gruende: list[str],
    holdout_gruende: list[str] | None = None,
    trades: int = 5,
) -> dict:
    return {
        "strategie": strategie,
        "symbol": symbol,
        "parameter": {"p": 1},
        "gruende": gruende,
        "holdout": {
            "kennzahlen": {
                "trades": trades,
                "rendite_pct": 1.0,
                "max_drawdown_pct": 5.0,
                "sharpe": 0.5,
            },
            "gruende": holdout_gruende or [],
            "kaufen_halten_pct": 10.0,
            "kaufen_halten_gedeckelt_pct": 2.0,
            "mehrwert_gegen_kaufen_halten_pct": -9.0,
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": -1.0,
        },
    }


def test_gate_attribution_findet_genau_ein_gate():
    kandidaten = [
        _kandidat(
            "a", "X",
            gruende=[
                "Versiegelter Holdout: Holdout schlägt Kaufen-und-Halten — "
                "Strategie 1 % vs. 10 %"
            ],
            holdout_gruende=["Holdout schlägt Kaufen-und-Halten — 1 % vs. 10 %"],
        ),
        _kandidat(
            "b", "Y",
            gruende=[
                "Profit Factor Holdout ≥ 1.15 — Profit Factor 1.00",
                "Drawdown Holdout ≤ 10.0 % — Drawdown 12.00 %",
            ],
        ),
        _kandidat("c", "Z", gruende=["Kein finaler Parameter vorhanden"], trades=0),
    ]

    ergebnis = MODUL.gate_attribution(kandidaten)

    assert ergebnis["mit_holdout"] == 2
    assert ergebnis["sonstiges"] == 0
    assert ergebnis["fehlschlaege"] == {
        "holdout_pf": 1,
        "holdout_dd": 1,
        "kh": 1,
    }
    assert len(ergebnis["genau_ein_gate"]) == 1
    assert ergebnis["genau_ein_gate"][0]["strategie"] == "a"
    assert [e["strategie"] for e in ergebnis["nur_kh"]] == ["a"]


def test_gate_attribution_zaehlt_sonstiges():
    ergebnis = MODUL.gate_attribution(
        [_kandidat("x", "X", gruende=["Unbekannter Grund"])]
    )

    assert ergebnis["sonstiges"] == 1
    assert ergebnis["fehlschlaege"] == {"sonstiges": 1}


def test_zeitgleiche_referenz_stop_exit():
    df = _df()
    trades = [
        {
            "einstieg": "2024-01-01 01:00:00",
            "ausstieg": "2024-01-01 03:00:00",
            "grund": "Stop",
        }
    ]
    curve_ts = [str(ts)[:19] for ts in df["ts"]]
    r1 = 101.0 / 100.0 - 1.0
    r2 = 103.0 / 101.0 - 1.0
    r3 = 105.0 / 103.0 - 1.0
    erwartet = ((1 + 0.2 * r1) * (1 + 0.2 * r2) * (1 + 0.2 * r3) - 1) * 100

    ergebnis = MODUL.zeitgleiche_referenz(
        df, trades, 20.0, curve_ts, 100_000.0
    )

    assert ergebnis["rendite_pct"] == pytest.approx(round(erwartet, 2))
    assert ergebnis["bars_im_markt"] == 3
    assert len(ergebnis["curve"]) == len(curve_ts)


def test_zeitgleiche_referenz_signal_exit_am_open():
    df = _df()
    trades = [
        {
            "einstieg": "2024-01-01 01:00:00",
            "ausstieg": "2024-01-01 03:00:00",
            "grund": "Signal",
        }
    ]
    curve_ts = [str(ts)[:19] for ts in df["ts"]]
    r1 = 101.0 / 100.0 - 1.0
    r2 = 103.0 / 101.0 - 1.0
    r3 = 104.0 / 103.0 - 1.0
    erwartet = ((1 + 0.2 * r1) * (1 + 0.2 * r2) * (1 + 0.2 * r3) - 1) * 100

    ergebnis = MODUL.zeitgleiche_referenz(
        df, trades, 20.0, curve_ts, 100_000.0
    )

    assert ergebnis["rendite_pct"] == pytest.approx(round(erwartet, 2))


def test_zeitgleiche_referenz_same_bar_signal_ist_null():
    df = _df()
    trades = [
        {
            "einstieg": "2024-01-01 01:00:00",
            "ausstieg": "2024-01-01 01:00:00",
            "grund": "Signal",
        }
    ]
    curve_ts = [str(ts)[:19] for ts in df["ts"]]

    ergebnis = MODUL.zeitgleiche_referenz(
        df, trades, 20.0, curve_ts, 100_000.0
    )

    assert ergebnis["rendite_pct"] == pytest.approx(0.0)
    assert ergebnis["bars_im_markt"] == 1


def test_per_trade_benchmark_achtet_auf_den_ausstieg():
    df = _df()
    stop = [
        {
            "einstieg": "2024-01-01 01:00:00",
            "ausstieg": "2024-01-01 03:00:00",
            "grund": "Stop",
        }
    ]
    signal = [{**stop[0], "grund": "Signal"}]

    assert MODUL._per_trade_benchmark(df, stop) == pytest.approx([0.05])
    assert MODUL._per_trade_benchmark(df, signal) == pytest.approx([0.04])


def test_trade_bootstrap_ist_reproduzierbar_und_enthaelt_den_mittelwert():
    ergebnis = MODUL.trade_bootstrap(
        [5.0, -2.0, 3.0, 1.0, 4.0],
        [2.0, 1.0, 2.0, 0.0, 1.0],
        laeufe=2_000,
        seed=7,
    )

    assert ergebnis["trades"] == 5
    assert ergebnis["laeufe"] == 2_000
    assert ergebnis["mittel_mehrwert_pct"] == pytest.approx(1.0)
    assert ergebnis["ci_mehrwert_pct"][0] <= 1.0 <= ergebnis["ci_mehrwert_pct"][1]
    assert 0.0 <= ergebnis["anteil_mehrwert_le0"] <= 1.0
    assert ergebnis == MODUL.trade_bootstrap(
        [5.0, -2.0, 3.0, 1.0, 4.0],
        [2.0, 1.0, 2.0, 0.0, 1.0],
        laeufe=2_000,
        seed=7,
    )


def test_reproduziert_erkennt_abweichungen():
    report = {
        "trades": 5,
        "rendite_pct": 10.0,
        "max_drawdown_pct": 5.0,
        "sharpe": 0.5,
    }

    assert MODUL._reproduziert(report, dict(report))
    assert not MODUL._reproduziert(report, {**report, "rendite_pct": 10.1})
    assert not MODUL._reproduziert(report, {**report, "trades": 4})


def _fingerabdruck(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def test_h1_config_laedt_h1_ohne_datei_zu_aendern():
    config = WURZEL / "config.toml"
    vorher = _fingerabdruck(config)
    datei = MODUL.load_config(config)

    cfg = MODUL.h1_config(str(config))

    assert cfg.richter_zeitrahmen == "H1"
    assert cfg["risiko"]["max_position_pct"] == float(
        datei["risiko"]["max_position_pct"]
    )
    assert cfg["risiko"]["risk_per_trade_pct"] == float(
        datei["risiko"]["risk_per_trade_pct"]
    )
    assert cfg["paper"]["order_freigabe"] is False
    assert _fingerabdruck(config) == vorher


def test_h1_config_ueberschreibt_nur_tempwerte():
    config = WURZEL / "config.toml"
    vorher = _fingerabdruck(config)

    cfg = MODUL.h1_config(str(config), positionsdeckel_pct=100, risiko_pct=100)

    assert cfg["risiko"]["max_position_pct"] == 100.0
    assert cfg["risiko"]["risk_per_trade_pct"] == 100.0
    assert cfg["paper"]["order_freigabe"] is False
    assert cfg.richter_zeitrahmen == "H1"
    assert _fingerabdruck(config) == vorher


def test_h1_config_meldet_fehlende_risikolinie(tmp_path: Path):
    config = WURZEL / "config.toml"
    zeilen = [
        zeile for zeile in config.read_text(encoding="utf-8").splitlines()
        if not zeile.startswith("risk_per_trade_pct")
    ]
    ziel = tmp_path / "ohne_risiko.toml"
    ziel.write_text("\n".join(zeilen) + "\n", encoding="utf-8")

    with pytest.raises(SystemExit):
        MODUL.h1_config(str(ziel), risiko_pct=50)


def test_h1_config_meldet_fehlenden_richter_zeitrahmen(tmp_path: Path):
    config = WURZEL / "config.toml"
    zeilen = [
        zeile for zeile in config.read_text(encoding="utf-8").splitlines()
        if not zeile.startswith("richter_zeitrahmen")
    ]
    ziel = tmp_path / "ohne_zeitrahmen.toml"
    ziel.write_text("\n".join(zeilen) + "\n", encoding="utf-8")

    with pytest.raises(SystemExit):
        MODUL.h1_config(str(ziel))


def test_lade_bereinigt_und_sortiert_gzip(tmp_path: Path):
    roh = pd.DataFrame(
        {
            "ts": [
                "2024-01-01 02:00",
                "2024-01-01 00:00",
                "2024-01-01 01:00",
                None,
                "2024-01-01 00:00",
            ],
            "tick_volume": [20, 5, 10, 1, 7],
            "open": [102.0, 100.0, 101.0, 1.0, 100.5],
            "high": [103.0, 101.0, 102.0, 2.0, 101.5],
            "low": [101.0, 99.0, 100.0, 0.5, 99.5],
            "close": [102.5, 100.5, 101.5, 1.5, 101.0],
            "ignoriert": ["a", "b", "c", "d", "e"],
        }
    )
    pfad = tmp_path / "TEST.csv.gz"
    roh.to_csv(pfad, index=False, compression="gzip")

    geladen = MODUL.lade(pfad)

    assert list(geladen.columns) == [
        "ts", "open", "high", "low", "close", "volume"
    ]
    assert len(geladen) == 3
    assert list(geladen["volume"]) == [7, 10, 20]
    assert list(geladen["open"]) == [100.5, 101.0, 102.0]
    assert geladen["ts"].iloc[0] == pd.Timestamp("2024-01-01 00:00", tz="UTC")
    assert geladen["ts"].is_monotonic_increasing
    assert geladen.index.equals(pd.RangeIndex(3))
