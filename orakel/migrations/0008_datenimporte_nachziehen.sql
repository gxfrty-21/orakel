-- Datenimport-Register für Bestände mit abweichender Nummer 6, Migration 8.
-- `migrationen.anwenden()` vergleicht nur Nummern. Wo Nummer 6 bereits als
-- «position_margin» verbucht ist (Zielhost seit 22.11.2026), lief
-- `0006_datenimporte.sql` nie und die Tabelle fehlte; jeder CSV- oder
-- Transport-Import scheiterte dort an `no such table: datenimporte`.
-- Diese Migration legt Tabelle und Indizes idempotent an und lässt vorhandene
-- Zeilen unberührt.

CREATE TABLE IF NOT EXISTS datenimporte (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sha256 TEXT NOT NULL,
    datei TEXT NOT NULL,
    symbol TEXT NOT NULL,
    zeitrahmen TEXT NOT NULL,
    zeitzone TEXT NOT NULL DEFAULT '',
    versatz TEXT NOT NULL DEFAULT '',
    kerzen INTEGER NOT NULL,
    von TEXT NOT NULL,
    bis TEXT NOT NULL,
    importiert_am TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_datenimporte_quelle
    ON datenimporte(sha256, symbol, zeitrahmen, zeitzone, versatz);
CREATE INDEX IF NOT EXISTS ix_datenimporte_zeit
    ON datenimporte(importiert_am);
