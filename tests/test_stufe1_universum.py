"""Prüft den Universumsfilter aus dem Prüfplan mit kleinen Reihen."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from stufe1_universum import (  # noqa: E402
    baue_universum,
    finde_lauf_ordner,
    kennzahlen,
    lade_handelbar,
    main,
    pruefe_datenstand,
    pruefe_datei,
    regeln_hash,
    seite,
    zeige_zeit,
)

STICHTAG = "2024-01-01T00:00:00Z"
ENDE = "2026-12-12T00:00:00Z"


def frei() -> dict:
    return {
        "frei": True, "lauf_ordner": "test", "status": "fertig", "phase": "fertig",
        "h1_fertig": 10, "h1_gesamt": 10, "aktualisiert_utc": None,
    }


def schreibe_reihe(
    ordner: Path, symbol: str, *, preis: float = 100.0, volumen: float = 1_000.0,
    dev_kerzen: int = 8_200, holdout_kerzen: int = 1_600, tick: float = 100.0,
) -> Path:
    """H1-Reihe mit Entwicklungsteil ab 2023 und versiegeltem Teil ab 2024."""
    ts = list(pd.date_range("2023-01-01", periods=dev_kerzen, freq="1h", tz="UTC"))
    ts += list(pd.date_range("2024-01-02", periods=holdout_kerzen, freq="1h", tz="UTC"))
    df = pd.DataFrame({
        "ts": ts,
        "open": preis,
        "high": preis * 1.01,
        "low": preis * 0.99,
        "close": preis,
        "tick_volume": tick,
        "real_volume": volumen,
        "spread": 1,
    })
    ziel = ordner / f"{symbol}.csv.gz"
    df.to_csv(ziel, index=False, compression="gzip")
    return ziel


def handelbar_fuer(ordner: Path, **abweichend: int | None) -> dict[str, int | None]:
    """Handelsliste für alle Reihen im Ordner; ``abweichend`` setzt Ausnahmen."""
    namen = {p.name[: -len(".csv.gz")] for p in ordner.glob("*.csv.gz")}
    werte: dict[str, int | None] = {name: 4 for name in namen}
    werte.update(abweichend)
    return werte


def grenz_reihe() -> pd.DataFrame:
    """Je eine Kerze am Tag: 8.000 vor 2024, 1.500 danach, Kurs 1, Umsatz 1 Mio."""
    ts = list(pd.date_range("2002-01-01", periods=8_000, freq="1D", tz="UTC"))
    ts += list(pd.date_range("2024-01-01", periods=1_500, freq="1D", tz="UTC"))
    return pd.DataFrame({"ts": ts, "close": 1.0, "real_volume": 1_000_000.0})


def pruefe(df: pd.DataFrame) -> dict:
    return pruefe_datei(
        "XYZ", df, zeige_zeit(STICHTAG), zeige_zeit("2030-01-01T00:00:00Z"),
        mindest_preis=1.0, mindest_umsatz=1_000_000.0,
        mindest_kerzen_dev=8_000, mindest_kerzen_holdout=1_500,
        handelbar={"XYZ": 4},
    )


def fortschritt(tmp_path: Path, **werte: object) -> Path:
    daten = {
        "status": "laeuft", "phase": "h1",
        "aktualisiert_utc": "2026-12-13T09:00:00Z",
        "zaehler": {"h1_fertig": 42, "h1_gesamt": 100},
    }
    daten.update(werte)
    ziel = tmp_path / "progress.json"
    ziel.write_text(json.dumps(daten), encoding="utf-8")
    return ziel


@pytest.fixture()
def reihen(tmp_path: Path) -> Path:
    ordner = tmp_path / "h1" / "Nasdaq"
    ordner.mkdir(parents=True)
    schreibe_reihe(ordner, "ZCHEAP", preis=0.5, volumen=1_000_000.0)
    schreibe_reihe(ordner, "ZTHIN", preis=100.0, volumen=10.0, tick=1_000_000.0)
    schreibe_reihe(ordner, "ZSHORT", dev_kerzen=5_000)
    schreibe_reihe(ordner, "ZSHORTH", holdout_kerzen=500)
    schreibe_reihe(ordner, "ZNOTRADE", preis=50.0, volumen=2_000.0)
    schreibe_reihe(ordner, "AAPL")
    return ordner


def gueltige_namen() -> list[str]:
    """So viele gute Symbole, bis beide Seiten A und B belegt sind."""
    namen: list[str] = []
    nummer = 0
    while len({seite(n) for n in namen}) < 2:
        namen.append(f"ZGOOD{nummer}")
        nummer += 1
    return namen


def codes(eintrag: dict) -> set[str]:
    return {grund["code"] for grund in eintrag["gruende"]}


def test_filter_und_gruende(reihen: Path, tmp_path: Path) -> None:
    for symbol in gueltige_namen():
        schreibe_reihe(reihen, symbol)
    bericht = baue_universum(
        tmp_path / "h1", tmp_path / "aus", klasse="Nasdaq",
        handelbar=handelbar_fuer(reihen), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    nach_symbol = {e["symbol"]: e for e in bericht["symbole"]}
    gute = gueltige_namen()
    assert all(nach_symbol[n]["aufgenommen"] for n in gute)
    assert codes(nach_symbol["ZCHEAP"]) == {"kurs"}
    assert codes(nach_symbol["ZTHIN"]) == {"umsatz"}
    assert codes(nach_symbol["ZSHORT"]) == {"kerzen_dev"}
    assert codes(nach_symbol["ZSHORTH"]) == {"kerzen_holdout"}
    assert codes(nach_symbol["AAPL"]) == {"ausgeschlossen"}
    assert nach_symbol["ZNOTRADE"]["aufgenommen"]
    z = bericht["zusammenfassung"]
    assert z["aufgenommen"] == len(gute) + 1
    assert z["a"] + z["b"] == len(gute) + 1
    assert z["reihen"] == len(bericht["symbole"])
    assert z["gruende"]["ausgeschlossen"] == 1
    assert bericht["regeln"]["handelbar_datei"] == "test.json"


def test_ohne_handelsliste_bricht_ab(reihen: Path, tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="Handelsliste fehlt"):
        baue_universum(
            tmp_path / "h1", tmp_path / "aus",
            handelbar={}, handelbar_pfad="",
            datenstand=frei(),
        )


def test_ohne_freien_datenstand_bricht_ab(reihen: Path, tmp_path: Path) -> None:
    for stand in ({}, {"frei": False}):
        with pytest.raises(SystemExit, match="nicht freigegeben"):
            baue_universum(
                tmp_path / "h1", tmp_path / "aus",
                handelbar=handelbar_fuer(reihen), handelbar_pfad="test.json",
                datenstand=stand,
            )


def test_handelsliste_wird_geprueft(reihen: Path, tmp_path: Path) -> None:
    for symbol in gueltige_namen():
        schreibe_reihe(reihen, symbol)
    bericht = baue_universum(
        tmp_path / "h1", tmp_path / "aus", klasse="Nasdaq",
        handelbar=handelbar_fuer(reihen, ZNOTRADE=1), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    nach_symbol = {e["symbol"]: e for e in bericht["symbole"]}
    assert "trade_mode" in codes(nach_symbol["ZNOTRADE"])
    assert all(nach_symbol[n]["aufgenommen"] for n in gueltige_namen())


def test_handelbar_liest_symbols_json(tmp_path: Path) -> None:
    datei = tmp_path / "symbols.json"
    datei.write_text(json.dumps({"symbole": [
        {"name": "MSFT", "klasse": "Nasdaq", "trade_mode": 4},
        {"name": "IWM", "klasse": "Nasdaq", "trade_mode": -1},
    ]}), encoding="utf-8")
    assert lade_handelbar(datei) == {"MSFT": 4, "IWM": -1}

    datei.write_text(json.dumps({"MSFT": "ja"}), encoding="utf-8")
    with pytest.raises(SystemExit, match="keine Zahl"):
        lade_handelbar(datei)

    datei.write_text(json.dumps({"symbole": [{"name": "MSFT"}]}), encoding="utf-8")
    with pytest.raises(SystemExit, match="trade_mode fehlt"):
        lade_handelbar(datei)

    datei.write_text(json.dumps([]), encoding="utf-8")
    with pytest.raises(SystemExit, match="leer"):
        lade_handelbar(datei)

    datei.write_text("kein json", encoding="utf-8")
    with pytest.raises(SystemExit, match="nicht lesbar"):
        lade_handelbar(datei)

    datei.write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(SystemExit, match="kein gültiger Symbolname"):
        lade_handelbar(datei)

    datei.write_text(json.dumps([""]), encoding="utf-8")
    with pytest.raises(SystemExit, match="kein gültiger Symbolname"):
        lade_handelbar(datei)

    datei.write_text(
        json.dumps({"symbole": [{"name": 123, "trade_mode": 4}]}), encoding="utf-8",
    )
    with pytest.raises(SystemExit, match="gültigen Symbolnamen"):
        lade_handelbar(datei)


def test_datenstand_muss_h1_fertig_sein(tmp_path: Path) -> None:
    fortschritt(tmp_path)
    with pytest.raises(SystemExit, match="nicht fertig"):
        pruefe_datenstand(tmp_path)

    fortschritt(tmp_path, phase="konto", zaehler={"h1_fertig": 0, "h1_gesamt": 0})
    with pytest.raises(SystemExit, match="nicht fertig"):
        pruefe_datenstand(tmp_path)

    fortschritt(tmp_path, phase="m1", zaehler={"h1_fertig": 100, "h1_gesamt": 100})
    stand = pruefe_datenstand(tmp_path)
    assert stand["frei"] is True
    assert stand["h1_fertig"] == 100

    fortschritt(tmp_path, phase="m1", zaehler={"h1_fertig": 105, "h1_gesamt": 100})
    ueberhang = pruefe_datenstand(tmp_path)
    assert ueberhang["frei"] is True
    assert ueberhang["h1_fertig"] == 105

    fortschritt(tmp_path, status="fertig", phase="fertig",
                zaehler={"h1_fertig": 100, "h1_gesamt": 100})
    assert pruefe_datenstand(tmp_path)["frei"] is True

    (tmp_path / "progress.json").write_text("kein json", encoding="utf-8")
    with pytest.raises(SystemExit, match="nicht lesbar"):
        pruefe_datenstand(tmp_path)

    (tmp_path / "progress.json").write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(SystemExit, match="nicht lesbar"):
        pruefe_datenstand(tmp_path)

    fortschritt(tmp_path, zaehler={"h1_fertig": "viele", "h1_gesamt": 100})
    with pytest.raises(SystemExit, match="nicht fertig"):
        pruefe_datenstand(tmp_path)

    (tmp_path / "progress.json").unlink()
    with pytest.raises(SystemExit, match="Fortschritt fehlt"):
        pruefe_datenstand(tmp_path)


def test_lauf_ordner_wird_ueber_daten_gefunden(tmp_path: Path) -> None:
    fortschritt(tmp_path)
    (tmp_path / "h1" / "Nasdaq").mkdir(parents=True)
    assert finde_lauf_ordner(tmp_path / "h1") == tmp_path.resolve()

    (tmp_path / "progress.json").unlink()
    with pytest.raises(SystemExit, match="Kein Fortschritt"):
        finde_lauf_ordner(tmp_path / "h1")


def test_ausgaben_enthalten_nur_a(reihen: Path, tmp_path: Path) -> None:
    for symbol in gueltige_namen():
        schreibe_reihe(reihen, symbol)
    ausgabe = tmp_path / "aus"
    bericht = baue_universum(
        tmp_path / "h1", ausgabe, klasse="Nasdaq",
        handelbar=handelbar_fuer(reihen), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    universum = json.loads((ausgabe / "universum.json").read_text(encoding="utf-8"))
    kandidaten = json.loads((ausgabe / "kandidaten-A.json").read_text(encoding="utf-8"))
    assert universum["schema"] == "stufe1-universum.v1"
    assert universum["kandidaten_a_sha256"] == kandidaten["kandidaten_sha256"]
    assert universum["daten_hash"] == kandidaten["daten_hash"]
    assert universum["symbolliste_sha256"] == kandidaten["symbolliste_sha256"]
    assert kandidaten["phase"] == "universum"
    assert "paare-A.json" in kandidaten["hinweis"]
    erwartet = sorted(
        e["symbol"] for e in bericht["symbole"]
        if e["aufgenommen"] and e["seite"] == "A"
    )
    assert [k["symbol"] for k in kandidaten["kandidaten"]] == erwartet
    assert bericht["zusammenfassung"]["a"] == len(erwartet)
    assert bericht["zusammenfassung"]["b"] >= 1
    assert all(
        len(e["datei_sha256"]) == 64 and len(e["reihen_sha256"]) == 64
        for e in bericht["symbole"]
    )


def test_daten_hash_folgt_dem_inhalt(reihen: Path, tmp_path: Path) -> None:
    kopie = tmp_path / "kopie"
    (kopie / "Nasdaq").mkdir(parents=True)
    for datei in reihen.glob("*.csv.gz"):
        (kopie / "Nasdaq" / datei.name).write_bytes(datei.read_bytes())
    erst = baue_universum(
        tmp_path / "h1", tmp_path / "a1",
        handelbar=handelbar_fuer(reihen), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    zweit = baue_universum(
        kopie, tmp_path / "a2",
        handelbar=handelbar_fuer(kopie / "Nasdaq"), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    assert erst["daten_hash"] == zweit["daten_hash"]

    df = pd.read_csv(kopie / "Nasdaq" / "ZTHIN.csv.gz", compression="gzip")
    df.loc[0, "real_volume"] = 99.0
    df.to_csv(kopie / "Nasdaq" / "ZTHIN.csv.gz", index=False, compression="gzip")
    dritt = baue_universum(
        kopie, tmp_path / "a3",
        handelbar=handelbar_fuer(kopie / "Nasdaq"), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    assert dritt["daten_hash"] != erst["daten_hash"]

    df = pd.read_csv(kopie / "Nasdaq" / "ZTHIN.csv.gz", compression="gzip")
    df.loc[0, "open"] = 99.0
    df.to_csv(kopie / "Nasdaq" / "ZTHIN.csv.gz", index=False, compression="gzip")
    viert = baue_universum(
        kopie, tmp_path / "a4",
        handelbar=handelbar_fuer(kopie / "Nasdaq"), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    assert viert["daten_hash"] != dritt["daten_hash"]


def test_symbolliste_hash_folgt_der_handelsliste(reihen: Path, tmp_path: Path) -> None:
    for symbol in gueltige_namen():
        schreibe_reihe(reihen, symbol)
    liste = handelbar_fuer(reihen)
    erst = baue_universum(
        tmp_path / "h1", tmp_path / "a1",
        handelbar=liste, handelbar_pfad="test.json", datenstand=frei(),
    )
    geaendert = {**liste, "ZEXTRA": 4}
    zweit = baue_universum(
        tmp_path / "h1", tmp_path / "a2",
        handelbar=geaendert, handelbar_pfad="test.json", datenstand=frei(),
    )
    assert erst["symbolliste_sha256"] != zweit["symbolliste_sha256"]


def test_unlesbare_datei_wird_gemeldet(reihen: Path, tmp_path: Path) -> None:
    (reihen / "KAPUTT.csv.gz").write_bytes(b"kein gzip")
    bericht = baue_universum(
        tmp_path / "h1", tmp_path / "aus",
        handelbar=handelbar_fuer(reihen), handelbar_pfad="test.json",
        datenstand=frei(),
    )
    eintrag = next(e for e in bericht["symbole"] if e["symbol"] == "KAPUTT")
    assert eintrag["aufgenommen"] is False
    assert "nicht_lesbar" in codes(eintrag)


def test_grenzen_werden_eingehalten() -> None:
    basis = grenz_reihe()
    ergebnis = pruefe(basis)
    assert ergebnis["aufgenommen"], ergebnis["gruende"]
    assert ergebnis["kerzen_dev"] == 8_000
    assert ergebnis["kerzen_holdout"] == 1_500
    assert ergebnis["preis_median_usd"] == 1.0
    assert ergebnis["umsatz_median_usd"] == 1_000_000.0

    assert "kerzen_holdout" in codes(pruefe(basis.iloc[:-1]))
    ohne_dev = basis.drop(index=7_999).reset_index(drop=True)
    assert "kerzen_dev" in codes(pruefe(ohne_dev))
    teuer = basis.assign(close=0.999)
    assert "kurs" in codes(pruefe(teuer))
    duenn = basis.assign(real_volume=999_999.0)
    assert "umsatz" in codes(pruefe(duenn))


def test_alte_kurse_zaehlen_nicht() -> None:
    alt = grenz_reihe()
    alt.loc[:5_999, "close"] = 0.5
    alt.loc[:5_999, "real_volume"] = 2_000_000.0
    assert pruefe(alt)["aufgenommen"], pruefe(alt)["gruende"]

    neu = grenz_reihe()
    neu.loc[6_000:, "close"] = 0.5
    neu.loc[6_000:, "real_volume"] = 2_000_000.0
    assert "kurs" in codes(pruefe(neu))


def test_zeitgrenze_zaehlt_ab_stichtag() -> None:
    df = pd.DataFrame({
        "ts": pd.to_datetime([
            "2023-12-31T23:00:00Z", "2024-01-01T00:00:00Z", "2024-01-01T01:00:00Z",
            "2026-12-12T00:00:00Z",
        ], utc=True),
        "close": [100.0, 100.0, 100.0, 100.0],
        "real_volume": [1000.0, 1000.0, 1000.0, 1000.0],
    })
    k = kennzahlen(df, zeige_zeit(STICHTAG), zeige_zeit(ENDE))
    assert k["kerzen_dev"] == 1
    assert k["kerzen_holdout"] == 2
    assert k["bis"].startswith("2024-01-01")


def test_regeln_hash_ignoriert_herkunftspfade() -> None:
    regeln = {
        "daten": "daten/stufe1/prepared/h1",
        "handelbar_datei": "daten/stufe1/symbols.json",
        "klasse": "Nasdaq",
        "mindest_kerzen_dev": 8_000,
    }
    assert regeln_hash(regeln) == regeln_hash({
        **regeln, "daten": "C:\\anderer\\pfad",
        "handelbar_datei": "handelsliste.json",
    })
    assert regeln_hash(regeln) != regeln_hash({**regeln, "mindest_kerzen_dev": 7_999})


def test_seite_ist_stabil_und_teilt_beide() -> None:
    assert seite("AAPL") == seite("AAPL")
    assert {seite(f"SYM{i}") for i in range(20)} == {"A", "B"}


def test_cli_braucht_liste_und_fertigen_abruf(
    monkeypatch: pytest.MonkeyPatch, reihen: Path, tmp_path: Path,
) -> None:
    basis = [
        "stufe1_universum.py", "--daten", str(tmp_path / "h1"),
        "--ausgabe", str(tmp_path / "aus"),
    ]
    monkeypatch.setattr(sys, "argv", basis)
    with pytest.raises(SystemExit) as fehler:
        main()
    assert fehler.value.code == 2  # argparse: --handelbar fehlt

    handel = tmp_path / "handel.json"
    handel.write_text(json.dumps(handelbar_fuer(reihen)), encoding="utf-8")
    fortschritt(tmp_path)
    monkeypatch.setattr(sys, "argv", basis + ["--handelbar", str(handel)])
    with pytest.raises(SystemExit, match="nicht fertig"):
        main()

    fortschritt(tmp_path, phase="m1", zaehler={"h1_fertig": 100, "h1_gesamt": 100})
    assert main() == 0
    bericht = json.loads(
        (tmp_path / "aus" / "universum.json").read_text(encoding="utf-8")
    )
    assert bericht["datenstand"]["frei"] is True
    assert bericht["datenstand"]["phase"] == "m1"
    assert bericht["zusammenfassung"]["reihen"] == len(list(reihen.glob("*.csv.gz")))
