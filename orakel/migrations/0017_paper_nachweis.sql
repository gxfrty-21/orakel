-- Paper-Nachweis, Migration 17.
-- Vorab registrierte SPRT-Pruefung der tatsaechlichen Paper-Ergebnisse.
-- Die Registrierung liegt vor dem ersten Paper-Trade und friert Alpha, Beta,
-- Mindesteffekt, Mindeststichprobe, Sigma und die Grenzen A/B ein. Das Modul
-- schreibt nur diese Tabelle; Orders, Stopps, Positionen, Kontostand und
-- Risikogrenzen bleiben unberuehrt. Die Regeln stehen in
-- docs/EVIDENZ-SCHEMA.md, Abschnitt 8.

CREATE TABLE IF NOT EXISTS paper_nachweis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registriert_am TEXT NOT NULL,
    strategie TEXT NOT NULL,
    schluessel TEXT NOT NULL,
    symbol TEXT NOT NULL,
    hypothese TEXT NOT NULL,
    alpha REAL NOT NULL,
    beta REAL NOT NULL,
    mindest_effekt REAL NOT NULL,
    min_trades INTEGER NOT NULL,
    sigma REAL NOT NULL,
    grenzen TEXT NOT NULL,
    teststatistik TEXT NOT NULL DEFAULT 'SPRT',
    llr REAL,
    trades INTEGER NOT NULL DEFAULT 0,
    abgeschlossen_am TEXT,
    status TEXT NOT NULL CHECK (status IN ('weiter', 'stop', 'unklar')),
    entscheidung TEXT NOT NULL DEFAULT '' CHECK (entscheidung IN ('', 'H0', 'H1')),
    begruendung TEXT NOT NULL DEFAULT '',
    UNIQUE (schluessel, symbol)
);

CREATE INDEX IF NOT EXISTS ix_paper_nachweis_status
    ON paper_nachweis(status);
