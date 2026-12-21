"""Fail-closed- und Neustarttests für den Windows-Transportclient."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JETZT = datetime(2025, 1, 3, 0, 15, tzinfo=timezone.utc)
TOKEN = "transport-client-state-token"  # noqa: S105


def _modul():
    name = "transport_client_state_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "transport_client.py")
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _konfiguration(tmp_path: Path) -> Path:
    pfad = tmp_path / "transport.toml"
    pfad.write_text(
        f'''
[endpoint]
url = "https://orakel.example/api/daten/import"
key_id = "windows-1"
token_env = "ORAKEL_TRANSPORT_TOKEN"
timeout_sekunden = 5

[export]
symbole = ["EURUSD"]
zeitrahmen = ["M15"]
server_zeitzone = "UTC"
min_kerzen_pro_tag = {{ M15 = 90 }}
max_alter_stunden = {{ M15 = 4 }}
lookback_tage = 10

[state]
pfad = "{(tmp_path / 'state').as_posix()}"

[retry]
http_versuche = 2
basis_sekunden = 0
jitter_sekunden = 0
''',
        encoding="utf-8",
    )
    return pfad


class FakeMT5:
    TIMEFRAME_M15 = 15

    def __init__(self):
        self.abrufe: list[tuple[int, int]] = []
        self.positionen: list[tuple[str, int]] = []

    def symbol_select(self, symbol: str, an: bool) -> bool:
        return True

    def symbol_info_tick(self, symbol: str):
        return {"time": int(datetime(2025, 1, 2, 23, 45, tzinfo=timezone.utc).timestamp())}

    def copy_rates_from_pos(self, symbol: str, rahmen: int, start: int, anzahl: int):
        self.positionen.append((symbol, rahmen))
        return []

    def copy_rates_range(self, symbol: str, rahmen: int, anfang: int, ende: int):
        self.abrufe.append((anfang, ende))
        return []

    def shutdown(self) -> None:
        pass


class FakeSender:
    def __init__(self):
        self.aufrufe: list[tuple[str, bytes, dict[str, str], float]] = []

    def send(self, url: str, body: bytes, headers: dict[str, str], timeout: float):
        self.aufrufe.append((url, body, headers, timeout))
        modul = _modul()
        return modul.HttpAntwort(200, {}, json.dumps({
            "ok": True, "code": "importiert", "sha256": hashlib.sha256(body).hexdigest(),
            "warnungen": [],
        }).encode("utf-8"))


def _lauf(cfg, fake=None, sender=None):
    modul = _modul()
    return modul.run(cfg, mt5=fake or FakeMT5(), sender=sender or FakeSender(),
                     jetzt=JETZT, schlaf=lambda _s: None, token=TOKEN)


def _status(cfg) -> dict:
    return json.loads((cfg.state.pfad / "status.json").read_text(encoding="utf-8"))


def _state_schreiben(cfg, uploads: dict, intraday: dict | None = None) -> None:
    root = cfg.state.pfad
    root.mkdir(parents=True, exist_ok=True)
    (root / "state.json").write_text(json.dumps({
        "schema": 1,
        "config_hash": cfg.config_hash,
        "serien": {},
        "uploads": uploads,
        "intraday": intraday or {},
    }), encoding="utf-8")


def _upload(dateiname: str, sha: str, *, status: str = "wartend",
            pfad: str | None = None) -> dict:
    return {
        "symbol": "EURUSD", "zeitrahmen": "M15", "handelstag": "2025-01-02",
        "dateiname": dateiname, "sha256": sha,
        "staged_path": pfad or f"staging/{dateiname}", "status": status,
        "versuche": 0, "letzte_kerze": "2025-01-02T23:45:00",
    }


def test_fehlender_state_mit_staging_datei_blockiert_vor_mt5_und_http(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    (cfg.state.pfad / "staging").mkdir(parents=True)
    datei = cfg.state.pfad / "staging" / "EURUSD_M15_20250102.csv"
    datei.write_bytes(b"unangetastet")
    fake = FakeMT5()
    sender = FakeSender()

    code = _lauf(cfg, fake, sender)

    assert code == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert datei.read_bytes() == b"unangetastet"
    assert not (cfg.state.pfad / "state.json").exists()
    assert _status(cfg)["status"] == "state_reparatur_erforderlich"
    assert _status(cfg)["grund"] == "state_fehlt"


def test_fehlender_state_mit_sent_datei_blockiert(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    (cfg.state.pfad / "sent").mkdir(parents=True)
    (cfg.state.pfad / "sent" / "EURUSD_M15_20250102.csv").write_bytes(b"alt")
    sender = FakeSender()

    assert _lauf(cfg, sender=sender) == 5
    assert sender.aufrufe == []


def test_kaputter_state_blockiert_ohne_bak_automatik(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    cfg.state.pfad.mkdir(parents=True)
    (cfg.state.pfad / "state.json").write_text("{kaputt", encoding="utf-8")
    (cfg.state.pfad / "state.json.bak").write_text(
        json.dumps({"schema": 1, "config_hash": cfg.config_hash,
                    "serien": {}, "uploads": {}}), encoding="utf-8")
    (cfg.state.pfad / "staging").mkdir()
    (cfg.state.pfad / "staging" / "EURUSD_M15_20250102.csv").write_bytes(b"x")
    sender = FakeSender()

    assert _lauf(cfg, sender=sender) == 5
    assert sender.aufrufe == []
    assert (cfg.state.pfad / "state.json").read_text(encoding="utf-8") == "{kaputt"


def test_hash_mismatch_im_staging_blockiert_ohne_neu_export(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    dateiname = "EURUSD_M15_20250102.csv"
    (cfg.state.pfad / "staging").mkdir(parents=True)
    datei = cfg.state.pfad / "staging" / dateiname
    datei.write_bytes(b"veraendert")
    _state_schreiben(cfg, {f"EURUSD|M15|2025-01-02": _upload(
        dateiname, hashlib.sha256(b"erwartet").hexdigest())})
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert datei.read_bytes() == b"veraendert"
    assert _status(cfg)["grund"] == "hash_mismatch"


def test_hash_mismatch_im_sent_blockiert(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    dateiname = "EURUSD_M15_20250102.csv"
    (cfg.state.pfad / "sent").mkdir(parents=True)
    (cfg.state.pfad / "sent" / dateiname).write_bytes(b"veraendert")
    _state_schreiben(cfg, {f"EURUSD|M15|2025-01-02": _upload(
        dateiname, hashlib.sha256(b"erwartet").hexdigest(), status="erfolgreich",
        pfad=f"sent/{dateiname}")})
    sender = FakeSender()

    assert _lauf(cfg, sender=sender) == 5
    assert sender.aufrufe == []


def test_fehlende_staging_datei_bei_offenem_zustand_blockiert(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    dateiname = "EURUSD_M15_20250102.csv"
    _state_schreiben(cfg, {f"EURUSD|M15|2025-01-02": _upload(
        dateiname, hashlib.sha256(b"erwartet").hexdigest())})
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert _status(cfg)["grund"] == "datei_fehlt"


def test_state_fehlt_und_ordner_leer_verlangt_init(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    sender = FakeSender()
    assert _lauf(cfg, sender=sender) == 5
    assert sender.aufrufe == []
    assert not (cfg.state.pfad / "state.json").exists()

    assert modul.main(["--config", str(cfg.pfad), "--init-state"]) == 0
    assert (cfg.state.pfad / "state.json").is_file()


def test_wartender_upload_wird_ohne_neu_export_fortgesetzt(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    body = (
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n"
        "2025.01.02\t23:45:00\t1.1\t1.2\t1.0\t1.15\t10\t0\t2\n"
    ).encode("utf-8")
    dateiname = "EURUSD_M15_20250102.csv"
    (cfg.state.pfad / "staging").mkdir(parents=True)
    (cfg.state.pfad / "staging" / dateiname).write_bytes(body)
    _state_schreiben(cfg, {f"EURUSD|M15|2025-01-02": _upload(
        dateiname, hashlib.sha256(body).hexdigest())})
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 0
    assert fake.abrufe == []
    assert fake.positionen == []
    assert len(sender.aufrufe) == 1
    assert sender.aufrufe[0][1] == body
    eintrag = json.loads((cfg.state.pfad / "state.json").read_text(encoding="utf-8"))["uploads"][
        "EURUSD|M15|2025-01-02"]
    assert eintrag["status"] == "erfolgreich"


def test_konfigurationswechsel_blockiert_vor_mt5_und_http(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    cfg.state.pfad.mkdir(parents=True)
    (cfg.state.pfad / "state.json").write_text(json.dumps({
        "schema": 1, "config_hash": "andere-konfiguration",
        "serien": {}, "uploads": {},
    }), encoding="utf-8")
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 3
    assert fake.abrufe == []
    assert sender.aufrufe == []


def test_belegtes_lock_beendet_ohne_upload(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    _state_schreiben(cfg, {})
    sperre = modul.Dateisperre(cfg.state.pfad / "lock")
    assert sperre.erwerben()
    fake = FakeMT5()
    sender = FakeSender()
    try:
        assert _lauf(cfg, fake, sender) == 0
    finally:
        sperre.freigeben()
    assert fake.abrufe == []
    assert sender.aufrufe == []


def test_lockfehler_ist_fail_closed(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    _state_schreiben(cfg, {})
    (cfg.state.pfad / "lock").mkdir()
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert _status(cfg)["grund"] == "lock_fehler"


def test_unbekannter_upload_status_blockiert(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    dateiname = "EURUSD_M15_20250102.csv"
    _state_schreiben(cfg, {f"EURUSD|M15|2025-01-02": _upload(
        dateiname, hashlib.sha256(b"erwartet").hexdigest(), status="kaputt")})
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert _status(cfg)["grund"] == "state_unlesbar"


def test_verbrauchtes_versuchsbudget_blockiert_vor_http(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    body = (
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n"
        "2025.01.02\t23:45:00\t1.1\t1.2\t1.0\t1.15\t10\t0\t2\n"
    ).encode("utf-8")
    dateiname = "EURUSD_M15_20250102.csv"
    (cfg.state.pfad / "staging").mkdir(parents=True)
    (cfg.state.pfad / "staging" / dateiname).write_bytes(body)
    eintrag = _upload(dateiname, hashlib.sha256(body).hexdigest())
    eintrag["versuche"] = 6
    _state_schreiben(cfg, {f"EURUSD|M15|2025-01-02": eintrag})
    fake = FakeMT5()
    sender = FakeSender()

    assert _lauf(cfg, fake, sender) == 3
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert json.loads((cfg.state.pfad / "state.json").read_text(encoding="utf-8"))[
        "uploads"]["EURUSD|M15|2025-01-02"]["grund"] == "budget"


def _intraday_record(tag: str, sha: str, *, status: str = "wartend",
                     pfad: str | None = None) -> dict:
    dateiname = f"EURUSD_M15_{tag.replace('-', '')}.csv"
    return {
        "symbol": "EURUSD", "zeitrahmen": "M15", "handelstag": tag,
        "dateiname": dateiname, "sha256": sha,
        "staged_path": pfad or f"intraday/{dateiname}", "status": status,
        "versuche": 0, "letzte_kerze": f"{tag}T23:45:00",
    }


def test_alter_state_ohne_intraday_bereich_bleibt_lesbar(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    cfg.state.pfad.mkdir(parents=True, exist_ok=True)
    (cfg.state.pfad / "state.json").write_text(json.dumps({
        "schema": 1, "config_hash": cfg.config_hash,
        "serien": {}, "uploads": {},
    }), encoding="utf-8")

    zustand = modul._lade_zustand(cfg)

    assert zustand["uploads"] == {}
    assert zustand["intraday"] == {}


def test_fehlender_state_mit_intraday_datei_blockiert_vor_mt5_und_http(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    ordner = cfg.state.pfad / "intraday"
    ordner.mkdir(parents=True)
    (ordner / "EURUSD_M15_20250102.csv").write_bytes(b"unangetastet")
    fake = FakeMT5()
    sender = FakeSender()

    code = modul.run_intraday(cfg, mt5=fake, sender=sender, jetzt=JETZT,
                              schlaf=lambda _s: None, token=TOKEN)

    assert code == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    assert (ordner / "EURUSD_M15_20250102.csv").read_bytes() == b"unangetastet"
    status = json.loads(
        (cfg.state.pfad / "status_intraday.json").read_text(encoding="utf-8")
    )
    assert status["status"] == "state_reparatur_erforderlich"
    assert status["grund"] == "state_fehlt"


def test_intraday_hash_mismatch_blockiert_vor_mt5_und_http(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    dateiname = "EURUSD_M15_20250102.csv"
    (cfg.state.pfad / "intraday").mkdir(parents=True)
    (cfg.state.pfad / "intraday" / dateiname).write_bytes(b"veraendert")
    eintrag = _upload(dateiname, hashlib.sha256(b"erwartet").hexdigest(),
                      pfad=f"intraday/{dateiname}")
    _state_schreiben(cfg, {}, {"EURUSD|M15|2025-01-02": eintrag})
    fake = FakeMT5()
    sender = FakeSender()

    code = modul.run_intraday(cfg, mt5=fake, sender=sender, jetzt=JETZT,
                              schlaf=lambda _s: None, token=TOKEN)

    assert code == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    status = json.loads(
        (cfg.state.pfad / "status_intraday.json").read_text(encoding="utf-8")
    )
    assert status["status"] == "state_reparatur_erforderlich"
    assert status["grund"] == "hash_mismatch"


def test_alter_offener_intraday_record_blockiert_nicht_dauerhaft(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    root = cfg.state.pfad
    ordner = root / "intraday"
    ordner.mkdir(parents=True)
    alt_body = b"alter-offener-snapshot"
    alt_sha = hashlib.sha256(alt_body).hexdigest()
    alt_datei = ordner / "EURUSD_M15_20250101.csv"
    alt_datei.write_bytes(alt_body)
    erfolg_body = b"alter-erfolgreicher-snapshot"
    erfolg_datei = ordner / "EURUSD_M15_20241230.csv"
    erfolg_datei.write_bytes(erfolg_body)
    _state_schreiben(cfg, {}, {
        "EURUSD|M15|2025-01-01": _intraday_record("2025-01-01", alt_sha),
        "EURUSD|M15|2024-12-30": _intraday_record(
            "2024-12-30", hashlib.sha256(erfolg_body).hexdigest(),
            status="erfolgreich",
        ),
    })
    alt_ts = (datetime.now(timezone.utc) - timedelta(days=60)).timestamp()
    os.utime(alt_datei, (alt_ts, alt_ts))
    os.utime(erfolg_datei, (alt_ts, alt_ts))

    zustand = modul._lade_zustand(cfg)
    modul._aufraeumen(cfg, zustand)
    assert alt_datei.is_file()  # offener Record schuetzt seine Datei
    assert not erfolg_datei.exists()  # erfolgreicher Record wird aufgeraeumt

    fake = FakeMT5()
    sender = FakeSender()
    assert modul.run_intraday(cfg, mt5=fake, sender=sender, jetzt=JETZT,
                              schlaf=lambda _s: None, token=TOKEN) == 0
    eintrag = json.loads(
        (root / "state.json").read_text(encoding="utf-8")
    )["intraday"]["EURUSD|M15|2025-01-01"]
    assert eintrag["status"] == "blockiert"
    assert eintrag["grund"] == "nicht_mehr_aktuell"
    # Auch der naechste Lauf bleibt ohne Datei-Fehler und Exit 5.
    assert modul.run_intraday(cfg, mt5=fake, sender=sender, jetzt=JETZT,
                              schlaf=lambda _s: None, token=TOKEN) == 0


def test_offener_intraday_upload_mit_quarantaene_pfad_blockiert(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))
    dateiname = "EURUSD_M15_20250102.csv"
    (cfg.state.pfad / "quarantine").mkdir(parents=True)
    body = b"quarantaene"
    (cfg.state.pfad / "quarantine" / dateiname).write_bytes(body)
    _state_schreiben(cfg, {}, {
        "EURUSD|M15|2025-01-02": _intraday_record(
            "2025-01-02", hashlib.sha256(body).hexdigest(),
            pfad=f"quarantine/{dateiname}",
        ),
    })
    fake = FakeMT5()
    sender = FakeSender()

    code = modul.run_intraday(cfg, mt5=fake, sender=sender, jetzt=JETZT,
                              schlaf=lambda _s: None, token=TOKEN)

    assert code == 5
    assert fake.abrufe == []
    assert sender.aufrufe == []
    status = json.loads(
        (cfg.state.pfad / "status_intraday.json").read_text(encoding="utf-8")
    )
    assert status["grund"] == "state_unlesbar"


def test_frische_lehnt_kerze_eines_anderen_handelstags_ab(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path))

    with pytest.raises(modul.SerienFehler) as fehler:
        modul._pruefe_frische_zeit(
            datetime(2025, 1, 1, 23, 45), date(2025, 1, 2), "M15", cfg, JETZT
        )

    assert fehler.value.grund == "fremder_tag"
