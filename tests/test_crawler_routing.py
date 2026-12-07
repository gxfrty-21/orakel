"""Spider-Crawler Schritt 3: Confidence-Routing ohne Sprachmodell.

Prüft die reine Entscheidungs-Engine (gleiche Eingabe → gleiche Route,
vollständiges Protokoll, keine stille Entscheidung) und ihren Einbau in den
Lauf: Priorität der Warteschlange, offene Freigaben, Antwort eines Menschen.
Alles ohne Internet (lokale Test-Website oder Abrufer-Ersatz).
"""
from __future__ import annotations

import json
import random
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from orakel.__main__ import main
from orakel.crawler import routing
from orakel.crawler.abruf import Antwort
from orakel.crawler.einstellungen import aus_config
from orakel.crawler.lauf import Crawler
from orakel.crawler.routing import (
    DATEN_UEBERNEHMEN,
    LINK_FOLGEN,
    MENSCH,
    Entscheidung,
    Regeln,
    regeln_aus_dict,
)
from orakel.crawler.speicher import Speicher
from orakel.kern.db import Facts
from tests.test_crawler import Ersatz, db, einst, nach_url, site  # noqa: F401 - Fixtures

STICHWORTE = ("Leitzins", "Inflation", "Notenbank")
REGELN = Regeln(stichworte=STICHWORTE)


def _seite(url: str, html: str) -> Antwort:
    return Antwort(url, 200, None, inhaltstyp="text/html", inhalt=html.encode("utf-8"))


# ---------- Entscheidungs-Engine ----------
def _zufallsfall(zufall: random.Random) -> tuple[str, dict]:
    if zufall.random() < 0.5:
        return LINK_FOLGEN, dict(
            bezug=f"https://h.example/{zufall.choice(['leitzins', 'login', 'a', 'inflation'])}",
            ankertext=zufall.choice(["", "mehr", "Leitzins der Notenbank", "Anmelden", "x"]),
            art=zufall.choice(["link", "zitat"]), im_rahmen=zufall.random() < 0.5,
            tiefe_ziel=zufall.randint(1, 4), max_tiefe=zufall.randint(1, 4))
    text = " ".join(zufall.choice(["Leitzins", "Inflation", "Wetter", "der", "Notenbank"])
                    for _ in range(zufall.randint(0, 600)))
    return DATEN_UEBERNEHMEN, dict(
        bezug="https://h.example/s", titel=zufall.choice(["", "Leitzins", "Kochen"]),
        haupttext=text, sprache=zufall.choice([None, "de"]), zitate=zufall.randint(0, 3),
        belege=zufall.randint(0, 8))


def _entscheide(gegenstand: str, fall: dict, regeln: Regeln) -> Entscheidung:
    funktion = routing.link_folgen if gegenstand == LINK_FOLGEN else routing.daten_uebernehmen
    return funktion(regeln=regeln, **fall)


def test_gleiche_eingabe_gleiche_route_und_regeln_eingehalten():
    zufall = random.Random(20261204)  # noqa: S311 - reproduzierbare Testfälle, keine Kryptografie
    routen = set()
    for _ in range(10_000):
        gegenstand, fall = _zufallsfall(zufall)
        erste = _entscheide(gegenstand, fall, REGELN)
        assert _entscheide(gegenstand, fall, REGELN) == erste
        routen.add((erste.route, erste.ergebnis))
        t = erste.teilwerte
        assert all(0.0 <= wert <= 1.0 for wert in t.values())
        if t["freigabeverdacht"] >= REGELN.freigabe_ab:
            assert (erste.route, erste.ergebnis) == (MENSCH, routing.OFFEN)
        elif gegenstand == LINK_FOLGEN:
            erwartet = routing.FOLGEN if erste.konfidenz >= REGELN.schwelle_verwerfen \
                else routing.NICHT_FOLGEN
            assert erste.ergebnis == erwartet
        elif erste.konfidenz >= REGELN.schwelle_deterministisch:
            assert erste.ergebnis == routing.UEBERNEHMEN
        elif erste.konfidenz < REGELN.schwelle_verwerfen:
            assert erste.ergebnis == routing.VERWERFEN
        else:
            assert erste.route == MENSCH, "Unsicheres geht an einen Menschen, nie still"
    assert {r for r, _e in routen} == {"deterministic", MENSCH}
    assert "claude" not in {r for r, _e in routen}


def test_protokoll_ist_vollstaendig_sonst_ungueltig():
    e = routing.daten_uebernehmen("https://h.example/s", titel="Leitzins",
                                  haupttext="Leitzins Inflation Notenbank " * 100,
                                  sprache="de", zitate=2, belege=4, regeln=REGELN)
    assert (e.route, e.ergebnis) == ("deterministic", routing.UEBERNEHMEN)
    for name in routing.PFLICHTFELDER:
        assert getattr(e, name) not in (None, "", {}), name
    assert e.regel_version == REGELN.regel_version
    for feld, wert in (("begruendung", ""), ("regel_version", ""), ("merkmale", {}),
                       ("bezug", "")):
        with pytest.raises(ValueError, match="Pflichtfeld"):
            replace(e, **{feld: wert}).pruefen()
    with pytest.raises(ValueError, match="vier Teilwerte"):
        replace(e, teilwerte={"relevanz": 1.0}).pruefen()
    with pytest.raises(ValueError, match="Route"):
        replace(e, route="claude").pruefen()
    with pytest.raises(ValueError, match="offen"):
        replace(e, route=MENSCH).pruefen()


def test_daten_uebernehmen_drei_wege():
    sicher = routing.daten_uebernehmen(
        "https://h.example/leitzins", titel="Leitzins", haupttext="Leitzins Inflation "
        "Notenbank " * 200, sprache="de", zitate=2, belege=5, regeln=REGELN)
    assert (sicher.route, sicher.ergebnis) == ("deterministic", routing.UEBERNEHMEN)
    fremd = routing.daten_uebernehmen(
        "https://h.example/wetter", titel="Wetter", haupttext="Sonne und Regen " * 50,
        sprache="de", zitate=0, belege=0, regeln=REGELN)
    assert (fremd.route, fremd.ergebnis) == ("deterministic", routing.VERWERFEN)
    unklar = routing.daten_uebernehmen(
        "https://h.example/kurz", titel="Leitzins", haupttext="Leitzins steigt.",
        sprache=None, zitate=0, belege=0, regeln=REGELN)
    assert (unklar.route, unklar.ergebnis) == (MENSCH, routing.OFFEN)
    assert "unsicher" in unklar.begruendung
    verdacht = routing.daten_uebernehmen(
        "https://h.example/login", titel="Leitzins", haupttext="Leitzins " * 400,
        sprache="de", zitate=3, belege=5, regeln=REGELN)
    assert verdacht.route == MENSCH and "login" in verdacht.begruendung


def test_link_folgen_relevanz_rahmen_und_verdacht():
    def link(**felder):
        werte = dict(bezug="https://h.example/x", ankertext="Leitzins", art="link",
                     im_rahmen=False, tiefe_ziel=1, max_tiefe=2, regeln=REGELN)
        werte.update(felder)
        return routing.link_folgen(**werte)

    fach = link(bezug="https://h.example/wiki/Leitzins")
    rahmen = link(bezug="https://h.example/wiki/Impressum", ankertext="Impressum",
                  im_rahmen=True)
    assert fach.ergebnis == routing.FOLGEN and fach.konfidenz > rahmen.konfidenz
    assert rahmen.ergebnis == routing.NICHT_FOLGEN
    assert link(art="zitat").konfidenz > fach.konfidenz
    assert link(tiefe_ziel=2).konfidenz < fach.konfidenz
    assert link(ankertext="mehr").teilwerte["mehrdeutigkeit"] == 0.5
    assert link(ankertext="").teilwerte["mehrdeutigkeit"] == 0.7
    for bezug, anker in (("https://h.example/Spezial:Anmelden", "Anmelden"),
                         ("https://h.example/w?action=edit", "Leitzins"),
                         ("https://h.example/shop", "Zum Warenkorb")):
        e = link(bezug=bezug, ankertext=anker)
        assert (e.route, e.ergebnis) == (MENSCH, routing.OFFEN), bezug
    for fachwort in ("Girokonto", "Handelsregister", "Bestellmenge"):
        assert link(bezug=f"https://h.example/wiki/{fachwort}", ankertext=fachwort).route \
            == "deterministic", fachwort
    neutral = routing.link_folgen("https://h.example/a", ankertext="Seite A", art="link",
                                  im_rahmen=False, tiefe_ziel=1, max_tiefe=1, regeln=Regeln())
    assert neutral.merkmale["stichworte"] == [] and neutral.ergebnis == routing.FOLGEN


def test_kalibrierung_monoton_und_regel_version():
    roh = Regeln()
    assert not roh.kalibriert and roh.kalibrieren(1.7) == 1.0 and roh.kalibrieren(-1) == 0.0
    kal = regeln_aus_dict({"kalibrierung": [[0.0, 0.0], [0.5, 0.8], [1.0, 0.99]]})
    assert kal.kalibriert
    werte = [kal.kalibrieren(x / 100) for x in range(-50, 150)]
    assert werte == sorted(werte) and kal.kalibrieren(0.25) == pytest.approx(0.4)
    assert regeln_aus_dict({"gewicht_relevanz": 0.6}).regel_version != Regeln().regel_version
    assert regeln_aus_dict({}).regel_version == Regeln().regel_version


@pytest.mark.parametrize("werte, meldung", [
    ({"unbekannt": 1}, "unbekannte Felder"),
    ({"gewicht_relevanz": -1}, ">= 0"),
    ({"schwelle_deterministisch": 1.5}, "zwischen 0 und 1"),
    ({"schwelle_verwerfen": 0.96}, "kleiner als"),
    ({"kalibrierung": [[0.0, 0.5]]}, ">= 2 Punkte"),
    ({"kalibrierung": [[0.0, 0.5], [0.5, 0.4]]}, "monoton"),
    ({"kalibrierung": [[0.0, 0.5], [0.5, 1.4]]}, r"\[0, 1\]"),
    ({"kalibrierung": "falsch"}, "Paaren"),
    ({"stichworte": "Leitzins"}, "Textliste"),
    ({"stichworte": ["Leitzins", " "]}, "leeren"),
    ({"freigabe_ab": True}, "Zahl"),
])
def test_routing_konfiguration_wird_geprueft(werte, meldung):
    with pytest.raises(ValueError, match=meldung):
        regeln_aus_dict(werte)


def test_routing_aus_config_und_lauf_konfiguration(db):
    e = aus_config({"start_urls": ["http://h.example/"], "host_whitelist": ["h.example"],
                    "routing": {"stichworte": ["Leitzins"], "schwelle_verwerfen": 0.2}})
    assert e.regeln.stichworte == ("Leitzins",) and e.regeln.schwelle_verwerfen == 0.2
    holer = Ersatz({"http://h.example/": [_seite("http://h.example/", "<p>x</p>")]})
    lauf_id = Crawler(e, db, holer).starten().lauf_id
    assert Crawler.einstellungen_des_laufs(db, lauf_id).regeln == e.regeln


# ---------- Einbau in den Lauf ----------
START = "http://h.example/start"
START_HTML = """<html lang="de"><title>Start</title><body>
<nav><a href="/impressum">Impressum</a> <a href="/Spezial:Anmelden">Anmelden</a></nav>
<main><p>Die Notenbank erhöht den Leitzins wegen der Inflation. """ + "Text " * 80 + """</p>
<p><a href="/wetter">Wetter heute</a> und <a href="/leitzins">Leitzins der Notenbank</a>
und noch einmal <a href="/leitzins">Leitzins</a>.</p></main></body></html>"""


def _ersatz() -> Ersatz:
    seiten = {START: START_HTML, "http://h.example/leitzins": "<p>Leitzins</p>",
              "http://h.example/wetter": "<p>Wetter</p>",
              "http://h.example/impressum": "<p>Impressum</p>",
              "http://h.example/Spezial:Anmelden": "<p>Login</p>"}
    return Ersatz({url: [_seite(url, html)] for url, html in seiten.items()})


def test_lauf_routet_links_und_holt_relevantes_zuerst(db):
    holer = _ersatz()
    e = einst(START, regeln=REGELN, max_seiten=2)
    ergebnis = Crawler(e, db, holer).starten()
    assert ergebnis.status == "budget_erreicht"
    seiten_anfragen = [u for u in holer.anfragen if not u.endswith("/robots.txt")]
    assert seiten_anfragen == [START, "http://h.example/leitzins"], \
        "nur der Fachlink wird geholt; Wetter und Rahmenlinks nicht"

    s = Speicher(db)
    links = {r["bezug"].rsplit("/", 1)[-1]: r for r in s.entscheidungen(ergebnis.lauf_id,
                                                                        LINK_FOLGEN)}
    assert set(links) == {"impressum", "Spezial:Anmelden", "wetter", "leitzins"}, \
        "je Ziel genau eine Entscheidung, auch bei doppeltem Link"
    assert links["leitzins"]["ergebnis"] == "folgen"
    assert links["impressum"]["ergebnis"] == "nicht_folgen"
    assert links["wetter"]["ergebnis"] == "nicht_folgen"
    assert links["leitzins"]["konfidenz"] > links["wetter"]["konfidenz"]
    assert links["Spezial:Anmelden"]["route"] == MENSCH
    for r in s.entscheidungen(ergebnis.lauf_id):
        for name in routing.PFLICHTFELDER:
            assert r[name] not in (None, ""), name
        assert set(json.loads(r["teilwerte"])) == {"relevanz", "belegtheit", "mehrdeutigkeit",
                                                    "freigabeverdacht"}
    seiten = nach_url(db, ergebnis.lauf_id)
    assert not {"impressum", "Spezial:Anmelden", "wetter"} & set(seiten)
    assert seiten["leitzins"]["prioritaet"] == links["leitzins"]["konfidenz"]
    assert seiten["start"]["prioritaet"] == 1.0

    offen = s.freigaben(ergebnis.lauf_id)
    assert sorted(f["gegenstand"] for f in offen) == [DATEN_UEBERNEHMEN, LINK_FOLGEN]
    assert ergebnis.zaehler["freigaben_offen"] == 2
    assert ergebnis.zaehler["route_human"] == 2


def test_freigabe_ja_reiht_ein_nein_nicht_und_nur_einmal(db):
    holer = _ersatz()
    ergebnis = Crawler(einst(START, regeln=REGELN, max_tiefe=1), db, holer).starten()
    s = Speicher(db)
    assert ergebnis.status == "fertig"
    assert "http://h.example/Spezial:Anmelden" not in holer.anfragen, \
        "ohne Antwort eines Menschen wird nichts ausgeführt"
    link = next(f for f in s.freigaben(ergebnis.lauf_id) if f["gegenstand"] == LINK_FOLGEN)
    with pytest.raises(ValueError, match="Namen"):
        s.freigabe_entscheiden(link["id"], True, " ")
    s.freigabe_entscheiden(link["id"], True, "Gianluca", "Testseite")
    with pytest.raises(ValueError, match="bereits entschieden"):
        s.freigabe_entscheiden(link["id"], False, "Gianluca")
    with pytest.raises(ValueError, match="gibt es nicht"):
        s.freigabe_entscheiden(999, True, "Gianluca")
    assert s.lauf(ergebnis.lauf_id)["status"] == "freigegeben"
    Crawler(einst(START, regeln=REGELN, max_tiefe=1), db, holer).fortsetzen(ergebnis.lauf_id)
    assert holer.anfragen.count("http://h.example/Spezial:Anmelden") == 1

    daten = [f for f in s.freigaben(ergebnis.lauf_id) if f["gegenstand"] == DATEN_UEBERNEHMEN]
    for f in daten:
        s.freigabe_entscheiden(f["id"], False, "Gianluca")
    assert s.freigaben(ergebnis.lauf_id) == []
    beantwortet = s.freigaben(ergebnis.lauf_id, status=None)
    assert {f["status"] for f in beantwortet} == {"ja", "nein"}
    assert all(f["entschieden_von"] == "Gianluca" and f["entschieden_am"] for f in beantwortet)


def test_offene_freigabe_bleibt_nach_laufende_offen(db):
    holer = _ersatz()
    ergebnis = Crawler(einst(START, regeln=REGELN, max_tiefe=1), db, holer).starten()
    assert ergebnis.status == "fertig"
    offen = Speicher(db).freigaben(ergebnis.lauf_id)
    assert offen and all(f["status"] == "pending" for f in offen)


def test_fixture_lauf_entscheidet_jede_inhaltsseite_einmal(site, db):
    ergebnis = Crawler(einst(f"{site}/index.html"), db).starten()
    s = Speicher(db)
    seiten = nach_url(db, ergebnis.lauf_id)
    daten = {r["bezug"].split("/", 3)[-1] for r in s.entscheidungen(ergebnis.lauf_id,
                                                                     DATEN_UEBERNEHMEN)}
    inhalt = {name for name, z in seiten.items() if z["status"] == "ok"
              and z["duplikat_von"] is None}
    assert daten == inhalt
    assert "seite-c.html" not in daten, "Duplikat wird nicht neu entschieden"
    bezuege = [r["bezug"] for r in s.entscheidungen(ergebnis.lauf_id, LINK_FOLGEN)]
    assert len(bezuege) == len(set(bezuege))
    assert not any("privat" in b for b in bezuege), "robots-gesperrte Ziele werden nicht bewertet"
    assert seiten["privat/geheim.html"]["grund"] == "robots: Pfad durch robots.txt gesperrt"


def test_warteschlange_ordnet_nach_tiefe_dann_prioritaet(db):
    s = Speicher(db)
    lauf_id = s.lauf_anlegen({})
    for name, tiefe, prio in (("a", 1, 0.4), ("b", 1, 0.9), ("c", 0, 0.1), ("d", 1, 0.9)):
        s.einreihen(lauf_id, f"http://h.example/{name}", f"http://h.example/{name}",
                    "h.example", tiefe, prioritaet=prio)
    reihenfolge = []
    while (zeile := s.naechste(lauf_id, 0.0, 60)) is not None:
        reihenfolge.append(zeile["url"].rsplit("/", 1)[-1])
    assert reihenfolge == ["c", "b", "d", "a"]


def test_kommandozeile_freigaben(db, tmp_path, capsys):
    holer = _ersatz()
    lauf_id = Crawler(einst(START, regeln=REGELN, max_tiefe=1), db, holer).starten().lauf_id
    konfig = (Path(__file__).parents[1] / "config.toml").read_text(encoding="utf-8")
    db_pfad = Path(db.pfad).as_posix()
    konfig = konfig.replace('db_pfad = "orakel.db"', f'db_pfad = "{db_pfad}"', 1)
    pfad = tmp_path / "config.toml"
    pfad.write_text(konfig, encoding="utf-8")
    befehl = ["--config", str(pfad), "crawler"]

    assert main([*befehl, "freigaben"]) == 0
    ausgabe = capsys.readouterr().out
    offen = Speicher(db).freigaben(lauf_id)
    assert f"#{offen[0]['id']}" in ausgabe and "Freigabeverdacht" in ausgabe
    assert main([*befehl, "freigabe", "--id", str(offen[0]["id"])]) == 2
    assert main([*befehl, "freigabe", "--id", str(offen[0]["id"]), "--antwort", "nein",
                 "--von", "Gianluca"]) == 0
    assert "nein (von Gianluca)" in capsys.readouterr().out
    assert main([*befehl, "freigabe", "--id", str(offen[0]["id"]), "--antwort", "ja",
                 "--von", "Gianluca"]) == 2
    assert main([*befehl, "stand"]) == 0
    assert "kalibriert: nein" in capsys.readouterr().out
    for f in Speicher(db).freigaben(lauf_id):
        Speicher(db).freigabe_entscheiden(f["id"], False, "Gianluca")
    assert main([*befehl, "freigaben"]) == 0
    assert "Keine offenen Freigaben" in capsys.readouterr().out


def test_migration_0011_rueckweg(tmp_path):
    from orakel.kern import migrationen

    pfad = tmp_path / "rueckweg11.db"
    migrationen.anwenden(pfad)
    erwartet = [m.nummer for m in migrationen.dateien() if m.nummer > 10][::-1]
    assert migrationen.zurueckrollen(pfad, bis=10)["zurueckgerollt"] == erwartet
    c = sqlite3.connect(pfad)
    try:
        tabellen = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        spalten = {r[1] for r in c.execute("PRAGMA table_info(crawler_seiten)")}
    finally:
        c.close()
    assert {"crawler_seiten", "crawler_texte", "crawler_zitate"} <= tabellen
    assert not {"crawler_entscheidungen", "crawler_freigaben"} & tabellen
    assert "prioritaet" not in spalten and "duplikat_von" in spalten
    migrationen.anwenden(pfad)


def test_facts_db_bleibt_unberuehrt_von_routing(db):
    """Das Routing schreibt nur in crawler_-Tabellen."""
    holer = _ersatz()
    vorher = _handelszeilen(db)
    Crawler(einst(START, regeln=REGELN), db, holer).starten()
    assert _handelszeilen(db) == vorher


def _handelszeilen(db: Facts) -> dict[str, int]:
    with db.conn() as c:
        namen = [r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'crawler_%'"
            " AND name NOT LIKE 'sqlite_%'")]
        return {n: c.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in namen}  # noqa: S608 - Tabellennamen aus sqlite_master
