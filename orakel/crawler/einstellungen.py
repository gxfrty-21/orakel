"""Abschnitt ``[crawler]`` aus ``config.toml`` lesen und prüfen (FR-1)."""
from __future__ import annotations

import math
import os
from dataclasses import asdict, dataclass, replace
from typing import Any

from .routing import Regeln, regeln_aus_dict
from .url import host_von, normalisiere

KONTAKT_VARIABLE = "ORAKEL_CRAWLER_KONTAKT"
MAX_LAEUFE_STANDARD = 3


@dataclass(frozen=True, slots=True)
class Einstellungen:
    start_urls: tuple[str, ...]
    host_whitelist: tuple[str, ...]
    max_seiten: int = 50
    max_tiefe: int = 1
    max_laeufe: int = MAX_LAEUFE_STANDARD
    zeitlimit_minuten: float = 20.0
    min_abstand_sekunden: float = 1.0
    timeout_sekunden: float = 10.0
    max_bytes: int = 2_000_000
    max_text_zeichen: int = 100_000
    max_versuche: int = 3
    backoff_sekunden: float = 2.0
    max_pause_sekunden: float = 300.0
    user_agent: str = "OrakelCrawler/0.1"
    regeln: Regeln = Regeln()

    def host_erlaubt(self, host: str) -> bool:
        return host_von(f"http://{host}/") in self.host_whitelist if host else False

    def als_dict(self) -> dict[str, Any]:
        return asdict(self)

    def mit(self, **felder: Any) -> Einstellungen:
        return pruefen(replace(self, **felder))


def _zahl(werte: dict[str, Any], name: str, standard: float, *, minimum: float,
          ganzzahl: bool = False) -> float:
    wert = werte.get(name, standard)
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise ValueError(f"config.toml: [crawler] {name} muss eine Zahl sein, ist aber {wert!r}")
    if ganzzahl and int(wert) != wert:
        raise ValueError(f"config.toml: [crawler] {name} muss eine Ganzzahl sein")
    if not math.isfinite(float(wert)) or float(wert) < minimum:
        raise ValueError(f"config.toml: [crawler] {name} muss >= {minimum} sein, ist aber {wert}")
    return float(wert)


def _textliste(werte: dict[str, Any], name: str) -> tuple[str, ...]:
    liste = werte.get(name, [])
    if not isinstance(liste, list) or not all(isinstance(x, str) and x.strip() for x in liste):
        raise ValueError(f"config.toml: [crawler] {name} muss eine Liste nicht-leerer Texte sein")
    return tuple(x.strip() for x in liste)


def _max_laeufe(werte: dict[str, Any]) -> int:
    return int(_zahl(werte, "max_laeufe", MAX_LAEUFE_STANDARD, minimum=1, ganzzahl=True))


def max_laeufe_aus_config(abschnitt: dict[str, Any] | None) -> int:
    """Nur die Aufbewahrungsgrenze lesen, etwa beim Fortsetzen mit aktueller Konfiguration."""
    return _max_laeufe(dict(abschnitt or {}))


def pruefen(e: Einstellungen) -> Einstellungen:
    """Start-URLs müssen gültig sein und auf der Whitelist liegen."""
    if e.max_seiten < 1 or e.max_tiefe < 0:
        raise ValueError("crawler: max_seiten muss >= 1 und max_tiefe >= 0 sein")
    if e.max_laeufe < 1:
        raise ValueError("crawler: max_laeufe muss >= 1 sein")
    if not e.start_urls:
        raise ValueError("config.toml: [crawler] start_urls ist leer")
    if not e.host_whitelist:
        raise ValueError("config.toml: [crawler] host_whitelist ist leer")
    for url in e.start_urls:
        if normalisiere(url) is None:
            raise ValueError(f"config.toml: [crawler] Start-URL ist ungültig: {url!r}")
        if not e.host_erlaubt(host_von(url)):
            raise ValueError(f"config.toml: [crawler] Start-URL liegt nicht auf der "
                             f"host_whitelist: {url!r}")
    return e


def aus_config(abschnitt: dict[str, Any] | None) -> Einstellungen:
    werte = dict(abschnitt or {})
    agent = str(werte.get("user_agent") or Einstellungen.user_agent).strip()
    kontakt = os.environ.get(KONTAKT_VARIABLE, "").strip()
    if kontakt:
        agent = f"{agent} (+{kontakt})"
    whitelist = tuple(host_von(f"http://{h}/") for h in _textliste(werte, "host_whitelist"))
    return pruefen(Einstellungen(
        start_urls=_textliste(werte, "start_urls"),
        host_whitelist=tuple(h for h in whitelist if h),
        max_seiten=int(_zahl(werte, "max_seiten", 50, minimum=1, ganzzahl=True)),
        max_tiefe=int(_zahl(werte, "max_tiefe", 1, minimum=0, ganzzahl=True)),
        max_laeufe=_max_laeufe(werte),
        zeitlimit_minuten=_zahl(werte, "zeitlimit_minuten", 20.0, minimum=0.01),
        min_abstand_sekunden=_zahl(werte, "min_abstand_sekunden", 1.0, minimum=0.0),
        timeout_sekunden=_zahl(werte, "timeout_sekunden", 10.0, minimum=0.1),
        max_bytes=int(_zahl(werte, "max_bytes", 2_000_000, minimum=1, ganzzahl=True)),
        max_text_zeichen=int(_zahl(werte, "max_text_zeichen", 100_000, minimum=1,
                                   ganzzahl=True)),
        max_versuche=int(_zahl(werte, "max_versuche", 3, minimum=1, ganzzahl=True)),
        backoff_sekunden=_zahl(werte, "backoff_sekunden", 2.0, minimum=0.0),
        max_pause_sekunden=_zahl(werte, "max_pause_sekunden", 300.0, minimum=0.0),
        user_agent=agent,
        regeln=regeln_aus_dict(werte.get("routing")),
    ))
