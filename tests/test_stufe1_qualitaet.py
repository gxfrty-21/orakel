"""Prüft die Datenqualitätsprüfung der Stufe-1-Kandidaten auf Seite A."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from stufe1_qualitaet import kandidaten_hash, main  # noqa: E402
from stufe1_universum import baue_universum, seite  # noqa: E402

STAND = "2024-03-04T00:00:00Z"


def frei() -> dict:
    return {
        "frei": True, "lauf_ordner": "test", "status": "fertig", "phase": "fertig",
        "h1_fertig": 10, "h1_gesamt": 10, "aktualisiert_utc": None,
    }


def gueltige_namen() -> list[str]:
    namen: list[str] = []
    nummer = 0
    while len({seite(n) for n in namen}) < 2:
        namen.append(f"ZQ{nummer}")
        nummer += 1
    return namen


def schreibe_reihe(ordner: Path, symbol: str) -> Path:
    ts = list(pd.date_range("2023-01-01", periods=8_000, freq="1h", tz="UTC"))
    ts += list(pd.date_range("2024-01-01", periods=1_500, freq="1h", tz="UTC"))
    df = pd.DataFrame({
        "ts": ts,
        "open": 100.0,
        "high": 100.5,
        "low": 99.5,
        "close": 100.0,
        "tick_volume": 100.0,
        "real_volume": 20_000.0,
        "spread": 1,
    })
    ziel = ordner / f"{symbol}.csv.gz"
    df.to_csv(ziel, index=False, compression="gzip")
    return ziel


def eingefrorener_stand(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Legt H1-Reihen und eingefrorene Berichte mit je einem A- und B-Symbol an."""
    basis = tmp_path / "h1"
    ordner = basis / "Nasdaq"
    ordner.mkdir(parents=True)
    namen = gueltige_namen()
    for symbol in namen:
        schreibe_reihe(ordner, symbol)
    ausgabe = tmp_path / "pruefung"
    baue_universum(
        basis, ausgabe, klasse="Nasdaq",
        handelbar={symbol: 4 for symbol in namen}, handelbar_pfad="handel.json",
        datenstand=frei(),
    )
    return basis, ausgabe / "universum.json", ausgabe / "kandidaten-A.json"


def argumente(
    basis: Path, universum: Path, kandidaten: Path, ausgabe: Path,
) -> list[str]:
    return [
        "--daten", str(basis), "--klasse", "Nasdaq",
        "--universum", str(universum), "--kandidaten", str(kandidaten),
        "--config", str(ROOT / "config.toml"), "--ausgabe", str(ausgabe),
        "--stand", STAND,
    ]


def test_prueft_nur_seite_a_und_schreibt_bericht(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    a_symbol = next(
        e["symbol"] for e in json.loads(kandidaten.read_text(encoding="utf-8"))["kandidaten"]
    )
    b_symbol = next(n for n in gueltige_namen() if seite(n) == "B")
    (basis / "Nasdaq" / f"{b_symbol}.csv.gz").unlink()
    ausgabe = tmp_path / "qualitaet"

    assert main(argumente(basis, universum, kandidaten, ausgabe)) == 0

    bericht = json.loads((ausgabe / "qualitaet-A.json").read_text(encoding="utf-8"))
    z = bericht["zusammenfassung"]
    assert z["freigegeben"] is True
    assert z["kandidaten"] == 1
    assert z["bestanden"] == 1
    assert z["fehlerhaft"] == 0
    assert [e["symbol"] for e in bericht["kandidaten"]] == [a_symbol]
    assert b_symbol not in [e["symbol"] for e in bericht["kandidaten"]]
    assert bericht["kandidaten"][0]["ok"] is True
    assert bericht["kandidaten"][0]["kerzen_dev"] == 8_000
    assert "Seite B wurde nicht gelesen" in bericht["hinweis"]


def test_unmoegliche_kerze_macht_den_lauf_ungueltig(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    a_symbol = json.loads(kandidaten.read_text(encoding="utf-8"))["kandidaten"][0]["symbol"]
    pfad = basis / "Nasdaq" / f"{a_symbol}.csv.gz"
    df = pd.read_csv(pfad)
    df.loc[10, "high"] = df.loc[10, "low"] - 1.0
    df.to_csv(pfad, index=False, compression="gzip")
    ausgabe = tmp_path / "qualitaet"

    assert main(argumente(basis, universum, kandidaten, ausgabe)) == 1

    bericht = json.loads((ausgabe / "qualitaet-A.json").read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["freigegeben"] is False
    assert bericht["zusammenfassung"]["fehlerarten"]["unmoegliche_kerzen"] == 1
    assert any("unmöglichem" in f for f in bericht["kandidaten"][0]["fehler"])


def test_abweichung_vom_eingefrorenen_stand_wird_gemeldet(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    a_symbol = json.loads(kandidaten.read_text(encoding="utf-8"))["kandidaten"][0]["symbol"]
    pfad = basis / "Nasdaq" / f"{a_symbol}.csv.gz"
    df = pd.read_csv(pfad).iloc[:-1]
    df.to_csv(pfad, index=False, compression="gzip")
    ausgabe = tmp_path / "qualitaet"

    assert main(argumente(basis, universum, kandidaten, ausgabe)) == 1

    bericht = json.loads((ausgabe / "qualitaet-A.json").read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["freigegeben"] is False
    assert bericht["zusammenfassung"]["fehlerarten"]["abweichung"] >= 1
    assert any(
        "Abweichung zum eingefrorenen Stand" in f
        for f in bericht["kandidaten"][0]["fehler"]
    )


def test_inhaltsaenderung_bei_gleicher_zeilenzahl_wird_erkannt(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    a_symbol = json.loads(kandidaten.read_text(encoding="utf-8"))["kandidaten"][0]["symbol"]
    pfad = basis / "Nasdaq" / f"{a_symbol}.csv.gz"
    df = pd.read_csv(pfad)
    df.loc[10, ["open", "high", "low", "close"]] = [101.0, 101.5, 100.5, 101.0]
    df.to_csv(pfad, index=False, compression="gzip")
    ausgabe = tmp_path / "qualitaet"

    assert main(argumente(basis, universum, kandidaten, ausgabe)) == 1

    bericht = json.loads((ausgabe / "qualitaet-A.json").read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["freigegeben"] is False
    assert bericht["zusammenfassung"]["fehlerarten"]["abweichung"] >= 1
    assert any(
        "datei_sha256" in f or "reihen_sha256" in f
        for f in bericht["kandidaten"][0]["fehler"]
    )


def test_doppelte_rohzeile_wird_vor_der_normalisierung_erkannt(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    a_symbol = json.loads(kandidaten.read_text(encoding="utf-8"))["kandidaten"][0]["symbol"]
    pfad = basis / "Nasdaq" / f"{a_symbol}.csv.gz"
    df = pd.read_csv(pfad)
    df = pd.concat([df.iloc[:11], df.iloc[[10]], df.iloc[11:]]).reset_index(drop=True)
    df.to_csv(pfad, index=False, compression="gzip")
    ausgabe = tmp_path / "qualitaet"

    assert main(argumente(basis, universum, kandidaten, ausgabe)) == 1

    bericht = json.loads((ausgabe / "qualitaet-A.json").read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["fehlerarten"]["doppelte_zeitstempel"] == 1


def test_manipulierte_kandidatenliste_wird_abgelehnt(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    daten = json.loads(kandidaten.read_text(encoding="utf-8"))
    daten["kandidaten"][0]["preis_median_usd"] = 1.0
    kandidaten.write_text(json.dumps(daten), encoding="utf-8")
    ausgabe = tmp_path / "qualitaet"

    with pytest.raises(SystemExit, match="kandidaten_sha256"):
        main(argumente(basis, universum, kandidaten, ausgabe))


def test_fehlende_kandidatendatei_wird_gemeldet(tmp_path: Path) -> None:
    basis, universum, kandidaten = eingefrorener_stand(tmp_path)
    a_symbol = json.loads(kandidaten.read_text(encoding="utf-8"))["kandidaten"][0]["symbol"]
    (basis / "Nasdaq" / f"{a_symbol}.csv.gz").unlink()
    ausgabe = tmp_path / "qualitaet"

    assert main(argumente(basis, universum, kandidaten, ausgabe)) == 1

    bericht = json.loads((ausgabe / "qualitaet-A.json").read_text(encoding="utf-8"))
    assert bericht["zusammenfassung"]["freigegeben"] is False
    assert bericht["zusammenfassung"]["fehlerarten"]["datei"] == 1


def test_kandidaten_hash_ist_reihenfolge_unabhaengig_der_schluessel() -> None:
    liste = [{"symbol": "A", "kerzen_dev": 8_000}]
    assert kandidaten_hash(liste) == kandidaten_hash(
        [{"kerzen_dev": 8_000, "symbol": "A"}]
    )
    assert kandidaten_hash(liste) != kandidaten_hash(
        [{"symbol": "A", "kerzen_dev": 7_999}]
    )
