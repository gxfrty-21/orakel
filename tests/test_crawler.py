"""Spider-Crawler Schritt 1 und 2: Normalisierung, robots.txt, Warteschlange, Abruf,
Lauf sowie Extraktion (Haupttext, Zitate, Sprache, Duplikate).

Alle Tests laufen ohne Internet: gegen eine lokale Test-Website
(``tests/fixtures/crawler_site``) oder gegen einen Abrufer-Ersatz.
"""
from __future__ import annotations

import re
import threading
import time
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from orakel.__main__ import main
from orakel.crawler import abruf
from orakel.crawler.abruf import Antwort, HttpAbrufer, retry_after_sekunden
from orakel.crawler.einstellungen import KONTAKT_VARIABLE, Einstellungen, aus_config
from orakel.crawler.lauf import Crawler
from orakel.crawler.extraktion import lese_html, sprache_schaetzen, text_hash
from orakel.crawler.robots import Robots, auswerten
from orakel.crawler.speicher import Speicher
from orakel.crawler.url import abrufbar, host_von, normalisiere
from orakel.kern.db import Facts

SITE = Path(__file__).parent / "fixtures" / "crawler_site"


# ---------- Test-Website ----------
class _Handler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - Name aus http.server
        if self.path == "/umleitung":
            self.send_response(301)
            self.send_header("Location", "/seite-c.html")
            self.end_headers()
        elif self.path == "/fehler-500":
            self.send_error(500)
        elif self.path == "/langsam":
            time.sleep(1.0)
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<p>spaet</p>")
        elif self.path == "/gross":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"x" * 5000)
        else:
            super().do_GET()

    def log_message(self, *_args: object) -> None:
        pass


@pytest.fixture
def site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Handler, directory=str(SITE)))
    faden = threading.Thread(target=server.serve_forever, daemon=True)
    faden.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture
def db(tmp_path: Path) -> Facts:
    return Facts(tmp_path / "crawler.db")


def einst(start: str, **felder) -> Einstellungen:
    werte = dict(start_urls=(start,), host_whitelist=(host_von(start),), max_seiten=50,
                 max_tiefe=2, zeitlimit_minuten=1, min_abstand_sekunden=0.0,
                 timeout_sekunden=2.0, max_bytes=100_000, max_versuche=3,
                 backoff_sekunden=0.0, max_pause_sekunden=5.0, user_agent="OrakelTest/0.1")
    werte.update(felder)
    return Einstellungen(**werte)


def seiten_abrufe(db: Facts, lauf_id: int | None = None) -> Counter[str]:
    return Counter(r["url"] for r in Speicher(db).abrufe(lauf_id) if r["art"] == "seite")


def nach_url(db: Facts, lauf_id: int) -> dict[str, dict]:
    return {r["url"].split("/", 3)[-1]: dict(r) for r in Speicher(db).seiten(lauf_id)}


# ---------- URL-Normalisierung (FR-3) ----------
@pytest.mark.parametrize("roh, erwartet", [
    ("HTTPS://WWW.Example.com:443/a?b=2&a=1#teil", "https://example.com/a?a=1&b=2"),
    ("http://example.com", "http://example.com/"),
    ("http://example.com:8080/x", "http://example.com:8080/x"),
    ("https://example.com/x?utm_source=a&utm_medium=b&id=7&fbclid=z", "https://example.com/x?id=7"),
    ("https://example.com/x?leer=", "https://example.com/x?leer="),
    ("https://de.wikipedia.org/wiki/Europäische_Zentralbank",
     "https://de.wikipedia.org/wiki/Europ%C3%A4ische_Zentralbank"),
    ("https://de.wikipedia.org/wiki/Europ%C3%A4ische_Zentralbank",
     "https://de.wikipedia.org/wiki/Europ%C3%A4ische_Zentralbank"),
])
def test_normalisierung(roh, erwartet):
    assert normalisiere(roh) == erwartet


def test_normalisierung_relativ_und_ungueltig():
    assert normalisiere("../b.html", basis="https://example.com/a/c.html") == "https://example.com/b.html"
    assert normalisiere("#oben", basis="https://example.com/a") == "https://example.com/a"
    for roh in ("mailto:x@example.com", "javascript:void(0)", "", "   ", "ftp://example.com/",
                "http://", "http://example.com:99999/"):
        assert normalisiere(roh) is None, roh
    assert abrufbar("seite.html#x", basis="http://www.Example.com/a/") == "http://www.Example.com/a/seite.html"
    assert host_von("https://WWW.example.com./x") == "example.com"
    assert abrufbar("/wiki/Ä b?q=ü", basis="https://x.ch/") == "https://x.ch/wiki/%C3%84%20b?q=%C3%BC"


# ---------- robots.txt (FR-4) ----------
@pytest.mark.parametrize("zeilen, erwartet", [
    (["User-agent: *", "Crawl-delay: 0.5"], 0.5),
    (["User-agent: OrakelTest", "Crawl-delay: 3", "", "User-agent: *", "Crawl-delay: 1"], 3.0),
    (["User-agent: Anderer", "Crawl-delay: 9", "", "User-agent: *", "Crawl-delay: 1"], 1.0),
    (["User-agent: a", "User-agent: *", "Disallow: /x", "Crawl-delay: 2 # Kommentar"], 2.0),
    (["User-agent: *", "Crawl-delay: viel"], None),
    (["User-agent: *", "Crawl-delay: -1"], None),
    (["Disallow: /x"], None),
])
def test_crawl_delay_mit_nachkommastellen(zeilen, erwartet):
    from orakel.crawler.robots import crawl_delay
    assert crawl_delay(chr(10).join(zeilen), "OrakelTest/0.1") == erwartet


def test_robots_auswertung_disallow_und_crawl_delay():
    regel = auswerten("http://h", "User-agent: *\nDisallow: /privat\nCrawl-delay: 1.5\n", "Bot/1")
    assert regel.erlaubt("http://h/offen.html", "Bot/1")
    assert not regel.erlaubt("http://h/privat/x.html", "Bot/1")
    assert regel.crawl_delay == 1.5


@pytest.mark.parametrize("status, klasse, zustand", [
    (404, abruf.HTTP_4XX, "keine"),
    (410, abruf.HTTP_4XX, "keine"),
    (401, abruf.HTTP_4XX, "gesperrt"),
    (403, abruf.HTTP_4XX, "gesperrt"),
    (429, abruf.HTTP_429, "gesperrt"),
    (503, abruf.HTTP_5XX, "gesperrt"),
    (None, abruf.TIMEOUT, "gesperrt"),
])
def test_robots_nicht_lesbar(status, klasse, zustand):
    robots = Robots(lambda url: Antwort(url, status, klasse), "Bot/1", lambda _h: True)
    regel = robots.regel("http://h/x")
    assert regel.zustand == zustand
    assert robots.erlaubt("http://h/x") is (zustand == "keine")


def test_robots_folgt_umleitung_nur_auf_erlaubte_hosts():
    antworten = {
        "http://h/robots.txt": Antwort("", 301, abruf.WEITERLEITUNG, ziel="http://www.h/robots.txt"),
        "http://www.h/robots.txt": Antwort("", 200, None, inhalt=b"User-agent: *\nDisallow: /x\n"),
    }
    robots = Robots(lambda url: antworten[url], "Bot/1", lambda host: host == "h")
    assert robots.erlaubt("http://h/y") and not robots.erlaubt("http://h/x/1")
    fremd = Robots(lambda url: Antwort(url, 301, abruf.WEITERLEITUNG, ziel="http://anders/robots.txt"),
                   "Bot/1", lambda host: host == "h")
    assert fremd.regel("http://h/").zustand == "gesperrt"


def test_retry_after():
    from datetime import datetime, timezone
    assert retry_after_sekunden("120") == 120.0
    assert retry_after_sekunden(None) is None
    assert retry_after_sekunden("quatsch") is None
    jetzt = datetime(2026, 12, 4, 12, 0, 0, tzinfo=timezone.utc)
    assert retry_after_sekunden("Fri, 04 Dec 2026 12:00:30 GMT", jetzt) == 30.0


# ---------- HTML-Verweise ----------
def test_links_aus_html():
    inhalt = lese_html((SITE / "index.html").read_text(encoding="utf-8"))
    assert inhalt.titel == "Startseite der Testseite"
    arten = Counter(v.art for v in inhalt.verweise)
    assert arten == {"link": 11, "canonical": 1}
    erster = next(v for v in inhalt.verweise if v.art == "link")
    assert (erster.href, erster.ankertext) == ("seite-a.html", "Seite A")
    assert [v.position for v in inhalt.verweise] == list(range(12))
    assert any(v.nofollow for v in inhalt.verweise)
    assert lese_html('<meta name="robots" content="noindex, nofollow">').nofollow


# ---------- Extraktion (Schritt 2) ----------
def _artikel():
    return lese_html((SITE / "artikel.html").read_text(encoding="utf-8"))


def test_haupttext_ohne_rahmen_skripte_und_bearbeiten_links():
    inhalt = _artikel()
    text = inhalt.haupttext
    assert text.splitlines()[0] == "Leitzins der Notenbank"
    assert "Viertelprozentpunkt gesenkt" in text
    assert "Testartikel" not in text, "Titel gehört nicht zum Haupttext"
    for rahmen in ("Kopfzeile", "Navigation", "Cookies", "Werbung", "Impressum",
                   "verfolgung", "color", "[Bearbeiten]"):
        assert rahmen not in text, rahmen
    assert "Mehr dazu im Artikel über Geldpolitik." in text.splitlines()


def test_main_wird_body_vorgezogen_kurzer_bereich_nicht():
    rand = "<nav>Menü</nav><p>" + "Randtext " * 10 + "</p>"
    lang = "<main><p>" + "Kerntext " * 40 + "</p></main>"
    assert "Randtext" not in lese_html(f"<body>{rand}{lang}</body>").haupttext
    kurz = lese_html(f"<body>{rand}<main><p>kurz</p></main></body>").haupttext
    assert "Randtext" in kurz and "kurz" in kurz, "zu kurzer <main> gilt nicht als Haupttext"
    artikel = lese_html("<body><p>Rand</p><article><p>" + "Wort " * 60 + "</p></article></body>")
    assert "Rand" not in artikel.haupttext


def test_woertliche_zitate_mit_position_absatz_und_quelle():
    inhalt = _artikel()
    woertlich = [z for z in inhalt.zitate if z.art == "woertlich"]
    assert [(z.text, z.quelle) for z in woertlich] == [
        ("Die Inflation ist auf dem Weg zum Ziel.", "https://notenbank.example/rede"),
        ("Wir bleiben bereit, weitere Schritte zu unternehmen.",
         "https://notenbank.example/medienmitteilung"),
    ]
    zeilen = inhalt.haupttext.split("\n")
    for z in woertlich:
        assert inhalt.haupttext[z.position:z.position + len(z.text)] == z.text
        assert z.text in zeilen[z.absatz]
    assert woertlich[0].absatz == 2


def test_belege_aus_einzelnachweisen_und_zitat_kanten():
    inhalt = _artikel()
    belege = [z for z in inhalt.zitate if z.art == "beleg"]
    assert [(z.position, z.quelle) for z in belege] == [
        (0, "https://zeitung.example/zins"), (1, "")]
    assert [z.text for z in belege] == [
        "Zeitung: Zinsentscheid, abgerufen am 4. Dezember 2026.",
        "Jahresbericht der Notenbank 2025, S. 12."], "ohne Rücksprung-Pfeil"
    arten = {v.href: v.art for v in inhalt.verweise}
    assert arten["https://zeitung.example/zins"] == "zitat"
    assert arten["/wiki/Geldpolitik"] == "link"
    assert arten["#cite_note-1"] == "link"


@pytest.mark.parametrize("html, erwartet", [
    ('<html lang="de-CH"><p>x</p></html>', "de"),
    ('<html lang="EN_us"><p>x</p></html>', "en"),
    ("<p>Der Zins ist nicht mit den Erwartungen von der Bank und dem Markt.</p>", "de"),
    ("<p>The rate is in line with the outlook of the bank and it is on hold.</p>", "en"),
    ("<p>Zins Bank Markt</p>", None),
    ('<html lang="!!"><p>Zins</p></html>', None),
])
def test_sprache_aus_attribut_oder_heuristik(html, erwartet):
    assert lese_html(html).sprache == erwartet


def test_sprache_unsicher_bleibt_leer():
    assert sprache_schaetzen("") is None
    assert sprache_schaetzen("der die das und ist the and of to is") is None


def test_text_hash_ignoriert_gross_klein_und_leerraum():
    assert text_hash("Inhalt  der\nSeite") == text_hash("inhalt der seite")
    assert text_hash("Inhalt der Seite") != text_hash("Inhalt der Seite B")


# ---------- Warteschlange (FR-2) ----------
def test_warteschlange_dedupe_lease_und_freigabe(db):
    sp = Speicher(db)
    lauf = sp.lauf_anlegen({"probe": True})
    a, neu = sp.einreihen(lauf, "http://h/a", "http://h/a", "h", 1)
    assert neu
    assert sp.einreihen(lauf, "http://h/a#x", "http://h/a", "h", 1) == (a, False)
    b, _ = sp.einreihen(lauf, "http://h/b", "http://h/b", "h", 0)
    erste = sp.naechste(lauf, 1000.0, 30)
    assert erste["id"] == b, "flachste Tiefe zuerst"
    zweite = sp.naechste(lauf, 1000.0, 30)
    assert zweite["id"] == a and sp.naechste(lauf, 1000.0, 30) is None
    assert sp.leases_freigeben(lauf, 1010.0) == 0, "Lease läuft noch"
    assert sp.leases_freigeben(lauf, 1031.0) == 2
    assert sp.naechste(lauf, 1031.0, 30) is not None
    with pytest.raises(ValueError):
        sp.seite_setzen(a, url="http://anders")


# ---------- Abruf gegen die Test-Website ----------
def test_http_abrufer_fehlerklassen(site):
    holer = HttpAbrufer("OrakelTest/0.1", timeout_sekunden=0.4, max_bytes=1000)
    ok = holer.abrufen(f"{site}/seite-b.html")
    assert ok.ok and ok.http_status == 200 and ok.inhaltstyp == "text/html"
    assert b"Seite B" in ok.inhalt
    weiter = holer.abrufen(f"{site}/umleitung")
    assert (weiter.fehlerklasse, weiter.http_status, weiter.ziel) == (abruf.WEITERLEITUNG, 301, "/seite-c.html")
    assert holer.abrufen(f"{site}/fehler-500").fehlerklasse == abruf.HTTP_5XX
    assert holer.abrufen(f"{site}/gibt-es-nicht.html").fehlerklasse == abruf.HTTP_4XX
    assert holer.abrufen(f"{site}/langsam").fehlerklasse == abruf.TIMEOUT
    assert holer.abrufen(f"{site}/gross").fehlerklasse == abruf.ZU_GROSS
    pdf = holer.abrufen(f"{site}/dokument.pdf")
    assert (pdf.fehlerklasse, pdf.inhaltstyp, pdf.inhalt) == (abruf.BINAER, "application/pdf", b"")
    assert holer.abrufen(f"{site}/dokument.pdf", nur_text=False).ok
    # Abgelehnte Verbindung: unter Linux sofort, unter Windows nach Wartezeit.
    assert holer.abrufen("http://127.0.0.1:1/").fehlerklasse in (abruf.VERBINDUNG, abruf.TIMEOUT)


# ---------- Vollständiger Lauf ----------
def test_lauf_holt_jede_erlaubte_seite_genau_einmal(site, db):
    ergebnis = Crawler(einst(f"{site}/index.html"), db).starten()
    assert ergebnis.status == "fertig"

    abrufe = seiten_abrufe(db, ergebnis.lauf_id)
    assert set(abrufe.values()) == {1}, f"Doppelabruf: {abrufe}"
    geholt = {url.split("/", 3)[-1] for url in abrufe}
    assert geholt == {"index.html", "seite-a.html", "seite-b.html", "seite-c.html",
                      "dokument.pdf", "zyklus-1.html", "zyklus-2.html", "umleitung",
                      "tiefe-2.html"}

    seiten = nach_url(db, ergebnis.lauf_id)
    assert seiten["privat/geheim.html"]["status"] == "uebersprungen"
    assert seiten["privat/geheim.html"]["grund"] == "robots: Pfad durch robots.txt gesperrt"
    assert seiten["dokument.pdf"]["grund"] == "binaer"
    assert seiten["umleitung"]["status"] == "weiterleitung"
    assert seiten["index.html"]["titel"] == "Startseite der Testseite"
    assert seiten["seite-b.html"]["inhalt_hash"] and seiten["seite-b.html"]["zeichenzahl"] > 0
    assert seiten["seite-b.html"]["sprache"] == "de"
    assert seiten["seite-c.html"]["duplikat_von"] == seiten["seite-b.html"]["id"]
    assert seiten["seite-c.html"]["grund"] == f"duplikat von Seite {seiten['seite-b.html']['id']}"
    assert seiten["seite-b.html"]["duplikat_von"] is None
    assert Speicher(db).text(seiten["seite-b.html"]["id"]) == "Inhalt der Seite B.\nStart"
    assert seiten["tiefe-2.html"]["tiefe"] == 2
    for fehlt in ("nofollow-ziel.html", "tiefe-3.html"):
        assert fehlt not in seiten
    assert not any("extern.example" in r["url"] for r in Speicher(db).seiten(ergebnis.lauf_id))

    kanten = Speicher(db).kanten(ergebnis.lauf_id)
    assert any(k["nach_url_norm"] == "https://extern.example/artikel" and k["nach_seite_id"] is None
               for k in kanten), "Verweis auf fremden Host bleibt als Kante erhalten"
    assert any(k["art"] == "canonical" for k in kanten)
    assert any(k["art"] == "weiterleitung" for k in kanten)

    robots = [r for r in Speicher(db).abrufe(ergebnis.lauf_id) if r["art"] == "robots"]
    assert len(robots) == 1
    assert ergebnis.zaehler["abgerufen"] == 9 and ergebnis.zaehler["anfragen"] == 10


def test_lauf_haelt_crawl_delay_je_host_ein(site, db):
    ergebnis = Crawler(einst(f"{site}/index.html", max_tiefe=1), db).starten()
    zeiten = [r["zeit"] for r in Speicher(db).abrufe(ergebnis.lauf_id) if r["art"] == "seite"]
    assert len(zeiten) >= 5
    abstaende = [b - a for a, b in zip(zeiten, zeiten[1:])]
    # Crawl-delay der Test-Website: 0,2 s (kleine Toleranz für die Uhrauflösung).
    assert min(abstaende) >= 0.19, abstaende


def test_robots_unlesbar_sperrt_den_host(db):
    class Kaputt:
        anfragen: list[str] = []

        def abrufen(self, url, *, annehmen="text/html", nur_text=True):
            self.anfragen.append(url)
            return Antwort(url, 503, abruf.HTTP_5XX)

    holer = Kaputt()
    ergebnis = Crawler(einst("http://h.example/start"), db, holer).starten()
    assert holer.anfragen == ["http://h.example/robots.txt"]
    assert nach_url(db, ergebnis.lauf_id)["start"]["status"] == "uebersprungen"


def test_budget_abbruch_und_fortsetzen_ohne_doppelabruf(site, db):
    erster = Crawler(einst(f"{site}/index.html", max_seiten=3), db).starten()
    assert erster.status == "budget_erreicht"
    assert erster.zaehler["abgerufen"] == 3
    assert not [s for s in Speicher(db).seiten(erster.lauf_id) if s["status"] == "in_arbeit"]

    zweiter = Crawler(einst(f"{site}/index.html"), db).fortsetzen(erster.lauf_id)
    assert zweiter.status == "fertig" and zweiter.lauf_id == erster.lauf_id
    abrufe = seiten_abrufe(db, erster.lauf_id)
    assert set(abrufe.values()) == {1}, f"Doppelabruf nach Fortsetzen: {abrufe}"
    assert len(abrufe) == 9
    with pytest.raises(ValueError, match="bereits fertig"):
        Crawler(einst(f"{site}/index.html"), db).fortsetzen(erster.lauf_id)


def test_abgelaufene_lease_und_unterbrechung(site, db):
    class Unterbrecher(HttpAbrufer):
        zaehler = 0

        def abrufen(self, url, **kw):
            Unterbrecher.zaehler += 1
            if Unterbrecher.zaehler == 4:
                raise KeyboardInterrupt
            return super().abrufen(url, **kw)

    e = einst(f"{site}/index.html")
    with pytest.raises(KeyboardInterrupt):
        Crawler(e, db, Unterbrecher("OrakelTest/0.1", 2.0, 100_000)).starten()
    sp = Speicher(db)
    lauf = sp.letzter_lauf(nur_offen=True)
    assert lauf["status"] == "unterbrochen"
    assert not [s for s in sp.seiten(lauf["id"]) if s["status"] == "in_arbeit"]

    # Absturz nachstellen: eine Seite hängt mit abgelaufener Lease.
    wartend = next(s for s in sp.seiten(lauf["id"]) if s["status"] == "wartend")
    sp.seite_setzen(wartend["id"], status="in_arbeit", lease_bis=1.0)
    ergebnis = Crawler(Crawler.einstellungen_des_laufs(db, lauf["id"]), db).fortsetzen(lauf["id"])
    assert ergebnis.status == "fertig"
    assert set(seiten_abrufe(db, lauf["id"]).values()) == {1}
    assert len(seiten_abrufe(db, lauf["id"])) == 9


class Ersatz:
    """Abrufer-Ersatz: liefert je URL eine Folge vorbereiteter Antworten."""

    def __init__(self, folgen: dict[str, list[Antwort]]) -> None:
        self.folgen = {url: list(liste) for url, liste in folgen.items()}
        self.anfragen: list[str] = []

    def abrufen(self, url, *, annehmen="text/html", nur_text=True):
        self.anfragen.append(url)
        if url.endswith("/robots.txt"):
            return Antwort(url, 404, abruf.HTTP_4XX)
        liste = self.folgen[url]
        return liste.pop(0) if len(liste) > 1 else liste[0]


def _html(url: str) -> Antwort:
    return Antwort(url, 200, None, inhaltstyp="text/html", inhalt=b"<title>ok</title>")


@pytest.mark.parametrize("folge, status, anfragen", [
    ([Antwort("", 500, abruf.HTTP_5XX), Antwort("", 502, abruf.HTTP_5XX), None], "ok", 3),
    ([Antwort("", None, abruf.TIMEOUT)], "fehler", 3),
    ([Antwort("", 404, abruf.HTTP_4XX)], "fehler", 1),
    ([Antwort("", 429, abruf.HTTP_429, retry_after=0.0), None], "ok", 2),
    ([Antwort("", 429, abruf.HTTP_429, retry_after=999.0)], "fehler", 1),
    ([Antwort("", 200, abruf.ZU_GROSS)], "uebersprungen", 1),
])
def test_fehlerklassen_und_wiederholungen(db, folge, status, anfragen):
    url = "http://h.example/seite"
    holer = Ersatz({url: [a if a is not None else _html(url) for a in folge]})
    ergebnis = Crawler(einst(url, max_tiefe=0), db, holer).starten()
    seite = nach_url(db, ergebnis.lauf_id)["seite"]
    assert seite["status"] == status, seite["grund"]
    assert holer.anfragen.count(url) == anfragen
    assert ergebnis.status == "fertig"


def test_weiterleitungskette_endet_nach_fuenf_schritten(db):
    folgen = {f"http://h.example/s{i}": [Antwort("", 302, abruf.WEITERLEITUNG, ziel=f"/s{i + 1}")]
              for i in range(10)}
    holer = Ersatz(folgen)
    ergebnis = Crawler(einst("http://h.example/s0", max_tiefe=0), db, holer).starten()
    seiten = nach_url(db, ergebnis.lauf_id)
    assert seiten["s5"]["grund"].startswith("zu viele Weiterleitungen")
    assert "s6" not in seiten


def test_einstellungen_aus_config(monkeypatch):
    monkeypatch.setenv(KONTAKT_VARIABLE, "kontakt@example.invalid")
    e = aus_config({"start_urls": ["https://www.example.com/a"], "host_whitelist": ["www.example.com"],
                    "user_agent": "Bot/1"})
    assert e.host_whitelist == ("example.com",)
    assert e.user_agent == "Bot/1 (+kontakt@example.invalid)"
    assert e.max_laeufe == 3
    assert aus_config({"start_urls": ["https://www.example.com/a"],
                       "host_whitelist": ["example.com"], "max_laeufe": 2}).max_laeufe == 2
    for falsch in (
        {"start_urls": [], "host_whitelist": ["a.example"]},
        {"start_urls": ["https://a.example/"], "host_whitelist": []},
        {"start_urls": ["https://b.example/"], "host_whitelist": ["a.example"]},
        {"start_urls": ["mailto:x@a.example"], "host_whitelist": ["a.example"]},
        {"start_urls": ["https://a.example/"], "host_whitelist": ["a.example"], "max_seiten": 0},
        {"start_urls": ["https://a.example/"], "host_whitelist": ["a.example"], "max_laeufe": 0},
        {"start_urls": ["https://a.example/"], "host_whitelist": ["a.example"], "max_tiefe": 1.5},
        {"start_urls": ["https://a.example/"], "host_whitelist": ["a.example"], "timeout_sekunden": "x"},
        {"start_urls": "https://a.example/", "host_whitelist": ["a.example"]},
    ):
        with pytest.raises(ValueError):
            aus_config(falsch)
    with pytest.raises(ValueError):
        e.mit(max_seiten=0)
    with pytest.raises(ValueError):
        e.mit(max_laeufe=0)


def test_einstellungen_des_laufs_alter_lauf_ohne_max_laeufe(db):
    lauf_id = Speicher(db).lauf_anlegen({
        "start_urls": ["http://h.example/"], "host_whitelist": ["h.example"], "max_tiefe": 0})
    assert Crawler.einstellungen_des_laufs(db, lauf_id).max_laeufe == 3


def test_crawler_begrenzt_laeufe_auch_direkt(db):
    url = "http://h.example/zins"
    for _ in range(4):
        holer = Ersatz({url: [Antwort(url, 200, None, inhaltstyp="text/html",
                                         inhalt=b"<p>Leitzins</p>")]})
        ergebnis = Crawler(einst(url, max_laeufe=2, max_tiefe=0), db, holer).starten()
        assert ergebnis.status == "fertig"
    with db.conn() as c:
        ids = [int(r["id"]) for r in c.execute("SELECT id FROM crawler_laeufe ORDER BY id")]
        assert len(ids) == 2, "auch ohne stündlichen Takt bleiben höchstens max_laeufe"
        verwaist = c.execute("SELECT COUNT(*) FROM crawler_texte WHERE lauf_id NOT IN"
                             " (SELECT id FROM crawler_laeufe)").fetchone()[0]
        assert verwaist == 0
        konfiguration = c.execute("SELECT konfiguration FROM crawler_laeufe WHERE id = ?",
                                  (ids[-1],)).fetchone()[0]
    assert "max_laeufe" not in konfiguration, "Aufbewahrung ist kein Laufzustand"


def test_kommandozeile_start_und_stand(site, tmp_path, capsys):
    konfig = (Path(__file__).parents[1] / "config.toml").read_text(encoding="utf-8")
    db_pfad = (tmp_path / "cli.db").as_posix()
    assert 'db_pfad = "orakel.db"' in konfig
    konfig = konfig.replace('db_pfad = "orakel.db"', f'db_pfad = "{db_pfad}"', 1)
    konfig, ersetzt = re.subn(r"host_whitelist = \[[^\]]*\]", 'host_whitelist = ["127.0.0.1"]',
                              konfig, count=1)
    assert ersetzt == 1
    pfad = tmp_path / "config.toml"
    pfad.write_text(konfig, encoding="utf-8")
    befehl = ["--config", str(pfad), "crawler"]

    assert main([*befehl, "stand"]) == 1
    assert main([*befehl, "start", "--start-url", "https://de.wikipedia.org/wiki/Leitzins"]) == 2, \
        "Start-URL ausserhalb der Whitelist wird abgelehnt, ohne Abruf"
    assert main([*befehl, "start", "--start-url", f"{site}/index.html", "--max-tiefe", "0",
                 "-v"]) == 0
    ausgabe = capsys.readouterr().out
    assert "[ok]" in ausgabe and "Status: fertig" in ausgabe and "abgerufen: 1" in ausgabe
    assert main([*befehl, "stand"]) == 0
    assert main([*befehl, "fortsetzen"]) == 1
    assert "Kein offener Crawler-Lauf" in capsys.readouterr().out


def test_migration_0009_rueckweg_entfernt_nur_crawler_tabellen(tmp_path):
    import sqlite3

    from orakel.kern import migrationen

    pfad = tmp_path / "rueckweg.db"
    migrationen.anwenden(pfad)
    ergebnis = migrationen.zurueckrollen(pfad, bis=8)
    erwartet = [m.nummer for m in migrationen.dateien() if m.nummer > 8][::-1]
    assert ergebnis["zurueckgerollt"] == erwartet
    c = sqlite3.connect(pfad)
    try:
        tabellen = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        c.close()
    assert not {t for t in tabellen if t.startswith("crawler_")}
    assert {"kerzen", "artikel", "datenimporte"} <= tabellen


def test_lauf_speichert_text_zitate_und_folgt_zitat_verweisen(db):
    start = "http://h.example/artikel"
    html = ('<html lang="de"><title>Artikel</title><body><main><p>' + "Inhalt " * 40
            + '</p><blockquote cite="/rede">Wir handeln.</blockquote>'
            '<ol class="references"><li><a href="/quelle">Quelle</a> 2026</li></ol>'
            "</main></body></html>").encode()
    holer = Ersatz({start: [Antwort(start, 200, None, inhaltstyp="text/html", inhalt=html)],
                    "http://h.example/quelle": [_html("http://h.example/quelle")]})
    ergebnis = Crawler(einst(start, max_text_zeichen=50), db, holer).starten()
    assert ergebnis.status == "fertig"
    assert "http://h.example/quelle" in holer.anfragen, "Verweis aus Einzelnachweis wird verfolgt"

    seiten = nach_url(db, ergebnis.lauf_id)
    sid = seiten["artikel"]["id"]
    assert seiten["artikel"]["zeichenzahl"] > 50
    assert len(Speicher(db).text(sid)) == 50
    with db.conn() as c:
        assert c.execute("SELECT gekuerzt FROM crawler_texte WHERE seite_id = ?",
                         (sid,)).fetchone()[0] == 1
    zitate = [(z["art"], z["text"], z["quelle_url"]) for z in Speicher(db).zitate(ergebnis.lauf_id)]
    assert zitate == [("beleg", "Quelle 2026", "http://h.example/quelle"),
                      ("woertlich", "Wir handeln.", "http://h.example/rede")]
    kanten = {k["nach_url_norm"]: k["art"] for k in Speicher(db).kanten(ergebnis.lauf_id)}
    assert kanten["http://h.example/quelle"] == "zitat"


def test_nicht_html_text_wird_zeilenweise_gespeichert(db):
    start = "http://h.example/notiz.txt"
    holer = Ersatz({start: [Antwort(start, 200, None, inhaltstyp="text/plain",
                                    inhalt=b"  Erste   Zeile \n\n Zweite\n")]})
    ergebnis = Crawler(einst(start), db, holer).starten()
    seite = nach_url(db, ergebnis.lauf_id)["notiz.txt"]
    assert Speicher(db).text(seite["id"]) == "Erste Zeile\nZweite"
    assert seite["inhalt_hash"] == text_hash("erste zeile zweite")


def test_migration_0010_rueckweg_behaelt_crawler_grundtabellen(tmp_path):
    import sqlite3

    from orakel.kern import migrationen

    pfad = tmp_path / "rueckweg10.db"
    migrationen.anwenden(pfad)
    erwartet = [m.nummer for m in migrationen.dateien() if m.nummer > 9][::-1]
    assert migrationen.zurueckrollen(pfad, bis=9)["zurueckgerollt"] == erwartet
    c = sqlite3.connect(pfad)
    try:
        tabellen = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        spalten = {r[1] for r in c.execute("PRAGMA table_info(crawler_seiten)")}
    finally:
        c.close()
    assert {"crawler_laeufe", "crawler_seiten", "crawler_kanten"} <= tabellen
    assert not {"crawler_texte", "crawler_zitate"} & tabellen
    assert "duplikat_von" not in spalten
    migrationen.anwenden(pfad)
