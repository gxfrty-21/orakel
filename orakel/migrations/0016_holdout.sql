-- Holdout-Protokoll, Migration 16.
-- Jede Öffnung des versiegelten Holdouts wird festgehalten: je Aufruf genau
-- eine Zeile, auch wenn die Prüfung mit einem Fehler endet. Die Zeile ist an
-- die Validierung gebunden, sobald deren ID feststeht; vorher bleibt
-- validierung_id NULL. Es ändert keine Handelslogik, keine Grenze und keine
-- Auswahl. Die Regeln stehen in docs/EVIDENZ-SCHEMA.md, Abschnitt 6.

CREATE TABLE IF NOT EXISTS holdout_zugriffe (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    validierung_id INTEGER,
    lauf TEXT NOT NULL DEFAULT '',
    symbol TEXT NOT NULL DEFAULT '',
    strategie TEXT NOT NULL DEFAULT '',
    parameter_hash TEXT NOT NULL DEFAULT '',
    daten_fingerabdruck TEXT NOT NULL DEFAULT '',
    zweck TEXT NOT NULL CHECK (zweck IN ('pipeline', 'bericht')),
    zeit TEXT NOT NULL,
    ergebnis TEXT NOT NULL CHECK (ergebnis IN ('bestanden', 'abgelehnt', 'fehler')),
    grund TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS ix_holdout_datenbasis
    ON holdout_zugriffe(daten_fingerabdruck, symbol, strategie);
CREATE INDEX IF NOT EXISTS ix_holdout_validierung
    ON holdout_zugriffe(validierung_id);
