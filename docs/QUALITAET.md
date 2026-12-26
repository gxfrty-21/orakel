# Qualitätstor: Lint, Typen und Coverage

Drei eigene CI-Jobs in `.github/workflows/tests.yml` prüfen den Code, ohne die
bestehenden Tests anzutasten: `ruff`, `mypy` und `Coverage Handelskern`. Jeder
Job lässt sich lokal mit denselben Befehlen nachvollziehen.

## ruff

`ruff.toml` aktiviert drei Regelsätze:

| Regel | Bedeutung |
|---|---|
| `BLE001` | `except Exception`/`except BaseException` ohne Not |
| `S110` | `try`/`except`/`pass` schluckt den Fehler still |
| `S` | Sicherheitsregeln aus flake8-bandit (SQL, `subprocess`, `urlopen`, XML …) |

Lokal:

```bash
.venv/bin/python -m ruff check .
```

`assert` ist in `tests/` das Prüfmittel und deshalb dort von `S101`
ausgenommen. Für die Sicherheitsregeln trägt jede Fundstelle eine
`# noqa: <Regel> - <Grund>`-Zeile; die Gründe nennen die tatsächliche
Absicherung, etwa «nur `?`-Platzhalter, Werte als Parameter» bei
`S608`.

### Altbestand bei `BLE001`/`S110`

23 Module aus der Zeit vor diesem Tor fangen bewusst breit ab: Ein Fehler in
einer Quelle, einem Job oder einer Ansicht darf den übrigen Ablauf nicht
beenden. Diese Module stehen als Schuldenliste in `ruff.toml` unter
`per-file-ignores`; die Liste soll schrumpfen. Nicht ausgenommen sind
`orakel/kern/`, alle Tests, alle Skripte ausser den Soak-Werkzeugen und jedes
neue Modul. Ein neuer blinder Fang in einem nicht gelisteten Modul lässt den
Job scheitern.

## mypy

`mypy.ini` prüft die vier Kernmodule (`orakel/kern/paper.py`, `risk.py`,
`backtest.py` und `judge.py`) und die vier Evidenzmodule
(`orakel/evidenz.py`, `orakel/holdout.py`, `orakel/evidenz_takt.py`,
`orakel/experimente.py`); deren Kernimporte zieht mypy mit
hinein. Web, Agenten und Nexus bleiben aussen vor, weil ihre Typisierung für
ein Tor über Nacht nicht reicht und nur `ignore`-Zeilen erzeugen würde.

Lokal:

```bash
.venv/bin/mypy
```

## Coverage-Untergrenze

Der Job `Coverage Handelskern` misst die vier Kernmodule gemeinsam und bricht
unter **85 %** ab:

```bash
.venv/bin/python -m pytest -q \
  --cov=orakel.kern.paper --cov=orakel.kern.risk \
  --cov=orakel.kern.backtest --cov=orakel.kern.judge \
  --cov-report=term-missing --cov-fail-under=85
```

Stand bei Einführung (Commit dieses Bereichs):

| Modul | Coverage |
|---|---|
| `orakel/kern/paper.py` | 95 % |
| `orakel/kern/risk.py` | 90 % |
| `orakel/kern/backtest.py` | 94 % |
| `orakel/kern/judge.py` | 82 % |
| **zusammen** | **89 %** |

Die Untergrenze liegt vier Punkte unter dem Stand, damit ein Umbau nicht sofort
scheitert, aber ein Absinken unter 85 % auffällt. Die Tests selbst bleiben
unverändert; die Grenze wird nicht durch Ausschlüsse oder `pragma: no cover`
erreicht. Wer die Coverage senkt, muss die Grenze im Workflow bewusst
mitändern — das ist im Diff sichtbar.

## Sicherheit in der CI

Mehrere weitere Jobs in `.github/workflows/tests.yml` prüfen Sicherheit und
Abhängigkeiten; sie sind nicht Teil des Qualitätstors aus Ruff, mypy und
Coverage:

- `Gitleaks` scannt die **vollständige Git-Historie** mit `fetch-depth: 0`.
  Die Ausgabe wird mit `--redact=100` vollständig maskiert; der Job erzeugt
  keinen Report mit Rohwerten. Die sechs bekannten Treffer sind fünf
  synthetische Test- und Doku-Platzhalter sowie ein falsch positiver
  SHA-256-Eintrag im UTC-Laufmanifest; sie stehen als Fingerprints in
  `.gitleaksignore`. Neue Treffer lassen den Job scheitern.
- `Abhängigkeitsprüfung` prüft die exakt gepinnten Python-Abhängigkeiten über
  `requirements-dev.txt` (enthält `requirements.txt` per `-r`) mit
  `pip-audit==2.10.1` und die npm-Prüfwerkzeuge unter `scripts/` mit
  `npm audit`. `--no-deps` ist zulässig, weil die Requirements exakt gepinnt
  sind; `--strict` bricht auch bei einer unvollständigen Prüfung ab.

Lokal:

```bash
.venv/bin/python -m pip_audit -r requirements-dev.txt --no-deps --disable-pip --strict
(cd scripts && npm audit)
```

## Abhängigkeits-Audit

Die Sicherheitsprüfung der Abhängigkeiten ist ein eigener, sichtbarer
CI-Job und kein Teil des blockierenden Qualitätstors. Lokal:

```bash
python -m pip install pip-audit==2.10.1
python scripts/pruefe_abhaengigkeiten.py
```

Exit 0 heisst «keine bekannten Sicherheitslücken», Exit 1 «mindestens ein
Fund». Der CI-Job läuft mit `continue-on-error`, damit ein Fund die
bestehenden Checks nicht blockiert; der Befund wird trotzdem als eigener Job
sichtbar. Es gibt keinen automatischen Upgrade und keinen `--fix`-Aufruf.

## Was das Tor nicht prüft

- Keine Stil- oder Formatregeln (`E`, `W`, `I`, …) und kein Formatter.
- Keine Typisierung von Web, Agenten, Nexus oder Skripten.
- Keine Coverage für Module ausserhalb des Handelskerns.
- Keine Prüfung von Container-Images oder Betriebssystem-Paketen durch diese
  Jobs.
- Keine automatische Behebung von Abhängigkeitsfunden; das bleibt eine
  bewusste Änderung an `requirements*.txt`.
