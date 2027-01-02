from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient

from orakel import transport, web

INVENTAR = Path(__file__).resolve().parents[1] / "docs" / "WEB-ROUTEN.md"
SCHREIBENDE_METHODEN = {"POST", "PUT", "PATCH", "DELETE"}
LESENDE_METHODEN = {"GET"}
RAHMEN_PFADE = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
ROLLEN = {"Betreiber", "Transport", "Öffentlich"}
AUTH = ("orakel", "geheim")
TOKEN = "transport-vertrag-" + "x" * transport.TOKEN_MINDESTLAENGE
KEY_ID = "windows-1"

_ZEILE = re.compile(
    r"^\|\s*`(?P<methode>GET|POST|PUT|PATCH|DELETE)`\s*"
    r"\|\s*`(?P<pfad>[^`]+)`\s*"
    r"\|\s*(?P<rolle>[^|]+?)\s*\|"
)


class _SpiderStub:
    """Kein Netzwerk, falls ein Negativtest die Middleware nicht passiert."""

    def __init__(self, *_args, **_kwargs):
        pass

    def lauf(self):
        return {"neue_ids": [], "artikel": 0}


class _IntelStub:
    def __init__(self, *_args, **_kwargs):
        pass

    def verarbeite(self, _ids):
        return {}

    def lernschleife(self):
        return {}


def _app(cfg, monkeypatch):
    monkeypatch.setenv("ORAKEL_AUTH_USER", AUTH[0])
    monkeypatch.setenv("ORAKEL_AUTH_PASS", AUTH[1])
    monkeypatch.delenv("ORAKEL_ERLAUBTE_ORIGINS", raising=False)
    monkeypatch.setenv("ORAKEL_TRANSPORT_AKTIV", "1")
    monkeypatch.setenv("ORAKEL_TRANSPORT_TOKEN", TOKEN)
    monkeypatch.setenv("ORAKEL_TRANSPORT_KEY_ID", KEY_ID)
    monkeypatch.setattr(web, "Spider", _SpiderStub)
    monkeypatch.setattr(web, "IntelNetz", _IntelStub)
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    return web.create_app(hintergrund=False)


def _app_routen(app) -> set[tuple[str, str]]:
    gefunden: set[tuple[str, str]] = set()
    for route in app.routes:
        pfad = getattr(route, "path", "")
        methoden = getattr(route, "methods", set()) or set()
        if not pfad or pfad in RAHMEN_PFADE:
            continue
        if pfad == "/static" or pfad.startswith("/static/"):
            continue
        for methode in methoden & (SCHREIBENDE_METHODEN | LESENDE_METHODEN):
            gefunden.add((methode, pfad))
    return gefunden


def _inventar() -> dict[tuple[str, str], str]:
    rollen: dict[tuple[str, str], str] = {}
    for zeile in INVENTAR.read_text(encoding="utf-8").splitlines():
        treffer = _ZEILE.match(zeile)
        if treffer is None:
            continue
        schluessel = (
            treffer.group("methode"),
            treffer.group("pfad").strip(),
        )
        assert schluessel not in rollen, f"Route doppelt im Inventar: {schluessel}"
        rollen[schluessel] = treffer.group("rolle").strip()
    return rollen


def _konkret(pfad: str) -> str:
    return re.sub(r"\{[^}]+\}", "x", pfad)


def _schreibende_routen() -> list[tuple[str, str]]:
    return sorted(
        schluessel
        for schluessel in _inventar()
        if schluessel[0] in SCHREIBENDE_METHODEN
    )


def test_inventar_und_app_routen_stimmen_ueberein(cfg, monkeypatch):
    app = _app(cfg, monkeypatch)
    ist = _app_routen(app)
    inventar = _inventar()

    fehlend = sorted(ist - set(inventar))
    ueberzaehlig = sorted(set(inventar) - ist)
    assert not fehlend, f"Routen fehlen im Inventar: {fehlend}"
    assert not ueberzaehlig, f"Inventar nennt unbekannte Routen: {ueberzaehlig}"

    assert set(inventar.values()) <= ROLLEN

    oeffentlich = {
        schluessel for schluessel, rolle in inventar.items()
        if rolle == "Öffentlich"
    }
    assert oeffentlich == {("GET", "/api/health")}

    transport_routen = {
        schluessel for schluessel, rolle in inventar.items()
        if rolle == "Transport"
    }
    assert transport_routen == {("POST", transport.TRANSPORT_PFAD)}

    for (methode, pfad), rolle in inventar.items():
        if methode in SCHREIBENDE_METHODEN:
            assert rolle in {"Betreiber", "Transport"}, (methode, pfad, rolle)
        else:
            assert rolle in {"Betreiber", "Öffentlich"}, (methode, pfad, rolle)


def test_alle_schreibenden_routen_verlangen_anmeldung(cfg, monkeypatch):
    client = TestClient(_app(cfg, monkeypatch))
    routen = _schreibende_routen()
    assert routen

    for methode, pfad in routen:
        antwort = client.request(methode, _konkret(pfad))
        assert antwort.status_code == 401, (methode, pfad, antwort.text)
        if pfad == transport.TRANSPORT_PFAD:
            assert antwort.json()["ok"] is False
            assert antwort.json()["code"] == "token_ungueltig"
            assert "www-authenticate" not in antwort.headers
        else:
            assert antwort.json() == {
                "ok": False,
                "fehler": "Anmeldung erforderlich",
                "code": "anmeldung_erforderlich",
            }
            assert antwort.headers["www-authenticate"] == (
                'Basic realm="Orakel", charset="UTF-8"'
            )


def test_alle_schreibenden_routen_lehnen_fremde_herkunft_ab(cfg, monkeypatch):
    client = TestClient(_app(cfg, monkeypatch))
    routen = _schreibende_routen()
    assert routen

    for methode, pfad in routen:
        for kopf, wert in (
            ("Origin", "https://boese.example"),
            ("Referer", "https://boese.example/formular"),
        ):
            antwort = client.request(
                methode,
                _konkret(pfad),
                headers={kopf: wert},
                auth=AUTH,
            )
            assert antwort.status_code == 403, (
                methode, pfad, kopf, antwort.text
            )
            assert antwort.json() == {
                "ok": False,
                "fehler": "Ungueltige Herkunft",
                "code": "herkunft_abgelehnt",
            }

    # Die Herkunftsprüfung liegt außen: fremde Herkunft schlägt den fehlenden
    # Login, damit ein CSRF-Versuch nicht als 401 durchgereicht wird.
    ohne_login = client.post(
        "/api/company/messages",
        headers={"Origin": "https://boese.example"},
    )
    assert ohne_login.status_code == 403
    assert ohne_login.json()["code"] == "herkunft_abgelehnt"


def test_health_ist_ohne_login_erreichbar(cfg, monkeypatch):
    with TestClient(_app(cfg, monkeypatch)) as client:
        antwort = client.get("/api/health")
        assert antwort.status_code == 200
        assert antwort.json()["ok"] is True

        fremde_herkunft = client.get(
            "/api/health",
            headers={"Origin": "https://boese.example"},
        )
        assert fremde_herkunft.status_code == 200

        geschuetzt = client.get("/api/report")
        assert geschuetzt.status_code == 401


def test_betrieb_liefert_die_daten_vorwarnung(cfg, monkeypatch):
    from datetime import datetime, timedelta, timezone

    from orakel.kern.data import synthetische_kerzen
    from orakel.kern.db import Facts

    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 4.0
    ende = datetime.now(timezone.utc) - timedelta(hours=2, minutes=30)
    start = ende - timedelta(minutes=15 * 119)
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(
        "TEST", "M15",
        synthetische_kerzen("TEST", kerzen=120, seed=1, start=start.isoformat()),
    )

    with TestClient(_app(cfg, monkeypatch)) as client:
        antwort = client.get("/api/betrieb", auth=AUTH)

    assert antwort.status_code == 200, antwort.text
    daten = antwort.json()
    assert daten["datenfrische"][0]["frisch"] is True
    vorwarnung = daten["daten_vorwarnung"]
    assert vorwarnung["aktiv"] is True
    assert vorwarnung["grenze_stunden"] == 2.0
    assert vorwarnung["reihen"][0]["symbol"] == "TEST"
    assert not [w for w in daten["warnungen"]
                if w["stufe"] in ("warnung", "fehler")]


def test_betrieb_und_health_melden_speicherwarnung(cfg, monkeypatch):
    import orakel.betrieb as betrieb_modul

    cfg._d["betrieb"].update({"min_freier_speicher_mb": 256,
                              "warn_freier_speicher_mb": 320})
    monkeypatch.setattr(
        betrieb_modul, "ressourcen_snapshot",
        lambda _db: {"db_mb": 10.0, "rss_mb": 20.0,
                     "freier_speicher_mb": 300.0,
                     "speicher_gesamt_mb": 500.0, "prozess_pid": 1},
    )

    with TestClient(_app(cfg, monkeypatch)) as client:
        betrieb = client.get("/api/betrieb", auth=AUTH)
        health = client.get("/api/health")

    assert betrieb.status_code == 200, betrieb.text
    daten = betrieb.json()
    assert daten["ok"] is False
    assert daten["ressourcen"]["limits"]["warn_freier_speicher_mb"] == 320
    warnungen = [w for w in daten["warnungen"] if w["job"] == "ressourcen"]
    assert [(w["stufe"], "Daten-Volume" in w["text"]) for w in warnungen] == [
        ("warnung", True)]
    assert health.status_code == 200, health.text
    assert health.json()["betrieb"]["warnungen"] == 1
    assert health.json()["betrieb"]["freier_speicher_mb"] == 300.0
    assert health.json()["betrieb"]["min_freier_speicher_mb"] == 256
    assert health.json()["betrieb"]["warn_freier_speicher_mb"] == 320


def test_health_liefert_job_warnungen_fuer_die_warnleiste(cfg, monkeypatch):
    import orakel.betrieb as betrieb_modul
    from orakel.kern.db import Facts

    db = Facts(cfg.db_pfad)
    db.zustand_setzen(betrieb_modul.STATUS_KEY, {
        "version": 1,
        "jobs": {"sicherung": {
            "letzter_fehler": {
                "zeit": "2026-12-31T12:00:00+00:00",
                "text": "Zu wenig Platz für die Sicherung",
                "art": "Fehler",
            },
            "fehlschluesse": 3,
            "backoff_sekunden": 3600,
            "naechster_versuch": "2026-12-31T13:00:00+00:00",
            "letzter_status": "fehler",
        }},
    })

    with TestClient(_app(cfg, monkeypatch)) as client:
        antwort = client.get("/api/health")

    assert antwort.status_code == 200, antwort.text
    warnungen = antwort.json()["betrieb"]["job_warnungen"]
    assert warnungen == [{
        "job": "sicherung",
        "titel": "Tägliche SQLite-Sicherung",
        "seit": "2026-12-31T12:00:00+00:00",
        "text": "Zu wenig Platz für die Sicherung",
        "fehlschluesse": 3,
    }]


def test_transport_ist_von_basic_auth_getrennt_aber_tokenpflichtig(cfg, monkeypatch):
    client = TestClient(_app(cfg, monkeypatch))

    nur_basic = client.post(transport.TRANSPORT_PFAD, auth=AUTH)
    assert nur_basic.status_code == 401
    assert nur_basic.json()["code"] == "token_ungueltig"

    ohne_key_id = client.post(
        transport.TRANSPORT_PFAD,
        headers={"Authorization": f"Bearer {TOKEN}"},
    )
    assert ohne_key_id.status_code == 400
    assert ohne_key_id.json()["code"] == "key_id_fehlt"

    falscher_key = client.post(
        transport.TRANSPORT_PFAD,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "X-Orakel-Key-Id": "falsch-1",
        },
    )
    assert falscher_key.status_code == 403
    assert falscher_key.json()["code"] == "key_id_ungueltig"

    fremde_herkunft = client.post(
        transport.TRANSPORT_PFAD,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "X-Orakel-Key-Id": KEY_ID,
            "Origin": "https://boese.example",
        },
    )
    assert fremde_herkunft.status_code == 403
    assert fremde_herkunft.json()["code"] == "herkunft_abgelehnt"
