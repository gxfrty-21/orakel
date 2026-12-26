from __future__ import annotations

import io
import json
import urllib.error
from datetime import datetime, timedelta, timezone

import pytest

from orakel import watchdog
from orakel.watchdog import bewerte, pruefe

JETZT = datetime(2026, 11, 10, 20, 0, 0, tzinfo=timezone.utc)


def _health(alter_sekunden: int | None = 30, status: str = "laeuft",
            ok: bool = True) -> dict:
    letzter = (
        (JETZT - timedelta(seconds=alter_sekunden)).isoformat()
        if alter_sekunden is not None else None
    )
    return {
        "ok": ok,
        "betrieb": {
            "status": status,
            "letzter_takt": letzter,
            "warnungen": 0,
            "hinweise": 0,
        },
        "commit": "abc123",
    }


def _antwort(daten: dict) -> io.BytesIO:
    return io.BytesIO(json.dumps(daten).encode("utf-8"))


def test_frischer_takt_ist_ok():
    ergebnis = bewerte(_health(30), JETZT, 300)

    assert ergebnis["ok"] is True
    assert ergebnis["art"] == "frisch"
    assert ergebnis["reason"] == "frisch"
    assert ergebnis["takt_alter_sekunden"] == 30
    assert ergebnis["versuche"] is None


def test_zu_alter_takt_wird_erkannt():
    ergebnis = bewerte(_health(301), JETZT, 300)

    assert ergebnis["ok"] is False
    assert ergebnis["art"] == "takt_stoerung"
    assert ergebnis["reason"] == "takt_zu_alt"
    assert "301" in ergebnis["detail"]


def test_ausgeschalteter_takt_wird_erkannt():
    ergebnis = bewerte(_health(None, status="aus"), JETZT, 300)

    assert ergebnis["ok"] is False
    assert ergebnis["art"] == "takt_stoerung"
    assert ergebnis["reason"] == "takt_status_aus"


def test_fehlender_takt_wird_erkannt():
    ergebnis = bewerte(_health(None, status="laeuft"), JETZT, 300)

    assert ergebnis["ok"] is False
    assert ergebnis["art"] == "takt_stoerung"
    assert ergebnis["reason"] == "takt_fehlt"


def test_health_ok_false_wird_erkannt():
    ergebnis = bewerte(_health(30, ok=False), JETZT, 300)

    assert ergebnis["ok"] is False
    assert ergebnis["art"] == "takt_stoerung"
    assert ergebnis["reason"] == "health_nicht_ok"


def test_timeout_wird_wiederholt_bis_erfolg(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(watchdog, "_jetzt", lambda: JETZT)
    timeouts: list[float] = []

    def fake_urlopen(anfrage, timeout):
        timeouts.append(timeout)
        if len(timeouts) < 3:
            raise TimeoutError("The read operation timed out")
        return _antwort(_health(30))

    monkeypatch.setattr(watchdog.urllib.request, "urlopen", fake_urlopen)
    pausen: list[float] = []
    monkeypatch.setattr(watchdog, "_pause", pausen.append)

    ergebnis = pruefe("https://example.test/api/health", 300)

    assert ergebnis["ok"] is True
    assert ergebnis["art"] == "frisch"
    assert ergebnis["versuche"] == 3
    assert timeouts == [45.0, 45.0, 45.0]
    assert pausen == [2.0, 4.0]


def test_abruf_fehler_ist_eigene_art(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(watchdog, "_jetzt", lambda: JETZT)
    timeouts: list[float] = []

    def fake_urlopen(anfrage, timeout):
        timeouts.append(timeout)
        raise TimeoutError("The read operation timed out")

    monkeypatch.setattr(watchdog.urllib.request, "urlopen", fake_urlopen)
    pausen: list[float] = []
    monkeypatch.setattr(watchdog, "_pause", pausen.append)

    ergebnis = pruefe("https://example.test/api/health", 300)

    assert ergebnis["ok"] is False
    assert ergebnis["art"] == "abruf_fehler"
    assert ergebnis["reason"] == "abruf_fehlgeschlagen"
    assert ergebnis["versuche"] == 3
    assert "TimeoutError" in ergebnis["detail"]
    assert timeouts == [45.0, 45.0, 45.0]
    assert pausen == [2.0, 4.0]
    assert watchdog.STANDARD_TIMEOUT_SEKUNDEN >= 45.0


def test_http_5xx_wird_wiederholt_und_4xx_nicht(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(watchdog, "_jetzt", lambda: JETZT)
    monkeypatch.setattr(watchdog, "_pause", lambda sekunden: None)
    aufrufe: list[float] = []

    def fake_503(anfrage, timeout):
        aufrufe.append(timeout)
        if len(aufrufe) < 2:
            raise urllib.error.HTTPError(
                "https://example.test/api/health", 503,
                "Service Unavailable", {}, None,
            )
        return _antwort(_health(30))

    monkeypatch.setattr(watchdog.urllib.request, "urlopen", fake_503)
    ergebnis = pruefe("https://example.test/api/health", 300)

    assert ergebnis["ok"] is True
    assert ergebnis["versuche"] == 2
    assert len(aufrufe) == 2

    aufrufe_404: list[float] = []

    def fake_404(anfrage, timeout):
        aufrufe_404.append(timeout)
        raise urllib.error.HTTPError(
            "https://example.test/api/health", 404, "Not Found", {}, None,
        )

    monkeypatch.setattr(watchdog.urllib.request, "urlopen", fake_404)
    ergebnis = pruefe("https://example.test/api/health", 300)

    assert ergebnis["ok"] is False
    assert ergebnis["art"] == "abruf_fehler"
    assert ergebnis["reason"] == "http_404"
    assert ergebnis["versuche"] == 1
    assert len(aufrufe_404) == 1
