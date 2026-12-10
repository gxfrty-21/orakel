from __future__ import annotations

import asyncio
import logging
import re

import pytest
from fastapi.testclient import TestClient

from orakel import web
from orakel.kern.db import Facts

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

    assert antwort.status_code == 400
    assert antwort.json()["code"] == "eingabe"
    assert "input" not in antwort.text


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


def test_csp_request_id_und_static_bleiben_ladbar(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    for pfad, auth, status in (
        ("/", AUTH, 200),
        ("/api/health", None, 200),
        ("/api/report", None, 401),
    ):
        antwort = client.get(pfad, auth=auth)
        assert antwort.status_code == status, pfad
        csp = antwort.headers["content-security-policy"]
        assert "default-src 'self'" in csp
        assert "script-src 'self'" in csp
        assert "unsafe-eval" not in csp
        assert "frame-ancestors 'none'" in csp
        assert "https://fonts.googleapis.com" in csp
        assert "https://fonts.gstatic.com" in csp
        kennung = antwort.headers["x-request-id"]
        assert len(kennung) == 32
        int(kennung, 16)

    for pfad in ("/static/style.css", "/static/js/main.js",
                 "/static/ship-gross.js"):
        assert client.get(pfad, auth=AUTH).status_code == 200, pfad

    kennungen = {
        client.get("/api/health").headers["x-request-id"] for _ in range(3)
    }
    assert len(kennungen) == 3


def test_index_hat_keine_inline_skripte():
    text = (web.STATIC / "index.html").read_text(encoding="utf-8")

    for inhalt in re.findall(r"<script\b[^>]*>(.*?)</script>", text, re.S):
        assert inhalt.strip() == ""


def test_sicherheitskoepfe_auch_auf_fehler(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    for antwort in (
        client.get("/api/report"),
        client.get("/api/vault/suche", params={"limit": "0"}, auth=AUTH),
        client.get("/api/nexus/mission/gibtsnicht", auth=AUTH),
    ):
        assert antwort.headers["x-content-type-options"] == "nosniff"
        assert antwort.headers["x-frame-options"] == "DENY"
        assert antwort.headers["referrer-policy"] == "no-referrer"
        assert antwort.headers["content-security-policy"]
        assert antwort.headers["x-request-id"]
        assert antwort.headers["cache-control"] == "no-store"


def test_interner_fehler_bleibt_anonym_und_traegt_request_id(
    cfg, monkeypatch, caplog
):
    client = _client(cfg, monkeypatch)

    def kaputt(*_args, **_kwargs):
        raise RuntimeError("C:\\geheim\\orakel.db SELECT * FROM konten")

    monkeypatch.setattr(web, "_bericht", kaputt)
    with caplog.at_level(logging.ERROR):
        antwort = client.get("/api/report", auth=AUTH)

    assert antwort.status_code == 500
    daten = antwort.json()
    assert daten["ok"] is False
    assert daten["fehler"] == "Interner Fehler"
    assert daten["code"] == "interner_fehler"
    assert daten["request_id"] == antwort.headers["x-request-id"]
    assert "geheim" not in antwort.text
    assert "SELECT" not in antwort.text
    assert antwort.headers["x-request-id"] == daten["request_id"]
    assert antwort.headers["content-security-policy"]
    assert "geheim" in caplog.text


def test_not_found_gibt_die_kennung_nicht_zurueck(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    antwort = client.get("/api/nexus/mission/gibtsnicht", auth=AUTH)

    assert antwort.status_code == 404
    assert antwort.json()["code"] == "nexus_mission_not_found"
    assert "gibtsnicht" not in antwort.text


def test_health_bleibt_offen_und_liefert_ok_commit_und_betrieb(cfg, monkeypatch):
    client = _client(cfg, monkeypatch)

    daten = client.get("/api/health").json()

    assert daten["ok"] is True
    assert "commit" in daten
    assert "status" in daten["betrieb"]


def test_sekretariat_chat_nutzt_die_vorhandene_antwort(cfg, monkeypatch):
    with _client(cfg, monkeypatch) as client:
        antwort = client.post("/api/sekretariat/chat",
                              json={"sekretaer": "S1", "text": "Wie ist der Status?"},
                              auth=AUTH)

    assert antwort.status_code == 200, antwort.text
    daten = antwort.json()
    assert daten["ok"] is True
    assert daten["antwort"].startswith("Mira:")
    assert daten["verlauf"][-1]["frage"] == "Wie ist der Status?"
    assert daten["verlauf"][-1]["sekretaer"] == "S1"


@pytest.mark.parametrize("methode,pfad,params", [
    ("GET", "/api/company/tasks", {"limit": "0"}),
    ("GET", "/api/company/messages", {"limit": "501"}),
    ("GET", "/api/company/agents/A1/memories", {"limit": "0"}),
    ("GET", "/api/sitzung/protokolle", {"sortierung": "quatsch"}),
    ("GET", "/api/sitzung/protokolle", {"von": "2026-1-1"}),
    ("GET", "/api/vault/suche", {"entscheid": "quatsch"}),
    ("GET", "/api/vault/suche", {"suche": "x" * 201}),
    ("GET", "/api/nexus/claims", {"limit": "0"}),
    ("GET", "/api/nexus/missionen", {"limit": "101"}),
    ("GET", "/api/nexus/graph", {"zeitraum": "quatsch"}),
    ("GET", "/api/nexus/raum", {"zeitraum": "quatsch"}),
    ("GET", "/api/globe", {"zeitraum": "quatsch"}),
    ("POST", "/api/lauf", {"modus": "quatsch"}),
    ("GET", "/api/lauf/0", {}),
    ("GET", "/api/spider/crawler", {"lauf": "0"}),
    ("GET", "/api/spider/crawler/text", {"seite": "0"}),
    ("GET", "/api/nexus/mission/" + "x" * 65, {}),
    ("POST", "/api/nexus/mission/x/lauf", {"max_tasks": "0"}),
])
def test_ungueltige_query_parameter_werden_400(
    cfg, monkeypatch, methode, pfad, params
):
    client = _client(cfg, monkeypatch)

    antwort = client.request(methode, pfad, params=params, auth=AUTH)

    assert antwort.status_code == 400, (pfad, antwort.text)
    assert antwort.json()["ok"] is False
    assert "input" not in antwort.text
    assert "Traceback" not in antwort.text
    assert antwort.headers["x-request-id"]


@pytest.mark.parametrize("pfad,payload", [
    ("/api/company/agents/A1/memories", {"key": "x"}),
    ("/api/company/agents/A1/memories", {"key": 5, "value": 1}),
    ("/api/company/messages", {"from_agent": "A1", "to_agent": "A2",
                                "subject": "x", "body": ["x"]}),
    ("/api/company/messages", {"from_agent": "A1", "to_agent": "A2",
                                "subject": "x", "body": "y",
                                "kind": "quatsch"}),
    ("/api/company/messages/1/ack", {"agent_id": 5}),
    ("/api/sekretariat/chat", {"sekretaer": "mira", "text": 5}),
    ("/api/sitzung/stimme", {"index": "0", "entscheid": "annehmen"}),
    ("/api/sitzung/stimme", {"index": 0, "entscheid": "quatsch"}),
    ("/api/sitzung/ueberstimmen", {"index": 0, "entscheid": "annehmen",
                                      "begruendung": 5}),
    ("/api/nexus/mission", {"titel": "Test", "auftrag": "x" * 4001,
                             "prioritaet": "mittel"}),
    ("/api/nexus/mission", {"titel": "Test", "auftrag": "Ein langer Auftrag",
                             "prioritaet": "quatsch"}),
    ("/api/nexus/prognose", {"aussage": "EURUSD steigt",
                              "erwartung": "steigt", "symbol": "EURUSD",
                              "konfidenz": 2}),
    ("/api/nexus/prognose", {"aussage": "EURUSD steigt",
                              "erwartung": "quatsch", "symbol": "EURUSD"}),
    ("/api/intel/auftrag", {"kennung": "AU-1", "status": "quatsch"}),
    ("/api/intel/auftrag", {"kennung": 5, "status": "offen"}),
])
def test_ungueltige_json_koerper_werden_400(cfg, monkeypatch, pfad, payload):
    client = _client(cfg, monkeypatch)

    antwort = client.post(pfad, json=payload, auth=AUTH)

    assert antwort.status_code == 400, (pfad, antwort.text)
    assert antwort.json()["ok"] is False
    assert antwort.json()["fehler"]
    assert "Traceback" not in antwort.text


def test_intel_fehler_bleibt_neutral_und_im_serverlog(cfg, monkeypatch, caplog):
    class ErfolgreicherSpider:
        def __init__(self, *_args, **_kwargs):
            pass

        def lauf(self):
            return {"neue_ids": [], "artikel": 0}

    class KaputtesIntel:
        def __init__(self, *_args, **_kwargs):
            pass

        def verarbeite(self, _ids):
            raise RuntimeError("C:\\geheim\\orakel.db SELECT * FROM konten")

        def lernschleife(self):
            return {}

    monkeypatch.setattr(web, "Spider", ErfolgreicherSpider)
    monkeypatch.setattr(web, "IntelNetz", KaputtesIntel)
    client = _client(cfg, monkeypatch)

    with caplog.at_level(logging.ERROR, logger="orakel.web"):
        antwort = client.post("/api/spider", auth=AUTH)
        bericht = client.get("/api/report", auth=AUTH)

    assert antwort.status_code == 200, antwort.text
    assert antwort.json()["intel_fehler"] == (
        "Intelligence konnte nicht aktualisiert werden"
    )
    for text in (antwort.text, bericht.text):
        assert "geheim" not in text
        assert "SELECT" not in text
        assert "Traceback" not in text
    assert "geheim" in caplog.text


def test_alte_mission_fehler_werden_neutral_ausgeliefert(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("sekretariat_sitzung", {
        "status": "offen", "themen": [],
        "entscheide": [{"index": 0, "thema": "Test",
                         "mission_fehler": "RuntimeError: C:\\geheim\\orakel.db SELECT"}],
    })
    client = _client(cfg, monkeypatch)

    antwort = client.get("/api/sitzung", auth=AUTH)

    assert antwort.status_code == 200, antwort.text
    assert antwort.json()["entscheide"][0]["mission_fehler"] == (
        "Mission konnte nicht angelegt werden"
    )
    assert "geheim" not in antwort.text
    assert "SELECT" not in antwort.text
