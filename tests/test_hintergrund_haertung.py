from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from orakel import lauf_queue, scheduler
from orakel.arbeiter_lock import ArbeiterLock
from orakel.kern.db import Facts

WURZEL = Path(__file__).resolve().parents[1]


def test_lock_verfaellt_wenn_der_besitzer_stirbt(tmp_path):
    db_pfad = tmp_path / "orakel.db"
    lock = ArbeiterLock(db_pfad)
    really = lock.erwerben()
    assert really is True
    # Ein zweiter Lock im selben Prozess wird klar abgelehnt.
    assert ArbeiterLock(db_pfad).erwerben() is False
    lock.freigeben()
    zweiter = ArbeiterLock(db_pfad)
    assert zweiter.erwerben() is True
    assert ArbeiterLock(db_pfad).erwerben() is False
    zweiter.freigeben()

    # Ein Kindprozess nimmt den Lock mit in den Tod. Der nächste Start
    # bekommt ihn ohne manuelles Aufräumen zurück.
    code = (
        "import os\n"
        "from orakel.arbeiter_lock import ArbeiterLock\n"
        f"lock = ArbeiterLock({str(db_pfad)!r})\n"
        "assert lock.erwerben()\n"
        "os._exit(0)\n"
    )
    lauf = subprocess.run(  # noqa: S603 - eigener Python-Aufruf ohne Fremdeingabe
        [sys.executable, "-c", code], cwd=WURZEL,
        capture_output=True, text=True, timeout=30,
    )
    assert lauf.returncode == 0, lauf.stderr

    danach = ArbeiterLock(db_pfad)
    assert danach.erwerben() is True
    danach.freigeben()


def test_zweiter_takt_startet_keinen_zweiten_lauf(cfg, monkeypatch):
    db = Facts(cfg.db_pfad)
    aufrufe: list[int] = []

    def stub(db, cfg_pfad="unbenutzt.toml", engine=None):
        aufrufe.append(1)
        return None

    monkeypatch.setattr(scheduler, "verarbeite_einen", stub)
    erster = scheduler.Takt(cfg, db, cfg_pfad="unbenutzt.toml", takt_aktiv=False)
    zweiter = scheduler.Takt(cfg, db, cfg_pfad="unbenutzt.toml", takt_aktiv=False)
    erster.start()
    try:
        grenze = time.monotonic() + 5
        while time.monotonic() < grenze and not aufrufe:
            time.sleep(0.05)
        assert aufrufe
        zweiter.start()
        time.sleep(0.2)
        assert len(aufrufe) == 1
        assert any(
            "anderer Prozess" in zeile["text"] for zeile in db.ereignisse()
        )
    finally:
        zweiter.stoppe()
        erster.stoppe()
        zweiter.join(timeout=3)
        erster.join(timeout=3)


def test_zeitlimit_beendet_einen_haengenden_auftrag(cfg):
    import threading

    frei = threading.Event()

    def langsam(**_kwargs):
        frei.wait(5)
        return {"dauer_sekunden": 0.1}

    db = Facts(cfg.db_pfad)
    lauf_id = lauf_queue.anlegen(db)
    beginn = time.monotonic()

    verarbeitet = lauf_queue.verarbeite_einen(
        db, "unbenutzt.toml", engine=langsam, timeout_sekunden=0.05,
    )

    assert verarbeitet == lauf_id
    assert time.monotonic() - beginn < 2
    stand = lauf_queue.stand(db, lauf_id)
    assert stand["status"] == lauf_queue.FEHLER
    assert "Zeitlimit" in stand["fehler"]
    assert "langsam" not in stand["fehler"]
    assert any("Zeitlimit" in zeile["text"] for zeile in db.ereignisse())
    frei.set()


def test_neustart_markiert_alten_aktiven_lauf_abgebrochen(cfg):
    db = Facts(cfg.db_pfad)
    lauf_id = lauf_queue.anlegen(db)
    with db.conn() as c:
        c.execute(
            "UPDATE laeufe SET status = ?, gestartet = ? WHERE id = ?",
            (lauf_queue.AKTIV, "2020-01-01T00:00:00", lauf_id),
        )

    assert lauf_queue.zuruecksetzen(db) == [lauf_id]

    stand = lauf_queue.stand(db, lauf_id)
    assert stand["status"] == lauf_queue.FEHLER
    assert stand["beendet"]
    assert "Neustart" in stand["fehler"]
    assert "2020" not in str(stand["fehler"])


def test_spaetes_fertig_ueberschreibt_abgebrochenen_lauf_nicht(cfg):
    """Ein verwaistes Queue-Kind darf einen abgebrochenen Lauf nicht wieder öffnen."""
    db = Facts(cfg.db_pfad)
    lauf_id = lauf_queue.anlegen(db)
    with db.conn() as c:
        c.execute(
            "UPDATE laeufe SET status = ?, gestartet = ? WHERE id = ?",
            (lauf_queue.AKTIV, "2020-01-01T00:00:00", lauf_id),
        )
    lauf_queue.zuruecksetzen(db)

    lauf_queue.abschliessen(
        db, lauf_id, {"dauer": 1.0}, nur_aktiv=True,
    )
    lauf_queue.scheitern(db, lauf_id, "spät", nur_aktiv=True)

    stand = lauf_queue.stand(db, lauf_id)
    assert stand["status"] == lauf_queue.FEHLER
    assert "Neustart" in stand["fehler"]


def test_laufende_marker_werden_beim_start_geraeumt(cfg):
    db = Facts(cfg.db_pfad)
    db.zustand_setzen("betrieb_status", {
        "laeuft_seit": "2020-01-01T00:00:00+00:00",
        "letzter_takt": "2020-01-01T00:00:00+00:00",
    })
    from orakel.betrieb import Betrieb

    betrieb = Betrieb(cfg, db)
    assert betrieb.verwaisten_takt_raeumen() is True
    daten = betrieb.status_daten()
    assert daten["takt"]["laeuft_seit"] is None
    assert daten["takt"]["letzter_abbruch"] == "2020-01-01T00:00:00+00:00"
