from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from orakel import holdout_bericht, web
from orakel.kern.db import Facts

VON = "2024-01-01 00:00:00"
BIS = "2024-05-04 00:00:00"
FP = "a" * 64
FP2 = "b" * 64


def _validierung(
    db: Facts, *, symbol: str = "EURUSD", strategie: str = "s1",
    schluessel: str = "s1|x=1", parameter: dict | None = None,
    urteil: str = "abgelehnt", von: str = VON, bis: str = BIS,
    fingerabdruck: str = FP, zeitrahmen: str = "M15",
) -> int:
    parameter = {"x": 1} if parameter is None else parameter
    return db.validierung_speichern(
        symbol, strategie, schluessel, parameter, urteil, "Teststrategie",
        {"out_of_sample": {"profit_factor": 1.5, "rendite_pct": 1.0,
                           "trades": 30}},
        lauf="L1", zeitrahmen=zeitrahmen,
        pruefpass={
            "daten_fingerabdruck": fingerabdruck,
            "daten_von": von, "daten_bis": bis, "kerzen": 500,
            "config_hash": "cfg1", "code_commit": "c" * 40,
            "strategie_version": "v1",
        },
    )


def _oeffnen(
    db: Facts, *, symbol: str = "EURUSD", strategie: str = "s1",
    parameter_hash: str = "p1", fingerabdruck: str = FP,
    zweck: str = "pipeline", zeit: str = "2026-12-01T10:00:00+00:00",
    validierung_id: int | None = None,
) -> int:
    return db.holdout_zugriff_speichern(
        lauf="L1", symbol=symbol, strategie=strategie,
        parameter_hash=parameter_hash, daten_fingerabdruck=fingerabdruck,
        zweck=zweck, ergebnis="abgelehnt", zeit=zeit,
        validierung_id=validierung_id,
    )


def test_familie_mit_oeffnungen_und_datenbasis(cfg):
    db = Facts(cfg.db_pfad)
    vid = _validierung(db)
    _oeffnen(db, validierung_id=vid, parameter_hash="p1",
             zeit="2026-12-01T10:00:00+00:00")
    _oeffnen(db, parameter_hash="p2", zeit="2026-12-02T10:00:00+00:00")
    _oeffnen(db, parameter_hash="p2", zweck="bericht",
             zeit="2026-12-03T10:00:00+00:00")

    ergebnis = holdout_bericht.bericht(cfg.db_pfad)

    assert ergebnis["schema"] == "holdout-bericht.v1"
    assert len(ergebnis["familien"]) == 1
    familie = ergebnis["familien"][0]
    assert familie["symbol"] == "EURUSD"
    assert familie["zeitrahmen"] == "M15"
    assert familie["daten_von"] == VON
    assert familie["daten_bis"] == BIS
    assert familie["daten_fingerabdruecke"] == [FP]
    assert familie["oeffnungen"] == 3
    assert familie["pipeline"] == 2
    assert familie["bericht"] == 1
    assert familie["kandidaten"] == 2
    assert "kandidaten_je_oeffnung" not in familie
    assert familie["wiederholte_oeffnungen"] == 1
    assert familie["letzte_oeffnung"] == "2026-12-03T10:00:00+00:00"
    assert familie["warnung"] is False
    z = ergebnis["zusammenfassung"]
    assert z["familien"] == 1
    assert z["oeffnungen"] == 3
    assert z["oeffnungen_mit_familie"] == 3
    assert z["ohne_familie_oeffnungen"] == 0
    assert z["kandidaten"] == 2
    assert z["letzte_oeffnung"] == "2026-12-03T10:00:00+00:00"


def test_familie_ohne_oeffnung_bleibt_im_bericht(cfg):
    db = Facts(cfg.db_pfad)
    _validierung(db)

    ergebnis = holdout_bericht.bericht(cfg.db_pfad)

    assert len(ergebnis["familien"]) == 1
    familie = ergebnis["familien"][0]
    assert familie["oeffnungen"] == 0
    assert familie["kandidaten"] == 0
    assert "kandidaten_je_oeffnung" not in familie
    assert familie["letzte_oeffnung"] == ""
    assert familie["warnung"] is False
    assert ergebnis["zusammenfassung"]["oeffnungen"] == 0
    assert ergebnis["zusammenfassung"]["warnungen"] == 0


def test_warnung_ab_fuenf_oeffnungen(cfg):
    db = Facts(cfg.db_pfad)
    _validierung(db)
    for i in range(4):
        _oeffnen(db, parameter_hash=f"p{i}")
    assert holdout_bericht.bericht(cfg.db_pfad)["familien"][0]["warnung"] is False

    _oeffnen(db, parameter_hash="p4")
    ergebnis = holdout_bericht.bericht(cfg.db_pfad)

    familie = ergebnis["familien"][0]
    assert familie["warnung"] is True
    assert "5" in familie["warnung_text"]
    assert ergebnis["zusammenfassung"]["warnungen"] == 1
    assert ergebnis["zusammenfassung"]["oeffnungen"] == 5


def test_ohne_familie_bleibt_sichtbar(cfg):
    db = Facts(cfg.db_pfad)
    _oeffnen(db, symbol="US500", parameter_hash="p9", fingerabdruck=FP2,
             zeit="2026-12-04T10:00:00+00:00")

    ergebnis = holdout_bericht.bericht(cfg.db_pfad)

    assert ergebnis["familien"] == []
    assert len(ergebnis["ohne_familie"]) == 1
    eintrag = ergebnis["ohne_familie"][0]
    assert eintrag["symbol"] == "US500"
    assert eintrag["daten_fingerabdruecke"] == [FP2]
    assert eintrag["oeffnungen"] == 1
    assert "zeitrahmen" not in eintrag
    assert "grund" in eintrag
    assert "Keine belegte Familie" in eintrag["grund"]
    assert eintrag["letzte_oeffnung"] == "2026-12-04T10:00:00+00:00"
    z = ergebnis["zusammenfassung"]
    assert z["oeffnungen"] == 1
    assert z["oeffnungen_mit_familie"] == 0
    assert z["ohne_familie_oeffnungen"] == 1


def test_bericht_schreibt_nichts(cfg):
    db = Facts(cfg.db_pfad)
    vid = _validierung(db)
    _oeffnen(db, validierung_id=vid)

    def bestand() -> dict[str, object]:
        with db.conn() as c:
            return {
                "validierungen": c.execute(
                    "SELECT COUNT(*) FROM validierungen"
                ).fetchone()[0],
                "holdout_zugriffe": c.execute(
                    "SELECT COUNT(*) FROM holdout_zugriffe"
                ).fetchone()[0],
                "trades": c.execute(
                    "SELECT COUNT(*) FROM trades"
                ).fetchone()[0],
                "entscheide": c.execute(
                    "SELECT COUNT(*) FROM entscheide"
                ).fetchone()[0],
                "auswahl": c.execute(
                    "SELECT COUNT(*) FROM auswahl"
                ).fetchone()[0],
                "user_version": c.execute(
                    "PRAGMA user_version"
                ).fetchone()[0],
                "tabellen": tuple(sorted(
                    zeile[0] for zeile in c.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                )),
            }

    vorher = bestand()
    holdout_bericht.bericht(cfg.db_pfad)
    assert bestand() == vorher


def test_mehrdeutige_datenbasis_wird_als_solche_gemeldet(cfg):
    db = Facts(cfg.db_pfad)
    _validierung(db, zeitrahmen="M15")
    _validierung(db, zeitrahmen="H1", schluessel="s1|x=2",
                 parameter={"x": 2})
    _oeffnen(db)

    ergebnis = holdout_bericht.bericht(cfg.db_pfad)

    assert len(ergebnis["familien"]) == 2
    assert all(f["oeffnungen"] == 0 for f in ergebnis["familien"])
    eintrag = ergebnis["ohne_familie"][0]
    assert "Mehrere Familien" in eintrag["grund"]


def test_falsche_verknuepfung_wird_nicht_uebernommen(cfg):
    db = Facts(cfg.db_pfad)
    vid = _validierung(db)
    _oeffnen(db, symbol="US500", fingerabdruck=FP2, validierung_id=vid)

    ergebnis = holdout_bericht.bericht(cfg.db_pfad)

    eintrag = ergebnis["ohne_familie"][0]
    assert eintrag["symbol"] == "US500"
    assert "Verknüpfte Validierung" in eintrag["grund"]
    assert ergebnis["familien"][0]["symbol"] == "EURUSD"
    assert ergebnis["familien"][0]["oeffnungen"] == 0


def test_alter_bestand_wird_nicht_migriert(cfg, capsys, tmp_path):
    quelle = Path(__file__).resolve().parents[1] / "seed" / "orakel-seed.db"
    ziel = tmp_path / "alt.db"
    shutil.copyfile(quelle, ziel)

    def zustand() -> tuple[int, tuple[str, ...]]:
        con = sqlite3.connect(
            f"{ziel.resolve().as_uri()}?mode=ro", uri=True,
        )
        try:
            version = int(con.execute("PRAGMA user_version").fetchone()[0])
            tabellen = tuple(sorted(
                zeile[0] for zeile in con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            ))
        finally:
            con.close()
        return version, tabellen

    vorher = zustand()
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "holdout", "--bericht",
        "--db", str(ziel),
    ])

    assert code == 2
    assert "Evidenz-Schema" in capsys.readouterr().err
    assert zustand() == vorher


def test_cli_json_und_tabelle(cfg, capsys):
    db = Facts(cfg.db_pfad)
    _validierung(db)
    for i in range(5):
        _oeffnen(db, parameter_hash=f"p{i}",
                 zeit=f"2026-12-0{i + 1}T10:00:00+00:00")
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "holdout", "--bericht",
        "--db", str(cfg.db_pfad), "--json",
    ])
    daten = json.loads(capsys.readouterr().out)
    assert code == 0
    assert daten["schema"] == "holdout-bericht.v1"
    assert daten["zusammenfassung"]["oeffnungen"] == 5
    assert daten["zusammenfassung"]["warnungen"] == 1

    code = main([
        "--config", "config.toml", "holdout", "--bericht",
        "--db", str(cfg.db_pfad),
    ])
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Holdout-Bericht" in ausgabe
    assert "keine Orderaenderung" in ausgabe
    assert "WARNUNG" in ausgabe
    assert "\ufffd" not in ausgabe


def test_cli_leere_datenbank(cfg, capsys):
    Facts(cfg.db_pfad)
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "holdout", "--bericht",
        "--db", str(cfg.db_pfad),
    ])

    assert code == 0
    assert "Keine Holdout-Oeffnung" in capsys.readouterr().out


def test_cli_meldet_fehlende_datenbank(cfg, capsys, tmp_path):
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "holdout", "--bericht",
        "--db", str(tmp_path / "fehlt.db"),
    ])

    assert code == 2
    assert "Datenbank nicht gefunden" in capsys.readouterr().err


def test_api_route_liefert_bericht(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    vid = _validierung(db)
    _oeffnen(db, validierung_id=vid)
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    monkeypatch.setenv("ORAKEL_AUTH_USER", "orakel")
    monkeypatch.setenv("ORAKEL_AUTH_PASS", "geheim")

    with TestClient(web.create_app(hintergrund=False)) as client:
        ohne_login = client.get("/api/holdout/bericht")
        mit_login = client.get(
            "/api/holdout/bericht", auth=("orakel", "geheim"),
        )

    assert ohne_login.status_code == 401
    assert mit_login.status_code == 200
    daten = mit_login.json()
    assert daten["schema"] == "holdout-bericht.v1"
    assert daten["zusammenfassung"]["oeffnungen"] == 1
    assert daten["familien"][0]["symbol"] == "EURUSD"
    assert mit_login.headers["cache-control"] == "no-store"
