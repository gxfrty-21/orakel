# Phase 8 — Dauerbetrieb, Zeitplan, Backoff und Monitoring

**Stand:** 10. November 2026 (tägliche Sicherung ergänzt am 9. Dezember 2026,
Speicherwarnung ergänzt am 16. Dezember 2026)
**Grundlage:** `orakel/betrieb.py`, `orakel/scheduler.py`, `orakel/db.py`,
`orakel/web.py`, `orakel/web/static/app.js`, `config.toml`

---

## 1. Was jetzt passiert

Der bisherige Takt führte bei jedem Durchlauf alle Schritte aus; der Spider
lief nur einmal beim Start. Phase 8 macht daraus einen persistenten Plan:

```text
Takt (60 s)
  ├─ paper         jeder Takt
  ├─ konferenz     jeder Takt, führt nur einmal pro Tag wirklich aus
  ├─ agenda        ab 22:00 einmal pro Tag
  ├─ sicherung     beim ersten Takt, danach alle 24 h
  ├─ spider        alle 6 h (konfigurierbar), mit Backoff
  ├─ intel         jeder Takt
  ├─ missionen     jeder Takt, max. 5 Aufgaben
  └─ unternehmen   nur wenn [unternehmen].aktiv = true, stündlich
```

Jeder Job hat einen nächsten Versuch in `zustand["betrieb_status"]`. Nach
einem Fehler wächst die Wartezeit exponentiell:

```text
60 s → 120 s → 240 s → … → max. 3600 s
Spider:                    max. 21600 s
```

Der Zustand steht in SQLite und überlebt einen Neustart. Ein bereits
erfolgreich ausgeführter Job wird nicht durch einen Neustart sofort erneut
ausgelöst. Ein Job mit Intervall `0` ist bewusst bei jedem Takt fällig.

Der Spider wird nicht mehr nur beim Prozessstart ausgelöst. Beim ersten Takt
ist er fällig, danach nach seinem Intervall. Der Start mit `--mit-spider`
erzwingt ihn weiterhin sofort.

Die tägliche Sicherung läuft im selben Plan. Sie nutzt die
SQLite-Online-Backup-API, prüft die Integrität und vergleicht die
Zeilenzahlen mit der laufenden Datenbank. War die Quelle während der
Sicherung unverändert, verlangt die Prüfung gleiche Zeilenzahlen. Wurde
parallel geschrieben, darf die Sicherung weniger Zeilen haben; mehr Zeilen,
fehlende Tabellen oder zusätzliche Tabellen sind immer ein Fehler. Ablage und
Aufbewahrung steuern `sicherung_ordner` (relativ zur Datenbank),
`sicherung_tage` (Wert in `config.toml`: 2, ältere Tagesstände werden
entfernt; fehlt der Wert, gilt im Code 3) und `sicherung_wochen` (Standard 0).
Vor der Reserveprüfung räumt der Job alte Tagesstände, überzählige
Wochenstände und alte Migrations-Backups auf; erst danach prüft er den freien
Platz gegen Datenbankgrösse plus `min_freier_speicher_mb` und sichert. Reicht
der Platz nicht, nennt die Meldung «Zu wenig Platz für die Sicherung» freien
Platz, Datenbankgrösse, Reserve und den durch das Aufräumen freigegebenen
Platz. Das Ergebnis weist unter `freigabe` je Regel die entfernten Dateien und
Bytes aus. Mit `sicherung_aktiv = false` entfällt der Job.

## 2. Ressourcenlimits

`[betrieb]` enthält harte Grenzen und eine Warnschwelle:

| Grenze | Wert in `config.toml` | Wirkung |
|---|---:|---|
| `max_db_mb` | 512 | schreibintensive Jobs pausieren |
| `max_rss_mb` | 768 | schreibintensive Jobs pausieren |
| `min_freier_speicher_mb` | 192 | schreibintensive Jobs pausieren |
| `warn_freier_speicher_mb` | 208 | Warnung bei knappem Speicher auf dem Daten-Volume; pausiert keine Jobs; 0 schaltet sie aus |
| `max_takt_sekunden` | 240 | Zeitlimit je Job; danach Status `fehler`, Ergebnis verworfen, keine weiteren Jobs im selben Takt |
| `max_laeufe` | 1000 | altes Jobprotokoll wird gekürzt |

Der Betrieb misst den freien Speicher im Ordner der SQLite-Datenbank, im
Container also auf dem Daten-Volume `/data`. Fällt er auf
`warn_freier_speicher_mb` oder darunter, erscheint eine Warnung mit Stufe
`warnung` und Job `ressourcen` in `GET /api/betrieb`, im CLI-Betriebsstatus und
im Dashboard; `GET /api/health` zählt sie unter `betrieb.warnungen`. So fallen
wachsende Backups oder Datenbanken früh auf. Die Warnung pausiert keine Jobs
und schaltet sich mit `warn_freier_speicher_mb = 0` ab. Bei oder unter
`min_freier_speicher_mb` bleibt es bei der Fehlerwarnung und dem Pausieren
schreibintensiver Jobs; die Warnschwelle muss deshalb darüber liegen (sonst
lehnt der Betrieb die Konfiguration mit einem Fehler ab). Fehlen die Werte in
`config.toml`, gelten die Code-Standards: `min_freier_speicher_mb` 256 MB und
`warn_freier_speicher_mb` mindestens 64 MB darüber, mindestens aber 320 MB.

Als schreibintensiv gelten Spider, Company-Schicht und die tägliche Sicherung. Paper, Konferenz,
Intelligence und Missionen laufen weiter, damit der Betrieb nicht wegen einer
einzelnen Grenze vollständig stehen bleibt. Die Entscheidung wird als
`uebersprungen` mit Grund protokolliert; es wird kein Erfolg vorgetäuscht.

`max_takt_sekunden` ist jetzt auch das Zeitlimit des einzelnen Jobs. Ein
überschrittener Job endet im Zustand `fehler`; sein Ergebnis wird verworfen,
und der Takt startet keinen zweiten Lauf desselben Jobs, solange der alte
Daemon-Faden noch lebt. Der Faden selbst lässt sich in Python nicht sicher
gewaltsam beenden; die Warteschlange nutzt für die echte Pipeline deshalb
einen eigenen Kindprozess, den der Arbeiter bei Zeitablauf beendet.

## 3. Monitoring

### `GET /api/betrieb` (hinter Login)

Liefert:

- Taktstatus `laeuft`, `ueberfaellig` oder `aus`, letzter Takt und Dauer,
- jeden Job mit Intervall, nächstem Versuch, Fehlversuchen und Backoff,
- DB-, RSS- und Speicherwerte samt Limits,
- die letzten 20 Job-Läufe,
- Zähler der letzten 24 Stunden,
- Warnungen mit Stufe und Grund, darunter die Speicherwarnung für das
  Daten-Volume und je fehlerhaftem Job der Beginn der Fehlerstrecke
  (`fehler_seit`).

`GET /api/health` bleibt ohne Login erreichbar und enthält zusätzlich eine
kompakte `betrieb`-Zeile. Die geladenen Speichergrenzen stehen darin als
`betrieb.min_freier_speicher_mb` und `betrieb.warn_freier_speicher_mb` neben dem
gemessenen `betrieb.freier_speicher_mb`. Unter `betrieb.job_warnungen` stehen
Jobs im Fehlerzustand mit Name, Titel, `seit` (Beginn der Fehlerstrecke),
letztem Fehlertext und Versuchszahl; die Oberfläche nutzt diese Liste für die
Warnleiste auf jeder Ansicht. Der Health-Endpunkt bleibt bewusst `200`, solange
der Webserver antwortet; ein Job-Backoff darf keinen Container-Neustart-Loop
auslösen.

### Warnung bei Jobfehlern

Die erste Meldung einer Fehlerstrecke geht sofort an Sentry, danach höchstens
einmal pro 24 Stunden je Job; ein erfolgreicher Lauf setzt die Strecke zurück.
Das Ereignis enthält Jobname, Fehlertext, Zeitpunkt und Beginn der
Fehlerstrecke (`betrieb.job`, Kontext `betrieb`, Fingerprint
`betrieb-job/<jobname>`). Jobfehler werden im Serverlog als Warnung mit
Stacktrace geschrieben, damit die Sentry-Logging-Integration nicht bei jedem
Wiederholungsversuch ein weiteres Fehlerereignis erzeugt. Die einzelnen
Schritte für die Zustellung per E-Mail oder Sentry-App stehen in
[README.md](../../README.md), Abschnitt «Warnung bei fehlgeschlagenen
Betriebsjob».

### CLI

```bash
python -m orakel betrieb
python -m orakel betrieb --json
```

### Dashboard

Der Navigationspunkt **Betrieb** zeigt Taktstatus, Zeitplan, Ressourcenbalken,
die letzten Job-Läufe und alle Warnungen. Er fragt alle 30 Sekunden neu ab.
Die Anzeige ist ein Spiegel von `/api/betrieb`; sie erfindet keine Entwarnung.
Zusätzlich blendet das Dashboard auf jeder Ansicht unter der Kopfzeile eine
rote Warnleiste ein, sobald ein Job im Fehlerzustand ist; sie nennt Jobname und
«seit wann» aus `betrieb.job_warnungen` von `/api/health` (Abfrage alle 30
Sekunden).

### Jobprotokoll

Jeder Lauf landet in `betrieb_laeufe`:

```text
zeit, job, status (ok | fehler | uebersprungen), dauer_ms, fehler, details
```

Die Tabelle ist die auswertbare Logquelle. Sie wächst nur bis `max_laeufe`.
Fachdaten wie Artikel, Claims, Missionen oder Paper-Trades werden davon nicht
berührt. Fehlertexte sind nach außen neutral; Stacktrace, Pfad und SQL stehen
nur im Serverlog.

### Ein Arbeiter, Neustart und Lock

Der Hintergrund-Arbeiter hält einen Datei-Lock neben der SQLite-Datei. Der
Lock gehört dem Betriebssystem und wird bei einem Absturz automatisch frei.
Ein zweiter Prozess startet deshalb keinen zweiten Lauf; er wartet und meldet
einmal «Ein anderer Prozess hält den Hintergrund-Arbeiter». Das gilt für den
Web-Takt und für `python -m orakel daemon`.

Nach dem Erwerb des Locks räumt der neue Besitzer auf:

- Ein alter Marker `betrieb_status.laeuft_seit` wird zu `letzter_abbruch` und
  nicht mehr als laufend angezeigt.
- Ein Auftrag der Lauf-Warteschlange, der noch auf `aktiv` steht, wird als
  `fehler` mit «Beim Neustart abgebrochen» beendet. Er wird nicht erneut
  eingereiht; ein neuer Auftrag startet sauber.
- Die Warteschlange beendet die echte Pipeline nach `HAENGE_GRENZE`
  (60 Minuten) in einem Kindprozess. Ein injizierter Test-Engine-Faden wird
  nach demselben Limit verworfen. Der Status ist danach `fehler`, der Grund
  wird einmal protokolliert.

`letzter_takt` bleibt die Zeit des letzten abgeschlossenen Takts. Er wird
nicht während eines laufenden Jobs fortgeschrieben; eine veraltete Zeit ist
deshalb ein echtes Warnsignal und keine Schätzung.

## 4. Starten

Dauerbetrieb bleibt **opt-in**:

```bash
python -m orakel serve --takt
# oder im Container:
ORAKEL_TAKT=1
```

Ohne diese Option läuft nur der Webserver; der Betrieb zeigt dann ehrlich
`aus`. Das ist Absicht, damit ein reiner Dashboard-Start keine ungefragten
Netzabrufe und Paper-Takte auslöst.

Der separate Befehl `python -m orakel daemon` nutzt denselben Plan und ist für
einen Vordergrund-/systemd-Betrieb gedacht.

## 5. Tests und Prüfungen

```text
pytest -q                         185 passed
python -m compileall -q orakel tests
node --check orakel/web/static/app.js
node --check orakel/web/static/nexus3d.js --input-type=module
git diff --check
```

Neu in `tests/test_betrieb.py`:

1. **24-Stunden-Simulation:** 288 Fünf-Minuten-Takte; der Spider läuft genau
   um 0, 6, 12 und 18 Uhr, nicht bei jedem Takt.
2. **Backoff über Neustart:** Fehler wird gespeichert, ein neuer `Betrieb`
   wartet den Backoff ab und startet erst danach wieder.
3. **Ressourcengrenze:** Ein zu großes DB-Limit überspringt den Spider, der
   Job wird als `uebersprungen` protokolliert.
4. **Monitoring:** Limits, DB-Wert, Taktstatus und Jobhistorie sind vorhanden.
5. **Tägliche Sicherung:** Der Plan enthält den Job `sicherung`; ein Lauf legt
   ein geprüftes Backup an, und `sicherung_aktiv = false` entfernt ihn.

API-Smoke-Test mit temporärer SQLite-Datenbank:

```text
/api/health  → 200, ok=true, betrieb.jobs nennt die geplanten Jobs
/api/betrieb → Jobs paper/konferenz/agenda/sicherung/spider/intel/missionen,
               Limits, Ressourcen, letzte_laeufe
CLI betrieb  → Takt aus, geplante Jobs, Ressourcen, letzte 24 h
```

## 6. Ehrliche Grenzen

- **Kein echter 24-Stunden-Dauerlauf wurde abgewartet.** Geprüft ist eine
  simulierte 24-Stunden-Schleife mit echtem SQLite-Zustand, nicht ein Tag
  Wanduhrzeit. Der reale Nachweis bleibt ein Betriebs-Soak.
- **`ORAKEL_TAKT` ist im Railway-Deploy weiterhin `0`.** Die Funktion ist
  eingebaut, aber nicht stillschweigend für die Produktion aktiviert.
- **Ein Prozess, ein SQLite-Writer.** Der Takt ist ein Daemon-Thread; es gibt
  keine verteilten Worker und keine horizontale Skalierung.
- **Kein eingebauter E-Mail-Versand.** Jobfehler gehen einmal je Fehlerstrecke
und Tag als Sentry-Ereignis raus und stehen in SQLite, API und UI. Damit die
Warnung ausserhalb der App ankommt, muss im Sentry-Konto eine Issue-Alert-Regel
mit E-Mail-Aktion eingerichtet sein (README, Abschnitt «Warnung bei
fehlgeschlagenem Betriebsjob»). Ohne `SENTRY_DSN` oder Alert-Regel bleibt es
bei der Anzeige im Dashboard. Der externe GitHub-Actions-Watchdog prüft den
Health-Endpunkt und öffnet bei einem stehenden Takt ein Issue; er ist kein
vollständiger Dead-man's-Switch und kann durch GitHub verzögert werden. Der
Nachtlauf hat dafür seinen eigenen Healthchecks-Pfad.
- **RSS ist Spitzenwert.** `ru_maxrss` ist der Spitzenverbrauch des Prozesses,
  kein momentaner Livewert. Das Limit schützt trotzdem vor weiterem Wachstum.
- **Keine CPU- oder Netzwerkquote pro Job.** Die vorhandenen Limits aus
  `[spider]` (Artikel, Seiten, Timeout, Host-Abstand) gelten weiter.
- **Der Takt-Job läuft in einem Daemon-Faden.** Bei Zeitüberschreitung wird
  sein Ergebnis verworfen und der Zustand ehrlich auf `fehler` gesetzt; Python
  kann den Faden nicht sicher gewaltsam beenden. Die echte Engine der
  Warteschlange läuft dagegen in einem beendbaren Kindprozess. Ein neuer Takt
  startet denselben Job nicht, solange der alte Faden lebt.
- **Keine erfundenen Jobs.** Der Plan ruft ausschließlich bestehende
  Funktionen auf. Ohne Missionen entstehen keine Missionen; ohne Quellen
  entstehen keine Artikel.
- **Desktop-Breite der neuen Betriebsansicht** wurde nicht visuell geprüft,
  solange die Cloud-Browser-Steuerung keinen Desktop-Viewport liefert.

## 7. Nächster Schritt

Der 24-Stunden-Soak ist nicht abgeschlossen. Reproduzierbarer Ablauf und
Abnahmekriterien stehen in [SOAK-ABNAHME.md](SOAK-ABNAHME.md). Vor dem Start
muss `ORAKEL_TAKT=1` auf dem Zielhost gesetzt und der Takt in `/api/health`
sichtbar sein. Der externe Watchdog ist als GitHub-Actions-Workflow
`.github/workflows/watchdog.yml` angelegt. Der Workflow wird mit dem Push auf
den Default-Branch aktiv und prüft alle fünf Minuten den öffentlichen
Health-Endpunkt. `orakel/watchdog.py` wiederholt vorübergehende Abruffehler bis
zu dreimal mit je 45 Sekunden Zeitlimit und wachsender Pause. Das Ergebnis
trennt einen Abruffehler (`abruf_fehler`, Health-Endpunkt nicht erreichbar,
kein Nachweis eines stehenden Takts) von einer Taktstörung (`takt_stoerung`,
Health-Endpunkt antwortet, Takt nicht frisch). Bei einem Taktalter über 300
Sekunden, einem Status ungleich `laeuft` oder einem anhaltenden Abruffehler
öffnet der Workflow ein GitHub-Issue und schließt es nach der Erholung wieder.
GitHub kann geplante Läufe verzögern; der Watchdog ist kein Ersatz für einen
vollständigen Dead-man's-Switch.

Offen bleibt der Abschluss des 24-Stunden-Soaks. Paper-Trading,
Risikogrenzen und der Nachtlauf bleiben unverändert.
