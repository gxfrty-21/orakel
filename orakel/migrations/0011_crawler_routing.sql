-- Spider-Crawler Schritt 3 (Routing), Migration 11.
-- Entscheidungen mit vollständigem Protokoll (Spezifikation §8), offene
-- Freigaben für Menschen und die Priorität der Warteschlange.
-- Handelsdaten werden nicht berührt.

ALTER TABLE crawler_seiten ADD COLUMN prioritaet REAL NOT NULL DEFAULT 0;

-- gegenstand: 'link_folgen' (bezug = Ziel-URL) oder 'daten_uebernehmen'
-- (bezug = Seiten-URL); je Lauf, Gegenstand und Bezug höchstens eine Zeile.
-- route: 'deterministic' oder 'human'; ergebnis 'offen' nur bei 'human'.
CREATE TABLE IF NOT EXISTS crawler_entscheidungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lauf_id INTEGER NOT NULL REFERENCES crawler_laeufe(id) ON DELETE CASCADE,
    seite_id INTEGER,
    gegenstand TEXT NOT NULL,
    bezug TEXT NOT NULL,
    merkmale TEXT NOT NULL,
    teilwerte TEXT NOT NULL,
    rohwert REAL NOT NULL,
    konfidenz REAL NOT NULL,
    schwelle REAL NOT NULL,
    route TEXT NOT NULL,
    ergebnis TEXT NOT NULL,
    begruendung TEXT NOT NULL,
    regel_version TEXT NOT NULL,
    erstellt_am TEXT NOT NULL,
    UNIQUE (lauf_id, gegenstand, bezug)
);

-- Offene Freigaben bleiben 'pending', bis ein Mensch 'ja' oder 'nein' sagt.
CREATE TABLE IF NOT EXISTS crawler_freigaben (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lauf_id INTEGER NOT NULL REFERENCES crawler_laeufe(id) ON DELETE CASCADE,
    entscheidung_id INTEGER NOT NULL UNIQUE
        REFERENCES crawler_entscheidungen(id) ON DELETE CASCADE,
    frage TEXT NOT NULL,
    kontext TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'pending',
    entschieden_am TEXT,
    entschieden_von TEXT,
    notiz TEXT
);
CREATE INDEX IF NOT EXISTS ix_crawler_freigaben_status ON crawler_freigaben(status, lauf_id);
