"""Belastbarkeitsprüfung der Gewinner aus den drei Strategiensatz-Läufen.

Die Prüfung beantwortet vier Fragen auf den bereits geöffneten Holdouts:

1. **Gate-Attribution:** Welches Gate blockiert welchen Kandidaten? Wie viele
   Kandidaten scheitern nur an einem Gate?
2. **Zeitgleiche Referenz:** Wie viel hätte Kaufen und Halten mit demselben
   Deckel und exakt denselben Marktphasen gebracht? Die bisherige Referenz
   verteilt die Marktrendite gleichmässig über das Fenster; diese Prüfung
   ersetzt die Näherung durch die tatsächlichen Einstiegs- und Ausstiegszeiten.
3. **Trade-Bootstrap:** Ist der mittlere Vorteil je Trade von null
   unterscheidbar? Das ist eine Verteilung, kein neues Urteil.
4. **Sharpe und Drawdown:** Wie schneiden Strategie und zeitgleiche
   Referenz risikoadjustiert ab?

Der Lauf ist **explorativ**. Die Holdouts der 8 Symbole sind verbraucht; die
Prüfung öffnet keinen neuen Holdout und ändert keine Richter-Regel. Sie nutzt
die Holdout-Aufteilung aus dem Richter, nicht die Richter-Bewertung, ruft den
Backtest direkt auf und schreibt keine Datenbank.

Die Ergebnisse landen als JSON und Markdown im Ausgabeordner. Nichts wird
committet; die Prüfung ändert ``config.toml`` nicht.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import stufe1_datenversion as dv  # noqa: E402

from orakel.config import Config, RisikoGrenzen, load_config  # noqa: E402
from orakel.kern.backtest import backtest  # noqa: E402
from orakel.kern.judge import aufteilung  # noqa: E402
from orakel.kern.metrics import max_drawdown_pct, sharpe  # noqa: E402
from orakel.kern.strategies import Strategie, strategien  # noqa: E402

_H1_DATEN = Path(dv.standard_daten_ordner_text())
H1_ORDNER = _H1_DATEN if _H1_DATEN.is_absolute() else ROOT / _H1_DATEN
CONFIG = ROOT / "config.toml"
BOOTSTRAP_STANDARD = 10_000
SEED_STANDARD = 20261214


def h1_config(
    pfad: str, *, positionsdeckel_pct: float | None = None,
    risiko_pct: float | None = None,
) -> Config:
    """Lädt ``config.toml`` mit ``richter_zeitrahmen = "H1"`` aus einer Tempdatei.

    ``positionsdeckel_pct`` und ``risiko_pct`` überschreiben nur in der
    Tempdatei den Deckel je Position und das Risiko je Trade. Das ist für reine
    Studien gedacht; ``config.toml`` und die laufende Konfiguration bleiben
    unverändert.
    """
    text = Path(pfad).read_text(encoding="utf-8")
    neu, anzahl = re.subn(
        r"(?m)^richter_zeitrahmen\s*=.*$", 'richter_zeitrahmen = "H1"', text,
    )
    if anzahl != 1:
        raise SystemExit(f"{pfad}: richter_zeitrahmen nicht gefunden")
    for muster, wert, name in (
        (r"(?m)^max_position_pct\s*=.*$", positionsdeckel_pct, "max_position_pct"),
        (r"(?m)^risk_per_trade_pct\s*=.*$", risiko_pct, "risk_per_trade_pct"),
    ):
        if wert is None:
            continue
        neu, anzahl = re.subn(muster, f"{name} = {float(wert)!r}", neu)
        if anzahl != 1:
            raise SystemExit(f"{pfad}: {name} nicht gefunden")
    with tempfile.NamedTemporaryFile(
        "w", suffix=".toml", delete=False, encoding="utf-8",
    ) as datei:
        datei.write(neu)
        ziel = Path(datei.name)
    try:
        return load_config(ziel).fuer_zeitrahmen("H1")
    finally:
        ziel.unlink(missing_ok=True)


def finde_datei(ordner: Path, symbol: str) -> Path:
    """Findet die Datei; für die UTC-Version nur über das gebundene Manifest."""
    gebunden = dv.finde_datei_gebunden(ordner, symbol)
    if gebunden is not None:
        return gebunden
    treffer = sorted(ordner.rglob(f"{symbol}.csv.gz"))
    if not treffer:
        raise SystemExit(f"Keine H1-Datei für {symbol} unter {ordner}")
    return treffer[0]


def lade(df_pfad: Path) -> pd.DataFrame:
    """Lädt H1-Kerzen; die UTC-Version nur manifestgebunden und hashgeprüft."""
    gebunden = dv.lade_gebunden(df_pfad, mit_spread=False)
    if gebunden is not None:
        return gebunden
    df = pd.read_csv(df_pfad).rename(columns={"tick_volume": "volume"})
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df = df[["ts", "open", "high", "low", "close", "volume"]]
    df = df.dropna().drop_duplicates(subset="ts", keep="last")
    return df.sort_values("ts").reset_index(drop=True)

LAEUFE: tuple[dict[str, Any], ...] = (
    {
        "key": "20",
        "titel": "20 % Deckel, 1 % Risiko",
        "pfad": "artifacts/strategiensatz/strategiensatz-pruefung.json",
        "deckel": 20.0,
        "risiko": 1.0,
    },
    {
        "key": "100",
        "titel": "100 % Deckel, 1 % Risiko",
        "pfad": "artifacts/strategiensatz-deckel-100/strategiensatz-pruefung.json",
        "deckel": 100.0,
        "risiko": 1.0,
    },
    {
        "key": "100r100",
        "titel": "100 % Deckel, 100 % Risiko",
        "pfad": "artifacts/strategiensatz-deckel-100-risiko-100/strategiensatz-pruefung.json",
        "deckel": 100.0,
        "risiko": 100.0,
    },
)

# Reihenfolge: längere und speziellere Präfixe zuerst.
GATE_PREFIXE: tuple[tuple[str, str], ...] = (
    ("Walk-Forward-Fenster profitabel", "wf_fenster"),
    ("Walk-Forward-Netto positiv", "wf_netto"),
    ("Holdout-Netto positiv", "holdout_netto"),
    ("Profit Factor Walk-Forward", "wf_pf"),
    ("Profit Factor Holdout", "holdout_pf"),
    ("Drawdown Walk-Forward", "wf_dd"),
    ("Drawdown Holdout", "holdout_dd"),
    ("Gebühren durch Walk-Forward-Netto", "wf_gebuehren"),
    ("Gebühren durch Holdout-Netto", "holdout_gebuehren"),
    ("Sharpe Walk-Forward", "wf_sharpe"),
    ("Sharpe Holdout", "holdout_sharpe"),
    ("Nicht robust", "robustheit"),
    ("Monte-Carlo", "monte_carlo"),
    ("Zufallsvergleich", "zufall"),
    ("Holdout schlägt Kaufen-und-Halten", "kh"),
    ("Kein finaler Parameter", "kein_parameter"),
)

GATE_LABEL = {
    "wf_fenster": "Walk-Forward-Fenster profitabel",
    "wf_netto": "Walk-Forward-Netto positiv",
    "holdout_netto": "Holdout-Netto positiv",
    "wf_pf": "Profit Factor Walk-Forward",
    "holdout_pf": "Profit Factor Holdout",
    "wf_dd": "Drawdown Walk-Forward",
    "holdout_dd": "Drawdown Holdout",
    "wf_trades": "Walk-Forward-Trades",
    "holdout_trades": "Holdout-Trades",
    "wf_gebuehren": "Gebühren Walk-Forward",
    "holdout_gebuehren": "Gebühren Holdout",
    "wf_sharpe": "Sharpe Walk-Forward",
    "holdout_sharpe": "Sharpe Holdout",
    "robustheit": "Robustheit",
    "monte_carlo": "Monte-Carlo-Drawdown",
    "zufall": "Zufallsvergleich",
    "kh": "Kaufen und Halten (roh)",
    "kein_parameter": "Kein Parameter",
    "sonstiges": "Sonstiges",
}


def gate_aus_grund(grund: str) -> str:
    """Ordnet einen Richter-Grund einem Gate zu."""
    text = str(grund).removeprefix("Versiegelter Holdout: ").strip()
    if text.startswith("Mindestens") and "Walk-Forward-Trades" in text:
        return "wf_trades"
    if text.startswith("Mindestens") and "Holdout-Trades" in text:
        return "holdout_trades"
    for prefix, key in GATE_PREFIXE:
        if text.startswith(prefix):
            return key
    return "sonstiges"


def gate_set(kandidat: dict[str, Any]) -> set[str]:
    """Alle Gates, die ein Kandidat verletzt, ohne Doppelzählung."""
    texte: list[str] = []
    texte.extend(kandidat.get("gruende") or [])
    holdout = kandidat.get("holdout") or {}
    texte.extend(holdout.get("gruende") or [])
    return {gate_aus_grund(text) for text in texte if str(text).strip()}


def mit_holdout(kandidat: dict[str, Any]) -> bool:
    """Nur Kandidaten mit Holdout-Trades lassen sich vergleichen."""
    k = (kandidat.get("holdout") or {}).get("kennzahlen") or {}
    return int(k.get("trades") or 0) > 0


def _kandidat_kurz(kandidat: dict[str, Any], gate: str) -> dict[str, Any]:
    h = kandidat.get("holdout") or {}
    k = h.get("kennzahlen") or {}
    return {
        "strategie": kandidat["strategie"],
        "symbol": kandidat["symbol"],
        "parameter": kandidat.get("parameter"),
        "gate": gate,
        "rendite_pct": k.get("rendite_pct"),
        "kaufen_halten_pct": h.get("kaufen_halten_pct"),
        "kaufen_halten_gedeckelt_pct": h.get("kaufen_halten_gedeckelt_pct"),
        "mehrwert_roh_pct": h.get("mehrwert_gegen_kaufen_halten_pct"),
        "mehrwert_scalar_pct": h.get(
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct"
        ),
        "trades": k.get("trades"),
    }


def gate_attribution(kandidaten: list[dict[str, Any]]) -> dict[str, Any]:
    """Zählt Gate-Verletzungen und findet Kandidaten mit genau einem Gate."""
    mit = [e for e in kandidaten if mit_holdout(e)]
    zaehler: Counter[str] = Counter()
    genau_ein: list[dict[str, Any]] = []
    for e in mit:
        gates = gate_set(e)
        for gate in gates:
            zaehler[gate] += 1
        if len(gates) == 1:
            genau_ein.append(_kandidat_kurz(e, next(iter(gates))))
    nur_kh = [e for e in mit if gate_set(e) == {"kh"}]
    return {
        "mit_holdout": len(mit),
        "fehlschlaege": dict(sorted(zaehler.items(), key=lambda x: (-x[1], x[0]))),
        "sonstiges": zaehler.get("sonstiges", 0),
        "genau_ein_gate": sorted(
            genau_ein, key=lambda e: (e["strategie"], e["symbol"])
        ),
        "nur_kh": sorted(
            [_kandidat_kurz(e, "kh") for e in nur_kh],
            key=lambda e: (e["strategie"], e["symbol"]),
        ),
    }


def _ts_index(df: pd.DataFrame) -> dict[str, int]:
    return {str(ts)[:19]: i for i, ts in enumerate(df["ts"])}


def zeitgleiche_referenz(
    df: pd.DataFrame,
    trades: list[dict[str, Any]],
    deckel_pct: float,
    curve_ts: list[str],
    startkapital: float,
) -> dict[str, Any]:
    """Marktrendite in genau den Marktphasen der Strategie.

    Einstieg zum Open des Einstiegsbars. Ausstieg bei ``Signal`` zum Open des
    Ausstiegsbars, sonst zum Close. Der Deckel wirkt je Bar auf die
    Marktrendite. Kosten sind wie in allen K&H-Referenzen nicht enthalten.
    """
    ts_index = _ts_index(df)
    curve_pos = {str(ts)[:19]: i for i, ts in enumerate(curve_ts)}
    close = df["close"].to_numpy(dtype=float)
    open_ = df["open"].to_numpy(dtype=float)
    bar_returns = [0.0] * len(curve_ts)
    used: set[int] = set()

    for trade in trades:
        a = ts_index.get(str(trade.get("einstieg"))[:19])
        b = ts_index.get(str(trade.get("ausstieg"))[:19])
        if a is None or b is None or a > b:
            continue
        for j in range(a, b + 1):
            if j == b and trade.get("grund") == "Signal":
                if j == a:
                    ret = 0.0
                else:
                    ret = (
                        open_[j] / close[j - 1] - 1
                        if close[j - 1] > 0
                        else 0.0
                    )
            elif j == a:
                ret = close[j] / open_[j] - 1 if open_[j] > 0 else 0.0
            else:
                ret = close[j] / close[j - 1] - 1 if close[j - 1] > 0 else 0.0
            pos = curve_pos.get(str(df["ts"].iloc[j])[:19])
            if pos is None:
                continue
            if pos in used and bar_returns[pos] != 0.0:
                # Zwei Trades dürfen sich nicht überlappen. Falls doch, wird
                # die Bar nur einmal gezählt; das ist die konservative Lesung.
                continue
            bar_returns[pos] = ret
            used.add(pos)

    curve: list[float] = []
    wert = float(startkapital)
    for ret in bar_returns:
        wert *= 1.0 + float(deckel_pct) / 100.0 * ret
        curve.append(wert)
    return {
        "rendite_pct": round((curve[-1] / startkapital - 1) * 100, 2)
        if curve
        else 0.0,
        "curve": curve,
        "bars_im_markt": len(used),
    }


def _per_trade_benchmark(
    df: pd.DataFrame,
    trades: list[dict[str, Any]],
) -> list[float]:
    """Rohe Marktrendite je Trade, Einstieg Open, Ausstieg Open oder Close."""
    ts_index = _ts_index(df)
    close = df["close"].to_numpy(dtype=float)
    open_ = df["open"].to_numpy(dtype=float)
    werte: list[float] = []
    for trade in trades:
        a = ts_index.get(str(trade.get("einstieg"))[:19])
        b = ts_index.get(str(trade.get("ausstieg"))[:19])
        if a is None or b is None or a > b or open_[a] <= 0:
            werte.append(0.0)
            continue
        exit_preis = open_[b] if trade.get("grund") == "Signal" else close[b]
        werte.append(exit_preis / open_[a] - 1.0)
    return werte


def trade_bootstrap(
    trade_rets_pct: list[float],
    bench_rets_pct: list[float],
    *,
    laeufe: int = BOOTSTRAP_STANDARD,
    seed: int = SEED_STANDARD,
) -> dict[str, Any]:
    """Bootstrap der Mittelwerte je Trade; Anteil der Resamples <= 0."""
    n = len(trade_rets_pct)
    if n < 2:
        return {
            "trades": n,
            "laeufe": 0,
            "hinweis": "Zu wenige Trades für einen Bootstrap",
        }
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(laeufe, n))
    tr = np.asarray(trade_rets_pct, dtype=float)
    br = np.asarray(bench_rets_pct, dtype=float)
    mehrwert = (tr - br)[idx].mean(axis=1)

    unten, oben = np.percentile(mehrwert, [2.5, 97.5])
    return {
        "trades": n,
        "laeufe": laeufe,
        "mittel_mehrwert_pct": round(float((tr - br).mean()), 2),
        "ci_mehrwert_pct": [round(float(unten), 2), round(float(oben), 2)],
        "anteil_mehrwert_le0": round(float((mehrwert <= 0).mean()), 4),
    }


def _reproduziert(report_k: dict[str, Any], k: dict[str, Any]) -> bool:
    """Die frischen Holdout-Zahlen müssen die Berichtszahlen treffen."""
    if int(report_k.get("trades") or 0) != int(k.get("trades") or 0):
        return False
    for name in ("rendite_pct", "max_drawdown_pct", "sharpe"):
        alt, neu = report_k.get(name), k.get(name)
        if alt is None and neu is None:
            continue
        if alt is None or neu is None:
            return False
        if abs(float(alt) - float(neu)) > 0.05:
            return False
    return True


def analysiere_kandidat(
    df: pd.DataFrame,
    kandidat: dict[str, Any],
    cfg: Config,
    grenzen: RisikoGrenzen,
    strategie: Strategie,
    *,
    bootstrap_laeufe: int,
    seed: int,
) -> dict[str, Any]:
    """Rechnet einen Kandidaten im Holdout nach und vergleicht die Referenzen."""
    auf = aufteilung(len(df), cfg, df["ts"])
    if auf is None:
        raise RuntimeError(f"Holdout für {kandidat['symbol']} nicht abgrenzbar")
    dev_n = auf[0]
    von = str(kandidat["holdout"]["zeitraum"]["von"])[:19]
    echt_von = str(df["ts"].iloc[dev_n])[:19]
    if von != echt_von:
        raise RuntimeError(
            f"{kandidat['strategie']}/{kandidat['symbol']}: Holdout-Beginn "
            f"{von} passt nicht zu {echt_von}"
        )

    erg = backtest(
        df,
        strategie.signale(df, kandidat["parameter"]),
        cfg,
        grenzen,
        start=dev_n,
        ende=len(df),
        symbol=kandidat["symbol"],
    )
    k = erg.kennzahlen
    report_k = kandidat["holdout"]["kennzahlen"]
    curve_ts = [str(ts)[:19] for ts, _ in erg.kapitalkurve]
    deckel = float(cfg["risiko"]["max_position_pct"])
    zeitgleich = zeitgleiche_referenz(
        df, erg.trades, deckel, curve_ts, cfg.start_kapital
    )
    bench = _per_trade_benchmark(df, erg.trades)

    boot = trade_bootstrap(
        [float(t.get("rendite_pct") or 0.0) for t in erg.trades],
        [float(x) * 100 for x in bench],
        laeufe=bootstrap_laeufe,
        seed=seed,
    )
    return {
        "strategie": kandidat["strategie"],
        "symbol": kandidat["symbol"],
        "parameter": kandidat["parameter"],
        "gate_set": sorted(gate_set(kandidat)),
        "reproduziert": _reproduziert(report_k, k),
        "holdout": {
            "rendite_pct": k.get("rendite_pct"),
            "trades": k.get("trades"),
            "zeit_im_markt_pct": k.get("zeit_im_markt_pct"),
            "sharpe": k.get("sharpe"),
            "max_drawdown_pct": k.get("max_drawdown_pct"),
            "kaufen_halten_pct": kandidat["holdout"].get("kaufen_halten_pct"),
            "kaufen_halten_gedeckelt_pct": kandidat["holdout"].get(
                "kaufen_halten_gedeckelt_pct"
            ),
            "zeitgleich_pct": zeitgleich["rendite_pct"],
            "zeitgleich_bars": zeitgleich["bars_im_markt"],
            "zeitgleich_sharpe": sharpe(zeitgleich["curve"], cfg.bars_pro_jahr),
            "zeitgleich_max_drawdown_pct": max_drawdown_pct(
                zeitgleich["curve"]
            ),
            "mehrwert_roh_pct": round(
                float(k.get("rendite_pct") or 0.0)
                - float(kandidat["holdout"].get("kaufen_halten_pct") or 0.0),
                2,
            ),
            "mehrwert_scalar_pct": round(
                float(k.get("rendite_pct") or 0.0)
                - float(
                    kandidat["holdout"].get("kaufen_halten_gedeckelt_pct") or 0.0
                ),
                2,
            ),
            "mehrwert_zeitgleich_pct": round(
                float(k.get("rendite_pct") or 0.0) - zeitgleich["rendite_pct"],
                2,
            ),
        },
        "bootstrap": boot,
    }


def _kandidaten_fuer_lauf(
    bericht: dict[str, Any],
    attribution: dict[str, Any],
) -> list[dict[str, Any]]:
    """Gedeckelte Gewinner plus die Kandidaten, die nur am rohen K&H scheitern."""
    schluessel = {
        (e["strategie"], e["symbol"])
        for e in bericht["kandidaten"]
        if mit_holdout(e)
        and float(
            e["holdout"].get("mehrwert_gegen_kaufen_halten_gedeckelt_pct") or 0.0
        )
        > 0
    }
    schluessel |= {
        (e["strategie"], e["symbol"]) for e in attribution["nur_kh"]
    }
    return [
        e
        for e in bericht["kandidaten"]
        if (e["strategie"], e["symbol"]) in schluessel and mit_holdout(e)
    ]


def analysiere_lauf(
    lauf: dict[str, Any],
    *,
    bootstrap_laeufe: int,
    seed: int,
) -> dict[str, Any]:
    pfad = ROOT / lauf["pfad"]
    bericht = json.loads(pfad.read_text(encoding="utf-8"))
    attribution = gate_attribution(bericht["kandidaten"])
    cfg = h1_config(
        str(CONFIG),
        positionsdeckel_pct=float(lauf["deckel"]),
        risiko_pct=float(lauf["risiko"]),
    )
    grenzen = RisikoGrenzen.aus_config(cfg)
    strategie_map = strategien(cfg, zeitrahmen="H1")
    daten: dict[str, pd.DataFrame] = {}
    gewinner: list[dict[str, Any]] = []
    for nummer, kandidat in enumerate(_kandidaten_fuer_lauf(bericht, attribution)):
        symbol = kandidat["symbol"]
        if symbol not in daten:
            daten[symbol] = lade(finde_datei(H1_ORDNER, symbol))
        strategie = strategie_map.get(kandidat["strategie"])
        if strategie is None:
            raise RuntimeError(f"Strategie fehlt: {kandidat['strategie']}")
        gewinner.append(
            analysiere_kandidat(
                daten[symbol],
                kandidat,
                cfg,
                grenzen,
                strategie,
                bootstrap_laeufe=bootstrap_laeufe,
                seed=seed + nummer,
            )
        )
    return {
        "key": lauf["key"],
        "titel": lauf["titel"],
        "quelle": lauf["pfad"],
        "positionsdeckel_pct": float(lauf["deckel"]),
        "risiko_pct": float(lauf["risiko"]),
        "kandidaten": len(bericht["kandidaten"]),
        "gate_attribution": attribution,
        "gewinner": gewinner,
    }


def analysiere(
    *,
    bootstrap_laeufe: int = BOOTSTRAP_STANDARD,
    seed: int = SEED_STANDARD,
) -> dict[str, Any]:
    laeufe = [
        analysiere_lauf(lauf, bootstrap_laeufe=bootstrap_laeufe, seed=seed)
        for lauf in LAEUFE
    ]
    return {
        "schema": "gewinner-belastbarkeit/1",
        "stand": pd.Timestamp.now(tz="Europe/Zurich").isoformat(timespec="seconds"),
        "methode": {
            "gate_attribution": "Richter-Gründe aus den drei Berichten, je Kandidat ohne Doppelzählung.",
            "zeitgleich": "Marktrendite in denselben Marktphasen; Einstieg Open, Signal-Ausstieg Open, sonst Close; Deckel je Bar; ohne Kosten.",
            "bootstrap": f"{bootstrap_laeufe} Resamples der Trades mit fester Seed.",
            "sharpe": "Jahresbasis der H1-Konfiguration; Drawdown aus der Kapitalkurve.",
            "hinweis": "Explorativ: Die Holdouts der 8 Symbole sind verbraucht; kein neues Urteil.",
        },
        "bootstrap_laeufe": bootstrap_laeufe,
        "seed": seed,
        "laeufe": laeufe,
    }


def _zahl(wert: Any, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    x = float(wert)
    if abs(x) < 0.005:
        x = 0.0
    return f"{x:.{stellen}f}"


def _pp(wert: Any) -> str:
    text = _zahl(wert)
    return text if text == "–" or text.startswith("-") else f"+{text}"


def _tabelle_gewinner(lauf: dict[str, Any]) -> list[str]:
    zeilen = [
        "| Kandidat | Status | Holdout | K&H roh | K&H skalar | K&H zeitgleich | "
        "Mehrwert zeitgleich | Trades | Sharpe | max DD | max DD zeitgleich | "
        "Bootstrap Mehrwert |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for e in lauf["gewinner"]:
        h = e["holdout"]
        boot = e["bootstrap"]
        ci = boot.get("ci_mehrwert_pct")
        boot_text = (
            f"{_zahl(boot.get('mittel_mehrwert_pct'))} "
            f"[{_zahl(ci[0])}; {_zahl(ci[1])}]"
            if ci
            else "–"
        )
        status = "Gewinner" if (h["mehrwert_scalar_pct"] or 0) > 0 else "Near-Miss"
        if e["gate_set"] == ["kh"] and status == "Gewinner":
            status = "Gewinner, nur K&H"
        zeilen.append(
            f"| `{e['strategie']}`/{e['symbol']} | {status} | "
            f"{_zahl(h['rendite_pct'])} % | "
            f"{_zahl(h['kaufen_halten_pct'])} % | "
            f"{_zahl(h['kaufen_halten_gedeckelt_pct'])} % | "
            f"{_zahl(h['zeitgleich_pct'])} % | "
            f"{_pp(h['mehrwert_zeitgleich_pct'])} pp | "
            f"{h['trades']} | {_zahl(h['sharpe'])} | "
            f"{_zahl(h['max_drawdown_pct'])} % | "
            f"{_zahl(h['zeitgleich_max_drawdown_pct'])} % | {boot_text} |"
        )
    return zeilen


def _tabelle_gates(lauf: dict[str, Any]) -> list[str]:
    attribution = lauf["gate_attribution"]
    zeilen = [
        "| Gate | Kandidaten mit Verletzung |",
        "|---|---:|",
    ]
    for gate, anzahl in attribution["fehlschlaege"].items():
        if gate == "sonstiges":
            continue
        zeilen.append(f"| {GATE_LABEL.get(gate, gate)} | {anzahl} |")
    zeilen.append(f"| Sonstiges | {attribution.get('sonstiges', 0)} |")
    return zeilen


def markdown(bericht: dict[str, Any]) -> str:
    zeilen = [
        "# Belastbarkeitsprüfung der Gewinner",
        "",
        f"**Stand:** {bericht['stand']}. **Explorativ.** Die Holdouts der 8 "
        "Symbole sind verbraucht. Die Prüfung öffnet keinen neuen Holdout, "
        "ändert keine Richter-Regel und ist kein neues Urteil.",
        "",
        "## Methode",
        "",
        "- **Gate-Attribution:** Gründe aus den drei Berichten, je Kandidat "
        "ohne Doppelzählung.",
        "- **Zeitgleiche Referenz:** Marktrendite in genau den Marktphasen der "
        "Strategie. Einstieg zum Open, Ausstieg bei Signal zum Open, sonst zum "
        "Close. Der Deckel wirkt je Bar. Kosten sind wie in allen K&H-Referenzen "
        "nicht enthalten.",
        "- **Trade-Bootstrap:** Resamples der Trades; der Anteil der Resamples "
        f"mit Mittelwert ≤ 0 ist ein Mass für die Unsicherheit ({bericht['bootstrap_laeufe']} "
        "Läufe, fester Seed).",
        "- **Sharpe/Drawdown:** dieselbe H1-Jahresbasis und dieselbe "
        "Drawdown-Funktion wie im Richter.",
        "",
    ]
    for lauf in bericht["laeufe"]:
        zeilen += [
            f"## {lauf['titel']}",
            "",
            f"Quelle: `{lauf['quelle']}`. Kandidaten: {lauf['kandidaten']}, "
            f"mit Holdout: {lauf['gate_attribution']['mit_holdout']}.",
            "",
            "### Gate-Attribution",
            "",
        ]
        zeilen += _tabelle_gates(lauf)
        zeilen += [
            "",
            f"Genau ein Gate verletzen: "
            f"{len(lauf['gate_attribution']['genau_ein_gate'])} Kandidaten. "
            f"Nur am rohen K&H scheitern: "
            f"{len(lauf['gate_attribution']['nur_kh'])}.",
            "",
            "### Kandidaten und zeitgleiche Referenz",
            "",
            "Die Tabelle enthält die gedeckelten Gewinner und die Near-Misses, "
            "die nur am rohen K&H scheitern.",
            "",
        ]
        zeilen += _tabelle_gewinner(lauf)
        zeilen += [""]
    zeilen += [
        "## Grenzen",
        "",
        "- Die zeitgleiche Referenz ist eine Näherung: Sie kauft am Open des "
        "Einstiegsbars und verkauft am Open oder Close des Ausstiegsbars. Ein "
        "Stop innerhalb der Kerze wird über den Close angenähert.",
        "- Der Bootstrap zeigt die Streuung der Trades, nicht die Streuung "
        "eines neuen Holdouts.",
        "- Die Prüfung wählt keine Kandidaten aus und ändert keine Schwelle.",
        "",
        "## Reproduktion",
        "",
        "```bash",
        "PYTHONUTF8=1 .venv/Scripts/python.exe scripts/gewinner_belastbarkeit.py",
        "```",
        "",
    ]
    return "\n".join(zeilen)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ausgabe",
        default="artifacts/gewinner-belastbarkeit",
        help="Zielordner für JSON und Markdown",
    )
    parser.add_argument(
        "--bootstrap",
        type=int,
        default=BOOTSTRAP_STANDARD,
        help="Anzahl Bootstrap-Resamples je Kandidat",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=SEED_STANDARD,
        help="Seed für den Bootstrap",
    )
    args = parser.parse_args(argv)
    bericht = analysiere(bootstrap_laeufe=args.bootstrap, seed=args.seed)
    ziel = ROOT / args.ausgabe
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / "gewinner-belastbarkeit.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (ziel / "gewinner-belastbarkeit.md").write_text(
        markdown(bericht) + "\n", encoding="utf-8"
    )
    for lauf in bericht["laeufe"]:
        gewinner = lauf["gewinner"]
        gewonnen = sum(
            1
            for e in gewinner
            if (e["holdout"]["mehrwert_scalar_pct"] or 0) > 0
        )
        near = len(gewinner) - gewonnen
        zeitgleich = sum(
            1 for e in gewinner if (e["holdout"]["mehrwert_zeitgleich_pct"] or 0) > 0
        )
        print(
            f"{lauf['key']}: {gewonnen} Gewinner"
            + (f" + {near} Near-Misses" if near else "")
            + f", {zeitgleich} von {len(gewinner)} Zeilen gegen die zeitgleiche Referenz"
        )
    print(f"Geschrieben: {ziel / 'gewinner-belastbarkeit.json'} und .md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
