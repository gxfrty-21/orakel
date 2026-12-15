from __future__ import annotations

from orakel import __main__ as cli
from orakel.datenakte import erstelle_datenakte
from orakel.kern.data import synthetische_kerzen
from orakel.kern.db import Facts


def _kandidat_anlegen(cfg, kerzen) -> int:
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    erstelle_datenakte(db, cfg, "TEST", "M15")
    return db.validierung_speichern(
        symbol="TEST",
        strategie="donchian",
        schluessel="donchian|lookback=20",
        parameter={"lookback": 20},
        urteil="bestanden",
        beschreibung="Testkandidat",
        bericht={},
    )


def _h1_kandidat_anlegen(cfg) -> int:
    cfg._d["basis"]["richter_zeitrahmen"] = "H1"
    cfg._d["research"].update({
        "h1_retest_lookback": [5],
        "h1_retest_fenster": [5],
        "h1_retest_stop_puffer_pct": [0.01],
    })
    db = Facts(cfg.db_pfad)
    df = synthetische_kerzen("TEST", kerzen=400, seed=3, timeframe_minuten=60)
    db.kerzen_speichern_df("TEST", "H1", df)
    erstelle_datenakte(db, cfg, "TEST", "H1")
    return db.validierung_speichern(
        symbol="TEST",
        strategie="h1_retest",
        schluessel="h1_retest|lookback=5,retest_fenster=5,stop_puffer_pct=0.01",
        parameter={"lookback": 5, "retest_fenster": 5, "stop_puffer_pct": 0.01},
        urteil="bestanden",
        beschreibung="H1-Testkandidat",
        bericht={},
    )


def test_robustheit_cli_nutzt_bei_h1_auch_h1_daten(cfg, monkeypatch, capsys):
    kandidat = _h1_kandidat_anlegen(cfg)
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    code = cli.main([
        "robustheit", "--kandidat", str(kandidat), "--laeufe", "1", "--seed", "7",
    ])

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "h1_retest" in ausgabe
    assert "Zeitrahmen: H1" in ausgabe


def test_robustheit_cli_laedt_kandidat_und_gibt_kennzahlen_aus(
    cfg, kerzen, monkeypatch, capsys,
):
    kandidat = _kandidat_anlegen(cfg, kerzen)
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    code = cli.main([
        "robustheit", "--kandidat", str(kandidat), "--laeufe", "2", "--seed", "7",
    ])

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert f"Kandidat {kandidat}: TEST · donchian · lookback=20" in ausgabe
    assert "2 Läufe" in ausgabe
    assert "Basis: Drawdown" in ausgabe
    assert "Drawdown: p50" in ausgabe
    assert "Profit Factor: p50" in ausgabe


def test_robustheit_cli_verweigert_gesperrtes_paar(cfg, monkeypatch, capsys):
    kandidat = _kandidat_anlegen(cfg, synthetische_kerzen("TEST", kerzen=300, seed=3))
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern("TEST", "M15", [{
        "ts": db.kerzen("TEST", "M15")[-1]["ts"],
        "open": 1.0, "high": 1.1, "low": 0.9, "close": 1.0, "volume": 1.0,
    }])
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    code = cli.main([
        "robustheit", "--kandidat", str(kandidat), "--laeufe", "1", "--seed", "7",
    ])

    assert code == 2
    assert "Daten-Gate" in capsys.readouterr().err


def test_robustheit_cli_meldet_unbekannten_kandidaten(cfg, monkeypatch, capsys):
    Facts(cfg.db_pfad)
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    code = cli.main(["robustheit", "--kandidat", "999999", "--laeufe", "1"])

    assert code == 2
    assert "nicht gefunden" in capsys.readouterr().err
