"""HTTP-Abruf mit Zeitlimit, Grössenlimit und Fehlerklassen.

Weiterleitungen folgt der Abruf **nicht** selbst: Ein 3xx kommt als
``weiterleitung`` mit Ziel zurück, und der Lauf reiht das Ziel ein. So gelten
Whitelist, ``robots.txt`` und Abstand auch für jedes Weiterleitungsziel.
"""
from __future__ import annotations

import http.client
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import Message
from email.utils import parsedate_to_datetime
from typing import Protocol
from urllib.parse import urlsplit

BLOCK = 65_536

# Fehlerklassen. ``None`` bedeutet: 2xx, Inhalt vollständig gelesen.
WEITERLEITUNG = "weiterleitung"
TIMEOUT = "timeout"
VERBINDUNG = "verbindung"
ZU_GROSS = "zu_gross"
BINAER = "binaer"
HTTP_429 = "http_429"
HTTP_4XX = "http_4xx"
HTTP_5XX = "http_5xx"
HTTP_SONST = "http_sonst"
UNGUELTIG = "ungueltig"

# Diese Klassen dürfen wiederholt werden; alle anderen sind endgültig.
WIEDERHOLBAR = frozenset({TIMEOUT, VERBINDUNG, HTTP_5XX})


@dataclass(slots=True)
class Antwort:
    url: str
    http_status: int | None
    fehlerklasse: str | None
    inhaltstyp: str = ""
    charset: str | None = None
    inhalt: bytes = b""
    ziel: str | None = None
    retry_after: float | None = None
    dauer_ms: int = 0

    @property
    def ok(self) -> bool:
        return self.fehlerklasse is None


class Abrufer(Protocol):
    def abrufen(self, url: str, *, annehmen: str = "text/html",
                nur_text: bool = True) -> Antwort: ...


def retry_after_sekunden(wert: str | None, jetzt: datetime | None = None) -> float | None:
    """Wartezeit aus ``Retry-After`` (Sekunden oder HTTP-Datum), sonst ``None``."""
    if not wert:
        return None
    text = wert.strip()
    if text.isdigit():
        return float(text)
    try:
        zeitpunkt = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if zeitpunkt.tzinfo is None:
        zeitpunkt = zeitpunkt.replace(tzinfo=timezone.utc)
    jetzt = jetzt or datetime.now(timezone.utc)
    return max(0.0, (zeitpunkt - jetzt).total_seconds())


def ist_text(inhaltstyp: str) -> bool:
    """HTML, XHTML und ``text/*`` gelten als Text; alles andere als Binärdatei."""
    return inhaltstyp.startswith("text/") or inhaltstyp in (
        "application/xhtml+xml", "application/xml")


def _klasse_fuer_status(status: int) -> str | None:
    if 200 <= status < 300:
        return None
    if 300 <= status < 400:
        return WEITERLEITUNG
    if status == 429:
        return HTTP_429
    if 400 <= status < 500:
        return HTTP_4XX
    if 500 <= status < 600:
        return HTTP_5XX
    return HTTP_SONST


class _OhneWeiterleitung(urllib.request.HTTPRedirectHandler):
    """Lässt 3xx als ``HTTPError`` durch, statt ihm zu folgen."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


class HttpAbrufer:
    """Abruf über ``urllib`` aus der Standardbibliothek (keine Zusatzpakete)."""

    def __init__(self, user_agent: str, timeout_sekunden: float, max_bytes: int) -> None:
        self.user_agent = user_agent
        self.timeout = float(timeout_sekunden)
        self.max_bytes = int(max_bytes)
        self._opener = urllib.request.build_opener(_OhneWeiterleitung())

    def abrufen(self, url: str, *, annehmen: str = "text/html",
                nur_text: bool = True) -> Antwort:
        """Holt ``url``. Mit ``nur_text`` wird eine Binärdatei nicht gelesen."""
        start = time.monotonic()
        frist = start + self.timeout

        def fertig(**felder: object) -> Antwort:
            dauer = int((time.monotonic() - start) * 1000)
            return Antwort(url=url, dauer_ms=dauer, **felder)  # type: ignore[arg-type]

        if urlsplit(url).scheme.lower() not in ("http", "https"):
            return fertig(http_status=None, fehlerklasse=UNGUELTIG)
        try:
            anfrage = urllib.request.Request(url, headers={  # noqa: S310 - Schema oben auf http/https geprüft
                "User-Agent": self.user_agent,
                "Accept": f"{annehmen},*/*;q=0.1",
            })
        except ValueError:
            return fertig(http_status=None, fehlerklasse=UNGUELTIG)
        try:
            with self._opener.open(anfrage, timeout=self.timeout) as antwort:  # noqa: S310 - Schema oben auf http/https geprüft
                status = int(antwort.status)
                kopf: Message = antwort.headers
                typ = (kopf.get_content_type() or "").lower()
                charset = kopf.get_content_charset()
                laenge = kopf.get("Content-Length")
                if 200 <= status < 300 and nur_text and typ and not ist_text(typ):
                    return fertig(http_status=status, fehlerklasse=BINAER, inhaltstyp=typ)
                if laenge and laenge.isdigit() and int(laenge) > self.max_bytes:
                    return fertig(http_status=status, fehlerklasse=ZU_GROSS, inhaltstyp=typ)
                teile: list[bytes] = []
                gelesen = 0
                while True:
                    if time.monotonic() > frist:
                        return fertig(http_status=status, fehlerklasse=TIMEOUT, inhaltstyp=typ)
                    block = antwort.read(BLOCK)
                    if not block:
                        break
                    gelesen += len(block)
                    if gelesen > self.max_bytes:
                        return fertig(http_status=status, fehlerklasse=ZU_GROSS, inhaltstyp=typ)
                    teile.append(block)
                return fertig(http_status=status, fehlerklasse=_klasse_fuer_status(status),
                              inhaltstyp=typ, charset=charset, inhalt=b"".join(teile))
        except urllib.error.HTTPError as fehler:
            status = int(fehler.code)
            kopf = fehler.headers
            fehler.close()
            return fertig(
                http_status=status, fehlerklasse=_klasse_fuer_status(status),
                inhaltstyp=(kopf.get_content_type() or "").lower() if kopf else "",
                ziel=(kopf.get("Location") if kopf else None),
                retry_after=retry_after_sekunden(kopf.get("Retry-After") if kopf else None),
            )
        except urllib.error.URLError as fehler:
            grund = fehler.reason
            klasse = TIMEOUT if isinstance(grund, (TimeoutError, socket.timeout)) else VERBINDUNG
            return fertig(http_status=None, fehlerklasse=klasse)
        except (TimeoutError, socket.timeout):
            return fertig(http_status=None, fehlerklasse=TIMEOUT)
        except (http.client.HTTPException, OSError):
            return fertig(http_status=None, fehlerklasse=VERBINDUNG)
        except ValueError:
            return fertig(http_status=None, fehlerklasse=UNGUELTIG)
