-- Rückfall: entfernt nur das Prüfsummen-Register, nicht die Kerzen.
DROP INDEX IF EXISTS ix_datenimporte_zeit;
DROP INDEX IF EXISTS ux_datenimporte_quelle;
DROP TABLE IF EXISTS datenimporte;
