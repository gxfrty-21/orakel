from __future__ import annotations

import logging
import threading
import time
from typing import Any

import numpy as np
import pandas as pd
import pytest

from orakel import evidenz_takt
from orakel import paper_nachweis as pn
from orakel import schattenbuch as sb
from orakel.betrieb import Betrieb, _kompakte_details
from orakel.datenakte import erstelle_datenakte
from orakel.evidenz import fingerabdruck_aus_df, strategie_version
from orakel.kern.db import Facts
from orakel.kern.strategies import Strategie

SYMBOL = "TEST"
RAHMEN = "M15"


@pytest.fixture(autouse=True)
def _hintergrund_aufraeumen():
    yield
    lauf = evidenz_takt._LAEUFT
    evidenz_takt._LAEUFT = None
    if lauf is not None:
        lauf.faden.join(10)


def _fake(gerufen: list[str], name: str, wert: Any):
    def funktion(*_args, **_kwargs):
        gerufen.append(name)
        return wert

    return funktion


def _fakes(
    monkeypatch,
    gerufen: list[str],
    *,
    kandidaten: list[dict[str, Any]] | None = None,
    rest: int = 0,
    nachweise: list[dict[str, Any]] | None = None,
    familien: int = 0,
) -> None:
    """Ersetzt alle drei Auswertungsteile und protokolliert ihre Reihenfolge."""
    zeilen = [] if kandidaten is None else kandidaten
    trades = sum(int(k.get("trades") or 0) for k in zeilen)
    monkeypatch.setattr(
        evidenz_takt, "bewerte_offene",
        _fake(gerufen, "schatten",
              sb.Schattenlauf(zeilen=zeilen, gesamt=len(zeilen), trades=trades,
                              rest=rest)))
    monkeypatch.setattr(
        evidenz_takt, "paper_bericht",
        _fake(gerufen, "paper",
              {"nachweise": [] if nachweise is None else nachweise}))
    monkeypatch.setattr(
        evidenz_takt, "familie_bericht",
        _fake(gerufen, "familie", {"zusammenfassung": {"familien": familien}}))


def _trading_inhalt(db: Facts) -> dict[str, list[tuple]]:
    with db.conn() as c:
        return {
            "validierungen": sorted(tuple(r) for r in c.execute(
                "SELECT * FROM validierungen")),
            "trades": sorted(tuple(r) for r in c.execute(
                "SELECT * FROM trades")),
            "entscheide": sorted(tuple(r) for r in c.execute(
                "SELECT * FROM entscheide")),
            "auswahl": sorted(tuple(r) for r in c.execute(
                "SELECT * FROM auswahl")),
        }


def _bis(df: pd.DataFrame, index: int) -> str:
    stamp = pd.Timestamp(df["ts"].iloc[index])
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    return stamp.strftime("%Y-%m-%d %H:%M:%S")


def _teststrategie() -> Strategie:
    def rechner(df: pd.DataFrame, _parameter: dict) -> pd.Series:
        ziel = np.zeros(len(df))
        ziel[::3] = 1.0
        return pd.Series(ziel)

    return Strategie("test", "Teststrategie", 0, rechner)


def _kandidat(
    db: Facts, kerzen: pd.DataFrame, *,
    parameter: dict | None = None, schluessel: str = "test|x=1",
) -> Strategie:
    """Legt eine echte Validierung und einen eingefrorenen Kandidaten an."""
    strategie = _teststrategie()
    parameter = {"x": 1} if parameter is None else parameter
    vorlauf = kerzen.iloc[:401].reset_index(drop=True)
    fingerabdruck = str(
        fingerabdruck_aus_df(vorlauf, SYMBOL, RAHMEN)["daten_fingerabdruck"])
    vid = db.validierung_speichern(
        SYMBOL, "test", schluessel, parameter, "abgelehnt", "Teststrategie",
        {"gruende": []}, lauf="L1", zeitrahmen=RAHMEN,
    )
    kid = sb.friere_ein(
        db, validierung_id=vid, symbol=SYMBOL, strategie="test",
        parameter=parameter, urteil="abgelehnt",
        pruefpass={"daten_fingerabdruck": fingerabdruck,
                   "daten_bis": _bis(kerzen, 400),
                   "strategie_version": strategie_version(strategie)},
        zeitrahmen=RAHMEN,
    )
    assert kid
    return strategie


def test_ohne_datenlauf_wird_nichts_ausgewertet(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    gerufen: list[str] = []
    _fakes(monkeypatch, gerufen)

    ergebnis = evidenz_takt.auswerten(db, cfg)

    assert ergebnis == {
        "ausgefuehrt": False,
        "datenlauf": None,
        "grund": "kein Datenlauf",
    }
    assert gerufen == []
    assert db.zustand(evidenz_takt.MARKER) is None


def test_neuer_datenlauf_wertet_alle_drei_teile_aus(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("letzter_lauf_id", "L1")
    gerufen: list[str] = []
    _fakes(
        monkeypatch, gerufen,
        kandidaten=[{"id": 1, "trades": 3}, {"id": 2, "trades": 0}],
        nachweise=[{"id": 1}],
        familien=2,
    )

    ergebnis = evidenz_takt.auswerten(db, cfg)

    assert gerufen == ["schatten", "paper", "familie"]
    assert ergebnis["ausgefuehrt"] is True
    assert ergebnis["datenlauf"] == "L1"
    assert ergebnis["vollstaendig"] is True
    assert ergebnis["schatten_kandidaten"] == 2
    assert ergebnis["schatten_offen"] == 0
    assert ergebnis["schatten_trades"] == 3
    assert ergebnis["paper_nachweise"] == 1
    assert ergebnis["familien"] == 2
    assert "grund" not in ergebnis
    assert db.zustand(evidenz_takt.MARKER) == "L1"
    assert db.zustand(evidenz_takt.LETZTE)

    # Derselbe Datenlauf wird nicht ein zweites Mal ausgewertet.
    gerufen.clear()
    zweite = evidenz_takt.auswerten(db, cfg)
    assert zweite == {
        "ausgefuehrt": False,
        "datenlauf": "L1",
        "grund": "kein neuer Datenlauf",
    }
    assert gerufen == []

    # Ein neuer Lauf löst genau eine weitere Auswertung aus.
    db.zustand_setzen("letzter_lauf_id", "L2")
    dritte = evidenz_takt.auswerten(db, cfg)
    assert dritte["ausgefuehrt"] is True
    assert db.zustand(evidenz_takt.MARKER) == "L2"
    assert gerufen == ["schatten", "paper", "familie"]


def test_fehler_werden_gesammelt_und_der_marker_bleibt_stehen(cfg, monkeypatch, caplog):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("letzter_lauf_id", "L1")
    gerufen: list[str] = []

    def kaputt(name: str):
        def funktion(*_args, **_kwargs):
            gerufen.append(name)
            raise RuntimeError(f"{name} kaputt")

        return funktion

    monkeypatch.setattr(
        evidenz_takt, "bewerte_offene", kaputt("Schattenbuch"))
    monkeypatch.setattr(
        evidenz_takt, "paper_bericht", kaputt("Paper-Nachweis"))
    monkeypatch.setattr(
        evidenz_takt, "familie_bericht", kaputt("Familienregister"))

    with caplog.at_level(logging.WARNING, logger="orakel.evidenz_takt"):
        with pytest.raises(RuntimeError) as fehler:
            evidenz_takt.auswerten(db, cfg)

    text = str(fehler.value)
    assert "Details im Serverlog" in text
    assert "Schattenbuch kaputt" in caplog.text
    assert "Paper-Nachweis kaputt" in caplog.text
    assert "Familienregister kaputt" in caplog.text
    assert gerufen == ["Schattenbuch", "Paper-Nachweis", "Familienregister"]
    assert db.zustand(evidenz_takt.MARKER) is None

    # Nach einem erfolgreichen Wiederholungslauf wird der Marker gesetzt.
    gerufen.clear()
    _fakes(monkeypatch, gerufen)
    ergebnis = evidenz_takt.auswerten(db, cfg)

    assert ergebnis["ausgefuehrt"] is True
    assert db.zustand(evidenz_takt.MARKER) == "L1"


def test_leere_evidenz_wird_ohne_fehler_ausgewertet(cfg):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("letzter_lauf_id", "L1")

    ergebnis = evidenz_takt.auswerten(db, cfg)

    assert ergebnis["ausgefuehrt"] is True
    assert ergebnis["vollstaendig"] is True
    assert ergebnis["schatten_kandidaten"] == 0
    assert ergebnis["schatten_trades"] == 0
    assert ergebnis["paper_nachweise"] == 0
    assert ergebnis["familien"] == 0
    assert db.zustand(evidenz_takt.MARKER) == "L1"


def test_auswertung_schreibt_keine_handelstabellen(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("letzter_lauf_id", "L1")
    gerufen: list[str] = []
    _fakes(monkeypatch, gerufen)

    vorher = _trading_inhalt(db)
    evidenz_takt.auswerten(db, cfg)

    assert _trading_inhalt(db) == vorher


def test_echter_kandidat_und_paper_nachweis_schreiben_nur_evidenz(
    cfg, kerzen, monkeypatch,
):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    strategie = _kandidat(db, kerzen)
    pn.registriere(
        db, schluessel="test|x=1", symbol=SYMBOL,
        mindest_effekt=0.01, sigma=0.02,
    )
    monkeypatch.setattr(
        sb, "strategien", lambda *_args, **_kwargs: {"test": strategie})
    db.zustand_setzen("letzter_lauf_id", "L1")

    vorher = _trading_inhalt(db)
    ergebnis = evidenz_takt.auswerten(db, cfg)

    assert ergebnis["ausgefuehrt"] is True
    assert ergebnis["vollstaendig"] is True
    assert ergebnis["schatten_kandidaten"] == 1
    assert ergebnis["paper_nachweise"] == 1
    kandidat = db.schatten_kandidaten()[0]
    assert kandidat["status"] != "offen"
    assert kandidat["ausgewertet_am"]
    assert db.zustand(evidenz_takt.MARKER) == "L1"
    assert _trading_inhalt(db) == vorher


def test_zwei_aufrufe_teilen_sich_die_kandidaten(cfg, kerzen, monkeypatch):
    """Ein Teil-Durchgang setzt den Marker nicht; der nächste prüft den Rest."""
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, RAHMEN, kerzen)
    erstelle_datenakte(db, cfg, SYMBOL, RAHMEN)
    strategie = _kandidat(db, kerzen)
    _kandidat(db, kerzen, parameter={"x": 2}, schluessel="test|x=2")
    monkeypatch.setattr(
        sb, "strategien", lambda *_args, **_kwargs: {"test": strategie})
    cfg._d["betrieb"]["evidenz_max_kandidaten"] = 1
    db.zustand_setzen("letzter_lauf_id", "L1")

    erst = evidenz_takt.auswerten(db, cfg)

    assert erst["ausgefuehrt"] is True
    assert erst["vollstaendig"] is False
    assert erst["schatten_offen"] == 1
    assert erst["schatten_kandidaten"] == 2
    assert "Budget" in erst["grund"]
    assert db.zustand(evidenz_takt.MARKER) is None

    zweit = evidenz_takt.auswerten(db, cfg)

    assert zweit["vollstaendig"] is True
    assert zweit["schatten_offen"] == 0
    assert zweit["schatten_trades"] == 50
    assert db.zustand(evidenz_takt.MARKER) == "L1"
    assert db.zustand(evidenz_takt.LETZTE)


def test_langer_backtest_kehrt_in_den_takt_zurueck(cfg, monkeypatch):
    """Ein laufender Backtest blockiert den Takt nur bis zum Wartezeitlimit."""
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("letzter_lauf_id", "L1")
    cfg._d["betrieb"]["evidenz_warte_sekunden"] = 0.05
    frei = threading.Event()

    def langsam(*_args, **_kwargs):
        frei.wait(10)
        return sb.Schattenlauf(zeilen=[], gesamt=0, trades=0, rest=0)

    monkeypatch.setattr(evidenz_takt, "bewerte_offene", langsam)
    monkeypatch.setattr(
        evidenz_takt, "paper_bericht", lambda _db: {"nachweise": []})
    monkeypatch.setattr(
        evidenz_takt, "familie_bericht",
        lambda _db: {"zusammenfassung": {"familien": 0}})

    erst = evidenz_takt.auswerten(db, cfg)

    assert erst["ausgefuehrt"] is False
    assert erst["hintergrund"] is True
    assert db.zustand(evidenz_takt.MARKER) is None

    # Der Lauf beendet sich im Hintergrund; das Ergebnis kommt beim nächsten Mal.
    frei.set()
    lauf = evidenz_takt._LAEUFT
    assert lauf is not None
    lauf.faden.join(10)

    zweit = evidenz_takt.auswerten(db, cfg)

    assert zweit["ausgefuehrt"] is True
    assert zweit["vollstaendig"] is True
    assert db.zustand(evidenz_takt.MARKER) == "L1"


def test_betrieb_plant_evidenz_vor_den_schwerjobs(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    jobs = Betrieb(cfg, db)._job_liste(None)
    namen = [job.name for job in jobs]

    assert namen.index("paper") < namen.index("evidenz")
    assert namen.index("evidenz") < namen.index("sicherung")
    assert namen.index("evidenz") < namen.index("spider")
    evidenz = jobs[namen.index("evidenz")]
    assert evidenz.titel == "Evidenz auswerten"
    assert evidenz.intervall_sekunden == 60
    assert evidenz.ressourcen_intensiv is True

    db.zustand_setzen("letzter_lauf_id", "L1")
    gerufen: list[str] = []
    _fakes(monkeypatch, gerufen, kandidaten=[{"id": 1, "trades": 3}])

    ergebnis = evidenz.funktion()

    assert ergebnis["ausgefuehrt"] is True
    assert gerufen == ["schatten", "paper", "familie"]
    details = _kompakte_details(ergebnis)
    assert details["vollstaendig"] is True
    assert details["schatten_offen"] == 0
    assert details["schatten_trades"] == 3


def test_budget_haelt_den_marker_offen_bis_zum_vollstaendigen_lauf(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    cfg._d["betrieb"]["evidenz_max_sekunden"] = 7
    cfg._d["betrieb"]["evidenz_max_kandidaten"] = 3
    db.zustand_setzen("letzter_lauf_id", "L1")
    aufrufe: list[dict[str, Any]] = []

    def lauf(*_args, **kwargs):
        aufrufe.append(kwargs)
        rest = 2 if len(aufrufe) == 1 else 0
        return sb.Schattenlauf(
            zeilen=[{"id": 1, "trades": 1}], gesamt=5, trades=9, rest=rest)

    monkeypatch.setattr(evidenz_takt, "bewerte_offene", lauf)
    monkeypatch.setattr(
        evidenz_takt, "paper_bericht", lambda _db: {"nachweise": []})
    monkeypatch.setattr(
        evidenz_takt, "familie_bericht",
        lambda _db: {"zusammenfassung": {"familien": 0}})

    erst = evidenz_takt.auswerten(db, cfg)

    assert erst["vollstaendig"] is False
    assert erst["schatten_offen"] == 2
    assert erst["schatten_kandidaten"] == 5
    assert erst["schatten_trades"] == 9
    assert "Budget" in erst["grund"]
    assert db.zustand(evidenz_takt.MARKER) is None
    assert aufrufe[0]["frist_sekunden"] == 7.0
    assert aufrufe[0]["max_kandidaten"] == 3

    # Der nächste Takt setzt fort; erst der vollständige Durchgang setzt den Marker.
    zweit = evidenz_takt.auswerten(db, cfg)

    assert zweit["vollstaendig"] is True
    assert "grund" not in zweit
    assert db.zustand(evidenz_takt.MARKER) == "L1"
    assert len(aufrufe) == 2


def test_hintergrundlauf_hat_eine_harte_obergrenze(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("letzter_lauf_id", "L1")
    cfg._d["betrieb"]["evidenz_warte_sekunden"] = 0.01
    frei = threading.Event()

    def langsam(*_args, **_kwargs):
        frei.wait(5)
        return sb.Schattenlauf(zeilen=[], gesamt=0, trades=0, rest=0)

    monkeypatch.setattr(evidenz_takt, "bewerte_offene", langsam)
    monkeypatch.setattr(
        evidenz_takt, "paper_bericht", lambda _db: {"nachweise": []})
    monkeypatch.setattr(
        evidenz_takt, "familie_bericht",
        lambda _db: {"zusammenfassung": {"familien": 0}})
    monkeypatch.setattr(evidenz_takt, "MAX_LAUF_SEKUNDEN", 0.01)

    erst = evidenz_takt.auswerten(db, cfg)
    assert erst["hintergrund"] is True
    time.sleep(0.03)

    with pytest.raises(RuntimeError) as fehler:
        evidenz_takt.auswerten(db, cfg)
    assert "Details im Serverlog" in str(fehler.value)
    frei.set()
    lauf = evidenz_takt._LAEUFT
    assert lauf is not None
    lauf.faden.join(10)


def test_standardbudget_und_ungueltige_werte(cfg):
    assert evidenz_takt._budget(cfg) == (
        evidenz_takt.MAX_SEKUNDEN, evidenz_takt.MAX_KANDIDATEN)
    assert evidenz_takt._wartezeit(cfg) == 30

    cfg._d["betrieb"].update(
        evidenz_max_sekunden="kaputt", evidenz_max_kandidaten=0)

    assert evidenz_takt._budget(cfg) == (evidenz_takt.MAX_SEKUNDEN, 1)
