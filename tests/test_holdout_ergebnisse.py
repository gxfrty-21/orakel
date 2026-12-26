"""Fokussierte Tests für den Erzeuger des Holdout-Ergebnisberichts.

Geprüft werden Ableitung der Richter- und Kosten-Flags, fail-closed Rohdaten,
Bindung an Entwicklungsgewinner, Dateischutz, CLI und die Übergabe an die
Familienbestätigung. Kein Test öffnet einen Holdout oder eine Datenbank.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from orakel import familienbestaetigung as fb
from orakel import holdout_ergebnisse as he
from orakel.holdout import parameter_hash
from tests.of_bericht_helfer import (
    entwicklungsbericht as _entwicklungsbericht,
    gewinner as _gewinner,
)


def _kosten_stress(
    *,
    faktor_2: tuple[float, float] = (500.0, 100.0),
    faktor_4: tuple[float, float] = (450.0, 200.0),
    faktor_8: tuple[float, float] = (420.0, 400.0),
) -> list[dict[str, Any]]:
    return [
        {
            "faktor": 1.0,
            "holdout": {"trades": 12, "netto": 600.0, "gebuehren": 50.0},
        },
        {
            "faktor": 2.0,
            "holdout": {
                "trades": 12, "netto": faktor_2[0], "gebuehren": faktor_2[1],
            },
        },
        {
            "faktor": 4.0,
            "holdout": {
                "trades": 12, "netto": faktor_4[0], "gebuehren": faktor_4[1],
            },
        },
        {
            "faktor": 8.0,
            "holdout": {
                "trades": 12, "netto": faktor_8[0], "gebuehren": faktor_8[1],
            },
        },
    ]


def _roh_eintrag(
    gewinner: dict[str, Any],
    *,
    oeffnungen: int = 1,
    bestanden: bool = True,
    gruende: list[str] | None = None,
    trades: int = 12,
    kosten_stress: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    eintrag: dict[str, Any] = {
        "symbol": gewinner["symbol"],
        "strategie": gewinner["strategie"],
        "parameter_hash": gewinner["parameter_hash"],
        "registrierung_id": gewinner["registrierung_id"],
        "holdout_oeffnungen": oeffnungen,
    }
    if oeffnungen == 1:
        if gruende is None:
            gruende = [] if bestanden else ["Richter-Gate fehlgeschlagen"]
        eintrag["holdout"] = {
            "bestanden": bestanden,
            "gruende": gruende,
            "kennzahlen": {"trades": trades, "netto": 100.0},
        }
        eintrag["kosten_stress"] = (
            _kosten_stress() if kosten_stress is None else kosten_stress
        )
    return eintrag


def _roh_bericht(eintraege: list[dict[str, Any]]) -> dict[str, Any]:
    return {"schema": he.SCHEMA_ROH, "kandidaten": eintraege}


def _fall(
    n: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    kandidaten = [
        _gewinner(f"S{i:02d}", registrierung_id=i + 1) for i in range(n)
    ]
    return kandidaten, [_roh_eintrag(k) for k in kandidaten]


def test_gebuehren_gedeckt_grenzen() -> None:
    assert he.gebuehren_gedeckt(100.0, 99.99) is True
    assert he.gebuehren_gedeckt(100.0, 100.0) is True
    assert he.gebuehren_gedeckt(100.0, 100.01) is False
    # Gebührendeckung wie im Richter/Entwicklungstest, keine Positivitätsbedingung.
    assert he.gebuehren_gedeckt(-200.0, 100.0) is True
    assert he.gebuehren_gedeckt(-200.0, 200.01) is False


def test_erzeugt_schema_und_leitet_flags_ab() -> None:
    a = _gewinner("AAA", registrierung_id=1)
    b = _gewinner("BBB", registrierung_id=2)
    c = _gewinner("CCC", "OF-2", "OF-2-N20", registrierung_id=3)
    d = _gewinner("DDD", "OF-2", "OF-2-N20", registrierung_id=4)
    roh = _roh_bericht([
        _roh_eintrag(a, oeffnungen=1, bestanden=True, trades=12),
        _roh_eintrag(
            b, oeffnungen=1, bestanden=False, trades=5,
            gruende=["Mindestens 10 Holdout-Trades — 5 Trades"],
        ),
        _roh_eintrag(c, oeffnungen=0),
        _roh_eintrag(d, oeffnungen=2),
    ])
    bericht = he.erzeuge_bericht(
        _entwicklungsbericht([d, b, a, c]), roh,
        stand="2026-12-24T00:00:00Z",
    )

    assert bericht["schema"] == "paper-testplan-of-holdout-ergebnisse.v1"
    assert bericht["stand"] == "2026-12-24T00:00:00Z"
    assert bericht["status"] == "holdout_ergebnisse_of_erzeugt"
    assert bericht["paper"]["order_freigabe"] is False
    assert bericht["erzeuger"]["holdout_durch_erzeuger_geoeffnet"] is False
    assert bericht["erzeuger"]["nur_json"] is True
    assert "bindung" not in bericht
    z = bericht["zusammenfassung"]
    assert z["entwicklungsgewinner"] == 4
    assert z["kandidaten"] == 4
    assert z["holdout_oeffnungen"] == 4
    assert z["genau_eine_oeffnung"] == 2
    assert z["keine_oeffnung"] == 1
    assert z["mehrfach_geoeffnet"] == 1
    assert z["richter_gates_bestanden"] == 1
    assert z["kosten_bedingung_2x_4x_8x_erfuellt"] == 2
    assert z["beide_bedingungen_erfuellt"] == 1

    details = {k["symbol"]: k for k in bericht["kandidaten"]}
    assert list(details) == ["AAA", "BBB", "CCC", "DDD"]
    assert details["AAA"]["holdout_bestanden"] is True
    assert details["AAA"]["kosten_bedingung_2x_4x_8x_erfuellt"] is True
    assert details["AAA"]["holdout_trades"] == 12
    assert details["AAA"]["registrierung_id"] == 1
    assert details["AAA"]["parameter_hash"] == a["parameter_hash"]
    assert [s["faktor"] for s in details["AAA"]["kosten_stress"]] == [2.0, 4.0, 8.0]
    assert all(s["gebuehren_gedeckt"] for s in details["AAA"]["kosten_stress"])
    assert details["BBB"]["holdout_bestanden"] is False
    assert details["BBB"]["kosten_bedingung_2x_4x_8x_erfuellt"] is True
    assert details["BBB"]["holdout_trades"] == 5
    assert details["CCC"]["holdout_oeffnungen"] == 0
    assert details["CCC"]["holdout_bestanden"] is False
    assert details["CCC"]["kosten_bedingung_2x_4x_8x_erfuellt"] is False
    assert details["CCC"]["holdout_trades"] == 0
    assert details["CCC"]["kosten_stress"] == []
    assert details["DDD"]["holdout_oeffnungen"] == 2
    assert details["DDD"]["holdout_bestanden"] is False
    assert details["DDD"]["kosten_bedingung_2x_4x_8x_erfuellt"] is False
    assert details["DDD"]["kosten_stress"] == []

    auswertung = fb.auswerten(_entwicklungsbericht([a, b, c, d]), bericht)
    familien = {f["familie"]: f for f in auswertung["familien"]}
    assert familien["OF-1"]["n"] == 2
    assert familien["OF-1"]["k"] == 1
    assert familien["OF-1"]["status"] == "nicht_bestaetigt"
    assert familien["OF-2"]["n"] == 0
    assert familien["OF-2"]["k"] == 0
    assert familien["OF-2"]["status"] == "protokollverletzung"


def test_unvollstaendige_rohdaten_werden_abgelehnt() -> None:
    a = _gewinner("AAA", registrierung_id=1)
    b = _gewinner("BBB", registrierung_id=2)
    dev = _entwicklungsbericht([a, b])
    with pytest.raises(he.HoldoutErgebnisFehler, match="unvollständig"):
        he.erzeuge_bericht(dev, _roh_bericht([_roh_eintrag(a)]))
    with pytest.raises(he.HoldoutErgebnisFehler, match="AAA OF-1-L20"):
        he.erzeuge_bericht(dev, _roh_bericht([]))


def test_bindung_wird_beim_erzeugen_geprueft() -> None:
    a = _gewinner("AAA")
    dev = _entwicklungsbericht([a])
    roh = _roh_bericht([_roh_eintrag(a)])

    with pytest.raises(he.HoldoutErgebnisFehler, match="bindung"):
        he.erzeuge_bericht(dev, roh, bindung={})
    with pytest.raises(he.HoldoutErgebnisFehler, match="SHA-256-Hexwert"):
        he.erzeuge_bericht(
            dev, roh,
            bindung={"entwicklung": {"sha256": "kein-sha"}},
        )

    gueltig = {"entwicklung": {"sha256": "a" * 64}}
    bericht = he.erzeuge_bericht(dev, roh, bindung=gueltig)
    assert bericht["bindung"] == gueltig


def test_kostenbedingung_verlangt_alle_drei_faktoren() -> None:
    gewinner = _gewinner("AAA")
    dev = _entwicklungsbericht([gewinner])
    for faktor in (2, 4, 8):
        if faktor == 2:
            stress = _kosten_stress(faktor_2=(10.0, 100.0))
        elif faktor == 4:
            stress = _kosten_stress(faktor_4=(10.0, 100.0))
        else:
            stress = _kosten_stress(faktor_8=(10.0, 100.0))
        bericht = he.erzeuge_bericht(
            dev,
            _roh_bericht([_roh_eintrag(gewinner, kosten_stress=stress)]),
        )
        kandidat = bericht["kandidaten"][0]
        assert kandidat["kosten_bedingung_2x_4x_8x_erfuellt"] is False
        je_faktor = {int(s["faktor"]): s for s in kandidat["kosten_stress"]}
        assert je_faktor[faktor]["gebuehren_gedeckt"] is False
        assert all(
            je_faktor[f]["gebuehren_gedeckt"] is True
            for f in (2, 4, 8) if f != faktor
        )

    bericht = he.erzeuge_bericht(
        dev, _roh_bericht([_roh_eintrag(gewinner)]),
    )
    assert bericht["kandidaten"][0]["kosten_bedingung_2x_4x_8x_erfuellt"] is True


def test_ergebnis_nur_bei_genau_einer_oeffnung() -> None:
    gewinner = _gewinner("AAA")
    dev = _entwicklungsbericht([gewinner])

    for oeffnungen in (0, 2):
        eintrag = _roh_eintrag(gewinner, oeffnungen=oeffnungen)
        eintrag["holdout"] = {
            "bestanden": True, "gruende": [],
            "kennzahlen": {"trades": 12},
        }
        with pytest.raises(he.HoldoutErgebnisFehler, match="Ergebnis bei"):
            he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

        eintrag = _roh_eintrag(gewinner, oeffnungen=oeffnungen)
        eintrag["kosten_stress"] = _kosten_stress()
        with pytest.raises(he.HoldoutErgebnisFehler, match="Kostenstress bei"):
            he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    bericht = he.erzeuge_bericht(
        dev, _roh_bericht([_roh_eintrag(gewinner, oeffnungen=3)]),
    )
    kandidat = bericht["kandidaten"][0]
    assert kandidat["holdout_oeffnungen"] == 3
    assert kandidat["holdout_bestanden"] is False
    assert kandidat["kosten_bedingung_2x_4x_8x_erfuellt"] is False


def test_rohdaten_und_entwicklung_werden_fail_closed_geprueft() -> None:
    a = _gewinner("AAA")
    dev = _entwicklungsbericht([a])

    with pytest.raises(he.HoldoutErgebnisFehler, match="Schema"):
        he.erzeuge_bericht({"schema": "falsch", "kandidaten": []}, _roh_bericht([]))
    with pytest.raises(he.HoldoutErgebnisFehler, match="Schema"):
        he.erzeuge_bericht(dev, {"schema": "falsch", "kandidaten": []})
    with pytest.raises(he.HoldoutErgebnisFehler, match="Objekt sein"):
        he.erzeuge_bericht(dev, [])

    fremd = _gewinner("ZZZ")
    with pytest.raises(he.HoldoutErgebnisFehler, match="kein Entwicklungsgewinner"):
        he.erzeuge_bericht(dev, _roh_bericht([_roh_eintrag(fremd)]))
    with pytest.raises(he.HoldoutErgebnisFehler, match="doppelt"):
        he.erzeuge_bericht(
            dev,
            _roh_bericht([_roh_eintrag(a), _roh_eintrag(a)]),
        )

    falscher_hash = dict(a)
    falscher_hash["parameter_hash"] = "0" * 64
    with pytest.raises(he.HoldoutErgebnisFehler, match="parameter_hash"):
        he.erzeuge_bericht(_entwicklungsbericht([falscher_hash]), _roh_bericht([]))

    kaputt = _gewinner("AAA")
    kaputt["finaler_parameter"] = {"L": object()}
    with pytest.raises(he.HoldoutErgebnisFehler, match="serialisierbar"):
        he.erzeuge_bericht(_entwicklungsbericht([kaputt]), _roh_bericht([]))

    eintrag = _roh_eintrag(a)
    eintrag["registrierung_id"] = 999
    with pytest.raises(he.HoldoutErgebnisFehler, match="registrierung_id"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    eintrag = _roh_eintrag(a)
    del eintrag["registrierung_id"]
    with pytest.raises(he.HoldoutErgebnisFehler, match="registrierung_id"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    doppelt = dict(a)
    doppelt["finaler_parameter"] = {"L": 40}
    doppelt["parameter"] = {"L": 40}
    doppelt["parameter_hash"] = parameter_hash({"L": 40})
    doppelt["registrierung_id"] = 2
    with pytest.raises(he.HoldoutErgebnisFehler, match="doppelt"):
        he.erzeuge_bericht(_entwicklungsbericht([a, doppelt]), _roh_bericht([]))


def test_holdout_block_und_trades_werden_geprueft() -> None:
    a = _gewinner("AAA")
    dev = _entwicklungsbericht([a])

    eintrag = _roh_eintrag(a, bestanden=True, trades=9)
    with pytest.raises(he.HoldoutErgebnisFehler, match="weniger als 10"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    eintrag = _roh_eintrag(a, bestanden=False, gruende=[])
    with pytest.raises(he.HoldoutErgebnisFehler, match="ohne gruende"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    eintrag = _roh_eintrag(a, bestanden=True, gruende=["Grund"])
    with pytest.raises(he.HoldoutErgebnisFehler, match="trotz gruende"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    eintrag = _roh_eintrag(a)
    eintrag["holdout"]["bestanden"] = "ja"
    with pytest.raises(he.HoldoutErgebnisFehler, match="true oder false"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    eintrag = _roh_eintrag(a)
    eintrag["holdout"]["kennzahlen"]["trades"] = -1
    with pytest.raises(he.HoldoutErgebnisFehler, match="ganze Zahl"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))

    eintrag = _roh_eintrag(a)
    del eintrag["holdout"]
    with pytest.raises(he.HoldoutErgebnisFehler, match="holdout fehlt"):
        he.erzeuge_bericht(dev, _roh_bericht([eintrag]))


def test_kostenstress_ungueltige_angaben_werden_abgelehnt() -> None:
    a = _gewinner("AAA")
    dev = _entwicklungsbericht([a])

    with pytest.raises(he.HoldoutErgebnisFehler, match="kosten_stress fehlt"):
        he.erzeuge_bericht(
            dev, _roh_bericht([_roh_eintrag(a, kosten_stress=[])]),
        )
    with pytest.raises(he.HoldoutErgebnisFehler, match="fehlt fuer Faktor 8x"):
        he.erzeuge_bericht(
            dev,
            _roh_bericht([_roh_eintrag(a, kosten_stress=_kosten_stress()[:3])]),
        )

    doppelt = _kosten_stress() + [_kosten_stress()[1]]
    with pytest.raises(he.HoldoutErgebnisFehler, match="doppelt"):
        he.erzeuge_bericht(
            dev, _roh_bericht([_roh_eintrag(a, kosten_stress=doppelt)]),
        )

    stress = _kosten_stress()
    stress[1]["faktor"] = 3.0
    with pytest.raises(he.HoldoutErgebnisFehler, match="nicht erlaubt"):
        he.erzeuge_bericht(
            dev, _roh_bericht([_roh_eintrag(a, kosten_stress=stress)]),
        )

    stress = _kosten_stress()
    stress[1]["holdout"]["gebuehren"] = -1.0
    with pytest.raises(he.HoldoutErgebnisFehler, match=">= 0.0"):
        he.erzeuge_bericht(
            dev, _roh_bericht([_roh_eintrag(a, kosten_stress=stress)]),
        )

    stress = _kosten_stress()
    stress[1]["holdout"]["netto"] = float("nan")
    with pytest.raises(he.HoldoutErgebnisFehler, match="endlich"):
        he.erzeuge_bericht(
            dev, _roh_bericht([_roh_eintrag(a, kosten_stress=stress)]),
        )

    stress = _kosten_stress()
    stress[1]["holdout"] = []
    with pytest.raises(he.HoldoutErgebnisFehler, match="holdout fehlt"):
        he.erzeuge_bericht(
            dev, _roh_bericht([_roh_eintrag(a, kosten_stress=stress)]),
        )


def test_zehn_bestaetigte_symbole_ergeben_bestaetigte_familie() -> None:
    kandidaten, eintraege = _fall(10)
    dev = _entwicklungsbericht(kandidaten)
    bericht = he.erzeuge_bericht(dev, _roh_bericht(eintraege))
    auswertung = fb.auswerten(dev, bericht)
    familie = auswertung["familien"][0]

    assert familie["n"] == 10
    assert familie["k"] == 10
    assert familie["symbole_bestanden"] == 10
    assert familie["bestaetigt"] is True
    assert familie["status"] == "bestaetigt"


def test_dateien_bindung_schreiben_und_keine_aenderung_der_eingaben(
    tmp_path: Path,
) -> None:
    kandidaten, eintraege = _fall(2)
    entwicklung = tmp_path / "entwicklung.json"
    roh = tmp_path / "roh.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    roh.write_text(json.dumps(_roh_bericht(eintraege)), encoding="utf-8")
    vorher = {p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())}

    bericht = he.bericht_aus_dateien(
        entwicklung, roh, stand="2026-12-24T00:00:00Z",
    )

    assert {
        p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())
    } == vorher
    assert bericht["bindung"]["entwicklung"]["sha256"] == hashlib.sha256(
        entwicklung.read_bytes()
    ).hexdigest()
    assert bericht["bindung"]["rohdaten"]["sha256"] == hashlib.sha256(
        roh.read_bytes()
    ).hexdigest()

    ziel = tmp_path / "ausgabe" / "of-holdout-ergebnisse.json"
    text = he.schreibe_bericht(ziel, bericht)
    assert json.loads(text) == bericht
    assert ziel.read_text(encoding="utf-8") == text
    assert not ziel.with_name(ziel.name + ".tmp").exists()
    assert {
        p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())
        if p.is_file()
    } == vorher


def test_dateien_ergebnis_bindung_wird_von_familienbestaetigung_geprueft(
    tmp_path: Path,
) -> None:
    kandidaten, eintraege = _fall(2)
    entwicklung = tmp_path / "entwicklung.json"
    roh = tmp_path / "roh.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    roh.write_text(json.dumps(_roh_bericht(eintraege)), encoding="utf-8")
    ergebnis = he.bericht_aus_dateien(
        entwicklung, roh, stand="2026-12-24T00:00:00Z",
    )
    ziel = tmp_path / "ergebnis.json"
    he.schreibe_bericht(ziel, ergebnis)

    auswertung = fb.bericht(entwicklung, ziel)
    assert auswertung["zusammenfassung"]["n"] == 2
    assert auswertung["zusammenfassung"]["k"] == 2

    entwicklung.write_text(
        entwicklung.read_text(encoding="utf-8") + "\n", encoding="utf-8",
    )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="passt nicht"):
        fb.bericht(entwicklung, ziel)


def test_datei_fehler_werden_gemeldet(tmp_path: Path) -> None:
    with pytest.raises(he.HoldoutErgebnisFehler, match="nicht lesbar"):
        he.bericht_aus_dateien(tmp_path / "fehlt.json", tmp_path / "fehlt2.json")
    kaputt = tmp_path / "kaputt.json"
    kaputt.write_text("{", encoding="utf-8")
    with pytest.raises(he.HoldoutErgebnisFehler, match="gültiges JSON"):
        he.bericht_aus_dateien(kaputt, kaputt)


def test_cli_json_tabelle_und_fehler(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    kandidaten, eintraege = _fall(2)
    entwicklung = tmp_path / "entwicklung.json"
    roh = tmp_path / "roh.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    roh.write_text(json.dumps(_roh_bericht(eintraege)), encoding="utf-8")
    vorher = {p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())}
    from orakel.__main__ import main

    ziel = tmp_path / "holdout-ergebnisse.json"
    code = main([
        "--config", "config.toml", "holdout-ergebnisse",
        "--entwicklung", str(entwicklung), "--roh", str(roh),
        "--ausgabe", str(ziel), "--json",
    ])
    daten = json.loads(capsys.readouterr().out)
    assert code == 0
    assert daten["schema"] == "paper-testplan-of-holdout-ergebnisse.v1"
    assert daten["zusammenfassung"]["genau_eine_oeffnung"] == 2
    assert json.loads(ziel.read_text(encoding="utf-8")) == daten
    assert not ziel.with_name(ziel.name + ".tmp").exists()
    assert {
        p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())
        if p.is_file() and p != ziel
    } == vorher

    code = main([
        "--config", "config.toml", "holdout-ergebnisse",
        "--entwicklung", str(entwicklung), "--roh", str(roh),
    ])
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Holdout-Ergebnisse" in ausgabe
    assert "Holdout nicht geoeffnet" in ausgabe
    assert "genau eine Oeffnung 2" in ausgabe
    assert "\ufffd" not in ausgabe

    fehlerziel = tmp_path / "fehler.json"
    code = main([
        "--config", "config.toml", "holdout-ergebnisse",
        "--entwicklung", str(entwicklung), "--roh", str(tmp_path / "fehlt.json"),
        "--ausgabe", str(fehlerziel),
    ])
    assert code == 2
    assert "FEHLER Holdout-Ergebnisse" in capsys.readouterr().err
    assert not fehlerziel.exists()
