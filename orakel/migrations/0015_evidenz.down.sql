-- Downgrade zu 0015_evidenz.sql.
-- ACHTUNG: entfernt den Prüfpass. Die Validierungen und Trades bleiben
-- erhalten, verlieren aber ihre Bindung an Daten, Konfiguration und Code.
DROP INDEX IF EXISTS ix_val_fingerabdruck;
ALTER TABLE validierungen DROP COLUMN strategie_version;
ALTER TABLE validierungen DROP COLUMN code_commit;
ALTER TABLE validierungen DROP COLUMN config_hash;
ALTER TABLE validierungen DROP COLUMN kerzen;
ALTER TABLE validierungen DROP COLUMN daten_bis;
ALTER TABLE validierungen DROP COLUMN daten_von;
ALTER TABLE validierungen DROP COLUMN daten_fingerabdruck;
