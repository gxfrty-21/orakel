from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import uvicorn

import orakel.__main__ as cli
import orakel.web as web_mod
from orakel import cockpit, scheduler
from orakel.betrieb import betrieb_status
from orakel.config import Config
from orakel.kern.db import Facts
from orakel.taktplan import lade_taktplan, takt_erlaubt

_ZUKUNFT = ('[takt]\naktiv_ab = "2099-01-01T00:00:00+01:00"\n'
            'zeitzone = "Europe/Zurich"\n')
_VERGANGENHEIT = ('[takt]\naktiv_ab = "2020-01-01T00:00:00+01:00"\n'
                  'zeitzone = "Europe/Zurich"\n')


def _plan(cfg: Config, inhalt: str) -> None:
    (cfg.pfad.parent / "takt.toml").write_text(inhalt, encoding="utf-8")


def test_ohne_taktplan_bleibt_bisheriges_verhalten(cfg):
    erlaubt, plan = takt_erlaubt(cfg, datetime(2026, 1, 1, tzinfo=timezone.utc))

    assert erlaubt is True
    assert plan["zustand"] == "keine"
    assert lade_taktplan(cfg)["vorhanden"] is False


def test_taktplan_sperrt_vor_aktiv_ab_und_gibt_danach_frei(cfg):
    _plan(cfg, '[takt]\naktiv_ab = "2027-01-04T08:00:00+01:00"\n'
               'zeitzone = "Europe/Zurich"\n')

    # 06:59:59 UTC ist 07:59:59 Schweizer Zeit.
    erlaubt, plan = takt_erlaubt(cfg, datetime(2027, 1, 4, 6, 59, 59, tzinfo=timezone.utc))
    assert erlaubt is False
    assert plan["zustand"] == "geplant"
    assert plan["aktiv_ab"] == "2027-01-04T08:00:00+01:00"
    assert plan["zeitzone"] == "Europe/Zurich"

    # 07:00 UTC ist 08:00 Schweizer Zeit.
    erlaubt, plan = takt_erlaubt(cfg, datetime(2027, 1, 4, 7, 0, tzinfo=timezone.utc))
    assert erlaubt is True
    assert plan["zustand"] == "aktiv"

    # Auch als explizites +01:00-Zeitobjekt ist 08:00:00 genau erlaubt.
    erlaubt, plan = takt_erlaubt(
        cfg, datetime(2027, 1, 4, 8, 0, tzinfo=timezone(timedelta(hours=1))),
    )
    assert erlaubt is True
    assert plan["zustand"] == "aktiv"


def test_taktplan_naive_zeit_gilt_in_zeitzone(cfg):
    _plan(cfg, '[takt]\naktiv_ab = "2027-01-04T08:00:00"\n'
               'zeitzone = "Europe/Zurich"\n')

    plan = lade_taktplan(cfg)

    assert plan["fehler"] is None
    assert plan["aktiv_ab"] == "2027-01-04T08:00:00+01:00"


def test_ungueltiger_taktplan_sperrt_fail_closed(cfg):
    for inhalt in (
        "kaputt = [",
        '[takt]\nzeitzone = "Europe/Zurich"\n',
        '[takt]\naktiv_ab = "morgen"\n',
        '[takt]\naktiv_ab = "2027-01-04T08:00:00"\nzeitzone = "Mars/Olympus"\n',
    ):
        _plan(cfg, inhalt)
        erlaubt, plan = takt_erlaubt(cfg, datetime(2030, 1, 1, tzinfo=timezone.utc))
        assert erlaubt is False, inhalt
        assert plan["zustand"] == "fehler"
        assert plan["fehler"]


def test_status_zeigt_geplanten_takt_ohne_lauf(cfg):
    _plan(cfg, '[takt]\naktiv_ab = "2027-01-04T08:00:00+01:00"\n'
               'zeitzone = "Europe/Zurich"\n')
    db = Facts(cfg.db_pfad)
    vorher = datetime(2027, 1, 3, 12, 0, tzinfo=timezone.utc)

    daten = betrieb_status(cfg, db, vorher)

    assert daten["takt"]["status"] == "geplant"
    assert daten["takt"]["planung"] == "geplant"
    assert daten["takt"]["geplant_ab"] == "2027-01-04T08:00:00+01:00"
    assert not [w for w in daten["warnungen"]
                if w["job"] == "takt" and w["stufe"] == "warnung"]
    hinweise = [w for w in daten["warnungen"] if w["job"] == "takt"]
    assert [w["stufe"] for w in hinweise] == ["info"]
    assert "2027-01-04T08:00:00+01:00" in hinweise[0]["text"]
    bot = cockpit.cockpit_block(cfg, db, jetzt=vorher)["bot"]
    assert bot["zustand"] == "geplant"
    assert bot["alter_sekunden"] is None
    assert "08:00" in bot["text"]


def test_status_nach_start_ist_nicht_mehr_geplant(cfg):
    _plan(cfg, '[takt]\naktiv_ab = "2027-01-04T08:00:00+01:00"\n'
               'zeitzone = "Europe/Zurich"\n')
    db = Facts(cfg.db_pfad)
    nachher = datetime(2027, 1, 4, 8, 0, tzinfo=timezone.utc)

    daten = betrieb_status(cfg, db, nachher)

    assert daten["takt"]["status"] != "geplant"
    assert daten["takt"]["planung"] == "aktiv"
    assert cockpit.cockpit_block(cfg, db, jetzt=nachher)["bot"]["zustand"] == "nie"


def _taktstummel(monkeypatch, aufrufe: list[str]) -> None:
    class FakeBetrieb:
        def __init__(self, cfg_wert, db_wert):
            del cfg_wert, db_wert

        def verwaisten_takt_raeumen(self):
            return None

        def takt(self, erzwungen=None):
            del erzwungen
            aufrufe.append("takt")
            return {}

    monkeypatch.setattr(scheduler, "Betrieb", FakeBetrieb)
    monkeypatch.setattr(scheduler, "verarbeite_einen",
                        lambda *args, **kwargs: aufrufe.append("queue"))
    monkeypatch.setattr(scheduler, "raeume_auf", lambda *args, **kwargs: None)
    monkeypatch.setattr(scheduler, "verwerfe_haengende",
                        lambda *args, **kwargs: None)


def test_takt_thread_wartet_bis_aktiv_ab(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    _plan(cfg, _ZUKUNFT)
    aufrufe: list[str] = []
    _taktstummel(monkeypatch, aufrufe)
    loop = scheduler.Takt(cfg, db, cfg_pfad=str(cfg.pfad), takt_aktiv=True,
                          plan_poll_sekunden=0.02)
    loop.start()
    try:
        time.sleep(0.15)
        assert aufrufe == []
        # Ab jetzt ist der Zeitplan offen; der Loop nimmt Takt und Warteschlange auf.
        _plan(cfg, _VERGANGENHEIT)
        grenze = time.monotonic() + 3
        while time.monotonic() < grenze and not (
                "takt" in aufrufe and "queue" in aufrufe):
            time.sleep(0.02)
        assert "takt" in aufrufe
        assert "queue" in aufrufe
    finally:
        loop.stoppe()
        loop.join(timeout=2)


def test_fehlende_datei_bleibt_bei_erforderlichem_plan_gesperrt(cfg):
    jetzt = datetime(2030, 1, 1, tzinfo=timezone.utc)

    erlaubt, plan = takt_erlaubt(cfg, jetzt, datei_erforderlich=True)
    assert erlaubt is False
    assert plan["zustand"] == "fehler"
    assert plan["fehler"] == "takt.toml fehlt"

    erlaubt, plan = takt_erlaubt(cfg, jetzt)
    assert erlaubt is True
    assert plan["zustand"] == "keine"


def test_takt_thread_bleibt_gesperrt_wenn_taktplan_entfernt_wird(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    _plan(cfg, _ZUKUNFT)
    aufrufe: list[str] = []
    _taktstummel(monkeypatch, aufrufe)
    loop = scheduler.Takt(cfg, db, cfg_pfad=str(cfg.pfad), takt_aktiv=True,
                          plan_poll_sekunden=0.02, taktplan_erforderlich=True)
    loop.start()
    try:
        time.sleep(0.1)
        (cfg.pfad.parent / "takt.toml").unlink()
        time.sleep(0.15)
        assert aufrufe == []
    finally:
        loop.stoppe()
        loop.join(timeout=2)


def test_cmd_serve_aktiviert_takt_mit_taktplan(cfg, monkeypatch):
    _plan(cfg, _ZUKUNFT)
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    monkeypatch.setattr(cli, "_schema_pruefen", lambda _cfg: None)
    gesehen: dict[str, object] = {}

    def fake_create_app(cfg_pfad, *, takt=False, host=None,
                        taktplan_erforderlich=False):
        gesehen.update(cfg_pfad=cfg_pfad, takt=takt, host=host,
                       taktplan_erforderlich=taktplan_erforderlich)
        return object()

    monkeypatch.setattr(web_mod, "create_app", fake_create_app)
    monkeypatch.setattr(uvicorn, "run", lambda app, **kwargs: None)
    code = cli.cmd_serve(SimpleNamespace(config="config.toml", host="127.0.0.1",
                                         port=8020, takt=False))

    assert code == 0
    assert gesehen == {"cfg_pfad": "config.toml", "takt": True,
                       "host": "127.0.0.1", "taktplan_erforderlich": True}


def test_cmd_serve_ohne_taktplan_und_ohne_flag_startet_ohne_takt(cfg, monkeypatch):
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    monkeypatch.setattr(cli, "_schema_pruefen", lambda _cfg: None)
    gesehen: dict[str, object] = {}

    def fake_create_app(cfg_pfad, *, takt=False, host=None,
                        taktplan_erforderlich=False):
        gesehen.update(cfg_pfad=cfg_pfad, takt=takt, host=host,
                       taktplan_erforderlich=taktplan_erforderlich)
        return object()

    monkeypatch.setattr(web_mod, "create_app", fake_create_app)
    monkeypatch.setattr(uvicorn, "run", lambda app, **kwargs: None)
    code = cli.cmd_serve(SimpleNamespace(config="config.toml", host="127.0.0.1",
                                         port=8020, takt=False))

    assert code == 0
    assert gesehen == {"cfg_pfad": "config.toml", "takt": False,
                       "host": "127.0.0.1", "taktplan_erforderlich": False}


def test_cmd_daemon_wartet_bei_geplantem_takt(cfg, monkeypatch):
    import orakel.arbeiter_lock as lock_modul
    import orakel.betrieb as betrieb_modul
    import orakel.lauf_queue as queue_modul

    _plan(cfg, _ZUKUNFT)
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    class FakeLock:
        def __init__(self, pfad):
            del pfad

        def erwerben(self):
            return True

        def freigeben(self):
            return None

    class FakeBetrieb:
        def __init__(self, cfg_wert, db_wert):
            del cfg_wert, db_wert

        def verwaisten_takt_raeumen(self):
            return None

        takt_sekunden = 60

        def takt(self, **kwargs):
            raise AssertionError("Takt darf vor aktiv_ab nicht laufen")

    monkeypatch.setattr(lock_modul, "ArbeiterLock", FakeLock)
    monkeypatch.setattr(betrieb_modul, "Betrieb", FakeBetrieb)
    monkeypatch.setattr(queue_modul, "zuruecksetzen", lambda db: [])

    def schlaf(sekunden):
        assert sekunden == 60
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.time, "sleep", schlaf)
    code = cli.cmd_daemon(SimpleNamespace(config="config.toml", mit_spider=False))

    assert code == 0


def test_taktplan_fruehjahrswechsel_mit_europe_zurich(cfg):
    _plan(cfg, '[takt]\naktiv_ab = "2027-03-28T03:00:00"\n'
               'zeitzone = "Europe/Zurich"\n')

    plan = lade_taktplan(cfg)

    assert plan["fehler"] is None
    # 03:00 Schweizer Zeit ist an diesem Tag bereits Sommerzeit (+02:00).
    assert plan["aktiv_ab"] == "2027-03-28T03:00:00+02:00"
    # 00:59:59 UTC ist 01:59:59 CET und liegt vor der Sperrgrenze.
    erlaubt, zustand = takt_erlaubt(
        cfg, datetime(2027, 3, 28, 0, 59, 59, tzinfo=timezone.utc),
    )
    assert erlaubt is False
    assert zustand["zustand"] == "geplant"
    # 01:00 UTC springt auf 03:00 CEST und ist genau aktiv_ab.
    erlaubt, zustand = takt_erlaubt(
        cfg, datetime(2027, 3, 28, 1, 0, tzinfo=timezone.utc),
    )
    assert erlaubt is True
    assert zustand["zustand"] == "aktiv"


def test_taktplan_herbstwechsel_wiederholte_stunde(cfg):
    _plan(cfg, '[takt]\naktiv_ab = "2027-10-31T02:30:00"\n'
               'zeitzone = "Europe/Zurich"\n')

    plan = lade_taktplan(cfg)

    # Die erste 02:30-Stunde (Sommerzeit, +02:00) gilt.
    assert plan["aktiv_ab"] == "2027-10-31T02:30:00+02:00"
    assert takt_erlaubt(
        cfg, datetime(2027, 10, 31, 0, 29, 59, tzinfo=timezone.utc),
    )[0] is False
    assert takt_erlaubt(
        cfg, datetime(2027, 10, 31, 0, 30, tzinfo=timezone.utc),
    )[0] is True
    # Auch in der wiederholten 02:30-Stunde (CET, +01:00) bleibt der Takt aktiv.
    assert takt_erlaubt(
        cfg, datetime(2027, 10, 31, 1, 30, tzinfo=timezone.utc),
    )[0] is True

    # Eine explizite Winterzeit-Angabe öffnet erst in der zweiten 02:30-Stunde.
    _plan(cfg, '[takt]\naktiv_ab = "2027-10-31T02:30:00+01:00"\n'
               'zeitzone = "Europe/Zurich"\n')
    assert takt_erlaubt(
        cfg, datetime(2027, 10, 31, 0, 30, tzinfo=timezone.utc),
    )[0] is False
    assert takt_erlaubt(
        cfg, datetime(2027, 10, 31, 1, 30, tzinfo=timezone.utc),
    )[0] is True


def test_takt_thread_lauf_ueber_fruehjahrswechsel(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    # 01:30 CET am 28.03.2027 entspricht 00:30 UTC; um 01:00 UTC springt die
    # lokale Zeit auf 03:00 CEST.
    _plan(cfg, '[takt]\naktiv_ab = "2027-03-28T01:30:00"\n'
               'zeitzone = "Europe/Zurich"\n')
    uhr = {"jetzt": datetime(2027, 3, 28, 0, 29, 50, tzinfo=timezone.utc)}
    aufrufe: list[datetime] = []
    gelaufen = threading.Event()

    class FakeBetrieb:
        def __init__(self, cfg_wert, db_wert):
            del cfg_wert, db_wert

        def verwaisten_takt_raeumen(self):
            return None

        def takt(self, erzwungen=None):
            del erzwungen
            aufrufe.append(uhr["jetzt"])
            # Der Lauf dauert über die Zeitumstellung hinweg.
            uhr["jetzt"] = datetime(2027, 3, 28, 1, 5, tzinfo=timezone.utc)
            gelaufen.set()
            return {}

    echter_takt_erlaubt = takt_erlaubt

    def takt_erlaubt_mit_uhr(cfg_wert, **kwargs):
        return echter_takt_erlaubt(cfg_wert, uhr["jetzt"], **kwargs)

    monkeypatch.setattr(scheduler, "Betrieb", FakeBetrieb)
    monkeypatch.setattr(scheduler, "takt_erlaubt", takt_erlaubt_mit_uhr)
    monkeypatch.setattr(scheduler, "verarbeite_einen", lambda *args, **kwargs: None)
    monkeypatch.setattr(scheduler, "raeume_auf", lambda *args, **kwargs: None)
    monkeypatch.setattr(scheduler, "verwerfe_haengende", lambda *args, **kwargs: None)

    loop = scheduler.Takt(cfg, db, cfg_pfad=str(cfg.pfad), takt_aktiv=True,
                          plan_poll_sekunden=0.02)
    loop.start()
    try:
        time.sleep(0.1)
        assert aufrufe == []
        uhr["jetzt"] = datetime(2027, 3, 28, 0, 30, tzinfo=timezone.utc)
        assert gelaufen.wait(timeout=3), "Takt startete nicht zu aktiv_ab"
        assert aufrufe == [datetime(2027, 3, 28, 0, 30, tzinfo=timezone.utc)]
        # Nach dem Lauf über die Grenze ist der Plan weiter aktiv (03:05 CEST).
        erlaubt, plan = echter_takt_erlaubt(cfg, uhr["jetzt"])
        assert erlaubt is True
        assert plan["zustand"] == "aktiv"
    finally:
        loop.stoppe()
        loop.join(timeout=2)
