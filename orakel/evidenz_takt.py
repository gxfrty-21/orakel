"""Automatische Evidenz-Auswertung nach einem Datenlauf.

Der Betriebsjob ``evidenz`` ruft diese Funktion. Sie wertet das Schattenbuch
vorwärts aus, prüft die registrierten Paper-Nachweise und liest das
Familienregister. Geschrieben werden nur ``schatten_kandidaten``,
``schatten_trades`` und ``paper_nachweis`` sowie zwei Zustandsschlüssel; das
Familienregister liest nur. Keine Order, kein Stop, keine Menge, keine Auswahl
und keine Risikogrenze wird geändert.

Der Job wartet höchstens ``evidenz_warte_sekunden`` auf die Auswertung und
kehrt danach in den Takt zurück. Ein langer Schatten-Backtest läuft im
Hintergrund weiter; das Ergebnis steht bei der nächsten Prüfung bereit. Die
Schattenauswertung selbst ist zusätzlich auf ein Zeit- und Mengenbudget
begrenzt: Ist es erschöpft, bleibt der Lauf-Marker stehen und die restlichen
Kandidaten folgen bei der nächsten Prüfung.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

from .config import Config
from .familie import bericht as familie_bericht
from .kern.db import Facts, jetzt
from .paper_nachweis import bericht as paper_bericht
from .schattenbuch import Schattenlauf, bewerte_offene

MARKER = "evidenz_letzte_lauf_id"
LETZTE = "evidenz_letzte_auswertung"
# Standardbudget je Aufruf; [betrieb] kann die Werte überschreiben.
MAX_SEKUNDEN = 20.0
MAX_KANDIDATEN = 10
WARTE_SEKUNDEN = 2.0
# Harte Obergrenze für den gesamten Hintergrundfaden. Das Budget je Kandidat
# begrenzt die Arbeit; diese Grenze verhindert einen dauerhaft hängenden Faden.
MAX_LAUF_SEKUNDEN = 900.0

LOGGER = logging.getLogger(__name__)


def _zahl(wert: object, standard: float, minimum: float = 0.0) -> float:
    try:
        return max(minimum, float(wert))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return standard


def _budget(cfg: Config) -> tuple[float, int]:
    """Liest Zeit- und Mengenbudget des Evidenzlaufs aus der Konfiguration."""
    b = cfg.abschnitt("betrieb")
    sekunden = _zahl(b.get("evidenz_max_sekunden"), MAX_SEKUNDEN)
    try:
        anzahl = max(1, int(b.get("evidenz_max_kandidaten", MAX_KANDIDATEN)))
    except (TypeError, ValueError):
        anzahl = MAX_KANDIDATEN
    return sekunden, anzahl


def _wartezeit(cfg: Config) -> float:
    """So lange darf der Takt höchstens auf den Evidenzlauf warten."""
    return _zahl(cfg.abschnitt("betrieb").get("evidenz_warte_sekunden"),
                 WARTE_SEKUNDEN)


class _Lauf:
    """Ein Evidenzlauf im Hintergrund; höchstens einer je Prozess."""

    def __init__(self, db: Facts, cfg: Config, lauf: str) -> None:
        self.db = db
        self.cfg = cfg
        self.lauf = lauf
        self.ergebnis: dict[str, Any] | None = None
        self.fehler: BaseException | None = None
        self.fehler_gemeldet = False
        self.beginn = time.monotonic()
        self._wecker: threading.Timer | None = None
        self.faden = threading.Thread(
            target=self._arbeite, daemon=True, name="orakel-evidenz",
        )

    def _arbeite(self) -> None:
        try:
            self.ergebnis = _fuehre_aus(self.db, self.cfg, self.lauf)
        except BaseException as exc:  # noqa: BLE001 - Fehler beim nächsten Aufruf melden
            self.fehler = exc
        finally:
            if self._wecker is not None:
                self._wecker.cancel()

    def _zeitlimit_markieren(self) -> None:
        """Markiert den Lauf nach der Obergrenze, auch ohne nächsten Aufruf."""
        if (self.faden.is_alive() and self.ergebnis is None
                and self.fehler is None):
            self.fehler = TimeoutError(
                f"Evidenz-Auswertung überschritt {MAX_LAUF_SEKUNDEN:g} s"
            )

    def zeitlimit_erreicht(self) -> bool:
        return time.monotonic() - self.beginn >= MAX_LAUF_SEKUNDEN


_LAEUFT: _Lauf | None = None
_SPERRE = threading.Lock()


def _starten(db: Facts, cfg: Config, lauf: str) -> _Lauf:
    global _LAEUFT
    ziel = _Lauf(db, cfg, lauf)
    with _SPERRE:
        _LAEUFT = ziel
        try:
            ziel.faden.start()
            if ziel.faden.is_alive():
                ziel._wecker = threading.Timer(
                    MAX_LAUF_SEKUNDEN, ziel._zeitlimit_markieren,
                )
                ziel._wecker.daemon = True
                ziel._wecker.start()
        except BaseException:
            _LAEUFT = None
            if ziel._wecker is not None:
                ziel._wecker.cancel()
            raise
    return ziel


def _fertig(ziel: _Lauf) -> dict[str, Any]:
    """Ergebnis eines beendeten Laufs; Details bleiben im Serverlog."""
    if ziel.fehler is not None:
        if not ziel.fehler_gemeldet:
            # WARNING statt ERROR: Sentry-Ereignisse für Jobfehler kommen
            # gedrosselt aus dem Betrieb (einmal je Fehlerstrecke und Tag),
            # nicht aus der Logging-Integration bei jedem Wiederholungsversuch.
            LOGGER.warning("Evidenz-Auswertung fehlgeschlagen", exc_info=ziel.fehler)
            ziel.fehler_gemeldet = True
        raise RuntimeError(
            "Evidenz-Auswertung fehlgeschlagen; Details im Serverlog"
        ) from ziel.fehler
    if ziel.ergebnis is not None:
        return ziel.ergebnis
    return {
        "ausgefuehrt": False,
        "datenlauf": ziel.lauf,
        "grund": "Auswertung ohne Ergebnis beendet",
    }


def _fuehre_aus(db: Facts, cfg: Config, lauf: str) -> dict[str, Any]:
    """Wertet alle drei Teile aus und setzt den Marker nach vollem Durchgang."""
    beginn = time.monotonic()
    fehler: list[str] = []
    schatten = Schattenlauf(zeilen=[], gesamt=0, trades=0, rest=0)
    papier: dict[str, Any] = {}
    register: dict[str, Any] = {}

    try:
        frist, menge = _budget(cfg)
        schatten = bewerte_offene(
            db, cfg, frist_sekunden=frist, max_kandidaten=menge,
        )
    except Exception as exc:  # noqa: BLE001 - die anderen Teile laufen weiter
        fehler.append(f"Schattenbuch: {type(exc).__name__}: {exc}")
    try:
        papier = paper_bericht(db)
    except Exception as exc:  # noqa: BLE001 - die anderen Teile laufen weiter
        fehler.append(f"Paper-Nachweis: {type(exc).__name__}: {exc}")
    try:
        register = familie_bericht(db)
    except Exception as exc:  # noqa: BLE001 - die anderen Teile laufen weiter
        fehler.append(f"Familienregister: {type(exc).__name__}: {exc}")

    if fehler:
        raise RuntimeError(
            "Evidenz-Auswertung unvollständig: " + " | ".join(fehler)
        )

    if schatten.vollstaendig:
        with db.conn() as c:
            db.zustand_setzen(MARKER, lauf, c=c)
            db.zustand_setzen(LETZTE, jetzt(), c=c)

    nachweise = papier.get("nachweise")
    zusammenfassung = register.get("zusammenfassung")
    ergebnis: dict[str, Any] = {
        "ausgefuehrt": True,
        "datenlauf": lauf,
        "vollstaendig": schatten.vollstaendig,
        "schatten_kandidaten": schatten.gesamt,
        "schatten_offen": schatten.rest,
        "schatten_trades": schatten.trades,
        "paper_nachweise": len(nachweise) if isinstance(nachweise, list) else 0,
        "familien": (
            int(zusammenfassung.get("familien") or 0)
            if isinstance(zusammenfassung, dict) else 0
        ),
        "dauer_sekunden": round(time.monotonic() - beginn, 2),
    }
    if not schatten.vollstaendig:
        ergebnis["grund"] = (
            f"Budget erreicht: {schatten.rest} offene Kandidaten folgen bei "
            "der nächsten Prüfung"
        )
    return ergebnis


def auswerten(db: Facts, cfg: Config) -> dict[str, Any]:
    """Wertet die Evidenz genau einmal je Datenlauf aus.

    ``letzter_lauf_id`` setzt die Pipeline gegen Ende des Datenlaufs. Ist der
    Wert gleich dem zuletzt ausgewerteten Lauf, passiert nichts. Bei einem
    Fehler wird der Marker nicht gesetzt; der Betrieb wiederholt den Job mit
    Backoff. Wird nur ein Teil der Schattenkandidaten geprüft, bleibt der
    Marker ebenfalls stehen und die nächste Prüfung setzt die Auswertung fort.
    """
    global _LAEUFT
    with _SPERRE:
        ziel = _LAEUFT
        if ziel is not None and not ziel.faden.is_alive():
            _LAEUFT = None
        elif ziel is not None:
            if ziel.zeitlimit_erreicht():
                if ziel.fehler is None:
                    ziel.fehler = TimeoutError(
                        f"Evidenz-Auswertung überschritt {MAX_LAUF_SEKUNDEN:g} s"
                    )
                return _fertig(ziel)
            return {
                "ausgefuehrt": False,
                "datenlauf": ziel.lauf,
                "hintergrund": True,
                "grund": "Auswertung läuft im Hintergrund",
            }
    if ziel is not None:
        return _fertig(ziel)

    lauf = str(db.zustand("letzter_lauf_id") or "").strip()
    if not lauf:
        return {
            "ausgefuehrt": False,
            "datenlauf": None,
            "grund": "kein Datenlauf",
        }
    bisher = str(db.zustand(MARKER) or "").strip()
    if lauf == bisher:
        return {
            "ausgefuehrt": False,
            "datenlauf": lauf,
            "grund": "kein neuer Datenlauf",
        }

    ziel = _starten(db, cfg, lauf)
    ziel.faden.join(_wartezeit(cfg))
    if ziel.faden.is_alive():
        return {
            "ausgefuehrt": False,
            "datenlauf": lauf,
            "hintergrund": True,
            "grund": "Auswertung läuft im Hintergrund",
        }
    with _SPERRE:
        _LAEUFT = None
    return _fertig(ziel)
