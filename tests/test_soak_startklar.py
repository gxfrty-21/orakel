from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _modul(name: str, datei: Path):
    spec = importlib.util.spec_from_file_location(name, datei)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _startklar_modul():
    return _modul("soak_startklar_test", ROOT / "scripts" / "soak_startklar.py")


def test_backup_fenster_erlaubt_start_bis_backup_plus_einem_tag():
    modul = _startklar_modul()
    jetzt = datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc)

    ok, spaetester_start = modul.backup_fenster(0.0, jetzt)

    assert ok is True
    assert spaetester_start == jetzt + timedelta(hours=24)


def test_backup_fenster_akzeptiert_die_grenze_bei_24_stunden_alter():
    modul = _startklar_modul()
    jetzt = datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc)

    ok, spaetester_start = modul.backup_fenster(24 * 3600, jetzt)

    assert ok is True
    assert spaetester_start == jetzt


def test_backup_fenster_lehnt_zu_altes_backup_ab():
    modul = _startklar_modul()
    jetzt = datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc)

    ok, spaetester_start = modul.backup_fenster(24 * 3600 + 1, jetzt)

    assert ok is False
    assert spaetester_start == jetzt - timedelta(seconds=1)


def _tiefen_probe(alter_s: float) -> dict:
    return {
        "ok": True,
        "daten": {
            "backup": {
                "pfad": "/data/backups/orakel-2026-12-01.db",
                "bytes": 20_000_000,
                "alter_s": alter_s,
                "ok": True,
                "integrity": "ok",
                "restore_ok": True,
            },
            "ressourcen": {
                "freier_speicher_mb": 300.0,
                "db_mb": 20.0,
                "rss_mb": 80.0,
            },
        },
    }


def test_backup_fenster_nennt_die_restlaufzeit_in_stunden(monkeypatch):
    """Die Ausgabe soll die Restlaufzeit nennen, nicht nur den Endzeitpunkt."""
    modul = _startklar_modul()
    jetzt = datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(modul, "vorstart_probe", lambda timeout: _tiefen_probe(60.0))

    frisch = dict((name, text) for name, _, text in modul.zielhost_pruefen(jetzt))

    assert "Start bis 2026-12-02T19:59:00Z" in frisch["Backup-Fenster"]
    assert "Restlaufzeit 23.98 h" in frisch["Backup-Fenster"]

    monkeypatch.setattr(
        modul, "vorstart_probe", lambda timeout: _tiefen_probe(48 * 3600)
    )

    zu_alt = dict((name, text) for name, _, text in modul.zielhost_pruefen(jetzt))

    assert "zu alt für einen Lauf von 24 h" in zu_alt["Backup-Fenster"]
    assert "Restlaufzeit -24.00 h" in zu_alt["Backup-Fenster"]


def _alle_bedingungen_gruen(monkeypatch, modul) -> None:
    monkeypatch.setattr(
        modul,
        "zielhost_pruefen",
        lambda jetzt: [
            ("Backup-Fenster", True, "ok"),
            ("Speicherpuffer", True, "ok"),
        ],
    )
    monkeypatch.setattr(modul, "update_pause_pruefen", lambda ende: (True, "aktiv"))
    monkeypatch.setattr(modul, "netzstrom_pruefen", lambda: (True, "am Netzstrom"))


def test_main_exit_null_wenn_alle_bedingungen_erfuellt_sind(monkeypatch, capsys):
    modul = _startklar_modul()
    _alle_bedingungen_gruen(monkeypatch, modul)

    assert modul.main() == 0
    assert "ERGEBNIS: STARTKLAR" in capsys.readouterr().out


def test_main_exit_eins_wenn_eine_bedingung_offen_ist(monkeypatch, capsys):
    modul = _startklar_modul()
    _alle_bedingungen_gruen(monkeypatch, modul)
    monkeypatch.setattr(modul, "netzstrom_pruefen", lambda: (False, "im Akkubetrieb"))

    assert modul.main() == 1
    ausgabe = capsys.readouterr().out
    assert "ERGEBNIS: NICHT STARTKLAR" in ausgabe
    assert "Netzstrom" in ausgabe
