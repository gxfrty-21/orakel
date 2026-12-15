-- Downgrade zu 0022_datenakten.sql.
-- Entfernt nur die Datenakten; Kerzen, Importe und alle Handelsdaten bleiben.

DROP INDEX IF EXISTS ix_datenakten_status;
DROP TABLE IF EXISTS datenakten;
