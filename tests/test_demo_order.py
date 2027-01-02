"""Demo-Freigabe, Schutzschranken und Sende-Adapter (Fake-MT5, kein Terminal)."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from orakel import demo_order, mt5_konto, web
from orakel.config import Config
from orakel.kern.mt5_orders import (
    DemoOrderFreigabe,
    DemoOrderGateway,
    DemoOrderGesperrtError,
    OrderFehler,
    SYMBOL_FILLING_FOK,
    SYMBOL_TRADE_EXECUTION_EXCHANGE,
    SymbolSpec,
)

JETZT = "2027-01-04T10:20:00+00:00"


def roh_konto(**overrides: Any) -> SimpleNamespace:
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


def konto_demo(**overrides: Any) -> dict[str, Any]:
    return mt5_konto.konto_daten(roh_konto(**overrides))


def schreibe_demo_toml(
    cfg: Config, *, order_freigabe: bool = True, konto_id: int = 5060216872,
    server: str = "MetaQuotes-Demo", kontotyp: str = "demo",
) -> Path:
    pfad = Path(cfg.pfad).with_name("demo.toml")
    wert = "true" if order_freigabe else "false"
    pfad.write_text(
        "[demo]\n"
        f"order_freigabe = {wert}\n"
        f"konto_id = {konto_id}\n"
        f'server = "{server}"\n'
        f'kontotyp = "{kontotyp}"\n',
        encoding="utf-8",
    )
    return pfad


def spec() -> SymbolSpec:
    return SymbolSpec(
        symbol="EURUSD",
        digits=5,
        point=0.0001,
        volume_min=0.01,
        volume_max=100.0,
        volume_step=0.01,
        stops_level=10,
        filling_mode=SYMBOL_FILLING_FOK,
        trade_exemode=SYMBOL_TRADE_EXECUTION_EXCHANGE,
    )


class FakeOrderMT5:
    """Minimales MT5 für den Sende-Adapter; protokolliert Kontoabrufe."""

    def __init__(self, konto: Any, *, antwort: Any = None) -> None:
        self.konto = konto
        self.antwort = antwort
        self.aufrufe: list[str] = []
        self.anfragen: list[dict[str, Any]] = []

    def account_info(self) -> Any:
        self.aufrufe.append("account_info")
        return self.konto

    def order_send(self, request: dict[str, Any]) -> Any:
        self.aufrufe.append("order_send")
        self.anfragen.append(dict(request))
        if self.antwort is not None:
            return self.antwort
        return SimpleNamespace(
            retcode=10009, comment="Done", order=4711, deal=9001,
            volume=request.get("volume"), price=request.get("price"),
        )

    def last_error(self) -> tuple[int, str]:
        return (0, "ok")


def test_handelsstatus_ohne_demo_freigabe_bleibt_gesperrt(cfg: Config) -> None:
    konto = konto_demo()

    status = demo_order.handel_status(cfg, konto)

    assert status["handelsmodus"] == "aus"
    assert status["echte_orders"] is False
    assert status["echtgeld_gesperrt"] is True
    assert status["order_send_aufruf"] is False
    assert status["order_freigabe"] is False
    assert status["demo_order_freigabe"] is False
    assert status["paper_only"] is True
    assert status["paper_sperre"] is True
    demo = status["demo_order"]
    assert demo["gesperrt"] is True
    assert demo["sendebereit"] is False
    assert demo["freigabe"] is False
    assert demo["konto_demo"] is True
    assert demo["konto_erwartet"] is True
    assert demo["echtgeld_gesperrt"] is True
    assert "Demo-Order-Freigabe ist nicht true" in demo["gruende"]
    assert "Konto ist kein Demo-Konto" not in demo["gruende"]
    assert "Paper-Sperre ist aktiv" not in demo["gruende"]
    assert cfg.abschnitt("paper")["order_freigabe"] is False


def test_handelsstatus_mit_freigabe_nur_fuer_verifiziertes_demo_konto(cfg: Config) -> None:
    schreibe_demo_toml(cfg)

    status = demo_order.handel_status(cfg, konto_demo())

    assert status["handelsmodus"] == "demo"
    assert status["echte_orders"] is False
    assert status["echtgeld_gesperrt"] is True
    assert status["order_send_aufruf"] is True
    assert status["order_freigabe"] is False
    assert status["demo_order_freigabe"] is True
    assert status["paper_only"] is True
    demo = status["demo_order"]
    assert demo["freigabe"] is True
    assert demo["sendebereit"] is True
    assert demo["gesperrt"] is False
    assert demo["gruende"] == []

    echt = demo_order.handel_status(cfg, konto_demo(trade_mode=2))
    assert echt["handelsmodus"] == "aus"
    assert echt["demo_order_freigabe"] is False
    assert echt["demo_order"]["konto_demo"] is False
    assert "Konto ist kein Demo-Konto" in echt["demo_order"]["gruende"]

    wettbewerb = demo_order.handel_status(cfg, konto_demo(trade_mode=1))
    assert wettbewerb["handelsmodus"] == "aus"
    assert "Konto ist kein Demo-Konto" in wettbewerb["demo_order"]["gruende"]

    unbekannt = demo_order.handel_status(cfg, konto_demo(trade_mode=None))
    assert unbekannt["handelsmodus"] == "aus"
    assert unbekannt["demo_order"]["konto_demo"] is False


def test_handelsstatus_meldet_abweichendes_konto_oder_fehler(cfg: Config) -> None:
    schreibe_demo_toml(cfg)
    falsch = demo_order.handel_status(cfg, konto_demo(login=111111111, server="Andere-Demo"))
    assert falsch["handelsmodus"] == "aus"
    assert falsch["demo_order"]["konto_demo"] is True
    assert falsch["demo_order"]["konto_erwartet"] is False
    assert (
        "MT5-Konto entspricht nicht dem erwarteten Konto oder Server"
        in falsch["demo_order"]["gruende"]
    )

    ohne = demo_order.handel_status(cfg, None)
    assert ohne["handelsmodus"] == "aus"
    assert ohne["demo_order"]["konto_demo"] is False
    assert ohne["demo_order"]["konto_erwartet"] is False
    assert "MT5-Konto nicht lesbar" in ohne["demo_order"]["gruende"]
    assert (
        "MT5-Konto entspricht nicht dem erwarteten Konto oder Server"
        not in ohne["demo_order"]["gruende"]
    )


def test_demo_freigabe_datei_ist_fail_closed(cfg: Config) -> None:
    pfad = Path(cfg.pfad).with_name("demo.toml")
    ohne = demo_order.lade_demo_freigabe(cfg)
    assert ohne["vorhanden"] is False
    assert ohne["order_freigabe"] is False
    assert ohne["fehler"] is None

    schreibe_demo_toml(cfg, konto_id=111111111)
    falsch = demo_order.lade_demo_freigabe(cfg)
    assert falsch["order_freigabe"] is False
    assert "gilt nicht für das erwartete Demo-Konto" in falsch["fehler"]
    status = demo_order.handel_status(cfg, konto_demo())
    assert status["handelsmodus"] == "aus"
    assert status["demo_order"]["demo_order_freigabe"] is False
    assert any("gilt nicht für das erwartete Demo-Konto" in g
               for g in status["demo_order"]["gruende"])

    schreibe_demo_toml(cfg, server="Andere-Demo")
    assert demo_order.lade_demo_freigabe(cfg)["order_freigabe"] is False

    schreibe_demo_toml(cfg, kontotyp="real")
    typ = demo_order.lade_demo_freigabe(cfg)
    assert typ["order_freigabe"] is False
    assert "nur für Kontotyp demo" in typ["fehler"]

    pfad.write_text("kein gueltiges toml [[[", encoding="utf-8")
    kaputt = demo_order.lade_demo_freigabe(cfg)
    assert kaputt["order_freigabe"] is False
    assert "nicht lesbar" in kaputt["fehler"]


def test_demo_order_planung_nutzt_mt5_kapital(cfg: Config) -> None:
    konto = konto_demo(equity=100000.0, margin_free=100000.0)

    plan = demo_order.plane_demo_kauf(
        cfg, konto, spec=spec(), ask=1.1000, stop=1.0950,
        take_profit=1.1100, magic=4711, kommentar="Demo-Freigabe",
    )

    assert plan.request["symbol"] == "EURUSD"
    assert plan.request["action"] == 1
    assert plan.request["type"] == 0
    assert plan.request["volume"] > 0
    assert plan.request["sl"] == 1.0950
    assert plan.risiko <= 100000.0 * 0.01 + 1e-9
    assert "order_send" not in plan.request

    echt = konto_demo(trade_mode=2)
    with pytest.raises(OrderFehler, match="verifizierte Demo-Konto"):
        demo_order.plane_demo_kauf(cfg, echt, spec=spec(), ask=1.1, stop=1.09)

    with pytest.raises(OrderFehler, match="verifizierte Demo-Konto"):
        demo_order.plane_demo_kauf(cfg, konto_demo(login=111111111),
                                   spec=spec(), ask=1.1, stop=1.09)

    with pytest.raises(OrderFehler, match="Equity"):
        demo_order.plane_demo_kauf(
            cfg, konto_demo(equity=None), spec=spec(), ask=1.1, stop=1.09,
        )


def test_demo_gateway_ohne_freigabe_oder_adapter_sendet_nichts(cfg: Config) -> None:
    schreibe_demo_toml(cfg)
    konto = konto_demo()
    plan = demo_order.plane_demo_kauf(
        cfg, konto, spec=spec(), ask=1.1, stop=1.09, magic=4711,
    )
    aufrufe: list[Any] = []

    standard = DemoOrderFreigabe(order_freigabe=True, konto_demo=True,
                                 konto_erwartet=True)
    assert standard.sende_adapter is False
    with pytest.raises(DemoOrderGesperrtError, match="Sende-Adapter"):
        DemoOrderGateway().senden(plan, standard)

    with pytest.raises(DemoOrderGesperrtError, match="Demo-Order-Freigabe"):
        DemoOrderGateway(sender=lambda p, f: aufrufe.append(p) or {"ok": True}).senden(
            plan, DemoOrderFreigabe(order_freigabe=False, konto_demo=True,
                                    konto_erwartet=True),
        )
    assert aufrufe == []

    freigabe, _, _, _ = demo_order.baue_demo_freigabe(cfg, konto)
    antwort = DemoOrderGateway(sender=lambda p, f: aufrufe.append(p) or {"ok": True}).senden(
        plan, freigabe,
    )
    assert antwort == {"ok": True}
    assert len(aufrufe) == 1


def test_sende_adapter_sendet_nur_an_verifiziertes_demo_konto(cfg: Config) -> None:
    schreibe_demo_toml(cfg)
    konto = konto_demo()
    freigabe, _, _, _ = demo_order.baue_demo_freigabe(cfg, konto)
    plan = demo_order.plane_demo_kauf(
        cfg, konto, spec=spec(), ask=1.1, stop=1.09, magic=4711,
    )
    fake = FakeOrderMT5(roh_konto())

    antwort = demo_order.sende_demo_request(plan.request, freigabe, mt5=fake)

    assert antwort["ok"] is True
    assert antwort["retcode"] == 10009
    assert antwort["order"] == 4711
    assert fake.aufrufe == ["account_info", "order_send"]
    assert fake.anfragen[0]["symbol"] == "EURUSD"
    assert fake.anfragen[0]["magic"] == 4711
    assert fake.anfragen[0]["type"] == 0


def test_sende_adapter_prueft_konto_unmittelbar_vor_order_send(cfg: Config) -> None:
    schreibe_demo_toml(cfg)
    konto = konto_demo()
    freigabe, _, _, _ = demo_order.baue_demo_freigabe(cfg, konto)
    plan = demo_order.plane_demo_kauf(
        cfg, konto, spec=spec(), ask=1.1, stop=1.09, magic=4711,
    )

    # Kontowechsel auf Echtgeld zwischen Freigabe und Senden.
    echt = FakeOrderMT5(roh_konto(trade_mode=2, login=999999))
    with pytest.raises(DemoOrderGesperrtError, match="kein verifiziertes Demo-Konto"):
        demo_order.sende_demo_request(plan.request, freigabe, mt5=echt)
    assert echt.aufrufe == ["account_info"]
    assert echt.anfragen == []

    contest = FakeOrderMT5(roh_konto(trade_mode=1))
    with pytest.raises(DemoOrderGesperrtError):
        demo_order.sende_demo_request(plan.request, freigabe, mt5=contest)
    assert contest.anfragen == []

    abweichend = FakeOrderMT5(roh_konto(login=111111111))
    with pytest.raises(DemoOrderGesperrtError):
        demo_order.sende_demo_request(plan.request, freigabe, mt5=abweichend)
    assert abweichend.anfragen == []

    ohne = FakeOrderMT5(None)
    with pytest.raises(DemoOrderGesperrtError, match="nicht lesbar"):
        demo_order.sende_demo_request(plan.request, freigabe, mt5=ohne)
    assert ohne.anfragen == []

    # Auch eine gefälschte Freigabe-Kette umgeht die erneute Kontoprüfung nicht.
    gefaelscht = DemoOrderFreigabe(order_freigabe=True, konto_demo=True,
                                   konto_erwartet=True, echtgeld_gesperrt=True,
                                   sende_adapter=True)
    echt2 = FakeOrderMT5(roh_konto(trade_mode=2))
    with pytest.raises(DemoOrderGesperrtError):
        demo_order.sende_demo_request(plan.request, gefaelscht, mt5=echt2)
    assert echt2.anfragen == []


def test_sende_adapter_lehnt_ungueltige_requests_ab(cfg: Config) -> None:
    schreibe_demo_toml(cfg)
    konto = konto_demo()
    freigabe, _, _, _ = demo_order.baue_demo_freigabe(cfg, konto)
    fake = FakeOrderMT5(roh_konto())

    kauf_ohne_stop = {
        "action": 1, "symbol": "US500", "volume": 1.0, "type": 0,
        "price": 7250.0, "sl": 0.0, "magic": 100001,
    }
    with pytest.raises(OrderFehler, match="Stop"):
        demo_order.sende_demo_request(kauf_ohne_stop, freigabe, mt5=fake)

    verkauf_ohne_position = {
        "action": 1, "symbol": "US500", "volume": 1.0, "type": 1,
        "price": 7249.0, "magic": 100001,
    }
    with pytest.raises(OrderFehler, match="Positions-ID"):
        demo_order.sende_demo_request(verkauf_ohne_position, freigabe, mt5=fake)

    falsche_aktion = {
        "action": 5, "symbol": "US500", "volume": 1.0, "type": 0,
        "price": 7250.0, "sl": 7240.0, "magic": 100001,
    }
    with pytest.raises(OrderFehler, match="Marktausführung"):
        demo_order.sende_demo_request(falsche_aktion, freigabe, mt5=fake)

    assert fake.anfragen == []


def test_sende_adapter_meldet_broker_ablehnung_ohne_wiederholung(cfg: Config) -> None:
    schreibe_demo_toml(cfg)
    konto = konto_demo()
    freigabe, _, _, _ = demo_order.baue_demo_freigabe(cfg, konto)
    plan = demo_order.plane_demo_kauf(
        cfg, konto, spec=spec(), ask=1.1, stop=1.09, magic=4711,
    )
    fake = FakeOrderMT5(
        roh_konto(),
        antwort=SimpleNamespace(retcode=10017, comment="Trade disabled",
                                order=0, deal=0, volume=0.0, price=0.0),
    )

    antwort = demo_order.sende_demo_request(plan.request, freigabe, mt5=fake)

    assert antwort["ok"] is False
    assert antwort["retcode"] == 10017
    assert antwort["kommentar"] == "Trade disabled"
    assert fake.aufrufe == ["account_info", "order_send"]


def _fixture(konto: dict[str, Any]) -> dict[str, Any]:
    return {
        "ok": True,
        "verfuegbar": True,
        "fehler": None,
        "gelesen": JETZT,
        "quelle": "MetaTrader5",
        "konto": konto,
        "konto_pruefung": mt5_konto.pruefe_konto(konto),
        "positionen": [],
        "trades": [],
        "trades_fehler": None,
    }


def test_bericht_zeigt_demo_handel_nur_mit_verifiziertem_konto(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    schreibe_demo_toml(cfg)
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    client = TestClient(
        web.create_app(hintergrund=False, mt5_leser=lambda _c: _fixture(konto_demo()))
    )

    daten = client.get("/api/report").json()

    handel = daten["handel"]
    assert handel["handelsmodus"] == "demo"
    assert handel["echte_orders"] is False
    assert handel["echtgeld_gesperrt"] is True
    assert handel["order_freigabe"] is False
    assert handel["demo_order_freigabe"] is True
    assert handel["paper_only"] is True
    assert handel["demo_order"]["freigabe"] is True
    assert handel["demo_order"]["konto_demo"] is True
    assert handel["demo_order"]["konto_erwartet"] is True
    assert any("Echtgeld" in g for g in daten["live"]["gruende"])


def test_bericht_bleibt_ohne_freigabe_gesperrt(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    client = TestClient(
        web.create_app(hintergrund=False, mt5_leser=lambda _c: _fixture(konto_demo()))
    )

    handel = client.get("/api/report").json()["handel"]

    assert handel["handelsmodus"] == "aus"
    assert handel["echte_orders"] is False
    assert handel["demo_order_freigabe"] is False
    assert handel["order_freigabe"] is False
    assert handel["paper_only"] is True
    assert handel["demo_order"]["gesperrt"] is True


def test_bericht_sperrt_echtgeld_trotz_freigabedatei(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    schreibe_demo_toml(cfg)
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    echt = konto_demo(trade_mode=2, login=999999)
    client = TestClient(
        web.create_app(hintergrund=False, mt5_leser=lambda _c: _fixture(echt))
    )

    handel = client.get("/api/report").json()["handel"]

    assert handel["handelsmodus"] == "aus"
    assert handel["echte_orders"] is False
    assert handel["echtgeld_gesperrt"] is True
    assert handel["demo_order_freigabe"] is False
    assert handel["demo_order"]["gesperrt"] is True
    assert "Konto ist kein Demo-Konto" in handel["demo_order"]["gruende"]


def test_bericht_meldet_kontoabweichung_ohne_orderfreigabe(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    schreibe_demo_toml(cfg)
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    falsch = konto_demo(login=111111111, server="Andere-Demo")
    client = TestClient(
        web.create_app(hintergrund=False, mt5_leser=lambda _c: _fixture(falsch))
    )

    handel = client.get("/api/report").json()["handel"]

    assert handel["handelsmodus"] == "aus"
    assert handel["demo_order"]["konto_demo"] is True
    assert handel["demo_order"]["konto_erwartet"] is False
    assert handel["demo_order"]["gesperrt"] is True
    assert handel["demo_order_freigabe"] is False
    assert handel["order_freigabe"] is False


def test_bericht_zeigt_bei_mt5_fehler_keine_ersatzzahlen(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    schreibe_demo_toml(cfg)
    fehler = mt5_konto._fehler_block(
        "MT5 nicht erreichbar", gelesen="2026-12-25T12:30:00+00:00"
    )
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    client = TestClient(
        web.create_app(hintergrund=False, mt5_leser=lambda _c: fehler)
    )

    daten = client.get("/api/report").json()

    assert daten["mt5"]["ok"] is False
    assert daten["handel"]["handelsmodus"] == "aus"
    assert daten["handel"]["echte_orders"] is False
    assert daten["handel"]["paper_only"] is True
    assert daten["handel"]["demo_order"]["konto_demo"] is False
    assert daten["handel"]["demo_order"]["konto_erwartet"] is False
    assert "MT5-Konto nicht lesbar" in daten["handel"]["demo_order"]["gruende"]
