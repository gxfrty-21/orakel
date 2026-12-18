"""Experiment- und Evidenzregister je Kandidat.

Die Regeln stehen in ``docs/EVIDENZ-SCHEMA.md``, Abschnitt 9. Das Register
friert je Kandidat (Symbol, Strategie, Parameter-Hash) die Validierungs-Gates
und ein Holdout-Budget ein und verbindet sie mit den bereits gespeicherten
Evidenzstufen:

* Holdout-Öffnungen (``holdout_zugriffe``),
* Schattenbuch (``schatten_kandidaten``),
* Paper-Nachweis (``paper_nachweis``).

Das Modul ändert weder die Richter-Regeln noch die Paper-Sperre, keine Order,
keine Auswahl, keine Risikogrenze und ``order_freigabe``. Es schreibt nur
eine neue, unveränderliche Zeile in ``experimente``; der Bericht schreibt
keine Anwendungszeile. Die Gates werden als Momentaufnahme aus dem ganzen
Abschnitt ``[validierung]`` gespeichert und bei jeder Auswertung gegen die
aktuelle Konfiguration verglichen.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import sqlite3
from datetime import datetime
from typing import Any, Mapping

from .config import holdout_grenze_parsen
from .holdout import parameter_hash
from .kern.data import ZEITRAHMEN
from .kern.db import Facts, jetzt

SCHEMA = "experimentregister.v1"
GATES_SCHEMA = "experiment-gates.v1"

# Pflichtschwellen aus ``config.toml [validierung]``. Zusätzliche Schlüssel
# desselben Abschnitts werden mit eingefroren, damit ein später ergänztes Gate
# nicht stillschweigend ungeprüft bleibt.
GATE_SCHLUESSEL = (
    "train_anteil",
    "walk_forward_fenster",
    "holdout_anteil",
    "min_fold_bars",
    "min_fold_profitabel",
    "min_train_trades",
    "min_walk_forward_trades",
    "min_holdout_trades",
    "monte_carlo_laeufe",
    "zufallslaeufe",
    "min_profit_factor",
    "min_sharpe",
    "max_drawdown_oos_pct",
    "min_robustheit",
    "max_zufall_p",
)


def _json_text(daten: Mapping[str, Any]) -> str:
    """Kanonische JSON-Form: sortierte Schlüssel, feste Trenner, UTF-8."""
    return json.dumps(
        dict(daten), ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )


def gates_aus_config(cfg: Any) -> dict[str, Any]:
    """Momentaufnahme aller Gates aus ``cfg['validierung']``.

    Fehlt eine Pflichtschwelle oder ist ein Wert weder eine endliche Zahl noch
    eine gültige feste Holdout-Grenze (``holdout_grenze`` als Datum
    ``JJJJ-MM-TT``), ist die Registrierung ungültig. Zusätzliche numerische
    Schlüssel werden mit aufgenommen und damit ebenfalls eingefroren und
    verglichen.
    """
    try:
        quelle = cfg["validierung"]
    except (KeyError, TypeError) as fehler:
        raise ValueError("Konfiguration enthält keinen Abschnitt [validierung]") from fehler
    if not isinstance(quelle, Mapping):
        raise ValueError("Konfiguration [validierung] ist kein Objekt")
    fehlend = [key for key in GATE_SCHLUESSEL if key not in quelle]
    if fehlend:
        raise ValueError(
            "Validierungs-Gates unvollständig: " + ", ".join(fehlend)
        )
    werte: dict[str, Any] = {"schema": GATES_SCHEMA}
    for key in sorted(quelle):
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Gate-Schlüssel müssen nicht leer sein")
        wert = quelle[key]
        if key == "holdout_grenze":
            try:
                if holdout_grenze_parsen(wert) is None:
                    raise ValueError
            except ValueError as fehler:
                raise ValueError(
                    "Validierungs-Gate holdout_grenze muss ein gültiges Datum "
                    "im Format JJJJ-MM-TT sein"
                ) from fehler
            werte[key] = wert
            continue
        if isinstance(wert, bool) or not isinstance(wert, (int, float)):
            raise ValueError(f"Validierungs-Gate {key} muss eine Zahl sein")
        if not math.isfinite(float(wert)):
            raise ValueError(f"Validierungs-Gate {key} muss endlich sein")
        werte[key] = wert
    return werte


def gates_hash(gates: Mapping[str, Any]) -> str:
    """SHA-256 über den kanonisch sortierten Gates-Block."""
    return hashlib.sha256(_json_text(gates).encode("utf-8")).hexdigest()


def normalisiere_parameter(parameter: Any) -> tuple[dict[str, Any], str]:
    """Prüft die Kandidatenparameter und liefert sie kanonisch sortiert."""
    if not isinstance(parameter, Mapping):
        raise ValueError("Parameter müssen ein JSON-Objekt sein")
    daten: dict[str, Any] = {}
    for key, wert in parameter.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Parameterschlüssel müssen nicht leer sein")
        if key != key.strip():
            raise ValueError("Parameterschlüssel dürfen keine Rand-Leerzeichen haben")
        if wert is None or isinstance(wert, (bool, str)):
            daten[key] = wert
        elif isinstance(wert, (int, float)):
            if isinstance(wert, float) and not math.isfinite(wert):
                raise ValueError(f"Parameter {key} muss endlich sein")
            daten[key] = wert
        else:
            raise ValueError(f"Parameter {key} muss ein einfacher Wert sein")
    if not daten:
        raise ValueError("Parameter fehlen; ein Kandidat braucht gewählte Parameter")
    sortiert = {key: daten[key] for key in sorted(daten)}
    return sortiert, _json_text(sortiert)


def paper_schluessel(strategie: str, parameter: Mapping[str, Any]) -> str:
    """Paper-Schlüssel wie ``Strategie.schluessel``: ``name|k=v,k2=v2``."""
    return f"{strategie}|{','.join(f'{k}={parameter[k]}' for k in sorted(parameter))}"


def _parse_wert(text: str) -> Any:
    """Liest einen Parameterwert aus einem Paper-Schlüssel, sonst Text."""
    try:
        wert = json.loads(text)
    except (TypeError, ValueError):
        try:
            wert = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            return text
    if wert is None or isinstance(wert, (bool, str, int, float)):
        return wert
    return text


def parameter_aus_paper_schluessel(
    schluessel: str, strategie: str,
) -> dict[str, Any] | None:
    """Liest ``name|k=v`` und die ältere Form ``name|k=v|k2=v2``.

    Die ältere Form kommt in gespeicherten Tests und Paper-Trades vor. Nicht
    lesbare oder doppelte Schlüssel liefern ``None``; es wird nichts geraten.
    """
    text = str(schluessel or "").strip()
    teile = text.split("|")
    if len(teile) < 2 or teile[0].strip() != strategie:
        return None
    parameter: dict[str, Any] = {}
    for abschnitt in teile[1:]:
        for paar in abschnitt.split(","):
            if "=" not in paar:
                return None
            key, roh = paar.split("=", 1)
            key = key.strip()
            if not key or key in parameter:
                return None
            parameter[key] = _parse_wert(roh.strip())
    return parameter or None


def _zeit(wert: Any) -> datetime | None:
    if isinstance(wert, datetime):
        zeit = wert
    else:
        try:
            zeit = datetime.fromisoformat(str(wert))
        except (TypeError, ValueError):
            return None
    if zeit.tzinfo is None:
        return None
    return zeit


def _json_objekt(text: Any) -> dict[str, Any] | None:
    try:
        daten = json.loads(str(text))
    except (TypeError, ValueError):
        return None
    return daten if isinstance(daten, dict) else None


def _kandidat_schluessel(
    symbol: Any, strategie: Any, parameter_hash_wert: Any,
) -> tuple[str, str, str]:
    return (
        str(symbol or "").strip().upper(),
        str(strategie or "").strip(),
        str(parameter_hash_wert or "").strip(),
    )


def _zeilen_kandidat(zeile: Mapping[str, Any]) -> tuple[str, str, str]:
    return _kandidat_schluessel(
        zeile["symbol"], zeile["strategie"], zeile["parameter_hash"],
    )


def registriere(
    db: Facts,
    cfg: Any,
    *,
    symbol: str,
    strategie: str,
    parameter: Any,
    holdout_budget: int,
    zeitrahmen: str = "M15",
    titel: str = "",
    hypothese: str = "",
) -> dict[str, Any]:
    """Registriert ein Experiment und friert Gates sowie Holdout-Budget ein.

    Ein Kandidat ist ``(symbol, strategie, parameter_hash)``. Eine zweite
    Registrierung desselben Kandidaten wird abgelehnt; die gespeicherte Zeile
    ist unveränderlich. Vorhandene Evidenz wird nicht verändert. Liegt sie
    zeitlich vor der Registrierung, weist der Bericht das Experiment als
    ``evidenz_vor_registrierung`` aus. ``zeitrahmen`` ist beschreibend und
    nicht Teil der Kandidatenidentität.
    """
    symbol_text = str(symbol or "").strip().upper()
    strategie_text = str(strategie or "").strip()
    if not symbol_text:
        raise ValueError("symbol fehlt")
    if not strategie_text:
        raise ValueError("strategie fehlt")
    if "|" in strategie_text:
        raise ValueError("strategie ist der Name ohne Paper-Schlüssel")
    rahmen = str(zeitrahmen or "M15").strip().upper()
    if rahmen not in ZEITRAHMEN:
        raise ValueError(f"Unbekannter Zeitrahmen: {zeitrahmen!r}")
    werte, parameter_text = normalisiere_parameter(parameter)
    ph = parameter_hash(werte)
    if isinstance(holdout_budget, bool) or not isinstance(holdout_budget, int):
        raise ValueError("holdout_budget muss eine ganze Zahl sein")
    if holdout_budget < 0:
        raise ValueError("holdout_budget muss mindestens 0 sein")
    budget = holdout_budget
    gates = gates_aus_config(cfg)
    gh = gates_hash(gates)
    try:
        experiment_id = db.experiment_anlegen(
            angelegt_am=jetzt(),
            symbol=symbol_text,
            strategie=strategie_text,
            parameter=parameter_text,
            parameter_hash=ph,
            paper_schluessel=paper_schluessel(strategie_text, werte),
            zeitrahmen=rahmen,
            titel=str(titel or "").strip(),
            hypothese=str(hypothese or "").strip(),
            gates=_json_text(gates),
            gates_hash=gh,
            holdout_budget=budget,
        )
    except sqlite3.IntegrityError as fehler:
        raise ValueError("Für diesen Kandidaten ist bereits ein Experiment registriert.") from fehler
    gespeichert = db.experiment(experiment_id)
    if gespeichert is None:
        raise ValueError("Registrierung wurde nicht gespeichert")
    return _formatiere(db, gespeichert, gates_aktuell=gh)


def _paper_passt(eintrag: Mapping[str, Any], experiment: Mapping[str, Any]) -> bool:
    symbol, strategie, ph = _zeilen_kandidat(experiment)
    if _kandidat_schluessel(
        eintrag.get("symbol"), eintrag.get("strategie"), "",
    )[:2] != (symbol, strategie):
        return False
    schluessel = str(eintrag.get("schluessel") or "").strip()
    if schluessel == experiment["paper_schluessel"]:
        return True
    parameter = parameter_aus_paper_schluessel(schluessel, strategie)
    return parameter is not None and parameter_hash(parameter) == ph


def _papier_zeile(eintrag: Mapping[str, Any]) -> dict[str, Any]:
    grenzen = _json_objekt(eintrag.get("grenzen"))
    lesbar = None
    if grenzen is not None:
        try:
            lesbar = {"a": float(grenzen["a"]), "b": float(grenzen["b"])}
        except (KeyError, TypeError, ValueError):
            lesbar = None
    llr = eintrag.get("llr")
    return {
        "id": int(eintrag["id"]),
        "registriert_am": str(eintrag.get("registriert_am") or ""),
        "strategie": str(eintrag.get("strategie") or ""),
        "schluessel": str(eintrag.get("schluessel") or ""),
        "symbol": str(eintrag.get("symbol") or ""),
        "hypothese": str(eintrag.get("hypothese") or ""),
        "alpha": float(eintrag.get("alpha") or 0.0),
        "beta": float(eintrag.get("beta") or 0.0),
        "mindest_effekt": float(eintrag.get("mindest_effekt") or 0.0),
        "min_trades": int(eintrag.get("min_trades") or 0),
        "min_monate": int(eintrag.get("min_monate") or 0),
        "sigma": float(eintrag.get("sigma") or 0.0),
        "grenzen": lesbar,
        "teststatistik": str(eintrag.get("teststatistik") or "SPRT"),
        "llr": None if llr is None else float(llr),
        "trades": int(eintrag.get("trades") or 0),
        "abgeschlossen_am": eintrag.get("abgeschlossen_am") or None,
        "status": str(eintrag.get("status") or "unklar"),
        "entscheidung": str(eintrag.get("entscheidung") or ""),
        "begruendung": str(eintrag.get("begruendung") or ""),
    }


def _holdout_zeile(eintrag: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": int(eintrag["id"]),
        "validierung_id": eintrag.get("validierung_id"),
        "lauf": str(eintrag.get("lauf") or ""),
        "symbol": str(eintrag.get("symbol") or ""),
        "strategie": str(eintrag.get("strategie") or ""),
        "parameter_hash": str(eintrag.get("parameter_hash") or ""),
        "daten_fingerabdruck": str(eintrag.get("daten_fingerabdruck") or ""),
        "zweck": str(eintrag.get("zweck") or ""),
        "zeit": str(eintrag.get("zeit") or ""),
        "ergebnis": str(eintrag.get("ergebnis") or ""),
        "grund": str(eintrag.get("grund") or ""),
    }


def _schatten_zeile(eintrag: Mapping[str, Any]) -> dict[str, Any]:
    parameter = _json_objekt(eintrag.get("parameter"))
    kennzahlen = _json_objekt(eintrag.get("kennzahlen"))
    return {
        "id": int(eintrag["id"]),
        "validierung_id": eintrag.get("validierung_id"),
        "herkunft": str(eintrag.get("herkunft") or ""),
        "eingefroren_am": str(eintrag.get("eingefroren_am") or ""),
        "symbol": str(eintrag.get("symbol") or ""),
        "strategie": str(eintrag.get("strategie") or ""),
        "zeitrahmen": str(eintrag.get("zeitrahmen") or ""),
        "parameter": parameter or {},
        "parameter_hash": str(eintrag.get("parameter_hash") or ""),
        "strategie_version": str(eintrag.get("strategie_version") or ""),
        "daten_fingerabdruck": str(eintrag.get("daten_fingerabdruck") or ""),
        "daten_bis": str(eintrag.get("daten_bis") or ""),
        "urteil": str(eintrag.get("urteil") or ""),
        "status": str(eintrag.get("status") or ""),
        "trades": int(eintrag.get("trades") or 0),
        "kennzahlen": kennzahlen or {},
        "benchmark_pct": eintrag.get("benchmark_pct"),
        "begruendung": str(eintrag.get("begruendung") or ""),
        "ausgewertet_am": eintrag.get("ausgewertet_am") or None,
    }


def _passende_evidenz(
    db: Facts, eintrag: Mapping[str, Any],
    evidenz: tuple[
        list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]],
    ] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    ziel = _zeilen_kandidat(eintrag)
    if evidenz is None:
        holdout_quelle = db.holdout_zugriffe()
        schatten_quelle = db.schatten_kandidaten()
        paper_quelle = db.paper_nachweis_liste()
    else:
        holdout_quelle, schatten_quelle, paper_quelle = evidenz
    holdout = [zeile for zeile in holdout_quelle
               if _zeilen_kandidat(zeile) == ziel]
    schatten = [zeile for zeile in schatten_quelle
                if _zeilen_kandidat(zeile) == ziel]
    paper = [zeile for zeile in paper_quelle if _paper_passt(zeile, eintrag)]
    return holdout, schatten, paper


def _pruefung(
    eintrag: Mapping[str, Any],
    *,
    gates_aktuell: str,
    holdout: list[dict[str, Any]],
    schatten: list[dict[str, Any]],
    paper: list[dict[str, Any]],
) -> dict[str, Any]:
    gates = _json_objekt(eintrag.get("gates")) or {}
    gespeicherter_hash = str(eintrag.get("gates_hash") or "")
    gates_robust = bool(gates) and gates_hash(gates) == gespeicherter_hash
    gates_unveraendert = gates_robust and gates_aktuell == gespeicherter_hash
    budget = int(eintrag.get("holdout_budget") or 0)

    anfang = _zeit(eintrag.get("angelegt_am"))
    zeitpunkte = [
        _zeit(zeit_text)
        for zeit_text in (
            [z.get("zeit") for z in holdout]
            + [z.get("eingefroren_am") for z in schatten]
            + [z.get("registriert_am") for z in paper]
        )
    ]
    nicht_lesbar = any(zeit is None for zeit in zeitpunkte)
    if anfang is None or nicht_lesbar:
        vorab = False
    else:
        vorab = all(anfang <= zeit for zeit in zeitpunkte if zeit is not None)

    budget_ueberschritten = len(holdout) > budget
    gruende: list[dict[str, str]] = []
    if not gates_robust:
        gruende.append({
            "code": "gates_beschaedigt",
            "text": "Gespeicherte Gates stimmen nicht zu ihrem Hash; Registrierung gesperrt.",
        })
    elif not gates_unveraendert:
        gruende.append({
            "code": "gates_geaendert",
            "text": "Die aktuellen Validierungs-Gates weichen von den eingefrorenen Gates ab.",
        })
    if budget_ueberschritten:
        gruende.append({
            "code": "holdout_budget_ueberschritten",
            "text": (
                f"Holdout {len(holdout)} Oeffnungen ueber Budget {budget}; "
                "das Experiment ist gesperrt."
            ),
        })
    if nicht_lesbar:
        gruende.append({
            "code": "evidenzzeit_nicht_lesbar",
            "text": "Mindestens ein Evidenzzeitstempel ist nicht lesbar; Vorab-Pruefung gesperrt.",
        })
    elif not vorab:
        gruende.append({
            "code": "evidenz_vor_registrierung",
            "text": "Mindestens ein Evidenznachweis entstand vor der Registrierung.",
        })
    return {
        "gates": gates,
        "gates_hash": gespeicherter_hash,
        "budget": budget,
        "gates_robust": gates_robust,
        "gates_unveraendert": gates_unveraendert,
        "budget_ueberschritten": budget_ueberschritten,
        "vorab": vorab,
        "gruende": gruende,
        "gueltig": not gruende,
    }


def _formatiere(
    db: Facts, eintrag: Mapping[str, Any], *, gates_aktuell: str,
    evidenz: tuple[
        list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]],
    ] | None = None,
) -> dict[str, Any]:
    """Formt eine Registerzeile mit Evidenz und Prüfung für Bericht/CLI."""
    holdout, schatten, paper = _passende_evidenz(db, eintrag, evidenz)
    pruefung = _pruefung(
        eintrag, gates_aktuell=gates_aktuell,
        holdout=holdout, schatten=schatten, paper=paper,
    )
    budget = pruefung["budget"]
    parameter = _json_objekt(eintrag.get("parameter")) or {}
    return {
        "id": int(eintrag["id"]),
        "angelegt_am": str(eintrag.get("angelegt_am") or ""),
        "symbol": str(eintrag.get("symbol") or ""),
        "strategie": str(eintrag.get("strategie") or ""),
        "parameter": parameter,
        "parameter_hash": str(eintrag.get("parameter_hash") or ""),
        "paper_schluessel": str(eintrag.get("paper_schluessel") or ""),
        "zeitrahmen": str(eintrag.get("zeitrahmen") or ""),
        "titel": str(eintrag.get("titel") or ""),
        "hypothese": str(eintrag.get("hypothese") or ""),
        "gates": pruefung["gates"],
        "gates_hash": pruefung["gates_hash"],
        "holdout_budget": budget,
        "status": "gueltig" if pruefung["gueltig"] else "gesperrt",
        "pruefung": {
            "gates_unveraendert": pruefung["gates_unveraendert"],
            "gates_hash_gueltig": pruefung["gates_robust"],
            "holdout_budget_ok": not pruefung["budget_ueberschritten"],
            "vorab_ok": pruefung["vorab"],
            "gueltig": pruefung["gueltig"],
            "gruende": pruefung["gruende"],
        },
        "holdout": {
            "budget": budget,
            "oeffnungen": len(holdout),
            "rest": max(budget - len(holdout), 0),
            "ueberschritten": pruefung["budget_ueberschritten"],
            "eintraege": [_holdout_zeile(zeile) for zeile in holdout],
        },
        "schattenbuch": {
            "kandidaten": len(schatten),
            "status": {
                "offen": sum(1 for z in schatten if z.get("status") == "offen"),
                "weiter": sum(1 for z in schatten if z.get("status") == "weiter"),
                "fertig": sum(1 for z in schatten if z.get("status") == "fertig"),
                "ohne_parameter": sum(
                    1 for z in schatten if z.get("status") == "ohne_parameter"
                ),
            },
            "eintraege": [_schatten_zeile(zeile) for zeile in schatten],
        },
        "paper_nachweis": {
            "nachweise": len(paper),
            "eintraege": [_papier_zeile(zeile) for zeile in paper],
        },
    }


def _nicht_registriert(
    experimente: list[dict[str, Any]],
    holdout: list[dict[str, Any]],
    schatten: list[dict[str, Any]],
    paper: list[dict[str, Any]],
) -> dict[str, int]:
    """Zählt Evidenzzeilen ohne passendes registriertes Experiment."""
    kandidaten = {_zeilen_kandidat(eintrag) for eintrag in experimente}

    def zaehle(zeilen: list[dict[str, Any]]) -> int:
        return sum(
            1 for zeile in zeilen if _zeilen_kandidat(zeile) not in kandidaten
        )

    return {
        "holdout_oeffnungen": zaehle(holdout),
        "schatten_kandidaten": zaehle(schatten),
        "paper_nachweise": sum(
            1 for zeile in paper
            if not any(_paper_passt(zeile, eintrag) for eintrag in experimente)
        ),
    }


def bericht(db: Facts, cfg: Any) -> dict[str, Any]:
    """Liefert den Registerbericht je Kandidat; schreibt keine Anwendungszeile."""
    aktuell = jetzt()
    gates_aktuell = gates_hash(gates_aus_config(cfg))
    rohe_experimente = db.experimente()
    holdout = db.holdout_zugriffe()
    schatten = db.schatten_kandidaten()
    paper = db.paper_nachweis_liste()
    evidenz = (holdout, schatten, paper)
    experimente = [
        _formatiere(db, eintrag, gates_aktuell=gates_aktuell, evidenz=evidenz)
        for eintrag in rohe_experimente
    ]
    return {
        "schema": SCHEMA,
        "erstellt": aktuell,
        "schreibt": "keine Anwendungszeile (ausstehende Migrationen kann das Oeffnen anwenden)",
        "hinweis": (
            "Experiment- und Evidenzregister: Gates und Holdout-Budget sind bei "
            "der Registrierung eingefroren. Der Bericht verbindet "
            "Holdout-Oeffnungen, Schattenbuch und Paper-Nachweis je Kandidat. "
            "Das Holdout-Budget sperrt keine Holdout-Oeffnung im Richter- oder "
            "Protokollpfad; es bewertet die Registrierung. Der Bericht aendert "
            "keine Richter-Regel, keine Order, keine Auswahl, keine Grenze und "
            "nicht order_freigabe."
        ),
        "gates_aktuell": gates_aktuell,
        "experimente": experimente,
        "nicht_registriert": _nicht_registriert(
            rohe_experimente, holdout, schatten, paper,
        ),
        "zusammenfassung": {
            "experimente": len(experimente),
            "gueltig": sum(1 for e in experimente if e["status"] == "gueltig"),
            "gesperrt": sum(1 for e in experimente if e["status"] == "gesperrt"),
            "holdout_budget": sum(e["holdout_budget"] for e in experimente),
            "holdout_oeffnungen": sum(e["holdout"]["oeffnungen"] for e in experimente),
            "budget_ueberschreitungen": sum(
                1 for e in experimente if e["holdout"]["ueberschritten"]
            ),
            "evidenz_vor_registrierung": sum(
                1 for e in experimente
                if any(g["code"] == "evidenz_vor_registrierung"
                       for g in e["pruefung"]["gruende"])
            ),
            "schatten_kandidaten": sum(
                e["schattenbuch"]["kandidaten"] for e in experimente
            ),
            "paper_nachweise": sum(
                e["paper_nachweis"]["nachweise"] for e in experimente
            ),
        },
    }
