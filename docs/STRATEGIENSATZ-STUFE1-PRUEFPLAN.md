# Strategiensatz auf Stufe 1: Prüfplan

**Stand:** 13.12.2026. **Status:** Plan. Es wurde nichts gerechnet und keine
Konfiguration geändert. Plan, Universumsfilter und die vier Studienberichte
sind versioniert. Die Schwellen in Abschnitt 5 sind eine praktische
Mindestgrösse, kein Signifikanztest.

## 1. Zweck und Grenzen

Die Frage: Hat eine der 7 H1-Strategien auf dem Stufe-1-Universum einen
Vorteil, der die Gates des Richters besteht? Der Holdout der 8 alten Werte ist
verbraucht. Er wurde mehrfach geöffnet: für den Level-Reentry-Bericht, den
[Hauptbericht](STRATEGIENSATZ-H1-PRUEFUNG.md), die
[Deckel-Studie](STRATEGIENSATZ-OHNE-DECKEL-STUDIE.md), die
[Festparameter-Gegenprobe](STRATEGIENSATZ-DECKEL-FESTPARAMETER.md) und die
[Risiko-Studie](STRATEGIENSATZ-OHNE-RISIKO-STUDIE.md). Diese Zahlen zählen
nicht mehr als Beleg.

Der Lauf bleibt Paper: `order_freigabe = false`, keine Orders, keine Änderung an
`config.toml`, keine Abschwächung eines Gates.

## 2. Gates, vor dem Lauf festgelegt

Die Werte stehen in `config.toml` (`[validierung]`) und im Richter
(`orakel/kern/judge.py`). Sie werden nicht geändert.

| Gate | Grenze |
|---|---|
| Walk-Forward-Fenster profitabel | ≥ 60 % |
| Walk-Forward-Netto | > 0 |
| Profit Factor, Walk-Forward und Holdout | ≥ 1,15 |
| Drawdown, Walk-Forward und Holdout | ≤ 10 % |
| Walk-Forward-Trades | ≥ 25 |
| Holdout-Trades | ≥ 10 |
| Sharpe | ≥ 0,3; entfällt, wenn nicht berechenbar |
| Robustheit | ≥ 50 % der Nachbarn; entfällt ohne Nachbar-Parameter |
| Zufallsvergleich | p ≤ 0,10 |
| Monte-Carlo-Drawdown p95 | ≤ 15 % |
| Gebühren | durch Netto gedeckt |
| Holdout gegen Kaufen und Halten | mehr Rendite; eine Marke ≤ 0 gilt als bestanden |

## 3. Zeitraum und Versiegelung

- **Daten:** H1-Kerzen aus Stufe 1, Datenstand 11.12.2026.
- **Entwicklung:** alles bis **31.12.2023**. Walk-Forward, Parameterwahl und
  Robustheit laufen nur dort.
- **Versiegelt:** **01.01.2024 bis 11.12.2026**, dasselbe Kalenderfenster für
  jedes Symbol.
- **Aufnahme, verbindlich:** mindestens **8.000 H1-Kerzen** vor dem 01.01.2024
  (bei 1.775 Kerzen je Jahr rund 4,5 Jahre) und mindestens **1.500** im
  versiegelten Fenster (rund ein Jahr). Symbole darunter laufen nur beschreibend
  mit. Begründung: 8.000 Kerzen bieten Raum für fünf Walk-Forward-Fenster mit je
  mindestens 50 Kerzen und für die 25 geforderten Walk-Forward-Trades. 1.500
  Kerzen reichen bei einem Median der Haltedauer von rund 27 Kerzen (34
  Kandidaten des Hauptberichts) für weit mehr als die 10 geforderten
  Holdout-Trades.
- **Ausgeschlossen:** AAPL, AMD, AMZN, CSCO, INTC, IWM, JPM, KO. Ihr Fenster ab
  08.08.2023 ist verbraucht.
- **Einfrieren:** Datenstand und Symbol-Liste bekommen vor dem Öffnen einen
  SHA-256-Hash. Ändert sich der Hash, ist der Lauf ungültig.

Heute teilt der Richter je Symbol die letzten 15 % ab
(`orakel/kern/judge.py`, `_aufteilung` mit `holdout_anteil`). Für diesen Plan
wird die Grenze einmalig auf das feste Datum gesetzt. Das ist ein eigener,
getesteter und freigabepflichtiger Schritt; der Plan ändert den Richter nicht.
Die Gates bleiben dabei unverändert.

## 4. Stichprobe, Teilung und Bestätigungsmenge

- **Grundgesamtheit:** alle Aktien der Klasse Nasdaq mit `trade_mode = 4` und
  gültiger H1-Reihe. Devisen und Metalle bleiben draussen: Dort gilt die
  Stückprovision nicht, und `real_volume` ist oft leer. Es gelten die
  bestehenden Datenregeln (`min_kerzen = 1200`, `max_luecke_pct = 5`,
  `max_sprung_pct = 25`).
- **Liquidität, verbindlich:** Median-Tagesumsatz der letzten **2.000
  H1-Kerzen** vor dem Stichtag (rund ein Jahr) mindestens **1 Mio. USD** und
  Median-Kurs (Schluss) derselben Kerzen mindestens **1 USD**. Der Umsatz ist
  `real_volume × close`, über den Tag summiert, Median über die Fenstertage.
  Das Fenster misst den Zustand kurz vor dem versiegelten Fenster; der Kurs vor
  20 Jahren zählt nicht.
  Begründung: Eine Position von 20.000 USD (20 % von 100.000) ist an einem
  1-Mio.-Tag 2 % des Tagesumsatzes. Bei 0,005 USD Provision je Stück kostet
  eine 1-USD-Aktie je Seite 0,5 %; bei 0,10 USD wären es 5 %. Die Grenze ist
  streng und schneidet die vielen kleinen Nasdaq-Namen ab. Das ist gewollt.
- **Technischer Hinweis:** `real_volume` steht in den Stufe-1-Dateien, der
  gemeinsame Lader `lade()` verwirft die Spalte aber. Der Filter liest sie
  selbst (`scripts/stufe1_universum.py`); `lade()` und die Kursreihen bleiben
  unverändert.
- **Teilung A/B:** 50/50 über den SHA-256 des Symbols, vor dem Lauf
  festgeschrieben. **A** liefert die Kandidaten, **B** bestätigt. Keine
  Umsortierung nach Ergebnissen.
- **Was aus A eingefroren wird:** jedes Paar aus Strategie und Symbol, das in A
  alle Entwicklungs-Gates besteht (Walk-Forward, Robustheit, Zufallsvergleich,
  Monte-Carlo) und einen Parameter hat. Eingefroren werden Strategie, Symbol,
  Parameter und ein Hash über das Raster.
- **Format:** `scripts/stufe1_universum.py` schreibt
  `artifacts/stufe1-pruefung/universum.json` (alle Symbole mit Kennzahlen und
  Gründen, Regeln, Datenhash) und `kandidaten-A.json` (Seite A mit
  `kandidaten_sha256`). Die Paarliste mit `strategie` und `parameter` schreibt
  die nächste Stufe nach dem Walk-Forward als `paare-A.json`; `kandidaten-A.json`
  bleibt die Symbolliste des Filters. Aufruf:
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/stufe1_universum.py --handelbar handelsliste.json`.
  `--handelbar` ist Pflicht; ohne Liste bricht der Filter ab. Die Liste lässt
  sich aus `daten/stufe1/symbols.json` erzeugen: `symbole[]` führt je Eintrag
  `name`, `klasse` und `trade_mode` (11.063 Nasdaq-Symbole mit `trade_mode = 4`).
  Das Skript liest dieses Format direkt.
- **In B gehen nur diese Paare.** Alles andere wird nicht geöffnet.

## 5. Mehrfachtests

Bei 7 Strategien und mehreren Tausend Symbolen entstehen sehr viele Tests. Ohne
Vorabregel wäre jeder Treffer verdächtig.

- **Bestätigung nur auf B**, nur für die eingefrorene Liste. Kein Nachrücken,
  kein Nachjustieren.
- **Erfolg je Strategie:** mindestens **10 Symbole** in B bestehen alle Gates,
  **und** die Bestehensquote liegt bei mindestens **5 %** der B-Kandidaten
  dieser Strategie mit Holdout-Zahlen, **und** ihre untere 95-%-Grenze
  (Wilson-Intervall) liegt bei mindestens **2,5 %**.
- **Warum 5 %:** In den bisherigen Läufen bestand kein Kandidat. Die Schwelle
  ist bewusst hoch angesetzt und steht vor dem Lauf fest. Sie wird nach dem
  ersten Blick auf B nicht gesenkt.
- **Kein p-Wert über die bestandenen Kandidaten.** Eine Fisher-Kombination
  wäre eine Auswahlverzerrung. Das Gate `p ≤ 0,10` gilt weiter je Kandidat.
- **Sieben Strategien, sieben Chancen.** Deshalb zählt je Strategie die Quote,
  nie ein einzelner Treffer.
- **BH-FDR q = 0,10** über alle Kandidaten nur als explorative Zusatzauswertung,
  nicht als Erfolgskriterium.
- Jede Holdout-Öffnung wird protokolliert. Weitere Läufe nach dem Öffnen gelten
  als explorativ.

## 6. Ablauf

1. Datenstand einfrieren, Qualität prüfen, Teilung A/B ziehen (neues
   Hilfsskript).
2. **Nur A, nur Entwicklung:** Walk-Forward bis 31.12.2023, Kandidatenliste
   schreiben und hashen.
3. **Nur B, versiegeltes Fenster:** einmal öffnen, Gates anwenden, jede Zahl
   protokollieren.
4. Auswertung nach Abschnitt 5. Der Bericht nennt alle abgelehnten Kandidaten.
5. Stopp. Keine Aktivierung, keine Konfigurationsänderung.

## 7. Abbruchregeln

- Datenqualität verletzt oder Hash geändert: Lauf ungültig, neu beginnen.
- Gate, Raster, Zeitraum oder Kandidatenliste nach dem ersten Blick auf B
  geändert: Lauf gilt als explorativ.
- Weniger als 100 Symbole in B: keine Aussage über den Strategiensatz.

## 8. Was offen bleibt

- Mindestkurs, Mindestumsatz und Kerzen-Mindestzahlen sind hiermit verbindlich
  (Abschnitte 3 und 4). Sie werden nach dem ersten Blick auf B nicht gesenkt.
- Universumsfilter und A/B-Teilung stehen in `scripts/stufe1_universum.py`
  mit Test. Der Filter läuft erst, wenn der H1-Abruf fertig ist; sonst mischt
  er einen halben Datenstand. Offen ist nur die feste Datumsgrenze in der
  Aufteilung des Richters. Der Richter selbst bleibt sonst unverändert.
- Die Handelsliste kommt aus `daten/stufe1/symbols.json`. `--handelbar` ist
  Pflicht; ohne Liste, ohne Einträge oder mit einem Wert, der keine Zahl ist,
  bricht der Filter ab.
- Der Filter startet nur, wenn der H1-Teil fertig ist: `h1_fertig ==
  h1_gesamt` und Phase `m1` oder `fertig`. Den Fortschritt findet er über
  `--daten`. Ein abgebrochener, unvollständiger Abruf und eine fehlende
  Fortschrittsdatei sperren den Lauf.
- Der Plan gilt nur für H1 und diese 7 Strategien. Andere Zeitrahmen und neue
  Strategien brauchen einen eigenen Plan.
