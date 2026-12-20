#!/usr/bin/env python3
"""Neuer Qualitätsbericht für die manifestgebundene UTC-Datenversion (Seite A).

Der Lauf liest ausschliesslich die im Umrechnungsmanifest gebundenen
Seite-A-Symbole aus ``daten/stufe1/prepared/h1-utc``. Seite B wird nicht
gelesen. Geprüft wird jede Datei mit ``orakel.kern.data.pruefe_daten`` und
zusätzlich gegen das Umrechnungsmanifest (Ziel-SHA-256, Nicht-``ts``-SHA-256,
Zeilen, Segmente, UTC-Grenzen, ``dev_n``, ``session_break``) sowie gegen die
Abnahme-Kennzahlen im Manifest. Die neue Version bindet ausschliesslich an das
Umrechnungsmanifest und die Kandidatenliste; alte Bindungen wie
``qualitaet-A.json`` oder ``universum.json`` werden weder gelesen noch
überschrieben.

Das Ergebnis landet standardmässig als ``qualitaet-A-utc.json`` im
Qualitätsordner aus ``config/stufe1-utc.toml``. Schema
``stufe1-qualitaet-utc.v1``. Exit-Code 0 heisst «alle Kandidaten und
Invarianten bestanden», 1 heisst «Befund oder Abweichung». Es wird keine
Strategie gerechnet, kein Holdout geöffnet und ``config.toml`` nicht geändert.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

WURZEL = Path(__file__).resolve().parents[1]
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))
if str(WURZEL / "scripts") not in sys.path:
    sys.path.insert(0, str(WURZEL / "scripts"))

import stufe1_datenversion as dv  # noqa: E402
from stufe1_qualitaet import (  # noqa: E402
    STANDARD_STAND,
    _roh_fehler,
    _warnungsart,
    _zaehle,
)
from stufe1_universum import ENDE, STICHTAG, kennzahlen, zeige_zeit  # noqa: E402

from orakel.config import load_config  # noqa: E402
from orakel.kern.data import pruefe_daten  # noqa: E402

STICHTAG_TS = zeige_zeit(STICHTAG)
ENDE_TS = zeige_zeit(ENDE)
BERICHT_NAME = "qualitaet-A-utc.json"


def _relativ(pfad: Path) -> str:
    try:
        return Path(pfad).resolve().relative_to(WURZEL).as_posix()
    except ValueError:
        return str(pfad)


def _ts_anzeige(text: str) -> str:
    return str(text)[:19].replace("T", " ")


def _df_fuer_qualitaet(roh: pd.DataFrame) -> pd.DataFrame:
    df = roh.copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
    for spalte in ("open", "high", "low", "close", "real_volume"):
        df[spalte] = pd.to_numeric(df[spalte], errors="coerce")
    if "tick_volume" in df.columns:
        df["volume"] = pd.to_numeric(df["tick_volume"], errors="coerce").fillna(0.0)
    else:
        df["volume"] = 0.0
    return df[["ts", "open", "high", "low", "close", "volume", "real_volume"]]


def _vergleiche_manifest(ist: dict[str, Any], eintrag: dict[str, Any]) -> list[str]:
    erwartet = {
        "kerzen_dev": int(eintrag["dev_n"]),
        "kerzen_holdout": int(eintrag["zeilen"]) - int(eintrag["dev_n"]),
        "von": _ts_anzeige(eintrag["von_utc"]),
        "bis": _ts_anzeige(eintrag["bis_utc"]),
    }
    abweichungen: list[str] = []
    for feld, soll in erwartet.items():
        if ist.get(feld) != soll:
            abweichungen.append(
                f"Abweichung zum Umrechnungsmanifest: {feld} "
                f"{ist.get(feld)!r} statt {soll!r}"
            )
    return abweichungen


def _fehlerart(text: str) -> str:
    if "Abweichung zum Umrechnungsmanifest" in text:
        return "abweichung"
    if "weicht vom Umrechnungsmanifest ab" in text:
        return "abweichung"
    if "Doppelte Zeitstempel" in text or "doppelte Zeitstempel" in text:
        return "doppelte_zeitstempel"
    if "unmöglichem Hoch/Tief" in text:
        return "unmoegliche_kerzen"
    if "Preise kleiner oder gleich null" in text:
        return "preise"
    if "Häufigster Abstand" in text:
        return "takt"
    if "mindestens" in text and "Kerzen" in text:
        return "mindestkerzen"
    if "Datei" in text or "nicht lesbar" in text or "Dateidigest" in text:
        return "datei"
    if "Manifest" in text or "Profil" in text or "Seite A" in text:
        return "bindung"
    return "sonstiges"


def _fehlermeldung(ausnahme: BaseException) -> str:
    if isinstance(ausnahme, SystemExit):
        return str(ausnahme.code) if ausnahme.code is not None else "Abbruch"
    return str(ausnahme) or type(ausnahme).__name__


def pruefe_kandidat_utc(
    version: dv.Datenversion, symbol: str, cfg: Any, stand: pd.Timestamp,
) -> dict[str, Any]:
    """Prüft eine manifestgebundene UTC-Reihe der Seite A."""
    eintrag = version.eintraege[symbol]
    pfad = version.pfad(symbol)
    basis: dict[str, Any] = {
        "symbol": symbol,
        "datei": str(pfad),
        "ok": False,
        "kerzen": 0,
        "kerzen_dev": 0,
        "kerzen_holdout": 0,
        "dev_n": int(eintrag["dev_n"]),
        "von": "",
        "bis": "",
        "ziel_sha256": eintrag["ziel_sha256"],
        "nicht_ts_sha256": eintrag["nicht_ts_sha256"],
        "eet_zeilen": int(eintrag["eet_zeilen"]),
        "eest_zeilen": int(eintrag["eest_zeilen"]),
        "segmente": dict(eintrag["segmente"]),
        "session_break_1": int(eintrag["session_break_1"]),
        "von_utc": eintrag["von_utc"],
        "bis_utc": eintrag["bis_utc"],
        "fehler": [],
        "warnungen": [],
        "jahre": {},
    }
    try:
        roh = dv.lade_utc_roh(version, symbol, pfad=pfad)
        df = _df_fuer_qualitaet(roh)
    except (
        SystemExit, OSError, ValueError, KeyError,
        pd.errors.ParserError, pd.errors.EmptyDataError,
    ) as ausnahme:
        basis["fehler"] = [f"Datei nicht gebunden lesbar: {_fehlermeldung(ausnahme)}"]
        return basis
    roh_fehler = _roh_fehler(df)
    df_stand = (
        df.dropna(subset=["ts", "close"]).sort_values("ts").reset_index(drop=True)
    )
    ist = kennzahlen(df_stand, STICHTAG_TS, ENDE_TS)
    abweichungen = _vergleiche_manifest(ist, eintrag)
    q = pruefe_daten(df, symbol, cfg, timeframe="H1", jetzt=stand)
    if int(q.kerzen) != int(eintrag["zeilen"]):
        abweichungen.append(
            f"Abweichung zum Umrechnungsmanifest: kerzen {q.kerzen} "
            f"statt {eintrag['zeilen']}"
        )
    fehler = [*roh_fehler, *q.fehler, *abweichungen]
    basis.update({
        "ok": bool(q.ok and not roh_fehler and not abweichungen),
        "kerzen": int(q.kerzen),
        "kerzen_dev": int(ist["kerzen_dev"]),
        "kerzen_holdout": int(ist["kerzen_holdout"]),
        "von": str(ist["von"]),
        "bis": str(ist["bis"]),
        "fehler": fehler,
        "warnungen": list(q.warnungen),
        "jahre": dict(q.jahre),
    })
    return basis


def _pruefe_chunk(
    symbole: list[str], profil_pfad: str, daten_ordner: str,
    manifest_pfad: str, kandidaten_pfad: str, config_pfad: str, stand_iso: str,
) -> list[dict[str, Any]]:
    version = dv.lade_datenversion(
        Path(profil_pfad),
        daten_ordner=daten_ordner,
        manifest_pfad=manifest_pfad,
        kandidaten_pfad=kandidaten_pfad,
        pruefe_qualitaet=False,
    )
    cfg = load_config(Path(config_pfad)).fuer_zeitrahmen("H1")
    stand = pd.Timestamp(stand_iso)
    return [pruefe_kandidat_utc(version, symbol, cfg, stand) for symbol in symbole]


def erstelle_bericht(
    version: dv.Datenversion, config_pfad: Path, cfg: Any,
    stand: pd.Timestamp, eintraege: list[dict[str, Any]],
    *, ziel_pfad: Path | None = None,
) -> dict[str, Any]:
    fehler_texte = [f for e in eintraege for f in e.get("fehler", [])]
    warnung_texte = [w for e in eintraege for w in e.get("warnungen", [])]
    bestanden = sum(1 for e in eintraege if e.get("ok"))
    stale_alter = dv.stale_alter_werte(eintraege)
    erwartet = dv.erwartete_invarianten(version)
    gemessen = dv.gemessene_invarianten(version, eintraege)
    abweichungen = dv.vergleiche_invarianten(gemessen, erwartet, pruefe_extra=False)
    daten_cfg = cfg["daten"]
    zusammenfassung = {
        "kandidaten": len(eintraege),
        "geprueft": len(eintraege),
        "bestanden": bestanden,
        "fehlerhaft": len(eintraege) - bestanden,
        "mit_warnungen": sum(
            1 for e in eintraege if e.get("ok") and e.get("warnungen")
        ),
        "warnungen_gesamt": len(warnung_texte),
        "warnungsarten": _zaehle(warnung_texte, _warnungsart),
        "fehler_gesamt": len(fehler_texte),
        "fehlerarten": _zaehle(fehler_texte, _fehlerart),
        "stale_zeilen": len(stale_alter),
        "stale_alter_stunden": (
            [min(stale_alter), max(stale_alter)] if stale_alter else []
        ),
        "invarianten_bestanden": not abweichungen,
        "freigegeben": (
            bool(eintraege) and bestanden == len(eintraege) and not abweichungen
        ),
    }
    return {
        "schema": dv.QUALITAET_SCHEMA,
        "datenversion": "utc",
        "erstellt_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pruefzeitpunkt": stand.isoformat().replace("+00:00", "Z"),
        "quelle": {
            "daten": _relativ(version.daten_ordner),
            "klasse": version.klasse,
            "manifest": _relativ(version.manifest_pfad),
            "kandidaten": _relativ(version.kandidaten_pfad),
            "qualitaet": _relativ(ziel_pfad or version.qualitaet_pfad),
        },
        "bindung": {
            "manifest_sha256": version.manifest_sha256,
            "ziel_sha256_gesamt": version.ziel_sha256_gesamt,
            "quelle_sha256_gesamt": version.quelle_sha256_gesamt,
            "kandidaten_sha256": version.kandidaten_sha256,
            "kandidaten_datei_sha256": version.kandidaten_datei_sha256,
            "je_kandidat": (
                "Ziel-SHA-256, Nicht-ts-SHA-256, Zeilen, Segmente, UTC-Grenzen, "
                "dev_n und session_break gegen umrechnungsmanifest-A.json geprüft"
            ),
        },
        "regeln": {
            "pruefung": "orakel.kern.data.pruefe_daten",
            "zeitrahmen": "H1",
            "max_luecke_pct": float(daten_cfg["max_luecke_pct"]),
            "max_sprung_pct": float(daten_cfg["max_sprung_pct"]),
            "min_kerzen": int(daten_cfg["min_kerzen"]),
            "config_sha256": dv.datei_hash(Path(config_pfad)),
            "config_unveraendert": True,
            "zeitzone": version.zeitzone,
        },
        "invarianten": {
            "erwartet": erwartet,
            "gemessen": gemessen,
            "abweichungen": abweichungen,
        },
        "hinweis": (
            "Nur Seite A der neuen UTC-Datenversion. Seite B wurde nicht gelesen; "
            "es wurde keine Strategie gerechnet und kein Holdout geöffnet. "
            "Die Bindung erfolgt ausschliesslich an das Umrechnungsmanifest, die "
            "Kandidatenliste und die Abnahme-Kennzahlen; alte Bindungen wie "
            "qualitaet-A.json oder universum.json werden nicht wiederverwendet. "
            "O-pre bleibt UNVERIFIED und für UTC-empfindliche Auswertungen "
            "gesperrt_bis_freigabe. config.toml blieb unverändert."
        ),
        "zusammenfassung": zusammenfassung,
        "kandidaten": eintraege,
    }


def schreibe_bericht(ziel: Path, bericht: dict[str, Any]) -> Path:
    ziel = Path(ziel).expanduser().resolve()
    alt = (WURZEL / "artifacts/stufe1-pruefung/qualitaet-A.json").resolve()
    if ziel.name == "qualitaet-A.json" or ziel == alt:
        raise SystemExit(
            "Der neue UTC-Qualitätsbericht darf qualitaet-A.json nicht "
            "überschreiben; Zielpfad ist qualitaet-A-utc.json"
        )
    ziel.parent.mkdir(parents=True, exist_ok=True)
    tmp = ziel.with_name(ziel.name + ".tmp")
    tmp.write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    tmp.replace(ziel)
    return ziel


def _chunks(werte: list[str], groesse: int) -> list[list[str]]:
    return [werte[i:i + groesse] for i in range(0, len(werte), groesse)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profil", default=None)
    parser.add_argument("--daten", default=None)
    parser.add_argument("--klasse", default=None)
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--kandidaten", default=None)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument(
        "--qualitaet", default=None,
        help="Zielpfad des neuen Berichts (Standard: qualitaet-Pfad aus dem Profil)",
    )
    parser.add_argument(
        "--ausgabe", default=None,
        help="Zielordner für qualitaet-A-utc.json (nur wenn --qualitaet fehlt)",
    )
    parser.add_argument(
        "--stand", default=STANDARD_STAND,
        help="Prüfzeitpunkt für die Frischeprüfung (Standard: Datenstand)",
    )
    parser.add_argument("--arbeiter", type=int, default=8)
    args = parser.parse_args(argv)

    profil_pf = Path(args.profil).expanduser().resolve() if args.profil else dv.profil_pfad()
    try:
        version = dv.lade_datenversion(
            profil_pf,
            daten_ordner=args.daten,
            manifest_pfad=args.manifest,
            kandidaten_pfad=args.kandidaten,
            qualitaet_pfad=args.qualitaet,
            pruefe_qualitaet=False,
        )
    except SystemExit as ausnahme:
        raise SystemExit(f"Datenversion nicht verwendbar: {ausnahme}") from ausnahme
    if args.klasse is not None and args.klasse != version.klasse:
        raise SystemExit(
            f"--klasse {args.klasse!r} passt nicht zum Profil ({version.klasse!r})"
        )
    try:
        stand = pd.Timestamp(args.stand)
    except (TypeError, ValueError) as ausnahme:
        raise SystemExit(f"--stand ist kein gültiger Zeitpunkt: {args.stand}") from ausnahme
    if pd.isna(stand):
        raise SystemExit(f"--stand ist kein gültiger Zeitpunkt: {args.stand}")
    stand = stand.tz_localize("UTC") if stand.tzinfo is None else stand.tz_convert("UTC")
    config_pfad = Path(args.config).expanduser().resolve()
    if not config_pfad.is_file():
        raise SystemExit(f"config.toml nicht gefunden: {config_pfad}")
    cfg = load_config(config_pfad).fuer_zeitrahmen("H1")

    symbole = list(version.symbole)
    stand_iso = stand.strftime(dv.TS_FORMAT)
    profil_arg = str(version.profil_pfad)
    daten_arg = str(version.daten_ordner)
    manifest_arg = str(version.manifest_pfad)
    kandidaten_arg = str(version.kandidaten_pfad)
    config_arg = str(config_pfad)
    eintraege: list[dict[str, Any]] = []
    if len(symbole) < 100 or args.arbeiter <= 1:
        for chunk in _chunks(symbole, 50):
            eintraege.extend(_pruefe_chunk(
                chunk, profil_arg, daten_arg, manifest_arg, kandidaten_arg,
                config_arg, stand_iso,
            ))
            print(
                f"{len(eintraege)} von {len(symbole)} Kandidaten geprüft …",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=max(1, args.arbeiter)) as pool:
            futures = [
                pool.submit(
                    _pruefe_chunk, chunk, profil_arg, daten_arg, manifest_arg,
                    kandidaten_arg, config_arg, stand_iso,
                )
                for chunk in _chunks(symbole, 25)
            ]
            for future in as_completed(futures):
                eintraege.extend(future.result())
                print(
                    f"{len(eintraege)} von {len(symbole)} Kandidaten geprüft …",
                    flush=True,
                )
    reihenfolge = {symbol: nummer for nummer, symbol in enumerate(symbole)}
    eintraege.sort(key=lambda e: reihenfolge[str(e["symbol"])])
    if args.qualitaet:
        ziel = Path(args.qualitaet)
    elif args.ausgabe:
        ziel = Path(args.ausgabe) / BERICHT_NAME
    else:
        ziel = version.qualitaet_pfad
    bericht = erstelle_bericht(
        version, config_pfad, cfg, stand, eintraege, ziel_pfad=ziel,
    )
    ziel = schreibe_bericht(ziel, bericht)
    if ziel.resolve() == version.qualitaet_pfad.resolve():
        dv.aktualisiere_qualitaets_pin(version.profil_pfad, dv.datei_hash(ziel))
    z = bericht["zusammenfassung"]
    print(
        f"Qualität UTC Seite A: {z['bestanden']}/{z['geprueft']} bestanden, "
        f"{z['fehlerhaft']} fehlerhaft, {z['mit_warnungen']} mit Warnungen"
    )
    for art, anzahl in z["fehlerarten"].items():
        print(f"  Fehler {art}: {anzahl}")
    for art, anzahl in z["warnungsarten"].items():
        print(f"  Warnung {art}: {anzahl}")
    for text in bericht["invarianten"]["abweichungen"]:
        print(f"  Invariante: {text}")
    print(
        f"Invarianten bestanden: {'ja' if z['invarianten_bestanden'] else 'nein'}; "
        f"Freigegeben: {'ja' if z['freigegeben'] else 'nein'}; geschrieben: {ziel}"
    )
    return 0 if z["freigegeben"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
