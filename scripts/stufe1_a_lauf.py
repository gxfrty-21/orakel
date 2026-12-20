#!/usr/bin/env python3
"""Führt den Stufe-1-A-Lauf nur auf Seite A und nur bis zur Holdout-Grenze aus.

Der Lauf folgt ``docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md``: Er liest
ausschließlich die eingefrorenen Symbole der Seite A (UTC:
``kandidaten-A-utc.json``; Altmodus: ``kandidaten-A.json``), prüft jede
Strategie im H1-Raster mit der eingefrorenen Konfiguration über
``beurteile_walk_forward`` und schreibt die Kandidatenliste ``paare-A.json``
beziehungsweise im UTC-Modus ``paare-A-utc.json``. Die Richter-Regeln,
Schwellen, das Raster und die Konfiguration bleiben unverändert.

Standard ist die manifestgebundene UTC-Datenversion aus
``config/stufe1-utc.toml`` mit dem getrennten Laufmanifest
``run-manifest-A-utc.json``. Vorab wird die Bindung geprüft: Run-Manifest samt
Prüfsumme, Datenversionsprofil, Umrechnungsmanifest, UTC-Qualitätsbericht,
Prüfplan, Konfigurations-Hash, Universums- und Kandidaten-Hashes,
Strategieversionen und Raster-Hashes, die Werkzeugversion, Dateidigest jeder
A-Reihe sowie der gebundene Codebaum unter ``orakel/``, ``config.toml``,
``config/stufe1-utc.toml`` und den Prüfskripten. Das neue Manifest bindet die
Codebasis per SHA-256 je Datei; das alte Manifest bleibt mit seiner
Commit-Bindung unverändert. Seite B wird weder geladen noch gelesen; im
Probelauf werden nur ausdrücklich genannte A-Symbole und Strategien gerechnet.

Der Holdout ist versiegelt. Für jede A-Reihe werden nur die Entwicklungskerzen
bis zur Grenze an den Richter gegeben; von der ersten Holdout-Kerze bleibt nur
der Zeitstempel als Grenzmarke stehen, Preis- und Volumenspalten sind leer.
Der Richter erhält damit keine Holdout-Preise. Jedes Ergebnis wird mit
``holdout_geoeffnet = false`` und ``seite_b_geoeffnet = false`` ausgewiesen.

Ein vollständiger Lauf schreibt ``paare-A.json`` und ``lauf-A.json`` (UTC:
``paare-A-utc.json`` und ``lauf-A-utc.json``) in den Ausgabeordner. Enthält
die Paarliste null Paare, bleibt Seite B versiegelt und Stufe 1 endet mit dem
Bericht «keine Kandidaten»; Gates, Raster, Zeitraum und Schwellen werden nicht
geändert und keine Ersatzpaare ergänzt. Ein Probelauf (``--probelauf --symbol
... --strategie ...``) schreibt nur ``probelauf-A.json`` beziehungsweise
``probelauf-A-utc.json`` und niemals eine Paarliste. Ein vollständiger Lauf
führt ein Journal (UTC: ``lauf-A-utc.journal.jsonl``) und setzt nach einer
Unterbrechung an der letzten gültigen Zeile fort.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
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
from level_reentry_pruefung import h1_config  # noqa: E402
from stufe1_qualitaet import lade_eingefrorenen_stand  # noqa: E402
from stufe1_universum import datei_hash  # noqa: E402

from orakel.config import Config, RisikoGrenzen, holdout_grenze_parsen  # noqa: E402
from orakel.evidenz import config_hash, strategie_version  # noqa: E402
from orakel.kern.judge import beurteile_walk_forward  # noqa: E402
from orakel.kern.strategies import Strategie, strategien  # noqa: E402

SCHEMA_MANIFEST = "stufe1-run-manifest.v1"
SCHEMA_PAARE = "stufe1-paare.v1"
SCHEMA_LAUF = "stufe1-lauf-A.v1"
SCHEMA_PROBELAUF = "stufe1-probelauf-A.v1"
SCHEMA_JOURNAL = "stufe1-lauf-journal.v1"
REGEL_NULL_KANDIDATEN = (
    "Enthält die gültige Kandidatenliste (paare-A.json im Altmodus, "
    "paare-A-utc.json im UTC-Modus) null Paare, wird Seite B nicht geöffnet. "
    "Stufe 1 endet mit dem Bericht «keine Kandidaten». Gates, Raster, Zeitraum "
    "und Schwellen werden nicht geändert, und es werden keine Ersatzpaare "
    "ergänzt."
)
KENNZAHLEN = (
    "trades", "netto", "rendite_pct", "profit_factor", "sharpe", "max_drawdown_pct",
    "gebuehren", "kosten_anteil_pct", "erwartungswert", "avg_halte_bars",
    "zeit_im_markt_pct",
)
CODE_PFADE = (
    "orakel",
    "config.toml",
    "scripts/level_reentry_pruefung.py",
    "scripts/stufe1_universum.py",
    "scripts/stufe1_qualitaet.py",
    "scripts/stufe1_a_lauf.py",
)
CODE_PFADE_UTC_DATEIEN = (
    "config.toml",
    "config/stufe1-utc.toml",
    "scripts/level_reentry_pruefung.py",
    "scripts/stufe1_universum.py",
    "scripts/stufe1_qualitaet.py",
    "scripts/stufe1_a_lauf.py",
    "scripts/stufe1_datenversion.py",
    "scripts/stufe1_qualitaet_utc.py",
)
CODE_PFADE_UTC_VERZEICHNISSE = ("orakel",)


@dataclass(slots=True)
class Laufkontext:
    """Geprüfte Bindung und wirksame Einstellungen eines Stufe-1-A-Laufs."""

    cfg: Config
    grenzen: RisikoGrenzen
    strategien: dict[str, Strategie]
    raster_sha256: dict[str, str]
    symbole_a: list[str]
    auswahl: dict[str, dict[str, Any]]
    holdout_grenze: str
    stichtag: pd.Timestamp
    holdout_beginn_utc: str
    binding: dict[str, Any]
    datenversion: str = "alt"
    datei_suffix: str = ""


def _lies_json(pfad: Path) -> dict[str, Any]:
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar ({fehler})") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    return roh


def _manifest_wert(manifest: dict[str, Any], *pfad: str) -> Any:
    wert: Any = manifest
    for name in pfad:
        if not isinstance(wert, dict) or name not in wert:
            raise SystemExit(
                "Manifest unvollständig: Feld fehlt (" + ".".join(pfad) + ")"
            )
        wert = wert[name]
    return wert


def text_sha256_lf(pfad: Path) -> str:
    """SHA-256 über UTF-8-Bytes mit LF-Zeilenenden (CRLF/CR zu LF normalisiert)."""
    try:
        text = pfad.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar ({fehler})") from fehler
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def raster_hash(grid: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> str:
    """SHA-256 über das kanonisch sortierte Parameterraster einer Strategie."""
    text = json.dumps(list(grid), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def paare_hash(paare: list[dict[str, Any]]) -> str:
    """Kanonischer SHA-256 über die eingefrorene Paarliste, unabhängig von der Reihenfolge."""
    sortiert = sorted(
        paare, key=lambda p: (str(p.get("strategie", "")), str(p.get("symbol", ""))),
    )
    text = json.dumps(sortiert, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _bindung_hash(bindung: dict[str, Any]) -> str:
    text = json.dumps(bindung, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def lade_manifest(pfad: Path) -> tuple[dict[str, Any], str]:
    """Liest das Manifest und prüft es gegen seine lokale Prüfsummendatei."""
    try:
        roh = pfad.read_bytes()
    except OSError as fehler:
        raise SystemExit(f"Manifest nicht lesbar: {pfad}: {fehler}") from fehler
    sha = hashlib.sha256(roh).hexdigest()
    sidecar = pfad.with_suffix(".sha256")
    try:
        text = sidecar.read_text(encoding="utf-8")
    except OSError as fehler:
        raise SystemExit(
            f"Manifest-Prüfsumme nicht lesbar: {sidecar}: {fehler}"
        ) from fehler
    treffer: list[str] = []
    for zeile in text.splitlines():
        teile = zeile.split()
        if not teile:
            continue
        if len(teile) < 2 or teile[1].lstrip("*") != pfad.name:
            raise SystemExit(f"Manifest-Prüfsumme hat ein unerwartetes Format: {sidecar}")
        treffer.append(teile[0].lower())
    if treffer != [sha]:
        raise SystemExit(
            f"Manifest-Prüfsumme passt nicht: {sidecar} nennt "
            f"{', '.join(treffer) or 'nichts'}, gemessen {sha}"
        )
    try:
        manifest = json.loads(roh.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as fehler:
        raise SystemExit(f"Manifest nicht lesbar: {pfad}: {fehler}") from fehler
    if not isinstance(manifest, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    if manifest.get("schema") != SCHEMA_MANIFEST:
        raise SystemExit(f"{pfad}: unerwartetes Schema")
    return manifest, sha


def _git(*argumente: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", "-C", str(WURZEL), *argumente],  # noqa: S607 - fester Programmname
        capture_output=True, text=True, timeout=20, check=False,
    )


def pruefe_codebasis(commit: str) -> str:
    """Prüft den gebundenen Codebaum gegen das Manifest und liefert HEAD."""
    if not isinstance(commit, str) or not commit:
        raise SystemExit("Manifest: commit.sha fehlt")
    try:
        vorhanden = _git("rev-parse", "--verify", f"{commit}^{{commit}}")
        if vorhanden.returncode != 0:
            raise SystemExit(f"Manifest-Commit nicht gefunden: {commit}")
        unterschied = _git("diff", "--quiet", commit, "--", *CODE_PFADE)
        if unterschied.returncode == 1:
            raise SystemExit(
                "Code unter orakel/, config.toml oder den Prüfskripten weicht "
                f"vom Manifest-Commit {commit} ab"
            )
        if unterschied.returncode != 0:
            raise SystemExit(
                "Codebasis konnte nicht mit dem Manifest-Commit verglichen werden: "
                + (unterschied.stderr or "").strip()
            )
        status = _git("status", "--porcelain", "--", *CODE_PFADE)
        if status.returncode != 0:
            raise SystemExit(
                "Codebasis-Status konnte nicht geprüft werden: "
                + (status.stderr or "").strip()
            )
        if status.stdout.strip():
            raise SystemExit(
                "Codebasis enthält ungebundene Änderungen oder neue Dateien unter "
                "orakel/, config.toml oder den Prüfskripten"
            )
        kopf = _git("rev-parse", "HEAD")
    except (OSError, subprocess.SubprocessError) as fehler:
        raise SystemExit(f"Git-Prüfung der Codebasis fehlgeschlagen: {fehler}") from fehler
    return kopf.stdout.strip() if kopf.returncode == 0 else ""


def codebasis_aktuell(
    dateien: tuple[str, ...] | None = None,
    verzeichnisse: tuple[str, ...] | None = None,
) -> dict[str, str]:
    """Liefert die aktuelle Dateibindung der CODE_PFADE-UTC-Dateien."""
    pfade = set(dateien if dateien is not None else CODE_PFADE_UTC_DATEIEN)
    for ordner_name in (
        verzeichnisse if verzeichnisse is not None else CODE_PFADE_UTC_VERZEICHNISSE
    ):
        basis = WURZEL / ordner_name
        if not basis.is_dir():
            raise SystemExit(f"Codebasis-Ordner fehlt: {basis}")
        for pfad in basis.rglob("*"):
            if not pfad.is_file() or "__pycache__" in pfad.parts:
                continue
            if pfad.suffix in (".pyc", ".pyo"):
                continue
            pfade.add(pfad.relative_to(WURZEL).as_posix())
    ergebnis: dict[str, str] = {}
    for rel in sorted(pfade):
        ergebnis[rel] = text_sha256_lf(WURZEL / rel)
    return ergebnis


def pruefe_codebasis_dateien(
    codebasis: Any,
    dateien: tuple[str, ...] | None = None,
    verzeichnisse: tuple[str, ...] | None = None,
) -> str:
    """Prüft die im UTC-Manifest gebundene Codebasis per Datei-SHA-256."""
    if not isinstance(codebasis, dict):
        raise SystemExit("Manifest: codebasis fehlt")
    manifest_dateien = codebasis.get("dateien")
    if not isinstance(manifest_dateien, dict) or not manifest_dateien:
        raise SystemExit("Manifest: codebasis.dateien fehlt oder ist leer")
    for pfad, sha in manifest_dateien.items():
        segmente = pfad.split("/") if isinstance(pfad, str) else []
        if (
            not isinstance(pfad, str) or not pfad
            or pfad.startswith("/") or "\\" in pfad or ":" in pfad
            or any(teil in ("", ".", "..") for teil in segmente)
        ):
            raise SystemExit(f"Manifest: ungültiger Codebasis-Pfad: {pfad!r}")
        if not isinstance(sha, str) or len(sha) != 64:
            raise SystemExit(f"Manifest: ungültiger Codebasis-Hash: {pfad}")
    ist = codebasis_aktuell(dateien=dateien, verzeichnisse=verzeichnisse)
    pflicht = set(dateien if dateien is not None else CODE_PFADE_UTC_DATEIEN)
    fehlende_pflicht = sorted(pflicht - set(manifest_dateien))
    if fehlende_pflicht:
        raise SystemExit(
            "Codebasis weicht vom Manifest ab: Pflichtdatei fehlt im Manifest: "
            + ", ".join(fehlende_pflicht[:5])
        )
    ungebunden = sorted((set(ist) - set(manifest_dateien)) - pflicht)
    if ungebunden:
        raise SystemExit(
            "Codebasis enthält ungebundene Änderungen oder neue Dateien unter "
            "orakel/, config.toml oder den Prüfskripten: "
            + ", ".join(ungebunden[:5])
        )
    fehlend = sorted(set(manifest_dateien) - set(ist))
    if fehlend:
        raise SystemExit(
            "Codebasis weicht vom Manifest ab: Datei fehlt: "
            + ", ".join(fehlend[:5])
        )
    geaendert = sorted(
        pfad for pfad, soll in manifest_dateien.items() if ist.get(pfad) != soll
    )
    if geaendert:
        raise SystemExit(
            "Code unter orakel/, config.toml oder den Prüfskripten weicht "
            "von der Manifest-Codebasis ab: " + ", ".join(geaendert[:5])
        )
    kopf = _git("rev-parse", "HEAD")
    return kopf.stdout.strip() if kopf.returncode == 0 else ""


def _pruefe_qualitaet_utc(
    qualitaet: dict[str, Any], manifest: dict[str, Any], version: dv.Datenversion,
    anzahl: int,
) -> None:
    if qualitaet.get("schema") != dv.QUALITAET_SCHEMA:
        raise SystemExit("Qualitätsbericht: unerwartetes Schema")
    if qualitaet.get("datenversion") != "utc":
        raise SystemExit("Qualitätsbericht: Datenversion ist nicht utc")
    if _manifest_wert(manifest, "qualitaet_a", "freigegeben") is not True:
        raise SystemExit("Manifest: Qualitätsbericht ist nicht als freigegeben gebunden")
    z = qualitaet.get("zusammenfassung")
    if not isinstance(z, dict):
        raise SystemExit("Qualitätsbericht: Zusammenfassung fehlt")
    if (
        z.get("kandidaten") != anzahl
        or z.get("geprueft") != anzahl
        or z.get("bestanden") != anzahl
        or z.get("fehlerhaft") != 0
        or z.get("freigegeben") is not True
        or z.get("invarianten_bestanden") is not True
    ):
        raise SystemExit(
            "Qualitätsbericht passt nicht zur Kandidatenzahl oder ist nicht bestanden"
        )
    bindung = qualitaet.get("bindung")
    if not isinstance(bindung, dict):
        raise SystemExit("Qualitätsbericht: Bindung fehlt")
    soll = {
        "manifest_sha256": version.manifest_sha256,
        "ziel_sha256_gesamt": version.ziel_sha256_gesamt,
        "quelle_sha256_gesamt": version.quelle_sha256_gesamt,
        "kandidaten_sha256": version.kandidaten_sha256,
        "kandidaten_datei_sha256": version.kandidaten_datei_sha256,
    }
    for feld, wert in soll.items():
        if bindung.get(feld) != wert:
            raise SystemExit(f"Qualitätsbindung weicht ab: {feld}")


def _pruefe_qualitaet(
    qualitaet: dict[str, Any], manifest: dict[str, Any], anzahl: int,
    hashes: dict[str, Any],
) -> None:
    if qualitaet.get("schema") != "stufe1-qualitaet.v1":
        raise SystemExit("Qualitätsbericht: unerwartetes Schema")
    if qualitaet.get("freigegeben") not in (None, True):
        raise SystemExit("Qualitätsbericht ist nicht freigegeben")
    if _manifest_wert(manifest, "qualitaet_a", "freigegeben") is not True:
        raise SystemExit("Manifest: Qualitätsbericht ist nicht als freigegeben gebunden")
    z = qualitaet.get("zusammenfassung")
    if not isinstance(z, dict):
        raise SystemExit("Qualitätsbericht: Zusammenfassung fehlt")
    if (
        z.get("kandidaten") != anzahl
        or z.get("geprueft") != anzahl
        or z.get("bestanden") != anzahl
        or z.get("fehlerhaft") != 0
        or z.get("freigegeben") is not True
    ):
        raise SystemExit(
            "Qualitätsbericht passt nicht zur Kandidatenzahl oder ist nicht bestanden"
        )
    bindung = qualitaet.get("bindung")
    if not isinstance(bindung, dict):
        raise SystemExit("Qualitätsbericht: Bindung fehlt")
    for feld in ("daten_hash", "symbolliste_sha256", "regeln_hash", "kandidaten_sha256"):
        soll = hashes.get("kandidaten_a_sha256") if feld == "kandidaten_sha256" else hashes.get(feld)
        if bindung.get(feld) != soll:
            raise SystemExit(f"Qualitätsbindung weicht ab: {feld}")


def lade_kontext(
    *, manifest_pfad: Path, config_pfad: Path, universum_pfad: Path,
    kandidaten_pfad: Path, qualitaet_pfad: Path,
    daten_ordner: Path | None = None, klasse: str | None = None,
) -> Laufkontext:
    """Prüft Manifest, Konfiguration, Artefakte und Strategien vor dem Lauf."""
    manifest, manifest_sha = lade_manifest(manifest_pfad)
    utc_block = manifest.get("datenversion")
    utc_modus = isinstance(utc_block, dict)
    version_utc: dv.Datenversion | None = None
    if utc_modus:
        if utc_block.get("version") != "utc":
            raise SystemExit("Manifest: datenversion.version ist nicht utc")
        try:
            version_utc = dv.lade_datenversion()
        except SystemExit as fehler:
            raise SystemExit(f"UTC-Datenversion nicht verwendbar: {fehler}") from fehler
        soll = {
            "manifest_sha256": version_utc.manifest_sha256,
            "ziel_sha256_gesamt": version_utc.ziel_sha256_gesamt,
            "quelle_sha256_gesamt": version_utc.quelle_sha256_gesamt,
            "kandidaten_sha256": version_utc.kandidaten_sha256,
            "kandidaten_datei_sha256": version_utc.kandidaten_datei_sha256,
            "qualitaet_sha256": version_utc.qualitaet_sha256,
        }
        for feld, wert in soll.items():
            if utc_block.get(feld) != wert:
                raise SystemExit(
                    f"Manifest: datenversion.{feld} weicht vom gebundenen Profil ab"
                )
        for feld, wert in (
            ("o_pre_status", version_utc.o_pre_status),
            ("o_pre_utc_sensitiv", version_utc.o_pre_utc_sensitiv),
            ("zeitzone", version_utc.zeitzone),
        ):
            if utc_block.get(feld) is not None and utc_block.get(feld) != wert:
                raise SystemExit(
                    f"Manifest: datenversion.{feld} weicht vom gebundenen Profil ab"
                )
        daten_rel = utc_block.get("daten_ordner")
        if not isinstance(daten_rel, str) or not daten_rel:
            raise SystemExit("Manifest: datenversion.daten_ordner fehlt")
        daten_manifest = Path(daten_rel)
        if not daten_manifest.is_absolute():
            daten_manifest = WURZEL / daten_manifest
        if daten_manifest.resolve() != version_utc.daten_ordner.resolve():
            raise SystemExit(
                "Manifest: datenversion.daten_ordner weicht vom gebundenen Profil ab"
            )
        if utc_block.get("klasse") is not None and (
            utc_block.get("klasse") != version_utc.klasse
        ):
            raise SystemExit("Manifest: datenversion.klasse weicht vom Profil ab")
        if daten_ordner is not None and Path(daten_ordner).expanduser().resolve() != (
            version_utc.daten_ordner.resolve()
        ):
            raise SystemExit(
                "Datenordner passt nicht zur gebundenen UTC-Datenversion"
            )
        if klasse is not None and klasse != version_utc.klasse:
            raise SystemExit("Klasse passt nicht zur gebundenen UTC-Datenversion")
        if "qualitaet_datei_sha256" in utc_block and utc_block[
            "qualitaet_datei_sha256"
        ] != datei_hash(version_utc.qualitaet_pfad):
            raise SystemExit(
                "Manifest: datenversion.qualitaet_datei_sha256 weicht ab"
            )
        if "profil_sha256" in utc_block and utc_block[
            "profil_sha256"
        ] != datei_hash(version_utc.profil_pfad):
            raise SystemExit("Manifest: datenversion.profil_sha256 weicht ab")
    if _manifest_wert(manifest, "versiegelung", "seite_b_geoeffnet") is not False:
        raise SystemExit("Manifest: Seite B ist nicht als ungeöffnet gebunden")
    if _manifest_wert(manifest, "holdout", "seite_b_versiegelt") is not True:
        raise SystemExit("Manifest: Seite B ist nicht als versiegelt gebunden")
    if _manifest_wert(manifest, "holdout", "seite_b_geoeffnet") is not False:
        raise SystemExit("Manifest: Seite B ist als geöffnet gebunden")

    plan_rel = _manifest_wert(manifest, "plan", "datei")
    if not isinstance(plan_rel, str) or not plan_rel:
        raise SystemExit("Manifest: plan.datei fehlt")
    plan_pfad = Path(plan_rel)
    if not plan_pfad.is_absolute():
        plan_pfad = WURZEL / plan_pfad
    plan_hash = text_sha256_lf(plan_pfad)
    if plan_hash != _manifest_wert(manifest, "plan", "text_sha256_lf"):
        raise SystemExit("Prüfplan passt nicht zum Manifest-Hash")

    config_text_hash = text_sha256_lf(config_pfad)
    if config_text_hash != _manifest_wert(
        manifest, "konfiguration", "datei_text_sha256_lf"
    ):
        raise SystemExit("config.toml passt nicht zum Manifest-Hash")

    grenze = _manifest_wert(manifest, "holdout", "holdout_grenze")
    if not isinstance(grenze, str):
        raise SystemExit("Manifest: holdout.holdout_grenze fehlt")
    try:
        tag = holdout_grenze_parsen(grenze)
    except ValueError as fehler:
        raise SystemExit(f"Manifest: ungültige Holdout-Grenze: {fehler}") from fehler
    if tag is None:
        raise SystemExit("Manifest: holdout.holdout_grenze fehlt")
    stichtag = pd.Timestamp(
        year=tag.year, month=tag.month, day=tag.day, tz="UTC",
    ) + pd.Timedelta(days=1)
    beginn = stichtag.strftime("%Y-%m-%dT%H:%M:%SZ")
    if _manifest_wert(manifest, "holdout", "entwicklung_bis_exklusiv_utc") != beginn:
        raise SystemExit("Manifest: Entwicklungsgrenze passt nicht zur Holdout-Grenze")
    if _manifest_wert(manifest, "holdout", "holdout_beginn_utc") != beginn:
        raise SystemExit("Manifest: Holdout-Beginn passt nicht zur Holdout-Grenze")

    try:
        cfg = h1_config(str(config_pfad)).mit_holdout_grenze(grenze)
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"Konfiguration nicht lesbar: {fehler}") from fehler
    if cfg["paper"].get("order_freigabe") is not False:
        raise SystemExit("order_freigabe ist nicht false; der Lauf wird abgebrochen")
    if cfg.richter_zeitrahmen != "H1":
        raise SystemExit(f"Richter-Zeitrahmen ist {cfg.richter_zeitrahmen}, erwartet H1")
    if cfg["validierung"].get("holdout_grenze") != grenze:
        raise SystemExit("Wirksame Konfiguration trägt nicht die Manifest-Holdout-Grenze")
    wirksam = _manifest_wert(manifest, "konfiguration", "wirksam")
    if int(cfg["basis"]["bars_pro_jahr"]) != int(
        _manifest_wert(manifest, "konfiguration", "wirksam", "bars_pro_jahr")
    ):
        raise SystemExit("Wirksame Jahresbasis weicht vom Manifest ab")
    if int(cfg["daten"]["min_kerzen"]) != int(
        _manifest_wert(manifest, "konfiguration", "wirksam", "min_kerzen")
    ):
        raise SystemExit("Wirksame Mindestkerzenzahl weicht vom Manifest ab")
    if wirksam.get("richter_zeitrahmen") != "H1":
        raise SystemExit("Manifest: wirksamer Richter-Zeitrahmen ist nicht H1")
    if wirksam.get("holdout_grenze") != grenze:
        raise SystemExit("Manifest: wirksame Holdout-Grenze weicht ab")
    cfg_hash = config_hash(cfg)
    if cfg_hash != _manifest_wert(manifest, "konfiguration", "config_hash"):
        raise SystemExit("config_hash passt nicht zum Manifest")

    for pfad, name in (
        (universum_pfad, "Universum"),
        (kandidaten_pfad, "Kandidatenliste"),
        (qualitaet_pfad, "Qualitätsbericht"),
    ):
        if not pfad.is_file():
            raise SystemExit(f"{name} nicht gefunden: {pfad}")
    if datei_hash(universum_pfad) != _manifest_wert(
        manifest, "universum", "datei", "sha256"
    ):
        raise SystemExit("Universum-Datei passt nicht zum Manifest-Hash")
    if datei_hash(kandidaten_pfad) != _manifest_wert(
        manifest, "kandidaten_a", "datei", "sha256"
    ):
        raise SystemExit("Kandidatenliste passt nicht zum Manifest-Hash")
    if datei_hash(qualitaet_pfad) != _manifest_wert(
        manifest, "qualitaet_a", "datei", "sha256"
    ):
        raise SystemExit("Qualitätsbericht passt nicht zum Manifest-Hash")

    universum = _lies_json(universum_pfad)
    kandidaten_bericht, auswahl = lade_eingefrorenen_stand(
        universum_pfad, kandidaten_pfad,
    )
    qualitaet = _lies_json(qualitaet_pfad)
    hashes = _manifest_wert(manifest, "universum", "hashes")
    if not isinstance(hashes, dict):
        raise SystemExit("Manifest: universum.hashes fehlt")
    for feld in ("daten_hash", "symbolliste_sha256", "regeln_hash"):
        if universum.get(feld) != hashes.get(feld):
            raise SystemExit(f"Universum-Bindung weicht vom Manifest ab: {feld}")
        if kandidaten_bericht.get(feld) != hashes.get(feld):
            raise SystemExit(f"Kandidatenbindung weicht vom Manifest ab: {feld}")
    if kandidaten_bericht.get("kandidaten_sha256") != hashes.get(
        "kandidaten_a_sha256"
    ):
        raise SystemExit("Kandidaten-Hash weicht vom Manifest ab")
    if _manifest_wert(manifest, "kandidaten_a", "kandidaten_sha256") != hashes.get(
        "kandidaten_a_sha256"
    ):
        raise SystemExit("Manifest: kandidaten_a.kandidaten_sha256 weicht ab")
    for feld in ("daten_hash", "symbolliste_sha256", "regeln_hash"):
        if _manifest_wert(manifest, "universum", "hashes", feld) != hashes.get(feld):
            raise SystemExit(f"Manifest: Universums-Hash weicht ab: {feld}")
    symbole_a = sorted(auswahl)
    anzahl = len(symbole_a)
    if _manifest_wert(manifest, "kandidaten_a", "anzahl") != anzahl:
        raise SystemExit("Anzahl der A-Kandidaten weicht vom Manifest ab")
    if _manifest_wert(manifest, "universum", "zusammenfassung", "a") != anzahl:
        raise SystemExit("Anzahl der A-Symbole im Universum weicht vom Manifest ab")
    for eintrag in auswahl.values():
        if not isinstance(eintrag.get("datei_sha256"), str) or len(
            eintrag["datei_sha256"]
        ) != 64:
            raise SystemExit("Eingefrorener Eintrag ohne gültigen Dateidigest")
    if utc_modus:
        if version_utc is None:
            raise SystemExit("UTC-Datenversion nicht geladen")
        if hashes.get("kandidaten_a_sha256") != version_utc.kandidaten_sha256:
            raise SystemExit("Kandidaten-Hash weicht vom gebundenen Profil ab")
        if datei_hash(kandidaten_pfad) != version_utc.kandidaten_datei_sha256:
            raise SystemExit(
                "Kandidatenliste passt nicht zur gebundenen UTC-Datenversion"
            )
        if datei_hash(qualitaet_pfad) != version_utc.qualitaet_sha256:
            raise SystemExit(
                "Qualitätsbericht passt nicht zur gebundenen UTC-Datenversion"
            )
        if set(symbole_a) != set(version_utc.symbole):
            raise SystemExit(
                "Kandidatenliste deckt nicht die gebundene Seite A der "
                "UTC-Datenversion"
            )
        for symbol in symbole_a:
            if str(auswahl[symbol].get("datei_sha256")) != str(
                version_utc.eintraege[symbol]["ziel_sha256"]
            ):
                raise SystemExit(
                    f"Dateidigest weicht vom Umrechnungsmanifest ab: {symbol}"
                )
        _pruefe_qualitaet_utc(qualitaet, manifest, version_utc, anzahl)
        try:
            dv.pruefe_qualitaetsbericht(version_utc)
        except SystemExit as fehler:
            raise SystemExit(
                f"UTC-Qualitätsbericht nicht verwendbar: {fehler}"
            ) from fehler
    else:
        _pruefe_qualitaet(qualitaet, manifest, anzahl, hashes)

    raster = strategien(cfg)
    manifest_liste = _manifest_wert(manifest, "strategien", "liste")
    if not isinstance(manifest_liste, dict) or set(raster) != set(manifest_liste):
        raise SystemExit("Strategien im H1-Raster weichen vom Manifest ab")
    raster_sha: dict[str, str] = {}
    versionen: dict[str, str] = {}
    for name in sorted(raster):
        strategie = raster[name]
        eintrag = manifest_liste[name]
        if not isinstance(eintrag, dict):
            raise SystemExit(f"Manifest: Strategieeintrag fehlt: {name}")
        version = strategie_version(strategie)
        r_hash = raster_hash(strategie.grid)
        if version != eintrag.get("version"):
            raise SystemExit(f"Strategieversion weicht vom Manifest ab: {name}")
        if len(strategie.grid) != eintrag.get("raster_kombinationen"):
            raise SystemExit(f"Rastergröße weicht vom Manifest ab: {name}")
        if r_hash != eintrag.get("raster_sha256"):
            raise SystemExit(f"Raster-Hash weicht vom Manifest ab: {name}")
        raster_sha[name] = r_hash
        versionen[name] = version
    if len(raster) != _manifest_wert(manifest, "strategien", "anzahl"):
        raise SystemExit("Anzahl der Strategien weicht vom Manifest ab")
    if sum(len(s.grid) for s in raster.values()) != _manifest_wert(
        manifest, "strategien", "raster_kombinationen_gesamt"
    ):
        raise SystemExit("Gesamtzahl der Rasterkombinationen weicht vom Manifest ab")

    codebasis = manifest.get("codebasis")
    if isinstance(codebasis, dict):
        commit = str((manifest.get("commit") or {}).get("sha", ""))
        head = pruefe_codebasis_dateien(codebasis)
    elif utc_modus:
        raise SystemExit("Manifest: codebasis fehlt im UTC-Laufmanifest")
    else:
        commit = _manifest_wert(manifest, "commit", "sha")
        head = pruefe_codebasis(commit)
    werkzeug_pfad = Path(__file__).resolve()
    try:
        werkzeug_rel = werkzeug_pfad.relative_to(WURZEL).as_posix()
    except ValueError:
        werkzeug_rel = werkzeug_pfad.name
    werkzeug_block = manifest.get("werkzeug")
    if not isinstance(werkzeug_block, dict):
        raise SystemExit("Manifest: werkzeug fehlt")
    if werkzeug_block.get("datei") != werkzeug_rel:
        raise SystemExit(
            f"Manifest: Werkzeugdatei passt nicht ({werkzeug_block.get('datei')!r} "
            f"statt {werkzeug_rel!r})"
        )
    werkzeug_sha = werkzeug_block.get("sha256")
    if (
        not isinstance(werkzeug_sha, str)
        or text_sha256_lf(werkzeug_pfad) != werkzeug_sha
    ):
        raise SystemExit("Werkzeugversion passt nicht zum Manifest-Hash")
    binding = {
        "manifest": {"datei": manifest_pfad.as_posix(), "sha256": manifest_sha},
        "commit": commit,
        "git_head": head,
        "config_hash": cfg_hash,
        "config_text_sha256_lf": config_text_hash,
        "plan_text_sha256_lf": plan_hash,
        "artefakte": {
            "universum_datei_sha256": datei_hash(universum_pfad),
            "kandidaten_a_datei_sha256": datei_hash(kandidaten_pfad),
            "qualitaet_a_datei_sha256": datei_hash(qualitaet_pfad),
        },
        "daten_hash": hashes["daten_hash"],
        "symbolliste_sha256": hashes["symbolliste_sha256"],
        "regeln_hash": hashes["regeln_hash"],
        "kandidaten_a_sha256": hashes["kandidaten_a_sha256"],
        "strategie_versionen": versionen,
        "raster_sha256": raster_sha,
        "werkzeug": {"datei": werkzeug_rel, "sha256": werkzeug_sha},
    }
    if utc_modus and version_utc is not None:
        binding["datenversion"] = {
            "version": "utc",
            "profil": version_utc.profil_pfad.as_posix(),
            "profil_sha256": datei_hash(version_utc.profil_pfad),
            "manifest": version_utc.manifest_pfad.as_posix(),
            "manifest_sha256": version_utc.manifest_sha256,
            "ziel_sha256_gesamt": version_utc.ziel_sha256_gesamt,
            "quelle_sha256_gesamt": version_utc.quelle_sha256_gesamt,
            "kandidaten_datei_sha256": version_utc.kandidaten_datei_sha256,
            "qualitaet_pfad": version_utc.qualitaet_pfad.as_posix(),
            "qualitaet_sha256": version_utc.qualitaet_sha256,
            "o_pre_status": version_utc.o_pre_status,
            "o_pre_utc_sensitiv": version_utc.o_pre_utc_sensitiv,
        }
    if isinstance(codebasis, dict):
        binding["codebasis"] = {
            "dateien": len(codebasis.get("dateien", {})),
            "sha256": _bindung_hash(codebasis),
        }
    return Laufkontext(
        cfg=cfg,
        grenzen=RisikoGrenzen.aus_config(cfg),
        strategien=raster,
        raster_sha256=raster_sha,
        symbole_a=symbole_a,
        auswahl=auswahl,
        holdout_grenze=grenze,
        stichtag=stichtag,
        holdout_beginn_utc=beginn,
        binding=binding,
        datenversion="utc" if utc_modus else "alt",
        datei_suffix="-utc" if utc_modus else "",
    )


def pruefe_alle_dateidigests(
    kontext: Laufkontext, daten_ordner: Path, klasse: str,
) -> None:
    """Prüft vor Beginn und vor dem Versiegeln alle A-Dateien gegen den Stand."""
    fehler: list[str] = []
    for symbol in kontext.symbole_a:
        pfad = daten_ordner / klasse / f"{symbol}.csv.gz"
        if not pfad.is_file():
            fehler.append(f"{symbol}: Datei fehlt")
        else:
            soll = kontext.auswahl[symbol].get("datei_sha256")
            ist = datei_hash(pfad)
            if ist != soll:
                fehler.append(f"{symbol}: Dateidigest {ist} statt {soll}")
        if len(fehler) >= 10:
            break
    if fehler:
        raise SystemExit(
            "Datenstand weicht vom eingefrorenen Stand ab: " + "; ".join(fehler)
        )


def lade_entwicklung_aus_datei(
    pfad: Path, stichtag: pd.Timestamp,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Liest die H1-Reihe nur bis zur ersten Holdout-Kerze.

    Die Datei wird zeilenweise gelesen und beim ersten Zeitstempel ab der
    Holdout-Grenze beendet. Holdout-Preise werden damit weder geladen noch an
    den Richter gegeben; nur der Zeitstempel dieser ersten Holdout-Kerze bleibt
    als leere Grenzmarke erhalten.
    """
    cutoff = stichtag.to_pydatetime()
    try:
        with gzip.open(pfad, "rt", encoding="utf-8", newline="") as datei:
            leser = csv.DictReader(datei)
            felder = leser.fieldnames or []
            for spalte in ("ts", "open", "high", "low", "close"):
                if spalte not in felder:
                    raise ValueError(f"Spalte fehlt: {spalte}")
            if "tick_volume" not in felder and "volume" not in felder:
                raise ValueError("Spalte fehlt: volume")
            hat_spread = "spread" in felder
            zeilen: list[dict[str, Any]] = []
            letzter_ts = None
            holdout_ab: str | None = None
            for zeile in leser:
                roh = zeile.get("ts")
                if not isinstance(roh, str) or not roh.strip():
                    raise ValueError("Zeitstempel fehlt")
                try:
                    ts = datetime.fromisoformat(roh.replace("Z", "+00:00"))
                except ValueError as fehler:
                    raise ValueError(f"Zeitstempel nicht lesbar: {roh!r}") from fehler
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                else:
                    ts = ts.astimezone(timezone.utc)
                if letzter_ts is not None and ts < letzter_ts:
                    raise ValueError("Zeitstempel nicht chronologisch")
                if ts >= cutoff:
                    holdout_ab = ts.strftime("%Y-%m-%d %H:%M:%S")
                    break
                letzter_ts = ts
                zeilen.append(zeile)
    except (OSError, UnicodeDecodeError, csv.Error) as fehler:
        raise ValueError(f"nicht lesbar: {fehler}") from fehler
    if not zeilen:
        raise ValueError("keine Kerzen vor der Holdout-Grenze")
    if holdout_ab is None:
        raise ValueError("keine Holdout-Kerze als Grenzmarke vorhanden")
    df = pd.DataFrame(zeilen).rename(columns={"tick_volume": "volume"}).copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
    spalten = ["ts", "open", "high", "low", "close", "volume"]
    for spalte in ("open", "high", "low", "close", "volume"):
        df[spalte] = pd.to_numeric(df[spalte], errors="coerce")
    if hat_spread:
        df["spread"] = pd.to_numeric(df["spread"], errors="coerce").fillna(0.0)
        spalten.append("spread")
    df = df[spalten].dropna().drop_duplicates(subset="ts", keep="last")
    df = df.sort_values("ts").reset_index(drop=True)
    if df.empty:
        raise ValueError("keine gültigen Entwicklungskerzen")
    sentinel = pd.DataFrame([{
        spalte: (pd.Timestamp(holdout_ab, tz="UTC") if spalte == "ts" else float("nan"))
        for spalte in df.columns
    }], columns=list(df.columns))
    ergebnis = pd.concat([df, sentinel], ignore_index=True)
    return ergebnis, {"kerzen_dev": int(len(df)), "holdout_ab": holdout_ab}


def lade_und_pruefe_symbol(
    kontext: Laufkontext, symbol: str, daten_ordner: Path, klasse: str,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Prüft den Dateidigest und liefert nur Entwicklung plus Holdout-Grenzmarke."""
    if symbol not in kontext.auswahl:
        raise SystemExit(f"Symbol nicht in Seite A: {symbol}")
    pfad = daten_ordner / klasse / f"{symbol}.csv.gz"
    if not pfad.is_file():
        raise SystemExit(f"H1-Datei fehlt: {pfad}")
    soll = kontext.auswahl[symbol].get("datei_sha256")
    ist = datei_hash(pfad)
    if ist != soll:
        raise SystemExit(
            f"H1-Datei {pfad} weicht vom eingefrorenen Stand ab "
            f"(Dateidigest {ist} statt {soll})"
        )
    try:
        return lade_entwicklung_aus_datei(pfad, kontext.stichtag)
    except ValueError as fehler:
        raise SystemExit(f"H1-Datei nicht lesbar: {pfad}: {fehler}") from fehler


def lade_entwicklung(
    df: pd.DataFrame, stichtag: pd.Timestamp,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Gibt nur Entwicklungskerzen plus eine leere Holdout-Grenzmarke an den Richter.

    Die erste Holdout-Kerze bleibt mit ihrem Zeitstempel als Grenze erhalten,
    damit der Richter die feste Holdout-Grenze auflösen kann. Ihre Preis- und
    Volumenspalten sind leer; Holdout-Kurse werden nie an den Richter gegeben.
    """
    if df.empty:
        raise ValueError("Reihe ist leer")
    if "ts" not in df.columns:
        raise ValueError("Reihe ohne Spalte ts")
    maske_dev = df["ts"] < stichtag
    dev = df.loc[maske_dev].reset_index(drop=True)
    holdout = df.loc[~maske_dev].reset_index(drop=True)
    if dev.empty:
        raise ValueError("keine Kerzen vor der Holdout-Grenze")
    if holdout.empty:
        raise ValueError("keine Holdout-Kerze als Grenzmarke vorhanden")
    if not dev["ts"].is_monotonic_increasing:
        raise ValueError("Entwicklungskerzen sind nicht chronologisch")
    sentinel = pd.DataFrame([{
        spalte: (holdout["ts"].iloc[0] if spalte == "ts" else float("nan"))
        for spalte in df.columns
    }], columns=list(df.columns))
    ergebnis = pd.concat([dev, sentinel], ignore_index=True)
    info = {
        "kerzen_dev": int(len(dev)),
        "holdout_kerzen_ausgeschlossen": int(len(holdout)),
        "holdout_ab": str(holdout["ts"].iloc[0])[:19],
    }
    return ergebnis, info


def bewerte_paar(
    df_entwicklung: pd.DataFrame, symbol: str, strategie: Strategie,
    cfg: Config, grenzen: RisikoGrenzen, holdout_ab: str,
) -> dict[str, Any]:
    """Bewertet ein Paar nur im Entwicklungsteil und verbietet Holdout-Felder."""
    start = time.perf_counter()
    u = beurteile_walk_forward(df_entwicklung, symbol, strategie, cfg, grenzen)
    if u.holdout or u.holdout_bestanden is not None or u.holdout_zugriff_id is not None:
        raise RuntimeError(
            f"Richter hat Holdout-Felder gesetzt: {strategie.name}/{symbol}"
        )
    if u.holdout_ab and str(u.holdout_ab)[:19] != str(holdout_ab)[:19]:
        raise RuntimeError(
            f"Holdout-Grenze nicht eingehalten: {strategie.name}/{symbol} "
            f"({u.holdout_ab!r} statt {holdout_ab!r})"
        )
    oos = u.out_of_sample if isinstance(u.out_of_sample, dict) else {}
    kandidat = bool(u.parameter) and u.urteil == "bestanden"
    return {
        "strategie": strategie.name,
        "symbol": symbol,
        "kandidat": kandidat,
        "urteil": u.urteil,
        "parameter": dict(u.parameter) if u.parameter else None,
        "gruende": list(u.gruende),
        "erfuellt": list(u.erfuellt),
        "walk_forward": {name: oos.get(name) for name in KENNZAHLEN},
        "walk_forward_fenster_bestanden_pct": (
            None if u.walk_forward_bestanden is None
            else round(float(u.walk_forward_bestanden) * 100, 0)
        ),
        "robustheit_anteil": u.robustheit_anteil,
        "zufall_p_wert": u.zufall_p_wert,
        "monte_carlo_dd_p95": u.monte_carlo_dd_p95,
        "parameterkombinationen": len(strategie.grid),
        "dauer_s": round(time.perf_counter() - start, 2),
    }


def baue_paare(
    eintraege: list[dict[str, Any]], raster_sha256: dict[str, str],
) -> list[dict[str, Any]]:
    """Baut die sortierte Paarliste aus allen bestandenen Entwicklungspaaren."""
    paare: list[dict[str, Any]] = []
    for eintrag in eintraege:
        if eintrag.get("kandidat") is not True or not eintrag.get("parameter"):
            continue
        strategie = str(eintrag["strategie"])
        if strategie not in raster_sha256:
            raise ValueError(f"Unbekannte Strategie im Kandidaten: {strategie}")
        paare.append({
            "strategie": strategie,
            "symbol": str(eintrag["symbol"]),
            "parameter": dict(eintrag["parameter"]),
            "raster_sha256": raster_sha256[strategie],
        })
    paare.sort(key=lambda p: (p["strategie"], p["symbol"]))
    return paare


def fasse_zusammen(
    eintraege: list[dict[str, Any]], strategien_namen: list[str],
) -> dict[str, Any]:
    """Zählt geprüfte, bestandene und abgelehnte Paare je Strategie."""
    je: dict[str, dict[str, Any]] = {}
    for name in sorted(strategien_namen):
        es = [e for e in eintraege if e.get("strategie") == name]
        je[name] = {
            "geprueft": len(es),
            "kandidaten": sum(1 for e in es if e.get("kandidat") is True),
            "abgelehnt": sum(1 for e in es if e.get("kandidat") is not True),
            "ohne_parameter": sum(1 for e in es if not e.get("parameter")),
            "walk_forward_trades": sum(
                int((e.get("walk_forward") or {}).get("trades") or 0) for e in es
            ),
        }
    return {
        "geprueft": len(eintraege),
        "kandidaten": sum(1 for e in eintraege if e.get("kandidat") is True),
        "abgelehnt": sum(1 for e in eintraege if e.get("kandidat") is not True),
        "je_strategie": je,
    }


def _stand() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _holdout_block(kontext: Laufkontext) -> dict[str, Any]:
    return {
        "holdout_grenze": kontext.holdout_grenze,
        "entwicklung_bis_exklusiv_utc": kontext.holdout_beginn_utc,
        "holdout_beginn_utc": kontext.holdout_beginn_utc,
        "holdout_geoeffnet": False,
        "holdout_preise_an_richter": False,
        "seite_b_geoeffnet": False,
        "verfahren": (
            "Nur Entwicklung bis zur Grenze. Die erste Holdout-Kerze dient "
            "ausschliesslich als Zeitstempel-Grenze; Holdout-Preise werden "
            "nicht an den Richter gegeben. Seite B wird nicht geladen."
        ),
    }


def _schreibe_json(pfad: Path, daten: dict[str, Any]) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".tmp")
    tmp.write_text(
        json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    tmp.replace(pfad)


def _journal_laden(
    pfad: Path, kopf: dict[str, Any], kontext: Laufkontext,
) -> dict[tuple[str, str], dict[str, Any]]:
    if not pfad.is_file():
        return {}
    try:
        text = pfad.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as fehler:
        raise SystemExit(f"Journal nicht lesbar: {pfad}: {fehler}") from fehler
    zeilen = [zeile for zeile in text.splitlines() if zeile.strip()]
    if not zeilen:
        return {}
    objekte: list[Any] = []
    for nummer, zeile in enumerate(zeilen):
        try:
            objekte.append(json.loads(zeile))
        except ValueError:
            if nummer == len(zeilen) - 1:
                break  # unvollständige letzte Zeile nach einem Abbruch
            raise SystemExit(f"Journal beschädigt: {pfad}, Zeile {nummer + 1}")
    if not objekte or not isinstance(objekte[0], dict):
        raise SystemExit(f"Journal ohne gültigen Kopf: {pfad}")
    if (
        objekte[0].get("schema") != kopf["schema"]
        or objekte[0].get("bindung_sha256") != kopf["bindung_sha256"]
    ):
        raise SystemExit("Journal passt nicht zur aktuellen Bindung; Lauf abgebrochen")
    ergebnisse: dict[tuple[str, str], dict[str, Any]] = {}
    for eintrag in objekte[1:]:
        if not isinstance(eintrag, dict):
            raise SystemExit(f"Journal enthält einen ungültigen Eintrag: {pfad}")
        name = eintrag.get("strategie")
        symbol = eintrag.get("symbol")
        if not isinstance(name, str) or not isinstance(symbol, str):
            raise SystemExit(f"Journal enthält einen Eintrag ohne Paar: {pfad}")
        if name not in kontext.strategien or symbol not in kontext.auswahl:
            raise SystemExit(f"Journal enthält ein unbekanntes Paar: {name}/{symbol}")
        schluessel = (name, symbol)
        if schluessel in ergebnisse:
            raise SystemExit(f"Journal enthält ein doppeltes Paar: {name}/{symbol}")
        ergebnisse[schluessel] = eintrag
    return ergebnisse


def _journal_neu_schreiben(
    pfad: Path, kopf: dict[str, Any],
    ergebnisse: dict[tuple[str, str], dict[str, Any]],
) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as datei:
        datei.write(json.dumps(kopf, ensure_ascii=False, separators=(",", ":")) + "\n")
        for schluessel in sorted(ergebnisse):
            datei.write(
                json.dumps(
                    ergebnisse[schluessel], ensure_ascii=False, separators=(",", ":"),
                ) + "\n"
            )
    tmp.replace(pfad)


def fuehre_probelauf_aus(
    kontext: Laufkontext, daten_ordner: Path, klasse: str,
    symbole: list[str], strategie_namen: list[str], ausgabe: Path,
) -> tuple[dict[str, Any], Path]:
    """Rechnet einen kleinen, klar markierten Probelauf nur auf Seite A."""
    ausgabe.mkdir(parents=True, exist_ok=True)
    eintraege: list[dict[str, Any]] = []
    for symbol in sorted(symbole):
        df_entwicklung, info = lade_und_pruefe_symbol(
            kontext, symbol, daten_ordner, klasse,
        )
        for name in sorted(strategie_namen):
            eintrag = bewerte_paar(
                df_entwicklung, symbol, kontext.strategien[name], kontext.cfg,
                kontext.grenzen, info["holdout_ab"],
            )
            eintraege.append(eintrag)
            print(
                f"  {symbol} · {name}: {eintrag['urteil']}"
                f"{' · Kandidat' if eintrag['kandidat'] else ''}"
                f" ({eintrag['dauer_s']} s)",
                flush=True,
            )
    paare = baue_paare(eintraege, kontext.raster_sha256)
    bericht: dict[str, Any] = {
        "schema": SCHEMA_PROBELAUF,
        "phase": "entwicklung",
        "datenversion": kontext.datenversion,
        "probelauf": True,
        "vollstaendig": False,
        "gueltige_paarliste": False,
        "stand": _stand(),
        "bindung": kontext.binding,
        "holdout": _holdout_block(kontext),
        "auswahl": {
            "symbole": sorted(symbole),
            "strategien": sorted(strategie_namen),
            "nur_seite_a": True,
        },
        "zusammenfassung": fasse_zusammen(eintraege, strategie_namen),
        "paare_vorschau": paare,
        "eintraege": eintraege,
    }
    ziel = ausgabe / f"probelauf-A{kontext.datei_suffix}.json"
    _schreibe_json(ziel, bericht)
    return bericht, ziel


def fuehre_voll_lauf_aus(
    kontext: Laufkontext, daten_ordner: Path, klasse: str, ausgabe: Path,
) -> tuple[dict[str, Any], dict[str, Any], Path, Path]:
    """Rechnet alle A-Symbole mit allen H1-Strategien bis zur Holdout-Grenze."""
    ausgabe.mkdir(parents=True, exist_ok=True)
    paare_pfad = ausgabe / f"paare-A{kontext.datei_suffix}.json"
    if paare_pfad.exists():
        raise SystemExit(
            f"{paare_pfad} existiert bereits; der eingefrorene A-Lauf wird nicht "
            "überschrieben"
        )
    pruefe_alle_dateidigests(kontext, daten_ordner, klasse)
    journal_pfad = ausgabe / f"lauf-A{kontext.datei_suffix}.journal.jsonl"
    kopf = {
        "schema": SCHEMA_JOURNAL,
        "bindung_sha256": _bindung_hash(kontext.binding),
    }
    vorhanden = _journal_laden(journal_pfad, kopf, kontext)
    erwartet = {
        (name, symbol)
        for symbol in kontext.symbole_a
        for name in sorted(kontext.strategien)
    }
    if not set(vorhanden) <= erwartet:
        raise SystemExit("Journal enthält Einträge ausserhalb des A-Laufs")
    if vorhanden:
        print(f"Setze fort: {len(vorhanden)} von {len(erwartet)} Paaren im Journal.", flush=True)
    _journal_neu_schreiben(journal_pfad, kopf, vorhanden)
    ergebnisse = dict(vorhanden)
    print(
        f"Stufe-1-A-Lauf: {len(kontext.symbole_a)} Symbole · "
        f"{len(kontext.strategien)} Strategien · {len(erwartet)} Paare",
        flush=True,
    )
    with journal_pfad.open("a", encoding="utf-8", newline="\n") as journal:
        for symbol in kontext.symbole_a:
            fehlend = [
                name for name in sorted(kontext.strategien)
                if (name, symbol) not in ergebnisse
            ]
            if not fehlend:
                continue
            df_entwicklung, info = lade_und_pruefe_symbol(
                kontext, symbol, daten_ordner, klasse,
            )
            for name in fehlend:
                eintrag = bewerte_paar(
                    df_entwicklung, symbol, kontext.strategien[name], kontext.cfg,
                    kontext.grenzen, info["holdout_ab"],
                )
                ergebnisse[(name, symbol)] = eintrag
                journal.write(
                    json.dumps(eintrag, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
                journal.flush()
                os.fsync(journal.fileno())
                print(
                    f"  {symbol} · {name}: {eintrag['urteil']}"
                    f"{' · Kandidat' if eintrag['kandidat'] else ''}"
                    f" ({eintrag['dauer_s']} s)",
                    flush=True,
                )
    if set(ergebnisse) != erwartet:
        raise SystemExit("A-Lauf unvollständig: nicht alle Paare wurden geprüft")
    # Kein Journal-Ergebnis darf mit einem inzwischen geänderten Datenstand
    # versiegelt werden.
    pruefe_alle_dateidigests(kontext, daten_ordner, klasse)
    eintraege = [
        ergebnisse[(name, symbol)]
        for name in sorted(kontext.strategien)
        for symbol in kontext.symbole_a
    ]
    paare = baue_paare(eintraege, kontext.raster_sha256)
    p_hash = paare_hash(paare)
    paare_bericht: dict[str, Any] = {
        "schema": SCHEMA_PAARE,
        "phase": "entwicklung",
        "datenversion": kontext.datenversion,
        "stand": _stand(),
        "status": "kandidaten" if paare else "keine_kandidaten",
        "bindung": kontext.binding,
        "holdout": _holdout_block(kontext),
        "regel_null_kandidaten": {
            "bedingung": (
                f"Die gültige Kandidatenliste {paare_pfad.name} enthält null Paare."
            ),
            "folge": (
                "Seite B wird nicht geöffnet. Stufe 1 endet mit dem Bericht "
                "«keine Kandidaten»."
            ),
            "seite_b_zu_oeffnen": bool(paare),
            "verboten": [
                "Gates ändern", "Raster ändern", "Zeitraum ändern",
                "Schwellen senken", "Ersatzpaare ergänzen",
                "Seite B ohne Kandidaten öffnen",
            ],
            "text": REGEL_NULL_KANDIDATEN,
        },
        "anzahl": len(paare),
        "paare_sha256": p_hash,
        "paare": paare,
    }
    lauf_bericht: dict[str, Any] = {
        "schema": SCHEMA_LAUF,
        "phase": "entwicklung",
        "datenversion": kontext.datenversion,
        "stand": _stand(),
        "vollstaendig": True,
        "bindung": kontext.binding,
        "holdout": _holdout_block(kontext),
        "auswahl": {
            "symbole": len(kontext.symbole_a),
            "strategien": len(kontext.strategien),
            "paare_geprueft": len(eintraege),
            "nur_seite_a": True,
        },
        "zusammenfassung": fasse_zusammen(eintraege, list(kontext.strategien)),
        "paarliste": {
            "datei": paare_pfad.name,
            "anzahl": len(paare),
            "paare_sha256": p_hash,
        },
        "eintraege": eintraege,
    }
    lauf_pfad = ausgabe / f"lauf-A{kontext.datei_suffix}.json"
    # Erst den Detailbericht schreiben, dann die versiegelte Paarliste.
    _schreibe_json(lauf_pfad, lauf_bericht)
    _schreibe_json(paare_pfad, paare_bericht)
    journal_pfad.unlink(missing_ok=True)
    return paare_bericht, lauf_bericht, paare_pfad, lauf_pfad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daten", default=dv.standard_daten_ordner_text())
    parser.add_argument("--klasse", default="Nasdaq")
    parser.add_argument(
        "--universum", default="artifacts/stufe1-pruefung/universum-A-utc.json"
    )
    parser.add_argument(
        "--kandidaten", default="artifacts/stufe1-pruefung/kandidaten-A-utc.json"
    )
    parser.add_argument(
        "--qualitaet", default="artifacts/stufe1-pruefung/qualitaet-A-utc.json"
    )
    parser.add_argument(
        "--manifest", default="artifacts/stufe1-pruefung/run-manifest-A-utc.json"
    )
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--ausgabe", default=None)
    parser.add_argument(
        "--probelauf", action="store_true",
        help=(
            "Kleiner Probelauf: nur --symbol und --strategie, schreibt nur "
            "probelauf-A.json beziehungsweise probelauf-A-utc.json"
        ),
    )
    parser.add_argument(
        "--symbol", nargs="+", default=None,
        help="Nur mit --probelauf: A-Symbole aus kandidaten-A.json",
    )
    parser.add_argument(
        "--strategie", nargs="+", default=None,
        help="Nur mit --probelauf: Strategien aus dem H1-Raster",
    )
    args = parser.parse_args(argv)

    if args.probelauf:
        if not args.symbol or not args.strategie:
            raise SystemExit(
                "--probelauf braucht --symbol und --strategie; der volle Lauf "
                "rechnet alle Seite-A-Symbole und alle H1-Strategien"
            )
        ausgabe = Path(args.ausgabe) if args.ausgabe else Path("artifacts/stufe1-probelauf")
    else:
        if args.symbol or args.strategie:
            raise SystemExit(
                "--symbol und --strategie sind nur mit --probelauf erlaubt; "
                "paare-A.json beziehungsweise paare-A-utc.json entsteht nur aus "
                "dem vollständigen A-Lauf"
            )
        ausgabe = Path(args.ausgabe) if args.ausgabe else Path("artifacts/stufe1-pruefung")

    daten_ordner = Path(args.daten)
    if not (daten_ordner / args.klasse).is_dir():
        raise SystemExit(f"Klassenordner nicht gefunden: {daten_ordner / args.klasse}")

    kontext = lade_kontext(
        manifest_pfad=Path(args.manifest),
        config_pfad=Path(args.config),
        universum_pfad=Path(args.universum),
        kandidaten_pfad=Path(args.kandidaten),
        qualitaet_pfad=Path(args.qualitaet),
        daten_ordner=daten_ordner,
        klasse=args.klasse,
    )
    if args.probelauf:
        symbole = sorted(set(args.symbol))
        unbekannt = [s for s in symbole if s not in kontext.auswahl]
        if unbekannt:
            raise SystemExit(
                "Nur Symbole aus Seite A (kandidaten-A.json) sind erlaubt: "
                + ", ".join(unbekannt)
            )
        strategie_namen = sorted(set(args.strategie))
        fehlend = [n for n in strategie_namen if n not in kontext.strategien]
        if fehlend:
            raise SystemExit(
                "Strategie nicht im H1-Raster: " + ", ".join(fehlend)
            )
        bericht, ziel = fuehre_probelauf_aus(
            kontext, daten_ordner, args.klasse, symbole, strategie_namen, ausgabe,
        )
        z = bericht["zusammenfassung"]
        print(
            f"Probelauf Seite A: {z['geprueft']} Paare · Kandidaten "
            f"{z['kandidaten']} · abgelehnt {z['abgelehnt']}"
        )
        print(
            f"Geschrieben: {ziel}. paare-A{kontext.datei_suffix}.json wurde "
            "nicht geschrieben; Seite B und der Holdout blieben versiegelt."
        )
        return 0

    paare_bericht, lauf_bericht, paare_pfad, lauf_pfad = fuehre_voll_lauf_aus(
        kontext, daten_ordner, args.klasse, ausgabe,
    )
    z = lauf_bericht["zusammenfassung"]
    print(
        f"Fertig: {z['geprueft']} Paare geprüft · {z['kandidaten']} Kandidaten · "
        f"{z['abgelehnt']} abgelehnt"
    )
    if paare_bericht["anzahl"] == 0:
        print(
            "Keine Kandidaten in A. Seite B wird nicht geöffnet; Stufe 1 endet "
            "mit dem Bericht «keine Kandidaten»."
        )
    else:
        print(
            f"{paare_bericht['anzahl']} Kandidatenpaare in {paare_pfad}; Seite B "
            "bleibt bis zur einmaligen Öffnung nach Prüfplan versiegelt."
        )
    print(f"Geschrieben: {paare_pfad} und {lauf_pfad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
