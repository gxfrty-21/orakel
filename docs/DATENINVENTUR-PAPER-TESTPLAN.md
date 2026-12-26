# Dateninventur Paper-Testplan: Seite A, US500, ES/NQ, Orderflow und Optionen

**Stand:** 22. Dezember 2026

**Status:** Read-only Dateninventur = Schritt 1 aus dem
[Paper-Testplan](PAPER-TESTPLAN-TRADING-VIDEOS.md). Keine PnL-Rechnung, keine
Strategie- oder Holdout-Auswertung, Seite B nicht gelesen, keine Änderung an
Datenbank, Daten, Konfiguration oder Sperren. **Paper only:**
`order_freigabe = false` bleibt unverändert.

**Methode:** Geprüft wurden die gebundenen A-UTC-Artefakte (Manifest,
Qualitätsbericht, Universum, Lauf- und Kandidatenberichte), Dateibestand und
Dateinamen, die Haupt-DB `orakel.db` ausschliesslich per SQLite-URI
`mode=ro` und nur die Tabelle `kerzen`, der Symbolstamm `daten/stufe1/symbols.json`
sowie der lokale US500-Rohbestand read-only (Zeilen zählen, Zeitstempel,
Jahres-/Stundenverteilung, Abstände, SHA-256). Einzelne A-UTC-Dateien wurden
nicht neu gehasht, damit das versiegelte A-Fenster 2024–2026 nicht geöffnet
wird; ihre Hashes sind über Manifest und Qualitätsbericht gebunden.

## 1. Kurzergebnis

| Datenart | Lokal vorhanden | Externe dokumentierte Quelle | Bewertung |
| --- | --- | --- | --- |
| H1-Historie Seite A (A-UTC) | **Ja, gebunden:** 1.206 US-Aktien/ETFs, 36.502.296 H1-Kerzen, Stand 11.12.2026, Laufzeitraum 10.09.2003–11.12.2026; Qualitätsbericht mit 0 Fehlern, aber Warnungen | MetaQuotes-Demo/MT5 ist die Primärquelle; kostenlose Zweitquellen decken den Altbestand nicht | **Nutzbar für neue Familien nur mit Vorabregistrierung und Datenfenster-Entscheidung.** Entwicklung bis 31.12.2023 wurde vom Stufe-1-A-Lauf genutzt; O-pre (13.462.754 Zeilen) bleibt gesperrt; das A-Fenster 2024–2026 (6.018.284 Zeilen) ist nicht als Holdout geöffnet und braucht ein separates Manifest. |
| US500 | **Ja, roh und ungebunden:** H1 `prepared/h1/Indizes/US500.csv.gz` mit 64.417 Zeilen (2012-08-06–2026-12-11), davon 2012–2015 Tagesbalken; zusätzlich US500M H1 (40.352) und US500 M1 (100.000, nur 01.09.–11.12.2026). M15 in älteren Rang-1-Artefakten (CSV/DB, 88.926 Kerzen) und als Phase-4-Evidenz (42.551 Kerzen) | **Dukascopy** M1 US500 ab 2012-06-04 und **HistData** SPX/USD M1 ab 2010-11-14 (laut Projektprüfung dieselbe Serie); restriktive ToS bzw. unklare Lizenz; keine neuen Downloads/Konten in dieser Inventur; älterer Dukascopy-H1-Diagnose-Cache (171 CSVs, ohne US500/ES/NQ) vorhanden | **Kein aktiver V-1-Datensatz.** Roh-H1 ist nicht UTC-gebunden, hat keinen eigenen Qualitätsbericht, beginnt mit Tagesbalken und nutzt MT5-Serverzeit. Vor V-1 eigene Bindung, Qualitätsprüfung und Kalibrierungsprotokoll nötig. |
| ES/NQ-Futures | **Nein.** Keine E-mini-Dateien; `ES` im Nasdaq-Ordner ist die Aktie Eversource Energy, `NQ` existiert nicht | Keine freie lizenzsaubere Quelle dokumentiert; Databento ist wegen Kreditkarte/125 USD-Guthaben ausgeschlossen | **Blockiert.** Kein ES/NQ-Test, kein Ersatz durch US500 oder Aktien-H1. |
| Echte Orderflow-Daten | **Nein.** Keine Aggressor-, Orderbuch-, Footprint- oder Tick-Rohdaten; nur OHLCV, Tick-/Real-Volumen, ein unzuverlässiges Spread-Feld und eine aggregierte Bid/Ask-Spread-Diagnose (7.330.827 Ticks, 64 Tage, JSON; keine Orders) | Keine dokumentierte lizenzsaubere Quelle; Databento ausgeschlossen | **OF-3 blockiert.** Keine Delta-Näherung aus Tick-Volumen oder Kerzenkörper. |
| Options-/GEX-/IV-Daten | **Nein.** Keine lokalen Dateien oder Datenbankbestände | Keine dokumentierte lizenzierte Quelle; Video-Belege sind Anekdoten bzw. Import-Tutorials ohne Rechteklärung | **Parkiert.** Keine GEX-Ersatzrechnung aus Preisen, keine Optionsstrategie. |

## 2. Gebundene Seite-A-H1-Historie (A-UTC)

### 2.1 Bestand, Stand und Hash

| Merkmal | Wert |
| --- | --- |
| Datenbasis | `daten/stufe1/prepared/h1-utc/Nasdaq` (nur Seite A; Seite B nicht gelesen) |
| Umfang | **1.206 gzip-Dateien**, zusammen 557.189.506 Bytes; dazu 1 Manifest-JSON (955.050 Bytes) im Ordner `daten/stufe1/prepared/h1-utc` |
| Kerzen | **36.502.296 H1-Kerzen**; je Symbol 10.281–41.299, Median 31.946 |
| Datenstand | **11.12.2026**; erste Kerze 10.09.2003, jüngste Kerze 11.12.2026 21:00 UTC; Symbolstart 10.09.2003–12.06.2019, Symbolende 13.02.2025 (SILV, veraltet) bis 11.12.2026 |
| Entwicklung / Holdout | **30.484.012** Kerzen bis 31.12.2023 (`dev_n` je Symbol 8.020–35.758, Median 27.037); **6.018.284** Kerzen im A-Fenster 01.01.2024–11.12.2026 (je Symbol 1.518–5.652); dieses Fenster wurde nicht als Holdout geöffnet |
| Datenversion | `utc`; Umrechnung aus MT5-Serverzeit (`Europe/Athens`), Manifest erstellt 19.12.2026; Qualitätsbericht erstellt 19.12.2026; Dateibestand am 22.12.2026 gegengeprüft |
| Profil | `config/stufe1-utc.toml`, SHA-256 `26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3` |

**Bindende Hashes (am 22.12.2026 an den vorhandenen Dateien geprüft):**

| Datei / Bezug | SHA-256 |
| --- | --- |
| `daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json` | `47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65` |
| A-UTC-Ziel gesamt (`ziel.sha256_gesamt`) | `500bf20e3f0c0b8ec5b35dfae34b214ef801c781b18d6fc6521030cb57e13899` |
| A-UTC Nicht-`ts` gesamt (`nicht_ts_sha256_gesamt`) | `7cda8430e73f67e2314bfe85fda8502cc33126651e9ce4293d86ee0541e2fddf` |
| Quellaggregat (`quelle.sha256_gesamt`) | `aca57b795555f3150cd437d30f1b881a3bbb62a4392c0582c991090ba75bdc50` |
| `artifacts/stufe1-pruefung/qualitaet-A-utc.json` | `0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8` |
| `artifacts/stufe1-pruefung/universum-A-utc.json` | `6307e952d1003392aa1ddf0603911fe2f56d375e1eae012ccb4b091d2c1c8d13` |
| `artifacts/stufe1-pruefung/kandidaten-A-utc.json` | `8ceae296326c5a3dc23fa19513f4f1e14b3d2f6900b99836a7b81e01e760da42` |
| Kandidaten-Kanonik-Hash | `b4425bc688ad61d939face07ba4151168a83803642ca9de884e0a35874389d4a` |
| `artifacts/stufe1-pruefung/lauf-A-utc.json` | `9aab56cc8b68a69e4a6487d6a9a836ae7efef12bc2af3a748a042268e898ee00` |
| `artifacts/stufe1-pruefung/paare-A-utc.json` | `e79807fc7ac5c475b123f6467993360b9ae6dd8bc94205d37baf1282dee7975a` |

Alle 1.206 im Manifest gelisteten Dateien sind vorhanden. Das Manifest bindet
je Datei Ziel-SHA-256, Nicht-`ts`-SHA-256 und Zeilen; der Qualitätsbericht
bestätigt diese Bindungen und die Invarianten. Die einzelnen gzip-Dateien
wurden in dieser Inventur nicht neu gelesen und gehasht.

### 2.2 Segmente, Entwicklung und offene Sperre

| Segment | Zeitraum (Label) | Zeilen | Status | Nutzung |
| --- | --- | ---: | --- | --- |
| O-pre | 10.09.2003–vor 24.11.2014 | 13.462.754 in 1.039 Dateien | `UNVERIFIED`, `gesperrt_bis_freigabe` | Für UTC-empfindliche Nutzung gesperrt; Zeitbasis-Annahme EET-normalisiert nicht bestätigt |
| O-post | 24.11.2014–vor 03.09.2024 | 18.369.332 | `SERVERREGEL_BESTAETIGT_ARCHIVRASTER_STARR`, Nutzung `erlaubt_nach_abnahme_mit_flag` | Nur mit Flag; umfasst Entwicklung und einen Teil des A-Fensters 2024 |
| N | ab 03.09.2024 | 4.670.210 | `BESTAETIGT`, `erlaubt_nach_abnahme` | Vollständig im A-Fenster 2024–2026, für Strategien nicht geöffnet |

**Folge für neue Familien:** O-pre liegt vollständig vor 2024 und damit im
Entwicklungsteil. Nach Abzug der gesperrten O-pre-Zeilen bleiben
**17.021.258 Entwicklungszeilen** (alle O-post, mit Flag). Der gesamte
N-Abschnitt (4.670.210 Zeilen) liegt ab 03.09.2024 im A-Fenster 2024–2026;
zusammen mit 1.348.074 O-post-Zeilen ab 2024 sind das die 6.018.284 Zeilen
des A-Fensters. Dieses Fenster ist nicht als Holdout geöffnet, enthält aber die
systemische Lücke 08/2025 und die Spread-Ausreißer. Eine Nutzung als
versiegelter Holdout neuer Familien braucht ein separates Manifest und einen
eigenen Hash; Seite B bleibt unberührt.

### 2.3 Qualität, Lücken und Einschränkungen

Quelle: `artifacts/stufe1-pruefung/qualitaet-A-utc.json`,
`artifacts/stufe1-pruefung/datenqualitaet-A.md` und
`artifacts/stufe1-pruefung/herkunft-mt5-A.md`.

- **Prüfergebnis:** 1.206 von 1.206 Symbolen bestanden, **0 Fehler**,
  1.206 mit Warnungen, 1.990 Warnungen gesamt: Lücken 1.206, Sprünge 624,
  Jahreslücken 148, veraltet 12. `freigegeben=true` ist nur das Qualitätsgate,
  keine Paper- oder Order-Freigabe.
- **Kurssprünge:** 2.276 Einzelereignisse über 25 % in 624 Symbolen; Ursachen
  nicht gegen eine unabhängige Quelle bestätigt, daher `UNKNOWN / UNVERIFIED`.
- **Jahreslücken:** 148 Reihen mit insgesamt 751 fehlenden Kalenderjahren in 156
  Lückenläufen; keine Lückenfüllung, keine Korrektur.
- **Veraltete Reihen:** 12 Reihen waren am Prüfzeitpunkt 12.12.2026 älter als
  24 h (28–15.988 h); die älteste endet am 13.02.2025 (SILV). Ursache
  `UNKNOWN / UNVERIFIED`.
- **Systemische Lücke 01.–13.08.2025:** 1.200 Reihen enden am 01.08.2025 und
  beginnen am 13.08.2025; zwei weitere erst am 14.08.2025. Die Lücke liegt im
  A-Fenster 2024–2026 (nicht in der Entwicklung bis 2023). Herkunft ist die
  MetaQuotes-Demo-Serverhistorie; die Ursache bleibt `UNKNOWN / UNVERIFIED`.
- **Altsegment vor 03.09.2024:** 31.832.086 Zeilen (87,2 %) mit `spread=0`;
  fehlende Spread-Information ist kein Nachweis sauberer Spreads. In
  2024–2026 haben 652.505 Zeilen einen Spread über 5 % des Kurses (1.183
  Symbole, davon 1.040 über 100 %); das Feld ist ohne Klärung keine
  verlässliche Kosten-/Liquiditätsgrösse.
- **Zeitbasis:** Die UTC-Umrechnung ist für O-post/N manifestgebunden; O-pre
  bleibt Annahme und gesperrt. Keine automatische Korrektur oder Ergänzung.

### 2.4 Bereits erfolgter A-Lauf und Haupt-DB

- **Stufe-1-A-Lauf:** Abgeschlossen am 20.12.2026 auf der gebundenen
  A-UTC-Datenversion: 9.648 Paare (1.206 Symbole × 8 Strategien), davon
  **758 Kandidaten** und 8.890 abgelehnt; Kandidaten verteilen sich auf
  466 Symbole. Die Entwicklung bis 31.12.2023 ist damit für diese acht
  Strategien genutzt. `holdout_geoeffnet=false`, `seite_b_geoeffnet=false`,
  `holdout_preise_an_richter=false`. Neue Familien brauchen eine eigene
  Vorabregistrierung und Mehrfachtest-Regel; sie dürfen weder den alten
  8-Symbol-Holdout noch Seite B verwenden.
- **Haupt-DB `orakel.db` read-only:** In `kerzen` liegt ausschliesslich
  `EURUSD` / `M15` mit 98.409 Kerzen von 2023-01-02 05:00 UTC bis
  2026-12-17 13:15 UTC. **Keine H1-Kerzen, kein US500**; die H1-Historie liegt
  nur in den Dateibeständen.
- **M1:** 12.249 M1-Dateien (Nasdaq 12.083, Forex 126, Indizes 26, Metalle 14);
  alle 466 Kandidatensymbole des A-Laufs haben M1, 4 Aktien-/ETF-Reihen fehlen
  (`BRK-A`, `OST`, `PC`, `RZRA`). M1 ist nicht Teil des A-Strategielaufs und
  keine Tick-/Orderflow-Quelle.

## 3. US500

### 3.1 Lokaler Bestand (Rohdaten, ausserhalb A-UTC)

| Datei | Kerzen | Zeitraum | Grösse / SHA-256 | Hinweis |
| --- | ---: | --- | --- | --- |
| `daten/stufe1/prepared/h1/Indizes/US500.csv.gz` | **64.417** | 2012-08-06 00:00 bis 2026-12-11 12:00 (Label `Z`) | 935.505 Bytes; `38ca5c011f1875a3a47bb61cad2ceb30939395b0f88dce27406e04583a8aade7` | Roh-H1, 3.673 Handelstage; **2012–2015 nur 105–259 Zeilen/Jahr als Tagesbalken um 00:00**, ab 25.01.2016 stündlich; 754 Abstände >24 h, 1 >7 Tage, Maximum 1.324 h; 55.520 Zeilen mit Spread ungleich 0; kein Qualitätsbericht, kein UTC-Manifest |
| `daten/stufe1/prepared/h1/Indizes/US500M.csv.gz` | 40.352 | 2019-12-17 12:00 bis 2026-12-11 23:00 | 611.243 Bytes; `14560e241e8557c568a6e77635a707824a1f1d4c47e8a77613e224ce48eb4a9e` | eigener Broker-Index `US500M` („S&P 500mini“, `trade_mode=-1`), nicht mit US500 gleichsetzen |
| `daten/stufe1/prepared/m1/Indizes/US500.csv.gz` | 100.000 | 2026-09-01 10:03 bis 2026-12-11 22:59 | 1.059.967 Bytes; `da27b5e3e800ca15c13a52d54d95a5a64e9982f7d630a4138fadfc4ae435d7b8` | M1-Rohbestand, Terminalgrenze 100.000 Balken; zu kurz für die V-1-Mindesthistorie |

Der Roh-H1-Bestand stammt aus dem Stufe-1-Abendlauf mit
`scripts/mt5_stufe1.py` (MetaQuotes-Demo, Konto `5060216872`, 11.–13.12.2026;
siehe `daten/stufe1/ABENDLAUF.md`). Die Zeitstempel sind unveränderte
MT5-Serverzeit und werden als UTC-Label geführt; Sonntage und flache
Füllkerzen werden bei der Aufbereitung entfernt, eine UTC-Umrechnung wie bei
A-UTC findet nicht statt. Der Ordner `daten/stufe1/prepared/h1` enthält
13.143 Rohdateien (Nasdaq 12.977, Forex 126, Indizes 26, Metalle 14) und ist
kein Teil der gebundenen A-UTC-Datenversion. Der Symbolstamm
`daten/stufe1/symbols.json` führt `US500` als Index (`Indizes`, Beschreibung
„US SPX 500 Index“, `trade_mode=-1`).

Der isolierte Phase-4-Pfadtest vom 21.12.2026 belegt zusätzlich 42.551
US500-M15-Kerzen (2024-12-31 22:00 bis 2026-12-21 05:45 UTC) in einer
temporären DB; diese DB liegt nicht mehr als Datei im Projekt vor, nur der
Evidenzbericht `artifacts/stufe1-pruefung/phase4-e2e-2026-12-21/18_db_und_ablage.json`.
M15 ist kein H1 und kein ES-Ersatz.

### 3.3 Weitere lokale Alt-/Nebenbestände (nicht Datenbasis)

Diese Bestände wurden read-only auf Existenz, Zeilen und `kerzen`-Metadaten
geprüft; Ergebnis- oder Evidenztabellen der zugehörigen DBs wurden nicht
gelesen. Sie sind **nicht** Teil der A-UTC-Bindung und nicht als Datenbasis
für neue Familien freigegeben.

| Bestand | Inhalt | Einordnung |
| --- | --- | --- |
| `artifacts/rang1-h1/csv/US500_H1.csv` und `artifacts/rang1-h1/orakel-nachweis.db` | 63.430 US500-H1-Kerzen; CSV 02.01.2015 00:00 bis 10.12.2026 20:00 (Serverzeit-Format), DB-Zeitstempel 01.01.2015 22:00 bis 10.12.2026 18:00 (+00:00) | Älterer, ungebundener Rang-1-Nebenbestand; kein Manifest, kein Qualitätsbericht, Zeitbasis/Aufbereitung nicht verifiziert |
| `artifacts/rang1/csv/US500_M15.csv` und `artifacts/rang1/orakel-nachweis.db` | 88.926 US500-M15-Kerzen; DB 02.01.2023 23:00 bis 10.12.2026 17:00 UTC | Älterer Rang-1-Nebenbestand; M15, kein H1 |
| `artifacts/rang1-h1/us500_spread.json` | Aggregierte Spread-Diagnose aus 7.330.827 MetaQuotes-Demo-Bid/Ask-Ticks (keine Orders), 64 Tage 2026-09-14–2026-12-10; Median rund 0,65 bps | Keine Roh-Tick-Dateien und keine Orderflow-Datenbasis; nur Diagnose |
| `artifacts/fremddaten/dukascopy/h1` | 171 H1-CSV, 109.197.500 Bytes; älterer Diagnose-Cache vom 10.12.2026 | Ohne US500, ES/NQ oder Orderflow; kein Bestandteil der Datenbasis |

### 3.2 Dokumentierte externe Quellen (nicht geladen, nicht getestet)

Quelle: `docs/DATENQUELLEN-KOSTENLOS.md` (Stand 21.12.2026) und der dort
zitierte Fremddaten-Prüfbericht vom 10.12.2026.

| Quelle | Abdeckung | Qualität / Grenzen | Lizenz / Status |
| --- | --- | --- | --- |
| **Dukascopy** (Historical Data Feed) | US500 M1 ab **2012-06-04** (gemessen 10.12.2026) | Gegen MT5 im Median 0,94 bps, p95 4,10 bps; 6,8 % flache Werktagsbars (längste Folge 300 min); Sonntage mit flachen Bars gefüllt; UTC | ToS restriktiv: nur privat/nicht kommerziell, keine Weitergabe, kein Datenbankaufbau, automatisierte Abrufe nur mit schriftlicher Zustimmung; **in dieser Inventur kein neuer Download/kein Konto**; älterer H1-Diagnose-Cache (ohne US500) vorhanden |
| **HistData.com** | SPX/USD M1 ab **2010-11-14** | Im Überlappungszeitraum mit Dukascopy identisch (0,00 bps Median), also keine unabhängige Zweitquelle; Zeitstempel EST ohne Sommerzeit (UTC−5) | Keine klare Redistributionslizenz, vorsichtig als restriktiv behandeln; **kein Download** |

Der lokale US500-Roh-H1-Bestand und die externen M1-Quellen sind weder
miteinander abgeglichen noch als Datenbasis gebunden. Der ältere
Dukascopy-Diagnose-Cache enthält keinen US500; die US500-Prüfung vom 10.12.2026
war ein separater Diagnoseabruf ohne dauerhafte Übernahme in die Datenbasis. Für V-1 gilt: US500-H1
ist nach Kerzenzahl ausreichend lang (ab 2016 rund 63.000 Stundenbalken), aber
Zeitbasis, Datenqualität, Tagesbalken 2012–2015, Look-ahead-freie
Segmentierung und ein versiegeltes Kalibrierungsfenster sind vorab zu klären.
Die vorhandene M1-Reihe (01.09.–11.12.2026) und die M15-Evidenz reichen für
die Vorgabe (mindestens 2.000 H1-Kerzen Entwicklung und 600 H1-Kerzen
versiegeltes Fenster) nicht.

## 4. ES/NQ-Futures

- **Lokal nicht vorhanden:** Keine E-mini-S&P-500- oder E-mini-Nasdaq-100-Datei,
  kein Futures-Kontrakt im Symbolstamm. `daten/stufe1/prepared/h1/Nasdaq/ES.csv.gz`
  ist die Aktie **Eversource Energy** (`Nasdaq\Stock\ES`, `trade_mode=4`), kein
  ES-Future; ein NQ-Symbol oder eine NQ-Datei existiert nicht. Die Haupt-DB
  enthält nur EURUSD M15; der Phase-4-Pfadtest nur US500 M15. Der Roh-H1-Ordner
  enthält u. a. `USTEC` und `USTECH100M` (Index-CFDs), aber keine ES/NQ-Futures
  und keinen dokumentierten ES/NQ-Vergleich; auch die geprüften Rang-1- und
  Dukascopy-Nebenbestände enthalten keine ES/NQ-Futures.
- **Dokumentierte Quelle:** In `docs/DATENQUELLEN-KOSTENLOS.md` ist keine freie,
  lizenzsaubere ES/NQ-Futures-Quelle belegt. Databento ist als Futures-/Tick-
  Quelle gelistet, aber wegen Kreditkarte und 125 USD-Guthaben ausgeschlossen.
  Es wurden keine Konten angelegt und keine Daten geladen.
- **Folge:** ES/NQ-Tests bleiben blockiert. US500-Index-CFDs oder Aktien-H1
  sind kein ES/NQ-Ersatz; ein Futures-Kostenmodell ist ohne Daten nicht
  aufstellbar.

## 5. Echte Orderflow-Daten

- **Lokal nicht vorhanden:** Die Suche in `daten`, in den Nebenbeständen und
  in der Haupt-DB fand keine Aggressor-, Footprint-, Orderbuch-, Depth- oder
  Tick-Trade-Rohdaten. Vorhanden sind OHLCV, `tick_volume`, `real_volume` und
  in den Rohdateien `spread`/`session_break`; `spread` ist vor 03.09.2024
  durchgehend 0 und ab 2024 teilweise unplausibel (Abschnitt 2.3). Zusätzlich
  existiert die aggregierte Bid/Ask-Spread-Diagnose `artifacts/rang1-h1/us500_spread.json`
  (7.330.827 Ticks aus 64 Tagen, keine Orders, keine Roh-Tick-Dateien); sie ist
  keine Orderflow-Datenbasis. Im DB-/Paper-Pfad ist ein Spread-Feld nicht
  garantiert; die A-UTC-Dateien liefern keine Aggressor-Seite. M1-Kerzen sind
  ebenfalls keine Trades mit Käufer-/Verkäufer-Kennzeichnung.
- **Dokumentierte Quelle:** Keine lizenzsaubere Quelle mit Zeitstempel-Trades
  und Aggressor-Seite oder Bid/Ask-Footprint belegt; Databento ist
  ausgeschlossen (Abschnitt 4). Die Video-Belege zu Delta/Absorption sind
  Anekdoten ohne Datenlizenz.
- **Folge:** OF-3 bleibt blockiert. Für OF-1/OF-2 sind nur OHLCV-basierte
  Level-/Volumenregeln auf Seite A testbar; der optionale Spread-Filter bleibt
  aus, solange kein belastbares Spread-Feld gebunden ist. Keine Aussage
  „Delta“ oder „Absorption“ aus Tick-Volumen ableiten.

## 6. Options-, GEX- und IV-Daten

- **Lokal nicht vorhanden:** Keine Optionsdaten (Open Interest, Volumen,
  Strike, Verfall, Zeitstempel), keine GEX-/IV-Wall-Reihen und keine
  entsprechenden Datenbanktabellen.
- **Dokumentierte Quelle:** Keine lizenzierte historische Optionsquelle
  dokumentiert. Die Video-Belege (`YNWuWvpDp`, `DhGuTVbpjSb`, `Db8tRm1P2bn`,
  `DhDuE6QtbtY`) liefern Anekdoten, einen Turnierplatz oder einen Importweg
  ohne Datenlizenz und ohne prüfbare Regel.
- **Folge:** GEX/IV Walls bleiben parkiert. Keine Ersatzrechnung aus Preisen,
  keine Optionsstrategie und kein Look-ahead auf Handelstag `t`.

## 7. Folgen für die nächsten Schritte

1. **Datenfenster für neue Familien festlegen:** Seite A Entwicklung bis
   31.12.2023 ist durch den Stufe-1-A-Lauf genutzt; neue Familien brauchen
   eine eigene Vorabregistrierung. Vor dem ersten Lauf ist schriftlich zu
   entscheiden, ob nur der freie O-post-Entwicklungsteil (17.021.258 Zeilen)
   genutzt wird oder ob O-pre (13.462.754 Zeilen) freigegeben wird. Das
   A-Fenster 2024–2026 (6.018.284 Zeilen) darf nur mit separatem Manifest und
   eigener Versiegelung als Holdout neuer Familien dienen; Seite B bleibt zu.
2. **OF-1/OF-2:** Auf Seite A mit OHLCV und Tick-Volumen testbar, sofern
   Datenfenster, Symbole, Regeln, Kosten und Mehrfachtest-Regel vorab gebunden
   sind. Der Spread-Filter bleibt inaktiv; die bekannten Alt-, Lücken- und
   Sprungbefunde sind vorab zu berücksichtigen.
3. **V-1/V-2:** Der lokale US500-Roh-H1-Bestand ist ein Kandidat, aber noch
   keine gebundene Datenbasis. Vor einem Lauf sind ein eigener Prüfplan,
   Qualitätsprüfung (inklusive der Tagesbalken 2012–2015 und der Zeitbasis),
   ein Kalibrierungsfenster und ein Hash nötig. Alternativ bleibt V-1
   verschoben, bis eine geprüfte Quelle vorliegt; die Fenster werden nicht
   verkürzt.
4. **OF-3 und GEX/Options:** Bleiben blockiert, bis eine lizenzierte Quelle
   mit Zeitstempeln und klarer Nutzungserlaubnis dokumentiert und gebunden
   ist. Keine Konten, Downloads oder Zahlungen ohne ausdrückliche Freigabe.
5. **Sperren:** `order_freigabe = false`, `takt_aktiv = false`, Holdout und
   Seite B bleiben unverändert.

## 8. Quellen und Prüfgrenzen

**Verwendete Quellen:** `docs/PAPER-TESTPLAN-TRADING-VIDEOS.md`,
`docs/STUFE1-A-UTC-LOADER.md`, `docs/STUFE1-A-UTC-UMRECHNUNG.md`,
`docs/DATENQUELLEN-KOSTENLOS.md`, `daten/stufe1/ABENDLAUF.md`,
`scripts/mt5_stufe1.py`, `daten/stufe1/symbols.json`,
`config/stufe1-utc.toml`, `daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json`,
`artifacts/stufe1-pruefung/qualitaet-A-utc.json`,
`artifacts/stufe1-pruefung/universum-A-utc.json`,
`artifacts/stufe1-pruefung/kandidaten-A-utc.json`,
`artifacts/stufe1-pruefung/lauf-A-utc.json`,
`artifacts/stufe1-pruefung/paare-A-utc.json`,
`artifacts/stufe1-pruefung/datenqualitaet-A.md`,
`artifacts/stufe1-pruefung/herkunft-mt5-A.md`,
`artifacts/stufe1-pruefung/phasenstatus-2026-12-21.md`,
`artifacts/stufe1-pruefung/mt5-m1-nachtrag.md`,
`artifacts/stufe1-pruefung/phase4-e2e-2026-12-21/18_db_und_ablage.json`,
`artifacts/rang1-h1/csv/US500_H1.csv`, `artifacts/rang1-h1/orakel-nachweis.db`,
`artifacts/rang1-h1/us500_spread.json`, `artifacts/rang1/csv/US500_M15.csv`,
`artifacts/rang1/orakel-nachweis.db`, `artifacts/fremddaten/dukascopy/h1`,
`daten/stufe1/prepared/h1/Indizes/US500.csv.gz`,
`daten/stufe1/prepared/h1/Indizes/US500M.csv.gz`,
`daten/stufe1/prepared/m1/Indizes/US500.csv.gz` und `orakel.db`.

**Nicht geprüft / Grenzen:** Keine PnL- oder Strategierechnung, keine
Holdout-Öffnung, kein Lesen von Seite B, keine Änderung an Daten, DB,
Konfiguration oder Sperren. Die A-UTC-Einzeldateien wurden nicht neu gehasht;
die Rohdateien für US500 wurden nur deskriptiv gelesen, nicht mit
`pruefe_daten` zertifiziert. Die Rang-1-DBs wurden nur read-only auf die
`kerzen`-Zeilen für US500 geprüft; ihre Ergebnis- und Evidenztabellen wurden
nicht gelesen. Externe Quellen wurden in dieser Inventur nicht neu abgerufen
und nicht getestet. Die Haupt-DB wurde nur read-only auf `kerzen` geprüft; die
temporäre Phase-4-DB liegt nicht mehr als Datei im Projekt vor.
