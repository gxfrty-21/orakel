from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

PFAD = Path(__file__).resolve().parents[1] / "scripts" / "generiere_messzahlen.py"
_spezifikation = importlib.util.spec_from_file_location("generiere_messzahlen", PFAD)
modul = importlib.util.module_from_spec(_spezifikation)
sys.modules["generiere_messzahlen"] = modul
assert _spezifikation.loader is not None
_spezifikation.loader.exec_module(modul)


def _datei(statements: int, verfehlt: int, prozent: float) -> dict[str, float]:
    return {"num_statements": statements, "missing_lines": verfehlt,
            "percent_covered": prozent}


def _coverage(dateien: dict[str, dict[str, float]]) -> modul.Coverage:
    return modul.Coverage(0, 0.0, 0.0, dateien)


def test_formatiert_zahlen_und_prozente():
    assert modul.zahl(1321) == "1.321"
    assert modul.zahl(999) == "999"
    assert modul.prozent1(81.44) == "81,4"
    assert modul.komma2(81.375) == "81,38"


def test_waehlt_niedrige_coverage_nach_regel():
    cov = _coverage({
        "orakel/kern/paper.py": _datei(100, 10, 90.0),
        "orakel/klein.py": _datei(10, 10, 0.0),
        "orakel/a.py": _datei(100, 100, 0.0),
        "orakel/b.py": _datei(100, 50, 50.0),
        "orakel/c.py": _datei(100, 39, 61.0),
        "orakel/d.py": _datei(100, 20, 80.0),
    })

    auswahl = modul.niedrige_zeilen(cov)

    pfade = [eintrag[0] for eintrag in auswahl]
    assert "orakel/kern/paper.py" not in pfade
    assert "orakel/klein.py" not in pfade
    assert pfade == ["orakel/a.py", "orakel/b.py", "orakel/c.py", "orakel/d.py"]


def test_randkandidaten_der_zehnergrenze_mit_toleranz():
    dateien = {f"orakel/top{i:02d}.py": _datei(100, 20 + i, 70.0)
               for i in range(10)}
    dateien["orakel/rand.py"] = _datei(100, 16, 70.0)
    dateien["orakel/zuweit.py"] = _datei(100, 14, 70.0)
    cov = _coverage(dateien)

    ohne = [eintrag[0] for eintrag in modul.niedrige_zeilen(cov)]
    mit = [eintrag[0] for eintrag in modul.niedrige_zeilen(cov, 5)]

    assert "orakel/rand.py" not in ohne
    assert "orakel/zuweit.py" not in ohne
    assert "orakel/rand.py" in mit
    assert "orakel/zuweit.py" not in mit


def test_liest_und_ersetzt_zeilen():
    text = "| Tests | **1.000 bestanden** |\n| Python-Zeilen | 10 |"
    neu = "| Tests | **1.321 bestanden** |"

    assert modul.pruefe_zeile(text, "| Tests | ", neu)
    ersetzt = modul.ersetze_zeile(text, "| Tests | ", neu)
    assert modul.pruefe_zeile(ersetzt, "| Tests | ", neu) == []


def test_ersetzt_und_prueft_tabelle():
    text = "| Datei | Zeilen |\n|---|---:|\n| `a.py` | 1 |\n\nEnde"
    block = "| Datei | Zeilen |\n|---|---:|\n| `a.py` | 2 |"

    assert modul.pruefe_block(text, "| Datei | Zeilen |", block)
    ersetzt = modul.ersetze_block(text, "| Datei | Zeilen |", block)
    assert modul.pruefe_block(ersetzt, "| Datei | Zeilen |", block) == []
    assert "| `a.py` | 2 |" in ersetzt


def test_coverage_tabelle_mit_toleranz():
    text = ("| Datei | Coverage | Statements | fehlende Zeilen |\n"
            "|---|---:|---:|---:|\n"
            "| `a.py` | 50,0 % | 100 | 50 |\n"
            "| `b.py` | 61,0 % | 100 | 39 |")
    soll = [("a.py", 50.0, 100, 50), ("b.py", 63.0, 100, 39)]
    treffer = modul.ROW4.match("| `a.py` | 50,0 % | 100 | 50 |")

    assert treffer is not None
    assert treffer.groupdict() == {
        "pfad": "a.py", "wert": "50,0", "statements": "100", "fehlt": "50"}
    assert modul.pruefe_coverage_block(text, modul.NIEDRIG_KOPF, soll, 2.0) == []
    assert modul.pruefe_coverage_block(text, modul.NIEDRIG_KOPF, soll, 0.5)


def test_prueft_fehlende_zeilen_mit_toleranz():
    kopf = ("| Datei | Coverage | Statements | fehlende Zeilen |\n"
            "|---|---:|---:|---:|\n")
    soll = [("a.py", 50.0, 100, 50)]

    assert modul.TOLERANZ_FEHLT == 5
    genau = kopf + "| `a.py` | 50,0 % | 100 | 55 |"
    assert modul.pruefe_coverage_block(genau, modul.NIEDRIG_KOPF, soll, 2.0) == []

    zu_viel = kopf + "| `a.py` | 50,0 % | 100 | 56 |"
    fehler = modul.pruefe_coverage_block(zu_viel, modul.NIEDRIG_KOPF, soll, 2.0)
    assert fehler == ["a.py: 56 fehlende Zeilen, gemessen 50"]


def test_meldet_unsortierte_coverage_tabelle():
    text = ("| Datei | Coverage | Statements | fehlende Zeilen |\n"
            "|---|---:|---:|---:|\n"
            "| `a.py` | 70,0 % | 100 | 30 |\n"
            "| `b.py` | 50,0 % | 100 | 50 |")
    soll = [("a.py", 70.0, 100, 30), ("b.py", 50.0, 100, 50)]

    fehler = modul.pruefe_coverage_block(text, modul.NIEDRIG_KOPF, soll, 2.0)

    assert any("sortiert" in meldung for meldung in fehler)


def test_prueft_und_schreibt_auswahlregel():
    assert modul._regel_pruefen(modul.REGEL_NEU) == []
    assert modul._regel_pruefen(modul.REGEL_ALT)
    assert modul._regel_schreiben(modul.REGEL_ALT) == modul.REGEL_NEU
    assert modul._regel_schreiben(modul.REGEL_NEU) == modul.REGEL_NEU


def test_prozent_zeile_mit_windows_toleranz():
    text = "| Coverage gesamt (Windows/lokal) | **80,78 %** |"
    praefix = "| Coverage gesamt (Windows/lokal) | "

    assert modul.pruefe_prozent_zeile(text, praefix, 80.77,
                                      modul.WINDOWS_TOLERANZ) == []
    assert modul.pruefe_prozent_zeile(text, praefix, 80.9,
                                      modul.WINDOWS_TOLERANZ)
    assert modul.pruefe_prozent_zeile("| Tests | **1** |", praefix, 80.9,
                                      modul.WINDOWS_TOLERANZ)


def test_prozent_zeile_meldet_fehlende_zeile():
    praefix = "| Coverage gesamt (Windows/lokal) | "

    assert modul.pruefe_prozent_zeile("| Tests | **1** |", praefix, 80.77,
                                      modul.WINDOWS_TOLERANZ) == [
        f"Zeile fehlt: {praefix.strip()}"]


def test_prozent_zeile_meldet_kaputten_prozentwert():
    praefix = "| Coverage gesamt (Windows/lokal) | "
    kaputt = (
        "| Coverage gesamt (Windows/lokal) | 80,77 % |",
        "| Coverage gesamt (Windows/lokal) | **80,1,2 %** |",
        "| Coverage gesamt (Windows/lokal) | ** %** |",
    )

    for text in kaputt:
        assert modul.pruefe_prozent_zeile(text, praefix, 80.77,
                                          modul.WINDOWS_TOLERANZ) == [
            f"Prozentwert fehlt: {text.strip()}"]


def test_prozent_zeile_prueft_toleranzgrenze():
    praefix = "| Coverage gesamt (Windows/lokal) | "
    genau = "| Coverage gesamt (Windows/lokal) | **80,1 %** |"
    zu_weit = "| Coverage gesamt (Windows/lokal) | **80,11 %** |"

    assert modul.pruefe_prozent_zeile(genau, praefix, 80.0,
                                      modul.WINDOWS_TOLERANZ) == []
    assert modul.pruefe_prozent_zeile(zu_weit, praefix, 80.0,
                                      modul.WINDOWS_TOLERANZ) == [
        "Coverage gesamt (Windows/lokal): 80.11 %, gemessen 80.00 %"]


def test_gemeinsame_windows_toleranz():
    assert modul.WINDOWS_TOLERANZ == 0.1


def test_zaehlt_markdown_dateien():
    dateien = ["README.md", "docs/A.md", "docs/B.markdown", "orakel/kern/paper.py"]

    werte = modul.struktur(dateien)

    assert werte["markdown"] == 2
    assert werte["python_dateien"] == 1


def test_messzahlen_nennen_markdown_zahl():
    werte = {"dateien": 3, "python_dateien": 1, "testdateien": 0,
             "python_zeilen": 10, "js": 0, "mjs": 0, "markdown": 2}

    zeilen = dict(modul._soll_zeilen(None, None, werte))

    assert zeilen["| Markdown-Dateien (Mess-Commit) | "] == (
        "| Markdown-Dateien (Mess-Commit) | 2 |")


def _prosa() -> str:
    satz = modul.SATZ_WINDOWS.replace(modul.WERT_PLATZHALTER, "80,99")
    return ("**Stand:** 13. Dezember 2026, Windows-Messstand lokal; der "
            "Linux-Wert kommt aus einem Linux-Lauf.\n"
            "| Messzeitpunkt | 13.12.2026, Windows lokal; Linux aus einem "
            "Linux-Lauf |\n"
            + satz + "\n")


def test_formatiert_datum():
    tag = date(2026, 3, 1)

    assert modul.datum_lang(tag) == "1. März 2026"
    assert modul.datum_kurz(tag) == "01.03.2026"


def test_prueft_prosa_ohne_coverage():
    assert modul.pruefe_prosa(_prosa(), None) == []

    assert modul.pruefe_prosa(_prosa().replace("Windows-Messstand", "Stand"),
                              None)


def test_prueft_windows_satz():
    cov = modul.Coverage(100, 80.99, 90.0, {})
    treffer = modul.WINDOWS_SATZ_MUSTER.search(_prosa())

    assert treffer is not None
    assert treffer.group("wert") == "80,99"
    assert modul.pruefe_prosa(_prosa(), cov, "win32") == []
    knapp = _prosa().replace("80,99 %", "81,00 %")
    assert modul.pruefe_prosa(knapp, cov, "win32") == []
    falsch = _prosa().replace("80,99 %", "81,10 %")
    fehler = modul.pruefe_prosa(falsch, cov, "win32")
    assert any("80,99" in meldung for meldung in fehler)
    assert modul.pruefe_prosa(falsch, cov, "linux") == []


def test_schreibt_prosa():
    cov = modul.Coverage(100, 80.99, 90.0, {})

    neu = modul.schreibe_prosa(_prosa(), cov, date(2027, 1, 2))

    assert "**Stand:** 2. Januar 2027, Windows-Messstand lokal" in neu
    assert "| Messzeitpunkt | 02.01.2027, Windows lokal" in neu
    with pytest.raises(ValueError):
        modul.schreibe_prosa("kein Dossier", cov, date(2027, 1, 2))


def test_schreibt_windows_satz_nur_auf_windows():
    cov = modul.Coverage(100, 80.95, 90.0, {})

    text = modul.schreibe_prosa(_prosa(), cov, date(2027, 1, 2), "linux")

    assert "Der Windows-Wert (80,99 %) stammt" in text
    assert "80,95 %" not in text


def test_liest_tests_und_dauer_aus_junit(tmp_path):
    bericht = tmp_path / "junit.xml"
    bericht.write_text(
        '<testsuites><testsuite name="pytest" tests="3" failures="1" time="92.5" />'
        '<testsuite name="leer" tests="0" time="1.25" /></testsuites>',
        encoding="utf-8")

    tests, dauer = modul.lese_junit(bericht)

    assert tests == 2
    assert dauer == pytest.approx(93.75)


def test_meldet_fehlende_laufzeit(tmp_path):
    bericht = tmp_path / "junit.xml"
    bericht.write_text('<testsuite name="pytest" tests="1" />', encoding="utf-8")

    with pytest.raises(ValueError, match="keine Laufzeit"):
        modul.lese_junit(bericht)


def test_meldet_laufzeit_null(tmp_path):
    bericht = tmp_path / "junit.xml"
    bericht.write_text('<testsuite name="pytest" tests="1" time="0" />',
                       encoding="utf-8")

    with pytest.raises(ValueError, match="keine Laufzeit"):
        modul.lese_junit(bericht)


def test_akzeptiert_umbruch_im_windows_satz():
    text = _prosa().replace(
        "Lauf mit JUnit- und" + chr(10) + "Coverage-Bericht,",
        "Lauf mit JUnit-" + chr(10) + "und Coverage-Bericht,")

    assert modul.pruefe_prosa(text, None) == []


def test_lehnt_leerzeile_im_windows_satz_ab():
    text = _prosa().replace(
        "Lauf mit JUnit- und" + chr(10) + "Coverage-Bericht,",
        "Lauf mit JUnit- und" + chr(10) * 2 + "Coverage-Bericht,")

    assert modul.pruefe_prosa(text, None) == [
        "Satz zum Windows-Wert fehlt oder weicht ab."]


def test_schreibt_suite_zeile():
    assert modul.suite_zeile(1234, 56.78) == (
        "| Suite | 1.234 Tests, 56,78 s Wanduhrzeit (Lauf mit Coverage) |")


def test_prueft_suite_zeile():
    zeile = modul.suite_zeile(1364, 310.32)
    treffer = modul.SUITE_MUSTER.search(zeile)

    assert treffer is not None
    assert treffer.group("tests") == "1.364"
    assert treffer.group("dauer") == "310,32"
    assert modul.pruefe_suite(zeile, 1364) == []
    assert modul.pruefe_suite(zeile, 1365) == [
        "Suite nennt 1.364 Tests, gemessen 1.365."]
    assert modul.pruefe_suite("| Suite |", 1364) == [modul.SUITE_FEHLER]

def test_lehnt_gebrochene_suite_zeile_ab():
    zeile = modul.suite_zeile(1364, 310.32).replace(" Tests,", chr(10) + "Tests,")

    assert modul.pruefe_suite(zeile, 1364) == [modul.SUITE_FEHLER]


def test_prueft_satz_unter_50_prozent():
    satz = ("12 Dateien mit mindestens 40 Statements liegen unter "
            "50 % Coverage.")

    assert modul.unter50_satz(12) == satz
    assert modul.pruefe_unter50("Kopf" + chr(10) + satz, 12) == []
    assert modul.pruefe_unter50("Kopf" + chr(10) + satz, 13) == [
        f"erwartet `{modul.unter50_satz(13)}`, gefunden `{satz}`"]
    assert modul.pruefe_unter50("Kopf", 12) == [modul.UNTER50_FEHLER]


def test_prueft_satz_zur_funktionszahl():
    satz = "5 Funktionen in `orakel/` sind mindestens 80 Zeilen lang."

    assert modul.funktionen_satz(5) == satz
    assert modul.pruefe_funktionen("Kopf" + chr(10) + satz, 5) == []
    assert modul.pruefe_funktionen("Kopf" + chr(10) + satz, 6) == [
        f"erwartet `{modul.funktionen_satz(6)}`, gefunden `{satz}`"]
    assert modul.pruefe_funktionen("Kopf", 5) == [modul.FUNKTIONEN_FEHLER]


def test_meldet_kaputte_laufzeit(tmp_path):
    bericht = tmp_path / "junit.xml"
    bericht.write_text('<testsuite name="pytest" tests="1" time="n/a" />',
                       encoding="utf-8")

    with pytest.raises(ValueError, match="gültige Laufzeit"):
        modul.lese_junit(bericht)


def test_geschriebener_satz_passt_zum_muster():
    cov = modul.Coverage(100, 81.06, 90.0, {})

    text = modul.schreibe_prosa(_prosa(), cov, date(2027, 1, 2), "win32")

    assert modul.WINDOWS_SATZ_MUSTER.search(text) is not None
    assert "81,06 %" in text


def test_lehnt_unendliche_laufzeit_ab(tmp_path):
    bericht = tmp_path / "junit.xml"
    bericht.write_text(
        '<testsuite name="pytest" tests="1" time="inf" />', encoding="utf-8")

    with pytest.raises(ValueError, match="gültige Laufzeit"):
        modul.lese_junit(bericht)

def test_meldet_fehlende_prosa_zeilen():
    kaputt = _prosa().replace("**Stand:**", "Stand:").replace(
        "| Messzeitpunkt |", "| Zeitpunkt |")

    assert modul.pruefe_prosa(kaputt, None) == [
        "Zeile `**Stand:**` fehlt oder weicht ab.",
        "Zeile `| Messzeitpunkt |` fehlt oder weicht ab.",
    ]
