# Prüfung: tradespecs.dev (freie Regeln und Lookahead-Test)

**Stand:** 25.12.2026
**Quelle:** [tradespecs.dev](https://tradespecs.dev/), Katalogstand Changelog v2.4
(25.12.2026; Kopfzeile v2.3, 41 Specs, 388 Tests).
**Rahmen:** Nur frei zugängliche Inhalte gelesen. Kein Konto, kein Abo, keine
Kosten, kein fremder Code übernommen. Kein Lauf auf 2022–2023, kein Öffnen von
A-Fenster 2024–2026 oder Seite B. Keine Änderung an Sperren, Risikogrenzen,
`config.toml` oder `orakel.db`; kein Commit, Push oder PR.

## 1. Was die Seite frei zeigt

Die Seite beschreibt Regeln als OHLC-Ungleichungen mit Kerzenindex und nennt
den Zeitpunkt, ab dem eine Regel bekannt ist. Frei sind sechs SMC-Specs mit
Regel und Skizze:

- **Fair Value Gap (FVG):** Dreikerzen-Lücke; bullisch `low[i] > high[i-2]`,
  bärisch `high[i] < low[i-2]`. Kerze `i-1` ist nur Kontext, keine eigene
  Bedingung. Die Lücke ist erst mit Schluss von Kerze `i` bekannt. Gleiche
  Dochtstände sind keine Lücke; die Verfüllung wird über Docht oder Schluss
  vorab festgelegt.
- **Market Structure Break (MSB):** Swing-Hoch bei `i` ist erst bei `i+R`
  bestätigt, wenn `high[i]` strikt über den `R` Kerzen links und rechts liegt.
  Bruch per Schluss über dem letzten bestätigten Swing-Hoch bzw. unter dem
  letzten bestätigten Swing-Tief. Unbestätigte Swings dürfen nicht gebrochen
  werden; der gebrochene Swing ist danach verbraucht. Ein reiner Dochtbruch
  zählt nicht.
- **Break of Structure (BOS):** braucht einen bestehenden Trendzustand aus dem
  letzten akzeptierten Strukturbruch. Der erste Bruch heisst Initialisierung,
  nicht BOS. BOS bestätigt den Trend in Trendrichtung und dreht ihn nicht; ein
  Bruch gegen den Trend ist CHoCH. Auch hier zählt nur der Schlusskurs.
- **Order Block:** letzte Gegenkerze vor einer Bewegung, die per Schluss einen
  bestätigten Swing bricht. Bullisch: letzte Kerze mit `close < open` vor dem
  Aufwärtsbruch; bärisch: letzte Kerze mit `close > open` vor dem Abwärtsbruch.
  Zone ist Hoch bis Tief dieser Kerze; sie ist erst mit dem Bestätigungsschluss
  bekannt. Ein Schluss jenseits der Zone invalidiert sie; ein Docht hindurch mit
  Schluss zurück ist ein Sweep, keine zwingende Invalidierung.
- **Liquidity Sweep (BSL/SSL):** Level früherer Kerzen-Hochs/Tiefs werden mit
  dem Docht über- bzw. unterschritten und die Kerze schliesst wieder darunter
  bzw. darüber. Gleichstände sind nur eine Berührung, kein Sweep; ein Schluss
  jenseits des Levels ist Bruch oder Akzeptanz. Ein optionaler Swing-Filter
  muss erklärt werden. Die Seite nennt den Sweep ausdrücklich einen Baustein,
  keine eigenständige Strategie.
- **HTF Bias & Premium / Discount EQ:** bestätigte Swing-Hochs und -Tiefs
  spannen eine Dealing Range; EQ ist der Mittelpunkt. Preis über EQ ist
  Premium, darunter Discount, genau auf EQ Gleichgewicht. Bias kommt vom
  letzten Strukturbruch im höheren Zeitrahmen; die Lage ist nur ein Filter.
  Ein Schluss ausserhalb der Range baut Range und EQ neu auf.

Ebenfalls frei sind ein Verzeichnis von 31 GitHub-Repositories und ein
Prop-Firm-Vergleich. Beide wurden für die Regelprüfung nicht ausgewertet und
nicht übernommen; sie liefern keine OHLC-Regel für unsere Detektoren.

**Hinweis:** Im aktuellen Katalog ist **Change of Character (CHoCH)** als `pro`
markiert, nicht als frei. Die CHoCH-Regel wurde daher nicht gelesen; bekannt
ist nur die Abgrenzung in den freien BOS/MSB-Regeln.

Für die Prüfung nennt die Startseite drei Kontrollen pro Regel: positiver
Auslöser, negativer Randfall und strikte `bars[:i+1]`-Lookahead-Invarianz. Der
Testcode der Seite liegt im freien Bereich nicht offen; der folgende Test ist
selbst geschrieben und nur an diese öffentlich beschriebene Methode angelehnt.

## 2. Vergleich mit unseren Detektoren

Keiner unserer Detektoren ist mit einer der sechs Definitionen identisch.
Zusätzlich gilt: **ORB ist nicht implementiert.** ORB steht nur als Vorschlag
in der [Video-Auswertung](video-auswertung-trading.md) (erste zwei
15-Minuten-Kerzen, Schluss ausserhalb, Stop am Range-Ende); es gibt keinen
Detektor in `orakel/`, `scripts/` oder `tests/`. Damit ist ORB auch keine
Vergleichs- oder Testbasis.

| tradespecs-Begriff | Nächster eigener Detektor | Wichtigste Abweichungen und Randfälle |
|---|---|---|
| FVG | keiner; `hvn_absorption` nutzt zwar das Wort Imbalance, meint aber eine bärische Kerze an einer Volumenprofil-Zone, keine Dreikerzen-Lücke. | Keine Dreikerzen-Regel, keine Lücke aus `high[i-2]`/`low[i]`, keine CE-Mitte, kein FVG-Füllen oder Verbrauchen. |
| Order Block | keiner; `hvn_absorption` nutzt eine HVN-Zone, `level_reentry` ein rollierendes N-Kerzen-Tief. | OB verlangt letzte Gegenkerze vor einem bestätigten Strukturbruch und ist erst mit dem Bruchschluss bekannt. Unsere Zonen entstehen ohne bestätigten Swing und ohne Strukturbruch; Invalidation per Schluss unter/über der Zone fehlt. |
| MSB | `h1_retest`, entfernt `donchian`. | `h1_retest` nimmt das höchste Hoch der letzten `N` Kerzen, nicht einen bei `i+R` bestätigten Swing. Es braucht danach Berührung und Bestätigungsschluss innerhalb eines Retest-Fensters; MSB ist ein reines Schlussereignis, verbraucht den Swing und kennt keine Retest-Pflicht. `donchian` nutzt rollierende Hochs/Tiefs und einen Haltezustand, keine Swing-Bestätigung und kein Verbrauchen. |
| BOS | `h1_retest`, `donchian`. | BOS setzt Trendzustand und INIT-Regel voraus und dreht den Trend nicht; gegen den Trend wäre es CHoCH. `h1_retest` und `donchian` kennen keinen Trendzustand und kein INIT/CHoCH-Label. `h1_retest` feuert nach Ausbruch plus Retest; BOS feuert nur am Bruchschluss in Trendrichtung. |
| Liquidity Sweep | `of1_sweep`, entfernt `level_reentry`. | `of1_sweep` ist am nächsten: Long-Sweep unter das Tief der letzten `L` Kerzen (L=20/40/55), Schluss zurück darüber, Stop 0,25 ATR, Ziel 2R, max. 24 H1-Kerzen. Aber: nur rollierendes Minimum, nicht jede frühere Kerze als Referenz; nur Long/SSL, kein BSL; Level verfällt mit dem Rollfenster statt bis zum Schluss jenseits des Levels zu bleiben; kein optionaler Swing-Filter; fertige Strategie statt Baustein. `level_reentry` nutzt `low <= Level` (Gleichstand zählt) und ein rollierendes Support-Level, Ziel am gegenüberliegenden N-Kerzen-Hoch und ATR-Sperre nach Stop/Levelbruch; der Liquidity Sweep verlangt striktes Unterschreiten, Gleichstand ist nur Berührung, und definiert weder Stop noch Ziel. |
| HTF Bias & Premium/Discount EQ | keiner; `trend_regime` ist ein EMA-Trendfilter. | Keine Dealing Range aus bestätigten Swings, kein EQ-Mittelpunkt, kein Premium/Discount-Filter und kein HTF-Strukturbruch. |
| CHoCH | keiner (Regel auf der Seite kostenpflichtig). | Keine Regel gelesen, keine Gleichsetzung möglich. |

Die übrigen Detektoren (`of2_lvn`, `ema_cross`, `rsi_reversion`, `momentum`)
haben keine nähere Entsprechung unter den sechs Price-Action-Begriffen;
`of2_lvn` nutzt eine LVN-Zone, die anderen drei Indikator- oder
Momentum-Regeln. `ema_cross` und `trend_regime` verwenden EMA, `rsi_reversion`
verwendet RSI (siehe unten).

### Mathematik-Specs RSI und EMA

Die freien Mathematik-Specs nennen für **EMA** die Rekursion
`EMA_t = alpha * close_t + (1 - alpha) * EMA_{t-1}` mit `alpha = 2/(n+1)` und
verlangen eine deklarierte Startart (erster Schluss oder SMA der ersten `n`
Schlüsse). Unsere `_ema` nutzt pandas-EWM mit `adjust=False`, dieselbe Rekursion
mit Start beim ersten Schluss; durch `min_periods=spanne` liefert sie erst ab
dem `spanne`-ten Schluss Werte. Die Seite beschreibt das Maskieren der ersten
Werte nicht ausdrücklich. Für **RSI** nennt die Seite Wilder-Glättung
`avg = (prev_avg * (n - 1) + current) / n`, `RSI = 100 - 100/(1+RS)` und die
Randfälle: beide Durchschnitte null → 50, nur Verlust null → 100; einen
Startwert legt die freie Beschreibung nicht weiter fest. Unsere `_rsi` bildet
die Rekursion mit pandas-EWM ab, beginnt mit der ersten Rendite und maskiert
die ersten `periode` Werte. Der zuvor belegte Randfall (null Verlust und
positiver Gewinn ergab durch `fillna(50.0)` den Wert **50** statt **100**) ist
seit der Korrektur vom 25.12.2026 behoben: null Verlust und positiver Gewinn
ergeben **100**, beide Durchschnitte null **50**, null Gewinn und positiver
Verlust **0**. `tests/test_rsi.py` deckt diese Randfälle ab; `rsi_reversion`
erbt das Verhalten. Die Korrektur war eine bewusste Codeänderung mit
Neubindung von Manifest und Level-Reentry-Bericht (siehe
[STUFE1-A-UTC-LOADER.md](STUFE1-A-UTC-LOADER.md)).

Gemeinsam ist allen unseren sauberen Detektoren nur die Zeitkonvention:
Signale entstehen aus abgeschlossenen Kerzen und der Backtest eröffnet zur
Folgekerze. Das ist eine Ausführungsregel, keine Übereinstimmung der
Definitionen. Kerzenzählung, Bestätigungsverzögerung, Gleichstände,
Verbrauch/Invalidierung und Stop-/Zielregeln unterscheiden sich wie oben.

## 3. Nachgebauter Lookahead-Test

Der Test in `tests/test_lookahead_invarianz.py` prüft die strengere
Präfix-Invarianz: Für jede Kerze `i` wird der Detektor auf der Vollreihe und
auf `bars[:i+1]` gerechnet. Alle Ausgaben bis `i` (Ziel und Stop) müssen exakt
gleich sein. Jede Abweichung ist eine Verletzung. Zusätzlich muss der Detektor
auf der Testreihe mindestens ein Signal liefern, damit der Test nicht leer
besteht.

Geprüft am 25.12.2026 mit rein synthetischen Kerzen:

```bash
./.venv/Scripts/python.exe -m pytest tests/test_lookahead_invarianz.py -q
```

Ergebnis: **5 passed, 1 warning** (unter einer Sekunde).

- Bestanden: `level_reentry`, `h1_retest`, `of1_sweep`, `donchian`.
- Absichtlich fehlerhafte Gegenprobe `_detektor_mit_zukunft`: Bar `i` nutzt den
  Schlusskurs von Bar `i+1`. Sie fällt durch; die erste Verletzung liegt bei
  Präfix `bars[:1]`.

Der Test belegt nur Kausalität (keine Zukunftsdaten), nicht die inhaltliche
Richtigkeit einer Regel und keine Rentabilität.

## 4. Ergebnis: was bringt die Seite, was übernehmen wir?

**Was sie bringt:** Klare, kurze Regeln mit Indexgrenzen, Gleichstands- und
Invalidierungsfällen sowie den Zeitpunkt „wissen wir erst nach Kerzenschluss“.
Das ist als Formulierungs- und Prüfstandard nützlich. Dazu kommen die freie
GitHub-Liste (31 Repos) und der Prop-Firm-Vergleich; beides ist für unsere
Detektorfrage nur Randinformation. Es sind Definitionen eines jungen Katalogs
(Dezember 2026), keine belegten Handelsvorteile; ein grosser Teil ist
kostenpflichtig.

**Was wir übernehmen:** Den Kausalitätstest als dauerhaften Regressionstest
(`tests/test_lookahead_invarianz.py`) und die Gewohnheit, bei neuen Detektoren
Kerzenzählung, strikte/unklare Gleichstände, Bestätigungsverzögerung,
Verbrauch und Knowability ausdrücklich zu notieren.

**Was wir nicht übernehmen:** Kein Bezahlplan, keine fremden Python-/Pine-
Snippets (keine Lizenz auf der freien Seite erkennbar), keine neuen Strategien
oder Detektoren aus FVG, OB, BOS, CHoCH oder HTF Bias, keine Änderung an
bestehenden Regeln, Risikogrenzen oder `config.toml`, keine Datenläufe und
keine Gleichsetzung mit Level-Reentry, H1-Retest, OF-1, Donchian oder ORB.

**Lohnt sich der Test?** Ja. Er ist kurz, braucht keine Marktdaten, passt in
die CI und zeigt sowohl bei den vorhandenen Detektoren als auch bei einer
absichtlichen Zukunftsschau-Probe ein klares Ergebnis. Er ersetzt aber keine
Inhaltsprüfung und keine Backtests.
