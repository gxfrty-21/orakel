"""CLI-Prüfung des Prüfpasses: bestanden, Abweichung, Altbestand, fehlende ID."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from orakel import __main__ as cli
from orakel.evidenz import (
    Pruefpass, config_hash, config_hash_fuer_lauf, fingerabdruck_aus_df,
    strategie_version,
)
from orakel.kern.db import Facts
from orakel.kern.strategies import strategien

COMMIT = "a" * 40


def _anlegen(cfg, kerzen) -> tuple[int, Facts]:
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    strategie = strategien(cfg)["donchian"]
    pruefpass = Pruefpass.aus_teilen(
        fingerabdruck_aus_df(kerzen, "TEST", "M15"),
        config_hash_fuer_lauf(cfg), COMMIT, strategie_version(strategie),
    ).als_dict()
    vid = db.validierung_speichern(
        "TEST", "donchian", "donchian|lookback=20", {"lookback": 20},
        "abgelehnt", "Testkandidat",
        {"zeitrahmen": "M15", "out_of_sample": {"profit_factor": 1.1}, "gruende": []},
        lauf="L1", pruefpass=pruefpass,
    )
    return vid, db


def _aufruf(monkeypatch, cfg, vid: int, *zusatz: str) -> int:
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    monkeypatch.setattr("orakel.evidenz.code_commit", lambda: COMMIT)
    return cli.main(["validierung", "--pruefen", str(vid),
                     "--db", str(cfg.db_pfad), *zusatz])


def test_pruefpass_bestaetigt_unveraenderte_daten(cfg, kerzen, monkeypatch, capsys):
    vid, _db = _anlegen(cfg, kerzen)

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Ergebnis: bestanden" in ausgabe
    assert "Datenbasis ist unverändert" in ausgabe
    assert "Konfiguration und Commit stimmen ebenfalls überein" in ausgabe


def test_pruefpass_meldet_geaenderte_kerze(cfg, kerzen, monkeypatch, capsys):
    vid, db = _anlegen(cfg, kerzen)
    with db.conn() as c:
        c.execute(
            "UPDATE kerzen SET close = close + 0.01"
            " WHERE symbol='TEST' AND zeitrahmen='M15'"
            " AND ts = (SELECT MIN(ts) FROM kerzen"
            "           WHERE symbol='TEST' AND zeitrahmen='M15')"
        )

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 1
    assert "NICHT bestanden" in ausgabe
    assert "Datenfingerabdruck weicht ab" in ausgabe


def test_pruefpass_meldet_geloeschte_kerze(cfg, kerzen, monkeypatch, capsys):
    vid, db = _anlegen(cfg, kerzen)
    with db.conn() as c:
        c.execute(
            "DELETE FROM kerzen WHERE symbol='TEST' AND zeitrahmen='M15'"
            " AND ts = (SELECT MIN(ts) FROM kerzen"
            "           WHERE symbol='TEST' AND zeitrahmen='M15')"
        )

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 1
    assert "NICHT bestanden" in ausgabe
    assert "Kerzenzahl weicht ab" in ausgabe


def test_pruefpass_meldet_verschobenen_zeitraum(cfg, kerzen, monkeypatch, capsys):
    vid, db = _anlegen(cfg, kerzen)
    with db.conn() as c:
        c.execute(
            "UPDATE validierungen SET daten_bis=("
            "SELECT substr(MIN(ts),1,19) FROM kerzen"
            " WHERE symbol='TEST' AND zeitrahmen='M15') WHERE id=?", (vid,)
        )

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 1
    assert "Kerzenzahl weicht ab" in ausgabe


def test_cli_aendert_die_datenbank_nicht(cfg, kerzen, monkeypatch, capsys):
    vid, _db = _anlegen(cfg, kerzen)
    pfad = Path(cfg.db_pfad)
    vorher = hashlib.sha256(pfad.read_bytes()).hexdigest()

    code = _aufruf(monkeypatch, cfg, vid)

    assert code == 0
    assert hashlib.sha256(pfad.read_bytes()).hexdigest() == vorher
    assert not list(pfad.parent.glob("*.vor-migration-*"))


def test_cli_migriert_eine_alte_datenbank_nicht(cfg, monkeypatch, capsys):
    pfad = Path(cfg.db_pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    verbindung = sqlite3.connect(pfad)
    try:
        verbindung.execute(
            "CREATE TABLE validierungen (id INTEGER PRIMARY KEY, erstellt TEXT,"
            " lauf TEXT, symbol TEXT, strategie TEXT, schluessel TEXT,"
            " parameter TEXT, urteil TEXT, beschreibung TEXT, bericht TEXT)"
        )
        verbindung.execute(
            "INSERT INTO validierungen(erstellt,lauf,symbol,strategie,schluessel,"
            "parameter,urteil,beschreibung,bericht) VALUES"
            " ('2026-01-01T00:00:00+00:00','L1','TEST','donchian','s','{}',"
            "'abgelehnt','Altbestand','{\"zeitrahmen\":\"M15\"}')"
        )
        verbindung.commit()
    finally:
        verbindung.close()
    vorher = hashlib.sha256(pfad.read_bytes()).hexdigest()

    code = _aufruf(monkeypatch, cfg, 1)

    ausgabe = capsys.readouterr().out
    assert code == 1
    assert "Prüfpass fehlt" in ausgabe
    assert hashlib.sha256(pfad.read_bytes()).hexdigest() == vorher
    assert not list(pfad.parent.glob("*.vor-migration-*"))
    verbindung = sqlite3.connect(pfad)
    try:
        spalten = [zeile[1] for zeile in verbindung.execute(
            "PRAGMA table_info(validierungen)")]
    finally:
        verbindung.close()
    assert spalten == ["id", "erstellt", "lauf", "symbol", "strategie",
                       "schluessel", "parameter", "urteil", "beschreibung", "bericht"]


def test_pruefpass_meldet_fehlenden_altbestand(cfg, kerzen, monkeypatch, capsys):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df("TEST", "M15", kerzen)
    with db.conn() as c:
        c.execute(
            "INSERT INTO validierungen(erstellt,lauf,symbol,strategie,schluessel,"
            "parameter,urteil,beschreibung,bericht) VALUES"
            " ('2026-12-07T00:00:00+00:00','L1','TEST','donchian','s','{}',"
            "'abgelehnt','Altbestand','{\"zeitrahmen\":\"M15\"}')"
        )
        vid = int(c.execute("SELECT last_insert_rowid()").fetchone()[0])

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 1
    assert "Prüfpass fehlt" in ausgabe


def test_pruefpass_meldet_unbekannte_id(cfg, kerzen, monkeypatch, capsys):
    _anlegen(cfg, kerzen)

    code = _aufruf(monkeypatch, cfg, 999999)

    ausgabe = capsys.readouterr().err
    assert code == 2
    assert "nicht gefunden" in ausgabe


def test_cli_vergleicht_den_config_hash_des_richters(cfg, kerzen, monkeypatch, capsys):
    cfg._d["basis"]["richter_zeitrahmen"] = "H1"
    vid, db = _anlegen(cfg, kerzen)
    assert config_hash_fuer_lauf(cfg) != config_hash(cfg)
    with db.conn() as c:
        c.execute("UPDATE validierungen SET config_hash=? WHERE id=?",
                  (config_hash_fuer_lauf(cfg), vid))

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Konfiguration und Commit stimmen ebenfalls überein" in ausgabe


def test_pruefpass_json_ist_maschinenlesbar(cfg, kerzen, monkeypatch, capsys):
    vid, _db = _anlegen(cfg, kerzen)

    code = _aufruf(monkeypatch, cfg, vid, "--json")

    ausgabe = capsys.readouterr().out
    daten = json.loads(ausgabe)
    assert code == 0
    assert daten["schema"] == "orakel-pruefpass.v1"
    assert daten["bestanden"] is True
    assert daten["gespeichert"]["kerzen"] == len(kerzen)
    assert daten["nachgerechnet"]["daten_fingerabdruck"] == \
        daten["gespeichert"]["daten_fingerabdruck"]


def test_pruefpass_liest_zeitstempel_mit_zeitzonen_offset(
        cfg, kerzen, monkeypatch, capsys):
    """+01:00 benennt denselben Zeitpunkt wie UTC; er muss bestanden werden."""
    vid, db = _anlegen(cfg, kerzen)
    with db.conn() as c:
        c.execute(
            "UPDATE kerzen SET ts = strftime('%Y-%m-%d %H:%M:%S',"
            " datetime(ts, '+1 hour')) || '+01:00'"
            " WHERE symbol='TEST' AND zeitrahmen='M15'"
        )

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Ergebnis: bestanden" in ausgabe
    assert "Keine Kerzen" not in ausgabe


def test_pruefpass_liest_zeitstempel_mit_utc_suffix(
        cfg, kerzen, monkeypatch, capsys):
    """Ein Format, das SQLite nicht parst, darf keine Kerzen verschlucken."""
    vid, db = _anlegen(cfg, kerzen)
    with db.conn() as c:
        c.execute(
            "UPDATE kerzen SET ts = strftime('%Y-%m-%d %H:%M:%S', ts) || ' UTC'"
            " WHERE symbol='TEST' AND zeitrahmen='M15'"
        )

    code = _aufruf(monkeypatch, cfg, vid)

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Ergebnis: bestanden" in ausgabe
    assert "Keine Kerzen" not in ausgabe


def test_unlesbarer_zeitstempel_meldet_exit_2(cfg, kerzen, monkeypatch, capsys):
    """Ein kaputter Zeitstempel endet als Lesefehler, nicht als Traceback."""
    vid, db = _anlegen(cfg, kerzen)
    with db.conn() as c:
        c.execute(
            "UPDATE kerzen SET ts = strftime('%Y-%m-%d %H:%M:%S', ts) || ' Mars'"
            " WHERE symbol='TEST' AND zeitrahmen='M15'"
        )

    code = _aufruf(monkeypatch, cfg, vid)

    fehler = capsys.readouterr().err
    assert code == 2
    assert "nicht lesbar" in fehler
    assert "Traceback" not in fehler


def test_fehlende_konfiguration_meldet_exit_2(tmp_path, capsys):
    code = cli.main([
        "validierung", "--pruefen", "1",
        "--db", str(tmp_path / "fehlt.db"),
        "--config", str(tmp_path / "fehlt.toml"),
    ])

    fehler = capsys.readouterr().err
    assert code == 2
    assert "Konfiguration nicht lesbar" in fehler
    assert "Traceback" not in fehler
