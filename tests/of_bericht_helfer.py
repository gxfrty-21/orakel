"""Gemeinsame Testdaten für die OF-Berichtstests (kein Holdout, keine DB)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from orakel.holdout import parameter_hash
from orakel.of_berichte import SCHEMA_ENTWICKLUNG, STRATEGIEN_JE_FAMILIE


def parameter(familie: str, variante: str) -> dict[str, Any]:
    if familie == "OF-1":
        return {"L": int(variante.rsplit("L", 1)[1])}
    return {"profil_fenster": int(variante.rsplit("N", 1)[1]), "zone_atr": 0.75}


def gewinner(
    symbol: str,
    familie: str = "OF-1",
    variante: str = "OF-1-L20",
    *,
    registrierung_id: int = 1,
    entwicklung_bestanden: bool = True,
    finaler_parameter: Any = ...,
) -> dict[str, Any]:
    parameter_wert = parameter(familie, variante)
    if finaler_parameter is ...:
        finaler_parameter = dict(parameter_wert)
    hash_parameter = (
        finaler_parameter
        if isinstance(finaler_parameter, Mapping) and finaler_parameter
        else parameter_wert
    )
    return {
        "symbol": symbol,
        "familie": familie,
        "strategie": STRATEGIEN_JE_FAMILIE[familie],
        "variante": variante,
        "parameter": dict(parameter_wert),
        "finaler_parameter": finaler_parameter,
        "parameter_hash": parameter_hash(hash_parameter),
        "registrierung_id": registrierung_id,
        "entwicklung_bestanden": entwicklung_bestanden,
        "kosten_bedingung_2x_4x_8x_erfuellt": True,
    }


def entwicklungsbericht(kandidaten: list[dict[str, Any]]) -> dict[str, Any]:
    return {"schema": SCHEMA_ENTWICKLUNG, "kandidaten": kandidaten}
