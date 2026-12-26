"""Fokussierte Tests für scripts/ausstieg_nachpruefung.py.

Geprüft werden die gepaarte Limit-Simulation (Schlusskurs alt, Stop-vor-Ziel,
Ziel-vor-Stop, Mehrdeutigkeit, Slippage), die Zielpreisformeln, die Aggregation
sowie der strenge Read-only-Entwicklungslader mit Holdout-Grenze. Alle Tests
arbeiten synthetisch; es wird kein Holdout und keine Bestandsdatei geöffnet.
"""

from __future__ import annotations

import copy
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import ausstieg_nachpruefung as an  # noqa: E402
from orakel.config import Config, RisikoGrenzen  # noqa: E402
from orakel.kern.backtest import backtest  # noqa: E402
from orakel.kern.strategies import Signalplan  # noqa: E402


def _cfg_mit_kosten(cfg: Config, *, commission: float = 0.005,
                    minimum: float = 1.0, slippage_bps: float = 2.0) -> Config:
    daten = copy.deepcopy(cfg._d)
    daten["kosten"] = {
        "modell": "stueck",
        "commission_per_share": commission,
        "min_commission": minimum,
        "slippage_bps": slippage_bps,
        "finanzierung_bps_pro_tag": 0.0,
        "spread_pips": 1.0,
        "pip_groesse": 0.0001,
    }
    return Config(daten, cfg.pfad)


def _df(ohlc: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    ts = pd.date_range("2023-01-01", periods=len(ohlc), freq="h", tz="UTC")
    return pd.DataFrame({
        "ts": ts,
        "open": [x[0] for x in ohlc],
        "high": [x[1] for x in ohlc],
        "low": [x[2] for x in ohlc],
        "close": [x[3] for x in ohlc],
        "volume": [1000.0] * len(ohlc),
    })


def _flat_ohlc(n: int = 12) -> list[tuple[float, float, float, float]]:
    return [(100.0, 101.0, 99.0, 100.0) for _ in range(n)]


def _plan(n: int, ziel: list[float], stop: float = 95.0) -> Signalplan:
    return Signalplan(
        ziel=pd.Series(ziel, dtype=float).to_numpy(),
        stop=pd.Series([stop] * n, dtype=float).to_numpy(),
        reentry_sperre=False,
    )


def _analysiere_szenario(cfg: Config, ohlc: list[tuple[float, float, float, float]],
                         ziel: list[float]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    df = _df(ohlc)
    plan = _plan(len(df), ziel)
    grenzen = RisikoGrenzen.aus_config(cfg)
    erg = backtest(df, plan, cfg, grenzen, start=0, ende=len(df), symbol="TEST")
    beitrag = an.analysiere_trades(
        df, plan, "of1_sweep", {"L": 20}, erg.trades, cfg, symbol="TEST",
        bis=len(df),
    )
    return beitrag, erg.trades


def test_limit_fill_am_touch_statt_schlusskurs_ausstieg(cfg: Config) -> None:
    ohlc = _flat_ohlc(12)
    ohlc[2] = (100.0, 102.0, 99.0, 100.0)  # Signal, Stop 95, Ziel 110
    ohlc[3] = (100.0, 102.0, 99.0, 104.0)  # Einstieg offen 100
    ohlc[4] = (104.0, 111.0, 103.0, 105.0)  # Ziel 110 intrabar berührt
    ohlc[5] = (105.0, 110.0, 104.0, 110.0)  # alter Schlusskurs-Ausstieg
    ohlc[6] = (108.0, 108.0, 107.0, 107.0)  # alter Verkauf zur nächsten Eröffnung
    ziel = [0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    beitrag, trades = _analysiere_szenario(cfg, ohlc, ziel)
    assert len(trades) == 1
    alte = beitrag["varianten"]["alt_schlusskurs"]
    stop_zuerst = beitrag["varianten"]["limit_stop_zuerst"]
    ziel_zuerst = beitrag["varianten"]["limit_ziel_zuerst"]
    assert alte["gewinner"] == 1
    assert stop_zuerst["netto_sum"] > alte["netto_sum"]
    assert stop_zuerst["netto_sum"] == ziel_zuerst["netto_sum"]
    assert stop_zuerst["bars_sum"] < alte["bars_sum"]
    assert beitrag["ereignisse"]["mehrdeutige_trades"] == 0
    assert beitrag["ereignisse"]["limit_ausgeloest_stop_zuerst"] == 1
    assert beitrag["ereignisse"]["limit_ausgeloest_ziel_zuerst"] == 1


def test_stop_und_ziel_in_derselben_kerze_unterscheidet_reihenfolge(cfg: Config) -> None:
    ohlc = _flat_ohlc(12)
    ohlc[2] = (100.0, 102.0, 99.0, 100.0)
    ohlc[3] = (100.0, 102.0, 99.0, 104.0)
    ohlc[4] = (100.0, 111.0, 94.0, 100.0)  # Stop 95 und Ziel 110 zugleich
    ohlc[5] = (100.0, 101.0, 99.0, 100.0)
    ziel = [0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    beitrag, trades = _analysiere_szenario(cfg, ohlc, ziel)
    assert len(trades) == 1
    assert trades[0]["grund"] == "Stop"
    stop_zuerst = beitrag["varianten"]["limit_stop_zuerst"]
    ziel_zuerst = beitrag["varianten"]["limit_ziel_zuerst"]
    alt = beitrag["varianten"]["alt_schlusskurs"]
    assert stop_zuerst["netto_sum"] == alt["netto_sum"]
    assert ziel_zuerst["netto_sum"] > alt["netto_sum"]
    assert beitrag["ereignisse"]["mehrdeutige_trades"] == 1
    assert beitrag["ereignisse"]["mehrdeutige_kerzen_roh"] == 1
    assert beitrag["ereignisse"]["limit_ausgeloest_stop_zuerst"] == 0
    assert beitrag["ereignisse"]["limit_ausgeloest_ziel_zuerst"] == 1


def test_limit_fill_nach_stop_bleibt_unveraendert(cfg: Config) -> None:
    ohlc = _flat_ohlc(12)
    ohlc[2] = (100.0, 102.0, 99.0, 100.0)
    ohlc[3] = (100.0, 102.0, 99.0, 104.0)
    ohlc[4] = (104.0, 105.0, 94.0, 100.0)  # Stop zuerst, Ziel nie berührt
    ziel = [0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    beitrag, trades = _analysiere_szenario(cfg, ohlc, ziel)
    assert len(trades) == 1
    assert beitrag["varianten"]["limit_stop_zuerst"]["netto_sum"] == (
        beitrag["varianten"]["alt_schlusskurs"]["netto_sum"]
    )
    assert beitrag["varianten"]["limit_ziel_zuerst"]["netto_sum"] == (
        beitrag["varianten"]["alt_schlusskurs"]["netto_sum"]
    )
    assert beitrag["ereignisse"]["ziel_beruehrt"] == 0
    assert beitrag["ereignisse"]["mehrdeutige_trades"] == 0


def test_limit_fill_mit_slippage_senkt_netto_leicht(cfg: Config) -> None:
    cfg_kosten = _cfg_mit_kosten(cfg)
    ohlc = _flat_ohlc(12)
    ohlc[2] = (100.0, 102.0, 99.0, 100.0)
    ohlc[3] = (100.0, 102.0, 99.0, 104.0)
    ohlc[4] = (104.0, 111.0, 103.0, 105.0)
    ohlc[5] = (105.0, 110.0, 104.0, 110.0)
    ohlc[6] = (108.0, 108.0, 107.0, 107.0)
    ziel = [0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    beitrag, _ = _analysiere_szenario(cfg_kosten, ohlc, ziel)
    basis = beitrag["varianten"]["limit_stop_zuerst"]["netto_sum"]
    mit_slip = beitrag["varianten"]["limit_stop_zuerst_slippage"]["netto_sum"]
    alt = beitrag["varianten"]["alt_schlusskurs"]["netto_sum"]
    assert basis > mit_slip > alt
    assert mit_slip > 0


def test_zielpreisformeln_fuer_alle_vier_strategien() -> None:
    df = _df([(100.0, 101.0, 99.0, 100.0), (100.0, 102.0, 99.0, 100.0)])
    plan = _plan(2, [0.0, 1.0], stop=95.0)
    level = pd.Series([0.0, 108.0]).to_numpy()
    assert an._zielpreis(df, plan, "level_reentry", {"lookback": 20}, 1, level_oben=level) == 108.0
    assert an._zielpreis(df, plan, "hvn_absorption", {"tp_r": 2.0}, 1) == 110.0
    assert an._zielpreis(df, plan, "of1_sweep", {"L": 20}, 1) == 110.0
    assert an._zielpreis(
        df, plan, "of2_lvn", {"profil_fenster": 20, "zone_atr": 0.75}, 1
    ) == 110.0


def test_aggregation_summiert_varianten_und_ereignisse() -> None:
    g1 = an._leere_gruppe()
    g1.update({
        "trades": 2,
        "fenster": 1,
        "varianten": {
            name: {"netto_sum": 0.0, "gewinner": 0, "bars_sum": 0}
            for name in an.VARIANTEN
        },
        "ereignisse": dict(g1["ereignisse"]),
    })
    for name in an.VARIANTEN:
        g1["varianten"][name] = {
            "netto_sum": 10.0 if name == "limit_stop_zuerst" else 0.0,
            "gewinner": 1,
            "bars_sum": 4,
        }
    g1["ereignisse"]["mehrdeutige_trades"] = 1
    g1["ereignisse"]["mehrdeutige_kerzen_roh"] = 1
    g2 = an._leere_gruppe()
    g2["trades"] = 1
    g2["fenster"] = 1
    g2["ereignisse"]["mehrdeutige_trades"] = 2
    ergebnisse = [{"symbol": "A", "gruppen": {"level_reentry": g1, "OF-1": g2}}]
    agg = an.aggregiere_ergebnisse(ergebnisse)
    assert agg["gesamt"]["trades"] == 3
    assert agg["gesamt"]["varianten"]["alt_schlusskurs"]["netto_gesamt"] == 0.0
    assert agg["gesamt"]["varianten"]["limit_stop_zuerst"]["netto_gesamt"] == 10.0
    assert agg["gesamt"]["ereignisse"]["mehrdeutige_trades"] == 3
    assert agg["gesamt"]["ereignisse"]["entscheidende_mehrdeutige_trades"] == 3
    assert agg["gesamt"]["ereignisse"]["mehrdeutige_kerzen_roh"] == 1
    assert agg["gesamt"]["ereignisse"]["anteil_mehrdeutige_trades_pct"] == 100.0
    assert agg["gesamt"]["ereignisse"]["anteil_mehrdeutige_kerzen_an_trades_pct"] == 33.33
    assert agg["je_strategie"]["level_reentry"]["trades"] == 2
    assert agg["je_strategie"]["OF-1"]["trades"] == 1
    assert agg["je_strategie"]["hvn_absorption"]["trades"] == 0


def _schreibe_test_gz(pfad: Path, zeilen: list[list[str]]) -> None:
    with gzip.open(pfad, "wt", encoding="utf-8", newline="") as datei:
        schreiber = csv.writer(datei, lineterminator="\n")
        schreiber.writerow(an.SPALTEN)
        schreiber.writerows(zeilen)


def _zeile(ts: str, *, close: float = 100.0) -> list[str]:
    return [ts, str(close), str(close + 1), str(close - 1), str(close),
            "100", "100", "0", "0"]


def test_loader_liest_nur_entwicklung_und_ignoriert_holdout_preise(tmp_path: Path) -> None:
    pfad = tmp_path / "TEST.csv.gz"
    zeilen = [
        _zeile("2014-11-21T14:00:00Z", close=50.0),
        _zeile("2014-11-24T14:00:00Z", close=60.0),
        _zeile("2014-11-24T15:00:00Z", close=61.0),
        _zeile("2024-01-02T14:00:00Z", close=999999.0),
    ]
    _schreibe_test_gz(pfad, zeilen)
    eintrag = {
        "symbol": "TEST",
        "datei": pfad.name,
        "ziel_sha256": hashlib.sha256(pfad.read_bytes()).hexdigest(),
        "dev_n": 3,
        "o_pre": 1,
        "o_post_entwicklung": 2,
    }
    df = an.lade_dev_df(pfad, eintrag)
    assert len(df) == 3
    assert df["ts"].iloc[-1] < pd.Timestamp("2024-01-01", tz="UTC")
    assert float(df["close"].max()) == 61.0
    of_df = an.of_df_aus_dev(df, eintrag)
    assert len(of_df) == 2
    assert list(of_df.columns) == ["ts", "open", "high", "low", "close", "volume"]
    assert float(of_df["close"].min()) == 60.0
    mit_falscher_sha = dict(eintrag, ziel_sha256="0" * 64)
    with pytest.raises(an.NachpruefungFehler, match="Datei-SHA"):
        an.lade_dev_df(pfad, mit_falscher_sha)
    mit_falscher_zaehlung = dict(eintrag, dev_n=4)
    with pytest.raises(an.NachpruefungFehler, match="Entwicklungszeilen"):
        an.lade_dev_df(pfad, mit_falscher_zaehlung)


def test_aufgabenbau_verwendet_nur_gebundene_parameter_und_fenster() -> None:
    level = {"kandidaten": [
        {"symbol": "AAA", "parameter": {"lookback": 20}, "walk_forward": {"trades": 1},
         "walk_forward_fenster": [
             {"nr": 1, "parameter": {"lookback": 20}, "test_von": "2020-01-01 00:00:00",
              "test_bis": "2021-01-01 00:00:00", "test": {"trades": 1, "netto": 5.0}},
             {"nr": 2, "parameter": {}, "test_von": "2021-01-01 00:00:00",
              "test_bis": "2022-01-01 00:00:00", "test": {}},
         ]},
        {"symbol": "BBB", "parameter": None, "walk_forward_fenster": []},
    ]}
    stufe1 = {"eintraege": [
        {"strategie": "hvn_absorption", "symbol": "AAA", "parameter": {"tp_r": 2.0},
         "walk_forward": {"trades": 0, "netto": 0}},
        {"strategie": "hvn_absorption", "symbol": "CCC", "parameter": None,
         "walk_forward": {"trades": 0, "netto": 0}},
    ]}
    of = {"kandidaten": [
        {"symbol": "AAA", "strategie": "of1_sweep", "variante": "OF-1-L20",
         "finaler_parameter": {"L": 20},
         "walk_forward_fenster": [{"nr": 1, "parameter": {"L": 20},
                                   "test_von": "2021-01-01 00:00:00",
                                   "test_bis": "2022-01-01 00:00:00",
                                   "test": {"trades": 2, "netto": 7.0}}]},
        {"symbol": "DDD", "strategie": "of2_lvn", "variante": "OF-2-N20",
         "finaler_parameter": {"profil_fenster": 20, "zone_atr": 0.75},
         "walk_forward_fenster": []},
    ]}
    aufgaben, meta = an.baue_aufgaben(level, stufe1, of)
    assert [a["symbol"] for a in aufgaben] == ["AAA"]
    assert meta["level_kandidaten"] == 1
    assert meta["level_fenster"] == 1
    assert meta["hvn_kandidaten"] == 1
    assert meta["of1_kandidaten"] == 1
    aaa = aufgaben[0]
    assert aaa["level"][0]["folds"][0]["parameter"] == {"lookback": 20}
    assert aaa["hvn"]["erwartet"]["trades"] == 0
    assert aaa["of"][0]["strategie"] == "of1_sweep"


def test_json_roundtrip_bericht_enthaelt_schema_und_markdown() -> None:
    g = an._leere_gruppe()
    g["trades"] = 1
    g["fenster"] = 1
    g["varianten"]["alt_schlusskurs"]["netto_sum"] = 10.0
    g["varianten"]["alt_schlusskurs"]["gewinner"] = 1
    g["varianten"]["alt_schlusskurs"]["bars_sum"] = 2
    for name in an.VARIANTEN[1:]:
        g["varianten"][name]["netto_sum"] = 10.0
        g["varianten"][name]["gewinner"] = 1
        g["varianten"][name]["bars_sum"] = 1
    bericht = {
        "schema": an.SCHEMA,
        "stand": "2026-12-25T00:00:00+01:00",
        "methodik": {"annahmen": ["A"], "datenbasis": ["D"]},
        "validierung": {
            "alle_baselines_reproduziert": True,
            "geprueft_fenster": 1,
            "je_strategie": {
                "level_reentry": {
                    "berechnet_trades": 1, "berechnet_netto": 10.0,
                    "bericht_trades": 1, "bericht_netto": 10.0,
                    "uebereinstimmung": True,
                }
            },
        },
        "ergebnisse": {
            "je_strategie": {
                "level_reentry": an._varianten_merkmale(g) | {"label": "level_reentry"}
            },
            "gesamt": an._varianten_merkmale(g) | {"label": "Gesamt"},
        },
        "folgerung": ["F"],
    }
    text = an._markdown(bericht)
    assert "Ausstiegs-Nachprüfung" in text
    assert "| level_reentry | 1 |" in text
    json.loads(json.dumps(bericht))


def test_bindungen_passen_zum_aktuellen_lokalen_bestand() -> None:
    pfade = (*an.ERWARTETE_SHA, *an.ERWARTETE_KERN_SHA)
    fehlend = [rel for rel in pfade if not (ROOT / rel).is_file()]
    if fehlend:
        pytest.skip("Lokale Bestandsartefakte fehlen: " + ", ".join(fehlend[:5]))
    bindung = an.pruefe_bindungen()
    assert bindung["manifest"]["schema"] == "paper-testplan-a-fenster.v1"
