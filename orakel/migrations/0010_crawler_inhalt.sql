-- Spider-Crawler Schritt 2 (Extraktion), Migration 10.
-- Haupttext und Zitate je Seite sowie der Verweis auf eine inhaltsgleiche
-- frühere Seite desselben Laufs. Handelsdaten werden nicht berührt.

ALTER TABLE crawler_seiten ADD COLUMN duplikat_von INTEGER;
CREATE INDEX IF NOT EXISTS ix_crawler_seiten_hash ON crawler_seiten(lauf_id, inhalt_hash);

CREATE TABLE IF NOT EXISTS crawler_texte (
    seite_id INTEGER PRIMARY KEY REFERENCES crawler_seiten(id) ON DELETE CASCADE,
    lauf_id INTEGER NOT NULL,
    haupttext TEXT NOT NULL,
    gekuerzt INTEGER NOT NULL DEFAULT 0
);

-- art: 'woertlich' (blockquote/q, position = Zeichen im Haupttext) oder
-- 'beleg' (Einzelnachweis, position = Reihenfolge auf der Seite).
CREATE TABLE IF NOT EXISTS crawler_zitate (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lauf_id INTEGER NOT NULL,
    seite_id INTEGER NOT NULL REFERENCES crawler_seiten(id) ON DELETE CASCADE,
    art TEXT NOT NULL,
    text TEXT NOT NULL,
    position INTEGER NOT NULL,
    absatz INTEGER,
    quelle_url TEXT
);
CREATE INDEX IF NOT EXISTS ix_crawler_zitate_seite ON crawler_zitate(lauf_id, seite_id);
