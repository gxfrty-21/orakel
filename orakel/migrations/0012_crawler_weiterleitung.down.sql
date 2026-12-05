-- Rückfall: entfernt die Zuordnung Crawler-Seite → Weiterleitung.
DROP INDEX IF EXISTS ix_crawler_weiterleitungen_lauf;
DROP TABLE IF EXISTS crawler_weiterleitungen;
