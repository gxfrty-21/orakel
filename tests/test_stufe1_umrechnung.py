from __future__ import annotations

import gzip
import hashlib
import io
import json
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

import scripts.stufe1_umrechnung as u


POSITIVE = [
    ("V01", "2026-12-11T23:00:00Z", "2026-12-11T21:00:00Z", 2, "N"),
    ("V02", "2026-06-10T16:00:00Z", "2026-06-10T13:00:00Z", 3, "N"),
    ("V03", "2023-03-14T16:00:00Z", "2023-03-14T14:00:00Z", 2, "O-post"),
    ("V04", "2003-09-10T16:00:00Z", "2003-09-10T13:00:00Z", 3, "O-pre"),
    ("V05", "2026-10-23T23:00:00Z", "2026-10-23T20:00:00Z", 3, "N"),
    ("V06", "2026-10-26T16:00:00Z", "2026-10-26T14:00:00Z", 2, "N"),
    ("V07", "2026-03-27T22:00:00Z", "2026-03-27T20:00:00Z", 2, "N"),
    ("V08", "2026-03-30T16:00:00Z", "2026-03-30T13:00:00Z", 3, "N"),
    ("V09", "2026-03-06T16:00:00Z", "2026-03-06T14:00:00Z", 2, "N"),
    ("V10", "2026-03-09T15:00:00Z", "2026-03-09T13:00:00Z", 2, "N"),
    ("V11", "2013-03-14T22:00:00Z", "2013-03-14T20:00:00Z", 2, "O-pre"),
    ("V12", "2014-11-21T22:00:00Z", "2014-11-21T20:00:00Z", 2, "O-pre"),
    ("V13", "2014-11-28T22:00:00Z", "2014-11-28T20:00:00Z", 2, "O-post"),
    ("V14", "2024-08-30T22:00:00Z", "2024-08-30T19:00:00Z", 3, "O-post"),
    ("V15", "2024-09-03T16:00:00Z", "2024-09-03T13:00:00Z", 3, "N"),
    ("V16", "2026-12-11T22:00:00Z", "2026-12-11T20:00:00Z", 2, "N"),
    ("V17", "2003-10-24T22:00:00Z", "2003-10-24T19:00:00Z", 3, "O-pre"),
    ("V18", "2003-10-31T22:00:00Z", "2003-10-31T20:00:00Z", 2, "O-pre"),
    ("V19", "2014-11-24T16:00:00Z", "2014-11-24T14:00:00Z", 2, "O-post"),
]
HYBRID = {
    "V11": "2013-03-14T21:00:00Z",
    "V12": "2014-11-21T21:00:00Z",
    "V13": "2014-11-28T20:00:00Z",
    "V17": "2003-10-24T20:00:00Z",
    "V18": "2003-10-31T21:00:00Z",
    "V19": "2014-11-24T14:00:00Z",
}
NEGATIVE_LABELS = [
    "2026-03-29T03:30:00Z",  # DST-Lücke
    "2026-10-25T03:30:00Z",  # wiederholte Stunde
    "2026-12-11 22:00:00",  # Format
    "2026-12-13T22:00:00Z",  # Sonntag
    "2026-12-11T14:00:00Z",  # Stunde 14
]
NEGATIVE_KATALOG = [
    {"id": "N01", "art": "dst_luecke_fruehjahr",
     "label": "2026-03-29T03:30:00Z"},
    {"id": "N02", "art": "dst_wiederholung_herbst",
     "label": "2026-10-25T03:30:00Z"},
    {"id": "N03", "art": "ungueltiges_format",
     "label": "2026-12-11 22:00:00"},
    {"id": "N04", "art": "nicht_monoton",
     "eingabe": ["2026-12-11T22:00:00Z", "2026-12-11T21:00:00Z"]},
    {"id": "N05", "art": "duplikat",
     "eingabe": ["2026-12-11T22:00:00Z", "2026-12-11T22:00:00Z"]},
    {"id": "N06", "art": "sonntagszeile",
     "eingabe": ["2026-12-13T22:00:00Z"]},
]
KATALOG_PFAD = Path("artifacts/stufe1-pruefung/umrechnungsplan-A-testfaelle.json")
KANDIDATEN_PFAD = Path("artifacts/stufe1-pruefung/kandidaten-A.json")
QUALITAET_PFAD = Path("artifacts/stufe1-pruefung/qualitaet-A.json")


def _labels(anzahl: int = 80) -> list[str]:
    tage = pd.bdate_range("2024-09-03", periods=anzahl // 2)
    labels: list[str] = []
    for tag in tage:
        labels.append(f"{tag:%Y-%m-%d}T16:00:00Z")
        labels.append(f"{tag:%Y-%m-%d}T17:00:00Z")
    return labels[:anzahl]


def _frame(labels: list[str]) -> pd.DataFrame:
    return pd.DataFrame({
        "ts": labels,
        "open": [100.0] * len(labels),
        "high": [101.0] * len(labels),
        "low": [99.0] * len(labels),
        "close": [100.5] * len(labels),
        "tick_volume": list(range(1000, 1000 + len(labels))),
        "real_volume": [0] * len(labels),
        "spread": [10] * len(labels),
        "session_break": [0] * len(labels),
    })


def _schreibe_gz(pfad: Path, df: pd.DataFrame) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    roh = df.to_csv(index=False, lineterminator="\n").encode("utf-8")
    with gzip.GzipFile(filename="", mode="wb", fileobj=(puffer := io.BytesIO()),
                       mtime=0, compresslevel=6) as gz:
        gz.write(roh)
    pfad.write_bytes(puffer.getvalue())


@pytest.fixture
def quelle_ziel(tmp_path: Path) -> tuple[Path, Path]:
    quelle = tmp_path / "quelle"
    ziel = tmp_path / "ziel"
    _schreibe_gz(quelle / "Nasdaq" / "AAA.csv.gz", _frame(_labels()))
    return quelle, ziel


@pytest.mark.parametrize("fall_id,label,erwartet,offset,segment", POSITIVE)
def test_positive_testvektoren(fall_id: str, label: str, erwartet: str,
                               offset: int, segment: str) -> None:
    utc, ist_offset = u.pruefe_label_a(label)
    assert (fall_id, utc, ist_offset, u.segment_von_label(label)) == (
        fall_id, erwartet, offset, segment,
    )


@pytest.mark.parametrize("label,erwartet", [
    ("2013-03-14T22:00:00Z", "2013-03-14T21:00:00Z"),
    ("2014-11-21T22:00:00Z", "2014-11-21T21:00:00Z"),
    ("2003-10-24T22:00:00Z", "2003-10-24T20:00:00Z"),
    ("2003-10-31T22:00:00Z", "2003-10-31T21:00:00Z"),
    ("2014-11-24T16:00:00Z", "2014-11-24T14:00:00Z"),
])
def test_hybrid_berlin_nur_fuer_o_pre(label: str, erwartet: str) -> None:
    zone = "Europe/Berlin" if label[:10] < "2014-11-24" else "Europe/Athens"
    assert u.label_nach_utc(label, zone)[0] == erwartet


def test_label_nach_utc_hat_offsets_und_ist_gecacht() -> None:
    assert u.label_nach_utc("2026-12-11T23:00:00Z") == ("2026-12-11T21:00:00Z", 2)
    assert u.label_nach_utc("2026-06-10T16:00:00Z") == ("2026-06-10T13:00:00Z", 3)
    assert u.label_nach_utc.cache_info().currsize >= 2


@pytest.mark.parametrize("label", NEGATIVE_LABELS)
def test_negative_labels_brechen_ab(label: str) -> None:
    with pytest.raises(ValueError):
        u.pruefe_a_labelfolge([label])


def test_dst_luecke_und_wiederholung_werden_von_label_nach_utc_abgelehnt() -> None:
    with pytest.raises(ValueError, match="DST-Lücke"):
        u.label_nach_utc("2026-03-29T03:30:00Z")
    with pytest.raises(ValueError, match="DST-Lücke"):
        u.label_nach_utc("2026-10-25T03:30:00Z")
    # Gegenprobe: _nach_utc wuerde die Wiederholung aufloesen.
    from orakel.kern.data import _nach_utc

    assert _nach_utc(pd.Series(pd.to_datetime(["2026-10-25 03:30:00"])),
                     "Europe/Athens").notna().all()


def test_negative_folgen_nicht_monoton_und_duplikat() -> None:
    with pytest.raises(ValueError, match="nicht streng aufsteigend"):
        u.pruefe_a_labelfolge(["2026-12-11T22:00:00Z", "2026-12-11T21:00:00Z"])
    with pytest.raises(ValueError, match="nicht streng aufsteigend"):
        u.pruefe_a_labelfolge(["2026-12-11T22:00:00Z", "2026-12-11T22:00:00Z"])


def test_segmentgrenzen_lexikographisch() -> None:
    assert u.segment_von_label("2014-11-21T22:00:00Z") == "O-pre"
    assert u.segment_von_label("2014-11-24T16:00:00Z") == "O-post"
    assert u.segment_von_label("2024-08-30T22:00:00Z") == "O-post"
    assert u.segment_von_label("2024-09-03T16:00:00Z") == "N"


def test_event_e01_mit_utc_und_rohlabel() -> None:
    katalog = {"event_testfaelle": [{
        "id": "E01",
        "event_utc": "2026-03-09T13:30:00Z",
        "bar_label": "2026-03-09T15:00:00Z",
        "bar_utc": "2026-03-09T13:00:00Z",
        "bar_fenster_utc": ["2026-03-09T13:00:00Z", "2026-03-09T14:00:00Z"],
        "treffer_mit_utc": True,
        "treffer_mit_rohlabel": False,
    }]}
    ergebnis = u.pruefe_eventfaelle(katalog)
    assert ergebnis["bestanden"] == 1
    assert ergebnis["fehler"] == []
    fall = ergebnis["faelle"][0]
    assert fall["bar_utc"] == "2026-03-09T13:00:00Z"
    assert fall["treffer_mit_utc"] is True
    assert fall["treffer_mit_rohlabel"] is False


def test_pruefe_testvektoren_mit_katalogstruktur() -> None:
    faelle = []
    for fall_id, label, erwartet, offset, segment in POSITIVE:
        fall = {
            "id": fall_id, "label": label, "erwartet_utc": erwartet,
            "offset_stunden": offset, "segment": segment,
        }
        if fall_id in HYBRID:
            fall["alternativ_hybrid_erwartet_utc"] = HYBRID[fall_id]
        faelle.append(fall)
    ergebnis = u.pruefe_testvektoren({"testfaelle": faelle})
    assert ergebnis["anzahl"] == 19
    assert ergebnis["bestanden"] == 19
    assert ergebnis["fehler"] == []


def test_pruefe_negativfaelle_mit_katalogstruktur() -> None:
    ergebnis = u.pruefe_negativfaelle({"negative_testfaelle": NEGATIVE_KATALOG})
    assert ergebnis["anzahl"] == 6
    assert ergebnis["bestanden"] == 6
    assert ergebnis["fehler"] == []

    falsch = [dict(e) for e in NEGATIVE_KATALOG]
    falsch[0]["art"] = "ungueltiges_format"
    ergebnis_falsch = u.pruefe_negativfaelle({"negative_testfaelle": falsch})
    assert ergebnis_falsch["bestanden"] == 5
    assert any("falscher Abbruchgrund" in f for f in ergebnis_falsch["fehler"])


def test_bulk_parser_und_unabhaengige_referenz() -> None:
    labels = [fall[1] for fall in POSITIVE]
    serie = pd.Series(labels)
    _, _, utc_bulk, offsets_bulk = u._parse_labels_streng(serie)
    _, _, utc_ref, offsets_ref = u._pruefe_labels_unabhaengig(serie)
    for index, (_, label, erwartet, offset, segment) in enumerate(POSITIVE):
        assert utc_bulk.iloc[index] == erwartet
        assert utc_ref.iloc[index] == erwartet
        assert int(offsets_bulk.iloc[index]) == offset
        assert int(offsets_ref.iloc[index]) == offset
        assert u.label_nach_utc(label)[0] == erwartet
        assert u.segment_von_label(label) == segment
    with pytest.raises(ValueError, match="DST-Lücke"):
        u._parse_labels_streng(pd.Series(["2026-03-29T03:30:00Z"]))
    with pytest.raises(ValueError, match="DST-Lücke"):
        u._parse_labels_streng(pd.Series(["2026-10-25T03:30:00Z"]))
    with pytest.raises(ValueError, match="Format"):
        u._parse_labels_streng(pd.Series(["2026-12-11 22:00:00"]))
    with pytest.raises(ValueError, match="Sonntag"):
        u._parse_labels_streng(pd.Series(["2026-12-13T22:00:00Z"]))
    with pytest.raises(ValueError, match="ausserhalb 15..23"):
        u._parse_labels_streng(pd.Series(["2026-12-11T14:00:00Z"]))


@pytest.mark.skipif(not KATALOG_PFAD.is_file(), reason="Katalog-Artefakt nicht vorhanden")
def test_echter_katalog_alle_faelle() -> None:
    katalog = u.lade_katalog(KATALOG_PFAD)
    assert u.pruefe_testvektoren(katalog)["bestanden"] == 19
    assert u.pruefe_negativfaelle(katalog)["bestanden"] == 6
    assert u.pruefe_eventfaelle(katalog)["bestanden"] == 1
    assert len(katalog["testfaelle"]) == 19
    assert len(katalog["negative_testfaelle"]) == 6


def test_verarbeite_datei_schreibt_deterministisch_und_erhaelt_rest(
    quelle_ziel: tuple[Path, Path], tmp_path: Path,
) -> None:
    quelle, ziel = quelle_ziel
    eintrag = u.verarbeite_datei("AAA", quelle, ziel)
    ziel_datei = ziel / "Nasdaq" / "AAA.csv.gz"
    assert ziel_datei.is_file()
    assert eintrag["symbol"] == "AAA"
    assert eintrag["zeilen"] == 80
    assert eintrag["quelle_sha256"] == u._datei_hash(quelle / "Nasdaq" / "AAA.csv.gz")
    assert eintrag["ziel_sha256"] == u._datei_hash(ziel_datei)
    assert eintrag["ziel_sha256"] != eintrag["quelle_sha256"]
    assert eintrag["eet_zeilen"] + eintrag["eest_zeilen"] == 80
    assert sum(eintrag["segmente"].values()) == 80
    assert eintrag["segmente"]["N"] == 80
    assert eintrag["session_break_1"] == 0
    assert eintrag["von_utc"] == "2024-09-03T13:00:00Z"
    assert eintrag["bis_utc"].endswith("15:00:00Z")

    daten = gzip.decompress(ziel_datei.read_bytes())
    assert ziel_datei.read_bytes()[4:8] == b"\x00\x00\x00\x00"
    ziel_df = pd.read_csv(io.BytesIO(daten), dtype=str, keep_default_na=False)
    quelle_df = pd.read_csv(quelle / "Nasdaq" / "AAA.csv.gz", dtype=str, keep_default_na=False)
    assert list(ziel_df.columns) == list(u.SPALTEN)
    assert ziel_df["ts"].iloc[0] == "2024-09-03T13:00:00Z"
    assert ziel_df["ts"].iloc[1] == "2024-09-03T14:00:00Z"
    for spalte in u.RUHESPALTEN:
        assert ziel_df[spalte].tolist() == quelle_df[spalte].tolist()
    assert u._rest_hash(ziel_df) == u._rest_hash(quelle_df)
    assert eintrag["nicht_ts_sha256"] == u._rest_hash(ziel_df)

    zweite = tmp_path / "ziel2"
    eintrag2 = u.verarbeite_datei("AAA", quelle, zweite)
    assert eintrag2["ziel_sha256"] == eintrag["ziel_sha256"]
    assert (zweite / "Nasdaq" / "AAA.csv.gz").read_bytes() == ziel_datei.read_bytes()
    assert u._aggregat_aus_dateien(ziel, [eintrag]) == u._aggregat_hash(
        [eintrag], "ziel_sha256",
    )


def test_verarbeite_datei_ohne_schreiben(quelle_ziel: tuple[Path, Path]) -> None:
    quelle, ziel = quelle_ziel
    eintrag = u.verarbeite_datei("AAA", quelle, ziel, schreibe=False)
    assert eintrag["ziel_sha256"] is None
    assert not (ziel / "Nasdaq" / "AAA.csv.gz").exists()


def test_verarbeite_datei_fehlerfaelle(
    quelle_ziel: tuple[Path, Path], tmp_path: Path,
) -> None:
    quelle, ziel = quelle_ziel
    with pytest.raises(ValueError, match="Datei fehlt"):
        u.verarbeite_datei("FEHLT", quelle, ziel)

    kaputt = tmp_path / "kaputt"
    df = _frame(_labels())
    df.loc[1, "ts"] = df.loc[0, "ts"]
    _schreibe_gz(kaputt / "Nasdaq" / "DUP.csv.gz", df)
    with pytest.raises(ValueError, match="doppelte Zeitstempel"):
        u.verarbeite_datei("DUP", kaputt, ziel)

    falsch = tmp_path / "falsch"
    df2 = _frame(_labels()).drop(columns=["spread"])
    _schreibe_gz(falsch / "Nasdaq" / "SP.csv.gz", df2)
    with pytest.raises(ValueError, match="Spalten weichen ab"):
        u.verarbeite_datei("SP", falsch, ziel)

    sb = tmp_path / "sb"
    df3 = _frame(_labels())
    df3["session_break"] = df3["session_break"].astype(str)
    df3.loc[0, "session_break"] = "2"
    _schreibe_gz(sb / "Nasdaq" / "SB.csv.gz", df3)
    with pytest.raises(ValueError, match="session_break"):
        u.verarbeite_datei("SB", sb, ziel)

    leer = tmp_path / "leer"
    _schreibe_gz(leer / "Nasdaq" / "LEER.csv.gz", _frame([]).astype(str))
    with pytest.raises(ValueError, match="keine Zeilen"):
        u.verarbeite_datei("LEER", leer, ziel)


def test_verarbeite_datei_sonntag_und_stunde_werden_abgelehnt(tmp_path: Path) -> None:
    quelle, ziel = tmp_path / "q", tmp_path / "z"
    df = _frame(["2026-12-13T22:00:00Z"])
    _schreibe_gz(quelle / "Nasdaq" / "SON.csv.gz", df)
    with pytest.raises(ValueError, match="Sonntag"):
        u.verarbeite_datei("SON", quelle, ziel)
    df2 = _frame(["2026-12-11T14:00:00Z"])
    _schreibe_gz(quelle / "Nasdaq" / "STD.csv.gz", df2)
    with pytest.raises(ValueError, match="ausserhalb 15..23"):
        u.verarbeite_datei("STD", quelle, ziel)


def test_label_kurz_vor_mitternacht_bleibt_am_gleichen_tag() -> None:
    utc, offset = u.label_nach_utc("2026-12-11T23:00:00Z")
    assert utc[:10] == "2026-12-11"
    assert offset == 2


def test_lade_kandidaten_hash_und_fehler(tmp_path: Path) -> None:
    kandidaten = [{"symbol": "AAA", "klasse": "Nasdaq"}, {"symbol": "BBB"}]
    datei = tmp_path / "kandidaten.json"
    datei.write_text(json.dumps({
        "schema": "stufe1-kandidaten.v1",
        "kandidaten": kandidaten,
        "kandidaten_sha256": u._kandidaten_hash(kandidaten),
    }), encoding="utf-8")
    assert u.lade_kandidaten(datei) == ["AAA", "BBB"]

    falsch = tmp_path / "falsch.json"
    falsch.write_text(json.dumps({
        "schema": "stufe1-kandidaten.v1",
        "kandidaten": kandidaten,
        "kandidaten_sha256": "0" * 64,
    }), encoding="utf-8")
    with pytest.raises(SystemExit, match="kandidaten_sha256"):
        u.lade_kandidaten(falsch)

    doppelt = tmp_path / "doppelt.json"
    doppelt.write_text(json.dumps({
        "schema": "stufe1-kandidaten.v1",
        "kandidaten": [{"symbol": "AAA"}, {"symbol": "AAA"}],
        "kandidaten_sha256": u._kandidaten_hash([{"symbol": "AAA"}, {"symbol": "AAA"}]),
    }), encoding="utf-8")
    with pytest.raises(SystemExit, match="doppelte"):
        u.lade_kandidaten(doppelt)


def test_verarbeite_datei_nutzt_strengen_bulkpfad(tmp_path: Path) -> None:
    quelle, ziel = tmp_path / "q", tmp_path / "z"
    df = _frame(["2026-03-29T03:30:00Z"])
    _schreibe_gz(quelle / "Nasdaq" / "DST.csv.gz", df)
    with pytest.raises(ValueError, match="DST-Lücke"):
        u.verarbeite_datei("DST", quelle, ziel)


def test_lade_katalog_und_qualitaet_schema(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="nicht lesbar"):
        u.lade_katalog(tmp_path / "fehlt.json")
    katalog = tmp_path / "katalog.json"
    katalog.write_text(json.dumps({"schema": "falsch"}), encoding="utf-8")
    with pytest.raises(SystemExit, match="Schema"):
        u.lade_katalog(katalog)
    qual = tmp_path / "qual.json"
    qual.write_text(json.dumps({"schema": "falsch"}), encoding="utf-8")
    with pytest.raises(SystemExit, match="Schema"):
        u.lade_qualitaet(qual)


def test_warnungskategorien() -> None:
    assert u.warnungskategorie("14.3 % Lücken im Zeitraster (Wochenenden/Feiertage?)") == "luecken"
    assert u.warnungskategorie("1 Sprünge über 25.0 % (Split oder Datenfehler?)") == "spruenge"
    assert u.warnungskategorie("Keine Kerzen in 2019 — mehrjährige Reihe") == "jahresluecke"
    assert u.warnungskategorie("Jüngste Kerze 26.0 h alt — Daten veraltet") == "veraltet"
    assert u.warnungskategorie("etwas anderes") == "sonstiges"


def test_baue_manifest_und_schema(quelle_ziel: tuple[Path, Path], tmp_path: Path) -> None:
    quelle, ziel = quelle_ziel
    eintrag = u.verarbeite_datei("AAA", quelle, ziel)
    katalog = {
        "segmente": [
            {"id": "N", "status": "BESTAETIGT", "flag": "new_grid_verified"},
            {"id": "O-post", "status": "SERVERREGEL_BESTAETIGT_ARCHIVRASTER_STARR",
             "flag": "altbestand_serverregel_bestaetigt"},
            {"id": "O-pre", "status": "UNVERIFIED",
             "flag": "altbestand_zeitbasis_annahme_unverified"},
            {"id": "O-gesamt", "flag": "altbestand"},
        ],
        "invarianten": {
            "dateien": 1, "zeilen": 80, "eet_zeilen": eintrag["eet_zeilen"],
            "eest_zeilen": eintrag["eest_zeilen"],
            "session_break_1_zeilen": 0,
            "segmente": {
                "neu": 80, "altbestand": 0, "alt_pre_2014": 0,
                "alt_post_2014": 0, "alt_pre_2014_dateien": 0,
            },
            "holdout": {"dev_n_utc_erwartet": eintrag["dev_n"]},
        },
    }
    manifest = u.baue_manifest(
        [eintrag], katalog, quelle_basis=quelle, ziel_basis=ziel,
        kandidaten_pfad=tmp_path / "k.json", katalog_pfad=tmp_path / "kat.json",
        qualitaet_sha="a" * 64, symbole=["AAA"],
    )
    assert manifest["schema"] == "stufe1-umrechnungsmanifest.v1"
    assert manifest["regel"]["zeitzone"] == "Europe/Athens"
    assert manifest["regel"]["tzdata_version"]
    assert manifest["status"]["altbestand_vor_2014_unverified"] is True
    assert manifest["status"]["nutzung_utc_sensitiv_o_pre"] == "gesperrt_bis_freigabe"
    seg = {e["id"]: e for e in manifest["segmente"]}
    assert seg["O-pre"]["status"] == "UNVERIFIED"
    assert seg["O-pre"]["zeilen"] == 0
    assert seg["N"]["zeilen"] == 80
    assert manifest["summen"]["zeilen"] == 80
    assert manifest["quelle"]["qualitaet_bindung_sha256"] == "a" * 64
    assert manifest["ziel"]["sha256_gesamt"] == u._aggregat_hash([eintrag], "ziel_sha256")
    assert manifest["dateien"][0]["symbol"] == "AAA"
    u._pruefe_build_gegen_katalog(manifest, katalog)

    kaputt = json.loads(json.dumps(katalog))
    kaputt["invarianten"]["zeilen"] = 81
    with pytest.raises(ValueError, match="weicht vom Katalog ab"):
        u._pruefe_build_gegen_katalog(manifest, kaputt)


def test_pruefe_symbol_abnahme_auf_synthetischer_datei(
    quelle_ziel: tuple[Path, Path],
) -> None:
    from orakel.config import load_config
    from orakel.kern.data import pruefe_daten

    quelle, ziel = quelle_ziel
    eintrag = u.verarbeite_datei("AAA", quelle, ziel)
    stand = pd.Timestamp("2024-12-01T00:00:00Z")
    cfg = load_config("config.toml").fuer_zeitrahmen("H1")
    tgt = pd.read_csv(ziel / "Nasdaq" / "AAA.csv.gz", dtype=str, keep_default_na=False)
    qual_df = pd.DataFrame({
        "ts": pd.to_datetime(tgt["ts"], format=u.TS_FORMAT, utc=True),
        "open": pd.to_numeric(tgt["open"]), "high": pd.to_numeric(tgt["high"]),
        "low": pd.to_numeric(tgt["low"]), "close": pd.to_numeric(tgt["close"]),
        "volume": pd.to_numeric(tgt["tick_volume"]),
    })
    q = pruefe_daten(qual_df, "AAA", cfg, timeframe="H1", jetzt=stand)
    kategorien = sorted({u.warnungskategorie(w) for w in q.warnungen})
    ergebnis = u._pruefe_symbol_abnahme(
        "AAA", quelle, ziel, eintrag, cfg, stand,
        {"AAA": kategorien}, [],
    )
    assert ergebnis["pruef_fehler"] == []
    assert ergebnis["bindungs_fehler"] == []
    assert ergebnis["qualitaet_fehler"] == []
    assert ergebnis["naT"] == 0
    assert ergebnis["duplikate"] == 0
    assert ergebnis["nicht_ts_abweichung"] == 0
    assert ergebnis["session_break_1"] == 0
    assert ergebnis["qualitaet"]["kategorien"] == kategorien
    assert ergebnis["takt_modus_geaendert"] == 0

    kaputt = dict(eintrag)
    kaputt["zeilen"] = 1
    geaendert = u._pruefe_symbol_abnahme(
        "AAA", quelle, ziel, kaputt, cfg, stand, {"AAA": kategorien}, [],
    )
    assert any("Manifestfeld zeilen" in f for f in geaendert["bindungs_fehler"])


def test_erzeuge_version_lehnt_bestehendes_ziel_ab(tmp_path: Path) -> None:
    ziel = tmp_path / "h1-utc"
    ziel.mkdir()
    with pytest.raises(SystemExit, match="existiert bereits"):
        u.erzeuge_version(
            tmp_path / "q", ziel, tmp_path / "k.json", tmp_path / "kat.json",
            tmp_path / "qual.json", tmp_path / "config.toml", tmp_path / "b.json",
        )


def test_erzeuge_version_raeumt_staging_bei_fehler_auf(tmp_path: Path) -> None:
    kandidaten = [{"symbol": "FEHLT"}]
    kandidaten_datei = tmp_path / "k.json"
    kandidaten_datei.write_text(json.dumps({
        "schema": "stufe1-kandidaten.v1", "kandidaten": kandidaten,
        "kandidaten_sha256": u._kandidaten_hash(kandidaten),
    }), encoding="utf-8")
    katalog = {
        "schema": "stufe1-umrechnungsplan-testfaelle.v1",
        "regel": {}, "segmente": [], "testfaelle": [], "negative_testfaelle": [],
        "event_testfaelle": [], "quelle": {},
        "invarianten": {"dateien": 1},
    }
    katalog_datei = tmp_path / "kat.json"
    katalog_datei.write_text(json.dumps(katalog), encoding="utf-8")
    qual = tmp_path / "qual.json"
    qual.write_text(json.dumps({"schema": "stufe1-qualitaet.v1", "kandidaten": []}),
                    encoding="utf-8")
    quelle = tmp_path / "quelle"
    (quelle / "Nasdaq").mkdir(parents=True)
    ziel = tmp_path / "ziel"
    bericht = tmp_path / "bericht.json"
    with pytest.raises(ValueError, match="Datei fehlt"):
        u.erzeuge_version(
            quelle, ziel, kandidaten_datei, katalog_datei, qual,
            Path("config.toml"), bericht, arbeiter=1,
        )
    assert not ziel.exists()
    assert list(tmp_path.glob(".h1-utc-*")) == []
    assert not bericht.exists()


def test_hilfsfunktionen_summen_und_manifest_pruefung() -> None:
    assert u._manifest_summen_aus_bericht({"summen": {"zeilen": 1}}, {"zeilen": 2}) != []
    assert u._aggregat_hash([{"symbol": "B", "ziel_sha256": "x"},
                             {"symbol": "A", "ziel_sha256": "y"}], "ziel_sha256") == \
        u._aggregat_hash([{"symbol": "A", "ziel_sha256": "y"},
                          {"symbol": "B", "ziel_sha256": "x"}], "ziel_sha256")
    assert u._quote_ueber_dreifachem_median(pd.Series([], dtype=float)) == 0.0
    assert u._quote_ueber_dreifachem_median(pd.Series([3600.0, 3600.0])) == 0.0
    assert u._tzdata_version()
    assert hashlib.sha256(b"x").hexdigest() == u._text_hash("x")
    assert u._summen([])["von_label"] == ""
    eintraege = [
        {"symbol": "B", "zeilen": 2, "eet_zeilen": 2, "eest_zeilen": 0,
         "session_break_1": 0, "dev_n": 2,
         "segmente": {"O-pre": 0, "O-post": 0, "N": 2},
         "von_label": "2025-01-01T16:00:00Z", "bis_label": "2025-01-02T16:00:00Z",
         "von_utc": "2025-01-01T14:00:00Z", "bis_utc": "2025-01-02T14:00:00Z"},
        {"symbol": "A", "zeilen": 1, "eet_zeilen": 1, "eest_zeilen": 0,
         "session_break_1": 0, "dev_n": 1,
         "segmente": {"O-pre": 1, "O-post": 0, "N": 0},
         "von_label": "2010-01-01T16:00:00Z", "bis_label": "2010-01-01T16:00:00Z",
         "von_utc": "2010-01-01T14:00:00Z", "bis_utc": "2010-01-01T14:00:00Z"},
    ]
    summen = u._summen(eintraege)
    assert summen["von_label"] == "2010-01-01T16:00:00Z"
    assert summen["bis_label"] == "2025-01-02T16:00:00Z"
    assert summen["von_utc"] == "2010-01-01T14:00:00Z"
    assert summen["bis_utc"] == "2025-01-02T14:00:00Z"


def test_pruefe_gruppen_erzwingt_vollstaendigkeit() -> None:
    faelle = []
    for fall_id, label, erwartet, offset, segment in POSITIVE:
        fall = {
            "id": fall_id, "label": label, "erwartet_utc": erwartet,
            "offset_stunden": offset, "segment": segment,
        }
        if fall_id in HYBRID:
            fall["alternativ_hybrid_erwartet_utc"] = HYBRID[fall_id]
        faelle.append(fall)
    katalog = {"testfaelle": faelle, "negative_testfaelle": NEGATIVE_KATALOG}
    vektoren = u.pruefe_testvektoren(katalog)
    negativ = u.pruefe_negativfaelle(katalog)
    assert u.pruefe_gruppen(katalog, vektoren, negativ) == {
        tid: [] for tid in ("T01", "T02", "T03", "T04", "T05")
    }
    leer = {"testfaelle": [], "negative_testfaelle": []}
    fehler = u.pruefe_gruppen(
        leer, u.pruefe_testvektoren(leer), u.pruefe_negativfaelle(leer),
    )
    for tid in ("T01", "T02", "T03", "T04", "T05"):
        assert fehler[tid]


def test_pruefe_kandidatenbindung(tmp_path: Path) -> None:
    kandidaten = [{"symbol": "AAA"}, {"symbol": "BBB"}]
    datei = tmp_path / "kandidaten.json"
    datei.write_text(json.dumps({
        "schema": "stufe1-kandidaten.v1", "kandidaten": kandidaten,
        "kandidaten_sha256": u._kandidaten_hash(kandidaten),
    }), encoding="utf-8")
    manifest = {
        "dateien": [{"symbol": "AAA"}, {"symbol": "BBB"}],
        "quelle": {
            "dateien": 2, "symbole_sha256": u._text_hash("AAA\nBBB\n"),
        },
    }
    assert u.pruefe_kandidatenbindung(manifest, datei) == []
    manifest["dateien"][1]["symbol"] = "CCC"
    assert u.pruefe_kandidatenbindung(manifest, datei)
    assert not u._pruefe_db_ledger(tmp_path / "fehlt.db")["ok"]


def test_pruefe_db_ledger_readonly(tmp_path: Path) -> None:
    db = tmp_path / "ledger.db"
    con = sqlite3.connect(db)
    con.executescript(
        "CREATE TABLE datenimporte (symbol TEXT, zeitrahmen TEXT, zeitzone TEXT, kerzen INT);"
        "CREATE TABLE kerzen (symbol TEXT, zeitrahmen TEXT, ts TEXT, "
        "PRIMARY KEY (symbol, zeitrahmen, ts));"
        "INSERT INTO datenimporte VALUES ('EURUSD', 'M15', 'Europe/Athens', 98409);"
        "WITH RECURSIVE n(x) AS (SELECT 0 UNION ALL SELECT x + 1 FROM n WHERE x < 98408) "
        "INSERT INTO kerzen SELECT 'EURUSD', 'M15', printf('%06d', x) FROM n;"
    )
    con.commit()
    con.close()
    info = u._pruefe_db_ledger(db)
    assert info["ok"] is True
    assert info["importe"] == 1
    assert info["kerzen"] == 98409
    con = sqlite3.connect(db)
    con.execute("DELETE FROM kerzen WHERE ts = '000000'")
    con.commit()
    con.close()
    kaputt = u._pruefe_db_ledger(db)
    assert kaputt["ok"] is False
    assert kaputt["fehler"]


@pytest.mark.skipif(not KANDIDATEN_PFAD.is_file(), reason="Kandidaten-Artefakt fehlt")
def test_echte_kandidatenliste() -> None:
    symbole = u.lade_kandidaten(KANDIDATEN_PFAD)
    assert len(symbole) == 1206
    assert len(set(symbole)) == 1206


@pytest.mark.skipif(not QUALITAET_PFAD.is_file(), reason="Qualitaets-Artefakt fehlt")
def test_echter_qualitaets_hash_und_umfang() -> None:
    q = u.lade_qualitaet(QUALITAET_PFAD)
    assert q["schema"] == "stufe1-qualitaet.v1"
    assert len(q["kandidaten"]) == 1206
    assert u._datei_hash(QUALITAET_PFAD) == (
        "8afc866735987cde287577dc67edde090743c5075068409786dc1fb6da39751f"
    )
