# CLI-Referenz

**Stand:** 1. Januar 2027. Diese Tabelle ist die lesbare Quelle für die
Befehle und Optionen aus `orakel/__main__.py`. `scripts/pruefe_doku_drift.py`
vergleicht sie mit dem Parser und den Befehlsbeispielen in `README.md`; eine
fehlende oder unbekannte Option ist ein Befund mit Datei und Zeile.

Der Aufruf lautet `python -m orakel <Befehl> [Optionen]`. `--config` gilt
global vor dem Befehl; einzelne Befehle führen ihn zusätzlich in ihrer
Optionsliste.

| Befehl | Optionen |
|---|---|
| `(global)` | `--config` |
| `daten` | `--csv`, `--symbol`, `--zeitrahmen`, `--server-zeitzone`, `--server-versatz`, `--server-versatz-stunden`, `--kerzen`, `--frisch`, `--max-alter-stunden` |
| `datenakte` | `--symbol`, `--zeitrahmen`, `--nur-pruefen`, `--json` |
| `transport-bootstrap` | `--symbol`, `--zeitrahmen` |
| `pruefen` | `--modus`, `--quelle`, `--bericht`, `--ohne-konferenz`, `--mit-spider`, `--frisch`, `--max-alter-stunden` |
| `strategie-bericht` | `--config`, `--db`, `--quelle`, `--symbol`, `--ausgabe` |
| `robustheit` | `--db`, `--kandidat`, `--laeufe`, `--seed` |
| `validierung` | `--pruefen`, `--db`, `--config`, `--json` |
| `serve` | `--host`, `--port`, `--takt` |
| `spider` | – |
| `crawler` | `--lauf`, `--start-url`, `--max-seiten`, `--max-tiefe`, `-v`, `--ausfuehrlich`, `--id`, `--antwort`, `--von`, `--notiz` |
| `paper` | – |
| `demo-handel` | `--json`, `--ohne-lernen` |
| `paper-diagnose` | `--db`, `--fenster`, `--min-trades`, `--json` |
| `paper-nachweis` | `--db`, `--registrieren`, `--strategie`, `--symbol`, `--mindest-effekt`, `--sigma`, `--min-trades`, `--alpha`, `--beta`, `--json` |
| `familie` | `--db`, `--json` |
| `familie-bestaetigung` | `--entwicklung`, `--holdout`, `--json` |
| `holdout-ergebnisse` | `--entwicklung`, `--roh`, `--ausgabe`, `--json` |
| `stufe2-trockenlauf` | `--entwicklung`, `--manifest`, `--db`, `--json` |
| `holdout` | `--bericht`, `--db`, `--json` |
| `schattenbuch` | `--db`, `--json` |
| `experiment` | `--db`, `--registrieren`, `--symbol`, `--strategie`, `--parameter`, `--zeitrahmen`, `--holdout-budget`, `--titel`, `--hypothese`, `--json` |
| `daemon` | `--mit-spider` |
| `betrieb` | `--json` |
| `konferenz` | `--frisch`, `--max-alter-stunden` |
| `status` | – |
| `hud-pnl` | `--db`, `--alle`, `--json` |
| `unternehmen` | `--status`, `--max-tasks` |
| `stopp-aufheben` | `--bestaetigen` |
| `migration` | `--status`, `--zurueck`, `--bestaetigen` |

`crawler` verlangt zusätzlich die Position `aktion` mit `start`, `fortsetzen`,
`stand`, `freigaben`, `freigabe` oder `weiterleiten`. Die Hilfe jedes Befehls
zeigt die Bedeutung und Standardwerte der Optionen:

```bash
python -m orakel --help
python -m orakel daten --help
```
