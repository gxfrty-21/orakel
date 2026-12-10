-- Downgrade zu 0020_schattenbuch_bericht.sql.
-- ACHTUNG: entfernt die Kandidaten des Strategie-Berichts samt ihren
-- Schatten-Trades, weil die alte Tabelle validierung_id NOT NULL verlangt.
-- Kandidaten aus Pipeline-Validierungen bleiben mit ID, Status und Trades
-- erhalten.

DELETE FROM schatten_trades
WHERE kandidat_id IN (
    SELECT id FROM schatten_kandidaten WHERE herkunft = 'bericht'
);
DELETE FROM schatten_kandidaten WHERE herkunft = 'bericht';

CREATE TABLE schatten_kandidaten_alt (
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

INSERT INTO schatten_kandidaten_alt (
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
ALTER TABLE schatten_kandidaten_alt RENAME TO schatten_kandidaten;

CREATE INDEX IF NOT EXISTS ix_schatten_kandidaten_status
    ON schatten_kandidaten(status, symbol);
