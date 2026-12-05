-- Veröffentlichungstermine (Spider-Crawler Schritt 7), Migration 13.
-- Offizielle Kalender (iCal) von SNB, BLS und BEA; zum Termin wird der
-- passende Feed gezielt abgefragt. Handelsdaten werden nicht berührt.

CREATE TABLE IF NOT EXISTS veroeffentlichungstermine (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quelle TEXT NOT NULL,
    uid TEXT NOT NULL,
    titel TEXT NOT NULL,
    zeitpunkt TEXT NOT NULL,          -- UTC, ISO 8601
    geladen_am TEXT NOT NULL,
    versuche INTEGER NOT NULL DEFAULT 0,
    letzter_versuch TEXT,
    erledigt_am TEXT,
    ergebnis TEXT,
    UNIQUE (quelle, uid)
);
CREATE INDEX IF NOT EXISTS ix_termine_zeitpunkt ON veroeffentlichungstermine(zeitpunkt);
