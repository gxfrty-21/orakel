#!/usr/bin/env python3
"""Legt zwei offene Paper-Positionen für den Trade-Panel-Browser-Test an.

Das Skript arbeitet ausschliesslich auf einer Kopie der Seed-Datenbank. Es
wählt die zwei jüngsten M15-Symbole und setzt je eine Position mit einem
Gewinn- und einem Verlustkurs relativ zum letzten Schlusskurs. Damit prüft
der Browser-Test die echte Kette ``positionen`` -> ``cockpit.positionen`` ->
``/api/report`` -> Tabelle, nicht eine im Browser erfundene Antwort.

Zusätzlich wird der Verlauf auf 134 geschlossene Trades erweitert, damit der
Browser das sichtbare 120er-Fenster prüft. Drei ältere Testtrades für GER40,
AAPL und XAUUSD ersetzen drei EURUSD-Testtrades; die Gesamtzahl bleibt 134,
aber die Bestandsleiste muss die weiteren Kürzel zeigen. Beim jüngsten
geschlossenen Trade werden ``einstieg`` und ``ausstieg`` geleert; der Verlauf
muss diesen Trade dann am Ende führen und die Zeitachse «ohne Zeit» anzeigen.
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


def _weitere_instrumente(db: Facts) -> None:
    """Ersetzt drei junge EURUSD-Testtrades durch ältere andere Kürzel.

    Jedes Testinstrument erhält eine eigene, zu Symbol und Strategie passende
    Validierung im selben Lauf. Die drei Trades liegen zeitlich vor dem
    120er-Fenster; dadurch bleibt die Gesamtzahl 134, und der Browser prüft,
    dass die Bestandsleiste auch Instrumente ausserhalb des Fensters nennt.
    Die Zeilen sind reine Testdaten, keine Marktaussage.
    """
    with db.conn() as c:
        zeile = c.execute(
            "SELECT lauf FROM validierungen ORDER BY id LIMIT 1"
        ).fetchone()
        if zeile is None:
            return
        lauf = str(zeile[0] or "")
        vorhanden = {str(z[0]) for z in c.execute("SELECT DISTINCT symbol FROM trades")}

    passend = {
        "GER40": ("donchian", {"lookback": 20}, "donchian|lookback=20"),
        "AAPL": ("ema_cross", {"fast": 10, "slow": 50},
                 "ema_cross|fast=10,slow=50"),
        "XAUUSD": ("donchian", {"lookback": 40}, "donchian|lookback=40"),
    }
    neu = [symbol for symbol in passend if symbol not in vorhanden]
    for index, symbol in enumerate(neu):
        strategie, parameter, schluessel = passend[symbol]
        db.validierung_speichern(
            symbol, strategie, schluessel, parameter, "abgelehnt",
            "Testvalidierung für die Bestandsleiste (keine Marktaussage)",
            {"out_of_sample": {"profit_factor": 1.0},
             "gruende": ["Testfixture ausserhalb des 120er-Fensters"]},
            [{"einstieg": f"2023-12-{index + 1:02d}T09:00:00",
              "ausstieg": f"2023-12-{index + 1:02d}T10:00:00",
              "stueck": 1.0,
              "netto": 10.0 if index % 2 else -5.0,
              "rendite_pct": 0.1 if index % 2 else -0.05,
              "grund": "Testbestand ausserhalb des Fensters"}],
            lauf=lauf,
        )
    if not neu:
        return
    with db.conn() as c:
        ids = [int(z[0]) for z in c.execute(
            "SELECT id FROM trades WHERE symbol='EURUSD' AND grund='Seed-Fenster' "
            "ORDER BY id DESC LIMIT ?", (len(neu),)
        )]
        c.executemany("DELETE FROM trades WHERE id = ?", [(i,) for i in ids])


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
    _weitere_instrumente(db)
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