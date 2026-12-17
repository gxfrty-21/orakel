from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SICHERUNG = "Sicherung: /data/backups/orakel-2026-12-03.db (21057536 Bytes, integrity ok)\n"
RESTORE = "Restore-Probe: orakel-2026-12-03.db · integrity ok · 47 Tabellen · OK\n"


def _modul():
    name = "soak_vorstart_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "soak_vorstart.py")
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _argv(monkeypatch) -> None:
    monkeypatch.setattr(sys, "argv", ["soak_vorstart.py"])


def _startklar_gruen(monkeypatch, modul) -> None:
    monkeypatch.setattr(
        modul.soak_startklar,
        "zielhost_pruefen",
        lambda jetzt: [
            ("Backup-Fenster", True, "ok"),
            ("Speicherpuffer", True, "ok"),
        ],
    )
    monkeypatch.setattr(modul.soak_startklar, "update_pause_pruefen", lambda ende: (True, "aktiv"))
    monkeypatch.setattr(modul.soak_startklar, "netzstrom_pruefen", lambda: (True, "am Netzstrom"))


def _fern(monkeypatch, modul, antworten):
    """Ersetzt den SSH-Aufruf und merkt sich die Argumente je Schritt."""
    aufrufe: list[list[str]] = []

    def fake(argumente, timeout):
        aufrufe.append(list(argumente))
        return antworten[len(aufrufe) - 1]

    monkeypatch.setattr(modul, "fern_ausfuehren", fake)
    return aufrufe


def test_sicherungszeile_wird_gelesen():
    modul = _modul()

    assert modul.sicherung_lesen(SICHERUNG) == {
        "pfad": "/data/backups/orakel-2026-12-03.db",
        "bytes": 21057536,
        "integrity": "ok",
    }
    assert modul.sicherung_lesen("FEHLER: Datenbank fehlt: /data/orakel.db") is None


def test_restore_probe_wird_gelesen():
    modul = _modul()

    assert modul.restore_lesen(RESTORE) == {
        "pfad": "orakel-2026-12-03.db",
        "integrity": "ok",
        "tabellen": 47,
        "status": "OK",
    }
    assert modul.restore_lesen("keine Ausgabe") is None


def test_fehlende_cli_gilt_als_aufruffehler(monkeypatch):
    modul = _modul()

    def ohne_npx(*teile):
        raise RuntimeError("npx nicht gefunden; Node.js installieren oder PATH prüfen")

    monkeypatch.setattr(modul, "railway_befehl", ohne_npx)

    assert modul.fern_ausfuehren(["--db", "/data/orakel.db"], 5.0) == (
        127,
        "",
        "npx nicht gefunden; Node.js installieren oder PATH prüfen",
    )


def test_fern_aufruf_haengt_skript_und_argumente_an(monkeypatch):
    modul = _modul()
    gesehen: dict[str, object] = {}

    class Fertig:
        returncode = 0
        stdout = "Ausgabe"
        stderr = ""

    def fake_befehl(*teile):
        gesehen["befehl"] = teile
        return ["railway-befehl"]

    def fake_run(befehl, **kwargs):
        gesehen["aufruf"] = befehl
        return Fertig()

    monkeypatch.setattr(modul, "railway_befehl", fake_befehl)
    monkeypatch.setattr(modul.subprocess, "run", fake_run)

    assert modul.fern_ausfuehren(["--db", "/data/orakel.db"], 5.0) == (0, "Ausgabe", "")
    assert gesehen["aufruf"] == ["railway-befehl"]
    assert gesehen["befehl"] == (
        "python",
        "/app/scripts/pruefe_backup.py",
        "--db",
        "/data/orakel.db",
    )


def test_vorstart_fuehrt_backup_restore_und_startklar_aus(monkeypatch, capsys):
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    aufrufe = _fern(monkeypatch, modul, [(0, SICHERUNG, ""), (0, RESTORE, "")])

    assert modul.main() == 0

    assert aufrufe[1] == [
        "--db", "/data/orakel.db", "--ordner", "/data/backups", "--pruefen",
    ]
    ausgabe = capsys.readouterr().out
    assert "SCHRITT 1/3" in ausgabe
    assert "SCHRITT 3/3" in ausgabe
    assert "21057536 Bytes" in ausgabe
    assert "ERGEBNIS: STARTKLAR" in ausgabe


def test_backup_nutzt_zwei_tage_aufbewahrung(monkeypatch):
    """Der Vorstart reicht die Aufbewahrungsgrenzen des Backup-Skripts durch."""
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    aufrufe = _fern(monkeypatch, modul, [(0, SICHERUNG, ""), (0, RESTORE, "")])

    assert modul.main() == 0

    assert aufrufe[0] == [
        "--db", "/data/orakel.db", "--ordner", "/data/backups",
        "--tage", "2", "--wochen", "0",
    ]
    # Die Restore-Prüfung liest nur; Aufbewahrungsgrenzen gehören nicht dazu.
    assert "--tage" not in aufrufe[1]


def test_ohne_frisches_backup_entfaellt_die_startklar_pruefung(monkeypatch, capsys):
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    aufrufe = _fern(monkeypatch, modul, [(1, "", "FEHLER: Datenbank fehlt")])

    assert modul.main() == 2

    assert len(aufrufe) == 1
    ausgabe = capsys.readouterr().out
    assert "ABGEBROCHEN" in ausgabe
    # Die Startklar-Prüfung darf ohne frisches Backup nicht gelaufen sein.
    assert "GEPLANTER LAUF" not in ausgabe


def test_backup_ohne_sicherungszeile_gilt_als_abbruch(monkeypatch, capsys):
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    _fern(monkeypatch, modul, [(0, "irgendwas", "")])

    assert modul.main() == 2
    assert "Ausgabe ohne Sicherungszeile" in capsys.readouterr().out


def test_nicht_integere_sicherung_gilt_nicht_als_nachweis(monkeypatch, capsys):
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    aufrufe = _fern(
        monkeypatch, modul, [(0, SICHERUNG.replace("integrity ok", "integrity malformed"), "")]
    )

    assert modul.main() == 2

    assert len(aufrufe) == 1
    assert "ABGEBROCHEN" in capsys.readouterr().out


def test_offene_restore_probe_bleibt_offen(monkeypatch, capsys):
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    abweichend = RESTORE.replace("· OK", "· ABWEICHUNGEN")
    _fern(monkeypatch, modul, [(0, SICHERUNG, ""), (1, abweichend, "")])

    assert modul.main() == 1

    ausgabe = capsys.readouterr().out
    assert "ABWEICHUNGEN" in ausgabe
    assert "ERGEBNIS: NICHT STARTKLAR" in ausgabe
    assert "Restore-Probe" in ausgabe


def test_offener_netzstrom_bleibt_offen(monkeypatch, capsys):
    modul = _modul()
    _argv(monkeypatch)
    _startklar_gruen(monkeypatch, modul)
    monkeypatch.setattr(modul.soak_startklar, "netzstrom_pruefen",
                        lambda: (False, "im Akkubetrieb, Akku 48 %"))
    _fern(monkeypatch, modul, [(0, SICHERUNG, ""), (0, RESTORE, "")])

    assert modul.main() == 1

    ausgabe = capsys.readouterr().out
    assert "NICHT STARTKLAR" in ausgabe
    assert "Netzstrom" in ausgabe
    assert "Restore-Probe" not in ausgabe.split("ERGEBNIS: NICHT STARTKLAR")[1]
