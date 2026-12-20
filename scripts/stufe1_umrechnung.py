#!/usr/bin/env python3
"""Stufe 1: A-Serverzeitstempel nach UTC (Europe/Athens) umrechnen.

Der Lauf liest ausschliesslich die in ``kandidaten-A.json`` gebundene Seite A
und schreibt eine neue, getrennte Datenversion unter
``daten/stufe1/prepared/h1-utc``. Bestehende Dateien, ``config.toml``, Gates,
Richter und Holdout bleiben unberührt; es wird keine Strategie gerechnet.

Regeln (Plan ``artifacts/stufe1-pruefung/umrechnungsplan-A.md``):
- Jedes Label gilt als Wandzeit in ``Europe/Athens`` (EET UTC+2, EEST UTC+3,
  EU-Sommerzeit). Zusätzlich zur Zonenumrechnung gilt der strenge Modus:
  Labels mit DST-Lücke oder wiederholter Stunde werden abgelehnt.
- Label-Zeilen müssen streng aufsteigend, duplikatfrei, ohne Sonntag und mit
  Stunde 15–23 vorliegen. Alle Spalten ausser ``ts`` bleiben wertgleich.
- Der Altbestand vor 24.11.2014 wird mit ``Europe/Athens`` umgerechnet, aber
  im Manifest ausdrücklich als ``UNVERIFIED`` gekennzeichnet und für
  UTC-empfindliche Auswertungen gesperrt.
- Die Version wird in einer Staging-Ablage gebaut, dort vollständig abgenommen
  und erst danach atomar an den Zielpfad umbenannt. Ein bestehendes Ziel wird
  nie überschrieben.

Aufruf:
    python scripts/stufe1_umrechnung.py --modus erzeugen
    python scripts/stufe1_umrechnung.py --modus abnahme
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pandas as pd

WURZEL = Path(__file__).resolve().parents[1]
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))

from orakel.config import load_config  # noqa: E402
from orakel.kern.data import pruefe_daten  # noqa: E402

ZEITZONE = "Europe/Athens"
TS_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
TS_MUSTER = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
SPALTEN = (
    "ts", "open", "high", "low", "close", "tick_volume", "real_volume",
    "spread", "session_break",
)
RUHESPALTEN = SPALTEN[1:]
KLASSE = "Nasdaq"
SEGMENTE = ("O-pre", "O-post", "N")
SEGMENT_GRENZEN = ("2014-11-24", "2024-09-03")
HOLDOUT_GRENZE = pd.Timestamp("2024-01-01T00:00:00")
MANIFEST_NAME = "umrechnungsmanifest-A.json"
MANIFEST_SCHEMA = "stufe1-umrechnungsmanifest.v1"
ABNAHME_SCHEMA = "stufe1-umrechnungsabnahme.v1"
STANDARD_QUELLE = "daten/stufe1/prepared/h1"
STANDARD_ZIEL = "daten/stufe1/prepared/h1-utc"
STANDARD_KANDIDATEN = "artifacts/stufe1-pruefung/kandidaten-A.json"
STANDARD_KATALOG = "artifacts/stufe1-pruefung/umrechnungsplan-A-testfaelle.json"
STANDARD_QUALITAET = "artifacts/stufe1-pruefung/qualitaet-A.json"
STANDARD_CONFIG = "config.toml"
STANDARD_BERICHT = "artifacts/stufe1-pruefung/umrechnung-A-abnahme.json"
STANDARD_STAND = "2026-12-12T00:00:00Z"
THRESHOLDS = (
    (24, "ueber_24h"), (72, "ueber_72h"), (7 * 24, "ueber_7d"),
    (30 * 24, "ueber_30d"), (365 * 24, "ueber_1a"),
)
TEST_IDS = tuple(f"T{i:02d}" for i in range(1, 11))
T01_IDS = ("V01", "V02", "V03", "V04", "V13", "V14", "V15", "V16")
T02_IDS = ("V05", "V06", "V07", "V08", "V09", "V10", "V17", "V18")
T03_IDS = ("V03", "V04", "V11", "V12", "V13", "V14", "V15", "V19")
T04_IDS = ("V11", "V12", "V13", "V17", "V18", "V19")
T05_IDS = tuple(f"N{i:02d}" for i in range(1, 7))
VEKTOR_IDS = tuple(f"V{i:02d}" for i in range(1, 20))
NEGATIV_TOKENS = {
    "dst_luecke_fruehjahr": "DST-Lücke",
    "dst_wiederholung_herbst": "DST-Lücke",
    "ungueltiges_format": "Format",
    "nicht_monoton": "nicht streng aufsteigend",
    "duplikat": "nicht streng aufsteigend",
    "sonntagszeile": "Sonntag",
}


def _lies_json(pfad: Path) -> dict[str, Any]:
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"{pfad}: nicht lesbar ({fehler})") from fehler
    if not isinstance(roh, dict):
        raise SystemExit(f"{pfad}: erwartet ein JSON-Objekt")
    return roh


def _schreibe_json_atomar(pfad: Path, inhalt: dict[str, Any]) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".tmp")
    tmp.write_text(
        json.dumps(inhalt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    tmp.replace(pfad)


def _datei_hash(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as datei:
        for block in iter(lambda: datei.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _rest_hash(df: pd.DataFrame) -> str:
    text = df[list(RUHESPALTEN)].to_csv(index=False, header=False, lineterminator="\n")
    return _text_hash(text)


@lru_cache(maxsize=None)
def label_nach_utc(label: str, zone: str = ZEITZONE) -> tuple[str, int]:
    """Wandelt ein Label strikt nach UTC um und liefert (UTC-Text, Offset h).

    Der Fold-Vergleich lehnt DST-Lücken und wiederholte Stunden ab. Das ist
    strenger als ``orakel.kern.data._nach_utc``, das wiederholte Herbstzeiten
    anhand der Exportreihenfolge auflöst.
    """
    if not isinstance(label, str) or not TS_MUSTER.fullmatch(label):
        raise ValueError(f"Zeitstempel hat nicht das Format YYYY-MM-DDTHH:MM:SSZ: {label!r}")
    dt = datetime.strptime(label, TS_FORMAT)
    if dt.strftime(TS_FORMAT) != label:
        raise ValueError(f"Zeitstempel ist kein gültiges Datum: {label!r}")
    zi = ZoneInfo(zone)
    lokal0 = dt.replace(tzinfo=zi, fold=0)
    lokal1 = dt.replace(tzinfo=zi, fold=1)
    if lokal0.utcoffset() != lokal1.utcoffset():
        raise ValueError(
            f"Zeitstempel {label}: DST-Lücke oder wiederholte Stunde in {zone}"
        )
    utc = lokal0.astimezone(timezone.utc)
    offset = lokal0.utcoffset()
    if offset is None:
        raise ValueError(f"Zeitstempel {label}: kein UTC-Offset in {zone}")
    stunden = int(offset.total_seconds() // 3600)
    return utc.strftime(TS_FORMAT), stunden


def pruefe_label_a(label: str) -> tuple[str, int]:
    """Prüft ein A-Label streng (Format, DST, kein Sonntag, Stunde 15–23)."""
    utc, offset = label_nach_utc(label, ZEITZONE)
    dt = datetime.strptime(label, TS_FORMAT)
    if dt.weekday() == 6:
        raise ValueError(f"Zeitstempel {label}: Sonntag ist im A-Bestand nicht erlaubt")
    if not 15 <= dt.hour <= 23:
        raise ValueError(f"Zeitstempel {label}: Stunde liegt ausserhalb 15..23")
    if offset not in (2, 3):
        raise ValueError(f"Zeitstempel {label}: unerwarteter Offset {offset} h")
    return utc, offset


def pruefe_a_labelfolge(labels: Sequence[str]) -> list[str]:
    """Prüft eine Label-Folge auf alle Quellinvarianten und liefert UTC-Texte."""
    ergebnis: list[str] = []
    vorher: datetime | None = None
    for label in labels:
        utc, _ = pruefe_label_a(label)
        dt = datetime.strptime(label, TS_FORMAT)
        if vorher is not None and dt <= vorher:
            raise ValueError(
                f"Zeitstempel {label}: nicht streng aufsteigend oder Duplikat"
            )
        vorher = dt
        ergebnis.append(utc)
    return ergebnis


def segment_von_label(label: str) -> str:
    """Segment aus dem Label-Datum (nach Umrechnung bleibt das Datum gleich)."""
    datum = label[:10]
    if datum < SEGMENT_GRENZEN[0]:
        return "O-pre"
    if datum < SEGMENT_GRENZEN[1]:
        return "O-post"
    return "N"


def _parse_labels_streng(
    labels: pd.Series,
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Vektorisierte strenge Prüfung/Umrechnung einer Label-Spalte.

    Liefert (Label-dt naiv, UTC-dt naiv, UTC-Text, Offset-Stunden). Die
    Regeln entsprechen ``pruefe_label_a``/``label_nach_utc``, laufen aber
    ohne Python-Schleife je Zeile.
    """
    leer = pd.Series([], dtype="datetime64[ns]")
    if labels.empty:
        return leer, leer, pd.Series([], dtype=object), pd.Series([], dtype="int64")
    if bool(labels.isna().any()) or not bool(
        labels.astype(str).str.fullmatch(TS_MUSTER.pattern).all()
    ):
        for label in labels:
            pruefe_label_a(str(label))
        raise ValueError("Zeitstempel hat nicht das Format YYYY-MM-DDTHH:MM:SSZ")
    try:
        dt = pd.to_datetime(
            labels.astype(str).str.slice(0, 19), format="%Y-%m-%dT%H:%M:%S",
            errors="raise",
        )
    except (TypeError, ValueError) as ausnahme:
        for label in labels:
            pruefe_label_a(str(label))
        raise ValueError(f"Zeitstempel nicht lesbar: {ausnahme}") from ausnahme
    if bool(dt.isna().any()):
        for label in labels:
            pruefe_label_a(str(label))
        raise ValueError("Zeitstempel nicht lesbar")
    lokal = dt.dt.tz_localize(ZoneInfo(ZEITZONE), ambiguous="NaT", nonexistent="NaT")
    if bool(lokal.isna().any()):
        for label in labels[lokal.isna()]:
            pruefe_label_a(str(label))
        raise ValueError("DST-Lücke oder wiederholte Stunde in Europe/Athens")
    utc = lokal.dt.tz_convert("UTC")
    utc_naiv = utc.dt.tz_localize(None)
    utc_text = utc_naiv.dt.strftime("%Y-%m-%dT%H:%M:%S") + "Z"
    offsets = ((dt - utc_naiv).dt.total_seconds() // 3600).astype("int64")
    sonntag = dt.dt.day_of_week == 6
    if bool(sonntag.any()):
        label = labels[sonntag].iloc[0]
        raise ValueError(f"Zeitstempel {label}: Sonntag ist im A-Bestand nicht erlaubt")
    ausserhalb = ~dt.dt.hour.between(15, 23)
    if bool(ausserhalb.any()):
        label = labels[ausserhalb].iloc[0]
        raise ValueError(f"Zeitstempel {label}: Stunde liegt ausserhalb 15..23")
    if not bool(offsets.isin([2, 3]).all()):
        label = labels[~offsets.isin([2, 3])].iloc[0]
        raise ValueError(f"Zeitstempel {label}: unerwarteter Offset")
    return dt, utc_naiv, utc_text, offsets


def _pruefe_labels_unabhaengig(
    labels: pd.Series,
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Unabhängige Referenzprüfung der Abnahme (getrennt vom Konverterpfad).

    Lokalisiert über die Zeitzonen-Unterstützung von pandas statt über
    ``_parse_labels_streng`` und liefert dieselbe Struktur für den Abgleich.
    """
    if bool(labels.isna().any()) or not bool(
        labels.astype(str).str.fullmatch(TS_MUSTER.pattern).all()
    ):
        raise ValueError("Zeitstempel hat nicht das Format YYYY-MM-DDTHH:MM:SSZ")
    try:
        dt = pd.to_datetime(
            labels.astype(str).str.slice(0, 19), format="%Y-%m-%dT%H:%M:%S",
            errors="raise",
        )
    except (TypeError, ValueError) as ausnahme:
        raise ValueError(f"Zeitstempel nicht lesbar: {ausnahme}") from ausnahme
    lokal = dt.dt.tz_localize(ZoneInfo(ZEITZONE), ambiguous="NaT", nonexistent="NaT")
    if bool(lokal.isna().any()):
        raise ValueError("DST-Lücke oder wiederholte Stunde in Europe/Athens")
    utc = lokal.dt.tz_convert("UTC")
    utc_naiv = utc.dt.tz_localize(None)
    utc_text = utc_naiv.dt.strftime("%Y-%m-%dT%H:%M:%S") + "Z"
    offsets = ((dt - utc_naiv).dt.total_seconds() // 3600).astype("int64")
    return dt, utc_naiv, utc_text, offsets


def _segmentzaehlung(ts: pd.Series) -> dict[str, int]:
    vor = ts < pd.Timestamp(SEGMENT_GRENZEN[0])
    alt = ts < pd.Timestamp(SEGMENT_GRENZEN[1])
    return {
        "O-pre": int(vor.sum()),
        "O-post": int((alt & ~vor).sum()),
        "N": int((~alt).sum()),
    }


def _kandidaten_hash(kandidaten: list[dict[str, Any]]) -> str:
    text = json.dumps(
        kandidaten, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    return _text_hash(text)


def lade_kandidaten(pfad: Path) -> list[str]:
    """Lädt ausschliesslich die gebundene Seite-A-Symbolliste."""
    roh = _lies_json(pfad)
    if roh.get("schema") != "stufe1-kandidaten.v1":
        raise SystemExit(f"{pfad}: unerwartetes Schema")
    kandidaten = roh.get("kandidaten")
    if not isinstance(kandidaten, list) or not kandidaten:
        raise SystemExit(f"{pfad}: Kandidatenliste fehlt oder ist leer")
    symbole: list[str] = []
    for eintrag in kandidaten:
        name = eintrag.get("symbol") if isinstance(eintrag, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise SystemExit(f"{pfad}: Kandidat ohne Symbol")
        symbole.append(name)
    if len(set(symbole)) != len(symbole):
        raise SystemExit(f"{pfad}: doppelte Symbole in der Kandidatenliste")
    if roh.get("kandidaten_sha256") != _kandidaten_hash(kandidaten):
        raise SystemExit(f"{pfad}: kandidaten_sha256 passt nicht zur Kandidatenliste")
    return symbole


def lade_katalog(pfad: Path) -> dict[str, Any]:
    roh = _lies_json(pfad)
    if roh.get("schema") != "stufe1-umrechnungsplan-testfaelle.v1":
        raise SystemExit(f"{pfad}: unerwartetes Katalog-Schema")
    for feld in (
        "regel", "segmente", "testfaelle", "negative_testfaelle",
        "event_testfaelle", "invarianten", "quelle",
    ):
        if feld not in roh:
            raise SystemExit(f"{pfad}: Pflichtfeld {feld} fehlt")
    return roh


def lade_qualitaet(pfad: Path) -> dict[str, Any]:
    roh = _lies_json(pfad)
    if roh.get("schema") != "stufe1-qualitaet.v1":
        raise SystemExit(f"{pfad}: unerwartetes Qualitäts-Schema")
    return roh


def warnungskategorie(text: str) -> str:
    if "Lücken im Zeitraster" in text:
        return "luecken"
    if "Sprünge über" in text:
        return "spruenge"
    if "Keine Kerzen in" in text:
        return "jahresluecke"
    if "Daten veraltet" in text:
        return "veraltet"
    return "sonstiges"


def _lies_str_csv(pfad: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(pfad, dtype=str, keep_default_na=False)
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as fehler:
        raise ValueError(f"{pfad}: nicht lesbar: {fehler}") from fehler


def _quell_pruefung(
    df: pd.DataFrame, pfad: Path,
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Validiert eine A-Quellreihe; liefert Label-dt, UTC-dt, UTC-Text, Offsets."""
    if list(df.columns) != list(SPALTEN):
        raise ValueError(f"{pfad}: Spalten weichen ab: {list(df.columns)}")
    if df.empty:
        raise ValueError(f"{pfad}: keine Zeilen")
    labels = df["ts"]
    try:
        ts_naive, utc_naive, utc_text, offsets = _parse_labels_streng(labels)
    except ValueError as ausnahme:
        raise ValueError(f"{pfad}: {ausnahme}") from ausnahme
    if labels.duplicated().any():
        raise ValueError(f"{pfad}: doppelte Zeitstempel")
    if not ts_naive.is_monotonic_increasing or not (
        ts_naive.diff().dropna() > pd.Timedelta(0)
    ).all():
        raise ValueError(f"{pfad}: Zeitstempel nicht streng aufsteigend")
    if not utc_naive.is_monotonic_increasing or not (
        utc_naive.diff().dropna() > pd.Timedelta(0)
    ).all():
        raise ValueError(f"{pfad}: UTC-Zeitstempel nicht streng aufsteigend")
    if int((ts_naive.dt.normalize() != utc_naive.dt.normalize()).sum()):
        raise ValueError(f"{pfad}: Datumswechsel durch Umrechnung")
    if int((ts_naive.dt.day_of_week != utc_naive.dt.day_of_week).sum()):
        raise ValueError(f"{pfad}: Wochenwechsel durch Umrechnung")
    if int((ts_naive.dt.year != utc_naive.dt.year).sum()):
        raise ValueError(f"{pfad}: Jahreswechsel durch Umrechnung")
    if not df["session_break"].isin(["0", "1"]).all():
        raise ValueError(f"{pfad}: session_break enthält andere Werte als 0/1")
    return ts_naive, utc_naive, utc_text, offsets


def verarbeite_datei(
    symbol: str, quelle_basis: Path, ziel_basis: Path, *, schreibe: bool = True,
) -> dict[str, Any]:
    """Prüft eine A-Reihe, schreibt die UTC-Reihe deterministisch und liefert Metadaten."""
    quelle = quelle_basis / KLASSE / f"{symbol}.csv.gz"
    ziel = ziel_basis / KLASSE / f"{symbol}.csv.gz"
    if not quelle.is_file():
        raise ValueError(f"{quelle}: Datei fehlt")
    quelle_sha = _datei_hash(quelle)
    df = _lies_str_csv(quelle)
    ts_naive, utc_naive, utc_text, offsets = _quell_pruefung(df, quelle)
    labels = df["ts"]
    eet = int((offsets == 2).sum())
    eest = int((offsets == 3).sum())
    segmente = _segmentzaehlung(ts_naive)
    rest_hash = _rest_hash(df)
    sb1 = int((df["session_break"] == "1").sum())
    dev_n = int((ts_naive < HOLDOUT_GRENZE).sum())
    eintrag: dict[str, Any] = {
        "symbol": symbol,
        "klasse": KLASSE,
        "datei": f"{KLASSE}/{symbol}.csv.gz",
        "zeilen": int(len(df)),
        "quelle_sha256": quelle_sha,
        "ziel_sha256": None,
        "nicht_ts_sha256": rest_hash,
        "eet_zeilen": eet,
        "eest_zeilen": eest,
        "segmente": segmente,
        "session_break_1": sb1,
        "dev_n": dev_n,
        "von_label": str(labels.iloc[0]),
        "bis_label": str(labels.iloc[-1]),
        "von_utc": str(utc_text.iloc[0]),
        "bis_utc": str(utc_text.iloc[-1]),
    }
    if not schreibe:
        return eintrag
    df = df.copy()
    df["ts"] = utc_text
    puffer = io.StringIO()
    df.to_csv(puffer, index=False, lineterminator="\n")
    roh = puffer.getvalue().encode("utf-8")
    komprimiert = io.BytesIO()
    with gzip.GzipFile(
        filename="", mode="wb", fileobj=komprimiert, mtime=0, compresslevel=6,
    ) as gz:
        gz.write(roh)
    daten = komprimiert.getvalue()
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(daten)
    eintrag["ziel_sha256"] = hashlib.sha256(daten).hexdigest()
    return eintrag


def _aggregat_hash(eintraege: list[dict[str, Any]], feld: str) -> str:
    h = hashlib.sha256()
    for eintrag in sorted(eintraege, key=lambda e: str(e["symbol"])):
        h.update(f"{eintrag['symbol']}\t{eintrag[feld]}\n".encode("utf-8"))
    return h.hexdigest()


def _verarbeite_chunk(
    symbole: list[str], quelle_basis: Path, ziel_basis: Path,
) -> list[dict[str, Any]]:
    return [verarbeite_datei(symbol, quelle_basis, ziel_basis) for symbol in symbole]


def _verarbeite_alle(
    symbole: list[str], quelle_basis: Path, ziel_basis: Path, arbeiter: int,
) -> list[dict[str, Any]]:
    if arbeiter <= 1 or len(symbole) <= 1:
        ergebnisse = []
        for nummer, symbol in enumerate(symbole, start=1):
            ergebnisse.append(verarbeite_datei(symbol, quelle_basis, ziel_basis))
            if nummer % 100 == 0 or nummer == len(symbole):
                print(f"{nummer} von {len(symbole)} A-Reihen umgerechnet …", flush=True)
        return ergebnisse
    groesse = 25
    chunks = [symbole[i:i + groesse] for i in range(0, len(symbole), groesse)]
    ergebnisse: list[dict[str, Any]] = []
    fertig = 0
    with ProcessPoolExecutor(max_workers=min(arbeiter, len(chunks))) as pool:
        futures = {
            pool.submit(_verarbeite_chunk, chunk, quelle_basis, ziel_basis): chunk
            for chunk in chunks
        }
        try:
            for future in as_completed(futures):
                ergebnisse.extend(future.result())
                fertig += len(futures[future])
                print(
                    f"{fertig} von {len(symbole)} A-Reihen umgerechnet …",
                    flush=True,
                )
        except BaseException:
            for offen in futures:
                offen.cancel()
            raise
    return ergebnisse


def _tzdata_version() -> str:
    try:
        import tzdata  # noqa: PLC0415
    except ImportError:
        return "system"
    return str(getattr(tzdata, "__version__", "system"))


def _summen(eintraege: list[dict[str, Any]]) -> dict[str, Any]:
    seg = {name: sum(int(e["segmente"][name]) for e in eintraege) for name in SEGMENTE}
    o_pre_dateien = sum(1 for e in eintraege if int(e["segmente"]["O-pre"]) > 0)
    return {
        "dateien": len(eintraege),
        "zeilen": sum(int(e["zeilen"]) for e in eintraege),
        "eet_zeilen": sum(int(e["eet_zeilen"]) for e in eintraege),
        "eest_zeilen": sum(int(e["eest_zeilen"]) for e in eintraege),
        "session_break_1_zeilen": sum(int(e["session_break_1"]) for e in eintraege),
        "dev_n": sum(int(e["dev_n"]) for e in eintraege),
        "segmente": {
            "neu": seg["N"],
            "altbestand": seg["O-pre"] + seg["O-post"],
            "alt_pre_2014": seg["O-pre"],
            "alt_post_2014": seg["O-post"],
            "alt_pre_2014_dateien": o_pre_dateien,
        },
        "von_label": min(str(e["von_label"]) for e in eintraege) if eintraege else "",
        "bis_label": max(str(e["bis_label"]) for e in eintraege) if eintraege else "",
        "von_utc": min(str(e["von_utc"]) for e in eintraege) if eintraege else "",
        "bis_utc": max(str(e["bis_utc"]) for e in eintraege) if eintraege else "",
    }


def _manifest_segmente(katalog: dict[str, Any], summen: dict[str, Any]) -> list[dict[str, Any]]:
    vorlage = {str(e.get("id")): e for e in katalog.get("segmente", []) if isinstance(e, dict)}
    ergebnis: list[dict[str, Any]] = []
    for seg_id in ("N", "O-post", "O-pre", "O-gesamt"):
        basis = dict(vorlage.get(seg_id, {}))
        basis["id"] = seg_id
        if seg_id == "N":
            basis["zeilen"] = summen["segmente"]["neu"]
            basis["anteil_gesamt_prozent"] = round(
                basis["zeilen"] / summen["zeilen"] * 100.0, 3,
            ) if summen["zeilen"] else 0.0
        elif seg_id == "O-post":
            basis["zeilen"] = summen["segmente"]["alt_post_2014"]
            basis["anteil_gesamt_prozent"] = round(
                basis["zeilen"] / summen["zeilen"] * 100.0, 3,
            ) if summen["zeilen"] else 0.0
        elif seg_id == "O-pre":
            basis["zeilen"] = summen["segmente"]["alt_pre_2014"]
            basis["dateien_mit_zeilen"] = summen["segmente"]["alt_pre_2014_dateien"]
            basis["anteil_gesamt_prozent"] = round(
                basis["zeilen"] / summen["zeilen"] * 100.0, 3,
            ) if summen["zeilen"] else 0.0
            basis["anteil_altbestand_prozent"] = round(
                basis["zeilen"] / summen["segmente"]["altbestand"] * 100.0, 3,
            ) if summen["segmente"]["altbestand"] else 0.0
        else:
            basis["zeilen"] = summen["segmente"]["altbestand"]
            basis["anteil_gesamt_prozent"] = round(
                basis["zeilen"] / summen["zeilen"] * 100.0, 3,
            ) if summen["zeilen"] else 0.0
        ergebnis.append(basis)
    return ergebnis


def baue_manifest(
    eintraege: list[dict[str, Any]], katalog: dict[str, Any], *,
    quelle_basis: Path, ziel_basis: Path, kandidaten_pfad: Path,
    katalog_pfad: Path, qualitaet_sha: str, symbole: list[str],
) -> dict[str, Any]:
    summen = _summen(eintraege)
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "erstellt_utc": datetime.now(timezone.utc).strftime(TS_FORMAT),
        "regel": {
            "zeitzone": ZEITZONE,
            "offsets_stunden": {"EET": 2, "EEST": 3},
            "dst_regel": (
                "EU-Regel: letzter Sonntag im Maerz 01:00 UTC bis letzter Sonntag "
                "im Oktober 01:00 UTC"
            ),
            "anwendung": "alle A-Zeitstempel; Label als lokale Wandzeit in Europe/Athens",
            "ausgabeformat": TS_FORMAT,
            "strenger_modus": {
                "nicht_existente_lokalzeit": "abort",
                "ambige_lokalzeit": "abort",
                "erkennung": (
                    "fold=0 und fold=1 mit ZoneInfo vergleichen; unterschiedliche "
                    "Offsets bedeuten DST-Luecke oder -Wiederholung -> abort"
                ),
                "quellinvarianten": [
                    "ts strikt als %Y-%m-%dT%H:%M:%SZ",
                    "streng monoton aufsteigend",
                    "keine Duplikate",
                    "kein Sonntag",
                    "Stunde in 15..23",
                ],
            },
            "python": sys.version.split()[0],
            "pandas": pd.__version__,
            "tzdata_version": _tzdata_version(),
        },
        "quelle": {
            "pfad": str(quelle_basis),
            "klasse": KLASSE,
            "kandidaten": str(kandidaten_pfad),
            "katalog": str(katalog_pfad),
            "qualitaet_bindung_sha256": qualitaet_sha,
            "dateien": len(eintraege),
            "zeilen": summen["zeilen"],
            "von_label": summen["von_label"],
            "bis_label": summen["bis_label"],
            "sha256_gesamt": _aggregat_hash(eintraege, "quelle_sha256"),
            "symbole_sha256": _text_hash("\n".join(symbole) + "\n"),
        },
        "ziel": {
            "pfad": str(ziel_basis),
            "klasse": KLASSE,
            "dateien": len(eintraege),
            "zeilen": summen["zeilen"],
            "von_utc": summen["von_utc"],
            "bis_utc": summen["bis_utc"],
            "sha256_gesamt": _aggregat_hash(eintraege, "ziel_sha256"),
            "nicht_ts_sha256_gesamt": _aggregat_hash(eintraege, "nicht_ts_sha256"),
        },
        "segmente": _manifest_segmente(katalog, summen),
        "summen": summen,
        "status": {
            "altbestand_vor_2014_unverified": True,
            "altbestand_vor_2014_status": "UNVERIFIED",
            "nutzung_utc_sensitiv_o_pre": "gesperrt_bis_freigabe",
            "new_grid_verified": True,
        },
        "dateien": eintraege,
        "tests": {"status": "offen"},
    }
    return manifest


def _pruefe_build_gegen_katalog(manifest: dict[str, Any], katalog: dict[str, Any]) -> None:
    inv = katalog["invarianten"]
    summen = manifest["summen"]
    abweichungen: list[str] = []
    for name, ist, soll in (
        ("dateien", summen["dateien"], inv["dateien"]),
        ("zeilen", summen["zeilen"], inv["zeilen"]),
        ("eet_zeilen", summen["eet_zeilen"], inv["eet_zeilen"]),
        ("eest_zeilen", summen["eest_zeilen"], inv["eest_zeilen"]),
        ("session_break_1_zeilen", summen["session_break_1_zeilen"],
         inv["session_break_1_zeilen"]),
        ("dev_n", summen["dev_n"], inv["holdout"]["dev_n_utc_erwartet"]),
    ):
        if ist != soll:
            abweichungen.append(f"{name}: {ist} statt {soll}")
    for schluessel, ist in summen["segmente"].items():
        soll = inv["segmente"].get(schluessel)
        if soll is not None and ist != soll:
            abweichungen.append(f"segmente.{schluessel}: {ist} statt {soll}")
    if abweichungen:
        raise ValueError("Konvertierung weicht vom Katalog ab: " + "; ".join(abweichungen))


def pruefe_testvektoren(katalog: dict[str, Any]) -> dict[str, Any]:
    faelle = katalog.get("testfaelle", [])
    ergebnisse: list[dict[str, Any]] = []
    fehler: list[str] = []
    for fall in faelle:
        fid = str(fall.get("id", "?"))
        label = str(fall.get("label", ""))
        try:
            utc, offset = pruefe_label_a(label)
            pruefe_a_labelfolge([label])
            segment = segment_von_label(label)
        except (TypeError, ValueError) as ausnahme:
            utc, offset, segment = None, None, None
            fehler.append(f"{fid}: {ausnahme}")
        soll_utc = fall.get("erwartet_utc")
        soll_offset = fall.get("offset_stunden")
        soll_segment = fall.get("segment")
        hybrid_soll = fall.get("alternativ_hybrid_erwartet_utc")
        hybrid_ist = None
        hybrid_ok = True
        if hybrid_soll is not None:
            zone = "Europe/Berlin" if label[:10] < SEGMENT_GRENZEN[0] else ZEITZONE
            try:
                hybrid_ist, _ = label_nach_utc(label, zone)
            except (TypeError, ValueError) as ausnahme:
                fehler.append(f"{fid}: Hybridregel {ausnahme}")
            hybrid_ok = hybrid_ist == hybrid_soll
            if not hybrid_ok:
                fehler.append(
                    f"{fid}: Hybridwert {hybrid_ist!r} statt {hybrid_soll!r}"
                )
        ok = (
            utc == soll_utc and offset == soll_offset and segment == soll_segment
            and hybrid_ok
        )
        if not ok and utc is not None:
            fehler.append(
                f"{fid}: ist UTC {utc!r}/Offset {offset!r}/Segment {segment!r}, "
                f"erwartet {soll_utc!r}/{soll_offset!r}/{soll_segment!r}"
            )
        ergebnisse.append({
            "id": fid, "label": label, "utc": utc, "offset_stunden": offset,
            "segment": segment, "hybrid_utc": hybrid_ist,
            "erwartet_utc": soll_utc, "erwartet_offset_stunden": soll_offset,
            "erwartet_segment": soll_segment,
            "hybrid_erwartet_utc": hybrid_soll, "status": "bestanden" if ok else "fehlgeschlagen",
        })
    return {
        "anzahl": len(ergebnisse),
        "bestanden": sum(1 for e in ergebnisse if e["status"] == "bestanden"),
        "fehler": fehler,
        "faelle": ergebnisse,
    }


def pruefe_negativfaelle(katalog: dict[str, Any]) -> dict[str, Any]:
    ergebnisse: list[dict[str, Any]] = []
    fehler: list[str] = []
    for fall in katalog.get("negative_testfaelle", []):
        fid = str(fall.get("id", "?"))
        eingabe = fall.get("eingabe")
        labels = list(eingabe) if isinstance(eingabe, list) else [fall.get("label")]
        art = str(fall.get("art", ""))
        soll_token = NEGATIV_TOKENS.get(art)
        try:
            pruefe_a_labelfolge(labels)
        except (TypeError, ValueError) as ausnahme:
            ok = True
            meldung = str(ausnahme)
        else:
            ok = False
            meldung = "kein Abbruch"
            fehler.append(f"{fid}: erwarteter Abbruch blieb aus")
        if ok and soll_token is not None and soll_token not in meldung:
            ok = False
            fehler.append(
                f"{fid}: falscher Abbruchgrund {meldung!r}, erwartet {soll_token!r}"
            )
        if ok and soll_token is None and art:
            ok = False
            fehler.append(f"{fid}: unbekannte Negativfall-Art {art!r}")
        ergebnisse.append({
            "id": fid, "art": fall.get("art"), "status": "bestanden" if ok else "fehlgeschlagen",
            "meldung": meldung,
        })
    return {
        "anzahl": len(ergebnisse),
        "bestanden": sum(1 for e in ergebnisse if e["status"] == "bestanden"),
        "fehler": fehler,
        "faelle": ergebnisse,
    }


def pruefe_eventfaelle(katalog: dict[str, Any]) -> dict[str, Any]:
    ergebnisse: list[dict[str, Any]] = []
    fehler: list[str] = []
    for fall in katalog.get("event_testfaelle", []):
        fid = str(fall.get("id", "?"))
        event = datetime.strptime(str(fall.get("event_utc")), TS_FORMAT).replace(
            tzinfo=timezone.utc,
        )
        bar_label = str(fall.get("bar_label"))
        try:
            bar_utc_text, _ = label_nach_utc(bar_label, ZEITZONE)
        except ValueError as ausnahme:
            fehler.append(f"{fid}: {ausnahme}")
            ergebnisse.append({"id": fid, "status": "fehlgeschlagen", "meldung": str(ausnahme)})
            continue
        bar_start = datetime.strptime(bar_utc_text, TS_FORMAT).replace(tzinfo=timezone.utc)
        fenster_ende = datetime.strptime(
            str(fall.get("bar_fenster_utc", [None, bar_utc_text])[1]), TS_FORMAT,
        ).replace(tzinfo=timezone.utc)
        treffer_utc = bar_start <= event < fenster_ende
        roh_start = datetime.strptime(bar_label, TS_FORMAT).replace(tzinfo=timezone.utc)
        treffer_roh = roh_start <= event < roh_start + timedelta(hours=1)
        ok = (
            bar_utc_text == fall.get("bar_utc")
            and treffer_utc == fall.get("treffer_mit_utc")
            and treffer_roh == fall.get("treffer_mit_rohlabel")
        )
        if not ok:
            fehler.append(
                f"{fid}: bar_utc {bar_utc_text!r}, Treffer UTC {treffer_utc!r}, "
                f"Treffer Rohlabel {treffer_roh!r} weichen vom Katalog ab"
            )
        ergebnisse.append({
            "id": fid, "bar_label": bar_label, "bar_utc": bar_utc_text,
            "treffer_mit_utc": treffer_utc, "treffer_mit_rohlabel": treffer_roh,
            "status": "bestanden" if ok else "fehlgeschlagen",
        })
    return {
        "anzahl": len(ergebnisse),
        "bestanden": sum(1 for e in ergebnisse if e["status"] == "bestanden"),
        "fehler": fehler,
        "faelle": ergebnisse,
    }


def _quote_ueber_dreifachem_median(gaps: pd.Series) -> float:
    if gaps.empty:
        return 0.0
    median = float(gaps.median())
    if median <= 0:
        return 0.0
    return float((gaps > median * 3).mean()) * 100.0


def pruefe_gruppen(
    katalog: dict[str, Any], vektoren: dict[str, Any], negativ: dict[str, Any],
) -> dict[str, list[str]]:
    """Erzwingt Vollständigkeit und Gruppenzuordnung der Testfälle T01–T05."""
    fehler: dict[str, list[str]] = {
        tid: [] for tid in ("T01", "T02", "T03", "T04", "T05")
    }
    vektor_ids = {
        str(f.get("id")) for f in katalog.get("testfaelle", []) if isinstance(f, dict)
    }
    if vektor_ids != set(VEKTOR_IDS):
        text = (
            f"Vektor-Katalog weicht ab: fehlend {sorted(set(VEKTOR_IDS) - vektor_ids)}, "
            f"unerwartet {sorted(vektor_ids - set(VEKTOR_IDS))}"
        )
        for tid in ("T01", "T02", "T03", "T04"):
            fehler[tid].append(text)
    vektor_faelle = {str(e.get("id")): e for e in vektoren.get("faelle", [])}
    for tid, ids in (
        ("T01", T01_IDS), ("T02", T02_IDS), ("T03", T03_IDS),
    ):
        for fid in ids:
            fall = vektor_faelle.get(fid)
            if fall is None:
                fehler[tid].append(f"Katalogfall {fid} fehlt")
            elif fall.get("status") != "bestanden":
                fehler[tid].append(f"Katalogfall {fid} nicht bestanden")
    hybrid_ids = {
        fid for fid, fall in vektor_faelle.items()
        if fall.get("hybrid_erwartet_utc") is not None
    }
    if hybrid_ids != set(T04_IDS):
        fehler["T04"].append(
            f"Hybridfälle weichen ab: fehlend {sorted(set(T04_IDS) - hybrid_ids)}, "
            f"unerwartet {sorted(hybrid_ids - set(T04_IDS))}"
        )
    for fid in T04_IDS:
        fall = vektor_faelle.get(fid)
        if fall is None:
            fehler["T04"].append(f"Hybridfall {fid} fehlt")
        elif fall.get("hybrid_utc") != fall.get("hybrid_erwartet_utc"):
            fehler["T04"].append(f"Hybridfall {fid} weicht ab")
    negativ_ids = {
        str(f.get("id")) for f in katalog.get("negative_testfaelle", [])
        if isinstance(f, dict)
    }
    if negativ_ids != set(T05_IDS):
        fehler["T05"].append(
            f"Negativ-Katalog weicht ab: fehlend {sorted(set(T05_IDS) - negativ_ids)}, "
            f"unerwartet {sorted(negativ_ids - set(T05_IDS))}"
        )
    neg_faelle = {str(e.get("id")): e for e in negativ.get("faelle", [])}
    for fid in T05_IDS:
        fall = neg_faelle.get(fid)
        if fall is None:
            fehler["T05"].append(f"Negativfall {fid} fehlt")
        elif fall.get("status") != "bestanden":
            fehler["T05"].append(f"Negativfall {fid} nicht bestanden")
    return fehler


def pruefe_kandidatenbindung(
    manifest: dict[str, Any], kandidaten_pfad: Path,
) -> list[str]:
    """Bindet die Manifest-Symbolliste an die gebundene Kandidatenliste."""
    fehler: list[str] = []
    try:
        kandidaten = lade_kandidaten(kandidaten_pfad)
    except SystemExit as ausnahme:
        return [f"Kandidatenbindung: {ausnahme}"]
    manifest_symbole = [
        str(e.get("symbol")) for e in manifest.get("dateien", [])
        if isinstance(e, dict)
    ]
    if sorted(kandidaten) != sorted(manifest_symbole):
        fehler.append(
            "Manifest-Symbole weichen von kandidaten-A.json ab: "
            f"fehlend {sorted(set(kandidaten) - set(manifest_symbole))[:5]}, "
            f"unerwartet {sorted(set(manifest_symbole) - set(kandidaten))[:5]}"
        )
    quelle = manifest.get("quelle", {})
    if quelle.get("dateien") != len(kandidaten):
        fehler.append(
            f"Manifest quelle.dateien {quelle.get('dateien')!r} statt {len(kandidaten)}"
        )
    soll_hash = _text_hash("\n".join(kandidaten) + "\n")
    if quelle.get("symbole_sha256") != soll_hash:
        fehler.append("Manifest quelle.symbole_sha256 weicht von kandidaten-A.json ab")
    return fehler


def _pruefe_db_ledger(db_pfad: Path) -> dict[str, Any]:
    """Liest den DB-Ledger read-only und prüft den belegten EURUSD-M15-Import."""
    info: dict[str, Any] = {"pfad": str(db_pfad), "ok": False, "fehler": []}
    if not db_pfad.is_file():
        info["fehler"].append(f"DB-Ledger fehlt: {db_pfad}")
        return info
    uri = f"file:{quote(db_pfad.resolve().as_posix(), safe='/:')}?mode=ro"
    try:
        con = sqlite3.connect(uri, uri=True, timeout=5)
        con.row_factory = sqlite3.Row
        try:
            importe = [dict(r) for r in con.execute(
                "SELECT symbol, zeitrahmen, zeitzone, kerzen FROM datenimporte"
            ).fetchall()]
            gruppen = [dict(r) for r in con.execute(
                "SELECT symbol, zeitrahmen, COUNT(*) AS anzahl FROM kerzen "
                "GROUP BY symbol, zeitrahmen"
            ).fetchall()]
            kerzen_gesamt = int(con.execute("SELECT COUNT(*) FROM kerzen").fetchone()[0])
        finally:
            con.close()
    except sqlite3.Error as ausnahme:
        info["fehler"].append(f"DB-Ledger nicht lesbar: {ausnahme}")
        return info
    info.update({
        "importe": len(importe),
        "kerzen": kerzen_gesamt,
        "gruppen": gruppen,
        "importe_daten": importe,
    })
    if len(importe) != 1:
        info["fehler"].append(f"datenimporte enthält {len(importe)} statt 1 Zeile")
    else:
        imp = importe[0]
        if imp.get("symbol") != "EURUSD" or imp.get("zeitrahmen") != "M15":
            info["fehler"].append("belegter Import ist nicht EURUSD/M15")
        if imp.get("zeitzone") != "Europe/Athens":
            info["fehler"].append("belegter Import hat nicht zeitzone Europe/Athens")
        if int(imp.get("kerzen") or 0) != 98409:
            info["fehler"].append(f"belegter Import hat {imp.get('kerzen')} statt 98409 Kerzen")
    if kerzen_gesamt != 98409:
        info["fehler"].append(f"kerzen enthält {kerzen_gesamt} statt 98409 Zeilen")
    if len(gruppen) != 1 or (
        gruppen and (gruppen[0].get("symbol") != "EURUSD"
                     or gruppen[0].get("zeitrahmen") != "M15"
                     or int(gruppen[0].get("anzahl") or 0) != 98409)
    ):
        info["fehler"].append("kerzen enthält nicht genau die EURUSD-M15-Reihe")
    if len(importe) == 1 and int(importe[0].get("kerzen") or 0) != kerzen_gesamt:
        info["fehler"].append("kerzen-Zahl weicht vom datenimporte-Ledger ab")
    info["ok"] = not info["fehler"]
    return info


def _pruefe_symbol_abnahme(
    symbol: str, quelle_basis: Path, ziel_basis: Path,
    eintrag: dict[str, Any] | None, cfg: Any, stand: pd.Timestamp,
    frozen_kategorien: dict[str, list[str]], benoetigte_labels: list[str],
) -> dict[str, Any]:
    quelle = quelle_basis / KLASSE / f"{symbol}.csv.gz"
    ziel = ziel_basis / KLASSE / f"{symbol}.csv.gz"
    pruef_fehler: list[str] = []
    bindungs_fehler: list[str] = []
    qualitaet_fehler: list[str] = []
    if eintrag is None:
        bindungs_fehler.append(f"{symbol}: Eintrag fehlt im Manifest")
    if not quelle.is_file():
        raise ValueError(f"{quelle}: Quell-Datei fehlt")
    if not ziel.is_file():
        raise ValueError(f"{ziel}: Ziel-Datei fehlt")
    quelle_sha = _datei_hash(quelle)
    ziel_sha = _datei_hash(ziel)
    if eintrag is not None:
        if eintrag.get("quelle_sha256") != quelle_sha:
            bindungs_fehler.append(f"{symbol}: quelle_sha256 weicht vom Manifest ab")
        if eintrag.get("ziel_sha256") != ziel_sha:
            bindungs_fehler.append(f"{symbol}: ziel_sha256 weicht vom Manifest ab")
        if eintrag.get("ziel_sha256") == eintrag.get("quelle_sha256"):
            bindungs_fehler.append(f"{symbol}: Ziel- und Quell-Hash sind gleich")
    src = _lies_str_csv(quelle)
    tgt = _lies_str_csv(ziel)
    if list(src.columns) != list(SPALTEN):
        raise ValueError(f"{quelle}: Spalten weichen ab")
    if list(tgt.columns) != list(SPALTEN):
        raise ValueError(f"{ziel}: Spalten weichen ab")
    if len(src) != len(tgt):
        pruef_fehler.append(f"{symbol}: Zeilenzahl Quell {len(src)} != Ziel {len(tgt)}")
    if src.empty or tgt.empty:
        raise ValueError(f"{symbol}: leere Reihe")
    labels = src["ts"]
    try:
        src_dt, _utc_naiv, erwartet_utc, offsets = _pruefe_labels_unabhaengig(labels)
    except ValueError as ausnahme:
        raise ValueError(f"{quelle}: {ausnahme}") from ausnahme
    abweichende_ts = int((tgt["ts"] != erwartet_utc).sum())
    if abweichende_ts:
        pruef_fehler.append(f"{symbol}: {abweichende_ts} UTC-Zeitstempel weichen ab")
    tgt_dt = pd.to_datetime(tgt["ts"], format=TS_FORMAT, errors="coerce")
    naT = int(tgt_dt.isna().sum())
    if naT:
        pruef_fehler.append(f"{symbol}: {naT} Ziel-Zeitstempel nicht lesbar")
    label_duplikate = int(labels.duplicated().sum()) + int(tgt["ts"].duplicated().sum())
    if label_duplikate:
        pruef_fehler.append(f"{symbol}: {label_duplikate} doppelte Zeitstempel")
    src_nicht_monoton = int(
        not src_dt.is_monotonic_increasing
        or bool((src_dt.diff().dropna() <= pd.Timedelta(0)).any())
    )
    tgt_nicht_monoton = int(
        not tgt_dt.is_monotonic_increasing
        or bool((tgt_dt.diff().dropna() <= pd.Timedelta(0)).any())
    )
    if src_nicht_monoton or tgt_nicht_monoton:
        pruef_fehler.append(f"{symbol}: Zeitstempel nicht streng aufsteigend")
    sonntagszeilen = int((src_dt.dt.day_of_week == 6).sum())
    zeilen_stunde_0 = int((src_dt.dt.hour == 0).sum())
    if sonntagszeilen or zeilen_stunde_0:
        pruef_fehler.append(f"{symbol}: Sonntag oder Stunde 0 in Quelle")
    if int((~src_dt.dt.hour.between(15, 23)).sum()):
        pruef_fehler.append(f"{symbol}: Quellstunde ausserhalb 15..23")
    datumswechsel = int((src_dt.dt.normalize() != tgt_dt.dt.normalize()).sum())
    wochenwechsel = int((src_dt.dt.day_of_week != tgt_dt.dt.day_of_week).sum())
    jahreswechsel = int((src_dt.dt.year != tgt_dt.dt.year).sum())
    if datumswechsel or wochenwechsel or jahreswechsel:
        pruef_fehler.append(
            f"{symbol}: Datums-/Wochen-/Jahreswechsel "
            f"{datumswechsel}/{wochenwechsel}/{jahreswechsel}"
        )
    rest_gleich = src[list(RUHESPALTEN)].equals(tgt[list(RUHESPALTEN)])
    if not rest_gleich:
        pruef_fehler.append(f"{symbol}: Nicht-ts-Spalten weichen ab")
    rest_hash = _rest_hash(tgt)
    if eintrag is not None and eintrag.get("nicht_ts_sha256") != rest_hash:
        bindungs_fehler.append(f"{symbol}: nicht_ts_sha256 weicht vom Manifest ab")
    if not src["session_break"].isin(["0", "1"]).all():
        pruef_fehler.append(f"{symbol}: session_break ungueltig")
    sb_src = int((src["session_break"] == "1").sum())
    sb_tgt = int((tgt["session_break"] == "1").sum())
    if sb_src != sb_tgt:
        pruef_fehler.append(f"{symbol}: session_break-Anzahl weicht ab")
    eet = int((offsets == 2).sum())
    eest = int((offsets == 3).sum())
    if eet + eest != len(src):
        pruef_fehler.append(f"{symbol}: Offset ausserhalb EET/EEST")
    segmente = _segmentzaehlung(src_dt)
    if segmente != _segmentzaehlung(tgt_dt):
        pruef_fehler.append(f"{symbol}: Segmentzählung Quelle/Ziel weicht ab")
    grenze_naiv = HOLDOUT_GRENZE
    src_vor = src_dt < grenze_naiv
    tgt_vor = tgt_dt < grenze_naiv
    seitenwechsel = int((src_vor != tgt_vor).sum())
    dev_src = int(src_vor.sum())
    dev_tgt = int(tgt_vor.sum())
    if seitenwechsel:
        pruef_fehler.append(f"{symbol}: {seitenwechsel} Holdout-Seitenwechsel")
    fehlende_labels = [
        label for label in benoetigte_labels if not bool((labels == label).any())
    ]
    if fehlende_labels:
        pruef_fehler.append(
            f"{symbol}: Vektorlabel fehlt im Bestand: {', '.join(fehlende_labels)}"
        )
    g_raw = src_dt.diff().dt.total_seconds()
    g_utc = tgt_dt.diff().dt.total_seconds()
    gueltig = g_raw.notna() & g_utc.notna()
    gap_changed = int((gueltig & (g_utc != g_raw)).sum())
    raw_thresholds = {
        key: int((g_raw > stunden * 3600).sum()) for stunden, key in THRESHOLDS
    }
    utc_thresholds = {
        key: int((g_utc > stunden * 3600).sum()) for stunden, key in THRESHOLDS
    }
    ratio_raw = _quote_ueber_dreifachem_median(g_raw.dropna())
    ratio_utc = _quote_ueber_dreifachem_median(g_utc.dropna())
    ratio_changed = int(abs(ratio_utc - ratio_raw) > 1e-12)
    raw_max = float(g_raw.max()) if g_raw.notna().any() else 0.0
    utc_max = float(g_utc.max()) if g_utc.notna().any() else 0.0
    max_changed = int(abs(utc_max - raw_max) > 1e-9)
    max_plus = int(utc_max > raw_max + 1e-9)
    max_minus = int(utc_max < raw_max - 1e-9)
    raw_gaps = g_raw.dropna()
    utc_gaps = g_utc.dropna()
    raw_modus = float(raw_gaps.value_counts().index[0]) if len(raw_gaps) else 0.0
    utc_modus = float(utc_gaps.value_counts().index[0]) if len(utc_gaps) else 0.0
    takt_modus_geaendert = int(raw_modus != utc_modus)

    if eintrag is not None:
        erwartete_metadaten: dict[str, Any] = {
            "klasse": KLASSE,
            "datei": f"{KLASSE}/{symbol}.csv.gz",
            "zeilen": int(len(src)),
            "eet_zeilen": eet,
            "eest_zeilen": eest,
            "segmente": segmente,
            "session_break_1": sb_src,
            "dev_n": int((src_dt < HOLDOUT_GRENZE).sum()),
            "von_label": str(labels.iloc[0]),
            "bis_label": str(labels.iloc[-1]),
            "von_utc": str(erwartet_utc.iloc[0]),
            "bis_utc": str(erwartet_utc.iloc[-1]),
        }
        for feld, wert in erwartete_metadaten.items():
            if eintrag.get(feld) != wert:
                bindungs_fehler.append(
                    f"{symbol}: Manifestfeld {feld} {eintrag.get(feld)!r} "
                    f"statt {wert!r}"
                )

    qual = pd.DataFrame({
        "ts": pd.to_datetime(tgt["ts"], format=TS_FORMAT, utc=True),
        "open": pd.to_numeric(tgt["open"], errors="coerce"),
        "high": pd.to_numeric(tgt["high"], errors="coerce"),
        "low": pd.to_numeric(tgt["low"], errors="coerce"),
        "close": pd.to_numeric(tgt["close"], errors="coerce"),
        "volume": pd.to_numeric(tgt["tick_volume"], errors="coerce"),
    })
    q = pruefe_daten(qual, symbol, cfg, timeframe="H1", jetzt=stand)
    kategorien = sorted({warnungskategorie(w) for w in q.warnungen})
    frozen = frozen_kategorien.get(symbol)
    kategorien_gleich = frozen is not None and kategorien == frozen
    if not kategorien_gleich:
        qualitaet_fehler.append(
            f"{symbol}: Warnungskategorien {kategorien!r} statt {frozen!r}"
        )
    if not q.ok or q.fehler:
        qualitaet_fehler.append(f"{symbol}: pruefe_daten Fehler: {q.fehler}")
    stale = "veraltet" in kategorien
    luecken = "luecken" in kategorien
    age_raw = None
    age_utc = None
    if stale:
        src_letzte = src_dt.iloc[-1].tz_localize("UTC")
        tgt_letzte = tgt_dt.iloc[-1].tz_localize("UTC")
        age_raw = float((stand - src_letzte).total_seconds() / 3600.0)
        age_utc = float((stand - tgt_letzte).total_seconds() / 3600.0)
    return {
        "symbol": symbol,
        "zeilen": int(len(src)),
        "eet_zeilen": eet,
        "eest_zeilen": eest,
        "segmente": segmente,
        "session_break_1": sb_src,
        "session_break_abweichung": int(sb_src != sb_tgt),
        "nicht_ts_abweichung": int(not rest_gleich),
        "ts_abweichung": abweichende_ts,
        "naT": naT,
        "duplikate": label_duplikate,
        "nicht_monotone_reihen": src_nicht_monoton + tgt_nicht_monoton,
        "sonntagszeilen": sonntagszeilen,
        "zeilen_stunde_0": zeilen_stunde_0,
        "datumswechsel": datumswechsel,
        "wochenwechsel": wochenwechsel,
        "jahreswechsel": jahreswechsel,
        "seitenwechsel": seitenwechsel,
        "dev_src": dev_src,
        "dev_tgt": dev_tgt,
        "gap_changed": gap_changed,
        "raw_thresholds": raw_thresholds,
        "utc_thresholds": utc_thresholds,
        "ratio_changed": ratio_changed,
        "max_changed": max_changed,
        "max_plus": max_plus,
        "max_minus": max_minus,
        "takt_modus_geaendert": takt_modus_geaendert,
        "qualitaet": {
            "ok": bool(q.ok),
            "fehler": list(q.fehler),
            "warnungen": list(q.warnungen),
            "kategorien": kategorien,
            "kategorien_gleich": kategorien_gleich,
            "stale": stale,
            "luecken": luecken,
            "age_raw": age_raw,
            "age_utc": age_utc,
        },
        "pruef_fehler": pruef_fehler,
        "bindungs_fehler": bindungs_fehler,
        "qualitaet_fehler": qualitaet_fehler,
        "fund_labels": [label for label in benoetigte_labels if label not in fehlende_labels],
    }


def _abnahme_chunk(
    symbole: list[str], quelle_basis: Path, ziel_basis: Path,
    eintraege: dict[str, dict[str, Any]], cfg: Any, stand_iso: str,
    frozen_kategorien: dict[str, list[str]], benoetigte: dict[str, list[str]],
) -> list[dict[str, Any]]:
    stand_ts = pd.Timestamp(stand_iso)
    ergebnisse: list[dict[str, Any]] = []
    for symbol in symbole:
        try:
            ergebnisse.append(_pruefe_symbol_abnahme(
                symbol, quelle_basis, ziel_basis, eintraege.get(symbol),
                cfg, stand_ts, frozen_kategorien, benoetigte.get(symbol, []),
            ))
        except (OSError, ValueError, KeyError, TypeError, pd.errors.ParserError) as ausnahme:
            ergebnisse.append({
                "symbol": symbol,
                "fatal": f"{symbol}: {ausnahme}",
                "pruef_fehler": [f"{symbol}: {ausnahme}"],
                "bindungs_fehler": [],
                "qualitaet_fehler": [],
                "qualitaet": {
                    "ok": False, "fehler": [str(ausnahme)], "warnungen": [],
                    "kategorien": [], "kategorien_gleich": False,
                    "stale": False, "luecken": False,
                    "age_raw": None, "age_utc": None,
                },
                "fund_labels": [],
            })
    return ergebnisse


def _trage(test_fehler: dict[str, list[str]], tid: str, texte: Sequence[str]) -> None:
    test_fehler[tid].extend(texte)


def _erwarte(
    test_fehler: dict[str, list[str]], tid: str, name: str, ist: Any, soll: Any,
    *, toleranz: float | None = None,
) -> None:
    if soll is None:
        test_fehler[tid].append(f"{name}: Katalogwert fehlt")
        return
    if toleranz is not None and isinstance(ist, (int, float)) and isinstance(soll, (int, float)):
        ok = abs(float(ist) - float(soll)) <= toleranz
    else:
        ok = ist == soll
    if not ok:
        test_fehler[tid].append(f"{name}: ist {ist!r}, erwartet {soll!r}")


def _erwarte_dict(
    test_fehler: dict[str, list[str]], tid: str, name: str,
    ist: dict[str, Any], soll: Any,
) -> None:
    if not isinstance(soll, dict):
        test_fehler[tid].append(f"{name}: Katalogwert fehlt")
        return
    for key in sorted(set(soll) | set(ist)):
        _erwarte(test_fehler, tid, f"{name}.{key}", ist.get(key), soll.get(key))


def _manifest_summen_aus_bericht(manifest: dict[str, Any], summen: dict[str, Any]) -> list[str]:
    fehler: list[str] = []
    msum = manifest.get("summen", {})
    for key in ("dateien", "zeilen", "eet_zeilen", "eest_zeilen",
                "session_break_1_zeilen", "dev_n"):
        if msum.get(key) != summen.get(key):
            fehler.append(
                f"Manifest summen.{key} {msum.get(key)!r} statt {summen.get(key)!r}"
            )
    if msum.get("segmente") != summen.get("segmente"):
        fehler.append(
            f"Manifest summen.segmente {msum.get('segmente')!r} statt "
            f"{summen.get('segmente')!r}"
        )
    if manifest.get("ziel", {}).get("sha256_gesamt") != summen.get("ziel_gesamt"):
        fehler.append("Manifest ziel.sha256_gesamt weicht ab")
    if manifest.get("quelle", {}).get("sha256_gesamt") != summen.get("quelle_gesamt"):
        fehler.append("Manifest quelle.sha256_gesamt weicht ab")
    return fehler


def pruefe_abnahme(
    quelle_basis: Path, ziel_basis: Path, katalog_pfad: Path, *,
    manifest_pfad: Path | None = None, qualitaet_pfad: Path | None = None,
    config_pfad: Path | None = None, kandidaten_pfad: Path | None = None,
    db_pfad: Path | None = None, stand: str | pd.Timestamp | None = None,
    arbeiter: int = 1,
) -> dict[str, Any]:
    """Führt die Abnahmetests T01–T10 aus dem Testfallkatalog aus."""
    manifest_datei = manifest_pfad or (ziel_basis / MANIFEST_NAME)
    qualitaet_datei = qualitaet_pfad or Path(STANDARD_QUALITAET)
    config_datei = config_pfad or Path(STANDARD_CONFIG)
    db_datei = db_pfad or Path("orakel.db")
    katalog = lade_katalog(katalog_pfad)
    manifest = _lies_json(manifest_datei)
    if kandidaten_pfad is None:
        kandidaten_text = manifest.get("quelle", {}).get("kandidaten")
        kandidaten_datei = Path(kandidaten_text) if kandidaten_text else None
    else:
        kandidaten_datei = kandidaten_pfad
    qualitaet = lade_qualitaet(qualitaet_datei)
    qualitaet_sha = _datei_hash(qualitaet_datei)
    config_sha_vorher = _datei_hash(config_datei)
    if stand is None:
        stand_ts = pd.Timestamp(qualitaet.get("pruefzeitpunkt", STANDARD_STAND))
    else:
        stand_ts = pd.Timestamp(stand)
    stand_ts = (
        stand_ts.tz_localize("UTC") if stand_ts.tzinfo is None else stand_ts.tz_convert("UTC")
    )
    cfg = load_config(config_datei).fuer_zeitrahmen("H1")

    test_fehler: dict[str, list[str]] = {tid: [] for tid in TEST_IDS}
    details: dict[str, dict[str, Any]] = {tid: {} for tid in TEST_IDS}
    details["T09"]["event"] = pruefe_eventfaelle(katalog)

    # T01–T05: Vektoren, Hybridoption, negative Fälle (strikt gruppiert).
    vektoren = pruefe_testvektoren(katalog)
    negativ = pruefe_negativfaelle(katalog)
    gruppen_fehler = pruefe_gruppen(katalog, vektoren, negativ)
    details["T01"]["vektoren"] = {
        "anzahl": vektoren["anzahl"], "bestanden": vektoren["bestanden"],
        "gruppe": list(T01_IDS),
    }
    details["T02"]["vektoren"] = {
        "anzahl": vektoren["anzahl"], "bestanden": vektoren["bestanden"],
        "gruppe": list(T02_IDS),
    }
    details["T03"]["vektoren"] = {
        "anzahl": vektoren["anzahl"], "bestanden": vektoren["bestanden"],
        "gruppe": list(T03_IDS),
    }
    _trage(test_fehler, "T01", vektoren["fehler"])
    _trage(test_fehler, "T01", gruppen_fehler["T01"])
    _trage(test_fehler, "T02", vektoren["fehler"])
    _trage(test_fehler, "T02", gruppen_fehler["T02"])
    _trage(test_fehler, "T03", vektoren["fehler"])
    _trage(test_fehler, "T03", gruppen_fehler["T03"])
    hybrid = [
        e for e in vektoren["faelle"]
        if e.get("hybrid_erwartet_utc") is not None
    ]
    details["T04"]["faelle"] = len(hybrid)
    details["T04"]["bestanden"] = sum(
        1 for e in hybrid if e.get("hybrid_utc") == e.get("hybrid_erwartet_utc")
    )
    _trage(test_fehler, "T04", vektoren["fehler"])
    _trage(test_fehler, "T04", gruppen_fehler["T04"])
    details["T05"]["anzahl"] = negativ["anzahl"]
    details["T05"]["bestanden"] = negativ["bestanden"]
    _trage(test_fehler, "T05", negativ["fehler"])
    _trage(test_fehler, "T05", gruppen_fehler["T05"])

    froze = {str(e["symbol"]): e for e in qualitaet.get("kandidaten", [])
             if isinstance(e, dict) and e.get("symbol")}
    frozen_kategorien = {
        symbol: sorted({warnungskategorie(w) for w in e.get("warnungen", [])})
        for symbol, e in froze.items()
    }
    frozen_ok = {symbol: bool(e.get("ok")) for symbol, e in froze.items()}
    manifest_eintraege = {
        str(e.get("symbol")): e for e in manifest.get("dateien", [])
        if isinstance(e, dict)
    }
    symbole = sorted(manifest_eintraege)
    benoetigte: dict[str, list[str]] = {}
    for fall in katalog.get("testfaelle", []):
        if fall.get("im_bestand"):
            benoetigte.setdefault(str(fall["beispiel_symbol"]), []).append(str(fall["label"]))

    stand_iso = str(stand_ts.strftime(TS_FORMAT))
    if arbeiter <= 1 or len(symbole) <= 1:
        ergebnisse = []
        for nummer, symbol in enumerate(symbole, start=1):
            ergebnisse.extend(_abnahme_chunk(
                [symbol], quelle_basis, ziel_basis, manifest_eintraege, cfg,
                stand_iso, frozen_kategorien, benoetigte,
            ))
            if nummer % 100 == 0 or nummer == len(symbole):
                print(f"{nummer} von {len(symbole)} A-Reihen abgenommen …", flush=True)
    else:
        groesse = 25
        chunks = [symbole[i:i + groesse] for i in range(0, len(symbole), groesse)]
        ergebnisse = []
        fertig = 0
        with ProcessPoolExecutor(max_workers=min(arbeiter, len(chunks))) as pool:
            futures = {
                pool.submit(
                    _abnahme_chunk, chunk, quelle_basis, ziel_basis,
                    manifest_eintraege, cfg, stand_iso, frozen_kategorien, benoetigte,
                ): chunk
                for chunk in chunks
            }
            try:
                for future in as_completed(futures):
                    ergebnisse.extend(future.result())
                    fertig += len(futures[future])
                    print(
                        f"{fertig} von {len(symbole)} A-Reihen abgenommen …",
                        flush=True,
                    )
            except BaseException:
                for offen in futures:
                    offen.cancel()
                raise
    gesamt: dict[str, Any] = {
        "dateien": 0, "zeilen": 0, "eet_zeilen": 0, "eest_zeilen": 0,
        "session_break_1_zeilen": 0, "session_break_abweichungen": 0,
        "nicht_ts_abweichungen": 0, "ts_abweichungen": 0, "naT": 0,
        "duplikate": 0, "nicht_monotone_reihen": 0, "datumswechsel": 0,
        "wochenwechsel": 0, "jahreswechsel": 0, "sonntagszeilen": 0,
        "zeilen_stunde_0": 0, "seitenwechsel": 0, "dev_n_src": 0, "dev_n_tgt": 0,
        "gap_einzel_aenderungen": 0, "ratio_geaenderte_dateien": 0,
        "max_gap_geaenderte_symbole": 0, "max_gap_groesser": 0,
        "max_gap_kleiner": 0,
        "segmente": {name: 0 for name in SEGMENTE},
        "raw_thresholds": {key: 0 for _, key in THRESHOLDS},
        "utc_thresholds": {key: 0 for _, key in THRESHOLDS},
        "qualitaet": {
            "ok": 0, "fehler": 0, "mit_luecken": 0, "mit_stale": 0,
            "kategorien_abweichungen": 0, "statuswechsel": 0,
            "takt_modus_geaendert": 0, "stale_raw": [], "stale_utc": [],
            "stale_set": set(),
        },
    }
    gefundene_labels: dict[str, set[str]] = {}
    for r in ergebnisse:
        symbol = str(r.get("symbol", "?"))
        _trage(test_fehler, "T06", r.get("pruef_fehler", []))
        _trage(test_fehler, "T10", r.get("bindungs_fehler", []))
        _trage(test_fehler, "T07", r.get("qualitaet_fehler", []))
        for label in r.get("fund_labels", []):
            gefundene_labels.setdefault(symbol, set()).add(label)
        if "zeilen" not in r:
            continue
        gesamt["dateien"] += 1
        gesamt["zeilen"] += int(r["zeilen"])
        gesamt["eet_zeilen"] += int(r["eet_zeilen"])
        gesamt["eest_zeilen"] += int(r["eest_zeilen"])
        gesamt["session_break_1_zeilen"] += int(r["session_break_1"])
        gesamt["session_break_abweichungen"] += int(r["session_break_abweichung"])
        gesamt["nicht_ts_abweichungen"] += int(r["nicht_ts_abweichung"])
        gesamt["ts_abweichungen"] += int(r["ts_abweichung"])
        gesamt["naT"] += int(r["naT"])
        gesamt["duplikate"] += int(r["duplikate"])
        gesamt["nicht_monotone_reihen"] += int(r["nicht_monotone_reihen"])
        gesamt["datumswechsel"] += int(r["datumswechsel"])
        gesamt["wochenwechsel"] += int(r["wochenwechsel"])
        gesamt["jahreswechsel"] += int(r["jahreswechsel"])
        gesamt["sonntagszeilen"] += int(r["sonntagszeilen"])
        gesamt["zeilen_stunde_0"] += int(r["zeilen_stunde_0"])
        gesamt["seitenwechsel"] += int(r["seitenwechsel"])
        gesamt["dev_n_src"] += int(r["dev_src"])
        gesamt["dev_n_tgt"] += int(r["dev_tgt"])
        gesamt["gap_einzel_aenderungen"] += int(r["gap_changed"])
        gesamt["ratio_geaenderte_dateien"] += int(r["ratio_changed"])
        gesamt["max_gap_geaenderte_symbole"] += int(r["max_changed"])
        gesamt["max_gap_groesser"] += int(r["max_plus"])
        gesamt["max_gap_kleiner"] += int(r["max_minus"])
        for name in SEGMENTE:
            gesamt["segmente"][name] += int(r["segmente"][name])
        for key in gesamt["raw_thresholds"]:
            gesamt["raw_thresholds"][key] += int(r["raw_thresholds"][key])
            gesamt["utc_thresholds"][key] += int(r["utc_thresholds"][key])
        q = r["qualitaet"]
        gesamt["qualitaet"]["ok"] += int(bool(q.get("ok")))
        gesamt["qualitaet"]["fehler"] += len(q.get("fehler", []))
        gesamt["qualitaet"]["mit_luecken"] += int(bool(q.get("luecken")))
        gesamt["qualitaet"]["mit_stale"] += int(bool(q.get("stale")))
        if not q.get("kategorien_gleich"):
            gesamt["qualitaet"]["kategorien_abweichungen"] += 1
        if bool(q.get("ok")) != frozen_ok.get(symbol):
            gesamt["qualitaet"]["statuswechsel"] += 1
        gesamt["qualitaet"]["takt_modus_geaendert"] += int(
            r.get("takt_modus_geaendert", 0)
        )
        if q.get("stale"):
            gesamt["qualitaet"]["stale_set"].add(symbol)
            if q.get("age_raw") is not None:
                gesamt["qualitaet"]["stale_raw"].append(float(q["age_raw"]))
            if q.get("age_utc") is not None:
                gesamt["qualitaet"]["stale_utc"].append(float(q["age_utc"]))
    for symbol, labels in benoetigte.items():
        fehlend = sorted(set(labels) - gefundene_labels.get(symbol, set()))
        if fehlend:
            _trage(test_fehler, "T01", [
                f"Beispielsymbol {symbol}: Vektorlabel fehlt: {', '.join(fehlend)}"
            ])
    stale_utc = gesamt["qualitaet"]["stale_set"]
    stale_raw = {
        symbol for symbol, cats in frozen_kategorien.items() if "veraltet" in cats
    }
    luecken_raw = sum(1 for cats in frozen_kategorien.values() if "luecken" in cats)
    luecken_utc = gesamt["qualitaet"]["mit_luecken"]
    stale_gleich = stale_utc == stale_raw
    if not stale_gleich:
        _trage(test_fehler, "T07", [
            f"Stale-Set weicht ab: neu {sorted(stale_utc - stale_raw)}, "
            f"verloren {sorted(stale_raw - stale_utc)}"
        ])
    stale_raw_alter = gesamt["qualitaet"]["stale_raw"]
    stale_utc_alter = gesamt["qualitaet"]["stale_utc"]
    stale_raw_min = min(stale_raw_alter) if stale_raw_alter else None
    stale_raw_max = max(stale_raw_alter) if stale_raw_alter else None
    stale_utc_min = min(stale_utc_alter) if stale_utc_alter else None
    stale_utc_max = max(stale_utc_alter) if stale_utc_alter else None

    inv = katalog["invarianten"]
    # T06: Vollscan-Invarianten.
    summen = {
        "dateien": gesamt["dateien"],
        "zeilen": gesamt["zeilen"],
        "eet_zeilen": gesamt["eet_zeilen"],
        "eest_zeilen": gesamt["eest_zeilen"],
        "session_break_1_zeilen": gesamt["session_break_1_zeilen"],
        "dev_n": gesamt["dev_n_tgt"],
        "segmente": {
            "neu": gesamt["segmente"]["N"],
            "altbestand": gesamt["segmente"]["O-pre"] + gesamt["segmente"]["O-post"],
            "alt_pre_2014": gesamt["segmente"]["O-pre"],
            "alt_post_2014": gesamt["segmente"]["O-post"],
            "alt_pre_2014_dateien": sum(
                1 for r in ergebnisse
                if isinstance(r.get("segmente"), dict) and int(r["segmente"]["O-pre"]) > 0
            ),
        },
    }
    for name, ist, soll in (
        ("dateien", gesamt["dateien"], inv.get("dateien")),
        ("zeilen", gesamt["zeilen"], inv.get("zeilen")),
        ("eet_zeilen", gesamt["eet_zeilen"], inv.get("eet_zeilen")),
        ("eest_zeilen", gesamt["eest_zeilen"], inv.get("eest_zeilen")),
        ("naT", gesamt["naT"], inv.get("naT")),
        ("duplikate", gesamt["duplikate"], inv.get("duplikate")),
        ("nicht_monotone_reihen", gesamt["nicht_monotone_reihen"],
         inv.get("nicht_monotone_reihen")),
        ("datumswechsel", gesamt["datumswechsel"], inv.get("datumswechsel")),
        ("wochenwechsel", gesamt["wochenwechsel"], inv.get("wochenwechsel")),
        ("jahreswechsel", gesamt["jahreswechsel"], inv.get("jahreswechsel")),
        ("sonntagszeilen", gesamt["sonntagszeilen"], inv.get("sonntagszeilen")),
        ("zeilen_stunde_0", gesamt["zeilen_stunde_0"], inv.get("zeilen_stunde_0")),
        ("session_break_1_zeilen", gesamt["session_break_1_zeilen"],
         inv.get("session_break_1_zeilen")),
        ("session_break_abweichungen", gesamt["session_break_abweichungen"],
         inv.get("session_break_abweichungen")),
        ("session_breaks_summen_unveraendert",
         gesamt["session_break_abweichungen"] == 0,
         inv.get("session_breaks_summen_unveraendert")),
        ("nicht_ts_abweichungen", gesamt["nicht_ts_abweichungen"], 0),
        ("ts_abweichungen", gesamt["ts_abweichungen"], 0),
    ):
        _erwarte(test_fehler, "T06", name, ist, soll)
    _erwarte_dict(test_fehler, "T06", "segmente", summen["segmente"], inv.get("segmente"))
    # T08: Holdout-Grenze strukturell.
    holdout = inv.get("holdout", {})
    _erwarte(test_fehler, "T08", "seitenwechsel", gesamt["seitenwechsel"],
             holdout.get("seitenwechsel"))
    _erwarte(test_fehler, "T08", "dev_n_roh", gesamt["dev_n_src"],
             holdout.get("dev_n_roh"))
    _erwarte(test_fehler, "T08", "dev_n_utc", gesamt["dev_n_tgt"],
             holdout.get("dev_n_utc_erwartet"))
    details["T08"] = {
        "seitenwechsel": gesamt["seitenwechsel"],
        "dev_n_roh": gesamt["dev_n_src"],
        "dev_n_utc": gesamt["dev_n_tgt"],
        "hinweis": (
            "Indexordnung und Holdout-Grenze strukturell geprüft; "
            "Strategien nicht neu gerechnet (ABGELEITET)."
        ),
    }

    # T07: Gap- und Qualitätsvergleich.
    qual = inv.get("qualitaet", {})
    for name, ist, soll in (
        ("gap_einzel_aenderungen", gesamt["gap_einzel_aenderungen"],
         inv.get("gap_einzel_aenderungen")),
        ("gap_verhaeltnis_ueber_3x_median_dateien_geaendert",
         gesamt["ratio_geaenderte_dateien"],
         inv.get("gap_verhaeltnis_ueber_3x_median_dateien_geaendert")),
        ("max_gap_geaenderte_symbole", gesamt["max_gap_geaenderte_symbole"],
         inv.get("max_gap_geaenderte_symbole")),
        ("max_gap_groesser", gesamt["max_gap_groesser"], inv.get("max_gap_groesser")),
        ("max_gap_kleiner", gesamt["max_gap_kleiner"], inv.get("max_gap_kleiner")),
        ("qualitaet.fehler", gesamt["qualitaet"]["fehler"], qual.get("fehler")),
        ("qualitaet.ok", gesamt["qualitaet"]["ok"], qual.get("ok")),
        ("qualitaet.lueckenwarnungen_roh", luecken_raw,
         qual.get("lueckenwarnungen_roh")),
        ("qualitaet.lueckenwarnungen_utc", luecken_utc,
         qual.get("lueckenwarnungen_utc_erwartet")),
        ("qualitaet.statuswechsel", gesamt["qualitaet"]["statuswechsel"],
         qual.get("statuswechsel")),
        ("qualitaet.takt_modus_geaendert", gesamt["qualitaet"]["takt_modus_geaendert"],
         qual.get("takt_modus_geaendert")),
        ("qualitaet.kategorien_abweichungen",
         gesamt["qualitaet"]["kategorien_abweichungen"], 0),
        ("qualitaet.stale_zeilen", gesamt["qualitaet"]["mit_stale"],
         qual.get("stale_zeilen")),
        ("qualitaet.stale_set_gleich", stale_gleich, qual.get("stale_set_gleich")),
    ):
        _erwarte(test_fehler, "T07", name, ist, soll)
    _erwarte_dict(test_fehler, "T07", "gap_schwellen_roh",
                  gesamt["raw_thresholds"], inv.get("gap_schwellen_roh"))
    _erwarte_dict(test_fehler, "T07", "gap_schwellen_utc",
                  gesamt["utc_thresholds"], inv.get("gap_schwellen_utc_erwartet"))
    soll_alt_raw = qual.get("stale_alter_roh_stunden")
    soll_alt_utc = qual.get("stale_alter_utc_erwartet_stunden")
    if isinstance(soll_alt_raw, list) and len(soll_alt_raw) == 2:
        _erwarte(test_fehler, "T07", "stale_alter_roh_min", stale_raw_min,
                 soll_alt_raw[0], toleranz=1e-6)
        _erwarte(test_fehler, "T07", "stale_alter_roh_max", stale_raw_max,
                 soll_alt_raw[1], toleranz=1e-6)
    else:
        _trage(test_fehler, "T07", ["stale_alter_roh_stunden: Katalogwert fehlt"])
    if isinstance(soll_alt_utc, list) and len(soll_alt_utc) == 2:
        _erwarte(test_fehler, "T07", "stale_alter_utc_min", stale_utc_min,
                 soll_alt_utc[0], toleranz=1e-6)
        _erwarte(test_fehler, "T07", "stale_alter_utc_max", stale_utc_max,
                 soll_alt_utc[1], toleranz=1e-6)
    else:
        _trage(test_fehler, "T07", ["stale_alter_utc_erwartet_stunden: Katalogwert fehlt"])
    details["T07"] = {
        "gap_einzel_aenderungen": gesamt["gap_einzel_aenderungen"],
        "gap_schwellen_roh": gesamt["raw_thresholds"],
        "gap_schwellen_utc": gesamt["utc_thresholds"],
        "max_gap_geaenderte_symbole": gesamt["max_gap_geaenderte_symbole"],
        "max_gap_groesser": gesamt["max_gap_groesser"],
        "max_gap_kleiner": gesamt["max_gap_kleiner"],
        "lueckenwarnungen_roh": luecken_raw,
        "lueckenwarnungen_utc": luecken_utc,
        "stale_zeilen": gesamt["qualitaet"]["mit_stale"],
        "stale_set_gleich": stale_gleich,
        "stale_alter_roh_stunden": [stale_raw_min, stale_raw_max],
        "stale_alter_utc_stunden": [stale_utc_min, stale_utc_max],
        "qualitaet_ok": gesamt["qualitaet"]["ok"],
        "qualitaet_fehler": gesamt["qualitaet"]["fehler"],
    }

    # T09: Event-Test aus Katalog und DB-Ledger (read-only).
    event = details["T09"]["event"]
    if event["anzahl"] != 1:
        _trage(test_fehler, "T09", [
            f"Event-Testanzahl {event['anzahl']} statt 1"
        ])
    if event["bestanden"] != 1:
        _trage(test_fehler, "T09", ["Event-Test nicht bestanden"])
    _trage(test_fehler, "T09", event["fehler"])
    db = _pruefe_db_ledger(db_datei)
    details["T09"]["db"] = {
        "ok": db["ok"], "importe": db.get("importe"),
        "kerzen": db.get("kerzen"), "gruppen": db.get("gruppen"),
    }
    _trage(test_fehler, "T09", db["fehler"])
    details["T09"]["event_status"] = (
        "bestanden" if not event["fehler"] and event["bestanden"] == 1
        else "fehlgeschlagen"
    )
    details["T09"]["db_status"] = "bestanden" if db["ok"] else "fehlgeschlagen"
    details["T09"]["hinweis"] = (
        "Event-Join synthetisch geprüft; DB-Ledger read-only geprüft "
        "(genau ein EURUSD-M15-Import mit 98.409 Kerzen und zeitzone Europe/Athens)."
    )

    # T10: Bindings, Manifest und unveränderte Altbindung.
    ziel_gesamt = _aggregat_hash(
        [e for e in manifest.get("dateien", []) if isinstance(e, dict)], "ziel_sha256",
    )
    quelle_gesamt = _aggregat_hash(
        [e for e in manifest.get("dateien", []) if isinstance(e, dict)], "quelle_sha256",
    )
    summen_mit_hash = dict(summen)
    summen_mit_hash["ziel_gesamt"] = ziel_gesamt
    summen_mit_hash["quelle_gesamt"] = quelle_gesamt
    manifest_fehler: list[str] = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        manifest_fehler.append(f"Manifest-Schema {manifest.get('schema')!r} unerwartet")
    if manifest.get("regel", {}).get("zeitzone") != ZEITZONE:
        manifest_fehler.append("Manifest zeitzone ist nicht Europe/Athens")
    if manifest.get("regel", {}).get("offsets_stunden") != {"EET": 2, "EEST": 3}:
        manifest_fehler.append("Manifest Offsets weichen ab")
    if not manifest.get("regel", {}).get("tzdata_version"):
        manifest_fehler.append("Manifest tzdata_version fehlt")
    status = manifest.get("status", {})
    if status.get("altbestand_vor_2014_unverified") is not True:
        manifest_fehler.append("Manifest kennzeichnet O-pre nicht als unverified")
    if status.get("nutzung_utc_sensitiv_o_pre") != "gesperrt_bis_freigabe":
        manifest_fehler.append("Manifest sperrt UTC-empfindliche O-pre-Nutzung nicht")
    o_pre_manifest = {
        str(e.get("id")): e for e in manifest.get("segmente", []) if isinstance(e, dict)
    }.get("O-pre", {})
    if o_pre_manifest.get("status") != "UNVERIFIED":
        manifest_fehler.append("Manifest-Segment O-pre ist nicht UNVERIFIED")
    if len(manifest.get("dateien", [])) != summen["dateien"]:
        manifest_fehler.append("Manifest-Dateiliste passt nicht zur Dateizahl")
    manifest_fehler += _manifest_summen_aus_bericht(manifest, summen_mit_hash)
    if len({str(e.get("symbol")) for e in manifest.get("dateien", [])}) != len(
        manifest.get("dateien", [])
    ):
        manifest_fehler.append("Manifest enthält doppelte Symbole")
    if sorted(manifest_eintraege) != [str(e.get("symbol")) for e in manifest.get("dateien", [])]:
        manifest_fehler.append("Manifest-Symbolreihenfolge nicht sortiert")
    qualitaet_soll = katalog.get("quelle", {}).get("sha256_qualitaet_a")
    if qualitaet_soll is not None and qualitaet_sha != qualitaet_soll:
        manifest_fehler.append(
            f"qualitaet-A.json-Hash {qualitaet_sha} statt {qualitaet_soll}"
        )
    if manifest.get("quelle", {}).get("qualitaet_bindung_sha256") != qualitaet_sha:
        manifest_fehler.append("Manifest bindet einen anderen qualitaet-A.json-Hash")
    if _datei_hash(config_datei) != config_sha_vorher:
        manifest_fehler.append("config.toml hat sich während der Abnahme geändert")
    erwartete_dateien = inv.get("dateien")
    if erwartete_dateien is not None and len(symbole) != erwartete_dateien:
        manifest_fehler.append(
            f"Manifest enthält {len(symbole)} Symbole statt {erwartete_dateien}"
        )
    kandidaten_fehler: list[str] = []
    if kandidaten_datei is None:
        kandidaten_fehler.append("Kandidatenpfad fehlt im Manifest")
    else:
        kandidaten_fehler = pruefe_kandidatenbindung(manifest, kandidaten_datei)
    manifest_fehler += kandidaten_fehler
    _trage(test_fehler, "T10", manifest_fehler)
    details["T10"] = {
        "qualitaet_sha256": qualitaet_sha,
        "qualitaet_bindung_gleich": qualitaet_soll is None or qualitaet_sha == qualitaet_soll,
        "manifest_dateien": len(manifest.get("dateien", [])),
        "kandidaten_gebunden": not kandidaten_fehler,
        "ziel_sha256_gesamt": ziel_gesamt,
        "quelle_sha256_gesamt": quelle_gesamt,
        "config_unveraendert": _datei_hash(config_datei) == config_sha_vorher,
    }
    details["T06"] = {
        "dateien": gesamt["dateien"],
        "zeilen": gesamt["zeilen"],
        "eet_zeilen": gesamt["eet_zeilen"],
        "eest_zeilen": gesamt["eest_zeilen"],
        "segmente": summen["segmente"],
        "session_break_1_zeilen": gesamt["session_break_1_zeilen"],
        "nicht_ts_abweichungen": gesamt["nicht_ts_abweichungen"],
        "naT": gesamt["naT"],
        "duplikate": gesamt["duplikate"],
        "nicht_monotone_reihen": gesamt["nicht_monotone_reihen"],
        "datumswechsel": gesamt["datumswechsel"],
        "wochenwechsel": gesamt["wochenwechsel"],
        "jahreswechsel": gesamt["jahreswechsel"],
    }
    details["T01"]["labels_im_bestand"] = (
        all(
            set(labels) <= gefundene_labels.get(symbol, set())
            for symbol, labels in benoetigte.items()
        )
    )

    tests: list[dict[str, Any]] = []
    for tid in TEST_IDS:
        tests.append({
            "id": tid,
            "status": "bestanden" if not test_fehler[tid] else "fehlgeschlagen",
            "details": details.get(tid, {}),
            "fehler": list(test_fehler[tid]),
        })
    alle_fehler = [f"{t['id']}: {f}" for t in tests for f in t["fehler"]]
    bericht: dict[str, Any] = {
        "schema": ABNAHME_SCHEMA,
        "erstellt_utc": datetime.now(timezone.utc).strftime(TS_FORMAT),
        "stand": str(stand_ts.strftime(TS_FORMAT)),
        "quelle": str(quelle_basis),
        "ziel": str(ziel_basis),
        "katalog": str(katalog_pfad),
        "manifest_sha256": _datei_hash(manifest_datei),
        "status": "bestanden" if not alle_fehler else "fehlgeschlagen",
        "tests": tests,
        "kennzahlen": {
            "dateien": gesamt["dateien"],
            "zeilen": gesamt["zeilen"],
            "eet_zeilen": gesamt["eet_zeilen"],
            "eest_zeilen": gesamt["eest_zeilen"],
            "segmente": summen["segmente"],
            "gap_einzel_aenderungen": gesamt["gap_einzel_aenderungen"],
            "gap_schwellen_roh": gesamt["raw_thresholds"],
            "gap_schwellen_utc": gesamt["utc_thresholds"],
            "max_gap_geaenderte_symbole": gesamt["max_gap_geaenderte_symbole"],
            "max_gap_groesser": gesamt["max_gap_groesser"],
            "max_gap_kleiner": gesamt["max_gap_kleiner"],
            "qualitaet_ok": gesamt["qualitaet"]["ok"],
            "qualitaet_fehler": gesamt["qualitaet"]["fehler"],
            "lueckenwarnungen_roh": luecken_raw,
            "lueckenwarnungen_utc": luecken_utc,
            "stale_zeilen": gesamt["qualitaet"]["mit_stale"],
            "stale_set_gleich": stale_gleich,
            "stale_alter_roh_stunden": [stale_raw_min, stale_raw_max],
            "stale_alter_utc_stunden": [stale_utc_min, stale_utc_max],
            "holdout_seitenwechsel": gesamt["seitenwechsel"],
            "dev_n_roh": gesamt["dev_n_src"],
            "dev_n_utc": gesamt["dev_n_tgt"],
            "vektoren": {
                "anzahl": vektoren["anzahl"], "bestanden": vektoren["bestanden"],
            },
            "negativfaelle": {
                "anzahl": negativ["anzahl"], "bestanden": negativ["bestanden"],
            },
            "eventfaelle": {
                "anzahl": details["T09"]["event"]["anzahl"],
                "bestanden": details["T09"]["event"]["bestanden"],
            },
        },
        "fehler": alle_fehler,
        "hinweis": (
            "Abnahme nach Testfallkatalog. Keine Strategie-, Holdout- oder "
            "Seite-B-Nutzung. O-pre bleibt UNVERIFIED und gesperrt."
        ),
    }
    return bericht


def _test_kurzfassung(bericht: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": bericht["status"],
        "erstellt_utc": bericht["erstellt_utc"],
        "stand": bericht["stand"],
        "schema": bericht["schema"],
        "tests": [{"id": t["id"], "status": t["status"]} for t in bericht["tests"]],
        "kennzahlen": bericht["kennzahlen"],
    }


def _aggregat_aus_dateien(ziel_basis: Path, eintraege: list[dict[str, Any]]) -> str:
    return _aggregat_hash(
        [
            {"symbol": e["symbol"], "ziel_sha256": _datei_hash(
                ziel_basis / KLASSE / f"{e['symbol']}.csv.gz"
            )}
            for e in eintraege
        ],
        "ziel_sha256",
    )


def erzeuge_version(
    quelle_basis: Path, ziel_basis: Path, kandidaten_pfad: Path,
    katalog_pfad: Path, qualitaet_pfad: Path, config_pfad: Path,
    bericht_pfad: Path, *, stand: str | pd.Timestamp | None = None,
    arbeiter: int = 1, db_pfad: Path | None = None,
) -> dict[str, Any]:
    """Erzeugt die neue UTC-Version atomar und führt die Abnahme davor aus."""
    if ziel_basis.exists():
        raise SystemExit(
            f"Zielordner existiert bereits und wird nicht überschrieben: {ziel_basis}"
        )
    symbole = lade_kandidaten(kandidaten_pfad)
    katalog = lade_katalog(katalog_pfad)
    qualitaet_sha = _datei_hash(qualitaet_pfad)
    erwartete_dateien = katalog["invarianten"].get("dateien")
    if erwartete_dateien is not None and len(symbole) != erwartete_dateien:
        raise SystemExit(
            f"Kandidatenliste enthält {len(symbole)} Symbole statt {erwartete_dateien}"
        )
    ziel_basis.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".h1-utc-", dir=str(ziel_basis.parent)))
    veroeffentlicht = False
    try:
        (staging / KLASSE).mkdir(parents=True, exist_ok=True)
        eintraege = _verarbeite_alle(symbole, quelle_basis, staging, arbeiter)
        eintraege.sort(key=lambda e: str(e["symbol"]))
        manifest = baue_manifest(
            eintraege, katalog, quelle_basis=quelle_basis, ziel_basis=ziel_basis,
            kandidaten_pfad=kandidaten_pfad, katalog_pfad=katalog_pfad,
            qualitaet_sha=qualitaet_sha, symbole=symbole,
        )
        _pruefe_build_gegen_katalog(manifest, katalog)
        _schreibe_json_atomar(staging / MANIFEST_NAME, manifest)
        print("Abnahme auf Staging-Ablage startet …", flush=True)
        bericht = pruefe_abnahme(
            quelle_basis, staging, katalog_pfad,
            manifest_pfad=staging / MANIFEST_NAME, qualitaet_pfad=qualitaet_pfad,
            config_pfad=config_pfad, kandidaten_pfad=kandidaten_pfad,
            db_pfad=db_pfad, stand=stand, arbeiter=arbeiter,
        )
        if bericht["status"] != "bestanden":
            _schreibe_json_atomar(bericht_pfad, bericht)
            raise SystemExit(
                "Abnahme fehlgeschlagen: " + "; ".join(bericht["fehler"][:10])
            )
        manifest["tests"] = _test_kurzfassung(bericht)
        _schreibe_json_atomar(staging / MANIFEST_NAME, manifest)
        staging.rename(ziel_basis)
        veroeffentlicht = True
    finally:
        if not veroeffentlicht and staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
    if _aggregat_aus_dateien(ziel_basis, eintraege) != manifest["ziel"]["sha256_gesamt"]:
        shutil.rmtree(ziel_basis, ignore_errors=True)
        raise SystemExit(
            "Veröffentlichte Dateien weichen nach dem Umbenennen vom Manifest ab; "
            "neue Ablage wurde entfernt."
        )
    bericht["ziel"] = str(ziel_basis)
    bericht["manifest_sha256"] = _datei_hash(ziel_basis / MANIFEST_NAME)
    bericht["geprueft_vor_veroeffentlichung"] = True
    bericht["nach_umbenennen_bytegleich"] = True
    _schreibe_json_atomar(bericht_pfad, bericht)
    return bericht


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modus", choices=("erzeugen", "abnahme"), default="erzeugen")
    parser.add_argument("--quelle", default=STANDARD_QUELLE)
    parser.add_argument("--ziel", default=STANDARD_ZIEL)
    parser.add_argument("--kandidaten", default=STANDARD_KANDIDATEN)
    parser.add_argument("--katalog", default=STANDARD_KATALOG)
    parser.add_argument("--qualitaet", default=STANDARD_QUALITAET)
    parser.add_argument("--config", default=STANDARD_CONFIG)
    parser.add_argument("--db", default="orakel.db")
    parser.add_argument("--bericht", default=STANDARD_BERICHT)
    parser.add_argument("--stand", default=None)
    parser.add_argument(
        "--arbeiter", type=int, default=min(6, max(1, os.cpu_count() or 1)),
    )
    args = parser.parse_args(argv)
    quelle = Path(args.quelle)
    ziel = Path(args.ziel)
    katalog = Path(args.katalog)
    if args.modus == "erzeugen":
        if args.arbeiter < 1:
            raise SystemExit("--arbeiter muss mindestens 1 sein")
        bericht = erzeuge_version(
            quelle, ziel, Path(args.kandidaten), katalog, Path(args.qualitaet),
            Path(args.config), Path(args.bericht), stand=args.stand,
            arbeiter=args.arbeiter, db_pfad=Path(args.db),
        )
    else:
        if not ziel.is_dir():
            raise SystemExit(f"Zielordner nicht gefunden: {ziel}")
        if args.arbeiter < 1:
            raise SystemExit("--arbeiter muss mindestens 1 sein")
        bericht = pruefe_abnahme(
            quelle, ziel, katalog, qualitaet_pfad=Path(args.qualitaet),
            config_pfad=Path(args.config), kandidaten_pfad=Path(args.kandidaten),
            db_pfad=Path(args.db), stand=args.stand, arbeiter=args.arbeiter,
        )
        bericht["geprueft_vor_veroeffentlichung"] = False
        bericht["nach_umbenennen_bytegleich"] = False
        _schreibe_json_atomar(Path(args.bericht), bericht)
    print(
        f"Umrechnung A: Status {bericht['status']}; "
        f"T01-T10: {sum(1 for t in bericht['tests'] if t['status'] == 'bestanden')}/"
        f"{len(bericht['tests'])} bestanden; "
        f"Dateien: {bericht['kennzahlen']['dateien']}, "
        f"Zeilen: {bericht['kennzahlen']['zeilen']}, "
        f"Bericht: {args.bericht}",
        flush=True,
    )
    for test in bericht["tests"]:
        print(f"  {test['id']}: {test['status']}", flush=True)
        for fehler in test["fehler"][:5]:
            print(f"    - {fehler}", flush=True)
    return 0 if bericht["status"] == "bestanden" else 1


if __name__ == "__main__":
    raise SystemExit(main())
