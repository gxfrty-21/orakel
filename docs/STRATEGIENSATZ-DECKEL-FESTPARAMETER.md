# Positionsdeckel bei festen Parametern: Studie

**Stand:** 13.12.2026, Referenzen ergänzt am 14.12.2026. Frage: Wie viel des
Unterschieds zwischen 20 % und 100 % Deckel kommt von der Positionsgrösse, wenn
die Parameter fest bleiben? Dafür werden die Parameter aus dem 20-%-Lauf
übernommen und dieselben Kerzen, Fenster
und Parameter mit 100 % Deckel neu gerechnet. **Ergebnis: Die mittlere
Holdout-Rendite steigt von 8,79 % auf 21,11 %. Die rohe Marktrendite schlägt
bei 100 % Deckel ein Kandidat; die reine Deckel-Referenz schlagen 2 bei 20 %
und 1 bei 100 %, die gedeckelte 11 und 4. 32 von 34 Kandidaten verletzen die
10-%-Drawdown-Grenze.** Das ist eine Studie und keine Handelsfreigabe.

## Warum diese Studie

Die Studie [ohne Deckel](STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md) hat die Parameter
unter 100 % Deckel neu gewählt. Damit war offen, welcher Teil des Unterschieds
von der Grösse und welcher von der Parameterwahl kommt. Hier wird nichts neu
gewählt: Der Parameter aus dem letzten Trainingsfenster gilt für den Holdout,
und je Walk-Forward-Fenster gilt der dort im 20-%-Lauf gewählte Parameter. Ein
Fenster ohne Parameter bleibt ohne Trade, bei beiden Deckeln gleich.

## Aufbau

- **Quelle der Parameter:** `artifacts/strategiensatz/strategiensatz-pruefung.json`
  (20-%-Lauf, am 14.12.2026 neu erzeugt). 34 der 56 Kandidaten haben dort einen
  Parameter. Die übrigen 22 haben keinen und damit keine Grösse, die man
  hochskalieren könnte; sie fehlen in dieser Studie.
- **Einzige Änderung:** `max_position_pct` steigt von 20 % auf 100 %, nur in
  einer temporären Konfiguration. `config.toml` bleibt unverändert.
- **Gleich bleiben:** 1 % Risiko je Trade, 10 % Mindestbargeld, 100 %
  Brutto-Deckel, alle Kosten, die Fenstergrenzen und der Holdout-Zeitraum.
- **Befehl:**
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/deckel_festparameter.py`
- **Ergebnisdateien:** `artifacts/deckel-festparameter/deckel-festparameter.json`
  und `.md` (nicht versioniert). Dort stehen alle 34 Kandidaten einzeln.
- **Rechnung:** dieselbe Backtest-Funktion und dieselbe Aggregation wie im
  Richter. Die Parameter kommen aus dem Bericht; es wird kein Gate neu
  entschieden.

## Ergebnis

| Kennzahl | 20 % Deckel | 100 % Deckel |
|---|---:|---:|
| Kandidaten mit Parameter | 34 | 34 |
| Holdout-Rendite im Mittel | 8,79 % | 21,11 % |
| Besser als Kaufen und Halten (roh) | 0 | 1 |
| Besser als K&H nur Deckel | 2 | 1 |
| Besser als K&H gedeckelt | 11 | 4 |
| Drawdown über 10 % im Holdout | 8 | 32 |
| Drawdown im Mittel | 7,55 % | 18,08 % |
| Grösster Drawdown | 39,49 % | 61,52 % |

- Die mittlere Rendite steigt um Faktor **2,40**, nicht um Faktor 5. Die
  Positionsgrösse ist auch bei 100 % Deckel durch das 1-%-Risiko und das
  10-%-Mindestbargeld begrenzt.
- **Alle 34 Kandidaten haben in beiden Läufen dieselben Trades**: gleicher
  Einstieg, gleicher Ausstieg, gleicher Grund. Es hat sich nur die Stückzahl
  geändert.
- **Acht Kandidaten werden schlechter**, zum Beispiel `momentum`/AMZN von
  −6,07 % auf −18,69 % und `level_reentry`/INTC von −9,49 % auf −21,57 %. Eine
  grössere Position verstärkt auch den Verlust.
- **Zwei Kandidaten bleiben gleich:** `h1_retest`/AMD (2,78 %) und
  `h1_retest`/CSCO (1,74 %). Bei ihnen greift schon bei 20 % Deckel das
  1-%-Risiko, nicht der Deckel.

### Referenzen für Kaufen und Halten

Das Skript zählt nicht nur Kandidaten über der rohen Marktrendite, sondern auch
über zwei weiteren Referenzen: «K&H nur Deckel» (Marktrendite × Deckel des
Laufs, ohne Zeitfaktor) und «K&H gedeckelt» (zusätzlich × Zeit im Markt). Bei
100 % Deckel sind roh und «nur Deckel» gleich. Der Unterschied zwischen «nur
Deckel» und «gedeckelt» ist der Zeitfaktor: Wer nur die reine Deckel-Referenz
schlägt, verdankt den Vorsprung der geringeren Marktzeit; das ist nur bei
negativer Marktrendite möglich. Bei 20 % Deckel schlagen **2 von 34** die
reine Deckel-Referenz und **11 von 34** die gedeckelte. Bei 100 % Deckel sind
es **1** und **4**. Die gedeckelte Zahl verteilt die Marktrendite gleichmässig
über das Fenster; sie ist eine Näherung, keine Nachrechnung der gehaltenen
Tage. Die Zahlen stehen im JSON unter `zusammenfassung.schlaegt_kh_nur_deckel`
und `zusammenfassung.schlaegt_kh_gedeckelt` sowie je Symbol in der Tabelle.

### Der eine Kandidat über Kaufen und Halten (roh)

| Kandidat | Parameter | Holdout 20 % | Holdout 100 % | Kaufen und Halten | Trades | PF | max DD 100 % |
|---|---|---:|---:|---:|---:|---:|---:|
| `h1_retest`/INTC | `lookback=40, retest_fenster=5, stop_puffer_pct=0.001` | 25,02 % | 90,15 % | 57,99 % | 5 | 11,40 | 61,52 % |

Der Kandidat hat in beiden Läufen denselben Parameter. Er gewinnt 32,16
Prozentpunkte, bleibt aber mit 5 Trades und 61,52 % Drawdown weit ausserhalb
der Gates. Das Urteil des Richters bleibt deshalb «abgelehnt».

## Vergleich mit der Neuwahl-Studie

Die Parameterwahl ändert nur wenig. Von den 32 Kandidaten mit Holdout-Zahlen im
100-%-Lauf haben 31 auch ein Ergebnis mit festen Parametern:

- **28 von 31 sind gleich.** Die Neuwahl traf dieselbe Entscheidung.
- **Drei weichen ab**, jeweils mit 100 % Deckel: `ema_cross`/AMD (66,36 % mit
  festem Parameter → 45,08 % mit Neuwahl), `ema_cross`/AMZN (−3,22 % → −3,56 %)
  und `donchian`/AMZN (−12,20 % → 7,17 %).
- Über diese 31 Kandidaten liegt der Mittelwert bei **20,56 %** mit festen
  Parametern und bei **20,49 %** mit Neuwahl. Der Unterschied ist 0,07
  Prozentpunkte.
- **Der Unterschied in der Spitze ist grösser:** `donchian`/INTC hat im
  20-%-Lauf keinen Parameter und fehlt deshalb hier. Im 100-%-Lauf erhielt es
  `lookback=20` und kam auf 58,25 % gegen 57,99 % Kaufen und Halten (+0,26 pp,
  109 Trades). Diesen Kandidaten stützt die Neuwahl, nicht die feste Wahl.

Damit gilt: «0 von 56» bleibt. Bei festen Parametern schlägt genau ein Kandidat
Kaufen und Halten (roh), nämlich `h1_retest`/INTC, einer der beiden rohen
Treffer der Neuwahl-Studie. Gegen die reine Deckel-Referenz sind es 2 bei 20 %
und 1 bei 100 %; gegen die gedeckelte 11 und 4.

## Grenzen

- Die Parameter wurden unter 20 % Deckel gewählt. Die Studie zeigt den
  Grösseneffekt bei dieser Wahl, nicht das beste Ergebnis bei 100 % Deckel.
- Die Studie spricht kein Richter-Urteil. Sie vergleicht Rendite, Drawdown,
  Profit-Faktor und den Abstand zu Kaufen und Halten. Die Gates prüft der
  Hauptbericht.
- Nur 8 US-Werte und ein Holdout je Kandidat. Das ist keine Marktaussage.
- `order_freigabe = false` und die Paper-Sperre bleiben unverändert.

## Reproduzierbarkeit

- **34 von 34** Kandidaten: Holdout-Trades und Holdout-Rendite stimmen mit dem
  20-%-Bericht überein.
- **34 von 34** Kandidaten: auch die aggregierte Walk-Forward-Rendite stimmt
  mit dem Bericht überein.
- Zwei Läufe mit denselben Daten ergeben dieselben Zahlen. Das Skript bricht ab,
  wenn `order_freigabe` nicht `false` ist oder der Richter nicht auf H1 läuft.
- Das Skript committet nichts, ändert `config.toml` nicht und schreibt keine
  Datenbank des Projekts.
