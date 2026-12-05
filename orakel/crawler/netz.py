"""Netz-Snapshot eines Crawler-Laufs für die Ansicht ``#/spider`` (FR-8, Spez. §7).

Knoten sind die Seiten eines Laufs (auch die noch wartende Frontier), Kanten
die gespeicherten Verweise zwischen ihnen. Alles kommt aus der Datenbank;
nichts wird ergänzt oder geschätzt. ``nr`` ist die Reihenfolge, in der die
Seiten geholt wurden: Die Live-Ansicht spinnt neue Fäden in dieser
Reihenfolge, und ein Snapshot nach Neuladen ergibt denselben Graphen.
"""
from __future__ import annotations

import json
from typing import Any

from ..kern.db import Facts
from .routing import DATEN_UEBERNEHMEN, regeln_aus_dict
from .speicher import FREIGABE_OFFEN, Speicher

MAX_KNOTEN = 600
MAX_FREIGABEN = 20
MAX_TEXTZEICHEN = 12000


def _lauf_zeile(c: Any, lauf_id: int | None) -> Any:
    if lauf_id is not None:
        return c.execute("SELECT * FROM crawler_laeufe WHERE id = ?", (lauf_id,)).fetchone()
    return c.execute("SELECT * FROM crawler_laeufe ORDER BY id DESC LIMIT 1").fetchone()


def netz_snapshot(db: Facts, lauf_id: int | None = None, *,
                  max_knoten: int = MAX_KNOTEN) -> dict[str, Any]:
    """Knoten, Kanten, Lauf-Zähler und offene Freigaben eines Laufs (Standard: letzter)."""
    with db.conn() as c:
        laeufe = [{"id": int(r["id"]), "status": r["status"], "gestartet_am": r["gestartet_am"]}
                  for r in c.execute("SELECT id, status, gestartet_am FROM crawler_laeufe"
                                     " ORDER BY id DESC LIMIT 10")]
        lauf = _lauf_zeile(c, lauf_id)
        if lauf is None:
            return {"lauf": None, "laeufe": laeufe, "knoten": [], "kanten": [],
                    "gekuerzt": False, "extern": 0, "freigaben": [], "kalibriert": False,
                    "regel_version": None}
        lid = int(lauf["id"])
        konfiguration = json.loads(lauf["konfiguration"] or "{}")
        regeln = konfiguration.get("regeln") or {}
        # Geholte Seiten in Abrufreihenfolge, danach die Frontier nach Priorität.
        zeilen = list(c.execute(
            "SELECT s.id, s.url, s.host, s.tiefe, s.status, s.grund, s.titel, s.sprache,"
            " s.zeichenzahl, s.prioritaet, s.duplikat_von, s.geholt_am, e.ergebnis AS daten,"
            " w.kennung AS weitergeleitet, w.abteilung"
            " FROM crawler_seiten s LEFT JOIN crawler_entscheidungen e"
            " ON e.lauf_id = s.lauf_id AND e.gegenstand = ? AND e.bezug = s.url_normal"
            " LEFT JOIN crawler_weiterleitungen w ON w.seite_id = s.id"
            " WHERE s.lauf_id = ?"
            " ORDER BY s.geholt_am IS NULL, s.geholt_am, s.prioritaet DESC, s.id",
            (DATEN_UEBERNEHMEN, lid)))
        gekuerzt = len(zeilen) > max_knoten
        zeilen = zeilen[:max_knoten]
        knoten: list[dict[str, Any]] = []
        for nr, r in enumerate(zeilen, start=1):
            geholt = r["geholt_am"] is not None
            knoten.append({
                "id": f"s:{r['id']}", "url": r["url"], "host": r["host"],
                "titel": r["titel"], "status": r["status"], "grund": r["grund"],
                "tiefe": int(r["tiefe"]), "prioritaet": round(float(r["prioritaet"] or 0), 4),
                "zeichenzahl": r["zeichenzahl"], "sprache": r["sprache"],
                "duplikat_von": f"s:{r['duplikat_von']}" if r["duplikat_von"] else None,
                "daten": r["daten"], "nr": nr if geholt else None, "geholt_am": r["geholt_am"],
                "weitergeleitet": r["weitergeleitet"], "abteilung": r["abteilung"],
            })
        vorhanden = {k["id"] for k in knoten}
        kanten: list[dict[str, Any]] = []
        gesehen: set[tuple[str, str, str]] = set()
        extern = 0
        for r in c.execute(
                "SELECT k.von_seite_id, k.art, COALESCE(k.nach_seite_id, s.id) AS nach"
                " FROM crawler_kanten k LEFT JOIN crawler_seiten s"
                " ON s.lauf_id = k.lauf_id AND s.url_normal = k.nach_url_norm"
                " WHERE k.lauf_id = ? ORDER BY k.id", (lid,)):
            if r["nach"] is None:
                extern += 1
                continue
            von, nach = f"s:{r['von_seite_id']}", f"s:{r['nach']}"
            if von == nach or von not in vorhanden or nach not in vorhanden:
                continue
            schluessel = (von, nach, str(r["art"]))
            if schluessel in gesehen:
                continue
            gesehen.add(schluessel)
            kanten.append({"von": von, "nach": nach, "art": r["art"]})
        freigaben = [
            {"id": int(r["id"]), "gegenstand": r["gegenstand"], "bezug": r["bezug"],
             "frage": r["frage"], "konfidenz": r["konfidenz"], "begruendung": r["begruendung"]}
            for r in c.execute(
                "SELECT f.id, f.frage, e.gegenstand, e.bezug, e.konfidenz, e.begruendung"
                " FROM crawler_freigaben f JOIN crawler_entscheidungen e"
                " ON e.id = f.entscheidung_id WHERE f.lauf_id = ? AND f.status = ?"
                " ORDER BY f.id LIMIT ?", (lid, FREIGABE_OFFEN, MAX_FREIGABEN))]
    regel = regeln_aus_dict(regeln)
    return {
        "lauf": {"id": lid, "status": lauf["status"], "gestartet_am": lauf["gestartet_am"],
                 "beendet_am": lauf["beendet_am"],
                 # Live gezählt, nicht der beim Start/Ende gespeicherte Stand.
                 "zaehler": Speicher(db).zaehler(lid)},
        "laeufe": laeufe,
        "knoten": knoten,
        "kanten": kanten,
        "gekuerzt": gekuerzt,
        "extern": extern,
        "freigaben": freigaben,
        "kalibriert": regel.kalibriert,
        "regel_version": regel.regel_version,
    }


def _kuerze(text: str, grenze: int) -> str:
    """Schneidet an der letzten Wortgrenze vor ``grenze``; nichts wird ersetzt."""
    if len(text) <= grenze:
        return text
    schnitt = text.rfind(" ", 0, grenze)
    if schnitt < grenze // 2:
        schnitt = grenze
    return text[:schnitt].rstrip()


def textlauf(db: Facts, lauf_id: int | None = None, seite_id: int | None = None, *,
             max_zeichen: int = MAX_TEXTZEICHEN) -> dict[str, Any]:
    """Haupttext einer gecrawlten Seite samt Zitatstellen (Spez. §7, Textlauf).

    Der Text kommt aus ``crawler_texte``, die Zitate aus ``crawler_zitate``.
    ``von``/``bis`` sind Zeichenbereiche im zurueckgegebenen Text und nur fuer
    woertliche Zitate gesetzt; Belege haben keine Stelle im Haupttext. Fehlende
    Daten bleiben leer, es wird nichts ergaenzt.
    """
    with db.conn() as c:
        lauf = _lauf_zeile(c, lauf_id)
        if lauf is None:
            return {"lauf": None, "seite": None, "text": "", "zeichen": 0,
                    "gekuerzt": False, "zitate": [], "seiten": []}
        lid = int(lauf["id"])
        zeilen = list(c.execute(
            "SELECT s.id, s.url, s.titel, s.zeichenzahl, s.status, s.tiefe, s.sprache,"
            " t.haupttext, t.gekuerzt"
            " FROM crawler_seiten s JOIN crawler_texte t ON t.seite_id = s.id"
            " WHERE s.lauf_id = ? ORDER BY s.id", (lid,)))
        seiten = [{"id": int(r["id"]), "url": r["url"], "titel": r["titel"],
                   "zeichenzahl": r["zeichenzahl"]} for r in zeilen]
        zeile = None
        if seite_id is not None:
            zeile = next((r for r in zeilen if int(r["id"]) == seite_id), None)
        elif zeilen:
            zeile = zeilen[0]
        if zeile is None:
            return {"lauf": {"id": lid, "status": lauf["status"]}, "seite": None,
                    "text": "", "zeichen": 0, "gekuerzt": False, "zitate": [],
                    "seiten": seiten}
        text = str(zeile["haupttext"] or "")
        gekuerzt = bool(zeile["gekuerzt"])
        if len(text) > max_zeichen:
            text = _kuerze(text, max_zeichen)
            gekuerzt = True
        zitate = []
        for z in c.execute(
                "SELECT art, text, position, quelle_url FROM crawler_zitate"
                " WHERE lauf_id = ? AND seite_id = ? ORDER BY id", (lid, int(zeile["id"]))):
            art = str(z["art"])
            zitat = str(z["text"] or "")
            stelle = int(z["position"] or 0)
            von = bis = None
            if art == "woertlich" and zitat and 0 <= stelle < len(text):
                von, bis = stelle, min(len(text), stelle + len(zitat))
            zitate.append({"art": art, "text": zitat, "von": von, "bis": bis,
                           "quelle": z["quelle_url"]})
    return {
        "lauf": {"id": lid, "status": lauf["status"]},
        "seite": {"id": int(zeile["id"]), "url": zeile["url"], "titel": zeile["titel"],
                  "status": zeile["status"], "tiefe": int(zeile["tiefe"]),
                  "sprache": zeile["sprache"], "zeichenzahl": zeile["zeichenzahl"]},
        "text": text,
        "zeichen": len(text),
        "gekuerzt": gekuerzt,
        "zitate": zitate,
        "seiten": seiten,
    }
