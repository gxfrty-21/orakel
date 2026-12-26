# Präregistrierung OF-1: Fehlgeschlagenes Level / Liquidity Sweep (Long)

**Stand:** 22. Dezember 2026

**Status:** Vorabregistrierung als gebundenes Dokument und JSON-Artefakt,
Schritt 2 des [Paper-Testplans](PAPER-TESTPLAN-TRADING-VIDEOS.md) (Abschnitt
5.2 und 7). Schritt 6 hat die reine Setup-Häufigkeit auf der O-post-Entwicklung
bis 31.12.2023 gezählt (Ergebnis in Abschnitt 5). Die Strategieimplementierung am 22.12.2026 hat OF-1 als getrennte H1-Strategie
`of1_sweep` in `orakel/kern/strategies.py` implementiert (feste Varianten im
Code, da `config.toml` unverändert bleibt; Aktivierung nur explizit im H1-Raster
über `strategien(cfg, mit_of=True)` oder `of_strategien(cfg)`, das alte
Stufe-1-H1-Raster bleibt unverändert) und mit `tests/test_of_strategien.py`
fokussiert geprüft. Am 22.12.2026 wurden die drei OF-1-Varianten für alle 559
Symbole mit Holdout-Budget 1 registriert (1.677 OF-1-Zeilen; 3.354 OF-Zeilen
insgesamt) und der Entwicklungs-Walk-Forward auf der O-post-Entwicklung bis
31.12.2023 gerechnet (1.677 OF-1-Prüfungen: 100 bestanden, 1.577 abgelehnt,
1.185 ohne Parameter; Ergebnis in Abschnitt 11). Holdout, O-pre, Seite B und alter
8-Symbol-Holdout blieben unberührt; V-Ergebnisse wurden nicht verwendet.
**Paper only:** `order_freigabe = false`, keine Order, keine Änderung an
`config.toml`, Richter oder Gates.

- **Artefakt:** `artifacts/paper-testplan/praeregistrierung-OF-1.json`
- **SHA-256:** `8d2293d3ba0fe0b615026bb721a45ee0809d062da07d2651c216750884e0161c`
- **Datenbasis:** [Datenbasis neue Familien](DATENBASIS-NEUE-FAMILIEN.md)

## 1. Hypothese und Quelle

Ein H1-Liquidity-Sweep unter das Tief der letzten `L` Kerzen, der wieder über
dem Level schliesst, markiert fehlgeschlagene Verkäufer und liefert ein
Long-Signal mit positivem Erwartungswert nach Kosten. Quelle ist die
Breaker-/Sweep-Idee aus dem Paper-Testplan (Video-Anker `DhISA3ZAOBO` und
dr1bex-Fälle); das sind Anekdoten, keine geprüfte Regel und keine Zusage.

Die Familie ist **long-only**, H1, getrennt von `hvn_absorption` und ohne
Änderung daran. Short-Regeln werden nicht getestet.

## 2. Gebundene Datenbasis und Fenster

| Merkmal | Festlegung |
| --- | --- |
| Datenbasis | `daten/stufe1/prepared/h1-utc`, Seite A, Datenversion `utc` |
| Entwicklung | O-post-Zeilen mit UTC < 01.01.2024 (bis 31.12.2023); O-pre gesperrt |
| Holdout | A-Fenster 01.01.2024 00:00 UTC–11.12.2026 21:00 UTC; versiegelt |
| A-Fenster-Manifest | `artifacts/paper-testplan/a-fenster-2024-2026-manifest.json`, SHA-256 `82c12b67105f4cf00d9f98493609d2aaa36d3f2a8682e60908fd2a9d179d31c3` |
| Alte 8 Symbole | AAPL, AMD, AMZN, CSCO, INTC, IWM, JPM, KO; verbraucht und ausgeschlossen |
| Seite B | unberührt, unzulässig |
| Symboluniversum | 559 Symbole nach den Bedingungen in Abschnitt 3 der Datenbasis; Kanonik-Hash `a18f2e1b6ed738cd8ced747b3b3d1e43d0c110ac0621a8b4ebfc084f0f27e8e9` |
| Fensterteilung | feste Grenze `holdout_grenze = 2023-12-31` wie Stufe 1; `holdout_anteil = 0,15` in `config.toml` bleibt unverändert und wird für diese Bindung nicht verwendet |

Das Universum entsteht nur aus gebundenen Metadaten (Manifest und
Qualitätsbericht): O-post-Entwicklung ≥ 8.000 Kerzen, A-Fenster ≥ 2.000 Kerzen,
keine Qualitätswarnung ausser der universellen Lückenwarnung. Es sind
**559 × 3 = 1.677 Kandidaten** (Symbol × Variante). Keine Symbolauswahl nach
Ergebnissen, keine Ergänzung nach dem ersten Blick.

## 3. Regeln

Alle Werte stammen aus abgeschlossenen Kerzen bis einschliesslich der
Signal-Kerze `i`. Die Ausführung erfolgt zur Eröffnung der Folgekerze `i+1`.

| Baustein | Regel |
| --- | --- |
| Zeitrahmen | H1 |
| Richtung | Long-only; eine Position je Symbol; während offener Position keine neuen Signale |
| Level | `level = min(low[i-L : i])` über die `L` Kerzen strikt vor `i` (Indizes `i-L` bis `i-1`) |
| Sweep | `low[i] < level` **und** `close[i] > level` |
| Filter | Spread-Filter **aus**; kein Volumen-, Trend- oder Orderflow-Filter (Spread-Feld unzuverlässig, keine Delta-Aussage) |
| ATR | `ATR(14)` gemäss `orakel.kern.strategies.atr`: einfacher gleitender Mittelwert der True Range über 14 Kerzen |
| Stop | `low[i] − 0,25 × ATR(14)[i]`; endlich, `> 0` und strikt unter `close[i]` sowie unter dem Ausführungspreis, sonst kein Trade |
| Einstieg | Eröffnung der Folgekerze `i+1` (`open[i+1]`) mit Slippage und Kommission des Kostenmodells |
| Ziel | `2R` mit `R = close[i] − stop`; `Ziel = close[i] + 2,0 × (close[i] − stop)`. Referenz ist der Signal-Schluss wie in `hvn_absorption`; der tatsächliche Einstiegskurs kann durch Gap und Slippage abweichen |
| Zielausstieg | Ziel wird am Schlusskurs erkannt (`close >= Ziel`), Ausstieg zur folgenden Eröffnung; kein Intrabar-Ziel |
| Maximale Haltedauer | 24 H1-Kerzen ab Einstieg; danach Ausstieg zur folgenden Eröffnung (wie `hvn_absorption`) |
| Stop zuerst | Liegen Stop und Ziel in derselben Kerze, gilt der Stop |
| Lücke unter Stop | Ausführung zur Eröffnung (`min(open, stop)` mit Slippage), wie im unveränderten Backtest |
| Re-Entry-Sperre | keine (`reentry_sperre = false`) |

## 4. Parameter

| Variante | `L` | Rolle |
| --- | ---: | --- |
| `OF-1-L20` | 20 | Kandidat 1 |
| `OF-1-L40` | 40 | Kandidat 2 |
| `OF-1-L55` | 55 | Kandidat 3 |

Feste Parameter: `atr_periode = 14`, `stop_puffer_atr = 0,25`, `tp_r = 2,0`,
`max_hold = 24`, Spread-Filter aus. Das sind höchstens drei vorab festgelegte
Varianten; jede Variante ist ein eigener Kandidat. Es gibt kein weiteres
Raster und keine Parameterwahl ausserhalb dieser drei Varianten.

## 5. Setup-Häufigkeit vor jeder PnL

Vor irgendeiner PnL-Auswertung wird nur auf der O-post-Entwicklung bis
31.12.2023 die Häufigkeit roher Setups gezählt: Signal-Kerzen je Symbol und
Variante, die Level- und Sweep-Bedingung erfüllen, ohne Positionsstatus, ohne
Stop/Ziel und ohne Kosten. Je Variante gilt als machbar, wenn mindestens
**10 der 559 Symbole** mindestens **25 rohe Setups** auf Entwicklung haben.
Wird das verfehlt, wird die Variante als nicht machbar nicht gerechnet; die
Schwelle wird nicht gesenkt, keine Symbole werden nach Ergebnis ausgewählt.
Alle Zählungen werden berichtet.

**Ergebnis Schritt 6 (22.12.2026, reine Setup-Zählung):** Umgesetzt in
`scripts/of_setup_haeufigkeit.py` mit Tests in
`tests/test_of_setup_haeufigkeit.py`. Gelesen und geparst wurden ausschliesslich
die 8.155.438 O-post-Entwicklungszeilen der 559 gebundenen Symbole bis
31.12.2023; 6.072.633 O-pre-Zeilen wurden nur als Rohtext anhand des
Zeitstempels übersprungen, 0 Zeilen des A-Fensters 2024–2026 wurden geparst.
Die volle Datei-SHA-256 jeder Datei wurde nur als Bindung geprüft. Keine
V-Ergebnisse wurden gelesen oder als Filter verwendet.

| Variante | Rohe Setups gesamt | Symbole mit ≥ 25 Setups | Machbar (≥ 10 Symbole) |
| --- | ---: | ---: | --- |
| `OF-1-L20` | 293.777 | 558 von 559 | ja (`machbar`) |
| `OF-1-L40` | 199.213 | 558 von 559 | ja (`machbar`) |
| `OF-1-L55` | 167.108 | 558 von 559 | ja (`machbar`) |

Bericht: `artifacts/paper-testplan/of-setup-haeufigkeit-entwicklung.json`
(SHA-256 `3e4302f123cad978549cae90a40636f419fa4da02e4e4e921e3a0c79b485867a`),
`.md` (`4b4fa19561564073431cc5230aab4492fa37d27e7c9b0ed8c33abc890b1d66d0`)
und Sidecar `.sha256` (`0c58bed275cb0b5a466d29e04e9b83138a93c03c6a9371a706f8be967ec54d3f`).
Alle Einzelzählungen je Symbol stehen im Bericht. Keine PnL, keine Order, kein
`experiment`, kein `pruefe_holdout`, keine Datenbankverbindung.

## 6. Kosten, Risiko und Richter-Gates

Kostenmodell unverändert aus `config.toml` (`config_sha256_roh`
`950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055`):
Stückmodell, 0,005 USD je Stück, mindestens 1,00 USD je Seite, 2,0 bps
Slippage, Finanzierung 0. Kostenstufen **1×, 2×, 4×, 8×**; die Basisstufe
deckt das Richter-Gate „Gebühren durch Netto gedeckt“, zusätzlich müssen die
Gebühren bei 2×, 4× und 8× gedeckt sein (Planbedingung, kein Richter-Gate).
Risiko unverändert: Startkapital 100.000 USD, `max_position_pct = 20`,
`risk_per_trade_pct = 1`, `max_drawdown_pct = 10`, `max_open_positions = 15`,
`max_gross_exposure_pct = 100`, `min_cash_pct = 10`, `max_korrelation = 0,85`.

Richter-Gates unverändert aus `config.toml` `[validierung]`:

| Gate | Grenze |
| --- | --- |
| Walk-Forward-Fenster profitabel | ≥ 60 % (`min_fold_profitabel = 0,6`) |
| Walk-Forward-Fenster | 5 |
| `min_fold_bars` / `min_train_trades` | 50 / 5 |
| Walk-Forward-Netto | > 0 |
| Profit Factor (WF und Holdout) | ≥ 1,15 |
| Drawdown (WF und Holdout) | ≤ 10 % |
| Sharpe | ≥ 0,3 |
| Walk-Forward-Trades | ≥ 25 |
| Holdout-Trades | ≥ 10 |
| Robustheit | ≥ 0,5 |
| Zufallsvergleich | p ≤ 0,10 |
| Monte-Carlo-Drawdown p95 | ≤ 15 % (300 Läufe, 20 Zufallsläufe) |
| Gebühren | durch Netto gedeckt |
| Holdout gegen Kaufen und Halten | mehr Rendite; Marke ≤ 0 gilt als bestanden |

## 7. Mindeststichprobe und Bestätigungsschwelle

- **Mindeststichprobe:** mindestens **25 Walk-Forward-Trades** und mindestens
  **10 Holdout-Trades** (erwartbar ≥ 10). Weniger führt zur Ablehnung, nicht
  zur Schwellensenkung.
- **Kandidat:** Symbol × Variante. Die Familienbestätigung verlangt:
  1. mindestens **10 verschiedene Symbole** mit einem Kandidaten, der alle
     Richter-Gates und die Gebührenbedingung 2×/4×/8× besteht;
  2. Bestehensquote `k / n ≥ 5 %`, wobei `k` die bestandenen Kandidaten und
     `n` die Kandidaten mit Holdout-Zahlen sind (Kandidaten, die die
     Entwicklungs-Gates bestanden haben und deren A-Fenster genau einmal
     geöffnet und protokolliert wurde; 0 Holdout-Trades zählen mit und
     bestehen die Holdout-Gates nicht);
  3. untere 95-%-Grenze des Wilson-Intervalls ≥ **2,5 %**:
     `p = k/n`, `z = 1,959963984540054`,
     `mitte = (p + z²/(2n)) / (1 + z²/n)`,
     `halb = z/(1 + z²/n) × sqrt(p(1−p)/n + z²/(4n²))`,
     `untergrenze = mitte − halb`.
- **Kein gemeinsamer p-Wert** über bestandene Kandidaten; `p ≤ 0,10` gilt je
  Kandidat. Holm/BH bleiben nur explorative Zusatzauswertung. Ein einzelner
  Treffer ist kein Familienbeleg.

## 8. Prüfrahmen

1. **Stufe 0:** Diese Präregistrierung ist vor jeder Evidenz gebunden und
   gehasht. Die Strategie `of1_sweep` ist implementiert und die Setup-Zählung
   steht; die echten Registerzeilen (`python -m orakel experiment --registrieren
   --symbol SYMBOL --strategie of1_sweep --parameter ... --holdout-budget 1
   --zeitrahmen H1 ...`) wurden am 22.12.2026 vor dem Walk-Forward angelegt:
   3.354 unveränderliche OF-Zeilen insgesamt (559 Symbole × 6 Varianten, davon
   1.677 OF-1), je Status `gueltig`, Gates unverändert, Budget 1, 0
   Holdout-Öffnungen.
2. **Stufe 1 Entwicklung:** nur O-post-Entwicklung bis 31.12.2023;
   Walk-Forward, Gates, Robustheit, Zufallsvergleich und Monte-Carlo nur dort;
   Holdout bleibt zu. Vorher Setup-Zählung nach Abschnitt 5. Der Lauf vom
   22.12.2026 hielt diese Grenze ein und öffnete den Holdout nicht.
3. **Stufe 2 Holdout:** nur Kandidaten mit bestandener Entwicklung und
   machbarer Variante; genau **eine** Öffnung je Kandidat im gebundenen
   A-Fenster, Protokollzeile vor der Rechnung (fail-closed), Budget 1, kein
   Nachrücken, kein Zweitbester. Zusätzlich Gebührenbedingung 2×/4×/8×.
4. **Stufe 3 Schattenbuch:** automatisch eingefroren, Vorwärtsauswertung nur
   nach Urteilszeitpunkt.
5. **Paper:** H1 ist im Paper-Takt nicht ausführbar; kein Paper-Nachweis,
   `order_freigabe = false`.

## 9. Abbruchkriterien

- Hash von Manifest, Qualitätsbericht, Profil, Konfiguration, A-Fenster oder
  Symbolliste weicht ab oder Bindung fehlt: Lauf ungültig, nicht auswerten.
- Datenqualitätsfehler (unlesbare Datei, Duplikate, nicht monotone oder
  unmögliche Kerze): Lauf stoppen; kein Ersatz durch andere Daten.
- O-pre nötig oder verwendet, Seite B oder alter 8-Symbol-Holdout verwendet,
  anderes Fenster als das gebundene A-Fenster: unzulässig, Lauf ungültig.
- Gate, Parameter, Raster, Fenster, Symbolliste, Kostenstufe oder Schwelle nach
  dem ersten Blick auf das versiegelte Fenster geändert: explorativ, kein Beleg.
- Holdout mehr als einmal je Kandidat geöffnet oder Budget 1 überschritten:
  Kandidat gesperrt, kein Nachrücken.
- Weniger als 25 Walk-Forward-Trades oder weniger als 10 erwartbare
  Holdout-Trades: ablehnen, keine Schwellensenkung.
- Variante verfehlt die Setup-Mindestbedingung, Familie verfehlt die
  Bestätigungsschwelle oder ein Abbruch tritt ein: Familie ist für diese
  Datenbasis geschlossen; keine neuen Varianten, kein Nachjustieren, keine
  Ersatzsymbole.

## 10. Grenzen

Long-only; keine Short-Regeln; keine Delta-, Absorptions- oder
Orderbuch-Aussage; Spread-Filter aus; H1-Kerzen mit Overnight- und
Wochenendlücken; Ziel am Schlusskurs erkannt; bekannte systemische Lücke im
A-Fenster (01.–13.08.2025) wird nicht korrigiert; keine PnL- oder
Setup-Rechnung in Schritt 2. Die reine Setup-Zählung aus Schritt 6 steht in
Abschnitt 5. Die Strategie `of1_sweep` ist implementiert und fokussiert
getestet; die 3.354 OF-Registerzeilen sind seit 22.12.2026 angelegt (davon
1.677 OF-1), der Entwicklungs-Walk-Forward ist gerechnet. Der Holdout bleibt
versiegelt und wird erst nach ausdrücklicher Freigabe und nur für bestandene
Entwicklungskandidaten einmalig geöffnet.

## 11. Ergebnis Registrierung und Entwicklungs-Walk-Forward (22.12.2026)

`scripts/of_entwicklung.py` prüfte die Bindungen (Präregistrierung,
Datenbasis, Symbolliste, Setup-Bericht, Gates) und registrierte alle sechs
Varianten vor dem Walk-Forward: **3.354** unveränderliche Registerzeilen (559
Symbole × 6 Varianten, je Holdout-Budget 1), **3.354 gültig**, **0 gesperrt**,
**0 Holdout-Öffnungen**, Gates unverändert (`1442b559b5cab1e94e42a89fb5315d02bad8e67a9061344b211f5e14f38e7c13`).

Für OF-1 prüfte der Richter jeden der **1.677** registrierten Kandidaten
(Symbol × Variante) einzeln auf den 8.155.438 O-post-Entwicklungszeilen der
559 Symbole bis 31.12.2023, jeweils mit genau der gebundenen Variante als
festem Parameter (keine Parameterwahl zwischen Varianten): **1.677 Prüfungen**,
**100 bestanden**, **1.577 abgelehnt**, **1.185 ohne Parameter** (feste Variante
im finalen Trainingsfenster nicht akzeptiert; WF-Kennzahlen bleiben leer),
**42.348 WF-Trades**. Die Robustheit prüfte derselbe unveränderte Richtercode
gegen die beiden anderen Varianten der Familie (L=20/40/55). Die zusätzliche
Kostenbedingung 2×/4×/8× (kein Richter-Gate) erfüllten 24 der 100 bestandenen
Kandidaten. Kein Holdout-Preis wurde an den Richter gegeben, 0
A-Fenster-Zeilen geparst; O-pre, Seite B und alter 8-Symbol-Holdout blieben
unberührt, V-Ergebnisse ungenutzt, keine Order. Der Bericht bindet zusätzlich
den unveränderten Richter (`e73541ea607d238af7a1e5aed5a486a78774f3c48e5b69b82e12844f289a44e3`)
und Backtest (`f1147d03cda8a8fe57363a5d4c324671155acf48d7e8fb8daf758aa5839a6bcf`).

- Registrierungsbericht: `artifacts/paper-testplan/of-experimentregistrierung.json`
  (SHA-256 `a8f1388c5d9e1753bfa8eae17f1c422e6fd3014d9b9acb01f14ca06693811710`)
- Walk-Forward-Bericht: `artifacts/paper-testplan/of-entwicklung-walk-forward.json`
  (SHA-256 `3d0662f5718ff0a1a1f3b90e6399db5506bde0289b833f77665f723e38281790`)
  und `artifacts/paper-testplan/of-entwicklung-walk-forward.md`
  (SHA-256 `0772b255df2a093656b71345919aea1a7f553b9849b41698c700a212f5f3ca76`)
  mit Sidecars.


  mit Sidecars.

## 12. Nachtrag vor der Holdout-Oeffnung (25.12.2026): Auswahl der 44 Kandidaten

Dieser Nachtrag wurde vor dem ersten Lesen von A-Fenster-Kerzen und vor der
ersten Holdout-Protokollzeile festgeschrieben. Die gebundenen JSON-Artefakte
`artifacts/paper-testplan/praeregistrierung-OF-1.json` (SHA-256
`8d2293d3ba0fe0b615026bb721a45ee0809d062da07d2651c216750884e0161c`) und
`artifacts/paper-testplan/praeregistrierung-OF-2.json` (SHA-256
`f1125b51bc1c05bb0d6a520cdff66adb7dc6e2914a88babd74fc716bf26db3ce`) bleiben
unveraendert; Regeln, Parameter, Gates, Schwellen, Datenfenster und
Risikogrenzen werden nicht geaendert. Der Nachtrag legt nur die freigegebene
Holdout-Stichprobe fest.

- **Auswahlregel:** Von den 165 Entwicklungsgewinnern (`entwicklung_bestanden=true`
  und `finaler_parameter` vorhanden) im gebundenen Entwicklungsbericht werden
  genau die 44 Kandidaten geoeffnet, die die zusaetzliche Kostenbedingung
  2x/4x/8x erfuellen (`kosten_bedingung_2x_4x_8x_erfuellt=true`; Gebuehren je
  Kostenstufe durch `|Netto|` gedeckt: `Gebuehren < |Netto| + 1e-9`). Keine
  Ersetzung, kein Nachruecken, keine neuen Kandidaten; jeder Kandidat hat genau
  eine Holdout-Oeffnung (Budget 1).
- **Familienverhaeltnis vor der Oeffnung:** Die Auswahl umfasst 24 OF-1- und
  20 OF-2-Kandidaten (Verhaeltnis 24:20 = 6:5; 54,55 % : 45,45 %) auf 34
  Symbolen. Vergleich der Entwicklungsgewinner: 165 = 100 OF-1 : 65 OF-2
  (60,61 % : 39,39 %). Nicht ausgewaehlt: 121 = 76 OF-1 : 45 OF-2.
- **Varianten der Auswahl:** OF-1-L20 6, OF-1-L40 10, OF-1-L55 8, OF-2-N20 8,
  OF-2-N40 7, OF-2-N80 5.
- **Festgeschriebenes Auswahlartefakt:**
  `artifacts/paper-testplan/of-holdout-auswahl.json` mit SHA-256
  `ab820ee30a76beacc8a48176224f9c6dca2b449b43e510709d8c6d5896332cc7` und
  `artifacts/paper-testplan/of-holdout-auswahl.md` mit SHA-256
  `00dbdaf0513ef52ed77b7affb3a070b5ce9c4acbdc0216a24610a25a7c5e2748`; die
  Vorpruefung war read-only und hat keine A-Fenster-Preise gelesen und keine
  Holdout-Protokollzeile geschrieben.
- **Vollstaendigkeit:** Die 121 nicht ausgewaehlten Entwicklungsgewinner werden
  nicht geoeffnet. Im Holdout-Ergebnisbericht werden sie zur
  Vollstaendigkeitspruefung mit `holdout_oeffnungen=0` gefuehrt und zaehlen
  nicht in `n` der Familienbestaetigung; `n=44`. Die unveraenderte
  Familienbestaetigung verlangt weiterhin mindestens 10 Symbole mit bestandenem
  Kandidaten, eine Bestehensquote >= 5 % und eine untere 95-%-Wilson-Grenze
  >= 2,5 %.
- **Oeffnung:** Genau eine Oeffnungswelle; je Kandidat eine Protokollzeile vor
  der Richterrechnung (`pruefe_holdout`, fail-closed), danach der Kostentest
  2x/4x/8x auf demselben Holdout-Fenster ohne weitere Oeffnung. Seite B und der
  alte 8-Symbol-Holdout bleiben zu; `order_freigabe=false`; Paper only; kein
  Nachziehen.
