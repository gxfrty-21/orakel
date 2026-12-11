#!/usr/bin/env python3
"""Vergleicht die Dokumentation mit dem Code und meldet Drift.

Geprüft werden vier Quellen:

* CLI-Befehle und ihre Optionen gegen ``orakel/__main__.py`` sowie die
  Befehlsbeispiele in ``README.md``,
* API-Routen und Methoden gegen die Dekoratoren in ``orakel/web.py`` und
  ``orakel/transport.py``,
* Umgebungsvariablen in Code, Deployment-Dateien und Dokumentation,
* die Kopfzahlen im Review-Dossier und in ``README.md``.

Jeder Befund nennt Datei und Zeile. Exit-Code 0 heißt «kein Drift», 1 heißt
«Drift gefunden». ``--negativtest`` prüft die Prüfung mit absichtlich falschen
Eingaben und ändert keine Datei.
"""
from __future__ import annotations

import argparse
import ast
import re
import shlex
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
if str(WURZEL) not in sys.path:
    sys.path.insert(0, str(WURZEL))

from orakel.__main__ import baue_parser  # noqa: E402 - Wurzel zuerst in den Pfad

README = WURZEL / "README.md"
CLI_DOKU = WURZEL / "docs" / "CLI-REFERENZ.md"
ROUTEN_DOKU = WURZEL / "docs" / "WEB-ROUTEN.md"
UMGEBUNG_DOKU = WURZEL / "docs" / "UMGEBUNG.md"
DOSSIER = WURZEL / "docs" / "REVIEW-DOSSIER.md"

METHODEN = {"GET", "POST", "PUT", "PATCH", "DELETE"}
RAHMEN_PFADE = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
ENV_MUSTER = re.compile(r"\bORAKEL_[A-Z0-9_]+\b")
TABELLE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*$")
TABELLE_ALLGEMEIN = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$")
OPTION = re.compile(r"`(-{1,2}[A-Za-z0-9][A-Za-z0-9-]*)`")
ROUTE = re.compile(
    r"^\|\s*`(?P<methode>GET|POST|PUT|PATCH|DELETE)`\s*"
    r"\|\s*`(?P<pfad>[^`]+)`\s*\|"
)
AUFRUF = re.compile(
    r"python(?:3(?:\.\d+)?)?(?:\.exe)?\s+-m\s+orakel(?!\.)(?P<rest>.*)"
)

ZAHLEN = {
    "Tests": "int_bestanden",
    "Python-Zeilen": "int",
    "Statements gesamt (`orakel/` + `scripts/`)": "int",
    "Coverage gesamt (Linux/CI)": "prozent",
    "Coverage gesamt (Windows/lokal)": "prozent",
    "Coverage der vier Kernmodule zusammen": "prozent",
    "Versionierte Dateien (Mess-Commit)": "int",
    "Python-Dateien": "int",
    "Testdateien": "int",
    "JavaScript-Dateien (`.js`) / ES-Module (`.mjs`)": "paar",
}


def _rel(pfad: Path) -> str:
    try:
        return str(pfad.relative_to(WURZEL)).replace("\\", "/")
    except ValueError:
        return str(pfad).replace("\\", "/")


def _lies(pfad: Path) -> str:
    return pfad.read_text(encoding="utf-8")


def _cli_tabelle(text: str) -> dict[str, tuple[set[str], int]]:
    eintraege: dict[str, tuple[set[str], int]] = {}
    for nummer, zeile in enumerate(text.splitlines(), 1):
        treffer = TABELLE.match(zeile)
        if treffer is None:
            continue
        befehl = treffer.group(1).strip()
        if befehl and befehl not in eintraege:
            eintraege[befehl] = (set(OPTION.findall(treffer.group(2))), nummer)
    return eintraege


def _parser_optionen(parser: argparse.ArgumentParser) -> set[str]:
    return {
        option
        for action in parser._actions
        for option in action.option_strings
        if option not in {"-h", "--help"}
    }


def _parser_befehle(
    parser: argparse.ArgumentParser,
) -> dict[str, argparse.ArgumentParser]:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    return {}


def sammle_cli_quellen(pfad: Path) -> tuple[dict[str, int], dict[str, int]]:
    """Liefert Zeilennummern für Befehle und Optionen aus dem CLI-Modul."""
    befehle: dict[str, int] = {}
    optionen: dict[str, int] = {}
    try:
        baum = ast.parse(_lies(pfad))
    except (OSError, SyntaxError):
        return befehle, optionen
    for knoten in ast.walk(baum):
        if not isinstance(knoten, ast.Call):
            continue
        if not isinstance(knoten.func, ast.Attribute):
            continue
        if knoten.func.attr == "add_parser" and knoten.args:
            wert = knoten.args[0]
            if isinstance(wert, ast.Constant) and isinstance(wert.value, str):
                befehle.setdefault(wert.value, knoten.lineno)
        if knoten.func.attr == "add_argument":
            for argument in knoten.args:
                if (isinstance(argument, ast.Constant)
                        and isinstance(argument.value, str)
                        and argument.value.startswith("-")):
                    optionen.setdefault(argument.value, knoten.lineno)
    return befehle, optionen


def pruefe_cli(
    parser: argparse.ArgumentParser,
    text: str,
    pfad: str = "docs/CLI-REFERENZ.md",
    quellen: tuple[dict[str, int], dict[str, int]] | None = None,
) -> list[str]:
    befehle = _parser_befehle(parser)
    global_optionen = _parser_optionen(parser)
    tabelle = _cli_tabelle(text)
    befehlszeilen = quellen[0] if quellen else {}
    befund: list[str] = []

    global_treffer = tabelle.pop("(global)", None)
    if global_treffer is None:
        befund.append(f"{pfad}:1: globaler Eintrag `(global)` fehlt")
    else:
        dokumentiert, zeile = global_treffer
        for option in sorted(global_optionen - dokumentiert):
            befund.append(f"{pfad}:{zeile}: globaler Schalter `{option}` fehlt")
        for option in sorted(dokumentiert - global_optionen):
            befund.append(f"{pfad}:{zeile}: globaler Schalter `{option}` ist unbekannt")

    for name, unterparser in befehle.items():
        if name not in tabelle:
            zeile = befehlszeilen.get(name, 1)
            befund.append(f"{pfad}:{zeile}: CLI-Befehl `{name}` fehlt")
            continue
        dokumentiert, zeile = tabelle[name]
        ist = _parser_optionen(unterparser)
        for option in sorted(ist - dokumentiert):
            befund.append(
                f"{pfad}:{zeile}: Option `{option}` fehlt beim Befehl `{name}`"
            )
        for option in sorted(dokumentiert - ist):
            befund.append(
                f"{pfad}:{zeile}: Option `{option}` ist beim Befehl `{name}` unbekannt"
            )

    for name, (_, zeile) in tabelle.items():
        if name != "(global)" and name not in befehle:
            befund.append(f"{pfad}:{zeile}: unbekannter CLI-Befehl `{name}`")
    return befund


def _befehlsoptionen(
    parser: argparse.ArgumentParser, command: str
) -> set[str]:
    befehle = _parser_befehle(parser)
    unterparser = befehle.get(command)
    if unterparser is None:
        return set()
    return _parser_optionen(unterparser) | _parser_optionen(parser)


def pruefe_cli_aufrufe(
    parser: argparse.ArgumentParser,
    text: str,
    pfad: str = "README.md",
) -> list[str]:
    """Prüft ``python -m orakel ...``-Beispiele in Codeblöcken."""
    befund: list[str] = []
    befehle = _parser_befehle(parser)
    im_block = False
    for nummer, zeile in enumerate(text.splitlines(), 1):
        if zeile.strip().startswith("```"):
            im_block = not im_block
            continue
        if not im_block or "python" not in zeile or "-m orakel" not in zeile:
            continue
        treffer = AUFRUF.search(zeile)
        if treffer is None:
            continue
        rest = treffer.group("rest").split("#", 1)[0]
        try:
            teile = shlex.split(rest)
        except ValueError:
            continue
        befehl = ""
        i = 0
        while i < len(teile):
            teil = teile[i]
            if teil == "--config":
                i += 2
                continue
            if teil.startswith("-"):
                i += 1
                continue
            befehl = teil
            i += 1
            break
        if not befehl:
            continue
        if befehl not in befehle:
            befund.append(f"{pfad}:{nummer}: unbekannter CLI-Befehl `{befehl}`")
            continue
        erlaubt = _befehlsoptionen(parser, befehl)
        for teil in teile[i:]:
            if not teil.startswith("-"):
                continue
            option = teil.split("=", 1)[0]
            if option in {"-h", "--help"}:
                continue
            if option.startswith("--") or option == "-v":
                if option not in erlaubt:
                    befund.append(
                        f"{pfad}:{nummer}: Option `{option}` ist beim Befehl "
                        f"`{befehl}` unbekannt"
                    )
    return befund


def _konstante(wert: ast.expr, konstanten: dict[str, str]) -> str | None:
    if isinstance(wert, ast.Constant) and isinstance(wert.value, str):
        return wert.value
    if isinstance(wert, ast.Name):
        return konstanten.get(wert.id)
    return None


def sammle_routen(root: Path) -> dict[tuple[str, str], tuple[str, int]]:
    """Liest die fachlichen Routen aus den FastAPI-Dekoratoren."""
    quellen = [root / "orakel" / "web.py", root / "orakel" / "transport.py"]
    baeume: list[tuple[Path, ast.Module]] = []
    konstanten: dict[str, str] = {}
    for pfad in quellen:
        try:
            baum = ast.parse(_lies(pfad))
        except (OSError, SyntaxError):
            continue
        baeume.append((pfad, baum))
        for knoten in ast.walk(baum):
            if isinstance(knoten, (ast.Assign, ast.AnnAssign)):
                ziele = knoten.targets if isinstance(knoten, ast.Assign) else [knoten.target]
                if isinstance(knoten.value, ast.Constant) and isinstance(knoten.value.value, str):
                    for ziel in ziele:
                        if isinstance(ziel, ast.Name):
                            konstanten[ziel.id] = knoten.value.value
    routen: dict[tuple[str, str], tuple[str, int]] = {}
    for pfad, baum in baeume:
        for knoten in ast.walk(baum):
            if not isinstance(knoten, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dekorator in knoten.decorator_list:
                if not isinstance(dekorator, ast.Call):
                    continue
                if not isinstance(dekorator.func, ast.Attribute):
                    continue
                methode = dekorator.func.attr.upper()
                if methode not in METHODEN or not dekorator.args:
                    continue
                route = _konstante(dekorator.args[0], konstanten)
                if route is None or route in RAHMEN_PFADE or route.startswith("/static"):
                    continue
                routen.setdefault((methode, route), (_rel(pfad), dekorator.lineno))
    return routen


def pruefe_routen(
    ist: dict[tuple[str, str], tuple[str, int]],
    text: str,
    pfad: str = "docs/WEB-ROUTEN.md",
) -> list[str]:
    dokumentiert: dict[tuple[str, str], int] = {}
    befund: list[str] = []
    for nummer, zeile in enumerate(text.splitlines(), 1):
        treffer = ROUTE.match(zeile)
        if treffer is None:
            continue
        schluessel = (treffer.group("methode"), treffer.group("pfad").strip())
        if schluessel in dokumentiert:
            befund.append(f"{pfad}:{nummer}: Route `{schluessel[0]} {schluessel[1]}` doppelt")
            continue
        dokumentiert[schluessel] = nummer
    for schluessel, (quelle, zeile) in ist.items():
        if schluessel not in dokumentiert:
            befund.append(
                f"{quelle}:{zeile}: Route `{schluessel[0]} {schluessel[1]}` fehlt in {pfad}"
            )
    for schluessel, nummer in dokumentiert.items():
        if schluessel not in ist:
            befund.append(
                f"{pfad}:{nummer}: Route `{schluessel[0]} {schluessel[1]}` ist im Code unbekannt"
            )
    return befund


def _env_in_python(pfad: Path) -> dict[str, tuple[str, int]]:
    try:
        baum = ast.parse(_lies(pfad))
    except (OSError, SyntaxError):
        return {}
    konstanten: dict[str, str] = {}
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Assign):
            if (isinstance(knoten.value, ast.Constant)
                    and isinstance(knoten.value.value, str)
                    and ENV_MUSTER.fullmatch(knoten.value.value)):
                for ziel in knoten.targets:
                    if isinstance(ziel, ast.Name):
                        konstanten[ziel.id] = knoten.value.value
    gefunden: dict[str, tuple[str, int]] = {}

    def eintragen(wert: ast.expr | None) -> None:
        name: str | None = None
        if isinstance(wert, ast.Constant) and isinstance(wert.value, str):
            name = wert.value
        elif isinstance(wert, ast.Name):
            name = konstanten.get(wert.id)
        if name and ENV_MUSTER.fullmatch(name):
            gefunden.setdefault(name, (_rel(pfad), getattr(wert, "lineno", 1)))

    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.Call) and isinstance(knoten.func, ast.Attribute):
            if knoten.func.attr in {"get", "getenv"} and knoten.args:
                wert = knoten.func.value
                if ((isinstance(wert, ast.Attribute) and wert.attr == "environ")
                        or (isinstance(wert, ast.Name) and wert.id == "os")):
                    eintragen(knoten.args[0])
        if isinstance(knoten, ast.Subscript):
            wert = knoten.value
            if ((isinstance(wert, ast.Attribute) and wert.attr == "environ")
                    or (isinstance(wert, ast.Name) and wert.id == "environ")):
                eintragen(knoten.slice)
    return gefunden


def sammle_code_env(root: Path) -> dict[str, tuple[str, int]]:
    gefunden: dict[str, tuple[str, int]] = {}
    for pfad in sorted((root / "orakel").rglob("*.py")):
        for name, quelle in _env_in_python(pfad).items():
            gefunden.setdefault(name, quelle)
    for pfad in sorted((root / "scripts").rglob("*.py")):
        for name, quelle in _env_in_python(pfad).items():
            gefunden.setdefault(name, quelle)

    nicht_python = [
        root / "docker-entrypoint.sh",
        root / "docker-compose.yml",
        root / "Dockerfile",
        *sorted((root / "deploy").glob("*")),
        *sorted((root / ".github" / "workflows").glob("*.yml")),
        *sorted((root / "scripts").glob("*.sh")),
    ]
    for pfad in nicht_python:
        if not pfad.is_file():
            continue
        try:
            text = _lies(pfad)
        except OSError:
            continue
        for nummer, zeile in enumerate(text.splitlines(), 1):
            for name in ENV_MUSTER.findall(zeile):
                gefunden.setdefault(name, (_rel(pfad), nummer))
    return gefunden


def sammle_doku_env(root: Path) -> dict[str, tuple[str, int]]:
    gefunden: dict[str, tuple[str, int]] = {}
    dateien = [root / "README.md", *sorted((root / "docs").rglob("*.md"))]
    for pfad in dateien:
        try:
            text = _lies(pfad)
        except OSError:
            continue
        for nummer, zeile in enumerate(text.splitlines(), 1):
            for name in ENV_MUSTER.findall(zeile):
                gefunden.setdefault(name, (_rel(pfad), nummer))
    return gefunden


def _nur_historisch(zeile: str) -> bool:
    text = zeile.lower()
    return any(wort in text for wort in ("altlast", "gibt es nicht mehr", "früher", "entfernt"))


def pruefe_env(
    code: dict[str, tuple[str, int]],
    doku: dict[str, tuple[str, int]],
    dokument: Path | None = None,
) -> list[str]:
    befund: list[str] = []
    for name in sorted(set(code) - set(doku)):
        quelle, zeile = code[name]
        befund.append(
            f"{quelle}:{zeile}: Umgebungsvariable `{name}` fehlt in der Doku"
        )
    for name in sorted(set(doku) - set(code)):
        quelle, zeile = doku[name]
        if _nur_historisch(_zeile_aus_datei(quelle, zeile)):
            continue
        befund.append(
            f"{quelle}:{zeile}: Umgebungsvariable `{name}` ist im Code unbekannt"
        )
    if dokument is not None and dokument.is_file():
        text = _lies(dokument)
        for name in sorted(code):
            if not re.search(rf"`{re.escape(name)}`", text):
                befund.append(
                    f"{_rel(dokument)}:1: Umgebungsvariable `{name}` fehlt in der Tabelle"
                )
    return befund


def _zeile_aus_datei(rel: str, nummer: int) -> str:
    try:
        return _lies(WURZEL / rel).splitlines()[nummer - 1]
    except (OSError, IndexError):
        return ""


def _zahlwert(label: str, wert: str) -> int | float | tuple[int, ...] | None:
    art = ZAHLEN[label]
    zahlen = re.findall(r"\d[\d.]*(?:,\d+)?", wert)
    if art == "prozent":
        if not zahlen:
            return None
        return float(zahlen[0].replace(".", "").replace(",", "."))
    if art == "paar":
        if len(zahlen) < 2:
            return None
        return (int(zahlen[0].replace(".", "")), int(zahlen[1].replace(".", "")))
    if not zahlen:
        return None
    return int(zahlen[0].replace(".", ""))


def _tabellen_zahlen(text: str) -> dict[str, tuple[int | float | tuple[int, ...], int]]:
    werte: dict[str, tuple[int | float | tuple[int, ...], int]] = {}
    for nummer, zeile in enumerate(text.splitlines(), 1):
        treffer = TABELLE_ALLGEMEIN.match(zeile)
        if treffer is None:
            continue
        label, wert = treffer.group(1).strip(), treffer.group(2)
        if label.startswith("`") and label.endswith("`"):
            label = label[1:-1].strip()
        if label in ZAHLEN and label not in werte:
            zahl = _zahlwert(label, wert)
            if zahl is not None:
                werte[label] = (zahl, nummer)
    return werte


def pruefe_zahlen(
    dossier: str,
    readme: str,
    dossier_pfad: str = "docs/REVIEW-DOSSIER.md",
    readme_pfad: str = "README.md",
) -> list[str]:
    soll = _tabellen_zahlen(dossier)
    ist = _tabellen_zahlen(readme)
    befund: list[str] = []
    for label in ZAHLEN:
        if label not in soll:
            befund.append(f"{dossier_pfad}:1: Kennzahl `{label}` fehlt im Dossier")
            continue
        if label not in ist:
            befund.append(f"{readme_pfad}:1: Kennzahl `{label}` fehlt in README.md")
            continue
        soll_wert, _ = soll[label]
        ist_wert, zeile = ist[label]
        if soll_wert != ist_wert:
            befund.append(
                f"{readme_pfad}:{zeile}: `{label}` ist {ist_wert}, im Dossier {soll_wert}"
            )
    return befund


def pruefe(root: Path = WURZEL) -> list[str]:
    befund: list[str] = []
    for pfad in (README, CLI_DOKU, ROUTEN_DOKU, DOSSIER):
        if not pfad.is_file():
            befund.append(f"{_rel(pfad)}:1: Datei fehlt")
    if befund:
        return befund
    parser = baue_parser()
    cli_quellen = sammle_cli_quellen(root / "orakel" / "__main__.py")
    befund += pruefe_cli(parser, _lies(CLI_DOKU), _rel(CLI_DOKU), cli_quellen)
    befund += pruefe_cli_aufrufe(parser, _lies(README), _rel(README))
    befund += pruefe_routen(sammle_routen(root), _lies(ROUTEN_DOKU), _rel(ROUTEN_DOKU))
    befund += pruefe_env(
        sammle_code_env(root),
        sammle_doku_env(root),
        UMGEBUNG_DOKU,
    )
    befund += pruefe_zahlen(_lies(DOSSIER), _lies(README))
    return befund


def negativtest() -> int:
    """Prüft alle vier Prüfungen mit absichtlich falschen Doku-Daten."""
    parser = argparse.ArgumentParser(prog="orakel")
    unter = parser.add_subparsers(dest="befehl", required=True)
    daten = unter.add_parser("daten")
    daten.add_argument("--csv")
    daten.add_argument("--kerzen")
    daten.set_defaults(func=lambda _args: 0)

    cli = "\n".join([
        "| `(global)` | – |",
        "| `daten` | `--csv`, `--neu` |",
        "| `gibt-es-nicht` | – |",
    ])
    cli_fehler = pruefe_cli(parser, cli, "test-cli.md")

    routen = {
        ("GET", "/api/health"): ("orakel/web.py", 3),
        ("POST", "/api/neu"): ("orakel/web.py", 4),
    }
    routen_doku = "\n".join([
        "| `GET` | `/api/health` |",
        "| `DELETE` | `/api/alt` |",
    ])
    routen_fehler = pruefe_routen(routen, routen_doku, "test-routen.md")

    env_fehler = pruefe_env(
        {"ORAKEL_A": ("orakel/a.py", 1), "ORAKEL_B": ("orakel/b.py", 2)},
        {"ORAKEL_A": ("test.md", 1), "ORAKEL_ALT": ("test.md", 2)},
    )

    zahlen_fehler = pruefe_zahlen(
        "| Tests | **10 bestanden** |\n| Python-Zeilen | 100 |",
        "| Tests | **11 bestanden** |\n| Python-Zeilen | 100 |",
        "test-dossier.md",
        "test-readme.md",
    )

    erwartet = [
        any("--kerzen" in befund for befund in cli_fehler),
        any("gibt-es-nicht" in befund for befund in cli_fehler),
        any("/api/neu" in befund for befund in routen_fehler),
        any("/api/alt" in befund for befund in routen_fehler),
        any("ORAKEL_B" in befund for befund in env_fehler),
        any("ORAKEL_ALT" in befund for befund in env_fehler),
        any("Tests" in befund for befund in zahlen_fehler),
    ]
    if not all(erwartet):
        print(
            "Drift-Negativtest FEHLGESCHLAGEN: mindestens eine erwartete "
            "Abweichung wurde nicht gefunden.",
            file=sys.stderr,
        )
        return 1
    print(
        "Drift-Negativtest OK: fehlende Option, unbekannter Befehl, fehlende "
        "und unbekannte Route, fehlende und unbekannte Umgebungsvariable sowie "
        "abweichende README-Zahl erkannt."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--negativtest",
        action="store_true",
        help="Prüft die Prüfung mit absichtlich falschen Doku-Daten",
    )
    args = parser.parse_args(argv)
    if args.negativtest:
        return negativtest()
    befund = pruefe()
    for eintrag in befund:
        print(eintrag, file=sys.stderr)
    if befund:
        print(f"Doku-Drift: {len(befund)} Befund(e)", file=sys.stderr)
        return 1
    print("Doku-Drift OK: CLI, API-Routen, Umgebungsvariablen und Zahlen stimmen überein.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
