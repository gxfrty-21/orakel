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
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import agents
from .betrieb import betrieb_health, betrieb_status
from .cockpit import cockpit_block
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
from .company.messaging import MessageRateLimitError, MessagingService
from .company.store import CompanyStore
from .config import Config, load_config
from .kern.db import Facts, initialisiere
from .globe import STANDARD_ZEITRAUM, baue_globe
from .intel import IntelNetz, auftrag_aendern, weiterleitung_aendern
from .knowledge import Vault
from .nexus.abruf import HttpCache
from .nexus.graph import ZEITRAEUME, graph_auffrischen, graph_daten
from .nexus.kalibrierung import kalibrierung_auffrischen, prognose_anlegen
from .nexus.missionen import Missionen
from .nexus.quellen import lade_register
from .nexus.raum import raum_daten
from .nexus.status import gesamt_status
from .kern.paper import tick
from .lauf_queue import OFFEN, anlegen_wenn_frei as lauf_anlegen, stand as lauf_stand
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
_SICHERHEITSKOEPFE = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


class KoerperZuGross(Exception):
    """Der Anfragekörper überschreitet MAX_JSON_BYTES."""


class NutzerFehler(ValueError):
    """Fehler mit bewusst formuliertem Text; dieser Text darf an den Client."""


def _fehler_text(exc: Exception) -> str:
    """Nur eigene Validierungsfehler im Klartext, alles andere anonym mit Fehler-ID.

    Ausnahmetexte können Pfade, SQL, Konfigurationswerte oder Datenbankinhalte
    enthalten. Sie bleiben deshalb im Log; der Client bekommt eine ID, mit der
    sich der Vorfall dort wiederfinden lässt.
    """
    if isinstance(exc, (NutzerFehler, ValueError, TypeError)):
        return str(exc)
    fehler_id = uuid.uuid4().hex
    LOGGER.exception("Interner Fehler %s (%s)", fehler_id, type(exc).__name__, exc_info=exc)
    return f"Interner Fehler ({fehler_id})"


def _fehler_code(exc: Exception) -> str:
    """Stabiler Code neben dem Text, damit Clients ohne Textvergleich reagieren."""
    if isinstance(exc, (NutzerFehler, ValueError, TypeError)):
        return "eingabe"
    return "interner_fehler"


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


def _bericht(cfg: Config) -> dict[str, Any]:
    """Baut den Bericht live aus der Fakten-Datenbank (Dashboard ist nur ein Spiegel)."""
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
    bericht["cockpit"] = cockpit_block(cfg, db)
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
               host: str | None = None, hintergrund: bool = True) -> FastAPI:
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
                               takt_aktiv=takt)
            takt_thread.start()
        try:
            yield
        finally:
            if takt_thread is not None:
                takt_thread.stoppe()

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
        antwort = await call_next(request)
        for name, wert in _SICHERHEITSKOEPFE.items():
            antwort.headers.setdefault(name, wert)
        # API-Antworten enthalten Betriebs- und Kontodaten; kein Proxy und
        # kein Browser darf sie zwischenspeichern.
        if request.url.path.startswith("/api/"):
            antwort.headers["Cache-Control"] = "no-store"
        return antwort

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
        return JSONResponse(_bericht(konfig), headers={"Cache-Control": "no-store"})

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
    def spider_crawler(lauf: int | None = None) -> JSONResponse:
        """Netz-Snapshot eines Crawler-Laufs (Standard: letzter) aus gespeicherten Daten."""
        from .crawler.netz import netz_snapshot

        snapshot = netz_snapshot(Facts(konfig.db_pfad), lauf)
        if lauf is not None and snapshot["lauf"] is None:
            return JSONResponse({"ok": False,
                                 "fehler": f"Crawler-Lauf {lauf} gibt es nicht",
                                 "code": "crawler_lauf_not_found"},
                                status_code=404)
        return JSONResponse(snapshot, headers={"Cache-Control": "no-store"})

    @app.get("/api/spider/crawler/text")
    def spider_crawler_text(lauf: int | None = None,
                            seite: int | None = None) -> JSONResponse:
        """Haupttext einer gecrawlten Seite mit Zitatstellen für den Textlauf."""
        from .crawler.netz import textlauf

        daten = textlauf(Facts(konfig.db_pfad), lauf, seite)
        if lauf is not None and daten["lauf"] is None:
            return JSONResponse({"ok": False,
                                 "fehler": f"Crawler-Lauf {lauf} gibt es nicht",
                                 "code": "crawler_lauf_not_found"},
                                status_code=404)
        if seite is not None and daten["seite"] is None:
            return JSONResponse({"ok": False,
                                 "fehler": f"Seite {seite} hat keinen gespeicherten Text",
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
        """Aktuelle Strategiegewichte und die Schleifenstufen aus echten Daten."""
        cfg = konfig
        return JSONResponse(lernen_laden(cfg.db_pfad),
                            headers={"Cache-Control": "no-store"})

    @app.post("/api/company/learning/refresh")
    def company_learning_refresh() -> JSONResponse:
        """Berechnet die Gewichte neu und schreibt eine Audit-Momentaufnahme."""
        cfg = konfig
        return JSONResponse(lernen_aktualisiere(cfg.db_pfad),
                            headers={"Cache-Control": "no-store"})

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
        dept: str | None = None,
        state: str | None = None,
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
        agent_id: str,
        scope: str | None = None,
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
    async def company_agent_memory_set(agent_id: str, request: Request) -> JSONResponse:
        """Legt einen persönlichen Eintrag an oder aktualisiert ihn."""
        cfg = konfig
        try:
            daten = await _json_koerper(request)
            if "value" not in daten:
                raise ValueError("value fehlt")
            eintrag = AgentMemory(CompanyStore(Facts(cfg.db_pfad))).set(
                agent_id, daten.get("scope") or "profile", daten.get("key"),
                daten.get("value"),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": "company_memory_invalid"}, status_code=400)
        return JSONResponse({"ok": True, "erinnerung": eintrag},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/company/agents/{agent_id}")
    def company_agent(agent_id: str) -> JSONResponse:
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
        agent: str | None = None,
        dept: str | None = None,
        thread_id: str | None = None,
        seit: str | None = None,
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
    def company_message(message_id: int) -> JSONResponse:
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
            ergebnis = MessagingService(CompanyStore(Facts(cfg.db_pfad))).send(
                sender=daten.get("from_agent"),
                recipient=daten.get("to_agent") or daten.get("to"),
                subject=daten.get("subject"),
                body=daten.get("body"),
                kind=str(daten.get("kind") or "status"),
                evidence=daten.get("evidence") or (),
                requires_ack=bool(daten.get("requires_ack", False)),
                priority=str(daten.get("priority") or "normal"),
                thread_id=daten.get("thread_id"),
                expires_at=daten.get("expires_at"),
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
    async def company_message_ack(message_id: int, request: Request) -> JSONResponse:
        """Bestätigt eine Nachricht als ihr Empfänger."""
        cfg = konfig
        try:
            daten = await _json_koerper(request)
            MessagingService(CompanyStore(Facts(cfg.db_pfad))).ack(
                message_id, daten.get("agent_id"),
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
        from .sekretariat import chat

        cfg = konfig
        try:
            daten = await _json_koerper(request)
        except (ValueError, TypeError) as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=400)
        try:
            ergebnis = chat(Facts(cfg.db_pfad), str(daten.get("sekretaer") or ""),
                            str(daten.get("text") or ""))
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        return JSONResponse({"ok": True, **ergebnis}, headers={"Cache-Control": "no-store"})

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
    def sitzung_protokolle(suche: str = "", entscheid: str = "", von: str = "",
                           bis: str = "", sortierung: str = "neu",
                           limit: int = Query(50, ge=1, le=200)) -> JSONResponse:
        from .sekretariat import protokolle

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
    def vault_suche_route(suche: str = "", von: str = "", bis: str = "",
                          sortierung: str = "neu",
                          limit: int = Query(50, ge=1, le=200),
                          entscheid: str = "") -> JSONResponse:
        from .sekretariat import vault_suche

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
            ergebnis = stimme(Facts(cfg.db_pfad), int(daten.get("index", -1)),
                              str(daten.get("entscheid") or ""))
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
            ergebnis = ueberstimmen(Facts(cfg.db_pfad), int(daten.get("index", -1)),
                                    str(daten.get("entscheid") or ""),
                                    str(daten.get("begruendung") or ""))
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
    def globe(zeitraum: str = STANDARD_ZEITRAUM) -> JSONResponse:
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
    def nexus_claims(status: str | None = None, limit: int = 50) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        erlaubt = {"bestätigt", "teilweise", "unbestätigt", "widersprüchlich"}
        if status and status not in erlaubt:
            return JSONResponse({"ok": False, "fehler": f"Unbekannter Status: {status}",
                                 "code": "nexus_filter_invalid"},
                                status_code=400)
        grenze = max(1, min(int(limit), 200))
        return JSONResponse({
            "claims": db.nexus_claims(grenze, status),
            "widersprueche": db.nexus_widersprueche(grenze),
            "statistik": db.nexus_claim_statistik(),
            "reputation": db.nexus_quellen_reputation(),
        }, headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/missionen")
    def nexus_missionen(limit: int = 20) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        grenze = max(1, min(int(limit), 100))
        return JSONResponse({
            "missionen": db.nexus_missionen(grenze),
            "statistik": db.nexus_mission_statistik(),
        }, headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/mission/{kennung}")
    def nexus_mission(kennung: str) -> JSONResponse:
        cfg = konfig
        mission = Facts(cfg.db_pfad).nexus_mission(kennung)
        if mission is None:
            return JSONResponse({"ok": False,
                                 "fehler": f"Unbekannte Mission: {kennung}",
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
            mission = Missionen(Facts(cfg.db_pfad),
                                vault=Vault(cfg.vault_ordner)).anlegen(
                str(daten.get("titel") or ""), str(daten.get("auftrag") or ""),
                str(daten.get("prioritaet") or "mittel"),
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=500)
        return JSONResponse({"ok": True, "mission": mission}, status_code=201)

    @app.post("/api/nexus/mission/{kennung}/lauf")
    def nexus_mission_lauf(kennung: str, max_tasks: int = 10) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        if db.nexus_mission(kennung) is None:
            return JSONResponse({"ok": False,
                                 "fehler": f"Unbekannte Mission: {kennung}",
                                 "code": "nexus_mission_not_found"},
                                status_code=404)
        grenze = max(1, min(int(max_tasks), 50))
        try:
            ergebnis = Missionen(db, vault=Vault(cfg.vault_ordner)).weiterarbeiten(
                max_tasks=grenze, kennung=kennung)
        except Exception as exc:
            db.ereignis("fehler", "Mission", f"{kennung} konnte nicht laufen: {exc}")
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=500)
        return JSONResponse({"ok": True, **ergebnis,
                             "mission": db.nexus_mission(kennung)},
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/graph")
    def nexus_graph(zeitraum: str = "7d") -> JSONResponse:
        cfg = konfig
        if zeitraum not in ZEITRAEUME:
            return JSONResponse(
                {"ok": False, "fehler": f"Unbekannter Zeitraum: {zeitraum}",
                 "code": "nexus_zeitraum_invalid"},
                status_code=400,
            )
        db = Facts(cfg.db_pfad)
        graph_auffrischen(db)
        return JSONResponse(graph_daten(db, zeitraum),
                            headers={"Cache-Control": "no-store"})

    @app.get("/api/nexus/raum")
    def nexus_raum(zeitraum: str = "7d") -> JSONResponse:
        cfg = konfig
        if zeitraum not in ZEITRAEUME:
            return JSONResponse(
                {"ok": False, "fehler": f"Unbekannter Zeitraum: {zeitraum}",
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
        ergebnis = kalibrierung_auffrischen(Facts(cfg.db_pfad))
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
            forecast = prognose_anlegen(
                Facts(cfg.db_pfad),
                str(daten.get("aussage") or ""),
                str(daten.get("erwartung") or ""),
                zeithorizont=str(daten.get("zeithorizont") or "24h"),
                konfidenz=float(daten.get("konfidenz", 0.5)),
                symbol=str(daten.get("symbol") or ""),
                toleranz_pct=float(daten.get("toleranz_pct", 0.1)),
                mission_kennung=daten.get("mission_kennung") or None,
                claim_id=(int(daten["claim_id"])
                          if daten.get("claim_id") is not None else None),
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc),
                                 "code": _fehler_code(exc)}, status_code=500)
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
    def starte_lauf(modus: str = "backtest", spider: bool = False) -> JSONResponse:
        """Legt nur einen Auftrag an; die Arbeit macht der Hintergrund-Arbeiter.

        Läuft bereits ein Auftrag, wird kein zweiter eingereiht: Die Antwort
        ist dann ``409`` und enthält die ID des offenen oder aktiven Laufs,
        damit die Oberfläche an ihn anknüpfen kann.
        """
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
    def lauf_status(lauf_id: int) -> JSONResponse:
        daten = lauf_stand(Facts(konfig.db_pfad), lauf_id)
        if daten is None:
            return JSONResponse({"ok": False, "fehler": "Lauf unbekannt",
                                 "code": "lauf_not_found"},
                                status_code=404)
        return JSONResponse({"ok": True, **daten}, headers={"Cache-Control": "no-store"})

    @app.post("/api/paper")
    def paper_tick() -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            ergebnis = tick(cfg, db)
        except Exception as exc:
            db.ereignis("fehler", "Takt", f"Paper-Takt über API fehlgeschlagen: {exc}")
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=500)
        return JSONResponse({"ok": True, **ergebnis})

    @app.post("/api/spider")
    def spider_lauf() -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            ergebnis = Spider(cfg, db, Vault(cfg.vault_ordner)).lauf()
        except Exception as exc:
            db.ereignis("fehler", "Spider", f"Recherche über API fehlgeschlagen: {exc}")
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=500)
        db.zustand_setzen("spider_letzter_lauf", ergebnis)
        try:
            netz = IntelNetz(cfg, db, Vault(cfg.vault_ordner))
            ergebnis["intel"] = {**netz.verarbeite(ergebnis.get("neue_ids") or []),
                                 **netz.lernschleife()}
        except Exception as exc:
            db.ereignis("fehler", "Intel", f"Intelligence über API fehlgeschlagen: {exc}")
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
        kennung = str(daten.get("kennung") or "").strip()
        status = str(daten.get("status") or "").strip()
        ergebnis = str(daten.get("ergebnis") or "")
        try:
            geaendert = auftrag_aendern(db, kennung, status, ergebnis)
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        if not geaendert:
            return JSONResponse({"ok": False,
                                 "fehler": f"Unbekannter Auftrag: {kennung}",
                                 "code": "intel_auftrag_not_found"},
                                status_code=404)
        db.ereignis("intel", "Forschungsauftrag", f"{kennung} · {status}: {ergebnis[:120]}")
        return JSONResponse({"ok": True, "kennung": kennung, "status": status})

    @app.post("/api/intel/weiterleitung")
    def intel_weiterleitung(kennung: str, abteilung: str, status: str) -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            geaendert = weiterleitung_aendern(db, kennung, abteilung, status)
        except ValueError as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=400)
        if not geaendert:
            return JSONResponse({"ok": False,
                                 "fehler": f"Unbekannte Weiterleitung: {kennung}",
                                 "code": "intel_weiterleitung_not_found"},
                                status_code=404)
        db.ereignis("intel", "Weiterleitung", f"{kennung} → {abteilung} · {status}")
        return JSONResponse({"ok": True, "kennung": kennung,
                             "abteilung": abteilung, "status": status})

    @app.post("/api/konferenz")
    def konferenz() -> JSONResponse:
        cfg = konfig
        db = Facts(cfg.db_pfad)
        try:
            protokoll = agents.konferenz(db, _kontext(cfg, db), erzwungen=True)
        except Exception as exc:
            return JSONResponse({"ok": False, "fehler": _fehler_text(exc), "code": _fehler_code(exc)}, status_code=500)
        return JSONResponse({"ok": True, "beschluss": protokoll.get("beschluss")})

    # Der Transport nutzt seine eigene Bearer-Authentifizierung und ist deshalb
    # von der Dashboard-Basic-Auth ausgenommen. Ohne Token bleibt er 503.
    registriere_transport(app, konfig)

    return app
