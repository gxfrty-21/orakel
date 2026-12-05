-- Spider-Crawler Schritt 5 (Weiterleitung), Migration 12.
-- Merkt sich je Seite, mit welcher Weiterleitung (intel_weiterleitungen.kennung)
-- sie an eine Abteilung ging: jede Seite höchstens einmal.
-- Handelsdaten werden nicht berührt.

CREATE TABLE IF NOT EXISTS crawler_weiterleitungen (
    seite_id INTEGER PRIMARY KEY REFERENCES crawler_seiten(id) ON DELETE CASCADE,
    lauf_id INTEGER NOT NULL REFERENCES crawler_laeufe(id) ON DELETE CASCADE,
    kennung TEXT NOT NULL,
    abteilung TEXT NOT NULL,
    thema TEXT NOT NULL,
    grund TEXT NOT NULL,
    erstellt_am TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_crawler_weiterleitungen_lauf ON crawler_weiterleitungen(lauf_id);
