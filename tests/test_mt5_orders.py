from __future__ import annotations

import pytest

from orakel.config import RisikoGrenzen
from orakel.kern.mt5_orders import (
    ORDER_FILLING_FOK,
    ORDER_FILLING_IOC,
    ORDER_FILLING_RETURN,
    ORDER_TYPE_BUY,
    SYMBOL_FILLING_BOC,
    SYMBOL_FILLING_FOK,
    SYMBOL_FILLING_IOC,
    SYMBOL_TRADE_EXECUTION_EXCHANGE,
    SYMBOL_TRADE_EXECUTION_INSTANT,
    SYMBOL_TRADE_EXECUTION_MARKET,
    SYMBOL_TRADE_EXECUTION_REQUEST,
    PaperOnlyError,
    PaperOrderGateway,
    OrderFehler,
    SymbolSpec,
    gleiche_positionen,
    leite_fuellung,
    normalisiere_volumen,
    plane_kauf,
)


def spec(**kw) -> SymbolSpec:
    basis = dict(symbol="EURUSD", digits=5, point=0.0001, volume_min=0.01,
                 volume_max=100.0, volume_step=0.01, stops_level=10,
                 filling_mode=SYMBOL_FILLING_FOK,
                 trade_exemode=SYMBOL_TRADE_EXECUTION_EXCHANGE)
    basis.update(kw)
    return SymbolSpec(**basis)


def test_volumen_wird_auf_schritt_abgerundet():
    assert normalisiere_volumen(0.379, spec()) == 0.37
    assert normalisiere_volumen(0.019, spec()) == 0.01


def test_volumen_unter_minimum_wird_abgelehnt():
    assert normalisiere_volumen(0.004, spec()) == 0.0
    assert normalisiere_volumen(0.0, spec()) == 0.0
    assert normalisiere_volumen(float("nan"), spec()) == 0.0


def test_volumen_wird_auf_maximum_begrenzt():
    assert normalisiere_volumen(500.0, spec(volume_max=20.0)) == 20.0


def test_orderplan_enthaelt_vollstaendigen_mt5_request(cfg):
    plan = plane_kauf(
        spec=spec(), ask=1.1000, stop=1.0950, equity=100_000.0, cash=100_000.0,
        grenzen=RisikoGrenzen.aus_config(cfg), take_profit=1.1100,
        magic=4711, kommentar="Paper-Test",
    )

    assert plan.volumen > 0
    assert plan.risiko <= 1_000.0 + 1e-9
    assert plan.request["action"] == 1
    assert plan.request["type"] == ORDER_TYPE_BUY
    assert plan.request["symbol"] == "EURUSD"
    assert plan.request["price"] == 1.1
    assert plan.request["sl"] == 1.095
    assert plan.request["tp"] == 1.11
    assert plan.request["magic"] == 4711
    assert plan.request["type_filling"] == ORDER_FILLING_FOK


@pytest.mark.parametrize(
    ("filling_mode", "trade_exemode", "erwartet", "erwartet_request"),
    [
        (SYMBOL_FILLING_FOK, SYMBOL_TRADE_EXECUTION_EXCHANGE, "fok", ORDER_FILLING_FOK),
        (SYMBOL_FILLING_IOC, SYMBOL_TRADE_EXECUTION_EXCHANGE, "ioc", ORDER_FILLING_IOC),
        (SYMBOL_FILLING_FOK | SYMBOL_FILLING_IOC,
         SYMBOL_TRADE_EXECUTION_EXCHANGE, "fok", ORDER_FILLING_FOK),
        (0, SYMBOL_TRADE_EXECUTION_EXCHANGE, "return", ORDER_FILLING_RETURN),
        (SYMBOL_FILLING_BOC, SYMBOL_TRADE_EXECUTION_EXCHANGE, "return", ORDER_FILLING_RETURN),
        (SYMBOL_FILLING_FOK, SYMBOL_TRADE_EXECUTION_MARKET, "fok", ORDER_FILLING_FOK),
        (SYMBOL_FILLING_IOC, SYMBOL_TRADE_EXECUTION_MARKET, "ioc", ORDER_FILLING_IOC),
        (SYMBOL_FILLING_IOC, SYMBOL_TRADE_EXECUTION_INSTANT, "ioc", ORDER_FILLING_IOC),
        (0, SYMBOL_TRADE_EXECUTION_REQUEST, "return", ORDER_FILLING_RETURN),
    ],
)
def test_fuellung_wird_aus_metadaten_abgeleitet(
        cfg, filling_mode, trade_exemode, erwartet, erwartet_request):
    symbol_spec = spec(filling_mode=filling_mode, trade_exemode=trade_exemode)
    assert leite_fuellung(filling_mode, trade_exemode) == erwartet
    assert symbol_spec.filling == erwartet
    plan = plane_kauf(
        spec=symbol_spec, ask=1.1000, stop=1.0950, equity=100_000.0,
        cash=100_000.0, grenzen=RisikoGrenzen.aus_config(cfg),
    )
    assert plan.request["type_filling"] == erwartet_request


@pytest.mark.parametrize("filling_mode", [0, SYMBOL_FILLING_BOC])
def test_market_execution_ohne_fok_oder_ioc_wird_abgelehnt(filling_mode):
    with pytest.raises(OrderFehler, match="Market Execution"):
        spec(filling_mode=filling_mode,
             trade_exemode=SYMBOL_TRADE_EXECUTION_MARKET)


def test_ungueltige_fuellungsmetadaten_werden_abgelehnt():
    with pytest.raises(OrderFehler, match="trade_exemode"):
        spec(trade_exemode=99)
    with pytest.raises(OrderFehler, match="trade_exemode"):
        leite_fuellung(SYMBOL_FILLING_FOK, 99)
    with pytest.raises(OrderFehler, match="filling_mode"):
        spec(filling_mode=-1)
    with pytest.raises(OrderFehler, match="filling_mode"):
        leite_fuellung(-1, SYMBOL_TRADE_EXECUTION_EXCHANGE)
    with pytest.raises(OrderFehler, match="filling_mode-Bits"):
        spec(filling_mode=8)
    with pytest.raises(OrderFehler, match="filling_mode-Bits"):
        leite_fuellung(8, SYMBOL_TRADE_EXECUTION_EXCHANGE)
    with pytest.raises(OrderFehler, match="Market Execution"):
        leite_fuellung(0, SYMBOL_TRADE_EXECUTION_MARKET)


def test_stop_unter_broker_mindestabstand_wird_abgelehnt(cfg):
    with pytest.raises(OrderFehler, match="Stop-Level"):
        plane_kauf(spec=spec(), ask=1.1000, stop=1.09995, equity=100_000.0,
                   cash=100_000.0, grenzen=RisikoGrenzen.aus_config(cfg))


def test_stop_ueber_ask_und_ungueltiger_kurs_werden_abgelehnt(cfg):
    grenzen = RisikoGrenzen.aus_config(cfg)
    with pytest.raises(OrderFehler, match="nicht unter"):
        plane_kauf(spec=spec(), ask=1.1000, stop=1.1001, equity=100_000.0,
                   cash=100_000.0, grenzen=grenzen)
    with pytest.raises(OrderFehler, match="Ask"):
        plane_kauf(spec=spec(), ask=0.0, stop=1.0, equity=100_000.0,
                   cash=100_000.0, grenzen=grenzen)


def test_zu_kleines_volumen_wird_abgelehnt(cfg):
    with pytest.raises(OrderFehler, match="Broker-Minimum"):
        plane_kauf(spec=spec(volume_min=5.0, volume_step=1.0), ask=100.0, stop=99.0,
                   equity=1_000.0, cash=1_000.0,
                   grenzen=RisikoGrenzen.aus_config(cfg))


def test_gateway_sendet_niemals_einen_echten_auftrag(cfg):
    plan = plane_kauf(spec=spec(), ask=1.1000, stop=1.0950, equity=100_000.0,
                      cash=100_000.0, grenzen=RisikoGrenzen.aus_config(cfg))

    with pytest.raises(PaperOnlyError, match="gesperrt"):
        PaperOrderGateway().senden(plan)


def test_positionsabgleich_erkennt_fehlende_und_abweichende_positionen():
    abgleich = gleiche_positionen(
        {"eurusd": 1.0, "US500": 2.0}, {"EURUSD": 1.0, "US500": 2.5, "XAUUSD": 1.0},
    )

    assert not abgleich.ok
    assert abgleich.nur_lokal == ()
    assert abgleich.nur_broker == ("XAUUSD",)
    assert abgleich.abweichend == ("US500",)
    assert gleiche_positionen({"EURUSD": 1.0}, {"eurusd": 1.0}).ok
