-- Experiment- und Evidenzregister, Migration 23.
-- Je Kandidat (Symbol, Strategie, Parameter-Hash) haelt die Tabelle die vorab
-- eingefrorenen Validierungs-Gates, deren Hash und das Holdout-Budget fest.
-- Die Tabelle ist additiv; sie aendert keine Validierung, keine Order, keine
-- Auswahl, keine Grenze, kein Richter-Regelwerk und kein order_freigabe.
-- Eine Zeile ist unveraenderlich: UPDATE, DELETE und REPLACE verweigern
-- Trigger (REPLACE umgeht DELETE-Trigger, deshalb zusaetzlich BEFORE INSERT).

CREATE TABLE IF NOT EXISTS experimente (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    angelegt_am TEXT NOT NULL,
    symbol TEXT NOT NULL,
    strategie TEXT NOT NULL,
    parameter TEXT NOT NULL,
    parameter_hash TEXT NOT NULL,
    paper_schluessel TEXT NOT NULL,
    zeitrahmen TEXT NOT NULL DEFAULT 'M15',
    titel TEXT NOT NULL DEFAULT '',
    hypothese TEXT NOT NULL DEFAULT '',
    gates TEXT NOT NULL,
    gates_hash TEXT NOT NULL,
    holdout_budget INTEGER NOT NULL CHECK (holdout_budget >= 0),
    UNIQUE (symbol, strategie, parameter_hash)
);

CREATE TRIGGER IF NOT EXISTS trg_experimente_unveraenderlich_insert
BEFORE INSERT ON experimente
WHEN EXISTS (
    SELECT 1 FROM experimente
    WHERE id = NEW.id
       OR (symbol = NEW.symbol AND strategie = NEW.strategie
           AND parameter_hash = NEW.parameter_hash)
)
BEGIN
    SELECT RAISE(ABORT, 'Experiment ist bereits registriert; Ersetzen ist gesperrt.');
END;

CREATE TRIGGER IF NOT EXISTS trg_experimente_unveraenderlich_update
BEFORE UPDATE ON experimente
BEGIN
    SELECT RAISE(ABORT, 'Experimente sind unveraenderlich; bitte neu registrieren.');
END;

CREATE TRIGGER IF NOT EXISTS trg_experimente_unveraenderlich_delete
BEFORE DELETE ON experimente
BEGIN
    SELECT RAISE(ABORT, 'Experimente sind unveraenderlich; Loeschen ist gesperrt.');
END;
