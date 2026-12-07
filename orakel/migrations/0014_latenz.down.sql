-- Downgrade zu 0014_latenz.sql.
-- ACHTUNG: entfernt die Messungen und den Abrufzeitstempel der Artikel.
DROP INDEX IF EXISTS ix_crawler_abrufe_zeit;
DROP TABLE IF EXISTS latenz_messungen;
ALTER TABLE artikel DROP COLUMN abgerufen_am;
