"""Weiterleitung übernommener Crawler-Seiten an die Abteilungen (Schritt 5).

Weitergeleitet wird nur, was entschieden ist: Seiten, deren Entscheidung
``daten_uebernehmen`` regelbasiert ``uebernehmen`` lautet oder deren Freigabe
ein Mensch mit Ja beantwortet hat. Offene, verworfene und abgelehnte Fälle
bleiben liegen; Inhalts-Duplikate gehen nicht ein zweites Mal hinaus.

Der Weg ist derselbe wie beim RSS-Spider: ein Eintrag in
``intel_weiterleitungen`` (Kennung ``WL-JJJJMMTT-NNNN``, Status ``neu``), den
die Abteilung in ``#/spider`` übernimmt. Je Lauf und Thema entsteht eine
Weiterleitung; ``crawler_weiterleitungen`` hält fest, welche Seite mit welcher
Kennung hinausging, sodass jede Seite höchstens einmal weitergeleitet wird –
auch über Läufe hinweg, solange ihr Text unverändert ist.

Das Thema bestimmt eine offen dokumentierte Stichwortzählung über die Themen
aus ``orakel.intel`` (Titel zählt dreifach). Kein Sprachmodell, keine
Handelsentscheidung.
"""
from __future__ import annotations

import json
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from .. import latenz as latenz_messung
from ..intel import ABTEILUNG, THEMEN
from ..kern.db import Facts, jetzt
from .routing import DATEN_UEBERNEHMEN, UEBERNEHMEN
from .speicher import FREIGABE_JA

ABSENDER = "B:Spider-Crawler"
TITEL_GEWICHT = 3


def thema_bestimmen(titel: str, text: str) -> str:
    """Thema mit den meisten Stichwort-Treffern; bei Gleichstand gilt die
    Reihenfolge in ``THEMEN``, ohne Treffer ``allgemein``."""
    titel, text = titel.lower(), text.lower()
    bestes, beste_zahl = "allgemein", 0
    for thema, woerter in THEMEN.items():
        zahl = sum(TITEL_GEWICHT * titel.count(w) + text.count(w) for w in woerter)
        if zahl > beste_zahl:
            bestes, beste_zahl = thema, zahl
    return bestes


def _kandidaten(c: Any, lauf_id: int) -> list[Any]:
    return list(c.execute(
        "SELECT s.id, s.url, s.host, s.titel, t.haupttext, e.id AS entscheidung_id,"
        " e.ergebnis, e.konfidenz, f.status AS freigabe, f.entschieden_von"
        " FROM crawler_seiten s"
        " JOIN crawler_texte t ON t.seite_id = s.id"
        " JOIN crawler_entscheidungen e ON e.lauf_id = s.lauf_id AND e.gegenstand = ?"
        "  AND e.bezug = s.url_normal"
        " LEFT JOIN crawler_freigaben f ON f.entscheidung_id = e.id"
        " LEFT JOIN crawler_weiterleitungen w ON w.seite_id = s.id"
        " WHERE s.lauf_id = ? AND s.duplikat_von IS NULL AND w.seite_id IS NULL"
        "  AND s.url <> '' AND (e.ergebnis = ? OR f.status = ?)"
        # Über Läufe hinweg: dieselbe Seite mit unverändertem Text geht nicht
        # noch einmal hinaus; geänderter Text schon (Aktualität).
        "  AND NOT EXISTS (SELECT 1 FROM crawler_weiterleitungen w2"
        "   JOIN crawler_seiten s2 ON s2.id = w2.seite_id"
        "   JOIN crawler_texte t2 ON t2.seite_id = s2.id"
        "   WHERE s2.url_normal = s.url_normal AND t2.haupttext = t.haupttext)"
        " ORDER BY s.id",
        (DATEN_UEBERNEHMEN, lauf_id, UEBERNEHMEN, FREIGABE_JA)))


def _grund(zeile: Any) -> str:
    if zeile["freigabe"] == FREIGABE_JA:
        return f"von {zeile['entschieden_von']} freigegeben"
    return f"regelbasiert übernommen (p {float(zeile['konfidenz']):.3f})"


def weiterleiten(db: Facts, lauf_id: int) -> dict[str, Any]:
    """Leitet die noch nicht weitergeleiteten, entschiedenen Seiten eines Laufs
    weiter. Gibt Kennungen und Seitenzahl zurück; ein zweiter Aufruf ohne neue
    Entscheidungen ändert nichts."""
    tag = datetime.now(timezone.utc).astimezone().strftime("%Y%m%d")
    messungen: list[dict[str, Any]] = []
    kennungen: list[str] = []
    seiten = 0
    with db.conn() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM crawler_laeufe WHERE id = ?", (lauf_id,)).fetchone() is None:
            raise ValueError(f"Crawler-Lauf {lauf_id} gibt es nicht")
        gruppen: dict[str, list[Any]] = defaultdict(list)
        for zeile in _kandidaten(c, lauf_id):
            gruppen[thema_bestimmen(zeile["titel"] or "", zeile["haupttext"])].append(zeile)
        zaehler = int(c.execute("SELECT COUNT(*) FROM intel_weiterleitungen WHERE kennung LIKE ?",
                                (f"WL-{tag}-%",)).fetchone()[0])
        zeit = jetzt()
        # Grösste Gruppe zuerst, bei Gleichstand nach Thema: stabile Kennungen.
        for thema, eintraege in sorted(gruppen.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            # Jede Gruppe misst ihre eigene Schreibzeit; der gemeinsame
            # Kandidaten-Scan und die vorherigen Gruppen zählen nicht mit.
            beginn = time.perf_counter()
            abt, name = ABTEILUNG[thema]
            zaehler += 1
            kennung = f"WL-{tag}-{zaehler:04d}"
            bezug = {
                "abteilung": abt, "thema": thema, "symbol": "", "herkunft": "crawler",
                "lauf_id": lauf_id,
                "seiten": [int(z["id"]) for z in eintraege],
                "urls": [z["url"] for z in eintraege],
                "titel": [z["titel"] or "" for z in eintraege],
                "quellen": sorted({z["host"] for z in eintraege}),
                "entscheidungen": [int(z["entscheidung_id"]) for z in eintraege],
            }
            betreff = f"Crawler-Lauf {lauf_id}: {len(eintraege)} Seite(n), Thema {thema}"
            c.execute(
                "INSERT INTO intel_weiterleitungen(kennung, zeit, von, an, betreff, bezug, status)"
                " VALUES (?, ?, ?, ?, ?, ?, 'neu')",
                (kennung, zeit, ABSENDER, name, betreff, json.dumps(bezug, ensure_ascii=False)))
            c.executemany(
                "INSERT INTO crawler_weiterleitungen(seite_id, lauf_id, kennung, abteilung, thema,"
                " grund, erstellt_am) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(int(z["id"]), lauf_id, kennung, name, thema, _grund(z), zeit) for z in eintraege])
            kennungen.append(kennung)
            seiten += len(eintraege)
            dauer, ende = latenz_messung.abschluss(beginn)
            messungen.append({
                "dauer": dauer,
                "ende": ende,
                "bezug": kennung,
                "details": {"herkunft": "crawler", "abteilung": name,
                            "thema": thema, "seiten": len(eintraege),
                            "lauf_id": lauf_id},
            })
    # Erst nach dem Commit schreiben: Eine zweite Verbindung während der
    # offenen Schreibtransaktion würde nur auf das Lock warten.
    for messung in messungen:
        latenz_messung.messen(
            db, "intel_weiterleitung", messung["dauer"],
            bezug=messung["bezug"], details=messung["details"],
            ende=messung["ende"],
        )
    return {"lauf_id": lauf_id, "kennungen": kennungen, "seiten": seiten}
