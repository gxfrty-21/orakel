"""Holdout-Bericht je Familie: nur lesend.

Der Bericht zählt die Zeilen aus ``holdout_zugriffe`` je Familie
(Symbol x Zeitrahmen x Datenzeitraum) und nennt Datenbasis, letzte Öffnung und
eine Warnung bei vielen Öffnungen. Er öffnet den Holdout nicht und schreibt
keine Zeile. Die Datenbank wird ausschließlich mit ``mode=ro`` geöffnet; der
Bericht wendet keine Migration an. Die Regeln stehen in
``docs/EVIDENZ-SCHEMA.md``, Abschnitt 6.2.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .familie import familie_aus_zeile

SCHEMA = "holdout-bericht.v1"
WARNUNG_AB_OEFFNUNGEN = 5
_MIN_ZEIT = datetime.min.replace(tzinfo=timezone.utc)


class HoldoutBerichtFehler(ValueError):
    """Der Bericht konnte die Datenbank nicht lesen."""


def _zeit(wert: Any) -> datetime | None:
    """Liest einen Zeitstempel; ein kaputter Wert bleibt ``None``."""
    if wert is None or str(wert).strip() == "":
        return None
    try:
        zeit = datetime.fromisoformat(str(wert).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if zeit.tzinfo is None:
        zeit = zeit.replace(tzinfo=timezone.utc)
    return zeit.astimezone(timezone.utc)


def _neu(schluessel: dict[str, Any]) -> dict[str, Any]:
    return {
        "symbol": str(schluessel.get("symbol") or ""),
        "zeitrahmen": str(schluessel.get("zeitrahmen") or ""),
        "daten_von": str(schluessel.get("daten_von") or ""),
        "daten_bis": str(schluessel.get("daten_bis") or ""),
        "oeffnungen": 0,
        "pipeline": 0,
        "bericht": 0,
        "_kandidaten": set(),
        "_strategien": set(),
        "_fingerabdruecke": set(),
        "_grund": "",
        "_letzte": None,
    }


def _letzte_aktualisieren(eintrag: dict[str, Any], wert: Any) -> None:
    roh = str(wert or "")
    kandidat = (_zeit(roh) or _MIN_ZEIT, roh)
    if eintrag["_letzte"] is None or kandidat > eintrag["_letzte"]:
        eintrag["_letzte"] = kandidat


def _zaehle(eintrag: dict[str, Any], zeile: Any) -> None:
    eintrag["oeffnungen"] = int(eintrag["oeffnungen"]) + 1
    zweck = str(zeile["zweck"] or "")
    if zweck in ("pipeline", "bericht"):
        eintrag[zweck] = int(eintrag[zweck]) + 1
    strategie = str(zeile["strategie"] or "").strip()
    parameter = str(zeile["parameter_hash"] or "").strip()
    if strategie:
        eintrag["_strategien"].add(strategie)
    if strategie and parameter:
        eintrag["_kandidaten"].add((strategie, parameter))
    _letzte_aktualisieren(eintrag, zeile["zeit"])


def _key_fuer_oeffnung(
    zeile: Any,
    per_validierung: dict[
        int, tuple[tuple[str, str, str, str], str, str]
    ],
    per_fingerabdruck: dict[
        tuple[str, str], set[tuple[str, str, str, str]]
    ],
) -> tuple[tuple[str, str, str, str] | None, str]:
    """Ordnet eine Öffnung einer Familie zu; ``None`` heißt «unbekannt»."""
    symbol = str(zeile["symbol"] or "").strip()
    fingerabdruck = str(zeile["daten_fingerabdruck"] or "").strip()
    hinweis = ""
    roh = zeile["validierung_id"]
    if roh is not None:
        try:
            verknuepft = per_validierung.get(int(roh))
        except (TypeError, ValueError):
            verknuepft = None
        if verknuepft is not None:
            key, linked_symbol, linked_fingerabdruck = verknuepft
            if linked_symbol == symbol and linked_fingerabdruck == fingerabdruck:
                return key, ""
            hinweis = (
                "Verknüpfte Validierung passt nicht zu Symbol oder "
                "Fingerabdruck der Öffnung."
            )
    treffer = per_fingerabdruck.get((symbol, fingerabdruck)) or set()
    if len(treffer) == 1:
        return next(iter(treffer)), ""
    if len(treffer) > 1:
        return None, (
            "Mehrere Familien teilen diesen Datenfingerabdruck; die Zuordnung "
            "ist nicht eindeutig."
        )
    if hinweis:
        return None, hinweis
    return None, "Keine belegte Familie für diesen Datenfingerabdruck."


def _ausgabe(eintrag: dict[str, Any], ohne_familie: bool) -> dict[str, Any]:
    oeffnungen = int(eintrag["oeffnungen"])
    kandidaten = len(eintrag["_kandidaten"])
    letzte = eintrag["_letzte"]
    warnung = oeffnungen >= WARNUNG_AB_OEFFNUNGEN
    if ohne_familie:
        ausgabe: dict[str, Any] = {"symbol": eintrag["symbol"]}
    else:
        ausgabe = {
            "symbol": eintrag["symbol"],
            "zeitrahmen": eintrag["zeitrahmen"],
            "daten_von": eintrag["daten_von"],
            "daten_bis": eintrag["daten_bis"],
        }
    ausgabe.update({
        "daten_fingerabdruecke": sorted(
            str(x) for x in eintrag["_fingerabdruecke"] if str(x)
        ),
        "oeffnungen": oeffnungen,
        "pipeline": int(eintrag["pipeline"]),
        "bericht": int(eintrag["bericht"]),
        "kandidaten": kandidaten,
        "wiederholte_oeffnungen": max(0, oeffnungen - kandidaten),
        "strategien": sorted(str(x) for x in eintrag["_strategien"]),
        "letzte_oeffnung": "" if letzte is None else str(letzte[1]),
        "warnung": warnung,
        "warnung_text": (
            f"Viele Öffnungen: {oeffnungen} "
            f"(Warnschwelle {WARNUNG_AB_OEFFNUNGEN})."
            if warnung else ""
        ),
    })
    if ohne_familie:
        ausgabe["grund"] = eintrag["_grund"] or (
            "Keine belegte Familie für diesen Datenfingerabdruck."
        )
    return ausgabe


def _lesen(pfad: str | Path) -> tuple[list[sqlite3.Row], list[sqlite3.Row]]:
    """Liest beide Tabellen ausschließlich mit ``mode=ro``."""
    datei = Path(pfad)
    try:
        conn = sqlite3.connect(
            f"{datei.resolve().as_uri()}?mode=ro", uri=True, timeout=15,
        )
        conn.row_factory = sqlite3.Row
    except sqlite3.Error as exc:
        raise HoldoutBerichtFehler(f"Datenbank nicht lesbar: {exc}") from exc
    try:
        validierungen = list(conn.execute(
            "SELECT id,symbol,daten_fingerabdruck,daten_von,daten_bis,"
            "kerzen,config_hash,strategie_version,bericht"
            " FROM validierungen"
        ))
        zugriffe = list(conn.execute(
            "SELECT id,validierung_id,symbol,strategie,parameter_hash,"
            "daten_fingerabdruck,zweck,zeit"
            " FROM holdout_zugriffe ORDER BY id"
        ))
    except sqlite3.Error as exc:
        raise HoldoutBerichtFehler(
            "Datenbank enthält nicht das Evidenz-Schema "
            "(validierungen/holdout_zugriffe fehlen oder sind unvollständig)."
        ) from exc
    finally:
        conn.close()
    return validierungen, zugriffe


def _bericht_aus_zeilen(
    validierungen: list[sqlite3.Row], zugriffe: list[sqlite3.Row],
) -> dict[str, Any]:
    familien: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    per_validierung: dict[
        int, tuple[tuple[str, str, str, str], str, str]
    ] = {}
    per_fingerabdruck: dict[
        tuple[str, str], set[tuple[str, str, str, str]]
    ] = {}

    for zeile in validierungen:
        familie = familie_aus_zeile(zeile)
        if familie is None:
            continue
        key = (
            familie["symbol"], familie["zeitrahmen"],
            familie["daten_von"], familie["daten_bis"],
        )
        eintrag = familien.setdefault(key, _neu(familie))
        eintrag["_fingerabdruecke"].add(familie["daten_fingerabdruck"])
        per_validierung[int(zeile["id"])] = (
            key, familie["symbol"], familie["daten_fingerabdruck"],
        )
        per_fingerabdruck.setdefault(
            (familie["symbol"], familie["daten_fingerabdruck"]), set()
        ).add(key)

    ohne: dict[tuple[str, str], dict[str, Any]] = {}
    for zeile in zugriffe:
        symbol = str(zeile["symbol"] or "").strip()
        fingerabdruck = str(zeile["daten_fingerabdruck"] or "").strip()
        key, grund = _key_fuer_oeffnung(
            zeile, per_validierung, per_fingerabdruck,
        )
        if key is None:
            eintrag = ohne.setdefault(
                (symbol, fingerabdruck), _neu({"symbol": symbol})
            )
            if not eintrag["_grund"]:
                eintrag["_grund"] = grund
        else:
            eintrag = familien[key]
        if fingerabdruck:
            eintrag["_fingerabdruecke"].add(fingerabdruck)
        _zaehle(eintrag, zeile)

    familien_liste = [
        _ausgabe(eintrag, False) for _, eintrag in sorted(familien.items())
    ]
    ohne_liste = [
        _ausgabe(eintrag, True) for _, eintrag in sorted(ohne.items())
    ]
    alle = familien_liste + ohne_liste
    letzte = [
        eintrag["_letzte"]
        for eintrag in [*familien.values(), *ohne.values()]
        if eintrag["_letzte"] is not None
    ]
    return {
        "schema": SCHEMA,
        "warnung_ab_oeffnungen": WARNUNG_AB_OEFFNUNGEN,
        "familien": familien_liste,
        "ohne_familie": ohne_liste,
        "zusammenfassung": {
            "familien": len(familien_liste),
            "oeffnungen": sum(f["oeffnungen"] for f in alle),
            "oeffnungen_mit_familie": sum(
                f["oeffnungen"] for f in familien_liste
            ),
            "ohne_familie_oeffnungen": sum(
                f["oeffnungen"] for f in ohne_liste
            ),
            "pipeline": sum(f["pipeline"] for f in alle),
            "bericht": sum(f["bericht"] for f in alle),
            "kandidaten": sum(f["kandidaten"] for f in alle),
            "warnungen": sum(1 for f in alle if f["warnung"]),
            "letzte_oeffnung": max(letzte)[1] if letzte else "",
        },
    }


def bericht(pfad: str | Path) -> dict[str, Any]:
    """Zählt Holdout-Öffnungen je Familie; öffnet die Datenbank nur lesend.

    Eine Öffnung wird zuerst über ``validierung_id`` zugeordnet. Fehlt die
    Verknüpfung oder passt sie nicht zur Öffnung, entscheidet Symbol und
    Datenfingerabdruck: Gibt es genau eine belegte Familie mit dieser
    Datenbasis, gehört die Öffnung dazu. Sonst bleibt sie unter
    ``ohne_familie`` sichtbar; dort fehlt der Zeitraum, weil das Protokoll ihn
    nicht speichert. Der Bericht wendet keine Migration an und schreibt keine
    Zeile.
    """
    validierungen, zugriffe = _lesen(pfad)
    return _bericht_aus_zeilen(validierungen, zugriffe)
