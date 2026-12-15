-- Datenakte, Migration 22.
-- Je Symbol und Zeitrahmen haelt die Tabelle einen geprueften Nachweis mit
-- Schema, Status, Kerzen-Hash, Gueltigkeitsregeln und Qualitaetsblock fest.
-- Die Akte aendert keine Order-, Risiko- oder Paper-Regel und enthaelt keine
-- Zugangsdaten.

CREATE TABLE IF NOT EXISTS datenakten (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    zeitrahmen TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    erstellt_am TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('frei', 'gesperrt')),
    daten_hash TEXT NOT NULL,
    kerzen INTEGER NOT NULL,
    von TEXT NOT NULL DEFAULT '',
    bis TEXT NOT NULL DEFAULT '',
    regeln_hash TEXT NOT NULL,
    akte TEXT NOT NULL,
    UNIQUE (symbol, zeitrahmen)
);

CREATE INDEX IF NOT EXISTS ix_datenakten_status
    ON datenakten(status);
