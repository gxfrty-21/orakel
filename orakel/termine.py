"""Veröffentlichungstermine: Feeds genau zum Termin abfragen (Schritt 7, «Pünktlich»).

SNB, BLS und BEA veröffentlichen ihre Termine als Kalenderdatei (iCal). Der
Dauerbetrieb lädt sie einmal täglich in ``veroeffentlichungstermine``. Ist ein
Termin erreicht (plus ``verzoegerung_sekunden``, damit der Feed nachziehen
kann), fragt der RSS-Spider gezielt die zugehörigen Feeds ab – alle
``abstand_sekunden`` erneut, bis eine neue Meldung da ist oder
``fenster_minuten`` vorbei sind. So kommen z. B. die US-Arbeitsmarktzahlen
(BLS, 8:30 New York) ohne die 15 Minuten Wartezeit des normalen Takts.

Nur offizielle, frei zugängliche Kalender; robots.txt gilt auch hier. Kein
Termin wird erfunden: Was nicht im Kalender steht, löst nichts aus.
"""
from __future__ import annotations

import hashlib
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .crawler.einstellungen import KONTAKT_VARIABLE
from .kern.db import Facts, jetzt

# Nicht genormte TZID-Namen, die Ämter verwenden (BLS: «US-Eastern»).
TZ_ALIAS = {"US-Eastern": "America/New_York", "US/Eastern": "America/New_York"}
MAX_BYTES = 2_000_000
VORAUS_TAGE = 60
USER_AGENT = "OrakelResearchBot/0.1 (Paper-Trading-Forschung)"

Abrufer = Callable[[str], bytes]


def _iso(zeit: datetime) -> str:
    """Einheitlich UTC auf die Sekunde: Zeichenkettenvergleich = Zeitvergleich."""
    return zeit.astimezone(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class Termin:
    uid: str
    titel: str
    zeitpunkt: datetime          # immer UTC


@dataclass(frozen=True, slots=True)
class Kalender:
    quelle: str
    url: str
    feeds: tuple[str, ...]


# ---------- iCal ----------
def _entfalten(text: str) -> list[str]:
    """RFC 5545: Fortsetzungszeilen beginnen mit Leerzeichen oder Tab."""
    zeilen: list[str] = []
    for zeile in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if zeile[:1] in (" ", "\t") and zeilen:
            zeilen[-1] += zeile[1:]
        else:
            zeilen.append(zeile)
    return zeilen


def _text(wert: str) -> str:
    return (wert.replace("\\n", " ").replace("\\N", " ").replace("\\,", ",")
            .replace("\\;", ";").replace("\\\\", "\\").strip())


def _zeit(parameter: dict[str, str], wert: str) -> datetime | None:
    """DTSTART → UTC. Ganztägige Einträge (VALUE=DATE) haben keine Uhrzeit: None."""
    if parameter.get("VALUE") == "DATE" or "T" not in wert:
        return None
    try:
        lokal = datetime.strptime(wert.rstrip("Z")[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        return None
    if wert.endswith("Z"):
        return lokal.replace(tzinfo=timezone.utc)
    tzid = parameter.get("TZID")
    if not tzid:
        return None                 # «schwebende» Zeit ohne Zone: nicht raten
    try:
        zone = ZoneInfo(TZ_ALIAS.get(tzid, tzid))
    except (ZoneInfoNotFoundError, ValueError):
        return None
    return lokal.replace(tzinfo=zone).astimezone(timezone.utc)


def ics_lesen(text: str) -> list[Termin]:
    """Termine mit Uhrzeit aus einer iCal-Datei; Einträge ohne Zeit fallen weg."""
    termine: list[Termin] = []
    ereignis: dict[str, tuple[dict[str, str], str]] | None = None
    for zeile in _entfalten(text):
        if zeile == "BEGIN:VEVENT":
            ereignis = {}
            continue
        if zeile == "END:VEVENT":
            if ereignis is not None and "DTSTART" in ereignis:
                zeit = _zeit(*ereignis["DTSTART"])
                titel = _text(ereignis.get("SUMMARY", ({}, ""))[1])
                if zeit is not None and titel:
                    uid = ereignis.get("UID", ({}, ""))[1].strip() or hashlib.sha256(
                        f"{titel}|{zeit.isoformat()}".encode()).hexdigest()[:24]
                    termine.append(Termin(uid, titel, zeit))
            ereignis = None
            continue
        if ereignis is None or ":" not in zeile:
            continue
        kopf, wert = zeile.split(":", 1)
        name, *rest = kopf.split(";")
        parameter = dict(p.split("=", 1) for p in rest if "=" in p)
        ereignis.setdefault(name.upper(), (parameter, wert))
    return termine


# ---------- Konfiguration ----------
def kalender_aus_config(abschnitt: dict[str, Any]) -> list[Kalender]:
    kalender: list[Kalender] = []
    for eintrag in abschnitt.get("kalender") or []:
        quelle = str(eintrag.get("quelle") or "").strip()
        url = str(eintrag.get("url") or "").strip()
        feeds = tuple(str(f).strip() for f in eintrag.get("feeds") or [] if str(f).strip())
        if not quelle or not url.startswith("https://") or not feeds:
            raise ValueError("config.toml: [[termine.kalender]] braucht quelle, https-url "
                             "und mindestens einen Feed")
        kalender.append(Kalender(quelle, url, feeds))
    return kalender


def _user_agent() -> str:
    kontakt = os.environ.get(KONTAKT_VARIABLE, "").strip()
    return f"{USER_AGENT} (+{kontakt})" if kontakt else USER_AGENT


def _abrufen_std(url: str) -> bytes:
    anfrage = urllib.request.Request(url, headers={"User-Agent": _user_agent()})  # noqa: S310 - URL aus config.toml (https geprüft)
    with urllib.request.urlopen(anfrage, timeout=15) as antwort:  # noqa: S310 - URL aus config.toml (https geprüft)
        return bytes(antwort.read(MAX_BYTES + 1))[:MAX_BYTES]


def _robots_erlaubt(url: str, abrufer: Abrufer) -> bool:
    teile = urlparse(url)
    parser = RobotFileParser()
    try:
        parser.parse(abrufer(f"{teile.scheme}://{teile.netloc}/robots.txt")
                     .decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as exc:
        return exc.code == 404      # keine Datei = keine Regel; 401/403/5xx = vorsichtig nein
    except (OSError, ValueError):
        return False                # nicht erreichbar: lieber nicht abrufen
    return parser.can_fetch(USER_AGENT, url)


# ---------- Laden ----------
def laden(db: Facts, kalender: Iterable[Kalender], abrufer: Abrufer | None = None,
          jetzt_utc: datetime | None = None) -> dict[str, Any]:
    """Lädt alle Kalender und speichert Termine von gestern bis ``VORAUS_TAGE``."""
    abrufer = abrufer or _abrufen_std
    jetzt_utc = jetzt_utc or datetime.now(timezone.utc)
    von, bis = jetzt_utc - timedelta(days=1), jetzt_utc + timedelta(days=VORAUS_TAGE)
    gespeichert, fehler = 0, []
    for k in kalender:
        try:
            if not _robots_erlaubt(k.url, abrufer):
                fehler.append(f"{k.quelle}: robots.txt verbietet {k.url}")
                continue
            termine = ics_lesen(abrufer(k.url).decode("utf-8", "replace"))
        except (OSError, ValueError, UnicodeError) as exc:  # ein defekter Kalender stoppt die anderen nicht
            fehler.append(f"{k.quelle}: {type(exc).__name__}: {str(exc)[:120]}")
            continue
        with db.conn() as c:
            for t in termine:
                if not von <= t.zeitpunkt <= bis:
                    continue
                c.execute(
                    "INSERT INTO veroeffentlichungstermine(quelle, uid, titel, zeitpunkt,"
                    " geladen_am) VALUES (?, ?, ?, ?, ?) ON CONFLICT(quelle, uid) DO UPDATE"
                    " SET titel = excluded.titel, zeitpunkt = excluded.zeitpunkt,"
                    " geladen_am = excluded.geladen_am WHERE erledigt_am IS NULL",
                    (k.quelle, t.uid, t.titel, _iso(t.zeitpunkt), jetzt()))
                gespeichert += 1
    if fehler:
        db.ereignis("warnung", "Termine", "; ".join(fehler)[:500])
    return {"termine": gespeichert, "fehler": fehler}


# ---------- Zum Termin abfragen ----------
def abarbeiten(db: Facts, kalender: Iterable[Kalender],
               spider_lauf: Callable[[list[str]], dict[str, Any]], *,
               jetzt_utc: datetime | None = None, verzoegerung_sekunden: int = 60,
               fenster_minuten: int = 30, abstand_sekunden: int = 120) -> dict[str, Any]:
    """Fragt für fällige Termine die Feeds ihrer Quelle ab. Ein Termin ist
    erledigt, sobald ein Lauf neue Meldungen brachte oder das Fenster vorbei ist."""
    jetzt_utc = jetzt_utc or datetime.now(timezone.utc)
    feeds_je_quelle: dict[str, list[str]] = {}
    for k in kalender:
        feeds_je_quelle.setdefault(k.quelle, [])
        feeds_je_quelle[k.quelle] += [f for f in k.feeds if f not in feeds_je_quelle[k.quelle]]
    reif = _iso(jetzt_utc - timedelta(seconds=verzoegerung_sekunden))
    grenze = _iso(jetzt_utc - timedelta(minutes=fenster_minuten))
    naechster = _iso(jetzt_utc - timedelta(seconds=abstand_sekunden))
    with db.conn() as c:
        # Fenster vorbei: abschliessen statt endlos weiterfragen.
        c.execute("UPDATE veroeffentlichungstermine SET erledigt_am = ?, ergebnis = CASE"
                  " WHEN versuche = 0 THEN 'verpasst (Betrieb lief nicht)'"
                  " ELSE 'keine neue Meldung im Fenster' END"
                  " WHERE erledigt_am IS NULL AND zeitpunkt < ?", (jetzt(), grenze))
        faellig = list(c.execute(
            "SELECT * FROM veroeffentlichungstermine WHERE erledigt_am IS NULL"
            " AND zeitpunkt <= ? AND (letzter_versuch IS NULL OR letzter_versuch <= ?)"
            " ORDER BY zeitpunkt, id", (reif, naechster)))
    neue_ids: list[int] = []
    erledigt: list[str] = []
    for quelle in dict.fromkeys(str(t["quelle"]) for t in faellig):
        termine = [t for t in faellig if t["quelle"] == quelle]
        feeds = feeds_je_quelle.get(quelle) or []
        ergebnis: dict[str, Any] = spider_lauf(feeds) if feeds else {"neu": 0, "neue_ids": []}
        neu = int(ergebnis.get("neu") or 0)
        neue_ids += [int(i) for i in ergebnis.get("neue_ids") or []]
        with db.conn() as c:
            for t in termine:
                c.execute("UPDATE veroeffentlichungstermine SET versuche = versuche + 1,"
                          " letzter_versuch = ?, erledigt_am = ?, ergebnis = ? WHERE id = ?",
                          (_iso(jetzt_utc), jetzt() if neu else None,
                           f"{neu} neue Meldung(en)" if neu else None, int(t["id"])))
        if neu:
            erledigt += [str(t["titel"]) for t in termine]
    return {"faellig": len(faellig), "neue_ids": neue_ids, "erledigt": erledigt}


def naechste(db: Facts, limit: int = 10, jetzt_utc: datetime | None = None) -> list[dict[str, Any]]:
    """Kommende Termine (für Anzeige und CLI)."""
    jetzt_utc = jetzt_utc or datetime.now(timezone.utc)
    with db.conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT quelle, titel, zeitpunkt, erledigt_am, ergebnis FROM veroeffentlichungstermine"
            " WHERE zeitpunkt >= ? ORDER BY zeitpunkt LIMIT ?", (_iso(jetzt_utc), limit))]
