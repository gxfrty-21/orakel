#!/usr/bin/env python3
"""Legt zwei offene Paper-Positionen für den Trade-Panel-Browser-Test an.

Das Skript arbeitet ausschliesslich auf einer Kopie der Seed-Datenbank. Es
wählt die zwei jüngsten M15-Symbole und setzt je eine Position mit einem
Gewinn- und einem Verlustkurs relativ zum letzten Schlusskurs. Damit prüft
der Browser-Test die echte Kette ``positionen`` -> ``cockpit.positionen`` ->
``/api/report`` -> Tabelle, nicht eine im Browser erfundene Antwort.

Zusätzlich wird der Verlauf auf 134 geschlossene Trades erweitert, damit der
Browser das sichtbare 120er-Fenster prüft. Beim jüngsten geschlossenen Trade
werden ``einstieg`` und ``ausstieg`` geleert; der Verlauf muss diesen Trade dann
am Ende führen und die Zeitachse «ohne Zeit» anzeigen.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from orakel.kern.db import Facts

ZIEL_TRADES = 134


def _juengste_m15(db: Facts) -> list[tuple[str, float, str]]:
    with db.conn() as c:
        zeilen = c.execute(
            """
            SELECT k.symbol, k.close, k.ts
            FROM kerzen k
            JOIN (
                SELECT symbol, MAX(ts) AS ts
                FROM kerzen
                WHERE zeitrahmen = 'M15'
                GROUP BY symbol
            ) j ON j.symbol = k.symbol AND j.ts = k.ts
            WHERE k.zeitrahmen = 'M15'
            ORDER BY k.symbol
            LIMIT 2
            """
        ).fetchall()
    return [(str(z["symbol"]), float(z["close"]), str(z["ts"])) for z in zeilen]


def _strategie(db: Facts) -> str:
    with db.conn() as c:
        zeile = c.execute(
            "SELECT strategie FROM validierungen ORDER BY id LIMIT 1"
        ).fetchone()
    return str(zeile[0]) if zeile and zeile[0] else "donchian"


def _viele_trades(db: Facts) -> None:
    """Ergänzt den Seed deterministisch auf mehr als 120 geschlossene Trades."""
    with db.conn() as c:
        vorhanden = int(c.execute("SELECT COUNT(*) FROM trades").fetchone()[0])
        fehlend = max(0, ZIEL_TRADES - vorhanden)
        if not fehlend:
            return
        zeile = c.execute(
            "SELECT id FROM validierungen ORDER BY id LIMIT 1"
        ).fetchone()
        if zeile is None:
            raise RuntimeError("Keine Validierung für die Seed-Trades vorhanden")
        c.executemany(
            """
            INSERT INTO trades
                (validierung_id, symbol, einstieg, ausstieg, stueck, netto,
                 rendite_pct, grund)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    int(zeile[0]), "EURUSD", "2026-01-01T00:00:00",
                    "2026-01-01T00:00:00", 1.0,
                    50.0 if index % 2 == 0 else -25.0,
                    0.5 if index % 2 == 0 else -0.25, "Seed-Fenster",
                )
                for index in range(fehlend)
            ],
        )


def seed(db_pfad: Path) -> dict[str, object]:
    if db_pfad.name == "orakel.db":
        raise RuntimeError(
            "Ziel ist die Produktionsdatenbank; bitte eine Seed-Kopie verwenden"
        )
    if not db_pfad.exists():
        raise RuntimeError("Ziel-Datenbank existiert nicht")

    db = Facts(db_pfad)
    kurse = _juengste_m15(db)
    if len(kurse) < 2:
        raise RuntimeError(
            f"Mindestens zwei M15-Symbole erwartet, gefunden: {len(kurse)}"
        )
    strategie = _strategie(db)
    with db.conn() as c:
        c.execute("DELETE FROM positionen")

    positionen = []
    for index, (symbol, kurs, _ts) in enumerate(kurse):
        einstieg = round(kurs * (1.004 if index == 0 else 0.996), 8)
        menge = 1000.0 if index == 0 else 2.0
        stop = round(einstieg * 0.985, 8)
        db.position_setzen(
            symbol, menge, einstieg, stop, strategie,
            "2026-11-28T09:15:00+00:00",
        )
        positionen.append({
            "symbol": symbol,
            "menge": menge,
            "einstieg": einstieg,
            "stop": stop,
            "kurs": kurs,
            "ergebnis_pct": round((kurs / einstieg - 1) * 100, 2),
            "ergebnis": round((kurs - einstieg) * menge, 2),
            "strategie": strategie,
        })
    _viele_trades(db)
    with db.conn() as c:
        zeile = c.execute(
            """
            SELECT id FROM trades
            ORDER BY COALESCE(NULLIF(ausstieg, ''), NULLIF(einstieg, '')) DESC,
                     id DESC
            LIMIT 1
            """
        ).fetchone()
        if zeile is None:
            raise RuntimeError("Kein geschlossener Trade für den Ohne-Zeit-Fall vorhanden")
        c.execute(
            "UPDATE trades SET einstieg = NULL, ausstieg = NULL WHERE id = ?",
            (zeile[0],),
        )
    return {"ok": True, "positionen": positionen}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path, help="Ziel-Datenbank (Seed-Kopie)")
    args = parser.parse_args()
    try:
        ergebnis = seed(args.db)
    except RuntimeError as exc:
        print(f"Seed FEHLER: {exc}", file=sys.stderr)
        return 1
    print("Seed OK: " + json.dumps(ergebnis, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())