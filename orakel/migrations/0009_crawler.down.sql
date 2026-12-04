-- Rückfall: entfernt alle Crawler-Tabellen samt Inhalt; Handelsdaten bleiben.
DROP INDEX IF EXISTS ix_crawler_abrufe_lauf;
DROP INDEX IF EXISTS ix_crawler_kanten_lauf;
DROP INDEX IF EXISTS ix_crawler_seiten_warteschlange;
DROP TABLE IF EXISTS crawler_host_regeln;
DROP TABLE IF EXISTS crawler_abrufe;
DROP TABLE IF EXISTS crawler_kanten;
DROP TABLE IF EXISTS crawler_seiten;
DROP TABLE IF EXISTS crawler_laeufe;
