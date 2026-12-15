# Strategiensatz: Belastbarkeitsprüfung der Gewinner

**Stand:** 14.12.2026, versioniert am 15.12.2026. **Explorativ.** Die
Holdouts der 8 Symbole sind verbraucht. Diese Prüfung öffnet keinen neuen
Holdout, ändert keine Richter-Regel und ist kein neues Urteil. Sie prüft die
Gewinner der drei Läufe mit 20 % Deckel, 100 % Deckel und ohne Risikogrenze
auf vier Arten: Gate-Attribution, zeitgleiche Referenz, Trade-Bootstrap sowie
Sharpe und Drawdown.

## Kurzfassung

- **Die zeitgleiche Referenz nimmt den meisten Gewinnern den Vorsprung.**
  Von 25 Zeilen (11 gedeckelte Gewinner bei 20 %, 4 bei 100 %, 7 ohne
  Risikogrenze; dazu 3 zusätzliche Near-Misses) schlagen nur **8** die
  Referenz mit den exakten Marktphasen. Bei 20 % sind es 6 von 11 Gewinnern,
  bei 100 % 1 von 4 und ohne Risikogrenze 1 von 7.
- **Kein Kandidat hat ein 95-%-Bootstrap-Intervall über null.** Der Anteil
  der Resamples mit Mittelwert ≤ 0 liegt bei den besten Kandidaten bei etwa
  0,08; auch das ist bei 25 Zeilen und mehreren Tests kein Beleg.
- **Die 5 Near-Misses bei 20 % sind fast alle keine Sieger.** Nur
  `level_reentry`/JPM schlägt die zeitgleiche Referenz, um 0,11 pp. Der
  Trade-Bootstrap liegt bei 0,00 pp und umfasst null. Die Skalar-Referenz
  hatte noch 2 von 5 gezeigt.
- **Die grösseren Läufe liefern keinen bestandenen Kandidaten.** Bei 100 %
  Deckel verletzen 30 von 32 die Holdout-Drawdown-Grenze, ohne Risikogrenze
  alle 34. Die zeitgleichen Sieger sind `h1_retest`/INTC mit 5 Trades (100 %)
  und `ema_cross`/AMD mit 75 Trades (100 % Risiko). Beide verletzen mehrere
  Gates.
- **Der einzige wiederholte Hinweis ist `ema_cross`/AMD.** Derselbe Kandidat
  schlägt die zeitgleiche Referenz bei 20 % (+9,97 pp) und ohne Risikogrenze
  (+21,82 pp), mit 75 Trades, besserem Sharpe und einem Trade-Mittel von
  +0,17 bzw. +0,18 pp. Der Drawdown liegt aber bei 10,72 % bzw. 37,11 %; der
  Kandidat scheitert an Drawdown und Monte-Carlo.
- **Die rohen Gewinner sind nicht die robusten Gewinner.** Bei 100 % Risiko
  verlieren beide rohen Gewinner gegen die zeitgleiche Referenz. Der einzige
  zeitgleiche Sieger dort, `ema_cross`/AMD, ist kein roher Gewinner. Das ist
  eine Diagnose, keine Änderung des Gates.

## Aufbau und Daten

Geprüft werden die drei Berichte:

- [H1-Prüfung mit 20 % Deckel](STRATEGIENSATZ-H1-PRUEFUNG.md):
  `artifacts/strategiensatz/strategiensatz-pruefung.json`.
- [Studie mit 100 % Deckel](STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md):
  `artifacts/strategiensatz-deckel-100/strategiensatz-pruefung.json`.
- [Studie ohne Risikogrenze](STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md):
  `artifacts/strategiensatz-deckel-100-risiko-100/strategiensatz-pruefung.json`.

Die Prüfung umfasst alle gedeckelten Gewinner dieser Berichte sowie die
Kandidaten, die nur am rohen Kaufen-und-Halten-Vergleich scheitern
(Near-Misses). Das sind 25 Zeilen: 11 Gewinner bei 20 %, 4 bei 100 %, 7 ohne
Risikogrenze und 3 zusätzliche Near-Misses, die nicht schon unter den 11
Gewinnern sind. Zwei der 5 Near-Misses (`rsi_reversion`/KO und
`level_reentry`/JPM) sind gleichzeitig gedeckelte Gewinner.

Die Holdout-Zahlen werden mit denselben Parametern und derselben
H1-Konfiguration nachgerechnet. Alle 25 Zeilen reproduzieren die
Berichtszahlen (Toleranz 0,05). Die Prüfung nutzt die Holdout-Aufteilung
aus dem Richter, nicht die Richter-Bewertung; der Backtest läuft direkt. Sie
schreibt keine Datenbank.

## Methode

- **Gate-Attribution:** Die Gründe aus den drei Berichten werden je Kandidat
  ohne Doppelzählung einem Gate zugeordnet. Die Zuordnung umfasst auch
  «Holdout-Netto positiv»; im JSON steht `sonstiges = 0`, es bleibt kein
  unbekannter Grund übrig.
- **Zeitgleiche Referenz:** Kaufen und Halten investiert nur in den
  Marktphasen der Strategie. Einstieg zum Open des Einstiegsbars, Ausstieg bei
  einem Signal zum Open des Ausstiegsbars, sonst zum Close. Der Deckel wirkt
  je Bar auf die Marktrendite; die Bar-Renditen werden verkettet. Kosten sind
  wie in allen K&H-Referenzen nicht enthalten. Die exakte Stop-Lage innerhalb
  einer Kerze ist nicht gespeichert; sie wird über den Close angenähert.
- **Trade-Bootstrap:** 10.000 Resamples der Trades mit festem Seed. Gezeigt
  wird der mittlere Vorteil je Trade gegenüber der Marktrendite im selben
  Trade-Fenster (Spalte «Trade-Mittel»). Der Anteil der Resamples mit
  Mittelwert ≤ 0 ist ein Mass für die Unsicherheit; er ist kein neuer
  p-Wert-Test und nicht für Mehrfachtests korrigiert.
- **Sharpe und Drawdown:** Dieselbe H1-Jahresbasis und dieselbe
  Drawdown-Funktion wie im Richter. «S/Z» bedeutet Strategie gegen
  zeitgleiche Referenz.

Die zeitgleiche Referenz ist keine kleinere Variante der rohen Zahl. Sie kann
**grösser** sein als die rohe Marktrendite, wenn die Strategie in starken
Phasen investiert war. Genau das passiert bei `donchian`/INTC und
`rsi_reversion`/AMZN. Die frühere gedeckelte Referenz verteilte die
Marktrendite gleichmässig über das Fenster; sie war deshalb zu tief, wenn die
Strategie die starken Phasen traf. Sie kann auch zu hoch sein, wenn die
Strategie in schwachen Phasen investiert war; bei `ema_cross`/AMD mit 20 %
waren es 29,18 % statt 23,80 %.

## Gate-Attribution

| Lauf | mit Holdout | genau ein Gate | nur K&H | häufigste Verletzungen |
|---|---:|---:|---:|---|
| 20 % Deckel, 1 % Risiko | 34 | 5 | 5 | K&H 34, WF-Profit-Factor 14, Monte-Carlo 13, WF-Fenster 13, Robustheit 11 |
| 100 % Deckel, 1 % Risiko | 32 | 0 | 0 | Holdout-Drawdown 30, K&H 30, WF-Drawdown 29, Monte-Carlo 28, WF-Fenster 10 |
| 100 % Deckel, 100 % Risiko | 34 | 0 | 0 | Holdout-Drawdown 34, K&H 32, WF-Drawdown 29, Monte-Carlo 26, WF-Fenster 16 |

Bei 20 % verletzen **alle 34** das rohe K&H-Gate. Nur 5 verletzen **ausschliesslich**
dieses Gate: `donchian`/AAPL, `rsi_reversion`/CSCO, `rsi_reversion`/KO,
`trend_regime`/AMZN und `level_reentry`/JPM. Bei 100 % und ohne Risikogrenze
gibt es keinen Kandidaten mit nur einem Gate. Drawdown, K&H und Monte-Carlo
dominieren dort.

## Die 5 Near-Misses bei 20 %

| Kandidat | Holdout | K&H roh | K&H skalar | K&H zeitgleich | Δ skalar | Δ zeitgleich | Trade-Mittel pp [95-%-CI] | Anteil ≤ 0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `donchian`/AAPL | 6,65 % | 89,30 % | 10,73 % | 6,92 % | −4,08 pp | −0,27 pp | −0,05 [−0,17; 0,07] | 0,807 |
| `rsi_reversion`/CSCO | 11,59 % | 122,14 % | 13,83 % | 13,32 % | −2,24 pp | −1,73 pp | −0,07 [−0,14; 0,01] | 0,951 |
| `rsi_reversion`/KO | 4,92 % | 56,35 % | 4,89 % | 6,43 % | +0,03 pp | −1,51 pp | −0,07 [−0,12; −0,03] | 0,999 |
| `trend_regime`/AMZN | 4,09 % | 81,84 % | 6,76 % | 5,34 % | −2,67 pp | −1,25 pp | −0,04 [−0,08; 0,01] | 0,930 |
| `level_reentry`/JPM | 7,81 % | 113,90 % | 4,97 % | 7,70 % | +2,84 pp | **+0,11 pp** | 0,00 [−0,10; 0,12] | 0,552 |

Nur `level_reentry`/JPM hält gegen die zeitgleiche Referenz, und das um
0,11 pp. Sein Trade-Mittel ist 0,00 pp; das Intervall umfasst null. Die
Skalar-Referenz hatte bei `rsi_reversion`/KO noch einen Vorsprung von
0,03 pp gezeigt; die zeitgleiche Referenz dreht ihn in −1,51 pp. Bei
`level_reentry`/JPM schrumpft der Vorsprung von +2,84 pp auf +0,11 pp. Die
drei übrigen Near-Misses verlieren ebenfalls.

## Die Gewinner bei 20 % Deckel

Die Tabelle enthält die 11 gedeckelten Gewinner. Die 3 zusätzlichen
Near-Misses (`donchian`/AAPL, `rsi_reversion`/CSCO, `trend_regime`/AMZN)
stehen in der Tabelle oben; sie sind nicht gedeckelte Gewinner.

| Kandidat | Holdout | K&H skalar | K&H zeitgleich | Δ zeitgleich | Trades | Sharpe S/Z | max DD S/Z | Trade-Mittel pp [95-%-CI] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ema_cross`/AMD | 33,77 % | 29,18 % | 23,80 % | **+9,97 pp** | 75 | 1,71 / 1,45 | 10,72 / 9,84 % | +0,17 [−0,07; 0,45] |
| `ema_cross`/INTC | 26,99 % | 5,88 % | 25,85 % | +1,14 pp | 80 | 1,35 / 1,47 | 11,81 / 10,83 % | −0,09 [−0,32; 0,09] |
| `rsi_reversion`/AMZN | 10,32 % | 7,61 % | 15,43 % | −5,11 pp | 104 | 1,11 / 1,61 | 6,57 / 4,96 % | −0,18 [−0,38; −0,01] |
| `rsi_reversion`/INTC | 11,45 % | 6,59 % | 16,40 % | −4,95 pp | 149 | 0,74 / 0,98 | 11,39 / 13,10 % | −0,21 [−0,43; −0,01] |
| `rsi_reversion`/IWM | 4,63 % | 4,13 % | 7,55 % | −2,92 pp | 120 | 0,72 / 1,15 | 5,72 / 5,36 % | −0,11 [−0,19; −0,03] |
| `rsi_reversion`/KO | 4,92 % | 4,89 % | 6,43 % | −1,51 pp | 93 | 1,27 / 1,64 | 3,16 / 3,10 % | −0,07 [−0,12; −0,03] |
| `trend_regime`/AMD | 37,44 % | 19,20 % | 31,10 % | **+6,34 pp** | 96 | 2,30 / 2,17 | 8,40 / 9,13 % | +0,04 [−0,12; 0,22] |
| `h1_retest`/INTC | 25,02 % | 10,54 % | 14,75 % | **+10,27 pp** | 5 | 0,76 / 0,72 | 39,49 / 17,43 % | +0,15 [−0,05; 0,39] |
| `level_reentry`/AMZN | 8,05 % | 3,91 % | 8,02 % | +0,03 pp | 73 | 1,26 / 1,20 | 3,93 / 4,20 % | −0,01 [−0,11; 0,11] |
| `level_reentry`/JPM | 7,81 % | 4,97 % | 7,70 % | +0,11 pp | 74 | 1,44 / 1,43 | 3,38 / 3,23 % | 0,00 [−0,10; 0,12] |
| `level_reentry`/KO | 6,48 % | 3,11 % | 8,71 % | −2,23 pp | 106 | 1,90 / 2,59 | 2,54 / 2,13 % | −0,10 [−0,16; −0,04] |

**6 von 11** Gewinnern schlagen die zeitgleiche Referenz: `ema_cross`/AMD,
`ema_cross`/INTC, `trend_regime`/AMD, `h1_retest`/INTC, `level_reentry`/AMZN
und `level_reentry`/JPM. Keiner hat ein 95-%-Intervall über null. Drei davon
haben ein negatives oder praktisch null mittleres Trade-Ergebnis; ihr
Konto-Vorsprung kommt nicht aus einem statistisch belegten Trade-Timing. Die fünf Verlierer sind
`rsi_reversion` auf AMZN, INTC, IWM und KO sowie `level_reentry`/KO.

Die zwei besten 20-%-Kandidaten:

- **`ema_cross`/AMD:** grösster Konto-Vorsprung mit einer plausiblen
  Stichprobe (+9,97 pp, 75 Trades), Sharpe 1,71 gegen 1,45, Trade-Mittel
  +0,17 pp. Der Drawdown liegt mit 10,72 % knapp über der 10-%-Grenze; dazu
  scheitert der Kandidat am rohen K&H, an Monte-Carlo und am
  Walk-Forward-Drawdown.
- **`trend_regime`/AMD:** bestes Risikoprofil (+6,34 pp, Sharpe 2,30 gegen
  2,17, Drawdown 8,40 % gegen 9,13 %). Das Trade-Mittel ist aber nur
  +0,04 pp; das Intervall umfasst null. Der Kandidat scheitert am
  rohen K&H, an Monte-Carlo und am Walk-Forward-Drawdown.

`h1_retest`/INTC schlägt die zeitgleiche Referenz um 10,27 pp, hat aber nur
5 Trades und einen Drawdown von 39,49 % gegen 17,43 %. Das ist kein
belastbarer Vorsprung.

## Die Gewinner bei 100 % Deckel

| Kandidat | Holdout | K&H skalar | K&H zeitgleich | Δ zeitgleich | Trades | Sharpe S/Z | max DD S/Z | Trade-Mittel pp [95-%-CI] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `donchian`/INTC | 58,25 % | 29,05 % | 100,32 % | **−42,07 pp** | 109 | 1,49 / 1,24 | 25,54 / 49,13 % | −0,09 [−0,25; 0,07] |
| `h1_retest`/INTC | 90,15 % | 52,71 % | 15,77 % | **+74,38 pp** | 5 | 1,19 / 0,72 | 61,52 / 67,64 % | +0,15 [−0,05; 0,40] |
| `level_reentry`/AMZN | 34,05 % | 19,56 % | 40,66 % | −6,61 pp | 73 | 1,52 / 1,20 | 11,76 / 20,98 % | 0,00 [−0,11; 0,12] |
| `level_reentry`/KO | 27,40 % | 15,55 % | 50,23 % | **−22,83 pp** | 106 | 1,77 / 2,59 | 10,85 / 10,44 % | −0,10 [−0,16; −0,04] |

Nur `h1_retest`/INTC hält, mit 5 Trades und einem Drawdown von 61,52 %.
`donchian`/INTC ist das klarste Beispiel für die zu tiefe Skalar-Referenz:
Die Skalar-Zahl war 29,05 %, die zeitgleiche Referenz 100,32 %. Der Kandidat
hatte in genau den starken Marktphasen investiert; ein Benchmark mit
derselben Marktzeit hätte 100,32 % gebracht, nicht 29,05 %. Aus dem
scheinbaren Vorsprung von +29,20 pp wird −42,07 pp. `level_reentry`/KO
verliert ebenfalls deutlich; `level_reentry`/AMZN verliert leicht.

Alle 4 Gewinner verletzen mindestens 4 Gates. Bei 100 % Deckel verletzen
30 von 32 Kandidaten die Holdout-Drawdown-Grenze.

## Die Gewinner ohne Risikogrenze

| Kandidat | Holdout | K&H skalar | K&H zeitgleich | Δ zeitgleich | Trades | Sharpe S/Z | max DD S/Z | Trade-Mittel pp [95-%-CI] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ema_cross`/AMD | 150,60 % | 145,92 % | 128,78 % | **+21,82 pp** | 75 | 1,66 / 1,45 | 37,11 / 42,39 % | +0,18 [−0,06; 0,45] |
| `ema_cross`/INTC | 114,05 % | 29,40 % | 140,57 % | **−26,52 pp** | 80 | 1,38 / 1,47 | 42,39 / 47,30 % | −0,09 [−0,32; 0,09] |
| `rsi_reversion`/AMZN | 106,15 % | 47,06 % | 172,48 % | **−66,33 pp** | 136 | 1,78 / 2,22 | 26,51 / 22,49 % | −0,15 [−0,30; −0,02] |
| `trend_regime`/AMD | 215,16 % | 95,98 % | 229,85 % | **−14,69 pp** | 96 | 2,27 / 2,17 | 32,90 / 38,62 % | +0,04 [−0,12; 0,22] |
| `level_reentry`/AMZN | 36,87 % | 19,56 % | 40,66 % | −3,79 pp | 73 | 1,24 / 1,20 | 17,21 / 20,98 % | 0,00 [−0,11; 0,12] |
| `level_reentry`/JPM | 37,01 % | 24,83 % | 40,88 % | −3,87 pp | 74 | 1,46 / 1,43 | 14,01 / 15,46 % | +0,00 [−0,09; 0,13] |
| `level_reentry`/KO | 31,07 % | 15,55 % | 50,23 % | **−19,16 pp** | 106 | 1,90 / 2,59 | 10,97 / 10,44 % | −0,10 [−0,16; −0,04] |

Nur `ema_cross`/AMD hält, mit 75 Trades, Sharpe 1,66 gegen 1,45, aber einem
Drawdown von 37,11 %. Die beiden rohen Gewinner `ema_cross`/INTC und
`rsi_reversion`/AMZN verlieren deutlich gegen die zeitgleiche Referenz. Der
einzige zeitgleiche Sieger ist dort kein roher Sieger. Alle 7 Gewinner
verletzen die Holdout-Drawdown-Grenze; alle 34 Kandidaten verletzen sie.

## Sharpe und Drawdown

- Die zeitgleiche Referenz hat oft den **höheren Sharpe**. Die Strategie hat
  häufig den tieferen Drawdown, weil sie zwischen den Trades in Bargeld ist.
  Ein tieferer Drawdown allein ist noch kein Vorteil; die Rendite muss den
  Unterschied tragen.
- `ema_cross`/AMD ist der einzige Kandidat mit einem besseren Sharpe in zwei
  Läufen (1,71 gegen 1,45 bei 20 %, 1,66 gegen 1,45 ohne Risikogrenze). Bei
  20 % liegt der Drawdown mit 10,72 % knapp über der Grenze, ohne
  Risikogrenze bei 37,11 %.
- `trend_regime`/AMD hat bei 20 % das beste Risikoprofil (Sharpe 2,30 gegen
  2,17, Drawdown 8,40 % gegen 9,13 %). Der Rendite-Vorsprung ist aber klein
  (+6,34 pp), und der Trade-Bootstrap umfasst null.
- `h1_retest`/INTC hat bei 100 % einen besseren Sharpe (1,19 gegen 0,72),
  aber einen Drawdown von 61,52 % und nur 5 Trades. Bei 20 % ist der
  Drawdown 39,49 % gegen 17,43 %; der Rendite-Vorsprung ist kein
  risikoadjustierter Vorsprung.
- `donchian`/INTC hat bei 100 % einen besseren Sharpe (1,49 gegen 1,24) und
  einen tieferen Drawdown (25,54 % gegen 49,13 %), gibt aber sehr viel
  Rendite auf (58,25 % gegen 100,32 %). Das Gate verlangt Rendite; der
  Kandidat fällt durch.
- `level_reentry`/AMZN und `level_reentry`/JPM haben bei 100 % und ohne
  Risikogrenze einen leicht besseren Sharpe und einen tieferen Drawdown,
  aber 3,79 bis 6,61 pp weniger Rendite. Ihre Trade-Intervalle umfassen
  null.

## Einordnung

1. **Die zeitgleiche Referenz ist die fairere Lesung; je nach Marktphase
   ist sie strenger oder milder.** Sie ersetzt die gleichmässig verteilte
   Näherung für die Belastbarkeit. Die
   früheren Studien bleiben für ihre Definition gültig; ihre gedeckelte Zahl
   war aber zu tief, wenn die Strategie in starken Phasen investiert war.
   `donchian`/INTC (29,05 % skalar, 100,32 % zeitgleich) und
   `rsi_reversion`/AMZN (47,06 % skalar, 172,48 % zeitgleich) sind die
   deutlichsten Beispiele.
2. **Die 5 Near-Misses tragen die Hoffnung auf ein faireres Gate nicht.**
   Sie scheitern alle am rohen K&H; nur einer schlägt die zeitgleiche
   Referenz, um 0,11 pp, mit einem Trade-Mittel von 0,00 pp und einem
   Intervall, das null umfasst. Die Skalar-Referenz hatte 2 von 5 gezeigt;
   die zeitgleiche Referenz reduziert das auf 1 von 5.
3. **Die grösseren Läufe liefern keinen bestandenen Kandidaten.** Bei 100 %
   Deckel verletzen 30 von 32 die Holdout-Drawdown-Grenze; ohne Risikogrenze
   alle 34. Die zeitgleichen Sieger haben 5 Trades (100 %) oder einen Drawdown
   von 37,11 % (100 % Risiko). Der Befund deutet auf die fehlende robuste
   Kante, nicht auf den Positionsdeckel.
4. **Die rohen Gewinner sind nicht die robusten Gewinner.** Bei 100 %
   Risiko verlieren `ema_cross`/INTC und `rsi_reversion`/AMZN gegen die
   zeitgleiche Referenz. Der einzige zeitgleiche Sieger, `ema_cross`/AMD,
   ist dort kein roher Gewinner. Das rohe Gate und die faire Referenz wählen
   unterschiedliche Kandidaten. Das ist eine Diagnose; das Gate bleibt
   unverändert.
5. **Der einzige wiederholte Hinweis ist `ema_cross`/AMD.** Derselbe
   Kandidat schlägt die zeitgleiche Referenz bei 20 % und ohne Risikogrenze,
   mit 75 Trades, besserem Sharpe und einem Trade-Mittel von +0,17 bzw.
   +0,18 pp. Der Effekt ist aber nicht auf dem 5-%-Niveau signifikant (Anteil
   ≤ 0 ≈ 0,08), und der Drawdown liegt bei 10,72 % bzw. 37,11 %.
   `trend_regime`/AMD ist bei 20 % risikoadjustiert ähnlich gut, aber der
   Trade-Vorteil ist schwächer (Anteil ≤ 0 = 0,34). Beide sind Kandidaten für eine frische, vorab festgelegte
   Prüfung, keine Freigabe.
6. **Die h1_retest-Treffer sind kein Beleg.** 5 Trades, Drawdown 39,49 %
   (20 %) bzw. 61,52 % (100 %), und mehrere verletzte Gates. Sie bleiben
   Sonderfälle.

## Grenzen

- Die zeitgleiche Referenz ist eine Näherung: Einstieg zum Open, Signal-
  Ausstieg zum Open, Stop- und End-Ausstieg zum Close. Ein Stop innerhalb
  der Kerze wird über den Close angenähert. Die exakte Stop-Lage steht nicht
  im Trade-Datensatz.
- Die Referenz enthält keine Kosten; die Strategie enthält Kosten. Das ist
  dieselbe Konvention wie in den drei früheren K&H-Referenzen.
- Der Bootstrap resampelt Trades, nicht einen neuen Holdout. Er zeigt die
  Streuung der Trades, nicht die Streuung der Strategie über neue Daten.
- Die Intervalle sind je Kandidat und nicht für Mehrfachtests korrigiert.
  Bei 25 Zeilen und mehreren Läufen ist auch ein Anteil von 0,08 kein Beleg.
- Die 8 Symbole und der Holdout sind verbraucht. Die Prüfung ist explorativ
  und ersetzt keine frische Bestätigung. Die Parameter wurden in jedem Lauf
  neu gewählt; die Gewinner-Sets sind deshalb nicht unabhängig.
- Die Prüfung ändert keine Schwelle, keine Konfiguration und keine
  Paper-Sperre. `order_freigabe = false` bleibt unverändert.

## Reproduzierbarkeit

```bash
PYTHONUTF8=1 .venv/Scripts/python.exe scripts/gewinner_belastbarkeit.py
PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest -q tests/test_gewinner_belastbarkeit.py
```

- Neue Tests: zehn bestanden. Sie decken Gate-Zuordnung (inklusive
  `sonstiges`), zeitgleiche Referenz (inklusive Same-Bar-Signal),
  Trade-Benchmark, Bootstrap und Reproduktionsprüfung ab.
- Alle 25 nachgerechneten Holdout-Zahlen stimmen mit den Berichten überein
  (Toleranz 0,05).
- Ergebnisdateien: `artifacts/gewinner-belastbarkeit/gewinner-belastbarkeit.json`
  und `.md` (nicht versioniert).
- Der Bericht ist versioniert; Prüfskript und Test sind vorerst nicht
  versioniert. Die Prüfung ändert `config.toml` nicht.
