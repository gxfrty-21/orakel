"""Fokussierte Tests fuer scripts/of_entwicklung.py.

Geprueft werden die 3.354 Registrierungskandidaten (559 x 6 Varianten), der
strikte Entwicklungsleser mit Holdout-Grenzmarke ohne Holdout-Preis-Parsing,
die Sperre gegen Holdout-Felder im Richter-Urteil, die Registerpruefung im
Lesemodus und die Zusammenfassung des Entwicklungs-Walk-Forward.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import of_entwicklung as oe  # noqa: E402
from orakel.config import load_config  # noqa: E402
from orakel.experimente import gates_aus_config, gates_hash, paper_schluessel  # noqa: E402
from orakel.holdout import parameter_hash  # noqa: E402


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _zeile(ts: str, **werte: Any) -> list[str]:
    standard = {
        "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5,
        "volume": 10.0, "real_volume": "100", "spread": "0", "session_break": "0",
    }
    standard.update(werte)
    return [
        ts, str(standard["open"]), str(standard["high"]), str(standard["low"]),
        str(standard["close"]), str(standard["volume"]),
        str(standard["real_volume"]), str(standard["spread"]),
        str(standard["session_break"]),
    ]


def _schreibe_gz(pfad: Path, zeilen: list[list[str]]) -> None:
    with gzip.open(pfad, "wt", encoding="utf-8", newline="") as datei:
        schreiber = csv.writer(datei, lineterminator="\n")
        schreiber.writerow(oe.of.SPALTEN)
        schreiber.writerows(zeilen)


def test_variantenliste_und_kandidatenliste_559_mal_6() -> None:
    varianten = oe.variantenliste()
    assert [v["variante"] for v in varianten] == [
        "OF-1-L20", "OF-1-L40", "OF-1-L55",
        "OF-2-N20", "OF-2-N40", "OF-2-N80",
    ]
    assert varianten[0]["parameter"] == {"L": 20}
    assert varianten[5]["parameter"] == {"profil_fenster": 80, "zone_atr": 0.75}

    symbole = [f"S{i:03d}" for i in range(559)]
    protokolle = {"of1": {"hypothese": "H1"}, "of2": {"hypothese": "H2"}}
    kandidaten = oe.kandidatenliste(symbole, protokolle)
    assert len(kandidaten) == 3354
    assert {k["variante"] for k in kandidaten} == {v["variante"] for v in varianten}
    assert all(k["holdout_budget"] == 1 for k in kandidaten)
    assert all(k["zeitrahmen"] == "H1" for k in kandidaten)
    assert all(k["symbol"] == k["symbol"].upper() for k in kandidaten)
    je_variante = {
        name: sum(1 for k in kandidaten if k["variante"] == name)
        for name in (v["variante"] for v in varianten)
    }
    assert set(je_variante.values()) == {559}
    assert len({(k["symbol"], k["strategie"], json.dumps(k["parameter"], sort_keys=True)) for k in kandidaten}) == 3354
    with pytest.raises(SystemExit, match="559er-Universum"):
        oe.kandidatenliste(symbole[:558], protokolle)
    with pytest.raises(SystemExit, match="nicht sortiert"):
        oe.kandidatenliste(list(reversed(symbole)), protokolle)


def test_entwicklungsleser_nutzt_nur_zeitstempel_der_holdout_grenze(tmp_path: Path) -> None:
    pfad = tmp_path / "TEST.csv.gz"
    dev_zeilen = [
        ["2014-11-21T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        _zeile("2014-11-24T14:00:00Z", open=100, high=101, low=99, close=100.5, volume=10),
        _zeile("2014-11-24T15:00:00Z", open=100.5, high=102, low=100, close=101.5, volume=20),
    ]
    holdout_zeilen = [
        ["2024-01-02T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        ["2024-02-01T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
    ]
    _schreibe_gz(pfad, dev_zeilen + holdout_zeilen)
    daten = oe._lies_symbol_entwicklung_mit_grenze(
        pfad, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=1,
        erwarteter_ziel_sha=_sha(pfad),
    )
    assert daten.close.tolist() == [100.5, 101.5]
    assert daten.tick_volume.tolist() == [10.0, 20.0]
    assert daten.holdout_ab == "2024-01-02 14:00:00"
    assert daten.dev_kerzen == 2
    assert daten.o_pre_roh_zeilen == 1
    assert daten.ts == ("2014-11-24T14:00:00Z", "2014-11-24T15:00:00Z")
    assert list(daten.ts) == ["2014-11-24T14:00:00Z", "2014-11-24T15:00:00Z"]

    df = oe._df_fuer_richter(daten)
    assert len(df) == 3
    assert list(df.columns) == ["ts", "open", "high", "low", "close", "volume"]
    letzte = df.iloc[-1]
    assert str(letzte["ts"])[:19] == "2024-01-02 14:00:00"
    assert all(np.isnan(float(letzte[c])) for c in ("open", "high", "low", "close", "volume"))
    assert str(df["ts"].iloc[1])[:19] == "2014-11-24 15:00:00"

    # Andere (immer noch unlesbare) Holdout-Werte duerfen das Ergebnis nicht aendern.
    geaendert = tmp_path / "TEST2.csv.gz"
    _schreibe_gz(geaendert, dev_zeilen + [
        ["2024-01-02T14:00:00Z", "ANDERS", "ANDERS", "ANDERS", "ANDERS", "y", "y", "y", "y"],
    ])
    daten2 = oe._lies_symbol_entwicklung_mit_grenze(
        geaendert, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=1,
        erwarteter_ziel_sha=_sha(geaendert),
    )
    assert daten2.holdout_ab == daten.holdout_ab
    np.testing.assert_array_equal(daten2.close, daten.close)

    with pytest.raises(SystemExit, match="Datei-SHA-256"):
        oe._lies_symbol_entwicklung_mit_grenze(
            pfad, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=1,
            erwarteter_ziel_sha="0" * 64,
        )
    ohne_grenze = tmp_path / "OHNE.csv.gz"
    _schreibe_gz(ohne_grenze, dev_zeilen[1:])
    with pytest.raises(SystemExit, match="keine Holdout-Grenzkerze"):
        oe._lies_symbol_entwicklung_mit_grenze(
            ohne_grenze, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=0,
            erwarteter_ziel_sha=_sha(ohne_grenze),
        )


def test_urteil_mit_holdout_feldern_oder_falscher_grenze_wird_abgelehnt() -> None:
    gueltig = SimpleNamespace(
        holdout={}, holdout_bestanden=None, holdout_zugriff_id=None,
        holdout_ab="2024-01-02 14:00:00",
    )
    oe._pruefe_urteil_versiegelt(gueltig, "TEST", "2024-01-02 14:00:00")
    with pytest.raises(RuntimeError, match="Holdout-Felder"):
        oe._pruefe_urteil_versiegelt(
            SimpleNamespace(
                holdout={"bestanden": True}, holdout_bestanden=None,
                holdout_zugriff_id=None, holdout_ab="2024-01-02 14:00:00",
            ),
            "TEST", "2024-01-02 14:00:00",
        )
    with pytest.raises(RuntimeError, match="Holdout-Felder"):
        oe._pruefe_urteil_versiegelt(
            SimpleNamespace(
                holdout={}, holdout_bestanden=False, holdout_zugriff_id=1,
                holdout_ab="2024-01-02 14:00:00",
            ),
            "TEST", "2024-01-02 14:00:00",
        )
    with pytest.raises(RuntimeError, match="Holdout-Grenze"):
        oe._pruefe_urteil_versiegelt(
            SimpleNamespace(
                holdout={}, holdout_bestanden=None, holdout_zugriff_id=None,
                holdout_ab="2023-12-29 20:00:00",
            ),
            "TEST", "2024-01-02 14:00:00",
        )


def _db_anlegen(tmp_path: Path, zeilen: list[tuple[Any, ...]]) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    db = tmp_path / "reg.db"
    con = sqlite3.connect(db)
    con.execute(
        "CREATE TABLE experimente (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "symbol TEXT, strategie TEXT, parameter TEXT, parameter_hash TEXT, "
        "paper_schluessel TEXT, zeitrahmen TEXT, gates_hash TEXT, holdout_budget INTEGER)"
    )
    con.execute(
        "CREATE TABLE holdout_zugriffe (symbol TEXT, strategie TEXT, parameter_hash TEXT)"
    )
    con.executemany(
        "INSERT INTO experimente(symbol,strategie,parameter,parameter_hash,"
        "paper_schluessel,zeitrahmen,gates_hash,holdout_budget) VALUES (?,?,?,?,?,?,?,?)",
        zeilen,
    )
    con.commit()
    con.close()
    return db


def test_lese_registrierung_ro_prueft_budget_gates_und_holdout(tmp_path: Path) -> None:
    cfg = load_config(ROOT / "config.toml")
    gh = gates_hash(gates_aus_config(cfg))
    kandidaten = [
        {
            "symbol": "AAA", "strategie": "of1_sweep", "familie": "OF-1",
            "variante": "OF-1-L20", "parameter": {"L": 20},
        },
        {
            "symbol": "AAA", "strategie": "of2_lvn", "familie": "OF-2",
            "variante": "OF-2-N40", "parameter": {"profil_fenster": 40, "zone_atr": 0.75},
        },
    ]
    zeilen = []
    for k in kandidaten:
        p, _ = oe.normalisiere_parameter(k["parameter"])
        ph = parameter_hash(p)
        zeilen.append((
            k["symbol"], k["strategie"], json.dumps(p, sort_keys=True), ph,
            paper_schluessel(k["strategie"], p), "H1", gh, 1,
        ))
    db = _db_anlegen(tmp_path, zeilen)
    reg, summary = oe._lese_registrierung_ro(db, kandidaten, cfg)
    assert len(reg) == 2
    assert summary["kandidaten"] == 2
    assert summary["status_gueltig"] == 2
    assert summary["holdout_budget_summe"] == 2
    assert summary["holdout_oeffnungen"] == 0
    assert summary["gates_hash"] == gh
    assert reg[("AAA", "of1_sweep", parameter_hash({"L": 20}))]["variante"] == "OF-1-L20"

    # Holdout-Oeffnung fuer einen OF-Kandidaten sperrt den Lauf.
    con = sqlite3.connect(db)
    con.execute(
        "INSERT INTO holdout_zugriffe(symbol,strategie,parameter_hash) VALUES (?,?,?)",
        ("AAA", "of1_sweep", parameter_hash({"L": 20})),
    )
    con.commit()
    con.close()
    with pytest.raises(SystemExit, match="OF-Holdout-Protokoll"):
        oe._lese_registrierung_ro(db, kandidaten, cfg)

    # Fehlende Zeile oder falsches Budget werden abgelehnt.
    db2 = _db_anlegen(tmp_path / "zwei", zeilen[:1])
    with pytest.raises(SystemExit, match="unvollstaendig"):
        oe._lese_registrierung_ro(db2, kandidaten, cfg)
    db3 = _db_anlegen(tmp_path / "drei", [zeilen[0][:-1] + (2,), zeilen[1]])
    with pytest.raises(SystemExit, match="Registerzeile weicht ab"):
        oe._lese_registrierung_ro(db3, kandidaten, cfg)


def test_zusammenfassung_zaehlt_familien_varianten_und_bestandene() -> None:
    def k(symbol: str, familie: str, strategie: str, variante: str,
          parameter: dict[str, Any], urteil: str, bestanden: bool,
          finaler_parameter: dict[str, Any] | None, trades: int = 25) -> dict[str, Any]:
        return {
            "symbol": symbol, "familie": familie, "strategie": strategie,
            "variante": variante, "parameter": parameter,
            "finaler_parameter": finaler_parameter,
            "ohne_parameter": finaler_parameter is None,
            "urteil": urteil, "entwicklung_bestanden": bestanden,
            "walk_forward": {"trades": trades},
            "walk_forward_fenster_bestanden_pct": 80.0,
            "robustheit_anteil": 0.5, "zufall_p_wert": 0.05,
            "monte_carlo_dd_p95": 8.0,
            "kosten_bedingung_2x_4x_8x_erfuellt": bestanden,
            "registrierung_id": 1 if bestanden else 2,
        }
    p40 = {"profil_fenster": 40, "zone_atr": 0.75}
    p80 = {"profil_fenster": 80, "zone_atr": 0.75}
    kandidaten = [
        k("AAA", "OF-1", "of1_sweep", "OF-1-L20", {"L": 20}, "bestanden", True, {"L": 20}),
        k("AAA", "OF-1", "of1_sweep", "OF-1-L40", {"L": 40}, "abgelehnt", False, {"L": 40}),
        k("AAA", "OF-2", "of2_lvn", "OF-2-N40", p40, "bestanden", True, p40),
        k("BBB", "OF-2", "of2_lvn", "OF-2-N80", p80, "abgelehnt", False, None, 0),
    ]
    symbole = [{"symbol": "AAA"}, {"symbol": "BBB"}]
    z = oe._baue_zusammenfassung(kandidaten, symbole)
    assert z["symbole"] == 2
    assert z["wfo_pruefungen"] == 4
    assert z["wfo_bestanden"] == 2
    assert z["wfo_abgelehnt"] == 2
    assert z["wfo_ohne_parameter"] == 1
    assert z["walk_forward_trades"] == 75
    assert z["kosten_bedingung_2x_4x_8x_bestanden"] == 2
    assert z["je_familie"]["OF-1"]["bestanden"] == 1
    assert z["je_familie"]["OF-1"]["abgelehnt"] == 1
    assert z["je_familie"]["OF-1"]["ohne_parameter"] == 0
    assert z["je_familie"]["OF-2"]["bestanden"] == 1
    assert z["je_familie"]["OF-2"]["abgelehnt"] == 1
    assert z["je_familie"]["OF-2"]["ohne_parameter"] == 1
    assert z["je_variante"]["OF-1-L20"]["bestanden"] == 1
    assert z["je_variante"]["OF-1-L40"]["abgelehnt"] == 1
    assert z["je_variante"]["OF-2-N40"]["bestanden"] == 1
    assert z["je_variante"]["OF-2-N40"]["geprueft"] == 1
    assert z["je_variante"]["OF-2-N80"]["ohne_parameter"] == 1
    assert [e["symbol"] for e in z["bestandene_kandidaten"]] == ["AAA", "AAA"]
    assert [e["variante"] for e in z["bestandene_kandidaten"]] == ["OF-1-L20", "OF-2-N40"]
