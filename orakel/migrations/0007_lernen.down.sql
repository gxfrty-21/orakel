-- Rückrollung der Selbstlernschleife. Es werden nur die beiden neuen
-- Tabellen entfernt; Trades, Validierungen und die Paper-Sperre bleiben
-- unverändert.

DROP INDEX IF EXISTS ix_lern_laeufe_zeit;
DROP TABLE IF EXISTS lern_laeufe;
DROP INDEX IF EXISTS ix_strategie_gewichte_strategie;
DROP TABLE IF EXISTS strategie_gewichte;
