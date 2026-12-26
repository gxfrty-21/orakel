"""Fokussierte Tests für die read-only Familienbestätigung nach § 7.

Geprüft werden Wilson-Grenze, n/k-Zählung, die 10-Symbol-Regel, Quote,
Familientrennung, fail-closed Eingabeprüfung, Dateischutz und CLI.
Kein Test öffnet einen Holdout oder eine Datenbank.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from orakel import familienbestaetigung as fb
from orakel.holdout import parameter_hash
from tests.of_bericht_helfer import (
    entwicklungsbericht as _entwicklungsbericht,
    gewinner as _gewinner,
)


def _holdout_eintrag(
    gewinner: dict[str, Any],
    *,
    oeffnungen: int = 1,
    bestanden: bool = True,
    kosten: bool = True,
    **extra: Any,
) -> dict[str, Any]:
    eintrag = {
        "symbol": gewinner["symbol"],
        "strategie": gewinner["strategie"],
        "parameter_hash": gewinner["parameter_hash"],
        "holdout_oeffnungen": oeffnungen,
        "holdout_bestanden": bestanden,
        "kosten_bedingung_2x_4x_8x_erfuellt": kosten,
    }
    eintrag.update(extra)
    return eintrag


def _holdout_bericht(eintraege: list[dict[str, Any]]) -> dict[str, Any]:
    return {"schema": fb.SCHEMA_HOLDOUT, "kandidaten": eintraege}


def _mit_bindung(
    entwicklung: Path, bericht: dict[str, Any],
) -> dict[str, Any]:
    gebunden = dict(bericht)
    gebunden["bindung"] = {
        "entwicklung": {
            "sha256": hashlib.sha256(entwicklung.read_bytes()).hexdigest(),
        },
    }
    return gebunden


def _fall(
    n: int,
    k: int,
    familie: str = "OF-1",
    *,
    start: int = 0,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    variante = "OF-1-L20" if familie == "OF-1" else "OF-2-N20"
    kandidaten: list[dict[str, Any]] = []
    eintraege: list[dict[str, Any]] = []
    for i in range(n):
        symbol = f"S{start + i:03d}"
        gewinner = _gewinner(
            symbol, familie, variante, registrierung_id=start + i + 1,
        )
        kandidaten.append(gewinner)
        if i < k:
            eintraege.append(_holdout_eintrag(gewinner))
        else:
            eintraege.append(
                _holdout_eintrag(gewinner, bestanden=False, kosten=False)
            )
    return kandidaten, eintraege


@pytest.mark.parametrize(
    ("k", "n", "erwartet"),
    [
        (0, 1, 0.0),
        (1, 20, 0.008881448800795402),
        (2, 24, 0.02315881529704332),
        (3, 24, 0.04344334080123444),
        (4, 65, 0.024189054966350286),
        (5, 65, 0.03330350149516352),
        (5, 100, 0.02154367915436796),
        (6, 100, 0.027786123963188192),
        (10, 24, 0.24467602609811764),
        (10, 20, 0.2992980081982123),
        (10, 65, 0.08577094066988503),
        (10, 100, 0.0552291370606751),
    ],
)
def test_wilson_untergrenze_entspricht_der_praeregistrierung(
    k: int, n: int, erwartet: float,
) -> None:
    assert fb.wilson_untergrenze(k, n) == pytest.approx(erwartet, abs=1e-12)


def test_wilson_ohne_holdout_zahlen_und_ungueltige_eingaben() -> None:
    assert fb.wilson_untergrenze(0, 0) is None
    with pytest.raises(fb.FamilienbestaetigungFehler):
        fb.wilson_untergrenze(2, 1)
    with pytest.raises(fb.FamilienbestaetigungFehler):
        fb.wilson_untergrenze(-1, 10)
    with pytest.raises(fb.FamilienbestaetigungFehler):
        fb.wilson_untergrenze(True, 10)


def test_ohne_holdout_bleibt_n_null_und_familie_unbestaetigt() -> None:
    a = _gewinner("AAA")
    b = _gewinner("BBB", "OF-2", "OF-2-N20", registrierung_id=2)
    ergebnis = fb.auswerten(_entwicklungsbericht([a, b]))

    assert ergebnis["schema"] == "familienbestaetigung.v1"
    assert ergebnis["read_only"] is True
    assert ergebnis["holdout_durch_auswertung_geoeffnet"] is False
    assert ergebnis["zusammenfassung"]["entwicklungsgewinner"] == 2
    assert ergebnis["zusammenfassung"]["n"] == 0
    assert ergebnis["zusammenfassung"]["k"] == 0
    assert ergebnis["zusammenfassung"]["keine_holdout_zahlen"] == 2
    assert ergebnis["zusammenfassung"]["bestaetigt"] == 0
    for familie in ergebnis["familien"]:
        assert familie["n"] == 0
        assert familie["k"] == 0
        assert familie["symbole_bestanden"] == 0
        assert familie["bestehensquote"] is None
        assert familie["wilson_untergrenze"] is None
        assert familie["bestaetigt"] is False
        assert familie["status"] == "keine_holdout_zahlen"
        assert not any(familie["bedingungen"].values())


def test_n_zaehlt_geoeffnete_entwicklungsgewinner_genau_einmal() -> None:
    a = _gewinner("AAA", registrierung_id=1)
    b = _gewinner("BBB", registrierung_id=2)
    c = _gewinner("CCC", registrierung_id=3)
    d = _gewinner("DDD", registrierung_id=4)
    e = _gewinner("EEE", registrierung_id=5)
    eintraege = [
        _holdout_eintrag(a, bestanden=True, kosten=True),
        _holdout_eintrag(b, bestanden=False, kosten=True),
        _holdout_eintrag(c, bestanden=True, kosten=False),
        _holdout_eintrag(d, oeffnungen=2, bestanden=True, kosten=True),
        _holdout_eintrag(e, oeffnungen=0, bestanden=False, kosten=False),
    ]
    ergebnis = fb.auswerten(
        _entwicklungsbericht([a, b, c, d, e]),
        _holdout_bericht(eintraege),
    )
    familie = ergebnis["familien"][0]

    assert familie["n"] == 3
    assert familie["k"] == 1
    assert familie["symbole_bestanden"] == 1
    assert familie["bestehensquote"] == pytest.approx(1 / 3)
    assert familie["bestaetigt"] is False
    assert familie["status"] == "nicht_bestaetigt"
    assert familie["protokollverletzung"] is True
    assert [x["symbol"] for x in familie["mehrfach_geoeffnete_kandidaten"]] == ["DDD"]
    assert ergebnis["zusammenfassung"]["mehrfach_geoeffnete_kandidaten"] == 1

    details = {x["symbol"]: x for x in familie["kandidaten"]}
    assert details["AAA"]["in_n"] is True and details["AAA"]["in_k"] is True
    assert details["BBB"]["in_n"] is True and details["BBB"]["in_k"] is False
    assert details["CCC"]["in_n"] is True and details["CCC"]["in_k"] is False
    assert details["DDD"]["in_n"] is False and details["DDD"]["in_k"] is False
    assert details["DDD"]["holdout_oeffnungen"] == 2
    assert details["EEE"]["in_n"] is False
    assert details["EEE"]["holdout_oeffnungen"] == 0
    assert details["EEE"]["holdout_bestanden"] is False


def test_unvollstaendiger_holdout_bericht_wird_abgelehnt() -> None:
    a = _gewinner("AAA", registrierung_id=1)
    b = _gewinner("BBB", registrierung_id=2)
    dev = _entwicklungsbericht([a, b])
    with pytest.raises(fb.FamilienbestaetigungFehler, match="unvollständig"):
        fb.auswerten(dev, _holdout_bericht([_holdout_eintrag(a)]))
    with pytest.raises(fb.FamilienbestaetigungFehler, match="BBB OF-1-L20"):
        fb.auswerten(dev, _holdout_bericht([]))


def test_nur_mehrfach_geoeffnete_kandidaten_sind_protokollverletzung() -> None:
    a = _gewinner("AAA")
    ergebnis = fb.auswerten(
        _entwicklungsbericht([a]),
        _holdout_bericht([_holdout_eintrag(a, oeffnungen=2)]),
    )
    familie = ergebnis["familien"][0]

    assert familie["n"] == 0
    assert familie["k"] == 0
    assert familie["bestaetigt"] is False
    assert familie["protokollverletzung"] is True
    assert familie["status"] == "protokollverletzung"
    assert ergebnis["zusammenfassung"]["protokollverletzung"] == 1


def test_doppelter_entwicklungskandidat_ist_fehler() -> None:
    a = _gewinner("AAA")
    b = dict(a)
    b["parameter"] = {"L": 40}
    b["finaler_parameter"] = {"L": 40}
    b["parameter_hash"] = parameter_hash({"L": 40})
    b["registrierung_id"] = 2
    with pytest.raises(fb.FamilienbestaetigungFehler, match="doppelt"):
        fb.auswerten(_entwicklungsbericht([a, b]))


def test_gewinner_ohne_finalen_parameter_zaehlt_nicht() -> None:
    ohne = _gewinner("AAA", finaler_parameter={})
    ergebnis = fb.auswerten(_entwicklungsbericht([ohne]))
    assert ergebnis["zusammenfassung"]["entwicklungsgewinner"] == 0
    with pytest.raises(fb.FamilienbestaetigungFehler, match="kein Entwicklungsgewinner"):
        fb.auswerten(
            _entwicklungsbericht([ohne]),
            _holdout_bericht([_holdout_eintrag(ohne)]),
        )


def test_holdout_kandidat_ausserhalb_der_entwicklungsgewinner_ist_fehler() -> None:
    sieger = _gewinner("AAA")
    verlierer = _gewinner(
        "BBB", registrierung_id=2, entwicklung_bestanden=False,
    )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="kein Entwicklungsgewinner"):
        fb.auswerten(
            _entwicklungsbericht([sieger, verlierer]),
            _holdout_bericht([_holdout_eintrag(verlierer)]),
        )


def test_zehn_symbolregel_zaehlt_verschiedene_symbole() -> None:
    kandidaten = [
        _gewinner(f"S{i:02d}", registrierung_id=i + 1) for i in range(8)
    ]
    kandidaten.append(_gewinner("AAA", "OF-1", "OF-1-L20", registrierung_id=9))
    kandidaten.append(_gewinner("AAA", "OF-1", "OF-1-L40", registrierung_id=10))
    eintraege = [_holdout_eintrag(k) for k in kandidaten]
    ergebnis = fb.auswerten(_entwicklungsbericht(kandidaten), _holdout_bericht(eintraege))
    familie = ergebnis["familien"][0]

    assert familie["n"] == 10
    assert familie["k"] == 10
    assert familie["symbole_bestanden"] == 9
    assert familie["bestehensquote"] == pytest.approx(1.0)
    assert familie["bedingungen"]["bestehensquote_mindestens_5_prozent"] is True
    assert familie["bedingungen"]["wilson_mindestens_2_5_prozent"] is True
    assert familie["bedingungen"]["mindestens_10_symbole"] is False
    assert familie["bestaetigt"] is False
    assert familie["status"] == "nicht_bestaetigt"


def test_zehn_verschiedene_symbole_bestaetigen_familie() -> None:
    kandidaten, eintraege = _fall(10, 10)
    ergebnis = fb.auswerten(_entwicklungsbericht(kandidaten), _holdout_bericht(eintraege))
    familie = ergebnis["familien"][0]

    assert familie["n"] == 10
    assert familie["k"] == 10
    assert familie["symbole_bestanden"] == 10
    assert familie["bedingungen"] == {
        "mindestens_10_symbole": True,
        "bestehensquote_mindestens_5_prozent": True,
        "wilson_mindestens_2_5_prozent": True,
    }
    assert familie["bestaetigt"] is True
    assert familie["status"] == "bestaetigt"


@pytest.mark.parametrize(
    ("n", "k", "quote_ok", "wilson_ok", "symbole_ok", "bestaetigt"),
    [
        (20, 1, True, False, False, False),
        (21, 1, False, False, False, False),
        (24, 2, True, False, False, False),
        (24, 3, True, True, False, False),
        (65, 4, True, False, False, False),
        (65, 5, True, True, False, False),
        (24, 10, True, True, True, True),
        (20, 10, True, True, True, True),
        (100, 10, True, True, True, True),
        (65, 10, True, True, True, True),
    ],
)
def test_quote_wilson_und_symbolregel_grenzen(
    n: int, k: int, quote_ok: bool, wilson_ok: bool,
    symbole_ok: bool, bestaetigt: bool,
) -> None:
    kandidaten, eintraege = _fall(n, k)
    ergebnis = fb.auswerten(_entwicklungsbericht(kandidaten), _holdout_bericht(eintraege))
    familie = ergebnis["familien"][0]

    assert familie["n"] == n
    assert familie["k"] == k
    assert familie["symbole_bestanden"] == k
    assert familie["bedingungen"]["mindestens_10_symbole"] is symbole_ok
    assert familie["bedingungen"]["bestehensquote_mindestens_5_prozent"] is quote_ok
    assert familie["bedingungen"]["wilson_mindestens_2_5_prozent"] is wilson_ok
    assert familie["bestaetigt"] is bestaetigt
    assert familie["status"] == ("bestaetigt" if bestaetigt else "nicht_bestaetigt")


def test_familien_werden_getrennt_gewertet() -> None:
    of1, eintraege1 = _fall(20, 10, "OF-1", start=0)
    of2, eintraege2 = _fall(20, 2, "OF-2", start=100)
    ergebnis = fb.auswerten(
        _entwicklungsbericht(of1 + of2),
        _holdout_bericht(eintraege1 + eintraege2),
    )
    familien = {f["familie"]: f for f in ergebnis["familien"]}

    assert familien["OF-1"]["bestaetigt"] is True
    assert familien["OF-2"]["n"] == 20
    assert familien["OF-2"]["k"] == 2
    assert familien["OF-2"]["bestaetigt"] is False
    assert ergebnis["zusammenfassung"]["bestaetigt"] == 1
    assert ergebnis["zusammenfassung"]["n"] == 40
    assert ergebnis["zusammenfassung"]["k"] == 12


def test_falscher_parameter_hash_wird_abgelehnt() -> None:
    a = _gewinner("AAA")
    a["parameter_hash"] = "0" * 64
    with pytest.raises(fb.FamilienbestaetigungFehler, match="parameter_hash"):
        fb.auswerten(_entwicklungsbericht([a]))


def test_ungueltige_holdout_eintraege_werden_abgelehnt() -> None:
    a = _gewinner("AAA")
    bericht = _entwicklungsbericht([a])

    with pytest.raises(fb.FamilienbestaetigungFehler, match="doppelt"):
        fb.auswerten(
            bericht,
            _holdout_bericht([_holdout_eintrag(a), _holdout_eintrag(a)]),
        )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="ohne Holdout-Öffnung"):
        fb.auswerten(
            bericht,
            _holdout_bericht([_holdout_eintrag(a, oeffnungen=0)]),
        )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="weniger als 10"):
        fb.auswerten(
            bericht,
            _holdout_bericht([_holdout_eintrag(a, holdout_trades=0)]),
        )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="true oder false"):
        fb.auswerten(
            bericht,
            _holdout_bericht([_holdout_eintrag(a, bestanden="ja")]),
        )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="weniger als 10"):
        fb.auswerten(
            bericht,
            _holdout_bericht([_holdout_eintrag(a, holdout_trades=5)]),
        )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="Schema"):
        fb.auswerten(bericht, {"schema": "falsch", "kandidaten": []})
    with pytest.raises(fb.FamilienbestaetigungFehler, match="Objekt sein"):
        fb.auswerten(bericht, [])
    with pytest.raises(fb.FamilienbestaetigungFehler, match="Schema"):
        fb.auswerten({"schema": "falsch", "kandidaten": []})


def test_bericht_liest_nur_und_schreibt_nichts(tmp_path: Path) -> None:
    kandidaten, eintraege = _fall(10, 10)
    entwicklung = tmp_path / "entwicklung.json"
    holdout = tmp_path / "holdout.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    holdout.write_text(
        json.dumps(_mit_bindung(entwicklung, _holdout_bericht(eintraege))),
        encoding="utf-8",
    )
    vorher = {
        p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())
    }

    ergebnis = fb.bericht(entwicklung, holdout)

    assert ergebnis["zusammenfassung"]["n"] == 10
    assert ergebnis["zusammenfassung"]["bestaetigt"] == 1
    assert {
        p.name: p.read_bytes() for p in sorted(tmp_path.iterdir())
    } == vorher


def test_bericht_prueft_sha256_bindung(tmp_path: Path) -> None:
    kandidaten, eintraege = _fall(1, 1)
    entwicklung = tmp_path / "entwicklung.json"
    holdout = tmp_path / "holdout.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    holdout.write_text(
        json.dumps(_mit_bindung(entwicklung, _holdout_bericht(eintraege))),
        encoding="utf-8",
    )
    assert fb.bericht(entwicklung, holdout)["zusammenfassung"]["n"] == 1

    falsch = _holdout_bericht(eintraege)
    falsch["bindung"] = {"entwicklung": {"sha256": "0" * 64}}
    holdout.write_text(json.dumps(falsch), encoding="utf-8")
    with pytest.raises(fb.FamilienbestaetigungFehler, match="passt nicht"):
        fb.bericht(entwicklung, holdout)

    holdout.write_text(
        json.dumps(_holdout_bericht(eintraege)), encoding="utf-8",
    )
    with pytest.raises(fb.FamilienbestaetigungFehler, match="bindung"):
        fb.bericht(entwicklung, holdout)

    ohne_sha = _holdout_bericht(eintraege)
    ohne_sha["bindung"] = {"entwicklung": {}}
    holdout.write_text(json.dumps(ohne_sha), encoding="utf-8")
    with pytest.raises(fb.FamilienbestaetigungFehler, match="sha256"):
        fb.bericht(entwicklung, holdout)

    gebunden = _mit_bindung(entwicklung, _holdout_bericht(eintraege))
    with pytest.raises(fb.FamilienbestaetigungFehler, match="Entwicklung-SHA-256"):
        fb.auswerten(_entwicklungsbericht(kandidaten), gebunden)
    assert fb.auswerten(
        _entwicklungsbericht(kandidaten), gebunden,
        entwicklung_sha256=gebunden["bindung"]["entwicklung"]["sha256"],
    )["zusammenfassung"]["n"] == 1


def test_cli_lehnt_falsche_entwicklungsbindung_ab(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    kandidaten, eintraege = _fall(1, 1)
    entwicklung = tmp_path / "entwicklung.json"
    holdout = tmp_path / "holdout.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    falsch = _holdout_bericht(eintraege)
    falsch["bindung"] = {"entwicklung": {"sha256": "0" * 64}}
    holdout.write_text(json.dumps(falsch), encoding="utf-8")
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "familie-bestaetigung",
        "--entwicklung", str(entwicklung), "--holdout", str(holdout),
    ])
    assert code == 2
    assert "passt nicht" in capsys.readouterr().err


def test_cli_json_und_tabelle(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    kandidaten, eintraege = _fall(10, 10)
    entwicklung = tmp_path / "entwicklung.json"
    holdout = tmp_path / "holdout.json"
    entwicklung.write_text(
        json.dumps(_entwicklungsbericht(kandidaten)), encoding="utf-8",
    )
    holdout.write_text(
        json.dumps(_mit_bindung(entwicklung, _holdout_bericht(eintraege))),
        encoding="utf-8",
    )
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "familie-bestaetigung",
        "--entwicklung", str(entwicklung), "--holdout", str(holdout), "--json",
    ])
    daten = json.loads(capsys.readouterr().out)
    assert code == 0
    assert daten["schema"] == "familienbestaetigung.v1"
    assert daten["zusammenfassung"]["bestaetigt"] == 1
    assert daten["zusammenfassung"]["n"] == 10

    code = main([
        "--config", "config.toml", "familie-bestaetigung",
        "--entwicklung", str(entwicklung),
    ])
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "Familienbestaetigung" in ausgabe
    assert "oeffnet kein Holdout" in ausgabe
    assert "keine Holdout-Zahlen" in ausgabe
    assert "\ufffd" not in ausgabe


def test_cli_meldet_fehler(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from orakel.__main__ import main

    code = main([
        "--config", "config.toml", "familie-bestaetigung",
        "--entwicklung", str(tmp_path / "fehlt.json"),
    ])
    assert code == 2
    assert "nicht lesbar" in capsys.readouterr().err
