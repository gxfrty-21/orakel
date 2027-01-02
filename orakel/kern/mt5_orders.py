"""MT5-Orderplanung und Demo-Gateway.

Das Modul prüft Symbol-Metadaten, rundet Volumen auf den Broker-Schritt,
validiert Stop-Level und baut den vollständigen ``order_send``-Request.
``order_send`` wird hier nirgends aufgerufen. Der Echtgeld-Pfad bleibt über
``PaperOrderGateway`` gesperrt; der Demo-Gateway sendet nur, wenn eine
ausdrückliche Demo-Freigabe für das verifizierte Demo-Konto vorliegt und ein
separater Sende-Adapter gebunden ist. Der Adapter (``demo_order.py``) prüft
Kontotyp, Konto-ID und Server unmittelbar vor jedem ``order_send`` erneut.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

from .risk import positionsgroesse

# MT5-Konstanten (stabil über Terminalversionen). Sie werden hier als Zahlen
# geführt, damit das Modul ohne installiertes MetaTrader5 importierbar bleibt.
TRADE_ACTION_DEAL = 1
ORDER_TYPE_BUY = 0
ORDER_TYPE_SELL = 1
ORDER_TIME_GTC = 0
TRADE_RETCODE_PLACED = 10008
TRADE_RETCODE_DONE = 10009

# Werte von SYMBOL_TRADE_MODE für die Handelsfreigabe eines Symbols.
SYMBOL_TRADE_MODE_DISABLED = 0
SYMBOL_TRADE_MODE_LONGONLY = 1
SYMBOL_TRADE_MODE_SHORTONLY = 2
SYMBOL_TRADE_MODE_CLOSEONLY = 3
SYMBOL_TRADE_MODE_FULL = 4

# Werte von ACCOUNT_TRADE_MODE für die Kontoartpruefung.
ACCOUNT_TRADE_MODE_DEMO = 0
ACCOUNT_TRADE_MODE_CONTEST = 1
ACCOUNT_TRADE_MODE_REAL = 2
ORDER_FILLING_FOK = 0
ORDER_FILLING_IOC = 1
ORDER_FILLING_RETURN = 2
FUELLUNGEN = {"fok": ORDER_FILLING_FOK, "ioc": ORDER_FILLING_IOC,
              "return": ORDER_FILLING_RETURN}

# Symbol-Flags fuer SYMBOL_FILLING_MODE (Bitmaske, nicht zu verwechseln mit
# den ORDER_FILLING_*-Werten fuer den Request).
SYMBOL_FILLING_FOK = 1
SYMBOL_FILLING_IOC = 2
SYMBOL_FILLING_BOC = 4
SYMBOL_FILLING_BITS = SYMBOL_FILLING_FOK | SYMBOL_FILLING_IOC | SYMBOL_FILLING_BOC

# Werte von SYMBOL_TRADE_EXEMODE.
SYMBOL_TRADE_EXECUTION_REQUEST = 0
SYMBOL_TRADE_EXECUTION_INSTANT = 1
SYMBOL_TRADE_EXECUTION_MARKET = 2
SYMBOL_TRADE_EXECUTION_EXCHANGE = 3
TRADE_EXEMODI = (
    SYMBOL_TRADE_EXECUTION_REQUEST,
    SYMBOL_TRADE_EXECUTION_INSTANT,
    SYMBOL_TRADE_EXECUTION_MARKET,
    SYMBOL_TRADE_EXECUTION_EXCHANGE,
)


class OrderFehler(ValueError):
    """Der Auftrag ist mit den gelieferten Symbol- oder Kontodaten nicht gültig."""


class PaperOnlyError(RuntimeError):
    """Ein echter Broker-Auftrag wurde versucht; die Paper-Sperre greift."""


class DemoOrderGesperrtError(RuntimeError):
    """Der vorbereitete Demo-Order-Weg ist gesperrt; nichts wurde gesendet."""


def leite_fuellung(filling_mode: int, trade_exemode: int) -> str:
    """Leitet die Füllungsart aus den MT5-Symbolmetadaten ab.

    ``filling_mode`` ist die Bitmaske der erlaubten Füllungen (FOK=1, IOC=2,
    BOC=4). RETURN hat kein Bit und ist in jedem Ausführungsmodus ausser
    Market Execution zulässig. Deshalb wird FOK vor IOC vor RETURN gewählt;
    bei Market Execution ohne FOK/IOC-Bit wird der Auftrag abgelehnt, statt
    eine Füllungsart zu raten. BOC gilt nur für Limit-/Stop-Limit-Orders und
    wird für Marktaufträge nicht gewählt.
    """
    if (isinstance(trade_exemode, bool) or not isinstance(trade_exemode, int)
            or trade_exemode not in TRADE_EXEMODI):
        raise OrderFehler(f"ungültiger trade_exemode {trade_exemode!r}")
    if (isinstance(filling_mode, bool) or not isinstance(filling_mode, int)
            or filling_mode < 0):
        raise OrderFehler(f"ungültige filling_mode {filling_mode!r}")
    if filling_mode & ~SYMBOL_FILLING_BITS:
        raise OrderFehler(f"unbekannte filling_mode-Bits {filling_mode!r}")
    if filling_mode & SYMBOL_FILLING_FOK:
        return "fok"
    if filling_mode & SYMBOL_FILLING_IOC:
        return "ioc"
    if trade_exemode == SYMBOL_TRADE_EXECUTION_MARKET:
        raise OrderFehler(
            f"Market Execution ohne FOK/IOC-Freigabe (filling_mode={filling_mode})"
        )
    return "return"


@dataclass(frozen=True, slots=True)
class SymbolSpec:
    """Die für eine Order relevanten Broker-Metadaten eines Symbols."""

    symbol: str
    digits: int
    point: float
    volume_min: float
    volume_max: float
    volume_step: float
    filling_mode: int
    trade_exemode: int
    stops_level: int = 0

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise OrderFehler("Symbolname fehlt")
        if self.digits < 0 or self.digits > 12:
            raise OrderFehler(f"{self.symbol}: ungültige Digits {self.digits}")
        if not math.isfinite(self.point) or self.point <= 0:
            raise OrderFehler(f"{self.symbol}: point muss positiv und endlich sein")
        if not math.isfinite(self.volume_min) or self.volume_min <= 0:
            raise OrderFehler(f"{self.symbol}: volume_min muss positiv sein")
        if not math.isfinite(self.volume_max) or self.volume_max < self.volume_min:
            raise OrderFehler(f"{self.symbol}: volume_max muss >= volume_min sein")
        if not math.isfinite(self.volume_step) or self.volume_step <= 0:
            raise OrderFehler(f"{self.symbol}: volume_step muss positiv sein")
        if self.stops_level < 0:
            raise OrderFehler(f"{self.symbol}: stops_level darf nicht negativ sein")
        try:
            leite_fuellung(self.filling_mode, self.trade_exemode)
        except OrderFehler as fehler:
            raise OrderFehler(f"{self.symbol}: {fehler}") from fehler

    @property
    def filling(self) -> str:
        """Abgeleitete Füllungsart aus ``filling_mode`` und ``trade_exemode``."""
        return leite_fuellung(self.filling_mode, self.trade_exemode)


def _stellen(step: float) -> int:
    """Nachkommastellen, die ein Volumenschritt benötigt."""
    text = f"{step:.12f}".rstrip("0")
    return len(text.split(".", 1)[1]) if "." in text else 0


def normalisiere_volumen(menge: float, spec: SymbolSpec) -> float:
    """Rundet eine Stückzahl **nach unten** auf den Broker-Volumenschritt.

    Nach unten ist Pflicht: Aufrunden würde das im Risikokern berechnete
    Risiko überschreiten. Liegt das Ergebnis unter ``volume_min``, ist der
    Auftrag nicht ausführbar und es wird ``0.0`` geliefert.
    """
    if not math.isfinite(float(menge)) or menge <= 0:
        return 0.0
    schritte = math.floor(float(menge) / spec.volume_step + 1e-9)
    volumen = round(schritte * spec.volume_step, _stellen(spec.volume_step))
    if volumen + 1e-12 < spec.volume_min:
        return 0.0
    return round(min(volumen, spec.volume_max), _stellen(spec.volume_step))


@dataclass(frozen=True, slots=True)
class OrderPlan:
    """Ein vollständiger, noch nicht gesendeter MT5-Marktauftrag."""

    symbol: str
    volumen: float
    preis: float
    stop_loss: float
    take_profit: float | None
    risiko: float
    request: dict[str, Any]

    def als_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "volumen": self.volumen,
            "preis": self.preis,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "risiko": round(self.risiko, 2),
            "request": dict(self.request),
        }


def plane_kauf(
    *,
    spec: SymbolSpec,
    ask: float,
    stop: float,
    equity: float,
    cash: float,
    grenzen: Any,
    take_profit: float | None = None,
    magic: int = 0,
    deviation: int = 20,
    kommentar: str = "",
) -> OrderPlan:
    """Baut aus einem risikogeprüften Kauf einen MT5-Request.

    Der Auftrag wird nur geplant. ``OrderPlan.request`` ist die exakte Struktur,
    die ein späterer, ausdrücklich freigegebener Adapter an ``order_send``
    übergeben würde.
    """
    if not math.isfinite(float(ask)) or ask <= 0:
        raise OrderFehler(f"{spec.symbol}: Ask muss positiv und endlich sein")
    if not math.isfinite(float(stop)) or stop <= 0:
        raise OrderFehler(f"{spec.symbol}: Stop muss positiv und endlich sein")
    if stop >= ask:
        raise OrderFehler(f"{spec.symbol}: Stop {stop} liegt nicht unter Ask {ask}")
    mindestabstand = spec.stops_level * spec.point
    if ask - stop < mindestabstand - 1e-12:
        raise OrderFehler(
            f"{spec.symbol}: Stop-Abstand {ask - stop:.6f} unterschreitet das "
            f"Broker-Stop-Level {mindestabstand:.6f}"
        )
    if take_profit is not None:
        if not math.isfinite(float(take_profit)) or take_profit <= ask:
            raise OrderFehler(f"{spec.symbol}: Take-Profit muss über Ask liegen")
        if take_profit - ask < mindestabstand - 1e-12:
            raise OrderFehler(f"{spec.symbol}: Take-Profit unterschreitet das Stop-Level")

    menge = positionsgroesse(float(equity), float(cash), float(ask), float(stop), grenzen)
    volumen = normalisiere_volumen(menge, spec)
    if volumen <= 0:
        raise OrderFehler(
            f"{spec.symbol}: berechnete Menge {menge:.6f} liegt unter dem "
            f"Broker-Minimum {spec.volume_min} oder ist null"
        )
    risiko = volumen * (ask - stop)
    risikogrenze = float(equity) * float(grenzen.risk_per_trade_pct) / 100.0
    if risiko > risikogrenze + 1e-9:
        raise OrderFehler(
            f"{spec.symbol}: Volumen {volumen} riskiert {risiko:.2f}, "
            f"Grenze {risikogrenze:.2f}"
        )

    request: dict[str, Any] = {
        "action": TRADE_ACTION_DEAL,
        "symbol": spec.symbol,
        "volume": volumen,
        "type": ORDER_TYPE_BUY,
        "price": float(ask),
        "sl": float(stop),
        "tp": float(take_profit) if take_profit is not None else 0.0,
        "deviation": max(0, int(deviation)),
        "magic": max(0, int(magic)),
        "comment": str(kommentar)[:31],
        "type_time": ORDER_TIME_GTC,
        "type_filling": FUELLUNGEN[spec.filling],
    }
    return OrderPlan(
        symbol=spec.symbol,
        volumen=volumen,
        preis=float(ask),
        stop_loss=float(stop),
        take_profit=float(take_profit) if take_profit is not None else None,
        risiko=risiko,
        request=request,
    )


@dataclass(frozen=True, slots=True)
class PositionsAbgleich:
    """Unterschiede zwischen lokalem Paper-Bestand und Broker-Bestand."""

    nur_lokal: tuple[str, ...] = ()
    nur_broker: tuple[str, ...] = ()
    abweichend: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not (self.nur_lokal or self.nur_broker or self.abweichend)

    def als_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "nur_lokal": list(self.nur_lokal),
            "nur_broker": list(self.nur_broker),
            "abweichend": list(self.abweichend),
        }


def gleiche_positionen(
    lokal: Mapping[str, float], broker: Mapping[str, float], *,
    toleranz: float = 1e-9,
) -> PositionsAbgleich:
    """Vergleicht Positionsmengen je Symbol; erkennt fehlende und abweichende.

    Der Abgleich ist bewusst richtungsneutral: Ein lokaler Kauf ohne
    Broker-Position und eine Broker-Position ohne lokalen Eintrag sind beide
    ein Fehler und dürfen nicht stillschweigend als „bereits gebucht“ gelten.
    """
    lokal_n = {str(k).upper(): float(v) for k, v in lokal.items()}
    broker_n = {str(k).upper(): float(v) for k, v in broker.items()}
    nur_lokal = tuple(sorted(set(lokal_n) - set(broker_n)))
    nur_broker = tuple(sorted(set(broker_n) - set(lokal_n)))
    abweichend = tuple(sorted(
        symbol for symbol in set(lokal_n) & set(broker_n)
        if abs(lokal_n[symbol] - broker_n[symbol]) > toleranz
    ))
    return PositionsAbgleich(nur_lokal, nur_broker, abweichend)


class PaperOrderGateway:
    """Einziger Gateway: plant Aufträge, sendet aber nie einen echten Auftrag."""

    def senden(self, plan: OrderPlan) -> None:
        del plan
        raise PaperOnlyError(
            "Echte MT5-Orders sind durch AGENTS.md gesperrt. "
            "Der Request wurde nur geplant und nicht gesendet."
        )


@dataclass(frozen=True, slots=True)
class DemoOrderFreigabe:
    """Prüfbare Freigabekette für den Demo-Order-Weg.

    Alle Bedingungen müssen ausdrücklich erfüllt sein. Die Reihenfolge der
    Gründe ist stabil, damit Tests und Oberfläche sie lesen können. Die harte
    Echtgeld-Sperre (``echtgeld_gesperrt``) ist immer Pflicht und darf nie
    abgeschaltet werden; Kontotyp, Konto-ID und Server prüft der Sende-Adapter
    zusätzlich unmittelbar vor jedem ``order_send`` erneut.
    """

    order_freigabe: bool
    konto_demo: bool
    konto_erwartet: bool = False
    echtgeld_gesperrt: bool = True
    sende_adapter: bool = False

    def pruefen(self) -> tuple[bool, tuple[str, ...]]:
        gruende: list[str] = []
        if self.order_freigabe is not True:
            gruende.append("Demo-Order-Freigabe ist nicht true")
        if self.echtgeld_gesperrt is not True:
            gruende.append("Echtgeld-Sperre ist nicht aktiv")
        if not self.konto_demo:
            gruende.append("Konto ist kein Demo-Konto")
        if not self.konto_erwartet:
            gruende.append(
                "MT5-Konto entspricht nicht dem erwarteten Konto oder Server"
            )
        if self.sende_adapter is not True:
            gruende.append("Kein freigegebener MT5-Sende-Adapter im Code")
        return (not gruende, tuple(gruende))


class DemoOrderGateway:
    """Demo-Gateway: sendet nur über einen gebundenen, prüfenden Adapter.

    Ohne Sende-Adapter bleibt der Weg gesperrt. Der Adapter wird erst nach
    bestandener Freigabekette aufgerufen und prüft das Konto unmittelbar vor
    ``order_send`` nochmals. Echtgeld-Aufträge haben keinen Gateway.
    """

    def __init__(
        self,
        sender: Any = None,
    ) -> None:
        self._sender = sender

    def senden(self, plan: OrderPlan, freigabe: DemoOrderFreigabe) -> dict[str, Any]:
        erlaubt, gruende = freigabe.pruefen()
        if not erlaubt:
            raise DemoOrderGesperrtError(
                "Demo-Order gesperrt: " + "; ".join(gruende)
            )
        if self._sender is None:
            raise DemoOrderGesperrtError(
                "Demo-Order gesperrt: kein Sende-Adapter gebunden; "
                "order_send wird nicht aufgerufen."
            )
        antwort = self._sender(plan, freigabe)
        if not isinstance(antwort, dict):
            raise DemoOrderGesperrtError(
                "Demo-Order gesperrt: Sende-Adapter lieferte keine Antwort."
            )
        return antwort
