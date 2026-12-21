# Stufe 1 – A-Zeitstempel nach UTC umrechnen (`Europe/Athens`)

**Stand:** 2026-12-19

**Status:** Umgesetzt als getrennte Änderung. Die neue UTC-Datenversion liegt unter `daten/stufe1/prepared/h1-utc/` mit Manifest `daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json`. Bestandsdaten, Gates, Richter und Holdout blieben von der Umrechnung unberührt; `config.toml` wurde am 21.12.2026 separat auf `[daten] server_zeitzone = "Europe/Athens"` umgestellt (siehe [STUFE1-A-UTC-LOADER.md](STUFE1-A-UTC-LOADER.md)). Der Lauf am 2026-12-19 bestand die Abnahme T01–T10 vollständig; Einzelheiten im Abschnitt „Ergebnis des Laufs“.

## Umfang und Regel

Der Konverter `scripts/stufe1_umrechnung.py` liest ausschließlich die in `artifacts/stufe1-pruefung/kandidaten-A.json` gebundene Seite A (`1206` Symbole, `36.502.296` Zeilen). Jedes Label `YYYY-MM-DDTHH:MM:SSZ` gilt als lokale Wandzeit in `Europe/Athens` (EET UTC+2, EEST UTC+3, EU-Sommerzeitregel) und wird als echte UTC im gleichen Format ausgegeben.

- **Strenger Modus:** Format `%Y-%m-%dT%H:%M:%SZ`, kein Sonntag, Stunde 15–23, streng aufsteigend, keine Duplikate. Für jedes Label werden `fold=0` und `fold=1` mit `ZoneInfo('Europe/Athens')` verglichen; unterschiedliche Offsets (DST-Lücke oder wiederholte Stunde) brechen ab. Damit lehnt der Konverter auch die wiederholte Herbststunde ab, die `orakel.kern.data._nach_utc` auflösen würde.
- **Unverändert:** Zeilenzahl, Reihenfolge und alle Spalten außer `ts` (als Rohstrings übernommen); 0 Datums-, Wochen- oder Jahreswechsel; `session_break` bleibt wertgleich.
- **Segmente:** `O-pre` (`< 2014-11-24`) bleibt `UNVERIFIED` und für UTC-empfindliche Nutzung `gesperrt_bis_freigabe`; `O-post` (`2014-11-24` bis `< 2024-09-03`) ist `SERVERREGEL_BESTAETIGT_ARCHIVRASTER_STARR`; `N` (ab `2024-09-03`) ist `new_grid_verified`.
- **Hybridoption:** `Europe/Berlin` vor `2014-11-24` ist nur dokumentiert und getestet, nicht angewendet.

## Neue Version und Manifest

- Ziel: `daten/stufe1/prepared/h1-utc/Nasdaq/<Symbol>.csv.gz` für genau die 1.206 A-Symbole.
- Manifest: `daten/stufe1/prepared/h1-utc/umrechnungsmanifest-A.json`, Schema `stufe1-umrechnungsmanifest.v1`; enthält Regel, `tzdata`-Version, Quell-/Zielbindung, Segmentstatus, Summen, Dateihashes (Quelle, Ziel, Nicht-`ts`) und das Testergebnis.
- Gzip wird deterministisch geschrieben (`filename=""`, `mtime=0`, Level 6).
- **Atomar:** Gebaut und vollständig abgenommen wird in einer Staging-Ablage neben dem Ziel. Erst nach bestandenen Abnahmetests wird sie per Umbenennen veröffentlicht. Ein bestehendes Ziel wird nie überschrieben; bei Fehlern wird nur Staging entfernt, die Quelle bleibt unangetastet.

## Aufruf

```text
python scripts/stufe1_umrechnung.py --modus erzeugen
python scripts/stufe1_umrechnung.py --modus abnahme
```

Optionen: `--quelle`, `--ziel`, `--kandidaten`, `--katalog`, `--qualitaet`, `--config`, `--db`, `--bericht`, `--stand`, `--arbeiter`. `--db` zeigt auf den read-only geprüften Ledger (`orakel.db`). Standardmäßig werden die Projektpfade verwendet und der Abnahmebericht nach `artifacts/stufe1-pruefung/umrechnung-A-abnahme.json` geschrieben.

## Ergebnis des Laufs (2026-12-19)

- **Abnahme:** `status=bestanden`; T01–T10 alle bestanden (19/19 Vektoren, 6/6 Pflichtabbrüche, 1/1 Event-Test, 0 Fehler). Bericht: `artifacts/stufe1-pruefung/umrechnung-A-abnahme.json`.
- **Umfang:** 1.206 Dateien, 36.502.296 Zeilen; EET 14.864.424, EEST 21.637.872; Segmente N 4.670.210, O-post 18.369.332, O-pre 13.462.754 (1.039 Dateien); `session_break=1` 5.942.294 Zeilen unverändert.
- **Gap/Qualität:** 44.173 Einzel-Gaps geändert; Schwellen `>24h` 1.213.536, `>72h` 163.303 → 163.299, `>7d` 2.618 → 2.615, `>30d` 246, `>1a` 174; `max_gap_stunden` bei 100 Symbolen geändert (54 größer, 46 kleiner); 0 Ratio-Änderungen; 1.206 `ok`, 0 Fehler, 1.206 Lückenwarnungen, 12 Stale-Reihen identisch mit Alter roh 26–15.986 h / UTC 28–15.988 h.
- **Holdout-Grenze:** 0 Seitenwechsel, `dev_n` 30.484.012 roh und UTC; keine Strategie- oder Holdout-Nutzung.
- **Bindings:** Manifest-SHA-256 `47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65`; Ziel-SHA-256 gesamt `500bf20e3f0c0b8ec5b35dfae34b214ef801c781b18d6fc6521030cb57e13899`; Quell-SHA-256 gesamt `aca57b795555f3150cd437d30f1b881a3bbb62a4392c0582c991090ba75bdc50`; `qualitaet-A.json` unverändert (`8afc866735987cde287577dc67edde090743c5075068409786dc1fb6da39751f`).
- **Atomar:** Abnahme auf Staging vor dem Umbenennen bestanden; nach dem Umbenennen waren die Dateien bytegleich zum Manifest und der Abnahmebericht wurde aktualisiert.
- **Nachprüfung nach Abnahmeschärfung:** Die veröffentlichte Version wurde mit den geschärften Prüfungen erneut vollständig abgenommen (T01–T10 bestanden, 0 Fehler). Der aktuelle Abnahmebericht stammt aus dieser Nachprüfung (`geprueft_vor_veroeffentlichung=false`, `nach_umbenennen_bytegleich=false`); der Staging-Lauf vor Veröffentlichung und die Bytegleichheit nach dem Umbenennen hatten bereits bestanden. T09 prüft den DB-Ledger read-only, T10 die Kandidaten-, Metadaten- und Hashbindung, T07 den Taktmodus (0 Änderungen).

## Tests und Abnahme

- `tests/test_stufe1_umrechnung.py` prüft V01–V19, die Hybridwerte, die Pflichtabbrüche N01–N06, den Event-Test E01, die Segmentgrenzen, deterministische gzip-Ausgabe, unveränderte Nicht-`ts`-Spalten, Fehlerfälle, Manifestbindung und Staging-Aufräumen.
- Die Abnahme `pruefe_abnahme` führt T01–T10 aus dem Testfallkatalog `artifacts/stufe1-pruefung/umrechnungsplan-A-testfaelle.json` aus: Vektoren, Hybrid, Negativfälle, Vollscan-Invarianten, Gap-/Qualitätsvergleich mit `qualitaet-A.json`, Holdout-Grenze ohne Seitenwechsel, Event-Test und Bindings.
- **Strenge Abnahmeprüfungen:** T01–T05 verlangen die vollständigen festen Fallmengen (19 Vektoren, 6 Negativfälle, 1 Event-Test) und passende Abbruchgründe je Negativfall. T09 prüft den Event-Join und den bestehenden DB-Ledger nur lesend (genau ein `EURUSD`-M15-Import mit 98.409 Kerzen und `Europe/Athens`). T10 bindet Manifest und Dateimetadaten an die Kandidatenliste, `qualitaet-A.json`, `config.toml` und die tatsächlichen Dateihashes. Die Abnahme nutzt eine eigene Referenzprüfung der Zeitstempel (`_pruefe_labels_unabhaengig`) getrennt vom Konverterpfad.
- Voraussetzung für den Lauf: `artifacts/stufe1-pruefung/kandidaten-A.json`, `artifacts/stufe1-pruefung/umrechnungsplan-A-testfaelle.json` und `artifacts/stufe1-pruefung/qualitaet-A.json` im eingefrorenen Stand (Qualitätsbindung SHA-256 `8afc866735987cde287577dc67edde090743c5075068409786dc1fb6da39751f`). `qualitaet-A.json` selbst bleibt unverändert.

## Grenzen

- Keine Strategie- oder Backtest-Neurechnung; Holdout und Seite B wurden nicht gelesen oder geöffnet.
- Alte Hashes, `results.jsonl`-Metadaten und `qualitaet-A.json`-Bindungen gelten nicht für die neue Version. Der Wechsel der Loader und der getrennten Konfiguration auf `h1-utc` ist in [STUFE1-A-UTC-LOADER.md](STUFE1-A-UTC-LOADER.md) als getrennte Änderung umgesetzt; `config.toml` blieb bei der Umrechnung unverändert und wurde am 21.12.2026 separat auf `Europe/Athens` umgestellt.
- `O-pre` bleibt bis zu einer dokumentierten Freigabe durch den Datenverantwortlichen gesperrt.
