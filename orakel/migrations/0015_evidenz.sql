-- Evidenz-Schema, Migration 15.
-- Jede neue Validierung wird an die Kerzen, die Konfiguration und den Code
-- gebunden, mit denen sie entstanden ist. Bestandszeilen bleiben leer und
-- gelten ausdrücklich nicht als belegt. Die Regeln stehen in
-- docs/EVIDENZ-SCHEMA.md; es ändert keine Handelslogik und keine Grenze.

ALTER TABLE validierungen ADD COLUMN daten_fingerabdruck TEXT NOT NULL DEFAULT '';
ALTER TABLE validierungen ADD COLUMN daten_von TEXT NOT NULL DEFAULT '';
ALTER TABLE validierungen ADD COLUMN daten_bis TEXT NOT NULL DEFAULT '';
ALTER TABLE validierungen ADD COLUMN kerzen INTEGER NOT NULL DEFAULT 0;
ALTER TABLE validierungen ADD COLUMN config_hash TEXT NOT NULL DEFAULT '';
ALTER TABLE validierungen ADD COLUMN code_commit TEXT NOT NULL DEFAULT '';
ALTER TABLE validierungen ADD COLUMN strategie_version TEXT NOT NULL DEFAULT '';
CREATE INDEX IF NOT EXISTS ix_val_fingerabdruck ON validierungen(daten_fingerabdruck);
