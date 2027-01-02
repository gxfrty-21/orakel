"""Orakel Trading-Engine.

Grundsätze (unveränderlich, siehe config.toml und Meister-Prompt):
- Paper-Trading ist die Grundlage; Echtgeld bleibt gesperrt und es gibt keinen Pfad zu Echtgeld-Orders. Demo-Orders sind ausschliesslich über die verifizierte Demo-Freigabe (`demo.toml`) für das MT5-Demo-Konto 5060216872 auf MetaQuotes-Demo freigegeben.
- Fakten-Datenbank (SQLite) ist die einzige Wahrheit. Das Dashboard ist ein Spiegel.
- Der Richter entscheidet über Strategien, nicht die KI.
"""

__version__ = "0.1.0"
SCHEMA = 2
