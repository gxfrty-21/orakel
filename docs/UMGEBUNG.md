# Umgebungsvariablen

**Stand:** 19. Dezember 2026. Diese Tabelle sammelt die Variablen, die der
Code, der Container und die Betriebsdateien lesen. `scripts/pruefe_doku_drift.py`
prüft, dass jede im Code verwendete `ORAKEL_*`-Variable hier dokumentiert ist
und dass die Dokumentation keine erfundene Variable nennt.

| Variable | Bedeutung |
|---|---|
| `ORAKEL_ALARM_HINWEIS` | `0` schaltet den Windows-Balloon-Hinweis des Transport-Alarms ab; Standard ist an. |
| `ORAKEL_ALARM_WEBHOOK_URL` | Optionale HTTPS-Webhook-URL für den Transport-Alarm; gilt als Secret, nur in der Benutzerumgebung und wird nie geloggt. |
| `ORAKEL_AUTH_USER` | Benutzer für HTTP Basic; muss zusammen mit `ORAKEL_AUTH_PASS` gesetzt sein. |
| `ORAKEL_AUTH_PASS` | Passwort für HTTP Basic; ohne beide Werte ist nur Loopback erlaubt. |
| `ORAKEL_ALLOW_NO_AUTH` | Historische Altlast: Der Wert `1` hebt die Loopback-Sperre nicht auf; der Containerstart lehnt ihn bei externem Bind ab. |
| `ORAKEL_BACKUP_ORDNER` | Zielordner für Sicherungen in `scripts/soak_probe.py` (Soak-Werkzeug). |
| `ORAKEL_CONFIG` | Pfad zur Konfiguration für den Nexus-Nachtbetrieb und das Soak-Werkzeug. |
| `ORAKEL_CRAWLER_KONTAKT` | Kontaktangabe im User-Agent des Crawlers, von der SEC verlangt. |
| `ORAKEL_DATA` | Datenverzeichnis im Container; der Einstiegspunkt legt dort die Standardpfade ab. |
| `ORAKEL_DATEN_ORDNER` | Datenordner für Kerzen und Importe, überschreibt `[basis] daten_ordner`. |
| `ORAKEL_DB_PFAD` | Pfad der SQLite-Datenbank; sticht den Wert aus `config.toml`. |
| `ORAKEL_DOMAIN` | Öffentliche Domain für Caddy und den Nachtbetrieb. |
| `ORAKEL_ERLAUBTE_ORIGINS` | Kommagetrennte zusätzliche Browser-Herkünfte für schreibende API-Aufrufe. |
| `ORAKEL_HEALTH_URL` | Health-Endpunkt für den Watchdog. |
| `ORAKEL_PING_URL` | Ziel für den Lebenszeichen-Ping im Nachtbetrieb. |
| `ORAKEL_SEED_DB` | Pfad der Seed-Datenbank für Container und Seed-Skript. |
| `ORAKEL_STUFE1_DATENVERSION_PROFIL` | Pfad zum getrennten Stufe-1-Datenversionsprofil; ohne Wert gilt `config/stufe1-utc.toml`. Gelesen von `scripts/stufe1_datenversion.py`. |
| `ORAKEL_TAKT` | `1` aktiviert den Paper-Takt im Dienst; `serve --takt` setzt ihn ebenfalls. |
| `ORAKEL_TRANSPORT_AKTIV` | `1` aktiviert den HTTPS-Transport `/api/daten/import`. |
| `ORAKEL_TRANSPORT_KEY_ID` | Erwartete `X-Orakel-Key-Id` des Transport-Clients. |
| `ORAKEL_TRANSPORT_MAX_MB` | Maximale Upload-Größe des Transports in MiB. |
| `ORAKEL_TRANSPORT_SYMBOLE` | Optionale, kommagetrennte Symbol-Allowlist des Transports. |
| `ORAKEL_TRANSPORT_TOKEN` | Bearer-Token des Transports, mindestens 32 Zeichen. |
| `ORAKEL_VAULT` | Vault-Ordner der Nexus-CLI. |
| `ORAKEL_VAULT_ORDNER` | Vault-Ordner aus der Konfiguration, per Umgebung überschreibbar. |
| `ORAKEL_WARNUNG_ART` | Format der Nexus-Warnung (`json` oder Text). |
| `ORAKEL_WARNUNG_URL` | Ziel für Nexus-Warnungen. |
| `ORAKEL_WATCHDOG_MAX_AGE_SECONDS` | Höchstalter des Health-Signals für den Watchdog. |

Die konkrete Belegung im Container steht in `DEPLOY.md`; die Transportwerte
erklärt `README.md`, die lokalen Nightly-Dienste `deploy/`.
