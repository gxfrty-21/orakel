#!/usr/bin/env python3
"""Registriert OF-1/OF-2 und rechnet den Entwicklungs-Walk-Forward versiegelt.

Das Werkzeug bindet die OF-Praeregistrierungen, das A-Fenster-Manifest, das
UTC-Profil, das Umrechnungsmanifest, den Qualitaetsbericht, ``config.toml``
und den gebundenen Setup-Bericht. Es kennt zwei ausdrueckliche Schritte:

``--registrieren``
    Legt je Symbol und den drei gebundenen Varianten jeder Familie eine echte,
    unveraenderliche Zeile in ``experimente`` an (559 x 3 x 2 = 3.354), jeweils
    mit ``holdout_budget = 1``, Zeitrahmen ``H1`` und Status ``gueltig``. Die
    Gates werden unveraendert aus ``config.toml`` eingefroren.

``--walk-forward``
    Rechnet nur auf der O-post-Entwicklung bis 31.12.2023 den unveraenderten
    Richter-Walk-Forward fuer jeden registrierten Kandidaten (Symbol x Variante,
    559 x 6 = 3.354) mit genau dieser festen Variante. Die Robustheitspruefung
    vergleicht dabei mit den beiden anderen Varianten derselben Familie. Die
    Dateien werden zeilenweise nur bis zur ersten Holdout-Kerze gelesen; von
    dieser bleibt ausschliesslich der Zeitstempel als leere Grenzmarke. Es wird
    kein Holdout-Preis geladen, ``pruefe_holdout`` nicht aufgerufen, keine
    Order angelegt und keine V-Ergebnis verwendet.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import multiprocessing
import re
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for _pfad in (str(ROOT), str(ROOT / "scripts")):
    if _pfad not in sys.path:
        sys.path.insert(0, _pfad)

import level_reentry_pruefung as lr  # noqa: E402
import of_setup_haeufigkeit as of  # noqa: E402
import stufe1_datenversion as dv  # noqa: E402
from orakel.config import Config, RisikoGrenzen, load_config  # noqa: E402
from orakel.experimente import (  # noqa: E402
    bericht as register_bericht,
    gates_aus_config,
    gates_hash,
    normalisiere_parameter,
    paper_schluessel as register_paper_schluessel,
    registriere,
)
from orakel.holdout import parameter_hash  # noqa: E402
from orakel.kern.backtest import backtest  # noqa: E402
from orakel.kern.db import Facts, jetzt  # noqa: E402
from orakel.kern.judge import (  # noqa: E402
    _aggregiere,
    _robustheit,
    aufteilung,
    beurteile_walk_forward,
)
from orakel.kern.strategies import Strategie, of_strategien  # noqa: E402
from orakel.strategiebericht import KOSTEN_FAKTOREN  # noqa: E402

SCHEMA_REGISTRIERUNG = "paper-testplan-of-experimentregistrierung.v1"
SCHEMA_WFO = "paper-testplan-of-entwicklung-walk-forward.v1"
STANDARD_AUSGABE = "artifacts/paper-testplan"
REG_JSON = "of-experimentregistrierung.json"
REG_SHA = "of-experimentregistrierung.sha256"
WFO_JSON = "of-entwicklung-walk-forward.json"
WFO_MD = "of-entwicklung-walk-forward.md"
WFO_SHA = "of-entwicklung-walk-forward.sha256"
SETUP_REL = "artifacts/paper-testplan/of-setup-haeufigkeit-entwicklung.json"
SETUP_SHA = "3e4302f123cad978549cae90a40636f419fa4da02e4e4e921e3a0c79b485867a"
PRUEF_GRENZE = "2023-12-31"
CUTOFF_TS = "2024-01-01T00:00:00Z"
CUTOFF_KLARTEXT = "2024-01-01 00:00:00"
KANDIDATEN_GESAMT = 559 * 3 * 2
WFO_GESAMT = 559 * 6
FAMILIEN = ("OF-1", "OF-2")
STRATEGIEN_JE_FAMILIE = {"OF-1": "of1_sweep", "OF-2": "of2_lvn"}
VERFAHREN_HOLDOUT = (
    "Nur O-post-Entwicklung bis 31.12.2023. Die erste Holdout-Kerze je Datei "
    "liefert ausschliesslich ihren Zeitstempel als leere Grenzmarke; Holdout-"
    "Preise werden weder geladen noch an den Richter gegeben. Seite B und der "
    "alte 8-Symbol-Holdout bleiben unberuehrt; alle Holdout-Felder bleiben leer."
)


def _sha256(pfad: Path) -> str:
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def _lies_json(pfad: Path) -> dict[str, Any]:
    try:
        roh = json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar oder kein gueltiges JSON: {fehler}") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    return roh


def _rel_pfad(pfad: Path, root: Path) -> str:
    try:
        return Path(pfad).resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        return Path(pfad).as_posix()


def variantenliste() -> list[dict[str, Any]]:
    """Die sechs gebundenen Varianten in fester Reihenfolge."""
    varianten: list[dict[str, Any]] = []
    for name, lookback in of.OF1_VARIANTEN:
        varianten.append({
            "variante": name,
            "familie": "OF-1",
            "strategie": "of1_sweep",
            "parameter": {"L": int(lookback)},
        })
    for name, fenster, zone in of.OF2_VARIANTEN:
        varianten.append({
            "variante": name,
            "familie": "OF-2",
            "strategie": "of2_lvn",
            "parameter": {"profil_fenster": int(fenster), "zone_atr": float(zone)},
        })
    return varianten


def kandidatenliste(
    symbole: list[str], protokolle: dict[str, Any],
) -> list[dict[str, Any]]:
    """Baut die 3.354 Registrierungskandidaten (Symbol x Variante)."""
    if len(symbole) != of.UNIVERSUM_ANZAHL or len(set(symbole)) != len(symbole):
        raise SystemExit("OF: Symbolliste ist nicht das gebundene 559er-Universum")
    if symbole != sorted(symbole):
        raise SystemExit("OF: Symbolliste ist nicht sortiert")
    hypothesen = {
        "OF-1": str(protokolle["of1"].get("hypothese") or ""),
        "OF-2": str(protokolle["of2"].get("hypothese") or ""),
    }
    kandidaten: list[dict[str, Any]] = []
    for symbol in symbole:
        for variante in variantenliste():
            kandidaten.append({
                "symbol": str(symbol).upper(),
                "strategie": variante["strategie"],
                "familie": variante["familie"],
                "variante": variante["variante"],
                "parameter": dict(variante["parameter"]),
                "titel": variante["variante"],
                "hypothese": hypothesen[variante["familie"]],
                "zeitrahmen": "H1",
                "holdout_budget": 1,
            })
    return kandidaten


def _pruefe_setup_bericht(setup: dict[str, Any], symbole: list[str]) -> None:
    if setup.get("schema") != of.SCHEMA:
        raise SystemExit("OF-Setup-Bericht: unerwartetes Schema")
    if setup.get("status") != "setup_haeufigkeit_entwicklung_erhoben":
        raise SystemExit("OF-Setup-Bericht: Status weicht ab")
    paper = setup.get("paper") or {}
    for flag, soll in (
        ("paper_only", True), ("order_freigabe", False), ("keine_order", True),
        ("kein_broker", True), ("kein_pruefe_holdout", True),
        ("config_unveraendert", True),
    ):
        if paper.get(flag) is not soll:
            raise SystemExit(f"OF-Setup-Bericht: paper.{flag} weicht ab")
    if paper.get("order_freigabe") is not False:
        raise SystemExit("OF-Setup-Bericht: Paper-Sperre verletzt")
    zusammenfassung = setup.get("zusammenfassung") or {}
    if zusammenfassung.get("nur_entwicklung") is not True:
        raise SystemExit("OF-Setup-Bericht: zusammenfassung.nur_entwicklung weicht ab")
    for flag in (
        "o_pre_ausgewertet", "holdout_geoeffnet", "a_fenster_beruehrt",
        "seite_b_beruehrt", "alter_holdout_verwendet", "v_ergebnisse_gelesen",
        "v_ergebnisse_als_filter_verwendet", "pnl_gerechnet",
        "experiment_register_beruehrt", "pruefe_holdout_aufgerufen", "order",
    ):
        if bool(zusammenfassung.get(flag)) is not False:
            raise SystemExit(f"OF-Setup-Bericht: zusammenfassung.{flag} weicht ab")
    fenster = setup.get("fenster") or {}
    if (fenster.get("a_fenster") or {}).get("zeilen_geparst") != 0:
        raise SystemExit("OF-Setup-Bericht: A-Fenster-Zeilen weichen ab")
    if (fenster.get("a_fenster") or {}).get("geoeffnet") is not False:
        raise SystemExit("OF-Setup-Bericht: A-Fenster geoeffnet")
    if (fenster.get("o_pre") or {}).get("geparst") is not False:
        raise SystemExit("OF-Setup-Bericht: O-pre geparst")
    varianten = setup.get("varianten") or {}
    for variante in variantenliste():
        eintrag = varianten.get(variante["variante"])
        if not isinstance(eintrag, dict):
            raise SystemExit(f"OF-Setup-Bericht: Variante {variante['variante']} fehlt")
        if eintrag.get("familie") != variante["familie"]:
            raise SystemExit(f"OF-Setup-Bericht: Familie {variante['variante']} weicht ab")
        if eintrag.get("parameter") != variante["parameter"]:
            raise SystemExit(f"OF-Setup-Bericht: Parameter {variante['variante']} weichen ab")
        if eintrag.get("machbar") is not True or eintrag.get("status") != "machbar":
            raise SystemExit(f"OF-Setup-Bericht: Variante {variante['variante']} ist nicht machbar")
    s_symbols = [str(s.get("symbol")) for s in (setup.get("symbole") or []) if isinstance(s, dict)]
    if s_symbols != symbole:
        raise SystemExit("OF-Setup-Bericht: Symbolliste weicht von der Praeregistrierung ab")
    bindung = setup.get("bindung") or {}
    if (bindung.get("praeregistrierung_of1") or {}).get("sha256") != of.OF1_SHA:
        raise SystemExit("OF-Setup-Bericht: OF-1-Bindung weicht ab")
    if (bindung.get("praeregistrierung_of2") or {}).get("sha256") != of.OF2_SHA:
        raise SystemExit("OF-Setup-Bericht: OF-2-Bindung weicht ab")
    if (bindung.get("config") or {}).get("sha256") != of.CONFIG_SHA:
        raise SystemExit("OF-Setup-Bericht: Config-Bindung weicht ab")
    daten = bindung.get("daten") or {}
    if daten.get("dateien_sha256_ok") != of.UNIVERSUM_ANZAHL:
        raise SystemExit("OF-Setup-Bericht: Dateibindung unvollstaendig")
    if not isinstance(daten.get("dev_zeilen_sha256_fingerabdruck"), str):
        raise SystemExit("OF-Setup-Bericht: Datenfingerabdruck fehlt")


def lade_bindungskontext(root: Path = ROOT) -> dict[str, Any]:
    """Prueft alle Bindungen und liefert Protokolle, Manifest und Setup-Stand."""
    bindungen = of.pruefe_bindungen(root)
    manifest_by_symbol, summen_universum = of.pruefe_manifest_und_universum(root, bindungen)
    setup_pfad = root / SETUP_REL
    if not setup_pfad.is_file():
        raise SystemExit(
            f"OF-Setup-Bericht fehlt: {SETUP_REL}; zuerst scripts/of_setup_haeufigkeit.py ausfuehren"
        )
    if _sha256(setup_pfad) != SETUP_SHA:
        raise SystemExit(
            f"OF-Setup-Bericht weicht von der gebundenen Fassung ab ({_sha256(setup_pfad)} statt {SETUP_SHA})"
        )
    setup = _lies_json(setup_pfad)
    symbole = list(bindungen["of1"]["datenbasis"]["universe"]["symbole"])
    _pruefe_setup_bericht(setup, symbole)
    version = dv.lade_datenversion(pfad=root / of.PROFIL_REL)
    if version.name != of.DATENVERSION:
        raise SystemExit("OF: Datenversion ist nicht utc")
    meta: dict[str, dict[str, Any]] = {}
    for symbol in symbole:
        eintrag = manifest_by_symbol[symbol]
        pfad = Path(version.pfad(symbol))
        erwarteter_pfad = (root / of.DATENBASIS_REL / eintrag["datei"]).resolve()
        if pfad.resolve() != erwarteter_pfad:
            raise SystemExit(f"{symbol}: Datenpfad weicht von der gebundenen Seite-A-Datei ab")
        meta[symbol] = {
            "pfad": str(pfad.resolve()),
            "o_post_entwicklung": int(eintrag["o_post_entwicklung"]),
            "o_pre": int(eintrag["o_pre"]),
            "ziel_sha256": str(eintrag["ziel_sha256"]),
            "datei": str(eintrag["datei"]),
        }
    return {
        "bindungen": bindungen,
        "manifest_by_symbol": manifest_by_symbol,
        "summen_universum": summen_universum,
        "setup": setup,
        "symbole": symbole,
        "meta": meta,
    }


def _pruefe_raster(cfg_h1: Config) -> dict[str, Strategie]:
    raster = of_strategien(cfg_h1)
    if set(raster) != set(STRATEGIEN_JE_FAMILIE.values()):
        raise SystemExit("OF: H1-Strategien of1_sweep/of2_lvn sind nicht gebunden")
    for familie, strategie_name in STRATEGIEN_JE_FAMILIE.items():
        erwartet = [
            dict(v["parameter"]) for v in variantenliste()
            if v["familie"] == familie
        ]
        ist = [dict(p) for p in raster[strategie_name].grid]
        if ist != erwartet:
            raise SystemExit(f"OF: Parameterraster {strategie_name} weicht von der Praeregistrierung ab")
    return raster


def _konfigurationen(config_pfad: Path) -> tuple[Config, Config]:
    if _sha256(config_pfad) != of.CONFIG_SHA:
        raise SystemExit("config.toml weicht von der gebundenen Fassung ab")
    cfg_raw = load_config(config_pfad)
    if cfg_raw["paper"].get("order_freigabe") is not False:
        raise SystemExit("Paper-Sperre verletzt: order_freigabe ist nicht false")
    cfg_h1 = lr.h1_config(str(config_pfad))
    if gates_aus_config(cfg_h1) != gates_aus_config(cfg_raw):
        raise SystemExit("H1-Konfiguration aendert die Validierungs-Gates")
    _pruefe_raster(cfg_h1)
    return cfg_raw, cfg_h1


def _db_pfad_bestimmen(cfg: Config, wert: str | None, root: Path) -> Path:
    pfad = Path(wert) if wert else Path(cfg.db_pfad)
    if not pfad.is_absolute():
        pfad = root / pfad
    return pfad


def _registriere_und_pruefe(
    root: Path,
    config_pfad: Path,
    db_pfad: Path,
    ausgabe: Path,
    *,
    ctx: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ctx = ctx or lade_bindungskontext(root)
    cfg_raw, _ = _konfigurationen(config_pfad)
    if not db_pfad.is_file():
        raise SystemExit(f"Datenbank nicht gefunden: {db_pfad}")
    kandidaten = kandidatenliste(ctx["symbole"], ctx["bindungen"])
    for k in kandidaten:
        parameter, ptext = normalisiere_parameter(k["parameter"])
        k["parameter"] = parameter
        k["parameter_text"] = ptext
        k["parameter_hash"] = parameter_hash(parameter)
        k["paper_schluessel"] = register_paper_schluessel(k["strategie"], parameter)
    gates_aktuell = gates_hash(gates_aus_config(cfg_raw))
    db = Facts(db_pfad)
    holdout_vorher = len(db.holdout_zugriffe())
    vorhandene = {(
        str(z["symbol"]).upper(), str(z["strategie"]), str(z["parameter_hash"])
    ): z for z in db.experimente()}
    neu = 0
    vorhanden = 0
    for k in kandidaten:
        key = (k["symbol"], k["strategie"], k["parameter_hash"])
        zeile = vorhandene.get(key)
        if zeile is not None:
            if (
                int(zeile["holdout_budget"]) != 1
                or str(zeile["zeitrahmen"]) != "H1"
                or str(zeile["gates_hash"]) != gates_aktuell
                or str(zeile["paper_schluessel"]) != k["paper_schluessel"]
            ):
                raise SystemExit(f"Vorhandene Registerzeile weicht ab: {key}")
            k["id"] = int(zeile["id"])
            vorhanden += 1
            continue
        eintrag = registriere(
            db, cfg_raw,
            symbol=k["symbol"], strategie=k["strategie"],
            parameter=k["parameter"], holdout_budget=1, zeitrahmen="H1",
            titel=k["titel"], hypothese=k["hypothese"],
        )
        if eintrag.get("status") != "gueltig":
            raise SystemExit(f"Registrierung nicht gueltig: {key}")
        if (
            int(eintrag["holdout_budget"]) != 1
            or eintrag["zeitrahmen"] != "H1"
            or eintrag["gates_hash"] != gates_aktuell
        ):
            raise SystemExit(f"Registrierung nicht gebunden: {key}")
        k["id"] = int(eintrag["id"])
        neu += 1

    bericht = register_bericht(db, cfg_raw)
    geordnet = {}
    for eintrag in bericht["experimente"]:
        key = (
            str(eintrag["symbol"]).upper(), str(eintrag["strategie"]),
            str(eintrag["parameter_hash"]),
        )
        geordnet[key] = eintrag
    erwartete_keys = {
        (k["symbol"], k["strategie"], k["parameter_hash"]) for k in kandidaten
    }
    fehlend = sorted(erwartete_keys - set(geordnet))
    if fehlend:
        raise SystemExit(f"Registerzeilen fehlen: {len(fehlend)}")
    zeilen: list[dict[str, Any]] = []
    for k in kandidaten:
        key = (k["symbol"], k["strategie"], k["parameter_hash"])
        e = geordnet[key]
        if (
            e.get("status") != "gueltig"
            or int(e.get("holdout_budget") or 0) != 1
            or (e.get("pruefung") or {}).get("gates_unveraendert") is not True
            or (e.get("pruefung") or {}).get("gates_hash_gueltig") is not True
            or (e.get("pruefung") or {}).get("holdout_budget_ok") is not True
            or (e.get("pruefung") or {}).get("vorab_ok") is not True
            or int((e.get("holdout") or {}).get("oeffnungen", -1)) != 0
        ):
            raise SystemExit(f"Registerpruefung fehlgeschlagen: {key}")
        zeilen.append({
            "id": int(e["id"]),
            "symbol": e["symbol"],
            "strategie": e["strategie"],
            "familie": k["familie"],
            "variante": k["variante"],
            "parameter": e["parameter"],
            "parameter_hash": e["parameter_hash"],
            "paper_schluessel": e["paper_schluessel"],
            "zeitrahmen": e["zeitrahmen"],
            "titel": e["titel"],
            "hypothese": e["hypothese"],
            "holdout_budget": int(e["holdout_budget"]),
            "holdout_oeffnungen": int(e["holdout"]["oeffnungen"]),
            "gates_hash": e["gates_hash"],
            "status": e["status"],
            "angelegt_am": e["angelegt_am"],
        })
    holdout_nachher = len(db.holdout_zugriffe())
    if holdout_nachher != holdout_vorher:
        raise SystemExit("Holdout-Protokoll hat sich bei der Registrierung geaendert")
    if any(z["holdout_oeffnungen"] != 0 for z in zeilen):
        raise SystemExit("OF-Registerzeile hat Holdout-Oeffnungen")
    je_variante = {v["variante"]: 0 for v in variantenliste()}
    je_familie = {f: 0 for f in FAMILIEN}
    for z in zeilen:
        je_variante[z["variante"]] += 1
        je_familie[z["familie"]] += 1
    werkzeug = Path(__file__).resolve()
    registrierung: dict[str, Any] = {
        "schema": SCHEMA_REGISTRIERUNG,
        "stand": jetzt(),
        "status": "of_experimente_registriert",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
            "holdout_geoeffnet": False,
            "pruefe_holdout_aufgerufen": False,
            "v_ergebnisse_gelesen": False,
            "v_ergebnisse_als_filter_verwendet": False,
            "config_unveraendert": True,
        },
        "bindung": {
            "werkzeug": {"pfad": _rel_pfad(werkzeug, root), "sha256": _sha256(werkzeug)},
            "strategien": {
                "pfad": "orakel/kern/strategies.py",
                "sha256": _sha256(root / "orakel/kern/strategies.py"),
            },
            "praeregistrierung_of1": {"pfad": of.OF1_JSON_REL, "sha256": of.OF1_SHA},
            "praeregistrierung_of2": {"pfad": of.OF2_JSON_REL, "sha256": of.OF2_SHA},
            "a_fenster_manifest": {"pfad": of.A_MANIFEST_REL, "sha256": of.A_MANIFEST_SHA},
            "profil": {"pfad": of.PROFIL_REL, "sha256": of.PROFIL_SHA},
            "manifest": {"pfad": of.MANIFEST_REL, "sha256": of.MANIFEST_SHA},
            "qualitaet": {"pfad": of.QUALITAET_REL, "sha256": of.QUALITAET_SHA},
            "config": {"pfad": of.CONFIG_REL, "sha256": of.CONFIG_SHA},
            "setup_bericht": {"pfad": SETUP_REL, "sha256": SETUP_SHA},
        },
        "registrierung": {
            "db": _rel_pfad(db_pfad, root),
            "kandidaten": len(zeilen),
            "neu": neu,
            "bereits_vorhanden": vorhanden,
            "je_familie": je_familie,
            "je_variante": je_variante,
            "status_gueltig": sum(1 for z in zeilen if z["status"] == "gueltig"),
            "status_gesperrt": sum(1 for z in zeilen if z["status"] != "gueltig"),
            "holdout_budget_je_kandidat": 1,
            "holdout_budget_summe": sum(z["holdout_budget"] for z in zeilen),
            "holdout_oeffnungen": sum(z["holdout_oeffnungen"] for z in zeilen),
            "holdout_zugriffe_db_vorher": holdout_vorher,
            "holdout_zugriffe_db_nachher": holdout_nachher,
            "gates_hash": gates_aktuell,
            "gates_unveraendert": True,
            "zeitrahmen": "H1",
        },
        "registrierungen": zeilen,
    }
    registrierung = of._json_bereinigen(registrierung)
    json_text = json.dumps(
        registrierung, ensure_ascii=False, indent=2, allow_nan=False,
    ) + "\n"
    sha_text = f"{hashlib.sha256(json_text.encode('utf-8')).hexdigest()}  {REG_JSON}\n"
    of._schreibe_artefakte_atomar(
        ausgabe, {REG_JSON: json_text, REG_SHA: sha_text},
    )
    return registrierung


# ---------------------------------------------------------------------------
# Strikt gebundener Entwicklungsleser mit Holdout-Grenzmarke

@dataclass(frozen=True)
class SymbolEntwicklungMitGrenze:
    symbol: str
    ts: tuple[str, ...]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    tick_volume: np.ndarray
    dev_sha256: str
    o_pre_roh_zeilen: int
    erste_ts: str
    letzte_ts: str
    holdout_ab: str
    dev_kerzen: int


def _lies_symbol_entwicklung_mit_grenze(
    pfad: Path,
    *,
    symbol: str,
    erwartete_zeilen: int,
    erwartete_o_pre: int,
    erwarteter_ziel_sha: str,
) -> SymbolEntwicklungMitGrenze:
    """Prueft die volle Dateibindung; parst nur O-post-Entwicklung < 2024.

    Von der ersten Holdout-Kerze wird nur der Zeitstempel gelesen und die Datei
    danach sofort verlassen. Holdout-Preise und -Volumina werden nie geparst.
    """
    pfad = Path(pfad)
    if not pfad.is_file():
        raise SystemExit(f"{symbol}: Datei fehlt: {pfad}")
    ist = _sha256(pfad)
    if ist != erwarteter_ziel_sha:
        raise SystemExit(
            f"{symbol}: Datei-SHA-256 {ist} statt gebundenem Ziel {erwarteter_ziel_sha}"
        )
    ts_liste: list[str] = []
    opens: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    volumina: list[float] = []
    hasher = hashlib.sha256()
    o_pre = 0
    letzter_dev_ts: str | None = None
    erster_dev_ts: str | None = None
    letzte_dev_ts: str | None = None
    holdout_ab_z: str | None = None

    try:
        with gzip.open(pfad, "rt", encoding="utf-8", newline="") as datei:
            kopf = datei.readline().rstrip("\r\n")
            if tuple(kopf.split(",")) != of.SPALTEN:
                raise SystemExit(f"{symbol}: Spalten weichen vom Manifest ab")
            for roh in datei:
                zeile = roh.rstrip("\r\n")
                if not zeile:
                    continue
                if len(zeile) < 20 or zeile[10] != "T":
                    raise SystemExit(f"{symbol}: Zeile ohne gueltigen Zeitstempel vor CUTOFF")
                ts = zeile[:20]
                if ts >= of.CUTOFF:
                    if not of.TS_MUSTER.fullmatch(ts):
                        raise SystemExit(f"{symbol}: Holdout-Grenzzeitstempel ungueltig: {ts!r}")
                    of._parse_ts(ts, symbol)
                    holdout_ab_z = ts
                    break
                if ts < of.O_POST_START:
                    o_pre += 1
                    continue
                teile = zeile.split(",")
                if len(teile) != len(of.SPALTEN):
                    raise SystemExit(f"{symbol}: Zeile mit falscher Spaltenzahl: {ts}")
                if letzter_dev_ts is not None and ts <= letzter_dev_ts:
                    raise SystemExit(f"{symbol}: Entwicklungs-Zeitstempel nicht streng aufsteigend: {ts}")
                of._parse_ts(ts, symbol)
                try:
                    open_ = float(teile[1])
                    high = float(teile[2])
                    low = float(teile[3])
                    close = float(teile[4])
                    tick_volume = float(teile[5])
                    real_volume = float(teile[6])
                    spread = float(teile[7])
                    session_break = int(teile[8])
                except ValueError as fehler:
                    raise SystemExit(f"{symbol}: Entwicklungszeile nicht numerisch: {ts}") from fehler
                werte = (open_, high, low, close, tick_volume, real_volume, spread)
                if not all(math.isfinite(w) for w in werte):
                    raise SystemExit(f"{symbol}: Entwicklungszeile enthaelt nicht endliche Werte: {ts}")
                if close <= 0 or high <= 0 or low <= 0 or open_ <= 0:
                    raise SystemExit(f"{symbol}: Entwicklungszeile enthaelt nichtpositive Preise: {ts}")
                if high < low or not (low <= min(open_, close) and high >= max(open_, close)):
                    raise SystemExit(f"{symbol}: Entwicklungszeile verletzt OHLC-Konsistenz: {ts}")
                if tick_volume < 0 or real_volume < 0 or spread < 0:
                    raise SystemExit(f"{symbol}: Entwicklungszeile enthaelt negatives Volumen: {ts}")
                if session_break not in (0, 1):
                    raise SystemExit(f"{symbol}: session_break ungueltig: {ts}")
                letzter_dev_ts = ts
                if erster_dev_ts is None:
                    erster_dev_ts = ts
                letzte_dev_ts = ts
                ts_liste.append(ts)
                opens.append(open_)
                highs.append(high)
                lows.append(low)
                closes.append(close)
                volumina.append(tick_volume)
                hasher.update((zeile + "\n").encode("utf-8"))
    except OSError as fehler:
        raise SystemExit(f"{symbol}: Datei nicht lesbar: {pfad}: {fehler}") from fehler

    if holdout_ab_z is None:
        raise SystemExit(f"{symbol}: keine Holdout-Grenzkerze gefunden")
    if o_pre != erwartete_o_pre:
        raise SystemExit(
            f"{symbol}: uebersprungene O-pre-Zeilen {o_pre} statt {erwartete_o_pre}"
        )
    if len(closes) != erwartete_zeilen:
        raise SystemExit(
            f"{symbol}: Entwicklungszeilen {len(closes)} statt {erwartete_zeilen}"
        )
    if not closes or erster_dev_ts is None or letzte_dev_ts is None:
        raise SystemExit(f"{symbol}: keine O-post-Entwicklungszeilen geparst")
    if not (of.O_POST_START <= erster_dev_ts <= letzte_dev_ts < of.CUTOFF):
        raise SystemExit(f"{symbol}: Entwicklungs-Zeitgrenzen ausserhalb des Fensters")
    holdout_ab = holdout_ab_z.replace("T", " ").rstrip("Z")
    if holdout_ab < CUTOFF_KLARTEXT or holdout_ab <= letzte_dev_ts.replace("T", " ").rstrip("Z"):
        raise SystemExit(f"{symbol}: Holdout-Grenze ungueltig: {holdout_ab}")
    return SymbolEntwicklungMitGrenze(
        symbol=symbol,
        ts=tuple(ts_liste),
        open=np.asarray(opens, dtype=np.float64),
        high=np.asarray(highs, dtype=np.float64),
        low=np.asarray(lows, dtype=np.float64),
        close=np.asarray(closes, dtype=np.float64),
        tick_volume=np.asarray(volumina, dtype=np.float64),
        dev_sha256=hasher.hexdigest(),
        o_pre_roh_zeilen=o_pre,
        erste_ts=erster_dev_ts,
        letzte_ts=letzte_dev_ts,
        holdout_ab=holdout_ab,
        dev_kerzen=len(closes),
    )


def _df_fuer_richter(daten: SymbolEntwicklungMitGrenze) -> pd.DataFrame:
    """Entwicklungskerzen plus eine leere Holdout-Grenzmarke (nur Zeitstempel)."""
    ts = pd.to_datetime(
        list(daten.ts), format="%Y-%m-%dT%H:%M:%SZ", utc=True,
    )
    df = pd.DataFrame({
        "ts": ts,
        "open": daten.open,
        "high": daten.high,
        "low": daten.low,
        "close": daten.close,
        "volume": daten.tick_volume,
    })
    sentinel = {
        spalte: (pd.to_datetime(daten.holdout_ab, utc=True) if spalte == "ts" else float("nan"))
        for spalte in df.columns
    }
    ergebnis = pd.concat([df, pd.DataFrame([sentinel])], ignore_index=True)
    if len(ergebnis) != daten.dev_kerzen + 1:
        raise RuntimeError(f"{daten.symbol}: unerwartete Reihenlaenge")
    if str(ergebnis["ts"].iloc[daten.dev_kerzen])[:19] != daten.holdout_ab:
        raise RuntimeError(f"{daten.symbol}: Holdout-Grenzmarke nicht konsistent")
    if str(ergebnis["ts"].iloc[daten.dev_kerzen - 1])[:19] >= CUTOFF_KLARTEXT:
        raise RuntimeError(f"{daten.symbol}: Entwicklung reicht in den Holdout")
    return ergebnis


def _pruefe_urteil_versiegelt(u: Any, symbol: str, erwartete_grenze: str) -> None:
    if (
        getattr(u, "holdout", None)
        or getattr(u, "holdout_bestanden", None) is not None
        or getattr(u, "holdout_zugriff_id", None) is not None
    ):
        raise RuntimeError(f"Richter hat Holdout-Felder gesetzt: {symbol}")
    ab = str(getattr(u, "holdout_ab", "") or "")[:19]
    if ab != str(erwartete_grenze)[:19] or ab < CUTOFF_KLARTEXT:
        raise RuntimeError(
            f"Holdout-Grenze nicht eingehalten: {symbol} ({ab!r} statt {erwartete_grenze!r})"
        )


def _kosten_stress_walk_forward(
    df: pd.DataFrame, u: Any, strategie: Strategie, cfg: Config,
    grenzen: RisikoGrenzen,
) -> list[dict[str, Any]]:
    """Kostentest 1x/2x/4x/8x nur auf den Walk-Forward-Fenstern."""
    if not getattr(u, "parameter", None):
        return []
    auf = aufteilung(len(df), cfg, df["ts"])
    if auf is None:
        return []
    _, _, _, grenzen_idx = auf
    paare = list(zip(grenzen_idx, grenzen_idx[1:]))
    if len(getattr(u, "walk_forward_folds", []) or []) != len(paare):
        return []
    fenster_plan: list[tuple[pd.DataFrame, Any, int, int] | None] = []
    for fold, (von, bis) in zip(u.walk_forward_folds, paare):
        parameter = fold.get("parameter") or {}
        if not parameter:
            fenster_plan.append(None)
            continue
        prefix = df.iloc[:bis].reset_index(drop=True)
        fenster_plan.append((
            prefix, strategie.signale(prefix, parameter), int(von), int(bis),
        ))
    ergebnisse: list[dict[str, Any]] = []
    for faktor in KOSTEN_FAKTOREN:
        fenster = [
            None if plan is None else backtest(
                plan[0], plan[1], cfg, grenzen, start=plan[2], ende=plan[3],
                symbol=u.symbol, kosten_faktor=faktor,
            )
            for plan in fenster_plan
        ]
        _, _, _, wf = _aggregiere(fenster, cfg)
        k = lr.kennzahlen_teil(wf)
        gebuehren = float(k.get("gebuehren") or 0.0)
        netto = float(k.get("netto") or 0.0)
        ergebnisse.append({
            "faktor": float(faktor),
            "walk_forward": k,
            "gebuehren_gedeckt": gebuehren < abs(netto) + 1e-9,
        })
    return ergebnisse


def _pruefe_kandidat_versiegelt(
    daten: SymbolEntwicklungMitGrenze,
    df: pd.DataFrame,
    variante: dict[str, Any],
    basis_strategie: Strategie,
    cfg: Config,
    grenzen: RisikoGrenzen,
) -> dict[str, Any]:
    """Prueft genau eine registrierte Variante als eigenen Kandidaten."""
    kerzen_dev = daten.dev_kerzen
    if kerzen_dev < 1 or len(df) != kerzen_dev + 1:
        raise RuntimeError(f"Unerwartete Entwicklungsreihe fuer {daten.symbol}")
    festes_parameter = dict(variante["parameter"])
    strategie = replace(basis_strategie, grid=(dict(festes_parameter),))
    u = beurteile_walk_forward(df, daten.symbol, strategie, cfg, grenzen)
    _pruefe_urteil_versiegelt(u, daten.symbol, daten.holdout_ab)
    finaler_parameter = dict(u.parameter) if u.parameter else None
    if finaler_parameter is not None:
        # Der Richter prueft die Robustheit gegen Nachbarparameter. Fuer einen
        # Kandidaten (Symbol x Variante) sind das die beiden anderen vorab
        # gebundenen Varianten derselben Familie; die Gates bleiben unveraendert.
        familien_df = df.iloc[:kerzen_dev].reset_index(drop=True)
        u.robustheit_anteil = _robustheit(
            familien_df, basis_strategie, finaler_parameter, cfg, grenzen,
            symbol=daten.symbol,
        )
        min_robustheit = float(cfg["validierung"].get("min_robustheit", 0.5))
        if u.robustheit_anteil is not None and u.robustheit_anteil < min_robustheit:
            grund = (
                f"Nicht robust: nur {u.robustheit_anteil * 100:.0f} % der "
                f"Nachbar-Parameter sind profitabel (min. {min_robustheit * 100:.0f} %)"
            )
            if grund not in u.gruende:
                u.gruende.append(grund)
            u.urteil = "abgelehnt"
    stress = _kosten_stress_walk_forward(df, u, strategie, cfg, grenzen)
    bestanden = str(u.urteil) == "bestanden" and finaler_parameter is not None
    kosten_ok: bool | None = None
    if finaler_parameter is not None:
        je_faktor = {
            int(round(float(s["faktor"]))): bool(s.get("gebuehren_gedeckt"))
            for s in stress
        }
        kosten_ok = all(je_faktor.get(f, False) for f in (2, 4, 8))
    return {
        "symbol": daten.symbol,
        "familie": variante["familie"],
        "strategie": variante["strategie"],
        "variante": variante["variante"],
        "parameter": festes_parameter,
        "finaler_parameter": finaler_parameter,
        "ohne_parameter": finaler_parameter is None,
        "parameter_hash": None,
        "paper_schluessel": None,
        "registrierung_id": None,
        "urteil": str(u.urteil),
        "entwicklung_bestanden": bestanden,
        "gruende": list(u.gruende),
        "erfuellt": list(u.erfuellt),
        "walk_forward": lr.kennzahlen_teil(u.out_of_sample),
        "walk_forward_fenster_bestanden_pct": (
            None if u.walk_forward_bestanden is None
            else round(float(u.walk_forward_bestanden) * 100, 0)
        ),
        "walk_forward_fenster": list(u.walk_forward_folds or []),
        "robustheit_anteil": u.robustheit_anteil,
        "zufall_p_wert": u.zufall_p_wert,
        "monte_carlo_dd_p95": u.monte_carlo_dd_p95,
        "kosten_stress": stress,
        "kosten_bedingung_2x_4x_8x_erfuellt": kosten_ok,
        "holdout_geoeffnet": False,
        "holdout_preise_an_richter": False,
        "holdout_bestanden": None,
    }


# ---------------------------------------------------------------------------
# Worker fuer den parallelen Entwicklungs-Walk-Forward

_WORKER: dict[str, Any] = {}


def _worker_init(config_pfad_text: str, meta: dict[str, Any]) -> None:
    cfg = lr.h1_config(config_pfad_text).mit_holdout_grenze(PRUEF_GRENZE)
    if cfg["validierung"].get("holdout_grenze") != PRUEF_GRENZE:
        raise RuntimeError("Feste Holdout-Grenze 2023-12-31 fehlt in der Worker-Konfiguration")
    if cfg["paper"].get("order_freigabe") is not False:
        raise RuntimeError("order_freigabe ist nicht false")
    raster = _pruefe_raster(cfg)
    _WORKER.clear()
    _WORKER.update({
        "cfg": cfg,
        "grenzen": RisikoGrenzen.aus_config(cfg),
        "strategien": {
            familie: raster[STRATEGIEN_JE_FAMILIE[familie]] for familie in FAMILIEN
        },
        "meta": meta,
    })


def _worker_symbol(symbol: str) -> dict[str, Any]:
    meta = _WORKER["meta"][symbol]
    daten = _lies_symbol_entwicklung_mit_grenze(
        Path(meta["pfad"]),
        symbol=symbol,
        erwartete_zeilen=int(meta["o_post_entwicklung"]),
        erwartete_o_pre=int(meta["o_pre"]),
        erwarteter_ziel_sha=str(meta["ziel_sha256"]),
    )
    df = _df_fuer_richter(daten)
    kandidaten: list[dict[str, Any]] = []
    for variante in variantenliste():
        kandidaten.append(_pruefe_kandidat_versiegelt(
            daten, df, variante,
            _WORKER["strategien"][variante["familie"]],
            _WORKER["cfg"], _WORKER["grenzen"],
        ))
    return {
        "symbol": symbol,
        "dev_kerzen": daten.dev_kerzen,
        "von": daten.erste_ts,
        "bis": daten.letzte_ts,
        "holdout_ab": daten.holdout_ab,
        "dev_zeilen_sha256": daten.dev_sha256,
        "o_pre_roh_uebersprungen": daten.o_pre_roh_zeilen,
        "kandidaten": kandidaten,
    }


def _lese_registrierung_ro(
    db_pfad: Path, kandidaten: list[dict[str, Any]], cfg_raw: Config,
) -> tuple[dict[tuple[str, str, str], dict[str, Any]], dict[str, Any]]:
    """Liest Registerzeilen nur lesend (SQLite mode=ro), ohne Migration."""
    if not db_pfad.is_file():
        raise SystemExit(f"Datenbank nicht gefunden: {db_pfad}")
    uri = f"file:{db_pfad.resolve().as_posix()}?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True)
        con.row_factory = sqlite3.Row
        tabellen = {
            str(r[0]) for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if "experimente" not in tabellen:
            raise SystemExit("Datenbank hat keine Tabelle experimente")
        rohe = [dict(r) for r in con.execute("SELECT * FROM experimente ORDER BY id")]
        holdout_roh = (
            [dict(r) for r in con.execute(
                "SELECT symbol, strategie, parameter_hash FROM holdout_zugriffe"
            )] if "holdout_zugriffe" in tabellen else []
        )
        con.close()
    except sqlite3.Error as fehler:
        raise SystemExit(f"Datenbank nicht lesbar: {fehler}") from fehler
    gates_aktuell = gates_hash(gates_aus_config(cfg_raw))
    erwartet: dict[tuple[str, str, str], dict[str, Any]] = {}
    for k in kandidaten:
        parameter, _ = normalisiere_parameter(k["parameter"])
        ph = parameter_hash(parameter)
        key = (k["symbol"], k["strategie"], ph)
        erwartet[key] = {
            "variante": k["variante"],
            "familie": k["familie"],
            "parameter": parameter,
            "paper_schluessel": register_paper_schluessel(k["strategie"], parameter),
        }
    vorhanden: dict[tuple[str, str, str], dict[str, Any]] = {}
    for zeile in rohe:
        key = (
            str(zeile.get("symbol") or "").upper(),
            str(zeile.get("strategie") or ""),
            str(zeile.get("parameter_hash") or ""),
        )
        if key in erwartet:
            vorhanden[key] = zeile
    fehlend = sorted(set(erwartet) - set(vorhanden))
    if fehlend:
        raise SystemExit(
            f"OF-Registrierung unvollstaendig: {len(fehlend)} fehlen; zuerst --registrieren ausfuehren"
        )
    of_holdout = [
        z for z in holdout_roh
        if (
            str(z.get("symbol") or "").upper(),
            str(z.get("strategie") or ""),
            str(z.get("parameter_hash") or ""),
        ) in erwartet
    ]
    if of_holdout:
        raise SystemExit(
            f"OF-Holdout-Protokoll enthaelt {len(of_holdout)} Oeffnungen; Lauf verweigert"
        )
    reg_map: dict[tuple[str, str, str], dict[str, Any]] = {}
    for key, soll in erwartet.items():
        zeile = vorhanden[key]
        parameter_db = json.loads(str(zeile.get("parameter") or "{}"))
        if (
            int(zeile.get("holdout_budget", -1)) != 1
            or str(zeile.get("zeitrahmen") or "") != "H1"
            or str(zeile.get("gates_hash") or "") != gates_aktuell
            or parameter_db != soll["parameter"]
            or str(zeile.get("paper_schluessel") or "") != soll["paper_schluessel"]
        ):
            raise SystemExit(f"OF-Registerzeile weicht ab: {key}")
        reg_map[key] = {
            "id": int(zeile["id"]),
            "variante": soll["variante"],
            "familie": soll["familie"],
            "parameter": parameter_db,
            "paper_schluessel": str(zeile["paper_schluessel"]),
        }
    summary = {
        "kandidaten": len(reg_map),
        "status_gueltig": len(reg_map),
        "status_gesperrt": 0,
        "holdout_budget_je_kandidat": 1,
        "holdout_budget_summe": len(reg_map),
        "holdout_oeffnungen": len(of_holdout),
        "holdout_zugriffe_db": len(holdout_roh),
        "gates_hash": gates_aktuell,
        "db": _rel_pfad(db_pfad, ROOT),
    }
    return reg_map, summary


def _baue_zusammenfassung(
    kandidaten: list[dict[str, Any]],
    symbole_ergebnis: list[dict[str, Any]],
) -> dict[str, Any]:
    je_familie: dict[str, dict[str, Any]] = {
        familie: {
            "wfo_pruefungen": 0, "bestanden": 0, "abgelehnt": 0,
            "ohne_parameter": 0, "sonstige": 0,
            "walk_forward_trades": 0,
            "kosten_bedingung_2x_4x_8x_erfuellt": 0,
        }
        for familie in FAMILIEN
    }
    je_variante: dict[str, dict[str, Any]] = {}
    for v in variantenliste():
        je_variante[v["variante"]] = {
            "familie": v["familie"],
            "parameter": dict(v["parameter"]),
            "registriert": of.UNIVERSUM_ANZAHL,
            "geprueft": 0,
            "bestanden": 0,
            "abgelehnt": 0,
            "ohne_parameter": 0,
            "kosten_bedingung_2x_4x_8x_erfuellt": 0,
        }
    bestandene: list[dict[str, Any]] = []
    for k in kandidaten:
        f = je_familie[k["familie"]]
        f["wfo_pruefungen"] += 1
        wf = k.get("walk_forward") or {}
        f["walk_forward_trades"] += int(wf.get("trades") or 0)
        bestanden = bool(k["entwicklung_bestanden"] and k.get("finaler_parameter"))
        ohne_parameter = not k.get("finaler_parameter")
        if bestanden:
            f["bestanden"] += 1
            if k.get("kosten_bedingung_2x_4x_8x_erfuellt"):
                f["kosten_bedingung_2x_4x_8x_erfuellt"] += 1
        elif ohne_parameter:
            f["ohne_parameter"] += 1
            if k["urteil"] == "abgelehnt":
                f["abgelehnt"] += 1
            else:
                f["sonstige"] += 1
        elif k["urteil"] == "abgelehnt":
            f["abgelehnt"] += 1
        else:
            f["sonstige"] += 1
        variante = k.get("variante")
        if variante is not None:
            v = je_variante[variante]
            v["geprueft"] += 1
            if bestanden:
                v["bestanden"] += 1
                if k.get("kosten_bedingung_2x_4x_8x_erfuellt"):
                    v["kosten_bedingung_2x_4x_8x_erfuellt"] += 1
            elif ohne_parameter:
                v["ohne_parameter"] += 1
                v["abgelehnt"] += 1
            elif k["urteil"] == "abgelehnt":
                v["abgelehnt"] += 1
            else:
                v["abgelehnt"] += 1
            if bestanden:
                bestandene.append({
                    "symbol": k["symbol"],
                    "familie": k["familie"],
                    "strategie": k["strategie"],
                    "variante": variante,
                    "parameter": k["parameter"],
                    "registrierung_id": k.get("registrierung_id"),
                    "walk_forward": wf,
                    "walk_forward_fenster_bestanden_pct": k.get("walk_forward_fenster_bestanden_pct"),
                    "robustheit_anteil": k.get("robustheit_anteil"),
                    "zufall_p_wert": k.get("zufall_p_wert"),
                    "monte_carlo_dd_p95": k.get("monte_carlo_dd_p95"),
                    "kosten_bedingung_2x_4x_8x_erfuellt": k.get("kosten_bedingung_2x_4x_8x_erfuellt"),
                })
    bestandene.sort(key=lambda e: (e["symbol"], e["familie"], str(e.get("variante") or "")))
    return {
        "symbole": len(symbole_ergebnis),
        "wfo_pruefungen": len(kandidaten),
        "wfo_bestanden": sum(
            1 for k in kandidaten
            if k["entwicklung_bestanden"] and k.get("finaler_parameter")
        ),
        "wfo_abgelehnt": sum(1 for k in kandidaten if not k["entwicklung_bestanden"] and k["urteil"] == "abgelehnt"),
        "wfo_sonstige": sum(1 for k in kandidaten if not k["entwicklung_bestanden"] and k["urteil"] != "abgelehnt"),
        "wfo_ohne_parameter": sum(1 for k in kandidaten if k.get("ohne_parameter") or not k.get("finaler_parameter")),
        "walk_forward_trades": sum(
            int((k.get("walk_forward") or {}).get("trades") or 0) for k in kandidaten
        ),
        "kosten_bedingung_2x_4x_8x_bestanden": sum(
            1 for k in kandidaten
            if k["entwicklung_bestanden"] and k.get("finaler_parameter")
            and k.get("kosten_bedingung_2x_4x_8x_erfuellt")
        ),
        "je_familie": je_familie,
        "je_variante": je_variante,
        "bestandene_kandidaten": bestandene,
    }


def _fmt_int(wert: Any) -> str:
    return f"{int(wert):,}".replace(",", ".")


def _fmt_zahl(wert: Any, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    return f"{float(wert):.{stellen}f}"


def _md_wfo(bericht: dict[str, Any]) -> str:
    z = bericht["zusammenfassung"]
    reg = bericht["registrierung"]
    bindung = bericht["bindung"]
    fenster = bericht["fenster"]
    zeilen: list[str] = []
    zeilen.append("# OF-1/OF-2: Entwicklungs-Walk-Forward auf der O-post-Entwicklung")
    zeilen.append("")
    zeilen.append(f"**Stand:** {bericht['stand']}")
    zeilen.append("")
    zeilen.append(f"**Status:** `{bericht['status']}`")
    zeilen.append("")
    zeilen.append(
        "Nur O-post-Entwicklungszeilen mit UTC-Zeitstempel vor 2024-01-01 wurden "
        "an den Richter gegeben. Von der ersten Holdout-Kerze je Datei wurde nur "
        "der Zeitstempel als leere Grenzmarke gelesen; **0 Holdout-Preise** und "
        "**0 A-Fenster-Werte** wurden geparst oder bewertet. Kein `pruefe_holdout`, "
        "kein O-pre-Wert, keine Seite B, kein alter 8-Symbol-Holdout, keine Order "
        "und keine V-Ergebnisse. **Paper only:** `order_freigabe = false`."
    )
    zeilen.append("")
    zeilen.append("## Registrierung (vor dem Walk-Forward)")
    zeilen.append("")
    zeilen.append(
        f"- **{_fmt_int(reg['kandidaten'])}** unveraenderliche OF-Registerzeilen "
        f"(559 Symbole x 6 Varianten), je **Holdout-Budget 1**, Zeitrahmen H1: "
        f"**{_fmt_int(reg['status_gueltig'])} gueltig**, "
        f"**{_fmt_int(reg['status_gesperrt'])} gesperrt**, "
        f"**{_fmt_int(reg['holdout_oeffnungen'])} Holdout-Oeffnungen**; "
        f"Gates unveraendert, Hash `{reg['gates_hash']}`."
    )
    for variante, v in z["je_variante"].items():
        zeilen.append(
            f"- `{variante}`: {_fmt_int(v['registriert'])} Registrierungen "
            f"(je Symbol einmal), Parameter `{json.dumps(v['parameter'], ensure_ascii=False, sort_keys=True)}`."
        )
    zeilen.append("")
    zeilen.append("## Ergebnis des Entwicklungs-Walk-Forward")
    zeilen.append("")
    zeilen.append(
        f"Der unveraenderte Richter prueft jeden registrierten Kandidaten "
        f"(Symbol x Variante) einzeln: je Kandidat ist die eine gebundene Variante "
        f"fest vorgegeben, ohne Parameterwahl zwischen Varianten (zusammen "
        f"**{_fmt_int(z['wfo_pruefungen'])}** Pruefungen). Die unveraenderte "
        "Robustheitspruefung vergleicht den Kandidaten mit den beiden anderen "
        "Varianten derselben Familie. `ohne Parameter` bedeutet: Der Richter hat "
        "die feste Variante im finalen Trainingsfenster nicht akzeptiert und vor "
        "den Walk-Forward-Fenstern abgelehnt; die WF-Kennzahlen bleiben leer."
    )
    zeilen.append("")
    zeilen.append(
        "| Familie | WFO-Pruefungen | bestanden | abgelehnt | sonstige | ohne Parameter | "
        "WF-Trades gesamt | davon Kostenbedingung 2x/4x/8x |"
    )
    zeilen.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for familie in FAMILIEN:
        f = z["je_familie"][familie]
        zeilen.append(
            f"| {familie} | {_fmt_int(f['wfo_pruefungen'])} | {_fmt_int(f['bestanden'])} "
            f"| {_fmt_int(f['abgelehnt'])} | {_fmt_int(f['sonstige'])} "
            f"| {_fmt_int(f['ohne_parameter'])} | {_fmt_int(f['walk_forward_trades'])} "
            f"| {_fmt_int(f['kosten_bedingung_2x_4x_8x_erfuellt'])} |"
        )
    zeilen.append("")
    zeilen.append(
        "| Variante | Registriert | Geprueft | bestanden | abgelehnt | "
        "ohne Parameter | Kostenbedingung 2x/4x/8x erfuellt |"
    )
    zeilen.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for variante, v in z["je_variante"].items():
        zeilen.append(
            f"| `{variante}` | {_fmt_int(v['registriert'])} | {_fmt_int(v['geprueft'])} "
            f"| {_fmt_int(v['bestanden'])} | {_fmt_int(v['abgelehnt'])} "
            f"| {_fmt_int(v['ohne_parameter'])} "
            f"| {_fmt_int(v['kosten_bedingung_2x_4x_8x_erfuellt'])} |"
        )
    zeilen.append("")
    zeilen.append(
        "Die Kostenbedingung 2x/4x/8x ist eine zusaetzliche Planbedingung, kein "
        "Richter-Gate; sie wird hier nur auf den Walk-Forward-Fenstern berichtet. "
        "Der Holdout bleibt versiegelt und wurde nicht bewertet."
    )
    zeilen.append("")
    zeilen.append("## Bestandene Entwicklungs-Kandidaten")
    zeilen.append("")
    if not z["bestandene_kandidaten"]:
        zeilen.append("Kein Kandidat hat alle Entwicklungs-Gates des Richters bestanden.")
    else:
        zeilen.append(
            "| Symbol | Familie | Variante | Parameter | Reg-ID | WF Trades | WF Netto % | "
            "WF PF | WF max DD % | Robustheit | p | MC DD p95 % | Kosten 2x/4x/8x |"
        )
        zeilen.append("| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
        for e in z["bestandene_kandidaten"]:
            wf = e.get("walk_forward") or {}
            parameter = ", ".join(
                f"{k}={v}" for k, v in sorted((e.get("parameter") or {}).items())
            ) or "–"
            zeilen.append(
                f"| {e['symbol']} | {e['familie']} | `{e.get('variante') or '–'}` "
                f"| {parameter} | {e.get('registrierung_id')} "
                f"| {int(wf.get('trades') or 0)} | {_fmt_zahl(wf.get('rendite_pct'))} "
                f"| {_fmt_zahl(wf.get('profit_factor'))} "
                f"| {_fmt_zahl(wf.get('max_drawdown_pct'))} "
                f"| {_fmt_zahl(e.get('robustheit_anteil'))} "
                f"| {_fmt_zahl(e.get('zufall_p_wert'), 3)} "
                f"| {_fmt_zahl(e.get('monte_carlo_dd_p95'))} "
                f"| {'ja' if e.get('kosten_bedingung_2x_4x_8x_erfuellt') else 'nein'} |"
            )
    zeilen.append("")
    zeilen.append("## Alle Entwicklungs-Urteile je Symbol und Variante")
    zeilen.append("")
    zeilen.append(
        "| Symbol | Familie | Variante | Parameter | Reg-ID | WF Trades | WF Netto % | "
        "WF PF | WF max DD % | Robustheit | p | MC DD p95 % | Urteil |"
    )
    zeilen.append("| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    for k in bericht["kandidaten"]:
        wf = k.get("walk_forward") or {}
        parameter = ", ".join(
            f"{key}={value}" for key, value in sorted((k.get("parameter") or {}).items())
        ) or "–"
        zeilen.append(
            f"| {k['symbol']} | {k['familie']} | `{k.get('variante') or '–'}` "
            f"| {parameter} | {k.get('registrierung_id')} "
            f"| {int(wf.get('trades') or 0)} | {_fmt_zahl(wf.get('rendite_pct'))} "
            f"| {_fmt_zahl(wf.get('profit_factor'))} "
            f"| {_fmt_zahl(wf.get('max_drawdown_pct'))} "
            f"| {_fmt_zahl(k.get('robustheit_anteil'))} "
            f"| {_fmt_zahl(k.get('zufall_p_wert'), 3)} "
            f"| {_fmt_zahl(k.get('monte_carlo_dd_p95'))} | {k['urteil']} |"
        )
    zeilen.append("")
    zeilen.append("## Bindung und Fenster")
    zeilen.append("")
    zeilen.append("| Bindung | Pfad | SHA-256 |")
    zeilen.append("| --- | --- | --- |")
    for name in (
        "werkzeug", "strategien", "richter", "backtest",
        "praeregistrierung_of1", "praeregistrierung_of2",
        "setup_bericht", "a_fenster_manifest", "profil", "manifest", "qualitaet",
        "config",
    ):
        e = bindung[name]
        zeilen.append(f"| {name} | `{e['pfad']}` | `{e['sha256']}` |")
    u = bindung["universum"]
    zeilen.append("")
    zeilen.append(
        f"- Universum: **{_fmt_int(u['symbole_anzahl'])} Symbole**, Kanonik-Hash "
        f"`{u['kanonik_sha256']}`."
    )
    zeilen.append(
        f"- Datenbasis: `{bindung['datenbasis']['pfad']}` (Version "
        f"`{bindung['datenbasis']['datenversion']}`); O-post-Entwicklung "
        f"**{_fmt_int(fenster['entwicklung']['zeilen_geparst'])}** Zeilen geparst "
        f"(laut Manifest {_fmt_int(fenster['entwicklung']['universum_zeilen_laut_manifest'])}); "
        f"Datenfingerabdruck `{bindung['daten']['dev_zeilen_sha256_fingerabdruck']}`."
    )
    zeilen.append(
        f"- O-pre: gesperrt; **{_fmt_int(fenster['o_pre']['als_rohtext_uebersprungen'])}** "
        "Zeilen nur als Rohtext anhand des Zeitstempels uebersprungen, keine Werte geparst."
    )
    zeilen.append(
        f"- A-Fenster 2024-2026: versiegelt; **{_fmt_int(fenster['a_fenster']['zeilen_geparst'])}** "
        "Zeilen geparst, **0** Holdout-Preise an den Richter; nur "
        f"{_fmt_int(fenster['a_fenster']['grenzmarken_zeitstempel'])} Grenzzeitstempel "
        "als leere Holdout-Grenzmarke gelesen. Seite B und alter 8-Symbol-Holdout unberuehrt."
    )
    zeilen.append(
        "- V-Ergebnisse wurden weder gelesen noch als Filter verwendet. Die "
        "Datenbank wurde nur fuer das Experimentregister (3.354 OF-Zeilen) "
        "geschrieben; `holdout_zugriffe` bleibt unveraendert leer, keine "
        "Validierungs-, Trade- oder Order-Tabelle wurde durch diesen Lauf geaendert."
    )
    zeilen.append("")
    zeilen.append("## Regeln und Grenzen")
    zeilen.append("")
    zeilen.append(
        "- OF-1 (`of1_sweep`, long-only H1): Varianten L=20/40/55; Level als Tief "
        "der L Kerzen strikt vor der Signal-Kerze, Sweep darunter und Schluss "
        "darueber; Stop unter Signal-Tief minus 0,25 ATR(14), Ziel 2R ab "
        "Signal-Schluss, maximale Haltedauer 24 H1-Kerzen, Ziel nur am Schlusskurs."
    )
    zeilen.append(
        "- OF-2 (`of2_lvn`, long-only H1): Varianten N=20/40/80 mit zone_atr=0,75; "
        "LVN-Zone aus dem kleinsten positiven Feld (Gleichstand tieferes Feld), "
        "Ankunft von oben, Beruehrung, unterer Docht >= 0,20, Rueckkehr in die "
        "Zone, Stop unter tieferem aus Signal-Tief und Zonenunterkante minus 0,25 "
        "ATR(14), Ziel 2R, maximale Haltedauer 24 H1-Kerzen."
    )
    zeilen.append(
        "- Richter-Gates, Raster, Fenster und Schwellen wurden nicht geaendert. "
        "Jeder Kandidat ist eine feste gebundene Variante; es gibt keine "
        "Parameterwahl zwischen Varianten. Die Robustheitspruefung vergleicht mit "
        "den beiden anderen Varianten derselben Familie. Kein Holdout-Urteil, "
        "keine Holdout-Kennzahl, keine Order und keine Experimentauswahl "
        "ausserhalb des Registers."
    )
    zeilen.append("")
    return "\n".join(zeilen) + "\n"


def _walk_forward(
    root: Path,
    config_pfad: Path,
    db_pfad: Path,
    ausgabe: Path,
    *,
    arbeiter: int,
    ctx: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ctx = ctx or lade_bindungskontext(root)
    cfg_raw, cfg_h1 = _konfigurationen(config_pfad)
    cfg_wfo = cfg_h1.mit_holdout_grenze(PRUEF_GRENZE)
    if cfg_wfo["validierung"].get("holdout_grenze") != PRUEF_GRENZE:
        raise SystemExit("Feste Holdout-Grenze 2023-12-31 nicht wirksam")
    if cfg_wfo["paper"].get("order_freigabe") is not False:
        raise SystemExit("order_freigabe ist nicht false; Lauf abgebrochen")
    raster = _pruefe_raster(cfg_h1)
    if set(raster) != set(STRATEGIEN_JE_FAMILIE.values()):
        raise SystemExit("OF-H1-Strategien fehlen")
    kandidaten_basis = kandidatenliste(ctx["symbole"], ctx["bindungen"])
    reg_map, reg_summary = _lese_registrierung_ro(db_pfad, kandidaten_basis, cfg_raw)
    symbole = list(ctx["symbole"])
    if not symbole:
        raise SystemExit("Keine OF-Symbole gebunden")

    start = time.perf_counter()
    if arbeiter > 1 and len(symbole) > 1:
        mp_ctx = multiprocessing.get_context("spawn")
        with ProcessPoolExecutor(
            max_workers=min(arbeiter, len(symbole)),
            mp_context=mp_ctx,
            initializer=_worker_init,
            initargs=(str(config_pfad), ctx["meta"]),
        ) as pool:
            symbole_ergebnis: list[dict[str, Any]] = []
            for nr, eintrag in enumerate(
                pool.map(_worker_symbol, symbole, chunksize=1), start=1,
            ):
                symbole_ergebnis.append(eintrag)
                if nr % 10 == 0 or nr == len(symbole):
                    print(f"Walk-Forward {nr}/{len(symbole)} Symbole ...", flush=True)
    else:
        _worker_init(str(config_pfad), ctx["meta"])
        symbole_ergebnis = []
        for nr, symbol in enumerate(symbole, start=1):
            symbole_ergebnis.append(_worker_symbol(symbol))
            if nr % 10 == 0 or nr == len(symbole):
                print(f"Walk-Forward {nr}/{len(symbole)} Symbole ...", flush=True)

    if [e["symbol"] for e in symbole_ergebnis] != symbole:
        raise RuntimeError("Ergebnisreihenfolge passt nicht zur Symbolauswahl")
    dev_zeilen = sum(int(e["dev_kerzen"]) for e in symbole_ergebnis)
    o_pre_zeilen = sum(int(e["o_pre_roh_uebersprungen"]) for e in symbole_ergebnis)
    if dev_zeilen != ctx["summen_universum"]["o_post_entwicklung"]:
        raise SystemExit(
            f"Entwicklungszeilen {dev_zeilen} statt {ctx['summen_universum']['o_post_entwicklung']}"
        )
    if o_pre_zeilen != ctx["summen_universum"]["o_pre"]:
        raise SystemExit(
            f"O-pre-Zeilen {o_pre_zeilen} statt {ctx['summen_universum']['o_pre']}"
        )
    fingerprint_zeilen = [
        f"{e['symbol']}\t{ctx['manifest_by_symbol'][e['symbol']]['ziel_sha256']}"
        f"\t{e['dev_kerzen']}\t{e['dev_zeilen_sha256']}\n"
        for e in symbole_ergebnis
    ]
    daten_fingerabdruck = hashlib.sha256(
        "".join(sorted(fingerprint_zeilen)).encode("utf-8")
    ).hexdigest()
    setup_fp = ctx["setup"]["bindung"]["daten"]["dev_zeilen_sha256_fingerabdruck"]
    if daten_fingerabdruck != setup_fp:
        raise SystemExit(
            f"Datenfingerabdruck {daten_fingerabdruck} weicht vom Setup-Bericht {setup_fp} ab"
        )
    if any(str(e["bis"]) >= of.CUTOFF for e in symbole_ergebnis):
        raise RuntimeError("Entwicklung endet nicht vor der Holdout-Grenze")
    if any(str(e["holdout_ab"]) < CUTOFF_KLARTEXT for e in symbole_ergebnis):
        raise RuntimeError("Holdout-Grenze unterschritten")

    kandidaten: list[dict[str, Any]] = []
    for symres in symbole_ergebnis:
        symbol = str(symres["symbol"])
        for roh in symres["kandidaten"]:
            e = dict(roh)
            parameter = e.get("parameter")
            if not parameter:
                raise RuntimeError(f"Kandidat ohne festen Parameter: {symbol}")
            ph = parameter_hash(parameter)
            key = (symbol, str(e["strategie"]), ph)
            reg = reg_map.get(key)
            if reg is None:
                raise RuntimeError(f"Kandidat ist nicht registriert: {key}")
            e["variante"] = reg["variante"]
            e["parameter"] = dict(reg["parameter"])
            e["parameter_hash"] = ph
            e["paper_schluessel"] = reg["paper_schluessel"]
            e["registrierung_id"] = reg["id"]
            e["symbol"] = symbol
            e["dev_kerzen"] = symres["dev_kerzen"]
            e["von"] = symres["von"]
            e["bis"] = symres["bis"]
            e["holdout_ab"] = symres["holdout_ab"]
            kandidaten.append(e)
    if len(kandidaten) != WFO_GESAMT:
        raise RuntimeError(f"Unerwartete Anzahl WFO-Pruefungen: {len(kandidaten)}")
    if {
        (k["symbol"], k["strategie"], k["parameter_hash"]) for k in kandidaten
    } != set(reg_map):
        raise RuntimeError("WFO-Kandidaten decken nicht alle OF-Registerzeilen genau ab")

    zusammenfassung = _baue_zusammenfassung(kandidaten, symbole_ergebnis)
    bindungen = ctx["bindungen"]
    setup = ctx["setup"]
    werkzeug = Path(__file__).resolve()
    reg_artefakt = ausgabe / REG_JSON
    registrierung = {
        **reg_summary,
        "registrierungsartefakt": (
            _rel_pfad(reg_artefakt, root) if reg_artefakt.is_file() else None
        ),
        "registrierungsartefakt_sha256": (
            _sha256(reg_artefakt) if reg_artefakt.is_file() else None
        ),
    }
    bericht: dict[str, Any] = {
        "schema": SCHEMA_WFO,
        "stand": jetzt(),
        "status": "entwicklungs_walk_forward_of_erhoben",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
            "kein_pruefe_holdout": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "alter_holdout_verwendet": False,
            "config_unveraendert": True,
            "richter_unveraendert": True,
        },
        "bindung": {
            "werkzeug": {"pfad": _rel_pfad(werkzeug, root), "sha256": _sha256(werkzeug)},
            "strategien": {
                "pfad": "orakel/kern/strategies.py",
                "sha256": _sha256(root / "orakel/kern/strategies.py"),
            },
            "richter": {
                "pfad": "orakel/kern/judge.py",
                "sha256": _sha256(root / "orakel/kern/judge.py"),
            },
            "backtest": {
                "pfad": "orakel/kern/backtest.py",
                "sha256": _sha256(root / "orakel/kern/backtest.py"),
            },
            "praeregistrierung_of1": {"pfad": of.OF1_JSON_REL, "sha256": of.OF1_SHA},
            "praeregistrierung_of2": {"pfad": of.OF2_JSON_REL, "sha256": of.OF2_SHA},
            "setup_bericht": {"pfad": SETUP_REL, "sha256": SETUP_SHA},
            "a_fenster_manifest": {"pfad": of.A_MANIFEST_REL, "sha256": of.A_MANIFEST_SHA},
            "profil": {"pfad": of.PROFIL_REL, "sha256": of.PROFIL_SHA},
            "manifest": {"pfad": of.MANIFEST_REL, "sha256": of.MANIFEST_SHA},
            "qualitaet": {"pfad": of.QUALITAET_REL, "sha256": of.QUALITAET_SHA},
            "config": {"pfad": of.CONFIG_REL, "sha256": of.CONFIG_SHA},
            "datenbasis": {
                "pfad": of.DATENBASIS_REL, "datenversion": of.DATENVERSION,
            },
            "universum": {
                "symbole_anzahl": of.UNIVERSUM_ANZAHL,
                "kanonik_sha256": of.UNIVERSUM_KANONIK_SHA,
                "regel": "Seite A, nicht alte 8 Symbole, O-post-Entwicklung >= 8000, A-Fenster >= 2000, Qualitaet ok=true und keine Stoerwarnung; aus Manifest und Qualitaetsbericht rekonstruiert",
            },
            "daten": {
                "dateien_sha256_geprueft": len(symbole),
                "dateien_sha256_ok": len(symbole),
                "dev_zeilen_geparst": dev_zeilen,
                "dev_zeilen_sha256_fingerabdruck": daten_fingerabdruck,
                "fingerabdruck_methode": "SHA-256 ueber sortierte Zeilen symbol\\tziel_sha256\\tdev_kerzen\\tdev_zeilen_sha256\\n",
                "o_pre_roh_uebersprungen": o_pre_zeilen,
            },
        },
        "fenster": {
            "entwicklung": {
                "auswahl": "O-post-Zeilen mit UTC-Zeitstempel >= 2014-11-24T00:00:00Z und < 2024-01-01T00:00:00Z",
                "status": "geparst_und_bewertet",
                "symbole": len(symbole),
                "universum_zeilen_laut_manifest": ctx["summen_universum"]["o_post_entwicklung"],
                "zeilen_geparst": dev_zeilen,
                "erste_ts": min(str(e["von"]) for e in symbole_ergebnis),
                "letzte_ts": max(str(e["bis"]) for e in symbole_ergebnis),
            },
            "o_pre": {
                "status": "gesperrt_nicht_ausgewertet",
                "zeilen_laut_manifest_der_559": ctx["summen_universum"]["o_pre"],
                "als_rohtext_uebersprungen": o_pre_zeilen,
                "geparst": False,
                "ausgewertet": False,
            },
            "a_fenster": {
                "status": "versiegelt_nicht_beruehrt",
                "zeilen_laut_manifest": of.ERWARTETE_A_FENSTER,
                "zeilen_laut_manifest_der_559": ctx["summen_universum"]["a_fenster"],
                "zeilen_geparst": 0,
                "grenzmarken_zeitstempel": len(symbole),
                "holdout_preise_an_richter": False,
                "geoeffnet": False,
                "ausgewertet": False,
            },
            "seite_b": {"status": "versiegelt_nicht_beruehrt", "geparst": False},
            "alter_8_symbol_holdout": {
                "verwendet": False, "ausgeschlossen": sorted(of.ALT8),
            },
        },
        "holdout": {
            "holdout_grenze": PRUEF_GRENZE,
            "entwicklung_bis_exklusiv_utc": CUTOFF_TS,
            "holdout_beginn_utc": CUTOFF_TS,
            "holdout_geoeffnet": False,
            "holdout_preise_an_richter": False,
            "holdout_kerzen_geparst": 0,
            "seite_b_geoeffnet": False,
            "verfahren": VERFAHREN_HOLDOUT,
        },
        "parameter": {
            "OF-1": {
                "varianten": [
                    {"variante": name, "L": L} for name, L in of.OF1_VARIANTEN
                ],
                "feste_parameter": {
                    "atr_periode": 14, "stop_puffer_atr": 0.25, "tp_r": 2.0,
                    "max_hold": 24, "spread_filter": "aus",
                },
                "strategie": "of1_sweep",
            },
            "OF-2": {
                "varianten": [
                    {"variante": name, "profil_fenster": N, "zone_atr": zone}
                    for name, N, zone in of.OF2_VARIANTEN
                ],
                "feste_parameter": dict(of.OF2_FIX),
                "strategie": "of2_lvn",
            },
        },
        "registrierung": registrierung,
        "zusammenfassung": {
            "nur_entwicklung": True,
            "o_pre_ausgewertet": False,
            "holdout_geoeffnet": False,
            "a_fenster_beruehrt": False,
            "holdout_kerzen_geparst": 0,
            "seite_b_beruehrt": False,
            "alter_holdout_verwendet": False,
            "v_ergebnisse_gelesen": False,
            "v_ergebnisse_als_filter_verwendet": False,
            "pnl_gerechnet": True,
            "pruefe_holdout_aufgerufen": False,
            "order": False,
            "registrierte_kandidaten": reg_summary["kandidaten"],
            "registrierungen_gueltig": reg_summary["status_gueltig"],
            "registrierungen_gesperrt": reg_summary["status_gesperrt"],
            "holdout_budget_je_kandidat": reg_summary["holdout_budget_je_kandidat"],
            "holdout_budget_summe": reg_summary["holdout_budget_summe"],
            "holdout_oeffnungen": reg_summary["holdout_oeffnungen"],
            "holdout_zugriffe_db": reg_summary["holdout_zugriffe_db"],
            **zusammenfassung,
        },
        "kandidaten": kandidaten,
        "symbole": [
            {
                "symbol": e["symbol"],
                "dev_kerzen": e["dev_kerzen"],
                "von": e["von"],
                "bis": e["bis"],
                "holdout_ab": e["holdout_ab"],
                "dev_zeilen_sha256": e["dev_zeilen_sha256"],
                "o_pre_roh_uebersprungen": e["o_pre_roh_uebersprungen"],
            }
            for e in symbole_ergebnis
        ],
    }
    bericht = of._json_bereinigen(bericht)
    md_text = _md_wfo(bericht)
    json_text = json.dumps(bericht, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    sha_text = (
        f"{hashlib.sha256(json_text.encode('utf-8')).hexdigest()}  {WFO_JSON}\n"
        f"{hashlib.sha256(md_text.encode('utf-8')).hexdigest()}  {WFO_MD}\n"
    )
    of._schreibe_artefakte_atomar(
        ausgabe, {WFO_JSON: json_text, WFO_MD: md_text, WFO_SHA: sha_text},
    )
    dauer = round(time.perf_counter() - start, 1)
    print(
        f"Fertig ({dauer}s): {len(symbole)} Symbole, {len(kandidaten)} WFO-Pruefungen, "
        f"bestanden {zusammenfassung['wfo_bestanden']}, "
        f"abgelehnt {zusammenfassung['wfo_abgelehnt']}, "
        f"Holdout versiegelt (0 Oeffnungen)",
        flush=True,
    )
    print(f"Geschrieben: {ausgabe / WFO_JSON} und {ausgabe / WFO_MD}", flush=True)
    return bericht


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--db", default=None)
    parser.add_argument("--ausgabe", default=STANDARD_AUSGABE)
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument(
        "--registrieren", action="store_true",
        help="Alle 3.354 OF-Registerzeilen (559 Symbole x 6 Varianten) anlegen/pruefen",
    )
    modus.add_argument(
        "--walk-forward", action="store_true",
        help="Entwicklungs-Walk-Forward nur auf O-post-Entwicklung bis 31.12.2023 rechnen",
    )
    parser.add_argument(
        "--arbeiter", type=int, default=1,
        help="Parallele Worker-Prozesse fuer --walk-forward (Standard 1)",
    )
    args = parser.parse_args(argv)
    if args.arbeiter < 1:
        raise SystemExit("--arbeiter muss mindestens 1 sein")
    config_pfad = Path(args.config)
    if not config_pfad.is_absolute():
        config_pfad = ROOT / config_pfad
    ausgabe = Path(args.ausgabe)
    if not ausgabe.is_absolute():
        ausgabe = ROOT / ausgabe
    ctx = lade_bindungskontext(ROOT)
    cfg_raw, _ = _konfigurationen(config_pfad)
    db_pfad = _db_pfad_bestimmen(cfg_raw, args.db, ROOT)
    if args.registrieren:
        bericht = _registriere_und_pruefe(
            ROOT, config_pfad, db_pfad, ausgabe, ctx=ctx,
        )
        r = bericht["registrierung"]
        print(
            f"OF-Registrierung: {r['kandidaten']} Kandidaten, "
            f"neu {r['neu']}, vorhanden {r['bereits_vorhanden']}, "
            f"gueltig {r['status_gueltig']}, gesperrt {r['status_gesperrt']}, "
            f"Holdout-Budget {r['holdout_budget_je_kandidat']} je Kandidat, "
            f"Holdout-Oeffnungen {r['holdout_oeffnungen']}",
            flush=True,
        )
        print(f"Geschrieben: {ausgabe / REG_JSON}", flush=True)
        return 0
    bericht = _walk_forward(
        ROOT, config_pfad, db_pfad, ausgabe, arbeiter=args.arbeiter, ctx=ctx,
    )
    z = bericht["zusammenfassung"]
    print(
        f"OF-Entwicklung: {z['wfo_pruefungen']} WFO-Pruefungen, "
        f"bestanden {z['wfo_bestanden']}, abgelehnt {z['wfo_abgelehnt']}, "
        f"ohne Parameter {z['wfo_ohne_parameter']}, "
        f"Holdout-Oeffnungen {z['holdout_oeffnungen']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
