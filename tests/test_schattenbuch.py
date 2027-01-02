from __future__ import annotations

import copy
import json
import sqlite3
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from orakel import schattenbuch as sb
from orakel.config import RisikoGrenzen
from orakel.datenakte import erstelle_datenakte
from orakel.evidenz import fingerabdruck_aus_df, strategie_version
from orakel.kern.db import Facts, jetzt
from orakel.kern.strategies import Strategie

SYMBOL = "TEST"
RAHMEN = "M15"
SCHLUESSEL = "test|x=1"
PARAMETER = {"x": 1}


def _bis(df: pd.DataFrame, index: int) -> str:
    stamp = pd.Timestamp(df["ts"].iloc[index])
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    return stamp.strftime("%Y-%m-%d %H:%M:%S")


def _teststrategie(abstand: int = 3) -> Strategie:
    def rechner(df: pd.DataFrame, _parameter: dict) -> pd.Series:
        ziel = np.zeros(len(df))
        ziel[::abstand] = 1.0
        return pd.Series(ziel)

    return Strategie("test", "Teststrategie", 0, rechner)


def _fingerabdruck(kerzen: pd.DataFrame) -> str:
    vorlauf = kerzen.iloc[:401].reset_index(drop=True)
    return str(fingerabdruck_aus_df(vorlauf, SYMBOL, RAHMEN)["daten_fingerabdruck"])


def _kandidat(db: Facts, kerzen: pd.DataFrame, *, urteil: str = "abgelehnt",
              parameter: dict | None = None, version: str | None = None,
              fingerabdruck: str | None = None) -> dict:
    parameter = dict(parameter or PARAMETER)
    version = version or strategie_version(_teststrategie())
    fingerabdruck = fingerabdruck or _fingerabdruck(kerzen)
    vid = db.validierung_speichern(
        SYMBOL, "test", SCHLUESSEL, parameter, urteil, "Teststrategie",
        {"gruende": []}, lauf="L1", zeitrahmen=RAHMEN,
    )
    kid = sb.friere_ein(
        db, validierung_id=vid, symbol=SYMBOL, strategie="test",
        parameter=parameter, urteil=urteil,
        pruefpass={"daten_fingerabdruck": fingerabdruck,
                   "daten_bis": _bis(kerzen, 400),
                   "strategie_version": version},
        zeitrahmen=RAHMEN,
    )
    assert kid
    return db.schatten_kandidat_nach_validierung(vid)


def _lage(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    return db, _kandidat(db, kerzen), RisikoGrenzen.aus_config(cfg)


def test_friere_ein_speichert_parameter_version_und_datenstand(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    kandidat = _kandidat(db, kerzen)

    assert kandidat["symbol"] == SYMBOL
    assert kandidat["strategie"] == "test"
    assert json.loads(kandidat["parameter"]) == PARAMETER
    assert kandidat["strategie_version"] == strategie_version(_teststrategie())
    assert kandidat["daten_fingerabdruck"] == _fingerabdruck(kerzen)
    assert kandidat["daten_bis"] == _bis(kerzen, 400)
    assert kandidat["status"] == "offen"
    assert json.loads(kandidat["regeln"])["min_trades"] == 25
    assert json.loads(kandidat["regeln"])["pf_schwelle"] == 1.15


def test_zweites_einfrieren_aendert_den_zeitpunkt_nicht(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    kandidat = _kandidat(db, kerzen)

    wieder = sb.friere_ein(
        db, validierung_id=kandidat["validierung_id"], symbol=SYMBOL,
        strategie="test", parameter={"x": 999}, urteil="bestanden",
        pruefpass={"daten_fingerabdruck": "b" * 64,
                   "daten_bis": "2030-01-01 00:00:00",
                   "strategie_version": "v2"},
    )

    assert wieder == kandidat["id"]
    zeilen = db.schatten_kandidaten()
    assert len(zeilen) == 1
    assert zeilen[0]["eingefroren_am"] == kandidat["eingefroren_am"]
    assert json.loads(zeilen[0]["parameter"]) == PARAMETER


def test_ohne_parameter_erhaelt_eintrag_ohne_auswertung(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    vid = db.validierung_speichern(
        SYMBOL, "test", "test|kein_parameter", {}, "zu wenig Daten",
        "Teststrategie", {"gruende": []}, lauf="L1", zeitrahmen=RAHMEN,
    )

    kid = sb.friere_ein(
        db, validierung_id=vid, symbol=SYMBOL, strategie="test",
        parameter={}, urteil="zu wenig Daten",
        pruefpass={"daten_fingerabdruck": "a" * 64,
                   "daten_bis": _bis(kerzen, 400),
                   "strategie_version": "v1"},
        zeitrahmen=RAHMEN,
    )

    assert kid
    zeile = db.schatten_kandidat_nach_validierung(vid)
    assert zeile["status"] == "ohne_parameter"
    assert json.loads(zeile["parameter"]) == {}
    assert zeile["urteil"] == "zu wenig Daten"
    bewertet = sb.bewerte_kandidat(
        db, zeile, cfg, RisikoGrenzen.aus_config(cfg),
        strategie=_teststrategie(),
    )
    assert bewertet["status"] == "ohne_parameter"
    assert bewertet["trades"] == 0
    assert db.schatten_trades(kid) == []


def test_unvollstaendiger_pruefpass_wird_abgelehnt(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    vid = db.validierung_speichern(
        SYMBOL, "test", SCHLUESSEL, PARAMETER, "abgelehnt", "Teststrategie",
        {"gruende": []}, lauf="L1",
    )

    with pytest.raises(ValueError, match="Prüfpass"):
        sb.friere_ein(
            db, validierung_id=vid, symbol=SYMBOL, strategie="test",
            parameter=PARAMETER, urteil="abgelehnt",
            pruefpass={"daten_fingerabdruck": "", "daten_bis": "",
                       "strategie_version": ""},
        )
    assert db.schatten_kandidaten() == []


def test_bewertung_nutzt_nur_kerzen_nach_dem_urteil(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)

    zeile = sb.bewerte_kandidat(
        db, kandidat, cfg, grenzen, strategie=_teststrategie(),
    )

    assert zeile["trades"] == 25
    assert zeile["status"] == "fertig"
    grenze = kandidat["daten_bis"]
    for trade in db.schatten_trades(kandidat["id"]):
        assert trade["einstieg"] > grenze
        assert trade["quelle"] == "schatten"
    assert zeile["kennzahlen"]["trades"] == zeile["trades"]
    assert zeile["benchmark_pct"] is not None


def test_keine_order_und_keine_echten_trades(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    vorher = copy.deepcopy(cfg.abschnitt("daten"))
    mit_trades = (_zaehle(db, "trades"), _zaehle(db, "entscheide"),
                  _zaehle(db, "auswahl"))

    sb.bewerte_kandidat(db, kandidat, cfg, grenzen, strategie=_teststrategie())

    assert _zaehle(db, "trades") == mit_trades[0]
    assert _zaehle(db, "entscheide") == mit_trades[1]
    assert _zaehle(db, "auswahl") == mit_trades[2]
    assert db.positionen() == []
    assert cfg.abschnitt("daten") == vorher
    assert _zaehle(db, "schatten_trades") > 0


ABFRAGEN = {
    "trades": "SELECT COUNT(*) FROM trades",
    "entscheide": "SELECT COUNT(*) FROM entscheide",
    "auswahl": "SELECT COUNT(*) FROM auswahl",
    "schatten_trades": "SELECT COUNT(*) FROM schatten_trades",
}


def _zaehle(db: Facts, tabelle: str) -> int:
    with db.conn() as c:
        return int(c.execute(ABFRAGEN[tabelle]).fetchone()[0])


def test_fertiger_kandidat_wird_nicht_neu_gerechnet(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    erst = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                               strategie=_teststrategie())
    assert erst["status"] == "fertig"

    zweit = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                                strategie=_teststrategie(abstand=2))

    assert zweit["trades"] == erst["trades"]
    assert zweit["kennzahlen"] == erst["kennzahlen"]


def test_fenster_ende_nach_sechs_monaten_auch_ohne_trades():
    start = datetime.fromisoformat("2026-01-15T10:00:00+00:00")
    ende = sb.monate_spaeter(start, 6)

    assert sb.fenster_fertig("2026-01-15T10:00:00+00:00", ende, 0) is True
    assert sb.fenster_fertig("2026-01-15T10:00:00+00:00", start, 0) is False
    assert sb.fenster_fertig("2026-01-15T10:00:00+00:00", start, 25) is True


def test_sechs_monate_mit_wenig_daten_bleiben_offen(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    with db.conn() as c:
        c.execute("UPDATE schatten_kandidaten SET eingefroren_am=? WHERE id=?",
                  ("2026-01-15T10:00:00+00:00", kandidat["id"]))
    ohne_signale = Strategie(
        "test", "Teststrategie", 0,
        lambda df, _parameter: pd.Series(np.zeros(len(df))),
    )
    with db.conn() as c:
        c.execute("UPDATE schatten_kandidaten SET strategie_version=? WHERE id=?",
                  (strategie_version(ohne_signale), kandidat["id"]))
    kandidat = db.schatten_kandidat_nach_validierung(kandidat["validierung_id"])

    zeile = sb.bewerte_kandidat(db, kandidat, cfg, grenzen, strategie=ohne_signale)

    # Die Kerzen enden 2024, der Urteilszeitpunkt liegt 2026: sechs Monate
    # Datenfenster sind nicht belegt, deshalb bleibt das Fenster offen.
    assert zeile["trades"] == 0
    assert zeile["status"] == "weiter"


def test_gesperrtes_daten_gate_verhindert_die_schattenauswertung(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    geaendert = kerzen.copy()
    geaendert.loc[50, "close"] += 1.0
    db.kerzen_speichern_df(SYMBOL, RAHMEN, geaendert)

    zeile = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                                strategie=_teststrategie())

    assert zeile["status"] == "offen"
    assert zeile["trades"] == 0
    assert "Daten-Gate" in zeile["begruendung"]
    assert db.schatten_trades(kandidat["id"]) == []


def test_gate_sperre_loescht_bestehende_schatten_trades_nicht(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    db.schatten_trades_ersetzen(kandidat["id"], [{
        "einstieg": "2025-01-02 00:00:00", "ausstieg": "2025-01-02 01:00:00",
        "stueck": 1.0, "netto": 2.0, "rendite_pct": 1.0, "grund": "Signal", "bars": 4,
    }])
    db.schatten_kandidat_aktualisieren(
        kandidat["id"], status="weiter", trades=1,
        kennzahlen=json.dumps({"trades": 1}), benchmark_pct=0.0,
        begruendung="alt", ausgewertet_am="2026-01-01T00:00:00+00:00",
    )
    geaendert = kerzen.copy()
    geaendert.loc[50, "close"] += 1.0
    db.kerzen_speichern_df(SYMBOL, RAHMEN, geaendert)

    zeile = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                                strategie=_teststrategie())

    assert zeile["status"] == "weiter"
    assert zeile["trades"] == 1
    assert "Daten-Gate" in zeile["begruendung"]
    assert len(db.schatten_trades(kandidat["id"])) == 1
    gespeichert = db.schatten_kandidat_nach_validierung(kandidat["validierung_id"])
    assert gespeichert["ausgewertet_am"] == "2026-01-01T00:00:00+00:00"


def test_versionswechsel_verhindert_die_auswertung(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    with db.conn() as c:
        c.execute("UPDATE schatten_kandidaten SET strategie_version='alt' WHERE id=?",
                  (kandidat["id"],))
    kandidat = db.schatten_kandidat_nach_validierung(kandidat["validierung_id"])

    zeile = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                                strategie=_teststrategie())

    assert zeile["status"] == "offen"
    assert zeile["trades"] == 0
    assert "Strategieversion" in zeile["begruendung"]
    assert db.schatten_trades(kandidat["id"]) == []


def test_geaenderte_datenbasis_verhindert_die_auswertung(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    with db.conn() as c:
        c.execute("UPDATE schatten_kandidaten SET daten_fingerabdruck=? WHERE id=?",
                  ("f" * 64, kandidat["id"]))
    kandidat = db.schatten_kandidat_nach_validierung(kandidat["validierung_id"])

    zeile = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                                strategie=_teststrategie())

    assert zeile["status"] == "offen"
    assert zeile["trades"] == 0
    assert "Datenbasis" in zeile["begruendung"]
    assert db.schatten_trades(kandidat["id"]) == []


def test_falschnegativrate_zaehlt_nur_fertige_abgelehnte(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    kandidat = _kandidat(db, kerzen, urteil="abgelehnt")
    kennzahlen = {"profit_factor": 2.0, "rendite_pct": 5.0, "trades": 25}
    db.schatten_kandidat_aktualisieren(
        kandidat["id"], status="fertig", trades=25,
        kennzahlen=json.dumps(kennzahlen), benchmark_pct=1.0,
        begruendung="fertig", ausgewertet_am=jetzt(),
    )
    gut = _kandidat(db, kerzen, urteil="bestanden", parameter={"x": 2})
    db.schatten_kandidat_aktualisieren(
        gut["id"], status="fertig", trades=25,
        kennzahlen=json.dumps(kennzahlen), benchmark_pct=1.0,
        begruendung="fertig", ausgewertet_am=jetzt(),
    )

    bericht = sb.bericht(db)

    assert bericht["zusammenfassung"]["abgelehnt_fertig"] == 1
    assert bericht["zusammenfassung"]["falschnegativ"] == 1
    assert bericht["zusammenfassung"]["falschnegativrate_pct"] == 100.0


def test_falschnegativrate_bleibt_leer_ohne_fertige_abgelehnte(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    _kandidat(db, kerzen)

    bericht = sb.bericht(db)

    assert bericht["zusammenfassung"]["falschnegativrate_pct"] is None
    assert bericht["kandidaten"][0]["falschnegativ"] is None


def test_bericht_zeigt_regeln_und_status(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    _kandidat(db, kerzen)

    bericht = sb.bericht(db)

    assert bericht["schema"] == "schattenbuch.v1"
    assert bericht["regeln"]["benchmark"] == "kaufen_halten"
    assert bericht["zusammenfassung"]["offen"] == 1
    assert bericht["kandidaten"][0]["parameter"] == PARAMETER


def test_cli_json_und_tabelle(cfg, kerzen, capsys):
    db = Facts(cfg.db_pfad)
    _kandidat(db, kerzen)
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "schattenbuch", "--db", str(cfg.db_pfad),
        "--json",
    ])
    daten = json.loads(capsys.readouterr().out)
    assert code == 0
    assert daten["schema"] == "schattenbuch.v1"
    assert daten["zusammenfassung"]["kandidaten"] == 1

    code = main([
        "--config", "config.toml", "schattenbuch", "--db", str(cfg.db_pfad),
    ])
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "keine Orderaenderung" in ausgabe
    assert "\ufffd" not in ausgabe


def test_pipeline_friert_jede_bewertete_strategie_ein(
    cfg, kerzen, monkeypatch, tmp_path, mt5_ohne,
):
    """S1: der echte Pipeline-Lauf legt den Kandidaten beim Urteil an."""
    from orakel import pipeline
    import orakel.kern.judge as judge
    from orakel.kern.strategies import strategien

    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    gewaehlte = strategien(cfg)["ema_cross"]

    class StubUrteil:
        urteil = "bestanden"
        symbol = SYMBOL
        strategie = gewaehlte.name
        beschreibung = gewaehlte.beschreibung
        schluessel = "ema_cross|fast=10|slow=50"
        parameter = {"fast": 10, "slow": 50}
        trades: list = []
        gruende: list = []
        erfuellt: list = []
        out_of_sample = {"profit_factor": 1.5, "netto": 1.0}
        holdout: dict = {}
        holdout_zugriff_id = None
        gesamt: dict = {}
        walk_forward_bestanden = 1.0

        def als_dict(self):
            return {"symbol": self.symbol, "strategie": self.strategie,
                    "beschreibung": self.beschreibung, "zeitrahmen": RAHMEN,
                    "schluessel": self.schluessel, "parameter": self.parameter,
                    "holdout": self.holdout, "out_of_sample": self.out_of_sample,
                    "gruende": self.gruende, "trades": []}

    def fliessend(*_args, **_kwargs):
        monkeypatch.setattr(pipeline, "load_config", lambda pfad="config.toml": cfg)
        monkeypatch.setattr(pipeline, "sicherstellen_daten",
                            lambda *a, **k: ([SYMBOL], "synthetisch"))
        monkeypatch.setattr(pipeline, "strategien",
                            lambda *a, **k: {gewaehlte.name: gewaehlte})
        monkeypatch.setattr(pipeline, "beurteile_walk_forward",
                            lambda *a, **k: StubUrteil())
        monkeypatch.setattr(judge, "_pruefe_holdout",
                            lambda u, *a, **k: setattr(u, "holdout_bestanden", True))
        pipeline.lauf(bericht_pfad=str(tmp_path / "dashboard.json"),
                      mit_agenten=False, mit_konferenz=False, mit_spider=False,
                      mt5_leser=mt5_ohne)

    fliessend()

    zeilen = db.schatten_kandidaten()
    assert len(zeilen) == 1
    assert zeilen[0]["validierung_id"] == 1
    assert json.loads(zeilen[0]["parameter"]) == {"fast": 10, "slow": 50}
    assert zeilen[0]["daten_fingerabdruck"]
    assert zeilen[0]["daten_bis"]
    assert zeilen[0]["strategie_version"]
    assert zeilen[0]["urteil"] == "bestanden"


def test_bericht_kandidat_ohne_validierung_und_verknuepfung(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    version = strategie_version(_teststrategie())
    pruefpass = {"daten_fingerabdruck": _fingerabdruck(kerzen),
                 "daten_bis": _bis(kerzen, 400),
                 "strategie_version": version}

    kid = sb.friere_im_bericht(
        db, symbol=SYMBOL, strategie="test", parameter=PARAMETER,
        urteil="bestanden", pruefpass=pruefpass, zeitrahmen=RAHMEN,
    )

    zeile = db.schatten_kandidaten()[0]
    assert kid == zeile["id"]
    assert zeile["validierung_id"] is None
    assert zeile["herkunft"] == "bericht"
    assert zeile["status"] == "offen"
    assert json.loads(zeile["parameter"]) == PARAMETER

    wieder = sb.friere_im_bericht(
        db, symbol=SYMBOL, strategie="test", parameter=PARAMETER,
        urteil="abgelehnt", pruefpass=pruefpass, zeitrahmen=RAHMEN,
    )
    assert wieder == kid
    assert len(db.schatten_kandidaten()) == 1
    assert db.schatten_kandidaten()[0]["urteil"] == "bestanden"

    vid = db.validierung_speichern(
        SYMBOL, "test", SCHLUESSEL, PARAMETER, "abgelehnt", "Teststrategie",
        {"gruende": []}, lauf="L1", zeitrahmen=RAHMEN,
    )
    verknuepft = sb.friere_ein(
        db, validierung_id=vid, symbol=SYMBOL, strategie="test",
        parameter=PARAMETER, urteil="abgelehnt", pruefpass=pruefpass,
        zeitrahmen=RAHMEN,
    )

    assert verknuepft == kid
    zeile = db.schatten_kandidat_nach_validierung(vid)
    assert zeile["validierung_id"] == vid
    assert zeile["herkunft"] == "bericht"
    assert zeile["urteil"] == "bestanden"
    assert len(db.schatten_kandidaten()) == 1


def test_bericht_kandidat_wird_vorwaerts_ausgewertet(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    kid = sb.friere_im_bericht(
        db, symbol=SYMBOL, strategie="test", parameter=PARAMETER,
        urteil="abgelehnt",
        pruefpass={"daten_fingerabdruck": _fingerabdruck(kerzen),
                   "daten_bis": _bis(kerzen, 400),
                   "strategie_version": strategie_version(_teststrategie())},
        zeitrahmen=RAHMEN,
    )
    kandidat = db.schatten_kandidaten()[0]

    zeile = sb.bewerte_kandidat(
        db, kandidat, cfg, RisikoGrenzen.aus_config(cfg),
        strategie=_teststrategie(),
    )

    assert zeile["trades"] == 25
    assert zeile["status"] == "fertig"
    assert zeile["validierung_id"] is None
    assert zeile["herkunft"] == "bericht"
    assert db.schatten_trades(kid)


def test_bericht_zaehlt_quellen(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    _kandidat(db, kerzen)
    sb.friere_im_bericht(
        db, symbol=SYMBOL, strategie="test", parameter={"x": 2},
        urteil="bestanden",
        pruefpass={"daten_fingerabdruck": "b" * 64,
                   "daten_bis": _bis(kerzen, 400),
                   "strategie_version": "v2"},
        zeitrahmen=RAHMEN,
    )

    bericht = sb.bericht(db)

    assert bericht["zusammenfassung"]["pipeline_kandidaten"] == 1
    assert bericht["zusammenfassung"]["bericht_kandidaten"] == 1
    assert bericht["kandidaten"][1]["validierung_id"] is None
    assert bericht["kandidaten"][1]["herkunft"] == "bericht"


def test_erstes_urteil_entscheidet_ueber_falschnegativ(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    pruefpass = {"daten_fingerabdruck": _fingerabdruck(kerzen),
                 "daten_bis": _bis(kerzen, 400),
                 "strategie_version": strategie_version(_teststrategie())}
    kid = sb.friere_im_bericht(
        db, symbol=SYMBOL, strategie="test", parameter=PARAMETER,
        urteil="bestanden", pruefpass=pruefpass, zeitrahmen=RAHMEN,
    )
    vid = db.validierung_speichern(
        SYMBOL, "test", SCHLUESSEL, PARAMETER, "abgelehnt", "Teststrategie",
        {"gruende": []}, lauf="L1", zeitrahmen=RAHMEN,
    )
    sb.friere_ein(
        db, validierung_id=vid, symbol=SYMBOL, strategie="test",
        parameter=PARAMETER, urteil="abgelehnt", pruefpass=pruefpass,
        zeitrahmen=RAHMEN,
    )
    kennzahlen = {"profit_factor": 2.0, "rendite_pct": 5.0, "trades": 25}
    db.schatten_kandidat_aktualisieren(
        kid, status="fertig", trades=25,
        kennzahlen=json.dumps(kennzahlen), benchmark_pct=1.0,
        begruendung="fertig", ausgewertet_am=jetzt(),
    )

    bericht = sb.bericht(db)

    assert db.schatten_kandidaten()[0]["urteil"] == "bestanden"
    assert bericht["zusammenfassung"]["abgelehnt_fertig"] == 0
    assert bericht["zusammenfassung"]["falschnegativrate_pct"] is None


def test_bericht_zaehlt_ohne_parameter_getrennt(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    _kandidat(db, kerzen)
    vid = db.validierung_speichern(
        SYMBOL, "test", "test|kein_parameter", {}, "zu wenig Daten",
        "Teststrategie", {"gruende": []}, lauf="L1", zeitrahmen=RAHMEN,
    )
    sb.friere_ein(
        db, validierung_id=vid, symbol=SYMBOL, strategie="test",
        parameter={}, urteil="zu wenig Daten",
        pruefpass={"daten_fingerabdruck": "a" * 64,
                   "daten_bis": _bis(kerzen, 400),
                   "strategie_version": "v1"},
    )

    bericht = sb.bericht(db)

    assert bericht["zusammenfassung"]["ohne_parameter"] == 1
    assert bericht["zusammenfassung"]["offen"] == 1
    ohne = [k for k in bericht["kandidaten"] if k["status"] == "ohne_parameter"]
    assert len(ohne) == 1
    assert ohne[0]["falschnegativ"] is None


def test_kaputter_parameter_bleibt_offen(cfg, kerzen):
    db, kandidat, grenzen = _lage(cfg, kerzen)
    with db.conn() as c:
        c.execute("UPDATE schatten_kandidaten SET parameter='kaputt' WHERE id=?",
                  (kandidat["id"],))
    kandidat = db.schatten_kandidat_nach_validierung(kandidat["validierung_id"])

    zeile = sb.bewerte_kandidat(db, kandidat, cfg, grenzen,
                                strategie=_teststrategie())

    assert zeile["status"] == "offen"
    assert "nicht lesbar" in zeile["begruendung"]
    assert db.schatten_trades(kandidat["id"]) == []


def test_offener_kandidat_ohne_parameter_wird_markiert(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    kid = db.schatten_kandidat_anlegen(
        validierung_id=7, eingefroren_am="2026-01-01T00:00:00+00:00",
        symbol=SYMBOL, strategie="test", zeitrahmen=RAHMEN,
        parameter="{}", parameter_hash="h", strategie_version="v1",
        daten_fingerabdruck="a" * 64, daten_bis=_bis(kerzen, 400),
        urteil="zu wenig Daten", regeln=json.dumps(sb.regeln()),
    )
    zeile = db.schatten_kandidat_nach_validierung(7)

    bewertet = sb.bewerte_kandidat(
        db, zeile, cfg, RisikoGrenzen.aus_config(cfg),
        strategie=_teststrategie(),
    )

    assert bewertet["status"] == "ohne_parameter"
    assert bewertet["ausgewertet_am"] is None
    assert db.schatten_trades(kid) == []


def test_pipeline_friert_auch_ohne_parameter_ein(
    cfg, kerzen, monkeypatch, tmp_path, mt5_ohne,
):
    """S1: auch ein Urteil vor der Parameterwahl erhält einen Eintrag."""
    from orakel import pipeline
    from orakel.kern.strategies import strategien

    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    gewaehlte = strategien(cfg)["ema_cross"]
    gesehen: dict = {}

    class StubUrteil:
        urteil = "zu wenig Daten"
        symbol = SYMBOL
        strategie = gewaehlte.name
        beschreibung = gewaehlte.beschreibung
        schluessel = "ema_cross|kein_parameter"
        parameter: dict = {}
        trades: list = []
        gruende: list = []
        erfuellt: list = []
        out_of_sample: dict = {}
        holdout: dict = {}
        holdout_zugriff_id = None
        gesamt: dict = {}
        walk_forward_bestanden = 0.0

        def als_dict(self):
            return {"symbol": self.symbol, "strategie": self.strategie,
                    "beschreibung": self.beschreibung, "zeitrahmen": RAHMEN,
                    "schluessel": self.schluessel, "parameter": self.parameter,
                    "holdout": self.holdout, "out_of_sample": self.out_of_sample,
                    "gruende": self.gruende, "trades": []}

    def merke(*_args, **kwargs):
        gesehen.update(kwargs)
        return 1

    monkeypatch.setattr(pipeline, "load_config", lambda pfad="config.toml": cfg)
    monkeypatch.setattr(pipeline, "sicherstellen_daten",
                        lambda *a, **k: ([SYMBOL], "synthetisch"))
    monkeypatch.setattr(pipeline, "strategien",
                        lambda *a, **k: {gewaehlte.name: gewaehlte})
    monkeypatch.setattr(pipeline, "beurteile_walk_forward",
                        lambda *a, **k: StubUrteil())
    monkeypatch.setattr(pipeline.schattenbuch, "friere_ein", merke)

    pipeline.lauf(bericht_pfad=str(tmp_path / "dashboard.json"),
                  mit_agenten=False, mit_konferenz=False, mit_spider=False,
                  mt5_leser=mt5_ohne)

    assert gesehen["parameter"] == {}
    assert gesehen["urteil"] == "zu wenig Daten"


def test_migration_0020_erhaelt_pipeline_und_entfernt_bericht_bei_downgrade(
    tmp_path,
):
    from orakel.kern import migrationen

    pfad = tmp_path / "stand19.db"
    migrationen.anwenden(pfad, bis=19)
    with sqlite3.connect(pfad) as c:
        c.execute(
            "INSERT INTO schatten_kandidaten(validierung_id,eingefroren_am,"
            "symbol,strategie,zeitrahmen,parameter,parameter_hash,"
            "strategie_version,daten_fingerabdruck,daten_bis,urteil,regeln,"
            "status,trades,kennzahlen,benchmark_pct,ausgewertet_am,begruendung)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (1, "2026-01-01T00:00:00+00:00", SYMBOL, "test", RAHMEN,
             '{"x": 1}', "h", "v1", "a", "2026-01-01 00:00:00", "fertig",
             "{}", "fertig", 25, "{}", 1.5,
             "2026-02-01T00:00:00+00:00", "ok"),
        )
        c.execute(
            "INSERT INTO schatten_trades(kandidat_id,quelle,einstieg,ausstieg,"
            "stueck,netto,rendite_pct,grund,bars)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (1, "schatten", "2026-01-02 00:00:00", "2026-01-02 01:00:00",
             1.0, 2.0, 1.0, "Signal", 4),
        )

    assert migrationen.anwenden(pfad, bis=20)["angewendet"] == [20]
    with sqlite3.connect(pfad) as c:
        assert c.execute(
            "SELECT herkunft FROM schatten_kandidaten"
        ).fetchone()[0] == "pipeline"
        c.execute(
            "INSERT INTO schatten_kandidaten(validierung_id,herkunft,"
            "eingefroren_am,symbol,strategie,zeitrahmen,parameter,"
            "parameter_hash,strategie_version,daten_fingerabdruck,daten_bis,"
            "urteil,regeln,status,trades,kennzahlen,benchmark_pct,"
            "ausgewertet_am,begruendung)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (None, "bericht", "2026-01-01T00:00:00+00:00", SYMBOL, "test",
             RAHMEN, "{}", "h2", "v1", "b", "2026-01-01 00:00:00",
             "abgelehnt", "{}", "offen", 0, "{}", None, None, ""),
        )
        c.execute(
            "INSERT INTO schatten_trades(kandidat_id,quelle,einstieg,ausstieg,"
            "stueck,netto,rendite_pct,grund,bars)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (2, "schatten", "2026-01-02 00:00:00", "2026-01-02 01:00:00",
             1.0, 2.0, 1.0, "Signal", 4),
        )

    ergebnis = migrationen.zurueckrollen(pfad, bis=19)

    assert 20 in ergebnis["zurueckgerollt"]
    with sqlite3.connect(pfad) as c:
        assert c.execute(
            "SELECT COUNT(*) FROM schatten_kandidaten"
        ).fetchone()[0] == 1
        zeile = c.execute(
            "SELECT validierung_id, status FROM schatten_kandidaten"
        ).fetchone()
        assert zeile == (1, "fertig")
        assert c.execute(
            "SELECT COUNT(*) FROM schatten_trades"
        ).fetchone()[0] == 1


def test_migration_0019_erhaelt_bestehende_kandidaten_und_trades(tmp_path):
    from orakel.kern import migrationen

    pfad = tmp_path / "stand18.db"
    migrationen.anwenden(pfad, bis=18)
    with sqlite3.connect(pfad) as c:
        c.execute(
            "INSERT INTO schatten_kandidaten(validierung_id,eingefroren_am,"
            "symbol,strategie,zeitrahmen,parameter,parameter_hash,"
            "strategie_version,daten_fingerabdruck,daten_bis,urteil,regeln,"
            "status,trades,kennzahlen,benchmark_pct,ausgewertet_am,begruendung)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (1, "2026-01-01T00:00:00+00:00", SYMBOL, "test", RAHMEN,
             '{"x": 1}', "h", "v1", "a", "2026-01-01 00:00:00", "fertig",
             "{}", "fertig", 25, "{}", 1.5,
             "2026-02-01T00:00:00+00:00", "ok"),
        )
        c.execute(
            "INSERT INTO schatten_trades(kandidat_id,quelle,einstieg,ausstieg,"
            "stueck,netto,rendite_pct,grund,bars)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (1, "schatten", "2026-01-02 00:00:00", "2026-01-02 01:00:00",
             1.0, 2.0, 1.0, "Signal", 4),
        )

    ergebnis = migrationen.anwenden(pfad)

    assert 19 in ergebnis["angewendet"]
    with sqlite3.connect(pfad) as c:
        kandidat = c.execute(
            "SELECT id, status, trades, parameter FROM schatten_kandidaten"
        ).fetchone()
        assert kandidat == (1, "fertig", 25, '{"x": 1}')
        trade = c.execute(
            "SELECT kandidat_id, quelle FROM schatten_trades"
        ).fetchone()
        assert trade == (1, "schatten")
        assert c.execute(
            "SELECT seq FROM sqlite_sequence WHERE name='schatten_kandidaten'"
        ).fetchone()[0] == 1


def _reihung(db: Facts, nummer: int, *, status: str = "offen",
             ausgewertet_am: str | None = None) -> int:
    kid = db.schatten_kandidat_anlegen(
        validierung_id=nummer, eingefroren_am="2026-01-01T00:00:00+00:00",
        symbol=SYMBOL, strategie="test", zeitrahmen=RAHMEN,
        parameter=json.dumps(PARAMETER), parameter_hash=f"h{nummer}",
        strategie_version="v1", daten_fingerabdruck="a" * 64,
        daten_bis="2026-01-01 00:00:00", urteil="abgelehnt",
        regeln=json.dumps(sb.regeln()), status=status,
    )
    if ausgewertet_am:
        db.schatten_kandidat_aktualisieren(
            kid, status=status, trades=0, kennzahlen="{}", benchmark_pct=None,
            begruendung="", ausgewertet_am=ausgewertet_am,
        )
    return kid


def test_bewerte_offene_haelt_budget_ein_und_rotiert(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    ids = [_reihung(db, nummer) for nummer in (1, 2, 3)]
    gesehen: list[int] = []
    uhr = [0.0]

    def langsam(_db, kandidat, _cfg, _grenzen):
        gesehen.append(int(kandidat["id"]))
        _db.schatten_kandidat_aktualisieren(
            int(kandidat["id"]), status="weiter", trades=0, kennzahlen="{}",
            benchmark_pct=None, begruendung="Test",
            ausgewertet_am=f"2026-01-01T00:00:{len(gesehen):02d}+00:00",
        )
        uhr[0] += 10.0
        return {"id": kandidat["id"], "trades": 0}

    monkeypatch.setattr(sb, "bewerte_kandidat", langsam)

    # Start bei 0 s: der erste Kandidat nach 10 s, der zweite bei 20 s, dann
    # greift die Frist von 15 s. Der dritte bleibt offen.
    erst = sb.bewerte_offene(db, cfg, frist_sekunden=15, uhr=lambda: uhr[0])

    assert gesehen == ids[:2]
    assert erst.gesamt == 3
    assert erst.rest == 1
    assert erst.vollstaendig is False

    # Die ältesten Auswertungen stehen vorn; der übersprungene Kandidat folgt.
    uhr[0] = 0.0
    zweit = sb.bewerte_offene(db, cfg, max_kandidaten=1)

    assert gesehen == [ids[0], ids[1], ids[2]]
    assert zweit.rest == 2
    assert zweit.vollstaendig is False


def test_bewerte_offene_ueberspringt_feste_zustaende(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    _reihung(db, 1, status="fertig")
    _reihung(db, 2, status="ohne_parameter")
    offen = _reihung(db, 3)
    gerufen: list[int] = []

    monkeypatch.setattr(
        sb, "bewerte_kandidat",
        lambda _db, kandidat, _cfg, _g: gerufen.append(int(kandidat["id"]))
        or {"id": kandidat["id"], "trades": 4})

    lauf = sb.bewerte_offene(db, cfg)

    assert gerufen == [offen]
    assert lauf.gesamt == 3
    assert lauf.rest == 0
    assert lauf.vollstaendig is True


def test_bewerte_offene_prueft_mindestens_einen_kandidaten(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    offen = _reihung(db, 1)
    gerufen: list[int] = []

    monkeypatch.setattr(
        sb, "bewerte_kandidat",
        lambda _db, kandidat, _cfg, _g: gerufen.append(int(kandidat["id"]))
        or {"id": kandidat["id"], "trades": 0})

    lauf = sb.bewerte_offene(db, cfg, frist_sekunden=0, uhr=lambda: 100.0)

    assert gerufen == [offen]
    assert lauf.rest == 0
    assert lauf.vollstaendig is True


def test_bewerte_alle_bleibt_ohne_budget(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    ids = [_reihung(db, nummer) for nummer in (1, 2)]
    gerufen: list[int] = []

    monkeypatch.setattr(
        sb, "bewerte_kandidat",
        lambda _db, kandidat, _cfg, _g: gerufen.append(int(kandidat["id"]))
        or {"id": kandidat["id"], "trades": 0})

    zeilen = sb.bewerte_alle(db, cfg)

    assert gerufen == ids
    assert len(zeilen) == 2


def test_migration_0019_erlaubt_ohne_parameter_und_rollt_zurueck(cfg):
    from orakel.kern import migrationen

    db = Facts(cfg.db_pfad)
    kid = db.schatten_kandidat_anlegen(
        validierung_id=1, eingefroren_am="2026-01-01T00:00:00+00:00",
        symbol=SYMBOL, strategie="test", zeitrahmen=RAHMEN,
        parameter="{}", parameter_hash="h", strategie_version="v1",
        daten_fingerabdruck="a" * 64, daten_bis="2026-01-01 00:00:00",
        urteil="zu wenig Daten", regeln=json.dumps(sb.regeln()),
        status="ohne_parameter",
    )
    assert kid > 0
    assert db.schatten_kandidat_nach_validierung(1)["status"] == "ohne_parameter"

    nummern = [m.nummer for m in migrationen.dateien()]
    assert 19 in nummern

    ergebnis = migrationen.zurueckrollen(cfg.db_pfad, bis=18)

    assert 19 in ergebnis["zurueckgerollt"]
    assert db.schatten_kandidat_nach_validierung(1)["status"] == "offen"


def test_migration_0018_entfernt_die_tabellen_bei_downgrade(cfg):
    from orakel.kern import migrationen

    db = Facts(cfg.db_pfad)
    db.schatten_kandidat_anlegen(
        validierung_id=1, eingefroren_am="2026-01-01T00:00:00+00:00",
        symbol=SYMBOL, strategie="test", zeitrahmen=RAHMEN,
        parameter=json.dumps(PARAMETER), parameter_hash="h",
        strategie_version="v1", daten_fingerabdruck="a" * 64,
        daten_bis="2026-01-01 00:00:00", urteil="abgelehnt",
        regeln=json.dumps(sb.regeln()),
    )
    nummern = [m.nummer for m in migrationen.dateien()]
    assert 18 in nummern

    ergebnis = migrationen.zurueckrollen(cfg.db_pfad, bis=nummern[nummern.index(18) - 1])
    assert 18 in ergebnis["zurueckgerollt"]

    with db.conn() as c:
        tabellen = {zeile["name"] for zeile in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "schatten_kandidaten" not in tabellen
    assert "schatten_trades" not in tabellen
