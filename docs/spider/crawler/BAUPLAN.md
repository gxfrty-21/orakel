# Spider-Crawler – Bauplan für Claude

Fachliche Grundlage: [SPEZIFIKATION.md](SPEZIFIKATION.md). Abteilung und
Dashboard-Einbau: [ABTEILUNG-UND-ANSICHT.md](ABTEILUNG-UND-ANSICHT.md).

## 1. Auftrag (Copy-Paste für Claude)

Baue einen Webcrawler mit „Spider Intelligence": Er holt Seiten, zeichnet dabei
live ein Netz aus Knoten und Fäden und routet jede Entscheidung über einen
kalibrierten Konfidenzwert – deterministisch, an Claude oder an einen Menschen.

### Harte Regeln

1. **Deutsch** in Oberfläche, Kommentaren, Dokumentation und Commit-Titeln.
2. **Keine Secrets** im Repository: `ANTHROPIC_API_KEY` nur aus der Umgebung,
   `.env` unversioniert, `.env.example` mit Platzhaltern erlaubt.
3. **`robots.txt` und Nutzungsbedingungen respektieren.** Keine Umgehung von
   Login, Paywall, CAPTCHA, Ratenbegrenzung; kein Crawlen fremder Hosts ohne
   Whitelist.
4. **Keine erfundenen Zahlen.** Keine Trefferquote, kein Tempo, keine Latenz
   ohne echte Messung mit Datum und Maschine.
5. **Kein stiller Fallback.** Unentscheidbares bleibt `pending`.
6. **Kleinste Änderung:** keine zusätzlichen Features, Seiten, Abhängigkeiten
   oder Refactorings ohne Anweisung.
7. **Tests statt Behauptungen:** unbelegt = nicht erledigt.
8. **Keine Commits/PRs**, außer ausdrücklich verlangt.
9. **Kein neuer Menüpunkt:** Das Netz gehört in die vorhandene Ansicht
   `#/spider`; bestehende Beschriftungen und Inhalte bleiben.

### Arbeitsweise

Ein Meilenstein pro Durchgang, Abnahmekriterien erfüllen, dann
[Auslieferungstests](#3-testplan) laufen lassen. Vor jedem Schritt bestehende
Dateien lesen; nach jedem Schritt melden: geänderte Dateien, ausgeführte
Prüfungen mit Ergebnis, offene Punkte.

### Definition of Done (Gesamt)

1. Alle Tests aus §3 grün, ohne Netz (HTTP-Attrappe, lokale Fixtures).
2. Lauf gegen die Fixture-Site erzeugt Netz, Kanten und Entscheidungen in UI
   und Export.
3. Abbruch/Fortsetzung ruft keine Seite doppelt ab (Zähler-Nachweis).
4. Ohne API-Schlüssel läuft alles außer der Eskalationsroute; diese Fälle sind
   sichtbar offen.
5. Oberfläche zeigt „kalibriert: nein", solange keine Messung vorliegt.
6. `README.md` erklärt Start, Konfiguration, Export und Grenzen.

### Erste Antwort von Claude

Kein Code. Zuerst: (1) höchstens fünf konkrete Rückfragen zur Spezifikation,
(2) Plan für M1 mit den anzulegenden Dateien, (3) Reihenfolge der M1-Tests.

## 2. Meilensteine

| Stufe | Inhalt | Definition of Done |
|---|---|---|
| **M0** Gerüst | Projekt, `ruff`/`pytest`, `config.py` mit Schema-Validierung, `store.py` mit Schema/Migrationen, CLI-Gerüst | `pytest` grün, `spider --help`, `ruff` sauber |
| **M1** Frontier/Fetcher | Leases, Fortsetzbarkeit, Priorität; Timeout/Limit/Fehlerklassen; `robots`-Cache; Host-Budget | Fixture-Lauf holt jede erlaubte Seite genau einmal, hält Abstände ein |
| **M2** Extraktion | Parser, Haupttext, Links, Zitate mit Position, `inhalt_hash` | alle Soll-Felder exakt, Duplikate erkannt |
| **M3** Routing | Merkmale, Teilwerte, Kalibrierung, `regel_version`, `routing.toml` | gleiche Eingabe → gleiche Route, Protokoll vollständig |
| **M4** Netz-Ansicht | Snapshot + erweiterter `/api/spider/stand`, Canvas, Fäden, Spinne, Panels, `prefers-reduced-motion` | Fixture-Lauf zeichnet Netz; Snapshot + Strom ergeben denselben Graphen |
| **M5** Claude/Freigaben | schemafester Client, Budget, Warteschlange, Kalibrierungsroutine | ohne Schlüssel kein Absturz; Freigaben ohne Antwort nie ausgeführt |

Verboten: M4 vor M1 (Attrappe statt Daten), Modellaufrufe vor M3 (kein
Vergleichspfad), Meilenstein überspringen.

## 3. Testplan

Fixtures (`tests/fixtures/crawler_site/`): `index.html` (11 `<a>`-Elemente,
darunter Anker, `mailto:`, fremder Host, PDF und die Weiterleitung
`/umleitung`; canonical), `artikel.html` (4 Zitate: 2 wörtliche aus `<q>`
und `<blockquote>`, 2 Belege aus den Einzelnachweisen), `seite-a.html` (von
`index.html` zweimal verlinkt), `seite-b/c.html` (Duplikat),
`zyklus-1/2.html`, `dokument.pdf`, `robots.txt` (`Disallow: /privat`,
`Crawl-delay: 0.2`), `privat/geheim.html`.

Unit-Tests: URL-Normalisierung und Zyklus-Dedupe (FR-3); `robots`-Disallow und
`Crawl-delay` (FR-4); Extraktions-Soll und Duplikat-Hash (FR-7); Binärdatei
nicht als Seite (FR-6); Route deterministisch/Claude/Freigabe (FR-9/10/11);
keine stille Entscheidung; Protokoll vollständig; Export stabil (FR-13).

Integrationstests: kompletter Fixture-Lauf; Abbruch/Fortsetzung ohne
Doppelabruf; abgelaufene Lease; Fehlerklassen (500, 404, Timeout, 429 mit
`Retry-After`); WebSocket-Snapshot gleich Endstand; Host-Budget.

Negativtests (müssen rot werden): Lauf ohne `robots`-Prüfung; Routing, das ohne
Schlüssel auf `deterministic` fällt; Export ohne stabile Sortierung; doppelt
gezeichneter Knoten im Snapshot-Vergleich.

Prüfungen vor jedem Commit: `git diff --check`, `python -m pytest -q`,
`python -m ruff check .`, `python -m mypy`.

Abnahmelauf (protokolliert): vollständige Suite; Lauf gegen die Fixture-Site mit
UI, Zähler gegen Export; optional ein kleiner echter Lauf gegen einen Host,
dessen Nutzungsbedingungen und `robots.txt` das erlauben (z. B. Wikipedia
„Spinne"), Anfrageabstände im Protokoll; Ergebnis mit Datum, Maschine,
Seitenzahl, Dauer und Fehlern in `README.md` – nur gemessene Werte.
