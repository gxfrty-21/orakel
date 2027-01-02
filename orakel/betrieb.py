"""Phase 8: Dauerbetrieb mit Zeitplan, Backoff und Ressourcenlimits.

Der Betrieb ist bewusst kein zweiter Scheduler neben dem bestehenden Takt. Er
ersetzt die direkte Abfolge in ``scheduler.takt_schritt`` durch einen Plan:

* Jeder Job hat ein Intervall und einen persistenten nächsten Versuch.
* Fehler führen zu exponentiellem Backoff; der Zustand überlebt Neustarts.
* Schreibintensive Jobs werden bei knapper Datenbank, knappem Speicher oder
  zu hohem Prozess-RSS übersprungen.
* Jeder Lauf landet kompakt in ``betrieb_laeufe`` und ist über API/CLI lesbar.

Es werden keine zusätzlichen Missionen, Artikel oder Kennzahlen erzeugt.
"""

from __future__ import annotations

import logging
import os
import shutil
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .config import Config
from .kern.data import frische_kennzahl
from .kern.db import Facts
from .intel import IntelNetz
from .knowledge import Vault
from .latenz import uebersicht as latenz_uebersicht
from .monitoring import melde_job_fehler
from .nexus.missionen import Missionen
from .sicherung import taegliche_sicherung
from .zeitlimit import Zeitlauf, Zeitlimit

LOGGER = logging.getLogger(__name__)
from .kern.paper import tick
from .spider import Spider

STATUS_KEY = "betrieb_status"
STATUS_VERSION = 1
# Der offene Health-Check liest nur die jüngsten Messungen und keine Ketten.
HEALTH_LATENZ_ZEILEN = 2_000
# Eine Fehlerstrecke meldet sich sofort und danach höchstens einmal je Tag.
WARNUNG_ABSTAND_SEKUNDEN = 24 * 3600


def _int(wert: object, standard: int, minimum: int = 0) -> int:
    try:
        return max(minimum, int(wert))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return standard


def _float(wert: object, standard: float, minimum: float = 0.0) -> float:
    try:
        return max(minimum, float(wert))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return standard


def _zeit(text: object) -> datetime | None:
    try:
        wert = datetime.fromisoformat(str(text))
    except (TypeError, ValueError):
        return None
    if wert.tzinfo is None:
        wert = wert.replace(tzinfo=timezone.utc)
    return wert


def _iso(wert: datetime) -> str:
    return wert.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def _rss_mb_windows() -> float | None:
    """Liest den Spitzen-RSS unter Windows über die Win32-API."""
    import ctypes
    from ctypes import wintypes

    class _ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(_ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        speicher = _ProcessMemoryCounters()
        speicher.cb = ctypes.sizeof(speicher)
        if not psapi.GetProcessMemoryInfo(
            kernel32.GetCurrentProcess(), ctypes.byref(speicher), speicher.cb
        ):
            return None
        return round(speicher.PeakWorkingSetSize / (1024 * 1024), 1)
    except Exception:
        return None


def _rss_mb() -> float | None:
    """Liest den Spitzen-RSS ohne zusätzliche Abhängigkeit."""
    if sys.platform == "win32":
        return _rss_mb_windows()
    try:
        import resource

        rss = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        # Linux meldet KiB, macOS Bytes.
        return round(rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024, 1)
    except Exception:
        return None


def datenbank_mb(pfad: str | Path) -> float:
    """Zählt DB plus WAL/SHM; eine wachsende WAL ist Teil des Verbrauchs."""
    basis = Path(pfad)
    bytes_gesamt = 0
    for datei in (basis, Path(f"{basis}-wal"), Path(f"{basis}-shm")):
        try:
            bytes_gesamt += datei.stat().st_size
        except OSError:
            pass
    return round(bytes_gesamt / (1024 * 1024), 2)


def ressourcen_snapshot(db: Facts) -> dict[str, Any]:
    db_mb = datenbank_mb(db.pfad)
    rss_mb = _rss_mb()
    frei_mb: float | None = None
    gesamt_mb: float | None = None
    try:
        nutzung = shutil.disk_usage(db.pfad.parent)
        frei_mb = round(nutzung.free / (1024 * 1024), 1)
        gesamt_mb = round(nutzung.total / (1024 * 1024), 1)
    except OSError:
        pass
    return {
        "db_mb": db_mb,
        "rss_mb": rss_mb,
        "freier_speicher_mb": frei_mb,
        "speicher_gesamt_mb": gesamt_mb,
        "prozess_pid": os.getpid(),
    }


@dataclass(frozen=True, slots=True)
class BetriebsGrenzen:
    """Harte Betriebsgrenzen und weiche Warnschwellen.

    0 bedeutet: diese Grenze oder Warnung ist absichtlich aus.
    """

    max_db_mb: float
    max_rss_mb: float
    min_freier_speicher_mb: float
    warn_freier_speicher_mb: float
    max_takt_sekunden: float
    max_laeufe: int

    @classmethod
    def aus_config(cls, cfg: Config) -> "BetriebsGrenzen":
        b = cfg.abschnitt("betrieb")
        minimum = _float(b.get("min_freier_speicher_mb"), 256.0)
        standard_warnung = max(320.0, minimum + 64.0) if minimum > 0 else 320.0
        warnung = _float(b.get("warn_freier_speicher_mb"), standard_warnung)
        if warnung > 0 and minimum > 0 and warnung <= minimum:
            raise ValueError(
                "config.toml: [betrieb] warn_freier_speicher_mb muss größer "
                "als min_freier_speicher_mb sein oder 0 zum Ausschalten")
        return cls(
            max_db_mb=_float(b.get("max_db_mb"), 512.0),
            max_rss_mb=_float(b.get("max_rss_mb"), 768.0),
            min_freier_speicher_mb=minimum,
            warn_freier_speicher_mb=warnung,
            max_takt_sekunden=_float(b.get("max_takt_sekunden"), 240.0),
            max_laeufe=_int(b.get("max_laeufe"), 1000, 100),
        )

    def als_dict(self) -> dict[str, Any]:
        return {
            "max_db_mb": self.max_db_mb,
            "max_rss_mb": self.max_rss_mb,
            "min_freier_speicher_mb": self.min_freier_speicher_mb,
            "warn_freier_speicher_mb": self.warn_freier_speicher_mb,
            "max_takt_sekunden": self.max_takt_sekunden,
            "max_laeufe": self.max_laeufe,
        }


@dataclass(frozen=True, slots=True)
class Job:
    """Ein geplanter Job. Die Funktion wird ausschließlich vom Takt gerufen."""

    name: str
    titel: str
    funktion: Callable[[], Any]
    intervall_sekunden: int
    backoff_max_sekunden: int
    ressourcen_intensiv: bool = False


def _job_fehler_text(_exc: Exception) -> str:
    """Nur der neutrale Text; die Exception steht im Serverlog."""
    return "Interner Fehler; Details im Serverlog"


def _job_fehler_detail(exc: Exception) -> str:
    """Fehlertext für das Sentry-Ereignis, nicht für API oder Oberfläche."""
    text = f"{type(exc).__name__}: {exc}".strip()
    return text[:500]


def _kompakte_details(wert: object) -> dict[str, Any]:
    """Nur skalare Kennzahlen ins Jobprotokoll, keine Artikeltexte."""
    if not isinstance(wert, dict):
        return {}
    erlaubt = {
        "quellen", "gelesen", "neu", "notizen", "analysiert", "fehler",
        "ausgefuehrt", "erledigt", "retries", "dead_letter", "leases",
        "weiterleitungen", "auftraege", "artikel", "kennung", "dauer_sekunden",
        "tasks_erzeugt", "tasks_verarbeitet", "profile", "tag",
        "pfad", "bytes", "integrity", "erstellt", "restore_ok", "tabellen",
        "abweichungen", "exakt", "freigegeben_bytes",
        "grund", "datenlauf", "vollstaendig", "schatten_kandidaten",
        "schatten_offen", "schatten_trades", "paper_nachweise", "familien",
    }
    out: dict[str, Any] = {}
    for schluessel, wert2 in wert.items():
        if schluessel not in erlaubt:
            continue
        if isinstance(wert2, (str, int, float, bool)) or wert2 is None:
            out[schluessel] = (wert2[:240] if isinstance(wert2, str) else wert2)
        elif isinstance(wert2, (list, tuple)):
            out[schluessel] = len(wert2)
    # Die Platzfreigabe der Sicherung je Regel bleibt im Jobprotokoll lesbar.
    freigabe = wert.get("freigabe")
    if isinstance(freigabe, dict):
        for regel in ("tagesstaende", "wochenstaende", "migrationsbackups"):
            eintrag = freigabe.get(regel)
            if isinstance(eintrag, dict):
                out[f"freigabe_{regel}_bytes"] = int(eintrag.get("bytes") or 0)
    return out


class Betrieb:
    """Führt fällige Jobs aus und hält ihren Zustand in SQLite."""

    def __init__(
        self,
        cfg: Config,
        db: Facts,
        *,
        jetzt_funktion: Callable[[], datetime] | None = None,
        jobs: dict[str, Callable[[], Any]] | None = None,
    ) -> None:
        self.cfg = cfg
        self.db = db
        self._jetzt_funktion = jetzt_funktion or (lambda: datetime.now(timezone.utc))
        self.grenzen = BetriebsGrenzen.aus_config(cfg)
        self.betrieb_cfg = cfg.abschnitt("betrieb")
        self.takt_sekunden = max(5, _int(cfg.abschnitt("paper").get("takt_sekunden"),
                                        60, 5))
        self._spider_ergebnis: dict[str, Any] | None = None
        self._status = self._status_laden()
        self._laufende: dict[str, Zeitlauf] = {}
        self.jobs = self._job_liste(jobs)

    def verwaisten_takt_raeumen(self) -> bool:
        """Entfernt einen «läuft»-Marker eines abgestürzten Prozesses.

        Der Marker liegt in SQLite und überlebt den Prozess. Nur der Besitzer
        des Arbeiter-Locks darf ihn setzen; beim Start eines neuen Besitzers
        ist er deshalb immer ein Absturzrest. Die alte Startzeit bleibt als
        ``letzter_abbruch`` sichtbar, wird aber nicht als laufend ausgegeben.
        """
        laeuft_seit = self._status.get("laeuft_seit")
        if not laeuft_seit:
            return False
        self._status["letzter_abbruch"] = laeuft_seit
        self._status["laeuft_seit"] = None
        self._status_speichern()
        return True

    # ---------- Zustand ----------
    def _jetzt(self) -> datetime:
        wert = self._jetzt_funktion()
        if wert.tzinfo is None:
            wert = wert.replace(tzinfo=timezone.utc)
        return wert.astimezone(timezone.utc).replace(microsecond=0)

    def _status_laden(self) -> dict[str, Any]:
        roh = self.db.zustand(STATUS_KEY)
        if not isinstance(roh, dict):
            roh = {}
        roh.setdefault("version", STATUS_VERSION)
        if not isinstance(roh.get("jobs"), dict):
            roh["jobs"] = {}
        roh.setdefault("letzter_takt", None)
        roh.setdefault("letzter_takt_status", None)
        roh.setdefault("letzter_takt_dauer_ms", 0)
        roh.setdefault("takt_nummer", 0)
        roh.setdefault("gestartet", None)
        roh.setdefault("laeuft_seit", None)
        roh.setdefault("letzter_abbruch", None)
        return roh

    def _job_status(self, name: str) -> dict[str, Any]:
        jobs = self._status.setdefault("jobs", {})
        eintrag = jobs.get(name)
        if not isinstance(eintrag, dict):
            eintrag = {}
            jobs[name] = eintrag
        for schluessel, standard in (
            ("letzter_start", None), ("letzter_erfolg", None),
            ("letzter_fehler", None), ("fehlschluesse", 0),
            ("naechster_versuch", None), ("backoff_sekunden", 0),
            ("letzter_status", None), ("uebersprungen", None),
            ("uebersprungen_grund", ""), ("fehler_seit", None),
            ("letzte_warnung_am", None),
        ):
            eintrag.setdefault(schluessel, standard)
        if (not eintrag.get("fehler_seit")
                and int(eintrag.get("fehlschluesse") or 0) > 0):
            # Altbestand vor Einführung von fehler_seit: Der gespeicherte
            # letzte Fehlerzeitpunkt ist der früheste bekannte Beleg und hält
            # die Fehlerstrecke in Warnleiste und Health sichtbar.
            letzter = eintrag.get("letzter_fehler")
            if isinstance(letzter, dict) and letzter.get("zeit"):
                eintrag["fehler_seit"] = str(letzter["zeit"])
        return eintrag

    def _status_speichern(self) -> None:
        self._status["version"] = STATUS_VERSION
        self._status["aktualisiert"] = _iso(self._jetzt())
        self.db.zustand_setzen(STATUS_KEY, self._status)

    # ---------- Plan ----------
    def _job_liste(self, jobs: dict[str, Callable[[], Any]] | None) -> list[Job]:
        from .scheduler import agenda_nachholen, konferenz_nachholen

        b = self.betrieb_cfg
        missionen_max = _int(b.get("max_missionen_pro_takt"), 5, 1)
        spider_aktiv = bool(self.cfg.abschnitt("spider").get("aktiv", True))
        unternehmen_aktiv = bool(
            self.cfg.abschnitt("unternehmen").get("aktiv", False))
        # Der Crawler läuft im Dauerbetrieb nur, wenn [crawler] aktiv = true.
        crawler_aktiv = bool(self.cfg.abschnitt("crawler").get("aktiv", False))
        sicherung_aktiv = bool(b.get("sicherung_aktiv", True))
        termine_cfg = self.cfg.abschnitt("termine")
        termine_aktiv = bool(termine_cfg.get("aktiv", False))

        def spider_lauf() -> dict[str, Any]:
            ergebnis = Spider(
                self.cfg, self.db, Vault(self.cfg.vault_ordner)).lauf()
            self._spider_ergebnis = ergebnis
            self.db.zustand_setzen("spider_letzter_lauf", ergebnis)
            # Ein Lauf, bei dem alle Quellen scheitern, ist kein Erfolg.
            if (int(ergebnis.get("quellen") or 0) > 0
                    and int(ergebnis.get("gelesen") or 0) == 0
                    and ergebnis.get("fehler")):
                raise RuntimeError(
                    f"Spider: {len(ergebnis['fehler'])} Quelle(n) fehlgeschlagen")
            return ergebnis

        def termine_laden() -> dict[str, Any]:
            from .termine import kalender_aus_config, laden

            return laden(self.db, kalender_aus_config(termine_cfg))

        def termine_lauf() -> dict[str, Any]:
            from .termine import abarbeiten, kalender_aus_config

            def gezielt(feeds: list[str]) -> dict[str, Any]:
                return Spider(self.cfg, self.db, Vault(self.cfg.vault_ordner)).lauf(nur_urls=feeds)

            ergebnis = abarbeiten(
                self.db, kalender_aus_config(termine_cfg), gezielt,
                verzoegerung_sekunden=_int(termine_cfg.get("verzoegerung_sekunden"), 60, 0),
                fenster_minuten=_int(termine_cfg.get("fenster_minuten"), 30, 1),
                abstand_sekunden=_int(termine_cfg.get("abstand_sekunden"), 120, 30))
            # Neue Meldungen zum Termin gehen im selben Takt an die Abteilungen.
            if ergebnis["neue_ids"]:
                bisher = (self._spider_ergebnis or {}).get("neue_ids") or []
                self._spider_ergebnis = {**(self._spider_ergebnis or {}),
                                         "neue_ids": [*bisher, *ergebnis["neue_ids"]]}
            return ergebnis

        def intel_lauf() -> dict[str, Any]:
            netz = IntelNetz(self.cfg, self.db, Vault(self.cfg.vault_ordner))
            ids = (self._spider_ergebnis or {}).get("neue_ids") or []
            return {**netz.verarbeite(ids), **netz.lernschleife()}

        def missionen_lauf() -> dict[str, Any]:
            return Missionen(self.db, vault=Vault(self.cfg.vault_ordner)
                             ).weiterarbeiten(max_tasks=missionen_max)

        def crawler_lauf() -> dict[str, Any]:
            from .crawler.stuendlich import stuendlicher_lauf

            return stuendlicher_lauf(dict(self.cfg.abschnitt("crawler")), self.db)

        def evidenz_lauf() -> dict[str, Any]:
            from .evidenz_takt import auswerten

            return auswerten(self.db, self.cfg)

        def unternehmen_lauf() -> dict[str, Any]:
            from .company.runtime import CompanyRuntime

            return CompanyRuntime(self.cfg, self.db).run()

        def sicherung_lauf() -> dict[str, Any]:
            db_pfad = Path(self.db.pfad)
            roh = str(b.get("sicherung_ordner") or "").strip()
            ordner = Path(roh).expanduser() if roh else db_pfad.parent / "backups"
            if not ordner.is_absolute():
                ordner = db_pfad.resolve().parent / ordner
            return taegliche_sicherung(
                db_pfad, ordner, jetzt=self._jetzt(),
                tage=_int(b.get("sicherung_tage"), 3, 1),
                wochen=_int(b.get("sicherung_wochen"), 0, 0),
                reserve_bytes=int(
                    self.grenzen.min_freier_speicher_mb * 1024 * 1024))

        plan = [
            Job("paper", "Paper-Takt", lambda: tick(self.cfg, self.db),
                0, _int(b.get("backoff_max_sekunden"), 3600, 60)),
            # Beide Jobs hängen vom Kalendertag ab. Sie nutzen die Uhr des
            # Betriebs, damit ein injizierter Teststand nicht von der Wanduhr
            # abhängt und die Coverage nicht mit der Tageszeit schwankt.
            Job("konferenz", "Mitternachtskonferenz",
                lambda: konferenz_nachholen(
                    self.cfg, self.db, jetzt_wert=self._jetzt()),
                0, _int(b.get("backoff_max_sekunden"), 3600, 60)),
            Job("agenda", "Abendagenda",
                lambda: agenda_nachholen(
                    self.cfg, self.db, jetzt_wert=self._jetzt()),
                0, _int(b.get("backoff_max_sekunden"), 3600, 60)),
        ]
        # Die Evidenz-Auswertung hängt am Datenlauf-Marker der Pipeline und
        # läuft deshalb höchstens einmal je Lauf. Sie steht nach den Kernjobs
        # und vor den optionalen Schwerjobs, damit sie das Taktbudget erhält.
        plan.append(Job(
            "evidenz", "Evidenz auswerten", evidenz_lauf,
            _int(b.get("evidenz_intervall_minuten"), 15, 1) * 60,
            _int(b.get("backoff_max_sekunden"), 3600, 60),
            ressourcen_intensiv=True,
        ))
        if sicherung_aktiv:
            plan.append(Job(
                "sicherung", "Tägliche SQLite-Sicherung",
                sicherung_lauf,
                24 * 3600,
                _int(b.get("backoff_max_sekunden"), 3600, 60),
                ressourcen_intensiv=True,
            ))
        if spider_aktiv:
            plan.append(Job(
                "spider", "Quellen abrufen",
                spider_lauf,
                _int(b.get("spider_intervall_minuten"), 360, 1) * 60,
                _int(b.get("spider_backoff_max_sekunden"), 21600, 60),
                ressourcen_intensiv=True,
            ))
        if termine_aktiv:
            plan.extend([
                Job("termine_laden", "Veröffentlichungstermine laden", termine_laden,
                    _int(termine_cfg.get("laden_stunden"), 24, 1) * 3600,
                    _int(b.get("backoff_max_sekunden"), 3600, 60)),
                Job("termine", "Feeds zum Termin", termine_lauf,
                    0, _int(b.get("backoff_max_sekunden"), 3600, 60)),
            ])
        plan.extend([
            Job("intel", "Intelligence-Netz",
                intel_lauf, 0, _int(b.get("backoff_max_sekunden"), 3600, 60)),
            Job("missionen", "Missionen-Queue",
                missionen_lauf, 0, _int(b.get("backoff_max_sekunden"), 3600, 60)),
        ])
        if unternehmen_aktiv:
            plan.append(Job(
                "unternehmen", "Company-Schicht",
                unternehmen_lauf,
                _int(b.get("unternehmen_intervall_minuten"), 60, 1) * 60,
                _int(b.get("backoff_max_sekunden"), 3600, 60),
                ressourcen_intensiv=True,
            ))
        if crawler_aktiv:
            plan.append(Job(
                "crawler", "Crawler (Tiefe)",
                crawler_lauf,
                _int(b.get("crawler_intervall_minuten"), 60, 1) * 60,
                _int(b.get("backoff_max_sekunden"), 3600, 60),
                ressourcen_intensiv=True,
            ))
        if jobs is None:
            return plan
        # Tests und kontrollierte Läufe können einzelne Funktionen ersetzen.
        nach_name = {job.name: job for job in plan}
        ersetzt: list[Job] = []
        for name, funktion in jobs.items():
            if name not in nach_name:
                raise ValueError(f"Unbekannter Betriebsjob: {name}")
            ersetzt.append(replace(nach_name[name], funktion=funktion))
        return ersetzt

    # ---------- Ausführung ----------
    def _faellig(self, job: Job, status: dict[str, Any], jetzt: datetime) -> bool:
        naechster = _zeit(status.get("naechster_versuch"))
        return naechster is None or jetzt >= naechster

    def _backoff(self, status: dict[str, Any], maximum: int) -> int:
        basis = _int(self.betrieb_cfg.get("backoff_basis_sekunden"), 60, 1)
        versuche = max(1, int(status.get("fehlschluesse") or 0))
        return min(int(maximum), basis * (2 ** min(versuche - 1, 16)))

    def _budget_grund(self, job: Job, snapshot: dict[str, Any],
                      start: float | None = None) -> str:
        if start is not None and self.grenzen.max_takt_sekunden > 0:
            if time.monotonic() - start >= self.grenzen.max_takt_sekunden:
                return (f"Taktbudget von {self.grenzen.max_takt_sekunden:g} s "
                        "überschritten")
        if not job.ressourcen_intensiv:
            return ""
        if self.grenzen.max_db_mb > 0 and snapshot["db_mb"] >= self.grenzen.max_db_mb:
            return (f"Datenbank {snapshot['db_mb']:.1f} MB ≥ "
                    f"{self.grenzen.max_db_mb:g} MB")
        if (self.grenzen.max_rss_mb > 0 and snapshot.get("rss_mb") is not None
                and snapshot["rss_mb"] >= self.grenzen.max_rss_mb):
            return (f"Prozess-RSS {snapshot['rss_mb']:.1f} MB ≥ "
                    f"{self.grenzen.max_rss_mb:g} MB")
        frei = snapshot.get("freier_speicher_mb")
        if (self.grenzen.min_freier_speicher_mb > 0 and frei is not None
                and frei <= self.grenzen.min_freier_speicher_mb):
            return (f"Freier Speicher {frei:.1f} MB ≤ "
                    f"{self.grenzen.min_freier_speicher_mb:g} MB")
        return ""

    def _pause_nach_grenze(self) -> int:
        return _int(self.betrieb_cfg.get("grenze_pause_sekunden"), 300, 30)

    def _job_fehler_melden(self, job: Job, status: dict[str, Any],
                           jetzt: datetime, fehlertext: str) -> None:
        """Meldet einen Jobfehler an Sentry: sofort, danach höchstens je Tag.

        Der Beginn der Fehlerstrecke steht unabhängig von Sentry im Jobzustand,
        damit die Oberfläche «seit wann» anzeigen kann. Ein erfolgreicher Lauf
        setzt Fehlerstrecke und Tagesgrenze zurück.
        """
        jetzt_iso = _iso(jetzt)
        seit = status.get("fehler_seit")
        if not seit:
            seit = jetzt_iso
            status["fehler_seit"] = seit
        letzte = _zeit(status.get("letzte_warnung_am"))
        if letzte is not None and (jetzt - letzte).total_seconds() < WARNUNG_ABSTAND_SEKUNDEN:
            return
        wiederholung = letzte is not None
        gemeldet = melde_job_fehler(
            job.name, job.titel, fehlertext, zeit=jetzt_iso, seit=str(seit),
            fehlschluesse=int(status.get("fehlschluesse") or 0),
            wiederholung=wiederholung,
        )
        if gemeldet:
            status["letzte_warnung_am"] = jetzt_iso

    def _protokoll(self, job: str, status: str, dauer_ms: int = 0,
                   fehler: str = "", details: dict[str, Any] | None = None) -> None:
        try:
            self.db.betrieb_lauf_speichern(
                job, status, dauer_ms=dauer_ms, fehler=fehler,
                details=_kompakte_details(details or {}),
            )
        except Exception:  # noqa: BLE001 - das Protokoll darf den Betrieb nie anhalten
            LOGGER.warning("Betriebsprotokoll für %s nicht gespeichert", job, exc_info=True)

    def takt(self, erzwungen: set[str] | None = None) -> dict[str, Any]:
        """Führt alle fälligen Jobs aus; hält den Lauf-Marker ehrlich."""
        self._status["laeuft_seit"] = _iso(self._jetzt())
        self._status_speichern()
        try:
            return self._takt_ausfuehren(erzwungen)
        finally:
            self._status["laeuft_seit"] = None
            self._status_speichern()

    def _takt_ausfuehren(self, erzwungen: set[str] | None = None) -> dict[str, Any]:
        """Innere Takt-Schleife; der Wrapper räumt den Lauf-Marker."""
        erzwungen = set(erzwungen or ())
        jetzt = self._jetzt()
        self._status["gestartet"] = self._status.get("gestartet") or _iso(jetzt)
        self._status["takt_nummer"] = int(self._status.get("takt_nummer") or 0) + 1
        self._spider_ergebnis = None
        budget_start = time.monotonic()
        snapshot = ressourcen_snapshot(self.db)
        ergebnis: dict[str, Any] = {
            "betrieb": {
                "takt": _iso(jetzt),
                "takt_nummer": self._status["takt_nummer"],
                "jobs": {},
                "uebersprungen": {},
            }
        }
        fehler_im_takt = False

        for job in self.jobs:
            status = self._job_status(job.name)
            if not self._faellig(job, status, jetzt) and job.name not in erzwungen:
                continue

            vorheriger = self._laufende.get(job.name)
            if vorheriger is not None and vorheriger.lebt():
                fehler_im_takt = True
                text = (f"Vorheriger {job.titel}-Lauf läuft noch; "
                        "es wird kein zweiter gestartet")
                status["letzter_status"] = "blockiert"
                status["uebersprungen"] = _iso(jetzt)
                status["uebersprungen_grund"] = text
                status["naechster_versuch"] = _iso(
                    jetzt + timedelta(seconds=self._pause_nach_grenze()))
                ergebnis[job.name] = {"uebersprungen": text}
                ergebnis["betrieb"]["uebersprungen"][job.name] = text
                ergebnis["betrieb"]["jobs"][job.name] = "blockiert"
                self._protokoll(job.name, "uebersprungen", 0, text)
                self._status_speichern()
                continue

            grund = self._budget_grund(job, snapshot, budget_start)
            if grund:
                status["letzter_status"] = "uebersprungen"
                status["uebersprungen"] = _iso(jetzt)
                status["uebersprungen_grund"] = grund
                status["naechster_versuch"] = _iso(
                    jetzt + timedelta(seconds=self._pause_nach_grenze()))
                ergebnis[job.name] = {"uebersprungen": grund}
                ergebnis["betrieb"]["uebersprungen"][job.name] = grund
                ergebnis["betrieb"]["jobs"][job.name] = "uebersprungen"
                self._protokoll(job.name, "uebersprungen", 0, grund)
                self._status_speichern()
                continue

            status["letzter_start"] = _iso(jetzt)
            status["uebersprungen"] = None
            status["uebersprungen_grund"] = ""
            beginn = time.monotonic()
            try:
                zeitlauf = Zeitlauf(
                    job.funktion, name=f"betrieb-{job.name}",
                ).starten()
                self._laufende[job.name] = zeitlauf
                wert = zeitlauf.warte(self.grenzen.max_takt_sekunden)
                dauer = int((time.monotonic() - beginn) * 1000)
                status["letzter_erfolg"] = _iso(jetzt)
                status["letzter_status"] = "ok"
                status["fehlschluesse"] = 0
                status["backoff_sekunden"] = 0
                status["fehler_seit"] = None
                status["letzte_warnung_am"] = None
                status["naechster_versuch"] = _iso(
                    jetzt + timedelta(seconds=job.intervall_sekunden))
                ergebnis[job.name] = wert
                ergebnis["betrieb"]["jobs"][job.name] = "ok"
                self._protokoll(job.name, "ok", dauer, "", _kompakte_details(wert))
            except Zeitlimit as exc:
                dauer = int((time.monotonic() - beginn) * 1000)
                fehler_im_takt = True
                text = str(exc)
                status["letzter_status"] = "fehler"
                status["fehlschluesse"] = int(status.get("fehlschluesse") or 0) + 1
                status["backoff_sekunden"] = self._backoff(
                    status, job.backoff_max_sekunden)
                status["naechster_versuch"] = _iso(
                    jetzt + timedelta(seconds=status["backoff_sekunden"]))
                status["letzter_fehler"] = {
                    "zeit": _iso(jetzt), "text": text, "art": "Zeitlimit",
                }
                ergebnis[job.name] = {"fehler": text}
                ergebnis["betrieb"]["jobs"][job.name] = "fehler"
                self._protokoll(job.name, "fehler", dauer, text)
                self._job_fehler_melden(job, status, jetzt, text)
                # WARNING statt ERROR: Sentry-Ereignisse kommen genau einmal
                # je Fehlerstrecke und Tag aus _job_fehler_melden, nicht aus
                # dem Logging-Integration bei jedem Wiederholungsversuch.
                LOGGER.warning("Betriebsjob %s: %s", job.name, text)
                try:
                    self.db.ereignis(
                        "fehler", "Betrieb",
                        f"{job.titel}: {text}; nächster Versuch "
                        f"in {status['backoff_sekunden']} s")
                except Exception:  # noqa: BLE001 - Ereignis stoppt den Takt nicht
                    LOGGER.warning("Betriebsereignis für %s nicht gespeichert",
                                   job.name, exc_info=True)
            except Exception as exc:
                dauer = int((time.monotonic() - beginn) * 1000)
                fehler_im_takt = True
                LOGGER.warning("Betriebsjob %s fehlgeschlagen", job.name, exc_info=True)
                status["letzter_status"] = "fehler"
                status["fehlschluesse"] = int(status.get("fehlschluesse") or 0) + 1
                status["backoff_sekunden"] = self._backoff(
                    status, job.backoff_max_sekunden)
                status["naechster_versuch"] = _iso(
                    jetzt + timedelta(seconds=status["backoff_sekunden"]))
                status["letzter_fehler"] = {
                    "zeit": _iso(jetzt),
                    "text": _job_fehler_text(exc),
                    # Kein Exception-Typ nach außen; der steht im Serverlog.
                    "art": "Fehler",
                }
                ergebnis[job.name] = {"fehler": _job_fehler_text(exc)}
                ergebnis["betrieb"]["jobs"][job.name] = "fehler"
                self._protokoll(job.name, "fehler", dauer, _job_fehler_text(exc))
                self._job_fehler_melden(job, status, jetzt, _job_fehler_detail(exc))
                try:
                    self.db.ereignis(
                        "fehler", "Betrieb",
                        f"{job.titel}: {_job_fehler_text(exc)}; nächster Versuch "
                        f"in {status['backoff_sekunden']} s")
                except Exception:  # noqa: BLE001 - ein fehlendes Ereignis stoppt den Takt nicht
                    LOGGER.warning("Betriebsereignis für %s nicht gespeichert", job.name,
                                   exc_info=True)
            finally:
                lauf = self._laufende.get(job.name)
                if lauf is not None and not lauf.lebt():
                    self._laufende.pop(job.name, None)
                self._status_speichern()

        self._status["letzter_takt"] = _iso(jetzt)
        self._status["letzter_takt_status"] = "fehler" if fehler_im_takt else "ok"
        self._status["letzter_takt_dauer_ms"] = int(
            (time.monotonic() - budget_start) * 1000)
        self._status_speichern()
        try:
            self.db.betrieb_laeufe_trim(self.grenzen.max_laeufe)
        except Exception:  # noqa: BLE001 - Aufräumen ist nicht kritisch für den Takt
            LOGGER.warning("Betriebsläufe konnten nicht gekürzt werden", exc_info=True)
        try:
            self.db.latenz_trim()
        except Exception:  # noqa: BLE001 - Aufräumen ist nicht kritisch für den Takt
            LOGGER.warning("Latenzmessungen konnten nicht gekürzt werden", exc_info=True)
        ergebnis["betrieb"]["status"] = self._status["letzter_takt_status"]
        ergebnis["betrieb"]["dauer_ms"] = self._status["letzter_takt_dauer_ms"]
        return ergebnis

    # ---------- Monitoring ----------
    def _takt_aktiv(self, jetzt: datetime) -> bool:
        letzter = _zeit(self._status.get("letzter_takt"))
        if letzter is None:
            return False
        return (jetzt - letzter).total_seconds() <= max(300, 2 * self.takt_sekunden)

    def status_daten(self, jetzt_wert: datetime | None = None, *,
                     kompakt: bool = False) -> dict[str, Any]:
        jetzt = jetzt_wert or self._jetzt()
        snapshot = ressourcen_snapshot(self.db)
        aktiv = self._takt_aktiv(jetzt)
        letzter = _zeit(self._status.get("letzter_takt"))
        jobs: list[dict[str, Any]] = []
        warnungen: list[dict[str, Any]] = []

        for job in self.jobs:
            status = self._job_status(job.name)
            naechster = _zeit(status.get("naechster_versuch"))
            if naechster is None:
                zustand = "bereit"
            elif naechster > jetzt:
                zustand = ("backoff" if int(status.get("fehlschluesse") or 0)
                           else "wartet")
            elif int(status.get("fehlschluesse") or 0):
                zustand = "fehler"
            else:
                zustand = "faellig"
            eintrag = {
                "name": job.name,
                "titel": job.titel,
                "zustand": zustand,
                "intervall_sekunden": job.intervall_sekunden,
                "ressourcen_intensiv": job.ressourcen_intensiv,
                "letzter_start": status.get("letzter_start"),
                "letzter_erfolg": status.get("letzter_erfolg"),
                "letzter_fehler": status.get("letzter_fehler"),
                "letzter_status": status.get("letzter_status"),
                "fehlschluesse": int(status.get("fehlschluesse") or 0),
                "backoff_sekunden": int(status.get("backoff_sekunden") or 0),
                "fehler_seit": status.get("fehler_seit"),
                "naechster_versuch": status.get("naechster_versuch"),
                "uebersprungen": status.get("uebersprungen"),
                "uebersprungen_grund": status.get("uebersprungen_grund") or "",
            }
            jobs.append(eintrag)
            if int(status.get("fehlschluesse") or 0):
                letzter_fehler = status.get("letzter_fehler") or {}
                seit = status.get("fehler_seit")
                warnungen.append({
                    "stufe": "warnung",
                    "job": job.name,
                    "fehler_seit": seit,
                    "text": (f"{job.titel}: {int(status['fehlschluesse'])} "
                             f"Fehlversuch(e)"
                             + (f" seit {seit}" if seit else "")
                             + f", Backoff "
                             f"{int(status.get('backoff_sekunden') or 0)} s"
                             + (f" ({letzter_fehler.get('text')})"
                                if letzter_fehler.get("text") else "")),
                })
            if naechster is not None and naechster < jetzt - timedelta(
                    seconds=max(300, job.intervall_sekunden)):
                warnungen.append({
                    "stufe": "warnung", "job": job.name,
                    "text": f"{job.titel} ist seit {_iso(naechster)} überfällig.",
                })

        if self.grenzen.max_db_mb > 0 and snapshot["db_mb"] >= self.grenzen.max_db_mb:
            warnungen.append({"stufe": "fehler", "job": "ressourcen",
                              "text": (f"Datenbank {snapshot['db_mb']:.1f} MB hat "
                                       f"das Limit {self.grenzen.max_db_mb:g} MB erreicht.")})
        if (self.grenzen.max_rss_mb > 0 and snapshot.get("rss_mb") is not None
                and snapshot["rss_mb"] >= self.grenzen.max_rss_mb):
            warnungen.append({"stufe": "fehler", "job": "ressourcen",
                              "text": (f"Prozess-RSS {snapshot['rss_mb']:.1f} MB hat "
                                       f"das Limit {self.grenzen.max_rss_mb:g} MB erreicht.")})
        frei = snapshot.get("freier_speicher_mb")
        if (self.grenzen.min_freier_speicher_mb > 0 and frei is not None
                and frei <= self.grenzen.min_freier_speicher_mb):
            warnungen.append({"stufe": "fehler", "job": "ressourcen",
                              "text": (f"Nur {frei:.1f} MB freier Speicher; Limit "
                                       f"{self.grenzen.min_freier_speicher_mb:g} MB.")})
        elif (self.grenzen.warn_freier_speicher_mb > 0 and frei is not None
                and frei <= self.grenzen.warn_freier_speicher_mb):
            pause = (f", Pause-Limit {self.grenzen.min_freier_speicher_mb:g} MB"
                     if self.grenzen.min_freier_speicher_mb > 0 else "")
            warnungen.append({
                "stufe": "warnung", "job": "ressourcen",
                "text": (f"Nur {frei:.1f} MB freier Speicher auf dem Daten-Volume; "
                         f"Warnschwelle {self.grenzen.warn_freier_speicher_mb:g} MB"
                         f"{pause}."),
            })

        if letzter is None:
            takt_zustand = "aus"
            warnungen.append({
                "stufe": "info", "job": "takt",
                "text": ("Noch kein Takt ausgeführt. Dauerbetrieb starten mit "
                         "`serve --takt` oder `ORAKEL_TAKT=1`."),
            })
        elif aktiv:
            takt_zustand = "laeuft"
        else:
            takt_zustand = "ueberfaellig"
            warnungen.append({
                "stufe": "warnung", "job": "takt",
                "text": (f"Letzter Takt {_iso(letzter)}; der Hintergrund-Takt "
                         "läuft nicht oder ist blockiert."),
            })
        if self._status.get("letzter_takt_status") == "fehler":
            warnungen.append({"stufe": "warnung", "job": "takt",
                              "text": "Der letzte Takt hatte mindestens einen fehlgeschlagenen Job."})

        try:
            daten = {
                "artikel": int(self.db.artikel_statistik()["gesamt"]),
                "missionen": int(self.db.nexus_mission_statistik().get("gesamt") or 0),
                "intel": self.db.intel_statistik(),
            }
        except Exception:
            daten = {"artikel": 0, "missionen": 0, "intel": {}}
        try:
            historie = self.db.betrieb_laeufe(20)
            statistik = self.db.betrieb_statistik(24)
        except Exception:
            historie, statistik = [], {"stunden": 24, "gesamt": 0, "fehler": 0,
                                       "uebersprungen": 0}
        try:
            if kompakt:
                latenz = latenz_uebersicht(
                    self.db, stunden=24, max_zeilen=HEALTH_LATENZ_ZEILEN,
                    mit_ketten=False)
            else:
                latenz = latenz_uebersicht(self.db, stunden=24)
        except Exception:
            LOGGER.warning("Latenzübersicht nicht lesbar", exc_info=True)
            latenz = {
                "fenster_stunden": 24, "messungen": 0, "anzahl_gesamt": 0,
                "gekuerzt": False, "stufen": [], "ketten": [],
                "hinweis": "Latenzmessungen konnten nicht gelesen werden.",
            }
        try:
            datenfrische: list[dict[str, Any]] = []
            for zeile in self.db.kerzen_uebersicht():
                kennzahl = frische_kennzahl(zeile["juengste"], self.cfg["daten"],
                                            zeile["zeitrahmen"], jetzt)
                if kennzahl is not None:
                    kennzahl.update(symbol=zeile["symbol"],
                                    zeitrahmen=zeile["zeitrahmen"])
                    datenfrische.append(kennzahl)
        except Exception:
            datenfrische = []

        ok = not any(w["stufe"] in ("fehler", "warnung") for w in warnungen)
        return {
            "ok": ok,
            "generiert": _iso(jetzt),
            "takt": {
                "status": takt_zustand,
                "aktiv": aktiv,
                "letzter": self._status.get("letzter_takt"),
                "letzter_status": self._status.get("letzter_takt_status"),
                "dauer_ms": int(self._status.get("letzter_takt_dauer_ms") or 0),
                "takt_nummer": int(self._status.get("takt_nummer") or 0),
                "laeuft_seit": self._status.get("laeuft_seit"),
                "letzter_abbruch": self._status.get("letzter_abbruch"),
                "intervall_sekunden": self.takt_sekunden,
            },
            "jobs": jobs,
            "ressourcen": {**snapshot, "limits": self.grenzen.als_dict()},
            "daten": daten,
            "datenfrische": datenfrische,
            "daten_vorwarnung": _daten_vorwarnung(datenfrische),
            "statistik": statistik,
            "letzte_laeufe": historie,
            "latenz": latenz,
            "warnungen": warnungen,
        }


def betrieb_status(cfg: Config, db: Facts,
                   jetzt_wert: datetime | None = None, *,
                   kompakt: bool = False) -> dict[str, Any]:
    """Bequemer, seiteneffektfreier Einstieg für API, CLI und Health."""
    return Betrieb(cfg, db).status_daten(jetzt_wert, kompakt=kompakt)


VORWARNUNG_KURSE_STUNDEN = 2.0


def _daten_vorwarnung(datenfrische: list[dict[str, Any]]) -> dict[str, Any]:
    """Reihen zwischen Vorwarnschwelle und Frischegrenze für /api/health.

    Die Vorwarnung ändert die Frischeprüfung nicht: Sie meldet nur Reihen, die
    weiterhin als frisch gelten, aber älter als ``VORWARNUNG_KURSE_STUNDEN``
    sind. Reihen über der Frischegrenze stehen bereits als ``frisch: false`` in
    ``datenfrische``; sie sind keine Vorwarnung mehr.
    """
    reihen = [
        {
            "symbol": kennzahl.get("symbol"),
            "zeitrahmen": kennzahl.get("zeitrahmen"),
            "juengste": kennzahl.get("juengste"),
            "alter_stunden": kennzahl.get("alter_stunden"),
            "max_alter_stunden": kennzahl.get("max_alter_stunden"),
        }
        for kennzahl in datenfrische
        if kennzahl.get("frisch") is True
        and float(kennzahl.get("alter_stunden") or 0.0) > VORWARNUNG_KURSE_STUNDEN
    ]
    return {
        "grenze_stunden": VORWARNUNG_KURSE_STUNDEN,
        "aktiv": bool(reihen),
        "reihen": reihen,
    }


def betrieb_health(cfg: Config, db: Facts,
                   jetzt_wert: datetime | None = None) -> dict[str, Any]:
    """Kompakte, nicht geheime Betriebszeile für /api/health."""
    daten = betrieb_status(cfg, db, jetzt_wert, kompakt=True)
    warnungen = daten["warnungen"]
    latenz = daten.get("latenz") or {}
    grenzen = daten["ressourcen"]["limits"]
    # Fehlerstrecken je Job für die sichtbare Warnung in der Oberfläche.
    # Auch der offene Health-Check trägt sie kompakt und ohne Stacktrace.
    job_warnungen = [
        {
            "job": job["name"],
            "titel": job["titel"],
            "seit": job.get("fehler_seit"),
            "text": ((job.get("letzter_fehler") or {}).get("text") or ""),
            "fehlschluesse": int(job.get("fehlschluesse") or 0),
        }
        for job in daten["jobs"]
        if job.get("fehler_seit") and int(job.get("fehlschluesse") or 0)
    ]
    return {
        "status": daten["takt"]["status"],
        "letzter_takt": daten["takt"]["letzter"],
        "laeuft_seit": daten["takt"].get("laeuft_seit"),
        "letzter_abbruch": daten["takt"].get("letzter_abbruch"),
        "jobs": len(daten["jobs"]),
        # Info-Hinweise wie der bewusst deaktivierte Takt sind keine Warnungen.
        "warnungen": sum(1 for w in warnungen
                         if w.get("stufe") in ("warnung", "fehler")),
        "hinweise": sum(1 for w in warnungen if w.get("stufe") == "info"),
        "job_warnungen": job_warnungen,
        "db_mb": daten["ressourcen"]["db_mb"],
        "rss_mb": daten["ressourcen"].get("rss_mb"),
        "freier_speicher_mb": daten["ressourcen"].get("freier_speicher_mb"),
        # Die geladenen Schwellen stehen direkt neben dem gemessenen Wert.
        "min_freier_speicher_mb": grenzen["min_freier_speicher_mb"],
        "warn_freier_speicher_mb": grenzen["warn_freier_speicher_mb"],
        # Vorwarnung vor der 4-h-Sperre; die Frischeprüfung bleibt unverändert.
        "daten_vorwarnung": daten["daten_vorwarnung"],
        # Kompakt für den offenen Health-Check; die vollen Details stehen
        # hinter dem Login unter /api/betrieb.
        "latenz": {
            "fenster_stunden": latenz.get("fenster_stunden"),
            "gekuerzt": latenz.get("gekuerzt"),
            "stufen": [
                {"stufe": s.get("stufe"), "anzahl": s.get("anzahl"),
                 "p50_ms": s.get("p50_ms"), "p95_ms": s.get("p95_ms")}
                for s in latenz.get("stufen") or []
            ],
        },
    }
