-- Rückfall: entfernt Haupttexte, Zitate und den Duplikat-Verweis der Crawler-Seiten.
DROP INDEX IF EXISTS ix_crawler_zitate_seite;
DROP TABLE IF EXISTS crawler_zitate;
DROP TABLE IF EXISTS crawler_texte;
DROP INDEX IF EXISTS ix_crawler_seiten_hash;
ALTER TABLE crawler_seiten DROP COLUMN duplikat_von;
