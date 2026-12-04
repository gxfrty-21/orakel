-- Spider-Crawler (Schritt 1), Migration 9.
-- Eigene Tabellen mit Präfix `crawler_`; Handelsdaten werden nicht berührt.
-- Grundlage: docs/spider/crawler/SPEZIFIKATION.md §6 (Branch spider/netz-snapshot).

CREATE TABLE IF NOT EXISTS crawler_laeufe (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gestartet_am TEXT NOT NULL,
    beendet_am TEXT,
    konfiguration TEXT NOT NULL,
    status TEXT NOT NULL,
    zaehler TEXT NOT NULL DEFAULT '{}'
);

-- Eine Zeile je normalisierter URL und Lauf: zugleich Warteschlange
-- (status 'wartend' / 'in_arbeit') und Ergebnis.
CREATE TABLE IF NOT EXISTS crawler_seiten (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lauf_id INTEGER NOT NULL REFERENCES crawler_laeufe(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    url_normal TEXT NOT NULL,
    host TEXT NOT NULL,
    tiefe INTEGER NOT NULL,
    umleitungen INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    grund TEXT,
    versuche INTEGER NOT NULL DEFAULT 0,
    lease_bis REAL,
    naechster_versuch REAL NOT NULL DEFAULT 0,
    http_status INTEGER,
    inhaltstyp TEXT,
    bytes INTEGER,
    titel TEXT,
    sprache TEXT,
    zeichenzahl INTEGER,
    inhalt_hash TEXT,
    geholt_am TEXT,
    UNIQUE (lauf_id, url_normal)
);
CREATE INDEX IF NOT EXISTS ix_crawler_seiten_warteschlange
    ON crawler_seiten(lauf_id, status, tiefe, id);

CREATE TABLE IF NOT EXISTS crawler_kanten (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lauf_id INTEGER NOT NULL REFERENCES crawler_laeufe(id) ON DELETE CASCADE,
    von_seite_id INTEGER NOT NULL,
    nach_url_norm TEXT NOT NULL,
    nach_seite_id INTEGER,
    art TEXT NOT NULL,
    ankertext TEXT,
    position INTEGER,
    rel TEXT
);
CREATE INDEX IF NOT EXISTS ix_crawler_kanten_lauf ON crawler_kanten(lauf_id, von_seite_id);

-- Jede einzelne HTTP-Anfrage (auch robots.txt und Wiederholungen): Nachweis
-- für «genau einmal» und für die eingehaltenen Abstände je Host.
CREATE TABLE IF NOT EXISTS crawler_abrufe (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lauf_id INTEGER NOT NULL REFERENCES crawler_laeufe(id) ON DELETE CASCADE,
    seite_id INTEGER,
    art TEXT NOT NULL,
    url TEXT NOT NULL,
    host TEXT NOT NULL,
    zeit REAL NOT NULL,
    http_status INTEGER,
    fehlerklasse TEXT,
    dauer_ms INTEGER
);
CREATE INDEX IF NOT EXISTS ix_crawler_abrufe_lauf ON crawler_abrufe(lauf_id, host, zeit);

CREATE TABLE IF NOT EXISTS crawler_host_regeln (
    host TEXT PRIMARY KEY,
    http_status INTEGER,
    crawl_delay REAL,
    robots_text TEXT,
    geladen_am TEXT
);
