from __future__ import annotations

import json
from datetime import datetime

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


def _start_vor_monaten(monate: int) -> str:
    start = pn.monate_spaeter(datetime.fromisoformat(pn.jetzt()), -monate)
    return start.isoformat(timespec="seconds")


def _setze_zeiten(
    db: Facts, *, registrierung: int, erster_trade: int,
) -> None:
    with db.conn() as c:
        c.execute(
            "UPDATE paper_nachweis SET registriert_am=?",
            (_start_vor_monaten(registrierung),),
        )
        c.execute(
            "UPDATE entscheide SET zeit=? WHERE symbol=?",
            (_start_vor_monaten(erster_trade), SYMBOL),
        )


def test_sprt_grenzen_und_testvektor():
    werte = pn.grenzen(0.05, 0.20)
    assert werte["a"] == pytest.approx(2.7726, abs=5e-5)
    assert werte["b"] == pytest.approx(-1.5581, abs=5e-5)
    assert pn.log_likelihood([0.02], mindest_effekt=0.01,
                             sigma=0.02) == pytest.approx(0.375)
    assert pn.log_likelihood([0.0] * 13, mindest_effekt=0.01,
                             sigma=0.02) == pytest.approx(-1.625)
    assert pn.log_likelihood([0.02], mindest_effekt=0.01, sigma=0.0) is None
    assert pn.monate_spaeter(datetime(2026, 8, 31), 6) == datetime(2027, 2, 28)
    assert pn.monate_spaeter(datetime(2024, 2, 29), 12) == datetime(2025, 2, 28)


def test_registrierung_schreibt_grenzen_vor_dem_ersten_trade(cfg):
    db = Facts(cfg.db_pfad)

    eintrag = _registriere(db)

    assert eintrag["strategie"] == "trend_regime"
    assert eintrag["status"] == "unklar"
    assert eintrag["trades"] == 0
    assert eintrag["grenzen"]["a"] == pytest.approx(2.7726, abs=5e-5)
    assert eintrag["min_monate"] == 6
    assert eintrag["frist_ende"] is None
    assert eintrag["mindestdauer_erreicht"] is None
    gespeichert = db.paper_nachweis_liste()[0]
    assert "H0" in gespeichert["hypothese"]
    assert gespeichert["teststatistik"] == "SPRT"
    assert gespeichert["min_monate"] == 6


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


def test_stop_wartet_auf_sechs_monate(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)
    _setze_zeiten(db, registrierung=3, erster_trade=2)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "weiter"
    assert zeile["entscheidung"] == ""
    assert zeile["abgeschlossen_am"] is None
    assert zeile["mindestdauer_erreicht"] is False
    assert zeile["frist_ende"]
    assert "Sechs-Monats" in zeile["begruendung"]
    assert "kein Stop" in zeile["begruendung"]


def test_stop_nach_sechs_monaten(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)
    _setze_zeiten(db, registrierung=9, erster_trade=7)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "stop"
    assert zeile["entscheidung"] == "H1"
    assert zeile["mindestdauer_erreicht"] is True
    assert zeile["abgeschlossen_am"]


def test_sechs_monate_ohne_genug_trades_bleibt_unklar(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 8)
    _setze_zeiten(db, registrierung=9, erster_trade=7)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "unklar"
    assert zeile["mindestdauer_erreicht"] is True
    assert "Mindeststichprobe" in zeile["begruendung"]


def test_kaputtes_registrierungsdatum_verhindert_stop(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)
    _setze_zeiten(db, registrierung=9, erster_trade=7)
    with db.conn() as c:
        c.execute("UPDATE paper_nachweis SET registriert_am='kein datum'")

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "unklar"
    assert zeile["entscheidung"] == ""
    assert zeile["mindestdauer_erreicht"] is True
    assert "Registrierungszeitpunkt" in zeile["begruendung"]


def test_kaputter_erster_einstieg_verhindert_stop(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)
    _setze_zeiten(db, registrierung=9, erster_trade=7)
    with db.conn() as c:
        c.execute(
            "UPDATE entscheide SET zeit='kein datum' WHERE aktion='kaufen'"
        )

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "unklar"
    assert zeile["entscheidung"] == ""
    assert zeile["frist_ende"] is None
    assert zeile["mindestdauer_erreicht"] is None
    assert "Einstiegszeitpunkt" in zeile["begruendung"]


def test_h0_wartet_ebenfalls_auf_sechs_monate(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [0.0] * 25)
    _setze_zeiten(db, registrierung=3, erster_trade=2)

    zeile = pn.bericht(db)["nachweise"][0]

    assert zeile["status"] == "weiter"
    assert zeile["entscheidung"] == ""
    assert zeile["mindestdauer_erreicht"] is False
    assert "Grenze B" in zeile["begruendung"]


def test_frist_grenze_ist_einschliesslich():
    frist = "2026-07-01T09:00:00+01:00"

    assert pn._dauer_erreicht(frist, frist) is True
    assert pn._dauer_erreicht(frist, "2026-07-01T08:59:59+01:00") is False


def test_migration_0021_erhaelt_bestandszeile(tmp_path):
    import sqlite3

    from orakel.kern import migrationen

    pfad = tmp_path / "stand20.db"
    migrationen.anwenden(pfad, bis=20)
    with sqlite3.connect(pfad) as c:
        c.execute(
            "INSERT INTO paper_nachweis(registriert_am,strategie,schluessel,"
            "symbol,hypothese,alpha,beta,mindest_effekt,min_trades,sigma,"
            "grenzen,status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            ("2026-01-01T00:00:00+00:00", "test", "test|x=1", SYMBOL,
             "H0", 0.05, 0.2, 0.01, 25, 0.02, "{}", "unklar"),
        )

    assert migrationen.anwenden(pfad, bis=21)["angewendet"] == [21]
    with sqlite3.connect(pfad) as c:
        assert c.execute("SELECT min_monate FROM paper_nachweis").fetchone()[0] == 6

    ergebnis = migrationen.zurueckrollen(pfad, bis=20)

    assert 21 in ergebnis["zurueckgerollt"]
    with sqlite3.connect(pfad) as c:
        assert c.execute("SELECT COUNT(*) FROM paper_nachweis").fetchone()[0] == 1
        spalten = {r[1] for r in c.execute("PRAGMA table_info(paper_nachweis)")}
    assert "min_monate" not in spalten


def test_stop_h1_und_phase_bleibt_abgeschlossen(cfg):
    db = Facts(cfg.db_pfad)
    _registriere(db)
    _paper(db, [2.0] * 25)
    _setze_zeiten(db, registrierung=9, erster_trade=7)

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
    _setze_zeiten(db, registrierung=9, erster_trade=7)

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
    assert registriert["registriert"]["min_monate"] == 6
    assert registriert["registriert"]["frist_ende"] is None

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
