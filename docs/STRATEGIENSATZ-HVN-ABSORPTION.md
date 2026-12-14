# H1-Orderflow-Näherung: HVN, Imbalance, Absorption, Heatmap

Stand: 13.12.2026. **Studie, Paper only.** Der Richter, seine Gates, die
Kostenstufen und `order_freigabe = false` bleiben unverändert.

## Frage

Lassen sich vier Orderflow-Konzepte mit den vorhandenen H1-Kerzen (OHLC,
Tick-Volumen, Spread) so abbilden, dass daraus eine klare, deterministische
Long-Strategie entsteht? Die Studie prüft diese Strategie auf denselben 8
Symbolen und mit demselben Walk-Forward-/Holdout-Split wie der übrige
H1-Strategiensatz.

## Regeln

Alle Werte werden aus abgeschlossenen Kerzen bis einschliesslich der
Signal-Kerze berechnet. Die Ausführung erfolgt zur folgenden Eröffnung.

### 1. HVN-Näherung

- Für die Signal-Kerze `i` werden die letzten `N` Kerzen **vor** `i`
  betrachtet (`i-N` bis `i-1`).
- Jede Kerze verteilt ihr Tick-Volumen gleichmässig auf die Preisfelder, die
  ihre Spanne `[low, high]` berührt.
- Die Feldbreite ist `0.75 × ATR(14)` der Kerze `i-1`. Bei mehr als 200
  Feldern wird die Breite auf `(höchstes Hoch − tiefstes Tief) / 200`
  vergrössert.
- Die HVN-Zone ist das Feld mit dem höchsten kumulierten Tick-Volumen. Bei
  Gleichstand gewinnt das **tiefere** Feld.
- `N` ist 20, 40 oder 80 Kerzen.

Das ist eine **Preis-Histogramm-Näherung**, kein Orderbuch. Echte HVN-Knoten
entstehen aus dem Volumen je Preislevel; hier wird das Volumen einer Kerze
gleichmässig über ihre Spanne verteilt.

### 2. Heatmap-Näherung

- In den letzten `20` Kerzen vor der Signal-Kerze muss die HVN-Zone
  mindestens `2` Mal berührt worden sein.
- Berührung: `low <= zone_oben` **und** `high >= zone_unten`.
- Damit ist die Zone ein mehrfach getesteter Bereich, nicht nur ein
  einzelner Ausreisser.

### 3. Imbalance-Näherung

- In den letzten `5` Kerzen vor der Signal-Kerze muss mindestens eine
  **bärische** Kerze liegen.
- Ihr Körperanteil `|close − open| / (high − low)` ist mindestens `0.55`.
- Ihre Spanne berührt die HVN-Zone (`low <= zone_oben` und
  `high >= zone_unten`).

Das ist eine starke gerichtete Bewegung **in die Zone hinein**. Ein echtes
Orderflow-Imbalance-Mass (Aggressor-Seite, Bid/Ask-Volumen) ist damit nicht
messbar.

### 4. Absorption

Die Signal-Kerze erfüllt alle Bedingungen:

- Tick-Volumen `>= k ×` Durchschnitt der letzten `20` Kerzen.
  `k` ist `1.01` (leicht über dem Durchschnitt) oder `1.50` (deutlicher
  Volumenspike).
- Körperanteil `<= 0.50` (kleiner Körper).
- Unterer Dochtanteil `(min(open, close) − low) / (high − low) >= 0.20`
  (deutliche Ablehnung unten).
- `close > open` (bullische Kerze).
- Die Kerze berührt die Zone: `low <= zone_oben` und `high >= zone_unten`.
- `zone_unten <= close <= zone_oben + 0.25 × ATR(14)` (Schluss zurück in
  oder direkt über der Zone).
- Spread-Filter: aktueller Spread `<= 1.5 ×` Median der letzten `40` Kerzen.
  Ist der Median null oder fehlt der Spread, wird nicht gefiltert.

### 5. Long-Einstieg

Ein Long-Signal entsteht nur, wenn **alle** Bedingungen aus 1 bis 4 erfüllt
sind und der Schluss der Kerze **vor** der Signal-Kerze über der Zone liegt
(`close[i-1] > zone_oben`). Damit kommt der Preis von oben in die Zone. Der
Backtest kauft zur Eröffnung der nächsten Kerze.

### 6. Stop, Ziel und Haltedauer

- **Stop:** `min(low der Signal-Kerze, zone_unten) − 0.25 × ATR(14)` der
  Signal-Kerze. Der Stop muss unter dem Schlusskurs liegen.
- **Ziel:** `close + 2.0 × (close − stop)`. Das Ziel wird über den
  Schlusskurs erkannt; verkauft wird zur folgenden Eröffnung.
- **Maximale Haltedauer:** `24` H1-Kerzen. Danach wird die Position zur
  folgenden Eröffnung geschlossen.
- **Stop zuerst:** Liegen Stop und Ziel in derselben Kerze, gilt der Stop.
  Das macht der unveränderte Backtest so.

### 7. Short-Regeln

Die Short-Seite ist exakt gespiegelt definiert. Sie wird **nicht ausgeführt**,
weil der unveränderte Richter long-only ist. Die Formeln:

| Baustein | Short-Bedingung |
|---|---|
| Vorzeichen | `close[i-1] < zone_unten` (Preis kommt von unten) |
| Imbalance | in den letzten 5 Kerzen: `close > open`, `abs(close−open)/(high−low) >= 0.55`, Zone berührt |
| Absorption | Volumen `>= k ×` 20er-Durchschnitt, Körper `<= 0.50`, oberer Docht `(high − max(open,close))/(high−low) >= 0.20`, `close < open`, Zone berührt |
| Schluss | `zone_unten − 0.25 × ATR <= close <= zone_oben` |
| Stop | `max(high der Signal-Kerze, zone_oben) + 0.25 × ATR`, muss über dem Schluss liegen |
| Ziel | `close − 2.0 × (stop − close)` |
| Haltedauer | maximal 24 H1-Kerzen; Stop zuerst |

**Diese Regeln werden nicht getestet.** Der unveränderte Richter und der
Backtest sind long-only (`ziel > 0` eröffnet Long, `ziel <= 0` schliesst).
Eine Short-Ausführung würde einen Eingriff in den Richter oder den Backtest
verlangen. Das ist mit der Vorgabe „Richter unverändert“ nicht vereinbar.

## Parameter-Raster

| Parameter | Werte | Rolle |
|---|---|---|
| `profil_fenster` | 20, 40, 80 | HVN-Fenster |
| `absorp_vol` | 1.01, 1.50 | Volumenspike |
| `zone_atr` | 0.75 | Zonenbreite |
| `imbalance_body` | 0.55 | Imbalance-Körper |
| `absorp_body` | 0.50 | maximaler Absorptionskörper |
| `absorp_wick` | 0.20 | minimaler unterer Docht |
| `setup_fenster` | 5 | Fenster für die Imbalance-Kerze |
| `touch_fenster` | 20 | Fenster für die Heatmap |
| `min_touches` | 2 | minimale Zonen-Berührungen |
| `stop_puffer_atr` | 0.25 | Stop-Puffer |
| `zonen_puffer_atr` | 0.25 | Puffer über der Zonenoberkante (fest im Code) |
| `tp_r` | 2.0 | Ziel als R-Vielfaches |
| `max_hold` | 24 | maximale Haltedauer |

Das sind **6 Kombinationen** aus 3 Profilfenstern × 2 Volumenspikes. Die
übrigen Werte sind fest und werden nicht optimiert.

## Test-Setup

- 8 H1-Symbole: AAPL, AMD, AMZN, CSCO, INTC, IWM, JPM, KO.
- Derselbe Walk-Forward-/Holdout-Split wie im H1-Strategiensatz.
- Der Holdout dieser 8 Werte ist verbraucht, wie im
  [Prüfplan](STRATEGIENSATZ-STUFE1-PRUEFPLAN.md) festgehalten. Die Zahlen
  sind deshalb keine frische Evidenz.
- `max_position_pct` aus der unveränderten `config.toml` (20 %).
- Kostenstufen 1×, 2×, 4×, 8×.
- Richter, Gates und Schwellen unverändert; `order_freigabe = false`.
- Mehrfachtest: Holm und BH über die gemessenen p-Werte; zusätzlich die
  konservative Schranke über alle Parameterkombinationen.

## Ergebnisse

**Ergebnis: 0 von 8 Kandidaten besteht.** Der volle H1-Sammellauf hat 64
Kandidaten (8 Strategien × 8 Symbole), 0 bestanden und 64 abgelehnt. Davon
haben 24 keine Parameterwahl; bei `hvn_absorption` sind es IWM und KO.

| Kennzahl | Wert |
|---|---|
| HVN-Kandidaten | 8 |
| Bestanden | **0** |
| Abgelehnt | **8** |
| Ohne Parameterwahl | 2 (IWM, KO) |
| Holdout mit Zahlen | 6 |
| Holdout positiv | 2 (AMZN +0,09 %, INTC +1,05 %) |
| Besser als Kaufen und Halten | **0** |
| p-Werte (nur HVN) | 6 |
| Holm (α = 0,10, nur HVN) | **3 von 6** |
| BH (q = 0,10, nur HVN) | **5 von 6** |
| 48 Kombinationen, fehlende p = 1 | Holm **3**, BH **3** |

Im vollen Sammellauf zählen **40 p-Werte** aus **200 Parameterkombinationen**.
Holm besteht **20 von 40**, BH **26 von 40**. Zählt man die 160 fehlenden
p-Werte konservativ als 1, bleiben Holm **20** und BH **20**. Das ist eine
untere Schranke, kein vollständiger 200er-Test.

### Je Symbol

| Symbol | N | k | WF Trades | WF Netto % | WF PF | HO Trades | HO Netto % | HO PF | K&H % | Delta pp | MC DD p95 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AAPL | 80 | 1,01 | 3 | 0,12 | 1,51 | 1 | −0,16 | 0,00 | 89,30 | −89,46 | n/a (1) |
| AMD | 20 | 1,01 | 5 | 0,64 | 1,94 | 2 | −0,95 | 0,00 | 277,41 | −278,36 | n/a (2) |
| AMZN | 40 | 1,01 | 0 | 0,00 | – | 4 | 0,09 | 1,18 | 81,84 | −81,75 | n/a (4) |
| CSCO | 40 | 1,01 | 1 | −0,42 | 0,00 | 1 | −0,15 | 0,00 | 122,14 | −122,29 | n/a (1) |
| INTC | 40 | 1,01 | 7 | −0,15 | 0,87 | 2 | 1,05 | 6,07 | 57,99 | −56,94 | n/a (2) |
| IWM | – | – | – | – | – | – | – | – | – | – | n/a (0) |
| JPM | 80 | 1,01 | 2 | 0,71 | 6,04 | 3 | −0,41 | 0,08 | 113,90 | −114,31 | n/a (3) |
| KO | – | – | – | – | – | – | – | – | – | – | n/a (0) |

`N` = Profilfenster, `k` = Volumenspike. WF = Walk-Forward, HO = Holdout,
PF = Profit Factor, K&H = Kaufen und Halten, Delta = Holdout-Rendite minus
K&H in Prozentpunkten. **MC DD p95 ist für alle Kandidaten `n/a`:** Der
Richter berechnet ihn erst ab 10 Trades; der Höchstwert in dieser Studie ist 4
Holdout-Trades. Die Zahl wird nicht geschätzt und die Richtergrenze nicht
geändert.

### Kostenstufen: Holdout-Netto in USD

| Symbol | 1× | 2× | 4× | 8× |
|---|---:|---:|---:|---:|
| AAPL | −156,32 | −166,27 | −186,16 | −225,93 |
| AMD | −945,04 | −964,77 | −1.004,22 | −1.074,75 |
| AMZN | 86,71 | 46,84 | −39,48 | −196,64 |
| CSCO | −150,15 | −162,05 | −185,86 | −233,46 |
| INTC | 1.053,93 | 1.019,66 | 953,66 | 819,29 |
| IWM | – | – | – | – |
| JPM | −411,88 | −441,66 | −501,20 | −614,49 |
| KO | – | – | – | – |

Nur INTC bleibt bei 8× Kosten positiv; das sind aber nur 2 Holdout-Trades.
AMZN kippt zwischen 2× und 4× ins Minus. Alle anderen sind schon bei 1×
negativ.

### Warum die Kandidaten scheitern

- **AAPL, AMD, CSCO, JPM:** zu wenige Walk-Forward- und Holdout-Trades,
  negative oder zu kleine Holdout-Rendite, kein Vorsprung gegen K&H. AAPL
  scheitert am Zufallsvergleich (p = 0,25); CSCO besteht ihn (p = 0,05),
  scheitert aber am Robustheitstest (0,33). Bei AMD und JPM kommt ebenfalls der
  Robustheitstest hinzu.
- **AMZN:** null Walk-Forward-Trades; die 4 Holdout-Trades sind mit +0,09 %
  praktisch flach und weit unter K&H (+81,84 %). Bei 4× Kosten negativ.
- **INTC:** Walk-Forward netto −0,15 % und nur 7 WF-Trades; der Holdout ist mit
  +1,05 % positiv und übersteht alle Kostenstufen, aber 2 Trades sind keine
  belastbare Stichprobe. K&H liegt bei +57,99 %.
- **IWM, KO:** kein Parameter im letzten Trainingsfenster; alle Parameter
  waren mit mindestens 5 Trades netto negativ. Der Holdout bleibt zu.

### Einordnung

Die vier Konzepte lassen sich deterministisch abbilden, aber das Muster ist
auf H1 **zu selten**. Kein Kandidat erreicht die Mindestzahl von 25
Walk-Forward-Trades; die Holdout-Zahlen liegen bei 1 bis 4 Trades, die
Walk-Forward-Zahlen bei 0 bis 7. Damit sind die Rendite- und
Monte-Carlo-Zahlen nicht belastbar. Der einzige Holdout mit mehr als 1 %
Rendite ist INTC (+1,05 %, 2 Trades); AMZN ist mit +0,09 % praktisch flach.
Beides ist kein Strategieergebnis.


## Grenzen gegenüber echtem Tick-/Orderbuch-Orderflow

- **Keine Aggressor-Seite.** Tick-Volumen sagt nicht, ob Käufer oder
  Verkäufer aggressiv waren. Die Imbalance ist nur eine Kerzenkörper-Näherung.
- **Keine Orderbuch-Tiefe.** Eine HVN-Zone ist ein Volumen-Histogramm, keine
  ruhende Limit-Order-Wand. „Heatmap“ zählt Berührungen, keine Liquidität.
- **Keine Tick-Ausführung.** Stop und Ziel werden an H1-Kerzen erkannt; die
  Reihenfolge innerhalb einer Kerze ist unbekannt. Der Backtest nimmt den
  Stop zuerst an.
- **Volumen je Kerze.** Das Volumen wird gleichmässig über die Kerzenspanne
  verteilt. Echte Profile sind feiner und asymmetrisch.
- **Spread nur als Filter.** Der Spread geht nicht in die Kostenrechnung ein;
  die Kostenstufen 1× bis 8× bleiben unverändert.
- **Long-only.** Die Short-Regeln sind definiert, aber nicht ausführbar.

## Reproduzierbarkeit

```bash
PYTHONUTF8=1 .venv/Scripts/python.exe scripts/strategiensatz_pruefung.py \
  --daten daten/stufe1/prepared/h1 --strategie hvn_absorption
```

Der volle Lauf ohne `--strategie` prüft den gesamten H1-Strategiensatz und
weist die Mehrfachtest-Kennzahlen aus. Berichtsartefakte bleiben unversioniert.
