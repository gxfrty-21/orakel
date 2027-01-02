"""Tests für die Sentry-Initialisierung in ``orakel/monitoring.py``."""
from __future__ import annotations

import logging

import pytest
import sentry_sdk

from orakel import monitoring


@pytest.fixture(autouse=True)
def _sentry_umgebung(monkeypatch):
    for name in ("SENTRY_DSN", "SENTRY_ENVIRONMENT", "SENTRY_RELEASE",
                 "RAILWAY_GIT_COMMIT_SHA", "SENTRY_TRACES_SAMPLE_RATE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(monitoring, "_initialisiert", False)


def _fange_init(monkeypatch) -> list[dict]:
    aufrufe: list[dict] = []
    monkeypatch.setattr(sentry_sdk, "init", lambda **kwargs: aufrufe.append(kwargs))
    return aufrufe


def test_ohne_dsn_startet_sentry_nicht(monkeypatch):
    aufrufe = _fange_init(monkeypatch)

    assert monitoring.initialisiere_sentry() is False
    assert aufrufe == []


def test_initialisierung_nutzt_umgebung_release_und_rate(monkeypatch):
    monkeypatch.setenv("SENTRY_DSN", "test-dsn")
    monkeypatch.setenv("SENTRY_ENVIRONMENT", "production")
    monkeypatch.setenv("RAILWAY_GIT_COMMIT_SHA", "abc123")
    aufrufe = _fange_init(monkeypatch)

    assert monitoring.initialisiere_sentry() is True
    assert monitoring.initialisiere_sentry() is True
    assert len(aufrufe) == 1
    kwargs = aufrufe[0]
    assert kwargs["dsn"] == "test-dsn"
    assert kwargs["environment"] == "production"
    assert kwargs["release"] == "abc123"
    assert kwargs["traces_sample_rate"] == 0.1
    assert kwargs["profile_session_sample_rate"] == 0.1
    assert kwargs["profile_lifecycle"] == "trace"
    assert kwargs["data_collection"] == {"user_info": False}
    integration = kwargs["integrations"][0]
    assert integration._logs_handler.level == logging.WARNING
    assert integration._event_handler.level == logging.ERROR


def test_sentry_release_hat_vorrang_vor_railway(monkeypatch):
    monkeypatch.setenv("SENTRY_DSN", "test-dsn")
    monkeypatch.setenv("SENTRY_RELEASE", "v1.2.3")
    monkeypatch.setenv("RAILWAY_GIT_COMMIT_SHA", "abc123")
    aufrufe = _fange_init(monkeypatch)

    assert monitoring.initialisiere_sentry() is True

    assert aufrufe[0]["release"] == "v1.2.3"
    assert aufrufe[0]["environment"] == "development"
    assert aufrufe[0]["traces_sample_rate"] == 1.0


@pytest.mark.parametrize("umgebung, erwartet", [
    ("development", 1.0),
    ("production", 0.1),
    ("prod", 0.1),
    ("Produktion", 0.1),
])
def test_standardrate_je_umgebung(umgebung, erwartet):
    assert monitoring._sample_rate(umgebung) == erwartet


def test_job_fehler_meldung_ohne_dsn_sendet_nichts(monkeypatch):
    aufrufe: list[tuple] = []
    monkeypatch.setattr(sentry_sdk, "capture_message",
                        lambda *a, **k: aufrufe.append((a, k)))

    gesendet = monitoring.melde_job_fehler(
        "sicherung", "Tägliche SQLite-Sicherung", "Zu wenig Platz",
        zeit="2026-12-31T12:00:00+00:00", seit="2026-12-31T12:00:00+00:00")

    assert gesendet is False
    assert aufrufe == []


def test_job_fehler_meldung_enthaelt_jobname_fehlertext_und_zeit(monkeypatch):
    monkeypatch.setattr(monitoring, "_initialisiert", True)
    aufrufe: list[tuple[str, dict]] = []
    monkeypatch.setattr(sentry_sdk, "capture_message",
                        lambda nachricht, **kwargs: aufrufe.append((nachricht, kwargs)))

    gesendet = monitoring.melde_job_fehler(
        "sicherung", "Tägliche SQLite-Sicherung",
        "Zu wenig Platz: 10.0 MB frei",
        zeit="2026-12-31T12:00:00+00:00", seit="2026-12-30T12:00:00+00:00",
        fehlschluesse=3, wiederholung=True)

    assert gesendet is True
    assert len(aufrufe) == 1
    nachricht, kwargs = aufrufe[0]
    assert "sicherung" in nachricht
    assert "Tägliche SQLite-Sicherung" in nachricht
    assert "Zu wenig Platz: 10.0 MB frei" in nachricht
    assert "Zeit 2026-12-31T12:00:00+00:00" in nachricht
    assert "seit 2026-12-30T12:00:00+00:00" in nachricht
    assert "Versuch 3" in nachricht
    assert kwargs["level"] == "error"


def test_job_fehler_meldung_setzt_tags_kontext_und_fingerprint(monkeypatch):
    monkeypatch.setattr(monitoring, "_initialisiert", True)
    gespeichert: dict = {}

    class FakeScope:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def set_tag(self, name, wert):
            gespeichert.setdefault("tags", {})[name] = wert

        def set_context(self, name, wert):
            gespeichert.setdefault("contexts", {})[name] = wert

    monkeypatch.setattr(sentry_sdk, "new_scope", lambda: FakeScope())
    monkeypatch.setattr(sentry_sdk, "capture_message", lambda *a, **k: None)

    def fingerprint_setzen(self, wert):
        gespeichert["fingerprint"] = wert

    FakeScope.fingerprint = property(None, fingerprint_setzen)

    assert monitoring.melde_job_fehler(
        "sicherung", "Tägliche SQLite-Sicherung", "Zu wenig Platz",
        zeit="2026-12-31T12:00:00+00:00", seit="2026-12-30T12:00:00+00:00",
        fehlschluesse=2, wiederholung=True) is True

    assert gespeichert["tags"] == {
        "betrieb.job": "sicherung", "betrieb.wiederholung": "ja"}
    assert gespeichert["contexts"]["betrieb"] == {
        "job": "sicherung",
        "titel": "Tägliche SQLite-Sicherung",
        "fehler": "Zu wenig Platz",
        "zeit": "2026-12-31T12:00:00+00:00",
        "seit": "2026-12-30T12:00:00+00:00",
        "fehlschluesse": 2,
        "wiederholung": True,
    }
    assert gespeichert["fingerprint"] == ["betrieb-job", "sicherung"]


def test_job_fehler_meldung_faengt_sentry_fehler_ab(monkeypatch, caplog):
    monkeypatch.setattr(monitoring, "_initialisiert", True)

    def kaputt(*_a, **_k):
        raise RuntimeError("Sentry nicht erreichbar")

    monkeypatch.setattr(sentry_sdk, "capture_message", kaputt)

    with caplog.at_level(logging.WARNING):
        gesendet = monitoring.melde_job_fehler(
            "sicherung", "Tägliche SQLite-Sicherung", "Fehler",
            zeit="2026-12-31T12:00:00+00:00", seit="2026-12-31T12:00:00+00:00")

    assert gesendet is False
    assert "Sentry-Jobmeldung" in caplog.text


def test_rate_override_und_ungueltige_werte(monkeypatch, caplog):
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "0.5")
    assert monitoring._sample_rate("production") == 0.5

    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "1.5")
    with caplog.at_level(logging.WARNING):
        assert monitoring._sample_rate("development") == 1.0
    assert "SENTRY_TRACES_SAMPLE_RATE" in caplog.text

    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "abc")
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        assert monitoring._sample_rate("production") == 0.1
    assert "SENTRY_TRACES_SAMPLE_RATE" in caplog.text
