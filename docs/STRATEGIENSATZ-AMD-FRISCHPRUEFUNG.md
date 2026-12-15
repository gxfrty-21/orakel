# AMD-Frischprüfung: Vorabfestlegung

**Stand:** 14.12.2026, eingefroren am 15.12.2026. **Status:** Eingefrorene
Vorabfestlegung, noch nicht umgesetzt. Inhaltliche Änderungen ersetzen diese
Fassung durch eine neue datierte Vorabfestlegung.

## Zweck

Diese Vorabfestlegung prüft `ema_cross`/AMD und `trend_regime`/AMD auf
H1-Bars, die nach dem bisherigen Holdout liegen. Sie legt Datenfenster, Gates,
Erfolgskriterien und Abbruchregeln vor der ersten Auswertung fest. Der Test ist
kein neuer Richterlauf und ändert keine Richter-Regel.

## Revision gegenüber der ersten Fassung

Die erste Fassung vom 14.12.2026 verlangte ein 95-%-Bootstrap-Intervall ganz
über null als hartes Erfolgskriterium. Diese Fassung nimmt das zurück. Das
Intervall wird nur berichtet. Die Richter-Gates und der zeitgleiche Vergleich
entscheiden. Grund: Die Machbarkeitsrechnung zeigt, dass das 24-Monats-Fenster
für dieses Kriterium zu klein ist (siehe «Statistische Machbarkeit»).

## Datenfenster

- Bisheriger Holdout: 09.08.2023 16:00 bis 11.12.2026 23:00 UTC. Diese Bars
  sind verbraucht.
- Frisches Fenster: alle H1-Bars nach 11.12.2026 23:00 UTC bis
  11.12.2028 23:00 UTC (24 Monate).
- Die ersten 200 frischen H1-Bars sind Aufwärmfenster. Sie erzeugen keine
  Trades. Die Auswertung beginnt ab Bar 201.
- Keine alten Holdout-Bars im Aufwärmfenster. Die Indikatoren werden nur aus
  frischen Bars berechnet.
- Datenstand beim Start als Hash/Manifest einfrieren. Kein Backfill, keine
  späteren Provider-Korrekturen.
- Gleiche MT5-Quelle, gleiches Symbol AMD, H1. 20 % Positionsdeckel, 1 %
  Risiko, Kosten wie im 20-%-Lauf: 0,005 USD je Stück (mindestens 1,00 USD)
  und 2 Basispunkte Slippage je Seite.
- `config.toml`, die Richter-Gates und die Kosten bleiben unverändert.

## Eingefrorene Kandidaten

- `ema_cross`/AMD: `fast=10`, `slow=100`. Primärer Kandidat.
- `trend_regime`/AMD: `fast=50`, `slow=200`. Sekundärer Kandidat.
- Keine neue Parametersuche, keine Anpassung an das frische Fenster.

## Gates

Die Richter-Gates und Schwellen bleiben unverändert. Der normale Richterlauf
teilt die Daten in 15 % Holdout und wählt Parameter in Trainingsfenstern.
Hier entfällt beides: Die Parameter sind fest, und die Gates gelten auf dem
ganzen frischen Auswertungsfenster.

- **Holdout:** mindestens 10 Trades; Netto positiv; Profit Factor ≥ 1,15;
  Drawdown ≤ 10 %; Gebühren durch Netto gedeckt; Sharpe ≥ 0,3; Strategie
  schlägt rohes Kaufen und Halten, wenn dessen Rendite positiv ist; bei rohem
  K&H ≤ 0 ist dieses Gate erfüllt.
- **Walk-Forward:** 5 gleiche Fenster mit festen Parametern; mindestens 60 %
  profitabel; Walk-Forward-Netto positiv; Profit Factor ≥ 1,15; Drawdown
  ≤ 10 %; mindestens 25 Trades; Gebühren gedeckt; Sharpe ≥ 0,3.
- **Robustheit:** mindestens 50 % der festen Nachbarparameter profitabel. Bei
  `trend_regime` entfällt der Test, weil das Raster nur ein Parameterpaar hat —
  wie im Richter.
- **Monte-Carlo:** 95-%-Drawdown ≤ 15 %. **Zufallstest:** p ≤ 0,10 mit 20
  Läufen.
- **Zeitgleicher Vergleich (Entscheidung):** Die Strategie muss mit ihrem
  Netto-Ergebnis das zeitgleiche Kaufen und Halten mit demselben 20-%-Deckel,
  denselben Marktphasen und ohne Kosten schlagen. Einstieg zum Open,
  Signal-Ausstieg zum Open, sonst zum Close; Stop innerhalb der Kerze über den
  Close angenähert.
## Bericht

- **Bootstrap:** 10'000 Resamples, Seed 20261215. Berichtet werden der
  mittlere Vorteil je Trade, das 95-%-Intervall und der Anteil ≤ 0. Das
  Intervall ist kein Erfolgskriterium.

## Erfolgskriterien

- Ein Kandidat besteht nur, wenn alle anwendbaren Richter-Gates und der
  zeitgleiche Vergleich bestehen.
- `ema_cross`/AMD ist primär. `trend_regime`/AMD ist sekundär; sein Erfolg
  bestätigt, ersetzt aber keinen Erfolg von `ema_cross`. Scheitert
  `ema_cross`, ist der Test gescheitert, auch wenn `trend_regime` besteht.
- Das Bootstrap-Intervall wird berichtet und ändert das Urteil nicht.
- Ein gerissenes Gate bedeutet «nicht bestanden». Fehlende Daten oder zu
  wenige Trades bedeuten «nicht auswertbar». Es gibt kein Teilbestanden.
- Ein Pass ist nur die Grundlage für einen separaten Paper-Test. Keine
  Live-Order; die Paper-Sperre bleibt.

## Statistische Machbarkeit

- Bisheriger Holdout: 75 Trades (`ema_cross`) und 96 Trades (`trend_regime`)
  in 40,1 Monaten; 22,5 bzw. 28,7 Trades pro Jahr.
- Erwartung für 24 Monate: rund 45 bzw. 58 Trades; nach dem
  200-Bar-Aufwärmfenster rund 43 bzw. 54. Die 25 Walk-Forward-Trades sind
  erreichbar; die 5 Fenster hätten aber nur rund 9 bzw. 11 Trades. Die
  60-%-Fensterquote ist dadurch unsicher.
- Bisheriger mittlerer Vorteil je Trade: +0,17 pp bzw. +0,04 pp. 95-%-Breite:
  0,52 pp bzw. 0,34 pp.
- Projektion für 24 Monate bei gleicher Streuung: Breite rund 0,67 pp bzw.
  0,44 pp; Intervall um den bisherigen Mittelwert etwa [−0,17; +0,51] bzw.
  [−0,18; +0,26]. Nach dem Aufwärmfenster rund 0,69 bzw. 0,45 pp.
- Die Chance, dass das Intervall ganz über null liegt, wäre grob 17 % bzw.
  5 %, wenn der wahre Effekt so gross ist wie bisher und die Streuung gleich
  bleibt. Für eine erwartete
  untere Grenze über null bräuchte `ema_cross` etwa 175 Trades (rund 7,8
  Jahre), `trend_regime` etwa 1 734 Trades (rund 60 Jahre). Für 80 % Power
  wären es rund 358 bzw. 3 543 Trades.
- Das 24-Monats-Fenster reicht für die Trade-Zahl der Richter-Gates, aber
  nicht für «Intervall ganz über null». Deshalb ist das Intervall nur eine
  berichtende Zusatzinformation.

## Abbruchregeln

- 12 Monate nach dem ersten frischen H1-Bar nur Daten- und Stichprobenprüfung.
  Weniger als 10 Trades bei `ema_cross` → Stopp «zu wenig Daten». Kein Blick
  auf die Performance, keine vorzeitige Freigabe.
- Datenfehler (Lücken über 5 %, Sprünge über 25 %, Duplikate, falsches Symbol
  oder Server, weniger als 200 Aufwärm-Bars) → Stopp, Test ungültig.
- Risikoverletzung (Position über 20 %, Risiko über 1 %, Drawdown über 20 %) →
  Stopp, «nicht bestanden», Ursache prüfen. Das ist ein Sicherheitsstopp, kein
  Erfolgskriterium.
- Änderung an Parametern, Gates, Kosten, Fenster oder Datenquelle → Test
  ungültig, neue Vorabfestlegung nötig.
- Keine Verlängerung des Fensters, kein Nachladen von Daten, kein Wechsel zum
  zweiten Kandidaten als Ersatz.
- Kein vorzeitiger Erfolg und keine Freigabe vor dem Ende des 24-Monats-Fensters.

## Nicht umgesetzt

Diese Vorabfestlegung ist versioniert und eingefroren. Es wurde kein
Prüfskript geschrieben, kein Backtest gestartet und keine Daten geändert. Die
Umsetzung folgt erst nach einer separaten Freigabe.

## Quellen

- [H1-Strategiensatz: Prüfung am Richter](STRATEGIENSATZ-H1-PRUEFUNG.md)
- Belastbarkeitsprüfung der Gewinner (Bericht vom 14.12.2026, noch nicht
  versioniert)
- Ergebnisse: `artifacts/strategiensatz/strategiensatz-pruefung.json` und
  `artifacts/gewinner-belastbarkeit/gewinner-belastbarkeit.json`.
