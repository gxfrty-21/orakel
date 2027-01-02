from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import secrets
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Callable

from fastapi import FastAPI, Path as ApiPath, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import agents
from .betrieb import betrieb_health, betrieb_status
from .cockpit import cockpit_block, loop_block
from .demo_order import handel_status
from .mt5_konto import hole_mt5_block
from .company.api import agent_detail as company_agent_detail
from .company.api import agenten as company_agenten
from .company.api import aufgaben as company_aufgaben
from .company.api import erinnerungen as company_erinnerungen
from .company.api import konferenz as company_konferenz
from .company.api import nachricht as company_nachricht
from .company.api import nachrichten as company_nachrichten
from .company.api import paper_guard as company_paper_guard
from .company.api import raeume as company_raeume
from .company.api import uebersicht as company_uebersicht
from .company.learning import aktualisiere as lernen_aktualisiere
from .company.learning import lade as lernen_laden
from .company.memory import AgentMemory
from .company.messaging import (
    KINDS,
    PRIORITIES,
    MessageRateLimitError,
    MessagingService,
)
from .company.store import CompanyStore
from .config import Config, load_config
from .kern.db import Facts, initialisiere, jetzt
from .globe import STANDARD_ZEITRAUM, ZEITRAEUME as GLOBE_ZEITRAEUME, baue_globe
from .intel import AUFTRAG_STATUS, IntelNetz, auftrag_aendern, weiterleitung_aendern
from .knowledge import Vault
from .nexus.abruf import HttpCache
from .nexus.graph import ZEITRAEUME, graph_auffrischen, graph_daten
from .nexus.kalibrierung import ERWARTUNGEN, kalibrierung_auffrischen, prognose_anlegen
from .nexus.missionen import PRIORITAETEN, Missionen
from .nexus.quellen import lade_register
from .nexus.raum import raum_daten
from .nexus.status import gesamt_status
from .kern.paper import tick
from .lauf_queue import OFFEN, anlegen_wenn_frei as lauf_anlegen, stand as lauf_stand
from .monitoring import initialisiere_sentry
from .report import baue_bericht
from .scheduler import Takt, _kontext
from .spider import Spider, netz_aus_artikeln
from .transport import TRANSPORT_PFAD, registriere_transport

STATIC = Path(__file__).parent / "web" / "static"
BERICHT = Path("dashboard.json")
_sperre = threading.Lock()
LOGGER = logging.getLogger(__name__)

# JSON-Bodies bleiben klein: Nachrichten sind auf 8.000 Zeichen begrenzt,
# Missionen und Prognosen brauchen wenige Felder. Die Grenze schützt den
# Speicher, bevor ein Handler den Body liest.
MAX_JSON_BYTES = 64 * 1024
MAX_TEXT = 4_000
_MAX_BODY_TEXT = 8_000

# Die Oberfläche lädt nur eigene Skripte. Die Google-Schriften brauchen eine
# Ausnahme für Stylesheet und Fontdateien; Inline-Styles setzt die Oberfläche
# vielfach über style=-Attribute und DOM-Eigenschaften. Inline-Skripte bleiben
# verboten. frame-ancestors schützt zusätzlich zu X-Frame-Options.
_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data: blob:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)
_SICHERHEITSKOEPFE = {
    "Content-Security-Policy": _CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


class KoerperZuGross(Exception):
    """Der Anfragekörper überschreitet MAX_JSON_BYTES."""


class NutzerFehler(ValueError):
    """Fehler mit bewusst formuliertem Text; dieser Text darf an den Client."""


def _sauber_text(text: str) -> str:
    """Entfernt Steuerzeichen und begrenzt die Länge einer Client-Meldung."""
    ohne_steuerung = "".join(
        zeichen for zeichen in str(text)
        if zeichen in "\n\t" or ord(zeichen) >= 32
    )
    return ohne_steuerung.strip()[:200] or "Ungültige Eingabe"


def _fehler_text(exc: Exception) -> str:
    """Nur Validierungstexte im Klartext; alles andere bleibt generisch.

    Eine Eingabemeldung ist für den Client gedacht. Sie wird von Steuerzeichen
    befreit und gekürzt. Interne Fehler laufen über ``_interner_fehler`` und
    bekommen eine Request-ID; ihr Text bleibt im Serverlog.
    """
    if isinstance(exc, (NutzerFehler, ValueError, TypeError)):
        return _sauber_text(str(exc))
    return "Ungültige Eingabe"


def _fehler_code(exc: Exception) -> str:
    """Stabiler Code neben dem Text, damit Clients ohne Textvergleich reagieren."""
    if isinstance(exc, (NutzerFehler, ValueError, TypeError)):
        return "eingabe"
    return "interner_fehler"


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "") or "")


def _antwort(request: Request, daten: dict[str, Any], *,
            status_code: int, headers: dict[str, str] | None = None) -> JSONResponse:
    """Fehlerantwort mit Request-ID; die ID steht auch im X-Request-ID-Kopf."""
    inhalt = dict(daten)
    kennung = _request_id(request)
    if kennung and "request_id" not in inhalt:
        inhalt["request_id"] = kennung
    return JSONResponse(
        inhalt, status_code=status_code,
        headers={"Cache-Control": "no-store", **(headers or {})},
    )


def _interner_fehler(request: Request, exc: Exception) -> JSONResponse:
    """Anonyme 500-Antwort. Details und Stacktrace bleiben ausschließlich im Log."""
    kennung = _request_id(request)
    LOGGER.exception("Interner Fehler %s (%s)", kennung, type(exc).__name__,
                     exc_info=exc)
    return _antwort(request, {
        "ok": False,
        "fehler": "Interner Fehler",
        "code": "interner_fehler",
        "request_id": kennung,
    }, status_code=500)


def _text_feld(daten: dict[str, Any], feld: str, *, pflicht: bool = True,
               max_laenge: int = MAX_TEXT, erlaubt: Any = None,
               standard: str | None = None) -> str | None:
    """Prüft ein Textfeld aus dem JSON-Body. Falsche Typen werden nicht gecastet."""
    wert = daten.get(feld)
    if wert is None:
        if pflicht:
            raise NutzerFehler(f"{feld} fehlt")
        return standard
    if not isinstance(wert, str):
        raise NutzerFehler(f"{feld} muss Text sein")
    text = wert.strip()
    if pflicht and not text:
        raise NutzerFehler(f"{feld} fehlt")
    if len(text) > max_laenge:
        raise NutzerFehler(f"{feld} ist zu lang (max. {max_laenge} Zeichen)")
    if erlaubt is not None and text not in erlaubt:
        raise NutzerFehler(f"{feld} ist ungültig")
    return text or standard


def _zahl_feld(daten: dict[str, Any], feld: str, *, standard: float | int,
               minimum: float | int, maximum: float | int,
               ganzzahl: bool = False) -> float | int:
    """Prüft eine Zahl aus dem JSON-Body; bool ist keine Zahl."""
    wert = daten.get(feld, standard)
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise NutzerFehler(f"{feld} muss eine Zahl sein")
    if ganzzahl and not isinstance(wert, int):
        raise NutzerFehler(f"{feld} muss eine ganze Zahl sein")
    if wert < minimum or wert > maximum:
        raise NutzerFehler(f"{feld} muss zwischen {minimum} und {maximum} liegen")
    return wert


def _flag_feld(daten: dict[str, Any], feld: str, standard: bool = False) -> bool:
    wert = daten.get(feld, standard)
    if not isinstance(wert, bool):
        raise NutzerFehler(f"{feld} muss true oder false sein")
    return wert


def _liste_feld(daten: dict[str, Any], feld: str, *, max_elemente: int,
                max_laenge: int) -> list[str]:
    wert = daten.get(feld)
    if wert is None:
        return []
    if not isinstance(wert, list) or any(not isinstance(eintrag, str) for eintrag in wert):
        raise NutzerFehler(f"{feld} muss eine Liste von Texten sein")
    if len(wert) > max_elemente:
        raise NutzerFehler(f"{feld} hat zu viele Einträge (max. {max_elemente})")
    texte = [eintrag.strip() for eintrag in wert]
    if any(not eintrag or len(eintrag) > max_laenge for eintrag in texte):
        raise NutzerFehler(f"{feld} enthält einen ungültigen Eintrag")
    return texte


def _angekuendigte_laenge(request: Request) -> int:
    """Liest Content-Length; ohne Angabe gilt 0. Negative Werte sind ungültig."""
    roh = str(request.headers.get("content-length", "")).strip()
    if not roh:
        return 0
    try:
        laenge = int(roh)
    except ValueError as exc:
        raise NutzerFehler("Content-Length ist keine Zahl") from exc
    if laenge < 0:
        raise NutzerFehler("Content-Length ist ungueltig")
    return laenge


def _zu_gross() -> JSONResponse:
    return JSONResponse(
        {"ok": False, "fehler": "Anfragekörper ist zu groß",
         "code": "koerper_zu_gross"},
        status_code=413,
    )


async def _json_koerper(request: Request) -> dict[str, Any]:
    """Liest einen JSON-Body bis MAX_JSON_BYTES und nur als Objekt.

    Die angekündigte Länge wird vor dem Lesen geprüft. Fehlt sie (chunked),
    stoppt das Lesen an derselben Grenze. Damit kann kein einzelner Aufruf
    den Speicher füllen, bevor die Fachprüfung greift.
    """
    if _angekuendigte_laenge(request) > MAX_JSON_BYTES:
        raise KoerperZuGross()
    roh = bytearray()
    async for teil in request.stream():
        roh.extend(teil)
        if len(roh) > MAX_JSON_BYTES:
            raise KoerperZuGross()
    try:
        daten = json.loads(bytes(roh) if roh else b"null")
    except ValueError as exc:
        raise NutzerFehler("Ungültiger JSON-Body") from exc
    if not isinstance(daten, dict):
        raise NutzerFehler("Ungültiger JSON-Body")
    return daten


def _basic_ok(kopf: str, benutzer: str, passwort: str) -> bool:
    """Prüft HTTP-Basic in konstanter Zeit. Leere Zugangsdaten sind nie gültig."""
    if not benutzer or not passwort or not kopf or not kopf.lower().startswith("basic "):
        return False
    try:
        roh = base64.b64decode(kopf.split(" ", 1)[1], validate=True).decode("utf-8")
    except ValueError:  # binascii.Error und UnicodeDecodeError sind ValueError
        return False
    name, trenner, pw = roh.partition(":")
    if not trenner:
        return False
    # Bytes statt str: compare_digest unterstützt keine Nicht-ASCII-Strings.
    return (secrets.compare_digest(name.encode("utf-8"), benutzer.encode("utf-8"))
            and secrets.compare_digest(pw.encode("utf-8"), passwort.encode("utf-8")))


def _bericht(
    cfg: Config,
    *,
    mt5_leser: Callable[[Config], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Baut den Bericht live aus SQLite und dem laufenden MT5-Terminal."""
    db = Facts(cfg.db_pfad)
    basis = db.zustand("bericht_basis") or {}
    bericht = baue_bericht(
        cfg, db,
        modus=basis.get("modus", "backtest"),
        datenquelle=basis.get("datenquelle", "kein Lauf"),
        qualitaet=basis.get("qualitaet") or [],
        plan=basis.get("plan") or [],
        fehler=basis.get("fehler") or [],
    )
    bericht["agenten"] = basis.get("agenten") or []
    bericht["markt"] = basis.get("markt") or {"symbole": [], "korrelation": []}
    konferenz = db.letzte_konferenz()
    bericht["konferenz"] = konferenz["protokoll"] if konferenz else basis.get("konferenz")
    spider = dict(db.zustand("spider_letzter_lauf") or {})
    spider.setdefault("artikel", [])
    # Ohne gespeicherten Spider-Lauf wurden noch keine Quellen gelesen.
    spider.setdefault("quellen", 0)
    status = db.zustand("spider_quellen_status") or {}
    if not spider.get("quellen_status") and status.get("quellen"):
        spider["quellen_status"] = status.get("quellen")
        spider["intervall_minuten"] = status.get("intervall_minuten")
        spider["stand"] = status.get("stand")
    spider.setdefault("quellen_status", [])
    spider.setdefault("intervall_minuten", None)
    if not spider["artikel"]:
        import json as _json

        zeilen = []
        for r in db.artikel(12):
            eintrag = dict(r)
            try:
                eintrag["symbole"] = ", ".join(_json.loads(eintrag.get("symbole") or "[]"))
            except (ValueError, TypeError):
                eintrag["symbole"] = ""
            # Alte Zeilen kennen keine Erkennungszeit; dann gilt der Abrufzeitpunkt.
            eintrag["erkannt"] = eintrag.get("erkannt") or eintrag.get("geholt")
            eintrag.setdefault("prioritaet", "")
            eintrag.setdefault("prioritaet_grund", "")
            zeilen.append(eintrag)
        spider["artikel"] = zeilen
    spider["statistik"] = db.artikel_statistik()
    # Netz-Snapshot und Lauf-Status kommen ausschließlich aus gespeicherten
    # Daten; die Ansicht soll nichts zeigen, was nicht in der Datenbank steht.
    spider["netz"] = netz_aus_artikeln([dict(r) for r in db.artikel(40)])
    spider["lauf"] = {
        "status": "gespeichert" if spider.get("stand") else "kein Lauf",
        "stand": spider.get("stand"),
        "quellen": spider.get("quellen", 0),
        "gelesen": spider.get("gelesen", 0),
        "neu": spider.get("neu", 0),
        "analysiert": spider.get("analysiert", 0),
        "fehler": len(spider.get("fehler") or []),
        "intervall_minuten": spider.get("intervall_minuten"),
    }
    bericht["spider"] = spider
    bericht["paper"] = {
        "letzter_tick": db.zustand("paper_letzter_tick"),
        "positionen": [dict(p) for p in db.positionen()],
        "konto": db.zustand("paper_konto"),
    }
    # Das Paper-Cockpit bleibt für den Trade-Marker in «Strategien» erhalten.
    bericht["cockpit"] = cockpit_block(cfg, db)
    # Die Übersicht liest ausschliesslich den MT5-Block; bei einem Lesefehler
    # bleibt er leer und die Oberfläche zeigt «–» statt Paper-Zahlen.
    mt5_block = hole_mt5_block(cfg, leser=mt5_leser)
    bericht["mt5"] = mt5_block
    bericht["loop"] = loop_block(cfg, db, mt5_block=mt5_block)
    bericht["handel"] = handel_status(cfg, mt5_block.get("konto"))
    return bericht


LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _startfreigabe(host: str | None) -> None:
    """Ohne Zugangsdaten darf der Server nur auf Loopback lauschen (fail-closed).

    Der Start auf einer externen Adresse ohne ``ORAKEL_AUTH_USER`` /
    ``ORAKEL_AUTH_PASS`` würde alle Endpunkte offen ins Netz stellen. Die
    frühere Ausnahme ``ORAKEL_ALLOW_NO_AUTH=1`` gibt es nicht mehr: Auch ein
    Neustart mit dieser Altlast darf keinen externen Bind ohne Login erzeugen.
    """
    if os.environ.get("ORAKEL_AUTH_USER", "").strip():
        return
    if host is None:
        return
    if host.strip().lower() not in LOOPBACK_HOSTS:
        raise RuntimeError(
            f"Start abgebrochen: Binde {host} ohne Login waere oeffentlich "
            "erreichbar.\n"
            "ORAKEL_AUTH_USER und ORAKEL_AUTH_PASS setzen (Docker: .env, "
            "Railway: Service-Variablen), oder nur lokal auf 127.0.0.1 "
            "starten."
        )


def create_app(cfg_pfad: str = "config.toml", takt: bool = False,
               host: str | None = None, hintergrund: bool = True,
               mt5_leser: Callable[[Config], dict[str, Any]] | None = None,
               taktplan_erforderlich: bool = False) -> FastAPI:
    initialisiere_sentry()
    _startfreigabe(host)
    # Konfiguration einmal je App laden; Endpunkte nutzen denselben Stand.
    konfig = load_config(cfg_pfad)
    takt_thread: Takt | None = None

    @asynccontextmanager
    async def _lebenszyklus(_app: FastAPI):
        nonlocal takt_thread
        # Schema und Migration nur beim Start, nicht bei jeder Anfrage.
        initialisiere(konfig.db_pfad)
        if hintergrund:
            # Ein einziger Hintergrund-Loop: Der Takt-Scheduler arbeitet auch
            # die Lauf-Warteschlange ab. Der Paper-Takt selbst bleibt opt-in.
            takt_thread = Takt(konfig, Facts(konfig.db_pfad), cfg_pfad=cfg_pfad,
                               takt_aktiv=takt,
                               taktplan_erforderlich=taktplan_erforderlich)
            takt_thread.start()
        try:
            yield
        finally:
            if takt_thread is not None:
                takt_thread.stoppe()
                # Der Lock wird im finally des Arbeiters freigegeben. Kurz
                # warten, damit ein Test- oder Neustart nicht auf ihn trifft;
                # ein wirklich hängender Lauf wird nicht hart beendet.
                takt_thread.join(timeout=5)

    app = FastAPI(
        title="Orakel Trading-Engine",
        version="0.2.0",
        lifespan=_lebenszyklus,
    )
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.middleware("http")
    async def _koerpergrenze(request: Request, call_next):
        # Vor jedem schreibenden Handler zählt die angekündigte Länge. Routen,
        # die JSON lesen, begrenzen zusätzlich den Stream selbst. Der Transport
        # hat seine eigene, größere Grenze.
        if (request.method not in ("GET", "HEAD", "OPTIONS")
                and request.url.path != TRANSPORT_PFAD):
            try:
                laenge = _angekuendigte_laenge(request)
            except NutzerFehler as exc:
                return JSONResponse(
                    {"ok": False, "fehler": _fehler_text(exc),
                     "code": "koerper_ungueltig"},
                    status_code=400,
                )
            if laenge > MAX_JSON_BYTES:
                return _zu_gross()
        try:
            return await call_next(request)
        except KoerperZuGross:
            return _zu_gross()

    auth_benutzer = os.environ.get("ORAKEL_AUTH_USER", "").strip()
    auth_passwort = os.environ.get("ORAKEL_AUTH_PASS", "")
    if bool(auth_benutzer) != bool(auth_passwort):
        raise RuntimeError("ORAKEL_AUTH_USER und ORAKEL_AUTH_PASS müssen gemeinsam gesetzt sein.")

    if auth_benutzer:
        @app.middleware("http")
        async def _auth(request: Request, call_next):
            # Health bleibt offen, damit Container- und Uptime-Prüfungen ohne Login funktionieren.
            if request.url.path in {"/api/health", TRANSPORT_PFAD}:
                return await call_next(request)
            if not _basic_ok(request.headers.get("authorization", ""),
                             auth_benutzer, auth_passwort):
                return JSONResponse(
                    {"ok": False, "fehler": "Anmeldung erforderlich",
                     "code": "anmeldung_erforderlich"},
                    status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Orakel", charset="UTF-8"'},
                )
            return await call_next(request)

    # CSRF-Schutz: Browser senden bei schreibenden Anfragen Origin/Referer mit.
    # Grundauthentifizierung wird automatisch angehängt, deshalb muss die
    # Herkunft geprüft werden, bevor eine POST-Route wirkt.
    erlaubte_herkuenfte = {
        eintrag.strip().rstrip("/")
        for eintrag in os.environ.get("ORAKEL_ERLAUBTE_ORIGINS", "").split(",")
        if eintrag.strip()
    }

    @app.middleware("http")
    async def _herkunft(request: Request, call_next):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            herkunft = (
                request.headers.get("origin")
                or request.headers.get("referer")
                or ""
            ).rstrip("/")
            if herkunft:
                basis = f"{request.url.scheme}://{request.url.netloc}"
                erlaubt = {basis} | erlaubte_herkuenfte
                if not any(
                    herkunft == eintrag or herkunft.startswith(eintrag + "/")
                    for eintrag in erlaubt
                ):
                    return JSONResponse(
                        {"ok": False, "fehler": "Ungueltige Herkunft",
                         "code": "herkunft_abgelehnt"},
                        status_code=403,
                    )
        return await call_next(request)

    @app.middleware("http")
    async def _sicherheitskoepfe(request: Request, call_next):
        # Die ID entsteht vor allen inneren Middlewares. So trägt auch eine
        # 401-, 403- oder 413-Antwort eine Kennung, mit der sie im Log steht.
        request.state.request_id = uuid.uuid4().hex
        try:
            antwort = await call_next(request)
        except Exception as exc:
            # Auch ein unerwarteter Fehler verlässt die App als neutrale
            # JSON-Antwort mit Kopfzeilen; Details bleiben im Log.
            antwort = _interner_fehler(request, exc)
        for name, wert in _SICHERHEITSKOEPFE.items():
            antwort.headers.setdefault(name, wert)
        antwort.headers.setdefault("X-Request-ID", request.state.request_id)
        # API-Antworten enthalten Betriebs- und Kontodaten; kein Proxy und
        # kein Browser darf sie zwischenspeichern.
        if request.url.path.startswith("/api/"):
            antwort.headers["Cache-Control"] = "no-store"
        return antwort

    @app.exception_handler(NutzerFehler)
    async def _eingabefehler(request: Request, exc: NutzerFehler):
        return _antwort(request, {
            "ok": False, "fehler": _fehler_text(exc), "code": "eingabe",
        }, status_code=400)

    @app.exception_handler(RequestValidationError)
    async def _validierungsfehler(request: Request, exc: RequestValidationError):
        """FastAPI-422 wird zu 400 mit Feldnamen, aber ohne die Rohwerte."""
        felder: list[str] = []
        for fehler in exc.errors()[:5]:
            ort = [str(teil) for teil in (fehler.get("loc") or ())
                   if str(teil) not in {"body", "query", "path", "header"}]
            name = ".".join(ort)
            if name and name not in felder:
                felder.append(name)
        text = "Ungültige Anfrage"
        if felder:
            text += ": " + ", ".join(felder)
        return _antwort(request, {
            "ok": False, "fehler": text, "code": "eingabe",
        }, status_code=400)


    @app.get("/")
    def index() -> FileResponse:
        # Der HTML-Einstieg trägt die versionierten Asset-URLs. Er darf deshalb
        # nicht heuristisch im Browser-Cache bleiben, sonst lädt ein bestehender
        # Browser weiterhin die alte main.js/style.css-Kette.
        return FileResponse(
            STATIC / "index.html",
            headers={"Cache-Control": "no-cache"},
        )

    @app.get("/api/report")
    def report() -> JSONResponse:
        return JSONResponse(_bericht(konfig, mt5_leser=mt5_leser),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/holdout/bericht")
    def holdout_bericht() -> JSONResponse:
        """Holdout-Öffnungen je Familie; rein lesend, ohne Auswahlwirkung."""
        from .holdout_bericht import bericht as holdout_daten

        try:
            daten = holdout_daten(konfig.db_pfad)
        except (OSError, ValueError) as fehler:
            return JSONResponse(
                {"ok": False, "fehler": str(fehler),
                 "code": "holdout_nicht_lesbar"},
                status_code=503,
            )
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.get("/api/spider/crawler")
    def spider_crawler(lauf: int | None = Query(None, ge=1)) -> JSONResponse:
        """Netz-Snapshot eines Crawler-Laufs (Standard: letzter) aus gespeicherten Daten."""
        from .crawler.netz import netz_snapshot

        snapshot = netz_snapshot(Facts(konfig.db_pfad), lauf)
        if lauf is not None and snapshot["lauf"] is None:
            return JSONResponse({"ok": False,
                                 "fehler": "Crawler-Lauf nicht gefunden",
                                 "code": "crawler_lauf_not_found"},
                                status_code=404)
        return JSONResponse(snapshot, headers={"Cache-Control": "no-store"})

    @app.get("/api/spider/crawler/text")
    def spider_crawler_text(lauf: int | None = Query(None, ge=1),
                            seite: int | None = Query(None, ge=1, le=10_000_000_000)
                            ) -> JSONResponse:
        """Haupttext einer gecrawlten Seite mit Zitatstellen für den Textlauf."""
        from .crawler.netz import textlauf

        daten = textlauf(Facts(konfig.db_pfad), lauf, seite)
        if lauf is not None and daten["lauf"] is None:
            return JSONResponse({"ok": False,
                                 "fehler": "Crawler-Lauf nicht gefunden",
                                 "code": "crawler_lauf_not_found"},
                                status_code=404)
        if seite is not None and daten["seite"] is None:
            return JSONResponse({"ok": False,
                                 "fehler": "Seite nicht gefunden",
                                 "code": "crawler_seite_not_found"},
                                status_code=404)
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.get("/api/company/overview")
    def company_overview() -> JSONResponse:
        """Kennzahlen, Agentenstatus und offene Aufgaben der Company-Schicht."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        return JSONResponse(company_uebersicht(store),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/learning")
    def company_learning() -> JSONResponse:
        """Strategiegewichte aus echten MT5-Demo-Trades und Schleifenstufen."""
        cfg = konfig
        mt5_block = hole_mt5_block(cfg, leser=mt5_leser)
        return JSONResponse(lernen_laden(cfg.db_pfad, mt5_block=mt5_block),
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/company/learning/refresh")
    def company_learning_refresh() -> JSONResponse:
        """Berechnet Gewichte aus echten MT5-Demo-Trades und speichert sie."""
        cfg = konfig
        mt5_block = hole_mt5_block(cfg, leser=mt5_leser)
        return JSONResponse(
            lernen_aktualisiere(cfg.db_pfad, mt5_block=mt5_block),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/api/company/paper-guard")
    def company_paper_guard_status() -> JSONResponse:
        """Paper-only-Status aus der aktuellen Konfiguration."""
        cfg = konfig
        return JSONResponse(company_paper_guard(cfg),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/agents")
    def company_agents() -> JSONResponse:
        """Alle 103 Profile mit Status, offenen Aufgaben und letzter Aufgabe."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        return JSONResponse(company_agenten(store),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/tasks")
    def company_tasks(
        dept: str | None = Query(None, max_length=20),
        state: str | None = Query(None, max_length=20),
        mindestprioritaet: int | None = Query(None, ge=0, le=100),
        limit: int = Query(100, ge=1, le=500),
    ) -> JSONResponse:
        """Aufgabenqueue; ohne Statusfilter nur offene Aufgaben."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        try:
            daten = company_aufgaben(store, dept=dept, state=state,
                                     mindestprioritaet=mindestprioritaet,
                                     limit=limit)
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "company_filter_invalid"}, status_code=400)
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.get("/api/company/agents/{agent_id}/memories")
    def company_agent_memories(
        agent_id: str = ApiPath(..., min_length=1, max_length=20,
                             pattern=r"^[A-Za-z0-9_.-]+$"),
        scope: str | None = Query(None, max_length=80),
        limit: int = Query(200, ge=1, le=500),
    ) -> JSONResponse:
        """Persönliche Gedächtniseinträge eines Agenten."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        daten = company_erinnerungen(store, agent_id, scope=scope, limit=limit)
        if daten is None:
            return JSONResponse({"ok": False, "fehler": "Agent nicht gefunden",
                                 "code": "company_agent_not_found"}, status_code=404)
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.post("/api/company/agents/{agent_id}/memories")
    async def company_agent_memory_set(
        request: Request,
        agent_id: str = ApiPath(..., min_length=1, max_length=20,
                             pattern=r"^[A-Za-z0-9_.-]+$"),
    ) -> JSONResponse:
        """Legt einen persönlichen Eintrag an oder aktualisiert ihn."""
        cfg = konfig
        try:
            daten = await _json_koerper(request)
            if "value" not in daten:
                raise NutzerFehler("value fehlt")
            scope = _text_feld(daten, "scope", pflicht=False,
                               max_laenge=80, standard="profile") or "profile"
            key = _text_feld(daten, "key", max_laenge=160)
            eintrag = AgentMemory(CompanyStore(Facts(cfg.db_pfad))).set(
                agent_id, scope, key, daten.get("value"),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "company_memory_invalid"}, status_code=400)
        return JSONResponse({"ok": True, "erinnerung": eintrag},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/agents/{agent_id}")
    def company_agent(
        agent_id: str = ApiPath(..., min_length=1, max_length=20,
                             pattern=r"^[A-Za-z0-9_.-]+$"),
    ) -> JSONResponse:
        """Profil, Historie, aktuelle Aufgabe und Nachrichten eines Agenten."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        daten = company_agent_detail(store, agent_id)
        if daten is None:
            return JSONResponse({"ok": False, "fehler": "Agent nicht gefunden",
                                 "code": "company_agent_not_found"}, status_code=404)
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.get("/api/company/messages")
    def company_messages(
        agent: str | None = Query(None, max_length=20),
        dept: str | None = Query(None, max_length=20),
        thread_id: str | None = Query(None, max_length=120),
        seit: str | None = Query(None, max_length=40),
        nur_offen: bool = False,
        limit: int = Query(100, ge=1, le=500),
    ) -> JSONResponse:
        """Nachrichten und Threads, filterbar nach Agent, Abteilung und Zeit."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        try:
            daten = company_nachrichten(store, agent=agent, dept=dept,
                                        thread_id=thread_id, seit=seit,
                                        nur_offen=nur_offen, limit=limit)
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "company_filter_invalid"}, status_code=400)
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.get("/api/company/messages/{message_id}")
    def company_message(message_id: int = ApiPath(..., ge=1)) -> JSONResponse:
        """Eine einzelne Nachricht mit Evidence und Quittungsstatus."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        daten = company_nachricht(store, message_id)
        if daten is None:
            return JSONResponse({"ok": False, "fehler": "Nachricht nicht gefunden",
                                 "code": "company_message_not_found"}, status_code=404)
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.post("/api/company/messages")
    async def company_message_send(request: Request) -> JSONResponse:
        """Sendet eine direkte, Abteilungs- oder Broadcast-Nachricht."""
        cfg = konfig
        try:
            daten = await _json_koerper(request)
            sender = _text_feld(daten, "from_agent", max_laenge=20)
            ziel = (_text_feld(daten, "to_agent", pflicht=False, max_laenge=200)
                    or _text_feld(daten, "to", pflicht=False, max_laenge=200))
            if not ziel:
                raise NutzerFehler("Empfänger fehlt")
            betreff = _text_feld(daten, "subject", max_laenge=200)
            inhalt = _text_feld(daten, "body", max_laenge=_MAX_BODY_TEXT)
            art = _text_feld(daten, "kind", pflicht=False, max_laenge=30,
                             erlaubt=KINDS, standard="status") or "status"
            prio = _text_feld(daten, "priority", pflicht=False, max_laenge=20,
                              erlaubt=PRIORITIES, standard="normal") or "normal"
            belege = _liste_feld(daten, "evidence", max_elemente=50,
                                 max_laenge=200)
            bestaetigung = _flag_feld(daten, "requires_ack", False)
            thread = _text_feld(daten, "thread_id", pflicht=False, max_laenge=120)
            ablauf = _text_feld(daten, "expires_at", pflicht=False, max_laenge=40)
            ergebnis = MessagingService(CompanyStore(Facts(cfg.db_pfad))).send(
                sender=sender,
                recipient=ziel,
                subject=betreff,
                body=inhalt,
                kind=art,
                evidence=belege,
                requires_ack=bestaetigung,
                priority=prio,
                thread_id=thread,
                expires_at=ablauf,
            )
        except MessageRateLimitError as exc:
            return JSONResponse(
                {"ok": False, "fehler": _fehler_text(exc),
                 "code": "company_message_rate_limited",
                 "retry_after": exc.retry_after, "limit": exc.limit},
                status_code=429,
                headers={"Retry-After": str(max(1, exc.retry_after)),
                         "Cache-Control": "no-store"},
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "company_message_invalid"}, status_code=400)
        ids = list(ergebnis.get("message_ids") or [])
        ergebnis["messages"] = [
            eintrag["nachricht"]
            for eintrag in (company_nachricht(CompanyStore(Facts(cfg.db_pfad)), i)
                            for i in ids)
            if eintrag
        ]
        return JSONResponse({"ok": True, **ergebnis},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/company/messages/{message_id}/ack")
    async def company_message_ack(
        request: Request,
        message_id: int = ApiPath(..., ge=1),
    ) -> JSONResponse:
        """Bestätigt eine Nachricht als ihr Empfänger."""
        cfg = konfig
        try:
            daten = await _json_koerper(request)
            agent = _text_feld(daten, "agent_id", max_laenge=20)
            MessagingService(CompanyStore(Facts(cfg.db_pfad))).ack(
                message_id, agent,
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "company_message_ack_invalid"}, status_code=400)
        formatiert = company_nachricht(CompanyStore(Facts(cfg.db_pfad)), message_id)
        return JSONResponse({"ok": True, **(formatiert or {})},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/rooms")
    def company_rooms() -> JSONResponse:
        """2D-Raumregister mit Abteilungen, Gemeinschafts- und Agentenräumen."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        return JSONResponse(company_raeume(store),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/conference/latest")
    def company_conference_latest() -> JSONResponse:
        """Letzte Konferenz mit Teilnahme, Beiträgen, Abstimmungen und Massnahmen."""
        cfg = konfig
        store = CompanyStore(Facts(cfg.db_pfad))
        return JSONResponse(company_konferenz(store),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/stream")
    async def company_stream(request: Request) -> StreamingResponse:
        """SSE-Snapshots für Status, Aufgaben, Nachrichten und Konferenz."""
        cfg = konfig

        async def snapshots():
            while True:
                if await request.is_disconnected():
                    break
                store = CompanyStore(Facts(cfg.db_pfad))
                daten = {
                    "overview": company_uebersicht(store),
                    "tasks": company_aufgaben(store, limit=100),
                    "messages": company_nachrichten(store, limit=50),
                    "conference": company_konferenz(store),
                }
                yield ("retry: 8000\nevent: snapshot\ndata: "
                       + json.dumps(daten, ensure_ascii=False) + "\n\n")
                await asyncio.sleep(8)

        return StreamingResponse(
            snapshots(), media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/sekretariat")
    def sekretariat() -> JSONResponse:
        from .sekretariat import SEKRETAERE, lage

        cfg = konfig
        db = Facts(cfg.db_pfad)
        return JSONResponse({
            "ok": True, "sekretaere": SEKRETAERE, "lage": lage(db),
            "chat": list(db.zustand("sekretariat_chat") or [])[-30:],
            "agenda": db.zustand("sekretariat_agenda"),
        }, headers={"Cache-Control": "no-store"})

    @app.post("/api/sekretariat/chat")
    async def sekretariat_chat(request: Request) -> JSONResponse:
        from .sekretariat import antwort

        cfg = konfig
        try:
            daten = await _json_koerper(request)
            sekretaer = _text_feld(daten, "sekretaer", max_laenge=20,
                                   erlaubt={"S1", "S2", "S3"})
            text = _text_feld(daten, "text", max_laenge=MAX_TEXT)
            db = Facts(cfg.db_pfad)
            antwort_text = antwort(db, str(sekretaer), str(text))
            verlauf = list(db.zustand("sekretariat_chat") or [])
            verlauf.append({
                "sekretaer": str(sekretaer),
                "frage": str(text),
                "antwort": antwort_text,
                "zeit": jetzt(),
            })
            verlauf = verlauf[-50:]
            db.zustand_setzen("sekretariat_chat", verlauf)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=400)
        return JSONResponse({"ok": True, "antwort": antwort_text,
                             "verlauf": verlauf[-30:]},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/sekretariat/agenda")
    def sekretariat_agenda() -> JSONResponse:
        from .sekretariat import agenda

        cfg = konfig
        return JSONResponse({"ok": True, **agenda(Facts(cfg.db_pfad))},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/sitzung")
    def sitzung_stand() -> JSONResponse:
        from .sekretariat import sitzung_mit_status

        cfg = konfig
        return JSONResponse({"ok": True, **sitzung_mit_status(Facts(cfg.db_pfad))},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/sitzung/protokolle")
    def sitzung_protokolle(
        suche: str = Query("", max_length=200),
        entscheid: str = Query("", max_length=20),
        von: str = Query("", max_length=10, pattern=r"^$|^\d{4}-\d{2}-\d{2}$"),
        bis: str = Query("", max_length=10, pattern=r"^$|^\d{4}-\d{2}-\d{2}$"),
        sortierung: str = Query("neu", max_length=10, pattern=r"^(neu|alt)$"),
        limit: int = Query(50, ge=1, le=200),
    ) -> JSONResponse:
        from .sekretariat import protokolle

        if entscheid and entscheid not in {"angenommen", "abgelehnt", "vertagt", "offen"}:
            raise NutzerFehler("entscheid ist ungültig")
        cfg = konfig
        treffer, gesamt = protokolle(Vault(cfg.vault_ordner), limit=limit,
                                     suche=suche, entscheid=entscheid, von=von,
                                     bis=bis, sortierung=sortierung)
        return JSONResponse({"ok": True, "protokolle": treffer, "gesamt": gesamt},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/vault/graph")
    def vault_graph_route() -> JSONResponse:
        cfg = konfig
        return JSONResponse({"ok": True, **Vault(cfg.vault_ordner).graph()},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/vault/suche")
    def vault_suche_route(
        suche: str = Query("", max_length=200),
        von: str = Query("", max_length=10, pattern=r"^$|^\d{4}-\d{2}-\d{2}$"),
        bis: str = Query("", max_length=10, pattern=r"^$|^\d{4}-\d{2}-\d{2}$"),
        sortierung: str = Query("neu", max_length=10, pattern=r"^(neu|alt)$"),
        limit: int = Query(50, ge=1, le=200),
        entscheid: str = Query("", max_length=20),
    ) -> JSONResponse:
        from .sekretariat import vault_suche

        if entscheid and entscheid not in {"angenommen", "abgelehnt", "vertagt", "offen"}:
            raise NutzerFehler("entscheid ist ungültig")
        cfg = konfig
        treffer, gesamt = vault_suche(Vault(cfg.vault_ordner), suche=suche,
                                      limit=limit, von=von, bis=bis,
                                      sortierung=sortierung, entscheid=entscheid)
        return JSONResponse({"ok": True, "treffer": treffer, "gesamt": gesamt},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/sitzung/start")
    def sitzung_start_route() -> JSONResponse:
        from .sekretariat import sitzung_start

        cfg = konfig
        return JSONResponse({"ok": True, **sitzung_start(Facts(cfg.db_pfad))},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/sitzung/stimme")
    async def sitzung_stimme(request: Request) -> JSONResponse:
        from .sekretariat import stimme

        cfg = konfig
        try:
            daten = await _json_koerper(request)
            if "index" not in daten:
                raise NutzerFehler("index fehlt")
            index = _zahl_feld(daten, "index", standard=0, minimum=0,
                               maximum=10_000, ganzzahl=True)
            entscheid = _text_feld(daten, "entscheid", max_laenge=20,
                                   erlaubt={"annehmen", "ablehnen", "vertagen"})
            ergebnis = stimme(Facts(cfg.db_pfad), int(index), str(entscheid))
        except (ValueError, TypeError, AttributeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        return JSONResponse({"ok": True, **ergebnis}, headers={"Cache-Control": "no-store"})

    @app.post("/api/sitzung/weiter")
    def sitzung_weiter_route() -> JSONResponse:
        from .sekretariat import sitzung_weiter

        cfg = konfig
        try:
            ergebnis = sitzung_weiter(Facts(cfg.db_pfad), Vault(cfg.vault_ordner))
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        return JSONResponse({"ok": True, **ergebnis}, headers={"Cache-Control": "no-store"})

    @app.post("/api/sitzung/ueberstimmen")
    async def sitzung_ueberstimmen(request: Request) -> JSONResponse:
        from .sekretariat import ueberstimmen

        cfg = konfig
        try:
            daten = await _json_koerper(request)
            if "index" not in daten:
                raise NutzerFehler("index fehlt")
            index = _zahl_feld(daten, "index", standard=0, minimum=0,
                               maximum=10_000, ganzzahl=True)
            entscheid = _text_feld(daten, "entscheid", max_laenge=20,
                                   erlaubt={"annehmen", "ablehnen", "vertagen"})
            begruendung = _text_feld(daten, "begruendung", pflicht=False,
                                     max_laenge=2_000) or ""
            ergebnis = ueberstimmen(Facts(cfg.db_pfad), int(index),
                                    str(entscheid), begruendung)
        except (ValueError, TypeError, AttributeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        return JSONResponse({"ok": True, **ergebnis}, headers={"Cache-Control": "no-store"})

    @app.post("/api/sitzung/abschluss")
    def sitzung_abschluss_route() -> JSONResponse:
        from .sekretariat import sitzung_abschluss

        cfg = konfig
        try:
            ergebnis = sitzung_abschluss(Facts(cfg.db_pfad), Vault(cfg.vault_ordner))
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        return JSONResponse({"ok": True, **ergebnis}, headers={"Cache-Control": "no-store"})

    @app.post("/api/sekretariat/bericht")
    def sekretariat_bericht() -> JSONResponse:
        from .sekretariat import bericht

        cfg = konfig
        eintrag = bericht(Facts(cfg.db_pfad), cfg, Vault(cfg.vault_ordner))
        return JSONResponse({"ok": True, **eintrag}, headers={"Cache-Control": "no-store"})

    @app.get("/api/globe")
    def globe(zeitraum: str = Query(STANDARD_ZEITRAUM, max_length=10)) -> JSONResponse:
        if zeitraum not in GLOBE_ZEITRAEUME:
            raise NutzerFehler("zeitraum ist ungültig")
        cfg = konfig
        return JSONResponse(baue_globe(cfg, Facts(cfg.db_pfad), zeitraum=zeitraum),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/status")
    def nexus_status() -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        daten = gesamt_status(HttpCache(cfg.db_pfad), lade_register(), db)
        # Letzter Nachtlauf samt Warnstatus; None, solange keiner lief.
        daten["nacht"] = db.zustand("nexus_nacht")
        return JSONResponse(daten, headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/claims")
    def nexus_claims(status: str | None = Query(None, max_length=30),
                     limit: int = Query(50, ge=1, le=200)) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        erlaubt = {"bestätigt", "teilweise", "unbestätigt", "widersprüchlich"}
        if status and status not in erlaubt:
            return JSONResponse({"ok": False, "fehler": "status ist ungültig",
                                 "code": "nexus_filter_invalid"},
                                status_code=400)
        grenze = limit
        return JSONResponse({
            "claims": db.nexus_claims(grenze, status),
            "widersprueche": db.nexus_widersprueche(grenze),
            "statistik": db.nexus_claim_statistik(),
            "reputation": db.nexus_quellen_reputation(),
        }, headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/missionen")
    def nexus_missionen(limit: int = Query(20, ge=1, le=100)) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        grenze = limit
        return JSONResponse({
            "missionen": db.nexus_missionen(grenze),
            "statistik": db.nexus_mission_statistik(),
        }, headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/mission/{kennung}")
    def nexus_mission(
        kennung: str = ApiPath(..., min_length=1, max_length=64,
                            pattern=r"^[A-Za-z0-9_-]+$"),
    ) -> JSONResponse:
        cfg = konfig
        mission = Facts(cfg.db_pfad).nexus_mission(kennung)
        if mission is None:
            return JSONResponse({"ok": False,
                                 "fehler": "Mission nicht gefunden",
                                 "code": "nexus_mission_not_found"},
                                status_code=404)
        return JSONResponse({"ok": True, "mission": mission},
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/nexus/mission")
    async def nexus_mission_anlegen(request: Request) -> JSONResponse:
        cfg = konfig
        try:
            daten = await _json_koerper(request)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=400)
        try:
            titel = _text_feld(daten, "titel", max_laenge=200)
            auftrag = _text_feld(daten, "auftrag", max_laenge=MAX_TEXT)
            prio = _text_feld(daten, "prioritaet", pflicht=False, max_laenge=20,
                              erlaubt=PRIORITAETEN, standard="mittel") or "mittel"
            mission = Missionen(Facts(cfg.db_pfad),
                                vault=Vault(cfg.vault_ordner)).anlegen(
                str(titel), str(auftrag), prio,
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        except Exception as exc:
            return _interner_fehler(request, exc)
        return JSONResponse({"ok": True, "mission": mission}, status_code=201)

    @app.post("/api/nexus/mission/{kennung}/lauf")
    def nexus_mission_lauf(
        request: Request,
        kennung: str = ApiPath(..., min_length=1, max_length=64,
                            pattern=r"^[A-Za-z0-9_-]+$"),
        max_tasks: int = Query(10, ge=1, le=50),
    ) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        if db.nexus_mission(kennung) is None:
            return JSONResponse({"ok": False,
                                 "fehler": "Mission nicht gefunden",
                                 "code": "nexus_mission_not_found"},
                                status_code=404)
        grenze = max_tasks
        try:
            ergebnis = Missionen(db, vault=Vault(cfg.vault_ordner)).weiterarbeiten(
                max_tasks=grenze, kennung=kennung)
        except Exception as exc:
            db.ereignis("fehler", "Mission",
                        f"{kennung}: interner Fehler beim Lauf")
            return _interner_fehler(request, exc)
        return JSONResponse({"ok": True, **ergebnis,
                             "mission": db.nexus_mission(kennung)},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/graph")
    def nexus_graph(zeitraum: str = Query("7d", max_length=10)) -> JSONResponse:
        cfg = konfig
        if zeitraum not in ZEITRAEUME:
            return JSONResponse(
                {"ok": False, "fehler": "zeitraum ist ungültig",
                 "code": "nexus_zeitraum_invalid"},
                status_code=400,
            )
        db = Facts(cfg.db_pfad)
        graph_auffrischen(db)
        return JSONResponse(graph_daten(db, zeitraum),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/raum")
    def nexus_raum(zeitraum: str = Query("7d", max_length=10)) -> JSONResponse:
        cfg = konfig
        if zeitraum not in ZEITRAEUME:
            return JSONResponse(
                {"ok": False, "fehler": "zeitraum ist ungültig",
                 "code": "nexus_zeitraum_invalid"},
                status_code=400,
            )
        return JSONResponse(
            raum_daten(Facts(cfg.db_pfad), zeitraum),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/api/nexus/kalibrierung")
    def nexus_kalibrierung() -> JSONResponse:
        cfg = konfig
        ergebnis = kalibrierung_auffrischen(Facts(cfg.db_pfad), cfg=cfg)
        return JSONResponse(
            {"ok": True, **ergebnis["statistik"],
             "intel": ergebnis["intel"],
             "neu_geprueft": ergebnis["neu_geprueft"]},
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/api/nexus/prognose")
    async def nexus_prognose(request: Request) -> JSONResponse:
        cfg = konfig
        try:
            daten = await _json_koerper(request)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=400)
        try:
            aussage = _text_feld(daten, "aussage", max_laenge=500)
            erwartung = _text_feld(daten, "erwartung", max_laenge=20,
                                   erlaubt=ERWARTUNGEN)
            zeithorizont = _text_feld(daten, "zeithorizont", pflicht=False,
                                      max_laenge=12, standard="24h") or "24h"
            konfidenz = _zahl_feld(daten, "konfidenz", standard=0.5,
                                   minimum=0.0, maximum=1.0)
            symbol = _text_feld(daten, "symbol", max_laenge=20)
            toleranz = _zahl_feld(daten, "toleranz_pct", standard=0.1,
                                  minimum=0.0, maximum=100.0)
            mission_kennung = _text_feld(daten, "mission_kennung", pflicht=False,
                                         max_laenge=64)
            claim_id = None
            if daten.get("claim_id") is not None:
                claim_id = int(_zahl_feld(daten, "claim_id", standard=1,
                                          minimum=1, maximum=2**31 - 1,
                                          ganzzahl=True))
            forecast = prognose_anlegen(
                Facts(cfg.db_pfad), str(aussage), str(erwartung),
                zeithorizont=str(zeithorizont),
                konfidenz=float(konfidenz),
                symbol=str(symbol),
                toleranz_pct=float(toleranz),
                mission_kennung=mission_kennung or None,
                claim_id=claim_id,
                cfg=cfg,
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        except Exception as exc:
            return _interner_fehler(request, exc)
        return JSONResponse({"ok": True, "prognose": forecast}, status_code=201)

    @app.get("/api/betrieb")
    def betrieb() -> JSONResponse:
        cfg = konfig
        return JSONResponse(betrieb_status(cfg, Facts(cfg.db_pfad)),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        store = CompanyStore(db)
        return {"ok": True, "letzter_lauf": db.zustand("letzter_lauf"),
                "halt": db.zustand("risiko_stopp"),
                "paper_tick": db.zustand("paper_letzter_tick"),
                "artikel": db.artikel_statistik()["gesamt"],
                # Kompakt und ohne Secrets; der volle Plan liegt hinter Login
                # unter /api/betrieb.
                "betrieb": betrieb_health(cfg, db),
                # Nur Kennzahlen, damit die Deploy-Nachprüfung die Schiffsdaten
                # ohne Login verifizieren kann.
                "schiff": store.schiff_zahlen(),
                # Railway setzt den SHA bei Deploys aus GitHub; die Nachprüfung
                # nach dem Deploy vergleicht ihn mit dem erwarteten Commit.
                "commit": os.environ.get("RAILWAY_GIT_COMMIT_SHA") or None}

    @app.post("/api/lauf", status_code=202)
    def starte_lauf(modus: str = Query("backtest", max_length=20),
                    spider: bool = False) -> JSONResponse:
        """Legt nur einen Auftrag an; die Arbeit macht der Hintergrund-Arbeiter.

        Läuft bereits ein Auftrag, wird kein zweiter eingereiht: Die Antwort
        ist dann ``409`` und enthält die ID des offenen oder aktiven Laufs,
        damit die Oberfläche an ihn anknüpfen kann.
        """
        if modus not in {"backtest", "paper", "simulation"}:
            raise NutzerFehler("modus ist ungültig")
        lauf_id, blockiert = lauf_anlegen(Facts(konfig.db_pfad), modus=modus, spider=spider)
        if blockiert is not None:
            return JSONResponse(
                {"ok": False, "id": lauf_id, "status": blockiert,
                 "fehler": "Ein Lauf ist bereits offen oder aktiv",
                 "code": "lauf_belegt"},
                status_code=409,
            )
        return JSONResponse({"ok": True, "id": lauf_id, "status": OFFEN},
                            status_code=202)

    @app.get("/api/lauf/{lauf_id}")
    def lauf_status(lauf_id: int = ApiPath(..., ge=1)) -> JSONResponse:
        daten = lauf_stand(Facts(konfig.db_pfad), lauf_id)
        if daten is None:
            return JSONResponse({"ok": False, "fehler": "Lauf unbekannt",
                                 "code": "lauf_not_found"},
                                status_code=404)
        return JSONResponse({"ok": True, **daten}, headers={"Cache-Control": "no-store"})

    @app.post("/api/paper")
    def paper_tick(request: Request) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            ergebnis = tick(cfg, db)
        except NutzerFehler as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "eingabe"}, status_code=400)
        except Exception as exc:
            db.ereignis("fehler", "Takt", "Paper-Takt über API: interner Fehler")
            return _interner_fehler(request, exc)
        return JSONResponse({"ok": True, **ergebnis})

    @app.post("/api/spider")
    def spider_lauf(request: Request) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            ergebnis = Spider(cfg, db, Vault(cfg.vault_ordner)).lauf()
        except Exception as exc:
            db.ereignis("fehler", "Spider", "Recherche über API: interner Fehler")
            return _interner_fehler(request, exc)
        db.zustand_setzen("spider_letzter_lauf", ergebnis)
        try:
            netz = IntelNetz(cfg, db, Vault(cfg.vault_ordner))
            ergebnis["intel"] = {**netz.verarbeite(ergebnis.get("neue_ids") or []),
                                 **netz.lernschleife()}
        except Exception:
            LOGGER.exception("Intelligence über API fehlgeschlagen")
            db.ereignis("fehler", "Intel", "Intelligence über API fehlgeschlagen")
            ergebnis["intel_fehler"] = "Intelligence konnte nicht aktualisiert werden"
        return JSONResponse({"ok": True, **ergebnis})

    @app.post("/api/intel/auftrag")
    async def intel_auftrag(request: Request) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            daten = await _json_koerper(request)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=400)
        try:
            kennung = _text_feld(daten, "kennung", max_laenge=64)
            status = _text_feld(daten, "status", max_laenge=30,
                                erlaubt=AUFTRAG_STATUS)
            ergebnis = _text_feld(daten, "ergebnis", pflicht=False,
                                  max_laenge=2_000) or ""
            geaendert = auftrag_aendern(db, str(kennung), str(status), ergebnis)
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        if not geaendert:
            return JSONResponse({"ok": False,
                                 "fehler": "Auftrag nicht gefunden",
                                 "code": "intel_auftrag_not_found"},
                                status_code=404)
        db.ereignis("intel", "Forschungsauftrag", f"{kennung} · {status}: {ergebnis[:120]}")
        return JSONResponse({"ok": True, "kennung": kennung, "status": status})

    @app.post("/api/intel/weiterleitung")
    def intel_weiterleitung(
        kennung: str = Query(..., min_length=1, max_length=64),
        abteilung: str = Query(..., min_length=1, max_length=80),
        status: str = Query(..., min_length=1, max_length=30),
    ) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            geaendert = weiterleitung_aendern(db, kennung, abteilung, status)
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        if not geaendert:
            return JSONResponse({"ok": False,
                                 "fehler": "Weiterleitung nicht gefunden",
                                 "code": "intel_weiterleitung_not_found"},
                                status_code=404)
        db.ereignis("intel", "Weiterleitung", f"{kennung} → {abteilung} · {status}")
        return JSONResponse({"ok": True, "kennung": kennung,
                             "abteilung": abteilung, "status": status})

    @app.post("/api/konferenz")
    def konferenz(request: Request) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            protokoll = agents.konferenz(db, _kontext(cfg, db), erzwungen=True)
        except Exception as exc:
            return _interner_fehler(request, exc)
        return JSONResponse({"ok": True, "beschluss": protokoll.get("beschluss")})

    # Der Transport nutzt seine eigene Bearer-Authentifizierung und ist deshalb
    # von der Dashboard-Basic-Auth ausgenommen. Ohne Token bleibt er 503.
    registriere_transport(app, konfig)

    return app
