-- Stufen-Latenz, Migration 14.
-- Zeitstempel je Stufe: Artikel-Abruf (RSS), Intel-Weiterleitung,
-- Paper-Entscheidung und Paper-Order. Die Tabelle ist reines Protokoll;
-- Signale, Risiko, Mengen und die Paper-Grenzen bleiben unverändert.
-- artikel.abgerufen_am hält den genauen Abrufzeitpunkt eines Artikels
-- (UTC, Mikrosekunden) für die Kette Abruf -> Weiterleitung.

CREATE TABLE IF NOT EXISTS latenz_messungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spur TEXT NOT NULL DEFAULT '',
    stufe TEXT NOT NULL,
    beginn TEXT NOT NULL,          -- UTC, ISO 8601 mit Mikrosekunden
    ende TEXT NOT NULL,            -- UTC, ISO 8601 mit Mikrosekunden
    dauer_ms REAL NOT NULL,
    bezug TEXT NOT NULL DEFAULT '',
    details TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_latenz_stufe_ende ON latenz_messungen(stufe, ende);
CREATE INDEX IF NOT EXISTS ix_latenz_ende ON latenz_messungen(ende);
CREATE INDEX IF NOT EXISTS ix_latenz_spur ON latenz_messungen(spur);
-- Die Crawler-Kette sucht den frühesten Abruf im 24-Stunden-Fenster.
CREATE INDEX IF NOT EXISTS ix_crawler_abrufe_zeit ON crawler_abrufe(zeit);

ALTER TABLE artikel ADD COLUMN abgerufen_am TEXT;
