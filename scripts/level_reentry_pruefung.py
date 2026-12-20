"""Prüft den Kandidaten ``level_reentry`` mit echten H1-Kerzen am Richter.

Der Lauf liest standardmässig die manifestgebundene UTC-Datenversion
(``prepared/h1-utc`` aus ``config/stufe1-utc.toml``), baut die Konfiguration
für H1 und ruft dieselben Funktionen wie der Strategie-Bericht auf:
Walk-Forward, versiegelter Holdout, Robustheit, Zufallsvergleich und den
Kostentest mit 1×, 2×, 4× und 8× Kosten. Die Richter-Regeln, Schwellen und das
Parameterraster werden nicht verändert. Explizite alte Pfade ohne Manifest
bleiben für den eingefrorenen Altbestand lesbar.

Der Bericht landet als JSON und Markdown im Ausgabeordner. Das Skript committet
nichts und ändert keine Datenbank des Projekts: Die Holdout-Öffnungen werden in
eine temporäre SQLite-Datei protokolliert, die danach verschwindet.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import stufe1_datenversion as dv  # noqa: E402

from orakel.config import Config, RisikoGrenzen, load_config
from orakel.evidenz import fingerabdruck_aus_df
from orakel.holdout import HoldoutProtokoll
from orakel.kern.db import Facts, jetzt
from orakel.kern.judge import beurteile_walk_forward, pruefe_holdout
from orakel.kern.strategies import Strategie, strategien
from orakel.strategiebericht import (
    _kosten_stress,
    mehrwert_pct,
    skaliere_kaufen_halten_nur_deckel_pct,
    skaliere_kaufen_halten_pct,
)

SYMBOLE = ["AAPL", "IWM", "AMZN", "INTC", "CSCO", "AMD", "JPM", "KO"]
KENNZAHLEN = (
    "trades", "netto", "rendite_pct", "profit_factor", "sharpe", "max_drawdown_pct",
    "gebuehren", "kosten_anteil_pct", "erwartungswert", "avg_halte_bars",
    "zeit_im_markt_pct",
)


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


def _finde_datei_alt(ordner: Path, symbol: str) -> Path:
    treffer = sorted(Path(ordner).rglob(f"{symbol}.csv.gz"))
    if not treffer:
        raise SystemExit(f"Keine H1-Datei für {symbol} unter {ordner}")
    return treffer[0]


def finde_datei(ordner: Path, symbol: str) -> Path:
    """Findet eine Seite-A-Datei gebunden; alte Ordner ohne Manifest bleiben lesbar."""
    return dv.finde_datei_mit_fallback(Path(ordner), symbol, _finde_datei_alt)


def _lade_alt(df_pfad: Path) -> pd.DataFrame:
    df = pd.read_csv(df_pfad)
    df = df.rename(columns={"tick_volume": "volume"})
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    spalten = ["ts", "open", "high", "low", "close", "volume"]
    if "spread" in df.columns:
        df["spread"] = pd.to_numeric(df["spread"], errors="coerce").fillna(0.0)
        spalten.append("spread")
    df = df[spalten]
    df = df.dropna().drop_duplicates(subset="ts", keep="last")
    return df.sort_values("ts").reset_index(drop=True)


def lade(df_pfad: Path) -> pd.DataFrame:
    """Lädt H1-Kerzen und behält den Spread.

    Die manifestgebundene UTC-Datei wird über den zentralen Loader vollständig
    geprüft. Der Loader wird auch vom H1-Strategiensatz genutzt; dort braucht
    ``hvn_absorption`` die Spread-Spalte. Ohne Spread bleiben die übrigen
    Strategien unverändert. Alte Pfade ohne Manifest nutzen den bisherigen Weg.
    """
    return dv.lade_mit_fallback(Path(df_pfad), _lade_alt, mit_spread=True)


def kennzahlen_teil(k: dict[str, Any]) -> dict[str, Any]:
    return {name: k.get(name) for name in KENNZAHLEN}


def pruefe_symbol(
    df: pd.DataFrame, symbol: str, strategie: Strategie, cfg: Config,
    grenzen: RisikoGrenzen, protokoll: HoldoutProtokoll,
) -> dict[str, Any]:
    u = beurteile_walk_forward(df, symbol, strategie, cfg, grenzen)
    pruefe_holdout(u, df, strategie, cfg, grenzen, protokoll=protokoll)
    stress = _kosten_stress(df, u, strategie, cfg, grenzen)
    holdout = dict(u.holdout or {})
    ho_k = dict(holdout.get("kennzahlen") or {})
    deckel = float(cfg["risiko"]["max_position_pct"])
    ho_benchmark = holdout.get("kaufen_halten_pct")
    ho_benchmark_nur_deckel = skaliere_kaufen_halten_nur_deckel_pct(
        ho_benchmark, positionsdeckel_pct=deckel,
    )
    ho_benchmark_gedeckelt = skaliere_kaufen_halten_pct(
        ho_benchmark, positionsdeckel_pct=deckel,
        zeit_im_markt_pct=ho_k.get("zeit_im_markt_pct"),
    )
    return {
        "symbol": symbol,
        "kerzen": len(df),
        "von": str(df["ts"].iloc[0])[:19],
        "bis": str(df["ts"].iloc[-1])[:19],
        "parameter": u.parameter,
        "urteil": u.urteil,
        "gruende": list(u.gruende),
        "erfuellt": list(u.erfuellt),
        "walk_forward": kennzahlen_teil(u.out_of_sample),
        "walk_forward_fenster_bestanden_pct": (
            None if u.walk_forward_bestanden is None
            else round(float(u.walk_forward_bestanden) * 100, 0)
        ),
        "walk_forward_fenster": list(u.walk_forward_folds or []),
        "holdout": {
            "zeitraum": {"von": holdout.get("von", u.holdout_ab), "bis": holdout.get("bis", "")},
            "kennzahlen": kennzahlen_teil(ho_k),
            "kaufen_halten_pct": ho_benchmark,
            "kaufen_halten_nur_deckel_pct": ho_benchmark_nur_deckel,
            "kaufen_halten_gedeckelt_pct": ho_benchmark_gedeckelt,
            "mehrwert_gegen_kaufen_halten_pct": mehrwert_pct(
                ho_k.get("rendite_pct"), ho_benchmark
            ),
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": mehrwert_pct(
                ho_k.get("rendite_pct"), ho_benchmark_nur_deckel
            ),
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": mehrwert_pct(
                ho_k.get("rendite_pct"), ho_benchmark_gedeckelt
            ),
            "bestanden": holdout.get("bestanden"),
            "gruende": list(holdout.get("gruende") or []),
        },
        "robustheit_anteil": u.robustheit_anteil,
        "zufall_p_wert": u.zufall_p_wert,
        "monte_carlo_dd_p95": u.monte_carlo_dd_p95,
        "kosten_stress": stress,
    }


def _zahl(wert: Any, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    return f"{float(wert):.{stellen}f}"


def rendere_markdown(bericht: dict[str, Any]) -> str:
    z = bericht["zusammenfassung"]
    zeilen = [
        "# Level-Wiedereinstieg: Prüfung am Richter",
        "",
        f"Strategie `{bericht['strategie']}` · Zeitrahmen **H1** · "
        f"Quelle: {bericht['datenquelle']} · Stand {bericht['stand']}",
        "",
        f"Geprüft: **{z['kandidaten']}** Kandidaten auf {z['symbole']} Symbolen. "
        f"Bestanden: **{z['bestanden']}**, abgelehnt: **{z['abgelehnt']}**, "
        f"ohne Parameter: **{z['ohne_parameter']}**. Besser als Kaufen und "
        f"Halten: **{z['schlaegt_kaufen_halten']}** roh, "
        f"**{z['schlaegt_kaufen_halten_nur_deckel']}** nur mit Deckel, "
        f"**{z['schlaegt_kaufen_halten_gedeckelt']}** mit Deckel und Marktzeit. "
        f"Bei 8× Kosten bleibt der "
        f"Holdout bei **{z['achtfach_holdout_positiv']}** Kandidaten positiv.",
        "",
        "## Regeln",
        "",
        "- Level unten: tiefstes Tief der letzten N Kerzen vor der Kerze.",
        "- Einstieg: Kerze berührt das Level und schliesst wieder darüber.",
        "- Stop: unter dem tiefsten Tief der Einstiegskerze, minus 0,1 %.",
        "- Ziel: höchstes Hoch der letzten N Kerzen beim Einstieg; Ausstieg, sobald "
        "eine Kerze darauf oder darüber schliesst.",
        "- Nach einem Stop oder einem Bruch des Levels ist der nächste Einstieg erst "
        "an einem anderen Level erlaubt, mindestens 1 ATR entfernt.",
        "",
        "## Ergebnisse",
        "",
        "| Symbol | Kerzen | Parameter | WF Trades | WF Netto % | WF PF | WF max DD % | "
        "Holdout Trades | Holdout Netto % | Holdout PF | K&H % | "
        "K&H nur Deckel % | K&H gedeckelt % | Mehrwert gedeckelt pp | Urteil |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for e in bericht["kandidaten"]:
        wf = e["walk_forward"]
        ho = e["holdout"]["kennzahlen"]
        parameter = ", ".join(f"{k}={v}" for k, v in sorted((e["parameter"] or {}).items())) or "–"
        zeilen.append(
            f"| {e['symbol']} | {e['kerzen']} | {parameter} | "
            f"{int(wf.get('trades') or 0)} | {_zahl(wf.get('rendite_pct'))} | "
            f"{_zahl(wf.get('profit_factor'))} | {_zahl(wf.get('max_drawdown_pct'))} | "
            f"{int(ho.get('trades') or 0)} | {_zahl(ho.get('rendite_pct'))} | "
            f"{_zahl(ho.get('profit_factor'))} | "
            f"{_zahl(e['holdout'].get('kaufen_halten_pct'))} | "
            f"{_zahl(e['holdout'].get('kaufen_halten_nur_deckel_pct'))} | "
            f"{_zahl(e['holdout'].get('kaufen_halten_gedeckelt_pct'))} | "
            f"{_zahl(e['holdout'].get('mehrwert_gegen_kaufen_halten_gedeckelt_pct'))} | "
            f"{e['urteil']} |"
        )
    zeilen += [
        "",
        "«K&H %» ist die rohe Marktrendite mit 100 % Kapital. «K&H nur Deckel %» "
        "skaliert sie mit dem Positionsdeckel, «K&H gedeckelt %» zusätzlich mit "
        "der Zeit im Markt. Der Abstand der beiden zeigt, wie viel ein Vorsprung "
        "aus weniger Exposure und wie viel aus Marktzeit kommt. Nur bei negativer "
        "Marktrendite kann ein Kandidat die reine Deckel-Referenz schlagen und "
        "die gedeckelte verfehlen; dann kommt der Vorsprung aus der Marktzeit. "
        "Das Richter-Gate nutzt weiter die rohe Zahl.",
        "",
    ]
    zeilen += [
        "",
        "## Kostentest",
        "",
        "Dieselben Testfenster und derselbe Holdout mit 1×, 2×, 4× und 8× Kosten. "
        "Die Parameter stammen aus der Wahl zu Ist-Kosten.",
        "",
        "| Symbol | Faktor | WF Trades | WF Netto % | WF PF | Holdout Trades | "
        "Holdout Netto % | Holdout PF |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for e in bericht["kandidaten"]:
        for stufe in e.get("kosten_stress") or []:
            wf = stufe.get("walk_forward") or {}
            ho = stufe.get("holdout") or {}
            zeilen.append(
                f"| {e['symbol']} | {float(stufe['faktor']):.0f}× | "
                f"{int(wf.get('trades') or 0)} | {_zahl(wf.get('rendite_pct'))} | "
                f"{_zahl(wf.get('profit_factor'))} | {int(ho.get('trades') or 0)} | "
                f"{_zahl(ho.get('rendite_pct'))} | {_zahl(ho.get('profit_factor'))} |"
            )
    zeilen += ["", "## Urteile und Gründe", ""]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["urteil"] != "bestanden", x["symbol"])):
        zeilen.append(f"### {e['symbol']} · {e['urteil']}")
        zeilen.append("")
        zeilen.extend(f"- {grund}" for grund in (e["gruende"] or ["Keine Ablehnungsgründe."]))
        zeilen.append("")
    zeilen += [
        "## Grenzen",
        "",
        "- Order-Flow-Absorption ist mit Kerzen nicht messbar. Die Bestätigung ist "
        "der Schluss über dem Level; ein Orderbuch wird nicht nachgebildet.",
        "- Das Ziel wird über den Schlusskurs erkannt und zur folgenden Eröffnung "
        "verkauft, nicht als Limitorder im Bar.",
        "- Die Strategie ist wie `h1_retest` an H1 gebunden und im Paper-Takt (M15) "
        "nicht aktiv.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument(
        "--daten", default=None,
        help="Standard: gebundener UTC-Datenordner aus config/stufe1-utc.toml",
    )
    parser.add_argument(
        "--symbol", nargs="*", default=None,
        help="Symbole aus Seite A; Standard im UTC-Betrieb: erforderlich",
    )
    parser.add_argument("--ausgabe", default="artifacts/level-reentry-utc")
    args = parser.parse_args()

    standard_modus = args.daten is None
    if standard_modus:
        ordner = Path(dv.standard_daten_ordner_text())
        if not ordner.is_absolute():
            ordner = ROOT / ordner
    else:
        ordner = Path(args.daten)
    gebunden = (ordner / dv.MANIFEST_NAME).is_file()
    if standard_modus and not gebunden:
        raise SystemExit(
            "Gebundenes UTC-Umrechnungsmanifest fehlt im Standardordner: "
            f"{ordner / dv.MANIFEST_NAME}; der Altmodus braucht einen "
            "ausdrücklichen alten --daten-Pfad"
        )
    if args.symbol is None:
        if gebunden:
            raise SystemExit(
                "--symbol braucht mindestens ein Symbol aus Seite A der "
                "gebundenen UTC-Datenversion; die alten Standardsymbole sind "
                "nicht Teil dieser Seite A"
            )
        args.symbol = list(SYMBOLE)

    cfg = h1_config(args.config)
    if "level_reentry" not in strategien(cfg):
        raise SystemExit("Strategie level_reentry ist im H1-Raster nicht registriert")
    strategie = strategien(cfg)["level_reentry"]
    grenzen = RisikoGrenzen.aus_config(cfg)
    mindestens = int(cfg["daten"]["min_kerzen"])

    daten = {symbol: lade(finde_datei(ordner, symbol)) for symbol in args.symbol}
    daten = {symbol: df for symbol, df in daten.items() if len(df) >= mindestens}
    if not daten:
        raise SystemExit(f"Keine H1-Reihe mit mindestens {mindestens} Kerzen")

    with tempfile.TemporaryDirectory(prefix="level-reentry-db-") as tmp:
        db = Facts(Path(tmp) / "holdout.db")
        protokoll = HoldoutProtokoll(
            db, jetzt(), "bericht",
            {symbol: fingerabdruck_aus_df(df, symbol, "H1") for symbol, df in daten.items()},
        )
        kandidaten = []
        for symbol in sorted(daten):
            print(f"prüfe {symbol} …", flush=True)
            kandidaten.append(
                pruefe_symbol(daten[symbol], symbol, strategie, cfg, grenzen, protokoll)
            )

    achtfach = 0
    for eintrag in kandidaten:
        for stufe in eintrag.get("kosten_stress") or []:
            if float(stufe.get("faktor", 0)) == 8.0:
                holdout = stufe.get("holdout") or {}
                if int(holdout.get("trades") or 0) > 0 and float(holdout.get("netto") or 0) > 0:
                    achtfach += 1
    schlaegt_roh = sum(
        1 for e in kandidaten
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_pct") is not None
        and float(e["holdout"]["mehrwert_gegen_kaufen_halten_pct"]) > 0
    )
    schlaegt_nur_deckel = sum(
        1 for e in kandidaten
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_nur_deckel_pct") is not None
        and float(e["holdout"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"]) > 0
    )
    schlaegt_gedeckelt = sum(
        1 for e in kandidaten
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_gedeckelt_pct") is not None
        and float(e["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"]) > 0
    )
    bericht: dict[str, Any] = {
        "schema": "level-reentry-pruefung.v1",
        "strategie": strategie.name,
        "beschreibung": strategie.beschreibung,
        "zeitrahmen": "H1",
        "datenversion": "utc" if gebunden else "alt",
        "stand": jetzt(),
        "datenquelle": f"{ordner} (Stufe-1-Aufbereitung, echte H1-Kerzen)",
        "parameter_raster": list(strategie.grid),
        "symbole": sorted(daten),
        "zusammenfassung": {
            "kandidaten": len(kandidaten),
            "symbole": len(daten),
            "bestanden": sum(1 for e in kandidaten if e["urteil"] == "bestanden"),
            "abgelehnt": sum(1 for e in kandidaten if e["urteil"] == "abgelehnt"),
            "ohne_parameter": sum(
                1 for e in kandidaten if e["urteil"] not in ("bestanden", "abgelehnt")
            ),
            "achtfach_holdout_positiv": achtfach,
            "schlaegt_kaufen_halten": schlaegt_roh,
            "schlaegt_kaufen_halten_nur_deckel": schlaegt_nur_deckel,
            "schlaegt_kaufen_halten_gedeckelt": schlaegt_gedeckelt,
            "walk_forward_trades": sum(
                int(e["walk_forward"].get("trades") or 0) for e in kandidaten
            ),
        },
        "kandidaten": kandidaten,
    }

    ziel = Path(args.ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    json_pfad = ziel / "level-reentry-pruefung.json"
    md_pfad = ziel / "level-reentry-pruefung.md"
    json_pfad.write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_pfad.write_text(rendere_markdown(bericht) + "\n", encoding="utf-8")
    z: dict[str, Any] = bericht["zusammenfassung"]
    print(
        f"Fertig: {z['kandidaten']} Kandidaten · bestanden {z['bestanden']} · "
        f"abgelehnt {z['abgelehnt']} · ohne Parameter {z['ohne_parameter']} · "
        f"besser als K&H {z['schlaegt_kaufen_halten']} roh / "
        f"{z['schlaegt_kaufen_halten_nur_deckel']} nur Deckel / "
        f"{z['schlaegt_kaufen_halten_gedeckelt']} gedeckelt"
    )
    print(f"Geschrieben: {json_pfad} und {md_pfad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
