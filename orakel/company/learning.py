"""Selbstlernschleife für Strategiegewichte.

Die Schleife liest ausschliesslich abgeschlossene Backtest-Trades und
Richter-Ergebnisse. Sie erfindet keine Kennzahlen: fehlen Trades oder
Validierungen, bleibt der Befund leer. Die Gewichte sind eine Momentaufnahme
und wirken nur als Rangfolge unter bereits bestandenen Kandidaten. Richter,
Risikogrenzen und die Paper-Sperre bleiben unverändert.

Formel (nachvollziehbar, ohne LLM):

* Richter-Prior: Bestehensquote, Median-Profit-Faktor und Stichprobengrösse.
* Trade-Score: Trefferquote, Erwartungswert je Trade und Profit-Faktor,
  gedämpft durch die Zahl der Trades.
* Rohwert = 0,15 + 0,55 * Prior + 0,55 * Trade-Score.
* Gewicht = Rohwert / Summe aller Rohwerte.

Damit ist die Summe der Gewichte immer 100 %. Ein einzelner Trade kann die
Rangfolge nicht dominieren; mit wachsender Stichprobe nähert sich das Gewicht
der tatsächlichen Backtest-Leistung.

Eine Strategie ohne gespeichertes Gewicht erhält das mittlere Gewicht aller
Strategien. Ein fester Wert 1,0 wäre kein neutraler Ersatz, weil er jede
gelernte Strategie übertreffen würde.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..kern.db import initialisiere, jetzt

SCHEMA = "company-learning.v1"
MIN_TRADES = 5
# Ein Profit-Faktor ohne Verlusttrades ist rechnerisch unendlich. Für die
# Anzeige wird er auf diesen Wert begrenzt; der Rohwert bleibt endlich.
PF_OHNE_VERLUSTE = 99.0
MAX_TRADE_PUNKTE = 200


@dataclass(frozen=True)
class Trade:
    """Ein abgeschlossener Backtest-Trade mit seinem Strategiebezug."""

    id: int
    strategie: str
    symbol: str
    netto: float
    rendite_pct: float
    zeit: str


@dataclass
class Strategie:
    """Zwischenstand einer Strategie während der Berechnung."""

    name: str
    trades: list[Trade] = field(default_factory=list)
    validierungen: int = 0
    bestanden: int = 0
    pfs: list[float] = field(default_factory=list)
    rohwert: float = 0.01
    kennzahlen: dict[str, Any] = field(default_factory=dict)


def _clamp(wert: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, wert))


def _zahl(wert: Any) -> float | None:
    """Liest eine Zahl aus JSON oder SQLite, ohne bool als Zahl zu behandeln."""
    if isinstance(wert, bool) or wert is None:
        return None
    if isinstance(wert, (int, float)):
        return float(wert)
    try:
        return float(str(wert))
    except (TypeError, ValueError):
        return None


def _median(werte: list[float]) -> float | None:
    if not werte:
        return None
    sortiert = sorted(werte)
    mitte = len(sortiert) // 2
    if len(sortiert) % 2:
        return sortiert[mitte]
    return (sortiert[mitte - 1] + sortiert[mitte]) / 2


def _json(wert: Any) -> dict[str, Any]:
    if isinstance(wert, dict):
        return wert
    try:
        gelesen = json.loads(wert)
    except (TypeError, ValueError):
        return {}
    return gelesen if isinstance(gelesen, dict) else {}


def _profit_factor(bericht: dict[str, Any]) -> float | None:
    """Nimmt den belastbarsten verfügbaren Profit-Faktor aus dem Richterbericht."""
    holdout = bericht.get("holdout")
    if isinstance(holdout, dict):
        kennzahlen = holdout.get("kennzahlen")
        if isinstance(kennzahlen, dict):
            wert = _zahl(kennzahlen.get("profit_factor"))
            if wert is not None:
                return wert
    for schluessel in ("out_of_sample", "gesamt"):
        block = bericht.get(schluessel)
        if isinstance(block, dict):
            wert = _zahl(block.get("profit_factor"))
            if wert is not None:
                return wert
    return None


def _lade(pfad: str | Path) -> tuple[list[sqlite3.Row], list[Trade]]:
    """Liest Validierungen und Trades; fehlende Tabellen ergeben einen Leerstand."""
    try:
        with sqlite3.connect(pfad, timeout=30) as conn:
            conn.row_factory = sqlite3.Row
            validierungen = conn.execute(
                "SELECT strategie, symbol, urteil, bericht FROM validierungen"
            ).fetchall()
            trades = [
                Trade(
                    id=int(zeile["id"]),
                    strategie=str(zeile["strategie"] or "unbekannt"),
                    symbol=str(zeile["symbol"] or ""),
                    netto=float(zeile["netto"] or 0.0),
                    rendite_pct=float(zeile["rendite_pct"] or 0.0),
                    zeit=str(zeile["zeit"] or ""),
                )
                for zeile in conn.execute(
                    """
                    SELECT t.id,
                           COALESCE(v.strategie, 'unbekannt') AS strategie,
                           t.symbol,
                           t.netto,
                           t.rendite_pct,
                           COALESCE(NULLIF(t.ausstieg, ''), NULLIF(t.einstieg, ''), '') AS zeit
                    FROM trades t
                    LEFT JOIN validierungen v ON v.id = t.validierung_id
                    ORDER BY
                        CASE WHEN COALESCE(NULLIF(t.ausstieg, ''), NULLIF(t.einstieg, '')) IS NULL
                             THEN 1 ELSE 0 END,
                        COALESCE(NULLIF(t.ausstieg, ''), NULLIF(t.einstieg, '')) ASC,
                        t.id ASC
                    """
                ).fetchall()
            ]
    except sqlite3.OperationalError:
        return [], []
    return list(validierungen), trades


HUD_PNL_SCHEMA = "hud-pnl.v2"


class HudPnlFehler(ValueError):
    """Die HUD-P&L-Auswertung kann die Datenbank nicht lesend öffnen."""


def _netto_wert(wert: Any) -> float:
    if wert is None:
        return 0.0
    try:
        return float(wert)
    except (TypeError, ValueError):
        return 0.0


def _trades_signatur(trades: list[sqlite3.Row]) -> tuple[str, ...]:
    """Inhalt einer Trade-Liste; Reihenfolge und Werte zählen wie beim Seed."""
    return tuple(
        repr((
            zeile["einstieg"], zeile["ausstieg"], zeile["stueck"],
            zeile["netto"], zeile["rendite_pct"], zeile["grund"],
        ))
        for zeile in trades
    )


HUD_SCHEMA = "company-hud-pnl.v1"
HUD_BASIS = "letzter_abgeschlossener_lauf"


def _leerer_hud(status: str, lauf: str | None = None) -> dict[str, Any]:
    """Leerer HUD-Befund ohne erfundene Trades oder P&L."""
    if status == "unvollstaendig":
        hinweis = (
            "Der letzte Lauf ist als abgeschlossen markiert, hat aber keine "
            "passenden Validierungen. Die HUD-P&L bleibt leer."
        )
    elif status == "kein_abschluss":
        hinweis = (
            "Kein abgeschlossener Lauf in `letzter_lauf_id`. Die HUD-P&L "
            "bleibt leer; die Gesamtsumme aller Trades wird nicht ersatzweise gezeigt."
        )
    else:
        hinweis = (
            "HUD-P&L aus dem letzten abgeschlossenen Lauf; inhaltsgleiche "
            "Validierungen zählen einmal. Nicht die Paper-Konto-Equity."
        )
    return {
        "schema": HUD_SCHEMA,
        "basis": HUD_BASIS,
        "status": status,
        "lauf": lauf,
        "trades": 0,
        "netto_summe": 0.0,
        "validierungen": 0,
        "dedupliziert": 0,
        "nicht_im_hud": 0,
        "validierung_ids": [],
        "hinweis": hinweis,
    }


def _zustand_lauf(conn: sqlite3.Connection) -> str | None:
    """Liest den Abschlussmarker defensiv; ohne Zustand gibt es keinen Lauf."""
    try:
        zeile = conn.execute(
            "SELECT wert FROM zustand WHERE schluessel='letzter_lauf_id'"
        ).fetchone()
    except sqlite3.Error:
        return None
    if zeile is None:
        return None
    wert = zeile["wert"] if isinstance(zeile, sqlite3.Row) else zeile[0]
    try:
        wert = json.loads(wert)
    except (TypeError, ValueError):
        pass
    if not isinstance(wert, str):
        return None
    wert = wert.strip()
    return wert or None


def _hud_aus_zeilen(
    validierungen: list[sqlite3.Row],
    trades: list[sqlite3.Row],
    abschluss: str | None,
) -> dict[str, Any]:
    """Bildet die HUD-P&L aus einem abgeschlossenen, deduplizierten Lauf.

    Der Lauf wird über den Abschlussmarker ``letzter_lauf_id`` gewählt, nicht
    über ``MAX(lauf)``. Nur Validierungen mit genau diesem Lauf zählen.
    Innerhalb des Laufs bleibt je Symbol/Strategie/Schlüssel/Urteil und
    Trade-Liste die jüngste Zeile erhalten; ältere Kopien zählen nicht mit.
    """
    if not abschluss:
        return _leerer_hud("kein_abschluss")
    ausgewaehlt = [
        zeile for zeile in validierungen
        if str(zeile["lauf"] or "") == abschluss
    ]
    if not ausgewaehlt:
        return _leerer_hud("unvollstaendig", abschluss)

    pro_validierung: dict[int, list[sqlite3.Row]] = {}
    for trade in trades:
        vid = trade["validierung_id"]
        if vid is not None:
            pro_validierung.setdefault(int(vid), []).append(trade)

    signaturen: dict[tuple[Any, ...], int] = {}
    for zeile in ausgewaehlt:
        vid = int(zeile["id"])
        signatur = (
            zeile["symbol"],
            zeile["strategie"],
            zeile["schluessel"],
            zeile["urteil"],
            _trades_signatur(pro_validierung.get(vid, [])),
        )
        signaturen[signatur] = max(signaturen.get(signatur, 0), vid)
    behalten = set(signaturen.values())
    eigene_trades = [
        trade for trade in trades
        if trade["validierung_id"] is not None
        and int(trade["validierung_id"]) in behalten
    ]
    netto = round(sum(_netto_wert(t["netto"]) for t in eigene_trades), 2)
    return {
        "schema": HUD_SCHEMA,
        "basis": HUD_BASIS,
        "status": "abgeschlossen",
        "lauf": abschluss,
        "trades": len(eigene_trades),
        "netto_summe": netto,
        "validierungen": len(behalten),
        "dedupliziert": len(ausgewaehlt) - len(behalten),
        "nicht_im_hud": len(trades) - len(eigene_trades),
        "validierung_ids": sorted(behalten),
        "hinweis": (
            "HUD-P&L aus dem letzten abgeschlossenen Lauf; inhaltsgleiche "
            "Validierungen zählen einmal. Nicht die Paper-Konto-Equity."
        ),
    }


def hud_pnl(pfad: str | Path) -> dict[str, Any]:
    """Liest die HUD-P&L-Basis ausschliesslich lesend."""
    datei = Path(pfad)
    if not datei.is_file():
        raise HudPnlFehler(f"Datenbank nicht gefunden: {datei}")
    conn = None
    try:
        conn = sqlite3.connect(f"{datei.resolve().as_uri()}?mode=ro", uri=True, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only=ON")
        tabellen = {
            str(zeile["name"])
            for zeile in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        fehlend = [name for name in ("validierungen", "trades") if name not in tabellen]
        if fehlend:
            raise HudPnlFehler(
                "Datenbank ohne " + ", ".join(fehlend) + ": keine HUD-P&L-Auswertung möglich."
            )
        validierungen = list(conn.execute(
            "SELECT id, lauf, symbol, strategie, schluessel, urteil"
            " FROM validierungen ORDER BY id"
        ))
        trades = list(conn.execute(
            "SELECT id, validierung_id, symbol, einstieg, ausstieg, stueck, netto,"
            " rendite_pct, grund FROM trades ORDER BY id"
        ))
        abschluss = _zustand_lauf(conn)
    except sqlite3.Error as exc:
        raise HudPnlFehler(f"Datenbank nicht lesbar: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()
    return _hud_aus_zeilen(validierungen, trades, abschluss)


def validierungs_pnl(pfad: str | Path) -> dict[str, Any]:
    """Liest HUD- und Gesamt-P&L ausschliesslich lesend aus SQLite.

    Die HUD-P&L in ``/api/company/learning`` stammt aus dem letzten
    abgeschlossenen Lauf (``letzter_lauf_id``) und ist innerhalb dieses Laufs
    dedupliziert. Die Auswertung zeigt zusätzlich die Gesamtsumme aller Trades
    als getrennten Diagnosewert und markiert alte, doppelte und verwaiste
    Zeilen. Die Datenbank wird mit ``mode=ro`` und ``query_only`` geöffnet; es
    werden keine Migrationen angewendet und keine Zeilen verändert.
    """
    datei = Path(pfad)
    if not datei.is_file():
        raise HudPnlFehler(f"Datenbank nicht gefunden: {datei}")
    conn = None
    try:
        conn = sqlite3.connect(f"{datei.resolve().as_uri()}?mode=ro", uri=True, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA query_only=ON")
    except sqlite3.Error as exc:
        raise HudPnlFehler(f"Datenbank nicht lesbar: {exc}") from exc
    try:
        tabellen = {
            str(zeile["name"])
            for zeile in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        fehlend = [name for name in ("validierungen", "trades") if name not in tabellen]
        if fehlend:
            raise HudPnlFehler(
                "Datenbank ohne " + ", ".join(fehlend) + ": keine HUD-P&L-Auswertung möglich."
            )
        validierungen = list(conn.execute(
            "SELECT id, erstellt, lauf, symbol, strategie, schluessel, urteil"
            " FROM validierungen ORDER BY id"
        ))
        trades = list(conn.execute(
            "SELECT id, validierung_id, symbol, einstieg, ausstieg, stueck, netto,"
            " rendite_pct, grund FROM trades ORDER BY id"
        ))
        abschluss = _zustand_lauf(conn)
    except sqlite3.Error as exc:
        raise HudPnlFehler(f"Datenbank nicht lesbar: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()

    ids = {int(zeile["id"]) for zeile in validierungen}
    pro_validierung: dict[int, list[sqlite3.Row]] = {vid: [] for vid in ids}
    verwaiste_trades: list[sqlite3.Row] = []
    for trade in trades:
        vid = trade["validierung_id"]
        if vid is None or int(vid) not in ids:
            verwaiste_trades.append(trade)
        else:
            pro_validierung[int(vid)].append(trade)

    letzte_je_schluessel: dict[tuple[str, str, str], int] = {}
    for zeile in validierungen:
        schluessel = (str(zeile["symbol"]), str(zeile["strategie"]), str(zeile["schluessel"]))
        letzte_je_schluessel[schluessel] = max(
            letzte_je_schluessel.get(schluessel, 0), int(zeile["id"])
        )

    signaturen: dict[tuple[Any, ...], list[int]] = {}
    for zeile in validierungen:
        vid = int(zeile["id"])
        signatur = (
            zeile["symbol"],
            zeile["strategie"],
            zeile["schluessel"],
            zeile["urteil"],
            _trades_signatur(pro_validierung[vid]),
        )
        signaturen.setdefault(signatur, []).append(vid)

    hud = _hud_aus_zeilen(validierungen, trades, abschluss)
    hud_ids = set(hud.get("validierung_ids") or [])

    zeilen: list[dict[str, Any]] = []
    for zeile in validierungen:
        vid = int(zeile["id"])
        eigene_trades = pro_validierung[vid]
        schluessel = (str(zeile["symbol"]), str(zeile["strategie"]), str(zeile["schluessel"]))
        signatur = (
            zeile["symbol"],
            zeile["strategie"],
            zeile["schluessel"],
            zeile["urteil"],
            _trades_signatur(eigene_trades),
        )
        flags: list[str] = []
        if vid < letzte_je_schluessel[schluessel]:
            flags.append("alt")
        if len(signaturen[signatur]) > 1:
            flags.append("doppelt")
        netto = round(sum(_netto_wert(t["netto"]) for t in eigene_trades), 2)
        zeilen.append({
            "id": vid,
            "lauf": str(zeile["lauf"] or ""),
            "erstellt": str(zeile["erstellt"] or ""),
            "symbol": str(zeile["symbol"] or ""),
            "strategie": str(zeile["strategie"] or ""),
            "schluessel": str(zeile["schluessel"] or ""),
            "urteil": str(zeile["urteil"] or ""),
            "trades": len(eigene_trades),
            "netto_summe": netto,
            "im_hud": vid in hud_ids and bool(eigene_trades),
            "flags": flags,
        })

    verwaist_netto = round(sum(_netto_wert(t["netto"]) for t in verwaiste_trades), 2)
    if verwaiste_trades:
        zeilen.append({
            "id": None,
            "lauf": "",
            "erstellt": "",
            "symbol": "",
            "strategie": "unbekannt",
            "schluessel": "",
            "urteil": "",
            "trades": len(verwaiste_trades),
            "netto_summe": verwaist_netto,
            "im_hud": False,
            "flags": ["verwaist"],
            "trade_ids": [int(t["id"]) for t in verwaiste_trades],
        })

    gesamt_trades = len(trades)
    gesamt_netto = round(sum(_netto_wert(t["netto"]) for t in trades), 2)
    zeilen_trades = sum(int(zeile["trades"]) for zeile in zeilen)
    zeilen_netto = round(sum(float(zeile["netto_summe"]) for zeile in zeilen), 2)
    hud_zeilen = [zeile for zeile in zeilen if zeile["im_hud"]]
    hud_zeilen_trades = sum(int(zeile["trades"]) for zeile in hud_zeilen)
    hud_zeilen_netto = round(sum(float(zeile["netto_summe"]) for zeile in hud_zeilen), 2)

    def flaggen_summe(flag: str) -> dict[str, Any]:
        betroffen = [zeile for zeile in zeilen if flag in zeile["flags"]]
        return {
            "zeilen": len(betroffen),
            "trades": sum(int(zeile["trades"]) for zeile in betroffen),
            "netto_summe": round(sum(float(zeile["netto_summe"]) for zeile in betroffen), 2),
        }

    doppelte_gruppen = [
        {
            "ids": sorted(ids_),
            "trades": sum(int(zeile["trades"]) for zeile in zeilen if zeile["id"] in ids_),
            "netto_summe": round(sum(float(zeile["netto_summe"]) for zeile in zeilen
                                     if zeile["id"] in ids_), 2),
        }
        for ids_ in signaturen.values()
        if len(ids_) > 1
    ]
    ohne_trades = [
        zeile for zeile in zeilen
        if zeile["id"] is not None and int(zeile["trades"]) == 0
    ]

    return {
        "schema": HUD_PNL_SCHEMA,
        "db": str(datei),
        "data_state": "live" if trades else "empty",
        "generated_at": jetzt(),
        "hud": hud,
        "gesamt": {"trades": gesamt_trades, "netto_summe": gesamt_netto},
        "validierungen": len(validierungen),
        "mit_trades": sum(1 for zeile in zeilen
                          if zeile["id"] is not None and int(zeile["trades"]) > 0),
        "ohne_trades": len(ohne_trades),
        "ohne_trades_ids": [int(zeile["id"]) for zeile in ohne_trades],
        "laeufe": sorted({str(zeile["lauf"]) for zeile in validierungen if str(zeile["lauf"])}),
        "zeilen": zeilen,
        "verwaist": {
            "trades": len(verwaiste_trades),
            "netto_summe": verwaist_netto,
            "trade_ids": [int(t["id"]) for t in verwaiste_trades],
        },
        "doppelte_gruppen": doppelte_gruppen,
        "flaggen": {flag: flaggen_summe(flag) for flag in ("alt", "doppelt", "verwaist")},
        "abgleich": {
            "trades": zeilen_trades,
            "netto_summe": zeilen_netto,
            "stimmt": zeilen_trades == gesamt_trades and zeilen_netto == gesamt_netto,
        },
        "hud_abgleich": {
            "trades": hud_zeilen_trades,
            "netto_summe": hud_zeilen_netto,
            "stimmt": (
                hud_zeilen_trades == int(hud["trades"])
                and hud_zeilen_netto == float(hud["netto_summe"])
            ),
        },
        "hinweis": (
            "Die HUD-P&L zeigt den letzten abgeschlossenen, deduplizierten "
            "Lauf. Die Gesamtsumme aller Trades steht unter `gesamt`; die "
            "Flaggen ändern keine Summe."
        ),
    }


def _leerstand(hud: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "ok": True,
        "schema": SCHEMA,
        "data_state": "empty",
        "generated_at": jetzt(),
        "hud": hud if hud is not None else _leerer_hud("kein_abschluss"),
        "quellen": {
            "trades": 0,
            "validierungen": 0,
            "strategien": 0,
            "gewinn_trades": 0,
            "verlust_trades": 0,
            "netto_summe": 0.0,
        },
        "strategien": [],
        "heatmap": {
            "art": "trefferquote",
            "basis": "geschlossene Backtest-Trades",
            "symbole": [],
            "werte": [],
            "hinweis": "Keine Trefferquoten: Es gibt noch keine geschlossenen Trades.",
        },
        "verlauf": [],
        "loop": [
            {"schritt": "Beobachten", "status": "leer",
             "detail": "Keine geschlossenen Backtest-Trades"},
            {"schritt": "Auswerten", "status": "leer",
             "detail": "Keine Richter-Ergebnisse"},
            {"schritt": "Gewichten", "status": "leer",
             "detail": "Noch keine Gewichte"},
            {"schritt": "Anwenden", "status": "leer",
             "detail": "Wartet auf echte Daten"},
        ],
        "hinweis": (
            "Noch keine geschlossenen Backtest-Trades und keine Richter-Ergebnisse. "
            "Die Schleife wartet auf echte Daten."
        ),
    }


def berechne(pfad: str | Path) -> dict[str, Any]:
    """Berechnet die aktuelle Gewichtung, ohne etwas zu speichern."""
    validierungen, trades = _lade(pfad)
    if not validierungen and not trades:
        try:
            hud = hud_pnl(pfad)
        except HudPnlFehler:
            hud = None
        return _leerstand(hud)

    try:
        hud = hud_pnl(pfad)
    except HudPnlFehler:
        hud = _leerer_hud("kein_abschluss")

    strategien: dict[str, Strategie] = {}

    def eintrag(name: str) -> Strategie:
        if name not in strategien:
            strategien[name] = Strategie(name=name)
        return strategien[name]

    for zeile in validierungen:
        name = str(zeile["strategie"] or "unbekannt")
        s = eintrag(name)
        s.validierungen += 1
        if str(zeile["urteil"] or "") == "bestanden":
            s.bestanden += 1
        pf = _profit_factor(_json(zeile["bericht"]))
        if pf is not None:
            s.pfs.append(pf)

    for trade in trades:
        eintrag(trade.strategie).trades.append(trade)

    for s in strategien.values():
        n = len(s.trades)
        gewinne = [t.netto for t in s.trades if t.netto > 0]
        verluste = [-t.netto for t in s.trades if t.netto < 0]
        win_rate = len(gewinne) / n if n else None
        expectancy = (sum(t.rendite_pct for t in s.trades) / n) if n else None
        if verluste:
            trade_pf = sum(gewinne) / sum(verluste)
        elif gewinne:
            trade_pf = PF_OHNE_VERLUSTE
        else:
            trade_pf = None

        kumuliert = 0.0
        peak = 0.0
        drawdown = 0.0
        for t in s.trades:
            kumuliert += t.netto
            peak = max(peak, kumuliert)
            if peak > 0:
                drawdown = max(drawdown, (peak - kumuliert) / peak * 100.0)

        passquote = s.bestanden / s.validierungen if s.validierungen else 0.0
        pf_median = _median(s.pfs) or 0.0
        prior = 0.0
        if s.validierungen:
            prior = (
                0.55 * passquote
                + 0.25 * _clamp(pf_median / 3.0)
                + 0.20 * _clamp(s.validierungen / 10.0)
            )

        trade_score = 0.0
        if n:
            trade_score = (
                0.45 * _clamp(win_rate or 0.0)
                + 0.35 * _clamp((expectancy or 0.0) / 2.0 + 0.5)
                + 0.20 * _clamp((trade_pf or 0.0) / 3.0)
            )
            trade_score *= min(1.0, n / (MIN_TRADES * 2.0))

        rohwert = max(0.01, 0.15 + 0.55 * prior + 0.55 * trade_score)
        s.rohwert = rohwert
        s.kennzahlen = {
            "trades": n,
            "gewinn_trades": len(gewinne),
            "verlust_trades": len(verluste),
            "win_rate": round(win_rate, 4) if win_rate is not None else None,
            "expectancy": round(expectancy, 4) if expectancy is not None else None,
            "profit_factor": round(trade_pf, 2) if trade_pf is not None else None,
            "drawdown_pct": round(drawdown, 2),
            "validierungen": s.validierungen,
            "bestanden": s.bestanden,
            "pf_median": round(pf_median, 2) if s.pfs else None,
            "prior": round(prior, 4),
            "trade_score": round(trade_score, 4),
            "quelle": (
                "Backtest-Trades + Richter" if n and s.validierungen
                else "Backtest-Trades" if n
                else "Richter"
            ),
        }

    summe = sum(s.rohwert for s in strategien.values())
    summe = summe or 1.0
    for s in strategien.values():
        s.kennzahlen["gewicht"] = round(s.rohwert / summe, 4)
        s.kennzahlen["symbole"] = sorted({t.symbol for t in s.trades if t.symbol})
        s.kennzahlen["letzte_trades"] = [
            {
                "id": t.id,
                "zeit": t.zeit,
                "symbol": t.symbol,
                "netto": round(t.netto, 2),
                "rendite_pct": round(t.rendite_pct, 4),
                "ergebnis": "gewinn" if t.netto > 0 else "verlust" if t.netto < 0 else "offen",
            }
            for t in s.trades[-5:][::-1]
        ]

    strategie_liste = sorted(
        (
            {
                "strategie": s.name,
                **s.kennzahlen,
            }
            for s in strategien.values()
        ),
        key=lambda eintrag: (-float(eintrag["gewicht"]), str(eintrag["strategie"])),
    )

    heatmap: list[dict[str, Any]] = []
    for s in strategien.values():
        pro_symbol: dict[str, list[Trade]] = {}
        for t in s.trades:
            pro_symbol.setdefault(t.symbol, []).append(t)
        for symbol, liste in sorted(pro_symbol.items()):
            n = len(liste)
            gewinne = sum(1 for t in liste if t.netto > 0)
            heatmap.append({
                "strategie": s.name,
                "symbol": symbol,
                "trades": n,
                "win_rate": round(gewinne / n, 4) if n else None,
                "expectancy": round(sum(t.rendite_pct for t in liste) / n, 4) if n else None,
                "netto": round(sum(t.netto for t in liste), 2),
            })

    verlauf: list[dict[str, Any]] = []
    kumuliert = 0.0
    for t in trades:
        kumuliert += t.netto
        verlauf.append({
            "id": t.id,
            "zeit": t.zeit,
            "strategie": t.strategie,
            "symbol": t.symbol,
            "netto": round(t.netto, 2),
            "kumuliert": round(kumuliert, 2),
        })

    gewinn_trades = sum(1 for t in trades if t.netto > 0)
    verlust_trades = sum(1 for t in trades if t.netto < 0)
    data_state = "live" if trades else "partial"
    if data_state == "live":
        hinweis = (
            f"Gewichte aus {len(trades)} Backtest-Trades und "
            f"{len(validierungen)} Richter-Ergebnissen. Der Richter und die "
            "Risikogrenzen bleiben unverändert."
        )
    else:
        hinweis = (
            "Gewichte basieren nur auf Richter-Ergebnissen; es gibt noch keine "
            "geschlossenen Backtest-Trades. Der Richter und die Risikogrenzen "
            "bleiben unverändert."
        )

    loop = [
        {
            "schritt": "Beobachten",
            "status": "ok" if trades else "leer",
            "detail": f"{len(trades)} geschlossene Backtest-Trades" if trades
            else "Keine geschlossenen Backtest-Trades",
        },
        {
            "schritt": "Auswerten",
            "status": "ok" if validierungen else "leer",
            "detail": f"{len(strategien)} Strategien · {len(validierungen)} Richter-Ergebnisse"
            if validierungen else "Keine Richter-Ergebnisse",
        },
        {
            "schritt": "Gewichten",
            "status": "ok" if strategie_liste else "leer",
            "detail": f"Summe 100 % · Dämpfung ab {MIN_TRADES} Trades"
            if strategie_liste else "Noch keine Gewichte",
        },
        {
            "schritt": "Anwenden",
            "status": "ok" if strategie_liste else "leer",
            "detail": "Ranking im Paper-Lauf · Richter/Risiko unverändert"
            if strategie_liste else "Wartet auf Gewichte",
        },
    ]

    return {
        "ok": True,
        "schema": SCHEMA,
        "data_state": data_state,
        "generated_at": jetzt(),
        "hud": hud,
        "quellen": {
            "trades": len(trades),
            "validierungen": len(validierungen),
            "strategien": len(strategien),
            "gewinn_trades": gewinn_trades,
            "verlust_trades": verlust_trades,
            "netto_summe": round(sum(t.netto for t in trades), 2),
        },
        "strategien": strategie_liste,
        "heatmap": {
            "art": "trefferquote",
            "basis": "geschlossene Backtest-Trades",
            "symbole": sorted({t.symbol for t in trades if t.symbol}),
            "werte": heatmap,
            "hinweis": (
                "Trefferquote je Strategie und Markt aus geschlossenen "
                "Backtest-Trades; keine Live-Signale."
            ),
        },
        "verlauf": verlauf[-MAX_TRADE_PUNKTE:],
        "loop": loop,
        "hinweis": hinweis,
    }


def speichere(pfad: str | Path, ergebnis: dict[str, Any]) -> None:
    """Schreibt die aktuelle Momentaufnahme und einen Lauf ins Audit."""
    initialisiere(pfad)
    gewichte = [
        (eintrag["strategie"], float(eintrag["gewicht"]), int(eintrag["trades"]),
         eintrag["win_rate"], eintrag["expectancy"], eintrag["profit_factor"],
         eintrag["drawdown_pct"], int(eintrag["validierungen"]),
         int(eintrag["bestanden"]), eintrag["prior"], eintrag["quelle"],
         ergebnis["generated_at"])
        for eintrag in ergebnis["strategien"]
    ]
    with sqlite3.connect(pfad, timeout=30) as conn:
        conn.execute("DELETE FROM strategie_gewichte")
        conn.executemany(
            """
            INSERT INTO strategie_gewichte
                (strategie, gewicht, trades, win_rate, expectancy, profit_factor,
                 drawdown_pct, validierungen, bestanden, prior, quelle, berechnet_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            gewichte,
        )
        conn.execute(
            """
            INSERT INTO lern_laeufe
                (berechnet_at, trades, validierungen, strategien, gewichte_json, hinweis)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                ergebnis["generated_at"],
                int(ergebnis["quellen"]["trades"]),
                int(ergebnis["quellen"]["validierungen"]),
                int(ergebnis["quellen"]["strategien"]),
                json.dumps(
                    [
                        {"strategie": e["strategie"], "gewicht": e["gewicht"]}
                        for e in ergebnis["strategien"]
                    ],
                    ensure_ascii=False,
                ),
                str(ergebnis.get("hinweis") or ""),
            ),
        )
        conn.execute(
            """
            DELETE FROM lern_laeufe
            WHERE id NOT IN (SELECT id FROM lern_laeufe ORDER BY id DESC LIMIT 50)
            """
        )


def aktualisiere(pfad: str | Path) -> dict[str, Any]:
    """Berechnet und speichert die Gewichte; gibt denselben Befund zurück."""
    ergebnis = berechne(pfad)
    speichere(pfad, ergebnis)
    return ergebnis


def lade(pfad: str | Path) -> dict[str, Any]:
    """Liefert den aktuellen Befund. Die Berechnung ist bei dieser Datenmenge billig."""
    return berechne(pfad)


def gewichte(pfad: str | Path) -> dict[str, float]:
    """Liest die zuletzt gespeicherten Gewichte für das Ranking."""
    try:
        with sqlite3.connect(pfad, timeout=30) as conn:
            zeilen = conn.execute(
                "SELECT strategie, gewicht FROM strategie_gewichte"
            ).fetchall()
    except sqlite3.OperationalError:
        return {}
    return {str(name): float(gewicht) for name, gewicht in zeilen}


def neutralgewicht(gewichte: dict[str, float]) -> float:
    """Mittleres gespeichertes Gewicht als neutraler Ersatz für fehlende Einträge.

    Die Gewichte summieren sich zu 1. Ein fester Wert 1,0 wäre deshalb kein
    neutraler Ersatz, sondern würde jede gelernte Strategie schlagen. Ohne
    gespeicherte Gewichte bleibt 1,0 der gemeinsame Wert; dann entscheidet wie
    bisher der Out-of-Sample-Profit-Faktor.
    """
    if not gewichte:
        return 1.0
    return sum(gewichte.values()) / len(gewichte)


def gewicht_fuer(pfad: str | Path, strategie: str) -> float:
    """Gespeichertes Gewicht oder das mittlere Gewicht als neutraler Ersatz."""
    gespeichert = gewichte(pfad)
    return gespeichert.get(strategie, neutralgewicht(gespeichert))
