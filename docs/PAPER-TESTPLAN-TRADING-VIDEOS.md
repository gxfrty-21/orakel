# Paper-Testplan: Prop-Firm-Simulation, Holdout, Orderflow und Volatilität

**Stand:** 22. Dezember 2026

**Status:** Plan. Schritt 1 (read-only Dateninventur), Schritt 2 (Datenbasis,
Vorabregistrierung OF-1/OF-2, Kalibrierungsprotokolle V-1/V-2), Schritt 5
(nur Entwicklungsteil von V-1/V-2; Ergebnis `nicht_kalibriert` wegen ungültiger
Prognosen), Schritt 6 (nur reine Setup-Häufigkeit OF-1/OF-2 auf
O-post-Entwicklung bis 31.12.2023 der 559 Symbole; alle sechs Varianten
machbar), der Implementierungsschritt (OF-1/OF-2 als getrennte H1-Strategien
`of1_sweep` und `of2_lvn` implementiert und fokussiert getestet) sowie
Registrierung und Entwicklungs-Walk-Forward (3.354 OF-Registerzeilen mit Budget
1; 3.354 Richter-Prüfungen je Symbol × Variante auf O-post-Entwicklung bis
31.12.2023: 165 bestanden, 3.189 abgelehnt, 2.286 ohne Parameter; 0
Holdout-Öffnungen) wurden am 22.12.2026 durchgeführt. Schritt 1/2 lasen `orakel.db` read-only (`mode=ro`) und Metadaten
der gebundenen A-UTC-Datenbasis; Schritt 5 las ausschliesslich O-post-Entwicklung
bis 31.12.2021, Schritt 6 und der Entwicklungs-Walk-Forward ausschliesslich
O-post-Entwicklung bis 31.12.2023 der 559 Symbole; O-pre wurde nur als Rohtext
übersprungen, das A-Fenster 2024–2026 nicht geparst. Der Walk-Forward bewertete
nur Entwicklungszeilen und öffnete kein Fenster. Kein Holdout geöffnet, keine
Holdout-Zeile geparst, das versiegelte V-Kalibrierungsfenster 2022–2023 nicht
geparst, keine V-Ergebnisse verwendet und `config.toml` nicht geändert.
**Paper only:** `order_freigabe = false` bleibt unverändert. Es gibt keinen
Broker-Aufruf und keinen Live-Order-Pfad.

**Grundlage:** [Video-Auswertung Trading](video-auswertung-trading.md). Die dort
zitierten Zahlen sind Angaben der Creator (16 Videos: 3 zu Prop-Firm-Mathematik,
6 zu Orderflow/HVN, 5 zu Optionen/GEX/Volatilität, 2 zu Methodik). Sie sind
nicht unabhängig nachgerechnet. Dieser Plan nutzt sie als Fragestellungen und
Szenario-Anker, nicht als geprüfte Regeln oder zugesagte Ergebnisse.

**Orakel-Regeln, die dieser Plan nicht ändert:** Richter-Gates aus
`config.toml` (`[validierung]`), Stufe-1-Teilung A/B, versiegelter Holdout,
Schattenbuch, Paper-Nachweis, Experimentregister, Kostenmodell und
Risikogrenzen. Neue Strategien und andere Zeitrahmen brauchen nach dem
[Stufe-1-Prüfplan](STRATEGIENSATZ-STUFE1-PRUEFPLAN.md) einen eigenen Prüfplan.

## 1. Ausgangslage in Orakel

| Baustein | Stand | Folge für diesen Plan |
| --- | --- | --- |
| Richter | Walk-Forward- und Holdout-Gates unverändert: u. a. 5 Fenster, 25 WF-Trades, 10 Holdout-Trades, PF ≥ 1,15, Drawdown ≤ 10 %, Sharpe ≥ 0,3, Robustheit ≥ 50 %, p ≤ 0,10, Monte-Carlo-DD p95 ≤ 15 %, Gebühren gedeckt, Holdout schlägt Kaufen und Halten | Jede neue Strategie durchläuft dieselben Gates. Keine Schwelle wird für dünne Stichproben gesenkt. |
| Holdout | Jede Öffnung wird vor der Rechnung in `holdout_zugriffe` geschrieben; Fehler sind fail-closed. Der alte Holdout der 8 H1-Symbole AAPL, AMD, AMZN, CSCO, INTC, IWM, JPM, KO ist verbraucht. Stufe 1 hat die feste Grenze 31.12.2023; der Stufe-1-A-Lauf auf h1-utc ist am 20.12.2026 abgeschlossen (758 Kandidaten in 466 Symbolen; `holdout_geoeffnet=false`, `seite_b_geoeffnet=false`). Seite B (01.01.2024–11.12.2026) ist ungeöffnet und bleibt bis zur Klärung der Datenqualität und ausdrücklichen Freigabe versiegelt. | Alte 8 Symbole und Seite B liefern keine frische Evidenz für neue Familien. Neue Familien brauchen vor dem ersten Lauf eine eigene, gebundene Datenbasis und einen eigenen versiegelten Holdout. |
| Schattenbuch | Friert jeden bewerteten Kandidaten mit Parameter, Strategieversion und Datenfingerabdruck ein; wertet nur Kerzen nach `daten_bis` aus; 25 Schatten-Trades oder 6 Monate; keine Order, keine Auswahlwirkung. Auch H1-Kandidaten können vorwärts ausgewertet werden. | Vorwärtstest für Orderflow- und Volatilitätsstrategien auf H1 ist hier möglich, ohne Paper- oder Holdout-Regeln zu ändern. |
| Paper-Takt | Liest ausschliesslich M15. `h1_retest`, `level_reentry` und `hvn_absorption` sind nur bei `richter_zeitrahmen = "H1"` aktiv und werden im Paper-Takt nicht registriert. Die H1-Paper-Integration ist laut [H1-Retest-Spezifikation](H1-RETEST-SPEZIFIKATION.md) offen. | H1-Orderflow- und Volatilitätskandidaten erzeugen derzeit keine gebuchten Paper-Trades und damit keinen Paper-Nachweis. Ein H1-Paper-Pfad wäre ein eigener, ausdrücklich zu beschliessender Schritt. |
| Paper-Nachweis | Vorab registrierter SPRT, Alpha 0,05 einseitig, Beta 0,20, Mindestdauer 6 Monate **und** mindestens 25 Paper-Trades; `stop` erst nach beiden Untergrenzen; wertet nur gebuchte Paper-Trades. | Keine Abkürzung über Schatten- oder Prop-Zahlen. H1-Kandidaten bleiben bis zu einer separaten H1-Paper-Entscheidung im Schattenbuch. |
| Experimentregister | Kandidat `(symbol, strategie, parameter_hash)`; friert Gates samt Hash und Holdout-Budget ein. Vorab-Prüfung sperrt Evidenz, die vor der Registrierung entstand. Das Budget ist eine Registergrenze und sperrt die Holdout-Öffnung nicht technisch. | Vor jedem Lauf registrieren und `experiment` prüfen. Budget 1 wird operativ eingehalten; jede weitere Öffnung ist explorativ und kein Beleg. |
| Orderflow | Vorhanden sind OHLCV und Tick-Volumen; ein Spread-Feld liefert nur der Studienladepfad, im DB-/Paper-Pfad ist er nicht garantiert. Die bestehende Näherung `hvn_absorption` (6 Parameterkombinationen) bestand 0 von 8 Symbolen; nur 6 Symbole hatten Holdout-Zahlen mit 1–4 Trades. Echtes Delta, Bid/Ask-Aggressor-Volumen, Orderbuch oder Fussprint fehlen. | Keine Aussage „Delta“ oder „Absorption“ aus Tick-Volumen ableiten. Bestehende Studie ist abgeschlossen; alte Symbole werden nicht erneut geöffnet. Neue Orderflow-Hypothesen nur als getrennte Familien. Der optionale Spread-Filter bleibt ohne Spread-Feld inaktiv. |
| Volatilität | ATR(14) und OHLCV sind vorhanden; auswertbare ES/NQ-Futures-H1-Historie und Options-/GEX-Daten sind im Projekt nicht belegt. | Range- und Touch-/Close-Tests zuerst als Kalibrierungsstudie auf einer vorab festgelegten, ausreichend langen H1-Reihe. GEX/IV Walls bleiben parkiert, bis Datenquelle, Lizenz und Zeitstempel dokumentiert sind. |
| Kosten | `[kosten]` nutzt ein Stück-Modell (0,005 USD je Stück, mindestens 1 USD, 2 bps Slippage); Futures-/Prop-Gebühren sind nicht abgebildet. | Aktien-H1-Tests nutzen die bestehenden Kostenstufen 1×/2×/4×/8×. Für NQ/ES oder Prop-Konten wird vorab ein getrenntes, belegtes Kostenmodell festgelegt. |

## 2. Evidenzleiter für alle neuen Tests

Jede neue Handelsstrategie läuft durch dieselbe Kette. Die Reihenfolge ist
verbindlich; eine Stufe wird nicht übersprungen. Reine Kalibrierungsstudien
(V-1 und V-2) sind keine Handelsstrategien und haben ihr eigenes Protokoll in
Abschnitt 6.4.

| Stufe | Inhalt | Bedingung für die nächste Stufe |
| --- | --- | --- |
| 0. Vorabregistrierung | Familie, Datenbasis, Symboluniversum, Regeln, Parameter (so klein wie möglich), Kosten, Zeitfenster, Abbruchkriterien und Bestätigungsschwellen festschreiben; Datenfingerabdruck binden; Experiment mit `--holdout-budget 1` registrieren. | Registrierung vor jeder Evidenz; Status `gueltig`; Gates unverändert. |
| 1. Entwicklung | Nur Entwicklungsteil: Walk-Forward, Parameterwahl, Robustheit, Zufallsvergleich, Monte-Carlo. Keine Holdout-Öffnung. | Alle Entwicklungs-Gates des Richters bestanden; mindestens 25 WF-Trades; ausreichend Holdout-Trades zu erwarten. |
| 2. Versiegelter Holdout | Genau eine Öffnung je Kandidat, Protokollzeile vor der Rechnung, kein Ersatzkandidat bei Scheitern. | Alle Holdout-Gates bestanden. Zusätzliche Planbedingung, kein Richter-Gate: Gebühren auch bei 2×/4×/8× gedeckt; der Richter prüft Gebühren in der Basisstufe. |
| 3. Schattenbuch | Automatisch eingefrorener Kandidat; Vorwärtsauswertung nur nach Urteilszeitpunkt; 25 Trades oder 6 Monate. | Zusätzlich zur Schatten-Regel für eine Prop-Betrachtung: Schattenfenster fertig (25 Trades oder 6 Monate), davon mindestens 25 Schatten-Trades, PF ≥ 1,15 und positive Nettorendite; Benchmark und Drawdown berichtet. |
| 4. Paper | Nur für tatsächlich im Paper-Takt registrierte und gebuchte Strategien; vorab registrierter Paper-Nachweis. | Aktuell nur M15-Strategien. H1 braucht zuerst eine separate H1-Paper-Integration. |
| Querschnitt: Prop-Simulation | Berichts- und Entscheidungshilfe auf einer eingefrorenen Trade-Verteilung; keine eigene Evidenzstufe, kein Gate. | Erst nach bestandenem Holdout und fertigem Schattenfenster berichten. |

Die Stufen 0 bis 2 und 4 nutzen das Experimentregister und den Richter. Für
V-1 und V-2 gilt das eigene Kalibrierungsprotokoll in Abschnitt 6.4; sie nutzen
weder `experiment --registrieren` noch `pruefe_holdout`, solange keine
Handelsstrategie daraus wird.

**Keine Abkürzungen:** Eine hohe Prop-Bestehensquote, ein einzelner schöner
Trade oder ein Schatten-Zwischenstand sind kein Edge-Nachweis. Bestehensquote
und Profitabilität werden immer getrennt ausgewiesen. Die Prop-Simulation kann
einen Kandidaten nicht „durchwinken“, sondern nur zeigen, wie sich eine bereits
validierte Verteilung unter Kontoregeln verhält.

## 3. Prop-Firm-Simulation

### 3.1 Zweck und Grenze

Die drei Prop-Videos (`YNWu7t8Ua` deltatrendtrading, `YN7uL211R` thetradersimple,
`YN7uFwByA` mulhamtrading_1) beschreiben drei Kernideen:

- Challenge, Aktivierung, finanzierte Phase und Auszahlung als **einen** Zyklus
  rechnen; alle Fehlversuche, Gebühren und Regeln zählen mit.
- Risiko aus dem **maximalen Drawdown** statt aus dem Nominalkonto ableiten.
  Beispiel im Video: 5 % von 2.500–3.000 USD Drawdown ergeben 125–150 USD Risiko
  und rechnerisch rund 20 Verluste in Folge, während 1 % des 50.000-USD-Kontos
  nur etwa 4 Verluste aushält.
- Die **Reihenfolge** der Trades entscheidet über Bestehen oder Scheitern.
  Deshalb Monte-Carlo statt einer einzelnen Trade-Reihenfolge; dynamische Regeln
  (Daily Loss, Consistency, Trailing Drawdown) verändern die erlaubten Pfade.

Die Videos nennen nur Ausschnitte und Beispielwerte, keine vollständigen
Regelwerke. Die Simulation ist deshalb **paper-only**:

- kein Prop-Konto-Kauf, keine Gebührenzahlung, keine Broker- oder API-Anbindung;
- keine Änderung an Richter, Paper-Takt, Risikogrenzen oder `config.toml`;
- kein Eingriff in `trades`, `entscheide`, `auswahl` oder `order_freigabe`;
- sie ist kein Gate und ersetzt weder Holdout noch Schattenbuch oder
  Paper-Nachweis.

### 3.2 Regelwerk je Szenario

Jedes Szenario wird vor dem ersten Lauf vollständig beschrieben. Fehlt eine
Regel oder ist sie mehrdeutig, gilt das Szenario als **unvollständig**; es wird
kein Netto-EW ausgewiesen.

| Regel | Vorab festzulegen |
| --- | --- |
| Konto | Nominal (z. B. 50.000 USD), Währung, Startkapital |
| Maximaler Drawdown | Betrag und Typ: statisch, End-of-Day-Trailing oder Intraday-Trailing; ob der Startpuffer nach Gewinnen „festfriert“ (Lock) |
| Gewinnziel | Betrag und Bezug (Nominal oder Startkapital), Mindesthandelstage falls vorhanden |
| Tagesverlust | Betrag oder Prozent, massgebliche Zeitzone und Handelstag-Grenze |
| Weitere Regeln | Consistency-/Verteilungsgrenze, News-/Weekend-Regeln, maximale Konten, Reset-Regeln |
| Gebühren | Challenge-Gebühr, Aktivierung, Reset, monatliche Gebühr; je Versuch |
| Finanzierte Phase | Payout-Puffer, Split, maximale Auszahlung, Auszahlungszyklus, Regeln nach Auszahlung |
| Ausstieg | Wann gilt ein Konto als gescheitert, wann endet der Simulationshorizont |

**Quellen-Anker aus den Videos (nur Beispiele, nicht geprüft):**

- deltatrendtrading (`YNWu7t8Ua`): im Beispiel rund 300 USD bis zu einem aktiven
  Konto, rund 9.000 USD Auszahlung, rund 8.600 USD netto; 4R bei 20 % Trefferquote
  führte im Creator-Modell zu 37 % Bestehen und 63 % Scheitern. Das Video ist
  zugleich Werbung für ein eigenes Produkt.
- thetradersimple (`YN7uL211R`): 50.000-USD-Beispiel mit 2.500–3.000 USD
  Drawdown; 5 % des Drawdowns als Risikoeinheit. Das ist eine Faustregel, kein
  Profitabilitätsbeweis.
- mulhamtrading_1 (`YN7uFwByA`): 50.000 USD, 2.000 USD Drawdown, Ziel +3.000 USD;
  Beispielrechnung mit 100 gekauften Challenges à 150 USD, 6 Auszahlungen à
  2.000 USD und unterm Strich −3.000 USD; 0,5 % bis 4 % Risiko und static/EOD/
  Intraday-Trailing werden verglichen. Auch dieses Video bewirbt eine Community.

**Vorgeschlagene Testmatrix (vor dem ersten Lauf zu bestätigen):**

1. Statischer Drawdown als Referenzszenario.
2. End-of-Day-Trailing mit und ohne Lock.
3. Intraday-Trailing nur, wenn die Intrabar-Reihenfolge aus Daten oder einer
   vorab festgelegten konservativen Annahme bestimmt werden kann; sonst
   „nicht auswertbar“.
4. Tagesverlust und Consistency getrennt zuschalten, nicht als versteckte
   Standardwerte.
5. Risiko je Trade als Anteil des maximalen Drawdowns: **2,5 %, 5 %, 10 %**
   (5 % als Video-Anker, die beiden anderen als Sensitivität).
6. Gebührenstress **1×, 2×, 4×** der belegten Gebühren; alle Zellen werden
   berichtet.
7. Payout-Regeln nur aus einem dokumentierten, datierten Regelwerk oder als
   klar markierte Annahme.

### 3.3 Trade-Verteilung und Monte-Carlo

- Eingang sind **echte, reproduzierbare Trade-Ergebnisse** aus einem
  bestandenen Holdout beziehungsweise dem Schattenbuch, nicht aus dem alten
  verbrauchten Holdout.
- Die Prop-Simulation braucht **R-Vielfache** je Trade. Der Backtest speichert
  in `orakel/kern/backtest.py` derzeit `stueck`, `netto`, `rendite_pct`, `bars`
  und `grund`, aber keinen Stop und kein R. Das R wird deshalb in einem
  getrennten Replay aus Einstieg, Stop und tatsächlichem Ausstieg inklusive
  Kosten und Lücken bestimmt. Eine Näherung aus `rendite_pct` oder `netto`
  allein ist unzulässig. Ein Trade kann durch eine Lücke schlechter als −1R
  enden; das zählt voll.
- **Protokollgrenze für das R-Replay:** Bevorzugt kommen die Trades aus dem
  Schatten-Forward-Lauf mit eingefrorener Strategieversion. Werden Holdout-Trades
  verwendet, ist das R-Replay eine feste, parameter- und auswahlfreie Nachlesung
  derselben bereits geöffneten Holdout-Daten, gleichartig zum Kostentest nach H4
  im [Evidenz-Schema](EVIDENZ-SCHEMA.md). Sie wird vorab im Prüfplan und in der
  Experiment-Registrierung (Titel/Hypothese) festgehalten, ändert weder
  Parameter noch Auswahl und ist keine neue Holdout-Öffnung im Sinn von H1.
- Monte-Carlo: vorab fixierte Laufzahl (Vorschlag **10.000 Pfade**, getrennt von
  `monte_carlo_laeufe = 300` des Richters, der unverändert bleibt), fester Seed.
  Zwei Verfahren: unabhängiges Bootstrap und Block-Bootstrap mit vorab fester
  Blocklänge, um Trade-Cluster zu erhalten. Weichen die Ergebnisse deutlich ab,
  gilt die Aussage als vorläufig.
- **Zwei Bezugsgrössen je Szenario:** (a) **Einzel-Challenge-Pfad** mit genau
  einem Challenge-Kauf pro Pfad; er misst Bestehens-, Finanzierungs- und
  Auszahlungsquote sauber. (b) **Programm-Pfad** mit vorab fester Obergrenze an
  Challenge-Käufen oder festem Zeithorizont; nach Bestehen wird die finanzierte
  Phase bis zum definierten Ende (z. B. erste Auszahlung oder Regelbruch)
  simuliert, und es steht vorab fest, ob danach ein weiterer Kauf erlaubt ist.
  Beide Pfade werden getrennt berichtet; Netto-EW pro gekaufter Challenge wird
  für beide ausgewiesen. Jeder Pfad zählt jede Gebühr und beendet das Konto bei
  Regelbruch; einzelne Pfade werden nicht nachträglich verworfen.

**Pflichtkennzahlen je Szenario:**

| Kennzahl | Bedeutung |
| --- | --- |
| Bestehensquote | Anteil der gekauften Challenges, die das Ziel erreichen |
| Finanzierungsquote | Anteil, die die finanzierte Phase erreichen |
| Auszahlungsquote | Anteil der gekauften Challenges mit mindestens einer Auszahlung |
| Netto-EW pro gekaufter Challenge | Alle Auszahlungen minus alle Challenge-, Aktivierungs- und Reset-Gebühren, geteilt durch gekaufte Challenges |
| Ruin-/Fehlschlagswahrscheinlichkeit | Anteil gescheiterter Versuche, getrennt nach Auslöser (Ziel nicht erreicht, DD, Daily Loss, Consistency, Horizont) |
| Drawdown-Verteilung | Median und p95 des maximalen Drawdowns je Pfad |
| Dauer | Median der Handelstage bis Bestehen oder Scheitern |

**Belastbarkeitsregel (Planvorschlag, kein Gate):** Ein Szenario heisst nur
dann „belastbar“, wenn Netto-EW pro gekaufter Challenge in der Basis, bei 2×
Gebühren und in der unteren 5-%-Grenze des Block-Bootstraps positiv ist. Eine
hohe Bestehensquote bei negativem Netto-EW wird ausdrücklich als „nicht
profitabel“ bezeichnet.

**Abbruch bei der Simulation:** unvollständiges oder undatiertes Regelwerk,
fehlende R-Berechnung, unklare Intrabar-Reihenfolge, unklare Tageszeitzone oder
Vermischung mit dem Paper-Konto. Dann wird das Szenario nicht gerechnet.

## 4. Holdout-Regeln

### 4.1 Datenbasis und Versiegelung

- **Verbraucht:** Der Holdout der 8 alten H1-Symbole ist mehrfach geöffnet und
  zählt nicht mehr als Beleg. Er wird für neue Familien nicht erneut verwendet.
- **Stufe 1:** Entwicklung bis 31.12.2023, versiegeltes Fenster 01.01.2024 bis
  11.12.2026 auf Seite B. Der Stufe-1-A-Lauf auf der gebundenen UTC-Datenversion
  ist abgeschlossen und hat `paare-A-utc.json` mit 758 Paaren erzeugt;
  `holdout_geoeffnet=false`, `seite_b_geoeffnet=false` (siehe
  [STUFE1-A-UTC-LOADER.md](STUFE1-A-UTC-LOADER.md)). Seite B bleibt bis zur
  Klärung der offenen Datenqualitätsfragen und ausdrücklichen Freigabe
  versiegelt. Neue Familien öffnen Seite B nicht.
- **Neue Familien:** Vor dem ersten Lauf steht ein eigener Prüfplan mit eigener
  Datenbasis, eigenem Symboluniversum, eigenen Schwellen und eigenem Hash.
  Vorschlag, vor dem ersten Lauf ausdrücklich zu beschliessen: Die Stufe-1-
  Seite A wird für Entwicklung nur bis 31.12.2023 genutzt; ihr Fenster
  01.01.2024–11.12.2026 wird nach dem dokumentierten Stufe-1-Ablauf für die
  acht Stufe-1-Strategien nicht verwendet. Eine Nutzung dieses Fensters als
  getrennter versiegelter Holdout für neue Familien braucht ein separates
  Manifest und einen eigenen Hash und darf den Stufe-1-A-Lauf nicht verändern;
  Seite B bleibt unberührt. Wird diese Trennung nicht gewählt, braucht es ein
  anderes, vorab gebundenes, unberührtes Universum oder Zeitfenster. Ein Wechsel
  nach dem ersten Blick auf Ergebnisse ist unzulässig.
  **Entscheidung vom 22.12.2026:** O-pre bleibt gesperrt; neue Familien nutzen
  die O-post-Entwicklung bis 31.12.2023. Das A-Fenster 2024–2026 ist als
  separates, versiegeltes Manifest mit eigenem Hash gebunden; Symboluniversum
  und V-Fenster stehen in [DATENBASIS-NEUE-FAMILIEN.md](DATENBASIS-NEUE-FAMILIEN.md).
- Für jede neue Familie wird vor dem Lauf festgelegt: Datenfingerabdruck,
  Symbol- und Zeitliste, Entwicklungs- und Haltefenster, Kostenstufen,
  Mehrfachtest-Regel und Bestätigungsschwelle. Für breite Symboltests wird
  vorgeschlagen, die Stufe-1-Logik analog zu übernehmen: mindestens 10 Symbole
  bestehen alle Gates, Bestehensquote mindestens 5 % der Kandidaten mit
  Holdout-Zahlen und Wilson-Untergrenze mindestens 2,5 %. Ein einzelner Treffer
  ist kein Familienbeleg.

### 4.2 Ablauf einer Holdout-Öffnung

Für Handelsstrategien gilt folgender Ablauf; Kalibrierungsstudien V-1/V-2 nutzen
Abschnitt 6.4.

1. **Vorab registrieren** (vor jeder Evidenz):
   ```bash
   python -m orakel experiment --registrieren --symbol SYMBOL \
     --strategie NAME --parameter '{"..."}' --holdout-budget 1 \
     --zeitrahmen H1 --titel "..." --hypothese "..."
   ```
   Danach `python -m orakel experiment --db DB-PFAD` prüfen: Status `gueltig`,
   Gates unverändert, Budget 1.
2. **Vor dem Öffnen prüfen:** `python -m orakel holdout --bericht --db DB-PFAD`
   und `python -m orakel familie --db DB-PFAD`. Öffnungen desselben Kandidaten
   und Öffnungen der Familie sind sichtbar. Das Register-Budget sperrt technisch
   nichts; es gilt als operative Regel: **eine** Öffnung je Kandidat, kein
   Nachrücken, kein Zweitbester-Fallback.
3. **Öffnen:** `pruefe_holdout` schreibt die Protokollzeile vor der Rechnung.
   Scheitert das Schreiben, gilt der Holdout als nicht belegt (fail-closed).
   Ergebnis ist `bestanden`, `abgelehnt` oder `fehler`; ein Prozessabbruch
   hinterlässt eine vorläufige Zeile.
4. **Kostenstress:** Die erneute Lesung mit 2×/4×/8× Kosten ist laut
   [Evidenz-Schema](EVIDENZ-SCHEMA.md) keine neue Öffnung, weil Parameter und
   Regeln feststehen. Sie wird vorab vorgesehen und vollständig berichtet.
5. **Nach der Öffnung:** Jede Änderung an Parametern, Raster, Fenster oder
   Schwellen macht den Lauf explorativ. Er zählt dann nicht als Bestätigung und
   wird im Familienregister als solcher geführt. Der p ≤ 0,10 gilt weiter je
   Kandidat; über bestandene Kandidaten wird kein gemeinsamer p-Wert gerechnet.
   Holm/BH bleiben explorative Zusatzauswertung. Das Beispiel mit 142
   Konfluenz-Kombinationen und 0 Treffern in `DehPC_zgcrI` ist die Messlatte
   gegen Mehrfachtests.

### 4.3 Schattenbuch und Paper-Nachweis

- **Schattenbuch:** Jeder bewertete Kandidat wird automatisch mit Parameter,
  Strategieversion und Fingerabdruck eingefroren. Ausgewertet werden nur Kerzen
  strikt nach `daten_bis`; rückwirkende Befüllung ist unzulässig. Das Fenster
  endet nach 25 Schatten-Trades oder 6 Monaten, je nachdem was zuerst eintritt;
  ein fertiger Kandidat wird nicht neu gerechnet. Regeln, Benchmark und
  Kennzahlen stehen vor dem ersten Schatten-Trade fest. Es entstehen keine
  Orders.
- **Paper-Nachweis:** Vor dem ersten Paper-Trade registrieren; H0/H1,
  Mindesteffekt aus dem Backtest, Sigma und Grenzen werden eingefroren.
  Alpha 0,05, Beta 0,20, mindestens 25 Trades **und** 6 Monate. Ein `stop` ist
  erst nach beiden Untergrenzen zulässig. Der Nachweis ändert keine Order, keinen
  Stop, keine Menge und keine Risikogrenze.
- **H1-Lücke:** Solange H1-Strategien nicht im Paper-Takt ausgeführt werden,
  endet die Evidenz für neue Orderflow- und Volatilitätsstrategien im
  Schattenbuch. Ein Paper-Nachweis wird für sie nicht behauptet.

## 5. Orderflow-Tests

### 5.1 Was die Trading-Ergebnisse sagen

- `DehPC_zgcrI` (ayaantrades): 720.000 Signale auf NQ über 339 Tage, Entwicklung
  in den ersten drei Monaten, 279 ungesehene Testtage, alle mit festem ±10-Punkte-
  Exit und 0,75 Punkten Kosten pro Trade. 25 Einzelsignale: 24 verloren nach
  Kosten; von 142 Konfluenz-Kombinationen hielt keine. Delta und Preis
  korrelieren in derselben Minute mit 0,63, für die nächste Minute nur mit 0,01.
  Orderflow war dort Kontext, kein Prognosesignal.
- `dr1bex` (mehrere Reels): Beispiele zu LVN-Kanten, gescheitertem HVN-Short,
  Delta ohne Preiswirkung und Absorption. Das sind Einzelfälle und
  Indikator-/Kurs-Werbung, keine Statistik. Die wiederkehrende Lehre ist als
  Hypothese brauchbar: **Absorption ist erst bestätigt, wenn die Gegenseite den
  Preis nicht weiter treibt.** Grosse Käufe über dem Level invalidieren die
  Short-These; für Orakel ist die Long-Seite zu spiegeln und getrennt zu testen.
- `traders.flow` (`DhISA3ZAOBO`): gescheiterte Levels als Breaker, inverse FVG
  und Liquidity Sweep. Reine Begrifftaxonomie ohne Regeln oder Zahlen; nur als
  objektiv zu definierende Hypothese verwendbar.

**Bereits geprüft und abgeschlossen:** `hvn_absorption` in
[HVN-Absorptionsstudie](STRATEGIENSATZ-HVN-ABSORPTION.md): 6
Parameterkombinationen, 8 Symbole, **0 von 8 bestanden**; nur 6 Kandidaten hatten
Holdout-Zahlen mit 1–4 Trades, Monte-Carlo daher n/a. Gründe waren zu wenige
Trades, negativer Walk-Forward, Robustheit und fehlender Vorsprung gegen Kaufen
und Halten. Der Holdout dieser 8 Symbole ist verbraucht. Die bestehende Strategie
wird nicht nachjustiert und nicht auf denselben Daten erneut geöffnet; der
automatische Schattenlauf darf abgelehnte Kandidaten weiter vorwärts
beobachten, liefert aber keine frische Bestätigung.

### 5.2 Testbare Familien (long-only, H1, OHLCV plus Tick-Volumen/Spread)

Alle neuen Familien sind getrennt zu registrieren und zu berichten. Sie ändern
`hvn_absorption` nicht. Wegen der kleinen Stichproben beginnt jede Familie mit
**einer festen Regel und höchstens drei vorab festgelegten Varianten**; jede
Variante zählt als eigener Kandidat. Vor der PnL-Auswertung wird nur die
Häufigkeit roher Setups im Entwicklungsteil gezählt, um die Machbarkeit zu
prüfen; die Symbolauswahl wird dadurch nicht nach Ergebnis getrimmt.

**OF-1 — Fehlgeschlagenes Level / Liquidity Sweep (Long):** Aus der
Breaker-/Sweep-Idee (`DhISA3ZAOBO`) und den dr1bex-Fällen.

- Level: Tief der letzten `L` H1-Kerzen vor der Signal-Kerze (`L = 20`, Varianten
  `L = 40` und `L = 55`, höchstens drei).
- Sweep: die Signal-Kerze unterschreitet das Level mit ihrem Tief, schliesst aber
  wieder darüber (`low < Level` und `close > Level`).
- Einstieg zur folgenden Eröffnung; Stop unter dem Sweep-Tief minus
  `0,25 × ATR(14)`; Ziel `2R`; maximale Haltedauer 24 H1-Kerzen; Stop zuerst.
- Optionaler, fester Spread-Filter wie bei `hvn_absorption`: Spread höchstens
  1,5 × Median der letzten 40 Kerzen. Der Spread ist nur im Studienladepfad
  garantiert, im DB-/Paper-Pfad nicht; fehlt er, bleibt der Filter aus.
- Abbruch/Idee verworfen, wenn die Entwicklungs-Gates oder die Mindesttrades
  scheitern; keine Rettung durch grösseres Raster.

**OF-2 — LVN-Kante (Long):** Aus `DhJh5YCMA46` (LVN als schnelle
Durchlauf- oder Drehzone).

- LVN-Zone mit derselben Preis-Histogramm-Näherung wie `_hvn_zone` in
  `orakel/kern/strategies.py`, aber als **schwächstes** Feld mit positivem
  Volumen; die bestehende Funktion und ihr HVN-Verhalten bleiben unverändert.
- Long-Hypothese (Long-Spiegelung der Short-Anekdote, ausdrücklich getrennt):
  Preis kommt von oben in die Zone, eine Kerze lehnt die Unterkante ab (unterer
  Docht), schliesst zurück in oder über der Zone; Einstieg zur nächsten
  Eröffnung; Stop unter dem Zonentief minus `0,25 × ATR(14)`; Ziel `2R`;
  maximal 24 H1-Kerzen.
- Eine feste Zonenbreite/Profilfenster-Kombination, höchstens drei vorab
  festgelegte Varianten; kurze Durchläufe durch die Zone sind ausdrücklich
  **kein** Long-Signal.

**OF-3 — Echte Aggressor-/Delta-Bestätigung (blockiert, keine Näherung):** Aus
`DehPC_zgcrI` und den dr1bex-Delta-Fällen.

- Benötigt Zeitstempel-Trades mit Aggressor-Seite oder Bid/Ask-Footprint
  (mindestens M1/M5, idealerweise NQ/ES), dokumentierte Lizenz/Quelle und
  Zeitstempel; Tick-Volumen oder Kerzenkörper sind **kein** Delta.
- Frühestens nach Dateninventur und eigenem Prüfplan testbar. Vorher wird weder
  ein Proxy gebaut noch eine Wirkung behauptet.

### 5.3 Prüfrahmen, Kosten und Abbruch

- Datenbasis für OF-1/OF-2 nach Abschnitt 4 wählen und binden; Entwicklung nur
  bis zur festen Grenze, ein versiegelter Holdout, Budget 1 je Kandidat.
- Bestehende Richter-Gates unverändert. Wegen der Erfahrung aus der
  HVN-Studie (zu wenige Trades) gilt: **weniger als 25 WF-Trades oder weniger
  als 10 erwartbare Holdout-Trades** führen zur Ablehnung, nicht zur
  Schwellensenkung. Die Setup-Häufigkeit wird vorab auf Entwicklung geprüft.
- Kosten bei Aktien: bestehendes Modell, Stufen 1×/2×/4×/8×. Für NQ/ES-Futures
  gilt das Aktien-Stückmodell nicht; vor jedem Futures-Test wird ein getrenntes
  Kostenmodell (Kommission je Kontrakt, Slippage, mindestens ein Rundlauf)
  dokumentiert.
- Short-Regeln werden nicht getestet: Richter und Backtest sind long-only. Die
  Videos zeigen überwiegend Short-Fälle; die Long-Spiegelung ist eine eigene
  Hypothese und keine Bestätigung der Videoaussage.
- Ergebnis der Entwicklung wird vollständig im Familienregister geführt; erst
  nach bestandener Entwicklung und registriertem Experiment darf der versiegelte
  Holdout einmal geöffnet werden. Nach einem Fehlschlag ist die Familie für
  diese Datenbasis geschlossen.

## 6. Volatilitätstests

### 6.1 Was die Trading-Ergebnisse sagen

`YNWHFhbWr` (thatonequant) vergleicht 4.150 ES-Stunden mit der jeweils nächsten
Stunde. Kernbefunde des Creators:

- Die **Richtung** der nächsten Stunde war fast flach; nach den grössten Stunden
  war die nächste Stunde etwa doppelt so weit.
- Die quadrierte next-hour-Bewegung wurde modelliert als
  `Basis + Gewicht × quadrierte aktuelle Bewegung`; im Beispiel lag der fit bei
  1,82× der üblichen Lunchtime-Bewegung (rund 23 ES-Punkte).
- Für Wahrscheinlichkeiten wurden die letzten **600 Stunden** auf die aktuelle
  Breite skaliert: **Touch** eines Levels war etwa doppelt so wahrscheinlich wie
  **Close beyond**. Die Kalibrierung an 25.200 Calls traf 24 % prognostiziert mit
  24 % tatsächlich.
- Grenzen: ein Markt, ein Beispieltag, keine offengelegte Formel oder Codebasis,
  keine Kosten, kein Handels-Backtest; die Touch-/Close-Symmetrie ist eine
  Modellannahme, kein Naturgesetz.

Die übrigen Options-/GEX-Videos liefern keine prüfbaren Regeln mit Daten:
`YNWuWvpDp` ist eine 44-Sekunden-Anekdote mit unklarem Transkript,
`DhGuTVbpjSb` nennt nur einen Turnierplatz ohne Regeln, `Db8tRm1P2bn` zeigt
einen Import-Weg ohne Datenlizenz, `DhDuE6QtbtY` enthält die angekündigte
Ressourcenliste nicht. Sie begründen eine spätere Datenanforderung, keinen
Test mit Preisproxys.

### 6.2 Familie V-1: Volatilitäts-Clustering und erwartete Reichweite

> **Hinweis 25.12.2026:** V-1 und V-2 sind durch **V-1b (HAR-RV auf GLD-H1)**
> ersetzt; die folgenden Abschnitte 6.2/6.3 bleiben historische Spezifikation.
> Die alten Ergebnisse bleiben unverändert `nicht_kalibriert`, siehe Nachtrag in
> Abschnitt 6.4 und [KALIBRIERUNGSPROTOKOLL-V-1b.md](KALIBRIERUNGSPROTOKOLL-V-1b.md).

Reine Kalibrierungsstudie, **kein Richtungssignal und keine Handelsstrategie**.

- **Markt und Daten:** Vorab genau ein liquider Markt und H1-Zeitrahmen, für den
  die Dateninventur genügend Historie zeigt. ES/NQ sind im Projekt nicht belegt;
  US500-M15-Bestände oder Aktien-H1 sind kein ES-Ersatz, wenn die Historie nicht
  reicht. Die [Dateninventur](DATENINVENTUR-PAPER-TESTPLAN.md) hat zusätzlich
  lokalen MT5-Roh-H1 für US500 gefunden (`daten/stufe1/prepared/h1/Indizes/US500.csv.gz`);
  er ist nicht UTC-gebunden, enthält 2012–2015 Tagesbalken und hat keinen
  eigenen Qualitätsbericht. Vor V-1 braucht er eine eigene Bindung und ein
  Kalibrierungsprotokoll. Vorgabe: mindestens 600 H1-Kerzen für jedes rollierende 600-Stunden-
  Fenster, davon mindestens 2.000 H1-Kerzen Entwicklung und mindestens 600
  H1-Kerzen versiegelter Holdout; genaue Zahlen und Fingerabdruck stehen vor dem
  ersten Lauf fest. Reicht der Bestand nicht, wird die Studie verschoben oder
  eine dokumentierte Datenquelle ergänzt, statt die Fenster zu verkürzen.
- **Modell:** Für jede Kerze `t` wird nur mit Daten bis `t` ein rollierendes
  Modell der quadrierten Stundenbewegung geschätzt (Expanding- oder festes
  Trailing-Fenster, vorab gewählt): Basis plus Gewicht mal aktuelle quadrierte
  Rendite. Keine Koeffizienten aus der Zukunft, keine Anpassung im Holdout.
  Prognostizierte Breite = Wurzel der prognostizierten quadrierten Bewegung.
  Benchmark ist die unbedingte historische Basisrate rollierender Fenster.
- **Prüfkriterien (vorab festgelegt, Planvorschlag, nur Reichweite):**
  - Out-of-sample-Brier-Skill gegenüber der unbedingten Basisrate ist positiv
    für das Ereignis, dass die absolute nächste Stundenbewegung den
    prognostizierten Median übersteigt.
  - Die vorab definierten 50-%- und 80-%-Intervalle der prognostizierten
    Reichweite werden empirisch mit höchstens ±5 Prozentpunkten Abweichung
    abgedeckt, bei mindestens 100 Fällen je Klasse.
  - Die Rangkorrelation zwischen prognostizierter und realisierter quadrierter
    Bewegung ist out-of-sample positiv.
  - Alle Klassen und alle Zwischenergebnisse werden berichtet; kein Aussuchen
    der besten Klasse nach Sicht auf das versiegelte Fenster. Diese Kriterien
    kommen ohne Touch-/Close-Wahrscheinlichkeiten aus; die prüft V-2.
- **Verwendung:** Zunächst nur als Risiko-/Reichweiteninformation. Erst wenn V-1
  und V-2 die Kriterien out-of-sample erfüllen, darf eine separate Strategie-
  familie V-3 (z. B. volatilitätsnormierte Stop- oder Zielpuffer) mit eigener
  Vorabregistrierung und denselben Richter-Gates getestet werden. Die
  Kalibrierungsstudie selbst erzeugt keine Order und keinen Paper-Trade.

### 6.3 Familie V-2: Touch versus Close beyond

> **Hinweis 25.12.2026:** Durch V-1b ersetzt; historische Spezifikation, kein
> aktiver Ansatz mehr. Die alten V-2-Ergebnisse bleiben `nicht_kalibriert`.

Eigene Kalibrierungshypothese, getrennt von V-1 zu berichten.

- Für jede H1-Kerze werden vorab feste Level-Abstände relativ zum Schlusskurs
  definiert, z. B. `0,5`, `1,0` und `1,5` mal der prognostizierten Breite; die
  Level werden nicht aus der Zukunft gewählt.
- Aus den letzten 600 H1-Kerzen werden die standardisierten Bewegungen auf die
  aktuelle Breite skaliert. Getrennt geschätzt werden:
  - **Touch:** Anteil der Pfade, die das Level innerhalb der nächsten Stunde
    berühren;
  - **Close beyond:** Anteil, die beyond schliessen.
  Ober- und Unterseite werden getrennt ausgewertet; eine Symmetrie wird nicht
  angenommen.
- **Hypothesen:** (a) Touch-Wahrscheinlichkeit und Close-beyond-Wahrscheinlichkeit
  sind unterschiedlich und einzeln kalibriert; (b) das im Video genannte
  Verhältnis „Touch etwa doppelt so wahrscheinlich wie Close beyond“ wird als
  Beschreibung geprüft, nicht als Formel vorausgesetzt. Massgeblich ist die
  beobachtete Kalibrierung, nicht die Anekdote.
- **Prüfkriterien (vorab festgelegt, Planvorschlag):** Getrennt für Touch und
  Close beyond je Level ist der Brier-Skill gegenüber der unbedingten Basisrate
  out-of-sample positiv; in vorab definierten Wahrscheinlichkeitsklassen
  beträgt die mittlere absolute Abweichung höchstens 5 Prozentpunkte bei
  mindestens 100 Ereignissen je Klasse, und die Kalibrierungssteigung liegt
  zwischen 0,8 und 1,2.
- **Abbruch:** nicht kalibrierte Bins, ungenügende Stichprobe je Level oder
  fehlende Datenhistorie führen dazu, dass die Ergebnisse nicht für Stop-/Ziel-
  Regeln verwendet werden. Ein Handelssignal entsteht aus V-2 nicht.

### 6.4 Kalibrierungsprotokoll für V-1 und V-2

V-1 und V-2 sind keine Handelsstrategien: Sie erzeugen keine Trades, keine
Order und keine Parameterwahl für eine Strategie. Deshalb laufen sie nicht über
`experiment --registrieren` oder `pruefe_holdout`, die eine Strategie und Trades
voraussetzen. Stattdessen gilt vor dem ersten Lauf ein eigenes, gebundenes
Kalibrierungsprotokoll:

1. Markt, Zeitrahmen, Datenfingerabdruck, Entwicklungsfenster und ein
   versiegeltes Kalibrierungsfenster vorab festschreiben; Modellformel,
   Schätzfenster, Level, Bins, Kriterien und Abbruchregeln einfrieren.
2. Nur auf dem Entwicklungsteil entwickeln und rechnen; das versiegelte
   Kalibrierungsfenster bleibt bis zum Einfrieren unberührt.
3. Das versiegelte Kalibrierungsfenster genau einmal lesen; alle Bins und
   Kennzahlen berichten. Jede spätere Änderung an Modell, Bins oder Fenstern ist
   explorativ und kein Kalibrierungsnachweis.
4. Das Ergebnis ist ein Kalibrierungsnachweis, keine Strategie-Evidenz. Eine
   daraus abgeleitete Handelsstrategie (V-3) durchläuft die volle
   Strategie-Leiter aus Abschnitt 2 einschliesslich Experimentregister,
   versiegeltem Holdout und Schattenbuch; ein Paper-Nachweis kommt nur hinzu,
   wenn die Strategie im Paper-Takt ausführbar ist.

**Nachtrag 25.12.2026 — V-1b ersetzt V-1/V-2:** Gianluca hat das Fenster
2022–2023 für GLD als Entwicklungsfenster freigegeben. V-1b nutzt HAR-RV auf
GLD-H1 (Tages-RV aus H1-Renditen innerhalb des UTC-Tages, Log-OLS 2022 auf 229
Paaren, out-of-sample 2023 auf 250 Tagen) und ersetzt V-1/V-2 als
Volatilitäts-Ansatz; die alten Protokolle und Artefakte bleiben unverändert als
`nicht_kalibriert` dokumentiert. Das Protokoll steht in
[KALIBRIERUNGSPROTOKOLL-V-1b.md](KALIBRIERUNGSPROTOKOLL-V-1b.md). Die
Zeitbasis des Fensters ist sauber, aber das Spread-Feld ist in allen 3.506
Zeilen 0.0 und damit unbrauchbar; die Handelsprobe nutzt daher `config.toml
[kosten]` ohne zusätzlichen Spread plus Kostenstufen 1×/2×/4×/8×. Ergebnis:
Kalibrierung 2023 bestanden (QLIKE-Skill 0,5748, Spearman 0,2142, Log-R²
0,0642), mechanische Long-only-Bracket-Probe mit Stop-zuerst nicht bestanden
(netto −5,79 bps je Trade bei 1×, Baseline −6,12 bps; 250 Trades). Es gibt kein
neues Holdout; Seite B und A-Fenster 2024–2026 bleiben versiegelt, keine Order.
Evidenz: `artifacts/paper-testplan/v1b-har-rv-entwicklung.json` (SHA-256
`284e7b6ca6f121a58c7d29aeaf4a411d49968243afe5aa225ffe109f06d16ed0`),
`.md` (`b317c1d6058862080d9e0ca34bddbc67afe2f876c73f9eb79e0095e76ce4b4ea`) und
Sidecar (`8fc1cb22806620550f41da9ec375bede49cb6703cea05aefee544759378a2350`).

**Entscheidungen Gianluca (25.12.2026):** V-1b läuft als reine Volatilitäts- und Risikoinformation weiter (kein Handelssignal, keine Strategiebasis). Keine V-3-Anmeldung, solange kein neues, unberührtes Datenfenster freigegeben ist. Das Kostenmodell aus `config.toml [kosten]` ohne Spread wird akzeptiert; das Spread-Feld fehlt im GLD-Fenster 2022–2023 (alle 3.506 Zeilen 0,0), die Kosten stammen aus der Config plus Stressstufen 1×/2×/4×/8×. 2022–2023 bleibt verbraucht; A-Fenster 2024–2026 und Seite B bleiben zu, bis Gianluca ausdrücklich etwas Neues freigibt. Sperren, Risikogrenzen und `config.toml` bleiben unverändert; kein neuer Lauf.

### 6.5 GEX, IV Walls und Optionsdaten

Diese Themen werden in diesem Plan **nicht** getestet. Voraussetzungen für einen
späteren eigenen Plan:

1. Dokumentierte, lizenzierte Quelle für historische Optionsdaten (Open
   Interest, Volumen, Strike/Verfall, Zeitstempel) mit klarer Nutzungserlaubnis.
2. Kein Look-ahead: GEX/IV-Level für Handelstag `t` nur aus Daten, die vor der
   ersten Kerze von `t` verfügbar waren.
3. Gebundener Datenfingerabdruck und eigener versiegelter Holdout.
4. Eine konkrete, objektive Regel (Level, Reaktion, Bruch, Stop, Ziel, Kosten);
   blosse Chartbegriffe oder ein Turnierplatz genügen nicht.

Bis dahin keine Ersatzrechnung „GEX aus Preis“ und keine Optionsstrategie.

## 7. Erste umsetzbare Schritte

Die Schritte sind in dieser Reihenfolge ausführbar. Kein Schritt öffnet Seite B
oder den alten Holdout; kein Schritt ändert Gates, `config.toml`, den Paper-Takt
oder `order_freigabe`.

1. **Dateninventur, read-only:** Prüfen, welche H1-Historie auf Seite A für
   neue Familien verfügbar ist und ob US500, ES/NQ oder echte Tick-/Orderflow-
   und Optionsdaten mit dokumentierter Quelle existieren. Ergebnis: kurze
   Inventur mit Datenstand, Kerzenzahlen, Lücken, Hash; keine PnL-Rechnung,
   keine Holdout-Öffnung, keine Datenänderung. **Erledigt am 22.12.2026:**
   Ergebnis in [DATENINVENTUR-PAPER-TESTPLAN.md](DATENINVENTUR-PAPER-TESTPLAN.md).
2. **Datenbasis und Vorabregistrierung festlegen:** Entscheidung nach Abschnitt
   4.1 schriftlich festhalten (Vorschlag: Seite A Entwicklung bis 31.12.2023,
   separates Manifest/Hash für ein versiegeltes A-Fenster 2024–2026; Seite B
   bleibt unberührt und darf den Stufe-1-A-Lauf nicht verändern). Für OF-1 und
   OF-2 je eine Strategie-Präregistrierung mit Regeln, Parametern, Datenfenster,
   Kosten, Mindeststichprobe, Bestätigungsschwelle und Abbruchkriterien anlegen
   und hashen; für V-1 und V-2 je ein Kalibrierungsprotokoll nach Abschnitt 6.4.
   **Erledigt am 22.12.2026:** Datenbasis und O-pre-Sperre in
   [DATENBASIS-NEUE-FAMILIEN.md](DATENBASIS-NEUE-FAMILIEN.md), A-Fenster-Manifest
   unter `artifacts/paper-testplan/a-fenster-2024-2026-manifest.json`;
   Präregistrierungen [OF-1](PRAEREGISTRIERUNG-OF-1.md) und
   [OF-2](PRAEREGISTRIERUNG-OF-2.md); Kalibrierungsprotokolle
   [V-1](KALIBRIERUNGSPROTOKOLL-V-1.md) und
   [V-2](KALIBRIERUNGSPROTOKOLL-V-2.md). Keine Registerzeile angelegt, kein
   Holdout geöffnet, keine PnL-/Kalibrierungsrechnung.
3. **Prop-Regelwerk fixieren:** Für die Simulation ein konkretes, datiertes
   Regelwerk oder ausdrücklich markierte Annahmen in einem Szenariokatalog
   festhalten (inkl. Zeitzone, Trailing-Typ, Lock, Payout, Gebühren). Die
   Creator-Beispiele nur als Quellen-Anker führen; keine Prop-Firma und kein
   Konto kaufen.
4. **Prop-Simulator getrennt bauen:** Eigenständiges Paper-Modul/Skript, das
   nur eine eingefrorene Trade-Liste mit R-Vielfachen liest und die Kennzahlen
   aus Abschnitt 3.3 ausgibt. Deterministische Referenzfälle (statisch,
   EOD-Trailing, Daily Loss, Ziel, Gebühren, Payout) vorab festlegen und prüfen;
   keine Änderung an Richter, Backtest-Schema, Paper oder `config.toml`.
   Simulator erst mit synthetischen Referenzfällen und später mit fertigen
   Schatten-Trades füttern, nicht mit dem alten Holdout.
5. **V-1/V-2 als Leseskript bauen:** Erst auf dem Entwicklungsteil rechnen,
   Modell und Bins nach Abschnitt 6.4 einfrieren, dann das versiegelte
   Kalibrierungsfenster genau einmal auswerten; ohne Order und ohne
   `experiment`/`pruefe_holdout`. Ergebnis: Kalibrierungstabelle und Entscheidung,
   ob die vorab festgelegten Kriterien erfüllt sind. Falls die Datenhistorie
   nicht reicht, Studie parkieren statt Fenster zu verkürzen. **Entwicklungsteil
   erledigt am 22.12.2026:** Leseskript `scripts/v_kalibrierung.py`; nur 12.505
   O-post-Entwicklungszeilen < 2022-01-01 geparst. V-1: 6.415 von 11.903
   Prognosen ungültig (6.415-mal `β < 0`, 14-mal zusätzlich `ŷ_t ≤ 0`); V-2:
   9.869 von 11.303 Kandidatenfenstern ungültig (1.434 mit gültigem 600er-Fenster).
   Beide Studien sind nach Protokoll `nicht_kalibriert`; keine Bins eingefroren,
   keine Zelle ausgewählt. Bericht: `artifacts/paper-testplan/v-kalibrierung-entwicklung.json`
   (SHA-256 `4890668a039f4bb8584271e91180c068cdc727d5faceab2efdae84f79e99e033`)
   und `.md` (`2076a7e9b1de33dd2531d9fc99a0023a908c0eaf5f853102c3bad21e6b3e7f84`).
   Das versiegelte Kalibrierungsfenster 2022–2023 bleibt für V-1/V-2 geschlossen;
   keine Order, kein `experiment`, kein `pruefe_holdout`. **Nachtrag 25.12.2026:**
   Das Fenster 2022–2023 wurde für V-1b (HAR-RV auf GLD-H1) als Entwicklungsfenster
   freigegeben und für V-1b vollständig genutzt; V-1/V-2 bleiben unverändert
   `nicht_kalibriert`. Kein neues Holdout, Seite B/A-Fenster versiegelt.
6. **OF-1 und OF-2 getrennt implementieren:** Neue H1-Strategien als eigene
   Familien, ohne `hvn_absorption` zu ändern. Zuerst nur Setup-Häufigkeit auf
   Entwicklung zählen; dann feste Parametervarianten (höchstens drei) einfrieren,
   Experimente mit Budget 1 registrieren und den Entwicklungs-Walk-Forward
   rechnen. Holdout erst nach bestandener Entwicklung und nur einmal öffnen.
   OF-3 bleibt bis zu echten Aggressor-Daten blockiert. **Setup-Häufigkeit
   erledigt am 22.12.2026:** `scripts/of_setup_haeufigkeit.py` und
   `tests/test_of_setup_haeufigkeit.py`; gezählt auf 8.155.438
   O-post-Entwicklungszeilen der 559 Symbole (6.072.633 O-pre-Zeilen nur als
   Rohtext übersprungen, 0 Holdout-Zeilen geparst; volle Datei-SHA-256 nur als
   Bindung). Ergebnis: OF-1-L20 293.777 Setups/558 Symbole ≥ 25, OF-1-L40
   199.213/558, OF-1-L55 167.108/558, OF-2-N20 94.130/558, OF-2-N40 63.400/547,
   OF-2-N80 41.997/529; alle sechs Varianten `machbar` (Schwelle 10 Symbole mit
   ≥ 25 Setups nicht gesenkt). Keine V-Ergebnisse als Filter. Bericht:
   `artifacts/paper-testplan/of-setup-haeufigkeit-entwicklung.json`
   (SHA-256 `3e4302f123cad978549cae90a40636f419fa4da02e4e4e921e3a0c79b485867a`)
   und `.md` (`4b4fa19561564073431cc5230aab4492fa37d27e7c9b0ed8c33abc890b1d66d0`),
   Sidecar (`0c58bed275cb0b5a466d29e04e9b83138a93c03c6a9371a706f8be967ec54d3f`).
   **Strategieimplementierung erledigt am 22.12.2026:** `orakel/kern/strategies.py`
   enthält die getrennten H1-Strategien `of1_sweep` und `of2_lvn` mit den festen
   gebundenen Rastern (OF-1-L20/L40/L55; OF-2-N20/N40/N80 mit `zone_atr = 0,75`);
   die festen Parameter stehen im Code, `config.toml` bleibt unverändert.
   Aktivierung nur explizit über `strategien(cfg, mit_of=True)` oder
   `of_strategien(cfg)`; das alte Stufe-1-H1-Raster bleibt unverändert.
   Fokussierte Tests in `tests/test_of_strategien.py` prüfen Regeln, Stop, Ziel,
   24-Bar-Haltedauer, Stop-Vorrang, Ausführung zur Folgekerze, LVN-Referenzfälle,
   keine Signale während offener Position und H1-Bindung. **Registrierung und
   Entwicklungs-Walk-Forward erledigt am 22.12.2026:** `scripts/of_entwicklung.py`
   registrierte vor dem Walk-Forward 3.354 unveränderliche OF-Registerzeilen
   (559 Symbole × 6 Varianten, je Budget 1; 3.354 gültig, 0 gesperrt, Gates
   unverändert, 0 Holdout-Öffnungen) und rechnete auf O-post-Entwicklung bis
   31.12.2023 für jeden Kandidaten (Symbol × Variante) eine eigene
   Richter-Prüfung mit fest vorgegebener Variante und unveränderter
   Robustheitsprüfung gegen die beiden anderen Varianten der Familie:
   3.354 Prüfungen, 165 bestanden (OF-1 100, OF-2 65), 3.189 abgelehnt,
   2.286 ohne Parameter (feste Variante im finalen Trainingsfenster nicht
   akzeptiert; WF-Kennzahlen leer), 56.619 WF-Trades; die zusätzliche
   Kostenbedingung 2×/4×/8× erfüllten 44 der 165 bestandenen Kandidaten.
   Holdout blieb versiegelt (0 Holdout-Preise an den Richter, 0 A-Fenster-Zeilen,
   O-pre nur als Rohtext übersprungen, Seite B und alter 8-Symbol-Holdout
   unberührt), V-Ergebnisse ungenutzt, keine Order. Der Bericht bindet Werkzeug
   (`02cf740ea5b32e14119547b5eb9733778c8e93644b9ebfc243961f53a86ae405`),
   Strategien (`a7ae0911e5be73a070f94c23468a98ca87da776b80733bedb54c37175b081f5d`),
   Richter (`e73541ea607d238af7a1e5aed5a486a78774f3c48e5b69b82e12844f289a44e3`),
   Backtest (`f1147d03cda8a8fe57363a5d4c324671155acf48d7e8fb8daf758aa5839a6bcf`)
   und `config.toml` (`950de4598c807b2a1182013453c68cd7538a27b03af7d832f079d8aa811ab055`).
   Registrierungsbericht: `artifacts/paper-testplan/of-experimentregistrierung.json`
   (SHA-256 `a8f1388c5d9e1753bfa8eae17f1c422e6fd3014d9b9acb01f14ca06693811710`);
   Walk-Forward-Bericht: `artifacts/paper-testplan/of-entwicklung-walk-forward.json`
   (SHA-256 `3d0662f5718ff0a1a1f3b90e6399db5506bde0289b833f77665f723e38281790`)
   und `artifacts/paper-testplan/of-entwicklung-walk-forward.md` (SHA-256
   `0772b255df2a093656b71345919aea1a7f553b9849b41698c700a212f5f3ca76`) mit
   Sidecars. Tests: `tests/test_of_entwicklung.py` und `tests/test_of_strategien.py`;
   die vektorisierte OF-2-Zonenberechnung ist bitgleich zur Referenz geprüft.
   Holdout bleibt zu.
   **Historisch nach RSI-Korrektur (25.12.2026):** Die OF-Berichte und
   OF-Holdout-Artefakte bleiben unverändert. Die Holdout-Öffnung bindet
   weiterhin die Vor-RSI-Versionen (`of1_sweep` `86c8437d…`, `of2_lvn`
   `4eb0b204…`); Entwicklungsbericht und Auswahl binden `strategies.py` roh
   `a7ae0911…`. Die OF-Holdout-Öffnung wird nicht neu gebunden oder wiederholt.
7. **Evidenzkette betreiben:** Nach jedem Lauf `experiment --db DB-PFAD`,
   `familie --db DB-PFAD` und `holdout --bericht --db DB-PFAD` prüfen.
   Schattenbuch automatisch laufen lassen; Prop-Simulation erst nach fertigem
   Schattenfenster eines bestandenen Kandidaten als Bericht rechnen. Keine
   manuellen Schatten-Trades, keine nachträgliche Befüllung.
8. **H1-Paper-Entscheidung separat vorbereiten:** Nur falls ein H1-Kandidat
   Holdout und Schattenfenster besteht, eine eigene Spezifikation für die
   H1-Ausführung im Paper-Takt vorlegen (Signalplan-Ziel, ATR-Stop, Sperren,
   Daten-Gate, Tests) und ausdrücklich entscheiden. Bis dahin bleibt H1 im
   Schattenbuch; `order_freigabe = false` bleibt unverändert.

## 8. Abbruchregeln und was nicht Teil dieses Plans ist

**Globale Abbruchregeln:**

- Datenqualität verletzt, Hash geändert oder Datenbasis nicht gebunden: Lauf
  ungültig, nicht interpretieren.
- Gate, Parameter, Raster, Zeitfenster oder Schwelle nach dem ersten Blick auf
  Holdout geändert: Lauf ist explorativ, kein Beleg.
- Holdout mehr als einmal je Kandidat geöffnet oder Budget überschritten:
  Kandidat gesperrt, kein Nachrücken, kein Zweitbester.
- Gate wird verfehlt, insbesondere zu wenige Trades: ablehnen. Keine Senkung von
  `min_walk_forward_trades`, `min_holdout_trades` oder anderen Gates.
- Regelwerk, Datenquelle, Zeitzone oder Intrabar-Pfad unklar: Szenario nicht
  auswertbar; keine erfundenen Werte.
- Keine Lizenz/Quelle für echte Orderflow-, Options- oder Futuresdaten:
  betreffende Familie bleibt blockiert; kein Preis-Proxy als Ersatz.

**Ausdrücklich nicht Teil des Plans:**

- Live-Handel, Broker-Anbindung, Prop-Konto-Kauf oder Auszahlungsversprechen.
- Short-Handel oder Änderung des long-only Richters/Backtests.
- Änderung von `config.toml`, `[validierung]`, `[paper]` oder `order_freigabe`.
- Öffnung von Stufe-1-Seite B oder des verbrauchten Alt-Holdouts für neue
  Familien.
- Nachträgliche Schatten-Trades, nachträgliche Parameterwahl oder Mehrfachzählung
  einer Holdout-Öffnung.
