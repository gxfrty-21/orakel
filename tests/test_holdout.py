"""Holdout-Protokoll: Abnahmekriterien H1-H6 aus docs/EVIDENZ-SCHEMA.md."""
from __future__ import annotations

import copy
import sqlite3

import pytest

from orakel.config import RisikoGrenzen
from orakel.evidenz import fingerabdruck_aus_df
from orakel.holdout import HoldoutProtokoll, parameter_hash
from orakel.kern.db import Facts
from orakel.kern.judge import HoldoutProtokollFehler, Urteil, pruefe_holdout
from orakel.kern.strategies import strategien
from orakel.strategiebericht import erstelle_bericht, rendere_markdown

PARAMETER = {"fast": 10, "slow": 50}


def _lage(cfg, kerzen):
    db = Facts(cfg.db_pfad)
    strategie = strategien(cfg)["ema_cross"]
    grenzen = RisikoGrenzen.aus_config(cfg)
    pass_ = fingerabdruck_aus_df(kerzen, "TEST", "M15")
    protokoll = HoldoutProtokoll(db, "L1", "pipeline", {"TEST": pass_})
    return db, strategie, grenzen, pass_, protokoll


def _urteil(strategie) -> Urteil:
    return Urteil("TEST", strategie.name, dict(PARAMETER),
                  strategie.beschreibung, "bestanden")


def _zeilen(db: Facts) -> list[sqlite3.Row]:
    with db.conn() as c:
        return list(c.execute("SELECT * FROM holdout_zugriffe ORDER BY id"))


def test_oeffnung_schreibt_genau_eine_zeile(cfg, kerzen):
    """H1 und H2: eine Zeile je Aufruf, vollständig gebunden."""
    db, strategie, grenzen, pass_, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)

    zeilen = _zeilen(db)
    assert len(zeilen) == 1
    zeile = zeilen[0]
    assert zeile["validierung_id"] is None
    assert zeile["lauf"] == "L1"
    assert zeile["symbol"] == "TEST"
    assert zeile["strategie"] == strategie.name
    assert zeile["parameter_hash"] == parameter_hash(PARAMETER)
    assert zeile["daten_fingerabdruck"] == pass_["daten_fingerabdruck"]
    assert zeile["zweck"] == "pipeline"
    assert zeile["ergebnis"] in {"bestanden", "abgelehnt"}
    assert zeile["zeit"]
    assert u.holdout_zugriff_id == zeile["id"]


def test_pruefungsfehler_schreibt_zeile_mit_grund(cfg, kerzen, monkeypatch):
    """H1: auch ein Fehler hinterlässt genau eine Zeile mit Grund."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    def platze(*_args, **_kwargs):
        raise RuntimeError("Backtest nicht möglich")

    monkeypatch.setattr("orakel.kern.judge.backtest", platze)
    with pytest.raises(RuntimeError):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)

    zeilen = _zeilen(db)
    assert len(zeilen) == 1
    assert zeilen[0]["ergebnis"] == "fehler"
    assert "Backtest nicht möglich" in zeilen[0]["grund"]
    assert u.urteil == "abgelehnt"


def test_nicht_schreibbares_protokoll_ist_fail_closed(cfg, kerzen):
    """H3: ohne Zeile gilt der Holdout nicht als bestanden."""
    db, strategie, grenzen, _pass, _protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    def kaputt(_eintrag):
        raise sqlite3.OperationalError("kein Schreibzugriff")

    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=kaputt)

    assert u.urteil == "abgelehnt"
    assert u.holdout_bestanden is False
    assert any("Protokoll" in grund for grund in u.gruende)
    assert _zeilen(db) == []


def test_verknuepft_die_gespeicherte_validierung(cfg, kerzen):
    """H2: die Öffnung wird an die Validierung gebunden, sobald sie existiert."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)
    pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)
    vid = db.validierung_speichern(
        "TEST", strategie.name, u.schluessel or "ema_cross", u.parameter, u.urteil,
        strategie.beschreibung, {"gruende": []}, lauf="L1",
    )

    assert protokoll.verknuepfe(u.holdout_zugriff_id, vid) is True
    assert _zeilen(db)[0]["validierung_id"] == vid


def test_zugriff_bleibt_nach_loeschen_der_validierung(cfg, kerzen):
    """H5: Protokollzeilen werden nicht mit der Validierung gelöscht."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)
    pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)
    vid = db.validierung_speichern(
        "TEST", strategie.name, u.schluessel or "ema_cross", u.parameter, u.urteil,
        strategie.beschreibung, {"gruende": []}, lauf="L1",
    )
    protokoll.verknuepfe(u.holdout_zugriff_id, vid)

    with db.conn() as c:
        c.execute("DELETE FROM validierungen WHERE id=?", (vid,))

    zeilen = _zeilen(db)
    assert len(zeilen) == 1
    assert zeilen[0]["validierung_id"] == vid


def test_bericht_nennt_oeffnungen_je_datenbasis(cfg, kerzen):
    """H4: der Bericht zählt Öffnungen getrennt nach pipeline und bericht."""
    db = Facts(cfg.db_pfad)
    grenzen = RisikoGrenzen.aus_config(cfg)
    fingerabdruck = fingerabdruck_aus_df(kerzen, "TEST", "M15")["daten_fingerabdruck"]
    db.holdout_zugriff_speichern(
        lauf="P-1", symbol="TEST", strategie="ema_cross",
        parameter_hash=parameter_hash(PARAMETER), daten_fingerabdruck=fingerabdruck,
        zweck="pipeline", ergebnis="abgelehnt",
    )

    bericht = erstelle_bericht(
        {"TEST": kerzen}, cfg, grenzen, quelle="Test", commit="0" * 40,
        db=db, lauf="BER-1",
    )

    eintrag = next(e for e in bericht["kandidaten"] if e["strategie"] == "ema_cross")
    assert eintrag["holdout_oeffnungen"] == {"pipeline": 1, "bericht": 1}
    markdown = rendere_markdown(bericht)
    assert "## Holdout-Öffnungen" in markdown
    assert "| TEST | ema_cross | 1 | 1 |" in markdown


def test_protokoll_aendert_keine_grenzen(cfg, kerzen):
    """H6: nur die Protokolltabelle wächst, Gates und Trades bleiben unberührt."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    vorher = copy.deepcopy(cfg["validierung"])
    u = _urteil(strategie)

    pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)

    assert cfg["validierung"] == vorher
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM trades").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM entscheide").fetchone()[0] == 0


def test_migration_0016_entfernt_die_tabelle_bei_downgrade(cfg):
    from orakel.kern import migrationen

    db = Facts(cfg.db_pfad)
    db.holdout_zugriff_speichern(
        lauf="L1", symbol="TEST", strategie="ema_cross",
        parameter_hash=parameter_hash(PARAMETER), daten_fingerabdruck="a" * 64,
        zweck="pipeline", ergebnis="abgelehnt",
    )
    nummern = [m.nummer for m in migrationen.dateien()]

    migrationen.zurueckrollen(cfg.db_pfad, bis=nummern[-2])

    with db.conn() as c:
        tabellen = {zeile["name"] for zeile in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "holdout_zugriffe" not in tabellen
