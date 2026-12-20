#!/usr/bin/env python3
"""Zentrale Datenversionskonfiguration und gebundener Loader für Stufe 1.

Die alte ``config.toml`` bleibt unverändert. Diese getrennte Konfiguration
(``config/stufe1-utc.toml``) wählt die neue UTC-Datenversion
``daten/stufe1/prepared/h1-utc`` samt Manifest, Kandidatenliste und neuem
Qualitätsbericht. Der Loader prüft vor jedem Lesen:

- Manifest-Hash gegen die Konfiguration, Manifest-Schema, Abnahmestatus,
  Kandidatenbindung und O-pre-Sperre,
- den neuen UTC-Qualitätsbericht gegen Manifest- und Kandidatenbindung,
- Symbolzugehörigkeit zur Seite A (unbekannte Symbole werden vor jedem
  Dateizugriff abgelehnt; Seite B wird nie gelesen),
- Datei-SHA-256, Nicht-``ts``-Hash, Zeilenzahl, UTC-Format, UTC-Grenzen,
  Segmente, Holdout-Anzahl und ``session_break`` je Datei.

O-pre bleibt ``UNVERIFIED`` und ``gesperrt_bis_freigabe``. Der Loader erlaubt
ohne Freigabe nur die indexbasierte OHLCV-Nutzung (``utc_sensitiv=False``);
UTC-empfindliche Aufrufe brechen ab. Alte Pfade ohne Manifest fallen für
Altbestand und bestehende Tests auf das bisherige Verhalten zurück.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

WURZEL = Path(__file__).resolve().parents[1]
STANDARD_PROFIL = WURZEL / "config/stufe1-utc.toml"
PROFIL_ENV = "ORAKEL_STUFE1_DATENVERSION_PROFIL"
STANDARD_UTC_DATEN = "daten/stufe1/prepared/h1-utc"
SCHEMA_PROFIL = "stufe1-datenversion.v1"
MANIFEST_NAME = "umrechnungsmanifest-A.json"
MANIFEST_SCHEMA = "stufe1-umrechnungsmanifest.v1"
QUALITAET_SCHEMA = "stufe1-qualitaet-utc.v1"
KANDIDATEN_SCHEMA = "stufe1-kandidaten.v1"
TS_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
TS_MUSTER = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ALTER_MUSTER = re.compile(r"Jüngste Kerze\s+([0-9]+(?:\.[0-9]+)?)\s+h alt")
SPALTEN = (
    "ts", "open", "high", "low", "close", "tick_volume", "real_volume",
    "spread", "session_break",
)
RUHESPALTEN = SPALTEN[1:]
SEGMENTE = ("O-pre", "O-post", "N")
SEGMENT_GRENZEN = ("2014-11-24", "2024-09-03")
HOLDOUT_GRENZE = pd.Timestamp("2024-01-01T00:00:00")
O_PRE_SPERRE = "gesperrt_bis_freigabe"
O_PRE_STATUS = "UNVERIFIED"
TESTS_PFLICHT = tuple(f"T{i:02d}" for i in range(1, 11))

_CACHE: dict[tuple[Any, ...], "Datenversion"] = {}


def _lies_text(pfad: Path) -> str:
    try:
        return pfad.read_text(encoding="utf-8")
    except OSError as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar ({fehler})") from fehler


def _lies_json(pfad: Path) -> dict[str, Any]:
    try:
        roh = json.loads(_lies_text(pfad))
    except ValueError as fehler:
        raise SystemExit(f"{pfad}: kein gültiges JSON ({fehler})") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    return roh


def datei_hash(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as datei:
        for block in iter(lambda: datei.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _kandidaten_hash(kandidaten: list[dict[str, Any]]) -> str:
    text = json.dumps(
        kandidaten, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return text_hash(text)


def _aggregat_hash(eintraege: list[dict[str, Any]], feld: str) -> str:
    h = hashlib.sha256()
    for eintrag in sorted(eintraege, key=lambda e: str(e["symbol"])):
        h.update(f"{eintrag['symbol']}\t{eintrag[feld]}\n".encode("utf-8"))
    return h.hexdigest()


def _rest_hash(df: pd.DataFrame) -> str:
    text = df[list(RUHESPALTEN)].to_csv(index=False, header=False, lineterminator="\n")
    return text_hash(text)


def _ist_hash(wert: Any) -> bool:
    return isinstance(wert, str) and bool(HEX64.fullmatch(wert))


def _ist_ganzzahl(wert: Any) -> bool:
    return isinstance(wert, int) and not isinstance(wert, bool)


def _anzeige_pfad(pfad: Path) -> str:
    try:
        return pfad.resolve().relative_to(WURZEL).as_posix()
    except ValueError:
        return str(pfad)


def profil_pfad() -> Path:
    """Pfad der getrennten Datenversionskonfiguration (ENV überschreibt)."""
    env = os.environ.get(PROFIL_ENV)
    if env:
        return Path(env).expanduser().resolve()
    return STANDARD_PROFIL.resolve()


def _pfad_wert(wert: Any, feld: str, *, basis: Path = WURZEL) -> Path:
    if not isinstance(wert, str) or not wert.strip():
        raise SystemExit(f"Datenversionsprofil: Feld {feld} fehlt oder ist leer")
    pfad = Path(wert).expanduser()
    if not pfad.is_absolute():
        pfad = basis / pfad
    return pfad.resolve()


def _profil_roh(pfad: Path) -> dict[str, Any]:
    try:
        roh = tomllib.loads(_lies_text(pfad))
    except tomllib.TOMLDecodeError as fehler:
        raise SystemExit(f"{pfad}: kein gültiges TOML ({fehler})") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet eine TOML-Tabelle")
    if roh.get("schema") != SCHEMA_PROFIL:
        raise SystemExit(f"{pfad}: unerwartetes Schema {roh.get('schema')!r}")
    if roh.get("version") != "utc":
        raise SystemExit(f"{pfad}: Datenversion ist nicht 'utc'")
    if roh.get("zeitzone") != "Europe/Athens":
        raise SystemExit(f"{pfad}: Zeitzone ist nicht Europe/Athens")
    if roh.get("o_pre_utc_sensitiv") != O_PRE_SPERRE:
        raise SystemExit(f"{pfad}: O-pre-Sperre ist nicht {O_PRE_SPERRE}")
    if not _ist_hash(roh.get("manifest_sha256")):
        raise SystemExit(f"{pfad}: manifest_sha256 fehlt oder ist kein SHA-256")
    if not _ist_hash(roh.get("kandidaten_sha256")):
        raise SystemExit(f"{pfad}: kandidaten_sha256 fehlt oder ist kein SHA-256")
    if not _ist_hash(roh.get("qualitaet_sha256")):
        raise SystemExit(f"{pfad}: qualitaet_sha256 fehlt oder ist kein SHA-256")
    if not isinstance(roh.get("klasse"), str) or not roh["klasse"].strip():
        raise SystemExit(f"{pfad}: Feld klasse fehlt")
    return roh


def lade_profil(pfad: Path | None = None) -> dict[str, Any]:
    """Liest und prüft das getrennte Datenversionsprofil."""
    quelle = (pfad or profil_pfad()).expanduser().resolve()
    roh = _profil_roh(quelle)
    return {
        "pfad": quelle,
        "version": "utc",
        "klasse": str(roh["klasse"]),
        "daten_ordner": _pfad_wert(roh.get("daten_ordner"), "daten_ordner"),
        "manifest_pfad": _pfad_wert(roh.get("manifest"), "manifest"),
        "manifest_sha256": str(roh["manifest_sha256"]),
        "kandidaten_pfad": _pfad_wert(roh.get("kandidaten"), "kandidaten"),
        "kandidaten_sha256": str(roh["kandidaten_sha256"]),
        "qualitaet_pfad": _pfad_wert(roh.get("qualitaet"), "qualitaet"),
        "qualitaet_sha256": str(roh["qualitaet_sha256"]),
        "zeitzone": str(roh["zeitzone"]),
        "o_pre_utc_sensitiv": str(roh["o_pre_utc_sensitiv"]),
    }


def standard_daten_ordner_text() -> str:
    """Datenordner aus dem Profil für CLI-Standardwerte (ohne Manifestprüfung)."""
    try:
        roh = _profil_roh(profil_pfad())
        wert = roh.get("daten_ordner")
        if isinstance(wert, str) and wert.strip():
            return wert
    except SystemExit:
        pass
    return STANDARD_UTC_DATEN


@dataclass
class Datenversion:
    """Geprüfte, gebundene UTC-Datenversion für Seite A."""

    name: str
    profil_pfad: Path
    daten_ordner: Path
    klasse: str
    manifest_pfad: Path
    manifest_sha256: str
    manifest: dict[str, Any] = field(repr=False)
    kandidaten_pfad: Path
    kandidaten_sha256: str
    kandidaten_datei_sha256: str
    qualitaet_pfad: Path
    qualitaet_sha256: str
    zeitzone: str
    o_pre_status: str
    o_pre_utc_sensitiv: str
    eintraege: dict[str, dict[str, Any]] = field(repr=False)
    symbole: tuple[str, ...] = ()

    @property
    def ziel_sha256_gesamt(self) -> str:
        return str(self.manifest["ziel"]["sha256_gesamt"])

    @property
    def quelle_sha256_gesamt(self) -> str:
        return str(self.manifest["quelle"]["sha256_gesamt"])

    def eintrag(self, symbol: str) -> dict[str, Any]:
        eintrag = self.eintraege.get(symbol)
        if eintrag is None:
            raise SystemExit(
                f"Symbol {symbol!r} ist nicht in der gebundenen Seite A der "
                f"UTC-Datenversion; Seite B wird nicht gelesen"
            )
        return eintrag

    def pfad(self, symbol: str) -> Path:
        eintrag = self.eintrag(symbol)
        erwartet = (self.daten_ordner / self.klasse / f"{symbol}.csv.gz").resolve()
        relativ = str(eintrag.get("datei", "")).replace("\\", "/")
        if relativ != f"{self.klasse}/{symbol}.csv.gz":
            raise SystemExit(
                f"Manifesteintrag {symbol}: unerwarteter Dateipfad {relativ!r}"
            )
        if erwartet.parent.parent != self.daten_ordner.resolve():
            raise SystemExit(f"Dateipfad verlässt den Datenordner: {erwartet}")
        return erwartet


def _pruefe_manifest(
    manifest: Any, manifest_pfad: Path, klasse: str,
) -> None:
    if not isinstance(manifest, dict):
        raise SystemExit(f"{manifest_pfad}: erwartet ein JSON-Objekt")
    if manifest.get("schema") != MANIFEST_SCHEMA:
        raise SystemExit(f"{manifest_pfad}: unerwartetes Manifest-Schema")
    status = manifest.get("status")
    if not isinstance(status, dict):
        raise SystemExit(f"{manifest_pfad}: status fehlt")
    if status.get("altbestand_vor_2014_unverified") is not True:
        raise SystemExit(f"{manifest_pfad}: O-pre ist nicht als UNVERIFIED markiert")
    if status.get("altbestand_vor_2014_status") != O_PRE_STATUS:
        raise SystemExit(f"{manifest_pfad}: O-pre-Status ist nicht UNVERIFIED")
    if status.get("nutzung_utc_sensitiv_o_pre") != O_PRE_SPERRE:
        raise SystemExit(f"{manifest_pfad}: O-pre-Sperre weicht ab")
    if status.get("new_grid_verified") is not True:
        raise SystemExit(f"{manifest_pfad}: neues Raster ist nicht bestätigt")

    tests = manifest.get("tests")
    if not isinstance(tests, dict) or tests.get("status") != "bestanden":
        raise SystemExit(f"{manifest_pfad}: Abnahme ist nicht bestanden")
    test_liste = tests.get("tests")
    if not isinstance(test_liste, list):
        raise SystemExit(f"{manifest_pfad}: Testliste fehlt")
    test_status = {
        eintrag.get("id"): eintrag.get("status")
        for eintrag in test_liste if isinstance(eintrag, dict)
    }
    for test_id in TESTS_PFLICHT:
        if test_status.get(test_id) != "bestanden":
            raise SystemExit(f"{manifest_pfad}: Test {test_id} ist nicht bestanden")

    regel = manifest.get("regel")
    if not isinstance(regel, dict) or regel.get("zeitzone") != "Europe/Athens":
        raise SystemExit(f"{manifest_pfad}: Regelzone ist nicht Europe/Athens")
    offsets = regel.get("offsets_stunden")
    if not isinstance(offsets, dict) or offsets.get("EET") != 2 or offsets.get("EEST") != 3:
        raise SystemExit(f"{manifest_pfad}: Offsetregel EET/EEST fehlt")

    segmente = manifest.get("segmente")
    if not isinstance(segmente, list):
        raise SystemExit(f"{manifest_pfad}: Segmente fehlen")
    o_pre = next(
        (s for s in segmente if isinstance(s, dict) and s.get("id") == "O-pre"),
        None,
    )
    if o_pre is None:
        raise SystemExit(f"{manifest_pfad}: Segment O-pre fehlt")
    if o_pre.get("status") != O_PRE_STATUS:
        raise SystemExit(f"{manifest_pfad}: Segment O-pre ist nicht UNVERIFIED")
    if o_pre.get("nutzung_utc_sensitiv") != O_PRE_SPERRE:
        raise SystemExit(f"{manifest_pfad}: Segment O-pre ist nicht gesperrt")

    dateien = manifest.get("dateien")
    if not isinstance(dateien, list) or not dateien:
        raise SystemExit(f"{manifest_pfad}: Dateiliste fehlt oder ist leer")
    symbole: list[str] = []
    gesehen: dict[str, dict[str, Any]] = {}
    for nummer, eintrag in enumerate(dateien, start=1):
        if not isinstance(eintrag, dict):
            raise SystemExit(f"{manifest_pfad}: Eintrag {nummer} ist kein Objekt")
        symbol = eintrag.get("symbol")
        if not isinstance(symbol, str) or not symbol.strip():
            raise SystemExit(f"{manifest_pfad}: Eintrag {nummer} ohne Symbol")
        if symbol in gesehen:
            raise SystemExit(f"{manifest_pfad}: doppeltes Symbol {symbol!r}")
        gesehen[symbol] = eintrag
        symbole.append(symbol)
        if eintrag.get("klasse") != klasse:
            raise SystemExit(f"{manifest_pfad}: {symbol}: falsche Klasse")
        datei = eintrag.get("datei")
        if not isinstance(datei, str) or datei.replace("\\", "/") != (
            f"{klasse}/{symbol}.csv.gz"
        ):
            raise SystemExit(f"{manifest_pfad}: {symbol}: unerwarteter Dateipfad")
        for feld in ("quelle_sha256", "ziel_sha256", "nicht_ts_sha256"):
            if not _ist_hash(eintrag.get(feld)):
                raise SystemExit(f"{manifest_pfad}: {symbol}: {feld} ungültig")
        if eintrag.get("quelle_sha256") == eintrag.get("ziel_sha256"):
            raise SystemExit(
                f"{manifest_pfad}: {symbol}: Ziel- und Quell-Hash sind gleich"
            )
        zeilen = eintrag.get("zeilen")
        if not _ist_ganzzahl(zeilen) or zeilen <= 0:
            raise SystemExit(f"{manifest_pfad}: {symbol}: Zeilenzahl ungültig")
        eet, eest = eintrag.get("eet_zeilen"), eintrag.get("eest_zeilen")
        if not (_ist_ganzzahl(eet) and _ist_ganzzahl(eest)
                and eet >= 0 and eest >= 0 and eet + eest == zeilen):
            raise SystemExit(f"{manifest_pfad}: {symbol}: Offsetzähler ungültig")
        seg = eintrag.get("segmente")
        if not isinstance(seg, dict) or set(seg) != set(SEGMENTE):
            raise SystemExit(f"{manifest_pfad}: {symbol}: Segmente ungültig")
        if any(not _ist_ganzzahl(seg[k]) or seg[k] < 0 for k in SEGMENTE):
            raise SystemExit(f"{manifest_pfad}: {symbol}: Segmentzähler ungültig")
        if sum(seg.values()) != zeilen:
            raise SystemExit(f"{manifest_pfad}: {symbol}: Segmentsumme weicht ab")
        for feld in ("session_break_1", "dev_n"):
            wert = eintrag.get(feld)
            if not _ist_ganzzahl(wert) or not 0 <= wert <= zeilen:
                raise SystemExit(f"{manifest_pfad}: {symbol}: {feld} ungültig")
        for feld in ("von_label", "bis_label", "von_utc", "bis_utc"):
            if not isinstance(eintrag.get(feld), str) or not TS_MUSTER.fullmatch(
                eintrag[feld]
            ):
                raise SystemExit(f"{manifest_pfad}: {symbol}: {feld} ungültig")

    ziel = manifest.get("ziel")
    if not isinstance(ziel, dict):
        raise SystemExit(f"{manifest_pfad}: ziel fehlt")
    if not isinstance(ziel.get("pfad"), str) or not ziel["pfad"].strip():
        raise SystemExit(f"{manifest_pfad}: ziel.pfad fehlt")
    if ziel.get("klasse") != klasse:
        raise SystemExit(f"{manifest_pfad}: ziel.klasse weicht ab")
    if ziel.get("dateien") != len(dateien):
        raise SystemExit(f"{manifest_pfad}: ziel.dateien weicht ab")
    gesamt_zeilen = sum(int(e["zeilen"]) for e in dateien)
    if ziel.get("zeilen") != gesamt_zeilen:
        raise SystemExit(f"{manifest_pfad}: ziel.zeilen weicht ab")
    for feld in ("sha256_gesamt", "nicht_ts_sha256_gesamt"):
        if not _ist_hash(ziel.get(feld)):
            raise SystemExit(f"{manifest_pfad}: ziel.{feld} ungültig")
    if _aggregat_hash(dateien, "ziel_sha256") != ziel.get("sha256_gesamt"):
        raise SystemExit(f"{manifest_pfad}: ziel.sha256_gesamt widerspricht den Dateien")
    if _aggregat_hash(dateien, "nicht_ts_sha256") != ziel.get("nicht_ts_sha256_gesamt"):
        raise SystemExit(
            f"{manifest_pfad}: ziel.nicht_ts_sha256_gesamt widerspricht den Dateien"
        )

    quelle = manifest.get("quelle")
    if not isinstance(quelle, dict):
        raise SystemExit(f"{manifest_pfad}: quelle fehlt")
    if not _ist_hash(quelle.get("sha256_gesamt")) or not _ist_hash(
        quelle.get("symbole_sha256")
    ):
        raise SystemExit(f"{manifest_pfad}: quelle-Hashes ungültig")
    if quelle.get("dateien") != len(dateien):
        raise SystemExit(f"{manifest_pfad}: quelle.dateien weicht ab")
    if quelle.get("zeilen") != gesamt_zeilen:
        raise SystemExit(f"{manifest_pfad}: quelle.zeilen weicht ab")
    if _aggregat_hash(dateien, "quelle_sha256") != quelle.get("sha256_gesamt"):
        raise SystemExit(
            f"{manifest_pfad}: quelle.sha256_gesamt widerspricht den Dateien"
        )
    if not isinstance(quelle.get("kandidaten"), str) or not quelle["kandidaten"].strip():
        raise SystemExit(f"{manifest_pfad}: quelle.kandidaten fehlt")

    summen = manifest.get("summen")
    if not isinstance(summen, dict):
        raise SystemExit(f"{manifest_pfad}: summen fehlen")
    erwartete_summen = {
        "dateien": len(dateien),
        "zeilen": gesamt_zeilen,
        "eet_zeilen": sum(int(e["eet_zeilen"]) for e in dateien),
        "eest_zeilen": sum(int(e["eest_zeilen"]) for e in dateien),
        "session_break_1_zeilen": sum(int(e["session_break_1"]) for e in dateien),
        "dev_n": sum(int(e["dev_n"]) for e in dateien),
    }
    for feld, soll in erwartete_summen.items():
        if summen.get(feld) != soll:
            raise SystemExit(f"{manifest_pfad}: summen.{feld} weicht ab")
    if isinstance(summen.get("segmente"), dict):
        segment_summen = {
            "neu": sum(int(e["segmente"]["N"]) for e in dateien),
            "alt_post_2014": sum(int(e["segmente"]["O-post"]) for e in dateien),
            "alt_pre_2014": sum(int(e["segmente"]["O-pre"]) for e in dateien),
            "alt_pre_2014_dateien": sum(
                1 for e in dateien if int(e["segmente"]["O-pre"]) > 0
            ),
        }
        segment_summen["altbestand"] = (
            segment_summen["alt_post_2014"] + segment_summen["alt_pre_2014"]
        )
        for schluessel, soll in segment_summen.items():
            if schluessel in summen["segmente"] and summen["segmente"][schluessel] != soll:
                raise SystemExit(
                    f"{manifest_pfad}: summen.segmente.{schluessel} weicht ab"
                )


def lade_kandidaten(pfad: Path) -> dict[str, Any]:
    """Lädt die gebundene Seite-A-Symbolliste samt Hashes."""
    if not pfad.is_file():
        raise SystemExit(f"Kandidatenliste nicht gefunden: {pfad}")
    roh = _lies_json(pfad)
    if roh.get("schema") != KANDIDATEN_SCHEMA:
        raise SystemExit(f"{pfad}: unerwartetes Kandidaten-Schema")
    if roh.get("phase") != "universum":
        raise SystemExit(f"{pfad}: Phase ist nicht 'universum'")
    kandidaten = roh.get("kandidaten")
    if not isinstance(kandidaten, list) or not kandidaten:
        raise SystemExit(f"{pfad}: Kandidatenliste fehlt oder ist leer")
    symbole: list[str] = []
    for nummer, eintrag in enumerate(kandidaten, start=1):
        name = eintrag.get("symbol") if isinstance(eintrag, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise SystemExit(f"{pfad}: Kandidat {nummer} ohne Symbol")
        symbole.append(name)
    if len(set(symbole)) != len(symbole):
        raise SystemExit(f"{pfad}: doppelte Symbole in der Kandidatenliste")
    if roh.get("kandidaten_sha256") != _kandidaten_hash(kandidaten):
        raise SystemExit(f"{pfad}: kandidaten_sha256 passt nicht zur Kandidatenliste")
    return {
        "symbole": symbole,
        "kandidaten_sha256": str(roh["kandidaten_sha256"]),
        "datei_sha256": datei_hash(pfad),
    }


def _stat_sig(pfad: Path) -> tuple[int, int] | None:
    try:
        stat = pfad.stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size)


def lade_datenversion(
    pfad: Path | None = None,
    *,
    daten_ordner: Path | str | None = None,
    manifest_pfad: Path | str | None = None,
    kandidaten_pfad: Path | str | None = None,
    qualitaet_pfad: Path | str | None = None,
    pruefe_qualitaet: bool = True,
) -> Datenversion:
    """Lädt und prüft die getrennte UTC-Datenversion.

    Standard ist ``config/stufe1-utc.toml`` (oder ``ORAKEL_STUFE1_DATENVERSION_PROFIL``).
    Abweichende Pfade sind nur für Tests und Werkzeuge gedacht; Manifest-Hash,
    Schema, Status, Kandidatenbindung und O-pre-Sperre bleiben verpflichtend.
    """
    profil_pf = (pfad or profil_pfad()).expanduser().resolve()
    profil = lade_profil(profil_pf)
    daten = Path(daten_ordner).expanduser() if daten_ordner is not None else profil["daten_ordner"]
    if not daten.is_absolute():
        daten = (Path.cwd() / daten).resolve()
    else:
        daten = daten.resolve()
    manifold = (
        Path(manifest_pfad).expanduser() if manifest_pfad is not None
        else (daten / MANIFEST_NAME if daten_ordner is not None else profil["manifest_pfad"])
    )
    if not manifold.is_absolute():
        manifold = (Path.cwd() / manifold).resolve()
    else:
        manifold = manifold.resolve()
    kandidaten = (
        Path(kandidaten_pfad).expanduser() if kandidaten_pfad is not None
        else profil["kandidaten_pfad"]
    )
    if not kandidaten.is_absolute():
        kandidaten = (Path.cwd() / kandidaten).resolve()
    else:
        kandidaten = kandidaten.resolve()
    qualitaet = (
        Path(qualitaet_pfad).expanduser() if qualitaet_pfad is not None
        else profil["qualitaet_pfad"]
    )
    if not qualitaet.is_absolute():
        qualitaet = (Path.cwd() / qualitaet).resolve()
    else:
        qualitaet = qualitaet.resolve()

    schluessel = (
        str(profil_pf), str(daten), str(manifold), str(kandidaten), str(qualitaet),
        bool(pruefe_qualitaet), _stat_sig(profil_pf), _stat_sig(manifold),
        _stat_sig(kandidaten), _stat_sig(qualitaet),
    )
    if schluessel in _CACHE:
        return _CACHE[schluessel]

    if not daten.is_dir():
        raise SystemExit(f"Datenordner der UTC-Version nicht gefunden: {daten}")
    if not (daten / profil["klasse"]).is_dir():
        raise SystemExit(f"Klassenordner nicht gefunden: {daten / profil['klasse']}")
    if not manifold.is_file():
        raise SystemExit(f"Umrechnungsmanifest nicht gefunden: {manifold}")
    manifest_sha = datei_hash(manifold)
    if manifest_sha != profil["manifest_sha256"]:
        raise SystemExit(
            f"Manifest-SHA-256 passt nicht zum Datenversionsprofil: "
            f"{manifest_sha} statt {profil['manifest_sha256']}"
        )
    manifest = _lies_json(manifold)
    _pruefe_manifest(manifest, manifold, profil["klasse"])
    ziel_pfad = Path(str(manifest["ziel"]["pfad"]).replace("\\", "/"))
    if not ziel_pfad.is_absolute():
        ziel_pfad = WURZEL / ziel_pfad
    if ziel_pfad.resolve() != daten:
        raise SystemExit(
            f"Datenordner {daten} passt nicht zu ziel.pfad im Manifest "
            f"({manifest['ziel']['pfad']})"
        )
    kandidaten_daten = lade_kandidaten(kandidaten)
    if kandidaten_daten["kandidaten_sha256"] != profil["kandidaten_sha256"]:
        raise SystemExit(
            "Kandidaten-SHA-256 passt nicht zum Datenversionsprofil: "
            f"{kandidaten_daten['kandidaten_sha256']} statt "
            f"{profil['kandidaten_sha256']}"
        )
    symbole = kandidaten_daten["symbole"]
    manifest_symbole = [str(e["symbol"]) for e in manifest["dateien"]]
    if len(manifest_symbole) != len(symbole) or set(manifest_symbole) != set(symbole):
        raise SystemExit(
            "Manifest-Symbole decken nicht die gebundene Seite-A-Kandidatenliste"
        )
    if manifest["quelle"]["symbole_sha256"] != text_hash("\n".join(symbole) + "\n"):
        raise SystemExit(
            "Manifest quelle.symbole_sha256 passt nicht zur Kandidatenliste"
        )
    eintraege = {
        str(e["symbol"]): e for e in manifest["dateien"]
    }
    version = Datenversion(
        name="utc",
        profil_pfad=profil_pf,
        daten_ordner=daten,
        klasse=profil["klasse"],
        manifest_pfad=manifold,
        manifest_sha256=manifest_sha,
        manifest=manifest,
        kandidaten_pfad=kandidaten,
        kandidaten_sha256=kandidaten_daten["kandidaten_sha256"],
        kandidaten_datei_sha256=kandidaten_daten["datei_sha256"],
        qualitaet_pfad=qualitaet,
        qualitaet_sha256=profil["qualitaet_sha256"],
        zeitzone=profil["zeitzone"],
        o_pre_status=O_PRE_STATUS,
        o_pre_utc_sensitiv=profil["o_pre_utc_sensitiv"],
        eintraege=eintraege,
        symbole=tuple(symbole),
    )
    if pruefe_qualitaet:
        pruefe_qualitaetsbericht(version)
    _CACHE[schluessel] = version
    return version


def aktualisiere_qualitaets_pin(profil_pfad: Path, report_sha: str) -> None:
    """Schreibt den SHA-256 des neuen Qualitätsberichts in das getrennte Profil."""
    if not _ist_hash(report_sha):
        raise SystemExit("Qualitätsbericht-SHA-256 ist ungültig")
    pfad = Path(profil_pfad).expanduser().resolve()
    text = _lies_text(pfad)
    neu, anzahl = re.subn(
        r"(?m)^qualitaet_sha256\s*=.*$", f'qualitaet_sha256 = "{report_sha}"', text,
    )
    if anzahl != 1:
        raise SystemExit(f"{pfad}: qualitaet_sha256 nicht eindeutig gefunden")
    tmp = pfad.with_name(pfad.name + ".tmp")
    tmp.write_text(neu, encoding="utf-8")
    tmp.replace(pfad)
    _CACHE.clear()


def _ts_anzeige(text: str) -> str:
    return str(text)[:19].replace("T", " ")


def stale_alter_werte(eintraege: list[dict[str, Any]]) -> list[float]:
    werte: list[float] = []
    for eintrag in eintraege:
        for warnung in eintrag.get("warnungen", []):
            if "Daten veraltet" in warnung:
                treffer = ALTER_MUSTER.search(warnung)
                if treffer:
                    werte.append(float(treffer.group(1)))
    return sorted(werte)


def erwartete_invarianten(version: Datenversion) -> dict[str, Any]:
    """Soll-Invarianten aus dem gebundenen Umrechnungsmanifest."""
    manifest = version.manifest
    kennzahlen_manifest = manifest.get("tests", {}).get("kennzahlen")
    k = kennzahlen_manifest if isinstance(kennzahlen_manifest, dict) else {}
    expected: dict[str, Any] = {
        "dateien": len(version.symbole),
        "zeilen": int(manifest["ziel"]["zeilen"]),
        "ziel_sha256_gesamt": version.ziel_sha256_gesamt,
        "nicht_ts_sha256_gesamt": str(
            manifest["ziel"]["nicht_ts_sha256_gesamt"]
        ),
        "dev_n": int(manifest["summen"]["dev_n"]),
    }
    for name, manifest_name in (
        ("qualitaet_ok", "qualitaet_ok"),
        ("qualitaet_fehler", "qualitaet_fehler"),
        ("lueckenwarnungen", "lueckenwarnungen_utc"),
        ("stale_zeilen", "stale_zeilen"),
        ("stale_alter_utc_stunden", "stale_alter_utc_stunden"),
    ):
        if manifest_name in k:
            expected[name] = k[manifest_name]
    return expected


def gemessene_invarianten(
    version: Datenversion, eintraege: list[dict[str, Any]],
) -> dict[str, Any]:
    """Misst Invarianten aus geprüften Kandidateneinträgen."""
    warnung_texte = [w for e in eintraege for w in e.get("warnungen", [])]
    bestanden = sum(1 for e in eintraege if e.get("ok"))
    stale_alter = stale_alter_werte(eintraege)
    return {
        "dateien": len(eintraege),
        "zeilen": sum(int(e["kerzen"]) for e in eintraege),
        "ziel_sha256_gesamt": _aggregat_hash(eintraege, "ziel_sha256"),
        "nicht_ts_sha256_gesamt": _aggregat_hash(eintraege, "nicht_ts_sha256"),
        "dev_n": sum(int(e["dev_n"]) for e in eintraege),
        "qualitaet_ok": bestanden,
        "qualitaet_fehler": len(eintraege) - bestanden,
        "lueckenwarnungen": sum(
            1 for text in warnung_texte if "Lücken im Zeitraster" in text
        ),
        "stale_zeilen": sum(
            1 for e in eintraege
            if any("Daten veraltet" in w for w in e.get("warnungen", []))
        ),
        "stale_alter_utc_stunden": (
            [min(stale_alter), max(stale_alter)] if stale_alter else []
        ),
    }


def vergleiche_invarianten(
    ist: Any, soll: Any, *, praefix: str = "Invariante",
    pruefe_extra: bool = True,
) -> list[str]:
    """Vergleicht Invarianten; nur die Altersliste bekommt Float-Toleranz."""
    abweichungen: list[str] = []
    if not isinstance(ist, dict) or not isinstance(soll, dict):
        return [f"{praefix}: Werte sind keine Objekte"]
    for feld, wert in soll.items():
        if feld not in ist:
            abweichungen.append(f"{praefix} {feld}: fehlt")
            continue
        ist_wert = ist[feld]
        if feld == "stale_alter_utc_stunden":
            ok = (
                isinstance(ist_wert, list) and isinstance(wert, list)
                and len(ist_wert) == len(wert)
                and all(
                    isinstance(a, (int, float)) and isinstance(b, (int, float))
                    and abs(float(a) - float(b)) < 1e-9
                    for a, b in zip(ist_wert, wert)
                )
            )
        else:
            ok = ist_wert == wert
        if not ok:
            abweichungen.append(
                f"{praefix} {feld}: {ist_wert!r} statt {wert!r}"
            )
    if pruefe_extra:
        for feld in ist:
            if feld not in soll:
                abweichungen.append(f"{praefix} {feld}: unerwartet")
    return abweichungen


def pruefe_qualitaetsbericht(version: Datenversion) -> dict[str, Any]:
    """Prüft den neuen UTC-Qualitätsbericht gegen Profil und Manifest."""
    pfad = version.qualitaet_pfad
    if not pfad.is_file():
        raise SystemExit(
            f"Neuer UTC-Qualitätsbericht fehlt: {pfad}. Zuerst "
            "scripts/stufe1_qualitaet_utc.py ausführen."
        )
    ist_sha = datei_hash(pfad)
    if ist_sha != version.qualitaet_sha256:
        raise SystemExit(
            "Qualitätsbericht-SHA-256 passt nicht zum Datenversionsprofil: "
            f"{ist_sha} statt {version.qualitaet_sha256}"
        )
    bericht = _lies_json(pfad)
    if bericht.get("schema") != QUALITAET_SCHEMA:
        raise SystemExit(f"{pfad}: unerwartetes Qualitäts-Schema")
    if bericht.get("datenversion") != "utc":
        raise SystemExit(f"{pfad}: Datenversion ist nicht 'utc'")
    bindung = bericht.get("bindung")
    if not isinstance(bindung, dict):
        raise SystemExit(f"{pfad}: Bindung fehlt")
    soll = {
        "manifest_sha256": version.manifest_sha256,
        "ziel_sha256_gesamt": version.ziel_sha256_gesamt,
        "quelle_sha256_gesamt": version.quelle_sha256_gesamt,
        "kandidaten_sha256": version.kandidaten_sha256,
        "kandidaten_datei_sha256": version.kandidaten_datei_sha256,
    }
    for feld, wert in soll.items():
        if bindung.get(feld) != wert:
            raise SystemExit(f"{pfad}: Qualitätsbindung weicht ab: {feld}")
    zusammenfassung = bericht.get("zusammenfassung")
    if not isinstance(zusammenfassung, dict):
        raise SystemExit(f"{pfad}: Zusammenfassung fehlt")
    anzahl = len(version.symbole)
    if (
        zusammenfassung.get("kandidaten") != anzahl
        or zusammenfassung.get("geprueft") != anzahl
        or zusammenfassung.get("bestanden") != anzahl
        or zusammenfassung.get("fehlerhaft") != 0
        or zusammenfassung.get("freigegeben") is not True
        or zusammenfassung.get("invarianten_bestanden") is not True
    ):
        raise SystemExit(f"{pfad}: Qualitätsbericht ist nicht vollständig bestanden")
    invarianten = bericht.get("invarianten")
    if not isinstance(invarianten, dict) or invarianten.get("abweichungen") != []:
        raise SystemExit(f"{pfad}: Invariantenprüfung des Qualitätsberichts weicht ab")
    kandidaten = bericht.get("kandidaten")
    if not isinstance(kandidaten, list) or len(kandidaten) != anzahl:
        raise SystemExit(f"{pfad}: Kandidatenliste passt nicht zur Seite A")
    gesehen: set[str] = set()
    for eintrag in kandidaten:
        if not isinstance(eintrag, dict):
            raise SystemExit(f"{pfad}: Kandidateneintrag ungültig")
        symbol = eintrag.get("symbol")
        if not isinstance(symbol, str) or symbol not in version.eintraege:
            raise SystemExit(f"{pfad}: unbekanntes Symbol im Qualitätsbericht")
        if symbol in gesehen:
            raise SystemExit(f"{pfad}: doppeltes Symbol im Qualitätsbericht")
        gesehen.add(symbol)
        manifest_eintrag = version.eintraege[symbol]
        if eintrag.get("ok") is not True or eintrag.get("fehler") != []:
            raise SystemExit(f"{pfad}: {symbol} ist nicht bestanden")
        if not isinstance(eintrag.get("warnungen"), list) or not all(
            isinstance(w, str) for w in eintrag["warnungen"]
        ):
            raise SystemExit(f"{pfad}: {symbol}: Warnungsliste ungültig")
        fest = {
            "ziel_sha256": manifest_eintrag["ziel_sha256"],
            "nicht_ts_sha256": manifest_eintrag["nicht_ts_sha256"],
            "kerzen": manifest_eintrag["zeilen"],
            "kerzen_dev": manifest_eintrag["dev_n"],
            "kerzen_holdout": manifest_eintrag["zeilen"] - manifest_eintrag["dev_n"],
            "dev_n": manifest_eintrag["dev_n"],
            "von": _ts_anzeige(manifest_eintrag["von_utc"]),
            "bis": _ts_anzeige(manifest_eintrag["bis_utc"]),
            "von_utc": manifest_eintrag["von_utc"],
            "bis_utc": manifest_eintrag["bis_utc"],
            "eet_zeilen": manifest_eintrag["eet_zeilen"],
            "eest_zeilen": manifest_eintrag["eest_zeilen"],
            "segmente": manifest_eintrag["segmente"],
            "session_break_1": manifest_eintrag["session_break_1"],
        }
        for feld, wert in fest.items():
            if eintrag.get(feld) != wert:
                raise SystemExit(
                    f"{pfad}: {symbol}: {feld} weicht vom Manifest ab"
                )
    gemessen = gemessene_invarianten(version, kandidaten)
    erwartet = erwartete_invarianten(version)
    fehler = []
    fehler += vergleiche_invarianten(
        invarianten.get("erwartet"), erwartet, praefix="erwartet",
    )
    fehler += vergleiche_invarianten(
        invarianten.get("gemessen"), gemessen, praefix="gemessen",
    )
    fehler += vergleiche_invarianten(
        gemessen, erwartet, praefix="gemessen gegen erwartet",
        pruefe_extra=False,
    )
    if fehler:
        raise SystemExit(
            f"{pfad}: Invariantenprüfung des Qualitätsberichts weicht ab: "
            + "; ".join(fehler[:5])
        )
    if zusammenfassung.get("warnungen_gesamt") != sum(
        len(e["warnungen"]) for e in kandidaten
    ):
        raise SystemExit(f"{pfad}: Warnungszahl in der Zusammenfassung weicht ab")
    if zusammenfassung.get("mit_warnungen") != sum(
        1 for e in kandidaten if e["warnungen"]
    ):
        raise SystemExit(f"{pfad}: Warnungskandidatenzahl weicht ab")
    if zusammenfassung.get("fehler_gesamt") != 0:
        raise SystemExit(f"{pfad}: Fehlerzahl in der Zusammenfassung weicht ab")
    if zusammenfassung.get("stale_zeilen") != gemessen["stale_zeilen"]:
        raise SystemExit(f"{pfad}: Stale-Zahl in der Zusammenfassung weicht ab")
    if vergleiche_invarianten(
        {"stale_alter_utc_stunden": zusammenfassung.get("stale_alter_stunden")},
        {"stale_alter_utc_stunden": gemessen["stale_alter_utc_stunden"]},
        praefix="Zusammenfassung stale_alter",
    ):
        raise SystemExit(f"{pfad}: Stale-Alter in der Zusammenfassung weicht ab")
    return bericht


def lade_utc_roh(
    version: Datenversion, symbol: str, *, pfad: Path | None = None,
) -> pd.DataFrame:
    """Liest eine gebundene UTC-Rohreihe als Strings und prüft ihre Invarianten."""
    eintrag = version.eintrag(symbol)
    erwartet = version.pfad(symbol)
    if pfad is not None and Path(pfad).expanduser().resolve() != erwartet:
        raise SystemExit(
            f"H1-Datei {pfad} passt nicht zur gebundenen Seite-A-Datei {erwartet}"
        )
    if not erwartet.is_file():
        raise SystemExit(f"H1-Datei fehlt: {erwartet}")
    ist_sha = datei_hash(erwartet)
    if ist_sha != eintrag["ziel_sha256"]:
        raise SystemExit(
            f"H1-Datei {erwartet} weicht vom Umrechnungsmanifest ab "
            f"(Dateidigest {ist_sha} statt {eintrag['ziel_sha256']})"
        )
    try:
        df = pd.read_csv(erwartet, dtype=str, keep_default_na=False)
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as fehler:
        raise SystemExit(f"H1-Datei nicht lesbar: {erwartet}: {fehler}") from fehler
    if list(df.columns) != list(SPALTEN):
        raise SystemExit(
            f"H1-Datei {erwartet}: Spalten weichen vom Manifest ab: {list(df.columns)}"
        )
    if len(df) != eintrag["zeilen"]:
        raise SystemExit(
            f"H1-Datei {erwartet}: Zeilenzahl {len(df)} statt {eintrag['zeilen']}"
        )
    labels = df["ts"]
    if labels.empty or not bool(labels.str.fullmatch(TS_MUSTER.pattern).all()):
        raise SystemExit(f"H1-Datei {erwartet}: UTC-Zeitstempel nicht im Format ...Z")
    try:
        ts_naiv = pd.to_datetime(
            labels.str.slice(0, 19), format="%Y-%m-%dT%H:%M:%S", errors="raise",
        )
    except (TypeError, ValueError) as fehler:
        raise SystemExit(
            f"H1-Datei {erwartet}: UTC-Zeitstempel nicht lesbar: {fehler}"
        ) from fehler
    if bool(ts_naiv.isna().any()):
        raise SystemExit(f"H1-Datei {erwartet}: UTC-Zeitstempel nicht lesbar")
    if bool(labels.duplicated().any()):
        raise SystemExit(f"H1-Datei {erwartet}: doppelte Zeitstempel")
    if not bool((ts_naiv.diff().dropna() > pd.Timedelta(0)).all()):
        raise SystemExit(f"H1-Datei {erwartet}: UTC-Zeitstempel nicht streng aufsteigend")
    if bool((ts_naiv.dt.day_of_week == 6).any()):
        raise SystemExit(f"H1-Datei {erwartet}: Sonntagszeile in UTC-Reihe")
    if not bool(ts_naiv.dt.hour.between(12, 21).all()):
        raise SystemExit(f"H1-Datei {erwartet}: UTC-Stunde ausserhalb 12..21")
    if labels.iloc[0] != eintrag["von_utc"] or labels.iloc[-1] != eintrag["bis_utc"]:
        raise SystemExit(f"H1-Datei {erwartet}: UTC-Grenzen weichen vom Manifest ab")
    dev_n = int((ts_naiv < HOLDOUT_GRENZE).sum())
    if dev_n != eintrag["dev_n"]:
        raise SystemExit(
            f"H1-Datei {erwartet}: dev_n {dev_n} statt {eintrag['dev_n']}"
        )
    segmente = {
        "O-pre": int((ts_naiv < pd.Timestamp(SEGMENT_GRENZEN[0])).sum()),
        "O-post": int((
            (ts_naiv >= pd.Timestamp(SEGMENT_GRENZEN[0]))
            & (ts_naiv < pd.Timestamp(SEGMENT_GRENZEN[1]))
        ).sum()),
        "N": int((ts_naiv >= pd.Timestamp(SEGMENT_GRENZEN[1])).sum()),
    }
    if segmente != eintrag["segmente"]:
        raise SystemExit(
            f"H1-Datei {erwartet}: Segmente weichen vom Manifest ab: {segmente}"
        )
    if not bool(df["session_break"].isin(["0", "1"]).all()):
        raise SystemExit(f"H1-Datei {erwartet}: session_break enthält andere Werte")
    sb1 = int((df["session_break"] == "1").sum())
    if sb1 != eintrag["session_break_1"]:
        raise SystemExit(
            f"H1-Datei {erwartet}: session_break-Zähler weicht vom Manifest ab"
        )
    if _rest_hash(df) != eintrag["nicht_ts_sha256"]:
        raise SystemExit(
            f"H1-Datei {erwartet}: Nicht-ts-Spalten weichen vom Manifest ab"
        )
    return df


def normalisiere_kerzen(df: pd.DataFrame, *, mit_spread: bool = True) -> pd.DataFrame:
    """Wandelt geprüfte UTC-Rohstrings in das Kerzenformat der Studien um."""
    out = df.copy()
    out["ts"] = pd.to_datetime(out["ts"], format=TS_FORMAT, utc=True, errors="raise")
    out = out.rename(columns={"tick_volume": "volume"})
    spalten = ["ts", "open", "high", "low", "close", "volume"]
    for spalte in ("open", "high", "low", "close", "volume"):
        out[spalte] = pd.to_numeric(out[spalte], errors="raise")
    if bool(out[spalten].isna().any().any()):
        raise SystemExit("H1-Reihe enthält leere oder nicht lesbare Kerzenwerte")
    if mit_spread and "spread" in out.columns:
        out["spread"] = pd.to_numeric(out["spread"], errors="raise").fillna(0.0)
        spalten.append("spread")
    return out[spalten].reset_index(drop=True)


def lade_kerzen(
    version: Datenversion, symbol: str, *, mit_spread: bool = True,
    utc_sensitiv: bool = False, pfad: Path | None = None,
) -> pd.DataFrame:
    """Lädt eine gebundene UTC-Reihe; O-pre bleibt für UTC-empfindliche Nutzung gesperrt."""
    if utc_sensitiv:
        raise SystemExit(
            "O-pre ist UNVERIFIED und für UTC-empfindliche Nutzung "
            f"{O_PRE_SPERRE}; ohne Freigabe ist nur die indexbasierte "
            "OHLCV-Nutzung erlaubt (utc_sensitiv=False)"
        )
    roh = lade_utc_roh(version, symbol, pfad=pfad)
    return normalisiere_kerzen(roh, mit_spread=mit_spread)


def finde_datei(version: Datenversion, symbol: str) -> Path:
    """Liefert die Manifestdatei eines Seite-A-Symbols, ohne Seite B zu berühren."""
    pfad = version.pfad(symbol)
    if not pfad.is_file():
        raise SystemExit(f"H1-Datei fehlt: {pfad}")
    return pfad


def version_fuer_pfad(pfad: Path) -> Datenversion | None:
    """Erkennt eine gebundene UTC-Datei am Manifest im Datenordner.

    Ohne Manifest bleibt das alte Verhalten für Altbestand und Tests erhalten.
    Existiert ein Manifest, muss es zum konfigurierten Profil passen.
    """
    kandidat = Path(pfad).expanduser().resolve()
    for ordner in (kandidat.parent, kandidat.parent.parent):
        manifest = ordner / MANIFEST_NAME
        if not manifest.is_file():
            continue
        version = lade_datenversion()
        if manifest.resolve() != version.manifest_pfad.resolve():
            raise SystemExit(
                f"Manifest {manifest} passt nicht zum Datenversionsprofil "
                f"{version.profil_pfad}"
            )
        if kandidat.parent.parent != version.daten_ordner.resolve():
            raise SystemExit(
                f"Datei {pfad} liegt nicht im gebundenen UTC-Datenordner "
                f"{version.daten_ordner}"
            )
        return version
    return None


def lade_gebunden(
    pfad: Path, *, mit_spread: bool = True, utc_sensitiv: bool = False,
) -> pd.DataFrame | None:
    """Lädt eine UTC-Datei gebunden; gibt None für alte Pfade ohne Manifest."""
    version = version_fuer_pfad(pfad)
    if version is None:
        return None
    symbol = Path(pfad).name.removesuffix(".csv.gz")
    return lade_kerzen(
        version, symbol, mit_spread=mit_spread, utc_sensitiv=utc_sensitiv,
        pfad=pfad,
    )


def finde_datei_gebunden(ordner: Path, symbol: str) -> Path | None:
    """Manifestgebundene Dateisuche; None für alte Ordner ohne Manifest."""
    ordner = Path(ordner).expanduser().resolve()
    manifest = ordner / MANIFEST_NAME
    if not manifest.is_file():
        return None
    version = lade_datenversion()
    if manifest.resolve() != version.manifest_pfad.resolve() or (
        ordner != version.daten_ordner.resolve()
    ):
        raise SystemExit(
            f"Datenordner {ordner} passt nicht zum Datenversionsprofil "
            f"{version.profil_pfad}"
        )
    return finde_datei(version, symbol)


def lade_mit_fallback(
    pfad: Path, legacy_lade: Any, *, mit_spread: bool = True,
) -> pd.DataFrame:
    """UTC-gebundener Loader mit bisherigem Fallback für alte Pfade."""
    gebunden = lade_gebunden(pfad, mit_spread=mit_spread)
    if gebunden is not None:
        return gebunden
    return legacy_lade(pfad)


def finde_datei_mit_fallback(
    ordner: Path, symbol: str, legacy_finde: Any,
) -> Path:
    """UTC-gebundene Dateisuche mit bisherigem Fallback für alte Ordner."""
    gebunden = finde_datei_gebunden(ordner, symbol)
    if gebunden is not None:
        return gebunden
    return legacy_finde(ordner, symbol)
