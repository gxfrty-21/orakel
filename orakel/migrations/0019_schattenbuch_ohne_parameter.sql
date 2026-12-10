-- Schattenbuch, Migration 19.
-- S1: Auch ein Urteil ohne gewaehlten Parameter erhaelt einen eingefrorenen
-- Eintrag. Er kann nicht vorwaerts ausgewertet werden und steht deshalb auf
-- 'ohne_parameter'. SQLite kann den CHECK-Ausdruck nicht in place aendern,
-- deshalb wird die Tabelle neu aufgebaut. IDs und Trades bleiben erhalten.
-- Es aendert keine Order, keinen Stop, keine Menge, keine Auswahl und keine
-- Risikogrenze. Die Regeln stehen in docs/EVIDENZ-SCHEMA.md, Abschnitt 7.

CREATE TABLE schatten_kandidaten_neu (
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
        CHECK (status IN ('offen', 'weiter', 'fertig', 'ohne_parameter')),
    trades INTEGER NOT NULL DEFAULT 0,
    kennzahlen TEXT NOT NULL DEFAULT '{}',
    benchmark_pct REAL,
    ausgewertet_am TEXT,
    begruendung TEXT NOT NULL DEFAULT ''
);

INSERT INTO schatten_kandidaten_neu (
    id, validierung_id, eingefroren_am, symbol, strategie, zeitrahmen,
    parameter, parameter_hash, strategie_version, daten_fingerabdruck,
    daten_bis, urteil, regeln, status, trades, kennzahlen, benchmark_pct,
    ausgewertet_am, begruendung
)
SELECT
    id, validierung_id, eingefroren_am, symbol, strategie, zeitrahmen,
    parameter, parameter_hash, strategie_version, daten_fingerabdruck,
    daten_bis, urteil, regeln, status, trades, kennzahlen, benchmark_pct,
    ausgewertet_am, begruendung
FROM schatten_kandidaten;

DROP TABLE schatten_kandidaten;
ALTER TABLE schatten_kandidaten_neu RENAME TO schatten_kandidaten;

CREATE INDEX IF NOT EXISTS ix_schatten_kandidaten_status
    ON schatten_kandidaten(status, symbol);
