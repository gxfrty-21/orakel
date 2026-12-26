# Entscheidungsvorlage: Schatten-Datenwege für die 44 OF-Kandidaten

**Stand:** 25.12.2026 · **Status:** Entscheidungsvorlage; H1-Bezug geprüft,
Importweg festgelegt, nichts umgesetzt, Datenbank unverändert ·
Paper only, `order_freigabe = false`. Regeln, Holdout-Sperren und
Risikogrenzen bleiben unverändert.

## 1. Ausgangslage

- 44 Kandidaten sind eingefroren (OF-1 24, OF-2 20; 34 Symbole), alle
  `offen`, 0 Trades. Grund: „Für … H1 fehlt eine Datenakte.“
- In `orakel.db` liegen nur M15-Kerzen für EURUSD. Die H1-Dateien unter
  `daten/stufe1/prepared/h1-utc` enden am 11.12.2026 20:00/21:00 UTC
  (`daten_bis` der 44 Kandidaten); eingefroren am 25.12.2026. Für die 34
  Symbole enthalten sie 1.179.773 Zeilen: **474.196 O-pre** (nicht
  übernehmen), **567.627 O-post** und **137.950 N**; das **A-Fenster umfasst
  177.818 Zeilen** (39.868 O-post im A-Fenster + 137.950 N). Die zu
  übernehmende Historie O-post+A hat **705.577 Zeilen**.
- Der eingefrorene Fingerabdruck bindet genau diese O-post+A-Reihe ab
  24.11.2014. Ein Daten-Gate verlangt passende H1-Datenakten.
  `orakel/schattenbuch.py` findet `of1_sweep`/`of2_lvn` derzeit nicht im
  Strategienraster; die eingefrorenen Strategieversionen (`86c8437d…` für
  OF-1, `4eb0b204…` für OF-2) banden den Code vor der RSI-Korrektur vom
  25.12.2026. Seither hasht `strategie_version` das gesamte Strategiemodul neu
  (`of1_sweep` `7d90c655…`, `of2_lvn` `d6db456a…`); die 44 Kandidaten und ihre
  Holdout-Evidenz bleiben historisch, und das Schattenbuch lehnt einen
  Versions-Mismatch ab, bis der Schatten-Datenweg die Historie bewusst
  behandelt.
- Auf den 34 Symbolen gibt es 204 OF-Registerzeilen, davon 44 geöffnet und
  **160 nicht geöffnet**. Neue H1-Kerzen fehlen noch; `datenquelle` in
  `config.toml` ist `synthetisch`.

## 2. Zu entscheiden

- [ ] **Datenweg:** Weg A (Import in `orakel.db`) oder Weg B (getrennter
  Schattenbestand: B1 eigene Tabellen in `orakel.db` oder B2 eigene
  Schatten-Datenbank).
- [x] **Datenquelle und Importweg** für neue H1-Kerzen: festgelegt in
  Abschnitt 4; Start **28.12.2026**.
- [ ] **Begründung/Auflagen** und Verantwortliche.

**Empfehlung:** Weg B1, weil dann die A-Fenster-Kurse der 34 Symbole aus der
allgemeinen Tabelle `kerzen` herausbleiben und die 160 nicht geöffneten
OF-Kandidaten auf denselben Symbolen besser geschützt sind. Weg A nur mit
ausdrücklicher Zustimmung, dass diese Kurse allgemein lesbar werden.

## 3. Vergleich

| Kriterium | Weg A: Import in `orakel.db` | Weg B1: eigene Tabellen in `orakel.db` | Weg B2: eigene Schatten-Datenbank |
|---|---|---|---|
| **Aufwand** | **niedrig bis mittel:** Importfilter ohne O-pre, Ledger, H1-Datenakten, kleine OF-Einbindung, Tests | **mittel bis hoch:** Migration und eigene Tabellen, eigener Lade-/Schreibpfad im Schattenbuch, Daten-Gate-/Fingerabdruck-Abgleich, Tests | **hoch:** zusätzlich zweite Datenbank, Abgleich mit Berichten/Anzeige und Rückbau |
| **Risiko für die Holdout-Sperre** | **mittel:** keine neue Öffnung, `holdout_zugriffe` bleibt 44; aber A-Fenster-Kurse, H1-Datenakten und Importbuchungen sind für alle Leser sichtbar und nutzbar, auch für die 160 ungeöffneten OF-Kandidaten | **niedrig:** A-Fenster bleibt aus `kerzen` und allgemeinen H1-Datenakten heraus; Zugriff nur über den festgelegten Schatten-Leser für die 44 Kandidaten | **niedrig:** wie B1, zusätzlich räumlich getrennt; dafür müssen Berichte und Anzeige zwei Datenbanken zusammenführen |
| **Datenquelle neue H1-Kerzen** | Gleich in allen Wegen: echte neue H1-Kerzen ab 28.12.2026, siehe Abschnitt 4 | gleich | gleich |
| **SQLite-Wahrheit und Bestand** | Einfach: eine bestehende Kette, keine Migration; Rückbau durch Entfernen der H1-Zeilen möglich | Eine Wahrheit bleibt; Schattenkandidaten und Ergebnisse stehen weiter im bestehenden Bestand | Zweite Wahrheit nur für Schattenkerzen; Ergebnisübernahme muss ausdrücklich geregelt werden |
| **Empfehlung** | Nur mit ausdrücklicher Zustimmung | **Bevorzugt** | Nur wenn strikte räumliche Trennung Vorrang vor Einfachheit hat |

## 4. Datenquelle und Importweg für H1 ab 28.12.2026

**Ergebnis der lesenden Prüfung am 25.12.2026:** Die verfügbare und gewählte
Bezugsform ist der direkte Abruf aus dem laufenden MT5-Terminal
(MetaQuotes-Demo, Konto 5060216872, `MetaTrader5` 5.0.6231, laufendes
`terminal64`) über `scripts/mt5_abruf.py`. Der HTTPS-Transport aus
[TRANSPORT-WINDOWS.md](TRANSPORT-WINDOWS.md) ist kein lokaler H1-Bezug: Er
lädt Tagesblöcke per HTTPS an einen Server, nicht in den lokalen
Schattenbestand. Das Repo-Beispiel enthält nur EURUSD/US500 und M15, und H1
ist dort nur bei serverseitigem Richter-Zeitrahmen H1 zulässig (`config.toml`:
`richter_zeitrahmen = "M15"`). Eine lokale Transportkonfiguration wurde nicht
ausgewertet.

- **Symbole:** Alle **34 von 34** Symbolen sind im laufenden Terminal unter
  ihrem exakten Namen ohne Suffix vorhanden und liefern H1-Kerzen: ADBE, ADI,
  AMP, AOS, APPF, CMI, DOV, EVR, FICO, GATX, GGG, HLI, HUBS, ICE, IDXX, JKS,
  KMX, LCII, MLM, MTN, NTRS, PCAR, PM, PNW, RBA, ROK, ROP, SHW, STLD, TDIV,
  TSLA, VOE, XEL, XLC.
- **Stand:** Die jüngsten H1-Kerzen im Terminal tragen Serverzeit
  24.12.2026 19:00 (23 Symbole) bzw. 20:00 (11 Symbole). Kerzen ab 28.12.2026
  gibt es heute (25.12.2026) noch nicht; sie sind ab dem Handelsschluss des
  ersten Handelstags 28.12.2026 abrufbar.
- **Probelauf (ohne DB-Schreiben):** Der Aufruf von `scripts/mt5_abruf.py` für
  ADBE mit `--zeitrahmen H1`, `--von 2026-12-10` und `--bis 2026-12-11`
  schrieb 16 H1-Kerzen in eine temporäre Datei. Nach
  `lade_csv_bloecke(..., server_zeitzone="Europe/Athens")` stimmen alle 16
  Zeilen in Zeitstempel, OHLC und `tick_volume` exakt mit
  `daten/stufe1/prepared/h1-utc/Nasdaq/ADBE.csv.gz` überein.
- **Historie und Bindung:** Die O-post+A-Reihe aus
  `daten/stufe1/prepared/h1-utc` umfasst für die 34 Symbole **705.577 Zeilen**
  (567.627 O-post + 137.950 N) und reproduziert die eingefrorenen
  `daten_fingerabdruck`-Werte aller 44 Kandidaten. **474.196 O-pre-Zeilen**
  bleiben ausgeschlossen.

**Importweg (festgelegt; die Senke folgt der offenen Wegewahl A/B1/B2):**

1. **Altbestand:** O-post+A aus `daten/stufe1/prepared/h1-utc/Nasdaq/` je
   Symbol als gzip-CSV mit den Spalten
   `ts,open,high,low,close,tick_volume,real_volume,spread,session_break` lesen,
   nur Zeilen ab `2014-11-24T00:00:00Z` behalten und auf die Kerzenfelder
   `ts,open,high,low,close,volume` (mit `volume = tick_volume`) abbilden. Kein
   O-pre, keine MT5-Neuexporte für die Historie. Gebucht werden je Symbol
   Datei-SHA-256 (Manifest `ziel_sha256`), Symbol, H1 und Zeilenzahl; die 44
   Fingerabdrücke bleiben gültig.
2. **Neue Kerzen ab 28.12.2026:** Je Handelstag nach US-Börsenschluss für
   jedes der 34 Symbole `scripts/mt5_abruf.py` aufrufen. Beispiel für den
   ersten Tag:

   ```powershell
   .\.venv\Scripts\python.exe scripts\mt5_abruf.py --symbol ADBE --zeitrahmen H1 --von 2026-12-28 --bis 2026-12-28 --ausgabe daten/h1-of-34/2026-12-28
   ```

   Ablagekonvention: je Server-Handelstag ein eigener Ordner unter `daten/`
   (JJJJ-MM-TT) mit den 34 Dateien `<SYMBOL>_H1.csv`; Dateien werden nach der
   Ablage nicht verändert. Verpasste Handelstage werden als eigener
   Tagesabruf nachgeholt.
3. **Normalisierung und Prüfung:** Roh-CSV mit
   `lade_csv_bloecke(..., server_zeitzone="Europe/Athens")` nach UTC
   umrechnen. Beim Import nur Zeilen mit `ts > daten_bis`, UTC-Datum ab
   2026-12-28 und `ts + 1 Stunde <= jetzt (UTC)` übernehmen; damit fallen die
   Kurse vom 14.–24.12.2026, M15-Zeilen, O-pre und eine noch laufende H1-Kerze
   aus. Danach `mit_taktpruefung(..., "H1")` und `pruefe_daten(..., cfg_h1,
   timeframe="H1")`; Ledger-Schlüssel je Datei: SHA-256 der Rohdatei, Symbol,
   `H1` und Quellzeitzone `Europe/Athens` mit Zeilen von/bis. Es entstehen
   keine synthetischen oder erfundenen Kerzen.
4. **Datenakte:** Die H1-Datenakte wird mit `cfg_h1 = cfg.fuer_zeitrahmen("H1")`
   und `richter_zeitrahmen = "H1"` gebaut: `min_kerzen = 300`,
   `mindest_kerzen = 75`, Regeln-Hash `b79ded59…`. Die M15-Basisregeln
   (`min_kerzen = 1200`, `mindest_kerzen = 300`, Regeln-Hash `519cdef5…`) sind
   dafür nicht zulässig. `orakel daten --csv` mit Standard-`config.toml`
   skaliert H1 nicht und baut die Akte mit den Basiszahlen; auch
   `orakel schattenbuch` lädt heute die Basis-Config und würde eine Akte mit
   `b79ded59…` am Daten-Gate ablehnen. Die Schattenauswertung muss bei der
   Umsetzung auf `cfg.fuer_zeitrahmen("H1")` umgestellt werden. Die
   Fingerabdruckprüfung nutzt weiterhin nur die Reihe bis `daten_bis`; neue
   Kerzen danach verändern sie nicht.
5. **Senke (abhängig von Abschnitt 2):**
   - **Weg B1 (empfohlen, noch nicht entschieden):** Ein neu zu bauender
     Schatten-Importer schreibt in eigene Tabellen für Schattenkerzen,
     Importe und Datenakten. Er liest dieselben Tages-CSVs und O-post+A-Dateien
     und prüft dieselben Regeln. Kein Schreiben in `kerzen`, `datenakten` oder
     `datenimporte`; `orakel daten --csv` ist dafür tabu.
   - **Weg A (falls gewählt):** Nach O-post+A-Import in `kerzen` und Ledger
     werden die neuen Tages-CSVs über `orakel daten --csv` mit
     `--zeitrahmen H1` und `--server-zeitzone Europe/Athens` importiert; der
     Importpfad muss die H1-Akte mit `b79ded59…` bauen, was eine Anpassung
     braucht (Standard-`config.toml` genügt nicht). Für die Historie ist wegen
     des gzip-Formats ein eigener Filter nötig.
   - **Weg B2 (falls gewählt):** Derselbe Schatten-Importer wie B1, nur in
     der zweiten Datenbank.

**Start und Fenster:** erste neue Kerzen ab **28.12.2026** (erster Handelstag
nach dem Einfrieren). Das bestehende Schattenbuch nimmt sonst auch Kerzen vom
14.–24.12.2026 an, weil es ab `daten_bis` (11.12.2026) rechnet; das liegt vor
dem Einfrierdatum. Auch das Sechs-Monats-Fenster endet nach aktueller Logik am
11.06.2027, nicht am 25.12.2026. Das wird dokumentiert, nicht still geändert.

## 5. Konkrete nächste Schritte

**Vor der Umsetzung (alle Wege):**

1. Entscheidung aus Abschnitt 2 (Datenweg A/B1/B2) ausfüllen. H1-Bezug und
   Importvorweg sind in Abschnitt 4 festgelegt; der Probelauf ohne Schreiben
   ist erfolgt, die Senke folgt der Entscheidung.
2. Abnahmekriterien festschreiben: 34 Symbole, genau **705.577** historische
   Zeilen (567.627 O-post + 137.950 N; davon 177.818 A-Fenster), **0**
   O-pre-Zeilen (474.196 nicht übernehmen), 44 `holdout_zugriffe`
   unverändert, 0 neue `pruefe_holdout`-Aufrufe, 34 freie H1-Datenakten,
   keine Order.

**Weg A:** Importfilter und Hashbindung bauen; O-post+A in `kerzen` und
Ledger übernehmen; H1-Datenakten mit derselben H1-Skalierung wie die
Auswertung bauen (Basis- und H1-Konfiguration nicht mischen);
`orakel/schattenbuch.py` um `of_strategien` ergänzen und die
Schattenauswertung auf `cfg.fuer_zeitrahmen("H1")` umstellen (heute lädt die
CLI die Basis-Config; Parameter, Gates, Schwellen und Strategiecode bleiben
unverändert) und testen; dann neue H1-Kerzen ab 28.12.2026 über den
festgelegten Importweg importieren, Datenakten erneuern und
`orakel schattenbuch` ausführen.

**Weg B1:** Eigenes Schatten-Schema (Tabellen für Kerzen, Importe,
Datenakten) per Migration festlegen; Schattenbuch nur für die 44 Kandidaten
daran lesen und schreiben; Fingerabdruck- und Qualitätsprüfung mit denselben
Regeln; Schattenauswertung auf `cfg.fuer_zeitrahmen("H1")` umstellen;
OF-Einbindung und Tests ergänzen; danach dieselben neuen H1-Kerzen über den
Schatten-Importer nur in den Schattenbestand importieren. **Weg B2:**
zusätzlich zweite Datenbank, Berichts-/Anzeigepfad und Rückbau regeln.

**In keinem Weg:** Änderungen an `config.toml`, Schwellen, Gates, Fenstern,
Risikogrenzen oder Seite B; neuer Holdout-Aufruf; manuelle Schatten-Trades;
Order oder Broker.
