# Kostenlose Datenquellen für Stunden- und Minutendaten

**Stand:** 2026-12-21
**Status:** Rechercheergebnis; nur öffentliche Dokumentation, Preis- und
Lizenzseiten gelesen. Keine Konten angelegt, keine API-Schlüssel beantragt,
keine Downloads gestartet, nichts bezahlt. Keine Änderung an Daten,
Konfiguration, Sperren oder Bewertungen. Paper-Sperre aktiv
(`order_freigabe=false`, `takt_aktiv=false`).

**Bezug:** `config.toml`, `docs/MT5-ORDERPFAD.md`, `docs/TRANSPORT-WINDOWS.md`
sowie lokale, nicht versionierte (gitignorierte) Berichte:
`artifacts/stufe1-pruefung/herkunft-mt5-A.md`,
`artifacts/stufe1-pruefung/serverzeit-dst-A.md`,
`artifacts/stufe1-pruefung/datenqualitaet-A.md` und der Fremddaten-Prüfbericht
vom 2026-12-10. Diese Artefakte gehören nicht zum Repository-Inhalt und sind
in einem frischen Klon nicht vorhanden.

## 1. Kurzfazit

**Keine kostenlose Quelle ersetzt die MetaTrader-Daten oder füllt die beiden
Lücken vollständig.** Die Hauptlast liegt bei US-Aktien und -ETFs (1.206
Nasdaq-Reihen der Stufe-1-A-Datenbasis). Für sie gibt es kostenlos entweder
nur CFD-Kurse mit deutlich späterem Beginn, nur einen kleinen IEX-Teilmarkt
oder nur ein rollierendes Zwei-Jahres-Fenster. Für den Altbestand vor dem
03.09.2024 (87,2 % der A-H1-Zeilen) gibt es keine kostenlose Quelle, die
US-Aktien und -ETFs bis 2003 zurück abdeckt.

**Kurzempfehlung:**

1. **MetaTrader bleibt die Primärquelle.** Keine Quelle wird als Ersatz für
   den gebundenen A-Datensatz oder als automatische Lückenfüllung verwendet.
   Ein Quellenwechsel erzeugt einen neuen Datenfingerabdruck und wäre eine
   eigene Aufgabe mit Tests und Doku.
2. **Für unabhängige Stichproben bei Forex, Indizes und Metallen** sind
   **Dukascopy** (erste Wahl) und **HistData** (Ausweichweg für EURUSD) am
   besten geeignet. Beide reichen bei EURUSD bis 2000/2003 und bei
   Index-CFDs bis 2010/2012 zurück. **Die Nutzungsbedingungen von Dukascopy
   sind restriktiv:** privat, nicht kommerziell, keine Weitergabe, kein
   Datenbankaufbau; automatisierte Abrufe/Scraper sind ohne vorherige
   schriftliche Zustimmung untersagt. Der im Projekt getestete öffentliche
   Feed über `dukascopy-node` brauchte kein Konto; ob er mit diesen
   Bedingungen vereinbar ist, muss vor einer Nutzung geklärt werden. Für
   **HistData** ist die Lizenz unklar (kein separates Lizenzdokument); auch
   dort keine Weitergabe oder kommerzielle Nutzung annehmen.
3. **Für die Lücke 04.–12.08.2025 bei US-Aktien/ETFs** kommt am ehesten eine
   **gezielte Stichprobe** mit wenigen Symbolen in Frage: Dukascopy-CFDs ohne
   Konto über den öffentlichen Feed oder die offiziellen Free-Tarife von
   Twelve Data, Tiingo (IEX) oder Alpaca (IEX) – jeweils nur mit Konto und
   API-Schlüssel und nur für den eigenen, nicht kommerziellen Gebrauch. Die
   Lücke wird damit geprüft, nicht automatisch geschlossen.
4. **Für den Altbestand vor dem 03.09.2024** gibt es für US-Aktien/ETFs
   kostenlos keine Lösung. Die Klärung bleibt bei MetaQuotes/ dem Broker
   (Zeitbasis, Lücke, Spread). Für Forex, Indizes und Metalle lassen sich
   ältere Stichproben mit Dukascopy/HistData gegenprüfen.

## 2. Ausgangslage im Projekt

| Punkt | Stand |
|---|---|
| Instrumente der Stufe-1-A-Datenbasis | 1.206 US-Aktien und -ETFs (743 Aktien, 463 ETFs, Klasse Nasdaq) in `daten/stufe1/prepared/h1-utc/Nasdaq/` |
| Instrumente im Projekt-Symbolstamm | 13.134 Symbole: 12.968 Nasdaq, 126 Forex, 26 Indizes, 14 Metalle |
| A-H1-Zeilen | 36.502.296 Kerzen; 0 Qualitätsfehler bei 1.206 Prüfungen |
| M1-Bestand | 12.249 M1-Dateien; alle 466 Kandidatensymbole vorhanden; 4 Aktien-/ETF-Reihen offen (`BRK-A, OST, PC, RZRA`) |
| Altsegment vor 03.09.2024 | 31.832.086 der 36.502.296 A-H1-Zeilen (87,2 %); Zeitbasis `UNVERIFIED`; in diesem Segment ist `spread=0` |
| Systemische Lücke | 04.–12.08.2025: 1.200 A-Reihen Standardlücke 01.08.→13.08., 2 Reihen bis 14.08.; EURUSD im selben Zeitraum vollständig; Herkunft Serverhistorie belegt, Ursache `UNKNOWN/UNVERIFIED` |
| Sperren | Holdout und Seite B versiegelt; keine automatische Korrektur oder Lückenfüllung; Paper-Sperre aktiv |

Die Lücke 04.–12.08.2025 liegt im Holdout-Kalenderfenster. Eine fremde Quelle
kann sie nur prüfen oder – nach ausdrücklicher Freigabe und neuem Prüfpass –
als separaten Datensatz ergänzen. Sie darf nicht unbemerkt die gebundenen
A-Dateien verändern.

## 3. Quellenübersicht

Alle Angaben sind aus offiziellen Seiten, Preislisten und Dokumentationen
oder aus dem genannten Prüfbericht entnommen. „Kostenlos ohne Karte“ bedeutet:
In der Free-Tier-Beschreibung wird keine Kreditkarte verlangt; beim Anlegen
eines Kontos können die Anbieter dennoch Angaben verlangen. Das wurde nicht
getestet. Die Tarife können sich ändern.

### 3.1 API-Anbieter mit kostenlosem Einstieg

| Quelle | Instrumente | Zeitspanne / Historie | Kerzen | Lizenz / Nutzungsgrenze | Kostenlos ohne Karte | Anmeldung / Key | Eignung als Ersatz oder Ergänzung |
|---|---|---|---|---|---|---|---|
| **Twelve Data Basic** | US-Aktien und -ETFs, Forex, Krypto; Commodities/Metalle erst ab Grow; Indizes in den geprüften Free-Unterlagen nicht belegt; Basic umfasst 3 Märkte | US-Aktien 1-Minuten-Daten ab 10.02.2020; US-Intraday laut Marktseite ab 2022, symbolabhängig; Forex-Intraday ab 20.09.2019; max. 5.000 Punkte je Anfrage | M1, M5, M15, M30, H1 u. a. | Nur persönlich/intern, Basic nicht kommerziell, keine Weitergabe/Anzeige für Dritte ohne Zusatzlizenz | Ja, laut Preisseite ohne Karte | Konto und API-Key nötig; 8 Credits/Min., 800/Tag | **Ergänzung per Stichprobe** für US-Aktien/ETFs 2024/2025 und Forex; zu jung für 2003–2019; Indizes/Metalle nicht im Free-Tarif |
| **Tiingo Starter** | US-Aktien, ETFs, Fonds (IEX-Feed); Forex/Metalle laut Produktseite vorhanden, Intraday-Abdeckung nicht geprüft | IEX-Intraday für US-Aktien ab August 2017; EOD über 30 Jahre; FX-Intraday laut Produktseite ca. ab 2020 (Beta) | Intraday u. a. 1 min/5 min per REST; genaue 1-min-Verfügbarkeit symbolweise prüfen | Nur interne Nutzung (`Internal Use Only`); Weitergabe nur mit Redistributionslizenz | Ja, $0-Tarif; Karte nicht genannt | Konto und Token; 50 Anfragen/Stunde, 1.000/Tag, 500 Symbole/Monat, 1 GB/Monat | **Ergänzung per Stichprobe** für US-Aktien/ETFs in beiden Fenstern (seit 2017), aber nur IEX-Teilmarkt; kein Ersatz für den MT5-Vollbestand |
| **Alpaca Basic** | US-Aktien und -ETFs; Indizes nur kostenpflichtig | Historie seit 2016 | 1Min bis 60Min u. a. | Persönlich, nicht kommerziell, keine Weitergabe/Redistribution | Ja, $0-Tarif; Karte nicht genannt | Konto und API-Key/Secret; 200 historische Calls/Min. | **Ergänzung per Stichprobe** für US-Aktien/ETFs in beiden Fenstern; Free-Feed nur IEX (ca. 2,5 % des US-Volumens) mit möglichen Minutenlücken |
| **Massive (früher Polygon.io) Basic** | Getrennte Abos: US-Aktien/ETFs; Currencies inkl. Gold/Silber als FX-Paare; Indices | Aktien und Currencies: rollierende 2 Jahre. Indizes Basic: Historie ab 14.02.2023, aber SPX, DJI, RUT und VIX kostenpflichtig | Minuten-Aggregate und EOD | Nur persönlich/nicht kommerziell; keine Weitergabe oder Anzeige für Dritte ohne Commercial License | Ja, je Anlageklasse eigener $0-Tarif; Karte nicht genannt | Konto und API-Key; Stocks Basic 5 Calls/Min. | **Nur kurzfristige Ergänzung**: Im Dezember 2026 ist August 2025 noch im Zwei-Jahres-Fenster, Anfang September 2024 nicht mehr; kein Altbestand, keine großen Indizes |
| **Alpha Vantage Free** | Aktien/ETFs, Forex, Commodities; Indizes nur täglich/wöchentlich/monatlich | Intraday-Intervalle 1–60 min und 25+ Jahre Historie nur mit Premium | Intraday nur kostenpflichtig | Persönlich/nicht kommerziell | Free-Key: 25 Anfragen/Tag; Intraday nur Premium | API-Key nötig | **Nicht geeignet** ohne Bezahlung: keine Intraday-Historie im Free-Tarif |
| **Finnhub Free** | Aktien und Forex; Candles nur Premium | Stock- und Forex-Candles ausdrücklich Premium | Keine historischen OHLC-Kerzen im Free-Tarif | Nur persönlich, keine Weitergabe | Ja, 60 Calls/Min. | API-Key nötig | **Nicht geeignet** für kostenlose Intraday-Historie |
| **EODHD Free** | Aktien, ETFs, Forex u. a.; Intraday nur bezahlt | Free nur EOD des letzten Jahres; bezahlt US-1-min ab 2004, US-5-min/H1 ab 10.2020, FX-Intraday ab 2009; Demo-Key nur für wenige Testsymbole | Intraday nicht im Free-Tarif | Nur eigener Bedarf, keine Weitergabe | Free 20 Calls/Tag, ohne Karte | API-Key nötig | **Nicht geeignet** mit eigenem Free-Key; Demo-Key nur für wenige Symbole (z. B. AAPL.US, VTI.US, EURUSD.FOREX) als Einzelprobe denkbar, nicht als Quelle |
| **Marketstack Free** | Aktien, ETFs u. a. | Nur EOD, 1 Jahr | Kein Intraday | Nur nicht kommerziell | 100 Anfragen/Monat; Karte nicht genannt | API-Key nötig; IEX-Intraday erst im Basic-Tarif für 9,99 $/Monat | **Nicht geeignet** ohne Bezahlung |
| **Financial Modeling Prep Free** | Aktien, ETFs, Indizes, Forex, Commodities | Free nur EOD; Intraday ab Premium (49 $/Monat), 1 min ab Ultimate (99 $/Monat) | Intraday nur kostenpflichtig | Nur persönlich/nicht kommerziell | 250 Calls/Tag; Karte nicht genannt | API-Key nötig | **Nicht geeignet** ohne Bezahlung |
| **Nasdaq Data Link** | Makro- und Premium-Marktdaten; kein allgemein freies Intraday-OHLC-Paket für Aktien/FX/Metalle gefunden | Premium-/Vertriebsprodukte; freie Datensätze überwiegend andere Themen | Nicht belegt für Intraday | Interne Nutzung, Weitergabe nur per Vertrag | API-Nutzung frei, aber Datensätze teils Premium | Konto/API-Key für höhere Limits | **Nicht geeignet** für die beiden Lücken |
| **Databento** | US-Aktien/ETFs, Futures (u. a. Metalle, Indizes) | US-Aktien ab 2018; Tick/1s/1m/1h | Tick bis H1 | Weitergabe nur in höheren Plänen; nutzungsbasierte Abrechnung | **Nein**: 125 $ Startguthaben, **Kreditkarte beim Signup erforderlich** | Konto/API-Key, Zahlungsdaten | **Ausgeschlossen** nach Projektregeln (kein Geld, keine Karte) |

### 3.2 Dateiquellen, inoffizielle Quellen und Broker

| Quelle | Instrumente | Zeitspanne / Historie | Kerzen | Lizenz / Nutzungsgrenze | Kostenlos ohne Karte | Konto / Key | Eignung als Ersatz oder Ergänzung |
|---|---|---|---|---|---|---|---|
| **Dukascopy** (Historical Data Feed, `dukascopy-node`) | FX, Metalle, Indizes, Rohstoffe, US-Aktien/ETF-CFDs (laut Instrumentenliste 546 Aktien- und 60 ETF-CFDs) | Offizielle Seiten nennen kein allgemeines Startdatum; im Projekt am 2026-12-10 gemessen: EURUSD M1 ab 2003-06-02, US500 M1 ab 2012-06-04; bei US-Aktien-CFDs laut Instrumentenliste meist ab 2015–2017 (symbolabhängig) | Tick und M1; M5/M15/H1 daraus aggregiert | Nur persönlich/nicht kommerziell, nicht übertragbar, keine Weitergabe, kein Datenbankaufbau; automatisierte Abrufe/Scraper ohne vorherige schriftliche Zustimmung untersagt; Broker-CFD-Kurse, kein konsolidierter US-Tape | Ja; offizieller Web-Export verlangt Demo-Login; der getestete Weg über `dukascopy-node` brauchte kein Konto, die ToS sind aber vorher zu klären | Kein Key im getesteten öffentlichen Feed; offizieller Export mit Demo-Login | **Beste Ergänzung für Stichproben** bei FX/Indizes/Metallen und einigen US-Aktien/ETFs; deckt 04.–12.08.2025 grundsätzlich ab (nicht getestet); kein Ersatz, kein Altbestand vor ca. 2015 bei US-Aktien; bekannte Schwächen: flache Phasen und Sonntagsfüllung; automatisierte Nutzung nur nach rechtlicher Klärung |
| **HistData.com** | 66 FX-Paare, Gold/Silber, WTI/Brent, ca. 10 Index-CFDs (u. a. SPX/USD); **keine US-Aktien/ETFs** | Im Projekt am 2026-12-10 gemessen: EURUSD M1 ab 2000-05-30, SPX/USD ab 2010-11-14; Jahresdateien 2024 und 2025 samt August 2025 verfügbar; Datei für November 2026 endete am 13.11. | Nur Tick und M1; H1 selbst aggregieren | Keine klare Redistributionslizenz; FAQ nennt keine Weitergabe-/Kommerzlizenz, keine Gewährleistung; vorsichtig als restriktiv behandeln | Ja, Web-Download ohne Konto, ohne Key, ohne Karte; FTP optional kostenpflichtig | Kein Konto/Key für normalen Download | **Ausweichweg für EURUSD und Index-CFDs**; für US500 ist die Serie laut Projektprüfung identisch mit Dukascopy, also keine unabhängige Zweitquelle; Zeitstempel EST ohne Sommerzeit (UTC−5) |
| **Yahoo Finance / yfinance** | Aktien, ETFs, Indizes, Forex, Futures/Metalle über Yahoo-Symbole | Keine offizielle API; laut yfinance: Intraday nur ca. 60 Tage (M1 ca. 30 Tage, H1 ca. 730 Tage); Tagesdaten weit zurück | M1 bis H1, aber stark begrenzt | Yahoo-ToS verbieten automatisierte Sammlung ohne ausdrückliche Erlaubnis; Redistribution untersagt | Kein Key/Konto/Karte, aber **keine rechtssichere Nutzung** | Kein offizieller Key; inoffiziell | **Nicht geeignet**: M1 für August 2025 und vor September 2024 nicht erreichbar, H1 nur rollierend und inoffiziell |
| **Stooq** | US-Aktien/ETFs, Welt-Indizes, FX, Rohstoffe | Bulk-Downloads Daily, Hourly, 5 min; konkrete Rückreichweite nicht dokumentiert; kein M1; Betrieb wird zum 01.01.2027 eingestellt | Daily, Hourly, 5 min | Nur persönlicher Gebrauch, kommerzielle Nutzung verboten, Weitergabe nur mit Zustimmung | Ja, kein Key für Bulk; Einzel-CSV teils mit CAPTCHA/Key | Kein Konto erkennbar | **Nicht geeignet** für neue Vorhaben: kein M1, rollierend, Einstellung angekündigt |
| **TrueFX** | 16+ Major-FX-Paare, Metalle laut allgemeiner Marktseite erwähnt | Kein Start-/Endzeitraum dokumentiert; ohne Login nicht prüfbar | Tick (Top-of-Book) | Nur interne Nutzung; Weitergabe von Preisen verboten | Ja, aber Registrierung nötig | Konto/Login erforderlich | **Nicht geprüft/nicht empfohlen**: Konto nötig, Zeitraum unklar, kein Ersatz für US-Aktien |
| **FXCM** | 20 FX-Paare in öffentlichen Beispieldaten; kontobasierte API für weitere Instrumente | Öffentliche GitHub-Beispiele nur 2017–2020; APIs mit Demo-/Live-Konto, Historienumfang nicht belastbar aktuell verifiziert | M1/H1/D1 in Beispielen; API u. a. m1, m5, m15, H1 | Kontobasierte Nutzung; öffentliche Beispiele nur alte Jahre | Öffentliche Daten ja, aber veraltet; API nur mit Konto | Konto/Token für API | **Nicht geeignet** für 2024/2025 aus öffentlichen Beständen |
| **OANDA API v20 (Demo)** | FX und CFDs je nach OANDA-Entität; genaue Index-/Metallabdeckung nicht geprüft | Developer-Doku nennt Historie bis 2005; max. 5.000 Kerzen je Anfrage | S5, M1, M5, M15, H1 bis Monat | API-Lizenz auf eigenen Handels-/Zugriffszweck begrenzt, keine freie Weitergabe | Demo-Konto/Token nötig; Kreditkarte nicht genannt | Konto und Personal Access Token | **Nur nach Kontoentscheidung** als mögliche FX-/Metall-Zweitquelle; nicht getestet, kein Ersatz für US-Aktien |
| **FirstRate Data** | US-Aktien und ETFs, große Historie | Vollhistorie M1/M5/M30/H1 ab 2000; kostenloses Sample nur zwei Wochen | M1 bis H1 | Kommerzielle Lizenz nur bezahlt; keine Rohdaten-Weitergabe | **Nein**: nur kurzes Sample, keine gesuchten Fenster | Kein Konto für Sample | **Keine Gratislösung**; Vollarchiv wäre bezahlpflichtig und damit ausgeschlossen |
| **Kaggle / GitHub** | Einzelne Aktien (z. B. SPY 1m 2008–2021, AAPL 1m 2006–2024) | Nur einzelne Ticker, keine flächendeckende Historie; kein August 2025 | Meist M1 | Uploader-Lizenz (CC0/MIT) ersetzt keine Börsen-/Datenlizenz; Herkunft/Provenienz meist unklar | Ja | Kein Key | **Nicht für Produktion oder Weitergabe**; allenfalls einzelne Stichproben mit Vorsicht, kein Ersatz |
| **Google Finance / Investing.com** | Nur Website/Sheets, kein öffentliches API | Google Sheets nur Daily/Weekly; Investing.com kein langlebiges Intraday-Archiv und Scraping verboten | Keine nutzbare Historie | Automatisierte Extraktion verboten bzw. nicht vorgesehen | Ja, aber nicht nutzbar | Kein API | **Nicht geeignet** |

### 3.3 Im Projekt bereits gemessene Qualität (Dukascopy/HistData, 2026-12-10)

Der gitignorierte Prüfbericht vom 2026-12-10 hat Dukascopy und HistData an
November-2026-Daten mit MT5 verglichen:

- **EURUSD:** Dukascopy-M1 ab 2003-06-02, HistData-M1 ab 2000-05-30;
  Abweichung Dukascopy/MT5 im Median 0,09 bps, p95 0,27 bps; HistData/MT5
  Median 0,09 bps, p95 0,27 bps.
- **US500:** Dukascopy-M1 ab 2012-06-04, HistData SPX/USD ab 2010-11-14;
  Dukascopy/MT5 Median 0,94 bps, p95 4,10 bps, 6,8 % flache Werktagsbars
  (längste Folge 300 Minuten), Sonntage mit flachen Bars gefüllt; HistData
  SPX/USD und Dukascopy sind im Überlappungszeitraum dieselbe Serie
  (0,00 bps Median), also keine unabhängige Zweitquelle.
- **Zeitzone:** Dukascopy liefert UTC; HistData liefert EST ohne
  Sommerzeit (ganzjährig UTC−5).
- **Nutzung:** Dukascopy nur privat/nicht kommerziell, keine Weitergabe;
  HistData ohne klares Lizenzdokument. Filtern von Sonntagen und flachen
  Füllkerzen wäre vor jeder Nutzung nötig.

## 4. Bewertung der beiden offenen Datenfragen

### 4.1 Lücke 04.–12.08.2025

Die Lücke betrifft die Nasdaq-Aktien und -ETFs: 1.200 A-Reihen enden am
01.08.2025 und beginnen wieder am 13.08.2025, zwei Reihen erst am 14.08.2025.
EURUSD ist im selben Zeitraum vollständig. Die Ursache ist
`UNKNOWN/UNVERIFIED`; die Lücke liegt im Holdout-Kalenderfenster.

| Kandidat für eine Prüfung | Deckt August 2025 grundsätzlich ab? | Hürde | Ehrliche Einschätzung |
|---|---|---|---|
| Dukascopy (US-Aktien-/ETF-CFDs) | Ja, soweit Symbol vorhanden und Historie reicht (bei US-CFDs meist 2015–2017 beginnend; August 2025 liegt darin) | ToS restriktiv (keine automatisierten Abrufe/Scraper, kein Datenbankaufbau, privat/nicht kommerziell); keine Börsenaktien, sondern CFD-Kurse; kein Test der konkreten Tage | **Zuerst für eine kleine Stichprobe geeignet**, wenn die Nutzung als private Forschung akzeptiert und die ToS-Frage geklärt ist; kein automatischer Lückenfüller |
| Twelve Data Basic | Ja, US-Aktien 1-min ab 2020, Intraday ab 2022; August 2025 liegt im Bereich | Konto/API-Key nötig, 800 Credits/Tag, max. 5.000 Punkte je Anfrage; individuelles Startdatum prüfen | **Gezielte Stichprobe** weniger Symbole plausibel; ohne Konto nicht nutzbar |
| Tiingo Starter (IEX) | Ja, IEX-Intraday seit August 2017 | Konto/Token, 500 Symbole/Monat, 1.000 Anfragen/Tag, 1 GB/Monat; nur IEX-Teilmarkt | **Gezielte Stichprobe** möglich; Lücken wegen IEX-Feed möglich, keine konsolidierten Kurse |
| Alpaca Basic (IEX) | Ja, Historie seit 2016 | Konto/API-Key, Free-Feed nur IEX (ca. 2,5 % Volumen) | **Gezielte Stichprobe** möglich; nur IEX, lückenanfällig |
| Massive Basic | Ja, im Dezember 2026 liegt August 2025 noch im rollierenden Zwei-Jahres-Fenster | Konto/API-Key, 5 Calls/Min.; Anfang September 2024 ist bereits herausgefallen | **Nur kurzfristig** für August 2025 brauchbar; kein Altbestand |
| Yahoo Finance / yfinance | Nein | M1 nur ca. 30 Tage, H1 rollierend; ToS | **Nicht geeignet** |
| Alpha Vantage, Finnhub, EODHD, Marketstack, FMP, Nasdaq Data Link | Nein (Intraday kostenpflichtig oder nicht vorhanden) | Bezahlung nötig bzw. kein Intraday | **Ausgeschlossen** |

**Ergebnis:** Es gibt **keine kostenlose Quelle ohne Anmeldung oder API-Schlüssel**,
die für die US-Aktien/ETFs die Lücke 04.–12.08.2025 breit und
lizenzsauber abdeckt. Eine **gezielte Stichprobe** mit wenigen Symbolen ist
mit Dukascopy (ohne Konto) oder mit Twelve Data, Tiingo oder Alpaca (jeweils
kostenloses Konto und Key, keine Karte genannt) möglich. Getestet wurde
diese Lücke nicht; die tatsächliche Tagesvollständigkeit im August 2025 ist
offen. Eine Stichprobe würde die Ursache nicht klären, wohl aber zeigen, ob
die Kurse an diesen Tagen bei einem unabhängigen Anbieter vorhanden sind.
Die verbindliche Klärung bleibt die Support-Anfrage an MetaQuotes/den Broker
(`datenfragen-anfrage.md`).

### 4.2 Altsegment vor 03.09.2024 (87,2 % der A-H1-Zeilen)

Das Altsegment umfasst 31.832.086 der 36.502.296 A-H1-Zeilen. Es ist
`UNVERIFIED`, weil die Zeitbasis vor dem 03.09.2024 unklar ist und `spread`
durchgehend 0 ist. Die A-H1-Reihen sind US-Aktien/ETFs; Forex, Indizes und
Metalle sind nicht Teil dieser A-H1-Dateien, sondern Teil des übrigen
Projekts und des Transports.

| Anlageklasse | Kostenlose Abdeckung vor 03.09.2024 | Eignung |
|---|---|---|
| US-Aktien/ETFs (87,2 % der A-H1-Zeilen) | Keine Quelle reicht bis 2003 zurück. Alpaca ab 2016; Dukascopy-CFDs bei US-Aktien meist ab 2015–2017 (symbolabhängig); Tiingo IEX ab August 2017; Twelve Data 1-min ab 10.02.2020 bzw. US-Intraday ab 2022; Massive Free nur rollierend 2 Jahre | **Kein kostenloser Ersatz und keine vollständige Prüfung möglich.** 2003–2014 (und für viele Symbole bis 2017/2020) sind kostenlos nicht abgedeckt. Kostenpflichtige Archive (Massive Advanced, EODHD, FirstRate) sind nach Projektregeln ausgeschlossen |
| Forex (126 Symbole im Symbolstamm) | Dukascopy EURUSD ab 2003-06-02, HistData EURUSD ab 2000-05-30; weitere Paare symbolweise prüfen | **Für Stichproben geeignet**, um Zeitbasis- und Qualitätsfragen unabhängig zu prüfen; kein Ersatz für MT5-Historie |
| Indizes (26) | Dukascopy US500 ab 2012-06-04; HistData SPX/USD ab 2010-11-14 (aber mit Dukascopy identisch) | **Für Stichproben ab 2010/2012 geeignet**; davor keine kostenlose Deckung; US500 weicht systematisch von MT5 ab und hat flache Phasen |
| Metalle (14) | Dukascopy XAU/USD laut Instrumentenseite ab 05.05.2003; HistData Gold/Silber-Dateien vorhanden | **Für Stichproben geeignet**; ToS und Datenqualität vorher prüfen |

**Ergebnis:** Für die 87,2 % Altbestand der US-Aktien/ETFs gibt es **keine
kostenlose Quelle**, die eine belastbare Prüfung bis 2003 oder auch nur bis
2014 erlaubt. Eine kostenlose Zweitquelle kann hier nur frühestens ab
ca. 2015/2017 einzelne Symbole abdecken (Dukascopy-CFDs, Alpaca, Tiingo).
Die Zeitbasis-Frage lässt sich ohnehin nicht durch einen zweiten Feed
„beweisen“, sondern nur durch eine schriftliche Serverzeit-Auskunft von
MetaQuotes/ dem Broker oder durch klar dokumentierte historische
Tick-Zeitstempel. Für Forex, Indizes und Metalle sind Dukascopy und
HistData als Stichprobenquelle geeignet.

### 4.3 Weitere Projektbefunde

- **Kurssprünge/Jahreslücken/Stale:** 2.276 Sprünge in 624 Symbolen, 148
  Reihen mit fehlenden Kalenderjahren, 12 veraltete Reihen sind nicht gegen
  eine unabhängige Quelle geprüft. Kostenlose Zweitquellen mit anderem Feed
  (IEX, CFD) können einzelne Fälle sichtbar machen, aber keine
  vollständige Corporate-Action-Prüfung liefern.
- **Spread-Feld:** Vor dem 03.09.2024 immer 0, danach teils physikalisch
  unmögliche Werte. Externe Quellen liefern andere Spread-/Kostenmodelle und
  sind kein Ersatz für das MT5-Spread-Feld.
- **Datenversion:** Ein Wechsel oder eine Ergänzung der Datenquelle erzeugt
  einen neuen Datenfingerabdruck. Die bestehenden A-UTC-Artefakte, das
  Manifest und der Level-Reentry-Bericht bleiben unverändert; Holdout und
  Seite B bleiben bis zur Klärung und Freigabe versiegelt.

## 5. Empfehlung in Kürze

1. **Keine Datenquelle austauschen und keine Lücke automatisch füllen.**
   MetaQuotes/MT5 bleibt die Primärquelle; die offenen Datenfragen werden
   über den Broker-Support geklärt.
2. **Dukascopy als erste Stichprobenquelle** für Forex, Indizes und Metalle
   sowie für einzelne US-Aktien-CFDs nutzen, **nur wenn die Nutzung als
   private, nicht kommerzielle Forschung akzeptiert und die ToS-Frage
   geklärt ist**; die ToS untersagen automatisierte Abrufe/Scraper und
   Datenbankaufbau ohne vorherige schriftliche Zustimmung. Keine Weitergabe,
   kein Massendownload, Sonntage und flache Füllkerzen filtern, UTC beachten.
3. **HistData für EURUSD** als Ausweichweg und zur Gegenprobe der
   Zeitstempel (EST ohne Sommerzeit beachten); für US500 bringt HistData
   keinen Zusatznutzen, weil die Serie mit Dukascopy identisch ist.
4. **Lücke 04.–12.08.2025:** Zuerst eine kleine Stichprobe mit wenigen
   US-Aktien/ETFs planen, z. B. Dukascopy-CFDs ohne Konto oder – nach
   Entscheidung von Gianluca – Twelve Data Basic, Tiingo Starter oder
   Alpaca Basic mit kostenlosem Konto und API-Key. Das ist eine Prüfung der
   Lücke, keine Lückenfüllung. Massive Basic nur kurzfristig für August
   2025, nicht für September 2024 oder älter.
5. **Altbestand vor 03.09.2024:** Für US-Aktien/ETFs gibt es kostenlos
   keine Lösung; keine Zeit oder Mühe in eine kostenlose Vollabdeckung
   investieren. Für Forex/Indizes/Metalle sind Dukascopy/HistData die
   einzigen geprüften Quellen mit Tiefe bis 2000/2003 – nur als Stichprobe.
6. **Keine kostenpflichtigen Dienste, keine Kreditkarte, keine Konten ohne
   ausdrückliche Freigabe.** Die Recherche hat keine Konten angelegt und
   keine Daten heruntergeladen.

## 6. Was Gianluca entscheiden muss

| Entscheidung | Optionen | Auswirkung |
|---|---|---|
| Dürfen für Stichproben kostenlose Konten/API-Keys angelegt werden? | Nein (nur Dukascopy ohne Konto) / Ja, nur Twelve Data, Tiingo, Alpaca oder Massive Basic | Ohne Konto bleiben für US-Aktien/ETFs nur Dukascopy-CFDs als öffentliche Stichprobe; mit Konto sind mehrere unabhängige Feeds möglich |
| Ist Dukascopy unter den restriktiven ToS (privat, nicht kommerziell, keine Weitergabe, keine automatisierten Abrufe/Scraper, kein Datenbankaufbau) als Stichprobenquelle akzeptiert und rechtlich geklärt? | Ja / Nein | Betrifft alle nicht-US-Aktien-Stichproben und die US-CFD-Stichprobe; ohne Klärung bleibt nur die Broker-Auskunft |
| Sollen Stichproben nur der Diagnose dienen oder später als separater Datensatz ergänzt werden? | Nur Diagnose / spätere Ergänzung mit neuem Prüfpass | Eine Ergänzung wäre eine eigene Aufgabe; die gebundenen A-UTC-Dateien und der Holdout bleiben bis dahin unberührt |
| Bleibt die Klärung der Serverzeitbasis und der Lücke beim MetaQuotes-/Broker-Support? | Ja (empfohlen) / zusätzlich kostenlose Stichproben | Der Support kann die Zeitbasis und die Ursache der Lücke verbindlich beantworten; Stichproben können nur Hinweise liefern |

## 7. Quellen

**Offizielle Anbieter- und Preisseiten (gelesen am 2026-12-21):**

- Twelve Data: <https://twelvedata.com/pricing>, <https://twelvedata.com/docs/market-data>,
  <https://twelvedata.com/terms>, <https://support.twelvedata.com/en/articles/5656039-how-to-get-historical-prices>,
  <https://support.twelvedata.com/en/articles/9935903-us-stock-market-data>
- Tiingo: <https://www.tiingo.com/pricing>, <https://www.tiingo.com/documentation/iex>,
  <https://www.tiingo.com/products/iex-api>, <https://www.tiingo.com/tos>
- Alpaca: <https://docs.alpaca.markets/docs/about-market-data-api>,
  <https://docs.alpaca.markets/reference/stockbars>,
  <https://docs.alpaca.markets/us/docs/historical-stock-data-1>,
  <https://files.alpaca.markets/disclosures/library/Alpaca+-+Market+Data+-+Master+Services+Agreement.pdf>,
  <https://forum.alpaca.markets/t/missing-minute-data-for-several-stocks/13223>
- Massive (Polygon.io): <https://massive.com/pricing>,
  <https://massive.com/knowledge-base/article/how-much-historical-stock-data-does-massive-have>,
  <https://massive.com/knowledge-base/article/are-all-indices-available-through-the-basic-subscription-tier>,
  <https://massive.com/legal/market-data-terms-of-service>,
  <https://massive.com/knowledge-base/article/why-are-there-missing-aggregates-in-massives-data>
- Alpha Vantage: <https://www.alphavantage.co/documentation>,
  <https://www.alphavantage.co/support/api_key>,
  <https://www.alphavantage.co/terms_of_service>
- Finnhub: <https://finnhub.io/pricing>, <https://finnhub.io/docs/api/rate-limit>,
  <https://api.finnhub.io/docs/api/forex-candles>, <https://www.finnhub.io/terms-of-service>
- EODHD: <https://eodhd.com/financial-apis/quick-start-with-our-financial-data-apis>,
  <https://eodhd.com/financial-apis/intraday-historical-data-api>,
  <https://eodhd.com/help/plans>, <https://eodhd.com/help/personal-use>
- Marketstack: <https://marketstack.com/pricing>, <https://marketstack.com/documentation_v2>
- Financial Modeling Prep: <https://site.financialmodelingprep.com/pricing-plans>,
  <https://site.financialmodelingprep.com/developer/docs/stable/intraday-1-min>,
  <https://site.financialmodelingprep.com/terms-of-service>
- Nasdaq Data Link: <https://help.data.nasdaq.com/article/730-how-much-does-api-usage-cost>,
  <https://docs.data.nasdaq.com/docs/getting-started>, <https://data.nasdaq.com/terms>,
  <https://docs.data.nasdaq.com/docs/rate-limits>
- Databento: <https://databento.com/docs/faqs/usage-pricing-and-data-credits>,
  <https://databento.com/stocks>, <https://databento.com/pricing>,
  <https://databento.com/signup/payment>, <https://databento.com/catalog/us-equities>
- Dukascopy: <https://www.dukascopy.com/trading-tools/widgets/quotes/historical_data_feed>,
  <https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/>,
  <https://www.dukascopy.com/swiss/english/cfd/cfd-corporate-actions>,
  <https://www.dukascopy-node.app/instruments/us>, <https://www.dukascopy-node.app/instrument/aaplususd>,
  <https://www.dukascopy-node.app/instrument/spyususd>, <https://www.dukascopy-node.app/instrument/xauusd>
- HistData: <https://www.histdata.com/f-a-q/>,
  <https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/eurusd>,
  <https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/xauusd/2025>
- Yahoo Finance/yfinance: <https://github.com/ranaroussi/yfinance>,
  <https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html>,
  <https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html>,
  <https://help.yahoo.com/kb/finance/SLN2310.html>
- Stooq: <https://stooq.com/db/h>
- TrueFX: <https://www.truefx.com/truefx-historical-downloads>,
  <https://www.truefx.com/truefx-terms-and-conditions>
- FXCM: <https://github.com/fxcm/MarketData>,
  <https://apiwiki.fxcorporate.com/api/RestAPI/Socket%20REST%20API%20Specs.pdf>
- OANDA: <https://developer.oanda.com/rest-live-v20/introduction/>,
  <https://developer.oanda.com/rest-live-v20/instrument-df/>,
  <https://help.oanda.com/us/en/faqs/api-user-guide.htm>
- FirstRate Data: <https://firstratedata.com/stock-data>,
  <https://firstratedata.com/free-intraday-data>, <https://firstratedata.com/about/license>
- Übrige: <https://www.kaggle.com/datasets/gratefuldata/intraday-stock-data-1-min-sp-500-200821>,
  <https://www.kaggle.com/datasets/deltatrup/aapl-1-minute-historical-stock-data-2006-2024>,
  <https://support.google.com/docs/answer/3093281>,
  <https://cdn.investing.com/about-us/terms_and_conditions.html>

**Projektinterne Belege (lokal, gitignoriert, nicht versioniert):**

- `artifacts/stufe1-pruefung/herkunft-mt5-A.md`, `serverzeit-dst-A.md`,
  `datenqualitaet-A.md`, `datenfragen-anfrage.md`
- `artifacts/fremddaten/fremddaten-bericht.md` (Stand 2026-12-10)

## 8. Grenzen dieser Recherche

- Es wurden keine Konten angelegt, keine API-Schlüssel beantragt, keine
  Testabrufe gemacht und keine Dateien heruntergeladen. Aussagen wie „deckt
  August 2025 grundsätzlich ab“ beruhen auf Dokumentation und Preislisten,
  nicht auf einem Tagesvollständigkeitsnachweis.
- Lizenzangaben sind eine Lektüre der öffentlichen Bedingungen, keine
  Rechtsberatung. Bei fast allen Free-Tarifen ist kommerzielle Nutzung oder
  Weitergabe ausgeschlossen oder zustimmungspflichtig.
- Die Free-Tarife und historischen Abdeckungen können sich ändern;
  rollierende Fenster wurden relativ zum Stand 2026-12-21 bewertet.
- Nicht geprüft wurden konkrete Symbol-Startdaten bei Twelve Data, die
  tatsächliche Tagesvollständigkeit im August 2025, die genauen
  Anpassungsregeln vieler Intraday-Feeds und die Rechtssicherheit von
  Kaggle-/GitHub-Dateien.
