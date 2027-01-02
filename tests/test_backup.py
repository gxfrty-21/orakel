from __future__ import annotations

import hashlib
import importlib.util
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _modul():
    name = "pruefe_backup_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "pruefe_backup.py")
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _db(tmp_path: Path) -> Path:
    from orakel.kern.db import Facts

    pfad = tmp_path / "orakel.db"
    db = Facts(pfad)
    db.ereignis("info", "Test", "erste Zeile")
    db.ereignis("warnung", "Test", "zweite Zeile")
    db.kerzen_speichern("EURUSD", "M15", [
        {"ts": f"2026-01-01 00:0{i}:00", "open": 1.0, "high": 1.1, "low": 0.9,
         "close": 1.05, "volume": 1.0}
        for i in range(5)
    ])
    return pfad


def test_sicherung_ist_integer_und_hat_dieselben_zeilen(tmp_path):
    modul = _modul()
    db = _db(tmp_path)

    ergebnis = modul.sichere(db, tmp_path / "backups",
                             jetzt=datetime(2026, 5, 20, 12, tzinfo=timezone.utc))

    assert ergebnis["integrity"] == "ok"
    assert ergebnis["quelle_geaendert"] is False
    sicherung = Path(ergebnis["pfad"])
    assert sicherung.exists()
    assert modul.zeilenzahlen(sicherung, unveraenderlich=True) == modul.zeilenzahlen(db)
    assert not Path(str(sicherung) + "-wal").exists()
    assert not Path(str(sicherung) + "-shm").exists()
    probe = modul.pruefe_restore(db, sicherung)
    assert probe["ok"] is True
    assert probe["abweichungen"] == []


def test_alte_tagesstaende_werden_entfernt(tmp_path):
    modul = _modul()
    db = _db(tmp_path)
    ordner = tmp_path / "backups"
    ordner.mkdir()
    alt = ordner / "orakel-2026-04-01.db"
    alt.write_bytes(b"alt")
    os.utime(alt, (0, 0))

    ergebnis = modul.sichere(db, ordner,
                             jetzt=datetime(2026, 5, 20, 12, tzinfo=timezone.utc), tage=7)

    assert not alt.exists()
    assert "orakel-2026-04-01.db" in ergebnis["entfernt"]


def test_sonntag_legt_wochenstand_an_und_haelt_vier(tmp_path):
    modul = _modul()
    db = _db(tmp_path)
    ordner = tmp_path / "backups"
    ordner.mkdir()
    for nummer in range(1, 7):
        (ordner / f"orakel-kw-2026-{nummer:02d}.db").write_bytes(b"alt")

    modul.sichere(db, ordner, jetzt=datetime(2026, 5, 24, 12, tzinfo=timezone.utc))

    wochen = sorted(ordner.glob("orakel-kw-*.db"))
    assert len(wochen) == 4
    assert any("2026-21" in pfad.name for pfad in wochen)


def test_restore_probe_erkennt_abweichende_zeilen(tmp_path):
    modul = _modul()
    db = _db(tmp_path)
    sicherung = Path(modul.sichere(db, tmp_path / "backups")["pfad"])

    c = sqlite3.connect(sicherung)
    c.execute("DELETE FROM kerzen")
    c.commit()
    c.close()

    probe = modul.pruefe_restore(db, sicherung)

    assert probe["ok"] is False
    assert [a["tabelle"] for a in probe["abweichungen"]] == ["kerzen"]


def test_restore_probe_oeffnet_backup_immutable_und_laesst_es_unveraendert(
    tmp_path, monkeypatch,
):
    modul = _modul()
    db = _db(tmp_path)
    sicherung = Path(modul.sichere(db, tmp_path / "backups")["pfad"])

    # WAL-Modus macht den Test aussagekräftig: Eine normale Verbindung könnte
    # Seitenwagen anlegen. Nach dem Checkpoint ist die Datei eigenständig.
    c = sqlite3.connect(sicherung)
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        c.close()
    for rest in (sicherung.with_name(sicherung.name + "-wal"),
                 sicherung.with_name(sicherung.name + "-shm")):
        rest.unlink(missing_ok=True)

    vorher_hash = hashlib.sha256(sicherung.read_bytes()).hexdigest()
    vorher_mtime = sicherung.stat().st_mtime_ns
    aufrufe: list[tuple[str, bool]] = []
    original = sqlite3.connect

    def merken(datenbank, *args, **kwargs):
        aufrufe.append((str(datenbank), bool(kwargs.get("uri"))))
        return original(datenbank, *args, **kwargs)

    monkeypatch.setattr(modul.sqlite3, "connect", merken)
    probe = modul.pruefe_restore(db, sicherung)

    assert probe["ok"] is True
    # ``as_uri()`` liefert auf jeder Plattform dieselbe Form wie ``_verbinde``
    # (unter Windows ``file:///C:/...``), ``str(pfad)`` dagegen Backslashes.
    backup_aufrufe = [(datenbank, uri) for datenbank, uri in aufrufe
                      if sicherung.as_uri() in datenbank]
    assert backup_aufrufe
    assert all(uri and "mode=ro" in datenbank and "immutable=1" in datenbank
               for datenbank, uri in backup_aufrufe)
    assert hashlib.sha256(sicherung.read_bytes()).hexdigest() == vorher_hash
    assert sicherung.stat().st_mtime_ns == vorher_mtime
    assert not sicherung.with_name(sicherung.name + "-wal").exists()
    assert not sicherung.with_name(sicherung.name + "-shm").exists()


def test_alte_zeitstempel_der_sicherung_bleiben_lesbar(tmp_path):
    modul = _modul()
    db = _db(tmp_path)
    gestern = datetime.now(timezone.utc) - timedelta(days=1)

    ergebnis = modul.sichere(db, tmp_path / "backups", jetzt=gestern)

    assert modul.integritaet(Path(ergebnis["pfad"]), unveraenderlich=True) == "ok"


def test_taegliche_sicherung_meldet_restore_ok(tmp_path):
    modul = _modul()
    db = _db(tmp_path)

    ergebnis = modul.taegliche_sicherung(
        db, tmp_path / "backups",
        jetzt=datetime(2026, 5, 20, 12, tzinfo=timezone.utc))

    assert ergebnis["integrity"] == "ok"
    assert ergebnis["restore_ok"] is True
    assert ergebnis["abweichungen"] == []
    assert Path(ergebnis["pfad"]).exists()
    assert not list((tmp_path / "backups").glob("*.part"))


def test_tolerante_restore_probe_erlaubt_neue_zeilen_in_der_quelle(tmp_path):
    from orakel.kern.db import Facts

    modul = _modul()
    db = _db(tmp_path)
    sicherung = Path(modul.sichere(db, tmp_path / "backups")["pfad"])
    Facts(db).ereignis("info", "Test", "dritte Zeile")

    assert modul.pruefe_restore(db, sicherung)["ok"] is False
    probe = modul.pruefe_restore(db, sicherung, exakt=False)

    assert probe["ok"] is True
    assert probe["exakt"] is False
    assert [a["tabelle"] for a in probe["abweichungen"]] == ["ereignisse"]


def test_tolerante_restore_probe_erkennt_mehr_zeilen_im_backup(tmp_path):
    modul = _modul()
    db = _db(tmp_path)
    sicherung = Path(modul.sichere(db, tmp_path / "backups")["pfad"])
    c = sqlite3.connect(db)
    c.execute("DELETE FROM ereignisse")
    c.commit()
    c.close()

    probe = modul.pruefe_restore(db, sicherung, exakt=False)

    assert probe["ok"] is False
    assert [a["tabelle"] for a in probe["abweichungen"]] == ["ereignisse"]
    assert probe["abweichungen"][0]["sicherung"] > probe["abweichungen"][0]["quelle"]


def test_aufbewahrung_haelt_die_grenze_ein(tmp_path):
    modul = _modul()
    db = _db(tmp_path)
    ordner = tmp_path / "backups"
    ordner.mkdir()
    for tag in ("2026-05-17", "2026-05-18", "2026-05-19", "2026-05-20"):
        (ordner / f"orakel-{tag}.db").write_bytes(b"alt")

    modul.sichere(db, ordner,
                  jetzt=datetime(2026, 5, 21, 12, tzinfo=timezone.utc), tage=3)

    assert not (ordner / "orakel-2026-05-17.db").exists()
    assert (ordner / "orakel-2026-05-18.db").exists()
    assert (ordner / "orakel-2026-05-21.db").exists()


def test_sicherung_achtet_auf_freien_speicher(tmp_path):
    modul = _modul()
    db = _db(tmp_path)

    with pytest.raises(RuntimeError, match="Zu wenig Platz") as fehler:
        modul.sichere(db, tmp_path / "backups", reserve_bytes=10**15)

    text = str(fehler.value)
    assert "MB frei" in text and "Datenbank" in text and "Reserve" in text
    assert not list((tmp_path / "backups").glob("*.db"))


def test_alte_bestaende_werden_vor_der_reservepruefung_entfernt(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from orakel import sicherung as sicherung_modul

    db = _db(tmp_path)
    ordner = tmp_path / "backups"
    ordner.mkdir()
    alt_tag = ordner / "orakel-2026-05-01.db"
    alt_tag.write_bytes(b"a" * 4096)
    alt_woche = ordner / "orakel-kw-2026-01.db"
    alt_woche.write_bytes(b"w" * 2048)
    alt_migration = db.with_name(db.name + ".vor-migration-20260101-000000.bak")
    alt_migration.write_bytes(b"m" * 1024)
    jung_migration = db.with_name(db.name + ".vor-migration-20260518-000000.bak")
    jung_migration.write_bytes(b"j" * 512)
    jetzt = datetime(2026, 5, 20, 12, tzinfo=timezone.utc)
    reserve = 10_000

    def disk_usage(_pfad):
        # Der freie Platz wächst erst durch das Aufräumen; ohne vorheriges
        # Entfernen wäre die Reserveprüfung nicht bestanden.
        alt = ((alt_tag, 4096), (alt_woche, 2048), (alt_migration, 1024))
        frei = (sicherung_modul._dateigroesse(db) + reserve - 1
                + sum(groesse for datei, groesse in alt if not datei.exists()))
        return SimpleNamespace(free=frei, total=frei, used=0)

    monkeypatch.setattr(sicherung_modul.shutil, "disk_usage", disk_usage)

    ergebnis = sicherung_modul.sichere(
        db, ordner, jetzt=jetzt, tage=3, wochen=0, reserve_bytes=reserve)

    assert not alt_tag.exists()
    assert not alt_woche.exists()
    assert not alt_migration.exists()
    assert jung_migration.exists()
    assert ergebnis["freigabe"]["tagesstaende"] == {
        "dateien": ["orakel-2026-05-01.db"], "bytes": 4096}
    assert ergebnis["freigabe"]["wochenstaende"] == {
        "dateien": ["orakel-kw-2026-01.db"], "bytes": 2048}
    assert ergebnis["freigabe"]["migrationsbackups"] == {
        "dateien": [alt_migration.name], "bytes": 1024}
    assert ergebnis["freigegeben_bytes"] == 4096 + 2048 + 1024
    assert set(ergebnis["entfernt"]) == {
        "orakel-2026-05-01.db", "orakel-kw-2026-01.db", alt_migration.name}


def test_wochenstaende_werden_bei_null_vorher_entfernt(tmp_path):
    from orakel import sicherung as sicherung_modul

    db = _db(tmp_path)
    ordner = tmp_path / "backups"
    ordner.mkdir()
    woche = ordner / "orakel-kw-2026-20.db"
    woche.write_bytes(b"w" * 777)

    ergebnis = sicherung_modul.sichere(
        db, ordner, jetzt=datetime(2026, 5, 20, 12, tzinfo=timezone.utc),
        tage=3, wochen=0)

    assert not woche.exists()
    assert ergebnis["freigabe"]["wochenstaende"] == {
        "dateien": ["orakel-kw-2026-20.db"], "bytes": 777}
    assert ergebnis["freigegeben_bytes"] == 777


def test_freigabe_zaehlt_nichts_ohne_alte_bestaende(tmp_path):
    from orakel import sicherung as sicherung_modul

    db = _db(tmp_path)

    ergebnis = sicherung_modul.sichere(
        db, tmp_path / "backups",
        jetzt=datetime(2026, 5, 20, 12, tzinfo=timezone.utc))

    assert ergebnis["freigegeben_bytes"] == 0
    assert ergebnis["freigabe"] == {
        "tagesstaende": {"dateien": [], "bytes": 0},
        "wochenstaende": {"dateien": [], "bytes": 0},
        "migrationsbackups": {"dateien": [], "bytes": 0},
    }


def test_sicherung_ohne_datenbank_legt_keine_leere_datei_an(tmp_path):
    modul = _modul()

    with pytest.raises(FileNotFoundError):
        modul.sichere(tmp_path / "fehlt.db", tmp_path / "backups")

    assert not list((tmp_path / "backups").glob("*.db"))


def _main(monkeypatch, *argumente: str) -> int:
    monkeypatch.setattr(sys, "argv", ["pruefe_backup.py", *argumente])
    return _modul().main()


def test_cli_sichert_und_prueft(tmp_path, monkeypatch, capsys):
    db = _db(tmp_path)
    ordner = tmp_path / "backups"

    code = _main(monkeypatch, "--db", str(db), "--ordner", str(ordner),
                 "--tage", "3", "--wochen", "0")

    assert code == 0
    ausgabe = capsys.readouterr().out
    assert "Sicherung:" in ausgabe
    assert "integrity ok" in ausgabe
    assert list(ordner.glob("orakel-*.db"))

    code = _main(monkeypatch, "--db", str(db), "--ordner", str(ordner),
                 "--pruefen")

    assert code == 0
    assert "Restore-Probe:" in capsys.readouterr().out


def test_cli_meldet_fehlende_datenbank(tmp_path, monkeypatch, capsys):
    code = _main(monkeypatch, "--db", str(tmp_path / "fehlt.db"),
                 "--ordner", str(tmp_path / "backups"))

    assert code == 2
    assert "Datenbank fehlt" in capsys.readouterr().err


def test_cli_meldet_fehlende_sicherung(tmp_path, monkeypatch, capsys):
    db = _db(tmp_path)

    code = _main(monkeypatch, "--db", str(db),
                 "--ordner", str(tmp_path / "leer"), "--pruefen")

    assert code == 1
    assert "keine Sicherung" in capsys.readouterr().err


def test_cli_meldet_fehler_beim_sichern(tmp_path, monkeypatch, capsys):
    db = _db(tmp_path)
    blockiert = tmp_path / "blockiert"
    blockiert.write_text("kein Ordner", encoding="utf-8")

    code = _main(monkeypatch, "--db", str(db), "--ordner", str(blockiert))

    assert code == 1
    assert "FEHLER:" in capsys.readouterr().err
