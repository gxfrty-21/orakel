-- Selbstlernschleife, Migration 7.
-- Additiv: Die Gewichte sind eine Momentaufnahme, kein Eingriff in Trades,
-- Validierungen, Risikogrenzen oder die Paper-Sperre.

PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS strategie_gewichte (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    strategie TEXT NOT NULL,
    gewicht REAL NOT NULL CHECK (gewicht >= 0.0 AND gewicht <= 1.0),
    trades INTEGER NOT NULL DEFAULT 0,
    win_rate REAL,
    expectancy REAL,
    profit_factor REAL,
    drawdown_pct REAL,
    validierungen INTEGER NOT NULL DEFAULT 0,
    bestanden INTEGER NOT NULL DEFAULT 0,
    prior REAL,
    quelle TEXT NOT NULL DEFAULT '',
    berechnet_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_strategie_gewichte_strategie
    ON strategie_gewichte(strategie, id);

CREATE TABLE IF NOT EXISTS lern_laeufe (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    berechnet_at TEXT NOT NULL,
    trades INTEGER NOT NULL DEFAULT 0,
    validierungen INTEGER NOT NULL DEFAULT 0,
    strategien INTEGER NOT NULL DEFAULT 0,
    gewichte_json TEXT NOT NULL DEFAULT '[]',
    hinweis TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_lern_laeufe_zeit
    ON lern_laeufe(berechnet_at, id);
