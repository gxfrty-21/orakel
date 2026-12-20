#!/usr/bin/env python3
"""Erzeugt das getrennte UTC-Laufmanifest für den Stufe-1-A-Lauf.

Das Manifest bindet ausschliesslich die manifestgebundene UTC-Datenversion
(``config/stufe1-utc.toml``), den neuen UTC-Qualitätsbericht, die getrennte
UTC-Universums- und Kandidatenliste, ``config.toml``, den Prüfplan, die
Strategien sowie die CODE_PFADE-UTC-Codebasis per SHA-256 je Datei. Das alte
``run-manifest-A.json`` und alle alten Artefakte bleiben unverändert. Seite B
wird nicht gelesen; es wird keine Strategie gerechnet und kein Holdout
geöffnet.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WURZEL = Path(__file__).resolve().parents[1]
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))
if str(WURZEL / "scripts") not in sys.path:
    sys.path.insert(0, str(WURZEL / "scripts"))

import stufe1_a_lauf as lauf  # noqa: E402
import stufe1_datenversion as dv  # noqa: E402

from level_reentry_pruefung import h1_config  # noqa: E402
from stufe1_qualitaet import lade_eingefrorenen_stand  # noqa: E402
from stufe1_universum import datei_hash  # noqa: E402

from orakel.evidenz import config_hash, strategie_version  # noqa: E402
from orakel.kern.strategies import strategien  # noqa: E402

STANDARD_MANIFEST = "artifacts/stufe1-pruefung/run-manifest-A-utc.json"
GRENZE = "2023-12-31"
BEGINN = "2024-01-01T00:00:00Z"


def _relativ(pfad: Path) -> str:
    try:
        return Path(pfad).resolve().relative_to(WURZEL).as_posix()
    except ValueError:
        return str(pfad)


def _datei_block(pfad: Path) -> dict[str, Any]:
    return {
        "pfad": _relativ(pfad),
        "bytes": int(pfad.stat().st_size),
        "sha256": datei_hash(pfad),
    }


def erstelle_manifest(
    *, manifest_pfad: Path, config_pfad: Path, pfad_universum: Path,
    pfad_kandidaten: Path, pfad_qualitaet: Path,
) -> tuple[dict[str, Any], str]:
    """Baut und schreibt das UTC-Laufmanifest samt Prüfsummendatei."""
    version = dv.lade_datenversion()
    if not pfad_universum.is_file():
        raise SystemExit(f"UTC-Universum nicht gefunden: {pfad_universum}")
    if not pfad_kandidaten.is_file():
        raise SystemExit(f"UTC-Kandidatenliste nicht gefunden: {pfad_kandidaten}")
    if not pfad_qualitaet.is_file():
        raise SystemExit(f"UTC-Qualitätsbericht nicht gefunden: {pfad_qualitaet}")
    if datei_hash(pfad_kandidaten) != version.kandidaten_datei_sha256:
        raise SystemExit(
            "UTC-Kandidatenliste passt nicht zur gebundenen UTC-Datenversion"
        )
    if datei_hash(pfad_qualitaet) != version.qualitaet_sha256:
        raise SystemExit(
            "UTC-Qualitätsbericht passt nicht zur gebundenen UTC-Datenversion"
        )
    qualitaet = lauf._lies_json(pfad_qualitaet)
    if qualitaet.get("schema") != dv.QUALITAET_SCHEMA:
        raise SystemExit("UTC-Qualitätsbericht hat ein unerwartetes Schema")
    lauf.dv.pruefe_qualitaetsbericht(version)

    universum = lauf._lies_json(pfad_universum)
    kandidaten_bericht, auswahl = lade_eingefrorenen_stand(
        pfad_universum, pfad_kandidaten,
    )
    if set(auswahl) != set(version.symbole):
        raise SystemExit(
            "UTC-Universum deckt nicht die gebundene Seite A der UTC-Datenversion"
        )
    for symbol in version.symbole:
        if auswahl[symbol].get("datei_sha256") != version.eintraege[symbol]["ziel_sha256"]:
            raise SystemExit(
                f"UTC-Universum-Dateidigest weicht vom Manifest ab: {symbol}"
            )
    if universum.get("schema") != "stufe1-universum.v1":
        raise SystemExit("UTC-Universum hat ein unerwartetes Schema")
    if kandidaten_bericht.get("schema") != "stufe1-kandidaten.v1":
        raise SystemExit("UTC-Kandidatenliste hat ein unerwartetes Schema")
    anzahl = len(version.symbole)
    for feld in ("daten_hash", "symbolliste_sha256", "regeln_hash"):
        if (
            universum.get(feld) != kandidaten_bericht.get(feld)
            or universum.get(feld) is None
        ):
            raise SystemExit(f"UTC-Universum und Kandidatenliste widersprechen: {feld}")
    if (
        kandidaten_bericht.get("kandidaten_sha256")
        != universum.get("kandidaten_a_sha256")
        or kandidaten_bericht.get("kandidaten_sha256") != version.kandidaten_sha256
    ):
        raise SystemExit("UTC-Kandidatenhash passt nicht zur Bindung")
    if (
        universum.get("zusammenfassung", {}).get("a") != anzahl
        or kandidaten_bericht.get("phase") != "universum"
    ):
        raise SystemExit("UTC-Universum passt nicht zur Kandidatenzahl")
    if lauf._manifest_wert(qualitaet, "zusammenfassung", "freigegeben") is not True:
        raise SystemExit("UTC-Qualitätsbericht ist nicht freigegeben")

    cfg = h1_config(str(config_pfad)).mit_holdout_grenze(GRENZE)
    if cfg["paper"].get("order_freigabe") is not False:
        raise SystemExit("order_freigabe ist nicht false; kein Manifest erzeugt")
    if cfg.richter_zeitrahmen != "H1":
        raise SystemExit(f"Richter-Zeitrahmen ist {cfg.richter_zeitrahmen}, erwartet H1")
    if cfg["validierung"].get("holdout_grenze") != GRENZE:
        raise SystemExit("Holdout-Grenze weicht ab")
    plan_pfad = WURZEL / "docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md"
    raster = strategien(cfg)
    raster_sha = {
        name: lauf.raster_hash(strategie.grid) for name, strategie in raster.items()
    }
    versionen = {
        name: strategie_version(strategie) for name, strategie in raster.items()
    }
    codebasis = lauf.codebasis_aktuell()
    git_status = lauf._git("status", "--porcelain", "--", *lauf.CODE_PFADE)
    kopf = lauf._git("rev-parse", "HEAD")
    basis_commit = kopf.stdout.strip() if kopf.returncode == 0 else ""
    werkzeug_pfad = Path(lauf.__file__).resolve()
    werkzeug_rel = _relativ(werkzeug_pfad)
    qualitaet_sha = datei_hash(pfad_qualitaet)
    profil_sha = datei_hash(version.profil_pfad)
    manifest_daten: dict[str, Any] = {
        "schema": lauf.SCHEMA_MANIFEST,
        "erstellt_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "vorab_versiegelt",
        "gegenstand": (
            "Stufe-1-A-Lauf auf Seite A der UTC-Datenversion h1-utc "
            "(nur Entwicklung bis 31.12.2023)"
        ),
        "commit": {
            "sha": basis_commit,
            "basis_sha": basis_commit,
            "rolle": (
                "Basis-Commit; die CODE_PFADE-UTC-Dateien sind zusätzlich per "
                "SHA-256 in codebasis gebunden"
            ),
            "arbeitsbaum_uncommittet": bool(git_status.stdout.strip()),
        },
        "codebasis": {
            "verfahren": (
                "SHA-256 über UTF-8-Bytes mit LF-Zeilenenden (CRLF/CR zu LF "
                "normalisiert); Verzeichnis orakel vollständig, feste Pfade "
                "für config.toml, Profil und Prüfskripte"
            ),
            "verzeichnisse": list(lauf.CODE_PFADE_UTC_VERZEICHNISSE),
            "dateien": codebasis,
        },
        "datenversion": {
            "version": "utc",
            "profil": _relativ(version.profil_pfad),
            "profil_sha256": profil_sha,
            "daten_ordner": _relativ(version.daten_ordner),
            "klasse": version.klasse,
            "manifest": _relativ(version.manifest_pfad),
            "manifest_sha256": version.manifest_sha256,
            "ziel_sha256_gesamt": version.ziel_sha256_gesamt,
            "nicht_ts_sha256_gesamt": str(
                version.manifest["ziel"]["nicht_ts_sha256_gesamt"]
            ),
            "quelle_sha256_gesamt": version.quelle_sha256_gesamt,
            "kandidaten": _relativ(pfad_kandidaten),
            "kandidaten_sha256": version.kandidaten_sha256,
            "kandidaten_datei_sha256": version.kandidaten_datei_sha256,
            "qualitaet": _relativ(pfad_qualitaet),
            "qualitaet_sha256": qualitaet_sha,
            "qualitaet_datei_sha256": qualitaet_sha,
            "zeitzone": version.zeitzone,
            "o_pre_status": version.o_pre_status,
            "o_pre_utc_sensitiv": version.o_pre_utc_sensitiv,
        },
        "hash_verfahren": {
            "artefaktdateien": "SHA-256 über unveränderte Dateibytes",
            "textdateien": (
                "SHA-256 über UTF-8-Bytes mit LF-Zeilenenden (CRLF/CR zu LF "
                "normalisiert)"
            ),
            "codebasis": (
                "SHA-256 je Datei unter orakel/, config.toml, "
                "config/stufe1-utc.toml und den CODE_PFADE-UTC-Skripten"
            ),
            "config_hash": (
                "orakel.evidenz.config_hash auf wirksamer H1-Konfiguration "
                "(h1_config) mit holdout_grenze"
            ),
            "strategieversion": "orakel.evidenz.strategie_version",
            "universums_hashes": (
                "von stufe1_universum.py im UTC-Modus erzeugt; daten_hash über "
                "Symbol, UTC-Zieldigest und UTC-Reihendigest der Seite A"
            ),
            "werkzeugversion": (
                "SHA-256 über UTF-8-Bytes mit LF-Zeilenenden (CRLF/CR zu LF "
                "normalisiert)"
            ),
        },
        "plan": {
            "datei": "docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md",
            "text_sha256_lf": lauf.text_sha256_lf(plan_pfad),
            "hash_verfahren": (
                "SHA-256 über UTF-8-Bytes mit LF-Zeilenenden (CRLF/CR zu LF "
                "normalisiert)"
            ),
        },
        "konfiguration": {
            "datei": "config.toml",
            "datei_text_sha256_lf": lauf.text_sha256_lf(config_pfad),
            "config_hash": config_hash(cfg),
            "profil": _relativ(version.profil_pfad),
            "profil_sha256": profil_sha,
            "hash_verfahren": (
                "config_hash nach orakel.evidenz.config_hash; Dateihash "
                "LF-normalisiert"
            ),
            "wirksam": {
                "richter_zeitrahmen": cfg.richter_zeitrahmen,
                "bars_pro_jahr": int(cfg["basis"]["bars_pro_jahr"]),
                "min_kerzen": int(cfg["daten"]["min_kerzen"]),
                "holdout_grenze": GRENZE,
            },
        },
        "holdout": {
            "holdout_grenze": GRENZE,
            "letzter_entwicklungstag_utc": GRENZE,
            "entwicklung_bis_exklusiv_utc": BEGINN,
            "holdout_beginn_utc": BEGINN,
            "datenstand_bis_utc": "2026-12-12T00:00:00Z",
            "seite_b_versiegelt": True,
            "seite_b_geoeffnet": False,
        },
        "versiegelung": {
            "strategie_gerechnet": False,
            "vollstaendiger_a_lauf_gerechnet": False,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "holdout_preise_an_richter": False,
            "keine_strategie_fuer_manifest_gerechnet": True,
            "hinweis": (
                "Das Manifest wurde ohne Strategierechnung und ohne "
                "Holdout-Auswertung erzeugt; gebunden sind die Werte der "
                "UTC-Qualitätsprüfung und des Universumsfilter-Laufs."
            ),
            "erwartete_paarliste": "artifacts/stufe1-pruefung/paare-A-utc.json",
            "erwartete_paarliste_status": "noch nicht erstellt",
        },
        "universum": {
            "datei": _datei_block(pfad_universum),
            "schema": universum.get("schema"),
            "datenversion": "utc",
            "stand": universum.get("stand"),
            "hashes": {
                "daten_hash": universum["daten_hash"],
                "symbolliste_sha256": universum["symbolliste_sha256"],
                "regeln_hash": universum["regeln_hash"],
                "kandidaten_a_sha256": universum["kandidaten_a_sha256"],
            },
            "zusammenfassung": {
                "reihen": universum["zusammenfassung"]["reihen"],
                "aufgenommen": universum["zusammenfassung"]["aufgenommen"],
                "a": universum["zusammenfassung"]["a"],
                "abgelehnt": universum["zusammenfassung"]["abgelehnt"],
                "seite_b_gelesen": False,
            },
            "seite_b": {
                "versiegelt": True,
                "geoeffnet": False,
                "gelesen": False,
                "hinweis": "Seite B wurde nicht gelesen und ist nicht Teil des UTC-Bestands.",
            },
            "datenversion_bindung": universum.get("datenversion_bindung"),
        },
        "kandidaten_a": {
            "datei": _datei_block(pfad_kandidaten),
            "schema": kandidaten_bericht.get("schema"),
            "phase": kandidaten_bericht.get("phase"),
            "datenversion": "utc",
            "stand": kandidaten_bericht.get("stand"),
            "anzahl": anzahl,
            "kandidaten_sha256": kandidaten_bericht["kandidaten_sha256"],
            "bindung": {
                "daten_hash": kandidaten_bericht["daten_hash"],
                "symbolliste_sha256": kandidaten_bericht["symbolliste_sha256"],
                "regeln_hash": kandidaten_bericht["regeln_hash"],
            },
        },
        "qualitaet_a": {
            "datei": _datei_block(pfad_qualitaet),
            "schema": qualitaet.get("schema"),
            "datenversion": "utc",
            "erstellt_utc": qualitaet.get("erstellt_utc"),
            "pruefzeitpunkt": qualitaet.get("pruefzeitpunkt"),
            "bindung": qualitaet.get("bindung"),
            "zusammenfassung": qualitaet.get("zusammenfassung"),
            "freigegeben": True,
        },
        "strategien": {
            "quelle": "orakel.kern.strategies.strategien(cfg_h1)",
            "version_verfahren": "orakel.evidenz.strategie_version",
            "anzahl": len(raster),
            "raster_kombinationen_gesamt": sum(len(s.grid) for s in raster.values()),
            "liste": {
                name: {
                    "version": versionen[name],
                    "raster_kombinationen": len(raster[name].grid),
                    "raster_sha256": raster_sha[name],
                }
                for name in sorted(raster)
            },
        },
        "regel_null_kandidaten": {
            "bedingung": "Die gültige Kandidatenliste paare-A-utc.json enthält null Paare.",
            "folge": (
                "Seite B wird nicht geöffnet. Stufe 1 endet mit dem Bericht "
                "«keine Kandidaten»."
            ),
            "verboten": [
                "Gates ändern", "Raster ändern", "Zeitraum ändern",
                "Schwellen senken", "Ersatzpaare ergänzen",
                "Seite B ohne Kandidaten öffnen",
            ],
            "quelle": "docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md, Abschnitt 5 und Abschnitt 6",
        },
        "pruefungen": {
            "bindung_geprueft": True,
            "datenversion_utc_geprueft": True,
            "codebasis_geprueft": True,
            "config_hash_nachgerechnet": True,
            "strategieversionen_nachgerechnet": True,
            "qualitaet_bindung_geprueft": True,
            "manifest_bindung_nachgeprueft": True,
            "seite_b_geoeffnet": False,
            "strategie_gerechnet": False,
            "holdout_geoeffnet": False,
        },
        "werkzeug": {
            "datei": werkzeug_rel,
            "sha256": lauf.text_sha256_lf(werkzeug_pfad),
        },
    }
    manifest_pfad.parent.mkdir(parents=True, exist_ok=True)
    roh = (
        json.dumps(manifest_daten, ensure_ascii=False, indent=2) + "\n"
    ).encode("utf-8")
    tmp = manifest_pfad.with_name(manifest_pfad.name + ".tmp")
    tmp.write_bytes(roh)
    tmp.replace(manifest_pfad)
    sha = hashlib.sha256(roh).hexdigest()
    sidecar = manifest_pfad.with_suffix(".sha256")
    sidecar.write_text(
        f"{sha}  {manifest_pfad.name}\n", encoding="utf-8", newline="\n"
    )
    try:
        lauf.lade_kontext(
            manifest_pfad=manifest_pfad,
            config_pfad=config_pfad,
            universum_pfad=pfad_universum,
            kandidaten_pfad=pfad_kandidaten,
            qualitaet_pfad=pfad_qualitaet,
            daten_ordner=version.daten_ordner,
            klasse=version.klasse,
        )
    except SystemExit as fehler:
        manifest_pfad.unlink(missing_ok=True)
        sidecar.unlink(missing_ok=True)
        raise SystemExit(
            "Erzeugtes UTC-Laufmanifest hat die Bindungsprüfung nicht bestanden: "
            f"{fehler}"
        ) from fehler
    return manifest_daten, sha


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=STANDARD_MANIFEST)
    parser.add_argument("--config", default="config.toml")
    parser.add_argument(
        "--universum", default="artifacts/stufe1-pruefung/universum-A-utc.json"
    )
    parser.add_argument(
        "--kandidaten", default="artifacts/stufe1-pruefung/kandidaten-A-utc.json"
    )
    parser.add_argument(
        "--qualitaet", default="artifacts/stufe1-pruefung/qualitaet-A-utc.json"
    )
    args = parser.parse_args(argv)

    manifest_pfad = Path(args.manifest)
    if not manifest_pfad.is_absolute():
        manifest_pfad = WURZEL / manifest_pfad
    config_pfad = Path(args.config)
    if not config_pfad.is_absolute():
        config_pfad = WURZEL / config_pfad
    universum_pfad = Path(args.universum)
    if not universum_pfad.is_absolute():
        universum_pfad = WURZEL / universum_pfad
    kandidaten_pfad = Path(args.kandidaten)
    if not kandidaten_pfad.is_absolute():
        kandidaten_pfad = WURZEL / kandidaten_pfad
    qualitaet_pfad = Path(args.qualitaet)
    if not qualitaet_pfad.is_absolute():
        qualitaet_pfad = WURZEL / qualitaet_pfad
    _, sha = erstelle_manifest(
        manifest_pfad=manifest_pfad,
        config_pfad=config_pfad,
        pfad_universum=universum_pfad,
        pfad_kandidaten=kandidaten_pfad,
        pfad_qualitaet=qualitaet_pfad,
    )
    print(f"Geschrieben: {manifest_pfad} (SHA-256 {sha})")
    print(f"Prüfsumme: {manifest_pfad.with_suffix('.sha256')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
