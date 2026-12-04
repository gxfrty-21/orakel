"""Inhalt einer HTML-Seite lesen (FR-7): Titel, Haupttext, Verweise, Zitate, Sprache.

Ein Durchlauf mit ``html.parser`` aus der Standardbibliothek:

- **Haupttext**: Text aus ``<main>``, sonst ``<article>``, sonst ``<body>``,
  ohne Rahmen (``nav``, ``header``, ``footer``, ``aside``, Formulare, Skripte
  und bekannte Rahmen-Klassen wie Navigationsleisten oder «Bearbeiten»-Links).
  Blöcke (Absätze, Überschriften, Listenpunkte) werden zu Zeilen.
- **Verweise**: ``<a href>`` mit Ankertext, ``rel`` und Position. Ein Verweis in
  einem Zitat (``<blockquote>``, ``<q>``, ``<cite>``) oder in einer
  Einzelnachweis-Liste gilt als ``zitat``, sonst als ``link``; dazu
  ``<link rel="canonical">``.
- **Zitate**: wörtliche Zitate (``blockquote``, ``q``) mit Zeichenposition im
  Haupttext und Absatznummer, Belege aus Einzelnachweis-Listen mit ihrer
  Reihenfolge, jeweils mit Quell-URL, sofern angegeben.
- **Sprache**: ``lang``-Attribut von ``<html>``; fehlt es, eine offengelegte
  Heuristik über häufige Funktionswörter (de, en, fr, it). Unsicher = leer.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

MAX_ANKERTEXT = 300
MAX_ZITAT = 2000
MIN_HAUPTTEXT_BEREICH = 200   # kürzerer <main>/<article>-Text gilt als Rahmen

LEERE_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr",
})
RAHMEN_TAGS = frozenset({
    "nav", "header", "footer", "aside", "script", "style", "noscript", "form",
    "template", "svg", "button", "select", "textarea", "iframe", "object",
})
RAHMEN_ROLLEN = frozenset({"navigation", "banner", "contentinfo", "search", "complementary"})
# Bekannte Rahmen-Klassen (u. a. MediaWiki); offengelegt, nicht gelernt.
RAHMEN_KLASSEN = frozenset({
    "mw-editsection", "navbox", "noprint", "mw-jump-link", "catlinks", "printfooter",
    "mw-indicators", "toc", "vector-toc", "sidebar", "breadcrumb", "cookie-banner",
    "mw-cite-backlink",
})
BLOCK_TAGS = frozenset({
    "p", "div", "section", "article", "main", "li", "ul", "ol", "dl", "dt", "dd",
    "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "pre", "table", "tr", "br",
    "figure", "figcaption", "hr", "address",
})
BELEG_KLASSEN = frozenset({"references", "reflist", "footnotes", "endnotes", "bibliography"})

FUNKTIONSWOERTER = {
    "de": frozenset("der die das und ist nicht mit den von zu ein eine auf für sich dem des".split()),
    "en": frozenset("the and of to is in that for with on as are this by be it".split()),
    "fr": frozenset("le la les et des est du une pour que dans pas qui sur au".split()),
    "it": frozenset("il la di che e un una per non sono del della con nel gli".split()),
}


@dataclass(slots=True)
class Verweis:
    href: str
    art: str              # "link", "zitat" oder "canonical"
    ankertext: str
    position: int
    rel: str = ""
    rahmen: bool = False  # steht in Navigation, Kopf-/Fusszeile o. Ä., nicht im Haupttext

    @property
    def nofollow(self) -> bool:
        return "nofollow" in self.rel.lower().split()


@dataclass(slots=True)
class Zitat:
    art: str              # "woertlich" (blockquote/q) oder "beleg" (Einzelnachweis)
    text: str
    position: int         # Zeichenposition im Haupttext bzw. Reihenfolge der Belege
    absatz: int | None    # Absatznummer im Haupttext (nur wörtliche Zitate)
    quelle: str = ""      # cite-Attribut oder erster Verweis des Belegs


@dataclass(slots=True)
class Seiteninhalt:
    titel: str = ""
    basis: str | None = None
    meta_robots: str = ""
    lang_attribut: str = ""
    haupttext: str = ""
    verweise: list[Verweis] = field(default_factory=list)
    zitate: list[Zitat] = field(default_factory=list)

    @property
    def nofollow(self) -> bool:
        werte = {w.strip() for w in self.meta_robots.lower().split(",")}
        return bool(werte & {"nofollow", "none"})

    @property
    def sprache(self) -> str | None:
        if self.lang_attribut:
            code = self.lang_attribut.strip().lower().replace("_", "-").split("-")[0]
            if re.fullmatch(r"[a-z]{2,3}", code):
                return code
        return sprache_schaetzen(self.haupttext)

    @property
    def inhalt_hash(self) -> str:
        return text_hash(self.haupttext)


def text_hash(text: str) -> str:
    """Stabiler Hash des Haupttexts: Kleinschreibung, Leerraum zusammengefasst."""
    normal = " ".join(text.lower().split())
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()


def sprache_schaetzen(text: str, mindestens: int = 5) -> str | None:
    """Sprache über Funktionswörter; ``None``, wenn das Ergebnis unsicher ist."""
    woerter = re.findall(r"[a-zà-öø-ÿäöüß]+", text.lower())[:5000]
    if not woerter:
        return None
    zaehler = {code: sum(1 for w in woerter if w in liste)
               for code, liste in FUNKTIONSWOERTER.items()}
    rang = sorted(zaehler.items(), key=lambda kv: -kv[1])
    (bester, treffer), (_zweiter, zweite) = rang[0], rang[1]
    if treffer < mindestens or treffer < 1.5 * zweite:
        return None
    return bester


@dataclass(slots=True)
class _Knoten:
    tag: str
    rahmen: bool = False
    bereich: str = ""       # "main" oder "article"
    woertlich: bool = False
    beleg_liste: bool = False
    beleg_eintrag: bool = False
    zitat_quelle: str = ""


class _Leser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.inhalt = Seiteninhalt()
        self._stapel: list[_Knoten] = []
        self._body: list[str] = []
        self._bereiche: dict[str, list[str]] = {"main": [], "article": []}
        self._titel: list[str] = []
        self._im_titel = False
        self._anker: dict[str, str] | None = None
        self._ankertext: list[str] = []
        self._anker_zitat = False
        self._anker_rahmen = False
        self._woertlich: list[tuple[_Knoten, list[str]]] = []
        self._beleg: tuple[_Knoten, list[str], list[str]] | None = None
        self._belege = 0
        # (art, text, reihenfolge, cite, erster Beleg-Verweis)
        self._roh_zitate: list[tuple[str, str, int, str, str]] = []

    # ---------- Zustand ----------
    def _in_rahmen(self) -> bool:
        return any(k.rahmen for k in self._stapel)

    def _in_zitat(self) -> bool:
        return any(k.woertlich or k.beleg_liste or k.tag == "cite" for k in self._stapel)

    def _schreiben(self, text: str) -> None:
        if self._in_rahmen():
            return
        self._body.append(text)
        for name in {k.bereich for k in self._stapel if k.bereich}:
            self._bereiche[name].append(text)

    # ---------- Parser-Rückrufe ----------
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {name.lower(): (wert or "") for name, wert in attrs}
        klassen = set(a.get("class", "").lower().split())
        if tag == "html" and a.get("lang"):
            self.inhalt.lang_attribut = a["lang"]
        elif tag == "title":
            self._im_titel = True
        elif tag == "base" and a.get("href") and self.inhalt.basis is None:
            self.inhalt.basis = a["href"].strip()
        elif tag == "meta" and a.get("name", "").lower() == "robots":
            self.inhalt.meta_robots = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split() and a.get("href"):
            self._verweis(a["href"], "canonical", "", a.get("rel", ""))
        if tag in BLOCK_TAGS:
            self._schreiben("\n")
        if tag in LEERE_TAGS:
            return
        if tag == "a" and a.get("href"):
            self._anker_schliessen()
            self._anker = a
            self._ankertext = []
            self._anker_zitat = self._in_zitat()
            self._anker_rahmen = self._in_rahmen()
            # Quelle eines Belegs: erster Verweis ausserhalb des Rahmens, der
            # nicht nur innerhalb der Seite springt (z. B. Rücksprung «↑»).
            href = a["href"].strip()
            if (self._beleg is not None and not self._beleg[2] and not self._in_rahmen()
                    and not href.startswith("#")):
                self._beleg[2].append(href)
        knoten = _Knoten(
            tag=tag,
            rahmen=(tag in RAHMEN_TAGS or a.get("role", "").lower() in RAHMEN_ROLLEN
                    or bool(klassen & RAHMEN_KLASSEN) or "hidden" in a),
            bereich=("main" if tag == "main" or a.get("role", "").lower() == "main"
                     else "article" if tag == "article" else ""),
            woertlich=tag in ("blockquote", "q"),
            beleg_liste=bool(klassen & BELEG_KLASSEN),
            zitat_quelle=a.get("cite", ""),
        )
        if tag == "li" and (any(k.beleg_liste for k in self._stapel)
                            or a.get("id", "").startswith("cite_note")):
            knoten.beleg_eintrag = True
            if self._beleg is None:
                self._beleg = (knoten, [], [])
        if knoten.woertlich and not self._in_rahmen():
            self._woertlich.append((knoten, []))
        self._stapel.append(knoten)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._im_titel = False
        if tag == "a":
            self._anker_schliessen()
        if tag in BLOCK_TAGS:
            self._schreiben("\n")
        if tag in LEERE_TAGS or not any(k.tag == tag for k in self._stapel):
            return
        while self._stapel:
            knoten = self._stapel.pop()
            self._schliessen(knoten)
            if knoten.tag == tag:
                break

    def handle_data(self, data: str) -> None:
        if self._im_titel:
            self._titel.append(data)
            return              # der Titel gehört nicht zum Haupttext
        if self._anker is not None:
            self._ankertext.append(data)
        if self._in_rahmen():
            return
        for _knoten, puffer in self._woertlich:
            puffer.append(data)
        if self._beleg is not None:
            self._beleg[1].append(data)
        self._schreiben(data)

    def close(self) -> None:
        super().close()
        self._anker_schliessen()
        while self._stapel:
            self._schliessen(self._stapel.pop())
        self.inhalt.titel = " ".join("".join(self._titel).split())[:500]
        self._fertigstellen()

    # ---------- Abschluss einzelner Elemente ----------
    def _schliessen(self, knoten: _Knoten) -> None:
        if knoten.woertlich:
            for i, (k, puffer) in enumerate(self._woertlich):
                if k is knoten:
                    text = " ".join("".join(puffer).split())
                    if text:
                        self._roh_zitate.append(
                            ("woertlich", text, -1, knoten.zitat_quelle, ""))
                    del self._woertlich[i]
                    break
        if self._beleg is not None and self._beleg[0] is knoten:
            _k, teile, hrefs = self._beleg
            text = " ".join("".join(teile).split())
            if text:
                self._roh_zitate.append(("beleg", text, self._belege, "",
                                         hrefs[0] if hrefs else ""))
                self._belege += 1
            self._beleg = None

    def _anker_schliessen(self) -> None:
        if self._anker is None:
            return
        text = " ".join("".join(self._ankertext).split())[:MAX_ANKERTEXT]
        art = "zitat" if self._anker_zitat else "link"
        self._verweis(self._anker["href"], art, text, self._anker.get("rel", ""),
                      rahmen=self._anker_rahmen)
        self._anker = None
        self._ankertext = []
        self._anker_zitat = False

    def _verweis(self, href: str, art: str, text: str, rel: str, *, rahmen: bool = False) -> None:
        self.inhalt.verweise.append(Verweis(href=href.strip(), art=art, ankertext=text,
                                            position=len(self.inhalt.verweise), rel=rel,
                                            rahmen=rahmen))

    def _fertigstellen(self) -> None:
        """Haupttext wählen und die Zitatpositionen auf ihn umrechnen."""
        roh_body = "".join(self._body)
        quelle = roh_body
        for name in ("main", "article"):
            kandidat = "".join(self._bereiche[name])
            if len(" ".join(kandidat.split())) >= MIN_HAUPTTEXT_BEREICH:
                quelle = kandidat
                break
        zeilen = [" ".join(z.split()) for z in quelle.split("\n")]
        self.inhalt.haupttext = "\n".join(z for z in zeilen if z)
        haupt = self.inhalt.haupttext
        for art, text, reihenfolge, cite, beleg_href in self._roh_zitate:
            gekuerzt = text[:MAX_ZITAT]
            if art == "woertlich":
                position = haupt.find(gekuerzt[:200])
                absatz = haupt.count("\n", 0, position) if position >= 0 else None
                self.inhalt.zitate.append(Zitat("woertlich", gekuerzt, position, absatz, cite))
            else:
                self.inhalt.zitate.append(Zitat("beleg", gekuerzt, reihenfolge, None, beleg_href))


def lese_html(text: str) -> Seiteninhalt:
    leser = _Leser()
    leser.feed(text)
    leser.close()
    return leser.inhalt
