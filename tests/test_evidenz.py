"""Prüfpass: Datenbindung, Config-Hash und Deduplizierung (Evidenz-Schema)."""
from __future__ import annotations

import pandas as pd
import pytest

from orakel.evidenz import (
    Pruefpass,
    config_hash,
    config_hash_fuer_lauf,
    fingerabdruck_aus_df,
    kerzen_fingerabdruck,
    strategie_version,
)
from orakel.kern.db import Facts
from orakel.kern.strategies import strategien


def _zeilen(df: pd.DataFrame) -> list[tuple]:
    return list(df[["ts", "open", "high", "low", "close", "volume"]]
                .itertuples(index=False, name=None))


def _pruefpass(kerzen, cfg, strategie, commit: str = "a" * 40) -> Pruefpass:
    return Pruefpass.aus_teilen(
        fingerabdruck_aus_df(kerzen, "TEST", "M15"),
        config_hash_fuer_lauf(cfg), commit, strategie_version(strategie),
    )


def test_fingerabdruck_ist_reihenfolge_unabhaengig(kerzen):
    vorwaerts = kerzen_fingerabdruck("TEST", "M15", _zeilen(kerzen))
    rueckwaerts = kerzen_fingerabdruck("TEST", "M15", list(reversed(_zeilen(kerzen))))

    assert vorwaerts == rueckwaerts
    assert vorwaerts["kerzen"] == len(kerzen)
    assert len(vorwaerts["daten_fingerabdruck"]) == 64


def test_fingerabdruck_reagiert_auf_eine_geaenderte_kerze(kerzen):
    basis = kerzen_fingerabdruck("TEST", "M15", _zeilen(kerzen))
    geaendert = kerzen.copy()
    geaendert.loc[0, "close"] = float(geaendert.loc[0, "close"]) + 0.0001

    neu = kerzen_fingerabdruck("TEST", "M15", _zeilen(geaendert))

    assert neu["daten_fingerabdruck"] != basis["daten_fingerabdruck"]
    assert neu["kerzen"] == basis["kerzen"]


def test_fingerabdruck_trennt_symbol_und_zeitrahmen(kerzen):
    m15 = kerzen_fingerabdruck("TEST", "M15", _zeilen(kerzen))
    h1 = kerzen_fingerabdruck("TEST", "H1", _zeilen(kerzen))
    anderes = kerzen_fingerabdruck("ANDERES", "M15", _zeilen(kerzen))

    assert m15["daten_fingerabdruck"] != h1["daten_fingerabdruck"]
    assert m15["daten_fingerabdruck"] != anderes["daten_fingerabdruck"]


def test_fingerabdruck_aus_df_ist_derselbe_wert(kerzen):
    aus_df = fingerabdruck_aus_df(kerzen, "TEST", "M15")
    aus_zeilen = kerzen_fingerabdruck("TEST", "M15", _zeilen(kerzen))

    assert aus_df == aus_zeilen


def test_fingerabdruck_aus_df_erkennt_unsortierte_reihen(kerzen):
    gemischt = pd.concat([kerzen.iloc[2:], kerzen.iloc[:2]], ignore_index=True)

    assert fingerabdruck_aus_df(gemischt, "TEST", "M15") == \
        kerzen_fingerabdruck("TEST", "M15", _zeilen(kerzen))


def test_config_hash_ignoriert_pfade_und_sieht_grenzen(cfg):
    vorher = config_hash(cfg)
    cfg._d["basis"]["db_pfad"] = "irgendwo/anders.db"
    cfg._d["basis"]["daten_ordner"] = "irgendwo/daten"
    cfg._d["basis"]["vault_ordner"] = "irgendwo/vault"

    assert config_hash(cfg) == vorher

    cfg._d["validierung"]["min_profit_factor"] = 1.5
    assert config_hash(cfg) != vorher


def test_strategie_version_ist_stabil_und_trennt_strategien(cfg):
    erste = strategien(cfg)["donchian"]
    zweite = strategien(cfg)["donchian"]
    andere = strategien(cfg)["ema_cross"]

    assert strategie_version(erste) == strategie_version(zweite)
    assert strategie_version(erste) != strategie_version(andere)


def test_code_commit_markiert_schmutzigen_arbeitsbaum(monkeypatch):
    from orakel import evidenz

    class Lauf:
        def __init__(self, stdout: str, returncode: int = 0):
            self.stdout = stdout
            self.returncode = returncode

    status = {"text": "", "code": 0}

    def git(*argumente):
        if argumente[0] == "rev-parse":
            return Lauf("a" * 40 + "\n")
        return Lauf(status["text"], status["code"])

    monkeypatch.setattr(evidenz, "_git", git)

    assert evidenz.code_commit() == "a" * 40
    status["text"] = " M orakel/evidenz.py\n"
    assert evidenz.code_commit() == "a" * 40 + "-dirty"
    status["text"] = ""
    status["code"] = 1
    assert evidenz.code_commit() == "a" * 40 + "-dirty"


def test_config_hash_fuer_lauf_skaliert_den_richter_zeitrahmen(cfg):
    cfg._d["basis"]["richter_zeitrahmen"] = "H1"

    assert config_hash_fuer_lauf(cfg) == config_hash(cfg.fuer_zeitrahmen("H1"))
    assert config_hash_fuer_lauf(cfg) != config_hash(cfg)


def test_migration_legt_pruefpass_spalten_an(cfg):
    db = Facts(cfg.db_pfad)
    with db.conn() as c:
        spalten = {zeile["name"] for zeile in c.execute("PRAGMA table_info(validierungen)")}

    assert {"daten_fingerabdruck", "daten_von", "daten_bis", "kerzen",
            "config_hash", "code_commit", "strategie_version"} <= spalten


def test_deduplizierung_trennt_verschiedene_datenstaende(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    strategie = strategien(cfg)["donchian"]
    pass_ = _pruefpass(kerzen, cfg, strategie).als_dict()
    bericht = {"out_of_sample": {"profit_factor": 1.2}, "gruende": []}

    erste = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L1", pruefpass=pass_,
    )
    gleiche = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L2", pruefpass=pass_,
    )
    anderer_stand = dict(pass_, daten_fingerabdruck="b" * 64)
    neu = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L3", pruefpass=anderer_stand,
    )

    assert gleiche == erste
    assert neu != erste
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0] == 2


def test_migration_0015_downgrade_erhaelt_validierungszeilen(cfg):
    from orakel.kern import migrationen

    db = Facts(cfg.db_pfad)
    db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", {"gruende": []}, lauf="L1",
    )
    with db.conn() as c:
        vorher = c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0]

    nummern = [m.nummer for m in migrationen.dateien()]
    # Bis vor 0015 zurückrollen, auch wenn danach weitere Migrationen folgen.
    ergebnis = migrationen.zurueckrollen(cfg.db_pfad, bis=nummern[nummern.index(15) - 1])

    assert set(ergebnis["zurueckgerollt"]) == set(nummern[nummern.index(15):])
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0] == vorher
        spalten = {zeile["name"] for zeile in c.execute("PRAGMA table_info(validierungen)")}
    assert "daten_fingerabdruck" not in spalten


def test_pruefpass_lehnt_negative_kerzenzahl_ab():
    with pytest.raises(ValueError, match="kerzen"):
        Pruefpass.aus_teilen(
            {"daten_fingerabdruck": "a" * 64, "daten_von": "2025-01-01 00:00:00",
             "daten_bis": "2025-01-01 00:15:00", "kerzen": -1},
            "b" * 64, "c" * 40, "d" * 64,
        )


def test_unvollstaendiger_pruefpass_wird_abgelehnt(cfg):
    db = Facts(cfg.db_pfad)

    with pytest.raises(ValueError, match="Prüfpass unvollständig"):
        db.validierung_speichern(
            "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
            "abgelehnt", "Test", {"gruende": []}, lauf="L1",
            pruefpass={"daten_fingerabdruck": "c" * 64, "kerzen": 1},
        )


def test_speicherpfad_lehnt_nicht_ganzzahlige_kerzenzahl_ab(cfg):
    db = Facts(cfg.db_pfad)

    with pytest.raises(ValueError, match="kerzen"):
        db.validierung_speichern(
            "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
            "abgelehnt", "Test", {"gruende": []}, lauf="L1",
            pruefpass={
                "daten_fingerabdruck": "c" * 64,
                "daten_von": "2025-01-01 00:00:00",
                "daten_bis": "2025-01-01 00:15:00",
                "kerzen": 2.9, "config_hash": "d" * 64,
                "code_commit": "e" * 40, "strategie_version": "f" * 64,
            },
        )


def test_deduplizierung_trennt_konfigurationen(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    strategie = strategien(cfg)["donchian"]
    erster = _pruefpass(kerzen, cfg, strategie).als_dict()
    bericht = {"out_of_sample": {"profit_factor": 1.2}, "gruende": []}
    erste_id = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L1", pruefpass=erster,
    )
    zweiter = dict(erster, config_hash="b" * 64)
    zweite_id = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L2", pruefpass=zweiter,
    )

    assert zweite_id != erste_id
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0] == 2
        gespeichert = c.execute(
            "SELECT config_hash FROM validierungen WHERE id=?", (erste_id,)
        ).fetchone()[0]
    assert gespeichert == erster["config_hash"]


def test_pipeline_schreibt_den_pruefpass(cfg, kerzen, monkeypatch, tmp_path, mt5_ohne):
    from orakel import pipeline

    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    from orakel.datenakte import erstelle_datenakte

    erstelle_datenakte(db, cfg, "TEST", "M15")

    class Urteil:
        urteil = "abgelehnt"
        schluessel = "test|lookback=20"
        parameter = {"lookback": 20}
        trades: list = []
        gruende = ["Testurteil"]
        out_of_sample = {"profit_factor": 1.0}
        holdout: dict = {}
        holdout_zugriff_id = None
        gesamt: dict = {}
        walk_forward_bestanden = 0.0

        def als_dict(self):
            return {"zeitrahmen": "M15", "out_of_sample": self.out_of_sample,
                    "gruende": self.gruende, "trades": []}

    class Strategie:
        name = "test"
        beschreibung = "Teststrategie"

        def rechner(self, df):
            return None

    monkeypatch.setattr(pipeline, "load_config", lambda pfad="config.toml": cfg)
    monkeypatch.setattr(pipeline, "sicherstellen_daten",
                        lambda *a, **k: (["TEST"], "synthetisch"))
    monkeypatch.setattr(pipeline, "strategien", lambda *a, **k: {"test": Strategie()})
    monkeypatch.setattr(pipeline, "beurteile_walk_forward", lambda *a, **k: Urteil())

    pipeline.lauf(bericht_pfad=str(tmp_path / "dashboard.json"),
                  mit_agenten=False, mit_konferenz=False, mit_spider=False,
                  mt5_leser=mt5_ohne)

    zeile = db.validierung(1)
    assert zeile is not None
    assert zeile["daten_fingerabdruck"] == \
        fingerabdruck_aus_df(kerzen, "TEST", "M15")["daten_fingerabdruck"]
    assert zeile["kerzen"] == len(kerzen)
    assert zeile["config_hash"] == config_hash_fuer_lauf(cfg)
    assert zeile["strategie_version"]


def test_altzeile_ohne_pruefpass_wird_nicht_verschmolzen(cfg):
    db = Facts(cfg.db_pfad)
    bericht = {"zeitrahmen": "M15", "gruende": []}
    alt = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L1",
    )
    neu = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Test", bericht, lauf="L2",
        pruefpass={
            "daten_fingerabdruck": "c" * 64,
            "daten_von": "2025-01-01 00:00:00",
            "daten_bis": "2025-01-01 00:15:00",
            "kerzen": 1, "config_hash": "d" * 64,
            "code_commit": "e" * 40, "strategie_version": "f" * 64,
        },
    )

    assert neu != alt
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM validierungen").fetchone()[0] == 2


def test_pruefpass_lehnt_nicht_ganzzahlige_kerzenzahl_ab():
    with pytest.raises(ValueError, match="kerzen"):
        Pruefpass.aus_teilen(
            {"daten_fingerabdruck": "a" * 64, "daten_von": "2025-01-01 00:00:00",
             "daten_bis": "2025-01-01 00:15:00", "kerzen": 2.9},
            "b" * 64, "c" * 40, "d" * 64,
        )
