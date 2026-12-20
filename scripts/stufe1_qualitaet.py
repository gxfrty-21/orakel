#!/usr/bin/env python3
"""Prüft die Datenqualität der Seite A; Standard ist die UTC-Datenversion.

Im Standardbetrieb liest der Lauf ausschliesslich die über
``config/stufe1-utc.toml`` und das Umrechnungsmanifest gebundenen Seite-A-Dateien
aus ``prepared/h1-utc`` und delegiert an den UTC-Qualitätsbericht
(``qualitaet-A-utc.json``, Schema ``stufe1-qualitaet-utc.v1``). Die versiegelte
Seite B wird nicht gelesen; ``qualitaet-A.json`` wird nicht überschrieben.

Der bisherige Modus bleibt für den eingefrorenen Altbestand nutzbar, wenn
``--universum`` ausdrücklich angegeben wird. Dann werden Kandidatenliste,
Kandidatenhash, Datenhash, Regelnhash und Symbollistenhash gegen
``kandidaten-A.json`` und ``universum.json`` geprüft; für jede Kandidatendatei
werden Dateidigest, Reihendigest und Kennzahlen gegen ``universum.json``
geprüft. Das Ergebnis landet dann als ``qualitaet-A.json`` im Ausgabeordner.
Exit-Code 0 heisst «alle Kandidaten bestanden», 1 heisst «Befund oder
Abweichung».

Der Lauf rechnet keine Strategie, öffnet keinen Holdout und ändert keine
Konfiguration. Der Prüfzeitpunkt ``--stand`` ist der Datenstand für die
Frischeprüfung; Standard ist der 12.12.2026 um 00:00 UTC.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

WURZEL = Path(__file__).resolve().parents[1]
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))
if str(WURZEL / "scripts") not in sys.path:
    sys.path.insert(0, str(WURZEL / "scripts"))

from stufe1_universum import (  # noqa: E402
    ENDE,
    STICHTAG,
    datei_hash,
    kennzahlen,
    reihen_hash,
    zeige_zeit,
)

from orakel.config import load_config  # noqa: E402
from orakel.kern.data import pruefe_daten  # noqa: E402

STANDARD_STAND = "2026-12-12T00:00:00Z"
STICHTAG_TS = zeige_zeit(STICHTAG)
ENDE_TS = zeige_zeit(ENDE)


def _lies_json(pfad: Path) -> dict[str, Any]:
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar ({fehler})") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    return roh


def kandidaten_hash(kandidaten: list[dict[str, Any]]) -> str:
    """Kanonischer SHA-256 über die Kandidatenliste."""
    text = json.dumps(
        kandidaten, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def lade_eingefrorenen_stand(
    universum_pfad: Path, kandidaten_pfad: Path,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Lädt Universum und Kandidatenliste und prüft ihre Bindung."""
    universum = _lies_json(universum_pfad)
    bericht = _lies_json(kandidaten_pfad)
    if universum.get("schema") != "stufe1-universum.v1":
        raise SystemExit(f"{universum_pfad}: unerwartetes Schema")
    if bericht.get("schema") != "stufe1-kandidaten.v1":
        raise SystemExit(f"{kandidaten_pfad}: unerwartetes Schema")
    if bericht.get("phase") != "universum":
        raise SystemExit(f"{kandidaten_pfad}: Phase ist nicht 'universum'")
    kandidaten = bericht.get("kandidaten")
    if not isinstance(kandidaten, list) or not kandidaten:
        raise SystemExit(f"{kandidaten_pfad}: Kandidatenliste fehlt oder ist leer")
    symbole: list[str] = []
    for nummer, eintrag in enumerate(kandidaten, start=1):
        name = eintrag.get("symbol") if isinstance(eintrag, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise SystemExit(f"{kandidaten_pfad}: Kandidat {nummer} ohne Symbol")
        symbole.append(name)
    if len(set(symbole)) != len(symbole):
        raise SystemExit(f"{kandidaten_pfad}: doppelte Symbole in der Kandidatenliste")
    if kandidaten_hash(kandidaten) != bericht.get("kandidaten_sha256"):
        raise SystemExit(
            f"{kandidaten_pfad}: kandidaten_sha256 passt nicht zur Kandidatenliste"
        )
    for feld in ("daten_hash", "regeln_hash", "symbolliste_sha256"):
        if bericht.get(feld) != universum.get(feld):
            raise SystemExit(
                f"Eingefrorener Stand widersprüchlich: {feld} in "
                f"{kandidaten_pfad} und {universum_pfad} unterscheidet sich"
            )
    if bericht.get("kandidaten_sha256") != universum.get("kandidaten_a_sha256"):
        raise SystemExit(
            "Eingefrorener Stand widersprüchlich: kandidaten_sha256 passt nicht "
            "zu kandidaten_a_sha256"
        )
    roh_symbole = universum.get("symbole")
    if not isinstance(roh_symbole, list):
        raise SystemExit(f"{universum_pfad}: Feld 'symbole' fehlt oder ist keine Liste")
    eintraege: dict[str, dict[str, Any]] = {}
    for eintrag in roh_symbole:
        if isinstance(eintrag, dict) and isinstance(eintrag.get("symbol"), str):
            eintraege[eintrag["symbol"]] = eintrag
    seite_a = sorted(
        name for name, eintrag in eintraege.items()
        if eintrag.get("aufgenommen") is True and eintrag.get("seite") == "A"
    )
    if sorted(symbole) != seite_a:
        raise SystemExit(
            f"{kandidaten_pfad}: Kandidatenliste deckt nicht die Symbole der "
            "Seite A aus dem Universum"
        )
    auswahl = {name: eintraege[name] for name in symbole}
    return bericht, auswahl


def lade_roh(pfad: Path) -> pd.DataFrame:
    """Liest die Rohdatei ohne Bereinigung, damit Duplikate und Lücken auffallen."""
    df = pd.read_csv(pfad)
    fehlend = [
        spalte for spalte in ("ts", "open", "high", "low", "close", "real_volume")
        if spalte not in df.columns
    ]
    if fehlend:
        raise ValueError(f"Spalten fehlen: {', '.join(fehlend)}")
    df = df.copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
    for spalte in ("open", "high", "low", "close", "real_volume"):
        df[spalte] = pd.to_numeric(df[spalte], errors="coerce")
    if "tick_volume" in df.columns:
        df["volume"] = pd.to_numeric(df["tick_volume"], errors="coerce").fillna(0.0)
    else:
        df["volume"] = 0.0
    return df[["ts", "open", "high", "low", "close", "volume", "real_volume"]]


def _roh_fehler(df: pd.DataFrame) -> list[str]:
    fehler: list[str] = []
    anzahl_ts = int(df["ts"].isna().sum())
    if anzahl_ts:
        fehler.append(f"{anzahl_ts} Zeitstempel nicht lesbar")
    for spalte in ("open", "high", "low", "close"):
        anzahl = int(df[spalte].isna().sum())
        if anzahl:
            fehler.append(f"{anzahl} Kerzen mit unlesbaren Preisen ({spalte})")
    return fehler


def _vergleiche_stand(ist: dict[str, Any], eintrag: dict[str, Any]) -> list[str]:
    abweichungen: list[str] = []
    for feld in ("kerzen_dev", "kerzen_holdout", "von", "bis"):
        if ist.get(feld) != eintrag.get(feld):
            abweichungen.append(
                f"Abweichung zum eingefrorenen Stand: {feld} "
                f"{ist.get(feld)!r} statt {eintrag.get(feld)!r}"
            )
    for feld in ("preis_median_usd", "umsatz_median_usd"):
        links, rechts = ist.get(feld), eintrag.get(feld)
        if links is None or rechts is None:
            gleich = links is None and rechts is None
        else:
            gleich = math.isclose(
                float(links), float(rechts), rel_tol=1e-12, abs_tol=1e-9,
            )
        if not gleich:
            abweichungen.append(
                f"Abweichung zum eingefrorenen Stand: {feld} "
                f"{links!r} statt {rechts!r}"
            )
    return abweichungen


def _warnungsart(text: str) -> str:
    if "Lücken im Zeitraster" in text:
        return "luecken"
    if "Sprünge über" in text:
        return "spruenge"
    if "Keine Kerzen in" in text:
        return "jahresluecke"
    if "Daten veraltet" in text:
        return "veraltet"
    return "sonstiges"


def _fehlerart(text: str) -> str:
    if "Doppelte Zeitstempel" in text:
        return "doppelte_zeitstempel"
    if "unmöglichem Hoch/Tief" in text:
        return "unmoegliche_kerzen"
    if "Preise kleiner oder gleich null" in text:
        return "preise"
    if "Häufigster Abstand" in text:
        return "takt"
    if "mindestens" in text and "Kerzen" in text:
        return "mindestkerzen"
    if "Abweichung zum eingefrorenen Stand" in text:
        return "abweichung"
    if "Eingefrorener Eintrag ohne" in text:
        return "bindung"
    if "Datei" in text or "nicht lesbar" in text:
        return "datei"
    return "sonstiges"


def pruefe_kandidat(
    symbol: str, eintrag: dict[str, Any], pfad: Path, cfg: Any,
    stand: pd.Timestamp,
) -> dict[str, Any]:
    """Prüft eine Rohreihe und vergleicht sie mit dem eingefrorenen Eintrag."""
    basis = {
        "symbol": symbol, "datei": str(pfad), "ok": False,
        "kerzen": 0, "kerzen_dev": 0, "kerzen_holdout": 0, "von": "", "bis": "",
        "fehler": [], "warnungen": [], "jahre": {},
    }
    if not pfad.is_file():
        basis["fehler"] = [f"Datei fehlt: {pfad}"]
        return basis
    try:
        roh_hash = datei_hash(pfad)
        df = lade_roh(pfad)
    except (OSError, ValueError, KeyError) as fehler:
        basis["fehler"] = [f"Datei nicht lesbar: {fehler}"]
        return basis
    roh_fehler = _roh_fehler(df)
    df_stand = df.dropna(subset=["ts", "close"]).sort_values("ts").reset_index(drop=True)
    ist = kennzahlen(df_stand, STICHTAG_TS, ENDE_TS)
    abweichungen = _vergleiche_stand(ist, eintrag)
    for feld, wert in (
        ("datei_sha256", roh_hash),
        ("reihen_sha256", reihen_hash(df_stand)),
    ):
        soll = eintrag.get(feld)
        if soll is None:
            abweichungen.append(f"Eingefrorener Eintrag ohne {feld}")
        elif wert != soll:
            abweichungen.append(
                f"Abweichung zum eingefrorenen Stand: {feld} {wert} statt {soll}"
            )
    q = pruefe_daten(df, symbol, cfg, timeframe="H1", jetzt=stand)
    fehler = [*roh_fehler, *q.fehler, *abweichungen]
    basis.update({
        "ok": bool(q.ok and not roh_fehler and not abweichungen),
        "kerzen": q.kerzen,
        "kerzen_dev": int(ist["kerzen_dev"]),
        "kerzen_holdout": int(ist["kerzen_holdout"]),
        "von": str(ist["von"]),
        "bis": str(ist["bis"]),
        "fehler": fehler,
        "warnungen": list(q.warnungen),
        "jahre": dict(q.jahre),
    })
    return basis


def _zaehle(texte: list[str], art: Any) -> dict[str, int]:
    zaehler: dict[str, int] = {}
    for text in texte:
        schluessel = art(text)
        zaehler[schluessel] = zaehler.get(schluessel, 0) + 1
    return dict(sorted(zaehler.items()))


def pruefe_kandidaten(
    daten_ordner: Path, klasse: str, auswahl: dict[str, dict[str, Any]],
    cfg: Any, stand: pd.Timestamp,
) -> list[dict[str, Any]]:
    """Prüft alle Kandidaten; Fortschritt erscheint alle 100 Symbole."""
    ordner = daten_ordner / klasse
    if not ordner.is_dir():
        raise SystemExit(f"Klassenordner nicht gefunden: {ordner}")
    eintraege: list[dict[str, Any]] = []
    for nummer, (symbol, eintrag) in enumerate(auswahl.items(), start=1):
        pfad = ordner / f"{symbol}.csv.gz"
        eintraege.append(pruefe_kandidat(symbol, eintrag, pfad, cfg, stand))
        if nummer % 100 == 0 or nummer == len(auswahl):
            print(f"{nummer} von {len(auswahl)} Kandidaten geprüft …", flush=True)
    return eintraege


def erstelle_bericht(
    universum_pfad: Path, kandidaten_pfad: Path, kandidaten_bericht: dict[str, Any],
    daten_ordner: Path, klasse: str, stand: pd.Timestamp, cfg: Any,
    eintraege: list[dict[str, Any]],
) -> dict[str, Any]:
    """Baut den Qualitätsbericht mit Zusammenfassung und allen Kandidaten."""
    fehler_texte = [f for e in eintraege for f in e["fehler"]]
    warnung_texte = [w for e in eintraege for w in e["warnungen"]]
    bestanden = sum(1 for e in eintraege if e["ok"])
    zusammenfassung = {
        "kandidaten": len(eintraege),
        "geprueft": len(eintraege),
        "bestanden": bestanden,
        "fehlerhaft": len(eintraege) - bestanden,
        "mit_warnungen": sum(1 for e in eintraege if e["ok"] and e["warnungen"]),
        "warnungen_gesamt": len(warnung_texte),
        "warnungsarten": _zaehle(warnung_texte, _warnungsart),
        "fehler_gesamt": len(fehler_texte),
        "fehlerarten": _zaehle(fehler_texte, _fehlerart),
        "freigegeben": bool(eintraege) and bestanden == len(eintraege),
    }
    daten_cfg = cfg["daten"]
    return {
        "schema": "stufe1-qualitaet.v1",
        "erstellt_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pruefzeitpunkt": stand.isoformat().replace("+00:00", "Z"),
        "quelle": {
            "daten": str(daten_ordner),
            "klasse": klasse,
            "universum": str(universum_pfad),
            "kandidaten": str(kandidaten_pfad),
        },
        "bindung": {
            "daten_hash": kandidaten_bericht["daten_hash"],
            "symbolliste_sha256": kandidaten_bericht["symbolliste_sha256"],
            "regeln_hash": kandidaten_bericht["regeln_hash"],
            "kandidaten_sha256": kandidaten_bericht["kandidaten_sha256"],
            "je_kandidat": (
                "datei_sha256, reihen_sha256 und Kennzahlen gegen universum.json "
                "geprüft"
            ),
        },
        "regeln": {
            "pruefung": "orakel.kern.data.pruefe_daten",
            "zeitrahmen": "H1",
            "max_luecke_pct": float(daten_cfg["max_luecke_pct"]),
            "max_sprung_pct": float(daten_cfg["max_sprung_pct"]),
            "min_kerzen": int(daten_cfg["min_kerzen"]),
        },
        "hinweis": (
            "Nur Seite A. Seite B wurde nicht gelesen; es wurde keine Strategie "
            "gerechnet und kein Holdout geöffnet. Dateidigest, Reihendigest und "
            "Kennzahlen jeder A-Reihe wurden gegen den eingefrorenen Eintrag in "
            "universum.json geprüft. Die Zeitstempel werden wie im eingefrorenen "
            "Stufe-1-Bestand als UTC geführt."
        ),
        "zusammenfassung": zusammenfassung,
        "kandidaten": eintraege,
    }


def schreibe_bericht(ausgabe: Path, bericht: dict[str, Any]) -> Path:
    ziel = ausgabe / "qualitaet-A.json"
    ausgabe.mkdir(parents=True, exist_ok=True)
    tmp = ziel.with_name(ziel.name + ".tmp")
    tmp.write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    tmp.replace(ziel)
    return ziel


def _utc_argumente(args: argparse.Namespace) -> list[str]:
    """Übersetzt die Standardargumente für den getrennten UTC-Bericht."""
    werte: list[str] = ["--config", args.config, "--stand", args.stand]
    for flag, wert in (
        ("--profil", args.profil),
        ("--daten", args.daten),
        ("--klasse", args.klasse),
        ("--kandidaten", args.kandidaten),
        ("--ausgabe", args.ausgabe),
    ):
        if wert is not None:
            werte.extend([flag, wert])
    if args.arbeiter is not None:
        werte.extend(["--arbeiter", str(args.arbeiter)])
    return werte


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profil", default=None)
    parser.add_argument(
        "--daten", default=None,
        help="Standard: gebundener UTC-Datenordner aus config/stufe1-utc.toml",
    )
    parser.add_argument("--klasse", default=None)
    parser.add_argument(
        "--universum", default=None,
        help="Nur Altmodus: expliziter universum.json-Pfad",
    )
    parser.add_argument("--kandidaten", default=None)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument(
        "--ausgabe", default=None,
        help="Standard im UTC-Modus: qualitaet-Pfad aus dem Profil",
    )
    parser.add_argument(
        "--stand", default=STANDARD_STAND,
        help="Prüfzeitpunkt für die Frischeprüfung (Standard: Datenstand)",
    )
    parser.add_argument(
        "--arbeiter", type=int, default=None,
        help="Nur UTC-Modus: Anzahl paralleler Prüfprozesse",
    )
    args = parser.parse_args(argv)

    if args.universum is None:
        from stufe1_qualitaet_utc import main as utc_main

        return utc_main(_utc_argumente(args))

    daten_ordner = Path(args.daten or "daten/stufe1/prepared/h1")
    if not daten_ordner.is_dir():
        raise SystemExit(f"Datenordner nicht gefunden: {daten_ordner}")
    try:
        stand = pd.Timestamp(args.stand)
    except (TypeError, ValueError) as fehler:
        raise SystemExit(f"--stand ist kein gültiger Zeitpunkt: {args.stand}") from fehler
    if pd.isna(stand):
        raise SystemExit(f"--stand ist kein gültiger Zeitpunkt: {args.stand}")
    stand = stand.tz_localize("UTC") if stand.tzinfo is None else stand.tz_convert("UTC")
    cfg = load_config(Path(args.config)).fuer_zeitrahmen("H1")
    klasse = args.klasse or "Nasdaq"
    ausgabe = Path(args.ausgabe or "artifacts/stufe1-pruefung")
    universum_pfad = Path(args.universum)
    kandidaten_pfad = Path(
        args.kandidaten or "artifacts/stufe1-pruefung/kandidaten-A.json"
    )
    kandidaten_bericht, auswahl = lade_eingefrorenen_stand(
        universum_pfad, kandidaten_pfad,
    )
    eintraege = pruefe_kandidaten(
        daten_ordner, klasse, auswahl, cfg, stand,
    )
    bericht = erstelle_bericht(
        universum_pfad, kandidaten_pfad, kandidaten_bericht,
        daten_ordner, klasse, stand, cfg, eintraege,
    )
    ziel = schreibe_bericht(ausgabe, bericht)
    z = bericht["zusammenfassung"]
    print(
        f"Qualität Seite A: {z['bestanden']}/{z['geprueft']} bestanden, "
        f"{z['fehlerhaft']} fehlerhaft, {z['mit_warnungen']} mit Warnungen"
    )
    for art, anzahl in z["fehlerarten"].items():
        print(f"  Fehler {art}: {anzahl}")
    for art, anzahl in z["warnungsarten"].items():
        print(f"  Warnung {art}: {anzahl}")
    print(f"Freigegeben: {'ja' if z['freigegeben'] else 'nein'}; geschrieben: {ziel}")
    return 0 if z["freigegeben"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
