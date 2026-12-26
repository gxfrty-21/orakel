#!/usr/bin/env python3
"""Reine Setup-Haeufigkeitszaehlung fuer OF-1 und OF-2 auf O-post-Entwicklung.

Gebunden sind ausschliesslich die vorab registrierten OF-1/OF-2-Regeln, das
A-Fenster-Manifest, das A-UTC-Umrechnungsmanifest, der Qualitaetsbericht, das
Datenversionsprofil und ``config.toml``. Gelesen werden nur O-post-Zeilen mit
UTC-Zeitstempel >= 2014-11-24T00:00:00Z und < 2024-01-01T00:00:00Z der 559
vorab gebundenen Symbole. O-pre wird nur anhand des Zeitstempels als Rohtext
uebersprungen; ab 2024-01-01 wird die Datei sofort verlassen und keine
Holdout-Zeile geparst. Die volle Datei-SHA-256 wird nur als Bindung geprueft.

Es gibt keine PnL, keinen Positionsstatus, keine Stop-/Zielpruefung, keine
Order, keinen Broker-Aufruf, keine Datenbankverbindung und keinen Aufruf von
``experiment`` oder ``pruefe_holdout``. V-Ergebnisse werden weder gelesen noch
als Filter verwendet. Die Paper-Sperre ``order_freigabe = false`` bleibt
unveraendert.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import median
from typing import Any

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path(__file__).resolve().parents[1]
for _pfad in (str(ROOT), str(ROOT / "scripts")):
    if _pfad not in sys.path:
        sys.path.insert(0, _pfad)

import stufe1_datenversion as dv  # noqa: E402
from orakel.kern.strategies import atr as referenz_atr  # noqa: E402

SCHEMA = "paper-testplan-of-setup-haeufigkeit-entwicklung.v1"
STANDARD_AUSGABE = "artifacts/paper-testplan"
BERICHT_JSON = "of-setup-haeufigkeit-entwicklung.json"
BERICHT_MD = "of-setup-haeufigkeit-entwicklung.md"
BERICHT_SHA = "of-setup-haeufigkeit-entwicklung.sha256"

O_POST_START = "2014-11-24T00:00:00Z"
CUTOFF = "2024-01-01T00:00:00Z"
DATENBASIS_REL = "daten/stufe1/prepared/h1-utc"
DATENVERSION = "utc"
A_MANIFEST_REL = "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json"
OF1_JSON_REL = "artifacts/paper-testplan/praeregistrierung-OF-1.json"
OF2_JSON_REL = "artifacts/paper-testplan/praeregistrierung-OF-2.json"
PROFIL_REL = "config/stufe1-utc.toml"
MANIFEST_REL = "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json"
QUALITAET_REL = "artifacts/stufe1-pruefung/qualitaet-A-utc.json"
CONFIG_REL = "config.toml"

OF1_SHA = "8d2293d3ba0fe0b615026bb721a45ee0809d062da07d2651c216750884e0161c"
OF2_SHA = "f1125b51bc1c05bb0d6a520cdff66adb7dc6e2914a88babd74fc716bf26db3ce"
A_MANIFEST_SHA = "82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3"
PROFIL_SHA = "26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3"
MANIFEST_SHA = "47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65"
QUALITAET_SHA = "0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8"
CONFIG_SHA = "950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055"

UNIVERSUM_ANZAHL = 559
UNIVERSUM_KANONIK_SHA = "a18f2e1b6ed738cd8ced747b3b3d1e43d0c110ac0621a8b4ebfc084f0f27e8e9"
MINDEST_SYMBOLE = 10
MINDEST_SETUPS = 25
ERWARTETE_SEITE_A_ENTWICKLUNG = 17021258
ERWARTETE_A_FENSTER = 6018284
ALT8 = frozenset({"AAPL", "AMD", "AMZN", "CSCO", "INTC", "IWM", "JPM", "KO"})
UNIVERSELLE_LUECKE = "Lücken im Zeitraster"

OF1_VARIANTEN: tuple[tuple[str, int], ...] = (
    ("OF-1-L20", 20),
    ("OF-1-L40", 40),
    ("OF-1-L55", 55),
)
OF2_VARIANTEN: tuple[tuple[str, int, float], ...] = (
    ("OF-2-N20", 20, 0.75),
    ("OF-2-N40", 40, 0.75),
    ("OF-2-N80", 80, 0.75),
)
OF2_FIX = {
    "zone_atr": 0.75,
    "wick_min": 0.20,
    "zonen_puffer_atr": 0.25,
    "atr_periode": 14,
    "stop_puffer_atr": 0.25,
    "tp_r": 2.0,
    "max_hold": 24,
    "spread_filter": "aus",
}

SPALTEN = (
    "ts", "open", "high", "low", "close", "tick_volume", "real_volume",
    "spread", "session_break",
)
TS_MUSTER = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

BINDUNGEN: tuple[tuple[str, str, str], ...] = (
    ("Praeregistrierung OF-1", OF1_JSON_REL, OF1_SHA),
    ("Praeregistrierung OF-2", OF2_JSON_REL, OF2_SHA),
    ("A-Fenster-Manifest", A_MANIFEST_REL, A_MANIFEST_SHA),
    ("Datenversionsprofil", PROFIL_REL, PROFIL_SHA),
    ("Umrechnungsmanifest", MANIFEST_REL, MANIFEST_SHA),
    ("Qualitaetsbericht", QUALITAET_REL, QUALITAET_SHA),
    ("config.toml", CONFIG_REL, CONFIG_SHA),
)


@dataclass(frozen=True)
class SymbolEntwicklung:
    """Nur geparste O-post-Entwicklungszeilen eines Symbols bis 2023-12-31."""

    symbol: str
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    tick_volume: np.ndarray
    dev_sha256: str
    o_pre_roh_zeilen: int
    erste_ts: str
    letzte_ts: str
    dev_kerzen: int


def _sha256(pfad: Path) -> str:
    return dv.datei_hash(pfad)


def _lies_json(pfad: Path) -> dict[str, Any]:
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar oder kein gueltiges JSON: {fehler}") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    return roh


def _kanonik_hash(symbole: list[str]) -> str:
    text = json.dumps(symbole, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pruefe_bindungen(root: Path = ROOT) -> dict[str, Any]:
    """Prueft alle Protokoll-, Datenbasis- und Konfigurationsbindungen."""
    for name, rel, soll in BINDUNGEN:
        pfad = root / rel
        if not pfad.is_file():
            raise SystemExit(f"Bindung fehlt: {name} ({rel})")
        ist = _sha256(pfad)
        if ist != soll:
            raise SystemExit(
                f"Bindung verletzt: {name} ({rel}) hat SHA-256 {ist} statt {soll}"
            )
    try:
        config_roh = tomllib.loads((root / CONFIG_REL).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as fehler:
        raise SystemExit(f"config.toml: nicht lesbar oder kein gueltiges TOML: {fehler}") from fehler
    if config_roh.get("paper", {}).get("order_freigabe") is not False:
        raise SystemExit("Paper-Sperre verletzt: order_freigabe ist nicht false")

    protokolle: dict[str, Any] = {}
    for name, rel, schluessel in (
        ("OF-1", OF1_JSON_REL, "of1"),
        ("OF-2", OF2_JSON_REL, "of2"),
    ):
        prot = _lies_json(root / rel)
        if prot.get("schema") != "paper-testplan-praeregistrierung.v1":
            raise SystemExit(f"Praeregistrierung {name}: unerwartetes Schema")
        if prot.get("familie") != name:
            raise SystemExit(f"Praeregistrierung {name}: falsche Familie")
        paper = prot.get("paper")
        if not isinstance(paper, dict):
            raise SystemExit(f"Praeregistrierung {name}: paper-Block fehlt")
        for flag, wert in (
            ("paper_only", True),
            ("order_freigabe", False),
            ("takt_aktiv", False),
            ("keine_order", True),
            ("keine_broker_anbindung", True),
            ("holdout_geoeffnet", False),
            ("seite_b_geoeffnet", False),
            ("alter_holdout_verbraucht", True),
        ):
            if paper.get(flag) is not wert:
                raise SystemExit(f"Praeregistrierung {name}: paper.{flag} weicht ab")
        datenbasis = prot.get("datenbasis", {})
        if datenbasis.get("a_fenster_manifest_sha256") != A_MANIFEST_SHA:
            raise SystemExit(f"Praeregistrierung {name}: A-Fenster-Bindung weicht ab")
        if datenbasis.get("datenbasis") != DATENBASIS_REL or datenbasis.get("datenversion") != DATENVERSION:
            raise SystemExit(f"Praeregistrierung {name}: Datenbasis weicht ab")
        universe = datenbasis.get("universe", {})
        symbole = universe.get("symbole")
        if not isinstance(symbole, list) or not all(isinstance(s, str) for s in symbole):
            raise SystemExit(f"Praeregistrierung {name}: Symbolliste fehlt oder ist ungueltig")
        if len(symbole) != UNIVERSUM_ANZAHL or len(set(symbole)) != UNIVERSUM_ANZAHL:
            raise SystemExit(f"Praeregistrierung {name}: Symbolliste hat nicht 559 eindeutige Symbole")
        if symbole != sorted(symbole):
            raise SystemExit(f"Praeregistrierung {name}: Symbolliste ist nicht sortiert")
        if universe.get("symbole_anzahl") != UNIVERSUM_ANZAHL:
            raise SystemExit(f"Praeregistrierung {name}: symbole_anzahl weicht ab")
        if _kanonik_hash(symbole) != UNIVERSUM_KANONIK_SHA:
            raise SystemExit(f"Praeregistrierung {name}: Kanonik-Hash der Symbolliste weicht ab")
        setup = prot.get("setup_haeufigkeit", {})
        if "mindestens 10 der 559 Symbole mit mindestens 25 rohen Setups" not in str(
            setup.get("mindestbedingung_je_variante", "")
        ):
            raise SystemExit(f"Praeregistrierung {name}: Setup-Mindestbedingung weicht ab")
        if "O-post-Entwicklung bis 2023-12-31" not in str(setup.get("zeitpunkt", "")):
            raise SystemExit(f"Praeregistrierung {name}: Setup-Zeitpunkt weicht ab")
        protokolle[schluessel] = prot

    if protokolle["of1"]["datenbasis"]["universe"]["symbole"] != protokolle["of2"]["datenbasis"]["universe"]["symbole"]:
        raise SystemExit("OF-1 und OF-2 binden unterschiedliche Symbollisten")
    stand1 = protokolle["of1"].get("stand")
    stand2 = protokolle["of2"].get("stand")
    if not isinstance(stand1, str) or not stand1 or stand1 != stand2:
        raise SystemExit("OF-1/OF-2: Stand fehlt oder weicht ab")
    protokolle["stand"] = stand1

    parameter1 = protokolle["of1"].get("parameter", {})
    erwartet1 = [{"variante": name, "L": L} for name, L in OF1_VARIANTEN]
    if parameter1.get("varianten") != erwartet1 or parameter1.get("anzahl_varianten") != len(OF1_VARIANTEN):
        raise SystemExit("OF-1: Varianten weichen von den gebundenen Varianten ab")
    fest1 = parameter1.get("feste_parameter", {})
    if (
        fest1.get("atr_periode") != 14
        or fest1.get("stop_puffer_atr") != 0.25
        or fest1.get("tp_r") != 2.0
        or fest1.get("max_hold") != 24
        or fest1.get("spread_filter") != "aus"
    ):
        raise SystemExit("OF-1: feste Parameter weichen ab")

    parameter2 = protokolle["of2"].get("parameter", {})
    erwartet2 = [
        {"variante": name, "profil_fenster": N, "zone_atr": zone}
        for name, N, zone in OF2_VARIANTEN
    ]
    if parameter2.get("varianten") != erwartet2 or parameter2.get("anzahl_varianten") != len(OF2_VARIANTEN):
        raise SystemExit("OF-2: Varianten weichen von den gebundenen Varianten ab")
    fest2 = parameter2.get("feste_parameter", {})
    for key, soll in OF2_FIX.items():
        if fest2.get(key) != soll:
            raise SystemExit(f"OF-2: fester Parameter {key} weicht ab")
    return protokolle


def pruefe_manifest_und_universum(
    root: Path, bindungen: dict[str, Any]
) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Prueft A-Fenster-Manifest, Qualitaetsbericht und das 559er-Universum."""
    manifest = _lies_json(root / A_MANIFEST_REL)
    if manifest.get("schema") != "paper-testplan-a-fenster.v1":
        raise SystemExit("A-Fenster-Manifest: unerwartetes Schema")
    fenster = manifest.get("fenster", {})
    if (
        fenster.get("entwicklung_bis_utc_exklusiv") != CUTOFF
        or fenster.get("versiegelt") is not True
        or fenster.get("holdout_geoeffnet") is not False
        or fenster.get("seite_b_geoeffnet") is not False
        or fenster.get("holdout_kerzen_gelesen") is not False
    ):
        raise SystemExit("A-Fenster-Manifest: Fensterbindung oder Versiegelung weicht ab")
    bindung = manifest.get("bindung", {})
    for key, soll in (
        ("profil_sha256", PROFIL_SHA),
        ("umrechnungsmanifest_sha256", MANIFEST_SHA),
        ("qualitaetsbericht_sha256", QUALITAET_SHA),
        ("config_sha256_roh", CONFIG_SHA),
    ):
        if bindung.get(key) != soll:
            raise SystemExit(f"A-Fenster-Manifest: Bindung {key} weicht ab")
    summen = manifest.get("summen", {})
    if (
        summen.get("dateien") != 1206
        or summen.get("o_post_entwicklung") != ERWARTETE_SEITE_A_ENTWICKLUNG
        or summen.get("a_fenster") != ERWARTETE_A_FENSTER
        or summen.get("holdout_geoeffnet") is not False
        or summen.get("seite_b_geoeffnet") is not False
        or summen.get("holdout_kerzen_gelesen") is not False
    ):
        raise SystemExit("A-Fenster-Manifest: Summen weichen ab")
    o_pre_sperre = manifest.get("o_pre_sperre", {})
    if o_pre_sperre.get("status") != "UNVERIFIED" or o_pre_sperre.get("nutzung_utc_sensitiv") != "gesperrt_bis_freigabe":
        raise SystemExit("A-Fenster-Manifest: O-pre-Sperre weicht ab")
    entwicklung = manifest.get("entwicklung", {})
    if entwicklung.get("zeilen") != ERWARTETE_SEITE_A_ENTWICKLUNG:
        raise SystemExit("A-Fenster-Manifest: Entwicklungszeilen weichen ab")
    dateien = manifest.get("dateien")
    if not isinstance(dateien, list) or len(dateien) != 1206:
        raise SystemExit("A-Fenster-Manifest: Dateiliste unvollstaendig")
    of_universum = manifest.get("of_universum", {})
    if (
        of_universum.get("symbole_anzahl") != UNIVERSUM_ANZAHL
        or of_universum.get("symbole_kanonik_sha256") != UNIVERSUM_KANONIK_SHA
    ):
        raise SystemExit("A-Fenster-Manifest: OF-Universum-Bindung weicht ab")
    symbole_vorab = bindungen["of1"]["datenbasis"]["universe"]["symbole"]
    if of_universum.get("symbole_sortiert") != symbole_vorab:
        raise SystemExit("A-Fenster-Manifest: OF-Universum weicht von der Praeregistrierung ab")

    qualitaet = _lies_json(root / QUALITAET_REL)
    q_dateien = qualitaet.get("kandidaten")
    if not isinstance(q_dateien, list) or len(q_dateien) != 1206:
        raise SystemExit("Qualitaetsbericht: Kandidatenliste unvollstaendig")
    quality_by_symbol: dict[str, dict[str, Any]] = {}
    for q in q_dateien:
        if not isinstance(q, dict) or not isinstance(q.get("symbol"), str):
            raise SystemExit("Qualitaetsbericht: ungueltiger Kandidateneintrag")
        if q["symbol"] in quality_by_symbol:
            raise SystemExit(f"Qualitaetsbericht: doppeltes Symbol {q['symbol']}")
        quality_by_symbol[q["symbol"]] = q

    manifest_by_symbol: dict[str, dict[str, Any]] = {}
    ausgewaehlt: list[str] = []
    for eintrag in dateien:
        if not isinstance(eintrag, dict) or not isinstance(eintrag.get("symbol"), str):
            raise SystemExit("A-Fenster-Manifest: ungueltiger Dateieintrag")
        symbol = eintrag["symbol"]
        if symbol in manifest_by_symbol:
            raise SystemExit(f"A-Fenster-Manifest: doppeltes Symbol {symbol}")
        manifest_by_symbol[symbol] = eintrag
        q = quality_by_symbol.get(symbol)
        if q is None:
            raise SystemExit(f"Qualitaetsbericht: Symbol {symbol} fehlt")
        for feld, q_feld in (
            ("ziel_sha256", "ziel_sha256"),
            ("nicht_ts_sha256", "nicht_ts_sha256"),
            ("zeilen", "kerzen"),
            ("dev_n", "dev_n"),
            ("a_fenster", "kerzen_holdout"),
            ("von_utc", "von_utc"),
            ("bis_utc", "bis_utc"),
        ):
            if eintrag.get(feld) != q.get(q_feld):
                raise SystemExit(f"Qualitaetsbericht: {symbol}.{q_feld} weicht vom Manifest ab")
        if eintrag.get("qualitaet_ok") != q.get("ok") or eintrag.get("qualitaet_warnungen") != q.get("warnungen"):
            raise SystemExit(f"A-Fenster-Manifest: Qualitaetsfelder fuer {symbol} weichen ab")
        stoer = [w for w in q.get("warnungen", []) if UNIVERSELLE_LUECKE not in w]
        if eintrag.get("qualitaet_stoerwarnungen") != stoer:
            raise SystemExit(f"A-Fenster-Manifest: Stoerwarnungen fuer {symbol} weichen ab")
        if eintrag.get("o_pre") != q.get("segmente", {}).get("O-pre"):
            raise SystemExit(f"Qualitaetsbericht: O-pre-Zeilen fuer {symbol} weichen ab")
        if eintrag.get("o_post") != q.get("segmente", {}).get("O-post"):
            raise SystemExit(f"Qualitaetsbericht: O-post-Zeilen fuer {symbol} weichen ab")
        if eintrag.get("n") != q.get("segmente", {}).get("N"):
            raise SystemExit(f"Qualitaetsbericht: N-Zeilen fuer {symbol} weichen ab")
        if (
            eintrag.get("o_post_entwicklung") != eintrag.get("dev_n", 0) - eintrag.get("o_pre", 0)
            or eintrag.get("a_fenster") != eintrag.get("zeilen", 0) - eintrag.get("dev_n", 0)
            or eintrag.get("o_post_im_a_fenster") != eintrag.get("o_post", 0) - eintrag.get("o_post_entwicklung", 0)
        ):
            raise SystemExit(f"A-Fenster-Manifest: Zeilenbilanz fuer {symbol} inkonsistent")
        if (
            symbol not in ALT8
            and eintrag.get("o_post_entwicklung", 0) >= 8000
            and eintrag.get("a_fenster", 0) >= 2000
            and q.get("ok") is True
            and q.get("fehler") == []
            and all(UNIVERSELLE_LUECKE in w for w in q.get("warnungen", []))
        ):
            ausgewaehlt.append(symbol)
    if set(quality_by_symbol) != set(manifest_by_symbol):
        raise SystemExit("Qualitaetsbericht und A-Fenster-Manifest haben verschiedene Symbole")
    ausgewaehlt.sort()
    if ausgewaehlt != symbole_vorab:
        raise SystemExit("Rekonstruiertes Universum weicht von der gebundenen Symbolliste ab")

    try:
        version = dv.lade_datenversion(pfad=root / PROFIL_REL)
    except SystemExit as fehler:
        raise SystemExit(f"Datenversion nicht gebunden: {fehler}") from fehler
    if version.name != DATENVERSION:
        raise SystemExit("Datenversion ist nicht utc")
    if set(version.eintraege) != set(manifest_by_symbol):
        raise SystemExit("Umrechnungsmanifest und A-Fenster-Manifest haben verschiedene Symbole")
    for symbol, eintrag in manifest_by_symbol.items():
        ve = version.eintrag(symbol)
        for feld in ("symbol", "datei", "zeilen", "ziel_sha256", "nicht_ts_sha256", "dev_n", "von_utc", "bis_utc"):
            if eintrag.get(feld) != ve.get(feld):
                raise SystemExit(f"Umrechnungsmanifest: {symbol}.{feld} weicht vom A-Fenster-Manifest ab")
        segmente = ve.get("segmente", {})
        if (
            eintrag.get("o_pre") != segmente.get("O-pre")
            or eintrag.get("o_post") != segmente.get("O-post")
            or eintrag.get("n") != segmente.get("N")
        ):
            raise SystemExit(f"Umrechnungsmanifest: Segmente fuer {symbol} weichen ab")
    summen_universum = {
        "symbole": len(ausgewaehlt),
        "o_post_entwicklung": sum(manifest_by_symbol[s]["o_post_entwicklung"] for s in ausgewaehlt),
        "o_pre": sum(manifest_by_symbol[s]["o_pre"] for s in ausgewaehlt),
        "a_fenster": sum(manifest_by_symbol[s]["a_fenster"] for s in ausgewaehlt),
    }
    return manifest_by_symbol, summen_universum


def _parse_ts(ts: str, symbol: str) -> datetime:
    if not TS_MUSTER.fullmatch(ts):
        raise SystemExit(f"{symbol}: Entwicklungs-Zeitstempel ungueltig: {ts!r}")
    try:
        zeit = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as fehler:
        raise SystemExit(f"{symbol}: Entwicklungs-Zeitstempel unlesbar: {ts!r}") from fehler
    if zeit.weekday() == 6:
        raise SystemExit(f"{symbol}: Sonntag in UTC-Reihe: {ts}")
    if not 12 <= zeit.hour <= 21:
        raise SystemExit(f"{symbol}: UTC-Stunde ausserhalb 12..21: {ts}")
    return zeit


def _lies_symbol_entwicklung(
    pfad: Path,
    *,
    symbol: str,
    erwartete_zeilen: int,
    erwartete_o_pre: int,
    erwarteter_ziel_sha: str,
) -> SymbolEntwicklung:
    """Prueft die volle Dateibindung und parst nur O-post-Entwicklung < 2024."""
    pfad = Path(pfad)
    if not pfad.is_file():
        raise SystemExit(f"{symbol}: Datei fehlt: {pfad}")
    ist = _sha256(pfad)
    if ist != erwarteter_ziel_sha:
        raise SystemExit(
            f"{symbol}: Datei-SHA-256 {ist} statt gebundenem Ziel {erwarteter_ziel_sha}"
        )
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

    try:
        with gzip.open(pfad, "rt", encoding="utf-8", newline="") as datei:
            kopf = datei.readline().rstrip("\r\n")
            if tuple(kopf.split(",")) != SPALTEN:
                raise SystemExit(f"{symbol}: Spalten weichen vom Manifest ab")
            for roh in datei:
                zeile = roh.rstrip("\r\n")
                if not zeile:
                    continue
                if len(zeile) < 20 or zeile[10] != "T":
                    raise SystemExit(f"{symbol}: Zeile ohne gueltigen Zeitstempel vor CUTOFF")
                ts = zeile[:20]
                if ts >= CUTOFF:
                    break  # versiegeltes A-Fenster: nicht parsen
                if ts < O_POST_START:
                    o_pre += 1  # O-pre: nur Rohtext anhand des Zeitstempels ueberspringen
                    continue
                teile = zeile.split(",")
                if len(teile) != len(SPALTEN):
                    raise SystemExit(f"{symbol}: Zeile mit falscher Spaltenzahl: {ts}")
                if letzter_dev_ts is not None and ts <= letzter_dev_ts:
                    raise SystemExit(f"{symbol}: Entwicklungs-Zeitstempel nicht streng aufsteigend: {ts}")
                _parse_ts(ts, symbol)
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
                opens.append(open_)
                highs.append(high)
                lows.append(low)
                closes.append(close)
                volumina.append(tick_volume)
                hasher.update((zeile + "\n").encode("utf-8"))
    except OSError as fehler:
        raise SystemExit(f"{symbol}: Datei nicht lesbar: {pfad}: {fehler}") from fehler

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
    if not (O_POST_START <= erster_dev_ts <= letzte_dev_ts < CUTOFF):
        raise SystemExit(f"{symbol}: Entwicklungs-Zeitgrenzen ausserhalb des Fensters")
    return SymbolEntwicklung(
        symbol=symbol,
        open=np.asarray(opens, dtype=np.float64),
        high=np.asarray(highs, dtype=np.float64),
        low=np.asarray(lows, dtype=np.float64),
        close=np.asarray(closes, dtype=np.float64),
        tick_volume=np.asarray(volumina, dtype=np.float64),
        dev_sha256=hasher.hexdigest(),
        o_pre_roh_zeilen=o_pre,
        erste_ts=erster_dev_ts,
        letzte_ts=letzte_dev_ts,
        dev_kerzen=len(closes),
    )


# ---------------------------------------------------------------------------
# OF-1: Level und Sweep

def of1_setup_maske(low: np.ndarray, close: np.ndarray, L: int) -> np.ndarray:
    """Rohe OF-1-Setup-Kerzen: low[i] < min(low[i-L:i]) und close[i] > Level."""
    low_a = np.asarray(low, dtype=np.float64)
    close_a = np.asarray(close, dtype=np.float64)
    if low_a.ndim != 1 or close_a.ndim != 1 or len(low_a) != len(close_a):
        raise ValueError("OF-1: low und close muessen gleich lange 1D-Reihen sein")
    if L < 1:
        raise ValueError("OF-1: L muss mindestens 1 sein")
    n = len(low_a)
    maske = np.zeros(n, dtype=bool)
    if n <= L:
        return maske
    level = sliding_window_view(low_a, L)[: n - L].min(axis=1)
    maske[L:] = (low_a[L:] < level) & (close_a[L:] > level)
    return maske


def zaehle_of1_setups(low: np.ndarray, close: np.ndarray, L: int) -> int:
    return int(np.count_nonzero(of1_setup_maske(low, close, L)))


# ---------------------------------------------------------------------------
# OF-2: ATR, LVN-Zone und Setup

def atr14(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    """ATR(14) exakt wie orakel.kern.strategies.atr."""
    h = np.asarray(high, dtype=np.float64)
    l = np.asarray(low, dtype=np.float64)
    c = np.asarray(close, dtype=np.float64)
    if h.ndim != 1 or l.ndim != 1 or c.ndim != 1 or not (len(h) == len(l) == len(c)):
        raise ValueError("ATR: high, low und close muessen gleich lange 1D-Reihen sein")
    if len(h) == 0:
        return np.empty(0, dtype=np.float64)
    df = pd.DataFrame({"high": h, "low": l, "close": c})
    return referenz_atr(df, 14).to_numpy(dtype=np.float64)


def lvn_zone_direkt(
    high: np.ndarray,
    low: np.ndarray,
    volume: np.ndarray,
    atr_werte: np.ndarray,
    i: int,
    N: int,
    zone_atr: float = 0.75,
) -> tuple[float, float] | None:
    """Direkte Referenz der LVN-Zone nach Art von _hvn_zone (schwaechstes Feld).

    Dient als lesbare Referenz fuer Tests; die Produktion nutzt die vektorisierte
    Variante ``lvn_zone_vektorisiert`` mit identischer Feldverteilung.
    """
    if N < 2 or zone_atr <= 0 or i < N:
        return None
    if i < 0 or i >= len(high):
        return None
    h_arr = np.asarray(high, dtype=np.float64)
    l_arr = np.asarray(low, dtype=np.float64)
    v_arr = np.asarray(volume, dtype=np.float64)
    a_arr = np.asarray(atr_werte, dtype=np.float64)
    h = h_arr[i - N:i]
    l = l_arr[i - N:i]
    v = v_arr[i - N:i]
    if not (np.isfinite(h).all() and np.isfinite(l).all() and np.isfinite(v).all()):
        return None
    if np.any(v < 0) or np.any(h < l):
        return None
    unten = float(np.min(l))
    oben = float(np.max(h))
    if not np.isfinite(unten) or not np.isfinite(oben) or oben <= unten:
        return None
    atr_prev = float(a_arr[i - 1])
    if not np.isfinite(atr_prev) or atr_prev <= 0:
        return None
    breite = zone_atr * atr_prev
    if not np.isfinite(breite) or breite <= 0:
        return None
    anzahl = int(np.ceil((oben - unten) / breite))
    if anzahl < 1:
        return None
    if anzahl > 200:
        breite = (oben - unten) / 200.0
        anzahl = 200
    historie = np.zeros(anzahl, dtype=np.float64)
    for j in range(N):
        von = int(np.floor((l[j] - unten) / breite))
        bis = int(np.floor((h[j] - unten) / breite))
        von = max(0, min(anzahl - 1, von))
        bis = max(0, min(anzahl - 1, bis))
        if bis < von:
            continue
        historie[von:bis + 1] += float(v[j]) / (bis - von + 1)
    if float(historie.sum()) <= 0:
        return None
    positiv = historie > 0
    if not bool(np.any(positiv)):
        return None
    bester = int(np.argmin(np.where(positiv, historie, np.inf)))
    zone_unten = unten + bester * breite
    return zone_unten, zone_unten + breite


def lvn_zone_vektorisiert(
    high: np.ndarray,
    low: np.ndarray,
    volume: np.ndarray,
    atr_werte: np.ndarray,
    i_idx: np.ndarray,
    N: int,
    zone_atr: float = 0.75,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vektorisierte LVN-Zonen fuer Zielindizes i_idx (gleiche Regeln wie direkt).

    Rueckgabe: (zone_unten, zone_oben, gueltig), jeweils gleiche Laenge wie i_idx.
    Die Histogramm-Addition erfolgt je Feld in aufsteigender Kerzenreihenfolge wie
    in ``_hvn_zone``/``lvn_zone_direkt``; damit bleiben Gleichstaende exakt und
    das tiefere Feld gewinnt.
    """
    h_arr = np.asarray(high, dtype=np.float64)
    l_arr = np.asarray(low, dtype=np.float64)
    v_arr = np.asarray(volume, dtype=np.float64)
    a_arr = np.asarray(atr_werte, dtype=np.float64)
    idx = np.asarray(i_idx, dtype=np.int64)
    if idx.ndim != 1:
        raise ValueError("LVN: i_idx muss eine 1D-Reihe sein")
    n = len(h_arr)
    if l_arr.shape != (n,) or v_arr.shape != (n,) or a_arr.shape != (n,):
        raise ValueError("LVN: high, low, volume und atr muessen gleich lang sein")
    if idx.size and (int(idx.min()) < 0 or int(idx.max()) >= n):
        raise ValueError("LVN: Zielindex ausserhalb der Reihe")
    k_all = idx.size
    unten_out = np.full(k_all, np.nan, dtype=np.float64)
    oben_out = np.full(k_all, np.nan, dtype=np.float64)
    gueltig = np.zeros(k_all, dtype=bool)
    if N < 2 or zone_atr <= 0 or n <= N or k_all == 0:
        return unten_out, oben_out, gueltig

    pos = np.flatnonzero(idx >= N)
    if pos.size == 0:
        return unten_out, oben_out, gueltig
    i_pos = idx[pos]
    rows = i_pos - N
    h_view = sliding_window_view(h_arr, N)
    l_view = sliding_window_view(l_arr, N)
    v_view = sliding_window_view(v_arr, N)
    hwin = h_view[rows]
    lwin = l_view[rows]
    vwin = v_view[rows]
    unten = np.min(lwin, axis=1)
    oben = np.max(hwin, axis=1)
    spanne = oben - unten
    w0 = zone_atr * a_arr[i_pos - 1]
    profil_ok = (
        np.isfinite(hwin).all(axis=1)
        & np.isfinite(lwin).all(axis=1)
        & np.isfinite(vwin).all(axis=1)
        & (vwin >= 0.0).all(axis=1)
        & (hwin >= lwin).all(axis=1)
    )
    guelt = (
        profil_ok
        & np.isfinite(unten)
        & np.isfinite(oben)
        & (spanne > 0.0)
        & np.isfinite(w0)
        & (w0 > 0.0)
    )
    if not bool(guelt.any()):
        return unten_out, oben_out, gueltig

    gpos = pos[guelt]
    h = hwin[guelt]
    l = lwin[guelt]
    v = vwin[guelt]
    unten_g = unten[guelt]
    oben_g = oben[guelt]
    spanne_g = oben_g - unten_g
    w0_g = w0[guelt]
    anzahl_roh = np.ceil(spanne_g / w0_g)
    ueber_200 = anzahl_roh > 200.0
    breite = np.where(ueber_200, spanne_g / 200.0, w0_g)
    anzahl = np.minimum(anzahl_roh, 200.0).astype(np.int64)
    anzahl = np.maximum(anzahl, 1)
    kv = h.shape[0]
    von = np.floor((l - unten_g[:, None]) / breite[:, None]).astype(np.int64)
    bis = np.floor((h - unten_g[:, None]) / breite[:, None]).astype(np.int64)
    np.clip(von, 0, anzahl[:, None] - 1, out=von)
    np.clip(bis, 0, anzahl[:, None] - 1, out=bis)

    max_bins = int(anzahl.max())
    historie = np.zeros((kv, max_bins), dtype=np.float64)
    alle_zeilen = np.arange(kv)
    for j in range(N):
        vj = v[:, j]
        von_j = von[:, j]
        bis_j = bis[:, j]
        laenge = bis_j - von_j + 1
        betrag = vj / laenge
        max_laenge = int(laenge.max())
        # k=0 beruehrt jedes Feld einer Kerze; weitere k nur bei groesseren Spannen.
        historie[alle_zeilen, von_j] += betrag
        for k in range(1, max_laenge):
            maske = laenge > k
            if not bool(maske.any()):
                break
            historie[alle_zeilen[maske], von_j[maske] + k] += betrag[maske]

    positiv = historie > 0.0
    hat_positiv = positiv.any(axis=1)
    if not bool(hat_positiv.any()):
        return unten_out, oben_out, gueltig
    idx_feld = np.argmin(np.where(positiv, historie, np.inf), axis=1)
    ok_g = np.flatnonzero(hat_positiv)
    ziel_pos = gpos[ok_g]
    zone_unten = unten_g[ok_g] + idx_feld[ok_g] * breite[ok_g]
    unten_out[ziel_pos] = zone_unten
    oben_out[ziel_pos] = zone_unten + breite[ok_g]
    gueltig[ziel_pos] = True
    return unten_out, oben_out, gueltig


def of2_setup_maske(
    open_: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    volume: np.ndarray,
    N: int,
    *,
    zone_atr: float = 0.75,
    wick_min: float = 0.20,
    puffer_atr: float = 0.25,
    atr_werte: np.ndarray | None = None,
) -> np.ndarray:
    """Rohe OF-2-Setup-Kerzen (ohne Positionsstatus, Stop/Ziel, Kosten).

    ``volume`` ist das gebundene ``tick_volume`` der O-post-Reihe; die
    Manifestspalten schreiben ``tick_volume`` vor, daher ist kein
    DataFrame-Spaltenfallback auf ``volume`` noetig.
    """
    o = np.asarray(open_, dtype=np.float64)
    h = np.asarray(high, dtype=np.float64)
    l = np.asarray(low, dtype=np.float64)
    c = np.asarray(close, dtype=np.float64)
    v = np.asarray(volume, dtype=np.float64)
    if o.ndim != 1 or not (len(o) == len(h) == len(l) == len(c) == len(v)):
        raise ValueError("OF-2: open, high, low, close und volume muessen gleich lang sein")
    if N < 2:
        raise ValueError("OF-2: N muss mindestens 2 sein")
    if zone_atr <= 0 or wick_min < 0 or puffer_atr < 0:
        raise ValueError("OF-2: ungueltige feste Parameter")
    n = len(c)
    maske = np.zeros(n, dtype=bool)
    start = max(N, 14)  # ATR(14) braucht Index i-1 >= 13, also i >= 14
    if n <= start:
        return maske
    if atr_werte is None:
        atr_arr = atr14(h, l, c)
    else:
        atr_arr = np.asarray(atr_werte, dtype=np.float64)
        if atr_arr.shape != (n,):
            raise ValueError("OF-2: atr_werte muss dieselbe Laenge wie die Kerzen haben")

    i_all = np.arange(start, n, dtype=np.int64)
    rows = i_all - N
    l_view = sliding_window_view(l, N)
    h_view = sliding_window_view(h, N)
    roll_min = np.min(l_view[: n - N], axis=1)
    roll_max = np.max(h_view[: n - N], axis=1)
    unten = roll_min[rows]
    oben = roll_max[rows]
    atr_i = atr_arr[i_all]
    atr_prev = atr_arr[i_all - 1]
    o_i = o[i_all]
    h_i = h[i_all]
    l_i = l[i_all]
    c_i = c[i_all]
    w0 = zone_atr * atr_prev
    w0_sicher = np.where(np.isfinite(w0) & (w0 > 0.0), w0, 0.0)
    spanne = oben - unten
    wick = (np.minimum(o_i, c_i) - l_i) / np.maximum(h_i - l_i, 1e-12)

    # Notwendige Vorfilter ohne Zone; sie koennen kein echtes Setup entfernen.
    basis_gueltig = (
        np.isfinite(atr_i)
        & (atr_i > 0.0)
        & np.isfinite(atr_prev)
        & (atr_prev > 0.0)
        & np.isfinite(unten)
        & np.isfinite(oben)
        & (spanne > 0.0)
        & np.isfinite(w0)
        & (w0 > 0.0)
        & np.isfinite(wick)
        & (wick >= wick_min)
    )
    ankunft_notwendig = c[i_all - 1] > unten
    beruehrung_notwendig = (l_i <= oben + w0_sicher) & (h_i >= unten)
    rueckkehr_notwendig = (
        (c_i >= unten)
        & (c_i <= oben + w0_sicher + puffer_atr * np.where(np.isfinite(atr_i), atr_i, 0.0))
    )
    kandidiert = i_all[
        basis_gueltig & ankunft_notwendig & beruehrung_notwendig & rueckkehr_notwendig
    ]
    if kandidiert.size == 0:
        return maske

    zone_unten, zone_oben, zone_ok = lvn_zone_vektorisiert(
        h, l, v, atr_arr, kandidiert, N, zone_atr
    )
    if not bool(zone_ok.any()):
        return maske
    o_k = o[kandidiert]
    h_k = h[kandidiert]
    l_k = l[kandidiert]
    c_k = c[kandidiert]
    atr_k = atr_arr[kandidiert]
    atr_prev_k = atr_arr[kandidiert - 1]
    wick_k = (np.minimum(o_k, c_k) - l_k) / np.maximum(h_k - l_k, 1e-12)
    setup = (
        zone_ok
        & np.isfinite(zone_unten)
        & np.isfinite(zone_oben)
        & np.isfinite(atr_k)
        & (atr_k > 0.0)
        & np.isfinite(atr_prev_k)
        & (atr_prev_k > 0.0)
        & (c[kandidiert - 1] > zone_oben)
        & (l_k <= zone_oben)
        & (h_k >= zone_unten)
        & (wick_k >= wick_min)
        & (c_k >= zone_unten)
        & (c_k <= zone_oben + puffer_atr * atr_k)
    )
    maske[kandidiert[setup]] = True
    return maske


def zaehle_of2_setups(
    open_: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    volume: np.ndarray,
    N: int,
    *,
    zone_atr: float = 0.75,
    wick_min: float = 0.20,
    puffer_atr: float = 0.25,
    atr_werte: np.ndarray | None = None,
) -> int:
    return int(
        np.count_nonzero(
            of2_setup_maske(
                open_, high, low, close, volume, N,
                zone_atr=zone_atr, wick_min=wick_min,
                puffer_atr=puffer_atr, atr_werte=atr_werte,
            )
        )
    )


# ---------------------------------------------------------------------------
# Bericht

def _varianten_statistik(
    symbole: list[dict[str, Any]],
    varianten: list[tuple[str, str, dict[str, Any]]],
) -> dict[str, Any]:
    ergebnis: dict[str, Any] = {}
    for name, familie, parameter in varianten:
        werte = [int(s[name]) for s in symbole]
        qualifiziert = [
            str(s["symbol"]) for s in symbole if int(s[name]) >= MINDEST_SETUPS
        ]
        machbar = len(qualifiziert) >= MINDEST_SYMBOLE
        ergebnis[name] = {
            "familie": familie,
            "parameter": dict(parameter),
            "kandidaten": len(symbole),
            "rohe_setups_gesamt": int(sum(werte)),
            "symbole_mit_setups": int(sum(1 for w in werte if w > 0)),
            "symbole_mit_mindestens_25_setups": len(qualifiziert),
            "symbole_qualifiziert": qualifiziert,
            "machbar": machbar,
            "status": "machbar" if machbar else "nicht_machbar",
            "mindestbedingung": {
                "mindestens_symbole": MINDEST_SYMBOLE,
                "mindestens_setups_je_symbol": MINDEST_SETUPS,
                "symbole_gesamt": len(symbole),
                "erfuellt": machbar,
            },
            "verteilung": {
                "min": int(min(werte)),
                "median": float(median(werte)),
                "max": int(max(werte)),
                "mittel": float(sum(werte) / len(werte)),
            },
        }
    return ergebnis


def _json_bereinigen(wert: Any) -> Any:
    if isinstance(wert, dict):
        return {str(k): _json_bereinigen(v) for k, v in wert.items()}
    if isinstance(wert, (list, tuple)):
        return [_json_bereinigen(v) for v in wert]
    if isinstance(wert, np.integer):
        return int(wert)
    if isinstance(wert, np.floating):
        w = float(wert)
        return w if math.isfinite(w) else None
    if isinstance(wert, float):
        return wert if math.isfinite(wert) else None
    return wert


def _schreibe_artefakte_atomar(ziel: Path, dateien: dict[str, str]) -> None:
    """Schreibt mehrere Textdateien atomar mit Rollback bei einem Fehler."""
    tmp_pfade: list[tuple[Path, Path]] = []
    sicherungen: list[tuple[Path, Path]] = []
    ersetzt: list[Path] = []
    fehlende_ordner: list[Path] = []
    aktuell = ziel
    while not aktuell.exists():
        fehlende_ordner.append(aktuell)
        if aktuell.parent == aktuell:
            break
        aktuell = aktuell.parent
    try:
        ziel.mkdir(parents=True, exist_ok=True)
        for name, inhalt in dateien.items():
            ziel_pfad = ziel / name
            tmp_pfad = ziel_pfad.with_name(name + ".tmp")
            tmp_pfad.write_text(inhalt, encoding="utf-8", newline="\n")
            tmp_pfade.append((tmp_pfad, ziel_pfad))
        for _, ziel_pfad in tmp_pfade:
            if ziel_pfad.exists():
                sicherung = ziel_pfad.with_name(ziel_pfad.name + ".bak")
                ziel_pfad.replace(sicherung)
                sicherungen.append((ziel_pfad, sicherung))
        for tmp_pfad, ziel_pfad in tmp_pfade:
            tmp_pfad.replace(ziel_pfad)
            ersetzt.append(ziel_pfad)
    except BaseException:
        for ziel_pfad in reversed(ersetzt):
            try:
                ziel_pfad.unlink(missing_ok=True)
            except OSError:
                pass
        for ziel_pfad, sicherung in reversed(sicherungen):
            try:
                sicherung.replace(ziel_pfad)
            except OSError:
                pass
        for tmp_pfad, _ in tmp_pfade:
            try:
                tmp_pfad.unlink(missing_ok=True)
            except OSError:
                pass
        for ordner in fehlende_ordner:
            try:
                ordner.rmdir()
            except OSError:
                break
        raise
    else:
        for _, sicherung in sicherungen:
            try:
                sicherung.unlink(missing_ok=True)
            except OSError:
                pass


def _fmt_int(wert: int) -> str:
    return f"{int(wert):,}".replace(",", ".")


def _md_bericht(bericht: dict[str, Any]) -> str:
    zeilen: list[str] = []
    z = bericht["zusammenfassung"]
    bindung = bericht["bindung"]
    fenster = bericht["fenster"]
    zeilen.append("# OF-1/OF-2: Reine Setup-Häufigkeit auf der O-post-Entwicklung")
    zeilen.append("")
    zeilen.append(f"**Stand:** {bericht['stand']}")
    zeilen.append("")
    zeilen.append(f"**Status:** `{bericht['status']}`")
    zeilen.append("")
    zeilen.append(
        "Nur O-post-Entwicklungszeilen mit UTC-Zeitstempel vor 2024-01-01 wurden "
        "geparst. Kein Holdout, kein A-Fenster, kein O-pre-Wert, keine Seite B und "
        "kein alter 8-Symbol-Holdout wurden geöffnet. Es wurden keine PnL, keine "
        "Strategie und kein Experimentregister gerechnet. **Paper only:** "
        "`order_freigabe = false`."
    )
    zeilen.append("")
    zeilen.append("## Ergebnis der Setup-Zählung")
    zeilen.append("")
    zeilen.append(
        "| Variante | Parameter | Rohe Setups gesamt | Symbole mit Setups | "
        "Symbole ≥ 25 Setups | Machbar (≥ 10 Symbole) | Status |"
    )
    zeilen.append("| --- | --- | ---: | ---: | ---: | --- | --- |")
    for name in bericht["variante_reihenfolge"]:
        v = bericht["varianten"][name]
        if v["familie"] == "OF-1":
            parameter = f"L = {v['parameter']['L']}"
        else:
            parameter = f"N = {v['parameter']['profil_fenster']}, zone_atr = {str(v['parameter']['zone_atr']).replace('.', ',')}"
        zeilen.append(
            f"| `{name}` | {parameter} | {_fmt_int(v['rohe_setups_gesamt'])} "
            f"| {_fmt_int(v['symbole_mit_setups'])} "
            f"| {_fmt_int(v['symbole_mit_mindestens_25_setups'])} "
            f"| {'ja' if v['machbar'] else 'nein'} | `{v['status']}` |"
        )
    zeilen.append("")
    zeilen.append(
        "Mindestbedingung je Variante: mindestens 10 der 559 Symbole mit mindestens "
        "25 rohen Setups auf O-post-Entwicklung. Die Schwelle wird nicht gesenkt; "
        "alle Zählungen je Symbol stehen unten."
    )
    zeilen.append("")
    zeilen.append("## Bindung und Fenster")
    zeilen.append("")
    zeilen.append("| Bindung | Pfad | SHA-256 |")
    zeilen.append("| --- | --- | --- |")
    for name in (
        "werkzeug", "praeregistrierung_of1", "praeregistrierung_of2",
        "a_fenster_manifest", "profil", "manifest", "qualitaet", "config",
    ):
        e = bindung[name]
        zeilen.append(f"| {name} | `{e['pfad']}` | `{e['sha256']}` |")
    u = bindung["universum"]
    zeilen.append("")
    zeilen.append(
        f"- Universum: **{_fmt_int(u['symbole_anzahl'])} Symbole**, Kanonik-Hash "
        f"`{u['kanonik_sha256']}`; aus Manifest und Qualitätsbericht rekonstruiert."
    )
    zeilen.append(
        f"- Datenbasis: `{bindung['datenbasis']['pfad']}` (Version "
        f"`{bindung['datenbasis']['datenversion']}`); Seite A O-post-Entwicklung "
        f"laut Manifest {_fmt_int(fenster['entwicklung']['seite_a_zeilen_laut_manifest'])} Zeilen, "
        f"davon Universum {_fmt_int(fenster['entwicklung']['universum_zeilen_laut_manifest'])} Zeilen "
        f"in {_fmt_int(fenster['entwicklung']['zeilen_geparst'])} geparsten Entwicklungszeilen."
    )
    zeilen.append(
        f"- O-pre: gesperrt; in den 559 Dateien {_fmt_int(fenster['o_pre']['als_rohtext_uebersprungen'])} "
        "Zeilen nur als Rohtext anhand des Zeitstempels übersprungen, keine Werte geparst oder ausgewertet."
    )
    zeilen.append(
        f"- A-Fenster 2024–2026: versiegelt, {_fmt_int(fenster['a_fenster']['zeilen_laut_manifest'])} Zeilen "
        f"laut Manifest; **{_fmt_int(fenster['a_fenster']['zeilen_geparst'])} Zeilen geparst**. "
        "O-pre, Seite B und alter 8-Symbol-Holdout unberührt. "
        "Die volle Datei-SHA-256 jeder Datei wurde nur als Bindung geprüft."
    )
    zeilen.append(
        "- V-Ergebnisse wurden nicht gelesen und nicht als Filter verwendet; "
        "keine PnL, keine Order, keine Datenbankverbindung, kein `experiment`, "
        "kein `pruefe_holdout`, `config.toml` unverändert."
    )
    zeilen.append("")
    zeilen.append("## Regeln der reinen Setup-Zählung")
    zeilen.append("")
    zeilen.append(
        "- **OF-1:** `level = min(low[i-L:i])` über die L Kerzen strikt vor i; "
        "Setup wenn `low[i] < level` und `close[i] > level`. Varianten: "
        + ", ".join(f"`{n}` (L = {L})" for n, L in OF1_VARIANTEN) + "."
    )
    zeilen.append(
        "- **OF-2:** LVN-Zone aus den N Profilkerzen strikt vor i mit der "
        "gebundenen Spalte `tick_volume`, Breite `0,75 × ATR(14)[i-1]` "
        "(höchstens 200 Felder), gleichmäßiger Verteilung je Kerze auf die "
        "berührten Felder und dem kleinsten positiven Feld (Gleichstand: tieferes "
        "Feld). Bedingungen: `close[i-1] > zone_oben`, Berührung, unterer "
        "Dochtanteil ≥ 0,20, Rückkehr `zone_unten ≤ close[i] ≤ zone_oben + "
        "0,25 × ATR(14)[i]`, ATR(14)[i] und ATR(14)[i-1] endlich und > 0. "
        "Varianten: " + ", ".join(
            f"`{n}` (N = {N})" for n, N, _ in OF2_VARIANTEN
        ) + ". Kein Positionsstatus, kein Stop/Ziel, keine Kosten."
    )
    zeilen.append("")
    zeilen.append("## Alle Zählungen je Symbol (O-post-Entwicklung bis 31.12.2023)")
    zeilen.append("")
    varianten_namen = bericht["variante_reihenfolge"]
    zeilen.append("| Symbol | Dev-Kerzen | " + " | ".join(varianten_namen) + " |")
    zeilen.append("| --- | ---: | " + " | ".join("---:" for _ in varianten_namen) + " |")
    for s in bericht["symbole"]:
        werte = " | ".join(_fmt_int(s[name]) for name in varianten_namen)
        zeilen.append(f"| {s['symbol']} | {_fmt_int(s['dev_kerzen'])} | {werte} |")
    zeilen.append("")
    zeilen.append("## Zusammenfassung und Grenzen")
    zeilen.append("")
    for name in bericht["variante_reihenfolge"]:
        v = bericht["varianten"][name]
        if v["machbar"]:
            text = (
                f"`{name}` ist machbar ({v['symbole_mit_mindestens_25_setups']} Symbole "
                f"mit ≥ 25 rohen Setups; {_fmt_int(v['rohe_setups_gesamt'])} rohe Setups gesamt)."
            )
        else:
            text = (
                f"`{name}` ist **nicht machbar** ({v['symbole_mit_mindestens_25_setups']} "
                f"Symbole mit ≥ 25 rohen Setups; Schwelle 10 Symbole nicht erreicht; "
                f"{_fmt_int(v['rohe_setups_gesamt'])} rohe Setups gesamt) und wird nicht gerechnet."
            )
        zeilen.append(f"- {text}")
    zeilen.append(
        "- Keine PnL, keine Strategieausführung, keine Order, kein Experimentregister; "
        "Setup-Zählung ist die Vorstufe nach Präregistrierung Abschnitt 5. "
        "Das versiegelte A-Fenster und O-pre bleiben unberührt."
    )
    zeilen.append("")
    return "\n".join(zeilen)


def fuehre_aus(
    *, root: Path = ROOT, ausgabe: Path | None = None, fenster: str = "entwicklung"
) -> dict[str, Any]:
    """Zaehlt OF-1/OF-2-Setups nur auf O-post-Entwicklung und schreibt Berichte."""
    if fenster != "entwicklung":
        raise SystemExit(
            "Das A-Fenster 2024-2026 ist versiegelt; dieses Werkzeug zaehlt "
            "ausschliesslich OF-Setups auf der O-post-Entwicklung bis 2023-12-31."
        )
    bindungen = pruefe_bindungen(root)
    manifest_by_symbol, summen_universum = pruefe_manifest_und_universum(root, bindungen)
    symbole_vorab: list[str] = bindungen["of1"]["datenbasis"]["universe"]["symbole"]
    version = dv.lade_datenversion(pfad=root / PROFIL_REL)

    varianten: dict[str, Any] = {}
    for name, L in OF1_VARIANTEN:
        varianten[name] = ("OF-1", {"L": L})
    for name, N, zone_atr in OF2_VARIANTEN:
        varianten[name] = ("OF-2", {"profil_fenster": N, "zone_atr": zone_atr})

    symbole_ergebnis: list[dict[str, Any]] = []
    fingerprint_zeilen: list[str] = []
    o_pre_summe_geparst = 0
    dev_summe_geparst = 0
    for symbol in symbole_vorab:
        eintrag = manifest_by_symbol[symbol]
        pfad = version.pfad(symbol)
        erwarteter_pfad = (root / DATENBASIS_REL / eintrag["datei"]).resolve()
        if Path(pfad).resolve() != erwarteter_pfad:
            raise SystemExit(
                f"{symbol}: Datenpfad weicht von der gebundenen Seite-A-Datei ab"
            )
        daten = _lies_symbol_entwicklung(
            Path(pfad),
            symbol=symbol,
            erwartete_zeilen=int(eintrag["o_post_entwicklung"]),
            erwartete_o_pre=int(eintrag["o_pre"]),
            erwarteter_ziel_sha=str(eintrag["ziel_sha256"]),
        )
        zeile: dict[str, Any] = {
            "symbol": symbol,
            "dev_kerzen": daten.dev_kerzen,
            "dev_zeilen_sha256": daten.dev_sha256,
            "o_pre_roh_uebersprungen": daten.o_pre_roh_zeilen,
            "erste_dev_ts": daten.erste_ts,
            "letzte_dev_ts": daten.letzte_ts,
        }
        for name, L in OF1_VARIANTEN:
            zeile[name] = zaehle_of1_setups(daten.low, daten.close, L)
        atr_werte = atr14(daten.high, daten.low, daten.close)
        for name, N, zone_atr in OF2_VARIANTEN:
            zeile[name] = zaehle_of2_setups(
                daten.open, daten.high, daten.low, daten.close, daten.tick_volume,
                N, zone_atr=zone_atr, atr_werte=atr_werte,
            )
        symbole_ergebnis.append(zeile)
        fingerprint_zeilen.append(
            f"{symbol}\t{eintrag['ziel_sha256']}\t{daten.dev_kerzen}\t{daten.dev_sha256}\n"
        )
        o_pre_summe_geparst += daten.o_pre_roh_zeilen
        dev_summe_geparst += daten.dev_kerzen

    if dev_summe_geparst != summen_universum["o_post_entwicklung"]:
        raise SystemExit(
            f"Entwicklungszeilen gesamt {dev_summe_geparst} statt "
            f"{summen_universum['o_post_entwicklung']} laut Manifest"
        )
    if o_pre_summe_geparst != summen_universum["o_pre"]:
        raise SystemExit(
            f"O-pre-Zeilen gesamt {o_pre_summe_geparst} statt {summen_universum['o_pre']} laut Manifest"
        )
    daten_fingerabdruck = hashlib.sha256(
        "".join(sorted(fingerprint_zeilen)).encode("utf-8")
    ).hexdigest()

    varianten_eingabe = [
        (name, fam, params) for name, (fam, params) in varianten.items()
    ]
    varianten_stat = _varianten_statistik(symbole_ergebnis, varianten_eingabe)
    werkzeug = Path(__file__).resolve()
    jetzt = str(bindungen["stand"])
    ausgabe_pfad = (
        Path(ausgabe).expanduser()
        if ausgabe is not None and Path(ausgabe).is_absolute()
        else root / (ausgabe if ausgabe is not None else STANDARD_AUSGABE)
    )
    bericht: dict[str, Any] = {
        "schema": SCHEMA,
        "stand": jetzt,
        "status": "setup_haeufigkeit_entwicklung_erhoben",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
            "kein_experiment": True,
            "kein_pruefe_holdout": True,
            "db_nicht_beruehrt": True,
            "config_unveraendert": True,
        },
        "bindung": {
            "werkzeug": {"pfad": "scripts/of_setup_haeufigkeit.py", "sha256": _sha256(werkzeug)},
            "praeregistrierung_of1": {"pfad": OF1_JSON_REL, "sha256": OF1_SHA},
            "praeregistrierung_of2": {"pfad": OF2_JSON_REL, "sha256": OF2_SHA},
            "a_fenster_manifest": {"pfad": A_MANIFEST_REL, "sha256": A_MANIFEST_SHA},
            "profil": {"pfad": PROFIL_REL, "sha256": PROFIL_SHA},
            "manifest": {"pfad": MANIFEST_REL, "sha256": MANIFEST_SHA},
            "qualitaet": {"pfad": QUALITAET_REL, "sha256": QUALITAET_SHA},
            "config": {"pfad": CONFIG_REL, "sha256": CONFIG_SHA},
            "datenbasis": {"pfad": DATENBASIS_REL, "datenversion": DATENVERSION},
            "universum": {
                "symbole_anzahl": UNIVERSUM_ANZAHL,
                "kanonik_sha256": UNIVERSUM_KANONIK_SHA,
                "regel": "Seite A, nicht alte 8 Symbole, O-post-Entwicklung >= 8000, A-Fenster >= 2000, Qualitaet ok=true und keine Stoerwarnung; aus Manifest und Qualitaetsbericht rekonstruiert",
                "verifikation": "Rekonstruktion stimmt mit Praeregistrierung und A-Fenster-Manifest ueberein",
            },
            "daten": {
                "dateien_sha256_geprueft": len(symbole_vorab),
                "dateien_sha256_ok": len(symbole_vorab),
                "dev_zeilen_geparst": dev_summe_geparst,
                "dev_zeilen_sha256_fingerabdruck": daten_fingerabdruck,
                "fingerabdruck_methode": "SHA-256 ueber sortierte Zeilen symbol\\tziel_sha256\\tdev_kerzen\\tdev_zeilen_sha256\\n",
                "o_pre_roh_uebersprungen": o_pre_summe_geparst,
            },
        },
        "fenster": {
            "entwicklung": {
                "auswahl": "O-post-Zeilen mit UTC-Zeitstempel >= 2014-11-24T00:00:00Z und < 2024-01-01T00:00:00Z",
                "status": "geparst_und_gezaehlt",
                "symbole": len(symbole_vorab),
                "seite_a_zeilen_laut_manifest": ERWARTETE_SEITE_A_ENTWICKLUNG,
                "universum_zeilen_laut_manifest": summen_universum["o_post_entwicklung"],
                "zeilen_geparst": dev_summe_geparst,
            },
            "o_pre": {
                "status": "gesperrt_nicht_ausgewertet",
                "zeilen_laut_manifest_der_559": summen_universum["o_pre"],
                "als_rohtext_uebersprungen": o_pre_summe_geparst,
                "geparst": False,
                "ausgewertet": False,
            },
            "a_fenster": {
                "status": "versiegelt_nicht_beruehrt",
                "zeilen_laut_manifest": ERWARTETE_A_FENSTER,
                "zeilen_laut_manifest_der_559": summen_universum["a_fenster"],
                "zeilen_geparst": 0,
                "geoeffnet": False,
                "ausgewertet": False,
            },
            "seite_b": {"status": "versiegelt_nicht_beruehrt", "geparst": False},
            "alter_8_symbol_holdout": {"verwendet": False, "ausgeschlossen": sorted(ALT8)},
        },
        "parameter": {
            "OF-1": {
                "varianten": [{"variante": name, "L": L} for name, L in OF1_VARIANTEN],
                "feste_parameter": {
                    "atr_periode": 14, "stop_puffer_atr": 0.25, "tp_r": 2.0,
                    "max_hold": 24, "spread_filter": "aus",
                },
                "setup_regel": "low[i] < min(low[i-L:i]) und close[i] > min(low[i-L:i])",
            },
            "OF-2": {
                "varianten": [
                    {"variante": name, "profil_fenster": N, "zone_atr": zone}
                    for name, N, zone in OF2_VARIANTEN
                ],
                "feste_parameter": dict(OF2_FIX),
                "setup_regel": "LVN-Zone aus N Kerzen vor i (kleinstes positives Feld, Gleichstand tieferes Feld); Ankunft von oben, Beruehrung, unterer Docht >= wick_min, Rueckkehr in/ueber Zone, ATR(14)[i] und ATR(14)[i-1] gueltig",
                "lvn_histogramm": "gebundene Spalte tick_volume, gleichmaessig auf beruehrte Felder; Breite zone_atr * ATR(14)[i-1], bei > 200 Feldern Bereich/200 und 200 Felder",
            },
        },
        "setup_regel": {
            "zaehlung": "rohe Signal-Kerzen je Symbol und Variante; ohne Positionsstatus, ohne Stop/Ziel, ohne Kosten",
            "mindestbedingung_je_variante": {
                "mindestens_symbole": MINDEST_SYMBOLE,
                "mindestens_setups_je_symbol": MINDEST_SETUPS,
                "symbole_gesamt": UNIVERSUM_ANZAHL,
            },
            "schwellensenkung": False,
            "symbolauswahl_nach_ergebnis": False,
            "v_ergebnisse_gelesen": False,
            "v_ergebnisse_als_filter_verwendet": False,
        },
        "variante_reihenfolge": [name for name, _ in varianten.items()],
        "varianten": varianten_stat,
        "symbole": symbole_ergebnis,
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
            "pnl_gerechnet": False,
            "experiment_register_beruehrt": False,
            "pruefe_holdout_aufgerufen": False,
            "order": False,
            "varianten": {
                name: {
                    "machbar": v["machbar"],
                    "status": v["status"],
                    "qualifizierende_symbole": v["symbole_mit_mindestens_25_setups"],
                    "rohe_setups_gesamt": v["rohe_setups_gesamt"],
                }
                for name, v in varianten_stat.items()
            },
        },
    }
    bericht = _json_bereinigen(bericht)
    json_text = json.dumps(bericht, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    md_text = _md_bericht(bericht)
    sha_text = (
        f"{hashlib.sha256(json_text.encode('utf-8')).hexdigest()}  {BERICHT_JSON}\n"
        f"{hashlib.sha256(md_text.encode('utf-8')).hexdigest()}  {BERICHT_MD}\n"
    )
    _schreibe_artefakte_atomar(
        ausgabe_pfad,
        {BERICHT_JSON: json_text, BERICHT_MD: md_text, BERICHT_SHA: sha_text},
    )
    return bericht


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ausgabe", default=STANDARD_AUSGABE,
        help="Ausgabeordner fuer JSON-, Markdown-Bericht und SHA256-Sidecar",
    )
    parser.add_argument(
        "--fenster", default="entwicklung",
        help="Nur 'entwicklung' erlaubt; das A-Fenster 2024-2026 ist versiegelt",
    )
    args = parser.parse_args(argv)
    bericht = fuehre_aus(ausgabe=args.ausgabe, fenster=args.fenster)
    for name in bericht["variante_reihenfolge"]:
        v = bericht["varianten"][name]
        print(
            f"{name}: {v['status']} "
            f"({v['symbole_mit_mindestens_25_setups']} Symbole >=25 Setups, "
            f"{v['rohe_setups_gesamt']} rohe Setups gesamt)"
        )
    ziel = Path(args.ausgabe)
    if not ziel.is_absolute():
        ziel = ROOT / ziel
    print(f"Bericht: {ziel / BERICHT_JSON} (Holdout nicht geoeffnet)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
