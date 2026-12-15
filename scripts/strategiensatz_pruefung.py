"""Prüft den ganzen H1-Strategiensatz mit echten Kerzen am Richter.

Der Lauf nutzt dieselben 8 Symbole und dieselben Funktionen wie die Prüfung von
``level_reentry``: Walk-Forward, versiegelter Holdout, Robustheit,
Zufallsvergleich und den Kostentest mit 1×, 2×, 4× und 8× Kosten. Regeln,
Schwellen, Gates und Parameterraster bleiben unverändert. Jede Strategie und
jedes Symbol wird einzeln ausgewiesen; der Bericht nennt auch die abgelehnten
Kandidaten.

Für eine reine Studie lassen sich der Deckel je Position mit
``--positionsdeckel-pct`` und das Risiko je Trade mit ``--risiko-pct``
überschreiben. Das geschieht nur in der temporären Konfiguration;
``config.toml``, die Paper-Sperre und ``order_freigabe = false`` bleiben
unverändert. Der Bericht markiert einen solchen Lauf als Studie.

Mit ``--vergleich PFAD`` stellt der Lauf die gemeinsamen Kandidaten eines
anderen Berichts je Holdout-Rendite und Drawdown gegenüber. Der Block landet
als ``vergleich`` im JSON und als eigener Abschnitt im Markdown.

Der Bericht landet als JSON und Markdown im Ausgabeordner. Das Skript committet
nichts und ändert keine Datenbank des Projekts: Die Holdout-Öffnungen werden in
eine temporäre SQLite-Datei protokolliert, die danach verschwindet.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
# Die Daten- und Konfigurationshelfer sind bereits geprüft; sie werden geteilt,
# damit beide Berichte dieselben Kerzen und dasselbe H1-Raster lesen.
sys.path.insert(0, str(ROOT / "scripts"))
from level_reentry_pruefung import (  # noqa: E402
    SYMBOLE,
    finde_datei,
    h1_config,
    lade,
)

from orakel.config import Config, RisikoGrenzen, load_config  # noqa: E402
from orakel.evidenz import fingerabdruck_aus_df, mehrfachtest  # noqa: E402
from orakel.holdout import HoldoutProtokoll  # noqa: E402
from orakel.kern.db import Facts, jetzt  # noqa: E402
from orakel.kern.judge import beurteile_walk_forward, pruefe_holdout  # noqa: E402
from orakel.kern.strategies import Strategie, strategien  # noqa: E402
from orakel.strategiebericht import (  # noqa: E402
    _kosten_stress,
    _kosten_stress_achtfach_positiv,
    mehrwert_pct,
    skaliere_kaufen_halten_nur_deckel_pct,
    skaliere_kaufen_halten_pct,
)

KENNZAHLEN = (
    "trades", "netto", "rendite_pct", "profit_factor", "sharpe", "max_drawdown_pct",
    "gebuehren", "kosten_anteil_pct", "erwartungswert", "avg_halte_bars",
    "zeit_im_markt_pct",
)


def kennzahlen_teil(k: dict[str, Any]) -> dict[str, Any]:
    return {name: k.get(name) for name in KENNZAHLEN}


def pruefe_symbol(
    df: pd.DataFrame, symbol: str, strategie: Strategie, cfg: Config,
    grenzen: RisikoGrenzen, protokoll: HoldoutProtokoll,
) -> dict[str, Any]:
    """Ein Kandidat aus Strategie und Symbol mit allen Richter-Zahlen."""
    start = time.perf_counter()
    u = beurteile_walk_forward(df, symbol, strategie, cfg, grenzen)
    pruefe_holdout(u, df, strategie, cfg, grenzen, protokoll=protokoll)
    stress = _kosten_stress(df, u, strategie, cfg, grenzen)
    holdout = dict(u.holdout or {})
    ho_k = dict(holdout.get("kennzahlen") or {})
    wf_k = dict(u.out_of_sample or {})
    ho_benchmark = holdout.get("kaufen_halten_pct")
    wf_benchmark = u.kaufen_halten_oos_pct
    deckel = float(cfg["risiko"]["max_position_pct"])
    wf_benchmark_nur_deckel = skaliere_kaufen_halten_nur_deckel_pct(
        wf_benchmark, positionsdeckel_pct=deckel,
    )
    ho_benchmark_nur_deckel = skaliere_kaufen_halten_nur_deckel_pct(
        ho_benchmark, positionsdeckel_pct=deckel,
    )
    wf_benchmark_gedeckelt = skaliere_kaufen_halten_pct(
        wf_benchmark, positionsdeckel_pct=deckel,
        zeit_im_markt_pct=wf_k.get("zeit_im_markt_pct"),
    )
    ho_benchmark_gedeckelt = skaliere_kaufen_halten_pct(
        ho_benchmark, positionsdeckel_pct=deckel,
        zeit_im_markt_pct=ho_k.get("zeit_im_markt_pct"),
    )
    return {
        "strategie": strategie.name,
        "symbol": symbol,
        "kerzen": len(df),
        "parameter": u.parameter,
        "urteil": u.urteil,
        "gruende": list(u.gruende),
        "erfuellt": list(u.erfuellt),
        "walk_forward": {
            "kennzahlen": kennzahlen_teil(wf_k),
            "kaufen_halten_pct": wf_benchmark,
            "kaufen_halten_nur_deckel_pct": wf_benchmark_nur_deckel,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": mehrwert_pct(
                wf_k.get("rendite_pct"), wf_benchmark_nur_deckel
            ),
            "kaufen_halten_gedeckelt_pct": wf_benchmark_gedeckelt,
            "mehrwert_gegen_kaufen_halten_pct": mehrwert_pct(
                wf_k.get("rendite_pct"), wf_benchmark
            ),
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": mehrwert_pct(
                wf_k.get("rendite_pct"), wf_benchmark_gedeckelt
            ),
            "fenster_bestanden_pct": (
                None if u.walk_forward_bestanden is None
                else round(float(u.walk_forward_bestanden) * 100, 0)
            ),
            "fenster": list(u.walk_forward_folds or []),
        },
        "holdout": {
            "zeitraum": {"von": holdout.get("von", u.holdout_ab), "bis": holdout.get("bis", "")},
            "kennzahlen": kennzahlen_teil(ho_k),
            "kaufen_halten_pct": ho_benchmark,
            "kaufen_halten_nur_deckel_pct": ho_benchmark_nur_deckel,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": mehrwert_pct(
                ho_k.get("rendite_pct"), ho_benchmark_nur_deckel
            ),
            "kaufen_halten_gedeckelt_pct": ho_benchmark_gedeckelt,
            "mehrwert_gegen_kaufen_halten_pct": mehrwert_pct(
                ho_k.get("rendite_pct"), ho_benchmark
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
        "dauer_s": round(time.perf_counter() - start, 1),
    }


def _zahl(wert: Any, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    return f"{float(wert):.{stellen}f}"


def _parameter(parameter: dict[str, Any] | None) -> str:
    if not parameter:
        return "–"
    return ", ".join(f"{k}={v}" for k, v in sorted(parameter.items()))


def zusammenfassung_strategie(eintraege: list[dict[str, Any]]) -> dict[str, Any]:
    """Zählt Urteile und Vergleiche je Strategie, ohne fehlende Zahlen zu ersetzen."""
    holdouts = [e for e in eintraege if (e["holdout"]["kennzahlen"] or {}).get("trades")]
    deltas = [
        float(e["holdout"]["mehrwert_gegen_kaufen_halten_pct"])
        for e in holdouts
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_pct") is not None
    ]
    deltas_nur_deckel = [
        float(e["holdout"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"])
        for e in holdouts
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_nur_deckel_pct") is not None
    ]
    deltas_gedeckelt = [
        float(e["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"])
        for e in holdouts
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_gedeckelt_pct") is not None
    ]
    rueck = [
        float(e["holdout"]["kennzahlen"]["rendite_pct"])
        for e in holdouts
        if e["holdout"]["kennzahlen"].get("rendite_pct") is not None
    ]
    return {
        "strategie": eintraege[0]["strategie"] if eintraege else "",
        "kandidaten": len(eintraege),
        "bestanden": sum(1 for e in eintraege if e["urteil"] == "bestanden"),
        "abgelehnt": sum(1 for e in eintraege if e["urteil"] == "abgelehnt"),
        "ohne_parameterwahl": sum(1 for e in eintraege if not e.get("parameter")),
        "holdout_mit_zahlen": len(holdouts),
        "holdout_positiv": sum(
            1 for e in holdouts
            if float(e["holdout"]["kennzahlen"].get("netto") or 0.0) > 0
        ),
        "holdout_schlaegt_kaufen_halten": sum(1 for d in deltas if d > 0),
        "holdout_schlaegt_kaufen_halten_nur_deckel": sum(
            1 for d in deltas_nur_deckel if d > 0
        ),
        "holdout_schlaegt_kaufen_halten_gedeckelt": sum(
            1 for d in deltas_gedeckelt if d > 0
        ),
        "achtfach_holdout_positiv": sum(
            1 for e in eintraege if _kosten_stress_achtfach_positiv(e)
        ),
        "walk_forward_trades": sum(
            int(e["walk_forward"]["kennzahlen"].get("trades") or 0) for e in eintraege
        ),
        "holdout_rendite_mittel_pct": round(sum(rueck) / len(rueck), 2) if rueck else None,
        "mehrwert_mittel_pct": round(sum(deltas) / len(deltas), 2) if deltas else None,
    }


def vergleich_mit_bericht(
    kandidaten: list[dict[str, Any]], bericht: dict[str, Any], pfad: Path,
) -> dict[str, Any]:
    """Stellt zwei Läufe je Kandidat gegenüber; nur gemeinsame Paare zählen.

    Verglichen werden Holdout-Rendite und Drawdown. Beide Läufe haben den
    versiegelten Holdout je Kandidat einmal geöffnet; die Zahlen sind also
    getrennte Messungen derselben Kerzen.
    """
    eigene = {(e["strategie"], e["symbol"]): e for e in kandidaten}
    fremd = {(e["strategie"], e["symbol"]): e for e in bericht["kandidaten"]}
    paare = []
    for schluessel, eintrag in eigene.items():
        gegner = fremd.get(schluessel)
        if gegner is None:
            continue
        vorher = gegner["holdout"]["kennzahlen"].get("rendite_pct")
        jetzt = eintrag["holdout"]["kennzahlen"].get("rendite_pct")
        if vorher is None or jetzt is None:
            continue
        paare.append((schluessel, float(vorher), float(jetzt), gegner, eintrag))
    if not paare:
        raise SystemExit(
            f"{pfad}: kein Kandidat mit Holdout-Zahlen in beiden Berichten"
        )

    abweichend = []
    for schluessel, vorher, jetzt, gegner, eintrag in paare:
        alt = gegner.get("parameter") or {}
        neu = eintrag.get("parameter") or {}
        if alt != neu:
            abweichend.append({
                "strategie": schluessel[0],
                "symbol": schluessel[1],
                "parameter_vorher": alt,
                "parameter_studie": neu,
                "rendite_vorher": vorher,
                "rendite_studie": jetzt,
            })

    def _schlaegt_kh(eintrag: dict[str, Any]) -> bool:
        """Wie das Richter-Gate: eine Marke von null oder weniger besteht immer."""
        ho = eintrag["holdout"]
        rendite = ho["kennzahlen"].get("rendite_pct")
        marke = ho.get("kaufen_halten_pct")
        if rendite is None or marke is None:
            return False
        return float(marke) <= 0 or float(rendite) > float(marke)

    def _nur(eigene_seite: dict[str, Any], andere_seite: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {
                "strategie": schluessel[0],
                "symbol": schluessel[1],
                "rendite_pct": eintrag["holdout"]["kennzahlen"].get("rendite_pct"),
            }
            for schluessel, eintrag in eigene_seite.items()
            if eintrag["holdout"]["kennzahlen"].get("rendite_pct") is not None
            and (
                schluessel not in andere_seite
                or andere_seite[schluessel]["holdout"]["kennzahlen"].get("rendite_pct") is None
            )
        ]

    info = bericht.get("studie") or {}
    deckel = float(info.get("positionsdeckel_pct", bericht.get("positionsdeckel_pct") or 0))
    risiko = info.get("risiko_je_trade_pct")
    label = f"{deckel:.0f} % Deckel"
    if risiko is not None:
        label += f", {float(risiko):.0f} % Risiko"

    return {
        "quelle": str(pfad),
        "label": label,
        "positionsdeckel_pct": deckel,
        "risiko_je_trade_pct": None if risiko is None else float(risiko),
        "paare": len(paare),
        "gleich": sum(1 for _s, a, b, _g, _e in paare if a == b),
        "vorher_besser": sum(1 for _s, a, b, _g, _e in paare if a > b),
        "studie_besser": sum(1 for _s, a, b, _g, _e in paare if b > a),
        "rendite_mittel_vorher": round(
            sum(a for _s, a, _b, _g, _e in paare) / len(paare), 2
        ),
        "rendite_mittel_studie": round(
            sum(b for _s, _a, b, _g, _e in paare) / len(paare), 2
        ),
        "dd_mittel_vorher": round(
            sum(
                float(g["holdout"]["kennzahlen"].get("max_drawdown_pct") or 0.0)
                for _s, _a, _b, g, _e in paare
            ) / len(paare), 2
        ),
        "dd_mittel_studie": round(
            sum(
                float(e["holdout"]["kennzahlen"].get("max_drawdown_pct") or 0.0)
                for _s, _a, _b, _g, e in paare
            ) / len(paare), 2
        ),
        "schlaegt_kh_vorher": sum(1 for _s, _a, _b, g, _e in paare if _schlaegt_kh(g)),
        "schlaegt_kh_studie": sum(1 for _s, _a, _b, _g, e in paare if _schlaegt_kh(e)),
        "parameter_gleich": len(paare) - len(abweichend),
        "abweichungen": abweichend,
        "nur_studie": _nur(eigene, fremd),
        "nur_vorher": _nur(fremd, eigene),
    }


def _ohne_parameterwahl(bericht: dict[str, Any]) -> int:
    """Kandidaten, für die das letzte Trainingsfenster keinen Parameter wählte."""
    return sum(1 for e in bericht["kandidaten"] if not e.get("parameter"))


def _fazit(bericht: dict[str, Any]) -> list[str]:
    """Kurzfassung aus den Zahlen: besteht jemand, und wer kommt an K&H heran?"""
    z = bericht["zusammenfassung"]
    kandidaten = bericht["kandidaten"]
    mit_zahlen = [
        e for e in kandidaten
        if int(e["holdout"]["kennzahlen"].get("trades") or 0) > 0
    ]
    nur_kh = [
        e for e in kandidaten
        if e["gruende"]
        and not [g for g in e["gruende"] if "Kaufen-und-Halten" not in g]
    ]
    mit_delta = [
        e for e in kandidaten
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_gedeckelt_pct") is not None
    ]
    gewinner = [
        e for e in mit_delta
        if float(e["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"]) > 0
    ]
    gewonnen_bestanden = sum(1 for e in gewinner if e["urteil"] == "bestanden")
    zeilen = [
        f"**Bestanden: {z['bestanden']} von {z['kandidaten']} Kandidaten.** "
        f"Abgelehnt: {z['abgelehnt']}. Ohne Parameterwahl im letzten "
        f"Trainingsfenster: {_ohne_parameterwahl(bericht)}; der Richter führt sie "
        f"als abgelehnt.",
        "",
    ]
    if gewinner:
        zeilen += [
            f"**{len(gewinner)} von {len(mit_zahlen)} Kandidaten** mit Holdout-Zahlen "
            "schlagen Kaufen und Halten (gedeckelt): "
            + ", ".join(
                f"`{e['strategie']}/{e['symbol']}` "
                f"({_zahl(e['holdout']['kennzahlen'].get('rendite_pct'))} % gegen "
                f"{_zahl(e['holdout'].get('kaufen_halten_gedeckelt_pct'))} %, "
                f"{_zahl(e['holdout']['mehrwert_gegen_kaufen_halten_gedeckelt_pct'])} pp)"
                for e in gewinner
            )
            + ".",
            "",
            f"Roh schlagen {z['holdout_schlaegt_kaufen_halten']} von "
            f"{len(mit_zahlen)}, die reine Deckel-Referenz "
            f"{z['holdout_schlaegt_kaufen_halten_nur_deckel']} von "
            f"{len(mit_zahlen)}.",
            "",
            (
                f"{gewonnen_bestanden} davon besteht die Gates."
                if gewonnen_bestanden == 1
                else (
                    f"{gewonnen_bestanden} davon bestehen die Gates."
                    if gewonnen_bestanden > 1
                    else "Keiner davon besteht die Gates; die Gründe stehen unten."
                )
            ),
            "",
            f"Positiv nach Kosten sind {z['holdout_positiv']} von {len(mit_zahlen)} "
            "Kandidaten mit Holdout-Zahlen.",
            "",
        ]
    else:
        zeilen += [
            f"Im Holdout schlägt **kein** Kandidat Kaufen und Halten (gedeckelt): "
            f"{z['holdout_schlaegt_kaufen_halten_gedeckelt']} von {len(mit_zahlen)} "
            f"Kandidaten mit Holdout-Zahlen; nur mit Deckel sind es "
            f"{z['holdout_schlaegt_kaufen_halten_nur_deckel']}, roh "
            f"{z['holdout_schlaegt_kaufen_halten']}. Positiv nach Kosten sind "
            f"{z['holdout_positiv']} von {len(mit_zahlen)}. Das Pflicht-Gate nutzt "
            f"die rohe Zahl; die gedeckelte Zahl dient der Einordnung.",
            "",
        ]
    if nur_kh:
        zeilen += [
            "Alle übrigen Gates bestanden und nur am Vergleich mit Kaufen und Halten "
            "gescheitert: " + ", ".join(f"{e['strategie']}/{e['symbol']}" for e in nur_kh)
            + ".",
            "",
        ]
        ohne_robust = [
            f"{e['strategie']}/{e['symbol']}" for e in nur_kh
            if e.get("robustheit_anteil") is None
        ]
        if ohne_robust:
            zeilen += [
                "Bei " + ", ".join(ohne_robust) + " entfällt der Robustheitstest, "
                "weil das Raster der Strategie keinen Nachbar-Parameter hat.",
                "",
            ]
    if mit_delta:
        # Der Vergleich je Kandidat ist belastbar. Ein Mittel über Strategien
        # wäre es nicht, weil die Zahl der Symbole mit Holdout-Zahlen
        # zwischen den Strategien verschieden ist.
        best = max(
            gewinner or mit_delta,
            key=lambda e: float(e["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"]),
        )
        holdout = best["holdout"]
        einleitung = "Der grösste Vorsprung" if gewinner else "Der kleinste Abstand"
        zeichen = "+" if gewinner else ""
        zeilen += [
            f"{einleitung} bei einem einzelnen Kandidaten: "
            f"`{best['strategie']}/{best['symbol']}` mit "
            f"{zeichen}{_zahl(holdout['mehrwert_gegen_kaufen_halten_gedeckelt_pct'])} "
            f"Prozentpunkten (Holdout "
            f"{_zahl(holdout['kennzahlen'].get('rendite_pct'))} % gegen "
            f"Kaufen und Halten gedeckelt "
            f"{_zahl(holdout.get('kaufen_halten_gedeckelt_pct'))} %).",
            "",
        ]
        if not gewinner:
            zeilen[-2] += " Das ist kein Vorsprung gegen den gedeckelten Vergleich."
    return zeilen


def rendere_markdown(bericht: dict[str, Any]) -> str:
    z: dict[str, Any] = bericht["zusammenfassung"]
    mehrfach = z.get("mehrfachtest") or {}
    studie = bericht.get("studie")
    titel = "# H1-Strategiensatz: Prüfung am Richter"
    if studie:
        # Ältere Berichte kennen ``vergleichsrisiko_pct`` noch nicht; dann gilt
        # dort das Studienrisiko als Vergleichswert.
        vergleichsrisiko = float(
            studie.get("vergleichsrisiko_pct", studie["risiko_je_trade_pct"])
        )
        teile = []
        if float(studie["positionsdeckel_pct"]) != float(studie["vergleichsdeckel_pct"]):
            teile.append("ohne Positionsdeckel")
        if float(studie["risiko_je_trade_pct"]) != vergleichsrisiko:
            teile.append("ohne Risikogrenze")
        titel = "# H1-Strategiensatz " + " und ".join(teile) + ": Studie"
    zeilen = [
        titel,
        "",
        f"Zeitrahmen **H1** · {z['symbole']} Symbole · {z['strategien']} Strategien · "
        f"Quelle: {bericht['datenquelle']} · Stand {bericht['stand']}",
        "",
        f"Geprüft: **{z['kandidaten']}** Kandidaten (Strategie × Symbol). "
        f"Bestanden: **{z['bestanden']}**, abgelehnt: **{z['abgelehnt']}**. "
        f"Ohne Parameterwahl im letzten Trainingsfenster: "
        f"**{_ohne_parameterwahl(bericht)}** (der Richter führt sie als abgelehnt). "
        f"Mit Holdout-Trades: "
        f"**{sum(1 for e in bericht['kandidaten'] if int(e['holdout']['kennzahlen'].get('trades') or 0) > 0)}**.",
        "",
    ]
    if studie:
        zeilen += [
            "## Studienaufbau",
            "",
            "Die Studie ändert nur Grenzen in einer temporären Konfiguration. "
            "`config.toml`, die Paper-Sperre und `order_freigabe = false` bleiben "
            "unverändert.",
            "",
            "| Grenze | Hauptbericht | Studie |",
            "|---|---:|---:|",
            f"| `max_position_pct` | {float(studie['vergleichsdeckel_pct']):.0f} % "
            f"| {float(studie['positionsdeckel_pct']):.0f} % |",
            f"| `risk_per_trade_pct` | {vergleichsrisiko:.0f} % "
            f"| {float(studie['risiko_je_trade_pct']):.0f} % |",
            f"| `min_cash_pct` | {float(studie['mindestbargeld_pct']):.0f} % "
            f"| {float(studie['mindestbargeld_pct']):.0f} % |",
            f"| `max_gross_exposure_pct` | {float(studie['brutto_deckel_pct']):.0f} % "
            f"| {float(studie['brutto_deckel_pct']):.0f} % |",
            "",
            "Weil die Grösse die Trainingszahlen verändert, wählt der Richter die "
            "Parameter neu; die Auswahl kann von der Hauptvariante abweichen.",
            "",
            "Die Zahlen sind eine Studie und keine Handelsfreigabe.",
            "",
        ]
    zeilen += [
        "## Zusammenfassung",
        "",
        "| Strategie | Kandidaten | Bestanden | Holdout positiv | Holdout > K&H | "
        "Holdout > K&H nur Deckel | Holdout > K&H gedeckelt | "
        "8× positiv (von mit Zahlen) | WF Trades |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in z["je_strategie"]:
        zeilen.append(
            f"| {s['strategie']} | {s['kandidaten']} | {s['bestanden']} | "
            f"{s['holdout_positiv']}/{s['holdout_mit_zahlen']} | "
            f"{s['holdout_schlaegt_kaufen_halten']}/{s['holdout_mit_zahlen']} | "
            f"{s['holdout_schlaegt_kaufen_halten_nur_deckel']}/{s['holdout_mit_zahlen']} | "
            f"{s['holdout_schlaegt_kaufen_halten_gedeckelt']}/{s['holdout_mit_zahlen']} | "
            f"{s['achtfach_holdout_positiv']}/{s['holdout_mit_zahlen']} | "
            f"{s['walk_forward_trades']} |"
        )
    zeilen += [
        "",
        "K&H = Kaufen und Halten im selben Holdout-Zeitraum. «Holdout positiv» zählt "
        "Kandidaten mit Trades und Netto über null. Ein Kandidat ohne Parameter hat "
        "keine Holdout-Zahlen und zählt dort nicht mit. «K&H nur Deckel» skaliert die "
        "Marktrendite nur mit dem Positionsdeckel, «K&H gedeckelt» zusätzlich mit der "
        "Zeit im Markt; die rohe Zahl unterstellt 100 % Kapital. Das Gate des Richters "
        "nutzt weiter die rohe Zahl.",
        "",
    ]
    if mehrfach.get("tests"):
        zeilen += [
            "## Mehrfachtest",
            "",
            f"Der Richter prüft jeden Kandidaten einzeln. Für die "
            f"Mehrfachtest-Auswertung zählen **{mehrfach['tests']}** p-Werte; "
            f"das Raster hat **{mehrfach['parameterkombinationen']}** "
            f"Parameterkombinationen geprüft. Holm (α = {mehrfach['alpha']:.2f}, "
            f"erste Schwelle {mehrfach['holm_schwelle']:.5f}): "
            f"**{mehrfach['holm_bestanden']} von {mehrfach['tests']}** bestehen. "
            f"BH (q = {mehrfach['alpha']:.2f}): "
            f"**{mehrfach['bh_bestanden']} von {mehrfach['tests']}**.",
            "",
            f"Die Korrektur deckt nur die {mehrfach['tests']} p-Tests ab, nicht "
            f"die Auswahl aus dem Raster. Die p-Werte stammen aus 20 "
            f"Zufallsläufen (Stufen 0,05); die Holm-Schwelle liegt darunter, "
            f"praktisch besteht nur p = 0. Die Urteile des Richters und alle "
            f"Schwellen bleiben unverändert.",
            "",
        ]
    zeilen += [
        "## Ergebnis",
        "",
    ]
    zeilen += _fazit(bericht)
    vergleich = bericht.get("vergleich")
    if vergleich:
        zeilen += [
            f"## Vergleich mit {vergleich['label']}",
            "",
            f"Quelle: `{vergleich['quelle']}`. Beide Läufe öffnen denselben "
            f"Holdout. Verglichen werden die **{vergleich['paare']}** Kandidaten, "
            "die in beiden Läufen Holdout-Zahlen haben.",
            "",
            f"| Kennzahl | {vergleich['label']} | dieser Lauf |",
            "|---|---:|---:|",
            f"| Holdout-Rendite im Mittel "
            f"| {_zahl(vergleich['rendite_mittel_vorher'])} % "
            f"| {_zahl(vergleich['rendite_mittel_studie'])} % |",
            f"| Drawdown im Mittel | {_zahl(vergleich['dd_mittel_vorher'])} % "
            f"| {_zahl(vergleich['dd_mittel_studie'])} % |",
            f"| Besser als Kaufen und Halten "
            f"| {vergleich['schlaegt_kh_vorher']} "
            f"| {vergleich['schlaegt_kh_studie']} |",
            "",
            f"- **Höher:** {vergleich['studie_besser']}, **tiefer**: "
            f"{vergleich['vorher_besser']}, **exakt gleich**: "
            f"{vergleich['gleich']} von {vergleich['paare']}.",
            f"- **Gleicher Parameter:** {vergleich['parameter_gleich']} von "
            f"{vergleich['paare']}.",
            "",
            "Gezählt sind nur die Paare. Kandidaten, die in einem der beiden "
            "Läufe keinen Parameter haben, fehlen in dieser Tabelle.",
            "",
        ]
        if vergleich["abweichungen"]:
            zeilen += [
                "| Strategie | Symbol | Parameter vorher | Parameter hier "
                "| Rendite vorher % | Rendite hier % |",
                "|---|---|---|---|---:|---:|",
            ]
            for a in vergleich["abweichungen"]:
                zeilen.append(
                    f"| {a['strategie']} | {a['symbol']} "
                    f"| {_parameter(a['parameter_vorher'])} "
                    f"| {_parameter(a['parameter_studie'])} "
                    f"| {_zahl(a['rendite_vorher'])} "
                    f"| {_zahl(a['rendite_studie'])} |"
                )
            zeilen.append("")
        for titel, liste in (
            ("Nur in diesem Lauf mit Holdout-Zahlen", vergleich["nur_studie"]),
            ("Nur im Vergleichslauf mit Holdout-Zahlen", vergleich["nur_vorher"]),
        ):
            if not liste:
                continue
            zeilen += [
                titel + ": " + ", ".join(
                    f"`{e['strategie']}/{e['symbol']}` "
                    f"({_zahl(e['rendite_pct'])} %)"
                    for e in liste
                ) + ".",
                "",
            ]
    zeilen += [
        "",
        "## Ergebnisse je Strategie",
        "",
    ]
    for s in z["je_strategie"]:
        eintraege = [e for e in bericht["kandidaten"] if e["strategie"] == s["strategie"]]
        zeilen += [
            f"### {s['strategie']}",
            "",
            f"{next(iter(eintraege))['beschreibung'] if eintraege else ''}",
            "",
            f"Bestanden: **{s['bestanden']}** von {s['kandidaten']}. "
            f"Holdout mit Zahlen: {s['holdout_mit_zahlen']}. "
            f"Davon positiv: {s['holdout_positiv']}. "
            f"Besser als Kaufen und Halten: {s['holdout_schlaegt_kaufen_halten']}; "
            f"nur Deckel: {s['holdout_schlaegt_kaufen_halten_nur_deckel']}; "
            f"gedeckelt: {s['holdout_schlaegt_kaufen_halten_gedeckelt']}.",
            "",
            "| Symbol | Parameter | WF Trades | WF Netto % | WF PF | WF max DD % | "
            "Fenster bestanden % | Holdout Trades | Holdout Netto % | Holdout PF | "
            "K&H % | K&H nur Deckel % | K&H gedeckelt % | Mehrwert gedeckelt pp "
            "| Urteil |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
        for e in eintraege:
            wf = e["walk_forward"]["kennzahlen"]
            ho = e["holdout"]["kennzahlen"]
            zeilen.append(
                f"| {e['symbol']} | {_parameter(e['parameter'])} | "
                f"{int(wf.get('trades') or 0)} | {_zahl(wf.get('rendite_pct'))} | "
                f"{_zahl(wf.get('profit_factor'))} | {_zahl(wf.get('max_drawdown_pct'))} | "
                f"{_zahl(e['walk_forward'].get('fenster_bestanden_pct'), 0)} | "
                f"{int(ho.get('trades') or 0)} | {_zahl(ho.get('rendite_pct'))} | "
                f"{_zahl(ho.get('profit_factor'))} | "
                f"{_zahl(e['holdout'].get('kaufen_halten_pct'))} | "
                f"{_zahl(e['holdout'].get('kaufen_halten_nur_deckel_pct'))} | "
                f"{_zahl(e['holdout'].get('kaufen_halten_gedeckelt_pct'))} | "
                f"{_zahl(e['holdout'].get('mehrwert_gegen_kaufen_halten_gedeckelt_pct'))} | "
                f"{e['urteil']} |"
            )
        zeilen += ["", "**Gründe:**", ""]
        for e in eintraege:
            kurz = e["gruende"] or ["keine Ablehnungsgründe"]
            zeilen.append(f"- {e['symbol']} · {e['urteil']}: " + "; ".join(kurz))
        zeilen.append("")

    zeilen += [
        "## Kostentest",
        "",
        "Dieselben Testfenster und derselbe Holdout mit 1×, 2×, 4× und 8× Kosten. "
        "Die Parameter stammen aus der Wahl zu Ist-Kosten.",
        "",
        "| Strategie | Symbol | Faktor | WF Trades | WF Netto % | WF PF | "
        "Holdout Trades | Holdout Netto % | Holdout PF |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for e in bericht["kandidaten"]:
        for stufe in e.get("kosten_stress") or []:
            wf = stufe.get("walk_forward") or {}
            ho = stufe.get("holdout") or {}
            zeilen.append(
                f"| {e['strategie']} | {e['symbol']} | {float(stufe['faktor']):.0f}× | "
                f"{int(wf.get('trades') or 0)} | {_zahl(wf.get('rendite_pct'))} | "
                f"{_zahl(wf.get('profit_factor'))} | {int(ho.get('trades') or 0)} | "
                f"{_zahl(ho.get('rendite_pct'))} | {_zahl(ho.get('profit_factor'))} |"
            )

    zeilen += [
        "",
        "## Grenzen",
        "",
        "- Alle Strategien sind Long-only auf H1-Kerzen. Signale nutzen nur "
        "abgeschlossene Kerzen; der Backtest kauft zur folgenden Eröffnung.",
        "- Der Holdout ist versiegelt und wird je Kandidat einmal geöffnet. "
        "Neue Berichte weisen Holm und BH über alle p-Werte aus; der Richter "
        "prüft weiter jeden Kandidaten einzeln, ohne Korrektur.",
        "- Kaufen und Halten ist der Vergleichsmassstab für den Holdout, nicht "
        "für den Walk-Forward. Der Walk-Forward-Vergleich steht im JSON.",
        "- Die Stichprobe umfasst 8 US-Werte. Das ist keine Marktaussage.",
        "- `order_freigabe = false` und die Paper-Sperre bleiben unverändert.",
    ]
    zeiten = [
        float(e["holdout"]["kennzahlen"]["zeit_im_markt_pct"])
        for e in bericht["kandidaten"]
        if int(e["holdout"]["kennzahlen"].get("trades") or 0) > 0
        and e["holdout"]["kennzahlen"].get("zeit_im_markt_pct") is not None
    ]
    if zeiten:
        deckel = bericht.get("positionsdeckel_pct")
        grenze = f"{float(deckel):.0f} %" if deckel is not None else "einen festen Anteil"
        zeilen.append(
            f"- Die Positionsgrösse ist auf {grenze} des Kontos je Position begrenzt "
            "(`max_position_pct`); Kaufen und Halten ist zu 100 % investiert. Die "
            f"Zeit im Markt im Holdout lag zwischen {min(zeiten):.0f} % und "
            f"{max(zeiten):.0f} % (Mittel {sum(zeiten) / len(zeiten):.0f} %). Das Gate "
            "verlangt damit, dass ein Konto mit Positions- und Bargeldgrenzen ein "
            "voll investiertes Depot schlägt; der Vergleich ist für die Strategien "
            "strukturell nachteilig. Der Bericht nennt daneben die gedeckelte Zahl "
            "(Deckel × Zeit im Markt); die Spalte «Holdout > K&H gedeckelt» zählt "
            "Treffer auf dieser Basis."
        )
    for s in z["je_strategie"]:
        if s["walk_forward_trades"] >= 25:
            continue
        es = [e for e in bericht["kandidaten"] if e["strategie"] == s["strategie"]]
        trades = [
            int(e["holdout"]["kennzahlen"].get("trades") or 0)
            for e in es if int(e["holdout"]["kennzahlen"].get("trades") or 0) > 0
        ]
        if not trades:
            continue
        zeilen.append(
            f"- `{s['strategie']}` bleibt mit {s['walk_forward_trades']} "
            f"Walk-Forward-Trades unter der Mindestzahl 25. Seine Holdout-Zahlen "
            f"beruhen auf {min(trades)} bis {max(trades)} Trades je Symbol und sind "
            f"nicht belastbar."
        )
    zeilen.append("")
    return "\n".join(zeilen)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--daten", default="daten/stufe1/prepared/h1")
    parser.add_argument("--symbol", nargs="*", default=SYMBOLE)
    parser.add_argument("--strategie", nargs="*", default=None)
    parser.add_argument(
        "--positionsdeckel-pct", type=float, default=None,
        help="Studie: Deckel je Position in Prozent; nur in der Tempdatei",
    )
    parser.add_argument(
        "--risiko-pct", type=float, default=None,
        help="Studie: Risiko je Trade in Prozent; nur in der Tempdatei",
    )
    parser.add_argument(
        "--vergleich", default=None,
        help="Bericht eines anderen Laufs; der Lauf stellt die gemeinsamen "
             "Kandidaten in den Bericht",
    )
    parser.add_argument("--ausgabe", default=None)
    args = parser.parse_args()

    vergleich_pfad: Path | None = None
    vergleich_bericht: dict[str, Any] | None = None
    if args.vergleich:
        vergleich_pfad = Path(args.vergleich)
        if not vergleich_pfad.is_file():
            raise SystemExit(f"Vergleichsbericht nicht gefunden: {vergleich_pfad}")
        try:
            vergleich_bericht = json.loads(vergleich_pfad.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as fehler:
            raise SystemExit(f"{vergleich_pfad}: nicht lesbar ({fehler})") from fehler
        kandidaten_fremd = vergleich_bericht.get("kandidaten")
        if not isinstance(kandidaten_fremd, list) or not kandidaten_fremd:
            raise SystemExit(
                f"{vergleich_pfad}: Feld 'kandidaten' fehlt oder ist keine Liste"
            )
        for nummer, eintrag in enumerate(kandidaten_fremd, start=1):
            if (
                not isinstance(eintrag, dict)
                or not eintrag.get("strategie")
                or not eintrag.get("symbol")
                or not isinstance(eintrag.get("holdout"), dict)
            ):
                raise SystemExit(
                    f"{vergleich_pfad}: Kandidat {nummer} hat kein Feld "
                    "strategie/symbol/holdout"
                )

    if args.positionsdeckel_pct is not None and not 0 < args.positionsdeckel_pct <= 100:
        raise SystemExit("--positionsdeckel-pct muss über 0 und höchstens 100 liegen")
    if args.risiko_pct is not None and not 0 < args.risiko_pct <= 100:
        raise SystemExit("--risiko-pct muss über 0 und höchstens 100 liegen")
    standard = load_config(Path(args.config))
    standard_deckel = float(standard["risiko"]["max_position_pct"])
    standard_risiko = float(standard["risiko"]["risk_per_trade_pct"])
    cfg = h1_config(
        args.config, positionsdeckel_pct=args.positionsdeckel_pct,
        risiko_pct=args.risiko_pct,
    )
    deckel = float(cfg["risiko"]["max_position_pct"])
    risiko = float(cfg["risiko"]["risk_per_trade_pct"])
    if cfg["paper"]["order_freigabe"] is not False:
        raise SystemExit("order_freigabe ist nicht false; die Studie wird abgebrochen")
    if cfg.richter_zeitrahmen != "H1":
        raise SystemExit(f"Richter-Zeitrahmen ist {cfg.richter_zeitrahmen}, erwartet H1")
    raster = strategien(cfg)
    if args.strategie:
        fehlend = sorted(set(args.strategie) - set(raster))
        if fehlend:
            raise SystemExit(f"Strategie nicht im H1-Raster: {', '.join(fehlend)}")
        raster = {name: raster[name] for name in args.strategie}
    if not raster:
        raise SystemExit("Keine Strategie im H1-Raster")
    teile = []
    if deckel != standard_deckel:
        teile.append(f"deckel-{deckel:g}")
    if risiko != standard_risiko:
        teile.append(f"risiko-{risiko:g}")
    ausgabe = args.ausgabe or (
        "artifacts/strategiensatz" if not teile
        else "artifacts/strategiensatz-" + "-".join(teile)
    )
    grenzen = RisikoGrenzen.aus_config(cfg)
    ordner = Path(args.daten)
    mindestens = int(cfg["daten"]["min_kerzen"])

    daten = {symbol: lade(finde_datei(ordner, symbol)) for symbol in args.symbol}
    daten = {symbol: df for symbol, df in daten.items() if len(df) >= mindestens}
    if not daten:
        raise SystemExit(f"Keine H1-Reihe mit mindestens {mindestens} Kerzen")

    kandidaten: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="strategiensatz-db-") as tmp:
        db = Facts(Path(tmp) / "holdout.db")
        protokoll = HoldoutProtokoll(
            db, jetzt(), "bericht",
            {symbol: fingerabdruck_aus_df(df, symbol, "H1") for symbol, df in daten.items()},
        )
        for name, strategie in raster.items():
            print(f"[{name}] {len(daten)} Symbole …", flush=True)
            for symbol in sorted(daten):
                eintrag = pruefe_symbol(
                    daten[symbol], symbol, strategie, cfg, grenzen, protokoll,
                )
                eintrag["beschreibung"] = strategie.beschreibung
                eintrag["parameterkombinationen"] = len(strategie.grid)
                kandidaten.append(eintrag)
                print(
                    f"  {symbol}: {eintrag['urteil']} "
                    f"({eintrag['dauer_s']} s)",
                    flush=True,
                )

    p_werte = [
        float(e["zufall_p_wert"]) for e in kandidaten
        if e.get("zufall_p_wert") is not None
    ]
    mehrfach = mehrfachtest(p_werte, float(cfg["validierung"]["max_zufall_p"]))
    mehrfach["parameterkombinationen"] = sum(
        int(e["parameterkombinationen"]) for e in kandidaten
    )
    je_strategie = [
        zusammenfassung_strategie([e for e in kandidaten if e["strategie"] == name])
        for name in raster
    ]
    bericht: dict[str, Any] = {
        "schema": "strategiensatz-pruefung.v1",
        "zeitrahmen": "H1",
        "stand": jetzt(),
        "datenquelle": f"{ordner} (Stufe-1-Aufbereitung, echte H1-Kerzen)",
        "positionsdeckel_pct": deckel,
        "studie": (
            {
                "positionsdeckel_pct": deckel,
                "vergleichsdeckel_pct": standard_deckel,
                "risiko_je_trade_pct": risiko,
                "vergleichsrisiko_pct": standard_risiko,
                "mindestbargeld_pct": float(cfg["risiko"]["min_cash_pct"]),
                "brutto_deckel_pct": float(cfg["risiko"]["max_gross_exposure_pct"]),
                "order_freigabe": bool(cfg["paper"]["order_freigabe"]),
            }
            if deckel != standard_deckel or risiko != standard_risiko else None
        ),
        "symbole": sorted(daten),
        "strategien": list(raster),
        "parameter_raster": {name: list(s.grid) for name, s in raster.items()},
        "zusammenfassung": {
            "symbole": len(daten),
            "strategien": len(raster),
            "kandidaten": len(kandidaten),
            "bestanden": sum(1 for e in kandidaten if e["urteil"] == "bestanden"),
            "abgelehnt": sum(1 for e in kandidaten if e["urteil"] == "abgelehnt"),
            "ohne_parameterwahl": sum(1 for e in kandidaten if not e["parameter"]),
            "holdout_positiv": sum(
                1 for e in kandidaten
                if int(e["holdout"]["kennzahlen"].get("trades") or 0) > 0
                and float(e["holdout"]["kennzahlen"].get("netto") or 0.0) > 0
            ),
            "holdout_schlaegt_kaufen_halten": sum(
                1 for e in kandidaten
                if e["holdout"].get("mehrwert_gegen_kaufen_halten_pct") is not None
                and float(e["holdout"]["mehrwert_gegen_kaufen_halten_pct"]) > 0
            ),
            "holdout_schlaegt_kaufen_halten_nur_deckel": sum(
                1 for e in kandidaten
                if e["holdout"].get("mehrwert_gegen_kaufen_halten_nur_deckel_pct") is not None
                and float(e["holdout"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"]) > 0
            ),
            "holdout_schlaegt_kaufen_halten_gedeckelt": sum(
                1 for e in kandidaten
                if e["holdout"].get("mehrwert_gegen_kaufen_halten_gedeckelt_pct") is not None
                and float(e["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"]) > 0
            ),
            "achtfach_holdout_positiv": sum(
                1 for e in kandidaten if _kosten_stress_achtfach_positiv(e)
            ),
            "mehrfachtest": mehrfach,
            "je_strategie": je_strategie,
        },
        "kandidaten": kandidaten,
    }
    bericht["vergleich"] = (
        vergleich_mit_bericht(kandidaten, vergleich_bericht, vergleich_pfad)
        if vergleich_bericht is not None and vergleich_pfad is not None else None
    )

    ziel = Path(ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)
    json_pfad = ziel / "strategiensatz-pruefung.json"
    md_pfad = ziel / "strategiensatz-pruefung.md"
    json_pfad.write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_pfad.write_text(rendere_markdown(bericht) + "\n", encoding="utf-8")
    z = bericht["zusammenfassung"]
    if deckel != standard_deckel or risiko != standard_risiko:
        print(
            f"Studie: Positionsdeckel {deckel:g} % statt {standard_deckel:g} %, "
            f"Risiko je Trade {risiko:g} % statt {standard_risiko:g} % "
            "(nur in der Tempdatei)"
        )
    print(
        f"Fertig: {z['kandidaten']} Kandidaten · bestanden {z['bestanden']} · "
        f"abgelehnt {z['abgelehnt']} · ohne Parameterwahl {z['ohne_parameterwahl']}"
    )
    if z["mehrfachtest"]["tests"]:
        print(
            f"Mehrfachtest: {z['mehrfachtest']['tests']} p-Werte · "
            f"Holm {z['mehrfachtest']['holm_bestanden']} · "
            f"BH {z['mehrfachtest']['bh_bestanden']}"
        )
    for s in je_strategie:
        print(
            f"  {s['strategie']}: bestanden {s['bestanden']}/{s['kandidaten']} · "
            f"Holdout positiv {s['holdout_positiv']}/{s['holdout_mit_zahlen']} · "
            f"besser als K&H {s['holdout_schlaegt_kaufen_halten']}/{s['holdout_mit_zahlen']} "
            f"(nur Deckel {s['holdout_schlaegt_kaufen_halten_nur_deckel']}, "
            f"gedeckelt {s['holdout_schlaegt_kaufen_halten_gedeckelt']})"
        )
    if bericht["vergleich"]:
        v = bericht["vergleich"]
        print(
            f"Vergleich {v['label']}: {v['paare']} Paare · Mittel "
            f"{v['rendite_mittel_vorher']} % → {v['rendite_mittel_studie']} %"
        )
    print(f"Geschrieben: {json_pfad} und {md_pfad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
