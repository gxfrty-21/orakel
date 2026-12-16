"""Tests für die Datenakte und das Daten-Gate je Symbol und Zeitrahmen."""

from __future__ import annotations

import argparse
import copy
import json

import pandas as pd
import pytest

from orakel import __main__ as cli
from orakel.config import Config
from orakel.datenakte import (
    DATENAKTE_SCHEMA,
    DATEN_GATE_SCHEMA,
    daten_gate,
    daten_gate_grund,
    daten_hash,
    daten_regeln,
    erstelle_datenakte,
    lade_freie_reihe,
    normalisiere,
    regeln_hash,
)
from orakel.kern.data import ZEITRAHMEN_MINUTEN, synthetische_kerzen
from orakel.kern.db import Facts
from orakel.kern import migrationen


@pytest.fixture()
def db(cfg: Config) -> Facts:
    return Facts(cfg.db_pfad)


def reihe(
    symbol: str = "EURUSD", zeitrahmen: str = "M15", *, kerzen: int = 300, seed: int = 5,
) -> pd.DataFrame:
    return synthetische_kerzen(
        symbol, kerzen=kerzen, seed=seed,
        timeframe_minuten=ZEITRAHMEN_MINUTEN[zeitrahmen],
    )


def speichere(db: Facts, df: pd.DataFrame, symbol: str = "EURUSD",
              zeitrahmen: str = "M15") -> None:
    db.kerzen_speichern_df(symbol, zeitrahmen, df)


def codes(ergebnis: dict) -> set[str]:
    return {grund["code"] for grund in ergebnis["gruende"]}


def test_datenakte_wird_gespeichert_und_gate_gibt_frei(cfg: Config, db: Facts) -> None:
    df = reihe()
    speichere(db, df)
    db.zustand_setzen("datenquelle", "csv")
    db.datenimport_merken(
        sha256="a" * 64, datei="EURUSD_M15.csv", symbol="EURUSD",
        zeitrahmen="M15", kerzen=len(df), von=str(df["ts"].iloc[0]),
        bis=str(df["ts"].iloc[-1]),
    )
    db.datenimport_merken(
        sha256="b" * 64, datei="US500_M15.csv", symbol="US500",
        zeitrahmen="M15", kerzen=1, von="2024-01-01", bis="2024-01-01",
    )
    jetzt = pd.Timestamp("2026-12-15T12:00:00Z")

    akte = erstelle_datenakte(db, cfg, "eurusd", "m15", jetzt=jetzt)

    assert akte["schema"] == DATENAKTE_SCHEMA
    assert akte["symbol"] == "EURUSD"
    assert akte["zeitrahmen"] == "M15"
    assert akte["erstellt_am"] == "2026-12-15T12:00:00+00:00"
    assert akte["status"] == "frei"
    assert akte["quelle"] == "csv"
    assert akte["kerzen"] == len(df)
    assert akte["von"] == str(df["ts"].iloc[0])[:19]
    assert akte["bis"] == str(df["ts"].iloc[-1])[:19]
    assert akte["daten_hash"] == daten_hash(df, "EURUSD", "M15")
    assert akte["qualitaet"]["ok"] is True
    assert akte["qualitaet"]["fehler"] == []
    assert akte["regeln"] == daten_regeln(cfg, "M15")
    assert akte["regeln"]["mindest_kerzen"] == 100
    assert akte["regeln"]["max_alter_stunden"] == 120.0
    assert akte["regeln_hash"] == regeln_hash(akte["regeln"])
    assert akte["frische"] is not None
    assert [eintrag["sha256"] for eintrag in akte["importe"]] == ["a" * 64]
    assert db.datenakte("EURUSD", "M15") == akte
    assert len(db.datenakten()) == 1

    gate = daten_gate(db, cfg, "EURUSD", "M15", jetzt=jetzt)

    assert gate["schema"] == DATEN_GATE_SCHEMA
    assert gate["frei"] is True
    assert gate["status"] == "frei"
    assert gate["gruende"] == []
    assert gate["daten_hash"] == akte["daten_hash"]
    assert gate["regeln_hash"] == akte["regeln_hash"]
    assert gate["akte"] == akte

    # Ein erneuter Bau ersetzt die Akte, statt eine zweite Zeile anzulegen.
    zweit = erstelle_datenakte(db, cfg, "EURUSD", "M15",
                               jetzt=pd.Timestamp("2026-12-15T13:00:00Z"))
    assert zweit["erstellt_am"] == "2026-12-15T13:00:00+00:00"
    assert len(db.datenakten()) == 1


def test_gate_ist_ohne_akte_geschlossen_und_baut_auf_wunsch(cfg: Config, db: Facts) -> None:
    speichere(db, reihe())

    gate = daten_gate(db, cfg, "EURUSD", "M15")

    assert gate["frei"] is False
    assert gate["status"] == "gesperrt"
    assert codes(gate) == {"keine_datenakte"}
    assert gate["akte"] is None
    assert gate["daten_hash"] is None

    neu = daten_gate(db, cfg, "EURUSD", "M15", aktualisiere=True)
    assert neu["frei"] is True
    assert neu["akte"]["status"] == "frei"
    assert db.datenakte("EURUSD", "M15") is not None


def test_gate_sperrt_zu_wenige_und_unmoegliche_kerzen(cfg: Config, db: Facts) -> None:
    speichere(db, reihe(kerzen=20), "ZUWENIG", "M15")
    kaputt = reihe("KAPUTT")
    kaputt.loc[10, "high"] = kaputt.loc[10, "low"] - 1.0
    speichere(db, kaputt, "KAPUTT", "M15")

    for symbol, stichwort in (("ZUWENIG", "mindestens"), ("KAPUTT", "unmöglichem")):
        akte = erstelle_datenakte(db, cfg, symbol, "M15")
        assert akte["status"] == "gesperrt"
        assert akte["qualitaet"]["ok"] is False
        assert any(stichwort in fehler for fehler in akte["qualitaet"]["fehler"])
        gate = daten_gate(db, cfg, symbol, "M15")
        assert gate["frei"] is False
        assert "datenqualitaet" in codes(gate)


def test_leere_reihe_wird_als_gesperrte_akte_gefuehrt(cfg: Config, db: Facts) -> None:
    akte = erstelle_datenakte(db, cfg, "LEER", "M15")

    assert akte["kerzen"] == 0
    assert akte["status"] == "gesperrt"
    assert akte["von"] is None
    assert akte["bis"] is None
    assert akte["frische"] is None
    assert "Keine Kerzen vorhanden" in akte["qualitaet"]["fehler"]
    gate = daten_gate(db, cfg, "LEER", "M15")
    assert gate["frei"] is False
    assert codes(gate) == {"datenqualitaet"}


def test_gate_erkennt_geaenderte_kerzen(cfg: Config, db: Facts) -> None:
    df = reihe()
    speichere(db, df)
    akte = erstelle_datenakte(db, cfg, "EURUSD", "M15")
    assert daten_gate(db, cfg, "EURUSD", "M15")["frei"] is True

    geaendert = df.copy()
    geaendert.loc[50, ["open", "high", "low", "close"]] += 1.0
    speichere(db, geaendert)
    gate = daten_gate(db, cfg, "EURUSD", "M15")

    assert gate["frei"] is False
    assert codes(gate) == {"daten_geaendert"}
    assert gate["daten_hash"] != akte["daten_hash"]

    neu = daten_gate(db, cfg, "EURUSD", "M15", aktualisiere=True)
    assert neu["frei"] is True
    assert neu["akte"]["daten_hash"] == daten_hash(geaendert, "EURUSD", "M15")

    # Auch eine zusätzliche Kerze ändert Kerzenzahl, Zeitraum und Hash.
    letzte = geaendert.iloc[-1].to_dict()
    letzte["ts"] = geaendert["ts"].iloc[-1] + pd.Timedelta(minutes=15)
    db.kerzen_speichern("EURUSD", "M15", [letzte])
    gate_mehr = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate_mehr["frei"] is False
    assert codes(gate_mehr) == {"daten_geaendert"}


def test_gate_erkennt_geaenderte_regeln(cfg: Config, db: Facts) -> None:
    speichere(db, reihe(kerzen=300))
    akte = erstelle_datenakte(db, cfg, "EURUSD", "M15")
    assert daten_gate(db, cfg, "EURUSD", "M15")["frei"] is True

    strenger = Config(copy.deepcopy(cfg._d), cfg.pfad)
    strenger._d["daten"]["min_kerzen"] = 500
    gate = daten_gate(db, strenger, "EURUSD", "M15")

    assert gate["frei"] is False
    assert codes(gate) == {"regeln_geaendert", "datenqualitaet"}
    assert gate["regeln_hash"] != akte["regeln_hash"]

    neu = daten_gate(db, strenger, "EURUSD", "M15", aktualisiere=True)
    assert neu["frei"] is False
    assert codes(neu) == {"datenqualitaet"}
    assert any("mindestens 500" in text for text in [
        grund["text"] for grund in neu["gruende"]
    ])


def test_akte_und_gate_sind_je_symbol_und_zeitrahmen_getrennt(cfg: Config, db: Facts) -> None:
    speichere(db, reihe("EURUSD", "M15"), "EURUSD", "M15")
    speichere(db, reihe("US500", "M15"), "US500", "M15")
    # H1 braucht bei min_kerzen = 100 (M15-Basis) mindestens 25 Kerzen.
    speichere(db, reihe("EURUSD", "H1", kerzen=20), "EURUSD", "H1")

    erstelle_datenakte(db, cfg, "EURUSD", "M15")
    erstelle_datenakte(db, cfg, "US500", "M15")
    erstelle_datenakte(db, cfg, "EURUSD", "H1")

    assert daten_gate(db, cfg, "EURUSD", "M15")["frei"] is True
    assert daten_gate(db, cfg, "US500", "M15")["frei"] is True
    h1 = daten_gate(db, cfg, "EURUSD", "H1")
    assert h1["frei"] is False
    assert codes(h1) == {"datenqualitaet"}
    assert sorted((a["symbol"], a["zeitrahmen"]) for a in db.datenakten()) == [
        ("EURUSD", "H1"), ("EURUSD", "M15"), ("US500", "M15"),
    ]

    # Eine Änderung an EURUSD M15 sperrt weder US500 noch H1 zusätzlich.
    geaendert = reihe("EURUSD", "M15", seed=9)
    speichere(db, geaendert, "EURUSD", "M15")
    assert codes(daten_gate(db, cfg, "EURUSD", "M15")) == {"daten_geaendert"}
    assert daten_gate(db, cfg, "US500", "M15")["frei"] is True
    assert codes(daten_gate(db, cfg, "EURUSD", "H1")) == {"datenqualitaet"}


def test_gate_erkennt_unlesbare_und_manipulierte_akten(cfg: Config, db: Facts) -> None:
    speichere(db, reihe())
    akte = erstelle_datenakte(db, cfg, "EURUSD", "M15")

    with db.conn() as c:
        c.execute(
            "UPDATE datenakten SET akte='kein json' WHERE symbol=? AND zeitrahmen=?",
            ("EURUSD", "M15"),
        )
    with pytest.raises(ValueError, match="nicht lesbar"):
        db.datenakte("EURUSD", "M15")
    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is False
    assert codes(gate) == {"akte_ungueltig"}

    manipuliert = copy.deepcopy(akte)
    manipuliert["schema"] = "datenakte.alt"
    manipuliert["qualitaet"]["kerzen"] = 1
    manipuliert["status"] = "gesperrt"
    db.datenakte_speichern(manipuliert)
    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is False
    assert {"akte_ungueltig", "datenqualitaet"} <= codes(gate)

    unvollstaendig = copy.deepcopy(akte)
    del unvollstaendig["daten_hash"]
    with pytest.raises(ValueError, match="unvollständig"):
        db.datenakte_speichern(unvollstaendig)
    with pytest.raises(ValueError, match="Unbekannter Status"):
        db.datenakte_speichern({**akte, "status": "offen"})
    db.datenakte_speichern(akte)

    ohne_qualitaet = copy.deepcopy(akte)
    ohne_qualitaet.pop("qualitaet")
    with db.conn() as c:
        c.execute(
            "UPDATE datenakten SET akte=? WHERE symbol=? AND zeitrahmen=?",
            (json.dumps(ohne_qualitaet), "EURUSD", "M15"),
        )
    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is False
    assert codes(gate) == {"akte_ungueltig"}
    assert any("Qualitätsblock" in grund["text"] for grund in gate["gruende"])

    falscher_tf = copy.deepcopy(akte)
    falscher_tf["zeitrahmen"] = "H1"
    with db.conn() as c:
        c.execute(
            "UPDATE datenakten SET akte=? WHERE symbol=? AND zeitrahmen=?",
            (json.dumps(falscher_tf), "EURUSD", "M15"),
        )
    with pytest.raises(ValueError, match="widerspricht"):
        db.datenakte("EURUSD", "M15")
    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is False
    assert codes(gate) == {"akte_ungueltig"}
    assert any("Zeitrahmen" in grund["text"] for grund in gate["gruende"])

    text_fehler = copy.deepcopy(akte)
    text_fehler["qualitaet"]["fehler"] = "kaputt"
    with db.conn() as c:
        c.execute(
            "UPDATE datenakten SET akte=? WHERE symbol=? AND zeitrahmen=?",
            (json.dumps(text_fehler), "EURUSD", "M15"),
        )
    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is False
    assert codes(gate) == {"akte_ungueltig"}
    assert any("Fehlerliste" in grund["text"] for grund in gate["gruende"])


def test_gate_prueft_qualitaet_aktuell_trotz_gefaelschter_akte(
    cfg: Config, db: Facts,
) -> None:
    kaputt = reihe("KAPUTT")
    kaputt.loc[10, "high"] = kaputt.loc[10, "low"] - 1.0
    speichere(db, kaputt, "KAPUTT", "M15")
    akte = erstelle_datenakte(db, cfg, "KAPUTT", "M15")
    assert akte["status"] == "gesperrt"

    gefaelscht = copy.deepcopy(akte)
    gefaelscht["status"] = "frei"
    gefaelscht["qualitaet"]["ok"] = True
    gefaelscht["qualitaet"]["fehler"] = []
    db.datenakte_speichern(gefaelscht)
    assert db.datenakte("KAPUTT", "M15") == gefaelscht

    gate = daten_gate(db, cfg, "KAPUTT", "M15")
    assert gate["frei"] is False
    assert codes(gate) == {"datenqualitaet"}
    assert any("unmöglichem" in grund["text"] for grund in gate["gruende"])


def test_gate_erkennt_widerspruechliche_sql_spalten(cfg: Config, db: Facts) -> None:
    speichere(db, reihe())
    akte = erstelle_datenakte(db, cfg, "EURUSD", "M15")
    assert daten_gate(db, cfg, "EURUSD", "M15")["frei"] is True

    updates = (
        ("UPDATE datenakten SET status=? WHERE symbol=? AND zeitrahmen=?",
         "gesperrt", "Status"),
        ("UPDATE datenakten SET daten_hash=? WHERE symbol=? AND zeitrahmen=?",
         "kaputt", "Daten-Hash"),
        ("UPDATE datenakten SET kerzen=? WHERE symbol=? AND zeitrahmen=?",
         0, "Kerzenzahl"),
        ("UPDATE datenakten SET von=? WHERE symbol=? AND zeitrahmen=?",
         "", "Von"),
        ("UPDATE datenakten SET regeln_hash=? WHERE symbol=? AND zeitrahmen=?",
         "kaputt", "Regel-Hash"),
        ("UPDATE datenakten SET schema_version=? WHERE symbol=? AND zeitrahmen=?",
         "datenakte.alt", "Schema"),
    )
    for sql, wert, name in updates:
        with db.conn() as c:
            c.execute(sql, (wert, "EURUSD", "M15"))
        with pytest.raises(ValueError, match=name):
            db.datenakte("EURUSD", "M15")
        gate = daten_gate(db, cfg, "EURUSD", "M15")
        assert gate["frei"] is False
        assert codes(gate) == {"akte_ungueltig"}
        assert any(name in grund["text"] for grund in gate["gruende"])
        db.datenakte_speichern(akte)

    assert db.datenakten() == [akte]
    assert daten_gate(db, cfg, "EURUSD", "M15")["frei"] is True


def test_normalisierung_und_regeln(cfg: Config, db: Facts) -> None:
    assert normalisiere(" eurusd ", " m15 ") == ("EURUSD", "M15")
    with pytest.raises(ValueError, match="Symbol fehlt"):
        normalisiere("  ", "M15")
    with pytest.raises(ValueError, match="Unbekannter Zeitrahmen"):
        normalisiere("EURUSD", "H4")
    with pytest.raises(ValueError, match="Unbekannter Zeitrahmen"):
        erstelle_datenakte(db, cfg, "EURUSD", "H4")
    with pytest.raises(ValueError, match="Unbekannter Zeitrahmen"):
        daten_gate(db, cfg, "EURUSD", "H4")

    # min_kerzen gilt in der Konfiguration fuer M15 und wird je Zeitrahmen umgerechnet.
    assert daten_regeln(cfg, "M15")["mindest_kerzen"] == 100
    assert daten_regeln(cfg, "H1")["mindest_kerzen"] == 25
    assert daten_regeln(cfg, "M1")["mindest_kerzen"] == 1500


def test_cli_baut_und_prueft_datenakten(cfg: Config, db: Facts,
                                       monkeypatch: pytest.MonkeyPatch,
                                       capsys: pytest.CaptureFixture[str]) -> None:
    speichere(db, reihe("EURUSD", "M15"), "EURUSD", "M15")
    speichere(db, reihe("US500", "M15"), "US500", "M15")
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    assert cli.main(["datenakte"]) == 0
    ausgabe = capsys.readouterr().out
    assert "FREI EURUSD M15" in ausgabe
    assert "FREI US500 M15" in ausgabe
    assert {a["symbol"] for a in db.datenakten()} == {"EURUSD", "US500"}

    assert cli.main(["datenakte", "--nur-pruefen", "--json"]) == 0
    bericht = json.loads(capsys.readouterr().out)
    assert bericht["schema"] == "daten-gate-liste.v1"
    assert [r["frei"] for r in bericht["ergebnisse"]] == [True, True]

    speichere(db, reihe("EURUSD", "M15", seed=11), "EURUSD", "M15")
    assert cli.main(["datenakte", "--symbol", "EURUSD", "--zeitrahmen", "M15",
                     "--nur-pruefen"]) == 1
    assert "GESPERRT EURUSD M15" in capsys.readouterr().out

    assert cli.main(["datenakte", "--symbol", "LEER", "--zeitrahmen", "M15"]) == 1
    assert "GESPERRT LEER M15" in capsys.readouterr().out
    assert db.datenakte("LEER", "M15")["status"] == "gesperrt"


def test_cli_filtert_nach_symbol_und_zeitrahmen(
    cfg: Config, db: Facts, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    speichere(db, reihe("EURUSD", "M15"), "EURUSD", "M15")
    speichere(db, reihe("US500", "M15"), "US500", "M15")
    speichere(db, reihe("EURUSD", "H1"), "EURUSD", "H1")
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    assert cli.main(["datenakte", "--symbol", "EURUSD"]) == 0
    ausgabe = capsys.readouterr().out
    assert "FREI EURUSD M15" in ausgabe
    assert "FREI EURUSD H1" in ausgabe
    assert "US500" not in ausgabe
    assert {(a["symbol"], a["zeitrahmen"]) for a in db.datenakten()} == {
        ("EURUSD", "M15"), ("EURUSD", "H1"),
    }

    with db.conn() as c:
        c.execute("DELETE FROM datenakten")
    assert cli.main(["datenakte", "--zeitrahmen", "M15"]) == 0
    ausgabe = capsys.readouterr().out
    assert "FREI EURUSD M15" in ausgabe
    assert "FREI US500 M15" in ausgabe
    assert "H1" not in ausgabe
    assert {(a["symbol"], a["zeitrahmen"]) for a in db.datenakten()} == {
        ("EURUSD", "M15"), ("US500", "M15"),
    }

    with db.conn() as c:
        c.execute("DELETE FROM datenakten")
    assert cli.main(["datenakte", "--symbol", "FEHLT"]) == 1
    assert "Keine Kerzen" in capsys.readouterr().err
    assert db.datenakten() == []


def test_cli_datenakte_ohne_kerzen(cfg: Config, monkeypatch: pytest.MonkeyPatch,
                                  capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    assert cli.main(["datenakte"]) == 1
    assert "Keine Kerzen" in capsys.readouterr().err


def test_lade_freie_reihe_gibt_nur_freie_reihen_weiter(cfg: Config, db: Facts) -> None:
    df = reihe()
    speichere(db, df)

    geliefert, gate = lade_freie_reihe(db, cfg, "EURUSD", "M15")
    assert geliefert is None
    assert gate["frei"] is False
    assert "Datenakte" in daten_gate_grund(gate)

    erstelle_datenakte(db, cfg, "EURUSD", "M15")
    geliefert, gate = lade_freie_reihe(db, cfg, "EURUSD", "M15")
    assert geliefert is not None
    assert len(geliefert) == len(df)
    assert gate["frei"] is True

    geaendert = df.copy()
    geaendert.loc[50, "close"] += 1.0
    speichere(db, geaendert)
    geliefert, gate = lade_freie_reihe(db, cfg, "EURUSD", "M15")
    assert geliefert is None
    assert gate["frei"] is False
    assert "weicht" in daten_gate_grund(gate)


def _als_mt5(df: pd.DataFrame) -> str:
    zeilen = [
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>"
    ]
    for r in df.itertuples(index=False):
        zeilen.append(
            f"{r.ts:%Y.%m.%d}\t{r.ts:%H:%M:%S}\t{r.open}\t{r.high}\t{r.low}"
            f"\t{r.close}\t{int(r.volume)}\t0\t2"
        )
    return "\n".join(zeilen) + "\n"


def _csv_args(**kwargs) -> argparse.Namespace:
    werte = {
        "symbol": None, "zeitrahmen": None,
        "server_zeitzone": None, "server_versatz": None,
        "server_versatz_stunden": None,
    }
    werte.update(kwargs)
    return argparse.Namespace(**werte)


def test_csv_import_baut_datenakte_automatisch(
    cfg: Config, db: Facts, tmp_path, capsys: pytest.CaptureFixture[str],
) -> None:
    df = reihe("EURUSD", "M15", kerzen=300)
    datei = tmp_path / "EURUSD_M15.csv"
    datei.write_text(_als_mt5(df), encoding="utf-8")
    assert codes(daten_gate(db, cfg, "EURUSD", "M15")) == {"keine_datenakte"}

    assert cli._importiere_csv(cfg, db, _csv_args(csv=[str(datei)])) == 0

    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is True, daten_gate_grund(gate)
    akte = db.datenakte("EURUSD", "M15")
    assert akte["status"] == "frei"
    assert akte["kerzen"] == 300
    assert len(akte["importe"]) == 1
    assert "Datenakte EURUSD M15: frei" in capsys.readouterr().out
    assert any(
        "Datenakte EURUSD M15" in zeile["text"] and "frei" in zeile["text"]
        for zeile in db.ereignisse()
    )

    # Auch ein bereits gebuchter erneuter Import baut die Akte erneut.
    vorher = sum(
        "Datenakte EURUSD M15" in zeile["text"] for zeile in db.ereignisse()
    )
    assert cli._importiere_csv(cfg, db, _csv_args(csv=[str(datei)])) == 0
    assert daten_gate(db, cfg, "EURUSD", "M15")["frei"] is True
    assert sum(
        "Datenakte EURUSD M15" in zeile["text"] for zeile in db.ereignisse()
    ) == vorher + 1


def test_csv_import_mit_qualitaetsfehler_sperrt_datenakte(
    cfg: Config, db: Facts, tmp_path, capsys: pytest.CaptureFixture[str],
) -> None:
    df = reihe("EURUSD", "M15", kerzen=20)
    datei = tmp_path / "EURUSD_M15.csv"
    datei.write_text(_als_mt5(df), encoding="utf-8")

    assert cli._importiere_csv(cfg, db, _csv_args(csv=[str(datei)])) == 1

    akte = db.datenakte("EURUSD", "M15")
    assert akte["status"] == "gesperrt"
    assert any("mindestens" in text for text in akte["qualitaet"]["fehler"])
    gate = daten_gate(db, cfg, "EURUSD", "M15")
    assert gate["frei"] is False
    assert "datenqualitaet" in codes(gate)
    assert "Datenakte EURUSD M15: gesperrt" in capsys.readouterr().out


def test_csv_import_meldet_fehler_beim_datenakte_neuaufbau(
    cfg: Config, db: Facts, tmp_path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    df = reihe("EURUSD", "M15", kerzen=300)
    datei = tmp_path / "EURUSD_M15.csv"
    datei.write_text(_als_mt5(df), encoding="utf-8")

    def kaputt(*args, **kwargs):
        raise OSError("Akte nicht schreibbar")

    monkeypatch.setattr(
        "orakel.datenakte.aktualisiere_datenakte_nach_import", kaputt,
    )

    assert cli._importiere_csv(cfg, db, _csv_args(csv=[str(datei)])) == 1
    ausgabe = capsys.readouterr()
    assert "FEHLER Datenakte EURUSD M15: Akte nicht schreibbar" in ausgabe.err
    assert db.datenakte("EURUSD", "M15") is None
    assert len(db.kerzen("EURUSD", "M15")) == 300


def test_migration_legt_datenakten_an_und_rollt_zurueck(tmp_path) -> None:
    pfad = tmp_path / "akten.db"
    migrationen.anwenden(pfad)

    def tabellen() -> set[str]:
        import sqlite3

        c = sqlite3.connect(pfad)
        try:
            return {r[0] for r in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
        finally:
            c.close()

    assert "datenakten" in tabellen()
    migrationen.zurueckrollen(pfad, bis=21)
    assert "datenakten" not in tabellen()
    migrationen.anwenden(pfad)
    assert "datenakten" in tabellen()
