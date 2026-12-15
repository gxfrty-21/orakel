"""Sentry-Fehlerüberwachung für Orakel.

Die DSN kommt ausschliesslich aus der Umgebung (``SENTRY_DSN``) und wird nie im
Repository gespeichert. Ohne DSN bleibt die Überwachung vollständig aus.
"""
from __future__ import annotations

import logging
import os

LOGGER = logging.getLogger(__name__)
_initialisiert = False


def _sample_rate(umgebung: str) -> float:
    """Standardrate je Umgebung; lokal 100 %, in Produktion 10 %."""
    produktiv = umgebung.strip().lower() in {"production", "prod", "produktion"}
    standard = 0.1 if produktiv else 1.0
    roh = os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "").strip()
    if not roh:
        return standard
    try:
        rate = float(roh)
    except ValueError:
        LOGGER.warning(
            "SENTRY_TRACES_SAMPLE_RATE ist keine Zahl; Standardwert %s wird verwendet.",
            standard,
        )
        return standard
    if not 0.0 <= rate <= 1.0:
        LOGGER.warning(
            "SENTRY_TRACES_SAMPLE_RATE muss zwischen 0 und 1 liegen; "
            "Standardwert %s wird verwendet.",
            standard,
        )
        return standard
    return rate


def initialisiere_sentry() -> bool:
    """Startet das Sentry-SDK, sofern eine DSN gesetzt und noch nicht gestartet ist."""
    global _initialisiert
    if _initialisiert:
        return True
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn:
        return False
    import sentry_sdk
    from sentry_sdk.integrations.logging import LoggingIntegration

    umgebung = os.environ.get("SENTRY_ENVIRONMENT", "").strip() or "development"
    rate = _sample_rate(umgebung)
    release = (
        os.environ.get("SENTRY_RELEASE", "").strip()
        or os.environ.get("RAILWAY_GIT_COMMIT_SHA", "").strip()
        or None
    )
    sentry_sdk.init(
        dsn=dsn,
        environment=umgebung,
        release=release,
        traces_sample_rate=rate,
        profile_session_sample_rate=rate,
        profile_lifecycle="trace",
        integrations=[LoggingIntegration(level=logging.WARNING, event_level=logging.ERROR)],
        data_collection={"user_info": False},
    )
    _initialisiert = True
    return True
