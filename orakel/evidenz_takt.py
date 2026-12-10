"""Automatische Evidenz-Auswertung nach einem Datenlauf.

Der Betriebsjob ``evidenz`` ruft diese Funktion. Sie wertet das Schattenbuch
vorwärts aus, prüft die registrierten Paper-Nachweise und liest das
Familienregister. Geschrieben werden nur ``schatten_kandidaten``,
``schatten_trades`` und ``paper_nachweis`` sowie zwei Zustandsschlüssel; das
Familienregister liest nur. Keine Order, kein Stop, keine Menge, keine Auswahl
und keine Risikogrenze wird geändert.

Die Schattenauswertung ist auf ein Zeit- und Mengenbudget begrenzt, damit ein
langer Backtest den Paper-Takt nicht über die Taktrunde hinaus blockiert. Ist
das Budget erschöpft, bleibt der Lauf-Marker stehen; die restlichen Kandidaten
folgen im nächsten Takt.
"""

from __future__ import annotations

import time
from typing import Any

from .config import Config
from .familie import bericht as familie_bericht
from .kern.db import Facts, jetzt
from .paper_nachweis import bericht as paper_bericht
from .schattenbuch import Schattenlauf, bewerte_offene

MARKER = "evidenz_letzte_lauf_id"
LETZTE = "evidenz_letzte_auswertung"
# Standardbudget je Aufruf; [betrieb] kann beide Werte überschreiben.
MAX_SEKUNDEN = 20.0
MAX_KANDIDATEN = 10


def _budget(cfg: Config) -> tuple[float, int]:
    """Liest das Zeit- und Mengenbudget des Evidenzlaufs aus der Konfiguration."""
    b = cfg.abschnitt("betrieb")
    try:
        sekunden = max(0.0, float(b.get("evidenz_max_sekunden", MAX_SEKUNDEN)))
    except (TypeError, ValueError):
        sekunden = MAX_SEKUNDEN
    try:
        anzahl = max(1, int(b.get("evidenz_max_kandidaten", MAX_KANDIDATEN)))
    except (TypeError, ValueError):
        anzahl = MAX_KANDIDATEN
    return sekunden, anzahl


def auswerten(db: Facts, cfg: Config) -> dict[str, Any]:
    """Wertet die Evidenz genau einmal je Datenlauf aus.

    ``letzter_lauf_id`` setzt die Pipeline gegen Ende des Datenlaufs. Ist der
    Wert gleich dem zuletzt ausgewerteten Lauf, passiert nichts. Bei einem
    Fehler wird der Marker nicht gesetzt; der Betrieb wiederholt den Job mit
    Backoff. Wird nur ein Teil der Schattenkandidaten geprüft, bleibt der
    Marker ebenfalls stehen und der nächste Takt setzt die Auswertung fort.
    """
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

    beginn = time.monotonic()
    fehler: list[str] = []
    schatten = Schattenlauf(zeilen=[], gesamt=0, rest=0, abgebrochen=False)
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
    dauer = round(time.monotonic() - beginn, 2)
    ergebnis: dict[str, Any] = {
        "ausgefuehrt": True,
        "datenlauf": lauf,
        "vollstaendig": schatten.vollstaendig,
        "schatten_kandidaten": schatten.gesamt,
        "schatten_offen": schatten.rest,
        "schatten_trades": sum(
            int(k.get("trades") or 0) for k in schatten.zeilen
            if isinstance(k, dict)
        ),
        "paper_nachweise": len(nachweise) if isinstance(nachweise, list) else 0,
        "familien": (
            int(zusammenfassung.get("familien") or 0)
            if isinstance(zusammenfassung, dict) else 0
        ),
        "dauer_sekunden": dauer,
    }
    if not schatten.vollstaendig:
        ergebnis["grund"] = (
            f"Budget nach {dauer:g} s: {schatten.rest} offene Kandidaten "
            "folgen im nächsten Takt"
        )
    return ergebnis
