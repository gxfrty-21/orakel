"""Crawler-Tabellen in der Fakten-Datenbank (Migrationen 0009 bis 0011).

``crawler_seiten`` ist zugleich Warteschlange (Frontier, FR-2) und Ergebnis.
Eine Seite wird per Lease vergeben; stirbt der Prozess, läuft die Lease ab
und die Seite geht beim Fortsetzen zurück in die Warteschlange. Abgeschlossene
Seiten werden nie erneut vergeben.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from ..kern.db import Facts, jetzt
from .routing import LINK_FOLGEN, MENSCH, Entscheidung

WARTEND = "wartend"
IN_ARBEIT = "in_arbeit"
OK = "ok"
FEHLER = "fehler"
UEBERSPRUNGEN = "uebersprungen"
WEITERLEITUNG = "weiterleitung"
OFFEN = (WARTEND, IN_ARBEIT)

FREIGABE_OFFEN = "pending"
FREIGABE_JA = "ja"
FREIGABE_NEIN = "nein"

SEITEN_FELDER = frozenset({
    "status", "grund", "versuche", "lease_bis", "naechster_versuch", "http_status",
    "inhaltstyp", "bytes", "titel", "sprache", "zeichenzahl", "inhalt_hash", "geholt_am",
    "duplikat_von",
})


@dataclass(frozen=True, slots=True)
class Verweiseintrag:
    """Ein Verweis einer Seite; ``einreihen`` = Ziel in die Warteschlange."""

    norm: str
    ziel: str
    host: str
    art: str
    ankertext: str
    position: int
    rel: str
    einreihen: bool
    rahmen: bool = False
    prioritaet: float = 0.0
    entscheidung: Entscheidung | None = None


@dataclass(frozen=True, slots=True)
class Zitateintrag:
    art: str
    text: str
    position: int
    absatz: int | None
    quelle_url: str | None


class Speicher:
    def __init__(self, db: Facts) -> None:
        self.db = db

    # ---------- Läufe ----------
    def lauf_anlegen(self, konfiguration: dict[str, Any]) -> int:
        with self.db.conn() as c:
            cur = c.execute(
                "INSERT INTO crawler_laeufe(gestartet_am, konfiguration, status)"
                " VALUES (?, ?, 'laeuft')",
                (jetzt(), json.dumps(konfiguration, ensure_ascii=False, sort_keys=True)))
            return int(cur.lastrowid or 0)

    def lauf(self, lauf_id: int) -> sqlite3.Row | None:
        with self.db.conn() as c:
            row: sqlite3.Row | None = c.execute(
                "SELECT * FROM crawler_laeufe WHERE id = ?", (lauf_id,)).fetchone()
            return row

    def letzter_lauf(self, nur_offen: bool = False) -> sqlite3.Row | None:
        sql = ("SELECT * FROM crawler_laeufe WHERE status != 'fertig' ORDER BY id DESC LIMIT 1"
               if nur_offen else "SELECT * FROM crawler_laeufe ORDER BY id DESC LIMIT 1")
        with self.db.conn() as c:
            row: sqlite3.Row | None = c.execute(sql).fetchone()
            return row

    def lauf_setzen(self, lauf_id: int, status: str, *, beendet: bool) -> None:
        zaehler = json.dumps(self.zaehler(lauf_id), sort_keys=True)
        with self.db.conn() as c:
            c.execute("UPDATE crawler_laeufe SET status = ?, zaehler = ?, beendet_am = ?"
                      " WHERE id = ?", (status, zaehler, jetzt() if beendet else None, lauf_id))

    def laeufe_anzahl(self) -> int:
        with self.db.conn() as c:
            return int(c.execute("SELECT COUNT(*) FROM crawler_laeufe").fetchone()[0])

    def laeufe_begrenzen(self, behalten: int) -> int:
        """Löscht ältere Läufe samt Kinddaten und behält die neuesten ``behalten``.

        Die Fremdschlüssel-Kaskaden sind nur mit ``PRAGMA foreign_keys = ON``
        aktiv; die App-Verbindung setzt das nicht standardmäßig.
        """
        behalten = max(0, int(behalten))
        with self.db.conn() as c:
            c.execute("PRAGMA foreign_keys = ON")
            zu_alt = [int(r["id"]) for r in c.execute(
                "SELECT id FROM crawler_laeufe ORDER BY id DESC LIMIT -1 OFFSET ?",
                (behalten,)).fetchall()]
            for lauf_id in zu_alt:
                c.execute("DELETE FROM crawler_laeufe WHERE id = ?", (lauf_id,))
            return len(zu_alt)

    # ---------- Warteschlange ----------
    def einreihen(self, lauf_id: int, url: str, url_normal: str, host: str, tiefe: int,
                  umleitungen: int = 0, prioritaet: float = 0.0) -> tuple[int, bool]:
        """Reiht eine URL ein. Rückgabe: Seiten-ID und ob sie neu war."""
        with self.db.conn() as c:
            cur = c.execute(
                "INSERT OR IGNORE INTO crawler_seiten"
                "(lauf_id, url, url_normal, host, tiefe, umleitungen, status, prioritaet)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (lauf_id, url, url_normal, host, tiefe, umleitungen, WARTEND, prioritaet))
            if cur.rowcount:
                return int(cur.lastrowid or 0), True
            row = c.execute("SELECT id FROM crawler_seiten WHERE lauf_id = ? AND url_normal = ?",
                            (lauf_id, url_normal)).fetchone()
            return int(row["id"]), False

    def naechste(self, lauf_id: int, zeit: float, lease_sekunden: float) -> sqlite3.Row | None:
        """Vergibt die nächste fällige Seite per Lease.

        Reihenfolge: flachste Tiefe zuerst, darin die höchste Routing-Priorität,
        bei Gleichstand die Reihenfolge des Einreihens.
        """
        with self.db.conn() as c:
            c.execute("BEGIN IMMEDIATE")
            row: sqlite3.Row | None = c.execute(
                "SELECT * FROM crawler_seiten WHERE lauf_id = ? AND status = ?"
                " AND naechster_versuch <= ? ORDER BY tiefe, prioritaet DESC, id LIMIT 1",
                (lauf_id, WARTEND, zeit)).fetchone()
            if row is None:
                return None
            c.execute("UPDATE crawler_seiten SET status = ?, lease_bis = ? WHERE id = ?",
                      (IN_ARBEIT, zeit + lease_sekunden, row["id"]))
            return row

    def frueheste_faelligkeit(self, lauf_id: int) -> float | None:
        with self.db.conn() as c:
            wert = c.execute("SELECT MIN(naechster_versuch) FROM crawler_seiten"
                             " WHERE lauf_id = ? AND status = ?", (lauf_id, WARTEND)).fetchone()[0]
            return None if wert is None else float(wert)

    def leases_freigeben(self, lauf_id: int, zeit: float) -> int:
        """Abgelaufene Leases zurück in die Warteschlange (nach Absturz)."""
        with self.db.conn() as c:
            return c.execute(
                "UPDATE crawler_seiten SET status = ?, lease_bis = NULL"
                " WHERE lauf_id = ? AND status = ? AND (lease_bis IS NULL OR lease_bis < ?)",
                (WARTEND, lauf_id, IN_ARBEIT, zeit)).rowcount

    def seite_setzen(self, seite_id: int, **felder: Any) -> None:
        unbekannt = set(felder) - SEITEN_FELDER
        if unbekannt:
            raise ValueError(f"Unbekannte Seitenfelder: {sorted(unbekannt)}")
        spalten = ", ".join(f"{name} = ?" for name in felder)
        with self.db.conn() as c:
            c.execute(f"UPDATE crawler_seiten SET {spalten} WHERE id = ?",  # noqa: S608 - Spaltennamen nur aus SEITEN_FELDER, Werte als Parameter
                      (*felder.values(), seite_id))

    def duplikat_von(self, lauf_id: int, seite_id: int, inhalt_hash: str) -> int | None:
        """Frühere Seite desselben Laufs mit gleichem Haupttext, sonst ``None``."""
        with self.db.conn() as c:
            row = c.execute(
                "SELECT id FROM crawler_seiten WHERE lauf_id = ? AND inhalt_hash = ? AND id != ?"
                " AND status = ? AND duplikat_von IS NULL ORDER BY id LIMIT 1",
                (lauf_id, inhalt_hash, seite_id, OK)).fetchone()
            return int(row["id"]) if row else None

    def seite_mit_verweisen(self, lauf_id: int, seite_id: int, tiefe_ziel: int,
                            felder: dict[str, Any], verweise: list[Verweiseintrag],
                            haupttext: str | None = None, gekuerzt: bool = False,
                            zitate: list[Zitateintrag] | None = None,
                            entscheidung: Entscheidung | None = None) -> None:
        """Seitenergebnis, Text, Zitate, Entscheidungen, Kanten und neue Ziele in
        einer Transaktion."""
        unbekannt = set(felder) - SEITEN_FELDER
        if unbekannt:
            raise ValueError(f"Unbekannte Seitenfelder: {sorted(unbekannt)}")
        spalten = ", ".join(f"{name} = ?" for name in felder)
        with self.db.conn() as c:
            c.execute(f"UPDATE crawler_seiten SET {spalten} WHERE id = ?",  # noqa: S608 - Spaltennamen nur aus SEITEN_FELDER, Werte als Parameter
                      (*felder.values(), seite_id))
            if haupttext is not None:
                c.execute("INSERT OR REPLACE INTO crawler_texte(seite_id, lauf_id, haupttext,"
                          " gekuerzt) VALUES (?, ?, ?, ?)",
                          (seite_id, lauf_id, haupttext, int(gekuerzt)))
            c.execute("DELETE FROM crawler_zitate WHERE seite_id = ?", (seite_id,))
            c.executemany(
                "INSERT INTO crawler_zitate(lauf_id, seite_id, art, text, position, absatz,"
                " quelle_url) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(lauf_id, seite_id, z.art, z.text, z.position, z.absatz, z.quelle_url)
                 for z in zitate or []])
            if entscheidung is not None:
                self._entscheidung_eintragen(c, lauf_id, seite_id, entscheidung, {})
            for v in verweise:
                nach_id: int | None = None
                if v.entscheidung is not None:
                    self._entscheidung_eintragen(
                        c, lauf_id, seite_id, v.entscheidung,
                        {"ziel": v.ziel, "host": v.host, "tiefe": tiefe_ziel,
                         "ankertext": v.ankertext})
                if v.einreihen:
                    c.execute(
                        "INSERT OR IGNORE INTO crawler_seiten(lauf_id, url, url_normal, host,"
                        " tiefe, status, prioritaet) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (lauf_id, v.ziel, v.norm, v.host, tiefe_ziel, WARTEND, v.prioritaet))
                    c.execute(
                        "UPDATE crawler_seiten SET prioritaet = MAX(prioritaet, ?)"
                        " WHERE lauf_id = ? AND url_normal = ? AND status = ?",
                        (v.prioritaet, lauf_id, v.norm, WARTEND))
                    nach_id = int(c.execute(
                        "SELECT id FROM crawler_seiten WHERE lauf_id = ? AND url_normal = ?",
                        (lauf_id, v.norm)).fetchone()["id"])
                c.execute(
                    "INSERT INTO crawler_kanten(lauf_id, von_seite_id, nach_url_norm,"
                    " nach_seite_id, art, ankertext, position, rel)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (lauf_id, seite_id, v.norm, nach_id, v.art, v.ankertext or None,
                     v.position, v.rel or None))

    # ---------- Entscheidungen und Freigaben ----------
    @staticmethod
    def _entscheidung_eintragen(c: sqlite3.Connection, lauf_id: int, seite_id: int,
                                e: Entscheidung, kontext: dict[str, Any]) -> int | None:
        """Je Lauf, Gegenstand und Bezug zählt die erste Entscheidung; Route
        ``human`` legt eine offene Freigabe an. Rückgabe: ID oder ``None``."""
        e.pruefen()
        cur = c.execute(
            "INSERT OR IGNORE INTO crawler_entscheidungen(lauf_id, seite_id, gegenstand, bezug,"
            " merkmale, teilwerte, rohwert, konfidenz, schwelle, route, ergebnis, begruendung,"
            " regel_version, erstellt_am) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (lauf_id, seite_id, e.gegenstand, e.bezug,
             json.dumps(e.merkmale, ensure_ascii=False, sort_keys=True),
             json.dumps(e.teilwerte, sort_keys=True), e.rohwert, e.konfidenz, e.schwelle,
             e.route, e.ergebnis, e.begruendung, e.regel_version, jetzt()))
        if not cur.rowcount:
            return None
        eid = int(cur.lastrowid or 0)
        if e.route == MENSCH:
            # Ein Mensch wird je Gegenstand und Bezug nur einmal gefragt, auch
            # über Läufe hinweg: Der stündliche Lauf trifft dieselben Login- und
            # Abo-Links immer wieder. Die Entscheidung bleibt offen protokolliert.
            frueher = c.execute(
                "SELECT f.id, f.status FROM crawler_freigaben f JOIN crawler_entscheidungen x"
                " ON x.id = f.entscheidung_id WHERE x.gegenstand = ? AND x.bezug = ?"
                " AND f.lauf_id <> ? ORDER BY f.id DESC LIMIT 1",
                (e.gegenstand, e.bezug, lauf_id)).fetchone()
            if frueher is not None:
                c.execute("UPDATE crawler_entscheidungen SET begruendung = ? WHERE id = ?",
                          (f"{e.begruendung} · bereits gefragt: Freigabe #{frueher['id']}"
                           f" ({frueher['status']})", eid))
                return eid
            frage = ("Diesem Verweis folgen?" if e.gegenstand == LINK_FOLGEN
                     else "Inhalt dieser Seite an die Abteilungen geben?")
            c.execute("INSERT INTO crawler_freigaben(lauf_id, entscheidung_id, frage, kontext)"
                      " VALUES (?, ?, ?, ?)",
                      (lauf_id, eid, frage,
                       json.dumps({"bezug": e.bezug, **kontext}, ensure_ascii=False,
                                  sort_keys=True)))
        return eid

    def link_ergebnisse(self, lauf_id: int, bezuege: set[str]) -> dict[str, tuple[str, float]]:
        """Bereits getroffene ``link_folgen``-Entscheidungen: Bezug → (Ergebnis, Konfidenz)."""
        if not bezuege:
            return {}
        with self.db.conn() as c:
            return {str(r["bezug"]): (str(r["ergebnis"]), float(r["konfidenz"]))
                    for r in c.execute(
                        "SELECT bezug, ergebnis, konfidenz FROM crawler_entscheidungen"
                        " WHERE lauf_id = ? AND gegenstand = ?"
                        " AND bezug IN (SELECT value FROM json_each(?))",
                        (lauf_id, LINK_FOLGEN, json.dumps(sorted(bezuege))))}

    def entscheidungen(self, lauf_id: int, gegenstand: str | None = None) -> list[sqlite3.Row]:
        sql = "SELECT * FROM crawler_entscheidungen WHERE lauf_id = ?"
        werte: tuple[Any, ...] = (lauf_id,)
        if gegenstand is not None:
            sql += " AND gegenstand = ?"
            werte += (gegenstand,)
        with self.db.conn() as c:
            return list(c.execute(sql + " ORDER BY id", werte))

    def freigaben(self, lauf_id: int | None = None,
                  status: str | None = FREIGABE_OFFEN) -> list[sqlite3.Row]:
        with self.db.conn() as c:
            return list(c.execute(
                "SELECT f.*, e.gegenstand, e.bezug, e.konfidenz, e.begruendung"
                " FROM crawler_freigaben f JOIN crawler_entscheidungen e"
                " ON e.id = f.entscheidung_id"
                " WHERE (? IS NULL OR f.lauf_id = ?) AND (? IS NULL OR f.status = ?)"
                " ORDER BY f.id", (lauf_id, lauf_id, status, status)))

    def freigabe_entscheiden(self, freigabe_id: int, ja: bool, von: str,
                             notiz: str = "") -> sqlite3.Row:
        """Ein Mensch beantwortet eine offene Freigabe. Ein Ja zu ``link_folgen``
        reiht das Ziel ein; der Lauf lässt sich danach fortsetzen."""
        if not von.strip():
            raise ValueError("Eine Freigabe braucht einen Namen (--von)")
        with self.db.conn() as c:
            c.execute("BEGIN IMMEDIATE")
            f = c.execute(
                "SELECT f.*, e.gegenstand FROM crawler_freigaben f JOIN crawler_entscheidungen e"
                " ON e.id = f.entscheidung_id WHERE f.id = ?", (freigabe_id,)).fetchone()
            if f is None:
                raise ValueError(f"Freigabe {freigabe_id} gibt es nicht")
            if f["status"] != FREIGABE_OFFEN:
                raise ValueError(f"Freigabe {freigabe_id} ist bereits entschieden ({f['status']})")
            c.execute("UPDATE crawler_freigaben SET status = ?, entschieden_am = ?,"
                      " entschieden_von = ?, notiz = ? WHERE id = ?",
                      (FREIGABE_JA if ja else FREIGABE_NEIN, jetzt(), von.strip(),
                       notiz.strip() or None, freigabe_id))
            if ja and f["gegenstand"] == LINK_FOLGEN:
                kontext = json.loads(f["kontext"])
                c.execute(
                    "INSERT OR IGNORE INTO crawler_seiten(lauf_id, url, url_normal, host, tiefe,"
                    " status, prioritaet) VALUES (?, ?, ?, ?, ?, ?, 1.0)",
                    (f["lauf_id"], kontext["ziel"], kontext["bezug"], kontext["host"],
                     int(kontext["tiefe"]), WARTEND))
                c.execute("UPDATE crawler_laeufe SET status = 'freigegeben' WHERE id = ?"
                          " AND status = 'fertig'", (f["lauf_id"],))
            row: sqlite3.Row = c.execute("SELECT * FROM crawler_freigaben WHERE id = ?",
                                         (freigabe_id,)).fetchone()
            return row

    def seite(self, seite_id: int) -> sqlite3.Row | None:
        with self.db.conn() as c:
            row: sqlite3.Row | None = c.execute(
                "SELECT * FROM crawler_seiten WHERE id = ?", (seite_id,)).fetchone()
            return row

    def seiten(self, lauf_id: int) -> list[sqlite3.Row]:
        with self.db.conn() as c:
            return list(c.execute("SELECT * FROM crawler_seiten WHERE lauf_id = ? ORDER BY id",
                                  (lauf_id,)))

    def abgerufen(self, lauf_id: int) -> int:
        with self.db.conn() as c:
            return int(c.execute("SELECT COUNT(*) FROM crawler_seiten WHERE lauf_id = ?"
                                 " AND geholt_am IS NOT NULL", (lauf_id,)).fetchone()[0])

    # ---------- Kanten, Protokoll, Hostregeln ----------
    def kante(self, lauf_id: int, von_seite_id: int, nach_url_norm: str,
              nach_seite_id: int | None, art: str, ankertext: str = "",
              position: int | None = None, rel: str = "") -> None:
        with self.db.conn() as c:
            c.execute(
                "INSERT INTO crawler_kanten(lauf_id, von_seite_id, nach_url_norm, nach_seite_id,"
                " art, ankertext, position, rel) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (lauf_id, von_seite_id, nach_url_norm, nach_seite_id, art, ankertext or None,
                 position, rel or None))

    def text(self, seite_id: int) -> str | None:
        with self.db.conn() as c:
            row = c.execute("SELECT haupttext FROM crawler_texte WHERE seite_id = ?",
                            (seite_id,)).fetchone()
            return None if row is None else str(row["haupttext"])

    def zitate(self, lauf_id: int) -> list[sqlite3.Row]:
        with self.db.conn() as c:
            return list(c.execute("SELECT * FROM crawler_zitate WHERE lauf_id = ?"
                                  " ORDER BY seite_id, art, position, id", (lauf_id,)))

    def kanten(self, lauf_id: int) -> list[sqlite3.Row]:
        with self.db.conn() as c:
            return list(c.execute("SELECT * FROM crawler_kanten WHERE lauf_id = ? ORDER BY id",
                                  (lauf_id,)))

    def abruf_protokollieren(self, lauf_id: int, seite_id: int | None, art: str, url: str,
                             host: str, zeit: float, http_status: int | None,
                             fehlerklasse: str | None, dauer_ms: int) -> None:
        with self.db.conn() as c:
            c.execute(
                "INSERT INTO crawler_abrufe(lauf_id, seite_id, art, url, host, zeit, http_status,"
                " fehlerklasse, dauer_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (lauf_id, seite_id, art, url, host, zeit, http_status, fehlerklasse, dauer_ms))

    def abrufe(self, lauf_id: int | None = None) -> list[sqlite3.Row]:
        with self.db.conn() as c:
            if lauf_id is None:
                return list(c.execute("SELECT * FROM crawler_abrufe ORDER BY id"))
            return list(c.execute("SELECT * FROM crawler_abrufe WHERE lauf_id = ? ORDER BY id",
                                  (lauf_id,)))

    def host_regel_speichern(self, host: str, http_status: int | None,
                             crawl_delay: float | None, robots_text: str | None) -> None:
        with self.db.conn() as c:
            c.execute(
                "INSERT INTO crawler_host_regeln(host, http_status, crawl_delay, robots_text,"
                " geladen_am) VALUES (?, ?, ?, ?, ?) ON CONFLICT(host) DO UPDATE SET"
                " http_status = excluded.http_status, crawl_delay = excluded.crawl_delay,"
                " robots_text = excluded.robots_text, geladen_am = excluded.geladen_am",
                (host, http_status, crawl_delay, robots_text, jetzt()))

    def zaehler(self, lauf_id: int) -> dict[str, int]:
        with self.db.conn() as c:
            werte = {str(r["status"]): int(r["n"]) for r in c.execute(
                "SELECT status, COUNT(*) AS n FROM crawler_seiten WHERE lauf_id = ?"
                " GROUP BY status", (lauf_id,))}
            werte["seiten"] = sum(werte.values())
            werte["abgerufen"] = int(c.execute(
                "SELECT COUNT(*) FROM crawler_seiten WHERE lauf_id = ? AND geholt_am IS NOT NULL",
                (lauf_id,)).fetchone()[0])
            werte["anfragen"] = int(c.execute(
                "SELECT COUNT(*) FROM crawler_abrufe WHERE lauf_id = ?", (lauf_id,)).fetchone()[0])
            werte["kanten"] = int(c.execute(
                "SELECT COUNT(*) FROM crawler_kanten WHERE lauf_id = ?", (lauf_id,)).fetchone()[0])
            for r in c.execute("SELECT route, COUNT(*) AS n FROM crawler_entscheidungen"
                               " WHERE lauf_id = ? GROUP BY route", (lauf_id,)):
                werte[f"route_{r['route']}"] = int(r["n"])
            werte["freigaben_offen"] = int(c.execute(
                "SELECT COUNT(*) FROM crawler_freigaben WHERE lauf_id = ? AND status = ?",
                (lauf_id, FREIGABE_OFFEN)).fetchone()[0])
        return werte
