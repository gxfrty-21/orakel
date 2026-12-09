-- Downgrade zu 0017_paper_nachweis.sql.
-- ACHTUNG: entfernt die Paper-Nachweise samt Registrierungen und Ergebnissen.
-- Paper-Trades, Positionen, Kontostand und Validierungen bleiben erhalten;
-- die vorab festgelegten Grenzen sind danach nicht mehr belegt.

DROP INDEX IF EXISTS ix_paper_nachweis_status;
DROP TABLE IF EXISTS paper_nachweis;
