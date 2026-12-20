"""Vergleicht den Positionsdeckel bei festen Parametern aus dem 20-%-Lauf.

Die Studie «ohne Deckel» hat die Parameter unter 100 % Deckel neu gewählt. Damit
liess sich nicht trennen, wie viel des Unterschieds von der Grösse und wie viel
von der Parameterwahl kommt. Dieses Skript hält die Parameter fest: Es liest je
Walk-Forward-Fenster und für den Holdout genau die Wahl aus dem 20-%-Bericht und
rechnet dieselben Kerzen, dieselben Fenster und dieselben Parameter einmal mit
20 % und einmal mit 100 % Deckel. Einzige Änderung ist ``max_position_pct``.

Zusätzlich vergleicht der Lauf beide Deckel mit dem Bericht, der die Parameter
unter 100 % neu gewählt hat. So steht die Aussage «die Neuwahl ändert wenig» im
Bericht und nicht nur in der Dokumentation.

Das Skript wählt nichts neu, ändert ``config.toml`` nicht und schreibt keine
Datenbank des Projekts. Es schreibt nur JSON und Markdown in den Ausgabeordner.
Der Lauf ist eine Studie und keine Handelsfreigabe; ``order_freigabe`` bleibt
``false``. Stimmt die 20-%-Seite nicht mit dem Quellbericht überein, bricht das
Skript ab, statt einen unvergleichbaren Bericht zu schreiben.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from level_reentry_pruefung import (  # noqa: E402
    finde_datei as _finde_datei_alt,
    h1_config,
    lade as _lade_alt,
)
import stufe1_datenversion as dv  # noqa: E402


def finde_datei(ordner: Path, symbol: str) -> Path:
    """UTC-gebundene Suche mit Fallback für alte Pfade ohne Manifest."""
    return dv.finde_datei_mit_fallback(ordner, symbol, _finde_datei_alt)


def lade(df_pfad: Path) -> pd.DataFrame:
    """UTC-gebundener Loader mit Fallback für alte Dateien ohne Manifest."""
    return dv.lade_mit_fallback(df_pfad, _lade_alt, mit_spread=True)

from orakel.config import Config, RisikoGrenzen  # noqa: E402
from orakel.kern.backtest import BacktestErgebnis, backtest  # noqa: E402
from orakel.kern.db import jetzt  # noqa: E402
from orakel.kern.judge import _aggregiere, aufteilung  # noqa: E402
from orakel.kern.strategies import Strategie, strategien  # noqa: E402
from orakel.strategiebericht import (  # noqa: E402
    skaliere_kaufen_halten_nur_deckel_pct,
    skaliere_kaufen_halten_pct,
)

KENNZAHLEN = (
    "trades", "netto", "rendite_pct", "profit_factor", "sharpe",
    "max_drawdown_pct", "gebuehren", "zeit_im_markt_pct",
)


def kennzahlen_teil(k: dict[str, Any]) -> dict[str, Any]:
    return {name: k.get(name) for name in KENNZAHLEN}


def _zeiten(trades: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    return [(t["einstieg"], t["ausstieg"], t["grund"]) for t in trades]


def holdout_lauf(
    df: pd.DataFrame, strategie: Strategie, parameter: dict[str, Any],
    cfg: Config, grenzen: RisikoGrenzen, dev_n: int, symbol: str,
) -> BacktestErgebnis:
    """Holdout mit festem Parameter; dieselbe Rechnung wie im Richter."""
    return backtest(
        df, strategie.signale(df, parameter), cfg, grenzen,
        start=dev_n, ende=len(df), symbol=symbol,
    )


def walk_forward_lauf(
    df: pd.DataFrame, strategie: Strategie, parameter_je_fenster: list[dict[str, Any]],
    cfg: Config, grenzen: RisikoGrenzen, grenzen_idx: list[int], symbol: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Testfenster mit je einem festen Parameter; Aggregation wie im Richter.

    Ein Fenster ohne Parameter bleibt ohne Trade. Diese Entscheidung stammt aus
    dem 20-%-Lauf und gilt deshalb bei beiden Deckeln gleich.
    """
    if len(parameter_je_fenster) != len(grenzen_idx) - 1:
        raise SystemExit(
            f"{strategie.name}/{symbol}: {len(parameter_je_fenster)} Parameter "
            f"zu {len(grenzen_idx) - 1} Fenstern"
        )
    ergebnisse: list[BacktestErgebnis] = []
    for (von, bis), parameter in zip(
        zip(grenzen_idx, grenzen_idx[1:]), parameter_je_fenster,
    ):
        if not parameter:
            continue
        prefix = df.iloc[:bis].reset_index(drop=True)
        ergebnisse.append(
            backtest(
                prefix, strategie.signale(prefix, parameter), cfg, grenzen,
                start=von, ende=bis, symbol=symbol,
            )
        )
    trades, _kapital, _kurve, k = _aggregiere(ergebnisse, cfg)
    return k, trades


def _zahl(wert: Any, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    return f"{float(wert):.{stellen}f}"


def _parameter(parameter: dict[str, Any] | None) -> str:
    if not parameter:
        return "–"
    return ", ".join(f"{k}={v}" for k, v in sorted(parameter.items()))


def _mittel(werte: list[float]) -> float | None:
    return round(statistics.mean(werte), 2) if werte else None


def holdout_referenzen(
    benchmark_pct: float, *, deckel_pct: float, zeit_im_markt_pct: Any,
) -> dict[str, float | None]:
    """Die drei K&H-Referenzen für einen Holdout-Lauf."""
    return {
        "kaufen_halten_pct": benchmark_pct,
        "kaufen_halten_nur_deckel_pct": skaliere_kaufen_halten_nur_deckel_pct(
            benchmark_pct, positionsdeckel_pct=deckel_pct,
        ),
        "kaufen_halten_gedeckelt_pct": skaliere_kaufen_halten_pct(
            benchmark_pct, positionsdeckel_pct=deckel_pct,
            zeit_im_markt_pct=zeit_im_markt_pct,
        ),
    }


def schlaegt_referenz(
    eintraege: list[dict[str, Any]], schluessel: str, feld: str,
) -> int:
    """Zählt Kandidaten, deren Holdout-Rendite über einer Referenz liegt."""
    anzahl = 0
    for eintrag in eintraege:
        teil = eintrag["holdout"][schluessel]
        rendite = teil.get("rendite_pct")
        marke = teil.get(feld)
        if rendite is None or marke is None:
            continue
        if float(rendite) > float(marke):
            anzahl += 1
    return anzahl


def vergleich_neuwahl(
    eintraege: list[dict[str, Any]], quelle: dict[str, Any],
    neuwahl: dict[str, Any], pfad: Path, k100: str,
) -> dict[str, Any]:
    """Stellt die feste Wahl der Neuwahl unter demselben Deckel gegenüber."""
    fix = {(e["strategie"], e["symbol"]): e for e in eintraege}
    alt = {(e["strategie"], e["symbol"]): e for e in quelle["kandidaten"]}
    neu = {(e["strategie"], e["symbol"]): e for e in neuwahl["kandidaten"]}

    paare: list[tuple[tuple[str, str], float, float, dict[str, Any]]] = []
    for schluessel, eintrag in fix.items():
        gegner = neu.get(schluessel)
        if gegner is None:
            continue
        rendite_neu = gegner["holdout"]["kennzahlen"].get("rendite_pct")
        rendite_fix = eintrag["holdout"][k100].get("rendite_pct")
        if rendite_neu is None or rendite_fix is None:
            continue
        paare.append(
            (schluessel, float(rendite_fix), float(rendite_neu), gegner),
        )

    abweichungen = []
    for schluessel, _fix, _neu, gegner in paare:
        vorher = alt.get(schluessel, {}).get("parameter") or {}
        nachher = gegner.get("parameter") or {}
        if vorher != nachher:
            abweichungen.append({
                "strategie": schluessel[0],
                "symbol": schluessel[1],
                "parameter_20": vorher,
                "parameter_100": nachher,
                "rendite_fix": next(
                    e["holdout"][k100]["rendite_pct"]
                    for e in eintraege
                    if (e["strategie"], e["symbol"]) == schluessel
                ),
                "rendite_neuwahl": gegner["holdout"]["kennzahlen"].get("rendite_pct"),
            })

    nur_neuwahl = []
    for schluessel, gegner in neu.items():
        wenn = alt.get(schluessel)
        if wenn is None or wenn.get("parameter") or not gegner.get("parameter"):
            continue
        nur_neuwahl.append({
            "strategie": schluessel[0],
            "symbol": schluessel[1],
            "parameter": gegner["parameter"],
            "rendite_pct": gegner["holdout"]["kennzahlen"].get("rendite_pct"),
            "kaufen_halten_pct": gegner["holdout"].get("kaufen_halten_pct"),
        })

    return {
        "quelle": str(pfad),
        "positionsdeckel_pct": float(neuwahl["positionsdeckel_pct"]),
        "paare": len(paare),
        "gleich": sum(1 for _s, a, b, _g in paare if a == b),
        "fix_besser": sum(1 for _s, a, b, _g in paare if a > b),
        "neuwahl_besser": sum(1 for _s, a, b, _g in paare if b > a),
        "rendite_mittel_fix": _mittel([a for _s, a, _b, _g in paare]),
        "rendite_mittel_neuwahl": _mittel([b for _s, _a, b, _g in paare]),
        "dd_mittel_fix": _mittel([
            float(e["holdout"][k100]["max_drawdown_pct"] or 0.0)
            for e in eintraege
            if (e["strategie"], e["symbol"]) in {p[0] for p in paare}
        ]),
        "dd_mittel_neuwahl": _mittel([
            float(g["holdout"]["kennzahlen"].get("max_drawdown_pct") or 0.0)
            for _s, _a, _b, g in paare
        ]),
        "schlaegt_kh_fix": sum(
            1 for s, a, _b, _g in paare
            if a > float(fix[s]["kaufen_halten_pct"])
        ),
        "schlaegt_kh_neuwahl": sum(
            1 for _s, _a, b, g in paare
            if b > float(g["holdout"].get("kaufen_halten_pct") or 0.0)
        ),
        "abweichungen": abweichungen,
        "nur_neuwahl": nur_neuwahl,
    }


def rendere_markdown(bericht: dict[str, Any]) -> str:
    z = bericht["zusammenfassung"]
    deckel = bericht["deckel"]
    k20, k100 = deckel["namen"]
    d20 = f"{float(deckel['quelle']):.0f} %"
    d100 = f"{float(deckel['vergleich']):.0f} %"
    zeilen = [
        "# Positionsdeckel bei festen Parametern: Studie",
        "",
        f"**Stand:** {bericht['stand'][:10]}. Frage: Wie stark ändert der Deckel "
        "je Position das Ergebnis, wenn die Parameter fest bleiben? Dafür werden "
        "die Parameter aus dem 20-%-Lauf übernommen und dieselben Kerzen mit "
        f"{d100} Deckel neu gerechnet.",
        "",
        "## Aufbau",
        "",
        f"- **Quelle der Parameter:** `{bericht['quelle']}`. Je Kandidat gilt der "
        "Parameter aus dem letzten Trainingsfenster für den Holdout und je "
        "Testfenster der dort gewählte Parameter. Es wird nichts neu gewählt.",
        f"- **Einzige Änderung:** `max_position_pct` steigt von {d20} auf {d100} "
        "in einer temporären Konfiguration.",
        "- **Gleich bleiben:** alle übrigen Grenzen (1 % Risiko je Trade, 10 % "
        "Mindestbargeld, 100 % Brutto-Deckel), die Kosten, die Fenstergrenzen "
        "und der Holdout-Zeitraum.",
        f"- **Verglichen:** {z['kandidaten']} von {z['kandidaten_gesamt']} "
        "Kandidaten. Die übrigen hatten im 20-%-Lauf keinen Parameter und "
        "deshalb keine Grösse, die man hochskalieren könnte.",
        "- **Befehl:** `PYTHONUTF8=1 .venv/Scripts/python.exe "
        "scripts/deckel_festparameter.py`",
        f"- **Ergebnisdateien:** `{bericht['ausgabe']}` (deckel-festparameter.json "
        "und .md), nicht versioniert.",
        "",
        "## Ergebnis",
        "",
        f"- **Holdout-Rendite im Mittel:** {_zahl(z['rendite_mittel'][k20])} % "
        f"bei {d20}, {_zahl(z['rendite_mittel'][k100])} % bei {d100}. Das ist "
        f"ein Mittel über {z['kandidaten']} Kandidaten und damit "
        f"{_zahl(z['faktor'])}-mal so viel.",
        f"- **Besser als Kaufen und Halten:** {z['schlaegt_kh'][k20]} Kandidaten "
        f"bei {d20}, {z['schlaegt_kh'][k100]} bei {d100}.",
        f"- **Besser als die reine Deckel-Referenz (ohne Zeit):** "
        f"{z['schlaegt_kh_nur_deckel'][k20]} bei {d20}, "
        f"{z['schlaegt_kh_nur_deckel'][k100]} bei {d100}. "
        f"**Gedeckelt mit Marktzeit:** {z['schlaegt_kh_gedeckelt'][k20]} "
        f"bei {d20}, {z['schlaegt_kh_gedeckelt'][k100]} bei {d100}.",
        f"- **Drawdown über 10 %:** {z['dd_ueber_10'][k20]} Kandidaten bei {d20}, "
        f"{z['dd_ueber_10'][k100]} bei {d100}.",
        f"- **Gleiche Trades:** Bei {z['gleiche_trades']} von {z['kandidaten']} "
        "Kandidaten sind Einstieg, Ausstieg und Grund in beiden Läufen gleich. "
        "Dann hat nur die Stückzahl variiert.",
        "",
        "### Referenzen für Kaufen und Halten",
        "",
        f"| Referenz | {d20} Deckel | {d100} Deckel |",
        "|---|---:|---:|",
        f"| K&H roh (100 % Kapital) | {z['schlaegt_kh'][k20]} "
        f"| {z['schlaegt_kh'][k100]} |",
        f"| K&H nur Deckel | {z['schlaegt_kh_nur_deckel'][k20]} "
        f"| {z['schlaegt_kh_nur_deckel'][k100]} |",
        f"| K&H gedeckelt (Deckel × Zeit im Markt) "
        f"| {z['schlaegt_kh_gedeckelt'][k20]} "
        f"| {z['schlaegt_kh_gedeckelt'][k100]} |",
        "",
        "Gezählt sind Kandidaten, deren Holdout-Rendite über der Referenz "
        "liegt. Bei 100 % Deckel sind roh und «nur Deckel» gleich. Der "
        "Unterschied zwischen «nur Deckel» und «gedeckelt» ist der Zeitfaktor: "
        "Wer nur die reine Deckel-Referenz schlägt, verdankt den Vorsprung "
        "der geringeren Marktzeit.",
        "",
    ]
    if z["schlaegt_kh"][k100]:
        zeilen += [
            f"### Kandidaten über Kaufen und Halten bei {d100}",
            "",
            "| Strategie | Symbol | Parameter | Holdout % | Kaufen und Halten % "
            "| Mehrwert pp | Trades | max DD % |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
        for e in bericht["kandidaten"]:
            ho = e["holdout"]
            if ho[k100].get("rendite_pct") is None:
                continue
            if float(ho[k100]["rendite_pct"]) <= float(e["kaufen_halten_pct"]):
                continue
            zeilen.append(
                f"| {e['strategie']} | {e['symbol']} | {_parameter(e['parameter'])} "
                f"| {_zahl(ho[k100].get('rendite_pct'))} "
                f"| {_zahl(e['kaufen_halten_pct'])} "
                f"| {_zahl(ho[k100].get('rendite_pct') - e['kaufen_halten_pct'])} "
                f"| {int(ho[k100].get('trades') or 0)} "
                f"| {_zahl(ho[k100].get('max_drawdown_pct'))} |"
            )
        zeilen.append("")
    zeilen += [
        "## Ergebnisse je Strategie",
        "",
        "Die Mittelwerte gelten nur für die Kandidaten mit Parameter; die Zahl "
        "ist je Strategie verschieden. «schlägt K&H» zählt Kandidaten, deren "
        "Holdout-Rendite über Kaufen und Halten im selben Zeitraum liegt.",
        "",
    ]
    for s in z["je_strategie"]:
        eintraege = [
            e for e in bericht["kandidaten"] if e["strategie"] == s["strategie"]
        ]
        zeilen += [
            f"### {s['strategie']}",
            "",
            f"Kandidaten mit Parameter: **{s['kandidaten']}**. "
            f"Holdout-Rendite im Mittel {_zahl(s['rendite_mittel'][k20])} % bei "
            f"{d20} und {_zahl(s['rendite_mittel'][k100])} % bei {d100}. "
            f"Über Kaufen und Halten: {s['schlaegt_kh'][k20]} bei {d20}, "
            f"{s['schlaegt_kh'][k100]} bei {d100}. Gedeckelt mit Marktzeit: "
            f"{s['schlaegt_kh_gedeckelt'][k20]} bei {d20}, "
            f"{s['schlaegt_kh_gedeckelt'][k100]} bei {d100}.",
            "",
            f"| Symbol | Parameter | Holdout % {d20} | Holdout % {d100} | Δ pp | "
            f"Trades {d20}/{d100} | max DD % {d20} | max DD % {d100} | K&H % | "
            f"K&H nur Deckel {d20} | K&H gedeckelt {d20} |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for e in eintraege:
            ho = e["holdout"]
            zeilen.append(
                f"| {e['symbol']} | {_parameter(e['parameter'])} "
                f"| {_zahl(ho[k20].get('rendite_pct'))} "
                f"| {_zahl(ho[k100].get('rendite_pct'))} "
                f"| {_zahl(e['delta_pct'])} "
                f"| {int(ho[k20].get('trades') or 0)}/"
                f"{int(ho[k100].get('trades') or 0)} "
                f"| {_zahl(ho[k20].get('max_drawdown_pct'))} "
                f"| {_zahl(ho[k100].get('max_drawdown_pct'))} "
                f"| {_zahl(e['kaufen_halten_pct'])} "
                f"| {_zahl(ho[k20].get('kaufen_halten_nur_deckel_pct'))} "
                f"| {_zahl(ho[k20].get('kaufen_halten_gedeckelt_pct'))} |"
            )
        zeilen.append("")

    neuwahl = bericht.get("vergleich_neuwahl")
    if neuwahl:
        zeilen += [
            "## Vergleich mit der Neuwahl-Studie",
            "",
            f"Die Neuwahl rechnet mit {float(neuwahl['positionsdeckel_pct']):.0f} % "
            "Deckel und wählt die Parameter dort erneut "
            f"(`{neuwahl['quelle']}`). Von beiden Läufen gemeinsam ausgewertet: "
            f"**{neuwahl['paare']}** Kandidaten mit Holdout-Zahlen.",
            "",
            f"- **Gleich:** {neuwahl['gleich']} von {neuwahl['paare']} "
            "Kandidaten. Die Neuwahl traf dieselbe Entscheidung.",
            f"- **Mittelwert:** {_zahl(neuwahl['rendite_mittel_fix'])} % mit festen "
            f"Parametern, {_zahl(neuwahl['rendite_mittel_neuwahl'])} % mit "
            "Neuwahl.",
            f"- **Drawdown im Mittel:** {_zahl(neuwahl['dd_mittel_fix'])} % gegen "
            f"{_zahl(neuwahl['dd_mittel_neuwahl'])} %.",
            f"- **Besser als Kaufen und Halten:** {neuwahl['schlaegt_kh_fix']} mit "
            f"festen Parametern, {neuwahl['schlaegt_kh_neuwahl']} mit Neuwahl.",
            f"- **Abweichende Parameter:** {len(neuwahl['abweichungen'])}.",
            "",
        ]
        if neuwahl["abweichungen"]:
            zeilen += [
                f"| Strategie | Symbol | Parameter {d20} | Parameter {d100} "
                "| Holdout fix % | Holdout Neuwahl % |",
                "|---|---|---|---|---:|---:|",
            ]
            for a in neuwahl["abweichungen"]:
                zeilen.append(
                    f"| {a['strategie']} | {a['symbol']} "
                    f"| {_parameter(a['parameter_20'])} "
                    f"| {_parameter(a['parameter_100'])} "
                    f"| {_zahl(a['rendite_fix'])} "
                    f"| {_zahl(a['rendite_neuwahl'])} |"
                )
            zeilen.append("")
        if neuwahl["nur_neuwahl"]:
            zeilen += [
                "Nur die Neuwahl findet einen Parameter für: "
                + ", ".join(
                    f"`{a['strategie']}/{a['symbol']}` "
                    f"({_parameter(a['parameter'])}, "
                    f"{_zahl(a['rendite_pct'])} % gegen Kaufen und Halten "
                    f"{_zahl(a['kaufen_halten_pct'])} %)"
                    for a in neuwahl["nur_neuwahl"]
                )
                + ". Diese Kandidaten fehlen in der festen Wahl, weil der "
                "20-%-Lauf bei ihnen keinen Parameter hatte.",
                "",
            ]

    zeilen += [
        "## Prüfung der Rechnung",
        "",
        f"- **20-%-Lauf reproduziert:** Bei {z['reproduziert']} von "
        f"{z['kandidaten']} Kandidaten stimmen Holdout-Trades und "
        "Holdout-Rendite mit dem 20-%-Bericht überein. Abweichungen stehen im "
        "JSON unter `pruefung`.",
        f"- **Walk-Forward-Summe reproduziert:** {z['wf_reproduziert']} von "
        f"{z['kandidaten']} Kandidaten stimmen auch dort mit dem Bericht überein.",
        "- **Gleiche Signale:** Einstieg, Ausstieg und Grund hängen nicht von "
        "der Grösse ab. Ungleiche Trade-Zeiten würden bedeuten, dass die "
        "Bargeld- oder Mindestmengengrenze anders greift; sie stehen im JSON.",
        "",
        "## Grenzen",
        "",
        "- Die Parameter wurden unter 20 % Deckel gewählt. Der Vergleich zeigt "
        f"deshalb den Grösseneffekt bei dieser Wahl, nicht das beste Ergebnis "
        f"bei {d100} Deckel. Ein Kandidat, der mit anderem Parameter bei {d100} "
        "besser wäre, wird hier nicht sichtbar.",
        "- Die Studie spricht kein Richter-Urteil. Sie vergleicht nur Rendite, "
        "Drawdown, Profit-Faktor und den Abstand zu Kaufen und Halten. Die "
        "Prüfung der Gates steht im Hauptbericht und in der Deckel-Studie.",
        "- Nur 8 US-Werte und ein Holdout je Kandidat. Das ist keine "
        "Marktaussage.",
        "- `order_freigabe = false` und die Paper-Sperre bleiben unverändert.",
        "",
    ]
    return "\n".join(zeilen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bericht", default="artifacts/strategiensatz/strategiensatz-pruefung.json",
        help="Bericht des 20-%-Laufs mit den festen Parametern",
    )
    parser.add_argument(
        "--neuwahl", default="artifacts/strategiensatz-deckel-100/strategiensatz-pruefung.json",
        help="Bericht mit neu gewählten Parametern unter dem Vergleichsdeckel",
    )
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--daten", default=dv.standard_daten_ordner_text())
    parser.add_argument("--deckel-vergleich", type=float, default=100.0)
    parser.add_argument("--ausgabe", default="artifacts/deckel-festparameter")
    args = parser.parse_args()

    quelle_pfad = Path(args.bericht)
    if not quelle_pfad.is_file():
        raise SystemExit(f"Bericht nicht gefunden: {quelle_pfad}")
    bericht_quelle = json.loads(quelle_pfad.read_text(encoding="utf-8"))
    deckel_quelle = float(bericht_quelle["positionsdeckel_pct"])
    deckel_vergleich = float(args.deckel_vergleich)
    if not 0 < deckel_vergleich <= 100:
        raise SystemExit("--deckel-vergleich muss über 0 und höchstens 100 liegen")
    if deckel_vergleich == deckel_quelle:
        raise SystemExit("--deckel-vergleich muss sich vom Quellendeckel unterscheiden")

    cfg_quelle = h1_config(args.config, positionsdeckel_pct=deckel_quelle)
    cfg_vergleich = h1_config(args.config, positionsdeckel_pct=deckel_vergleich)
    for cfg in (cfg_quelle, cfg_vergleich):
        if cfg["paper"]["order_freigabe"] is not False:
            raise SystemExit("order_freigabe ist nicht false; die Studie wird abgebrochen")
        if cfg.richter_zeitrahmen != "H1":
            raise SystemExit(f"Richter-Zeitrahmen ist {cfg.richter_zeitrahmen}, erwartet H1")
    raster = strategien(cfg_quelle)
    ordner = Path(args.daten)
    mindestens = int(cfg_quelle["daten"]["min_kerzen"])

    kandidaten_quelle = list(bericht_quelle["kandidaten"])
    mit_parameter = [e for e in kandidaten_quelle if e.get("parameter")]
    if not mit_parameter:
        raise SystemExit("Der Bericht enthält keinen Kandidaten mit Parameter")
    fehlend = sorted({e["strategie"] for e in mit_parameter} - set(raster))
    if fehlend:
        raise SystemExit(f"Strategie nicht im H1-Raster: {', '.join(fehlend)}")

    daten: dict[str, pd.DataFrame] = {}
    for symbol in sorted({e["symbol"] for e in mit_parameter}):
        df = lade(finde_datei(ordner, symbol))
        if len(df) < mindestens:
            raise SystemExit(f"{symbol}: nur {len(df)} Kerzen, mindestens {mindestens} nötig")
        daten[symbol] = df

    grenzen_quelle = RisikoGrenzen.aus_config(cfg_quelle)
    grenzen_vergleich = RisikoGrenzen.aus_config(cfg_vergleich)
    k20 = f"deckel_{deckel_quelle:g}"
    k100 = f"deckel_{deckel_vergleich:g}"
    deckel_je_lauf = {
        k20: float(cfg_quelle["risiko"]["max_position_pct"]),
        k100: float(cfg_vergleich["risiko"]["max_position_pct"]),
    }

    eintraege: list[dict[str, Any]] = []
    pruefung: list[dict[str, Any]] = []
    for quelle in mit_parameter:
        symbol = quelle["symbol"]
        strategie = raster[quelle["strategie"]]
        df = daten[symbol]
        dev_n, _, _, grenzen_idx = aufteilung(len(df), cfg_quelle, df["ts"])
        dev_n_vergleich, _, _, grenzen_idx_vergleich = aufteilung(
            len(df), cfg_vergleich, df["ts"],
        )
        if (dev_n, grenzen_idx) != (dev_n_vergleich, grenzen_idx_vergleich):
            raise SystemExit(f"{symbol}: Fenstergrenzen hängen vom Deckel ab")

        parameter = dict(quelle["parameter"])
        # Ein Fenster ohne Parameter ist im Bericht als nicht profitabel
        # vermerkt. Es bleibt bei beiden Deckeln ohne Trade.
        parameter_je_fenster = [
            dict(f["parameter"]) for f in quelle["walk_forward"]["fenster"]
        ]

        ergebnis: dict[str, Any] = {
            "strategie": strategie.name,
            "symbol": symbol,
            "parameter": parameter,
            "parameter_je_fenster": parameter_je_fenster,
            "fenster_ohne_parameter": sum(1 for p in parameter_je_fenster if not p),
            "holdout": {},
            "walk_forward": {},
        }
        for schluessel, cfg, grenzen in (
            (k20, cfg_quelle, grenzen_quelle),
            (k100, cfg_vergleich, grenzen_vergleich),
        ):
            ho = holdout_lauf(df, strategie, parameter, cfg, grenzen, dev_n, symbol)
            wf_k, wf_trades = walk_forward_lauf(
                df, strategie, parameter_je_fenster, cfg, grenzen, grenzen_idx, symbol,
            )
            ergebnis["holdout"][schluessel] = kennzahlen_teil(ho.kennzahlen)
            ergebnis["holdout"][schluessel]["zeiten"] = _zeiten(ho.trades)
            ergebnis["walk_forward"][schluessel] = kennzahlen_teil(wf_k)

        h20, h100 = ergebnis["holdout"][k20], ergebnis["holdout"][k100]
        benchmark = float(quelle["holdout"]["kaufen_halten_pct"])
        ergebnis["kaufen_halten_pct"] = benchmark
        for schluessel in (k20, k100):
            teil = ergebnis["holdout"][schluessel]
            teil.update(
                holdout_referenzen(
                    benchmark, deckel_pct=deckel_je_lauf[schluessel],
                    zeit_im_markt_pct=teil.get("zeit_im_markt_pct"),
                )
            )
        ergebnis["delta_pct"] = round(
            float(h100["rendite_pct"] or 0.0) - float(h20["rendite_pct"] or 0.0), 2,
        )
        ergebnis["gleiche_trades"] = (
            h20["trades"] == h100["trades"] and h20["zeiten"] == h100["zeiten"]
        )

        pruefung.append({
            "strategie": strategie.name,
            "symbol": symbol,
            "trades_20": h20["trades"],
            "trades_bericht": quelle["holdout"]["kennzahlen"].get("trades"),
            "rendite_20": h20["rendite_pct"],
            "rendite_bericht": quelle["holdout"]["kennzahlen"].get("rendite_pct"),
            "wf_rendite_20": ergebnis["walk_forward"][k20].get("rendite_pct"),
            "wf_rendite_bericht": quelle["walk_forward"]["kennzahlen"].get("rendite_pct"),
        })
        eintraege.append(ergebnis)
        print(
            f"{strategie.name}/{symbol}: Holdout {_zahl(h20['rendite_pct'])} % → "
            f"{_zahl(h100['rendite_pct'])} %",
            flush=True,
        )

    reproduziert = sum(
        1 for p in pruefung
        if p["trades_20"] == p["trades_bericht"]
        and p["rendite_20"] == p["rendite_bericht"]
    )
    wf_reproduziert = sum(
        1 for p in pruefung
        if p["wf_rendite_20"] == p["wf_rendite_bericht"]
    )
    if reproduziert != len(eintraege) or wf_reproduziert != len(eintraege):
        abweichend = [
            f"{p['strategie']}/{p['symbol']}" for p in pruefung
            if p["trades_20"] != p["trades_bericht"]
            or p["rendite_20"] != p["rendite_bericht"]
            or p["wf_rendite_20"] != p["wf_rendite_bericht"]
        ]
        raise SystemExit(
            "Der 20-%-Lauf lässt sich nicht reproduzieren; der Bericht wäre "
            "nicht vergleichbar. Abweichend: " + ", ".join(abweichend)
        )

    je_strategie = []
    for name in raster:
        es = [e for e in eintraege if e["strategie"] == name]
        if not es:
            continue
        je_strategie.append({
            "strategie": name,
            "kandidaten": len(es),
            "rendite_mittel": {
                k20: _mittel([float(e["holdout"][k20]["rendite_pct"] or 0.0) for e in es]),
                k100: _mittel([float(e["holdout"][k100]["rendite_pct"] or 0.0) for e in es]),
            },
            "schlaegt_kh": {
                k20: schlaegt_referenz(es, k20, "kaufen_halten_pct"),
                k100: schlaegt_referenz(es, k100, "kaufen_halten_pct"),
            },
            "schlaegt_kh_nur_deckel": {
                k20: schlaegt_referenz(es, k20, "kaufen_halten_nur_deckel_pct"),
                k100: schlaegt_referenz(es, k100, "kaufen_halten_nur_deckel_pct"),
            },
            "schlaegt_kh_gedeckelt": {
                k20: schlaegt_referenz(es, k20, "kaufen_halten_gedeckelt_pct"),
                k100: schlaegt_referenz(es, k100, "kaufen_halten_gedeckelt_pct"),
            },
        })

    mittel_20 = _mittel(
        [float(e["holdout"][k20]["rendite_pct"] or 0.0) for e in eintraege]
    )
    mittel_100 = _mittel(
        [float(e["holdout"][k100]["rendite_pct"] or 0.0) for e in eintraege]
    )
    zusammenfassung = {
        "kandidaten": len(eintraege),
        "kandidaten_gesamt": len(kandidaten_quelle),
        "rendite_mittel": {k20: mittel_20, k100: mittel_100},
        "faktor": (
            round(float(mittel_100) / float(mittel_20), 2)
            if mittel_20 and float(mittel_20) > 0 else None
        ),
        "schlaegt_kh": {
            k20: schlaegt_referenz(eintraege, k20, "kaufen_halten_pct"),
            k100: schlaegt_referenz(eintraege, k100, "kaufen_halten_pct"),
        },
        "schlaegt_kh_nur_deckel": {
            k20: schlaegt_referenz(eintraege, k20, "kaufen_halten_nur_deckel_pct"),
            k100: schlaegt_referenz(eintraege, k100, "kaufen_halten_nur_deckel_pct"),
        },
        "schlaegt_kh_gedeckelt": {
            k20: schlaegt_referenz(eintraege, k20, "kaufen_halten_gedeckelt_pct"),
            k100: schlaegt_referenz(eintraege, k100, "kaufen_halten_gedeckelt_pct"),
        },
        "dd_ueber_10": {
            k20: sum(
                1 for e in eintraege
                if float(e["holdout"][k20]["max_drawdown_pct"] or 0.0) > 10.0
            ),
            k100: sum(
                1 for e in eintraege
                if float(e["holdout"][k100]["max_drawdown_pct"] or 0.0) > 10.0
            ),
        },
        "dd_mittel": {
            k20: _mittel([
                float(e["holdout"][k20]["max_drawdown_pct"] or 0.0) for e in eintraege
            ]),
            k100: _mittel([
                float(e["holdout"][k100]["max_drawdown_pct"] or 0.0) for e in eintraege
            ]),
        },
        "gleiche_trades": sum(1 for e in eintraege if e["gleiche_trades"]),
        "reproduziert": reproduziert,
        "wf_reproduziert": wf_reproduziert,
        "je_strategie": je_strategie,
    }

    neuwahl = None
    neuwahl_pfad = Path(args.neuwahl)
    if neuwahl_pfad.is_file():
        bericht_neuwahl = json.loads(neuwahl_pfad.read_text(encoding="utf-8"))
        if float(bericht_neuwahl["positionsdeckel_pct"]) != deckel_vergleich:
            raise SystemExit(
                f"{neuwahl_pfad}: Deckel {bericht_neuwahl['positionsdeckel_pct']} "
                f"statt {deckel_vergleich}"
            )
        neuwahl = vergleich_neuwahl(
            eintraege, bericht_quelle, bericht_neuwahl, neuwahl_pfad, k100,
        )

    bericht: dict[str, Any] = {
        "schema": "deckel-festparameter.v1",
        "stand": jetzt(),
        "quelle": str(quelle_pfad),
        "ausgabe": f"{args.ausgabe}/",
        "deckel": {
            "quelle": deckel_quelle,
            "vergleich": deckel_vergleich,
            "namen": [k20, k100],
            "risiko_je_trade_pct": float(cfg_quelle["risiko"]["risk_per_trade_pct"]),
            "mindestbargeld_pct": float(cfg_quelle["risiko"]["min_cash_pct"]),
            "brutto_deckel_pct": float(cfg_quelle["risiko"]["max_gross_exposure_pct"]),
            "order_freigabe": bool(cfg_quelle["paper"]["order_freigabe"]),
        },
        "datenquelle": f"{ordner} (Stufe-1-Aufbereitung, echte H1-Kerzen)",
        "symbole": sorted(daten),
        "zusammenfassung": zusammenfassung,
        "vergleich_neuwahl": neuwahl,
        "pruefung": pruefung,
        "kandidaten": eintraege,
    }

    ziel = Path(args.ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    json_pfad = ziel / "deckel-festparameter.json"
    md_pfad = ziel / "deckel-festparameter.md"
    json_pfad.write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    md_pfad.write_text(rendere_markdown(bericht) + "\n", encoding="utf-8")

    print(
        f"Fertig: {len(eintraege)} Kandidaten · Holdout-Mittel "
        f"{_zahl(mittel_20)} % → {_zahl(mittel_100)} % · besser als K&H "
        f"{zusammenfassung['schlaegt_kh'][k20]} → "
        f"{zusammenfassung['schlaegt_kh'][k100]} roh · "
        f"nur Deckel {zusammenfassung['schlaegt_kh_nur_deckel'][k20]} → "
        f"{zusammenfassung['schlaegt_kh_nur_deckel'][k100]} · "
        f"gedeckelt {zusammenfassung['schlaegt_kh_gedeckelt'][k20]} → "
        f"{zusammenfassung['schlaegt_kh_gedeckelt'][k100]} · "
        f"reproduziert {reproduziert}/{len(eintraege)}"
    )
    if neuwahl:
        print(
            f"Neuwahl: {neuwahl['gleich']} von {neuwahl['paare']} Paaren gleich · "
            f"Mittel {_zahl(neuwahl['rendite_mittel_fix'])} % → "
            f"{_zahl(neuwahl['rendite_mittel_neuwahl'])} %"
        )
    print(f"Geschrieben: {json_pfad} und {md_pfad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
