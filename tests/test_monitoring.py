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
