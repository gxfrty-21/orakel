from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pandas as pd

from orakel.betrieb import betrieb_health, betrieb_status
from orakel.datenakte import erstelle_datenakte
from orakel.intel import IntelNetz
from orakel.kern.db import Facts
from orakel.kern.paper import tick
from orakel.knowledge import Vault
from orakel.latenz import MAX_ZEILEN, STUFEN, perzentile, uebersicht
from orakel.spider import Spider

RSS = b"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel>
<item>
  <title>EZB laesst Leitzins unveraendert</title>
  <link>https://www.ecb.europa.eu/press/pr/date/2025/html/x.de.html</link>
  <description>&lt;p&gt;Die Europaeische Zentralbank hat den Leitzins am Donnerstag unveraendert gelassen.
  Analysten rechneten mit einer Senkung um 25 Basispunkte. Der Euro reagierte kaum.&lt;/p&gt;</description>
  <pubDate>Mon, 03 Nov 2025 10:00:00 GMT</pubDate>
</item>
<item>
  <title>Gold erreicht neues Hoch</title>
  <link>https://example.com/gold</link>
  <description>Goldpreis steigt um 2 Prozent.</description>
</item>
</channel></rss>"""


def _utc(vor_ms: float = 0.0) -> str:
    zeit = datetime.now(timezone.utc) - timedelta(milliseconds=vor_ms)
    return zeit.isoformat(timespec="microseconds")


def _artikel(db: Facts, titel: str, url: str, abgerufen_am: str | None = None) -> int:
    aid = db.artikel_speichern(
        "Testquelle", "notenbank", titel, url,
        "Mon, 03 Nov 2025 10:00:00 GMT",
        "Die Europäische Zentralbank liess den Leitzins unverändert.",
        0.8, ["EURUSD"], titel, abgerufen_am=abgerufen_am,
    )
    assert aid
    return int(aid)


def _steigende_kerzen(n: int = 400, start: float = 100.0) -> pd.DataFrame:
    ts = pd.date_range(end=pd.Timestamp.now(tz="UTC").floor("15min"),
                       periods=n, freq="15min", tz="UTC")
    close = [start * (1.0008 ** i) for i in range(n)]
    return pd.DataFrame({
        "ts": ts,
        "open": [c * 0.9998 for c in close],
        "high": [c * 1.0015 for c in close],
        "low": [c * 0.9985 for c in close],
        "close": close,
        "volume": [100.0] * n,
    })


def _paper_aufbau(cfg) -> Facts:
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern("TEST", "M15", _steigende_kerzen().to_dict("records"))
    erstelle_datenakte(db, cfg, "TEST", "M15")
    vid = db.validierung_speichern(
        "TEST", "ema_cross", "ema_cross|fast=10,slow=50", {"fast": 10, "slow": 50},
        "bestanden", "Test",
        {"out_of_sample": {"profit_factor": 1.4}, "gruende": []},
        lauf="L1",
    )
    db.zustand_setzen("letzter_lauf_id", "L1")
    db.auswahl_setzen("TEST", "ema_cross|fast=10,slow=50", vid)
    return db


def test_migration_legt_latenztabelle_und_abrufspalte_an(cfg):
    db = Facts(cfg.db_pfad)
    with db.conn() as c:
        tabelle = c.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='latenz_messungen'"
        ).fetchone()
        spalten = {r["name"] for r in c.execute("PRAGMA table_info(artikel)")}
    assert tabelle is not None
    assert "abgerufen_am" in spalten


def test_perzentile_sind_nearest_rank_und_erfinden_keine_null():
    werte = perzentile(range(1, 101))
    assert werte == {
        "anzahl": 100, "p50_ms": 50.0, "p95_ms": 95.0,
        "min_ms": 1.0, "max_ms": 100.0,
    }
    leer = perzentile([])
    assert leer == {"anzahl": 0, "p50_ms": None, "p95_ms": None,
                    "min_ms": None, "max_ms": None}


def test_stufen_und_ketten_kommen_aus_echten_zeilen(cfg):
    db = Facts(cfg.db_pfad)
    abruf = _utc(vor_ms=2000)
    aid = _artikel(db, "EZB Meldung", "https://a.example/1", abgerufen_am=abruf)
    kennung = "WL-20261206-0001"
    db.intel_weiterleitung_speichern(
        kennung, "B:Test", "Labor", "1 Meldung", {"artikel": [aid]},
    )
    db.latenz_speichern("artikel_abruf", 120.0, bezug="Testquelle")
    db.latenz_speichern(
        "intel_weiterleitung", 2.5, bezug=kennung,
        details={"herkunft": "rss", "artikel": 1},
    )
    t0 = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.latenz_speichern(
        "paper_entscheidung", 30.0, bezug="TEST", spur="paper-1",
        details={"aktion": "kaufen"}, ende=t0,
    )
    db.latenz_speichern(
        "paper_order", 5.0, bezug="TEST", spur="paper-1",
        details={"aktion": "kaufen"}, ende=t0 + timedelta(milliseconds=50),
    )

    daten = uebersicht(db, stunden=1)

    stufen = {s["stufe"]: s for s in daten["stufen"]}
    assert set(stufen) == {name for name, _ in STUFEN}
    assert stufen["artikel_abruf"]["p50_ms"] == 120.0
    assert stufen["intel_weiterleitung"]["p95_ms"] == 2.5
    assert stufen["paper_entscheidung"]["anzahl"] == 1
    assert stufen["paper_order"]["p50_ms"] == 5.0

    assert daten["messungen"] == 4
    assert daten["anzahl_gesamt"] == 4
    assert daten["gekuerzt"] is False

    ketten = {k["name"]: k for k in daten["ketten"]}
    assert ketten["abruf_weiterleitung"]["anzahl"] == 1
    assert 1800.0 <= ketten["abruf_weiterleitung"]["p50_ms"] <= 2600.0
    assert ketten["paper_entscheidung_order"]["anzahl"] == 1
    # Order-Ende minus Entscheidungsbeginn: 30 ms Entscheidung + 50 ms Lücke.
    assert ketten["paper_entscheidung_order"]["p50_ms"] == 80.0
    assert ketten["paper_entscheidung_order"]["grundlage"] == (
        "Paper: Order-Ende minus Entscheidungsbeginn")
    # Die Kette Artikel -> Paper wird nicht behauptet.
    assert ketten["artikel_order"]["messbar"] is False
    assert ketten["artikel_order"]["p50_ms"] is None


def test_spider_schreibt_abrufstufe_und_artikelzeit(cfg):
    db = Facts(cfg.db_pfad)
    spider = Spider(cfg, db, Vault(cfg.vault_ordner),
                    abrufer=lambda url, t, ua: RSS, schlaf=lambda s: None)

    ergebnis = spider.lauf()

    assert ergebnis["neu"] == 2
    artikel = db.artikel(10)
    assert len(artikel) == 2
    assert all(a["abgerufen_am"] for a in artikel)
    abrufe = [z for z in db.latenzen() if z["stufe"] == "artikel_abruf"]
    assert len(abrufe) == 1
    assert abrufe[0]["bezug"] == "Testquelle"
    assert abrufe[0]["details"]["art"] == "feed"
    assert abrufe[0]["details"]["gelesen"] == 2
    assert abrufe[0]["dauer_ms"] >= 0
    assert abrufe[0]["ende"] >= abrufe[0]["beginn"]


def test_intel_weiterleitung_schreibt_stufe_mit_kennung(cfg):
    netz = IntelNetz(cfg, Facts(cfg.db_pfad), Vault(cfg.vault_ordner))

    kennung = netz.weiterleiten("Labor", "Neue Strategieidee", {"artikel": [1, 2]})

    zeilen = netz.db.latenzen()
    assert len(zeilen) == 1
    assert zeilen[0]["stufe"] == "intel_weiterleitung"
    assert zeilen[0]["bezug"] == kennung
    assert zeilen[0]["details"]["herkunft"] == "rss"
    assert zeilen[0]["details"]["artikel"] == 2
    assert zeilen[0]["ende"] >= zeilen[0]["beginn"]


def test_paper_tick_schreibt_entscheidung_und_order(cfg):
    db = _paper_aufbau(cfg)

    ergebnis = tick(cfg, db)

    assert ergebnis["konto"]["positionen"] == 1
    assert len(db.positionen()) == 1
    zeilen = db.latenzen()
    entscheidung = [z for z in zeilen if z["stufe"] == "paper_entscheidung"]
    order = [z for z in zeilen if z["stufe"] == "paper_order"]
    assert len(entscheidung) == 1
    assert len(order) == 1
    assert entscheidung[0]["details"]["aktion"] == "kaufen"
    assert order[0]["details"]["aktion"] == "kaufen"
    assert entscheidung[0]["spur"] == order[0]["spur"]
    assert order[0]["dauer_ms"] >= 0
    # Beide Stufen stempeln mit der Systemuhr. Ein NTP-Sprung kann den
    # Order-Start um wenige Millisekunden vor das Entscheidungsende legen,
    # obwohl der Aufruf sequenziell ist; die fachliche Reihenfolge prüft die
    # gemeinsame Spur. Die Toleranz deckt nur diese Uhrkorrektur ab.
    order_beginn = datetime.fromisoformat(order[0]["beginn"])
    entscheidung_ende = datetime.fromisoformat(entscheidung[0]["ende"])
    assert order_beginn >= entscheidung_ende - timedelta(milliseconds=100)
    assert order[0]["ende"] >= order[0]["beginn"]

    ketten = {k["name"]: k for k in uebersicht(db)["ketten"]}
    assert ketten["paper_entscheidung_order"]["anzahl"] == 1
    assert ketten["paper_entscheidung_order"]["p50_ms"] is not None


def test_betrieb_status_und_health_enthalten_latenz(cfg):
    db = Facts(cfg.db_pfad)
    db.latenz_speichern("paper_order", 12.0, bezug="TEST")

    status = betrieb_status(cfg, db)
    health = betrieb_health(cfg, db)

    assert set(s["stufe"] for s in status["latenz"]["stufen"]) == {
        name for name, _ in STUFEN
    }
    order = next(s for s in health["latenz"]["stufen"] if s["stufe"] == "paper_order")
    assert order == {"stufe": "paper_order", "anzahl": 1, "p50_ms": 12.0, "p95_ms": 12.0}
    assert "ketten" not in health["latenz"]
    assert health["latenz"]["gekuerzt"] is False
    assert len(status["latenz"]["ketten"]) == 4


def test_uebersicht_markiert_gekuerzte_messreihe(cfg):
    db = Facts(cfg.db_pfad)
    for i in range(5):
        db.latenz_speichern("paper_order", float(i))

    daten = uebersicht(db, stunden=1, max_zeilen=2)

    assert daten["messungen"] == 2
    assert daten["anzahl_gesamt"] == 5
    assert daten["gekuerzt"] is True
    assert daten["max_zeilen"] == 2


def test_artikel_abrufzeiten_liest_mehr_als_die_sqlite_grenze(cfg):
    """40.000 IDs sprengen eine einzelne IN-Liste; die Blöcke lesen sie leer."""
    db = Facts(cfg.db_pfad)

    assert db.artikel_abrufzeiten(range(40_000)) == {}


def test_kaputte_rss_kette_laesst_stufen_sichtbar(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    db.intel_weiterleitung_speichern(
        "WL-TEST", "B:Test", "Labor", "Test", {"artikel": [1]},
    )
    db.latenz_speichern("artikel_abruf", 10.0, bezug="Testquelle")
    db.latenz_speichern(
        "intel_weiterleitung", 1.0, bezug="WL-TEST",
        details={"herkunft": "rss", "artikel": 1},
    )

    def kaputt(ids):
        raise RuntimeError("Abrufzeiten nicht lesbar")

    monkeypatch.setattr(db, "artikel_abrufzeiten", kaputt)
    daten = uebersicht(db, stunden=1)

    stufen = {s["stufe"]: s for s in daten["stufen"]}
    assert stufen["artikel_abruf"]["anzahl"] == 1
    ketten = {k["name"]: k for k in daten["ketten"]}
    assert ketten["abruf_weiterleitung"]["anzahl"] == 0
    assert "Abrufzeiten nicht lesbar" in ketten["abruf_weiterleitung"]["grundlage"]


def test_latenz_trim_behaelt_nur_die_neuesten(cfg):
    db = Facts(cfg.db_pfad)
    for i in range(120):
        db.latenz_speichern("paper_order", float(i))
    assert db.latenz_trim(max_zeilen=100) == 20
    assert len(db.latenzen(limit=MAX_ZEILEN)) == 100
    # Die neuesten Messungen bleiben erhalten.
    assert db.latenzen(limit=1)[0]["dauer_ms"] == 119.0


def test_weiterleitung_ohne_artikel_bleibt_messbar(cfg):
    """Direkte Weiterleitungen ohne Artikelbezug erzeugen keine erfundene Kette."""
    db = Facts(cfg.db_pfad)
    netz = IntelNetz(cfg, db, Vault(cfg.vault_ordner))
    kennung = netz.weiterleiten("Labor", "Ohne Artikel", {"artikel": 1})

    zeilen = db.latenzen()
    assert zeilen[0]["bezug"] == kennung
    assert zeilen[0]["details"]["herkunft"] == "rss"
    ketten = {k["name"]: k for k in uebersicht(db)["ketten"]}
    assert ketten["abruf_weiterleitung"]["anzahl"] == 0
    assert ketten["abruf_weiterleitung"]["p50_ms"] is None
    # Keine erfundene Artikel-ID und kein Fehler beim Speichern.
    assert json.loads(db.intel_weiterleitungen(1)[0]["bezug"]) == {"artikel": 1}
