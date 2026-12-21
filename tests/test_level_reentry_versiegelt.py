"""Fokussierte Regressionstests für scripts/level_reentry_versiegelt.py.

Der Integrationstest schreibt ausschliesslich in ein temporäres Verzeichnis.
Er prüft, dass der Lauf den Holdout versiegelt, die feste Stufe-1-Grenze
2023-12-31 bindet und weder Bericht noch config.toml oder Bestandsartefakte
verändert. Ohne lokale Bestandsdaten oder Artefakte wird er sauber übersprungen.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import level_reentry_pruefung as lr  # noqa: E402
import level_reentry_versiegelt as lrv  # noqa: E402
import orakel.kern.judge as judge  # noqa: E402
import stufe1_a_lauf as lauf  # noqa: E402

BERICHT_JSON = "artifacts/level-reentry-utc/level-reentry-pruefung.json"
BERICHT_MD = "artifacts/level-reentry-utc/level-reentry-pruefung.md"
BESTAND = {
    "config.toml": "7a5b53ddcea8123ff95c98633c7dedbf69c29c579480d91ab1d189b193ed17c2",
    "config/stufe1-utc.toml": "591ffe5d117c2b32d049d239dc32991f539cef455093a63c854dadce3007f043",
    "artifacts/level-reentry/level-reentry-pruefung.json": (
        "7c30cbf077546e3f36bc4c60e2849e1b8d91a5f1acde384be60d926d5e656ed0"
    ),
    "artifacts/level-reentry/level-reentry-pruefung.md": (
        "65e36fd2e4154e815b04426ca9ded49b9cd868a2f85c16edec47d442808ab17a"
    ),
    "artifacts/stufe1-pruefung/run-manifest-A-utc.json": (
        "190cbe6578636af2a2f6638f429326aa94855c1e4117e8574af83926b23061b9"
    ),
    "artifacts/stufe1-pruefung/lauf-A-utc.json": (
        "9aab56cc8b68a69e4a6487d6a9a836ae7efef12bc2af3a748a042268e898ee00"
    ),
    "artifacts/stufe1-pruefung/paare-A-utc.json": (
        "e79807fc7ac5c475b123f6467993360b9ae6dd8bc94205d37baf1282dee7975a"
    ),
    "artifacts/stufe1-pruefung/kandidaten-A-utc.json": (
        "8ceae296326c5a3dc23fa19513f4f1e14b3d2f6900b99836a7b81e01e760da42"
    ),
    "artifacts/stufe1-pruefung/universum-A-utc.json": (
        "6307e952d1003392aa1ddf0603911fe2f56d375e1eae012ccb4b091d2c1c8d13"
    ),
    "artifacts/stufe1-pruefung/qualitaet-A-utc.json": (
        "0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8"
    ),
    "artifacts/stufe1-pruefung/run-manifest-A.json": (
        "65799dee06b9917af94a1563abd8fdf303b67dd175f34cd8483a187cd9b243e2"
    ),
    "artifacts/stufe1-pruefung/qualitaet-A.json": (
        "8afc866735987cde287577dc67edde090743c5075068409786dc1fb6da39751f"
    ),
    "artifacts/stufe1-pruefung/kandidaten-A.json": (
        "efe5383cec65c13d3743c85c8be2978756767b3376c250d4e1e24befcefdec91"
    ),
    "artifacts/stufe1-pruefung/universum.json": (
        "c911ae1d253416c221f37479d47c9651cdd74412c51fdb94caa17e5fda46e809"
    ),
    "artifacts/stufe1-pruefung/lauf-A.json": (
        "48ea8891b22afb187ddbe3ab2d0411494cd182128bb35aaa99968015aad5872d"
    ),
    "artifacts/stufe1-pruefung/paare-A.json": (
        "37c4f773cf895269d77a12f1fa21e91838c75b3697fe451ee9c1801c7ef755a8"
    ),
    "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json": (
        "47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65"
    ),
}
BENCHMARK_FELDER = (
    "kaufen_halten_pct",
    "kaufen_halten_nur_deckel_pct",
    "kaufen_halten_gedeckelt_pct",
    "mehrwert_gegen_kaufen_halten_pct",
    "mehrwert_gegen_kaufen_halten_nur_deckel_pct",
    "mehrwert_gegen_kaufen_halten_gedeckelt_pct",
)


def _sha(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _fehlende_bestandspfade() -> list[str]:
    return [
        rel for rel in (*BESTAND, BERICHT_JSON, BERICHT_MD)
        if not (ROOT / rel).is_file()
    ]


TEXT_BESTAND = {"config.toml", "config/stufe1-utc.toml"}


def _bestand_sha(rel: str) -> str:
    pfad = ROOT / rel
    if rel in TEXT_BESTAND:
        return lauf.text_sha256_lf(pfad)
    return _sha(pfad)


def _pruefe_bestand() -> None:
    for rel, soll in BESTAND.items():
        assert (ROOT / rel).is_file(), f"Bestandsdatei fehlt: {rel}"
        assert _bestand_sha(rel) == soll, f"Bestands-Hash weicht ab: {rel}"


def test_versiegelter_lauf_auf_bc_schreibt_nur_tmp_und_schuetzt_bestand(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fehlend = _fehlende_bestandspfade()
    if fehlend:
        auswahl = ", ".join(fehlend[:5])
        rest = f" und {len(fehlend) - 5} weitere" if len(fehlend) > 5 else ""
        pytest.skip(f"Lokale Bestandsdaten/Artefakte fehlen: {auswahl}{rest}")
    _pruefe_bestand()
    vorher = {rel: _sha(ROOT / rel) for rel in (BERICHT_JSON, BERICHT_MD)}

    # Aufrufebene: Holdout-Öffnung ist verboten, der Richter bekommt nur
    # Entwicklung plus leere Sentinel-Zeile und kein Holdout-Urteil.
    def verboten(*_args, **_kwargs):
        raise AssertionError("pruefe_holdout darf nicht aufgerufen werden")

    monkeypatch.setattr(judge, "pruefe_holdout", verboten)
    monkeypatch.setattr(lr, "pruefe_holdout", verboten)
    original_bewerte = lrv.beurteile_walk_forward
    aufrufe: list[tuple[str, Any, Any, Any]] = []

    def bewerte_spy(df, symbol, strategie, cfg, grenzen):
        ergebnis = original_bewerte(df, symbol, strategie, cfg, grenzen)
        aufrufe.append((symbol, df.copy(), cfg, ergebnis))
        return ergebnis

    monkeypatch.setattr(lrv, "beurteile_walk_forward", bewerte_spy)
    ausgabe = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", [
        "level_reentry_versiegelt.py",
        "--symbol", "BC",
        "--arbeiter", "1",
        "--ausgabe", str(ausgabe),
    ])

    assert lrv.main() == 0

    assert len(aufrufe) == 1
    symbol_aufruf, df_aufruf, cfg_aufruf, urteil_aufruf = aufrufe[0]
    assert symbol_aufruf == "BC"
    assert cfg_aufruf["validierung"].get("holdout_grenze") == "2023-12-31"
    assert not urteil_aufruf.holdout
    assert urteil_aufruf.holdout_bestanden is None
    assert urteil_aufruf.holdout_zugriff_id is None
    assert len(df_aufruf) >= 2
    sentinel = df_aufruf.iloc[-1]
    assert str(sentinel["ts"])[:19] >= "2024-01-01 00:00:00"
    assert all(
        sentinel[spalte] != sentinel[spalte]
        for spalte in ("open", "high", "low", "close", "volume")
    )
    entwicklung = df_aufruf.iloc[:-1]
    assert str(entwicklung["ts"].iloc[-1])[:19] < "2024-01-01 00:00:00"
    assert all(
        entwicklung[spalte].notna().all()
        for spalte in ("open", "high", "low", "close", "volume")
    )

    _pruefe_bestand()
    for rel, wert in vorher.items():
        assert _sha(ROOT / rel) == wert, f"Bericht wurde verändert: {rel}"
    json_pfad = ausgabe / "level-reentry-pruefung.json"
    md_pfad = ausgabe / "level-reentry-pruefung.md"
    assert json_pfad.is_file()
    assert md_pfad.is_file()
    bericht = json.loads(json_pfad.read_text(encoding="utf-8"))
    md = md_pfad.read_text(encoding="utf-8")

    assert bericht["schema"] == "level-reentry-pruefung.v1"
    assert bericht["datenversion"] == "utc"
    assert bericht["strategie"] == "level_reentry"
    assert bericht["zeitrahmen"] == "H1"
    assert bericht["symbole"] == ["BC"]
    assert len(bericht["kandidaten"]) == 1
    assert "2023-12-31" in bericht["datenquelle"]
    assert "h1-utc" in bericht["datenquelle"]

    holdout = bericht["holdout"]
    assert holdout["holdout_grenze"] == "2023-12-31"
    assert holdout["entwicklung_bis_exklusiv_utc"] == "2024-01-01T00:00:00Z"
    assert holdout["holdout_beginn_utc"] == "2024-01-01T00:00:00Z"
    assert holdout["holdout_geoeffnet"] is False
    assert holdout["holdout_preise_an_richter"] is False
    assert holdout["seite_b_geoeffnet"] is False
    assert bericht["bindung"]["manifest"]["sha256"] == _sha(
        ROOT / "artifacts/stufe1-pruefung/run-manifest-A-utc.json"
    )
    assert bericht["bindung"]["config"]["datei"] == "config.toml"
    assert bericht["bindung"]["config"]["text_sha256_lf"] == lauf.text_sha256_lf(
        ROOT / "config.toml"
    )
    assert bericht["bindung"]["werkzeug"]["datei"] == "scripts/level_reentry_versiegelt.py"
    assert bericht["bindung"]["werkzeug"]["text_sha256_lf"] == lauf.text_sha256_lf(
        ROOT / "scripts/level_reentry_versiegelt.py"
    )

    eintrag = bericht["kandidaten"][0]
    assert eintrag["symbol"] == "BC"
    assert eintrag["urteil"] == "bestanden"
    assert eintrag["parameter"] is not None
    assert eintrag["bis"] < "2024-01-01 00:00:00"
    assert eintrag["walk_forward_fenster"]
    for fold in eintrag["walk_forward_fenster"]:
        for feld in ("train_von", "train_bis", "test_von", "test_bis"):
            assert str(fold.get(feld, ""))[:10] < "2024-01-01"

    ho = eintrag["holdout"]
    assert ho["geoeffnet"] is False
    assert ho["bestanden"] is None
    assert ho["zeitraum"] == {"von": "2024-01-01 00:00:00", "bis": ""}
    assert set(ho["kennzahlen"]) == set(lr.KENNZAHLEN)
    assert all(wert is None for wert in ho["kennzahlen"].values())
    assert all(ho.get(feld) is None for feld in BENCHMARK_FELDER)

    assert [float(s["faktor"]) for s in eintrag["kosten_stress"]] == [
        1.0, 2.0, 4.0, 8.0,
    ]
    for stufe in eintrag["kosten_stress"]:
        assert set(stufe["holdout"]) == set(lr.KENNZAHLEN)
        assert stufe["holdout_geoeffnet"] is False
        assert all(wert is None for wert in stufe["holdout"].values())

    z = bericht["zusammenfassung"]
    assert z["kandidaten"] == 1
    assert z["symbole"] == 1
    assert z["bestanden"] == 1
    assert z["abgelehnt"] == 0
    assert z["ohne_parameter"] == 0
    assert z["achtfach_holdout_positiv"] == 0
    assert z["schlaegt_kaufen_halten"] == 0
    assert z["schlaegt_kaufen_halten_nur_deckel"] == 0
    assert z["schlaegt_kaufen_halten_gedeckelt"] == 0
    assert z["walk_forward_trades"] == int(
        eintrag["walk_forward"].get("trades") or 0
    )

    assert "Versiegelter Holdout" in md
    assert "2023-12-31" in md
    assert "WF-Urteil (Entwicklung)" in md
    assert "(versiegelt)" in md


def test_versiegeltes_werkzeug_verweigert_fremde_holdout_grenze(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = SimpleNamespace(datenversion="utc", holdout_grenze="2023-12-30")
    monkeypatch.setattr(lrv.lauf, "lade_kontext", lambda **_kwargs: fake)
    monkeypatch.setattr(sys, "argv", [
        "level_reentry_versiegelt.py", "--symbol", "BC", "--ausgabe", "unbenutzt",
    ])
    with pytest.raises(SystemExit, match="2023-12-31"):
        lrv.main()

    fake_kontext = SimpleNamespace(auswahl={"BC": {}}, holdout_grenze="2023-12-30")
    with pytest.raises(RuntimeError, match="Feste Holdout-Grenze verletzt"):
        lrv._pruefe_symbol_versiegelt(fake_kontext, "BC", ROOT, "Nasdaq")


def test_datenklasse_hat_keinen_stillen_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = SimpleNamespace(binding={"datenversion": {}})

    def profil_kaputt():
        raise SystemExit("Profil ungültig")

    monkeypatch.setattr(lrv.dv, "lade_datenversion", profil_kaputt)
    with pytest.raises(SystemExit, match="Datenklasse nicht bestimmbar"):
        lrv._klasse(fake)

    monkeypatch.setattr(
        lrv.dv, "lade_datenversion", lambda: SimpleNamespace(klasse=""),
    )
    with pytest.raises(SystemExit, match="Datenklasse nicht bestimmbar"):
        lrv._klasse(fake)

    monkeypatch.setattr(
        lrv.dv, "lade_datenversion", lambda: SimpleNamespace(klasse="Nasdaq"),
    )
    assert lrv._klasse(fake) == "Nasdaq"
    assert lrv._klasse(
        SimpleNamespace(binding={"datenversion": {"klasse": "Andere"}})
    ) == "Andere"

    leerer_kontext = SimpleNamespace(
        auswahl={"BC": {}}, holdout_grenze="2023-12-31",
    )
    with pytest.raises(RuntimeError, match="Datenklasse fehlt"):
        lrv._pruefe_symbol_versiegelt(leerer_kontext, "BC", ROOT, "")


def test_markdown_anpassungen_werfen_bei_veralteter_vorlage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert lrv._ersetze_markdown("a b", "a", "x", "Test") == "x b"
    with pytest.raises(lrv.MarkdownAnpassungFehler, match="genau 1 Treffer"):
        lrv._ersetze_markdown("a a", "a", "x", "Test")
    with pytest.raises(lrv.MarkdownAnpassungFehler, match="genau 1 Treffer"):
        lrv._ersetze_markdown("b", "a", "x", "Test")

    text = "### BC · bestanden\n### AAL · abgelehnt\n"
    neu = lrv._markdown_urteilsueberschriften(text, 1)
    assert "### BC · bestanden (WF-Entwicklung)" in neu
    with pytest.raises(
        lrv.MarkdownAnpassungFehler,
        match="erwartet 2 Treffer, gefunden 1",
    ):
        lrv._markdown_urteilsueberschriften(text, 2)

    monkeypatch.setattr(
        lrv.lr, "rendere_markdown", lambda _bericht: "# Titel\n\nKein Abschnitt\n",
    )
    with pytest.raises(lrv.MarkdownAnpassungFehler, match="Hinweis vor Regeln"):
        lrv._markdown({"kandidaten": []})


@pytest.mark.parametrize(
    "binding",
    [
        {},
        {"datenversion": {}},
        {"datenversion": "kein-objekt"},
        {"datenversion": {"manifest": ""}},
        {"datenversion": {"manifest": None}},
        {"datenversion": {"manifest": "umrechnungsmanifest-A.json"}},
        {"datenversion": {"manifest": str(ROOT / "manifest.json")}},
        {"datenversion": {"manifest": str(ROOT.parent / "ausserhalb.json")}},
        {"datenversion": {"manifest": "../ausserhalb.json"}},
        {"datenversion": {"manifest": str(Path(ROOT.anchor) / "manifest.json")}},
    ],
)
def test_datenordner_ohne_manifestbindung_bricht_ab(
    binding: dict[str, Any],
) -> None:
    with pytest.raises(
        SystemExit, match="Datenordner nicht aus der Manifestbindung ableitbar",
    ):
        lrv._daten_ordner_rel(SimpleNamespace(binding=binding))


@pytest.mark.parametrize(
    "manifest",
    [
        str(ROOT / "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json"),
        "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json",
    ],
)
def test_datenordner_wird_aus_repo_internem_manifest_abgeleitet(
    manifest: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    kontext = SimpleNamespace(binding={"datenversion": {"manifest": manifest}})
    assert lrv._daten_ordner_rel(kontext) == "daten/stufe1/prepared/h1-utc"
    assert lrv._daten_ordner_pfad(kontext) == (
        ROOT / "daten/stufe1/prepared/h1-utc"
    )


def test_schreiben_atomar_hinterlaesst_bei_schreibfehler_nichts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ausgabe = tmp_path / "neu" / "ausgabe"
    original = Path.write_text

    def schreibe(self: Path, *args: Any, **kwargs: Any) -> int:
        if self.name.endswith(".md.tmp"):
            raise OSError("Datenträger voll")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", schreibe)
    with pytest.raises(OSError, match="Datenträger voll"):
        lrv._schreibe_bericht_atomar(ausgabe, "{}\n", "# Bericht\n")
    assert not (tmp_path / "neu").exists()


def test_schreiben_atomar_stellt_alte_dateien_bei_replacefehler_wieder_her(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ausgabe = tmp_path / "ausgabe"
    ausgabe.mkdir()
    json_pfad = ausgabe / "level-reentry-pruefung.json"
    md_pfad = ausgabe / "level-reentry-pruefung.md"
    json_pfad.write_text("alt-json\n", encoding="utf-8")
    md_pfad.write_text("alt-md\n", encoding="utf-8")
    original = Path.replace

    def ersetze(self: Path, ziel: Path) -> Path:
        if self.name == "level-reentry-pruefung.md.tmp":
            raise OSError("Ersetzen fehlgeschlagen")
        return original(self, ziel)

    monkeypatch.setattr(Path, "replace", ersetze)
    with pytest.raises(OSError, match="Ersetzen fehlgeschlagen"):
        lrv._schreibe_bericht_atomar(ausgabe, "neu-json\n", "neu-md\n")
    assert json_pfad.read_text(encoding="utf-8") == "alt-json\n"
    assert md_pfad.read_text(encoding="utf-8") == "alt-md\n"
    assert sorted(p.name for p in ausgabe.iterdir()) == [
        "level-reentry-pruefung.json",
        "level-reentry-pruefung.md",
    ]


def test_schreiben_atomar_ersetzt_beide_dateien(
    tmp_path: Path,
) -> None:
    ausgabe = tmp_path / "ausgabe"
    lrv._schreibe_bericht_atomar(ausgabe, "erste-json\n", "erste-md\n")
    lrv._schreibe_bericht_atomar(ausgabe, "zweite-json\n", "zweite-md\n")
    assert (ausgabe / "level-reentry-pruefung.json").read_text(
        encoding="utf-8",
    ) == "zweite-json\n"
    assert (ausgabe / "level-reentry-pruefung.md").read_text(
        encoding="utf-8",
    ) == "zweite-md\n"
    assert sorted(p.name for p in ausgabe.iterdir()) == [
        "level-reentry-pruefung.json",
        "level-reentry-pruefung.md",
    ]


def test_main_schreibt_bei_markdownfehler_nichts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    strategie = SimpleNamespace(name="level_reentry", beschreibung="Test", grid=())
    kontext = SimpleNamespace(
        datenversion="utc",
        holdout_grenze="2023-12-31",
        holdout_beginn_utc="2024-01-01T00:00:00Z",
        cfg={
            "validierung": {"holdout_grenze": "2023-12-31"},
            "paper": {"order_freigabe": False},
        },
        strategien={"level_reentry": strategie},
        symbole_a=["BC"],
        auswahl={"BC": {}},
        binding={
            "manifest": {"sha256": "0" * 64},
            "config_text_sha256_lf": "0" * 64,
            "datenversion": {
                "klasse": "Nasdaq",
                "manifest": str(
                    ROOT / "daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json"
                ),
                "profil": str(ROOT / "config/stufe1-utc.toml"),
                "qualitaet_pfad": str(
                    ROOT / "artifacts/stufe1-pruefung/qualitaet-A-utc.json"
                ),
            },
        },
    )
    monkeypatch.setattr(lrv.lauf, "lade_kontext", lambda **_kwargs: kontext)
    monkeypatch.setattr(
        lrv,
        "_pruefe_symbol_versiegelt",
        lambda *_args, **_kwargs: {
            "symbol": "BC",
            "urteil": "bestanden",
            "parameter": {"lookback": 20},
            "walk_forward": {"trades": 0},
        },
    )

    monkeypatch.setattr(
        lr,
        "rendere_markdown",
        lambda _bericht: "# Titel\n\nVorlage ohne erwartete Anker\n",
    )
    ausgabe = tmp_path / "ausgabe"
    monkeypatch.setattr(sys, "argv", [
        "level_reentry_versiegelt.py",
        "--symbol", "BC",
        "--ausgabe", str(ausgabe),
    ])
    with pytest.raises(lrv.MarkdownAnpassungFehler, match="Hinweis vor Regeln"):
        lrv.main()
    assert not ausgabe.exists()
