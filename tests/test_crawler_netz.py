"""Spider-Crawler Schritt 4: Netz-Snapshot für die Ansicht ``#/spider``.

Der Snapshot kommt nur aus gespeicherten Daten: gleicher Stand → gleicher
Graph, Kanten nur zwischen vorhandenen Knoten, Abrufreihenfolge als ``nr``.
Alles ohne Internet (lokale Test-Website oder Abrufer-Ersatz).
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from orakel import web
from orakel.crawler.lauf import Crawler
from orakel.crawler.netz import netz_snapshot
from orakel.crawler.routing import Regeln
from orakel.kern.db import Facts
from tests.test_crawler import db, einst, site  # noqa: F401 - Fixtures
from tests.test_crawler_routing import START, _ersatz

REGELN = Regeln(stichworte=("Leitzins", "Inflation", "Notenbank"))


def test_ohne_lauf_leerer_snapshot(db):
    snap = netz_snapshot(db)
    assert snap["lauf"] is None and snap["laeufe"] == []
    assert snap["knoten"] == [] and snap["kanten"] == [] and snap["freigaben"] == []


def test_snapshot_eines_laufs_ist_vollstaendig_und_stabil(site, db):
    ergebnis = Crawler(einst(f"{site}/index.html"), db).starten()
    snap = netz_snapshot(db)
    assert snap["lauf"]["id"] == ergebnis.lauf_id and snap["lauf"]["status"] == "fertig"
    assert snap["lauf"]["zaehler"]["abgerufen"] == ergebnis.zaehler["abgerufen"]
    assert [lauf["id"] for lauf in snap["laeufe"]] == [ergebnis.lauf_id]

    ids = [k["id"] for k in snap["knoten"]]
    assert len(ids) == len(set(ids))
    nummern = [k["nr"] for k in snap["knoten"] if k["nr"] is not None]
    assert nummern == list(range(1, len(nummern) + 1)), "Abrufreihenfolge lückenlos"
    assert snap["knoten"][0]["url"].endswith("/index.html") and snap["knoten"][0]["tiefe"] == 0

    vorhanden = set(ids)
    paare = [(k["von"], k["nach"], k["art"]) for k in snap["kanten"]]
    assert paare and len(paare) == len(set(paare)), "Kanten ohne Doppel"
    assert all(von in vorhanden and nach in vorhanden and von != nach
               for von, nach, _ in paare)
    assert not snap["gekuerzt"]
    assert netz_snapshot(db) == snap, "gleicher Stand → gleicher Graph"
    assert netz_snapshot(db, ergebnis.lauf_id) == snap


def test_snapshot_kuerzt_auf_max_knoten(site, db):
    Crawler(einst(f"{site}/index.html"), db).starten()
    snap = netz_snapshot(db, max_knoten=3)
    assert snap["gekuerzt"] and len(snap["knoten"]) == 3
    ids = {k["id"] for k in snap["knoten"]}
    assert all(k["von"] in ids and k["nach"] in ids for k in snap["kanten"])


def test_frontier_daten_entscheidung_und_offene_freigaben(db):
    holer = _ersatz()
    ergebnis = Crawler(einst(START, regeln=REGELN, max_seiten=1), db, holer).starten()
    snap = netz_snapshot(db)
    knoten = {k["url"].rsplit("/", 1)[-1]: k for k in snap["knoten"]}
    assert knoten["start"]["nr"] == 1 and knoten["start"]["daten"] is not None
    assert knoten["leitzins"]["status"] == "wartend" and knoten["leitzins"]["nr"] is None
    assert knoten["leitzins"]["prioritaet"] > 0
    assert {"von": knoten["start"]["id"], "nach": knoten["leitzins"]["id"],
            "art": "link"} in snap["kanten"]
    assert snap["extern"] >= 2, "nicht verfolgte Links (Wetter, Impressum) haben keinen Knoten"
    frage = [f for f in snap["freigaben"] if f["bezug"].endswith("Spezial:Anmelden")]
    assert len(frage) == 1 and frage[0]["gegenstand"] == "link_folgen"
    assert snap["lauf"]["zaehler"]["freigaben_offen"] == len(snap["freigaben"])
    assert snap["regel_version"] == REGELN.regel_version and snap["kalibriert"] is False
    assert snap["lauf"]["id"] == ergebnis.lauf_id


def test_endpoint_liefert_snapshot_und_404_fuer_unbekannten_lauf(cfg, monkeypatch):
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    client = TestClient(web.create_app())
    leer = client.get("/api/spider/crawler")
    assert leer.status_code == 200 and leer.json()["lauf"] is None
    assert leer.headers["cache-control"] == "no-store"
    assert client.get("/api/spider/crawler?lauf=99").status_code == 404

    Crawler(einst(START, regeln=REGELN, max_seiten=1), Facts(cfg.db_pfad), _ersatz()).starten()
    antwort = client.get("/api/spider/crawler")
    assert antwort.status_code == 200
    daten = antwort.json()
    assert daten["lauf"]["status"] == "budget_erreicht" and daten["knoten"]
    assert client.get(f"/api/spider/crawler?lauf={daten['lauf']['id']}").json() == daten
