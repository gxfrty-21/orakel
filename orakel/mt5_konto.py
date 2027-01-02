"""Nur lesende MT5-Kontodaten für die Übersicht.

Gelesen werden ausschliesslich ``account_info()`` und ``positions_get()`` aus
dem bereits laufenden, angemeldeten MT5-Terminal. Es gibt keinen Login, keinen
Kontowechsel, keine Order-Funktion und keinen Schreibzugriff. Fehlen Terminal
oder Modul, bleibt der Block ungültig (``ok=False``) und die Oberfläche zeigt
``–`` statt Paper-Zahlen. Der Block prüft zusätzlich, ob das Terminal mit dem
erwarteten Konto auf dem erwarteten Demo-Server verbunden ist; eine Abweichung
lässt die gelesenen Werte stehen und meldet sie separat in ``konto_pruefung``.
"""
from __future__ import annotations

import logging
import math
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping

from .kern.mt5_orders import (
    ACCOUNT_TRADE_MODE_CONTEST,
    ACCOUNT_TRADE_MODE_DEMO,
    ACCOUNT_TRADE_MODE_REAL,
)

LOGGER = logging.getLogger(__name__)
_LESESPERRE = threading.Lock()
# Gemeinsame MT5-Sperre: Lesen (Snapshot) und Demo-Senden laufen nie parallel.
MT5_SPERRE = _LESESPERRE
ERWARTETE_KONTO_ID = 5060216872
ERWARTETER_SERVER = "MetaQuotes-Demo"
_KONTO_TYP = {
    ACCOUNT_TRADE_MODE_DEMO: ("demo", "Demo-Konto"),
    ACCOUNT_TRADE_MODE_CONTEST: ("contest", "Wettbewerbskonto"),
    ACCOUNT_TRADE_MODE_REAL: ("real", "Echtgeldkonto"),
}


def _iso(dt: datetime | None = None) -> str:
    return (dt or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(
        microsecond=0
    ).isoformat()


def _feld(obj: Any, name: str, standard: Any = None) -> Any:
    if obj is None:
        return standard
    if isinstance(obj, Mapping):
        return obj.get(name, standard)
    return getattr(obj, name, standard)


def _zahl(wert: Any) -> float | None:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        zahl = float(wert)
    except (TypeError, ValueError):
        return None
    return zahl if math.isfinite(zahl) else None


def _ganz(wert: Any) -> int | None:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        return int(wert)
    except (TypeError, ValueError):
        return None


def _zeitpunkt(wert: Any) -> str | None:
    sekunden = _zahl(wert)
    if sekunden is None:
        return None
    try:
        return datetime.fromtimestamp(sekunden, tz=timezone.utc).replace(
            microsecond=0
        ).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _fehler_block(fehler: str, *, gelesen: str | None = None) -> dict[str, Any]:
    return {
        "ok": False,
        "verfuegbar": False,
        "fehler": fehler,
        "gelesen": gelesen or _iso(),
        "quelle": "MetaTrader5",
        "konto": None,
        "konto_pruefung": None,
        "positionen": None,
        "trades": None,
        "trades_fehler": None,
    }


def _letzter_fehler(mt5: Any) -> str:
    funktion = getattr(mt5, "last_error", None)
    if not callable(funktion):
        return "ohne Meldung"
    try:
        fehler = funktion()
    except Exception:  # noqa: BLE001 - Fehlertext darf das Lesen nicht abbrechen
        return "ohne Meldung"
    if isinstance(fehler, tuple) and len(fehler) == 2:
        text = f"Code {fehler[0]}: {fehler[1]}"
    else:
        text = str(fehler) if fehler else "ohne Meldung"
    return "".join(zeichen for zeichen in text if ord(zeichen) >= 32)[:200]


def _konto_daten(roh: Any) -> dict[str, Any]:
    modus = _ganz(_feld(roh, "trade_mode"))
    typ, text = _KONTO_TYP.get(modus, ("unbekannt", "Kontotyp unbekannt"))
    return {
        "konto_id": _ganz(_feld(roh, "login")),
        "server": str(_feld(roh, "server") or "") or None,
        "waehrung": str(_feld(roh, "currency") or "").strip() or None,
        "kontotyp": typ,
        "kontotyp_text": text,
        "demo": modus == ACCOUNT_TRADE_MODE_DEMO,
        "trade_mode": modus,
        "leverage": _ganz(_feld(roh, "leverage")),
        "balance": _zahl(_feld(roh, "balance")),
        "equity": _zahl(_feld(roh, "equity")),
        "margin": _zahl(_feld(roh, "margin")),
        "margin_free": _zahl(_feld(roh, "margin_free")),
        "margin_level": _zahl(_feld(roh, "margin_level")),
        "profit": _zahl(_feld(roh, "profit")),
    }


def _positions_daten(roh: Any) -> dict[str, Any] | None:
    if roh is None:
        return None
    typ = _ganz(_feld(roh, "type"))
    richtung = "kauf" if typ == 0 else "verkauf" if typ == 1 else None
    stop = _zahl(_feld(roh, "sl"))
    take_profit = _zahl(_feld(roh, "tp"))
    return {
        "ticket": _ganz(_feld(roh, "ticket")),
        "symbol": str(_feld(roh, "symbol") or ""),
        "richtung": richtung,
        "typ": typ,
        "volumen": _zahl(_feld(roh, "volume")),
        "einstieg": _zahl(_feld(roh, "price_open")),
        "kurs": _zahl(_feld(roh, "price_current")),
        "stop": stop if stop not in (None, 0.0) else None,
        "take_profit": take_profit if take_profit not in (None, 0.0) else None,
        "gewinn": _zahl(_feld(roh, "profit")),
        "swap": _zahl(_feld(roh, "swap")),
        "eroeffnet": _zeitpunkt(_feld(roh, "time")),
    }


def _deal_daten(roh: Any) -> dict[str, Any] | None:
    """Nur echte Kauf-/Verkaufs-Deals; Einzahlungen und Korrekturen fallen weg."""
    if roh is None:
        return None
    typ = _ganz(_feld(roh, "type"))
    if typ not in (0, 1):
        return None
    entry = _ganz(_feld(roh, "entry"))
    if entry not in (0, 1, 2, 3):
        return None
    return {
        "ticket": _ganz(_feld(roh, "ticket")),
        "position_id": _ganz(_feld(roh, "position_id")),
        "symbol": str(_feld(roh, "symbol") or ""),
        "typ": typ,
        "richtung": "kauf" if typ == 0 else "verkauf",
        "entry": entry,
        "volumen": _zahl(_feld(roh, "volume")),
        "preis": _zahl(_feld(roh, "price")),
        "gewinn": _zahl(_feld(roh, "profit")),
        "swap": _zahl(_feld(roh, "swap")),
        "kommission": _zahl(_feld(roh, "commission")),
        "gebuehr": _zahl(_feld(roh, "fee")),
        "zeit": _zeitpunkt(_feld(roh, "time")),
        "kommentar": str(_feld(roh, "comment") or "") or None,
    }


def _trades_aus_deals(deals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fasst Ein- und Ausstiegs-Deals je Position zu geschlossenen Trades zusammen."""
    gruppen: dict[int, list[dict[str, Any]]] = {}
    for deal in deals:
        schluessel = deal.get("position_id") or deal.get("ticket")
        if schluessel is None:
            continue
        gruppen.setdefault(int(schluessel), []).append(deal)
    trades: list[dict[str, Any]] = []
    for position_id, liste in gruppen.items():
        liste.sort(key=lambda d: (d.get("zeit") or "", d.get("ticket") or 0))
        rein = [d for d in liste if d.get("entry") == 0]
        raus = [d for d in liste if d.get("entry") in (1, 3)]
        if not raus:
            continue
        oeffnen = rein[0] if rein else liste[0]
        schliessen = raus[-1]
        symbol = schliessen.get("symbol") or oeffnen.get("symbol") or ""
        if not symbol:
            continue

        def summe(feld: str) -> float:
            werte = [d[feld] for d in liste if d.get(feld) is not None]
            return round(sum(werte), 2) if werte else 0.0

        gewinn = summe("gewinn")
        swap = summe("swap")
        kosten = round(summe("kommission") + summe("gebuehr"), 2)
        volumen = sum((d.get("volumen") or 0.0) for d in rein)
        if not volumen:
            volumen = abs(schliessen.get("volumen") or 0.0)
        trades.append({
            "position_id": position_id,
            "symbol": symbol,
            "richtung": oeffnen.get("richtung"),
            "volumen": round(abs(volumen), 2),
            "einstieg": oeffnen.get("preis"),
            "ausstieg": schliessen.get("preis"),
            "eroeffnet": oeffnen.get("zeit"),
            "geschlossen": schliessen.get("zeit"),
            "gewinn": gewinn,
            "swap": swap,
            "kosten": kosten,
            "netto": round(gewinn + swap + kosten, 2),
        })
    trades.sort(key=lambda t: (t.get("geschlossen") or "", t.get("position_id") or 0),
                reverse=True)
    return trades


def konto_daten(roh: Any) -> dict[str, Any]:
    """Normalisiert rohe MT5-Kontodaten (auch für den Demo-Sende-Adapter)."""
    return _konto_daten(roh)


def konto_ist_demo(konto: Mapping[str, Any] | None) -> bool:
    """Strenge Demo-Prüfung: Kontotyp ``demo``, Demo-Flag und ``trade_mode`` 0.

    Konto-ID und Server prüft zusätzlich ``pruefe_konto``. Beide Bedingungen
    zusammen sind Pflicht für den Demo-Order-Weg; bei ``real``, ``contest``,
    unbekannter Kontoart oder fehlenden Daten ist das Ergebnis ``False``.
    """
    if not isinstance(konto, Mapping):
        return False
    return (
        konto.get("kontotyp") == "demo"
        and konto.get("demo") is True
        and konto.get("trade_mode") == ACCOUNT_TRADE_MODE_DEMO
    )


def pruefe_konto(konto: Mapping[str, Any]) -> dict[str, Any]:
    """Prüft lesend, ob Konto-ID und Server dem erwarteten Demo-Konto entsprechen.

    Die Prüfung ändert weder die gelesenen Werte noch die Verbindung. Bei einer
    Abweichung bleibt ``ok`` des Snapshots wahr; ``konto_pruefung.ok`` wird falsch
    und nennt erwartete und tatsächliche Werte samt Abweichungen.
    """
    ist_konto = konto.get("konto_id")
    ist_server = konto.get("server")
    abweichungen: list[str] = []
    if ist_konto != ERWARTETE_KONTO_ID:
        abweichungen.append(
            f"Konto {ist_konto if ist_konto is not None else 'unbekannt'} "
            f"statt {ERWARTETE_KONTO_ID}"
        )
    if ist_server != ERWARTETER_SERVER:
        abweichungen.append(
            f"Server {ist_server or 'unbekannt'} statt {ERWARTETER_SERVER}"
        )
    hinweis: str | None = None
    if abweichungen:
        hinweis = (
            "MT5-Terminal ist nicht mit dem erwarteten Konto "
            f"{ERWARTETE_KONTO_ID} auf {ERWARTETER_SERVER} verbunden: "
            + "; ".join(abweichungen) + "."
        )
    return {
        "ok": not abweichungen,
        "erwartet": {
            "konto_id": ERWARTETE_KONTO_ID,
            "server": ERWARTETER_SERVER,
        },
        "ist": {"konto_id": ist_konto, "server": ist_server},
        "abweichungen": abweichungen,
        "hinweis": hinweis,
    }


def lies_mt5_snapshot(
    *,
    mt5: Any | None = None,
    jetzt: datetime | None = None,
) -> dict[str, Any]:
    """Liest Konto, offene Positionen und geschlossene Trades nur lesend aus MT5.

    ``mt5`` ist nur für Tests injizierbar. Im Betrieb wird das Modul
    ``MetaTrader5`` importiert und gegen das laufende Terminal initialisiert;
    es folgen weder ``login`` noch ein Kontowechsel noch ein Orderaufruf.
    """
    gelesen = _iso(jetzt)
    if mt5 is None:
        try:
            import MetaTrader5 as mt5_modul
        except ImportError:
            return _fehler_block(
                "MetaTrader5 ist nicht verfügbar; Kontodaten liest nur das "
                "Windows-Terminal.",
                gelesen=gelesen,
            )
        mt5 = mt5_modul

    with _LESESPERRE:
        try:
            initialisiert = bool(mt5.initialize())
        except Exception:  # noqa: BLE001 - Terminalfehler werden als Fehlerblock gemeldet
            LOGGER.warning("MT5-Initialisierung fehlgeschlagen", exc_info=True)
            return _fehler_block(
                "MT5-Terminal konnte nicht verbunden werden.", gelesen=gelesen
            )
        if not initialisiert:
            return _fehler_block(
                "MT5-Terminal nicht erreichbar (" + _letzter_fehler(mt5) + ").",
                gelesen=gelesen,
            )
        try:
            roh_konto = mt5.account_info()
            if roh_konto is None:
                return _fehler_block(
                    "MT5-Kontodaten nicht lesbar (" + _letzter_fehler(mt5) + ").",
                    gelesen=gelesen,
                )
            roh_positionen = mt5.positions_get()
            if roh_positionen is None:
                return _fehler_block(
                    "MT5-Positionen nicht lesbar (" + _letzter_fehler(mt5) + ").",
                    gelesen=gelesen,
                )
            konto = _konto_daten(roh_konto)
            positionen = [
                eintrag
                for eintrag in (_positions_daten(p) for p in roh_positionen)
                if eintrag is not None
            ]
            positionen.sort(key=lambda p: (p.get("ticket") or 0))
            trades: list[dict[str, Any]] | None = None
            trades_fehler: str | None = None
            historie = getattr(mt5, "history_deals_get", None)
            if callable(historie):
                basis = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc)
                try:
                    roh_deals = historie(
                        datetime(2000, 1, 1, tzinfo=timezone.utc),
                        basis + timedelta(days=1),
                    )
                except Exception:  # noqa: BLE001 - Historie darf Konto nicht verwerfen
                    LOGGER.warning("MT5-Trade-Historie lesen fehlgeschlagen", exc_info=True)
                    roh_deals = None
                if roh_deals is None:
                    trades_fehler = (
                        "MT5-Trade-Historie nicht lesbar (" + _letzter_fehler(mt5) + ")."
                    )
                else:
                    deals = [
                        eintrag
                        for eintrag in (_deal_daten(d) for d in roh_deals)
                        if eintrag is not None
                    ]
                    trades = _trades_aus_deals(deals)
            else:
                trades_fehler = "MT5-Trade-Historie nicht verfügbar."
            return {
                "ok": True,
                "verfuegbar": True,
                "fehler": None,
                "gelesen": gelesen,
                "quelle": "MetaTrader5",
                "konto": konto,
                "konto_pruefung": pruefe_konto(konto),
                "positionen": positionen,
                "trades": trades,
                "trades_fehler": trades_fehler,
            }
        except Exception:  # noqa: BLE001 - Lesefehler bricht die Übersicht nicht ab
            LOGGER.warning("MT5-Kontodaten lesen fehlgeschlagen", exc_info=True)
            return _fehler_block(
                "MT5-Kontodaten konnten nicht gelesen werden.", gelesen=gelesen
            )
        finally:
            try:
                mt5.shutdown()
            except Exception:  # noqa: BLE001 - Schliessen ist Aufräumen
                LOGGER.debug("MT5-Verbindung schliessen fehlgeschlagen", exc_info=True)


def hole_mt5_block(
    cfg: Any,
    *,
    leser: Callable[[Any], dict[str, Any]] | None = None,
    jetzt: datetime | None = None,
) -> dict[str, Any]:
    """Liefert den MT5-Block; ein Testleser darf nur für Tests injiziert werden.

    Bei ``ok=true`` und vorhandenem Konto wird ``konto_pruefung`` immer aus dem
    Konto neu gebildet, damit auch ein injizierter oder veralteter Block keine
    fehlende oder falsche Prüfung weiterreicht.
    """
    if leser is None:
        return lies_mt5_snapshot(jetzt=jetzt)
    try:
        block = leser(cfg)
    except Exception:  # noqa: BLE001 - injizierter Leser darf die API nicht abbrechen
        LOGGER.warning("MT5-Leser fehlgeschlagen", exc_info=True)
        return _fehler_block(
            "MT5-Kontodaten konnten nicht gelesen werden.", gelesen=_iso(jetzt)
        )
    if not isinstance(block, dict):
        return _fehler_block(
            "MT5-Kontodaten konnten nicht gelesen werden.", gelesen=_iso(jetzt)
        )
    if block.get("ok") is True and isinstance(block.get("konto"), Mapping):
        block = {**block, "konto_pruefung": pruefe_konto(block["konto"])}
    return block
