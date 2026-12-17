"""Betriebstests für Fehleralarm, Wächter und Transport-Hilfsskripte."""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _modul():
    name = "transport_alarm_betrieb_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "transport_alarm.py")
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _konfiguration(tmp_path: Path, zone: str = "UTC") -> Path:
    pfad = tmp_path / "transport.toml"
    pfad.write_text(
        f'''\n[endpoint]\nurl = "https://orakel.example/api/daten/import"\nkey_id = "windows-1"\ntoken_env = "ORAKEL_TRANSPORT_TOKEN"\ntimeout_sekunden = 5\n\n[export]\nsymbole = ["EURUSD"]\nzeitrahmen = ["M15"]\nserver_zeitzone = "{zone}"\nmin_kerzen_pro_tag = {{ M15 = 90 }}\nmax_alter_stunden = {{ M15 = 4 }}\nlookback_tage = 10\n\n[state]\npfad = "{(tmp_path / 'state').as_posix()}"\n\n[retry]\nhttp_versuche = 2\nbasis_sekunden = 0\njitter_sekunden = 0\n''',
        encoding="utf-8",
    )
    return pfad


class FakeSender:
    def __init__(self, status: int = 204):
        self.status = status
        self.aufrufe: list[tuple[str, bytes, dict[str, str], float]] = []

    def send(self, url: str, body: bytes, headers: dict[str, str], timeout: float):
        self.aufrufe.append((url, body, headers, timeout))
        return _modul().client.HttpAntwort(self.status, {}, b"")


def test_alarm_schreibt_lokal_und_exit_null_meldet_nichts(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    gesehen: list[str] = []

    eintrag = alarm.alarm_senden(
        cfg, "task_fehler", "Orakel Transport endete mit Exit-Code 2.",
        jetzt=datetime(2025, 1, 3, 0, 30, tzinfo=timezone.utc),
        hinweis=lambda text: gesehen.append(text) or True,
    )

    assert eintrag["grund"] == "task_fehler"
    assert eintrag["kanal"] == {"hinweis": True, "webhook": "nicht_konfiguriert"}
    assert gesehen == ["Orakel Transport endete mit Exit-Code 2."]
    assert (cfg.state.pfad / "alarm.json").is_file()
    zeilen = (cfg.state.pfad / "logs" / "alarms.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 1
    assert json.loads(zeilen[0])["text"] == "Orakel Transport endete mit Exit-Code 2."

    assert alarm.main(["--config", str(tmp_path / "transport.toml"), "--exit-code", "0"]) == 0
    zeilen = (cfg.state.pfad / "logs" / "alarms.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 1


def test_exit_code_meldet_status_ohne_token(tmp_path, monkeypatch):
    alarm = _modul()
    cfg_pfad = _konfiguration(tmp_path)
    cfg = alarm.client.load_config(cfg_pfad)
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    (cfg.state.pfad / "status.json").write_text(
        json.dumps({"status": "transient", "grund": "netzwerk",
                    "aktualisiert": "2025-01-03T00:20:00+00:00"}),
        encoding="utf-8",
    )
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    monkeypatch.setenv(alarm.HINWEIS_ENV, "0")
    monkeypatch.setenv("ORAKEL_TRANSPORT_TOKEN", "geheimer-token-nicht-loggen")

    assert alarm.main(["--config", str(cfg_pfad), "--exit-code", "2"]) == 0
    roh = (cfg.state.pfad / "alarm.json").read_text(encoding="utf-8")
    eintrag = json.loads(roh)
    assert "Exit-Code 2" in eintrag["text"]
    assert "transient" in eintrag["text"]
    assert "netzwerk" in eintrag["text"]
    assert eintrag["kanal"]["hinweis"] is False
    assert "geheimer-token-nicht-loggen" not in roh


def test_webhook_kommt_aus_umgebung_und_url_steht_nicht_in_dateien(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    url = "https://hooks.example.invalid/secret-token-abc"
    monkeypatch.setenv(alarm.WEBHOOK_ENV, url)
    sender = FakeSender(204)

    eintrag = alarm.alarm_senden(
        cfg, "lauf_ausgeblieben", "Testmeldung",
        jetzt=datetime(2025, 1, 3, 1, 15, tzinfo=timezone.utc),
        hinweis=lambda text: True, sender=sender,
    )

    assert sender.aufrufe[0][0] == url
    nutzlast = json.loads(sender.aufrufe[0][1].decode("utf-8"))
    assert nutzlast["text"] == "Testmeldung"
    assert nutzlast["grund"] == "lauf_ausgeblieben"
    assert eintrag["kanal"]["webhook"] == "gesendet"
    assert eintrag["kanal"]["http_status"] == 204
    dateien = [
        (cfg.state.pfad / "alarm.json").read_text(encoding="utf-8"),
        (cfg.state.pfad / "logs" / "alarms.jsonl").read_text(encoding="utf-8"),
    ]
    for inhalt in dateien:
        assert "secret-token-abc" not in inhalt
    assert "secret-token-abc" not in json.dumps(eintrag)


def test_webhook_lehnt_unsicheres_http_ab(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.setenv(alarm.WEBHOOK_ENV, "http://hooks.example.invalid/secret-token-abc")
    sender = FakeSender(204)

    eintrag = alarm.alarm_senden(
        cfg, "task_fehler", "Test", jetzt=datetime(2025, 1, 3, tzinfo=timezone.utc),
        hinweis=lambda text: True, sender=sender,
    )

    assert sender.aufrufe == []
    assert eintrag["kanal"]["webhook"] == "ungueltige_url"
    assert "secret-token-abc" not in json.dumps(eintrag)


def test_watchdog_meldet_fehlenden_lauf_nicht_erfolg_und_akzeptiert_erfolg(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    jetzt = datetime(2025, 1, 3, 1, 15, tzinfo=timezone.utc)
    hinweis = lambda text: True  # noqa: E731
    status_pfad = cfg.state.pfad / "status.json"

    erster = alarm.watchdog(cfg, "00:15", jetzt=jetzt, hinweis=hinweis)
    assert erster is not None and erster["grund"] == "lauf_ausgeblieben"

    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    status_pfad.write_text(
        json.dumps({"status": "blockiert", "grund": "daten_veraltet",
                    "aktualisiert": "2025-01-03T00:50:00+00:00"}),
        encoding="utf-8",
    )
    zweiter = alarm.watchdog(cfg, "00:15", jetzt=jetzt, hinweis=hinweis)
    assert zweiter is not None and zweiter["grund"] == "kein_erfolg"

    status_pfad.write_text(
        json.dumps({"status": "erfolg", "aktualisiert": "2025-01-03T00:50:00+00:00"}),
        encoding="utf-8",
    )
    assert alarm.watchdog(cfg, "00:15", jetzt=jetzt, hinweis=hinweis) is None
    assert len((cfg.state.pfad / "logs" / "alarms.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_letzte_erwartete_zeit_nutzt_serverzeitzone(tmp_path):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path, zone="Europe/Athens"))
    jetzt = datetime(2025, 1, 3, 0, 30, tzinfo=timezone.utc)

    erwartet = alarm.letzte_erwartete_zeit(cfg, "00:15", jetzt)

    assert erwartet == datetime(2025, 1, 2, 22, 15, tzinfo=timezone.utc)
