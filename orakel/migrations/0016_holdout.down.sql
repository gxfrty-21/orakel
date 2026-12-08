-- Downgrade zu 0016_holdout.sql.
-- ACHTUNG: entfernt das Holdout-Protokoll samt allen Öffnungen. Die
-- Validierungen und Trades bleiben erhalten; die Zahl der Holdout-Öffnungen
-- ist danach nicht mehr belegt.

DROP INDEX IF EXISTS ix_holdout_validierung;
DROP INDEX IF EXISTS ix_holdout_datenbasis;
DROP TABLE IF EXISTS holdout_zugriffe;
