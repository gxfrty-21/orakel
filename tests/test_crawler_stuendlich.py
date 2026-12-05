"""Spider-Crawler Schritt 6: stündlicher Lauf in die Tiefe im Dauerbetrieb.

Feste Start-URLs plus neue Spider-Artikel auf Whitelist-Hosts, danach
Weiterleitung. Im Dauerbetrieb nur mit ``[crawler] aktiv = true``. Ohne Internet.
"""
from __future__ import annotations

from orakel.betrieb import Betrieb
from orakel.crawler.speicher import Speicher
from orakel.crawler.stuendlich import ZUSTAND, artikel_start_urls, stuendlicher_lauf
from orakel.kern.db import Facts
from tests.test_crawler import Ersatz, db  # noqa: F401 - Fixture
from tests.test_crawler_routing import _seite
from tests.test_crawler_weiterleitung import MAKRO

H = "http://h.example"
ABSCHNITT = {"start_urls": [f"{H}/zins"], "host_whitelist": ["h.example"], "max_tiefe": 0,
             "min_abstand_sekunden": 0, "backoff_sekunden": 0,
             "routing": {"stichworte": ["Leitzins", "Inflation", "Notenbank"]}}


def _artikel(db: Facts, url: str, titel: str) -> int:
    aid = db.artikel_speichern("Test", "nachrichten", titel, url, None, "", 0.8, [], titel)
    assert aid
    return aid


def test_artikel_start_urls_nur_neue_auf_der_whitelist(db):
    a = _artikel(db, f"{H}/a", "A")
    _artikel(db, "https://fremd.example/b", "B")
    c = _artikel(db, f"{H}/c", "C")
    erlaubt = lambda host: host == "h.example"  # noqa: E731
    assert artikel_start_urls(db, erlaubt, 0) == ([f"{H}/a", f"{H}/c"], c)
    assert artikel_start_urls(db, erlaubt, a) == ([f"{H}/c"], c)
    assert artikel_start_urls(db, erlaubt, c) == ([], c)
    assert artikel_start_urls(db, erlaubt, 0, limit=1) == ([f"{H}/c"], c), "neueste zuerst behalten"


def test_stuendlicher_lauf_startet_bei_neuen_artikeln_und_leitet_weiter(db):
    _artikel(db, f"{H}/neu", "Neue Meldung")
    seiten = {f"{H}/zins": MAKRO, f"{H}/neu": "<p>Leitzins</p>"}
    holer = Ersatz({url: [_seite(url, html)] for url, html in seiten.items()})
    ergebnis = stuendlicher_lauf(dict(ABSCHNITT), db, holer)
    assert ergebnis["start_urls"] == 2 and ergebnis["aus_artikeln"] == 1
    assert ergebnis["abgerufen"] == 2 and ergebnis["fehler"] == 0
    assert ergebnis["weitergeleitet"] == 1 and ergebnis["kennungen"][0].startswith("WL-")
    geholt = {s["url"] for s in Speicher(db).seiten(ergebnis["lauf_id"])}
    assert geholt == {f"{H}/zins", f"{H}/neu"}
    assert db.zustand(ZUSTAND) >= 1

    holer = Ersatz({f"{H}/zins": [_seite(f"{H}/zins", MAKRO)]})
    zweiter = stuendlicher_lauf(dict(ABSCHNITT), db, holer)
    assert zweiter["aus_artikeln"] == 0, "derselbe Artikel ist nicht noch einmal Start-URL"
    assert zweiter["weitergeleitet"] == 0, "unveränderter Text geht nicht noch einmal hinaus"


def test_betrieb_plant_den_crawler_nur_wenn_aktiv(cfg, db):
    namen = [job.name for job in Betrieb(cfg, db)._job_liste(None)]
    assert "crawler" not in namen
    cfg._d["crawler"] = {**ABSCHNITT, "aktiv": True}
    cfg._d.setdefault("betrieb", {})["crawler_intervall_minuten"] = 60
    (job,) = [j for j in Betrieb(cfg, db)._job_liste(None) if j.name == "crawler"]
    assert job.intervall_sekunden == 3600 and job.ressourcen_intensiv
