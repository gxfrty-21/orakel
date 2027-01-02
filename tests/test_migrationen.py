"""Tests für die nummerierten Migrationen (Bereich 4.3)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from orakel.kern import migrationen

ALLE = [m.nummer for m in migrationen.dateien()]


def _tabellen(pfad: Path) -> set[str]:
    c = sqlite3.connect(pfad)
    try:
        return {r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        c.close()


def test_leere_datenbank_wendet_alle_migrationen_an(tmp_path):
    pfad = tmp_path / "leer.db"

    ergebnis = migrationen.anwenden(pfad)

    assert ergebnis["angewendet"] == ALLE
    assert migrationen.angewendet(pfad) == ALLE
    tabellen = _tabellen(pfad)
    assert {"kerzen", "artikel", "agent_profiles", "datenimporte",
            "schema_migrationen"} <= tabellen


def test_teilstand_auf_0003_wendet_nur_die_neuere_migration_an(tmp_path):
    """Eine DB auf Stand 0003 bekommt nur die danach hinzugekommene Migration."""
    ordner = tmp_path / "migrationen"
    ordner.mkdir()
    for quelle in migrationen.dateien():
        if quelle.nummer > 3:
            # Spaetere Migrationen (0004 und folgende) kaemen der selbst
            # angelegten 0004 in die Quere; der Ordner endet hier auf Stand 3.
            continue
        for datei in (quelle.hoch, quelle.runter):
            if datei is not None:
                (ordner / datei.name).write_bytes(datei.read_bytes())
    (ordner / "0004_nachtrag.sql").write_text(
        "CREATE TABLE nachtrag (id INTEGER);\n", encoding="utf-8")
    pfad = tmp_path / "stand3.db"

    erster = migrationen.anwenden(pfad, ordner=ordner, bis=3)

    assert erster["angewendet"] == [1, 2, 3]
    assert migrationen.angewendet(pfad) == [1, 2, 3]
    assert "nachtrag" not in _tabellen(pfad)

    zweiter = migrationen.anwenden(pfad, ordner=ordner)

    assert zweiter["angewendet"] == [4]
    assert migrationen.angewendet(pfad) == [1, 2, 3, 4]
    assert "nachtrag" in _tabellen(pfad)
    assert "agent_profiles" in _tabellen(pfad)


def test_fehlerhafte_migration_rollt_zurueck_und_laesst_die_db_unveraendert(tmp_path):
    ordner = tmp_path / "migrationen"
    ordner.mkdir()
    (ordner / "0001_ok.sql").write_text("CREATE TABLE a (id INTEGER);\n", encoding="utf-8")
    (ordner / "0002_kaputt.sql").write_text(
        "CREATE TABLE b (id INTEGER);\nCREATE TABLE oops (;\n", encoding="utf-8")
    pfad = tmp_path / "kaputt.db"

    with pytest.raises(migrationen.MigrationsFehler, match="0002_kaputt.sql"):
        migrationen.anwenden(pfad, ordner=ordner)

    assert migrationen.angewendet(pfad) == [1]
    tabellen = _tabellen(pfad)
    assert "a" in tabellen
    assert "b" not in tabellen, "Teil der fehlerhaften Migration blieb zurück"


def test_index_auf_fehlende_spalte_meldet_altes_schema_mit_export_hinweis(tmp_path):
    """Ein uralter Bestand ohne ``titel_hash`` scheitert klar, nicht kryptisch."""
    pfad = tmp_path / "uralt.db"
    c = sqlite3.connect(pfad)
    c.executescript("CREATE TABLE artikel (id INTEGER PRIMARY KEY, titel TEXT NOT NULL);")
    c.execute("INSERT INTO artikel (titel) VALUES ('Alter Artikel')")
    c.commit()
    c.close()

    with pytest.raises(migrationen.AltesSchemaFehler) as fehler:
        migrationen.anwenden(pfad)

    text = str(fehler.value)
    assert isinstance(fehler.value, migrationen.MigrationsFehler)
    assert "0001_basis.sql" in text
    assert "ix_artikel_hash" in text
    assert "artikel.titel_hash" in text
    assert "exportieren" in text and "importieren" in text
    assert "docs/MIGRATIONEN.md" in text
    assert "no such column: titel_hash" not in text

    assert migrationen.angewendet(pfad) == []
    c = sqlite3.connect(pfad)
    try:
        indizes = {r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='index'")}
        spalten = {r[1] for r in c.execute("PRAGMA table_info(artikel)")}
        zeilen = c.execute("SELECT COUNT(*) FROM artikel").fetchone()[0]
    finally:
        c.close()
    assert "ix_artikel_hash" not in indizes
    assert "titel_hash" not in spalten
    assert zeilen == 1
    assert list(tmp_path.glob("uralt.db.vor-migration-*.bak"))


def test_bestehende_datenbank_wird_vor_der_migration_gesichert(tmp_path):
    pfad = tmp_path / "bestand.db"
    migrationen.anwenden(pfad, bis=ALLE[1])
    c = sqlite3.connect(pfad)
    c.execute("INSERT INTO kerzen (symbol, zeitrahmen, ts, open, high, low, close, volume) "
              "VALUES ('EURUSD', 'M15', '2026-01-01 00:00:00', 1, 1, 1, 1, 1)")
    c.commit()
    c.close()

    ergebnis = migrationen.anwenden(pfad)

    assert ergebnis["angewendet"] == ALLE[2:]
    sicherung = Path(str(ergebnis["backup"]))
    assert sicherung.exists()
    kopie = sqlite3.connect(sicherung)
    try:
        assert kopie.execute("SELECT COUNT(*) FROM kerzen").fetchone()[0] == 1
    finally:
        kopie.close()


def test_downgrade_entfernt_die_migration_und_ihre_tabellen(tmp_path):
    pfad = tmp_path / "zurueck.db"
    migrationen.anwenden(pfad)

    ergebnis = migrationen.zurueckrollen(pfad, bis=ALLE[1])

    assert ergebnis["zurueckgerollt"] == sorted(ALLE[2:], reverse=True)
    assert migrationen.angewendet(pfad) == ALLE[:2]
    tabellen = _tabellen(pfad)
    assert "agent_profiles" in tabellen
    assert "kerzen" in tabellen
    c = sqlite3.connect(pfad)
    try:
        spalten = {r[1] for r in c.execute("PRAGMA table_info(artikel)")}
    finally:
        c.close()
    assert "prioritaet" not in spalten


def test_downgrade_ohne_hinterlegte_datei_bricht_vorher_ab(tmp_path):
    ordner = tmp_path / "migrationen"
    ordner.mkdir()
    (ordner / "0001_ohne_down.sql").write_text("CREATE TABLE a (id INTEGER);\n",
                                               encoding="utf-8")
    pfad = tmp_path / "ohne.db"
    migrationen.anwenden(pfad, ordner=ordner)

    with pytest.raises(migrationen.MigrationsFehler, match="Downgrade"):
        migrationen.zurueckrollen(pfad, ordner=ordner)

    assert migrationen.angewendet(pfad) == [1]
    assert "a" in _tabellen(pfad)


def test_bestandsdatenbank_ohne_historie_wird_durchmigriert(tmp_path):
    """Ein alter Bestand verliert keine Daten und erhält die fehlenden Spalten."""
    from orakel.kern.db import Facts

    pfad = tmp_path / "alt.db"
    migrationen.anwenden(pfad)
    Facts(pfad).artikel_speichern(
        "Testquelle", "nachrichten", "Alter Artikel", "https://example.com/alt",
        None, "Bestand", 0.9, ["EURUSD"], "hash-alt",
    )

    c = sqlite3.connect(pfad)
    c.execute("DROP TABLE schema_migrationen")
    for spalte in ("prioritaet", "prioritaet_grund", "erkannt"):
        c.execute(f"ALTER TABLE artikel DROP COLUMN {spalte}")
    c.execute("PRAGMA user_version = 1")
    c.commit()
    c.close()

    ergebnis = migrationen.anwenden(pfad)

    assert ergebnis["angewendet"] == ALLE
    assert ergebnis["backup"] is not None
    c = sqlite3.connect(pfad)
    try:
        spalten = {r[1] for r in c.execute("PRAGMA table_info(artikel)")}
        assert {"prioritaet", "prioritaet_grund", "erkannt"} <= spalten
        assert c.execute("SELECT COUNT(*) FROM artikel").fetchone()[0] == 1
    finally:
        c.close()


def test_serve_bricht_bei_altem_schema_mit_eigener_meldung_ab(tmp_path, monkeypatch, capsys):
    """Der App-Start endet mit eigener Meldung statt mit einem uvicorn-Traceback."""
    import argparse

    import uvicorn

    from orakel import __main__ as cli
    from orakel.config import Config

    pfad = tmp_path / "uralt.db"
    c = sqlite3.connect(pfad)
    c.executescript("CREATE TABLE artikel (id INTEGER PRIMARY KEY, titel TEXT NOT NULL);")
    c.execute("INSERT INTO artikel (titel) VALUES ('Alter Artikel')")
    c.commit()
    c.close()
    daten = {"basis": {
        "start_kapital": 100000.0, "waehrung": "USD", "zeitzone": "Europe/Zurich",
        "daten_ordner": str(tmp_path / "daten"), "vault_ordner": str(tmp_path / "vault"),
        "db_pfad": str(pfad), "datenquelle": "synthetisch", "bars_pro_jahr": 24960,
    }}
    cfg = Config(daten, tmp_path / "config.toml")
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    gestartet: list[object] = []
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: gestartet.append(a))

    args = argparse.Namespace(config=str(cfg.pfad), host="127.0.0.1", port=8000, takt=False)
    code = cli.cmd_serve(args)
    ausgabe = capsys.readouterr().err

    assert code == 2
    assert gestartet == []          # kein Serverstart auf einem alten Bestand
    assert "Traceback" not in ausgabe and 'File "' not in ausgabe
    zeilen = [z for z in ausgabe.splitlines() if z.strip()]
    assert len(zeilen) == 5
    assert all(z.startswith("orakel: ") for z in zeilen)
    assert "älteres Schema" in ausgabe
    assert "0001_basis.sql" in ausgabe
    assert "ix_artikel_hash" in ausgabe and "artikel.titel_hash" in ausgabe
    assert "zurückgerollt" in ausgabe
    assert "vor-migration-" in ausgabe          # konkrete Sicherungsdatei
    assert "docs/MIGRATIONEN.md" in ausgabe
    assert list(tmp_path.glob("uralt.db.vor-migration-*.bak"))


@pytest.mark.parametrize("befehl", ["cmd_daten", "cmd_pruefen", "cmd_konferenz",
                                   "cmd_unternehmen"])
def test_jeder_befehl_meldet_alten_bestand(tmp_path, monkeypatch, capsys, befehl):
    """Auch die anderen Startwege enden mit der klaren Meldung, nicht im Traceback."""
    import argparse

    from orakel import __main__ as cli
    from orakel import pipeline
    from orakel.config import Config

    pfad = tmp_path / "uralt.db"
    c = sqlite3.connect(pfad)
    c.executescript("CREATE TABLE artikel (id INTEGER PRIMARY KEY, titel TEXT NOT NULL);")
    c.commit()
    c.close()
    daten = {"basis": {
        "start_kapital": 100000.0, "waehrung": "USD", "zeitzone": "Europe/Zurich",
        "daten_ordner": str(tmp_path / "daten"), "vault_ordner": str(tmp_path / "vault"),
        "db_pfad": str(pfad), "datenquelle": "synthetisch", "bars_pro_jahr": 24960,
    }}
    cfg = Config(daten, tmp_path / "config.toml")
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)

    def nie(*_a, **_k):
        raise AssertionError("Ablauf lief trotz altem Bestand")

    monkeypatch.setattr(pipeline, "lauf", nie)
    args = argparse.Namespace(config=str(cfg.pfad))

    code = getattr(cli, befehl)(args)
    ausgabe = capsys.readouterr().err

    assert code == 2
    assert "älteres Schema" in ausgabe
    assert "docs/MIGRATIONEN.md" in ausgabe
    assert "Traceback" not in ausgabe


def test_datenimporte_werden_nach_position_margin_nachgezogen(tmp_path):
    """Nummer 6 ist auf dem Zielhost «position_margin»; 0008 legt die Tabelle nach."""
    pfad = tmp_path / "host.db"
    c = sqlite3.connect(pfad)
    c.executescript(migrationen.SCHEMA_TABELLE_SQL)
    c.executemany(
        "INSERT INTO schema_migrationen (nummer, name, angewendet_am) VALUES (?, ?, ?)",
        [(nummer, "position_margin" if nummer == 6 else f"alt_{nummer}",
          "2026-11-20T15:11:14+00:00") for nummer in range(1, 8)],
    )
    c.execute("CREATE TABLE positionen (id INTEGER PRIMARY KEY)")
    c.commit()
    c.close()

    # Bis 8 begrenzt: Diese Prüfung gilt dem Nachtrag 0008, nicht späteren Nummern.
    erster = migrationen.anwenden(pfad, bis=8)

    assert erster["angewendet"] == [8]
    assert erster["backup"] is not None
    assert "datenimporte" in _tabellen(pfad)
    c = sqlite3.connect(pfad)
    try:
        indizes = {r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='index'")}
        spalten = {r[1] for r in c.execute("PRAGMA table_info(datenimporte)")}
    finally:
        c.close()
    assert {"ux_datenimporte_quelle", "ix_datenimporte_zeit"} <= indizes
    assert {"sha256", "symbol", "zeitrahmen", "zeitzone", "versatz",
            "kerzen", "importiert_am"} <= spalten

    zweiter = migrationen.anwenden(pfad, bis=8)

    assert zweiter["angewendet"] == []
    assert migrationen.angewendet(pfad) == list(range(1, 8)) + [8]


def test_nachgezogene_migration_laesst_vorhandene_importe_unveraendert(tmp_path):
    """Wo das Register schon existiert, bleiben Zeilen und Indizes unberührt."""
    pfad = tmp_path / "bestand.db"
    migrationen.anwenden(pfad, bis=7)
    c = sqlite3.connect(pfad)
    c.execute(
        "INSERT INTO datenimporte (sha256,datei,symbol,zeitrahmen,zeitzone,"
        "versatz,kerzen,von,bis,importiert_am) VALUES "
        "('abc','EURUSD_M15.csv','EURUSD','M15','','',96,'2026-01-01 00:00:00',"
        "'2026-01-02 00:00:00','2026-01-02T00:00:00+00:00')"
    )
    c.commit()
    c.close()

    ergebnis = migrationen.anwenden(pfad, bis=8)

    assert ergebnis["angewendet"] == [8]
    c = sqlite3.connect(pfad)
    try:
        zeilen = c.execute(
            "SELECT COUNT(*), MIN(symbol), MIN(kerzen) FROM datenimporte").fetchone()
        indizes = {r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='index'")}
    finally:
        c.close()
    assert tuple(zeilen) == (1, "EURUSD", 96)
    assert {"ux_datenimporte_quelle", "ix_datenimporte_zeit"} <= indizes


def test_nachgezogenes_register_nimmt_einen_csv_import_auf(tmp_path):
    """Nach 0008 bucht ein echter CSV-Import seine Prüfsumme in ``datenimporte``."""
    from orakel.kern.db import Facts
    from orakel.kern.datenimport import importiere_datei

    pfad = tmp_path / "host.db"
    migrationen.anwenden(pfad, bis=7)
    c = sqlite3.connect(pfad)
    # Zielhost-Zustand: Nummer 6 ist als «position_margin» verbucht, und die
    # Tabelle aus 0006 hat es dort nie gegeben.
    c.execute("UPDATE schema_migrationen SET name='position_margin' WHERE nummer=6")
    c.execute("DROP TABLE datenimporte")
    c.commit()
    c.close()
    assert "datenimporte" not in _tabellen(pfad)

    # Der Startpfad der Anwendung öffnet Facts und wendet die offene 0008 an.
    db = Facts(pfad)
    assert "datenimporte" in _tabellen(pfad)

    csv = tmp_path / "EURUSD_M15.csv"
    csv.write_text(
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\n"
        "2025.01.02\t09:00:00\t1.03500\t1.03600\t1.03400\t1.03550\t120\n"
        "2025.01.02\t09:15:00\t1.03550\t1.03700\t1.03500\t1.03650\t140\n"
        "2025.01.02\t09:30:00\t1.03650\t1.03800\t1.03600\t1.03750\t90\n",
        encoding="utf-8",
    )
    daten_cfg = {"max_alter_tage": 5, "max_kurs_alter_stunden_m15": 4}

    ergebnis = importiere_datei(db, csv, "EURUSD", "M15", daten_cfg=daten_cfg)

    assert ergebnis.uebersprungen is False
    assert ergebnis.kerzen == 3
    assert len(db.kerzen("EURUSD", "M15")) == 3
    eintraege = db.datenimporte()
    assert len(eintraege) == 1
    eintrag = eintraege[0]
    assert eintrag["datei"] == "EURUSD_M15.csv"
    assert eintrag["symbol"] == "EURUSD"
    assert eintrag["zeitrahmen"] == "M15"
    assert eintrag["kerzen"] == 3
    assert eintrag["sha256"] == ergebnis.sha256

    # Derselbe Inhalt wird über die Prüfsumme erkannt und nicht doppelt gebucht.
    wiederholung = importiere_datei(db, csv, "EURUSD", "M15", daten_cfg=daten_cfg)

    assert wiederholung.uebersprungen is True
    assert len(db.datenimporte()) == 1


def test_alte_migrationsbackups_werden_auf_die_neueste_begrenzt(tmp_path):
    pfad = tmp_path / "bestand.db"
    migrationen.anwenden(pfad, bis=1)
    alt = [
        tmp_path / "bestand.db.vor-migration-20260101-010101.bak",
        tmp_path / "bestand.db.vor-migration-20260102-010101.bak",
    ]
    neben = [Path(f"{alt[0]}-wal"), Path(f"{alt[0]}-shm")]
    fremd = tmp_path / "bestand.db.vor-migration-notiz.bak"
    for datei in (*alt, *neben, fremd):
        datei.write_bytes(b"alt")
    jetzt = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    ergebnis = migrationen.anwenden(pfad, bis=2, jetzt=jetzt)

    neueste = Path(str(ergebnis["backup"]))
    assert neueste.name == "bestand.db.vor-migration-20261216-120000.bak"
    assert neueste.exists()
    assert not any(datei.exists() for datei in (*alt, *neben))
    assert fremd.exists() and pfad.exists()
    assert migrationen.angewendet(pfad) == [1, 2]

    # Auch ein Lauf ohne offene Migration räumt weitere Altbestände auf.
    weiterer_alt = tmp_path / "bestand.db.vor-migration-20250101-000000.bak"
    weiterer_alt.write_bytes(b"alt")
    migrationen.anwenden(pfad, bis=2, jetzt=jetzt)
    assert not weiterer_alt.exists()
    assert neueste.exists() and fremd.exists()


def test_rueckrollen_begrenzt_migrationsbackups_ebenfalls(tmp_path):
    pfad = tmp_path / "zurueck.db"
    migrationen.anwenden(pfad, bis=3)
    alt = tmp_path / "zurueck.db.vor-migration-20260101-000000.bak"
    alt.write_bytes(b"alt")
    jetzt = datetime(2026, 12, 16, 13, 0, 0, tzinfo=timezone.utc)

    ergebnis = migrationen.zurueckrollen(pfad, bis=2, jetzt=jetzt)

    sicherung = Path(str(ergebnis["backup"]))
    assert sicherung.name == "zurueck.db.vor-migration-20261216-130000.bak"
    assert sicherung.exists()
    assert not alt.exists()


def test_fehlgeschlagene_migration_laesst_backups_stehen(tmp_path):
    ordner = tmp_path / "migrationen"
    ordner.mkdir()
    (ordner / "0001_ok.sql").write_text(
        "CREATE TABLE a (id INTEGER);\n", encoding="utf-8")
    (ordner / "0002_kaputt.sql").write_text(
        "CREATE TABLE b (id INTEGER);\nCREATE TABLE oops (;\n", encoding="utf-8")
    pfad = tmp_path / "kaputt.db"
    migrationen.anwenden(pfad, ordner=ordner, bis=1)
    alt = tmp_path / "kaputt.db.vor-migration-20260101-000000.bak"
    alt.write_bytes(b"alt")
    jetzt = datetime(2026, 12, 16, 14, 0, 0, tzinfo=timezone.utc)

    with pytest.raises(migrationen.MigrationsFehler, match="0002_kaputt.sql"):
        migrationen.anwenden(pfad, ordner=ordner, jetzt=jetzt)

    assert alt.exists()
    assert (tmp_path / "kaputt.db.vor-migration-20261216-140000.bak").exists()
    assert migrationen.angewendet(pfad) == [1]


def test_junge_migrationsbackups_bleiben_in_der_gnadenfrist(tmp_path):
    pfad = tmp_path / "bestand.db"
    migrationen.anwenden(pfad, bis=1)
    jung = [
        tmp_path / "bestand.db.vor-migration-20261214-010101.bak",
        tmp_path / "bestand.db.vor-migration-20261215-010101.bak",
    ]
    for datei in jung:
        datei.write_bytes(b"jung")
    jetzt = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    ergebnis = migrationen.anwenden(pfad, bis=2, jetzt=jetzt)

    neueste = Path(str(ergebnis["backup"]))
    assert neueste.name == "bestand.db.vor-migration-20261216-120000.bak"
    assert all(datei.exists() for datei in jung)
    assert ergebnis["backups_entfernt"] == []

    # Erst nach Ablauf der Gnadenfrist werden die alten Stände entfernt; das
    # neueste Backup bleibt auch dann stehen.
    spaeter = jetzt + timedelta(days=7)
    ergebnis_spaeter = migrationen.anwenden(pfad, bis=2, jetzt=spaeter)

    assert not any(datei.exists() for datei in jung)
    assert neueste.exists()
    assert set(ergebnis_spaeter["backups_entfernt"]) == {d.name for d in jung}
    assert ergebnis_spaeter["freigegeben_bytes"] == sum(
        len(b"jung") for _ in jung)


def test_raeume_alte_backups_fuer_die_taegliche_sicherung(tmp_path):
    pfad = tmp_path / "bestand.db"
    migrationen.anwenden(pfad, bis=1)
    alt = tmp_path / "bestand.db.vor-migration-20260101-000000.bak"
    neu = tmp_path / "bestand.db.vor-migration-20261215-000000.bak"
    alt.write_bytes(b"x" * 100)
    neu.write_bytes(b"y" * 50)
    jetzt = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    ergebnis = migrationen.raeume_alte_backups(pfad, jetzt)

    assert not alt.exists()
    assert neu.exists()
    assert ergebnis == {"dateien": [alt.name], "bytes": 100}


def test_loeschfehler_beim_aufraeumen_bricht_migration_nicht_ab(
    tmp_path, monkeypatch, caplog,
):
    pfad = tmp_path / "bestand.db"
    migrationen.anwenden(pfad, bis=1)
    alt = tmp_path / "bestand.db.vor-migration-20250101-000000.bak"
    alt.write_bytes(b"alt")
    jetzt = datetime(2026, 12, 16, 15, 0, 0, tzinfo=timezone.utc)
    original_unlink = Path.unlink

    def blockiert(datei: Path, *args, **kwargs):
        if datei == alt:
            raise PermissionError("Test: gesperrt")
        return original_unlink(datei, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", blockiert)

    ergebnis = migrationen.anwenden(pfad, bis=2, jetzt=jetzt)

    assert Path(str(ergebnis["backup"])).exists()
    assert alt.exists()
    assert migrationen.angewendet(pfad) == [1, 2]
    assert any("konnte nicht entfernt werden" in r.message for r in caplog.records)
