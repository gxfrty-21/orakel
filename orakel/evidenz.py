"""Evidenz-Schema: Prüfpass einer Strategie-Bewertung.

Der Prüfpass bindet eine Zeile aus ``validierungen`` an die Kerzen, die
Konfiguration und den Code, mit denen sie entstanden ist. Die Regeln stehen in
``docs/EVIDENZ-SCHEMA.md``. Dieses Modul rechnet nur; es schreibt keine
Datenbank, keine Auswahl und keine Order.

Der Fingerabdruck ist bewusst ein Text-Hash und kein Speicherabbild: Er lässt
sich in einem Protokoll lesen, über Jahre reproduzieren und mit einem
SQL-Auszug nachrechnen.
"""

from __future__ import annotations

import calendar
import hashlib
import inspect
import json
import sqlite3
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

import pandas as pd

from .config import Config

PRUEFPASS_SCHEMA = "orakel-pruefpass.v1"
FINGERPRINT_SCHEMA = "orakel-kerzen.v1"
HASH_ABSCHNITTE = ("basis", "risiko", "kosten", "daten", "validierung", "research")
# Pfade ändern den Prüfpass nicht: Dieselbe Bewertung bleibt dieselbe, auch
# wenn dieselbe Datenbank an einem anderen Ort liegt.
HASH_OHNE_PFADE = ("db_pfad", "daten_ordner", "vault_ordner")
WURZEL = Path(__file__).resolve().parents[1]


def monate_spaeter(wert: datetime, monate: int) -> datetime:
    """Kalendermonate addieren, ohne einen ungültigen Tag zu erfinden.

    Der Zeitversatz der Eingabe bleibt erhalten. Der 31. Januar plus sechs
    Monate wird damit zum 31. Juli; der 31. August plus sechs Monate zum
    28. oder 29. Februar.
    """
    gesamt = wert.month - 1 + int(monate)
    jahr = wert.year + gesamt // 12
    monat = gesamt % 12 + 1
    tag = min(wert.day, calendar.monthrange(jahr, monat)[1])
    return wert.replace(year=jahr, month=monat, day=tag)


def _ts_text(wert: Any) -> str:
    """UTC-Zeitstempel in der kanonischen Form des Fingerabdrucks."""
    stamp = pd.Timestamp(wert)
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    return stamp.strftime("%Y-%m-%d %H:%M:%S")


def _zahl_text(wert: Any) -> str:
    return f"{float(wert):.10f}"


def _fingerabdruck_aus_zeilen(
    symbol: str, zeitrahmen: str, zeilen: Iterable[Sequence[Any]],
    anzahl: int, von: str, bis: str,
) -> dict[str, Any]:
    """Hasht eine bereits kanonisch sortierte Zeilenfolge ohne Zwischenliste."""
    h = hashlib.sha256()
    h.update(f"{FINGERPRINT_SCHEMA}\n".encode("utf-8"))
    h.update(f"{symbol}|{zeitrahmen}|{anzahl}|{von}|{bis}\n".encode("utf-8"))
    for row in zeilen:
        h.update((
            f"{_ts_text(row[0])}|{_zahl_text(row[1])}|{_zahl_text(row[2])}|"
            f"{_zahl_text(row[3])}|{_zahl_text(row[4])}|{_zahl_text(row[5])}\n"
        ).encode("utf-8"))
    return {
        "daten_fingerabdruck": h.hexdigest(),
        "daten_von": von,
        "daten_bis": bis,
        "kerzen": anzahl,
    }


def kerzen_fingerabdruck(
    symbol: str, zeitrahmen: str, zeilen: Iterable[Sequence[Any]],
) -> dict[str, Any]:
    """Berechnet den Fingerabdruck einer Kerzenreihe.

    ``zeilen`` enthält je Eintrag ``(ts, open, high, low, close, volume)``.
    Die Reihenfolge darf unsortiert sein; sie wird für den Hash kanonisch
    sortiert. Für grosse, bereits sortierte DB-Auszüge bleibt der Ablauf
    linear, weil die Sortierung nur bei echter Unordnung greift.
    """
    eintraege = list(zeilen)
    if not eintraege:
        return _fingerabdruck_aus_zeilen(symbol, zeitrahmen, [], 0, "", "")

    def zeit(row: Sequence[Any]) -> str:
        return _ts_text(row[0])

    vorher = ""
    sortiert = True
    for row in eintraege:
        aktuell = zeit(row)
        if vorher and aktuell < vorher:
            sortiert = False
            break
        vorher = aktuell
    if not sortiert:
        eintraege.sort(key=zeit)

    return _fingerabdruck_aus_zeilen(
        symbol, zeitrahmen, eintraege, len(eintraege),
        zeit(eintraege[0]), zeit(eintraege[-1]),
    )


def fingerabdruck_aus_df(
    df: pd.DataFrame, symbol: str, zeitrahmen: str,
) -> dict[str, Any]:
    """Fingerabdruck aus der Kerzen-Tabelle, die der Richter gelesen hat."""
    spalten = ["ts", "open", "high", "low", "close", "volume"]
    zeilen = df[spalten].itertuples(index=False, name=None)
    if df.empty:
        return _fingerabdruck_aus_zeilen(symbol, zeitrahmen, [], 0, "", "")
    zeiten = df["ts"]
    if not zeiten.is_monotonic_increasing:
        return kerzen_fingerabdruck(symbol, zeitrahmen, zeilen)
    return _fingerabdruck_aus_zeilen(
        symbol, zeitrahmen, zeilen, len(df),
        _ts_text(zeiten.iloc[0]), _ts_text(zeiten.iloc[-1]),
    )


def config_hash(cfg: Config) -> str:
    """Hash der bewertungsrelevanten Konfiguration.

    Bewusst nicht die Datei: Kommentare, Reihenfolge und Pfade sollen den
    Prüfpass nicht ändern. Die sechs Abschnitte enthalten Grenzen, Kosten,
    Datenregeln, Validierungsgates und das Research-Raster.
    """
    daten: dict[str, Any] = {}
    for name in HASH_ABSCHNITTE:
        abschnitt = cfg.abschnitt(name)
        if name == "basis":
            for pfad in HASH_OHNE_PFADE:
                abschnitt.pop(pfad, None)
        daten[name] = abschnitt
    text = json.dumps(daten, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def config_hash_fuer_lauf(cfg: Config) -> str:
    """Hash der Konfiguration, mit der der Richter tatsächlich rechnet.

    ``fuer_zeitrahmen`` skaliert Jahresbasis und Mindestkerzen; ohne diese
    Skalierung wäre der Vergleich für H1 und andere Zeitrahmen falsch.
    """
    return config_hash(cfg.fuer_zeitrahmen(cfg.richter_zeitrahmen))


def mehrfachtest(p_werte: Sequence[float], alpha: float) -> dict[str, Any]:
    """Holm und Benjamini-Hochberg über die p-Werte eines Sammellaufs.

    Der Richter bleibt unverändert: Er prüft weiter jeden Kandidaten einzeln.
    Diese Auswertung zeigt nur, wie viele p-Werte eine Korrektur für die Zahl
    der Tests überstehen. ``alpha`` ist die bestehende Grenze
    ``max_zufall_p``. Holm hält die Wahrscheinlichkeit für mindestens einen
    Zufallstreffer klein; BH begrenzt den erwarteten Anteil falscher Treffer.
    """
    m = len(p_werte)
    if m == 0:
        return {
            "tests": 0,
            "alpha": alpha,
            "holm_schwelle": None,
            "holm_bestanden": 0,
            "bh_bestanden": 0,
        }
    sortiert = sorted(p_werte)
    holm = 0
    for rang, p in enumerate(sortiert, start=1):
        if p <= alpha / (m - rang + 1):
            holm += 1
        else:
            break
    bh = 0
    for rang, p in enumerate(sortiert, start=1):
        if p <= rang / m * alpha:
            bh = rang
    return {
        "tests": m,
        "alpha": alpha,
        "holm_schwelle": alpha / m,
        "holm_bestanden": holm,
        "bh_bestanden": bh,
    }


class EvidenzFehler(RuntimeError):
    """Die read-only Evidenzprüfung konnte die Datenbank nicht lesen."""


class EvidenzLeser:
    """Read-only Zugriff auf Validierungen und Kerzen für den Prüfpass.

    Bewusst nicht ``Facts``: Dessen Initialisierung wendet Migrationen an und
    würde aus einem lesenden Prüfbefehl einen schreibenden machen. ``mode=ro``
    verhindert Schreibzugriffe zusätzlich auf SQLite-Ebene.
    """

    def __init__(self, pfad: str | Path) -> None:
        self.pfad = Path(pfad)
        try:
            self._conn = sqlite3.connect(
                f"{self.pfad.resolve().as_uri()}?mode=ro", uri=True, timeout=15,
            )
            self._conn.row_factory = sqlite3.Row
        except sqlite3.Error as exc:
            raise EvidenzFehler(f"Datenbank nicht lesbar: {exc}") from exc

    def __enter__(self) -> "EvidenzLeser":
        return self

    def __exit__(self, *_args: object) -> None:
        self._conn.close()

    def validierung(self, vid: int) -> sqlite3.Row | None:
        try:
            return self._conn.execute(
                "SELECT * FROM validierungen WHERE id=?", (vid,)
            ).fetchone()
        except sqlite3.Error as exc:
            raise EvidenzFehler(f"Validierungen nicht lesbar: {exc}") from exc

    def kerzen_bereich(
        self, symbol: str, zeitrahmen: str, von: str, bis: str,
    ) -> list[sqlite3.Row]:
        if not von or not bis:
            return []
        try:
            return list(self._conn.execute(
                "SELECT ts,open,high,low,close,volume FROM kerzen"
                " WHERE symbol=? AND zeitrahmen=?"
                # datetime() normalisiert Zeitzonen-Offsets. substr() würde
                # einen Zeitstempel wie ``+01:00`` gegen UTC-Grenzen filtern
                # und unveränderte Kerzen fälschlich als fehlend melden.
                " AND (datetime(ts) BETWEEN datetime(?) AND datetime(?)"
                # Ein Zeitstempel, den SQLite nicht parst (etwa mit
                # `` UTC``-Suffix), wird nicht stillschweigend verworfen:
                # Dann greift wie bisher der Textvergleich der ersten 19
                # Zeichen, statt unveränderte Kerzen als fehlend zu melden.
                "      OR (datetime(ts) IS NULL"
                "          AND substr(ts,1,19) BETWEEN ? AND ?))"
                " ORDER BY datetime(ts), ts",
                (symbol, zeitrahmen, von, bis, von, bis),
            ))
        except sqlite3.Error as exc:
            raise EvidenzFehler(f"Kerzen nicht lesbar: {exc}") from exc


def _git(*argumente: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", "-c", "safe.directory=*", "-C", str(WURZEL), *argumente],  # noqa: S607 - fester Programmname
        capture_output=True, text=True, timeout=10, check=False,
    )


def code_commit() -> str:
    """Aktueller Commit; ohne Git-Checkout leer, nie ein geratener Wert.

    Ein veränderter Arbeitsbaum wird als ``<sha>-dirty`` gekennzeichnet. Sonst
    behauptete der Prüfpass eine Reproduzierbarkeit mit einem Commit, der die
    tatsächlich gelaufene Änderung noch gar nicht enthält.
    """
    try:
        kopf = _git("rev-parse", "HEAD")
        if kopf.returncode != 0:
            return ""
        sha = kopf.stdout.strip()
        if not sha:
            return ""
        status = _git("status", "--porcelain")
        if status.returncode != 0 or status.stdout.strip():
            # Ein fehlgeschlagener Status darf nicht als sauber gelten.
            return f"{sha}-dirty"
        return sha
    except (OSError, subprocess.SubprocessError):
        return ""


def strategie_version(strategie: Any) -> str:
    """Version der Strategielogik aus Name, Klasse und Rechenfunktion.

    Zusätzlich wird das Strategiemodul gehasht. Damit ändern auch Änderungen an
    gemeinsamen Helfern (etwa einer EMA- oder ATR-Funktion) die Version, nicht
    nur eine Änderung direkt in ``rechner``. Das Research-Raster steht im
    Config-Hash; hier geht es nur um Code.
    """
    teile = [type(strategie).__qualname__, str(getattr(strategie, "name", ""))]
    rechner = getattr(strategie, "rechner", None)
    if rechner is not None:
        try:
            teile.append(inspect.getsource(rechner))
        except (OSError, TypeError):
            teile.append(str(getattr(rechner, "__qualname__", repr(rechner))))
    modul = sys.modules.get(type(strategie).__module__)
    if modul is not None:
        try:
            teile.append(inspect.getsource(modul))
        except (OSError, TypeError):
            pass
    return hashlib.sha256("\n".join(teile).encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class Pruefpass:
    """Die sieben Felder, die eine Validierung an ihre Datenbasis binden."""

    daten_fingerabdruck: str
    daten_von: str
    daten_bis: str
    kerzen: int
    config_hash: str
    code_commit: str
    strategie_version: str

    def als_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def aus_teilen(
        cls, kerzen: dict[str, Any], config_hash: str,
        code_commit: str, strategie_version: str,
    ) -> "Pruefpass":
        """Baut den Prüfpass aus bereits berechneten Teilen.

        Vollständig oder gar nicht: Ein halber Prüfpass würde später je nach
        Leser als «fehlt» oder als bestanden erscheinen. ``code_commit`` darf
        ausserhalb eines Git-Checkouts leer sein.
        """
        roh_kerzen = kerzen.get("kerzen")
        if isinstance(roh_kerzen, bool) or not isinstance(roh_kerzen, int):
            # 2.9 darf nicht stillschweigend zu 2 werden: Der Prüfpass
            # behauptete sonst eine Kerzenzahl, die nie gespeichert wurde.
            raise ValueError(
                f"Prüfpass unvollständig: kerzen ({roh_kerzen!r} ist keine ganze Zahl)"
            )
        pass_ = cls(
            daten_fingerabdruck=str(kerzen.get("daten_fingerabdruck") or ""),
            daten_von=str(kerzen.get("daten_von") or ""),
            daten_bis=str(kerzen.get("daten_bis") or ""),
            kerzen=roh_kerzen,
            config_hash=str(config_hash),
            code_commit=str(code_commit),
            strategie_version=str(strategie_version),
        )
        fehlend: list[str] = []
        for name, wert in (
            ("daten_fingerabdruck", pass_.daten_fingerabdruck),
            ("daten_von", pass_.daten_von), ("daten_bis", pass_.daten_bis),
            ("kerzen", pass_.kerzen), ("config_hash", pass_.config_hash),
            ("strategie_version", pass_.strategie_version),
        ):
            if name == "kerzen":
                if int(wert) <= 0:
                    fehlend.append(name)
            elif not wert:
                fehlend.append(name)
        if not pass_.code_commit and (WURZEL / ".git").exists():
            fehlend.append("code_commit")
        if fehlend:
            raise ValueError("Prüfpass unvollständig: " + ", ".join(fehlend))
        return pass_
