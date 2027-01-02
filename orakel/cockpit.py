"""Paper-Cockpit für den Trade-Marker in «Strategien».

1. Läuft der Paper-Bot?      (letzter Paper-Takt, Risikostopp)
2. Paper-Kontostand          (letzte Zeile der Tabelle ``konto``)
3. Paper-Gewinn/Verlust      (heute, 7 Tage, 1 Monat, mit Verlauf)
4. Offene Paper-Positionen   (mit letztem Kurs und unrealisiertem Ergebnis)

Dieser Block bleibt reine SQLite-Paper-Buchhaltung für den Trade-Marker.
Die Übersicht liest dagegen echte MT5-Demodaten über ``orakel/mt5_konto.py``
und fällt bei fehlenden MT5-Daten nie auf diese Paper-Werte zurück. Fehlt eine
Grundlage, bleibt der Wert ``None``; es gibt keine Ersatzzahlen.
"""
from __future__ import annotations

import math
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from .config import Config
from .kern.db import Facts
from .kern.paper import PAPER_ZEITRAHMEN, kurs_max_alter_stunden
from .mt5_konto import ERWARTETE_KONTO_ID
from .taktplan import takt_erlaubt

HANDELSZEITZONE = ZoneInfo("Europe/Zurich")
MAX_PUNKTE = 120  # Punkte je Verlaufskurve; reicht für eine kleine Linie.


def _zeit(text: Any) -> datetime | None:
    """ISO-Zeit lesen; Zeiten ohne Zeitzone gelten als UTC."""
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat() if dt else None


def _bot_status(cfg: Config, db: Facts, jetzt: datetime) -> dict[str, Any]:
    paper = cfg.abschnitt("paper") or {}
    takt = max(1, int(paper.get("takt_sekunden", 60)))
    # Drei verpasste Takte (mindestens 3 Minuten) gelten als Stillstand.
    grenze = max(3 * takt, 180)
    letzter = _zeit(db.zustand("paper_letzter_tick"))
    stopp = db.zustand("risiko_stopp")
    alter = int((jetzt - letzter).total_seconds()) if letzter else None
    _, plan = takt_erlaubt(cfg, jetzt)
    plan_zustand = plan.get("zustand")

    if stopp:
        zustand, text = "gestoppt", "Risikostopp: " + str(stopp.get("grund", "Grenze überschritten"))
    elif plan_zustand == "fehler":
        zustand, text = "gestoppt", "Taktplan ungültig: " + str(plan.get("fehler") or "unbekannter Fehler")
    elif plan_zustand == "geplant":
        ab = str(plan.get("aktiv_ab") or "")[:16].replace("T", " ")
        zustand = "geplant"
        text = ("Takt geplant ab " + ab + " (Schweizer Zeit)") if ab else "Takt geplant"
        alter = None
    elif letzter is None:
        zustand, text = "nie", "Der Paper-Takt ist noch nie gelaufen"
    elif alter is not None and alter <= grenze:
        zustand, text = "laeuft", "Paper-Takt aktiv"
    else:
        zustand, text = "steht", "Kein Takt seit mehr als " + str(grenze // 60) + " Minuten"
    return {
        "zustand": zustand,
        "text": text,
        "letzter_takt": _iso(letzter),
        "alter_sekunden": alter,
        "takt_sekunden": takt,
        "geplant_ab": plan.get("aktiv_ab") if plan_zustand == "geplant" else None,
    }


def _kontoverlauf(db: Facts, ab: datetime) -> tuple[list[tuple[datetime, float]], tuple[datetime, float] | None]:
    """Kontozeilen seit ``ab`` (chronologisch) und die letzte Zeile davor.

    Liest rückwärts und hört bei der ersten Zeile vor ``ab`` auf, damit eine
    grosse Tabelle nicht ganz geladen wird.
    """
    zeilen: list[tuple[datetime, float]] = []
    davor: tuple[datetime, float] | None = None
    with db.conn() as c:
        for r in c.execute("SELECT zeit, equity FROM konto ORDER BY zeit DESC, id DESC"):
            dt = _zeit(r["zeit"])
            if dt is None:
                continue
            if dt < ab:
                davor = (dt, float(r["equity"]))
                break
            zeilen.append((dt, float(r["equity"])))
    zeilen.sort(key=lambda p: p[0])
    return zeilen, davor


def _ausduennen(punkte: list[tuple[datetime, float]]) -> list[list[Any]]:
    if len(punkte) > MAX_PUNKTE:
        schritt = (len(punkte) - 1) / (MAX_PUNKTE - 1)
        punkte = [punkte[round(i * schritt)] for i in range(MAX_PUNKTE)]
    return [[_iso(dt), round(wert, 2)] for dt, wert in punkte]


def _zeitraum(name: str, ab: datetime, alle: list[tuple[datetime, float]],
              davor: tuple[datetime, float] | None, equity: float | None,
              start_kapital: float) -> dict[str, Any]:
    seit = [p for p in alle if p[0] >= ab]
    vorher = [p for p in alle if p[0] < ab]
    referenz = vorher[-1] if vorher else davor
    if equity is None or not seit:
        return {"name": name, "betrag": None, "pct": None, "basis": None,
                "seit": _iso(ab), "seit_start": False, "verlauf": []}
    # Kein Kontowert vor dem Zeitraum: Der Bot ist erst darin gestartet.
    seit_start = referenz is None
    basis = start_kapital if referenz is None else referenz[1]
    betrag = equity - basis
    verlauf = ([(seit[0][0], basis)] if seit_start else [(ab, basis)]) + seit
    return {
        "name": name,
        "betrag": round(betrag, 2),
        "pct": round(betrag / basis * 100, 2) if basis else None,
        "basis": round(basis, 2),
        "seit": _iso(seit[0][0] if seit_start else ab),
        "seit_start": seit_start,
        "verlauf": _ausduennen(verlauf),
    }


def _letzter_kurs(db: Facts, symbol: str) -> tuple[float | None, str | None]:
    with db.conn() as c:
        r = c.execute(
            "SELECT ts, close FROM kerzen WHERE symbol=? AND zeitrahmen=? ORDER BY ts DESC LIMIT 1",
            (symbol, PAPER_ZEITRAHMEN),
        ).fetchone()
    return (float(r["close"]), str(r["ts"])) if r else (None, None)


def _positionen(db: Facts, jetzt: datetime, max_alter_stunden: float) -> list[dict[str, Any]]:
    grenze_sekunden = max_alter_stunden * 3600.0
    raus = []
    for p in db.positionen():
        menge, einstieg = float(p["menge"]), float(p["einstieg"])
        kurs, kurs_ts = _letzter_kurs(db, p["symbol"])
        kurs_zeit = _zeit(kurs_ts)
        alter = (jetzt - kurs_zeit).total_seconds() if kurs_zeit is not None else None
        alter_sekunden = int(alter) if alter is not None else None
        # Ein Kurs ohne lesbaren Zeitstempel gilt nicht als frisch. Der alte
        # Kurs bleibt mit Zeitstempel sichtbar, wird aber als veraltet markiert
        # und nicht ins unrealisierte Ergebnis gerechnet. Verglichen wird das
        # ungekürzte Alter, wie im Paper-Takt (paper.py).
        veraltet = bool(
            kurs is not None
            and (alter is None or alter > grenze_sekunden)
        )
        frisch = kurs is not None and not veraltet
        raus.append({
            "symbol": p["symbol"],
            "menge": menge,
            "einstieg": einstieg,
            "stop": float(p["stop"]),
            "strategie": p["strategie"],
            "eroeffnet": p["eroeffnet"],
            "kurs": kurs,
            "kurs_ts": kurs_ts,
            "kurs_alter_sekunden": alter_sekunden,
            "kurs_veraltet": veraltet,
            "wert": round(kurs * menge, 2) if kurs is not None else None,
            "ergebnis": round((kurs - einstieg) * menge, 2) if frisch else None,
            "ergebnis_pct": round((kurs / einstieg - 1) * 100, 2) if frisch and einstieg else None,
        })
    return raus


def cockpit_block(cfg: Config, db: Facts, jetzt: datetime | None = None) -> dict[str, Any]:
    jetzt = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    lokal = jetzt.astimezone(HANDELSZEITZONE)
    tagesbeginn = lokal.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    grenzen = {
        "heute": tagesbeginn,
        "7t": jetzt - timedelta(days=7),
        "1m": jetzt - timedelta(days=30),
    }

    konto = db.letztes_konto()
    equity = float(konto["equity"]) if konto else None
    alle, davor = _kontoverlauf(db, min(grenzen.values()))
    max_alter = kurs_max_alter_stunden(cfg.abschnitt("daten") or {}, PAPER_ZEITRAHMEN)
    positionen = _positionen(db, jetzt, max_alter)
    offen = [p["ergebnis"] for p in positionen if p["ergebnis"] is not None]

    return {
        "stand": _iso(jetzt),
        "bot": _bot_status(cfg, db, jetzt),
        "konto": {
            "equity": round(equity, 2) if equity is not None else None,
            "cash": round(float(konto["cash"]), 2) if konto else None,
            "start_kapital": float(cfg.start_kapital),
            "zeit": konto["zeit"] if konto else None,
        },
        "gewinn": {name: _zeitraum(name, ab, alle, davor, equity, float(cfg.start_kapital))
                  for name, ab in grenzen.items()},
        "positionen": positionen,
        "positionen_ergebnis": round(sum(offen), 2) if offen else None,
    }


def _gewichte(db: Facts) -> list[dict[str, Any]]:
    """Gespeicherte Loop-Gewichte lesend aus SQLite; eine fehlende Tabelle ergibt leer."""
    try:
        with db.conn() as c:
            zeilen = c.execute(
                "SELECT strategie, gewicht, trades, berechnet_at"
                " FROM strategie_gewichte"
                " ORDER BY gewicht DESC, strategie ASC"
            ).fetchall()
    except sqlite3.Error:
        return []
    raus: list[dict[str, Any]] = []
    for r in zeilen:
        try:
            gewicht = float(r["gewicht"])
        except (TypeError, ValueError):
            continue
        if gewicht < 0:
            continue
        raus.append({
            "strategie": str(r["strategie"] or ""),
            "gewicht": round(gewicht, 6),
            "prozent": round(gewicht * 100.0, 2),
            "trades": int(r["trades"] or 0),
            "berechnet_at": str(r["berechnet_at"] or "") or None,
        })
    return raus


def _aktive_strategien(db: Facts) -> list[str]:
    """Strategiennamen der aktiven Auswahl, nur lesend und ohne Doppelungen."""
    try:
        with db.conn() as c:
            zeilen = c.execute("SELECT schluessel FROM auswahl").fetchall()
    except sqlite3.Error:
        return []
    namen = set()
    for r in zeilen:
        name = str(r["schluessel"] or "").split("|", 1)[0].strip()
        if name:
            namen.add(name)
    return sorted(namen)


def _endliche_zahl(wert: Any) -> float | None:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        zahl = float(wert)
    except (TypeError, ValueError):
        return None
    return zahl if math.isfinite(zahl) else None


def _mt5_demo_basis(
    mt5_block: dict[str, Any] | None,
) -> tuple[dict[str, Any], int | None, list[Any]]:
    """Liest Konto und Trades aus demselben MT5-Demo-Block wie ``/api/report``.

    Nur ein gültiger Snapshot mit geprüftem Demo-Konto zählt. Fehlt er, bleibt
    alles leer; Paper-Werte sind kein Ersatz.
    """
    leer = {
        "wert": None, "waehrung": None, "konto_id": None,
        "server": None, "zeit": None,
    }
    if (
        not isinstance(mt5_block, dict)
        or mt5_block.get("ok") is not True
        or mt5_block.get("verfuegbar") is False
    ):
        return leer, None, []
    konto = mt5_block.get("konto")
    pruefung = mt5_block.get("konto_pruefung")
    if (
        not isinstance(konto, dict)
        or konto.get("demo") is not True
        or konto.get("konto_id") != ERWARTETE_KONTO_ID
        or not isinstance(pruefung, dict)
        or pruefung.get("ok") is not True
    ):
        return leer, None, []
    info = {
        "wert": _endliche_zahl(konto.get("balance")),
        "waehrung": str(konto.get("waehrung") or "").strip() or None,
        "konto_id": konto.get("konto_id") if isinstance(konto.get("konto_id"), int) else None,
        "server": str(konto.get("server") or "").strip() or None,
        "zeit": str(mt5_block.get("gelesen") or "").strip() or None,
    }
    if mt5_block.get("trades_fehler"):
        return info, None, []
    roh = mt5_block.get("trades")
    if not isinstance(roh, list):
        return info, None, []
    return info, len(roh), roh


def _demo_verlauf(
    trades: list[Any], balance: float | None,
) -> tuple[list[list[Any]], dict[str, Any]]:
    """Demo-Kontoverlauf aus geschlossenen MT5-Trades und aktuellem Kontostand.

    Ohne Trades oder ohne Kontostand bleibt der Verlauf leer. Die Punkte sind
    aus Kontostand und Trade-Netto abgeleitet; es werden keine Kurse oder
    Zwischenstände erfunden.
    """
    leer = {"betrag": None, "pct": None, "start": None}
    if balance is None or not trades:
        return [], leer
    geordnet: list[tuple[str, float]] = []
    for eintrag in trades:
        if not isinstance(eintrag, dict):
            continue
        netto = _endliche_zahl(eintrag.get("netto"))
        zeit = str(eintrag.get("geschlossen") or "").strip()
        if netto is None or not zeit:
            continue
        geordnet.append((zeit, netto))
    if not geordnet:
        return [], leer
    geordnet.sort(key=lambda p: p[0])
    summe = round(sum(netto for _, netto in geordnet), 2)
    start = round(balance - summe, 2)
    punkte: list[list[Any]] = [[geordnet[0][0], start]]
    lauf = start
    for zeit, netto in geordnet:
        lauf = round(lauf + netto, 2)
        punkte.append([zeit, lauf])
    return punkte, {
        "betrag": summe,
        "pct": round(summe / start * 100.0, 2) if start else None,
        "start": start,
    }


def loop_block(
    cfg: Config,
    db: Facts,
    jetzt: datetime | None = None,
    mt5_block: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Daten der Loop-Karte in Research aus MT5-Demo-Block und SQLite.

    Kontostand, Währung, Konto-Nummer und geschlossene Trades kommen aus
    demselben MT5-Demo-Block wie ``/api/report``; Papier-Werte sind kein
    Ersatz. Die Gewichte kommen aus ``strategie_gewichte``. Der Fortschritt ist
    der Anteil der aktiven Auswahlstrategien mit gespeichertem Loop-Gewicht;
    ohne Auswahl bleibt er ``None``. Fehlt eine Grundlage, bleiben Werte leer
    oder ``None``.
    """
    del cfg, jetzt  # Konfiguration und Uhrzeit erzeugen keine Ersatzzahlen.
    konto_info, trades_anzahl, roh_trades = _mt5_demo_basis(mt5_block)
    verlauf, zeitraum = _demo_verlauf(roh_trades, konto_info["wert"])
    gewichte = _gewichte(db)
    strategien = _aktive_strategien(db)
    gewichtet = [s for s in strategien if any(g["strategie"] == s for g in gewichte)]
    fortschritt = {
        "strategien": len(strategien),
        "mit_gewicht": len(gewichtet),
        "prozent": (
            round(len(gewichtet) / len(strategien) * 100.0, 1) if strategien else None
        ),
    }
    staende = [g["berechnet_at"] for g in gewichte if g.get("berechnet_at")]
    return {
        "konto": konto_info,
        "verlauf": verlauf,
        "zeitraum": zeitraum,
        "gewichte": gewichte,
        "berechnet_at": max(staende) if staende else None,
        "geschlossene_trades": trades_anzahl,
        "fortschritt": fortschritt,
    }
