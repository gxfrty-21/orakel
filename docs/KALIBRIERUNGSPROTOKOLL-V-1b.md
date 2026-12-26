# Entwicklungsprotokoll V-1b: HAR-RV auf GLD-H1

**Stand:** 25. Dezember 2026

**Status:** Protokoll vor der ersten Modellrechnung geschrieben und eingefroren.
V-1b ersetzt die Ansätze V-1/V-2 als Volatilitäts-Ansatz; die alten Protokolle,
Artefakte und Skripte bleiben unverändert als `nicht_kalibriert` dokumentiert.
Das von Gianluca freigegebene Entwicklungsfenster **2022–2023 für GLD** wird
vollständig genutzt. Es gibt **kein neues Holdout**; die eine Holdout-Öffnung
vom 25.12.2026 ist verbraucht. Seite B und das A-Fenster 2024–2026 bleiben
versiegelt. Reine Entwicklungs- und Kalibrierungsstudie mit mechanischer
Handelsprobe; kein Richtungssignal, keine Handelsstrategie, keine Order, kein
Paper-Trade, kein `experiment --registrieren`, kein `pruefe_holdout`, keine
DB- oder `config.toml`-Änderung. **Paper only:** `order_freigabe = false`.

- **Protokoll-Artefakt:** `artifacts/paper-testplan/kalibrierungsprotokoll-V-1b.json`
- **SHA-256 des Protokolls:** `1e986f3df571e5371f34acff66c0ae86045b11f043557b02e8dcb0bd899b3e14`
- **Datenbasis:** [Datenbasis neue Familien](DATENBASIS-NEUE-FAMILIEN.md)

## 1. Datenbasis und Qualitätsprüfung

Genau ein Markt: **GLD** (SPDR Gold Shares ETF, Seite A Nasdaq, H1 UTC).
Gebunden sind die GLD-Datei
(`d900d050f869592679bdac9752debfe95aa8e94acb474d416c5d20ee1b76e602`),
das Umrechnungsmanifest
(`47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65`),
der Qualitätsbericht
(`0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8`),
`config/stufe1-utc.toml`
(`26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3`),
`config.toml` roh
(`950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055`)
und das A-Fenster-Manifest
(`82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3`).

**Fenster:** GLD-O-post-Zeilen mit UTC-Zeitstempel ab 01.01.2022 bis
ausschliesslich 01.01.2024, **3.506 Zeilen** (2022: 1.757; 2023: 1.749),
**501 Handelstage** (2022: 251; 2023: 250). Erste Zeile
`2022-01-03T14:00:00Z`, letzte Zeile `2023-12-29T20:00:00Z`. Kanonischer
Fenster-Hash (CSV-Zeilen in Manifest-Spaltenreihenfolge, `\n`):
`794f6ffdcea3329d897d8a2a0cac94e1626ab04e62019f9307cb99ab7aa36643`.

**Nur dieses Fenster wird numerisch geparst.** Zeilen vor 2022 werden nur
anhand des Zeitstempels als Rohtext übersprungen; bei der ersten Zeile ab
2024 wird die Datei verlassen. Die volle GLD-Datei wird nur zur Hash-Bindung
gelesen. O-pre, A-Fenster 2024–2026 und Seite B werden nicht ausgewertet.

**Datenqualität im Fenster (vor dem Protokoll geprüft):**

- **Zeitbasis:** 3.506 eindeutige, streng aufsteigende UTC-Zeitstempel im
  Format `YYYY-MM-DDTHH:MM:SSZ`, Minuten/Sekunden `00`; Stunden 13–20 UTC; nur
  Montag bis Freitag, keine Sonntage. Innerhalb jedes Handelstages liegen die
  Stunden lückenlos zusammen (1-h-Raster); 500 Tage haben 7 H1-Kerzen, ein Tag
  (2023-07-03, US-Feiertagsverkürzung 13:00–18:00 UTC) hat 6 Kerzen. Keine
  fehlende Stunde innerhalb eines Handelstages. Die Abstände dazwischen sind
  normale 18-h-Übernacht-, 66-h-Wochenend- und Feiertagslücken. Der erste
  Balken jedes Tages trägt `session_break=1`, alle weiteren `0`.
- **OHLC/Volumen:** 3.506 Zeilen ohne nicht endliche oder nicht positive
  Preise, ohne negative Volumina, ohne OHLC-Verletzung, ohne ungültige
  `session_break`-Werte und ohne Duplikate.
- **Spread:** `spread` ist in **allen 3.506 Zeilen exakt 0.0**. Das Feld ist
  für eine empirische Spread-Schätzung unbrauchbar; das wird nicht als Spread
  von 0 interpretiert und ist mit der Dateninventur vereinbar. HAR-RV braucht
  kein Spread-Feld. Die Handelsprobe nutzt deshalb das gebundene
  `[kosten]`-Modell aus `config.toml` (Kommission 0,005 USD je Stück, mindestens
  1,0 USD je Order, 2 bps Slippage) ohne zusätzlichen Spread und zusätzlich die
  Kostenstufen 1×/2×/4×/8×. Es gibt keine empirische Spread-Aussage.

Die Zeit- und OHLC-Qualität reicht für die Studie. Die fehlende
Spread-Information wird ausdrücklich als Grenze berichtet und durch den
Kostenstress sichtbar gemacht; es wird nicht getrickst.

## 2. Modell: HAR-RV auf Tagesbasis

- **Tages-RV:** Für jeden UTC-Handelstag `d` werden innerhalb des Tages die
  H1-Renditen `r_{d,j} = ln(close_{d,j} / close_{d,j-1})` für `j = 2..n_d`
  gebildet und `RV_d = Σ_j r_{d,j}²` summiert. Der erste Balken eines Tages
  liefert keine Rendite; Overnight- und Wochenendbewegungen sind nicht Teil
  von `RV_d`. Damit wird kein Schlusskurs aus 2021 oder 2024 benötigt.
- **HAR-Features:** Für Tag `t` (Index in der sortierten Tagesreihe,
  `t ≥ 21`): `x_d = ln(RV_t)`, `x_w = ln(mean(RV_{t−4..t}))`,
  `x_m = ln(mean(RV_{t−21..t}))`; Ziel `y_t = ln(RV_{t+1})`.
- **Schätzung:** OLS mit Intercept
  `ln(RV_{t+1}) = β0 + β_d·x_d + β_w·x_w + β_m·x_m + e` über alle Zieltage im
  **Trainingsjahr 2022** (`t = 21..249`, 229 Paare). Geschätzt mit
  `np.linalg.lstsq`; Rang 4 und endliche Koeffizienten sind Pflicht.
- **Prognose:** Koeffizienten aus 2022 werden eingefroren. Für jeden Zieltag
  `d` im **Jahr 2023** (250 Tage) gilt
  `log_rv_hat_d = β0 + β_d·ln(RV_{d−1}) + β_w·ln(mean(RV_{d−5..d−1})) + β_m·ln(mean(RV_{d−22..d−1}))`,
  `rv_hat_d = exp(log_rv_hat_d)` (ohne Bias-Korrektur),
  `σ̂_d = sqrt(rv_hat_d)`.
- **Kausalität:** Jede Prognose nutzt nur Tages-RV bis einschliesslich `d−1`;
  keine Koeffizienten aus 2023, keine Anpassung nach Sicht auf 2023.
- **Ungültig:** nicht endliche Koeffizienten, Rang < 4, nicht endliche oder
  `≤ 0` Prognose, `RV_d ≤ 0`: Abbruch, keine Ersetzung.
- **Baselines:** Random-Walk-Varianz `rv_base_d = RV_{d−1}`; im Log-Raum der
  Mittelwert der 229 Trainingsziele aus 2022.

## 3. Prüfkriterien (out-of-sample 2023)

2022 ist Trainingsfenster und wird nur berichtet. Alle Kriterien werden auf
den **250 Tagesprognosen 2023** geprüft:

1. **QLIKE-Skill:** `QLIKE(h, f) = h/f − ln(h/f) − 1` mit `h = RV_d`,
   `f = rv_hat_d`. Skill `1 − mean(QLIKE_har)/mean(QLIKE_rw)` muss **> 0** sein;
   mittleres `QLIKE_rw` muss **> 0** sein.
2. **Rangkorrelation:** Spearman-Rangkorrelation (Durchschnitts­ränge bei
   Gleichstand) zwischen `rv_hat_d` und `RV_d` muss **> 0** sein.
3. **Log-R² out-of-sample:**
   `1 − Σ(ln RV_d − log_rv_hat_d)² / Σ(ln RV_d − mean_log_rv_train)²` muss
   **> 0** sein; Nenner > 0.
4. **Stichprobe/Definiertheit:** mindestens 200 Evalutationstage; nicht
   definierte Kennzahlen gelten als nicht erfüllt. Keine verkürzten Fenster.

`kalibrierung_bestanden` ist wahr, wenn alle drei Kriterien erfüllt sind.

## 4. Handelsprobe mit Gebühren, Slippage und Stop-zuerst

Die Handelsprobe ist eine **mechanische Long-only-Bracket-Probe** zur
Nachrechnung mit Handelsannahmen; sie ist kein Richtungssignal, keine
Strategiefamilie V-3, keine Order und keine Bestätigung. Gold-Drift kann das
Ergebnis beeinflussen; deshalb wird dieselbe Probe mit der Random-Walk-Baseline
verglichen.

- **Signal:** `σ̂_d` aus dem eingefrorenen HAR-Modell, bekannt am Schluss von
  Tag `d−1`.
- **Einstieg:** Open des ersten H1-Balkens von Tag `d`, 100 Stück GLD, kein
  Hebel; Entry-Fill `= Open · (1 + slippage_bps/10000)`.
- **Level:** Stop `= Entry-Open · exp(−1,0·σ̂_d)`, Ziel
  `= Entry-Open · exp(+1,0·σ̂_d)`; `k = 1,0` vorab fest, keine Optimierung.
- **Ausstieg:** H1-Balken von Tag `d` der Reihe nach. Stop, wenn
  `low ≤ Stop`; Ziel, wenn `high ≥ Ziel`; in derselben Kerze gilt **Stop
  zuerst**. Stop-Fill `= min(Open_der_Kerze, Stop) · (1 − slippage_bps/10000)`
  (Gap durch Stop schlechter gefüllt); Ziel-Fill `= Ziel ·
  (1 − slippage_bps/10000)` (kein positives Gap); sonst Ausstieg zum
  Schlusskurs des letzten Balkens von Tag `d` mit Slippage.
- **Kosten:** `config.toml [kosten]`: `modell = "stueck"`,
  `commission_per_share = 0.005` USD, `min_commission = 1.0` USD je Order,
  `slippage_bps = 2.0` je Seite. Kommission je Order
  `= max(min_commission, commission_per_share · 100) = 1,0 USD` bei 1×;
  zwei Orders je Trade. Kein zusätzlicher Spread (Feld unbrauchbar, siehe
  Abschnitt 1). Kostenstufen **1×/2×/4×/8×** multiplizieren
  `commission_per_share`, `min_commission` und `slippage_bps`.
- **Bericht:** Anzahl Trades, Stop-/Ziel-/Tagesend-Ausstiege, Brutto- und
  Netto-Erwartung je Trade in bps und USD, Trefferquote, Profitfaktor,
  Gesamt-Netto, alle vier Kostenstufen; identische Probe mit
  Random-Walk-`σ = sqrt(RV_{d−1})` als Baseline.
- **Gate:** `handelsprobe_bestanden` nur wenn mindestens 100 Trades, mittlere
  Netto-Erwartung je Trade bei 1× **> 0** und **größer** als die der
  Random-Walk-Baseline bei 1×. Die Kostenstufen werden berichtet und ändern
  dieses Gate nicht.

**Gesamtbefund:** Kalibrierung und Handelsprobe werden getrennt berichtet.
Mögliche Status: `nicht_bestanden_volatilitaetsmodell`,
`kalibrierung_bestanden_aber_handelsprobe_nicht_bestanden`,
`kalibrierung_und_handelsprobe_bestanden`. Das Ergebnis ist
Entwicklungsevidenz auf 2022–2023, kein Holdout-Nachweis und keine
Bestätigung.

## 5. Durchführung und Abbruch

1. Protokoll und JSON sind vor der ersten Modellrechnung gebunden und
   gehasht.
2. Bindungen und Fensterregeln prüfen; nur 2022–2023 numerisch parsen.
3. HAR-RV auf 2022 trainieren, auf 2023 out-of-sample prognostizieren,
   Kriterien und alle Kennzahlen berichten.
4. Handelsprobe mit Gebühren, Slippage, Stop-zuerst und Kostenstufen
   nachrechnen; Baseline identisch.
5. JSON-Bericht, Markdown-Bericht und SHA-256-Sidecar atomar schreiben;
   Werkzeug- und Berichts-Hashes in Doku/Evidenz festhalten.

**Abbruch:** Hash-/Bindungsabweichung, falsche Zeilen-/Jahres-/Tageszahlen,
verletzte Zeitbasis-/OHLC-/Session-Regeln, numerisches Parsen von Zeilen
ausserhalb 2022–2023, `RV ≤ 0`, falsche Trainingspaarzahl, OLS-Rang < 4,
ungültige Prognose, weniger als 200 Evalutationstage oder nicht definierte
Kennzahl führen zum Abbruch bzw. nicht erfüllten Kriterium; nichts wird
ersetzt, verkürzt oder nach Sicht auf 2023 angepasst.

**Kein Register:** kein `experiment --registrieren`, kein `pruefe_holdout`,
kein Schatten-/Paper-Trade, keine Order, keine DB-Änderung, kein Broker.
