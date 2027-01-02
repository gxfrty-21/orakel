# Web-Routen und Zugriff

**Stand:** 10. Dezember 2026. Diese Datei beschreibt die von `orakel/web.py`
und `orakel/transport.py` registrierten Routen. Sie ist die lesbare Quelle für
das Route-Inventar; `tests/test_web_vertrag.py` prüft, dass jede App-Route hier
steht und die Zugriffsklassen vollständig sind. `scripts/pruefe_doku_drift.py`
vergleicht dieselbe Tabelle zusätzlich mit den FastAPI-Dekoratoren und meldet
fehlende oder unbekannte Methoden und Pfade mit Datei und Zeile.

## Rollen- und Auth-Modell

Das Dashboard hat **genau eine Betreiberrolle**. Es gibt keine Rollenhierarchie,
keine Admin-/Nutzer-Trennung und keine Zwei-Faktor-Anmeldung; für mehrere
Benutzer gehört eine Identity-Aware-Proxy-Schicht davor. Die Spalte „Rolle“
bezeichnet deshalb Zugriffsklassen, keine Rechte-Stufen:

| Rolle | Zugang | Gilt für |
|---|---|---|
| `Betreiber` | HTTP Basic (`ORAKEL_AUTH_USER` / `ORAKEL_AUTH_PASS`) | alle Dashboard- und API-Routen außer den beiden Ausnahmen |
| `Transport` | Bearer-Token (`ORAKEL_TRANSPORT_TOKEN`) plus `X-Orakel-Key-Id` | nur `/api/daten/import` |
| `Öffentlich` | kein Login | nur `/api/health` |

- Sind `ORAKEL_AUTH_USER` und `ORAKEL_AUTH_PASS` gesetzt (Regelfall, siehe
  `DEPLOY.md`), antwortet die App ohne oder mit falschem Basic-Login mit
  **401** und `WWW-Authenticate: Basic realm="Orakel", charset="UTF-8"`. Der
  reine Loopback-Betrieb ohne Login ist die dokumentierte Ausnahme; dann ist
  die Auth-Middleware nicht installiert.
- Der Transport antwortet ohne oder mit falschem Bearer-Token mit **401**
  `token_ungueltig`; eine nicht freigegebene `X-Orakel-Key-Id` mit **403**
  `key_id_ungueltig`; eine fehlende Key-Id mit **400** `key_id_fehlt`.
  Ist der Transport nicht aktiviert oder ist sein Token kürzer als 32 Zeichen,
  antwortet er vor der Tokenprüfung mit **503** `transport_deaktiviert`.
- `/api/health` ist absichtlich ohne Login erreichbar, damit Container- und
  Uptime-Prüfungen funktionieren. Der vollständige Betriebsplan liegt hinter
  dem Login unter `/api/betrieb`. Unter `betrieb.daten_vorwarnung` meldet der
  Health-Check, wenn die jüngste Kerze älter als zwei Stunden ist, aber noch
  innerhalb der Frischegrenze liegt; die Sperre ab vier Stunden bleibt
  unverändert. Dieselbe Vorwarnung zeigt die Betriebsseite (`#/betrieb`) im
  Hinweisbereich; `GET /api/betrieb` liefert sie als `daten_vorwarnung`.
  Eine knappe Speicherwarnung für das Daten-Volume steht als Eintrag in
  `betrieb.warnungen` (Text unter `GET /api/betrieb`, Zähler unter `/api/health`);
  `betrieb.freier_speicher_mb` nennt den gemessenen freien Speicher. Die geladenen
  Schwellen stehen daneben als `betrieb.min_freier_speicher_mb` (Pause-Limit)
  und `betrieb.warn_freier_speicher_mb` (Warnschwelle). `betrieb.job_warnungen`
  führt Jobs im Fehlerzustand mit `job`, `titel`, `seit` (Beginn der
  Fehlerstrecke), `text` (letzter Fehler) und `fehlschluesse`; die Oberfläche
  zeigt sie als rote Warnleiste auf jeder Ansicht, `GET /api/betrieb` liefert
  dieselbe Strecke vollständig am Job (`fehler_seit`).
- `betrieb.latenz` nennt je Stufe (`artikel_abruf`, `intel_weiterleitung`,
  `paper_entscheidung`, `paper_order`) die Anzahl sowie `p50_ms` und
  `p95_ms`. Dieselben Stufen und die vollständigen Ketten stehen unter
  `GET /api/betrieb`. Der Health-Check liest höchstens die neuesten 2.000
  Messungen, liefert keine Ketten und meldet mit `gekuerzt`, ob das Fenster
  dafür nicht reichte.

## Herkunft und CSRF

Jede schreibende Anfrage (`POST`, `PUT`, `PATCH`, `DELETE`) prüft `Origin`,
ersatzweise `Referer`. Erlaubt sind die eigene Basisadresse
`{scheme}://{netloc}` sowie die kommagetrennten Einträge in
`ORAKEL_ERLAUBTE_ORIGINS`. Eine fremde Herkunft wird mit **403**
`herkunft_abgelehnt` abgewiesen. `GET`, `HEAD` und `OPTIONS` prüfen die Herkunft
nicht.

Fehlt `Origin` und `Referer`, bleibt die Anfrage erlaubt. Das ist für
Kommandozeilen-Clients und den Windows-Transport nötig, die keine
Browser-Herkunft senden; sie brauchen trotzdem gültige Zugangsdaten. Die
Herkunftsprüfung liegt außen: Ein schreibender Aufruf mit fremder Herkunft wird
deshalb auch ohne Login mit **403** abgewiesen, nicht mit **401**. Die
Vertragstests senden gültige Basic-Daten, damit der 403 eindeutig die Herkunft
bezeichnet.

## Grenzen und Antwortheader

- **JSON-Bodies:** höchstens 64 KiB (`MAX_JSON_BYTES` in `orakel/web.py`).
  Die angekündigte Länge prüft die App vor jedem schreibenden Handler außer
  `/api/daten/import`; eine nicht numerische oder negative Angabe endet mit
  **400** `koerper_ungueltig`, ein zu großer Wert mit **413**
  `koerper_zu_gross`. Routen, die JSON lesen, begrenzen zusätzlich den Stream
  selbst, damit auch ein Body ohne `Content-Length` (chunked) an derselben
  Grenze stoppt. Eine Route, die den Body nicht liest, verarbeitet ihn auch
  nicht. Der Transport hat seine eigene Grenze (`ORAKEL_TRANSPORT_MAX_MB`,
  Standard 5 MB).
- **Antwortheader:** Jede Antwort trägt `Content-Security-Policy`,
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer` und `X-Request-ID`. Die CSP erlaubt nur
  eigene Skripte (`script-src 'self'`), eigene Bilder und Verbindungen,
  Inline-Styles für die bestehende Oberfläche sowie die Google-Schriften
  (`fonts.googleapis.com`, `fonts.gstatic.com`). Inline-Skripte, `eval`,
  Plugins und fremde Einbettung sind verboten (`object-src 'none'`,
  `base-uri 'none'`, `frame-ancestors 'none'`). Alle Antworten unter `/api/`
  tragen `Cache-Control: no-store`, damit kein Proxy und kein Browser
  Betriebs- oder Kontodaten zwischenspeichert. Die HTML-Hülle behält
  `no-cache`, weil sie die versionierten Asset-URLs trägt.
- **Request-ID:** Jede Antwort trägt `X-Request-ID` (32 Hex-Zeichen). Bei
  einem internen Fehler steht dieselbe ID im JSON-Feld `request_id`; mit ihr
  lässt sich der Vorfall im Serverlog finden.
- **Eingabegrenzen:** Query- und JSON-Parameter werden vor dem Handler
  geprüft. FastAPI-Validierungsfehler werden als **400** `eingabe`
  ausgegeben, nicht als 422. Die Meldung nennt höchstens Feldnamen, nie die
  Rohwerte. JSON-Texte werden nicht per `str()` in den erwarteten Typ
  umgewandelt; falsche Typen enden mit **400**.
- **Konkrete Grenzen:** `limit` liegt je Route bei `1` bis `500`
  (`/api/vault/suche` und `/api/sitzung/protokolle` 1–200,
  `/api/nexus/claims` 1–200, `/api/nexus/missionen` 1–100,
  `/api/nexus/mission/{kennung}/lauf` `max_tasks` 1–50). `agent_id` ist 1–20
  Zeichen (`A–Z`, `a–z`, `0–9`, `_`, `.`, `-`), `kennung` höchstens 64
  Zeichen (`A–Z`, `a–z`, `0–9`, `_`, `-`), `message_id` und `lauf_id` sind
  mindestens 1. Freitext in Query-Parametern ist auf 10 (`von`/`bis`),
  20 (`entscheid`), 30 (`status`), 40 (`seit`), 120 (`thread_id`) oder 200
  Zeichen (`suche`) begrenzt; `sortierung` erlaubt nur `neu` und `alt`,
  `zeitraum` nur die dokumentierten Fenster. JSON-Bodies bleiben auf 64 KiB
  begrenzt; Nachrichten haben Betreff ≤200 und Inhalt ≤8.000 Zeichen,
  Missionen Titel ≤200 und Auftrag ≤4.000 Zeichen, Prognosen Aussage ≤500
  Zeichen und Konfidenz 0–1.
- **Stabile Fehlercodes:** Jede von der App gebaute Fehlerantwort unter
  `/api/` trägt genau einen `code`, auch die Anmeldung (**401**
  `anmeldung_erforderlich`) und die Not-Found-Fälle von Läufen, Missionen,
  Crawler-Läufen und Intel-Aufträgen. 404-Meldungen wiederholen die
  angefragte Kennung nicht. Interne Fehler enden mit **500**
  `interner_fehler`, dem generischen Text `Interner Fehler` und einer
  Request-ID; Stacktrace, Pfade, SQL und Konfigwerte bleiben ausschließlich
  im Serverlog. Auch außerhalb des Debug-Modus gibt es keinen Stacktrace im
  HTTP-Body. Das gilt auch für gespeicherte Fehlerfelder: `/api/sitzung`
  liefert `mission_fehler` nur neutral, und `/api/spider` meldet einen
  fehlgeschlagenen Intel-Schritt als `intel_fehler` ohne Exception-Text.
  Clients reagieren auf `code`, nicht auf den flüchtigen Text.

## Lesende Routen

| Methode | Pfad | Rolle | Authentifizierung | Herkunft/CSRF | Zweck |
|---|---|---|---|---|---|
| `GET` | `/` | Betreiber | Basic | – | Dashboard-HTML |
| `GET` | `/api/report` | Betreiber | Basic | – | Gesamtbericht für das Dashboard |
| `GET` | `/api/holdout/bericht` | Betreiber | Basic | – | Holdout-Öffnungen je Familie (nur lesend) |
| `GET` | `/api/spider/crawler` | Betreiber | Basic | – | Netz-Snapshot eines Crawler-Laufs (Seiten, Kanten, Zähler, offene Freigaben) |
| `GET` | `/api/spider/crawler/text` | Betreiber | Basic | – | Haupttext einer gecrawlten Seite mit Zitatstellen für den Textlauf |
| `GET` | `/api/company/overview` | Betreiber | Basic | – | Company-Kennzahlen, Agentenstatus, offene Aufgaben |
| `GET` | `/api/company/learning` | Betreiber | Basic | – | Strategiegewichte und Lernstufen |
| `GET` | `/api/company/paper-guard` | Betreiber | Basic | – | Paper-only-Status aus der Konfiguration |
| `GET` | `/api/company/agents` | Betreiber | Basic | – | Agentenprofile und Status |
| `GET` | `/api/company/tasks` | Betreiber | Basic | – | Aufgabenqueue mit Filtern |
| `GET` | `/api/company/agents/{agent_id}/memories` | Betreiber | Basic | – | Erinnerungen eines Agenten |
| `GET` | `/api/company/agents/{agent_id}` | Betreiber | Basic | – | Agentenprofil, Historie und Nachrichten |
| `GET` | `/api/company/messages` | Betreiber | Basic | – | Nachrichten und Threads |
| `GET` | `/api/company/messages/{message_id}` | Betreiber | Basic | – | Einzelne Nachricht |
| `GET` | `/api/company/rooms` | Betreiber | Basic | – | Raumregister |
| `GET` | `/api/company/conference/latest` | Betreiber | Basic | – | Letzte Konferenz |
| `GET` | `/api/company/stream` | Betreiber | Basic | – | SSE-Stream für Dashboard-Aktualisierungen |
| `GET` | `/api/sekretariat` | Betreiber | Basic | – | Sekretariatslage, Chat und Agenda |
| `GET` | `/api/sitzung` | Betreiber | Basic | – | Aktueller Sitzungsstand |
| `GET` | `/api/sitzung/protokolle` | Betreiber | Basic | – | Protokolle und Suche |
| `GET` | `/api/vault/graph` | Betreiber | Basic | – | Vault-Graph |
| `GET` | `/api/vault/suche` | Betreiber | Basic | – | Vault-Suche |
| `GET` | `/api/globe` | Betreiber | Basic | – | Weltkugel-Daten |
| `GET` | `/api/nexus/status` | Betreiber | Basic | – | Nexus-Gesamtstatus |
| `GET` | `/api/nexus/claims` | Betreiber | Basic | – | Claims und Widersprüche |
| `GET` | `/api/nexus/missionen` | Betreiber | Basic | – | Missionen und Statistik |
| `GET` | `/api/nexus/mission/{kennung}` | Betreiber | Basic | – | Einzelne Mission |
| `GET` | `/api/nexus/graph` | Betreiber | Basic | – | Nexus-Graph |
| `GET` | `/api/nexus/raum` | Betreiber | Basic | – | Nexus-Raumansicht |
| `GET` | `/api/nexus/kalibrierung` | Betreiber | Basic | – | Kalibrierungsstatus |
| `GET` | `/api/betrieb` | Betreiber | Basic | – | Betriebsplan, Ressourcen, Jobs und Stufen-Latenz |
| `GET` | `/api/health` | Öffentlich | – | – | Öffentlicher Health-Check für Container und Uptime |
| `GET` | `/api/lauf/{lauf_id}` | Betreiber | Basic | – | Status eines Hintergrundlaufs (`offen`, `aktiv`, `fertig`, `fehler`) |

## Schreibende Routen

Alle schreibenden Routen sind derzeit `POST`. Der Vertragstest erfasst auch
`PUT`, `PATCH` und `DELETE`, damit eine spätere Ergänzung nicht unbemerkt am
Inventar vorbeigeht.

| Methode | Pfad | Rolle | Authentifizierung | Herkunft/CSRF | Zweck |
|---|---|---|---|---|---|
| `POST` | `/api/company/learning/refresh` | Betreiber | Basic | Origin/Referer | Gewichte neu berechnen und Audit-Snapshot schreiben |
| `POST` | `/api/company/agents/{agent_id}/memories` | Betreiber | Basic | Origin/Referer | Erinnerung anlegen oder aktualisieren |
| `POST` | `/api/company/messages` | Betreiber | Basic | Origin/Referer | Nachricht senden |
| `POST` | `/api/company/messages/{message_id}/ack` | Betreiber | Basic | Origin/Referer | Nachricht quittieren |
| `POST` | `/api/sekretariat/chat` | Betreiber | Basic | Origin/Referer | Chat mit dem Sekretariat |
| `POST` | `/api/sekretariat/agenda` | Betreiber | Basic | Origin/Referer | Agenda erzeugen |
| `POST` | `/api/sitzung/start` | Betreiber | Basic | Origin/Referer | Sitzung starten |
| `POST` | `/api/sitzung/stimme` | Betreiber | Basic | Origin/Referer | Stimme abgeben |
| `POST` | `/api/sitzung/weiter` | Betreiber | Basic | Origin/Referer | Sitzung fortsetzen |
| `POST` | `/api/sitzung/ueberstimmen` | Betreiber | Basic | Origin/Referer | Beschluss überstimmen |
| `POST` | `/api/sitzung/abschluss` | Betreiber | Basic | Origin/Referer | Sitzung abschließen |
| `POST` | `/api/sekretariat/bericht` | Betreiber | Basic | Origin/Referer | Bericht erzeugen |
| `POST` | `/api/nexus/mission` | Betreiber | Basic | Origin/Referer | Mission anlegen |
| `POST` | `/api/nexus/mission/{kennung}/lauf` | Betreiber | Basic | Origin/Referer | Mission weiterarbeiten |
| `POST` | `/api/nexus/prognose` | Betreiber | Basic | Origin/Referer | Prognose anlegen |
| `POST` | `/api/lauf` | Betreiber | Basic | Origin/Referer | Hintergrundlauf einreihen; bei offenem/aktivem Lauf **409** mit dessen ID |
| `POST` | `/api/paper` | Betreiber | Basic | Origin/Referer | Paper-Takt auslösen |
| `POST` | `/api/spider` | Betreiber | Basic | Origin/Referer | Spider-Lauf und Intel-Verarbeitung auslösen |
| `POST` | `/api/intel/auftrag` | Betreiber | Basic | Origin/Referer | Forschungsauftrag ändern |
| `POST` | `/api/intel/weiterleitung` | Betreiber | Basic | Origin/Referer | Weiterleitung ändern |
| `POST` | `/api/konferenz` | Betreiber | Basic | Origin/Referer | Konferenz erzwingen |
| `POST` | `/api/daten/import` | Transport | Bearer + X-Orakel-Key-Id | Origin/Referer | CSV-Upload vom Windows-Client |

## Rahmenrouten

`/docs`, `/redoc`, `/openapi.json`, `/docs/oauth2-redirect` und `/static/...`
werden von FastAPI beziehungsweise Starlette registriert. Sie sind keine
fachlichen API-Verträge, liegen aber ebenfalls hinter der Basic-Auth-Middleware
und werden vom Inventartest ausgefiltert.
