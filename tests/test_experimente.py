"""Experiment- und Evidenzregister: Gates, Budget und Evidenz je Kandidat."""
from __future__ import annotations

import copy
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from orakel import __main__ as cli
from orakel import experimente as ex
from orakel.config import Config
from orakel.holdout import parameter_hash
from orakel.kern import migrationen
from orakel.kern.db import Facts

PARAMETER = {"fast": 10, "slow": 50}
ANDERES_PARAMETER = {"fast": 20, "slow": 100}
SYMBOL = "TEST"
STRATEGIE = "ema_cross"


@pytest.fixture
def db(cfg: Config) -> Facts:
    return Facts(cfg.db_pfad)


def _zeit(versatz_stunden: int = 0) -> str:
    zeit = datetime.now(timezone.utc) + timedelta(hours=versatz_stunden)
    return zeit.replace(microsecond=0).isoformat()


def _registriere(db: Facts, cfg: Config, *, parameter=PARAMETER,
                 symbol: str = SYMBOL, strategie: str = STRATEGIE,
                 budget: int = 2, **kwargs: Any) -> dict[str, Any]:
    return ex.registriere(
        db, cfg, symbol=symbol, strategie=strategie, parameter=parameter,
        holdout_budget=budget, **kwargs,
    )


def _holdout(db: Facts, *, zeit: str | None = None,
             parameter: Any = PARAMETER, symbol: str = SYMBOL,
             strategie: str = STRATEGIE, zweck: str = "pipeline",
             ergebnis: str = "bestanden") -> int:
    return db.holdout_zugriff_speichern(
        lauf="L1", symbol=symbol, strategie=strategie,
        parameter_hash=parameter_hash(parameter), daten_fingerabdruck="fp",
        zweck=zweck, ergebnis=ergebnis, zeit=zeit,
    )


def _schatten(db: Facts, *, eingefroren_am: str | None = None,
              parameter: Any = PARAMETER, symbol: str = SYMBOL,
              strategie: str = STRATEGIE, status: str = "weiter",
              zeitrahmen: str = "M15") -> int:
    return db.schatten_kandidat_anlegen(
        validierung_id=None, eingefroren_am=eingefroren_am or _zeit(1),
        symbol=symbol, strategie=strategie, zeitrahmen=zeitrahmen,
        parameter=json.dumps(parameter, sort_keys=True),
        parameter_hash=parameter_hash(parameter), strategie_version="v1",
        daten_fingerabdruck="fp", daten_bis=_zeit(1), urteil="bestanden",
        regeln="{}", status=status, herkunft="bericht",
    )


def _paper(db: Facts, *, registriert_am: str | None = None,
           schluessel: str = "ema_cross|fast=10,slow=50",
           symbol: str = SYMBOL, strategie: str = STRATEGIE) -> int:
    return db.paper_nachweis_anlegen(
        registriert_am=registriert_am or _zeit(1), strategie=strategie,
        schluessel=schluessel, symbol=symbol, hypothese="H1",
        alpha=0.05, beta=0.2, mindest_effekt=0.002, min_trades=25,
        min_monate=6, sigma=0.01, grenzen={"a": 2.7726, "b": -1.5581},
    )


def _codes(eintrag: dict[str, Any]) -> set[str]:
    return {g["code"] for g in eintrag["pruefung"]["gruende"]}


def _anzahlen(db: Facts) -> dict[str, int]:
    tabellen = (
        "validierungen", "trades", "entscheide", "auswahl",
        "holdout_zugriffe", "schatten_kandidaten", "paper_nachweis",
        "ereignisse",
    )
    abfragen = {
        "validierungen": "SELECT COUNT(*) FROM validierungen",
        "trades": "SELECT COUNT(*) FROM trades",
        "entscheide": "SELECT COUNT(*) FROM entscheide",
        "auswahl": "SELECT COUNT(*) FROM auswahl",
        "holdout_zugriffe": "SELECT COUNT(*) FROM holdout_zugriffe",
        "schatten_kandidaten": "SELECT COUNT(*) FROM schatten_kandidaten",
        "paper_nachweis": "SELECT COUNT(*) FROM paper_nachweis",
        "ereignisse": "SELECT COUNT(*) FROM ereignisse",
    }
    assert set(abfragen) == set(tabellen)
    with db.conn() as c:
        return {
            tabelle: int(c.execute(abfragen[tabelle]).fetchone()[0])
            for tabelle in tabellen
        }


def test_registrierung_friert_gates_budget_und_kandidat_ein(cfg: Config, db: Facts) -> None:
    order_vorher = cfg["paper"]["order_freigabe"]
    validierung_vorher = copy.deepcopy(cfg["validierung"])

    eintrag = _registriere(
        db, cfg, parameter={"slow": 50, "fast": 10}, budget=2,
        titel="Trend", hypothese="H1 laeuft",
    )

    assert eintrag["symbol"] == "TEST"
    assert eintrag["strategie"] == "ema_cross"
    assert eintrag["parameter"] == {"fast": 10, "slow": 50}
    assert eintrag["parameter_hash"] == parameter_hash(PARAMETER)
    assert eintrag["paper_schluessel"] == "ema_cross|fast=10,slow=50"
    assert eintrag["zeitrahmen"] == "M15"
    assert eintrag["titel"] == "Trend"
    assert eintrag["hypothese"] == "H1 laeuft"
    assert eintrag["gates"] == ex.gates_aus_config(cfg)
    assert eintrag["gates"]["schema"] == ex.GATES_SCHEMA
    assert set(ex.GATE_SCHLUESSEL) <= set(eintrag["gates"])
    assert eintrag["gates_hash"] == ex.gates_hash(eintrag["gates"])
    assert eintrag["holdout_budget"] == 2
    assert eintrag["status"] == "gueltig"
    assert eintrag["pruefung"] == {
        "gates_unveraendert": True,
        "gates_hash_gueltig": True,
        "holdout_budget_ok": True,
        "vorab_ok": True,
        "gueltig": True,
        "gruende": [],
    }
    assert eintrag["holdout"]["oeffnungen"] == 0
    assert eintrag["holdout"]["rest"] == 2
    assert eintrag["schattenbuch"]["kandidaten"] == 0
    assert eintrag["paper_nachweis"]["nachweise"] == 0

    alle = db.experimente()
    assert len(alle) == 1
    gespeichert = alle[0]
    assert gespeichert["symbol"] == "TEST"
    assert gespeichert["strategie"] == "ema_cross"
    assert gespeichert["parameter_hash"] == parameter_hash(PARAMETER)
    assert gespeichert["holdout_budget"] == 2
    assert json.loads(gespeichert["gates"]) == ex.gates_aus_config(cfg)
    assert db.experiment(int(eintrag["id"])) == gespeichert
    assert cfg["paper"]["order_freigabe"] == order_vorher is False
    assert cfg["validierung"] == validierung_vorher


def test_doppelte_registrierung_und_ungueltige_eingaben(cfg: Config, db: Facts) -> None:
    _registriere(db, cfg)

    with pytest.raises(ValueError, match="bereits ein Experiment"):
        _registriere(db, cfg)
    with pytest.raises(ValueError, match="bereits ein Experiment"):
        _registriere(db, cfg, parameter={"slow": 50, "fast": 10})
    # Ein anderer Parameter ist ein anderer Kandidat.
    anderer = _registriere(db, cfg, parameter=ANDERES_PARAMETER, budget=0)
    assert anderer["id"] != 1
    assert anderer["holdout_budget"] == 0

    with pytest.raises(ValueError, match="symbol fehlt"):
        _registriere(db, cfg, symbol="", parameter={"fast": 1})
    with pytest.raises(ValueError, match="strategie fehlt"):
        _registriere(db, cfg, strategie="", parameter={"fast": 1})
    with pytest.raises(ValueError, match="ohne Paper-Schlüssel"):
        _registriere(db, cfg, strategie="ema_cross|fast=1", parameter={"fast": 1})
    with pytest.raises(ValueError, match="Parameter fehlen"):
        _registriere(db, cfg, parameter={})
    with pytest.raises(ValueError, match="JSON-Objekt"):
        _registriere(db, cfg, parameter=["fast", 1])
    with pytest.raises(ValueError, match="einfacher Wert"):
        _registriere(db, cfg, parameter={"fast": [1]})
    with pytest.raises(ValueError, match="endlich"):
        _registriere(db, cfg, parameter={"fast": float("nan")})
    with pytest.raises(ValueError, match="Unbekannter Zeitrahmen"):
        _registriere(db, cfg, zeitrahmen="H4")
    with pytest.raises(ValueError, match="holdout_budget"):
        _registriere(db, cfg, budget=-1)
    with pytest.raises(ValueError, match="holdout_budget"):
        _registriere(db, cfg, budget=True)
    with pytest.raises(ValueError, match="holdout_budget"):
        _registriere(db, cfg, budget=1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="holdout_budget"):
        _registriere(db, cfg, budget="1")  # type: ignore[arg-type]

    fehlend = {"validierung": {"train_anteil": 0.7}}
    with pytest.raises(ValueError, match="unvollständig"):
        ex.registriere(
            db, fehlend, symbol=SYMBOL, strategie=STRATEGIE,
            parameter={"fast": 2}, holdout_budget=1,
        )
    assert len(db.experimente()) == 2


def test_gates_funktion_und_fehler(cfg: Config) -> None:
    gates = ex.gates_aus_config(cfg)
    assert gates["schema"] == ex.GATES_SCHEMA
    assert ex.gates_hash(gates) == ex.gates_hash(dict(reversed(list(gates.items()))))

    with pytest.raises(ValueError, match="keinen Abschnitt"):
        ex.gates_aus_config({})
    with pytest.raises(ValueError, match="unvollständig"):
        ex.gates_aus_config({"validierung": {"train_anteil": 0.7}})
    with pytest.raises(ValueError, match="Zahl"):
        ex.gates_aus_config({"validierung": {
            **cfg["validierung"], "min_sharpe": "0.3",
        }})
    with pytest.raises(ValueError, match="endlich"):
        ex.gates_aus_config({"validierung": {
            **cfg["validierung"], "min_sharpe": float("inf"),
        }})
    erweitert = ex.gates_aus_config({"validierung": {
        **cfg["validierung"], "neues_gate": 0.25,
    }})
    assert erweitert["neues_gate"] == 0.25
    with pytest.raises(ValueError, match="Zahl"):
        ex.gates_aus_config({"validierung": {
            **cfg["validierung"], "neues_gate": "offen",
        }})
    fest = ex.gates_aus_config({"validierung": {
        **cfg["validierung"], "holdout_grenze": "2023-12-31",
    }})
    assert fest["holdout_grenze"] == "2023-12-31"
    with pytest.raises(ValueError, match="holdout_grenze"):
        ex.gates_aus_config({"validierung": {
            **cfg["validierung"], "holdout_grenze": "31.12.2023",
        }})


def test_papier_schluessel_und_parameter_parser() -> None:
    assert ex.paper_schluessel("ema_cross", {"slow": 50, "fast": 10}) == (
        "ema_cross|fast=10,slow=50"
    )
    assert ex.paper_schluessel("ema_cross", {"fast": 10, "slow": 50, "x": 0.5}) == (
        "ema_cross|fast=10,slow=50,x=0.5"
    )
    assert ex.parameter_aus_paper_schluessel(
        "ema_cross|fast=10,slow=50", "ema_cross",
    ) == {"fast": 10, "slow": 50}
    assert ex.parameter_aus_paper_schluessel(
        "trend_regime|ema_fast=10|ema_slow=50", "trend_regime",
    ) == {"ema_fast": 10, "ema_slow": 50}
    assert ex.parameter_aus_paper_schluessel(
        "ema_cross|fast=10,label=abc,flag=True", "ema_cross",
    ) == {"fast": 10, "label": "abc", "flag": True}
    assert parameter_hash(
        ex.parameter_aus_paper_schluessel(
            "trend_regime|ema_fast=10|ema_slow=50", "trend_regime",
        )
    ) == parameter_hash({"ema_fast": 10, "ema_slow": 50})
    assert ex.parameter_aus_paper_schluessel("ema_cross", "ema_cross") is None
    assert ex.parameter_aus_paper_schluessel(
        "ema_cross|fast=10,slow=50", "andere",
    ) is None
    assert ex.parameter_aus_paper_schluessel(
        "ema_cross|fast=10|fast=20", "ema_cross",
    ) is None
    assert ex.parameter_aus_paper_schluessel(
        "ema_cross|fast=10,", "ema_cross",
    ) is None
    assert ex.parameter_aus_paper_schluessel(
        "ema_cross|fast", "ema_cross",
    ) is None

    parameter, text = ex.normalisiere_parameter({"slow": 50, "fast": 10})
    assert list(parameter) == ["fast", "slow"]
    assert text == '{"fast":10,"slow":50}'
    with pytest.raises(ValueError, match="Parameterschlüssel"):
        ex.normalisiere_parameter({"": 1})
    with pytest.raises(ValueError, match="Rand"):
        ex.normalisiere_parameter({" fast": 1})
    with pytest.raises(ValueError, match="einfacher Wert"):
        ex.normalisiere_parameter({"fast": {"a": 1}})


def test_registerzeile_ist_unveraenderlich(cfg: Config, db: Facts) -> None:
    eintrag = _registriere(db, cfg)

    with pytest.raises(sqlite3.IntegrityError, match="unveraenderlich"):
        with db.conn() as c:
            c.execute("UPDATE experimente SET holdout_budget=99 WHERE id=?",
                      (eintrag["id"],))
    with pytest.raises(sqlite3.IntegrityError, match="Loeschen"):
        with db.conn() as c:
            c.execute("DELETE FROM experimente WHERE id=?", (eintrag["id"],))

    gespeichert = db.experiment(int(eintrag["id"]))
    assert gespeichert is not None
    assert gespeichert["holdout_budget"] == 2

    werte = (
        gespeichert["angelegt_am"], gespeichert["symbol"],
        gespeichert["strategie"], gespeichert["parameter"],
        gespeichert["parameter_hash"], gespeichert["paper_schluessel"],
        gespeichert["zeitrahmen"], gespeichert["titel"],
        gespeichert["hypothese"], gespeichert["gates"],
        gespeichert["gates_hash"], 99,
    )
    sql = (
        "REPLACE INTO experimente(angelegt_am,symbol,strategie,parameter,"
        "parameter_hash,paper_schluessel,zeitrahmen,titel,hypothese,gates,"
        "gates_hash,holdout_budget) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)"
    )
    with pytest.raises(sqlite3.IntegrityError, match="bereits registriert"):
        with db.conn() as c:
            c.execute(sql, werte)
    # Auch eine fremde Zeile mit derselben ID darf die bestehende nicht ersetzen.
    fremd = list(werte)
    fremd[1] = "ANDERES"
    sql_id = (
        "REPLACE INTO experimente(id,angelegt_am,symbol,strategie,parameter,"
        "parameter_hash,paper_schluessel,zeitrahmen,titel,hypothese,gates,"
        "gates_hash,holdout_budget) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)"
    )
    with pytest.raises(sqlite3.IntegrityError, match="bereits registriert"):
        with db.conn() as c:
            c.execute(sql_id, (int(eintrag["id"]), *fremd))

    gespeichert = db.experiment(int(eintrag["id"]))
    assert gespeichert is not None
    assert gespeichert["holdout_budget"] == 2
    assert ex.bericht(db, cfg)["experimente"][0]["status"] == "gueltig"


def test_unbekannter_gate_schluessel_wird_eingefroren_und_erkannt(
    cfg: Config, db: Facts,
) -> None:
    extra = {"validierung": {**cfg["validierung"], "neues_gate": 0.5}}
    eintrag = _registriere(db, extra)
    assert eintrag["gates"]["neues_gate"] == 0.5
    assert eintrag["status"] == "gueltig"

    geaendert = {"validierung": {**cfg["validierung"], "neues_gate": 2.0}}
    zeile = ex.bericht(db, geaendert)["experimente"][0]
    assert zeile["status"] == "gesperrt"
    assert _codes(zeile) == {"gates_geaendert"}
    assert zeile["pruefung"]["gates_hash_gueltig"] is True

    unbekannt = {"validierung": {**cfg["validierung"], "extra": 1.0}}
    weiter = _registriere(db, unbekannt, parameter={"fast": 11})
    assert weiter["gates"]["extra"] == 1.0
    assert weiter["status"] == "gueltig"


def test_zeitrahmen_ist_beschreibend_nicht_identitaet(
    cfg: Config, db: Facts,
) -> None:
    eintrag = _registriere(db, cfg, zeitrahmen="M15")
    _schatten(db, eingefroren_am=_zeit(1), zeitrahmen="H1")

    with pytest.raises(ValueError, match="bereits ein Experiment"):
        _registriere(db, cfg, zeitrahmen="H1")
    zeile = ex.bericht(db, cfg)["experimente"][0]
    assert zeile["zeitrahmen"] == "M15"
    assert zeile["schattenbuch"]["kandidaten"] == 1
    assert zeile["schattenbuch"]["eintraege"][0]["zeitrahmen"] == "H1"
    assert eintrag["id"] == zeile["id"]


def test_db_anlegen_prueft_pflichtfelder(cfg: Config, db: Facts) -> None:
    basis = {
        "angelegt_am": _zeit(0), "symbol": "TEST", "strategie": "ema_cross",
        "parameter": '{"fast":10}', "parameter_hash": parameter_hash({"fast": 10}),
        "paper_schluessel": "ema_cross|fast=10", "zeitrahmen": "M15",
        "titel": "", "hypothese": "", "gates": '{"schema":"x"}',
        "gates_hash": "hash", "holdout_budget": 1,
    }
    for feld, wert, muster in (
        ("symbol", "", "symbol fehlt"),
        ("strategie", "", "strategie fehlt"),
        ("angelegt_am", "", "angelegt_am fehlt"),
        ("parameter", "kein json", "Parameter müssen"),
        ("parameter", "{}", "Parameter fehlen"),
        ("parameter_hash", "", "parameter_hash fehlt"),
        ("paper_schluessel", "andere|fast=10", "paper_schluessel"),
        ("zeitrahmen", "", "zeitrahmen fehlt"),
        ("gates", "kein json", "Gates müssen"),
        ("gates_hash", "", "gates_hash fehlt"),
        ("holdout_budget", -1, "mindestens 0"),
        ("holdout_budget", True, "ganze Zahl"),
        ("holdout_budget", 1.5, "ganze Zahl"),
    ):
        with pytest.raises(ValueError, match=muster):
            db.experiment_anlegen(**{**basis, feld: wert})
    assert db.experimente() == []


def test_geaenderte_config_gates_werden_erkannt(cfg: Config, db: Facts) -> None:
    eintrag = _registriere(db, cfg)
    geaendert = Config(
        {**copy.deepcopy(cfg._d), "validierung": {
            **cfg["validierung"], "min_profit_factor": 2.0,
        }},
        cfg.pfad,
    )

    bericht = ex.bericht(db, geaendert)

    assert bericht["schema"] == ex.SCHEMA
    zeile = bericht["experimente"][0]
    assert zeile["status"] == "gesperrt"
    assert zeile["pruefung"]["gates_unveraendert"] is False
    assert zeile["pruefung"]["gates_hash_gueltig"] is True
    assert _codes(zeile) == {"gates_geaendert"}
    assert zeile["gates"] == eintrag["gates"]
    assert bericht["gates_aktuell"] != eintrag["gates_hash"]
    assert bericht["zusammenfassung"]["gueltig"] == 0
    assert bericht["zusammenfassung"]["gesperrt"] == 1


def test_feste_holdout_grenze_ist_teil_der_gates(cfg: Config, db: Facts) -> None:
    fest = cfg.mit_holdout_grenze("2023-12-31")
    eintrag = _registriere(db, fest)

    assert eintrag["gates"]["holdout_grenze"] == "2023-12-31"
    assert eintrag["gates_hash"] == ex.gates_hash(eintrag["gates"])
    assert ex.bericht(db, fest)["experimente"][0]["status"] == "gueltig"

    geaendert = fest.mit_holdout_grenze("2023-12-30")
    zeile = ex.bericht(db, geaendert)["experimente"][0]
    assert zeile["status"] == "gesperrt"
    assert _codes(zeile) == {"gates_geaendert"}


def test_manipulierte_gates_werden_erkannt(cfg: Config, db: Facts) -> None:
    eintrag = _registriere(db, cfg)
    manipuliert = json.loads(json.dumps(eintrag["gates"]))
    manipuliert["min_profit_factor"] = 0.01
    with db.conn() as c:
        c.execute("DROP TRIGGER trg_experimente_unveraenderlich_update")
        c.execute(
            "UPDATE experimente SET gates=? WHERE id=?",
            (json.dumps(manipuliert, sort_keys=True, separators=(",", ":")),
             eintrag["id"]),
        )

    bericht = ex.bericht(db, cfg)

    zeile = bericht["experimente"][0]
    assert zeile["status"] == "gesperrt"
    assert zeile["pruefung"]["gates_hash_gueltig"] is False
    assert zeile["pruefung"]["gates_unveraendert"] is False
    assert "gates_beschaedigt" in _codes(zeile)


def test_holdout_oeffnungen_werden_budgetiert_und_je_kandidat_getrennt(
    cfg: Config, db: Facts,
) -> None:
    eintrag = _registriere(db, cfg, budget=2)
    _holdout(db, zeit=_zeit(1), parameter={"fast": 99, "slow": 50})
    _holdout(db, zeit=_zeit(1), symbol="US500")
    erste = _holdout(db, zeit=_zeit(1), zweck="pipeline")
    zweite = _holdout(db, zeit=_zeit(2), zweck="bericht")

    zeile = ex.bericht(db, cfg)["experimente"][0]
    assert zeile["status"] == "gueltig"
    assert zeile["holdout"]["budget"] == 2
    assert zeile["holdout"]["oeffnungen"] == 2
    assert zeile["holdout"]["rest"] == 0
    assert zeile["holdout"]["ueberschritten"] is False
    assert [e["id"] for e in zeile["holdout"]["eintraege"]] == [erste, zweite]

    dritte = _holdout(db, zeit=_zeit(3), zweck="pipeline")
    bericht = ex.bericht(db, cfg)
    zeile = bericht["experimente"][0]
    assert zeile["holdout"]["oeffnungen"] == 3
    assert zeile["holdout"]["rest"] == 0
    assert zeile["holdout"]["ueberschritten"] is True
    assert zeile["status"] == "gesperrt"
    assert "holdout_budget_ueberschritten" in _codes(zeile)
    assert zeile["holdout"]["eintraege"][-1]["id"] == dritte
    assert bericht["zusammenfassung"]["holdout_oeffnungen"] == 3
    assert bericht["zusammenfassung"]["budget_ueberschreitungen"] == 1
    assert bericht["zusammenfassung"]["holdout_budget"] == 2
    assert eintrag["status"] == "gueltig"


@pytest.mark.parametrize("art", ["holdout", "schatten", "paper"])
def test_evidenz_vor_registrierung_wird_gesperrt(
    cfg: Config, db: Facts, art: str,
) -> None:
    _registriere(db, cfg, budget=1)
    if art == "holdout":
        _holdout(db, zeit=_zeit(1))
    elif art == "schatten":
        _schatten(db, eingefroren_am=_zeit(1))
    else:
        _paper(db, registriert_am=_zeit(1))
    assert ex.bericht(db, cfg)["experimente"][0]["status"] == "gueltig"

    if art == "holdout":
        with db.conn() as c:
            c.execute("UPDATE holdout_zugriffe SET zeit=?", (_zeit(-1),))
    elif art == "schatten":
        with db.conn() as c:
            c.execute("UPDATE schatten_kandidaten SET eingefroren_am=?",
                      (_zeit(-1),))
    else:
        with db.conn() as c:
            c.execute("UPDATE paper_nachweis SET registriert_am=?",
                      (_zeit(-1),))

    zeile = ex.bericht(db, cfg)["experimente"][0]
    assert zeile["status"] == "gesperrt"
    assert zeile["pruefung"]["vorab_ok"] is False
    assert "evidenz_vor_registrierung" in _codes(zeile)


def test_unlesbarer_evidenzzeitstempel_ist_fail_closed(cfg: Config, db: Facts) -> None:
    _registriere(db, cfg, budget=1)
    _holdout(db, zeit=_zeit(1))
    with db.conn() as c:
        c.execute("UPDATE holdout_zugriffe SET zeit=?", ("2026-01-01T00:00:00",))

    zeile = ex.bericht(db, cfg)["experimente"][0]
    assert zeile["status"] == "gesperrt"
    assert zeile["pruefung"]["vorab_ok"] is False
    assert "evidenzzeit_nicht_lesbar" in _codes(zeile)


def test_verbindet_holdout_schatten_und_paper_nach_kandidat(
    cfg: Config, db: Facts,
) -> None:
    a = _registriere(db, cfg, parameter=PARAMETER, budget=2)
    b = _registriere(db, cfg, parameter=ANDERES_PARAMETER, budget=1,
                     titel="Zweiter Kandidat")
    _holdout(db, zeit=_zeit(1))
    _holdout(db, zeit=_zeit(1), parameter=ANDERES_PARAMETER)
    _holdout(db, zeit=_zeit(1), parameter={"fast": 99, "slow": 50})
    _schatten(db, eingefroren_am=_zeit(1), status="weiter")
    _schatten(db, eingefroren_am=_zeit(1), parameter=ANDERES_PARAMETER,
              status="fertig")
    _schatten(db, eingefroren_am=_zeit(1), symbol="US500")
    # Altformat: die aeltere Schreibweise mit getrennten Abschnitten.
    _paper(
        db, registriert_am=_zeit(1),
        schluessel="ema_cross|fast=10|slow=50",
    )
    # Falscher Parameter im Schluessel darf nicht zu A zaehlen.
    _paper(
        db, registriert_am=_zeit(1),
        schluessel="ema_cross|fast=99,slow=50",
    )
    _paper(
        db, registriert_am=_zeit(1), symbol="US500",
        schluessel="ema_cross|fast=10,slow=50",
    )
    _paper(
        db, registriert_am=_zeit(1), strategie="andere",
        schluessel="andere|fast=10,slow=50",
    )

    bericht = ex.bericht(db, cfg)
    zeilen = {z["id"]: z for z in bericht["experimente"]}
    assert set(zeilen) == {a["id"], b["id"]}

    a_zeile = zeilen[a["id"]]
    assert a_zeile["holdout"]["oeffnungen"] == 1
    assert set(a_zeile["holdout"]["eintraege"][0]) == {
        "id", "validierung_id", "lauf", "symbol", "strategie",
        "parameter_hash", "daten_fingerabdruck", "zweck", "zeit",
        "ergebnis", "grund",
    }
    assert a_zeile["holdout"]["eintraege"][0]["parameter_hash"] == (
        parameter_hash(PARAMETER)
    )
    assert set(a_zeile["schattenbuch"]["eintraege"][0]) == {
        "id", "validierung_id", "herkunft", "eingefroren_am", "symbol",
        "strategie", "zeitrahmen", "parameter", "parameter_hash",
        "strategie_version", "daten_fingerabdruck", "daten_bis", "urteil",
        "status", "trades", "kennzahlen", "benchmark_pct", "begruendung",
        "ausgewertet_am",
    }
    assert a_zeile["holdout"]["rest"] == 1
    assert a_zeile["schattenbuch"]["kandidaten"] == 1
    assert a_zeile["schattenbuch"]["status"] == {
        "offen": 0, "weiter": 1, "fertig": 0, "ohne_parameter": 0,
    }
    assert a_zeile["schattenbuch"]["eintraege"][0]["parameter_hash"] == (
        parameter_hash(PARAMETER)
    )
    assert a_zeile["paper_nachweis"]["nachweise"] == 1
    assert a_zeile["paper_nachweis"]["eintraege"][0]["schluessel"] == (
        "ema_cross|fast=10|slow=50"
    )
    assert a_zeile["status"] == "gueltig"

    b_zeile = zeilen[b["id"]]
    assert b_zeile["holdout"]["oeffnungen"] == 1
    assert b_zeile["holdout"]["eintraege"][0]["parameter_hash"] == (
        parameter_hash(ANDERES_PARAMETER)
    )
    assert b_zeile["schattenbuch"]["kandidaten"] == 1
    assert b_zeile["schattenbuch"]["status"]["fertig"] == 1
    assert b_zeile["paper_nachweis"]["nachweise"] == 0
    assert b_zeile["status"] == "gueltig"

    assert bericht["zusammenfassung"] == {
        "experimente": 2,
        "gueltig": 2,
        "gesperrt": 0,
        "holdout_budget": 3,
        "holdout_oeffnungen": 2,
        "budget_ueberschreitungen": 0,
        "evidenz_vor_registrierung": 0,
        "schatten_kandidaten": 2,
        "paper_nachweise": 1,
    }
    assert bericht["nicht_registriert"] == {
        "holdout_oeffnungen": 1,
        "schatten_kandidaten": 1,
        "paper_nachweise": 3,
    }


def test_paper_nachweis_mit_echter_registrierung_und_legacy_schluessel(
    cfg: Config, db: Facts,
) -> None:
    from orakel import paper_nachweis

    _registriere(db, cfg, budget=1)
    paper_nachweis.registriere(
        db, schluessel="ema_cross|fast=10|slow=50", symbol=SYMBOL,
        mindest_effekt=0.002, sigma=0.01,
    )
    with db.conn() as c:
        c.execute("UPDATE paper_nachweis SET registriert_am=?", (_zeit(1),))

    zeile = ex.bericht(db, cfg)["experimente"][0]
    assert zeile["paper_nachweis"]["nachweise"] == 1
    eintrag = zeile["paper_nachweis"]["eintraege"][0]
    assert eintrag["strategie"] == "ema_cross"
    assert eintrag["symbol"] == SYMBOL
    assert eintrag["grenzen"] == {"a": pytest.approx(2.7726, abs=5e-5),
                                 "b": pytest.approx(-1.5581, abs=5e-5)}
    assert zeile["status"] == "gueltig"


def test_bericht_und_registrierung_lassen_bestehende_tabellen_unberuehrt(
    cfg: Config, db: Facts,
) -> None:
    vorher = _anzahlen(db)
    vorher_config = copy.deepcopy(cfg["validierung"])

    _registriere(db, cfg)
    assert _anzahlen(db) == vorher
    bericht = ex.bericht(db, cfg)

    assert bericht["schreibt"].startswith("keine Anwendungszeile")
    assert "Holdout-Oeffnung" in bericht["hinweis"]
    assert bericht["experimente"]
    assert _anzahlen(db) == vorher
    assert cfg["validierung"] == vorher_config
    assert cfg["paper"]["order_freigabe"] is False


def test_leeres_register(cfg: Config, db: Facts) -> None:
    bericht = ex.bericht(db, cfg)

    assert bericht["schema"] == ex.SCHEMA
    assert bericht["experimente"] == []
    assert bericht["nicht_registriert"] == {
        "holdout_oeffnungen": 0,
        "schatten_kandidaten": 0,
        "paper_nachweise": 0,
    }
    assert bericht["zusammenfassung"] == {
        "experimente": 0,
        "gueltig": 0,
        "gesperrt": 0,
        "holdout_budget": 0,
        "holdout_oeffnungen": 0,
        "budget_ueberschreitungen": 0,
        "evidenz_vor_registrierung": 0,
        "schatten_kandidaten": 0,
        "paper_nachweise": 0,
    }


def test_cli_registriert_und_zeigt_register(
    cfg: Config, db: Facts, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert db.pfad == cfg.db_pfad
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    assert cli.main(["experiment"]) == 0
    assert "Kein Experiment registriert." in capsys.readouterr().out

    assert cli.main([
        "experiment", "--registrieren", "--symbol", "test",
        "--strategie", "ema_cross", "--parameter", '{"fast":10,"slow":50}',
        "--holdout-budget", "1", "--titel", "T", "--hypothese", "H",
        "--json",
    ]) == 0
    antwort = json.loads(capsys.readouterr().out)
    assert antwort["schema"] == ex.SCHEMA
    assert antwort["registriert"]["symbol"] == "TEST"
    assert antwort["registriert"]["holdout_budget"] == 1
    assert antwort["registriert"]["status"] == "gueltig"

    assert cli.main(["experiment", "--json"]) == 0
    bericht = json.loads(capsys.readouterr().out)
    assert bericht["schema"] == ex.SCHEMA
    assert len(bericht["experimente"]) == 1
    assert bericht["zusammenfassung"]["experimente"] == 1

    assert cli.main(["experiment"]) == 0
    ausgabe = capsys.readouterr().out
    assert "TEST" in ausgabe
    assert "ema_cross" in ausgabe
    assert "gueltig" in ausgabe
    assert "order_freigabe" in ausgabe

    assert cli.main(["experiment", "--registrieren", "--symbol", "TEST"]) == 1
    assert "braucht --symbol" in capsys.readouterr().err
    assert cli.main([
        "experiment", "--registrieren", "--symbol", "TEST",
        "--strategie", "ema_cross", "--parameter", '{"fast":10,"slow":50}',
        "--holdout-budget", "1",
    ]) == 1
    assert "bereits ein Experiment" in capsys.readouterr().err
    assert cli.main([
        "experiment", "--registrieren", "--symbol", "TEST",
        "--strategie", "ema_cross", "--parameter", "kein json",
        "--holdout-budget", "1",
    ]) == 1
    assert "FEHLER Registrierung" in capsys.readouterr().err


def test_cli_registriert_textausgabe(cfg: Config, db: Facts,
                                      monkeypatch: pytest.MonkeyPatch,
                                      capsys: pytest.CaptureFixture[str]) -> None:
    assert db.pfad == cfg.db_pfad
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    assert cli.main([
        "experiment", "--registrieren", "--symbol", "TEST",
        "--strategie", "ema_cross", "--parameter", '{"fast":10,"slow":50}',
        "--holdout-budget", "2", "--zeitrahmen", "H1",
    ]) == 0
    ausgabe = capsys.readouterr().out
    assert "Experiment registriert" in ausgabe
    assert "ema_cross|fast=10,slow=50" in ausgabe
    assert "H1" in ausgabe
    assert "Gates eingefroren" in ausgabe
    assert "Holdout-Budget 2" in ausgabe


def test_cli_fehlende_datenbank(cfg: Config, tmp_path,
                                monkeypatch: pytest.MonkeyPatch,
                                capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    fehlt = tmp_path / "fehlt.db"

    assert cli.main(["experiment", "--db", str(fehlt)]) == 2
    assert "Datenbank nicht gefunden" in capsys.readouterr().err


def test_migration_legt_register_an_und_rollt_zurueck(tmp_path) -> None:
    pfad = tmp_path / "register.db"
    migrationen.anwenden(pfad)

    def objekte(typ: str) -> set[str]:
        c = sqlite3.connect(pfad)
        try:
            return {r[0] for r in c.execute(
                "SELECT name FROM sqlite_master WHERE type=?", (typ,)
            )}
        finally:
            c.close()

    assert "experimente" in objekte("table")
    assert "trg_experimente_unveraenderlich_insert" in objekte("trigger")
    assert "trg_experimente_unveraenderlich_update" in objekte("trigger")
    assert "trg_experimente_unveraenderlich_delete" in objekte("trigger")

    migrationen.zurueckrollen(pfad, bis=22)
    assert "experimente" not in objekte("table")
    assert "trg_experimente_unveraenderlich_insert" not in objekte("trigger")
    assert "trg_experimente_unveraenderlich_update" not in objekte("trigger")
    assert "trg_experimente_unveraenderlich_delete" not in objekte("trigger")

    migrationen.anwenden(pfad)
    assert "experimente" in objekte("table")
    assert "trg_experimente_unveraenderlich_insert" in objekte("trigger")
