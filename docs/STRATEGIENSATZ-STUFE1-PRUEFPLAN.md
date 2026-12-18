# Strategiensatz auf Stufe 1: Prüfplan

**Stand:** 18.12.2026. **Status:** Stufe 1 begonnen; feste Holdout-Grenze im
Richter umgesetzt, H1-Datenstand eingefroren, A/B-Teilung vorbereitet und
Datenqualität auf Seite A geprüft. Der A-Lauf ist vorab über ein Run-Manifest
gebunden (Commit, Konfigurations-Hash, Universums-Hashes und
Strategieversionen). Es wurde keine Strategie gerechnet, kein Holdout geöffnet
und keine Konfiguration geändert. Plan, Universumsfilter und die vier
Studienberichte sind versioniert. Die Schwellen in Abschnitt 5 sind eine
praktische Mindestgrösse, kein Signifikanztest.

## 1. Zweck und Grenzen

Die Frage: Hat eine der 8 H1-Strategien auf dem Stufe-1-Universum einen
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
  Kerzen reichen bei einem Median der Haltedauer von rund 27 Kerzen (40
  Kandidaten des Hauptberichts) für weit mehr als die 10 geforderten
  Holdout-Trades.
- **Ausgeschlossen:** AAPL, AMD, AMZN, CSCO, INTC, IWM, JPM, KO. Ihr Fenster ab
  08.08.2023 ist verbraucht.
- **Einfrieren:** Datenstand und Symbol-Liste bekommen vor dem Öffnen einen
  SHA-256-Hash. Ändert sich der Hash, ist der Lauf ungültig.

Die feste Grenze ist als optionaler Schlüssel `holdout_grenze` in
`[validierung]` umgesetzt: `holdout_grenze = "2023-12-31"` setzt den letzten
Entwicklungstag (UTC); der Holdout beginnt am 01.01.2024 um 00:00 UTC. Ohne
den Schlüssel bleibt die bisherige Aufteilung nach `holdout_anteil` (letzte
15 %) unverändert. Die Gates bleiben unverändert; der Schlüssel wird in die
Gates-Momentaufnahme der Experimente aufgenommen.

Der eingefrorene H1-Stand vom 17.12.2026 (Filterlauf mit
`daten/stufe1/symbols.json`) hat 2.400 Symbole aufgenommen (A 1.206, B 1.194).
Die Hashes sind:

- `daten_hash`: 3188051c98672264ab77304916f5e66446b31aef285167d6770e75c933a8f7f8
- `symbolliste_sha256`: 659ba075f3f648662285f3a663324eabb597a00965307684578a415805c3b87d
- `regeln_hash`: 41b6469be2556c35dc82d901c425c23d6fcc97b469caf89cdf85c683fb40ee81
- `kandidaten_a_sha256`: b4425bc688ad61d939face07ba4151168a83803642ca9de884e0a35874389d4a

Der `regeln_hash` hasht nur die inhaltlichen Regeln, nicht Daten- oder
Listenpfade. Die Dateien `artifacts/stufe1-pruefung/universum.json` und
`kandidaten-A.json` enthalten die vollständige Aufteilung und die Symbole
beider Seiten.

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
  Gründen, Regeln, Datenhash, Hash der Handelsliste) und `kandidaten-A.json`
  (Seite A mit `kandidaten_sha256`). Die Paarliste mit `strategie` und
  `parameter` schreibt die nächste Stufe nach dem Walk-Forward als
  `paare-A.json`; `kandidaten-A.json` bleibt die Symbolliste des Filters.
  Aufruf:
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/stufe1_universum.py --handelbar handelsliste.json`.
  `--handelbar` ist Pflicht; ohne Liste bricht der Filter ab. Die Liste lässt
  sich aus `daten/stufe1/symbols.json` erzeugen: `symbole[]` führt je Eintrag
  `name`, `klasse` und `trade_mode` (11.040 Nasdaq-Symbole mit `trade_mode = 4`,
  Stand 17.12.2026). Das Skript liest dieses Format direkt.
- **In B gehen nur diese Paare.** Alles andere wird nicht geöffnet.

## 5. Mehrfachtests

Bei 8 Strategien und mehreren Tausend Symbolen entstehen sehr viele Tests. Ohne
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
- **Acht Strategien, acht Chancen.** Deshalb zählt je Strategie die Quote,
  nie ein einzelner Treffer.
- **BH-FDR q = 0,10** über alle Kandidaten nur als explorative Zusatzauswertung,
  nicht als Erfolgskriterium.
- Jede Holdout-Öffnung wird protokolliert. Weitere Läufe nach dem Öffnen gelten
  als explorativ.
- **Null Kandidaten in A:** Enthält die gültige Kandidatenliste `paare-A.json`
  null Paare, wird Seite B nicht geöffnet. Stufe 1 endet mit dem Bericht
  «keine Kandidaten». Gates, Raster, Zeitraum und Schwellen werden nicht
  geändert, und es werden keine Ersatzpaare ergänzt.

## 6. Ablauf

1. Datenstand einfrieren, Qualität prüfen, Teilung A/B ziehen (Hilfsskripte
   `scripts/stufe1_universum.py` und `scripts/stufe1_qualitaet.py`).
2. **Nur A, nur Entwicklung:** Walk-Forward bis 31.12.2023, Kandidatenliste
   schreiben und hashen.
3. **Nur B, versiegeltes Fenster:** einmal öffnen (nur wenn `paare-A.json`
   mindestens ein Paar enthält), Gates anwenden, jede Zahl protokollieren.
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
  er einen halben Datenstand. Die feste Datumsgrenze ist im Richter umgesetzt
  (`holdout_grenze`); alle Aufrufer übergeben ihre Zeitstempel. Offen bleiben
  der Stufe-1-Lauf auf Seite A und die einmalige Öffnung von B.
- Die Handelsliste kommt aus `daten/stufe1/symbols.json`. `--handelbar` ist
  Pflicht; ohne Liste, ohne Einträge oder mit einem Wert, der keine Zahl ist,
  bricht der Filter ab.
- Der Filter startet nur, wenn der H1-Teil fertig ist: `h1_fertig >=
  h1_gesamt` und Phase `m1` oder `fertig`. Ein Überhang blockiert nicht; im
  eingefrorenen Stand steht `h1_fertig = 13143` zu `h1_gesamt = 13134`.
  `results.jsonl` enthält 107 Fehlerzeilen für 70 Symbole ohne H1-Reihe; diese
  Symbole haben keine Datei und laufen nicht in den Filter. Der Zählerstand
  belegt den Abschluss des Abrufs, nicht die Abdeckung jedes Symbols. Den
  Fortschritt findet er über `--daten`. Ein abgebrochener, unvollständiger
  Abruf und eine fehlende Fortschrittsdatei sperren den Lauf.
- Die Datenqualitätsprüfung für Seite A steht in `scripts/stufe1_qualitaet.py`
  mit Test. Sie prüft die Bindung der eingefrorenen Berichte (Kandidatenhash,
  Datenhash, Regelnhash, Symbollistenhash) und vergleicht für jede
  Kandidatendatei Dateidigest (`datei_sha256`), Reihendigest
  (`reihen_sha256`) sowie Kerzenzahlen, Zeitraum, Preis- und Umsatzmedian mit
  dem Eintrag in `universum.json`. Die Rohdatei wird vor jeder Normalisierung
  geprüft, damit doppelte oder unsortierte Zeilen auffallen. Seite B wird
  nicht gelesen. Geprüft wurden am 17.12.2026 alle **1.206 Kandidaten** mit
  `orakel.kern.data.pruefe_daten` (H1; `max_luecke_pct = 5`,
  `max_sprung_pct = 25`, `min_kerzen = 300` H1) zum Prüfzeitpunkt 12.12.2026
  00:00 UTC: **0 Fehler**, 1.206 bestanden. Als Verletzung gilt ein Fehler im
  Sinne von `pruefe_daten` (`ok = false`); Warnungen sind nach den bestehenden
  Datenregeln nicht blockierend und bleiben im A-Lauf. Dokumentiert sind
  1.206 Lückenwarnungen (Overnight- und Wochenendpausen), 624 Sprungwarnungen
  über 25 %, 148 Reihen mit fehlenden Kalenderjahren und 12 am Datenstand
  veraltete Reihen. Die 12 veralteten und 148 Reihen mit fehlenden
  Kalenderjahren werden bewusst zugelassen, weil die bestehenden Regeln sie
  als Warnung führen; sie sind im Bericht einzeln aufgeführt. Der Bericht
  liegt unter `artifacts/stufe1-pruefung/qualitaet-A.json` (nicht
  versioniert). Offen bleibt der Stufe-1-Lauf auf Seite A; Seite B bleibt
  ungeöffnet.
- Der Plan gilt nur für H1 und diese 8 Strategien. Andere Zeitrahmen und neue
  Strategien brauchen einen eigenen Plan.
