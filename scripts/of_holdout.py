#!/usr/bin/env python3
"""Vorpruefung und einmalige Holdout-Oeffnung fuer die 44 kostenqualifizierten OF-Kandidaten.

``--vorpruefung``
    Liest ausschliesslich den gebundenen Entwicklungsbericht, die gebundenen
    Manifest-/Register-Metadaten und die Datenbank im Modus ``ro``. Es werden
    keine A-Fenster-Kerzen gelesen und keine Holdout-Protokollzeile geschrieben.
    Schreibt das unveraenderliche Auswahlartefakt
    ``artifacts/paper-testplan/of-holdout-auswahl.json`` samt Markdown und
    SHA-256-Sidecar.

``--oeffnen``
    Prueft das Auswahlartefakt gegen seine festgeschriebene SHA-256 und den
    unveraenderten Entwicklungsbericht, validiert alle 34 benoetigten
    A-Fenster-Dateien vollstaendig, ruft fuer jeden der 44 Kandidaten genau
    einmal den unveraenderten Richter-Holdout ``pruefe_holdout`` mit dem
    bestehenden ``HoldoutProtokoll`` auf (Protokollzeile vor der Rechnung,
    fail-closed), rechnet den Kostentest 2x/4x/8x auf demselben Holdout-Fenster
    ohne weitere Oeffnung, speichert je Kandidat eine H1-Validierung, verknuepft
    die Protokollzeile, startet das Schattenbuch fuer alle 44 und schreibt
    Rohdaten-, Holdout-Ergebnis-, Familienbestaetigungs- und Oeffnungsbericht.

Der Lauf committet nichts, oeffnet Seite B nicht, laesst ``order_freigabe``
auf ``false`` und aendert weder Regeln noch Parameter noch Gates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for _pfad in (str(ROOT), str(ROOT / "scripts")):
    if _pfad not in sys.path:
        sys.path.insert(0, _pfad)

import level_reentry_pruefung as lr  # noqa: E402
import of_setup_haeufigkeit as of  # noqa: E402
import stufe1_datenversion as dv  # noqa: E402
from orakel.config import Config, RisikoGrenzen, load_config  # noqa: E402
from orakel.evidenz import (  # noqa: E402
    Pruefpass,
    code_commit,
    config_hash_fuer_lauf,
    fingerabdruck_aus_df,
    strategie_version,
)
from orakel.experimente import (  # noqa: E402
    gates_aus_config,
    gates_hash,
    paper_schluessel,
)
from orakel.familienbestaetigung import (  # noqa: E402
    MINDEST_QUOTE_PROZENT,
    MINDEST_SYMBOLE,
    MINDEST_WILSON,
    auswerten as familien_auswerten,
)
from orakel.holdout import HoldoutProtokoll, parameter_hash  # noqa: E402
from orakel.holdout_ergebnisse import (  # noqa: E402
    gebuehren_gedeckt,
    erzeuge_bericht as erzeuge_holdout_bericht,
)
from orakel.kern.backtest import backtest  # noqa: E402
from orakel.kern.db import Facts  # noqa: E402
from orakel.kern.judge import Urteil, pruefe_holdout  # noqa: E402
from orakel.kern.strategies import Strategie, of_strategien  # noqa: E402
from orakel.of_berichte import (  # noqa: E402
    A_FENSTER_BIS_UTC,
    A_FENSTER_MANIFEST_SHA,
    A_FENSTER_VON_UTC,
    ENTWICKLUNG_BIS_EXKLUSIV_UTC,
    ENTWICKLUNGSBERICHT_SHA,
    ERWARTETE_ENTWICKLUNGSGEWINNER,
    ERWARTETE_GEWINNER_JE_FAMILIE,
    FAMILIEN,
    STRATEGIEN_JE_FAMILIE,
    entwicklungsgewinner,
    kandidatenschluessel,
    lade_json_mit_sha,
)
from orakel.schattenbuch import (  # noqa: E402
    bewerte_kandidat,
    friere_ein,
    regeln as schatten_regeln,
)
from orakel.stufe2_trockenlauf import trockenlauf  # noqa: E402

SCHEMA_AUSWAHL = "paper-testplan-of-holdout-auswahl.v1"
SCHEMA_ROH = "paper-testplan-of-holdout-rohdaten.v1"
SCHEMA_OEFFNUNG = "paper-testplan-of-holdout-oeffnung.v1"

DEV_REL = "artifacts/paper-testplan/of-entwicklung-walk-forward.json"
MANIFEST_REL = "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json"
AUSWAHL_JSON_REL = "artifacts/paper-testplan/of-holdout-auswahl.json"
AUSWAHL_MD_REL = "artifacts/paper-testplan/of-holdout-auswahl.md"
RAW_JSON_REL = "artifacts/paper-testplan/of-holdout-rohdaten.json"
ERGEBNISSE_JSON_REL = "artifacts/paper-testplan/of-holdout-ergebnisse.json"
FAMILIE_JSON_REL = "artifacts/paper-testplan/of-holdout-familienbestaetigung.json"
FAMILIE_MD_REL = "artifacts/paper-testplan/of-holdout-familienbestaetigung.md"
OEFFNUNG_JSON_REL = "artifacts/paper-testplan/of-holdout-oeffnung.json"
OEFFNUNG_MD_REL = "artifacts/paper-testplan/of-holdout-oeffnung.md"
PREREG_OF1_REL = "artifacts/paper-testplan/praeregistrierung-OF-1.json"
PREREG_OF2_REL = "artifacts/paper-testplan/praeregistrierung-OF-2.json"
PROFIL_REL = "config/stufe1-utc.toml"
CONFIG_REL = "config.toml"

PRUEF_GRENZE = "2023-12-31"
CONFIG_SHA = "950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055"
PREREG_OF1_SHA = "8d2293d3ba0fe0b615026bb721a45ee0809d062da07d2651c216750884e0161c"
PREREG_OF2_SHA = "f1125b51bc1c05bb0d6a520cdff66adb7dc6e2914a88babd74fc716bf26db3ce"
STRATEGIEN_SHA = "a7ae0911e5be73a070f94c23468a98ca87da776b80733bedb54c37175b081f5d"
RICHTER_SHA = "e73541ea607d238af7a1e5aed5a486a78774f3c48e5b69b82e12844f289a44e3"
BACKTEST_SHA = "f1147d03cda8a8fe57363a5d4c324671155acf48d7e8fb8daf758aa5839a6bcf"
# Die historischen Bindungen enthalten die rohen Windows-CRLF-Hashes. Git
# normalisiert die versionierten Textdateien im Linux-Checkout auf LF; die
# zugehoerigen LF-Hashes stehen im Manifest als Codebasis-Hashes.
TEXT_SHA_LF = {
    CONFIG_SHA: "fd94383c6fddabc74034917e9544da55e0e1dc612e8bb12f12918e1dbec353cc",
    "26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3": (
        "591ffe5d117c2b32d049d239dc32991f539cef455093a63c854dadce3007f043"
    ),
    RICHTER_SHA: "8c1cc24e6e4db44279eae636d1c4b0652e496ebe165a5d401aefeb339d3a28a9",
    BACKTEST_SHA: "263ee180c17f24cb34c37d5632ac48f754b08f273fbac1b6fb315f26c42c2949",
}
GATES_HASH_ERWARTET = "1442b559b5cab1e94e42a89fb5315d02bad8e67a9061344b211f5e14f38e7c13"
ERWARTETE_AUSWAHL = 44
ERWARTETE_AUSWAHL_JE_FAMILIE = {"OF-1": 24, "OF-2": 20}
ERWARTETE_SYMBOLE = 34
ERWARTETE_AUSGESCHLOSSEN = {"OF-1": 76, "OF-2": 45}
KOSTEN_FAKTOREN = (1, 2, 4, 8)

AUSWAHL_SHA = (
    "ab820ee30a76beacc8a48176224f9c6dca2b449b43e510709d8c6d5896332cc7"
)

AUSWAHLREGEL = (
    "Von den 165 Entwicklungsgewinnern (entwicklung_bestanden=true und "
    "finaler_parameter vorhanden) im gebundenen Entwicklungsbericht werden genau "
    "die 44 Kandidaten geoeffnet, die die zusaetzliche Kostenbedingung 2x/4x/8x "
    "erfuellen (kosten_bedingung_2x_4x_8x_erfuellt=true; Gebuehren je Kostenstufe "
    "2x/4x/8x durch |Netto| gedeckt: Gebuehren < |Netto| + 1e-9). Keine "
    "Ersetzung, kein Nachruecken, keine neuen Kandidaten; jeder Kandidat hat "
    "genau eine Holdout-Oeffnung (Budget 1)."
)


class HoldoutFehler(RuntimeError):
    """Vorpruefung oder einmalige Holdout-Oeffnung ist nicht sauber moeglich."""


def _utc_jetzt() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(pfad: Path) -> str:
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def _text_sha256_lf(pfad: Path) -> str:
    """SHA-256 ueber UTF-8-Bytes mit LF-Zeilenenden (CRLF/CR normalisiert)."""
    try:
        roh = Path(pfad).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as fehler:
        raise HoldoutFehler(f"{pfad}: nicht als UTF-8 lesbar ({fehler})") from fehler
    text = roh.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _lies_json(pfad: Path, bezeichnung: str) -> dict[str, Any]:
    try:
        roh = json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise HoldoutFehler(f"{bezeichnung} nicht lesbar: {pfad}: {fehler}") from fehler
    if not isinstance(roh, dict):
        raise HoldoutFehler(f"{bezeichnung} muss ein JSON-Objekt sein: {pfad}")
    return roh


def _schreibe_text(pfad: Path, inhalt: str) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".tmp")
    try:
        tmp.write_text(inhalt, encoding="utf-8", newline="\n")
        tmp.replace(pfad)
    finally:
        if tmp.exists():
            tmp.unlink()


def _schreibe_json(pfad: Path, bericht: Mapping[str, Any]) -> str:
    inhalt = json.dumps(bericht, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    _schreibe_text(pfad, inhalt)
    return inhalt


def _schreibe_sidecar(json_pfad: Path, md_pfad: Path | None = None) -> Path:
    zeilen = [f"{_sha256(json_pfad)}  {json_pfad.name}"]
    if md_pfad is not None:
        zeilen.append(f"{_sha256(md_pfad)}  {md_pfad.name}")
    sidecar = json_pfad.with_suffix(".sha256")
    _schreibe_text(sidecar, "\n".join(zeilen) + "\n")
    return sidecar


def _rel(pfad: Path, root: Path) -> str:
    try:
        return pfad.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        return pfad.as_posix()


def _pruefe_datei_sha(pfad: Path, erwartet: str, bezeichnung: str) -> str:
    if not pfad.is_file():
        raise HoldoutFehler(f"{bezeichnung} fehlt: {pfad}")
    ist = _sha256(pfad)
    if ist == erwartet:
        return ist
    if erwartet in TEXT_SHA_LF:
        lf_ist = _text_sha256_lf(pfad)
        if lf_ist == TEXT_SHA_LF[erwartet]:
            return lf_ist
    raise HoldoutFehler(
        f"{bezeichnung} hat SHA-256 {ist} statt gebunden {erwartet}"
    )


def _db_zaehlung_ro(db_pfad: Path) -> dict[str, int]:
    try:
        conn = sqlite3.connect(f"{db_pfad.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error as fehler:
        raise HoldoutFehler(f"Datenbank nicht read-only lesbar: {db_pfad}: {fehler}") from fehler
    try:
        def zahl(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])
        return {
            "holdout_zugriffe": zahl("SELECT COUNT(*) FROM holdout_zugriffe"),
            "holdout_zugriffe_of": zahl(
                "SELECT COUNT(*) FROM holdout_zugriffe "
                "WHERE strategie IN ('of1_sweep','of2_lvn')"
            ),
            "experimente": zahl("SELECT COUNT(*) FROM experimente"),
            "schatten_kandidaten": zahl("SELECT COUNT(*) FROM schatten_kandidaten"),
            "validierungen": zahl("SELECT COUNT(*) FROM validierungen"),
        }
    except sqlite3.Error as fehler:
        raise HoldoutFehler(f"Datenbankzaehlung read-only fehlgeschlagen: {fehler}") from fehler
    finally:
        conn.close()


def _lade_kontext(root: Path) -> dict[str, Any]:
    """Prueft alle Bindungen ohne Kerzen zu lesen; liefert Metadaten und Config."""
    root = root.resolve()
    config_pfad = root / CONFIG_REL
    _pruefe_datei_sha(config_pfad, CONFIG_SHA, "config.toml")
    cfg = load_config(config_pfad)
    if cfg["paper"].get("order_freigabe") is not False:
        raise HoldoutFehler("Paper-Sperre verletzt: order_freigabe ist nicht false")
    gates = gates_aus_config(cfg)
    ist_gates_hash = gates_hash(gates)
    if ist_gates_hash != GATES_HASH_ERWARTET:
        raise HoldoutFehler(
            f"Gates-Hash {ist_gates_hash} statt gebunden {GATES_HASH_ERWARTET}"
        )

    dev_pfad = root / DEV_REL
    dev, dev_sha = lade_json_mit_sha(dev_pfad, "Entwicklungsbericht")
    if dev_sha != ENTWICKLUNGSBERICHT_SHA:
        raise HoldoutFehler(
            f"Entwicklungsbericht hat SHA-256 {dev_sha} statt gebunden "
            f"{ENTWICKLUNGSBERICHT_SHA}"
        )
    if dev.get("schema") != "paper-testplan-of-entwicklung-walk-forward.v1":
        raise HoldoutFehler("Entwicklungsbericht hat ein unerwartetes Schema")
    if dev.get("paper", {}).get("order_freigabe") is not False:
        raise HoldoutFehler("Entwicklungsbericht bindet order_freigabe nicht false")
    if dev.get("holdout", {}).get("holdout_geoeffnet") is not False:
        raise HoldoutFehler("Entwicklungsbericht meldet Holdout bereits geoeffnet")
    if dev.get("zusammenfassung", {}).get("holdout_oeffnungen") != 0:
        raise HoldoutFehler("Entwicklungsbericht meldet Holdout-Oeffnungen ungleich 0")

    manifest_pfad = root / MANIFEST_REL
    manifest, manifest_sha = lade_json_mit_sha(manifest_pfad, "A-Fenster-Manifest")
    if manifest_sha != A_FENSTER_MANIFEST_SHA:
        raise HoldoutFehler(
            f"A-Fenster-Manifest hat SHA-256 {manifest_sha} statt gebunden "
            f"{A_FENSTER_MANIFEST_SHA}"
        )
    fenster = manifest.get("fenster")
    if not isinstance(fenster, Mapping):
        raise HoldoutFehler("A-Fenster-Manifest.fenster fehlt")
    if (fenster.get("versiegelt") is not True
            or fenster.get("holdout_geoeffnet") is not False
            or fenster.get("seite_b_geoeffnet") is not False
            or fenster.get("holdout_kerzen_gelesen") is not False):
        raise HoldoutFehler("A-Fenster-Manifest ist nicht im versiegelten Zustand")
    if fenster.get("a_fenster_von_utc") != A_FENSTER_VON_UTC:
        raise HoldoutFehler("A-Fenster-Manifest: Beginn weicht ab")
    if fenster.get("a_fenster_bis_utc") != A_FENSTER_BIS_UTC:
        raise HoldoutFehler("A-Fenster-Manifest: Ende weicht ab")
    if manifest.get("schema") != "paper-testplan-a-fenster.v1":
        raise HoldoutFehler("A-Fenster-Manifest hat ein unerwartetes Schema")

    bindung = dev.get("bindung")
    if not isinstance(bindung, Mapping):
        raise HoldoutFehler("Entwicklungsbericht.bindung fehlt")
    erwartete_bindungen = (
        ("praeregistrierung_of1", PREREG_OF1_SHA),
        ("praeregistrierung_of2", PREREG_OF2_SHA),
        ("strategien", STRATEGIEN_SHA),
        ("richter", RICHTER_SHA),
        ("backtest", BACKTEST_SHA),
        ("config", CONFIG_SHA),
        ("a_fenster_manifest", A_FENSTER_MANIFEST_SHA),
    )
    for name, soll in erwartete_bindungen:
        eintrag = bindung.get(name)
        if not isinstance(eintrag, Mapping) or eintrag.get("sha256") != soll:
            raise HoldoutFehler(f"Entwicklungsbericht bindet {name} nicht an {soll}")
    for rel, soll, name in (
        (PREREG_OF1_REL, PREREG_OF1_SHA, "Praeregistrierung OF-1 JSON"),
        (PREREG_OF2_REL, PREREG_OF2_SHA, "Praeregistrierung OF-2 JSON"),
        (str(bindung["richter"]["pfad"]), RICHTER_SHA, "Richter"),
        (str(bindung["backtest"]["pfad"]), BACKTEST_SHA, "Backtest"),
    ):
        _pruefe_datei_sha(root / rel, soll, name)
    strategien_rel = root / str(bindung["strategien"]["pfad"])
    if not strategien_rel.is_file():
        raise HoldoutFehler(f"Strategien fehlt: {strategien_rel}")
    strategien_aktuell = _sha256(strategien_rel)
    historische_strategien_bindung = {
        "pfad": str(bindung["strategien"]["pfad"]),
        "historisch": STRATEGIEN_SHA,
        "aktuell": strategien_aktuell,
        "abweichung": strategien_aktuell != STRATEGIEN_SHA,
    }
    _pruefe_datei_sha(root / PROFIL_REL, str(bindung.get("profil", {}).get("sha256") or ""), "UTC-Profil")
    _pruefe_datei_sha(
        root / str(bindung.get("manifest", {}).get("pfad") or ""),
        str(bindung.get("manifest", {}).get("sha256") or ""),
        "Umrechnungsmanifest",
    )

    db_pfad = Path(cfg.db_pfad)
    if not db_pfad.is_absolute():
        db_pfad = root / db_pfad
    if not db_pfad.is_file():
        raise HoldoutFehler(f"Datenbank fehlt: {db_pfad}")
    manifest_index = {
        str(e["symbol"]): dict(e) for e in manifest.get("dateien", [])
        if isinstance(e, Mapping) and e.get("symbol")
    }
    return {
        "root": root,
        "config_pfad": config_pfad,
        "config": cfg,
        "gates": gates,
        "gates_hash": ist_gates_hash,
        "dev_pfad": dev_pfad,
        "dev": dev,
        "dev_sha": dev_sha,
        "manifest_pfad": manifest_pfad,
        "manifest": manifest,
        "manifest_sha": manifest_sha,
        "manifest_index": manifest_index,
        "bindung": dict(bindung),
        "strategien_code": historische_strategien_bindung,
        "db_pfad": db_pfad,
        "db_rel": _rel(db_pfad, root),
        "profil_rel": _rel(root / PROFIL_REL, root),
    }


def _verlange_historischen_strategien_code(ctx: Mapping[str, Any]) -> None:
    """Verweigert schreibende OF-Laeufe bei abweichendem Live-Strategiecode."""
    info = ctx.get("strategien_code")
    if not isinstance(info, Mapping) or info.get("abweichung") is not False:
        aktuell = info.get("aktuell") if isinstance(info, Mapping) else "?"
        historisch = info.get("historisch") if isinstance(info, Mapping) else STRATEGIEN_SHA
        raise HoldoutFehler(
            "Strategien weichen von der historischen OF-Bindung ab "
            f"({aktuell} statt {historisch}); Lauf verweigert"
        )


def _erwartete_auswahl(
    dev: Mapping[str, Any], ctx: Mapping[str, Any],
) -> dict[str, Any]:
    """Leitet die 44er-Auswahl ausschliesslich aus dem Entwicklungsbericht ab."""
    raw_kandidaten = dev.get("kandidaten")
    if not isinstance(raw_kandidaten, list):
        raise HoldoutFehler("Entwicklungsbericht enthaelt keine Kandidatenliste")
    gewinner = entwicklungsgewinner(dev)
    if len(gewinner) != ERWARTETE_ENTWICKLUNGSGEWINNER:
        raise HoldoutFehler(
            f"Entwicklungsgewinner {len(gewinner)} statt {ERWARTETE_ENTWICKLUNGSGEWINNER}"
        )
    gewinner_nach_schluessel = {g["schluessel"]: g for g in gewinner}
    if len(gewinner_nach_schluessel) != len(gewinner):
        raise HoldoutFehler("Entwicklungsgewinner enthaelt doppelte Schluessel")

    raw_gewinner = [
        c for c in raw_kandidaten
        if isinstance(c, Mapping)
        and c.get("entwicklung_bestanden") is True
        and isinstance(c.get("finaler_parameter"), Mapping)
        and bool(c.get("finaler_parameter"))
    ]
    if len(raw_gewinner) != ERWARTETE_ENTWICKLUNGSGEWINNER:
        raise HoldoutFehler(
            f"Rohdaten der Entwicklungsgewinner {len(raw_gewinner)} statt "
            f"{ERWARTETE_ENTWICKLUNGSGEWINNER}"
        )
    keys_raw = {
        kandidatenschluessel(str(c["symbol"]), str(c["strategie"]), str(c["parameter_hash"]))
        for c in raw_gewinner
    }
    if keys_raw != set(gewinner_nach_schluessel):
        raise HoldoutFehler("Rohdaten-Gewinner und normalisierte Gewinner weichen ab")

    verteilung = Counter(str(c["familie"]) for c in raw_gewinner)
    if dict(verteilung) != ERWARTETE_GEWINNER_JE_FAMILIE:
        raise HoldoutFehler(
            f"Entwicklungsgewinner je Familie {dict(verteilung)} statt "
            f"{ERWARTETE_GEWINNER_JE_FAMILIE}"
        )

    ausgewaehlt_raw = [
        c for c in raw_gewinner if c.get("kosten_bedingung_2x_4x_8x_erfuellt") is True
    ]
    if len(ausgewaehlt_raw) != ERWARTETE_AUSWAHL:
        raise HoldoutFehler(
            f"Auswahl {len(ausgewaehlt_raw)} statt {ERWARTETE_AUSWAHL} Kandidaten"
        )
    auswahl_verteilung = Counter(str(c["familie"]) for c in ausgewaehlt_raw)
    if dict(auswahl_verteilung) != ERWARTETE_AUSWAHL_JE_FAMILIE:
        raise HoldoutFehler(
            f"Auswahl je Familie {dict(auswahl_verteilung)} statt "
            f"{ERWARTETE_AUSWAHL_JE_FAMILIE}"
        )
    symbole = sorted({str(c["symbol"]) for c in ausgewaehlt_raw})
    if len(symbole) != ERWARTETE_SYMBOLE:
        raise HoldoutFehler(f"Auswahl umfasst {len(symbole)} statt {ERWARTETE_SYMBOLE} Symbole")

    ausgeschlossen_raw = [c for c in raw_gewinner if c not in ausgewaehlt_raw]
    ausgeschlossen_verteilung = dict(Counter(str(c["familie"]) for c in ausgeschlossen_raw))
    if ausgeschlossen_verteilung != ERWARTETE_AUSGESCHLOSSEN:
        raise HoldoutFehler(
            f"Ausgeschlossene je Familie {ausgeschlossen_verteilung} statt "
            f"{ERWARTETE_AUSGESCHLOSSEN}"
        )

    manifest_index = ctx["manifest_index"]
    kandidaten: list[dict[str, Any]] = []
    gesehen: set[tuple[str, str, str]] = set()
    for raw in ausgewaehlt_raw:
        symbol = str(raw["symbol"])
        familie = str(raw["familie"])
        strategie = str(raw["strategie"])
        variante = str(raw["variante"])
        parameter = dict(raw["finaler_parameter"])
        if parameter != dict(raw.get("parameter") or {}) and raw.get("parameter") is not None:
            raise HoldoutFehler(f"{symbol}: finaler_parameter weicht von parameter ab")
        p_hash = parameter_hash(parameter)
        if p_hash != str(raw["parameter_hash"]):
            raise HoldoutFehler(f"{symbol} {variante}: parameter_hash weicht ab")
        if STRATEGIEN_JE_FAMILIE.get(familie) != strategie:
            raise HoldoutFehler(f"{symbol}: Strategie {strategie} passt nicht zu {familie}")
        p_schluessel = paper_schluessel(strategie, parameter)
        if raw.get("paper_schluessel") and raw["paper_schluessel"] != p_schluessel:
            raise HoldoutFehler(f"{symbol} {variante}: paper_schluessel weicht ab")
        key = kandidatenschluessel(symbol, strategie, p_hash)
        if key in gesehen:
            raise HoldoutFehler(f"Auswahl enthaelt doppelten Kandidaten: {symbol} {variante}")
        gesehen.add(key)
        stress = raw.get("kosten_stress")
        if not isinstance(stress, list) or not stress:
            raise HoldoutFehler(f"{symbol} {variante}: Entwicklungskostenstress fehlt")
        stufen = {int(round(float(s["faktor"]))): s for s in stress if isinstance(s, Mapping)}
        if set(stufen) != set(KOSTEN_FAKTOREN):
            raise HoldoutFehler(f"{symbol} {variante}: Kostenfaktoren unvollstaendig")
        for faktor in (2, 4, 8):
            stufe = stufen[faktor]
            if stufe.get("gebuehren_gedeckt") is not True:
                raise HoldoutFehler(
                    f"{symbol} {variante}: Gebuehrenbedingung {faktor}x nicht gedeckt"
                )
            if float(stufe.get("walk_forward", {}).get("gebuehren", 0.0)) < 0:
                raise HoldoutFehler(f"{symbol} {variante}: negative Gebuehren")
        if not isinstance(raw.get("walk_forward"), Mapping):
            raise HoldoutFehler(f"{symbol} {variante}: walk_forward fehlt")
        if int(raw["walk_forward"].get("trades") or 0) < 25:
            raise HoldoutFehler(f"{symbol} {variante}: zu wenige Entwicklungs-Trades")
        meta = manifest_index.get(symbol)
        if meta is None:
            raise HoldoutFehler(f"{symbol}: nicht im A-Fenster-Manifest")
        registrierung_id = int(raw.get("registrierung_id") or 0)
        if registrierung_id < 1:
            raise HoldoutFehler(f"{symbol} {variante}: registrierung_id fehlt")
        kandidaten.append({
            "symbol": symbol,
            "familie": familie,
            "strategie": strategie,
            "variante": variante,
            "parameter": parameter,
            "parameter_hash": p_hash,
            "paper_schluessel": p_schluessel,
            "registrierung_id": registrierung_id,
            "entwicklung": {
                "bestanden": True,
                "kostenbedingung_2x_4x_8x_erfuellt": True,
                "walk_forward": dict(raw["walk_forward"]),
                "walk_forward_fenster_bestanden_pct": raw.get(
                    "walk_forward_fenster_bestanden_pct"
                ),
                "robustheit_anteil": raw.get("robustheit_anteil"),
                "zufall_p_wert": raw.get("zufall_p_wert"),
                "monte_carlo_dd_p95": raw.get("monte_carlo_dd_p95"),
                "kosten_stress": [dict(s) for s in stress],
                "erfuellte_gates": list(raw.get("erfuellt") or []),
            },
            "kostenbedingung": {
                "erfuellt": True,
                "regel": (
                    "Gebuehren je Stufe 2x/4x/8x durch |Netto| gedeckt: "
                    "Gebuehren < |Netto| + 1e-9"
                ),
                "stufen": [
                    {
                        "faktor": float(f),
                        "walk_forward": dict(stufen[f]["walk_forward"]),
                        "gebuehren_gedeckt": bool(stufen[f]["gebuehren_gedeckt"]),
                    }
                    for f in KOSTEN_FAKTOREN
                ],
            },
            "a_fenster_meta": {
                feld: meta.get(feld) for feld in (
                    "symbol", "datei", "zeilen", "dev_n", "o_pre", "o_post", "n",
                    "o_post_entwicklung", "o_post_im_a_fenster", "a_fenster",
                    "von_utc", "bis_utc", "ziel_sha256", "nicht_ts_sha256",
                )
            },
        })
    kandidaten.sort(
        key=lambda k: (
            k["symbol"], k["familie"], k["variante"], k["strategie"],
            k["parameter_hash"],
        )
    )
    je_variante = dict(sorted(Counter(k["variante"] for k in kandidaten).items()))
    return {
        "kandidaten": kandidaten,
        "ausgeschlossen": {
            "anzahl": len(ausgeschlossen_raw),
            "je_familie": ausgeschlossen_verteilung,
            "je_variante": dict(sorted(Counter(
                str(c["variante"]) for c in ausgeschlossen_raw
            ).items())),
        },
        "zaehlungen": {
            "entwicklungsgewinner": len(raw_gewinner),
            "entwicklungsgewinner_je_familie": dict(verteilung),
            "kostenbedingung_erfuellt": len(ausgewaehlt_raw),
            "auswahl": len(kandidaten),
            "auswahl_je_familie": dict(auswahl_verteilung),
            "ausgeschlossen": len(ausgeschlossen_raw),
            "ausgeschlossen_je_familie": ausgeschlossen_verteilung,
            "symbole": len(symbole),
            "symbole_liste": symbole,
            "je_variante": je_variante,
        },
    }


def _trockenlauf(root: Path, ctx: Mapping[str, Any]) -> dict[str, Any]:
    try:
        return trockenlauf(
            ctx["dev_pfad"],
            manifest_pfad=ctx["manifest_pfad"],
            db_pfad=ctx["db_pfad"],
            gates_hash_erwartet=GATES_HASH_ERWARTET,
        )
    except Exception as fehler:  # noqa: BLE001 - fail-closed in HoldoutFehler
        raise HoldoutFehler(f"Stufe-2-Trockenlauf fehlgeschlagen: {fehler}") from fehler


def _pruefe_trockenlauf_plan(
    ctx: Mapping[str, Any], trocken: Mapping[str, Any], auswahl: Mapping[str, Any],
) -> None:
    plan = trocken.get("kandidaten")
    if not isinstance(plan, list) or len(plan) != ERWARTETE_ENTWICKLUNGSGEWINNER:
        raise HoldoutFehler("Stufe-2-Trockenlauf liefert nicht 165 Gewinner")
    plan_index = {
        kandidatenschluessel(
            str(p["symbol"]), str(p["strategie"]), str(p["parameter_hash"])
        ): p for p in plan
    }
    if len(plan_index) != len(plan):
        raise HoldoutFehler("Stufe-2-Plan enthaelt doppelte Kandidaten")
    for k in auswahl["kandidaten"]:
        schluessel = kandidatenschluessel(
            k["symbol"], k["strategie"], k["parameter_hash"]
        )
        p = plan_index.get(schluessel)
        if p is None:
            raise HoldoutFehler(
                f"Auswahlkandidat fehlt im Stufe-2-Plan: {k['symbol']} {k['variante']}"
            )
        if (p["familie"] != k["familie"]
                or p["variante"] != k["variante"]
                or dict(p["parameter"]) != dict(k["parameter"])
                or int(p["registrierung_id"]) != int(k["registrierung_id"])
                or int(p.get("holdout_oeffnungen", 0)) != 0
                or int(p.get("holdout_budget", 0)) != 1):
            raise HoldoutFehler(
                f"Stufe-2-Plan weicht fuer {k['symbol']} {k['variante']} ab"
            )
        a = k["a_fenster_meta"]
        if (str(p.get("a_fenster_datei")) != str(a.get("datei"))
                or int(p.get("a_fenster_zeilen") or 0) != int(a.get("a_fenster") or 0)
                or str(p.get("a_fenster_ziel_sha256")) != str(a.get("ziel_sha256"))):
            raise HoldoutFehler(
                f"A-Fenster-Bindung weicht fuer {k['symbol']} {k['variante']} ab"
            )
    zusammenfassung = trocken.get("zusammenfassung") or {}
    if (int(zusammenfassung.get("holdout_oeffnungen", -1)) != 0
            or int(zusammenfassung.get("erwartete_oeffnungen", -1)) != 165
            or int((trocken.get("pruefungen", {}).get("budget", {}) or {}).get(
                "of_holdout_oeffnungen_in_db", -1
            )) != 0):
        raise HoldoutFehler("Stufe-2-Trockenlauf meldet Holdout-Oeffnungen ungleich 0")


def _auswahl_bindung(ctx: Mapping[str, Any]) -> dict[str, Any]:
    bindung = ctx["bindung"]
    return {
        "entwicklung": {"pfad": DEV_REL, "sha256": ctx["dev_sha"]},
        "a_fenster_manifest": {"pfad": MANIFEST_REL, "sha256": ctx["manifest_sha"]},
        "praeregistrierung_of1": {"pfad": PREREG_OF1_REL, "sha256": PREREG_OF1_SHA},
        "praeregistrierung_of2": {"pfad": PREREG_OF2_REL, "sha256": PREREG_OF2_SHA},
        "config": {"pfad": CONFIG_REL, "sha256": CONFIG_SHA},
        "utc_profil": {"pfad": PROFIL_REL, "sha256": str(bindung["profil"]["sha256"])},
        "umrechnungsmanifest": {
            "pfad": str(bindung["manifest"]["pfad"]),
            "sha256": str(bindung["manifest"]["sha256"]),
        },
        "strategien": {"pfad": str(bindung["strategien"]["pfad"]), "sha256": STRATEGIEN_SHA},
        "richter": {"pfad": str(bindung["richter"]["pfad"]), "sha256": RICHTER_SHA},
        "backtest": {"pfad": str(bindung["backtest"]["pfad"]), "sha256": BACKTEST_SHA},
        "gates_hash": ctx["gates_hash"],
    }


def _baue_auswahl_bericht(
    root: Path, ctx: Mapping[str, Any], trocken: Mapping[str, Any],
    auswahl: Mapping[str, Any], stand: str,
) -> dict[str, Any]:
    z = auswahl["zaehlungen"]
    anteile = {
        familie: round(100.0 * z["auswahl_je_familie"][familie] / z["auswahl"], 2)
        for familie in FAMILIEN
    }
    anteile_gewinner = {
        familie: round(
            100.0 * z["entwicklungsgewinner_je_familie"][familie]
            / z["entwicklungsgewinner"], 2
        )
        for familie in FAMILIEN
    }
    db_ro = _db_zaehlung_ro(ctx["db_pfad"])
    return {
        "schema": SCHEMA_AUSWAHL,
        "stand": stand,
        "status": "auswahl_vor_holdout_oeffnung_festgeschrieben",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
        },
        "vorpruefung": {
            "read_only": True,
            "holdout_geoeffnet": False,
            "keine_holdout_preise_gelesen": True,
            "holdout_kerzen_geparst": 0,
            "seite_b_geoeffnet": False,
            "alter_8_symbol_holdout_beruehrt": False,
            "datenbank_modus": "ro",
            "datenbank_zaehlung_vor_oeffnung": db_ro,
            "stufe2_trockenlauf": {
                "schema": trocken.get("schema"),
                "status": trocken.get("status"),
                "pruefungen": trocken.get("pruefungen"),
                "zusammenfassung": trocken.get("zusammenfassung"),
            },
        },
        "auswahlregel": AUSWAHLREGEL,
        "familienverhaeltnis": {
            "auswahl": {**z["auswahl_je_familie"], "gesamt": z["auswahl"]},
            "anteile_pct": anteile,
            "verhaeltnis": "24:20 (6:5; 54,55 % OF-1 : 45,45 % OF-2)",
            "entwicklungsgewinner": {
                **z["entwicklungsgewinner_je_familie"],
                "gesamt": z["entwicklungsgewinner"],
            },
            "anteile_entwicklungsgewinner_pct": anteile_gewinner,
            "ausgeschlossen": {
                **z["ausgeschlossen_je_familie"],
                "gesamt": z["ausgeschlossen"],
            },
        },
        "zaehlungen": z,
        "schwellen": {
            "validierungs_gates": ctx["gates"],
            "gates_hash": ctx["gates_hash"],
            "kostenbedingung": {
                "faktoren": list(KOSTEN_FAKTOREN),
                "bedingung": (
                    "Gebuehren je Stufe 2x/4x/8x durch |Netto| gedeckt: "
                    "Gebuehren < |Netto| + 1e-9 (kein zusaetzliches Richter-Gate)"
                ),
            },
            "familienbestaetigung": {
                "mindest_symbole": MINDEST_SYMBOLE,
                "mindest_quote_prozent": MINDEST_QUOTE_PROZENT,
                "mindest_wilson_untergrenze": MINDEST_WILSON,
            },
            "holdout_grenze": PRUEF_GRENZE,
            "holdout_beginn_utc": ENTWICKLUNG_BIS_EXKLUSIV_UTC,
            "a_fenster_von_utc": A_FENSTER_VON_UTC,
            "a_fenster_bis_utc": A_FENSTER_BIS_UTC,
        },
        "quelle": _auswahl_bindung(ctx),
        "kandidaten": [dict(k) for k in auswahl["kandidaten"]],
        "ausgeschlossen": auswahl["ausgeschlossen"],
    }


def _zahl(wert: Any, stellen: int = 2) -> str:
    if wert is None:
        return "–"
    try:
        return f"{float(wert):.{stellen}f}"
    except (TypeError, ValueError):
        return str(wert)


def _auswahl_markdown(bericht: Mapping[str, Any]) -> str:
    z = bericht["zaehlungen"]
    f = bericht["familienverhaeltnis"]
    schwellen = bericht["schwellen"]
    zeilen = [
        "# OF-1/OF-2: Festgeschriebene Holdout-Auswahl (44 Kandidaten)",
        "",
        f"Stand: {bericht['stand']} · Status: `{bericht['status']}` · "
        f"Vorpruefung read-only, keine Holdout-Preise gelesen.",
        "",
        "## Auswahlregel",
        "",
        bericht["auswahlregel"],
        "",
        "## Familienverhaeltnis vor der Oeffnung",
        "",
        f"- Entwicklungsgewinner: **{z['entwicklungsgewinner']}** "
        f"(OF-1 {z['entwicklungsgewinner_je_familie']['OF-1']}, "
        f"OF-2 {z['entwicklungsgewinner_je_familie']['OF-2']}; "
        f"{f['anteile_entwicklungsgewinner_pct']['OF-1']} % / "
        f"{f['anteile_entwicklungsgewinner_pct']['OF-2']} %).",
        f"- Auswahl (Kostenbedingung 2x/4x/8x): **{z['auswahl']}** "
        f"(OF-1 {z['auswahl_je_familie']['OF-1']}, "
        f"OF-2 {z['auswahl_je_familie']['OF-2']}; "
        f"{f['anteile_pct']['OF-1']} % / {f['anteile_pct']['OF-2']} %; "
        f"Verhaeltnis {f['verhaeltnis']}).",
        f"- Ausgeschlossen: **{z['ausgeschlossen']}** "
        f"(OF-1 {z['ausgeschlossen_je_familie']['OF-1']}, "
        f"OF-2 {z['ausgeschlossen_je_familie']['OF-2']}).",
        f"- Symbole in der Auswahl: **{z['symbole']}**.",
        f"- Varianten: " + ", ".join(
            f"{name} {anzahl}" for name, anzahl in z["je_variante"].items()
        ) + ".",
        "",
        "## Schwellen und Bindungen",
        "",
        f"- Gates unveraendert (`gates_hash` `{schwellen['gates_hash']}`): "
        f"Walk-Forward-Fenster profitabel >= "
        f"{schwellen['validierungs_gates']['min_fold_profitabel']}, "
        f"WF-Trades >= {schwellen['validierungs_gates']['min_walk_forward_trades']}, "
        f"WF-PF >= {schwellen['validierungs_gates']['min_profit_factor']}, "
        f"WF-DD <= {schwellen['validierungs_gates']['max_drawdown_oos_pct']} %, "
        f"WF-Sharpe >= {schwellen['validierungs_gates']['min_sharpe']}, "
        f"Holdout-Trades >= {schwellen['validierungs_gates']['min_holdout_trades']}, "
        f"Holdout-PF >= {schwellen['validierungs_gates']['min_profit_factor']}, "
        f"Holdout-DD <= {schwellen['validierungs_gates']['max_drawdown_oos_pct']} %, "
        f"Holdout-Sharpe >= {schwellen['validierungs_gates']['min_sharpe']}.",
        f"- Kostenbedingung: {schwellen['kostenbedingung']['bedingung']}.",
        f"- Holdout-Fenster: Grenze {schwellen['holdout_grenze']}, Beginn "
        f"{schwellen['holdout_beginn_utc']}, A-Fenster bis {schwellen['a_fenster_bis_utc']}.",
        f"- Familienbestaetigung: >= {schwellen['familienbestaetigung']['mindest_symbole']} "
        f"Symbole, Quote >= {schwellen['familienbestaetigung']['mindest_quote_prozent']} %, "
        f"Wilson-Untergrenze >= "
        f"{schwellen['familienbestaetigung']['mindest_wilson_untergrenze']}.",
        f"- Entwicklungsbericht `{bericht['quelle']['entwicklung']['sha256']}`; "
        f"A-Fenster-Manifest `{bericht['quelle']['a_fenster_manifest']['sha256']}`; "
        f"config.toml `{bericht['quelle']['config']['sha256']}`; "
        f"Richter `{bericht['quelle']['richter']['sha256']}`.",
        f"- Datenbank vor Oeffnung read-only: {bericht['vorpruefung']['datenbank_zaehlung_vor_oeffnung']}.",
        "",
        "## Kandidatenliste (44)",
        "",
        "| # | Symbol | Familie | Variante | Strategie | Parameter | Reg.-ID | "
        "WF Trades | WF Netto | WF EW | WF PF | WF maxDD % | WF Sharpe | "
        "2x Netto/Geb. | 4x Netto/Geb. | 8x Netto/Geb. | Kostenbedingung |",
        "|---:|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|",
    ]
    for i, k in enumerate(bericht["kandidaten"], start=1):
        wf = k["entwicklung"]["walk_forward"]
        stufen = {int(round(float(s["faktor"]))): s["walk_forward"]
                  for s in k["entwicklung"]["kosten_stress"]}
        def kosten(faktor: int) -> str:
            s = stufen[faktor]
            return f"{_zahl(s.get('netto'))} / {_zahl(s.get('gebuehren'))}"
        parameter = ", ".join(f"{key}={value}" for key, value in sorted(k["parameter"].items()))
        zeilen.append(
            f"| {i} | {k['symbol']} | {k['familie']} | {k['variante']} | "
            f"{k['strategie']} | {parameter} | {k['registrierung_id']} | "
            f"{int(wf.get('trades') or 0)} | {_zahl(wf.get('netto'))} | "
            f"{_zahl(wf.get('erwartungswert'))} | {_zahl(wf.get('profit_factor'))} | "
            f"{_zahl(wf.get('max_drawdown_pct'))} | {_zahl(wf.get('sharpe'))} | "
            f"{kosten(2)} | {kosten(4)} | {kosten(8)} | "
            f"{'erfuellt' if k['kostenbedingung']['erfuellt'] else 'nicht erfuellt'} |"
        )
    zeilen += [
        "",
        "Alle 44 Kandidaten wurden ausschliesslich aus dem gebundenen "
        "Entwicklungsbericht ausgewaehlt; die Auswahl ist vor der ersten "
        "Holdout-Oeffnung festgeschrieben. Die gebundenen JSON-Artefakte der "
        "Praeregistrierung bleiben unveraendert; der Nachtrag in den "
        "Praeregistrierungsdokumenten verweist auf dieses Artefakt.",
        "",
    ]
    return "\n".join(zeilen)


def vorpruefung(
    root: str | Path = ROOT,
    *,
    ausgabe: str | Path | None = None,
    md_ausgabe: str | Path | None = None,
    stand: str | None = None,
) -> dict[str, Any]:
    """Read-only-Vorpruefung; schreibt das unveraenderliche Auswahlartefakt."""
    root = Path(root).resolve()
    ctx = _lade_kontext(root)
    _verlange_historischen_strategien_code(ctx)
    auswahl = _erwartete_auswahl(ctx["dev"], ctx)
    trocken = _trockenlauf(root, ctx)
    _pruefe_trockenlauf_plan(ctx, trocken, auswahl)
    ziel_json = Path(ausgabe) if ausgabe is not None else root / AUSWAHL_JSON_REL
    ziel_md = Path(md_ausgabe) if md_ausgabe is not None else root / AUSWAHL_MD_REL
    if ziel_json.exists() or ziel_md.exists():
        raise HoldoutFehler(
            f"Auswahlartefakt existiert bereits und wird nicht ueberschrieben: {ziel_json}"
        )
    zeit = stand or _utc_jetzt()
    bericht = _baue_auswahl_bericht(root, ctx, trocken, auswahl, zeit)
    _schreibe_json(ziel_json, bericht)
    _schreibe_text(ziel_md, _auswahl_markdown(bericht) + "\n")
    _schreibe_sidecar(ziel_json, ziel_md)
    return bericht


def _pruefe_auswahl_artefakt(
    auswahl: Mapping[str, Any], sha: str, erwartete_sha: str,
) -> None:
    if not erwartete_sha:
        raise HoldoutFehler("Auswahl-SHA ist nicht festgeschrieben (AUSWAHL_SHA leer)")
    if sha != erwartete_sha:
        raise HoldoutFehler(
            f"Auswahlartefakt hat SHA-256 {sha} statt festgeschrieben {erwartete_sha}"
        )
    if auswahl.get("schema") != SCHEMA_AUSWAHL:
        raise HoldoutFehler("Auswahlartefakt hat ein unerwartetes Schema")
    if auswahl.get("status") != "auswahl_vor_holdout_oeffnung_festgeschrieben":
        raise HoldoutFehler("Auswahlartefakt hat nicht den Status der Vorpruefung")
    if auswahl.get("auswahlregel") != AUSWAHLREGEL:
        raise HoldoutFehler("Auswahlregel im Auswahlartefakt weicht ab")
    paper = auswahl.get("paper") or {}
    if (paper.get("paper_only") is not True or paper.get("order_freigabe") is not False
            or paper.get("keine_order") is not True or paper.get("kein_broker") is not True):
        raise HoldoutFehler("Paper-Sperren im Auswahlartefakt verletzt")
    vor = auswahl.get("vorpruefung") or {}
    if (vor.get("read_only") is not True or vor.get("holdout_geoeffnet") is not False
            or vor.get("keine_holdout_preise_gelesen") is not True
            or vor.get("seite_b_geoeffnet") is not False
            or int(vor.get("holdout_kerzen_geparst", -1)) != 0
            or vor.get("datenbank_modus") != "ro"):
        raise HoldoutFehler("Vorpruefungsstatus im Auswahlartefakt verletzt")
    kandidaten = auswahl.get("kandidaten")
    if not isinstance(kandidaten, list) or len(kandidaten) != ERWARTETE_AUSWAHL:
        raise HoldoutFehler("Auswahlartefakt enthaelt nicht genau 44 Kandidaten")
    verteilung = Counter(str(k.get("familie")) for k in kandidaten if isinstance(k, Mapping))
    if dict(verteilung) != ERWARTETE_AUSWAHL_JE_FAMILIE:
        raise HoldoutFehler("Familienverhaeltnis im Auswahlartefakt weicht ab")
    symbole = {str(k.get("symbol")) for k in kandidaten if isinstance(k, Mapping)}
    if len(symbole) != ERWARTETE_SYMBOLE:
        raise HoldoutFehler("Symbolzahl im Auswahlartefakt weicht ab")
    f = auswahl.get("familienverhaeltnis") or {}
    if (f.get("auswahl") != {**ERWARTETE_AUSWAHL_JE_FAMILIE, "gesamt": ERWARTETE_AUSWAHL}
            or f.get("ausgeschlossen") != {**ERWARTETE_AUSGESCHLOSSEN, "gesamt": 121}):
        raise HoldoutFehler("Familienverhaeltnis-Zusammenfassung weicht ab")
    quelle = auswahl.get("quelle") or {}
    if (quelle.get("entwicklung", {}).get("sha256") != ENTWICKLUNGSBERICHT_SHA
            or quelle.get("a_fenster_manifest", {}).get("sha256") != A_FENSTER_MANIFEST_SHA
            or quelle.get("config", {}).get("sha256") != CONFIG_SHA
            or quelle.get("gates_hash") != GATES_HASH_ERWARTET):
        raise HoldoutFehler("Bindungen im Auswahlartefakt weichen ab")
    gesehen: set[tuple[str, str, str]] = set()
    for k in kandidaten:
        if not isinstance(k, Mapping):
            raise HoldoutFehler("Auswahlkandidat ist kein Objekt")
        symbol = str(k.get("symbol") or "")
        strategie = str(k.get("strategie") or "")
        p_hash = str(k.get("parameter_hash") or "")
        key = kandidatenschluessel(symbol, strategie, p_hash)
        if not symbol or not strategie or key in gesehen:
            raise HoldoutFehler("Auswahlkandidat ungueltig oder doppelt")
        gesehen.add(key)
        if k.get("familie") not in FAMILIEN or STRATEGIEN_JE_FAMILIE.get(k["familie"]) != strategie:
            raise HoldoutFehler(f"Auswahlkandidat {symbol}: Familie/Strategie ungueltig")
        if parameter_hash(dict(k.get("parameter") or {})) != p_hash:
            raise HoldoutFehler(f"Auswahlkandidat {symbol}: Parameter-Hash weicht ab")
        if k.get("paper_schluessel") != paper_schluessel(strategie, dict(k.get("parameter") or {})):
            raise HoldoutFehler(f"Auswahlkandidat {symbol}: Paper-Schluessel weicht ab")
        ent = k.get("entwicklung") or {}
        if (ent.get("bestanden") is not True
                or ent.get("kostenbedingung_2x_4x_8x_erfuellt") is not True):
            raise HoldoutFehler(f"Auswahlkandidat {symbol}: Entwicklungsbindung ungueltig")
        meta = k.get("a_fenster_meta") or {}
        if int(meta.get("a_fenster") or 0) < 1:
            raise HoldoutFehler(f"Auswahlkandidat {symbol}: A-Fenster-Metadaten fehlen")


def _kandidaten_aus_auswahl(auswahl: Mapping[str, Any]) -> list[dict[str, Any]]:
    return sorted(
        (dict(k) for k in auswahl["kandidaten"]),
        key=lambda k: (
            k["symbol"], k["familie"], k["variante"], k["strategie"],
            k["parameter_hash"],
        ),
    )


def _vergleiche_auswahl_mit_erwartung(
    auswahl: Mapping[str, Any], erwartet: Mapping[str, Any],
) -> None:
    kandidaten = _kandidaten_aus_auswahl(auswahl)
    soll = _kandidaten_aus_auswahl(erwartet)
    if len(kandidaten) != len(soll):
        raise HoldoutFehler("Auswahlartefakt und Entwicklungsbericht weichen in der Anzahl ab")
    for ist, ref in zip(kandidaten, soll):
        for feld in (
            "symbol", "familie", "strategie", "variante", "parameter",
            "parameter_hash", "paper_schluessel", "registrierung_id",
        ):
            if ist.get(feld) != ref.get(feld):
                raise HoldoutFehler(
                    f"Auswahlartefakt weicht fuer {ref['symbol']} {ref['variante']} ab: {feld}"
                )
        if ist.get("a_fenster_meta") != ref.get("a_fenster_meta"):
            raise HoldoutFehler(
                f"Auswahlartefakt A-Fenster-Metadaten weichen ab: {ref['symbol']}"
            )


def _lade_holdout_daten(
    root: Path, auswahl: Mapping[str, Any],
) -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Validiert alle 34 Dateien vollstaendig und baut die vollen O-post+A-Reihen."""
    try:
        version = dv.lade_datenversion(pfad=root / PROFIL_REL)
    except SystemExit as fehler:
        raise HoldoutFehler(f"UTC-Datenversion nicht ladbar: {fehler}") from fehler
    if version.name != "utc":
        raise HoldoutFehler("Datenversion ist nicht utc")
    symbole = sorted({str(k["symbol"]) for k in auswahl["kandidaten"]})
    daten: dict[str, pd.DataFrame] = {}
    metas: dict[str, dict[str, Any]] = {}
    fingerabdruecke: dict[str, dict[str, Any]] = {}
    grenze = pd.Timestamp(ENTWICKLUNG_BIS_EXKLUSIV_UTC)
    start = pd.Timestamp(of.O_POST_START)
    ende = pd.Timestamp(A_FENSTER_BIS_UTC)
    for symbol in symbole:
        kandidat = next(
            k for k in auswahl["kandidaten"] if str(k["symbol"]) == symbol
        )
        meta = dict(kandidat["a_fenster_meta"])
        try:
            eintrag = version.eintrag(symbol)
            roh = dv.lade_utc_roh(version, symbol)
            df_all = dv.normalisiere_kerzen(roh, mit_spread=False)
        except SystemExit as fehler:
            raise HoldoutFehler(f"{symbol}: Datenpruefung fehlgeschlagen: {fehler}") from fehler
        if str(eintrag.get("ziel_sha256")) != str(meta.get("ziel_sha256")):
            raise HoldoutFehler(f"{symbol}: Ziel-SHA weicht vom Auswahlartefakt ab")
        if int(eintrag.get("zeilen") or -1) != int(meta.get("zeilen") or 0):
            raise HoldoutFehler(f"{symbol}: Zeilenzahl weicht vom Manifest ab")
        if int(eintrag.get("dev_n") or -1) != int(meta.get("dev_n") or 0):
            raise HoldoutFehler(f"{symbol}: dev_n weicht vom Manifest ab")
        segmente = eintrag.get("segmente") or {}
        if (segmente.get("O-pre") != meta.get("o_pre")
                or segmente.get("O-post") != meta.get("o_post")
                or segmente.get("N") != meta.get("n")):
            raise HoldoutFehler(f"{symbol}: Segmente weichen vom Manifest ab")
        if str(eintrag.get("bis_utc")) != str(meta.get("bis_utc")):
            raise HoldoutFehler(f"{symbol}: bis_utc weicht vom Manifest ab")
        if int(meta.get("dev_n") or 0) != int(meta.get("o_pre") or 0) + int(meta.get("o_post_entwicklung") or 0):
            raise HoldoutFehler(f"{symbol}: Manifest dev_n inkonsistent")
        if int(meta.get("a_fenster") or 0) != int(meta.get("o_post_im_a_fenster") or 0) + int(meta.get("n") or 0):
            raise HoldoutFehler(f"{symbol}: Manifest a_fenster inkonsistent")
        if len(df_all) != int(meta["zeilen"]):
            raise HoldoutFehler(f"{symbol}: Rohreihe hat nicht die Manifest-Zeilen")
        df = df_all[df_all["ts"] >= start].reset_index(drop=True)
        erwartete_zeilen = int(meta["o_post_entwicklung"]) + int(meta["a_fenster"])
        if len(df) != erwartete_zeilen:
            raise HoldoutFehler(
                f"{symbol}: O-post+A-Reihe {len(df)} statt {erwartete_zeilen} Zeilen"
            )
        if not bool(df["ts"].is_monotonic_increasing):
            raise HoldoutFehler(f"{symbol}: Zeitstempel nicht streng aufsteigend")
        if df.empty or df["ts"].iloc[0] < start:
            raise HoldoutFehler(f"{symbol}: Reihe beginnt vor O-post")
        dev_n = int((df["ts"] < grenze).sum())
        if dev_n != int(meta["o_post_entwicklung"]):
            raise HoldoutFehler(
                f"{symbol}: Entwicklungszeilen {dev_n} statt {meta['o_post_entwicklung']}"
            )
        holdout_n = len(df) - dev_n
        if holdout_n != int(meta["a_fenster"]):
            raise HoldoutFehler(
                f"{symbol}: A-Fenster-Zeilen {holdout_n} statt {meta['a_fenster']}"
            )
        if df["ts"].iloc[-1] > ende:
            raise HoldoutFehler(f"{symbol}: Reihe reicht ueber das A-Fenster hinaus")
        if df["ts"].iloc[-1] != pd.Timestamp(str(meta["bis_utc"])):
            raise HoldoutFehler(f"{symbol}: letzter Zeitstempel weicht vom Manifest ab")
        if bool((df["close"] <= 0).any()):
            raise HoldoutFehler(f"{symbol}: nichtpositive Schlusskurse")
        daten[symbol] = df
        metas[symbol] = meta
        fingerabdruecke[symbol] = fingerabdruck_aus_df(df, symbol, "H1")
    return daten, metas, fingerabdruecke


def _baue_pruefpass(
    fingerprint: Mapping[str, Any], cfg_h1: Config, commit: str,
    strategie: Strategie,
) -> dict[str, Any]:
    try:
        return Pruefpass.aus_teilen(
            dict(fingerprint), config_hash_fuer_lauf(cfg_h1), commit,
            strategie_version(strategie),
        ).als_dict()
    except ValueError as fehler:
        raise HoldoutFehler(f"Pruefpass unvollstaendig: {fehler}") from fehler


def _metrik_delta(dev: Mapping[str, Any], ho: Mapping[str, Any]) -> dict[str, Any]:
    felder = (
        "trades", "netto", "rendite_pct", "profit_factor", "sharpe",
        "max_drawdown_pct", "gebuehren", "erwartungswert", "avg_halte_bars",
        "zeit_im_markt_pct",
    )
    delta: dict[str, Any] = {}
    for feld in felder:
        a = dev.get(feld)
        b = ho.get(feld)
        if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
            delta[feld] = round(float(b) - float(a), 4)
        else:
            delta[feld] = None
    delta["hinweis"] = (
        "Holdout minus Entwicklung; die Entwicklungs-Walk-Forward-Kennzahlen "
        "enthalten keine Trefferquote, daher ist trefferquote_pct nicht "
        "entwicklungsseitig ableitbar."
    )
    return delta


def _metriken_kurz(k: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "trades": int(k.get("trades") or 0),
        "trefferquote_pct": k.get("trefferquote_pct"),
        "erwartungswert": k.get("erwartungswert"),
        "netto": k.get("netto"),
        "gebuehren": k.get("gebuehren"),
        "rendite_pct": k.get("rendite_pct"),
        "profit_factor": k.get("profit_factor"),
        "max_drawdown_pct": k.get("max_drawdown_pct"),
        "sharpe": k.get("sharpe"),
        "sortino": k.get("sortino"),
        "avg_halte_bars": k.get("avg_halte_bars"),
        "zeit_im_markt_pct": k.get("zeit_im_markt_pct"),
        "kosten_anteil_pct": k.get("kosten_anteil_pct"),
    }


def _familien_aggregat(
    familie: str, kandidaten: list[dict[str, Any]],
    familie_bericht: Mapping[str, Any],
) -> dict[str, Any]:
    eigene = [k for k in kandidaten if k["familie"] == familie]
    bestanden = [k for k in eigene if k["bestanden_gesamt"]]
    halt = [k for k in eigene if k["richter_gate_bestanden"]]
    kosten = [k for k in eigene if k["kosten_2x4x8_erfuellt"]]
    dev_trades = sum(int(k["entwicklung"]["walk_forward"].get("trades") or 0) for k in eigene)
    dev_netto = sum(float(k["entwicklung"]["walk_forward"].get("netto") or 0.0) for k in eigene)
    dev_geb = sum(float(k["entwicklung"]["walk_forward"].get("gebuehren") or 0.0) for k in eigene)
    ho_trades = sum(int(k["kennzahlen"].get("trades") or 0) for k in eigene)
    ho_netto = sum(float(k["kennzahlen"].get("netto") or 0.0) for k in eigene)
    ho_geb = sum(float(k["kennzahlen"].get("gebuehren") or 0.0) for k in eigene)
    fb = next(
        (f for f in familie_bericht.get("familien", []) if f.get("familie") == familie),
        {},
    )
    return {
        "familie": familie,
        "entwicklungsgewinner": int(fb.get("entwicklungsgewinner") or 0),
        "auswahl": len(eigene),
        "symbole": len({k["symbol"] for k in eigene}),
        "holdout_oeffnungen": sum(int(k["holdout_oeffnungen"]) for k in eigene),
        "richter_gates_bestanden": len(halt),
        "kostenbedingung_2x4x8_erfuellt": len(kosten),
        "bestanden_gesamt": len(bestanden),
        "nicht_bestanden": len(eigene) - len(bestanden),
        "symbole_bestanden": len({k["symbol"] for k in bestanden}),
        "entwicklung": {
            "trades": dev_trades,
            "netto": round(dev_netto, 2),
            "gebuehren": round(dev_geb, 2),
            "erwartungswert_je_trade": round(dev_netto / dev_trades, 4) if dev_trades else None,
        },
        "holdout": {
            "trades": ho_trades,
            "netto": round(ho_netto, 2),
            "gebuehren": round(ho_geb, 2),
            "erwartungswert_je_trade": round(ho_netto / ho_trades, 4) if ho_trades else None,
            "trefferquote_pct_mittel": (
                round(sum(float(k["kennzahlen"].get("trefferquote_pct") or 0.0) for k in eigene) / len(eigene), 2)
                if eigene else None
            ),
        },
        "vergleich": {
            "trades_delta": ho_trades - dev_trades,
            "netto_delta": round(ho_netto - dev_netto, 2),
            "gebuehren_delta": round(ho_geb - dev_geb, 2),
            "erwartungswert_je_trade_delta": (
                round(ho_netto / ho_trades - dev_netto / dev_trades, 4)
                if ho_trades and dev_trades else None
            ),
        },
        "familienbestaetigung": {
            "n": int(fb.get("n") or 0),
            "k": int(fb.get("k") or 0),
            "symbole_bestanden": int(fb.get("symbole_bestanden") or 0),
            "bestehensquote": fb.get("bestehensquote"),
            "wilson_untergrenze": fb.get("wilson_untergrenze"),
            "bedingungen": fb.get("bedingungen"),
            "bestaetigt": bool(fb.get("bestaetigt")),
            "status": fb.get("status"),
        },
    }


def _render_oeffnung_markdown(bericht: Mapping[str, Any]) -> str:
    z = bericht["zusammenfassung"]
    o = bericht["oeffnung"]
    zeilen = [
        "# OF-1/OF-2: Einmalige Holdout-Oeffnung (44 Kandidaten)",
        "",
        f"Stand: {bericht['stand']} · Status: `{bericht['status']}` · "
        f"Paper only, `order_freigabe={str(bericht['paper']['order_freigabe']).lower()}`.",
        "",
        "## Oeffnung und Sperren",
        "",
        f"- Freigegebene und verbrauchte Oeffnungswelle: **{o['verbrauchte_oeffnungswellen']}** "
        f"(genau eine).",
        f"- Protokollierte Einzeloeffnungen: **{o['protokollzeilen']}** in "
        f"`{bericht['lauf_id']}`; je Kandidat **{o['je_kandidat']}** von Budget "
        f"{o['budget_je_kandidat']} (Rest je Kandidat {o['rest_budget_je_kandidat']}).",
        f"- Weitere Holdout-Oeffnungen gesperrt: **{str(o['weitere_oeffnungen_gesperrt']).lower()}**; "
        f"Seite B geoeffnet: **{str(o['seite_b_geoeffnet']).lower()}**; "
        f"alter 8-Symbol-Holdout beruehrt: **{str(o['alter_8_symbol_holdout_beruehrt']).lower()}**.",
        f"- Regeln/Parameter/Gates unveraendert: **true**; keine neuen Kandidaten; kein Nachziehen.",
        f"- Gates-Hash: `{bericht['bindungen']['gates_hash']}`.",
    ]
    v = bericht.get("verlauf") or {}
    phasen = v.get("historische_phasen") or []
    if phasen:
        texte = []
        for phase in phasen:
            name = phase.get("phase")
            if name == "erstlauf":
                texte.append(
                    f"Erstlauf: {phase.get('protokollzeilen_geschrieben')} Protokollzeilen "
                    f"({phase.get('verknuepft')} verknuepft, "
                    f"{len(phase.get('unverknuepft') or [])} unverknuepft: "
                    f"{', '.join(phase.get('unverknuepft') or []) or 'keine'}); "
                    f"Abbruch: {phase.get('abbruch', '')}"
                )
            elif name == "fortsetzung":
                texte.append(
                    f"Fortsetzung derselben Welle: {phase.get('neu_geoeffnet')} neu geoeffnet; "
                    f"nachvalidiert: {', '.join(phase.get('nachvalidiert') or []) or 'keine'} "
                    f"({phase.get('nachvalidierung', '')}); wiederholte Holdout-Oeffnungen: "
                    f"{phase.get('wiederholte_holdout_oeffnungen', 0)}"
                )
            elif name == "berichtslauf":
                texte.append(
                    f"Berichtslauf: {phase.get('neu_geoeffnet')} neu geoeffnet; "
                    f"{phase.get('vorhandene_protokollzeilen')} vorhandene Protokollzeilen "
                    f"({phase.get('vorhandene_verknuepft')} verknuepft)"
                )
        zeilen += [
            "",
            "**Verlauf derselben einen Oeffnungswelle:** "
            + f"{v.get('grund', '')} "
            + " — ".join(texte) + ".",
        ]
    elif v.get("fortgesetzt"):
        zeilen += [
            "",
            "**Verlauf derselben einen Oeffnungswelle:** "
            f"{v.get('grund', '')} Beim Start dieses Laufs: "
            f"{v.get('vorab_protokollzeilen')} Protokollzeilen "
            f"({v.get('vorab_verknuepft')} verknuepft, "
            f"{len(v.get('vorab_unverknuepft') or [])} unverknuepft); "
            f"neu geoeffnet: {v.get('neu_geoeffnet')}; wiederholte "
            f"Holdout-Oeffnungen: {v.get('wiederholte_holdout_oeffnungen')}.",
        ]
    zeilen += [
        "",
        "## Auswahl und Familienbild",
        "",
        f"- Auswahl: **{z['auswahl']}** von {z['entwicklungsgewinner']} "
        f"Entwicklungsgewinnern; **{z['symbole']}** Symbole; "
        f"OF-1 **{z['auswahl_je_familie']['OF-1']}**, OF-2 **{z['auswahl_je_familie']['OF-2']}** "
        f"(Verhaeltnis 24:20 = 6:5).",
        f"- Auswahlregel: {bericht['auswahlregel']}",
        f"- Bestanden (Richter-Gates **und** Kostenbedingung 2x/4x/8x): "
        f"**{z['bestanden_gesamt']}** von 44; nicht bestanden: "
        f"**{z['nicht_bestanden']}**. Richter-Gates allein: "
        f"{z['richter_gates_bestanden']}; Kostenbedingung allein: "
        f"{z['kostenbedingung_2x4x8_erfuellt']}.",
        "",
        "| Familie | Auswahl | Symbole | Oeffnungen | Gates best. | Kosten best. | "
        "Gesamt best. | Nicht best. | Symbole best. | Familie bestaetigt | n/k | "
        "Quote | Wilson-U. |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|",
    ]
    for fam in bericht["familien"]:
        fb = fam["familienbestaetigung"]
        zeilen.append(
            f"| {fam['familie']} | {fam['auswahl']} | {fam['symbole']} | "
            f"{fam['holdout_oeffnungen']} | {fam['richter_gates_bestanden']} | "
            f"{fam['kostenbedingung_2x4x8_erfuellt']} | {fam['bestanden_gesamt']} | "
            f"{fam['nicht_bestanden']} | {fam['symbole_bestanden']} | "
            f"{str(fb['bestaetigt']).lower()} | {fb['n']}/{fb['k']} | "
            f"{_zahl((fb['bestehensquote'] or 0) * 100 if fb['bestehensquote'] is not None else None)} % | "
            f"{_zahl((fb['wilson_untergrenze'] or 0) * 100 if fb['wilson_untergrenze'] is not None else None)} % |"
        )
    zeilen += [
        "",
        "## Kandidaten (44)",
        "",
        "| Symbol | Familie | Variante | Parameter | Holdout-Trades | Trefferquote % | "
        "EW USD | Netto USD | Rendite % | PF | maxDD % | Gebuehren | Zeitraum | "
        "Anz. Symbole | Gates | Kosten 2/4/8 | Gesamt | Sperre |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|",
    ]
    for k in bericht["kandidaten"]:
        m = k["kennzahlen"]
        parameter = ", ".join(f"{key}={value}" for key, value in sorted(k["parameter"].items()))
        st = {int(round(float(s["faktor"]))): s for s in k["kosten_stress"]}
        kosten_text = "; ".join(
            f"{f}x {_zahl(st[f]['holdout'].get('netto'))}/"
            f"{_zahl(st[f]['holdout'].get('gebuehren'))} "
            f"({'ok' if st[f]['gebuehren_gedeckt'] else 'nein'})"
            for f in (2, 4, 8)
        )
        zeilen.append(
            f"| {k['symbol']} | {k['familie']} | {k['variante']} | {parameter} | "
            f"{m.get('trades')} | {_zahl(m.get('trefferquote_pct'), 1)} | "
            f"{_zahl(m.get('erwartungswert'))} | {_zahl(m.get('netto'))} | "
            f"{_zahl(m.get('rendite_pct'))} | {_zahl(m.get('profit_factor'))} | "
            f"{_zahl(m.get('max_drawdown_pct'))} | {_zahl(m.get('gebuehren'))} | "
            f"{k['zeitraum']['von']} bis {k['zeitraum']['bis']} | "
            f"{k['anzahl_symbole']} | "
            f"{'bestanden' if k['richter_gate_bestanden'] else 'abgelehnt'} | "
            f"{kosten_text} | {'bestanden' if k['bestanden_gesamt'] else 'nicht bestanden'} | "
            f"Budget {k['sperren']['holdout_budget']}, verbraucht "
            f"{k['sperren']['holdout_oeffnungen']}, Rest {k['sperren']['rest_budget']} |"
        )
    zeilen += [
        "",
        "## Richter-Ablehnungsgruende je Kandidat",
        "",
        "| Symbol | Variante | Richter-Gruende |",
        "|---|---|---|",
    ]
    for k in bericht["kandidaten"]:
        gruende = k.get("richter_gruende") or []
        text = "; ".join(str(g).replace("|", "\\|") for g in gruende) if gruende else "keine"
        zeilen.append(f"| {k['symbol']} | {k['variante']} | {text} |")
    zeilen += [
        "",
        "## Familienbestaetigung (unveraenderte Schwellen)",
        "",
        "| Familie | n | k | Symbole bestanden | Quote | Wilson-Untergrenze | "
        ">=10 Symbole | Quote >= 5 % | Wilson >= 2,5 % | Status |",
        "|---|---:|---:|---:|---:|---:|---|---|---|---|",
    ]
    for fam in bericht["familien"]:
        fb = fam["familienbestaetigung"]
        b = fb.get("bedingungen") or {}
        quote = fb.get("bestehensquote")
        wilson = fb.get("wilson_untergrenze")
        zeilen.append(
            f"| {fam['familie']} | {fb['n']} | {fb['k']} | {fb['symbole_bestanden']} | "
            f"{_zahl(quote * 100 if quote is not None else None)} % | "
            f"{_zahl(wilson * 100 if wilson is not None else None)} % | "
            f"{str(b.get('mindestens_10_symbole')).lower()} | "
            f"{str(b.get('bestehensquote_mindestens_5_prozent')).lower()} | "
            f"{str(b.get('wilson_mindestens_2_5_prozent')).lower()} | "
            f"{fb['status']} |"
        )
    zeilen += [
        "",
        "## Entwicklung gegen Holdout",
        "",
        "| Familie | Dev Trades | Dev Netto | Dev EW/Trade | Holdout Trades | "
        "Holdout Netto | Holdout EW/Trade | Delta Trades | Delta Netto | "
        "Delta EW/Trade |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for fam in bericht["familien"]:
        e = fam["entwicklung"]
        h = fam["holdout"]
        v = fam["vergleich"]
        zeilen.append(
            f"| {fam['familie']} | {e['trades']} | {_zahl(e['netto'])} | "
            f"{_zahl(e['erwartungswert_je_trade'])} | {h['trades']} | "
            f"{_zahl(h['netto'])} | {_zahl(h['erwartungswert_je_trade'])} | "
            f"{v['trades_delta']} | {_zahl(v['netto_delta'])} | "
            f"{_zahl(v['erwartungswert_je_trade_delta'])} |"
        )
    g = z["gesamt"]
    sb = bericht.get("schattenbuch") or z.get("schattenbuch") or {}
    zeilen += [
        f"| **Gesamt** | **{g['entwicklung']['trades']}** | "
        f"**{_zahl(g['entwicklung']['netto'])}** | "
        f"**{_zahl(g['entwicklung']['erwartungswert_je_trade'])}** | "
        f"**{g['holdout']['trades']}** | **{_zahl(g['holdout']['netto'])}** | "
        f"**{_zahl(g['holdout']['erwartungswert_je_trade'])}** | "
        f"**{g['vergleich']['trades_delta']}** | **{_zahl(g['vergleich']['netto_delta'])}** | "
        f"**{_zahl(g['vergleich']['erwartungswert_je_trade_delta'])}** |",
        "",
        "Die Entwicklungswerte sind der gebundene Walk-Forward-Bericht "
        "(O-post-Entwicklung bis 31.12.2023, inkl. 2x/4x/8x-Kostenstress); "
        "die Holdout-Werte stammen aus der einmaligen Oeffnung des A-Fensters "
        "2024-01-01 bis 2026-12-11. Die Entwicklung weist keine Trefferquote aus.",
        "",
        "## Schattenbuch",
        "",
        f"- Gestartet/festgeschrieben: **{sb['eingefroren']}** "
        f"Kandidaten (OF-1 {sb['je_familie']['OF-1']}, "
        f"OF-2 {sb['je_familie']['OF-2']}), Regeln "
        f"{sb['regeln']}.",
        f"- Bewertet: {sb['bewertet']}; Status: "
        f"{sb['status_counts']}; Schatten-Trades: "
        f"{sb['trades']}.",
        f"- Daten-Gate: {sb['begruendung_beispiel']}",
        "",
        "## Bindungen und Folgerung",
        "",
        f"- Auswahlartefakt: `{bericht['bindungen']['auswahl']['pfad']}` "
        f"(SHA-256 `{bericht['bindungen']['auswahl']['sha256']}`).",
        f"- Rohdaten: `{bericht['bindungen']['rohdaten']['pfad']}` "
        f"(SHA-256 `{bericht['bindungen']['rohdaten']['sha256']}`).",
        f"- Holdout-Ergebnisbericht: `{bericht['bindungen']['holdout_ergebnisse']['pfad']}` "
        f"(SHA-256 `{bericht['bindungen']['holdout_ergebnisse']['sha256']}`).",
        f"- Familienbestaetigung: `{bericht['bindungen']['familienbestaetigung']['pfad']}` "
        f"(SHA-256 `{bericht['bindungen']['familienbestaetigung']['sha256']}`).",
        "",
        bericht["folgerung"],
        "",
    ]
    return "\n".join(zeilen)


def _folgerung(
    kandidaten: list[dict[str, Any]], familien: list[dict[str, Any]],
    gesamt: Mapping[str, Any],
) -> str:
    bestanden = [k for k in kandidaten if k["bestanden_gesamt"]]
    teile = [
        f"Von 44 geoeffneten Kandidaten bestehen {len(bestanden)} die "
        "Richter-Holdout-Gates und die Gebuehrenbedingung 2x/4x/8x.",
    ]
    if bestanden:
        teile.append(
            "Bestanden: " + ", ".join(
                f"{k['symbol']} ({k['familie']}, {k['variante']})" for k in bestanden
            ) + "."
        )
    else:
        teile.append("Kein Kandidat besteht beide Bedingungen.")
    for fam in familien:
        fb = fam["familienbestaetigung"]
        teile.append(
            f"{fam['familie']}: n={fb['n']}, k={fb['k']}, "
            f"bestaetigte Symbole={fb['symbole_bestanden']}, Status={fb['status']}."
        )
    teile.append(
        f"Gesamt Holdout: {gesamt['holdout']['trades']} Trades, Netto "
        f"{_zahl(gesamt['holdout']['netto'])} USD, EW/Trade "
        f"{_zahl(gesamt['holdout']['erwartungswert_je_trade'])} USD gegen "
        f"Entwicklung {gesamt['entwicklung']['trades']} Trades, Netto "
        f"{_zahl(gesamt['entwicklung']['netto'])} USD, EW/Trade "
        f"{_zahl(gesamt['entwicklung']['erwartungswert_je_trade'])} USD."
    )
    return " ".join(teile)


def _lese_vorab_stand(
    db_pfad: Path, auswahl: Mapping[str, Any],
    fingerabdruecke: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Liest einen bereits begonnenen Oeffnungslauf read-only und prueft ihn."""
    try:
        conn = sqlite3.connect(f"{db_pfad.resolve().as_uri()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
    except sqlite3.Error as fehler:
        raise HoldoutFehler(f"Datenbank nicht read-only lesbar: {fehler}") from fehler
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM holdout_zugriffe ORDER BY id"
        )]
        if not rows:
            return {"zugriffe": [], "by_key": {}, "lauf_id": None,
                    "linked": 0, "unlinked": []}
        sel_by_key = {
            kandidatenschluessel(str(k["symbol"]), str(k["strategie"]), str(k["parameter_hash"])): k
            for k in auswahl["kandidaten"]
        }
        lauf_ids = {str(r.get("lauf") or "") for r in rows}
        if len(lauf_ids) != 1 or "" in lauf_ids:
            raise HoldoutFehler("Vorhandene Protokollzeilen tragen nicht genau einen Lauf")
        lauf_id = next(iter(lauf_ids))
        by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
        linked = 0
        unlinked: list[dict[str, Any]] = []
        for row in rows:
            if str(row.get("zweck")) != "bericht":
                raise HoldoutFehler("Vorhandene Protokollzeile hat fremden Zweck")
            key = kandidatenschluessel(
                str(row.get("symbol") or ""), str(row.get("strategie") or ""),
                str(row.get("parameter_hash") or ""),
            )
            k = sel_by_key.get(key)
            if k is None:
                raise HoldoutFehler("Vorhandene Protokollzeile gehoert nicht zur Auswahl")
            if key in by_key:
                raise HoldoutFehler(f"Kandidat doppelt geoeffnet: {key[0]} {key[1]}")
            fp = fingerabdruecke.get(k["symbol"]) or {}
            if str(row.get("daten_fingerabdruck")) != str(fp.get("daten_fingerabdruck")):
                raise HoldoutFehler(f"{k['symbol']}: Protokoll-Fingerabdruck weicht ab")
            ergebnis = str(row.get("ergebnis") or "")
            grund = str(row.get("grund") or "")
            if ergebnis not in ("bestanden", "abgelehnt"):
                raise HoldoutFehler(f"{k['symbol']}: Protokollzeile nicht sauber abgeschlossen")
            if (ergebnis == "bestanden") != (grund == ""):
                raise HoldoutFehler(f"{k['symbol']}: Protokoll-Ergebnis und Grund widersprechen")
            vid = row.get("validierung_id")
            validation: dict[str, Any] | None = None
            schatten: dict[str, Any] | None = None
            if vid is not None:
                vrow = conn.execute(
                    "SELECT * FROM validierungen WHERE id=?", (int(vid),)
                ).fetchone()
                if vrow is None:
                    raise HoldoutFehler(f"{k['symbol']}: Protokoll-Validierung fehlt")
                validation = dict(vrow)
                if (str(validation.get("symbol")) != k["symbol"]
                        or str(validation.get("strategie")) != k["strategie"]
                        or str(validation.get("schluessel")) != k["paper_schluessel"]
                        or str(validation.get("lauf")) != lauf_id
                        or str(validation.get("urteil")) != ergebnis):
                    raise HoldoutFehler(f"{k['symbol']}: Validierung passt nicht zur Protokollzeile")
                try:
                    vb = json.loads(str(validation.get("bericht") or "{}"))
                except (TypeError, ValueError) as fehler:
                    raise HoldoutFehler(f"{k['symbol']}: Validierungsbericht nicht lesbar") from fehler
                ho = vb.get("holdout") if isinstance(vb, Mapping) else None
                if not isinstance(ho, Mapping):
                    raise HoldoutFehler(f"{k['symbol']}: Holdout-Bericht fehlt in Validierung")
                gruende = [str(g) for g in (ho.get("gruende") or [])]
                if (ho.get("bestanden") is not (ergebnis == "bestanden")
                        or bool(vb.get("holdout_bestanden")) != (ergebnis == "bestanden")
                        or "; ".join(gruende) != grund):
                    raise HoldoutFehler(f"{k['symbol']}: Holdout-Ergebnis in Validierung weicht ab")
                srows = list(conn.execute(
                    "SELECT * FROM schatten_kandidaten WHERE validierung_id=?", (int(vid),)
                ))
                if len(srows) > 1:
                    raise HoldoutFehler(f"{k['symbol']}: mehrere Schattenkandidaten zur Validierung")
                if srows:
                    schatten = dict(srows[0])
                    if (str(schatten.get("symbol")) != k["symbol"]
                            or str(schatten.get("strategie")) != k["strategie"]
                            or str(schatten.get("zeitrahmen")) != "H1"
                            or str(schatten.get("status")) == "ohne_parameter"):
                        raise HoldoutFehler(f"{k['symbol']}: vorhandener Schattenkandidat ungueltig")
                linked += 1
            else:
                unlinked.append({"symbol": k["symbol"], "variante": k["variante"],
                                 "zugriff_id": int(row["id"])})
                existing_val = conn.execute(
                    "SELECT id FROM validierungen WHERE symbol=? AND strategie=? AND lauf=?",
                    (k["symbol"], k["strategie"], lauf_id),
                ).fetchone()
                if existing_val is not None:
                    raise HoldoutFehler(
                        f"{k['symbol']}: Validierung ohne Protokollverknuepfung vorhanden"
                    )
            by_key[key] = {"row": row, "validation": validation, "schatten": schatten,
                           "linked": vid is not None}
        return {"zugriffe": rows, "by_key": by_key, "lauf_id": lauf_id,
                "linked": linked, "unlinked": unlinked}
    except sqlite3.Error as fehler:
        raise HoldoutFehler(f"Vorabstand nicht read-only lesbar: {fehler}") from fehler
    finally:
        conn.close()


def _ergebnis_datensatz(
    k: Mapping[str, Any], ho: Mapping[str, Any], ho_k: Mapping[str, Any],
    bestanden_gates: bool, gruende: list[str], zugriff_id: int, vid: int,
    schatten_id: int, stress: list[dict[str, Any]], kosten_ok: bool,
    p_pass: Mapping[str, Any],
) -> dict[str, Any]:
    bestanden_gesamt = bool(bestanden_gates and kosten_ok)
    wf_dev = dict(k["entwicklung"]["walk_forward"])
    return {
        "symbol": k["symbol"],
        "familie": k["familie"],
        "strategie": k["strategie"],
        "variante": k["variante"],
        "parameter": dict(k["parameter"]),
        "parameter_hash": k["parameter_hash"],
        "paper_schluessel": k["paper_schluessel"],
        "registrierung_id": k["registrierung_id"],
        "entwicklung": dict(k["entwicklung"]),
        "entwicklung_vs_holdout": _metrik_delta(wf_dev, ho_k),
        "holdout_oeffnungen": 1,
        "holdout_zugriff_id": zugriff_id,
        "validierung_id": vid,
        "schatten_kandidat_id": int(schatten_id),
        "pruefpass": dict(p_pass),
        "zeitraum": {"von": str(ho["von"]), "bis": str(ho["bis"])},
        "anzahl_symbole": 1,
        "kennzahlen": dict(ho_k),
        "kaufen_halten_pct": ho.get("kaufen_halten_pct"),
        "richter_gate_bestanden": bestanden_gates,
        "richter_gruende": list(gruende),
        "kosten_stress": stress,
        "kosten_2x4x8_erfuellt": bool(kosten_ok),
        "bestanden_gesamt": bestanden_gesamt,
        "status": "bestanden" if bestanden_gesamt else "nicht_bestanden",
        "sperren": {
            "holdout_budget": 1,
            "holdout_oeffnungen": 1,
            "rest_budget": 0,
            "weitere_oeffnungen": False,
            "order_freigabe": False,
            "paper_only": True,
        },
        "trade_liste_in_validierung": True,
        "a_fenster_meta": dict(k["a_fenster_meta"]),
    }


def oeffne_holdout(
    root: str | Path = ROOT,
    *,
    auswahl_pfad: str | Path | None = None,
    auswahl_sha: str | None = None,
    stand: str | None = None,
    fortsetzen: bool = False,
    fortsetzen_grund: str = "",
) -> dict[str, Any]:
    """Fuehrt die einmalige Holdout-Oeffnung aus; verweigert jeden zweiten Lauf.

    ``fortsetzen`` ist nur fuer eine unterbrochene, noch nicht vollstaendige
    Oeffnungswelle zulaessig. Bereits geoeffnete Kandidaten werden dabei nicht
    erneut geoeffnet; ihre Ergebnisse werden aus Protokoll/Validierung
    fortgeschrieben. Nach Abschluss verweigern vorhandene Artefakte und
    Protokollzeilen jeden weiteren Lauf.
    """
    root = Path(root).resolve()
    ziel_auswahl = Path(auswahl_pfad) if auswahl_pfad is not None else root / AUSWAHL_JSON_REL
    if not ziel_auswahl.is_file():
        raise HoldoutFehler(f"Auswahlartefakt fehlt: {ziel_auswahl}")
    auswahl_sha_ist = _sha256(ziel_auswahl)
    erwartete_sha = AUSWAHL_SHA if auswahl_sha is None else auswahl_sha
    auswahl = _lies_json(ziel_auswahl, "Auswahlartefakt")
    _pruefe_auswahl_artefakt(auswahl, auswahl_sha_ist, erwartete_sha)

    for rel in (
        RAW_JSON_REL, ERGEBNISSE_JSON_REL, FAMILIE_JSON_REL, FAMILIE_MD_REL,
        OEFFNUNG_JSON_REL, OEFFNUNG_MD_REL,
    ):
        if (root / rel).exists():
            raise HoldoutFehler(
                f"Oeffnungsartefakt existiert bereits und verhindert eine zweite Oeffnung: {rel}"
            )

    ctx = _lade_kontext(root)
    _verlange_historischen_strategien_code(ctx)
    if auswahl["quelle"]["entwicklung"]["sha256"] != ctx["dev_sha"]:
        raise HoldoutFehler("Auswahlartefakt passt nicht zum Entwicklungsbericht")
    if auswahl["quelle"]["a_fenster_manifest"]["sha256"] != ctx["manifest_sha"]:
        raise HoldoutFehler("Auswahlartefakt passt nicht zum A-Fenster-Manifest")
    erwartet = _erwartete_auswahl(ctx["dev"], ctx)
    _pruefe_auswahl_artefakt(auswahl, auswahl_sha_ist, erwartete_sha)
    _vergleiche_auswahl_mit_erwartung(auswahl, erwartet)

    db_ro = _db_zaehlung_ro(ctx["db_pfad"])
    vorhandene_oeffnungen = bool(
        db_ro["holdout_zugriffe"] != 0 or db_ro["holdout_zugriffe_of"] != 0
    )
    if vorhandene_oeffnungen:
        if not fortsetzen:
            raise HoldoutFehler(
                f"Datenbank enthaelt bereits Holdout-Oeffnungen ({db_ro}); keine zweite Oeffnung"
            )
        if db_ro["holdout_zugriffe_of"] != db_ro["holdout_zugriffe"]:
            raise HoldoutFehler("Vorhandene Holdout-Zeilen sind nicht ausschliesslich OF-Zeilen")
        if db_ro["experimente"] != 3354:
            raise HoldoutFehler("Registerumfang weicht bei der Fortsetzung ab")
        # Der Stufe-2-Trockenlauf verlangt 0 OF-Oeffnungen und ist nur vor der
        # ersten Oeffnung anwendbar; bei der Fortsetzung ersetzt die Pruefung
        # des Vorabstands (unten) diese Kontrolle, ohne etwas zu oeffnen.
    else:
        if fortsetzen:
            raise HoldoutFehler("Keine begonnene Oeffnung vorhanden; --fortsetzen nicht noetig")
        trocken = _trockenlauf(root, ctx)
        _pruefe_trockenlauf_plan(ctx, trocken, auswahl)

    try:
        cfg_h1 = lr.h1_config(str(ctx["config_pfad"]))
    except SystemExit as fehler:
        raise HoldoutFehler(f"H1-Konfiguration nicht ladbar: {fehler}") from fehler
    if gates_aus_config(cfg_h1) != gates_aus_config(ctx["config"]):
        raise HoldoutFehler("H1-Konfiguration aendert die Validierungs-Gates")
    if cfg_h1["paper"].get("order_freigabe") is not False:
        raise HoldoutFehler("order_freigabe in H1-Konfiguration nicht false")
    cfg_h1 = cfg_h1.mit_holdout_grenze(PRUEF_GRENZE)
    if cfg_h1["validierung"].get("holdout_grenze") != PRUEF_GRENZE:
        raise HoldoutFehler("H1-Holdout-Grenze nicht gesetzt")
    try:
        raster = of_strategien(cfg_h1)
    except SystemExit as fehler:
        raise HoldoutFehler(f"OF-Strategien nicht ladbar: {fehler}") from fehler
    for name in STRATEGIEN_JE_FAMILIE.values():
        if name not in raster:
            raise HoldoutFehler(f"Strategie {name} fehlt im H1-Raster")
    for k in auswahl["kandidaten"]:
        strategie = raster[k["strategie"]]
        grid = [dict(p) for p in strategie.grid]
        if dict(k["parameter"]) not in grid:
            raise HoldoutFehler(
                f"{k['symbol']}: Parameter {k['parameter']} nicht im gebundenen Raster"
            )
    grenzen = RisikoGrenzen.aus_config(cfg_h1)

    daten, metas, fingerabdruecke = _lade_holdout_daten(root, auswahl)
    vorab = _lese_vorab_stand(ctx["db_pfad"], auswahl, fingerabdruecke)
    if vorhandene_oeffnungen:
        if not vorab["zugriffe"]:
            raise HoldoutFehler("Vorhandene Oeffnungen nicht lesbar")
        lauf_id = str(vorab["lauf_id"])
    else:
        if vorab["zugriffe"]:
            raise HoldoutFehler("Datenbank hat vor der Oeffnung Holdout-Zeilen bekommen")
        lauf_id = "of-holdout-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    vorab_by_key = vorab["by_key"]
    neu_geoeffnet = sum(
        1 for k in auswahl["kandidaten"]
        if kandidatenschluessel(str(k["symbol"]), str(k["strategie"]), str(k["parameter_hash"])) not in vorab_by_key
    )
    verlauf: dict[str, Any] = {
        "oeffnungswelle": 1,
        "fortgesetzt": bool(vorab["zugriffe"]),
        "vorab_protokollzeilen": len(vorab["zugriffe"]),
        "vorab_verknuepft": int(vorab["linked"]),
        "vorab_unverknuepft": list(vorab["unlinked"]),
        "neu_geoeffnet": neu_geoeffnet,
        "wiederholte_holdout_oeffnungen": 0,
    }
    if vorab["zugriffe"]:
        verlauf["grund"] = fortsetzen_grund or (
            "Fortsetzung nach Abbruch; bereits geoeffnete Kandidaten wurden nicht erneut geoeffnet."
        )
        verlauf["hinweis"] = (
            "Bereits geoeffnete Kandidaten wurden aus den vorhandenen "
            "Protokoll-/Validierungsdaten fortgeschrieben; nur noch nicht "
            "geoeffnete Kandidaten erhielten je genau eine neue Protokollzeile."
        )

    zeit = stand or _utc_jetzt()
    commit = code_commit()
    pruefpaesse: dict[tuple[str, str], dict[str, Any]] = {}
    for k in _kandidaten_aus_auswahl(auswahl):
        symbol = k["symbol"]
        fp = fingerabdruecke[symbol]
        p_kandidat = _baue_pruefpass(
            fp, cfg_h1, commit, raster[k["strategie"]],
        )
        if p_kandidat["daten_fingerabdruck"] != fp["daten_fingerabdruck"]:
            raise HoldoutFehler(f"{symbol}: Fingerabdruck weicht ab")
        pruefpaesse[(symbol, k["strategie"])] = p_kandidat
    db = Facts(ctx["db_pfad"])
    protokoll = HoldoutProtokoll(db, lauf_id, "bericht", fingerabdruecke)
    kandidaten_ergebnisse: list[dict[str, Any]] = []
    for k in _kandidaten_aus_auswahl(auswahl):
        symbol = k["symbol"]
        df = daten[symbol]
        meta = metas[symbol]
        strategie = raster[k["strategie"]]
        parameter = dict(k["parameter"])
        dev_n = int(meta["o_post_entwicklung"])
        p_pass = pruefpaesse[(symbol, k["strategie"])]
        key = kandidatenschluessel(symbol, k["strategie"], k["parameter_hash"])
        vor = vorab_by_key.get(key)
        if vor is not None:
            row = vor["row"]
            zugriff_id = int(row["id"])
            signale = strategie.signale(df, parameter)
            erg = backtest(
                df, signale, cfg_h1, grenzen, start=dev_n, ende=len(df), symbol=symbol,
            )
            ho_k = dict(erg.kennzahlen)
            trades = list(erg.trades or [])
            if vor["linked"]:
                val = vor["validation"]
                try:
                    vb = json.loads(str(val.get("bericht") or "{}"))
                except (TypeError, ValueError) as fehler:
                    raise HoldoutFehler(f"{symbol}: Validierungsbericht nicht lesbar") from fehler
                ho = dict(vb.get("holdout") or {})
                if dict(ho.get("kennzahlen") or {}) != ho_k:
                    raise HoldoutFehler(f"{symbol}: gespeicherte Holdout-Kennzahlen weichen ab")
                for feld in (
                    "daten_fingerabdruck", "daten_von", "daten_bis", "kerzen",
                    "config_hash", "code_commit", "strategie_version",
                ):
                    if str(val.get(feld)) != str(p_pass.get(feld)):
                        raise HoldoutFehler(f"{symbol}: Pruefpass der Validierung weicht ab: {feld}")
                bestanden_gates = bool(ho.get("bestanden") is True)
                gruende = [str(g) for g in (ho.get("gruende") or [])]
                vid = int(row["validierung_id"])
                if vor["schatten"] is not None:
                    schatten_id = int(vor["schatten"]["id"])
                else:
                    schatten_id = int(friere_ein(
                        db, validierung_id=vid, symbol=symbol, strategie=strategie.name,
                        parameter=parameter, urteil=str(val.get("urteil") or "abgelehnt"),
                        pruefpass=p_pass, zeitrahmen="H1",
                    ) or 0)
                    if not schatten_id:
                        raise HoldoutFehler(f"{symbol}: Schattenbuch-Eintrag fehlgeschlagen")
            else:
                bestanden_gates = str(row["ergebnis"]) == "bestanden"
                grund_text = str(row["grund"] or "")
                gruende = [] if not grund_text else grund_text.split("; ")
                if "; ".join(gruende) != grund_text:
                    raise HoldoutFehler(f"{symbol}: Protokollgrund nicht rekonstruierbar")
                basis = float(df["close"].iloc[dev_n])
                benchmark = (float(df["close"].iloc[-1]) / basis - 1) * 100 if basis > 0 else 0.0
                ho = {
                    "von": str(df["ts"].iloc[dev_n])[:19],
                    "bis": str(df["ts"].iloc[-1])[:19],
                    "kennzahlen": dict(ho_k),
                    "kaufen_halten_pct": round(benchmark, 2),
                    "bestanden": bestanden_gates,
                    "gruende": list(gruende),
                }
                u2 = Urteil(
                    symbol=symbol, strategie=strategie.name, parameter=parameter,
                    beschreibung=strategie.beschreibung,
                    urteil="bestanden" if bestanden_gates else "abgelehnt",
                    schluessel=k["paper_schluessel"],
                )
                u2.holdout = dict(ho)
                u2.holdout_bestanden = bestanden_gates
                u2.holdout_ab = str(ho["von"])
                u2.holdout_zugriff_id = zugriff_id
                u2.trades = trades
                if gruende:
                    u2.gruende = [f"Versiegelter Holdout: {g}" for g in gruende]
                else:
                    u2.erfuellt = [
                        f"Versiegelter Holdout bestanden (PF {ho_k.get('profit_factor')}, "
                        f"{ho_k.get('trades', 0)} Trades)"
                    ]
                d2 = u2.als_dict()
                vid = db.validierung_speichern(
                    symbol, strategie.name, k["paper_schluessel"], parameter,
                    u2.urteil, strategie.beschreibung, d2, trades,
                    lauf=lauf_id, zeitrahmen="H1", pruefpass=p_pass,
                )
                if not protokoll.verknuepfe(zugriff_id, vid):
                    raise HoldoutFehler(f"{symbol}: Protokollzeile nicht mit Validierung verknuepft")
                schatten_id = int(friere_ein(
                    db, validierung_id=vid, symbol=symbol, strategie=strategie.name,
                    parameter=parameter, urteil=u2.urteil, pruefpass=p_pass, zeitrahmen="H1",
                ) or 0)
                if not schatten_id:
                    raise HoldoutFehler(f"{symbol}: Schattenbuch-Eintrag fehlgeschlagen")
            stress: list[dict[str, Any]] = []
            for faktor in KOSTEN_FAKTOREN:
                if faktor == 1:
                    k_erg = dict(erg.kennzahlen)
                else:
                    k_erg = dict(backtest(
                        df, signale, cfg_h1, grenzen, start=dev_n, ende=len(df),
                        symbol=symbol, kosten_faktor=float(faktor),
                    ).kennzahlen)
                gedeckt = gebuehren_gedeckt(
                    float(k_erg.get("netto") or 0.0), float(k_erg.get("gebuehren") or 0.0)
                )
                stress.append({
                    "faktor": float(faktor),
                    "holdout": _metriken_kurz(k_erg),
                    "gebuehren_gedeckt": bool(gedeckt),
                })
            kosten_ok = all(
                s["gebuehren_gedeckt"] for s in stress
                if int(round(s["faktor"])) in (2, 4, 8)
            )
            kandidaten_ergebnisse.append(_ergebnis_datensatz(
                k, ho, ho_k, bestanden_gates, gruende, zugriff_id, vid,
                schatten_id, stress, kosten_ok, p_pass,
            ))
            continue
        u = Urteil(
            symbol=symbol,
            strategie=strategie.name,
            parameter=parameter,
            beschreibung=strategie.beschreibung,
            urteil="offen",
            schluessel=k["paper_schluessel"],
        )
        pruefe_holdout(u, df, strategie, cfg_h1, grenzen, protokoll=protokoll)
        zugriff_id = int(u.holdout_zugriff_id or 0)
        if zugriff_id <= 0:
            raise HoldoutFehler(f"{symbol}: Holdout-Protokoll lieferte keine Zeilen-ID")
        ho = dict(u.holdout or {})
        ho_k = dict(ho.get("kennzahlen") or {})
        bestanden_gates = bool(ho.get("bestanden") is True)
        gruende = [str(g) for g in (ho.get("gruende") or [])]
        if bestanden_gates and gruende:
            raise HoldoutFehler(f"{symbol}: bestandenes Gate mit Gruenden")
        if not bestanden_gates and not gruende:
            raise HoldoutFehler(f"{symbol}: abgelehntes Gate ohne Grund")
        if bool(u.holdout_bestanden) != bestanden_gates:
            raise HoldoutFehler(f"{symbol}: Holdout-Urteil inkonsistent")
        if str(ho.get("von")) != str(df["ts"].iloc[dev_n])[:19]:
            raise HoldoutFehler(f"{symbol}: Holdout-Beginn weicht ab")
        if str(ho.get("bis")) != str(df["ts"].iloc[-1])[:19]:
            raise HoldoutFehler(f"{symbol}: Holdout-Ende weicht ab")
        signale = strategie.signale(df, parameter)
        erg = backtest(
            df, signale, cfg_h1, grenzen, start=dev_n, ende=len(df), symbol=symbol,
        )
        if dict(erg.kennzahlen) != ho_k:
            raise HoldoutFehler(f"{symbol}: Holdout-Kennzahlen nicht reproduzierbar")
        trades = list(erg.trades or [])
        stress: list[dict[str, Any]] = []
        for faktor in KOSTEN_FAKTOREN:
            if faktor == 1:
                k_erg = dict(erg.kennzahlen)
            else:
                k_erg = dict(backtest(
                    df, signale, cfg_h1, grenzen, start=dev_n, ende=len(df),
                    symbol=symbol, kosten_faktor=float(faktor),
                ).kennzahlen)
            gedeckt = gebuehren_gedeckt(
                float(k_erg.get("netto") or 0.0), float(k_erg.get("gebuehren") or 0.0)
            )
            stress.append({
                "faktor": float(faktor),
                "holdout": _metriken_kurz(k_erg),
                "gebuehren_gedeckt": bool(gedeckt),
            })
        kosten_ok = all(
            s["gebuehren_gedeckt"] for s in stress if int(round(s["faktor"])) in (2, 4, 8)
        )
        bestanden_gesamt = bool(bestanden_gates and kosten_ok)

        u.trades = trades
        d = u.als_dict()
        vid = db.validierung_speichern(
            symbol, strategie.name, k["paper_schluessel"], parameter, u.urteil,
            strategie.beschreibung, d, trades, lauf=lauf_id, zeitrahmen="H1",
            pruefpass=p_pass,
        )
        if not protokoll.verknuepfe(zugriff_id, vid):
            raise HoldoutFehler(f"{symbol}: Protokollzeile nicht mit Validierung verknuepft")
        schatten_id = friere_ein(
            db, validierung_id=vid, symbol=symbol, strategie=strategie.name,
            parameter=parameter, urteil=u.urteil, pruefpass=p_pass, zeitrahmen="H1",
        )
        if not schatten_id:
            raise HoldoutFehler(f"{symbol}: Schattenbuch-Eintrag fehlgeschlagen")
        wf_dev = dict(k["entwicklung"]["walk_forward"])
        kandidaten_ergebnisse.append({
            "symbol": symbol,
            "familie": k["familie"],
            "strategie": k["strategie"],
            "variante": k["variante"],
            "parameter": parameter,
            "parameter_hash": k["parameter_hash"],
            "paper_schluessel": k["paper_schluessel"],
            "registrierung_id": k["registrierung_id"],
            "entwicklung": dict(k["entwicklung"]),
            "entwicklung_vs_holdout": _metrik_delta(wf_dev, ho_k),
            "holdout_oeffnungen": 1,
            "holdout_zugriff_id": zugriff_id,
            "validierung_id": vid,
            "schatten_kandidat_id": int(schatten_id),
            "pruefpass": p_pass,
            "zeitraum": {"von": str(ho["von"]), "bis": str(ho["bis"])},
            "anzahl_symbole": 1,
            "kennzahlen": dict(ho_k),
            "kaufen_halten_pct": ho.get("kaufen_halten_pct"),
            "richter_gate_bestanden": bestanden_gates,
            "richter_gruende": gruende,
            "kosten_stress": stress,
            "kosten_2x4x8_erfuellt": bool(kosten_ok),
            "bestanden_gesamt": bestanden_gesamt,
            "status": "bestanden" if bestanden_gesamt else "nicht_bestanden",
            "sperren": {
                "holdout_budget": 1,
                "holdout_oeffnungen": 1,
                "rest_budget": 0,
                "weitere_oeffnungen": False,
                "order_freigabe": False,
                "paper_only": True,
            },
            "trade_liste_in_validierung": True,
        "a_fenster_meta": dict(k["a_fenster_meta"]),
        })

    zugriffe = db.holdout_zugriffe()
    if len(zugriffe) != ERWARTETE_AUSWAHL:
        raise HoldoutFehler(
            f"Protokoll enthaelt {len(zugriffe)} statt 44 Holdout-Zeilen"
        )
    zugriff_ids = {int(z["id"]) for z in zugriffe}
    ergebnis_ids = {k["holdout_zugriff_id"] for k in kandidaten_ergebnisse}
    if zugriff_ids != ergebnis_ids or len(ergebnis_ids) != ERWARTETE_AUSWAHL:
        raise HoldoutFehler("Protokollzeilen passen nicht eineindeutig zu den Kandidaten")
    if any(z.get("validierung_id") is None for z in zugriffe):
        raise HoldoutFehler("Mindestens eine Protokollzeile ist nicht mit Validierung verknuepft")
    if any(str(z.get("zweck")) != "bericht" or str(z.get("lauf")) != lauf_id for z in zugriffe):
        raise HoldoutFehler("Protokollzeilen tragen fremden Lauf oder Zweck")
    if any(str(z.get("ergebnis")) not in ("bestanden", "abgelehnt") for z in zugriffe):
        raise HoldoutFehler("Protokollzeile nicht sauber abgeschlossen")
    if any(str(z.get("ergebnis")) == "bestanden" and str(z.get("grund") or "") for z in zugriffe):
        raise HoldoutFehler("Bestandene Protokollzeile mit Grund")
    if any(str(z.get("ergebnis")) == "abgelehnt" and not str(z.get("grund") or "") for z in zugriffe):
        raise HoldoutFehler("Abgelehnte Protokollzeile ohne Grund")
    for k in kandidaten_ergebnisse:
        pass_j = k["pruefpass"]
        erwartete_kerzen = (
            int(k["a_fenster_meta"]["o_post_entwicklung"])
            + int(k["a_fenster_meta"]["a_fenster"])
        )
        if int(pass_j["kerzen"]) != erwartete_kerzen:
            raise HoldoutFehler(f"{k['symbol']}: Pruefpass-Kerzenzahl weicht ab")
        if pass_j["daten_bis"] != k["zeitraum"]["bis"].replace("T", " "):
            raise HoldoutFehler(f"{k['symbol']}: Pruefpass-Datenbis weicht ab")

    schatten_rows = db.schatten_kandidaten()
    schatten_vids = {int(r["validierung_id"]) for r in schatten_rows if r.get("validierung_id") is not None}
    for k in kandidaten_ergebnisse:
        if k["validierung_id"] not in schatten_vids:
            raise HoldoutFehler(f"{k['symbol']}: Schattenkandidat fehlt nach Einfrieren")
    schatten_by_vid = {
        int(r["validierung_id"]): r for r in schatten_rows if r.get("validierung_id") is not None
    }
    for k in kandidaten_ergebnisse:
        eintrag = schatten_by_vid[k["validierung_id"]]
        if int(eintrag["id"]) != k["schatten_kandidat_id"]:
            raise HoldoutFehler(f"{k['symbol']}: Schattenkandidat-ID weicht ab")
        if str(eintrag.get("status")) == "ohne_parameter":
            raise HoldoutFehler(f"{k['symbol']}: Schattenkandidat ohne Parameter")
        try:
            bewertet = bewerte_kandidat(db, eintrag, cfg_h1, grenzen)
        except Exception as fehler:  # noqa: BLE001 - Schattenbuch beobachtend, festhalten
            bewertet = {
                **eintrag,
                "status": str(eintrag.get("status") or "offen"),
                "trades": int(eintrag.get("trades") or 0),
                "begruendung": f"Schattenbewertung fehlgeschlagen: {fehler}",
            }
        k["schatten"] = {
            "kandidat_id": int(bewertet.get("id") or eintrag["id"]),
            "status": str(bewertet.get("status") or "offen"),
            "trades": int(bewertet.get("trades") or 0),
            "begruendung": str(bewertet.get("begruendung") or ""),
        }

    # Rohdatenbericht mit allen 165 Entwicklungsgewinnern (44 x 1, 121 x 0).
    ergebnis_nach_key = {
        kandidatenschluessel(k["symbol"], k["strategie"], k["parameter_hash"]): k
        for k in kandidaten_ergebnisse
    }
    raw_kandidaten: list[dict[str, Any]] = []
    for gewinner in entwicklungsgewinner(ctx["dev"]):
        key = gewinner["schluessel"]
        e = ergebnis_nach_key.get(key)
        basis = {
            "symbol": gewinner["symbol"],
            "familie": gewinner["familie"],
            "strategie": gewinner["strategie"],
            "variante": gewinner["variante"],
            "parameter": dict(gewinner["parameter"]),
            "parameter_hash": gewinner["parameter_hash"],
            "registrierung_id": gewinner["registrierung_id"],
        }
        if e is None:
            raw_kandidaten.append({
                **basis,
                "holdout_oeffnungen": 0,
                "holdout": None,
                "kosten_stress": [],
            })
        else:
            raw_kandidaten.append({
                **basis,
                "holdout_oeffnungen": 1,
                "holdout": {
                    "bestanden": e["richter_gate_bestanden"],
                    "gruende": list(e["richter_gruende"]),
                    "kennzahlen": dict(e["kennzahlen"]),
                    "von": e["zeitraum"]["von"],
                    "bis": e["zeitraum"]["bis"],
                    "kaufen_halten_pct": e["kaufen_halten_pct"],
                },
                "kosten_stress": [
                    {
                        "faktor": s["faktor"],
                        "holdout": {
                            "trades": s["holdout"]["trades"],
                            "netto": s["holdout"]["netto"],
                            "gebuehren": s["holdout"]["gebuehren"],
                        },
                    }
                    for s in e["kosten_stress"]
                ],
            })
    raw_bericht = {
        "schema": SCHEMA_ROH,
        "stand": zeit,
        "status": "rohdaten_holdout_of_erhoben",
        "paper": dict(auswahl["paper"]),
        "lauf_id": lauf_id,
        "verlauf": verlauf,
        "bindung": {
            "auswahl": {
                "pfad": _rel(ziel_auswahl, root), "sha256": auswahl_sha_ist,
            },
            "entwicklung": {"pfad": DEV_REL, "sha256": ctx["dev_sha"]},
        },
        "oeffnung": {
            "verbrauchte_oeffnungswellen": 1,
            "protokollzeilen": len(zugriffe),
            "je_kandidat": 1,
            "budget_je_kandidat": 1,
        },
        "zusammenfassung": {
            "entwicklungsgewinner": len(raw_kandidaten),
            "holdout_oeffnungen": sum(k["holdout_oeffnungen"] for k in raw_kandidaten),
            "geoeffnet": sum(1 for k in raw_kandidaten if k["holdout_oeffnungen"] == 1),
            "nicht_geoeffnet": sum(1 for k in raw_kandidaten if k["holdout_oeffnungen"] == 0),
        },
        "kandidaten": raw_kandidaten,
    }
    raw_pfad = root / RAW_JSON_REL
    _schreibe_json(raw_pfad, raw_bericht)
    raw_sha = _sha256(raw_pfad)

    holdout_bindung = {
        "entwicklung": {"pfad": DEV_REL, "sha256": ctx["dev_sha"]},
        "rohdaten": {"pfad": RAW_JSON_REL, "sha256": raw_sha},
    }
    holdout_ergebnis = erzeuge_holdout_bericht(
        ctx["dev"], raw_bericht, stand=zeit, bindung=holdout_bindung,
    )
    ergebnis_pfad = root / ERGEBNISSE_JSON_REL
    _schreibe_json(ergebnis_pfad, holdout_ergebnis)
    ergebnis_sha = _sha256(ergebnis_pfad)

    family_bericht = familien_auswerten(
        ctx["dev"], holdout_ergebnis, entwicklung_sha256=ctx["dev_sha"],
    )
    family_pfad = root / FAMILIE_JSON_REL
    family_md_pfad = root / FAMILIE_MD_REL
    _schreibe_json(family_pfad, family_bericht)
    family_md = [
        "# OF-1/OF-2: Familienbestaetigung nach der einmaligen Holdout-Oeffnung",
        "",
        f"Stand: {zeit} · read-only Auswertung; Schwellen unveraendert.",
        "",
        "| Familie | n | k | Symbole best. | Quote | Wilson-U. | Status | bestaetigt |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for fam in family_bericht.get("familien", []):
        quote = fam.get("bestehensquote")
        wilson = fam.get("wilson_untergrenze")
        family_md.append(
            f"| {fam['familie']} | {fam['n']} | {fam['k']} | "
            f"{fam['symbole_bestanden']} | "
            f"{_zahl(quote * 100 if quote is not None else None)} % | "
            f"{_zahl(wilson * 100 if wilson is not None else None)} % | "
            f"{fam['status']} | {str(fam['bestaetigt']).lower()} |"
        )
    family_md += [
        "",
        "Grundlage: gebundener Entwicklungsbericht, Holdout-Ergebnisbericht mit "
        "allen 165 Entwicklungsgewinnern (44 mit genau einer Oeffnung, 121 mit 0) "
        "und Rohdatenbericht der einmaligen Oeffnung.",
        "",
    ]
    _schreibe_text(family_md_pfad, "\n".join(family_md))
    family_sha = _sha256(family_pfad)
    _schreibe_sidecar(family_pfad, family_md_pfad)
    _schreibe_sidecar(raw_pfad, None)
    _schreibe_sidecar(ergebnis_pfad, None)

    familien = [
        _familien_aggregat(fam, kandidaten_ergebnisse, family_bericht)
        for fam in FAMILIEN
    ]
    bestanden = [k for k in kandidaten_ergebnisse if k["bestanden_gesamt"]]
    dev_trades = sum(
        int(k["entwicklung"]["walk_forward"].get("trades") or 0) for k in kandidaten_ergebnisse
    )
    dev_netto = sum(
        float(k["entwicklung"]["walk_forward"].get("netto") or 0.0)
        for k in kandidaten_ergebnisse
    )
    dev_geb = sum(
        float(k["entwicklung"]["walk_forward"].get("gebuehren") or 0.0)
        for k in kandidaten_ergebnisse
    )
    ho_trades = sum(int(k["kennzahlen"].get("trades") or 0) for k in kandidaten_ergebnisse)
    ho_netto = sum(float(k["kennzahlen"].get("netto") or 0.0) for k in kandidaten_ergebnisse)
    ho_geb = sum(float(k["kennzahlen"].get("gebuehren") or 0.0) for k in kandidaten_ergebnisse)
    gesamt = {
        "entwicklung": {
            "trades": dev_trades,
            "netto": round(dev_netto, 2),
            "gebuehren": round(dev_geb, 2),
            "erwartungswert_je_trade": round(dev_netto / dev_trades, 4) if dev_trades else None,
        },
        "holdout": {
            "trades": ho_trades,
            "netto": round(ho_netto, 2),
            "gebuehren": round(ho_geb, 2),
            "erwartungswert_je_trade": round(ho_netto / ho_trades, 4) if ho_trades else None,
            "trefferquote_pct_mittel": round(
                sum(float(k["kennzahlen"].get("trefferquote_pct") or 0.0)
                    for k in kandidaten_ergebnisse) / len(kandidaten_ergebnisse), 2
            ) if kandidaten_ergebnisse else None,
        },
        "vergleich": {
            "trades_delta": ho_trades - dev_trades,
            "netto_delta": round(ho_netto - dev_netto, 2),
            "gebuehren_delta": round(ho_geb - dev_geb, 2),
            "erwartungswert_je_trade_delta": (
                round(ho_netto / ho_trades - dev_netto / dev_trades, 4)
                if ho_trades and dev_trades else None
            ),
        },
    }
    schatten_status = Counter(k["schatten"]["status"] for k in kandidaten_ergebnisse)
    schatten_trades = sum(k["schatten"]["trades"] for k in kandidaten_ergebnisse)
    beispiel = next(
        (k["schatten"]["begruendung"] for k in kandidaten_ergebnisse if k["schatten"]["begruendung"]),
        "",
    )
    zusammenfassung = {
        "entwicklungsgewinner": int(ctx["dev"]["zusammenfassung"]["wfo_bestanden"]),
        "auswahl": len(kandidaten_ergebnisse),
        "symbole": len({k["symbol"] for k in kandidaten_ergebnisse}),
        "auswahl_je_familie": {
            fam: sum(1 for k in kandidaten_ergebnisse if k["familie"] == fam)
            for fam in FAMILIEN
        },
        "holdout_oeffnungen": sum(k["holdout_oeffnungen"] for k in kandidaten_ergebnisse),
        "richter_gates_bestanden": sum(1 for k in kandidaten_ergebnisse if k["richter_gate_bestanden"]),
        "kostenbedingung_2x4x8_erfuellt": sum(
            1 for k in kandidaten_ergebnisse if k["kosten_2x4x8_erfuellt"]
        ),
        "bestanden_gesamt": len(bestanden),
        "nicht_bestanden": len(kandidaten_ergebnisse) - len(bestanden),
        "bestanden_liste": [
            {
                "symbol": k["symbol"], "familie": k["familie"],
                "variante": k["variante"], "strategie": k["strategie"],
                "parameter": k["parameter"],
            }
            for k in bestanden
        ],
        "gesamt": gesamt,
        "familienbestaetigung": {
            "zusammenfassung": family_bericht.get("zusammenfassung"),
            "familien": [
                {
                    "familie": fam["familie"],
                    "n": fam["n"], "k": fam["k"],
                    "symbole_bestanden": fam["symbole_bestanden"],
                    "bestehensquote": fam["bestehensquote"],
                    "wilson_untergrenze": fam["wilson_untergrenze"],
                    "bedingungen": fam["bedingungen"],
                    "bestaetigt": fam["bestaetigt"],
                    "status": fam["status"],
                }
                for fam in family_bericht.get("familien", [])
            ],
        },
        "schattenbuch": {
            "gestartet": True,
            "eingefroren": len(kandidaten_ergebnisse),
            "je_familie": {
                fam: sum(1 for k in kandidaten_ergebnisse if k["familie"] == fam)
                for fam in FAMILIEN
            },
            "bewertet": len(kandidaten_ergebnisse),
            "status_counts": dict(schatten_status),
            "trades": schatten_trades,
            "begruendung_beispiel": beispiel,
            "regeln": schatten_regeln(),
            "nur_beobachtung": True,
        },
    }
    folgerung = _folgerung(kandidaten_ergebnisse, familien, gesamt)
    oefficients = {
        "verbrauchte_oeffnungswellen": 1,
        "verbrauchte_oeffnungen": 1,
        "protokollzeilen": len(zugriffe),
        "je_kandidat": 1,
        "budget_je_kandidat": 1,
        "rest_budget_je_kandidat": 0,
        "protokoll_oeffnungen_gesamt": sum(int(k["holdout_oeffnungen"]) for k in kandidaten_ergebnisse),
        "weitere_oeffnungen_gesperrt": True,
        "seite_b_geoeffnet": False,
        "alter_8_symbol_holdout_beruehrt": False,
    }
    opening = {
        "schema": SCHEMA_OEFFNUNG,
        "stand": zeit,
        "status": "holdout_einmalig_geoeffnet",
        "paper": dict(auswahl["paper"]),
        "lauf_id": lauf_id,
        "verlauf": verlauf,
        "auswahlregel": AUSWAHLREGEL,
        "oeffnung": oefficients,
        "sperren": {
            "order_freigabe": False,
            "paper_only": True,
            "keine_order": True,
            "kein_broker": True,
            "seite_b_geoeffnet": False,
            "alter_8_symbol_holdout_beruehrt": False,
            "holdout_budget_je_kandidat": 1,
            "holdout_oeffnungen_je_kandidat": 1,
            "rest_budget_je_kandidat": 0,
            "weitere_holdout_oeffnungen_gesperrt": True,
            "keine_neuen_kandidaten": True,
            "kein_nachziehen": True,
            "regeln_unveraendert": True,
            "parameter_unveraendert": True,
            "gates_hash": ctx["gates_hash"],
            "schattenbuch_nur_beobachtung": True,
        },
        "familienverhaeltnis": auswahl["familienverhaeltnis"],
        "zusammenfassung": zusammenfassung,
        "schattenbuch": zusammenfassung["schattenbuch"],
        "familien": familien,
        "kandidaten": kandidaten_ergebnisse,
        "bindungen": {
            "auswahl": {"pfad": _rel(ziel_auswahl, root), "sha256": auswahl_sha_ist},
            "entwicklung": {"pfad": DEV_REL, "sha256": ctx["dev_sha"]},
            "a_fenster_manifest": {"pfad": MANIFEST_REL, "sha256": ctx["manifest_sha"]},
            "praeregistrierung_of1": {"pfad": PREREG_OF1_REL, "sha256": PREREG_OF1_SHA},
            "praeregistrierung_of2": {"pfad": PREREG_OF2_REL, "sha256": PREREG_OF2_SHA},
            "config": {"pfad": CONFIG_REL, "sha256": CONFIG_SHA},
            "rohdaten": {"pfad": RAW_JSON_REL, "sha256": raw_sha},
            "holdout_ergebnisse": {"pfad": ERGEBNISSE_JSON_REL, "sha256": ergebnis_sha},
            "familienbestaetigung": {"pfad": FAMILIE_JSON_REL, "sha256": family_sha},
            "gates_hash": ctx["gates_hash"],
            "protokoll_lauf": lauf_id,
            "datenbank": {"pfad": ctx["db_rel"], "modus": "schreibend fuer Protokoll/Validierung/Schattenbuch"},
            "schatten_regeln": schatten_regeln(),
        },
        "folgerung": folgerung,
    }
    _schreibe_json(root / OEFFNUNG_JSON_REL, opening)
    _schreibe_text(root / OEFFNUNG_MD_REL, _render_oeffnung_markdown(opening) + "\n")
    _schreibe_sidecar(root / OEFFNUNG_JSON_REL, root / OEFFNUNG_MD_REL)
    return opening


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Vorpruefung und einmalige Holdout-Oeffnung OF-1/OF-2 (44 Kandidaten).",
    )
    modus = parser.add_mutually_exclusive_group(required=True)
    modus.add_argument("--vorpruefung", action="store_true", help="read-only Vorpruefung und Auswahlartefakt")
    modus.add_argument("--oeffnen", action="store_true", help="genau einmalige Holdout-Oeffnung")
    parser.add_argument(
        "--fortsetzen", action="store_true",
        help="nur unterbrochene Oeffnungswelle fortsetzen; bereits geoeffnete Kandidaten nicht erneut oeffnen",
    )
    parser.add_argument("--grund", default="", help="Grund der Fortsetzung fuer den Bericht")
    args = parser.parse_args(argv)
    if args.fortsetzen and not args.oeffnen:
        parser.error("--fortsetzen ist nur zusammen mit --oeffnen zulaessig")
    if args.vorpruefung:
        bericht = vorpruefung(ROOT)
        z = bericht["zaehlungen"]
        print(
            f"Vorpruefung OK: {z['auswahl']} Kandidaten "
            f"(OF-1 {z['auswahl_je_familie']['OF-1']}, OF-2 {z['auswahl_je_familie']['OF-2']}), "
            f"{z['symbole']} Symbole; {z['entwicklungsgewinner']} Entwicklungsgewinner, "
            f"{z['ausgeschlossen']} ausgeschlossen."
        )
        for k in bericht["kandidaten"]:
            parameter = ", ".join(f"{key}={value}" for key, value in sorted(k["parameter"].items()))
            print(
                f"{k['symbol']} | {k['familie']} | {k['strategie']} | {k['variante']} | "
                f"{parameter} | Kostenbedingung 2x/4x/8x erfuellt | Reg.-ID {k['registrierung_id']}"
            )
        print(f"Auswahlartefakt: {ROOT / AUSWAHL_JSON_REL}")
        return 0
    bericht = oeffne_holdout(
        ROOT, fortsetzen=bool(args.fortsetzen), fortsetzen_grund=str(args.grund),
    )
    z = bericht["zusammenfassung"]
    print(
        f"Holdout einmal geoeffnet: {z['auswahl']} Kandidaten, "
        f"{z['bestanden_gesamt']} bestanden, {z['nicht_bestanden']} nicht bestanden; "
        f"Protokollzeilen {bericht['oeffnung']['protokollzeilen']}; "
        f"Oeffnungswellen verbraucht {bericht['oeffnung']['verbrauchte_oeffnungswellen']}."
    )
    print(f"Bericht: {ROOT / OEFFNUNG_JSON_REL} und {ROOT / OEFFNUNG_MD_REL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
