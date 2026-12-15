# H1-Strategiensatz: Prüfung am Richter

**Stand:** 12.12.2026, Referenzen ergänzt am 14.12.2026. Geprüft wurden alle 7
Strategien, die im H1-Raster registriert sind, auf denselben 8 Symbolen wie die
Prüfung von `level_reentry`. **Bestanden: 0 von 56 Kandidaten.** Kein Kandidat
schlägt im Holdout die rohe Marktrendite; gegen die gedeckelte Referenz
schlagen 11 von 34. Richter-Regeln, Gates, Parameterraster und die Paper-Sperre
sind unverändert.

## Frage und Aufbau

Die Prüfung beantwortet zwei Fragen: Besteht eine der Strategien die Gates des
Richters auf echten H1-Kerzen? Und wie schneidet sie gegen Kaufen und Halten
ab? Geprüft wird der ganze Satz, nicht nur ein Kandidat.

- **Daten:** aufbereitete H1-Kerzen aus Stufe 1
  (`daten/stufe1/prepared/h1/Nasdaq/…csv.gz`). 8 Symbole: AAPL, AMD, AMZN,
  CSCO, INTC, IWM, JPM, KO. Je 40.871 bis 41.349 Kerzen, vom 10.09.2003 bis
  11.12.2026.
- **Strategien:** `ema_cross` (4 Parameter), `donchian` (3), `rsi_reversion`
  (4), `momentum` (2), `trend_regime` (1 festes Paar), `h1_retest` (2),
  `level_reentry` (3). Das sind 56 Kandidaten aus Strategie und Symbol.
- **Richter:** dieselben Funktionen wie im Strategie-Bericht
  (`beurteile_walk_forward`, versiegelter Holdout, Robustheit,
  Zufallsvergleich, Monte-Carlo). Keine Regel und keine Schwelle wurde
  geändert.
- **Kosten:** Modell `stueck` mit 0,005 USD je Stück (mindestens 1,00 USD) und
  2 Basispunkten Slippage je Seite. Der Kostentest wiederholt dieselben
  Fenster und den Holdout mit 1×, 2×, 4× und 8× Kosten.
- **Befehl:**
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/strategiensatz_pruefung.py`
- **Ergebnisdateien:** `artifacts/strategiensatz/strategiensatz-pruefung.json`
  und `.md` (nicht versioniert).

## Ergebnis

| Strategie | Bestanden | Holdout mit Zahlen | Holdout positiv | Besser als K&H (roh) | Besser als K&H nur Deckel | Besser als K&H gedeckelt | 8× positiv | Beste Holdout-Rendite | K&H dazu |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| `ema_cross` | 0/8 | 5 | 5 | 0 | 1 | 2 | 3/5 | AMD 33,77 % | 277,41 % |
| `donchian` | 0/8 | 6 | 5 | 0 | 0 | 0 | 3/6 | AMD 16,88 % | 277,41 % |
| `rsi_reversion` | 0/8 | 8 | 8 | 0 | 0 | 4 | 3/8 | AMD 18,69 % | 277,41 % |
| `momentum` | 0/8 | 4 | 2 | 0 | 0 | 0 | 1/4 | AMD 20,66 % | 277,41 % |
| `trend_regime` | 0/8 | 3 | 3 | 0 | 0 | 1 | 1/3 | AMD 37,44 % | 277,41 % |
| `h1_retest` | 0/8 | 3 | 3 | 0 | 1 | 1 | 3/3 | INTC 25,02 % | 57,99 % |
| `level_reentry` | 0/8 | 5 | 4 | 0 | 0 | 3 | 3/5 | AMD 13,49 % | 277,41 % |

- **22 von 56 Kandidaten** erhalten im letzten Trainingsfenster keinen
  Parameter; der Richter führt sie als abgelehnt. Bei ihnen blieb jeder
  Parameter mit mindestens 5 Trades netto negativ, oder es gab zu wenige
  Trades.
- **34 Kandidaten** haben Holdout-Trades. Davon sind 30 nach Kosten positiv.
  **Keiner** schlägt die rohe Marktrendite; das ist ein Pflicht-Gate. Gegen die
  reine Deckel-Referenz schlagen **2**, gegen die gedeckelte **11** von 34.
- Fünf Kandidaten bestehen **alle übrigen Gates** und scheitern nur am
  Vergleich mit Kaufen und Halten: `donchian`/AAPL, `rsi_reversion`/CSCO,
  `rsi_reversion`/KO, `trend_regime`/AMZN und `level_reentry`/JPM. Bei
  `trend_regime`/AMZN entfällt der Robustheitstest, weil das Raster nur einen
  Parameter hat.
- Der kleinste Abstand bei einem einzelnen Kandidaten ist
  `ema_cross`/INTC: 26,99 % gegen 57,99 % Kaufen und Halten, also −31,00
  Prozentpunkte. Gegen die reine Deckel-Referenz liegt derselbe Kandidat
  15,39 pp vorn (11,60 %), gegen die gedeckelte 21,11 pp (5,88 %).
- Bei **8× Kosten** bleiben 17 Kandidaten im Holdout positiv; keiner schlägt
  die rohe Marktrendite. Die 3 von 3 bei `h1_retest` beruhen auf 1 bis 5 Trades
  und sind nicht belastbar.

## Mehrfachtest

Der Bericht weist zusätzlich eine Korrektur für Mehrfachtests aus. Grundlage
sind **34 p-Werte** aus **152 geprüften Parameterkombinationen**. Holm
(α = 0,10) besteht **17 von 34**, BH (q = 0,10) **21 von 34**. Die Korrektur
deckt nur die 34 p-Tests ab; die Auswahl aus den 152 Kombinationen bleibt
unkorrigiert. Weil 20 Zufallsläufe nur Stufen von 0,05 liefern, besteht die
Holm-Schwelle von 0,00294 praktisch nur bei p = 0. Das Urteil bleibt **0 von
56**; Richter und Schwellen sind unverändert.

## Wie der Vergleich mit Kaufen und Halten zu lesen ist

Der Vergleich ist ein Pflicht-Gate des Richters: Die Strategie muss im Holdout
mehr Rendite erzielen als ein Kauf am Holdout-Anfang und ein Verkauf am Ende.
Der Backtest setzt je Position aber höchstens **20 % des Kontos** ein
(`max_position_pct`); Kaufen und Halten ist zu 100 % investiert. Im Holdout
lag die Zeit im Markt zwischen 22 % und 100 % (Mittel 52 %). Das Gate verlangt
damit, dass ein Konto mit einem Positionsdeckel ein voll investiertes Depot
schlägt. Der Vergleich ist für die Strategien strukturell nachteilig.

Der Strategie-Bericht und der Sammelbericht trennen deshalb drei Referenzen:

- **K&H roh:** 100 % Kapital über das ganze Fenster. Diese Zahl nutzt das
  Pflicht-Gate.
- **K&H nur Deckel:** Marktrendite × Positionsdeckel. So viel brächte ein Depot,
  das dauerhaft in der gedeckelten Grösse investiert bleibt. Der Zeitfaktor
  fehlt.
- **K&H gedeckelt:** zusätzlich × Zeit im Markt. Das ist der faire Vergleich für
  ein Konto mit Deckel.

Ein Kandidat, der nur die reine Deckel-Referenz schlägt, verdankt seinen
Vorsprung der geringeren Marktzeit; das ist nur bei negativer Marktrendite
möglich. Im 20-%-Lauf schlagen **0 von 34** die rohe Marktrendite, **2 von 34**
die reine Deckel-Referenz und **11 von 34** die gedeckelte Referenz:

| Referenz | Treffer | von |
|---|---:|---:|
| K&H roh (100 % Kapital) | 0 | 34 |
| K&H nur Deckel | 2 | 34 |
| K&H gedeckelt (Deckel × Zeit im Markt) | 11 | 34 |

Die zwei Treffer gegen die reine Deckel-Referenz sind `ema_cross`/INTC und
`h1_retest`/INTC. Die neun weiteren Treffer gegen die gedeckelte Referenz
schlagen ein dauerhaft 20 % investiertes Depot nicht, aber ein Depot mit
gleichem Deckel und gleichem Zeitanteil (Marktrendite gleichmässig verteilt).
Ihr Vorsprung kommt damit aus dem Zeitpunkt im Markt, nicht aus weniger
Exposure allein. Das Pflicht-Gate des Richters bleibt die rohe Zahl, damit
Urteil und Schwellen unverändert bleiben.

Die Aussage «0 von 56» gilt deshalb für dieses Gate und diese 8 Symbole. Sie
ist kein Beweis, dass keine der Strategien einen Vorteil hat. Eine Studie mit
100 % Deckel steht in
[STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md](STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md).
Auch dort besteht kein Kandidat; zwei Holdouts auf INTC schlagen die rohe
Marktrendite, verletzen aber andere Gates. Die Gegenprobe mit festen Parametern steht
in
[STRATEGIENSATZ-DECKEL-FESTPARAMETER.md](STRATEGIENSATZ-DECKEL-FESTPARAMETER.md):
Dort schlagen bei 20 % Deckel **2** die reine Deckel-Referenz und **11** die
gedeckelte; bei 100 % sind es **1** und **4**. Die rohe Marktrendite schlägt
bei 100 % ein Kandidat, bei 20 % keiner. Die Neuwahl-Studie mit 100 % Deckel
kommt auf zwei rohe Treffer, weil sie einem Kandidaten erst einen Parameter
gab. Ohne die 1-%-Risikogrenze und mit 100 % Deckel steht die Studie in
[STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md](STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md):
Dort schlagen zwei von 34 Holdouts die rohe Marktrendite, alle 34 verletzen die
10-%-Drawdown-Grenze.

## Einordnung

- Auf dieser Stichprobe besteht keine Strategie die Gates. Die Trendfolger
  (`ema_cross`, `donchian`, `trend_regime`) und `momentum` haben im
  Walk-Forward oft positive Zahlen, im Holdout aber viel weniger Ertrag als
  Kaufen und Halten. `rsi_reversion` ist die einzige Strategie mit
  Holdout-Zahlen auf allen 8 Symbolen und bleibt trotzdem deutlich dahinter.
- `h1_retest` findet auf H1 kaum Signale: 15 Walk-Forward-Trades auf drei
  Symbole. Seine Holdout-Zahlen (1 bis 5 Trades) sind nicht aussagekräftig.
- Das Ergebnis gilt für diese Definitionen, dieses Raster und diese 8
  US-Werte. Es ist keine Marktaussage. `order_freigabe = false` und die
  Paper-Sperre bleiben unverändert; der Paper-Takt ist M15 und sieht
  `h1_retest` und `level_reentry` nicht.

## Nächster Schritt

Der Holdout dieser 8 Werte ist verbraucht. Eine frische Prüfung auf dem
Stufe-1-Universum braucht vorab festgelegte Gates, eine Teilung der Symbole und
Regeln gegen Mehrfachtests. Das steht im
[Prüfplan](STRATEGIENSATZ-STUFE1-PRUEFPLAN.md); gerechnet ist dort noch nichts.

## Reproduzierbarkeit

- Zwei Läufe mit denselben Daten und demselben Raster ergaben dieselben
  Zahlen. Die `level_reentry`-Werte stimmen mit dem früheren Einzelbericht
  überein (AMD 13,49 %, AMZN 8,05 %, JPM 7,81 %, KO 6,48 %, INTC −9,49 %).
- Die 1×-Stufe des Kostentests stimmt bei allen 34 Kandidaten mit Kostentest
  mit den normalen Walk-Forward- und Holdout-Zahlen überein. Nur Kandidaten mit
  Parameter erhalten einen Kostentest.
- Der Lauf öffnet den versiegelten Holdout je Kandidat einmal und protokolliert
  die Öffnung in einer temporären SQLite-Datei, die danach gelöscht wird.
