"""Spider-Crawler Schritt 5: Weiterleitung an die Abteilungen.

Weitergeleitet wird nur Entschiedenes (regelbasiert übernommen oder von einem
Menschen freigegeben), je Lauf und Thema einmal, jede Seite höchstens einmal,
über ``intel_weiterleitungen`` wie beim RSS-Spider. Alles ohne Internet.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from orakel import latenz as latenz_modul
from orakel.__main__ import main
from orakel.crawler.lauf import Crawler
from orakel.crawler.netz import netz_snapshot
from orakel.crawler.speicher import Speicher
from orakel.crawler.weiterleitung import ABSENDER, thema_bestimmen, weiterleiten
from orakel.kern.db import Facts
from orakel.latenz import uebersicht
from tests.test_crawler import Ersatz, db, einst  # noqa: F401 - Fixtures
from tests.test_crawler_routing import REGELN, START, _ersatz, _seite

H = "http://h.example"


def _html(titel: str, satz: str, link: str = "") -> str:
    """Reiche Seite: Stichworte in Titel und Text, lang, fünf Zitate → übernehmen."""
    return (f'<html lang="de"><title>{titel}</title><body><main><p>' + satz * 50 + "</p>"
            + "".join(f"<blockquote>Zitat {i} zur Notenbank.</blockquote>" for i in range(5))
            + link + "</main></body></html>")


MAKRO = _html("Leitzins und Inflation", "Die Notenbank hebt den Leitzins, weil die Inflation steigt. ",
              '<p><a href="/risiko">Leitzins und Risiko</a> <a href="/kopie">Leitzins Kopie</a>'
              ' <a href="/kurz">Leitzins kurz</a></p>')
RISIKO = _html("Risiko trotz Leitzins und Inflation",
               "Leitzins, Inflation und Notenbank: Risiko, Drawdown, Volatilität, Absicherung. ")


def _lauf(db: Facts) -> int:
    seiten = {f"{H}/zins": MAKRO, f"{H}/risiko": RISIKO, f"{H}/kopie": MAKRO,
              f"{H}/kurz": "<p>Leitzins</p>"}
    holer = Ersatz({url: [_seite(url, html)] for url, html in seiten.items()})
    return Crawler(einst(f"{H}/zins", regeln=REGELN, max_tiefe=1), db, holer).starten().lauf_id


def _intel(db: Facts) -> list[dict]:
    with db.conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM intel_weiterleitungen ORDER BY id")]


def test_thema_bestimmen_zaehlt_treffer_und_gewichtet_den_titel():
    assert thema_bestimmen("", "") == "allgemein"
    assert thema_bestimmen("Wetter", "Sonne und Regen") == "allgemein"
    assert thema_bestimmen("", "Inflation, Zins und Notenbank; ein Modell") == "makro"
    assert thema_bestimmen("Risiko", "Inflation und Zins") == "risiko", "Titel zählt dreifach"
    assert thema_bestimmen("", "Studie zum Risiko") == "risiko", "Gleichstand: Reihenfolge"


def test_uebernommene_seiten_gehen_je_thema_an_die_abteilung(db):
    lauf_id = _lauf(db)
    seiten = {s["url"].rsplit("/", 1)[-1]: s for s in Speicher(db).seiten(lauf_id)}
    assert seiten["kopie"]["duplikat_von"] == seiten["zins"]["id"]

    ergebnis = weiterleiten(db, lauf_id)
    assert ergebnis["seiten"] == 2 and len(ergebnis["kennungen"]) == 2
    zeilen = {json.loads(z["bezug"])["thema"]: z for z in _intel(db)}
    assert set(zeilen) == {"makro", "risiko"}
    makro, risiko = zeilen["makro"], zeilen["risiko"]
    assert makro["an"] == "Trading Floor" and risiko["an"] == "Risikomanagement"
    assert makro["von"] == ABSENDER and makro["status"] == "neu"
    bezug = json.loads(makro["bezug"])
    assert bezug["urls"] == [f"{H}/zins"] and bezug["quellen"] == ["h.example"]
    assert bezug["herkunft"] == "crawler" and bezug["lauf_id"] == lauf_id
    assert bezug["seiten"] == [seiten["zins"]["id"]] and len(bezug["entscheidungen"]) == 1
    assert makro["kennung"].startswith("WL-") and makro["kennung"] in ergebnis["kennungen"]

    with db.conn() as c:
        protokoll = {r["seite_id"]: dict(r) for r in c.execute("SELECT * FROM crawler_weiterleitungen")}
    assert set(protokoll) == {seiten["zins"]["id"], seiten["risiko"]["id"]}, \
        "weder Duplikat noch verworfene Seite"
    assert protokoll[seiten["zins"]["id"]]["grund"].startswith("regelbasiert übernommen (p 0.9")

    assert weiterleiten(db, lauf_id) == {"lauf_id": lauf_id, "kennungen": [], "seiten": 0}
    assert len(_intel(db)) == 2, "jede Seite höchstens einmal"

    knoten = {k["url"].rsplit("/", 1)[-1]: k for k in netz_snapshot(db)["knoten"]}
    assert knoten["zins"]["weitergeleitet"] == makro["kennung"]
    assert knoten["zins"]["abteilung"] == "Trading Floor"
    assert knoten["kurz"]["weitergeleitet"] is None


def test_weiterleitung_schreibt_echte_latenz_und_crawler_kette(db, monkeypatch):
    staende: list[float] = []
    echt = latenz_modul.abschluss

    def aufzeichnen(start: float):
        staende.append(start)
        return echt(start)

    monkeypatch.setattr(latenz_modul, "abschluss", aufzeichnen)
    lauf_id = _lauf(db)
    ergebnis = weiterleiten(db, lauf_id)
    assert len(ergebnis["kennungen"]) == 2
    # Jede Gruppe hat ihren eigenen Start; kein gemeinsamer Transaktionsstart.
    assert len(staende) == 2
    assert staende[0] != staende[1]

    zeilen = [z for z in db.latenzen() if z["stufe"] == "intel_weiterleitung"]
    assert len(zeilen) == 2
    assert all(z["details"]["herkunft"] == "crawler" for z in zeilen)
    assert all(z["ende"] >= z["beginn"] for z in zeilen)

    ketten = {k["name"]: k for k in uebersicht(db, stunden=1)["ketten"]}
    assert ketten["crawl_weiterleitung"]["anzahl"] == 2
    assert ketten["crawl_weiterleitung"]["p50_ms"] is not None
    assert ketten["crawl_weiterleitung"]["p50_ms"] >= 0


def test_freigabe_entscheidet_ueber_die_weiterleitung(db, tmp_path):
    s = Speicher(db)
    abgelehnt = Crawler(einst(START, regeln=REGELN, max_tiefe=0), db, _ersatz()).starten().lauf_id
    (frage,) = [f for f in s.freigaben(abgelehnt) if f["gegenstand"] == "daten_uebernehmen"]
    assert weiterleiten(db, abgelehnt)["seiten"] == 0, "offene Freigabe bleibt liegen"
    s.freigabe_entscheiden(frage["id"], False, "Gianluca")
    assert weiterleiten(db, abgelehnt)["seiten"] == 0, "Nein wird nicht weitergeleitet"

    # Eigene Datenbank: In derselben würde dieselbe Frage nicht erneut gestellt.
    db = Facts(tmp_path / "zweite.db")
    s = Speicher(db)
    lauf_id = Crawler(einst(START, regeln=REGELN, max_tiefe=0), db, _ersatz()).starten().lauf_id
    (frage,) = [f for f in s.freigaben(lauf_id) if f["gegenstand"] == "daten_uebernehmen"]
    s.freigabe_entscheiden(frage["id"], True, "Gianluca")
    ergebnis = weiterleiten(db, lauf_id)
    assert ergebnis["seiten"] == 1
    with db.conn() as c:
        grund = c.execute("SELECT grund FROM crawler_weiterleitungen WHERE lauf_id = ?",
                          (lauf_id,)).fetchone()[0]
    assert grund == "von Gianluca freigegeben"
    assert json.loads(_intel(db)[-1]["bezug"])["urls"] == [START]


def test_unbekannter_lauf(db):
    with pytest.raises(ValueError, match="gibt es nicht"):
        weiterleiten(db, 99)


def test_kommandozeile_leitet_nach_lauf_und_freigabe_weiter(db, tmp_path, capsys):
    lauf_id = Crawler(einst(START, regeln=REGELN, max_tiefe=0), db, _ersatz()).starten().lauf_id
    konfig = (Path(__file__).parents[1] / "config.toml").read_text(encoding="utf-8")
    konfig = konfig.replace('db_pfad = "orakel.db"', f'db_pfad = "{Path(db.pfad).as_posix()}"', 1)
    pfad = tmp_path / "config.toml"
    pfad.write_text(konfig, encoding="utf-8")
    befehl = ["--config", str(pfad), "crawler"]

    assert main([*befehl, "weiterleiten"]) == 0
    assert "nichts Neues" in capsys.readouterr().out
    (frage,) = [f for f in Speicher(db).freigaben(lauf_id) if f["gegenstand"] == "daten_uebernehmen"]
    assert main([*befehl, "freigabe", "--id", str(frage["id"]), "--antwort", "ja",
                 "--von", "Gianluca"]) == 0
    ausgabe = capsys.readouterr().out
    assert "ja (von Gianluca)" in ausgabe and "Weitergeleitet: 1 Seite(n) in WL-" in ausgabe
    assert main([*befehl, "weiterleiten", "--lauf", str(lauf_id)]) == 0
    assert "nichts Neues" in capsys.readouterr().out


def test_kommandozeile_ohne_lauf(tmp_path, capsys):
    konfig = (Path(__file__).parents[1] / "config.toml").read_text(encoding="utf-8")
    db_pfad = (tmp_path / "leer.db").as_posix()
    pfad = tmp_path / "config.toml"
    pfad.write_text(konfig.replace('db_pfad = "orakel.db"', f'db_pfad = "{db_pfad}"', 1),
                    encoding="utf-8")
    assert main(["--config", str(pfad), "crawler", "weiterleiten"]) == 1
    assert "Noch kein Crawler-Lauf" in capsys.readouterr().out


def test_migration_0012_rueckweg(tmp_path):
    from orakel.kern import migrationen

    pfad = tmp_path / "rueckweg12.db"
    migrationen.anwenden(pfad)
    erwartet = [m.nummer for m in migrationen.dateien() if m.nummer > 11][::-1]
    assert migrationen.zurueckrollen(pfad, bis=11)["zurueckgerollt"] == erwartet
    c = sqlite3.connect(pfad)
    try:
        tabellen = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        c.close()
    assert "crawler_weiterleitungen" not in tabellen
    assert {"crawler_entscheidungen", "crawler_freigaben", "intel_weiterleitungen"} <= tabellen
    migrationen.anwenden(pfad)


def test_folgelauf_leitet_nur_geaenderten_text_erneut_weiter(db):
    erster = _lauf(db)
    assert weiterleiten(db, erster)["seiten"] == 2
    zweiter = _lauf(db)
    assert weiterleiten(db, zweiter)["seiten"] == 0, "unveränderte Seiten nicht noch einmal"

    geaendert = MAKRO.replace("weil die Inflation steigt", "obwohl die Inflation sinkt")
    seiten = {f"{H}/zins": geaendert, f"{H}/risiko": RISIKO, f"{H}/kopie": MAKRO,
              f"{H}/kurz": "<p>Leitzins</p>"}
    holer = Ersatz({url: [_seite(url, html)] for url, html in seiten.items()})
    dritter = Crawler(einst(f"{H}/zins", regeln=REGELN, max_tiefe=1), db, holer).starten().lauf_id
    ergebnis = weiterleiten(db, dritter)
    assert ergebnis["seiten"] == 2, "geänderte Startseite und ihre jetzt eigenständige Kopie"
    with db.conn() as c:
        urls = sorted(r[0] for r in c.execute(
            "SELECT s.url FROM crawler_weiterleitungen w JOIN crawler_seiten s ON s.id = w.seite_id"
            " WHERE w.lauf_id = ?", (dritter,)))
    assert urls == [f"{H}/kopie", f"{H}/zins"]


def test_ein_mensch_wird_je_bezug_nur_einmal_gefragt(db):
    s = Speicher(db)
    erster = Crawler(einst(START, regeln=REGELN, max_tiefe=0), db, _ersatz()).starten().lauf_id
    offen = s.freigaben(erster)
    assert offen
    zweiter = Crawler(einst(START, regeln=REGELN, max_tiefe=0), db, _ersatz()).starten().lauf_id
    assert s.freigaben(zweiter) == [], "dieselben Fragen nicht noch einmal"
    gruende = [e["begruendung"] for e in s.entscheidungen(zweiter) if e["route"] == "human"]
    assert gruende and all("bereits gefragt: Freigabe #" in g for g in gruende)
