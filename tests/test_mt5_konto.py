"""MT5-Kontolesung (nur lesend).

Die Tests benutzen ein Fake-MT5-Modul und ein injiziertes Konto; sie öffnen
weder ein Terminal noch ein Konto und rufen nie eine Orderfunktion auf.
"""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

from orakel import mt5_konto
from orakel.config import Config

JETZT = datetime(2026, 12, 25, 12, 30, tzinfo=timezone.utc)


class FakeMT5:
    """Minimales MT5-Modul; protokolliert jeden Aufruf."""

    def __init__(
        self,
        *,
        konto: Any = None,
        positionen: Any = (),
        deals: Any = (),
        initialisiert: bool = True,
        fehler: tuple[int, str] = (0, "ok"),
    ) -> None:
        self.konto = konto
        self.positionen = positionen
        self.deals = deals
        self.initialisiert = initialisiert
        self.fehler = fehler
        self.aufrufe: list[tuple[str, tuple[Any, ...]]] = []

    def initialize(self, *args: Any, **kwargs: Any) -> bool:
        self.aufrufe.append(("initialize", args + tuple(sorted(kwargs.items()))))
        return self.initialisiert

    def account_info(self) -> Any:
        self.aufrufe.append(("account_info", ()))
        return self.konto

    def positions_get(self) -> Any:
        self.aufrufe.append(("positions_get", ()))
        return self.positionen

    def history_deals_get(self, von: Any, bis: Any) -> Any:
        self.aufrufe.append(("history_deals_get", (von, bis)))
        return self.deals

    def last_error(self) -> tuple[int, str]:
        return self.fehler

    def shutdown(self) -> None:
        self.aufrufe.append(("shutdown", ()))

    def login(self, *args: Any, **kwargs: Any) -> None:
        raise AssertionError("login darf nicht aufgerufen werden")

    def order_send(self, *args: Any, **kwargs: Any) -> None:
        raise AssertionError("order_send darf nicht aufgerufen werden")


def demo_konto(**overrides: Any) -> SimpleNamespace:
    basis = dict(
        login=5060216872,
        server="MetaQuotes-Demo",
        currency="CHF",
        balance=100000.0,
        equity=100000.0,
        margin=0.0,
        margin_free=100000.0,
        margin_level=0.0,
        profit=0.0,
        leverage=100,
        trade_mode=0,
    )
    basis.update(overrides)
    return SimpleNamespace(**basis)


def demo_position(**overrides: Any) -> SimpleNamespace:
    basis = dict(
        ticket=1001,
        symbol="EURUSD",
        type=0,
        volume=0.10,
        price_open=1.1000,
        price_current=1.1050,
        sl=1.0900,
        tp=0.0,
        profit=5.0,
        swap=-0.10,
        time=int(datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc).timestamp()),
    )
    basis.update(overrides)
    return SimpleNamespace(**basis)


def demo_deal(**overrides: Any) -> SimpleNamespace:
    basis = dict(
        ticket=9001,
        position_id=501,
        symbol="EURUSD",
        type=0,
        entry=0,
        volume=0.10,
        price=1.1000,
        profit=0.0,
        swap=0.0,
        commission=-0.20,
        fee=0.0,
        time=int(datetime(2026, 12, 25, 11, 0, tzinfo=timezone.utc).timestamp()),
        comment="",
    )
    basis.update(overrides)
    return SimpleNamespace(**basis)


def test_mt5_snapshot_liest_konto_und_positionen_nur_lesend() -> None:
    fake = FakeMT5(konto=demo_konto(), positionen=(demo_position(),))

    block = mt5_konto.lies_mt5_snapshot(mt5=fake, jetzt=JETZT)

    assert block["ok"] is True
    assert block["verfuegbar"] is True
    assert block["fehler"] is None
    assert block["gelesen"] == "2026-12-25T12:30:00+00:00"
    assert block["konto"] == {
        "konto_id": 5060216872,
        "server": "MetaQuotes-Demo",
        "waehrung": "CHF",
        "kontotyp": "demo",
        "kontotyp_text": "Demo-Konto",
        "demo": True,
        "trade_mode": 0,
        "leverage": 100,
        "balance": 100000.0,
        "equity": 100000.0,
        "margin": 0.0,
        "margin_free": 100000.0,
        "margin_level": 0.0,
        "profit": 0.0,
    }
    assert block["konto_pruefung"] == {
        "ok": True,
        "erwartet": {"konto_id": 5060216872, "server": "MetaQuotes-Demo"},
        "ist": {"konto_id": 5060216872, "server": "MetaQuotes-Demo"},
        "abweichungen": [],
        "hinweis": None,
    }
    (position,) = block["positionen"]
    assert position["ticket"] == 1001
    assert position["symbol"] == "EURUSD"
    assert position["richtung"] == "kauf"
    assert position["volumen"] == 0.10
    assert position["einstieg"] == 1.1000
    assert position["kurs"] == 1.1050
    assert position["stop"] == 1.0900
    assert position["take_profit"] is None
    assert position["gewinn"] == 5.0
    assert position["swap"] == -0.10
    assert position["eroeffnet"] == "2026-12-25T12:00:00+00:00"
    assert block["trades"] == []
    assert block["trades_fehler"] is None
    assert [name for name, _ in fake.aufrufe] == [
        "initialize", "account_info", "positions_get", "history_deals_get", "shutdown",
    ]
    assert fake.aufrufe[0] == ("initialize", ())
    _, (von, bis) = fake.aufrufe[3]
    assert von == datetime(2000, 1, 1, tzinfo=timezone.utc)
    assert bis == datetime(2026, 12, 26, 12, 30, tzinfo=timezone.utc)


def test_mt5_snapshot_verkauf_und_fehlende_werte_bleiben_leer() -> None:
    fake = FakeMT5(
        konto=demo_konto(trade_mode=1, currency=None, balance=None),
        positionen=(demo_position(type=1, tp=1.2000, sl=0.0),),
    )

    block = mt5_konto.lies_mt5_snapshot(mt5=fake, jetzt=JETZT)

    assert block["ok"] is True
    assert block["konto"]["kontotyp"] == "contest"
    assert block["konto"]["demo"] is False
    assert block["konto"]["waehrung"] is None
    assert block["konto"]["balance"] is None
    (position,) = block["positionen"]
    assert position["richtung"] == "verkauf"
    assert position["stop"] is None
    assert position["take_profit"] == 1.2000


def test_mt5_snapshot_prueft_erwartetes_konto_und_server() -> None:
    falsches_konto = FakeMT5(konto=demo_konto(login=111111111))
    block = mt5_konto.lies_mt5_snapshot(mt5=falsches_konto, jetzt=JETZT)
    assert block["ok"] is True
    assert block["konto"]["balance"] == 100000.0
    pruefung = block["konto_pruefung"]
    assert pruefung["ok"] is False
    assert pruefung["erwartet"] == {
        "konto_id": 5060216872, "server": "MetaQuotes-Demo",
    }
    assert pruefung["ist"] == {
        "konto_id": 111111111, "server": "MetaQuotes-Demo",
    }
    assert pruefung["abweichungen"] == ["Konto 111111111 statt 5060216872"]
    assert "111111111" in pruefung["hinweis"]
    assert "5060216872" in pruefung["hinweis"]
    assert [name for name, _ in falsches_konto.aufrufe] == [
        "initialize", "account_info", "positions_get", "history_deals_get", "shutdown",
    ]

    falscher_server = mt5_konto.lies_mt5_snapshot(
        mt5=FakeMT5(konto=demo_konto(server="Andere-Demo")), jetzt=JETZT
    )
    pruefung = falscher_server["konto_pruefung"]
    assert falscher_server["ok"] is True
    assert pruefung["ok"] is False
    assert pruefung["ist"] == {
        "konto_id": 5060216872, "server": "Andere-Demo",
    }
    assert pruefung["abweichungen"] == [
        "Server Andere-Demo statt MetaQuotes-Demo"
    ]
    assert "Andere-Demo" in pruefung["hinweis"]
    assert "MetaQuotes-Demo" in pruefung["hinweis"]

    beides = mt5_konto.lies_mt5_snapshot(
        mt5=FakeMT5(konto=demo_konto(login=222222222, server="Andere-Demo")),
        jetzt=JETZT,
    )
    pruefung = beides["konto_pruefung"]
    assert beides["ok"] is True
    assert pruefung["ok"] is False
    assert pruefung["abweichungen"] == [
        "Konto 222222222 statt 5060216872",
        "Server Andere-Demo statt MetaQuotes-Demo",
    ]

    unbekannt = mt5_konto.lies_mt5_snapshot(
        mt5=FakeMT5(konto=demo_konto(login=None, server=None)), jetzt=JETZT
    )
    pruefung = unbekannt["konto_pruefung"]
    assert pruefung["ok"] is False
    assert pruefung["ist"] == {"konto_id": None, "server": None}
    assert pruefung["abweichungen"] == [
        "Konto unbekannt statt 5060216872",
        "Server unbekannt statt MetaQuotes-Demo",
    ]


def test_hole_mt5_block_bildet_kontopruefung_aus_konto_neu(cfg: Config) -> None:
    stale = {
        "ok": True,
        "erwartet": {"konto_id": 5060216872, "server": "MetaQuotes-Demo"},
        "ist": {"konto_id": 5060216872, "server": "MetaQuotes-Demo"},
        "abweichungen": [],
        "hinweis": None,
    }
    for gesetzt in (None, stale):
        roh = mt5_konto.lies_mt5_snapshot(
            mt5=FakeMT5(konto=demo_konto(login=333333333)), jetzt=JETZT
        )
        if gesetzt is None:
            roh.pop("konto_pruefung")
        else:
            roh["konto_pruefung"] = gesetzt

        block = mt5_konto.hole_mt5_block(cfg, leser=lambda _cfg: roh, jetzt=JETZT)

        assert block["konto_pruefung"]["ok"] is False
        assert block["konto_pruefung"]["ist"]["konto_id"] == 333333333
        assert block["konto_pruefung"]["abweichungen"] == [
            "Konto 333333333 statt 5060216872"
        ]


def test_mt5_snapshot_fehler_erfindet_keine_zahlen() -> None:
    nicht_erreichbar = FakeMT5(initialisiert=False, fehler=(-6, "Terminal nicht bereit"))
    block = mt5_konto.lies_mt5_snapshot(mt5=nicht_erreichbar, jetzt=JETZT)
    assert block["ok"] is False
    assert block["verfuegbar"] is False
    assert "nicht erreichbar" in block["fehler"]
    assert block["konto"] is None
    assert block["konto_pruefung"] is None
    assert block["positionen"] is None
    assert block["trades"] is None
    assert block["trades_fehler"] is None
    assert [name for name, _ in nicht_erreichbar.aufrufe] == ["initialize"]

    ohne_konto = FakeMT5(konto=None)
    block = mt5_konto.lies_mt5_snapshot(mt5=ohne_konto, jetzt=JETZT)
    assert block["ok"] is False
    assert block["konto"] is None
    assert block["positionen"] is None
    assert [name for name, _ in ohne_konto.aufrufe] == [
        "initialize", "account_info", "shutdown",
    ]

    ohne_positionen = FakeMT5(konto=demo_konto(), positionen=None)
    block = mt5_konto.lies_mt5_snapshot(mt5=ohne_positionen, jetzt=JETZT)
    assert block["ok"] is False
    assert block["positionen"] is None
    assert [name for name, _ in ohne_positionen.aufrufe] == [
        "initialize", "account_info", "positions_get", "shutdown",
    ]


def test_mt5_snapshot_liest_nur_echte_geschlossene_trades() -> None:
    einzahlung = demo_deal(ticket=1, position_id=0, type=2, entry=0, volume=0.0,
                           price=0.0, profit=100000.0, time=1700000000)
    kauf = demo_deal(ticket=9001, position_id=501, entry=0, time=1766660400)
    verkauf = demo_deal(ticket=9002, position_id=501, type=1, entry=1, price=1.1050,
                        volume=0.10, profit=5.0, swap=-0.10, commission=-0.20,
                        time=1766664000)
    offen = demo_deal(ticket=9003, position_id=502, entry=0, symbol="XAUUSD",
                      time=1766665000)
    kauf2 = demo_deal(ticket=9004, position_id=503, symbol="USDJPY", entry=0,
                      volume=0.20, price=157.10, time=1766666000)
    verkauf2 = demo_deal(ticket=9005, position_id=503, symbol="USDJPY", type=1,
                         entry=1, volume=0.20, price=157.00, profit=-20.0,
                         commission=-0.40, time=1766667600)
    fake = FakeMT5(
        konto=demo_konto(),
        positionen=(demo_position(),),
        deals=(einzahlung, kauf, verkauf, offen, kauf2, verkauf2),
    )

    block = mt5_konto.lies_mt5_snapshot(mt5=fake, jetzt=JETZT)

    assert block["ok"] is True
    assert block["trades_fehler"] is None
    trades = block["trades"]
    assert [t["position_id"] for t in trades] == [503, 501]
    neuester, aelterer = trades
    assert neuester["symbol"] == "USDJPY"
    assert neuester["richtung"] == "kauf"
    assert neuester["volumen"] == 0.2
    assert neuester["einstieg"] == 157.10 and neuester["ausstieg"] == 157.00
    assert neuester["gewinn"] == -20.0
    assert neuester["kosten"] == -0.6
    assert neuester["netto"] == -20.6
    assert neuester["eroeffnet"] == "2025-12-25T12:33:20+00:00"
    assert neuester["geschlossen"] == "2025-12-25T13:00:00+00:00"
    assert aelterer["symbol"] == "EURUSD"
    assert aelterer["netto"] == 4.5
    assert all(t["position_id"] != 502 for t in trades)


def test_mt5_snapshot_meldet_historie_getrennt_von_konto() -> None:
    class OhneHistorie(FakeMT5):
        def history_deals_get(self, von: Any, bis: Any) -> Any:
            return None

    fake = OhneHistorie(konto=demo_konto(), positionen=(), deals=None)
    block = mt5_konto.lies_mt5_snapshot(mt5=fake, jetzt=JETZT)
    assert block["ok"] is True
    assert block["konto"]["balance"] == 100000.0
    assert block["trades"] is None
    assert "Historie nicht lesbar" in block["trades_fehler"]

    class KaputteHistorie(FakeMT5):
        def history_deals_get(self, von: Any, bis: Any) -> Any:
            raise OSError("Historie weg")

    block = mt5_konto.lies_mt5_snapshot(
        mt5=KaputteHistorie(konto=demo_konto(), positionen=(), deals=None), jetzt=JETZT
    )
    assert block["ok"] is True
    assert block["trades"] is None
    assert "Historie nicht lesbar" in block["trades_fehler"]


def test_mt5_snapshot_laesst_papierwerte_bei_fehler_nicht_einspringen() -> None:
    class Kaputt:
        def initialize(self) -> bool:
            raise OSError("Terminal weg")

    block = mt5_konto.lies_mt5_snapshot(mt5=Kaputt(), jetzt=JETZT)
    assert block["ok"] is False
    assert block["konto"] is None
    assert block["positionen"] is None
    assert "nicht verbunden" in block["fehler"]
