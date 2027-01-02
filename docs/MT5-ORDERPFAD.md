# MT5-Orderpfad: Planung, Demo-Freigabe und Echtgeld-Sperre

**Stand:** 1. Januar 2027
**Status:** Orderplanung implementiert; **Echtgeld-Orders bleiben gesperrt**.
Der Demo-Order-Weg ist ausschliesslich für das verifizierte MT5-Demo-Konto
5060216872 auf `MetaQuotes-Demo` freigegeben (Owner-Entscheid Gianluca).

## Warum es diesen Baustein gibt

ORAkel importiert MT5-Daten und kann Broker-Aufträge prüfbar vorbereiten:
Volumenschritt, Mindestvolumen, Stop-Level, Füllungsart und
Stop-/Take-Profit-Abstand werden gegen echte Symbol-Metadaten validiert.
Die Orderplanung in `orakel/kern/mt5_orders.py` baut den vollständigen
`order_send`-Request, ruft `order_send` aber selbst nicht auf.

## Freigabe nur für das Demo-Konto

Die harte Policy-Sperre `[paper] order_freigabe = false` in `config.toml`
bleibt unverändert; sie ist unter anderem in versiegelten Prüfsummen
gebunden. Die ausdrückliche Demo-Freigabe steht in `demo.toml` neben der
Konfiguration:

```toml
[demo]
order_freigabe = true
konto_id = 5060216872
server = "MetaQuotes-Demo"
kontotyp = "demo"
```

Fehlt `demo.toml`, ist `order_freigabe` nicht `true` oder passen Konto-ID,
Server oder Kontotyp nicht, bleibt der Demo-Weg gesperrt (fail closed).
Jede Abweichung setzt die Freigabe auf `false` und nennt den Grund.

## Schutzschranken vor jedem Senden

Die Freigabekette in `orakel/demo_order.py` und der Sende-Adapter
`sende_demo_request` prüfen in dieser Reihenfolge:

1. Demo-Freigabe aus `demo.toml` (an Konto 5060216872 und `MetaQuotes-Demo`
   gebunden).
2. Echtgeld-Sperre ist aktiv (`echtgeld_gesperrt = true`).
3. Kontoart: `kontotyp = demo`, `demo = true`, `trade_mode = 0`
   (`konto_ist_demo` in `orakel/mt5_konto.py`).
4. Konto-ID und Server entsprechen dem erwarteten Demo-Konto
   (`pruefe_konto`).
5. Request-Form: nur Marktausführung (`TRADE_ACTION_DEAL`), nur Kauf oder
   Verkauf, positives Volumen und Preis, Kauf nur mit Stop unter dem Preis.
6. **Unmittelbar vor jedem `order_send`** liest der Adapter `account_info()`
   erneut und wiederholt die Kontoart- und Kontoprüfung. Bei Echtgeld-,
   Wettbewerbs-, unbekanntem oder abweichendem Konto wird nichts gesendet und
   `DemoOrderGesperrtError` ausgelöst.

Es gibt keinen Echtgeld-Gateway; `PaperOrderGateway` lehnt jeden Sendeversuch
weiter mit `PaperOnlyError` ab. Risikogrenzen, Hebel und bestehende
Handelsregeln sind unverändert.

## Demo-Takt nach den bestehenden Regeln

`orakel/demo_handel.py` führt den Demo-Takt aus (`orakel demo-handel`, im
Dauerbetrieb der Job `demo`). Er nutzt dieselben Regeln wie der Paper-Takt:

- aktive Auswahl (`auswahl`) und Validierung;
- M15-Kerzen vom laufenden MT5-Terminal, Server-Wandzeit in UTC umgerechnet,
  nur die letzte **abgeschlossene** Kerze ist Signalgrundlage;
- Signal der Strategie auf der letzten abgeschlossenen Kerze, nur Long;
- ATR-Stop (`atr_stop_multiple * ATR 14`), `positionsgroesse` und
  `Risikomanager.pruefe` mit denselben Grenzen;
- Datenqualität wie im Paper-Takt (`pruefe_daten`: OHLC, Duplikate, Raster,
  Mindestkerzen; Warnungen wie Lücken oder Sprünge sperren nicht zusätzlich);
- eine Position je Symbol; manuelle Positionen auf demselben Symbol blockieren
  neue Einstiege und werden nicht automatisch geschlossen;
- Strategiebindung je Position in SQLite (`demo_positionen`), damit ein
  Auswahlwechsel die Ausstiegsstrategie offener Positionen nicht verändert;
- Ausstieg per neutralem Signal (Verkauf der Bot-Position mit Magic 100001),
  Broker-Stop bleibt gesetzt; ein ungültiges (NaN) Signal verkauft nicht;
- Aktualitätsgrenze `kurs_max_alter_stunden` (M15: 4 h).

Nach einem Demo-Verkauf aktualisiert der Dauerbetrieb die Selbstlernschleife
aus den geschlossenen MT5-Demo-Trades; `orakel demo-handel` berechnet die
Loop-Gewichte nach jedem Takt neu. Ohne geschlossene echte Trades werden keine
Gewichte gespeichert.

## Dauerbetriebstakt ab Montag

Der Dauerbetrieb der Vorschau folgt dem Zeitplan in `takt.toml` neben
`config.toml`: `[takt]` mit `aktiv_ab` und `zeitzone`. Für diese Kopie ist
`aktiv_ab = "2027-01-04T08:00:00+01:00"` gesetzt (Montag, 4. Januar 2027,
08:00 Uhr Schweizer Zeit, vor Börsenöffnung um 15:30 Uhr). Vorher führt
`serve` keinen Takt und keinen Job aus; `/api/betrieb`, die Betriebsansicht und
das Cockpit melden „geplant“. Ab diesem Zeitpunkt läuft der Job `demo` im
60-Sekunden-Takt mit. Ein ungültiger Zeitplan sperrt den Takt (fail closed).
Einmalige Befehle wie `orakel demo-handel` sind davon nicht betroffen.

## Abnahme

| Schritt | Ergebnis |
|---|---|
| Orderplanung, Füllungsart, Volumennormalisierung | mit Tests und Fake-MT5 geprüft |
| Demo-Freigabe nur für 5060216872 / MetaQuotes-Demo | Tests decken Demo, Echtgeld, Contest, unbekannt, abweichendes Konto und Kontowechsel vor dem Senden ab |
| Erster Live-Demo-Takt am 1. Januar 2027 | 0 Trades: kein Kaufsignal auf US500 und US500-Handel im Terminal ausgesetzt (Feiertag, `trade_mode = 0`, `order_check` 10017) |
| Dauerbetriebstakt | geplant ab Montag, 4. Januar 2027, 08:00 Uhr Schweizer Zeit; vorher kein Lauf |
| Echtgeld-Order | **nicht gesendet** (gesperrt, kein Pfad) |

## Was dieser Baustein nicht leistet

- Keine Echtgeld-Orderausführung, keine Retries gegen den Broker, keine
  Teilfüllungsbehandlung.
- Keine automatische Symbol-Suffix-Erkennung.
- Keine Aussage über Strategiequalität oder Profitabilität.
- Keine Short-Strategien und keine Änderung der bestehenden Risikoregeln.
