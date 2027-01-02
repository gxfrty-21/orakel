"""Holdout-Protokoll: Abnahmekriterien H1-H6 aus docs/EVIDENZ-SCHEMA.md."""
from __future__ import annotations

import copy
import sqlite3

import pytest

from orakel.config import RisikoGrenzen
from orakel.datenakte import erstelle_datenakte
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


def test_oeffnung_steht_schon_vor_der_rechnung_in_der_datenbank(cfg, kerzen, monkeypatch):
    """H1: die Zeile entsteht beim Öffnen, nicht erst nach der Prüfung."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    def platze(*_args, **_kwargs):
        vorlaeufig = _zeilen(db)
        assert len(vorlaeufig) == 1
        assert vorlaeufig[0]["ergebnis"] == "fehler"
        assert vorlaeufig[0]["grund"] == "noch nicht abgeschlossen"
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

    class Kaputt:
        def oeffnen(self, _eintrag):
            raise sqlite3.OperationalError("kein Schreibzugriff")

        def abschliessen(self, _zugriff_id, _ergebnis, _grund):
            return False

    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=Kaputt())

    assert u.urteil == "abgelehnt"
    assert u.holdout_bestanden is False
    assert any("Protokoll" in grund for grund in u.gruende)
    assert _zeilen(db) == []


def test_protokoll_ohne_zeilen_id_ist_fail_closed(cfg, kerzen):
    """H1/H3: ein Recorder ohne Zeilen-ID belegt keine Öffnung."""
    db, strategie, grenzen, _pass, _protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    class OhneId:
        def oeffnen(self, _eintrag):
            return None

        def abschliessen(self, _zugriff_id, _ergebnis, _grund):
            return True

    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=OhneId())

    assert u.urteil == "abgelehnt"
    assert _zeilen(db) == []


def test_bool_ist_keine_zeilen_id(cfg, kerzen):
    """H1/H3: True ist keine Zeilen-ID und darf kein Urteil tragen."""
    db, strategie, grenzen, _pass, _protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    class BoolId:
        def oeffnen(self, _eintrag):
            return True

        def abschliessen(self, _zugriff_id, _ergebnis, _grund):
            return True

    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=BoolId())

    assert u.urteil == "abgelehnt"
    assert _zeilen(db) == []


def test_ohne_datenfingerabdruck_ist_fail_closed(cfg, kerzen):
    """H2: ohne Datenbasis entsteht keine ungebundene Zeile."""
    db = Facts(cfg.db_pfad)
    strategie = strategien(cfg)["ema_cross"]
    grenzen = RisikoGrenzen.aus_config(cfg)
    protokoll = HoldoutProtokoll(db, "L1", "pipeline", {})
    u = _urteil(strategie)

    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)

    assert u.urteil == "abgelehnt"
    assert _zeilen(db) == []


def test_fehlendes_abschliessen_ist_fail_closed(cfg, kerzen, monkeypatch):
    """H3: bleibt die Zeile vorläufig, gilt der Holdout nicht als belegt."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    def kaputt(*_args):
        raise sqlite3.OperationalError("Update verweigert")

    monkeypatch.setattr(protokoll, "abschliessen", kaputt)
    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)

    assert u.urteil == "abgelehnt"
    assert _zeilen(db)[0]["ergebnis"] == "fehler"


def test_nicht_bestaetigtes_abschliessen_ist_fail_closed(cfg, kerzen, monkeypatch):
    """H3: ein Update ohne Treffer zählt nicht als protokolliert."""
    db, strategie, grenzen, _pass, protokoll = _lage(cfg, kerzen)
    u = _urteil(strategie)

    monkeypatch.setattr(protokoll, "abschliessen", lambda *_args: False)
    with pytest.raises(HoldoutProtokollFehler):
        pruefe_holdout(u, kerzen, strategie, cfg, grenzen, protokoll=protokoll)

    assert u.urteil == "abgelehnt"
    assert _zeilen(db)[0]["ergebnis"] == "fehler"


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
    # Eine Öffnung auf anderer Datenbasis darf nicht mitgezählt werden.
    db.holdout_zugriff_speichern(
        lauf="P-2", symbol="TEST", strategie="ema_cross",
        parameter_hash=parameter_hash(PARAMETER), daten_fingerabdruck="b" * 64,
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
    assert f"| TEST | ema_cross | `{fingerabdruck[:12]}` | 1 | 1 |" in markdown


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
        assert c.execute("SELECT COUNT(*) FROM auswahl").fetchone()[0] == 0


def test_migration_0016_entfernt_die_tabelle_bei_downgrade(cfg):
    from orakel.kern import migrationen

    db = Facts(cfg.db_pfad)
    db.holdout_zugriff_speichern(
        lauf="L1", symbol="TEST", strategie="ema_cross",
        parameter_hash=parameter_hash(PARAMETER), daten_fingerabdruck="a" * 64,
        zweck="pipeline", ergebnis="abgelehnt",
    )
    nummern = [m.nummer for m in migrationen.dateien()]
    assert 16 in nummern

    ergebnis = migrationen.zurueckrollen(cfg.db_pfad, bis=nummern[nummern.index(16) - 1])
    assert 16 in ergebnis["zurueckgerollt"]

    with db.conn() as c:
        tabellen = {zeile["name"] for zeile in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "holdout_zugriffe" not in tabellen


def _pipeline_lauf(cfg, kerzen, monkeypatch, tmp_path, mt5_ohne):
    """Startet die Pipeline mit echtem Recorder.

    Backtest und Holdout-Rechnung (``_pruefe_holdout``) sind ersetzt;
    Recorder und Verknüpfung mit der Validierung laufen echt.
    """
    from orakel import pipeline
    import orakel.kern.judge as judge

    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    erstelle_datenakte(db, cfg, "TEST", "M15")
    gewaehlte = strategien(cfg)["ema_cross"]

    class Urteil:
        urteil = "bestanden"
        symbol = "TEST"
        strategie = gewaehlte.name
        beschreibung = gewaehlte.beschreibung
        schluessel = "ema_cross|fast=10|slow=50"
        parameter = dict(PARAMETER)
        trades: list = []
        gruende: list = []
        out_of_sample = {"profit_factor": 1.5, "netto": 1.0}
        holdout: dict = {}
        holdout_zugriff_id = None
        gesamt: dict = {}
        walk_forward_bestanden = 1.0

        def als_dict(self):
            return {"symbol": self.symbol, "strategie": self.strategie,
                    "beschreibung": self.beschreibung, "zeitrahmen": "M15",
                    "schluessel": self.schluessel, "parameter": self.parameter,
                    "holdout": self.holdout,
                    "out_of_sample": self.out_of_sample,
                    "gruende": self.gruende, "trades": []}

    monkeypatch.setattr(pipeline, "load_config", lambda pfad="config.toml": cfg)
    monkeypatch.setattr(pipeline, "sicherstellen_daten",
                        lambda *a, **k: (["TEST"], "synthetisch"))
    monkeypatch.setattr(pipeline, "strategien",
                        lambda *a, **k: {gewaehlte.name: gewaehlte})
    monkeypatch.setattr(pipeline, "beurteile_walk_forward", lambda *a, **k: Urteil())
    monkeypatch.setattr(judge, "_pruefe_holdout",
                        lambda u, *a, **k: setattr(u, "holdout_bestanden", True))

    pipeline.lauf(bericht_pfad=str(tmp_path / "dashboard.json"),
                  mit_agenten=False, mit_konferenz=False, mit_spider=False,
                  mt5_leser=mt5_ohne)
    return db


def test_pipeline_verknuepft_die_oeffnung_mit_der_validierung(
    cfg, kerzen, monkeypatch, tmp_path, mt5_ohne,
):
    """H2: der echte Recorder schreibt, die Pipeline verknüpft mit der Validierung."""
    db = _pipeline_lauf(cfg, kerzen, monkeypatch, tmp_path, mt5_ohne)

    validierung = db.validierung(1)
    with db.conn() as c:
        zeilen = list(c.execute("SELECT * FROM holdout_zugriffe"))
    assert validierung is not None
    assert len(zeilen) == 1
    assert zeilen[0]["zweck"] == "pipeline"
    assert zeilen[0]["ergebnis"] == "bestanden"
    assert zeilen[0]["daten_fingerabdruck"]
    assert zeilen[0]["validierung_id"] == validierung["id"]


def test_pipeline_meldet_gescheiterte_verknuepfung(
    cfg, kerzen, monkeypatch, tmp_path, mt5_ohne,
):
    """H2: scheitert das Verknüpfen, bleibt die Zeile NULL und der Lauf meldet es."""
    from orakel import pipeline

    def kaputt(self, *_args):
        raise sqlite3.OperationalError("Verknüpfen verweigert")

    monkeypatch.setattr(pipeline.HoldoutProtokoll, "verknuepfe", kaputt)
    db = _pipeline_lauf(cfg, kerzen, monkeypatch, tmp_path, mt5_ohne)

    with db.conn() as c:
        zeile = c.execute(
            "SELECT validierung_id FROM holdout_zugriffe").fetchone()
    assert zeile is not None
    assert zeile["validierung_id"] is None
    assert any("Holdout-Protokoll" in eintrag["text"] for eintrag in db.ereignisse())


def test_bericht_meldet_protokollfehler_und_endet_mit_zwei(
    cfg, kerzen, tmp_path, monkeypatch,
):
    """H3 im Berichtspfad: Fehler wird protokolliert, kein Bericht, Exit 2."""
    import argparse

    from orakel import __main__ as cli
    import orakel.strategiebericht as strategiebericht

    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    erstelle_datenakte(db, cfg, "TEST", "M15")
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    def kaputt(*_args, **_kwargs):
        raise HoldoutProtokollFehler("kein Schreibzugriff")

    monkeypatch.setattr(strategiebericht, "erstelle_bericht", kaputt)
    args = argparse.Namespace(config="unbenutzt", db=None, quelle="Test",
                              symbol=None, ausgabe=str(tmp_path / "out"))

    assert cli.cmd_strategie_bericht(args) == 2
    assert any("kein Schreibzugriff" in zeile["text"] for zeile in db.ereignisse())
