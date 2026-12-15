"""Prüft, dass Studien-Grenzen nur in der Tempdatei landen.

``h1_config`` baut für die H1-Studien eine temporäre Konfiguration. Die
Paper-Sperre und ``config.toml`` dürfen dabei unverändert bleiben. Diese
Zusage ist sicherheitsrelevant und wird hier festgehalten.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from level_reentry_pruefung import h1_config  # noqa: E402

from orakel.config import load_config  # noqa: E402

CONFIG = ROOT / "config.toml"


def _fingerabdruck(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def test_studienwerte_landen_in_der_tempdatei() -> None:
    vorher = _fingerabdruck(CONFIG)
    cfg = h1_config(str(CONFIG), positionsdeckel_pct=100, risiko_pct=100)
    assert cfg["risiko"]["max_position_pct"] == 100.0
    assert cfg["risiko"]["risk_per_trade_pct"] == 100.0
    assert cfg["paper"]["order_freigabe"] is False
    assert cfg.richter_zeitrahmen == "H1"
    assert _fingerabdruck(CONFIG) == vorher


def test_ohne_studienwerte_gelten_die_dateiwerte() -> None:
    datei = load_config(CONFIG)
    cfg = h1_config(str(CONFIG))
    assert cfg["risiko"]["max_position_pct"] == float(datei["risiko"]["max_position_pct"])
    assert cfg["risiko"]["risk_per_trade_pct"] == float(
        datei["risiko"]["risk_per_trade_pct"]
    )
    assert cfg["paper"]["order_freigabe"] is False


def test_fehlende_risikolinie_bricht_ab(tmp_path: Path) -> None:
    text = CONFIG.read_text(encoding="utf-8")
    zeilen = [
        zeile for zeile in text.splitlines()
        if not zeile.startswith("risk_per_trade_pct")
    ]
    ziel = tmp_path / "ohne_risiko.toml"
    ziel.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        h1_config(str(ziel), risiko_pct=50)
