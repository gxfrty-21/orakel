"""Gemeinsame Konstanten, Validierung und Gewinnerprüfung für OF-Berichte.

Die Fehlerklassen der Familienbestätigung und des Holdout-Erzeugers sind
Aliase auf ``OFBerichtFehler``. Die Prüfung des Entwicklungsberichts bleibt
damit an einer Stelle und kann nicht zwischen Erzeuger und Auswertung
auseinanderlaufen.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .holdout import parameter_hash

SCHEMA_ENTWICKLUNG = "paper-testplan-of-entwicklung-walk-forward.v1"
SCHEMA_HOLDOUT = "paper-testplan-of-holdout-ergebnisse.v1"
FAMILIEN = ("OF-1", "OF-2")
STRATEGIEN_JE_FAMILIE = {"OF-1": "of1_sweep", "OF-2": "of2_lvn"}
MINDEST_HOLDOUT_TRADES = 10

ENTWICKLUNGSBERICHT_SHA = (
    "3d0662f5718ff0a1a1f3b90e6399db5506bde0289b833f77665f723e38281790"
)
ERWARTETE_ENTWICKLUNGSGEWINNER = 165
ERWARTETE_GEWINNER_JE_FAMILIE = {"OF-1": 100, "OF-2": 65}
A_FENSTER_MANIFEST_SHA = (
    "82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3"
)
ENTWICKLUNG_BIS_EXKLUSIV_UTC = "2024-01-01T00:00:00Z"
A_FENSTER_VON_UTC = "2024-01-01T00:00:00Z"
A_FENSTER_BIS_UTC = "2026-12-11T21:00:00Z"
MINDEST_A_FENSTER_KERZEN = 2000
MINDEST_O_POST_ENTWICKLUNG = 8000


class OFBerichtFehler(ValueError):
    """Ein OF-Bericht ist nicht lesbar, eindeutig oder auswertbar."""


def text(wert: Any, feld: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise OFBerichtFehler(f"{feld} fehlt oder ist leer")
    return wert.strip()


def ganzzahl(wert: Any, feld: str, *, minimum: int = 0) -> int:
    if isinstance(wert, bool) or not isinstance(wert, int) or wert < minimum:
        raise OFBerichtFehler(f"{feld} muss eine ganze Zahl >= {minimum} sein")
    return wert


def wahrheitswert(wert: Any, feld: str) -> bool:
    if not isinstance(wert, bool):
        raise OFBerichtFehler(f"{feld} muss true oder false sein")
    return wert


def kandidatenschluessel(
    symbol: str, strategie: str, parameter_hash_wert: str,
) -> tuple[str, str, str]:
    return symbol.strip().upper(), strategie.strip(), parameter_hash_wert.strip()


def entwicklungsbindung_sha256(bindung: Any, bezeichnung: str) -> str:
    """Liest und prüft die SHA-256-Bindung an den Entwicklungsbericht."""
    if not isinstance(bindung, Mapping):
        raise OFBerichtFehler(f"{bezeichnung} muss ein Objekt sein")
    entwicklung = bindung.get("entwicklung")
    if not isinstance(entwicklung, Mapping):
        raise OFBerichtFehler(
            f"{bezeichnung}.entwicklung fehlt oder ist kein Objekt"
        )
    wert = text(
        entwicklung.get("sha256"), f"{bezeichnung}.entwicklung.sha256"
    ).lower()
    if len(wert) != 64 or any(z not in "0123456789abcdef" for z in wert):
        raise OFBerichtFehler(
            f"{bezeichnung}.entwicklung.sha256 muss ein SHA-256-Hexwert sein"
        )
    return wert


def pruefe_gewinner_vollstaendigkeit(
    gesehen: set[tuple[str, str, str]],
    gewinner_index: Mapping[tuple[str, str, str], dict[str, Any]],
    bezeichnung: str,
) -> None:
    """Jeder Entwicklungsgewinner muss im Holdout-Bericht genau einmal stehen."""
    fehlend = sorted(
        (g for schluessel, g in gewinner_index.items() if schluessel not in gesehen),
        key=lambda g: (
            g["symbol"], g["familie"], g["variante"],
            g["strategie"], g["parameter_hash"],
        ),
    )
    if not fehlend:
        return
    anzeige = ", ".join(f"{g['symbol']} {g['variante']}" for g in fehlend[:5])
    rest = "" if len(fehlend) <= 5 else f" und {len(fehlend) - 5} weitere"
    zahl = (
        "1 Entwicklungsgewinner fehlt"
        if len(fehlend) == 1
        else f"{len(fehlend)} Entwicklungsgewinner fehlen"
    )
    raise OFBerichtFehler(
        f"{bezeichnung} unvollständig: {zahl} ({anzeige}{rest})"
    )


def lade_json_mit_sha(pfad: str | Path, bezeichnung: str) -> tuple[Any, str]:
    datei = Path(pfad)
    try:
        roh_bytes = datei.read_bytes()
    except OSError as fehler:
        raise OFBerichtFehler(
            f"{bezeichnung} nicht lesbar: {datei}: {fehler}"
        ) from fehler
    sha256 = hashlib.sha256(roh_bytes).hexdigest()
    try:
        inhalt = roh_bytes.decode("utf-8")
    except UnicodeError as fehler:
        raise OFBerichtFehler(
            f"{bezeichnung} ist kein UTF-8: {datei}: {fehler}"
        ) from fehler
    try:
        daten = json.loads(inhalt)
    except (ValueError, TypeError) as fehler:
        raise OFBerichtFehler(
            f"{bezeichnung} enthält kein gültiges JSON: {datei}: {fehler}"
        ) from fehler
    return daten, sha256


def lade_json(pfad: str | Path, bezeichnung: str) -> Any:
    return lade_json_mit_sha(pfad, bezeichnung)[0]


def entwicklungsgewinner(bericht: Any) -> list[dict[str, Any]]:
    if not isinstance(bericht, Mapping):
        raise OFBerichtFehler("Entwicklungsbericht muss ein Objekt sein")
    if bericht.get("schema") != SCHEMA_ENTWICKLUNG:
        raise OFBerichtFehler(
            f"Entwicklungsbericht hat nicht das Schema {SCHEMA_ENTWICKLUNG}"
        )
    kandidaten = bericht.get("kandidaten")
    if not isinstance(kandidaten, list):
        raise OFBerichtFehler(
            "Entwicklungsbericht enthält keine Liste kandidaten"
        )

    gewinner: list[dict[str, Any]] = []
    gesehen: set[tuple[str, str, str]] = set()
    gesehen_kandidaten: set[tuple[str, str, str]] = set()
    for index, roh in enumerate(kandidaten):
        if not isinstance(roh, Mapping):
            raise OFBerichtFehler(f"kandidaten[{index}] muss ein Objekt sein")
        bestanden = roh.get("entwicklung_bestanden") is True
        if not (bestanden and roh.get("finaler_parameter")):
            continue

        symbol = text(roh.get("symbol"), f"kandidaten[{index}].symbol").upper()
        familie = text(roh.get("familie"), f"kandidaten[{index}].familie")
        if familie not in FAMILIEN:
            raise OFBerichtFehler(
                f"kandidaten[{index}].familie {familie!r} ist keine OF-Familie"
            )
        strategie = text(roh.get("strategie"), f"kandidaten[{index}].strategie")
        if strategie != STRATEGIEN_JE_FAMILIE[familie]:
            raise OFBerichtFehler(
                f"kandidaten[{index}]: Strategie {strategie!r} passt nicht zu {familie}"
            )
        variante = text(roh.get("variante"), f"kandidaten[{index}].variante")
        parameter_hash_wert = text(
            roh.get("parameter_hash"), f"kandidaten[{index}].parameter_hash"
        )
        finaler_parameter = roh.get("finaler_parameter")
        if not isinstance(finaler_parameter, Mapping):
            raise OFBerichtFehler(
                f"kandidaten[{index}].finaler_parameter muss ein Objekt sein"
            )
        try:
            erwarteter_hash = parameter_hash(finaler_parameter)
        except (TypeError, ValueError) as fehler:
            raise OFBerichtFehler(
                f"kandidaten[{index}].finaler_parameter ist nicht serialisierbar"
            ) from fehler
        if parameter_hash_wert != erwarteter_hash:
            raise OFBerichtFehler(
                f"kandidaten[{index}]: parameter_hash passt nicht zum finaler_parameter "
                f"({symbol} {variante})"
            )
        registrierung_id = ganzzahl(
            roh.get("registrierung_id"), f"kandidaten[{index}].registrierung_id",
            minimum=1,
        )
        schluessel = kandidatenschluessel(symbol, strategie, parameter_hash_wert)
        kandidat = (symbol, familie, variante)
        if schluessel in gesehen or kandidat in gesehen_kandidaten:
            raise OFBerichtFehler(
                f"Entwicklungsgewinner doppelt: {symbol} {variante}"
            )
        gesehen.add(schluessel)
        gesehen_kandidaten.add(kandidat)

        parameter = roh.get("parameter")
        gewinner.append({
            "schluessel": schluessel,
            "symbol": symbol,
            "familie": familie,
            "strategie": strategie,
            "variante": variante,
            "parameter": dict(parameter) if isinstance(parameter, Mapping) else None,
            "finaler_parameter": dict(finaler_parameter),
            "parameter_hash": parameter_hash_wert,
            "registrierung_id": registrierung_id,
            "entwicklungs_kostenbedingung_2x_4x_8x_erfuellt": (
                roh.get("kosten_bedingung_2x_4x_8x_erfuellt") is True
            ),
        })
    return gewinner
