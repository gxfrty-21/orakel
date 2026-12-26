# Ausstiegs-Nachprüfung: Schlusskurs-Ziel gegen Limit-Fill

**Status:** Read-only-Diagnose auf den bereits verwendeten Entwicklungsdaten
(`< 2024-01-01`), abgeschlossen am 25.12.2026. Keine Regel- oder
Parameteränderung, kein neuer Kandidat, kein Holdout, keine Seite B, keine
neuen Downloads, `order_freigabe` bleibt `false`. Bericht:
`artifacts/ausstieg-nachpruefung/ausstieg-nachpruefung.json` und
`artifacts/ausstieg-nachpruefung/ausstieg-nachpruefung.md`.

**Hinweis zur Bindung (25.12.2026, RSI-Korrektur):** Der vorhandene Bericht
wurde vor der RSI-Korrektur erzeugt; er bindet den Level-Reentry-Bericht
`d56ea268…` und `orakel/kern/strategies.py` (roh `a7ae0911…`, Stand
`2026-12-25T11:18:23+01:00`). Die Zahlen bleiben historische Evidenz; der
Bericht wurde nicht neu gebunden. Nach der RSI-Korrektur erwartet
`scripts/ausstieg_nachpruefung.py` den neuen Level-Reentry-Bericht
(`ee1587e6…`) und den neuen Kern-Hash (`8b620113…`); für ein neu gebundenes
Artefakt muss das Skript mit `--arbeiter 12` erneut laufen.

## Fragestellung

Die bisherigen Backtests erkennen ein Ziel erst am Schlusskurs und verkaufen
dann zur nächsten Eröffnung; Stops lösen dagegen innerhalb der Kerze aus. Die
Diagnose beziffert für `level_reentry`, `hvn_absorption`, OF-1 und OF-2, wie
stark die bisherigen Ergebnisse dadurch benachteiligt sind. Dafür wird
derselbe Trade zusätzlich mit einem Limit-Fill simuliert, sobald das Ziel
innerhalb einer Kerze berührt wird.

## Datenbasis und Validierung

- Grundlage ist das gebundene A-Fenster-Manifest
  `artifacts/paper-testplan/a-fenster-2024-2026-manifest.json` (1206 Symbole).
  Gelesen werden nur Zeilen mit Zeitstempel `< 2024-01-01T00:00:00Z`; die erste
  Holdout-Zeile dient ausschliesslich als Grenze und wird nicht geparst.
- `level_reentry` und `hvn_absorption` nutzen die volle Entwicklungsreihe;
  OF-1/OF-2 nutzen wie der OF-Bericht nur O-post-Zeilen ab 2014-11-24.
  Geprüft wurden Datei-SHA, Spalten, Entwicklungszähler und Entwicklungszeilen
  für 1025 Symbole mit gebundenen Walk-Forward-Aufgaben.
- Die geprüften Trades sind die offiziellen Walk-Forward-Trades aus
  `artifacts/level-reentry-utc/level-reentry-pruefung.json`,
  `artifacts/stufe1-pruefung/lauf-A-utc.json` und
  `artifacts/paper-testplan/of-entwicklung-walk-forward.json`. Die
  HVN-Fenster werden mit derselben deterministischen Fensterwahl ohne Holdout
  reproduziert. Die Baseline stimmt in allen vier Strategien exakt mit den
  gebundenen Berichten überein: 140 798 Trades und 4 854 925,65 USD Netto.
- Geprüft: `scripts/ausstieg_nachpruefung.py`, fokussierte Tests in
  `tests/test_ausstieg_nachpruefung.py`. Konfiguration und Kernregeln sind
  unverändert; die gebundenen Datei-Hashes stehen im JSON-Bericht.

## Annahmen

- **Gepaarte Analyse:** Einstieg, Stückzahl, Stop und alle Nicht-Ziel-Ausstiege
  bleiben je Trade unverändert. Nach einem früheren Ziel-Fill wird innerhalb
  desselben ursprünglichen Signals nicht neu eingestiegen.
- **Zielpreis:** bei `level_reentry` das obere Level der `lookback`-Kerzen vor
  dem Einstiegssignal; bei `hvn_absorption` `close + tp_r × (close − stop)`;
  bei OF-1/OF-2 `close + 2 × (close − stop)`. Der Preis wird am ursprünglichen
  Einstiegssignal festgeschrieben, auch wenn ein Testfenster mitten in der
  Haltung beginnt.
- **Limit-Fill:** Das Ziel gilt als gefüllt, sobald `high >= Zielpreis` im
  gehaltenen Zeitraum. Im Basismodell füllt das Limit exakt zum Zielpreis ohne
  zusätzliche Slippage. Provision und Seitenkosten bleiben wie bisher
  (`0,005 USD` je Stück, mindestens `1,00 USD` je Seite); Einstieg, Stop und
  Signal-Ausstieg bleiben bei `2 bps` Slippage je Seite. Eine Sensitivität
  rechnet zusätzlich `2 bps` auf den Limit-Fill.
- **Stop-vor-Ziel:** In derselben Kerze hat der Stop Vorrang. Zusätzlich wird
  Ziel-vor-Stop gerechnet. Entscheidend mehrdeutig ist ein Trade, bei dem der
  erste Stop-Treffer und der erste Ziel-Touch auf dieselbe Kerze fallen. Rohe
  mehrdeutige Kerzen sind alle Kerzen im gehaltenen Zeitraum, in denen
  `high >= Ziel` und `low <= Stop` gleichzeitig gilt, auch nachrangige nach
  einem früheren Ziel-Touch.
- Die letzte Kerze eines Testfensters bleibt wie bisher ein erzwungener
  Schlusskurs-Ausstieg; ein Ziel-Touch auf dieser letzten Kerze wird nicht als
  Limit-Fill gewertet und nicht separat gezählt. Die Haltedauer zählt in Bars
  ab Einstiegsbar. Netto je Trade wird auf Cent gerundet; Trefferquote = Anteil
  Trades mit Netto > 0; Erwartungswert = Summe Netto / Anzahl Trades.

## Ergebnis

| Strategie | Trades | Treffer alt % | EW alt USD | Treffer Stop-zuerst % | EW Stop-zuerst USD | ΔEW Stop-zuerst | EW Ziel-zuerst USD | ΔEW Ziel-zuerst |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `level_reentry` | 82 398 | 14,7 | +52,78 | 15,4 | +10,79 | −41,99 | +11,00 | −41,78 |
| `hvn_absorption` | 1 781 | 38,0 | +36,29 | 40,9 | +16,29 | −19,99 | +17,07 | −19,22 |
| OF-1 | 42 348 | 34,0 | +7,41 | 37,3 | −5,28 | −12,69 | −3,02 | −10,43 |
| OF-2 | 14 271 | 34,2 | +8,94 | 37,4 | −5,30 | −14,24 | −3,96 | −12,90 |
| **Gesamt** | **140 798** | **22,8** | **+34,48** | **24,6** | **+4,40** | **−30,09** | **+5,35** | **−29,14** |

- **Netto gesamt:** alt 4 854 925,65 USD; Limit Stop-zuerst 618 970,35 USD
  (Δ −4 235 955,30 USD); Limit Ziel-zuerst 752 593,92 USD
  (Δ −4 102 331,73 USD).
- **Trefferquote und Erwartungswert:** Die Trefferquote steigt durch den
  Limit-Fill in allen Strategien leicht (gesamt +1,8 pp Stop-zuerst), der
  Erwartungswert fällt aber deutlich. Der Limit-Fill rettet einige Trades vor
  dem Stop, kappt aber die grossen Läufe bei 2R; der bisherige Ausstieg nach
  bestätigendem Schluss und zur nächsten Eröffnung nimmt diese Läufe mit.
- **Reihenfolge Stop/Ziel:** Entscheidend mehrdeutig sind 383 Trades
  (0,27 %); zusätzlich gibt es 455 rohe mehrdeutige Kerzen (0,32 % bezogen auf
  Trades, inklusive nachrangiger Überlappungen). Der Unterschied Ziel-zuerst
  minus Stop-zuerst beträgt gesamt +0,95 USD je Trade und +133 623,57 USD
  Netto; am grössten ist er bei OF-1 (+2,26 USD je Trade). Die Reihenfolge
  dreht das Vorzeichen des Gesamteffekts nicht.
- **Slippage-Sensitivität (`2 bps` zusätzlich auf dem Limit-Fill):** Gesamt
  +3,46 USD (Stop-zuerst) beziehungsweise +4,40 USD (Ziel-zuerst) je Trade;
  alle Strategien bleiben deutlich unter dem alten Erwartungswert.

## Folgerung

Die Ausgangsvermutung wird für diese Daten nicht bestätigt: Die bisherigen
Backtests sind durch die Schlusskurs-Zielerkennung nicht benachteiligt; die
mechanische Asymmetrie wirkt per Saldo **zugunsten** des bisherigen Ausstiegs.
Ein Limit-Fill beim Ziel-Touch verschlechtert den Erwartungswert in allen vier
Strategien deutlich und macht OF-1 sowie OF-2 sogar netto negativ, obwohl die
Trefferquote steigt. Die Reihenfolge-Annahme Stop/Ziel und zusätzliche
Slippage auf dem Limit ändern daran nichts. Daraus folgt keine Änderung der
eingefrorenen Regeln und kein neuer Kandidat; Holdout und Seite B bleiben
versiegelt.

**Grenze:** Ziel-Touches auf der letzten erzwungenen Bewertungskerze eines
Testfensters sind nicht als Limit-Fill modelliert; die Diagnose bezieht sich
auf intrabar berührte Ziele in den davorliegenden gehaltenen Kerzen.

## Reproduktion

```bash
PYTHONUTF8=1 .venv/Scripts/python.exe scripts/ausstieg_nachpruefung.py --arbeiter 12
PYTHONUTF8=1 .venv/Scripts/python.exe -m pytest tests/test_ausstieg_nachpruefung.py -q
./.venv/Scripts/python.exe -m ruff check scripts/ausstieg_nachpruefung.py tests/test_ausstieg_nachpruefung.py
```
