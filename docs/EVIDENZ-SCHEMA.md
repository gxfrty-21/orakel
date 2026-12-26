# Evidenz-Schema und Abnahmekriterien

**Stand:** 24. Dezember 2026.
**Geltung:** Verbindlich für jede gespeicherte Strategie-Bewertung und für die
Evidenzstufen Holdout-Protokoll, Schattenbuch und Paper-Nachweis sowie das
Experiment- und Evidenzregister. Prüfpass,
Holdout-Protokoll und Paper-Nachweis sind mit den Migrationen
`0015_evidenz.sql`, `0016_holdout.sql` und `0017_paper_nachweis.sql` umgesetzt;
die Sechs-Monats-Untergrenze des Paper-Nachweises mit
`0021_paper_nachweis_min_monate.sql`. Das Experiment- und Evidenzregister ist
mit `0023_experimentregister.sql` umgesetzt (Abschnitt 9).
Das Schattenbuch ist mit `0018_schattenbuch.sql`,
`0019_schattenbuch_ohne_parameter.sql` und
`0020_schattenbuch_bericht.sql` umgesetzt: S1 gilt für gespeicherte
Pipeline-Urteile und für die Kandidaten des Strategie-Berichts, auch ohne
gewählten Parameter (Abschnitt 7.4). Das Forschungsregister/Familie ist als
Auswertung der
gespeicherten Validierungen umgesetzt (Abschnitt 2.1); es braucht keine eigene
Tabelle.

## 1. Zweck

Jede Zahl, die eine Strategie bewertet, muss auf **Daten**, **Konfiguration**
und **Code** zurückführbar sein. Eine Bewertung ohne diese Bindung ist eine
Meinung, kein Beleg. Das Schema beantwortet vier Fragen:

1. Welche Kerzen wurden tatsächlich bewertet? (Datenfingerabdruck)
2. Mit welchen Grenzen, Kosten und Gates? (Konfigurations-Hash)
3. Mit welchem Code und welcher Strategielogik? (Commit, Strategieversion)
4. Wie oft wurde der versiegelte Holdout geöffnet, und wofür?

Es ändert keine Handelslogik, keine Risikogrenze, keine Positionsgrösse und
nicht `order_freigabe`.

## 2. Begriffe

- **Validierung:** eine Zeile in `validierungen` mit Symbol, Strategie,
  Parameter, Urteil und Bericht.
- **Lauf:** die Kennung in `validierungen.lauf`. Sie gruppiert alle
  Validierungen eines Laufs. Der Strategie-Bericht speichert keine
  Validierungen (Abschnitt 7.4).
- **Familie:** Symbol × Zeitrahmen × Datenzeitraum (`daten_von` bis
  `daten_bis`). Alle Parameterkombinationen, die auf dieser Datenbasis getestet
  wurden, gehören zu derselben Familie. Die Familie ist eine Auswertung, keine
  eigene Tabelle: Sie wird aus `validierungen` gebildet.
- **Prüfpass:** das Manifest einer Validierung aus Datenfingerabdruck,
  Datenzeitraum, Kerzenzahl, Konfigurations-Hash, Commit und Strategieversion.
- **Holdout-Öffnung:** genau ein Aufruf von `pruefe_holdout`. Nicht ein Lauf,
  nicht eine Strategie und nicht ein Symbol.
- **Schatten-Trade:** simulierte Buchung eines zum Urteilszeitpunkt
  eingefrorenen Kandidaten auf Kerzen, die erst nach dem Urteil entstanden
  sind. Keine Order, keine Auswahlwirkung.
- **Paper-Nachweis:** vorab registrierte sequenzielle Prüfung der tatsächlichen
  Paper-Ergebnisse mit kontrollierter Fehlerwahrscheinlichkeit.

### 2.1 Familienregister

`python -m orakel familie [--json]` wertet `validierungen` familienweise aus.
Eine Familie ist Symbol × Zeitrahmen × Datenzeitraum (`daten_von` bis
`daten_bis`). Die Auswertung zählt je Familie:

- Validierungen mit vollständigem Prüfpass (Abschnitt 3.1),
- verschiedene Kandidaten (`schluessel`) mit gewähltem Parameter und
  Strategien,
- Urteile (`bestanden`, `abgelehnt`, `sonstige`),
- verschiedene Datenfingerabdrücke, Config-Hashes und Strategieversionen,
- den höchsten Profit Factor mit seinem Kandidaten.

Der Profit Factor stammt aus dem Walk-Forward-Testteil (`out_of_sample`);
fehlt dieser ganz, aus `gesamt`. Er ist eine Beschreibung, keine Auswahl und
keine neue Schwelle. Zeilen ohne vollständigen Prüfpass oder ohne Zeitrahmen
zählen als übersprungen. Die Auswertung schreibt keine Zeile in
`validierungen`, `trades`, `entscheide` oder `auswahl`: keine Order, keine
Änderung an der Auswahl und keine Risikogrenze.

Eine Familie mit mehreren Datenfingerabdrücken ist `gemischt`: Sie wird
gezählt, aber nicht gerankt, weil verschiedene Datenbasen nicht vergleichbar
sind. Zeilen ohne gewählten Parameter zählen als `ohne_parameter` und nicht
als Kandidat.

Das Register macht sichtbar, wie viele Parameterkombinationen auf derselben
Datenbasis geprüft wurden. Es ersetzt keine Mehrfachtest-Korrektur; die
Prüfschwellen bleiben unverändert.

## 3. Datenmodell

### 3.1 Prüfpass in `validierungen`

Migration `0015_evidenz.sql` ergänzt sieben Spalten. Bestandszeilen erhalten
leere Werte und `kerzen = 0`; sie gelten ausdrücklich **nicht** als belegt.
Seed- und Fixture-Zeilen werden bewusst ohne Prüfpass angelegt; sie sind
Testdaten, keine Evidenz.

| Spalte | Typ | Bedeutung |
|---|---|---|
| `daten_fingerabdruck` | TEXT | SHA-256 über Symbol, Zeitrahmen, Zeitraum, Kerzenzahl und alle OHLCV-Zeilen |
| `daten_von` | TEXT | erste Kerze des bewerteten Ausschnitts, UTC als `YYYY-MM-DD HH:MM:SS` |
| `daten_bis` | TEXT | letzte Kerze des bewerteten Ausschnitts, gleiche Form |
| `kerzen` | INTEGER | Anzahl der bewerteten Kerzen |
| `config_hash` | TEXT | SHA-256 über die bewertungsrelevanten Konfigurationsabschnitte |
| `code_commit` | TEXT | `git rev-parse HEAD` beim Lauf; bei verändertem Arbeitsbaum mit Suffix `-dirty`, ausserhalb eines Git-Checkouts leer |
| `strategie_version` | TEXT | SHA-256 über Klassenname, Strategiename, Quelltext der Signal-/Rechenfunktion und Strategiemodul |

Der Config-Hash wird auf der Richter-Konfiguration gebildet, also nach
`fuer_zeitrahmen`: Jahresbasis und Mindestkerzen gehen so ein, wie der Richter
sie tatsächlich liest. Der Prüfpass verwendet dieselbe Ableitung.

### 3.2 Holdout-Protokoll (umgesetzt mit `0016_holdout.sql`)

Tabelle `holdout_zugriffe`, geschrieben von `orakel/holdout.py`:

| Spalte | Bedeutung |
|---|---|
| `id` | Primärschlüssel |
| `validierung_id` | Verweis auf die geprüfte Validierung; `NULL`, solange keine Validierung gespeichert ist (Pipeline bis zur Verknüpfung, Bericht ohne Validierung) |
| `lauf` | Laufkennung |
| `symbol`, `strategie` | Gegenstand der Öffnung |
| `parameter_hash` | SHA-256 über die kanonisch sortierten Parameter |
| `daten_fingerabdruck` | Datenbasis der Öffnung |
| `zweck` | `pipeline` oder `bericht` |
| `zeit` | Zeitstempel der Öffnung (lokal mit UTC-Offset, wie die übrigen Laufzeiten) |
| `ergebnis` | `bestanden`, `abgelehnt` oder `fehler` |
| `grund` | bei `fehler` die Ursache, bei `abgelehnt` die Gründe; sonst leer |

`zweck` und `ergebnis` sind per CHECK auf die genannten Werte begrenzt.
`validierung_id` hat bewusst keinen Fremdschlüssel und keine Kaskade: Eine
Öffnung bleibt erhalten, auch wenn die Validierung später gelöscht wird (H5).
Die Zeile entsteht beim Öffnen **vor** der Rechnung, vorläufig mit
`ergebnis = 'fehler'` und `grund = 'noch nicht abgeschlossen'`; nach der
Prüfung werden `ergebnis` und `grund` gesetzt. Bricht der Prozess während der
Prüfung ab, bleibt die vorläufige Zeile stehen.

### 3.3 Schattenbuch (umgesetzt mit `0018_schattenbuch.sql`,
`0019_schattenbuch_ohne_parameter.sql` und `0020_schattenbuch_bericht.sql`)

Tabelle `schatten_kandidaten`, geschrieben von `orakel/schattenbuch.py`:

| Spalte | Bedeutung |
|---|---|
| `id` | Primärschlüssel |
| `validierung_id` | eingefrorener Kandidat; eindeutig, ohne Fremdschlüssel; `NULL` für einen Kandidaten des Strategie-Berichts |
| `herkunft` | `pipeline` oder `bericht`; wo der Kandidat zuerst eingefroren wurde |
| `eingefroren_am` | Urteilszeitpunkt (lokal mit UTC-Offset, wie die übrigen Laufzeiten) |
| `symbol`, `strategie`, `zeitrahmen` | Gegenstand |
| `parameter` | Parameter-JSON im Urteilszeitpunkt |
| `parameter_hash` | SHA-256 über die kanonisch sortierten Parameter |
| `strategie_version` | Version der eingefrorenen Logik |
| `daten_fingerabdruck` | Datenbasis des Urteils |
| `daten_bis` | letzte Kerze im Urteil |
| `urteil` | Urteil des Richters, auch bei Ablehnung |
| `regeln` | JSON der vorab festgelegten Prüfregeln |
| `status` | `offen`, `weiter`, `fertig` oder `ohne_parameter` (Urteil ohne gewählten Parameter; keine Vorwärtsauswertung) |
| `trades`, `kennzahlen`, `benchmark_pct` | Ergebnis der Vorwärtsauswertung |
| `ausgewertet_am`, `begruendung` | letzter Auswertelauf und Klartext |

Tabelle `schatten_trades`:

| Spalte | Bedeutung |
|---|---|
| `id` | Primärschlüssel |
| `kandidat_id` | Verweis auf den eingefrorenen Kandidaten |
| `quelle` | immer `schatten`, nie `paper` |
| `einstieg`, `ausstieg` | Zeitstempel der Schatten-Runde |
| `stueck`, `netto`, `rendite_pct`, `grund`, `bars` | Ergebnis der Runde |

Die Trennung in zwei Tabellen hält S1 und S2 getrennt: Ein Kandidat existiert
auch ohne Shadow-Trade, und Shadow-Trades können nie mit echten Trades
verwechselt werden. `validierung_id` ist eindeutig und hat keinen
Fremdschlüssel: Der Eintrag bleibt erhalten, wenn die Validierung später
entfernt wird, so wie beim Holdout-Protokoll.

### 3.4 Paper-Nachweis (umgesetzt mit `0017_paper_nachweis.sql`)

Tabelle `paper_nachweis`:

| Spalte | Bedeutung |
|---|---|
| `id` | Primärschlüssel |
| `registriert_am` | Zeitpunkt **vor** dem ersten Paper-Trade; bindet die Vorab-Registrierung |
| `strategie` | Name vor dem Parameterteil des Schlüssels |
| `schluessel` | vollständiger Paper-Schlüssel (`name|parameter`) |
| `symbol` | Gegenstand |
| `hypothese` | `H0`/`H1` im Klartext |
| `alpha`, `beta` | Fehlerwahrscheinlichkeiten |
| `mindest_effekt` | wirtschaftlich relevante Erwartung je Trade als Dezimalanteil |
| `min_trades` | Mindeststichprobe (mindestens 25) |
| `min_monate` | eingefrorene Mindestdauer in Monaten (sechs) ab dem ersten Paper-Trade |
| `sigma` | eingefrorene Streuung der Backtest-Handelsrenditen |
| `grenzen` | JSON der SPRT-Grenzen `A` und `B` |
| `teststatistik` | immer `SPRT` |
| `llr`, `trades` | Teststatistik und Stichprobe beim Auswerten; bei `stop` eingefroren |
| `abgeschlossen_am`, `status`, `entscheidung`, `begruendung` | Ergebnis |

`schluessel` und `symbol` sind gemeinsam eindeutig. Damit misst der Nachweis
eine feste Parameterwahl und nicht nachträglich gemischte Varianten.

### 3.5 Automatischer Evidenzlauf

Der Betriebsjob `evidenz` (`orakel/evidenz_takt.py`) hängt im bestehenden
Takt und läuft höchstens einmal je Datenlauf. Maßgeblich ist
`zustand.letzter_lauf_id`, den `pipeline.lauf` kurz vor dem Agenten- und
Berichtsteil setzt; der Job wertet damit den Daten- und Validierungsteil aus,
nicht den Abschluss des gesamten Laufs. Ist der Wert gleich
`zustand.evidenz_letzte_lauf_id`, endet der Job ohne Auswertung. Sonst führt
er nacheinander aus:

- `schattenbuch.bewerte_alle`,
- `paper_nachweis.bericht`,
- `familie.bericht`.

Geschrieben werden nur `schatten_kandidaten`, `schatten_trades` und
`paper_nachweis` sowie `evidenz_letzte_lauf_id` und
`evidenz_letzte_auswertung` in `zustand`; das Familienregister liest nur.
Fehler eines Auswertungsteils werden gesammelt: Der Marker wird nicht gesetzt,
der Job scheitert und der Betrieb wiederholt ihn mit Backoff. Fehler einzelner
Schattenkandidaten protokolliert `bewerte_alle` als Warnung in `ereignisse`;
sie blockieren den Marker nicht. Der Job ist `ressourcen_intensiv` und wird bei
Datenbank-, RSS- oder Speichergrenze übersprungen. Das Intervall
`[betrieb] evidenz_intervall_minuten` bestimmt nur den nächsten Prüfzeitpunkt,
nicht die Auswertungshäufigkeit. Der Job prüft jede Minute und wartet
höchstens `[betrieb] evidenz_warte_sekunden` auf die Auswertung. Ist sie dann
nicht fertig, läuft sie in einem Hintergrundfaden weiter; das Ergebnis steht
bei der nächsten Prüfung bereit. So blockiert ein langer Schatten-Backtest den
Paper-Takt nicht; höchstens ein Evidenzlauf läuft je Prozess. Je Aufruf gelten
`[betrieb] evidenz_max_sekunden` und `evidenz_max_kandidaten`: Der Job prüft
höchstens so viele offene Schattenkandidaten und endet nach dem Zeitbudget.
Den Rest holt die nächste Prüfung nach; `evidenz_letzte_lauf_id` wird erst nach
einem vollständigen Durchgang gesetzt. Die Grenze greift zwischen zwei
Kandidaten. Zusätzlich gilt für den gesamten Hintergrundfaden eine
Obergrenze von 900 Sekunden (`MAX_LAUF_SEKUNDEN`). Ein Watchdog markiert den
Lauf beim Ablauf als Fehler; die nächste Prüfung meldet ihn neutral, setzt den
Marker nicht und wiederholt ihn mit Backoff. Python kann den Faden nicht
gewaltsam beenden; ein später eintreffendes Ergebnis wird nicht übernommen.
Der Job steht nach den Kernjobs und vor den optionalen Schwerjobs. Keine
Order, kein Stop, keine Menge, keine Auswahl und keine Risikogrenze ändert
sich.

## 4. Datenfingerabdruck, Version 1

Der Fingerabdruck ist deterministisch und plattformunabhängig:

```text
orakel-kerzen.v1
<symbol>|<zeitrahmen>|<kerzen>|<daten_von>|<daten_bis>
<ts>|<open>|<high>|<low>|<close>|<volume>
...
```

- Zeitstempel werden als UTC in der Form `YYYY-MM-DD HH:MM:SS` geschrieben.
- Preise und Volumen werden mit genau zehn Nachkommastellen geschrieben.
- Die Zeilen werden nach Zeitstempel sortiert.
- Gehasht wird die UTF-8-Bytesequenz mit SHA-256.
- Der Fingerabdruck enthält **keine** Pfade, Kommentare oder Dateinamen.

Ein abweichender Fingerabdruck bedeutet: Die Datenbasis ist nicht mehr
dieselbe. Das kann eine korrigierte Kerze, ein neuer Import im Zeitraum oder
eine gelöschte Zeile sein. In allen Fällen ist die alte Bewertung nicht mehr
unverändert reproduzierbar.

## 5. Prüfpass

### 5.1 Aufruf

```bash
python -m orakel validierung --pruefen <id> --db DB-PFAD
python -m orakel validierung --pruefen <id> --db DB-PFAD --json
```

Der Befehl liest ausschliesslich. Er öffnet die Datenbank mit `mode=ro`,
wendet keine Migration an, liest die Validierung und die Kerzen im
gespeicherten Zeitraum und rechnet den Fingerabdruck neu. Er schreibt keine
Zeile, keine Auswahl und keine Order; eine alte Datenbank bleibt unverändert,
auch wenn ihre Spalten fehlen.

### 5.2 Rückgabewerte

| Exit | Bedeutung |
|---:|---|
| `0` | Prüfpass bestanden: Fingerabdruck, Zeitraum und Kerzenzahl stimmen |
| `1` | Prüfpass nicht bestanden oder unvollständig (fehlende Felder, Abweichung) |
| `2` | Validierung oder Datenbank nicht gefunden oder nicht lesbar |

Konfigurations-Hash und Commit werden zusätzlich berichtet. Eine Abweichung
dort ist ein **Hinweis**, kein Fehlschlag: Die Reproduktion gilt dem
gespeicherten Commit und der damaligen Konfiguration, nicht dem heutigen
Arbeitsstand.

### 5.3 Abnahmekriterien

**P1 — Vollständigkeit.** Jede vom Pipeline-Lauf neu gespeicherte Validierung
trägt einen nicht-leeren Fingerabdruck, `daten_von`, `daten_bis`,
`kerzen > 0`, `config_hash` und `strategie_version`. Ein unvollständiger
Prüfpass wird beim Speichern abgelehnt. `code_commit` darf nur ausserhalb
eines Git-Checkouts leer sein; ein veränderter Arbeitsbaum endet auf `-dirty`.

**P2 — Reproduzierbarkeit.** Für jede Zeile mit Prüfpass liefert
`validierung --pruefen` den Exitcode `0`, solange die Kerzen im gespeicherten
Zeitraum unverändert sind.

**P3 — Tamper-Erkennung.** Wird eine OHLCV-Zeile im Zeitraum geändert, eine
Kerze gelöscht oder der Zeitraum verschoben, liefert der Befehl Exitcode `1`
und nennt die Abweichung.

**P4 — Altbestand.** Zeilen ohne Fingerabdruck werden als «Prüfpass fehlt»
gemeldet und nie stillschweigend als bestanden behandelt.

**P5 — Deduplizierung.** Zwei Bewertungen mit unterschiedlichem Fingerabdruck
werden nie zu einer Zeile verschmolzen, auch wenn Urteil und Trades gleich
sind. Zur Identität gehören ausserdem Config-Hash und Strategieversion; eine
abweichende Konfiguration überschreibt den Nachweis der früheren Zeile nicht.
Gleicher Prüfpass und gleiches Ergebnis dürfen eine Zeile bleiben.
`orakel-seed --deduplizieren` verwendet dieselbe Regel und löscht keine Zeile
mit anderem Fingerabdruck.

**P6 — Konfigurationsbindung.** Der Hash ändert sich, wenn sich ein
bewertungsrelevanter Wert in `[basis]`, `[risiko]`, `[kosten]`, `[daten]`,
`[validierung]` oder `[research]` ändert. Änderungen an `db_pfad`,
`daten_ordner` oder `vault_ordner` ändern ihn nicht.

**P7 — Strategiebindung.** Die Strategieversion ändert sich, wenn sich der
Quelltext der Signal- oder Rechenfunktion oder des Strategiemoduls ändert.
Zwei Aufrufe mit unverändertem Code liefern dieselbe Version.

**P8 — Keine Nebenwirkung.** Der Prüfpass ändert weder Urteil noch Auswahl,
Risiko, Menge, Stop oder `order_freigabe`.

**P9 — Lesen ohne Migration.** `validierung --pruefen` öffnet die Datenbank
nur mit `mode=ro`, legt keine Tabellen oder Spalten an, erzeugt keine
Sicherungskopie und verändert keine Datenzeilen oder die Hauptdatei. SQLite
kann im selben Verzeichnis `-wal`/`-shm`-Nebendateien anlegen; das ist kein
Schreiben in die Evidenz. Fehlen die Prüfpass-Spalten, meldet der Befehl
«Prüfpass fehlt» mit Exitcode 1.

## 6. Holdout-Protokoll

### 6.1 Abnahmekriterien

**H1 — Eine Zeile je Öffnung.** Jeder Aufruf von `pruefe_holdout` schreibt
genau eine Zeile, auch wenn die Prüfung mit einem Fehler endet. Die Zeile
entsteht beim Öffnen, also vor der Rechnung, vorläufig mit
`ergebnis = 'fehler'` und `grund = 'noch nicht abgeschlossen'`; nach der
Prüfung werden `ergebnis` und `grund` gesetzt. Bricht der Prozess während der
Prüfung ab, bleibt die vorläufige Zeile stehen. Ist noch keine
`validierung_id` vorhanden, steht dort `NULL`.

**H2 — Vollständige Bindung.** Die Zeile nennt Validierung (oder ausdrücklich
NULL), Lauf, Symbol, Strategie, Parameter-Hash, Datenfingerabdruck, Zweck
(`pipeline` oder `bericht`) und Zeitpunkt.

**H3 — Fail-closed.** Kann die Zeile nicht geschrieben werden, gilt die
Holdout-Prüfung als nicht belegt; der Lauf protokolliert den Fehler, bricht
die Öffnung ab und wertet sie nicht als bestanden. Der Holdout wird nie
stillschweigend ohne Protokoll geöffnet.

**H4 — Sichtbarkeit.** Der Strategie-Bericht nennt je Datenbasis und Strategie,
wie oft der Holdout geöffnet wurde, getrennt nach `pipeline` und `bericht`.

Der Kostentest des Berichts rechnet den bereits geöffneten Holdout mit 2×, 4×
und 8× Kosten erneut. Das ist keine neue Öffnung im Sinn von H1: Der Parameter
steht fest, die Kostenstufen liegen vorab fest, und es gibt keine Auswahl oder
Schwelle, die davon abhängt. Die Spalte `bericht` zählt deshalb weiterhin eine
Öffnung je Kandidat; die Kostentest-Zeilen sind eine Lesung derselben Daten.

**H5 — Aufbewahrung.** Zugriffe bleiben mindestens so lange erhalten wie die
zugehörige Validierung. Sie werden nicht mit der Validierung gelöscht, solange
diese noch referenziert wird.

**H6 — Unveränderte Gates.** Das Protokoll ändert keine Schwelle, keinen
Parameter und keine Auswahl. Es macht Öffnungen nur sichtbar.

### 6.2 Bericht je Familie (nur lesend)

`python -m orakel holdout --bericht --db DB-PFAD` und
`GET /api/holdout/bericht` zählen die Zeilen aus `holdout_zugriffe` je Familie
(Symbol × Zeitrahmen × Datenzeitraum, Abschnitt 2). Je Familie nennt der
Bericht:

- `oeffnungen`: Anzahl der Holdout-Öffnungen, getrennt nach `pipeline` und
  `bericht`;
- `kandidaten`: verschiedene Strategie-Parameter-Kombinationen. Je Öffnung
  prüft das Protokoll genau einen Kandidaten (H1); `wiederholte_oeffnungen`
  zählt Öffnungen desselben Kandidaten;
- `daten_fingerabdruecke`, `daten_von`, `daten_bis`: die Datenbasis;
- `letzte_oeffnung`: Zeitpunkt der jüngsten Öffnung.

Ab `WARNUNG_AB_OEFFNUNGEN = 5` Öffnungen setzt der Bericht `warnung = true`
und einen Text. Die Schwelle ist nur eine Anzeige; sie blockiert keine Prüfung,
ändert keine Auswahl und korrigiert nicht für Mehrfachtests.

Eine Öffnung wird über `validierung_id` oder, wenn diese fehlt, über Symbol
und Datenfingerabdruck einer belegten Familie zugeordnet. Ohne belegte Familie
bleibt die Öffnung unter `ohne_familie` mit Fingerabdruck sichtbar; dann fehlt
der Zeitraum, weil `holdout_zugriffe` ihn nicht speichert. Der Bericht schreibt
keine Zeile in `validierungen`, `holdout_zugriffe`, `trades`, `entscheide` oder
`auswahl`. Er öffnet die Datenbank mit `mode=ro` und wendet keine Migration an.
Fehlen `validierungen` oder `holdout_zugriffe` (Evidenz-Schema vor 0015/0016),
endet der CLI-Befehl mit Exitcode 2; `GET /api/holdout/bericht` antwortet mit
HTTP 503 `holdout_nicht_lesbar`. Beide lassen die Datei unverändert.

### 6.3 Familienbestätigung OF-1/OF-2 (nur lesend)

`python -m orakel familie-bestaetigung --entwicklung PFAD [--holdout PFAD] [--json]`
setzt die Familienbestätigung aus Abschnitt 7 der OF-Präregistrierungen als
reine Leseauswertung um. Der Befehl liest ausschliesslich JSON-Berichte, öffnet
weder Holdout noch Datenbank oder Kerzen und schreibt keine Datei. Der
Holdout-Ergebnisbericht ist die Zulieferung aus Stufe 2; diese Auswertung
prüft seine Struktur und Flag-Konsistenz, rechnet aber keine Preise oder Gates
neu. `holdout_durch_auswertung_geoeffnet` ist deshalb immer `false`.

Der Erzeuger dafür ist
`python -m orakel holdout-ergebnisse --entwicklung PFAD --roh PFAD [--ausgabe PFAD] [--json]`.
Er liest nur JSON und öffnet ebenfalls kein Holdout, keine Datenbank und keine
Kerzen. Der Rohdatenbericht (`schema =
paper-testplan-of-holdout-rohdaten.v1`) ist die Zulieferung der Holdout-Auswertung
und enthält je Entwicklungsgewinner genau einen Eintrag mit `symbol`,
`strategie`, `parameter_hash`, `registrierung_id`, `holdout_oeffnungen`, bei
genau einer Öffnung den Richter-Block `holdout` (`bestanden`, `gruende`,
`kennzahlen.trades`) sowie `kosten_stress` mit den Faktoren 2×, 4× und 8×
(`holdout.trades`, `holdout.netto`, `holdout.gebuehren`). Der Erzeuger prüft,
dass der Rohdatenbericht jeden Entwicklungsgewinner genau einmal nennt (auch
Kandidaten mit 0 oder mehr als 1 Öffnung), dass der Kandidat ein
Entwicklungsgewinner mit passendem `parameter_hash` und passender
`registrierung_id` ist, dass bestandene Gates mindestens 10 Holdout-Trades
nennen und dass `bestanden` und `gruende` nicht widersprechen. Die
Kostenbedingung wird je Faktor wie im Richter- und Entwicklungstest aus
`gebuehren < |netto| + 1e-9` abgeleitet; das ist die Gebührendeckung, keine
zusätzliche Positivitätsbedingung, und alle drei Faktoren müssen gedeckt sein.
Die tatsächliche Holdout-Öffnung und die Richter-/Kostenrechnung liefert der
Stufe-2-Lauf; der Erzeuger prüft nur Struktur, Konsistenz und Bindung der
Rohdaten und öffnet selbst keinen Holdout. Kandidaten mit 0 oder mehr als 1
Öffnung werden ohne Ergebnis übernommen und zählen nicht in `n` oder `k`. Der
Bericht nennt zusätzlich
`holdout_trades`, Entwicklungs-Metadaten und eine Zusammenfassung; die
Familienbestätigung kann ihn als `--holdout` lesen und prüft dabei die
SHA-256-Bindung an den Entwicklungsbericht.

Der rein lesende Stufe-2-Trockenlauf ist
`python -m orakel stufe2-trockenlauf --entwicklung PFAD [--manifest PFAD] [--db PFAD] [--json]`.
Er prüft vor einer allfälligen Holdout-Öffnung den Entwicklungsbericht gegen
seine gebundene SHA-256
(`3d0662f5718ff0a1a1f3b90e6399db5506bde0289b833f77665f723e38281790`)
sowie die erwarteten **165**
Entwicklungsgewinner (OF-1 **100**, OF-2 **65**), je Gewinner die Registerzeile
in `experimente` (Parameter, Parameter-Hash, Paper-Schlüssel, Zeitrahmen H1,
Gates-Hash gegen die aktuelle Konfiguration und `holdout_budget = 1`), alle
OF-Registerzeilen auf Budget 1, H1 und Gates-Hash sowie das Holdout-Protokoll
(keine OF-Öffnungen, Budget 1) und die Bindung an das versiegelte
A-Fenster-Manifest (`paper-testplan-a-fenster.v1`): dessen SHA-256 gegen die
gebundene Fassung und die Bindung des Entwicklungsberichts, die Fenstergrenzen
(Entwicklung bis 2023-12-31, A-Fenster 2024-01-01 bis 2026-12-11),
die Versiegelungs-Flags, das 559er-Universum samt Kanonik-Hash sowie je
Gewinner die gebundene A-Fenster-Datei, Zeilenzahl und Datei-Hashes. Er liest
dazu nur JSON-Berichte und die SQLite-Datenbank mit `mode=ro`; er öffnet kein
Holdout, liest keine Kerzen, ruft `pruefe_holdout` nicht auf und schreibt
weder Datei noch Datenbankzeile. Ausgegeben wird der Plan mit der erwarteten
Kandidatenliste (`schema = paper-testplan-of-stufe2-trockenlauf.v1`), je
Entwicklungsgewinner genau eine Holdout-Öffnung im A-Fenster mit Budget 1 und
`holdout_oeffnungen = 0`. Abweichungen oder fehlende Bindungen sind Fehler mit
Exitcode 2.

Eingaben und Zählung:

- **Entwicklungsbericht:** `of-entwicklung-walk-forward.json` aus
  `scripts/of_entwicklung.py` (`schema =
  paper-testplan-of-entwicklung-walk-forward.v1`). Als Entwicklungsgewinner
  zählen Kandidaten mit `entwicklung_bestanden = true` und gewähltem
  `finaler_parameter`.
- **Holdout-Ergebnisbericht** (optional, `schema =
  paper-testplan-of-holdout-ergebnisse.v1`): Liste `kandidaten` mit `symbol`,
  `strategie`, `parameter_hash`, `holdout_oeffnungen`,
  `holdout_bestanden` und `kosten_bedingung_2x_4x_8x_erfuellt`. Optional ist
  `holdout_trades`; wer weniger als 10 Holdout-Trades meldet, darf die
  Richter-Gates nicht als bestanden melden. Ein Eintrag ohne passenden
  Entwicklungsgewinner, ein doppelter oder ein fehlender Eintrag ist ein
  Fehler; der Bericht muss jeden Entwicklungsgewinner genau einmal nennen
  (auch mit 0 oder mehreren Öffnungen). Bei der Dateiauswertung prüft
  `familie-bestaetigung` zusätzlich die `bindung.entwicklung.sha256` gegen die
  SHA-256 des gelesenen Entwicklungsberichts; eine fehlende oder abweichende
  Bindung ist ein Fehler, ebenso ein gebundener Bericht ohne erwartete
  SHA-256. Auch ein doppelter Entwicklungsgewinner je Symbol × Variante ist
  ein Fehler. Ohne Holdout-Bericht ist `n = 0`.
- **`n`:** Entwicklungsgewinner mit genau einer protokollierten
  Holdout-Öffnung. Kandidaten mit 0 Holdout-Trades zählen mit, wenn die
  Öffnung protokolliert ist. Mehr als eine Öffnung wird als Protokollverletzung
  gemeldet und zählt nicht in `n` oder `k`; gibt es sonst keine gültigen
  Holdout-Zahlen, lautet der Familienstatus `protokollverletzung`.
- **`k`:** Kandidaten aus `n` mit bestandenen Richter-Gates auf dem Holdout
  **und** bestandener Gebührenbedingung 2×/4×/8×.

Je Familie (`OF-1`, `OF-2`) müssen drei Bedingungen erfüllt sein: mindestens
10 verschiedene Symbole mit einem Kandidaten aus `k`, `k/n >= 5 %` (ganzzahlig
geprüft) und die untere 95-%-Wilson-Grenze `>= 2,5 %`. Die Wilson-Formel nutzt
unverändert `z = 1,959963984540054` aus der Präregistrierung. Die Familien
werden nicht gepoolt. Ohne Holdout-Zahlen bleiben Quote und Wilson-Grenze leer
(`null`); die Familie ist nicht bestätigt. Der Bericht ist rein beschreibend
und ändert keine Auswahl, keine Schwelle und `order_freigabe` nicht.

## 7. Schattenbuch

**Stand: umgesetzt.** `0018_schattenbuch.sql`,
`0019_schattenbuch_ohne_parameter.sql`, `0020_schattenbuch_bericht.sql` und
`orakel/schattenbuch.py` decken S2 bis S5 ab. S1 (jeder Kandidat) gilt für alle
gespeicherten Pipeline-Urteile und für die Kandidaten des Strategie-Berichts:
Ein Urteil ohne gewählten Parameter erhält einen Eintrag `ohne_parameter`; ein
Berichtskandidat hat keine Validierung und wird über seine Daten- und
Logikbasis einmal geführt (Abschnitt 7.4).

### 7.1 Einfrierzeitpunkt

Parameter, Strategieversion und Datenfingerabdruck werden **im Moment des
Urteils** gespeichert. Spätere Änderungen am Research-Raster ändern den
Schattenkandidaten nicht. Es werden nur Kerzen verwendet, deren Zeitstempel
**nach** dem Urteilszeitpunkt liegt; eine rückwirkende Befüllung ist unzulässig.

### 7.2 Auswertung

- Mindestens **25 Schatten-Trades** oder **sechs Monate** ab dem Urteil,
  je nachdem, was zuerst erreicht ist.
- Kennzahlen: Shadow-Profit-Factor, Trefferquote, maximaler Drawdown und
  Nettorendite. Der Vergleichsbenchmark ist Kaufen und Halten im selben
  Zeitraum.
- **Falschnegativrate:** Anteil der abgelehnten Kandidaten, die vorwärts
  gleichzeitig `Profit Factor >= 1,15`, mindestens 25 Trades und eine positive
  Nettorendite gegenüber dem Benchmark erreichen.

### 7.3 Abnahmekriterien

**S1 — Jeder Kandidat.** Jede bewertete Strategie erhält einen eingefrorenen
Schatteneintrag, unabhängig vom Urteil.

**S2 — Keine Order.** Schatten-Trades werden nie gebucht, nie an das Risiko
gegeben und nie in `trades` oder `entscheide` geschrieben.

**S3 — Vorab definierte Metriken.** Schwelle, Mindesttrades, Fenster und
Benchmark stehen vor dem ersten Schatten-Trade fest.

**S4 — Auswertbarkeit.** Nach dem Fenster ist die Falschnegativrate ohne
nachträgliche Parameterwahl berechenbar.

**S5 — Kein Look-Ahead.** Kein Schatten-Trade verwendet eine Kerze, die zum
Zeitpunkt seiner Entscheidung noch nicht abgeschlossen war.

### 7.4 Umsetzung (Stand: umgesetzt)

- Einfrieren: `pipeline.lauf` ruft nach dem Speichern jeder Validierung
  `schattenbuch.friere_ein` auf. Es entsteht ein Eintrag je gespeicherter
  Validierung oder eine vorhandene Berichtszeile wird verknüpft, auch bei
  abgelehntem Urteil. Ein Urteil ohne gewählten
  Parameter, etwa «zu wenig Daten», erhält einen Eintrag mit Status
  `ohne_parameter`; er wird nie vorwärts ausgewertet und zählt nicht in die
  Falschnegativrate. Ein Fehler beim Einfrieren bleibt eine Warnung und ändert
  den Handelslauf nicht.
- Bericht: `strategiebericht.erstelle_bericht` ruft
  `schattenbuch.friere_im_bericht` für jeden Kandidaten auf. Der Eintrag hat
  `herkunft = 'bericht'` und `validierung_id = NULL`; es wird keine Validierung
  gespeichert. Ein Kandidat wird über Symbol, Strategie, Datenfingerabdruck,
  Parameter-Hash und Strategieversion identifiziert. Ein zweiter Lauf auf
  derselben Basis erzeugt keinen neuen Eintrag; der erste Einfrierzeitpunkt
  und das erste Urteil bleiben stehen. Trifft später eine
  Pipeline-Validierung auf dieselbe Identität, wird nur die Validierung
  verknüpft, nicht Urteil oder Zeitpunkt geändert; hat der Eintrag schon eine
  Validierung, bleibt der erste Nachweis. Ein Fehler beim Einfrieren
  bleibt eine Warnung und steht im Bericht als `schattenfehler`.
- Auswerten: `python -m orakel schattenbuch [--json]`. Der Befehl rechnet alle
  offenen Kandidaten auf den gespeicherten Kerzen nach `daten_bis` nach. Die
  Signale dürfen Kerzen davor als Aufwärmphase lesen; Trades beginnen erst
  strikt nach dem Urteil (S5).
- Vor jeder Auswertung prüft das Modul die gespeicherte Strategieversion und
  den Fingerabdruck der Kerzen bis `daten_bis`. Weicht eine davon ab, bleibt
  der Kandidat `offen` und es entstehen keine Schatten-Trades: Eine geänderte
  Logik oder Datenbasis würde sonst unter dem alten Nachweis laufen.
- Fenster: `fertig` nach 25 Schatten-Trades oder sechs Monaten Datenfenster ab
  `daten_bis`, je nachdem was zuerst erreicht ist. Der Lauf schneidet die
  Kerzen am 25. Trade beziehungsweise am Sechs-Monats-Ende ab; spätere Kerzen
  ändern die Kennzahlen nicht. Ein fertiger Kandidat wird nicht neu gerechnet
  (S3/S4).
- Falschnegativrate: Anteil der fertigen, abgelehnten Kandidaten mit
  Profit Factor ≥ 1,15, mindestens 25 Trades und positiver Nettorendite gegen
  Kaufen und Halten. Ohne fertige abgelehnte Kandidaten bleibt der Wert leer.
- Grenze: Die Simulation nutzt die aktuellen Kosten- und Risikowerte der
  Konfiguration; der `config_hash` des Auswertelaufs steht in den Kennzahlen.
  Eingefroren sind Parameter, Strategieversion und Datenbasis, nicht die
  Kosten- und Risikowerte.
- Ausserhalb bleiben Ad-hoc-Auswertungen wie
  `scripts/messe_synthetisch.py`: Sie speichern kein Urteil und legen keinen
  Schattenkandidaten an. Der Bericht bleibt bei `schattenbuch.v1`: Status,
  `herkunft` und die Zählungen sind additive Felder. Für die
  Falschnegativrate zählt das beim Einfrieren gespeicherte Urteil. Ein späteres
  Pipeline-Urteil auf derselben Identität ändert es nicht; wurde der Kandidat
  zuerst vom Bericht eingefroren, entscheidet dessen Urteil.

## 8. Paper-Nachweis

### 8.1 Vorab-Registrierung

Vor dem ersten Paper-Trade einer Strategie werden festgelegt:

- **H0:** Erwartung je Trade ist `<= 0`.
- **H1:** Erwartung je Trade ist mindestens der wirtschaftlich relevante
  Mindesteffekt. Der Mindesteffekt wird aus dem Backtest abgeleitet und
  **vor** der Paper-Phase eingefroren.
- **Alpha:** 0,05 einseitig. **Beta:** 0,20.
- **Grenzen:** SPRT-Grenzen, die sich aus Alpha, Beta und Mindesteffekt
  ergeben. Der Nachweis verwendet **SPRT**, keinen Bayes-Faktor; damit ist die
  Entscheidungsregel eindeutig.
- **Mindeststichprobe:** mindestens `min_trades` Paper-Trades (Standard 25)
  **und** eine Beobachtungsdauer von sechs Monaten ab dem ersten Paper-Trade.
  Ein `stop` ist erst zulässig, wenn beide Untergrenzen erreicht sind.

### 8.1.1 SPRT-Regel

Je Paper-Trade wird die gespeicherte Nettorendite `x_i` als Anteil des
Positionswerts festgehalten (dieselbe Skala wie `trades.rendite_pct` im
Backtest). Der Kontostand beim Einstieg wird nicht gespeichert und deshalb
nicht geschätzt. `mu0 = 0`, `mu1 = mindest_effekt`; `sigma` ist die Streuung
der Handelsrenditen aus dem Backtest und wird mit der Registrierung
eingefroren.
Die Log-Likelihood-Ratio nach `n` Trades ist

```text
LLR_n = sum_{i=1..n} ((mu1 - mu0) / sigma^2) * (x_i - (mu0 + mu1) / 2)
A     = ln((1 - beta) / alpha)
B     = ln(beta / (1 - alpha))
```

- `LLR_n >= A`: Grenze A für `H1` erreicht.
- `LLR_n <= B`: Grenze B für `H0` erreicht.
- `stop` wird erst gemeldet, wenn `min_trades` erreicht ist und die
  Sechs-Monats-Frist ab dem ersten Paper-Trade abgelaufen ist. Vorher bleibt der
  Zustand `unklar` (zu wenige Trades) oder `weiter` (Grenze erreicht, Frist
  offen).
- `unklar` gilt ausserdem bei fehlenden Trades, `sigma <= 0` oder nicht
  endlichen Werten.

Testvektor: `alpha = 0,05`, `beta = 0,20`, `mu1 = 0,01`, `sigma = 0,02`
ergibt `A = 2,7726` und `B = -1,5581`. Bei `x_i = 0,02` wächst `LLR` je Trade
um `0,375`; nach acht Trades ist `A` rechnerisch überschritten. Bei `x_i = 0`
sinkt `LLR` je Trade um `0,125`; nach 13 Trades ist `B` rechnerisch
unterschritten. `stop` wird wegen `min_trades = 25` und der Sechs-Monats-Frist
erst danach gemeldet; bis `min_trades` bleibt der Zustand `unklar`, danach bis
zum Fristende `weiter`. Die Zahlen sind auf vier Nachkommastellen gerundet; die
Implementierung rechnet ungerundet.

### 8.2 Abnahmekriterien

**N1 — Registrierung vor dem ersten Trade.** Die Registrierung liegt
zeitlich vor dem ersten Paper-Trade; eine nachträgliche Registrierung ist
ungültig.

**N2 — Gespeicherte Grenzen.** Alpha, Beta, Mindesteffekt, Mindeststichprobe,
`sigma`, Teststatistik `LLR`, Grenzen `A`/`B` und die Entscheidung stehen in
der Datenbank und im Bericht.

**N3 — Nur gespeicherte Trades.** Die Auswertung liest ausschliesslich
gebuchte Paper-Trades; fehlende Daten bleiben leer und werden nicht geschätzt.

**N4 — Drei Zustände.** Der Nachweis kennt `weiter`, `stop` und `unklar`.
`stop` beendet die Phase und nennt die Entscheidung `H0` oder `H1`; `weiter`
verlängert sie bis zur nächsten Grenze oder bis zum Ende der Mindestdauer,
`unklar` verlangt mehr Daten. Vor `min_trades` und vor Ablauf der sechs Monate
ab dem ersten Paper-Trade ist `stop` unzulässig.

**N5 — Keine Nebenwirkung.** Der Nachweis ändert keine Order, keinen Stop,
keine Menge und keine Risikogrenze. Ein `stop` ist eine Aussage über die
Evidenz, kein Handelseingriff.

### 8.3 Umsetzung

- Registrierung: `python -m orakel paper-nachweis --registrieren --strategie
  'name|parameter' --symbol SYMBOL --mindest-effekt 0.002 --sigma 0.01`.
  `mindest-effekt` und `sigma` sind Dezimalanteile der Handelsrendite;
  `min_trades` ist mindestens 25, `alpha` und `beta` sind überschreibbar.
- Auswertung: `python -m orakel paper-nachweis [--json]`. Der Befehl bewertet
  alle Registrierungen und schreibt `llr`, `status`, `entscheidung`,
  `begruendung` und bei `stop` zusätzlich `abgeschlossen_am` in
  `paper_nachweis`. Sonst schreibt er nichts.
- Eine Registrierung wird abgelehnt, wenn für denselben Schlüssel und dasselbe
  Symbol schon ein Nachweis oder schon ein Paper-Trade existiert (N1).
- Die Sechs-Monats-Untergrenze aus Abschnitt 8.1 ist mit
  `0021_paper_nachweis_min_monate.sql` umgesetzt: `min_monate` wird bei der
  Registrierung auf sechs eingefroren, die Frist läuft ab dem ersten
  gespeicherten Paper-Trade (Einstieg), nicht ab der Registrierung. Ein `stop`
  ist erst zulässig, wenn `min_trades` Trades vorliegen und die Frist
  abgelaufen ist. Ist der Registrierungs- oder Einstiegszeitpunkt nicht lesbar,
  bleibt der Nachweis `unklar` und es gibt keinen Stop. Der Bericht nennt
  `frist_ende` und `mindestdauer_erreicht`.

## 9. Experiment- und Evidenzregister

Migration `0023_experimentregister.sql` legt die Tabelle `experimente` an;
`orakel/experimente.py` führt Registrierung und Bericht. Das Register ändert
keine Richter-Regel und keine Paper-Sperre; es schreibt keine Order, keine
Auswahl und keine Risikogrenze und lässt `order_freigabe` unberührt.

### 9.1 Kandidat und Registrierung

Ein Kandidat ist `(symbol, strategie, parameter_hash)`. Der Parameter-Hash ist
derselbe SHA-256 über kanonisch sortierte Parameter wie beim Holdout-Protokoll
(Abschnitt 3.2). Die Registrierung erfolgt mit:

```bash
python -m orakel experiment --registrieren --symbol SYMBOL --strategie NAME \
  --parameter '{"fast":10,"slow":50}' --holdout-budget 1
```

Optional sind `--zeitrahmen` (Standard `M15`), `--titel` und `--hypothese`.
`--parameter` ist ein JSON-Objekt mit einfachen Werten; `--holdout-budget` ist
eine ganze Zahl ab 0. Der Zeitrahmen wird gespeichert und angezeigt, ist aber
nicht Teil der Kandidatenidentität: Holdout- und Paper-Schlüssel tragen keinen
Zeitrahmen, und das Evidenz-Schema bindet diese Stufen an Symbol, Strategie und
Parameter-Hash. Bei der Registrierung werden eingefroren:

- Zeitpunkt `angelegt_am` (lokal mit UTC-Offset),
- normalisierte Parameter, `parameter_hash` und der Paper-Schlüssel
  `name|k=v,k2=v2`,
- Zeitrahmen, Titel und Hypothese,
- die Momentaufnahme **aller** Schlüssel aus `[validierung]` samt
  `gates_hash`: die 15 Pflichtschwellen (`train_anteil`,
  `walk_forward_fenster`, `holdout_anteil`, `min_fold_bars`,
  `min_fold_profitabel`, `min_train_trades`, `min_walk_forward_trades`,
  `min_holdout_trades`, `monte_carlo_laeufe`, `zufallslaeufe`,
  `min_profit_factor`, `min_sharpe`, `max_drawdown_oos_pct`,
  `min_robustheit`, `max_zufall_p`), jeder weitere numerische Schlüssel des
  Abschnitts und die optionale feste Holdout-Grenze `holdout_grenze`
  (Datum `JJJJ-MM-TT`, letzter Entwicklungstag UTC). Fehlt eine Pflichtschwelle
  oder ist ein Wert weder eine endliche Zahl noch eine gültige Holdout-Grenze,
  lehnt die Registrierung ab.
- das Holdout-Budget.

Tabelle `experimente`:

| Spalte | Bedeutung |
|---|---|
| `id` | Primärschlüssel |
| `angelegt_am` | Registrierungszeitpunkt; Bezug für die Vorab-Prüfung |
| `symbol`, `strategie` | Kandidat |
| `parameter` | normalisierte Parameter als JSON |
| `parameter_hash` | SHA-256 der Parameter; Teil des eindeutigen Kandidaten |
| `paper_schluessel` | bestimmter Paper-Schlüssel `name|k=v,k2=v2` |
| `zeitrahmen`, `titel`, `hypothese` | beschreibende Angaben |
| `gates`, `gates_hash` | eingefrorene Gates-Momentaufnahme und ihr Hash |
| `holdout_budget` | erlaubte Holdout-Öffnungen für diesen Kandidaten (>= 0) |

`(symbol, strategie, parameter_hash)` ist eindeutig. SQLite-Trigger verweigern
UPDATE, DELETE und REPLACE auf `experimente` (ein Insert-Trigger sperrt
bestehende ID oder bestehenden Kandidaten, weil REPLACE DELETE-Trigger
umgeht); das Modul kennt keinen Änderungs- oder Löschweg. Eine zweite
Registrierung desselben Kandidaten wird abgelehnt. Die Registrierung schreibt
nur die neue Zeile in `experimente` und verändert keine vorhandene Evidenz.

### 9.2 Vorab-Prüfung, Gates und Holdout-Budget

Der Bericht prüft bei jedem Lauf je Experiment:

- `gates_hash_gueltig`: Der Hash der gespeicherten Gates stimmt mit
  `gates_hash` überein. Abweichung ergibt `gates_beschaedigt`.
- `gates_unveraendert`: Zusätzlich stimmt `gates_hash` mit dem Hash der
  aktuellen Gates aus `[validierung]` überein. Sind die gespeicherten Gates
  unbeschädigt, aber die aktuelle Konfiguration weicht ab (auch durch einen
  neu hinzugekommenen Schlüssel), ergibt das `gates_geaendert`. Bei
  beschädigten Gates bleibt es bei `gates_beschaedigt`; `gates_unveraendert`
  ist dann ebenfalls falsch.
- `holdout_budget_ok`: Die Zahl der Holdout-Öffnungen des Kandidaten ist nicht
  grösser als `holdout_budget`. Überschreitung ergibt
  `holdout_budget_ueberschritten`. Das Budget ist eine Registergrenze und
  sperrt keine Holdout-Öffnung im Richter- oder Protokollpfad; Holdout-Protokoll
  und Richter-Regeln bleiben unverändert.
- `vorab_ok`: Alle passenden Evidenzzeitstempel (`holdout_zugriffe.zeit`,
  `schatten_kandidaten.eingefroren_am`, `paper_nachweis.registriert_am`) sind
  lesbar (mit UTC-Offset) und liegen nicht vor `angelegt_am`. Ein nicht
  lesbarer Zeitstempel ergibt `evidenzzeit_nicht_lesbar`; eine frühere Evidenz
  ergibt `evidenz_vor_registrierung`. Beide Fälle sperren fail-closed.

Der Status ist `gueltig`, wenn keine Gründe vorliegen, sonst `gesperrt`. Die
Gründe stehen als Liste aus `code` und `text` in `pruefung.gruende`. Die
Prüfung blockiert weder den Richter noch den Paper-Takt; sie bewertet allein die
Glaubwürdigkeit der Registrierung.

### 9.3 Verknüpfung und Bericht

Die Verknüpfung erfolgt je Kandidat, nicht global:

- **Holdout-Öffnungen:** alle Zeilen aus `holdout_zugriffe` mit gleichem
  Symbol, gleicher Strategie und gleichem `parameter_hash`, unabhängig vom
  Zweck (`pipeline` oder `bericht`). Jede Öffnung zählt für das Budget.
- **Schattenbuch:** alle Zeilen aus `schatten_kandidaten` mit gleichem
  Symbol, gleicher Strategie und gleichem `parameter_hash`. Die Statuszählung
  umfasst `offen`, `weiter`, `fertig` und `ohne_parameter`.
- **Paper-Nachweis:** Zeilen aus `paper_nachweis` mit gleichem Symbol und
gleicher Strategie, deren `schluessel` dem `paper_schluessel` entspricht oder
  deren Parameter aus dem Schlüssel denselben `parameter_hash` ergeben. Gelesen
  werden `name|k=v,k2=v2` und die ältere Form `name|k=v|k2=v2`; nicht lesbare
  oder abweichende Schlüssel zählen nicht. Die Regeln des Paper-Nachweises
  (insbesondere N1 und die Sechs-Monats-Frist) bleiben unverändert.

`python -m orakel experiment [--json]` gibt je Experiment Gates, Parameter,
Status, `pruefung`, `holdout` (Budget, Öffnungen, Rest, Überschreitung,
Einträge), `schattenbuch` (Kandidaten, Statuszählung, Einträge) und
`paper_nachweis` (Nachweise, Einträge) aus. Die Evidenzeinträge sind auf feste
Felder projiziert, nicht rohe Tabellenzeilen. `nicht_registriert` zählt
Evidenzzeilen ohne passendes Experiment (`holdout_oeffnungen`,
`schatten_kandidaten`, `paper_nachweise`); die Zusammenfassung summiert die
Experimente. Der Bericht schreibt keine Anwendungszeile; beim Öffnen einer
alten Datenbank kann `Facts` wie bei anderen Befehlen ausstehende Migrationen
anwenden.

### 9.4 Abnahme

Die Regeln gelten als eingehalten, wenn `tests/test_experimente.py` belegt:
Registrierung und Duplikatablehnung, unvollständige Eingaben, unveränderliche
Zeile gegen UPDATE, DELETE und REPLACE, erkannte Gate-Änderung (auch neuer
Schlüssel) und -Manipulation, Budgetgrenze und Überschreitung, Vorab-Prüfung
für alle drei Evidenzarten samt unlesbarem Zeitstempel, getrennte Verknüpfung
je Kandidat, unveränderte bestehende Tabellen und `order_freigabe = false`,
CLI/JSON und der Migrationsrückweg mit `0023`.

## 10. Umsetzungsstand und Reihenfolge

| Stufe | Stand | Abhängigkeit |
|---|---|---|
| Prüfpass | umgesetzt mit `0015_evidenz.sql` | keine |
| Holdout-Protokoll | umgesetzt mit `0016_holdout.sql` | Prüfpass (Datenfingerabdruck) |
| Holdout-Bericht | umgesetzt mit `python -m orakel holdout --bericht` (Auswertung aus `holdout_zugriffe` und `validierungen`, keine eigene Tabelle) | Holdout-Protokoll |
| Forschungsregister/Familie | umgesetzt mit `python -m orakel familie` (Auswertung aus `validierungen`, keine eigene Tabelle) | Prüfpass |
| Schattenbuch | umgesetzt mit `0018_schattenbuch.sql`, `0019_schattenbuch_ohne_parameter.sql` und `0020_schattenbuch_bericht.sql`; S1 für Pipeline- und Berichtskandidaten; Simulation nutzt aktuelle Kosten-/Risikowerte | Prüfpass, reale Kerzen |
| Paper-Nachweis | umgesetzt mit `0017_paper_nachweis.sql` und `0021_paper_nachweis_min_monate.sql`; Mindeststichprobe `min_trades` und sechs Monate ab dem ersten Paper-Trade | Prüfpass, Paper-Trades |
| Experiment- und Evidenzregister | umgesetzt mit `0023_experimentregister.sql` und `orakel/experimente.py`; verbindet je Kandidat Holdout-Öffnungen, Schattenbuch und Paper-Nachweis mit vorab eingefrorenen Gates und Holdout-Budget | Prüfpass, Holdout-Protokoll, Schattenbuch, Paper-Nachweis |
| Automatischer Evidenzlauf | umgesetzt im Betriebsjob `evidenz` (`orakel/evidenz_takt.py`); höchstens einmal je `letzter_lauf_id`, im Hintergrund mit Zeit- und Mengenbudget | Prüfpass, Schattenbuch, Paper-Trades |

Die Reihenfolge ist bewusst: Ohne Datenfingerabdruck ist keine der späteren
Stufen an eine konkrete Datenbasis gebunden. Das Holdout-Protokoll folgt
direkt nach dem Prüfpass, weil es dieselbe Zeile und denselben Fingerabdruck
verwendet.

## 11. Prüfbefehle

```bash
python -m pytest -q tests/test_evidenz.py tests/test_evidenz_cli.py tests/test_holdout.py tests/test_paper_nachweis.py tests/test_schattenbuch.py tests/test_familie.py tests/test_evidenz_takt.py tests/test_experimente.py
python -m orakel validierung --pruefen 1 --db DB-PFAD
python -m orakel familie --db DB-PFAD
python -m orakel holdout --bericht --db DB-PFAD
python -m orakel schattenbuch --db DB-PFAD
python -m orakel paper-nachweis --db DB-PFAD
python -m orakel experiment --db DB-PFAD
python -m orakel experiment --json --db DB-PFAD
python scripts/pruefe_doku.py
git diff --check
```

Ein Prüfpass ohne diese Befehle gilt nicht als abgenommen.
