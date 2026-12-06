"""Schritt 7: Veröffentlichungstermine – Feeds genau zum Termin abfragen.

iCal lesen (Zeitzonen, Faltung, Escapes), täglich laden (robots.txt, Fenster,
Aktualisierung), zum Termin gezielt abfragen (Verzögerung, Abstand, Fenster).
Alles ohne Internet.
"""
from __future__ import annotations

import io
import sqlite3
import urllib.error
from datetime import datetime, timedelta, timezone

import pytest

from orakel.betrieb import Betrieb
from orakel.kern.db import Facts
from orakel.knowledge import Vault
from orakel.spider import Spider
from orakel.termine import Kalender, abarbeiten, ics_lesen, kalender_aus_config, laden, naechste
from tests.test_crawler import db  # noqa: F401 - Fixture
from tests.test_spider import RSS

UTC = timezone.utc
ICS = """BEGIN:VCALENDAR\r
BEGIN:VEVENT\r
UID:snb-1\r
SUMMARY:Geldpolitische Lagebeurteilung\\, Medienmitteilung\r
DTSTART;TZID=Europe/Zurich:20261210T093000\r
END:VEVENT\r
BEGIN:VEVENT\r
UID:bls-1\r
SUMMARY:Consumer Price\r
 Index\r
DTSTART;TZID=US-Eastern:20261210T083000\r
END:VEVENT\r
BEGIN:VEVENT\r
SUMMARY:BEA ohne UID\r
DTSTART;VALUE=DATE-TIME:20261218T133000Z\r
END:VEVENT\r
BEGIN:VEVENT\r
UID:ganztag\r
SUMMARY:Feiertag\r
DTSTART;VALUE=DATE:20261225\r
END:VEVENT\r
BEGIN:VEVENT\r
UID:schwebend\r
SUMMARY:Ohne Zone\r
DTSTART:20261211T100000\r
END:VEVENT\r
END:VCALENDAR\r
"""


def test_ics_lesen_rechnet_zeitzonen_nach_utc_und_laesst_unklares_weg():
    termine = {t.titel: t for t in ics_lesen(ICS)}
    assert set(termine) == {"Geldpolitische Lagebeurteilung, Medienmitteilung",
                            "Consumer PriceIndex", "BEA ohne UID"}
    snb = termine["Geldpolitische Lagebeurteilung, Medienmitteilung"]
    assert snb.uid == "snb-1" and snb.zeitpunkt == datetime(2026, 12, 10, 8, 30, tzinfo=UTC)
    assert termine["Consumer PriceIndex"].zeitpunkt == datetime(2026, 12, 10, 13, 30, tzinfo=UTC)
    bea = termine["BEA ohne UID"]
    assert bea.zeitpunkt == datetime(2026, 12, 18, 13, 30, tzinfo=UTC) and len(bea.uid) == 24
    assert ics_lesen(ICS)[2].uid == bea.uid, "Ersatz-UID ist stabil"


def test_kalender_aus_config_prueft_pflichtfelder():
    k = kalender_aus_config({"kalender": [{"quelle": "bls", "url": "https://x.example/a.ics",
                                           "feeds": ["https://x.example/f.rss"]}]})
    assert k == [Kalender("bls", "https://x.example/a.ics", ("https://x.example/f.rss",))]
    for falsch in ({"quelle": "", "url": "https://x/a.ics", "feeds": ["f"]},
                   {"quelle": "a", "url": "http://x/a.ics", "feeds": ["f"]},
                   {"quelle": "a", "url": "https://x/a.ics", "feeds": []}):
        with pytest.raises(ValueError, match="termine.kalender"):
            kalender_aus_config({"kalender": [falsch]})


def _http_fehler(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", code, "x", {}, io.BytesIO())  # type: ignore[arg-type]


def test_laden_speichert_im_fenster_aktualisiert_und_respektiert_robots(db):
    jetzt = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    robots = {"a.example": b"User-agent: *\nDisallow:", "b.example": b"User-agent: *\nDisallow: /",
              "c.example": _http_fehler(404), "d.example": _http_fehler(403)}

    def abrufer(url: str) -> bytes:
        host = url.split("/")[2]
        if url.endswith("/robots.txt"):
            antwort = robots[host]
            if isinstance(antwort, Exception):
                raise antwort
            return antwort
        if host == "c.example":
            raise OSError("Verbindung abgebrochen")
        return ICS.encode()

    kalender = [Kalender(q, f"https://{q}.example/k.ics", ("f",)) for q in "abcd"]
    ergebnis = laden(db, kalender, abrufer, jetzt)
    assert ergebnis["termine"] == 3, "nur a: b und d gesperrt, c nicht erreichbar"
    assert [f.split(":")[0] for f in ergebnis["fehler"]] == ["b", "c", "d"]
    assert [t["titel"] for t in naechste(db, jetzt_utc=jetzt)][0].startswith("Geldpolitische")

    verschoben = ICS.replace("20261210T093000", "20261210T103000")
    laden(db, [kalender[0]], lambda u: robots["a.example"] if u.endswith("robots.txt")
          else verschoben.encode(), jetzt)
    assert naechste(db, jetzt_utc=jetzt)[0]["zeitpunkt"] == "2026-12-10T09:30:00+00:00"
    assert laden(db, [kalender[0]], abrufer, jetzt + timedelta(days=90))["termine"] == 0, \
        "nur Termine von gestern bis 60 Tage voraus"


def _termin(db: Facts, zeit: datetime, quelle: str = "bls") -> None:
    with db.conn() as c:
        c.execute("INSERT INTO veroeffentlichungstermine(quelle, uid, titel, zeitpunkt, geladen_am)"
                  " VALUES (?, ?, ?, ?, '')", (quelle, f"{quelle}-{zeit.isoformat()}",
                                                f"{quelle} Termin", zeit.isoformat(timespec="seconds")))


def _zeilen(db: Facts) -> list[dict]:
    with db.conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM veroeffentlichungstermine ORDER BY id")]


def test_abarbeiten_fragt_zum_termin_bis_neue_meldung_da_ist(db):
    termin = datetime(2026, 12, 10, 13, 30, tzinfo=UTC)
    _termin(db, termin)
    kalender = [Kalender("bls", "https://bls/k.ics", ("https://bls/feed.rss",))]
    aufrufe: list[list[str]] = []
    antworten = [{"neu": 0, "neue_ids": []}, {"neu": 2, "neue_ids": [7, 8]}]

    def spider(feeds: list[str]) -> dict:
        aufrufe.append(feeds)
        return antworten[len(aufrufe) - 1]

    def lauf(sekunden: int) -> dict:
        return abarbeiten(db, kalender, spider, jetzt_utc=termin + timedelta(seconds=sekunden))

    assert lauf(30)["faellig"] == 0, "vor Termin + Verzögerung nichts"
    assert lauf(60)["faellig"] == 1 and aufrufe == [["https://bls/feed.rss"]]
    assert _zeilen(db)[0]["versuche"] == 1 and _zeilen(db)[0]["erledigt_am"] is None
    assert lauf(120)["faellig"] == 0, "erst nach dem Abstand erneut"
    ergebnis = lauf(180)
    assert ergebnis["neue_ids"] == [7, 8] and ergebnis["erledigt"] == ["bls Termin"]
    zeile = _zeilen(db)[0]
    assert zeile["versuche"] == 2 and zeile["erledigt_am"] and zeile["ergebnis"] == "2 neue Meldung(en)"
    assert lauf(400)["faellig"] == 0 and len(aufrufe) == 2


def test_abarbeiten_schliesst_nach_dem_fenster_ab(db):
    termin = datetime(2026, 12, 10, 13, 30, tzinfo=UTC)
    _termin(db, termin, "bls")
    _termin(db, termin, "snb")
    kalender = [Kalender("bls", "https://bls/k.ics", ("f",)), Kalender("snb", "https://s/k", ("g",))]
    abarbeiten(db, kalender, lambda feeds: {"neu": 0} if feeds == ["f"] else {"neu": 0},
               jetzt_utc=termin + timedelta(minutes=2))
    with db.conn() as c:
        c.execute("UPDATE veroeffentlichungstermine SET versuche = 0, letzter_versuch = NULL"
                  " WHERE quelle = 'snb'")
    abarbeiten(db, kalender, lambda feeds: pytest.fail("nicht mehr fragen"),
               jetzt_utc=termin + timedelta(minutes=31))
    ergebnisse = {z["quelle"]: z["ergebnis"] for z in _zeilen(db)}
    assert ergebnisse == {"bls": "keine neue Meldung im Fenster",
                          "snb": "verpasst (Betrieb lief nicht)"}


def test_spider_teillauf_nur_gewaehlte_feeds_ohne_uebersicht_zu_ueberschreiben(cfg):
    db = Facts(cfg.db_pfad)
    abgerufen: list[str] = []

    def abrufer(url: str, timeout: int, ua: str) -> bytes:
        abgerufen.append(url)
        return RSS

    spider = Spider(cfg, db, Vault(cfg.vault_ordner), abrufer=abrufer, schlaf=lambda s: None)
    spider.s["quelle"] = [{"name": "A", "url": "https://a.example/f.rss", "typ": "notenbank", "gewicht": 0.9},
                          {"name": "B", "url": "https://b.example/f.rss", "typ": "notenbank",
                           "gewicht": 0.9}]
    db.zustand_setzen("spider_quellen_status", {"quellen": "voller Lauf"})
    ergebnis = spider.lauf(nur_urls=["https://b.example/f.rss"])
    assert ergebnis["quellen"] == 1 and ergebnis["neu"] == 2
    assert not [u for u in abgerufen if "a.example" in u]
    assert db.zustand("spider_quellen_status") == {"quellen": "voller Lauf"}
    assert db.zustand("spider_termin_lauf")["neu"] == 2


def test_betrieb_plant_termine_nur_wenn_aktiv(cfg, db):
    assert not {"termine", "termine_laden"} & {j.name for j in Betrieb(cfg, db)._job_liste(None)}
    cfg._d["termine"] = {"aktiv": True, "laden_stunden": 24, "kalender": []}
    jobs = {j.name: j for j in Betrieb(cfg, db)._job_liste(None)}
    assert jobs["termine_laden"].intervall_sekunden == 86400
    assert jobs["termine"].intervall_sekunden == 0
    namen = list(jobs)
    assert namen.index("termine") < namen.index("intel"), "neue Meldungen im selben Takt weiter"


def test_migration_0013_rueckweg(tmp_path):
    from orakel.kern import migrationen

    pfad = tmp_path / "rueckweg13.db"
    migrationen.anwenden(pfad)
    erwartet = [m.nummer for m in migrationen.dateien() if m.nummer > 12][::-1]
    assert migrationen.zurueckrollen(pfad, bis=12)["zurueckgerollt"] == erwartet
    c = sqlite3.connect(pfad)
    try:
        tabellen = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        c.close()
    assert "veroeffentlichungstermine" not in tabellen and "crawler_weiterleitungen" in tabellen
    migrationen.anwenden(pfad)
