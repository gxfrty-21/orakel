# Kalibrierungsprotokoll V-1: Volatilitäts-Clustering und erwartete Reichweite

**Stand:** 22. Dezember 2026

**Status:** Protokoll nach Abschnitt 6.4 des
[Paper-Testplans](PAPER-TESTPLAN-TRADING-VIDEOS.md), Schritt 2; unverändert
eingefroren. Schritt 5 hat am 22.12.2026 **nur den Entwicklungsteil bis
31.12.2021** ausgewertet: Ergebnis `nicht_kalibriert` wegen ungültiger
Prognosen (`β < 0`); das versiegelte Kalibrierungsfenster 2022–2023 blieb
geschlossen. Reine Kalibrierungsstudie; kein Richtungssignal, keine
Handelsstrategie, keine Order, kein Paper-Trade, kein Holdout geöffnet,
keine Daten oder `config.toml` geändert. **Paper only:**
`order_freigabe = false`.

- **Artefakt:** `artifacts/paper-testplan/kalibrierungsprotokoll-V-1.json`
- **SHA-256:** `85f00777ca10b5f0d3e1d0d573ba8e7b7bc80f9cf7d7229655b4374299a5efb6`
- **Datenbasis:** [Datenbasis neue Familien](DATENBASIS-NEUE-FAMILIEN.md)

## 1. Markt und gebundene Daten

Genau ein liquider Markt: **GLD** (SPDR Gold Shares ETF, Seite A, Nasdaq, H1
UTC). GLD ist der untersuchte Markt selbst, kein ES/NQ- oder US500-Ersatz;
Abschnitt 6.2 verlangt genau einen liquiden Markt mit genügender H1-Historie.
GLD hat 0 Fehler im Qualitätsbericht und nur die universelle Lückenwarnung
(keine Sprung-, Jahreslücken- oder Veraltet-Warnung), 1.753–1.771 H1-Kerzen je
Jahr 2015–2021 und keine fehlenden Jahre. Der US500-Roh-H1-Bestand ist nicht
gebunden; ES/NQ und Optionen fehlen.

**Liquiditätsnachweis aus dem Entwicklungsteil:** letzte 2.000
O-post-Entwicklungskerzen vor 31.12.2021 (2020-11-12 bis 2021-12-31), 286
Handelstage, Median-Schlusskurs **168,32 USD** (157,42–183,04), Median
**14.977 Ticks je Handelstag** (5.606–55.808; Summe `tick_volume` je Tag).
`real_volume` ist im O-post unplausibel skaliert und wird nicht als Umsatz
verwendet; `tick_volume` ist ein Aktivitätsmass, kein Umsatz. Versiegeltes
Fenster und Holdout wurden für diese Kennzahlen nicht gelesen.

| Merkmal | Wert |
| --- | --- |
| Datei | `daten/stufe1/prepared/h1-utc/Nasdaq/GLD.csv.gz` |
| Ziel-SHA-256 | `d900d050f869592679bdac9752debfe95aa8e94acb474d416c5d20ee1b76e602` |
| Nicht-`ts`-SHA-256 | `0552512338c96f51fe4ae8e705e1024e3a927b6a0f3b2f4bd065fcdccb8222c1` |
| Zeilen / Segmente | 39.009; O-pre 17.630, O-post 17.187, N 4.192 |
| A-Fenster 2024–2026 | 5.368 Zeilen; bleibt für V-1/V-2 unberührt |
| O-post-Entwicklung bis 2021-12-31 | **12.505 Zeilen** (Mindestanforderung 2.000) |
| Versiegeltes Kalibrierungsfenster 2022–2023 | **3.506 Zeilen** (Mindestanforderung 600) |

Gebunden sind ausserdem das Umrechnungsmanifest
(`47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65`), der
Qualitätsbericht (`0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8`),
`config/stufe1-utc.toml` (`26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3`),
`config.toml` (`950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055`)
und das A-Fenster-Manifest (`82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3`).

**Fenster:** Entwicklung sind O-post-Zeilen mit UTC < 01.01.2022 (12.505;
O-post-Rest 2014 plus 2015–2021). Versiegeltes Kalibrierungsfenster sind
O-post-Zeilen mit UTC 01.01.2022 bis < 01.01.2024 (3.506 = 1.757 + 1.749).
O-pre (17.630) bleibt gesperrt. Das A-Fenster (5.368 = 1.176 O-post + 4.192 N)
wird von V-1 nicht gelesen und bleibt für OF-1/OF-2 versiegelt. Seite B bleibt
unberührt. Die Fenster werden nicht verkürzt; reicht der Bestand nicht, wird
die Studie parkiert.

**Trennregel:** Das V-Kalibrierungsfenster 2022–2023 liegt innerhalb der
O-post-Entwicklung von OF-1/OF-2. Es ist ausschliesslich
Kalibrierungs-Sperrfenster für V-1/V-2 und kein Holdout für OF; V-Ergebnisse
dürfen nicht zur Auswahl oder Änderung von OF-Regeln, Parametern oder Symbolen
verwendet werden. Das A-Fenster bleibt exklusiv für den OF-Holdout versiegelt.

## 2. Modell

- **Rendite:** `r_t = ln(close_t / close_{t-1})` über aufeinanderfolgende
  verfügbare H1-Kerzen; sie umfasst damit auch Overnight- und
  Wochenendbewegungen. Zielgrösse `y_t = r_t²`.
- **Schätzfenster:** festes rollierendes Trailing-Fenster von exakt **600**
  H1-Beobachtungen; keine Expanding-Variante, keine Anpassung im versiegelten
  Fenster.
- **OLS:** Für die Prognose der Kerze `t` werden über
  `s = t−600, …, t−1` die 600 Paare
  `(x_s, y_s) = (r_{s−1}², r_s²)` mit Intercept geschätzt:
  `y_s = α + β · r_{s−1}² + e_s`.
  Prognose `ŷ_t = α + β · r_{t−1}²`; prognostizierte Breite
  `σ̂_t = sqrt(ŷ_t)`.
- **Warmup:** mindestens 601 abgeschlossene Renditen vor der Prognosekerze;
  Zeilen davor werden nicht ausgewertet.
- **Kausalität:** Für jede Prognose `t` werden nur Kerzen `≤ t−1` verwendet.
- **Ungültig:** nicht endliche Koeffizienten, `β < 0`, `α ≤ 0` oder
  `ŷ_t ≤ 0` machen die Prognose ungültig. Ein einziger solcher Fall im
  versiegelten Fenster macht die Studie ungültig; es wird nichts ersetzt oder
  ausgewählt.

## 3. Prüfkriterien (nur Reichweite)

Alle Kriterien werden **out-of-sample im versiegelten Fenster** (3.506
Zeilen) geprüft; die Entwicklung wird vollständig berichtet, zählt aber nicht
als Bestätigung.

1. **Brier-Skill (Median-Ereignis):** `z = 0,6744897501960817`,
   `m_t = z · σ̂_t`, `E_t = 1[|r_t| > m_t]`. Modellwahrscheinlichkeit ist
   `0,5` (Median der symmetrischen Verteilung); unbedingte Basisrate ist
   `q_t` = Anteil der 600 Fensterkerzen `s` mit `|r_s| > m_t` (rohe historische
   Bewegung gegen das aktuelle Niveau). Brier-Skill
   `1 − mean((0,5 − E_t)²) / mean((q_t − E_t)²)` muss **> 0** sein; Basis-Brier
   muss `> 0` sein, sonst nicht auswertbar.
2. **50-%- und 80-%-Intervalle:** `±0,6744897501960817 · σ̂_t` und
   `±1,2815515655446004 · σ̂_t`. Die empirische Abdeckung darf höchstens
   **±5 Prozentpunkte** vom Nominal abweichen (50 % bzw. 80 %), mit mindestens
   **100 Fällen je Klasse** (innen und aussen) für jedes Intervall im
   versiegelten Fenster; sonst nicht bestätigt.
3. **Rangkorrelation:** Spearman-Rangkorrelation (Durchschnitts­ränge bei
   Gleichstand) zwischen `ŷ_t` und `y_t = r_t²` muss out-of-sample **> 0**
   sein.
4. **Klassenbericht:** Alle Zwischenergebnisse und Klassen werden berichtet:
   Entwicklung und versiegelt, Jahr 2022 und 2023, fünf gleich grosse
   Prognosebreiten-Quintile mit aus der Entwicklung eingefrorenen Grenzen sowie
   die vier Abdeckungsklassen (50/80 je innen/aussen). Keine Auswahl der besten
   Klasse; zusätzlich werden Mittelwert, Median, RMSE von `ŷ_t`, beobachtete
   und prognostizierte Abdeckung sowie alle Fallzahlen berichtet.

## 4. Durchführung und Verwendung

1. Protokoll, Modell, Fenster und Bins sind mit diesem Dokument und dem JSON
   gebunden und gehasht.
2. Nur O-post-Entwicklung bis 31.12.2021 (12.505 Zeilen) verwenden;
   Modell- und Bindergebnisse prüfen; das versiegelte Fenster bleibt unberührt.
3. Das versiegelte Kalibrierungsfenster 2022–2023 (3.506 Zeilen) **genau
   einmal** lesen; alle Bins und Kennzahlen berichten; Entscheidung, ob die
   Kriterien erfüllt sind.
4. Jede spätere Änderung an Modell, Bins, Fenstern oder Kriterien ist
   explorativ und kein Kalibrierungsnachweis.

**Verwendung:** Zunächst nur Risiko-/Reichweiteninformation. Erst wenn V-1 und
V-2 die Kriterien out-of-sample erfüllen, darf eine separate Strategiefamilie
V-3 mit eigener Vorabregistrierung und denselben Richter-Gates getestet werden.
V-1 erzeugt keine Order und keinen Paper-Trade. V-1 läuft **nicht** über
`experiment --registrieren` oder `pruefe_holdout`.

## 5. Abbruchkriterien

- Hash von Umrechnungsmanifest, Qualitätsbericht, Profil, `config.toml`,
  A-Fenster-Manifest oder GLD-Datei weicht ab oder Bindung fehlt: ungültig.
- GLD-Zeilen, Segmente oder Jahreszahlen weichen von den gebundenen Zahlen ab;
  O-pre oder das A-Fenster würde gelesen: ungültig.
- Weniger als 2.000 Entwicklungszeilen, weniger als 600 versiegelte Zeilen,
  fehlende 600er-Fenster oder eine ungültige Prognose: nicht kalibriert; keine
  verkürzten Fenster.
- Versiegeltes Kalibrierungsfenster mehr als einmal gelesen oder Modell, Bins,
  Fenster oder Kriterien nach dem ersten Blick geändert: explorativ, kein
  Kalibrierungsnachweis.
- Weniger als 100 Fälle in einer geforderten Klasse, Basisrate 0 oder nicht
  konvergierte Regression: Kriterium nicht erfüllt bzw. nicht auswertbar; keine
  Aussage für Stop-/Ziel-Regeln.

## 6. Referenzvektoren (synthetisch, kein Marktergebnis)

Für die spätere Implementierung sind zwei Formelvektoren gebunden:

- **Medianfaktoren:** `z50 = 0,6744897501960817`, `z80 = 1,2815515655446004`.
- **OLS-600:** 601 Renditen `r_0..r_600` mit `r_0..r_300 = 0,01` (301 Werte)
  und `r_301..r_600 = 0,02` (300 Werte); 600 Paare
  `(x_s = r_{s-1}², y_s = r_s²)` für `s = 1..600`. Erwartet:
  `α = 1,3289036544850467e−06`, `β = 0,9966777408637874`.
  Bei `r_{t-1} = 0,01`: `ŷ = 0,00010099667774086379`,
  `σ̂ = 0,010049710331191829`, `m50 = 0,0067784266108285585`,
  `m80 = 0,012879222008208633`. Bei `r_{t-1} = 0,02`:
  `ŷ = 0,0004`, `σ̂ = 0,02`, `m50 = 0,013489795003921634`,
  `m80 = 0,02563103131089201`.
- **`p_clip`/Logit:** `p = 0 → 1/1200 = 0,0008333333333333334` (Logit
  `−7,089243155027514`), `p = 0,5 → 0,5` (Logit `0`), `p = 1 → 1199/1200 =
  0,9991666666666666` (Logit `7,089243155027491`).

Die Vektoren stehen auch in `referenzvektoren` des JSON-Artefakts. Sie prüfen
später Off-by-one- und Skalierungsfehler, nicht die Marktkalibrierung.

## 7. Grenzen

GLD ist ein ETF, kein ES/NQ-Future; H1-Renditen enthalten Overnight- und
Wochenendbewegungen. Die 50-%- und 80-%-Intervalle sind symmetrisch um null
angesetzt (keine Richtungsprognose); die Normalverteilungsannahme ist eine
Modellannahme, kein Naturgesetz. Keine Kosten, keine Order, keine
Strategie-Evidenz. Der US500-Roh-H1-Bestand und Seite B bleiben unberührt.

## 8. Umsetzungsstand Schritt 5 (nur Entwicklung, 22.12.2026)

- **Leseskript:** `scripts/v_kalibrierung.py`, gebunden an Protokoll-JSON,
  Umrechnungsmanifest, Qualitätsbericht, Profil, `config.toml`,
  A-Fenster-Manifest und GLD-Datei; die synthetischen Referenzvektoren wurden
  bestanden.
- **Gelesenes Fenster:** 12.505 O-post-Entwicklungszeilen mit UTC <
  01.01.2022; O-pre wurde nur anhand des Zeitstempels als Rohtext übersprungen
  und nie ausgewertet. Das versiegelte Kalibrierungsfenster 2022–2023 (3.506
  Zeilen) und das A-Fenster wurden nicht geparst; die volle Datei-SHA-256
  diente nur der Bindung.
- **V-1-Ergebnis:** 6.415 von 11.903 Prognosekandidaten sind nach Protokoll
  ungültig (6.415-mal `β < 0`; darunter 14-mal zusätzlich `ŷ_t ≤ 0`; keine
  nicht endlichen Koeffizienten, kein `α ≤ 0`). Damit ist V-1 nach dem
  Abbruchkriterium **nicht kalibriert**. Es wurde nichts ersetzt, keine gültige
  Teilstichprobe ausgewählt, keine Kriterien- oder Quintilauswertung gerechnet
  und keine Grenze eingefroren.
- **Bericht:** `artifacts/paper-testplan/v-kalibrierung-entwicklung.json`
  (SHA-256 `4890668a039f4bb8584271e91180c068cdc727d5faceab2efdae84f79e99e033`),
  `v-kalibrierung-entwicklung.md` (SHA-256
  `2076a7e9b1de33dd2531d9fc99a0023a908c0eaf5f853102c3bad21e6b3e7f84`) und
  Sidecar `v-kalibrierung-entwicklung.sha256` (SHA-256
  `b4404589eeba892c7427a34885e6176fd944f17b13a584f4c6af6b63e79452e4`).
- **Determinismus:** Der Berichtsstand ist der Protokollstand `2026-12-22`
  (kein Laufzeitstempel); ein erneuter Lauf mit denselben Bindungen erzeugt
  byte-identische JSON-/Markdown-Dateien.
- **Konsequenz:** Das versiegelte Kalibrierungsfenster bleibt geschlossen.
  Eine spätere Auswertung wäre nach diesem eingefrorenen Protokoll kein
  Kalibrierungsnachweis. Keine Order, kein `experiment --registrieren`, kein
  `pruefe_holdout`, keine Datenbank- oder `config.toml`-Änderung.
