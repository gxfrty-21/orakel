#!/usr/bin/env python3
"""Erzeugt und prüft die Mess-Tabellen im Dossier und in der README.

Quellen sind der JUnit-Bericht, der Coverage-Bericht und das Repository
(versionierte Dateien, Python-Zeilen, AST). Ohne ``--schreiben`` prüft das
Skript beide Dokumente und meldet jede Abweichung; mit ``--schreiben``
schreibt es die gemessenen Werte neu.

Erzeugt werden die Kopfzahlen, die Kernmodul-Tabelle, die Tabelle der
niedrigen Coverage, die größten Python-Dateien und die längsten Funktionen.
Dazu kommen die Stand-Zeile, der Messzeitpunkt und der Windows-Satz in
Abschnitt 4.1.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from messzahlen_toleranz import WINDOWS_TOLERANZ  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1]
DOSSIER = WURZEL / "docs" / "REVIEW-DOSSIER.md"
README = WURZEL / "README.md"

KERN = ("paper", "risk", "backtest", "judge")
SCHWELLE = 61.0
OBERGRENZE = 86.0
# Plattformbedingte Zeilen: Am 13.12.2026 lag die grösste Abweichung zwischen
# Windows und Linux bei fünf Zeilen (orakel/arbeiter_lock.py: 18 zu 23).
TOLERANZ_FEHLT = 5
TOP_DATEIEN = 13
TOPFUNKTIONEN = 7
MINDESTLAENGE = 80
MINDESTSTATEMENTS = 40
ANZAHL_OBEN = 10

KERN_KOPF = "| Modul | Coverage | Statements |"
NIEDRIG_KOPF = "| Datei | Coverage | Statements | fehlende Zeilen |"
DATEIEN_KOPF = "| Datei | Zeilen |"
FUNKTIONEN_KOPF = "| Funktion | Zeilen | Ort |"

REGEL_ALT = (
    "Die Tabelle nennt alle Dateien ab 40 Statements unter 61 % Coverage sowie\n"
    "ausgewählte auffällige Dateien bis 86 %."
)
REGEL_NEU = (
    "Die Tabelle nennt alle Dateien ab 40 Statements unter 61 % Coverage sowie\n"
    "die zehn Dateien unter 86 % mit den meisten fehlenden Zeilen."
)
REGEL_NEU_ALT = (
    "Die Tabelle nennt alle Dateien ab 40 Statements unter 61 % Coverage sowie\n"
    "die zehn Dateien ab 61 % mit den meisten fehlenden Zeilen."
)

ROW3 = re.compile(
    r"^\| `(?P<pfad>[^`]+)` \| (?P<wert>[\d,]+) % \| "
    r"(?P<statements>\d+) \|$")
ROW4 = re.compile(
    r"^\| `(?P<pfad>[^`]+)` \| (?P<wert>[\d,]+) % \| "
    r"(?P<statements>\d+) \| (?P<fehlt>\d+) \|$")

MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember")
STAND_TEXT = "Windows-Messung der CI; der Linux-Wert kommt aus einem Linux-Lauf."
MESSZEITPUNKT_TEXT = "Windows-Messung der CI; Linux aus einem Linux-Lauf"
STAND_MUSTER = re.compile(
    r"^\*\*Stand:\*\* \d{1,2}\. [A-ZÄÖÜ][a-zäöü]+ \d{4}, "
    + re.escape(STAND_TEXT) + r"$", re.MULTILINE)
MESSZEITPUNKT_MUSTER = re.compile(
    r"^\| Messzeitpunkt \| \d{1,2}\.\d{1,2}\.\d{4}, "
    + re.escape(MESSZEITPUNKT_TEXT) + r" \|$", re.MULTILINE)
TRENNER = r"(?:[ \t]+|\n)"
ZEILEN_TRENNER = r"[ \t]+"
SATZ_WINDOWS = ("Der Windows-Wert ({wert} %) stammt aus der Windows-Messung der CI mit "
                "JUnit- und\nCoverage-Bericht, der Linux-Wert aus dem "
                "CI-Coverage-Lauf.")
WERT_PLATZHALTER = "{wert}"
SATZ_SUITE = ("| Suite | {tests} Tests, {dauer} s JUnit-Testzeit "
              "(Lauf mit Coverage) |")
SATZ_UNTER50 = ("{anzahl} Dateien mit mindestens 40 Statements "
                "liegen unter 50 % Coverage.")
SATZ_FUNKTIONEN = ("{anzahl} Funktionen in `orakel/` sind mindestens "
                   "{laenge} Zeilen lang.")
SATZ_WINDOWS_FEHLER = "Satz zum Windows-Wert fehlt oder weicht ab."
STAND_FEHLER = "Zeile `**Stand:**` fehlt oder weicht ab."
MESSZEITPUNKT_FEHLER = "Zeile `| Messzeitpunkt |` fehlt oder weicht ab."
SUITE_FEHLER = "Zeile `| Suite |` fehlt oder weicht ab."
DOSSIER_PRAEFIX = "Dossier: "
UNTER50_FEHLER = "Satz zu Dateien unter 50 % fehlt."
FUNKTIONEN_FEHLER = "Satz zur Funktionszahl fehlt."


ZAHL_MUSTER = r"(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{2})?"
PLATZHALTER = re.compile(r"\{\w+\}")


def _literal_muster(text: str, trenner: str) -> str:
    """Escaped Textteile; jeder Leerraum erlaubt den passenden Trenner."""
    teile: list[str] = []
    for stueck in re.split(r"(\s+)", text):
        if not stueck:
            continue
        teile.append(trenner if stueck.isspace() else re.escape(stueck))
    return "".join(teile)


def satz_muster(text: str,
                trenner: str = TRENNER) -> re.Pattern[str]:
    """Baut aus einer Vorlage ein Muster; ``trenner`` füllt jede Lücke."""
    teile: list[str] = []
    position = 0
    for treffer in PLATZHALTER.finditer(text):
        name = treffer.group(0)[1:-1]
        teile.append(_literal_muster(text[position:treffer.start()], trenner))
        teile.append(f"(?P<{name}>{ZAHL_MUSTER})")
        position = treffer.end()
    teile.append(_literal_muster(text[position:], trenner))
    return re.compile("".join(teile))


def zeilen_muster(text: str) -> re.Pattern[str]:
    """Baut aus einer Vorlage ein Muster für eine ganze Zeile."""
    return re.compile("^" + satz_muster(text, ZEILEN_TRENNER).pattern + "$",
                      re.MULTILINE)


def pruefe_satz(text: str, muster: re.Pattern[str], soll: str, fehler: str,
                meldung: str = "erwartet `{soll}`, gefunden `{gefunden}`",
                wert_gruppe: int | str = 0) -> list[str]:
    """Prüft eine Zeile gegen den Solltext und meldet jede Abweichung."""
    treffer = muster.search(text)
    if treffer is None:
        return [fehler]
    gefunden = treffer.group(wert_gruppe)
    if gefunden != soll:
        return [meldung.format(soll=soll, gefunden=gefunden)]
    return []


WINDOWS_SATZ_MUSTER = satz_muster(SATZ_WINDOWS)
SUITE_MUSTER = zeilen_muster(SATZ_SUITE)
UNTER50_MUSTER = zeilen_muster(SATZ_UNTER50)
FUNKTIONEN_MUSTER = zeilen_muster(SATZ_FUNKTIONEN)


def zahl(wert: int) -> str:
    return f"{wert:,}".replace(",", ".")


def prozent1(wert: float) -> str:
    return f"{wert:.1f}".replace(".", ",")


def komma2(wert: float) -> str:
    return f"{wert:.2f}".replace(".", ",")


def suite_zeile(tests: int, dauer: float) -> str:
    return SATZ_SUITE.format(tests=zahl(tests), dauer=komma2(dauer))


def pruefe_suite(text: str, tests: int) -> list[str]:
    """Prüft die Suite-Zeile gegen die Testzahl aus dem JUnit-Bericht."""
    return pruefe_satz(
        text, SUITE_MUSTER, zahl(tests), SUITE_FEHLER,
        "Suite nennt {gefunden} Tests, gemessen {soll}.", wert_gruppe="tests")


def datum_lang(tag: date) -> str:
    return f"{tag.day}. {MONATE[tag.month - 1]} {tag.year}"


def datum_kurz(tag: date) -> str:
    return f"{tag.day:02d}.{tag.month:02d}.{tag.year}"


def plattform_label() -> str:
    if sys.platform == "win32":
        return "Coverage gesamt (Windows/lokal)"
    return "Coverage gesamt (Linux)"


@dataclass(frozen=True)
class Coverage:
    statements: int
    prozent: float
    kern_prozent: float
    dateien: dict[str, dict]


@dataclass(frozen=True)
class Funktion:
    name: str
    laenge: int
    pfad: str
    zeile: int


def _prozent(statements: int, verfehlt: int) -> float:
    if not statements:
        return 0.0
    return round((statements - verfehlt) / statements * 100, 2)


def lese_junit(pfad: Path) -> tuple[int, float]:
    """Liest bestandene Tests und Gesamtlaufzeit aus dem JUnit-Bericht."""
    try:
        wurzel = ET.parse(pfad).getroot()  # noqa: S314 - eigener JUnit-Bericht
    except FileNotFoundError as fehler:
        raise ValueError(f"JUnit-Bericht fehlt: {pfad}") from fehler
    suiten = [wurzel] if wurzel.tag == "testsuite" else wurzel.findall("testsuite")
    if not suiten:
        raise ValueError(f"JUnit-Bericht enthält keine testsuite: {pfad}")
    zeiten: list[float] = []
    for suite in suiten:
        zeit = suite.get("time")
        if zeit is None:
            raise ValueError(f"JUnit-Bericht nennt keine Laufzeit: {pfad}")
        try:
            wert = float(zeit)
        except ValueError as fehler:
            raise ValueError(
                f"JUnit-Bericht nennt keine gültige Laufzeit: {pfad}") from fehler
        if not math.isfinite(wert):
            raise ValueError(f"JUnit-Bericht nennt keine gültige Laufzeit: {pfad}")
        zeiten.append(wert)
    dauer = sum(zeiten)
    if dauer <= 0:
        raise ValueError(f"JUnit-Bericht nennt keine Laufzeit: {pfad}")
    bestanden = 0
    for suite in suiten:
        tests = int(suite.get("tests") or 0)
        nicht_bestanden = (int(suite.get("failures") or 0)
                           + int(suite.get("errors") or 0)
                           + int(suite.get("skipped") or 0))
        bestanden += max(0, tests - nicht_bestanden)
    return bestanden, dauer


def lade_coverage(pfad: Path) -> Coverage:
    """Liest Statements, Gesamt- und Kern-Coverage sowie die Dateiwerte."""
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except FileNotFoundError as fehler:
        raise ValueError(f"Coverage-Bericht fehlt: {pfad}") from fehler
    except (OSError, json.JSONDecodeError) as fehler:
        raise ValueError(f"Coverage-Bericht nicht lesbar: {pfad} ({fehler})") from fehler
    totals = daten.get("totals") or {}
    try:
        statements = int(totals["num_statements"])
        verfehlt = int(totals["missing_lines"])
    except (KeyError, TypeError, ValueError) as fehler:
        raise ValueError(f"Coverage-Bericht {pfad} nennt keine Statements.") from fehler
    dateien = {str(name).replace("\\", "/"): eintrag.get("summary") or {}
               for name, eintrag in (daten.get("files") or {}).items()}
    kern_statements = kern_verfehlt = 0
    for name in KERN:
        summary = dateien.get(f"orakel/kern/{name}.py") or {}
        try:
            kern_statements += int(summary["num_statements"])
            kern_verfehlt += int(summary["missing_lines"])
        except (KeyError, TypeError, ValueError) as fehler:
            raise ValueError(f"Coverage-Bericht {pfad} nennt kein Modul "
                             f"orakel/kern/{name}.py.") from fehler
    return Coverage(statements, _prozent(statements, verfehlt),
                    _prozent(kern_statements, kern_verfehlt), dateien)


def git_dateien() -> list[str]:
    aus = subprocess.run(  # noqa: S603 - feste Argumentliste, keine Shell
        ["git", "ls-files", "-z"],  # noqa: S607 - fester Programmname
        cwd=WURZEL, capture_output=True, text=True, check=True).stdout
    return [pfad for pfad in aus.split("\0") if pfad]


def zeilen(pfad: str) -> int:
    return (WURZEL / pfad).read_bytes().count(b"\n")


def struktur(dateien: list[str]) -> dict[str, int]:
    python = [pfad for pfad in dateien if pfad.endswith(".py")]
    return {
        "python_dateien": len(python),
        "testdateien": sum(1 for pfad in python if pfad.split("/")[0] == "tests"),
        "js": sum(1 for pfad in dateien if pfad.endswith(".js")),
        "mjs": sum(1 for pfad in dateien if pfad.endswith(".mjs")),
        "markdown": sum(1 for pfad in dateien if pfad.endswith(".md")),
        "python_zeilen": sum(zeilen(pfad) for pfad in python),
    }


def lade_funktionen() -> list[Funktion]:
    ergebnis: list[Funktion] = []
    for pfad in sorted((WURZEL / "orakel").rglob("*.py")):
        relativ = pfad.relative_to(WURZEL).as_posix()
        baum = ast.parse(pfad.read_text(encoding="utf-8"))
        for knoten in ast.walk(baum):
            if not isinstance(knoten, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            ende = getattr(knoten, "end_lineno", None)
            if not ende:
                continue
            ergebnis.append(Funktion(knoten.name, ende - knoten.lineno + 1,
                                     relativ, knoten.lineno))
    return ergebnis


def kern_block(cov: Coverage) -> str:
    bloecke = [KERN_KOPF, "|---|---:|---:|"]
    for name in KERN:
        summary = cov.dateien[f"orakel/kern/{name}.py"]
        wert = prozent1(float(summary["percent_covered"]))
        bloecke.append(f"| `orakel/kern/{name}.py` | {wert} % "
                       f"| {int(summary['num_statements'])} |")
    return "\n".join(bloecke)


def niedrige_zeilen(cov: Coverage,
                    rand_toleranz: int = 0) -> list[tuple[str, float, int, int]]:
    """Dateien unter der Schwelle plus die zehn mit den meisten fehlenden Zeilen."""
    kandidaten: list[tuple[str, float, int, int]] = []
    for pfad, summary in cov.dateien.items():
        if pfad.startswith("orakel/kern/"):
            continue
        try:
            statements = int(summary["num_statements"])
            verfehlt = int(summary["missing_lines"])
            wert = round(float(summary["percent_covered"]), 1)
        except (KeyError, TypeError, ValueError):
            continue
        if statements < MINDESTSTATEMENTS:
            continue
        kandidaten.append((pfad, wert, statements, verfehlt))
    unten = [eintrag for eintrag in kandidaten if eintrag[1] < SCHWELLE]
    kandidaten_oben = sorted(
        (eintrag for eintrag in kandidaten
         if SCHWELLE <= eintrag[1] < OBERGRENZE),
        key=lambda eintrag: (-eintrag[3], eintrag[0]))
    if rand_toleranz and len(kandidaten_oben) >= ANZAHL_OBEN:
        grenze = kandidaten_oben[ANZAHL_OBEN - 1][3] - rand_toleranz
        oben = [eintrag for eintrag in kandidaten_oben if eintrag[3] >= grenze]
    else:
        oben = kandidaten_oben[:ANZAHL_OBEN]
    return sorted(unten + oben, key=lambda eintrag: (eintrag[1], eintrag[0]))


def niedrig_block(cov: Coverage) -> str:
    bloecke = [NIEDRIG_KOPF, "|---|---:|---:|---:|"]
    for pfad, wert, statements, verfehlt in niedrige_zeilen(cov):
        bloecke.append(f"| `{pfad}` | {prozent1(wert)} % | {statements} | {verfehlt} |")
    return "\n".join(bloecke)


def dateien_block() -> str:
    python = [(zeilen(pfad), pfad) for pfad in git_dateien() if pfad.endswith(".py")]
    groesste = sorted(python, key=lambda eintrag: (-eintrag[0], eintrag[1]))[:TOP_DATEIEN]
    bloecke = [DATEIEN_KOPF, "|---|---:|"]
    for anzahl, pfad in groesste:
        bloecke.append(f"| `{pfad}` | {zahl(anzahl)} |")
    return "\n".join(bloecke)


def funktionen_block(funktionen: list[Funktion]) -> str:
    groesste = sorted(funktionen, key=lambda f: (-f.laenge, f.pfad, f.zeile))[:TOPFUNKTIONEN]
    bloecke = [FUNKTIONEN_KOPF, "|---|---:|---|"]
    for funktion in groesste:
        bloecke.append(f"| `{funktion.name}()` | {funktion.laenge} "
                       f"| `{funktion.pfad}:{funktion.zeile}` |")
    return "\n".join(bloecke)


def anzahl_lange(funktionen: list[Funktion]) -> int:
    return sum(1 for funktion in funktionen if funktion.laenge >= MINDESTLAENGE)


def funktionen_satz(anzahl: int) -> str:
    return SATZ_FUNKTIONEN.format(anzahl=anzahl, laenge=MINDESTLAENGE)


def pruefe_funktionen(text: str, anzahl: int) -> list[str]:
    """Prüft den Satz zur Zahl der langen Funktionen."""
    return pruefe_satz(text, FUNKTIONEN_MUSTER, funktionen_satz(anzahl),
                       FUNKTIONEN_FEHLER)


def ersetze_zeile(text: str, praefix: str, neu: str) -> str:
    zeilen_liste = text.split("\n")
    treffer = 0
    for nummer, zeile in enumerate(zeilen_liste):
        if zeile.startswith(praefix):
            zeilen_liste[nummer] = neu
            treffer += 1
    if not treffer:
        raise ValueError(f"Zeile fehlt: {praefix.strip()}")
    return "\n".join(zeilen_liste)


def pruefe_prozent_zeile(text: str, praefix: str, wert: float,
                         toleranz: float) -> list[str]:
    """Vergleicht eine Prozentzeile; unter Windows mit Toleranz."""
    gefunden = [zeile for zeile in text.split("\n") if zeile.startswith(praefix)]
    if not gefunden:
        return [f"Zeile fehlt: {praefix.strip()}"]
    treffer = re.search(r"\*\*([\d,]+) %\*\*", gefunden[0])
    if treffer is None:
        return [f"Prozentwert fehlt: {gefunden[0].strip()}"]
    try:
        ist = float(treffer.group(1).replace(",", "."))
    except ValueError:
        return [f"Prozentwert fehlt: {gefunden[0].strip()}"]
    if abs(ist - wert) > toleranz:
        name = praefix.strip().strip("|").strip()
        return [f"{name}: {ist:.2f} %, gemessen {wert:.2f} %"]
    return []


def pruefe_zeile(text: str, praefix: str, neu: str) -> list[str]:
    gefunden = [zeile for zeile in text.split("\n") if zeile.startswith(praefix)]
    if not gefunden:
        return [f"Zeile fehlt: {praefix.strip()}"]
    falsch = [zeile for zeile in gefunden if zeile != neu]
    if falsch:
        return [f"erwartet `{neu.strip()}`, gefunden `{falsch[0].strip()}`"]
    return []


def _bereich(text: str, kopf: str) -> tuple[list[str], int, int]:
    zeilen_liste = text.split("\n")
    for start, zeile in enumerate(zeilen_liste):
        if zeile.strip() == kopf:
            ende = start
            while ende < len(zeilen_liste) and zeilen_liste[ende].startswith("|"):
                ende += 1
            return zeilen_liste, start, ende
    raise ValueError(f"Tabelle fehlt: {kopf}")


def ersetze_block(text: str, kopf: str, block: str) -> str:
    zeilen_liste, start, ende = _bereich(text, kopf)
    return "\n".join(zeilen_liste[:start] + block.split("\n") + zeilen_liste[ende:])


def pruefe_block(text: str, kopf: str, block: str) -> list[str]:
    zeilen_liste, start, ende = _bereich(text, kopf)
    if "\n".join(zeilen_liste[start:ende]) != block:
        return [f"Tabelle `{kopf}` weicht ab; `--schreiben` erzeugt sie neu."]
    return []


def pruefe_coverage_block(text: str, kopf: str,
                          soll: list[tuple[str, float, int, int]],
                          toleranz: float,
                          toleranz_fehlt: int = TOLERANZ_FEHLT) -> list[str]:
    """Vergleicht Zeilen einer Coverage-Tabelle; Werte mit Toleranz."""
    zeilen_liste, start, ende = _bereich(text, kopf)
    muster = ROW4 if kopf == NIEDRIG_KOPF else ROW3
    soll_map = {eintrag[0]: (eintrag[1], eintrag[2], eintrag[3])
                for eintrag in soll}
    fehler: list[str] = []
    werte: list[tuple[str, float]] = []
    for zeile in zeilen_liste[start + 2:ende]:
        treffer = muster.match(zeile)
        if treffer is None:
            continue
        pfad = treffer.group("pfad")
        wert = float(treffer.group("wert").replace(",", "."))
        statements = int(treffer.group("statements"))
        werte.append((pfad, wert))
        if pfad not in soll_map:
            fehler.append(f"{pfad}: nicht in der Messung")
            continue
        soll_wert, soll_statements, soll_fehlt = soll_map[pfad]
        if statements != soll_statements:
            fehler.append(f"{pfad}: {statements} Statements, gemessen {soll_statements}")
        if kopf == NIEDRIG_KOPF:
            fehlt = int(treffer.group("fehlt"))
            if abs(fehlt - soll_fehlt) > toleranz_fehlt:
                fehler.append(f"{pfad}: {fehlt} fehlende Zeilen, "
                              f"gemessen {soll_fehlt}")
        if abs(wert - soll_wert) > toleranz:
            fehler.append(f"{pfad}: {prozent1(wert)} %, gemessen {prozent1(soll_wert)} %")
    if kopf == NIEDRIG_KOPF:
        prozente = [wert for _, wert in werte]
        if prozente != sorted(prozente):
            fehler.append("Tabelle ist nicht aufsteigend sortiert.")
    return fehler


def _regel_pruefen(text: str) -> list[str]:
    if REGEL_NEU in text:
        return []
    return ["Auswahlregel der Coverage-Tabelle fehlt oder ist veraltet."]


def _regel_schreiben(text: str) -> str:
    if REGEL_NEU in text:
        return text
    for alt in (REGEL_ALT, REGEL_NEU_ALT):
        if alt in text:
            return text.replace(alt, REGEL_NEU)
    raise ValueError("Auswahlregel der Coverage-Tabelle fehlt.")


def unter50_anzahl(cov: Coverage) -> int:
    return sum(1 for pfad, summary in cov.dateien.items()
               if not pfad.startswith("orakel/kern/")
               and int(summary.get("num_statements") or 0) >= MINDESTSTATEMENTS
               and float(summary.get("percent_covered") or 0.0) < 50.0)


def unter50_satz(anzahl: int) -> str:
    return SATZ_UNTER50.format(anzahl=anzahl)


def pruefe_unter50(text: str, anzahl: int) -> list[str]:
    """Prüft den Satz zu den Dateien unter 50 % Coverage."""
    return pruefe_satz(text, UNTER50_MUSTER, unter50_satz(anzahl),
                       UNTER50_FEHLER)


def schreibe_prosa(text: str, cov: Coverage | None, tag: date,
                   plattform: str | None = None) -> str:
    """Setzt Stand-Zeile, Messzeitpunkt und den Windows-Satz auf den Messlauf."""
    plattform = sys.platform if plattform is None else plattform
    if STAND_MUSTER.search(text) is None:
        raise ValueError(STAND_FEHLER)
    stand = f"**Stand:** {datum_lang(tag)}, {STAND_TEXT}"
    text = STAND_MUSTER.sub(stand, text, count=1)
    if MESSZEITPUNKT_MUSTER.search(text) is None:
        raise ValueError(MESSZEITPUNKT_FEHLER)
    zeit = f"| Messzeitpunkt | {datum_kurz(tag)}, {MESSZEITPUNKT_TEXT} |"
    text = MESSZEITPUNKT_MUSTER.sub(zeit, text, count=1)
    if cov is not None:
        if WINDOWS_SATZ_MUSTER.search(text) is None:
            raise ValueError(SATZ_WINDOWS_FEHLER)
        if plattform == "win32":
            satz = SATZ_WINDOWS.replace(WERT_PLATZHALTER, komma2(cov.prozent))
            text = WINDOWS_SATZ_MUSTER.sub(lambda treffer: satz, text, count=1)
    return text


def pruefe_prosa(text: str, cov: Coverage | None,
                 plattform: str | None = None) -> list[str]:
    """Prüft Stand-Zeile, Messzeitpunkt und Windows-Satz."""
    plattform = sys.platform if plattform is None else plattform
    fehler: list[str] = []
    if STAND_MUSTER.search(text) is None:
        fehler.append(STAND_FEHLER)
    if MESSZEITPUNKT_MUSTER.search(text) is None:
        fehler.append(MESSZEITPUNKT_FEHLER)
    treffer = WINDOWS_SATZ_MUSTER.search(text)
    if treffer is None:
        fehler.append(SATZ_WINDOWS_FEHLER)
    elif cov is not None and plattform == "win32":
        ist = float(treffer.group("wert").replace(",", "."))
        if abs(ist - cov.prozent) > WINDOWS_TOLERANZ:
            fehler.append(f"Windows-Satz nennt {treffer.group('wert')} %, "
                          f"gemessen {komma2(cov.prozent)} %.")
    return fehler


def _soll_zeilen(tests: int | None, cov: Coverage | None,
                 werte: dict[str, int]) -> list[tuple[str, str]]:
    zeilen_liste: list[tuple[str, str]] = []
    if tests is not None:
        zeilen_liste.append(
            ("| Tests | ",
             f"| Tests | **{zahl(tests)} bestanden**, 0 fehlgeschlagen, 0 übersprungen |"))
    zeilen_liste.append(("| Testdateien | ",
                         f"| Testdateien | {zahl(werte['testdateien'])} |"))
    if cov is not None:
        zeilen_liste.append(
            ("| Statements gesamt (`orakel/` + `scripts/`) | ",
             f"| Statements gesamt (`orakel/` + `scripts/`) | {zahl(cov.statements)} |"))
        label = plattform_label()
        zeilen_liste.append((f"| {label} | ",
                             f"| {label} | **{komma2(cov.prozent)} %** |"))
        zeilen_liste.append(
            ("| Coverage der vier Kernmodule zusammen | ",
             f"| Coverage der vier Kernmodule zusammen | **{komma2(cov.kern_prozent)} %** |"))
    zeilen_liste += [
        ("| Versionierte Dateien (Mess-Commit) | ",
         f"| Versionierte Dateien (Mess-Commit) | {zahl(werte['dateien'])} |"),
        ("| Python-Dateien | ", f"| Python-Dateien | {zahl(werte['python_dateien'])} |"),
        ("| Python-Zeilen | ", f"| Python-Zeilen | {zahl(werte['python_zeilen'])} |"),
        ("| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | ",
         f"| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | {werte['js']} / {werte['mjs']} |"),
        ("| Markdown-Dateien (Mess-Commit) | ",
         f"| Markdown-Dateien (Mess-Commit) | {zahl(werte['markdown'])} |"),
    ]
    return zeilen_liste


def _soll_zeilen_readme(tests: int | None, cov: Coverage | None,
                        werte: dict[str, int]) -> list[tuple[str, str]]:
    zeilen_liste: list[tuple[str, str]] = []
    if tests is not None:
        zeilen_liste.append(("| Tests | **", f"| Tests | **{zahl(tests)} bestanden** |"))
    zeilen_liste.append(("| Python-Zeilen | ",
                         f"| Python-Zeilen | {zahl(werte['python_zeilen'])} |"))
    if cov is not None:
        zeilen_liste.append(
            ("| Statements gesamt (`orakel/` + `scripts/`) | ",
             f"| Statements gesamt (`orakel/` + `scripts/`) | {zahl(cov.statements)} |"))
        label = plattform_label()
        zeilen_liste.append((f"| {label} | ",
                             f"| {label} | **{komma2(cov.prozent)} %** |"))
        zeilen_liste.append(
            ("| Coverage der vier Kernmodule zusammen | ",
             f"| Coverage der vier Kernmodule zusammen | **{komma2(cov.kern_prozent)} %** |"))
    zeilen_liste += [
        ("| Versionierte Dateien (Mess-Commit) | ",
         f"| Versionierte Dateien (Mess-Commit) | {zahl(werte['dateien'])} |"),
        ("| Python-Dateien | ", f"| Python-Dateien | {zahl(werte['python_dateien'])} |"),
        ("| Testdateien | ", f"| Testdateien | {zahl(werte['testdateien'])} |"),
        ("| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | ",
         f"| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | {werte['js']} / {werte['mjs']} |"),
    ]
    return zeilen_liste


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", help="JUnit-Bericht des pytest-Laufs")
    parser.add_argument("--coverage", help="Coverage-JSON des Coverage-Jobs")
    parser.add_argument("--schreiben", action="store_true",
                        help="gemessene Werte in Dossier und README schreiben")
    args = parser.parse_args(argv)
    if not args.junit and not args.coverage:
        parser.error("--junit oder --coverage angeben")
    tests, dauer = lese_junit(Path(args.junit)) if args.junit else (None, None)
    cov = lade_coverage(Path(args.coverage)) if args.coverage else None
    dateien = git_dateien()
    werte = struktur(dateien)
    werte["dateien"] = len(dateien)
    funktionen = lade_funktionen()

    bloecke: list[tuple[str, str]] = []
    if cov is not None:
        bloecke += [(KERN_KOPF, kern_block(cov)), (NIEDRIG_KOPF, niedrig_block(cov))]
    bloecke += [(DATEIEN_KOPF, dateien_block()),
                (FUNKTIONEN_KOPF, funktionen_block(funktionen))]

    fehler: list[str] = []
    for pfad, soll in ((DOSSIER, _soll_zeilen(tests, cov, werte)),
                       (README, _soll_zeilen_readme(tests, cov, werte))):
        text = pfad.read_text(encoding="utf-8")
        neu = text
        prozent_praefix = f"| {plattform_label()} | "
        for praefix, zeile in soll:
            if args.schreiben:
                neu = ersetze_zeile(neu, praefix, zeile)
            elif praefix == prozent_praefix and cov is not None:
                # Der Windows-Runner trifft einzelne Zeilen anders als der
                # lokale Messrechner; 0,1 Punkte sind Umgebungsrauschen.
                toleranz = WINDOWS_TOLERANZ if sys.platform == "win32" else 0.0
                fehler += [f"{pfad.name}: {meldung}" for meldung in
                           pruefe_prozent_zeile(text, praefix, cov.prozent, toleranz)]
            else:
                fehler += [f"{pfad.name}: {meldung}"
                           for meldung in pruefe_zeile(text, praefix, zeile)]
        if pfad == DOSSIER:
            for kopf, block in bloecke:
                if args.schreiben:
                    neu = ersetze_block(neu, kopf, block)
                elif cov is not None and kopf in (KERN_KOPF, NIEDRIG_KOPF):
                    if kopf == KERN_KOPF:
                        soll_rows = [
                            (f"orakel/kern/{name}.py",
                             float(cov.dateien[f"orakel/kern/{name}.py"]["percent_covered"]),
                             int(cov.dateien[f"orakel/kern/{name}.py"]["num_statements"]),
                             0)
                            for name in KERN
                        ]
                    else:
                        soll_rows = niedrige_zeilen(cov, 0 if args.schreiben
                                                    else TOLERANZ_FEHLT)
                    toleranz = 2.0 if kopf == NIEDRIG_KOPF else 1.0
                    fehler += [f"{DOSSIER_PRAEFIX}{meldung}" for meldung in
                               pruefe_coverage_block(text, kopf, soll_rows, toleranz)]
                else:
                    fehler += [f"{DOSSIER_PRAEFIX}{meldung}"
                               for meldung in pruefe_block(text, kopf, block)]
            if cov is not None:
                if args.schreiben:
                    neu = _regel_schreiben(neu)
                else:
                    fehler += [f"{DOSSIER_PRAEFIX}{meldung}" for meldung in _regel_pruefen(text)]
                anzahl_unter50 = unter50_anzahl(cov)
                if args.schreiben:
                    if not UNTER50_MUSTER.search(neu):
                        raise ValueError(UNTER50_FEHLER)
                    neu = UNTER50_MUSTER.sub(unter50_satz(anzahl_unter50), neu, count=1)
                else:
                    fehler += [f"{DOSSIER_PRAEFIX}{meldung}"
                               for meldung in pruefe_unter50(text, anzahl_unter50)]
            if tests is not None and dauer is not None:
                if args.schreiben:
                    if SUITE_MUSTER.search(text) is None:
                        raise ValueError(SUITE_FEHLER)
                    neu = SUITE_MUSTER.sub(suite_zeile(tests, dauer), neu, count=1)
                else:
                    fehler += [f"{DOSSIER_PRAEFIX}{meldung}"
                               for meldung in pruefe_suite(text, tests)]
            if args.schreiben:
                neu = schreibe_prosa(neu, cov, date.today())
            else:
                fehler += [f"{DOSSIER_PRAEFIX}{meldung}"
                           for meldung in pruefe_prosa(text, cov)]
            anzahl = anzahl_lange(funktionen)
            if args.schreiben:
                if not FUNKTIONEN_MUSTER.search(neu):
                    raise ValueError(FUNKTIONEN_FEHLER)
                neu = FUNKTIONEN_MUSTER.sub(funktionen_satz(anzahl), neu, count=1)
            else:
                fehler += [f"{DOSSIER_PRAEFIX}{meldung}"
                           for meldung in pruefe_funktionen(text, anzahl)]
        if args.schreiben:
            pfad.write_text(neu, encoding="utf-8")

    if args.schreiben:
        print("Messzahlen geschrieben: docs/REVIEW-DOSSIER.md, README.md")
        return 0
    if fehler:
        print("Messzahlen weichen ab:")
        for meldung in fehler:
            print(f"  - {meldung}")
        return 1
    print("Messzahlen OK: Tabellen und Kopfzahlen stimmen mit der Messung überein.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
