"""Fokussierte Tests für scripts/of_holdout.py.

Geprüft werden das festgeschriebene Auswahlartefakt (44 Kandidaten, 24:20,
34 Symbole), die Ableitung der Auswahl aus dem gebundenen Entwicklungsbericht,
die Ablehnung manipulierter oder falsch gehashter Auswahl sowie die
Verweigerung einer zweiten Holdout-Öffnung. Die Tests lesen keine
Holdout-Preise und schreiben keine Datenbankzeilen. Ohne lokale
Paper-Testplan-Artefakte werden die betroffenen Tests mit Begruendung
uebersprungen; im CI-Checkout fehlen diese absichtlich nicht versionierten
Dateien.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import of_holdout as oh  # noqa: E402


def _lies(rel: str) -> dict[str, Any]:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def _sha_datei(pfad: Path) -> str:
    import hashlib

    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _verlange_artefakte(*rel_pfade: str) -> None:
    fehlend = [rel for rel in rel_pfade if not (ROOT / rel).is_file()]
    if fehlend:
        pytest.skip("Lokale Paper-Testplan-Artefakte fehlen: " + ", ".join(fehlend))


_OF_SIDECAR_NAMEN = (
    "of-holdout-auswahl.sha256",
    "of-holdout-rohdaten.sha256",
    "of-holdout-ergebnisse.sha256",
    "of-holdout-familienbestaetigung.sha256",
    "of-holdout-oeffnung.sha256",
)
_OF_KONTEXT_ARTEFAKTE = (
    oh.DEV_REL,
    oh.MANIFEST_REL,
    oh.PREREG_OF1_REL,
    oh.PREREG_OF2_REL,
    oh.CONFIG_REL,
    oh.PROFIL_REL,
    "orakel/kern/judge.py",
    "orakel/kern/backtest.py",
    "orakel/kern/strategies.py",
    "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
    "orakel.db",
)


def test_texte_bindungen_akzeptieren_lf_und_crlf(tmp_path: Path) -> None:
    for rel, erwartet in (
        (oh.CONFIG_REL, oh.CONFIG_SHA),
        (
            oh.PROFIL_REL,
            "26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3",
        ),
        ("orakel/kern/judge.py", oh.RICHTER_SHA),
        ("orakel/kern/backtest.py", oh.BACKTEST_SHA),
    ):
        ohne_cr = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
        for variante in (ohne_cr, ohne_cr.replace(b"\n", b"\r\n")):
            probe = tmp_path / ("probe-" + Path(rel).name)
            probe.write_bytes(variante)
            assert oh._pruefe_datei_sha(probe, erwartet, rel)


def test_auswahlartefakt_ist_festgeschrieben_und_hat_44() -> None:
    _verlange_artefakte(oh.AUSWAHL_JSON_REL)
    pfad = ROOT / oh.AUSWAHL_JSON_REL
    sha = _sha_datei(pfad)
    assert sha == oh.AUSWAHL_SHA == (
        "ab820ee30a76beacc8a48176224f9c6dca2b449b43e510709d8c6d5896332cc7"
    )
    auswahl = _lies(oh.AUSWAHL_JSON_REL)
    oh._pruefe_auswahl_artefakt(auswahl, sha, oh.AUSWAHL_SHA)
    assert len(auswahl["kandidaten"]) == 44
    je_familie: dict[str, int] = {}
    for k in auswahl["kandidaten"]:
        je_familie[k["familie"]] = je_familie.get(k["familie"], 0) + 1
        assert k["entwicklung"]["bestanden"] is True
        assert k["entwicklung"]["kostenbedingung_2x_4x_8x_erfuellt"] is True
    assert je_familie == {"OF-1": 24, "OF-2": 20}
    assert len({k["symbol"] for k in auswahl["kandidaten"]}) == 34
    assert auswahl["vorpruefung"]["read_only"] is True
    assert auswahl["vorpruefung"]["holdout_kerzen_geparst"] == 0
    assert auswahl["paper"]["order_freigabe"] is False


def test_auswahlartefakt_lehnt_falsche_sha_und_manipulation_ab() -> None:
    _verlange_artefakte(oh.AUSWAHL_JSON_REL)
    auswahl = _lies(oh.AUSWAHL_JSON_REL)
    sha = _sha_datei(ROOT / oh.AUSWAHL_JSON_REL)

    with pytest.raises(oh.HoldoutFehler, match="SHA-256"):
        oh._pruefe_auswahl_artefakt(auswahl, sha, "0" * 64)

    ohne_sha = copy.deepcopy(auswahl)
    ohne_sha["kandidaten"].append(oh._kandidaten_aus_auswahl(auswahl)[0])
    with pytest.raises(oh.HoldoutFehler, match="nicht genau 44"):
        oh._pruefe_auswahl_artefakt(ohne_sha, sha, oh.AUSWAHL_SHA)

    falsche_familie = copy.deepcopy(auswahl)
    falsche_familie["kandidaten"][0]["familie"] = (
        "OF-2" if falsche_familie["kandidaten"][0]["familie"] == "OF-1" else "OF-1"
    )
    with pytest.raises(oh.HoldoutFehler, match="Familienverhaeltnis"):
        oh._pruefe_auswahl_artefakt(falsche_familie, sha, oh.AUSWAHL_SHA)

    falsche_regel = copy.deepcopy(auswahl)
    falsche_regel["auswahlregel"] = "andere Regel"
    with pytest.raises(oh.HoldoutFehler, match="Auswahlregel"):
        oh._pruefe_auswahl_artefakt(falsche_regel, sha, oh.AUSWAHL_SHA)


def test_auswahl_ist_aus_gebundenem_entwicklungsbericht_ableitbar() -> None:
    _verlange_artefakte(oh.AUSWAHL_JSON_REL, *_OF_KONTEXT_ARTEFAKTE)
    ctx = oh._lade_kontext(ROOT)
    erwartet = oh._erwartete_auswahl(ctx["dev"], ctx)
    auswahl = _lies(oh.AUSWAHL_JSON_REL)
    oh._vergleiche_auswahl_mit_erwartung(auswahl, erwartet)
    keys_auswahl = {
        oh.kandidatenschluessel(k["symbol"], k["strategie"], k["parameter_hash"])
        for k in auswahl["kandidaten"]
    }
    keys_erwartet = {
        oh.kandidatenschluessel(k["symbol"], k["strategie"], k["parameter_hash"])
        for k in erwartet["kandidaten"]
    }
    assert keys_auswahl == keys_erwartet
    assert len(keys_erwartet) == 44
    assert erwartet["zaehlungen"]["auswahl_je_familie"] == {"OF-1": 24, "OF-2": 20}
    assert erwartet["zaehlungen"]["symbole"] == 34
    assert erwartet["ausgeschlossen"]["anzahl"] == 121


def test_historische_of_bindung_trennt_artefakt_vom_live_code() -> None:
    _verlange_artefakte(*_OF_KONTEXT_ARTEFAKTE)
    ctx = oh._lade_kontext(ROOT)
    info = ctx["strategien_code"]
    assert info["historisch"] == oh.STRATEGIEN_SHA
    assert info["aktuell"] == _sha_datei(ROOT / "orakel/kern/strategies.py")
    assert info["abweichung"] is (info["aktuell"] != info["historisch"])
    if info["abweichung"]:
        with pytest.raises(oh.HoldoutFehler, match="historischen OF-Bindung"):
            oh._verlange_historischen_strategien_code(ctx)
    else:
        oh._verlange_historischen_strategien_code(ctx)


def test_zweite_holdout_oeffnung_wird_verweigert() -> None:
    _verlange_artefakte(oh.AUSWAHL_JSON_REL, oh.OEFFNUNG_JSON_REL)
    # Vorhandene Öffnungsartefakte blockieren jeden weiteren Lauf vor jedem
    # Datenzugriff; es entsteht keine neue Protokollzeile und keine Validierung.
    with pytest.raises(oh.HoldoutFehler, match="Oeffnungsartefakt existiert bereits"):
        oh.oeffne_holdout(ROOT)
    # Auch eine falsche Auswahl-SHA wird vor jedem Datenzugriff abgelehnt.
    with pytest.raises(oh.HoldoutFehler, match="SHA-256"):
        oh.oeffne_holdout(ROOT, auswahl_sha="0" * 64)


def test_oeffnungsbericht_ist_vollstaendig_und_konsistent() -> None:
    _verlange_artefakte(
        oh.OEFFNUNG_JSON_REL,
        oh.OEFFNUNG_MD_REL,
        oh.RAW_JSON_REL,
        oh.ERGEBNISSE_JSON_REL,
        oh.FAMILIE_JSON_REL,
        oh.FAMILIE_MD_REL,
        oh.AUSWAHL_JSON_REL,
        oh.AUSWAHL_MD_REL,
        *(f"artifacts/paper-testplan/{name}" for name in _OF_SIDECAR_NAMEN),
    )
    oeffnung = _lies(oh.OEFFNUNG_JSON_REL)
    roh = _lies(oh.RAW_JSON_REL)
    ergebnisse = _lies(oh.ERGEBNISSE_JSON_REL)
    familie = _lies(oh.FAMILIE_JSON_REL)

    assert oeffnung["status"] == "holdout_einmalig_geoeffnet"
    assert oeffnung["oeffnung"]["verbrauchte_oeffnungswellen"] == 1
    assert oeffnung["oeffnung"]["verbrauchte_oeffnungen"] == 1
    assert oeffnung["oeffnung"]["protokollzeilen"] == 44
    assert oeffnung["oeffnung"]["je_kandidat"] == 1
    assert oeffnung["oeffnung"]["rest_budget_je_kandidat"] == 0
    assert oeffnung["oeffnung"]["weitere_oeffnungen_gesperrt"] is True
    assert oeffnung["oeffnung"]["seite_b_geoeffnet"] is False
    assert oeffnung["oeffnung"]["alter_8_symbol_holdout_beruehrt"] is False

    kandidaten = oeffnung["kandidaten"]
    assert len(kandidaten) == 44
    assert len({(k["symbol"], k["strategie"], k["parameter_hash"]) for k in kandidaten}) == 44
    bestanden = [k for k in kandidaten if k["bestanden_gesamt"]]
    assert {(k["symbol"], k["variante"]) for k in bestanden} == {
        ("HUBS", "OF-2-N20"), ("ROP", "OF-1-L40"),
    }
    assert all(k["richter_gate_bestanden"] and k["kosten_2x4x8_erfuellt"] for k in bestanden)
    assert sum(1 for k in kandidaten if k["richter_gate_bestanden"]) == 2
    assert sum(1 for k in kandidaten if k["kosten_2x4x8_erfuellt"]) == 35
    for k in kandidaten:
        assert k["kennzahlen"]["trades"] >= 10
        assert len(k["kosten_stress"]) == 4
        assert k["a_fenster_meta"]["a_fenster"] >= 1

    assert roh["zusammenfassung"] == {
        "entwicklungsgewinner": 165, "holdout_oeffnungen": 44,
        "geoeffnet": 44, "nicht_geoeffnet": 121,
    }
    ez = ergebnisse["zusammenfassung"]
    assert ez["entwicklungsgewinner"] == 165
    assert ez["kandidaten"] == 165
    assert ez["holdout_oeffnungen"] == 44
    assert ez["genau_eine_oeffnung"] == 44
    assert ez["keine_oeffnung"] == 121
    assert ez["mehrfach_geoeffnet"] == 0
    assert ez["richter_gates_bestanden"] == 2
    assert ez["kosten_bedingung_2x_4x_8x_erfuellt"] == 35
    assert ez["beide_bedingungen_erfuellt"] == 2
    assert familie["zusammenfassung"]["n"] == 44
    assert familie["zusammenfassung"]["k"] == 2
    assert familie["zusammenfassung"]["bestaetigt"] == 0
    assert familie["zusammenfassung"]["nicht_bestaetigt"] == 2

    sb = oeffnung["schattenbuch"]
    assert sb["gestartet"] is True
    assert sb["eingefroren"] == 44
    assert sb["je_familie"] == {"OF-1": 24, "OF-2": 20}
    assert sb["bewertet"] == 44
    assert sb["status_counts"] == {"offen": 44}
    assert sb["trades"] == 0

    phasen = oeffnung["verlauf"]["historische_phasen"]
    assert [p["phase"] for p in phasen] == ["erstlauf", "fortsetzung", "berichtslauf"]
    assert phasen[0]["protokollzeilen_geschrieben"] == 3
    assert phasen[0]["verknuepft"] == 2
    assert phasen[0]["unverknuepft"] == ["AMP"]
    assert phasen[1]["neu_geoeffnet"] == 41
    assert phasen[1]["nachvalidiert"] == ["AMP"]
    assert phasen[1]["wiederholte_holdout_oeffnungen"] == 0
    assert phasen[2]["neu_geoeffnet"] == 0
    assert phasen[2]["vorhandene_protokollzeilen"] == 44
    assert roh["verlauf"]["historische_phasen"] == phasen
    assert oeffnung["verlauf"]["gesamt"] == {
        "protokollzeilen": 44, "je_kandidat": 1, "wiederholte_holdout_oeffnungen": 0,
    }

    # Bindungskette Rohdaten -> Ergebnisse -> Oeffnung muss konsistent sein.
    assert ergebnisse["bindung"]["rohdaten"]["sha256"] == _sha_datei(ROOT / oh.RAW_JSON_REL)
    assert oeffnung["bindungen"]["rohdaten"]["sha256"] == _sha_datei(ROOT / oh.RAW_JSON_REL)
    assert oeffnung["bindungen"]["holdout_ergebnisse"]["sha256"] == _sha_datei(
        ROOT / oh.ERGEBNISSE_JSON_REL
    )
    assert oeffnung["bindungen"]["familienbestaetigung"]["sha256"] == _sha_datei(
        ROOT / oh.FAMILIE_JSON_REL
    )

    md_pfad = ROOT / oh.OEFFNUNG_MD_REL
    assert md_pfad.is_file()
    md_text = md_pfad.read_text(encoding="utf-8")
    assert "Vor der Fortsetzung" not in md_text
    assert "Erstlauf: 3 Protokollzeilen (2 verknuepft, 1 unverknuepft: AMP)" in md_text
    assert "Richter-Ablehnungsgruende je Kandidat" in md_text
    assert "| ADBE | OF-2-N40 |" in md_text
    assert "Holdout-Netto positiv" in md_text

    # Sidecars muessen LF-Zeilenenden haben und mit sha256sum -c pruefbar sein.
    basis = ROOT / "artifacts/paper-testplan"
    for name in _OF_SIDECAR_NAMEN:
        roh_bytes = (basis / name).read_bytes()
        assert b"\r" not in roh_bytes
        zeilen = roh_bytes.decode("utf-8").splitlines()
        assert zeilen
        for zeile in zeilen:
            erwartet, datei = zeile.split("  ", 1)
            assert _sha_datei(basis / datei) == erwartet
    for rel in (oh.RAW_JSON_REL, oh.ERGEBNISSE_JSON_REL, oh.FAMILIE_JSON_REL):
        assert (ROOT / rel).is_file()
