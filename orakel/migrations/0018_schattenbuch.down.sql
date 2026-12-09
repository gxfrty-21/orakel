-- Downgrade zu 0018_schattenbuch.sql.
-- ACHTUNG: entfernt eingefrorene Schattenkandidaten und ihre Trades.
-- Validierungen, Trades, Positionen, Kontostand und Auswahl bleiben erhalten.

DROP INDEX IF EXISTS ix_schatten_trades_kandidat;
DROP TABLE IF EXISTS schatten_trades;
DROP INDEX IF EXISTS ix_schatten_kandidaten_status;
DROP TABLE IF EXISTS schatten_kandidaten;
