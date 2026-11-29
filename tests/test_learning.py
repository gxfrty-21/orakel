from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from orakel import web
from orakel.company import learning
from orakel.kern.db import initialisiere


def _db(tmp_path: Path) -> Path:
    pfad = tmp_path / "lernen.db"
    initialisiere(pfad)
    return pfad


def _validierung(pfad: Path, strategie: str, urteil: str, pf: float) -> int:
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
                "test",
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


def _trade(pfad: Path, validierung_id: int, netto: float, rendite: float) -> None:
    with sqlite3.connect(pfad) as conn:
        conn.execute(
            """
            INSERT INTO trades
                (validierung_id, symbol, einstieg, ausstieg, stueck, netto,
                 rendite_pct, grund)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (validierung_id, "EURUSD", "2026-01-01", "2026-01-02", 1.0,
             netto, rendite, "Test"),
        )


def test_leerstand_erfindet_keine_gewichte(tmp_path):
    pfad = _db(tmp_path)

    ergebnis = learning.berechne(pfad)

    assert ergebnis["ok"] is True
    assert ergebnis["data_state"] == "empty"
    assert ergebnis["strategien"] == []
    assert ergebnis["verlauf"] == []
    assert ergebnis["quellen"] == {
        "trades": 0, "validierungen": 0, "strategien": 0,
        "gewinn_trades": 0, "verlust_trades": 0, "netto_summe": 0.0,
    }
    assert all(stufe["status"] == "leer" for stufe in ergebnis["loop"])
    assert ergebnis["heatmap"]["symbole"] == []
    assert ergebnis["heatmap"]["art"] == "trefferquote"
    assert ergebnis["heatmap"]["basis"] == "geschlossene Paper-Trades"
    assert "Trefferquoten" in ergebnis["heatmap"]["hinweis"]
    assert "wartet auf echte Daten" in ergebnis["hinweis"]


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
    assert nach_name["gut"]["quelle"] == "Paper-Trades + Richter"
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
    monkeypatch.setenv("ORAKEL_DB_PFAD", str(pfad))

    app = web.create_app("config.toml", hintergrund=False)
    with TestClient(app) as client:
        antwort = client.get("/api/company/learning")
        assert antwort.status_code == 200
        daten = antwort.json()
        assert daten["ok"] is True
        assert daten["data_state"] == "live"
        assert daten["strategien"][0]["strategie"] == "gut"
        assert antwort.headers["cache-control"] == "no-store"

        aktualisiert = client.post("/api/company/learning/refresh")
        assert aktualisiert.status_code == 200
        assert aktualisiert.json()["strategien"][0]["gewicht"] > 0.0
    with sqlite3.connect(pfad) as conn:
        assert conn.execute("SELECT COUNT(*) FROM lern_laeufe").fetchone()[0] == 1
