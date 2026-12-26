"""Fokussierte Tests fuer scripts/v1b_har_rv.py (V-1b HAR-RV, GLD 2022-2023).

Die Tests decken synthetische Referenzvektoren, Tages-RV, HAR-Features/OLS,
Prognose-Kausalitaet, QLIKE/Spearman/Log-R2, Stop-zuerst-Handelsprobe,
Kostenstufen, den strikten Fensterleser sowie einen Integrationslauf auf den
echten GLD-Daten in ein temporaeres Verzeichnis ab.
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
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import v1b_har_rv as v1b  # noqa: E402


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _zeile(ts: str, close: float, *, brk: int = 0, spread: float = 0.0) -> list[str]:
    return [
        ts, str(close), str(close + 0.5), str(close - 0.5), str(close),
        "1000", "1000", str(spread), str(brk),
    ]


def _tag(day: str, start_hour: int, *, base: float = 100.0) -> list[list[str]]:
    zeilen: list[list[str]] = []
    for i in range(7):
        ts = f"{day}T{start_hour + i:02d}:00:00Z"
        zeilen.append(_zeile(ts, base + i * 0.3, brk=1 if i == 0 else 0))
    return zeilen


def _schreibe_gz(pfad: Path, zeilen: list[list[str]]) -> None:
    with gzip.open(pfad, "wt", encoding="utf-8", newline="") as datei:
        schreiber = csv.writer(datei, lineterminator="\n")
        schreiber.writerow(v1b.SPALTEN)
        schreiber.writerows(zeilen)


# ---------------------------------------------------------------------------
# Formeln und Referenzvektoren


def test_gebundene_referenzvektoren_werden_bestanden() -> None:
    rels = [
        v1b.PROTOKOLL_JSON_REL, v1b.PROTOKOLL_DOC_REL,
        "config/stufe1-utc.toml", "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
        "artifacts/stufe1-pruefung/qualitaet-A-utc.json",
        "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json",
        "config.toml", "daten/stufe1/prepared/h1-utc/Nasdaq/GLD.csv.gz",
    ]
    fehlend = [r for r in rels if not (ROOT / r).is_file()]
    if fehlend:
        pytest.skip(f"Lokale Bestandsdaten/Artefakte fehlen: {', '.join(fehlend[:5])}")
    protokoll = v1b.pruefe_bindungen(ROOT)
    v1b.pruefe_gld_manifest_bindung(ROOT)
    ergebnis = v1b.pruefe_referenzvektoren(protokoll)
    assert ergebnis["ok"] is True
    assert len(ergebnis["vektoren"]) == 26
    assert all(v["ok"] for v in ergebnis["vektoren"].values())


def test_tages_rv_und_har_features() -> None:
    c = np.array([100.0, 101.0, 100.0, 102.0])
    r = v1b.tages_renditen(c)
    assert r.tolist() == pytest.approx([
        math.log(1.01), math.log(100.0 / 101.0), math.log(1.02),
    ])
    assert v1b.tages_rv_aus_closes(c) == pytest.approx(0.0005901622160064202, rel=1e-12)
    with pytest.raises(ValueError, match="mindestens zwei"):
        v1b.tages_rv_aus_closes(np.array([100.0]))
    with pytest.raises(ValueError, match="endlich und positiv"):
        v1b.tages_rv_aus_closes(np.array([100.0, 0.0, 100.0]))
    with pytest.raises(ValueError):
        v1b.tages_rv_aus_closes(np.array([100.0, 100.0]))

    rv = np.arange(1, 26, dtype=float) * 1e-4
    xd, xw, xm = v1b.har_features(rv, 21)
    assert xd == pytest.approx(math.log(0.0022), rel=1e-12)
    assert xw == pytest.approx(math.log(0.0020), rel=1e-12)
    assert xm == pytest.approx(math.log(0.00115), rel=1e-12)
    with pytest.raises(ValueError):
        v1b.har_features(rv, 20)
    with pytest.raises(ValueError):
        v1b.har_features(rv, 25)


def test_har_ols_referenz_und_kausalitaet() -> None:
    d = np.arange(60, dtype=float)
    rv = 0.0001 * (1.0 + 0.5 * np.sin(0.7 * d) + 0.1 * np.cos(1.3 * d))
    fit = v1b.har_ols_fit(rv, range(21, 59))
    assert fit["rang"] == 4
    assert fit["n_train"] == 38
    assert fit["beta"] == pytest.approx([
        -100.15976616190989, 1.3626445794015662,
        1.373102205317683, -12.615102024817768,
    ], rel=1e-9)
    xp = [1.0] + list(v1b.har_features(rv, 59))
    assert xp == pytest.approx([
        1.0, -9.427352363344713, -9.002598849938119, -9.166684362508427,
    ], rel=1e-9)
    yhat = float(np.dot(np.asarray(xp), np.asarray(fit["beta"])))
    assert yhat == pytest.approx(-9.72872663002515, rel=1e-9)
    assert math.exp(yhat) == pytest.approx(5.954807252500116e-05, rel=1e-9)

    # Kausalitaet: spaetere RV-Werte aendern die Prognose fuer Tag 60 nicht.
    rv2 = np.concatenate([rv, np.full(20, 0.001)])
    p1 = v1b.har_prognose(rv2, fit["beta"], [60])
    rv3 = rv2.copy()
    rv3[60:] *= 7.0
    p2 = v1b.har_prognose(rv3, fit["beta"], [60])
    assert p1["rv_hat"][0] == pytest.approx(p2["rv_hat"][0])
    assert p1["log_hat"][0] == pytest.approx(yhat)

    # Rangdefizitaet (konstante RV) wird fail-closed abgelehnt.
    rv_konst = np.full(60, 0.0002)
    with pytest.raises(ValueError, match="Rang"):
        v1b.har_ols_fit(rv_konst, range(21, 59))


def test_qlike_spearman_und_log_r2() -> None:
    h = np.array([0.0001, 0.0002, 0.0004])
    f = np.array([0.0001, 0.0002, 0.0004])
    assert v1b.qlike(h, f) == pytest.approx(0.0)
    b = np.array([0.0002, 0.0004, 0.0008])
    met = v1b._kalibrierungs_metriken(
        h, f, b, np.log(h), np.log(f), float(np.mean(np.log(h))),
    )
    assert met["qlike_skill"] == pytest.approx(1.0)
    assert met["spearman"] == pytest.approx(1.0)
    assert met["log_r2_oos"] == pytest.approx(1.0)
    assert v1b.spearman(np.array([1.0, 2.0, 2.0, 4.0]), np.array([1.0, 2.0, 3.0, 4.0])) is not None
    assert v1b._average_ranks(np.array([1.0, 2.0, 2.0, 4.0])).tolist() == [1.0, 2.5, 2.5, 4.0]
    with pytest.raises(ValueError):
        v1b.qlike(np.array([0.0]), np.array([1.0]))


# ---------------------------------------------------------------------------
# Handelsprobe mit Stop-zuerst und Kosten


def test_handelsprobe_stop_zuerst_referenz() -> None:
    tag = {
        "datum": "synthetisch", "open": np.array([100.0]),
        "high": np.array([102.0]), "low": np.array([98.0]),
        "close": np.array([100.0]),
    }
    t = v1b.simuliere_bracket(tag, 0.01, k=1.0, shares=100)
    assert t["exit_art"] == "stop"
    assert t["stop"] == pytest.approx(99.0049833749168, rel=1e-12)
    assert t["ziel"] == pytest.approx(101.00501670841679, rel=1e-12)
    assert t["entry_fill"] == pytest.approx(100.02, rel=1e-12)
    assert t["exit_fill"] == pytest.approx(98.98518237824182, rel=1e-12)
    assert t["netto_usd"] == pytest.approx(-105.48176217581795, rel=1e-12)
    assert t["netto_bps"] == pytest.approx(-105.48176217581793, rel=1e-12)


def test_handelsprobe_ziel_tagesende_gap_und_kosten() -> None:
    # Ziel zuerst, kein Stop: Exit zum Ziel mit Slippage.
    ziel_tag = {
        "datum": "ziel", "open": np.array([100.0, 100.0]),
        "high": np.array([100.5, 101.5]), "low": np.array([99.5, 100.1]),
        "close": np.array([100.0, 100.8]),
    }
    t = v1b.simuliere_bracket(ziel_tag, 0.01, k=1.0, shares=100)
    assert t["exit_art"] == "ziel"
    assert t["exit_base"] == pytest.approx(101.00501670841679, rel=1e-12)
    assert t["netto_bps"] > 0.0

    # Kein Level: Exit letzter Schluss mit Slippage.
    eod_tag = {
        "datum": "eod", "open": np.array([100.0]), "high": np.array([100.4]),
        "low": np.array([99.6]), "close": np.array([100.2]),
    }
    t2 = v1b.simuliere_bracket(eod_tag, 0.01, k=1.0, shares=100)
    assert t2["exit_art"] == "tagesende"
    assert t2["exit_fill"] == pytest.approx(100.2 * (1.0 - 0.0002), rel=1e-12)

    # Gap unter Stop in Kerze 2: Fill zum Open, nicht zum Stop.
    gap_tag = {
        "datum": "gap", "open": np.array([100.0, 98.0]),
        "high": np.array([100.5, 98.4]), "low": np.array([99.6, 97.5]),
        "close": np.array([100.0, 98.1]),
    }
    t3 = v1b.simuliere_bracket(gap_tag, 0.01, k=1.0, shares=100)
    assert t3["exit_art"] == "stop"
    assert t3["exit_base"] == pytest.approx(98.0, rel=1e-12)
    assert t3["exit_fill"] == pytest.approx(98.0 * (1.0 - 0.0002), rel=1e-12)

    # Kostenstufen: Kommission und Slippage skalieren mit dem Faktor.
    t4 = v1b.simuliere_bracket(ziel_tag, 0.01, k=1.0, shares=100, kostenfaktor=2.0)
    assert t4["commission_je_order"] == pytest.approx(2.0)
    assert t4["netto_bps"] < t["netto_bps"]
    agg = v1b._aggregiere_trades([t, t2, t3])
    assert agg["trades"] == 3
    assert agg["exit_stop"] == 1 and agg["exit_ziel"] == 1 and agg["exit_tagesende"] == 1
    assert sum(agg[k] for k in ("exit_stop", "exit_ziel", "exit_tagesende")) == agg["trades"]


# ---------------------------------------------------------------------------
# Fensterleser und Schreiben


def test_fensterleser_ueberspringt_vor_2022_und_parst_nichts_ab_2024(tmp_path: Path) -> None:
    pfad = tmp_path / "GLD.csv.gz"
    zeilen = [
        ["2021-12-31T20:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        *_tag("2022-01-03", 14, base=100.0),
        *_tag("2023-01-03", 14, base=110.0),
        ["2024-01-02T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        *_tag("2024-01-03", 14, base=120.0),
    ]
    _schreibe_gz(pfad, zeilen)
    daten = v1b._lies_fenster_zeilen(
        pfad,
        erwartete_zeilen=14,
        erwartete_jahre={"2022": 7, "2023": 7},
        erwartete_handelstage=2,
        erwartete_tage_je_jahr={"2022": 1, "2023": 1},
        erwartete_kerzen_pro_tag={7: 2},
    )
    assert len(daten.ts) == 14
    assert len(daten.tage) == 2
    assert daten.ts[0] == "2022-01-03T14:00:00Z"
    assert daten.ts[-1] == "2023-01-03T20:00:00Z"
    assert daten.zeilen_vor_2022 == 1
    assert daten.zeilen_ab_2024_geparst == 0
    assert daten.datei_bei_2024_verlassen is True
    assert len(daten.fenster_sha256) == 64
    assert daten.jahreszahlen == {"2022": 7, "2023": 7}
    assert daten.tage_je_jahr == {"2022": 1, "2023": 1}
    assert all(t.rv > 0.0 for t in daten.tage)

    # Falscher Erwartungswert und falscher Hash brechen ab.
    with pytest.raises(SystemExit, match="Fensterzeilen"):
        v1b._lies_fenster_zeilen(pfad, erwartete_zeilen=15)
    with pytest.raises(SystemExit, match="Fenster-Hash"):
        v1b._lies_fenster_zeilen(pfad, erwartete_hash="0" * 64)


def test_fensterleser_lehnt_sonntag_und_luecke_ab(tmp_path: Path) -> None:
    sonntag = tmp_path / "sonntag.csv.gz"
    _schreibe_gz(sonntag, _tag("2022-01-02", 14))
    with pytest.raises(SystemExit, match="Wochenende/Sonntag"):
        v1b._lies_fenster_zeilen(sonntag)

    luecke = tmp_path / "luecke.csv.gz"
    tag = _tag("2022-01-03", 14)
    luecke_zeilen = tag[:3] + tag[4:]
    _schreibe_gz(luecke, luecke_zeilen)
    with pytest.raises(SystemExit, match="Luecke innerhalb des Tages"):
        v1b._lies_fenster_zeilen(luecke)

    # Minuten/Sekunden muessen 00 sein, auch wenn der Stundenabstand passt.
    halbe_stunde = tmp_path / "halbe_stunde.csv.gz"
    tag30 = _tag("2022-01-03", 14)
    tag30[0][0] = "2022-01-03T14:30:00Z"
    _schreibe_gz(halbe_stunde, tag30)
    with pytest.raises(SystemExit, match="Minuten/Sekunden nicht 00"):
        v1b._lies_fenster_zeilen(halbe_stunde)


def test_schreiben_atomar_hinterlaesst_bei_fehler_nichts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ziel = tmp_path / "neu" / "ausgabe"
    echt = v1b.os.replace
    aufrufe = {"n": 0}

    def ersetze(src: Any, dst: Any) -> None:
        aufrufe["n"] += 1
        if aufrufe["n"] == 2:
            raise OSError("Datentraeger voll")
        echt(src, dst)

    monkeypatch.setattr(v1b.os, "replace", ersetze)
    with pytest.raises(OSError, match="Datentraeger voll"):
        v1b._schreibe_artefakte_atomar(
            ziel, {v1b.BERICHT_JSON: "{}\n", v1b.BERICHT_MD: "# Bericht\n"},
        )
    assert not ziel.exists()


# ---------------------------------------------------------------------------
# Integration auf echten GLD-Daten (nur 2022-2023, Ausgabe in tmp_path)


def test_integration_entwicklung_echte_gld_daten(tmp_path: Path) -> None:
    bestand = [
        "config.toml",
        "config/stufe1-utc.toml",
        "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
        "daten/stufe1/prepared/h1-utc/Nasdaq/GLD.csv.gz",
        "artifacts/stufe1-pruefung/qualitaet-A-utc.json",
        "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json",
        "artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json",
        "artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json",
        v1b.PROTOKOLL_JSON_REL,
        v1b.PROTOKOLL_DOC_REL,
    ]
    fehlend = [rel for rel in bestand if not (ROOT / rel).is_file()]
    if fehlend:
        pytest.skip(f"Lokale Bestandsdaten/Artefakte fehlen: {', '.join(fehlend[:5])}")
    vorher = {rel: _sha(ROOT / rel) for rel in bestand}
    ausgabe = tmp_path / "out"
    assert v1b.main(["--ausgabe", str(ausgabe)]) == 0

    json_pfad = ausgabe / v1b.BERICHT_JSON
    md_pfad = ausgabe / v1b.BERICHT_MD
    sha_pfad = ausgabe / v1b.BERICHT_SHA
    assert json_pfad.is_file() and md_pfad.is_file() and sha_pfad.is_file()
    bericht = json.loads(json_pfad.read_text(encoding="utf-8"))
    md = md_pfad.read_text(encoding="utf-8")
    assert bericht["schema"] == v1b.SCHEMA
    assert bericht["status"] == "kalibrierung_bestanden_aber_handelsprobe_nicht_bestanden"
    assert bericht["paper"]["paper_only"] is True
    assert bericht["paper"]["order_freigabe"] is False
    assert bericht["paper"]["keine_order"] is True
    assert bericht["paper"]["kein_experiment"] is True
    assert bericht["paper"]["kein_pruefe_holdout"] is True
    assert bericht["zusammenfassung"]["holdout_geoeffnet"] is False
    assert bericht["zusammenfassung"]["seite_b_geoeffnet"] is False
    assert bericht["zusammenfassung"]["a_fenster_beruehrt"] is False
    assert bericht["zusammenfassung"]["order"] is False
    assert bericht["zusammenfassung"]["db_nicht_beruehrt"] is True

    fenster = bericht["fenster"]
    assert fenster["zeilen"] == 3506
    assert fenster["jahreszahlen"] == {"2022": 1757, "2023": 1749}
    assert fenster["handelstage"] == 501
    assert fenster["tage_je_jahr"] == {"2022": 251, "2023": 250}
    assert fenster["zeilen_sha256"] == v1b.ERWARTETE_FENSTER_SHA
    assert fenster["erste_ts"] == "2022-01-03T14:00:00Z"
    assert fenster["letzte_ts"] == "2023-12-29T20:00:00Z"
    assert bericht["bindung"]["gld"]["zeilen_vor_2022_roh_uebersprungen"] == 30135
    assert bericht["bindung"]["gld"]["zeilen_ab_2024_geparst"] == 0
    assert bericht["bindung"]["gld"]["datei_bei_2024_verlassen"] is True

    dq = bericht["datenqualitaet"]
    assert dq["spread"]["anzahl"] == 3506
    assert dq["spread"]["anzahl_ungleich_null"] == 0
    assert dq["spread"]["unbrauchbar"] is True
    assert dq["ohlc"]["fehler"] == 0
    assert dq["zeitbasis"]["wochenendtage"] == 0
    assert dq["zeitbasis"]["luecken_innerhalb_tag"] == 0
    assert dq["zeitbasis"]["session_break_erster_balken_ok"] is True
    assert dq["zeitbasis"]["sechs_balken_tage"] == ["2023-07-03"]

    modell = bericht["modell"]
    assert modell["n_train"] == 229
    assert modell["n_eval"] == 250
    assert modell["rang"] == 4
    assert len(bericht["kalibrierung"]["prognosen_2023"]) == 250
    assert bericht["kalibrierung"]["bestanden"] is True
    assert all(k["erfuellt"] for k in bericht["kalibrierung"]["kriterien"].values())
    assert bericht["kalibrierung"]["kriterien"]["qlike_skill"]["wert"] > 0.0
    assert bericht["kalibrierung"]["kriterien"]["spearman"]["wert"] > 0.0
    assert bericht["kalibrierung"]["kriterien"]["log_r2_oos"]["wert"] > 0.0
    assert bericht["handelsprobe"]["status"] == "nicht_bestanden"
    assert bericht["handelsprobe"]["gate"]["trades"] == 250
    assert bericht["handelsprobe"]["gate"]["erfuellt"] is False
    assert bericht["handelsprobe"]["har_rv"]["1x"]["mean_brutto_bps"] < 0.0
    assert bericht["handelsprobe"]["har_rv"]["2x"]["mean_netto_bps"] < 0.0
    assert bericht["handelsprobe"]["har_rv"]["4x"]["mean_netto_bps"] < 0.0
    assert bericht["handelsprobe"]["har_rv"]["8x"]["mean_netto_bps"] < 0.0
    assert bericht["handelsprobe"]["konfiguration"]["stop_zuerst"] is True
    assert bericht["handelsprobe"]["konfiguration"]["kein_zusatz_spread"]

    ref = bericht["selbstpruefung"]["referenzvektoren"]
    assert ref["ok"] is True and len(ref["vektoren"]) == 26
    assert bericht["bindung"]["werkzeug"]["sha256"] == _sha(ROOT / "scripts/v1b_har_rv.py")
    assert "Spread" in md and "Stop" in md and "V-1b" in md
    # Sidecar bindet genau die geschriebenen Dateien.
    sha_zeilen = sha_pfad.read_text(encoding="utf-8").strip().splitlines()
    assert len(sha_zeilen) == 2
    assert sha_zeilen[0] == f"{_sha(json_pfad)}  {v1b.BERICHT_JSON}"
    assert sha_zeilen[1] == f"{_sha(md_pfad)}  {v1b.BERICHT_MD}"
    # Alte V-1/V-2-Artefakte und Bindungen bleiben unveraendert.
    for rel, wert in vorher.items():
        assert _sha(ROOT / rel) == wert, rel
