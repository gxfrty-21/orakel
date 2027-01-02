"""Warteschlange für lange Engine-Läufe.

Der Endpunkt ``POST /api/lauf`` legt nur noch einen Auftrag in der Tabelle
``laeufe`` an und antwortet sofort mit 202 und der ID. Ein Hintergrund-Thread
nimmt die Aufträge einzeln auf und ruft die bestehende Pipeline auf; damit
blockiert kein Backtest mehr den Request-Thread und kein Proxy-Timeout bricht
einen Lauf ab, der ohnehin weiterliefe.

Der Status ist über ``GET /api/lauf/{id}`` abfragbar: ``offen``, ``aktiv``,
``fertig`` oder ``fehler``. Ein einzelner Arbeiter verarbeitet die Aufträge
nacheinander; die Reihenfolge ist die Reihenfolge des Eingangs.

Beim Start hält kein Prozess mehr einen Auftrag: Was dann noch auf ``aktiv``
steht, stammt von einem abgestürzten Vorgänger und wird als ``fehler`` mit
«Beim Neustart abgebrochen» beendet, damit kein halber Lauf als aktiv bleibt
und kein Lauf, der den Prozess abstürzen lässt, in einer Absturzschleife
landet. Ein neuer Auftrag startet danach sauber.
"""
from __future__ import annotations

import json
import logging
import multiprocessing
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from .kern.db import Facts, jetzt
from .zeitlimit import Zeitlauf, Zeitlimit

LOGGER = logging.getLogger(__name__)

OFFEN = "offen"
AKTIV = "aktiv"
FERTIG = "fertig"
FEHLER = "fehler"

# Ein Auftrag, der länger als das hier auf «aktiv» steht, kann nicht mehr von
# einem laufenden Arbeiter stammen: Der Prozess hängt oder ist abgestürzt.
HAENGE_GRENZE = timedelta(minutes=60)

# Alte Konstante bleibt für bestehende Datenbanken lesbar. ``versuche`` wird
# beim Start weiterhin hochgezählt; ein Absturzrest wird aber nicht mehr
# wiederholt, weil ``zuruecksetzen`` ihn als Fehler beendet.
MAX_VERSUCHE = 3

# Abgeschlossene Aufträge (fertig oder fehler) bleiben so lange in der Tabelle.
# Danach löscht sie die Aufbewahrung; laufende und offene Aufträge bleiben.
AUFBEWAHRUNG = timedelta(days=30)

# Höchstens so oft läuft die Aufbewahrung im Dauerbetrieb.
AUFBEWAHRUNG_TAKT = 3600.0

Engine = Callable[..., dict[str, Any]]


def _utc_wert(wert: datetime | None) -> datetime:
    """Vergleichszeitpunkt in UTC; naive Werte gelten als UTC."""
    zeitpunkt = wert or datetime.now(timezone.utc)
    if zeitpunkt.tzinfo is None:
        return zeitpunkt.replace(tzinfo=timezone.utc)
    return zeitpunkt.astimezone(timezone.utc)


def _zeitpunkt_wert(text: Any) -> datetime | None:
    """Liest einen ISO-Zeitstempel als UTC; naive Werte gelten als UTC."""
    if text is None:
        return None
    roh = str(text).strip()
    if not roh:
        return None
    try:
        zeitpunkt = datetime.fromisoformat(roh.replace("Z", "+00:00"))
    except ValueError:
        return None
    return _utc_wert(zeitpunkt)


def _einfuegen(c: sqlite3.Connection, modus: str, spider: bool) -> int:
    cur = c.execute(
        "INSERT INTO laeufe (status, modus, spider, erstellt) VALUES (?, ?, ?, ?)",
        (OFFEN, modus, int(bool(spider)), jetzt()),
    )
    return int(cur.lastrowid)


def anlegen(db: Facts, modus: str = "backtest", spider: bool = False) -> int:
    """Legt einen Auftrag an und liefert seine ID. Führt nichts aus."""
    with db.conn() as c:
        return _einfuegen(c, modus, spider)


def anlegen_wenn_frei(db: Facts, modus: str = "backtest",
                      spider: bool = False) -> tuple[int, str | None]:
    """Legt nur an, wenn kein Auftrag offen oder aktiv ist: ``(id, blockiert)``.

    Prüfung und Einfügen laufen in einer Schreibtransaktion (``BEGIN
    IMMEDIATE``). Zwei gleichzeitige Klicks sehen deshalb nacheinander denselben
    Stand: Der zweite bekommt die ID des ersten Auftrags und legt keinen
    weiteren an. ``blockiert`` ist ``None`` für einen neuen Auftrag, sonst der
    Status des Auftrags, der den Start verhindert.
    """
    with db.conn() as c:
        c.execute("BEGIN IMMEDIATE")
        zeile = c.execute(
            "SELECT id, status FROM laeufe WHERE status IN (?, ?) ORDER BY id LIMIT 1",
            (OFFEN, AKTIV),
        ).fetchone()
        if zeile is not None:
            return int(zeile["id"]), str(zeile["status"])
        return _einfuegen(c, modus, spider), None


def stand(db: Facts, lauf_id: int) -> dict[str, Any] | None:
    """Auftrag als Zeile; ``ergebnis`` ist ausgepackt, ``None`` ohne ID."""
    with db.conn() as c:
        zeile = c.execute("SELECT * FROM laeufe WHERE id = ?", (lauf_id,)).fetchone()
    if zeile is None:
        return None
    daten = dict(zeile)
    roh = daten.pop("ergebnis_json", None)
    daten["spider"] = bool(daten["spider"])
    daten["ergebnis"] = json.loads(roh) if roh else None
    return daten


def zuruecksetzen(db: Facts) -> list[int]:
    """Bricht Absturzreste beim Start ab; sie werden nicht wiederholt.

    Das läuft genau einmal nach dem Erwerb des Arbeiter-Locks, nicht in der
    Schleife. Ein früherer Prozess kann den Auftrag nicht mehr besitzen; der
    Zustand «aktiv» wäre eine Lüge. Der Auftrag wird deshalb als Fehler mit
    «beim Neustart abgebrochen» beendet. Danach ist die Warteschlange frei,
    und ein neuer Lauf startet sauber. Zurückgegeben werden die abgebrochenen
    IDs.
    """
    with db.conn() as c:
        ids = [int(zeile["id"]) for zeile in c.execute(
            "SELECT id FROM laeufe WHERE status = ? ORDER BY id", (AKTIV,))]
    for lauf_id in ids:
        scheitern(
            db, lauf_id,
            "Beim Neustart abgebrochen; ein neuer Lauf startet sauber",
        )
    if ids:
        gezeigt = ", ".join(str(i) for i in ids[:20])
        if len(ids) > 20:
            gezeigt += f", … ({len(ids)}) "
        db.ereignis(
            "warnung", "Lauf",
            f"{len(ids)} Auftrag/Aufträge standen beim Start auf «aktiv» und "
            f"wurden abgebrochen: {gezeigt}",
        )
    return ids


def verwerfe_haengende(db: Facts, *, grenze: timedelta = HAENGE_GRENZE,
                       jetzt_wert: datetime | None = None) -> list[int]:
    """Verbucht Aufträge, die im Betrieb länger als ``grenze`` «aktiv» sind.

    Ein Auftrag, der den Prozess nicht abstürzen lässt, aber nie zurückkommt,
    würde die Warteschlange sonst dauerhaft blockieren. Der Fehlertext nennt
    die Grenze. Beim Start ist das nicht nötig: Dort greift ``zuruecksetzen``.
    """
    grenz_zeit = _utc_wert(jetzt_wert) - grenze
    with db.conn() as c:
        zeilen = list(c.execute(
            "SELECT id, gestartet FROM laeufe "
            "WHERE status = ? AND gestartet IS NOT NULL ORDER BY id",
            (AKTIV,),
        ))
    ids = []
    for zeile in zeilen:
        gestartet = _zeitpunkt_wert(zeile["gestartet"])
        if gestartet is not None and gestartet <= grenz_zeit:
            ids.append(int(zeile["id"]))
    minuten = int(grenze.total_seconds() // 60)
    for lauf_id in ids:
        scheitern(
            db, lauf_id,
            f"Lauf blieb länger als {minuten} Minuten auf «aktiv» und wurde "
            "verworfen (Arbeiter hängen geblieben)",
        )
        db.ereignis("fehler", "Lauf",
                    f"Auftrag {lauf_id} hing auf «aktiv» und wurde als Fehler verbucht")
    return ids


def raeume_auf(db: Facts, *, frist: timedelta = AUFBEWAHRUNG,
               jetzt_wert: datetime | None = None) -> list[int]:
    """Löscht abgeschlossene Aufträge, die älter als ``frist`` sind.

    Gelöscht wird nur, was fertig oder fehlerhaft ist **und** ein ``beendet``
    vor der Grenze hat: offene und laufende Aufträge bleiben unberührt, ebenso
    Einträge ohne Endzeit (die wären kein abgeschlossener Lauf). Die Frist ist
    fest; sie hängt an ``beendet``, nicht an ``erstellt``, damit ein langer Lauf
    nach seinem Ende noch seine Frist behält.
    """
    grenz_zeit = _utc_wert(jetzt_wert) - frist
    with db.conn() as c:
        zeilen = list(c.execute(
            "SELECT id, beendet FROM laeufe WHERE status IN (?, ?) "
            "AND beendet IS NOT NULL ORDER BY id",
            (FERTIG, FEHLER),
        ))
        ids = []
        for zeile in zeilen:
            beendet = _zeitpunkt_wert(zeile["beendet"])
            if beendet is not None and beendet <= grenz_zeit:
                ids.append(int(zeile["id"]))
        if ids:
            c.executemany("DELETE FROM laeufe WHERE id = ?",
                          [(lauf_id,) for lauf_id in ids])
    if ids:
        db.ereignis("info", "Lauf",
                    f"Aufbewahrung: {len(ids)} abgeschlossene Aufträge älter als "
                    f"{int(frist.total_seconds() // 86400)} Tage gelöscht")
    return ids


def scheitern(db: Facts, lauf_id: int, fehler: str, *,
              nur_aktiv: bool = False) -> None:
    """Verbucht einen Fehler; ``nur_aktiv`` schützt vor späten Überschreibungen."""
    sql = "UPDATE laeufe SET status = ?, beendet = ?, fehler = ? WHERE id = ?"
    werte: list[Any] = [FEHLER, jetzt(), fehler[:500], lauf_id]
    if nur_aktiv:
        sql += " AND status = ?"
        werte.append(AKTIV)
    with db.conn() as c:
        c.execute(sql, werte)


def abschliessen(db: Facts, lauf_id: int, ergebnis: dict[str, Any], *,
                 nur_aktiv: bool = False) -> None:
    """Schließt ab; ``nur_aktiv`` verhindert ein spätes «fertig» nach Abbruch."""
    sql = ("UPDATE laeufe SET status = ?, beendet = ?, ergebnis_json = ?, "
           "fehler = NULL WHERE id = ?")
    werte: list[Any] = [FERTIG, jetzt(),
                        json.dumps(ergebnis, ensure_ascii=False), lauf_id]
    if nur_aktiv:
        sql += " AND status = ?"
        werte.append(AKTIV)
    with db.conn() as c:
        c.execute(sql, werte)


def _zusammenfassung(ergebnis: dict[str, Any]) -> dict[str, Any]:
    """Nur die Kennzahlen speichern; der volle Bericht liegt in dashboard.json."""
    return {
        "dauer": ergebnis.get("dauer_sekunden"),
        "validierungen": len(ergebnis.get("validierungen", []) or []),
        "plan": len(ergebnis.get("plan", []) or []),
        "fehler": len(ergebnis.get("fehler", []) or []),
    }


def _naechsten_beanspruchen(db: Facts) -> int | None:
    """Setzt den ältesten offenen Auftrag auf aktiv; nur ein Arbeiter gewinnt.

    Der Start zählt als Versuch; ``versuche`` begrenzt die Wiederholungen nach
    einem Absturz (``zuruecksetzen``).
    """
    with db.conn() as c:
        zeile = c.execute(
            "SELECT id FROM laeufe WHERE status = ? ORDER BY id LIMIT 1", (OFFEN,)
        ).fetchone()
        if zeile is None:
            return None
        lauf_id = int(zeile["id"])
        cur = c.execute(
            "UPDATE laeufe SET status = ?, gestartet = ?, versuche = versuche + 1 "
            "WHERE id = ? AND status = ?",
            (AKTIV, jetzt(), lauf_id, OFFEN),
        )
        return lauf_id if cur.rowcount == 1 else None


def _engine_prozess(verbindung: Any, cfg_pfad: str, modus: str, spider: bool) -> None:
    """Kindprozess: führt die echte Pipeline aus und sendet nur die Zusammenfassung."""
    try:
        from .pipeline import lauf as engine

        ergebnis = engine(cfg_pfad=cfg_pfad, modus=modus, mit_spider=spider)
        verbindung.send(("ok", _zusammenfassung(ergebnis)))
    except BaseException:  # noqa: BLE001 - Details bleiben im Kindprotokoll
        LOGGER.exception("Hintergrundlauf im Kindprozess fehlgeschlagen")
        try:
            verbindung.send(("fehler", "interner Fehler"))
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        try:
            verbindung.close()
        except OSError:
            pass


def _engine_mit_prozess(cfg_pfad: str, modus: str, spider: bool,
                        timeout: float | None) -> dict[str, Any]:
    """Startet die Pipeline in einem Prozess und beendet ihn bei Zeitablauf."""
    context = multiprocessing.get_context("spawn")
    eltern, kind = context.Pipe(duplex=False)
    prozess = context.Process(
        target=_engine_prozess, args=(kind, cfg_pfad, modus, spider),
        name="orakel-engine", daemon=True,
    )
    try:
        prozess.start()
        kind.close()
        if not eltern.poll(timeout):
            prozess.terminate()
            prozess.join(5)
            if prozess.is_alive():
                prozess.kill()
                prozess.join(2)
            raise Zeitlimit(float(timeout or 0), "Engine")
        kennung, wert = eltern.recv()
        if kennung != "ok":
            raise RuntimeError("Engine ist fehlgeschlagen")
        return wert
    finally:
        try:
            eltern.close()
        except OSError:
            pass
        if prozess.is_alive():
            prozess.terminate()
            prozess.join(5)


def verarbeite_einen(db: Facts, cfg_pfad: str = "config.toml",
                     engine: Engine | None = None,
                     timeout_sekunden: float | None = None) -> int | None:
    """Arbeitet den ältesten offenen Auftrag ab und liefert seine ID.

    Die echte Pipeline läuft in einem eigenen Prozess und wird bei Zeitablauf
    beendet. Ein injizierter ``engine`` (Tests) läuft in einem Daemon-Faden;
    nach dem Zeitlimit wird sein Ergebnis verworfen. Ohne offenen Auftrag
    passiert nichts.
    """
    lauf_id = _naechsten_beanspruchen(db)
    if lauf_id is None:
        return None
    auftrag = stand(db, lauf_id)
    grenze = (timeout_sekunden if timeout_sekunden is not None
              else HAENGE_GRENZE.total_seconds())
    try:
        if engine is None:
            zusammenfassung = _engine_mit_prozess(
                cfg_pfad, str(auftrag["modus"]), bool(auftrag["spider"]), grenze,
            )
        else:
            zeitlauf = Zeitlauf(
                lambda: engine(cfg_pfad=cfg_pfad, modus=auftrag["modus"],
                               mit_spider=auftrag["spider"]),
                name=f"lauf-{lauf_id}",
            ).starten()
            ergebnis = zeitlauf.warte(grenze)
            zusammenfassung = _zusammenfassung(ergebnis)
    except Zeitlimit:
        LOGGER.error("Auftrag %s überschritt das Zeitlimit", lauf_id)
        db.ereignis("fehler", "Lauf",
                    f"Auftrag {lauf_id}: Zeitlimit überschritten")
        scheitern(
            db, lauf_id,
            f"Zeitlimit von {grenze:g} s überschritten; der Lauf wurde abgebrochen",
            nur_aktiv=True,
        )
        return lauf_id
    except Exception:  # noqa: BLE001 - Auftrag scheitert, Arbeiter lebt weiter
        LOGGER.exception("Auftrag %s fehlgeschlagen", lauf_id)
        db.ereignis("fehler", "Lauf", f"Auftrag {lauf_id}: interner Fehler")
        scheitern(db, lauf_id, "Lauf fehlgeschlagen; Details im Serverlog",
                  nur_aktiv=True)
        return lauf_id
    abschliessen(db, lauf_id, zusammenfassung, nur_aktiv=True)
    return lauf_id
