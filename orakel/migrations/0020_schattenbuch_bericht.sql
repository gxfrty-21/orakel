-- Schattenbuch, Migration 20.
-- S1: Auch die Kandidaten des Strategie-Berichts werden eingefroren, ohne eine
-- Validierung zu speichern. Ein Berichtskandidat hat validierung_id = NULL und
-- herkunft = 'bericht'. Ein Kandidat wird ueber Symbol, Strategie,
-- Datenfingerabdruck, Parameter-Hash und Strategieversion einmal gefuehrt.
-- SQLite kann NOT NULL nicht in place entfernen, deshalb wird die Tabelle neu
-- aufgebaut. IDs und Schatten-Trades bleiben erhalten. Es aendert keine Order,
-- keinen Stop, keine Menge, keine Auswahl und keine Risikogrenze. Die Regeln
-- stehen in docs/EVIDENZ-SCHEMA.md, Abschnitt 7.

CREATE TABLE schatten_kandidaten_neu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    validierung_id INTEGER UNIQUE,
    herkunft TEXT NOT NULL DEFAULT 'pipeline'
        CHECK (herkunft IN ('pipeline', 'bericht')),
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
    id, validierung_id, herkunft, eingefroren_am, symbol, strategie, zeitrahmen,
    parameter, parameter_hash, strategie_version, daten_fingerabdruck,
    daten_bis, urteil, regeln, status, trades, kennzahlen, benchmark_pct,
    ausgewertet_am, begruendung
)
SELECT
    id, validierung_id, 'pipeline', eingefroren_am, symbol, strategie, zeitrahmen,
    parameter, parameter_hash, strategie_version, daten_fingerabdruck,
    daten_bis, urteil, regeln, status, trades, kennzahlen, benchmark_pct,
    ausgewertet_am, begruendung
FROM schatten_kandidaten;

DROP TABLE schatten_kandidaten;
ALTER TABLE schatten_kandidaten_neu RENAME TO schatten_kandidaten;

CREATE INDEX IF NOT EXISTS ix_schatten_kandidaten_status
    ON schatten_kandidaten(status, symbol);

CREATE INDEX IF NOT EXISTS ix_schatten_kandidaten_schluessel
    ON schatten_kandidaten(
        symbol, strategie, daten_fingerabdruck, parameter_hash,
        strategie_version
    );

-- Ein Berichtskandidat darf je Daten- und Logikbasis nur einmal entstehen.
CREATE UNIQUE INDEX IF NOT EXISTS ux_schatten_kandidaten_bericht
    ON schatten_kandidaten(
        symbol, strategie, daten_fingerabdruck, parameter_hash,
        strategie_version
    )
    WHERE herkunft = 'bericht';
