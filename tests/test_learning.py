from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from orakel import web
from orakel.company import learning
from orakel.kern.db import initialisiere


def _db(tmp_path: Path) -> Path:
    pfad = tmp_path / "lernen.db"
    initialisiere(pfad)
    return pfad


def _validierung(
    pfad: Path, strategie: str, urteil: str, pf: float, *, lauf: str = "test",
) -> int:
    with sqlite3.connect(pfad) as conn:
        cur = conn.execute(
            """
            INSERT INTO validierungen
                (erstellt, lauf, symbol, strategie, schluessel, parameter,
                 urteil, beschreibung, bericht)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "2026-11-28T00:00:00+00:00",
                lauf,
                "EURUSD",
                strategie,
                strategie + ":1",
                "{}",
                urteil,
                "Test",
                json.dumps({"out_of_sample": {"profit_factor": pf}}),
            ),
        )
        return int(cur.lastrowid)


def _abschluss(pfad: Path, lauf: str) -> None:
    with sqlite3.connect(pfad) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO zustand(schluessel, wert) VALUES (?, ?)",
            ("letzter_lauf_id", json.dumps(lauf)),
        )


def _trade(
    pfad: Path, validierung_id: int, netto: float, rendite: float, *,
    zeit: str | None = "2026-01-02", einstieg: str | None = "2026-01-01",
) -> None:
    with sqlite3.connect(pfad) as conn:
        conn.execute(
            """
            INSERT INTO trades
                (validierung_id, symbol, einstieg, ausstieg, stueck, netto,
                 rendite_pct, grund)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (validierung_id, "EURUSD", einstieg, zeit, 1.0,
             netto, rendite, "Test"),
        )


def test_leerstand_erfindet_keine_gewichte(tmp_path):
    pfad = _db(tmp_path)

    ergebnis = learning.berechne(pfad)

    assert ergebnis["ok"] is True
    assert ergebnis["data_state"] == "empty"
    assert ergebnis["hud"]["status"] == "kein_abschluss"
    assert ergebnis["hud"]["trades"] == 0
    assert ergebnis["strategien"] == []
    assert ergebnis["verlauf"] == []
    assert ergebnis["quellen"] == {
        "trades": 0, "validierungen": 0, "strategien": 0,
        "gewinn_trades": 0, "verlust_trades": 0, "netto_summe": 0.0,
    }
    assert all(stufe["status"] == "leer" for stufe in ergebnis["loop"])
    assert ergebnis["heatmap"]["symbole"] == []
    assert ergebnis["heatmap"]["art"] == "trefferquote"
    assert ergebnis["heatmap"]["basis"] == "geschlossene Backtest-Trades"
    assert "Trefferquoten" in ergebnis["heatmap"]["hinweis"]
    assert "wartet auf echte Daten" in ergebnis["hinweis"]


def test_leerstand_mit_abschluss_ohne_validierungen(tmp_path):
    pfad = _db(tmp_path)
    _abschluss(pfad, "leer")

    ergebnis = learning.berechne(pfad)

    assert ergebnis["hud"]["status"] == "unvollstaendig"
    assert ergebnis["hud"]["lauf"] == "leer"
    assert ergebnis["hud"]["trades"] == 0


def test_gewichte_aus_trades_und_richter(tmp_path):
    pfad = _db(tmp_path)
    gut = _validierung(pfad, "gut", "bestanden", 2.0)
    schlecht = _validierung(pfad, "schlecht", "abgelehnt", 0.5)
    for _ in range(6):
        _trade(pfad, gut, 100.0, 1.0)
        _trade(pfad, schlecht, -100.0, -1.0)

    ergebnis = learning.aktualisiere(pfad)

    assert ergebnis["data_state"] == "live"
    assert ergebnis["quellen"]["trades"] == 12
    assert ergebnis["quellen"]["validierungen"] == 2
    assert abs(sum(s["gewicht"] for s in ergebnis["strategien"]) - 1.0) < 1e-6
    nach_name = {s["strategie"]: s for s in ergebnis["strategien"]}
    assert nach_name["gut"]["gewicht"] > nach_name["schlecht"]["gewicht"]
    assert nach_name["gut"]["win_rate"] == 1.0
    assert nach_name["gut"]["profit_factor"] == learning.PF_OHNE_VERLUSTE
    assert nach_name["schlecht"]["win_rate"] == 0.0
    assert nach_name["gut"]["quelle"] == "Backtest-Trades + Richter"
    assert len(ergebnis["verlauf"]) == 12
    assert ergebnis["verlauf"][-1]["kumuliert"] == 0.0
    assert ergebnis["heatmap"]["symbole"] == ["EURUSD"]
    assert len(ergebnis["heatmap"]["werte"]) == 2
    assert ergebnis["heatmap"]["art"] == "trefferquote"
    assert "keine Live-Signale" in ergebnis["heatmap"]["hinweis"]
    assert ergebnis["loop"][0]["status"] == "ok"
    assert ergebnis["loop"][-1]["detail"].startswith("Ranking im Paper-Lauf")

    assert learning.gewicht_fuer(pfad, "gut") > learning.gewicht_fuer(pfad, "schlecht")
    gespeichert = learning.gewichte(pfad)
    mittel = sum(gespeichert.values()) / len(gespeichert)
    assert abs(learning.gewicht_fuer(pfad, "unbekannt") - mittel) < 1e-12
    with sqlite3.connect(pfad) as conn:
        assert conn.execute("SELECT COUNT(*) FROM strategie_gewichte").fetchone()[0] == 2
        assert conn.execute("SELECT COUNT(*) FROM lern_laeufe").fetchone()[0] == 1


def test_verlauf_ist_nach_zeit_und_id_sortiert(tmp_path):
    """Der Backend-Verlauf ist eine deterministische SQLite-Zeitreihe."""
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, vid, 10.0, 1.0, zeit="2026-01-03")
    _trade(pfad, vid, -5.0, -1.0, zeit="2026-01-01")
    _trade(pfad, vid, 2.0, 0.2, zeit="2026-01-03")

    ergebnis = learning.berechne(pfad)

    assert [eintrag["netto"] for eintrag in ergebnis["verlauf"]] == [-5.0, 10.0, 2.0]
    assert [eintrag["kumuliert"] for eintrag in ergebnis["verlauf"]] == [-5.0, 5.0, 7.0]
    assert [eintrag["zeit"] for eintrag in ergebnis["verlauf"]] == [
        "2026-01-01", "2026-01-03", "2026-01-03",
    ]


def test_verlauf_haelt_trades_ohne_zeit_hinten(tmp_path):
    """Fehlende Zeiten fallen auf den Einstieg zurück und stehen zuletzt."""
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, vid, 10.0, 1.0, zeit="2026-01-03")
    _trade(pfad, vid, -5.0, -1.0, zeit="2026-01-01")
    _trade(pfad, vid, 1.0, 0.1, zeit="", einstieg="2026-01-04")
    _trade(pfad, vid, 2.0, 0.2, zeit=None, einstieg=None)

    ergebnis = learning.berechne(pfad)

    assert [eintrag["netto"] for eintrag in ergebnis["verlauf"]] == [-5.0, 10.0, 1.0, 2.0]
    assert [eintrag["kumuliert"] for eintrag in ergebnis["verlauf"]] == [-5.0, 5.0, 6.0, 8.0]
    assert [eintrag["zeit"] for eintrag in ergebnis["verlauf"]] == [
        "2026-01-01", "2026-01-03", "2026-01-04", "",
    ]


def test_verlauf_ist_auf_max_trade_punkte_begrenzt(tmp_path):
    """Der Backend-Verlauf behält die letzten 200 Punkte und den Gesamtwert."""
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    cap = 200
    assert learning.MAX_TRADE_PUNKTE == cap
    anzahl = cap + 5
    with sqlite3.connect(pfad) as conn:
        conn.executemany(
            """
            INSERT INTO trades
                (validierung_id, symbol, einstieg, ausstieg, stueck, netto,
                 rendite_pct, grund)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (vid, "EURUSD", "2026-01-01", "2026-01-02", 1.0,
                 float(index), 0.01, "Test")
                for index in range(1, anzahl + 1)
            ],
        )

    ergebnis = learning.berechne(pfad)

    assert ergebnis["quellen"]["trades"] == anzahl
    assert len(ergebnis["verlauf"]) == cap
    assert ergebnis["verlauf"][0]["netto"] == 6.0
    assert ergebnis["verlauf"][-1]["netto"] == float(anzahl)
    assert ergebnis["verlauf"][-1]["kumuliert"] == round(anzahl * (anzahl + 1) / 2, 2)


def test_ohne_eintrag_gilt_mittleres_gewicht_nicht_1_0(tmp_path):
    pfad = _db(tmp_path)
    gut = _validierung(pfad, "gut", "bestanden", 2.0)
    _validierung(pfad, "schlecht", "abgelehnt", 0.5)
    for _ in range(6):
        _trade(pfad, gut, 100.0, 1.0)

    learning.aktualisiere(pfad)
    gespeichert = learning.gewichte(pfad)
    mittel = sum(gespeichert.values()) / len(gespeichert)

    assert learning.neutralgewicht({}) == 1.0
    assert abs(learning.neutralgewicht(gespeichert) - mittel) < 1e-12
    assert abs(learning.gewicht_fuer(pfad, "neu") - mittel) < 1e-12
    assert learning.gewicht_fuer(pfad, "neu") < learning.gewicht_fuer(pfad, "gut")


def test_richter_allein_ergibt_teilstand(tmp_path):
    pfad = _db(tmp_path)
    _validierung(pfad, "stark", "bestanden", 2.4)
    _validierung(pfad, "schwach", "abgelehnt", 0.4)

    ergebnis = learning.berechne(pfad)

    assert ergebnis["data_state"] == "partial"
    assert ergebnis["quellen"]["trades"] == 0
    assert abs(sum(s["gewicht"] for s in ergebnis["strategien"]) - 1.0) < 1e-6
    nach_name = {s["strategie"]: s for s in ergebnis["strategien"]}
    assert nach_name["stark"]["gewicht"] > nach_name["schwach"]["gewicht"]
    assert "nur auf Richter-Ergebnissen" in ergebnis["hinweis"]
    assert all(stufe["status"] != "ok" or stufe["schritt"] != "Beobachten"
               for stufe in ergebnis["loop"])


def test_learning_api_liefert_und_aktualisiert(tmp_path, monkeypatch):
    pfad = _db(tmp_path)
    gut = _validierung(pfad, "gut", "bestanden", 2.0)
    for _ in range(6):
        _trade(pfad, gut, 100.0, 1.0)
    _abschluss(pfad, "test")
    monkeypatch.setenv("ORAKEL_DB_PFAD", str(pfad))

    app = web.create_app("config.toml", hintergrund=False)
    with TestClient(app) as client:
        antwort = client.get("/api/company/learning")
        assert antwort.status_code == 200
        daten = antwort.json()
        assert daten["ok"] is True
        assert daten["data_state"] == "live"
        assert daten["strategien"][0]["strategie"] == "gut"
        assert daten["hud"]["status"] == "abgeschlossen"
        assert daten["hud"]["trades"] == 6
        assert daten["hud"]["netto_summe"] == 600.0
        assert antwort.headers["cache-control"] == "no-store"

        aktualisiert = client.post("/api/company/learning/refresh")
        assert aktualisiert.status_code == 200
        assert aktualisiert.json()["strategien"][0]["gewicht"] > 0.0
    with sqlite3.connect(pfad) as conn:
        assert conn.execute("SELECT COUNT(*) FROM lern_laeufe").fetchone()[0] == 1


def test_validierungs_pnl_ordnet_trades_und_markiert_flags(tmp_path):
    pfad = _db(tmp_path)
    alt = _validierung(pfad, "gut", "bestanden", 2.0)
    neu = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, alt, 100.0, 1.0)
    _trade(pfad, neu, 100.0, 1.0)
    with sqlite3.connect(pfad) as conn:
        conn.execute(
            """
            INSERT INTO trades
                (validierung_id, symbol, einstieg, ausstieg, stueck, netto,
                 rendite_pct, grund)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (None, "EURUSD", "2026-01-01", "2026-01-02", 1.0, -25.0, -1.0, "Test"),
        )
    _abschluss(pfad, "test")

    ergebnis = learning.validierungs_pnl(pfad)
    zeilen = {z["id"]: z for z in ergebnis["zeilen"] if z["id"] is not None}

    assert ergebnis["hud"]["status"] == "abgeschlossen"
    assert ergebnis["hud"]["trades"] == 1
    assert ergebnis["hud"]["netto_summe"] == 100.0
    assert ergebnis["hud"]["validierungen"] == 1
    assert ergebnis["hud"]["dedupliziert"] == 1
    assert ergebnis["gesamt"] == {"trades": 3, "netto_summe": 175.0}
    assert ergebnis["abgleich"]["stimmt"] is True
    assert ergebnis["hud_abgleich"] == {
        "trades": 1, "netto_summe": 100.0, "stimmt": True
    }
    assert zeilen[alt]["flags"] == ["alt", "doppelt"]
    assert zeilen[neu]["flags"] == ["doppelt"]
    assert zeilen[alt]["im_hud"] is False
    assert zeilen[neu]["im_hud"] is True
    assert zeilen[alt]["trades"] == 1
    assert zeilen[neu]["trades"] == 1
    assert ergebnis["doppelte_gruppen"] == [
        {"ids": [alt, neu], "trades": 2, "netto_summe": 200.0}
    ]
    assert ergebnis["verwaist"] == {"trades": 1, "netto_summe": -25.0, "trade_ids": [3]}
    verwaist = next(z for z in ergebnis["zeilen"] if z["id"] is None)
    assert verwaist["flags"] == ["verwaist"]
    assert verwaist["im_hud"] is False
    assert ergebnis["flaggen"]["verwaist"] == {
        "zeilen": 1, "trades": 1, "netto_summe": -25.0
    }


def test_hud_pnl_aendert_die_datenbank_nicht(tmp_path):
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, vid, 10.0, 0.1)
    _abschluss(pfad, "test")
    vorher = pfad.read_bytes()

    ergebnis = learning.validierungs_pnl(pfad)

    assert ergebnis["hud"]["trades"] == 1
    assert ergebnis["hud"]["netto_summe"] == 10.0
    assert pfad.read_bytes() == vorher


def test_hud_pnl_nutzt_nur_letzten_abgeschlossenen_lauf(tmp_path):
    pfad = _db(tmp_path)
    alt = _validierung(pfad, "gut", "bestanden", 2.0, lauf="L1")
    neu = _validierung(pfad, "gut", "bestanden", 2.0, lauf="L2")
    _trade(pfad, alt, 100.0, 1.0)
    _trade(pfad, neu, 50.0, 0.5)
    _abschluss(pfad, "L2")

    ergebnis = learning.validierungs_pnl(pfad)
    zeilen = {z["id"]: z for z in ergebnis["zeilen"] if z["id"] is not None}

    assert ergebnis["hud"]["status"] == "abgeschlossen"
    assert ergebnis["hud"]["lauf"] == "L2"
    assert ergebnis["hud"]["trades"] == 1
    assert ergebnis["hud"]["netto_summe"] == 50.0
    assert ergebnis["gesamt"] == {"trades": 2, "netto_summe": 150.0}
    assert zeilen[alt]["im_hud"] is False
    assert zeilen[neu]["im_hud"] is True
    assert ergebnis["hud_abgleich"]["stimmt"] is True

    gelernt = learning.berechne(pfad)
    assert gelernt["hud"] == ergebnis["hud"]


def test_hud_pnl_nutzt_abschlussmarker_statt_max_lauf(tmp_path):
    pfad = _db(tmp_path)
    alt = _validierung(pfad, "gut", "bestanden", 2.0, lauf="L1")
    neu = _validierung(pfad, "gut", "bestanden", 2.0, lauf="L2")
    _trade(pfad, alt, 100.0, 1.0)
    _trade(pfad, neu, 50.0, 0.5)
    _abschluss(pfad, "L1")

    ergebnis = learning.validierungs_pnl(pfad)

    assert ergebnis["hud"]["status"] == "abgeschlossen"
    assert ergebnis["hud"]["lauf"] == "L1"
    assert ergebnis["hud"]["trades"] == 1
    assert ergebnis["hud"]["netto_summe"] == 100.0
    assert ergebnis["gesamt"] == {"trades": 2, "netto_summe": 150.0}


def test_hud_pnl_ohne_abschluss_zeigt_keine_ersatzsumme(tmp_path):
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, vid, 10.0, 0.1)

    ergebnis = learning.validierungs_pnl(pfad)

    assert ergebnis["hud"]["status"] == "kein_abschluss"
    assert ergebnis["hud"]["trades"] == 0
    assert ergebnis["hud"]["netto_summe"] == 0.0
    assert ergebnis["gesamt"] == {"trades": 1, "netto_summe": 10.0}


def test_hud_pnl_meldet_unvollstaendigen_abschluss(tmp_path):
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0, lauf="L1")
    _trade(pfad, vid, 10.0, 0.1)
    _abschluss(pfad, "L2")

    ergebnis = learning.validierungs_pnl(pfad)

    assert ergebnis["hud"]["status"] == "unvollstaendig"
    assert ergebnis["hud"]["lauf"] == "L2"
    assert ergebnis["hud"]["trades"] == 0
    assert ergebnis["gesamt"] == {"trades": 1, "netto_summe": 10.0}


def test_hud_pnl_cli_liefert_json(tmp_path, capsys):
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, vid, 10.0, 0.1)
    _abschluss(pfad, "test")
    from orakel import __main__ as cli

    assert cli.main(["hud-pnl", "--db", str(pfad), "--json"]) == 0

    daten = json.loads(capsys.readouterr().out)
    assert daten["hud"]["trades"] == 1
    assert daten["hud"]["netto_summe"] == 10.0
    assert daten["gesamt"] == {"trades": 1, "netto_summe": 10.0}
    assert daten["hud_abgleich"]["stimmt"] is True


def test_hud_pnl_meldet_fehlende_tabellen(tmp_path):
    pfad = tmp_path / "leer.db"
    with sqlite3.connect(pfad) as conn:
        conn.execute("CREATE TABLE nur_so (id INTEGER)")

    with pytest.raises(learning.HudPnlFehler, match="validierungen, trades"):
        learning.validierungs_pnl(pfad)
