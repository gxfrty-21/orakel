-- Paper-Nachweis, Migration 21.
-- Friert die Sechs-Monats-Untergrenze je Registrierung ein. Ein stop ist erst
-- zulaessig, wenn mindestens min_trades Paper-Trades vorliegen und die Frist
-- ab dem ersten Paper-Trade abgelaufen ist. Bestandszeilen erhalten sechs
-- Monate.
-- Es aendert keine Order, keinen Stop, keine Menge und keine Risikogrenze.
-- Die Regeln stehen in docs/EVIDENZ-SCHEMA.md, Abschnitt 8.

ALTER TABLE paper_nachweis
    ADD COLUMN min_monate INTEGER NOT NULL DEFAULT 6;
