# Orakel auf Northflank

Sandbox: bis 20 $/Monat, 2 Dienste, 1 Datenbank; Dauerbetrieb ohne Schlafen.
Paper-Trading bleibt (`order_freigabe = false`). Stand: 2. Januar 2027.

**Ressourcen:** `nf-compute-50` (0,5 vCPU, 1 GB, 1 Instanz) = 12 $/Monat;
2-GB-Volume ≈ 0,24 $ (zusammen ≈ 12,24 $). Normalbetrieb ~140–175 MB RAM;
0,5 vCPU reichen für den Takt, eng bei Backtests, Importen und Sicherung.
Immer 1 Instanz (SQLite). Code muss auf GitHub in `main` liegen; Northflank
baut von dort. Keine Passwörter oder DSN ins Repository.

## Schritte

1. Auf northflank.com anmelden, **Sandbox** wählen, Karte hinterlegen, Projekt
   `orakel` in einer Europa-Region anlegen.
2. **Create new → Service → Combined**: Name `orakel`; GitHub verbinden; Repo
   `gxfrty-21/orakel`, Branch `main`; Build **Dockerfile**, Pfad `Dockerfile`,
   Context `.`.
3. **Environment variables → Runtime** setzen (ohne Login bricht der Start
   absichtlich ab); **Networking**: Port `3000`, `HTTP`, öffentlich:

   | Variable | Wert |
   |---|---|
   | `PORT` | `3000` |
   | `ORAKEL_DB_PFAD` | `/data/orakel.db` |
   | `TZ` | `Europe/Zurich` |
   | `ORAKEL_AUTH_USER` / `ORAKEL_AUTH_PASS` | `orakel` / langes Zufallspasswort (Secret) |
   | `ORAKEL_TAKT` | `1` |
   | `SENTRY_ENVIRONMENT` / `SENTRY_DSN` | `production` / eigene DSN oder leer (aus) |

4. **Create service**. **Startbefehl** leer lassen; der Entrypoint startet
   `python -m orakel --config /app/config.toml serve --host 0.0.0.0 --port 3000 --takt`.
   `TZ` gilt für Container-Logs, die App nutzt `[basis] zeitzone`.
5. **Volume:** beim Dienst **Volumes → add volume**: Name `orakel-data`,
   **Single Read/Write**, **2 GB**, Container-Mount-Pfad `/data`,
   Volume-Mount-Pfad leer. Direkt zugeordnet, nicht verkleinerbar; der
   Entrypoint legt `/data/daten` und `/data/vault` an.
6. **Health check:** **Configure → Health checks → add health check**, HTTP,
   Pfad `/api/health`, Port `3000`, Startverzögerung 15 s, Intervall 30 s.
7. **Prüfen:** Redeploy abwarten. Der erste Start importiert den Seed ins leere
   `/data`. `https://…/api/health` muss `200` mit `"ok":true` liefern; `/`
   verlangt Login. Bestehende Daten später per Dateiübertragung nach `/data`
   (vorher Backup).
