"""Demo-Takt: der Bot handelt nur auf dem verifizierten MT5-Demo-Konto.

Der Takt nutzt dieselben Regeln wie der Paper-Takt: aktive Auswahl, Signal auf
der letzten abgeschlossenen M15-Kerze, ATR-Stop, Positionsgrösse und
Risikomanager. Orders gehen ausschliesslich über den Demo-Order-Weg
(``demo.toml``, verifiziertes Konto 5060216872 auf MetaQuotes-Demo). Vor jedem
``order_send`` prüft der Sende-Adapter Kontotyp, Konto-ID und Server erneut.
Echtgeld-, Wettbewerbs- und unbekannte Konten bleiben gesperrt; Shorts und
Regeländerungen gibt es nicht.
"""
from __future__ import annotations

import json
import logging
import math
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Mapping
from zoneinfo import ZoneInfo

import pandas as pd

from .config import Config, RisikoGrenzen
from .demo_order import (
    baue_demo_freigabe,
    demo_order_bereitschaft,
    lade_demo_freigabe,
    plane_demo_kauf,
    sende_demo_request,
)
from .kern.data import pruefe_daten
from .kern.markt import korrelation_max
from .kern.mt5_orders import (
    DemoOrderGateway,
    DemoOrderGesperrtError,
    FUELLUNGEN,
    ORDER_TIME_GTC,
    ORDER_TYPE_BUY,
    ORDER_TYPE_SELL,
    OrderFehler,
    SYMBOL_TRADE_MODE_CLOSEONLY,
    SYMBOL_TRADE_MODE_DISABLED,
    SYMBOL_TRADE_MODE_FULL,
    SYMBOL_TRADE_MODE_LONGONLY,
    SymbolSpec,
    TRADE_ACTION_DEAL,
)
from .kern.paper import handelstag, kurs_max_alter_stunden
from .kern.risk import KontoZustand, Order, Risikomanager, positionsgroesse
from .kern.strategies import atr, strategien
from .mt5_konto import MT5_SPERRE, konto_daten

LOGGER = logging.getLogger(__name__)
ORAKEL_MAGIC = 100001
KERZEN_ABRUF = 900
M15_MINUTEN = 15
BINDUNG_KEY = "demo_positionen"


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
    except Exception:  # noqa: BLE001 - Fehlertext darf den Takt nicht abbrechen
        return "ohne Meldung"
    text = str(fehler) if fehler else "ohne Meldung"
    return "".join(zeichen for zeichen in text if ord(zeichen) >= 32)[:200]


def _zeitzone(cfg: Config) -> ZoneInfo:
    name = str((cfg.abschnitt("daten") or {}).get("server_zeitzone") or "UTC")
    try:
        return ZoneInfo(name)
    except Exception as exc:  # noqa: BLE001 - ungültige Zeitzone wird gemeldet
        raise ValueError(f"ungültige server_zeitzone {name!r}") from exc


def _mt5_zeit_utc(sekunden: float, tz: ZoneInfo) -> pd.Timestamp:
    """MT5-Zeitstempel sind Server-Wandzeit; Umrechnung in echte UTC."""
    wand = datetime.fromtimestamp(float(sekunden), tz=timezone.utc).replace(tzinfo=None)
    return pd.Timestamp(wand.replace(tzinfo=tz).astimezone(timezone.utc))


def _ohlc_gueltig(zeile: Any) -> bool:
    werte = []
    for spalte in ("open", "high", "low", "close"):
        wert = _zahl(zeile[spalte])
        if wert is None or wert <= 0:
            return False
        werte.append(wert)
    o, h, l, c = werte
    return h >= max(o, c) - 1e-9 and l <= min(o, c) + 1e-9 and h >= l


def _timeframe_m15(mt5: Any) -> int:
    wert = _ganz(getattr(mt5, "TIMEFRAME_M15", None))
    return wert if wert is not None and wert > 0 else 15


def _kerzen(
    mt5: Any, symbol: str, cfg: Config, jetzt_ts: pd.Timestamp
) -> tuple[pd.DataFrame | None, str | None]:
    """Liest M15-Kerzen und liefert nur abgeschlossene Kerzen in UTC."""
    roh = mt5.copy_rates_from_pos(symbol, _timeframe_m15(mt5), 0, KERZEN_ABRUF)
    if roh is None or len(roh) == 0:
        return None, f"keine M15-Kerzen vom MT5-Terminal ({_mt5_fehler(mt5)})"
    df = pd.DataFrame(roh)
    fehlend = [spalte for spalte in ("time", "open", "high", "low", "close")
               if spalte not in df.columns]
    if fehlend:
        return None, "MT5-Kerzen ohne Spalten " + ", ".join(fehlend)
    tz = _zeitzone(cfg)
    zeiten: list[pd.Timestamp] = []
    for wert in df["time"]:
        sekunden = _zahl(wert)
        if sekunden is None:
            return None, "MT5-Kerze ohne gültige Zeit"
        zeiten.append(_mt5_zeit_utc(sekunden, tz))
    df = df.assign(ts=pd.to_datetime(zeiten, utc=True))
    df = df.sort_values("ts").drop_duplicates("ts").reset_index(drop=True)
    for spalte in ("open", "high", "low", "close"):
        df[spalte] = pd.to_numeric(df[spalte], errors="coerce")
    geschlossen = df[
        df["ts"] + pd.Timedelta(minutes=M15_MINUTEN) <= jetzt_ts
    ].reset_index(drop=True)
    if geschlossen.empty:
        return None, "keine abgeschlossene M15-Kerze"
    if not _ohlc_gueltig(geschlossen.iloc[-1]):
        return None, "letzte abgeschlossene Kerze ungültig (OHLC)"
    qualitaet = pruefe_daten(
        geschlossen, symbol, cfg, timeframe="M15",
        jetzt=jetzt_ts.to_pydatetime(), mindest_kerzen=60,
    )
    if not qualitaet.ok:
        return None, "Datenqualität nicht freigegeben: " + "; ".join(qualitaet.fehler)
    return geschlossen, None


def _positionen(roh: Any) -> list[dict[str, Any]]:
    liste: list[dict[str, Any]] = []
    for p in roh or ():
        ticket = _ganz(_feld(p, "ticket"))
        symbol = str(_feld(p, "symbol") or "").strip()
        volumen = _zahl(_feld(p, "volume"))
        if ticket is None or ticket <= 0 or not symbol or volumen is None or volumen <= 0:
            continue
        liste.append({
            "ticket": ticket,
            "symbol": symbol,
            "typ": _ganz(_feld(p, "type")),
            "volumen": volumen,
            "magic": _ganz(_feld(p, "magic")) or 0,
            "kurs": _zahl(_feld(p, "price_current")) or _zahl(_feld(p, "price_open")),
        })
    liste.sort(key=lambda eintrag: eintrag["ticket"])
    return liste


def _symbol_spec(roh: Any, symbol: str) -> SymbolSpec:
    digits = _ganz(_feld(roh, "digits"))
    point = _zahl(_feld(roh, "point"))
    volume_min = _zahl(_feld(roh, "volume_min"))
    volume_max = _zahl(_feld(roh, "volume_max"))
    volume_step = _zahl(_feld(roh, "volume_step"))
    filling_mode = _ganz(_feld(roh, "filling_mode"))
    trade_exemode = _ganz(_feld(roh, "trade_exemode"))
    stops_level = _ganz(_feld(roh, "trade_stops_level", 0)) or 0
    if None in (digits, point, volume_min, volume_max, volume_step,
                filling_mode, trade_exemode):
        raise OrderFehler(f"{symbol}: Symbol-Metadaten unvollständig")
    return SymbolSpec(
        symbol=symbol,
        digits=int(digits),
        point=float(point),
        volume_min=float(volume_min),
        volume_max=float(volume_max),
        volume_step=float(volume_step),
        filling_mode=int(filling_mode),
        trade_exemode=int(trade_exemode),
        stops_level=max(0, int(stops_level)),
    )


def _darf_kaufen(trade_mode: int | None) -> bool:
    return trade_mode in (SYMBOL_TRADE_MODE_FULL, SYMBOL_TRADE_MODE_LONGONLY)


def _darf_long_schliessen(trade_mode: int | None) -> bool:
    return trade_mode in (
        SYMBOL_TRADE_MODE_FULL,
        SYMBOL_TRADE_MODE_CLOSEONLY,
        SYMBOL_TRADE_MODE_LONGONLY,
    )


def _handelsmodus_text(trade_mode: int | None) -> str:
    if trade_mode == SYMBOL_TRADE_MODE_DISABLED:
        return "Handel ist derzeit ausgesetzt (Symbol deaktiviert, z. B. Markt geschlossen)"
    return "Handel für Käufe nicht freigegeben"


def _merken(db: Any, ergebnis: dict[str, Any]) -> None:
    db.zustand_setzen("demo_handel_letzter_lauf", ergebnis)


def _lade_bindungen(db: Any) -> dict[str, dict[str, Any]]:
    roh = db.zustand(BINDUNG_KEY) or {}
    if not isinstance(roh, Mapping):
        return {}
    return {
        str(ticket): dict(eintrag) for ticket, eintrag in roh.items()
        if isinstance(eintrag, Mapping)
    }


def _speichere_bindungen(
    db: Any, bindungen: Mapping[str, Mapping[str, Any]]
) -> None:
    db.zustand_setzen(
        BINDUNG_KEY, {str(ticket): dict(eintrag) for ticket, eintrag in bindungen.items()}
    )


def _gesperrt(
    db: Any,
    cfg: Config,
    zeit_iso: str,
    gruende: list[str],
    *,
    konto: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    status = demo_order_bereitschaft(cfg, konto)
    liste = [str(grund) for grund in gruende] or list(status["gruende"])
    ergebnis: dict[str, Any] = {
        "ok": True,
        "zeit": zeit_iso,
        "handelsmodus": "aus",
        "demo_freigabe": False,
        "echtgeld_gesperrt": True,
        "konto": dict(konto) if isinstance(konto, Mapping) else None,
        "auswahl": [],
        "auftraege": [],
        "eroeffnet": [],
        "geschlossen": [],
        "offene_positionen": [],
        "gruende": liste,
        "demo_order": status,
    }
    vorher = db.zustand("demo_handel_letzter_lauf") or {}
    if vorher.get("handelsmodus") != "aus" or vorher.get("gruende") != liste:
        db.ereignis(
            "warnung", "Demo-Handel",
            "Demo-Order-Weg gesperrt: " + "; ".join(liste),
        )
    _merken(db, ergebnis)
    return ergebnis


def _takt_intern(
    cfg: Config, db: Any, mt5: Any, zeit_dt: datetime, zeit_ts: pd.Timestamp
) -> dict[str, Any]:
    zeit_iso = zeit_dt.isoformat()
    roh_konto = mt5.account_info()
    if roh_konto is None:
        return _gesperrt(
            db, cfg, zeit_iso,
            ["MT5-Kontodaten nicht lesbar (" + _mt5_fehler(mt5) + ")"],
        )
    konto = konto_daten(roh_konto)
    freigabe, release, _, _ = baue_demo_freigabe(cfg, konto)
    erlaubt, roh_gruende = freigabe.pruefen()
    if release.get("fehler"):
        erlaubt = False
    if not erlaubt:
        status = demo_order_bereitschaft(cfg, konto)
        return _gesperrt(db, cfg, zeit_iso, list(status["gruende"]), konto=konto)

    equity = _zahl(konto.get("equity"))
    margin_free = _zahl(konto.get("margin_free"))
    if equity is None or margin_free is None or equity <= 0 or margin_free <= 0:
        return _gesperrt(
            db, cfg, zeit_iso,
            ["MT5-Kontodaten (Equity/freie Margin) fehlen oder sind ungültig"],
            konto=konto,
        )

    roh_positionen = mt5.positions_get()
    if roh_positionen is None:
        return _gesperrt(
            db, cfg, zeit_iso,
            ["MT5-Positionen nicht lesbar (" + _mt5_fehler(mt5) + ")"],
            konto=konto,
        )
    positionen = _positionen(roh_positionen)

    gewaehlte = list(db.auswahl())
    wahl_nach_symbol: dict[str, Any] = {
        str(wahl["symbol"]): wahl for wahl in gewaehlte
    }

    def bindung_aus_wahl(symbol: str) -> dict[str, Any] | None:
        wahl = wahl_nach_symbol.get(symbol)
        if wahl is None:
            return None
        vid = _ganz(wahl["validierung_id"])
        zeile = db.validierung(int(vid)) if vid is not None else None
        if zeile is None:
            return None
        return {
            "symbol": symbol,
            "validierung_id": int(vid),
            "schluessel": str(wahl["schluessel"]),
            "strategie": str(zeile["strategie"]),
            "seit": zeit_iso,
        }

    # Jede Bot-Position bleibt an die Strategie/Validierung ihres Einstiegs
    # gebunden, auch wenn die aktive Auswahl später wechselt oder entfällt.
    alte_bindungen = _lade_bindungen(db)
    offene_tickets = {str(p["ticket"]) for p in positionen}
    bindungen = {
        ticket: eintrag for ticket, eintrag in alte_bindungen.items()
        if ticket in offene_tickets
    }
    verwaiste = {
        ticket: eintrag for ticket, eintrag in alte_bindungen.items()
        if ticket not in offene_tickets
    }
    for p in positionen:
        if p["magic"] != ORAKEL_MAGIC or p["typ"] != ORDER_TYPE_BUY:
            continue
        ticket = str(p["ticket"])
        if ticket in bindungen:
            continue
        kandidaten = [
            (alt_ticket, eintrag) for alt_ticket, eintrag in verwaiste.items()
            if eintrag.get("symbol") == p["symbol"]
        ]
        if len(kandidaten) == 1:
            alt_ticket, eintrag = kandidaten[0]
            bindungen[ticket] = dict(eintrag)
            verwaiste.pop(alt_ticket, None)
    for p in positionen:
        if p["magic"] != ORAKEL_MAGIC or p["typ"] != ORDER_TYPE_BUY:
            continue
        ticket = str(p["ticket"])
        if ticket in bindungen:
            continue
        eintrag = bindung_aus_wahl(p["symbol"])
        if eintrag is not None:
            bindungen[ticket] = eintrag
    _speichere_bindungen(db, bindungen)
    daten_cfg = cfg.abschnitt("daten") or {}
    max_alter = kurs_max_alter_stunden(daten_cfg)
    grenzen = RisikoGrenzen.aus_config(cfg)
    manager = Risikomanager(grenzen)
    strategie_map = strategien(cfg, zeitrahmen="M15")

    zustand = db.zustand("demo_konto") or {}
    heute = handelstag(zeit_dt)
    hoechst = max(float(zustand.get("hoechststand") or equity), equity)
    if zustand.get("datum") == heute and _zahl(zustand.get("tagesstart")) is not None:
        tagesstart = float(zustand["tagesstart"])
    else:
        tagesstart = equity
    db.zustand_setzen(
        "demo_konto",
        {"datum": heute, "tagesstart": tagesstart, "hoechststand": hoechst},
    )
    konto_zustand = KontoZustand(
        equity=equity,
        cash=margin_free,
        hoechststand=hoechst,
        tagesstart_equity=tagesstart,
        positionen=[
            {"menge": float(p["volumen"]), "kurs": float(p["kurs"] or 0.0)}
            for p in positionen
        ],
    )
    stopp = manager.stopp_grund(konto_zustand)

    daten_cache: dict[str, pd.DataFrame] = {}
    daten_fehler: dict[str, str] = {}

    def hole_daten(symbol: str) -> pd.DataFrame | None:
        if symbol in daten_cache:
            return daten_cache[symbol]
        if symbol in daten_fehler:
            return None
        try:
            df, problem = _kerzen(mt5, symbol, cfg, zeit_ts)
        except Exception as exc:  # noqa: BLE001 - Symbolfehler wird gemeldet
            df, problem = None, f"MT5-Kerzen nicht lesbar: {exc}"
        if df is None:
            daten_fehler[symbol] = problem or "keine M15-Kerzen"
            return None
        daten_cache[symbol] = df
        return df

    auswahl_status: dict[str, dict[str, Any]] = {}
    for wahl in gewaehlte:
        symbol = str(wahl["symbol"])
        vid = _ganz(wahl["validierung_id"])
        zeile = db.validierung(int(vid)) if vid is not None else None
        auswahl_status[symbol] = {
            "symbol": symbol,
            "schluessel": str(wahl["schluessel"]),
            "validierung_id": vid,
            "strategie": str(zeile["strategie"]) if zeile is not None else None,
            "signal": None,
            "atr": None,
            "kurs": None,
            "stop": None,
            "status": "nicht geprüft",
        }

    auftraege: list[dict[str, Any]] = []
    eroeffnet: list[dict[str, Any]] = []
    geschlossen: list[dict[str, Any]] = []
    gesperrte_symbole: set[str] = set()
    gateway = DemoOrderGateway(
        sender=lambda plan, f: sende_demo_request(plan.request, f, mt5=mt5)
    )

    def auftrag_buchen(
        eintrag: dict[str, Any], antwort: dict[str, Any], *, erfolg_text: str,
        fehler_text: str,
    ) -> bool:
        auftraege.append(eintrag)
        if antwort.get("ok"):
            db.ereignis("info", "Demo-Handel", erfolg_text)
            return True
        db.ereignis(
            "warnung", "Demo-Handel",
            f"{fehler_text} (retcode {antwort.get('retcode')}: "
            f"{antwort.get('kommentar') or 'ohne Kommentar'})",
        )
        return False

    # ---------- 1) Offene Bot-Positionen: Signal-Ausstieg ----------
    for position in list(positionen):
        if position["magic"] != ORAKEL_MAGIC or position["typ"] != ORDER_TYPE_BUY:
            continue
        symbol = position["symbol"]
        bindung = bindungen.get(str(position["ticket"]))
        if bindung is None:
            continue
        df = hole_daten(symbol)
        if df is None:
            continue
        letzte_ts = df["ts"].iloc[-1]
        alter_h = (zeit_ts - letzte_ts).total_seconds() / 3600.0
        if alter_h > max_alter:
            continue
        vid = _ganz(bindung.get("validierung_id"))
        zeile = db.validierung(int(vid)) if vid is not None else None
        if zeile is None:
            db.ereignis(
                "warnung", "Demo-Handel",
                f"{symbol}: Strategiebindung der Demo-Position "
                f"{position['ticket']} fehlt; Position bleibt offen (Broker-Stop aktiv)",
            )
            continue
        try:
            parameter = json.loads(zeile["parameter"])
            strat = strategie_map.get(zeile["strategie"])
            if strat is None or not isinstance(parameter, dict):
                continue
            signal = float(strat.signale(df, parameter)[-1])
        except Exception as exc:  # noqa: BLE001 - Signalproblem wird protokolliert
            db.ereignis(
                "warnung", "Demo-Handel",
                f"{symbol}: Signal für Ausstieg nicht berechenbar: {exc}",
            )
            continue
        if not math.isfinite(signal):
            db.ereignis(
                "warnung", "Demo-Handel",
                f"{symbol}: Signal ungültig (NaN) für Demo-Position "
                f"{position['ticket']}; Position bleibt offen",
            )
            continue
        if signal > 0:
            continue
        try:
            info = mt5.symbol_info(symbol)
            if info is None:
                continue
            spec = _symbol_spec(info, symbol)
            trade_mode = _ganz(_feld(info, "trade_mode"))
            if not _darf_long_schliessen(trade_mode):
                continue
            tick = mt5.symbol_info_tick(symbol)
            bid = _zahl(_feld(tick, "bid"))
            if bid is None or bid <= 0:
                continue
            request = {
                "action": TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": float(position["volumen"]),
                "type": ORDER_TYPE_SELL,
                "position": int(position["ticket"]),
                "price": float(bid),
                "deviation": 20,
                "magic": ORAKEL_MAGIC,
                "comment": "orakel-demo-exit",
                "type_time": ORDER_TIME_GTC,
                "type_filling": FUELLUNGEN[spec.filling],
            }
            antwort = sende_demo_request(request, freigabe, mt5=mt5)
        except (DemoOrderGesperrtError, OrderFehler) as exc:
            eintrag = {
                "aktion": "verkaufen", "symbol": symbol,
                "volumen": float(position["volumen"]), "preis": None,
                "position": position["ticket"], "magic": ORAKEL_MAGIC,
                "ok": False, "retcode": None, "order": None, "deal": None,
                "kommentar": str(exc), "fehler": None,
                "grund": "Strategiesignal neutral (Ausstieg gesperrt)",
            }
            auftraege.append(eintrag)
            db.ereignis(
                "warnung", "Demo-Handel",
                f"{symbol}: Demo-Ausstieg nicht gesendet — {exc}",
            )
            continue
        eintrag = {
            "aktion": "verkaufen", "symbol": symbol,
            "volumen": float(position["volumen"]), "preis": float(bid),
            "position": position["ticket"], "magic": ORAKEL_MAGIC,
            "ok": bool(antwort.get("ok")), "retcode": antwort.get("retcode"),
            "order": antwort.get("order"), "deal": antwort.get("deal"),
            "kommentar": antwort.get("kommentar"), "fehler": antwort.get("fehler"),
            "grund": "Strategiesignal neutral",
        }
        erfolg = auftrag_buchen(
            eintrag, antwort,
            erfolg_text=(
                f"{symbol}: Demo-Verkauf {position['volumen']:g} Lots zu "
                f"{float(bid):.5f} (Strategiesignal neutral), "
                f"Ticket {position['ticket']}"
            ),
            fehler_text=f"{symbol}: Demo-Verkauf nicht ausgeführt",
        )
        if erfolg:
            geschlossen.append(eintrag)
            gesperrte_symbole.add(symbol)
            bindungen.pop(str(position["ticket"]), None)
            _speichere_bindungen(db, bindungen)
            positionen = [
                p for p in positionen if p["ticket"] != position["ticket"]
            ]

    # ---------- 2) Einstiege nur für die aktive Auswahl ----------
    for symbol, status_eintrag in auswahl_status.items():
        wahl = wahl_nach_symbol[symbol]
        if symbol in gesperrte_symbole:
            status_eintrag["status"] = "in diesem Takt geschlossen; kein Wiedereinstieg"
            continue
        vorhandene = [p for p in positionen if p["symbol"] == symbol]
        if vorhandene:
            bot = any(p["magic"] == ORAKEL_MAGIC for p in vorhandene)
            status_eintrag["status"] = (
                "Bot-Position offen; kein neuer Einstieg" if bot
                else "manuelle Position auf Symbol; kein Einstieg"
            )
            continue
        zeile = db.validierung(int(status_eintrag["validierung_id"])) \
            if status_eintrag["validierung_id"] is not None else None
        if zeile is None:
            status_eintrag["status"] = "Validierung nicht gefunden"
            continue
        df = hole_daten(symbol)
        if df is None:
            status_eintrag["status"] = daten_fehler.get(symbol, "keine M15-Kerzen")
            continue
        if len(df) < 60:
            status_eintrag["status"] = f"zu wenige abgeschlossene Kerzen ({len(df)} < 60)"
            continue
        letzte_ts = df["ts"].iloc[-1]
        alter_h = (zeit_ts - letzte_ts).total_seconds() / 3600.0
        if alter_h > max_alter:
            status_eintrag["status"] = (
                f"Kurs {alter_h:.1f} h alt (Grenze {max_alter:.0f} h)"
            )
            continue
        try:
            parameter = json.loads(zeile["parameter"])
            strat = strategie_map.get(zeile["strategie"])
            if strat is None or not isinstance(parameter, dict):
                status_eintrag["status"] = (
                    f"Strategie {zeile['strategie']!r} nicht verfügbar"
                )
                continue
            signal = float(strat.signale(df, parameter)[-1])
        except Exception as exc:  # noqa: BLE001 - Signalproblem wird gemeldet
            status_eintrag["status"] = f"Signal nicht berechenbar: {exc}"
            continue
        if not math.isfinite(signal):
            signal = 0.0
        status_eintrag["signal"] = round(signal, 4)
        if signal <= 0:
            status_eintrag["status"] = "kein Kaufsignal (Signal neutral / 0)"
            continue
        try:
            atr_wert = float(atr(df, 14).iloc[-1])
        except Exception as exc:  # noqa: BLE001 - ATR-Problem wird gemeldet
            status_eintrag["status"] = f"ATR nicht berechenbar: {exc}"
            continue
        if not math.isfinite(atr_wert) or atr_wert <= 0:
            status_eintrag["status"] = "ATR ungültig"
            continue
        status_eintrag["atr"] = round(atr_wert, 5)
        info = mt5.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if info is None or tick is None:
            status_eintrag["status"] = "Symbol- oder Tickdaten nicht lesbar"
            continue
        trade_mode = _ganz(_feld(info, "trade_mode"))
        if not _darf_kaufen(trade_mode):
            status_eintrag["status"] = _handelsmodus_text(trade_mode)
            continue
        ask = _zahl(_feld(tick, "ask"))
        if ask is None or ask <= 0:
            status_eintrag["status"] = "kein gültiger Ask-Kurs"
            continue
        status_eintrag["kurs"] = round(ask, 5)
        try:
            spec = _symbol_spec(info, symbol)
        except OrderFehler as exc:
            status_eintrag["status"] = str(exc)
            continue
        stop = ask - grenzen.atr_stop_multiple * atr_wert
        if not math.isfinite(stop) or stop <= 0:
            status_eintrag["status"] = "Stop ungültig (ATR zu gross)"
            continue
        status_eintrag["stop"] = round(stop, 5)
        menge = positionsgroesse(equity, margin_free, ask, stop, grenzen)
        order = Order(
            symbol=symbol, aktion="kaufen", menge=menge, kurs=ask,
            strategie=str(wahl["schluessel"]), stop=stop,
        )
        for offen in positionen:
            if offen["symbol"] != symbol:
                hole_daten(offen["symbol"])
        k = korrelation_max(
            symbol, daten_cache,
            [p["symbol"] for p in positionen if p["symbol"] != symbol],
            grenzen.correlation_lookback,
        )
        pruefung = manager.pruefe(
            order,
            replace(konto_zustand, letzte_korrelation=k) if k is not None
            else konto_zustand,
        )
        if not pruefung.genehmigt:
            grund = pruefung.gruende[0] if pruefung.gruende else "abgelehnt"
            status_eintrag["status"] = "vom Risiko abgelehnt: " + grund
            db.ereignis(
                "warnung", "Risiko",
                f"{symbol}: Demo-Kauf abgelehnt — {grund}",
            )
            continue
        if menge <= 0:
            status_eintrag["status"] = "Menge 0 (Stop-Abstand oder Bargeld)"
            continue
        try:
            plan = plane_demo_kauf(
                cfg, konto, spec=spec, ask=ask, stop=stop,
                magic=ORAKEL_MAGIC, deviation=20,
                kommentar=f"orakel {wahl['schluessel']}",
            )
        except OrderFehler as exc:
            status_eintrag["status"] = f"Orderplanung abgelehnt: {exc}"
            continue
        try:
            antwort = gateway.senden(plan, freigabe)
        except (DemoOrderGesperrtError, OrderFehler) as exc:
            status_eintrag["status"] = f"Demo-Order gesperrt: {exc}"
            eintrag = {
                "aktion": "kaufen", "symbol": symbol,
                "volumen": float(plan.volumen), "preis": float(plan.preis),
                "stop": float(plan.stop_loss), "magic": ORAKEL_MAGIC,
                "ok": False, "retcode": None, "order": None, "deal": None,
                "kommentar": str(exc), "fehler": None,
                "grund": "Kaufsignal " + str(wahl["schluessel"]),
            }
            auftraege.append(eintrag)
            db.ereignis(
                "warnung", "Demo-Handel",
                f"{symbol}: Demo-Kauf nicht gesendet — {exc}",
            )
            continue
        eintrag = {
            "aktion": "kaufen", "symbol": symbol,
            "volumen": float(plan.volumen), "preis": float(plan.preis),
            "stop": float(plan.stop_loss), "magic": ORAKEL_MAGIC,
            "ok": bool(antwort.get("ok")), "retcode": antwort.get("retcode"),
            "order": antwort.get("order"), "deal": antwort.get("deal"),
            "kommentar": antwort.get("kommentar"), "fehler": antwort.get("fehler"),
            "grund": "Kaufsignal " + str(wahl["schluessel"]),
        }
        erfolg = auftrag_buchen(
            eintrag, antwort,
            erfolg_text=(
                f"{symbol}: Demo-Kauf {plan.volumen:g} Lots zu "
                f"{plan.preis:.5f}, Stop {plan.stop_loss:.5f} "
                f"({wahl['schluessel']}), Ticket {antwort.get('order')}"
            ),
            fehler_text=f"{symbol}: Demo-Kauf nicht ausgeführt",
        )
        if erfolg:
            status_eintrag["status"] = "Demo-Kauf ausgeführt"
            eroeffnet.append(eintrag)
            gesperrte_symbole.add(symbol)
            ticket_neu: int | None = None
            try:
                frische_roh = mt5.positions_get()
            except Exception:  # noqa: BLE001 - Positionsabruf wird protokolliert
                frische_roh = None
                LOGGER.warning("Positionen nach Demo-Kauf nicht lesbar", exc_info=True)
            if frische_roh is not None:
                frische = _positionen(frische_roh)
                bekannt = {p["ticket"] for p in positionen}
                kandidaten = [
                    p for p in frische
                    if p["symbol"] == symbol and p["magic"] == ORAKEL_MAGIC
                    and p["typ"] == ORDER_TYPE_BUY
                    and p["ticket"] not in bekannt
                ]
                if kandidaten:
                    ticket_neu = kandidaten[0]["ticket"]
                positionen = frische
            if ticket_neu is None:
                ticket_neu = _ganz(antwort.get("order")) or _ganz(antwort.get("deal"))
            if ticket_neu is not None:
                bindungen[str(ticket_neu)] = {
                    "symbol": symbol,
                    "validierung_id": status_eintrag["validierung_id"],
                    "schluessel": str(wahl["schluessel"]),
                    "strategie": status_eintrag["strategie"],
                    "seit": zeit_iso,
                }
                _speichere_bindungen(db, bindungen)
            else:
                db.ereignis(
                    "warnung", "Demo-Handel",
                    f"{symbol}: Ticket der neuen Demo-Position nicht ermittelbar; "
                    "Bindung wird beim nächsten Takt ergänzt",
                )
        else:
            status_eintrag["status"] = (
                "Demo-Kauf abgelehnt (retcode "
                f"{antwort.get('retcode')}: {antwort.get('kommentar') or 'ohne Kommentar'})"
            )

    _speichere_bindungen(db, bindungen)
    ergebnis: dict[str, Any] = {
        "ok": True,
        "zeit": zeit_iso,
        "handelsmodus": "demo",
        "demo_freigabe": True,
        "echtgeld_gesperrt": True,
        "konto": {
            "konto_id": konto.get("konto_id"),
            "server": konto.get("server"),
            "kontotyp": konto.get("kontotyp"),
            "demo": konto.get("demo"),
            "trade_mode": konto.get("trade_mode"),
            "waehrung": konto.get("waehrung"),
            "equity": equity,
            "margin_free": margin_free,
        },
        "auswahl": [auswahl_status[str(w["symbol"])] for w in gewaehlte],
        "auftraege": auftraege,
        "eroeffnet": eroeffnet,
        "geschlossen": geschlossen,
        "offene_positionen": positionen,
        "stopp": stopp,
        "gruende": [],
        "demo_order": demo_order_bereitschaft(cfg, konto),
    }
    _merken(db, ergebnis)
    return ergebnis


def demo_takt(
    cfg: Config,
    db: Any,
    *,
    mt5: Any | None = None,
    jetzt: datetime | None = None,
) -> dict[str, Any]:
    """Führt einen Demo-Takt aus; ohne gültige Freigabe wird nichts gelesen."""
    zeit_dt = jetzt or datetime.now(timezone.utc)
    if zeit_dt.tzinfo is None:
        zeit_dt = zeit_dt.replace(tzinfo=timezone.utc)
    zeit_dt = zeit_dt.astimezone(timezone.utc).replace(microsecond=0)
    zeit_iso = zeit_dt.isoformat()
    zeit_ts = pd.Timestamp(zeit_dt)
    release = lade_demo_freigabe(cfg)
    if release.get("order_freigabe") is not True:
        status = demo_order_bereitschaft(cfg, None)
        return {
            "ok": True,
            "zeit": zeit_iso,
            "handelsmodus": "aus",
            "demo_freigabe": False,
            "echtgeld_gesperrt": True,
            "konto": None,
            "auswahl": [],
            "auftraege": [],
            "eroeffnet": [],
            "geschlossen": [],
            "offene_positionen": [],
            "gruende": list(status["gruende"]),
            "demo_order": status,
        }
    if mt5 is None:
        try:
            import MetaTrader5 as mt5_modul
        except ImportError:
            return _gesperrt(
                db, cfg, zeit_iso,
                ["MetaTrader5 ist nicht verfügbar; Demo-Handel braucht das Windows-Terminal"],
            )
        mt5 = mt5_modul
    with MT5_SPERRE:
        try:
            initialisiert = bool(mt5.initialize())
        except Exception as exc:  # noqa: BLE001 - Terminalfehler wird gemeldet
            LOGGER.warning("MT5-Initialisierung für Demo-Handel fehlgeschlagen", exc_info=True)
            return _gesperrt(
                db, cfg, zeit_iso,
                [f"MT5-Terminal konnte nicht verbunden werden: {exc}"],
            )
        if not initialisiert:
            return _gesperrt(
                db, cfg, zeit_iso,
                ["MT5-Terminal nicht erreichbar (" + _mt5_fehler(mt5) + ")"],
            )
        try:
            return _takt_intern(cfg, db, mt5, zeit_dt, zeit_ts)
        except Exception as exc:  # noqa: BLE001 - Taktfehler wird protokolliert
            LOGGER.exception("Demo-Takt fehlgeschlagen")
            db.ereignis("fehler", "Demo-Handel", f"Demo-Takt fehlgeschlagen: {exc}")
            return {
                "ok": False,
                "zeit": zeit_iso,
                "handelsmodus": "aus",
                "demo_freigabe": False,
                "echtgeld_gesperrt": True,
                "fehler": f"Demo-Takt fehlgeschlagen: {exc}",
                "gruende": [f"Demo-Takt fehlgeschlagen: {exc}"],
                "auswahl": [],
                "auftraege": [],
                "eroeffnet": [],
                "geschlossen": [],
            }
        finally:
            try:
                mt5.shutdown()
            except Exception:  # noqa: BLE001 - Schliessen ist Aufräumen
                LOGGER.debug("MT5-Verbindung schliessen fehlgeschlagen", exc_info=True)


def demo_takt_und_lernen(
    cfg: Config, db: Any, *, jetzt: datetime | None = None
) -> dict[str, Any]:
    """Demo-Takt für den Dauerbetrieb; nach einem Verkauf Lerndaten aktualisieren.

    Ohne Demo-Freigabe liefert der Takt sofort einen gesperrten Status, ohne
    MT5 zu öffnen. Die Lernschleife läuft nur nach einem tatsächlich
    geschlossenen Demo-Trade und nutzt denselben lesenden MT5-Block wie die
    Pipeline; Fehler werden protokolliert und ändern den Takt nicht.
    """
    ergebnis = demo_takt(cfg, db, jetzt=jetzt)
    if ergebnis.get("geschlossen"):
        try:
            from .company.learning import aktualisiere as lernen_aktualisiere
            from .mt5_konto import hole_mt5_block

            block = hole_mt5_block(cfg, jetzt=jetzt)
            ergebnis["lernen"] = lernen_aktualisiere(
                cfg.db_pfad, mt5_block=block
            )
        except Exception as exc:  # noqa: BLE001 - Lernfehler wird protokolliert
            LOGGER.exception("Lernschleife nach Demo-Verkauf fehlgeschlagen")
            db.ereignis(
                "fehler", "Demo-Handel",
                f"Lernschleife nach Demo-Verkauf fehlgeschlagen: {exc}",
            )
            ergebnis["lernen_fehler"] = str(exc)
    return ergebnis
