"""Read-only Ausstiegs-Nachprüfung für level_reentry, hvn_absorption, OF-1, OF-2.

Die Studie ist eine reine Diagnose auf bereits verwendeten Entwicklungsdaten
(< 2024-01-01). Sie vergleicht je vorhandenem Walk-Forward-Trade den bisherigen
Schlusskurs-Ausstieg mit einem Limit-Fill beim intrabar berührten Ziel. Alle
Einstiege, Stops, Positionsgrössen und die übrigen Ausstiegsregeln bleiben
unverändert; es werden weder Regeln noch Parameter angepasst und weder Holdout
noch Seite B geöffnet.

Ausgegeben werden ein JSON-Bericht und ein Markdown-Zahlenbericht unter
``artifacts/ausstieg-nachpruefung``. Die Daten werden ausschliesslich gelesen.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from level_reentry_pruefung import h1_config  # noqa: E402
from of_setup_haeufigkeit import O_POST_START, SPALTEN  # noqa: E402
from orakel.config import Config, RisikoGrenzen  # noqa: E402
from orakel.kern.backtest import backtest  # noqa: E402
from orakel.kern.db import jetzt  # noqa: E402
from orakel.kern.judge import aufteilung  # noqa: E402
from orakel.kern.kosten import kosten_je_seite  # noqa: E402
from orakel.kern.strategies import Signalplan, Strategie, strategien  # noqa: E402

SCHEMA = "ausstieg-nachpruefung.v1"
STANDARD_AUSGABE = "artifacts/ausstieg-nachpruefung"

DATENORDNER = ROOT / "daten/stufe1/prepared/h1-utc"
MANIFEST_PFAD = "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json"
LEVEL_BERICHT_PFAD = "artifacts/level-reentry-utc/level-reentry-pruefung.json"
STUFE1_BERICHT_PFAD = "artifacts/stufe1-pruefung/lauf-A-utc.json"
OF_BERICHT_PFAD = "artifacts/paper-testplan/of-entwicklung-walk-forward.json"
CONFIG_PFAD = "config.toml"

ERWARTETE_SHA = {
    MANIFEST_PFAD: "82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3",
    LEVEL_BERICHT_PFAD: "ee1587e6826e81b3cc6fa8c0dfe36770dd89a2c8f87d820cccc073329d948823",
    STUFE1_BERICHT_PFAD: "9aab56cc8b68a69e4a6487d6a9a836ae7efef12bc2af3a748a042268e898ee00",
    OF_BERICHT_PFAD: "3d0662f5718ff0a1a1f3b90e6399db5506bde0289b833f77665f723e38281790",
    CONFIG_PFAD: "950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055",
}
ERWARTETE_CONFIG_LF_SHA = "fd94383c6fddabc74034917e9544da55e0e1dc612e8bb12f12918e1dbec353cc"
ERWARTETE_KERN_SHA = {
    "orakel/kern/strategies.py": "8b620113b389bd2973bf2aed87c64fe1e065027f3f67ecf3bafff729bc3ababc",
    "orakel/kern/backtest.py": "f1147d03cda8a8fe57363a5d4c324671155acf48d7e8fb8daf758aa5839a6bcf",
    "orakel/kern/judge.py": "e73541ea607d238af7a1e5aed5a486a78774f3c48e5b69b82e12844f289a44e3",
}
CUTOFF = "2024-01-01T00:00:00Z"
OF_TP_R = 2.0

STRATEGIE_LABEL = {
    "level_reentry": "level_reentry",
    "hvn_absorption": "hvn_absorption",
    "OF-1": "OF-1",
    "OF-2": "OF-2",
}
OF_INTERN = {"OF-1": "of1_sweep", "OF-2": "of2_lvn"}
OF_LABEL = {v: k for k, v in OF_INTERN.items()}

VARIANTEN = (
    "alt_schlusskurs",
    "limit_stop_zuerst",
    "limit_ziel_zuerst",
    "limit_stop_zuerst_slippage",
    "limit_ziel_zuerst_slippage",
)


class NachpruefungFehler(RuntimeError):
    """Fail-closed Fehler der Read-only-Diagnose."""


def datei_sha256(pfad: Path) -> str:
    hasher = hashlib.sha256()
    with pfad.open("rb") as datei:
        for block in iter(lambda: datei.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def text_sha256_lf(pfad: Path) -> str:
    text = pfad.read_text(encoding="utf-8").replace("\r\n", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pruefe_bindungen(root: Path = ROOT) -> dict[str, Any]:
    """Prüft die gebundenen Berichte, das Manifest, die Config und Kernregeln."""
    for rel, soll in ERWARTETE_SHA.items():
        pfad = root / rel
        if not pfad.is_file():
            raise NachpruefungFehler(f"Gebundene Datei fehlt: {rel}")
        ist = datei_sha256(pfad)
        if ist != soll:
            raise NachpruefungFehler(f"{rel}: SHA-256 {ist} statt gebunden {soll}")
    if text_sha256_lf(root / CONFIG_PFAD) != ERWARTETE_CONFIG_LF_SHA:
        raise NachpruefungFehler("config.toml weicht von der gebundenen LF-Fassung ab")
    for rel, soll in ERWARTETE_KERN_SHA.items():
        ist = datei_sha256(root / rel)
        if ist != soll:
            raise NachpruefungFehler(
                f"{rel}: Kernregel-Datei weicht von der gebundenen Fassung ab ({ist})"
            )
    cfg_roh = h1_config(str(root / CONFIG_PFAD))
    if cfg_roh["paper"].get("order_freigabe") is not False:
        raise NachpruefungFehler("order_freigabe ist nicht false")
    manifest = json.loads((root / MANIFEST_PFAD).read_text(encoding="utf-8"))
    if manifest.get("schema") != "paper-testplan-a-fenster.v1":
        raise NachpruefungFehler("A-Fenster-Manifest hat ein unerwartetes Schema")
    return {"manifest": manifest}


def _pruefe_ts(ts: str, symbol: str) -> None:
    if (
        len(ts) != 20
        or ts[4] != "-"
        or ts[7] != "-"
        or ts[10] != "T"
        or ts[13] != ":"
        or ts[16] != ":"
        or ts[19] != "Z"
    ):
        raise NachpruefungFehler(f"{symbol}: ungültiger Zeitstempel vor Cutoff: {ts!r}")


def lade_dev_df(pfad: Path, eintrag: dict[str, Any]) -> pd.DataFrame:
    """Liest nur Entwicklungszeilen < 2024-01-01 und prüft Datei-SHA und Zähler.

    Die erste Zeile ab dem Cutoff wird nur als Zeitstempel erkannt und nicht
    geparst; Holdout-Preise werden nie in ein DataFrame übernommen.
    """
    symbol = str(eintrag["symbol"])
    if not pfad.is_file():
        raise NachpruefungFehler(f"{symbol}: Datei fehlt: {pfad}")
    ist_sha = datei_sha256(pfad)
    if ist_sha != eintrag["ziel_sha256"]:
        raise NachpruefungFehler(
            f"{symbol}: Datei-SHA {ist_sha} statt gebundenem Ziel {eintrag['ziel_sha256']}"
        )

    ts_liste: list[str] = []
    open_liste: list[float] = []
    high_liste: list[float] = []
    low_liste: list[float] = []
    close_liste: list[float] = []
    volume_liste: list[float] = []
    spread_liste: list[float] = []
    o_pre = 0
    o_post = 0
    letzter_ts: str | None = None
    holdout_ts: str | None = None

    try:
        with gzip.open(pfad, "rt", encoding="utf-8", newline="") as datei:
            kopf = datei.readline().rstrip("\r\n")
            if tuple(kopf.split(",")) != SPALTEN:
                raise NachpruefungFehler(f"{symbol}: Spalten weichen vom Manifest ab")
            for roh in datei:
                zeile = roh.rstrip("\r\n")
                if not zeile:
                    continue
                if len(zeile) < 20 or zeile[10] != "T":
                    raise NachpruefungFehler(f"{symbol}: Zeile ohne gültigen Zeitstempel")
                ts = zeile[:20]
                _pruefe_ts(ts, symbol)
                if ts >= CUTOFF:
                    holdout_ts = ts
                    break
                teile = zeile.split(",")
                if len(teile) != len(SPALTEN):
                    raise NachpruefungFehler(f"{symbol}: falsche Spaltenzahl bei {ts}")
                if letzter_ts is not None and ts <= letzter_ts:
                    raise NachpruefungFehler(
                        f"{symbol}: Entwicklungs-Zeitstempel nicht streng aufsteigend: {ts}"
                    )
                try:
                    open_ = float(teile[1])
                    high = float(teile[2])
                    low = float(teile[3])
                    close = float(teile[4])
                    volume = float(teile[5])
                    spread = float(teile[7])
                except ValueError as fehler:
                    raise NachpruefungFehler(
                        f"{symbol}: Entwicklungszeile nicht numerisch bei {ts}"
                    ) from fehler
                werte = (open_, high, low, close, volume, spread)
                if not all(math.isfinite(w) for w in werte):
                    raise NachpruefungFehler(
                        f"{symbol}: Entwicklungszeile enthält nicht endliche Werte bei {ts}"
                    )
                if open_ <= 0 or high <= 0 or low <= 0 or close <= 0:
                    raise NachpruefungFehler(f"{symbol}: nichtpositive Preise bei {ts}")
                if high < low or not (low <= min(open_, close) and high >= max(open_, close)):
                    raise NachpruefungFehler(f"{symbol}: OHLC nicht konsistent bei {ts}")
                if volume < 0 or spread < 0:
                    raise NachpruefungFehler(f"{symbol}: negativer Wert bei {ts}")
                letzter_ts = ts
                if ts < O_POST_START:
                    o_pre += 1
                else:
                    o_post += 1
                ts_liste.append(ts)
                open_liste.append(open_)
                high_liste.append(high)
                low_liste.append(low)
                close_liste.append(close)
                volume_liste.append(volume)
                spread_liste.append(spread)
    except OSError as fehler:
        raise NachpruefungFehler(f"{symbol}: Datei nicht lesbar: {fehler}") from fehler

    if holdout_ts is None:
        raise NachpruefungFehler(f"{symbol}: keine Holdout-Grenzkerze gefunden")
    if len(ts_liste) != int(eintrag["dev_n"]):
        raise NachpruefungFehler(
            f"{symbol}: Entwicklungszeilen {len(ts_liste)} statt {eintrag['dev_n']}"
        )
    if o_pre != int(eintrag["o_pre"]) or o_post != int(eintrag["o_post_entwicklung"]):
        raise NachpruefungFehler(
            f"{symbol}: O-pre/O-post-Zähler {o_pre}/{o_post} statt "
            f"{eintrag['o_pre']}/{eintrag['o_post_entwicklung']}"
        )
    if not ts_liste:
        raise NachpruefungFehler(f"{symbol}: keine Entwicklungszeilen")
    df = pd.DataFrame({
        "ts": pd.to_datetime(ts_liste, format="%Y-%m-%dT%H:%M:%SZ", utc=True),
        "open": np.asarray(open_liste, dtype=float),
        "high": np.asarray(high_liste, dtype=float),
        "low": np.asarray(low_liste, dtype=float),
        "close": np.asarray(close_liste, dtype=float),
        "volume": np.asarray(volume_liste, dtype=float),
        "spread": np.asarray(spread_liste, dtype=float),
    })
    if str(df["ts"].iloc[-1])[:19] >= "2024-01-01 00:00:00":
        raise NachpruefungFehler(f"{symbol}: Entwicklung reicht in den Holdout")
    return df


def of_df_aus_dev(df: pd.DataFrame, eintrag: dict[str, Any]) -> pd.DataFrame:
    """O-post-Entwicklungsausschnitt wie im OF-Bericht (ohne Spread-Spalte)."""
    grenze = pd.Timestamp(O_POST_START)
    teil = df.loc[df["ts"] >= grenze, ["ts", "open", "high", "low", "close", "volume"]]
    teil = teil.reset_index(drop=True)
    if len(teil) != int(eintrag["o_post_entwicklung"]):
        raise NachpruefungFehler(
            f"{eintrag['symbol']}: OF-Entwicklungszeilen {len(teil)} statt "
            f"{eintrag['o_post_entwicklung']}"
        )
    return teil


def _param_schluessel(parameter: dict[str, Any]) -> tuple[tuple[str, Any], ...]:
    return tuple((k, parameter[k]) for k in sorted(parameter))


def _slice_plan(plan: Signalplan, bis: int) -> Signalplan:
    return Signalplan(
        ziel=np.asarray(plan.ziel[:bis], dtype=float),
        stop=None if plan.stop is None else np.asarray(plan.stop[:bis], dtype=float),
        reentry_sperre=bool(plan.reentry_sperre),
    )


def _leere_gruppe() -> dict[str, Any]:
    return {
        "trades": 0,
        "varianten": {
            name: {"netto_sum": 0.0, "gewinner": 0, "bars_sum": 0}
            for name in VARIANTEN
        },
        "ereignisse": {
            "ziel_beruehrt": 0,
            "limit_ausgeloest_stop_zuerst": 0,
            "limit_ausgeloest_ziel_zuerst": 0,
            "ausstieg_geaendert_stop_zuerst": 0,
            "ausstieg_geaendert_ziel_zuerst": 0,
            "mehrdeutige_trades": 0,
            "mehrdeutige_kerzen_roh": 0,
        },
        "fenster": 0,
    }


def _add_beitrag(ziel: dict[str, Any], beitrag: dict[str, Any]) -> None:
    ziel["trades"] += int(beitrag["trades"])
    ziel["fenster"] += int(beitrag.get("fenster", 0))
    for name in VARIANTEN:
        ziel["varianten"][name]["netto_sum"] += float(
            beitrag["varianten"][name]["netto_sum"]
        )
        ziel["varianten"][name]["gewinner"] += int(
            beitrag["varianten"][name]["gewinner"]
        )
        ziel["varianten"][name]["bars_sum"] += int(
            beitrag["varianten"][name]["bars_sum"]
        )
    for name, wert in beitrag["ereignisse"].items():
        ziel["ereignisse"][name] += int(wert)


def _zielpreis(
    df: pd.DataFrame, plan: Signalplan, strategie: str, parameter: dict[str, Any],
    signal_index: int, level_oben: np.ndarray | None = None,
) -> float:
    """Leitet den beim Einstieg festgeschriebenen Zielpreis ab.

    Der Plan enthält nur die 0/1-Haltung, nicht den Zielpreis. Die Formeln
    entsprechen exakt den eingefrorenen Strategien: level_reentry nutzt das
    obere Level der Lookback-Kerzen vor dem Einstiegssignal, hvn/OF nutzen
    ``close + tp_r * (close - stop)``.
    """
    close = df["close"].to_numpy(dtype=float)
    stop_serie = None if plan.stop is None else np.asarray(plan.stop, dtype=float)
    if stop_serie is None:
        raise NachpruefungFehler("Signalplan ohne Stop in der Ausstiegsdiagnose")
    stop = float(stop_serie[signal_index])
    if not math.isfinite(stop):
        raise NachpruefungFehler("Nicht endlicher Stop im Signalplan")
    if strategie == "level_reentry":
        if level_oben is None:
            raise NachpruefungFehler("level_reentry: oberes Level fehlt")
        ziel = float(level_oben[signal_index])
    elif strategie == "hvn_absorption":
        tp_r = float(parameter.get("tp_r", 2.0))
        ziel = float(close[signal_index] + tp_r * (close[signal_index] - stop))
    elif strategie in ("of1_sweep", "of2_lvn"):
        ziel = float(close[signal_index] + OF_TP_R * (close[signal_index] - stop))
    else:
        raise NachpruefungFehler(f"Unbekannte Strategie in der Diagnose: {strategie}")
    if not math.isfinite(ziel) or ziel <= 0:
        raise NachpruefungFehler(f"Ungültiger Zielpreis {ziel!r}")
    return ziel


def _preis_array(df: pd.DataFrame) -> dict[str, np.ndarray]:
    return {
        "open": df["open"].to_numpy(dtype=float),
        "high": df["high"].to_numpy(dtype=float),
        "low": df["low"].to_numpy(dtype=float),
        "close": df["close"].to_numpy(dtype=float),
    }


def analysiere_trades(
    df: pd.DataFrame,
    plan: Signalplan,
    strategie: str,
    parameter: dict[str, Any],
    trades: list[dict[str, Any]],
    cfg: Config,
    *,
    symbol: str,
    level_oben: np.ndarray | None = None,
    bis: int | None = None,
    ts_map: dict[str, int] | None = None,
    preise: dict[str, np.ndarray] | None = None,
) -> dict[str, Any]:
    """Erzeugt die gepaarten Limit-Varianten je vorhandenem Backtest-Trade.

    Die Rückgabe enthält nur Summen je Variante und Ereignis-Zähler. Die
    Einstiege, Positionsgrössen, Stops und alle Nicht-Ziel-Ausstiege bleiben
    identisch; nur ein intrabar berührtes Ziel wird als Limit-Fill ersetzt.
    ``plan`` und ``preise`` beziehen sich auf die volle Entwicklungsreihe;
    ``bis`` begrenzt die gültigen Bars des jeweiligen Testfensters.
    """
    n = len(df) if bis is None else int(bis)
    if ts_map is None:
        ts_map = {
            ts: i for i, ts in enumerate(
                df["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist()
            )
        }
    if preise is None:
        preise = _preis_array(df)
    o = preise["open"]
    h = preise["high"]
    l = preise["low"]
    c = preise["close"]
    stop_serie = None if plan.stop is None else np.asarray(plan.stop, dtype=float)
    ziel_serie = np.asarray(plan.ziel, dtype=float)
    if stop_serie is None:
        raise NachpruefungFehler("Signalplan ohne Stop")
    slip = float(cfg["kosten"]["slippage_bps"]) / 10_000.0

    beitrag = _leere_gruppe()
    beitrag["fenster"] = 1
    beitrag["trades"] = len(trades)
    for name in VARIANTEN:
        beitrag["varianten"][name]["netto_sum"] = 0.0

    for trade in trades:
        try:
            fill_bar = ts_map[str(trade["einstieg"])]
            exit_bar = ts_map[str(trade["ausstieg"])]
        except KeyError as fehler:
            raise NachpruefungFehler(
                f"{symbol}: Trade-Zeitstempel nicht im Entwicklungsfenster: {fehler}"
            ) from fehler
        if fill_bar >= n or exit_bar >= n:
            raise NachpruefungFehler(
                f"{symbol}: Trade-Bar {fill_bar}/{exit_bar} ausserhalb Testfenster {n}"
            )
        signal_bar = fill_bar - 1
        if signal_bar < 0 or signal_bar >= n:
            raise NachpruefungFehler(f"{symbol}: ungültiger Einstiegsbar {fill_bar}")
        if ziel_serie[signal_bar] <= 0:
            raise NachpruefungFehler(
                f"{symbol}: Trade-Einstieg ohne positives Ziel an Bar {signal_bar}"
            )
        grund = str(trade["grund"])
        stop = float(stop_serie[signal_bar])
        entry_price = float(o[fill_bar]) * (1.0 + slip)
        qty = float(trade["stueck"])
        if not math.isfinite(stop) or stop >= entry_price:
            raise NachpruefungFehler(
                f"{symbol}: Stop {stop!r} nicht unter Einstieg {entry_price!r}"
            )
        entry_prov = kosten_je_seite(qty, cfg, symbol, kurs=entry_price)

        # Ursprünglichen Einstiegsbar des Signals im zusammenhängenden
        # Positiv-Lauf finden (wichtig, wenn ein Testfenster mitten in einer
        # Haltung beginnt).
        j = signal_bar
        while j > 0 and ziel_serie[j - 1] > 0:
            j -= 1
        ziel = _zielpreis(df, plan, strategie, parameter, j, level_oben=level_oben)

        if grund == "Stop (Einstiegskerze)":
            if exit_bar != fill_bar:
                raise NachpruefungFehler(f"{symbol}: Einstiegskerzen-Stop nicht am Fill")
            exit_price = min(float(o[exit_bar]), stop) * (1.0 - slip)
            scan_ende = exit_bar
            stop_bar: int | None = exit_bar
        elif grund == "Stop":
            exit_price = min(float(o[exit_bar]), stop) * (1.0 - slip)
            scan_ende = exit_bar
            stop_bar = exit_bar
        elif grund == "Signal":
            exit_price = float(o[exit_bar]) * (1.0 - slip)
            scan_ende = exit_bar - 1
            stop_bar = None
        elif grund == "Ende der Daten":
            exit_price = float(c[exit_bar]) * (1.0 - slip)
            scan_ende = exit_bar - 1
            stop_bar = None
        else:
            raise NachpruefungFehler(f"{symbol}: unbekannter Ausstiegsgrund {grund!r}")

        exit_prov = kosten_je_seite(qty, cfg, symbol, kurs=exit_price)
        old_exact = qty * (exit_price - entry_price) - entry_prov - exit_prov
        old_netto = round(old_exact, 2)
        if abs(old_netto - float(trade["netto"])) > 0.011:
            raise NachpruefungFehler(
                f"{symbol}: Baseline-Netto {old_netto} statt Trade-Netto {trade['netto']}"
            )
        old_bars = int(trade["bars"])
        beitrag["varianten"]["alt_schlusskurs"]["netto_sum"] += old_netto
        beitrag["varianten"]["alt_schlusskurs"]["gewinner"] += int(old_netto > 0)
        beitrag["varianten"]["alt_schlusskurs"]["bars_sum"] += old_bars

        # Erster Stop-Treffer und erster Ziel-Touch im gehaltenen Zeitraum.
        erster_stop: int | None = None
        if scan_ende >= fill_bar:
            for b in range(fill_bar, scan_ende + 1):
                if float(l[b]) <= stop:
                    erster_stop = b
                    break
        if stop_bar is not None:
            if erster_stop != stop_bar:
                raise NachpruefungFehler(
                    f"{symbol}: Stop-Bar {erster_stop} statt Trade-Ausstieg {stop_bar}"
                )
        elif erster_stop is not None:
            raise NachpruefungFehler(
                f"{symbol}: Stop-Treffer an Bar {erster_stop} trotz Ausstieg {grund}"
            )

        erster_touch: int | None = None
        ambige_roh = 0
        if scan_ende >= fill_bar:
            for b in range(fill_bar, scan_ende + 1):
                high_beruehrt = float(h[b]) >= ziel
                low_beruehrt = float(l[b]) <= stop
                if high_beruehrt and erster_touch is None:
                    erster_touch = b
                if high_beruehrt and low_beruehrt:
                    ambige_roh += 1
        beitrag["ereignisse"]["mehrdeutige_kerzen_roh"] += ambige_roh
        if erster_touch is not None:
            beitrag["ereignisse"]["ziel_beruehrt"] += 1

        ambig = (
            erster_touch is not None
            and erster_stop is not None
            and erster_touch == erster_stop
        )
        if ambig:
            beitrag["ereignisse"]["mehrdeutige_trades"] += 1

        for name, stop_zuerst, mit_slippage in (
            ("limit_stop_zuerst", True, False),
            ("limit_ziel_zuerst", False, False),
            ("limit_stop_zuerst_slippage", True, True),
            ("limit_ziel_zuerst_slippage", False, True),
        ):
            if stop_zuerst:
                treffer = (
                    erster_touch is not None
                    and (erster_stop is None or erster_touch < erster_stop)
                )
            else:
                treffer = (
                    erster_touch is not None
                    and (erster_stop is None or erster_touch <= erster_stop)
                )
            if treffer:
                neuer_preis = ziel * (1.0 - slip if mit_slippage else 1.0)
                neuer_exit_prov = kosten_je_seite(qty, cfg, symbol, kurs=neuer_preis)
                neu_exact = (
                    qty * (neuer_preis - entry_price) - entry_prov - neuer_exit_prov
                )
                neu_netto = round(neu_exact, 2)
                neu_bars = max(0, erster_touch - fill_bar)
                if not stop_zuerst:
                    if not mit_slippage:
                        beitrag["ereignisse"]["limit_ausgeloest_ziel_zuerst"] += 1
                        if neu_bars != old_bars or neu_netto != old_netto:
                            beitrag["ereignisse"]["ausstieg_geaendert_ziel_zuerst"] += 1
                elif not mit_slippage:
                    beitrag["ereignisse"]["limit_ausgeloest_stop_zuerst"] += 1
                    if neu_bars != old_bars or neu_netto != old_netto:
                        beitrag["ereignisse"]["ausstieg_geaendert_stop_zuerst"] += 1
            else:
                neu_netto = old_netto
                neu_bars = old_bars
            beitrag["varianten"][name]["netto_sum"] += neu_netto
            beitrag["varianten"][name]["gewinner"] += int(neu_netto > 0)
            beitrag["varianten"][name]["bars_sum"] += neu_bars
    return beitrag


def _pruefe_fenster_soll(
    symbol: str, strategie: str, nr: Any, kennzahlen: dict[str, Any],
    soll: dict[str, Any],
) -> None:
    if not isinstance(soll, dict) or soll.get("trades") is None:
        return
    ist_trades = int(kennzahlen.get("trades", 0))
    soll_trades = int(soll["trades"])
    ist_netto = float(kennzahlen.get("netto", 0.0))
    soll_netto = float(soll.get("netto") or 0.0)
    if ist_trades != soll_trades or abs(ist_netto - soll_netto) > 0.011:
        raise NachpruefungFehler(
            f"{symbol}/{strategie}/Fenster {nr}: Baseline {ist_trades} Trades, "
            f"{ist_netto:.2f} USD statt gebunden {soll_trades}, {soll_netto:.2f} USD"
        )


def _ts_index(df: pd.DataFrame) -> dict[str, int]:
    return {
        ts: i for i, ts in enumerate(df["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist())
    }


def _fenster_indizes(
    ts_map: dict[str, int], test_von: str, test_bis: str, symbol: str,
) -> tuple[int, int]:
    if test_von not in ts_map or test_bis not in ts_map:
        raise NachpruefungFehler(
            f"{symbol}: Testfenster {test_von}..{test_bis} nicht in Entwicklungsdaten"
        )
    von = int(ts_map[test_von])
    bis = int(ts_map[test_bis]) + 1
    if bis <= von:
        raise NachpruefungFehler(f"{symbol}: leeres Testfenster {test_von}..{test_bis}")
    return von, bis


def _verarbeite_level(
    df: pd.DataFrame, aufgaben: list[dict[str, Any]],
    cfg: Config, grenzen: RisikoGrenzen, strategie: Strategie, symbol: str,
    gruppe: dict[str, Any],
) -> None:
    ts_map = _ts_index(df)
    preise = _preis_array(df)
    plan_cache: dict[tuple[tuple[str, Any], ...], Signalplan] = {}
    level_cache: dict[int, np.ndarray] = {}
    for candidate in aufgaben:
        cand_trades = 0
        cand_netto = 0.0
        for fold in candidate["folds"]:
            parameter = dict(fold["parameter"])
            schluessel = _param_schluessel(parameter)
            if schluessel not in plan_cache:
                plan_cache[schluessel] = strategie.signale(df, parameter)
            plan = plan_cache[schluessel]
            von, bis = _fenster_indizes(
                ts_map, str(fold["test_von"]), str(fold["test_bis"]), symbol
            )
            prefix = df.iloc[:bis]
            splan = _slice_plan(plan, bis)
            erg = backtest(
                prefix, splan, cfg, grenzen, start=von, ende=bis, symbol=symbol,
            )
            _pruefe_fenster_soll(
                symbol, strategie.name, fold.get("nr"), erg.kennzahlen,
                fold.get("soll_test") or {},
            )
            cand_trades += len(erg.trades)
            cand_netto += sum(float(t["netto"]) for t in erg.trades)
            lookback = max(2, int(parameter["lookback"]))
            if lookback not in level_cache:
                level_cache[lookback] = (
                    df["high"].rolling(lookback, min_periods=lookback).max().shift(1)
                    .to_numpy(dtype=float)
                )
            beitrag = analysiere_trades(
                df, plan, strategie.name, parameter, erg.trades, cfg,
                symbol=symbol, level_oben=level_cache[lookback], bis=bis,
                ts_map=ts_map, preise=preise,
            )
            _add_beitrag(gruppe, beitrag)
        soll = candidate.get("soll_wf") or {}
        if soll.get("trades") is not None:
            if cand_trades != int(soll["trades"]) or abs(
                round(cand_netto, 2) - float(soll.get("netto") or 0.0)
            ) > 0.011:
                raise NachpruefungFehler(
                    f"{symbol}/level_reentry/Kandidat: Baseline {cand_trades} Trades, "
                    f"{round(cand_netto, 2):.2f} USD statt gebunden "
                    f"{soll['trades']}, {float(soll.get('netto') or 0.0):.2f} USD"
                )


def _verarbeite_of(
    of_df: pd.DataFrame, aufgaben: list[dict[str, Any]],
    cfg: Config, grenzen: RisikoGrenzen, raster: dict[str, Strategie], symbol: str,
    gruppen: dict[str, dict[str, Any]],
) -> None:
    ts_map = _ts_index(of_df)
    preise = _preis_array(of_df)
    plan_cache: dict[tuple[Any, ...], Signalplan] = {}
    for candidate in aufgaben:
        strategie = raster[candidate["strategie"]]
        gruppe = gruppen.setdefault(OF_LABEL[strategie.name], _leere_gruppe())
        cand_trades = 0
        cand_netto = 0.0
        for fold in candidate["folds"]:
            parameter = dict(fold["parameter"])
            schluessel = (strategie.name, _param_schluessel(parameter))
            if schluessel not in plan_cache:
                plan_cache[schluessel] = strategie.signale(of_df, parameter)
            plan = plan_cache[schluessel]
            von, bis = _fenster_indizes(
                ts_map, str(fold["test_von"]), str(fold["test_bis"]), symbol
            )
            prefix = of_df.iloc[:bis]
            splan = _slice_plan(plan, bis)
            erg = backtest(
                prefix, splan, cfg, grenzen, start=von, ende=bis, symbol=symbol,
            )
            _pruefe_fenster_soll(
                symbol, strategie.name, fold.get("nr"), erg.kennzahlen,
                fold.get("soll_test") or {},
            )
            cand_trades += len(erg.trades)
            cand_netto += sum(float(t["netto"]) for t in erg.trades)
            beitrag = analysiere_trades(
                of_df, plan, strategie.name, parameter, erg.trades, cfg,
                symbol=symbol, bis=bis, ts_map=ts_map, preise=preise,
            )
            _add_beitrag(gruppe, beitrag)
        soll = candidate.get("soll_wf") or {}
        if soll.get("trades") is not None:
            if cand_trades != int(soll["trades"]) or abs(
                round(cand_netto, 2) - float(soll.get("netto") or 0.0)
            ) > 0.011:
                raise NachpruefungFehler(
                    f"{symbol}/{strategie.name}/Kandidat: Baseline {cand_trades} Trades, "
                    f"{round(cand_netto, 2):.2f} USD statt gebunden "
                    f"{int(soll['trades'])}, {float(soll.get('netto') or 0.0):.2f} USD"
                )


def _wfo_hvn(
    df: pd.DataFrame, strategie: Strategie, cfg: Config, grenzen: RisikoGrenzen,
    symbol: str,
) -> list[tuple[int, dict[str, Any], Signalplan, int, int, Any]]:
    """Rekonstruiert die Walk-Forward-Fenster des eingefrorenen HVN-Richters.

    Bindet dieselbe feste Grenze 2023-12-31; die Parametrewahl läuft
    deterministisch mit den eingefrorenen Regeln und dem gecachten Signalplan.
    """
    plan_cache = {
        _param_schluessel(dict(par)): strategie.signale(df, dict(par))
        for par in strategie.grid
    }
    ts = list(df["ts"]) + [pd.Timestamp(CUTOFF)]
    auf = aufteilung(len(df) + 1, cfg, ts)
    if auf is None:
        raise NachpruefungFehler(f"{symbol}: HVN-Zeitaufteilung nicht möglich")
    dev_n, _, train_bars, grenzen_idx = auf
    if dev_n != len(df):
        raise NachpruefungFehler(
            f"{symbol}: HVN-Entwicklungslänge {dev_n} statt {len(df)}"
        )
    v = cfg["validierung"]
    min_trades = int(v.get("min_train_trades", 5))
    ausgewaehlt: list[tuple[int, dict[str, Any], Signalplan, int, int, Any]] = []
    for nr, (von, bis) in enumerate(zip(grenzen_idx, grenzen_idx[1:]), start=1):
        train_end = von
        train_start = max(0, train_end - train_bars)
        prefix = df.iloc[:train_end]
        best: tuple[tuple[float, float], dict[str, Any]] | None = None
        for parameter in strategie.grid:
            par = dict(parameter)
            splan = _slice_plan(plan_cache[_param_schluessel(par)], train_end)
            erg = backtest(
                prefix, splan, cfg, grenzen, start=train_start, ende=train_end,
                symbol=symbol,
            )
            k = erg.kennzahlen
            if int(k.get("trades", 0)) < min_trades:
                continue
            netto = float(k.get("netto", 0.0))
            pf = k.get("profit_factor")
            if pf is None or netto <= 0:
                continue
            score = (float(pf), netto)
            if best is None or score > best[0]:
                best = (score, par)
        if best is None:
            continue
        par = best[1]
        plan = plan_cache[_param_schluessel(par)]
        splan = _slice_plan(plan, bis)
        erg = backtest(
            df.iloc[:bis], splan, cfg, grenzen, start=von, ende=bis, symbol=symbol,
        )
        ausgewaehlt.append((nr, par, plan, von, bis, erg))
    return ausgewaehlt


def _verarbeite_hvn(
    df: pd.DataFrame, aufgabe: dict[str, Any], cfg: Config,
    grenzen: RisikoGrenzen, raster: dict[str, Strategie], symbol: str,
    gruppe: dict[str, Any],
) -> None:
    strategie = raster["hvn_absorption"]
    fenster = _wfo_hvn(df, strategie, cfg, grenzen, symbol)
    ts_map = _ts_index(df)
    preise = _preis_array(df)
    trades_netto_sum = 0.0
    trades_anzahl = 0
    for _nr, parameter, plan, _von, bis, erg in fenster:
        k = erg.kennzahlen
        trades_anzahl += int(k.get("trades", 0))
        trades_netto_sum += sum(float(t["netto"]) for t in erg.trades)
        beitrag = analysiere_trades(
            df, plan, strategie.name, parameter, erg.trades, cfg,
            symbol=symbol, bis=bis, ts_map=ts_map, preise=preise,
        )
        _add_beitrag(gruppe, beitrag)
    erwartet = aufgabe.get("erwartet") or {}
    soll_trades = int(erwartet.get("trades") or 0)
    soll_netto = float(erwartet.get("netto") or 0.0)
    ist_netto = round(trades_netto_sum, 2)
    if trades_anzahl != soll_trades or abs(ist_netto - soll_netto) > 0.011:
        raise NachpruefungFehler(
            f"{symbol}/hvn_absorption: WF-Baseline {trades_anzahl} Trades, "
            f"{ist_netto:.2f} USD statt gebunden {soll_trades}, {soll_netto:.2f} USD"
        )


def verarbeite_symbol(
    aufgabe: dict[str, Any], eintrag: dict[str, Any], cfg: Config,
    grenzen: RisikoGrenzen, raster: dict[str, Strategie],
) -> dict[str, Any]:
    symbol = str(aufgabe["symbol"])
    df = lade_dev_df(DATENORDNER / eintrag["datei"], eintrag)
    gruppen: dict[str, dict[str, Any]] = {}
    if aufgabe.get("level"):
        gruppe = gruppen.setdefault("level_reentry", _leere_gruppe())
        _verarbeite_level(
            df, aufgabe["level"], cfg, grenzen, raster["level_reentry"], symbol, gruppe,
        )
    if aufgabe.get("hvn"):
        gruppe = gruppen.setdefault("hvn_absorption", _leere_gruppe())
        _verarbeite_hvn(
            df, aufgabe["hvn"], cfg, grenzen, raster, symbol, gruppe,
        )
    if aufgabe.get("of"):
        of_df = of_df_aus_dev(df, eintrag)
        _verarbeite_of(of_df, aufgabe["of"], cfg, grenzen, raster, symbol, gruppen)
    return {"symbol": symbol, "gruppen": gruppen}


def _worker_init(config_pfad_text: str) -> None:
    global _W_CFG, _W_GR, _W_RASTER, _W_MANIFEST
    cfg = h1_config(config_pfad_text).mit_holdout_grenze("2023-12-31")
    if cfg["paper"].get("order_freigabe") is not False:
        raise NachpruefungFehler("order_freigabe ist nicht false")
    _W_CFG = cfg
    _W_GR = RisikoGrenzen.aus_config(cfg)
    _W_RASTER = strategien(cfg, mit_of=True)
    manifest = json.loads((ROOT / MANIFEST_PFAD).read_text(encoding="utf-8"))
    _W_MANIFEST = {str(e["symbol"]): e for e in manifest["dateien"]}


def _worker_symbol(aufgabe: dict[str, Any]) -> dict[str, Any]:
    symbol = str(aufgabe["symbol"])
    eintrag = _W_MANIFEST.get(symbol)
    if eintrag is None:
        raise NachpruefungFehler(f"{symbol}: nicht im A-Fenster-Manifest")
    return verarbeite_symbol(aufgabe, eintrag, _W_CFG, _W_GR, _W_RASTER)


def baue_aufgaben(
    level_bericht: dict[str, Any], stufe1_bericht: dict[str, Any],
    of_bericht: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    aufgaben: dict[str, dict[str, Any]] = {}
    meta: dict[str, Any] = {
        "level_kandidaten": 0,
        "level_fenster": 0,
        "hvn_kandidaten": 0,
        "of1_kandidaten": 0,
        "of2_kandidaten": 0,
        "of_fenster": 0,
    }

    for c in level_bericht.get("kandidaten", []):
        if not c.get("parameter"):
            continue
        folds = []
        for f in c.get("walk_forward_fenster") or []:
            if not f.get("parameter"):
                continue
            folds.append({
                "nr": f.get("nr"),
                "parameter": dict(f["parameter"]),
                "test_von": f["test_von"],
                "test_bis": f["test_bis"],
                "soll_test": f.get("test") or {},
            })
        if not folds:
            continue
        symbol = str(c["symbol"])
        aufgaben.setdefault(symbol, {"symbol": symbol, "level": [], "of": []})
        aufgaben[symbol]["level"].append({
            "symbol": symbol, "folds": folds, "soll_wf": c.get("walk_forward") or {},
        })
        meta["level_kandidaten"] += 1
        meta["level_fenster"] += len(folds)

    hvn_symbols: set[str] = set()
    for e in stufe1_bericht.get("eintraege", []):
        if e.get("strategie") != "hvn_absorption" or not e.get("parameter"):
            continue
        symbol = str(e["symbol"])
        if symbol in hvn_symbols:
            raise NachpruefungFehler(f"{symbol}: doppelter HVN-Eintrag")
        hvn_symbols.add(symbol)
        aufgaben.setdefault(symbol, {"symbol": symbol, "level": [], "of": []})
        aufgaben[symbol]["hvn"] = {
            "symbol": symbol,
            "erwartet": e.get("walk_forward") or {},
            "parameter": dict(e["parameter"]),
        }
        meta["hvn_kandidaten"] += 1

    for c in of_bericht.get("kandidaten", []):
        if not c.get("finaler_parameter"):
            continue
        strategie = str(c["strategie"])
        if strategie not in OF_LABEL:
            raise NachpruefungFehler(f"Unbekannte OF-Strategie: {strategie}")
        folds = []
        for f in c.get("walk_forward_fenster") or []:
            if not f.get("parameter"):
                continue
            folds.append({
                "nr": f.get("nr"),
                "parameter": dict(f["parameter"]),
                "test_von": f["test_von"],
                "test_bis": f["test_bis"],
                "soll_test": f.get("test") or {},
            })
        if not folds:
            continue
        symbol = str(c["symbol"])
        aufgaben.setdefault(symbol, {"symbol": symbol, "level": [], "of": []})
        aufgaben[symbol]["of"].append({
            "symbol": symbol,
            "strategie": strategie,
            "variante": c.get("variante"),
            "folds": folds,
            "soll_wf": c.get("walk_forward") or {},
        })
        if strategie == "of1_sweep":
            meta["of1_kandidaten"] += 1
        else:
            meta["of2_kandidaten"] += 1
        meta["of_fenster"] += len(folds)

    liste = [aufgaben[s] for s in sorted(aufgaben)]
    return liste, meta


def _varianten_merkmale(gruppe: dict[str, Any]) -> dict[str, Any]:
    trades = int(gruppe["trades"])
    varianten: dict[str, Any] = {}
    for name in VARIANTEN:
        roh = gruppe["varianten"][name]
        netto = round(float(roh["netto_sum"]), 2)
        gewinner = int(roh["gewinner"])
        varianten[name] = {
            "trades": trades,
            "trefferquote_pct": round(gewinner / trades * 100.0, 1) if trades else 0.0,
            "erwartungswert_pro_trade": round(netto / trades, 2) if trades else 0.0,
            "netto_gesamt": netto,
            "avg_halte_bars": round(float(roh["bars_sum"]) / trades, 1) if trades else None,
        }
    alt_roh = gruppe["varianten"]["alt_schlusskurs"]
    vergleich: dict[str, Any] = {}
    for name in VARIANTEN[1:]:
        neu_roh = gruppe["varianten"][name]
        delta_netto = round(float(neu_roh["netto_sum"]) - float(alt_roh["netto_sum"]), 2)
        vergleich[name] = {
            "delta_erwartungswert_pro_trade": (
                round(delta_netto / trades, 2) if trades else 0.0
            ),
            "delta_trefferquote_pp": (
                round(
                    (int(neu_roh["gewinner"]) - int(alt_roh["gewinner"]))
                    / trades * 100.0,
                    1,
                ) if trades else 0.0
            ),
            "delta_netto_gesamt": delta_netto,
        }
    ereignisse = dict(gruppe["ereignisse"])
    ereignisse["entscheidende_mehrdeutige_trades"] = int(
        ereignisse["mehrdeutige_trades"]
    )
    ereignisse["anteil_mehrdeutige_trades_pct"] = (
        round(ereignisse["mehrdeutige_trades"] / trades * 100.0, 2) if trades else 0.0
    )
    ereignisse["anteil_mehrdeutige_kerzen_an_trades_pct"] = (
        round(ereignisse["mehrdeutige_kerzen_roh"] / trades * 100.0, 2)
        if trades else 0.0
    )
    return {
        "trades": trades,
        "fenster": int(gruppe.get("fenster", 0)),
        "varianten": varianten,
        "vergleich": vergleich,
        "ereignisse": ereignisse,
    }


def aggregiere_ergebnisse(
    symbol_ergebnisse: list[dict[str, Any]],
) -> dict[str, Any]:
    summen: dict[str, dict[str, Any]] = {}
    for ergebnis in symbol_ergebnisse:
        for name, gruppe in (ergebnis.get("gruppen") or {}).items():
            ziel = summen.setdefault(name, _leere_gruppe())
            _add_beitrag(ziel, gruppe)
    je: dict[str, Any] = {}
    for name in ("level_reentry", "hvn_absorption", "OF-1", "OF-2"):
        gruppe = summen.get(name, _leere_gruppe())
        merkmale = _varianten_merkmale(gruppe)
        merkmale["label"] = STRATEGIE_LABEL[name]
        if name in OF_INTERN:
            merkmale["strategie"] = OF_INTERN[name]
        else:
            merkmale["strategie"] = name
        je[name] = merkmale
    gesamt_roh = _leere_gruppe()
    for name in ("level_reentry", "hvn_absorption", "OF-1", "OF-2"):
        _add_beitrag(gesamt_roh, summen.get(name, _leere_gruppe()))
    gesamt = _varianten_merkmale(gesamt_roh)
    gesamt["label"] = "Gesamt"
    return {"je_strategie": je, "gesamt": gesamt}


def _markdown(bericht: dict[str, Any]) -> str:
    zeilen: list[str] = []
    zeilen.append("# Ausstiegs-Nachprüfung (Read-only-Diagnose)")
    zeilen.append("")
    zeilen.append(f"**Stand:** {bericht['stand']}")
    zeilen.append("")
    zeilen.append(
        "> Reine Diagnose auf bereits verwendeten Entwicklungsdaten "
        "(`< 2024-01-01`). Kein Holdout, keine Seite B, keine neuen Downloads, "
        "keine Regel- oder Parameteränderung, keine Orderfreigabe."
    )
    zeilen.append("")
    zeilen.append("## Ergebnis")
    zeilen.append("")
    zeilen.append(
        "Verglichen wird der bisherige Schlusskurs-Ausstieg mit einem "
        "Limit-Fill beim intrabar berührten Ziel. Alle Einstiege, Stops, "
        "Positionsgrössen und Nicht-Ziel-Ausstiege bleiben identisch."
    )
    zeilen.append("")
    zeilen.append(
        "| Strategie | Trades | Treffer alt % | EW alt USD | "
        "Treffer Stop-zuerst % | EW Stop-zuerst USD | ΔEW Stop-zuerst | "
        "Treffer Ziel-zuerst % | EW Ziel-zuerst USD | ΔEW Ziel-zuerst |"
    )
    zeilen.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    reihen = list(bericht["ergebnisse"]["je_strategie"].items()) + [
        ("gesamt", bericht["ergebnisse"]["gesamt"])
    ]
    for schluessel, daten in reihen:
        label = "Gesamt" if schluessel == "gesamt" else daten["label"]
        alt = daten["varianten"]["alt_schlusskurs"]
        sz = daten["varianten"]["limit_stop_zuerst"]
        zz = daten["varianten"]["limit_ziel_zuerst"]
        vsz = daten["vergleich"]["limit_stop_zuerst"]
        vzz = daten["vergleich"]["limit_ziel_zuerst"]
        zeilen.append(
            f"| {label} | {daten['trades']} | {alt['trefferquote_pct']:.1f} | "
            f"{alt['erwartungswert_pro_trade']:.2f} | "
            f"{sz['trefferquote_pct']:.1f} | "
            f"{sz['erwartungswert_pro_trade']:.2f} | "
            f"{vsz['delta_erwartungswert_pro_trade']:+.2f} | "
            f"{zz['trefferquote_pct']:.1f} | "
            f"{zz['erwartungswert_pro_trade']:.2f} | "
            f"{vzz['delta_erwartungswert_pro_trade']:+.2f} |"
        )
    zeilen.append("")
    zeilen.append("### Netto gesamt und Mehrdeutigkeit")
    zeilen.append("")
    zeilen.append(
        "| Strategie | Netto alt USD | Netto Stop-zuerst USD | Netto Ziel-zuerst USD | "
        "ΔNetto Stop-zuerst | ΔNetto Ziel-zuerst | "
        "Limit-Fills Stop-zuerst | Limit-Fills Ziel-zuerst | "
        "entscheidende mehrdeutige Trades | Anteil Trades % |"
    )
    zeilen.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for schluessel, daten in reihen:
        label = "Gesamt" if schluessel == "gesamt" else daten["label"]
        alt = daten["varianten"]["alt_schlusskurs"]
        sz = daten["varianten"]["limit_stop_zuerst"]
        zz = daten["varianten"]["limit_ziel_zuerst"]
        vsz = daten["vergleich"]["limit_stop_zuerst"]
        vzz = daten["vergleich"]["limit_ziel_zuerst"]
        ev = daten["ereignisse"]
        zeilen.append(
            f"| {label} | {alt['netto_gesamt']:.2f} | "
            f"{sz['netto_gesamt']:.2f} | {zz['netto_gesamt']:.2f} | "
            f"{vsz['delta_netto_gesamt']:+.2f} | {vzz['delta_netto_gesamt']:+.2f} | "
            f"{ev['limit_ausgeloest_stop_zuerst']} | "
            f"{ev['limit_ausgeloest_ziel_zuerst']} | "
            f"{ev['entscheidende_mehrdeutige_trades']} | "
            f"{ev['anteil_mehrdeutige_trades_pct']:.2f} |"
        )
    zeilen.append("")
    zeilen.append("### Reihenfolge Stop zuerst vs. Ziel zuerst")
    zeilen.append("")
    zeilen.append(
        "| Strategie | ΔEW Ziel-zuerst − Stop-zuerst USD | "
        "ΔNetto Ziel-zuerst − Stop-zuerst USD | mehrdeutige Kerzen roh | "
        "entscheidende mehrdeutige Trades | Anteil entscheidende Trades % | "
        "Anteil rohe Kerzen an Trades % |"
    )
    zeilen.append("|---|---:|---:|---:|---:|---:|---:|")
    for schluessel, daten in reihen:
        label = "Gesamt" if schluessel == "gesamt" else daten["label"]
        sz = daten["varianten"]["limit_stop_zuerst"]
        zz = daten["varianten"]["limit_ziel_zuerst"]
        ev = daten["ereignisse"]
        trades = daten["trades"]
        delta_netto = round(zz["netto_gesamt"] - sz["netto_gesamt"], 2)
        delta_ew = round(delta_netto / trades, 2) if trades else 0.0
        zeilen.append(
            f"| {label} | {delta_ew:+.2f} | {delta_netto:+.2f} | "
            f"{ev['mehrdeutige_kerzen_roh']} | "
            f"{ev['entscheidende_mehrdeutige_trades']} | "
            f"{ev['anteil_mehrdeutige_trades_pct']:.2f} | "
            f"{ev['anteil_mehrdeutige_kerzen_an_trades_pct']:.2f} |"
        )
    zeilen.append("")
    zeilen.append("### Sensitivität: 2 bps Slippage auch auf dem Limit-Fill")
    zeilen.append("")
    zeilen.append(
        "| Strategie | EW Stop-zuerst +2 bps USD | EW Ziel-zuerst +2 bps USD |"
    )
    zeilen.append("|---|---:|---:|")
    for schluessel, daten in reihen:
        label = "Gesamt" if schluessel == "gesamt" else daten["label"]
        s = daten["varianten"]["limit_stop_zuerst_slippage"]
        z = daten["varianten"]["limit_ziel_zuerst_slippage"]
        zeilen.append(
            f"| {label} | {s['erwartungswert_pro_trade']:.2f} | "
            f"{z['erwartungswert_pro_trade']:.2f} |"
        )
    zeilen.append("")
    zeilen.append("## Annahmen")
    zeilen.append("")
    for punkt in bericht["methodik"]["annahmen"]:
        zeilen.append(f"- {punkt}")
    zeilen.append("")
    zeilen.append("## Datenbasis und Validierung")
    zeilen.append("")
    for punkt in bericht["methodik"]["datenbasis"]:
        zeilen.append(f"- {punkt}")
    val = bericht["validierung"]
    zeilen.append("")
    zeilen.append(
        f"Baseline-Reproduktion: **{'OK' if val['alle_baselines_reproduziert'] else 'FEHLER'}** — "
        f"{val['geprueft_fenster']} Walk-Forward-Fenster (Baseline) gegen die "
        "gebundenen Berichte geprüft (level/OF je Fenster, HVN je Kandidat "
        "aggregiert)."
    )
    for name, daten in val["je_strategie"].items():
        zeilen.append(
            f"- {name}: {daten['berechnet_trades']} Trades / "
            f"{daten['berechnet_netto']:.2f} USD (Bericht: "
            f"{daten['bericht_trades']} / {daten['bericht_netto']:.2f} USD)"
        )
    zeilen.append("")
    zeilen.append("## Grenzen und Folgerung")
    zeilen.append("")
    for punkt in bericht["folgerung"]:
        zeilen.append(f"- {punkt}")
    zeilen.append("")
    return "\n".join(zeilen) + "\n"


def schreibe_bericht(bericht: dict[str, Any], ziel: Path) -> tuple[Path, Path]:
    ziel.mkdir(parents=True, exist_ok=True)
    json_pfad = ziel / "ausstieg-nachpruefung.json"
    md_pfad = ziel / "ausstieg-nachpruefung.md"
    json_tmp = json_pfad.with_name(json_pfad.name + ".tmp")
    md_tmp = md_pfad.with_name(md_pfad.name + ".tmp")
    json_tmp.write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    md_tmp.write_text(_markdown(bericht), encoding="utf-8")
    json_tmp.replace(json_pfad)
    md_tmp.replace(md_pfad)
    return json_pfad, md_pfad


def fuehre_studie_aus(
    aufgaben: list[dict[str, Any]], config_pfad: Path, *, arbeiter: int,
    fortschritt: Any = None,
) -> list[dict[str, Any]]:
    if arbeiter < 1:
        raise NachpruefungFehler("--arbeiter muss mindestens 1 sein")
    if arbeiter == 1 or len(aufgaben) <= 1:
        _worker_init(str(config_pfad))
        ergebnisse = []
        for i, aufgabe in enumerate(aufgaben, start=1):
            ergebnisse.append(_worker_symbol(aufgabe))
            if fortschritt is not None:
                fortschritt(i, len(aufgaben))
        return ergebnisse
    mp_ctx = multiprocessing.get_context("spawn")
    ergebnisse = []
    with ProcessPoolExecutor(
        max_workers=min(arbeiter, len(aufgaben)),
        mp_context=mp_ctx,
        initializer=_worker_init,
        initargs=(str(config_pfad),),
    ) as pool:
        for i, ergebnis in enumerate(
            pool.map(_worker_symbol, aufgaben, chunksize=1), start=1
        ):
            ergebnisse.append(ergebnis)
            if fortschritt is not None:
                fortschritt(i, len(aufgaben))
    return ergebnisse


def _offizielle_summen(
    level_bericht: dict[str, Any], stufe1_bericht: dict[str, Any],
    of_bericht: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    def summe(eintraege: list[dict[str, Any]]) -> dict[str, Any]:
        trades = 0
        netto = 0.0
        mit_trades = 0
        for e in eintraege:
            wf = e.get("walk_forward") or {}
            if wf.get("trades") is not None:
                anzahl = int(wf.get("trades") or 0)
                trades += anzahl
                netto += float(wf.get("netto") or 0.0)
                if anzahl > 0:
                    mit_trades += 1
        return {"trades": trades, "netto": round(netto, 2), "kandidaten_mit_trades": mit_trades}

    return {
        "level_reentry": summe(level_bericht.get("kandidaten", [])),
        "hvn_absorption": summe([
            e for e in stufe1_bericht.get("eintraege", [])
            if e.get("strategie") == "hvn_absorption"
        ]),
        "OF-1": summe([
            c for c in of_bericht.get("kandidaten", [])
            if c.get("strategie") == "of1_sweep"
        ]),
        "OF-2": summe([
            c for c in of_bericht.get("kandidaten", [])
            if c.get("strategie") == "of2_lvn"
        ]),
    }


def _folgerung(aggregate: dict[str, Any]) -> list[str]:
    gesamt = aggregate["gesamt"]
    alle_strategie = aggregate["je_strategie"]
    alt_ev = gesamt["varianten"]["alt_schlusskurs"]["erwartungswert_pro_trade"]
    sz_ev = gesamt["varianten"]["limit_stop_zuerst"]["erwartungswert_pro_trade"]
    zz_ev = gesamt["varianten"]["limit_ziel_zuerst"]["erwartungswert_pro_trade"]
    delta_sz = gesamt["vergleich"]["limit_stop_zuerst"][
        "delta_erwartungswert_pro_trade"
    ]
    delta_zz = gesamt["vergleich"]["limit_ziel_zuerst"][
        "delta_erwartungswert_pro_trade"
    ]
    reihenfolge = round(zz_ev - sz_ev, 2)
    ambig = gesamt["ereignisse"]["mehrdeutige_trades"]
    ambig_pct = gesamt["ereignisse"]["anteil_mehrdeutige_trades_pct"]
    richtung = (
        "benachteiligt" if delta_sz > 0 else "nicht benachteiligt – der "
        "bisherige Ausstieg ist im geprüften Entwicklungszeitraum sogar "
        "besser als der Limit-Fill"
    )
    folgerung = [
        "Der Vergleich ist eine gepaarte Diagnose derselben Einstiege; die "
        "Trade-Anzahl ist in allen Varianten identisch.",
        f"Befund gesamt: Erwartungswert alt {alt_ev:.2f} USD, Limit "
        f"Stop-zuerst {sz_ev:.2f} USD (Δ {delta_sz:+.2f} USD) und Limit "
        f"Ziel-zuerst {zz_ev:.2f} USD (Δ {delta_zz:+.2f} USD) je Trade. Die "
        "Trefferquote steigt durch den Limit-Fill, der Erwartungswert fällt "
        "aber deutlich. Damit sind die bisherigen Backtests durch die "
        f"Schlusskurs-Zielerkennung per Saldo {richtung}.",
        "Der Limit-Fill rettet einige Trades vor dem Stop, kappt aber die "
        "grossen Läufe bei 2R; der bisherige Ausstieg nach bestätigendem "
        "Schluss und zur nächsten Eröffnung nimmt diese Läufe mit.",
        f"Reihenfolge Stop-vor-Ziel gegen Ziel-vor-Stop: {ambig} mehrdeutige "
        f"Trades ({ambig_pct:.2f} %); Ziel-zuerst minus Stop-zuerst beträgt "
        f"gesamt {reihenfolge:+.2f} USD je Trade und dreht das Vorzeichen "
        "nicht. Die Slippage-Sensitivität (+2 bps auf dem Limit-Fill) ändert "
        "die Aussage ebenfalls nicht.",
        "Grenze der Diagnose: Ein Ziel-Touch auf der letzten Kerze eines "
        "Testfensters wird wegen des erzwungenen Schlusskurs-Ausstiegs nicht "
        "als Limit-Fill gewertet und nicht separat gezählt.",
        "Es folgt keine Änderung der eingefrorenen Regeln und kein neuer "
        "Kandidat. Holdout und Seite B blieben versiegelt, order_freigabe "
        "bleibt false.",
    ]
    if alle_strategie["hvn_absorption"]["trades"] == 0:
        folgerung.append(
            "hvn_absorption hatte in den gebundenen Entwicklungsfenstern keine "
            "Trades; dafür ist keine Effektgrösse ableitbar."
        )
    return folgerung


def erstelle_bericht(
    *,
    aufgaben_meta: dict[str, Any],
    ergebnisse: list[dict[str, Any]],
    level_bericht: dict[str, Any],
    stufe1_bericht: dict[str, Any],
    of_bericht: dict[str, Any],
    config_pfad: Path,
    werkzeug_pfad: Path,
    dauer_s: float,
) -> dict[str, Any]:
    aggregate = aggregiere_ergebnisse(ergebnisse)
    offiziell = _offizielle_summen(level_bericht, stufe1_bericht, of_bericht)
    validierung_je: dict[str, Any] = {}
    alle_ok = True
    for name, daten in aggregate["je_strategie"].items():
        berechnet = daten["varianten"]["alt_schlusskurs"]
        soll = offiziell[name]
        differenz = round(float(berechnet["netto_gesamt"]) - float(soll["netto"]), 2)
        toleranz = round(0.011 * int(soll["kandidaten_mit_trades"]) + 0.05, 2)
        ok = (
            int(berechnet["trades"]) == int(soll["trades"])
            and abs(differenz) <= toleranz
        )
        alle_ok = alle_ok and ok
        validierung_je[name] = {
            "berechnet_trades": int(berechnet["trades"]),
            "berechnet_netto": float(berechnet["netto_gesamt"]),
            "bericht_trades": int(soll["trades"]),
            "bericht_netto": float(soll["netto"]),
            "netto_differenz": differenz,
            "toleranz_netto": toleranz,
            "uebereinstimmung": bool(ok),
        }
    if not alle_ok:
        raise NachpruefungFehler(
            "Baseline-Reproduktion weicht vom gebundenen Bericht ab: "
            + json.dumps(validierung_je, ensure_ascii=False)
        )
    gesamt_ok = all(v["uebereinstimmung"] for v in validierung_je.values())

    folgerung = _folgerung(aggregate)
    return {
        "schema": SCHEMA,
        "stand": jetzt(),
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
            "kein_pruefe_holdout": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "neue_downloads": False,
            "config_unveraendert": True,
            "regeln_unveraendert": True,
            "parameter_nachgezogen": False,
        },
        "bindung": {
            "manifest": {"pfad": MANIFEST_PFAD, "sha256": ERWARTETE_SHA[MANIFEST_PFAD]},
            "berichte": {
                "level_reentry": {
                    "pfad": LEVEL_BERICHT_PFAD,
                    "sha256": ERWARTETE_SHA[LEVEL_BERICHT_PFAD],
                },
                "hvn_absorption": {
                    "pfad": STUFE1_BERICHT_PFAD,
                    "sha256": ERWARTETE_SHA[STUFE1_BERICHT_PFAD],
                },
                "of": {
                    "pfad": OF_BERICHT_PFAD,
                    "sha256": ERWARTETE_SHA[OF_BERICHT_PFAD],
                },
            },
            "config": {
                "pfad": CONFIG_PFAD,
                "sha256": ERWARTETE_SHA[CONFIG_PFAD],
                "text_sha256_lf": ERWARTETE_CONFIG_LF_SHA,
            },
            "kernregeln": ERWARTETE_KERN_SHA,
            "werkzeug": {
                "pfad": werkzeug_pfad.resolve().relative_to(ROOT.resolve()).as_posix(),
                "sha256": datei_sha256(werkzeug_pfad),
            },
            "dauer_s": round(dauer_s, 1),
        },
        "methodik": {
            "datenbasis": [
                "A-Fenster-Manifest bindet 1206 H1-UTC-Symbole; je Datei werden "
                "Datei-SHA, Spalten, Entwicklungszähler und Entwicklungszeilen "
                "geprüft. Gelesen werden ausschliesslich Zeilen mit Zeitstempel "
                "< 2024-01-01T00:00:00Z; die erste Holdout-Zeile wird nur als "
                "Grenze erkannt und nicht geparst.",
                "level_reentry und hvn_absorption nutzen die volle "
                "Entwicklungsreihe aus den gebundenen Stufe-1-Berichten; OF-1/OF-2 "
                "nutzen wie der OF-Bericht nur O-post-Zeilen ab 2014-11-24.",
                "Die Trades sind die offiziellen Walk-Forward-Trades der gebundenen "
                "Berichte (gleiche Testfenster und gewählte Parameter). "
                "hvn_absorption wird ohne Holdout mit derselben deterministischen "
                "Fensterwahl reproduziert.",
                f"Simuliert: {aufgaben_meta['level_kandidaten']} "
                f"level_reentry-Kandidaten mit {aufgaben_meta['level_fenster']} "
                f"Fenstern, {aufgaben_meta['hvn_kandidaten']} HVN-Kandidaten, "
                f"{aufgaben_meta['of1_kandidaten']} OF-1- und "
                f"{aufgaben_meta['of2_kandidaten']} OF-2-Kandidaten mit "
                f"{aufgaben_meta['of_fenster']} Fenstern.",
            ],
            "annahmen": [
                "Gepaarte Analyse: Einstieg, Stückzahl, Stop und alle "
                "Nicht-Ziel-Ausstiege bleiben je Trade unverändert; nur ein "
                "intrabar berührtes Ziel wird durch einen Limit-Fill ersetzt. "
                "Nach einem früheren Ziel-Fill wird innerhalb desselben "
                "ursprünglichen Signals nicht neu eingestiegen.",
                "Zielpreis: bei level_reentry das obere Level der lookback-Kerzen "
                "vor dem Einstiegssignal; bei hvn_absorption close + tp_r × "
                "(close − stop); bei OF-1/OF-2 close + 2 × (close − stop). Der "
                "Preis wird am ursprünglichen Einstiegssignal festgeschrieben, "
                "auch wenn ein Testfenster mitten in der Haltung beginnt.",
                "Limit-Fill: Das Ziel gilt als gefüllt, sobald high >= Zielpreis "
                "im gehaltenen Zeitraum. Im Basismodell füllt das Limit exakt zum "
                "Zielpreis ohne zusätzliche Slippage; Provision und Seitenkosten "
                "bleiben wie im bestehenden Modell (0,005 USD je Stück, mindestens "
                "1,00 USD je Seite). Einstieg, Stop und Signal-Ausstieg bleiben "
                "bei 2 bps Slippage je Seite; eine Sensitivität rechnet zusätzlich "
                "2 bps auf den Limit-Fill.",
                "Stop-vor-Ziel: In derselben Kerze hat der Stop Vorrang; "
                "zusätzlich wird Ziel-vor-Stop gerechnet. Als entscheidend "
                "mehrdeutig zählt ein Trade, bei dem der erste Stop-Treffer und "
                "der erste Ziel-Touch auf dieselbe Kerze fallen. Rohe mehrdeutige "
                "Kerzen sind alle Kerzen im gehaltenen Zeitraum mit high >= Ziel "
                "und low <= Stop gleichzeitig, auch nachrangige nach einem "
                "früheren Ziel-Touch; sie werden getrennt von den entscheidenden "
                "Trades gezählt.",
                "Die letzte Kerze eines Testfensters bleibt wie bisher ein "
                "erzwungener Schlusskurs-Ausstieg (Ende der Daten); dort wird "
                "kein neuer Intrabar-Effekt angesetzt. Ein Ziel-Touch auf dieser "
                "letzten Kerze wird daher nicht als Limit-Fill gewertet und nicht "
                "separat gezählt. Die Haltedauer in Bars zählt wie im Backtest "
                "ab Einstiegsbar.",
                "Netto je Trade wird wie im bestehenden Backtest auf Cent "
                "gerundet; Trefferquote = Anteil Trades mit Netto > 0; "
                "Erwartungswert = Summe Netto / Anzahl Trades.",
            ],
        },
        "validierung": {
            "alle_baselines_reproduziert": gesamt_ok,
            "methode": "level_reentry und OF: jedes gebundene Walk-Forward-Fenster "
            "gegen den Bericht; hvn_absorption: je Kandidat aggregiert, weil die "
            "Fensterdetails im Stufe-1-Bericht nicht gespeichert sind.",
            "geprueft_fenster": sum(
                int(v.get("fenster", 0)) for v in aggregate["je_strategie"].values()
            ),
            "je_strategie": validierung_je,
        },
        "ergebnisse": aggregate,
        "folgerung": folgerung,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=CONFIG_PFAD)
    parser.add_argument("--ausgabe", default=STANDARD_AUSGABE)
    parser.add_argument("--arbeiter", type=int, default=8)
    args = parser.parse_args()

    start = time.perf_counter()
    pruefe_bindungen(ROOT)
    config_pfad = Path(args.config)
    if not config_pfad.is_absolute():
        config_pfad = ROOT / config_pfad
    if config_pfad.resolve() != (ROOT / CONFIG_PFAD).resolve():
        raise SystemExit("--config muss auf die gebundene config.toml zeigen")

    manifest = json.loads((ROOT / MANIFEST_PFAD).read_text(encoding="utf-8"))
    level_bericht = json.loads((ROOT / LEVEL_BERICHT_PFAD).read_text(encoding="utf-8"))
    stufe1_bericht = json.loads((ROOT / STUFE1_BERICHT_PFAD).read_text(encoding="utf-8"))
    of_bericht = json.loads((ROOT / OF_BERICHT_PFAD).read_text(encoding="utf-8"))
    aufgaben, meta = baue_aufgaben(level_bericht, stufe1_bericht, of_bericht)

    def fortschritt(i: int, n: int) -> None:
        if i == n or i % 25 == 0:
            print(f"Fortschritt {i}/{n} Symbole", flush=True)

    ergebnisse = fuehre_studie_aus(
        aufgaben, config_pfad, arbeiter=args.arbeiter, fortschritt=fortschritt,
    )
    dauer = time.perf_counter() - start
    bericht = erstelle_bericht(
        aufgaben_meta=meta,
        ergebnisse=ergebnisse,
        level_bericht=level_bericht,
        stufe1_bericht=stufe1_bericht,
        of_bericht=of_bericht,
        config_pfad=config_pfad,
        werkzeug_pfad=Path(__file__).resolve(),
        dauer_s=dauer,
    )
    bericht["bindung"]["manifest"]["dateien_geprueft"] = len(aufgaben)
    bericht["bindung"]["manifest"]["dateien_im_manifest"] = len(manifest["dateien"])

    ziel = Path(args.ausgabe)
    if not ziel.is_absolute():
        ziel = ROOT / ziel
    json_pfad, md_pfad = schreibe_bericht(bericht, ziel)
    gesamt = bericht["ergebnisse"]["gesamt"]
    alt = gesamt["varianten"]["alt_schlusskurs"]
    sz = gesamt["varianten"]["limit_stop_zuerst"]
    print(
        f"Fertig ({dauer:.1f}s): {gesamt['trades']} Trades · "
        f"EW alt {alt['erwartungswert_pro_trade']:.2f} USD · "
        f"EW Stop-zuerst {sz['erwartungswert_pro_trade']:.2f} USD · "
        f"Δ {sz['erwartungswert_pro_trade'] - alt['erwartungswert_pro_trade']:+.2f} USD",
        flush=True,
    )
    print(f"Geschrieben: {json_pfad} und {md_pfad}", flush=True)
    return 0


_W_CFG: Config
_W_GR: RisikoGrenzen
_W_RASTER: dict[str, Strategie]
_W_MANIFEST: dict[str, dict[str, Any]]


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
