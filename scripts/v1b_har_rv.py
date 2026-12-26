#!/usr/bin/env python3
"""V-1b: HAR-RV auf GLD-H1 im freigegebenen Entwicklungsfenster 2022-2023.

Dieses Werkzeug liest ausschliesslich GLD-Zeilen mit UTC-Zeitstempel ab
2022-01-01 und vor 2024-01-01. Zeilen davor werden nur anhand des
Zeitstempels als Rohtext uebersprungen; beim ersten Zeitstempel ab 2024 wird
die Datei sofort verlassen. O-pre, A-Fenster und Seite B werden nie
numerisch geparst oder ausgewertet. Die volle GLD-Datei wird nur zur
SHA-256-Bindung gelesen.

Es gibt keine Order, keinen Broker-Aufruf, keine Datenbankverbindung und keinen
Aufruf von ``experiment`` oder ``pruefe_holdout``. Die Paper-Sperre
``order_freigabe = false`` bleibt unveraendert.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import os
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import stufe1_datenversion as dv  # noqa: E402

SCHEMA = "paper-testplan-v1b-har-rv-entwicklung.v1"
STANDARD_AUSGABE = "artifacts/paper-testplan"
BERICHT_JSON = "v1b-har-rv-entwicklung.json"
BERICHT_MD = "v1b-har-rv-entwicklung.md"
BERICHT_SHA = "v1b-har-rv-entwicklung.sha256"
STAND = "2026-12-25"

WINDOW_START = "2022-01-01T00:00:00Z"
WINDOW_END = "2024-01-01T00:00:00Z"
GLD_REL = "daten/stufe1/prepared/h1-utc/Nasdaq/GLD.csv.gz"
GLD_SHA = "d900d050f869592679bdac9752debfe95aa8e94acb474d416c5d20ee1b76e602"
GLD_NICHT_TS_SHA = "0552512338c96f51fe4ae8e705e1024e3a927b6a0f3b2f4bd065fcdccb8222c1"
GLD_META = {
    "zeilen": 39009,
    "dev_n": 33641,
    "segmente": {"O-pre": 17630, "O-post": 17187, "N": 4192},
    "a_fenster": 5368,
}
ERWARTETE_ZEILEN = 3506
ERWARTETE_JAHRESZAHLEN = {"2022": 1757, "2023": 1749}
ERWARTETE_HANDELSTAGE = 501
ERWARTETE_TAGE_JE_JAHR = {"2022": 251, "2023": 250}
ERWARTETE_KERZEN_PRO_TAG = {7: 500, 6: 1}
ERWARTETE_6_BALKEN_TAGE = ("2023-07-03",)
ERWARTETE_FENSTER_SHA = "794f6ffdcea3329d897d8a2a0cac94e1626ab04e62019f9307cb99ab7aa36643"
ERWARTETE_TRAININGSPAARE = 229
ERWARTETE_EVAL_PROGNOSEN = 250
MIN_EVAL_TAGE = 200
MIN_TRADES = 100
K_BRACKET = 1.0
SHARES = 100
KOSTENFENSTER = (1.0, 2.0, 4.0, 8.0)

PROTOKOLL_JSON_REL = "artifacts/paper-testplan/kalibrierungsprotokoll-V-1b.json"
PROTOKOLL_JSON_SHA = "1e986f3df571e5371f34acff66c0ae86045b11f043557b02e8dcb0bd899b3e14"
PROTOKOLL_DOC_REL = "docs/KALIBRIERUNGSPROTOKOLL-V-1b.md"
PROTOKOLL_DOC_SHA = "38967ad879fb1e7bf017713db68beb24966dec461923982702a918618cc94e84"

SPALTEN = (
    "ts", "open", "high", "low", "close", "tick_volume", "real_volume",
    "spread", "session_break",
)
TS_MUSTER = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

BINDUNGEN: tuple[tuple[str, str, str], ...] = (
    ("Protokoll V-1b JSON", PROTOKOLL_JSON_REL, PROTOKOLL_JSON_SHA),
    ("Protokoll V-1b Dokument", PROTOKOLL_DOC_REL, PROTOKOLL_DOC_SHA),
    (
        "Datenversionsprofil",
        "config/stufe1-utc.toml",
        "26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3",
    ),
    (
        "Umrechnungsmanifest",
        "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
        "47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65",
    ),
    (
        "Qualitaetsbericht",
        "artifacts/stufe1-pruefung/qualitaet-A-utc.json",
        "0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8",
    ),
    (
        "A-Fenster-Manifest",
        "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json",
        "82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3",
    ),
    (
        "config.toml",
        "config.toml",
        "950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055",
    ),
)


@dataclass(frozen=True)
class Tagesdaten:
    datum: str
    ts: tuple[str, ...]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    rv: float
    session_break_erster_ok: bool = True


@dataclass(frozen=True)
class Fensterdaten:
    ts: tuple[str, ...]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    spread: np.ndarray
    tage: tuple[Tagesdaten, ...]
    fenster_sha256: str
    zeilen_vor_2022: int
    zeilen_ab_2024_geparst: int
    datei_bei_2024_verlassen: bool
    jahreszahlen: dict[str, int]
    tage_je_jahr: dict[str, int]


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


def _lade_kosten(root: Path = ROOT) -> dict[str, Any]:
    """Liest [kosten] aus config.toml und prueft Sperre sowie Protokollwerte."""
    try:
        config_roh = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as fehler:
        raise SystemExit(f"config.toml: nicht lesbar oder kein gueltiges TOML: {fehler}") from fehler
    if config_roh.get("paper", {}).get("order_freigabe") is not False:
        raise SystemExit("Paper-Sperre verletzt: order_freigabe ist nicht false")
    if config_roh.get("paper", {}).get("takt_aktiv") is not False:
        raise SystemExit("Paper-Sperre verletzt: takt_aktiv ist nicht false")
    kosten = config_roh.get("kosten")
    if not isinstance(kosten, dict) or kosten.get("modell") != "stueck":
        raise SystemExit("config.toml [kosten]: Modell ist nicht 'stueck'")
    erwartet = {
        "commission_per_share": 0.005,
        "min_commission": 1.0,
        "slippage_bps": 2.0,
    }
    roh: dict[str, Any] = {"modell": "stueck"}
    for feld, soll in erwartet.items():
        try:
            wert = float(kosten[feld])
        except (KeyError, TypeError, ValueError) as fehler:
            raise SystemExit(f"config.toml [kosten]: {feld} fehlt oder ist nicht numerisch") from fehler
        if not math.isfinite(wert) or not math.isclose(wert, soll, rel_tol=1e-12, abs_tol=1e-12):
            raise SystemExit(
                f"config.toml [kosten]: {feld}={wert} weicht vom Protokollwert {soll} ab"
            )
        roh[feld] = wert
    return roh


def pruefe_bindungen(root: Path = ROOT) -> dict[str, Any]:
    """Prueft Protokoll-, Datenbasis- und Konfigurationsbindungen."""
    for name, rel, soll in BINDUNGEN:
        pfad = root / rel
        if not pfad.is_file():
            raise SystemExit(f"Bindung fehlt: {name} ({rel})")
        ist = _sha256(pfad)
        if ist != soll:
            raise SystemExit(f"Bindung verletzt: {name} ({rel}) hat SHA-256 {ist} statt {soll}")
    _lade_kosten(root)
    prot = _lies_json(root / PROTOKOLL_JSON_REL)
    if prot.get("schema") != "paper-testplan-v1b-har-rv-protokoll.v1":
        raise SystemExit("Protokoll V-1b: unerwartetes Schema")
    if prot.get("familie") != "V-1b":
        raise SystemExit("Protokoll V-1b: falsche Familie")
    paper = prot.get("paper", {})
    if paper.get("order_freigabe") is not False or paper.get("paper_only") is not True:
        raise SystemExit("Protokoll V-1b: Paper-Sperre nicht gesetzt")
    if prot.get("datenbasis", {}).get("fenster", {}).get("entwicklung", {}).get("zeilen") != ERWARTETE_ZEILEN:
        raise SystemExit("Protokoll V-1b: Fensterzeilen weichen ab")
    return prot


def pruefe_gld_manifest_bindung(root: Path = ROOT) -> tuple[Path, Any]:
    """Prueft Profil/Manifest/Qualitaet ueber den zentralen Loader."""
    try:
        version = dv.lade_datenversion(pfad=root / "config/stufe1-utc.toml")
    except SystemExit as fehler:
        raise SystemExit(f"Datenversion nicht gebunden: {fehler}") from fehler
    if version.name != "utc":
        raise SystemExit("Datenversion ist nicht utc")
    eintrag = version.eintrag("GLD")
    for feld in ("ziel_sha256", "nicht_ts_sha256", "zeilen", "dev_n", "segmente"):
        soll = (
            GLD_SHA if feld == "ziel_sha256" else
            GLD_NICHT_TS_SHA if feld == "nicht_ts_sha256" else
            GLD_META[feld]
        )
        if eintrag.get(feld) != soll:
            raise SystemExit(f"GLD-Manifesteintrag weicht ab: {feld}")
    datei = version.pfad("GLD")
    erwartet = (root / GLD_REL).resolve()
    if datei != erwartet:
        raise SystemExit(f"GLD-Pfad weicht ab: {datei} statt {erwartet}")
    if not datei.is_file():
        raise SystemExit(f"GLD-Datei fehlt: {datei}")
    return datei, version


def _parse_ts(ts: str) -> datetime:
    if not TS_MUSTER.fullmatch(ts):
        raise SystemExit(f"GLD-Fensterzeile: Zeitstempel ungueltig: {ts!r}")
    try:
        zeit = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as fehler:
        raise SystemExit(f"GLD-Fensterzeile: Zeitstempel unlesbar: {ts!r}") from fehler
    if zeit.weekday() > 4:
        raise SystemExit(f"GLD-Fensterzeile: Wochenende/Sonntag in UTC-Reihe: {ts}")
    if not 12 <= zeit.hour <= 21:
        raise SystemExit(f"GLD-Fensterzeile: UTC-Stunde ausserhalb 12..21: {ts}")
    if zeit.minute != 0 or zeit.second != 0:
        raise SystemExit(f"GLD-Fensterzeile: Minuten/Sekunden nicht 00: {ts}")
    return zeit


def _lies_fenster_zeilen(
    pfad: Path,
    *,
    erwartete_zeilen: int | None = None,
    erwartete_jahre: dict[str, int] | None = None,
    erwartete_handelstage: int | None = None,
    erwartete_tage_je_jahr: dict[str, int] | None = None,
    erwartete_kerzen_pro_tag: dict[int, int] | None = None,
    erwartete_hash: str | None = None,
) -> Fensterdaten:
    """Liest nur Zeilen im Fenster 2022-2023; davor/danach nie numerisch."""
    ts_liste: list[str] = []
    opens: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    spreads: list[float] = []
    hasher = hashlib.sha256()
    jahre: dict[str, int] = {}
    zeilen_vor_2022 = 0
    zeilen_ab_2024_geparst = 0
    bei_2024_verlassen = False
    letzter_ts: str | None = None
    letzte_zeit: datetime | None = None
    letztes_datum: str | None = None
    tag_zeilen: list[tuple[str, datetime, float, float, float, float, int]] = []
    tage: list[Tagesdaten] = []
    tag_kerzen: list[int] = []
    tag_stunden: list[tuple[str, list[int]]] = []

    def tag_abschliessen() -> None:
        if not tag_zeilen:
            return
        datum = tag_zeilen[0][0][:10]
        stunden = [e[1].hour for e in tag_zeilen]
        if len(tag_zeilen) not in (6, 7):
            raise SystemExit(f"GLD-Fensterzeile: Tag {datum} hat {len(tag_zeilen)} statt 6/7 Balken")
        if stunden != list(range(min(stunden), max(stunden) + 1)):
            raise SystemExit(f"GLD-Fensterzeile: Tag {datum} hat keine lueckenlosen Stunden: {stunden}")
        if tag_zeilen[0][6] != 1 or any(e[6] != 0 for e in tag_zeilen[1:]):
            raise SystemExit(
                f"GLD-Fensterzeile: Tag {datum} verletzt session_break (erster=1, Rest=0)"
            )
        schluss = np.asarray([e[5] for e in tag_zeilen], dtype=float)
        rv = tages_rv_aus_closes(schluss)
        if not math.isfinite(rv) or rv <= 0.0:
            raise SystemExit(f"GLD-Fensterzeile: Tag {datum} hat ungueltige Tages-RV: {rv}")
        tage.append(Tagesdaten(
            datum=datum,
            ts=tuple(e[0] for e in tag_zeilen),
            open=np.asarray([e[2] for e in tag_zeilen], dtype=float),
            high=np.asarray([e[3] for e in tag_zeilen], dtype=float),
            low=np.asarray([e[4] for e in tag_zeilen], dtype=float),
            close=schluss,
            rv=rv,
            session_break_erster_ok=True,
        ))
        tag_kerzen.append(len(tag_zeilen))
        tag_stunden.append((datum, stunden))
        tag_zeilen.clear()

    try:
        with gzip.open(pfad, "rt", encoding="utf-8", newline="") as datei:
            leser = csv.reader(datei)
            kopf = next(leser, None)
            if kopf is None or tuple(kopf) != SPALTEN:
                raise SystemExit(f"{pfad}: Spalten weichen vom Manifest ab")
            for zeile in leser:
                if not zeile:
                    continue
                ts = zeile[0]
                if ts < WINDOW_START:
                    zeilen_vor_2022 += 1
                    continue
                if ts >= WINDOW_END:
                    bei_2024_verlassen = True
                    break
                if len(zeile) != len(SPALTEN):
                    raise SystemExit(f"{pfad}: Fensterzeile mit falscher Spaltenzahl: {ts}")
                if letzter_ts is not None and ts <= letzter_ts:
                    raise SystemExit(f"{pfad}: Fenster-Zeitstempel nicht streng aufsteigend: {ts}")
                zeit = _parse_ts(ts)
                try:
                    open_ = float(zeile[1])
                    high = float(zeile[2])
                    low = float(zeile[3])
                    close = float(zeile[4])
                    tick_volume = float(zeile[5])
                    real_volume = float(zeile[6])
                    spread = float(zeile[7])
                    session_break = int(zeile[8])
                except ValueError as fehler:
                    raise SystemExit(f"{pfad}: Fensterzeile nicht numerisch: {ts}") from fehler
                werte = (open_, high, low, close, tick_volume, real_volume, spread)
                if not all(math.isfinite(w) for w in werte):
                    raise SystemExit(f"{pfad}: Fensterzeile enthaelt nicht endliche Werte: {ts}")
                if close <= 0 or high <= 0 or low <= 0 or open_ <= 0:
                    raise SystemExit(f"{pfad}: Fensterzeile enthaelt nichtpositive Preise: {ts}")
                if high < low or not (low <= min(open_, close) and high >= max(open_, close)):
                    raise SystemExit(f"{pfad}: Fensterzeile verletzt OHLC-Konsistenz: {ts}")
                if tick_volume < 0 or real_volume < 0 or spread < 0:
                    raise SystemExit(f"{pfad}: Fensterzeile enthaelt negatives Volumen/Spread: {ts}")
                if session_break not in (0, 1):
                    raise SystemExit(f"{pfad}: session_break ungueltig: {ts}")
                if letzte_zeit is not None:
                    diff = (zeit - letzte_zeit).total_seconds()
                    if diff <= 0 or diff % 3600 != 0:
                        raise SystemExit(f"{pfad}: Zeitabstand ungueltig bei {ts}")
                    if ts[:10] == letztes_datum and diff != 3600:
                        raise SystemExit(f"{pfad}: Luecke innerhalb des Tages bei {ts}")
                if ts[:10] != letztes_datum:
                    tag_abschliessen()
                letzter_ts = ts
                letzte_zeit = zeit
                letztes_datum = ts[:10]
                ts_liste.append(ts)
                opens.append(open_)
                highs.append(high)
                lows.append(low)
                closes.append(close)
                spreads.append(spread)
                jahr = str(zeit.year)
                jahre[jahr] = jahre.get(jahr, 0) + 1
                tag_zeilen.append((ts, zeit, open_, high, low, close, session_break))
                hasher.update((",".join(zeile) + "\n").encode("utf-8"))
            tag_abschliessen()
    except OSError as fehler:
        raise SystemExit(f"GLD-Datei nicht lesbar: {pfad}: {fehler}") from fehler

    # Tageszahlen sauber aus den abgeschlossenen Tagen zaehlen.
    tage_je_jahr: dict[str, int] = {}
    for tag in tage:
        j = tag.datum[:4]
        tage_je_jahr[j] = tage_je_jahr.get(j, 0) + 1
    if erwartete_zeilen is not None and len(ts_liste) != erwartete_zeilen:
        raise SystemExit(f"{pfad}: Fensterzeilen {len(ts_liste)} statt {erwartete_zeilen}")
    if erwartete_jahre is not None and jahre != erwartete_jahre:
        raise SystemExit(f"{pfad}: Jahreszahlen weichen ab: {jahre}")
    if erwartete_handelstage is not None and len(tage) != erwartete_handelstage:
        raise SystemExit(f"{pfad}: Handelstage {len(tage)} statt {erwartete_handelstage}")
    if erwartete_tage_je_jahr is not None and tage_je_jahr != erwartete_tage_je_jahr:
        raise SystemExit(f"{pfad}: Handelstage je Jahr weichen ab: {tage_je_jahr}")
    verteilung: dict[int, int] = {}
    for n in tag_kerzen:
        verteilung[n] = verteilung.get(n, 0) + 1
    if erwartete_kerzen_pro_tag is not None and verteilung != erwartete_kerzen_pro_tag:
        raise SystemExit(f"{pfad}: Kerzen-pro-Tag-Verteilung weicht ab: {verteilung}")
    sechs_tage = tuple(d for d, s in tag_stunden if len(s) == 6)
    if erwartete_kerzen_pro_tag == ERWARTETE_KERZEN_PRO_TAG and sechs_tage != ERWARTETE_6_BALKEN_TAGE:
        raise SystemExit(f"{pfad}: 6-Balken-Tage weichen ab: {sechs_tage}")
    fenster_sha = hasher.hexdigest()
    if erwartete_hash is not None and fenster_sha != erwartete_hash:
        raise SystemExit(f"{pfad}: Fenster-Hash {fenster_sha} statt {erwartete_hash}")
    return Fensterdaten(
        ts=tuple(ts_liste),
        open=np.asarray(opens, dtype=float),
        high=np.asarray(highs, dtype=float),
        low=np.asarray(lows, dtype=float),
        close=np.asarray(closes, dtype=float),
        spread=np.asarray(spreads, dtype=float),
        tage=tuple(tage),
        fenster_sha256=fenster_sha,
        zeilen_vor_2022=zeilen_vor_2022,
        zeilen_ab_2024_geparst=zeilen_ab_2024_geparst,
        datei_bei_2024_verlassen=bei_2024_verlassen,
        jahreszahlen=jahre,
        tage_je_jahr=tage_je_jahr,
    )


def lade_gld_fenster(pfad: Path) -> Fensterdaten:
    """Prueft die volle Dateibindung und liest nur 2022-2023 numerisch."""
    ist = _sha256(pfad)
    if ist != GLD_SHA:
        raise SystemExit(f"GLD-Bindung verletzt: Datei-SHA-256 {ist} statt {GLD_SHA}")
    return _lies_fenster_zeilen(
        pfad,
        erwartete_zeilen=ERWARTETE_ZEILEN,
        erwartete_jahre=ERWARTETE_JAHRESZAHLEN,
        erwartete_handelstage=ERWARTETE_HANDELSTAGE,
        erwartete_tage_je_jahr=ERWARTETE_TAGE_JE_JAHR,
        erwartete_kerzen_pro_tag=ERWARTETE_KERZEN_PRO_TAG,
        erwartete_hash=ERWARTETE_FENSTER_SHA,
    )


# ---------------------------------------------------------------------------
# Formeln und Referenzvektoren


def tages_rv_aus_closes(close: np.ndarray) -> float:
    """Innerhalb eines Tages: Summe quadrierter Log-Renditen ab Balken 2."""
    c = np.asarray(close, dtype=float)
    if c.ndim != 1 or c.size < 2:
        raise ValueError("Tages-RV braucht mindestens zwei Schlusskurse")
    if not np.all(np.isfinite(c)) or np.any(c <= 0.0):
        raise ValueError("Tages-RV: Schlusskurse muessen endlich und positiv sein")
    r = np.log(c[1:] / c[:-1])
    rv = float(np.sum(r * r))
    if not math.isfinite(rv) or rv <= 0.0:
        raise ValueError("Tages-RV nicht endlich oder <= 0")
    return rv


def tages_renditen(close: np.ndarray) -> np.ndarray:
    c = np.asarray(close, dtype=float)
    if c.ndim != 1 or c.size < 2 or not np.all(np.isfinite(c)) or np.any(c <= 0.0):
        raise ValueError("Tagesrenditen brauchen endliche positive Schlusskurse")
    return np.log(c[1:] / c[:-1])


def har_features(rv: np.ndarray, t: int) -> tuple[float, float, float]:
    """x_d, x_w, x_m fuer Feature-Tag t (t >= 21), jeweils in Logs."""
    arr = np.asarray(rv, dtype=float)
    if arr.ndim != 1 or t < 21 or t >= arr.size:
        raise ValueError("HAR-Feature-Index ungueltig")
    if not np.all(np.isfinite(arr[t - 21:t + 1])) or np.any(arr[t - 21:t + 1] <= 0.0):
        raise ValueError("HAR-Feature: RV muss endlich und positiv sein")
    rv_d = float(arr[t])
    rv_w = float(np.mean(arr[t - 4:t + 1]))
    rv_m = float(np.mean(arr[t - 21:t + 1]))
    return math.log(rv_d), math.log(rv_w), math.log(rv_m)


def har_ols_fit(rv: np.ndarray, train_t: list[int] | range) -> dict[str, Any]:
    """OLS mit Intercept fuer log RV_{t+1} auf (log RV_t, log RVw, log RVm)."""
    t_liste = list(train_t)
    if not t_liste:
        raise ValueError("HAR-OLS: keine Trainingspaare")
    arr = np.asarray(rv, dtype=float)
    rows: list[list[float]] = []
    ziele: list[float] = []
    for t in t_liste:
        if t < 21 or t + 1 >= arr.size:
            raise ValueError("HAR-OLS: Trainingsindex ungueltig")
        xd, xw, xm = har_features(arr, t)
        ziel = float(arr[t + 1])
        if not math.isfinite(ziel) or ziel <= 0.0:
            raise ValueError("HAR-OLS: Ziel-RV ungueltig")
        rows.append([1.0, xd, xw, xm])
        ziele.append(math.log(ziel))
    X = np.asarray(rows, dtype=float)
    y = np.asarray(ziele, dtype=float)
    rang = int(np.linalg.matrix_rank(X))
    if rang < 4:
        raise ValueError(f"HAR-OLS: Designmatrix hat Rang {rang} statt 4")
    beta, _res, rang_lstsq, _sv = np.linalg.lstsq(X, y, rcond=None)
    if int(rang_lstsq) < 4 or not np.all(np.isfinite(beta)):
        raise ValueError("HAR-OLS: nicht endliche Koeffizienten oder Rang < 4")
    yhat = X @ beta
    sse = float(np.sum((y - yhat) ** 2))
    sst = float(np.sum((y - float(y.mean())) ** 2))
    return {
        "beta": [float(b) for b in beta],
        "n_train": len(t_liste),
        "rang": rang,
        "X": X,
        "y": y,
        "yhat": yhat,
        "train_r2": (1.0 - sse / sst) if sst > 0.0 else None,
    }


def har_prognose(rv: np.ndarray, beta: list[float], target_t: list[int] | range) -> dict[str, np.ndarray]:
    """Kausale Prognose rv_hat_d = exp(x_{d-1} @ beta) fuer Zieltage d."""
    b = np.asarray(beta, dtype=float)
    if b.shape != (4,) or not np.all(np.isfinite(b)):
        raise ValueError("HAR-Prognose: Koeffizienten ungueltig")
    arr = np.asarray(rv, dtype=float)
    tage = np.asarray(list(target_t), dtype=int)
    log_hat = np.full(tage.size, np.nan, dtype=float)
    for i, d in enumerate(tage):
        if d < 22 or d >= arr.size:
            raise ValueError("HAR-Prognose: Zielindex ungueltig")
        xd, xw, xm = har_features(arr, int(d) - 1)
        log_hat[i] = float(np.dot(np.array([1.0, xd, xw, xm]), b))
    if not np.all(np.isfinite(log_hat)):
        raise ValueError("HAR-Prognose: nicht endliche Log-Prognose")
    rv_hat = np.exp(log_hat)
    if not np.all(np.isfinite(rv_hat)) or np.any(rv_hat <= 0.0):
        raise ValueError("HAR-Prognose: ungueltige Varianzprognose")
    return {"target_idx": tage, "log_hat": log_hat, "rv_hat": rv_hat}


def _average_ranks(x: np.ndarray) -> np.ndarray:
    arr = np.asarray(x, dtype=float)
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(arr.size, dtype=float)
    i = 0
    while i < arr.size:
        j = i + 1
        while j < arr.size and arr[order[j]] == arr[order[i]]:
            j += 1
        avg = (i + 1 + j) / 2.0
        ranks[order[i:j]] = avg
        i = j
    return ranks


def spearman(x: np.ndarray, y: np.ndarray) -> float | None:
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    if x_arr.size != y_arr.size or x_arr.size < 2:
        return None
    if not np.all(np.isfinite(x_arr)) or not np.all(np.isfinite(y_arr)):
        return None
    rx = _average_ranks(x_arr)
    ry = _average_ranks(y_arr)
    dx = rx - rx.mean()
    dy = ry - ry.mean()
    nenner = math.sqrt(float((dx * dx).sum()) * float((dy * dy).sum()))
    if nenner <= 0.0:
        return None
    return max(-1.0, min(1.0, float((dx * dy).sum() / nenner)))


def qlike(realized: np.ndarray, forecast: np.ndarray) -> float:
    h = np.asarray(realized, dtype=float)
    f = np.asarray(forecast, dtype=float)
    if h.ndim != 1 or h.shape != f.shape or h.size == 0:
        raise ValueError("QLIKE: Eingaben muessen gleich lange 1D-Arrays sein")
    if not np.all(np.isfinite(h)) or not np.all(np.isfinite(f)) or np.any(h <= 0.0) or np.any(f <= 0.0):
        raise ValueError("QLIKE: Werte muessen endlich und positiv sein")
    q = h / f - np.log(h / f) - 1.0
    return float(np.mean(q))


def _kalibrierungs_metriken(
    realized: np.ndarray, forecast: np.ndarray, baseline: np.ndarray,
    log_realized: np.ndarray, log_forecast: np.ndarray, train_mean_log: float,
) -> dict[str, Any]:
    h = np.asarray(realized, dtype=float)
    f = np.asarray(forecast, dtype=float)
    b = np.asarray(baseline, dtype=float)
    q_har = qlike(h, f)
    q_rw = qlike(h, b)
    skill = (1.0 - q_har / q_rw) if q_rw > 0.0 else None
    rho = spearman(f, h)
    sse = float(np.sum((log_realized - log_forecast) ** 2))
    sst = float(np.sum((log_realized - train_mean_log) ** 2))
    log_r2 = (1.0 - sse / sst) if sst > 0.0 else None
    return {
        "n": int(h.size),
        "qlike_har": q_har,
        "qlike_rw": q_rw,
        "qlike_skill": skill,
        "spearman": rho,
        "log_r2_oos": log_r2,
        "mean_realized_rv": float(np.mean(h)),
        "median_realized_rv": float(np.median(h)),
        "mean_forecast_rv": float(np.mean(f)),
        "median_forecast_rv": float(np.median(f)),
        "mean_baseline_rv": float(np.mean(b)),
        "sse_log": sse,
        "sst_log": sst,
        "train_mean_log_rv": train_mean_log,
    }


def simuliere_bracket(
    tag: Tagesdaten | dict[str, Any],
    sigma_hat: float,
    *,
    k: float = K_BRACKET,
    shares: int = SHARES,
    commission_per_share: float = 0.005,
    min_commission: float = 1.0,
    slippage_bps: float = 2.0,
    kostenfaktor: float = 1.0,
) -> dict[str, Any]:
    """Mechanische Long-Bracket-Probe mit Stop-zuerst und Kostenmodell."""
    if isinstance(tag, Tagesdaten):
        opens, highs, lows, closes, datum = tag.open, tag.high, tag.low, tag.close, tag.datum
    else:
        opens = np.asarray(tag["open"], dtype=float)
        highs = np.asarray(tag["high"], dtype=float)
        lows = np.asarray(tag["low"], dtype=float)
        closes = np.asarray(tag["close"], dtype=float)
        datum = str(tag.get("datum", ""))
    s = float(sigma_hat)
    if not math.isfinite(s) or s <= 0.0:
        raise ValueError("Bracket: sigma_hat muss endlich und positiv sein")
    if not (
        opens.shape == highs.shape == lows.shape == closes.shape
        and opens.ndim == 1 and opens.size >= 1
    ):
        raise ValueError("Bracket: OHLC-Arrays ungueltig")
    if not (math.isfinite(k) and k > 0.0 and shares > 0):
        raise ValueError("Bracket: k/shares ungueltig")
    m = float(kostenfaktor)
    if not math.isfinite(m) or m <= 0.0:
        raise ValueError("Bracket: Kostenfaktor ungueltig")
    entry_open = float(opens[0])
    stop = entry_open * math.exp(-k * s)
    ziel = entry_open * math.exp(k * s)
    slip = float(slippage_bps) * m / 10000.0
    entry_fill = entry_open * (1.0 + slip)
    ausstieg_art: str | None = None
    exit_base: float | None = None
    for j in range(opens.size):
        stop_hit = bool(lows[j] <= stop)
        ziel_hit = bool(highs[j] >= ziel)
        if stop_hit and ziel_hit:
            ausstieg_art = "stop"
            exit_base = min(float(opens[j]), stop)
            break
        if stop_hit:
            ausstieg_art = "stop"
            exit_base = min(float(opens[j]), stop)
            break
        if ziel_hit:
            ausstieg_art = "ziel"
            exit_base = ziel
            break
    if ausstieg_art is None:
        ausstieg_art = "tagesende"
        exit_base = float(closes[-1])
    exit_fill = float(exit_base) * (1.0 - slip)
    commission_je_order = max(float(min_commission) * m, float(commission_per_share) * m * shares)
    brutto_usd = shares * (float(exit_base) - entry_open)
    netto_usd = shares * (exit_fill - entry_fill) - 2.0 * commission_je_order
    notional = shares * entry_open
    return {
        "datum": datum,
        "entry_open": entry_open,
        "sigma_hat": s,
        "stop": stop,
        "ziel": ziel,
        "entry_fill": entry_fill,
        "exit_art": ausstieg_art,
        "exit_base": float(exit_base),
        "exit_fill": exit_fill,
        "brutto_usd": brutto_usd,
        "netto_usd": netto_usd,
        "brutto_bps": brutto_usd / notional * 10000.0,
        "netto_bps": netto_usd / notional * 10000.0,
        "commission_je_order": commission_je_order,
        "kostenfaktor": m,
    }


def _aggregiere_trades(trades: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(trades)
    if n == 0:
        return {
            "trades": 0, "exit_stop": 0, "exit_ziel": 0, "exit_tagesende": 0,
            "mean_brutto_bps": None, "mean_netto_bps": None, "median_netto_bps": None,
            "mean_netto_usd": None, "summe_netto_usd": None, "trefferquote": None,
            "profitfaktor": None,
        }
    netto = np.asarray([t["netto_usd"] for t in trades], dtype=float)
    brutto_bps = np.asarray([t["brutto_bps"] for t in trades], dtype=float)
    netto_bps = np.asarray([t["netto_bps"] for t in trades], dtype=float)
    gewinne = float(netto[netto > 0.0].sum())
    verluste = float(-netto[netto < 0.0].sum())
    if verluste > 0.0:
        pf: float | None = gewinne / verluste
    else:
        pf = None
    return {
        "trades": n,
        "exit_stop": sum(1 for t in trades if t["exit_art"] == "stop"),
        "exit_ziel": sum(1 for t in trades if t["exit_art"] == "ziel"),
        "exit_tagesende": sum(1 for t in trades if t["exit_art"] == "tagesende"),
        "mean_brutto_bps": float(np.mean(brutto_bps)),
        "mean_netto_bps": float(np.mean(netto_bps)),
        "median_netto_bps": float(np.median(netto_bps)),
        "mean_netto_usd": float(np.mean(netto)),
        "summe_netto_usd": float(np.sum(netto)),
        "trefferquote": float(np.mean(netto > 0.0)),
        "profitfaktor": pf,
    }


def fuehre_handelsprobe_aus(
    tage: tuple[Tagesdaten, ...],
    rv: np.ndarray,
    beta: list[float],
    eval_idx: np.ndarray,
    *,
    prognose: dict[str, np.ndarray] | None = None,
    k: float = K_BRACKET,
    commission_per_share: float = 0.005,
    min_commission: float = 1.0,
    slippage_bps: float = 2.0,
) -> dict[str, Any]:
    """Mechanische Probe fuer HAR- und Random-Walk-sigma, alle Kostenstufen."""
    if prognose is None:
        prognose = har_prognose(rv, beta, eval_idx)
    sigma_har = np.sqrt(prognose["rv_hat"])
    sigma_rw = np.sqrt(np.asarray(rv, dtype=float)[eval_idx - 1])
    if not np.all(np.isfinite(sigma_rw)) or np.any(sigma_rw <= 0.0):
        raise ValueError("Baseline-sigma ungueltig")
    ergebnisse: dict[str, Any] = {
        "konfiguration": {
            "k": k,
            "shares": SHARES,
            "commission_per_share_usd": float(commission_per_share),
            "min_commission_usd": float(min_commission),
            "slippage_bps": float(slippage_bps),
            "kostenstufen": list(KOSTENFENSTER),
            "stop_zuerst": True,
            "entry": "Open des ersten H1-Balkens von Tag d",
            "stop": "Entry-Open * exp(-k * sigma_hat)",
            "ziel": "Entry-Open * exp(+k * sigma_hat)",
            "ausstieg": "Stop, wenn low <= Stop; Ziel, wenn high >= Ziel; gleiche Kerze: Stop zuerst; sonst letzter Schluss von Tag d",
            "kein_zusatz_spread": "spread-Feld im Fenster unbrauchbar; config.toml [kosten] ohne zusaetzlichen Spread, Kostenstress 1x/2x/4x/8x",
            "hinweis": "Long-only-Bracket-Probe, kein Richtungssignal, keine Strategie V-3, keine Order",
        },
        "har_rv": {},
        "baseline_random_walk": {},
    }
    for name, sigma in (("har_rv", sigma_har), ("baseline_random_walk", sigma_rw)):
        for m in KOSTENFENSTER:
            trades = [
                simuliere_bracket(
                    tage[int(d)], float(sig), k=k, shares=SHARES,
                    commission_per_share=float(commission_per_share),
                    min_commission=float(min_commission),
                    slippage_bps=float(slippage_bps), kostenfaktor=m,
                )
                for d, sig in zip(eval_idx, sigma)
            ]
            ergebnisse[name][f"{m:g}x"] = _aggregiere_trades(trades)
    har1 = ergebnisse["har_rv"]["1x"]
    rw1 = ergebnisse["baseline_random_walk"]["1x"]
    gate = {
        "min_trades": MIN_TRADES,
        "trades": har1["trades"],
        "mean_netto_bps_1x": har1["mean_netto_bps"],
        "baseline_mean_netto_bps_1x": rw1["mean_netto_bps"],
        "bedingungen": [
            "trades >= 100",
            "mean_netto_bps_1x > 0",
            "mean_netto_bps_1x > baseline_mean_netto_bps_1x",
        ],
        "erfuellt": bool(
            har1["trades"] >= MIN_TRADES
            and har1["mean_netto_bps"] is not None
            and har1["mean_netto_bps"] > 0.0
            and rw1["mean_netto_bps"] is not None
            and har1["mean_netto_bps"] > rw1["mean_netto_bps"]
        ),
    }
    ergebnisse["gate"] = gate
    ergebnisse["status"] = "bestanden" if gate["erfuellt"] else "nicht_bestanden"
    return ergebnisse


def pruefe_referenzvektoren(protokoll: dict[str, Any]) -> dict[str, Any]:
    """Prueft synthetische Formelvektoren aus dem gebundenen Protokoll."""
    ref = protokoll["referenzvektoren"]
    ergebnisse: dict[str, Any] = {"ok": True, "vektoren": {}}

    def pruefe(name: str, ist: float, soll: float, *, tol: float = 1e-9) -> None:
        ok = math.isfinite(ist) and math.isclose(ist, float(soll), rel_tol=tol, abs_tol=1e-15)
        ergebnisse["vektoren"][name] = {"ist": float(ist), "soll": float(soll), "ok": bool(ok)}
        if not ok:
            ergebnisse["ok"] = False

    # Tages-RV
    c = np.array([100.0, 101.0, 100.0, 102.0])
    r = tages_renditen(c)
    for i, soll in enumerate(ref["tages_rv"]["renditen"]):
        pruefe(f"tages_rv_rendite_{i}", float(r[i]), float(soll))
    pruefe("tages_rv", tages_rv_aus_closes(c), float(ref["tages_rv"]["rv"]))

    # HAR-Features
    rv_feat = np.arange(1, 26, dtype=float) * 1e-4
    xd, xw, xm = har_features(rv_feat, 21)
    pruefe("har_x_d", xd, float(ref["har_features"]["log_rv_t"]))
    pruefe("har_x_w", xw, float(ref["har_features"]["log_rv_w"]))
    pruefe("har_x_m", xm, float(ref["har_features"]["log_rv_m"]))
    pruefe("har_rv_w", float(np.mean(rv_feat[17:22])), float(ref["har_features"]["rv_w"]))
    pruefe("har_rv_m", float(np.mean(rv_feat[0:22])), float(ref["har_features"]["rv_m"]))

    # HAR-OLS
    d = np.arange(60, dtype=float)
    rv_syn = 0.0001 * (1.0 + 0.5 * np.sin(0.7 * d) + 0.1 * np.cos(1.3 * d))
    fit = har_ols_fit(rv_syn, range(21, 59))
    for i, soll in enumerate(ref["har_ols"]["beta"]):
        pruefe(f"har_beta_{i}", fit["beta"][i], float(soll))
    xp = [1.0] + list(har_features(rv_syn, 59))
    for i, soll in enumerate(ref["har_ols"]["x_prognose"]):
        pruefe(f"har_x_prognose_{i}", xp[i], float(soll))
    log_hat_ref = float(np.dot(np.asarray(xp, dtype=float), np.asarray(fit["beta"], dtype=float)))
    pruefe("har_log_rv_hat", log_hat_ref, float(ref["har_ols"]["log_rv_hat"]))
    pruefe("har_rv_hat", math.exp(log_hat_ref), float(ref["har_ols"]["rv_hat"]))

    # Stop-zuerst-Handelsreferenz
    tag = {
        "datum": "synthetisch", "open": np.array([100.0]), "high": np.array([102.0]),
        "low": np.array([98.0]), "close": np.array([100.0]),
    }
    t = simuliere_bracket(tag, 0.01, k=1.0, shares=100)
    tref = ref["handelsprobe_stop_zuerst"]
    pruefe("trade_stop", t["stop"], float(tref["stop"]))
    pruefe("trade_ziel", t["ziel"], float(tref["ziel"]))
    pruefe("trade_entry_fill", t["entry_fill"], float(tref["entry_fill"]))
    pruefe("trade_stop_fill", t["exit_fill"], float(tref["stop_fill"]))
    pruefe("trade_netto_usd", t["netto_usd"], float(tref["netto_usd"]))
    pruefe("trade_netto_bps", t["netto_bps"], float(tref["netto_bps"]))
    ok_stop = t["exit_art"] == "stop"
    ergebnisse["vektoren"]["trade_stop_zuerst_art"] = {
        "ist": t["exit_art"], "soll": "stop", "ok": ok_stop,
    }
    if not ok_stop:
        ergebnisse["ok"] = False

    if not ergebnisse["ok"]:
        fehler = [k for k, v in ergebnisse["vektoren"].items() if not v["ok"]]
        raise SystemExit(f"Referenzvektoren nicht bestanden: {', '.join(fehler)}")
    return ergebnisse


# ---------------------------------------------------------------------------
# Bericht und Schreiben


def _json_bereinigen(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _json_bereinigen(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_bereinigen(v) for v in obj]
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer, int)) and not isinstance(obj, bool):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        wert = float(obj)
        return wert if math.isfinite(wert) else None
    return obj


def _fmt_wert(wert: Any, *, stellen: int = 4) -> str:
    if wert is None:
        return "–"
    if isinstance(wert, bool):
        return "ja" if wert else "nein"
    if isinstance(wert, int):
        return f"{wert:,}".replace(",", ".")
    if isinstance(wert, float):
        return f"{wert:.{stellen}f}"
    return str(wert)


def _fmt_prozent(wert: Any, *, stellen: int = 3) -> str:
    if wert is None:
        return "–"
    return f"{wert * 100.0:.{stellen}f} %"


def _md_bericht(bericht: dict[str, Any]) -> str:
    b = bericht["bindung"]
    dq = bericht["datenqualitaet"]
    m = bericht["modell"]
    k = bericht["kalibrierung"]
    h = bericht["handelsprobe"]
    zeilen: list[str] = []
    zeilen.append("# V-1b HAR-RV auf GLD-H1: Entwicklung 2022–2023")
    zeilen.append("")
    zeilen.append(f"**Stand:** {bericht['stand']}")
    zeilen.append("")
    zeilen.append(
        f"**Status:** `{bericht['status']}`. Freigegebenes Entwicklungsfenster "
        "GLD 2022–2023 (3.506 Zeilen, 501 Handelstage); **kein Holdout, keine "
        "Bestätigung**. Alte V-1/V-2-Artefakte bleiben unverändert als "
        "`nicht_kalibriert` dokumentiert. **Paper only:** `order_freigabe = false`; "
        "keine Order, kein Broker, keine DB-Änderung, kein `experiment --registrieren`, "
        "kein `pruefe_holdout`."
    )
    zeilen.append("")
    zeilen.append(f"- **Werkzeug:** `scripts/v1b_har_rv.py`, SHA-256 `{b['werkzeug']['sha256']}`")
    zeilen.append(f"- **Bericht:** `{BERICHT_JSON}` (Hash im Sidecar `{BERICHT_SHA}`)")
    zeilen.append("")
    zeilen.append("## 1. Bindung und Fenster")
    zeilen.append("")
    zeilen.append("| Bindung | SHA-256 |")
    zeilen.append("| --- | --- |")
    for name, key in (
        ("Protokoll V-1b JSON", "protokoll_json"),
        ("Protokoll V-1b Dokument", "protokoll_dokument"),
        ("Datenversionsprofil", "profil"),
        ("Umrechnungsmanifest", "manifest"),
        ("Qualitätsbericht", "qualitaet"),
        ("A-Fenster-Manifest", "a_fenster_manifest"),
        ("`config.toml`", "config"),
        ("GLD-Datei", "gld"),
    ):
        e = b[key]
        zeilen.append(f"| {name} (`{e['pfad']}`) | `{e['sha256']}` |")
    zeilen.append("")
    zeilen.append(
        f"- Fenster: **{bericht['fenster']['zeilen']} Zeilen** "
        f"(2022: {bericht['fenster']['jahreszahlen']['2022']}, 2023: "
        f"{bericht['fenster']['jahreszahlen']['2023']}), "
        f"**{bericht['fenster']['handelstage']} Handelstage** "
        f"(2022: {bericht['fenster']['tage_je_jahr']['2022']}, 2023: "
        f"{bericht['fenster']['tage_je_jahr']['2023']}), erste Zeile "
        f"`{bericht['fenster']['erste_ts']}`, letzte Zeile "
        f"`{bericht['fenster']['letzte_ts']}`."
    )
    zeilen.append(f"- Kanonischer Fenster-Hash: `{bericht['fenster']['zeilen_sha256']}`")
    zeilen.append(
        f"- Zeilen vor 2022 nur als Rohtext übersprungen: "
        f"{bericht['fenster']['zeilen_vor_2022_roh_uebersprungen']}; "
        f"Zeilen ab 2024 numerisch geparst: **{bericht['fenster']['zeilen_ab_2024_geparst']}** "
        f"(Datei bei 2024 verlassen: {_fmt_wert(bericht['fenster']['datei_bei_2024_verlassen'])}). "
        "O-pre, A-Fenster und Seite B nicht ausgewertet."
    )
    zeilen.append("")
    zeilen.append("## 2. Datenqualität")
    zeilen.append("")
    zeilen.append(
        f"- Zeitbasis: {dq['zeitbasis']['zeitstempel']} eindeutige, streng aufsteigende "
        f"UTC-Zeitstempel; Stunden {dq['zeitbasis']['stunden_min']}–"
        f"{dq['zeitbasis']['stunden_max']} UTC; keine Wochenendtage; "
        f"Tage mit lückenlosen Stunden; 6-Balken-Tage: "
        f"{', '.join(dq['zeitbasis']['sechs_balken_tage']) or 'keine'}; "
        f"{dq['zeitbasis']['tage_mit_7_balken']} Tage mit 7 Balken; "
        "erster Balken je Tag `session_break=1`, Rest `0`."
    )
    zeilen.append(
        f"- OHLC/Volumen: {dq['ohlc']['zeilen_geprueft']} Zeilen, "
        f"{dq['ohlc']['fehler']} Fehler; keine Duplikate/Ordnungsfehler."
    )
    zeilen.append(
        f"- **Spread:** {dq['spread']['anzahl']} Zeilen, "
        f"{dq['spread']['anzahl_ungleich_null']} davon ungleich 0; "
        f"eindeutige Werte: {dq['spread']['werte']}. "
        "**Feld unbrauchbar** (alle 0.0); keine empirische Spread-Aussage. "
        "Handelsprobe nutzt `config.toml [kosten]` ohne zusätzlichen Spread und "
        "Kostenstufen 1×/2×/4×/8×."
    )
    zeilen.append("")
    zeilen.append("## 3. Modell und Kalibrierung (out-of-sample 2023)")
    zeilen.append("")
    zeilen.append(
        "- Tages-RV: `RV_d = Σ_j (ln(close_{d,j}/close_{d,j-1}))²` innerhalb des "
        "UTC-Tages, ohne Overnight-Rendite; erster Balken ohne Rendite."
    )
    zeilen.append(
        "- HAR-Log-RV: `ln(RV_{t+1}) = β0 + β_d·ln(RV_t) + β_w·ln(mean RV_{t-4..t}) "
        "+ β_m·ln(mean RV_{t-21..t}) + e`; OLS mit Intercept auf 2022 "
        f"({m['n_train']} Trainingspaare), 2023 out-of-sample "
        f"({m['n_eval']} Prognosen)."
    )
    zeilen.append(
        f"- Koeffizienten: β0={_fmt_wert(m['beta'][0], stellen=6)}, "
        f"β_d={_fmt_wert(m['beta'][1], stellen=6)}, "
        f"β_w={_fmt_wert(m['beta'][2], stellen=6)}, "
        f"β_m={_fmt_wert(m['beta'][3], stellen=6)}; "
        f"Rang {m['rang']}; Trainings-R² (log) {_fmt_wert(m['train_r2'])}."
    )
    zeilen.append("")
    zeilen.append("| Kennzahl 2023 (out-of-sample) | Wert | Anforderung | erfüllt |")
    zeilen.append("| --- | ---: | --- | --- |")
    kr = k["kriterien"]
    zeilen.append(
        f"| QLIKE-Skill | {_fmt_wert(kr['qlike_skill']['wert'])} | "
        f"> 0 | {_fmt_wert(kr['qlike_skill']['erfuellt'])} |"
    )
    zeilen.append(
        f"| Spearman | {_fmt_wert(kr['spearman']['wert'])} | "
        f"> 0 | {_fmt_wert(kr['spearman']['erfuellt'])} |"
    )
    zeilen.append(
        f"| Log-R² out-of-sample | {_fmt_wert(kr['log_r2_oos']['wert'])} | "
        f"> 0 | {_fmt_wert(kr['log_r2_oos']['erfuellt'])} |"
    )
    zeilen.append("")
    met = k["metriken_2023"]
    zeilen.append(
        f"QLIKE(HAR)={_fmt_wert(met['qlike_har'], stellen=6)}, "
        f"QLIKE(RW)={_fmt_wert(met['qlike_rw'], stellen=6)}, "
        f"n={met['n']}; Mittel RV realisiert={_fmt_wert(met['mean_realized_rv'], stellen=8)}, "
        f"Mittel RV Prognose={_fmt_wert(met['mean_forecast_rv'], stellen=8)}, "
        f"Mittel Baseline={_fmt_wert(met['mean_baseline_rv'], stellen=8)}."
    )
    zeilen.append(
        f"In-Sample 2022 (nur Bericht, kein Gate): QLIKE-Skill="
        f"{_fmt_wert(k['metriken_2022_insample']['qlike_skill'])}, "
        f"Spearman={_fmt_wert(k['metriken_2022_insample']['spearman'])}, "
        f"Log-R²={_fmt_wert(k['metriken_2022_insample']['log_r2_oos'])}."
    )
    zeilen.append("")
    zeilen.append("## 4. Handelsprobe mit Gebühren, Slippage und Stop-zuerst")
    zeilen.append("")
    hk = h["konfiguration"]
    zeilen.append(
        f"Mechanische Long-only-Bracket-Probe (k={hk['k']}, {hk['shares']} Stück, "
        "Entry Open des ersten H1-Balkens von Tag d, Stop/Ziel ±k·σ̂, Stop zuerst, "
        "Ausstieg sonst letzter Schluss von Tag d); **keine Order, keine "
        "Strategie V-3, kein Richtungssignal**."
    )
    zeilen.append("")
    cps = f"{hk['commission_per_share_usd']:g}".replace(".", ",")
    mcs = f"{hk['min_commission_usd']:g}".replace(".", ",")
    slp = f"{hk['slippage_bps']:g}".replace(".", ",")
    zeilen.append(
        f"Kosten: `config.toml [kosten]` ({cps} USD/Stück, min. {mcs} USD je Order, "
        f"{slp} bps Slippage je Seite), Stufen 1×/2×/4×/8×; kein zusätzlicher Spread, "
        "weil das Spread-Feld im Fenster unbrauchbar ist."
    )
    zeilen.append("")
    for name, titel in (("har_rv", "HAR-RV"), ("baseline_random_walk", "Random-Walk-Baseline")):
        zeilen.append(f"**{titel}**")
        zeilen.append("")
        zeilen.append("| Stufe | Trades | Stop | Ziel | Tagesende | Brutto bps | Netto bps | Netto USD/Trade | Summe Netto USD | Trefferquote | Profitfaktor |")
        zeilen.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for stufe in ("1x", "2x", "4x", "8x"):
            a = h[name][stufe]
            zeilen.append(
                f"| {stufe} | {a['trades']} | {a['exit_stop']} | {a['exit_ziel']} | "
                f"{a['exit_tagesende']} | {_fmt_wert(a['mean_brutto_bps'])} | "
                f"{_fmt_wert(a['mean_netto_bps'])} | {_fmt_wert(a['mean_netto_usd'], stellen=2)} | "
                f"{_fmt_wert(a['summe_netto_usd'], stellen=2)} | "
                f"{_fmt_prozent(a['trefferquote'], stellen=1)} | "
                f"{_fmt_wert(a['profitfaktor'], stellen=3)} |"
            )
        zeilen.append("")
    hg = h["gate"]
    zeilen.append(
        f"**Gate Handelsprobe:** {h['status']} — Trades={hg['trades']} "
        f"(min. {hg['min_trades']}), Netto bps 1× HAR="
        f"{_fmt_wert(hg['mean_netto_bps_1x'])}, Baseline="
        f"{_fmt_wert(hg['baseline_mean_netto_bps_1x'])}; Bedingungen: "
        + "; ".join(hg["bedingungen"])
        + "."
    )
    zeilen.append("")
    zeilen.append("## 5. Gesamtbefund")
    zeilen.append("")
    zeilen.append(f"**{bericht['status']}**")
    zeilen.append("")
    zeilen.append(
        f"Kalibrierung bestanden: {_fmt_wert(k['bestanden'])}; "
        f"Handelsprobe bestanden: {_fmt_wert(h['gate']['erfuellt'])}. "
        "Entwicklungsevidenz auf dem freigegebenen Fenster 2022–2023; "
        "kein Holdout-Nachweis, keine Bestätigung. Die Prognosen aller 250 "
        "Evaluationstage stehen im JSON-Bericht (`prognosen_2023`)."
    )
    zeilen.append("")
    zeilen.append("## 6. Selbstprüfung der Referenzvektoren")
    zeilen.append("")
    ref = bericht["selbstpruefung"]["referenzvektoren"]
    zeilen.append(
        f"Alle synthetischen Referenzvektoren (Tages-RV, HAR-Features, HAR-OLS, "
        f"Stop-zuerst-Handelsprobe): **{'bestanden' if ref['ok'] else 'nicht bestanden'}** "
        f"({len(ref['vektoren'])} Einzelprüfungen)."
    )
    zeilen.append("")
    return "\n".join(zeilen)


def _schreibe_artefakte_atomar(ziel: Path, dateien: dict[str, str]) -> None:
    ordner = ziel
    neu_ordner = not ordner.exists()
    ordner.mkdir(parents=True, exist_ok=True)
    temps: list[tuple[Path, Path]] = []
    geschrieben: list[Path] = []
    try:
        for name, text in dateien.items():
            end = ordner / name
            tmp = ordner / (name + ".tmp")
            with open(tmp, "w", encoding="utf-8", newline="\n") as datei:
                datei.write(text)
            temps.append((tmp, end))
        for tmp, end in temps:
            os.replace(tmp, end)
            geschrieben.append(end)
    except Exception:
        for tmp, _end in temps:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
        for end in geschrieben:
            try:
                end.unlink(missing_ok=True)
            except OSError:
                pass
        if neu_ordner:
            try:
                ordner.rmdir()
            except OSError:
                pass
        raise


def fuehre_aus(
    *, root: Path = ROOT, ausgabe: Path | None = None, stand: str | None = None,
) -> dict[str, Any]:
    """Fuehrt V-1b auf dem freigegebenen GLD-Fenster 2022-2023 aus."""
    protokoll = pruefe_bindungen(root)
    gld_pfad, _version = pruefe_gld_manifest_bindung(root)
    referenz = pruefe_referenzvektoren(protokoll)
    daten = lade_gld_fenster(gld_pfad)

    if len(daten.tage) != ERWARTETE_HANDELSTAGE:
        raise SystemExit("V-1b: Handelstage weichen ab")
    rv = np.asarray([t.rv for t in daten.tage], dtype=float)
    if not np.all(np.isfinite(rv)) or np.any(rv <= 0.0):
        raise SystemExit("V-1b: Tages-RV ungueltig")

    # 2022: Tage 0..250; Training t=21..249 -> Ziele 22..250 (229 Paare).
    if len(daten.tage) != 501 or not daten.tage[0].datum.startswith("2022") or not daten.tage[-1].datum.startswith("2023"):
        raise SystemExit("V-1b: Tagesreihenfolge 2022-2023 weicht ab")
    jahr_2022_idx = [i for i, t in enumerate(daten.tage) if t.datum.startswith("2022")]
    jahr_2023_idx = [i for i, t in enumerate(daten.tage) if t.datum.startswith("2023")]
    if len(jahr_2022_idx) != 251 or len(jahr_2023_idx) != 250 or jahr_2022_idx[-1] != 250 or jahr_2023_idx[0] != 251:
        raise SystemExit("V-1b: Jahresgrenze 2022/2023 weicht ab")
    train_t = list(range(21, 250))
    if len(train_t) != ERWARTETE_TRAININGSPAARE:
        raise SystemExit("V-1b: falsche Trainingspaarzahl")
    fit = har_ols_fit(rv, train_t)
    if fit["n_train"] != ERWARTETE_TRAININGSPAARE:
        raise SystemExit("V-1b: Trainingspaare weichen ab")
    beta = fit["beta"]
    eval_idx = np.arange(251, 501, dtype=int)
    if eval_idx.size != ERWARTETE_EVAL_PROGNOSEN or eval_idx.size < MIN_EVAL_TAGE:
        raise SystemExit("V-1b: zu wenige Evaluationsprognosen")
    prognose = har_prognose(rv, beta, eval_idx)
    rv_hat = prognose["rv_hat"]
    if not np.all(np.isfinite(rv_hat)) or np.any(rv_hat <= 0.0):
        raise SystemExit("V-1b: ungueltige Prognose")

    realized_2023 = rv[eval_idx]
    baseline_2023 = rv[eval_idx - 1]
    log_real_2023 = np.log(realized_2023)
    log_hat_2023 = prognose["log_hat"]
    train_mean_log = float(np.mean(fit["y"]))
    met_2023 = _kalibrierungs_metriken(
        realized_2023, rv_hat, baseline_2023,
        log_real_2023, log_hat_2023, train_mean_log,
    )
    # In-Sample 2022 (nur Bericht).
    realized_2022 = rv[22:251]
    forecast_2022 = np.exp(fit["yhat"])
    baseline_2022 = rv[21:250]
    met_2022 = _kalibrierungs_metriken(
        realized_2022, forecast_2022, baseline_2022,
        np.log(realized_2022), fit["yhat"], train_mean_log,
    )
    met_2022["rolle"] = "in_sample_training_2022_nur_bericht"
    met_2023["rolle"] = "out_of_sample_2023_gate"

    def kriterium(wert: float | None, schwelle: float = 0.0) -> dict[str, Any]:
        erfuellt = bool(wert is not None and math.isfinite(wert) and wert > schwelle)
        return {"wert": wert, "schwelle": f"> {schwelle:g}", "erfuellt": erfuellt}

    krit = {
        "qlike_skill": kriterium(met_2023["qlike_skill"]),
        "spearman": kriterium(met_2023["spearman"]),
        "log_r2_oos": kriterium(met_2023["log_r2_oos"]),
    }
    # QLIKE-Basis muss > 0 sein, sonst Kriterium nicht auswertbar.
    if not (met_2023["qlike_rw"] is not None and math.isfinite(met_2023["qlike_rw"]) and met_2023["qlike_rw"] > 0.0):
        krit["qlike_skill"]["erfuellt"] = False
    kalibrierung_bestanden = bool(all(k["erfuellt"] for k in krit.values()) and met_2023["n"] >= MIN_EVAL_TAGE)
    kalibrierung = {
        "status": "bestanden" if kalibrierung_bestanden else "nicht_bestanden",
        "bestanden": kalibrierung_bestanden,
        "kriterien": krit,
        "metriken_2023": met_2023,
        "metriken_2022_insample": met_2022,
        "prognosen_2023": [
            {
                "datum": daten.tage[int(d)].datum,
                "rv_realisiert": float(rv[int(d)]),
                "rv_baseline": float(rv[int(d) - 1]),
                "rv_hat": float(rv_hat[i]),
                "log_rv_hat": float(prognose["log_hat"][i]),
                "sigma_hat": float(math.sqrt(rv_hat[i])),
            }
            for i, d in enumerate(eval_idx)
        ],
    }

    kosten = _lade_kosten(root)
    handelsprobe = fuehre_handelsprobe_aus(
        daten.tage, rv, beta, eval_idx, prognose=prognose, k=K_BRACKET,
        commission_per_share=kosten["commission_per_share"],
        min_commission=kosten["min_commission"],
        slippage_bps=kosten["slippage_bps"],
    )
    if kalibrierung_bestanden and handelsprobe["gate"]["erfuellt"]:
        gesamtstatus = "kalibrierung_und_handelsprobe_bestanden"
    elif kalibrierung_bestanden:
        gesamtstatus = "kalibrierung_bestanden_aber_handelsprobe_nicht_bestanden"
    else:
        gesamtstatus = "nicht_bestanden_volatilitaetsmodell"

    jetzt = stand or STAND
    werkzeug = Path(__file__).resolve()
    werkzeug_sha = _sha256(werkzeug)
    ausgabe_pfad = (
        Path(ausgabe).expanduser()
        if ausgabe is not None and Path(ausgabe).is_absolute()
        else root / (ausgabe if ausgabe is not None else STANDARD_AUSGABE)
    )
    verteilung: dict[str, int] = {}
    for t in daten.tage:
        key = str(len(t.ts))
        verteilung[key] = verteilung.get(key, 0) + 1
    sechs_tage = [t.datum for t in daten.tage if len(t.ts) == 6]
    stunden = [int(ts[11:13]) for ts in daten.ts]
    wochenendtage = sum(
        1 for ts in daten.ts
        if datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").weekday() > 4
    )
    luecken_innerhalb_tag = 0
    for i in range(1, len(daten.ts)):
        if daten.ts[i][:10] == daten.ts[i - 1][:10]:
            t0 = datetime.strptime(daten.ts[i - 1], "%Y-%m-%dT%H:%M:%SZ")
            t1 = datetime.strptime(daten.ts[i], "%Y-%m-%dT%H:%M:%SZ")
            if (t1 - t0).total_seconds() != 3600.0:
                luecken_innerhalb_tag += 1
    session_break_ok = bool(daten.tage) and all(
        t.session_break_erster_ok for t in daten.tage
    )
    ohlc_fehler = int(np.sum(
        (daten.high < daten.low)
        | (daten.high < np.maximum(daten.open, daten.close))
        | (daten.low > np.minimum(daten.open, daten.close))
        | (daten.open <= 0.0) | (daten.close <= 0.0)
        | (daten.high <= 0.0) | (daten.low <= 0.0)
    ))
    bericht = {
        "schema": SCHEMA,
        "stand": jetzt,
        "status": gesamtstatus,
        "ersetzt": "V-1/V-2 als Volatilitaets-Ansatz; alte V-1/V-2-Protokolle und Artefakte bleiben unveraendert nicht_kalibriert",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "takt_aktiv": False,
            "keine_order": True,
            "kein_broker": True,
            "kein_experiment": True,
            "kein_pruefe_holdout": True,
            "db_nicht_beruehrt": True,
            "config_unveraendert": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
        },
        "bindung": {
            "werkzeug": {"pfad": "scripts/v1b_har_rv.py", "sha256": werkzeug_sha},
            "protokoll_json": {"pfad": PROTOKOLL_JSON_REL, "sha256": PROTOKOLL_JSON_SHA},
            "protokoll_dokument": {"pfad": PROTOKOLL_DOC_REL, "sha256": PROTOKOLL_DOC_SHA},
            "profil": {"pfad": "config/stufe1-utc.toml", "sha256": BINDUNGEN[2][2]},
            "manifest": {"pfad": "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json", "sha256": BINDUNGEN[3][2]},
            "qualitaet": {"pfad": "artifacts/stufe1-pruefung/qualitaet-A-utc.json", "sha256": BINDUNGEN[4][2]},
            "a_fenster_manifest": {"pfad": "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json", "sha256": BINDUNGEN[5][2]},
            "config": {"pfad": "config.toml", "sha256": BINDUNGEN[6][2]},
            "gld": {
                "pfad": GLD_REL,
                "sha256": GLD_SHA,
                "ziel_sha256": GLD_SHA,
                "nicht_ts_sha256": GLD_NICHT_TS_SHA,
                "datei_sha256_geprueft": GLD_SHA,
                "zeilen": GLD_META["zeilen"],
                "dev_n": GLD_META["dev_n"],
                "segmente": GLD_META["segmente"],
                "a_fenster": GLD_META["a_fenster"],
                "fenster_zeilen_geparst": len(daten.ts),
                "fenster_zeilen_sha256": daten.fenster_sha256,
                "fenster_zeilen_sha256_methode": "SHA-256 ueber die kanonischen CSV-Zeilen (Manifest-Spaltenreihenfolge, '\\n') der geparsten Fensterzeilen 2022-2023",
                "erste_ts": daten.ts[0],
                "letzte_ts": daten.ts[-1],
                "zeilen_vor_2022_roh_uebersprungen": daten.zeilen_vor_2022,
                "zeilen_ab_2024_geparst": daten.zeilen_ab_2024_geparst,
                "datei_bei_2024_verlassen": daten.datei_bei_2024_verlassen,
                "a_fenster_zeilen_geparst": 0,
                "o_pre_ausgewertet": False,
                "hinweis": "Volle GLD-Datei nur zur SHA-256-Bindung gelesen; Zeilen ausserhalb 2022-2023 nur anhand Zeitstempel uebersprungen bzw. Datei ab 2024 verlassen, nie numerisch geparst.",
            },
        },
        "fenster": {
            "auswahl": "GLD-O-post-Zeilen mit UTC-Zeitstempel >= 2022-01-01T00:00:00Z und < 2024-01-01T00:00:00Z",
            "zeilen": len(daten.ts),
            "jahreszahlen": daten.jahreszahlen,
            "handelstage": len(daten.tage),
            "tage_je_jahr": daten.tage_je_jahr,
            "tage_mit_7_balken": int(verteilung.get("7", 0)),
            "sechs_balken_tage": sechs_tage,
            "erste_ts": daten.ts[0],
            "letzte_ts": daten.ts[-1],
            "zeilen_sha256": daten.fenster_sha256,
            "zeilen_vor_2022_roh_uebersprungen": daten.zeilen_vor_2022,
            "zeilen_ab_2024_geparst": daten.zeilen_ab_2024_geparst,
            "datei_bei_2024_verlassen": daten.datei_bei_2024_verlassen,
            "status": "geparst_und_ausgewertet_nur_entwicklung_2022_2023",
        },
        "datenqualitaet": {
            "zeitbasis": {
                "zeitstempel": len(daten.ts),
                "eindeutig": len(set(daten.ts)),
                "streng_aufsteigend": all(daten.ts[i] < daten.ts[i + 1] for i in range(len(daten.ts) - 1)),
                "format": "YYYY-MM-DDTHH:MM:SSZ, Minuten/Sekunden 00",
                "stunden_min": min(stunden),
                "stunden_max": max(stunden),
                "stunden_verteilung": {str(h): stunden.count(h) for h in sorted(set(stunden))},
                "wochenendtage": wochenendtage,
                "sechs_balken_tage": sechs_tage,
                "tage_mit_7_balken": int(verteilung.get("7", 0)),
                "luecken_innerhalb_tag": luecken_innerhalb_tag,
                "session_break_erster_balken_ok": session_break_ok,
                "tagesgrenzen": (
                    f"{len(daten.tage)} Handelstage, 2022: {daten.tage_je_jahr.get('2022', 0)}, "
                    f"2023: {daten.tage_je_jahr.get('2023', 0)}"
                ),
            },
            "ohlc": {
                "zeilen_geprueft": len(daten.ts),
                "fehler": ohlc_fehler,
                "regeln": "endliche positive Preise, high >= max(open,close), low <= min(open,close), high >= low, Volumen >= 0, session_break in {0,1}, keine Duplikate",
            },
            "spread": {
                "anzahl": int(daten.spread.size),
                "anzahl_ungleich_null": int(np.sum(daten.spread != 0.0)),
                "werte": [float(v) for v in sorted(set(float(x) for x in daten.spread))],
                "minimum": float(np.min(daten.spread)),
                "maximum": float(np.max(daten.spread)),
                "unbrauchbar": True,
                "befund": "spread ist in allen 3506 Zeilen exakt 0.0; keine empirische Spread-Verteilung; nicht als Spread 0 interpretiert",
                "folge": "HAR-RV nutzt kein Spread-Feld; Handelsprobe mit config.toml [kosten] ohne zusaetzlichen Spread und Kostenstufen 1x/2x/4x/8x",
            },
        },
        "modell": {
            "tages_rv": "RV_d = sum_j r_{d,j}^2 mit r_{d,j}=ln(close_{d,j}/close_{d,j-1}) innerhalb desselben UTC-Tages, j=2..n_d; keine Overnight-Rendite, erster Balken ohne Rendite",
            "features": "x_d=ln(RV_t), x_w=ln(mean(RV_{t-4..t})), x_m=ln(mean(RV_{t-21..t})); Ziel y_t=ln(RV_{t+1}), t>=21",
            "gleichung": "ln(RV_{t+1}) = beta0 + beta_d*x_d + beta_w*x_w + beta_m*x_m + e",
            "schaetzung": "OLS mit Intercept auf Zieltage 2022 (t=21..249, 229 Paare), np.linalg.lstsq, Rang 4 erforderlich",
            "prognose": "Koeffizienten aus 2022 eingefroren; rv_hat_d=exp(x_{d-1} @ beta), sigma_hat_d=sqrt(rv_hat_d), d=251..500 (2023); keine Bias-Korrektur; keine Zukunft",
            "n_train": fit["n_train"],
            "n_eval": int(eval_idx.size),
            "rang": fit["rang"],
            "beta": [float(x) for x in beta],
            "beta_namen": ["beta0", "beta_d", "beta_w", "beta_m"],
            "train_r2": fit["train_r2"],
            "train_mean_log_rv": train_mean_log,
            "train_tage": "2022, Tage 22..250 (229 Ziele)",
            "eval_tage": "2023, Tage 251..500 (250 Prognosen)",
            "baseline": "Random-Walk rv_base_d=RV_{d-1}; Log-Konstante = train_mean_log_rv",
            "keine_zukunft": "Prognose fuer Tag d nutzt nur RV bis d-1; Koeffizienten nur aus 2022",
            "ungueltig": "nicht endliche Koeffizienten, Rang < 4, nicht endliche oder <=0 Prognose, RV <=0: Abbruch ohne Ersetzung",
        },
        "kalibrierung": kalibrierung,
        "handelsprobe": handelsprobe,
        "gesamtbefund": {
            "status": gesamtstatus,
            "kalibrierung_bestanden": kalibrierung_bestanden,
            "handelsprobe_bestanden": bool(handelsprobe["gate"]["erfuellt"]),
            "hinweis": "Entwicklungsevidenz auf 2022-2023; kein Holdout, keine Bestaetigung, keine Order, keine Strategiefamilie V-3",
        },
        "selbstpruefung": {
            "referenzvektoren": referenz,
            "hinweis": "Synthetische Formelvektoren aus dem gebundenen Protokoll; kein Marktergebnis.",
        },
        "zusammenfassung": {
            "nur_entwicklung_2022_2023": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "a_fenster_beruehrt": False,
            "o_pre_ausgewertet": False,
            "order": False,
            "experiment_register_beruehrt": False,
            "pruefe_holdout_aufgerufen": False,
            "db_nicht_beruehrt": True,
            "config_unveraendert": True,
            "status": gesamtstatus,
            "kalibrierung_bestanden": kalibrierung_bestanden,
            "handelsprobe_bestanden": bool(handelsprobe["gate"]["erfuellt"]),
            "qlike_skill_2023": met_2023["qlike_skill"],
            "spearman_2023": met_2023["spearman"],
            "log_r2_oos_2023": met_2023["log_r2_oos"],
            "trades_2023": handelsprobe["gate"]["trades"],
            "har_netto_bps_1x": handelsprobe["gate"]["mean_netto_bps_1x"],
            "baseline_netto_bps_1x": handelsprobe["gate"]["baseline_mean_netto_bps_1x"],
            "spread_feld_unbrauchbar": True,
            "hinweis": "Nur GLD-Entwicklung 2022-2023; kein Holdout, keine Bestaetigung; keine Order.",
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
        "--stand", default=None,
        help="Optionaler Stand-Text; Standard ist der Stand des Protokolls (deterministisch)",
    )
    args = parser.parse_args(argv)
    bericht = fuehre_aus(ausgabe=args.ausgabe, stand=args.stand)
    z = bericht["zusammenfassung"]
    print(f"V-1b Status: {bericht['status']}")
    print(
        f"2023 OOS: QLIKE-Skill={z['qlike_skill_2023']}, "
        f"Spearman={z['spearman_2023']}, Log-R2={z['log_r2_oos_2023']}"
    )
    print(
        f"Handelsprobe: Trades={z['trades_2023']}, "
        f"HAR netto bps 1x={z['har_netto_bps_1x']}, "
        f"Baseline netto bps 1x={z['baseline_netto_bps_1x']}"
    )
    print(f"Spread-Feld unbrauchbar: {z['spread_feld_unbrauchbar']}")
    ziel = Path(args.ausgabe)
    if not ziel.is_absolute():
        ziel = ROOT / ziel
    print(f"Bericht: {ziel / BERICHT_JSON} (nur Fenster 2022-2023 gelesen)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
