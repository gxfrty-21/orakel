# H1-Strategiensatz: Prüfung am Richter

**Stand:** 13.12.2026. Geprüft wurden alle 8 Strategien, die im H1-Raster
registriert sind, auf denselben 8 Symbolen wie die Prüfung von
`level_reentry`. **Bestanden: 0 von 64 Kandidaten.** Kein Kandidat schlägt im
Holdout Kaufen und Halten. Richter-Regeln, Gates, Parameterraster und die
Paper-Sperre sind unverändert.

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
  `level_reentry` (3), `hvn_absorption` (6). Das sind 64 Kandidaten aus
  Strategie und Symbol.
- **Richter:** dieselben Funktionen wie im Strategie-Bericht
  (`beurteile_walk_forward`, versiegelter Holdout, Robustheit,
  Zufallsvergleich, Monte-Carlo). Keine Regel und keine Schwelle wurde
  geändert.
- **Kosten:** Modell `stueck` mit 0,005 USD je Stück (mindestens 1,00 USD) und
  2 Basispunkten Slippage je Seite. Der Kostentest wiederholt dieselben
  Fenster und den Holdout mit 1×, 2×, 4× und 8× Kosten.
- **Befehl (Skript versioniert):**
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/strategiensatz_pruefung.py`
- **Ergebnisdateien:** `artifacts/strategiensatz/strategiensatz-pruefung.json`
  und `.md` (nicht versioniert).

## Ergebnis

| Strategie | Bestanden | Holdout mit Zahlen | Holdout positiv | Besser als K&H | 8× positiv | Beste Holdout-Rendite | K&H dazu |
|---|---:|---:|---:|---:|---:|---|---:|
| `ema_cross` | 0/8 | 5 | 5 | 0 | 3/5 | AMD 33,77 % | 277,41 % |
| `donchian` | 0/8 | 6 | 5 | 0 | 3/6 | AMD 16,88 % | 277,41 % |
| `rsi_reversion` | 0/8 | 8 | 8 | 0 | 3/8 | AMD 18,69 % | 277,41 % |
| `momentum` | 0/8 | 4 | 2 | 0 | 1/4 | AMD 20,66 % | 277,41 % |
| `trend_regime` | 0/8 | 3 | 3 | 0 | 1/3 | AMD 37,44 % | 277,41 % |
| `h1_retest` | 0/8 | 3 | 3 | 0 | 3/3 | INTC 25,02 % | 57,99 % |
| `level_reentry` | 0/8 | 5 | 4 | 0 | 3/5 | AMD 13,49 % | 277,41 % |
| `hvn_absorption` | 0/8 | 6 | 2 | 0 | 1/6 | INTC 1,05 % | 57,99 % |

- **24 von 64 Kandidaten** erhalten im letzten Trainingsfenster keinen
  Parameter; der Richter führt sie als abgelehnt. Bei ihnen blieb jeder
  Parameter mit mindestens 5 Trades netto negativ, oder es gab zu wenige
  Trades.
- **40 Kandidaten** haben Holdout-Trades. Davon sind 32 nach Kosten positiv.
  **Keiner** schlägt Kaufen und Halten; das ist ein Pflicht-Gate.
- Fünf Kandidaten bestehen **alle übrigen Gates** und scheitern nur am
  Vergleich mit Kaufen und Halten: `donchian`/AAPL, `rsi_reversion`/CSCO,
  `rsi_reversion`/KO, `trend_regime`/AMZN und `level_reentry`/JPM. Bei
  `trend_regime`/AMZN entfällt der Robustheitstest, weil das Raster nur einen
  Parameter hat.
- Der kleinste Abstand bei einem einzelnen Kandidaten ist
  `ema_cross`/INTC: 26,99 % gegen 57,99 % Kaufen und Halten, also −31,00
  Prozentpunkte.
- Bei **8× Kosten** bleiben 18 Kandidaten im Holdout positiv; keiner schlägt
  Kaufen und Halten. Die 3 von 3 bei `h1_retest` beruhen auf 1 bis 5 Trades und
  sind nicht belastbar.

## Mehrfachtest

Der Bericht weist zwei Lesarten aus. Die **gemessene** Korrektur läuft über
**40 p-Werte** aus **200 geprüften Parameterkombinationen**: Holm (α = 0,10)
besteht **20 von 40**, BH (q = 0,10) **26 von 40**.

Für die **200er-Familie** fehlen 160 p-Werte. Das sind 136 nicht gewählte
Rasterpunkte der 40 Kandidaten mit Parameter plus 24 feste Strategien ohne
Parameterwahl. Zählt man sie konservativ als p = 1, bestehen Holm **20 von
200** und BH **20 von 200**. Das ist eine **untere Schranke**, kein
vollständiger Test. Ein echter 200er-Test bräuchte p-Werte für alle
Kombinationen. Die 40er-Korrektur deckt die Auswahl aus 200 nicht ab; die
200er-Schranke zeigt, dass der BH-Wert 26 nicht robust ist. Holm bleibt bei
20.

Die p-Werte sind Diagnostik auf dem Entwicklungsteil nach der Parameterwahl;
sie sind keine Holdout-p-Werte. Auch die 40er-Korrektur entfernt die
Auswahlverzerrung nicht; sie beschreibt nur die 40 Diagnostik-Tests. Die
Antwort auf die Frage «muss sie über 200 laufen?» lautet deshalb: Ja, wenn die
Aussage die ganze Suche umfasst; nein, wenn sie nur die 40 gemessenen Tests
umfasst. Mit den vorhandenen Daten ist eine vollständige 200er-Korrektur nicht
möglich.

BH 26 entsteht, weil die p = 0,05 bei m = 40 die entsprechenden Ränge
bestehen. Bei m = 200 liegt die Schwelle für diese Ränge tiefer; die Werte
fallen weg.
BH setzt Unabhängigkeit oder PRDS voraus; die Fenster überlappen sich. Beide
Zahlen sind deshalb beschreibend, nicht bestätigend. Weil 20 Zufallsläufe nur
Stufen von 0,05 liefern, bestehen die Holm-Schwellen von 0,0025 (40er) und
0,0005 (200er) praktisch nur bei p = 0. Das Urteil bleibt **0 von 64**;
Richter und Schwellen sind unverändert.

## Wie der Vergleich mit Kaufen und Halten zu lesen ist

Der Vergleich ist ein Pflicht-Gate des Richters: Die Strategie muss im Holdout
mehr Rendite erzielen als ein Kauf am Holdout-Anfang und ein Verkauf am Ende.
Der Backtest setzt je Position aber höchstens **20 % des Kontos** ein
(`max_position_pct`); Kaufen und Halten ist zu 100 % investiert. Im Holdout
lag die Zeit im Markt zwischen 22 % und 100 % (Mittel 52 %). Das Gate verlangt
damit, dass ein Konto mit einem Positionsdeckel ein voll investiertes Depot
schlägt. Der Vergleich ist für die Strategien strukturell nachteilig.

Die Aussage «0 von 64» gilt deshalb für dieses Gate und diese 8 Symbole. Sie
ist kein Beweis, dass keine der Strategien einen Vorteil hat. Eine Studie mit
100 % Deckel steht in
[STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md](STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md).
Auch dort besteht kein Kandidat; zwei Holdouts auf INTC schlagen Kaufen und
Halten, verletzen aber andere Gates. Die Gegenprobe mit festen Parametern steht
in
[STRATEGIENSATZ-DECKEL-FESTPARAMETER.md](STRATEGIENSATZ-DECKEL-FESTPARAMETER.md):
Dort schlägt nur ein Kandidat Kaufen und Halten, weil die Neuwahl einem
Kandidaten erst einen Parameter gab. Ohne die 1-%-Risikogrenze und mit 100 %
Deckel steht die Studie in
[STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md](STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md):
Dort schlagen zwei von 34 Holdouts Kaufen und Halten, alle 34 verletzen die
10-%-Drawdown-Grenze.

## Einordnung

- Auf dieser Stichprobe besteht keine Strategie die Gates. Die Trendfolger
  (`ema_cross`, `donchian`, `trend_regime`) und `momentum` haben im
  Walk-Forward oft positive Zahlen, im Holdout aber viel weniger Ertrag als
  Kaufen und Halten. `rsi_reversion` ist die einzige Strategie mit
  Holdout-Zahlen auf allen 8 Symbolen und bleibt trotzdem deutlich dahinter.
- `h1_retest` findet auf H1 kaum Signale: 15 Walk-Forward-Trades auf drei
  Symbole. Seine Holdout-Zahlen (1 bis 5 Trades) sind nicht aussagekräftig.
- `hvn_absorption` findet ebenfalls kaum Signale: 18 Walk-Forward-Trades auf
  sechs Symbolen, 0 bis 7 je Symbol. Zwei Holdouts sind positiv, aber keiner
  schlägt Kaufen und Halten. Die Regeln und Grenzen stehen in
  [STRATEGIENSATZ-HVN-ABSORPTION.md](STRATEGIENSATZ-HVN-ABSORPTION.md).
- Das Ergebnis gilt für diese Definitionen, dieses Raster und diese 8
  US-Werte. Es ist keine Marktaussage. `order_freigabe = false` und die
  Paper-Sperre bleiben unverändert; der Paper-Takt ist M15 und sieht
  `h1_retest`, `level_reentry` und `hvn_absorption` nicht.

## Nächster Schritt

Der Holdout dieser 8 Werte ist verbraucht. Eine frische Prüfung auf dem
Stufe-1-Universum braucht vorab festgelegte Gates, eine Teilung der Symbole und
Regeln gegen Mehrfachtests. Das steht im
[Prüfplan](STRATEGIENSATZ-STUFE1-PRUEFPLAN.md); gerechnet ist dort noch nichts.

## Reproduzierbarkeit

- Zwei Läufe mit denselben Daten und demselben Raster ergaben dieselben
  Zahlen. Die `level_reentry`-Werte stimmen mit dem früheren Einzelbericht
  überein (AMD 13,49 %, AMZN 8,05 %, JPM 7,81 %, KO 6,48 %, INTC −9,49 %).
- Die 1×-Stufe des Kostentests stimmt bei allen 40 Kandidaten mit Kostentest
  mit den normalen Walk-Forward- und Holdout-Zahlen überein. Nur Kandidaten mit
  Parameter erhalten einen Kostentest.
- Der Lauf öffnet den versiegelten Holdout je Kandidat einmal und protokolliert
  die Öffnung in einer temporären SQLite-Datei, die danach gelöscht wird.
