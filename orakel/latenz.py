"""Echte Stufen-Latenzmessung für den Informationsweg.

Gemessen werden vier Stufen mit ihren tatsächlichen Zeitstempeln:

* ``artikel_abruf`` — RSS-Abruf und Parsen je Quelle,
* ``intel_weiterleitung`` — Schreiben einer Weiterleitung an eine Abteilung,
* ``paper_entscheidung`` — Taktbeginn bis Entscheidung (Signal und Risiko),
* ``paper_order`` — Paper-Buchung der Order (Position, Entscheid, Cash).

Die Dauer kommt aus ``time.perf_counter()``; gespeichert werden beginn und
Ende als UTC-Zeitstempel mit Mikrosekunden. Die Messung ist reines Protokoll:
Sie ändert keine Handelsregel, keine Menge und keine Paper-Grenze. Schlägt
das Schreiben der Messung fehl, läuft der Fachpfad unverändert weiter.

Ketten werden nur dort gebildet, wo ein echter Zusammenhang existiert:
Artikel-Abruf bis Intel-Weiterleitung (Artikel-IDs im Weiterleitungsbezug),
Crawler-Seite bis Intel-Weiterleitung (Abrufprotokoll), sowie Paper-Entscheidung
bis Paper-Order (gemeinsame Spur). Zwischen Intel-Weiterleitung und Paper-Takt
gibt es keinen kausalen Pfad; diese Kette wird deshalb ausdrücklich nicht
ausgewiesen und nicht erfunden.
"""
from __future__ import annotations

import json
import logging
import math
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Sequence

from .kern.db import LATENZ_MAX_ZEILEN, Facts

LOGGER = logging.getLogger(__name__)

STUFEN: tuple[tuple[str, str], ...] = (
    ("artikel_abruf", "Artikel-Abruf (RSS, je Quelle)"),
    ("intel_weiterleitung", "Intel-Weiterleitung (Schreiben)"),
    ("paper_entscheidung", "Paper-Entscheidung (ab Taktbeginn)"),
    ("paper_order", "Paper-Order (Buchung)"),
)
STANDARD_FENSTER_STUNDEN = 24
MAX_ZEILEN = LATENZ_MAX_ZEILEN

HINWEIS = (
    "Gemessen werden echte Zeitstempel aus dem laufenden Prozess; der "
    "Endzeitpunkt entsteht direkt am Stufenende. Artikel-Abruf und Paper-Takt "
    "sind derzeit nicht kausal verbunden; eine Kette Artikel bis Paper-Order "
    "wird deshalb nicht ausgewiesen. Die Wartezeit zwischen den Takten "
    "(Minuten) ist nicht Teil der Rechenzeit."
)


def jetzt_utc() -> datetime:
    """Aktueller UTC-Zeitpunkt für Abruf- und Kettenzeitstempel."""
    return datetime.now(timezone.utc)


def dauer_ms(start: float) -> float:
    """Millisekunden seit einem ``time.perf_counter()``-Stand."""
    return max(0.0, (time.perf_counter() - start) * 1000.0)


def abschluss(start: float) -> tuple[float, datetime]:
    """Dauer und UTC-Endzeit direkt am Ende einer Stufe.

    Der Zeitstempel wird vor dem Schreiben der Telemetriezeile erfasst. Damit
    gehören Dauer und Endzeit zur Stufe und nicht zum protokollierenden Insert.
    """
    return dauer_ms(start), jetzt_utc()


def messen(db: Facts, stufe: str, dauer: float, *, bezug: str = "",
           spur: str = "", details: dict[str, Any] | None = None,
           ende: datetime | None = None) -> None:
    """Schreibt eine Messung, ohne den Fachpfad je anzuhalten."""
    try:
        db.latenz_speichern(stufe, dauer, bezug=bezug, spur=spur,
                            details=details, ende=ende)
    except Exception:  # noqa: BLE001 - Telemetrie darf den Betrieb nie stoppen
        LOGGER.warning("Latenzmessung %s nicht gespeichert", stufe, exc_info=True)


def perzentile(werte: Sequence[Any]) -> dict[str, Any]:
    """p50/p95 nach Nearest-Rank über die tatsächlich gemessenen Dauern.

    Ohne Messung bleiben die Werte ``None``; es wird keine Null erfunden.
    """
    sauber: list[float] = []
    for wert in werte:
        try:
            zahl = float(wert)
        except (TypeError, ValueError):
            continue
        if math.isfinite(zahl) and zahl >= 0:
            sauber.append(zahl)
    if not sauber:
        return {"anzahl": 0, "p50_ms": None, "p95_ms": None,
                "min_ms": None, "max_ms": None}
    sauber.sort()

    def rang(anteil: float) -> float:
        stelle = max(1, math.ceil(anteil * len(sauber)))
        return round(sauber[stelle - 1], 3)

    return {
        "anzahl": len(sauber),
        "p50_ms": rang(0.50),
        "p95_ms": rang(0.95),
        "min_ms": round(sauber[0], 3),
        "max_ms": round(sauber[-1], 3),
    }


def _statistik(name: str, titel: str, werte: Sequence[float],
               grundlage: str) -> dict[str, Any]:
    return {"name": name, "titel": titel, "messbar": True,
            **perzentile(werte), "grundlage": grundlage}


def _nicht_messbar(name: str, titel: str, grundlage: str) -> dict[str, Any]:
    return {"name": name, "titel": titel, "messbar": False,
            "anzahl": 0, "p50_ms": None, "p95_ms": None,
            "min_ms": None, "max_ms": None, "grundlage": grundlage}


def _zeit(wert: Any) -> datetime | None:
    if wert is None or str(wert).strip() == "":
        return None
    try:
        zeit = datetime.fromisoformat(str(wert))
    except (TypeError, ValueError):
        return None
    if zeit.tzinfo is None:
        zeit = zeit.replace(tzinfo=timezone.utc)
    return zeit.astimezone(timezone.utc)


def _im_fenster(wert: Any, seit: datetime) -> bool:
    zeit = _zeit(wert)
    return zeit is not None and zeit >= seit


def _kette_abruf_weiterleitung(db: Facts, zeilen: list[dict[str, Any]],
                               seit: datetime) -> dict[str, Any]:
    """RSS: je Artikel einer Weiterleitung, Abrufende bis Weiterleitung."""
    gemessen = {
        str(z["bezug"]): z for z in zeilen
        if z.get("stufe") == "intel_weiterleitung" and z.get("bezug")
    }
    if not gemessen:
        return _statistik(
            "abruf_weiterleitung", "Artikel-Abruf bis Intel-Weiterleitung", [],
            "RSS: je Artikel einer Weiterleitung, Abrufende bis Eintrag")

    paare: list[tuple[str, list[int]]] = []
    alle_ids: set[int] = set()
    try:
        weiterleitungen = db.intel_weiterleitungen(MAX_ZEILEN)
    except Exception:  # noqa: BLE001 - die übrigen Stufen bleiben sichtbar
        LOGGER.warning("RSS-Weiterleitungen nicht lesbar", exc_info=True)
        return _statistik(
            "abruf_weiterleitung", "Artikel-Abruf bis Intel-Weiterleitung", [],
            "RSS: Weiterleitungen nicht lesbar")
    for weiter in weiterleitungen:
        if not _im_fenster(weiter["zeit"], seit):
            continue
        try:
            bezug = json.loads(weiter["bezug"] or "{}")
        except (TypeError, ValueError):
            continue
        rohe_ids = bezug.get("artikel") if isinstance(bezug, dict) else None
        if not isinstance(rohe_ids, list):
            continue
        ids: list[int] = []
        for rohe in rohe_ids:
            try:
                ids.append(int(rohe))
            except (TypeError, ValueError):
                continue
        if ids:
            paare.append((str(weiter["kennung"]), ids))
            alle_ids.update(ids)

    try:
        zeiten = db.artikel_abrufzeiten(alle_ids)
    except Exception:  # noqa: BLE001 - die übrigen Stufen bleiben sichtbar
        LOGGER.warning("RSS-Abrufzeiten nicht lesbar", exc_info=True)
        return _statistik(
            "abruf_weiterleitung", "Artikel-Abruf bis Intel-Weiterleitung", [],
            "RSS: Abrufzeiten nicht lesbar")
    werte: list[float] = []
    for kennung, ids in paare:
        messung = gemessen.get(kennung)
        if messung is None:
            continue
        ende = _zeit(messung.get("ende"))
        if ende is None:
            continue
        for artikel_id in ids:
            abruf = _zeit(zeiten.get(artikel_id))
            if abruf is not None and ende >= abruf:
                werte.append((ende - abruf).total_seconds() * 1000.0)
    grundlage = "RSS: je Artikel einer Weiterleitung, Abrufende bis Eintrag"
    if len(weiterleitungen) >= MAX_ZEILEN:
        grenze_text = f"{MAX_ZEILEN:,}".replace(",", "'")
        grundlage += (f" (auf die neuesten {grenze_text} Weiterleitungen "
                      "begrenzt)")
    return _statistik(
        "abruf_weiterleitung", "Artikel-Abruf bis Intel-Weiterleitung", werte,
        grundlage)


def _kette_crawl_weiterleitung(db: Facts, zeilen: list[dict[str, Any]],
                               seit: datetime) -> dict[str, Any]:
    """Crawler: frühester Seitenabruf je Weiterleitung bis zum Eintrag."""
    gemessen = {
        str(z["bezug"]): z for z in zeilen
        if z.get("stufe") == "intel_weiterleitung" and z.get("bezug")
        and (z.get("details") or {}).get("herkunft") == "crawler"
    }
    if not gemessen:
        return _statistik(
            "crawl_weiterleitung", "Crawler-Seite bis Intel-Weiterleitung", [],
            "Crawler: frühester Seitenabruf einer Weiterleitung bis zum "
            "Eintrag (ohne Commit)")
    try:
        abrufe = db.crawler_weiterleitungs_abrufe(seit.timestamp(), limit=MAX_ZEILEN)
    except Exception:  # noqa: BLE001 - ohne Abrufprotokoll bleibt die Kette leer
        LOGGER.warning("Crawler-Latenzkette nicht lesbar", exc_info=True)
        return _statistik(
            "crawl_weiterleitung", "Crawler-Seite bis Intel-Weiterleitung", [],
            "Crawler: Abrufprotokoll nicht lesbar")

    werte: list[float] = []
    for kennung, messung in gemessen.items():
        abruf = abrufe.get(kennung)
        ende = _zeit(messung.get("ende"))
        if abruf is None or ende is None:
            continue
        dauer = (ende.timestamp() - abruf) * 1000.0
        if dauer >= 0:
            werte.append(dauer)
    return _statistik(
        "crawl_weiterleitung", "Crawler-Seite bis Intel-Weiterleitung", werte,
        "Crawler: frühester Seitenabruf einer Weiterleitung bis zum "
        "Eintrag (ohne Commit)")


def _kette_paper(zeilen: list[dict[str, Any]]) -> dict[str, Any]:
    """Paper: Taktbeginn bis Order aus den Zeitstempeln beider Stufen."""
    entscheidungen = {
        str(z["spur"]): z for z in zeilen
        if z.get("stufe") == "paper_entscheidung" and z.get("spur")
    }
    werte: list[float] = []
    for order in zeilen:
        if order.get("stufe") != "paper_order" or not order.get("spur"):
            continue
        entscheidung = entscheidungen.get(str(order["spur"]))
        if entscheidung is None:
            continue
        beginn = _zeit(entscheidung.get("beginn"))
        ende = _zeit(order.get("ende"))
        if beginn is None or ende is None:
            continue
        dauer = (ende - beginn).total_seconds() * 1000.0
        if dauer >= 0:
            werte.append(dauer)
    return _statistik(
        "paper_entscheidung_order",
        "Paper: Taktbeginn bis Order", werte,
        "Paper: Order-Ende minus Entscheidungsbeginn")


def uebersicht(db: Facts, *, stunden: int = STANDARD_FENSTER_STUNDEN,
               max_zeilen: int = MAX_ZEILEN, mit_ketten: bool = True,
               jetzt_wert: datetime | None = None) -> dict[str, Any]:
    """p50/p95 je Stufe und für die tatsächlich verbundenen Ketten."""
    fenster = max(1, min(int(stunden), 24 * 30))
    jetzt = jetzt_wert or datetime.now(timezone.utc)
    if jetzt.tzinfo is None:
        jetzt = jetzt.replace(tzinfo=timezone.utc)
    jetzt = jetzt.astimezone(timezone.utc)
    seit = jetzt - timedelta(hours=fenster)
    grenze = max(1, min(int(max_zeilen), 100_000))
    seit_text = seit.isoformat(timespec="microseconds")
    zeilen = db.latenzen(seit_text, limit=grenze)
    gesamt = db.latenz_anzahl(seit_text)

    stufen: list[dict[str, Any]] = []
    for stufe, titel in STUFEN:
        werte = [z.get("dauer_ms") for z in zeilen if z.get("stufe") == stufe]
        stufen.append({"stufe": stufe, "titel": titel, **perzentile(werte)})

    ketten = [
        _kette_abruf_weiterleitung(db, zeilen, seit),
        _kette_crawl_weiterleitung(db, zeilen, seit),
        _kette_paper(zeilen),
        _nicht_messbar(
            "artikel_order", "Artikel-Abruf bis Paper-Order",
            "Kein kausaler Pfad: Die Intel-Weiterleitung löst keine "
            "Paper-Entscheidung aus. Eine kombinierte Kette würde eine "
            "Verbindung behaupten, die es nicht gibt."),
    ] if mit_ketten else []

    return {
        "fenster_stunden": fenster,
        "generiert": jetzt.isoformat(timespec="seconds"),
        "messungen": len(zeilen),
        "anzahl_gesamt": gesamt,
        "gekuerzt": gesamt > len(zeilen),
        "max_zeilen": grenze,
        "stufen": stufen,
        "ketten": ketten,
        "hinweis": HINWEIS,
    }
