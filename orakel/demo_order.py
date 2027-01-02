"""Demo-Order-Weg: Freigabe nur für das verifizierte MT5-Demo-Konto.

Die allgemeine Paper-Sperre ``[paper] order_freigabe = false`` in ``config.toml``
bleibt unverändert. Die ausdrückliche Demo-Freigabe liegt in ``demo.toml`` neben
der Konfiguration und gilt ausschliesslich für Konto 5060216872 auf
``MetaQuotes-Demo``. Vor jedem ``order_send`` prüft der Sende-Adapter Kontotyp,
Konto-ID und Server erneut; Echtgeld-, Wettbewerbs- und unbekannte Konten
bleiben gesperrt.
"""
from __future__ import annotations

import math
import tomllib
from pathlib import Path
from typing import Any, Mapping

from .company.policy import CompanyPolicy
from .config import Config, RisikoGrenzen
from .kern.mt5_orders import (
    DemoOrderFreigabe,
    DemoOrderGateway,
    DemoOrderGesperrtError,
    OrderFehler,
    OrderPlan,
    ORDER_TYPE_BUY,
    ORDER_TYPE_SELL,
    SymbolSpec,
    TRADE_ACTION_DEAL,
    TRADE_RETCODE_DONE,
    plane_kauf,
)
from .mt5_konto import (
    ERWARTETE_KONTO_ID,
    ERWARTETER_SERVER,
    konto_daten,
    konto_ist_demo,
    pruefe_konto,
)

__all__ = [
    "DemoOrderFreigabe",
    "DemoOrderGateway",
    "DemoOrderGesperrtError",
    "DEMO_FREIGABE_DATEI",
    "baue_demo_freigabe",
    "demo_order_bereitschaft",
    "handel_status",
    "lade_demo_freigabe",
    "plane_demo_kauf",
    "sende_demo_request",
]

DEMO_FREIGABE_DATEI = "demo.toml"
_KONTO_ERWARTET = "MT5-Konto entspricht nicht dem erwarteten Konto oder Server"
_KONTO_NICHT_LESBAR = "MT5-Konto nicht lesbar"


def _feld(obj: Any, name: str, standard: Any = None) -> Any:
    if obj is None:
        return standard
    if isinstance(obj, Mapping):
        return obj.get(name, standard)
    return getattr(obj, name, standard)


def _ganz(wert: Any) -> int | None:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        return int(wert)
    except (TypeError, ValueError):
        return None


def _zahl(wert: Any) -> float | None:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        zahl = float(wert)
    except (TypeError, ValueError):
        return None
    return zahl if math.isfinite(zahl) else None


def _mt5_fehler(mt5: Any) -> str:
    funktion = getattr(mt5, "last_error", None)
    if not callable(funktion):
        return "ohne Meldung"
    try:
        fehler = funktion()
    except Exception:  # noqa: BLE001 - Fehlertext darf die Antwort nicht abbrechen
        return "ohne Meldung"
    text = str(fehler) if fehler else "ohne Meldung"
    return "".join(zeichen for zeichen in text if ord(zeichen) >= 32)[:200]


def lade_demo_freigabe(cfg: Config) -> dict[str, Any]:
    """Liest ``demo.toml`` neben ``config.toml``; fehlt sie, bleibt alles zu.

    Die Freigabe ist nur gültig, wenn ``[demo] order_freigabe = true`` mit
    Konto 5060216872, Server ``MetaQuotes-Demo`` und Kontotyp ``demo`` zusammen
    gesetzt ist. Jede Abweichung oder ein Lesefehler setzt die Freigabe auf
    ``false`` (fail closed) und nennt den Grund.
    """
    pfad = Path(cfg.pfad).with_name(DEMO_FREIGABE_DATEI)
    basis: dict[str, Any] = {
        "order_freigabe": False,
        "konto_id": None,
        "server": None,
        "kontotyp": None,
        "fehler": None,
        "vorhanden": False,
    }
    if not pfad.is_file():
        return basis
    try:
        with pfad.open("rb") as datei:
            roh = tomllib.load(datei)
    except (OSError, tomllib.TOMLDecodeError) as fehler:
        return {**basis, "vorhanden": True,
                "fehler": f"Demo-Freigabe nicht lesbar: {fehler}"}
    abschnitt = roh.get("demo")
    if not isinstance(abschnitt, dict):
        return {**basis, "vorhanden": True,
                "fehler": "Demo-Freigabe ohne [demo]-Abschnitt"}
    freigabe = abschnitt.get("order_freigabe")
    konto_id = _ganz(abschnitt.get("konto_id"))
    server = abschnitt.get("server") if isinstance(abschnitt.get("server"), str) else None
    kontotyp = abschnitt.get("kontotyp") if isinstance(abschnitt.get("kontotyp"), str) else None
    ergebnis = {
        "order_freigabe": freigabe if isinstance(freigabe, bool) else False,
        "konto_id": konto_id,
        "server": server,
        "kontotyp": kontotyp,
        "fehler": None,
        "vorhanden": True,
    }
    if not isinstance(freigabe, bool):
        return {**ergebnis, "order_freigabe": False,
                "fehler": "Demo-Freigabe: order_freigabe muss true oder false sein"}
    if freigabe is True:
        if konto_id != ERWARTETE_KONTO_ID or server != ERWARTETER_SERVER:
            return {
                **ergebnis, "order_freigabe": False,
                "fehler": (
                    "Demo-Freigabe gilt nicht für das erwartete Demo-Konto "
                    f"{ERWARTETE_KONTO_ID} auf {ERWARTETER_SERVER}"
                ),
            }
        if kontotyp != "demo":
            return {
                **ergebnis, "order_freigabe": False,
                "fehler": "Demo-Freigabe gilt nur für Kontotyp demo",
            }
    return ergebnis


def baue_demo_freigabe(
    cfg: Config, konto: Mapping[str, Any] | None
) -> tuple[DemoOrderFreigabe, dict[str, Any], bool, bool]:
    """Baut die Freigabekette für ein gelesenes MT5-Konto.

    ``konto_demo`` ist die strenge Kontoart-Prüfung, ``konto_erwartet`` die
    Prüfung von Konto-ID und Server. Die Freigabe aus ``demo.toml`` ist bereits
    an das erwartete Demo-Konto gebunden.
    """
    release = lade_demo_freigabe(cfg)
    konto_mapping = isinstance(konto, Mapping)
    konto_demo = konto_ist_demo(konto) if konto_mapping else False
    konto_erwartet = bool(
        konto_mapping and pruefe_konto(konto).get("ok") is True
    )
    freigabe = DemoOrderFreigabe(
        order_freigabe=release.get("order_freigabe") is True,
        konto_demo=konto_demo,
        konto_erwartet=konto_erwartet,
        echtgeld_gesperrt=True,
        sende_adapter=True,
    )
    return freigabe, release, konto_demo, konto_erwartet


def demo_order_bereitschaft(
    cfg: Config, konto: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Status des Demo-Order-Wegs mit vollständiger Begründung.

    ``order_freigabe`` im Ergebnis ist die unveränderte Paper-/Echtgeld-Sperre
    aus ``config.toml``. ``demo_order_freigabe`` zeigt, ob der Demo-Weg nach
    allen Prüfungen frei ist.
    """
    paper = cfg.abschnitt("paper")
    policy = CompanyPolicy(cfg)
    freigabe, release, konto_demo, konto_erwartet = baue_demo_freigabe(cfg, konto)
    erlaubt, roh_gruende = freigabe.pruefen()
    if konto is None:
        gruende = [
            _KONTO_NICHT_LESBAR if grund == "Konto ist kein Demo-Konto" else grund
            for grund in roh_gruende
            if grund != _KONTO_ERWARTET
        ]
    else:
        gruende = list(roh_gruende)
    if release.get("fehler"):
        gruende.append(str(release["fehler"]))
    erlaubt = erlaubt and release.get("fehler") is None
    return {
        "vorbereitet": True,
        "gesperrt": not erlaubt,
        "sendebereit": erlaubt,
        "freigabe": erlaubt,
        "konto_id": konto.get("konto_id") if isinstance(konto, Mapping) else None,
        "server": konto.get("server") if isinstance(konto, Mapping) else None,
        "waehrung": konto.get("waehrung") if isinstance(konto, Mapping) else None,
        "order_freigabe": paper.get("order_freigabe"),
        "demo_order_freigabe": release.get("order_freigabe") is True,
        "paper_only": policy.paper_only(),
        "konto_demo": konto_demo,
        "konto_erwartet": konto_erwartet,
        "echtgeld_gesperrt": True,
        "nur_demo": True,
        "sende_adapter": True,
        "order_send_aufruf": erlaubt,
        "gruende": gruende,
        "naechster_schritt": (
            "Demo-Order-Weg aktiv: Bot darf nur auf dem verifizierten "
            f"Demo-Konto {ERWARTETE_KONTO_ID} ({ERWARTETER_SERVER}) kaufen und "
            "schliessen; Echtgeld bleibt gesperrt."
            if erlaubt
            else "Demo-Order-Weg gesperrt: "
            + (gruende[0] if gruende else "Freigabe fehlt")
        ),
    }


def handel_status(
    cfg: Config, konto: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Sichtbarer Handelsmodus: ``demo`` nur bei verifiziertem Demo-Konto."""
    paper = cfg.abschnitt("paper")
    policy = CompanyPolicy(cfg)
    paper_only = policy.paper_only()
    demo = demo_order_bereitschaft(cfg, konto)
    erlaubt = demo["freigabe"] is True
    if erlaubt:
        hinweis = (
            "Demo-Handel aktiv: Orders nur für das verifizierte Demo-Konto "
            f"{ERWARTETE_KONTO_ID} auf {ERWARTETER_SERVER}. Echtgeld bleibt "
            "gesperrt; die Paper-Sperre order_freigabe bleibt unverändert."
        )
    else:
        hinweis = (
            "Handelsmodus aus: keine Orders. "
            + ("Paper-Sperre aktiv." if paper_only else "Demo-Order-Weg gesperrt.")
        )
    return {
        "handelsmodus": "demo" if erlaubt else "aus",
        "echte_orders": False,
        "echtgeld_gesperrt": True,
        "nur_demo": True,
        "order_send_aufruf": erlaubt,
        "order_freigabe": paper.get("order_freigabe"),
        "demo_order_freigabe": erlaubt,
        "paper_only": paper_only,
        "paper_sperre": paper_only,
        "broker": paper.get("broker"),
        "hinweis": hinweis,
        "demo_order": demo,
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

    Der Plan enthält den vollständigen MT5-Request. Gesendet wird er nur über
    den Demo-Gateway mit verifiziertem Demo-Konto; Echtgeld und unbekannte
    Konten werden hier schon abgelehnt.
    """
    if not isinstance(konto, Mapping):
        raise OrderFehler("MT5-Kontodaten fehlen für die Demo-Orderplanung")
    if not konto_ist_demo(konto) or not pruefe_konto(konto).get("ok"):
        raise OrderFehler(
            "Demo-Orderplanung ist nur für das verifizierte Demo-Konto "
            f"{ERWARTETE_KONTO_ID} auf {ERWARTETER_SERVER} erlaubt"
        )
    equity = _zahl(konto.get("equity"))
    margin_free = _zahl(konto.get("margin_free"))
    if equity is None or margin_free is None or equity <= 0 or margin_free <= 0:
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


def _pruefe_request(request: Mapping[str, Any]) -> None:
    if not isinstance(request, Mapping):
        raise OrderFehler("Order-Request fehlt")
    aktion = request.get("action")
    typ = request.get("type")
    symbol = str(request.get("symbol") or "").strip()
    if aktion != TRADE_ACTION_DEAL:
        raise OrderFehler("Demo-Order: nur Marktausführung (action=TRADE_ACTION_DEAL) erlaubt")
    if typ not in (ORDER_TYPE_BUY, ORDER_TYPE_SELL):
        raise OrderFehler("Demo-Order: nur Kauf oder Verkauf erlaubt")
    if not symbol:
        raise OrderFehler("Demo-Order: Symbol fehlt")
    volumen = _zahl(request.get("volume"))
    preis = _zahl(request.get("price"))
    if volumen is None or volumen <= 0:
        raise OrderFehler("Demo-Order: Volumen muss positiv sein")
    if preis is None or preis <= 0:
        raise OrderFehler("Demo-Order: Preis muss positiv sein")
    if typ == ORDER_TYPE_BUY:
        stop = _zahl(request.get("sl"))
        if stop is None or stop <= 0 or stop >= preis:
            raise OrderFehler("Demo-Order: Kauf braucht einen Stop unter dem Preis")
        if _ganz(request.get("magic")) is None or _ganz(request.get("magic")) < 0:
            raise OrderFehler("Demo-Order: Magic fehlt oder ist ungültig")
    else:
        position = _ganz(request.get("position"))
        if position is None or position <= 0:
            raise OrderFehler("Demo-Order: Verkauf braucht eine Positions-ID")
        stop = _zahl(request.get("sl"))
        if stop not in (None, 0.0):
            raise OrderFehler("Demo-Order: Schliessen setzt keinen neuen Stop")


def _antwort_dict(antwort: Any, mt5: Any) -> dict[str, Any]:
    retcode = _ganz(_feld(antwort, "retcode"))
    ok = retcode == TRADE_RETCODE_DONE
    ergebnis: dict[str, Any] = {
        "ok": ok,
        "retcode": retcode,
        "kommentar": str(_feld(antwort, "comment") or "") or None,
        "order": _ganz(_feld(antwort, "order")),
        "deal": _ganz(_feld(antwort, "deal")),
        "volume": _zahl(_feld(antwort, "volume")),
        "price": _zahl(_feld(antwort, "price")),
        "fehler": None if ok else _mt5_fehler(mt5),
    }
    if antwort is None:
        ergebnis["kommentar"] = "keine Antwort"
    return ergebnis


def sende_demo_request(
    request: Mapping[str, Any],
    freigabe: DemoOrderFreigabe,
    *,
    mt5: Any,
) -> dict[str, Any]:
    """Sendet genau einen Markt-Request, nur an ein verifiziertes Demo-Konto.

    Die Freigabekette wird erneut geprüft und das Konto unmittelbar vor
    ``order_send`` frisch gelesen. Ist das Konto kein Demo-/Papierkonto des
    erwarteten Servers oder stimmen Konto-ID/Server nicht, wird nichts
    gesendet und ``DemoOrderGesperrtError`` ausgelöst. Es gibt keine
    Wiederholungen und keinen Echtgeld-Pfad.
    """
    erlaubt, gruende = freigabe.pruefen()
    if not erlaubt:
        raise DemoOrderGesperrtError(
            "Demo-Order gesperrt: " + "; ".join(gruende)
        )
    _pruefe_request(request)
    roh = mt5.account_info()
    if roh is None:
        raise DemoOrderGesperrtError(
            "Demo-Order gesperrt: MT5-Kontodaten nicht lesbar ("
            + _mt5_fehler(mt5) + "); nichts gesendet."
        )
    konto = konto_daten(roh)
    if not konto_ist_demo(konto) or not pruefe_konto(konto).get("ok"):
        raise DemoOrderGesperrtError(
            "Demo-Order gesperrt: Konto ist kein verifiziertes Demo-Konto "
            f"{ERWARTETE_KONTO_ID} auf {ERWARTETER_SERVER}; nichts gesendet."
        )
    antwort = mt5.order_send(dict(request))
    return _antwort_dict(antwort, mt5)
