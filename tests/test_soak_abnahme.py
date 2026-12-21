from __future__ import annotations

import argparse
import importlib.util
import json
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from orakel.config import load_config

ROOT = Path(__file__).resolve().parents[1]


def _modul(name: str, datei: Path):
    spec = importlib.util.spec_from_file_location(name, datei)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _health(ts_epoch: float, paper_tick: str) -> dict:
    return {
        "ts_epoch": ts_epoch,
        "ok": True,
        "daten": {
            "commit": "test-commit",
            "paper_tick": paper_tick,
            "betrieb": {"status": "laeuft", "db_mb": 10.0, "rss_mb": 100.0},
        },
    }


def _tief(company: dict, backup: dict) -> dict:
    return {
        "takt": {"status": "laeuft", "letzter": "2026-11-15T00:00:00+00:00"},
        "ressourcen": {
            "db_mb": 10.0,
            "rss_mb": 100.0,
            "freier_speicher_mb": 1000.0,
            "limits": {"max_db_mb": 512.0, "max_rss_mb": 768.0},
        },
        "jobs": [{"name": "paper", "fehlschluesse": 0, "backoff_sekunden": 0}],
        "letzte_laeufe": [{"status": "ok"}],
        "company": company,
        "backup": backup,
    }


def _schreibe_messreihe(tmp_path: Path, company: dict, backup: dict) -> Path:
    health = [
        _health(0, "2026-11-15T00:00:00+00:00"),
        _health(86400, "2026-11-16T00:00:00+00:00"),
    ]
    deep = [
        {"ok": True, "daten": _tief(company, backup)},
    ]
    (tmp_path / "health.jsonl").write_text(
        "\n".join(json.dumps(z) for z in health) + "\n", encoding="utf-8"
    )
    (tmp_path / "betrieb.jsonl").write_text(
        "\n".join(json.dumps(z) for z in deep) + "\n", encoding="utf-8"
    )
    return tmp_path


def _schreibe(health: list[dict], deep: list[dict], tmp_path: Path) -> Path:
    (tmp_path / "health.jsonl").write_text(
        "\n".join(json.dumps(z) for z in health) + "\n", encoding="utf-8"
    )
    (tmp_path / "betrieb.jsonl").write_text(
        "\n".join(json.dumps(z) for z in deep) + "\n", encoding="utf-8"
    )
    return tmp_path


def _kriterien(daten: dict) -> dict[str, dict]:
    return {k["name"]: k for k in daten["kriterien"]}


def test_echter_soak_prueft_audit_queue_und_backup(tmp_path):
    modul = _modul("soak_abnahme_test", ROOT / "scripts" / "soak_abnahme.py")
    ordner = _schreibe_messreihe(
        tmp_path,
        company={
            "audit_ok": True,
            "queue_offen": 0,
            "queue_alter_max_s": None,
            "dead_letter": 0,
            "blocked": 0,
            "fehler": None,
        },
        backup={
            "ok": True,
            "integrity": "ok",
            "restore_ok": True,
            "alter_s": 60.0,
        },
    )
    daten = modul._echter_soak(ordner)
    kriterien = _kriterien(daten)

    assert kriterien["Audit-Kette"]["bestanden"] is True
    assert kriterien["Company-Queue"]["bestanden"] is True
    assert kriterien["Backup-Restore"]["bestanden"] is True
    assert daten["metriken"]["audit_ok"] is True
    assert daten["metriken"]["queue_offen"] == 0
    assert daten["metriken"]["queue_dead_letter"] == 0
    assert daten["metriken"]["backup_restore_ok"] is True
    assert daten["metriken"]["db_wachstum_mb"] == 0.0


def test_echter_soak_meldet_fehlendes_backup_und_queue_problem(tmp_path):
    modul = _modul("soak_abnahme_fehler_test", ROOT / "scripts" / "soak_abnahme.py")
    ordner = _schreibe_messreihe(
        tmp_path,
        company={
            "audit_ok": True,
            "queue_offen": 2,
            "queue_alter_max_s": 7200.0,
            "dead_letter": 1,
            "blocked": 1,
            "fehler": None,
        },
        backup={"ok": False, "integrity": None, "restore_ok": False,
                "alter_s": None, "fehler": "kein SQLite-Backup gefunden"},
    )
    daten = modul._echter_soak(ordner)
    kriterien = _kriterien(daten)

    assert kriterien["Audit-Kette"]["bestanden"] is True
    assert kriterien["Company-Queue"]["bestanden"] is False
    assert kriterien["Backup-Restore"]["bestanden"] is False
    assert daten["metriken"]["queue_offen"] == 2


def test_monitor_zusammenfassung_zeigt_company_queue(tmp_path):
    monitor = _modul("soak_monitor_test", ROOT / "scripts" / "soak_monitor.py")
    jetzt = datetime(2026, 11, 15, tzinfo=timezone.utc)
    deep = [{
        "ok": True,
        "daten": {
            "company": {
                "queue_offen": 2,
                "queue_alter_max_s": 7200.0,
                "dead_letter": 1,
                "blocked": 1,
                "fehler": None,
            },
            "jobs": [],
        },
    }]

    text = monitor._markdown_zusammenfassung(jetzt, jetzt, [], deep, tmp_path)

    assert "## Company-Queue" in text
    assert "Offene Tasks (max.): `2`" in text
    assert "Dead-Letter (max.): `1`" in text
    assert "Max. Alter offener Tasks: `7200.0 s`" in text
    assert "1 Dead-Letter-Task(s)" in text


def test_backup_probe_erkennt_beschaedigtes_backup(tmp_path):
    probe = _modul("soak_probe_kaputt_test", ROOT / "scripts" / "soak_probe.py")
    datei = tmp_path / "orakel-2026-11-15.db"
    datei.write_bytes(b"kein gueltiges SQLite-Backup")

    ergebnis = probe._backup(tmp_path)

    assert ergebnis["ok"] is False
    assert ergebnis["restore_ok"] is False
    assert ergebnis["integrity"] is None
    assert ergebnis["tabellen"] == {}
    assert "Restore-Probe fehlgeschlagen" in ergebnis["fehler"]
    assert ergebnis["pfad"] == str(datei)


def test_backup_probe_restauriert_kopie_und_prueft_integritaet(tmp_path):
    probe = _modul("soak_probe_test", ROOT / "scripts" / "soak_probe.py")
    quelle = tmp_path / "orakel-2026-11-15.db"
    con = sqlite3.connect(quelle)
    try:
        con.execute("CREATE TABLE artikel (id INTEGER PRIMARY KEY, titel TEXT)")
        con.execute("INSERT INTO artikel (titel) VALUES ('Test')")
        con.commit()
    finally:
        con.close()

    ergebnis = probe._backup(tmp_path)

    assert ergebnis["ok"] is True
    assert ergebnis["integrity"] == "ok"
    assert ergebnis["restore_ok"] is True
    assert ergebnis["tabellen"] == {"artikel": 1}


_COMPANY = {
    "audit_ok": True,
    "queue_offen": 0,
    "queue_alter_max_s": None,
    "dead_letter": 0,
    "blocked": 0,
    "fehler": None,
}
_BACKUP = {"ok": True, "integrity": "ok", "restore_ok": True, "alter_s": 60.0}


def _gesunde_health() -> list[dict]:
    return [
        _health(0, "2026-11-15T00:00:00+00:00"),
        _health(86400, "2026-11-16T00:00:00+00:00"),
    ]


def _gesunde_tiefe() -> dict:
    return {"ok": True, "daten": _tief(_COMPANY, _BACKUP)}


def test_echter_soak_verlangt_mindestens_140_tiefen_samples(tmp_path):
    modul = _modul("soak_abnahme_tiefen_test", ROOT / "scripts" / "soak_abnahme.py")
    deep = [_gesunde_tiefe() for _ in range(139)]
    _schreibe(_gesunde_health(), deep, tmp_path)

    kriterien = _kriterien(modul._echter_soak(tmp_path))
    assert kriterien["Tiefen-Samples"]["bestanden"] is False

    deep.append(_gesunde_tiefe())
    _schreibe(_gesunde_health(), deep, tmp_path)
    kriterien = _kriterien(modul._echter_soak(tmp_path))
    assert kriterien["Tiefen-Samples"]["bestanden"] is True


def test_echter_soak_verlangt_commit_in_jedem_health_sample(tmp_path):
    modul = _modul("soak_abnahme_commit_test", ROOT / "scripts" / "soak_abnahme.py")
    health = _gesunde_health()
    health[1]["daten"].pop("commit")
    _schreibe(health, [_gesunde_tiefe() for _ in range(140)], tmp_path)

    daten = modul._echter_soak(tmp_path)
    kriterien = _kriterien(daten)

    assert kriterien["Commit stabil"]["bestanden"] is False
    assert daten["metriken"]["commit_fehlende"] == 1


def test_echter_soak_dedupliziert_spider_laeufe(tmp_path):
    modul = _modul("soak_abnahme_spider_test", ROOT / "scripts" / "soak_abnahme.py")
    deep = []
    for _ in range(3):
        daten = _tief(_COMPANY, _BACKUP)
        daten["jobs"] = [{"name": "spider", "fehlschluesse": 0, "backoff_sekunden": 0}]
        daten["letzte_laeufe"] = [{"job": "spider", "id": 7, "status": "ok"}]
        deep.append({"ok": True, "daten": daten})
    _schreibe(_gesunde_health(), deep, tmp_path)

    daten = modul._echter_soak(tmp_path)
    kriterien = _kriterien(daten)
    assert daten["metriken"]["spider_ok"] == 1
    assert kriterien["Spider-Läufe"]["bestanden"] is False

    deep = []
    for ident in range(3):
        daten = _tief(_COMPANY, _BACKUP)
        daten["jobs"] = [{"name": "spider", "fehlschluesse": 0, "backoff_sekunden": 0}]
        daten["letzte_laeufe"] = [{"job": "spider", "id": ident, "status": "ok"}]
        deep.append({"ok": True, "daten": daten})
    _schreibe(_gesunde_health(), deep, tmp_path)
    daten = modul._echter_soak(tmp_path)
    assert daten["metriken"]["spider_ok"] == 3
    assert _kriterien(daten)["Spider-Läufe"]["bestanden"] is True


def test_monitor_wiederholt_ein_fehlgeschlagenes_tiefen_sample(monkeypatch):
    monitor = _modul("soak_monitor_retry_test", ROOT / "scripts" / "soak_monitor.py")
    aufrufe = iter([
        {"ok": False, "fehler": "SSH weg"},
        {"ok": True, "daten": {"takt": {"status": "laeuft"}}},
    ])
    monkeypatch.setattr(monitor, "deep_holen", lambda timeout: next(aufrufe))
    monkeypatch.setattr(monitor, "DEEP_RETRY_SEKUNDEN", 0)
    monitor.STOP.clear()

    ergebnis = monitor.deep_holen_mit_wiederholung(1.0)

    assert ergebnis["ok"] is True
    assert ergebnis["versuche"] == 2
    assert "SSH weg" in ergebnis["erster_fehler"]


@pytest.mark.parametrize("datei", ["monitor-status.json", "health.jsonl"])
def test_monitor_lehnt_abgeschlossenes_ausgabeverzeichnis_ab(tmp_path, datei):
    monitor = _modul("soak_monitor_ausgabe_test", ROOT / "scripts" / "soak_monitor.py")
    (tmp_path / datei).write_text("{}", encoding="utf-8")
    parser = argparse.ArgumentParser()

    with pytest.raises(SystemExit) as fehler:
        monitor._pruefe_ausgabe(tmp_path, parser)

    assert fehler.value.code == 2


@pytest.mark.parametrize(
    ("sample", "fehler"),
    [
        ({"ok": False, "fehler": "Railway-SSH rc=1: Unauthorized", "versuche": 2},
         "Unauthorized"),
        ({"ok": True, "daten": ["kein", "objekt"], "versuche": 1},
         "JSON-Objekt"),
    ],
)
def test_vorstart_probe_lehnt_ungueltige_samples_ab(monkeypatch, sample, fehler):
    monitor = _modul("soak_monitor_vorstart_ungueltig_test", ROOT / "scripts" / "soak_monitor.py")
    monkeypatch.setattr(monitor, "deep_holen_mit_wiederholung", lambda timeout: sample)

    ergebnis = monitor.vorstart_probe(1.0)

    assert ergebnis["ok"] is False
    assert fehler in ergebnis["fehler"]


def test_main_startet_nach_erfolgreichem_vorstart(tmp_path, monkeypatch):
    monitor = _modul("soak_monitor_vorstart_start_test", ROOT / "scripts" / "soak_monitor.py")
    aufrufe: list[str] = []
    sample = {
        "ts": "2026-11-30T00:00:00+00:00",
        "ok": True,
        "daten": {"takt": {"status": "laeuft"}},
        "versuche": 1,
    }

    def deep(timeout):
        aufrufe.append("deep")
        return sample

    def health(timeout):
        aufrufe.append("health")
        return {
            "ts": "2026-11-30T00:00:00+00:00",
            **_health(1000.0, "2026-11-30T00:00:00+00:00"),
        }

    monkeypatch.setattr(monitor, "deep_holen_mit_wiederholung", deep)
    monkeypatch.setattr(monitor, "health_holen", health)
    out = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", [
        "soak_monitor.py",
        "--output-dir", str(out),
        "--duration-hours", "0.00001",
        "--interval-seconds", "0.01",
    ])

    code = monitor.main()

    assert code == 0
    assert aufrufe[:2] == ["deep", "health"]
    assert (out / "health.jsonl").exists()
    assert (out / "betrieb.jsonl").exists()
    assert (out / "monitor-status.json").exists()


def test_main_startet_ohne_erfolgreichen_vorstart_nicht(tmp_path, monkeypatch, capsys):
    monitor = _modul("soak_monitor_vorstart_abbruch_test", ROOT / "scripts" / "soak_monitor.py")
    monkeypatch.setattr(
        monitor, "deep_holen_mit_wiederholung",
        lambda timeout: {"ok": False, "fehler": "Railway-SSH rc=1: Unauthorized"},
    )

    def health_nicht_erlaubt(timeout):
        raise AssertionError("Health-Abruf darf ohne Vorstart nicht beginnen")

    monkeypatch.setattr(monitor, "health_holen", health_nicht_erlaubt)
    monkeypatch.setattr(sys, "argv", [
        "soak_monitor.py",
        "--output-dir", str(tmp_path / "out"),
        "--duration-hours", "24",
    ])

    code = monitor.main()

    assert code == 1
    assert not (tmp_path / "out").exists()
    ausgabe = capsys.readouterr().out
    assert "SOAK_VORSTART FEHLER" in ausgabe
    assert "SOAK_NICHT_GESTARTET" in ausgabe


def test_simulation_job_intervalle_aus_config(cfg):
    modul = _modul("soak_abnahme_intervalle_test", ROOT / "scripts" / "soak_abnahme.py")
    cfg._d["betrieb"].update({
        "evidenz_intervall_minuten": 1,
        "spider_intervall_minuten": 15,
        "crawler_intervall_minuten": 60,
        "sicherung_aktiv": True,
    })
    cfg._d["spider"]["aktiv"] = True
    cfg._d["crawler"] = {"aktiv": True}
    cfg._d["termine"] = {"aktiv": True, "laden_stunden": 24}
    cfg._d["unternehmen"] = {"aktiv": False}

    intervalle = modul._konfigurierte_job_intervalle(cfg)

    assert intervalle == {
        "paper": 0,
        "konferenz": 0,
        "agenda": 0,
        "intel": 0,
        "missionen": 0,
        "evidenz": 60,
        "sicherung": 86400,
        "spider": 900,
        "termine_laden": 86400,
        "termine": 0,
        "crawler": 3600,
    }

    cfg._d["betrieb"]["sicherung_aktiv"] = False
    cfg._d["spider"]["aktiv"] = False
    cfg._d["crawler"]["aktiv"] = False
    cfg._d["termine"]["aktiv"] = False
    cfg._d["unternehmen"]["aktiv"] = True

    intervalle = modul._konfigurierte_job_intervalle(cfg)

    assert "sicherung" not in intervalle
    assert "spider" not in intervalle
    assert "crawler" not in intervalle
    assert "termine" not in intervalle and "termine_laden" not in intervalle
    assert intervalle["unternehmen"] == 3600

    cfg._d["betrieb"]["spider_intervall_minuten"] = "kaputt"
    cfg._d["spider"]["aktiv"] = True
    assert modul._konfigurierte_job_intervalle(cfg)["spider"] == 360 * 60


def test_erwartete_takt_indizes_folgt_dem_fuenf_minuten_raster():
    modul = _modul("soak_abnahme_takt_test", ROOT / "scripts" / "soak_abnahme.py")

    assert modul._erwartete_takt_indizes(0) == list(range(288))
    assert len(modul._erwartete_takt_indizes(60)) == 288

    spider = modul._erwartete_takt_indizes(15 * 60)
    assert len(spider) == 96
    assert spider[:4] == [0, 3, 6, 9]
    assert spider[-1] == 285

    assert len(modul._erwartete_takt_indizes(60 * 60)) == 24
    assert modul._erwartete_takt_indizes(24 * 3600) == [0]
    sechs_stunden = modul._erwartete_takt_indizes(6 * 3600)
    assert [index * 5 // 60 for index in sechs_stunden] == [0, 6, 12, 18]

    with pytest.raises(ValueError):
        modul._erwartete_takt_indizes(-60)


def test_zeitplan_abweichungen_erkennt_fehlende_und_verspaetete_laeufe():
    modul = _modul("soak_abnahme_zeitplan_test", ROOT / "scripts" / "soak_abnahme.py")
    start = datetime(2026, 11, 15, 0, 0, tzinfo=timezone.utc)
    t0 = start
    t5 = start + timedelta(minutes=5)
    t15 = start + timedelta(minutes=15)
    t30 = start + timedelta(minutes=30)

    assert modul._zeitplan_abweichungen([t0, t15], [t0, t15]) == {
        "anzahl": 0,
        "beispiele": [],
    }

    abweichung = modul._zeitplan_abweichungen([t0, t15], [t0, t5, t30])

    assert abweichung["anzahl"] == 2
    assert abweichung["beispiele"] == [
        {"nummer": 2, "soll": t15.isoformat(), "ist": t5.isoformat()},
        {"nummer": 3, "soll": None, "ist": t30.isoformat()},
    ]


def _plan_daten(modul, intervalle, start):
    aufrufe = {
        name: len(modul._erwartete_takt_indizes(intervall))
        for name, intervall in intervalle.items()
    }
    aufrufe_zeiten = {
        name: [
            start + timedelta(seconds=i * modul.SIM_SCHRITT_SEKUNDEN)
            for i in modul._erwartete_takt_indizes(intervall)
        ]
        for name, intervall in intervalle.items()
    }
    return aufrufe, aufrufe_zeiten


def test_zeitplan_kriterien_gegen_projektconfig():
    modul = _modul("soak_abnahme_plan_test", ROOT / "scripts" / "soak_abnahme.py")
    cfg = load_config(ROOT / "config.toml")
    soll_intervalle = modul._konfigurierte_job_intervalle(cfg)
    ist_intervalle = dict(soll_intervalle)
    start = datetime(2026, 11, 15, 0, 0, tzinfo=timezone.utc)
    aufrufe, aufrufe_zeiten = _plan_daten(modul, soll_intervalle, start)

    kriterien = {
        k["name"]: k
        for k in modul._zeitplan_kriterien(
            start, soll_intervalle, ist_intervalle, aufrufe, aufrufe_zeiten
        )
    }

    assert kriterien["Job-Plan"]["bestanden"] is True
    assert kriterien["Spider-Zeitplan"]["bestanden"] is True
    assert kriterien["Spider-Zeitplan"]["wert"]["intervall_minuten"] == 15
    assert kriterien["Spider-Zeitplan"]["wert"]["soll_anzahl"] == 96
    assert kriterien["Spider-Zeitplan"]["wert"]["ist_anzahl"] == 96

    zeitplaene = kriterien["Job-Zeitpläne (ohne Spider)"]
    assert zeitplaene["bestanden"] is True
    assert zeitplaene["wert"]["soll_anzahl"] == {
        "agenda": 288,
        "crawler": 24,
        "evidenz": 288,
        "intel": 288,
        "konferenz": 288,
        "missionen": 288,
        "paper": 288,
        "sicherung": 1,
        "termine": 288,
        "termine_laden": 1,
    }
    assert zeitplaene["wert"]["ist_anzahl"] == zeitplaene["wert"]["soll_anzahl"]

    # Abweichender Plan und ein fehlender Spider-Lauf müssen auffallen.
    ist_intervalle["crawler"] = 30 * 60
    aufrufe["spider"] -= 1
    aufrufe_zeiten["spider"] = aufrufe_zeiten["spider"][:-1]
    kriterien = {
        k["name"]: k
        for k in modul._zeitplan_kriterien(
            start, soll_intervalle, ist_intervalle, aufrufe, aufrufe_zeiten
        )
    }

    assert kriterien["Job-Plan"]["bestanden"] is False
    assert kriterien["Spider-Zeitplan"]["bestanden"] is False
    assert kriterien["Spider-Zeitplan"]["wert"]["ist_anzahl"] == 95
    assert kriterien["Spider-Zeitplan"]["wert"]["abweichungen"]["anzahl"] == 1


def test_zeitplan_kriterien_bei_inaktivem_spider_und_nicht_spider_abweichung(cfg):
    modul = _modul("soak_abnahme_plan_rand_test", ROOT / "scripts" / "soak_abnahme.py")
    cfg._d["spider"]["aktiv"] = False
    start = datetime(2026, 11, 15, 0, 0, tzinfo=timezone.utc)
    soll_intervalle = modul._konfigurierte_job_intervalle(cfg)
    assert "spider" not in soll_intervalle
    ist_intervalle = dict(soll_intervalle)
    aufrufe, aufrufe_zeiten = _plan_daten(modul, soll_intervalle, start)

    kriterien = {
        k["name"]: k
        for k in modul._zeitplan_kriterien(
            start, soll_intervalle, ist_intervalle, aufrufe, aufrufe_zeiten
        )
    }

    assert kriterien["Job-Plan"]["bestanden"] is True
    assert kriterien["Spider-Zeitplan"]["bestanden"] is True
    assert kriterien["Spider-Zeitplan"]["schwelle"] == "nicht aktiv, keine Läufe"
    assert kriterien["Spider-Zeitplan"]["wert"]["intervall_minuten"] is None
    assert kriterien["Spider-Zeitplan"]["wert"]["soll_anzahl"] == 0
    assert kriterien["Job-Zeitpläne (ohne Spider)"]["bestanden"] is True

    # Ein fehlender Nicht-Spider-Lauf muss das Zeitplan-Kriterium kippen.
    aufrufe["sicherung"] = 0
    aufrufe_zeiten["sicherung"] = []
    kriterien = {
        k["name"]: k
        for k in modul._zeitplan_kriterien(
            start, soll_intervalle, ist_intervalle, aufrufe, aufrufe_zeiten
        )
    }

    zeitplaene = kriterien["Job-Zeitpläne (ohne Spider)"]
    assert zeitplaene["bestanden"] is False
    assert zeitplaene["wert"]["ist_anzahl"]["sicherung"] == 0
    assert zeitplaene["wert"]["abweichungen"]["sicherung"]["anzahl"] == 1
