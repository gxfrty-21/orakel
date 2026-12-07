"""Holdout-Protokoll: jede Öffnung wird in SQLite festgehalten.

Die Regeln stehen in ``docs/EVIDENZ-SCHEMA.md``, Abschnitt 6. Dieses Modul
schreibt nur Protokollzeilen; es ändert keine Schwelle, keinen Parameter, keine
Auswahl, keine Order und nicht ``order_freigabe``.

Ablauf im Richter-Lauf: ``pruefe_holdout`` öffnet den Holdout und ruft
``oeffnen`` genau einmal auf. Die Zeile entsteht sofort mit
``validierung_id = NULL`` und vorläufig ``ergebnis = 'fehler'``; ``abschliessen``
trägt das Ergebnis nach, ``verknuepfe`` später die Validierungs-ID. Bricht der
Prozess während der Prüfung ab, bleibt die vorläufige Zeile stehen. Scheitert
das Schreiben, gilt der Holdout als nicht belegt (H3).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

from .kern.db import Facts

ZWECKE = ("pipeline", "bericht")


def parameter_hash(parameter: Mapping[str, Any] | None) -> str:
    """SHA-256 über die kanonisch sortierten Parameter einer Öffnung.

    Sortierte Schlüssel und feste Trenner machen den Hash unabhängig von der
    Reihenfolge im Dict; Zahlen und Texte gehen so ein, wie sie gespeichert
    wurden.
    """
    text = json.dumps(
        dict(parameter or {}), sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class HoldoutProtokoll:
    """Schreibt je Holdout-Öffnung genau eine Zeile in ``holdout_zugriffe``.

    ``fingerabdruecke`` bildet das Symbol auf den Prüfpass der bewerteten
    Kerzen ab. Fehlt ein Symbol, bleibt der Fingerabdruck leer; die Zeile
    entsteht trotzdem, damit keine Öffnung unsichtbar wird.
    """

    def __init__(
        self, db: Facts, lauf: str, zweck: str,
        fingerabdruecke: Mapping[str, Mapping[str, Any]],
    ) -> None:
        if zweck not in ZWECKE:
            raise ValueError(
                f"Unbekannter Zweck {zweck!r}; erlaubt sind {', '.join(ZWECKE)}."
            )
        self.db = db
        self.lauf = str(lauf)
        self.zweck = zweck
        self.fingerabdruecke = fingerabdruecke

    def oeffnen(self, eintrag: dict[str, Any]) -> int:
        """Legt die Zeile beim Öffnen an und liefert ihre ID.

        Vorläufig steht ``ergebnis = 'fehler'`` mit dem Grund «noch nicht
        abgeschlossen»; damit überlebt die Öffnung auch einen Abbruch während
        der Prüfung. ``abschliessen`` trägt das echte Ergebnis nach.
        """
        symbol = str(eintrag.get("symbol") or "")
        pass_ = self.fingerabdruecke.get(symbol) or {}
        fingerabdruck = str(pass_.get("daten_fingerabdruck") or "")
        if not fingerabdruck:
            # H2: ohne Datenbasis ist die Öffnung nicht gebunden; lieber
            # fail-closed als eine unvollständige Zeile, die wie Evidenz aussieht.
            raise ValueError(f"Kein Datenfingerabdruck für {symbol!r} bekannt.")
        return self.db.holdout_zugriff_speichern(
            lauf=self.lauf,
            symbol=symbol,
            strategie=str(eintrag.get("strategie") or ""),
            parameter_hash=parameter_hash(eintrag.get("parameter")),
            daten_fingerabdruck=fingerabdruck,
            zweck=self.zweck,
            ergebnis="fehler",
            grund="noch nicht abgeschlossen",
        )

    def abschliessen(self, zugriff_id: int, ergebnis: str, grund: str) -> bool:
        """Trägt das Ergebnis der Prüfung in die geöffnete Zeile ein."""
        return self.db.holdout_zugriff_abschliessen(
            int(zugriff_id), str(ergebnis), str(grund),
        )

    def verknuepfe(self, zugriff_id: int | None, validierung_id: int) -> bool:
        """Trägt die Validierungs-ID nach; ``False``, wenn keine ID vorliegt."""
        if not zugriff_id:
            return False
        return self.db.holdout_zugriff_verknuepfen(int(zugriff_id), int(validierung_id))
