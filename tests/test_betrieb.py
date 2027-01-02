from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import orakel.betrieb as betrieb_modul
from orakel.betrieb import Betrieb, BetriebsGrenzen, betrieb_health, betrieb_status
from orakel.kern.data import synthetische_kerzen
from orakel.kern.db import Facts

START = datetime(2026, 11, 10, 0, 0, tzinfo=timezone.utc)


class Uhr:
    def __init__(self, start: datetime = START) -> None:
        self.jetzt = start

    def __call__(self) -> datetime:
        return self.jetzt

    def plus(self, sekunden: float) -> None:
        self.jetzt += timedelta(seconds=sekunden)


def _cfg_mit(cfg, **werte):
    cfg._d["betrieb"].update(werte)
    return cfg


def _job(daten: dict, name: str) -> dict:
    return next(j for j in daten["jobs"] if j["name"] == name)


def test_24h_simulation_haelt_das_spider_intervall_ein(cfg):
    cfg = _cfg_mit(cfg, spider_intervall_minuten=360)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[datetime] = []

    def spider():
        aufrufe.append(uhr.jetzt)
        return {"neu": 1, "gelesen": 1, "quellen": 1}

    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": spider})
    # 24 Stunden in Fünf-Minuten-Schritten; der echte Takt wäre 60 Sekunden.
    for _ in range(24 * 12):
        betrieb.takt()
        uhr.plus(300)

    assert len(aufrufe) == 4
    assert [int((t - START).total_seconds() / 3600) for t in aufrufe] == [0, 6, 12, 18]
    assert len([e for e in db.betrieb_laeufe(20) if e["job"] == "spider"]) == 4


def test_fehler_backoff_ueberlebt_einen_neustart(cfg):
    cfg = _cfg_mit(cfg, backoff_basis_sekunden=60, spider_backoff_max_sekunden=3600)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[str] = []

    def kaputt():
        aufrufe.append("fehler")
        raise RuntimeError("Netz weg")

    erster = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    antwort = erster.takt()
    assert "Serverlog" in antwort["spider"]["fehler"]

    daten = erster.status_daten(uhr.jetzt)
    spider = _job(daten, "spider")
    assert spider["fehlschluesse"] == 1
    assert spider["backoff_sekunden"] == 60
    assert spider["letzter_fehler"]["art"] == "Fehler"
    assert daten["ok"] is False
    spider_laeufe = [e for e in db.betrieb_laeufe(20) if e["job"] == "spider"]
    assert len(spider_laeufe) == 1
    assert spider_laeufe[0]["status"] == "fehler"

    # Neuer Prozess, gleiche SQLite-Datei: der Backoff bleibt bestehen.
    uhr.plus(30)
    zweiter = Betrieb(cfg, db, jetzt_funktion=uhr,
                      jobs={"spider": lambda: {"neu": 0}})
    assert "spider" not in zweiter.takt()
    assert aufrufe == ["fehler"]

    uhr.plus(31)
    dritter = Betrieb(cfg, db, jetzt_funktion=uhr,
                      jobs={"spider": lambda: {"neu": 0, "gelesen": 1}})
    assert "spider" in dritter.takt()
    assert len(aufrufe) == 1
    assert _job(dritter.status_daten(uhr.jetzt), "spider")["fehlschluesse"] == 0


def test_zweiter_fehler_verdoppelt_den_backoff(cfg):
    cfg = _cfg_mit(cfg, backoff_basis_sekunden=60, spider_backoff_max_sekunden=3600)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[str] = []

    def kaputt():
        aufrufe.append("fehler")
        raise RuntimeError("Netz weg")

    erster = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    erster.takt()
    status = _job(erster.status_daten(uhr.jetzt), "spider")
    assert status["fehlschluesse"] == 1
    assert status["backoff_sekunden"] == 60
    assert status["naechster_versuch"] == "2026-11-10T00:01:00+00:00"

    uhr.plus(60)
    zweiter = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    antwort = zweiter.takt()
    status = _job(zweiter.status_daten(uhr.jetzt), "spider")

    assert "Serverlog" in antwort["spider"]["fehler"]
    assert aufrufe == ["fehler", "fehler"]
    assert status["fehlschluesse"] == 2
    assert status["backoff_sekunden"] == 120
    assert status["naechster_versuch"] == "2026-11-10T00:03:00+00:00"


def test_dritter_fehler_verdoppelt_den_backoff_auf_240_sekunden(cfg):
    cfg = _cfg_mit(cfg, backoff_basis_sekunden=60, spider_backoff_max_sekunden=3600)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[str] = []

    def kaputt():
        aufrufe.append("fehler")
        raise RuntimeError("Netz weg")

    erster = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    erster.takt()
    uhr.plus(60)
    zweiter = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    zweiter.takt()
    uhr.plus(120)
    dritter = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    antwort = dritter.takt()
    status = _job(dritter.status_daten(uhr.jetzt), "spider")

    assert "Serverlog" in antwort["spider"]["fehler"]
    assert aufrufe == ["fehler", "fehler", "fehler"]
    assert status["fehlschluesse"] == 3
    assert status["backoff_sekunden"] == 240
    assert status["naechster_versuch"] == "2026-11-10T00:07:00+00:00"


def test_backoff_bleibt_auf_dem_konfigurierten_maximum_gedeckelt(cfg):
    cfg = _cfg_mit(cfg, backoff_basis_sekunden=60, spider_backoff_max_sekunden=200)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[str] = []

    def kaputt():
        aufrufe.append("fehler")
        raise RuntimeError("Netz weg")

    for wartezeit in (0, 60, 120, 200):
        if wartezeit:
            uhr.plus(wartezeit)
        betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
        betrieb.takt()

    status = _job(betrieb.status_daten(uhr.jetzt), "spider")
    assert len(aufrufe) == 4
    assert status["fehlschluesse"] == 4
    assert status["backoff_sekunden"] == 200
    assert status["naechster_versuch"] == "2026-11-10T00:09:40+00:00"


def test_ressourcengrenze_ueberspringt_schreibintensiven_job(cfg):
    cfg = _cfg_mit(cfg, max_db_mb=0.0001)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[str] = []

    def spider():
        aufrufe.append("gelaufen")
        return {"neu": 1}

    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": spider})
    antwort = betrieb.takt()

    assert aufrufe == []
    assert "Datenbank" in antwort["spider"]["uebersprungen"]
    daten = betrieb.status_daten(uhr.jetzt)
    assert _job(daten, "spider")["zustand"] == "wartet"
    assert any("Datenbank" in w["text"] for w in daten["warnungen"])
    assert daten["letzte_laeufe"][0]["status"] == "uebersprungen"
    assert daten["letzte_laeufe"][0]["fehler"].startswith("Datenbank")


def test_datenfrische_steht_im_monitoring(cfg):
    db = Facts(cfg.db_pfad)
    df = synthetische_kerzen("TEST", kerzen=120, seed=1)
    df["ts"] = df["ts"] - (df["ts"].iloc[-1] - (START - timedelta(hours=2)))
    db.kerzen_speichern_df("TEST", "M15", df)
    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 1.0

    daten = betrieb_status(cfg, db, START)

    assert daten["datenfrische"] == [{
        "juengste": str(df["ts"].iloc[-1]),
        "alter_stunden": 2.0,
        "max_alter_stunden": 1.0,
        "frisch": False,
        "symbol": "TEST",
        "zeitrahmen": "M15",
    }]


def test_health_zaehlt_info_hinweise_nicht_als_warnung(cfg):
    db = Facts(cfg.db_pfad)

    daten = betrieb_health(cfg, db)

    assert daten["status"] == "aus"
    assert daten["warnungen"] == 0
    assert daten["hinweise"] == 1
    assert daten["daten_vorwarnung"]["aktiv"] is False


def test_health_meldet_die_geladenen_speichergrenzen(cfg):
    cfg = _cfg_mit(cfg, min_freier_speicher_mb=192, warn_freier_speicher_mb=208)
    db = Facts(cfg.db_pfad)

    daten = betrieb_health(cfg, db)

    assert daten["min_freier_speicher_mb"] == 192.0
    assert daten["warn_freier_speicher_mb"] == 208.0


def _reihe_bis(db: Facts, ende: datetime, kerzen: int = 120) -> None:
    df = synthetische_kerzen("TEST", kerzen=kerzen, seed=1)
    df["ts"] = df["ts"] - (df["ts"].iloc[-1] - ende)
    db.kerzen_speichern_df("TEST", "M15", df)


def test_health_warnt_zwei_stunden_vor_der_frischegrenze(cfg):
    db = Facts(cfg.db_pfad)
    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 4.0
    _reihe_bis(db, START - timedelta(hours=2, minutes=30))

    daten = betrieb_health(cfg, db, START)

    vorwarnung = daten["daten_vorwarnung"]
    assert vorwarnung["aktiv"] is True
    assert vorwarnung["grenze_stunden"] == 2.0
    assert len(vorwarnung["reihen"]) == 1
    reihe = vorwarnung["reihen"][0]
    assert (reihe["symbol"], reihe["zeitrahmen"]) == ("TEST", "M15")
    assert reihe["alter_stunden"] == 2.5
    assert reihe["max_alter_stunden"] == 4.0
    # Die bestehende Frischeprüfung bleibt unangetastet: die Reihe gilt weiter
    # als frisch, und die Vorwarnung ist keine zusätzliche Warnung.
    assert betrieb_status(cfg, db, START)["datenfrische"][0]["frisch"] is True
    assert daten["warnungen"] == 0


def test_betriebsstatus_enthaelt_die_daten_vorwarnung(cfg):
    db = Facts(cfg.db_pfad)
    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 4.0
    _reihe_bis(db, START - timedelta(hours=2, minutes=30))

    daten = betrieb_status(cfg, db, START)

    assert daten["datenfrische"][0]["frisch"] is True
    assert daten["daten_vorwarnung"]["aktiv"] is True
    assert daten["daten_vorwarnung"]["reihen"][0]["alter_stunden"] == 2.5
    # Die bestehende Warnungslogik bleibt unverändert: keine neue Warnung.
    assert not [w for w in daten["warnungen"]
                if w["stufe"] in ("warnung", "fehler")]


def test_health_vorwarnung_schweigt_unter_zwei_stunden(cfg):
    db = Facts(cfg.db_pfad)
    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 4.0
    _reihe_bis(db, START - timedelta(hours=1))

    vorwarnung = betrieb_health(cfg, db, START)["daten_vorwarnung"]

    assert vorwarnung["aktiv"] is False
    assert vorwarnung["reihen"] == []


def test_health_vorwarnung_verdeckt_die_frischegrenze_nicht(cfg):
    db = Facts(cfg.db_pfad)
    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 4.0
    _reihe_bis(db, START - timedelta(hours=5))

    status = betrieb_status(cfg, db, START)
    vorwarnung = betrieb_health(cfg, db, START)["daten_vorwarnung"]

    # Über der Grenze bleibt es bei der regulären Sperre, nicht bei der Vorwarnung.
    assert status["datenfrische"][0]["frisch"] is False
    assert vorwarnung["aktiv"] is False
    assert vorwarnung["reihen"] == []


def test_monitoring_liefert_limits_protokoll_und_aktiven_takt(cfg):
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr,
                      jobs={"paper": lambda: {"ok": True, "zeit": uhr.jetzt.isoformat()}})
    betrieb.takt()

    daten = betrieb.status_daten(uhr.jetzt)

    assert daten["ok"] is True
    assert daten["takt"]["aktiv"] is True
    assert daten["takt"]["status"] == "laeuft"
    assert daten["ressourcen"]["limits"]["max_db_mb"] == 512
    assert daten["ressourcen"]["db_mb"] > 0
    assert daten["letzte_laeufe"][0]["job"] == "paper"
    assert daten["letzte_laeufe"][0]["status"] == "ok"
    assert daten["daten"]["artikel"] == 0
    assert daten["warnungen"] == []


def test_betriebsplan_enthaelt_die_taegliche_sicherung(cfg):
    db = Facts(cfg.db_pfad)
    betrieb = Betrieb(cfg, db, jetzt_funktion=Uhr())

    job = next(j for j in betrieb.jobs if j.name == "sicherung")

    assert job.titel == "Tägliche SQLite-Sicherung"
    assert job.intervall_sekunden == 24 * 3600
    assert job.ressourcen_intensiv is True


def test_sicherung_aktiv_false_entfernt_den_job(cfg):
    cfg = _cfg_mit(cfg, sicherung_aktiv=False)
    db = Facts(cfg.db_pfad)
    betrieb = Betrieb(cfg, db, jetzt_funktion=Uhr())

    assert "sicherung" not in {j.name for j in betrieb.jobs}


def test_job_zeitlimit_beendet_den_takt_und_startet_keinen_zweiten(cfg):
    cfg = _cfg_mit(cfg, max_takt_sekunden=0.05)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    frei = threading.Event()
    aufrufe: list[int] = []

    def langsam():
        aufrufe.append(1)
        frei.wait(5)
        return {"ok": True}

    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"paper": langsam})
    antwort = betrieb.takt()

    assert "Zeitlimit" in antwort["paper"]["fehler"]
    assert betrieb._status["laeuft_seit"] is None
    job = _job(betrieb.status_daten(uhr.jetzt), "paper")
    assert job["letzter_status"] == "fehler"
    assert job["fehlschluesse"] == 1
    assert aufrufe == [1]

    # Nach dem Backoff ist der alte Faden noch am Leben. Ein zweiter Lauf
    # würde parallel arbeiten und wird deshalb klar abgelehnt.
    uhr.plus(60)
    zweite = betrieb.takt()
    assert "Vorheriger" in zweite["paper"]["uebersprungen"]
    assert aufrufe == [1]

    frei.set()
    lauf = betrieb._laufende.get("paper")
    assert lauf is not None
    lauf.faden.join(5)


def test_sicherungslauf_legt_backup_an_und_prueft_restore(cfg):
    db = Facts(cfg.db_pfad)
    db.ereignis("info", "Test", "Sicherung")
    betrieb = Betrieb(cfg, db, jetzt_funktion=Uhr())
    job = next(j for j in betrieb.jobs if j.name == "sicherung")

    ergebnis = job.funktion()

    sicherung = Path(ergebnis["pfad"])
    assert sicherung.exists()
    assert sicherung.parent == Path(cfg.db_pfad).parent / "backups"
    assert ergebnis["integrity"] == "ok"
    assert ergebnis["restore_ok"] is True
    assert ergebnis["tabellen"] > 0
    assert not list(sicherung.parent.glob("*.part"))


def test_sicherung_laeuft_im_takt_und_wartet_das_intervall_ab(cfg):
    cfg._d["spider"]["aktiv"] = False
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr)

    antwort = betrieb.takt()

    assert antwort["sicherung"]["restore_ok"] is True

    uhr.plus(23 * 3600)
    betrieb.takt()
    laeufe = [e for e in db.betrieb_laeufe(50) if e["job"] == "sicherung"]
    assert len(laeufe) == 1

    uhr.plus(1 * 3600)
    betrieb.takt()
    laeufe = [e for e in db.betrieb_laeufe(50) if e["job"] == "sicherung"]
    assert len(laeufe) == 2


def test_sicherungsordner_als_datei_ist_ein_fehler(cfg):
    cfg = _cfg_mit(cfg, sicherung_ordner="blockiert")
    (Path(cfg.db_pfad).parent / "blockiert").write_text(
        "kein Ordner", encoding="utf-8")
    db = Facts(cfg.db_pfad)
    betrieb = Betrieb(cfg, db, jetzt_funktion=Uhr())
    job = next(j for j in betrieb.jobs if j.name == "sicherung")

    with pytest.raises(OSError):
        job.funktion()


def _ressourcen_mit_freiem_speicher(frei_mb: float) -> dict:
    return {
        "db_mb": 10.0, "rss_mb": 20.0, "freier_speicher_mb": frei_mb,
        "speicher_gesamt_mb": 500.0, "prozess_pid": 1,
    }


def _volume_status(cfg, monkeypatch, frei_mb: float, *,
                   warnung: float = 320, minimum: float = 256):
    cfg = _cfg_mit(cfg, warn_freier_speicher_mb=warnung,
                   min_freier_speicher_mb=minimum)
    db = Facts(cfg.db_pfad)
    monkeypatch.setattr(betrieb_modul, "ressourcen_snapshot",
                        lambda _db: _ressourcen_mit_freiem_speicher(frei_mb))
    return cfg, db, betrieb_status(cfg, db, START)


def test_volume_warnung_unter_warnschwelle(cfg, monkeypatch):
    cfg, db, daten = _volume_status(cfg, monkeypatch, 300.0)

    assert daten["ok"] is False
    assert daten["ressourcen"]["limits"]["warn_freier_speicher_mb"] == 320
    warnungen = [w for w in daten["warnungen"] if w["job"] == "ressourcen"]
    assert len(warnungen) == 1
    assert warnungen[0]["stufe"] == "warnung"
    assert "300.0 MB" in warnungen[0]["text"]
    assert "320 MB" in warnungen[0]["text"]
    assert "Daten-Volume" in warnungen[0]["text"]
    health = betrieb_health(cfg, db, START)
    assert health["warnungen"] == 1
    assert health["freier_speicher_mb"] == 300.0
    assert health["min_freier_speicher_mb"] == 256.0
    assert health["warn_freier_speicher_mb"] == 320.0


def test_volume_warnung_gilt_ab_der_schwelle(cfg, monkeypatch):
    _, _, ueber_schwelle = _volume_status(cfg, monkeypatch, 320.1)
    assert not [w for w in ueber_schwelle["warnungen"]
                if w["job"] == "ressourcen"]

    _, _, auf_schwelle = _volume_status(cfg, monkeypatch, 320.0)
    assert [w["stufe"] for w in auf_schwelle["warnungen"]
            if w["job"] == "ressourcen"] == ["warnung"]


def test_volume_hartgrenze_bleibt_fehler_ohne_zusatzwarnung(cfg, monkeypatch):
    _, _, daten = _volume_status(cfg, monkeypatch, 200.0)

    warnungen = [w for w in daten["warnungen"] if w["job"] == "ressourcen"]
    assert [w["stufe"] for w in warnungen] == ["fehler"]
    assert "Nur 200.0 MB freier Speicher" in warnungen[0]["text"]


def test_volume_warnung_ohne_pause_limit(cfg, monkeypatch):
    _, _, daten = _volume_status(cfg, monkeypatch, 100.0, minimum=0)

    warnung = next(w for w in daten["warnungen"] if w["job"] == "ressourcen")
    assert warnung["stufe"] == "warnung"
    assert "Pause-Limit" not in warnung["text"]


def test_volume_warnung_null_schaltet_sie_aus(cfg, monkeypatch):
    cfg, db, daten = _volume_status(cfg, monkeypatch, 5.0,
                                     warnung=0, minimum=0)

    assert not [w for w in daten["warnungen"]
                if w["job"] == "ressourcen"]
    assert betrieb_health(cfg, db, START)["warnungen"] == 0


def test_volume_warnschwelle_hat_standard_320(cfg):
    cfg._d["betrieb"].pop("warn_freier_speicher_mb", None)

    assert BetriebsGrenzen.aus_config(cfg).warn_freier_speicher_mb == 320.0


def test_volume_warnschwelle_muss_ueber_pause_limit_liegen(cfg):
    cfg = _cfg_mit(cfg, min_freier_speicher_mb=256, warn_freier_speicher_mb=256)

    with pytest.raises(ValueError, match="warn_freier_speicher_mb"):
        BetriebsGrenzen.aus_config(cfg)


def test_jobfehler_warnt_sofort_dann_hoechstens_einmal_pro_tag(cfg, monkeypatch):
    cfg = _cfg_mit(cfg, backoff_basis_sekunden=60, spider_backoff_max_sekunden=3600)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    meldungen: list[dict] = []

    def melden(job, titel, fehler, **kwargs):
        meldungen.append({"job": job, "titel": titel, "fehler": fehler, **kwargs})
        return True

    monkeypatch.setattr(betrieb_modul, "melde_job_fehler", melden)

    def kaputt():
        raise RuntimeError("Netz weg")

    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    betrieb.takt(erzwungen={"spider"})

    assert len(meldungen) == 1
    assert meldungen[0]["job"] == "spider"
    assert meldungen[0]["titel"] == "Quellen abrufen"
    assert "RuntimeError: Netz weg" in meldungen[0]["fehler"]
    assert meldungen[0]["zeit"] == "2026-11-10T00:00:00+00:00"
    assert meldungen[0]["seit"] == "2026-11-10T00:00:00+00:00"
    assert meldungen[0]["wiederholung"] is False
    status = _job(betrieb.status_daten(uhr.jetzt), "spider")
    assert status["fehler_seit"] == "2026-11-10T00:00:00+00:00"
    assert status["letzter_fehler"]["text"] == "Interner Fehler; Details im Serverlog"

    # Nach einer Stunde scheitert derselbe Job erneut: kein zweites Ereignis.
    uhr.plus(3600)
    zweiter = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    zweiter.takt(erzwungen={"spider"})
    assert len(meldungen) == 1
    status = _job(zweiter.status_daten(uhr.jetzt), "spider")
    assert status["fehlschluesse"] == 2
    assert status["fehler_seit"] == "2026-11-10T00:00:00+00:00"

    # Nach 24 Stunden seit der ersten Meldung ist die Erinnerung fällig.
    uhr.plus(24 * 3600 - 3600)
    dritter = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    dritter.takt(erzwungen={"spider"})
    assert len(meldungen) == 2
    assert meldungen[1]["wiederholung"] is True
    assert meldungen[1]["seit"] == "2026-11-10T00:00:00+00:00"
    assert meldungen[1]["zeit"] == "2026-11-11T00:00:00+00:00"

    # Ein Erfolg setzt Fehlerstrecke und Tagesgrenze zurück.
    uhr.plus(10)
    erfolg = Betrieb(cfg, db, jetzt_funktion=uhr,
                     jobs={"spider": lambda: {"neu": 1}})
    erfolg.takt(erzwungen={"spider"})
    status = _job(erfolg.status_daten(uhr.jetzt), "spider")
    assert status["fehler_seit"] is None
    assert status["fehlschluesse"] == 0
    assert erfolg._status["jobs"]["spider"]["letzte_warnung_am"] is None

    # Ein neuer Fehler meldet sich sofort wieder, auch am selben Tag.
    uhr.plus(10)
    wieder = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    wieder.takt(erzwungen={"spider"})
    assert len(meldungen) == 3
    assert meldungen[2]["wiederholung"] is False
    assert meldungen[2]["seit"] == meldungen[2]["zeit"]


def test_nicht_gesendete_meldung_verbraucht_kein_tageslimit(cfg, monkeypatch):
    cfg = _cfg_mit(cfg, backoff_basis_sekunden=60, spider_backoff_max_sekunden=3600)
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    aufrufe: list[dict] = []

    def melden(*args, **kwargs):
        aufrufe.append(kwargs)
        return False

    monkeypatch.setattr(betrieb_modul, "melde_job_fehler", melden)

    def kaputt():
        raise RuntimeError("Netz weg")

    for wartezeit in (0, 60):
        uhr.plus(wartezeit)
        betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
        betrieb.takt(erzwungen={"spider"})

    assert len(aufrufe) == 2
    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    status = _job(betrieb.status_daten(uhr.jetzt), "spider")
    assert status["fehler_seit"] == "2026-11-10T00:00:00+00:00"
    assert betrieb._status["jobs"]["spider"]["letzte_warnung_am"] is None


def test_jobfehler_loggt_als_warnung_statt_fehler(cfg, monkeypatch, caplog):
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    monkeypatch.setattr(betrieb_modul, "melde_job_fehler",
                        lambda *a, **k: True)

    def kaputt():
        raise RuntimeError("Netz weg")

    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"paper": kaputt})
    with caplog.at_level(logging.WARNING, logger="orakel.betrieb"):
        betrieb.takt(erzwungen={"paper"})

    assert any(r.levelno == logging.WARNING
               and "Betriebsjob paper fehlgeschlagen" in r.getMessage()
               for r in caplog.records)
    assert not any(r.levelno >= logging.ERROR and r.name == "orakel.betrieb"
                   for r in caplog.records)


def test_health_fuehrt_fehlende_jobs_mit_seit_auf(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    uhr = Uhr()
    monkeypatch.setattr(betrieb_modul, "melde_job_fehler",
                        lambda *a, **k: True)

    def kaputt():
        raise RuntimeError("Netz weg")

    betrieb = Betrieb(cfg, db, jetzt_funktion=uhr, jobs={"spider": kaputt})
    betrieb.takt(erzwungen={"spider"})

    health = betrieb_health(cfg, db, uhr.jetzt)

    assert health["job_warnungen"] == [{
        "job": "spider",
        "titel": "Quellen abrufen",
        "seit": "2026-11-10T00:00:00+00:00",
        "text": "Interner Fehler; Details im Serverlog",
        "fehlschluesse": 1,
    }]
    status = betrieb_status(cfg, db, uhr.jetzt)
    warnung = next(w for w in status["warnungen"] if w["job"] == "spider")
    assert warnung["stufe"] == "warnung"
    assert warnung["fehler_seit"] == "2026-11-10T00:00:00+00:00"
    assert "seit 2026-11-10T00:00:00+00:00" in warnung["text"]
    assert _job(status, "spider")["fehler_seit"] == "2026-11-10T00:00:00+00:00"

    uhr.plus(10)
    erfolg = Betrieb(cfg, db, jetzt_funktion=uhr,
                     jobs={"spider": lambda: {"neu": 1}})
    erfolg.takt(erzwungen={"spider"})
    assert betrieb_health(cfg, db, uhr.jetzt)["job_warnungen"] == []


def test_altbestand_ohne_fehler_seit_bleibt_in_warnleiste_sichtbar(cfg):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen(betrieb_modul.STATUS_KEY, {
        "version": 1,
        "jobs": {"spider": {
            "letzter_start": "2026-12-31T11:38:57+00:00",
            "letzter_erfolg": None,
            "letzter_fehler": {
                "zeit": "2026-12-31T11:38:57+00:00",
                "text": "Interner Fehler; Details im Serverlog",
                "art": "Fehler",
            },
            "fehlschluesse": 108,
            "backoff_sekunden": 3600,
            "naechster_versuch": "2026-12-31T12:38:57+00:00",
            "letzter_status": "fehler",
        }},
    })

    daten = betrieb_status(cfg, db, START)
    spider = _job(daten, "spider")
    assert spider["fehler_seit"] == "2026-12-31T11:38:57+00:00"
    assert spider["fehlschluesse"] == 108

    health = betrieb_health(cfg, db, START)
    assert health["job_warnungen"] == [{
        "job": "spider",
        "titel": "Quellen abrufen",
        "seit": "2026-12-31T11:38:57+00:00",
        "text": "Interner Fehler; Details im Serverlog",
        "fehlschluesse": 108,
    }]


def test_jobprotokoll_speichert_freigabe_je_regel():
    details = betrieb_modul._kompakte_details({
        "freigegeben_bytes": 8388608,
        "freigabe": {
            "tagesstaende": {"dateien": ["a"], "bytes": 5242880},
            "wochenstaende": {"dateien": ["b"], "bytes": 2097152},
            "migrationsbackups": {"dateien": ["c"], "bytes": 1048576},
        },
    })

    assert details == {
        "freigegeben_bytes": 8388608,
        "freigabe_tagesstaende_bytes": 5242880,
        "freigabe_wochenstaende_bytes": 2097152,
        "freigabe_migrationsbackups_bytes": 1048576,
    }


def test_ressourcen_snapshot_meldet_rss_auf_diesem_system(cfg):
    db = Facts(cfg.db_pfad)

    snapshot = betrieb_modul.ressourcen_snapshot(db)

    assert isinstance(snapshot["rss_mb"], float)
    assert snapshot["rss_mb"] > 0
