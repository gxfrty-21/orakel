"""Betriebstests für Fehleralarm, Wächter und Transport-Hilfsskripte."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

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


def _nachhol_modul():
    name = "transport_nachholung_betrieb_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / "transport_nachholung.py"
    )
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _kerzen(tag: date, anzahl: int = 90) -> list[dict]:
    start = datetime(tag.year, tag.month, tag.day, tzinfo=timezone.utc)
    kerzen = []
    for i in range(anzahl):
        basis = 100.0 + i * 0.01
        kerzen.append({
            "time": int((start + timedelta(minutes=15 * i)).timestamp()),
            "open": basis, "high": basis + 0.1, "low": basis - 0.1,
            "close": basis + 0.05, "tick_volume": 10, "real_volume": 0,
            "spread": 5,
        })
    return kerzen


class FakeMT5:
    TIMEFRAME_M15 = 15

    def __init__(self, kerzen: list[dict] | None = None):
        self.kerzen = kerzen
        self.abrufe = 0
        self.beendet = False

    def initialize(self, **kwargs) -> bool:
        return True

    def symbol_select(self, symbol: str, an: bool) -> bool:
        return True

    def copy_rates_range(self, symbol: str, rahmen: int, anfang: int, ende: int):
        self.abrufe += 1
        return self.kerzen

    def shutdown(self) -> None:
        self.beendet = True


def _nyse_modul():
    name = "transport_nyse_kalender_betrieb_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "scripts" / "transport_nyse_kalender.py"
    )
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


NYSE_HTML = """
<html><body>
<table>
<tr><th>Holiday1</th><th>2026</th><th>2027</th><th>2028</th></tr>
<tr><td>New Year’s Day</td><td>Thursday, January 1</td><td>Friday, January 1</td><td>—<sup>2</sup></td></tr>
<tr><td>Martin Luther King, Jr. Day</td><td>Monday, January 19</td><td>Monday, January 18</td><td>Monday, January 17</td></tr>
<tr><td>Good Friday</td><td>Friday, April 3</td><td>Friday, March 26<sup>3</sup></td><td>Friday, April 14<sup>3</sup></td></tr>
<tr><td>Juneteenth National Independence Day</td><td>Friday, June 19</td><td>Friday, June 18<sup>4</sup> (observed)</td><td>Monday, June 19</td></tr>
<tr><td>Independence Day</td><td>Friday, July 3 (observed)</td><td>Monday, July 5 (observed)</td><td>Tuesday, July 4<sup>5</sup></td></tr>
<tr><td>Thanksgiving Day</td><td>Thursday, November 26<sup>6</sup></td><td>Thursday, November 25<sup>6</sup></td><td>Thursday, November 23<sup>6</sup></td></tr>
<tr><td>Christmas Day</td><td>Friday, December 25<sup>7</sup></td><td>Friday, December 24<sup>8</sup> (observed)</td><td>Monday, December 25</td></tr>
</table>
<p>***** Each market will close early at 1:00 p.m. (1:15 p.m. for eligible options) on Monday, July 3, 2028. NYSE American Equities late trading sessions will close at 5:00 p.m.</p>
<p>****** Each market will close early at 1:00 p.m. (1:15 p.m. for eligible options) on Friday, November 27, 2026, November 26, 2027, and November 24, 2028, respectively (the day after Thanksgiving).</p>
<p>******* Each market will close early at 1:00 p.m. (1:15 p.m. for eligible options) on Thursday, December 24, 2026.</p>
</body></html>
"""


def _konfiguration(tmp_path: Path, zone: str = "UTC",
                   symbole: list[str] | None = None) -> Path:
    if symbole is None:
        symbole = ["EURUSD"]
    symbole_text = ", ".join(f'"{symbol}"' for symbol in symbole)
    pfad = tmp_path / "transport.toml"
    pfad.write_text(
        f'''\n[endpoint]\nurl = "https://orakel.example/api/daten/import"\nkey_id = "windows-1"\ntoken_env = "ORAKEL_TRANSPORT_TOKEN"\ntimeout_sekunden = 5\n\n[export]\nsymbole = [{symbole_text}]\nzeitrahmen = ["M15"]\nserver_zeitzone = "{zone}"\nmin_kerzen_pro_tag = {{ M15 = 90 }}\nmax_alter_stunden = {{ M15 = 4 }}\nlookback_tage = 10\n\n[state]\npfad = "{(tmp_path / 'state').as_posix()}"\n\n[retry]\nhttp_versuche = 2\nbasis_sekunden = 0\njitter_sekunden = 0\n''',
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


class FakeSitzungMT5:
    def __init__(self, tick: dict | None = None):
        self.tick = tick
        self.beendet = False

    def initialize(self, **kwargs) -> bool:
        return True

    def symbol_select(self, symbol: str, an: bool) -> bool:
        return True

    def symbol_info_tick(self, symbol: str):
        return self.tick

    def shutdown(self) -> None:
        self.beendet = True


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


def test_exit_code_intraday_liest_status_intraday(tmp_path, monkeypatch):
    alarm = _modul()
    cfg_pfad = _konfiguration(tmp_path)
    cfg = alarm.client.load_config(cfg_pfad)
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    (cfg.state.pfad / "status.json").write_text(
        json.dumps({"status": "blockiert", "grund": "daten_veraltet",
                    "aktualisiert": "2025-01-03T00:20:00+00:00"}),
        encoding="utf-8",
    )
    (cfg.state.pfad / "status_intraday.json").write_text(
        json.dumps({"status": "transient", "grund": "netzwerk",
                    "aktualisiert": "2025-01-03T00:20:00+00:00"}),
        encoding="utf-8",
    )
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    monkeypatch.setenv(alarm.HINWEIS_ENV, "0")

    assert alarm.main(["--config", str(cfg_pfad), "--exit-code", "2", "--intraday"]) == 0
    eintrag = json.loads((cfg.state.pfad / "alarm.json").read_text(encoding="utf-8"))
    assert "Intraday" in eintrag["text"]
    assert "transient" in eintrag["text"]
    assert "netzwerk" in eintrag["text"]
    assert "daten_veraltet" not in eintrag["text"]

    assert alarm.main(["--config", str(cfg_pfad), "--watchdog", "--intraday"]) == 2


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


def test_intraday_watchdog_schweigt_ausserhalb_sitzung_und_bei_stalem_tick(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    monkeypatch.setenv(alarm.HINWEIS_ENV, "0")
    jetzt = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)
    hinweis = lambda text: True  # noqa: E731

    assert alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(None), hinweis=hinweis,
    ) is None
    stale = {"time": int((jetzt - timedelta(minutes=6)).timestamp())}
    assert alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(stale), hinweis=hinweis,
    ) is None
    assert not (cfg.state.pfad / "logs" / "alarms.jsonl").exists()


def test_intraday_watchdog_meldet_fehlenden_status_und_kein_erfolg(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    jetzt = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)
    tick = {"time": int((jetzt - timedelta(minutes=1)).timestamp())}
    hinweis = lambda text: True  # noqa: E731
    warte = lambda sekunden: None  # noqa: E731

    erster = alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
    )
    assert erster is not None and erster["grund"] == "intraday_lauf_ausgeblieben"
    assert "status_intraday.json" in erster["text"]

    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    status_pfad = cfg.state.pfad / "status_intraday.json"
    status_pfad.write_text(
        json.dumps({"status": "transient", "grund": "netzwerk",
                    "aktualisiert": (jetzt - timedelta(minutes=5)).isoformat()}),
        encoding="utf-8",
    )
    zweiter = alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
    )
    assert zweiter is not None and zweiter["grund"] == "intraday_kein_erfolg"
    assert "transient" in zweiter["text"] and "netzwerk" in zweiter["text"]

    status_pfad.write_text(
        json.dumps({"status": "erfolg",
                    "aktualisiert": (jetzt - timedelta(minutes=5)).isoformat()}),
        encoding="utf-8",
    )
    assert alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
    ) is None
    zeilen = (cfg.state.pfad / "logs" / "alarms.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 2


def test_intraday_watchdog_meldet_alten_status_und_akzeptiert_nur_intraday_lock(
    tmp_path, monkeypatch,
):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    jetzt = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)
    tick = {"time": int((jetzt - timedelta(minutes=1)).timestamp())}
    hinweis = lambda text: True  # noqa: E731
    warte = lambda sekunden: None  # noqa: E731
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    (cfg.state.pfad / "status_intraday.json").write_text(
        json.dumps({"status": "erfolg",
                    "aktualisiert": (jetzt - timedelta(minutes=21)).isoformat()}),
        encoding="utf-8",
    )

    alt = alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
    )
    assert alt is not None and alt["grund"] == "intraday_lauf_ausgeblieben"
    assert "20 Minuten" in alt["text"]

    logs = cfg.state.pfad / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log_pfad = logs / "transport.jsonl"
    log_pfad.write_text(
        json.dumps({"ts": (jetzt - timedelta(minutes=10)).isoformat(),
                    "ereignis": "intraday_lauf_bereits_aktiv"}) + "\n",
        encoding="utf-8",
    )
    assert alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
    ) is None

    log_pfad.write_text(
        json.dumps({"ts": (jetzt - timedelta(minutes=10)).isoformat(),
                    "ereignis": "lauf_bereits_aktiv"}) + "\n",
        encoding="utf-8",
    )
    ohne_intraday_lock = alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
    )
    assert ohne_intraday_lock is not None
    assert ohne_intraday_lock["grund"] == "intraday_lauf_ausgeblieben"


def test_intraday_watchdog_ueberspringt_laufenden_und_nachgeholten_lauf(
    tmp_path, monkeypatch,
):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    jetzt = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)
    tick = {"time": int((jetzt - timedelta(minutes=1)).timestamp())}
    hinweis = lambda text: True  # noqa: E731
    warte = lambda sekunden: None  # noqa: E731

    sperre = alarm.client.Dateisperre(cfg.state.pfad / "lock")
    assert sperre.erwerben()
    try:
        assert alarm.watchdog_intraday(
            cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=warte,
        ) is None
    finally:
        sperre.freigeben()
    assert not (cfg.state.pfad / "logs" / "alarms.jsonl").exists()

    status_pfad = cfg.state.pfad / "status_intraday.json"
    status_pfad.write_text(
        json.dumps({"status": "erfolg",
                    "aktualisiert": (jetzt - timedelta(minutes=30)).isoformat()}),
        encoding="utf-8",
    )

    def nachholen(sekunden: float) -> None:
        status_pfad.write_text(
            json.dumps({"status": "erfolg",
                        "aktualisiert": (jetzt - timedelta(minutes=1)).isoformat()}),
            encoding="utf-8",
        )

    assert alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick), hinweis=hinweis, warte=nachholen,
    ) is None
    assert not (cfg.state.pfad / "logs" / "alarms.jsonl").exists()


def test_intraday_watchdog_behandelt_nicht_pruefbaren_lock_nicht_als_aktiv(
    tmp_path, monkeypatch,
):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    jetzt = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)
    tick = {"time": int((jetzt - timedelta(minutes=1)).timestamp())}

    def kaputte_sperre(pfad):
        raise alarm.client.ZustandsFehler("lock_fehler", "Sperre nicht nutzbar.")

    monkeypatch.setattr(alarm.client, "Dateisperre", kaputte_sperre)
    eintrag = alarm.watchdog_intraday(
        cfg, jetzt=jetzt, mt5=FakeSitzungMT5(tick),
        hinweis=lambda text: True, warte=lambda sekunden: None,
    )

    assert eintrag is not None
    assert eintrag["grund"] == "intraday_lauf_ausgeblieben"


def test_intraday_watchdog_ohne_mt5_und_cli(tmp_path, monkeypatch):
    alarm = _modul()
    cfg_pfad = _konfiguration(tmp_path)
    cfg = alarm.client.load_config(cfg_pfad)
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    monkeypatch.setenv(alarm.HINWEIS_ENV, "0")
    jetzt = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)

    def fehlt():
        raise alarm.client.Mt5Fehler("mt5_fehlt", "MetaTrader5 fehlt im Test.")

    monkeypatch.setattr(alarm.client, "_terminal", fehlt)
    assert alarm.watchdog_intraday(
        cfg, jetzt=jetzt, hinweis=lambda text: True,
    ) is None
    assert not (cfg.state.pfad / "logs" / "alarms.jsonl").exists()

    tick = {"time": int((datetime.now(timezone.utc) - timedelta(minutes=1)).timestamp())}
    fake = FakeSitzungMT5(tick)
    monkeypatch.setattr(alarm.client, "_terminal", lambda: fake)
    monkeypatch.setattr(alarm.time_mod, "sleep", lambda sekunden: None)
    assert alarm.main([
        "--config", str(cfg_pfad), "--intraday-watchdog",
        "--intraday-intervall-minuten", "15",
    ]) == 0
    eintrag = json.loads((cfg.state.pfad / "alarm.json").read_text(encoding="utf-8"))
    assert eintrag["grund"] == "intraday_lauf_ausgeblieben"
    assert fake.beendet is True
    with pytest.raises(ValueError):
        alarm.watchdog_intraday(cfg, 0, mt5=fake)


def test_letzte_erwartete_zeit_nutzt_serverzeitzone(tmp_path):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path, zone="Europe/Athens"))
    jetzt = datetime(2025, 1, 3, 0, 30, tzinfo=timezone.utc)

    erwartet = alarm.letzte_erwartete_zeit(cfg, "00:15", jetzt)

    assert erwartet == datetime(2025, 1, 2, 22, 15, tzinfo=timezone.utc)


def test_nachholung_exportiert_getrennt_mit_manifest_ohne_frische(tmp_path):
    nach = _nachhol_modul()
    cfg = nach.client.load_config(_konfiguration(tmp_path))
    tag = date(2025, 1, 2)
    fake = FakeMT5(_kerzen(tag))

    ziel = nach.nachholen(
        cfg, tag, "Task verpasst, Server-Ledger geprüft",
        jetzt=datetime(2025, 1, 3, 12, 0, tzinfo=timezone.utc), mt5=fake,
    )

    assert ziel == cfg.state.pfad / "nachholung" / "20250102"
    assert not (cfg.state.pfad / "state.json").exists()
    assert not (cfg.state.pfad / "staging").exists()
    assert not (cfg.state.pfad / "sent").exists()
    csv_pfad = ziel / "EURUSD_M15_20250102.csv"
    inhalt = csv_pfad.read_bytes()
    assert inhalt.decode("utf-8").splitlines()[0] == nach.client.KOPFZEILE
    assert len(inhalt.decode("utf-8").splitlines()) == 91
    manifest = json.loads((ziel / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema"] == "transport-nachholung.v1"
    assert manifest["datum"] == "2025-01-02"
    assert manifest["grund"] == "Task verpasst, Server-Ledger geprüft"
    assert manifest["bestaetigt"] is True
    assert manifest["pruefung"] == {"block": "ok", "frische": "nicht_angewendet"}
    assert manifest["cli_import"]["ohne_frisch"] is True
    assert manifest["cli_import"]["arbeitsordner"] == str(ziel)
    argumente = manifest["cli_import"]["argumente"]
    assert argumente[:3] == ["daten", "--csv", "EURUSD_M15_20250102.csv"]
    assert "--frisch" not in argumente
    assert "--server-zeitzone" in argumente
    eintrag = manifest["dateien"][0]
    assert eintrag["kerzen"] == 90
    assert eintrag["mindest_kerzen"] == 90
    assert eintrag["von"] == "2025-01-02T00:00:00"
    assert eintrag["bis"] == "2025-01-02T22:15:00"
    assert eintrag["sha256"] == hashlib.sha256(inhalt).hexdigest()
    assert fake.abrufe == 1


def test_nachholung_main_verlangt_bestaetigung_grund_und_gueltiges_datum(tmp_path):
    nach = _nachhol_modul()
    cfg_pfad = _konfiguration(tmp_path)
    basis = ["--config", str(cfg_pfad), "--datum", "2025-01-02", "--grund", "Test"]

    assert nach.main(basis) == 2
    assert nach.main([*basis, "--bestaetigen", "--grund", "   "]) == 2
    assert nach.main(["--config", str(cfg_pfad), "--datum", "2025-1-2",
                      "--grund", "Test", "--bestaetigen"]) == 2
    assert nach.main(["--config", str(cfg_pfad), "--datum", "2099-01-01",
                      "--grund", "Test", "--bestaetigen"]) == 3
    assert not (tmp_path / "state" / "nachholung").exists()


def test_nachholung_main_nutzt_bestehenden_import_ohne_frisch(tmp_path, monkeypatch):
    nach = _nachhol_modul()
    cfg_pfad = _konfiguration(tmp_path)
    fake = FakeMT5(_kerzen(date(2025, 1, 2)))
    monkeypatch.setattr(nach.client, "_terminal", lambda: fake)

    code = nach.main([
        "--config", str(cfg_pfad), "--datum", "2025-01-02",
        "--grund", "Task verpasst", "--bestaetigen",
    ])

    assert code == 0
    assert (tmp_path / "state" / "nachholung" / "20250102" / "manifest.json").is_file()
    assert fake.beendet is True


def test_nachholung_verweigert_vorhandenen_ordner_und_unvollstaendigen_block(tmp_path):
    nach = _nachhol_modul()
    cfg = nach.client.load_config(_konfiguration(tmp_path))
    tag = date(2025, 1, 2)
    jetzt = datetime(2025, 1, 3, 12, 0, tzinfo=timezone.utc)

    with pytest.raises(nach.client.TransientFehler) as fehler:
        nach.nachholen(cfg, tag, "Test", jetzt=jetzt,
                       mt5=FakeMT5(_kerzen(tag, anzahl=89)))
    assert fehler.value.grund == "unvollstaendig"
    assert not (cfg.state.pfad / "nachholung").exists()

    nach.nachholen(cfg, tag, "Test", jetzt=jetzt, mt5=FakeMT5(_kerzen(tag)))
    zweiter = FakeMT5(_kerzen(tag))
    with pytest.raises(nach.NachholFehler):
        nach.nachholen(cfg, tag, "Test", jetzt=jetzt, mt5=zweiter)
    assert zweiter.abrufe == 0


def test_alarm_konfigurationsfehler_nutzt_fallback_pfad(tmp_path, monkeypatch):
    alarm = _modul()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    monkeypatch.setenv(alarm.HINWEIS_ENV, "0")

    code = alarm.main(["--config", str(tmp_path / "fehlt.toml"), "--exit-code", "2"])

    assert code == 3
    pfad = tmp_path / "localappdata" / "Orakel" / "Transport" / "alarm.json"
    assert pfad.is_file()
    eintrag = json.loads(pfad.read_text(encoding="utf-8"))
    assert eintrag["grund"] == "konfiguration"
    assert "Exit-Code 2" in eintrag["text"]
    assert "Konfigurationsfehler" in eintrag["text"]


def test_watchdog_nutzt_mehrere_erwartete_zeiten(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    status_pfad = cfg.state.pfad / "status.json"
    jetzt = datetime(2025, 1, 3, 14, 15, tzinfo=timezone.utc)
    zeiten = "00:15,13:15,17:15,23:15"
    hinweis = lambda text: True  # noqa: E731

    status_pfad.write_text(
        json.dumps({"status": "erfolg", "aktualisiert": "2025-01-03T13:20:00+00:00"}),
        encoding="utf-8",
    )
    assert alarm.watchdog(cfg, zeiten, jetzt=jetzt, hinweis=hinweis) is None

    status_pfad.write_text(
        json.dumps({"status": "erfolg", "aktualisiert": "2025-01-03T00:20:00+00:00"}),
        encoding="utf-8",
    )
    eintrag = alarm.watchdog(cfg, zeiten, jetzt=jetzt, hinweis=hinweis)
    assert eintrag is not None and eintrag["grund"] == "lauf_ausgeblieben"


def test_watchdog_ueberspringt_gleichzeitigen_hauptlauf(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    (cfg.state.pfad / "status.json").write_text(
        json.dumps({"status": "erfolg", "aktualisiert": "2025-01-03T23:20:00+00:00"}),
        encoding="utf-8",
    )
    jetzt = datetime(2025, 1, 4, 0, 15, tzinfo=timezone.utc)

    assert alarm.watchdog(
        cfg, "00:15,13:15,17:15,23:15", jetzt=jetzt, hinweis=lambda text: True,
    ) is None


def test_watchdog_akzeptiert_lauf_bereits_aktiv_nach_erwarteter_zeit(tmp_path, monkeypatch):
    alarm = _modul()
    cfg = alarm.client.load_config(_konfiguration(tmp_path))
    monkeypatch.delenv(alarm.WEBHOOK_ENV, raising=False)
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    (cfg.state.pfad / "status.json").write_text(
        json.dumps({"status": "erfolg", "aktualisiert": "2025-01-03T00:20:00+00:00"}),
        encoding="utf-8",
    )
    logs = cfg.state.pfad / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "transport.jsonl").write_text(
        json.dumps({"ts": "2025-01-03T13:15:05+00:00", "ereignis": "lauf_bereits_aktiv"}) + "\n",
        encoding="utf-8",
    )
    jetzt = datetime(2025, 1, 3, 14, 15, tzinfo=timezone.utc)

    assert alarm.watchdog(
        cfg, "00:15,13:15,17:15,23:15", jetzt=jetzt, hinweis=lambda text: True,
    ) is None


def test_nyse_parser_trennt_fussnote_vom_tag():
    nyse = _nyse_modul()
    html = (
        "<table><tr><th>Holiday</th><th>2026</th><th>2027</th></tr>"
        "<tr><td>Test</td><td>Thursday, January 1<sup>2</sup></td>"
        "<td>Friday, January 12</td></tr></table>"
        "<p>Each market will close early on Monday, July 3, 2028.</p>"
    )
    termine = nyse.parse_nyse_seite(html)

    assert date(2026, 1, 1) in termine
    assert date(2026, 1, 12) not in termine
    assert date(2027, 1, 12) in termine


def test_nyse_parser_erkennt_tabellendaten_mit_fussnoten_und_fruehschluesse():
    nyse = _nyse_modul()
    termine = nyse.parse_nyse_seite(NYSE_HTML)

    assert date(2028, 1, 1) not in termine
    assert "feiertag" in termine[date(2027, 3, 26)]
    assert "feiertag" in termine[date(2027, 6, 18)]
    assert "feiertag" in termine[date(2027, 7, 5)]
    assert "feiertag" in termine[date(2027, 11, 25)]
    assert "feiertag" in termine[date(2027, 12, 24)]
    for tag in (date(2026, 11, 27), date(2027, 11, 26), date(2028, 11, 24),
                date(2026, 12, 24), date(2028, 7, 3)):
        assert "fruehschluss" in termine[tag]
    assert date(2028, 7, 4) in termine
    assert date(2028, 12, 25) in termine


def test_nyse_vergleich_meldet_fehlende_und_zusaetzliche_termine():
    nyse = _nyse_modul()
    termine = nyse.parse_nyse_seite(NYSE_HTML)
    ab = date(2026, 12, 17)
    kalender = {
        tag.isoformat(): {"schluss": "21:00"}
        for tag in termine if tag >= ab and tag != date(2028, 12, 25)
    }
    kalender["2027-12-31"] = {"schluss": "21:00"}
    kalender["2026-11-27"] = {"schluss": "21:00"}

    ergebnis = nyse.vergleiche_kalender(termine, kalender, ab)

    assert ergebnis["geprueft"] == len([tag for tag in termine if tag >= ab])
    assert ergebnis["fehlend"] == ["2028-12-25"]
    assert ergebnis["zusaetzlich"] == ["2027-12-31"]


def test_nyse_main_vergleicht_kalender_aus_konfiguration(tmp_path, monkeypatch):
    nyse = _nyse_modul()
    termin = nyse.parse_nyse_seite(NYSE_HTML)
    cfg_pfad = _konfiguration(tmp_path, symbole=["EURUSD", "US500"])
    inhalt = cfg_pfad.read_text(encoding="utf-8")
    zeilen = [f'"{tag.isoformat()}" = {{ schluss = "21:00" }}'
              for tag in sorted(termin) if tag >= date(2026, 12, 17)]
    cfg_pfad.write_text(
        inhalt + "\n[export.fruehschluss.US500]\n" + "\n".join(zeilen) + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(nyse, "hole_seite", lambda: NYSE_HTML)

    assert nyse.main(["--config", str(cfg_pfad), "--ab-datum", "2026-12-17"]) == 0

    monkeypatch.setattr(nyse, "hole_seite", lambda: "<html><body>leer</body></html>")
    assert nyse.main(["--config", str(cfg_pfad), "--ab-datum", "2026-12-17"]) == 2
