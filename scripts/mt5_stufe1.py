#!/usr/bin/env python3
"""Stufe 1: MT5-Historie instrumentweise laden, aufbereiten und ablegen.

Der Prozess spricht ausschliesslich lesend mit dem laufenden MT5-Terminal.
Er wartet auf das Zielkonto 5060216872 auf MetaQuotes-Demo, damit bei einem
Kontowechsel nie Daten des falschen Kontos in die Ablage geraten.

Ablauf je Instrument:
  1. H1 (alle Instrumente) bzw. M1 (nur Forex und Indizes) in 50'000er-Blöcken
     laden. Ein Prozess, standardmässig acht Anfragen pro Sekunde.
  2. Aufbereiten: Zeitstempel als UTC, Sonntage und flache Füllkerzen
     entfernen, Duplikate prüfen, Sessionbrüche markieren.
  3. Fingerabdruck nach ``orakel.evidenz.kerzen_fingerabdruck`` berechnen.
  4. Aufbereitete Daten gzip-komprimiert und ein Ergebnis-JSONL behalten.
     Rohdaten werden nie auf die Platte geschrieben.

Die Aufbereitung folgt der Rang-1-Konvention: Die MT5-Zeitstempel werden
unverändert als UTC gespeichert (unabhängig von ``[daten] server_zeitzone``;
Umrechnung in ``scripts/stufe1_umrechnung.py``). Das Skript ändert keine
Handelslogik, Risiko, Schwellen, ``order_freigabe``, DB-Schema oder Konfiguration.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

WURZEL = Path(__file__).resolve().parents[1]
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))

from orakel.evidenz import kerzen_fingerabdruck

ZIEL_LOGIN = 5060216872
ZIEL_SERVER = "MetaQuotes-Demo"
STANDARD_TERMINAL = r"C:\Program Files\MetaTrader 5\terminal64.exe"
TF_SEKUNDEN = {"H1": 3600, "M1": 60}
MAX_KERZEN = {"H1": 400_000, "M1": 10_000_000}
# Das Terminal lehnt 100'000 Kerzen pro Abruf ab; 50'000 ist der sichere Block.
MAX_BLOCK = 50_000
STANDARD_MAX_GB = 6.0
STANDARD_RATE = 8.0


def jetzt() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ts_iso(sekunden: int) -> str:
    return datetime.fromtimestamp(sekunden, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def ts_fingerabdruck(sekunden: int) -> datetime:
    return datetime.fromtimestamp(sekunden, tz=timezone.utc)


def sichere_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_") or "unbenannt"


def schreibe_json(path: Path, wert: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(wert, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


class Protokoll:
    def __init__(self, run_dir: Path) -> None:
        self.run_dir = run_dir
        self.log_path = run_dir / "stufe1.log"
        self.event_path = run_dir / "events.jsonl"
        run_dir.mkdir(parents=True, exist_ok=True)

    def schreibe(self, text: str) -> None:
        zeile = f"{jetzt()} {text}"
        print(zeile, flush=True)
        with self.log_path.open("a", encoding="utf-8") as datei:
            datei.write(zeile + "\n")

    def event(self, art: str, **felder: Any) -> None:
        eintrag = {"zeit": jetzt(), "art": art, **felder}
        with self.event_path.open("a", encoding="utf-8") as datei:
            datei.write(json.dumps(eintrag, ensure_ascii=False) + "\n")


class Tempo:
    """Ein gemeinsamer Token-Bucket für den gesamten Prozess."""

    def __init__(self, rate: float) -> None:
        self.abstand = 1.0 / max(0.1, rate)
        self.naechste = 0.0

    def warte(self) -> None:
        jetzt_mono = time.monotonic()
        if self.naechste > jetzt_mono:
            time.sleep(self.naechste - jetzt_mono)
        self.naechste = max(jetzt_mono, self.naechste) + self.abstand


def letzter_fehler(mt5: Any) -> str:
    try:
        return str(mt5.last_error())
    except Exception:  # noqa: BLE001
        return "ohne Meldung"


def json_sicher(wert: Any) -> Any:
    if wert is None or isinstance(wert, (str, int, float, bool)):
        return wert
    return str(wert)


def konto_dict(konto: Any) -> dict[str, Any]:
    namen = (
        "login", "server", "company", "currency", "leverage", "name",
        "trade_mode", "margin_mode", "balance", "equity", "profit",
    )
    return {name: json_sicher(getattr(konto, name, None)) for name in namen}


def terminal_dict(terminal: Any) -> dict[str, Any]:
    namen = (
        "build", "maxbars", "connected", "path", "data_path",
        "company", "name", "community_account", "trade_allowed",
    )
    return {name: json_sicher(getattr(terminal, name, None)) for name in namen}


def ist_zielkonto(konto: Any) -> bool:
    if konto is None:
        return False
    return (
        int(getattr(konto, "login", -1) or -1) == ZIEL_LOGIN
        and ZIEL_SERVER.lower() in str(getattr(konto, "server", "") or "").lower()
    )


def verbinde(
    mt5: Any, terminal_pfad: str | None, protokoll: Protokoll,
) -> tuple[Any | None, str]:
    kwargs: dict[str, Any] = {"timeout": 120_000}
    if terminal_pfad:
        kwargs["path"] = terminal_pfad
    ok = mt5.initialize(**kwargs)
    if not ok:
        return None, f"initialize fehlgeschlagen: {letzter_fehler(mt5)}"
    konto = mt5.account_info()
    if konto is None:
        fehler = f"account_info leer: {letzter_fehler(mt5)}"
        mt5.shutdown()
        return None, fehler
    if not ist_zielkonto(konto):
        fehler = (
            f"falsches Konto aktiv: {getattr(konto, 'login', '?')} / "
            f"{getattr(konto, 'server', '?')}; erwartet {ZIEL_LOGIN} / {ZIEL_SERVER}"
        )
        mt5.shutdown()
        return None, fehler
    protokoll.event("konto_verbunden", konto=konto_dict(konto))
    return konto, ""


def warte_auf_konto(
    mt5: Any, terminal_pfad: str | None, protokoll: Protokoll,
    progress: dict[str, Any], progress_path: Path, warten: bool,
) -> Any | None:
    versuch = 0
    while True:
        versuch += 1
        konto, fehler = verbinde(mt5, terminal_pfad, protokoll)
        if konto is not None:
            return konto
        progress.update({
            "status": "warte_auf_terminal",
            "aktualisiert_utc": jetzt(),
            "terminal_fehler": fehler,
            "terminal_versuche": versuch,
        })
        schreibe_json(progress_path, progress)
        protokoll.schreibe(
            f"Warte auf {ZIEL_LOGIN}/{ZIEL_SERVER}: {fehler} "
            f"(Versuch {versuch}; keine Daten werden geladen)"
        )
        if not warten:
            return None
        time.sleep(30)


def klasse_von(info: Any) -> str:
    pfad = str(getattr(info, "path", "") or "").strip()
    if pfad:
        oben = re.split(r"[\\/]", pfad)[0].strip()
    else:
        oben = str(getattr(info, "description", "") or "").strip()
    schluessel = oben.lower()
    if "forex" in schluessel or "currency" in schluessel or schluessel == "fx":
        return "Forex"
    if "index" in schluessel or "indizes" in schluessel or "indices" in schluessel:
        return "Indizes"
    if "metal" in schluessel:
        return "Metalle"
    if "etf" in schluessel:
        return "ETF"
    if "stock" in schluessel or "share" in schluessel or "equity" in schluessel:
        return "Aktien"
    if "crypto" in schluessel:
        return "Krypto"
    if "commod" in schluessel or "energy" in schluessel:
        return "Rohstoffe"
    if "bond" in schluessel or "anleihe" in schluessel:
        return "Anleihen"
    return oben or "Unbekannt"


def hole_symbole(mt5: Any, protokoll: Protokoll) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    gesamt = int(mt5.symbols_total() or 0)
    roh = mt5.symbols_get() or []
    protokoll.schreibe(f"Terminal meldet {gesamt} Symbole; symbols_get liefert {len(roh)}")
    symbole: list[dict[str, Any]] = []
    for index, eintrag in enumerate(roh, 1):
        name = str(getattr(eintrag, "name", "") or "").strip()
        if not name:
            continue
        info = mt5.symbol_info(name)
        if info is None:
            symbole.append({
                "name": name, "klasse": "Unbekannt", "pfad": "",
                "trade_mode": None, "volume_min": None, "spread": None,
                "digits": None, "point": None, "description": "",
            })
            continue
        symbole.append({
            "name": name,
            "klasse": klasse_von(info),
            "pfad": str(getattr(info, "path", "") or ""),
            "trade_mode": int(getattr(info, "trade_mode", -1) or -1),
            "volume_min": float(getattr(info, "volume_min", 0.0) or 0.0),
            "volume_step": float(getattr(info, "volume_step", 0.0) or 0.0),
            "spread": int(getattr(info, "spread", 0) or 0),
            "spread_float": bool(getattr(info, "spread_float", False)),
            "digits": int(getattr(info, "digits", 0) or 0),
            "point": float(getattr(info, "point", 0.0) or 0.0),
            "description": str(getattr(info, "description", "") or ""),
            "sichtbar": bool(getattr(info, "visible", False)),
            "select": bool(getattr(info, "select", False)),
        })
        if index % 1000 == 0:
            protokoll.schreibe(f"Symbol-Metadaten gelesen: {index}/{len(roh)}")
    symbole.sort(key=lambda s: (s["klasse"], s["name"].upper()))
    return symbole, {"gesamt": gesamt, "gelesen": len(symbole)}


def zaehle_klassen(symbole: Iterable[dict[str, Any]]) -> dict[str, Any]:
    klassen: dict[str, dict[str, int]] = defaultdict(lambda: {
        "gesamt": 0, "trade_mode_4": 0, "nicht_trade_mode_4": 0,
        "trade_mode_0": 0, "trade_mode_1": 0, "trade_mode_2": 0,
        "trade_mode_3": 0, "ohne_trade_mode": 0,
    })
    modi: Counter[int] = Counter()
    for s in symbole:
        gruppe = klassen[str(s["klasse"])]
        gruppe["gesamt"] += 1
        mode = s.get("trade_mode")
        if mode is None:
            gruppe["ohne_trade_mode"] += 1
            continue
        modi[int(mode)] += 1
        if int(mode) == 4:
            gruppe["trade_mode_4"] += 1
        else:
            gruppe["nicht_trade_mode_4"] += 1
        if int(mode) in (0, 1, 2, 3):
            gruppe[f"trade_mode_{int(mode)}"] += 1
    return {
        "klassen": dict(sorted(klassen.items(), key=lambda x: (-x[1]["gesamt"], x[0]))),
        "trade_mode_gesamt": dict(sorted(modi.items())),
        "symbole_gesamt": sum(g["gesamt"] for g in klassen.values()),
        "symbole_trade_mode_4": sum(g["trade_mode_4"] for g in klassen.values()),
        "symbole_nicht_trade_mode_4": sum(g["nicht_trade_mode_4"] for g in klassen.values()),
    }


def finde_symbol(
    symbole: list[dict[str, Any]], kandidaten: Iterable[str],
    *, klasse: str | None = None, enthaelt: bool = False,
) -> dict[str, Any] | None:
    for kandidat in kandidaten:
        ziel = kandidat.upper()
        for s in symbole:
            if klasse and s["klasse"] != klasse:
                continue
            name = s["name"].upper()
            if (enthaelt and ziel in name) or (not enthaelt and name == ziel):
                return s
    if not enthaelt:
        for kandidat in kandidaten:
            ziel = kandidat.upper()
            for s in symbole:
                if klasse and s["klasse"] != klasse:
                    continue
                if s["name"].upper().startswith(ziel):
                    return s
    return None


def beispiele(symbole: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rollen = [
        ("EURUSD", ("EURUSD",), "Forex", False),
        ("US500/SP500", ("US500", "SP500", "US500.CASH", "SPX500"), "Indizes", False),
        ("XAUUSD", ("XAUUSD",), "Metalle", False),
        ("DAX", ("GER40", "DE40", "DAX40", "GER30", "DE30", "DAX"), "Indizes", True),
        ("Nasdaq", ("NAS100", "US100", "USTEC", "NASDAQ", "NAS"), "Indizes", True),
    ]
    ergebnis: list[dict[str, Any]] = []
    for rolle, kandidaten, klasse, enthaelt in rollen:
        s = finde_symbol(symbole, kandidaten, klasse=klasse, enthaelt=enthaelt)
        if s:
            ergebnis.append(als_beispiel(rolle, s))
    aktien = [
        s for s in symbole
        if s["klasse"] == "Aktien" and s["name"].upper() in
        {"AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOGL"}
    ]
    aktien.sort(key=lambda s: ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "GOOGL"].index(s["name"].upper()))
    for s in aktien[:3]:
        ergebnis.append(als_beispiel("Beispielaktie", s))
    if len(aktien) < 3:
        weitere = [s for s in symbole if s["klasse"] == "Aktien" and s not in aktien]
        for s in weitere[: 3 - len(aktien)]:
            ergebnis.append(als_beispiel("Beispielaktie", s))
    return ergebnis


def als_beispiel(rolle: str, s: dict[str, Any]) -> dict[str, Any]:
    spread = s.get("spread")
    point = s.get("point")
    return {
        "rolle": rolle,
        "symbol": s["name"],
        "klasse": s["klasse"],
        "pfad": s["pfad"],
        "beschreibung": s["description"],
        "handelbar": s.get("trade_mode") == 4,
        "trade_mode": s.get("trade_mode"),
        "mindestlot": s.get("volume_min"),
        "volumenschritt": s.get("volume_step"),
        "spread": spread,
        "spread_float": s.get("spread_float"),
        "point": point,
        "spread_preis": (float(spread) * float(point)) if spread is not None and point else None,
        "digits": s.get("digits"),
        "sichtbar": s.get("sichtbar"),
    }


def aufbereiten(
    symbol: str, zeitrahmen: str, roh: Iterable[tuple[Any, ...]],
) -> tuple[dict[str, Any], list[tuple[Any, ...]]]:
    """Rang-1-Aufbereitung ohne Handelslogik.

    Rohzeile: (time, open, high, low, close, tick_volume, real_volume, spread).
    """
    if zeitrahmen not in TF_SEKUNDEN:
        raise ValueError(f"Unbekannter Zeitrahmen: {zeitrahmen}")
    roh_liste = list(roh)
    gesehen: dict[int, tuple[Any, ...]] = {}
    duplikate = 0
    konflikte = 0
    for zeile in roh_liste:
        ts = int(zeile[0])
        neu = tuple(zeile)
        if ts in gesehen:
            duplikate += 1
            alt = gesehen[ts]
            if tuple(alt[1:6]) != tuple(neu[1:6]):
                konflikte += 1
        gesehen[ts] = neu
    geordnet = [gesehen[ts] for ts in sorted(gesehen)]

    sonntage = 0
    flache = 0
    ungueltig = 0
    sauber: list[tuple[Any, ...]] = []
    for ts, o, h, l, c, tv, rv, sp in geordnet:
        if datetime.fromtimestamp(ts, tz=timezone.utc).weekday() == 6:
            sonntage += 1
            continue
        o, h, l, c, tv, rv, sp = (
            float(o), float(h), float(l), float(c), int(tv), int(rv), int(sp)
        )
        if not all(x > 0 for x in (o, h, l, c)) or h < l:
            ungueltig += 1
            continue
        if l > min(o, c) or h < max(o, c):
            ungueltig += 1
            continue
        if o == h == l == c and tv == 0 and rv == 0:
            flache += 1
            continue
        sauber.append((ts, o, h, l, c, tv, rv, sp))

    zeilen: list[tuple[Any, ...]] = []
    session_brueche = 0
    max_gap = 0
    vorher: int | None = None
    for ts, o, h, l, c, tv, rv, sp in sauber:
        bruch = 0
        if vorher is not None:
            gap = ts - vorher
            max_gap = max(max_gap, gap)
            if gap > TF_SEKUNDEN[zeitrahmen] * 1.5:
                bruch = 1
                session_brueche += 1
        zeilen.append((ts, o, h, l, c, tv, rv, sp, bruch))
        vorher = ts

    fingerabdruck = kerzen_fingerabdruck(
        symbol, zeitrahmen,
        [
            (ts_fingerabdruck(ts), o, h, l, c, tv)
            for ts, o, h, l, c, tv, _rv, _sp, _bruch in zeilen
        ],
    )
    ergebnis = {
        "symbol": symbol,
        "zeitrahmen": zeitrahmen,
        "status": "ok" if zeilen else "leer",
        "roh_kerzen": len(roh_liste),
        "kerzen": len(zeilen),
        "entfernt_sonntag": sonntage,
        "entfernt_flach": flache,
        "entfernt_duplikat": duplikate,
        "duplikat_konflikt": konflikte,
        "entfernt_ungueltig": ungueltig,
        "session_breaks": session_brueche,
        "max_gap_stunden": round(max_gap / 3600.0, 3),
        "von": ts_iso(zeilen[0][0]) if zeilen else "",
        "bis": ts_iso(zeilen[-1][0]) if zeilen else "",
        "jahre": sorted({datetime.fromtimestamp(z[0], tz=timezone.utc).year for z in zeilen}),
        **fingerabdruck,
    }
    return ergebnis, zeilen


def schreibe_csv(path: Path, zeilen: Iterable[tuple[Any, ...]]) -> int:
    """Schreibt die aufbereitete Reihe atomar als gzip-CSV; liefert Bytes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    try:
        with gzip.open(tmp, "wt", encoding="utf-8", newline="") as datei:
            datei.write(
                "ts,open,high,low,close,tick_volume,real_volume,spread,session_break\n"
            )
            for ts, o, h, l, c, tv, rv, sp, bruch in zeilen:
                datei.write(
                    f"{ts_iso(ts)},{repr(o)},{repr(h)},{repr(l)},{repr(c)},"
                    f"{tv},{rv},{sp},{bruch}\n"
                )
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return path.stat().st_size


def belegter_platz(run_dir: Path) -> int:
    gesamt = 0
    for pfad in (run_dir / "prepared").rglob("*.csv.gz"):
        try:
            gesamt += pfad.stat().st_size
        except OSError:
            pass
    return gesamt


def lade_erledigt(results_path: Path, run_dir: Path) -> set[str]:
    erledigt: set[str] = set()
    if not results_path.exists():
        return erledigt
    for zeile in results_path.read_text(encoding="utf-8").splitlines():
        try:
            wert = json.loads(zeile)
        except json.JSONDecodeError:
            continue
        if wert.get("status") not in ("ok", "leer"):
            continue
        if not wert.get("symbol") or not wert.get("zeitrahmen"):
            continue
        if wert["status"] == "leer":
            erledigt.add(f"{wert['symbol']}|{wert['zeitrahmen']}")
            continue
        relativ = wert.get("prepared_datei")
        if not relativ:
            continue
        try:
            if (run_dir / relativ).is_file() and (run_dir / relativ).stat().st_size > 0:
                erledigt.add(f"{wert['symbol']}|{wert['zeitrahmen']}")
        except OSError:
            continue
    return erledigt


def ist_temporaere_stoerung(fehler: str) -> bool:
    text = fehler.lower()
    return any(
        marker in text
        for marker in (
            "429", "too many", "timeout", "timed out", "connection",
            "network", "ipc", "busy", "unavailable", "try again",
        )
    )


def rate_abruf(
    mt5: Any, symbol: str, zeitrahmen: str, start: int, anzahl: int,
    tempo: Tempo, protokoll: Protokoll,
) -> tuple[Any | None, int, str]:
    konstante = getattr(mt5, f"TIMEFRAME_{zeitrahmen}", None)
    if konstante is None:
        return None, 0, f"TIMEFRAME_{zeitrahmen} fehlt"
    letzter = ""
    for versuch in range(4):
        tempo.warte()
        roh = mt5.copy_rates_from_pos(symbol, konstante, start, anzahl)
        if roh is not None:
            return roh, 1, ""
        letzter = letzter_fehler(mt5)
        protokoll.event(
            "abruf_fehler", symbol=symbol, zeitrahmen=zeitrahmen,
            start=start, versuch=versuch + 1, fehler=letzter,
        )
        if not ist_temporaere_stoerung(letzter):
            break
        zeit = [5, 15, 45][versuch] if versuch < 3 else 60
        if "429" in letzter or "too many" in letzter.lower():
            zeit = max(zeit, 60)
        time.sleep(zeit)
    return None, versuch + 1, letzter


def lade_reihe(
    mt5: Any, symbol: str, zeitrahmen: str, tempo: Tempo,
    protokoll: Protokoll, max_bars: int,
) -> tuple[list[tuple[Any, ...]], int, str]:
    """Lädt bis zu ``max_bars`` in 50'000er-Blöcken, neueste zuerst."""
    info = mt5.symbol_info(symbol)
    war_gewaehlt = bool(getattr(info, "select", False)) if info is not None else False
    if not war_gewaehlt and not mt5.symbol_select(symbol, True):
        protokoll.event("symbol_select_fehler", symbol=symbol, fehler=letzter_fehler(mt5))
    terminal = mt5.terminal_info()
    maxbars = int(getattr(terminal, "maxbars", 0) or 0)
    block = min(MAX_BLOCK, maxbars if maxbars > 0 else MAX_BLOCK)
    block = max(1000, block)
    zeilen: list[tuple[Any, ...]] = []
    start = 0
    anfragen = 0
    letzter = ""
    while start < max_bars:
        anzahl = min(block, max_bars - start)
        roh, versuche, fehler = rate_abruf(
            mt5, symbol, zeitrahmen, start, anzahl, tempo, protokoll
        )
        anfragen += versuche
        if roh is None:
            # Ab dem Terminalmaximum (maxbars) liefert der Abruf nichts mehr.
            # Vorhandene Balken behalten, statt den ganzen Datensatz zu verwerfen.
            if zeilen and maxbars > 0 and start >= maxbars:
                protokoll.schreibe(
                    f"{symbol} {zeitrahmen}: Grenze von {maxbars} Balken erreicht; "
                    f"{len(zeilen)} Balken behalten."
                )
                break
            letzter = fehler
            break
        if len(roh) == 0:
            break
        for kerze in roh:
            zeilen.append((
                int(kerze["time"]), float(kerze["open"]), float(kerze["high"]),
                float(kerze["low"]), float(kerze["close"]),
                int(kerze["tick_volume"]), int(kerze["real_volume"]),
                int(kerze["spread"]),
            ))
        start += len(roh)
        if len(roh) < anzahl:
            break
    if not war_gewaehlt:
        mt5.symbol_select(symbol, False)
    return zeilen, anfragen, letzter


def verarbeite_symbol(
    mt5: Any, symbol: dict[str, Any], zeitrahmen: str, run_dir: Path,
    tempo: Tempo, protokoll: Protokoll, max_bars: int, max_bytes: int,
) -> dict[str, Any]:
    name = symbol["name"]
    start_zeit = time.monotonic()
    roh, anfragen, fehler = lade_reihe(
        mt5, name, zeitrahmen, tempo, protokoll, max_bars
    )
    if fehler:
        ergebnis = {
            "symbol": name, "klasse": symbol["klasse"], "pfad": symbol["pfad"],
            "zeitrahmen": zeitrahmen, "status": "fehler", "roh_kerzen": len(roh),
            "kerzen": 0, "fehler": fehler, "requests": anfragen,
            "dauer_s": round(time.monotonic() - start_zeit, 2),
        }
        protokoll.schreibe(f"FEHLER {name} {zeitrahmen}: {fehler}")
        protokoll.event("instrument_fehler", **ergebnis)
        return ergebnis

    ergebnis, zeilen = aufbereiten(name, zeitrahmen, roh)
    ergebnis.update({
        "klasse": symbol["klasse"], "pfad": symbol["pfad"],
        "requests": anfragen, "prepared_bytes": 0, "prepared_datei": "",
    })
    if zeilen:
        relativ = Path("prepared") / zeitrahmen.lower() / sichere_name(symbol["klasse"]) / (
            sichere_name(name) + ".csv.gz"
        )
        ziel = run_dir / relativ
        try:
            groesse = schreibe_csv(ziel, zeilen)
        except OSError as exc:
            ergebnis.update({"status": "schreibfehler", "fehler": str(exc)})
            protokoll.schreibe(f"FEHLER {name} {zeitrahmen}: Schreiben: {exc}")
            return ergebnis
        ergebnis["prepared_bytes"] = groesse
        ergebnis["prepared_datei"] = str(relativ).replace("\\", "/")
        belegt = belegter_platz(run_dir)
        if belegt > max_bytes or shutil.disk_usage(run_dir).free < 1_000_000_000:
            ziel.unlink(missing_ok=True)
            ergebnis.update({
                "status": "disk_limit", "prepared_bytes": 0,
                "prepared_datei": "",
                "fehler": (
                    f"Ablagegrenze erreicht: {belegt / 1e9:.2f} GB "
                    f"(Grenze {max_bytes / 1e9:.2f} GB)"
                ),
            })
            protokoll.schreibe(
                f"ABLAGEGRENZE {belegt / 1e9:.2f} GB; {name} {zeitrahmen} "
                "nicht behalten, Fingerabdruck und Ergebnis bleiben."
            )
    ergebnis["dauer_s"] = round(time.monotonic() - start_zeit, 2)
    protokoll.schreibe(
        f"{zeitrahmen} {name}: {ergebnis.get('kerzen', 0)} Kerzen, "
        f"{ergebnis.get('prepared_bytes', 0)} Bytes, {anfragen} Anfragen, "
        f"Status {ergebnis.get('status')}"
    )
    return ergebnis


def selbsttest() -> int:
    """Prüft Aufbereitung und Fingerabdruck ohne MT5."""
    # Sonntag 06.12.2026, Montag 07.12.2026.
    sonntag = int(datetime(2026, 12, 6, 10, tzinfo=timezone.utc).timestamp())
    montag = int(datetime(2026, 12, 7, 10, tzinfo=timezone.utc).timestamp())
    roh = [
        (sonntag, 1.0, 1.0, 1.0, 1.0, 0, 0, 0),
        (montag, 1.0, 1.1, 0.9, 1.0, 10, 0, 1),
        (montag + 3600, 1.0, 1.0, 1.0, 1.0, 0, 0, 0),  # flache Füllkerze
        (montag, 1.0, 1.2, 0.9, 1.1, 11, 0, 2),          # Duplikat + Konflikt
        (montag + 7200, 1.1, 0.8, 1.2, 1.0, 10, 0, 1),   # ungültig
        (montag + 4 * 3600, 1.1, 1.2, 1.0, 1.1, 10, 0, 1),
    ]
    ergebnis, zeilen = aufbereiten("TEST", "H1", roh)
    fehler: list[str] = []
    if ergebnis["entfernt_sonntag"] != 1:
        fehler.append("Sonntag")
    if ergebnis["entfernt_flach"] != 1:
        fehler.append("flache Kerze")
    if ergebnis["entfernt_duplikat"] != 1 or ergebnis["duplikat_konflikt"] != 1:
        fehler.append("Duplikat")
    if ergebnis["entfernt_ungueltig"] != 1:
        fehler.append("ungültige Kerze")
    if ergebnis["session_breaks"] < 1:
        fehler.append("Sessionbruch")
    if ergebnis["kerzen"] != 2 or len(ergebnis["daten_fingerabdruck"]) != 64:
        fehler.append("Kerzen/Fingerabdruck")
    with tempfile.TemporaryDirectory() as tmp:
        pfad = Path(tmp) / "test.csv.gz"
        groesse = schreibe_csv(pfad, zeilen)
        if groesse <= 0 or not pfad.exists():
            fehler.append("gzip")
    if ist_temporaere_stoerung("(4401, 'History not found')"):
        fehler.append("Retry bei fehlender Historie")
    if not ist_temporaere_stoerung("(429, 'Too many requests')"):
        fehler.append("429 nicht als temporär erkannt")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        results = tmp_path / "results.jsonl"
        results.write_text(json.dumps({
            "symbol": "TEST", "zeitrahmen": "H1", "status": "ok",
            "prepared_datei": "prepared/h1/TEST.csv.gz",
        }) + "\n", encoding="utf-8")
        if "TEST|H1" in lade_erledigt(results, tmp_path):
            fehler.append("Resume ohne Prepared-Datei")
        ziel = tmp_path / "prepared" / "h1" / "TEST.csv.gz"
        ziel.parent.mkdir(parents=True)
        ziel.write_text("x", encoding="utf-8")
        if "TEST|H1" not in lade_erledigt(results, tmp_path):
            fehler.append("Resume mit Prepared-Datei")
    if fehler:
        print("Selbsttest FEHLER: " + ", ".join(fehler))
        return 1
    print(
        "Selbsttest OK: Sonntag, Flachkerze, Duplikat, Ungültig, "
        "Sessionbruch, Retry, Resume, gzip"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", default=str(WURZEL / "daten" / "stufe1"))
    parser.add_argument("--terminal-pfad", default=STANDARD_TERMINAL)
    parser.add_argument("--rate", type=float, default=STANDARD_RATE)
    parser.add_argument("--max-gb", type=float, default=STANDARD_MAX_GB)
    parser.add_argument("--wait-account", action="store_true", default=True)
    parser.add_argument("--no-wait", dest="wait_account", action="store_false")
    parser.add_argument("--nur-symbole", action="store_true",
                        help="Konto und Symbolzahlen ausgeben, nichts laden.")
    parser.add_argument("--status", action="store_true",
                        help="Nur die Fortschrittsdatei ausgeben.")
    parser.add_argument("--selbsttest", action="store_true")
    args = parser.parse_args(argv)

    if args.selbsttest:
        return selbsttest()

    run_dir = Path(args.run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    progress_path = run_dir / "progress.json"
    if args.status:
        if progress_path.exists():
            print(progress_path.read_text(encoding="utf-8"))
            return 0
        print(f"Keine Fortschrittsdatei: {progress_path}")
        return 1

    lock_path = run_dir / "stufe1.lock"
    if lock_path.exists():
        try:
            alte_pid = int(lock_path.read_text(encoding="utf-8").strip())
            os.kill(alte_pid, 0)
            print(f"FEHLER: Prozess {alte_pid} läuft bereits.")
            return 2
        except (ValueError, OSError):
            lock_path.unlink(missing_ok=True)
    lock_path.write_text(str(os.getpid()), encoding="utf-8")

    protokoll = Protokoll(run_dir)
    progress: dict[str, Any] = {
        "status": "start", "phase": "konto", "start_utc": jetzt(),
        "aktualisiert_utc": jetzt(), "run_dir": str(run_dir),
        "log": str(protokoll.log_path), "ziel": {
            "login": ZIEL_LOGIN, "server": ZIEL_SERVER,
        },
        "zaehler": {"h1_fertig": 0, "h1_gesamt": 0, "m1_fertig": 0, "m1_gesamt": 0},
        "bytes": {"prepared": 0, "raw_auf_platte": 0},
    }
    schreibe_json(progress_path, progress)

    try:
        import MetaTrader5 as mt5
    except ImportError as exc:
        protokoll.schreibe(f"FEHLER MetaTrader5 fehlt: {exc}")
        lock_path.unlink(missing_ok=True)
        return 1

    try:
        konto = warte_auf_konto(
            mt5, args.terminal_pfad, protokoll, progress, progress_path,
            args.wait_account,
        )
        if konto is None:
            return 2
        terminal = mt5.terminal_info()
        schreibe_json(run_dir / "account.json", {
            "erfasst_utc": jetzt(), "account": konto_dict(konto),
            "terminal": terminal_dict(terminal),
        })
        protokoll.schreibe(
            f"Konto bestätigt: {konto.login} / {konto.server} / "
            f"{konto.currency} / Hebel {konto.leverage}"
        )

        symbole, symbol_stat = hole_symbole(mt5, protokoll)
        klassen = zaehle_klassen(symbole)
        beispiel_liste = beispiele(symbole)
        schreibe_json(run_dir / "symbols.json", {
            "erfasst_utc": jetzt(), "konto": konto_dict(konto),
            "symbol_stat": symbol_stat, "klassen": klassen,
            "beispiele": beispiel_liste, "symbole": symbole,
        })
        protokoll.schreibe(
            "Klassen: " + ", ".join(
                f"{name}={wert['gesamt']} (mode4={wert['trade_mode_4']})"
                for name, wert in klassen["klassen"].items()
            )
        )
        for beispiel in beispiel_liste:
            protokoll.schreibe(
                f"Beispiel {beispiel['rolle']} {beispiel['symbol']}: "
                f"handelbar={beispiel['handelbar']} "
                f"min={beispiel['mindestlot']} spread={beispiel['spread']}"
            )
        progress.update({
            "status": "laeuft", "phase": "symbole", "konto": konto_dict(konto),
            "symbol_stat": symbol_stat, "klassen": klassen,
            "beispiele": beispiel_liste, "aktualisiert_utc": jetzt(),
        })
        schreibe_json(progress_path, progress)
        if args.nur_symbole:
            protokoll.schreibe("Nur-Symbole beendet; nichts geladen.")
            return 0

        results_path = run_dir / "results.jsonl"
        erledigt = lade_erledigt(results_path, run_dir)
        tempo = Tempo(args.rate)
        max_bytes = int(args.max_gb * 1_000_000_000)
        if belegter_platz(run_dir) > max_bytes:
            protokoll.schreibe("Ablage bereits über der Grenze; nichts geladen.")
            return 2

        h1 = [s for s in symbole if s["name"]]
        m1_klassen = {"Forex", "Indizes"}
        m1 = [s for s in symbole if s["klasse"] in m1_klassen]
        progress["zaehler"]["h1_gesamt"] = len(h1)
        progress["zaehler"]["m1_gesamt"] = len(m1)
        schreibe_json(progress_path, progress)

        def arbeite(queue: list[dict[str, Any]], tf: str, phase: str) -> str:
            zaehler_name = f"{tf.lower()}_fertig"
            for index, symbol in enumerate(queue, 1):
                if progress["status"] == "disk_limit":
                    return "disk"
                konto_jetzt = mt5.account_info()
                if not ist_zielkonto(konto_jetzt):
                    protokoll.schreibe(
                        f"Konto vor {symbol['name']} {tf} nicht bestätigt: "
                        f"{getattr(konto_jetzt, 'login', None)}; halte an."
                    )
                    progress["status"] = "warte_auf_terminal"
                    schreibe_json(progress_path, progress)
                    return "konto"
                progress["phase"] = phase
                progress["zaehler"][zaehler_name] = index
                if f"{symbol['name']}|{tf}" in erledigt:
                    if index % 10 == 0 or index == len(queue):
                        schreibe_json(progress_path, progress)
                    continue
                progress["aktuell"] = {"symbol": symbol["name"], "zeitrahmen": tf}
                schreibe_json(progress_path, progress)
                ergebnis = verarbeite_symbol(
                    mt5, symbol, tf, run_dir, tempo, protokoll,
                    MAX_KERZEN[tf], max_bytes,
                )
                with results_path.open("a", encoding="utf-8") as datei:
                    datei.write(json.dumps(ergebnis, ensure_ascii=False) + "\n")
                if ergebnis.get("status") in ("ok", "leer"):
                    erledigt.add(f"{symbol['name']}|{tf}")
                if ergebnis.get("status") == "disk_limit":
                    progress["status"] = "disk_limit"
                progress["bytes"]["prepared"] = belegter_platz(run_dir)
                progress["aktualisiert_utc"] = jetzt()
                schreibe_json(progress_path, progress)
                if progress["status"] == "disk_limit":
                    return "disk"
            return "ok"

        phase = "h1"
        while phase != "fertig":
            if phase == "h1":
                status = arbeite(h1, "H1", "h1")
            else:
                status = arbeite(m1, "M1", "m1")
            if status == "disk":
                protokoll.schreibe("Stufe 1 wegen Ablagegrenze beendet.")
                return 0
            if status == "konto":
                mt5.shutdown()
                konto = warte_auf_konto(
                    mt5, args.terminal_pfad, protokoll, progress, progress_path,
                    args.wait_account,
                )
                if konto is None:
                    return 2
                progress["status"] = "laeuft"
                schreibe_json(progress_path, progress)
                continue
            if phase == "h1":
                phase = "m1"
            else:
                phase = "fertig"
        progress.update({
            "status": "fertig", "phase": "fertig", "aktuell": None,
            "aktualisiert_utc": jetzt(),
            "bytes": {"prepared": belegter_platz(run_dir), "raw_auf_platte": 0},
        })
        schreibe_json(progress_path, progress)
        protokoll.schreibe(
            f"Stufe 1 fertig: {progress['bytes']['prepared']} Bytes vorbereitet."
        )
        return 0
    except KeyboardInterrupt:
        protokoll.schreibe("Abbruch durch Strg+C.")
        return 130
    finally:
        try:
            mt5.shutdown()
        except Exception as exc:  # noqa: BLE001
            print(f"MT5 shutdown: {exc}", file=sys.stderr)
        lock_path.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
