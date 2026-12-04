"""``robots.txt`` je Host laden, im Lauf merken und auswerten (FR-4).

Regeln für nicht lesbare Dateien (vorsichtig ausgelegt):

- 2xx: Inhalt gilt (``Disallow``, ``Allow``, ``Crawl-delay``).
- 404, 410 und andere 4xx (ausser 401, 403, 429): keine Einschränkung.
- 401, 403: Host vollständig gesperrt.
- 429, 5xx, Zeitüberschreitung, Verbindungsfehler: Host in diesem Lauf
  gesperrt, weil die Regeln nicht feststellbar sind.
- 3xx: Weiterleitung wird verfolgt (höchstens fünf Schritte, nur auf erlaubte
  Hosts); sonst gesperrt.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from . import abruf
from .url import host_von

MAX_UMLEITUNGEN = 5


@dataclass(slots=True)
class Regel:
    """Ausgewertete ``robots.txt`` eines Hosts."""

    basis: str
    zustand: str          # "geladen", "keine", "gesperrt"
    grund: str
    http_status: int | None = None
    crawl_delay: float | None = None
    text: str | None = None
    _parser: RobotFileParser | None = None

    def erlaubt(self, url: str, user_agent: str) -> bool:
        if self.zustand == "keine":
            return True
        if self.zustand == "gesperrt" or self._parser is None:
            return False
        return self._parser.can_fetch(user_agent, url)


def basis_von(url: str) -> str:
    teile = urlsplit(url)
    return f"{teile.scheme.lower()}://{teile.netloc.lower()}"


def crawl_delay(text: str, user_agent: str) -> float | None:
    """``Crawl-delay`` für ``user_agent`` (sonst ``*``), auch mit Nachkommastellen.

    ``RobotFileParser.crawl_delay`` liest nur Ganzzahlen; ``Crawl-delay: 0.5``
    ginge dort verloren und der Abstand wäre zu kurz.
    """
    token = user_agent.split("/")[0].strip().lower()
    gruppe: list[str] = []
    in_regeln = False
    eigener: float | None = None
    allgemein: float | None = None
    for zeile in text.splitlines():
        zeile = zeile.split("#", 1)[0].strip()
        if ":" not in zeile:
            continue
        feld, wert = (teil.strip() for teil in zeile.split(":", 1))
        feld = feld.lower()
        if feld == "user-agent":
            if in_regeln:
                gruppe, in_regeln = [], False
            gruppe.append(wert.lower())
            continue
        in_regeln = True
        if feld != "crawl-delay":
            continue
        try:
            zahl = float(wert)
        except ValueError:
            continue
        if zahl < 0 or zahl != zahl or zahl == float("inf"):
            continue
        if any(agent != "*" and agent in token for agent in gruppe):
            eigener = zahl if eigener is None else eigener
        elif "*" in gruppe:
            allgemein = zahl if allgemein is None else allgemein
    return eigener if eigener is not None else allgemein


def auswerten(basis: str, text: str, user_agent: str, http_status: int | None = 200) -> Regel:
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    return Regel(basis=basis, zustand="geladen", grund="robots.txt gelesen",
                 http_status=http_status, crawl_delay=crawl_delay(text, user_agent),
                 text=text, _parser=parser)


class Robots:
    """Cache der Regeln je ``schema://host[:port]`` für einen Lauf."""

    def __init__(self, holen: Callable[[str], abruf.Antwort], user_agent: str,
                 host_erlaubt: Callable[[str], bool]) -> None:
        self._holen = holen
        self.user_agent = user_agent
        self._host_erlaubt = host_erlaubt
        self._cache: dict[str, Regel] = {}

    def regel(self, url: str) -> Regel:
        basis = basis_von(url)
        if basis not in self._cache:
            self._cache[basis] = self._laden(basis)
        return self._cache[basis]

    def erlaubt(self, url: str) -> bool:
        return self.regel(url).erlaubt(url, self.user_agent)

    def _laden(self, basis: str) -> Regel:
        ziel = f"{basis}/robots.txt"
        for _ in range(MAX_UMLEITUNGEN + 1):
            antwort = self._holen(ziel)
            status = antwort.http_status
            klasse = antwort.fehlerklasse
            if klasse is None:
                text = antwort.inhalt.decode(antwort.charset or "utf-8", errors="replace")
                return auswerten(basis, text, self.user_agent, status)
            if klasse == abruf.WEITERLEITUNG and antwort.ziel:
                naechstes = urljoin(ziel, antwort.ziel)
                if not self._host_erlaubt(host_von(naechstes)):
                    return Regel(basis, "gesperrt", "robots.txt leitet auf fremden Host um", status)
                ziel = naechstes
                continue
            if klasse == abruf.HTTP_4XX and status not in (401, 403):
                return Regel(basis, "keine", f"robots.txt fehlt (HTTP {status})", status)
            if status in (401, 403):
                return Regel(basis, "gesperrt", f"robots.txt verweigert (HTTP {status})", status)
            return Regel(basis, "gesperrt", f"robots.txt nicht lesbar ({klasse})", status)
        return Regel(basis, "gesperrt", "robots.txt: zu viele Weiterleitungen", None)
