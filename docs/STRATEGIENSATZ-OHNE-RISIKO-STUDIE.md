# Strategiensatz ohne Risikogrenze und ohne Positionsdeckel: Studie

**Stand:** 13.12.2026, Referenzen ergänzt am 14.12.2026. Reine Studie: Wie
schneidet der H1-Strategiensatz gegen Kaufen und Halten ab, wenn das Risiko je
Trade von 1 % auf 100 % steigt und der Deckel je Position von 20 % auf 100 %?
**Bestanden: 0 von 56 Kandidaten.** Zwei von 34 Holdouts schlagen die rohe
Marktrendite; gegen die gedeckelte Referenz schlagen 7 von 34. Alle 34
verletzen die 10-%-Drawdown-Grenze. Paper-Sperre und `order_freigabe = false`
bleiben unverändert.

## Aufbau

- **Daten und Raster:** dieselben 8 H1-Symbole (AAPL, AMD, AMZN, CSCO, INTC,
  IWM, JPM, KO), dieselben 7 Strategien und dasselbe Parameterraster wie im
  Hauptbericht. 56 Kandidaten.
- **Zwei Änderungen, nur in einer temporären Konfiguration:**
  `risk_per_trade_pct` steigt von 1 % auf 100 %, `max_position_pct` von 20 % auf
  100 %. `config.toml` bleibt unverändert.
- **Was 100 % Risiko bedeuten:** Das 1-%-Risiko ist keine Zielgrösse, sondern
  eine Obergrenze. Bei 100 % begrenzt sie nichts mehr: Die Stückzahl folgt dem
  Deckel und dem Bargeld. Die Risikogrenze erlaubt das 100/Stop-Abstand-fache
  des Kontos als Nominal — bei 1 % Stop das Hundertfache, bei 0,5 % das
  Zweihundertfache. Weil nach dem Kauf mindestens 10 % Bargeld bleiben müssen,
  gehen höchstens **90 % des Kontos** in eine Position. Auch der Brutto-Deckel
  bleibt bei 100 %.
- **Gleich bleiben:** alle Richter-Gates, dieselben Kosten und derselbe
  Kostentest 1×/2×/4×/8×.
- **Befehl:**
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/strategiensatz_pruefung.py --positionsdeckel-pct 100 --risiko-pct 100 --vergleich artifacts/strategiensatz-deckel-100/strategiensatz-pruefung.json`
- **Ergebnisdateien:** `artifacts/strategiensatz-deckel-100-risiko-100/strategiensatz-pruefung.json`
  und `.md` (nicht versioniert).
- **Wichtig:** Der Lauf wählt die Parameter unter der neuen Grösse erneut. Er
  ist deshalb kein reines Hochskalieren. Wie viel die Neuwahl ausmacht, steht
  unten.

## Ergebnis

| Strategie | Kandidaten | Holdout mit Zahlen | positiv | schlägt K&H (roh) | schlägt K&H nur Deckel | schlägt K&H gedeckelt | Ø Holdout-Rendite | bester Holdout |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ema_cross` | 8 | 5 | 5 | 1 | 1 | 2 | 63,79 % | AMD 150,60 % |
| `donchian` | 8 | 6 | 5 | 0 | 0 | 0 | 14,70 % | AMD 49,38 % |
| `rsi_reversion` | 8 | 8 | 8 | 1 | 1 | 1 | 48,32 % | AMD 110,83 % |
| `momentum` | 8 | 4 | 2 | 0 | 0 | 0 | 23,26 % | AMD 67,13 % |
| `trend_regime` | 8 | 3 | 3 | 0 | 0 | 1 | 77,54 % | AMD 215,16 % |
| `h1_retest` | 8 | 3 | 3 | 0 | 0 | 0 | 126,80 % | AMD 249,20 % (1 Trade) |
| `level_reentry` | 8 | 5 | 4 | 0 | 0 | 3 | 26,58 % | AMD 57,22 % |

- **34 Kandidaten** haben Holdout-Trades; 30 davon sind nach Kosten positiv.
- **Alle 34** überschreiten im Holdout die Drawdown-Grenze von 10 %. Der
  Drawdown liegt im Mittel bei **29,01 %**, der grösste bei **63,51 %**
  (`h1_retest`/INTC).
- **22 von 56** erhalten im letzten Trainingsfenster keinen Parameter; der
  Richter führt sie als abgelehnt.
- Bei **8× Kosten** bleiben 17 Kandidaten im Holdout positiv. Die rohe
  Marktrendite schlägt dort keiner.

### Drei K&H-Referenzen

Bei 100 % Deckel ist die reine Deckel-Referenz gleich der rohen Marktrendite:
beide unterstellen 100 % Kapital. Die gedeckelte Referenz skaliert zusätzlich
mit der Zeit im Markt.

| Referenz | Treffer | von |
|---|---:|---:|
| K&H roh (100 % Kapital) | 2 | 34 |
| K&H nur Deckel | 2 | 34 |
| K&H gedeckelt (Deckel × Zeit im Markt) | 7 | 34 |

Die zwei rohen Treffer sind `ema_cross`/INTC und `rsi_reversion`/AMZN. Fünf
weitere schlagen die gedeckelte Referenz: `ema_cross`/AMD, `trend_regime`/AMD
sowie `level_reentry` auf AMZN, JPM und KO. Ihre Zahlen stehen unten.

### Die zwei Kandidaten über Kaufen und Halten (roh)

| Kandidat | Parameter | Holdout | K&H roh | K&H nur Deckel | K&H gedeckelt | Mehrwert roh | Mehrwert gedeckelt | Trades | PF | max DD | Walk-Forward |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `ema_cross`/INTC | fast=10, slow=100 | 114,05 % | 57,99 % | 57,99 % | 29,40 % | +56,06 pp | +84,65 pp | 80 | 1,70 | 42,39 % | Netto −23.866,56 USD, PF 0,77 |
| `rsi_reversion`/AMZN | periode=14, buy_below=35, exit_above=70 | 106,15 % | 81,84 % | 81,84 % | 47,06 % | +24,31 pp | +59,09 pp | 136 | 1,37 | 26,51 % | Netto positiv, DD 34,61 %, Monte-Carlo 70,56 % |

Bei 100 % Deckel sind «K&H roh» und «K&H nur Deckel» gleich. Die gedeckelte
Referenz ist kleiner, weil sie nur den Zeitanteil im Markt unterstellt.

### Weitere fünf über der gedeckelten Referenz

| Kandidat | Holdout | K&H roh | K&H nur Deckel | K&H gedeckelt | Mehrwert gedeckelt | Zeit im Markt |
|---|---:|---:|---:|---:|---:|---:|
| `ema_cross`/AMD | 150,60 % | 277,41 % | 277,41 % | 145,92 % | +4,68 pp | 52,6 % |
| `trend_regime`/AMD | 215,16 % | 277,41 % | 277,41 % | 95,98 % | +119,18 pp | 34,6 % |
| `level_reentry`/AMZN | 36,87 % | 81,84 % | 81,84 % | 19,56 % | +17,31 pp | 23,9 % |
| `level_reentry`/JPM | 37,01 % | 113,90 % | 113,90 % | 24,83 % | +12,18 pp | 21,8 % |
| `level_reentry`/KO | 31,07 % | 56,35 % | 56,35 % | 15,55 % | +15,52 pp | 27,6 % |

Alle fünf verletzen Gates; ihre Gründe stehen im Bericht.

Die beiden rohen Treffer scheitern an den Gates:

- `ema_cross`/INTC verliert im Walk-Forward Geld (PF 0,77) und ist dort nur in
  20 % der Fenster profitabel.
- `rsi_reversion`/AMZN verletzt die Drawdown-Grenze im Walk-Forward (34,61 %)
  und im Monte-Carlo (70,56 %).

Der Holdout allein reicht nicht. Der Richter verlangt, dass die Strategie auch
im Walk-Forward-Teil besteht.

## Vergleich mit 100 % Deckel und 1 % Risiko

Die Studie [ohne Deckel](STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md) lässt das Risiko
bei 1 %. Der Vergleich steht fest im Bericht: Start mit
`--vergleich artifacts/strategiensatz-deckel-100/strategiensatz-pruefung.json`,
Feld `vergleich` im JSON und Abschnitt «Vergleich mit 100 % Deckel, 1 % Risiko»
im Markdown. Über die 31 Kandidaten, die beide Läufe mit Holdout-Zahlen
auswerten:

| Kennzahl | 100 % Deckel, 1 % Risiko | 100 % Deckel, 100 % Risiko |
|---|---:|---:|
| Holdout-Rendite im Mittel | 20,49 % | 47,01 % |
| Drawdown im Mittel | 17,31 % | 28,75 % |
| Höhere Rendite als vorher | – | 24 von 31 |
| Niedrigere Rendite | – | 7 von 31 |
| Gleicher Parameter | – | 25 von 31 |

- Die mittlere Rendite steigt um **26,52 Prozentpunkte**, der mittlere Drawdown
  um **11,44**. Mehr Grösse bringt mehr Ertrag und mehr Verlust.
- **Sieben Kandidaten werden schlechter.** Ein grosser Verlust zu Beginn
  verkleinert das Konto stärker, und die späteren Trades rechnen auf weniger
  Kapital. `h1_retest`/INTC fällt von 90,15 % auf 21,36 %. Der erste Trade
  (August 2023 bis April 2025) verliert mit voller Grösse 42.367,49 USD statt
  995,01 USD; der letzte Gewinntrade bringt danach 68.211,34 USD statt
  98.816,53 USD.
- **Sechs von 31** erhalten einen anderen Parameter. Die Neuwahl erklärt
  deshalb nur einen Teil des Unterschieds, nicht den ganzen.
- **Nicht in beiden Läufen enthalten:** `ema_cross`/INTC (114,05 %) hat im
  Vergleichslauf keinen Parameter, `donchian`/INTC (58,25 %) hat ihn nur dort.
  Die zwei rohen Gewinner lassen sich deshalb nicht direkt paaren. Die Tabelle
  im Bericht zählt nur die 31 Paare; die Gesamtzahl der rohen Gewinner oben
  (zwei) ist grösser.

## Warum die Rendite nicht um Faktor 5 steigt

- **Zeit im Markt:** Im Holdout liegt sie im Mittel bei 52,5 %. Kaufen und
  Halten ist immer investiert.
- **Mindestbargeld:** 10 % des Kontos bleiben immer in Bargeld; höchstens 90 %
  gehen in eine Position.
- **Ausstiege:** Jede Strategie geht zwischen den Signalen in Bargeld. In diesen
  Phasen macht sie keine Rendite.

## Grenzen

- Der versiegelte Holdout wird mit diesem Lauf erneut geöffnet: nach dem
  Hauptbericht, der 100-%-Studie und der Gegenprobe mit festen Parametern. Jede
  Öffnung erhöht die Chance auf ein zufällig gutes Ergebnis. Die Zahlen sind
  deshalb keine unabhängige Bestätigung.
- Die Parameter wurden unter der neuen Grösse gewählt. Der Lauf zeigt das
  Ergebnis dieser Regeln, nicht das beste Ergebnis bei 1 % Risiko.
- Nur 8 US-Werte und ein Holdout je Kandidat. Das ist keine Marktaussage.
- `order_freigabe = false`, die Paper-Sperre und die Regeln in `config.toml`
  bleiben unverändert. Die Studie ist keine Handelsfreigabe.

## Reproduzierbarkeit

- Der Lauf wurde am 14.12.2026 mit dem erweiterten Skript neu erzeugt. Die
  berichteten Zahlen stimmen mit dem früheren Lauf überein.
- Die 1×-Stufe des Kostentests stimmt bei allen 34 Kandidaten mit dem normalen
  Holdout überein.
- Zwei Läufe mit denselben Argumenten ergeben dieselben Zahlen; nur
  Zeitstempel und Laufdauer unterscheiden sich.
- Das Skript bricht ab, wenn `order_freigabe` nicht `false` ist oder der Richter
  nicht auf H1 läuft. Die Grenzen stehen nur in der Tempdatei.
- `config.toml` ist nach dem Lauf unverändert: `max_position_pct = 20.0`,
  `risk_per_trade_pct = 1.0`, `order_freigabe = false`.
