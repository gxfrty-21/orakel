from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

PFAD = Path(__file__).resolve().parents[1] / "scripts" / "pruefe_doku_drift.py"
_spezifikation = importlib.util.spec_from_file_location("pruefe_doku_drift", PFAD)
modul = importlib.util.module_from_spec(_spezifikation)
assert _spezifikation.loader is not None
_spezifikation.loader.exec_module(modul)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="orakel")
    parser.add_argument("--config")
    unter = parser.add_subparsers(dest="befehl", required=True)
    daten = unter.add_parser("daten")
    daten.add_argument("--csv")
    daten.add_argument("--kerzen")
    daten.set_defaults(func=lambda _args: 0)
    return parser


def _cli_tabelle() -> str:
    return "\n".join([
        "| `(global)` | `--config` |",
        "| `daten` | `--csv` |",
        "| `fehlt` | – |",
    ])


def _zahlen_tabelle(tests: int) -> str:
    return "\n".join([
        "| Kennzahl | Wert |",
        "|---|---|",
        f"| Tests | **{tests} bestanden** |",
        "| Python-Zeilen | 100 |",
        "| Statements gesamt (`orakel/` + `scripts/`) | 200 |",
        "| Coverage gesamt (Linux/CI) | **80,00 %** |",
        "| Coverage gesamt (Windows/lokal) | **80,10 %** |",
        "| Coverage der vier Kernmodule zusammen | **93,00 %** |",
        "| Versionierte Dateien (Mess-Commit) | 10 |",
        "| Python-Dateien | 5 |",
        "| Testdateien | 2 |",
        "| JavaScript-Dateien (`.js`) / ES-Module (`.mjs`) | 3 / 1 |",
    ])


def test_negativtest_erkennt_jede_drift(capsys):
    assert modul.negativtest() == 0
    ausgabe = capsys.readouterr().out
    assert "Drift-Negativtest OK" in ausgabe


def test_cli_drift_nennt_datei_und_zeile():
    befunde = modul.pruefe_cli(_parser(), _cli_tabelle(), "test-cli.md")

    assert any("test-cli.md:2" in befund and "`--kerzen`" in befund
               for befund in befunde)
    assert any("test-cli.md:3" in befund and "`fehlt`" in befund
               for befund in befunde)


def test_cli_aufruf_mit_unbekannter_option_wird_erkannt():
    text = (
        "```bash\n"
        "python -m orakel daten --csv x --unbekannt\n"
        "python -m orakel fehlt\n"
        "```\n"
    )

    befunde = modul.pruefe_cli_aufrufe(_parser(), text, "test-readme.md")

    assert any("test-readme.md:2" in befund and "`--unbekannt`" in befund
               for befund in befunde)
    assert any("test-readme.md:3" in befund and "`fehlt`" in befund
               for befund in befunde)


def test_routen_drift_nennt_datei_und_zeile():
    ist = {
        ("GET", "/api/health"): ("orakel/web.py", 3),
        ("POST", "/api/neu"): ("orakel/web.py", 4),
    }
    doku = "\n".join([
        "| `GET` | `/api/health` |",
        "| `DELETE` | `/api/alt` |",
    ])

    befunde = modul.pruefe_routen(ist, doku, "test-routen.md")

    assert any("orakel/web.py:4" in befund and "/api/neu" in befund
               for befund in befunde)
    assert any("test-routen.md:2" in befund and "/api/alt" in befund
               for befund in befunde)


def test_env_drift_nennt_fehlende_und_unbekannte_variable():
    befunde = modul.pruefe_env(
        {"ORAKEL_A": ("orakel/a.py", 1), "ORAKEL_B": ("orakel/b.py", 2)},
        {"ORAKEL_A": ("README.md", 1), "ORAKEL_ALT": ("README.md", 2)},
    )

    assert any("ORAKEL_B" in befund and "orakel/b.py:2" in befund
               for befund in befunde)
    assert any("ORAKEL_ALT" in befund and "README.md:2" in befund
               for befund in befunde)


def test_zahlen_drift_nennt_readme_zeile():
    befunde = modul.pruefe_zahlen(
        _zahlen_tabelle(10),
        _zahlen_tabelle(11),
        "dossier.md",
        "README.md",
    )

    assert len(befunde) == 1
    assert "README.md:3" in befunde[0]
    assert "10" in befunde[0] and "11" in befunde[0]


def test_echte_doku_ist_ohne_drift():
    assert modul.pruefe() == []
