"""Erzeuger für den Holdout-Ergebnisbericht OF-1/OF-2 (nur JSON).

Der Erzeuger baut den Bericht ``paper-testplan-of-holdout-ergebnisse.v1`` aus
zwei JSON-Eingaben:

* dem gebundenen Entwicklungsbericht aus ``scripts/of_entwicklung.py``
  (``paper-testplan-of-entwicklung-walk-forward.v1``),
* einem Rohdatenbericht der Holdout-Auswertung
  (``paper-testplan-of-holdout-rohdaten.v1``) mit den bereits ermittelten
  Richter- und Kostenergebnissen je Kandidat.

Das Modul öffnet keinen Holdout, keine Kerzen, keine Datenbank und ruft
``pruefe_holdout`` nicht auf. Es rechnet nur die Kennzahlen des Berichts aus
den gelieferten Rohdaten und validiert sie fail-closed. Fehlende Rohdaten
werden nicht erfunden; der Rohdatenbericht muss jeden Entwicklungsgewinner
genau einmal nennen. Für Kandidaten ohne genau eine Holdout-Öffnung werden
keine Ergebnisse übernommen.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .of_berichte import (
    MINDEST_HOLDOUT_TRADES,
    OFBerichtFehler,
    SCHEMA_HOLDOUT,
    entwicklungsgewinner,
    entwicklungsbindung_sha256,
    ganzzahl,
    kandidatenschluessel,
    lade_json_mit_sha,
    pruefe_gewinner_vollstaendigkeit,
    text,
    wahrheitswert,
)

SCHEMA = SCHEMA_HOLDOUT
SCHEMA_ROH = "paper-testplan-of-holdout-rohdaten.v1"
KOSTEN_FAKTOREN = (2, 4, 8)
ERLAUBTE_KOSTEN_FAKTOREN = (1, *KOSTEN_FAKTOREN)

HoldoutErgebnisFehler = OFBerichtFehler


def _zahl(wert: Any, feld: str, *, minimum: float | None = None) -> float:
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise HoldoutErgebnisFehler(f"{feld} muss eine Zahl sein")
    zahl = float(wert)
    if not math.isfinite(zahl):
        raise HoldoutErgebnisFehler(f"{feld} muss endlich sein")
    if minimum is not None and zahl < minimum:
        raise HoldoutErgebnisFehler(f"{feld} muss >= {minimum} sein")
    return zahl


def _stand(stand: str | None) -> str:
    if stand is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return text(stand, "stand")


def gebuehren_gedeckt(netto: float, gebuehren: float) -> bool:
    """Gebührenbedingung einer Kostenstufe (Gebührendeckung, nicht Positivität).

    Verwendet dieselbe bindende Prüfung wie der Richter und der
    Entwicklungs-Kostentest in ``scripts/of_entwicklung.py``:
    ``gebuehren < |netto| + 1e-9``. Das ist die Gebührendeckung; ein positives
    Netto wird an dieser Stelle nicht zusätzlich verlangt. Die Rohwerte werden
    nicht gerundet.
    """
    return float(gebuehren) < abs(float(netto)) + 1e-9


def _holdout_block(roh: Any, index: int) -> tuple[bool, int]:
    if not isinstance(roh, Mapping):
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].holdout fehlt oder ist kein Objekt"
        )
    bestanden = wahrheitswert(
        roh.get("bestanden"), f"Rohdaten[{index}].holdout.bestanden"
    )
    gruende = roh.get("gruende")
    if not isinstance(gruende, list) or any(not isinstance(g, str) for g in gruende):
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].holdout.gruende muss eine Textliste sein"
        )
    if bestanden and gruende:
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].holdout: bestanden=true trotz gruende"
        )
    if not bestanden and not gruende:
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].holdout: bestanden=false ohne gruende"
        )
    kennzahlen = roh.get("kennzahlen")
    if not isinstance(kennzahlen, Mapping):
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].holdout.kennzahlen fehlt oder ist kein Objekt"
        )
    trades = ganzzahl(
        kennzahlen.get("trades"),
        f"Rohdaten[{index}].holdout.kennzahlen.trades",
    )
    if bestanden and trades < MINDEST_HOLDOUT_TRADES:
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].holdout: bestandene Gates mit {trades} "
            f"Holdout-Trades (weniger als {MINDEST_HOLDOUT_TRADES})"
        )
    return bestanden, trades


def _kosten_bedingung(roh: Any, index: int) -> tuple[list[dict[str, Any]], bool]:
    if not isinstance(roh, list) or not roh:
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].kosten_stress fehlt oder ist leer"
        )
    je_faktor: dict[int, dict[str, Any]] = {}
    for stufe_index, stufe in enumerate(roh):
        feld = f"Rohdaten[{index}].kosten_stress[{stufe_index}]"
        if not isinstance(stufe, Mapping):
            raise HoldoutErgebnisFehler(f"{feld} muss ein Objekt sein")
        faktor = _zahl(stufe.get("faktor"), f"{feld}.faktor", minimum=0.0)
        faktor_int = int(round(faktor))
        if abs(faktor - faktor_int) > 1e-9:
            raise HoldoutErgebnisFehler(f"{feld}.faktor muss ganzzahlig sein")
        if faktor_int not in ERLAUBTE_KOSTEN_FAKTOREN:
            raise HoldoutErgebnisFehler(
                f"{feld}.faktor {faktor_int} ist nicht erlaubt"
            )
        if faktor_int in je_faktor:
            raise HoldoutErgebnisFehler(f"{feld}.faktor {faktor_int} doppelt")
        holdout = stufe.get("holdout")
        if not isinstance(holdout, Mapping):
            raise HoldoutErgebnisFehler(f"{feld}.holdout fehlt oder ist kein Objekt")
        trades = ganzzahl(holdout.get("trades"), f"{feld}.holdout.trades")
        netto = _zahl(holdout.get("netto"), f"{feld}.holdout.netto")
        gebuehren = _zahl(
            holdout.get("gebuehren"), f"{feld}.holdout.gebuehren", minimum=0.0
        )
        je_faktor[faktor_int] = {
            "faktor": float(faktor_int),
            "trades": trades,
            "netto": netto,
            "gebuehren": gebuehren,
            "gebuehren_gedeckt": gebuehren_gedeckt(netto, gebuehren),
        }
    fehlend = [f for f in KOSTEN_FAKTOREN if f not in je_faktor]
    if fehlend:
        raise HoldoutErgebnisFehler(
            f"Rohdaten[{index}].kosten_stress fehlt fuer Faktor {fehlend[0]}x"
        )
    details = [je_faktor[f] for f in KOSTEN_FAKTOREN]
    return details, all(d["gebuehren_gedeckt"] for d in details)


def _roh_eintraege(
    rohdaten: Mapping[str, Any],
    gewinner_index: Mapping[tuple[str, str, str], dict[str, Any]],
) -> list[dict[str, Any]]:
    kandidaten = rohdaten.get("kandidaten")
    if not isinstance(kandidaten, list):
        raise HoldoutErgebnisFehler(
            "Rohdatenbericht enthält keine Liste kandidaten"
        )

    eintraege: list[dict[str, Any]] = []
    gesehen: set[tuple[str, str, str]] = set()
    for index, roh in enumerate(kandidaten):
        if not isinstance(roh, Mapping):
            raise HoldoutErgebnisFehler(f"Rohdaten[{index}] muss ein Objekt sein")
        symbol = text(roh.get("symbol"), f"Rohdaten[{index}].symbol").upper()
        strategie = text(roh.get("strategie"), f"Rohdaten[{index}].strategie")
        parameter_hash_wert = text(
            roh.get("parameter_hash"), f"Rohdaten[{index}].parameter_hash"
        )
        schluessel = kandidatenschluessel(symbol, strategie, parameter_hash_wert)
        gewinner = gewinner_index.get(schluessel)
        if gewinner is None:
            raise HoldoutErgebnisFehler(
                "Rohdaten-Kandidat ist kein Entwicklungsgewinner: "
                f"{symbol} {strategie} {parameter_hash_wert}"
            )
        if schluessel in gesehen:
            raise HoldoutErgebnisFehler(
                f"Rohdaten-Kandidat doppelt: {symbol} {strategie} {parameter_hash_wert}"
            )
        gesehen.add(schluessel)

        registrierung_id = ganzzahl(
            roh.get("registrierung_id"),
            f"Rohdaten[{index}].registrierung_id",
            minimum=1,
        )
        if registrierung_id != gewinner["registrierung_id"]:
            raise HoldoutErgebnisFehler(
                f"Rohdaten[{index}].registrierung_id {registrierung_id} passt "
                f"nicht zu {gewinner['registrierung_id']} ({symbol})"
            )
        oeffnungen = ganzzahl(
            roh.get("holdout_oeffnungen"),
            f"Rohdaten[{index}].holdout_oeffnungen",
        )
        holdout = roh.get("holdout")
        kosten_roh = roh.get("kosten_stress")
        if oeffnungen == 1:
            bestanden, trades = _holdout_block(holdout, index)
            kosten_details, kosten_ok = _kosten_bedingung(kosten_roh, index)
        else:
            if holdout not in (None, {}):
                raise HoldoutErgebnisFehler(
                    f"Rohdaten[{index}]: Ergebnis bei {oeffnungen} "
                    "Holdout-Öffnungen (genau eine erwartet)"
                )
            if kosten_roh not in (None, []):
                raise HoldoutErgebnisFehler(
                    f"Rohdaten[{index}]: Kostenstress bei {oeffnungen} "
                    "Holdout-Öffnungen (genau eine erwartet)"
                )
            bestanden = False
            trades = 0
            kosten_ok = False
            kosten_details = []

        eintraege.append({
            "symbol": gewinner["symbol"],
            "familie": gewinner["familie"],
            "variante": gewinner["variante"],
            "strategie": gewinner["strategie"],
            "parameter": gewinner["parameter"],
            "parameter_hash": gewinner["parameter_hash"],
            "registrierung_id": gewinner["registrierung_id"],
            "holdout_oeffnungen": oeffnungen,
            "holdout_trades": trades,
            "holdout_bestanden": bestanden,
            "kosten_bedingung_2x_4x_8x_erfuellt": kosten_ok,
            "kosten_stress": kosten_details,
        })
    pruefe_gewinner_vollstaendigkeit(
        gesehen, gewinner_index, "Rohdatenbericht"
    )
    eintraege.sort(
        key=lambda e: (
            e["symbol"], e["familie"], e["variante"],
            e["strategie"], e["parameter_hash"],
        )
    )
    return eintraege


def erzeuge_bericht(
    entwicklungsbericht: Mapping[str, Any],
    rohdaten: Mapping[str, Any],
    *,
    stand: str | None = None,
    bindung: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Baut den Holdout-Ergebnisbericht aus Entwicklungs- und Rohdaten.

    Es wird weder ein Holdout geöffnet noch eine Datei geschrieben. Die
    Rohdaten müssen jeden Entwicklungsgewinner genau einmal nennen und je
    Kandidat die passenden Richter- und Kostenstress-Ergebnisse enthalten;
    fehlende, doppelte oder widersprüchliche Angaben führen zu
    ``HoldoutErgebnisFehler``. Eine übergebene ``bindung`` muss eine gültige
    SHA-256-Bindung an den Entwicklungsbericht enthalten.
    """
    if not isinstance(rohdaten, Mapping):
        raise HoldoutErgebnisFehler("Rohdatenbericht muss ein Objekt sein")
    if rohdaten.get("schema") != SCHEMA_ROH:
        raise HoldoutErgebnisFehler(
            f"Rohdatenbericht hat nicht das Schema {SCHEMA_ROH}"
        )

    gewinner = entwicklungsgewinner(entwicklungsbericht)
    gewinner_index = {g["schluessel"]: g for g in gewinner}
    kandidaten = _roh_eintraege(rohdaten, gewinner_index)

    zusammenfassung = {
        "entwicklungsgewinner": len(gewinner),
        "kandidaten": len(kandidaten),
        "holdout_oeffnungen": sum(k["holdout_oeffnungen"] for k in kandidaten),
        "genau_eine_oeffnung": sum(
            1 for k in kandidaten if k["holdout_oeffnungen"] == 1
        ),
        "keine_oeffnung": sum(
            1 for k in kandidaten if k["holdout_oeffnungen"] == 0
        ),
        "mehrfach_geoeffnet": sum(
            1 for k in kandidaten if k["holdout_oeffnungen"] > 1
        ),
        "richter_gates_bestanden": sum(
            1 for k in kandidaten if k["holdout_bestanden"] is True
        ),
        "kosten_bedingung_2x_4x_8x_erfuellt": sum(
            1 for k in kandidaten
            if k["kosten_bedingung_2x_4x_8x_erfuellt"] is True
        ),
        "beide_bedingungen_erfuellt": sum(
            1 for k in kandidaten
            if k["holdout_bestanden"] is True
            and k["kosten_bedingung_2x_4x_8x_erfuellt"] is True
        ),
    }
    bericht: dict[str, Any] = {
        "schema": SCHEMA,
        "stand": _stand(stand),
        "status": "holdout_ergebnisse_of_erzeugt",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
        },
        "erzeuger": {
            "holdout_durch_erzeuger_geoeffnet": False,
            "nur_json": True,
            "keine_db": True,
            "keine_preise": True,
            "keine_order": True,
        },
        "zusammenfassung": zusammenfassung,
        "kandidaten": kandidaten,
    }
    if bindung is not None:
        entwicklungsbindung_sha256(bindung, "bindung")
        bericht["bindung"] = dict(bindung)
    return bericht


def bericht_aus_dateien(
    entwicklung_pfad: str | Path,
    roh_pfad: str | Path,
    *,
    stand: str | None = None,
) -> dict[str, Any]:
    """Liest Entwicklungs- und Rohdatenbericht nur lesend und erzeugt den Bericht."""
    entwicklung, entwicklung_sha = lade_json_mit_sha(
        entwicklung_pfad, "Entwicklungsbericht"
    )
    roh, roh_sha = lade_json_mit_sha(roh_pfad, "Rohdatenbericht")
    bindung = {
        "entwicklung": {
            "pfad": str(Path(entwicklung_pfad)),
            "sha256": entwicklung_sha,
        },
        "rohdaten": {
            "pfad": str(Path(roh_pfad)),
            "sha256": roh_sha,
        },
    }
    return erzeuge_bericht(entwicklung, roh, stand=stand, bindung=bindung)


def schreibe_bericht(pfad: str | Path, bericht: Mapping[str, Any]) -> str:
    """Schreibt den Bericht atomar als JSON und liefert den Text zurück."""
    ziel = Path(pfad)
    inhalt = json.dumps(bericht, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    tmp = ziel.with_name(ziel.name + ".tmp")
    try:
        tmp.write_text(inhalt, encoding="utf-8")
        tmp.replace(ziel)
    finally:
        if tmp.exists():
            tmp.unlink()
    return inhalt
