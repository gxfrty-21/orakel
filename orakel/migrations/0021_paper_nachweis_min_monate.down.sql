-- Downgrade zu 0021_paper_nachweis_min_monate.sql.
-- Entfernt nur die eingefrorene Mindestdauer. Registrierungen, Grenzen, LLR
-- und Entscheidungen bleiben erhalten. Mit dem neuen Code gilt danach wieder
-- der feste Sechs-Monats-Wert; mit dem alten Code entfaellt die Untergrenze.

ALTER TABLE paper_nachweis DROP COLUMN min_monate;
