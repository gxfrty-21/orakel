-- Rückfall: entfernt die Veröffentlichungstermine.
DROP INDEX IF EXISTS ix_termine_zeitpunkt;
DROP TABLE IF EXISTS veroeffentlichungstermine;
