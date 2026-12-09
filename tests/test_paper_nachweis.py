from __future__ import annotations

import json

import pytest

from orakel import paper_nachweis as pn
from orakel.kern.db import Facts

SCHLUESSEL = "trend_regime|ema_fast=10|ema_slow=50"
SYMBOL = "TEST"


def _paper(db: Facts, renditen, *, schluessel: str = SCHLUESSEL,
           symbol: str = SYMBOL) -> None:
    """Legt geschlossene Paper-Runden über die echte Entscheidungsschnittstelle an."""
    for rendite in renditen:
        kauf = 100.0
        verkauf = kauf * (1.0 + float(rendite) / 100.0)
        db.entscheid_speichern(
            symbol, "kaufen", 1.0, kauf, schluessel,
            "ausgeführt (Paper)", True, [],
        )
        db.entscheid_speichern(
            symbol, "verkaufen", 1.0, verkauf,
            json.dumps({"schluessel": schluessel}),
            "ausgeführt (Paper, Signal)", True,
            ["Signal", f"Netto {float(rendite):.2f}"],
        )


def _registriere(db: Facts, **werte):
    parameter = {"schluessel": SCHLUESSEL, "symbol": SYMBOL,
                 "mindest_effekt": 0.01, "sigma": 0.02}
    parameter.update(werte)
    return pn.registriere(db, **parameter)


def test_sprt_grenzen_und_testvektor():
    werte = pn.grenzen(0.05, 0.20)
    assert werte["a"] == pytest.approx(2.7726, abs=5e-5)
    assert werte["b"] == pytest.approx(-1.5581, abs=5e-5)
    assert pn.log_likelihood([0.02], mindest_effekt=0.01,
                             sigma=0.02) == pytest.approx(0.375)
    assert pn.log_likelihood([0.0] * 13, mindest_effekt=0.01,
                             sigma=0.02) == pytest.approx(-1.625)
    assert pn.log_likelihood([0.02], mindest_effekt=0.01, sigma=0.0) is None


def test_registrierung_schreibt_grenzen_vor_dem_ersten_trade(cfg):
    db = Facts(cfg.db_pfad)

    eintrag = _registriere(db)

    assert eintrag["strategie"] == "trend_regime"
    assert eintrag["status"] == "unklar"
    assert eintrag["trades"] == 0
    assert eintrag["grenzen"]["a"] == pytest.approx(2.7726, abs=5e-5)
    gespeichert = db.paper_nachweis_liste()[0]
    assert "H0" in gespeichert["hypothese"]
    assert gespeichert["teststatistik"] == "SPRT"


def test_nachregistrierung_nach_einem_trade_wird_abgelehnt(cfg):
    db = Facts(cfg.db_pfad)
    _paper(db, [1.0])

    with pytest.raises(ValueError, match="N1"):
        _registriere(db)


def test_offener_kauf_blockiert_die_registrierung(cfg):
    db = Facts(cfg.db_pfad)
    db.entscheid_speichern(
        SYMBOL, "kaufen", 1.0, 100.0, SCHLUESSEL,
        "ausgeführt (Paper)", True, [],
    )

    with pytest.raises(ValueError, match="N1"):
        _registriere(db)


def test_schluessel_ohne_parameter_wird_abgelehnt(cfg):
    db = Facts(cfg.db_pfad)

    with pytest.raises(ValueError, match="vollständige"):
        _registriere(db, schluessel="trend_regime")


def test_doppelte_registrierung_wird_abgelehnt(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)

    with pytest.raises(ValueError, match="bereits ein"):
        _registriere(db)


def test_ungueltige_eingaben_werden_abgelehnt(cfg):
    db = Facts(cfg.db_pfad)

    with pytest.raises(ValueError, match="mindestens 25"):
        _registriere(db, min_trades=24)
    with pytest.raises(ValueError, match="sigma"):
        _registriere(db, sigma=0.0)
    with pytest.raises(ValueError, match="mindest_effekt"):
        _registriere(db, mindest_effekt=-0.01)
    with pytest.raises(ValueError, match="alpha"):
        _registriere(db, alpha=1.5)


def test_zu_kleine_stichprobe_bleibt_unklar(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 8)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["trades"] == 8
    assert zeile["llr"] == pytest.approx(3.0)
    assert zeile["status"] == "unklar"
    assert zeile["entscheidung"] == ""
    assert "Mindeststichprobe" in zeile["begruendung"]


def test_stop_h1_und_phase_bleibt_abgeschlossen(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "stop"
    assert zeile["entscheidung"] == "H1"
    assert zeile["abgeschlossen_am"]
    assert zeile["llr"] == pytest.approx(9.375)

    _paper(db, [2.0] * 10)
    danach = pn.bericht(db)["nachweise"][0]
    assert danach["trades"] == 25
    assert danach["llr"] == pytest.approx(9.375)
    assert danach["status"] == "stop"


def test_stop_h0_bei_nullrenditen(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [0.0] * 25)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "stop"
    assert zeile["entscheidung"] == "H0"
    assert zeile["llr"] == pytest.approx(-3.125)


def test_kaputte_grenzen_ergeben_keine_entscheidung(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)
    with db.conn() as c:
        c.execute("UPDATE paper_nachweis SET grenzen='kein json'")

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "unklar"
    assert zeile["entscheidung"] == ""
    assert zeile["grenzen"] is None
    assert "nicht lesbar" in zeile["begruendung"]


def test_weiter_innerhalb_der_grenzen(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [0.4] * 25)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "weiter"
    assert zeile["entscheidung"] == ""
    assert zeile["llr"] == pytest.approx(-0.625)


def test_keine_nebenwirkung_auf_handelsdaten(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [0.4] * 25)
    vorher = (
        [dict(p) for p in db.positionen()],
        db.zustand("paper_konto"),
        len(db.entscheide(1000)),
    )

    pn.bericht(db)

    nachher = (
        [dict(p) for p in db.positionen()],
        db.zustand("paper_konto"),
        len(db.entscheide(1000)),
    )
    assert nachher == vorher


def test_cli_registriert_und_liefert_json(cfg, capsys):
    Facts(cfg.db_pfad)
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "paper-nachweis", "--db", str(cfg.db_pfad),
        "--registrieren", "--strategie", SCHLUESSEL, "--symbol", SYMBOL,
        "--mindest-effekt", "0.01", "--sigma", "0.02", "--json",
    ])
    assert code == 0
    registriert = json.loads(capsys.readouterr().out)
    assert registriert["registriert"]["strategie"] == "trend_regime"

    db = Facts(cfg.db_pfad)
    _paper(db, [0.4] * 25)
    code = main([
        "--config", "config.toml", "paper-nachweis",
        "--db", str(cfg.db_pfad), "--json",
    ])
    assert code == 0
    bericht = json.loads(capsys.readouterr().out)
    assert bericht["schema"] == "paper-nachweis.v1"
    assert bericht["nachweise"][0]["status"] == "weiter"


def test_cli_registrieren_ohne_pflichtangaben(cfg, capsys):
    Facts(cfg.db_pfad)
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "paper-nachweis", "--db", str(cfg.db_pfad),
        "--registrieren", "--strategie", SCHLUESSEL, "--symbol", SYMBOL,
    ])

    assert code == 1
    assert "mindest-effekt" in capsys.readouterr().err


def test_cli_tabelle_bleibt_lesbar(cfg, capsys):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [0.4] * 8)
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "paper-nachweis", "--db", str(cfg.db_pfad),
    ])

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "keine Orderaenderung" in ausgabe
    assert "unklar" in ausgabe
    assert "\ufffd" not in ausgabe
