"""Spider-Crawler: Auswertung eines Laufs (geholt, verworfen, Listen statt Artikel).

Der Test läuft gegen die bestehende Fixture-Website und die echte
Crawler-Datenbank. Das Skript wird wie die übrigen Prüfskripte über
``importlib`` geladen; geprüft wird nur, was der Lauf wirklich gespeichert hat.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from orakel.crawler.lauf import Crawler
from tests.test_crawler import db, einst, site  # noqa: F401 - Fixtures

SKRIPT = Path(__file__).resolve().parents[1] / "scripts" / "crawler_auswertung.py"


def _modul():
    spec = importlib.util.spec_from_file_location("crawler_auswertung", SKRIPT)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_ohne_lauf_meldet_leeren_bericht(db):
    modul = _modul()
    with db.conn() as c:
        bericht = modul.auswertung(c)
    assert bericht["lauf"] is None
    assert bericht["frontier"] == 0 and bericht["geholt"] == 0 and bericht["seiten"] == []
    assert modul.formatiere(bericht) == ["Kein Crawler-Lauf in dieser Datenbank."]


def test_fixture_lauf_zaehlt_geholt_verworfen_und_einordnung(site, db):
    modul = _modul()
    ergebnis = Crawler(einst(f"{site}/index.html"), db).starten()
    with db.conn() as c:
        bericht = modul.auswertung(c)

    assert bericht["lauf"]["id"] == ergebnis.lauf_id
    assert bericht["frontier"] == ergebnis.zaehler["seiten"]
    assert bericht["geholt"] == ergebnis.zaehler["ok"]
    assert bericht["uebersprungen"] == ergebnis.zaehler["uebersprungen"]
    assert bericht["verworfen"] == bericht["uebersprungen"] + bericht["fehler"]
    assert bericht["duplikate"] == 1
    assert dict(bericht["gruende"])["binaer"] == 1
    assert any(grund.startswith("robots:") for grund, _ in bericht["gruende"])
    assert bericht["abrufe"]["seite"] == ergebnis.zaehler["abgerufen"]

    seiten = {s["url"].rsplit("/", 1)[-1]: s for s in bericht["seiten"]}
    assert set(seiten) == {"index.html", "seite-a.html", "seite-b.html", "zyklus-1.html",
                           "tiefe-2.html", "zyklus-2.html", "seite-c.html"}
    assert seiten["index.html"]["einordnung"] == modul.LISTE
    assert seiten["index.html"]["verweise"] == 11
    assert seiten["seite-a.html"]["einordnung"] == modul.ARTIKEL
    assert bericht["listen"] + bericht["artikel"] + bericht["ohne_text"] == bericht["geholt"]
    assert bericht["text_seiten"] == bericht["geholt"]


def test_schwellen_sind_einstellbar(site, db):
    modul = _modul()
    Crawler(einst(f"{site}/index.html"), db).starten()
    with db.conn() as c:
        streng = modul.auswertung(c, min_verweise=20)
        anteil = modul.auswertung(c, anker_anteil=0.99)
        locker = modul.auswertung(c, min_verweise=1, anker_anteil=0.9)
    assert streng["listen"] == 0, "keine Seite hat 20 Verweise"
    assert anteil["listen"] == 0, "Ankeranteil der Startseite ist 87 %, nicht 99 %"
    assert locker["listen"] >= 2, "auch Seiten mit wenigen Verweisen gelten dann als Liste"


def test_einordnung_grenzfaelle():
    modul = _modul()
    assert modul.einordnung(8, 500, 1000) == modul.LISTE
    assert modul.einordnung(7, 500, 1000) == modul.ARTIKEL
    assert modul.einordnung(8, 499, 1000) == modul.ARTIKEL
    assert modul.einordnung(20, 0, 0) == modul.OHNE_TEXT
    assert modul.einordnung(3, 0, 0, min_verweise=8) == modul.OHNE_TEXT


def test_kommandozeile_liest_nur_und_meldet_fehlende_laeufe(site, db, capsys, tmp_path):
    modul = _modul()
    Crawler(einst(f"{site}/index.html"), db).starten()
    pfad = str(db.pfad if hasattr(db, "pfad") else tmp_path / "crawler.db")

    assert modul.main(["--db", pfad]) == 0
    ausgabe = capsys.readouterr().out
    assert "Geholt und übernommen" in ausgabe and "Listen statt Artikel" in ausgabe
    assert "index.html" in ausgabe, "die eingeordnete Listenseite steht im Bericht"

    assert modul.main(["--db", pfad, "--json"]) == 0
    assert '"verworfen"' in capsys.readouterr().out

    assert modul.main(["--db", pfad, "--lauf", "999"]) == 2
    assert "nicht vorhanden" in capsys.readouterr().err

    assert modul.main(["--db", str(tmp_path / "gibtsnicht.db")]) == 2
    assert "nicht gefunden" in capsys.readouterr().err


def test_ohne_crawler_tabellen_bleibt_es_ein_fehler(capsys, tmp_path):
    import sqlite3

    modul = _modul()
    leer = tmp_path / "leer.db"
    sqlite3.connect(leer).close()
    assert modul.main(["--db", str(leer)]) == 2
    assert "Crawler-Tabellen" in capsys.readouterr().err
