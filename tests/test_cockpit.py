"""Tests für das Paper-Cockpit (``cockpit.cockpit_block``) aus SQLite.

``cockpit.loop_block`` wird mit eingesetztem ``mt5_block`` bzw. ``mt5_ohne``
geprüft; echte MT5-Demodaten werden hier nicht gelesen.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from orakel import cockpit
from orakel.config import Config
from orakel.kern.db import Facts

JETZT = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
ZURICH = ZoneInfo("Europe/Zurich")


def _konto(db: Facts, zeit: datetime, equity: float, cash: float = 1000.0) -> None:
    with db.conn() as c:
        c.execute(
            "INSERT INTO konto(zeit,equity,cash,positionen,hoechststand) VALUES (?,?,?,?,?)",
            (zeit.isoformat(), equity, cash, 0, equity),
        )


def _kerze(db: Facts, symbol: str, ts: datetime, close: float) -> None:
    with db.conn() as c:
        c.execute(
            "INSERT INTO kerzen(symbol,zeitrahmen,ts,open,high,low,close,volume)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (symbol, "M15", ts.isoformat(), close, close, close, close, 1.0),
        )


@pytest.fixture
def db(cfg: Config) -> Facts:
    return Facts(cfg.db_pfad)


def test_leere_db_erfindet_keine_zahlen(cfg: Config, db: Facts) -> None:
    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    assert block["konto"]["equity"] is None
    assert block["konto"]["cash"] is None
    assert block["konto"]["start_kapital"] == cfg.start_kapital
    assert block["positionen"] == []
    assert block["positionen_ergebnis"] is None
    for zeitraum in ("heute", "7t", "1m"):
        gewinn = block["gewinn"][zeitraum]
        assert gewinn["betrag"] is None
        assert gewinn["pct"] is None
        assert gewinn["verlauf"] == []
    assert block["bot"]["zustand"] == "nie"
    assert block["bot"]["letzter_takt"] is None
    assert block["bot"]["alter_sekunden"] is None


def test_gewinn_heute_7t_und_1m(cfg: Config, db: Facts) -> None:
    tagesbeginn = JETZT.astimezone(ZURICH).replace(hour=0, minute=0, second=0, microsecond=0)
    _konto(db, tagesbeginn.astimezone(timezone.utc) - timedelta(days=20), 100_000.0)
    _konto(db, tagesbeginn.astimezone(timezone.utc) - timedelta(minutes=1), 101_000.0)
    _konto(db, tagesbeginn.astimezone(timezone.utc) + timedelta(hours=1), 102_000.0)
    _konto(db, JETZT - timedelta(days=8), 99_000.0)
    _konto(db, JETZT - timedelta(minutes=5), 103_000.0)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    heute, woche, monat = (block["gewinn"][k] for k in ("heute", "7t", "1m"))

    assert block["konto"]["equity"] == 103_000.0
    assert heute["basis"] == 101_000.0
    assert heute["betrag"] == 2_000.0
    assert heute["pct"] == pytest.approx(1.98, abs=0.01)
    assert heute["seit_start"] is False
    assert heute["seit"] == tagesbeginn.astimezone(timezone.utc).replace(microsecond=0).isoformat()
    # Für 7 Tage zählt der letzte Wert vor der Grenze, also der von vor 8 Tagen.
    assert woche["basis"] == 99_000.0
    assert woche["betrag"] == 4_000.0
    assert monat["basis"] == 100_000.0
    assert monat["betrag"] == 3_000.0
    assert monat["pct"] == pytest.approx(3.0)


def test_start_im_zeitraum_nimmt_das_startkapital(cfg: Config, db: Facts) -> None:
    _konto(db, JETZT - timedelta(hours=2), cfg.start_kapital)
    _konto(db, JETZT - timedelta(minutes=10), cfg.start_kapital + 500.0)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    for zeitraum in ("heute", "7t", "1m"):
        gewinn = block["gewinn"][zeitraum]
        assert gewinn["seit_start"] is True, zeitraum
        assert gewinn["basis"] == cfg.start_kapital, zeitraum
        assert gewinn["betrag"] == 500.0, zeitraum
        assert gewinn["verlauf"][0][0] <= (JETZT - timedelta(hours=2)).isoformat()


def test_verlauf_bleibt_bei_hoechstens_120_punkten(cfg: Config, db: Facts) -> None:
    for i in range(300):
        _konto(db, JETZT - timedelta(minutes=300 - i), 100_000.0 + i)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    for zeitraum in ("heute", "7t", "1m"):
        verlauf = block["gewinn"][zeitraum]["verlauf"]
        assert 2 <= len(verlauf) <= cockpit.MAX_PUNKTE, zeitraum
        assert verlauf[0][0] <= verlauf[-1][0]


def test_uebersicht_ueber_mehrere_tage_mit_offener_position(cfg: Config, db: Facts) -> None:
    # Kontozeilen über Tage; die Zeile um 23:30 UTC liegt bereits nach Zürcher
    # Mitternacht, die um 22:55 UTC noch davor.
    _konto(db, datetime(2026, 1, 7, 12, 0, tzinfo=timezone.utc), 99_800.0)
    _konto(db, datetime(2026, 1, 9, 9, 0, tzinfo=timezone.utc), 100_800.0)
    _konto(db, datetime(2026, 1, 12, 15, 0, tzinfo=timezone.utc), 101_200.0)
    _konto(db, datetime(2026, 1, 14, 22, 55, tzinfo=timezone.utc), 101_500.0)
    _konto(db, datetime(2026, 1, 14, 23, 30, tzinfo=timezone.utc), 101_900.0)
    _konto(db, JETZT - timedelta(minutes=5), 102_400.0)
    db.position_setzen("AAPL", 10.0, 100.0, 90.0, "ema",
                       (JETZT - timedelta(hours=14)).isoformat())
    _kerze(db, "AAPL", JETZT - timedelta(minutes=15), 110.0)
    _kerze(db, "AAPL", JETZT, 111.0)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    mitternacht = (JETZT.astimezone(ZURICH).replace(hour=0, minute=0, second=0, microsecond=0)
                   .astimezone(timezone.utc))
    mitternacht_iso = mitternacht.replace(microsecond=0).isoformat()

    # «Heute» beginnt in Zürich, nicht um UTC-Mitternacht: Basis ist die Zeile
    # von 22:55 UTC, nicht die von 23:30 UTC.
    heute = block["gewinn"]["heute"]
    assert heute["seit"] == mitternacht_iso
    assert heute["basis"] == 101_500.0
    assert heute["betrag"] == 900.0
    assert heute["pct"] == pytest.approx(0.89, abs=0.01)
    assert heute["seit_start"] is False
    assert heute["verlauf"] == [
        [mitternacht_iso, 101_500.0],
        ["2026-01-14T23:30:00+00:00", 101_900.0],
        ["2026-01-15T11:55:00+00:00", 102_400.0],
    ]

    # 7 Tage: Basis ist die letzte Zeile vor der Grenze (8. Januar 12:00 UTC).
    woche = block["gewinn"]["7t"]
    assert woche["basis"] == 99_800.0
    assert woche["betrag"] == 2_600.0
    assert len(woche["verlauf"]) == 6  # Grenzpunkt und fünf Zeilen danach
    assert woche["verlauf"][0] == ["2026-01-08T12:00:00+00:00", 99_800.0]
    assert woche["verlauf"][-1] == ["2026-01-15T11:55:00+00:00", 102_400.0]

    # 1 Monat: Der Bot ist erst im Zeitraum gestartet, Basis ist das Startkapital.
    monat = block["gewinn"]["1m"]
    assert monat["seit_start"] is True
    assert monat["basis"] == cfg.start_kapital
    assert monat["basis"] == 100_000.0
    assert monat["betrag"] == 2_400.0
    assert len(monat["verlauf"]) == 7  # Startpunkt plus sechs Kontozeilen
    assert monat["verlauf"][0] == ["2026-01-07T12:00:00+00:00", 100_000.0]

    # Eine offene Position mit letztem M15-Kurs und unrealisiertem Ergebnis.
    (position,) = block["positionen"]
    assert position["symbol"] == "AAPL"
    assert position["kurs"] == 111.0
    assert position["wert"] == 1_110.0
    assert position["ergebnis"] == 110.0
    assert position["ergebnis_pct"] == pytest.approx(11.0)
    assert position["kurs_veraltet"] is False
    assert position["kurs_alter_sekunden"] == 0
    assert block["positionen_ergebnis"] == 110.0
    assert block["konto"]["equity"] == 102_400.0
    assert block["konto"]["zeit"] == "2026-01-15T11:55:00+00:00"


def test_botstatus_laeuft_steht_gestoppt_und_nie(cfg: Config, db: Facts) -> None:
    assert cockpit.cockpit_block(cfg, db, jetzt=JETZT)["bot"]["zustand"] == "nie"

    db.zustand_setzen("paper_letzter_tick", (JETZT - timedelta(seconds=30)).isoformat())
    laeuft = cockpit.cockpit_block(cfg, db, jetzt=JETZT)["bot"]
    assert laeuft["zustand"] == "laeuft"
    assert laeuft["alter_sekunden"] == 30

    db.zustand_setzen("paper_letzter_tick", (JETZT - timedelta(hours=3)).isoformat())
    steht = cockpit.cockpit_block(cfg, db, jetzt=JETZT)["bot"]
    assert steht["zustand"] == "steht"
    assert steht["alter_sekunden"] == 3 * 3600

    db.zustand_setzen("risiko_stopp", {"grund": "Drawdown 10 % überschritten"})
    gestoppt = cockpit.cockpit_block(cfg, db, jetzt=JETZT)["bot"]
    assert gestoppt["zustand"] == "gestoppt"
    assert "Drawdown" in gestoppt["text"]


def test_offene_position_mit_letztem_kurs(cfg: Config, db: Facts) -> None:
    db.position_setzen("AAPL", 10.0, 100.0, 90.0, "ema", (JETZT - timedelta(days=1)).isoformat())
    _kerze(db, "AAPL", JETZT - timedelta(minutes=15), 110.0)
    _kerze(db, "AAPL", JETZT, 112.0)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    (position,) = block["positionen"]
    assert position["symbol"] == "AAPL"
    assert position["kurs"] == 112.0
    assert position["wert"] == 1_120.0
    assert position["ergebnis"] == 120.0
    assert position["ergebnis_pct"] == pytest.approx(12.0)
    assert position["kurs_veraltet"] is False
    assert position["kurs_alter_sekunden"] == 0
    assert block["positionen_ergebnis"] == 120.0


def test_veralteter_m15_kurs_wird_markiert_und_nicht_bewertet(cfg: Config, db: Facts) -> None:
    db.position_setzen("AAPL", 10.0, 100.0, 90.0, "ema",
                       (JETZT - timedelta(days=1)).isoformat())
    db.position_setzen("MSFT", 5.0, 200.0, 180.0, "trend_regime",
                       (JETZT - timedelta(days=1)).isoformat())
    _kerze(db, "AAPL", JETZT - timedelta(minutes=15), 99.90)
    _kerze(db, "MSFT", JETZT - timedelta(hours=5), 275.63)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    nach_symbol = {p["symbol"]: p for p in block["positionen"]}

    aapl = nach_symbol["AAPL"]
    assert aapl["kurs"] == 99.90
    assert aapl["kurs_ts"] == (JETZT - timedelta(minutes=15)).isoformat()
    assert aapl["kurs_alter_sekunden"] == 900
    assert aapl["kurs_veraltet"] is False
    assert aapl["ergebnis"] == -1.0
    assert aapl["ergebnis_pct"] == pytest.approx(-0.1)

    msft = nach_symbol["MSFT"]
    assert msft["kurs"] == 275.63
    assert msft["kurs_ts"] == (JETZT - timedelta(hours=5)).isoformat()
    assert msft["kurs_alter_sekunden"] == 5 * 3600
    assert msft["kurs_veraltet"] is True
    assert msft["ergebnis"] is None
    assert msft["ergebnis_pct"] is None
    # Nur der frische Kurs zählt. Die alte Scheinrechnung (378.15 USD plus
    # -1.00 USD ergäbe 377.15 USD) darf nicht in die Summe einfliessen.
    assert block["positionen_ergebnis"] == -1.0


def test_ohne_frischen_kurs_bleibt_die_summe_leer(cfg: Config, db: Facts) -> None:
    db.position_setzen("MSFT", 5.0, 200.0, 180.0, "trend_regime",
                       (JETZT - timedelta(days=1)).isoformat())
    _kerze(db, "MSFT", JETZT - timedelta(hours=4, seconds=1), 275.63)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    (position,) = block["positionen"]
    assert position["kurs"] == 275.63
    assert position["kurs_ts"] == (JETZT - timedelta(hours=4, seconds=1)).isoformat()
    assert position["kurs_alter_sekunden"] == 4 * 3600 + 1
    assert position["kurs_veraltet"] is True
    assert position["ergebnis"] is None
    assert position["ergebnis_pct"] is None
    assert block["positionen_ergebnis"] is None


def test_m15_frischegrenze_erlaubt_genau_vier_stunden(cfg: Config, db: Facts) -> None:
    # Die Grenze ist ``alter > 4 h``; genau 4 h ist noch frisch.
    db.position_setzen("AAPL", 10.0, 100.0, 90.0, "ema",
                       (JETZT - timedelta(days=1)).isoformat())
    _kerze(db, "AAPL", JETZT - timedelta(hours=4), 101.0)

    position = cockpit.cockpit_block(cfg, db, jetzt=JETZT)["positionen"][0]
    assert position["kurs_alter_sekunden"] == 4 * 3600
    assert position["kurs_veraltet"] is False
    assert position["ergebnis"] == 10.0


def test_m15_kurs_knapp_ueber_vier_stunden_ist_veraltet(cfg: Config, db: Facts) -> None:
    db.position_setzen("AAPL", 10.0, 100.0, 90.0, "ema",
                       (JETZT - timedelta(days=1)).isoformat())
    _kerze(db, "AAPL", JETZT - timedelta(hours=4) - timedelta(microseconds=500), 101.0)

    block = cockpit.cockpit_block(cfg, db, jetzt=JETZT)
    position = block["positionen"][0]
    # Die Anzeige kürzt auf ganze Sekunden; die Frischeprüfung nutzt das
    # ungekürzte Alter und markiert 4 h plus 500 µs deshalb als veraltet.
    assert position["kurs_alter_sekunden"] == 4 * 3600
    assert position["kurs_veraltet"] is True
    assert position["ergebnis"] is None
    assert block["positionen_ergebnis"] is None


def _gewicht(db: Facts, strategie: str, gewicht: float, trades: int = 0,
             berechnet_at: str = "2026-01-15T10:00:00+00:00") -> None:
    with db.conn() as c:
        c.execute(
            "INSERT INTO strategie_gewichte(strategie,gewicht,trades,berechnet_at)"
            " VALUES (?,?,?,?)",
            (strategie, gewicht, trades, berechnet_at),
        )


def _auswahl(db: Facts, symbol: str, schluessel: str) -> None:
    with db.conn() as c:
        c.execute(
            "INSERT INTO auswahl(symbol,schluessel,validierung_id,zeit) VALUES (?,?,?,?)",
            (symbol, schluessel, 1, "2026-01-01T00:00:00+00:00"),
        )


def _mt5(
    trades: list | None = None,
    *,
    wert: float | None = 100_000.0,
    waehrung: str | None = "CHF",
    konto_id: int = 5060216872,
    pruefung_ok: bool = True,
    trades_fehler: str | None = None,
    ok: bool = True,
) -> dict:
    return {
        "ok": ok,
        "verfuegbar": ok,
        "fehler": None if ok else "MT5 nicht erreichbar",
        "gelesen": "2027-01-01T00:00:00+00:00",
        "quelle": "MetaTrader5",
        "konto": {
            "konto_id": konto_id, "server": "MetaQuotes-Demo",
            "waehrung": waehrung, "kontotyp": "demo", "demo": True,
            "trade_mode": 0, "balance": wert, "equity": wert,
        } if ok else None,
        "konto_pruefung": {"ok": pruefung_ok} if ok else None,
        "positionen": [],
        "trades": [] if trades is None else trades,
        "trades_fehler": trades_fehler,
    }


def test_loop_ohne_mt5_bleibt_leer_trotz_papierkonto(cfg: Config, db: Facts) -> None:
    _konto(db, JETZT - timedelta(hours=1), 100_395.51)
    _auswahl(db, "US500", "ema_cross|fast=10,slow=100")

    block = cockpit.loop_block(cfg, db, jetzt=JETZT, mt5_block=None)

    assert block["konto"] == {
        "wert": None, "waehrung": None, "konto_id": None,
        "server": None, "zeit": None,
    }
    assert block["verlauf"] == []
    assert block["zeitraum"] == {"betrag": None, "pct": None, "start": None}
    assert block["gewichte"] == []
    assert block["berechnet_at"] is None
    assert block["geschlossene_trades"] is None
    assert block["fortschritt"] == {"strategien": 1, "mit_gewicht": 0, "prozent": 0.0}


def test_loop_nutzt_demo_kontostand_und_waehrung_ohne_trades(cfg: Config, db: Facts) -> None:
    _konto(db, JETZT - timedelta(days=20), 100_000.0)
    _konto(db, JETZT - timedelta(hours=1), 100_395.51)
    _auswahl(db, "US500", "ema_cross|fast=10,slow=100")

    block = cockpit.loop_block(
        cfg, db, jetzt=JETZT, mt5_block=_mt5([], wert=100_000.0, waehrung="CHF")
    )

    assert block["konto"]["wert"] == 100_000.0
    assert block["konto"]["waehrung"] == "CHF"
    assert block["konto"]["konto_id"] == 5060216872
    assert block["konto"]["server"] == "MetaQuotes-Demo"
    assert block["konto"]["zeit"] == "2027-01-01T00:00:00+00:00"
    assert block["verlauf"] == []
    assert block["zeitraum"] == {"betrag": None, "pct": None, "start": None}
    assert block["gewichte"] == []
    assert block["geschlossene_trades"] == 0
    assert block["fortschritt"] == {"strategien": 1, "mit_gewicht": 0, "prozent": 0.0}


def test_loop_verlauf_nur_aus_geschlossenen_demo_trades(cfg: Config, db: Facts) -> None:
    _konto(db, JETZT - timedelta(hours=1), 999_999.0)
    trades = [
        {"geschlossen": "2027-01-02T10:00:00+00:00", "netto": 200.0},
        {"geschlossen": "2027-01-01T10:00:00+00:00", "netto": 100.0},
        {"geschlossen": "2027-01-03T10:00:00+00:00", "netto": -50.0},
    ]

    block = cockpit.loop_block(
        cfg, db, jetzt=JETZT, mt5_block=_mt5(trades, wert=100_250.0)
    )

    assert block["konto"]["wert"] == 100_250.0
    assert block["geschlossene_trades"] == 3
    assert block["zeitraum"] == {"betrag": 250.0, "pct": 0.25, "start": 100_000.0}
    assert block["verlauf"] == [
        ["2027-01-01T10:00:00+00:00", 100_000.0],
        ["2027-01-01T10:00:00+00:00", 100_100.0],
        ["2027-01-02T10:00:00+00:00", 100_300.0],
        ["2027-01-03T10:00:00+00:00", 100_250.0],
    ]


def test_loop_ohne_geprueftes_demo_konto_bleibt_leer(cfg: Config, db: Facts) -> None:
    _konto(db, JETZT - timedelta(hours=1), 100_395.51)
    _auswahl(db, "US500", "ema_cross|fast=10,slow=100")

    for block_mt5 in (
        _mt5([], pruefung_ok=False),
        _mt5([], konto_id=111111111),
        _mt5([], ok=False),
    ):
        block = cockpit.loop_block(cfg, db, jetzt=JETZT, mt5_block=block_mt5)
        assert block["konto"]["wert"] is None
        assert block["konto"]["waehrung"] is None
        assert block["konto"]["konto_id"] is None
        assert block["geschlossene_trades"] is None
        assert block["verlauf"] == []


def test_loop_gewichte_sortiert_und_fortschritt(cfg: Config, db: Facts) -> None:
    _auswahl(db, "US500", "ema_cross|fast=10,slow=100")
    _auswahl(db, "EURUSD", "donchian|n=20")
    _gewicht(db, "ema_cross", 0.3, 4, "2026-01-14T09:00:00+00:00")
    _gewicht(db, "donchian", 0.7, 9, "2026-01-15T10:30:00+00:00")

    block = cockpit.loop_block(cfg, db, jetzt=JETZT, mt5_block=_mt5([{}, {}, {}]))

    assert [g["strategie"] for g in block["gewichte"]] == ["donchian", "ema_cross"]
    assert [g["prozent"] for g in block["gewichte"]] == [70.0, 30.0]
    assert [g["trades"] for g in block["gewichte"]] == [9, 4]
    assert block["berechnet_at"] == "2026-01-15T10:30:00+00:00"
    assert block["geschlossene_trades"] == 3
    assert block["fortschritt"] == {"strategien": 2, "mit_gewicht": 2, "prozent": 100.0}


def test_loop_teilweise_gewichtet_und_trades_unbekannt(cfg: Config, db: Facts) -> None:
    _auswahl(db, "US500", "ema_cross|fast=10,slow=100")
    _auswahl(db, "EURUSD", "donchian|n=20")
    _gewicht(db, "ema_cross", 1.0, 6)
    mt5_block = _mt5([], trades_fehler="Historie nicht lesbar")
    mt5_block["trades"] = None

    block = cockpit.loop_block(cfg, db, jetzt=JETZT, mt5_block=mt5_block)

    assert block["konto"]["wert"] == 100_000.0
    assert block["geschlossene_trades"] is None
    assert block["fortschritt"] == {"strategien": 2, "mit_gewicht": 1, "prozent": 50.0}


def test_loop_ohne_gewichtstabelle_bleibt_leer(cfg: Config, db: Facts) -> None:
    with db.conn() as c:
        c.execute("DROP TABLE strategie_gewichte")
    _auswahl(db, "US500", "ema_cross|fast=10,slow=100")

    block = cockpit.loop_block(cfg, db, jetzt=JETZT, mt5_block=_mt5([]))

    assert block["gewichte"] == []
    assert block["fortschritt"]["prozent"] == 0.0
