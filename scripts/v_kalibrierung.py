#!/usr/bin/env python3
"""Kalibrierungsstudien V-1 und V-2: ausschliesslich O-post-Entwicklung bis 2021.

Dieses Leseskript ist absichtlich auf das Entwicklungsfenster beschraenkt:
GLD-O-post-Zeilen mit UTC-Zeitstempel < 2022-01-01 (12.505 Zeilen). Das
versiegelte Kalibrierungsfenster 2022-2023 (3.506 Zeilen) wird weder geparst
noch ausgewertet; O-pre wird nur anhand des Zeitstempels als Rohtext
uebersprungen und nie in eine Rechnung uebernommen. Die Datei-SHA-256 wird
ueber die gesamte gebundene Datei geprueft (Bindung), nicht als Datenzugriff.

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
import re
import sys
import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import stufe1_datenversion as dv  # noqa: E402

SCHEMA = "paper-testplan-v-kalibrierung-entwicklung.v1"
STANDARD_AUSGABE = "artifacts/paper-testplan"
BERICHT_JSON = "v-kalibrierung-entwicklung.json"
BERICHT_MD = "v-kalibrierung-entwicklung.md"
BERICHT_SHA = "v-kalibrierung-entwicklung.sha256"

Z50 = 0.6744897501960817
Z80 = 1.2815515655446004
OLS_FENSTER = 600
V1_WARMUP_ZEILEN = 602  # erster Index t mit 601 abgeschlossenen Renditen
V2_WARMUP_ZEILEN = 1202  # zusaetzlich sigma_hat_s fuer alle 600 Fensterkerzen
LEVELS = (0.5, 1.0, 1.5)
P_CLIP = 1.0 / 1200.0
MINDESTFAELLE = 100
MINDESTZEILEN_VERSIEGELT = 600
MINDESTZEILEN_ENTWICKLUNG = 2000

O_POST_START = "2014-11-24T00:00:00Z"
CUTOFF = "2022-01-01T00:00:00Z"
GLD_REL = "daten/stufe1/prepared/h1-utc/Nasdaq/GLD.csv.gz"
GLD_SHA = "d900d050f869592679bdac9752debfe95aa8e94acb474d416c5d20ee1b76e602"
GLD_NICHT_TS_SHA = "0552512338c96f51fe4ae8e705e1024e3a927b6a0f3b2f4bd065fcdccb8222c1"
GLD_META = {
    "zeilen": 39009,
    "dev_n": 33641,
    "segmente": {"O-pre": 17630, "O-post": 17187, "N": 4192},
}
ERWARTETE_DEV_ZEILEN = 12505
ERWARTETE_O_PRE_ZEILEN = 17630
ERWARTETE_VERSIEGELT_ZEILEN = 3506
ERWARTETE_DEV_JAHRESZAHLEN = {
    "2014": 180,
    "2015": 1755,
    "2016": 1764,
    "2017": 1755,
    "2018": 1753,
    "2019": 1763,
    "2020": 1771,
    "2021": 1764,
}
SPALTEN = (
    "ts", "open", "high", "low", "close", "tick_volume", "real_volume",
    "spread", "session_break",
)
TS_MUSTER = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

BINDUNGEN: tuple[tuple[str, str, str], ...] = (
    (
        "Protokoll V-1",
        "artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json",
        "85f00777ca10b5f0d3e1d0d573ba8e7b7bc80f9cf7d7229655b4374299a5efb6",
    ),
    (
        "Protokoll V-2",
        "artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json",
        "02016affaf8af51abf18c144829f7203a8d2728a6a04c1cb5f68df88702bbc4b",
    ),
    (
        "A-Fenster-Manifest",
        "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json",
        "82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3",
    ),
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
        "config.toml",
        "config.toml",
        "950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055",
    ),
)


@dataclass(frozen=True)
class Entwicklungsdaten:
    """Nur geparste O-post-Entwicklungszeilen bis 2021-12-31."""

    ts: tuple[str, ...]
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    dev_sha256: str
    o_pre_roh_zeilen: int
    jahreszahlen: dict[str, int]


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
        config_roh = tomllib.loads((root / "config.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as fehler:
        raise SystemExit(f"config.toml: nicht lesbar oder kein gueltiges TOML: {fehler}") from fehler
    if config_roh.get("paper", {}).get("order_freigabe") is not False:
        raise SystemExit("Paper-Sperre verletzt: order_freigabe ist nicht false")

    protokolle: dict[str, Any] = {}
    for name, schluessel, rel in (
        ("V-1", "protokoll_v1", "artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json"),
        ("V-2", "protokoll_v2", "artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json"),
    ):
        prot = _lies_json(root / rel)
        if prot.get("schema") != "paper-testplan-kalibrierungsprotokoll.v1":
            raise SystemExit(f"Protokoll {name}: unerwartetes Schema")
        if prot.get("familie") != name:
            raise SystemExit(f"Protokoll {name}: falsche Familie")
        paper = prot.get("paper")
        if not isinstance(paper, dict) or paper.get("order_freigabe") is not False:
            raise SystemExit(f"Protokoll {name}: order_freigabe ist nicht false")
        if paper.get("paper_only") is not True:
            raise SystemExit(f"Protokoll {name}: paper_only ist nicht true")
        fenster = prot.get("datenbasis", {}).get("fenster", {})
        entwicklung = fenster.get("entwicklung", {})
        versiegelt = fenster.get("versiegeltes_kalibrierungsfenster", {})
        if entwicklung.get("zeilen") != ERWARTETE_DEV_ZEILEN:
            raise SystemExit(f"Protokoll {name}: Entwicklungszeilen weichen ab")
        if versiegelt.get("zeilen") != ERWARTETE_VERSIEGELT_ZEILEN:
            raise SystemExit(f"Protokoll {name}: Zeilen des versiegelten Fensters weichen ab")
        gld = prot.get("datenbasis", {}).get("gld", {})
        if (
            gld.get("ziel_sha256") != GLD_SHA
            or gld.get("nicht_ts_sha256") != GLD_NICHT_TS_SHA
            or gld.get("zeilen") != GLD_META["zeilen"]
            or gld.get("dev_n") != GLD_META["dev_n"]
            or gld.get("segmente") != GLD_META["segmente"]
        ):
            raise SystemExit(f"Protokoll {name}: GLD-Bindung weicht ab")
        protokolle[schluessel] = prot
    return protokolle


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
        if eintrag.get(feld) != (
            GLD_SHA if feld == "ziel_sha256" else
            GLD_NICHT_TS_SHA if feld == "nicht_ts_sha256" else
            GLD_META[feld]
        ):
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
        raise SystemExit(f"GLD-Entwicklungszeile: Zeitstempel ungueltig: {ts!r}")
    try:
        zeit = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as fehler:
        raise SystemExit(f"GLD-Entwicklungszeile: Zeitstempel unlesbar: {ts!r}") from fehler
    if zeit.weekday() == 6:
        raise SystemExit(f"GLD-Entwicklungszeile: Sonntag in UTC-Reihe: {ts}")
    if not 12 <= zeit.hour <= 21:
        raise SystemExit(f"GLD-Entwicklungszeile: UTC-Stunde ausserhalb 12..21: {ts}")
    return zeit


def _lies_entwicklungs_zeilen(
    pfad: Path,
    *,
    erwartete_zeilen: int = ERWARTETE_DEV_ZEILEN,
    erwartete_o_pre: int = ERWARTETE_O_PRE_ZEILEN,
    erwartete_jahre: dict[str, int] | None = None,
) -> Entwicklungsdaten:
    """Liest nur O-post-Zeilen < CUTOFF; Zeilen ab CUTOFF werden nicht geparst.

    Vor O_POST_START werden Zeilen ausschliesslich als Rohtext anhand des
    Zeitstempels uebersprungen; ihre OHLCV-Werte werden nie konvertiert oder
    ausgewertet. Ab CUTOFF wird die Datei sofort verlassen.
    """
    soll_jahre = (
        dict(ERWARTETE_DEV_JAHRESZAHLEN) if erwartete_jahre is None else dict(erwartete_jahre)
    )
    ts_liste: list[str] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    jahre: dict[str, int] = {}
    hasher = hashlib.sha256()
    o_pre = 0
    letzter_dev_ts: str | None = None

    try:
        with gzip.open(pfad, "rt", encoding="utf-8", newline="") as datei:
            leser = csv.reader(datei)
            kopf = next(leser, None)
            if kopf is None or tuple(kopf) != SPALTEN:
                raise SystemExit(f"{pfad}: Spalten weichen vom Manifest ab")
            for zeile in leser:
                if not zeile:
                    continue
                if len(zeile) != len(SPALTEN):
                    raise SystemExit(f"{pfad}: Zeile mit falscher Spaltenzahl vor CUTOFF")
                ts = zeile[0]
                if ts >= CUTOFF:
                    break  # versiegeltes Fenster/A-Fenster: nicht parsen
                if ts < O_POST_START:
                    o_pre += 1  # O-pre: nur Rohtext ueberspringen
                    continue
                if letzter_dev_ts is not None and ts <= letzter_dev_ts:
                    raise SystemExit(f"{pfad}: Entwicklungs-Zeitstempel nicht streng aufsteigend")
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
                    raise SystemExit(f"{pfad}: Entwicklungszeile nicht numerisch: {ts}") from fehler
                werte = (open_, high, low, close, tick_volume, real_volume, spread)
                if not all(math.isfinite(w) for w in werte):
                    raise SystemExit(f"{pfad}: Entwicklungszeile enthaelt nicht endliche Werte: {ts}")
                if close <= 0 or high <= 0 or low <= 0 or open_ <= 0:
                    raise SystemExit(f"{pfad}: Entwicklungszeile enthaelt nichtpositive Preise: {ts}")
                if high < low or not (low <= min(open_, close) and high >= max(open_, close)):
                    raise SystemExit(f"{pfad}: Entwicklungszeile verletzt OHLC-Konsistenz: {ts}")
                if tick_volume < 0 or real_volume < 0 or spread < 0:
                    raise SystemExit(f"{pfad}: Entwicklungszeile enthaelt negatives Volumen: {ts}")
                if session_break not in (0, 1):
                    raise SystemExit(f"{pfad}: session_break ungueltig: {ts}")
                letzter_dev_ts = ts
                ts_liste.append(ts)
                highs.append(high)
                lows.append(low)
                closes.append(close)
                jahr = str(zeit.year)
                jahre[jahr] = jahre.get(jahr, 0) + 1
                hasher.update((",".join(zeile) + "\n").encode("utf-8"))
    except OSError as fehler:
        raise SystemExit(f"GLD-Datei nicht lesbar: {pfad}: {fehler}") from fehler

    if o_pre != erwartete_o_pre:
        raise SystemExit(
            f"{pfad}: uebersprungene O-pre-Zeilen {o_pre} statt {erwartete_o_pre}"
        )
    if len(ts_liste) != erwartete_zeilen:
        raise SystemExit(
            f"{pfad}: Entwicklungszeilen {len(ts_liste)} statt {erwartete_zeilen}"
        )
    if jahre != soll_jahre:
        raise SystemExit(f"{pfad}: Entwicklungs-Jahreszahlen weichen ab: {jahre}")
    return Entwicklungsdaten(
        ts=tuple(ts_liste),
        high=np.asarray(highs, dtype=float),
        low=np.asarray(lows, dtype=float),
        close=np.asarray(closes, dtype=float),
        dev_sha256=hasher.hexdigest(),
        o_pre_roh_zeilen=o_pre,
        jahreszahlen=jahre,
    )


def lade_gld_entwicklung(pfad: Path) -> Entwicklungsdaten:
    """Prueft die volle Dateibindung und liest nur O-post-Entwicklung."""
    ist = _sha256(pfad)
    if ist != GLD_SHA:
        raise SystemExit(f"GLD-Bindung verletzt: Datei-SHA-256 {ist} statt {GLD_SHA}")
    return _lies_entwicklungs_zeilen(pfad)


# ---------------------------------------------------------------------------
# Formeln und Referenzvektoren


def ols_600(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """OLS mit Intercept y = alpha + beta*x ueber genau die uebergebenen Paare."""
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    if x_arr.ndim != 1 or x_arr.shape != y_arr.shape or len(x_arr) == 0:
        raise ValueError("OLS-Paare muessen gleich lange 1D-Arrays sein")
    if float(np.ptp(x_arr)) == 0.0:
        return math.nan, math.nan
    mx = float(x_arr.mean())
    my = float(y_arr.mean())
    dx = x_arr - mx
    dy = y_arr - my
    sxx = float((dx * dx).sum())
    sxy = float((dx * dy).sum())
    if not math.isfinite(sxx) or not math.isfinite(sxy) or sxx <= 0.0:
        return math.nan, math.nan
    beta = sxy / sxx
    alpha = my - beta * mx
    return float(alpha), float(beta)


def _clip_p(p: np.ndarray | float) -> np.ndarray:
    arr = np.asarray(p, dtype=float)
    return np.clip(arr, P_CLIP, 1.0 - P_CLIP)


def _logit(p: np.ndarray | float) -> np.ndarray:
    p_arr = np.asarray(p, dtype=float)
    return np.log(p_arr / (1.0 - p_arr))


def _zell_kennzahlen(p_model: np.ndarray, p_base: np.ndarray, ereignis: np.ndarray) -> dict[str, Any]:
    e = np.asarray(ereignis, dtype=float)
    pm = np.asarray(p_model, dtype=float)
    pb = np.asarray(p_base, dtype=float)
    n = int(len(e))
    modell_brier = float(np.mean((pm - e) ** 2)) if n else None
    basis_brier = float(np.mean((pb - e) ** 2)) if n else None
    skill: float | None = None
    if basis_brier is not None and basis_brier > 0.0 and modell_brier is not None:
        skill = float(1.0 - modell_brier / basis_brier)
    return {
        "faelle": n,
        "ereignisse": int(e.sum()),
        "nicht_ereignisse": int(n - e.sum()),
        "brier_modell": modell_brier,
        "brier_basis": basis_brier,
        "brier_skill": skill,
    }


def _quantil_linear(werte: np.ndarray, q: float) -> float:
    """Linear interpoliertes Quantil (entspricht numpy.quantile(method='linear'))."""
    arr = np.sort(np.asarray(werte, dtype=float).ravel())
    if arr.size == 0:
        raise ValueError("Quantil aus leerer Verteilung")
    if not 0.0 <= q <= 1.0:
        raise ValueError("Quantil q muss in [0, 1] liegen")
    if arr.size == 1:
        return float(arr[0])
    h = (arr.size - 1) * q
    lo = int(math.floor(h))
    hi = min(lo + 1, arr.size - 1)
    return float(arr[lo] + (h - lo) * (arr[hi] - arr[lo]))


def _quantil_grenzen(werte: np.ndarray) -> list[float]:
    return [_quantil_linear(werte, q) for q in (0.2, 0.4, 0.6, 0.8)]


def _klassen_masken(werte: np.ndarray, grenzen: list[float]) -> np.ndarray:
    """Klasse 1: <= g1; Klasse 2: (g1, g2]; ...; Klasse 5: > g4."""
    return np.searchsorted(np.asarray(grenzen, dtype=float), np.asarray(werte, dtype=float), side="left")


def _average_ranks(x: np.ndarray) -> np.ndarray:
    arr = np.asarray(x, dtype=float)
    n = arr.size
    order = np.argsort(arr, kind="stable")
    ranks = np.empty(n, dtype=float)
    i = 0
    while i < n:
        j = i + 1
        while j < n and arr[order[j]] == arr[order[i]]:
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
    wert = float((dx * dy).sum() / nenner)
    return max(-1.0, min(1.0, wert))


def logistische_regression(
    p_model: np.ndarray, ereignis: np.ndarray, *, max_iter: int = 100,
) -> dict[str, Any]:
    """Ungewichtete MLE fuer logit(P(E=1)) = a + b*logit(p_clip)."""
    p = np.asarray(p_model, dtype=float)
    e = np.asarray(ereignis, dtype=float)
    if p.shape != e.shape or p.ndim != 1 or p.size == 0:
        return {"konvergiert": False, "grund": "ungueltige_eingabe", "iterationen": 0,
                "intercept": None, "steigung": None, "log_likelihood": None}
    x = _logit(_clip_p(p))
    if not np.all(np.isfinite(x)):
        return {"konvergiert": False, "grund": "nicht_endliches_x", "iterationen": 0,
                "intercept": None, "steigung": None, "log_likelihood": None}
    if not np.all((e == 0.0) | (e == 1.0)):
        return {"konvergiert": False, "grund": "ungueltiges_ereignis", "iterationen": 0,
                "intercept": None, "steigung": None, "log_likelihood": None}
    mittel = float(e.mean())
    if mittel <= 0.0 or mittel >= 1.0:
        return {"konvergiert": False, "grund": "keine_ereignisvariation", "iterationen": 0,
                "intercept": None, "steigung": None, "log_likelihood": None}
    design = np.column_stack((np.ones_like(x), x))
    beta = np.array([math.log(mittel / (1.0 - mittel)), 0.0], dtype=float)

    def loglik(b: np.ndarray) -> float:
        eta = design @ b
        # stabile Log-Likelihood fuer y in {0,1}
        ll = np.where(e == 1.0, -np.logaddexp(0.0, -eta), -np.logaddexp(0.0, eta))
        return float(ll.sum())

    aktuell = loglik(beta)
    konvergiert = False
    grund = "max_iterationen"
    iterationen = 0
    for iteration in range(1, max_iter + 1):
        iterationen = iteration
        eta = design @ beta
        mu = np.where(eta >= 0.0, 1.0 / (1.0 + np.exp(-eta)),
                      np.exp(eta) / (1.0 + np.exp(eta)))
        gewichte = mu * (1.0 - mu)
        gradient = design.T @ (e - mu)
        hessian = design.T @ (design * gewichte[:, None])
        det = float(hessian[0, 0] * hessian[1, 1] - hessian[0, 1] * hessian[1, 0])
        if (
            not np.all(np.isfinite(gradient))
            or not np.all(np.isfinite(hessian))
            or not math.isfinite(det)
            or abs(det) < 1e-18
        ):
            grund = "singulaere_hessematrix"
            break
        if float(np.max(np.abs(gradient))) < 1e-10:
            konvergiert = True
            grund = "gradient_toleranz"
            break
        schritt = np.linalg.solve(hessian, gradient)
        if not np.all(np.isfinite(schritt)):
            grund = "nicht_endlicher_schritt"
            break
        # Schrittweiten-Halbierung: Log-Likelihood darf nicht sinken.
        faktor = 1.0
        kandidat = beta + schritt
        neu = loglik(kandidat)
        while neu < aktuell - 1e-12 and faktor > 2.0 ** -30:
            faktor *= 0.5
            kandidat = beta + faktor * schritt
            neu = loglik(kandidat)
        delta = float(np.max(np.abs(kandidat - beta)))
        beta = kandidat
        aktuell = neu
        if delta < 1e-12:
            konvergiert = True
            grund = "schritt_toleranz"
            break
    if not np.all(np.isfinite(beta)):
        konvergiert = False
        grund = "nicht_endliche_koeffizienten"
    return {
        "konvergiert": bool(konvergiert),
        "grund": grund,
        "iterationen": int(iterationen),
        "intercept": float(beta[0]) if konvergiert else None,
        "steigung": float(beta[1]) if konvergiert else None,
        "log_likelihood": float(aktuell) if math.isfinite(aktuell) else None,
    }


def v2_zellreihen(
    log_high: np.ndarray,
    log_low: np.ndarray,
    r: np.ndarray,
    sigma: np.ndarray,
    t_idx: np.ndarray,
    k: float,
) -> dict[str, dict[str, np.ndarray]]:
    """Berechnet p_model, p_base und Ereignis fuer die vier Zellen eines Levels.

    t_idx muss zusammenhaengend ab 1202 sein (V-2-Warmup); jede der 600
    Fensterkerzen braucht ein gueltiges sigma_hat_s.
    """
    t_arr = np.asarray(t_idx, dtype=int)
    if t_arr.ndim != 1 or t_arr.size == 0:
        raise ValueError("t_idx darf nicht leer sein")
    if not np.array_equal(t_arr, np.arange(t_arr[0], t_arr[0] + t_arr.size)):
        raise ValueError("t_idx muss zusammenhaengend sein")
    n_t = int(t_arr.size)
    start0 = int(t_arr[0]) - OLS_FENSTER
    if start0 < 0:
        raise ValueError("t_idx liegt vor dem 600er-Fenster")
    n_hist = int(t_arr[-1])
    for name, arr in (("log_high", log_high), ("log_low", log_low), ("r", r), ("sigma", sigma)):
        if np.asarray(arr).ndim != 1 or len(arr) <= n_hist:
            raise ValueError(f"{name}: Laenge passt nicht zu t_idx")
    sigma_arr = np.asarray(sigma, dtype=float)
    if not np.all(np.isfinite(sigma_arr[start0:n_hist])) or np.any(sigma_arr[start0:n_hist] <= 0.0):
        raise ValueError("sigma_hat_s im 600er-Fenster ungueltig")
    if not np.all(np.isfinite(sigma_arr[t_arr])) or np.any(sigma_arr[t_arr] <= 0.0):
        raise ValueError("sigma_hat_t ungueltig")

    view_lh = sliding_window_view(np.asarray(log_high, dtype=float), OLS_FENSTER)[start0:start0 + n_t]
    view_ll = sliding_window_view(np.asarray(log_low, dtype=float), OLS_FENSTER)[start0:start0 + n_t]
    view_r = sliding_window_view(np.asarray(r, dtype=float), OLS_FENSTER)[start0:start0 + n_t]
    view_sigma = sliding_window_view(sigma_arr, OLS_FENSTER)[start0:start0 + n_t]
    if view_lh.shape != (n_t, OLS_FENSTER):
        raise ValueError("Fensteransicht hat unerwartete Form")

    sigma_t = sigma_arr[t_arr]
    thr_abs = k * sigma_t
    k_sigma_s = k * view_sigma
    lh_t = np.asarray(log_high, dtype=float)[t_arr]
    ll_t = np.asarray(log_low, dtype=float)[t_arr]
    r_t = np.asarray(r, dtype=float)[t_arr]

    return {
        "touch_oben": {
            "p_model": (view_lh >= k_sigma_s).mean(axis=1),
            "p_base": (view_lh >= thr_abs[:, None]).mean(axis=1),
            "ereignis": lh_t >= thr_abs,
        },
        "touch_unten": {
            "p_model": (view_ll <= -k_sigma_s).mean(axis=1),
            "p_base": (view_ll <= -thr_abs[:, None]).mean(axis=1),
            "ereignis": ll_t <= -thr_abs,
        },
        "close_beyond_oben": {
            "p_model": (view_r >= k_sigma_s).mean(axis=1),
            "p_base": (view_r >= thr_abs[:, None]).mean(axis=1),
            "ereignis": r_t >= thr_abs,
        },
        "close_beyond_unten": {
            "p_model": (view_r <= -k_sigma_s).mean(axis=1),
            "p_base": (view_r <= -thr_abs[:, None]).mean(axis=1),
            "ereignis": r_t <= -thr_abs,
        },
    }


def pruefe_referenzvektoren(protokolle: dict[str, Any]) -> dict[str, Any]:
    """Prueft die gebundenen synthetischen Formelvektoren (kein Marktergebnis)."""
    ref1 = protokolle["protokoll_v1"]["referenzvektoren"]
    ref2 = protokolle["protokoll_v2"]["referenzvektoren"]
    ergebnisse: dict[str, Any] = {"ok": True, "vektoren": {}}

    def pruefe(name: str, ist: float, soll: float, *, tol: float = 1e-9) -> None:
        ok = math.isfinite(ist) and math.isclose(ist, soll, rel_tol=tol, abs_tol=1e-15)
        ergebnisse["vektoren"][name] = {
            "ist": ist, "soll": soll, "ok": bool(ok),
        }
        if not ok:
            ergebnisse["ok"] = False

    # Medianfaktoren und p_clip/Logit
    pruefe("median_z50", Z50, float(ref1["medianfaktoren"]["z50"]), tol=0.0)
    pruefe("median_z80", Z80, float(ref1["medianfaktoren"]["z80"]), tol=0.0)
    pclip_ref = ref1["p_clip"]
    pruefe("p_clip_0", float(_clip_p(0.0)), float(pclip_ref["p0"]), tol=0.0)
    pruefe("p_clip_05", float(_clip_p(0.5)), float(pclip_ref["p0_5"]), tol=0.0)
    pruefe("p_clip_1", float(_clip_p(1.0)), float(pclip_ref["p1"]), tol=0.0)
    pruefe("logit_p0", float(_logit(_clip_p(0.0))), float(pclip_ref["logit_p0"]))
    pruefe("logit_p05", float(_logit(_clip_p(0.5))), float(pclip_ref["logit_p0_5"]), tol=0.0)
    pruefe("logit_p1", float(_logit(_clip_p(1.0))), float(pclip_ref["logit_p1"]))

    # OLS-600 Referenz: 601 Renditen r_0..r_600, 600 Paare s=1..600
    ols_ref = ref1["ols_600"]
    r_ref = np.concatenate((np.full(301, 0.01), np.full(300, 0.02)))
    x_paare = r_ref[:-1] ** 2
    y_paare = r_ref[1:] ** 2
    if len(x_paare) != 600:
        raise SystemExit("OLS-Referenzvektor: falsche Paaranzahl")
    alpha, beta = ols_600(x_paare, y_paare)
    pruefe("ols_alpha", alpha, float(ols_ref["alpha"]))
    pruefe("ols_beta", beta, float(ols_ref["beta"]))
    for name, r_vorher in (("prognose_r_vorher_0_01", 0.01), ("prognose_r_vorher_0_02", 0.02)):
        soll = ols_ref[name]
        x_vorher = r_vorher ** 2
        yhat = alpha + beta * x_vorher
        sigma = math.sqrt(yhat) if yhat > 0 else math.nan
        pruefe(f"{name}_yhat", yhat, float(soll["yhat"]))
        pruefe(f"{name}_sigma", sigma, float(soll["sigma"]))
        pruefe(f"{name}_m50", Z50 * sigma, float(soll["m50"]))
        pruefe(f"{name}_m80", Z80 * sigma, float(soll["m80"]))

    # V-2 Touch-Referenz
    touch_ref = ref2["touch_referenz"]
    n_ref = V2_WARMUP_ZEILEN + 1  # Index 1202 ist die Zielkerze
    log_high = np.zeros(n_ref, dtype=float)
    log_low = np.zeros(n_ref, dtype=float)
    r_ref2 = np.zeros(n_ref, dtype=float)
    sigma_ref = np.full(n_ref, np.nan, dtype=float)
    log_high[602:1202] = 0.015
    log_low[602:1202] = -0.015
    sigma_ref[602:902] = 0.01
    sigma_ref[902:1202] = 0.02
    sigma_ref[1202] = 0.02
    zell_ref = v2_zellreihen(log_high, log_low, r_ref2, sigma_ref, np.array([1202]), 1.0)
    for name in ("touch_oben", "touch_unten", "close_beyond_oben", "close_beyond_unten"):
        pruefe(f"touch_p_model_{name}", float(zell_ref[name]["p_model"][0]),
               float(touch_ref[f"p_model_{name}"]), tol=0.0)
        pruefe(f"touch_p_base_{name}", float(zell_ref[name]["p_base"][0]),
               float(touch_ref[f"p_base_{name}"]), tol=0.0)

    # Steigungs-Referenz
    steig_ref = ref2["steigung_referenz"]["erwartet"]
    p_steig = np.concatenate((np.full(200, 0.25), np.full(200, 0.75)))
    e_steig = np.concatenate((
        np.concatenate((np.ones(50), np.zeros(150))),
        np.concatenate((np.ones(150), np.zeros(50))),
    ))
    fit = logistische_regression(p_steig, e_steig)
    if not fit["konvergiert"]:
        ergebnisse["vektoren"]["steigung_konvergiert"] = {"ist": False, "soll": True, "ok": False}
        ergebnisse["ok"] = False
    else:
        pruefe("steigung_intercept", float(fit["intercept"]), float(steig_ref["intercept"]))
        pruefe("steigung_b", float(fit["steigung"]), float(steig_ref["steigung"]))
    if not ergebnisse["ok"]:
        fehler = [k for k, v in ergebnisse["vektoren"].items() if not v["ok"]]
        raise SystemExit(f"Referenzvektoren nicht bestanden: {', '.join(fehler)}")
    return ergebnisse


# ---------------------------------------------------------------------------
# Modell und Auswertung


def prognostiziere_sigma(close: np.ndarray) -> dict[str, Any]:
    """Rollierendes Trailing-600-OLS fuer jede Kerze ab Index 602."""
    close_arr = np.asarray(close, dtype=float)
    n = int(close_arr.size)
    if n < V1_WARMUP_ZEILEN + 1:
        return {
            "n": n, "returns": np.full(n, np.nan), "t_idx": np.array([], dtype=int),
            "alpha": np.array([]), "beta": np.array([]), "yhat": np.array([]),
            "yhat_roh": np.array([]), "sigma": np.array([]), "sigma_by_row": np.full(n, np.nan),
            "gueltig": np.array([], dtype=bool), "invalid_count": 0, "invalid_t_idx": [],
        }
    if not np.all(np.isfinite(close_arr)) or np.any(close_arr <= 0.0):
        raise ValueError("close muss endlich und positiv sein")
    returns = np.full(n, np.nan, dtype=float)
    returns[1:] = np.log(close_arr[1:] / close_arr[:-1])

    # Paare fuer s=2..N-2: x_s = r_{s-1}^2, y_s = r_s^2. Fuer t=602..N-1
    # entspricht Fenster s=t-600..t-1 genau 600 aufeinanderfolgenden Paaren.
    px = returns[1:n - 2] ** 2
    py = returns[2:n - 1] ** 2
    if len(px) != len(py) or len(px) < OLS_FENSTER:
        raise SystemExit("Zu wenige Paare fuer das 600er-Fenster")
    xwin = sliding_window_view(px, OLS_FENSTER)
    ywin = sliding_window_view(py, OLS_FENSTER)
    t_idx = np.arange(V1_WARMUP_ZEILEN, n, dtype=int)
    p = int(t_idx.size)
    if xwin.shape[0] != p or ywin.shape[0] != p:
        raise SystemExit("Fensterausrichtung fuer OLS-600 stimmt nicht")

    alpha = np.full(p, np.nan, dtype=float)
    beta = np.full(p, np.nan, dtype=float)
    yhat_roh = np.full(p, np.nan, dtype=float)
    yhat = np.full(p, np.nan, dtype=float)
    sigma = np.full(p, np.nan, dtype=float)
    gueltig = np.zeros(p, dtype=bool)
    block = 2000
    for start in range(0, p, block):
        ende = min(p, start + block)
        xw = xwin[start:ende]
        yw = ywin[start:ende]
        mx = xw.mean(axis=1)
        my = yw.mean(axis=1)
        dx = xw - mx[:, None]
        dy = yw - my[:, None]
        sxx = (dx * dx).sum(axis=1)
        sxy = (dx * dy).sum(axis=1)
        x_spanne = xw.max(axis=1) - xw.min(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            b = np.where(
                np.isfinite(sxx) & (sxx > 0.0) & (x_spanne > 0.0), sxy / sxx, np.nan
            )
        a = my - b * mx
        x_prog = returns[t_idx[start:ende] - 1] ** 2
        yh = a + b * x_prog
        ok = (
            np.isfinite(a) & np.isfinite(b) & np.isfinite(x_prog) & np.isfinite(yh)
            & (b >= 0.0) & (a > 0.0) & (yh > 0.0)
        )
        alpha[start:ende] = a
        beta[start:ende] = b
        yhat_roh[start:ende] = yh
        yhat[start:ende] = np.where(ok, yh, np.nan)
        sig = np.full(ende - start, np.nan, dtype=float)
        sig[ok] = np.sqrt(yh[ok])
        sigma[start:ende] = sig
        gueltig[start:ende] = ok

    sigma_by_row = np.full(n, np.nan, dtype=float)
    sigma_by_row[t_idx] = sigma
    return {
        "n": n,
        "returns": returns,
        "t_idx": t_idx,
        "alpha": alpha,
        "beta": beta,
        "yhat": yhat,
        "yhat_roh": yhat_roh,
        "sigma": sigma,
        "sigma_by_row": sigma_by_row,
        "gueltig": gueltig,
        "invalid_count": int((~gueltig).sum()),
        "invalid_t_idx": t_idx[~gueltig][:20].tolist(),
    }


def v1_auswerten(
    t_idx: np.ndarray,
    ts_liste: tuple[str, ...],
    returns: np.ndarray,
    yhat: np.ndarray,
    sigma: np.ndarray,
) -> dict[str, Any]:
    """V-1-Kennzahlen, Intervalle, Klassen und Kriterien auf Entwicklung."""
    t_arr = np.asarray(t_idx, dtype=int)
    yhat_arr = np.asarray(yhat, dtype=float)
    sigma_arr = np.asarray(sigma, dtype=float)
    if len(t_arr) == 0 or yhat_arr.shape != t_arr.shape or sigma_arr.shape != t_arr.shape:
        raise ValueError("V-1-Eingaben passen nicht zusammen")
    if not np.all(np.isfinite(sigma_arr)) or np.any(sigma_arr <= 0.0):
        raise ValueError("V-1: ungueltige Prognosebreite")
    p = int(t_arr.size)
    r_target = returns[t_arr]
    y_target = r_target ** 2
    abs_target = np.abs(r_target)
    m50 = Z50 * sigma_arr
    m80 = Z80 * sigma_arr
    ereignis = (abs_target > m50).astype(float)

    # Basisrate q_t im selben 600er-Fenster vor t, gegen das aktuelle m_t.
    abs_returns = np.abs(returns)
    fenster = sliding_window_view(abs_returns, OLS_FENSTER)[2:2 + p]
    if fenster.shape != (p, OLS_FENSTER):
        raise ValueError("V-1: Fensteransicht hat unerwartete Form")
    q = np.empty(p, dtype=float)
    block = 2000
    for start in range(0, p, block):
        ende = min(p, start + block)
        q[start:ende] = (fenster[start:ende] > m50[start:ende, None]).mean(axis=1)

    model_brier = float(np.mean((0.5 - ereignis) ** 2))
    basis_brier = float(np.mean((q - ereignis) ** 2))
    skill = float(1.0 - model_brier / basis_brier) if basis_brier > 0.0 else None

    def intervall(z: float, nominal: float) -> dict[str, Any]:
        schwelle = z * sigma_arr
        innen = abs_target <= schwelle
        aussen = ~innen
        n_innen = int(innen.sum())
        n_aussen = int(aussen.sum())
        abdeckung = float(innen.mean())
        abweichung_pp = (abdeckung - nominal) * 100.0
        erfuellt = (
            abs(abdeckung - nominal) <= 0.05 + 1e-15
            and n_innen >= MINDESTFAELLE
            and n_aussen >= MINDESTFAELLE
        )
        return {
            "nominal": float(nominal),
            "abdeckung": abdeckung,
            "abweichung_pp": float(abweichung_pp),
            "innen": n_innen,
            "aussen": n_aussen,
            "mindestfaelle": MINDESTFAELLE,
            "erfuellt": bool(erfuellt),
        }

    iv50 = intervall(Z50, 0.5)
    iv80 = intervall(Z80, 0.8)
    rho = spearman(yhat_arr, y_target)
    kriterien = {
        "brier_skill": {
            "brier_modell": model_brier,
            "brier_basis": basis_brier,
            "skill": skill,
            "basis_brier_positiv": bool(basis_brier > 0.0),
            "erfuellt": bool(skill is not None and skill > 0.0 and basis_brier > 0.0),
        },
        "intervall_50": iv50,
        "intervall_80": iv80,
        "rangkorrelation": {
            "spearman": rho,
            "faelle": p,
            "erfuellt": bool(rho is not None and rho > 0.0),
        },
    }
    alle_erfuellt = all(bool(v["erfuellt"]) for v in kriterien.values())

    # Eingefrorene Quintilgrenzen aus Entwicklung (sigma_hat_t).
    quintil_grenzen = _quantil_grenzen(sigma_arr)
    klasse_idx = _klassen_masken(sigma_arr, quintil_grenzen)
    quintile: list[dict[str, Any]] = []
    for b in range(5):
        maske = klasse_idx == b
        n_b = int(maske.sum())
        eintrag: dict[str, Any] = {
            "klasse": b + 1,
            "von_exklusiv": None if b == 0 else quintil_grenzen[b - 1],
            "bis_inklusive": None if b == 4 else quintil_grenzen[b],
            "faelle": n_b,
        }
        if n_b:
            eintrag.update({
                "sigma_mittel": float(sigma_arr[maske].mean()),
                "sigma_min": float(sigma_arr[maske].min()),
                "sigma_max": float(sigma_arr[maske].max()),
                "yhat_mittel": float(yhat_arr[maske].mean()),
                "y_mittel": float(y_target[maske].mean()),
                "abdeckung_50": float((abs_target[maske] <= (Z50 * sigma_arr[maske])).mean()),
                "abdeckung_80": float((abs_target[maske] <= (Z80 * sigma_arr[maske])).mean()),
            })
        else:
            eintrag.update({
                "sigma_mittel": None, "sigma_min": None, "sigma_max": None,
                "yhat_mittel": None, "y_mittel": None,
                "abdeckung_50": None, "abdeckung_80": None,
            })
        eintrag["mindestfaelle_ok"] = bool(n_b >= MINDESTFAELLE)
        quintile.append(eintrag)

    # Jahre vollstaendig berichten (auch 2014 mit 0 Prognosen wegen Warmup).
    alle_jahre = sorted({int(ts[:4]) for ts in ts_liste})
    jahre_t = np.array([int(ts_liste[int(i)][:4]) for i in t_arr], dtype=int)
    jahre_bericht: list[dict[str, Any]] = []
    for jahr in alle_jahre:
        maske = jahre_t == jahr
        n_j = int(maske.sum())
        eintrag_j: dict[str, Any] = {"jahr": int(jahr), "faelle": n_j}
        if n_j:
            abs_j = abs_target[maske]
            sig_j = sigma_arr[maske]
            e_j = ereignis[maske]
            q_j = q[maske]
            modell_j = float(np.mean((0.5 - e_j) ** 2))
            basis_j = float(np.mean((q_j - e_j) ** 2))
            eintrag_j.update({
                "sigma_mittel": float(sig_j.mean()),
                "yhat_mittel": float(yhat_arr[maske].mean()),
                "y_mittel": float(y_target[maske].mean()),
                "rmse_yhat_y": float(math.sqrt(np.mean((yhat_arr[maske] - y_target[maske]) ** 2))),
                "brier_modell": modell_j,
                "brier_basis": basis_j,
                "brier_skill": float(1.0 - modell_j / basis_j) if basis_j > 0.0 else None,
                "abdeckung_50": float((abs_j <= Z50 * sig_j).mean()),
                "abdeckung_80": float((abs_j <= Z80 * sig_j).mean()),
                "spearman": spearman(yhat_arr[maske], y_target[maske]),
            })
        else:
            eintrag_j.update({
                "sigma_mittel": None, "yhat_mittel": None, "y_mittel": None,
                "rmse_yhat_y": None, "brier_modell": None, "brier_basis": None,
                "brier_skill": None, "abdeckung_50": None, "abdeckung_80": None,
                "spearman": None,
            })
        jahre_bericht.append(eintrag_j)

    return {
        "status": "entwicklung_ausgewertet",
        "bestaetigung": False,
        "stichprobe": {
            "entwicklung_zeilen": len(ts_liste),
            "prognosen": p,
            "warmup_zeilen": V1_WARMUP_ZEILEN,
            "warmup_renditen": V1_WARMUP_ZEILEN - 1,
            "warmup_hinweis": "602 Zeilen bis zur ersten Prognosekerze; davor liegen 601 abgeschlossene Renditen (Protokoll-Warmup).",
            "erste_prognose_ts": ts_liste[int(t_arr[0])],
            "letzte_prognose_ts": ts_liste[int(t_arr[-1])],
            "ereignisse": int(ereignis.sum()),
            "nicht_ereignisse": int(p - ereignis.sum()),
        },
        "verteilung": {
            "yhat_mittel": float(yhat_arr.mean()),
            "yhat_median": float(np.median(yhat_arr)),
            "rmse_yhat_y": float(math.sqrt(np.mean((yhat_arr - y_target) ** 2))),
            "y_mittel": float(y_target.mean()),
            "y_median": float(np.median(y_target)),
            "sigma_mittel": float(sigma_arr.mean()),
            "sigma_median": float(np.median(sigma_arr)),
            "abdeckung_prognostiziert_50": 0.5,
            "abdeckung_prognostiziert_80": 0.8,
            "abdeckung_beobachtet_50": iv50["abdeckung"],
            "abdeckung_beobachtet_80": iv80["abdeckung"],
        },
        "kriterien": kriterien,
        "entwicklungsbefund": "kriterien_erfuellt" if alle_erfuellt else "kriterien_nicht_erfuellt",
        "bins_eingefroren": {
            "status": "eingefroren_aus_entwicklung",
            "methode": "20/40/60/80-Prozent-Quantile der Entwicklungs-Prognosen sigma_hat_t, lineare Interpolation; Klasse 1 <= q20, Klasse 2 (q20,q40], ..., Klasse 5 > q80",
            "grenzen": quintil_grenzen,
        },
        "quintile": quintile,
        "jahre": jahre_bericht,
        "hinweis": "Nur O-post-Entwicklung bis 2021-12-31; keine Bestaetigung, versiegeltes Fenster 2022-2023 nicht gelesen.",
    }


ZELLEN_DEF = (
    ("touch_oben", "Touch", "oben"),
    ("touch_unten", "Touch", "unten"),
    ("close_beyond_oben", "Close beyond", "oben"),
    ("close_beyond_unten", "Close beyond", "unten"),
)


def _ungueltige_v1_bericht(
    daten: Entwicklungsdaten, modell: dict[str, Any],
) -> dict[str, Any]:
    """Berichtet V-1 nach Protokoll als nicht kalibriert, wenn Prognosen ungueltig sind."""
    t_arr = np.asarray(modell["t_idx"], dtype=int)
    r = modell["returns"]
    alpha = np.asarray(modell["alpha"], dtype=float)
    beta = np.asarray(modell["beta"], dtype=float)
    x_pred = r[t_arr - 1] ** 2
    yhat_roh = alpha + beta * x_pred
    nicht_endlich = ~(np.isfinite(alpha) & np.isfinite(beta) & np.isfinite(yhat_roh))
    beta_negativ = np.isfinite(beta) & (beta < 0.0)
    alpha_nicht_positiv = np.isfinite(alpha) & (alpha <= 0.0)
    yhat_nicht_positiv = np.isfinite(yhat_roh) & (yhat_roh <= 0.0)
    ungueltig = nicht_endlich | beta_negativ | alpha_nicht_positiv | yhat_nicht_positiv
    idx_bad = np.flatnonzero(ungueltig)
    beispiele: list[dict[str, Any]] = []
    for idx in idx_bad[:10]:
        gruende: list[str] = []
        if nicht_endlich[idx]:
            gruende.append("nicht_endlich")
        if beta_negativ[idx]:
            gruende.append("beta_negativ")
        if alpha_nicht_positiv[idx]:
            gruende.append("alpha_nicht_positiv")
        if yhat_nicht_positiv[idx]:
            gruende.append("yhat_nicht_positiv")
        beispiele.append({
            "ts": daten.ts[int(t_arr[idx])],
            "alpha": float(alpha[idx]) if math.isfinite(float(alpha[idx])) else None,
            "beta": float(beta[idx]) if math.isfinite(float(beta[idx])) else None,
            "r_vorher": float(r[int(t_arr[idx]) - 1]),
            "yhat_roh": float(yhat_roh[idx]) if math.isfinite(float(yhat_roh[idx])) else None,
            "gruende": gruende,
        })
    endlich_beta = beta[np.isfinite(beta)]
    verteilung: dict[str, Any] = {"beta_negativ_anteil": float(beta_negativ.mean())}
    if endlich_beta.size:
        verteilung.update({
            "beta_min": float(endlich_beta.min()),
            "beta_p05": float(np.percentile(endlich_beta, 5)),
            "beta_median": float(np.median(endlich_beta)),
            "beta_p95": float(np.percentile(endlich_beta, 95)),
            "beta_max": float(endlich_beta.max()),
        })
    endlich_alpha = alpha[np.isfinite(alpha)]
    if endlich_alpha.size:
        verteilung.update({
            "alpha_min": float(endlich_alpha.min()),
            "alpha_median": float(np.median(endlich_alpha)),
            "alpha_max": float(endlich_alpha.max()),
        })
    endlich_yhat = yhat_roh[np.isfinite(yhat_roh)]
    if endlich_yhat.size:
        verteilung.update({
            "yhat_roh_min": float(endlich_yhat.min()),
            "yhat_roh_median": float(np.median(endlich_yhat)),
            "yhat_roh_max": float(endlich_yhat.max()),
        })
    return {
        "status": "nicht_kalibriert",
        "bestaetigung": False,
        "grund": "ungueltige_prognosen_entwicklung",
        "regel": "Protokoll V-1: Eine ungueltige Prognose (nicht endliche Koeffizienten, beta < 0, alpha <= 0 oder yhat_t <= 0) macht die Studie nicht kalibriert; keine Ersetzung, keine Auswahl gueltiger Teilstichproben, keine verkuerzten Fenster.",
        "stichprobe": {
            "entwicklung_zeilen": len(daten.ts),
            "prognosekandidaten": int(t_arr.size),
            "warmup_zeilen": V1_WARMUP_ZEILEN,
            "warmup_renditen": V1_WARMUP_ZEILEN - 1,
            "warmup_hinweis": "602 Zeilen bis zur ersten Prognosekerze; davor liegen 601 abgeschlossene Renditen (Protokoll-Warmup).",
            "erste_prognose_ts": daten.ts[int(t_arr[0])] if t_arr.size else None,
            "letzte_prognose_ts": daten.ts[int(t_arr[-1])] if t_arr.size else None,
        },
        "ungueltige_prognosen": {
            "anzahl": int(ungueltig.sum()),
            "anteil": float(ungueltig.mean()) if t_arr.size else None,
            "gueltige": int((~ungueltig).sum()),
            "gruende_nicht_disjunkt": {
                "nicht_endlich": int(nicht_endlich.sum()),
                "beta_negativ": int(beta_negativ.sum()),
                "alpha_nicht_positiv": int(alpha_nicht_positiv.sum()),
                "yhat_nicht_positiv": int(yhat_nicht_positiv.sum()),
            },
            "erste_ungueltige_ts": daten.ts[int(t_arr[idx_bad[0]])] if idx_bad.size else None,
            "letzte_ungueltige_ts": daten.ts[int(t_arr[idx_bad[-1]])] if idx_bad.size else None,
            "beispiele": beispiele,
        },
        "koeffizienten": verteilung,
        "kriterien": None,
        "bins_eingefroren": {
            "status": "nicht_eingefroren",
            "grund": "ungueltige_prognosen_entwicklung",
        },
        "quintile": [],
        "jahre": [],
        "entwicklungsbefund": "nicht_kalibriert",
        "hinweis": "Nur O-post-Entwicklung bis 2021-12-31; wegen ungueltiger Prognosen nach Protokoll nicht kalibriert. Kriterien, Bins und versiegeltes Fenster bleiben unberuehrt.",
    }


def _ungueltige_v2_bericht(
    daten: Entwicklungsdaten,
    t_kandidaten: np.ndarray,
    bad_windows: np.ndarray,
    *,
    ungueltige_sigma_s: int,
    ungueltige_sigma_t: int,
) -> dict[str, Any]:
    """Berichtet V-2 nach Protokoll als nicht kalibriert, wenn Fenster ungueltig sind."""
    t_arr = np.asarray(t_kandidaten, dtype=int)
    bad = np.asarray(bad_windows, dtype=np.int64) > 0
    erste_bad = t_arr[bad][0] if bool(bad.any()) else None
    letzte_bad = t_arr[bad][-1] if bool(bad.any()) else None
    return {
        "status": "nicht_kalibriert",
        "bestaetigung": False,
        "grund": "ungueltige_prognosen_entwicklung",
        "regel": "Protokoll V-2: sigma_hat_t oder sigma_hat_s im 600er-Fenster ungueltig, nicht endlich oder <= 0 macht die Prognose ungueltig; keine Ersetzung, keine Auswahl gueltiger Teilstichproben, keine verkuerzten Fenster.",
        "stichprobe": {
            "entwicklung_zeilen": len(daten.ts),
            "prognosekandidaten": int(t_arr.size),
            "warmup_zeilen": V2_WARMUP_ZEILEN,
            "warmup_renditen": V2_WARMUP_ZEILEN - 1,
            "warmup_hinweis": "1202 Zeilen bis zur ersten V2-Kandidatenkerze (1201 abgeschlossene Renditen): 601 Renditen fuer die Breite plus 600 gueltige sigma_hat_s im 600er-Fenster.",
            "erste_kandidat_ts": daten.ts[int(t_arr[0])] if t_arr.size else None,
            "letzte_kandidat_ts": daten.ts[int(t_arr[-1])] if t_arr.size else None,
        },
        "ungueltige_prognosen": {
            "anzahl": int(bad.sum()),
            "anteil": float(bad.mean()) if t_arr.size else None,
            "ungueltige_sigma_s_fenster": int(ungueltige_sigma_s),
            "ungueltige_sigma_t_kandidaten": int(ungueltige_sigma_t),
            "gueltige_fenster_sigma_s_und_sigma_t": int((~bad).sum()),
            "grund": "mindestens eine der 600 Fensterkerzen hat ein ungueltiges sigma_hat_s oder sigma_hat_t ist ungueltig (ueberlappend)",
            "erste_ungueltige_ts": daten.ts[int(erste_bad)] if erste_bad is not None else None,
            "letzte_ungueltige_ts": daten.ts[int(letzte_bad)] if letzte_bad is not None else None,
        },
        "bins_eingefroren": {
            "status": "nicht_eingefroren",
            "grund": "ungueltige_prognosen_entwicklung",
            "zellen": {},
        },
        "zellen": [],
        "zellen_nicht_ausgewertet": 12,
        "verhaeltnisse": [],
        "entwicklungsbefund": {
            "erfuellte_zellen": None,
            "nicht_erfuellte_zellen": None,
            "zellen_ausgewertet": 0,
            "zellen_nicht_ausgewertet": 12,
            "alle_12_zellen_erfuellt": False,
            "bestaetigung": False,
            "status": "nicht_kalibriert",
            "hinweis": "Nur Entwicklung bis 2021-12-31; wegen ungueltiger Prognosen nach Protokoll nicht kalibriert. Keine Zelle ausgewaehlt, keine Bins eingefroren, versiegeltes Fenster nicht gelesen.",
        },
        "hinweis": "Nur O-post-Entwicklung bis 2021-12-31; wegen ungueltiger Prognosen nach Protokoll nicht kalibriert. Versiegeltes Fenster 2022-2023 bleibt ungeoeffnet.",
    }


def _zellname(k: float, ereignis: str, richtung: str) -> str:
    ereignis_key = "touch" if ereignis == "Touch" else "close_beyond"
    return f"k={k:g}_{ereignis_key}_{richtung}"


def v2_auswerten(
    daten: Entwicklungsdaten,
    modell: dict[str, Any],
    *,
    valid_t_idx: np.ndarray,
) -> dict[str, Any]:
    """V-2-Auswertung aller 12 Zellen auf dem Entwicklungsfenster."""
    close = daten.close
    high = daten.high
    low = daten.low
    returns = modell["returns"]
    sigma_row = modell["sigma_by_row"]
    n = len(close)
    t_arr = np.asarray(valid_t_idx, dtype=int)
    if t_arr.size == 0:
        raise ValueError("V-2: keine gueltigen Prognosekerzen")
    log_high = np.full(n, np.nan, dtype=float)
    log_low = np.full(n, np.nan, dtype=float)
    log_high[1:] = np.log(high[1:] / close[:-1])
    log_low[1:] = np.log(low[1:] / close[:-1])
    jahre_alle = sorted({int(ts[:4]) for ts in daten.ts})
    jahre_t = np.array([int(daten.ts[int(i)][:4]) for i in t_arr], dtype=int)

    zellen: list[dict[str, Any]] = []
    bins_eingefroren: dict[str, Any] = {}
    roh: dict[tuple[float, str], dict[str, np.ndarray]] = {}
    for k in LEVELS:
        level_roh = v2_zellreihen(log_high, log_low, returns, sigma_row, t_arr, k)
        for key, ereignis_name, richtung in ZELLEN_DEF:
            roh[(k, key)] = level_roh[key]
            p_model = np.asarray(level_roh[key]["p_model"], dtype=float)
            p_base = np.asarray(level_roh[key]["p_base"], dtype=float)
            ereignis = np.asarray(level_roh[key]["ereignis"], dtype=float)
            zname = _zellname(k, ereignis_name, richtung)
            kenn = _zell_kennzahlen(p_model, p_base, ereignis)
            grenzen = _quantil_grenzen(p_model)
            klassen_idx = _klassen_masken(p_model, grenzen)
            klassen: list[dict[str, Any]] = []
            alle_klassen_mindest = True
            alle_klassen_kalibriert = True
            for b in range(5):
                maske = klassen_idx == b
                n_b = int(maske.sum())
                mittel_p = float(p_model[maske].mean()) if n_b else None
                rate = float(ereignis[maske].mean()) if n_b else None
                abweichung_pp = (
                    (mittel_p - rate) * 100.0 if n_b and mittel_p is not None and rate is not None else None
                )
                mindest_ok = bool(n_b >= MINDESTFAELLE)
                if not mindest_ok:
                    alle_klassen_mindest = False
                klassen_ok = bool(
                    mindest_ok and abweichung_pp is not None and abs(abweichung_pp) <= 5.0 + 1e-12
                )
                if not klassen_ok:
                    alle_klassen_kalibriert = False
                klassen.append({
                    "klasse": b + 1,
                    "von_exklusiv": None if b == 0 else grenzen[b - 1],
                    "bis_inklusive": None if b == 4 else grenzen[b],
                    "faelle": n_b,
                    "mittel_p_model": mittel_p,
                    "ereignisrate": rate,
                    "abweichung_pp": abweichung_pp,
                    "mindestfaelle": MINDESTFAELLE,
                    "mindestfaelle_ok": mindest_ok,
                    "klasse_kalibriert": klassen_ok,
                })
            fit = logistische_regression(p_model, ereignis)
            steigung_ok = bool(
                fit["konvergiert"] and fit["steigung"] is not None
                and 0.8 <= float(fit["steigung"]) <= 1.2
            )
            brier_ok = bool(
                kenn["brier_basis"] is not None and kenn["brier_basis"] > 0.0
                and kenn["brier_skill"] is not None and kenn["brier_skill"] > 0.0
            )
            stichprobe_ok = bool(
                kenn["faelle"] >= MINDESTZEILEN_VERSIEGELT
                and kenn["ereignisse"] >= MINDESTFAELLE
                and kenn["nicht_ereignisse"] >= MINDESTFAELLE
            )
            kriterien = {
                "brier_skill": {
                    "brier_modell": kenn["brier_modell"],
                    "brier_basis": kenn["brier_basis"],
                    "skill": kenn["brier_skill"],
                    "basis_brier_positiv": bool(kenn["brier_basis"] is not None and kenn["brier_basis"] > 0.0),
                    "erfuellt": brier_ok,
                },
                "kalibrierungsklassen": {
                    "alle_klassen_mindestfaelle": bool(alle_klassen_mindest),
                    "alle_klassen_kalibriert": bool(alle_klassen_kalibriert),
                    "erfuellt": bool(alle_klassen_mindest and alle_klassen_kalibriert),
                },
                "kalibrierungssteigung": {
                    "konvergiert": bool(fit["konvergiert"]),
                    "grund": fit["grund"],
                    "iterationen": fit["iterationen"],
                    "intercept": fit["intercept"],
                    "steigung": fit["steigung"],
                    "log_likelihood": fit["log_likelihood"],
                    "grenzen": [0.8, 1.2],
                    "erfuellt": steigung_ok,
                },
                "mindeststichprobe": {
                    "faelle": kenn["faelle"],
                    "mindestzeilen": MINDESTZEILEN_VERSIEGELT,
                    "ereignisse": kenn["ereignisse"],
                    "nicht_ereignisse": kenn["nicht_ereignisse"],
                    "mindestfaelle_je_ereignisklasse": MINDESTFAELLE,
                    "erfuellt": stichprobe_ok,
                },
            }
            zell_erfuellt = all(bool(v["erfuellt"]) for v in kriterien.values())

            # Jahresbericht je Zelle (Entwicklung; alle Jahre mit 0-Zeilen).
            jahre_zelle: list[dict[str, Any]] = []
            for jahr in jahre_alle:
                maske = jahre_t == jahr
                n_j = int(maske.sum())
                eintrag_j: dict[str, Any] = {"jahr": int(jahr), "faelle": n_j}
                if n_j:
                    kj = _zell_kennzahlen(p_model[maske], p_base[maske], ereignis[maske])
                    eintrag_j.update({
                        "mittel_p_model": float(p_model[maske].mean()),
                        "mittel_p_base": float(p_base[maske].mean()),
                        "ereignisrate": float(ereignis[maske].mean()),
                        "brier_modell": kj["brier_modell"],
                        "brier_basis": kj["brier_basis"],
                        "brier_skill": kj["brier_skill"],
                    })
                else:
                    eintrag_j.update({
                        "mittel_p_model": None, "mittel_p_base": None, "ereignisrate": None,
                        "brier_modell": None, "brier_basis": None, "brier_skill": None,
                    })
                jahre_zelle.append(eintrag_j)

            bins_eingefroren[zname] = {
                "status": "eingefroren_aus_entwicklung",
                "grenzen": grenzen,
                "regel": "Klasse 1 <= q20; Klasse 2 (q20,q40]; Klasse 3 (q40,q60]; Klasse 4 (q60,q80]; Klasse 5 > q80",
            }
            zellen.append({
                "zelle": zname,
                "level": float(k),
                "richtung": richtung,
                "ereignis": ereignis_name,
                "faelle": kenn["faelle"],
                "ereignisse": kenn["ereignisse"],
                "nicht_ereignisse": kenn["nicht_ereignisse"],
                "mittel_p_model": float(p_model.mean()),
                "mittel_p_base": float(p_base.mean()),
                "ereignisrate": float(ereignis.mean()),
                "brier_modell": kenn["brier_modell"],
                "brier_basis": kenn["brier_basis"],
                "brier_skill": kenn["brier_skill"],
                "klassen": klassen,
                "kalibrierungssteigung": fit,
                "kriterien": kriterien,
                "entwicklungsbefund": "kriterien_erfuellt" if zell_erfuellt else "kriterien_nicht_erfuellt",
                "jahre": jahre_zelle,
            })

    verhaeltnisse: list[dict[str, Any]] = []
    for k in LEVELS:
        for richtung in ("oben", "unten"):
            t_key = f"touch_{richtung}"
            c_key = f"close_beyond_{richtung}"
            t_roh = roh[(k, t_key)]
            c_roh = roh[(k, c_key)]

            def verh(a: float, b: float) -> float | None:
                return float(a / b) if b > 0.0 else None

            beob_t = float(np.asarray(t_roh["ereignis"], dtype=float).mean())
            beob_c = float(np.asarray(c_roh["ereignis"], dtype=float).mean())
            mod_t = float(np.asarray(t_roh["p_model"], dtype=float).mean())
            mod_c = float(np.asarray(c_roh["p_model"], dtype=float).mean())
            bas_t = float(np.asarray(t_roh["p_base"], dtype=float).mean())
            bas_c = float(np.asarray(c_roh["p_base"], dtype=float).mean())
            verhaeltnisse.append({
                "level": float(k),
                "richtung": richtung,
                "beobachtet_touch": beob_t,
                "beobachtet_close_beyond": beob_c,
                "verhaeltnis_beobachtet": verh(beob_t, beob_c),
                "modell_mittel_touch": mod_t,
                "modell_mittel_close_beyond": mod_c,
                "verhaeltnis_modell": verh(mod_t, mod_c),
                "basis_mittel_touch": bas_t,
                "basis_mittel_close_beyond": bas_c,
                "verhaeltnis_basis": verh(bas_t, bas_c),
            })

    erfuellte = sum(1 for z in zellen if z["entwicklungsbefund"] == "kriterien_erfuellt")
    return {
        "status": "entwicklung_ausgewertet",
        "bestaetigung": False,
        "stichprobe": {
            "entwicklung_zeilen": len(daten.ts),
            "valid_t_idx": int(t_arr.size),
            "warmup_zeilen": V2_WARMUP_ZEILEN,
            "warmup_renditen": V2_WARMUP_ZEILEN - 1,
            "warmup_hinweis": "1202 Zeilen bis zur ersten V2-Kandidatenkerze (1201 abgeschlossene Renditen): 601 Renditen fuer die Breite plus 600 gueltige sigma_hat_s im 600er-Fenster.",
            "erste_prognose_ts": daten.ts[int(t_arr[0])],
            "letzte_prognose_ts": daten.ts[int(t_arr[-1])],
            "zellen": len(zellen),
        },
        "bins_eingefroren": {
            "status": "eingefroren_aus_entwicklung",
            "methode": "Je Zelle 20/40/60/80-Prozent-Quantile der Entwicklungs-p_model-Verteilung, lineare Interpolation; Zuordnung Klasse 1 <= q20, ..., Klasse 5 > q80; Gleichstaende verbleiben in derselben Klasse.",
            "zellen": bins_eingefroren,
        },
        "zellen": zellen,
        "verhaeltnisse": verhaeltnisse,
        "entwicklungsbefund": {
            "erfuellte_zellen": erfuellte,
            "nicht_erfuellte_zellen": len(zellen) - erfuellte,
            "alle_12_zellen_erfuellt": bool(erfuellte == len(zellen)),
            "bestaetigung": False,
            "hinweis": "Nur Entwicklung bis 2021-12-31; keine Bestaetigung; versiegeltes Fenster 2022-2023 nicht gelesen.",
        },
    }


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


def _fmt_wert(wert: Any, *, prozent: bool = False, stellen: int = 4) -> str:
    if wert is None:
        return "–"
    if isinstance(wert, bool):
        return "ja" if wert else "nein"
    if isinstance(wert, int):
        return f"{wert:,}".replace(",", ".")
    if isinstance(wert, float):
        if prozent:
            return f"{wert * 100.0:.{stellen}f} %"
        return f"{wert:.{stellen}f}"
    return str(wert)


def _fmt_pp(wert: Any) -> str:
    if wert is None:
        return "–"
    return f"{wert:+.3f} pp"


def _md_bericht(bericht: dict[str, Any]) -> str:
    z = bericht["zusammenfassung"]
    bindung = bericht["bindung"]
    v1 = bericht["v1"]
    v2 = bericht["v2"]
    zeilen: list[str] = []
    zeilen.append("# V-1/V-2 Kalibrierung: Entwicklung bis 2021-12-31")
    zeilen.append("")
    zeilen.append(f"**Stand:** {bericht['stand']}")
    zeilen.append("")
    zeilen.append(
        "**Status:** Nur O-post-Entwicklung bis 31.12.2021 ausgewertet. Das "
        "versiegelte Kalibrierungsfenster 2022–2023 (3.506 Zeilen) wurde nicht "
        "geparst und nicht ausgewertet; O-pre wurde nur als Rohtext übersprungen. "
        "**Paper only:** `order_freigabe = false`; keine Order, kein Broker, keine "
        "Datenbankverbindung, kein `experiment --registrieren`, kein "
        "`pruefe_holdout`. Die Ergebnisse sind **keine Bestätigung**."
    )
    zeilen.append("")
    zeilen.append(
        f"- **Ergebnisdatei:** `{BERICHT_JSON}` (dieser Bericht; Hash im Sidecar "
        f"`{BERICHT_SHA}`)"
    )
    zeilen.append(
        f"- **Werkzeug:** `scripts/v_kalibrierung.py`, SHA-256 "
        f"`{bindung['werkzeug']['sha256']}`"
    )
    zeilen.append("")
    zeilen.append("## Bindung und Fenster")
    zeilen.append("")
    zeilen.append("| Bindung | SHA-256 |")
    zeilen.append("| --- | --- |")
    for name, schluessel in (
        ("Protokoll V-1", "protokoll_v1"),
        ("Protokoll V-2", "protokoll_v2"),
        ("A-Fenster-Manifest", "a_fenster_manifest"),
        ("Datenversionsprofil", "profil"),
        ("Umrechnungsmanifest", "manifest"),
        ("Qualitätsbericht", "qualitaet"),
        ("`config.toml`", "config"),
    ):
        e = bindung[schluessel]
        zeilen.append(f"| {name} (`{e['pfad']}`) | `{e['sha256']}` |")
    gld = bindung["gld"]
    zeilen.append(f"| GLD-Datei (`{gld['pfad']}`) | `{gld['ziel_sha256']}` |")
    zeilen.append("")
    zeilen.append("| Fenster | Zeilen | Status |")
    zeilen.append("| --- | ---: | --- |")
    zeilen.append(f"| O-post-Entwicklung < 2022-01-01 | {gld['dev_zeilen_geparst']} | geparst und ausgewertet |")
    zeilen.append(f"| O-pre | {gld['o_pre_roh_uebersprungen']} | nur Rohtext übersprungen, nicht ausgewertet |")
    zeilen.append(f"| Versiegeltes Kalibrierungsfenster 2022–2023 | {gld['versiegelt_zeilen_laut_protokoll']} | **versiegelt, nicht geparst** |")
    zeilen.append(f"| A-Fenster 2024–2026 | 5.368 | versiegelt, nicht berührt |")
    zeilen.append("")
    zeilen.append(
        f"Dev-Fingerabdruck (SHA-256 über die kanonischen geparsten Entwicklungszeilen): "
        f"`{gld['dev_zeilen_sha256']}`; erste Zeile `{gld['erste_dev_ts']}`, letzte Zeile "
        f"`{gld['letzte_dev_ts']}`. Die volle GLD-Datei-SHA-256 wurde als Bindung "
        "geprüft; Zeilen ab 2022-01-01 wurden nicht geparst."
    )
    zeilen.append("")
    zeilen.append("### Selbstprüfung der Referenzvektoren")
    zeilen.append("")
    ref = bericht["selbstpruefung"]["referenzvektoren"]
    zeilen.append(
        f"Alle gebundenen synthetischen Referenzvektoren (OLS-600, Medianfaktoren, "
        f"`p_clip`/Logit, V-2-Touch-Vektor, V-2-Steigungsvektor): "
        f"**{'bestanden' if ref['ok'] else 'nicht bestanden'}** ({len(ref['vektoren'])} Einzelprüfungen)."
    )
    zeilen.append("")
    zeilen.append("## V-1: Volatilitäts-Clustering und erwartete Reichweite")
    zeilen.append("")
    if v1.get("status") != "entwicklung_ausgewertet":
        s = v1["stichprobe"]
        u = v1["ungueltige_prognosen"]
        k = v1["koeffizienten"]
        zeilen.append(
            f"**Status:** `{v1['status']}` – {v1.get('hinweis', '')}  "
            f"**Grund:** {v1.get('regel', '')}"
        )
        zeilen.append("")
        zeilen.append(
            f"Prognosekandidaten: {s['prognosekandidaten']} ({s['erste_prognose_ts']} bis "
            f"{s['letzte_prognose_ts']}); Warmup: {s['warmup_zeilen']} Zeilen "
            f"({s.get('warmup_renditen', s['warmup_zeilen'] - 1)} abgeschlossene Renditen); "
            f"ungueltig: **{u['anzahl']}** ({_fmt_wert(u['anteil'], prozent=True, stellen=2)}), "
            f"gueltig: {u['gueltige']}."
        )
        zeilen.append("")
        zeilen.append("| Ungueltigkeitsgrund | Anzahl |")
        zeilen.append("| --- | ---: |")
        for name, wert in u["gruende_nicht_disjunkt"].items():
            zeilen.append(f"| {name} | {wert} |")
        zeilen.append("")
        zeilen.append(
            "Die Gruende sind nicht disjunkt; massgeblich ist die Vereinigung "
            f"({u['anzahl']} ungueltige Prognosen). Erste ungueltige Zeile: "
            f"`{u['erste_ungueltige_ts']}`, letzte: `{u['letzte_ungueltige_ts']}`."
        )
        zeilen.append("")
        if k:
            zeilen.append("| Koeffizient | Wert |")
            zeilen.append("| --- | ---: |")
            for name in ("alpha_min", "alpha_median", "alpha_max", "beta_min", "beta_p05", "beta_median", "beta_p95", "beta_max", "beta_negativ_anteil", "yhat_roh_min", "yhat_roh_median", "yhat_roh_max"):
                if name in k:
                    zeilen.append(f"| {name} | {_fmt_wert(k[name], prozent=(name == 'beta_negativ_anteil'), stellen=(2 if name == 'beta_negativ_anteil' else 10))} |")
            zeilen.append("")
        zeilen.append("Erste ungueltige Beispiele:")
        zeilen.append("")
        zeilen.append("| ts | alpha | beta | r_vorher | yhat_roh | Gruende |")
        zeilen.append("| --- | ---: | ---: | ---: | ---: | --- |")
        for b in u["beispiele"]:
            zeilen.append(
                f"| {b['ts']} | {_fmt_wert(b['alpha'], stellen=10)} | {_fmt_wert(b['beta'], stellen=10)} "
                f"| {_fmt_wert(b['r_vorher'], stellen=8)} | {_fmt_wert(b['yhat_roh'], stellen=10)} "
                f"| {', '.join(b['gruende'])} |"
            )
        zeilen.append("")
        zeilen.append(
            "Kriterien, Quintile und Jahresbericht werden nicht berechnet, weil die "
            "Prognosen nach Protokoll ungueltig sind; es wird keine gueltige Teilmenge "
            "ausgewaehlt und kein Fenster verkuerzt. Bins: "
            f"`{v1['bins_eingefroren']['status']}`."
        )

    else:
        s = v1["stichprobe"]
        d = v1["verteilung"]
        k = v1["kriterien"]
        zeilen.append(
            f"**Entwicklungsbefund:** `{v1['entwicklungsbefund']}` (keine Bestätigung; "
            f"versiegeltes Fenster ungeöffnet). Prognosen: {s['prognosen']} "
            f"({s['erste_prognose_ts']} bis {s['letzte_prognose_ts']}); Warmup: "
            f"{s['warmup_zeilen']} Zeilen; Ereignisse `E=1`: {s['ereignisse']}, "
            f"`E=0`: {s['nicht_ereignisse']}."
        )
        zeilen.append("")
        zeilen.append("| Kriterium (Entwicklung) | Wert | Schwelle | Erfüllt |")
        zeilen.append("| --- | ---: | --- | --- |")
        bs = k["brier_skill"]
        zeilen.append(
            f"| Brier-Skill (Median-Ereignis) | {_fmt_wert(bs['skill'], stellen=6)} "
            f"(Modell {_fmt_wert(bs['brier_modell'], stellen=6)}, Basis {_fmt_wert(bs['brier_basis'], stellen=6)}) "
            f"| > 0, Basis-Brier > 0 | {_fmt_wert(bs['erfuellt'])} |"
        )
        for name, iv in (("50-%-Intervall", k["intervall_50"]), ("80-%-Intervall", k["intervall_80"])):
            zeilen.append(
                f"| {name} Abdeckung | {_fmt_wert(iv['abdeckung'], prozent=True, stellen=3)} "
                f"({_fmt_pp(iv['abweichung_pp'])}; innen {iv['innen']}, außen {iv['aussen']}) "
                f"| ±5 pp, je Klasse ≥100 | {_fmt_wert(iv['erfuellt'])} |"
            )
        rk = k["rangkorrelation"]
        zeilen.append(
            f"| Spearman(`ŷ_t`, `y_t`) | {_fmt_wert(rk['spearman'], stellen=6)} "
            f"| > 0 | {_fmt_wert(rk['erfuellt'])} |"
        )
        zeilen.append("")
        zeilen.append("| Verteilung | Wert |")
        zeilen.append("| --- | ---: |")
        zeilen.append(f"| Mittel `ŷ_t` | {_fmt_wert(d['yhat_mittel'], stellen=10)} |")
        zeilen.append(f"| Median `ŷ_t` | {_fmt_wert(d['yhat_median'], stellen=10)} |")
        zeilen.append(f"| RMSE(`ŷ_t`, `y_t`) | {_fmt_wert(d['rmse_yhat_y'], stellen=10)} |")
        zeilen.append(f"| Mittel `y_t` | {_fmt_wert(d['y_mittel'], stellen=10)} |")
        zeilen.append(f"| Median `y_t` | {_fmt_wert(d['y_median'], stellen=10)} |")
        zeilen.append(f"| Mittel `σ̂_t` | {_fmt_wert(d['sigma_mittel'], stellen=10)} |")
        zeilen.append(f"| Median `σ̂_t` | {_fmt_wert(d['sigma_median'], stellen=10)} |")
        zeilen.append("")
        zeilen.append("### Eingefrorene Prognosebreiten-Quintile")
        zeilen.append("")
        zeilen.append(f"Methode: {v1['bins_eingefroren']['methode']}.")
        zeilen.append("")
        zeilen.append("| Grenzen q20/q40/q60/q80 |")
        zeilen.append("| --- |")
        zeilen.append("| " + ", ".join(f"`{g:.12g}`" for g in v1["bins_eingefroren"]["grenzen"]) + " |")
        zeilen.append("")
        zeilen.append("| Klasse | Grenze | Fälle | σ̂ Mittel | ŷ Mittel | y Mittel | Abdeckung 50 | Abdeckung 80 |")
        zeilen.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for q in v1["quintile"]:
            grenze = (
                "≤ " + f"{q['bis_inklusive']:.12g}" if q["klasse"] == 1 else
                "> " + f"{q['von_exklusiv']:.12g}" if q["klasse"] == 5 else
                f"({q['von_exklusiv']:.12g}, {q['bis_inklusive']:.12g}]"
            )
            zeilen.append(
                f"| {q['klasse']} | {grenze} | {q['faelle']} | {_fmt_wert(q['sigma_mittel'], stellen=10)} "
                f"| {_fmt_wert(q['yhat_mittel'], stellen=10)} | {_fmt_wert(q['y_mittel'], stellen=10)} "
                f"| {_fmt_wert(q['abdeckung_50'], prozent=True, stellen=3)} "
                f"| {_fmt_wert(q['abdeckung_80'], prozent=True, stellen=3)} |"
            )
        zeilen.append("")
        zeilen.append("### V-1 nach Jahr (Entwicklung)")
        zeilen.append("")
        zeilen.append("| Jahr | Fälle | σ̂ Mittel | ŷ Mittel | y Mittel | RMSE | Brier-Skill | Abdeckung 50 | Abdeckung 80 | Spearman |")
        zeilen.append("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for j in v1["jahre"]:
            zeilen.append(
                f"| {j['jahr']} | {j['faelle']} | {_fmt_wert(j['sigma_mittel'], stellen=10)} "
                f"| {_fmt_wert(j['yhat_mittel'], stellen=10)} | {_fmt_wert(j['y_mittel'], stellen=10)} "
                f"| {_fmt_wert(j['rmse_yhat_y'], stellen=10)} | {_fmt_wert(j['brier_skill'], stellen=6)} "
                f"| {_fmt_wert(j['abdeckung_50'], prozent=True, stellen=3)} "
                f"| {_fmt_wert(j['abdeckung_80'], prozent=True, stellen=3)} "
                f"| {_fmt_wert(j['spearman'], stellen=6)} |"
            )
    zeilen.append("")
    zeilen.append("## V-2: Touch versus Close beyond")
    zeilen.append("")
    if v2.get("status") != "entwicklung_ausgewertet":
        s = v2["stichprobe"]
        u = v2["ungueltige_prognosen"]
        zeilen.append(
            f"**Status:** `{v2['status']}` – {v2.get('hinweis', '')}  "
            f"**Grund:** {v2.get('regel', '')}"
        )
        zeilen.append("")
        zeilen.append(
            f"Prognosekandidaten: {s['prognosekandidaten']} ({s['erste_kandidat_ts']} bis "
            f"{s['letzte_kandidat_ts']}); Warmup: {s['warmup_zeilen']} Zeilen "
            f"({s.get('warmup_renditen', s['warmup_zeilen'] - 1)} abgeschlossene Renditen); "
            f"ungueltige Fenster: **{u['anzahl']}** "
            f"({_fmt_wert(u['anteil'], prozent=True, stellen=2)}); davon ungueltiges "
            f"sigma_hat_s im 600er-Fenster: {u['ungueltige_sigma_s_fenster']}, "
            f"ungueltiges sigma_hat_t: {u['ungueltige_sigma_t_kandidaten']} (ueberlappend); "
            f"Kandidatenfenster mit gueltigem sigma_hat_s und sigma_hat_t: "
            f"{u['gueltige_fenster_sigma_s_und_sigma_t']}."
        )
        zeilen.append("")
        zeilen.append(
            f"Erste ungueltige Zeile: `{u['erste_ungueltige_ts']}`, letzte: "
            f"`{u['letzte_ungueltige_ts']}`. Keine der 12 Zellen wird ausgewertet; "
            "keine gueltige Teilmenge ausgewaehlt; Bins: "
            f"`{v2['bins_eingefroren']['status']}`. Der Grund ist das eingefrorene "
            "sigma-Modell aus V-1, nicht eine Zellauswahl."
        )
    else:
        sb = v2["stichprobe"]
        eb = v2["entwicklungsbefund"]
        zeilen.append(
            f"**Entwicklungsbefund:** {eb['erfuellte_zellen']} von {len(v2['zellen'])} Zellen "
            f"erfüllen die Kriterien auf Entwicklung; `alle_12_zellen_erfuellt = "
            f"{_fmt_wert(eb['alle_12_zellen_erfuellt'])}` (keine Bestätigung; versiegeltes "
            f"Fenster ungeöffnet). Prognosen: {sb['valid_t_idx']} "
            f"({sb['erste_prognose_ts']} bis {sb['letzte_prognose_ts']}); Warmup: "
            f"{sb['warmup_zeilen']} Zeilen."
        )
        zeilen.append("")
        zeilen.append("### Zellenübersicht")
        zeilen.append("")
        zeilen.append("| Zelle | Level | Richtung | Ereignis | Fälle | E=1 | E=0 | Brier modell | Brier Basis | Skill | Steigung b | konv. | Klassen | Befund |")
        zeilen.append("| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |")
        for zelle in v2["zellen"]:
            st = zelle["kalibrierungssteigung"]
            kr = zelle["kriterien"]
            zeilen.append(
                f"| `{zelle['zelle']}` | {zelle['level']:g} | {zelle['richtung']} | {zelle['ereignis']} "
                f"| {zelle['faelle']} | {zelle['ereignisse']} | {zelle['nicht_ereignisse']} "
                f"| {_fmt_wert(zelle['brier_modell'], stellen=6)} | {_fmt_wert(zelle['brier_basis'], stellen=6)} "
                f"| {_fmt_wert(zelle['brier_skill'], stellen=6)} | {_fmt_wert(st['steigung'], stellen=6)} "
                f"| {_fmt_wert(st['konvergiert'])} "
                f"| {_fmt_wert(kr['kalibrierungsklassen']['erfuellt'])} "
                f"| `{zelle['entwicklungsbefund']}` |"
            )
        zeilen.append("")
        zeilen.append("### Eingefrorene Wahrscheinlichkeitsklassen und Kalibrierung je Zelle")
        zeilen.append("")
        zeilen.append(f"Methode: {v2['bins_eingefroren']['methode']}")
        zeilen.append("")
        for zelle in v2["zellen"]:
            zeilen.append(f"#### `{zelle['zelle']}`")
            zeilen.append("")
            zeilen.append("| Klasse | Grenze | Fälle | Mittel p_model | Ereignisrate | Abweichung | ≥100 Fälle | Klasse kalibriert |")
            zeilen.append("| ---: | --- | ---: | ---: | ---: | ---: | --- | --- |")
            for kl in zelle["klassen"]:
                grenze = (
                    "≤ " + f"{kl['bis_inklusive']:.12g}" if kl["klasse"] == 1 else
                    "> " + f"{kl['von_exklusiv']:.12g}" if kl["klasse"] == 5 else
                    f"({kl['von_exklusiv']:.12g}, {kl['bis_inklusive']:.12g}]"
                )
                zeilen.append(
                    f"| {kl['klasse']} | {grenze} | {kl['faelle']} "
                    f"| {_fmt_wert(kl['mittel_p_model'], stellen=6)} "
                    f"| {_fmt_wert(kl['ereignisrate'], stellen=6)} "
                    f"| {_fmt_pp(kl['abweichung_pp'])} | {_fmt_wert(kl['mindestfaelle_ok'])} "
                    f"| {_fmt_wert(kl['klasse_kalibriert'])} |"
                )
            zeilen.append("")
        zeilen.append("### V-2 nach Zelle und Jahr (Entwicklung)")
        zeilen.append("")
        zeilen.append("| Zelle | Jahr | Fälle | Mittel p_model | Mittel p_base | Ereignisrate | Brier modell | Brier Basis | Brier-Skill |")
        zeilen.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for zelle in v2["zellen"]:
            for j in zelle["jahre"]:
                zeilen.append(
                    f"| `{zelle['zelle']}` | {j['jahr']} | {j['faelle']} "
                    f"| {_fmt_wert(j['mittel_p_model'], stellen=6)} | {_fmt_wert(j['mittel_p_base'], stellen=6)} "
                    f"| {_fmt_wert(j['ereignisrate'], stellen=6)} | {_fmt_wert(j['brier_modell'], stellen=6)} "
                    f"| {_fmt_wert(j['brier_basis'], stellen=6)} | {_fmt_wert(j['brier_skill'], stellen=6)} |"
                )
        zeilen.append("")
        zeilen.append("### Verhältnis Touch / Close beyond (beschreibend, kein Kriterium)")
        zeilen.append("")
        zeilen.append("| Level | Richtung | beob. Touch | beob. Close | Verh. beob. | Modell Touch | Modell Close | Verh. Modell | Verh. Basis |")
        zeilen.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for v in v2["verhaeltnisse"]:
            zeilen.append(
                f"| {v['level']:g} | {v['richtung']} | {_fmt_wert(v['beobachtet_touch'], stellen=6)} "
                f"| {_fmt_wert(v['beobachtet_close_beyond'], stellen=6)} "
                f"| {_fmt_wert(v['verhaeltnis_beobachtet'], stellen=4)} "
                f"| {_fmt_wert(v['modell_mittel_touch'], stellen=6)} "
                f"| {_fmt_wert(v['modell_mittel_close_beyond'], stellen=6)} "
                f"| {_fmt_wert(v['verhaeltnis_modell'], stellen=4)} "
                f"| {_fmt_wert(v['verhaeltnis_basis'], stellen=4)} |"
            )
    zeilen.append("")
    zeilen.append("## Zusammenfassung und Grenzen")
    zeilen.append("")
    if z.get("v1_status") == "entwicklung_ausgewertet":
        v1_text = f"`{z['v1_entwicklungsbefund']}` (Brier-Skill {_fmt_wert(z['v1_brier_skill'], stellen=6)}, Spearman {_fmt_wert(z['v1_spearman'], stellen=6)})"
    else:
        v1_text = (
            f"`{z['v1_status']}` – {v1['ungueltige_prognosen']['anzahl']} von "
            f"{v1['stichprobe']['prognosekandidaten']} Prognosen ungueltig "
            "(keine Ersetzung, keine Auswahl, keine Bins)"
        )
    if z.get("v2_status") == "entwicklung_ausgewertet":
        v2_text = (
            f"{z['v2_erfuellte_zellen']} von {z['v2_zellen']} Zellen erfuellen "
            "die Kriterien auf Entwicklung."
        )
    else:
        v2_text = (
            f"`{z['v2_status']}` – {v2['ungueltige_prognosen']['anzahl']} von "
            f"{v2['stichprobe']['prognosekandidaten']} Kandidatenfenstern ungueltig "
            "(keine Zelle ausgewertet, keine Bins, versiegeltes Fenster unberuehrt)."
        )
    zeilen.append(f"- V-1: {v1_text}; V-2: {v2_text}")
    zeilen.append(
        f"- Versiegeltes Kalibrierungsfenster 2022–2023: **nicht geparst und nicht "
        f"ausgewertet** ({gld['versiegelt_zeilen_laut_protokoll']} Zeilen laut Protokoll); "
        "die volle Datei-SHA-256 wurde nur als Bindung geprüft. Wegen der ungueltigen "
        "Prognosen auf Entwicklung ist die Studie nach Protokoll nicht kalibriert; es "
        "wurden keine Bins eingefroren und keine Kriterien ausgewertet. Das versiegelte "
        "Fenster bleibt geschlossen."
    )
    zeilen.append(
        "- Keine Order, keine Strategie, keine PnL, kein `experiment --registrieren`, "
        "kein `pruefe_holdout`, keine Datenbankverbindung, keine Änderung an "
        "`config.toml` oder Bestandsdaten. GLD ist ein ETF, kein ES/NQ-Future; "
        "die Intervalle sind symmetrische Modellannahmen."
    )
    zeilen.append("")
    return "\n".join(zeilen)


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


def fuehre_entwicklung_aus(
    *, root: Path = ROOT, ausgabe: Path | None = None,
    fenster: str = "entwicklung", stand: str | None = None,
) -> dict[str, Any]:
    """Fuehrt V-1/V-2 nur auf dem Entwicklungsfenster aus und schreibt Berichte."""
    if fenster != "entwicklung":
        raise SystemExit(
            "Das versiegelte Kalibrierungsfenster 2022-2023 ist gesperrt; dieses "
            "Werkzeug rechnet ausschliesslich das Entwicklungsfenster bis 2021-12-31."
        )
    protokolle = pruefe_bindungen(root)
    gld_pfad, _version = pruefe_gld_manifest_bindung(root)
    referenz = pruefe_referenzvektoren(protokolle)
    daten = lade_gld_entwicklung(gld_pfad)
    modell = prognostiziere_sigma(daten.close)
    if modell["invalid_count"] > 0:
        v1 = _ungueltige_v1_bericht(daten, modell)
    else:
        v1 = v1_auswerten(
            modell["t_idx"], daten.ts, modell["returns"], modell["yhat"], modell["sigma"]
        )

    n = len(daten.close)
    t_kandidaten = np.arange(V2_WARMUP_ZEILEN, n, dtype=int)
    if t_kandidaten.size == 0:
        raise SystemExit("V-2: keine Prognosekerzen nach Warmup")
    sigma_row = modell["sigma_by_row"]
    gueltig_sigma = np.isfinite(sigma_row) & (sigma_row > 0.0)
    ungueltig_prefix = np.concatenate(([0], np.cumsum(~gueltig_sigma, dtype=np.int64)))
    bad_sigma_s = (
        ungueltig_prefix[t_kandidaten] - ungueltig_prefix[t_kandidaten - OLS_FENSTER]
    ) > 0
    bad_sigma_t = ~gueltig_sigma[t_kandidaten]
    bad_windows = bad_sigma_s | bad_sigma_t
    v2_invalid = int(bad_windows.sum())
    if v2_invalid > 0:
        v2 = _ungueltige_v2_bericht(
            daten, t_kandidaten, bad_windows,
            ungueltige_sigma_s=int(bad_sigma_s.sum()),
            ungueltige_sigma_t=int(bad_sigma_t.sum()),
        )
    else:
        v2 = v2_auswerten(daten, modell, valid_t_idx=t_kandidaten)
    v1_ausgewertet = v1.get("status") == "entwicklung_ausgewertet"
    v2_ausgewertet = v2.get("status") == "entwicklung_ausgewertet"
    gesamtstatus = (
        "entwicklung_ausgewertet_versiegeltes_fenster_zu"
        if v1_ausgewertet and v2_ausgewertet else
        "nicht_kalibriert_ungueltige_prognosen_entwicklung"
    )

    # Deterministischer Standardstand aus dem gebundenen Protokoll; ein
    # optionaler --stand ueberschreibt ihn nur bewusst. So bleibt ein erneuter
    # Lauf mit denselben Bindungen byte-identisch (bis auf bewusste Aenderungen).
    jetzt = stand or str(protokolle["protokoll_v1"].get("stand") or "2026-12-22")
    werkzeug = Path(__file__).resolve()
    werkzeug_sha = _sha256(werkzeug)
    ausgabe_pfad = (
        Path(ausgabe).expanduser()
        if ausgabe is not None and Path(ausgabe).is_absolute()
        else root / (ausgabe if ausgabe is not None else STANDARD_AUSGABE)
    )
    bericht = {
        "schema": SCHEMA,
        "stand": jetzt,
        "status": gesamtstatus,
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
            "werkzeug": {"pfad": "scripts/v_kalibrierung.py", "sha256": werkzeug_sha},
            "protokoll_v1": {
                "pfad": "artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json",
                "sha256": BINDUNGEN[0][2],
            },
            "protokoll_v2": {
                "pfad": "artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json",
                "sha256": BINDUNGEN[1][2],
            },
            "a_fenster_manifest": {
                "pfad": "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json",
                "sha256": BINDUNGEN[2][2],
            },
            "profil": {"pfad": "config/stufe1-utc.toml", "sha256": BINDUNGEN[3][2]},
            "manifest": {
                "pfad": "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
                "sha256": BINDUNGEN[4][2],
            },
            "qualitaet": {
                "pfad": "artifacts/stufe1-pruefung/qualitaet-A-utc.json",
                "sha256": BINDUNGEN[5][2],
            },
            "config": {"pfad": "config.toml", "sha256": BINDUNGEN[6][2]},
            "gld": {
                "pfad": GLD_REL,
                "ziel_sha256": GLD_SHA,
                "nicht_ts_sha256": GLD_NICHT_TS_SHA,
                "datei_sha256_geprueft": GLD_SHA,
                "zeilen": GLD_META["zeilen"],
                "dev_n": GLD_META["dev_n"],
                "segmente": GLD_META["segmente"],
                "dev_zeilen_geparst": len(daten.ts),
                "dev_zeilen_sha256": daten.dev_sha256,
                "dev_zeilen_sha256_methode": "SHA-256 ueber die kanonischen CSV-Zeilen (Spaltenreihenfolge des Manifests, '\\n') der geparsten O-post-Entwicklungszeilen",
                "dev_jahreszahlen": daten.jahreszahlen,
                "erste_dev_ts": daten.ts[0],
                "letzte_dev_ts": daten.ts[-1],
                "o_pre_roh_uebersprungen": daten.o_pre_roh_zeilen,
                "versiegelt_zeilen_laut_protokoll": ERWARTETE_VERSIEGELT_ZEILEN,
                "versiegelt_zeilen_geparst": 0,
                "a_fenster_zeilen_geparst": 0,
                "hinweis": "Volle Datei-SHA-256 als Bindung geprueft; Zeilen ab 2022-01-01 wurden nicht geparst. O-pre nur als Rohtext anhand des Zeitstempels uebersprungen, nie ausgewertet.",
            },
        },
        "fenster": {
            "entwicklung": {
                "auswahl": "O-post-Zeilen mit UTC-Zeitstempel >= 2014-11-24T00:00:00Z und < 2022-01-01T00:00:00Z",
                "zeilen": len(daten.ts),
                "mindestanforderung": MINDESTZEILEN_ENTWICKLUNG,
                "status": "geparst_und_ausgewertet",
            },
            "versiegeltes_kalibrierungsfenster": {
                "auswahl": "O-post-Zeilen 2022-01-01 bis < 2024-01-01",
                "zeilen_laut_protokoll": ERWARTETE_VERSIEGELT_ZEILEN,
                "geparst": False,
                "ausgewertet": False,
                "status": "versiegelt_nicht_geoeffnet",
            },
            "o_pre": {
                "zeilen_laut_protokoll": ERWARTETE_O_PRE_ZEILEN,
                "als_rohtext_uebersprungen": daten.o_pre_roh_zeilen,
                "ausgewertet": False,
                "status": "gesperrt_nicht_ausgewertet",
            },
            "a_fenster": {
                "status": "versiegelt_nicht_beruehrt",
                "ausgewertet": False,
            },
        },
        "modell": {
            "rendite": "r_t = ln(close_t / close_{t-1}) ueber aufeinanderfolgende verfuegbare H1-Kerzen",
            "zielgroesse": "y_t = r_t^2",
            "ols": "y_s = alpha + beta * r_{s-1}^2 + e_s mit Intercept ueber s=t-600..t-1 (600 Paare); yhat_t = alpha + beta*r_{t-1}^2; sigma_hat_t = sqrt(yhat_t)",
            "fenster": OLS_FENSTER,
            "warmup_v1_zeilen": V1_WARMUP_ZEILEN,
            "warmup_v2_zeilen": V2_WARMUP_ZEILEN,
            "ungueltig": "nicht endliche Koeffizienten, beta < 0, alpha <= 0 oder yhat_t <= 0; V-2 zusaetzlich sigma_hat_s im 600er-Fenster ungueltig",
            "ungueltige_prognosen_entwicklung_v1": int(modell["invalid_count"]),
            "ungueltige_prognosen_entwicklung_v2": v2_invalid,
            "ungueltige_v1_prognosen_anteil": (
                float(v1["ungueltige_prognosen"]["anteil"])
                if "ungueltige_prognosen" in v1 else 0.0
            ),
            "ungueltige_v2_prognosen_anteil": (
                float(v2["ungueltige_prognosen"]["anteil"])
                if "ungueltige_prognosen" in v2 else 0.0
            ),
            "level_v2": list(LEVELS),
            "p_clip": [P_CLIP, 1.0 - P_CLIP],
            "eingefroren_durch": "Protokoll V-1/V-2 (SHA-256 in bindung) und Entwicklungsergebnis; keine Anpassung nach Sicht auf das versiegelte Fenster",
        },
        "selbstpruefung": {
            "referenzvektoren": referenz,
            "hinweis": "Synthetische Formelvektoren aus den gebundenen Protokollen; kein Marktergebnis.",
        },
        "v1": v1,
        "v2": v2,
        "zusammenfassung": {
            "nur_entwicklung": True,
            "versiegeltes_fenster_gelesen": False,
            "o_pre_ausgewertet": False,
            "a_fenster_beruehrt": False,
            "order": False,
            "experiment_register_beruehrt": False,
            "pruefe_holdout_aufgerufen": False,
            "v1_status": v1["status"],
            "v1_entwicklungsbefund": v1["entwicklungsbefund"],
            "v1_brier_skill": (
                v1["kriterien"]["brier_skill"]["skill"] if v1_ausgewertet else None
            ),
            "v1_spearman": (
                v1["kriterien"]["rangkorrelation"]["spearman"] if v1_ausgewertet else None
            ),
            "v2_status": v2["status"],
            "v2_zellen": len(v2["zellen"]),
            "v2_zellen_ausgewertet": int(v2["stichprobe"].get("zellen", 0)) if v2_ausgewertet else 0,
            "v2_erfuellte_zellen": (
                v2["entwicklungsbefund"]["erfuellte_zellen"] if v2_ausgewertet else None
            ),
            "v2_nicht_erfuellte_zellen": (
                v2["entwicklungsbefund"]["nicht_erfuellte_zellen"] if v2_ausgewertet else None
            ),
            "v2_nicht_ausgewertet": 0 if v2_ausgewertet else 12,
            "bins_eingefroren_v1": (
                v1["bins_eingefroren"]["grenzen"] if v1_ausgewertet else None
            ),
            "bins_eingefroren_v2": (
                v2["bins_eingefroren"]["zellen"] if v2_ausgewertet else None
            ),
            "hinweis": "Nur Entwicklung bis 2021-12-31; keine Bestaetigung; versiegeltes Kalibrierungsfenster 2022-2023 ungeoeffnet.",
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
        "--fenster", default="entwicklung",
        help="Nur 'entwicklung' erlaubt; das versiegelte Fenster 2022-2023 ist gesperrt",
    )
    parser.add_argument(
        "--ausgabe", default=STANDARD_AUSGABE,
        help="Ausgabeordner fuer JSON-, Markdown-Bericht und SHA256-Sidecar",
    )
    parser.add_argument(
        "--stand", default=None,
        help="Optionaler Stand-Text; Standard ist der Stand des gebundenen Protokolls (deterministisch)",
    )
    args = parser.parse_args(argv)
    bericht = fuehre_entwicklung_aus(
        ausgabe=args.ausgabe, fenster=args.fenster, stand=args.stand,
    )
    z = bericht["zusammenfassung"]
    if z["v1_status"] == "entwicklung_ausgewertet":
        print(
            "V-1 Entwicklung: "
            f"{z['v1_entwicklungsbefund']} (Brier-Skill {z['v1_brier_skill']}, "
            f"Spearman {z['v1_spearman']})"
        )
    else:
        print(
            "V-1 Entwicklung: "
            f"{z['v1_status']} ({bericht['v1']['ungueltige_prognosen']['anzahl']} "
            "ungueltige Prognosen)"
        )
    if z["v2_status"] == "entwicklung_ausgewertet":
        print(
            f"V-2 Entwicklung: {z['v2_erfuellte_zellen']} von {z['v2_zellen']} Zellen "
            "erfuellen die Kriterien auf Entwicklung"
        )
    else:
        print(
            "V-2 Entwicklung: "
            f"{z['v2_status']} ({bericht['v2']['ungueltige_prognosen']['anzahl']} "
            "ungueltige Kandidatenfenster)"
        )
    ziel = Path(args.ausgabe)
    if not ziel.is_absolute():
        ziel = ROOT / ziel
    print(f"Bericht: {ziel / BERICHT_JSON} (versiegeltes Fenster nicht gelesen)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
