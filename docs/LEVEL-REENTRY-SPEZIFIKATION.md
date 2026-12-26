# Level-Wiedereinstieg: Kandidat aus Reel 3

**Status:** Alte 8-Symbol-Studie: geprüft am 12.12.2026, Referenzen
nachgerechnet am 14.12.2026, **abgelehnt** auf allen 8 getesteten Symbolen.
UTC-Lauf auf Seite A: am 20.12.2026 abgeschlossen; der Bericht auf `h1-utc`
wurde am 20.12.2026 mit **versiegeltem Holdout** und der **festen Stufe-1-Grenze
`2023-12-31`** neu erzeugt (siehe Abschnitt „UTC-Lauf auf Seite A“).
Paper-Sperre, Richter-Regeln und Schwellen bleiben unverändert.

## Herkunft

Das [Instagram-Reel von dr1bex](https://www.instagram.com/reel/DgpJ4H-IPZm/)
zeigt Order-Flow-Handel an der Nasdaq: «Stopped out on the first entry. Waited
for the next level and stronger absorption before re-entering.»

Das Reel nennt keine Regel, keinen Zeitrahmen, keine Kosten und keine Zahlen.
Es dient nur als Idee: Nach einem Stop wird nicht sofort wieder eingestiegen,
sondern erst am nächsten Level. Die folgende Fassung ist die kleinste
testbare Übersetzung in dieses Projekt. Sie ist **nicht** die Methode des
Reels: Order-Flow-Absorption ist mit Kerzen nicht messbar.

## Geprüfte Regeln

Ausschliesslich **Long** auf abgeschlossenen **H1**-Kerzen. Signale entstehen
am Schluss der Kerze `i`; der Backtest kauft zur Eröffnung von `i + 1`. Kein
Look-Ahead.

- **Level unten:** tiefstes Tief der letzten `N` Kerzen **vor** Kerze `i`.
- **Level oben:** höchstes Hoch derselben `N` Kerzen.
- **Einstieg:** Die Kerze berührt das untere Level (Tief `<=` Level) und
  schliesst wieder darüber. Der Schluss darüber ist die Bestätigung. Ein
  Orderbuch oder Absorption wird nicht nachgebildet.
- **Stop:** unter dem tiefsten Tief der Einstiegskerze, abzüglich `0,1 %`.
- **Ziel:** das obere Level, wie es beim Einstieg festgeschrieben wird. Die
  Position endet, sobald eine Kerze darauf oder darüber schliesst.
- **Level-Bruch:** Ein Schluss unter dem unteren Level beendet die Position.
- **Wiedereinstieg nach einem Stop oder Level-Bruch:** Der nächste Einstieg
  ist erst an einem anderen Level erlaubt, das mindestens `1,0 × ATR(14)` vom
  gescheiterten Level entfernt liegt (darüber oder darunter). Ein sofortiger
  Wiedereinstieg an derselben Stelle entfällt damit. Nach einem erreichten
  Ziel gilt die Sperre nicht.

### Parameterraster (vor dem Lauf festgelegt)

| Parameter | Werte | Herkunft |
|---|---|---|
| `lookback` | 20, 40, 55 | gleiche Spannen wie `donchian` |
| `stop_puffer_pct` | 0,001 | wie `h1_retest` |
| `abstand_atr` | 1,0 | eine ATR als Mindestabstand |

Das Raster steht in `[research]` in `config.toml` und wurde nach dem Lauf
**nicht** verändert. Es gibt keine Nachoptimierung auf dem Holdout.

### Nicht nachgebildet

- Order-Flow-Absorption, Bid/Ask je Tick und Orderbuch. Stufe 1 liefert nur
  Kerzen mit Tick-Volumen, Volumen und Spread.
- Ein Limitverkauf am Ziel. Das Ziel wird über den Schlusskurs erkannt; der
  Verkauf erfolgt zur folgenden Eröffnung, mit Slippage und Kosten.

## Prüfweg

- **Daten:** aufbereitete H1-Kerzen aus Stufe 1
  (`daten/stufe1/prepared/h1/Nasdaq/…csv.gz`). 8 Symbole: AAPL, AMD, AMZN,
  CSCO, INTC, IWM, JPM, KO. Je 40.871 bis 41.349 Kerzen, alle vom 10.09.2003
  bis 11.12.2026.
- **Richter:** dieselben Funktionen wie im Strategie-Bericht
  (`beurteile_walk_forward`, versiegelter Holdout, Robustheit,
  Zufallsvergleich). Es wurden keine Regeln, Schwellen oder Gates geändert.
- **Gates aus `config.toml`:** mindestens 25 Walk-Forward-Trades, 60 %
  profitable Fenster, Profit Factor ≥ 1,15, Sharpe ≥ 0,3, Drawdown ≤ 10 %,
  Gebühren durch Netto gedeckt, p ≤ 0,10, Robustheit ≥ 0,5; Holdout mit
  mindestens 10 Trades, positivem Netto, PF ≥ 1,15, Drawdown ≤ 10 % und
  besser als Kaufen und Halten.
- **Kosten:** Modell `stueck` mit 0,005 USD je Stück (mindestens 1,00 USD) und
  2 Basispunkten Slippage je Seite. Der Kostentest wiederholt dieselben
  Fenster und den Holdout mit 1×, 2×, 4× und 8× Kosten.
- **Befehl:**
  `PYTHONUTF8=1 .venv/Scripts/python.exe scripts/level_reentry_pruefung.py`
- **Ergebnisdateien:** `artifacts/level-reentry/level-reentry-pruefung.json`
  und `.md` (alter 8-Symbol-Bericht, nicht versioniert); der aktuelle
  UTC-Bericht liegt unter `artifacts/level-reentry-utc/` und ist seit dem
  Commit `60ae723` versioniert.

## Ergebnis

| Symbol | Parameter | WF Trades | WF Netto % | WF PF | Holdout Trades | Holdout Netto % | Holdout PF | K&H % | K&H nur Deckel % | K&H gedeckelt % | Urteil |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| AAPL | kein Parameter | 0 | – | – | 0 | – | – | – | – | – | abgelehnt |
| AMD | 40 / 0,1 % / 1 ATR | 156 | 8,72 | 1,22 | 92 | 13,49 | 1,52 | 277,41 | 55,48 | 14,04 | abgelehnt |
| AMZN | 55 / 0,1 % / 1 ATR | 58 | −1,57 | 0,84 | 73 | 8,05 | 1,60 | 81,84 | 16,37 | 3,91 | abgelehnt |
| CSCO | kein Parameter | 0 | – | – | 0 | – | – | – | – | – | abgelehnt |
| INTC | 55 / 0,1 % / 1 ATR | 0 | 0,00 | – | 95 | −9,49 | 0,58 | 57,99 | 11,60 | 2,73 | abgelehnt |
| IWM | kein Parameter | 0 | – | – | 0 | – | – | – | – | – | abgelehnt |
| JPM | 55 / 0,1 % / 1 ATR | 140 | 10,42 | 1,53 | 74 | 7,81 | 1,88 | 113,90 | 22,78 | 4,97 | abgelehnt |
| KO | 40 / 0,1 % / 1 ATR | 95 | 2,30 | 1,23 | 106 | 6,48 | 1,82 | 56,35 | 11,27 | 3,11 | abgelehnt |

- **Bestanden: 0 von 8.** Abgelehnt: 8. Der Zähler «ohne ausreichende Daten»
  bleibt 0; der Richter führt auch die drei Symbole ohne Holdout-Zahlen als
  abgelehnt.
- Der rohe Abstand überschätzt die Lücke stark, weil er 100 % Kapital über das
  ganze Fenster unterstellt. Bei AMD stehen 263,92 Prozentpunkten roh nur 0,55
  Prozentpunkte gegen die gedeckelte Referenz gegenüber. Die rohe Zahl bleibt
  das Pflicht-Gate des Richters; die beiden anderen dienen der Einordnung.
  Dass keiner die reine Deckel-Referenz schlägt, heisst: Der Vorsprung kommt
  nicht aus weniger Exposure allein, sondern aus dem Zeitpunkt im Markt.
- Vier Symbole (AMD, AMZN, JPM, KO) haben im Holdout ein **positives Netto**.
  Gegen die rohe Marktrendite bleiben alle vier darunter; das Pflicht-Gate ist
  verletzt. Gegen die **gedeckelte Referenz** (Marktrendite × 20 % Deckel ×
  Zeit im Markt) schlagen drei davon Kaufen und Halten: AMZN 8,05 % gegen
  3,91 %, JPM 7,81 % gegen 4,97 %, KO 6,48 % gegen 3,11 %. AMD liegt 0,55
  Prozentpunkte darunter (13,49 % gegen 14,04 %). Die **reine Deckel-Referenz**
  (ohne Zeit) schlägt keiner der vier.
- AMD scheitert zusätzlich am Monte-Carlo-Drawdown: 95 % der Pfade erreichen
  19,73 % (Grenze 15,0 %).
- Bei **8× Kosten** bleibt der Holdout bei 3 Kandidaten positiv (AMD, AMZN,
  JPM). JPM bleibt auch im Walk-Forward knapp positiv (+0,22 %, PF 1,01).
  Für ein Urteil reicht das nicht, weil die übrigen Gates fehlen.
- AAPL, CSCO und IWM scheitern schon an der Parameterwahl im letzten
  Trainingsfenster: Jeder Parameter mit mindestens 5 Trades war dort netto
  negativ. Deshalb gibt es für diese Symbole keine Holdout-Zahlen.

## Einordnung

- Die Kernidee aus dem Reel — nach einem Stop erst am nächsten Level wieder
  einsteigen — besteht die Gates auf dieser Stichprobe nicht. Gegen die rohe
  Marktrendite entsteht kein Vorsprung. Gegen die gedeckelte Referenz schlagen
  drei der vier positiven Holdouts; das ist ein Hinweis auf einen Vorteil
  gegenüber einem Depot mit gleichem Deckel und gleichem Zeitanteil
  (Marktrendite gleichmässig verteilt), aber kein Nachweis. Die Gates
  verlangen zusätzlich Robustheit, Zufallstest, Drawdown und die
  Mindesttradezahl.
- Das Ergebnis des alten Laufs gilt nur für diese Definition und diese 8
  Symbole; der neue UTC-Lauf auf Seite A steht im folgenden Abschnitt. Es ist
  **keine Marktaussage** und kein Urteil über die eigentliche Order-Flow-
  Methode des Reels; deren Daten fehlen.
- Die Strategie ist wie `h1_retest` an H1 gebunden. Der Paper-Takt bleibt
  M15, sieht die Strategie also nicht. `order_freigabe = false` und die
  Paper-Sperre sind unverändert.

## UTC-Lauf auf Seite A (20.12.2026)

Der gebundene Lauf auf `daten/stufe1/prepared/h1-utc` umfasst alle 1.206
Seite-A-Symbole; die alten 8 Symbole bleiben ausgeschlossen. Der Bericht wurde
am 20.12.2026 mit **versiegeltem Holdout** und der **festen Stufe-1-Grenze
`2023-12-31`** neu erzeugt (Neubindungen vom 21.12.2026 und 25.12.2026 siehe Hinweise unten). Ergebnis im Entwicklungsteil: **162 bestanden,
1.044 abgelehnt, 417 ohne Parameter**; 82.398 Walk-Forward-Trades. Das sind
dieselben Entwicklungsurteile und Kennzahlen wie im A-Lauf (`lauf-A-utc.json`,
Strategie `level_reentry`); ein Holdout-Urteil gibt es nicht, weil der Holdout
nicht geöffnet wurde.

- Ursprünglicher Bericht: `artifacts/level-reentry-utc/level-reentry-pruefung.json` (Schema
  `level-reentry-pruefung.v1`, `datenversion="utc"`, Stand
  `2026-12-20T14:22:12+01:00`, SHA-256
  `55c3879fab06bddbcc6a808f9beb4981e7e48aff454dcbbb40ba3d415a55e3b0`) und
  `.md` (SHA-256 `3c597b9338f96ff099d4a529bb56a2f0a2f081d949ab16edb93db0db1dd3e188`).
  Der Bericht entstand in einem vollständigen Lauf direkt aus dem finalen
  Skript, ohne nachträgliche Normalisierung.
  Die 1.206 `parameter`-Werte, Urteile, Gründe, Erfüllungen und
  Walk-Forward-Kennzahlen stimmen je Symbol exakt mit den `level_reentry`-
  Einträgen aus `artifacts/stufe1-pruefung/lauf-A-utc.json` überein; `AMKR` und
  `AAL` wurden zusätzlich als offizielle Einzelläufe gegen den Bericht geprüft.
- Der Bericht enthält erstmals einen `bindung`-Block mit Manifest
  `run-manifest-A-utc.json` (`704a3551495459944882df467dabbe5ac71a6ac5f85ebcdd35bc60645a147037`),
  `config.toml` (`config_text_sha256_lf`
  `7a5b53ddcea8123ff95c98633c7dedbf69c29c579480d91ab1d189b193ed17c2`),
  Profil `config/stufe1-utc.toml` (`26230fd08ad2981cbf6881cf9ba8cee0496b1709a926ede65f106ac1b3656ae3`),
  Datenordner `daten/stufe1/prepared/h1-utc`, Umrechnungsmanifest
  (`47921e7b822f32ceb50bb8b74a42caa35db5cc61fe299f99c0de3ed5d30e1d65`),
  Kandidatenliste (`8ceae296326c5a3dc23fa19513f4f1e14b3d2f6900b99836a7b81e01e760da42`),
  Qualitätsbericht (`0ce4d3e00d35d09a11e9f86391b4c11be40926cd60af34c3cd03af5f750348a8`)
  und Werkzeug `scripts/level_reentry_versiegelt.py` (`text_sha256_lf`
  `71a95bcaf76e60969c8c634f30e77d5cea473c5cb7680db4d16c2412b0e07431`).
  Die Pfade im Bindung-Block sind relativ; die `datenquelle` ist relativ
  (`daten/stufe1/prepared/h1-utc`, nur Entwicklung bis `2023-12-31`).
- **Hinweis zur Neubindung (PR #436, 20.12.2026, historisch):** Nach einer Codeänderung
  wurden das damals lokale, nicht versionierte Manifest und der Bericht ohne
  Holdout-Öffnung neu erzeugt. Damals band der Bericht Manifest
  `190cbe6578636af2a2f6638f429326aa94855c1e4117e8574af83926b23061b9`;
  JSON-SHA-256
  `972541937cfc7a97bad0716e53e67f0e59c36e7405db17d1ddca1a45a580a29b`,
  Markdown-SHA-256
  `1db43753f01c41acc9400d1d9441147b6231c078a5270f4facd9e7cb0140e545`,
  Stand `2026-12-20T23:02:53+01:00`. Die oben genannten Hashes `704a…`,
  `55c3879…` und `3c597b9…` dokumentieren den ursprünglichen Lauf;
  `lauf-A-utc.json` bleibt an `704a…` gebunden. Holdout und Seite B blieben
  versiegelt.
- **Hinweis zur Neubindung (Zeitzone `Europe/Athens`, 21.12.2026):** Nach der
  Umstellung von `config.toml` auf `[daten] server_zeitzone = "Europe/Athens"`
  wurde das damals lokale, nicht versionierte Manifest auf Basis-Commit `bef5505` neu
  erzeugt (SHA-256
  `711e000361b169b4efbafd10208b01c2041702302763df1ed6c2489cc5957ce0`, 184
  Dateien) und der Bericht ohne Holdout-Öffnung neu erzeugt. Damals band der
  Bericht Manifest `711e0003…` und `config.toml` (`config_text_sha256_lf`
  `fd94383c6fddabc74034917e9544da55e0e1dc612e8bb12f12918e1dbec353cc`);
  JSON-SHA-256 `d56ea268356f3a9333f5d4e441d9fe5169fbf28dc2d32cbf819019ae2472a869`, Markdown-SHA-256 `ec3142109ddea71ee29c17492d1507a498ae077150c01287d2c93468af0be95d`, Stand
  `2026-12-21T11:24:42+01:00`. Ergebnis und Zahlen bleiben unverändert: 162 bestanden, 1.044
  abgelehnt, 417 ohne Parameter, 82.398 Walk-Forward-Trades und 0 Abweichungen
  zu `lauf-A-utc.json`. Die oben genannten Hashes `704a…`, `55c3879…`,
  `3c597b9…`, `190cbe65…`, `97254193…` und `1db43753…` dokumentieren die
  früheren Läufe; `lauf-A-utc.json` und `paare-A-utc.json` bleiben an `704a…`
  gebunden. Holdout und Seite B blieben versiegelt.
- **Hinweis zur Neubindung (OF-Erweiterung, 25.12.2026):** Die damals
  uncommittete OF-Erweiterung in `orakel/kern/strategies.py` änderte den
  Modul-Quelltext und damit die `strategie_version` aller acht bisherigen
  Strategien, ohne die `donchian`-Logik oder das Stufe-1-Raster zu ändern. Das
  damals lokale Manifest wurde
  mit `scripts/stufe1_laufmanifest_utc.py` neu erzeugt (SHA-256
  `802976bd6c442ef86c0c5af606da26b234446cd8c916fe8cb80200d92d88afd3`, 190
  Dateien, Basis-Commit `53a435f`, `arbeitsbaum_uncommittet=true`); der Bericht
  wurde ohne Holdout-Öffnung neu erzeugt und bindet Manifest `802976bd…` sowie
  `config.toml` (`fd94383c…`). JSON-SHA-256
  `9270f9457c15551c0701f54bf3ed8dca433561b347c5b6afe7f454318acaece7`,
  Markdown-SHA-256
  `6f6a5e79c5aae902d194935db6a3d7588f86bda8316ada173fb881c1cdd65050`, Stand
  `2026-12-25T15:23:41+01:00`. Kandidaten, Zusammenfassung und Holdout-Block
  sind mit dem 21.12.-Bericht identisch: 162 bestanden, 1.044 abgelehnt, 417
  ohne Parameter, 82.398 Walk-Forward-Trades und 0 Abweichungen zu
  `lauf-A-utc.json`. Holdout und Seite B blieben versiegelt; `order_freigabe=false`,
  Paper-Sperre, Gates und Richter blieben unverändert. Die früheren Hashes
  `704a…`, `55c3879…`, `3c597b9…`, `190cbe65…`, `97254193…`, `1db43753…`,
  `711e0003…`, `d56ea268…` und `ec314210…` dokumentieren die früheren Läufe.
- **Hinweis zur Neubindung (RSI-Korrektur, 25.12.2026):** Die Korrektur des
  RSI-Randfalls in `orakel/kern/strategies.py` ändert das gesamte
  Strategiemodul und damit die `strategie_version` aller zehn Strategien,
  obwohl nur `rsi_reversion` die Logik ändert. Das Manifest wurde mit
  `scripts/stufe1_laufmanifest_utc.py` gegen den Commit-Codebaum neu erzeugt
  (SHA-256
  `9802939ed5efb8539ee44467e5f7d81af292fb79ef2ce97c66e96bb3da430161`, 190
  Dateien, Basis-Commit `53a435f`, `arbeitsbaum_uncommittet=true`); der Bericht
  wurde ohne Holdout-Öffnung an das neue Manifest neu gebunden und bindet
  Manifest `9802939e…` sowie `config.toml` (`fd94383c…`). JSON-SHA-256
  `ee1587e6826e81b3cc6fa8c0dfe36770dd89a2c8f87d820cccc073329d948823`,
  Markdown-SHA-256
  `182ffc185ce0943df94cb4c5664fb2cfad7f4b834f15131f0fabb1da8d535e7c`, Stand
  `2026-12-25T18:49:34+01:00`. Kandidaten, Zusammenfassung, Regeln und
  Holdout-Block sind mit dem vorherigen Bericht identisch: 162 bestanden,
  1.044 abgelehnt, 417 ohne Parameter, 82.398 Walk-Forward-Trades. OF-Holdout,
  OF-Artefakte, `orakel.db`, `config.toml`, Sperren, Risikogrenzen und Seite B
  blieben unverändert; Holdout und Seite B blieben versiegelt. Die früheren
  Hashes `802976bd…`, `9270f945…` und `6f6a5e79…` dokumentieren den Stand vor
  der RSI-Korrektur.
- **Versionierung (25.12.2026):** Das Laufmanifest
  `artifacts/stufe1-pruefung/run-manifest-A-utc.json`, der Sidecar
  `run-manifest-A-utc.sha256` und der Level-Reentry-Bericht
  (`artifacts/level-reentry-utc/level-reentry-pruefung.json` und `.md`) sind seit
  dem Commit `60ae723` versioniert. Die übrigen UTC-Artefakte (u. a.
  `qualitaet-A-utc.json`, `universum-A-utc.json`, `kandidaten-A-utc.json`,
  `lauf-A-utc.json` und `paare-A-utc.json`) sowie Log und Sicherungen
  bleiben lokal und nicht versioniert. Der Wert `arbeitsbaum_uncommittet=true`
  beschreibt den Erzeugungszeitpunkt.
- Der Top-Level-Block `holdout` setzt `holdout_grenze="2023-12-31"`,
  `entwicklung_bis_exklusiv_utc="2024-01-01T00:00:00Z"`,
  `holdout_beginn_utc="2024-01-01T00:00:00Z"`, `holdout_geoeffnet=false`,
  `holdout_preise_an_richter=false`, `seite_b_geoeffnet=false`. In allen 1.206
  Einträgen sind `holdout.kennzahlen`, `holdout.bestanden`, die K&H- und
  Mehrwert-Felder `null`; `holdout.geoeffnet=false`; `holdout.zeitraum` ist auf
  `von="2024-01-01 00:00:00"` und `bis=""` gesetzt; jede
  `walk_forward_fenster`-Prüfung endet spätestens am 29.12.2023. Im Markdown
  ist die Spalte `Urteil` als `WF-Urteil (Entwicklung)` und `bestanden` als
  Entwicklungsurteil gekennzeichnet; Holdout-Spalten tragen den Zusatz
  `(versiegelt)`. Dasselbe gilt
  für die vier Kostenteststufen: `walk_forward` enthält die Fensterzahlen,
  `holdout` bleibt leer (`null`), `holdout_geoeffnet=false`. Die Zähler
  `achtfach_holdout_positiv` und `schlaegt_kaufen_halten*` sind daher 0.
- Das neue Werkzeug `scripts/level_reentry_versiegelt.py` nutzt
  `stufe1_a_lauf.lade_und_pruefe_symbol` (liest die H1-Datei zeilenweise nur
  bis zur ersten Holdout-Kerze, prüft den Dateidigest und behält nur den
  Zeitstempel der ersten Holdout-Kerze als leere Grenzmarke) und
  `orakel.kern.judge.beurteile_walk_forward` mit der Laufkonfiguration
  `h1_config("config.toml").mit_holdout_grenze("2023-12-31")`. Es ruft
  `pruefe_holdout` nicht auf und lädt weder Holdout-Preise noch Seite B. Die
  Datenklasse wird aus dem gebundenen Kontext oder dem Profil gelesen; fehlt
  sie oder ist das Profil nicht ladbar, bricht der Lauf mit einer klaren
  Fehlermeldung ab (kein stiller Fallback auf eine leere Klasse). Der
  Datenordner wird aus der Manifestbindung abgeleitet; ist er dort nicht
  ableitbar, bricht der Lauf ebenfalls ab. Die Ableitung löst den
  Manifestpfad gegen das Repo auf und lehnt Pfade ausserhalb des Repos sowie
  Manifeste auf Wurzelebene ab. Die
  Markdown-Anpassungen prüfen jede erwartete Textstelle (genau ein Treffer
  beziehungsweise die erwartete Zahl bestandener Überschriften); fehlt eine
  Stelle oder ist sie mehrdeutig, bricht der Lauf mit
  `MarkdownAnpassungFehler` ab, bevor JSON oder Markdown geschrieben werden.
  JSON und Markdown werden zuerst vollständig in temporäre Dateien geschrieben
  und erst danach nacheinander in die Zieldateien übernommen; scheitert das
  Schreiben oder Ersetzen, werden temporäre Dateien entfernt und bestehende
  Berichte wiederhergestellt, sodass keine Teilausgabe zurückbleibt.
  Aufruf: `PYTHONUTF8=1 .venv/Scripts/python.exe
  scripts/level_reentry_versiegelt.py --arbeiter 12`; ohne `--arbeiter` läuft
  es sequenziell, mit `--symbol` für Einzelprüfungen. Der Lauf mit 12 Arbeitern
  dauerte 1.285,7 s. Das neue Skript ist nicht Teil der im A-Manifest
  gebundenen CODE_PFADE-Dateien und ändert keine gebundenen Dateien.
- Das unveränderte, manifestgebundene Werkzeug `scripts/level_reentry_pruefung.py`
  wurde für diesen Bericht nicht verwendet: Sein `pruefe_symbol`-Pfad ruft
  `pruefe_holdout` auf und nutzt den rollierenden 15-%-Holdout aus
  `config.toml`. Der alte 8-Symbol-Bericht `artifacts/level-reentry/` blieb
  unverändert (`level-reentry-pruefung.json` SHA-256
  `7c30cbf077546e3f36bc4c60e2849e1b8d91a5f1acde384be60d926d5e656ed0`,
  `.md` SHA-256 `65e36fd2e4154e815b04426ca9ded49b9cd868a2f85c16edec47d442808ab17a`).
  `config.toml` blieb bei diesem ursprünglichen Lauf unverändert (SHA-256 LF-normalisiert
  `7a5b53ddcea8123ff95c98633c7dedbf69c29c579480d91ab1d189b193ed17c2`),
  ebenso Bestandsdaten und die A-UTC-Artefakte; Seite B wurde nicht gelesen.
  Die spätere Zeitzonenumstellung und Neubindung vom 21.12.2026 steht im
  Hinweis zur Neubindung oben.

## Offene Punkte

1. **Order-Flow-Daten:** Eine Prüfung der Absorption braucht Tick- oder
   Orderbuchdaten. Die sind nicht Teil von Stufe 1.
2. **Ziel-Ausführung:** Ein Limitverkauf am Ziel wäre genauer als der
   Verkauf zur folgenden Eröffnung. Der Backtest kennt keine Limitorder.
3. **Mehr Symbole:** Die ursprüngliche Stichprobe umfasste 8 US-Werte; der
   breitere UTC-Lauf auf Seite A mit 1.206 Symbolen ist abgeschlossen. Seite B
   bleibt versiegelt; weitere Prüfungen ändern die Regeln nicht.
