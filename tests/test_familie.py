from __future__ import annotations

import json

from orakel import familie
from orakel.kern.db import Facts

VON = "2024-01-01 00:00:00"
BIS = "2024-05-04 00:00:00"
KANDIDAT = {"profit_factor": 1.5, "rendite_pct": 1.0, "trades": 30}


def _speichern(
    db: Facts, *, symbol: str = "EURUSD", strategie: str = "s1",
    schluessel: str = "s1|x=1", parameter: dict | None = None,
    urteil: str = "abgelehnt", zeitrahmen: str = "M15",
    von: str = VON, bis: str = BIS, fingerabdruck: str = "a" * 64,
    config_hash: str = "cfg1", version: str = "v1",
    bericht: dict | None = None, pruefpass: bool = True,
) -> int:
    parameter = {"x": 1} if parameter is None else parameter
    p = None
    if pruefpass:
        p = {
            "daten_fingerabdruck": fingerabdruck,
            "daten_von": von,
            "daten_bis": bis,
            "kerzen": 500,
            "config_hash": config_hash,
            "code_commit": "c" * 40,
            "strategie_version": version,
        }
    daten = dict(bericht or {"out_of_sample": dict(KANDIDAT)})
    return db.validierung_speichern(
        symbol, strategie, schluessel, parameter, urteil, "Teststrategie",
        daten, lauf="L1", zeitrahmen=zeitrahmen, pruefpass=p,
    )


def test_gruppiert_nach_symbol_zeitrahmen_und_zeitraum(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, symbol="EURUSD", schluessel="s1|x=1")
    _speichern(db, symbol="EURUSD", schluessel="s1|x=2", parameter={"x": 2})
    _speichern(db, symbol="EURUSD", schluessel="s1|x=3", parameter={"x": 3},
               zeitrahmen="H1")
    _speichern(db, symbol="US500", schluessel="s1|x=1")
    _speichern(db, symbol="EURUSD", schluessel="s1|x=1", von="2024-06-01 00:00:00",
               bis="2024-10-01 00:00:00", fingerabdruck="b" * 64)

    ergebnis = familie.bericht(db)

    assert ergebnis["schema"] == "familie.v1"
    assert ergebnis["zusammenfassung"]["familien"] == 4
    assert ergebnis["zusammenfassung"]["validierungen"] == 5
    schluessel = {(f["symbol"], f["zeitrahmen"], f["daten_von"], f["daten_bis"])
                  for f in ergebnis["familien"]}
    assert ("EURUSD", "M15", VON, BIS) in schluessel
    assert ("EURUSD", "H1", VON, BIS) in schluessel
    assert ("US500", "M15", VON, BIS) in schluessel
    assert ("EURUSD", "M15", "2024-06-01 00:00:00", "2024-10-01 00:00:00") in schluessel


def test_zaehlt_kandidaten_strategien_und_urteile(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1", urteil="abgelehnt")
    _speichern(db, schluessel="s1|x=1", urteil="bestanden")
    _speichern(db, strategie="s2", schluessel="s2|y=5", parameter={"y": 5},
               urteil="abgelehnt")
    _speichern(db, strategie="s2", schluessel="", parameter={},
               urteil="zu wenig Daten")

    ergebnis = familie.bericht(db)
    f = ergebnis["familien"][0]

    assert f["validierungen"] == 4
    assert f["kandidaten"] == 2
    assert f["strategien"] == 2
    assert f["bestanden"] == 1
    assert f["abgelehnt"] == 2
    assert f["sonstige"] == 1
    assert f["ohne_parameter"] == 1
    assert f["top_kandidat"]["parameter"]
    assert ergebnis["zusammenfassung"]["bestanden"] == 1
    assert ergebnis["zusammenfassung"]["abgelehnt"] == 2
    assert ergebnis["zusammenfassung"]["sonstige"] == 1
    assert ergebnis["zusammenfassung"]["ohne_parameter"] == 1


def test_ohne_pruefpass_und_ohne_zeitrahmen_werden_uebersprungen(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1", pruefpass=False)
    vid = _speichern(db, schluessel="s1|x=2", parameter={"x": 2})
    with db.conn() as c:
        c.execute("UPDATE validierungen SET bericht=? WHERE id=?",
                  (json.dumps({"gruende": []}), vid))
    _speichern(db, schluessel="s1|x=3", parameter={"x": 3})

    ergebnis = familie.bericht(db)

    assert ergebnis["zusammenfassung"]["ohne_pruefpass"] == 1
    assert ergebnis["zusammenfassung"]["ohne_zeitrahmen"] == 1
    assert ergebnis["zusammenfassung"]["familien"] == 1
    assert ergebnis["familien"][0]["validierungen"] == 1


def test_unvollstaendiger_pruefpass_zaehlt_nicht(cfg):
    db = Facts(cfg.db_pfad)
    vid = _speichern(db, schluessel="s1|x=1")
    with db.conn() as c:
        c.execute("UPDATE validierungen SET daten_fingerabdruck='' WHERE id=?", (vid,))

    ergebnis = familie.bericht(db)

    assert ergebnis["familien"] == []
    assert ergebnis["zusammenfassung"]["ohne_pruefpass"] == 1


def test_hoechster_profit_factor_nutzt_out_of_sample(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1", bericht={
        "out_of_sample": {"profit_factor": 1.8, "rendite_pct": 2.0, "trades": 30},
        "gesamt": {"profit_factor": 9.0, "rendite_pct": 50.0, "trades": 90},
    })

    f = familie.bericht(db)["familien"][0]

    assert f["hoechster_profit_factor"] == 1.8
    assert f["top_kandidat"]["profit_factor"] == 1.8
    assert f["top_kandidat"]["rendite_pct"] == 2.0


def test_ohne_out_of_sample_gilt_gesamt(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1", bericht={
        "out_of_sample": {},
        "gesamt": {"profit_factor": 1.2, "rendite_pct": 1.5, "trades": 40},
    })

    f = familie.bericht(db)["familien"][0]

    assert f["hoechster_profit_factor"] == 1.2
    assert f["top_kandidat"]["trades"] == 40


def test_kaputtes_parameter_json_zaehlt_als_ohne_parameter(cfg):
    db = Facts(cfg.db_pfad)
    vid = _speichern(db, schluessel="s1|x=1")
    with db.conn() as c:
        c.execute("UPDATE validierungen SET parameter='[1]' WHERE id=?", (vid,))

    f = familie.bericht(db)["familien"][0]

    assert f["ohne_parameter"] == 1
    assert f["kandidaten"] == 0
    assert f["top_kandidat"] is None


def test_ohne_parameter_bleibt_der_top_kandidat_leer(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="", parameter={}, bericht={"out_of_sample": {}})

    f = familie.bericht(db)["familien"][0]

    assert f["ohne_parameter"] == 1
    assert f["hoechster_profit_factor"] is None
    assert f["top_kandidat"] is None


def test_gleichstand_entscheidet_rendite_dann_reihenfolge(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1", bericht={
        "out_of_sample": {"profit_factor": 2.0, "rendite_pct": 1.0, "trades": 30},
    })
    _speichern(db, schluessel="s1|x=2", parameter={"x": 2}, bericht={
        "out_of_sample": {"profit_factor": 2.0, "rendite_pct": 3.0, "trades": 30},
    })
    _speichern(db, schluessel="s1|x=3", parameter={"x": 3}, bericht={
        "out_of_sample": {"profit_factor": 2.0, "rendite_pct": 3.0, "trades": 30},
    })

    f = familie.bericht(db)["familien"][0]

    assert f["top_kandidat"]["schluessel"] == "s1|x=2"
    assert f["top_kandidat"]["validierung_id"] == 2


def test_zaehlt_fingerabdruecke_konfigurationen_und_versionen(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1")
    _speichern(db, schluessel="s1|x=2", parameter={"x": 2},
               fingerabdruck="b" * 64, config_hash="cfg2", version="v2")

    f = familie.bericht(db)["familien"][0]

    assert f["daten_fingerabdruecke"] == 2
    assert f["config_hashes"] == 2
    assert f["strategie_versionen"] == 2


def test_gemischte_datenbasis_wird_nicht_gerankt(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1")
    _speichern(db, schluessel="s1|x=2", parameter={"x": 2},
               fingerabdruck="b" * 64)

    ergebnis = familie.bericht(db)
    f = ergebnis["familien"][0]

    assert f["gemischt"] is True
    assert f["hoechster_profit_factor"] is None
    assert f["top_kandidat"] is None
    assert ergebnis["zusammenfassung"]["gemischte_familien"] == 1


def _bestand(db: Facts) -> dict:
    with db.conn() as c:
        return {
            "validierungen": c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0],
            "trades": c.execute("SELECT COUNT(*) FROM trades").fetchone()[0],
            "entscheide": c.execute("SELECT COUNT(*) FROM entscheide").fetchone()[0],
            "auswahl": c.execute("SELECT COUNT(*) FROM auswahl").fetchone()[0],
            "tabellen": tuple(sorted(
                z["name"] for z in c.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")
            )),
        }


def test_familie_aus_zeile_liefert_die_datenbasis(cfg):
    db = Facts(cfg.db_pfad)
    vid = _speichern(db, schluessel="s1|x=1")
    with db.conn() as c:
        zeile = c.execute(
            "SELECT * FROM validierungen WHERE id=?", (vid,)
        ).fetchone()

    eintrag = familie.familie_aus_zeile(zeile)

    assert eintrag is not None
    assert eintrag["symbol"] == "EURUSD"
    assert eintrag["zeitrahmen"] == "M15"
    assert eintrag["daten_von"] == VON
    assert eintrag["daten_bis"] == BIS
    assert eintrag["daten_fingerabdruck"] == "a" * 64


def test_register_schreibt_nichts(cfg):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1")
    vorher = _bestand(db)

    familie.bericht(db)

    assert _bestand(db) == vorher


def test_cli_json_und_tabelle(cfg, capsys):
    db = Facts(cfg.db_pfad)
    _speichern(db, schluessel="s1|x=1")
    _speichern(db, schluessel="s1|x=2", parameter={"x": 2}, urteil="bestanden")
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "familie", "--db", str(cfg.db_pfad),
        "--json",
    ])
    daten = json.loads(capsys.readouterr().out)
    assert code == 0
    assert daten["schema"] == "familie.v1"
    assert daten["zusammenfassung"]["validierungen"] == 2

    code = main([
        "--config", "config.toml", "familie", "--db", str(cfg.db_pfad),
    ])
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "keine Orderaenderung" in ausgabe
    assert "max PF" in ausgabe
    assert "\ufffd" not in ausgabe


def test_cli_leere_datenbank(cfg, capsys):
    Facts(cfg.db_pfad)
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "familie", "--db", str(cfg.db_pfad),
    ])

    assert code == 0
    assert "Keine belegte Familie" in capsys.readouterr().out


def test_cli_meldet_fehlende_datenbank(cfg, capsys, tmp_path):
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "familie",
        "--db", str(tmp_path / "fehlt.db"),
    ])

    assert code == 2
    assert "Datenbank nicht gefunden" in capsys.readouterr().err
