"""Spider-Crawler Schritt 6: stündlicher Lauf in die Tiefe im Dauerbetrieb.

Feste Start-URLs plus neue Spider-Artikel auf Whitelist-Hosts, danach
Weiterleitung. Im Dauerbetrieb nur mit ``[crawler] aktiv = true``. Ohne Internet.
"""
from __future__ import annotations

import pytest

from orakel.betrieb import Betrieb
from orakel.crawler.speicher import Speicher
from orakel.crawler.stuendlich import ZUSTAND, artikel_start_urls, stuendlicher_lauf
from orakel.kern.db import Facts
from tests.test_crawler import Ersatz, db, seiten_abrufe  # noqa: F401 - Fixture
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
    assert zweiter["fortgesetzt"] is False and zweiter["lauf_id"] != ergebnis["lauf_id"], \
        "ein fertiger Lauf wird nicht erneut aufgerollt"


def test_stuendlicher_lauf_setzt_unterbrochenen_lauf_ohne_doppelabruf_fort(db):
    abschnitt = {**ABSCHNITT, "start_urls": [f"{H}/zins", f"{H}/zwei"]}
    seiten = {f"{H}/zins": MAKRO, f"{H}/zwei": "<p>Leitzins</p>"}

    class Unterbrecher(Ersatz):
        def abrufen(self, url, *, annehmen="text/html", nur_text=True):
            if url == f"{H}/zwei":
                raise KeyboardInterrupt
            return super().abrufen(url, annehmen=annehmen, nur_text=nur_text)

    folgen = {url: [_seite(url, html)] for url, html in seiten.items()}
    erster_holer = Unterbrecher(folgen)
    with pytest.raises(KeyboardInterrupt):
        stuendlicher_lauf(dict(abschnitt), db, erster_holer)
    lauf = Speicher(db).letzter_lauf()
    assert lauf is not None and lauf["status"] == "unterbrochen"
    lauf_id = int(lauf["id"])
    assert erster_holer.anfragen.count(f"{H}/zins") == 1

    zweiter_holer = Ersatz(folgen)
    zweiter = stuendlicher_lauf(dict(abschnitt), db, zweiter_holer)
    assert zweiter["lauf_id"] == lauf_id and zweiter["fortgesetzt"] is True
    assert zweiter["status"] == "fertig"
    assert zweiter_holer.anfragen.count(f"{H}/zins") == 0, "fertige Seite wird nicht erneut geholt"
    assert seiten_abrufe(db, lauf_id) == {f"{H}/zins": 1, f"{H}/zwei": 1}


KINDZAEHLUNGEN = {
    "crawler_seiten": "SELECT COUNT(*) FROM crawler_seiten WHERE lauf_id = ?",
    "crawler_kanten": "SELECT COUNT(*) FROM crawler_kanten WHERE lauf_id = ?",
    "crawler_abrufe": "SELECT COUNT(*) FROM crawler_abrufe WHERE lauf_id = ?",
    "crawler_texte": "SELECT COUNT(*) FROM crawler_texte WHERE lauf_id = ?",
    "crawler_zitate": "SELECT COUNT(*) FROM crawler_zitate WHERE lauf_id = ?",
    "crawler_entscheidungen": "SELECT COUNT(*) FROM crawler_entscheidungen WHERE lauf_id = ?",
    "crawler_freigaben": "SELECT COUNT(*) FROM crawler_freigaben WHERE lauf_id = ?",
    "crawler_weiterleitungen": "SELECT COUNT(*) FROM crawler_weiterleitungen WHERE lauf_id = ?",
}


def test_stuendlicher_lauf_begrenzt_laeufe_automatisch(db):
    abschnitt = {**ABSCHNITT, "max_laeufe": 2}
    ids: list[int] = []
    for lauf_nr in range(4):
        holer = Ersatz({f"{H}/zins": [_seite(f"{H}/zins", MAKRO)]})
        ergebnis = stuendlicher_lauf(dict(abschnitt), db, holer)
        ids.append(int(ergebnis["lauf_id"]))
        if lauf_nr == 1:
            assert ergebnis["entfernte_laeufe"] == 0
            with db.conn() as c:
                for tabelle in ("crawler_seiten", "crawler_kanten", "crawler_texte",
                                "crawler_entscheidungen"):
                    assert c.execute(KINDZAEHLUNGEN[tabelle], (ids[0],)).fetchone()[0] > 0, tabelle
        elif lauf_nr >= 2:
            assert ergebnis["entfernte_laeufe"] == 1

    with db.conn() as c:
        vorhanden = [int(r["id"]) for r in c.execute("SELECT id FROM crawler_laeufe ORDER BY id")]
        assert vorhanden == ids[-2:], "nur die zwei neuesten Läufe bleiben"
        for lauf_id in ids[:-2]:
            for tabelle, abfrage in KINDZAEHLUNGEN.items():
                anzahl = c.execute(abfrage, (lauf_id,)).fetchone()[0]
                assert anzahl == 0, f"{tabelle}: {anzahl} alte Zeilen von Lauf {lauf_id}"
        assert c.execute(KINDZAEHLUNGEN["crawler_texte"], (ids[-1],)).fetchone()[0] > 0


def test_betrieb_plant_den_crawler_nur_wenn_aktiv(cfg, db):
    namen = [job.name for job in Betrieb(cfg, db)._job_liste(None)]
    assert "crawler" not in namen
    cfg._d["crawler"] = {**ABSCHNITT, "aktiv": True}
    cfg._d.setdefault("betrieb", {})["crawler_intervall_minuten"] = 60
    (job,) = [j for j in Betrieb(cfg, db)._job_liste(None) if j.name == "crawler"]
    assert job.intervall_sekunden == 3600 and job.ressourcen_intensiv
