# Strategiensatz ohne 20-%-Positionsdeckel: Studie

**Stand:** 12.12.2026, Referenzen ergänzt am 14.12.2026. Reine Studie: Wie
schneidet der H1-Strategiensatz gegen Kaufen und Halten ab, wenn der Deckel je
Position von 20 % auf 100 % steigt? **Bestanden: 0 von 56 Kandidaten.** Zwei
von 32 Holdouts schlagen die rohe Marktrendite, beide auf INTC; gegen die
gedeckelte Referenz schlagen 4 von 32. Projektregeln, Paper-Sperre und
`order_freigabe = false` bleiben unverändert.

## Aufbau

- **Daten und Raster:** dieselben 8 H1-Symbole (AAPL, AMD, AMZN, CSCO, INTC,
  IWM, JPM, KO), dieselben 7 Strategien und dasselbe Parameterraster wie im
  Hauptbericht. 56 Kandidaten.
- **Einzige Änderung:** `max_position_pct` steigt von 20 % auf 100 %. Die
  Änderung steht nur in einer temporären Konfigurationsdatei; `config.toml`
  wird nicht angefasst.
- **Aktiv bleiben:** 1 % Risiko je Trade, 10 % Mindestbargeld, 100 %
  Brutto-Deckel, alle Richter-Gates, dieselben Kosten und derselbe Kostentest
  1×/2×/4×/8×.
- **Befehl:**
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/strategiensatz_pruefung.py --positionsdeckel-pct 100`
- **Ergebnisdateien:** `artifacts/strategiensatz-deckel-100/strategiensatz-pruefung.json`
  und `.md` (nicht versioniert).
- **Wichtig:** Der Lauf wählt die Parameter unter der neuen Grösse erneut. Er
  ist deshalb kein reines Hochskalieren des Hauptberichts. Die Holdout-Öffnung
  wird in einer temporären SQLite-Datei protokolliert.
- **Gegenprobe mit festen Parametern:** Die Studie
  [Positionsdeckel bei festen Parametern](STRATEGIENSATZ-DECKEL-FESTPARAMETER.md)
  übernimmt die Parameter aus dem 20-%-Lauf und ändert nur den Deckel.

## Ergebnis

| Strategie | Ø Holdout-Rendite 20 % | Ø Holdout-Rendite 100 % | positiv | schlägt K&H (roh) | schlägt K&H nur Deckel | schlägt K&H gedeckelt | 8× positiv | bestanden |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ema_cross` | 14,82 % | 24,05 % | 3/4 | 0/4 | 0/4 | 0/4 | 2/4 | 0/8 |
| `donchian` | 4,91 % | 20,96 % | 5/6 | 1/6 | 1/6 | 1/6 | 4/6 | 0/8 |
| `rsi_reversion` | 9,04 % | 19,33 % | 8/8 | 0/8 | 0/8 | 0/8 | 2/8 | 0/8 |
| `momentum` | 6,34 % | 16,23 % | 2/4 | 0/4 | 0/4 | 0/4 | 1/4 | 0/8 |
| `trend_regime` | 13,98 % | 32,49 % | 3/3 | 0/3 | 0/3 | 0/3 | 1/3 | 0/8 |
| `h1_retest` | 9,85 % | 31,56 % | 3/3 | 1/3 | 1/3 | 1/3 | 3/3 | 0/8 |
| `level_reentry` | 5,27 % | 14,93 % | 3/4 | 0/4 | 0/4 | 2/4 | 1/4 | 0/8 |

Die Mittelwerte gelten nur für die Symbole mit Holdout-Zahlen; die Zahl der
Symbole ist je Strategie verschieden.

- **32 Kandidaten** haben Holdout-Trades; 27 davon sind nach Kosten positiv.
- **30 von 32** überschreiten im Holdout die Drawdown-Grenze von 10 %.
- **24 von 56** erhalten im letzten Trainingsfenster keinen Parameter.
- Bei **8× Kosten** bleiben 14 Kandidaten im Holdout positiv. Nur
  `h1_retest`/INTC schlägt weiterhin die rohe Marktrendite: 77,52 % gegen
  57,99 % (+19,53 pp), mit 5 Trades.

### Drei K&H-Referenzen

Bei 100 % Deckel ist die reine Deckel-Referenz gleich der rohen Marktrendite:
beide unterstellen 100 % Kapital. Die gedeckelte Referenz skaliert zusätzlich
mit der Zeit im Markt.

| Referenz | Treffer | von |
|---|---:|---:|
| K&H roh (100 % Kapital) | 2 | 32 |
| K&H nur Deckel | 2 | 32 |
| K&H gedeckelt (Deckel × Zeit im Markt) | 4 | 32 |

Die zwei rohen Treffer sind `donchian`/INTC und `h1_retest`/INTC. Gegen die
gedeckelte Referenz kommen `level_reentry`/AMZN (34,05 % gegen 19,56 %) und
`level_reentry`/KO (27,40 % gegen 15,55 %) hinzu. Beide liegen unter der rohen
Marktrendite (81,84 % bzw. 56,35 %), schlagen aber ein Depot mit gleichem
Deckel und gleichem Zeitanteil (Marktrendite gleichmässig verteilt). Ihr
Vorsprung kommt damit aus dem Zeitpunkt im Markt, nicht aus weniger Exposure
allein.

### Die zwei Kandidaten über Kaufen und Halten (roh)

| Kandidat | Holdout | K&H roh | K&H nur Deckel | K&H gedeckelt | Mehrwert roh | Mehrwert gedeckelt | Trades | PF | max DD | Urteil |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `donchian`/INTC | 58,25 % | 57,99 % | 57,99 % | 29,05 % | +0,26 pp | +29,20 pp | 109 | 1,60 | 25,54 % | abgelehnt |
| `h1_retest`/INTC | 90,15 % | 57,99 % | 57,99 % | 52,71 % | +32,16 pp | +37,44 pp | 5 | 11,40 | 61,52 % | abgelehnt |

Bei 100 % Deckel sind «K&H roh» und «K&H nur Deckel» gleich. Die gedeckelte
Referenz ist kleiner, weil sie nur den Zeitanteil im Markt unterstellt.

Beide scheitern an den übrigen Gates:

- `donchian`/INTC: Walk-Forward netto −32.805,87 USD, Walk-Forward-Drawdown
  49,15 %, Monte-Carlo-Drawdown 67,77 %, Robustheit 0 %, Holdout-Drawdown
  25,54 %.
- `h1_retest`/INTC: nur 5 Holdout-Trades, nur 5 Walk-Forward-Trades,
  Walk-Forward-Sharpe 0,21, Robustheit 0 %, Zufalls-p = 1,000,
  Holdout-Drawdown 61,52 %.

INTC hat mit 57,99 % die dritttiefste Kaufen-und-Halten-Marke der 8 Symbole
(IWM 39,11 %, KO 56,35 %). Auf den übrigen sieben Symbolen liegt die Marke
zwischen 39,11 % und 277,41 %; dort schlägt kein Kandidat die rohe
Marktrendite. Gegen die gedeckelte Referenz schlagen auf AMZN und KO zwei
weitere Kandidaten.

## Warum die Renditen nicht um Faktor 5 steigen

Der Deckel ist nicht die einzige Grenze. Mit 100 % Deckel bleibt die
Positionsgrösse durch zwei Regeln begrenzt:

- **1 % Risiko je Trade:** Bei 1 % Stop-Abstand ergibt das etwa 100 % des
  Kontos, bei 2 % etwa 50 %, bei 5 % etwa 20 %.
- **10 % Mindestbargeld:** Höchstens 90 % des Kontos gehen in eine Position.

Deshalb steigen die mittleren Holdout-Renditen je Strategie nur um Faktor 1,6
bis 4,3, nicht um 5. Für einen Vergleich mit voll investiertem Kaufen und
Halten müsste auch die Risikogrenze fallen. Die gedeckelte Referenz zeigt den
Vergleich mit Deckel und Marktzeit; sie ersetzt diesen Schritt nicht. Diese
zweite Regeländerung ist nicht Teil dieser Studie; sie steht in
[STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md](STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md).

## Einordnung

- Der 20-%-Deckel ist **nicht** der einzige Grund, warum der Satz scheitert.
  Ohne ihn steigen die Renditen, aber auch die Drawdowns. 30 von 32 Holdouts
  verletzen die 10-%-Grenze.
- Zwei Kandidaten schlagen die rohe Marktrendite, aber nur auf dem Symbol mit
  der tiefsten Marke. Gegen die gedeckelte Referenz sind es vier, darunter
  zwei auf AMZN und KO. Einer der beiden rohen Treffer hat 5 Trades; alle vier
  verletzen mehrere Gates.
- Die Studie ist keine Handelsfreigabe. `order_freigabe = false`, die
  Paper-Sperre und die Regeln in `config.toml` bleiben unverändert.
- Die Holdout-Zahlen stammen aus derselben Stichprobe wie der Hauptbericht. Sie
  sind keine unabhängige Bestätigung.

## Reproduzierbarkeit und Prüfungen

- Der 100-%-Lauf wurde am 14.12.2026 mit dem erweiterten Skript neu erzeugt.
  Die berichteten Zahlen stimmen mit dem früheren Lauf überein.
- Ein Probelauf und der Hauptlauf ergeben für `trend_regime`/AAPL dieselben
  Zahlen: 3,27 % Holdout-Rendite, 13,67 % Drawdown.
- Die 1×-Stufe des Kostentests stimmt bei allen 32 Kandidaten mit Kostentest
  mit den normalen Walk-Forward- und Holdout-Werten überein. Nur Kandidaten mit
  Parameter erhalten einen Kostentest.
- `config.toml` bleibt unverändert; der Lauf setzt den Deckel nur in der
  Tempdatei. Das Skript bricht ab, wenn `order_freigabe` nicht `false` ist.
- Der Bericht hält den Deckel, das Vergleichsniveau, die aktiven Grenzen und
  `order_freigabe = false` im Feld `studie` fest.
