from __future__ import annotations

import pandas as pd
import pytest

from orakel.kern import judge
from orakel.kern.backtest import BacktestErgebnis
from orakel.config import RisikoGrenzen
from orakel.kern.judge import Urteil, _aufteilung, beurteile_walk_forward, pruefe_holdout


class _StillesProtokoll:
    """Protokoll-Attrappe für Richtertests ohne Datenbank."""

    def oeffnen(self, _eintrag):
        return 1

    def abschliessen(self, _zugriff_id, _ergebnis, _grund):
        return True
from orakel.kern.strategies import strategien


def _ergebnis(df: pd.DataFrame, start: int, ende: int, *, gut: bool = True) -> BacktestErgebnis:
    trades = [
        {"einstieg": str(df["ts"].iloc[start])[:19], "ausstieg": str(df["ts"].iloc[ende - 1])[:19],
         "stueck": 1.0, "netto": 100.0 if gut else -100.0, "rendite_pct": 1.0, "grund": "Test"}
        for _ in range(20)
    ]
    return BacktestErgebnis(
        trades=trades,
        kapital=[100_000.0] * max(1, ende - start),
        kapitalkurve=[[str(df["ts"].iloc[i]), 100_000.0] for i in range(start, ende)],
        kennzahlen={
            "netto": 2_000.0 if gut else -2_000.0,
            "profit_factor": 1.5 if gut else 0.5,
            "max_drawdown_pct": 3.0 if gut else 20.0,
            "trades": 20,
            "gebuehren": 10.0,
            "sharpe": 1.0 if gut else -1.0,
            "rendite_pct": 2.0,
            "trefferquote_pct": 60.0,
            "zeit_im_markt_pct": 50.0,
        },
        zeit_im_markt_pct=50.0,
    )


def _fakes(monkeypatch, aufrufe: list[tuple[int, int, int]], *, gut: bool = True) -> None:
    def fake_backtest(df, signale, cfg, grenzen, start=0, ende=None, **kwargs):
        ende = len(df) if ende is None else int(ende)
        aufrufe.append((len(df), int(start), ende))
        return _ergebnis(df, int(start), ende, gut=gut)

    monkeypatch.setattr(judge, "backtest", fake_backtest)


def test_aufteilung_reserviert_letzte_kerzen_und_rolliert(cfg):
    auf = _aufteilung(10_000, {**cfg["validierung"], "holdout_anteil": 0.15,
                               "walk_forward_fenster": 3, "train_anteil": 0.7,
                               "min_fold_bars": 50})
    assert auf is not None
    dev, holdout, train, grenzen = auf
    assert (dev, holdout, train) == (8_500, 1_500, 5_950)
    assert grenzen[0] == train
    assert grenzen[-1] == dev
    assert all(a < b for a, b in zip(grenzen, grenzen[1:]))
    assert dev + holdout == 10_000


def test_walk_forward_oeffnet_holdout_nicht(cfg, kerzen, monkeypatch):
    cfg["validierung"]["zufallslaeufe"] = 0
    cfg["validierung"]["monte_carlo_laeufe"] = 0
    aufrufe: list[tuple[int, int, int]] = []
    _fakes(monkeypatch, aufrufe)
    strategie = strategien(cfg)["ema_cross"]
    grenzen = RisikoGrenzen.aus_config(cfg)

    u = beurteile_walk_forward(kerzen, "TEST", strategie, cfg, grenzen)

    dev, _, _, _ = _aufteilung(len(kerzen), cfg["validierung"])
    assert u.holdout == {}
    assert u.holdout_bestanden is None
    assert u.holdout_ab == str(kerzen["ts"].iloc[dev])[:19]
    assert u.walk_forward_folds
    assert all(ende <= dev for _, _, ende in aufrufe)
    assert u.walk_forward_folds[-1]["test_bis"] <= u.holdout_ab


def test_parameterwahl_meldet_negatives_netto(cfg, kerzen, monkeypatch):
    """Ohne positiven Parameter nennt der Grund das Netto, nicht die Trade-Zahl."""
    _fakes(monkeypatch, [], gut=False)
    strategie = strategien(cfg)["momentum"]
    grenzen = RisikoGrenzen.aus_config(cfg)

    wahl = judge._train_parameter(kerzen, strategie, cfg, grenzen, 0, len(kerzen))

    assert wahl.parameter is None
    assert wahl.kennzahlen is None
    assert "netto negativ" in wahl.grund
    assert "-2000.00 USD" in wahl.grund
    assert "Mindestzahl" not in wahl.grund


@pytest.mark.parametrize(
    ("netto", "profit_factor", "erwartet", "verboten"),
    [
        (0.0, 0.5, "ein positives Netto", "negativ"),
        (-0.0, 0.5, "ein positives Netto", "negativ"),
        (-0.004, 0.5, "ein positives Netto", "negativ"),
        (-1e-9, 0.5, "ein positives Netto", "negativ"),
        (1e-9, None, "belastbaren Profit-Faktor", "ein positives Netto"),
        (1_200.0, None, "belastbaren Profit-Faktor", "negativ"),
    ],
)
def test_parameterwahl_trennt_rundungsnull_von_verlust(
    cfg, kerzen, monkeypatch, netto, profit_factor, erwartet, verboten,
):
    """Die exakte Null und Rundungsreste gelten nicht als Verlust."""
    def fake_backtest(df, signale, cfg_, grenzen, start=0, ende=None, **kwargs):
        ende = len(df) if ende is None else int(ende)
        erg = _ergebnis(df, int(start), ende, gut=False)
        erg.kennzahlen["netto"] = netto
        erg.kennzahlen["profit_factor"] = profit_factor
        return erg

    monkeypatch.setattr(judge, "backtest", fake_backtest)
    strategie = strategien(cfg)["momentum"]
    grenzen = RisikoGrenzen.aus_config(cfg)

    wahl = judge._train_parameter(kerzen, strategie, cfg, grenzen, 0, len(kerzen))

    assert wahl.parameter is None
    assert erwartet in wahl.grund
    assert verboten not in wahl.grund


def test_parameterwahl_nennt_zu_wenige_trades(cfg, kerzen, monkeypatch):
    """Ohne Parameter mit genug Trades nennt der Grund die Mindestzahl, nicht das Netto."""
    def fake_backtest(df, signale, cfg_, grenzen, start=0, ende=None, **kwargs):
        ende = len(df) if ende is None else int(ende)
        erg = _ergebnis(df, int(start), ende, gut=False)
        erg.kennzahlen["trades"] = 0
        return erg

    monkeypatch.setattr(judge, "backtest", fake_backtest)
    strategie = strategien(cfg)["momentum"]
    grenzen = RisikoGrenzen.aus_config(cfg)
    mindest = int(cfg["validierung"].get("min_train_trades", 5))

    wahl = judge._train_parameter(kerzen, strategie, cfg, grenzen, 0, len(kerzen))

    assert wahl.parameter is None
    assert wahl.kennzahlen is None
    assert "Mindestzahl" in wahl.grund
    assert str(mindest) in wahl.grund
    assert "netto" not in wahl.grund


def test_parameterwahl_meldet_leeres_trainingsfenster(cfg, kerzen):
    """Ein leeres Trainingsfenster wird benannt, statt einen Parameter zu wählen.

    ``train_start >= train_end`` tritt auf, wenn die Aufteilung kein
    Trainingsfenster hergibt; der Richter darf dann weder backtesten noch
    einen leeren Grund liefern.
    """
    strategie = strategien(cfg)["momentum"]
    grenzen = RisikoGrenzen.aus_config(cfg)

    wahl = judge._train_parameter(kerzen, strategie, cfg, grenzen, 0, 0)

    assert wahl.parameter is None
    assert wahl.kennzahlen is None
    assert wahl.grund == "Im Trainingsfenster stand kein auswertbarer Zeitraum zur Verfügung"


def test_ohne_parameter_bleibt_der_schluessel_strategieeindeutig(cfg, kerzen, monkeypatch):
    """Auch ohne gewählten Parameter ist jede Strategie über den Schlüssel trennbar."""
    cfg["validierung"]["zufallslaeufe"] = 0
    cfg["validierung"]["monte_carlo_laeufe"] = 0
    _fakes(monkeypatch, [], gut=False)
    grenzen = RisikoGrenzen.aus_config(cfg)

    urteile = {name: beurteile_walk_forward(kerzen, "TEST", strategie, cfg, grenzen)
               for name, strategie in strategien(cfg).items()}

    schluessel = {name: u.schluessel for name, u in urteile.items()}
    assert all(schluessel.values()), schluessel
    assert len(set(schluessel.values())) == len(schluessel)
    assert schluessel["momentum"] == "momentum|kein_parameter"
    assert schluessel["rsi_reversion"] == "rsi_reversion|kein_parameter"
    assert all(u.urteil == "abgelehnt" for u in urteile.values())
    assert all("netto negativ" in u.gruende[0] for u in urteile.values())


def test_fruehe_ausstiege_behalten_einen_eindeutigen_schluessel(cfg, kerzen, monkeypatch):
    """Auch ohne Trainingsfenster bleibt der Schlüssel gesetzt und strategieeindeutig."""
    grenzen = RisikoGrenzen.aus_config(cfg)
    strategie = strategien(cfg)["momentum"]
    min_kerzen = int(cfg["daten"]["min_kerzen"])

    kurz = kerzen.iloc[: min_kerzen - 1].reset_index(drop=True)
    zu_kurz = beurteile_walk_forward(kurz, "TEST", strategie, cfg, grenzen)

    monkeypatch.setattr(judge, "_aufteilung", lambda n, v, ts=None: None)
    ohne_fenster = beurteile_walk_forward(kerzen, "TEST", strategie, cfg, grenzen)

    assert zu_kurz.urteil == "zu wenig Daten"
    assert ohne_fenster.urteil == "zu wenig Daten"
    assert zu_kurz.gruende and ohne_fenster.gruende
    assert {u.schluessel for u in (zu_kurz, ohne_fenster)} == {"momentum|kein_parameter"}


def test_holdout_gate_nutzt_nur_letzten_block(cfg, kerzen, monkeypatch):
    aufrufe: list[tuple[int, int, int]] = []
    _fakes(monkeypatch, aufrufe, gut=True)
    strategie = strategien(cfg)["ema_cross"]
    grenzen = RisikoGrenzen.aus_config(cfg)
    dev, _, _, _ = _aufteilung(len(kerzen), cfg["validierung"])

    bestanden = Urteil("TEST", strategie.name, {"fast": 10, "slow": 50},
                       strategie.beschreibung, "bestanden")
    pruefe_holdout(bestanden, kerzen, strategie, cfg, grenzen,
                   protokoll=_StillesProtokoll())

    assert aufrufe == [(len(kerzen), dev, len(kerzen))]
    assert bestanden.holdout_bestanden is True
    assert bestanden.holdout["von"] == str(kerzen["ts"].iloc[dev])[:19]
    assert bestanden.holdout["bis"] == str(kerzen["ts"].iloc[-1])[:19]

    aufrufe.clear()
    _fakes(monkeypatch, aufrufe, gut=False)
    abgelehnt = Urteil("TEST", strategie.name, {"fast": 10, "slow": 50},
                       strategie.beschreibung, "bestanden")
    pruefe_holdout(abgelehnt, kerzen, strategie, cfg, grenzen,
                   protokoll=_StillesProtokoll())

    assert aufrufe == [(len(kerzen), dev, len(kerzen))]
    assert abgelehnt.holdout_bestanden is False
    assert abgelehnt.urteil == "abgelehnt"
    assert abgelehnt.holdout["gruende"]
    assert any("Holdout" in g for g in abgelehnt.gruende)


def test_feste_holdout_grenze_trennt_exakt_am_folgetag(cfg):
    v = {**cfg["validierung"], "holdout_grenze": "2023-12-31",
         "holdout_anteil": 0.5}
    ts = pd.date_range("2023-01-01", periods=8_762, freq="h", tz="UTC")
    assert str(ts[8_759])[:19] == "2023-12-31 23:00:00"
    assert str(ts[8_760])[:19] == "2024-01-01 00:00:00"
    auf = _aufteilung(len(ts), v, ts)
    assert auf is not None
    dev, holdout, train, grenzen = auf
    assert (dev, holdout, train) == (8_760, 2, 6_132)
    assert dev + holdout == len(ts)
    assert grenzen[-1] == dev
    assert _aufteilung(len(ts), v, list(ts)) == auf
    assert _aufteilung(len(ts), v, ts.tz_localize(None)) == auf


def test_feste_holdout_grenze_lehnt_unbrauchbare_daten_ab(cfg):
    v = {**cfg["validierung"], "holdout_grenze": "2023-12-31"}
    nur_dev = pd.date_range("2020-01-01", periods=1_000, freq="h", tz="UTC")
    nur_holdout = pd.date_range("2025-01-01", periods=1_000, freq="h", tz="UTC")
    ts = pd.date_range("2023-01-01", periods=8_762, freq="h", tz="UTC")
    unsortiert = pd.DatetimeIndex([ts[1], ts[0], *ts[2:]])
    assert _aufteilung(1_000, v, nur_dev) is None
    assert _aufteilung(1_000, v, nur_holdout) is None
    assert _aufteilung(len(ts), v) is None
    assert _aufteilung(len(ts), v, unsortiert) is None
    with pytest.raises(ValueError, match="holdout_grenze"):
        _aufteilung(len(ts), {**v, "holdout_grenze": "2023-02-30"}, ts)


def test_mit_holdout_grenze_laesst_konfiguration_unveraendert(cfg):
    fest = cfg.mit_holdout_grenze("2023-12-31")
    assert fest["validierung"]["holdout_grenze"] == "2023-12-31"
    assert "holdout_grenze" not in cfg["validierung"]
    with pytest.raises(ValueError, match="holdout_grenze"):
        cfg.mit_holdout_grenze("31.12.2023")


def test_walk_forward_nutzt_feste_holdout_grenze(cfg, kerzen, monkeypatch):
    cfg2 = cfg.mit_holdout_grenze("2023-12-31")
    df = kerzen.copy()
    df["ts"] = pd.date_range("2023-11-01", periods=len(df), freq="h", tz="UTC")
    aufrufe: list[tuple[int, int, int]] = []
    _fakes(monkeypatch, aufrufe)
    strategie = strategien(cfg2)["ema_cross"]
    grenzen = RisikoGrenzen.aus_config(cfg2)
    dev = int((df["ts"] < pd.Timestamp("2024-01-01", tz="UTC")).sum())

    u = beurteile_walk_forward(df, "TEST", strategie, cfg2, grenzen)

    assert dev == 1_464
    assert u.holdout == {}
    assert u.holdout_ab == "2024-01-01 00:00:00"
    assert u.walk_forward_folds
    assert all(ende <= dev for _, _, ende in aufrufe)


def test_holdout_gate_nutzt_feste_grenze(cfg, kerzen, monkeypatch):
    cfg2 = cfg.mit_holdout_grenze("2023-12-31")
    df = kerzen.copy()
    df["ts"] = pd.date_range("2023-11-01", periods=len(df), freq="h", tz="UTC")
    aufrufe: list[tuple[int, int, int]] = []
    _fakes(monkeypatch, aufrufe, gut=True)
    strategie = strategien(cfg2)["ema_cross"]
    grenzen = RisikoGrenzen.aus_config(cfg2)
    dev = int((df["ts"] < pd.Timestamp("2024-01-01", tz="UTC")).sum())
    u = Urteil("TEST", strategie.name, {"fast": 10, "slow": 50},
               strategie.beschreibung, "bestanden")

    pruefe_holdout(u, df, strategie, cfg2, grenzen,
                   protokoll=_StillesProtokoll())

    assert aufrufe == [(len(df), dev, len(df))]
    assert u.holdout_bestanden is True
    assert u.holdout["von"] == "2024-01-01 00:00:00"
    assert u.holdout_ab == "2024-01-01 00:00:00"
