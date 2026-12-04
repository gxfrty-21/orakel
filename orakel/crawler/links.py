"""Verweise aus HTML lesen — nur so viel, wie die Warteschlange braucht.

Schritt 1 liest Titel, ``<a href>`` mit Ankertext, ``rel`` und Position,
``<link rel="canonical">``, ``<base href>`` und ``<meta name="robots">``.
Haupttext, Zitate und Sprache folgen in Schritt 2.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser

MAX_ANKERTEXT = 300


@dataclass(slots=True)
class Verweis:
    href: str
    art: str              # "link" oder "canonical"
    ankertext: str
    position: int
    rel: str = ""

    @property
    def nofollow(self) -> bool:
        return "nofollow" in self.rel.lower().split()


@dataclass(slots=True)
class Seiteninhalt:
    titel: str = ""
    basis: str | None = None
    verweise: list[Verweis] = field(default_factory=list)
    meta_robots: str = ""

    @property
    def nofollow(self) -> bool:
        werte = {w.strip() for w in self.meta_robots.lower().split(",")}
        return bool(werte & {"nofollow", "none"})


class _Leser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.inhalt = Seiteninhalt()
        self._im_titel = False
        self._titel: list[str] = []
        self._anker: dict[str, str] | None = None
        self._ankertext: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {name.lower(): (wert or "") for name, wert in attrs}
        if tag == "title":
            self._im_titel = True
        elif tag == "base" and a.get("href") and self.inhalt.basis is None:
            self.inhalt.basis = a["href"].strip()
        elif tag == "meta" and a.get("name", "").lower() == "robots":
            self.inhalt.meta_robots = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split() and a.get("href"):
            self._verweis(a["href"], "canonical", "", a.get("rel", ""))
        elif tag == "a" and a.get("href"):
            self._anker_schliessen()
            self._anker = a
            self._ankertext = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._im_titel = False
        elif tag == "a":
            self._anker_schliessen()

    def handle_data(self, data: str) -> None:
        if self._im_titel:
            self._titel.append(data)
        if self._anker is not None:
            self._ankertext.append(data)

    def close(self) -> None:
        super().close()
        self._anker_schliessen()
        self.inhalt.titel = " ".join("".join(self._titel).split())[:500]

    def _anker_schliessen(self) -> None:
        if self._anker is None:
            return
        text = " ".join("".join(self._ankertext).split())[:MAX_ANKERTEXT]
        self._verweis(self._anker["href"], "link", text, self._anker.get("rel", ""))
        self._anker = None
        self._ankertext = []

    def _verweis(self, href: str, art: str, text: str, rel: str) -> None:
        self.inhalt.verweise.append(Verweis(href=href.strip(), art=art, ankertext=text,
                                            position=len(self.inhalt.verweise), rel=rel))


def lese_html(text: str) -> Seiteninhalt:
    leser = _Leser()
    leser.feed(text)
    leser.close()
    return leser.inhalt
