# Spider-Crawler – Spezifikation

**Ort:** `docs/spider/crawler/` – Teil der Abteilung **B Spider Intelligence**
(B1–B10). Zuordnung und Einbau in die Ansicht `#/spider`:
[ABTEILUNG-UND-ANSICHT.md](ABTEILUNG-UND-ANSICHT.md). Reihenfolge und Tests:
[BAUPLAN.md](BAUPLAN.md).

## 1. Herkunft und Grenzen dieser Spezifikation

Die drei zugrunde liegenden TikTok-Clips konnten nicht angesehen werden;
ausgewertet wurden nur die öffentlich abrufbaren Videobeschreibungen: eine
Spider-Visualisierung, die beim Crawlen Fäden zwischen Links und Zitaten spinnt
(Knoten = Ankerpunkte, Demo auf Wikipedia „Spider"), und ein Routing über
Wahrscheinlichkeiten (p ≥ 0,95 deterministisch ohne LLM, p < 0,95 an Claude,
Freigabefälle an den Menschen).

Alles Weitere ist eine technische Ausarbeitung dieser Ideen, **keine
Rekonstruktion** der Originale. Wo die Clips nichts festlegen, steht eine
Entscheidung; sie ist änderbar. Der Crawler **ergänzt** den bestehenden
`orakel/spider.py` (RSS, `robots.txt`, Abruflimits, Dubletten, Quellenbewertung)
und ersetzt ihn nicht.

## 2. Zielbild

Ein lokal laufender Crawler, der von Start-URLs aus einen begrenzten Ausschnitt
abläuft, Verweise und Zitate als eigene Daten erfasst, den Fortschritt live als
Netz zeigt und jede Entscheidung (folgen? übernehmen? Freigabe?) über eine
kalibrierte Konfidenz routet. Kein Handelsbezug, keine Bewertung von
Marktrichtung, keine Personenprofile.

## 3. Anforderungen

| Nr. | Anforderung |
|---|---|
| FR-1 | Start aus Konfiguration (Start-URLs, Tiefe, Host-Grenzen, Seitenbudget) |
| FR-2 | Frontier persistent in SQLite; Abbruch/Neustart ohne Doppelabruf |
| FR-3 | URL-Normalisierung und Deduplizierung (Fragment, Port, `www.`, Tracking-Parameter) |
| FR-4 | `robots.txt` je Host laden, cachen, `Disallow`/`Crawl-delay` einhalten |
| FR-5 | Höflichkeit: max. N Verbindungen je Host, Mindestabstand, User-Agent mit Kontakt |
| FR-6 | Inhaltserkennung: HTML parsen, Binärdateien nur als Typ vermerken |
| FR-7 | Extraktion: Titel, Haupttext, ausgehende Links (Ankertext), Zitate mit Position, Sprache |
| FR-8 | Knoten und Kanten je Seite speichern und als Ereignis publizieren |
| FR-9 | Entscheidungen mit Konfidenz und Route (`deterministic`/`claude`/`human`) |
| FR-10 | Claude nur über abgegrenzten Client: Zeitlimit, Retry, Budget je Lauf |
| FR-11 | Freigabefälle bleiben `pending`, bis ein Mensch entscheidet |
| FR-12 | Laufprotokoll: Startzeit, Konfiguration, Zähler, Fehler, Routenverteilung |
| FR-13 | Export als JSONL/CSV, stabil sortiert (zwei Exporte byte-gleich) |

Nicht-funktional: lokal (ein Prozess + SQLite/WAL, kein Cloud-Zwang), Claude
optional (ohne Schlüssel läuft alles außer der Eskalationsroute), Routing
deterministisch bei gleicher Eingabe, Entscheidungen vollständig protokolliert,
Standardbudget 500 Seiten / 20 Minuten, Visualisierung max. 30 fps,
Oberfläche und Doku auf Deutsch.

## 4. Grenzen (verbindlich)

- `robots.txt` und Nutzungsbedingungen werden respektiert; keine Umgehung von
  Login, Paywall, CAPTCHA oder Ratenbegrenzung.
- Keine personenbezogenen Daten in Exporten, keine Profile über Menschen.
- Kein Massen-Crawling fremder Hosts ohne Whitelist; Budget je Host.
- Keine Secrets im Repository; Schlüssel nur aus der Umgebung.
- Keine erfundenen Zahlen: Trefferquote, Tempo und Kosten nur gemessen, mit
  Datum und Maschine.

## 5. Architektur

```
Konfiguration → Scheduler → Fetcher (httpx) → Parser/Extraktion
                    ↑                              ↓
                Frontier (SQLite)          Entscheidungs-Engine
                    ↑                              ↓
                Store (WAL) ←── Ereignis-Bus → UI (Canvas) + Claude + Freigaben
```

| Komponente | Aufgabe |
|---|---|
| Frontier | persistente Warteschlange mit Leases (Absturz: Lease abgelaufen → `queued`) |
| Scheduler | Host-Token-Bucket, Parallelitätsgrenze, Priorität (Tiefe, Seitenrang, Reihenfolge) |
| Fetcher | Timeout, 2-MB-Limit, 5 Redirects, Klassifikation HTML/Text/Binär/Fehler |
| Parser | `selectolax` (Rückfall `lxml`): Titel, Meta, Sprache, Haupttext, Links, Zitate, Position |
| Entscheidungs-Engine | einzige Stelle, die Routen vergibt (reine Funktion) |
| Claude-Client | nur für `route == "claude"`, JSON-Schema, Budget, Protokoll |
| Freigaben | Warteschlange; ohne Antwort keine Ausführung |
| Store | SQLite (WAL), eigene Tabellen, keine Schreibzugriffe auf Handelsdaten |
| Ereignis-Bus/API | FastAPI, `/api/…` und authentifizierter WebSocket |

**Stack (Entscheidung):** Python 3.11+, `httpx`, `selectolax`, SQLite/WAL,
FastAPI + uvicorn, TypeScript + Canvas 2D (`vite`), Claude über offizielles SDK,
`pytest` + `pytest-asyncio` + `respx`.

```
spider/
  config.toml
  spider/{config,frontier,scheduler,fetcher,parser,extract,robots,
          routing,claude,approvals,store,events,api,cli}.py
  ui/            # Canvas-Visualisierung
  tests/fixtures/crawler_site/
```

```toml
[lauf]
start_urls = ["https://de.wikipedia.org/wiki/Spinne"]
max_seiten = 500
max_tiefe = 3
zeitlimit_minuten = 20
host_whitelist = ["de.wikipedia.org"]

[hoeflichkeit]
anfragen_pro_sekunde_je_host = 1.0
max_parallel_je_host = 1
user_agent = "SpiderCrawler/0.1 (+https://example.invalid/kontakt)"

[entscheidung]
schwelle_deterministisch = 0.95
max_claude_aufrufe = 50
freigabe_ab = "approval_verdacht"

[ui]
max_fps = 30
max_knoten_gezeichnet = 2000
```

Fehlerbehandlung: Timeout/5xx → 2 Retries mit Backoff, dann `failed` mit
Fehlerklasse; 4xx (außer 429) kein Retry; 429/`Retry-After` → Host pausieren;
`robots`-Verbot → `skipped` mit Grund; kaputtes HTML → Parser-Rückfall,
`partial`; zu groß → `skipped`; Claude-Fehler/Timeout/Schemaverstoß →
`pending`, nie ein stiller Standardwert.

## 6. Datenmodell

```sql
CREATE TABLE laeufe (id INTEGER PRIMARY KEY, gestartet_am TEXT NOT NULL,
  beendet_am TEXT, konfiguration TEXT NOT NULL, status TEXT NOT NULL,
  zaehler TEXT NOT NULL DEFAULT '{}');

CREATE TABLE seiten (id INTEGER PRIMARY KEY, lauf_id INTEGER NOT NULL,
  url TEXT NOT NULL, url_normal TEXT NOT NULL, host TEXT NOT NULL,
  tiefe INTEGER NOT NULL, status TEXT NOT NULL, grund TEXT, titel TEXT,
  sprache TEXT, zeichenzahl INTEGER, inhalt_hash TEXT, geholt_am TEXT,
  UNIQUE (lauf_id, url_normal));

CREATE TABLE kanten (id INTEGER PRIMARY KEY, lauf_id INTEGER NOT NULL,
  von_seite_id INTEGER NOT NULL, nach_url_norm TEXT NOT NULL,
  nach_seite_id INTEGER, art TEXT NOT NULL, ankertext TEXT, position INTEGER,
  rel TEXT);

CREATE TABLE entscheidungen (id INTEGER PRIMARY KEY, lauf_id INTEGER NOT NULL,
  gegenstand TEXT NOT NULL, bezug TEXT NOT NULL, merkmale TEXT NOT NULL,
  teilwerte TEXT NOT NULL, konfidenz REAL NOT NULL, route TEXT NOT NULL,
  begruendung TEXT, claude_modell TEXT, erstellt_am TEXT NOT NULL);

CREATE TABLE freigaben (id INTEGER PRIMARY KEY, entscheidung_id INTEGER NOT NULL,
  frage TEXT NOT NULL, kontext TEXT, vorschlag TEXT,
  status TEXT NOT NULL DEFAULT 'pending', entschieden_am TEXT,
  entschieden_von TEXT, notiz TEXT);

CREATE TABLE host_regeln (host TEXT PRIMARY KEY, crawl_delay REAL,
  disallow TEXT NOT NULL DEFAULT '[]', geladen_am TEXT, quelle TEXT);
```

Ereignisse (WebSocket, JSON je Zeile, additiv): `seite`, `kante`, `entscheidung`,
`freigabe`, `zaehler`. Bei Verbindungsaufbau wird zuerst `GET /api/spider/stand`
geladen, dann der Strom angewendet; Ereignisse sind idempotent verarbeitbar und
enthalten keine Kopfzeilen, Cookies oder personenbezogenen Daten.

Export `export.jsonl`: je Zeile `art` (`seite`/`kante`/`entscheidung`), alle
Felder der Tabelle, `lauf_id`, stabil nach `id` sortiert.

## 7. Visualisierung

Layout: Kraft-/Federlayout (Fruchterman-Reingold), deterministisch initialisiert
(Seed aus URL-Hash), nur bewegte Knoten neu berechnet. Knoten entstehen am
Elternknoten; Fadenlänge wächst mit der Tiefe. Fadenarten: `link` dünn/gebogen,
`zitat` kürzer und kräftiger, `canonical` gestrichelt, offene Frontier endet in
einem halbtransparenten Punkt. Neue Fäden „spinnen" in ~200 ms; ab 30 neuen
Fäden/s werden sie gebündelt gezeichnet.

Spinne: zwei Ellipsen, acht Beine (zwei Bezier-Paare je Seite), Beine schwingen
mit der Bewegungsgeschwindigkeit, beim Spinnen läuft sie den Faden entlang und
hinterlässt einen nach ~1 s verblassenden Saum. Position = aktiver Knoten, sie
verdeckt keine Daten.

Bedienung: Ziehen/Rad-Zoom (0,2×–8×), Klick öffnet Detailpanel (URL, Titel,
Zeichenzahl, Status, Kanten, Entscheidungen), Umschalter für „nur neue Fäden",
„Zitate", „offene Frontier", „Spinne aus". Zeichnung: Kanten gebündelt →
Knoten → Spinne → Labels (nur bei Zoom > 0,8 und für die letzten 30 Knoten,
Labels im Offscreen-Cache). Bei `prefers-reduced-motion` keine Animationen.

Das Netz sitzt als mittlerer Block in der bestehenden Ansicht `#/spider`; der
Einbau steht in [ABTEILUNG-UND-ANSICHT.md](ABTEILUNG-UND-ANSICHT.md) §4.

## 8. Confidence-Routing

Gegenstände: `link_folgen`, `daten_uebernehmen`, `freigabe`. Vier Bewertungen je
Fall, jede in [0, 1]: **Relevanz** (Whitelist, Pfadpräfix, TF-IDF gegen das
Laufziel, Ankertext, Tiefe), **Belegtheit** (Vorkommen im DOM, Haupttext statt
Rahmen, Zahl gleichartiger Funde, Zitatmarker), **Mehrdeutigkeit** (Textlänge,
unbekannte Zeichen, Sprachsicherheit, Widerspruch Ankertext/Ziel, Abstand zweier
Kandidaten), **Freigabeverdacht** (fremder Host, Muster wie „anmelden", „kaufen",
„löschen", „senden", Formularfelder, `robots`-Grenzfall, personenbezogene Muster).

```
roh = w_r*relevanz + w_g*belegtheit - w_m*mehrdeutigkeit - w_f*freigabeverdacht
p   = kalibrierung(roh)          # monoton, [0,1]
```

Gewichte und Kalibrierung liegen in `routing.toml`; jede Änderung erhöht
`regel_version` im Protokoll. Routing: `freigabeverdacht ≥ 0,6` → `human`;
sonst `p ≥ 0,95` → `deterministic` (kein Modellaufruf); sonst `claude`.

Claude antwortet schemafest `{entscheidung, konfidenz, begruendung}`; die Antwort
wird als Merkmal gespeichert (gleichartige Fälle laufen danach deterministisch).
Ein Modell darf nie auf `deterministic` herabstufen und nie eine Freigabe
erteilen. Budget `max_claude_aufrufe` (Standard 50); erschöpft → `human`.

Kalibrierung: Stichprobe je Lauf (mind. 20 deterministische Entscheidungen)
gegen tatsächliche Brauchbarkeit prüfen, Trefferquote je Score-Band messen,
Schwelle so setzen, dass im Band ≥ 0,95 mindestens 0,95 erreicht wird; jede
Neuberechnung mit Datum, `regel_version`, Stichprobengröße, Bändern und
Gewichten ablegen. Ohne diese Messung steht überall „kalibriert: nein".

Protokollpflicht je Entscheidung: Gegenstand, Bezug, Merkmalsvektor, Teilwerte,
Rohwert, kalibrierter Wert, Schwelle, Route, Begründung, `regel_version`,
Zeitpunkt. Fehlt ein Feld, ist die Entscheidung ungültig (Test schlägt fehl).

Abnahme: gleiche Merkmale → gleiche Route (10 000 Zufallsvektoren); ohne
Schlüssel keine stille Entscheidung; offene Freigabe bleibt nach Laufende
`pending`; jedes Protokoll vollständig.
