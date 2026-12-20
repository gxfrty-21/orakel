"""Prüft das Laufwerkzeug für den Stufe-1-A-Lauf mit kleinen Reihen."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import stufe1_a_lauf as lauf  # noqa: E402
from level_reentry_pruefung import h1_config  # noqa: E402
from stufe1_qualitaet import kandidaten_hash  # noqa: E402
from stufe1_universum import datei_hash, reihen_hash, seite  # noqa: E402

from orakel.evidenz import config_hash, strategie_version  # noqa: E402
from orakel.kern.judge import Urteil  # noqa: E402
from orakel.kern.strategies import strategien  # noqa: E402

GRENZE = "2023-12-31"
BEGINN = "2024-01-01T00:00:00Z"


def _symbole_a_b() -> tuple[str, str]:
    a = next(name for nummer in range(200) if seite(name := f"ZA{nummer}") == "A")
    b = next(name for nummer in range(200) if seite(name := f"ZB{nummer}") == "B")
    return a, b


def _test_config(tmp_path: Path) -> Path:
    text = (ROOT / "config.toml").read_text(encoding="utf-8")
    text = re.sub(r"(?m)^zufallslaeufe\s*=.*$", "zufallslaeufe = 0", text)
    text = re.sub(r"(?m)^monte_carlo_laeufe\s*=.*$", "monte_carlo_laeufe = 0", text)
    ziel = tmp_path / "config.toml"
    ziel.write_text(text, encoding="utf-8", newline="\n")
    return ziel


def _schreibe_reihe(
    ordner: Path, symbol: str, *, dev: int = 900, holdout: int = 100,
) -> tuple[Path, pd.DataFrame]:
    ts = list(pd.date_range("2023-01-01", periods=dev, freq="1h", tz="UTC"))
    ts += list(pd.date_range("2024-01-02", periods=holdout, freq="1h", tz="UTC"))
    reihe = np.arange(len(ts), dtype=float)
    close = 100.0 + 5.0 * np.sin(reihe / 20.0) + reihe * 0.001
    df = pd.DataFrame({
        "ts": ts,
        "open": close,
        "high": close + 0.8,
        "low": close - 0.8,
        "close": close + 0.2,
        "tick_volume": 100.0,
        "real_volume": 20_000.0,
        "spread": 1,
    })
    pfad = ordner / f"{symbol}.csv.gz"
    df.to_csv(pfad, index=False, compression="gzip")
    return pfad, df


def _schreibe_manifest(pfad: Path, manifest: dict[str, Any]) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    sha = datei_hash(pfad)
    pfad.with_suffix(".sha256").write_text(
        f"{sha}  {pfad.name}\n", encoding="utf-8",
    )


def _git_head() -> str:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],  # noqa: S607 - fester Programmname
        capture_output=True, text=True, check=True,
    ).stdout.strip()


@pytest.fixture()
def umgebung(tmp_path: Path) -> dict[str, Any]:
    """Kleine eingefrorene Seite A mit einem B-Symbol ohne Datei."""
    a, b = _symbole_a_b()
    basis = tmp_path / "h1"
    klasse_ordner = basis / "Nasdaq"
    klasse_ordner.mkdir(parents=True)
    pfad_a, df_a = _schreibe_reihe(klasse_ordner, a)
    # Seite B bekommt absichtlich keine Datei: Der Lauf darf sie nie lesen.
    config_pfad = _test_config(tmp_path)
    cfg = h1_config(str(config_pfad)).mit_holdout_grenze(GRENZE)
    raster = strategien(cfg)

    datei_a = datei_hash(pfad_a)
    reihen_df = df_a[["ts", "close", "real_volume"]].sort_values("ts").reset_index(drop=True)
    reihen_a = reihen_hash(reihen_df)
    daten_hash = hashlib.sha256(
        f"{a}\t{datei_a}\t{reihen_a}\n".encode("utf-8")
    ).hexdigest()
    symbolliste_sha = hashlib.sha256(b"handelsliste-test").hexdigest()
    regeln_hash = hashlib.sha256(b"regeln-test").hexdigest()
    kandidat = {
        "symbol": a, "kerzen_dev": 900, "kerzen_holdout": 100,
        "preis_median_usd": 100.0, "umsatz_median_usd": 2_000_000.0,
    }
    kandidaten = [kandidat]
    kandidaten_sha = kandidaten_hash(kandidaten)
    ausgabe = tmp_path / "pruefung"
    ausgabe.mkdir()
    universum_pfad = ausgabe / "universum.json"
    kandidaten_pfad = ausgabe / "kandidaten-A.json"
    qualitaet_pfad = ausgabe / "qualitaet-A.json"
    universum = {
        "schema": "stufe1-universum.v1",
        "stand": "2026-12-18T00:00:00Z",
        "regeln": {},
        "daten_hash": daten_hash,
        "symbolliste_sha256": symbolliste_sha,
        "regeln_hash": regeln_hash,
        "kandidaten_a_sha256": kandidaten_sha,
        "zusammenfassung": {"reihen": 2, "aufgenommen": 2, "a": 1, "b": 1, "abgelehnt": 0},
        "symbole": [
            {
                "symbol": a, "aufgenommen": True, "seite": "A", "gruende": [],
                "datei_sha256": datei_a, "reihen_sha256": reihen_a,
                **{k: kandidat[k] for k in (
                    "kerzen_dev", "kerzen_holdout", "preis_median_usd",
                    "umsatz_median_usd",
                )},
            },
            {
                "symbol": b, "aufgenommen": True, "seite": "B", "gruende": [],
                "datei_sha256": "b" * 64, "reihen_sha256": "c" * 64,
                "kerzen_dev": 900, "kerzen_holdout": 100,
                "preis_median_usd": 100.0, "umsatz_median_usd": 2_000_000.0,
            },
        ],
    }
    kandidaten_bericht = {
        "schema": "stufe1-kandidaten.v1",
        "phase": "universum",
        "stand": "2026-12-18T00:00:00Z",
        "regeln_hash": regeln_hash,
        "daten_hash": daten_hash,
        "symbolliste_sha256": symbolliste_sha,
        "kandidaten_sha256": kandidaten_sha,
        "hinweis": "Nur Seite A.",
        "kandidaten": kandidaten,
    }
    qualitaet = {
        "schema": "stufe1-qualitaet.v1",
        "bindung": {
            "daten_hash": daten_hash,
            "symbolliste_sha256": symbolliste_sha,
            "regeln_hash": regeln_hash,
            "kandidaten_sha256": kandidaten_sha,
        },
        "zusammenfassung": {
            "kandidaten": 1, "geprueft": 1, "bestanden": 1, "fehlerhaft": 0,
            "freigegeben": True,
        },
    }
    universum_pfad.write_text(json.dumps(universum), encoding="utf-8")
    kandidaten_pfad.write_text(json.dumps(kandidaten_bericht), encoding="utf-8")
    qualitaet_pfad.write_text(json.dumps(qualitaet), encoding="utf-8")

    manifest = {
        "schema": "stufe1-run-manifest.v1",
        "status": "vorab_versiegelt",
        "commit": {"sha": _git_head()},
        "codebasis": {"dateien": lauf.codebasis_aktuell()},
        "plan": {
            "datei": "docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md",
            "text_sha256_lf": lauf.text_sha256_lf(
                ROOT / "docs" / "STRATEGIENSATZ-STUFE1-PRUEFPLAN.md"
            ),
        },
        "konfiguration": {
            "datei": "config.toml",
            "datei_text_sha256_lf": lauf.text_sha256_lf(config_pfad),
            "config_hash": config_hash(cfg),
            "wirksam": {
                "richter_zeitrahmen": "H1",
                "bars_pro_jahr": int(cfg["basis"]["bars_pro_jahr"]),
                "min_kerzen": int(cfg["daten"]["min_kerzen"]),
                "holdout_grenze": GRENZE,
            },
        },
        "holdout": {
            "holdout_grenze": GRENZE,
            "entwicklung_bis_exklusiv_utc": BEGINN,
            "holdout_beginn_utc": BEGINN,
            "seite_b_versiegelt": True,
            "seite_b_geoeffnet": False,
        },
        "versiegelung": {"seite_b_geoeffnet": False},
        "universum": {
            "datei": {"sha256": datei_hash(universum_pfad)},
            "hashes": {
                "daten_hash": daten_hash,
                "symbolliste_sha256": symbolliste_sha,
                "regeln_hash": regeln_hash,
                "kandidaten_a_sha256": kandidaten_sha,
            },
            "zusammenfassung": {"a": 1, "b": 1},
        },
        "kandidaten_a": {
            "datei": {"sha256": datei_hash(kandidaten_pfad)},
            "kandidaten_sha256": kandidaten_sha,
            "anzahl": 1,
        },
        "qualitaet_a": {
            "datei": {"sha256": datei_hash(qualitaet_pfad)},
            "freigegeben": True,
            "zusammenfassung": {
                "kandidaten": 1, "geprueft": 1, "bestanden": 1, "fehlerhaft": 0,
            },
        },
        "strategien": {
            "anzahl": len(raster),
            "raster_kombinationen_gesamt": sum(len(s.grid) for s in raster.values()),
            "liste": {
                name: {
                    "version": strategie_version(strategie),
                    "raster_kombinationen": len(strategie.grid),
                    "raster_sha256": lauf.raster_hash(strategie.grid),
                }
                for name, strategie in raster.items()
            },
        },
        "werkzeug": {
            "datei": "scripts/stufe1_a_lauf.py",
            "sha256": lauf.text_sha256_lf(Path(lauf.__file__)),
        },
    }
    manifest_pfad = ausgabe / "run-manifest-A.json"
    _schreibe_manifest(manifest_pfad, manifest)
    return {
        "basis": basis, "a": a, "b": b, "config": config_pfad,
        "universum": universum_pfad, "kandidaten": kandidaten_pfad,
        "qualitaet": qualitaet_pfad, "manifest": manifest_pfad,
        "ausgabe": tmp_path / "ausgabe",
    }


def _argumente(umg: dict[str, Any], ausgabe: Path | None = None) -> list[str]:
    return [
        "--daten", str(umg["basis"]), "--klasse", "Nasdaq",
        "--universum", str(umg["universum"]),
        "--kandidaten", str(umg["kandidaten"]),
        "--qualitaet", str(umg["qualitaet"]),
        "--manifest", str(umg["manifest"]),
        "--config", str(umg["config"]),
        "--ausgabe", str(ausgabe or umg["ausgabe"]),
    ]


def _fake_urteil(
    df: pd.DataFrame, symbol: str, strategie: Any, *,
    bestanden: bool = False, parameter: dict[str, Any] | None = None,
) -> Urteil:
    return Urteil(
        symbol=symbol,
        strategie=strategie.name,
        parameter=dict(parameter or {}),
        beschreibung=strategie.beschreibung,
        urteil="bestanden" if bestanden else "abgelehnt",
        gruende=[] if bestanden else ["Testgrund"],
        erfuellt=[],
        out_of_sample={"trades": 0} if not bestanden else {"trades": 25},
        holdout_ab=str(df["ts"].iloc[-1])[:19],
    )


def test_lade_entwicklung_gibt_nur_leere_holdout_grenze_an_den_richter() -> None:
    ts = list(pd.date_range("2023-12-31T20:00:00Z", periods=4, freq="1h"))
    ts += list(pd.date_range("2024-01-02T20:00:00Z", periods=3, freq="1h"))
    close = [100.0, 101.0, 102.0, 103.0, 999_999.0, 888_888.0, 777_777.0]
    df = pd.DataFrame({
        "ts": ts, "open": close, "high": close, "low": close, "close": close,
        "volume": [10.0] * 7, "spread": 1,
    })
    stichtag = pd.Timestamp("2024-01-01T00:00:00Z")

    entwicklung, info = lauf.lade_entwicklung(df, stichtag)

    assert info == {
        "kerzen_dev": 4,
        "holdout_kerzen_ausgeschlossen": 3,
        "holdout_ab": "2024-01-02 20:00:00",
    }
    assert len(entwicklung) == 5  # vier Entwicklungskerzen plus Grenzmarke
    assert list(entwicklung["close"].iloc[:4]) == [100.0, 101.0, 102.0, 103.0]
    assert entwicklung["ts"].iloc[-1] == pd.Timestamp("2024-01-02T20:00:00Z")
    assert bool(entwicklung[["open", "high", "low", "close", "volume"]].iloc[-1].isna().all())
    assert 999_999.0 not in entwicklung["close"].tolist()
    assert 888_888.0 not in entwicklung["close"].tolist()
    assert 777_777.0 not in entwicklung["close"].tolist()


def test_bewerte_paar_erlaubt_keinen_gesetzten_holdout(monkeypatch, umgebung) -> None:
    cfg = h1_config(str(umgebung["config"])).mit_holdout_grenze(GRENZE)
    strategie = strategien(cfg)["trend_regime"]
    grenzen = lauf.RisikoGrenzen.aus_config(cfg)
    df = pd.DataFrame({
        "ts": pd.to_datetime(["2023-12-31T23:00:00Z", "2024-01-01T00:00:00Z"], utc=True),
        "open": [1.0, float("nan")], "high": [1.0, float("nan")],
        "low": [1.0, float("nan")], "close": [1.0, float("nan")],
        "volume": [1.0, float("nan")],
    })
    gesetzt = _fake_urteil(df.iloc[:2], "X", strategie, bestanden=True,
                           parameter={"fast": 50, "slow": 200})
    gesetzt.holdout = {"bestanden": True}
    gesetzt.holdout_bestanden = True
    monkeypatch.setattr(lauf, "beurteile_walk_forward", lambda *a, **k: gesetzt)

    with pytest.raises(RuntimeError, match="Holdout-Felder"):
        lauf.bewerte_paar(df, "X", strategie, cfg, grenzen, "2024-01-01 00:00:00")


def test_bewerte_paar_kandidat_nur_mit_bestandenem_urteil_und_parameter(
    monkeypatch, umgebung,
) -> None:
    cfg = h1_config(str(umgebung["config"])).mit_holdout_grenze(GRENZE)
    strategie = strategien(cfg)["trend_regime"]
    grenzen = lauf.RisikoGrenzen.aus_config(cfg)
    df = pd.DataFrame({
        "ts": pd.to_datetime(["2023-12-31T23:00:00Z", "2024-01-01T00:00:00Z"], utc=True),
        "open": [1.0, float("nan")], "high": [1.0, float("nan")],
        "low": [1.0, float("nan")], "close": [1.0, float("nan")],
        "volume": [1.0, float("nan")],
    })

    bestanden = _fake_urteil(df, "X", strategie, bestanden=True,
                             parameter={"fast": 50, "slow": 200})
    monkeypatch.setattr(lauf, "beurteile_walk_forward", lambda *a, **k: bestanden)
    eintrag = lauf.bewerte_paar(df, "X", strategie, cfg, grenzen, "2024-01-01 00:00:00")
    assert eintrag["kandidat"] is True
    assert eintrag["parameter"] == {"fast": 50, "slow": 200}
    assert "holdout" not in eintrag

    ohne_parameter = _fake_urteil(df, "X", strategie, bestanden=True, parameter={})
    monkeypatch.setattr(lauf, "beurteile_walk_forward", lambda *a, **k: ohne_parameter)
    assert lauf.bewerte_paar(
        df, "X", strategie, cfg, grenzen, "2024-01-01 00:00:00",
    )["kandidat"] is False

    abgelehnt = _fake_urteil(df, "X", strategie, bestanden=False,
                             parameter={"fast": 50, "slow": 200})
    monkeypatch.setattr(lauf, "beurteile_walk_forward", lambda *a, **k: abgelehnt)
    assert lauf.bewerte_paar(
        df, "X", strategie, cfg, grenzen, "2024-01-01 00:00:00",
    )["kandidat"] is False


def test_baue_paare_sortiert_und_hasht_deterministisch() -> None:
    raster = {"ema_cross": "r1", "donchian": "r2"}
    eintraege = [
        {"strategie": "ema_cross", "symbol": "BBB", "kandidat": True,
         "parameter": {"fast": 10, "slow": 50}},
        {"strategie": "donchian", "symbol": "AAA", "kandidat": True,
         "parameter": {"lookback": 20}},
        {"strategie": "donchian", "symbol": "BBB", "kandidat": False,
         "parameter": {"lookback": 20}},
        {"strategie": "ema_cross", "symbol": "AAA", "kandidat": True,
         "parameter": {"fast": 20, "slow": 100}},
    ]
    paare = lauf.baue_paare(eintraege, raster)

    assert [(p["strategie"], p["symbol"]) for p in paare] == [
        ("donchian", "AAA"), ("ema_cross", "AAA"), ("ema_cross", "BBB"),
    ]
    assert paare[0]["raster_sha256"] == "r2"
    h = lauf.paare_hash(paare)
    assert h == lauf.paare_hash(list(reversed(paare)))
    geaendert = [dict(p) for p in paare]
    geaendert[0]["parameter"] = {"lookback": 40}
    assert lauf.paare_hash(geaendert) != h


def test_probelauf_nutzt_nur_seite_a_und_schreibt_keine_paarliste(
    umgebung,
) -> None:
    a = umgebung["a"]
    assert not (umgebung["basis"] / "Nasdaq" / f"{umgebung['b']}.csv.gz").exists()

    code = lauf.main(_argumente(umgebung) + [
        "--probelauf", "--symbol", a, "--strategie", "trend_regime",
    ])

    assert code == 0
    ausgabe = umgebung["ausgabe"]
    ziel = ausgabe / "probelauf-A.json"
    assert ziel.is_file()
    assert not (ausgabe / "paare-A.json").exists()
    assert not (ausgabe / "lauf-A.json").exists()
    bericht = json.loads(ziel.read_text(encoding="utf-8"))
    assert bericht["schema"] == "stufe1-probelauf-A.v1"
    assert bericht["probelauf"] is True
    assert bericht["vollstaendig"] is False
    assert bericht["gueltige_paarliste"] is False
    assert bericht["auswahl"]["symbole"] == [a]
    assert bericht["auswahl"]["strategien"] == ["trend_regime"]
    assert bericht["holdout"]["holdout_geoeffnet"] is False
    assert bericht["holdout"]["seite_b_geoeffnet"] is False
    assert bericht["bindung"]["werkzeug"] == {
        "datei": "scripts/stufe1_a_lauf.py",
        "sha256": lauf.text_sha256_lf(Path(lauf.__file__)),
    }
    assert [e["symbol"] for e in bericht["eintraege"]] == [a]
    assert [e["strategie"] for e in bericht["eintraege"]] == ["trend_regime"]
    assert umgebung["b"] not in ziel.read_text(encoding="utf-8")
    assert "holdout" not in bericht["eintraege"][0]
    assert bericht["eintraege"][0]["parameterkombinationen"] == 1
    assert set(bericht["eintraege"][0]["walk_forward"]) >= {"trades", "netto", "profit_factor"}


def test_probelauf_lehnt_b_symbol_und_fehlende_auswahl_ab(umgebung) -> None:
    with pytest.raises(SystemExit, match="--symbol"):
        lauf.main(_argumente(umgebung) + ["--probelauf"])
    with pytest.raises(SystemExit, match="Seite A"):
        lauf.main(_argumente(umgebung) + [
            "--probelauf", "--symbol", umgebung["b"],
            "--strategie", "trend_regime",
        ])
    with pytest.raises(SystemExit, match="--probelauf"):
        lauf.main(_argumente(umgebung) + [
            "--symbol", umgebung["a"], "--strategie", "trend_regime",
        ])
    assert not (umgebung["ausgabe"] / "probelauf-A.json").exists()


def test_vollauf_null_kandidaten_haelt_seite_b_versiegelt(
    umgebung, monkeypatch,
) -> None:
    monkeypatch.setattr(
        lauf, "beurteile_walk_forward",
        lambda df, symbol, strategie, *_: _fake_urteil(df, symbol, strategie),
    )

    assert lauf.main(_argumente(umgebung)) == 0

    ausgabe = umgebung["ausgabe"]
    paare_pfad = ausgabe / "paare-A.json"
    lauf_pfad = ausgabe / "lauf-A.json"
    assert paare_pfad.is_file() and lauf_pfad.is_file()
    assert not (ausgabe / "lauf-A.journal.jsonl").exists()
    paare_bericht = json.loads(paare_pfad.read_text(encoding="utf-8"))
    lauf_bericht = json.loads(lauf_pfad.read_text(encoding="utf-8"))
    assert paare_bericht["schema"] == "stufe1-paare.v1"
    assert paare_bericht["status"] == "keine_kandidaten"
    assert paare_bericht["anzahl"] == 0
    assert paare_bericht["paare"] == []
    assert paare_bericht["paare_sha256"] == lauf.paare_hash([])
    assert paare_bericht["regel_null_kandidaten"]["seite_b_zu_oeffnen"] is False
    assert "Seite B wird nicht geöffnet" in paare_bericht["regel_null_kandidaten"]["folge"]
    assert paare_bericht["holdout"]["seite_b_geoeffnet"] is False
    assert lauf_bericht["zusammenfassung"]["geprueft"] == 8
    assert lauf_bericht["zusammenfassung"]["kandidaten"] == 0
    assert lauf_bericht["paarliste"]["paare_sha256"] == lauf.paare_hash([])
    assert umgebung["b"] not in paare_pfad.read_text(encoding="utf-8")
    assert umgebung["b"] not in lauf_pfad.read_text(encoding="utf-8")


def test_vollauf_schreibt_kandidat_mit_raster_hash(
    umgebung, monkeypatch,
) -> None:
    raster_sha = json.loads(
        umgebung["manifest"].read_text(encoding="utf-8")
    )["strategien"]["liste"]["trend_regime"]["raster_sha256"]

    def fake(df, symbol, strategie, *_):
        if strategie.name == "trend_regime":
            return _fake_urteil(
                df, symbol, strategie, bestanden=True,
                parameter={"fast": 50, "slow": 200},
            )
        return _fake_urteil(df, symbol, strategie)

    monkeypatch.setattr(lauf, "beurteile_walk_forward", fake)
    assert lauf.main(_argumente(umgebung)) == 0

    ausgabe = umgebung["ausgabe"]
    bericht = json.loads((ausgabe / "paare-A.json").read_text(encoding="utf-8"))
    assert bericht["status"] == "kandidaten"
    assert bericht["anzahl"] == 1
    assert bericht["regel_null_kandidaten"]["seite_b_zu_oeffnen"] is True
    assert bericht["paare"] == [{
        "strategie": "trend_regime",
        "symbol": umgebung["a"],
        "parameter": {"fast": 50, "slow": 200},
        "raster_sha256": raster_sha,
    }]
    assert bericht["paare_sha256"] == lauf.paare_hash(bericht["paare"])
    lauf_bericht = json.loads((ausgabe / "lauf-A.json").read_text(encoding="utf-8"))
    assert lauf_bericht["paarliste"]["anzahl"] == 1
    assert lauf_bericht["paarliste"]["paare_sha256"] == bericht["paare_sha256"]


def test_vollauf_setzt_nach_abbruch_am_journal_fort(
    umgebung, monkeypatch,
) -> None:
    aufrufe: list[tuple[str, str]] = []
    abbrechen = {"aktiv": True}

    def fake(df, symbol, strategie, *_):
        aufrufe.append((strategie.name, symbol))
        if abbrechen["aktiv"] and len(aufrufe) == 2:
            raise RuntimeError("Testabbruch")
        return _fake_urteil(df, symbol, strategie)

    monkeypatch.setattr(lauf, "beurteile_walk_forward", fake)
    with pytest.raises(RuntimeError, match="Testabbruch"):
        lauf.main(_argumente(umgebung))
    ausgabe = umgebung["ausgabe"]
    journal = ausgabe / "lauf-A.journal.jsonl"
    assert journal.is_file()
    assert not (ausgabe / "paare-A.json").exists()
    assert len(aufrufe) == 2

    abbrechen["aktiv"] = False
    aufrufe.clear()
    assert lauf.main(_argumente(umgebung)) == 0
    assert len(aufrufe) == 7  # das erste Paar kommt aus dem Journal
    assert (ausgabe / "paare-A.json").is_file()
    assert not journal.exists()
    lauf_bericht = json.loads((ausgabe / "lauf-A.json").read_text(encoding="utf-8"))
    assert lauf_bericht["zusammenfassung"]["geprueft"] == 8
    assert lauf_bericht["paarliste"]["anzahl"] == 0


def test_vollauf_ueberschreibt_bestehende_paarliste_nicht(
    umgebung, monkeypatch,
) -> None:
    monkeypatch.setattr(
        lauf, "beurteile_walk_forward",
        lambda df, symbol, strategie, *_: _fake_urteil(df, symbol, strategie),
    )
    ausgabe = umgebung["ausgabe"]
    ausgabe.mkdir()
    (ausgabe / "paare-A.json").write_text("{}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="existiert bereits"):
        lauf.main(_argumente(umgebung))


def test_geaenderte_a_datei_wird_abgelehnt(umgebung) -> None:
    pfad = umgebung["basis"] / "Nasdaq" / f"{umgebung['a']}.csv.gz"
    original = pfad.read_bytes()
    pfad.write_bytes(original + b"x")
    with pytest.raises(SystemExit, match="eingefrorenen Stand"):
        lauf.main(_argumente(umgebung) + [
            "--probelauf", "--symbol", umgebung["a"],
            "--strategie", "trend_regime",
        ])


def test_geaenderte_artefakte_und_sidecar_werden_abgelehnt(umgebung) -> None:
    with pytest.raises(SystemExit, match="Manifest-Prüfsumme"):
        datei = Path(umgebung["manifest"])
        sidecar = datei.with_suffix(".sha256")
        sidecar.write_text("0" * 64 + f"  {datei.name}\n", encoding="utf-8")
        lauf.main(_argumente(umgebung) + [
            "--probelauf", "--symbol", umgebung["a"],
            "--strategie", "trend_regime",
        ])

    with pytest.raises(SystemExit, match="config.toml"):
        # Manifest neu schreiben, damit die Prüfsumme wieder stimmt.
        manifest = json.loads(Path(umgebung["manifest"]).read_text(encoding="utf-8"))
        _schreibe_manifest(Path(umgebung["manifest"]), manifest)
        config = Path(umgebung["config"])
        config.write_text(config.read_text(encoding="utf-8") + "# geändert\n", encoding="utf-8")
        lauf.main(_argumente(umgebung) + [
            "--probelauf", "--symbol", umgebung["a"],
            "--strategie", "trend_regime",
        ])


def test_geaenderte_universumsdatei_wird_abgelehnt(umgebung) -> None:
    universum = Path(umgebung["universum"])
    universum.write_text(universum.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(SystemExit, match="Universum-Datei"):
        lauf.main(_argumente(umgebung))


def test_manipulierter_manifest_config_hash_wird_abgelehnt(umgebung) -> None:
    pfad = Path(umgebung["manifest"])
    manifest = json.loads(pfad.read_text(encoding="utf-8"))
    manifest["konfiguration"]["config_hash"] = "f" * 64
    _schreibe_manifest(pfad, manifest)
    with pytest.raises(SystemExit, match="config_hash"):
        lauf.main(_argumente(umgebung) + [
            "--probelauf", "--symbol", umgebung["a"],
            "--strategie", "trend_regime",
        ])


def test_manipulierte_oder_fehlende_werkzeugbindung_wird_abgelehnt(umgebung) -> None:
    pfad = Path(umgebung["manifest"])
    original = json.loads(pfad.read_text(encoding="utf-8"))
    argumente = _argumente(umgebung) + [
        "--probelauf", "--symbol", umgebung["a"],
        "--strategie", "trend_regime",
    ]

    manifest = json.loads(json.dumps(original))
    manifest["werkzeug"]["sha256"] = "f" * 64
    _schreibe_manifest(pfad, manifest)
    with pytest.raises(SystemExit, match="Werkzeugversion"):
        lauf.main(argumente)

    manifest = json.loads(json.dumps(original))
    manifest["werkzeug"]["datei"] = "scripts/anderes_werkzeug.py"
    _schreibe_manifest(pfad, manifest)
    with pytest.raises(SystemExit, match="Werkzeugdatei"):
        lauf.main(argumente)

    manifest = json.loads(json.dumps(original))
    del manifest["werkzeug"]
    _schreibe_manifest(pfad, manifest)
    with pytest.raises(SystemExit, match="werkzeug fehlt"):
        lauf.main(argumente)

    assert not (umgebung["ausgabe"] / "probelauf-A.json").exists()


def test_codebasis_dateien_erkennt_aenderung_und_neue_datei(
    tmp_path: Path, monkeypatch,
) -> None:
    repo = tmp_path / "repo"
    (repo / "orakel").mkdir(parents=True)
    (repo / "orakel" / "x.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "config.toml").write_text("a = 1\n", encoding="utf-8")
    monkeypatch.setattr(lauf, "WURZEL", repo)
    dateien = ("config.toml",)
    verzeichnisse = ("orakel",)
    basis = {"dateien": lauf.codebasis_aktuell(
        dateien=dateien, verzeichnisse=verzeichnisse,
    )}
    assert set(basis["dateien"]) == {"config.toml", "orakel/x.py"}
    lauf.pruefe_codebasis_dateien(
        basis, dateien=dateien, verzeichnisse=verzeichnisse,
    )

    (repo / "orakel" / "x.py").write_text("x = 2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="Codebasis"):
        lauf.pruefe_codebasis_dateien(
            basis, dateien=dateien, verzeichnisse=verzeichnisse,
        )
    (repo / "orakel" / "x.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "orakel" / "neu.py").write_text("y = 1\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="ungebundene"):
        lauf.pruefe_codebasis_dateien(
            basis, dateien=dateien, verzeichnisse=verzeichnisse,
        )
    (repo / "orakel" / "neu.py").unlink()
    unvollstaendig = {"dateien": dict(basis["dateien"])}
    del unvollstaendig["dateien"]["config.toml"]
    with pytest.raises(SystemExit, match="Pflichtdatei fehlt"):
        lauf.pruefe_codebasis_dateien(
            unvollstaendig, dateien=dateien, verzeichnisse=verzeichnisse,
        )


def test_stream_lader_stoppt_vor_holdout_preisen(tmp_path: Path) -> None:
    import gzip

    pfad = tmp_path / "AAA.csv.gz"
    zeilen = [
        "ts,open,high,low,close,tick_volume,real_volume,spread",
        "2023-12-31T22:00:00Z,100,101,99,100,10,1000,1",
        "2023-12-31T23:00:00Z,100,101,99,100,10,1000,1",
        # Erste Holdout-Kerze: Preise absichtlich unlesbar. Der Lader darf sie
        # wegen des Stopps am Zeitstempel nie parsen.
        "2024-01-02T14:30:00Z,KAPUTT,KAPUTT,KAPUTT,KAPUTT,10,1000,1",
        "2024-01-02T15:30:00Z,100,101,99,100,10,1000,1",
    ]
    with gzip.open(pfad, "wt", encoding="utf-8", newline="") as datei:
        datei.write("\n".join(zeilen) + "\n")
    entwicklung, info = lauf.lade_entwicklung_aus_datei(
        pfad, pd.Timestamp("2024-01-01T00:00:00Z"),
    )
    assert info == {"kerzen_dev": 2, "holdout_ab": "2024-01-02 14:30:00"}
    assert len(entwicklung) == 3
    assert entwicklung["close"].iloc[:2].tolist() == [100.0, 100.0]
    assert bool(entwicklung["close"].iloc[-1] != entwicklung["close"].iloc[-1])


def test_fortsetzung_lehnt_geaenderte_datei_ab(umgebung, monkeypatch) -> None:
    aufrufe: list[tuple[str, str]] = []
    abbrechen = {"aktiv": True}

    def fake(df, symbol, strategie, *_):
        aufrufe.append((strategie.name, symbol))
        if abbrechen["aktiv"] and len(aufrufe) == 2:
            raise RuntimeError("Testabbruch")
        return _fake_urteil(df, symbol, strategie)

    monkeypatch.setattr(lauf, "beurteile_walk_forward", fake)
    with pytest.raises(RuntimeError, match="Testabbruch"):
        lauf.main(_argumente(umgebung))
    ausgabe = umgebung["ausgabe"]
    assert (ausgabe / "lauf-A.journal.jsonl").is_file()

    daten_pfad = umgebung["basis"] / "Nasdaq" / f"{umgebung['a']}.csv.gz"
    original = daten_pfad.read_bytes()
    daten_pfad.write_bytes(original + b"x")
    abbrechen["aktiv"] = False
    with pytest.raises(SystemExit, match="eingefrorenen Stand"):
        lauf.main(_argumente(umgebung))
    assert not (ausgabe / "paare-A.json").exists()
    assert (ausgabe / "lauf-A.journal.jsonl").is_file()

    daten_pfad.write_bytes(original)
    aufrufe.clear()
    assert lauf.main(_argumente(umgebung)) == 0
    assert len(aufrufe) == 7
    assert (ausgabe / "paare-A.json").is_file()


def _git_in(repo: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", "-C", str(repo), *args],  # noqa: S607 - fester Programmname
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def test_pruefe_codebasis_erkennt_aenderung_und_untracked(
    tmp_path: Path, monkeypatch,
) -> None:
    repo = tmp_path / "repo"
    (repo / "orakel").mkdir(parents=True)
    (repo / "scripts").mkdir()
    (repo / "orakel" / "x.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "config.toml").write_text("a = 1\n", encoding="utf-8")
    for name in (
        "level_reentry_pruefung.py", "stufe1_universum.py",
        "stufe1_qualitaet.py", "stufe1_a_lauf.py",
    ):
        (repo / "scripts" / name).write_text("x = 1\n", encoding="utf-8")
    _git_in(repo, "init", "-q")
    _git_in(repo, "config", "user.email", "test@example.invalid")
    _git_in(repo, "config", "user.name", "Test")
    _git_in(repo, "add", "-A")
    _git_in(repo, "commit", "-q", "-m", "Start")
    commit = _git_in(repo, "rev-parse", "HEAD")
    monkeypatch.setattr(lauf, "WURZEL", repo)

    assert lauf.pruefe_codebasis(commit) == commit

    (repo / "orakel" / "x.py").write_text("x = 2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="weicht vom Manifest-Commit"):
        lauf.pruefe_codebasis(commit)
    _git_in(repo, "checkout", "--", "orakel/x.py")

    (repo / "scripts" / "stufe1_a_lauf.py").write_text("x = 2\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="weicht vom Manifest-Commit"):
        lauf.pruefe_codebasis(commit)
    _git_in(repo, "checkout", "--", "scripts/stufe1_a_lauf.py")

    (repo / "orakel" / "neu.py").write_text("y = 1\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="ungebundene Änderungen"):
        lauf.pruefe_codebasis(commit)

    with pytest.raises(SystemExit, match="nicht gefunden"):
        lauf.pruefe_codebasis("0" * 40)
