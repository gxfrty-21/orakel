from __future__ import annotations

import argparse
import hashlib
from datetime import datetime, timezone

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from orakel import transport, web
from orakel.kern import data as data_mod
from orakel.kern.data import synthetische_kerzen
from orakel.kern.db import Facts

TOKEN = "transport-test-token-" + "x" * 32
KEY_ID = "windows-1"
SYMBOL = "EURUSD"
TF = "M15"


def _frische_m15(kerzen: int = 1250, alter_stunden: float = 1.0) -> pd.DataFrame:
    ende = pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=alter_stunden)
    return _m15_bis(ende, kerzen)


def _m15_bis(ende: pd.Timestamp, kerzen: int) -> pd.DataFrame:
    """Erzeugt ``kerzen`` M15-Kerzen, die genau bei ``ende`` enden."""
    start = ende - pd.Timedelta(minutes=15 * (kerzen - 1))
    reihe = synthetische_kerzen(
        "X", kerzen=kerzen, seed=11, start=start.isoformat())
    # Die CSV schreibt Sekunden; ohne diese Normalisierung wären dieselben
    # Minuten in DB und Upload wegen der Mikrosekunden verschiedene Zeitstempel.
    reihe["ts"] = reihe["ts"].dt.floor("min")
    return reihe


class _FesteDatenzeit(datetime):
    """Friert nur die Datenuhr für den Tagesblock-Test ein."""

    @classmethod
    def now(cls, tz=None):
        fest = datetime(2026, 11, 25, 23, 50, tzinfo=timezone.utc)
        return fest if tz is None else fest.astimezone(tz)


def _als_mt5(df: pd.DataFrame) -> bytes:
    zeilen = [
        "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>"
    ]
    for r in df.itertuples(index=False):
        zeilen.append(
            f"{r.ts:%Y.%m.%d}\t{r.ts:%H:%M:%S}\t{r.open}\t{r.high}\t{r.low}"
            f"\t{r.close}\t{int(r.volume)}\t0\t2")
    return ("\n".join(zeilen) + "\n").encode("utf-8")


def _dateiname(df: pd.DataFrame, symbol: str = SYMBOL, tf: str = TF) -> str:
    return f"{symbol}_{tf}_{pd.Timestamp(df['ts'].iloc[-1]):%Y%m%d}.csv"


def _headers(body: bytes, dateiname: str, *, token: str = TOKEN) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "X-Orakel-Key-Id": KEY_ID,
        "X-Orakel-Content-SHA256": hashlib.sha256(body).hexdigest(),
        "X-Orakel-Dateiname": dateiname,
        "Content-Type": "text/csv",
    }


def _transport_aktiv(monkeypatch, *, aktiv: bool = True) -> None:
    monkeypatch.setenv(
        "ORAKEL_TRANSPORT_AKTIV", "1" if aktiv else "0")
    monkeypatch.setenv("ORAKEL_TRANSPORT_TOKEN", TOKEN)
    monkeypatch.setenv("ORAKEL_TRANSPORT_KEY_ID", KEY_ID)
    monkeypatch.setenv("ORAKEL_TRANSPORT_SYMBOLE", SYMBOL)


def _client(cfg, monkeypatch) -> TestClient:
    monkeypatch.setattr(web, "load_config", lambda _pfad: cfg)
    return TestClient(web.create_app("unbenutzt.toml", hintergrund=False))


def _bootstrap(db: Facts, cfg) -> dict:
    return transport.bootstrap_freigeben(db, cfg, SYMBOL, TF)


def _post(client: TestClient, df: pd.DataFrame, *, headers=None):
    body = _als_mt5(df)
    return client.post(
        transport.TRANSPORT_PFAD,
        content=body,
        headers=headers or _headers(body, _dateiname(df)),
    )


def test_gueltiger_upload_importiert_und_prueft_die_zusammengefuehrte_reihe(
        cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 200, antwort.text
    daten = antwort.json()
    assert daten["ok"] is True
    assert daten["code"] == "importiert"
    assert daten["uebersprungen"] is False
    assert daten["kerzen"] == 100
    assert daten["frische"]["frisch"] is True
    assert len(db.datenimporte()) == 1
    assert len(db.kerzen(SYMBOL, TF)) == 1250
    assert db.zustand("datenquelle") == "csv"
    assert (cfg.daten_ordner / daten["datei"]).exists()
    assert not list((cfg.daten_ordner / "inbox").iterdir())
    assert TOKEN not in " ".join(str(z["text"]) for z in db.ereignisse())


def test_transport_ledger_speichert_endgueltigen_dateinamen(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    block = reihe.iloc[-100:]
    erwartet = _dateiname(block)
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, block)

    assert antwort.status_code == 200, antwort.text
    assert antwort.json()["datei"] == erwartet
    eintrag = db.datenimporte()[0]
    assert eintrag["datei"] == erwartet
    assert not eintrag["datei"].endswith(".part")
    assert (cfg.daten_ordner / erwartet).exists()
    assert not list((cfg.daten_ordner / "inbox").iterdir())


def test_identischer_upload_ist_idempotent(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        erst = _post(client, reihe.iloc[-100:])
        zweit = _post(client, reihe.iloc[-100:])

    assert erst.status_code == 200, erst.text
    assert zweit.status_code == 200, zweit.text
    assert zweit.json()["uebersprungen"] is True
    assert zweit.json()["code"] == "bereits_vorhanden"
    assert len(db.datenimporte()) == 1
    assert len(db.kerzen(SYMBOL, TF)) == 1250


def test_ohne_bootstrap_kein_import(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 409
    assert antwort.json()["code"] == "bootstrap_erforderlich"
    assert db.datenimporte() == []
    assert len(db.kerzen(SYMBOL, TF)) == 1200


def test_bootstrap_wird_bei_materiell_verkürzter_reihe_ungueltig(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    # Weniger als die konfigurierte Mindesthistorie: Der Marker ist nicht mehr
    # durch die tatsächliche Reihe gedeckt.
    with db.conn() as c:
        c.execute(
            "DELETE FROM kerzen WHERE symbol=? AND zeitrahmen=? AND ts IN ("
            "SELECT ts FROM kerzen WHERE symbol=? AND zeitrahmen=? ORDER BY ts LIMIT 1200)",
            (SYMBOL, TF, SYMBOL, TF),
        )
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 409
    assert antwort.json()["code"] == "bootstrap_erforderlich"


def test_alte_reihe_wird_nach_dem_import_zurueckgerollt(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    alt = _frische_m15(alter_stunden=24 * 365 * 3)
    db.kerzen_speichern_df(SYMBOL, TF, alt.iloc[:1250])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, alt.iloc[-100:])

    assert antwort.status_code == 409
    assert antwort.json()["code"] == "daten_veraltet"
    assert db.datenimporte() == []
    assert len(db.kerzen(SYMBOL, TF)) == 1250
    assert db.zustand("datenquelle") is None
    assert db.datenakte(SYMBOL, TF) is None
    assert not (cfg.daten_ordner / _dateiname(alt)).exists()


def test_ledger_ohne_kerzen_wird_repariert(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        assert _post(client, reihe.iloc[-100:]).status_code == 200
        eintrag = db.datenimporte()[0]
        # Eine Kerze aus genau dieser Buchung fehlt, der Rest der Reihe ist da.
        with db.conn() as c:
            c.execute(
                "DELETE FROM kerzen WHERE symbol=? AND zeitrahmen=? AND ts=?",
                (SYMBOL, TF, eintrag["bis"]),
            )
        assert len(db.kerzen(SYMBOL, TF)) == 1249
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 200, antwort.text
    assert antwort.json()["uebersprungen"] is False
    assert len(db.datenimporte()) == 1
    assert len(db.kerzen(SYMBOL, TF)) == 1250


def test_gebuchte_datei_repariert_fehlende_reihe_neue_deltas_bleiben_am_gate(
        cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        # Die volle Reihe ist als eine Datei gebucht.
        assert _post(client, reihe).status_code == 200
        assert len(db.datenimporte()) == 1

        # Die ganze Reihe fehlt; der Marker ist damit nicht mehr gedeckt.
        with db.conn() as c:
            c.execute("DELETE FROM kerzen WHERE symbol=? AND zeitrahmen=?",
                      (SYMBOL, TF))
        assert db.kerzen(SYMBOL, TF) == []

        # Auch ohne Symbol-Allowlist bleibt die Reihe über den Ledger bekannt.
        # Ein neuer Hash ist aber keine Reparatur der gebuchten Datei und muss
        # am Bootstrap-Gate scheitern.
        monkeypatch.delenv("ORAKEL_TRANSPORT_SYMBOLE", raising=False)
        neues_delta = reihe.iloc[-100:].copy()
        neues_delta["volume"] = neues_delta["volume"] + 1
        neu = _post(client, neues_delta)
        assert neu.status_code == 409
        assert neu.json()["code"] == "bootstrap_erforderlich"
        assert db.kerzen(SYMBOL, TF) == []
        assert len(db.datenimporte()) == 1

        # Die vorhandene Ledger-Buchung öffnet den Reparaturpfad.
        repariert = _post(client, reihe)

    assert repariert.status_code == 200, repariert.text
    assert repariert.json()["code"] == "importiert"
    assert len(db.kerzen(SYMBOL, TF)) == 1250
    assert len(db.datenimporte()) == 1
    assert db.zustand("datenquelle") == "csv"


def test_gebuchter_tagesblock_repariert_nach_totalverlust_bei_min_kerzen_1200(
        cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    cfg._d["daten"]["min_kerzen"] = 1200
    cfg._d["daten"]["max_kurs_alter_stunden_m15"] = 4
    assert cfg.min_kerzen_fuer(TF) == 1200
    # Ein echter MT5-Tagexport enthält genau einen Kalendertag. Die feste
    # Datenuhr hält den Block mit der Produktionsfrische von vier Stunden
    # prüfbar, ohne vom Zeitpunkt des Testlaufs abzuhängen.
    monkeypatch.setattr(data_mod, "datetime", _FesteDatenzeit)
    tagesende = pd.Timestamp("2026-11-25 23:45", tz="UTC")
    db = Facts(cfg.db_pfad)
    reihe = _m15_bis(tagesende, 1300)
    db.kerzen_speichern_df(SYMBOL, TF, reihe)
    _bootstrap(db, cfg)
    tagesblock = reihe.iloc[-96:].copy()
    assert len(tagesblock) == 96
    assert tagesblock["ts"].dt.date.nunique() == 1
    assert tagesblock["ts"].iloc[0] == pd.Timestamp("2026-11-25 00:00", tz="UTC")
    assert tagesblock["ts"].iloc[-1] == tagesende
    client = _client(cfg, monkeypatch)

    with client:
        # Der Tagesblock ist ein vollständiger Kalendertag, aber mit 96 Kerzen
        # weit unter der Produktionsgrenze von 1200 Kerzen für die Gesamtreihe.
        assert _post(client, tagesblock).status_code == 200
        assert len(db.kerzen(SYMBOL, TF)) == 1300
        assert len(db.datenimporte()) == 1

        with db.conn() as c:
            c.execute("DELETE FROM kerzen WHERE symbol=? AND zeitrahmen=?",
                      (SYMBOL, TF))
        assert db.kerzen(SYMBOL, TF) == []
        assert transport.bootstrap_gesetzt(db, SYMBOL, TF) is False

        # Ein neuer Hash bleibt trotz bekannter Reihe am Bootstrap-Gate.
        neues_delta = tagesblock.iloc[-8:].copy()
        neues_delta["volume"] = neues_delta["volume"] + 1
        blockiert = _post(client, neues_delta)
        assert blockiert.status_code == 409
        assert blockiert.json()["code"] == "bootstrap_erforderlich"
        assert db.kerzen(SYMBOL, TF) == []
        assert len(db.datenimporte()) == 1

        # Die exakt gebuchte Datei darf den 24-h-Block wiederherstellen, obwohl
        # die Gesamtreihe danach die 1200-Kerzen-Grenze nicht erreicht.
        repariert = _post(client, tagesblock)

    assert repariert.status_code == 200, repariert.text
    assert repariert.json()["code"] == "importiert"
    assert repariert.json()["kerzen"] == 96
    assert any("Teilwiederherstellung" in w
               for w in repariert.json()["warnungen"])
    assert repariert.json()["datenakte"]["status"] == "gesperrt"
    assert len(db.kerzen(SYMBOL, TF)) == 96
    assert len(db.datenimporte()) == 1
    assert db.zustand("datenquelle") == "csv"
    from orakel.datenakte import daten_gate
    gate = daten_gate(db, cfg, SYMBOL, TF)
    assert gate["frei"] is False
    assert "datenqualitaet" in {grund["code"] for grund in gate["gruende"]}
    # Die Teilwiederherstellung öffnet das Gate nicht: Der Marker bleibt
    # ungültig, bis wieder mindestens 1200 Kerzen vorhanden sind.
    assert transport.bootstrap_gesetzt(db, SYMBOL, TF) is False

    with client:
        nachher = _post(client, neues_delta)
    assert nachher.status_code == 409
    assert nachher.json()["code"] == "bootstrap_erforderlich"
    assert len(db.kerzen(SYMBOL, TF)) == 96
    assert len(db.datenimporte()) == 1


def test_token_key_id_und_feature_flag(cfg, monkeypatch):
    _transport_aktiv(monkeypatch, aktiv=False)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1250])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)
    body = _als_mt5(reihe.iloc[-100:])
    dateiname = _dateiname(reihe)

    with client:
        deaktiviert = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, dateiname))
        assert deaktiviert.status_code == 503
        assert deaktiviert.json()["code"] == "transport_deaktiviert"

    monkeypatch.setenv("ORAKEL_TRANSPORT_AKTIV", "1")
    with client:
        falsch = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, dateiname, token="falsch"))  # noqa: S106 - Testtoken
        assert falsch.status_code == 401
        assert falsch.json()["code"] == "token_ungueltig"

        ohne_key = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers={k: v for k, v in _headers(body, dateiname).items()
                     if k != "X-Orakel-Key-Id"})
        assert ohne_key.status_code == 400
        assert ohne_key.json()["code"] == "key_id_fehlt"

        falscher_key = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers={**_headers(body, dateiname), "X-Orakel-Key-Id": "windows-2"})
        assert falscher_key.status_code == 403
        assert falscher_key.json()["code"] == "key_id_ungueltig"

        gueltig = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, dateiname))
        assert gueltig.status_code == 200, gueltig.text


def test_basic_auth_und_transport_token_sind_getrennt(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    monkeypatch.setenv("ORAKEL_AUTH_USER", "orakel")
    monkeypatch.setenv("ORAKEL_AUTH_PASS", "geheim")
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1250])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        body = _als_mt5(reihe.iloc[-100:])
        antwort = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, _dateiname(reihe)))

    assert antwort.status_code == 200, antwort.text


def test_dateiname_symbol_zeitrahmen_und_hash_werden_abgewiesen(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1250])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)
    body = _als_mt5(reihe.iloc[-100:])
    gueltig = _dateiname(reihe)

    with client:
        pfad = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, "../../EURUSD_M15_20251126.csv"))
        assert pfad.status_code == 400
        assert pfad.json()["code"] == "dateiname_ungueltig"

        tf = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, f"{SYMBOL}_M5_20251126.csv"))
        assert tf.status_code == 400
        assert tf.json()["code"] == "zeitrahmen_nicht_erlaubt"

        symbol = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, "XAUUSD_M15_20251126.csv"))
        assert symbol.status_code == 400
        assert symbol.json()["code"] == "symbol_nicht_erlaubt"

        hash_falsch = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers={**_headers(body, gueltig),
                     "X-Orakel-Content-SHA256": "0" * 64})
        assert hash_falsch.status_code == 400
        assert hash_falsch.json()["code"] == "hash_mismatch"


def test_kaputte_csv_und_get_sind_klare_antworten(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1250])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)

    with client:
        kaputt = b"<DATE>\t<TIME>\t<OPEN>\n2025.01.01\t10:00\t1\n"
        antwort = client.post(
            transport.TRANSPORT_PFAD, content=kaputt,
            headers=_headers(kaputt, f"{SYMBOL}_{TF}_20250101.csv"))
        assert antwort.status_code == 400
        assert antwort.json()["code"] in {"eingabe", "datenqualitaet"}

        get = client.get(transport.TRANSPORT_PFAD)
        assert get.status_code == 405


def test_zu_grosser_upload_und_falscher_medientyp(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    monkeypatch.setenv("ORAKEL_TRANSPORT_MAX_MB", "1")
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1250])
    _bootstrap(db, cfg)
    client = _client(cfg, monkeypatch)
    body = b"x" * (1024 * 1024 + 1)
    dateiname = f"{SYMBOL}_{TF}_20251126.csv"

    with client:
        zu_gross = client.post(
            transport.TRANSPORT_PFAD, content=body,
            headers=_headers(body, dateiname))
        assert zu_gross.status_code == 413
        assert zu_gross.json()["code"] == "datei_zu_gross"

        falscher_typ = client.post(
            transport.TRANSPORT_PFAD, content=b"x",
            headers={**_headers(b"x", dateiname),
                     "Content-Type": "application/json"})
        assert falscher_typ.status_code == 415
        assert falscher_typ.json()["code"] == "medientyp_nicht_erlaubt"


def test_bootstrap_freigabe_lehnt_unvollstaendige_reihe_ab(cfg):
    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, TF, _frische_m15(kerzen=50))

    with pytest.raises(ValueError, match="Bootstrap abgelehnt"):
        transport.bootstrap_freigeben(db, cfg, SYMBOL, TF)

    assert transport.bootstrap_marker(db, SYMBOL, TF) is None


def test_cli_transport_bootstrap_setzt_den_marker(cfg, monkeypatch):
    from orakel import __main__ as cli

    db = Facts(cfg.db_pfad)
    db.kerzen_speichern_df(SYMBOL, TF, _frische_m15(kerzen=1250))
    monkeypatch.setattr(cli, "_cfg", lambda _pfad: cfg)
    monkeypatch.setattr(cli, "_schema_pruefen", lambda _cfg: None)
    monkeypatch.setattr(cli, "Facts", lambda _pfad: db)

    code = cli.cmd_transport_bootstrap(argparse.Namespace(
        config="unbenutzt.toml", symbol=[SYMBOL], zeitrahmen=TF, func=lambda _a: 0,
    ))

    assert code == 0
    marker = transport.bootstrap_marker(db, SYMBOL, TF)
    assert marker is not None
    assert marker["kerzen"] == 1250
    assert marker["quelle"] == "cli"


def test_cli_parser_kennt_transport_bootstrap(monkeypatch):
    from orakel import __main__ as cli

    gesehen: list[argparse.Namespace] = []
    monkeypatch.setattr(
        cli, "cmd_transport_bootstrap",
        lambda args: gesehen.append(args) or 0,
    )

    assert cli.main([
        "transport-bootstrap", "--symbol", "EURUSD", "US500",
        "--zeitrahmen", "M15",
    ]) == 0
    assert gesehen[0].symbol == ["EURUSD", "US500"]
    assert gesehen[0].zeitrahmen == "M15"


def test_upload_baut_datenakte_automatisch(cfg, monkeypatch):
    from orakel.datenakte import daten_gate, daten_gate_grund

    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    assert daten_gate(db, cfg, SYMBOL, TF)["frei"] is False
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 200, antwort.text
    daten = antwort.json()
    assert daten["datenakte"]["status"] == "frei"
    assert daten["datenakte"]["kerzen"] == 1250
    gate = daten_gate(db, cfg, SYMBOL, TF)
    assert gate["frei"] is True, daten_gate_grund(gate)
    akte = db.datenakte(SYMBOL, TF)
    assert akte["status"] == "frei"
    assert akte["kerzen"] == 1250
    assert len(akte["importe"]) == 1
    assert akte["importe"][0]["sha256"] == daten["sha256"]


def test_upload_erneuert_bestehende_datenakte(cfg, monkeypatch):
    from orakel.datenakte import daten_gate, erstelle_datenakte

    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    erstelle_datenakte(db, cfg, SYMBOL, TF)
    assert daten_gate(db, cfg, SYMBOL, TF)["frei"] is True
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 200, antwort.text
    assert antwort.json()["datenakte"]["status"] == "frei"
    gate = daten_gate(db, cfg, SYMBOL, TF)
    assert gate["frei"] is True
    assert gate["akte"]["kerzen"] == 1250


def test_upload_meldet_fehler_beim_datenakte_neuaufbau(cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)

    def kaputt(*args, **kwargs):
        raise RuntimeError("Testfehler Akte")

    monkeypatch.setattr(transport, "aktualisiere_datenakte_nach_import", kaputt)
    client = _client(cfg, monkeypatch)

    with client:
        antwort = _post(client, reihe.iloc[-100:])

    assert antwort.status_code == 200, antwort.text
    daten = antwort.json()
    assert daten["datenakte"]["status"] == "fehler"
    assert any("Datenakte konnte nicht automatisch aktualisiert" in w
               for w in daten["warnungen"])
    assert db.datenakte(SYMBOL, TF) is None
    assert len(db.kerzen(SYMBOL, TF)) == 1250


def test_aktueller_m15_schnappschuss_nutzt_bootstrap_und_frische_unveraendert(
        cfg, monkeypatch):
    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    tag = reihe["ts"].iloc[-1].date()
    heute = reihe.loc[reihe["ts"].dt.date == tag].tail(12).copy()
    assert 1 <= len(heute) < 96
    basis = reihe.iloc[: len(reihe) - len(heute)]
    assert len(basis) >= 1200
    db.kerzen_speichern_df(SYMBOL, TF, basis)
    client = _client(cfg, monkeypatch)

    with client:
        ohne_bootstrap = _post(client, heute)
        assert ohne_bootstrap.status_code == 409
        assert ohne_bootstrap.json()["code"] == "bootstrap_erforderlich"
        assert db.datenimporte() == []
        assert len(db.kerzen(SYMBOL, TF)) == len(basis)

    _bootstrap(db, cfg)
    with client:
        erst = _post(client, heute)
        assert erst.status_code == 200, erst.text
        erste_antwort = erst.json()
        assert erste_antwort["code"] == "importiert"
        assert erste_antwort["kerzen"] == len(heute)
        assert erste_antwort["frische"]["frisch"] is True
        assert erste_antwort["datei"] == _dateiname(heute)

        # Derselbe Handelstag mit aktualisierter Kerze: neuer Hash, neue Buchung.
        neu = heute.copy()
        neu.loc[neu.index[-1], "volume"] = neu["volume"].iloc[-1] + 1
        zweit = _post(client, neu)
        assert zweit.status_code == 200, zweit.text
        assert zweit.json()["code"] == "importiert"
        assert zweit.json()["datei"] == _dateiname(neu)

    assert len(db.datenimporte()) == 2
    assert transport.bootstrap_gesetzt(db, SYMBOL, TF) is True
    assert {eintrag["datei"] for eintrag in db.datenimporte()} == {_dateiname(heute)}


def test_cli_import_nach_bootstrap_blockiert_den_tagesblock_nicht(cfg, monkeypatch):
    """Mischbetrieb: der Marker bleibt gültig, ein älterer Block wird gebucht."""
    from orakel.kern.datenimport import importiere_datei

    _transport_aktiv(monkeypatch)
    db = Facts(cfg.db_pfad)
    reihe = _frische_m15()
    db.kerzen_speichern_df(SYMBOL, TF, reihe.iloc[:1200])
    _bootstrap(db, cfg)
    assert transport.bootstrap_gesetzt(db, SYMBOL, TF) is True

    # Zusätzlicher CSV-Import wie `orakel daten --csv`: die letzten 50 Kerzen.
    zusatz = reihe.iloc[-50:]
    pfad = cfg.daten_ordner / "cli_zusatz.csv"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_bytes(_als_mt5(zusatz))
    cli = importiere_datei(db, pfad, SYMBOL, TF, daten_cfg=cfg["daten"])

    assert cli.kerzen == 50
    assert cli.uebersprungen is False
    assert len(db.kerzen(SYMBOL, TF)) == 1250
    # Der Marker prüft Mindestzahl und Endpunkt, nicht Gleichheit: die neueren
    # Kerzen aus dem CLI-Import halten ihn gültig.
    assert transport.bootstrap_gesetzt(db, SYMBOL, TF) is True

    # Tagesblock, der vollständig vor dem CLI-Fenster liegt.
    tag = (reihe["ts"].iloc[-1] - pd.Timedelta(days=1)).date()
    block = reihe[reihe["ts"].dt.date == tag]
    assert len(block) == 96

    client = _client(cfg, monkeypatch)
    with client:
        antwort = _post(client, block)

    assert antwort.status_code == 200, antwort.text
    daten = antwort.json()
    assert daten["code"] == "importiert"
    assert daten["kerzen"] == 96
    assert daten["frische"]["frisch"] is True
    # Kein Anschluss-Gate: der Block liegt vor dem CLI-Import und wird gebucht.
    assert len(db.datenimporte()) == 2
    assert len(db.kerzen(SYMBOL, TF)) == 1250
    assert transport.bootstrap_gesetzt(db, SYMBOL, TF) is True
