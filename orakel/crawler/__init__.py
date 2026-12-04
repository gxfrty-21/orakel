"""Spider-Crawler — läuft von Start-URLs aus einen begrenzten Ausschnitt ab.

Schritt 1 (Gerüst, Warteschlange, Abruf), Schritt 2 (Extraktion: Haupttext,
Zitate, Sprache, Inhalts-Duplikate) und Schritt 3 (Confidence-Routing ohne
Sprachmodell, offene Freigaben für Menschen). Grundlage ist
``docs/spider/crawler/SPEZIFIKATION.md`` (Branch ``spider/netz-snapshot``).
Der Crawler ergänzt ``orakel/spider.py`` (RSS) und ersetzt ihn nicht.

Harte Grenzen, die dieser Code nicht abschaltbar einhält:

- Nur Hosts aus ``[crawler] host_whitelist`` werden abgerufen.
- ``robots.txt`` wird je Host vor dem ersten Abruf geladen; ``Disallow`` und
  ``Crawl-delay`` gelten. Ist ``robots.txt`` nicht lesbar (Zeitüberschreitung,
  5xx, 401/403), wird der Host in diesem Lauf nicht abgerufen.
- Mindestabstand je Host, Grössenlimit, harter Timeout, Seiten-, Tiefen- und
  Zeitbudget.
- Keine Handelsentscheidung, kein Schreibzugriff auf Handelsdaten.
"""
