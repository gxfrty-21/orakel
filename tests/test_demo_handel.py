"""Demo-Takt nach den bestehenden Regeln (Fake-MT5, kein Terminal)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pandas as pd
import pytest

from orakel import demo_handel, mt5_konto
from orakel.config import Config, RisikoGrenzen
from orakel.kern.db import Facts
from orakel.kern.mt5_orders import normalisiere_volumen
from orakel.kern.risk import positionsgroesse
from orakel.kern.strategies import atr

JETZT = datetime(2027, 1, 4, 10, 20, tzinfo=timezone.utc)
SYMBOL = "US500"
ASK = 7250.4
BID = 7249.7


def demo_konto(**overrides: Any) -> SimpleNamespace:
    basis = dict(
        login=5060216872,
        server="MetaQuotes-Demo",
        currency="CHF",
        balance=100000.0,
        equity=100000.0,
        margin=0.0,
        margin_free=100000.0,
        margin_level=0.0,
        profit=0.0,
        leverage=100,
        trade_mode=0,
    )
    basis.update(overrides)
    return SimpleNamespace(**basis)


def schreibe_demo_toml(cfg: Config) -> Path:
    pfad = Path(cfg.pfad).with_name("demo.toml")
    pfad.write_text(
        "[demo]\norder_freigabe = true\nkonto_id = 5060216872\n"
        'server = "MetaQuotes-Demo"\nkontotyp = "demo"\n',
        encoding="utf-8",
    )
    return pfad


def symbol_info(**overrides: Any) -> SimpleNamespace:
    basis = dict(
        name=SYMBOL,
        digits=2,
        point=0.01,
        volume_min=0.1,
        volume_max=250.0,
        volume_step=0.1,
        filling_mode=2,
        trade_exemode=2,
        trade_stops_level=0,
        trade_mode=4,
    )
    basis.update(overrides)
    return SimpleNamespace(**basis)


def tick(bid: float = BID, ask: float = ASK) -> SimpleNamespace:
    return SimpleNamespace(bid=bid, ask=ask)


def m15_kerzen(
    richtung: str,
    *,
    n: int = 320,
    letzte_wall: datetime | None = None,
) -> list[dict[str, Any]]:
    """M15-Kerzen mit Server-Wandzeit (Europe/Athens, UTC+2 im Januar)."""
    ende = letzte_wall or datetime(2027, 1, 4, 12, 0)
    start = ende - timedelta(minutes=15 * (n - 1))
    preis = 7000.0
    rows: list[dict[str, Any]] = []
    for i in range(n):
        if richtung == "auf":
            preis *= 1.0012
        elif richtung == "ab":
            preis *= 0.9988
        else:
            preis += 2.0 if i % 2 == 0 else -2.0
        c = preis
        wall = start + timedelta(minutes=15 * i)
        rows.append({
            "time": int(wall.replace(tzinfo=timezone.utc).timestamp()),
            "open": c * 0.9998,
            "high": c * 1.0006,
            "low": c * 0.9994,
            "close": c,
            "tick_volume": 100,
            "spread": 70,
            "real_volume": 0,
        })
    return rows


class FakeMT5:
    """Minimales MT5 mit Konto, Positionen, Kerzen und order_send-Protokoll."""

    TIMEFRAME_M15 = 15

    def __init__(
        self,
        *,
        konto: Any = None,
        positionen: tuple[Any, ...] | list[Any] = (),
        kerzen: dict[str, Any] | None = None,
        symbole: dict[str, Any] | None = None,
        ticks: dict[str, Any] | None = None,
        antworten: Any = None,
        initialisiert: bool = True,
    ) -> None:
        self.konto = konto if konto is not None else demo_konto()
        self.positionen = list(positionen)
        self.kerzen = kerzen or {}
        self.symbole = symbole if symbole is not None else {SYMBOL: symbol_info()}
        self.ticks = ticks if ticks is not None else {SYMBOL: tick()}
        self.antworten = antworten
        self.initialisiert = initialisiert
        self.aufrufe: list[tuple[str, Any]] = []
        self.order_anfragen: list[dict[str, Any]] = []
        self.konto_abrufe = 0

    def initialize(self) -> bool:
        self.aufrufe.append(("initialize", None))
        return self.initialisiert

    def shutdown(self) -> None:
        self.aufrufe.append(("shutdown", None))

    def account_info(self) -> Any:
        self.konto_abrufe += 1
        self.aufrufe.append(("account_info", self.konto_abrufe))
        if callable(self.konto):
            return self.konto(self.konto_abrufe)
        return self.konto

    def positions_get(self) -> tuple[Any, ...]:
        self.aufrufe.append(("positions_get", None))
        return tuple(self.positionen)

    def copy_rates_from_pos(self, symbol: str, timeframe: int, start: int, count: int) -> Any:
        self.aufrufe.append(("copy_rates_from_pos", (symbol, timeframe, start, count)))
        return self.kerzen.get(symbol)

    def symbol_info(self, symbol: str) -> Any:
        self.aufrufe.append(("symbol_info", symbol))
        return self.symbole.get(symbol)

    def symbol_info_tick(self, symbol: str) -> Any:
        self.aufrufe.append(("symbol_info_tick", symbol))
        return self.ticks.get(symbol)

    def order_send(self, request: dict[str, Any]) -> Any:
        self.aufrufe.append(("order_send", dict(request)))
        self.order_anfragen.append(dict(request))
        if callable(self.antworten):
            return self.antworten(request)
        if self.antworten is not None:
            antwort = self.antworten
        else:
            antwort = SimpleNamespace(
                retcode=10009, comment="Done", order=4711, deal=9001,
                volume=request.get("volume"), price=request.get("price"),
            )
        if getattr(antwort, "retcode", None) == 10009:
            if request.get("type") == 0:
                self.positionen.append(demo_position(
                    ticket=getattr(antwort, "order", None) or 4711,
                    symbol=request.get("symbol", SYMBOL),
                    volume=float(request.get("volume") or 0.0),
                    magic=int(request.get("magic") or 0),
                    sl=float(request.get("sl") or 0.0),
                    price_open=float(request.get("price") or 0.0),
                ))
            elif request.get("type") == 1:
                self.positionen = [
                    p for p in self.positionen if p.ticket != request.get("position")
                ]
        return antwort

    def last_error(self) -> tuple[int, str]:
        return (0, "ok")


def demo_position(**overrides: Any) -> SimpleNamespace:
    basis = dict(
        ticket=1001,
        symbol=SYMBOL,
        type=0,
        volume=2.0,
        price_open=7240.0,
        price_current=7250.0,
        sl=7220.0,
        tp=0.0,
        magic=demo_handel.ORAKEL_MAGIC,
        time=0,
    )
    basis.update(overrides)
    return SimpleNamespace(**basis)


def aufbau(cfg: Config) -> Facts:
    db = Facts(cfg.db_pfad)
    vid = db.validierung_speichern(
        SYMBOL, "ema_cross", "ema_cross|fast=10,slow=50",
        {"fast": 10, "slow": 50}, "bestanden", "Test",
        {"out_of_sample": {"profit_factor": 1.4}, "gruende": []},
        lauf="L1",
    )
    db.auswahl_setzen(SYMBOL, "ema_cross|fast=10,slow=50", vid)
    return db


def binde_position(db: Facts, ticket: int = 1001) -> None:
    wahl = db.auswahl()[0]
    vid = int(wahl["validierung_id"])
    zeile = db.validierung(vid)
    db.zustand_setzen("demo_positionen", {str(ticket): {
        "symbol": SYMBOL,
        "validierung_id": vid,
        "schluessel": str(wahl["schluessel"]),
        "strategie": str(zeile["strategie"]),
        "seit": "2027-01-04T09:00:00+00:00",
    }})


def test_betrieb_job_demo_nur_mit_freigabe(cfg: Config) -> None:
    from orakel.betrieb import Betrieb

    db = Facts(cfg.db_pfad)
    ohne = Betrieb(cfg, db)
    assert "demo" not in [job.name for job in ohne.jobs]

    schreibe_demo_toml(cfg)
    mit = Betrieb(cfg, db)
    assert "demo" in [job.name for job in mit.jobs]


def test_demo_takt_ohne_freigabe_oeffnet_kein_mt5(cfg: Config) -> None:
    db = aufbau(cfg)
    fake = FakeMT5(kerzen={SYMBOL: m15_kerzen("auf")})

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert ergebnis["handelsmodus"] == "aus"
    assert ergebnis["demo_freigabe"] is False
    assert ergebnis["auftraege"] == []
    assert fake.aufrufe == []
    assert fake.order_anfragen == []
    assert "Demo-Order-Freigabe ist nicht true" in ergebnis["gruende"]


def test_demo_takt_sperrt_echtgeld_und_unbekannte_konten(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)

    for konto in (demo_konto(trade_mode=2), demo_konto(trade_mode=1),
                  demo_konto(trade_mode=None), demo_konto(login=111111111)):
        fake = FakeMT5(
            konto=konto,
            kerzen={SYMBOL: m15_kerzen("auf")},
        )
        ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)
        assert ergebnis["handelsmodus"] == "aus"
        assert ergebnis["demo_freigabe"] is False
        assert ergebnis["auftraege"] == []
        assert fake.order_anfragen == []
        assert ("Konto ist kein Demo-Konto" in ergebnis["gruende"]
                or "MT5-Konto entspricht nicht dem erwarteten Konto oder Server"
                in ergebnis["gruende"])
        assert ("shutdown", None) in fake.aufrufe

    texte = [e["text"] for e in db.ereignisse(20)]
    assert any("Demo-Order-Weg gesperrt" in t for t in texte)


def test_demo_takt_kauft_nach_bestehenden_regeln(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    # Laufende Kerze (öffnet 10:15 UTC, schliesst 10:30 UTC) mit extremem
    # Kurssturz darf das Signal nicht verändern.
    kerzen = m15_kerzen("auf")
    laufend = dict(kerzen[-1])
    laufend["time"] = kerzen[-1]["time"] + 15 * 60
    laufend.update(open=5000.0, high=5000.0, low=100.0, close=100.0)
    kerzen.append(laufend)
    fake = FakeMT5(kerzen={SYMBOL: kerzen})

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert ergebnis["handelsmodus"] == "demo"
    assert ergebnis["echtgeld_gesperrt"] is True
    assert ergebnis["eroeffnet"] and len(ergebnis["eroeffnet"]) == 1
    assert len(fake.order_anfragen) == 1
    request = fake.order_anfragen[0]
    assert request["action"] == 1
    assert request["type"] == 0
    assert request["symbol"] == SYMBOL
    assert request["price"] == ASK
    assert request["magic"] == demo_handel.ORAKEL_MAGIC
    assert request["type_filling"] == 1  # IOC aus filling_mode=2, Market Execution
    assert request["comment"].startswith("orakel ")

    geschlossen = kerzen[:-1]
    df = pd.DataFrame(geschlossen)
    atr_wert = float(atr(df, 14).iloc[-1])
    stop = ASK - 2.0 * atr_wert
    assert request["sl"] == pytest.approx(stop)
    grenzen = RisikoGrenzen.aus_config(cfg)
    menge = positionsgroesse(100000.0, 100000.0, ASK, stop, grenzen)
    spec = demo_handel._symbol_spec(symbol_info(), SYMBOL)
    assert request["volume"] == normalisiere_volumen(menge, spec)
    assert request["volume"] == 2.0
    risiko = request["volume"] * (ASK - request["sl"])
    assert risiko <= 100000.0 * grenzen.risk_per_trade_pct / 100.0 + 1e-9
    assert request["volume"] * ASK <= 100000.0 * grenzen.max_position_pct / 100.0 + 1e-9

    eintrag = ergebnis["auswahl"][0]
    assert eintrag["symbol"] == SYMBOL
    assert eintrag["signal"] == 1.0
    assert eintrag["status"] == "Demo-Kauf ausgeführt"
    assert fake.konto_abrufe >= 2  # Erstprüfung und erneute Prüfung vor order_send
    assert ("shutdown", None) in fake.aufrufe
    texte = [e["text"] for e in db.ereignisse(20)]
    assert any("Demo-Kauf" in t and SYMBOL in t for t in texte)
    bindungen = db.zustand("demo_positionen")
    assert "4711" in bindungen
    assert bindungen["4711"]["symbol"] == SYMBOL
    assert bindungen["4711"]["validierung_id"] == eintrag["validierung_id"]
    assert bindungen["4711"]["strategie"] == "ema_cross"


def test_demo_takt_kein_signal_und_markt_aus_eröffnen_nichts(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"

    fake = FakeMT5(kerzen={SYMBOL: m15_kerzen("ab")})
    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)
    assert ergebnis["handelsmodus"] == "demo"
    assert fake.order_anfragen == []
    assert ergebnis["auswahl"][0]["status"].startswith("kein Kaufsignal")

    fake_aus = FakeMT5(
        kerzen={SYMBOL: m15_kerzen("auf")},
        symbole={SYMBOL: symbol_info(trade_mode=0)},
    )
    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake_aus, jetzt=JETZT)
    assert fake_aus.order_anfragen == []
    assert "ausgesetzt" in ergebnis["auswahl"][0]["status"]


def test_demo_takt_alter_kurs_blockiert_einstieg(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    alt = m15_kerzen("auf", letzte_wall=datetime(2027, 1, 4, 6, 0))
    fake = FakeMT5(kerzen={SYMBOL: alt})

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert fake.order_anfragen == []
    assert "alt (Grenze 4 h)" in ergebnis["auswahl"][0]["status"]


def test_demo_takt_manuelle_position_blockiert_und_wird_nicht_geschlossen(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"

    fake = FakeMT5(
        positionen=(demo_position(ticket=2002, magic=0),),
        kerzen={SYMBOL: m15_kerzen("auf")},
    )
    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)
    assert fake.order_anfragen == []
    assert "manuelle Position" in ergebnis["auswahl"][0]["status"]

    fake_ab = FakeMT5(
        positionen=(demo_position(ticket=2002, magic=0),),
        kerzen={SYMBOL: m15_kerzen("ab")},
    )
    demo_handel.demo_takt(cfg, db, mt5=fake_ab, jetzt=JETZT)
    assert fake_ab.order_anfragen == []


def test_demo_takt_schliesst_nur_eigene_position_per_signal(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    binde_position(db, 1001)
    fake = FakeMT5(
        positionen=(
            demo_position(ticket=1001, magic=demo_handel.ORAKEL_MAGIC),
            demo_position(ticket=2002, magic=0),
        ),
        kerzen={SYMBOL: m15_kerzen("ab")},
    )

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert len(fake.order_anfragen) == 1
    request = fake.order_anfragen[0]
    assert request["action"] == 1
    assert request["type"] == 1
    assert request["position"] == 1001
    assert request["price"] == BID
    assert request["volume"] == 2.0
    assert request["magic"] == demo_handel.ORAKEL_MAGIC
    assert len(ergebnis["geschlossen"]) == 1
    assert ergebnis["geschlossen"][0]["position"] == 1001
    assert "shutdown" in [name for name, _ in fake.aufrufe]
    # Kein sofortiger Wiedereinstieg in diesem Takt; die manuelle Position bleibt offen.
    assert "kein Wiedereinstieg" in ergebnis["auswahl"][0]["status"]
    assert [p["symbol"] for p in ergebnis["offene_positionen"]] == [SYMBOL]
    assert db.zustand("demo_positionen") == {}


def test_demo_takt_broker_ablehnung_wird_gemeldet(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    fake = FakeMT5(
        kerzen={SYMBOL: m15_kerzen("auf")},
        antworten=SimpleNamespace(retcode=10017, comment="Trade disabled",
                                  order=0, deal=0, volume=0.0, price=0.0),
    )

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert len(fake.order_anfragen) == 1
    assert ergebnis["eroeffnet"] == []
    assert len(ergebnis["auftraege"]) == 1
    assert ergebnis["auftraege"][0]["ok"] is False
    assert ergebnis["auftraege"][0]["retcode"] == 10017
    assert "abgelehnt" in ergebnis["auswahl"][0]["status"]
    texte = [e["text"] for e in db.ereignisse(20)]
    assert any("Demo-Kauf nicht ausgeführt" in t and "10017" in t for t in texte)


def test_demo_takt_nutzt_gebundene_strategie_nach_auswahlwechsel(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    binde_position(db, 1001)
    db.auswahl_loeschen(SYMBOL)
    fake = FakeMT5(
        positionen=(demo_position(ticket=1001, magic=demo_handel.ORAKEL_MAGIC),),
        kerzen={SYMBOL: m15_kerzen("ab")},
    )

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert len(fake.order_anfragen) == 1
    assert fake.order_anfragen[0]["type"] == 1
    assert fake.order_anfragen[0]["position"] == 1001
    assert len(ergebnis["geschlossen"]) == 1
    assert db.zustand("demo_positionen") == {}


class _NaNStrategie:
    def signale(self, df: pd.DataFrame, parameter: dict[str, Any]) -> list[float]:
        del parameter
        return [float("nan")] * len(df)


def test_demo_takt_haelt_position_bei_nan_signal(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    binde_position(db, 1001)
    monkeypatch.setattr(
        demo_handel, "strategien",
        lambda _cfg, zeitrahmen=None: {"ema_cross": _NaNStrategie()},
    )
    fake = FakeMT5(
        positionen=(demo_position(ticket=1001, magic=demo_handel.ORAKEL_MAGIC),),
        kerzen={SYMBOL: m15_kerzen("ab")},
    )

    demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert fake.order_anfragen == []
    assert "1001" in db.zustand("demo_positionen")
    texte = [e["text"] for e in db.ereignisse(20)]
    assert any("Signal ungültig (NaN)" in t for t in texte)


def test_demo_takt_blockiert_datenqualitaet(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    kerzen = m15_kerzen("auf")
    kerzen[50]["high"] = kerzen[50]["low"] * 0.5
    fake = FakeMT5(kerzen={SYMBOL: kerzen})

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert fake.order_anfragen == []
    assert "Datenqualität nicht freigegeben" in ergebnis["auswahl"][0]["status"]


def test_demo_takt_und_lernen_nach_verkauf(
    cfg: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    import orakel.company.learning as learning

    db = aufbau(cfg)
    aufrufe: list[Any] = []
    monkeypatch.setattr(
        demo_handel, "demo_takt",
        lambda _cfg, _db, jetzt=None: {"geschlossen": [{"position": 1001}]},
    )
    monkeypatch.setattr(
        mt5_konto, "hole_mt5_block",
        lambda _cfg, jetzt=None: {"ok": True, "konto": None, "trades": []},
    )
    monkeypatch.setattr(
        learning, "aktualisiere",
        lambda pfad, mt5_block=None: aufrufe.append((str(pfad), mt5_block))
        or {"data_state": "empty"},
    )

    ergebnis = demo_handel.demo_takt_und_lernen(cfg, db)

    assert ergebnis["lernen"] == {"data_state": "empty"}
    assert len(aufrufe) == 1
    assert aufrufe[0][0] == str(cfg.db_pfad)

    monkeypatch.setattr(
        demo_handel, "demo_takt",
        lambda _cfg, _db, jetzt=None: {"geschlossen": []},
    )
    ohne = demo_handel.demo_takt_und_lernen(cfg, db)
    assert "lernen" not in ohne
    assert len(aufrufe) == 1


def test_cli_demo_handel_ohne_freigabe(
    cfg: Config, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import orakel.__main__ as cli

    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    code = cli.main(["demo-handel", "--ohne-lernen"])

    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Demo-Handel: Modus aus" in ausgabe
    assert "Echtgeld gesperrt" in ausgabe
    assert "Demo-Order-Freigabe ist nicht true" in ausgabe


def test_demo_takt_kontowechsel_vor_order_send_sendet_nichts(cfg: Config) -> None:
    db = aufbau(cfg)
    schreibe_demo_toml(cfg)
    cfg._d["daten"]["server_zeitzone"] = "Europe/Athens"
    konten = [demo_konto(), demo_konto(trade_mode=2, login=999999)]
    fake = FakeMT5(kerzen={SYMBOL: m15_kerzen("auf")})
    fake.konto = lambda nummer: konten[min(nummer - 1, len(konten) - 1)]

    ergebnis = demo_handel.demo_takt(cfg, db, mt5=fake, jetzt=JETZT)

    assert fake.konto_abrufe == 2
    assert fake.order_anfragen == []
    assert ergebnis["eroeffnet"] == []
    assert len(ergebnis["auftraege"]) == 1
    assert ergebnis["auftraege"][0]["ok"] is False
    assert "gesperrt" in ergebnis["auswahl"][0]["status"]
