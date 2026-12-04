-- Rückfall: entfernt Entscheidungen, Freigaben und die Priorität der Crawler-Seiten.
DROP INDEX IF EXISTS ix_crawler_freigaben_status;
DROP TABLE IF EXISTS crawler_freigaben;
DROP TABLE IF EXISTS crawler_entscheidungen;
ALTER TABLE crawler_seiten DROP COLUMN prioritaet;
