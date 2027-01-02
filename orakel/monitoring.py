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


def melde_job_fehler(job: str, titel: str, fehler: str, *, zeit: str,
                     seit: str, fehlschluesse: int = 1,
                     wiederholung: bool = False) -> bool:
    """Meldet einen fehlerhaften Betriebsjob als Sentry-Ereignis.

    Das Ereignis enthält Jobname, Titel, Fehlertext, Zeitpunkt des Fehlers und
    den Beginn der Fehlerstrecke. Ohne initialisierten Sentry-Client (keine
    ``SENTRY_DSN``) wird nichts gesendet und ``False`` geliefert.
    """
    if not _initialisiert:
        return False
    text = str(fehler).strip()[:500] or "Unbekannter Fehler"
    nachricht = (
        f"Betriebsjob {job} ({titel}) fehlgeschlagen: {text} "
        f"[Zeit {zeit}; seit {seit}; Versuch {int(fehlschluesse)}]"
    )
    try:
        import sentry_sdk

        with sentry_sdk.new_scope() as scope:
            scope.set_tag("betrieb.job", job)
            scope.set_tag("betrieb.wiederholung", "ja" if wiederholung else "nein")
            scope.set_context("betrieb", {
                "job": job, "titel": titel, "fehler": text,
                "zeit": zeit, "seit": seit,
                "fehlschluesse": int(fehlschluesse),
                "wiederholung": bool(wiederholung),
            })
            scope.fingerprint = ["betrieb-job", job]
            sentry_sdk.capture_message(nachricht[:1000], level="error")
        return True
    except Exception:  # noqa: BLE001 - Meldung darf den Betrieb nie anhalten
        LOGGER.warning("Sentry-Jobmeldung für %s nicht gesendet", job, exc_info=True)
        return False
