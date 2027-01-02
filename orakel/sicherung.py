"""Tägliche SQLite-Sicherung mit Integritäts- und Restore-Prüfung.

Die Sicherung nutzt die Online-Backup-API von SQLite. Sie ist auch bei
laufender Anwendung konsistent, anders als das Kopieren der Datei, das mit
WAL unvollständig sein kann. Eine Sicherung gilt nur als Erfolg, wenn
``PRAGMA integrity_check`` ``ok`` liefert und die Sicherung lesbar ist.

Die tägliche Prüfung vergleicht die Zeilenzahlen mit der laufenden Datenbank.
Zwischen Sicherung und Prüfung können neue Zeilen entstehen. Deshalb ist die
Prüfung im Betrieb tolerant: Die Sicherung darf weniger Zeilen haben, aber
nie mehr, und die Tabellenmenge muss übereinstimmen. Der CLI- und Soak-Pfad
prüft weiterhin exakt.

Es werden keine Handelsregeln, Risikogrenzen oder Paper-Buchungen geändert.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .kern.migrationen import raeume_alte_backups

LOGGER = logging.getLogger(__name__)
TAGES_PRAEFIX = "orakel-"
WOCHEN_PRAEFIX = "orakel-kw-"
MB = 1024 * 1024

# Tabellennamen lassen sich in SQLite nicht als Parameter binden. Deshalb wird
# jede Kennung vor dem Einsetzen gegen ein reines Bezeichner-Muster geprüft:
# Buchstaben, Ziffern und Unterstriche, kein Anführungszeichen, kein Semikolon.
KENNUNG = re.compile(r"\A[A-Za-z_][A-Za-z0-9_]*\Z")
_TAGESNAME = re.compile(r"\Aorakel-(\d{4})-(\d{2})-(\d{2})\.db\Z")


def _verbinde(pfad: Path, *, unveraenderlich: bool = False) -> sqlite3.Connection:
    """Öffnet eine Datenbank; Sicherungen nur lesend und unveränderlich.

    Eine normale Verbindung kann bei einer WAL-Datenbank ``-wal``/``-shm``
    anlegen. ``immutable=1`` sagt SQLite, dass die Datei unverändert bleibt;
    das ist für die statische Sicherung richtig und lässt den Backup-Ordner
    unberührt.
    """
    if unveraenderlich:
        uri = f"{Path(pfad).resolve().as_uri()}?mode=ro&immutable=1"
        c = sqlite3.connect(uri, uri=True)
    else:
        c = sqlite3.connect(pfad)
    c.execute("PRAGMA busy_timeout = 5000")
    return c


def _tabellen(c: sqlite3.Connection) -> list[str]:
    return [r[0] for r in c.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name")]


def _zaehle(c: sqlite3.Connection, name: str) -> int:
    if not KENNUNG.match(name):
        raise ValueError(f"unerwarteter Tabellenname: {name!r}")
    return int(c.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0])  # noqa: S608 - Kennung oben geprüft, kein Nutzertext


def zeilenzahlen(pfad: Path, *, unveraenderlich: bool = False) -> dict[str, int]:
    """Zeilenzahl je Tabelle; fehlende Tabellen fehlen auch im Ergebnis."""
    c = _verbinde(pfad, unveraenderlich=unveraenderlich)
    try:
        return {name: _zaehle(c, name) for name in _tabellen(c)}
    finally:
        c.close()


def integritaet(pfad: Path, *, unveraenderlich: bool = False) -> str:
    c = _verbinde(pfad, unveraenderlich=unveraenderlich)
    try:
        return str(c.execute("PRAGMA integrity_check").fetchone()[0])
    finally:
        c.close()


def _dateigroesse(pfad: Path) -> int:
    """DB plus WAL/SHM; eine wachsende WAL ist Teil des Platzbedarfs."""
    gesamt = 0
    for datei in (pfad, Path(f"{pfad}-wal"), Path(f"{pfad}-shm")):
        try:
            gesamt += datei.stat().st_size
        except OSError:
            pass
    return gesamt


def _entferne(pfad: Path) -> int:
    """Entfernt eine alte Sicherung samt Begleitdateien; liefert die Bytes."""
    groesse = _dateigroesse(pfad)
    pfad.unlink()
    for neben in (Path(f"{pfad}-wal"), Path(f"{pfad}-shm")):
        try:
            neben.unlink(missing_ok=True)
        except OSError as fehler:
            LOGGER.warning(
                "Begleitdatei %s konnte nicht entfernt werden: %s", neben, fehler,
            )
    return groesse


def _tagesdatum(name: str) -> date | None:
    treffer = _TAGESNAME.match(name)
    if treffer is None:
        return None
    try:
        return date(int(treffer.group(1)), int(treffer.group(2)),
                    int(treffer.group(3)))
    except ValueError:
        return None


def _raeume_tagesstaende(ordner: Path, ziel: Path, jetzt: datetime,
                         tage: int) -> dict[str, Any]:
    """Entfernt Tagesstände, die älter als ``tage`` Tage sind."""
    entfernt: list[str] = []
    bytes_frei = 0
    grenze = jetzt.date() - timedelta(days=tage)
    for datei in sorted(ordner.glob(f"{TAGES_PRAEFIX}[0-9]*.db")):
        if datei == ziel:
            continue
        datum = _tagesdatum(datei.name)
        if datum is not None and datum < grenze:
            try:
                bytes_frei += _entferne(datei)
                entfernt.append(datei.name)
            except OSError as fehler:
                LOGGER.warning(
                    "Tagesstand %s konnte nicht entfernt werden: %s", datei, fehler,
                )
    return {"dateien": entfernt, "bytes": bytes_frei}


def _raeume_wochenstaende(ordner: Path, wochen: int) -> dict[str, Any]:
    """Hält die neuesten ``wochen`` Wochenstände, sortiert nach Dateiname."""
    dateien = sorted(ordner.glob(f"{WOCHEN_PRAEFIX}*.db"), reverse=True)
    entfernt: list[str] = []
    bytes_frei = 0
    for datei in dateien[wochen:]:
        try:
            bytes_frei += _entferne(datei)
            entfernt.append(datei.name)
        except OSError as fehler:
            LOGGER.warning(
                "Wochenstand %s konnte nicht entfernt werden: %s", datei, fehler,
            )
    return {"dateien": entfernt, "bytes": bytes_frei}


def sichere(db_pfad: Path, ordner: Path, *, jetzt: datetime | None = None,
            tage: int = 7, wochen: int = 4,
            reserve_bytes: int = 0) -> dict[str, Any]:
    """Legt einen Tagesstand an, sonntags zusätzlich einen Wochenstand.

    Geschrieben wird zuerst eine ``.part``-Datei. Erst nach bestandener
    Integritätsprüfung ersetzt sie den Tagesstand. Ein Abbruch lässt damit
    einen vorhandenen Stand desselben Tages unverändert.
    """
    db_pfad = Path(db_pfad)
    ordner = Path(ordner)
    if not db_pfad.exists():
        raise FileNotFoundError(f"Datenbank fehlt: {db_pfad}")
    if tage < 1:
        raise ValueError("tage muss mindestens 1 sein")
    if wochen < 0:
        raise ValueError("wochen darf nicht negativ sein")
    jetzt = jetzt or datetime.now(timezone.utc)
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / f"{TAGES_PRAEFIX}{jetzt:%Y-%m-%d}.db"
    # Zuerst aufräumen, damit alte Stände selbst den Platz für die neue
    # Sicherung freigeben. Die Reserve selbst bleibt unverändert.
    freigabe_tage = _raeume_tagesstaende(ordner, ziel, jetzt, tage)
    freigabe_wochen = _raeume_wochenstaende(ordner, wochen)
    freigabe_migration = raeume_alte_backups(db_pfad, jetzt)
    freigegeben = (int(freigabe_tage["bytes"]) + int(freigabe_wochen["bytes"])
                   + int(freigabe_migration["bytes"]))
    frei = shutil.disk_usage(ordner).free
    db_bytes = _dateigroesse(db_pfad)
    reserve = max(0, int(reserve_bytes))
    bedarf = db_bytes + reserve
    if frei < bedarf:
        raise RuntimeError(
            "Zu wenig Platz für die Sicherung: "
            f"{frei / MB:.1f} MB frei, Datenbank {db_bytes / MB:.1f} MB, "
            f"Reserve {reserve / MB:.1f} MB (benötigt {bedarf / MB:.1f} MB; "
            f"Aufräumen hat {freigegeben / MB:.1f} MB freigegeben).")
    teil = ziel.with_name(ziel.name + ".part")
    teil.unlink(missing_ok=True)

    quelle = _verbinde(db_pfad)
    kopie = sqlite3.connect(teil)
    quelle_geaendert = False
    try:
        vorher = int(quelle.execute("PRAGMA data_version").fetchone()[0])
        quelle.backup(kopie)
        nachher = int(quelle.execute("PRAGMA data_version").fetchone()[0])
        quelle_geaendert = nachher != vorher
    except Exception:
        teil.unlink(missing_ok=True)
        raise
    finally:
        kopie.close()
        quelle.close()

    try:
        pruefung = integritaet(teil, unveraenderlich=True)
        if pruefung != "ok":
            raise RuntimeError(f"Backup {ziel.name} ist nicht integer: {pruefung}")
        os.replace(teil, ziel)
    except Exception:
        teil.unlink(missing_ok=True)
        raise

    if jetzt.weekday() == 6 and wochen > 0:  # Sonntag
        woche = ordner / f"{WOCHEN_PRAEFIX}{jetzt:%G-%V}.db"
        shutil.copyfile(ziel, woche)
        pruefung_woche = integritaet(woche, unveraenderlich=True)
        if pruefung_woche != "ok":
            woche.unlink(missing_ok=True)
            raise RuntimeError(
                f"Wochenstand {woche.name} ist nicht integer: {pruefung_woche}")
        nachher = _raeume_wochenstaende(ordner, wochen)
        freigabe_wochen = {
            "dateien": [*freigabe_wochen["dateien"], *nachher["dateien"]],
            "bytes": int(freigabe_wochen["bytes"]) + int(nachher["bytes"]),
        }

    freigabe = {
        "tagesstaende": freigabe_tage,
        "wochenstaende": freigabe_wochen,
        "migrationsbackups": freigabe_migration,
    }
    freigegeben = sum(int(eintrag["bytes"]) for eintrag in freigabe.values())
    entfernt = [name for eintrag in freigabe.values() for name in eintrag["dateien"]]
    return {"pfad": str(ziel), "bytes": ziel.stat().st_size,
            "integrity": pruefung,
            "erstellt": jetzt.isoformat(timespec="seconds"),
            "entfernt": entfernt,
            "freigegeben_bytes": freigegeben,
            "freigabe": freigabe,
            "quelle_geaendert": quelle_geaendert}


def pruefe_restore(db_pfad: Path, backup_pfad: Path, *,
                   exakt: bool = True) -> dict[str, Any]:
    """Vergleicht Integrität und Zeilenzahlen von Quelle und Sicherung.

    ``exakt=True`` verlangt gleiche Zeilenzahlen (CLI und Soak). Im Betrieb
    erlaubt ``exakt=False`` weniger Zeilen in der Sicherung, weil zwischen
    Sicherung und Prüfung neue Zeilen entstehen können. Mehr Zeilen, fehlende
    Tabellen und zusätzliche Tabellen bleiben in beiden Fällen Fehler.
    """
    backup_pfad = Path(backup_pfad)
    if not backup_pfad.exists():
        raise FileNotFoundError(f"Backup fehlt: {backup_pfad}")
    integritaet_wert = integritaet(backup_pfad, unveraenderlich=True)
    quelle = zeilenzahlen(Path(db_pfad))
    sicherung = zeilenzahlen(backup_pfad, unveraenderlich=True)
    fehlende = sorted(set(quelle) - set(sicherung))
    zusaetzliche = sorted(set(sicherung) - set(quelle))
    abweichungen = [
        {"tabelle": name, "quelle": quelle.get(name),
         "sicherung": sicherung.get(name)}
        for name in sorted(set(quelle) | set(sicherung))
        if quelle.get(name) != sicherung.get(name)
    ]
    zu_viele = [
        a for a in abweichungen
        if a["sicherung"] is not None and a["quelle"] is not None
        and a["sicherung"] > a["quelle"]
    ]
    ok = (integritaet_wert == "ok" and not fehlende and not zusaetzliche
          and not (abweichungen if exakt else zu_viele))
    return {
        "backup": str(backup_pfad),
        "integrity": integritaet_wert,
        "tabellen": len(sicherung),
        "abweichungen": abweichungen,
        "fehlende_tabellen": fehlende,
        "zusaetzliche_tabellen": zusaetzliche,
        "exakt": exakt,
        "ok": ok,
    }


def taegliche_sicherung(db_pfad: Path, ordner: Path, *,
                        jetzt: datetime | None = None, tage: int = 3,
                        wochen: int = 0, reserve_bytes: int = 0) -> dict[str, Any]:
    """Sichert, prüft die Integrität und führt eine Restore-Probe aus.

    War die Quelle während der Sicherung unverändert, verlangt die Probe
    gleiche Zeilenzahlen. Wurde parallel geschrieben, darf die Sicherung
    weniger Zeilen haben. Ein Fehler lässt die Sicherung liegen; der nächste
    Lauf überschreibt sie denselben Tag und prüft erneut.
    """
    ergebnis = sichere(db_pfad, ordner, jetzt=jetzt, tage=tage, wochen=wochen,
                       reserve_bytes=reserve_bytes)
    probe = pruefe_restore(db_pfad, Path(ergebnis["pfad"]),
                           exakt=not ergebnis["quelle_geaendert"])
    if not probe["ok"]:
        teile = []
        if probe["integrity"] != "ok":
            teile.append(f"integrity {probe['integrity']}")
        if probe["fehlende_tabellen"]:
            teile.append("fehlende Tabellen: " + ", ".join(probe["fehlende_tabellen"]))
        if probe["zusaetzliche_tabellen"]:
            teile.append("zusätzliche Tabellen: "
                         + ", ".join(probe["zusaetzliche_tabellen"]))
        zu_viele = [a for a in probe["abweichungen"]
                    if a["sicherung"] is not None and a["quelle"] is not None
                    and a["sicherung"] > a["quelle"]]
        if zu_viele:
            teile.append("mehr Zeilen als die Quelle: "
                         + ", ".join(a["tabelle"] for a in zu_viele))
        raise RuntimeError(f"Restore-Probe fehlgeschlagen ({'; '.join(teile)})")
    return {**ergebnis, "restore_ok": True,
            "tabellen": probe["tabellen"],
            "abweichungen": probe["abweichungen"],
            "exakt": probe["exakt"]}


def neuestes_backup(ordner: Path) -> Path | None:
    dateien = sorted(ordner.glob(f"{TAGES_PRAEFIX}[0-9]*.db"),
                     key=lambda p: p.stat().st_mtime, reverse=True)
    return dateien[0] if dateien else None
