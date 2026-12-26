"""Fokussierte Tests fuer scripts/v_kalibrierung.py.

Die Tests decken Referenzvektoren, OLS-/V-1-/V-2-Formeln, den strikten
Entwicklungsleser (keine geparsten Zeilen ab 2022), die Bindungs- und
Fenstersperre sowie einen Integrationslauf auf den echten GLD-Daten in ein
temporaeres Verzeichnis ab. Ohne lokale Bestandsdaten werden nur die
Integrationstests sauber uebersprungen.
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

import v_kalibrierung as vk  # noqa: E402


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _schreibe_gz(pfad: Path, zeilen: list[list[str]], kopf: tuple[str, ...] | None = None) -> None:
    with gzip.open(pfad, "wt", encoding="utf-8", newline="") as datei:
        schreiber = csv.writer(datei, lineterminator="\n")
        schreiber.writerow(kopf or vk.SPALTEN)
        schreiber.writerows(zeilen)


def _zeile(ts: str, *, close: float = 100.0, high: float | None = None,
           low: float | None = None, open_: float | None = None) -> list[str]:
    high = close + 1.0 if high is None else high
    low = close - 1.0 if low is None else low
    open_ = close if open_ is None else open_
    return [ts, str(open_), str(high), str(low), str(close), "100", "100", "0", "0"]


# ---------------------------------------------------------------------------
# Formeln und Referenzvektoren


def test_gebundene_referenzvektoren_werden_bestanden() -> None:
    fehlend = [
        rel for rel in (
            "artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json",
            "artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json",
        ) if not (ROOT / rel).is_file()
    ]
    if fehlend:
        pytest.skip(f"Protokollartefakte fehlen: {', '.join(fehlend)}")
    protokolle = vk.pruefe_bindungen(ROOT)
    ergebnis = vk.pruefe_referenzvektoren(protokolle)
    assert ergebnis["ok"] is True
    assert len(ergebnis["vektoren"]) == 28
    assert all(v["ok"] for v in ergebnis["vektoren"].values())


def test_ols_600_referenz_exakt() -> None:
    r = np.concatenate((np.full(301, 0.01), np.full(300, 0.02)))
    alpha, beta = vk.ols_600(r[:-1] ** 2, r[1:] ** 2)
    assert alpha == pytest.approx(1.3289036544850467e-06, rel=1e-12, abs=1e-18)
    assert beta == pytest.approx(0.9966777408637874, rel=1e-12)
    yhat = alpha + beta * 0.01 ** 2
    assert yhat == pytest.approx(0.00010099667774086379, rel=1e-12)
    assert math.sqrt(yhat) == pytest.approx(0.010049710331191829, rel=1e-12)
    # Konstante x-Spalte ist nach Protokoll ungueltig (keine endliche Steigung).
    a_konst, b_konst = vk.ols_600(np.full(600, 0.0001), np.full(600, 0.0001))
    assert math.isnan(a_konst) and math.isnan(b_konst)


def test_p_clip_logit_und_logistische_steigung() -> None:
    assert float(vk._clip_p(0.0)) == 1.0 / 1200.0
    assert float(vk._clip_p(1.0)) == 1.0 - 1.0 / 1200.0
    assert float(vk._logit(vk._clip_p(0.0))) == pytest.approx(-7.089243155027514, rel=1e-12)
    assert float(vk._logit(vk._clip_p(0.5))) == 0.0
    assert float(vk._logit(vk._clip_p(1.0))) == pytest.approx(7.089243155027491, rel=1e-12)

    p = np.concatenate((np.full(200, 0.25), np.full(200, 0.75)))
    e = np.concatenate((
        np.concatenate((np.ones(50), np.zeros(150))),
        np.concatenate((np.ones(150), np.zeros(50))),
    ))
    fit = vk.logistische_regression(p, e)
    assert fit["konvergiert"] is True
    assert fit["intercept"] == pytest.approx(0.0, abs=1e-9)
    assert fit["steigung"] == pytest.approx(1.0, abs=1e-9)

    # Keine Ereignisvariation: fail-closed, keine erfundene Steigung.
    ohne = vk.logistische_regression(p, np.zeros(400))
    assert ohne["konvergiert"] is False
    assert ohne["steigung"] is None


def test_spearman_durchschnittsraenge_und_quantile() -> None:
    raenge = vk._average_ranks(np.array([1.0, 2.0, 2.0, 4.0]))
    assert raenge.tolist() == [1.0, 2.5, 2.5, 4.0]
    assert vk.spearman(np.array([1.0, 2.0, 3.0]), np.array([10.0, 20.0, 30.0])) == pytest.approx(1.0)
    assert vk.spearman(np.array([1.0, 1.0, 1.0]), np.array([1.0, 2.0, 3.0])) is None
    werte = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert vk._quantil_linear(werte, 0.2) == pytest.approx(1.8)
    assert vk._quantil_linear(werte, 0.8) == pytest.approx(4.2)
    grenzen = vk._quantil_grenzen(werte)
    assert len(grenzen) == 4
    assert vk._klassen_masken(np.array([1.0, 1.8, 1.81, 5.0]), grenzen).tolist() == [0, 0, 1, 4]


def test_v2_touch_referenz_und_ereignisse() -> None:
    n = vk.V2_WARMUP_ZEILEN + 1
    log_high = np.zeros(n)
    log_low = np.zeros(n)
    r = np.zeros(n)
    sigma = np.full(n, np.nan)
    log_high[602:1202] = 0.015
    log_low[602:1202] = -0.015
    sigma[602:902] = 0.01
    sigma[902:1202] = 0.02
    sigma[1202] = 0.02
    log_high[1202] = 0.03
    log_low[1202] = -0.005
    r[1202] = 0.025
    zellen = vk.v2_zellreihen(log_high, log_low, r, sigma, np.array([1202]), 1.0)
    assert zellen["touch_oben"]["p_model"][0] == pytest.approx(0.5)
    assert zellen["touch_unten"]["p_model"][0] == pytest.approx(0.5)
    assert zellen["touch_oben"]["p_base"][0] == pytest.approx(0.0)
    assert zellen["touch_unten"]["p_base"][0] == pytest.approx(0.0)
    for key in ("close_beyond_oben", "close_beyond_unten"):
        assert zellen[key]["p_model"][0] == pytest.approx(0.0)
        assert zellen[key]["p_base"][0] == pytest.approx(0.0)
    assert bool(zellen["touch_oben"]["ereignis"][0]) is True
    assert bool(zellen["touch_unten"]["ereignis"][0]) is False
    assert bool(zellen["close_beyond_oben"]["ereignis"][0]) is True
    assert bool(zellen["close_beyond_unten"]["ereignis"][0]) is False

    # Ungueltiges sigma im Fenster wird nicht stillschweigend akzeptiert.
    sigma_kaputt = sigma.copy()
    sigma_kaputt[1000] = np.nan
    with pytest.raises(ValueError, match="sigma_hat_s"):
        vk.v2_zellreihen(log_high, log_low, r, sigma_kaputt, np.array([1202]), 1.0)


def test_prognostiziere_sigma_kausal_und_ungueltigkeitsregel() -> None:
    # Positive Persistenz in Bloecken: x=r_{s-1}^2 und y=r_s^2 korrelieren positiv.
    r = np.concatenate((np.full(350, 0.01), np.full(350, 0.02)))
    close = np.exp(np.concatenate(([0.0], np.cumsum(r))))
    modell = vk.prognostiziere_sigma(close)
    t_idx = modell["t_idx"]
    assert t_idx[0] == 602
    assert len(t_idx) == len(close) - 602
    assert modell["invalid_count"] == 0
    assert bool(modell["gueltig"][0])
    t0 = int(t_idx[0])
    s = np.arange(t0 - 600, t0)
    rr = modell["returns"]
    alpha, beta = vk.ols_600(rr[s - 1] ** 2, rr[s] ** 2)
    assert modell["alpha"][0] == pytest.approx(alpha)
    assert modell["beta"][0] == pytest.approx(beta)
    assert beta > 0.0
    assert modell["yhat"][0] == pytest.approx(alpha + beta * rr[t0 - 1] ** 2)
    assert modell["sigma_by_row"][t0] == pytest.approx(math.sqrt(modell["yhat"][0]))

    # Kausalitaet: spaetere Kerzen aendern die Prognose bei t0 nicht.
    close2 = close.copy()
    close2[t0:] *= 1.37
    modell2 = vk.prognostiziere_sigma(close2)
    assert modell2["sigma_by_row"][t0] == pytest.approx(modell["sigma_by_row"][t0])

    # Negative Steigung (alternierende Groessen) macht Prognosen ungueltig.
    r_neg = np.tile(np.array([0.01, 0.02]), 400)
    close_neg = np.exp(np.concatenate(([0.0], np.cumsum(r_neg))))
    modell_neg = vk.prognostiziere_sigma(close_neg)
    assert modell_neg["beta"][0] < 0.0
    assert bool(modell_neg["gueltig"][0]) is False
    assert modell_neg["invalid_count"] > 0
    assert math.isnan(modell_neg["sigma"][0])


def test_v1_kennzahlen_auf_synthetischem_gueltigem_fall() -> None:
    n = 805
    rng = np.random.default_rng(7)
    returns = np.full(n, np.nan)
    returns[1:] = rng.normal(0.0, 0.01, size=n - 1)
    # Gelegentliche groessere Bewegungen, damit Ereignisklassen variieren.
    returns[100::37] *= 3.0
    t_idx = np.arange(602, n, dtype=int)
    sigma = np.linspace(0.006, 0.02, len(t_idx))
    yhat = sigma ** 2
    ts = tuple(f"2021-12-31T14:00:00Z" for _ in range(n))
    ergebnis = vk.v1_auswerten(t_idx, ts, returns, yhat, sigma)
    assert ergebnis["status"] == "entwicklung_ausgewertet"
    assert ergebnis["stichprobe"]["prognosen"] == len(t_idx)
    p = len(t_idx)
    abs_t = np.abs(returns[t_idx])
    e = (abs_t > vk.Z50 * sigma).astype(float)
    q = np.array([
        np.mean(np.abs(returns[int(t) - 600:int(t)]) > vk.Z50 * sigma[i])
        for i, t in enumerate(t_idx)
    ])
    basis = float(np.mean((q - e) ** 2))
    modell = float(np.mean((0.5 - e) ** 2))
    assert ergebnis["kriterien"]["brier_skill"]["brier_basis"] == pytest.approx(basis)
    assert ergebnis["kriterien"]["brier_skill"]["brier_modell"] == pytest.approx(modell)
    assert ergebnis["kriterien"]["brier_skill"]["skill"] == pytest.approx(1.0 - modell / basis)
    assert sum(q_["faelle"] for q_ in ergebnis["quintile"]) == p
    assert len(ergebnis["bins_eingefroren"]["grenzen"]) == 4
    assert all(k in ergebnis["kriterien"] for k in ("brier_skill", "intervall_50", "intervall_80", "rangkorrelation"))
    assert ergebnis["bestaetigung"] is False


def test_v2_auswertung_liefert_12_zellen_und_eingefrorene_grenzen() -> None:
    n = 1405
    rng = np.random.default_rng(11)
    returns = np.full(n, np.nan)
    returns[1:] = rng.normal(0.0, 0.01, size=n - 1)
    close = np.exp(np.concatenate(([0.0], np.cumsum(returns[1:])))) * 100.0
    high = close * np.exp(0.015 + rng.uniform(0.0, 0.02, size=n))
    low = close * np.exp(-0.015 - rng.uniform(0.0, 0.02, size=n))
    sigma = np.where(np.arange(n) >= 602, 0.01, np.nan)
    daten = vk.Entwicklungsdaten(
        ts=tuple("2021-12-31T14:00:00Z" for _ in range(n)),
        high=high, low=low, close=close, dev_sha256="x",
        o_pre_roh_zeilen=0, jahreszahlen={"2021": n},
    )
    modell = {"returns": returns, "sigma_by_row": sigma}
    ergebnis = vk.v2_auswerten(daten, modell, valid_t_idx=np.arange(1202, n, dtype=int))
    assert ergebnis["status"] == "entwicklung_ausgewertet"
    assert len(ergebnis["zellen"]) == 12
    assert len(ergebnis["bins_eingefroren"]["zellen"]) == 12
    assert len(ergebnis["verhaeltnisse"]) == 6
    for zelle in ergebnis["zellen"]:
        assert len(zelle["klassen"]) == 5
        assert sum(k["faelle"] for k in zelle["klassen"]) == zelle["faelle"]
        assert set(zelle["kriterien"]) == {
            "brier_skill", "kalibrierungsklassen", "kalibrierungssteigung", "mindeststichprobe",
        }
        assert zelle["entwicklungsbefund"] in ("kriterien_erfuellt", "kriterien_nicht_erfuellt")


# ---------------------------------------------------------------------------
# Entwicklungsleser und Sperren


def test_entwicklungsleser_stoppt_vor_2022_und_parst_keine_versiegelten_zeilen(tmp_path: Path) -> None:
    pfad = tmp_path / "GLD.csv.gz"
    zeilen = [
        _zeile("2014-11-21T14:00:00Z", close=100.0),
        _zeile("2021-12-30T14:00:00Z", close=101.0),
        _zeile("2021-12-31T20:00:00Z", close=102.0),
        # Ab hier versiegelt: absichtlich unlesbare Werte duerfen nie geparst werden.
        ["2022-01-03T14:00:00Z", "KAPUTT", "KAPUTT", "KAPUTT", "KAPUTT", "x", "x", "x", "x"],
        _zeile("2023-06-01T14:00:00Z", close=999.0),
    ]
    _schreibe_gz(pfad, zeilen)
    daten = vk._lies_entwicklungs_zeilen(
        pfad, erwartete_zeilen=2, erwartete_o_pre=1, erwartete_jahre={"2021": 2},
    )
    assert daten.ts == ("2021-12-30T14:00:00Z", "2021-12-31T20:00:00Z")
    assert daten.o_pre_roh_zeilen == 1
    assert daten.close.tolist() == [101.0, 102.0]
    assert daten.jahreszahlen == {"2021": 2}
    assert len(daten.dev_sha256) == 64

    with pytest.raises(SystemExit, match="Entwicklungszeilen 2 statt 3"):
        vk._lies_entwicklungs_zeilen(
            pfad, erwartete_zeilen=3, erwartete_o_pre=1, erwartete_jahre={"2021": 3},
        )


def test_fenster_versiegelt_wird_sofort_verweigert(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="gesperrt"):
        vk.fuehre_entwicklung_aus(root=ROOT, ausgabe=tmp_path, fenster="versiegelt")
    assert list(tmp_path.iterdir()) == []


def test_fehlende_bindung_bricht_ab(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="Bindung fehlt"):
        vk.fuehre_entwicklung_aus(root=tmp_path, ausgabe=tmp_path / "out")
    assert not (tmp_path / "out").exists()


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
        vk._schreibe_artefakte_atomar(
            ausgabe, {vk.BERICHT_JSON: "{}\n", vk.BERICHT_MD: "# Bericht\n"},
        )
    assert not (tmp_path / "neu").exists()


# ---------------------------------------------------------------------------
# Integration auf echten GLD-Daten (nur Entwicklung, Ausgabe in tmp_path)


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
    ]
    fehlend = [rel for rel in bestand if not (ROOT / rel).is_file()]
    if fehlend:
        pytest.skip(f"Lokale Bestandsdaten/Artefakte fehlen: {', '.join(fehlend[:5])}")
    vorher = {rel: _sha(ROOT / rel) for rel in bestand}
    ausgabe = tmp_path / "out"
    assert vk.main(["--ausgabe", str(ausgabe)]) == 0

    json_pfad = ausgabe / vk.BERICHT_JSON
    md_pfad = ausgabe / vk.BERICHT_MD
    sha_pfad = ausgabe / vk.BERICHT_SHA
    assert json_pfad.is_file() and md_pfad.is_file() and sha_pfad.is_file()
    bericht = json.loads(json_pfad.read_text(encoding="utf-8"))
    md = md_pfad.read_text(encoding="utf-8")
    assert bericht["schema"] == vk.SCHEMA
    assert bericht["status"] == "nicht_kalibriert_ungueltige_prognosen_entwicklung"
    assert bericht["paper"]["paper_only"] is True
    assert bericht["paper"]["order_freigabe"] is False
    assert bericht["paper"]["keine_order"] is True
    assert bericht["zusammenfassung"]["versiegeltes_fenster_gelesen"] is False
    assert bericht["zusammenfassung"]["order"] is False
    assert bericht["zusammenfassung"]["experiment_register_beruehrt"] is False
    assert bericht["zusammenfassung"]["pruefe_holdout_aufgerufen"] is False

    gld = bericht["bindung"]["gld"]
    assert gld["ziel_sha256"] == vk.GLD_SHA
    assert gld["dev_zeilen_geparst"] == 12505
    assert gld["versiegelt_zeilen_geparst"] == 0
    assert gld["a_fenster_zeilen_geparst"] == 0
    assert gld["o_pre_roh_uebersprungen"] == 17630
    assert gld["erste_dev_ts"] == "2014-11-24T14:00:00Z"
    assert gld["letzte_dev_ts"] == "2021-12-31T20:00:00Z"
    assert gld["letzte_dev_ts"] < vk.CUTOFF
    assert sum(gld["dev_jahreszahlen"].values()) == 12505
    assert gld["dev_jahreszahlen"] == vk.ERWARTETE_DEV_JAHRESZAHLEN
    assert bericht["bindung"]["werkzeug"]["sha256"] == _sha(ROOT / "scripts/v_kalibrierung.py")

    ref = bericht["selbstpruefung"]["referenzvektoren"]
    assert ref["ok"] is True and len(ref["vektoren"]) == 28

    v1 = bericht["v1"]
    assert v1["status"] == "nicht_kalibriert"
    assert v1["bestaetigung"] is False
    assert v1["stichprobe"]["entwicklung_zeilen"] == 12505
    assert v1["stichprobe"]["prognosekandidaten"] == 11903
    assert v1["ungueltige_prognosen"]["anzahl"] == 6415
    assert v1["ungueltige_prognosen"]["gueltige"] == 5488
    assert v1["ungueltige_prognosen"]["gruende_nicht_disjunkt"]["beta_negativ"] == 6415
    assert v1["ungueltige_prognosen"]["gruende_nicht_disjunkt"]["yhat_nicht_positiv"] == 14
    assert v1["kriterien"] is None
    assert v1["bins_eingefroren"]["status"] == "nicht_eingefroren"
    assert v1["quintile"] == [] and v1["jahre"] == []
    for bsp in v1["ungueltige_prognosen"]["beispiele"]:
        assert bsp["ts"] < vk.CUTOFF

    v2 = bericht["v2"]
    assert v2["status"] == "nicht_kalibriert"
    assert v2["stichprobe"]["entwicklung_zeilen"] == 12505
    assert v2["stichprobe"]["prognosekandidaten"] == 11303
    assert v2["ungueltige_prognosen"]["anzahl"] == 9869
    assert v2["ungueltige_prognosen"]["ungueltige_sigma_s_fenster"] == 9866
    assert v2["ungueltige_prognosen"]["ungueltige_sigma_t_kandidaten"] == 6142
    assert v2["ungueltige_prognosen"]["gueltige_fenster_sigma_s_und_sigma_t"] == 1434
    assert v2["zellen"] == []
    assert v2["bins_eingefroren"]["status"] == "nicht_eingefroren"
    assert bericht["zusammenfassung"]["v2_nicht_ausgewertet"] == 12

    assert "nicht geparst" in md
    assert "versiegelt" in md.lower()
    assert "nicht_kalibriert" in md
    assert "2022–2023" in md
    assert "ungueltiges sigma_hat_t" in md

    # Sidecar-Hashes passen zu den tatsaechlichen Dateien; der Bericht ist
    # deterministisch (Stand aus dem gebundenen Protokoll, kein Laufzeitstempel).
    sha_zeilen = sha_pfad.read_text(encoding="utf-8").strip().splitlines()
    json_hash = _sha(json_pfad)
    md_hash = _sha(md_pfad)
    sha_hash = _sha(sha_pfad)
    assert sha_zeilen[0] == f"{json_hash}  {vk.BERICHT_JSON}"
    assert sha_zeilen[1] == f"{md_hash}  {vk.BERICHT_MD}"
    assert bericht["stand"] == "2026-12-22"

    ausgabe2 = tmp_path / "out2"
    assert vk.main(["--ausgabe", str(ausgabe2)]) == 0
    assert _sha(ausgabe2 / vk.BERICHT_JSON) == json_hash
    assert _sha(ausgabe2 / vk.BERICHT_MD) == md_hash

    # Die in den Planungsdokumenten gebundenen Hashes muessen zu den aktuellen
    # Artefakten passen (kein stilles Veralten der Docs).
    for rel in (
        "docs/KALIBRIERUNGSPROTOKOLL-V-1.md",
        "docs/KALIBRIERUNGSPROTOKOLL-V-2.md",
        "docs/DATENBASIS-NEUE-FAMILIEN.md",
        "docs/PAPER-TESTPLAN-TRADING-VIDEOS.md",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert json_hash in text, f"Berichts-Hash fehlt/veraltet in {rel}"
        assert md_hash in text, f"Markdown-Hash fehlt/veraltet in {rel}"
    for rel in (
        "docs/KALIBRIERUNGSPROTOKOLL-V-1.md",
        "docs/KALIBRIERUNGSPROTOKOLL-V-2.md",
        "docs/DATENBASIS-NEUE-FAMILIEN.md",
    ):
        assert sha_hash in (ROOT / rel).read_text(encoding="utf-8"), f"Sidecar-Hash fehlt/veraltet in {rel}"

    # Bestandsdateien wurden durch den Lauf nicht veraendert.
    assert {rel: _sha(ROOT / rel) for rel in bestand} == vorher
    assert not (ROOT / "artifacts/paper-testplan/v-kalibrierung-versiegelt.json").exists()
