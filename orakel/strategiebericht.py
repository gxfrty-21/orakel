"""Reproduzierbarer Strategie-Bericht: jede Strategie, jedes Symbol, mit Holdout.

Der Bericht beantwortet die Frage, ob eine Strategie nach Kosten besser abschneidet
als Kaufen und Halten. Er zeigt bewusst **alle** Kandidaten, auch abgelehnte: ein
Bericht, der nur Gewinner listet, ist kein Nachweis.

Abgrenzung zum Handelspfad: ``pipeline.lauf`` öffnet den versiegelten Holdout nur für
den besten Walk-Forward-Kandidaten je Symbol und wählt danach aus. Dieser Bericht
öffnet den Holdout für **jede** Strategie, weil sonst keine Aussage über die
abgelehnten möglich wäre. Er ändert keine Auswahl und keine Handelsentscheidung; die
Zahl der geprüften Parameterkombinationen steht deshalb im Bericht, und der
p-Wert wird zusätzlich nach Bonferroni über diese Kombinationen korrigiert.
Der Abschnitt «Mehrfachtest» korrigiert über alle Kandidaten des Berichts
zusätzlich mit Holm und Benjamini-Hochberg; das ändert kein Urteil.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

from .config import Config, RisikoGrenzen
from .evidenz import fingerabdruck_aus_df, mehrfachtest, strategie_version
from .holdout import HoldoutProtokoll
from .kern.backtest import backtest
from .kern.db import Facts
from .kern.judge import (
    _aggregiere,
    aufteilung,
    beurteile_walk_forward,
    pruefe_holdout,
)
from .kern.strategies import Strategie, atr, strategien
from .schattenbuch import friere_im_bericht

SCHEMA = "strategie-bericht.v1"
# Vielfache der Ist-Kosten für den Kostentest. 1.0 ist die Kontrolle: Die
# Zahlen müssen den normalen Walk-Forward- und Holdout-Werten entsprechen.
KOSTEN_FAKTOREN: tuple[float, ...] = (1.0, 2.0, 4.0, 8.0)


def kaufen_halten_pct(df: pd.DataFrame, von: int, bis: int) -> float:
    """Rendite eines Kaufs bei ``von`` und Verkaufs bei ``bis - 1`` (in Prozent)."""
    if bis <= von or von < 0 or bis > len(df):
        return 0.0
    basis = float(df["close"].iloc[von])
    if basis <= 0:
        return 0.0
    return round((float(df["close"].iloc[bis - 1]) / basis - 1) * 100, 2)


def skaliere_kaufen_halten_nur_deckel_pct(
    benchmark_pct: float | None, *, positionsdeckel_pct: float,
) -> float | None:
    """Marktrendite auf den Positionsdeckel, ohne Zeitfaktor.

    ``kaufen_halten_pct`` unterstellt 100 % Kapital über das ganze Fenster.
    Diese Zahl skaliert nur mit dem Deckel: der Ertrag eines Depots, das
    dauerhaft in der gedeckelten Grösse investiert bleibt. Der Abstand zur
    gedeckelten Zahl mit Zeit im Markt zeigt, wie viel ein Vorsprung allein
    aus weniger Marktzeit kommt. Der Richter rechnet weiter mit der rohen
    Zahl; diese Kennzahl ändert kein Urteil.
    """
    if benchmark_pct is None:
        return None
    return round(float(benchmark_pct) * float(positionsdeckel_pct) / 100.0, 2)


def skaliere_kaufen_halten_pct(
    benchmark_pct: float | None, *, positionsdeckel_pct: float,
    zeit_im_markt_pct: float | None,
) -> float | None:
    """Marktrendite auf das tatsächlich gebundene Kapital.

    ``kaufen_halten_pct`` unterstellt 100 % Kapital über das ganze Fenster.
    Hier wird die Marktrendite mit dem Positionsdeckel und dem Anteil der Zeit
    im Markt skaliert. Der Deckel gilt als voll genutzt; nutzt die Strategie
    weniger, ist der Vergleich bewusst strenger. Der Richter rechnet weiter mit
    der rohen Zahl; diese Kennzahl ändert kein Urteil. Die Marktrendite wird
    gleichmässig über das Fenster verteilt; die Zahl ist eine Näherung, keine
    Nachrechnung der tatsächlich gehaltenen Tage. Ohne Zeitfaktor rechnet
    ``skaliere_kaufen_halten_nur_deckel_pct``; der Abstand der beiden Zahlen
    zeigt den Beitrag der Marktzeit.
    """
    if benchmark_pct is None or zeit_im_markt_pct is None:
        return None
    return round(
        float(benchmark_pct) * float(positionsdeckel_pct) / 100.0
        * float(zeit_im_markt_pct) / 100.0,
        2,
    )


def mehrwert_pct(rendite_pct: Any, benchmark_pct: Any) -> float | None:
    """Abstand der Strategie zum Vergleichswert; fehlt eine Zahl, bleibt er leer."""
    if rendite_pct is None or benchmark_pct is None:
        return None
    return round(float(rendite_pct) - float(benchmark_pct), 2)


def _zeitraum(df: pd.DataFrame, von: int, bis: int) -> dict[str, str]:
    if bis <= von:
        return {"von": "", "bis": ""}
    return {"von": str(df["ts"].iloc[von])[:19], "bis": str(df["ts"].iloc[bis - 1])[:19]}


def _regime_serien(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Trend- und Volatilitätsregime je Kerze, ausschliesslich kausal.

    Trend = Schlusskurs über/unter EMA200. Volatilität = ATR(14) relativ zum
    Schlusskurs, verglichen mit dem rollierenden Median der letzten 250 Kerzen.
    Die ersten 200 bzw. 50 Kerzen bleiben «unklar», statt eine Richtung zu
    erfinden.
    """
    close = df["close"].astype(float)
    ema = close.ewm(span=200, min_periods=200).mean()
    atr_pct = atr(df, 14) / close.replace(0.0, float("nan"))
    median = atr_pct.rolling(250, min_periods=50).median()
    trend: list[str] = []
    volatilitaet: list[str] = []
    for kurs, mittel, wert, grenze in zip(close, ema, atr_pct, median):
        if pd.isna(mittel):
            trend.append("unklar")
        elif kurs > mittel:
            trend.append("aufwärts")
        elif kurs < mittel:
            trend.append("abwärts")
        else:
            trend.append("neutral")
        if pd.isna(wert) or pd.isna(grenze):
            volatilitaet.append("unklar")
        elif wert > grenze:
            volatilitaet.append("hoch")
        else:
            volatilitaet.append("niedrig")
    return trend, volatilitaet


def _regime_aggregat(df: pd.DataFrame, trades: list[dict[str, Any]],
                    art: str) -> dict[str, dict[str, Any]]:
    """Nettorendite und Trefferquote je Trend- oder Volatilitätsregime."""
    if not trades:
        return {}
    trend, volatilitaet = _regime_serien(df)
    serie = trend if art == "trend" else volatilitaet
    index = {str(ts)[:19]: i for i, ts in enumerate(df["ts"])}
    gruppen: dict[str, dict[str, Any]] = {}
    for trade in trades:
        i = index.get(str(trade.get("einstieg", ""))[:19])
        if i is None or i >= len(serie):
            continue
        name = serie[i]
        gruppe = gruppen.setdefault(name, {"trades": 0, "netto": 0.0, "gewinner": 0})
        gruppe["trades"] += 1
        gruppe["netto"] += float(trade.get("netto", 0.0))
        if float(trade.get("netto", 0.0)) > 0:
            gruppe["gewinner"] += 1
    for gruppe in gruppen.values():
        gruppe["netto"] = round(gruppe["netto"], 2)
        gruppe["trefferquote_pct"] = (
            round(gruppe["gewinner"] / gruppe["trades"] * 100, 1)
            if gruppe["trades"] else 0.0
        )
    return dict(sorted(gruppen.items()))


def _kennzahlen_teil(k: dict[str, Any]) -> dict[str, Any]:
    """Die Kennzahlen, die der Kostentest je Stufe ausweist."""
    return {
        "trades": int(k.get("trades", 0)),
        "netto": round(float(k.get("netto", 0.0)), 2),
        "rendite_pct": k.get("rendite_pct"),
        "profit_factor": k.get("profit_factor"),
        "gebuehren": round(float(k.get("gebuehren", 0.0)), 2),
    }


def _kosten_stress(
    df: pd.DataFrame, u: Any, strategie: Strategie, cfg: Config,
    grenzen: RisikoGrenzen,
) -> list[dict[str, Any]]:
    """Rechnet dieselben Testfenster und den Holdout mit höheren Kosten nach.

    Die Parameter stammen aus der Walk-Forward-Wahl zu Ist-Kosten; der Test
    ändert keine Auswahl. Höhere Kosten verschieben auch die Füllpreise; die
    Zahl der Trades kann deshalb leicht abweichen. Geprüft wird, ob ein
    Vorteil die Kosten überlebt. Fehlt ein Parameter oder passt die Zahl der
    Fenster nicht, bleibt der Test leer, statt eine Zahl zu erfinden.
    """
    if not u.parameter:
        return []
    auf = aufteilung(len(df), cfg, df["ts"])
    if auf is None:
        return []
    dev_n, _, _, grenzen_idx = auf
    paare = list(zip(grenzen_idx, grenzen_idx[1:]))
    if len(u.walk_forward_folds) != len(paare):
        return []
    # Signale hängen nicht von den Kosten ab: einmal je Fenster berechnen und
    # für alle Kostenstufen wiederverwenden.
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
    holdout_signale = strategie.signale(df, u.parameter)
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
        holdout = backtest(
            df, holdout_signale, cfg, grenzen, start=dev_n, ende=len(df),
            symbol=u.symbol, kosten_faktor=faktor,
        )
        ergebnisse.append({
            "faktor": faktor,
            "walk_forward": _kennzahlen_teil(wf),
            "holdout": _kennzahlen_teil(holdout.kennzahlen),
        })
    return ergebnisse


def _kosten_stress_achtfach_positiv(eintrag: dict[str, Any]) -> bool:
    """Holdout bei 8× Kosten mit Trades und positivem Netto."""
    for stufe in eintrag.get("kosten_stress") or []:
        if float(stufe.get("faktor", 0.0)) == 8.0:
            teil = stufe.get("holdout") or {}
            return int(teil.get("trades", 0)) > 0 and float(teil.get("netto", 0.0)) > 0
    return False


def _diagnose(df: pd.DataFrame, trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Warum die Trades endeten und wie sie über Marktregime verteilt waren.

    Die Zahlen sind eine Diagnose, keine zusätzliche Bestehensbedingung. Sie
    machen sichtbar, ob eine Strategie vor allem an Stops, an Signalen, an
    einem Regime oder an zu wenigen Trades scheitert.
    """
    gruende = Counter(str(t.get("grund", "unbekannt")) for t in trades)
    bars = [float(t["bars"]) for t in trades if t.get("bars") is not None]
    return {
        "ausstiege": dict(sorted(gruende.items(), key=lambda paar: (-paar[1], paar[0]))),
        "gewinner": sum(1 for t in trades if float(t.get("netto", 0.0)) > 0),
        "verlierer": sum(1 for t in trades if float(t.get("netto", 0.0)) < 0),
        "avg_bars": round(sum(bars) / len(bars), 1) if bars else None,
        "min_bars": int(min(bars)) if bars else None,
        "max_bars": int(max(bars)) if bars else None,
        "regime_trend": _regime_aggregat(df, trades, "trend"),
        "regime_volatilitaet": _regime_aggregat(df, trades, "volatilitaet"),
    }


def _eintrag(
    u: Any, df: pd.DataFrame, strategie: Strategie, cfg: Config, grenzen: RisikoGrenzen,
    oeffnungen: dict[str, int] | None = None, fingerabdruck: str = "",
) -> dict[str, Any]:
    """Ein Kandidat mit Entwicklungs-, Walk-Forward- und Holdout-Zahlen."""
    auf = aufteilung(len(df), cfg, df["ts"])
    dev_n = auf[0] if auf else len(df)
    wf_start = auf[3][0] if auf else 0
    kombinationen = len(strategie.grid)
    p_wert = u.zufall_p_wert
    p_bonferroni = None if p_wert is None else round(min(1.0, p_wert * kombinationen), 4)

    holdout = dict(u.holdout or {})
    holdout_k = dict(holdout.get("kennzahlen") or {})
    wf_k = dict(u.out_of_sample or {})
    wf_benchmark = kaufen_halten_pct(df, wf_start, dev_n) if auf else 0.0
    holdout_benchmark = holdout.get("kaufen_halten_pct")
    deckel = float(cfg["risiko"]["max_position_pct"])
    entwicklung_k = dict(u.gesamt or {})
    entwicklung_benchmark = kaufen_halten_pct(df, 0, dev_n)
    entwicklung_benchmark_nur_deckel = skaliere_kaufen_halten_nur_deckel_pct(
        entwicklung_benchmark, positionsdeckel_pct=deckel,
    )
    wf_benchmark_nur_deckel = skaliere_kaufen_halten_nur_deckel_pct(
        wf_benchmark, positionsdeckel_pct=deckel,
    )
    holdout_benchmark_nur_deckel = skaliere_kaufen_halten_nur_deckel_pct(
        holdout_benchmark, positionsdeckel_pct=deckel,
    )
    entwicklung_benchmark_gedeckelt = skaliere_kaufen_halten_pct(
        entwicklung_benchmark, positionsdeckel_pct=deckel,
        zeit_im_markt_pct=entwicklung_k.get("zeit_im_markt_pct"),
    )
    wf_benchmark_gedeckelt = skaliere_kaufen_halten_pct(
        wf_benchmark, positionsdeckel_pct=deckel,
        zeit_im_markt_pct=wf_k.get("zeit_im_markt_pct"),
    )
    holdout_benchmark_gedeckelt = skaliere_kaufen_halten_pct(
        holdout_benchmark, positionsdeckel_pct=deckel,
        zeit_im_markt_pct=holdout_k.get("zeit_im_markt_pct"),
    )
    return {
        "symbol": u.symbol,
        "strategie": u.strategie,
        "beschreibung": u.beschreibung,
        "parameter": u.parameter,
        "parameterkombinationen": kombinationen,
        "urteil": u.urteil,
        "gruende": list(u.gruende),
        "erfuellt": list(u.erfuellt),
        "entwicklung": {
            "zeitraum": _zeitraum(df, 0, dev_n),
            "kennzahlen": entwicklung_k,
            "kaufen_halten_pct": entwicklung_benchmark,
            "kaufen_halten_nur_deckel_pct": entwicklung_benchmark_nur_deckel,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": mehrwert_pct(
                entwicklung_k.get("rendite_pct"), entwicklung_benchmark_nur_deckel
            ),
            "kaufen_halten_gedeckelt_pct": entwicklung_benchmark_gedeckelt,
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": mehrwert_pct(
                entwicklung_k.get("rendite_pct"), entwicklung_benchmark_gedeckelt
            ),
        },
        "walk_forward": {
            "zeitraum": _zeitraum(df, wf_start, dev_n),
            "kennzahlen": wf_k,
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
            "kennzahlen": holdout_k,
            "kaufen_halten_pct": holdout_benchmark,
            "kaufen_halten_nur_deckel_pct": holdout_benchmark_nur_deckel,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": mehrwert_pct(
                holdout_k.get("rendite_pct"), holdout_benchmark_nur_deckel
            ),
            "kaufen_halten_gedeckelt_pct": holdout_benchmark_gedeckelt,
            "mehrwert_gegen_kaufen_halten_pct": mehrwert_pct(
                holdout_k.get("rendite_pct"), holdout_benchmark
            ),
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": mehrwert_pct(
                holdout_k.get("rendite_pct"), holdout_benchmark_gedeckelt
            ),
            "bestanden": holdout.get("bestanden"),
            "gruende": list(holdout.get("gruende") or []),
        },
        "diagnose": _diagnose(df, list(u.trades or [])),
        "kosten_stress": _kosten_stress(df, u, strategie, cfg, grenzen),
        "robustheit_anteil": u.robustheit_anteil,
        "zufall_p_wert": p_wert,
        "zufall_p_wert_bonferroni": p_bonferroni,
        "monte_carlo_dd_p95": u.monte_carlo_dd_p95,
        "daten_fingerabdruck": fingerabdruck,
        "holdout_oeffnungen": {
            "pipeline": int((oeffnungen or {}).get("pipeline", 0)),
            "bericht": int((oeffnungen or {}).get("bericht", 0)),
        },
    }


def _mehrfachtest_aus_kandidaten(
    eintraege: list[dict[str, Any]], alpha: float,
) -> dict[str, Any]:
    """Fasst die p-Werte aller Kandidaten zu einer Korrektur zusammen.

    Nur Kandidaten mit p-Wert gelten als Test. ``parameterkombinationen``
    nennt die tatsächlich geprüften Rasterpunkte; der Richter und seine
    Schwellen bleiben unverändert.
    """
    ergebnis = mehrfachtest(
        [
            float(e["zufall_p_wert"]) for e in eintraege
            if e.get("zufall_p_wert") is not None
        ],
        alpha,
    )
    ergebnis["parameterkombinationen"] = sum(
        int(e.get("parameterkombinationen") or 0) for e in eintraege
    )
    return ergebnis


def erstelle_bericht(
    daten: dict[str, pd.DataFrame], cfg: Config, grenzen: RisikoGrenzen, *,
    quelle: str, commit: str = "", db: Facts, lauf: str,
) -> dict[str, Any]:
    """Prüft jede Strategie auf jedem Symbol und liefert den Bericht als Dict.

    Jede Holdout-Öffnung wird mit ``zweck='bericht'`` protokolliert. Der
    Bericht nennt je Datenbasis und Strategie, wie oft der Holdout geöffnet
    wurde, getrennt nach ``pipeline`` und ``bericht`` (H4). Jeder Kandidat
    wird ohne Validierung im Schattenbuch eingefroren; ein Fehler dabei bleibt
    eine Warnung und wird als ``schattenfehler`` gezählt.
    """
    fingerabdruecke = {
        symbol: fingerabdruck_aus_df(df, symbol, cfg.richter_zeitrahmen)
        for symbol, df in daten.items()
    }
    protokoll = HoldoutProtokoll(db, lauf, "bericht", fingerabdruecke)
    schatten_ok = 0
    schatten_fehler = 0
    roh: list[tuple[Any, pd.DataFrame, Strategie]] = []
    for symbol in sorted(daten):
        df = daten[symbol]
        for strategie in strategien(cfg).values():
            u = beurteile_walk_forward(df, symbol, strategie, cfg, grenzen)
            pruefe_holdout(u, df, strategie, cfg, grenzen, protokoll=protokoll)
            fp = fingerabdruecke[symbol]
            try:
                friere_im_bericht(
                    db, symbol=symbol, strategie=strategie.name,
                    parameter=u.parameter, urteil=u.urteil,
                    pruefpass={
                        "daten_fingerabdruck": str(
                            fp.get("daten_fingerabdruck") or ""
                        ),
                        "daten_bis": str(fp.get("daten_bis") or ""),
                        "strategie_version": strategie_version(strategie),
                    },
                    zeitrahmen=cfg.richter_zeitrahmen,
                )
                schatten_ok += 1
            except Exception as exc:  # noqa: BLE001 - Bericht bleibt lesbar
                db.ereignis(
                    "warnung", "Schattenbuch",
                    f"Bericht {symbol} {strategie.name}: {exc}",
                )
                schatten_fehler += 1
            roh.append((u, df, strategie))

    zaehler = {
        symbol: db.holdout_oeffnungen(str(fp.get("daten_fingerabdruck") or ""))
        for symbol, fp in fingerabdruecke.items()
    }
    eintraege = [
        _eintrag(u, df, strategie, cfg, grenzen,
                 zaehler.get(u.symbol, {}).get((u.symbol, strategie.name)),
                 str(fingerabdruecke.get(u.symbol, {}).get("daten_fingerabdruck") or ""))
        for u, df, strategie in roh
    ]

    # Holm und BH korrigieren über alle Kandidaten dieses Berichts. Der Richter
    # und seine Schwellen bleiben unverändert; die Zahl dient nur der Einordnung.
    mehrfach = _mehrfachtest_aus_kandidaten(
        eintraege, float(cfg["validierung"]["max_zufall_p"])
    )

    bestanden = [e for e in eintraege if e["urteil"] == "bestanden"]
    benchmark_geschlagen = sum(
        1 for e in eintraege
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_pct") is not None
        and float(e["holdout"]["mehrwert_gegen_kaufen_halten_pct"]) > 0
    )
    benchmark_nur_deckel_geschlagen = sum(
        1 for e in eintraege
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_nur_deckel_pct") is not None
        and float(e["holdout"]["mehrwert_gegen_kaufen_halten_nur_deckel_pct"]) > 0
    )
    benchmark_gedeckelt_geschlagen = sum(
        1 for e in eintraege
        if e["holdout"].get("mehrwert_gegen_kaufen_halten_gedeckelt_pct") is not None
        and float(e["holdout"]["mehrwert_gegen_kaufen_halten_gedeckelt_pct"]) > 0
    )
    stress_achtfach = sum(1 for e in eintraege if _kosten_stress_achtfach_positiv(e))
    stress_messbar = sum(1 for e in eintraege if e.get("kosten_stress"))
    return {
        "schema": SCHEMA,
        "commit": commit,
        "zeitrahmen": cfg.richter_zeitrahmen,
        "datenquelle": quelle,
        "symbole": sorted(daten),
        "zeitraum": {
            "von": min((str(df["ts"].iloc[0])[:19] for df in daten.values()), default=""),
            "bis": max((str(df["ts"].iloc[-1])[:19] for df in daten.values()), default=""),
        },
        "zusammenfassung": {
            "kandidaten": len(eintraege),
            "bestanden": len(bestanden),
            "abgelehnt": sum(1 for e in eintraege if e["urteil"] == "abgelehnt"),
            "ohne_ausreichende_daten": sum(
                1 for e in eintraege if e["urteil"] not in ("bestanden", "abgelehnt")
            ),
            "strategien": sorted({e["strategie"] for e in eintraege}),
            "parameterkombinationen": mehrfach["parameterkombinationen"],
            "holdout_benchmark_geschlagen": benchmark_geschlagen,
            "holdout_benchmark_nur_deckel_geschlagen": benchmark_nur_deckel_geschlagen,
            "holdout_benchmark_gedeckelt_geschlagen": benchmark_gedeckelt_geschlagen,
            "kosten_stress_8x_holdout_positiv": stress_achtfach,
            "kosten_stress_messbar": stress_messbar,
            "schattenkandidaten": schatten_ok,
            "schattenfehler": schatten_fehler,
        },
        "kaufen_halten": {
            "positionsdeckel_pct": float(cfg["risiko"]["max_position_pct"]),
            "nur_deckel": "Marktrendite × Positionsdeckel; dauerhaft in der "
            "gedeckelten Grösse investiert, ohne Zeitfaktor",
            "gedeckelt": "Marktrendite × Positionsdeckel × Zeit im Markt; "
            "Marktrendite gleichmässig verteilt, Deckel voll genutzt",
            "richter": "Das Gate des Richters nutzt weiter die rohe Marktrendite.",
        },
        "mehrfachtest": mehrfach,
        "kandidaten": eintraege,
    }


def _prozent(wert: Any) -> str:
    return "–" if wert is None else f"{float(wert):.2f}"


def _kennzahl(eintrag: dict[str, Any], abschnitt: str, name: str) -> Any:
    return (eintrag[abschnitt].get("kennzahlen") or {}).get(name)


def rendere_markdown(bericht: dict[str, Any]) -> str:
    """Lesbare Fassung des Berichts; alle Zahlen stammen aus dem Dict."""
    z = bericht["zusammenfassung"]
    zeilen = [
        "# Strategie-Bericht",
        "",
        f"Zeitrahmen: **{bericht.get('zeitrahmen', 'unbekannt')}** · "
        f"Quelle: {bericht['datenquelle']} · Commit `{bericht['commit'] or 'unbekannt'}` · "
        f"Zeitraum {bericht['zeitraum']['von']} bis {bericht['zeitraum']['bis']}",
        "",
        f"Geprüft: **{z['kandidaten']}** Kandidaten aus {len(z['strategien'])} Strategien auf "
        f"{len(bericht['symbole'])} Symbolen, **{z['parameterkombinationen']}** "
        f"Parameterkombinationen. Bestanden: **{z['bestanden']}**, abgelehnt: "
        f"**{z['abgelehnt']}**, ohne ausreichende Daten: **{z['ohne_ausreichende_daten']}**. "
        f"Holdout-Benchmark geschlagen: **{z.get('holdout_benchmark_geschlagen', 0)}** roh "
        f"(100 % Kapital), **{z.get('holdout_benchmark_nur_deckel_geschlagen', 0)}** "
        f"mit reinem Positionsdeckel, "
        f"**{z.get('holdout_benchmark_gedeckelt_geschlagen', 0)}** "
        f"mit Deckel und Marktzeit.",
        f"Schattenbuch: **{z.get('schattenkandidaten', 0)}** Kandidaten "
        f"eingefroren, **{z.get('schattenfehler', 0)}** Fehler.",
        f"Bei 8× Kosten bleibt der Holdout bei "
        f"**{z.get('kosten_stress_8x_holdout_positiv', 0)}** von "
        f"**{z.get('kosten_stress_messbar', 0)}** messbaren Kandidaten positiv.",
        "",
    ]
    mehrfach = bericht.get("mehrfachtest") or {}
    if mehrfach.get("tests"):
        zeilen += [
            "## Mehrfachtest",
            "",
            f"Der Richter prüft jeden Kandidaten einzeln; Urteile, Gates und Schwellen "
            f"bleiben unverändert. Für die Korrektur zählen **{mehrfach['tests']}** "
            f"p-Werte aus **{mehrfach.get('parameterkombinationen', 0)}** "
            f"Parameterkombinationen (α = {float(mehrfach['alpha']):.2f}). "
            f"Holm (erste Schwelle {float(mehrfach['holm_schwelle']):.5f}): "
            f"**{mehrfach['holm_bestanden']} von {mehrfach['tests']}** bestehen. "
            f"Benjamini-Hochberg (q = {float(mehrfach['alpha']):.2f}): "
            f"**{mehrfach['bh_bestanden']} von {mehrfach['tests']}**.",
            "",
            "Holm hält die Wahrscheinlichkeit für mindestens einen Zufallstreffer "
            "klein; BH begrenzt den erwarteten Anteil falscher Treffer. Die "
            "Bonferroni-Spalte unten bleibt je Strategie gerechnet.",
            "",
        ]
    else:
        zeilen += [
            "## Mehrfachtest",
            "",
            "Kein Kandidat hat einen p-Wert; die Mehrfachtest-Auswertung entfällt.",
            "",
        ]
    zeilen += [
        "## Walk-Forward und versiegelter Holdout",
        "",
        "| Symbol | Strategie | Parameter | Trades | Netto % | PF | Sharpe | Sortino | "
        "max. DD % | Gebühren | Kosten % | EW $ | Ø Bars | K&H % | Holdout Netto % | "
        "Holdout K&H % | Holdout K&H gedeckelt % | Mehrwert gedeckelt % | p | "
        "p (Bonferroni) | MC-DD p95 % | Urteil |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        parameter = ", ".join(f"{k}={v}" for k, v in sorted((e["parameter"] or {}).items())) or "–"
        zeilen.append(
            f"| {e['symbol']} | {e['strategie']} | {parameter} | "
            f"{int(_kennzahl(e, 'walk_forward', 'trades') or 0)} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'rendite_pct'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'profit_factor'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'sharpe'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'sortino'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'max_drawdown_pct'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'gebuehren'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'kosten_anteil_pct'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'erwartungswert'))} | "
            f"{_prozent(_kennzahl(e, 'walk_forward', 'avg_halte_bars'))} | "
            f"{_prozent(e['walk_forward']['kaufen_halten_pct'])} | "
            f"{_prozent((e['holdout']['kennzahlen'] or {}).get('rendite_pct'))} | "
            f"{_prozent(e['holdout']['kaufen_halten_pct'])} | "
            f"{_prozent(e['holdout'].get('kaufen_halten_gedeckelt_pct'))} | "
            f"{_prozent(e['holdout'].get('mehrwert_gegen_kaufen_halten_gedeckelt_pct'))} | "
            f"{_prozent(e['zufall_p_wert'])} | {_prozent(e['zufall_p_wert_bonferroni'])} | "
            f"{_prozent(e['monte_carlo_dd_p95'])} | {e['urteil']} |"
        )
    zeilen += [
        "",
        "## Kaufen-und-Halten-Referenzen",
        "",
        "Drei Vergleichswerte im Holdout, alle aus derselben Marktrendite:",
        "",
        "- **K&H roh:** 100 % Kapital über das ganze Fenster. Diesen Wert nutzt "
        "das Pflicht-Gate des Richters.",
        "- **K&H nur Deckel:** Marktrendite × Positionsdeckel. Das ist der "
        "Ertrag eines Depots, das dauerhaft in der gedeckelten Grösse "
        "investiert bleibt, ohne Zeitfaktor.",
        "- **K&H gedeckelt:** zusätzlich × Zeit im Markt. Der Unterschied zur "
        "reinen Deckel-Referenz ist der Zeitfaktor.",
        "",
        "| Symbol | Strategie | Zeit im Markt % | Holdout Netto % | K&H roh % | "
        "K&H nur Deckel % | K&H gedeckelt % | Mehrwert roh pp | "
        "Mehrwert nur Deckel pp | Mehrwert gedeckelt pp |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        ho = e["holdout"]
        kennzahlen = ho.get("kennzahlen") or {}
        zeilen.append(
            f"| {e['symbol']} | {e['strategie']} | "
            f"{_prozent(kennzahlen.get('zeit_im_markt_pct'))} | "
            f"{_prozent(kennzahlen.get('rendite_pct'))} | "
            f"{_prozent(ho.get('kaufen_halten_pct'))} | "
            f"{_prozent(ho.get('kaufen_halten_nur_deckel_pct'))} | "
            f"{_prozent(ho.get('kaufen_halten_gedeckelt_pct'))} | "
            f"{_prozent(ho.get('mehrwert_gegen_kaufen_halten_pct'))} | "
            f"{_prozent(ho.get('mehrwert_gegen_kaufen_halten_nur_deckel_pct'))} | "
            f"{_prozent(ho.get('mehrwert_gegen_kaufen_halten_gedeckelt_pct'))} |"
        )
    zeilen += [
        "",
        "Der Zeitfaktor senkt bei positiver Marktrendite den Betrag der "
        "Referenz: Wer weniger im Markt ist, braucht weniger Rendite, um sie "
        "zu schlagen. Bei negativer Marktrendite verliert er entsprechend "
        "weniger; nur dann liegt die gedeckelte Referenz über der reinen "
        "Deckel-Referenz. Ein Kandidat, der nur die reine Deckel-Referenz "
        "schlägt, aber nicht die gedeckelte, verdankt seinen Vorsprung allein "
        "der geringeren Marktzeit. Wer auch die gedeckelte Referenz schlägt, "
        "überzeugt gegen Deckel und Zeit zusammen.",
        "",
    ]
    zeilen += [
        "", "## Kostentest",
        "",
        "Dieselben Testfenster und derselbe Holdout, gerechnet mit 1×, 2×, 4× und 8× "
        "Kosten (Provision bzw. Spread, Slippage, Finanzierung). Die Parameter stammen "
        "aus der Walk-Forward-Wahl zu Ist-Kosten; der Test ändert keine Auswahl. Die "
        "1×-Zeile ist die Kontrolle und muss den Zahlen oben entsprechen. Höhere "
        "Kosten verschieben auch die Füllpreise; die Zahl der Trades kann deshalb "
        "leicht abweichen.",
        "",
        "| Symbol | Strategie | Faktor | WF Trades | WF Netto % | WF PF | "
        "WF Gebühren | Holdout Trades | Holdout Netto % | Holdout PF |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        for stufe in e.get("kosten_stress") or []:
            wf = stufe.get("walk_forward") or {}
            ho = stufe.get("holdout") or {}
            zeilen.append(
                f"| {e['symbol']} | {e['strategie']} | {float(stufe['faktor']):.0f}× | "
                f"{int(wf.get('trades', 0))} | {_prozent(wf.get('rendite_pct'))} | "
                f"{_prozent(wf.get('profit_factor'))} | {_prozent(wf.get('gebuehren'))} | "
                f"{int(ho.get('trades', 0))} | {_prozent(ho.get('rendite_pct'))} | "
                f"{_prozent(ho.get('profit_factor'))} |"
            )
    zeilen += [
        "",
        "Kandidaten ohne gewählten Parameter haben keine Kostentest-Zeilen: "
        "Ohne Parameter gibt es keine Testfenster.",
    ]
    zeilen += ["", "## Holdout-Öffnungen", "",
               "| Symbol | Strategie | Datenbasis | Pipeline | Bericht |",
               "|---|---|---|---:|---:|"]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        o = e.get("holdout_oeffnungen") or {}
        basis = str(e.get("daten_fingerabdruck") or "")[:12] or "–"
        zeilen.append(
            f"| {e['symbol']} | {e['strategie']} | `{basis}` | "
            f"{int(o.get('pipeline', 0))} | {int(o.get('bericht', 0))} |"
        )
    zeilen += ["", "## Entwicklungsteil (vor dem Holdout)", "",
               "| Symbol | Strategie | Netto % | K&H % | K&H gedeckelt % | PF | Trades | Gebühren |",
               "|---|---|---:|---:|---:|---:|---:|---:|"]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        zeilen.append(
            f"| {e['symbol']} | {e['strategie']} | "
            f"{_prozent(_kennzahl(e, 'entwicklung', 'rendite_pct'))} | "
            f"{_prozent(e['entwicklung']['kaufen_halten_pct'])} | "
            f"{_prozent(e['entwicklung'].get('kaufen_halten_gedeckelt_pct'))} | "
            f"{_prozent(_kennzahl(e, 'entwicklung', 'profit_factor'))} | "
            f"{int(_kennzahl(e, 'entwicklung', 'trades') or 0)} | "
            f"{_prozent(_kennzahl(e, 'entwicklung', 'gebuehren'))} |"
        )
    zeilen += ["", "## Ausstiege der Walk-Forward-Trades", "",
               "| Symbol | Strategie | Trades | Gewinner | Verlierer | Ø Bars | Ausstiegsgründe |",
               "|---|---|---:|---:|---:|---:|---|"]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        d = e.get("diagnose") or {}
        gruende = ", ".join(f"{name}: {zahl}" for name, zahl in (d.get("ausstiege") or {}).items()) or "–"
        zeilen.append(
            f"| {e['symbol']} | {e['strategie']} | "
            f"{int(_kennzahl(e, 'walk_forward', 'trades') or 0)} | "
            f"{int(d.get('gewinner') or 0)} | {int(d.get('verlierer') or 0)} | "
            f"{_prozent(d.get('avg_bars'))} | {gruende} |"
        )
    zeilen += ["", "## Marktregime der Walk-Forward-Trades", "",
               "| Symbol | Strategie | Trend-Regime | Volatilitäts-Regime |",
               "|---|---|---|---|"]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["symbol"], x["strategie"])):
        d = e.get("diagnose") or {}
        def _regime_text(gruppen: dict[str, Any]) -> str:
            return "; ".join(
                f"{name}: {wert['trades']} Trades, {wert['netto']:.2f} USD, "
                f"{wert['trefferquote_pct']:.0f} % Treffer"
                for name, wert in (gruppen or {}).items()
            ) or "–"
        zeilen.append(
            f"| {e['symbol']} | {e['strategie']} | "
            f"{_regime_text(d.get('regime_trend') or {})} | "
            f"{_regime_text(d.get('regime_volatilitaet') or {})} |"
        )
    zeilen += ["", "## Urteile und Gründe", ""]
    for e in sorted(bericht["kandidaten"], key=lambda x: (x["urteil"] != "bestanden",
                                                          x["symbol"], x["strategie"])):
        zeilen.append(f"### {e['symbol']} · {e['strategie']} · {e['urteil']}")
        zeilen.append("")
        if e["gruende"]:
            zeilen.extend(f"- {grund}" for grund in e["gruende"])
        else:
            zeilen.append("- Keine Ablehnungsgründe.")
        zeilen.append("")
    zeilen += [
        "## Einordnung",
        "",
        "- Der versiegelte Holdout wird hier für jede Strategie geöffnet, damit auch "
        "abgelehnte Kandidaten Holdout-Zahlen haben. Für Auswahl und Handel gilt weiterhin: "
        "nur der beste Walk-Forward-Kandidat je Symbol wird geprüft (siehe `pipeline.py`).",
        "- Der p-Wert vergleicht gegen zufällig permutierte Renditen; die Bonferroni-Spalte "
        "multipliziert ihn mit der Zahl der getesteten Parameterkombinationen dieser Strategie. "
        "Der Abschnitt «Mehrfachtest» korrigiert zusätzlich über alle Kandidaten dieses "
        "Berichts (Holm und BH); er ändert kein Urteil und keine Schwelle.",
        "- Kauft-und-Halten-Werte (K&H) sind dieselben Kosten nicht enthalten; sie markieren "
        "nur die Marktrendite im jeweiligen Zeitraum. Die rohe Zahl unterstellt 100 % "
        "Kapital. «K&H nur Deckel» skaliert sie nur mit dem Positionsdeckel, «K&H "
        "gedeckelt» zusätzlich mit der Zeit im Markt. Die Differenz der beiden zeigt, "
        "ob ein Vorsprung aus weniger Exposure oder aus Marktzeit kommt. Das Gate des "
        "Richters nutzt weiter die rohe Zahl, damit Urteil und Schwellen unverändert "
        "bleiben.",
        "- Der Kostentest ist eine Robustheitslesung, keine Bestehensbedingung: Er "
        "wiederholt dieselben Fenster mit vervielfachten Kosten und ändert weder Urteil "
        "noch Auswahl noch Handelsregel. Der Holdout wird mit demselben festen "
        "Parameter erneut gerechnet; es gibt keinen neuen Auswahlschritt und keine "
        "zweite Holdout-Öffnung im Protokoll.",
        "- Bei synthetischen oder Seed-Kerzen ist der Bericht **keine Marktaussage**, sondern "
        "eine Messung des Ablaufs.",
        "",
    ]
    return "\n".join(zeilen)


def schreibe_bericht(bericht: dict[str, Any], ordner: str | Path) -> tuple[Path, Path]:
    """Schreibt JSON und Markdown; gibt beide Pfade zurück."""
    ziel = Path(ordner)
    ziel.mkdir(parents=True, exist_ok=True)
    json_pfad = ziel / "strategie-bericht.json"
    md_pfad = ziel / "strategie-bericht.md"
    json_pfad.write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    md_pfad.write_text(rendere_markdown(bericht) + "\n", encoding="utf-8")
    return json_pfad, md_pfad
