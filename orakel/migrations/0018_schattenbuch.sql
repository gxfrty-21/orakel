-- Schattenbuch, Migration 18.
-- Jede im Richter-Lauf bewertete Strategie mit gewaehltem Parameter erhaelt
-- einen eingefrorenen Schattenkandidaten: Parameter, Strategieversion und
-- Datenbasis stehen im Urteilszeitpunkt fest. Die Auswertung nutzt nur Kerzen nach diesem Zeitpunkt
-- und schreibt ausschliesslich in die Schattentabellen. Es aendert keine Order,
-- keinen Stop, keine Menge, keine Auswahl und keine Risikogrenze. Die Regeln
-- stehen in docs/EVIDENZ-SCHEMA.md, Abschnitt 7.

CREATE TABLE IF NOT EXISTS schatten_kandidaten (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    validierung_id INTEGER NOT NULL UNIQUE,
    eingefroren_am TEXT NOT NULL,
    symbol TEXT NOT NULL,
    strategie TEXT NOT NULL,
    zeitrahmen TEXT NOT NULL DEFAULT 'M15',
    parameter TEXT NOT NULL,
    parameter_hash TEXT NOT NULL,
    strategie_version TEXT NOT NULL,
    daten_fingerabdruck TEXT NOT NULL,
    daten_bis TEXT NOT NULL,
    urteil TEXT NOT NULL,
    regeln TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'offen'
        CHECK (status IN ('offen', 'weiter', 'fertig')),
    trades INTEGER NOT NULL DEFAULT 0,
    kennzahlen TEXT NOT NULL DEFAULT '{}',
    benchmark_pct REAL,
    ausgewertet_am TEXT,
    begruendung TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS ix_schatten_kandidaten_status
    ON schatten_kandidaten(status, symbol);

CREATE TABLE IF NOT EXISTS schatten_trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kandidat_id INTEGER NOT NULL,
    quelle TEXT NOT NULL DEFAULT 'schatten' CHECK (quelle = 'schatten'),
    einstieg TEXT NOT NULL,
    ausstieg TEXT NOT NULL,
    stueck REAL NOT NULL,
    netto REAL NOT NULL,
    rendite_pct REAL NOT NULL,
    grund TEXT NOT NULL DEFAULT '',
    bars INTEGER
);

CREATE INDEX IF NOT EXISTS ix_schatten_trades_kandidat
    ON schatten_trades(kandidat_id);
