#!/usr/bin/env python3
"""Auswertung eines Crawler-Laufs: geholt, verworfen, Listen statt Artikel.

Das Skript liest die gespeicherten Tabellen (``crawler_seiten``,
``crawler_texte``, ``crawler_kanten``, ``crawler_abrufe``) ausschliesslich
lesend und ergänzt nichts. Geholt heisst ``status = 'ok'``; verworfen heisst
``uebersprungen`` (gar nicht abgerufen: fremder Host, ``robots.txt``,
Binärdatei) oder ``fehler`` (Abruf gescheitert). Weiterleitungen und offene
Seiten stehen getrennt.

«Listenseite» ist eine **Näherung aus gespeicherten Daten**, keine Messung der
Absicht einer Seite: mindestens ``--min-verweise`` gespeicherte ausgehende
Verweise (Standard 8) und Ankertext mindestens ``--anker-anteil`` des
Haupttexts (Standard 0,5). Beide Schwellen stehen im Bericht, und die
Einzelzeilen nennen Verweise, Zeichen und Ankeranteil, damit jede Einordnung
prüfbar bleibt. Tiefe und Budget des Crawlers ändert das Skript nicht.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

MIN_VERWEISE = 8
ANKER_ANTEIL = 0.5

STATUS_OK = "ok"
STATUS_FEHLER = "fehler"
STATUS_UEBERSPRUNGEN = "uebersprungen"
STATUS_WEITERLEITUNG = "weiterleitung"
OFFEN = ("wartend", "in_arbeit")

LISTE = "liste"
ARTIKEL = "artikel"
OHNE_TEXT = "ohne_text"

SEITEN_SQL = (
    "SELECT s.id, s.url, s.tiefe, s.status, s.grund, s.zeichenzahl, s.duplikat_von,"
    " LENGTH(t.haupttext) AS text_zeichen, COALESCE(t.gekuerzt, 0) AS gekuerzt,"
    " (SELECT COUNT(*) FROM crawler_kanten k"
    "   WHERE k.lauf_id = s.lauf_id AND k.von_seite_id = s.id) AS verweise,"
    " (SELECT COALESCE(SUM(LENGTH(COALESCE(k.ankertext, ''))), 0) FROM crawler_kanten k"
    "   WHERE k.lauf_id = s.lauf_id AND k.von_seite_id = s.id) AS anker_zeichen"
    " FROM crawler_seiten s LEFT JOIN crawler_texte t ON t.seite_id = s.id"
    " WHERE s.lauf_id = ? ORDER BY s.id"
)


def oeffne(pfad: str | Path) -> sqlite3.Connection:
    """Öffnet die Fakten-Datenbank nur zum Lesen; fehlt sie, bleibt es ein Fehler."""
    ziel = Path(pfad).expanduser().resolve()
    if not ziel.exists():
        raise FileNotFoundError(f"Datenbank nicht gefunden: {ziel}")
    conn = sqlite3.connect(f"{ziel.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _lauf(c: sqlite3.Connection, lauf_id: int | None) -> sqlite3.Row | None:
    if lauf_id is not None:
        return c.execute("SELECT id, status, gestartet_am, beendet_am FROM crawler_laeufe"
                         " WHERE id = ?", (lauf_id,)).fetchone()
    return c.execute("SELECT id, status, gestartet_am, beendet_am FROM crawler_laeufe"
                     " ORDER BY id DESC LIMIT 1").fetchone()


def einordnung(verweise: int, anker_zeichen: int, text_zeichen: int, *,
               min_verweise: int = MIN_VERWEISE,
               anker_anteil: float = ANKER_ANTEIL) -> str:
    """Ordnet eine geholte Seite als Liste, Artikel oder ohne Haupttext ein."""
    if text_zeichen <= 0:
        return OHNE_TEXT
    if verweise >= min_verweise and anker_zeichen / text_zeichen >= anker_anteil:
        return LISTE
    return ARTIKEL


def auswertung(c: sqlite3.Connection, lauf_id: int | None = None, *,
               min_verweise: int = MIN_VERWEISE,
               anker_anteil: float = ANKER_ANTEIL) -> dict[str, Any]:
    """Zählt einen Lauf aus den gespeicherten Zeilen; schreibt nichts."""
    lauf = _lauf(c, lauf_id)
    if lauf is None:
        return {"lauf": None, "schwellen": {"min_verweise": min_verweise,
                                            "anker_anteil": anker_anteil},
                "frontier": 0, "offen": 0, "geholt": 0, "duplikate": 0,
                "verworfen": 0, "uebersprungen": 0, "fehler": 0,
                "weiterleitung": 0, "gruende": [], "abrufe": {},
                "text_seiten": 0, "listen": 0, "artikel": 0, "ohne_text": 0,
                "seiten": []}
    lid = int(lauf["id"])
    zeilen = list(c.execute(SEITEN_SQL, (lid,)))
    status = {str(r["status"]): 0 for r in zeilen}
    for r in zeilen:
        status[str(r["status"])] = status.get(str(r["status"]), 0) + 1

    gruende: dict[str, int] = {}
    for r in zeilen:
        if str(r["status"]) in (STATUS_UEBERSPRUNGEN, STATUS_FEHLER):
            grund = str(r["grund"] or "ohne Grund")
            gruende[grund] = gruende.get(grund, 0) + 1

    seiten: list[dict[str, Any]] = []
    for r in zeilen:
        if str(r["status"]) != STATUS_OK:
            continue
        text_zeichen = int(r["text_zeichen"] or 0)
        verweise = int(r["verweise"] or 0)
        anker = int(r["anker_zeichen"] or 0)
        seiten.append({
            "url": str(r["url"]), "tiefe": int(r["tiefe"]), "verweise": verweise,
            "zeichen": text_zeichen,
            "anker_anteil": round(anker / text_zeichen, 3) if text_zeichen else 0.0,
            "gekuerzt": bool(r["gekuerzt"]),
            "duplikat_von": int(r["duplikat_von"]) if r["duplikat_von"] else None,
            "einordnung": einordnung(verweise, anker, text_zeichen,
                                     min_verweise=min_verweise, anker_anteil=anker_anteil),
        })

    abrufe = {str(r["art"]): int(r["n"]) for r in c.execute(
        "SELECT art, COUNT(*) AS n FROM crawler_abrufe WHERE lauf_id = ? GROUP BY art", (lid,))}

    uebersprungen = status.get(STATUS_UEBERSPRUNGEN, 0)
    fehler = status.get(STATUS_FEHLER, 0)
    return {
        "lauf": {"id": lid, "status": str(lauf["status"]),
                 "gestartet_am": lauf["gestartet_am"], "beendet_am": lauf["beendet_am"]},
        "schwellen": {"min_verweise": min_verweise, "anker_anteil": anker_anteil},
        "frontier": len(zeilen),
        "offen": sum(status.get(name, 0) for name in OFFEN),
        "geholt": status.get(STATUS_OK, 0),
        "duplikate": sum(1 for r in zeilen if r["duplikat_von"]),
        "verworfen": uebersprungen + fehler,
        "uebersprungen": uebersprungen,
        "fehler": fehler,
        "weiterleitung": status.get(STATUS_WEITERLEITUNG, 0),
        "gruende": sorted(gruende.items(), key=lambda paar: (-paar[1], paar[0])),
        "abrufe": abrufe,
        "text_seiten": sum(1 for s in seiten if s["zeichen"] > 0),
        "listen": sum(1 for s in seiten if s["einordnung"] == LISTE),
        "artikel": sum(1 for s in seiten if s["einordnung"] == ARTIKEL),
        "ohne_text": sum(1 for s in seiten if s["einordnung"] == OHNE_TEXT),
        "seiten": seiten,
    }


def formatiere(bericht: dict[str, Any]) -> list[str]:
    """Textbericht in fester Reihenfolge; jede Zahl stammt aus dem Lauf selbst."""
    if bericht["lauf"] is None:
        return ["Kein Crawler-Lauf in dieser Datenbank."]
    lauf = bericht["lauf"]
    schwellen = bericht["schwellen"]
    anteil = round(float(schwellen["anker_anteil"]) * 100)
    zeilen = [
        f"Lauf {lauf['id']} · {lauf['status']} · gestartet {lauf['gestartet_am']}"
        f" · beendet {lauf['beendet_am'] or '—'}",
        f"Frontier: {bericht['frontier']} Seiten · offen {bericht['offen']}",
        f"Geholt und übernommen (ok): {bericht['geholt']}"
        f" · davon Duplikate {bericht['duplikate']}",
        f"Verworfen: {bericht['verworfen']} (nicht abgerufen {bericht['uebersprungen']},"
        f" Abruf gescheitert {bericht['fehler']})",
        f"Weiterleitungen: {bericht['weiterleitung']}",
    ]
    for grund, anzahl in bericht["gruende"]:
        zeilen.append(f"   {anzahl:>4}  {grund}")
    abrufe = ", ".join(f"{art} {anzahl}" for art, anzahl in sorted(bericht["abrufe"].items()))
    zeilen.append(f"HTTP-Abrufe: {sum(bericht['abrufe'].values())}"
                  + (f" ({abrufe})" if abrufe else ""))
    zeilen.append("")
    zeilen.append(f"Haupttext vorhanden: {bericht['text_seiten']} Seiten")
    zeilen.append(f"Listen statt Artikel (Näherung: >= {schwellen['min_verweise']} Verweise,"
                  f" Ankeranteil >= {anteil} %):")
    zeilen.append(f"   Listen {bericht['listen']} · Artikel {bericht['artikel']}"
                  f" · ohne Haupttext {bericht['ohne_text']}")
    for seite in bericht["seiten"]:
        if seite["einordnung"] != LISTE:
            continue
        zeilen.append(f"   Tiefe {seite['tiefe']} · {seite['verweise']} Verweise"
                      f" · {seite['zeichen']} Zeichen"
                      f" · Anker {round(seite['anker_anteil'] * 100)} %"
                      + (" · gekürzt" if seite["gekuerzt"] else "")
                      + f" · {seite['url']}")
    return zeilen


def main(argv: list[str] | None = None) -> int:
    zerleger = argparse.ArgumentParser(
        description="Crawler-Lauf auswerten: geholt, verworfen, Listen statt Artikel.")
    zerleger.add_argument("--db", default="orakel.db", help="Pfad zur Fakten-Datenbank")
    zerleger.add_argument("--lauf", type=int, default=None,
                          help="Lauf-ID (Standard: letzter Lauf)")
    zerleger.add_argument("--min-verweise", type=int, default=MIN_VERWEISE,
                          help=f"ab so vielen Verweisen gilt eine Seite als Liste"
                               f" (Standard {MIN_VERWEISE})")
    zerleger.add_argument("--anker-anteil", type=float, default=ANKER_ANTEIL,
                          help="Ankertext-Anteil am Haupttext ab dem eine Seite als Liste"
                               f" gilt (Standard {ANKER_ANTEIL})")
    zerleger.add_argument("--json", action="store_true", help="Bericht als JSON ausgeben")
    args = zerleger.parse_args(argv)
    try:
        conn = oeffne(args.db)
    except (FileNotFoundError, sqlite3.Error) as fehler:
        print(f"Auswertung nicht möglich: {fehler}", file=sys.stderr)
        return 2
    try:
        bericht = auswertung(conn, args.lauf, min_verweise=args.min_verweise,
                             anker_anteil=args.anker_anteil)
    except sqlite3.Error as fehler:
        print(f"Auswertung nicht möglich: {fehler}"
              " — enthält die Datenbank die Crawler-Tabellen?", file=sys.stderr)
        return 2
    finally:
        conn.close()
    if args.lauf is not None and bericht["lauf"] is None:
        print(f"Lauf {args.lauf} ist in {args.db} nicht vorhanden.", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(bericht, ensure_ascii=False, indent=2))
    else:
        print("\n".join(formatiere(bericht)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
