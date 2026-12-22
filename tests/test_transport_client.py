"""Tests für den Windows-Transportclient ohne echtes MT5 und ohne Netz."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import threading
import tomllib
from datetime import date, datetime, time, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JETZT = datetime(2025, 1, 3, 0, 15, tzinfo=timezone.utc)
FRUEH_JETZT = datetime(2025, 1, 2, 23, 15, tzinfo=timezone.utc)
INTRADAY_JETZT = datetime(2025, 1, 2, 15, 0, tzinfo=timezone.utc)
TOKEN = "transport-client-test-token"  # noqa: S105


def _modul():
    name = "transport_client_test"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "transport_client.py")
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    sys.modules[name] = modul
    spec.loader.exec_module(modul)
    return modul


def _konfiguration(tmp_path: Path, *, url: str = "https://orakel.example/api/daten/import",
                    zeitrahmen: str = '"M15"', symbole: str = '"EURUSD"',
                    zeitzone: str | None = '"UTC"', min_pro_symbol: str = "",
                    fruehschluss: str = "") -> Path:
    pfad = tmp_path / "transport.toml"
    zone_zeile = "" if zeitzone is None else f"server_zeitzone = {zeitzone}\n"
    min_pro_block = (
        f"[export.min_kerzen_pro_symbol]\n{min_pro_symbol}\n"
        if min_pro_symbol else ""
    )
    frueh_block = f"{fruehschluss}\n" if fruehschluss else ""
    pfad.write_text(
        f'''
[endpoint]
url = "{url}"
key_id = "windows-1"
token_env = "ORAKEL_TRANSPORT_TOKEN"
timeout_sekunden = 5
max_bytes = 5242880

[export]
symbole = [{symbole}]
zeitrahmen = [{zeitrahmen}]
{zone_zeile}
min_kerzen_pro_tag = {{ M15 = 90, H1 = 20 }}
max_alter_stunden = {{ M15 = 4, H1 = 24 }}
lookback_tage = 10
{min_pro_block}{frueh_block}
[state]
pfad = "{(tmp_path / 'state').as_posix()}"
sent_aufbewahrung_tage = 30
quarantaene_aufbewahrung_tage = 90
logs_aufbewahrung_tage = 30

[retry]
http_versuche = 2
basis_sekunden = 0
retry_after_max_sekunden = 120
jitter_sekunden = 0
''',
        encoding="utf-8",
    )
    return pfad


def _bars(tag: str, anzahl: int = 96, *, minuten: int = 15,
          start_stunde: int = 0) -> list[dict]:
    start = (datetime.fromisoformat(tag + "T00:00:00").replace(tzinfo=timezone.utc)
             + timedelta(hours=start_stunde))
    return [
        {
            "time": int((start + timedelta(minutes=minuten * i)).timestamp()),
            "open": 1.10 + i / 10000,
            "high": 1.11 + i / 10000,
            "low": 1.09 + i / 10000,
            "close": 1.105 + i / 10000,
            "tick_volume": 10,
            "real_volume": 0,
            "spread": 2,
        }
        for i in range(anzahl)
    ]


class FakeMT5:
    TIMEFRAME_M15 = 15
    TIMEFRAME_H1 = 16385

    def __init__(self, tage: dict[str, list[dict]] | None = None, *,
                 tick: str | None = "2025-01-02T23:45:00", symbol_ok: bool = True,
                 tage_pro_symbol: dict[str, dict[str, list[dict]]] | None = None):
        self.tage = tage or {}
        self.tage_pro_symbol = tage_pro_symbol or {}
        self.tick = tick
        self.symbol_ok = symbol_ok
        self.abrufe: list[tuple[int, int]] = []
        self.positionen: list[tuple[str, int]] = []
        self.beendet = False

    def _tage_fuer(self, symbol: str) -> dict[str, list[dict]]:
        return self.tage_pro_symbol.get(symbol, self.tage)

    def initialize(self, **kwargs) -> bool:
        return True

    def shutdown(self) -> None:
        self.beendet = True

    def symbol_select(self, symbol: str, an: bool) -> bool:
        return self.symbol_ok

    def symbol_info_tick(self, symbol: str):
        if self.tick is None:
            return None
        return {"time": int(datetime.fromisoformat(self.tick).replace(tzinfo=timezone.utc).timestamp())}

    def copy_rates_from_pos(self, symbol: str, rahmen: int, start: int, anzahl: int):
        self.positionen.append((symbol, rahmen))
        for tag in sorted(self._tage_fuer(symbol)):
            return self._tage_fuer(symbol)[tag][-1:]
        return []

    def copy_rates_range(self, symbol: str, rahmen: int, anfang: int, ende: int):
        self.abrufe.append((anfang, ende))
        tag = datetime.fromtimestamp(anfang, tz=timezone.utc).date().isoformat()
        return self._tage_fuer(symbol).get(tag, [])


class FakeSender:
    def __init__(self, antworten: list[object] | None = None):
        self.antworten = list(antworten or [])
        self.aufrufe: list[tuple[str, bytes, dict[str, str], float]] = []

    def send(self, url: str, body: bytes, headers: dict[str, str], timeout: float):
        self.aufrufe.append((url, body, headers, timeout))
        if self.antworten:
            antwort = self.antworten.pop(0)
        else:
            antwort = _erfolg()
        if callable(antwort):
            return antwort(body, headers)
        return antwort


def _antwort(status: int, code: str, *, extra: dict | None = None,
             headers: dict[str, str] | None = None):
    daten = {"ok": status == 200, "code": code, **(extra or {})}
    from transport_client_test import HttpAntwort  # type: ignore[import-not-found]

    return HttpAntwort(status, headers or {}, json.dumps(daten).encode("utf-8"))


def _erfolg(code: str = "importiert", *, warnungen: list[str] | None = None):
    def antwort(body: bytes, headers: dict[str, str]):
        from transport_client_test import HttpAntwort  # type: ignore[import-not-found]

        return HttpAntwort(200, {}, json.dumps({
            "ok": True,
            "code": code,
            "sha256": hashlib.sha256(body).hexdigest(),
            "warnungen": warnungen or [],
        }).encode("utf-8"))
    return antwort


def _lauf(modul, cfg, fake_mt5, sender, *, token: str | None = TOKEN,
          jetzt: datetime | None = None):
    schlaf: list[float] = []
    code = modul.run(cfg, mt5=fake_mt5, sender=sender, jetzt=jetzt or JETZT,
                     schlaf=schlaf.append, token=token)
    return code, schlaf


def _lauf_intraday(modul, cfg, fake_mt5, sender, *, token: str | None = TOKEN,
                   jetzt: datetime | None = None):
    schlaf: list[float] = []
    code = modul.run_intraday(cfg, mt5=fake_mt5, sender=sender,
                              jetzt=jetzt or INTRADAY_JETZT,
                              schlaf=schlaf.append, token=token)
    return code, schlaf


def _state(cfg) -> dict:
    return json.loads((cfg.state.pfad / "state.json").read_text(encoding="utf-8"))


def _cfg(tmp_path: Path, **kwargs):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(tmp_path, **kwargs))
    assert modul._initialisiere_state(cfg) == 0
    return cfg


def test_tagesblock_wird_mit_hash_und_pflichtheadern_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 0
    assert len(sender.aufrufe) == 1
    url, body, headers, timeout = sender.aufrufe[0]
    assert url == cfg.endpoint.url
    assert timeout == 5
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert headers["X-Orakel-Key-Id"] == "windows-1"
    assert headers["X-Orakel-Content-SHA256"] == hashlib.sha256(body).hexdigest()
    assert headers["X-Orakel-Dateiname"] == "EURUSD_M15_20250102.csv"
    assert headers["Content-Type"] == "text/csv"
    assert headers["Content-Length"] == str(len(body))
    zeilen = body.decode("utf-8").splitlines()
    assert zeilen[0] == (
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>"
        "\t<TICKVOL>\t<VOL>\t<SPREAD>"
    )
    assert len(zeilen) == 97
    assert zeilen[1].startswith("2025.01.02\t00:00:00")
    assert zeilen[-1].startswith("2025.01.02\t23:45:00")
    hoch = _state(cfg)
    eintrag = next(iter(hoch["uploads"].values()))
    assert eintrag["status"] == "erfolgreich"
    assert eintrag["sha256"] == hashlib.sha256(body).hexdigest()
    assert (cfg.state.pfad / "sent" / "EURUSD_M15_20250102.csv").is_file()
    assert TOKEN not in (cfg.state.pfad / "state.json").read_text(encoding="utf-8")


def test_zweiter_lauf_laedt_erfolgreichen_tag_nicht_erneut_hoch(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender()

    assert _lauf(modul, cfg, fake, sender)[0] == 0
    assert _lauf(modul, cfg, fake, sender)[0] == 0

    assert len(sender.aufrufe) == 1


def test_unvollstaendiger_tag_wird_nicht_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 50)})
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 2
    assert sender.aufrufe == []
    assert not (cfg.state.pfad / "staging" / "EURUSD_M15_20250102.csv").exists()


def test_us500_kuerzerer_handelstag_mit_symbol_mindestkerzen_wird_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path, symbole='"US500"', min_pro_symbol="US500 = { M15 = 70 }")
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 88)})
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 0
    assert len(sender.aufrufe) == 1
    assert sender.aufrufe[0][2]["X-Orakel-Dateiname"] == "US500_M15_20250102.csv"


def test_fruehschluss_am_selben_tag_wird_vor_ablauf_der_frische_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss='[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00" }',
    )
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 76, start_stunde=1)},
                   tick="2025-01-02T19:45:00")
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender, jetzt=FRUEH_JETZT)

    assert code == 0
    assert len(sender.aufrufe) == 1
    assert sender.aufrufe[0][2]["X-Orakel-Dateiname"] == "US500_M15_20250102.csv"
    assert next(iter(_state(cfg)["uploads"].values()))["letzte_kerze"] == "2025-01-02T19:45:00"


def test_fruehschluss_halbtag_wird_mit_begrenztem_mindestziel_gesendet(tmp_path):
    modul = _modul()
    jetzt = datetime(2025, 1, 2, 17, 15, tzinfo=timezone.utc)
    cfg = _cfg(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss=(
            '[export.fruehschluss.US500]\n'
            '"2025-01-02" = { schluss = "17:00", mindest_kerzen = { M15 = 60 } }'
        ),
    )
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 61, start_stunde=1)},
                   tick="2025-01-02T16:00:00")
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender, jetzt=jetzt)

    assert code == 0
    assert len(sender.aufrufe) == 1
    assert sender.aufrufe[0][2]["X-Orakel-Dateiname"] == "US500_M15_20250102.csv"


def test_intraday_m15_snapshot_wird_waehrend_der_sitzung_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 20, start_stunde=10)},
                   tick="2025-01-02T14:45:00")
    sender = FakeSender()

    code, schlaf = _lauf_intraday(modul, cfg, fake, sender)

    assert code == 0
    assert schlaf == []
    assert len(sender.aufrufe) == 1
    url, body, headers, timeout = sender.aufrufe[0]
    assert url == cfg.endpoint.url
    assert timeout == 5
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert headers["X-Orakel-Dateiname"] == "EURUSD_M15_20250102.csv"
    assert headers["X-Orakel-Content-SHA256"] == hashlib.sha256(body).hexdigest()
    zeilen = body.decode("utf-8").splitlines()
    assert len(zeilen) == 21  # Teilblock, deutlich unter min_kerzen_pro_tag
    assert zeilen[-1].startswith("2025.01.02\t14:45:00")
    hoch = _state(cfg)
    assert hoch["uploads"] == {}
    eintrag = hoch["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag["status"] == "erfolgreich"
    assert eintrag["sha256"] == hashlib.sha256(body).hexdigest()
    assert eintrag["staged_path"] == "intraday/EURUSD_M15_20250102.csv"
    datei = cfg.state.pfad / "intraday" / "EURUSD_M15_20250102.csv"
    assert datei.read_bytes() == body
    assert hoch["serien"]["EURUSD|M15"]["letzter_intraday_handelstag"] == "2025-01-02"
    assert "letzter_erfolgreicher_handelstag" not in hoch["serien"]["EURUSD|M15"]
    status = json.loads(
        (cfg.state.pfad / "status_intraday.json").read_text(encoding="utf-8")
    )
    assert status["status"] == "erfolg"
    assert status["details"]["modus"] == "intraday"
    assert status["details"]["codes"] == [0]
    assert json.loads(
        (cfg.state.pfad / "status.json").read_text(encoding="utf-8")
    )["details"]["hinweis"] == "leerer Zustand angelegt"


def test_intraday_unveraenderter_snapshot_wird_nicht_doppelt_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    bars = _bars("2025-01-02", 20, start_stunde=10)
    fake = FakeMT5({"2025-01-02": bars}, tick="2025-01-02T14:45:00")
    sender = FakeSender()

    assert _lauf_intraday(modul, cfg, fake, sender)[0] == 0
    assert _lauf_intraday(modul, cfg, fake, sender)[0] == 0
    assert len(sender.aufrufe) == 1

    geaendert = [dict(bar) for bar in bars]
    geaendert[-1]["close"] += 0.01
    geaendert[-1]["high"] += 0.01
    fake_update = FakeMT5({"2025-01-02": geaendert}, tick="2025-01-02T14:45:00")
    assert _lauf_intraday(modul, cfg, fake_update, sender)[0] == 0

    assert len(sender.aufrufe) == 2
    assert sender.aufrufe[0][1] != sender.aufrufe[1][1]
    assert sender.aufrufe[1][2]["X-Orakel-Dateiname"] == "EURUSD_M15_20250102.csv"
    eintrag = _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag["sha256"] == hashlib.sha256(sender.aufrufe[1][1]).hexdigest()
    datei = cfg.state.pfad / "intraday" / "EURUSD_M15_20250102.csv"
    assert datei.read_bytes() == sender.aufrufe[1][1]


def test_intraday_laufende_kerze_wird_nicht_exportiert(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    bars = _bars("2025-01-02", 20, start_stunde=10)
    fake = FakeMT5({"2025-01-02": bars}, tick="2025-01-02T14:45:00")
    sender = FakeSender()
    jetzt = datetime(2025, 1, 2, 14, 50, tzinfo=timezone.utc)

    assert _lauf_intraday(modul, cfg, fake, sender, jetzt=jetzt)[0] == 0
    assert len(sender.aufrufe) == 1
    zeilen = sender.aufrufe[0][1].decode("utf-8").splitlines()
    assert len(zeilen) == 20  # Kopf plus 19 abgeschlossene Kerzen
    assert zeilen[-1].startswith("2025.01.02\t14:30:00")
    eintrag = _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag["letzte_kerze"] == "2025-01-02T14:30:00"

    laufend = [dict(bar) for bar in bars]
    laufend[-1]["close"] += 0.01
    laufend[-1]["high"] += 0.01
    laufend[-1]["tick_volume"] += 1
    fake_update = FakeMT5({"2025-01-02": laufend}, tick="2025-01-02T14:50:00")
    assert _lauf_intraday(modul, cfg, fake_update, sender, jetzt=jetzt)[0] == 0
    assert len(sender.aufrufe) == 1
    assert _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]["sha256"] == eintrag["sha256"]


def test_intraday_veralteter_snapshot_wird_nicht_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 20, start_stunde=10)},
                   tick="2025-01-02T14:45:00")
    sender = FakeSender()
    jetzt = datetime(2025, 1, 2, 20, 0, tzinfo=timezone.utc)  # 5 h 15 min alt

    code, schlaf = _lauf_intraday(modul, cfg, fake, sender, jetzt=jetzt)

    assert code == 0
    assert schlaf == []
    assert sender.aufrufe == []
    assert _state(cfg)["intraday"] == {}
    status = json.loads(
        (cfg.state.pfad / "status_intraday.json").read_text(encoding="utf-8")
    )
    assert status["status"] == "erfolg"
    log = (cfg.state.pfad / "logs" / "transport.jsonl").read_text(encoding="utf-8")
    assert "intraday_uebersprungen" in log
    assert "daten_veraltet" in log


def test_intraday_veralteter_block_schliesst_offenen_record(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 20, start_stunde=10)},
                   tick="2025-01-02T14:45:00")
    sender = FakeSender([
        _antwort(500, "interner_fehler"),
        _antwort(500, "interner_fehler"),
    ])
    assert _lauf_intraday(modul, cfg, fake, sender)[0] == 2
    assert _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]["status"] == "wartend"

    sender2 = FakeSender()
    jetzt = datetime(2025, 1, 2, 20, 0, tzinfo=timezone.utc)  # 5 h 15 min alt
    code, _ = _lauf_intraday(modul, cfg, fake, sender2, jetzt=jetzt)

    assert code == 0
    assert sender2.aufrufe == []
    eintrag = _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag["status"] == "blockiert"
    assert eintrag["grund"] == "daten_veraltet"


def test_intraday_nutzt_serverzeitzone_und_sommerzeit(tmp_path):
    modul = _modul()
    ordner_frisch = tmp_path / "frisch"
    ordner_frisch.mkdir()
    cfg = _cfg(ordner_frisch, zeitzone='"Europe/Athens"')
    fake = FakeMT5({"2025-07-02": _bars("2025-07-02", 20, start_stunde=10)},
                   tick="2025-07-02T14:45:00")
    sender = FakeSender()
    jetzt_frisch = datetime(2025, 7, 2, 11, 50, tzinfo=timezone.utc)  # 14:50 EEST

    code, _ = _lauf_intraday(modul, cfg, fake, sender, jetzt=jetzt_frisch)

    assert code == 0
    assert len(sender.aufrufe) == 1
    assert sender.aufrufe[0][2]["X-Orakel-Dateiname"] == "EURUSD_M15_20250702.csv"
    eintrag = _state(cfg)["intraday"]["EURUSD|M15|2025-07-02"]
    assert eintrag["letzte_kerze"] == "2025-07-02T14:30:00"

    ordner_alt = tmp_path / "alt"
    ordner_alt.mkdir()
    cfg_alt = _cfg(ordner_alt, zeitzone='"Europe/Athens"')
    sender_alt = FakeSender()
    jetzt_alt = datetime(2025, 7, 2, 15, 46, tzinfo=timezone.utc)  # 18:46 EEST
    code_alt, _ = _lauf_intraday(modul, cfg_alt, fake, sender_alt, jetzt=jetzt_alt)

    assert code_alt == 0
    assert sender_alt.aufrufe == []
    assert _state(cfg_alt)["intraday"] == {}


def test_intraday_ohne_heutige_kerzen_ueberspringt_ohne_alarm(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 96)})
    sender = FakeSender()

    code, _ = _lauf_intraday(modul, cfg, fake, sender, jetzt=JETZT)

    assert code == 0
    assert sender.aufrufe == []
    assert _state(cfg)["uploads"] == {}
    assert _state(cfg)["intraday"] == {}
    log = (cfg.state.pfad / "logs" / "transport.jsonl").read_text(encoding="utf-8")
    assert "keine_kerzen" in log


def test_intraday_bootstrap_und_server_frische_bleiben_blockiert(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 20, start_stunde=10)},
                   tick="2025-01-02T14:45:00")
    sender = FakeSender([_antwort(409, "bootstrap_erforderlich")])

    code, schlaf = _lauf_intraday(modul, cfg, fake, sender)

    assert code == 3
    assert schlaf == []
    assert len(sender.aufrufe) == 1
    eintrag = _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag["status"] == "blockiert"
    assert eintrag["grund"] == "bootstrap"
    assert eintrag["versuche"] == 1
    # Derselbe unveränderte Snapshot löst keinen erneuten Bootstrap-Versuch aus.
    assert _lauf_intraday(modul, cfg, fake, sender)[0] == 3
    assert len(sender.aufrufe) == 1

    tmp_path2 = tmp_path / "server"
    tmp_path2.mkdir()
    cfg2 = _cfg(tmp_path2)
    sender2 = FakeSender([_antwort(409, "daten_veraltet")])
    code2, _ = _lauf_intraday(modul, cfg2, fake, sender2)
    assert code2 == 3
    assert len(sender2.aufrufe) == 1
    eintrag2 = _state(cfg2)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag2["status"] == "blockiert"
    assert eintrag2["grund"] == "daten_veraltet"


def test_intraday_transient_bleibt_wartend_und_wird_fortgesetzt(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 20, start_stunde=10)},
                   tick="2025-01-02T14:45:00")
    sender = FakeSender([
        _antwort(500, "interner_fehler"),
        _antwort(500, "interner_fehler"),
    ])

    code, _ = _lauf_intraday(modul, cfg, fake, sender)

    assert code == 2
    assert len(sender.aufrufe) == 2
    eintrag = _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag["status"] == "wartend"
    assert eintrag["grund"] == "server_500"

    sender2 = FakeSender()
    code2, _ = _lauf_intraday(modul, cfg, fake, sender2)
    assert code2 == 0
    assert len(sender2.aufrufe) == 1
    eintrag2 = _state(cfg)["intraday"]["EURUSD|M15|2025-01-02"]
    assert eintrag2["status"] == "erfolgreich"
    assert eintrag2["versuche"] == 3


def test_intraday_ueberspringt_nach_erfolgreichem_fruehschluss_tagesblock(tmp_path):
    modul = _modul()
    cfg = _cfg(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss='[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00" }',
    )
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 76, start_stunde=1)},
                   tick="2025-01-02T19:45:00")
    sender = FakeSender()

    assert _lauf(modul, cfg, fake, sender, jetzt=FRUEH_JETZT)[0] == 0
    assert len(sender.aufrufe) == 1
    assert _lauf_intraday(modul, cfg, fake, sender, jetzt=FRUEH_JETZT)[0] == 0

    assert len(sender.aufrufe) == 1
    hoch = _state(cfg)
    assert "US500|M15|2025-01-02" in hoch["uploads"]
    assert hoch["intraday"] == {}


def test_intraday_cli_flag_waehlt_intraday_modus(tmp_path, monkeypatch):
    modul = _modul()
    pfad = _konfiguration(tmp_path)
    aufrufe: list[str] = []
    monkeypatch.setattr(modul, "run_intraday", lambda cfg: aufrufe.append("intraday") or 7)
    monkeypatch.setattr(modul, "run", lambda cfg: aufrufe.append("tagesblock") or 8)

    assert modul.main(["--config", str(pfad), "--intraday"]) == 7
    assert aufrufe == ["intraday"]


def test_fruehschluss_greift_nicht_vor_schluss_oder_bei_normalem_handel(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss='[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00" }',
    ))
    frueh = FakeMT5({"2025-01-02": _bars("2025-01-02", 76, start_stunde=1)})
    vor_schluss = datetime(2025, 1, 2, 20, 30, tzinfo=timezone.utc)
    assert modul._fruehschluss_zieltag(frueh, "US500", "M15", cfg, vor_schluss) is None
    normal = FakeMT5({"2025-01-02": _bars("2025-01-02", 92, start_stunde=1)})
    assert modul._fruehschluss_zieltag(normal, "US500", "M15", cfg, FRUEH_JETZT) is None


def test_fruehschluss_um_mitternacht_bleibt_durch_frische_blockiert(tmp_path):
    modul = _modul()
    cfg = _cfg(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss='[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00" }',
    )
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 76, start_stunde=1)})
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender, jetzt=JETZT)

    assert code == 3
    assert sender.aufrufe == []
    eintrag = next(iter(_state(cfg)["uploads"].values()))
    assert eintrag["status"] == "blockiert"
    assert eintrag["grund"] == "daten_veraltet"


def test_fruehschluss_mindestkerzen_bleiben_aktiv_und_je_tag_und_zeitrahmen_begrenzt(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(
        tmp_path,
        zeitrahmen='"M15", "H1"',
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss=(
            '[export.fruehschluss.US500]\n'
            '"2025-01-02" = { schluss = "17:00", mindest_kerzen = { M15 = 60 } }'
        ),
    ))
    assert modul._mindest_kerzen(cfg, "US500", "M15", date(2025, 1, 2)) == 60
    assert modul._mindest_kerzen(cfg, "US500", "H1", date(2025, 1, 2)) == 20
    assert modul._mindest_kerzen(cfg, "US500", "M15", date(2025, 1, 3)) == 70
    assert modul._mindest_kerzen(cfg, "US500", "H1", date(2025, 1, 3)) == 20
    mit = modul._kerzen_aus_roh(_bars("2025-01-02", 61, start_stunde=1))
    modul._pruefe_tagesblock(mit, date(2025, 1, 2), "M15", cfg, symbol="US500")
    zu_wenig = modul._kerzen_aus_roh(_bars("2025-01-02", 59, start_stunde=1))
    with pytest.raises(modul.TransientFehler):
        modul._pruefe_tagesblock(zu_wenig, date(2025, 1, 2), "M15", cfg, symbol="US500")
    with pytest.raises(modul.TransientFehler):
        modul._pruefe_tagesblock(mit, date(2025, 1, 3), "M15", cfg, symbol="US500")


def test_fruehschluss_wird_validiert_und_aendert_den_config_hash_nicht(tmp_path):
    modul = _modul()
    ohne = modul.load_config(_konfiguration(
        tmp_path, symbole='"US500"', min_pro_symbol="US500 = { M15 = 70 }"))
    mit = modul.load_config(_konfiguration(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss='[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00" }',
    ))
    assert mit.config_hash == ohne.config_hash
    assert mit.export.fruehschluss["US500"]["2025-01-02"].schluss == time(21, 0)
    for schlecht in (
        '[export.fruehschluss.XAUUSD]\n"2025-01-02" = { schluss = "21:00" }',
        '[export.fruehschluss.US500]\n"2025-13-01" = { schluss = "21:00" }',
        '[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "25:00" }',
        '[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00", extra = 1 }',
        '[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00", mindest_kerzen = 0 }',
        '[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00", mindest_kerzen = {} }',
        '[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00", mindest_kerzen = { H1 = 20 } }',
        '[export.fruehschluss.US500]\n"2025-01-02" = { schluss = "21:00", mindest_kerzen = { M15 = 0 } }',
    ):
        with pytest.raises(modul.KonfigurationsFehler):
            modul.load_config(_konfiguration(
                tmp_path, symbole='"US500"', fruehschluss=schlecht))


def test_fruehschluss_nutzt_serverzeitzone_und_sommerzeit(tmp_path):
    modul = _modul()
    cfg = modul.load_config(_konfiguration(
        tmp_path,
        symbole='"US500"',
        zeitzone='"Europe/Athens"',
        fruehschluss='[export.fruehschluss.US500]\n"2025-07-02" = { schluss = "21:00" }',
    ))
    fake = FakeMT5({"2025-07-02": _bars("2025-07-02", 76, start_stunde=1)})
    vorher = datetime(2025, 7, 2, 17, 45, tzinfo=timezone.utc)  # 20:45 EEST
    assert modul._fruehschluss_zieltag(fake, "US500", "M15", cfg, vorher) is None
    jetzt = datetime(2025, 7, 2, 18, 15, tzinfo=timezone.utc)  # 21:15 EEST
    ziel = modul._fruehschluss_zieltag(fake, "US500", "M15", cfg, jetzt)
    assert ziel is not None
    assert ziel[0] == date(2025, 7, 2)
    assert len(ziel[1]) == 76


def test_fruehschluss_17_uhr_laesst_normalen_handelstag_aus_und_blockt_teilblock(tmp_path):
    modul = _modul()
    jetzt = datetime(2025, 1, 2, 17, 15, tzinfo=timezone.utc)
    cfg = modul.load_config(_konfiguration(
        tmp_path,
        symbole='"US500"',
        min_pro_symbol="US500 = { M15 = 70 }",
        fruehschluss=(
            '[export.fruehschluss.US500]\n'
            '"2025-01-02" = { schluss = "17:00", mindest_kerzen = { M15 = 60 } }'
        ),
    ))
    normal = FakeMT5({"2025-01-02": _bars("2025-01-02", 65, start_stunde=1)})
    assert modul._fruehschluss_zieltag(normal, "US500", "M15", cfg, jetzt) is None
    teil = FakeMT5({"2025-01-02": _bars("2025-01-02", 3, start_stunde=1)})
    ziel = modul._fruehschluss_zieltag(teil, "US500", "M15", cfg, jetzt)
    assert ziel is not None
    with pytest.raises(modul.TransientFehler):
        modul._pruefe_tagesblock(ziel[1], ziel[0], "M15", cfg, symbol="US500")


def test_mehrere_symbole_werden_nacheinander_mit_ihrem_mindestblock_gesendet(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path, symbole='"EURUSD", "US500"', min_pro_symbol="US500 = { M15 = 70 }")
    fake = FakeMT5(tage_pro_symbol={
        "EURUSD": {"2025-01-02": _bars("2025-01-02", 96)},
        "US500": {"2025-01-02": _bars("2025-01-02", 88)},
    })
    sender = FakeSender()

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 0
    assert len(sender.aufrufe) == 2
    assert [a[2]["X-Orakel-Dateiname"] for a in sender.aufrufe] == [
        "EURUSD_M15_20250102.csv", "US500_M15_20250102.csv"
    ]
    assert [len(a[1].decode("utf-8").splitlines()) for a in sender.aufrufe] == [97, 89]
    assert set(_state(cfg)["serien"]) == {"EURUSD|M15", "US500|M15"}


def test_mindestkerzen_pro_symbol_aendert_config_hash_und_bleibt_ohne_eintrag_stabil(tmp_path):
    modul = _modul()
    ohne = modul.load_config(_konfiguration(tmp_path))
    mit = modul.load_config(_konfiguration(
        tmp_path, symbole='"EURUSD"', min_pro_symbol="EURUSD = { M15 = 80 }"))
    wieder_ohne = modul.load_config(_konfiguration(tmp_path))

    assert mit.config_hash != ohne.config_hash
    assert wieder_ohne.config_hash == ohne.config_hash


def test_symbol_mindestkerzen_werden_validiert_und_nur_fuer_das_symbol_genutzt(tmp_path):
    modul = _modul()
    with pytest.raises(modul.KonfigurationsFehler):
        modul.load_config(_konfiguration(
            tmp_path, symbole='"EURUSD"', min_pro_symbol="US500 = { M15 = 70 }"))
    with pytest.raises(modul.KonfigurationsFehler):
        modul.load_config(_konfiguration(
            tmp_path, symbole='"US500"', min_pro_symbol="US500 = { H1 = 20 }"))
    pfad = _konfiguration(tmp_path, symbole='"EURUSD"')
    pfad.write_text(
        pfad.read_text(encoding="utf-8").replace(
            "lookback_tage = 10\n", "lookback_tage = 10\nmin_kerzen_pro_symbol = []\n"
        ),
        encoding="utf-8",
    )
    with pytest.raises(modul.KonfigurationsFehler):
        modul.load_config(pfad)
    cfg = modul.load_config(_konfiguration(
        tmp_path, symbole='"EURUSD", "US500"', min_pro_symbol="US500 = { M15 = 70 }"))
    assert cfg.export.min_kerzen_pro_symbol == {"US500": {"M15": 70}}
    kerzen = modul._kerzen_aus_roh(_bars("2025-01-02", 88))
    modul._pruefe_tagesblock(kerzen, date(2025, 1, 2), "M15", cfg, symbol="US500")
    with pytest.raises(modul.TransientFehler):
        modul._pruefe_tagesblock(kerzen, date(2025, 1, 2), "M15", cfg, symbol="EURUSD")


def test_bootstrap_wird_nicht_wiederholt(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender([_antwort(409, "bootstrap_erforderlich")])

    code, schlaf = _lauf(modul, cfg, fake, sender)

    assert code == 3
    assert len(sender.aufrufe) == 1
    assert schlaf == []
    eintrag = next(iter(_state(cfg)["uploads"].values()))
    assert eintrag["status"] == "blockiert"
    assert eintrag["grund"] == "bootstrap"


def test_import_belegt_wird_genau_einmal_mit_retry_after_wiederholt(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender([
        _antwort(409, "import_belegt", headers={"Retry-After": "5"}),
        _erfolg(),
    ])

    code, schlaf = _lauf(modul, cfg, fake, sender)

    assert code == 0
    assert len(sender.aufrufe) == 2
    assert schlaf == [5.0]
    assert next(iter(_state(cfg)["uploads"].values()))["versuche"] == 2


def test_serverfehler_nutzt_maximal_zwei_versuche_und_bleibt_wartend(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender([
        _antwort(500, "interner_fehler"),
        _antwort(500, "interner_fehler"),
    ])

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 2
    assert len(sender.aufrufe) == 2
    assert [a[2]["X-Orakel-Content-SHA256"] for a in sender.aufrufe] == [
        sender.aufrufe[0][2]["X-Orakel-Content-SHA256"]] * 2
    assert len({a[2]["X-Orakel-Request-Id"] for a in sender.aufrufe}) == 1
    assert next(iter(_state(cfg)["uploads"].values()))["status"] == "wartend"


def test_authfehler_stoppt_sofort(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender([_antwort(401, "token_ungueltig")])

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 3
    assert len(sender.aufrufe) == 1
    assert next(iter(_state(cfg)["uploads"].values()))["grund"] == "auth"
    status = json.loads((cfg.state.pfad / "status.json").read_text(encoding="utf-8"))
    assert status["status"] == "blockiert"
    assert status["grund"] == "auth"
    assert status["details"] == {}


@pytest.mark.parametrize(("http_status", "server_code", "grund"), [
    (401, "token_ungueltig", "auth"),
    (503, "transport_deaktiviert", "transport_deaktiviert"),
])
def test_intraday_globaler_stopp_schreibt_modus_ohne_codes(
    tmp_path, http_status, server_code, grund
):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02", 20, start_stunde=10)},
                   tick="2025-01-02T14:45:00")
    sender = FakeSender([_antwort(http_status, server_code)])

    lauf, schlaf = _lauf_intraday(modul, cfg, fake, sender)

    assert lauf == 3
    assert schlaf == []
    assert len(sender.aufrufe) == 1
    status = json.loads(
        (cfg.state.pfad / "status_intraday.json").read_text(encoding="utf-8")
    )
    assert status["status"] == "blockiert"
    assert status["grund"] == grund
    assert status["details"] == {"modus": "intraday"}
    assert "codes" not in status["details"]
    eintrag = next(iter(_state(cfg)["intraday"].values()))
    assert eintrag["status"] == "blockiert"
    assert eintrag["grund"] == grund


def test_bereits_vorhanden_ist_erfolg(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender([_erfolg("bereits_vorhanden")])

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 0
    assert next(iter(_state(cfg)["uploads"].values()))["status"] == "erfolgreich"


def test_teilwiederherstellung_ist_erfolg_mit_alarm(tmp_path):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender([_erfolg(warnungen=["Teilwiederherstellung: 96 von 1200 Kerzen"])])

    code, _ = _lauf(modul, cfg, fake, sender)

    assert code == 0
    eintrag = next(iter(_state(cfg)["uploads"].values()))
    assert eintrag["status"] == "erfolgreich_degraded"
    assert eintrag["warnungen"]


def test_konfiguration_erzwingt_https_und_m15(tmp_path):
    modul = _modul()
    with pytest.raises(modul.KonfigurationsFehler):
        modul.load_config(_konfiguration(tmp_path, url="http://orakel.example/api/daten/import"))
    with pytest.raises(modul.KonfigurationsFehler):
        modul.load_config(_konfiguration(tmp_path, zeitrahmen='"H1"'))
    with pytest.raises(modul.KonfigurationsFehler):
        modul.load_config(_konfiguration(tmp_path, zeitzone=None))
    assert modul.load_config(_konfiguration(
        tmp_path, url="http://127.0.0.1:8000/api/daten/import"))


def test_fehlender_token_verhindert_jeden_http_aufruf(tmp_path, monkeypatch):
    modul = _modul()
    cfg = _cfg(tmp_path)
    fake = FakeMT5({"2025-01-02": _bars("2025-01-02")})
    sender = FakeSender()
    monkeypatch.delenv("ORAKEL_TRANSPORT_TOKEN", raising=False)

    code = modul.run(cfg, mt5=fake, sender=sender, jetzt=JETZT)

    assert code == 3
    assert sender.aufrufe == []


def test_check_config_ohne_token(tmp_path):
    modul = _modul()
    pfad = _konfiguration(tmp_path)
    assert modul.main(["--config", str(pfad), "--check-config"]) == 0


def test_httptransport_sendet_header_und_folgt_keiner_umleitung():
    modul = _modul()
    gesehen: list[tuple[str, bytes, dict]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            laenge = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(laenge)
            if self.path == "/umleitung":
                self.send_response(302)
                self.send_header("Location", "/ziel")
                self.end_headers()
                return
            gesehen.append((self.path, body, dict(self.headers)))
            antwort = json.dumps({"ok": True, "code": "importiert"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(antwort)))
            self.end_headers()
            self.wfile.write(antwort)

        def log_message(self, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        sender = modul.HttpSender()
        headers = {
            "Authorization": "Bearer test-token",
            "X-Orakel-Key-Id": "windows-1",
            "X-Orakel-Content-SHA256": hashlib.sha256(b"abc").hexdigest(),
            "X-Orakel-Dateiname": "EURUSD_M15_20250102.csv",
            "Content-Type": "text/csv",
        }
        antwort = sender.send(
            f"http://127.0.0.1:{server.server_port}/api/daten/import",
            b"abc", headers, 2.0,
        )
        assert antwort.status == 200
        assert gesehen[0][1] == b"abc"
        assert gesehen[0][2]["Authorization"] == "Bearer test-token"
        assert gesehen[0][2]["X-Orakel-Dateiname"] == "EURUSD_M15_20250102.csv"

        umleitung = sender.send(
            f"http://127.0.0.1:{server.server_port}/umleitung", b"abc", headers, 2.0,
        )
        assert umleitung.status == 302
        assert len(gesehen) == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_beispiel_und_doku_haben_denselben_fruehschluss_kalender():
    beispiel = tomllib.loads(
        (ROOT / "scripts" / "transport_client.example.toml").read_text(encoding="utf-8")
    )
    doku = (ROOT / "docs" / "TRANSPORT-WINDOWS.md").read_text(encoding="utf-8")
    bloecke = doku.split("```toml\n")[1:]
    assert bloecke
    aus_doku = tomllib.loads(bloecke[0].split("\n```", 1)[0])

    assert aus_doku["export"]["fruehschluss"] == beispiel["export"]["fruehschluss"]
    assert (aus_doku["export"]["min_kerzen_pro_symbol"]
            == beispiel["export"]["min_kerzen_pro_symbol"])
    kalender = beispiel["export"]["fruehschluss"]["US500"]
    assert len(kalender) == 24
    assert kalender["2026-12-24"] == {"schluss": "21:00"}
    assert kalender["2026-12-25"] == {"schluss": "21:00"}
    assert kalender["2028-04-14"] == {
        "schluss": "17:00", "mindest_kerzen": {"M15": 60},
    }