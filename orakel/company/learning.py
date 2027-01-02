"""Selbstlernschleife für Strategiegewichte.

Die Schleife lernt aus abgeschlossenen echten Trades des MT5-Demo-Kontos.
Jeder echte Trade wird über die aktive Auswahl (``auswahl``) seinem Symbol und
damit der gewählten Strategie zugeordnet. Ohne echte Trades, ohne lesbare
MT5-Historie oder ohne Zuordnung entstehen keine Gewichte. Der Backtest 2024
wird nur als Vergleich mitgeführt und fließt nicht in die Gewichte ein.
Richter, Risikogrenzen und die Paper-Sperre bleiben unverändert.

Formel je Strategie (nachvollziehbar, ohne LLM):

* Trade-Score: Trefferquote, auf das mittlere absolute Netto normiertes
  mittleres Netto und Profit-Faktor, gedämpft durch die Zahl der Trades.
* Rohwert = 0,15 + 0,85 * Trade-Score.
* Gewicht = Rohwert / Summe aller Rohwerte.

Damit ist die Summe der Gewichte immer 100 %. Ein einzelner Trade kann die
Rangfolge nicht dominieren; mit wachsender Stichprobe nähert sich das Gewicht
der tatsächlichen Leistung im Demo-Konto. Eine Strategie ohne gespeichertes
Gewicht erhält das mittlere Gewicht aller gespeicherten Strategien. Gibt es
noch gar keine gespeicherten Gewichte, gilt 1,0 als gemeinsamer Neutralwert;
dann entscheidet der Out-of-Sample-Profit-Faktor. Bei vorhandenen Gewichten
wäre ein fester Wert 1,0 kein neutraler Ersatz, weil er jede gelernte Strategie
übertreffen würde.
"""

from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import dataclass
from datetime import datetime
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


def _gewichtszahl(wert: Any) -> float:
    """Gewicht als endliche Zahl; ungültige Werte zählen als 0.0."""
    zahl = _zahl(wert)
    return zahl if zahl is not None and math.isfinite(zahl) else 0.0


def _lade(pfad: str | Path) -> tuple[list[sqlite3.Row], list[Trade]]:
    """Liest Validierungen und Trades; fehlende Tabellen ergeben einen Leerstand."""
    try:
        with sqlite3.connect(pfad, timeout=30) as conn:
            conn.row_factory = sqlite3.Row
            validierungen = conn.execute(
                "SELECT strategie, symbol, urteil FROM validierungen"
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


def _wirkung(pfad: str | Path) -> dict[str, Any]:
    """Liest Paper-Stand, Speicherstand und den Vergleich seit dem Speichern.

    Nur lesend: Die Werte zeigen ehrlich, ob Loop-Gewichte gespeichert sind,
    welches Paper-Ergebnis auf dem Konto steht und was sich seit dem Speichern
    der Gewichte im Paper-Konto verändert hat. Fehlt ein Vergleichspunkt,
    bleibt der Block leer statt Zahlen zu erfinden.
    """
    leer: dict[str, Any] = {
        "gewichte_gespeichert": 0,
        "lern_laeufe": 0,
        "paper": None,
        "nachher": None,
    }
    try:
        with sqlite3.connect(pfad, timeout=15) as conn:
            conn.row_factory = sqlite3.Row
            tabellen = {
                str(zeile["name"])
                for zeile in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }

            def anzahl(tabelle: str) -> int:
                if tabelle not in tabellen:
                    return 0
                return int(conn.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0])

            erste = letzte = None
            if "konto" in tabellen:
                erste = conn.execute(
                    "SELECT zeit, equity FROM konto ORDER BY id ASC LIMIT 1"
                ).fetchone()
                letzte = conn.execute(
                    "SELECT id, zeit, equity FROM konto ORDER BY id DESC LIMIT 1"
                ).fetchone()
            entscheide: list[sqlite3.Row] = []
            if "entscheide" in tabellen:
                entscheide = [
                    zeile for zeile in conn.execute(
                        "SELECT symbol, aktion, status FROM entscheide ORDER BY id ASC"
                    )
                    if str(zeile["status"] or "").startswith("ausgeführt (Paper")
                ]
            auswahl: list[dict[str, str]] = []
            if "auswahl" in tabellen:
                auswahl = [
                    {
                        "symbol": str(zeile["symbol"] or ""),
                        "schluessel": str(zeile["schluessel"] or ""),
                        "seit": str(zeile["zeit"] or ""),
                    }
                    for zeile in conn.execute(
                        "SELECT symbol, schluessel, zeit FROM auswahl ORDER BY symbol"
                    )
                ]
            basis: dict[str, Any] | None = None
            if "zustand" in tabellen:
                zeile = conn.execute(
                    "SELECT wert FROM zustand WHERE schluessel='loop_vorher'"
                ).fetchone()
                if zeile is not None:
                    try:
                        gelesen = json.loads(zeile["wert"])
                    except (TypeError, ValueError):
                        gelesen = None
                    if isinstance(gelesen, dict):
                        basis = gelesen
    except sqlite3.Error:
        return leer

    paper = None
    nachher = None
    if erste is not None and letzte is not None:
        start = float(erste["equity"] or 0.0)
        aktuell = float(letzte["equity"] or 0.0)
        paper = {
            "start": round(start, 2),
            "aktuell": round(aktuell, 2),
            "netto": round(aktuell - start, 2),
            "rendite_pct": round((aktuell / start - 1.0) * 100.0, 2) if start else None,
            "stand": str(letzte["zeit"] or ""),
            "entscheide": len(entscheide),
            "kaeufe": sum(1 for z in entscheide if str(z["aktion"] or "") == "kaufen"),
            "verkaeufe": sum(1 for z in entscheide if str(z["aktion"] or "") == "verkaufen"),
            "symbole": sorted({str(z["symbol"] or "") for z in entscheide if z["symbol"]}),
            "auswahl": auswahl,
        }
        if basis is not None:
            try:
                basis_konto_id = int(basis.get("konto_id") or 0)
                basis_equity = float(basis.get("equity") or 0.0)
                basis_entscheide = int(basis.get("entscheide") or 0)
            except (TypeError, ValueError):
                basis_konto_id, basis_equity, basis_entscheide = 0, 0.0, 0
            neue_zeile = int(letzte["id"] or 0) > basis_konto_id
            neue_entscheide = len(entscheide) > basis_entscheide
            netto_seit = round(aktuell - basis_equity, 2)
            nachher = {
                "verfuegbar": bool(neue_zeile or neue_entscheide),
                "basis_equity": round(basis_equity, 2),
                "aktuell": round(aktuell, 2),
                "netto": netto_seit,
                "rendite_pct": (
                    round(netto_seit / basis_equity * 100.0, 2)
                    if basis_equity else None
                ),
                "entscheide": max(0, len(entscheide) - basis_entscheide),
                "gespeichert_at": str(basis.get("gespeichert_at") or ""),
                "basis_zeit": str(basis.get("konto_zeit") or ""),
            }
    return {
        "gewichte_gespeichert": anzahl("strategie_gewichte"),
        "lern_laeufe": anzahl("lern_laeufe"),
        "paper": paper,
        "nachher": nachher,
    }


def _auswahl_strategien(pfad: str | Path) -> dict[str, dict[str, str]]:
    """Liest die aktive Strategie je Symbol samt Auswahlzeit (nur lesend)."""
    try:
        with sqlite3.connect(pfad, timeout=15) as conn:
            zeilen = conn.execute(
                "SELECT symbol, schluessel, zeit FROM auswahl"
            ).fetchall()
    except sqlite3.Error:
        return {}
    zuordnung: dict[str, dict[str, str]] = {}
    for symbol, schluessel, zeit in zeilen:
        name = str(schluessel or "").split("|", 1)[0].strip()
        if symbol and name:
            zuordnung[str(symbol).strip().upper()] = {
                "strategie": name,
                "seit": str(zeit or ""),
            }
    return zuordnung


def _zugeordnete_strategie(
    auswahl: dict[str, dict[str, str]], trade: dict[str, Any]
) -> str | None:
    """Ordnet einen echten Trade der aktiven Strategie seines Symbols zu.

    Nur Trades ab der Auswahlzeit zählen. Ältere Trades bleiben ohne
    Zuordnung, damit eine spätere Auswahl nicht rückwirkend Gewichte erhält.
    """
    eintrag = auswahl.get(str(trade.get("symbol") or "").strip().upper())
    if not eintrag:
        return None
    seit = str(eintrag.get("seit") or "")
    geschlossen = str(trade.get("geschlossen") or "")
    if seit and geschlossen:
        try:
            t_zeit = datetime.fromisoformat(geschlossen.replace("Z", "+00:00"))
            s_zeit = datetime.fromisoformat(seit.replace("Z", "+00:00"))
        except ValueError:
            t_zeit = s_zeit = None
        if t_zeit is not None and s_zeit is not None:
            if (t_zeit.tzinfo is None) != (s_zeit.tzinfo is None):
                if geschlossen < seit:
                    return None
            elif t_zeit < s_zeit:
                return None
    return str(eintrag.get("strategie") or "") or None


def _echte_roh(
    block: dict[str, Any] | None,
) -> tuple[str, list[dict[str, Any]], str | None, dict[str, Any]]:
    """Prüft den MT5-Block und liefert nur lesbare echte Demo-Trades.

    ``ok`` heisst: erwartetes Demo-Konto und Historie lesbar. Fehlt der Block,
    ist MT5 nicht erreichbar, gehört das Konto nicht zum erwarteten Demo-Konto
    oder ist die Historie nicht lesbar, bleiben die Trades leer.
    """
    info: dict[str, Any] = {
        "konto_id": None, "server": None, "kontotyp": None, "waehrung": None,
    }
    if not isinstance(block, dict):
        return "nicht_geprueft", [], "MT5-Demo-Trades wurden nicht gelesen.", info
    if block.get("ok") is not True or block.get("verfuegbar") is False:
        return (
            "nicht_verfuegbar",
            [],
            str(block.get("fehler") or "MT5-Demo-Daten sind nicht verfügbar."),
            info,
        )
    konto = block.get("konto") if isinstance(block.get("konto"), dict) else {}
    info = {
        "konto_id": konto.get("konto_id"),
        "server": konto.get("server"),
        "kontotyp": konto.get("kontotyp"),
        "waehrung": konto.get("waehrung"),
    }
    if konto.get("demo") is not True:
        return "kein_demo_konto", [], "MT5-Konto ist kein Demo-Konto.", info
    pruefung = block.get("konto_pruefung")
    if not isinstance(pruefung, dict) or pruefung.get("ok") is not True:
        hinweis = pruefung.get("hinweis") if isinstance(pruefung, dict) else None
        return (
            "konto_abweichung",
            [],
            str(hinweis or "MT5-Konto ist nicht das erwartete Demo-Konto."),
            info,
        )
    if block.get("trades_fehler"):
        return "nicht_verfuegbar", [], str(block["trades_fehler"]), info
    roh = block.get("trades")
    if not isinstance(roh, list):
        return "nicht_verfuegbar", [], "MT5-Trade-Historie nicht verfügbar.", info
    trades: list[dict[str, Any]] = []
    for eintrag in roh:
        if not isinstance(eintrag, dict):
            continue
        symbol = str(eintrag.get("symbol") or "").strip()
        netto = _zahl(eintrag.get("netto"))
        if not symbol or netto is None:
            continue
        trades.append({
            "position_id": eintrag.get("position_id"),
            "symbol": symbol,
            "richtung": eintrag.get("richtung"),
            "volumen": _zahl(eintrag.get("volumen")),
            "netto": round(netto, 2),
            "geschlossen": str(eintrag.get("geschlossen") or ""),
        })
    trades.sort(
        key=lambda t: (t["geschlossen"] or "", t["position_id"] or 0)
    )
    return "ok", trades, None, info


def _echte_block(
    roh_status: str,
    roh: list[dict[str, Any]],
    fehler: str | None,
    info: dict[str, Any],
    zugeordnet: list[dict[str, Any]],
) -> dict[str, Any]:
    if roh_status == "ok":
        status = "live" if roh else "leer"
    else:
        status = roh_status
    if status == "live" and zugeordnet:
        hinweis = (
            f"{len(roh)} geschlossene echte MT5-Demo-Trades; "
            f"{len(zugeordnet)} einer aktiven Strategie zugeordnet."
        )
    elif status == "live":
        hinweis = (
            f"{len(roh)} geschlossene echte MT5-Demo-Trades; "
            "keiner aktiven Strategie zugeordnet."
        )
    elif status == "leer":
        hinweis = (
            "Noch keine geschlossenen echten MT5-Demo-Trades. "
            "Der Loop hat noch keine Grundlage."
        )
    else:
        hinweis = (
            "Noch keine Grundlage: "
            + str(fehler or "MT5-Demo-Trades sind nicht nutzbar.")
        )
    return {
        "status": status,
        "anzahl": len(roh),
        "gewinn_trades": sum(1 for t in roh if t["netto"] > 0),
        "verlust_trades": sum(1 for t in roh if t["netto"] < 0),
        "netto_summe": round(sum(t["netto"] for t in roh), 2),
        "waehrung": info.get("waehrung"),
        "konto_id": info.get("konto_id"),
        "server": info.get("server"),
        "kontotyp": info.get("kontotyp"),
        "fehler": fehler if status not in ("live", "leer") else None,
        "zugeordnet": len(zugeordnet),
        "nicht_zugeordnet": len(roh) - len(zugeordnet),
        "hinweis": hinweis,
    }


def _gewichtspaare(eintraege: Any) -> list[tuple[str, float]] | None:
    """Liest Strategie/Gewicht-Paare; ungültige Einträge ergeben ``None``."""
    if not isinstance(eintraege, list):
        return None
    paare: list[tuple[str, float]] = []
    for eintrag in eintraege:
        if not isinstance(eintrag, dict):
            return None
        gewicht = _zahl(eintrag.get("gewicht"))
        if gewicht is None or not math.isfinite(gewicht):
            return None
        paare.append((str(eintrag.get("strategie")), round(gewicht, 4)))
    return sorted(paare)


def _stand_passt(
    strategien: list[dict[str, Any]], gespeichert: dict[str, Any]
) -> bool:
    """Wahr, wenn der gespeicherte Stand zum berechneten Stand passt."""
    if not strategien or not gespeichert.get("vorhanden"):
        return False
    aktuelle_liste = _gewichtspaare(strategien)
    gespeicherte_liste = _gewichtspaare(gespeichert.get("strategien") or [])
    return (aktuelle_liste is not None and gespeicherte_liste is not None
            and aktuelle_liste == gespeicherte_liste)


def _gespeicherter_stand(pfad: str | Path) -> dict[str, Any]:
    """Liest die gespeicherte Gewichtsmomentaufnahme (nur lesend)."""
    try:
        with sqlite3.connect(pfad, timeout=15) as conn:
            zeilen = conn.execute(
                "SELECT strategie, gewicht, berechnet_at FROM strategie_gewichte"
                " ORDER BY strategie"
            ).fetchall()
    except sqlite3.Error:
        zeilen = []
    return {
        "vorhanden": bool(zeilen),
        "berechnet_at": max((str(z[2] or "") for z in zeilen), default=None) or None,
        "strategien": [
            {"strategie": str(z[0]), "gewicht": round(_gewichtszahl(z[1]), 4)}
            for z in zeilen
        ],
    }


def berechne(
    pfad: str | Path,
    *,
    mt5_block: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Berechnet Gewichte aus echten MT5-Demo-Trades, ohne zu speichern.

    Der Backtest 2024 wird nur als Vergleich mitgeführt (``hud``, ``quellen``,
    ``verlauf``) und fließt nicht in die Gewichte ein. Ohne echte Trades, ohne
    lesbare MT5-Historie oder ohne Zuordnung über ``auswahl`` bleibt
    ``strategien`` leer; es werden keine Ersatzwerte gebildet.
    """
    validierungen, trades = _lade(pfad)
    wirkung = _wirkung(pfad)
    try:
        hud = hud_pnl(pfad)
    except HudPnlFehler:
        hud = _leerer_hud("kein_abschluss")

    # Backtest 2024: reine Vergleichswerte für die P&L-Karte.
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
    backtest_strategien = {
        str(zeile["strategie"] or "unbekannt") for zeile in validierungen
    }
    backtest_strategien.update(t.strategie for t in trades)
    quellen = {
        "trades": len(trades),
        "validierungen": len(validierungen),
        "strategien": len(backtest_strategien),
        "gewinn_trades": sum(1 for t in trades if t.netto > 0),
        "verlust_trades": sum(1 for t in trades if t.netto < 0),
        "netto_summe": round(sum(t.netto for t in trades), 2),
    }

    # Grundlage: geschlossene echte Trades aus dem MT5-Demo-Konto.
    roh_status, roh, fehler, info = _echte_roh(mt5_block)
    auswahl = _auswahl_strategien(pfad)
    zugeordnet: list[dict[str, Any]] = []
    gruppen: dict[str, list[dict[str, Any]]] = {}
    for t in roh:
        name = _zugeordnete_strategie(auswahl, t)
        if name:
            zugeordnet.append(t)
            gruppen.setdefault(name, []).append(t)

    eintraege: list[dict[str, Any]] = []
    for name, liste in gruppen.items():
        n = len(liste)
        gewinne = [t["netto"] for t in liste if t["netto"] > 0]
        verluste = [-t["netto"] for t in liste if t["netto"] < 0]
        win_rate = len(gewinne) / n if n else None
        netto_summe = sum(t["netto"] for t in liste)
        erwartung = netto_summe / n if n else None
        summe_abs = sum(abs(t["netto"]) for t in liste)
        normiert = (
            erwartung / (summe_abs / n) if n and summe_abs > 0 and erwartung is not None
            else 0.0
        )
        if verluste:
            trade_pf = sum(gewinne) / sum(verluste)
        elif gewinne:
            trade_pf = PF_OHNE_VERLUSTE
        else:
            trade_pf = None
        kumuliert_t = 0.0
        peak = 0.0
        drawdown = 0.0
        for t in liste:
            kumuliert_t += t["netto"]
            peak = max(peak, kumuliert_t)
            if peak > 0:
                drawdown = max(drawdown, (peak - kumuliert_t) / peak * 100.0)
        trade_score = 0.0
        if n:
            trade_score = (
                0.45 * _clamp(win_rate or 0.0)
                + 0.35 * _clamp((normiert + 1.0) / 2.0)
                + 0.20 * _clamp((trade_pf or 0.0) / 3.0)
            )
            trade_score *= min(1.0, n / (MIN_TRADES * 2.0))
        rohwert = max(0.01, 0.15 + 0.85 * trade_score)
        eintraege.append({
            "strategie": name,
            "_rohwert": rohwert,
            "trades": n,
            "gewinn_trades": len(gewinne),
            "verlust_trades": len(verluste),
            "win_rate": round(win_rate, 4) if win_rate is not None else None,
            "expectancy": round(erwartung, 2) if erwartung is not None else None,
            "netto_summe": round(netto_summe, 2),
            "profit_factor": round(trade_pf, 2) if trade_pf is not None else None,
            "drawdown_pct": round(drawdown, 2),
            "validierungen": 0,
            "bestanden": 0,
            "prior": None,
            "trade_score": round(trade_score, 4),
            "quelle": "Echte MT5-Demo-Trades",
            "symbole": sorted({t["symbol"] for t in liste}),
            "letzte_trades": [
                {
                    "id": t["position_id"],
                    "zeit": t["geschlossen"],
                    "symbol": t["symbol"],
                    "netto": round(t["netto"], 2),
                    "ergebnis": (
                        "gewinn" if t["netto"] > 0
                        else "verlust" if t["netto"] < 0 else "offen"
                    ),
                }
                for t in liste[-5:][::-1]
            ],
        })

    summe = sum(float(e["_rohwert"]) for e in eintraege) or 1.0
    for e in eintraege:
        e["gewicht"] = round(float(e.pop("_rohwert")) / summe, 4)
    strategie_liste = sorted(
        eintraege,
        key=lambda e: (-float(e["gewicht"]), str(e["strategie"])),
    )
    gespeichert = _gespeicherter_stand(pfad)
    gespeichert["aktuell"] = _stand_passt(strategie_liste, gespeichert)

    heatmap: list[dict[str, Any]] = []
    for name, liste in gruppen.items():
        pro_symbol: dict[str, list[dict[str, Any]]] = {}
        for t in liste:
            pro_symbol.setdefault(t["symbol"], []).append(t)
        for symbol, symbol_liste in sorted(pro_symbol.items()):
            n = len(symbol_liste)
            gewinne = sum(1 for t in symbol_liste if t["netto"] > 0)
            heatmap.append({
                "strategie": name,
                "symbol": symbol,
                "trades": n,
                "win_rate": round(gewinne / n, 4) if n else None,
                "expectancy": (
                    round(sum(t["netto"] for t in symbol_liste) / n, 2) if n else None
                ),
                "netto": round(sum(t["netto"] for t in symbol_liste), 2),
            })

    echte = _echte_block(roh_status, roh, fehler, info, zugeordnet)

    if strategie_liste:
        data_state = "live"
        hinweis = (
            f"Gewichte aus {echte['anzahl']} echten MT5-Demo-Trades "
            f"({echte['zugeordnet']} einer aktiven Strategie zugeordnet) für "
            f"{len(strategie_liste)} Strategien. Der Richter und die "
            "Risikogrenzen bleiben unverändert; der Backtest 2024 dient nur "
            "als Vergleich."
        )
    elif echte["status"] == "live":
        data_state = "partial"
        hinweis = (
            f"Noch keine Gewichte: {echte['anzahl']} echte MT5-Demo-Trades "
            "sind keiner aktiven Strategie zugeordnet. Eine Zuordnung entsteht "
            "über die Auswahl je Symbol; der Backtest 2024 dient nur als Vergleich."
        )
    elif echte["status"] == "leer":
        data_state = "empty"
        hinweis = (
            "Noch keine Grundlage: 0 geschlossene echte MT5-Demo-Trades. "
            "Der Loop bildet keine Gewichte; der Backtest 2024 dient nur als Vergleich."
        )
    else:
        data_state = "empty"
        hinweis = (
            "Noch keine Grundlage: Echte MT5-Demo-Trades sind nicht nutzbar "
            f"({echte['fehler'] or echte['status']}). Der Loop bildet keine "
            "Gewichte; der Backtest 2024 dient nur als Vergleich."
        )

    loop = [
        {
            "schritt": "Beobachten",
            "status": "ok" if echte["anzahl"] > 0 else "leer",
            "detail": (
                f"{echte['anzahl']} geschlossene echte MT5-Demo-Trades"
                if echte["anzahl"] > 0
                else "Keine geschlossenen echten MT5-Demo-Trades"
            ),
        },
        {
            "schritt": "Auswerten",
            "status": "ok" if zugeordnet else "leer",
            "detail": (
                f"{len(strategie_liste)} Strategien · {len(zugeordnet)} Trades zugeordnet"
                if zugeordnet
                else "Keine Trades einer aktiven Strategie zugeordnet"
            ),
        },
        {
            "schritt": "Gewichten",
            "status": "ok" if strategie_liste else "leer",
            "detail": f"Summe 100 % · Dämpfung ab {MIN_TRADES} Trades"
            if strategie_liste else "Noch keine Gewichte: Grundlage fehlt",
        },
        {
            "schritt": "Anwenden",
            "status": "ok" if strategie_liste else "leer",
            "detail": "Ranking im Paper-Lauf · Richter/Risiko unverändert"
            if strategie_liste else "Wartet auf echte Trades",
        },
    ]

    return {
        "ok": True,
        "schema": SCHEMA,
        "data_state": data_state,
        "generated_at": jetzt(),
        "hud": hud,
        "wirkung": wirkung,
        "echte_trades": echte,
        "speicherstand": gespeichert,
        "quellen": quellen,
        "strategien": strategie_liste,
        "heatmap": {
            "art": "trefferquote",
            "basis": "geschlossene echte MT5-Demo-Trades",
            "waehrung": echte.get("waehrung"),
            "symbole": sorted({t["symbol"] for t in zugeordnet}),
            "werte": heatmap,
            "hinweis": (
                "Trefferquoten je Strategie und Markt aus geschlossenen "
                "echten MT5-Demo-Trades; keine Live-Signale."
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
                int((ergebnis.get("echte_trades") or {}).get("anzahl") or 0),
                0,
                int(len(ergebnis["strategien"])),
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
        _paper_basis_fuer_vergleich(conn, str(ergebnis["generated_at"]))


def _paper_basis_fuer_vergleich(
    conn: sqlite3.Connection, gespeichert_at: str
) -> None:
    """Merkt den Paper-Stand beim Speichern der Gewichte für Vorher/Nachher."""
    try:
        zeile = conn.execute(
            "SELECT id, zeit, equity FROM konto ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if zeile is None:
            return
        entscheide = conn.execute(
            "SELECT COUNT(*) FROM entscheide WHERE status LIKE 'ausgeführt (Paper%'"
        ).fetchone()[0]
    except sqlite3.Error:
        return
    basis = {
        "gespeichert_at": gespeichert_at,
        "konto_id": int(zeile[0] or 0),
        "konto_zeit": str(zeile[1] or ""),
        "equity": float(zeile[2] or 0.0),
        "entscheide": int(entscheide),
    }
    conn.execute(
        "INSERT OR REPLACE INTO zustand(schluessel, wert) VALUES ('loop_vorher', ?)",
        (json.dumps(basis, ensure_ascii=False),),
    )


def aktualisiere(
    pfad: str | Path,
    *,
    mt5_block: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Berechnet Gewichte aus echten Trades und speichert sie, wenn eine
    Grundlage vorliegt. Ohne echte Trades oder ohne Zuordnung bleibt der
    Speicherstand unverändert; es werden keine Ersatzwerte gespeichert."""
    ergebnis = berechne(pfad, mt5_block=mt5_block)
    if ergebnis["strategien"]:
        speichere(pfad, ergebnis)
    gespeichert = _gespeicherter_stand(pfad)
    gespeichert["aktuell"] = _stand_passt(ergebnis["strategien"], gespeichert)
    ergebnis["speicherstand"] = gespeichert
    ergebnis["wirkung"] = _wirkung(pfad)
    return ergebnis


def lade(
    pfad: str | Path,
    *,
    mt5_block: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Liefert den aktuellen Befund mit den echten MT5-Demo-Trades."""
    return berechne(pfad, mt5_block=mt5_block)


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
