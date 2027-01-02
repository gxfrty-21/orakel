from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from orakel import mt5_konto, web
from orakel.company import learning
from orakel.kern.db import initialisiere
from orakel.mt5_konto import ERWARTETE_KONTO_ID, ERWARTETER_SERVER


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


def _auswahl(pfad: Path, symbol: str, schluessel: str, vid: int = 1) -> None:
    with sqlite3.connect(pfad) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO auswahl(symbol, schluessel, validierung_id, zeit)
            VALUES (?, ?, ?, ?)
            """,
            (symbol, schluessel, vid, "2026-11-08T16:30:29+00:00"),
        )


def _echter_trade(
    position_id: int, symbol: str, netto: float,
    *, geschlossen: str = "2027-01-02T10:00:00+00:00",
) -> dict:
    return {
        "position_id": position_id,
        "symbol": symbol,
        "richtung": "kauf" if netto >= 0 else "verkauf",
        "volumen": 1.0,
        "einstieg": 1.0,
        "ausstieg": 1.1,
        "eroeffnet": "2027-01-01T10:00:00+00:00",
        "geschlossen": geschlossen,
        "gewinn": netto,
        "swap": 0.0,
        "kosten": 0.0,
        "netto": netto,
    }


def _mt5_block(
    trades: list[dict] | None = None,
    *,
    ok: bool = True,
    fehler: str | None = None,
    demo: bool = True,
    konto_id: int = ERWARTETE_KONTO_ID,
    server: str = ERWARTETER_SERVER,
    trades_fehler: str | None = None,
) -> dict:
    if not ok:
        return {
            "ok": False,
            "verfuegbar": False,
            "fehler": fehler or "MT5 nicht erreichbar",
            "gelesen": "2027-01-01T00:00:00+00:00",
            "quelle": "MetaTrader5",
            "konto": None,
            "konto_pruefung": None,
            "positionen": None,
            "trades": None,
            "trades_fehler": None,
        }
    konto = {
        "konto_id": konto_id,
        "server": server,
        "waehrung": "CHF",
        "kontotyp": "demo" if demo else "real",
        "kontotyp_text": "Demo-Konto" if demo else "Echtgeldkonto",
        "demo": demo,
        "trade_mode": 0 if demo else 2,
        "balance": 100000.0,
        "equity": 100000.0,
    }
    return {
        "ok": True,
        "verfuegbar": True,
        "fehler": None,
        "gelesen": "2027-01-01T00:00:00+00:00",
        "quelle": "MetaTrader5",
        "konto": konto,
        "konto_pruefung": mt5_konto.pruefe_konto(konto),
        "positionen": [],
        "trades": list(trades or []),
        "trades_fehler": trades_fehler,
    }


def _anzahl(pfad: Path, tabelle: str) -> int:
    with sqlite3.connect(pfad) as conn:
        return int(conn.execute(f"SELECT COUNT(*) FROM {tabelle}").fetchone()[0])


def test_leerstand_erfindet_keine_gewichte(tmp_path):
    pfad = _db(tmp_path)

    ohne_block = learning.berechne(pfad)
    ergebnis = learning.berechne(pfad, mt5_block=_mt5_block([]))

    assert ohne_block["data_state"] == "empty"
    assert ohne_block["echte_trades"]["status"] == "nicht_geprueft"
    assert ergebnis["ok"] is True
    assert ergebnis["data_state"] == "empty"
    assert ergebnis["echte_trades"]["status"] == "leer"
    assert ergebnis["echte_trades"]["anzahl"] == 0
    assert ergebnis["echte_trades"]["zugeordnet"] == 0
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
    assert ergebnis["heatmap"]["basis"] == "geschlossene echte MT5-Demo-Trades"
    assert "keine Live-Signale" in ergebnis["heatmap"]["hinweis"]
    assert "Grundlage" in ergebnis["hinweis"]


def test_leerstand_mit_abschluss_ohne_validierungen(tmp_path):
    pfad = _db(tmp_path)
    _abschluss(pfad, "leer")

    ergebnis = learning.berechne(pfad, mt5_block=_mt5_block([]))

    assert ergebnis["hud"]["status"] == "unvollstaendig"
    assert ergebnis["hud"]["lauf"] == "leer"
    assert ergebnis["hud"]["trades"] == 0


def test_backtest_allein_ergibt_keine_gewichte(tmp_path):
    """Der Backtest 2024 bleibt Vergleich und fließt nicht in Gewichte ein."""
    pfad = _db(tmp_path)
    gut = _validierung(pfad, "gut", "bestanden", 2.0)
    for _ in range(6):
        _trade(pfad, gut, 100.0, 1.0)
    _auswahl(pfad, "EURUSD", "gut|x")

    ergebnis = learning.aktualisiere(pfad, mt5_block=_mt5_block([]))

    assert ergebnis["data_state"] == "empty"
    assert ergebnis["strategien"] == []
    assert ergebnis["echte_trades"]["anzahl"] == 0
    assert ergebnis["quellen"]["trades"] == 6
    assert ergebnis["quellen"]["validierungen"] == 1
    assert len(ergebnis["verlauf"]) == 6
    assert ergebnis["verlauf"][-1]["kumuliert"] == 600.0
    assert "Grundlage" in ergebnis["hinweis"]
    assert _anzahl(pfad, "strategie_gewichte") == 0
    assert _anzahl(pfad, "lern_laeufe") == 0


def test_gewichte_aus_echten_trades(tmp_path):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "ema_cross|fast=10,slow=100")
    _auswahl(pfad, "EURUSD", "donchian|lookback=20")
    # Backtest-Trades sind nur Vergleich und dürfen die Rangfolge nicht kippen:
    # dort verliert ema_cross klar gegen donchian.
    gut = _validierung(pfad, "ema_cross", "bestanden", 2.0)
    schlecht = _validierung(pfad, "donchian", "abgelehnt", 0.5)
    for _ in range(6):
        _trade(pfad, gut, -100.0, -1.0)
        _trade(pfad, schlecht, 100.0, 1.0)
    echte = [
        _echter_trade(1 + i, "US500", 100.0) for i in range(6)
    ] + [
        _echter_trade(20 + i, "EURUSD", -100.0) for i in range(6)
    ]

    ergebnis = learning.aktualisiere(pfad, mt5_block=_mt5_block(echte))

    assert ergebnis["data_state"] == "live"
    assert ergebnis["echte_trades"]["status"] == "live"
    assert ergebnis["echte_trades"]["anzahl"] == 12
    assert ergebnis["echte_trades"]["zugeordnet"] == 12
    assert ergebnis["echte_trades"]["nicht_zugeordnet"] == 0
    assert ergebnis["echte_trades"]["netto_summe"] == 0.0
    assert ergebnis["echte_trades"]["waehrung"] == "CHF"
    assert ergebnis["echte_trades"]["konto_id"] == ERWARTETE_KONTO_ID
    assert ergebnis["quellen"]["trades"] == 12
    assert abs(sum(s["gewicht"] for s in ergebnis["strategien"]) - 1.0) < 1e-6
    nach_name = {s["strategie"]: s for s in ergebnis["strategien"]}
    assert nach_name["ema_cross"]["gewicht"] > nach_name["donchian"]["gewicht"]
    assert nach_name["ema_cross"]["win_rate"] == 1.0
    assert nach_name["ema_cross"]["profit_factor"] == learning.PF_OHNE_VERLUSTE
    assert nach_name["ema_cross"]["trades"] == 6
    assert nach_name["ema_cross"]["netto_summe"] == 600.0
    assert nach_name["ema_cross"]["expectancy"] == 100.0
    assert nach_name["ema_cross"]["quelle"] == "Echte MT5-Demo-Trades"
    assert nach_name["donchian"]["win_rate"] == 0.0
    assert nach_name["donchian"]["netto_summe"] == -600.0
    assert len(ergebnis["heatmap"]["werte"]) == 2
    assert ergebnis["heatmap"]["symbole"] == ["EURUSD", "US500"]
    assert ergebnis["heatmap"]["basis"] == "geschlossene echte MT5-Demo-Trades"
    assert "keine Live-Signale" in ergebnis["heatmap"]["hinweis"]
    assert ergebnis["loop"][0]["status"] == "ok"
    assert ergebnis["loop"][1]["detail"].startswith("2 Strategien")
    assert ergebnis["loop"][-1]["detail"].startswith("Ranking im Paper-Lauf")

    assert learning.gewicht_fuer(pfad, "ema_cross") > learning.gewicht_fuer(pfad, "donchian")
    gespeichert = learning.gewichte(pfad)
    mittel = sum(gespeichert.values()) / len(gespeichert)
    assert abs(learning.gewicht_fuer(pfad, "unbekannt") - mittel) < 1e-12
    assert _anzahl(pfad, "strategie_gewichte") == 2
    assert _anzahl(pfad, "lern_laeufe") == 1
    with sqlite3.connect(pfad) as conn:
        zeile = conn.execute(
            "SELECT trades, strategien, gewichte_json FROM lern_laeufe"
        ).fetchone()
    assert zeile[0] == 12
    assert zeile[1] == 2
    assert len(json.loads(zeile[2])) == 2
    assert ergebnis["wirkung"]["gewichte_gespeichert"] == 2
    assert ergebnis["wirkung"]["lern_laeufe"] == 1


def test_echte_trades_ohne_auswahl_ergeben_keine_gewichte(tmp_path):
    pfad = _db(tmp_path)
    echte = [
        _echter_trade(1, "US500", 100.0, geschlossen="2027-01-02T10:00:00+00:00"),
        _echter_trade(2, "GBPUSD", -20.0, geschlossen="2027-01-03T10:00:00+00:00"),
    ]

    ergebnis = learning.aktualisiere(pfad, mt5_block=_mt5_block(echte))

    assert ergebnis["data_state"] == "partial"
    assert ergebnis["echte_trades"]["status"] == "live"
    assert ergebnis["echte_trades"]["anzahl"] == 2
    assert ergebnis["echte_trades"]["zugeordnet"] == 0
    assert ergebnis["echte_trades"]["nicht_zugeordnet"] == 2
    assert ergebnis["strategien"] == []
    assert ergebnis["heatmap"]["werte"] == []
    assert ergebnis["loop"][0]["status"] == "ok"
    assert ergebnis["loop"][1]["status"] == "leer"
    assert "keiner aktiven Strategie zugeordnet" in ergebnis["hinweis"]
    assert _anzahl(pfad, "strategie_gewichte") == 0
    assert _anzahl(pfad, "lern_laeufe") == 0


def test_teilweise_zugeordnete_trades_nutzen_nur_zugeordnete(tmp_path):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "ema_cross|fast=10,slow=100")
    echte = [_echter_trade(1, "US500", 100.0), _echter_trade(2, "GBPUSD", -20.0)]

    ergebnis = learning.aktualisiere(pfad, mt5_block=_mt5_block(echte))

    assert ergebnis["data_state"] == "live"
    assert ergebnis["echte_trades"]["anzahl"] == 2
    assert ergebnis["echte_trades"]["zugeordnet"] == 1
    assert ergebnis["echte_trades"]["nicht_zugeordnet"] == 1
    assert [s["strategie"] for s in ergebnis["strategien"]] == ["ema_cross"]
    assert ergebnis["strategien"][0]["trades"] == 1
    assert ergebnis["strategien"][0]["netto_summe"] == 100.0
    assert ergebnis["heatmap"]["symbole"] == ["US500"]
    assert _anzahl(pfad, "strategie_gewichte") == 1


@pytest.mark.parametrize(
    "block, status",
    [
        (_mt5_block([], ok=False, fehler="MT5-Terminal nicht erreichbar"), "nicht_verfuegbar"),
        (_mt5_block([_echter_trade(1, "US500", 10.0)], demo=False), "kein_demo_konto"),
        (_mt5_block([_echter_trade(1, "US500", 10.0)], konto_id=111), "konto_abweichung"),
        (_mt5_block([_echter_trade(1, "US500", 10.0)], trades_fehler="Historie kaputt"), "nicht_verfuegbar"),
    ],
)
def test_kaputte_oder_fremde_mt5_quelle_erfindet_keine_gewichte(tmp_path, block, status):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "ema_cross|fast=10,slow=100")
    _validierung(pfad, "ema_cross", "bestanden", 2.0)

    ergebnis = learning.aktualisiere(pfad, mt5_block=block)

    assert ergebnis["data_state"] == "empty"
    assert ergebnis["echte_trades"]["status"] == status
    assert ergebnis["strategien"] == []
    assert ergebnis["heatmap"]["werte"] == []
    assert ergebnis["echte_trades"]["fehler"]
    assert "Grundlage" in ergebnis["hinweis"]
    assert _anzahl(pfad, "strategie_gewichte") == 0
    assert _anzahl(pfad, "lern_laeufe") == 0


def test_aktualisiere_ohne_mt5_aendert_gespeicherte_gewichte_nicht(tmp_path):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "ema_cross|fast=10,slow=100")
    echte = [_echter_trade(1 + i, "US500", 100.0) for i in range(6)]
    learning.aktualisiere(pfad, mt5_block=_mt5_block(echte))
    vorher = learning.gewichte(pfad)

    ohne_block = learning.aktualisiere(pfad)

    assert ohne_block["data_state"] == "empty"
    assert ohne_block["strategien"] == []
    assert learning.gewichte(pfad) == vorher
    assert _anzahl(pfad, "strategie_gewichte") == 1
    assert _anzahl(pfad, "lern_laeufe") == 1
    assert ohne_block["wirkung"]["gewichte_gespeichert"] == 1


def test_zuordnung_ignoriert_trades_vor_auswahlzeit(tmp_path):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "ema_cross|fast=10,slow=100")
    frueh = _echter_trade(
        1, "US500", 100.0, geschlossen="2026-11-08T16:00:00+00:00"
    )
    spaet = _echter_trade(
        2, "US500", 100.0, geschlossen="2026-11-08T16:30:29+00:00"
    )

    ergebnis = learning.berechne(pfad, mt5_block=_mt5_block([frueh, spaet]))

    assert ergebnis["echte_trades"]["anzahl"] == 2
    assert ergebnis["echte_trades"]["zugeordnet"] == 1
    assert [s["strategie"] for s in ergebnis["strategien"]] == ["ema_cross"]
    assert ergebnis["strategien"][0]["trades"] == 1
    assert ergebnis["strategien"][0]["netto_summe"] == 100.0


def test_speichern_merkt_paper_stand_und_misst_nachher(tmp_path):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "ema_cross|fast=10,slow=100")
    _validierung(pfad, "ema_cross", "bestanden", 2.0)
    with sqlite3.connect(pfad) as conn:
        conn.execute(
            "INSERT INTO konto(zeit, equity, cash, positionen, hoechststand)"
            " VALUES (?, ?, ?, 0, ?)",
            ("2027-01-01T00:00:00+00:00", 100000.0, 100000.0, 100000.0),
        )
    echte = [_echter_trade(1 + i, "US500", 100.0) for i in range(6)]

    ergebnis = learning.aktualisiere(pfad, mt5_block=_mt5_block(echte))

    assert ergebnis["speicherstand"]["aktuell"] is True
    assert ergebnis["wirkung"]["nachher"]["verfuegbar"] is False
    with sqlite3.connect(pfad) as conn:
        validierungen = conn.execute(
            "SELECT validierungen FROM lern_laeufe"
        ).fetchone()[0]
        basis = json.loads(conn.execute(
            "SELECT wert FROM zustand WHERE schluessel='loop_vorher'"
        ).fetchone()[0])
    assert validierungen == 0
    assert basis["equity"] == 100000.0
    assert basis["entscheide"] == 0

    with sqlite3.connect(pfad) as conn:
        conn.execute(
            "INSERT INTO konto(zeit, equity, cash, positionen, hoechststand)"
            " VALUES (?, ?, ?, 0, ?)",
            ("2027-01-02T00:00:00+00:00", 100200.0, 100200.0, 100000.0),
        )
        conn.execute(
            "INSERT INTO entscheide(zeit, symbol, aktion, menge, kurs, strategie,"
            " status, genehmigt, gruende) VALUES (?, 'US500', 'kaufen', 1, 100,"
            " 'ema_cross', 'ausgeführt (Paper)', 1, '[]')",
            ("2027-01-02T00:00:00+00:00",),
        )

    danach = learning.lade(pfad, mt5_block=_mt5_block(echte))
    nachher = danach["wirkung"]["nachher"]

    assert nachher["verfuegbar"] is True
    assert nachher["basis_equity"] == 100000.0
    assert nachher["aktuell"] == 100200.0
    assert nachher["netto"] == 200.0
    assert nachher["rendite_pct"] == 0.2
    assert nachher["entscheide"] == 1
    assert nachher["gespeichert_at"]
    assert danach["speicherstand"]["aktuell"] is True

    with sqlite3.connect(pfad) as conn:
        conn.execute("UPDATE strategie_gewichte SET gewicht = 0.5")
    geaendert = learning.berechne(pfad, mt5_block=_mt5_block(echte))
    assert geaendert["speicherstand"]["aktuell"] is False
    assert geaendert["strategien"][0]["gewicht"] == 1.0


def test_verlauf_ist_nach_zeit_und_id_sortiert(tmp_path):
    """Der Backend-Verlauf ist eine deterministische SQLite-Zeitreihe."""
    pfad = _db(tmp_path)
    vid = _validierung(pfad, "gut", "bestanden", 2.0)
    _trade(pfad, vid, 10.0, 1.0, zeit="2026-01-03")
    _trade(pfad, vid, -5.0, -1.0, zeit="2026-01-01")
    _trade(pfad, vid, 2.0, 0.2, zeit="2026-01-03")

    ergebnis = learning.berechne(pfad, mt5_block=_mt5_block([]))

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

    ergebnis = learning.berechne(pfad, mt5_block=_mt5_block([]))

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

    ergebnis = learning.berechne(pfad, mt5_block=_mt5_block([]))

    assert ergebnis["quellen"]["trades"] == anzahl
    assert len(ergebnis["verlauf"]) == cap
    assert ergebnis["verlauf"][0]["netto"] == 6.0
    assert ergebnis["verlauf"][-1]["netto"] == float(anzahl)
    assert ergebnis["verlauf"][-1]["kumuliert"] == round(anzahl * (anzahl + 1) / 2, 2)


def test_ohne_eintrag_gilt_mittleres_gewicht_nicht_1_0(tmp_path):
    pfad = _db(tmp_path)
    _auswahl(pfad, "US500", "gut|1")
    _auswahl(pfad, "EURUSD", "schlecht|1")
    echte = [
        _echter_trade(1 + i, "US500", 100.0) for i in range(6)
    ] + [
        _echter_trade(20 + i, "EURUSD", -100.0) for i in range(6)
    ]

    learning.aktualisiere(pfad, mt5_block=_mt5_block(echte))
    gespeichert = learning.gewichte(pfad)
    mittel = sum(gespeichert.values()) / len(gespeichert)

    assert learning.neutralgewicht({}) == 1.0
    assert abs(learning.neutralgewicht(gespeichert) - mittel) < 1e-12
    assert abs(learning.gewicht_fuer(pfad, "neu") - mittel) < 1e-12
    assert learning.gewicht_fuer(pfad, "neu") < learning.gewicht_fuer(pfad, "gut")


def test_richter_allein_ist_keine_grundlage(tmp_path):
    pfad = _db(tmp_path)
    _validierung(pfad, "stark", "bestanden", 2.4)
    _validierung(pfad, "schwach", "abgelehnt", 0.4)

    ergebnis = learning.aktualisiere(pfad, mt5_block=_mt5_block([]))

    assert ergebnis["data_state"] == "empty"
    assert ergebnis["quellen"]["validierungen"] == 2
    assert ergebnis["strategien"] == []
    assert "Grundlage" in ergebnis["hinweis"]
    assert _anzahl(pfad, "strategie_gewichte") == 0
    assert _anzahl(pfad, "lern_laeufe") == 0


def test_learning_api_liefert_und_aktualisiert(tmp_path, monkeypatch):
    pfad = _db(tmp_path)
    gut = _validierung(pfad, "gut", "bestanden", 2.0)
    for _ in range(6):
        _trade(pfad, gut, 100.0, 1.0)
    _abschluss(pfad, "test")
    _auswahl(pfad, "US500", "gut|1")
    echte = [_echter_trade(1 + i, "US500", 100.0) for i in range(6)]
    block = _mt5_block(echte)
    monkeypatch.setenv("ORAKEL_DB_PFAD", str(pfad))

    app = web.create_app(
        "config.toml", hintergrund=False, mt5_leser=lambda _cfg: block
    )
    with TestClient(app) as client:
        antwort = client.get("/api/company/learning")
        assert antwort.status_code == 200
        daten = antwort.json()
        assert daten["ok"] is True
        assert daten["data_state"] == "live"
        assert daten["echte_trades"]["anzahl"] == 6
        assert daten["echte_trades"]["zugeordnet"] == 6
        assert daten["strategien"][0]["strategie"] == "gut"
        assert daten["strategien"][0]["quelle"] == "Echte MT5-Demo-Trades"
        assert daten["hud"]["status"] == "abgeschlossen"
        assert daten["hud"]["trades"] == 6
        assert daten["hud"]["netto_summe"] == 600.0
        assert antwort.headers["cache-control"] == "no-store"

        aktualisiert = client.post("/api/company/learning/refresh")
        assert aktualisiert.status_code == 200
        daten = aktualisiert.json()
        assert daten["strategien"][0]["gewicht"] > 0.0
        assert daten["wirkung"]["gewichte_gespeichert"] == 1
    assert _anzahl(pfad, "strategie_gewichte") == 1
    assert _anzahl(pfad, "lern_laeufe") == 1


def test_learning_api_ohne_echte_trades_speichert_nichts(tmp_path, monkeypatch):
    pfad = _db(tmp_path)
    gut = _validierung(pfad, "gut", "bestanden", 2.0)
    for _ in range(6):
        _trade(pfad, gut, 100.0, 1.0)
    _abschluss(pfad, "test")
    block = _mt5_block([])
    monkeypatch.setenv("ORAKEL_DB_PFAD", str(pfad))

    app = web.create_app(
        "config.toml", hintergrund=False, mt5_leser=lambda _cfg: block
    )
    with TestClient(app) as client:
        antwort = client.get("/api/company/learning")
        assert antwort.status_code == 200
        daten = antwort.json()
        assert daten["data_state"] == "empty"
        assert daten["echte_trades"]["status"] == "leer"
        assert daten["strategien"] == []
        assert daten["hud"]["status"] == "abgeschlossen"

        aktualisiert = client.post("/api/company/learning/refresh")
        assert aktualisiert.status_code == 200
        daten = aktualisiert.json()
        assert daten["data_state"] == "empty"
        assert daten["strategien"] == []
        assert daten["wirkung"]["gewichte_gespeichert"] == 0
    assert _anzahl(pfad, "strategie_gewichte") == 0
    assert _anzahl(pfad, "lern_laeufe") == 0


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

    gelernt = learning.berechne(pfad, mt5_block=_mt5_block([]))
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


@pytest.mark.parametrize("wert", ["kaputt", None, True, float("nan"), float("inf")])
def test_stand_passt_verwirft_ungueltige_gewichte(wert):
    gespeichert = {
        "vorhanden": True,
        "strategien": [{"strategie": "ema_cross", "gewicht": 1.0}],
    }

    aktuell = [{"strategie": "ema_cross", "gewicht": wert}]

    assert learning._stand_passt(aktuell, gespeichert) is False
    assert learning._stand_passt(
        [{"strategie": "ema_cross", "gewicht": 1.0}],
        {**gespeichert, "strategien": [{"strategie": "ema_cross", "gewicht": wert}]},
    ) is False


@pytest.mark.parametrize("wert", ["nan", "inf", "-inf", "kaputt"])
def test_gespeicherter_stand_sichert_ungueltige_gewichte(tmp_path, wert):
    pfad = _db(tmp_path)
    with sqlite3.connect(pfad) as conn:
        # Simuliert einen korrupten Altbestand trotz CHECK-Bedingung im Schema.
        conn.execute("PRAGMA ignore_check_constraints = ON")
        conn.execute(
            "INSERT INTO strategie_gewichte"
            " (strategie, gewicht, trades, berechnet_at)"
            " VALUES ('ema_cross', ?, 1, '2027-01-01T00:00:00+00:00')",
            (wert,),
        )

    stand = learning._gespeicherter_stand(pfad)

    assert stand["strategien"] == [{"strategie": "ema_cross", "gewicht": 0.0}]
