"""Fokussierte Tests fuer scripts/of_setup_haeufigkeit.py.

Abgedeckt sind OF-1-Level/Sweep, ATR-Referenz, LVN-Zonen inklusive
Gleichstand, positiver Mindestfelder und 200-Felder-Grenze, OF-2-Setup-
Bedingungen, der strikte Entwicklungsleser mit O-pre-Rohtextsperre und
Holdout-Stopp, die Machbarkeitsstatistik sowie ein Integrationslauf auf den
echten 559 Symbolen in ein temporaeres Verzeichnis.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import of_setup_haeufigkeit as of  # noqa: E402
from orakel.kern.strategies import atr as referenz_atr  # noqa: E402


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _schreibe_gz(pfad: Path, zeilen: list[list[str]], kopf: tuple[str, ...] | None = None) -> None:
    with gzip.open(pfad, "wt", encoding="utf-8", newline="") as datei:
        schreiber = csv.writer(datei, lineterminator="\n")
        schreiber.writerow(kopf or of.SPALTEN)
        schreiber.writerows(zeilen)


def _zeile(ts: str, *, open_: float = 100.0, high: float = 101.0,
           low: float = 99.0, close: float = 100.5, volume: float = 10.0) -> list[str]:
    return [ts, str(open_), str(high), str(low), str(close), str(volume), "100", "0", "0"]


# ---------------------------------------------------------------------------
# OF-1

def test_of1_maske_nutzt_nur_level_strikt_vor_i() -> None:
    low = np.array([10.0, 10.0, 9.0, 11.0, 8.0])
    close = np.array([10.0, 10.5, 10.5, 12.0, 9.5])
    maske = of.of1_setup_maske(low, close, 2)
    # i=2: Level min(low[0:2])=10, low[2]=9<10, close[2]=10.5>10.
    # i=3: Level min(low[1:3])=9, low[3]=11 nicht darunter.
    # i=4: Level min(low[2:4])=9, low[4]=8<9, close[4]=9.5>9.
    assert maske.tolist() == [False, False, True, False, True]
    assert of.zaehle_of1_setups(low, close, 2) == 2


def test_of1_strikte_ungleichungen_und_zu_kurze_reihe() -> None:
    # Gleichheit bei low == Level oder close == Level ist kein Setup.
    low = np.array([5.0, 5.0, 4.0, 4.0])
    close = np.array([5.0, 5.0, 5.0, 6.0])
    maske = of.of1_setup_maske(low, close, 1)
    # i=1: low1=5 nicht < level low0=5.
    # i=2: low2=4<level low1=5, aber close2=5 nicht > 5.
    # i=3: low3=4 nicht < level low2=4.
    assert not maske.any()
    assert of.zaehle_of1_setups(np.array([1.0, 0.5, 0.6]), np.array([1.0, 1.2, 1.2]), 1) == 1
    assert of.zaehle_of1_setups(np.array([1.0, 2.0]), np.array([1.0, 2.0]), 2) == 0
    with pytest.raises(ValueError, match="L muss"):
        of.of1_setup_maske(low, close, 0)


# ---------------------------------------------------------------------------
# ATR und LVN

def test_atr14_entspricht_orakel_referenz() -> None:
    rng = np.random.default_rng(3)
    n = 80
    close = 100.0 + np.cumsum(rng.normal(0.0, 0.8, size=n))
    high = close + rng.uniform(0.1, 1.5, size=n)
    low = close - rng.uniform(0.1, 1.5, size=n)
    open_ = close + rng.normal(0.0, 0.2, size=n)
    high = np.maximum.reduce([high, open_, close])
    low = np.minimum.reduce([low, open_, close])
    erwartet = referenz_atr(
        pd.DataFrame({"high": high, "low": low, "close": close}), 14
    ).to_numpy(dtype=float)
    ist = of.atr14(high, low, close)
    np.testing.assert_array_equal(ist, erwartet)
    assert np.isnan(ist[:13]).all()
    assert np.isfinite(ist[13:]).all()


def test_lvn_zone_gleichstand_positives_mindestfeld_und_grenzen() -> None:
    # N=2, Ziel i=2, Breite w = 0,75 * ATR[1] = 1,0 bei ATR[1] = 1/0,75.
    high = np.array([101.0, 102.0, 100.5])
    low = np.array([100.0, 100.0, 100.0])
    volume = np.array([2.0, 2.0, 10.0])
    atr = np.array([np.nan, 1.0 / 0.75, 1.0])
    # Beide Profilkerzen verteilen je 2/2 auf die Felder [100,101] und [101,102]
    # (letzteres clamp bei bester Feldindex 1): Histogramm [2,2], Gleichstand
    # gewinnt das tiefere Feld 0 -> Zone [100,101].
    direkt = of.lvn_zone_direkt(high, low, volume, atr, 2, 2, 0.75)
    assert direkt is not None
    assert direkt == pytest.approx((100.0, 101.0))
    zu, zo, ok = of.lvn_zone_vektorisiert(high, low, volume, atr, np.array([2]), 2, 0.75)
    assert ok.tolist() == [True]
    assert zu[0] == pytest.approx(100.0) and zo[0] == pytest.approx(101.0)

    # Feld 0 bleibt unberuehrt (Volumen 0), Feld 1 positiv -> schwaechstes
    # positives Feld ist Feld 1, Zone [101,102].
    volume2 = np.array([0.0, 5.0, 10.0])
    high2 = np.array([101.0, 102.0, 100.5])
    low2 = np.array([100.0, 101.0, 100.0])
    direkt2 = of.lvn_zone_direkt(high2, low2, volume2, atr, 2, 2, 0.75)
    assert direkt2 is not None
    assert direkt2 == pytest.approx((101.0, 102.0))
    zu2, zo2, ok2 = of.lvn_zone_vektorisiert(high2, low2, volume2, atr, np.array([2]), 2, 0.75)
    assert ok2.tolist() == [True]
    assert zu2[0] == pytest.approx(101.0) and zo2[0] == pytest.approx(102.0)

    # Kein positives Feld, Bereich <= 0, ungueltige Profilkerze oder ATR: keine Zone.
    high_kaputt = high.copy()
    high_kaputt[0] = np.nan
    assert of.lvn_zone_direkt(high_kaputt, low, volume, atr, 2, 2) is None
    _, _, ok_kaputt = of.lvn_zone_vektorisiert(
        high_kaputt, low, volume, atr, np.array([2]), 2
    )
    assert not ok_kaputt.any()
    assert of.lvn_zone_direkt(high, low, np.zeros(3), atr, 2, 2) is None
    zu3, zo3, ok3 = of.lvn_zone_vektorisiert(high, low, np.zeros(3), atr, np.array([2]), 2)
    assert not ok3.any() and np.isnan(zu3).all() and np.isnan(zo3).all()
    flach_h = np.full(3, 100.0)
    flach_l = np.full(3, 100.0)
    assert of.lvn_zone_direkt(flach_h, flach_l, volume, atr, 2, 2) is None
    _, _, ok_flach = of.lvn_zone_vektorisiert(flach_h, flach_l, volume, atr, np.array([2]), 2)
    assert not ok_flach.any()
    atr_kaputt = atr.copy()
    atr_kaputt[1] = np.nan
    assert of.lvn_zone_direkt(high, low, volume, atr_kaputt, 2, 2) is None
    _, _, ok_atr = of.lvn_zone_vektorisiert(high, low, volume, atr_kaputt, np.array([2]), 2)
    assert not ok_atr.any()
    atr_null = atr.copy()
    atr_null[1] = 0.0
    assert of.lvn_zone_direkt(high, low, volume, atr_null, 2, 2) is None
    _, _, ok_null = of.lvn_zone_vektorisiert(high, low, volume, atr_null, np.array([2]), 2)
    assert not ok_null.any()


def test_lvn_zone_200_felder_grenze_wie_referenz() -> None:
    n = 10
    rng = np.random.default_rng(5)
    close = 100.0 + np.cumsum(rng.normal(0.0, 1.0, size=n))
    high = close + rng.uniform(0.5, 2.0, size=n)
    low = close - rng.uniform(0.5, 2.0, size=n)
    volume = rng.integers(1, 100, size=n).astype(float)
    atr = np.full(n, 0.01)  # winzige Breite -> mehr als 200 Felder, Kappung auf 200
    i = 8
    N = 5
    direkt = of.lvn_zone_direkt(high, low, volume, atr, i, N, 0.75)
    zu, zo, ok = of.lvn_zone_vektorisiert(high, low, volume, atr, np.array([i]), N, 0.75)
    assert ok.tolist() == [True]
    assert direkt is not None
    erwartete_breite = (float(np.max(high[i - N:i])) - float(np.min(low[i - N:i]))) / 200.0
    assert zo[0] - zu[0] == pytest.approx(erwartete_breite, rel=1e-12, abs=0.0)
    assert (zu[0], zo[0]) == pytest.approx(direkt, rel=1e-12, abs=0.0)


def test_lvn_vektorisiert_stimmt_mit_direkt_referenz_ueberein() -> None:
    rng = np.random.default_rng(17)
    n = 140
    close = 100.0 + np.cumsum(rng.normal(0.0, 0.7, size=n))
    high = close + rng.uniform(0.05, 1.2, size=n)
    low = close - rng.uniform(0.05, 1.2, size=n)
    volume = rng.integers(0, 200, size=n).astype(float)
    atr = of.atr14(high, low, close)
    gueltige_gesehen = 0
    for N in (5, 10, 20):
        idx = np.arange(N, n, dtype=int)
        zu, zo, ok = of.lvn_zone_vektorisiert(high, low, volume, atr, idx, N, 0.75)
        for k, i in enumerate(idx):
            direkt = of.lvn_zone_direkt(high, low, volume, atr, int(i), N, 0.75)
            if direkt is None:
                assert not bool(ok[k])
                assert math.isnan(float(zu[k])) and math.isnan(float(zo[k]))
            else:
                gueltige_gesehen += 1
                assert bool(ok[k])
                assert (float(zu[k]), float(zo[k])) == pytest.approx(direkt, rel=1e-12, abs=1e-12)
    assert gueltige_gesehen > 0


def test_lvn_zone_ist_kausal() -> None:
    rng = np.random.default_rng(23)
    n = 60
    close = 50.0 + np.cumsum(rng.normal(0.0, 0.5, size=n))
    high = close + rng.uniform(0.1, 0.8, size=n)
    low = close - rng.uniform(0.1, 0.8, size=n)
    volume = rng.integers(1, 100, size=n).astype(float)
    atr = of.atr14(high, low, close)
    i = 40
    N = 10
    zu1, zo1, ok1 = of.lvn_zone_vektorisiert(high, low, volume, atr, np.array([i]), N)
    assert bool(ok1[0])
    high2, low2, volume2 = high.copy(), low.copy(), volume.copy()
    high2[i + 1:] *= 3.0
    low2[i + 1:] *= 0.4
    volume2[i + 1:] *= 10.0
    atr2 = of.atr14(high2, low2, close)
    # ATR[i-1] und Profil vor i sind unveraendert; ATR[i] darf sich aendern.
    zu2, zo2, ok2 = of.lvn_zone_vektorisiert(high2, low2, volume2, atr2, np.array([i]), N)
    assert bool(ok2[0])
    assert float(zu1[0]) == pytest.approx(float(zu2[0]), rel=0.0, abs=0.0)
    assert float(zo1[0]) == pytest.approx(float(zo2[0]), rel=0.0, abs=0.0)


def _of2_referenz_maske(
    open_: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray,
    volume: np.ndarray, N: int, zone_atr: float = 0.75,
    wick_min: float = 0.20, puffer: float = 0.25,
) -> np.ndarray:
    atr = referenz_atr(
        pd.DataFrame({"high": high, "low": low, "close": close}), 14
    ).to_numpy(dtype=float)
    n = len(close)
    maske = np.zeros(n, dtype=bool)
    for i in range(max(N, 14), n):
        if not (np.isfinite(atr[i]) and atr[i] > 0 and np.isfinite(atr[i - 1]) and atr[i - 1] > 0):
            continue
        zone = of.lvn_zone_direkt(high, low, volume, atr, i, N, zone_atr)
        if zone is None:
            continue
        zu, zo = zone
        spanne = max(float(high[i] - low[i]), 1e-12)
        wick = (min(float(open_[i]), float(close[i])) - float(low[i])) / spanne
        if (
            close[i - 1] > zo
            and low[i] <= zo
            and high[i] >= zu
            and wick >= wick_min
            and zu <= close[i] <= zo + puffer * atr[i]
        ):
            maske[i] = True
    return maske


def test_of2_setup_bedingungen_und_referenzvergleich() -> None:
    # 20 Basiskerzen mit konstantem Bereich [99,101], ATR(14)=2, Breite=1,5.
    # Letzte 4 Profilkerzen: Histogramm [20,20] -> LVN-Zone [99,100.5].
    n = 21
    open_ = np.full(n, 100.5)
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    close = np.full(n, 100.8)
    volume = np.full(n, 10.0)
    # Signal-Kerze i=20: Ankunft von oben, Beruehrung, unterer Docht 0,4/0,7,
    # Rueckkehr in die Zone.
    open_[20], high[20], low[20], close[20] = 100.3, 100.5, 99.8, 100.2
    volume[20] = 20.0
    maske = of.of2_setup_maske(open_, high, low, close, volume, 4)
    referenz = _of2_referenz_maske(open_, high, low, close, volume, 4)
    assert bool(maske[20]) is True
    assert maske.tolist() == referenz.tolist()
    assert of.zaehle_of2_setups(open_, high, low, close, volume, 4) == int(referenz.sum())

    # Kein Durchlauf: close < zone_unten, trotz ausreichendem unterem Docht.
    o2, h2, l2, c2, v2 = open_.copy(), high.copy(), low.copy(), close.copy(), volume.copy()
    o2[20], h2[20], l2[20], c2[20] = 98.8, 100.0, 98.2, 98.9
    maske_durchlauf = of.of2_setup_maske(o2, h2, l2, c2, v2, 4)
    assert not bool(maske_durchlauf[20])
    assert maske_durchlauf.tolist() == _of2_referenz_maske(o2, h2, l2, c2, v2, 4).tolist()

    # Zu kleiner unterer Docht (0,125) verhindert das Setup.
    o3, h3, l3, c3, v3 = open_.copy(), high.copy(), low.copy(), close.copy(), volume.copy()
    o3[20], h3[20], l3[20], c3[20] = 100.0, 101.4, 99.8, 100.4
    maske_docht = of.of2_setup_maske(o3, h3, l3, c3, v3, 4)
    assert not bool(maske_docht[20])
    assert maske_docht.tolist() == _of2_referenz_maske(o3, h3, l3, c3, v3, 4).tolist()

    # Ankunft von oben verletzt: close[i-1] <= zone_oben (Profil/Zone unveraendert).
    o4, h4, l4, c4, v4 = open_.copy(), high.copy(), low.copy(), close.copy(), volume.copy()
    c4[19] = 100.0  # letzte Profilkerze bleibt OHLC-konsistent, high=101, low=99
    maske_ankunft = of.of2_setup_maske(o4, h4, l4, c4, v4, 4)
    assert not bool(maske_ankunft[20])
    assert maske_ankunft.tolist() == _of2_referenz_maske(o4, h4, l4, c4, v4, 4).tolist()

    # Kein positives Profilvolumen -> keine LVN-Zone -> kein Setup.
    v5 = volume.copy()
    v5[16:20] = 0.0
    maske_vol = of.of2_setup_maske(open_, high, low, close, v5, 4)
    assert not bool(maske_vol[20])


def test_of2_setup_auf_zufallsreihe_gegen_referenz_und_ohne_positionsstatus() -> None:
    rng = np.random.default_rng(31)
    n = 90
    close = 100.0 + np.cumsum(rng.normal(0.0, 0.9, size=n))
    open_ = close + rng.normal(0.0, 0.35, size=n)
    high = np.maximum(open_, close) + rng.uniform(0.05, 1.0, size=n)
    low = np.minimum(open_, close) - rng.uniform(0.05, 1.0, size=n)
    volume = rng.integers(0, 500, size=n).astype(float)
    for N in (5, 10, 20):
        maske = of.of2_setup_maske(open_, high, low, close, volume, N)
        ref = _of2_referenz_maske(open_, high, low, close, volume, N)
        assert maske.tolist() == ref.tolist()
        assert of.zaehle_of2_setups(open_, high, low, close, volume, N) == int(ref.sum())


# ---------------------------------------------------------------------------
# Strikter Entwicklungsleser

def test_entwicklungsleser_ueberspringt_o_pre_roh_und_stoppt_vor_holdout(tmp_path: Path) -> None:
    pfad = tmp_path / "TEST.csv.gz"
    zeilen = [
        ["2014-11-21T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        _zeile("2014-11-24T14:00:00Z", open_=100, high=101, low=99, close=100.5, volume=10),
        _zeile("2014-11-24T15:00:00Z", open_=100.5, high=102, low=100, close=101.5, volume=20),
        # Ab hier Holdout: absichtlich unlesbare Werte duerfen nie geparst werden.
        ["2024-01-02T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        ["2024-02-01T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
    ]
    _schreibe_gz(pfad, zeilen)
    sha = _sha(pfad)
    daten = of._lies_symbol_entwicklung(
        pfad, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=1, erwarteter_ziel_sha=sha,
    )
    assert daten.symbol == "TEST"
    assert daten.close.tolist() == [100.5, 101.5]
    assert daten.tick_volume.tolist() == [10.0, 20.0]
    assert daten.o_pre_roh_zeilen == 1
    assert daten.dev_kerzen == 2
    assert daten.erste_ts == "2014-11-24T14:00:00Z"
    assert daten.letzte_ts == "2014-11-24T15:00:00Z"
    assert len(daten.dev_sha256) == 64

    with pytest.raises(SystemExit, match="Datei-SHA-256"):
        of._lies_symbol_entwicklung(
            pfad, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=1,
            erwarteter_ziel_sha="0" * 64,
        )
    with pytest.raises(SystemExit, match="Entwicklungszeilen 2 statt 3"):
        of._lies_symbol_entwicklung(
            pfad, symbol="TEST", erwartete_zeilen=3, erwartete_o_pre=1, erwarteter_ziel_sha=sha,
        )
    with pytest.raises(SystemExit, match="O-pre-Zeilen 1 statt 2"):
        of._lies_symbol_entwicklung(
            pfad, symbol="TEST", erwartete_zeilen=2, erwartete_o_pre=2, erwarteter_ziel_sha=sha,
        )


@pytest.mark.parametrize(
    ("zeilen", "fehlermeldung"),
    [
        (
            [_zeile("2014-11-24T14:00:00Z"), _zeile("2014-11-24T14:00:00Z")],
            "nicht streng aufsteigend",
        ),
        (
            [_zeile("2014-11-30T14:00:00Z")],
            "Sonntag",
        ),
        (
            [_zeile("2014-11-24T22:00:00Z")],
            "UTC-Stunde ausserhalb",
        ),
        (
            [_zeile("2014-11-24T14:00:00Z", open_=100, high=99, low=98, close=100, volume=10)],
            "OHLC-Konsistenz",
        ),
        (
            [_zeile("2014-11-24T14:00:00Z", volume=-1)],
            "negatives Volumen",
        ),
        (
            [["2014-11-24T14:00:00Z", "x", "x", "x", "x", "x", "x", "x", "x"]],
            "nicht numerisch",
        ),
    ],
)
def test_entwicklungsleser_verwirft_datenqualitaetsfehler(
    tmp_path: Path, zeilen: list[list[str]], fehlermeldung: str,
) -> None:
    pfad = tmp_path / "TEST.csv.gz"
    _schreibe_gz(pfad, zeilen)
    sha = _sha(pfad)
    with pytest.raises(SystemExit, match=fehlermeldung):
        of._lies_symbol_entwicklung(
            pfad, symbol="TEST", erwartete_zeilen=len(zeilen), erwartete_o_pre=0,
            erwarteter_ziel_sha=sha,
        )


# ---------------------------------------------------------------------------
# Machbarkeit, Bericht und Integration

def test_variantenstatistik_schwelle_10_symbole_25_setups() -> None:
    symbole = [
        {"symbol": f"S{i:03d}", "OF-1-L20": 25 if i < 10 else 24}
        for i in range(559)
    ]
    varianten = [("OF-1-L20", "OF-1", {"L": 20})]
    stat = of._varianten_statistik(symbole, varianten)["OF-1-L20"]
    assert stat["symbole_mit_mindestens_25_setups"] == 10
    assert len(stat["symbole_qualifiziert"]) == 10
    assert stat["machbar"] is True and stat["status"] == "machbar"
    assert stat["rohe_setups_gesamt"] == 10 * 25 + 549 * 24

    symbole[9]["OF-1-L20"] = 24
    stat2 = of._varianten_statistik(symbole, varianten)["OF-1-L20"]
    assert stat2["symbole_mit_mindestens_25_setups"] == 9
    assert stat2["machbar"] is False and stat2["status"] == "nicht_machbar"


def test_gesperrte_fenster_werden_sofort_verweigert(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="versiegelt"):
        of.fuehre_aus(root=ROOT, ausgabe=tmp_path, fenster="a_fenster")
    assert list(tmp_path.iterdir()) == []
    with pytest.raises(SystemExit, match="Bindung fehlt"):
        of.fuehre_aus(root=tmp_path, ausgabe=tmp_path / "out")


def test_schreiben_atomar_hinterlaesst_bei_fehler_nichts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ausgabe = tmp_path / "neu" / "ausgabe"
    original = Path.write_text

    def schreibe(self: Path, *args: Any, **kwargs: Any) -> int:
        if self.name.endswith(".md.tmp"):
            raise OSError("Datentraeger voll")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", schreibe)
    with pytest.raises(OSError, match="Datentraeger voll"):
        of._schreibe_artefakte_atomar(
            ausgabe, {of.BERICHT_JSON: "{}\n", of.BERICHT_MD: "# Bericht\n"},
        )
    assert not (tmp_path / "neu").exists()


def test_integration_setup_zaehlung_echte_daten(tmp_path: Path) -> None:
    bestand = [
        "config.toml",
        "config/stufe1-utc.toml",
        "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
        "artifacts/stufe1-pruefung/qualitaet-A-utc.json",
        "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json",
        "artifacts/paper-testplan/praeregistrierung-OF-1.json",
        "artifacts/paper-testplan/praeregistrierung-OF-2.json",
        "daten/stufe1/prepared/h1-utc/Nasdaq/AAL.csv.gz",
    ]
    fehlend = [rel for rel in bestand if not (ROOT / rel).is_file()]
    if fehlend:
        pytest.skip(f"Lokale Bestandsdaten/Artefakte fehlen: {', '.join(fehlend[:5])}")
    # Auch die uebrigen gebundenen Dateien muessen lokal vorhanden sein.
    manifest = json.loads(
        (ROOT / "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json").read_text(encoding="utf-8")
    )
    vorab = json.loads(
        (ROOT / "artifacts/paper-testplan/praeregistrierung-OF-1.json").read_text(encoding="utf-8")
    )["datenbasis"]["universe"]["symbole"]
    dateien = {e["symbol"]: e["datei"] for e in manifest["dateien"]}
    if any(not (ROOT / "daten/stufe1/prepared/h1-utc" / dateien[s]).is_file() for s in vorab):
        pytest.skip("Nicht alle 559 gebundenen Datendateien sind lokal vorhanden")
    vorher = {rel: _sha(ROOT / rel) for rel in bestand}
    ausgabe = tmp_path / "out"
    assert of.main(["--ausgabe", str(ausgabe)]) == 0

    json_pfad = ausgabe / of.BERICHT_JSON
    md_pfad = ausgabe / of.BERICHT_MD
    sha_pfad = ausgabe / of.BERICHT_SHA
    assert json_pfad.is_file() and md_pfad.is_file() and sha_pfad.is_file()
    bericht = json.loads(json_pfad.read_text(encoding="utf-8"))
    md = md_pfad.read_text(encoding="utf-8")
    assert bericht["schema"] == of.SCHEMA
    assert bericht["status"] == "setup_haeufigkeit_entwicklung_erhoben"
    assert bericht["stand"] == "2026-12-22"
    assert bericht["paper"]["paper_only"] is True
    assert bericht["paper"]["order_freigabe"] is False
    assert bericht["paper"]["keine_order"] is True
    z = bericht["zusammenfassung"]
    assert z["nur_entwicklung"] is True
    assert z["holdout_geoeffnet"] is False
    assert z["a_fenster_beruehrt"] is False
    assert z["holdout_kerzen_geparst"] == 0
    assert z["o_pre_ausgewertet"] is False
    assert z["v_ergebnisse_gelesen"] is False
    assert z["v_ergebnisse_als_filter_verwendet"] is False
    assert z["pnl_gerechnet"] is False
    assert z["experiment_register_beruehrt"] is False
    assert z["order"] is False

    fenster = bericht["fenster"]
    assert fenster["entwicklung"]["symbole"] == 559
    assert fenster["entwicklung"]["universum_zeilen_laut_manifest"] == 8155438
    assert fenster["entwicklung"]["zeilen_geparst"] == 8155438
    assert fenster["o_pre"]["geparst"] is False
    assert fenster["o_pre"]["als_rohtext_uebersprungen"] == fenster["o_pre"]["zeilen_laut_manifest_der_559"]
    assert fenster["a_fenster"]["zeilen_geparst"] == 0
    assert fenster["a_fenster"]["geoeffnet"] is False
    assert len(bericht["symbole"]) == 559
    assert bericht["bindung"]["datenbasis"]["datenversion"] == "utc"
    assert bericht["bindung"]["werkzeug"]["sha256"] == _sha(ROOT / "scripts/of_setup_haeufigkeit.py")
    assert bericht["bindung"]["daten"]["dateien_sha256_ok"] == 559

    varianten_namen = [n for n, _ in of.OF1_VARIANTEN] + [n for n, _, _ in of.OF2_VARIANTEN]
    assert bericht["variante_reihenfolge"] == varianten_namen
    erwartete_summen = {
        "OF-1-L20": (293777, 558),
        "OF-1-L40": (199213, 558),
        "OF-1-L55": (167108, 558),
        "OF-2-N20": (94130, 558),
        "OF-2-N40": (63400, 547),
        "OF-2-N80": (41997, 529),
    }
    for name in varianten_namen:
        v = bericht["varianten"][name]
        werte = [s[name] for s in bericht["symbole"]]
        assert v["kandidaten"] == 559
        assert v["rohe_setups_gesamt"] == sum(werte)
        assert v["symbole_mit_mindestens_25_setups"] == sum(1 for w in werte if w >= 25)
        assert v["machbar"] == (v["symbole_mit_mindestens_25_setups"] >= 10)
        assert v["status"] == ("machbar" if v["machbar"] else "nicht_machbar")
        assert len(v["symbole_qualifiziert"]) == v["symbole_mit_mindestens_25_setups"]
        assert (v["rohe_setups_gesamt"], v["symbole_mit_mindestens_25_setups"]) == erwartete_summen[name]
        assert name in md
    assert "Alle Zählungen je Symbol" in md
    assert "Kein Holdout" in md
    for name in varianten_namen:
        status = bericht["varianten"][name]["status"]
        assert f"| `{name}` |" in md
        assert f"`{status}`" in md

    sha_zeilen = sha_pfad.read_text(encoding="utf-8").strip().splitlines()
    json_hash = _sha(json_pfad)
    md_hash = _sha(md_pfad)
    assert sha_zeilen[0] == f"{json_hash}  {of.BERICHT_JSON}"
    assert sha_zeilen[1] == f"{md_hash}  {of.BERICHT_MD}"

    # Bestandsdateien wurden durch den Lauf nicht veraendert.
    assert {rel: _sha(ROOT / rel) for rel in bestand} == vorher
    assert not (ROOT / "artifacts/paper-testplan/of-setup-haeufigkeit-versiegelt.json").exists()
