"""Vorbereiteter, weiterhin gesperrter Demo-Order-Weg.

Dieses Modul verbindet die bestehende MT5-Orderplanung mit dem gelesenen
Demo-Konto und der Paper-Sperre. Es sendet nichts: ``DemoOrderGateway`` prüft
die Freigabekette und bricht danach immer ab, weil kein Sende-Adapter
existiert. ``order_send`` wird weder importiert noch aufgerufen.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

from .company.policy import CompanyPolicy
from .config import Config, RisikoGrenzen
from .kern.mt5_orders import (
    DemoOrderFreigabe,
    DemoOrderGateway,
    DemoOrderGesperrtError,
    OrderFehler,
    OrderPlan,
    SymbolSpec,
    plane_kauf,
)
from .mt5_konto import pruefe_konto

__all__ = [
    "DemoOrderFreigabe",
    "DemoOrderGateway",
    "DemoOrderGesperrtError",
    "demo_order_bereitschaft",
    "handel_status",
    "plane_demo_kauf",
]


def _kontozahl(konto: Mapping[str, Any], feld: str) -> float | None:
    wert = konto.get(feld)
    if wert is None or isinstance(wert, bool):
        return None
    try:
        zahl = float(wert)
    except (TypeError, ValueError):
        return None
    return zahl if math.isfinite(zahl) and zahl > 0 else None


def demo_order_bereitschaft(
    cfg: Config, konto: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Status des vorbereiteten Demo-Order-Wegs; immer gesperrt.

    Die Freigabekette nennt jeden offenen Grund. ``order_freigabe=false`` und
    die aktive Paper-Sperre werden weder hier noch in der Konfiguration
    verändert. Zusätzlich fehlt bewusst jeder MT5-Sende-Adapter.
    """
    paper = cfg.abschnitt("paper")
    policy = CompanyPolicy(cfg)
    order_freigabe = paper.get("order_freigabe")
    konto_ist_mapping = isinstance(konto, Mapping)
    konto_demo = bool(
        konto_ist_mapping and konto.get("kontotyp") == "demo"
    )
    # Dieselbe Prüfung wie im MT5-Block; ohne Konto gilt sie als nicht bestanden.
    pruefung = pruefe_konto(konto) if konto_ist_mapping else None
    konto_erwartet = bool(pruefung and pruefung.get("ok") is True)
    freigabe = DemoOrderFreigabe(
        order_freigabe=order_freigabe is True,
        paper_only=policy.paper_only(),
        konto_demo=konto_demo,
        owner_bestaetigt=False,
        sende_adapter=False,
        konto_erwartet=konto_erwartet,
    )
    _, roh_gruende = freigabe.pruefen()
    if konto is None:
        gruende = [
            "MT5-Konto nicht lesbar" if grund == "Konto ist kein Demo-Konto"
            else grund
            for grund in roh_gruende
            if grund != "MT5-Konto entspricht nicht dem erwarteten Konto oder Server"
        ]
    else:
        gruende = list(roh_gruende)
    return {
        "vorbereitet": True,
        "gesperrt": True,
        "sendebereit": False,
        "freigabe": False,
        "konto_id": konto.get("konto_id") if isinstance(konto, Mapping) else None,
        "server": konto.get("server") if isinstance(konto, Mapping) else None,
        "waehrung": konto.get("waehrung") if isinstance(konto, Mapping) else None,
        "order_freigabe": order_freigabe,
        "paper_only": policy.paper_only(),
        "konto_demo": konto_demo,
        "konto_erwartet": konto_erwartet,
        "owner_bestaetigt": False,
        "sende_adapter": False,
        "order_send_aufruf": False,
        "gruende": gruende,
        "naechster_schritt": (
            "Ausdrückliche Freigabe durch Gianluca; erst danach ein separater, "
            "geprüfter MT5-Demo-Sende-Adapter"
        ),
    }


def handel_status(
    cfg: Config, konto: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Sichtbarer Handelsmodus für die Übersicht: aus, keine echten Orders."""
    paper = cfg.abschnitt("paper")
    policy = CompanyPolicy(cfg)
    paper_only = policy.paper_only()
    hinweis = (
        "Handelsmodus aus: keine echten Orders. Paper-Sperre aktiv."
        if paper_only
        else "Handelsmodus aus: keine echten Orders. Order-Weg gesperrt."
    )
    return {
        "handelsmodus": "aus",
        "echte_orders": False,
        "order_send_aufruf": False,
        "order_freigabe": paper.get("order_freigabe"),
        "paper_only": paper_only,
        "paper_sperre": paper_only,
        "broker": paper.get("broker"),
        "hinweis": hinweis,
        "demo_order": demo_order_bereitschaft(cfg, konto),
    }


def plane_demo_kauf(
    cfg: Config,
    konto: Mapping[str, Any] | None,
    *,
    spec: SymbolSpec,
    ask: float,
    stop: float,
    take_profit: float | None = None,
    magic: int = 0,
    deviation: int = 20,
    kommentar: str = "",
) -> OrderPlan:
    """Plant einen Demo-Kauf mit Equity und freier Margin aus dem MT5-Konto.

    Der Plan enthält den vollständigen MT5-Request, wird aber nicht gesendet.
    Equity und freie Margin stammen aus dem gelesenen MT5-Snapshot; eine
    SQLite-Paper-Zahl darf hier nicht eingesetzt werden. ``DemoOrderGateway``
    verweigert danach jeden Sendeversuch.
    """
    if not isinstance(konto, Mapping):
        raise OrderFehler("MT5-Kontodaten fehlen für die Demo-Orderplanung")
    if konto.get("kontotyp") != "demo":
        raise OrderFehler("Demo-Orderplanung ist nur für ein MT5-Demo-Konto erlaubt")
    equity = _kontozahl(konto, "equity")
    margin_free = _kontozahl(konto, "margin_free")
    if equity is None or margin_free is None:
        raise OrderFehler(
            "MT5-Kontodaten (Equity/freie Margin) fehlen oder sind ungültig"
        )
    return plane_kauf(
        spec=spec,
        ask=ask,
        stop=stop,
        equity=equity,
        cash=margin_free,
        grenzen=RisikoGrenzen.aus_config(cfg),
        take_profit=take_profit,
        magic=magic,
        deviation=deviation,
        kommentar=kommentar,
    )
