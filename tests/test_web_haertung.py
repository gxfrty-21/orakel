from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

from orakel import web

AUTH = ("orakel", "geheim")


def _client(cfg, monkeypatch) -> TestClient:
    monkeypatch.setenv("ORAKEL_AUTH_USER", AUTH[0])
    monkeypatch.setenv("ORAKEL_AUTH_PASS", AUTH[1])
    monkeypatch.delenv("ORAKEL_ERLAUBTE_ORIGINS", raising=False)
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    return TestClient(web.create_app(hintergrund=False))


@pytest.mark.parametrize("pfad", [
    "/api/company/messages",
    "/api/sekretariat/chat",
    "/api/lauf",
])
def test_zu_grosser_koerper_wird_vor_dem_handler_abgewiesen(cfg, monkeypatch, pfad):
    client = _client(cfg, monkeypatch)

    antwort = client.post(pfad, content=b"x" * (web.MAX_JSON_BYTES + 1), auth=AUTH)

    assert antwort.status_code == 413
    assert antwort.json() == {
        "ok": False,
        "fehler": "Anfragekörper ist zu groß",
        "code": "koerper_zu_gross",
    }


class _AnfrageAttrappe:
    """Minimaler Request; der TestClient setzt sonst immer Content-Length."""

    def __init__(self, teile: list[bytes]) -> None:
        self.headers: dict[str, str] = {}
        self._teile = teile

    async def stream(self):
        for teil in self._teile:
            yield teil


def test_angekuendigte_laenge_wird_vor_dem_lesen_geprueft():
    attrappe = _AnfrageAttrappe([])
    attrappe.headers["content-length"] = str(web.MAX_JSON_BYTES + 1)

    with pytest.raises(web.KoerperZuGross):
        asyncio.run(web._json_koerper(attrappe))  # type: ignore[arg-type]


def test_koerper_ohne_laengenangabe_ist_beim_lesen_begrenzt():
    attrappe = _AnfrageAttrappe([b" " * (web.MAX_JSON_BYTES + 1)])

    with pytest.raises(web.KoerperZuGross):
        asyncio.run(web._json_koerper(attrappe))  # type: ignore[arg-type]


def test_negative_laengenangabe_ist_ungueltig():
    attrappe = _AnfrageAttrappe([])
    attrappe.headers["content-length"] = "-1"

    with pytest.raises(web.NutzerFehler):
        web._angekuendigte_laenge(attrappe)  # type: ignore[arg-type]


def test_chunked_koerper_ohne_laenge_stoppt_im_handler(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    def stuecke():
        yield b" " * (web.MAX_JSON_BYTES + 1)

    antwort = client.post("/api/company/messages", content=stuecke(), auth=AUTH)

    assert antwort.status_code == 413
    assert antwort.json()["code"] == "koerper_zu_gross"


def test_json_koerper_liefert_nur_objekte():
    assert asyncio.run(web._json_koerper(  # type: ignore[arg-type]
        _AnfrageAttrappe([b'{"a": 1}'])
    )) == {"a": 1}

    for roh in (b"[]", b"{kaputt", b""):
        with pytest.raises(web.NutzerFehler):
            asyncio.run(web._json_koerper(_AnfrageAttrappe([roh])))  # type: ignore[arg-type]


def test_sicherheitskoepfe_auf_html_und_api(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    for pfad, auth in (("/", AUTH), ("/api/health", None)):
        antwort = client.get(pfad, auth=auth)
        assert antwort.status_code == 200, pfad
        assert antwort.headers["x-content-type-options"] == "nosniff"
        assert antwort.headers["x-frame-options"] == "DENY"
        assert antwort.headers["referrer-policy"] == "no-referrer"


def test_api_antworten_sind_nicht_cachebar(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    assert client.get("/api/health").headers["cache-control"] == "no-store"

    ohne_login = client.get("/api/report")
    assert ohne_login.status_code == 401
    assert ohne_login.headers["cache-control"] == "no-store"

    unbekannt = client.get("/api/lauf/999999", auth=AUTH)
    assert unbekannt.status_code == 404
    assert unbekannt.headers["cache-control"] == "no-store"

    # Die HTML-Hülle behält ihre eigene, kürzere Cache-Regel.
    assert client.get("/", auth=AUTH).headers["cache-control"] == "no-cache"


@pytest.mark.parametrize("pfad", ["/api/vault/suche", "/api/sitzung/protokolle"])
@pytest.mark.parametrize("limit", ["0", "-1", "201"])
def test_limit_ist_serverseitig_begrenzt(cfg, monkeypatch, pfad, limit):
    client = _client(cfg, monkeypatch)

    antwort = client.get(pfad, params={"limit": limit}, auth=AUTH)

    assert antwort.status_code == 422


@pytest.mark.parametrize("pfad", ["/api/vault/suche", "/api/sitzung/protokolle"])
def test_limit_obergrenze_bleibt_nutzbar(cfg, monkeypatch, pfad):
    client = _client(cfg, monkeypatch)

    assert client.get(pfad, params={"limit": 200}, auth=AUTH).status_code == 200


def test_fehlerantwort_traegt_genau_einen_stabilen_code(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    antwort = client.get("/api/company/tasks", params={"state": "unbekannt"},
                         auth=AUTH)

    assert antwort.status_code == 400
    assert antwort.text.count('"code"') == 1
    assert antwort.json()["code"] == "company_filter_invalid"


@pytest.mark.parametrize("pfad,status,code", [
    ("/api/nexus/claims?status=quatsch", 400, "nexus_filter_invalid"),
    ("/api/nexus/mission/gibtsnicht", 404, "nexus_mission_not_found"),
    ("/api/nexus/graph?zeitraum=quatsch", 400, "nexus_zeitraum_invalid"),
    ("/api/lauf/999999", 404, "lauf_not_found"),
    ("/api/spider/crawler?lauf=999", 404, "crawler_lauf_not_found"),
])
def test_app_fehler_tragen_genau_einen_code(cfg, monkeypatch, pfad, status, code):
    client = _client(cfg, monkeypatch)

    antwort = client.get(pfad, auth=AUTH)

    assert antwort.status_code == status
    assert antwort.text.count('"code"') == 1
    assert antwort.json()["code"] == code


def test_kaputter_json_koerper_bleibt_400(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    antwort = client.post("/api/sitzung/stimme", content=b"[]", auth=AUTH)

    assert antwort.status_code == 400
    assert antwort.json()["ok"] is False
