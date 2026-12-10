"""Automatische Evidenz-Auswertung nach einem Datenlauf.

Der Betriebsjob ``evidenz`` ruft diese Funktion. Sie wertet das Schattenbuch
vorwärts aus, prüft die registrierten Paper-Nachweise und liest das
Familienregister. Geschrieben werden nur ``schatten_kandidaten``,
``schatten_trades`` und ``paper_nachweis`` sowie zwei Zustandsschlüssel; das
Familienregister liest nur. Keine Order, kein Stop, keine Menge, keine Auswahl
und keine Risikogrenze wird geändert.
"""

from __future__ import annotations

from typing import Any

from .config import Config
from .familie import bericht as familie_bericht
from .kern.db import Facts, jetzt
from .paper_nachweis import bericht as paper_bericht
from .schattenbuch import bewerte_alle

MARKER = "evidenz_letzte_lauf_id"
LETZTE = "evidenz_letzte_auswertung"


def auswerten(db: Facts, cfg: Config) -> dict[str, Any]:
    """Wertet die Evidenz genau einmal je Datenlauf aus.

    ``letzter_lauf_id`` setzt die Pipeline gegen Ende des Datenlaufs. Ist der
    Wert gleich dem zuletzt ausgewerteten Lauf, passiert nichts. Bei einem
    Fehler wird der Marker nicht gesetzt; der Betrieb wiederholt den Job mit
    Backoff.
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

    fehler: list[str] = []
    kandidaten: list[dict[str, Any]] = []
    papier: dict[str, Any] = {}
    register: dict[str, Any] = {}

    try:
        kandidaten = bewerte_alle(db, cfg)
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

    with db.conn() as c:
        db.zustand_setzen(MARKER, lauf, c=c)
        db.zustand_setzen(LETZTE, jetzt(), c=c)
    nachweise = papier.get("nachweise")
    zusammenfassung = register.get("zusammenfassung")
    return {
        "ausgefuehrt": True,
        "datenlauf": lauf,
        "schatten_kandidaten": len(kandidaten),
        "schatten_trades": sum(
            int(k.get("trades") or 0) for k in kandidaten if isinstance(k, dict)
        ),
        "paper_nachweise": len(nachweise) if isinstance(nachweise, list) else 0,
        "familien": (
            int(zusammenfassung.get("familien") or 0)
            if isinstance(zusammenfassung, dict) else 0
        ),
    }
