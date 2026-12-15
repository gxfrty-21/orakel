from __future__ import annotations

import json
import sqlite3

import pandas as pd
import pytest

from orakel.datenakte import erstelle_datenakte
from orakel.kern.db import Facts
from orakel.kern.paper import tick
from orakel.paper_diagnose import (
    FENSTER,
    MIN_TRADES,
    backtest_renditen,
    bayes_wahrscheinlichkeit,
    cusum,
    diagnose,
    kalibriere,
    paper_trades,
    psr,
)

STRATEGIE = "ema_cross"
SCHLUESSEL = "ema_cross|fast=10,slow=50"


def _backtest(
    db: Facts, renditen: list[float], strategie: str = STRATEGIE,
    *, zeitrahmen: str = "M15",
) -> int:
    trades = [
        {
            "einstieg": f"2026-01-01T{i // 60:02d}:{i % 60:02d}:00",
            "ausstieg": f"2026-01-01T{(i + 30) // 60:02d}:{(i + 30) % 60:02d}:00",
            "stueck": 1.0,
            "netto": float(rendite),
            "rendite_pct": float(rendite),
            "grund": "Signal",
        }
        for i, rendite in enumerate(renditen)
    ]
    return db.validierung_speichern(
        "TEST", strategie, f"{strategie}|referenz", {}, "bestanden", "Test", {},
        trades, lauf="L1", zeitrahmen=zeitrahmen,
    )


def _paper(
    db: Facts, renditen: list[float], strategie: str = SCHLUESSEL,
    *, validierung_id: int = 1,
) -> None:
    """Legt geschlossene Paper-Runden über die echte Entscheidungsschnittstelle an."""
    for i, rendite in enumerate(renditen):
        buy = 100.0
        sell = buy * (1.0 + float(rendite) / 100.0)
        db.entscheid_speichern(
            "TEST", "kaufen", 1.0, buy, strategie,
            "ausgeführt (Paper)", True, [],
        )
        db.entscheid_speichern(
            "TEST", "verkaufen", 1.0, sell,
            json.dumps({"schluessel": strategie, "validierung_id": validierung_id}),
            "ausgeführt (Paper, Signal)", True,
            ["Signal", f"Netto {float(rendite):.2f}"],
        )


def _verlauf(n: int = 60) -> list[float]:
    """Positive Grundrendite mit wechselnden Verlusten, aber positiver Erwartung."""
    return [0.8 if i % 3 else -0.4 for i in range(n)]


def _tabellen(db: Facts) -> dict[str, list[tuple]]:
    abfragen = {
        "entscheide": "SELECT * FROM entscheide ORDER BY 1",
        "trades": "SELECT * FROM trades ORDER BY 1",
        "validierungen": "SELECT * FROM validierungen ORDER BY 1",
        "positionen": "SELECT * FROM positionen ORDER BY 1",
        "konto": "SELECT * FROM konto ORDER BY 1",
        "zustand": "SELECT * FROM zustand ORDER BY 1",
        "auswahl": "SELECT * FROM auswahl ORDER BY 1",
    }
    with db.conn() as c:
        return {
            tabelle: [tuple(zeile) for zeile in c.execute(sql)]
            for tabelle, sql in abfragen.items()
        }


def test_psr_positive_renditen_ist_hoch():
    wert = psr([0.01, 0.02, 0.015, -0.005, 0.01, 0.02] * 5)

    assert wert is not None
    assert 0.5 < wert <= 1.0


def test_psr_gegen_bekannten_referenzwert():
    wert = psr([0.01, 0.02, -0.005, 0.015, 0.0, 0.01, -0.01, 0.02, 0.005, -0.002])

    assert wert == pytest.approx(0.9640936457079119, abs=1e-12)


def test_psr_zu_wenig_werte_bleibt_leer():
    assert psr([0.01, 0.02, -0.01]) is None


def test_cusum_waechst_bei_unterperformance():
    unter = cusum([-1.0] * 10, 0.0, 1.0)
    ueber = cusum([1.0] * 10, 0.0, 1.0)

    assert unter is not None and unter > 0
    assert ueber == 0.0
    assert cusum([-1.0] * 3, 0.0, 1.0) == pytest.approx(1.5)


def test_bayes_positive_renditen_ueber_negativen():
    positiv = bayes_wahrscheinlichkeit([0.1] * 30, 0.2)
    negativ = bayes_wahrscheinlichkeit([-0.1] * 30, 0.2)

    assert positiv is not None and positiv > 0.5
    assert negativ is not None and negativ < 0.5


def test_bayes_gegen_bekannten_referenzwert():
    wert = bayes_wahrscheinlichkeit([0.1] * 10, 0.2)

    assert wert == pytest.approx(0.9341659919885928, abs=1e-12)


def test_kalibrierung_liefert_schwellen_aus_backtest():
    kal = kalibriere(_verlauf(80), fenster=FENSTER, paper_n=MIN_TRADES)

    assert kal["backtest_trades"] == 80
    assert kal["psr_schwelle"] is not None
    assert kal["cusum_schwelle"] is not None
    assert kal["bayes_schwelle"] is not None
    assert 0.0 <= kal["psr_schwelle"] <= 1.0
    assert 0.0 <= kal["bayes_schwelle"] <= 1.0
    assert kal["cusum_schwelle"] >= 0.0


def test_kalibrierung_braucht_zehn_fenster():
    knapp = kalibriere(_verlauf(30), fenster=FENSTER, paper_n=MIN_TRADES)
    genug = kalibriere(_verlauf(40), fenster=FENSTER, paper_n=MIN_TRADES)

    assert knapp["psr_fenster"] == 1
    assert knapp["psr_schwelle"] is None
    assert knapp["cusum_schwelle"] is None
    assert knapp["bayes_schwelle"] is None
    assert genug["psr_fenster"] == 11
    assert genug["psr_schwelle"] is not None


def test_paper_trades_liest_netto_und_strategie(cfg):
    db = Facts(cfg.db_pfad)
    _paper(db, [2.5, -1.0])

    trades = paper_trades(db.pfad)

    assert len(trades) == 2
    assert trades[0].strategie == STRATEGIE
    assert trades[0].netto == pytest.approx(2.5)
    assert trades[0].rendite_pct == pytest.approx(2.5)
    assert trades[0].validierung_id == 1
    assert trades[1].netto == pytest.approx(-1.0)


def test_offene_runde_zaehlt_nicht_als_trade(cfg):
    db = Facts(cfg.db_pfad)
    db.entscheid_speichern(
        "TEST", "kaufen", 1.0, 100.0, SCHLUESSEL,
        "ausgeführt (Paper)", True, [],
    )

    assert paper_trades(db.pfad) == []


def test_zu_wenige_paper_trades_lassen_werte_leer(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, [0.5] * (MIN_TRADES - 1))

    ergebnis = diagnose(cfg.db_pfad)

    zeile = ergebnis["strategien"][0]
    assert zeile["strategie"] == STRATEGIE
    assert zeile["paper_trades"] == MIN_TRADES - 1
    assert zeile["psr"] is None
    assert zeile["cusum"] is None
    assert zeile["bayes"] is None
    assert zeile["status"] == "zu_wenig_daten"
    assert "mindestens" in zeile["grund"]


def test_zu_wenig_backtest_trades_lassen_werte_leer(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(5))
    _paper(db, [0.5] * MIN_TRADES)

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["psr"] is None
    assert zeile["cusum"] is None
    assert zeile["bayes"] is None
    assert zeile["status"] == "zu_wenig_daten"
    assert "Backtest-Referenz" in zeile["grund"]


def test_30_bis_39_backtest_trades_bleiben_leer(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(30))
    _paper(db, _verlauf(MIN_TRADES))

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["psr"] is None
    assert zeile["cusum"] is None
    assert zeile["bayes"] is None
    assert zeile["status"] == "zu_wenig_daten"
    assert "39" in zeile["grund"]


def test_39_backtest_trades_liefern_schwellen(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(39))
    _paper(db, _verlauf(MIN_TRADES))

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["psr"] is not None
    assert zeile["cusum"] is not None
    assert zeile["bayes"] is not None
    assert zeile["schwellen"]["psr"] is not None
    assert zeile["schwellen"]["cusum"] is not None
    assert zeile["schwellen"]["bayes"] is not None


def test_paper_trade_nutzt_autorierende_validierung(cfg):
    db = Facts(cfg.db_pfad)
    vid = _backtest(db, _verlauf(39))
    _backtest(db, [9.0] * 39)
    _paper(db, _verlauf(MIN_TRADES), validierung_id=vid)

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["kalibrierung"]["referenz_mittel_pct"] == pytest.approx(0.4, abs=1e-3)


def test_zeitrahmen_parameter_ueberschreibt_alten_bericht(cfg):
    db = Facts(cfg.db_pfad)
    db.validierung_speichern(
        "TEST", STRATEGIE, f"{STRATEGIE}|referenz", {}, "bestanden", "Test",
        {"zeitrahmen": "H1"},
        [{"einstieg": "2026-01-01T00:00:00", "ausstieg": "2026-01-01T01:00:00",
          "stueck": 1.0, "netto": 1.0, "rendite_pct": 1.0, "grund": "Signal"}],
        lauf="L1", zeitrahmen="M15",
    )

    assert backtest_renditen(cfg.db_pfad)[STRATEGIE] == pytest.approx([0.01])


def test_diagnose_liefert_werte_und_schwellen(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, _verlauf(MIN_TRADES))

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["paper_trades"] == MIN_TRADES
    assert zeile["psr"] is not None
    assert zeile["cusum"] is not None
    assert zeile["bayes"] is not None
    assert len(zeile["psr_verlauf"]) == 1
    assert zeile["schwellen"]["psr"] is not None
    assert zeile["schwellen"]["cusum"] is not None
    assert zeile["schwellen"]["bayes"] is not None
    assert zeile["status"] in {"unauffaellig", "beobachten", "teilweise_kalibriert"}


def test_diagnose_erkennt_unterperformance(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, [-0.5] * MIN_TRADES)

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["status"] == "beobachten"
    assert zeile["hinweise"]


def test_konstante_paper_renditen_sind_nicht_unauffaellig(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, [0.5] * MIN_TRADES)

    zeile = diagnose(cfg.db_pfad)["strategien"][0]

    assert zeile["psr"] is None
    assert zeile["status"] != "unauffaellig"
    assert "PSR" in zeile["grund"]


def test_diagnose_schreibt_nichts(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, _verlauf(MIN_TRADES))
    vorher = _tabellen(db)

    diagnose(cfg.db_pfad)

    assert _tabellen(db) == vorher


def test_neueste_validierung_ohne_trades_loescht_referenz_nicht(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, [1.0, 2.0])
    db.validierung_speichern(
        "TEST", STRATEGIE, f"{STRATEGIE}|referenz", {}, "zu wenig Daten", "Neu", {},
        [], lauf="L2",
    )

    assert backtest_renditen(cfg.db_pfad)[STRATEGIE] == pytest.approx([0.01, 0.02])


def test_alte_h1_validierung_bleibt_bei_m15_ausgeschlossen(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, [1.0, 2.0])
    _backtest(db, [9.0, 9.0], zeitrahmen="H1")

    assert backtest_renditen(cfg.db_pfad)[STRATEGIE] == pytest.approx([0.01, 0.02])


def test_h1_referenz_wird_nicht_mit_m15_gemischt(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, _verlauf(MIN_TRADES))

    assert backtest_renditen(cfg.db_pfad, zeitrahmen="H1") == {}
    zeile = diagnose(cfg.db_pfad, zeitrahmen="H1")["strategien"][0]
    assert zeile["psr"] is None
    assert zeile["status"] == "zu_wenig_daten"
    assert "H1" in zeile["grund"]


def test_diagnose_legt_keine_tabellen_an(tmp_path):
    pfad = tmp_path / "leer.db"
    sqlite3.connect(pfad).close()

    with pytest.raises(ValueError, match="erwartete Tabellen"):
        diagnose(pfad)

    verbindung = sqlite3.connect(pfad)
    try:
        assert verbindung.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
        ).fetchone()[0] == 0
    finally:
        verbindung.close()


def test_backtest_renditen_nutzt_nur_neueste_validierung_mit_trades(cfg):
    db = Facts(cfg.db_pfad)
    _backtest(db, [1.0, 2.0])
    # Gleicher Symbol-/Schlüssel: Die neuere Zeile ersetzt die alte Referenz.
    db.validierung_speichern(
        "TEST", STRATEGIE, f"{STRATEGIE}|referenz", {}, "abgelehnt", "Neu", {},
        [{"einstieg": "2026-01-02T00:00:00", "ausstieg": "2026-01-02T01:00:00",
          "stueck": 1.0, "netto": -3.0, "rendite_pct": -3.0, "grund": "Signal"}],
        lauf="L1",
    )

    assert backtest_renditen(cfg.db_pfad)[STRATEGIE] == pytest.approx([-0.03])


def test_diagnose_prueft_parameter(cfg):
    with pytest.raises(ValueError, match="fenster"):
        diagnose(cfg.db_pfad, fenster=3)
    with pytest.raises(ValueError, match="min_trades"):
        diagnose(cfg.db_pfad, fenster=10, min_trades=5)


def test_echter_paper_stop_roundtrip_wird_rekonstruiert(cfg):
    db = Facts(cfg.db_pfad)
    ts = pd.date_range(
        end=pd.Timestamp.now(tz="UTC").floor("15min"), periods=400, freq="15min",
        tz="UTC",
    )
    close = [100.0 * (1.0008 ** i) for i in range(400)]
    kerzen = pd.DataFrame({
        "ts": ts,
        "open": [wert * 0.9998 for wert in close],
        "high": [wert * 1.0015 for wert in close],
        "low": [wert * 0.9985 for wert in close],
        "close": close,
        "volume": [100.0] * 400,
    })
    db.kerzen_speichern("TEST", "M15", kerzen.to_dict("records"))
    erstelle_datenakte(db, cfg, "TEST", "M15")
    vid = db.validierung_speichern(
        "TEST", "ema_cross", SCHLUESSEL, {"fast": 10, "slow": 50},
        "bestanden", "Test", {"out_of_sample": {"profit_factor": 1.4}, "gruende": []},
        lauf="L1",
    )
    db.zustand_setzen("letzter_lauf_id", "L1")
    db.auswahl_setzen("TEST", SCHLUESSEL, vid)

    tick(cfg, db)
    position = db.positionen()[0]
    stop = float(position["stop"])
    letzte = kerzen.iloc[-1].to_dict()
    letzte["low"] = stop * 0.95
    letzte["open"] = stop * 0.99
    db.kerzen_speichern("TEST", "M15", [letzte])
    tick(cfg, db)

    trades = paper_trades(db.pfad)
    assert len(trades) == 1
    assert trades[0].symbol == "TEST"
    assert trades[0].grund == "Stop"
    assert trades[0].netto < 0
    assert diagnose(db.pfad)["strategien"][0]["paper_trades"] == 1


def test_cli_tabelle_bleibt_lesbar(cfg, capsys):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, _verlauf(MIN_TRADES))

    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "paper-diagnose",
        "--db", str(cfg.db_pfad),
    ])

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "geaendert" in ausgabe
    assert "\ufffd" not in ausgabe


def test_cli_liefert_json(cfg, capsys):
    db = Facts(cfg.db_pfad)
    _backtest(db, _verlauf(80))
    _paper(db, _verlauf(MIN_TRADES))

    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "paper-diagnose",
        "--db", str(cfg.db_pfad), "--json",
    ])

    assert code == 0
    ausgabe = json.loads(capsys.readouterr().out)
    assert ausgabe["read_only"] is True
    assert ausgabe["strategien"][0]["paper_trades"] == MIN_TRADES
