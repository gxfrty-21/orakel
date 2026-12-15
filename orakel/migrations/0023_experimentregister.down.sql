-- Downgrade zu 0023_experimentregister.sql.
-- Entfernt nur das Experimentregister; Validierungen, Holdout-Protokoll,
-- Schattenbuch, Paper-Nachweis und alle Handelsdaten bleiben.

DROP TRIGGER IF EXISTS trg_experimente_unveraenderlich_delete;
DROP TRIGGER IF EXISTS trg_experimente_unveraenderlich_update;
DROP TRIGGER IF EXISTS trg_experimente_unveraenderlich_insert;
DROP TABLE IF EXISTS experimente;
