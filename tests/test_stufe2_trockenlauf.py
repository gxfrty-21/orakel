"""Fokussierte Tests für den rein lesenden Stufe-2-Trockenlauf OF-1/OF-2.

Geprüft werden Entwicklungsgewinner, Registerzeilen, Budget 1, A-Fenster-
Bindung, Dateischutz, Datenbank-Schutz (mode=ro), CLI und fail-closed Fehler.
Kein Test öffnet einen Holdout oder liest Kerzen.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from orakel import stufe2_trockenlauf as st
from orakel.config import load_config
from orakel.experimente import gates_aus_config, gates_hash, paper_schluessel
from orakel.holdout import parameter_hash
from tests.of_bericht_helfer import gewinner as _gewinner


def _manifest(symbole: list[str]) -> dict[str, Any]:
    dateien: list[dict[str, Any]] = []
    for symbol in sorted(symbole):
        o_pre = 10
        o_post_entwicklung = 9000
        o_post_im_a_fenster = 500
        a_fenster = 2500
        n = 2000
        dev_n = o_post_entwicklung + o_pre
        zeilen = dev_n + a_fenster
        dateien.append({
            "symbol": symbol,
            "datei": f"Nasdaq/{symbol}.csv.gz",
            "ziel_sha256": hashlib.sha256(
                f"ziel-{symbol}".encode("utf-8")
            ).hexdigest(),
            "nicht_ts_sha256": hashlib.sha256(
                f"nicht-ts-{symbol}".encode("utf-8")
            ).hexdigest(),
            "zeilen": zeilen,
            "dev_n": dev_n,
            "o_pre": o_pre,
            "o_post": o_post_entwicklung + o_post_im_a_fenster,
            "n": n,
            "o_post_entwicklung": o_post_entwicklung,
            "o_post_im_a_fenster": o_post_im_a_fenster,
            "a_fenster": a_fenster,
            "von_utc": "2014-11-24T00:00:00Z",
            "bis_utc": "2026-12-11T21:00:00Z",
            "qualitaet_ok": True,
            "qualitaet_warnungen": [],
            "qualitaet_stoerwarnungen": [],
        })
    summen_felder = (
        "zeilen", "dev_n", "o_pre", "o_post", "n",
        "o_post_entwicklung", "o_post_im_a_fenster", "a_fenster",
    )
    summen = {
        feld: sum(d[feld] for d in dateien) for feld in summen_felder
    }
    summen.update({
        "dateien": len(dateien),
        "holdout_geoeffnet": False,
        "seite_b_geoeffnet": False,
        "holdout_kerzen_gelesen": False,
    })
    liste = sorted(symbole)
    kanonik = hashlib.sha256(
        json.dumps(
            liste, ensure_ascii=False, separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    return {
        "schema": "paper-testplan-a-fenster.v1",
        "fenster": {
            "entwicklung_bis_utc_exklusiv": "2024-01-01T00:00:00Z",
            "entwicklung_bis_label_inklusive": "2023-12-31",
            "a_fenster_von_utc": "2024-01-01T00:00:00Z",
            "a_fenster_bis_utc": "2026-12-11T21:00:00Z",
            "versiegelt": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "holdout_kerzen_gelesen": False,
        },
        "summen": summen,
        "of_universum": {
            "symbole_anzahl": len(liste),
            "symbole_sortiert": liste,
            "symbole_kanonik_sha256": kanonik,
        },
        "dateien": dateien,
    }


def _entwicklung(
    kandidaten: list[dict[str, Any]],
    manifest: dict[str, Any],
    manifest_sha: str,
    gates: dict[str, Any],
) -> dict[str, Any]:
    summe_a = sum(d["a_fenster"] for d in manifest["dateien"])
    summe_dev = sum(d["o_post_entwicklung"] for d in manifest["dateien"])
    return {
        "schema": "paper-testplan-of-entwicklung-walk-forward.v1",
        "paper": {
            "paper_only": True,
            "order_freigabe": False,
            "keine_order": True,
            "kein_broker": True,
            "kein_pruefe_holdout": True,
            "holdout_geoeffnet": False,
            "seite_b_geoeffnet": False,
            "alter_holdout_verwendet": False,
            "config_unveraendert": True,
            "richter_unveraendert": True,
        },
        "bindung": {
            "a_fenster_manifest": {
                "pfad": "a-fenster-manifest.json",
                "sha256": manifest_sha,
            },
            "universum": {
                "symbole_anzahl": manifest["of_universum"]["symbole_anzahl"],
                "kanonik_sha256": manifest["of_universum"][
                    "symbole_kanonik_sha256"
                ],
            },
            "daten": {"dev_zeilen_geparst": summe_dev},
        },
        "fenster": {
            "entwicklung": {"zeilen_geparst": summe_dev},
            "o_pre": {"geparst": False, "ausgewertet": False},
            "a_fenster": {
                "status": "versiegelt_nicht_beruehrt",
                "zeilen_laut_manifest": manifest["summen"]["a_fenster"],
                "zeilen_laut_manifest_der_559": summe_a,
                "zeilen_geparst": 0,
                "grenzmarken_zeitstempel": len(manifest["dateien"]),
                "holdout_preise_an_richter": False,
                "geoeffnet": False,
                "ausgewertet": False,
            },
        },
        "holdout": {
            "holdout_grenze": "2023-12-31",
            "entwicklung_bis_exklusiv_utc": "2024-01-01T00:00:00Z",
            "holdout_beginn_utc": "2024-01-01T00:00:00Z",
            "holdout_geoeffnet": False,
            "holdout_preise_an_richter": False,
            "holdout_kerzen_geparst": 0,
            "seite_b_geoeffnet": False,
        },
        "registrierung": {
            "kandidaten": len(kandidaten),
            "gates_hash": gates_hash(gates),
            "holdout_oeffnungen": 0,
            "holdout_budget_je_kandidat": 1,
            "holdout_zugriffe_db": 0,
        },
        "zusammenfassung": {
            "holdout_geoeffnet": False,
            "a_fenster_beruehrt": False,
            "holdout_kerzen_geparst": 0,
            "pruefe_holdout_aufgerufen": False,
            "order": False,
            "wfo_bestanden": len(kandidaten),
            "bestandene_kandidaten": [
                {
                    "symbol": g["symbol"],
                    "familie": g["familie"],
                    "strategie": g["strategie"],
                    "variante": g["variante"],
                    "parameter": g["parameter"],
                    "registrierung_id": g["registrierung_id"],
                }
                for g in kandidaten
            ],
        },
        "kandidaten": list(kandidaten),
    }


def _schreibe_db(
    db_pfad: Path,
    kandidaten: list[dict[str, Any]],
    gates: dict[str, Any],
) -> None:
    verbindung = sqlite3.connect(db_pfad)
    try:
        verbindung.execute(
            "CREATE TABLE experimente ("
            "id INTEGER PRIMARY KEY, symbol TEXT, strategie TEXT, "
            "parameter TEXT, parameter_hash TEXT, paper_schluessel TEXT, "
            "zeitrahmen TEXT, gates TEXT, gates_hash TEXT, "
            "holdout_budget INTEGER)"
        )
        verbindung.execute(
            "CREATE TABLE holdout_zugriffe ("
            "id INTEGER PRIMARY KEY, symbol TEXT, strategie TEXT, "
            "parameter_hash TEXT)"
        )
        gates_text = json.dumps(gates, sort_keys=True, separators=(",", ":"))
        gates_wert = gates_hash(gates)
        for g in kandidaten:
            parameter = g["finaler_parameter"]
            verbindung.execute(
                "INSERT INTO experimente (id, symbol, strategie, parameter, "
                "parameter_hash, paper_schluessel, zeitrahmen, gates, "
                "gates_hash, holdout_budget) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    g["registrierung_id"], g["symbol"], g["strategie"],
                    json.dumps(parameter), g["parameter_hash"],
                    paper_schluessel(g["strategie"], parameter), "H1",
                    gates_text, gates_wert, 1,
                ),
            )
        verbindung.commit()
    finally:
        verbindung.close()


def _fall(
    tmp_path: Path,
    kandidaten: list[dict[str, Any]],
    *,
    gates: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if gates is None:
        gates = {"schema": "experiment-gates.v1", "min_profit_factor": 1.15}
    ordner = tmp_path / f"fall-{len(list(tmp_path.iterdir()))}"
    ordner.mkdir()
    symbole = sorted({g["symbol"] for g in kandidaten})
    manifest = _manifest(symbole)
    manifest_pfad = ordner / "a-fenster-manifest.json"
    manifest_pfad.write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8",
    )
    manifest_sha = hashlib.sha256(manifest_pfad.read_bytes()).hexdigest()
    entwicklung = _entwicklung(kandidaten, manifest, manifest_sha, gates)
    entwicklung_pfad = ordner / "entwicklung.json"
    entwicklung_pfad.write_text(
        json.dumps(entwicklung, ensure_ascii=False), encoding="utf-8",
    )
    dev_sha = hashlib.sha256(entwicklung_pfad.read_bytes()).hexdigest()
    gewinner = [
        g for g in kandidaten
        if g.get("entwicklung_bestanden") is True and g.get("finaler_parameter")
    ]
    erwartete_je_familie = {
        familie: sum(1 for g in gewinner if g.get("familie") == familie)
        for familie in ("OF-1", "OF-2")
    }
    db_pfad = ordner / "register.db"
    _schreibe_db(db_pfad, kandidaten, gates)
    return {
        "ordner": ordner,
        "manifest_pfad": manifest_pfad,
        "dev_pfad": entwicklung_pfad,
        "db_pfad": db_pfad,
        "manifest": manifest,
        "dev": entwicklung,
        "kandidaten": kandidaten,
        "gates": gates,
        "manifest_sha": manifest_sha,
        "dev_sha": dev_sha,
        "erwartete_gewinner": len(gewinner),
        "erwartete_gewinner_je_familie": erwartete_je_familie,
    }


def _schreibe_dev(fall: dict[str, Any]) -> None:
    fall["dev_pfad"].write_text(
        json.dumps(fall["dev"], ensure_ascii=False), encoding="utf-8",
    )
    fall["dev_sha"] = hashlib.sha256(
        fall["dev_pfad"].read_bytes()
    ).hexdigest()


def _schreibe_manifest_und_binde(fall: dict[str, Any]) -> str:
    fall["manifest_pfad"].write_text(
        json.dumps(fall["manifest"], ensure_ascii=False), encoding="utf-8",
    )
    sha = hashlib.sha256(fall["manifest_pfad"].read_bytes()).hexdigest()
    fall["manifest_sha"] = sha
    fall["dev"]["bindung"]["a_fenster_manifest"]["sha256"] = sha
    _schreibe_dev(fall)
    return sha


def _starte(fall: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
    kwargs.setdefault("gates_hash_erwartet", gates_hash(fall["gates"]))
    kwargs.setdefault("manifest_pfad", fall["manifest_pfad"])
    kwargs.setdefault("db_pfad", fall["db_pfad"])
    kwargs.setdefault("erwartete_entwicklung_sha256", fall["dev_sha"])
    kwargs.setdefault("erwartete_manifest_sha256", fall["manifest_sha"])
    kwargs.setdefault("erwartete_gewinner", fall["erwartete_gewinner"])
    kwargs.setdefault(
        "erwartete_gewinner_je_familie",
        fall["erwartete_gewinner_je_familie"],
    )
    return st.trockenlauf(fall["dev_pfad"], **kwargs)


def _fall_kandidaten() -> list[dict[str, Any]]:
    return [
        _gewinner("AAA", "OF-1", "OF-1-L20", registrierung_id=1),
        _gewinner("BBB", "OF-1", "OF-1-L40", registrierung_id=2),
        _gewinner("CCC", "OF-2", "OF-2-N40", registrierung_id=3),
    ]


def _db_aendern(
    db_pfad: Path, sql: str, parameter: tuple[Any, ...] = (),
) -> None:
    verbindung = sqlite3.connect(db_pfad)
    try:
        verbindung.execute(sql, parameter)
        verbindung.commit()
    finally:
        verbindung.close()


def test_trockenlauf_prueft_gewinner_registrierungen_budget_und_a_fenster(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())

    ergebnis = _starte(fall, stand="2026-12-25T00:00:00Z")

    assert ergebnis["schema"] == "paper-testplan-of-stufe2-trockenlauf.v1"
    assert ergebnis["stand"] == "2026-12-25T00:00:00Z"
    assert ergebnis["status"] == "stufe2_trockenlauf_bereit"
    assert ergebnis["read_only"] is True
    assert ergebnis["holdout_geoeffnet"] is False
    assert ergebnis["holdout_kerzen_geparst"] == 0
    assert ergebnis["pruefe_holdout_aufgerufen"] is False
    assert ergebnis["datenbank_geaendert"] is False
    assert ergebnis["datenbank_modus"] == "ro"
    assert ergebnis["paper"]["order_freigabe"] is False

    z = ergebnis["zusammenfassung"]
    assert z["entwicklungsgewinner"] == 3
    assert z["registrierungen_ok"] == 3
    assert z["budget_je_kandidat"] == 1
    assert z["budget_summe"] == 3
    assert z["holdout_oeffnungen"] == 0
    assert z["erwartete_oeffnungen"] == 3
    assert z["a_fenster_gebunden"] is True
    assert z["holdout_geoeffnet"] is False
    assert z["datenbank_geaendert"] is False
    assert z["je_familie"]["OF-1"]["entwicklungsgewinner"] == 2
    assert z["je_familie"]["OF-2"]["entwicklungsgewinner"] == 1

    p = ergebnis["pruefungen"]
    assert p["entwicklungsgewinner"]["erwartet"] == 3
    assert p["entwicklungsgewinner"]["erwartet_je_familie"] == {
        "OF-1": 2, "OF-2": 1,
    }
    assert p["entwicklungsgewinner"]["je_familie"] == {"OF-1": 2, "OF-2": 1}
    assert p["entwicklungsgewinner"]["je_variante"] == {
        "OF-1-L20": 1, "OF-1-L40": 1, "OF-2-N40": 1,
    }
    assert p["registrierungen"]["ok"] == 3
    assert p["registrierungen"]["gesamt_geprueft"] == 3
    assert p["registrierungen"]["gesamt_ok"] == 3
    assert p["registrierungen"]["zeitrahmen"] == "H1"
    assert p["registrierungen"]["gates_unveraendert"] is True
    assert p["budget"]["geprueft"] == 3
    assert p["budget"]["budget_je_kandidat"] == 1
    assert p["budget"]["holdout_oeffnungen"] == 0
    assert p["budget"]["rest_budget"] == 3
    assert p["a_fenster"]["gebunden"] is True
    assert p["a_fenster"]["versiegelt"] is True
    assert p["a_fenster"]["holdout_geoeffnet"] is False
    assert p["a_fenster"]["a_fenster_von_utc"] == "2024-01-01T00:00:00Z"
    assert p["a_fenster"]["a_fenster_bis_utc"] == "2026-12-11T21:00:00Z"
    assert p["a_fenster"]["universum_symbole"] == 3
    assert p["a_fenster"]["gewinner_im_universum"] == 3
    assert p["a_fenster"]["gewinner_mit_a_fenster"] == 3
    assert p["a_fenster"]["gewinner_a_fenster_zeilen"] == 3 * 2500

    assert ergebnis["plan"]["kandidaten"] == 3
    assert ergebnis["plan"]["erwartete_oeffnungen"] == 3
    assert ergebnis["plan"]["genau_eine_oeffnung_je_kandidat"] is True
    assert ergebnis["plan"]["holdout_geoeffnet"] is False

    [a, b, c] = ergebnis["kandidaten"]
    assert [a["symbol"], b["symbol"], c["symbol"]] == ["AAA", "BBB", "CCC"]
    assert a["familie"] == "OF-1"
    assert a["variante"] == "OF-1-L20"
    assert a["parameter"] == {"L": 20}
    assert a["parameter_hash"] == fall["kandidaten"][0]["parameter_hash"]
    assert a["paper_schluessel"] == "of1_sweep|L=20"
    assert a["registrierung_id"] == 1
    assert a["holdout_budget"] == 1
    assert a["holdout_oeffnungen"] == 0
    assert a["erwartete_oeffnungen"] == 1
    assert a["rest_budget"] == 1
    assert a["a_fenster_datei"] == "Nasdaq/AAA.csv.gz"
    assert a["a_fenster_zeilen"] == 2500
    assert a["a_fenster_von_utc"] == "2024-01-01T00:00:00Z"
    assert a["a_fenster_bis_utc"] == "2026-12-11T21:00:00Z"
    manifest_eintrag = fall["manifest"]["dateien"][0]
    assert a["a_fenster_ziel_sha256"] == manifest_eintrag["ziel_sha256"]
    assert c["parameter"] == {"profil_fenster": 40, "zone_atr": 0.75}

    assert ergebnis["bindung"]["entwicklung"]["sha256"] == hashlib.sha256(
        fall["dev_pfad"].read_bytes()
    ).hexdigest()
    assert ergebnis["bindung"]["a_fenster_manifest"]["sha256"] == fall[
        "manifest_sha"
    ]
    assert ergebnis["bindung"]["datenbank"]["modus"] == "ro"


def test_trockenlauf_laesst_dateien_und_datenbank_unveraendert(
    tmp_path: Path,
) -> None:
    kandidaten = _fall_kandidaten()
    fall = _fall(tmp_path, kandidaten)
    ordner = fall["ordner"]
    vorher = {
        p.name: p.read_bytes() for p in sorted(ordner.iterdir())
        if p.is_file()
    }
    verbindung = sqlite3.connect(fall["db_pfad"])
    try:
        zeilen_vorher = verbindung.execute(
            "SELECT * FROM experimente ORDER BY id"
        ).fetchall()
        zugriffe_vorher = verbindung.execute(
            "SELECT * FROM holdout_zugriffe"
        ).fetchall()
    finally:
        verbindung.close()

    _starte(fall)

    nachher = {
        p.name: p.read_bytes() for p in sorted(ordner.iterdir())
        if p.is_file()
    }
    assert nachher == vorher
    assert not any(p.name.endswith(".tmp") for p in ordner.iterdir())
    verbindung = sqlite3.connect(fall["db_pfad"])
    try:
        assert verbindung.execute(
            "SELECT * FROM experimente ORDER BY id"
        ).fetchall() == zeilen_vorher
        assert verbindung.execute(
            "SELECT * FROM holdout_zugriffe"
        ).fetchall() == zugriffe_vorher
    finally:
        verbindung.close()


def test_fehlende_gewinner_und_inkonsistenter_bericht_werden_abgelehnt(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    fall["dev"]["zusammenfassung"]["wfo_bestanden"] = 2
    _schreibe_dev(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="wfo_bestanden"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["dev"]["zusammenfassung"]["bestandene_kandidaten"] = []
    _schreibe_dev(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="bestandene_kandidaten"):
        _starte(fall)

    abgelehnt = _gewinner("AAA", registrierung_id=1, entwicklung_bestanden=False)
    fall = _fall(tmp_path, [abgelehnt])
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="keine Entwicklungsgewinner"):
        _starte(fall)

    a = _gewinner("AAA", registrierung_id=1)
    b = dict(a)
    b["finaler_parameter"] = {"L": 40}
    b["parameter_hash"] = hashlib.sha256(b"falsch").hexdigest()
    fall = _fall(tmp_path, [a])
    fall["dev"]["kandidaten"] = [a, b]
    _schreibe_dev(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="parameter_hash"):
        _starte(fall)


def test_offene_holdout_flags_im_entwicklungsbericht_werden_abgelehnt(
    tmp_path: Path,
) -> None:
    for pfad, wert, muster in (
        (("paper", "holdout_geoeffnet"), True, "paper.holdout_geoeffnet"),
        (("fenster", "a_fenster", "geoeffnet"), True, "geoeffnet"),
        (("fenster", "a_fenster", "zeilen_geparst"), 1, "zeilen_geparst"),
        (("holdout", "holdout_kerzen_geparst"), 1, "holdout_kerzen_geparst"),
        (("zusammenfassung", "a_fenster_beruehrt"), True, "a_fenster_beruehrt"),
        (("registrierung", "holdout_oeffnungen"), 1, "holdout_oeffnungen"),
    ):
        fall = _fall(tmp_path, _fall_kandidaten())
        ziel: Any = fall["dev"]
        for schluessel in pfad[:-1]:
            ziel = ziel[schluessel]
        ziel[pfad[-1]] = wert
        _schreibe_dev(fall)
        with pytest.raises(st.Stufe2TrockenlaufFehler, match=muster):
            _starte(fall)


def test_a_fenster_manifest_bindung_wird_fail_closed_geprueft(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="gebundene SHA-256"):
        _starte(fall, erwartete_manifest_sha256="0" * 64)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["manifest"]["fenster"]["a_fenster_bis_utc"] = "2026-12-12T00:00:00Z"
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="a_fenster_bis_utc"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["manifest"]["fenster"]["holdout_geoeffnet"] = True
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="holdout_geoeffnet"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["manifest"]["summen"]["a_fenster"] += 1
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="summen.a_fenster"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["manifest"]["of_universum"]["symbole_kanonik_sha256"] = "0" * 64
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="Kanonik-Hash"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    eintrag = fall["manifest"]["dateien"][0]
    eintrag["a_fenster"] = 1999
    eintrag["n"] = 1499
    eintrag["zeilen"] = eintrag["dev_n"] + 1999
    summen = fall["manifest"]["summen"]
    summen["a_fenster"] -= 501
    summen["n"] -= 501
    summen["zeilen"] -= 501
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="A-Fenster-Zeilen"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["dev"]["bindung"]["a_fenster_manifest"]["sha256"] = "0" * 64
    _schreibe_dev(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="passt nicht zum A-Fenster"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["dev"]["bindung"]["universum"]["kanonik_sha256"] = "0" * 64
    _schreibe_dev(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="kanonik_sha256"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["manifest"]["schema"] = "falsch"
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="Schema"):
        _starte(fall)


def test_gewinner_muss_im_a_fenster_universum_und_dateien_stehen(
    tmp_path: Path,
) -> None:
    kandidaten = _fall_kandidaten()
    fall = _fall(tmp_path, kandidaten)
    fall["manifest"]["of_universum"]["symbole_sortiert"] = ["AAA", "BBB"]
    fall["manifest"]["of_universum"]["symbole_anzahl"] = 2
    kanonik = hashlib.sha256(
        json.dumps(["AAA", "BBB"], separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    fall["manifest"]["of_universum"]["symbole_kanonik_sha256"] = kanonik
    fall["dev"]["bindung"]["universum"]["symbole_anzahl"] = 2
    fall["dev"]["bindung"]["universum"]["kanonik_sha256"] = kanonik
    fall["dev"]["fenster"]["a_fenster"]["zeilen_laut_manifest_der_559"] = 5000
    fall["dev"]["bindung"]["daten"]["dev_zeilen_geparst"] = 18000
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="A-Fenster-Universum"):
        _starte(fall)

    fall = _fall(tmp_path, kandidaten)
    fall["manifest"]["dateien"] = [
        d for d in fall["manifest"]["dateien"] if d["symbol"] != "BBB"
    ]
    fall["manifest"]["summen"]["dateien"] -= 1
    fall["manifest"]["summen"]["zeilen"] -= 11510
    fall["manifest"]["summen"]["dev_n"] -= 9010
    fall["manifest"]["summen"]["o_pre"] -= 10
    fall["manifest"]["summen"]["o_post"] -= 9500
    fall["manifest"]["summen"]["n"] -= 2000
    fall["manifest"]["summen"]["o_post_entwicklung"] -= 9000
    fall["manifest"]["summen"]["o_post_im_a_fenster"] -= 500
    fall["manifest"]["summen"]["a_fenster"] -= 2500
    _schreibe_manifest_und_binde(fall)
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="fehlt in dateien"):
        _starte(fall)


def test_registerzeile_fehlt_oder_weicht_ab(tmp_path: Path) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(fall["db_pfad"], "DELETE FROM experimente WHERE id = 2")
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="Registrierung fehlt"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET id = 99 WHERE id = 2",
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="registrierung_id"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET parameter = ? WHERE id = 2",
        (json.dumps({"L": 55}),),
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="Registerparameter"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET paper_schluessel = 'falsch' WHERE id = 2",
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="paper_schluessel"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET zeitrahmen = 'M15' WHERE id = 2",
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="zeitrahmen"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET holdout_budget = 2 WHERE id = 2",
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="holdout_budget"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET gates = ? WHERE id = 2",
        (json.dumps({"schema": "falsch"}),),
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="gates_hash passt nicht"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET gates_hash = ? WHERE id = 2",
        ("0" * 64,),
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="gates_hash passt nicht"):
        _starte(fall)


def test_budget_1_und_bereits_geoeffneter_holdout_werden_abgelehnt(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET holdout_budget = 0 WHERE id = 1",
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="holdout_budget"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    a = fall["kandidaten"][0]
    _db_aendern(
        fall["db_pfad"],
        "INSERT INTO holdout_zugriffe (symbol, strategie, parameter_hash) "
        "VALUES (?, ?, ?)",
        (a["symbol"], a["strategie"], a["parameter_hash"]),
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="OF-Öffnungen"):
        _starte(fall)

    fall = _fall(tmp_path, _fall_kandidaten())
    _db_aendern(
        fall["db_pfad"],
        "INSERT INTO holdout_zugriffe (symbol, strategie, parameter_hash) "
        "VALUES ('XYZ', 'andere_strategie', ?)",
        ("a" * 64,),
    )
    assert _starte(fall)["zusammenfassung"]["holdout_oeffnungen"] == 0


def test_gates_der_registrierung_werden_gegen_erwartung_geprueft(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(
        st.Stufe2TrockenlaufFehler, match="Konfiguration ab",
    ):
        _starte(fall, gates_hash_erwartet="0" * 64)

    fall = _fall(tmp_path, _fall_kandidaten())
    fall["dev"]["registrierung"]["gates_hash"] = "0" * 64
    _schreibe_dev(fall)
    with pytest.raises(
        st.Stufe2TrockenlaufFehler, match="gates_hash der Registerzeile",
    ):
        _starte(fall, gates_hash_erwartet=None)


def test_datenbank_fehler_werden_gemeldet(tmp_path: Path) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="nicht gefunden"):
        _starte(fall, db_pfad=tmp_path / "fehlt.db")

    kaputt = tmp_path / "kaputt.db"
    verbindung = sqlite3.connect(kaputt)
    verbindung.execute("CREATE TABLE leer (id INTEGER)")
    verbindung.commit()
    verbindung.close()
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="keine Tabelle experimente"):
        _starte(fall, db_pfad=kaputt)

    with pytest.raises(st.Stufe2TrockenlaufFehler, match="nicht lesbar"):
        st.trockenlauf(
            tmp_path / "fehlt.json",
            manifest_pfad=fall["manifest_pfad"],
            db_pfad=fall["db_pfad"],
            erwartete_manifest_sha256=fall["manifest_sha"],
        )


def test_cli_json_und_tabelle(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gates = gates_aus_config(load_config("config.toml"))
    fall = _fall(tmp_path, _fall_kandidaten(), gates=gates)
    monkeypatch.setattr(st, "A_FENSTER_MANIFEST_SHA", fall["manifest_sha"])
    monkeypatch.setattr(st, "ENTWICKLUNGSBERICHT_SHA", fall["dev_sha"])
    monkeypatch.setattr(
        st, "ERWARTETE_ENTWICKLUNGSGEWINNER", fall["erwartete_gewinner"],
    )
    monkeypatch.setattr(
        st, "ERWARTETE_GEWINNER_JE_FAMILIE",
        fall["erwartete_gewinner_je_familie"],
    )
    ordner = fall["ordner"]
    vorher = {
        p.name: p.read_bytes() for p in sorted(ordner.iterdir())
        if p.is_file()
    }
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "stufe2-trockenlauf",
        "--entwicklung", str(fall["dev_pfad"]),
        "--manifest", str(fall["manifest_pfad"]),
        "--db", str(fall["db_pfad"]),
        "--json",
    ])
    ausgabe = capsys.readouterr().out
    daten = json.loads(ausgabe)
    assert code == 0
    assert daten["schema"] == "paper-testplan-of-stufe2-trockenlauf.v1"
    assert daten["status"] == "stufe2_trockenlauf_bereit"
    assert daten["zusammenfassung"]["entwicklungsgewinner"] == 3
    assert daten["zusammenfassung"]["budget_je_kandidat"] == 1
    assert daten["pruefungen"]["a_fenster"]["gebunden"] is True
    assert len(daten["kandidaten"]) == 3

    code = main([
        "--config", "config.toml", "stufe2-trockenlauf",
        "--entwicklung", str(fall["dev_pfad"]),
        "--manifest", str(fall["manifest_pfad"]),
        "--db", str(fall["db_pfad"]),
    ])
    text = capsys.readouterr().out
    assert code == 0
    assert "Stufe-2-Trockenlauf" in text
    assert "Holdout nicht geoeffnet" in text
    assert "Datenbank nicht geaendert" in text
    assert "AAA" in text and "CCC" in text
    assert "OF-1-L20" in text
    assert "\ufffd" not in text

    nachher = {
        p.name: p.read_bytes() for p in sorted(ordner.iterdir())
        if p.is_file()
    }
    assert nachher == vorher


def test_entwicklungsbericht_sha_gewinnerzahl_und_anker_sind_pflicht(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="gebundene SHA-256"):
        _starte(fall, erwartete_entwicklung_sha256="0" * 64)

    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(
        st.Stufe2TrockenlaufFehler, match="Entwicklungsgewinner statt",
    ):
        _starte(fall, erwartete_gewinner=4)

    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="je Familie weichen ab"):
        _starte(
            fall, erwartete_gewinner_je_familie={"OF-1": 3, "OF-2": 0},
        )

    fall = _fall(tmp_path, _fall_kandidaten())
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="Manifest-SHA-256"):
        _starte(fall, erwartete_manifest_sha256=None)

    with pytest.raises(st.Stufe2TrockenlaufFehler, match="erwartete Gewinner"):
        _starte(
            fall, erwartete_gewinner=3,
            erwartete_gewinner_je_familie={"OF-1": 2, "OF-2": 2},
        )


def test_alle_of_registrierungen_werden_auf_budget_und_vollstaendigkeit_geprueft(
    tmp_path: Path,
) -> None:
    fall = _fall(tmp_path, _fall_kandidaten())
    gates_text = json.dumps(
        fall["gates"], sort_keys=True, separators=(",", ":"),
    )
    sql = (
        "INSERT INTO experimente (id, symbol, strategie, parameter, "
        "parameter_hash, paper_schluessel, zeitrahmen, gates, gates_hash, "
        "holdout_budget) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    _db_aendern(
        fall["db_pfad"], sql,
        (
            99, "ZZZ", "of1_sweep", json.dumps({"L": 20}),
            parameter_hash({"L": 20}), "of1_sweep|L=20", "H1",
            gates_text, gates_hash(fall["gates"]), 2,
        ),
    )
    with pytest.raises(st.Stufe2TrockenlaufFehler, match="holdout_budget"):
        _starte(fall)

    _db_aendern(
        fall["db_pfad"],
        "UPDATE experimente SET holdout_budget = 1 WHERE id = 99",
    )
    with pytest.raises(
        st.Stufe2TrockenlaufFehler, match="OF-Registrierungen unvollständig",
    ):
        _starte(fall)


def test_cli_meldet_fehler(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "stufe2-trockenlauf",
        "--entwicklung", str(tmp_path / "fehlt.json"),
        "--manifest", str(tmp_path / "manifest.json"),
        "--db", str(tmp_path / "register.db"),
    ])
    assert code == 2
    assert "FEHLER Stufe-2-Trockenlauf" in capsys.readouterr().err
