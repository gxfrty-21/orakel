# Kalibrierungsprotokoll V-2: Touch versus Close beyond

**Stand:** 22. Dezember 2026

**Status:** Protokoll nach Abschnitt 6.4 des
[Paper-Testplans](PAPER-TESTPLAN-TRADING-VIDEOS.md), Schritt 2; unverändert
eingefroren. Schritt 5 hat am 22.12.2026 **nur den Entwicklungsteil bis
31.12.2021** ausgewertet: Ergebnis `nicht_kalibriert`, weil 9.869 von 11.303
Kandidatenfenstern wegen des eingefrorenen `σ̂`-Modells ungültig sind; das
versiegelte Kalibrierungsfenster 2022–2023 blieb geschlossen. Eigene
Kalibrierungshypothese, getrennt von V-1 zu berichten; kein Handelssignal,
keine Handelsstrategie, keine Order, kein Paper-Trade, kein Holdout geöffnet,
keine Daten oder `config.toml` geändert. **Paper only:**
`order_freigabe = false`.

- **Artefakt:** `artifacts/paper-testplan/kalibrierungsprotokoll-V-2.json`
- **SHA-256:** `02016affaf8af51abf18c144829f7203a8d2728a6a04c1cb5f68df88702bbc4b`
- **Datenbasis:** [Datenbasis neue Familien](DATENBASIS-NEUE-FAMILIEN.md)

## 1. Markt und gebundene Daten

Genau ein liquider Markt: **GLD** (SPDR Gold Shares ETF, Seite A, Nasdaq, H1
UTC), derselbe gebundene Datensatz wie V-1. GLD ist der untersuchte Markt
selbst, kein ES/NQ- oder US500-Ersatz. Begründung, Liquiditätsnachweis aus dem
Entwicklungsteil (Median-Schlusskurs 168,32 USD; Median 14.977 Ticks je
Handelstag über die letzten 2.000 O-post-Entwicklungskerzen vor 2022) und
Bindung stehen in der [Datenbasis](DATENBASIS-NEUE-FAMILIEN.md); die
Dateibindung ist Ziel-SHA-256
`d900d050f869592679bdac9752debfe95aa8e94acb474d416c5d20ee1b76e602` und
Nicht-`ts`-SHA-256
`0552512338c96f51fe4ae8e705e1024e3a927b6a0f3b2f4bd065fcdccb8222c1`.

| Fenster | Auswahl | Zeilen |
| --- | --- | ---: |
| Entwicklung | O-post-Zeilen mit UTC < 01.01.2022 | 12.505 |
| Versiegeltes Kalibrierungsfenster | O-post-Zeilen 01.01.2022–31.12.2023 | 3.506 |

O-pre (17.630) bleibt gesperrt. Das A-Fenster 2024–2026 (5.368 Zeilen) wird
von V-2 nicht gelesen und bleibt für OF-1/OF-2 versiegelt; Seite B bleibt
unberührt. **Trennregel:** Das V-Kalibrierungsfenster 2022–2023 liegt in der
O-post-Entwicklung von OF-1/OF-2, ist aber ausschliesslich
Kalibrierungs-Sperrfenster für V-1/V-2 und kein Holdout für OF; V-Ergebnisse
dürfen nicht zur Auswahl oder Änderung von OF-Regeln, Parametern oder Symbolen
verwendet werden. Gebunden sind ausserdem Umrechnungsmanifest
(`47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65`),
Qualitätsbericht (`0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8`),
Profil (`26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3`),
`config.toml` (`950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055`)
und A-Fenster-Manifest
(`82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3`).

## 2. Modell

- **Breite:** `σ̂_t` aus demselben eingefrorenen Trailing-600-OLS-Modell wie
  V-1: `y_s = α + β · r_{s−1}² + e_s` über `s = t−600, …, t−1`,
  `ŷ_t = α + β · r_{t−1}²`, `σ̂_t = sqrt(ŷ_t)`, mit demselben Warmup,
  Kausalität und derselben Ungültigkeitsregel. V-2 ist dennoch eine getrennte
  Studie und unabhängig von V-1-Ergebnissen.
- **Rendite:** `r_t = ln(close_t / close_{t-1})` über aufeinanderfolgende
  verfügbare H1-Kerzen (inkl. Overnight-/Wochenendbewegungen).
- **Level:** Abstände `k ∈ {0,5; 1,0; 1,5}` mal `σ̂_t`, vorab fest:
  obere Grenze `close_{t−1} · exp(+k · σ̂_t)`, untere Grenze
  `close_{t−1} · exp(−k · σ̂_t)`.
- **Historische Standardisierung:** Für `s` im 600er-Fenster vor `t` werden
  Hoch, Tief und Schluss relativ zu `close_{s−1}` durch `σ̂_s` standardisiert
  (Level `k · σ̂_s`) und auf die aktuelle Breite skaliert. `σ̂_s` muss für
  alle 600 Fensterkerzen gültig sein; sonst ist die Prognose ungültig.

### Wahrscheinlichkeiten

Für jede Zelle (Level `k`, Richtung oben/unten, Ereignis Touch/Close beyond)
gilt:

| Zelle | Modell `p_model` (standardisiert) | Basis `p_base` (aktuelles absolutes Level, ohne Standardisierung) | Ereignis in Kerze `t` |
| --- | --- | --- | --- |
| Touch oben | Anteil `s` mit `ln(high_s / close_{s−1}) ≥ k · σ̂_s` | Anteil `s` mit `ln(high_s / close_{s−1}) ≥ k · σ̂_t` | `high_t ≥ close_{t−1} · exp(k · σ̂_t)` |
| Touch unten | Anteil `s` mit `ln(low_s / close_{s−1}) ≤ −k · σ̂_s` | Anteil `s` mit `ln(low_s / close_{s−1}) ≤ −k · σ̂_t` | `low_t ≤ close_{t−1} · exp(−k · σ̂_t)` |
| Close beyond oben | Anteil `s` mit `r_s ≥ k · σ̂_s` | Anteil `s` mit `r_s ≥ k · σ̂_t` | `r_t ≥ k · σ̂_t` |
| Close beyond unten | Anteil `s` mit `r_s ≤ −k · σ̂_s` | Anteil `s` mit `r_s ≤ −k · σ̂_t` | `r_t ≤ −k · σ̂_t` |

Das ergibt **3 Level × 2 Richtungen × 2 Ereignisse = 12 Zellen**. Ober- und
Unterseite sowie Touch und Close beyond werden getrennt ausgewertet; eine
Symmetrie wird nicht angenommen.

## 3. Hypothesen und Kriterien

- **Hypothese (a):** Touch- und Close-beyond-Wahrscheinlichkeiten sind
  unterschiedlich und müssen einzeln kalibriert sein.
- **Hypothese (b):** Das im Video genannte Verhältnis „Touch etwa doppelt so
  wahrscheinlich wie Close beyond“ wird nur als Beschreibung geprüft, nicht
  als Formel vorausgesetzt; massgeblich ist die beobachtete Kalibrierung.

Alle Kriterien werden **out-of-sample im versiegelten Fenster** (3.506 Zeilen)
je Zelle geprüft; die Entwicklung wird vollständig berichtet, zählt aber nicht
als Bestätigung.

1. **Brier-Skill:** `1 − Σ(p_model − E_t)² / Σ(p_base − E_t)²` muss für jede
   der 12 Zellen **> 0** sein; Basis-Brier muss `> 0` sein, sonst nicht
   auswertbar.
2. **Kalibrierungsklassen:** Fünf gleich frequente Wahrscheinlichkeitsklassen
   je Zelle; die Klassengrenzen sind die 20/40/60/80-Prozent-Quantile der
   `p_model`-Verteilung auf dem **Entwicklungsteil** (2022–2023 bleibt
   versiegelt), werden vor der ersten Lesung des versiegelten Fensters
   eingefroren und mitberichtet. Jede versiegelte Beobachtung fällt in genau
   eine Klasse. Für **jede** Klasse mit mindestens **100 versiegelten Fällen**
   gilt `|Mittel(p_model) − Ereignisrate| ≤ 5 Prozentpunkte`. **Alle fünf
   Klassen müssen** im versiegelten Fenster mindestens 100 Fälle haben; hat
   eine Klasse weniger als 100 Fälle, ist die Zelle ungenügend besetzt und gilt
   als **nicht kalibriert** (keine Klasse wird stillschweigend übersprungen,
   keine Grenze nach dem ersten Blick geändert). Jede Ereignisklasse (`E = 0`
   und `E = 1`) braucht ≥ 100 versiegelte Fälle; sonst ungenügende Stichprobe
   je Level/Zelle.
3. **Kalibrierungssteigung:** Logistische Regression
   `logit(P(E = 1)) = a + b · logit(p_clip)` je Zelle, mit
   `p_clip = min(max(p_model, 1/1200), 1 − 1/1200)`, ungewichtete
   Maximum-Likelihood-Schätzung über alle versiegelten Fälle. Die Steigung
   `b` muss in **`[0,8; 1,2]`** liegen und die Regression konvergieren; sonst
   ist die Zelle nicht kalibriert.
4. **Mindeststichprobe:** mindestens 600 versiegelte Zeilen und mindestens 100
   Fälle je Ereignisklasse und Zelle (alle 12 Zellen nutzen dieselben 3.506
   Zeilen). Reicht die Stichprobe nicht, wird das Level/die Zelle nicht für
   Stop-/Ziel-Regeln verwendet.
5. **Klassenbericht:** Alle 12 Zellen, alle fünf eingefrorenen
   Wahrscheinlichkeitsklassen mit Grenzen und Fallzahlen, Jahre 2022/2023, das
   Verhältnis Touch/Close beyond je Level und Richtung sowie alle Fallzahlen
   werden berichtet; keine Auswahl der besten Klasse oder Richtung.

## 4. Durchführung, Verwendung und Abbruch

1. Protokoll, Modell, Level, Bins und Kriterien sind mit diesem Dokument und
   dem JSON gebunden und gehasht.
2. Nur O-post-Entwicklung bis 31.12.2021 (12.505 Zeilen) verwenden; das
   versiegelte Fenster bleibt unberührt.
3. Das versiegelte Kalibrierungsfenster 2022–2023 (3.506 Zeilen) **genau
   einmal** lesen; alle 12 Zellen und alle Bins berichten; Entscheidung je
   Zelle.
4. Jede spätere Änderung an Modell, Leveln, Bins, Fenstern oder Kriterien ist
   explorativ und kein Kalibrierungsnachweis.

**Verwendung:** Ergebnis ist ein Kalibrierungsnachweis, keine Strategie-Evidenz.
Ein Handelssignal entsteht aus V-2 nicht. Eine abgeleitete Strategie V-3
braucht eigene Vorabregistrierung und die volle Evidenzleiter aus Abschnitt 2
des Paper-Testplans. V-2 läuft **nicht** über `experiment --registrieren` oder
`pruefe_holdout`.

**Abbruch:** Hashabweichung oder fehlende Bindung; ungültige Breite/
Prognose; weniger als 2.000 Entwicklungszeilen oder 600 versiegelte Zeilen;
gelesenes A-Fenster, O-pre oder Seite B; mehr als eine Lesung des versiegelten
Fensters; Änderung nach dem ersten Blick; Basisrate 0; nicht konvergierte
Regression; weniger als 100 Fälle in einer geforderten Klasse. Dann wird die
Zelle bzw. die Studie als nicht kalibriert/nicht auswertbar geführt, ohne
Fenster zu verkürzen oder Schwellen zu senken.

## 5. Referenzvektoren (synthetisch, kein Marktergebnis)

Für die spätere Implementierung sind zwei Formelvektoren gebunden:

- **Touch-Vektor:** 600 historische Fensterkerzen mit `σ̂_s = 0,01` für
  `s = 1..300` und `σ̂_s = 0,02` für `s = 301..600`; `close_s = close_{s-1}`,
  `high_s = close_{s-1} · exp(0,015)`,
  `low_s = close_{s-1} · exp(−0,015)`, aktuelle Breite `σ̂_t = 0,02`,
  `k = 1,0`. Erwartet: `p_model` Touch oben `0,5`, Touch unten `0,5`;
  `p_base` Touch oben `0,0`, Touch unten `0,0`; `p_model` und `p_base` für
  Close beyond oben/unten jeweils `0,0` (weil `r_s = 0`). Basis-Brier ist hier
  0; der Vektor prüft nur die Formeln.
- **Steigungs-Vektor:** 400 Beobachtungen: 200 mit `p_model = 0,25`
  (50-mal `E = 1`, 150-mal `E = 0`) und 200 mit `p_model = 0,75` (150-mal
  `E = 1`, 50-mal `E = 0`); `p_clip = p_model`. Erwartet: logistische
  Regression mit Intercept `a = 0,0` und Steigung `b = 1,0`.
- **`p_clip`:** `p = 0 → 1/1200 = 0,0008333333333333334`,
  `p = 1 → 1199/1200 = 0,9991666666666666`.

Die Vektoren stehen auch in `referenzvektoren` des JSON-Artefakts.

## 6. Grenzen

GLD ist ein ETF, kein ES/NQ-Future; H1-Renditen enthalten Overnight- und
Wochenendbewegungen. Level und Wahrscheinlichkeiten stammen aus derselben
Preisreihe; es gibt keine Options-, GEX- oder Orderflow-Daten. Keine Kosten,
keine Order, keine Strategie-Evidenz. Der US500-Roh-H1-Bestand und Seite B
bleiben unberührt.

## 7. Umsetzungsstand Schritt 5 (nur Entwicklung, 22.12.2026)

- **Leseskript:** `scripts/v_kalibrierung.py`, gebunden an Protokoll-JSON,
  Umrechnungsmanifest, Qualitätsbericht, Profil, `config.toml`,
  A-Fenster-Manifest und GLD-Datei; die synthetischen Referenzvektoren wurden
  bestanden.
- **Gelesenes Fenster:** 12.505 O-post-Entwicklungszeilen mit UTC <
  01.01.2022; O-pre wurde nur anhand des Zeitstempels als Rohtext übersprungen
  und nie ausgewertet. Das versiegelte Kalibrierungsfenster 2022–2023 (3.506
  Zeilen) und das A-Fenster wurden nicht geparst; die volle Datei-SHA-256
  diente nur der Bindung.
- **V-2-Ergebnis:** Von 11.303 Prognosekandidaten (1.202 Zeilen bis zur
  ersten Kandidatenkerze, d. h. 1.201 abgeschlossene Renditen; 601 Renditen
  für die Breite plus 600 gültige `σ̂_s` im Fenster) sind
  9.869 Fenster nach Protokoll ungültig: 9.866 Fenster haben mindestens eine
  der 600 Fensterkerzen mit ungültigem `σ̂_s`, 6.142 Kandidaten haben ein
  ungültiges `σ̂_t` (überlappend). 1.434 Kandidatenfenster hätten gültiges
  `σ̂_s` im 600er-Fenster und gültiges `σ̂_t`. Wegen der ungültigen Prognosen
  ist V-2 nach dem Abbruchkriterium **nicht kalibriert**. Keine der 12 Zellen
  wurde ausgewertet, keine gültige Teilmenge ausgewählt und keine
  Klassengrenze eingefroren.
- **Bericht (gemeinsam mit V-1):**
  `artifacts/paper-testplan/v-kalibrierung-entwicklung.json` (SHA-256
  `4890668a039f4bb8584271e91180c068cdc727d5faceab2efdae84f79e99e033`),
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
