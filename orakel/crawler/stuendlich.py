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
from .speicher import Speicher
from .url import abrufbar, host_von
from .weiterleitung import weiterleiten

ZUSTAND = "crawler_artikel_bis"
MAX_ARTIKEL_START = 20
ARTIKEL_FENSTER = 500
NORMALE_ENDE = ("fertig", "budget_erreicht")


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
    """Stündlicher Lauf mit festen und neuen Start-URLs, danach Weiterleitung.

    Einen offenen Lauf nach Zeitlimit oder Abbruch setzt er mit seinen
    gespeicherten Einstellungen fort; normale Läufe (``fertig`` oder
    ``budget_erreicht``) werden nicht erneut aufgerollt, sondern ein neuer
    begrenzter Lauf gestartet. Danach werden ältere Läufe gelöscht, sodass
    höchstens ``max_laeufe`` aufbewahrt bleiben.
    """
    einst = aus_config(abschnitt)
    bis = int(db.zustand(ZUSTAND, 0) or 0)
    extra, hoechste = artikel_start_urls(db, einst.host_erlaubt, bis)
    speicher = Speicher(db)
    letzter = speicher.letzter_lauf()
    vorher = speicher.laeufe_anzahl()
    if letzter is not None and letzter["status"] not in NORMALE_ENDE:
        lauf_id = int(letzter["id"])
        lauf_einst = Crawler.einstellungen_des_laufs(db, lauf_id).mit(
            max_laeufe=einst.max_laeufe)
        ergebnis = Crawler(lauf_einst, db, abrufer).fortsetzen(
            lauf_id, start_urls=tuple(extra))
        fortgesetzt = True
        start_urls = len(extra)
    else:
        start = tuple(dict.fromkeys([*einst.start_urls, *extra]))
        ergebnis = Crawler(einst.mit(start_urls=start), db, abrufer).starten()
        fortgesetzt = False
        start_urls = len(start)
    db.zustand_setzen(ZUSTAND, hoechste)
    weiter = weiterleiten(db, ergebnis.lauf_id)
    entfernt = max(0, vorher + (0 if fortgesetzt else 1) - speicher.laeufe_anzahl())
    z = ergebnis.zaehler
    return {"lauf_id": ergebnis.lauf_id, "status": ergebnis.status,
            "start_urls": start_urls, "aus_artikeln": len(extra),
            "fortgesetzt": fortgesetzt, "entfernte_laeufe": entfernt,
            "abgerufen": z.get("abgerufen", 0), "fehler": z.get("fehler", 0),
            "weitergeleitet": weiter["seiten"], "kennungen": weiter["kennungen"]}
