"""Familienbestätigung OF-1/OF-2 nach § 7: nur lesende Auswertung.

Die Regeln stehen in ``docs/PRAEREGISTRIERUNG-OF-1.md`` und
``docs/PRAEREGISTRIERUNG-OF-2.md``, Abschnitt 7, sowie in
``docs/EVIDENZ-SCHEMA.md``, Abschnitt 6.3.

Das Modul liest ausschliesslich JSON-Berichte. Es öffnet keinen Holdout,
keine Kerzen und keine Datenbank und schreibt keine Datei. Je Familie zählt
es:

* ``n``: Entwicklungsgewinner mit genau einer protokollierten
  Holdout-Öffnung (Kandidaten mit 0 Holdout-Trades zählen mit),
* ``k``: davon Kandidaten mit bestandenen Richter-Gates **und** bestandener
  Gebührenbedingung 2×/4×/8×.

Die Familienbestätigung verlangt mindestens 10 verschiedene Symbole mit
einem solchen Kandidaten, eine Bestehensquote ``k/n >= 5 %`` und eine untere
95-%-Wilson-Grenze ``>= 2,5 %``. Es gibt keine gemeinsame Quote über beide
Familien. Ein Holdout-Ergebnisbericht muss jeden Entwicklungsgewinner genau
einmal nennen; bei der Dateiauswertung wird zusätzlich seine SHA-256-Bindung
an den Entwicklungsbericht geprüft.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .of_berichte import (
    FAMILIEN,
    MINDEST_HOLDOUT_TRADES,
    OFBerichtFehler,
    SCHEMA_HOLDOUT,
    entwicklungsbindung_sha256,
    entwicklungsgewinner,
    ganzzahl,
    kandidatenschluessel,
    lade_json,
    lade_json_mit_sha,
    pruefe_gewinner_vollstaendigkeit,
    text,
    wahrheitswert,
)

SCHEMA = "familienbestaetigung.v1"

MINDEST_SYMBOLE = 10
MINDEST_QUOTE_PROZENT = 5
MINDEST_QUOTE = MINDEST_QUOTE_PROZENT / 100.0
MINDEST_WILSON = 0.025
WILSON_Z = 1.959963984540054
KOSTEN_FAKTOREN = (2.0, 4.0, 8.0)

FamilienbestaetigungFehler = OFBerichtFehler


def wilson_untergrenze(k: int, n: int) -> float | None:
    """Untere 95-%-Wilson-Grenze nach § 7; ``None`` ohne Holdout-Zahlen.

    ``k`` ist die Zahl der bestandenen, ``n`` die Zahl der geöffneten
    Kandidaten. Die Formel und ``z`` sind unverändert aus der
    Präregistrierung übernommen. Bei ``n = 0`` bleibt der Wert leer; es wird
    keine Quote und keine Grenze geschätzt.
    """
    k = ganzzahl(k, "k")
    n = ganzzahl(n, "n")
    if k > n:
        raise FamilienbestaetigungFehler("k darf nicht grösser als n sein")
    if n == 0:
        return None
    p = k / n
    z2 = WILSON_Z * WILSON_Z
    nenner = 1.0 + z2 / n
    mitte = (p + z2 / (2.0 * n)) / nenner
    halb = (
        WILSON_Z
        / nenner
        * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n))
    )
    return max(0.0, mitte - halb)


def _pruefe_entwicklungsbindung(
    holdout: Mapping[str, Any], entwicklung_sha256: str,
) -> None:
    erwartet = entwicklungsbindung_sha256(
        holdout.get("bindung"), "Holdout-Ergebnisbericht.bindung"
    )
    if erwartet != entwicklung_sha256.strip().lower():
        raise FamilienbestaetigungFehler(
            "Holdout-Ergebnisbericht.bindung.entwicklung.sha256 passt nicht "
            "zum Entwicklungsbericht"
        )


def _holdout_ergebnisse(
    holdout: Any,
    gewinner_index: Mapping[tuple[str, str, str], dict[str, Any]],
    *,
    entwicklung_sha256: str | None = None,
) -> dict[tuple[str, str, str], dict[str, Any]]:
    if holdout is None:
        return {}
    if not isinstance(holdout, Mapping):
        raise FamilienbestaetigungFehler(
            "Holdout-Ergebnisbericht muss ein Objekt sein"
        )
    if holdout.get("schema") != SCHEMA_HOLDOUT:
        raise FamilienbestaetigungFehler(
            f"Holdout-Ergebnisbericht hat nicht das Schema {SCHEMA_HOLDOUT}"
        )
    eintraege = holdout.get("kandidaten")
    if not isinstance(eintraege, list):
        raise FamilienbestaetigungFehler(
            "Holdout-Ergebnisbericht enthält keine Liste kandidaten"
        )
    if entwicklung_sha256 is not None:
        _pruefe_entwicklungsbindung(holdout, entwicklung_sha256)
    elif "bindung" in holdout:
        raise FamilienbestaetigungFehler(
            "Holdout-Ergebnisbericht.bindung kann ohne erwartete "
            "Entwicklung-SHA-256 nicht geprüft werden"
        )

    ergebnisse: dict[tuple[str, str, str], dict[str, Any]] = {}
    for index, roh in enumerate(eintraege):
        if not isinstance(roh, Mapping):
            raise FamilienbestaetigungFehler(
                f"Holdout-Kandidat[{index}] muss ein Objekt sein"
            )
        symbol = text(roh.get("symbol"), f"Holdout-Kandidat[{index}].symbol").upper()
        strategie = text(
            roh.get("strategie"), f"Holdout-Kandidat[{index}].strategie"
        )
        parameter_hash_wert = text(
            roh.get("parameter_hash"), f"Holdout-Kandidat[{index}].parameter_hash"
        )
        schluessel = kandidatenschluessel(symbol, strategie, parameter_hash_wert)
        if schluessel not in gewinner_index:
            raise FamilienbestaetigungFehler(
                "Holdout-Kandidat ist kein Entwicklungsgewinner: "
                f"{symbol} {strategie} {parameter_hash_wert}"
            )
        if schluessel in ergebnisse:
            raise FamilienbestaetigungFehler(
                f"Holdout-Kandidat doppelt: {symbol} {strategie} {parameter_hash_wert}"
            )

        oeffnungen = ganzzahl(
            roh.get("holdout_oeffnungen"),
            f"Holdout-Kandidat[{index}].holdout_oeffnungen",
        )
        bestanden = wahrheitswert(
            roh.get("holdout_bestanden"),
            f"Holdout-Kandidat[{index}].holdout_bestanden",
        )
        kosten_ok = wahrheitswert(
            roh.get("kosten_bedingung_2x_4x_8x_erfuellt"),
            f"Holdout-Kandidat[{index}].kosten_bedingung_2x_4x_8x_erfuellt",
        )
        if oeffnungen == 0 and (bestanden or kosten_ok):
            raise FamilienbestaetigungFehler(
                f"Holdout-Kandidat[{index}] hat ein Ergebnis ohne Holdout-Öffnung"
            )
        if "holdout_trades" in roh:
            trades = ganzzahl(
                roh.get("holdout_trades"),
                f"Holdout-Kandidat[{index}].holdout_trades",
            )
            if trades < MINDEST_HOLDOUT_TRADES and bestanden:
                raise FamilienbestaetigungFehler(
                    f"Holdout-Kandidat[{index}] hat {trades} Holdout-Trades "
                    f"(weniger als {MINDEST_HOLDOUT_TRADES}), aber bestandene Gates"
                )

        ergebnisse[schluessel] = {
            "holdout_oeffnungen": oeffnungen,
            "holdout_bestanden": bestanden,
            "kosten_bedingung_2x_4x_8x_erfuellt": kosten_ok,
        }
    pruefe_gewinner_vollstaendigkeit(
        set(ergebnisse), gewinner_index, "Holdout-Ergebnisbericht"
    )
    return ergebnisse


def auswerten(
    entwicklungsbericht: Mapping[str, Any],
    holdout_ergebnisse: Any = None,
    *,
    entwicklung_sha256: str | None = None,
) -> dict[str, Any]:
    """Wertet die Familienbestätigung nach § 7 nur aus den Berichten aus.

    ``entwicklungsbericht`` ist der Bericht aus ``scripts/of_entwicklung.py``.
    ``holdout_ergebnisse`` ist entweder ``None`` oder ein Berichtsobjekt mit
    ``schema`` und ``kandidaten``. Jeder Kandidat nennt ``symbol``,
    ``strategie``, ``parameter_hash``,
    ``holdout_oeffnungen``, ``holdout_bestanden`` und
    ``kosten_bedingung_2x_4x_8x_erfuellt``. Der Bericht muss jeden
    Entwicklungsgewinner genau einmal enthalten. Ist ``entwicklung_sha256``
    gesetzt, muss seine ``bindung.entwicklung.sha256`` dazu passen. Ein
    gebundener Bericht ohne erwartete SHA-256 wird abgelehnt. Ohne
    Holdout-Ergebnisse bleibt ``n = 0``; es wird nichts geschätzt.
    """
    gewinner = entwicklungsgewinner(entwicklungsbericht)
    gewinner_index = {g["schluessel"]: g for g in gewinner}
    ergebnisse = _holdout_ergebnisse(
        holdout_ergebnisse, gewinner_index,
        entwicklung_sha256=entwicklung_sha256,
    )

    familien: list[dict[str, Any]] = []
    for familie in FAMILIEN:
        eigene = sorted(
            (g for g in gewinner if g["familie"] == familie),
            key=lambda g: (g["symbol"], g["variante"], g["strategie"], g["parameter_hash"]),
        )
        details: list[dict[str, Any]] = []
        mehrfach: list[dict[str, Any]] = []
        symbole_bestanden: set[str] = set()
        n = 0
        k = 0
        for g in eigene:
            ergebnis = ergebnisse.get(g["schluessel"])
            oeffnungen = 0 if ergebnis is None else ergebnis["holdout_oeffnungen"]
            bestanden = None if ergebnis is None else ergebnis["holdout_bestanden"]
            kosten_ok = (
                None if ergebnis is None
                else ergebnis["kosten_bedingung_2x_4x_8x_erfuellt"]
            )
            in_n = oeffnungen == 1
            in_k = bool(in_n and bestanden is True and kosten_ok is True)
            if in_n:
                n += 1
            if in_k:
                k += 1
                symbole_bestanden.add(g["symbol"])
            if oeffnungen > 1:
                mehrfach.append({
                    "symbol": g["symbol"],
                    "variante": g["variante"],
                    "strategie": g["strategie"],
                    "parameter_hash": g["parameter_hash"],
                    "holdout_oeffnungen": oeffnungen,
                })
            details.append({
                "symbol": g["symbol"],
                "variante": g["variante"],
                "strategie": g["strategie"],
                "parameter": g["parameter"],
                "parameter_hash": g["parameter_hash"],
                "registrierung_id": g["registrierung_id"],
                "entwicklungs_kostenbedingung_2x_4x_8x_erfuellt": (
                    g["entwicklungs_kostenbedingung_2x_4x_8x_erfuellt"]
                ),
                "holdout_oeffnungen": oeffnungen,
                "in_n": in_n,
                "holdout_bestanden": bestanden,
                "kosten_bedingung_2x_4x_8x_erfuellt": kosten_ok,
                "in_k": in_k,
            })

        quote = None if n == 0 else k / n
        wilson = wilson_untergrenze(k, n) if n > 0 else None
        bedingungen = {
            "mindestens_10_symbole": len(symbole_bestanden) >= MINDEST_SYMBOLE,
            "bestehensquote_mindestens_5_prozent": (
                n > 0 and k * 100 >= MINDEST_QUOTE_PROZENT * n
            ),
            "wilson_mindestens_2_5_prozent": (
                wilson is not None and wilson >= MINDEST_WILSON
            ),
        }
        bestaetigt = bool(n > 0 and all(bedingungen.values()))
        if n == 0 and mehrfach:
            status = "protokollverletzung"
        elif n == 0:
            status = "keine_holdout_zahlen"
        elif bestaetigt:
            status = "bestaetigt"
        else:
            status = "nicht_bestaetigt"

        familien.append({
            "familie": familie,
            "entwicklungsgewinner": len(eigene),
            "n": n,
            "k": k,
            "symbole_bestanden": len(symbole_bestanden),
            "bestehensquote": quote,
            "wilson_untergrenze": wilson,
            "bedingungen": bedingungen,
            "bestaetigt": bestaetigt,
            "status": status,
            "protokollverletzung": bool(mehrfach),
            "mehrfach_geoeffnete_kandidaten": mehrfach,
            "kandidaten": details,
        })

    zusammenfassung = {
        "familien": len(familien),
        "bestaetigt": sum(1 for f in familien if f["bestaetigt"]),
        "nicht_bestaetigt": sum(
            1 for f in familien if f["status"] == "nicht_bestaetigt"
        ),
        "keine_holdout_zahlen": sum(
            1 for f in familien if f["status"] == "keine_holdout_zahlen"
        ),
        "protokollverletzung": sum(
            1 for f in familien if f["status"] == "protokollverletzung"
        ),
        "entwicklungsgewinner": len(gewinner),
        "n": sum(f["n"] for f in familien),
        "k": sum(f["k"] for f in familien),
        "mehrfach_geoeffnete_kandidaten": sum(
            len(f["mehrfach_geoeffnete_kandidaten"]) for f in familien
        ),
    }
    return {
        "schema": SCHEMA,
        "read_only": True,
        "holdout_durch_auswertung_geoeffnet": False,
        "schwellen": {
            "mindest_symbole": MINDEST_SYMBOLE,
            "mindest_quote": MINDEST_QUOTE,
            "mindest_wilson_untergrenze": MINDEST_WILSON,
            "wilson_z": WILSON_Z,
            "kosten_faktoren": list(KOSTEN_FAKTOREN),
        },
        "zusammenfassung": zusammenfassung,
        "familien": familien,
    }


def bericht(
    entwicklung_pfad: str | Path,
    holdout_pfad: str | Path | None = None,
) -> dict[str, Any]:
    """Liest die JSON-Berichte nur lesend und wertet § 7 aus.

    Es wird kein Holdout geöffnet und keine Datei geschrieben. Die
    SHA-256-Bindung des Holdout-Berichts an den Entwicklungsbericht wird
    geprüft. Ohne ``holdout_pfad`` werden keine Holdout-Ergebnisse angenommen;
    dann ist ``n = 0``.
    """
    entwicklung, entwicklung_sha = lade_json_mit_sha(
        entwicklung_pfad, "Entwicklungsbericht"
    )
    holdout = None
    if holdout_pfad is not None:
        holdout = lade_json(holdout_pfad, "Holdout-Ergebnisbericht")
    return auswerten(
        entwicklung, holdout, entwicklung_sha256=entwicklung_sha,
    )
