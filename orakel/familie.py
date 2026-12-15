"""Familienregister: Auswertung der Familien aus gespeicherten Validierungen.

Die Regeln stehen in ``docs/EVIDENZ-SCHEMA.md``, Abschnitt 2. Eine Familie ist
Symbol x Zeitrahmen x Datenzeitraum (``daten_von`` bis ``daten_bis``). Das
Register liest nur ``validierungen``; es schreibt keine Zeile, aendert keine
Auswahl, keine Grenze und keine Order.

Nur Zeilen mit vollstaendigem Pruefpass zaehlen. Fehlt der Pruefpass, ist die
Zeile nach Abschnitt 3.1 kein Beleg und geht als ``ohne_pruefpass`` in die
Zusammenfassung ein.
"""

from __future__ import annotations

import json
from typing import Any

from .kern.db import Facts

SCHEMA = "familie.v1"


def _json(text: Any) -> dict[str, Any]:
    """Liest ein JSON-Objekt; kaputte oder fremde Werte werden zu ``{}``."""
    try:
        wert = json.loads(str(text or "{}"))
    except (TypeError, ValueError):
        return {}
    return wert if isinstance(wert, dict) else {}


def _belegt(zeile: Any) -> bool:
    """Wahr, wenn die Zeile einen vollstaendigen Pruefpass traegt."""
    return bool(
        str(zeile["daten_fingerabdruck"] or "").strip()
        and str(zeile["daten_von"] or "").strip()
        and str(zeile["daten_bis"] or "").strip()
        and int(zeile["kerzen"] or 0) > 0
        and str(zeile["config_hash"] or "").strip()
        and str(zeile["strategie_version"] or "").strip()
    )


def _kennzahlen(bericht: dict[str, Any]) -> tuple[float | None, float | None, int | None]:
    """PF, Rendite und Trades aus dem Walk-Forward-Teil, sonst aus ``gesamt``.

    Der Walk-Forward-Teil ist der ungesehene Testteil und damit die ehrliche
    Zahl. Fehlt er ganz, bleibt ``gesamt``. Eine leere Kennzahlenmenge bleibt
    leer; sie wird nicht als null geschaetzt.
    """
    for name in ("out_of_sample", "gesamt"):
        block = bericht.get(name)
        if not isinstance(block, dict):
            continue
        if not any(k in block for k in ("profit_factor", "rendite_pct", "trades")):
            continue
        roh_pf = block.get("profit_factor")
        if isinstance(roh_pf, bool) or not isinstance(roh_pf, (int, float)):
            pf = None
        else:
            pf = float(roh_pf)
        roh_rendite = block.get("rendite_pct")
        if isinstance(roh_rendite, bool) or not isinstance(roh_rendite, (int, float)):
            rendite = None
        else:
            rendite = float(roh_rendite)
        roh_trades = block.get("trades")
        if isinstance(roh_trades, bool) or not isinstance(roh_trades, int):
            trades = None
        else:
            trades = roh_trades
        return pf, rendite, trades
    return None, None, None


def _familie(zeile: Any) -> dict[str, Any]:
    """Schluessel und Zeitrahmen einer belegten Zeile; ``{}`` ohne Zeitrahmen."""
    daten = _json(zeile["bericht"])
    zeitrahmen = str(daten.get("zeitrahmen") or "").strip().upper()
    if not zeitrahmen:
        return {}
    return {
        "symbol": str(zeile["symbol"] or "").strip(),
        "zeitrahmen": zeitrahmen,
        "daten_von": str(zeile["daten_von"] or "").strip(),
        "daten_bis": str(zeile["daten_bis"] or "").strip(),
    }


def familie_aus_zeile(zeile: Any) -> dict[str, Any] | None:
    """Familie einer Zeile mit vollständigem Prüfpass; sonst ``None``.

    Ein gemeinsamer Einstieg für das Familienregister und den Holdout-Bericht:
    Beide müssen dieselbe Regel für «belegt» und denselben Zeitrahmen lesen.
    """
    if not _belegt(zeile):
        return None
    familie = _familie(zeile)
    if not familie:
        return None
    return {
        "symbol": familie["symbol"],
        "zeitrahmen": familie["zeitrahmen"],
        "daten_von": familie["daten_von"],
        "daten_bis": familie["daten_bis"],
        "daten_fingerabdruck": str(
            zeile["daten_fingerabdruck"] or ""
        ).strip(),
    }


def _kandidat(zeile: Any, parameter: dict[str, Any], pf: float | None,
              rendite: float | None, trades: int | None) -> dict[str, Any] | None:
    if pf is None or not parameter:
        return None
    return {
        "validierung_id": int(zeile["id"]),
        "strategie": str(zeile["strategie"] or "").strip(),
        "schluessel": str(zeile["schluessel"] or "").strip(),
        "parameter": parameter,
        "urteil": str(zeile["urteil"] or "").strip(),
        "profit_factor": pf,
        "rendite_pct": rendite,
        "trades": trades,
    }


def _neu(schluessel: dict[str, Any]) -> dict[str, Any]:
    return {
        **schluessel,
        "validierungen": 0,
        "bestanden": 0,
        "abgelehnt": 0,
        "sonstige": 0,
        "ohne_parameter": 0,
        "_kandidaten": set(),
        "_strategien": set(),
        "_fingerabdruecke": set(),
        "_konfigurationen": set(),
        "_versionen": set(),
        "_top": None,
    }


def _ausgabe(roh: dict[str, Any]) -> dict[str, Any]:
    gemischt = len(roh["_fingerabdruecke"]) > 1
    top = None if gemischt else roh["_top"]
    kandidat = None if top is None else top[1]
    return {
        "symbol": roh["symbol"],
        "zeitrahmen": roh["zeitrahmen"],
        "daten_von": roh["daten_von"],
        "daten_bis": roh["daten_bis"],
        "validierungen": roh["validierungen"],
        "kandidaten": len(roh["_kandidaten"]),
        "strategien": len(roh["_strategien"]),
        "bestanden": roh["bestanden"],
        "abgelehnt": roh["abgelehnt"],
        "sonstige": roh["sonstige"],
        "ohne_parameter": roh["ohne_parameter"],
        "daten_fingerabdruecke": len(roh["_fingerabdruecke"]),
        "config_hashes": len(roh["_konfigurationen"]),
        "strategie_versionen": len(roh["_versionen"]),
        "gemischt": gemischt,
        "hoechster_profit_factor": None if kandidat is None else kandidat["profit_factor"],
        "top_kandidat": kandidat,
    }


def bericht(db: Facts) -> dict[str, Any]:
    """Wertet alle belegten Validierungen als Familien aus.

    Die Ausgabe beschreibt nur. Sie waehlt nichts aus, setzt keine Schwelle und
    schreibt keine Zeile. ``top_kandidat`` ist der Kandidat mit dem hoechsten
    Profit Factor; bei Gleichstand entscheidet die hoehere Rendite, dann die
    fruehere Validierung. Hat eine Familie mehrere Datenfingerabdruecke, ist sie
    ``gemischt`` und wird nicht gerankt: Verschiedene Datenbasen sind nicht
    vergleichbar. Kandidaten ohne gewaehlten Parameter zaehlen nicht als
    Parameterkombination und werden nie ``top_kandidat``.
    """
    familien: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    ohne_pruefpass = 0
    ohne_zeitrahmen = 0

    for zeile in db.alle_validierungen():
        if not _belegt(zeile):
            ohne_pruefpass += 1
            continue
        schluessel = _familie(zeile)
        if not schluessel:
            ohne_zeitrahmen += 1
            continue
        key = (
            schluessel["symbol"], schluessel["zeitrahmen"],
            schluessel["daten_von"], schluessel["daten_bis"],
        )
        eintrag = familien.setdefault(key, _neu(schluessel))
        eintrag["validierungen"] += 1

        parameter = _json(zeile["parameter"])
        strategie = str(zeile["strategie"] or "").strip()
        eintrag["_strategien"].add(strategie)
        schluessel_text = str(zeile["schluessel"] or "").strip()
        if not parameter:
            eintrag["ohne_parameter"] += 1
        else:
            parameter_text = json.dumps(
                parameter, sort_keys=True, ensure_ascii=False
            )
            eintrag["_kandidaten"].add(
                (schluessel_text or f"{strategie}|{parameter_text}", strategie)
            )

        urteil = str(zeile["urteil"] or "").strip()
        if urteil == "bestanden":
            eintrag["bestanden"] += 1
        elif urteil == "abgelehnt":
            eintrag["abgelehnt"] += 1
        else:
            eintrag["sonstige"] += 1

        for feld, menge in (
            ("daten_fingerabdruck", "_fingerabdruecke"),
            ("config_hash", "_konfigurationen"),
            ("strategie_version", "_versionen"),
        ):
            wert = str(zeile[feld] or "").strip()
            if wert:
                eintrag[menge].add(wert)

        pf, rendite, trades = _kennzahlen(_json(zeile["bericht"]))
        kandidat = _kandidat(zeile, parameter, pf, rendite, trades)
        if kandidat is not None:
            rang = (pf, rendite if rendite is not None else float("-inf"),
                    -int(zeile["id"]))
            if eintrag["_top"] is None or rang > eintrag["_top"][0]:
                eintrag["_top"] = (rang, kandidat)

    ausgabe = [_ausgabe(roh) for _, roh in sorted(familien.items())]
    zusammenfassung = {
        "familien": len(ausgabe),
        "validierungen": sum(f["validierungen"] for f in ausgabe),
        "bestanden": sum(f["bestanden"] for f in ausgabe),
        "abgelehnt": sum(f["abgelehnt"] for f in ausgabe),
        "sonstige": sum(f["sonstige"] for f in ausgabe),
        "ohne_parameter": sum(f["ohne_parameter"] for f in ausgabe),
        "familien_mit_bestanden": sum(1 for f in ausgabe if f["bestanden"]),
        "gemischte_familien": sum(1 for f in ausgabe if f["gemischt"]),
        "ohne_pruefpass": ohne_pruefpass,
        "ohne_zeitrahmen": ohne_zeitrahmen,
    }
    return {"schema": SCHEMA, "familien": ausgabe, "zusammenfassung": zusammenfassung}
