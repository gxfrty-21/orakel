"""Prüft die getrennte UTC-Loader-/Konfigurationsumschaltung und den neuen Bericht.

Die Tests bauen eine kleine synthetische UTC-Datenversion mit denselben
Bindungsfeldern wie ``umrechnungsmanifest-A.json`` auf. Sie prüfen, dass
``config.toml`` unberührt bleibt, Seite B nie gelesen wird, O-pre für
UTC-empfindliche Nutzung gesperrt bleibt und der neue Qualitätsbericht getrennt
von ``qualitaet-A.json`` geschrieben und gebunden wird.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import stufe1_a_lauf as lauf  # noqa: E402
import stufe1_datenversion as dv  # noqa: E402
import stufe1_qualitaet as q  # noqa: E402
import stufe1_qualitaet_utc as uq  # noqa: E402
import level_reentry_pruefung as lr  # noqa: E402
import strategiensatz_pruefung as sp  # noqa: E402
import gewinner_belastbarkeit as gb  # noqa: E402
from orakel.config import load_config  # noqa: E402
from orakel.evidenz import config_hash, strategie_version  # noqa: E402
from orakel.kern.data import pruefe_daten  # noqa: E402
from orakel.kern.judge import Urteil  # noqa: E402
from orakel.kern.strategies import strategien  # noqa: E402

STAND = "2024-03-01T00:00:00Z"
ALTER_MUSTER = re.compile(r"Jüngste Kerze\s+([0-9]+(?:\.[0-9]+)?)\s+h alt")


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _fehlende_pfade(rel_pfade: tuple[str, ...]) -> list[str]:
    return [rel for rel in rel_pfade if not (ROOT / rel).exists()]


def _text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _kandidaten_hash(kandidaten: list[dict[str, Any]]) -> str:
    return _text_hash(json.dumps(
        kandidaten, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ))


def _roh_reihe(symbol: str) -> pd.DataFrame:
    """Kleine UTC-Reihe mit Werktagen, Stunden 13–21 UTC und glatten Preisen."""
    zeilen: list[list[str]] = []
    nummer = 0
    basis = 100.0 + (5.0 if symbol.endswith("B") else 0.0)
    for tag in pd.bdate_range("2023-06-01", "2024-02-29"):
        for stunde in range(13, 22):
            ts = (tag + pd.Timedelta(hours=stunde)).strftime("%Y-%m-%dT%H:%M:%SZ")
            close = basis + 2.0 * (nummer % 97) / 97.0 + nummer * 0.001
            open_ = close - 0.05
            high = close + 0.4
            low = close - 0.4
            zeilen.append([
                ts, f"{open_:.3f}", f"{high:.3f}", f"{low:.3f}", f"{close:.3f}",
                "100", "20000", "1", "0",
            ])
            nummer += 1
    return pd.DataFrame(zeilen, columns=list(dv.SPALTEN))


def _erwartete_kennzahlen(
    reihen: dict[str, pd.DataFrame], symbole: list[str], cfg: Any,
) -> dict[str, Any]:
    stand = pd.Timestamp(STAND)
    warnungen: list[str] = []
    stale_alter: list[float] = []
    ok_anzahl = 0
    fehler_anzahl = 0
    for symbol in symbole:
        roh = reihen[symbol]
        df = roh.copy()
        df["ts"] = pd.to_datetime(df["ts"], utc=True)
        for spalte in ("open", "high", "low", "close", "real_volume"):
            df[spalte] = pd.to_numeric(df[spalte])
        df["volume"] = pd.to_numeric(df["tick_volume"])
        q = pruefe_daten(df, symbol, cfg, timeframe="H1", jetzt=stand)
        assert q.ok, q.fehler
        ok_anzahl += int(q.ok)
        fehler_anzahl += len(q.fehler)
        warnungen.extend(q.warnungen)
        for warnung in q.warnungen:
            if "Daten veraltet" in warnung:
                treffer = ALTER_MUSTER.search(warnung)
                if treffer:
                    stale_alter.append(float(treffer.group(1)))
    luecken = sum(1 for w in warnungen if "Lücken im Zeitraster" in w)
    stale_alter.sort()
    return {
        "qualitaet_ok": ok_anzahl,
        "qualitaet_fehler": fehler_anzahl,
        "lueckenwarnungen_utc": luecken,
        "stale_zeilen": len(stale_alter),
        "stale_alter_utc_stunden": (
            [min(stale_alter), max(stale_alter)] if stale_alter else []
        ),
    }


def _schreibe_profil(
    pfad: Path, *, daten_ordner: Path, manifest: Path, manifest_sha: str,
    kandidaten: Path, kandidaten_sha256: str, qualitaet: Path,
    qualitaet_sha256: str,
) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(
        "\n".join([
            'schema = "stufe1-datenversion.v1"',
            'version = "utc"',
            f'daten_ordner = "{daten_ordner.as_posix()}"',
            'klasse = "Nasdaq"',
            f'manifest = "{manifest.as_posix()}"',
            f'manifest_sha256 = "{manifest_sha}"',
            f'kandidaten = "{kandidaten.as_posix()}"',
            f'kandidaten_sha256 = "{kandidaten_sha256}"',
            f'qualitaet = "{qualitaet.as_posix()}"',
            f'qualitaet_sha256 = "{qualitaet_sha256}"',
            'zeitzone = "Europe/Athens"',
            'o_pre_utc_sensitiv = "gesperrt_bis_freigabe"',
            "",
        ]),
        encoding="utf-8",
    )


@pytest.fixture()
def utc_umgebung(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    daten = tmp_path / "h1-utc"
    klasse = daten / "Nasdaq"
    klasse.mkdir(parents=True)
    symbole = ["AAA", "AAB"]
    reihen = {symbol: _roh_reihe(symbol) for symbol in symbole}
    # Seite B erhält absichtlich eine kaputte Datei: Der Lauf darf sie nie lesen.
    (klasse / "BBB.csv.gz").write_bytes(b"kein gueltiges gzip; Seite B")
    for symbol, df in reihen.items():
        df.to_csv(klasse / f"{symbol}.csv.gz", index=False, compression="gzip")

    kandidaten = [
        {"symbol": symbol, "kerzen_dev": 0, "kerzen_holdout": 0,
         "preis_median_usd": 100.0, "umsatz_median_usd": 2_000_000.0}
        for symbol in symbole
    ]
    kandidaten_sha = _kandidaten_hash(kandidaten)
    kandidaten_pfad = tmp_path / "kandidaten-A.json"
    kandidaten_pfad.write_text(
        json.dumps({
            "schema": "stufe1-kandidaten.v1",
            "phase": "universum",
            "stand": STAND,
            "regeln_hash": "1" * 64,
            "daten_hash": "2" * 64,
            "symbolliste_sha256": "3" * 64,
            "kandidaten_sha256": kandidaten_sha,
            "hinweis": "Nur Seite A.",
            "kandidaten": kandidaten,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    cfg = load_config(ROOT / "config.toml").fuer_zeitrahmen("H1")
    erwartete_kennzahlen = _erwartete_kennzahlen(reihen, symbole, cfg)
    eintraege: list[dict[str, Any]] = []
    for symbol in symbole:
        pfad = klasse / f"{symbol}.csv.gz"
        roh = pd.read_csv(pfad, dtype=str, keep_default_na=False)
        ts = roh["ts"]
        dev_n = int((
            pd.to_datetime(ts, utc=True) < pd.Timestamp("2024-01-01", tz="UTC")
        ).sum())
        segmente = {
            "O-pre": int((ts.str.slice(0, 10) < "2014-11-24").sum()),
            "O-post": int((
                (ts.str.slice(0, 10) >= "2014-11-24")
                & (ts.str.slice(0, 10) < "2024-09-03")
            ).sum()),
            "N": int((ts.str.slice(0, 10) >= "2024-09-03").sum()),
        }
        von = pd.Timestamp(ts.iloc[0].replace("Z", ""))
        bis = pd.Timestamp(ts.iloc[-1].replace("Z", ""))
        eintraege.append({
            "symbol": symbol,
            "klasse": "Nasdaq",
            "datei": f"Nasdaq/{symbol}.csv.gz",
            "zeilen": int(len(roh)),
            "quelle_sha256": _text_hash(f"quelle-{symbol}"),
            "ziel_sha256": _sha(pfad),
            "nicht_ts_sha256": dv._rest_hash(roh),
            "eet_zeilen": int(len(roh)),
            "eest_zeilen": 0,
            "segmente": segmente,
            "session_break_1": int((roh["session_break"] == "1").sum()),
            "dev_n": dev_n,
            "von_label": (von + pd.Timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "bis_label": (bis + pd.Timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "von_utc": ts.iloc[0],
            "bis_utc": ts.iloc[-1],
        })

    manifest_pfad = daten / dv.MANIFEST_NAME
    manifest = {
        "schema": dv.MANIFEST_SCHEMA,
        "erstellt_utc": "2026-12-19T00:00:00Z",
        "regel": {
            "zeitzone": "Europe/Athens",
            "offsets_stunden": {"EET": 2, "EEST": 3},
            "tzdata_version": "2026.6",
        },
        "segmente": [
            {"id": "N", "status": "BESTAETIGT",
             "nutzung_utc_sensitiv": "erlaubt_nach_abnahme"},
            {"id": "O-post", "status": "SERVERREGEL_BESTAETIGT_ARCHIVRASTER_STARR",
             "nutzung_utc_sensitiv": "erlaubt_nach_abnahme_mit_flag"},
            {"id": "O-pre", "status": "UNVERIFIED",
             "nutzung_utc_sensitiv": "gesperrt_bis_freigabe"},
        ],
        "status": {
            "altbestand_vor_2014_unverified": True,
            "altbestand_vor_2014_status": "UNVERIFIED",
            "nutzung_utc_sensitiv_o_pre": "gesperrt_bis_freigabe",
            "new_grid_verified": True,
        },
        "dateien": eintraege,
        "quelle": {
            "pfad": "daten/stufe1/prepared/h1",
            "klasse": "Nasdaq",
            "kandidaten": str(kandidaten_pfad),
            "katalog": "artifacts/stufe1-pruefung/umrechnungsplan-A-testfaelle.json",
            "qualitaet_bindung_sha256": "4" * 64,
            "dateien": len(eintraege),
            "zeilen": sum(e["zeilen"] for e in eintraege),
            "sha256_gesamt": dv._aggregat_hash(eintraege, "quelle_sha256"),
            "symbole_sha256": _text_hash("\n".join(symbole) + "\n"),
        },
        "ziel": {
            "pfad": str(daten),
            "klasse": "Nasdaq",
            "dateien": len(eintraege),
            "zeilen": sum(e["zeilen"] for e in eintraege),
            "sha256_gesamt": dv._aggregat_hash(eintraege, "ziel_sha256"),
            "nicht_ts_sha256_gesamt": dv._aggregat_hash(
                eintraege, "nicht_ts_sha256"
            ),
            "von_utc": min(e["von_utc"] for e in eintraege),
            "bis_utc": max(e["bis_utc"] for e in eintraege),
        },
        "summen": {
            "dateien": len(eintraege),
            "zeilen": sum(e["zeilen"] for e in eintraege),
            "eet_zeilen": sum(e["eet_zeilen"] for e in eintraege),
            "eest_zeilen": sum(e["eest_zeilen"] for e in eintraege),
            "session_break_1_zeilen": sum(e["session_break_1"] for e in eintraege),
            "dev_n": sum(e["dev_n"] for e in eintraege),
            "segmente": {
                "neu": sum(e["segmente"]["N"] for e in eintraege),
                "altbestand": sum(
                    e["segmente"]["O-pre"] + e["segmente"]["O-post"]
                    for e in eintraege
                ),
                "alt_pre_2014": sum(e["segmente"]["O-pre"] for e in eintraege),
                "alt_post_2014": sum(e["segmente"]["O-post"] for e in eintraege),
                "alt_pre_2014_dateien": sum(
                    1 for e in eintraege if e["segmente"]["O-pre"] > 0
                ),
            },
        },
        "tests": {
            "status": "bestanden",
            "tests": [
                {"id": f"T{i:02d}", "status": "bestanden"} for i in range(1, 11)
            ],
            "kennzahlen": erwartete_kennzahlen,
        },
    }
    manifest_pfad.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    profil = tmp_path / "config" / "stufe1-utc.toml"
    qualitaet = tmp_path / "out" / "qualitaet-A-utc.json"
    _schreibe_profil(
        profil, daten_ordner=daten, manifest=manifest_pfad,
        manifest_sha=_sha(manifest_pfad), kandidaten=kandidaten_pfad,
        kandidaten_sha256=kandidaten_sha, qualitaet=qualitaet,
        qualitaet_sha256="0" * 64,
    )
    monkeypatch.setenv(dv.PROFIL_ENV, str(profil))
    return {
        "tmp": tmp_path,
        "daten": daten,
        "klasse": klasse,
        "profil": profil,
        "manifest": manifest_pfad,
        "kandidaten": kandidaten_pfad,
        "kandidaten_sha256": kandidaten_sha,
        "qualitaet": qualitaet,
        "symbole": symbole,
        "manifest_daten": manifest,
        "stand": STAND,
    }


def _bericht_erzeugen(umg: dict[str, Any]) -> int:
    return uq.main([
        "--profil", str(umg["profil"]),
        "--config", str(ROOT / "config.toml"),
        "--stand", umg["stand"],
        "--arbeiter", "1",
    ])


def _profil_neu_schreiben(umg: dict[str, Any]) -> None:
    pin = _sha(umg["qualitaet"]) if umg["qualitaet"].is_file() else "0" * 64
    _schreibe_profil(
        umg["profil"], daten_ordner=umg["daten"], manifest=umg["manifest"],
        manifest_sha=_sha(umg["manifest"]), kandidaten=umg["kandidaten"],
        kandidaten_sha256=umg["kandidaten_sha256"], qualitaet=umg["qualitaet"],
        qualitaet_sha256=pin,
    )


def test_standardprofil_ist_getrennt_und_waehlt_h1_utc(monkeypatch) -> None:
    monkeypatch.delenv(dv.PROFIL_ENV, raising=False)
    profil = dv.lade_profil()
    assert profil["version"] == "utc"
    assert profil["daten_ordner"] == ROOT / "daten/stufe1/prepared/h1-utc"
    assert profil["manifest_sha256"] == (
        "47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65"
    )
    manifest_pfad = ROOT / "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json"
    if manifest_pfad.is_file():
        assert profil["manifest_sha256"] == _sha(manifest_pfad)
    assert profil["qualitaet_pfad"] == (
        ROOT / "artifacts/stufe1-pruefung/qualitaet-A-utc.json"
    )
    assert profil["kandidaten_pfad"] == (
        ROOT / "artifacts/stufe1-pruefung/kandidaten-A-utc.json"
    )
    bericht_pfad = profil["qualitaet_pfad"]
    if bericht_pfad.is_file():
        assert profil["qualitaet_sha256"] == _sha(bericht_pfad)
    assert dv.standard_daten_ordner_text() == "daten/stufe1/prepared/h1-utc"
    config_text = (ROOT / "config.toml").read_text(encoding="utf-8")
    assert "h1-utc" not in config_text
    assert 'server_zeitzone = "Europe/Athens"' in config_text


def test_neuer_bericht_und_gebundener_loader(utc_umgebung) -> None:
    umg = utc_umgebung
    # Ohne neuen Bericht verweigert der Loader die gebundene Nutzung.
    with pytest.raises(SystemExit, match="Qualitätsbericht fehlt"):
        dv.lade_datenversion()
    assert _bericht_erzeugen(umg) == 0
    bericht = json.loads(umg["qualitaet"].read_text(encoding="utf-8"))
    assert bericht["schema"] == "stufe1-qualitaet-utc.v1"
    assert bericht["datenversion"] == "utc"
    assert bericht["zusammenfassung"]["freigegeben"] is True
    assert bericht["invarianten"]["abweichungen"] == []
    assert [e["symbol"] for e in bericht["kandidaten"]] == umg["symbole"]
    assert all(e["ok"] and not e["fehler"] for e in bericht["kandidaten"])
    assert "Seite B wurde nicht gelesen" in bericht["hinweis"]
    assert umg["qualitaet"].name == "qualitaet-A-utc.json"
    assert not (umg["qualitaet"].parent / "qualitaet-A.json").exists()

    version = dv.lade_datenversion()
    assert version.manifest_sha256 == _sha(umg["manifest"])
    assert version.qualitaet_pfad == umg["qualitaet"]
    df = dv.lade_kerzen(version, "AAA")
    assert list(df.columns) == [
        "ts", "open", "high", "low", "close", "volume", "spread",
    ]
    assert str(df["ts"].iloc[0]) == "2023-06-01 13:00:00+00:00"
    assert df["ts"].is_monotonic_increasing

    # Gemeinsamer Studienpfad liefert dieselbe gebundene UTC-Reihe.
    pfad = sp.finde_datei(umg["daten"], "AAA")
    assert pfad == umg["klasse"] / "AAA.csv.gz"
    geladen = sp.lade(pfad)
    assert geladen.equals(df)
    assert dv.lade_gebunden(pfad) is not None
    # Der Gewinner-Loader behält sein bisheriges Spaltenformat ohne Spread.
    ohne_spread = gb.lade(pfad)
    assert list(ohne_spread.columns) == ["ts", "open", "high", "low", "close", "volume"]
    assert len(ohne_spread) == len(df)


def test_alte_qualitaet_bleibt_unberuehrt_und_bindung_ist_neu(utc_umgebung) -> None:
    umg = utc_umgebung
    alt = umg["tmp"] / "out" / "qualitaet-A.json"
    alt.parent.mkdir(parents=True, exist_ok=True)
    alt.write_text('{"alt": "eingefroren"}\n', encoding="utf-8")
    vorher = _sha(alt)
    assert _bericht_erzeugen(umg) == 0
    assert _sha(alt) == vorher
    bericht = json.loads(umg["qualitaet"].read_text(encoding="utf-8"))
    bindung = bericht["bindung"]
    manifest = umg["manifest_daten"]
    assert bindung["manifest_sha256"] == _sha(umg["manifest"])
    assert bindung["ziel_sha256_gesamt"] == manifest["ziel"]["sha256_gesamt"]
    assert bindung["quelle_sha256_gesamt"] == manifest["quelle"]["sha256_gesamt"]
    assert bindung["kandidaten_sha256"] == json.loads(
        umg["kandidaten"].read_text(encoding="utf-8")
    )["kandidaten_sha256"]
    assert bindung["kandidaten_datei_sha256"] == _sha(umg["kandidaten"])
    assert "qualitaet-A.json" not in json.dumps(bindung)
    # Schreibt nie in qualitaet-A.json.
    with pytest.raises(SystemExit, match="qualitaet-A.json"):
        uq.schreibe_bericht(alt, bericht)


def test_o_pre_sperre_seite_b_und_manifestbindung(utc_umgebung) -> None:
    umg = utc_umgebung
    assert _bericht_erzeugen(umg) == 0
    version = dv.lade_datenversion()
    with pytest.raises(SystemExit, match="gesperrt_bis_freigabe"):
        dv.lade_kerzen(version, "AAA", utc_sensitiv=True)
    # Seite B ist nicht im Manifest und wird vor jedem Dateizugriff abgelehnt.
    with pytest.raises(SystemExit, match="Seite A"):
        sp.finde_datei(umg["daten"], "BBB")
    # Manipuliertes Manifest passt nicht mehr zur Profilbindung.
    text = umg["manifest"].read_text(encoding="utf-8")
    umg["manifest"].write_text(text.replace('"status": "bestanden"', '"status": "offen"', 1),
                               encoding="utf-8")
    with pytest.raises(SystemExit, match="Manifest-SHA-256"):
        dv.lade_datenversion()
    _profil_neu_schreiben(umg)
    with pytest.raises(SystemExit, match="Abnahme|Schema|status|Manifest"):
        dv.lade_datenversion()


def test_manipulierte_datei_und_qualitaetsbindung_werden_erkannt(utc_umgebung) -> None:
    umg = utc_umgebung
    assert _bericht_erzeugen(umg) == 0
    version = dv.lade_datenversion()
    pfad = umg["klasse"] / "AAA.csv.gz"
    roh = pd.read_csv(pfad, dtype=str, keep_default_na=False)
    roh.loc[0, "close"] = "101.234"
    roh.to_csv(pfad, index=False, compression="gzip")
    with pytest.raises(SystemExit, match="weicht vom Umrechnungsmanifest ab"):
        dv.lade_kerzen(version, "AAA")
    assert _bericht_erzeugen(umg) == 1
    bericht = json.loads(umg["qualitaet"].read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["freigegeben"] is False
    assert bericht["zusammenfassung"]["fehlerhaft"] == 1
    assert "abweichung" in bericht["zusammenfassung"]["fehlerarten"]
    with pytest.raises(SystemExit, match="Qualitätsbericht|Qualitätsbindung|nicht"):
        dv.lade_datenversion()


def test_invariantenabweichung_macht_bericht_ungueltig(utc_umgebung) -> None:
    umg = utc_umgebung
    manifest = json.loads(umg["manifest"].read_text(encoding="utf-8"))
    manifest["tests"]["kennzahlen"]["qualitaet_ok"] = 999
    umg["manifest"].write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    _profil_neu_schreiben(umg)
    assert _bericht_erzeugen(umg) == 1
    bericht = json.loads(umg["qualitaet"].read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["freigegeben"] is False
    assert bericht["zusammenfassung"]["invarianten_bestanden"] is False
    assert any(
        "Invariante qualitaet_ok" in text
        for text in bericht["invarianten"]["abweichungen"]
    )
    with pytest.raises(SystemExit, match="Qualitätsbericht|Invariante|Qualitätsbindung"):
        dv.lade_datenversion()


def test_manifest_und_kandidatenbindung(utc_umgebung) -> None:
    umg = utc_umgebung
    # Manipulierte Kandidatenliste bricht die Bindung.
    daten = json.loads(umg["kandidaten"].read_text(encoding="utf-8"))
    daten["kandidaten"][0]["symbol"] = "AAA"
    daten["kandidaten"][0]["kerzen_dev"] = 1
    daten["kandidaten_sha256"] = _kandidaten_hash(daten["kandidaten"])
    umg["kandidaten"].write_text(json.dumps(daten), encoding="utf-8")
    with pytest.raises(SystemExit, match="Manifest|Kandidaten|Seite"):
        dv.lade_datenversion(pruefe_qualitaet=False)


def test_manifest_symbolliste_muss_zur_kandidatenliste_passen(utc_umgebung) -> None:
    umg = utc_umgebung
    manifest = json.loads(umg["manifest"].read_text(encoding="utf-8"))
    manifest["quelle"]["symbole_sha256"] = "9" * 64
    umg["manifest"].write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    _profil_neu_schreiben(umg)
    with pytest.raises(SystemExit, match="symbole_sha256"):
        dv.lade_datenversion(pruefe_qualitaet=False)


def test_manipulierter_bericht_wird_ueber_pin_und_invarianten_abgelehnt(
    utc_umgebung,
) -> None:
    umg = utc_umgebung
    assert _bericht_erzeugen(umg) == 0
    bericht = json.loads(umg["qualitaet"].read_text(encoding="utf-8"))
    bericht["invarianten"]["gemessen"]["zeilen"] = 1
    umg["qualitaet"].write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    with pytest.raises(SystemExit, match="Qualitätsbericht-SHA-256"):
        dv.lade_datenversion()
    _profil_neu_schreiben(umg)
    with pytest.raises(SystemExit, match="Invariantenprüfung"):
        dv.lade_datenversion()


def test_ausgabe_waehlt_eigenen_pfad_und_quelle_zeigt_darauf(utc_umgebung) -> None:
    umg = utc_umgebung
    ausgabe = umg["tmp"] / "anderer-ordner"
    code = uq.main([
        "--profil", str(umg["profil"]),
        "--config", str(ROOT / "config.toml"),
        "--stand", umg["stand"],
        "--arbeiter", "1",
        "--ausgabe", str(ausgabe),
    ])
    assert code == 0
    ziel = ausgabe / "qualitaet-A-utc.json"
    assert ziel.is_file()
    assert not umg["qualitaet"].exists()
    bericht = json.loads(ziel.read_text(encoding="utf-8"))
    assert Path(bericht["quelle"]["qualitaet"]).resolve() == ziel.resolve()
    assert dv.lade_profil()["qualitaet_sha256"] == "0" * 64


def _schreibe_json_mit_sha(pfad: Path, daten: dict[str, Any]) -> None:
    pfad.write_text(
        json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    sha = _sha(pfad)
    pfad.with_suffix(".sha256").write_text(
        f"{sha}  {pfad.name}\n", encoding="utf-8",
    )


def _utc_lauf_umgebung(umg: dict[str, Any]) -> dict[str, Any]:
    assert _bericht_erzeugen(umg) == 0
    version = dv.lade_datenversion()
    qualitaet_pfad = umg["qualitaet"]
    qualitaet = json.loads(qualitaet_pfad.read_text(encoding="utf-8"))
    kandidaten_pfad = umg["kandidaten"]
    kandidaten_bericht = json.loads(kandidaten_pfad.read_text(encoding="utf-8"))
    symbole = umg["symbole"]
    universum_pfad = umg["tmp"] / "universum-A-utc.json"
    universum = {
        "schema": "stufe1-universum.v1",
        "stand": umg["stand"],
        "datenversion": "utc",
        "regeln": {},
        "daten_hash": kandidaten_bericht["daten_hash"],
        "symbolliste_sha256": kandidaten_bericht["symbolliste_sha256"],
        "regeln_hash": kandidaten_bericht["regeln_hash"],
        "kandidaten_a_sha256": kandidaten_bericht["kandidaten_sha256"],
        "zusammenfassung": {
            "reihen": len(symbole), "aufgenommen": len(symbole),
            "a": len(symbole), "abgelehnt": 0, "seite_b_gelesen": False,
        },
        "symbole": [
            {
                "symbol": symbol, "aufgenommen": True, "seite": "A",
                "gruende": [],
                "datei_sha256": version.eintraege[symbol]["ziel_sha256"],
                "reihen_sha256": "e" * 64,
            }
            for symbol in symbole
        ],
    }
    _schreibe_json_mit_sha(universum_pfad, universum)
    config_pfad = ROOT / "config.toml"
    cfg = lr.h1_config(str(config_pfad)).mit_holdout_grenze("2023-12-31")
    raster = strategien(cfg)
    manifest = {
        "schema": "stufe1-run-manifest.v1",
        "status": "vorab_versiegelt",
        "commit": {"sha": "0" * 40},
        "codebasis": {"dateien": lauf.codebasis_aktuell()},
        "datenversion": {
            "version": "utc",
            "profil": str(umg["profil"]),
            "profil_sha256": _sha(umg["profil"]),
            "daten_ordner": str(umg["daten"]),
            "klasse": "Nasdaq",
            "manifest": str(umg["manifest"]),
            "manifest_sha256": version.manifest_sha256,
            "ziel_sha256_gesamt": version.ziel_sha256_gesamt,
            "quelle_sha256_gesamt": version.quelle_sha256_gesamt,
            "kandidaten_sha256": version.kandidaten_sha256,
            "kandidaten_datei_sha256": version.kandidaten_datei_sha256,
            "qualitaet_sha256": version.qualitaet_sha256,
            "qualitaet_datei_sha256": _sha(qualitaet_pfad),
            "zeitzone": version.zeitzone,
            "o_pre_status": version.o_pre_status,
            "o_pre_utc_sensitiv": version.o_pre_utc_sensitiv,
        },
        "plan": {
            "datei": "docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md",
            "text_sha256_lf": lauf.text_sha256_lf(
                ROOT / "docs" / "STRATEGIENSATZ-STUFE1-PRUEFPLAN.md"
            ),
        },
        "konfiguration": {
            "datei": "config.toml",
            "datei_text_sha256_lf": lauf.text_sha256_lf(config_pfad),
            "config_hash": config_hash(cfg),
            "wirksam": {
                "richter_zeitrahmen": "H1",
                "bars_pro_jahr": int(cfg["basis"]["bars_pro_jahr"]),
                "min_kerzen": int(cfg["daten"]["min_kerzen"]),
                "holdout_grenze": "2023-12-31",
            },
        },
        "holdout": {
            "holdout_grenze": "2023-12-31",
            "entwicklung_bis_exklusiv_utc": "2024-01-01T00:00:00Z",
            "holdout_beginn_utc": "2024-01-01T00:00:00Z",
            "seite_b_versiegelt": True,
            "seite_b_geoeffnet": False,
        },
        "versiegelung": {"seite_b_geoeffnet": False},
        "universum": {
            "datei": {"sha256": _sha(universum_pfad)},
            "hashes": {
                "daten_hash": kandidaten_bericht["daten_hash"],
                "symbolliste_sha256": kandidaten_bericht["symbolliste_sha256"],
                "regeln_hash": kandidaten_bericht["regeln_hash"],
                "kandidaten_a_sha256": kandidaten_bericht["kandidaten_sha256"],
            },
            "zusammenfassung": {"a": len(symbole), "b": 0},
        },
        "kandidaten_a": {
            "datei": {"sha256": _sha(kandidaten_pfad)},
            "kandidaten_sha256": kandidaten_bericht["kandidaten_sha256"],
            "anzahl": len(symbole),
        },
        "qualitaet_a": {
            "datei": {"sha256": _sha(qualitaet_pfad)},
            "freigegeben": True,
            "zusammenfassung": qualitaet["zusammenfassung"],
        },
        "strategien": {
            "anzahl": len(raster),
            "raster_kombinationen_gesamt": sum(len(s.grid) for s in raster.values()),
            "liste": {
                name: {
                    "version": strategie_version(strategie),
                    "raster_kombinationen": len(strategie.grid),
                    "raster_sha256": lauf.raster_hash(strategie.grid),
                }
                for name, strategie in raster.items()
            },
        },
        "werkzeug": {
            "datei": "scripts/stufe1_a_lauf.py",
            "sha256": lauf.text_sha256_lf(Path(lauf.__file__)),
        },
    }
    manifest_pfad = umg["tmp"] / "run-manifest-A-utc.json"
    _schreibe_json_mit_sha(manifest_pfad, manifest)
    return {
        "daten": umg["daten"], "universum": universum_pfad,
        "kandidaten": kandidaten_pfad, "qualitaet": qualitaet_pfad,
        "manifest": manifest_pfad, "config": config_pfad,
        "ausgabe": umg["tmp"] / "lauf-ausgabe",
    }


def _fake_lauf_urteil(df, symbol, strategie, *_) -> Urteil:
    return Urteil(
        symbol=symbol, strategie=strategie.name, parameter={},
        beschreibung=strategie.beschreibung, urteil="abgelehnt",
        gruende=["Testgrund"], erfuellt=[], out_of_sample={"trades": 0},
        holdout_ab=str(df["ts"].iloc[-1])[:19],
    )


def _lauf_argumente(info: dict[str, Any]) -> list[str]:
    return [
        "--daten", str(info["daten"]), "--klasse", "Nasdaq",
        "--universum", str(info["universum"]),
        "--kandidaten", str(info["kandidaten"]),
        "--qualitaet", str(info["qualitaet"]),
        "--manifest", str(info["manifest"]),
        "--config", str(info["config"]),
        "--ausgabe", str(info["ausgabe"]),
    ]


def test_a_lauf_nutzt_utc_manifest_und_schreibt_nur_utc_dateien(
    utc_umgebung, monkeypatch: pytest.MonkeyPatch,
) -> None:
    info = _utc_lauf_umgebung(utc_umgebung)
    monkeypatch.setattr(lauf, "beurteile_walk_forward", _fake_lauf_urteil)
    args = _lauf_argumente(info)

    assert lauf.main(args + [
        "--probelauf", "--symbol", "AAA", "--strategie", "trend_regime",
    ]) == 0
    ziel = info["ausgabe"] / "probelauf-A-utc.json"
    assert ziel.is_file()
    assert not (info["ausgabe"] / "probelauf-A.json").exists()
    probe = json.loads(ziel.read_text(encoding="utf-8"))
    assert probe["datenversion"] == "utc"
    assert probe["bindung"]["datenversion"]["version"] == "utc"
    assert probe["bindung"]["codebasis"]["dateien"] > 0

    assert lauf.main(args) == 0
    ausgabe = info["ausgabe"]
    assert (ausgabe / "paare-A-utc.json").is_file()
    assert (ausgabe / "lauf-A-utc.json").is_file()
    assert not (ausgabe / "paare-A.json").exists()
    assert not (ausgabe / "lauf-A.json").exists()
    assert not (ausgabe / "lauf-A-utc.journal.jsonl").exists()
    paare = json.loads((ausgabe / "paare-A-utc.json").read_text(encoding="utf-8"))
    lauf_bericht = json.loads((ausgabe / "lauf-A-utc.json").read_text(encoding="utf-8"))
    assert paare["datenversion"] == "utc"
    assert paare["status"] == "keine_kandidaten"
    assert "paare-A-utc.json" in paare["regel_null_kandidaten"]["bedingung"]
    assert lauf_bericht["datenversion"] == "utc"
    assert lauf_bericht["paarliste"]["datei"] == "paare-A-utc.json"
    assert lauf_bericht["bindung"]["datenversion"]["version"] == "utc"

    manifest = json.loads(info["manifest"].read_text(encoding="utf-8"))
    erste = next(iter(manifest["codebasis"]["dateien"]))
    manifest["codebasis"]["dateien"][erste] = "f" * 64
    _schreibe_json_mit_sha(info["manifest"], manifest)
    with pytest.raises(SystemExit, match="Codebasis"):
        lauf.main(args + [
            "--probelauf", "--symbol", "AAA", "--strategie", "trend_regime",
        ])


def test_qualitaet_werkzeug_delegiert_standard_auf_utc(utc_umgebung) -> None:
    umg = utc_umgebung
    assert q.main([
        "--profil", str(umg["profil"]),
        "--config", str(ROOT / "config.toml"),
        "--stand", umg["stand"],
        "--arbeiter", "1",
    ]) == 0
    assert umg["qualitaet"].is_file()
    assert not (umg["qualitaet"].parent / "qualitaet-A.json").exists()
    bericht = json.loads(umg["qualitaet"].read_text(encoding="utf-8"))
    assert bericht["schema"] == "stufe1-qualitaet-utc.v1"


def test_level_reentry_standard_verlangt_symbol_in_utc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / dv.MANIFEST_NAME).write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(lr.dv, "standard_daten_ordner_text", lambda: str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["level_reentry_pruefung.py"])
    with pytest.raises(SystemExit, match="--symbol"):
        lr.main()


def test_level_reentry_standard_verweigert_fehlendes_manifest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    leer = tmp_path / "leer"
    leer.mkdir()
    monkeypatch.setattr(lr.dv, "standard_daten_ordner_text", lambda: str(leer))
    monkeypatch.setattr(sys, "argv", ["level_reentry_pruefung.py"])
    with pytest.raises(SystemExit, match="Umrechnungsmanifest fehlt"):
        lr.main()


def test_level_reentry_bericht_ist_versiegelt_und_fest_gebunden() -> None:
    fehlend = _fehlende_pfade((
        "artifacts/level-reentry-utc/level-reentry-pruefung.json",
        "artifacts/level-reentry-utc/level-reentry-pruefung.md",
        "artifacts/stufe1-pruefung/lauf-A-utc.json",
        "artifacts/stufe1-pruefung/kandidaten-A-utc.json",
        "artifacts/stufe1-pruefung/run-manifest-A-utc.json",
    ))
    if fehlend:
        pytest.skip("Lokale Stufe-1-UTC-Artefakte fehlen: " + ", ".join(fehlend))
    bericht_pfad = ROOT / "artifacts/level-reentry-utc/level-reentry-pruefung.json"
    md_pfad = ROOT / "artifacts/level-reentry-utc/level-reentry-pruefung.md"
    lauf_pfad = ROOT / "artifacts/stufe1-pruefung/lauf-A-utc.json"
    kandidaten_pfad = ROOT / "artifacts/stufe1-pruefung/kandidaten-A-utc.json"

    bericht = json.loads(bericht_pfad.read_text(encoding="utf-8"))
    kandidaten_a = json.loads(kandidaten_pfad.read_text(encoding="utf-8"))
    lauf_a = json.loads(lauf_pfad.read_text(encoding="utf-8"))
    erwartete_symbole = sorted(e["symbol"] for e in kandidaten_a["kandidaten"])
    assert len(erwartete_symbole) == 1206
    assert {"AAPL", "AMD", "AMZN", "CSCO", "INTC", "IWM", "JPM", "KO"}.isdisjoint(
        erwartete_symbole
    )
    assert bericht["schema"] == "level-reentry-pruefung.v1"
    assert bericht["datenversion"] == "utc"
    assert bericht["strategie"] == "level_reentry"
    assert bericht["zeitrahmen"] == "H1"
    assert bericht["symbole"] == erwartete_symbole
    assert [e["symbol"] for e in bericht["kandidaten"]] == erwartete_symbole

    # Feste Stufe-1-Grenze und versiegelter Holdout schon auf Berichtsebene.
    holdout = bericht["holdout"]
    assert holdout["holdout_grenze"] == "2023-12-31"
    assert holdout["entwicklung_bis_exklusiv_utc"] == "2024-01-01T00:00:00Z"
    assert holdout["holdout_beginn_utc"] == "2024-01-01T00:00:00Z"
    assert holdout["holdout_geoeffnet"] is False
    assert holdout["holdout_preise_an_richter"] is False
    assert holdout["seite_b_geoeffnet"] is False
    assert "2023-12-31" in bericht["datenquelle"]
    assert "h1-utc" in bericht["datenquelle"]
    assert bericht["bindung"]["manifest"]["sha256"] == _sha(
        ROOT / "artifacts/stufe1-pruefung/run-manifest-A-utc.json"
    )
    assert bericht["bindung"]["config"]["text_sha256_lf"] == lauf.text_sha256_lf(
        ROOT / "config.toml"
    )
    werkzeug = ROOT / "scripts/level_reentry_versiegelt.py"
    assert bericht["bindung"]["werkzeug"]["datei"] == "scripts/level_reentry_versiegelt.py"
    assert bericht["bindung"]["werkzeug"]["text_sha256_lf"] == lauf.text_sha256_lf(
        werkzeug
    )

    # Jeder Eintrag: Entwicklung endet vor der Grenze, Holdout-Felder bleiben leer.
    benchmark_felder = (
        "kaufen_halten_pct",
        "kaufen_halten_nur_deckel_pct",
        "kaufen_halten_gedeckelt_pct",
        "mehrwert_gegen_kaufen_halten_pct",
        "mehrwert_gegen_kaufen_halten_nur_deckel_pct",
        "mehrwert_gegen_kaufen_halten_gedeckelt_pct",
    )
    for eintrag in bericht["kandidaten"]:
        assert eintrag["bis"] < "2024-01-01 00:00:00"
        for fold in eintrag["walk_forward_fenster"]:
            for feld in ("train_von", "train_bis", "test_von", "test_bis"):
                assert str(fold.get(feld, ""))[:10] < "2024-01-01"
        ho = eintrag["holdout"]
        assert ho["geoeffnet"] is False
        assert ho["bestanden"] is None
        assert ho["zeitraum"] == {"von": "2024-01-01 00:00:00", "bis": ""}
        assert set(ho["kennzahlen"]) == set(lr.KENNZAHLEN)
        assert all(wert is None for wert in ho["kennzahlen"].values())
        assert all(ho.get(feld) is None for feld in benchmark_felder)
        faktoren = [float(stufe["faktor"]) for stufe in eintrag["kosten_stress"]]
        if eintrag["parameter"] is None:
            assert faktoren == []
        else:
            assert faktoren == [1.0, 2.0, 4.0, 8.0]
        for stufe in eintrag["kosten_stress"]:
            assert set(stufe["holdout"]) == set(lr.KENNZAHLEN)
            assert stufe["holdout_geoeffnet"] is False
            assert all(wert is None for wert in stufe["holdout"].values())

    # Zusammenfassung und Übereinstimmung mit dem versiegelten A-Lauf.
    z = bericht["zusammenfassung"]
    assert z["kandidaten"] == 1206
    assert z["symbole"] == 1206
    assert z["achtfach_holdout_positiv"] == 0
    assert z["schlaegt_kaufen_halten"] == 0
    assert z["schlaegt_kaufen_halten_nur_deckel"] == 0
    assert z["schlaegt_kaufen_halten_gedeckelt"] == 0
    a_eintraege = {
        e["symbol"]: e for e in lauf_a["eintraege"] if e["strategie"] == "level_reentry"
    }
    assert sorted(a_eintraege) == erwartete_symbole
    vergleichsfelder = (
        "urteil",
        "parameter",
        "gruende",
        "erfuellt",
        "walk_forward",
        "walk_forward_fenster_bestanden_pct",
        "robustheit_anteil",
        "zufall_p_wert",
        "monte_carlo_dd_p95",
    )
    for eintrag in bericht["kandidaten"]:
        soll = a_eintraege[eintrag["symbol"]]
        for feld in vergleichsfelder:
            assert eintrag[feld] == soll[feld], (eintrag["symbol"], feld)
    assert z["bestanden"] == sum(
        1 for e in bericht["kandidaten"] if e["urteil"] == "bestanden"
    )
    assert z["abgelehnt"] == sum(
        1 for e in bericht["kandidaten"] if e["urteil"] == "abgelehnt"
    )
    assert z["ohne_parameter"] == sum(
        1 for e in bericht["kandidaten"] if e["parameter"] is None
    )
    assert z["walk_forward_trades"] == sum(
        int((e["walk_forward"] or {}).get("trades") or 0)
        for e in bericht["kandidaten"]
    )
    assert z["bestanden"] == sum(
        1 for e in a_eintraege.values() if e["urteil"] == "bestanden"
    )
    md = md_pfad.read_text(encoding="utf-8")
    assert "Versiegelter Holdout" in md
    assert "WF-Urteil (Entwicklung)" in md
    assert "2023-12-31" in md


def test_utc_laufmanifest_bindet_codebasis_und_neue_artefakte() -> None:
    fehlend = _fehlende_pfade((
        "artifacts/stufe1-pruefung/run-manifest-A-utc.json",
        "artifacts/stufe1-pruefung/universum-A-utc.json",
        "artifacts/stufe1-pruefung/kandidaten-A-utc.json",
        "artifacts/stufe1-pruefung/qualitaet-A-utc.json",
        "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
        "daten/stufe1/prepared/h1-utc/Nasdaq",
    ))
    if fehlend:
        pytest.skip("Lokale Stufe-1-UTC-Artefakte/Daten fehlen: " + ", ".join(fehlend))
    alt = ROOT / "artifacts/stufe1-pruefung"
    assert lauf.text_sha256_lf(ROOT / "config.toml") == (
        "fd94383c6fddabc74034917e9544da55e0e1dc612e8bb12f12918e1dbec353cc"
    )
    for name, erwartet in (
        ("run-manifest-A.json", "65799dee06b9917af94a1563abd8fdf303b67dd175f34cd8483a187cd9b243e2"),
        ("qualitaet-A.json", "8afc866735987cde287577dc67edde090743c5075068409786dc1fb6da39751f"),
        ("kandidaten-A.json", "efe5383cec65c13d3743c85c8be2978756767b3376c250d4e1e24befcefdec91"),
    ):
        if (alt / name).is_file():
            assert _sha(alt / name) == erwartet
    manifest_pfad = alt / "run-manifest-A-utc.json"
    assert manifest_pfad.is_file()
    manifest = json.loads(manifest_pfad.read_text(encoding="utf-8"))
    assert manifest["schema"] == "stufe1-run-manifest.v1"
    assert manifest["datenversion"]["version"] == "utc"
    assert manifest["codebasis"]["dateien"] == lauf.codebasis_aktuell()
    assert manifest["werkzeug"]["sha256"] == lauf.text_sha256_lf(Path(lauf.__file__))
    assert _sha(ROOT / "artifacts/stufe1-pruefung/universum-A-utc.json") == (
        manifest["universum"]["datei"]["sha256"]
    )
    assert _sha(ROOT / "artifacts/stufe1-pruefung/kandidaten-A-utc.json") == (
        manifest["kandidaten_a"]["datei"]["sha256"]
    )
    assert _sha(ROOT / "artifacts/stufe1-pruefung/qualitaet-A-utc.json") == (
        manifest["qualitaet_a"]["datei"]["sha256"]
    )
    profil = dv.lade_profil()
    assert profil["kandidaten_pfad"] == alt / "kandidaten-A-utc.json"
    assert profil["qualitaet_sha256"] == _sha(alt / "qualitaet-A-utc.json")
    kontext = lauf.lade_kontext(
        manifest_pfad=manifest_pfad,
        config_pfad=ROOT / "config.toml",
        universum_pfad=alt / "universum-A-utc.json",
        kandidaten_pfad=alt / "kandidaten-A-utc.json",
        qualitaet_pfad=alt / "qualitaet-A-utc.json",
        daten_ordner=ROOT / "daten/stufe1/prepared/h1-utc",
        klasse="Nasdaq",
    )
    assert kontext.datenversion == "utc"
    assert kontext.datei_suffix == "-utc"
    assert len(kontext.symbole_a) == 1206
    assert kontext.binding["datenversion"]["version"] == "utc"


def test_config_hash_neu_und_altartefakte_unveraendert() -> None:
    assert lauf.text_sha256_lf(ROOT / "config.toml") == (
        "fd94383c6fddabc74034917e9544da55e0e1dc612e8bb12f12918e1dbec353cc"
    )
    manifest = ROOT / "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json"
    if manifest.is_file():
        assert _sha(manifest) == (
            "47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65"
        )
    alt = ROOT / "artifacts/stufe1-pruefung/qualitaet-A.json"
    if alt.is_file():
        assert _sha(alt) == (
            "8afc866735987cde287577dc67edde090743c5075068409786dc1fb6da39751f"
        )
    neu = ROOT / "artifacts/stufe1-pruefung/qualitaet-A-utc.json"
    if neu.is_file():
        bericht = json.loads(neu.read_text(encoding="utf-8"))
        assert bericht["schema"] == "stufe1-qualitaet-utc.v1"
        assert bericht["zusammenfassung"]["freigegeben"] is True
        assert bericht["invarianten"]["abweichungen"] == []


def test_alte_datei_ohne_manifest_bleibt_ueber_fallback_lesbar(tmp_path: Path) -> None:
    df = pd.DataFrame({
        "ts": ["2024-01-01 00:00", "2024-01-01 01:00"],
        "tick_volume": [10, 20], "open": [100.0, 101.0],
        "high": [101.0, 102.0], "low": [99.0, 100.0],
        "close": [100.5, 101.5], "spread": [1, 1],
    })
    pfad = tmp_path / "AAA.csv.gz"
    df.to_csv(pfad, index=False, compression="gzip")
    assert dv.version_fuer_pfad(pfad) is None
    geladen = sp.lade(pfad)
    assert list(geladen.columns) == [
        "ts", "open", "high", "low", "close", "volume", "spread",
    ]
    assert geladen["ts"].is_monotonic_increasing
    assert len(lr.lade(pfad)) == 2
