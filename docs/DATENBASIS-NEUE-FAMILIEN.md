# Datenbasis für neue Familien: O-pre-Sperre, O-post-Entwicklung und A-Fenster 2024–2026

**Stand:** 22. Dezember 2026

**Status:** Schritt 2 des [Paper-Testplans](PAPER-TESTPLAN-TRADING-VIDEOS.md),
Datenbasis-Entscheidung nach Abschnitt 4.1 schriftlich festgehalten. Schritt 6
hat für OF-1/OF-2 die reine Setup-Häufigkeit auf der O-post-Entwicklung bis
31.12.2023 gezählt. Die Strategieimplementierung am 22.12.2026 hat OF-1/OF-2 als getrennte
H1-Strategien `of1_sweep` und `of2_lvn` in `orakel/kern/strategies.py`
implementiert (explizit über `strategien(cfg, mit_of=True)` beziehungsweise
`of_strategien(cfg)`; das alte Stufe-1-H1-Raster bleibt unverändert) und mit
`tests/test_of_strategien.py` fokussiert getestet. Am 22.12.2026 wurden vor dem
Walk-Forward 3.354 unveränderliche OF-Registerzeilen (559 Symbole × 6
Varianten, je Holdout-Budget 1) in `orakel.db` angelegt und danach der
Entwicklungs-Walk-Forward auf der O-post-Entwicklung bis 31.12.2023 gerechnet:
3.354 Richter-Prüfungen (je registriertem Kandidaten Symbol × Variante eine),
165 bestanden, 3.189 abgelehnt, 2.286 ohne Parameter, 0 Holdout-Öffnungen.
Es wurden keine Holdout-Kerzen ausgewertet, keine Daten
oder `config.toml` geändert, keine Order angelegt und keine V-Ergebnisse
verwendet. **Paper only:** `order_freigabe = false` bleibt unverändert; es gibt
keinen Broker-Aufruf und keinen Live-Order-Pfad.

**Grundlage:** [Dateninventur](DATENINVENTUR-PAPER-TESTPLAN.md),
[Stufe-1-A-UTC-Loader](STUFE1-A-UTC-LOADER.md), gebundenes
Umrechnungsmanifest und Qualitätsbericht der Seite A.

## 1. Entscheidung

| Gegenstand | Festlegung | Status |
| --- | --- | --- |
| O-pre (10.09.2003–vor 24.11.2014) | **Gesperrt.** 13.462.754 Zeilen in 1.039 Dateien; `UNVERIFIED`, `gesperrt_bis_freigabe`. Keine Nutzung durch neue Familien, keine Freigabe, keine Umgehung. | unverändert gesperrt |
| O-post-Entwicklung | **Freie Entwicklungsbasis neuer Familien:** O-post-Zeilen mit UTC-Zeitstempel vor 01.01.2024, 17.021.258 Zeilen. Nutzung nur mit Flag `altbestand_serverregel_bestaetigt`. | gebunden |
| A-Fenster 2024–2026 | **Eigenes, versiegeltes Holdout-Fenster:** 01.01.2024 00:00 UTC bis 11.12.2026 21:00 UTC, 6.018.284 Zeilen. Separates Manifest mit eigenem SHA-256; keine Holdout-Kerze gelesen. | versiegelt |
| Seite B | Ungelesen; für neue Familien unzulässig. Stufe-1-A-Lauf und seine Artefakte bleiben unberührt. | versiegelt |
| Alter Holdout der 8 H1-Symbole | AAPL, AMD, AMZN, CSCO, INTC, IWM, JPM, KO: verbraucht; nicht Teil neuer Familien. | ausgeschlossen |
| OF-1/OF-2 | Entwicklung ausschliesslich O-post bis 31.12.2023; Holdout ausschliesslich das gebundene A-Fenster; Symboluniversum 559 Symbole. | vorab registriert (Dokument); Schritt 6: reine Setup-Häufigkeit gezählt, alle sechs Varianten machbar; Strategieimplementierung am 22.12.2026: als getrennte H1-Strategien `of1_sweep`/`of2_lvn` implementiert und fokussiert getestet; 3.354 OF-Registerzeilen (Budget 1) angelegt; Entwicklungs-Walk-Forward: 3.354 Prüfungen, 165 bestanden, 3.189 abgelehnt, Holdout zu |
| V-1/V-2 | Genau ein liquider Markt: **GLD** aus Seite A. Entwicklung 12.505 O-post-Zeilen bis 31.12.2021, versiegeltes Kalibrierungsfenster 3.506 O-post-Zeilen 2022–2023. Das A-Fenster bleibt dabei unberührt. | Schritt 5: Entwicklung ausgewertet, `nicht_kalibriert` (ungültige Prognosen); versiegeltes Fenster zu |

Die Entscheidung nach Abschnitt 4.1 lautet damit: **O-post-Entwicklung für
neue Familien, separates Manifest für das A-Fenster 2024–2026 als versiegelter
Holdout, O-pre gesperrt, Seite B unberührt.** Ein späterer Wechsel der Datenbasis
nach dem ersten Blick auf Ergebnisse ist unzulässig.

## 2. Gebundene Quellen und Hashes

| Datei / Bezug | SHA-256 |
| --- | --- |
| `daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json` | `47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65` |
| `artifacts/stufe1-pruefung/qualitaet-A-utc.json` | `0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8` |
| `config/stufe1-utc.toml` | `26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3` |
| `config.toml` (Rohdatei) | `950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055` |
| A-UTC-Ziel gesamt (`ziel.sha256_gesamt`) | `500bf20e3f0c0b8ec5b35dfae34b214ef801c781b18d6fc6521030cb57e13899` |
| A-UTC Nicht-`ts` gesamt | `7cda8430e73f67e2314bfe85fda8502cc33126651e9ce4293d86ee0541e2fddf` |
| Quellaggregat (`quelle.sha256_gesamt`) | `aca57b795555f3150cd437d30f1b881a3bbb62a4392c0582c991090ba75bdc50` |
| `artifacts/stufe1-pruefung/kandidaten-A-utc.json` | `8ceae296326c5a3dc23fa19513f4f1e14b3d2f6900b99836a7b81e01e760da42` |

Alle 1.206 Dateien sind im Umrechnungsmanifest mit Ziel-SHA-256,
Nicht-`ts`-SHA-256, Zeilen, Segmenten und UTC-Grenzen gebunden; der
Qualitätsbericht bestätigt diese Bindungen und meldet 0 Fehler. Die
Einzelbindung je Symbol steht im A-Fenster-Manifest.

## 3. A-Fenster 2024–2026 als separates Manifest

- **Datei:** `artifacts/paper-testplan/a-fenster-2024-2026-manifest.json`
- **SHA-256:** `82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3`
- **Schema:** `paper-testplan-a-fenster.v1`
- **Ablage:** `artifacts/paper-testplan/SHA256SUMS` führt die Hashes aller
  fünf Schritt-2-Artefakte.

Das Manifest wurde ausschliesslich aus dem gebundenen Umrechnungsmanifest und
dem Qualitätsbericht erzeugt. Es wurde keine Holdout-Datei entpackt oder
inhaltlich gelesen; die Bindung je Datei stammt aus den beiden gebundenen
Quellen. Je Symbol enthält das Manifest Datei, Ziel- und Nicht-`ts`-SHA-256,
Zeilen, `dev_n`, Segmente O-pre/O-post/N, O-post-Entwicklung, O-post-Anteil im
A-Fenster, A-Fenster-Zeilen, UTC-Grenzen und die Qualitätswarnungen.

| Summe | Wert |
| --- | ---: |
| Dateien (Seite A) | 1.206 |
| Zeilen gesamt | 36.502.296 |
| Zeilen bis 31.12.2023 (`dev_n`) | 30.484.012 |
| davon O-pre (gesperrt) | 13.462.754 in 1.039 Dateien |
| davon O-post-Entwicklung (frei mit Flag) | 17.021.258 |
| O-post gesamt | 18.369.332 |
| O-post im A-Fenster (ab 2024) | 1.348.074 |
| N ab 03.09.2024 (vollständig im A-Fenster) | 4.670.210 |
| **A-Fenster 2024–2026 gesamt** | **6.018.284** |
| Holdout geöffnet | nein (`holdout_geoeffnet = false`) |
| Seite B geöffnet | nein (`seite_b_geoeffnet = false`) |
| Holdout-Kerzen gelesen | nein (`holdout_kerzen_gelesen = false`) |

Das Manifest wiederholt die O-pre-Sperre ausdrücklich: Status `UNVERIFIED`,
Nutzung `gesperrt_bis_freigabe`, keine Ausnahme. Für das A-Fenster gilt:
Versiegelung, eine Öffnung je Kandidat, Protokollzeile vor der Rechnung,
fail-closed, kein Nachrücken.

## 4. Symboluniversum für OF-1 und OF-2

Das Universum ist aus den gebundenen Metadaten (Manifest und
Qualitätsbericht) vorab festgelegt, ohne Kerzen zu lesen:

1. Symbol in Seite A (1.206 Dateien).
2. Nicht in den acht alten verbrauchten H1-Symbolen (die acht sind nicht
   Teil der Seite-A-Dateien und werden zusätzlich ausgeschlossen).
3. O-post-Entwicklung ≥ **8.000** H1-Kerzen (`dev_n − O-pre`).
4. A-Fenster ≥ **2.000** H1-Kerzen (`zeilen − dev_n`).
5. Qualitätsbericht `ok = true` und keine Fehler.
6. Keine Qualitätswarnung ausser der bei allen 1.206 Reihen vorhandenen
   Warnung „Lücken im Zeitraster“; also keine Sprung-, Jahreslücken- oder
   Veraltet-Warnung.

**Ergebnis:** **559 Symbole**. Kanonischer Hash der sortierten Symbolliste
(SHA-256 über `json.dumps(liste, ensure_ascii=False, separators=(",", ":"))`):
`a18f2e1b6ed738cd8ced747b3b3d1e43d0c110ac0621a8b4ebfc084f0f27e8e9`.

Ausschlussbilanz (überschneidungsfrei): 6 nur unter den
Mindestzeilenzahlen, 62 unter Mindestzeilenzahlen und mit Störwarnung, 579 nur
mit Störwarnung (624 mit Sprungwarnung, 148 mit fehlenden Kalenderjahren, 12
veraltet; Mehrfachnennungen möglich), zusammen 647 ausgeschlossen und 559
aufgenommen. Der Stufe-1-Liquiditätsfilter (Umsatz/Preis) ist nicht Teil von
Schritt 2, weil er Kerzen lesen würde; die 559 Symbole sind die vorab
gebundene Grundgesamtheit. Es gibt keine Symbolauswahl nach Ergebnissen.

**Bekannte Einschränkungen:** Die systemische Lücke 01.–13.08.2025 liegt im
A-Fenster (1.200+ Reihen) und wird nicht gefüllt oder korrigiert. Das
Spread-Feld ist in der gebundenen Basis unzuverlässig; der optionale
Spread-Filter bleibt in OF-1/OF-2 aus. Die Lückenwarnung im Zeitraster betrifft
alle Reihen (Wochenenden/Feiertage). Vor dem ersten OF-Lauf werden die
Dateihashes und Kerzenregeln beim Laden erneut gegen die Bindung geprüft.

## 5. Markt und Fenster für V-1 und V-2

Für die Kalibrierungsstudien wird genau ein liquider Markt gewählt: **GLD**
(SPDR Gold Shares ETF, Seite A, Nasdaq, H1 UTC). GLD ist der untersuchte
Markt selbst und kein ES/NQ- oder US500-Ersatz; Abschnitt 6.2 verlangt „genau
ein liquider Markt und H1-Zeitrahmen, für den die Dateninventur genügend
Historie zeigt“. Der US500-Roh-H1-Bestand ist ungebunden (Zeitbasis,
Tagesbalken 2012–2015, kein Qualitätsbericht); ES/NQ und Optionen fehlen. GLD
erfüllt die Bindung und Historie: 0 Fehler im Qualitätsbericht, keine
Sprung-, Jahreslücken- oder Veraltet-Warnung (nur die universelle
Lückenwarnung), 1.753–1.771 H1-Kerzen je Jahr 2015–2021 und genügend Historie
für 600er-Rollfenster in Entwicklung und versiegeltem Fenster.

**Liquiditätsnachweis aus dem Entwicklungsteil** (letzte 2.000
O-post-Entwicklungskerzen vor 31.12.2021, 2020-11-12 bis 2021-12-31, 286
Handelstage; versiegeltes Fenster und Holdout nicht gelesen): Median-
Schlusskurs **168,32 USD** (157,42–183,04), Median **14.977 Ticks je
Handelstag** (5.606–55.808; Summe `tick_volume` je Tag). `real_volume` ist im
O-post unplausibel skaliert und wird nicht als Umsatz verwendet; `tick_volume`
ist ein Aktivitätsmass, kein Umsatz.

| Merkmal | Wert |
| --- | --- |
| Datei | `daten/stufe1/prepared/h1-utc/Nasdaq/GLD.csv.gz` |
| Ziel-SHA-256 | `d900d050f869592679bdac9752debfe95aa8e94acb474d416c5d20ee1b76e602` |
| Nicht-`ts`-SHA-256 | `0552512338c96f51fe4ae8e705e1024e3a927b6a0f3b2f4bd065fcdccb8222c1` |
| Zeilen gesamt | 39.009 |
| Segmente | O-pre 17.630, O-post 17.187, N 4.192 |
| O-post-Entwicklung vor 2024 | 16.011 |
| A-Fenster 2024–2026 | 5.368 (1.176 O-post + 4.192 N) |
| V-1/V-2 Entwicklung | **12.505** O-post-Zeilen mit UTC < 01.01.2022 |
| V-1/V-2 versiegeltes Kalibrierungsfenster | **3.506** O-post-Zeilen 01.01.2022–31.12.2023 |
| V-1b Entwicklungsfenster (freigegeben 25.12.2026) | **3.506** O-post-Zeilen 01.01.2022–31.12.2023, 501 Handelstage (2022: 251, 2023: 250) |

Die V-Fenster werden aus dem freien O-post-Teil vor 2024 geschnitten
(16.011 − 1.757 − 1.749 = 12.505; 1.757 + 1.749 = 3.506). Damit bleiben
O-pre gesperrt, das A-Fenster 2024–2026 für OF-1/OF-2 versiegelt und Seite B
unberührt. Die Mindestvorgaben (mindestens 2.000 Entwicklungszeilen und
mindestens 600 versiegelte Zeilen, jedes 600er-Fenster vollständig) sind
erfüllt; die Fenster werden nicht verkürzt.

**Trennregel:** Das V-Kalibrierungsfenster 2022–2023 (3.506 Zeilen) liegt
innerhalb der O-post-Entwicklung von OF-1/OF-2. Es ist ausschliesslich
Kalibrierungs-Sperrfenster für V-1/V-2 und kein Holdout für OF; V-Ergebnisse
dürfen nicht zur Auswahl oder Änderung von OF-Regeln, Parametern oder Symbolen
verwendet werden. Das A-Fenster 2024–2026 bleibt exklusiv für den OF-Holdout
versiegelt.

**Nachtrag 25.12.2026 — V-1b (HAR-RV auf GLD-H1):** Gianluca hat das Fenster
**2022–2023 für GLD als Entwicklungsfenster freigegeben**. V-1b ersetzt V-1/V-2
als Volatilitäts-Ansatz; die alten Protokolle, Artefakte und Skripte bleiben
unverändert als `nicht_kalibriert` dokumentiert. Es gibt **kein neues Holdout**;
Seite B und das A-Fenster 2024–2026 bleiben versiegelt, O-pre bleibt gesperrt.
Die Zeitbasis des Fensters ist sauber (3.506 Zeilen, 501 Handelstage, 500 Tage
mit 7 und ein Tag mit 6 H1-Kerzen, 13–20 UTC, lückenlose Stunden innerhalb des
Tages, 0 OHLC-Fehler). **Das Spread-Feld ist in allen 3.506 Zeilen exakt 0.0**
und damit unbrauchbar; es gibt keine empirische Spread-Aussage, die
Handelsprobe nutzt `config.toml [kosten]` ohne zusätzlichen Spread plus
Kostenstufen 1×/2×/4×/8×. HAR-RV (Tages-RV aus H1-Renditen innerhalb des UTC-Tages,
Log-OLS 2022 auf 229 Paaren, out-of-sample 2023 auf 250 Tagen): QLIKE-Skill
**0,5748**, Spearman **0,2142**, Log-R² **0,0642** — Kalibrierungskriterien
bestanden. Mechanische Long-only-Bracket-Probe (k=1,0, 100 Stück, Stop-zuerst,
Gebühren und Slippage): 250 Trades, 1× brutto −0,68 bps, netto **−5,79 bps** je
Trade (Random-Walk-Baseline netto −6,12 bps), 2×/4×/8× netto −10,90/−21,12/
−41,56 bps — Handelsprobe **nicht bestanden**. Gesamtstatus
`kalibrierung_bestanden_aber_handelsprobe_nicht_bestanden`; Entwicklungsevidenz,
kein Holdout-Nachweis, keine Order. Protokoll:
[KALIBRIERUNGSPROTOKOLL-V-1b.md](KALIBRIERUNGSPROTOKOLL-V-1b.md).

**Entscheidungen Gianluca (25.12.2026):**

1. V-1b läuft als **reine Volatilitäts- und Risikoinformation** weiter; kein Handelssignal, keine Strategiebasis.
2. **Keine V-3-Anmeldung**, solange kein neues, unberührtes Datenfenster freigegeben ist.
3. Das **Kostenmodell aus `config.toml [kosten]` ohne Spread** wird akzeptiert. Das Spread-Feld fehlt im GLD-Fenster 2022–2023 (alle 3.506 Zeilen 0,0); die Kosten stammen aus der Config plus Stressstufen 1×/2×/4×/8×.
4. **2022–2023 bleibt verbraucht.** Das A-Fenster 2024–2026 und Seite B bleiben zu, bis Gianluca ausdrücklich etwas Neues freigibt.

Sperren, Risikogrenzen und `config.toml` bleiben unverändert. Kein neuer Lauf auf 2022–2023.

## 6. Artefakte und Hashes

| Artefakt / Dokument | SHA-256 |
| --- | --- |
| `artifacts/paper-testplan/a-fenster-2024-2026-manifest.json` | `82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3` |
| `artifacts/paper-testplan/praeregistrierung-OF-1.json` | `8d2293d3ba0fe0b615026bb721a45ee0809d062da07d2651c216750884e0161c` |
| `artifacts/paper-testplan/praeregistrierung-OF-2.json` | `f1125b51bc1c05bb0d6a520cdff66adb7dc6e2914a88babd74fc716bf26db3ce` |
| `artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json` | `85f00777ca10b5f0d3e1d0d573ba8e7b7bc80f9cf7d7229655b4374299a5efb6` |
| `artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json` | `02016affaf8af51abf18c144829f7203a8d2728a6a04c1cb5f68df88702bbc4b` |
| `artifacts/paper-testplan/kalibrierungsprotokoll-V-1b.json` | `1e986f3df571e5371f34acff66c0ae86045b11f043557b02e8dcb0bd899b3e14` |
| `artifacts/paper-testplan/v1b-har-rv-entwicklung.json` | `284e7b6ca6f121a58c7d29aeaf4a411d49968243afe5aa225ffe109f06d16ed0` |
| `artifacts/paper-testplan/v1b-har-rv-entwicklung.md` | `b317c1d6058862080d9e0ca34bddbc67afe2f876c73f9eb79e0095e76ce4b4ea` |
| `artifacts/paper-testplan/v1b-har-rv-entwicklung.sha256` | `8fc1cb22806620550f41da9ec375bede49cb6703cea05aefee544759378a2350` |
| `artifacts/paper-testplan/v-kalibrierung-entwicklung.json` | `4890668a039f4bb8584271e91180c068cdc727d5faceab2efdae84f79e99e033` |
| `artifacts/paper-testplan/v-kalibrierung-entwicklung.md` | `2076a7e9b1de33dd2531d9fc99a0023a908c0eaf5f853102c3bad21e6b3e7f84` |
| `artifacts/paper-testplan/v-kalibrierung-entwicklung.sha256` | `b4404589eeba892c7427a34885e6176fd944f17b13a584f4c6af6b63e79452e4` |
| `artifacts/paper-testplan/of-setup-haeufigkeit-entwicklung.json` | `3e4302f123cad978549cae90a40636f419fa4da02e4e4e921e3a0c79b485867a` |
| `artifacts/paper-testplan/of-setup-haeufigkeit-entwicklung.md` | `4b4fa19561564073431cc5230aab4492fa37d27e7c9b0ed8c33abc890b1d66d0` |
| `artifacts/paper-testplan/of-setup-haeufigkeit-entwicklung.sha256` | `0c58bed275cb0b5a466d29e04e9b83138a93c03c6a9371a706f8be967ec54d3f` |
| `artifacts/paper-testplan/of-experimentregistrierung.json` | `a8f1388c5d9e1753bfa8eae17f1c422e6fd3014d9b9acb01f14ca06693811710` |
| `artifacts/paper-testplan/of-experimentregistrierung.sha256` | `71928539b94e82db1da3e28944ee37c839fc57ff393c0a459dccb76a3e617d46` |
| `artifacts/paper-testplan/of-entwicklung-walk-forward.json` | `3d0662f5718ff0a1a1f3b90e6399db5506bde0289b833f77665f723e38281790` |
| `artifacts/paper-testplan/of-entwicklung-walk-forward.md` | `0772b255df2a093656b71345919aea1a7f553b9849b41698c700a212f5f3ca76` |
| `artifacts/paper-testplan/of-entwicklung-walk-forward.sha256` | `2cb6ba7c0718b2496731f64b802bb83cb2c6f6d126dfc78401d4270993a19829` |
| [Präregistrierung OF-1](PRAEREGISTRIERUNG-OF-1.md) | Dokument |
| [Präregistrierung OF-2](PRAEREGISTRIERUNG-OF-2.md) | Dokument |
| [Kalibrierungsprotokoll V-1](KALIBRIERUNGSPROTOKOLL-V-1.md) | Dokument |
| [Kalibrierungsprotokoll V-2](KALIBRIERUNGSPROTOKOLL-V-2.md) | Dokument |
| [Entwicklungsprotokoll V-1b](KALIBRIERUNGSPROTOKOLL-V-1b.md) | Dokument |

Die Artefakte liegen unter `artifacts/paper-testplan/` (gitignoriert). Die
Hashes der Schritt-2-Artefakte sind hier und in
`artifacts/paper-testplan/SHA256SUMS` festgehalten; der V-Bericht aus Schritt 5
hat einen eigenen Sidecar `v-kalibrierung-entwicklung.sha256`, der OF-Setup-Bericht
aus Schritt 6 den Sidecar `of-setup-haeufigkeit-entwicklung.sha256`; der
OF-Registrierungsbericht und der OF-Walk-Forward-Bericht vom 22.12.2026 haben die
Sidecars `of-experimentregistrierung.sha256` beziehungsweise
`of-entwicklung-walk-forward.sha256`. Der
V-Entwicklungsbericht hält fest: V-1 und V-2 sind wegen ungültiger Prognosen
(`β < 0` bzw. ungültiges `σ̂` im 600er-Fenster) auf Entwicklung
`nicht_kalibriert`; das versiegelte Fenster wurde nicht geparst. Der
OF-Setup-Bericht hält für die O-post-Entwicklung bis 31.12.2023 fest: alle
sechs Varianten sind machbar (OF-1-L20 293.777 Setups/558 Symbole ≥ 25,
OF-1-L40 199.213/558, OF-1-L55 167.108/558, OF-2-N20 94.130/558,
OF-2-N40 63.400/547, OF-2-N80 41.997/529); 0 Holdout-Zeilen geparst, keine
V-Ergebnisse als Filter verwendet. Die Strategieimplementierung am 22.12.2026
hat die getrennten H1-Strategien `of1_sweep` (OF-1-L20/L40/L55) und `of2_lvn`
(OF-2-N20/N40/N80) in `orakel/kern/strategies.py` umgesetzt (explizit über
`strategien(cfg, mit_of=True)` oder `of_strategien(cfg)`, altes
Stufe-1-H1-Raster unverändert) und mit `tests/test_of_strategien.py` fokussiert
geprüft. `scripts/of_entwicklung.py` legte am 22.12.2026 vor dem Walk-Forward
3.354 OF-Registerzeilen an (559 Symbole × 6 Varianten, je Budget 1; 3.354
gültig, 0 gesperrt, Gates unverändert, 0 Holdout-Öffnungen) und rechnete den
Entwicklungs-Walk-Forward auf den 8.155.438 O-post-Entwicklungszeilen bis
31.12.2023 je registriertem Kandidaten (Symbol × Variante) eine Prüfung mit fest
vorgegebener Variante und unveränderter Robustheitsprüfung gegen die beiden
anderen Varianten der Familie: 3.354 Prüfungen, 165 bestanden (OF-1 100, OF-2
65), 3.189 abgelehnt, 2.286 ohne Parameter (feste Variante im finalen
Trainingsfenster nicht akzeptiert; WF-Kennzahlen leer), 56.619 WF-Trades; die
zusätzliche Kostenbedingung 2×/4×/8× erfüllten 44 der 165 bestandenen
Kandidaten. Holdout blieb versiegelt (0
Holdout-Preise an den Richter, 0 A-Fenster-Zeilen, O-pre nur als Rohtext
übersprungen, Seite B und alter Holdout unberührt), V-Ergebnisse blieben
ungenutzt, keine Order; `config.toml` blieb unverändert.

## 7. Nicht getan / Grenzen

- Keine Holdout-Kerze ausgewertet, kein Seite-B-Zugriff, kein alter Holdout.
- Die PnL- und Walk-Forward-Rechnung am 22.12.2026 betraf ausschliesslich die
  O-post-Entwicklung bis 31.12.2023: 3.354 Richter-Prüfungen (je Symbol ×
  Variante), 165 bestanden, 3.189 abgelehnt, 2.286 ohne Parameter; der Holdout
  wurde nicht bewertet.
  Schritt 2 legt Datenbasis, Regeln, Parameter, Fenster, Kriterien und Hashes
  fest; Schritt 5 hat V-1/V-2 nur auf dem Entwicklungsteil ausgewertet
  (Ergebnis `nicht_kalibriert`); Schritt 6 hat für OF-1/OF-2 nur die reine
  Setup-Häufigkeit auf der O-post-Entwicklung gezählt; die
  Strategieimplementierung hat die OF-1/OF-2-Strategien implementiert und
  fokussiert getestet.
- Die 3.354 OF-Registerzeilen (559 Symbole × 6 Varianten, je Budget 1) sind
  seit 22.12.2026 angelegt: 3.354 gültig, 0 gesperrt, 0 Holdout-Öffnungen.
  Der Holdout bleibt zu; eine Öffnung ist nur nach ausdrücklicher Freigabe und
  nur für bestandene Entwicklungskandidaten einmalig vorgesehen. V-1/V-2 laufen
  nie über `experiment --registrieren` oder `pruefe_holdout`.
- `config.toml`, Bestandsdaten, Richter-Gates und Sperren sind unverändert; die
  Datenbank enthält jetzt die 3.354 OF-Registerzeilen, 0 Holdout-Zugriffe und
  0 Trades. Das V-1/V-2-Leseskript aus Schritt 5, das OF-Setup-Zählwerkzeug aus
  Schritt 6, `scripts/of_entwicklung.py` und `tests/test_of_entwicklung.py`
  sowie die OF-Strategien in `orakel/kern/strategies.py` mit
  `tests/test_of_strategien.py` sind umgesetzt; das alte Stufe-1-H1-Raster
  bleibt unverändert; wegen der ungültigen Prognosen auf Entwicklung bleibt das
  versiegelte Kalibrierungsfenster geschlossen. Registrierung und
  Entwicklungs-Walk-Forward für OF-1/OF-2 sind erledigt; Holdout bleibt zu.
- V-1b (25.12.2026): Das freigegebene GLD-Fenster 2022–2023 wurde nur als
  Entwicklung genutzt (3.506 Zeilen, 501 Handelstage; Zeilen ab 2024 nicht
  numerisch geparst). Die Kalibrierungskriterien 2023 sind bestanden (QLIKE-Skill
  0,5748, Spearman 0,2142, Log-R² 0,0642), die mechanische Handelsprobe scheitert
  aber nach Gebühren/Slippage/Stop-zuerst (netto −5,79 bps je Trade bei 1×). Das
  Spread-Feld ist in allen 3506 Zeilen 0.0 und liefert keine empirische
  Spread-Information; deshalb keine Order-/Strategieaussage und kein neues
  Holdout. Alte V-1/V-2-Ergebnisse bleiben unverändert.
