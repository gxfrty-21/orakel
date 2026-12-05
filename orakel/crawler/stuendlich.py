"""Stündlicher Crawler-Lauf im Dauerbetrieb (Schritt 6, «Tief»).

Der RSS-Spider findet neue Meldungen schnell (alle 15 Minuten). Dieser Lauf
liest danach in die Tiefe: Er startet bei den festen Start-URLs aus
``[crawler]`` und zusätzlich bei den neuen Spider-Artikeln seit dem letzten
Lauf, sofern deren Host auf der Whitelist steht. Danach leitet er Entschiedenes
an die Abteilungen weiter (Schritt 5).

Es gelten alle Grenzen des Crawlers (Whitelist, robots.txt, Abstände, Budgets).
Welche Artikel schon Start-URL waren, steht im Zustand
``crawler_artikel_bis`` (höchste verarbeitete Artikel-ID).
"""
from __future__ import annotations

from typing import Any

from ..kern.db import Facts
from .abruf import Abrufer
from .einstellungen import aus_config
from .lauf import Crawler
from .url import abrufbar, host_von
from .weiterleitung import weiterleiten

ZUSTAND = "crawler_artikel_bis"
MAX_ARTIKEL_START = 20
ARTIKEL_FENSTER = 500


def artikel_start_urls(db: Facts, erlaubt: Any, bis: int,
                       limit: int = MAX_ARTIKEL_START) -> tuple[list[str], int]:
    """Neue Artikel-URLs (ID > ``bis``) auf erlaubten Hosts, älteste zuerst.
    Gibt die URLs und die höchste gesehene Artikel-ID zurück."""
    neu = sorted((r for r in db.artikel(ARTIKEL_FENSTER) if int(r["id"]) > bis),
                 key=lambda r: int(r["id"]))
    hoechste = max([bis, *(int(r["id"]) for r in neu)])
    urls: list[str] = []
    for r in neu:
        ziel = abrufbar(str(r["url"] or ""))
        if ziel and erlaubt(host_von(ziel)) and ziel not in urls:
            urls.append(ziel)
    return urls[-limit:], hoechste


def stuendlicher_lauf(abschnitt: dict[str, Any], db: Facts,
                      abrufer: Abrufer | None = None) -> dict[str, Any]:
    """Ein Crawler-Lauf mit festen und neuen Start-URLs, danach Weiterleitung."""
    einst = aus_config(abschnitt)
    bis = int(db.zustand(ZUSTAND, 0) or 0)
    extra, hoechste = artikel_start_urls(db, einst.host_erlaubt, bis)
    start = tuple(dict.fromkeys([*einst.start_urls, *extra]))
    ergebnis = Crawler(einst.mit(start_urls=start), db, abrufer).starten()
    db.zustand_setzen(ZUSTAND, hoechste)
    weiter = weiterleiten(db, ergebnis.lauf_id)
    z = ergebnis.zaehler
    return {"lauf_id": ergebnis.lauf_id, "status": ergebnis.status,
            "start_urls": len(start), "aus_artikeln": len(extra),
            "abgerufen": z.get("abgerufen", 0), "fehler": z.get("fehler", 0),
            "weitergeleitet": weiter["seiten"], "kennungen": weiter["kennungen"]}
