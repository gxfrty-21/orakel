"""Zeitplan für den Dauerbetriebstakt aus ``takt.toml``.

Die Datei liegt neben ``config.toml``. Fehlt sie, bleibt das bisherige Verhalten:
Der Takt startet nur mit ``--takt`` oder ``ORAKEL_TAKT=1``. Enthält sie
``[takt] aktiv_ab``, läuft der Takt erst ab diesem Zeitpunkt; davor schläft der
Hintergrund-Loop und führt keine Jobs aus. Ein Lesefehler oder eine ungültige
Zeitangabe sperrt den Takt (fail closed).
"""
from __future__ import annotations

import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

TAKTPLAN_DATEI = "takt.toml"
STANDARD_ZEITZONE = "Europe/Zurich"


def _plan_pfad(cfg_oder_pfad: Any) -> Path:
    pfad = getattr(cfg_oder_pfad, "pfad", cfg_oder_pfad)
    return Path(pfad).with_name(TAKTPLAN_DATEI)


def lade_taktplan(cfg_oder_pfad: Any) -> dict[str, Any]:
    """Liest ``takt.toml`` und liefert den Plan; Fehler bleiben sichtbar."""
    basis: dict[str, Any] = {
        "vorhanden": False, "aktiv_ab": None, "zeitzone": None, "fehler": None,
    }
    pfad = _plan_pfad(cfg_oder_pfad)
    if not pfad.is_file():
        return basis
    try:
        with pfad.open("rb") as datei:
            roh = tomllib.load(datei)
    except (OSError, tomllib.TOMLDecodeError):
        return {**basis, "vorhanden": True,
                "fehler": "takt.toml ist nicht lesbar oder ungültig"}
    abschnitt = roh.get("takt")
    if not isinstance(abschnitt, dict):
        return {**basis, "vorhanden": True, "fehler": "Abschnitt [takt] fehlt"}
    zone_name = abschnitt.get("zeitzone", STANDARD_ZEITZONE)
    if not isinstance(zone_name, str) or not zone_name.strip():
        return {**basis, "vorhanden": True,
                "fehler": "zeitzone in takt.toml ist ungültig"}
    zone_name = zone_name.strip()
    try:
        zone = ZoneInfo(zone_name)
    except (ZoneInfoNotFoundError, ValueError):
        return {**basis, "vorhanden": True,
                "fehler": "zeitzone in takt.toml ist unbekannt"}
    text = abschnitt.get("aktiv_ab")
    if not isinstance(text, str) or not text.strip():
        return {**basis, "vorhanden": True,
                "fehler": "aktiv_ab in takt.toml fehlt"}
    try:
        zeit = datetime.fromisoformat(text.strip())
    except ValueError:
        return {**basis, "vorhanden": True,
                "fehler": "aktiv_ab in takt.toml ist keine gültige ISO-Zeit"}
    if zeit.tzinfo is None:
        zeit = zeit.replace(tzinfo=zone)
    return {**basis, "vorhanden": True, "aktiv_ab": zeit.isoformat(),
            "zeitzone": zone_name}


def takt_erlaubt(cfg_oder_pfad: Any,
                 jetzt: datetime | None = None, *,
                 datei_erforderlich: bool = False) -> tuple[bool, dict[str, Any]]:
    """Prüft, ob der Takt jetzt laufen darf.

    Gibt ``(erlaubt, plan)`` zurück. ``plan["zustand"]`` ist ``keine`` (keine
    takt.toml, bisheriges Verhalten), ``geplant`` (vor ``aktiv_ab``), ``aktiv``
    (ab ``aktiv_ab``) oder ``fehler`` (ungültige oder fehlende Datei, Takt
    bleibt aus). Mit ``datei_erforderlich=True`` sperrt auch eine fehlende
    takt.toml (fail closed für einen bereits geplanten Takt).
    """
    plan = lade_taktplan(cfg_oder_pfad)
    if plan["fehler"]:
        return False, {**plan, "zustand": "fehler"}
    if not plan["vorhanden"]:
        if datei_erforderlich:
            return False, {**plan, "zustand": "fehler",
                           "fehler": "takt.toml fehlt"}
        return True, {**plan, "zustand": "keine"}
    aktiv_ab = datetime.fromisoformat(plan["aktiv_ab"])
    jetzt_dt = jetzt or datetime.now(timezone.utc)
    if jetzt_dt.tzinfo is None:
        jetzt_dt = jetzt_dt.replace(tzinfo=timezone.utc)
    if jetzt_dt < aktiv_ab:
        return False, {**plan, "zustand": "geplant"}
    return True, {**plan, "zustand": "aktiv"}
