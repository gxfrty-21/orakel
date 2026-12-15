"""Handelskern des Orakels: Daten, Strategien, Backtest, Richter, Risiko, Paper.

Der Kern darf ausschliesslich Module aus diesem Paket sowie die gemeinsamen
Basen ``orakel.config`` und ``orakel.datenakte`` importieren. Alles andere
bleibt draussen, auch die Zulieferung wie ``orakel.seed``, ``orakel.spider``
oder ``orakel.pipeline``;
die Grenze prüft ``import-linter`` in der CI (Vertrag in ``.importlinter``).
"""
