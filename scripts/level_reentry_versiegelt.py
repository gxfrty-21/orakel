"""Erzeugt den Level-Reentry-Bericht auf h1-utc mit versiegeltem Holdout.

Der Bericht nutzt die manifestgebundene Stufe-1-A-Datenversion ``h1-utc`` und
die feste Stufe-1-Grenze ``2023-12-31``. Die Daten werden mit
``stufe1_a_lauf.lade_und_pruefe_symbol`` nur bis zur ersten Holdout-Kerze
gelesen; Holdout-Preise werden weder geladen noch an den Richter gegeben.
Bewertet wird ausschliesslich der Walk-Forward-Teil im Entwicklungsteil.
Seite B wird nicht geladen und nicht geprüft.

Der Holdout bleibt versiegelt. Alle Holdout-Felder im Bericht sind leer
(``null``); es gibt keine Holdout-Trades, keine Holdout-Rendite und kein
Holdout-Urteil. Die Konfiguration stammt aus ``config.toml`` und wird nur in
der Laufinstanz auf ``H1`` und die feste Grenze gesetzt; ``config.toml`` selbst
bleibt unverändert.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import level_reentry_pruefung as lr  # noqa: E402
import stufe1_a_lauf as lauf  # noqa: E402
import stufe1_datenversion as dv  # noqa: E402
from orakel.config import Config, RisikoGrenzen  # noqa: E402
from orakel.kern.backtest import backtest  # noqa: E402
from orakel.kern.db import jetzt  # noqa: E402
from orakel.kern.judge import _aggregiere, aufteilung, beurteile_walk_forward  # noqa: E402
from orakel.kern.strategies import Strategie  # noqa: E402
from orakel.strategiebericht import KOSTEN_FAKTOREN  # noqa: E402

SCHEMA = "level-reentry-pruefung.v1"
MANIFEST_PFAD = "artifacts/stufe1-pruefung/run-manifest-A-utc.json"
UNIVERSUM_PFAD = "artifacts/stufe1-pruefung/universum-A-utc.json"
KANDIDATEN_PFAD = "artifacts/stufe1-pruefung/kandidaten-A-utc.json"
QUALITAET_PFAD = "artifacts/stufe1-pruefung/qualitaet-A-utc.json"
STANDARD_AUSGABE = "artifacts/level-reentry-utc"
VERFAHREN_HOLDOUT = (
    "Nur Entwicklung bis zur festen Stufe-1-Grenze 31.12.2023: Die erste "
    "Holdout-Kerze dient ausschliesslich als Zeitstempel-Grenze; Holdout-Preise "
    "werden nicht geladen und nicht an den Richter gegeben. Seite B wird nicht "
    "geladen. Alle Holdout-Felder bleiben leer."
)
HOLDOUT_GRUND = (
    "Holdout versiegelt: feste Stufe-1-Grenze 2023-12-31; Holdout-Preise "
    "wurden nicht geladen und nicht bewertet."
)

_KONTEXT: lauf.Laufkontext | None = None
_DATEN_ORDNER: Path | None = None
_KLASSE: str = ""


def _leere_kennzahlen() -> dict[str, Any]:
    return {name: None for name in lr.KENNZAHLEN}


def _kosten_stress_walk_forward(
    df: pd.DataFrame, u: Any, strategie: Strategie, cfg: Config,
    grenzen: RisikoGrenzen,
) -> list[dict[str, Any]]:
    """Kostentest nur auf den Walk-Forward-Fenstern; Holdout bleibt versiegelt."""
    if not u.parameter:
        return []
    auf = aufteilung(len(df), cfg, df["ts"])
    if auf is None:
        return []
    _, _, _, grenzen_idx = auf
    paare = list(zip(grenzen_idx, grenzen_idx[1:]))
    if len(u.walk_forward_folds) != len(paare):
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
        ergebnisse.append({
            "faktor": faktor,
            "walk_forward": lr.kennzahlen_teil(wf),
            "holdout": _leere_kennzahlen(),
            "holdout_geoeffnet": False,
        })
    return ergebnisse


def _pruefe_symbol_versiegelt(
    kontext: lauf.Laufkontext, symbol: str, daten_ordner: Path, klasse: str,
) -> dict[str, Any]:
    if symbol not in kontext.auswahl:
        raise SystemExit(f"Symbol nicht in Seite A: {symbol}")
    if kontext.holdout_grenze != "2023-12-31":
        raise RuntimeError(
            f"Feste Holdout-Grenze verletzt: {kontext.holdout_grenze!r}"
        )
    if not isinstance(klasse, str) or not klasse:
        raise RuntimeError("Datenklasse fehlt; Lauf wird abgebrochen")
    strategie = kontext.strategien["level_reentry"]
    cfg = kontext.cfg
    grenzen = kontext.grenzen
    df, info = lauf.lade_und_pruefe_symbol(kontext, symbol, daten_ordner, klasse)
    kerzen_dev = int(info["kerzen_dev"])
    if kerzen_dev < 1 or len(df) != kerzen_dev + 1:
        raise RuntimeError(f"Unerwartete Entwicklungsreihe für {symbol}")
    if str(df["ts"].iloc[kerzen_dev])[:19] < "2024-01-01 00:00:00":
        raise RuntimeError(f"Entwicklungsreihe reicht in den Holdout: {symbol}")
    u = beurteile_walk_forward(df, symbol, strategie, cfg, grenzen)
    if u.holdout or u.holdout_bestanden is not None or u.holdout_zugriff_id is not None:
        raise RuntimeError(f"Richter hat Holdout-Felder gesetzt: level_reentry/{symbol}")
    holdout_ab = str(info["holdout_ab"])[:19]
    if holdout_ab < "2024-01-01 00:00:00":
        raise RuntimeError(f"Holdout-Grenze unterschritten: {symbol}")
    if u.holdout_ab and str(u.holdout_ab)[:19] != holdout_ab:
        raise RuntimeError(
            f"Holdout-Grenze nicht eingehalten: level_reentry/{symbol}"
        )
    stress = _kosten_stress_walk_forward(df, u, strategie, cfg, grenzen)
    von = str(df["ts"].iloc[0])[:19]
    bis = str(df["ts"].iloc[kerzen_dev - 1])[:19]
    if bis >= "2024-01-01 00:00:00":
        raise RuntimeError(f"Entwicklung endet nicht vor der Holdout-Grenze: {symbol}")
    return {
        "symbol": symbol,
        "kerzen": kerzen_dev,
        "von": von,
        "bis": bis,
        "parameter": dict(u.parameter) if u.parameter else None,
        "urteil": u.urteil,
        "gruende": list(u.gruende),
        "erfuellt": list(u.erfuellt),
        "walk_forward": lr.kennzahlen_teil(u.out_of_sample),
        "walk_forward_fenster_bestanden_pct": (
            None if u.walk_forward_bestanden is None
            else round(float(u.walk_forward_bestanden) * 100, 0)
        ),
        "walk_forward_fenster": list(u.walk_forward_folds or []),
        "holdout": {
            "geoeffnet": False,
            "zeitraum": {"von": "2024-01-01 00:00:00", "bis": ""},
            "kennzahlen": _leere_kennzahlen(),
            "kaufen_halten_pct": None,
            "kaufen_halten_nur_deckel_pct": None,
            "kaufen_halten_gedeckelt_pct": None,
            "mehrwert_gegen_kaufen_halten_pct": None,
            "mehrwert_gegen_kaufen_halten_nur_deckel_pct": None,
            "mehrwert_gegen_kaufen_halten_gedeckelt_pct": None,
            "bestanden": None,
            "gruende": [HOLDOUT_GRUND],
        },
        "robustheit_anteil": u.robustheit_anteil,
        "zufall_p_wert": u.zufall_p_wert,
        "monte_carlo_dd_p95": u.monte_carlo_dd_p95,
        "kosten_stress": stress,
    }


def _worker_init(config_pfad_text: str) -> None:
    global _KONTEXT, _DATEN_ORDNER, _KLASSE
    kontext = lauf.lade_kontext(
        manifest_pfad=ROOT / MANIFEST_PFAD,
        config_pfad=Path(config_pfad_text),
        universum_pfad=ROOT / UNIVERSUM_PFAD,
        kandidaten_pfad=ROOT / KANDIDATEN_PFAD,
        qualitaet_pfad=ROOT / QUALITAET_PFAD,
    )
    if kontext.datenversion != "utc":
        raise SystemExit("Datenversion ist nicht utc")
    if kontext.holdout_grenze != "2023-12-31":
        raise SystemExit(
            f"Manifest-Holdout-Grenze ist {kontext.holdout_grenze}, erwartet 2023-12-31"
        )
    _KONTEXT = kontext
    _DATEN_ORDNER = _daten_ordner_pfad(kontext)
    _KLASSE = _klasse(kontext)


def _worker_einzel(symbol: str) -> dict[str, Any]:
    if _KONTEXT is None or _DATEN_ORDNER is None or not _KLASSE:
        raise RuntimeError("Worker-Kontext fehlt")
    return _pruefe_symbol_versiegelt(_KONTEXT, symbol, _DATEN_ORDNER, _KLASSE)


def _datenquelle(kontext: lauf.Laufkontext) -> str:
    ordner = _daten_ordner_rel(kontext)
    return f"{ordner} (Stufe-1-Aufbereitung, echte H1-Kerzen; nur Entwicklung bis 2023-12-31)"


def _relative_pfad(wert: Any) -> Any:
    if not isinstance(wert, str) or not wert:
        return wert
    pfad = Path(wert)
    try:
        return pfad.resolve().relative_to(ROOT.resolve()).as_posix()
    except (ValueError, OSError):
        return pfad.as_posix()


DATENORDNER_FEHLER = "Datenordner nicht aus der Manifestbindung ableitbar"


def _daten_ordner_rel(kontext: lauf.Laufkontext) -> str:
    binding = getattr(kontext, "binding", None)
    if not isinstance(binding, dict):
        raise SystemExit(DATENORDNER_FEHLER)
    roh = binding.get("datenversion")
    if not isinstance(roh, dict):
        raise SystemExit(DATENORDNER_FEHLER)
    manifest_wert = roh.get("manifest")
    if not isinstance(manifest_wert, str) or not manifest_wert.strip():
        raise SystemExit(DATENORDNER_FEHLER)
    manifest = Path(manifest_wert).expanduser()
    if not manifest.is_absolute():
        manifest = ROOT / manifest
    try:
        manifest_rel = manifest.resolve().relative_to(ROOT.resolve())
    except (ValueError, OSError):
        raise SystemExit(DATENORDNER_FEHLER) from None
    ordner = manifest_rel.parent
    if ordner == Path("."):
        raise SystemExit(DATENORDNER_FEHLER)
    return ordner.as_posix()


def _daten_ordner_pfad(kontext: lauf.Laufkontext) -> Path:
    return ROOT / _daten_ordner_rel(kontext)


def _schreibe_bericht_atomar(
    ziel: Path, json_text: str, md_text: str,
) -> tuple[Path, Path]:
    """Schreibt JSON und Markdown als Paar; bei einem Fehler bleibt nichts zurueck."""
    json_pfad = ziel / "level-reentry-pruefung.json"
    md_pfad = ziel / "level-reentry-pruefung.md"
    json_tmp = json_pfad.with_name(json_pfad.name + ".tmp")
    md_tmp = md_pfad.with_name(md_pfad.name + ".tmp")
    fehlende_ordner: list[Path] = []
    aktuell = ziel
    while not aktuell.exists():
        fehlende_ordner.append(aktuell)
        if aktuell.parent == aktuell:
            break
        aktuell = aktuell.parent
    sicherungen: list[tuple[Path, Path]] = []
    ersetzt: list[Path] = []
    try:
        ziel.mkdir(parents=True, exist_ok=True)
        json_tmp.write_text(json_text, encoding="utf-8")
        md_tmp.write_text(md_text, encoding="utf-8")
        for ziel_datei in (json_pfad, md_pfad):
            if ziel_datei.exists():
                sicherung = ziel_datei.with_name(ziel_datei.name + ".bak")
                ziel_datei.replace(sicherung)
                sicherungen.append((ziel_datei, sicherung))
        for tmp_datei, ziel_datei in ((json_tmp, json_pfad), (md_tmp, md_pfad)):
            tmp_datei.replace(ziel_datei)
            ersetzt.append(ziel_datei)
    except BaseException:
        for ziel_datei in reversed(ersetzt):
            try:
                ziel_datei.unlink(missing_ok=True)
            except OSError:
                pass
        for ziel_datei, sicherung in reversed(sicherungen):
            try:
                sicherung.replace(ziel_datei)
            except OSError:
                pass
        for tmp_datei in (json_tmp, md_tmp):
            try:
                tmp_datei.unlink(missing_ok=True)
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
    return json_pfad, md_pfad


def _klasse(kontext: lauf.Laufkontext) -> str:
    raw = kontext.binding.get("datenversion") or {}
    if isinstance(raw, dict) and isinstance(raw.get("klasse"), str) and raw["klasse"]:
        return str(raw["klasse"])
    try:
        klasse = str(dv.lade_datenversion().klasse or "")
    except SystemExit as fehler:
        raise SystemExit(f"Datenklasse nicht bestimmbar: {fehler}") from fehler
    if not klasse:
        raise SystemExit("Datenklasse nicht bestimmbar: Profil liefert keine Klasse")
    return klasse


def _datenversion_bindung(
    kontext: lauf.Laufkontext, klasse: str,
) -> dict[str, Any]:
    roh = dict(kontext.binding.get("datenversion") or {})
    ergebnis = {
        schluessel: wert for schluessel, wert in roh.items()
        if schluessel not in ("profil", "manifest", "qualitaet_pfad")
    }
    ergebnis["version"] = "utc"
    ergebnis["profil"] = _relative_pfad(roh.get("profil"))
    ergebnis["daten_ordner"] = _daten_ordner_rel(kontext)
    ergebnis["klasse"] = klasse
    ergebnis["manifest"] = _relative_pfad(roh.get("manifest"))
    ergebnis["qualitaet_pfad"] = _relative_pfad(roh.get("qualitaet_pfad"))
    return ergebnis


class MarkdownAnpassungFehler(RuntimeError):
    """Eine erwartete Markdown-Anpassung fehlt oder ist nicht eindeutig."""


def _ersetze_markdown(text: str, alt: str, neu: str, name: str) -> str:
    anzahl = text.count(alt)
    if anzahl != 1:
        raise MarkdownAnpassungFehler(
            f"Markdown-Anpassung {name!r}: erwartet genau 1 Treffer, "
            f"gefunden {anzahl}"
        )
    return text.replace(alt, neu, 1)


def _markdown_urteilsueberschriften(text: str, erwartet: int) -> str:
    neu, anzahl = re.subn(
        r"(?m)^### (.+) · bestanden$",
        r"### \1 · bestanden (WF-Entwicklung)",
        text,
    )
    if anzahl != erwartet:
        raise MarkdownAnpassungFehler(
            "Markdown-Anpassung 'Urteilsüberschrift bestanden': "
            f"erwartet {erwartet} Treffer, gefunden {anzahl}"
        )
    return neu


def _markdown(bericht: dict[str, Any]) -> str:
    text = lr.rendere_markdown(bericht)
    hinweis = (
        "> **Versiegelter Holdout:** Der Bericht nutzt die feste Stufe-1-Grenze "
        "`2023-12-31` (Entwicklung bis `2024-01-01T00:00:00Z`). Holdout-Preise "
        "wurden weder geladen noch an den Richter gegeben; alle Holdout-Spalten "
        "bleiben leer. Bewertet wurde ausschliesslich der Walk-Forward-Teil im "
        "Entwicklungsteil; Seite B blieb versiegelt.\n\n"
    )
    text = _ersetze_markdown(
        text, "## Regeln", hinweis + "## Regeln", "Hinweis vor Regeln",
    )
    text = _ersetze_markdown(
        text,
        "Bestanden: **",
        "Entwicklungsurteil (nur Walk-Forward bis 2023-12-31): bestanden **",
        "Entwicklungsurteil",
    )
    text = _ersetze_markdown(
        text,
        "Besser als Kaufen und Halten: **0** roh, **0** nur mit Deckel, "
        "**0** mit Deckel und Marktzeit.",
        "Holdout nicht bewertet (versiegelt): Kaufen-und-Halten-Vergleich und "
        "8×-Holdout-Zähler entfallen.",
        "Holdout-Zähler in der Zusammenfassung",
    )
    text = _ersetze_markdown(
        text,
        "Bei 8× Kosten bleibt der Holdout bei **0** Kandidaten positiv.",
        "Der Holdout ist versiegelt; der Kostentest umfasst nur den "
        "Walk-Forward-Teil.",
        "8×-Holdout-Satz",
    )
    text = _ersetze_markdown(
        text,
        "Dieselben Testfenster und derselbe Holdout mit 1×, 2×, 4× und 8× Kosten. "
        "Die Parameter stammen aus der Wahl zu Ist-Kosten.",
        "Dieselben Walk-Forward-Testfenster mit 1×, 2×, 4× und 8× Kosten; der "
        "Holdout bleibt versiegelt. Die Parameter stammen aus der Wahl zu "
        "Ist-Kosten.",
        "Kostentest-Einleitung",
    )
    text = _ersetze_markdown(
        text,
        "## Ergebnisse\n\n",
        "## Ergebnisse\n\n"
        "Holdout-Spalten sind absichtlich leer (Holdout versiegelt). Die Spalte "
        "Urteil ist das Walk-Forward-Entwicklungsurteil bis 2023-12-31.\n\n",
        "Hinweis vor Ergebnistabelle",
    )
    text = _ersetze_markdown(
        text,
        "| Holdout Trades | Holdout Netto % | Holdout PF | K&H % | "
        "K&H nur Deckel % | K&H gedeckelt % | Mehrwert gedeckelt pp | Urteil |",
        "| Holdout Trades (versiegelt) | Holdout Netto % (versiegelt) | "
        "Holdout PF (versiegelt) | K&H % (versiegelt) | "
        "K&H nur Deckel % (versiegelt) | K&H gedeckelt % (versiegelt) | "
        "Mehrwert gedeckelt pp (versiegelt) | WF-Urteil (Entwicklung) |",
        "Ergebnistabelle",
    )
    erwartet = sum(
        1 for e in (bericht.get("kandidaten") or [])
        if isinstance(e, dict) and e.get("urteil") == "bestanden"
    )
    text = _markdown_urteilsueberschriften(text, erwartet)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument(
        "--symbol", nargs="*", default=None,
        help="Symbole aus Seite A; Standard: alle 1206 Seite-A-Symbole",
    )
    parser.add_argument("--ausgabe", default=STANDARD_AUSGABE)
    parser.add_argument(
        "--arbeiter", type=int, default=1,
        help="Parallele Worker-Prozesse (Standard 1); Ergebnis ist reihenfolge-stabil",
    )
    args = parser.parse_args()
    if args.arbeiter < 1:
        raise SystemExit("--arbeiter muss mindestens 1 sein")

    config_pfad = Path(args.config) if Path(args.config).is_absolute() else ROOT / args.config
    kontext = lauf.lade_kontext(
        manifest_pfad=ROOT / MANIFEST_PFAD,
        config_pfad=config_pfad,
        universum_pfad=ROOT / UNIVERSUM_PFAD,
        kandidaten_pfad=ROOT / KANDIDATEN_PFAD,
        qualitaet_pfad=ROOT / QUALITAET_PFAD,
    )
    if kontext.datenversion != "utc":
        raise SystemExit("Datenversion ist nicht utc")
    if kontext.holdout_grenze != "2023-12-31":
        raise SystemExit(
            f"Manifest-Holdout-Grenze ist {kontext.holdout_grenze}, erwartet 2023-12-31"
        )
    if kontext.cfg["validierung"].get("holdout_grenze") != "2023-12-31":
        raise SystemExit("Wirksame Konfiguration trägt nicht die feste Grenze 2023-12-31")
    if kontext.cfg["paper"].get("order_freigabe") is not False:
        raise SystemExit("order_freigabe ist nicht false; der Lauf wird abgebrochen")
    if "level_reentry" not in kontext.strategien:
        raise SystemExit("Strategie level_reentry ist im H1-Raster nicht registriert")
    strategie = kontext.strategien["level_reentry"]
    daten_ordner = _daten_ordner_pfad(kontext)
    klasse = _klasse(kontext)

    if args.symbol:
        ungueltig = sorted(set(args.symbol) - set(kontext.symbole_a))
        if ungueltig:
            raise SystemExit(
                "Symbole nicht in Seite A: " + ", ".join(ungueltig[:10])
            )
        symbole = sorted(set(args.symbol))
    else:
        symbole = sorted(kontext.symbole_a)
    if not symbole:
        raise SystemExit("Keine Symbole aus Seite A ausgewählt")

    start = time.perf_counter()
    if args.arbeiter > 1 and len(symbole) > 1:
        mp_ctx = multiprocessing.get_context("spawn")
        with ProcessPoolExecutor(
            max_workers=min(args.arbeiter, len(symbole)),
            mp_context=mp_ctx,
            initializer=_worker_init,
            initargs=(str(config_pfad),),
        ) as pool:
            kandidaten = []
            for nr, eintrag in enumerate(
                pool.map(_worker_einzel, symbole, chunksize=1), start=1,
            ):
                kandidaten.append(eintrag)
                if nr % 25 == 0 or nr == len(symbole):
                    print(f"geprüft {nr}/{len(symbole)} …", flush=True)
    else:
        kandidaten = []
        for nr, symbol in enumerate(symbole, start=1):
            kandidaten.append(
                _pruefe_symbol_versiegelt(kontext, symbol, daten_ordner, klasse)
            )
            if nr % 25 == 0 or nr == len(symbole):
                print(f"geprüft {nr}/{len(symbole)} …", flush=True)

    kandidaten.sort(key=lambda e: str(e["symbol"]))
    if [e["symbol"] for e in kandidaten] != symbole:
        raise RuntimeError("Ergebnisreihenfolge passt nicht zur Symbolauswahl")
    if any(e["symbol"] not in kontext.auswahl for e in kandidaten):
        raise RuntimeError("Nicht-Seite-A-Symbol im Ergebnis")

    zusammenfassung = {
        "kandidaten": len(kandidaten),
        "symbole": len(kandidaten),
        "bestanden": sum(1 for e in kandidaten if e["urteil"] == "bestanden"),
        "abgelehnt": sum(1 for e in kandidaten if e["urteil"] == "abgelehnt"),
        "ohne_parameter": sum(1 for e in kandidaten if not e.get("parameter")),
        "achtfach_holdout_positiv": 0,
        "schlaegt_kaufen_halten": 0,
        "schlaegt_kaufen_halten_nur_deckel": 0,
        "schlaegt_kaufen_halten_gedeckelt": 0,
        "walk_forward_trades": sum(
            int((e["walk_forward"] or {}).get("trades") or 0) for e in kandidaten
        ),
    }
    bindung_daten = _datenversion_bindung(kontext, klasse)
    bericht: dict[str, Any] = {
        "schema": SCHEMA,
        "strategie": strategie.name,
        "beschreibung": strategie.beschreibung,
        "zeitrahmen": "H1",
        "datenversion": "utc",
        "stand": jetzt(),
        "datenquelle": _datenquelle(kontext),
        "parameter_raster": list(strategie.grid),
        "symbole": symbole,
        "holdout": {
            "holdout_grenze": kontext.holdout_grenze,
            "entwicklung_bis_exklusiv_utc": kontext.holdout_beginn_utc,
            "holdout_beginn_utc": kontext.holdout_beginn_utc,
            "holdout_geoeffnet": False,
            "holdout_preise_an_richter": False,
            "seite_b_geoeffnet": False,
            "verfahren": VERFAHREN_HOLDOUT,
        },
        "bindung": {
            "manifest": {
                "datei": MANIFEST_PFAD,
                "sha256": (kontext.binding.get("manifest") or {}).get("sha256"),
            },
            "config": {
                "datei": _relative_pfad(str(config_pfad)),
                "text_sha256_lf": kontext.binding.get("config_text_sha256_lf"),
            },
            "datenversion": bindung_daten,
            "werkzeug": {
                "datei": "scripts/level_reentry_versiegelt.py",
                "text_sha256_lf": lauf.text_sha256_lf(Path(__file__).resolve()),
            },
        },
        "zusammenfassung": zusammenfassung,
        "kandidaten": kandidaten,
    }

    md_text = _markdown(bericht)
    json_text = json.dumps(bericht, ensure_ascii=False, indent=2) + "\n"
    ziel = Path(args.ausgabe)
    if not ziel.is_absolute():
        ziel = ROOT / ziel
    json_pfad, md_pfad = _schreibe_bericht_atomar(ziel, json_text, md_text + "\n")
    dauer = round(time.perf_counter() - start, 1)
    print(
        f"Fertig ({dauer}s): {zusammenfassung['kandidaten']} Kandidaten · "
        f"bestanden {zusammenfassung['bestanden']} · "
        f"abgelehnt {zusammenfassung['abgelehnt']} · "
        f"ohne Parameter {zusammenfassung['ohne_parameter']} · "
        f"WF-Trades {zusammenfassung['walk_forward_trades']} · "
        "Holdout versiegelt",
        flush=True,
    )
    print(f"Geschrieben: {json_pfad} und {md_pfad}", flush=True)
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
