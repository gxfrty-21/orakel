from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

PFAD = Path(__file__).resolve().parents[1] / "scripts" / "pruefe_abhaengigkeiten.py"
_spezifikation = importlib.util.spec_from_file_location("pruefe_abhaengigkeiten", PFAD)
modul = importlib.util.module_from_spec(_spezifikation)
assert _spezifikation.loader is not None
_spezifikation.loader.exec_module(modul)


def test_sauberer_lauf_ist_exit_null(capsys, monkeypatch):
    monkeypatch.setattr(modul.importlib.util, "find_spec", lambda _name: object())
    gesehen = []

    def lauf(befehl, check):
        gesehen.append((befehl, check))
        return SimpleNamespace(returncode=0)

    assert modul.pruefe_umgebung(lauf) == 0
    assert "keine bekannten Sicherheitslücken" in capsys.readouterr().out
    assert gesehen and gesehen[0][1] is False


def test_fund_ist_exit_eins(capsys, monkeypatch):
    monkeypatch.setattr(modul.importlib.util, "find_spec", lambda _name: object())

    assert modul.pruefe_umgebung(lambda _befehl, check: SimpleNamespace(returncode=1)) == 1
    fehler = capsys.readouterr().err
    assert "mindestens ein Fund" in fehler
    assert "Keine automatische Änderung" in fehler


def test_werkzeugfehler_ist_exit_zwei(capsys, monkeypatch):
    monkeypatch.setattr(modul.importlib.util, "find_spec", lambda _name: object())

    assert modul.pruefe_umgebung(lambda _befehl, check: SimpleNamespace(returncode=2)) == 2
    assert "Exit-Code 2" in capsys.readouterr().err


def test_fehlendes_werkzeug_ist_exit_zwei(capsys, monkeypatch):
    monkeypatch.setattr(modul.importlib.util, "find_spec", lambda _name: None)

    assert modul.pruefe_umgebung() == 2
    fehler = capsys.readouterr().err
    assert "pip-audit fehlt" in fehler
    assert modul.PIP_AUDIT_VERSION in fehler
