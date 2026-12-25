# Level-Wiedereinstieg: Prüfung am Richter

Strategie `level_reentry` · Zeitrahmen **H1** · Quelle: daten/stufe1/prepared/h1-utc (Stufe-1-Aufbereitung, echte H1-Kerzen; nur Entwicklung bis 2023-12-31) · Stand 2026-12-25T18:49:34+01:00

Geprüft: **1206** Kandidaten auf 1206 Symbolen. Entwicklungsurteil (nur Walk-Forward bis 2023-12-31): bestanden **162**, abgelehnt: **1044**, ohne Parameter: **417**. Holdout nicht bewertet (versiegelt): Kaufen-und-Halten-Vergleich und 8×-Holdout-Zähler entfallen. Der Holdout ist versiegelt; der Kostentest umfasst nur den Walk-Forward-Teil.

> **Versiegelter Holdout:** Der Bericht nutzt die feste Stufe-1-Grenze `2023-12-31` (Entwicklung bis `2024-01-01T00:00:00Z`). Holdout-Preise wurden weder geladen noch an den Richter gegeben; alle Holdout-Spalten bleiben leer. Bewertet wurde ausschliesslich der Walk-Forward-Teil im Entwicklungsteil; Seite B blieb versiegelt.

## Regeln

- Level unten: tiefstes Tief der letzten N Kerzen vor der Kerze.
- Einstieg: Kerze berührt das Level und schliesst wieder darüber.
- Stop: unter dem tiefsten Tief der Einstiegskerze, minus 0,1 %.
- Ziel: höchstes Hoch der letzten N Kerzen beim Einstieg; Ausstieg, sobald eine Kerze darauf oder darüber schliesst.
- Nach einem Stop oder einem Bruch des Levels ist der nächste Einstieg erst an einem anderen Level erlaubt, mindestens 1 ATR entfernt.

## Ergebnisse

Holdout-Spalten sind absichtlich leer (Holdout versiegelt). Die Spalte Urteil ist das Walk-Forward-Entwicklungsurteil bis 2023-12-31.

| Symbol | Kerzen | Parameter | WF Trades | WF Netto % | WF PF | WF max DD % | Holdout Trades (versiegelt) | Holdout Netto % (versiegelt) | Holdout PF (versiegelt) | K&H % (versiegelt) | K&H nur Deckel % (versiegelt) | K&H gedeckelt % (versiegelt) | Mehrwert gedeckelt pp (versiegelt) | WF-Urteil (Entwicklung) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A | 35669 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 64 | -5.48 | 0.51 | 5.61 | 0 | – | – | – | – | – | – | abgelehnt |
| AA | 35725 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 163 | -5.32 | 0.88 | 14.13 | 0 | – | – | – | – | – | – | abgelehnt |
| AAL | 17704 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AAOI | 17955 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ABEV | 17792 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ABM | 35586 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 151 | 12.64 | 1.47 | 6.29 | 0 | – | – | – | – | – | – | bestanden |
| ABT | 35696 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 85 | 0.63 | 1.06 | 5.56 | 0 | – | – | – | – | – | – | abgelehnt |
| ACCO | 20459 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ACES | 8467 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ACHC | 21258 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 71 | 2.21 | 1.20 | 4.43 | 0 | – | – | – | – | – | – | bestanden |
| ACIW | 28843 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ACLS | 35590 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 145 | -12.67 | 0.66 | 15.38 | 0 | – | – | – | – | – | – | abgelehnt |
| ACT | 11182 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ACWI | 27348 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ADBE | 35703 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 203 | -3.25 | 0.90 | 7.65 | 0 | – | – | – | – | – | – | abgelehnt |
| ADI | 35676 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 133 | -0.83 | 0.96 | 7.11 | 0 | – | – | – | – | – | – | abgelehnt |
| ADMA | 15091 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 57 | -18.12 | 0.21 | 18.67 | 0 | – | – | – | – | – | – | abgelehnt |
| ADNT | 12578 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 52 | 1.68 | 1.14 | 6.29 | 0 | – | – | – | – | – | – | abgelehnt |
| ADP | 35677 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ADT | 16712 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ADUS | 23524 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 102 | -3.98 | 0.78 | 10.80 | 0 | – | – | – | – | – | – | abgelehnt |
| ADX | 35392 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 57 | -1.12 | 0.83 | 3.24 | 0 | – | – | – | – | – | – | abgelehnt |
| AEE | 35657 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 188 | 1.81 | 1.09 | 8.12 | 0 | – | – | – | – | – | – | abgelehnt |
| AEG | 35506 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AEM | 35662 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 273 | -7.86 | 0.82 | 13.33 | 0 | – | – | – | – | – | – | abgelehnt |
| AEO | 31012 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 37 | 0.82 | 1.11 | 5.58 | 0 | – | – | – | – | – | – | abgelehnt |
| AEP | 35676 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 174 | -5.74 | 0.71 | 11.80 | 0 | – | – | – | – | – | – | abgelehnt |
| AFG | 35609 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 112 | 1.56 | 1.10 | 7.45 | 0 | – | – | – | – | – | – | abgelehnt |
| AFL | 35680 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 261 | 0.49 | 1.02 | 6.55 | 0 | – | – | – | – | – | – | abgelehnt |
| AGEN | 35481 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 209 | -21.24 | 0.70 | 25.70 | 0 | – | – | – | – | – | – | abgelehnt |
| AGI | 23412 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AGL | 18351 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 129 | -2.12 | 0.93 | 11.15 | 0 | – | – | – | – | – | – | abgelehnt |
| AGO | 34530 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AGX | 27375 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 188 | -2.86 | 0.90 | 9.91 | 0 | – | – | – | – | – | – | abgelehnt |
| AGYS | 35067 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AGZD | 10826 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AIA | 27033 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 107 | -1.89 | 0.89 | 5.47 | 0 | – | – | – | – | – | – | abgelehnt |
| AIG | 35708 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AIQ | 32576 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 93 | 4.86 | 1.33 | 5.94 | 0 | – | – | – | – | – | – | abgelehnt |
| AIR | 35587 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 106 | 8.61 | 1.41 | 11.58 | 0 | – | – | – | – | – | – | abgelehnt |
| AIT | 35574 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 127 | 11.28 | 1.55 | 5.11 | 0 | – | – | – | – | – | – | bestanden |
| ALC | 19884 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 92 | 9.05 | 1.81 | 3.14 | 0 | – | – | – | – | – | – | abgelehnt |
| ALG | 34001 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 178 | -6.97 | 0.76 | 12.66 | 0 | – | – | – | – | – | – | abgelehnt |
| ALGT | 29865 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 116 | 18.91 | 1.77 | 6.92 | 0 | – | – | – | – | – | – | abgelehnt |
| ALK | 35644 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 176 | 8.10 | 1.24 | 9.05 | 0 | – | – | – | – | – | – | bestanden |
| ALLE | 18716 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ALLO | 9166 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ALT | 23363 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 106 | 38.46 | 1.83 | 8.08 | 0 | – | – | – | – | – | – | abgelehnt |
| AM | 33392 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 246 | -14.75 | 0.75 | 23.33 | 0 | – | – | – | – | – | – | abgelehnt |
| AMAT | 35734 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AMC | 26342 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | 28.11 | 1.48 | 14.91 | 0 | – | – | – | – | – | – | abgelehnt |
| AMCR | 14488 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 63 | -2.13 | 0.79 | 5.62 | 0 | – | – | – | – | – | – | abgelehnt |
| AME | 35637 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 132 | 9.66 | 1.55 | 4.56 | 0 | – | – | – | – | – | – | bestanden |
| AMG | 35594 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 250 | 1.73 | 1.04 | 14.27 | 0 | – | – | – | – | – | – | abgelehnt |
| AMGN | 35692 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AMH | 23878 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 85 | 8.56 | 1.76 | 5.46 | 0 | – | – | – | – | – | – | abgelehnt |
| AMID | 13770 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 58 | -8.67 | 0.50 | 10.91 | 0 | – | – | – | – | – | – | abgelehnt |
| AMKR | 35650 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 138 | -5.81 | 0.84 | 10.22 | 0 | – | – | – | – | – | – | abgelehnt |
| AMP | 32031 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 163 | 7.00 | 1.28 | 6.16 | 0 | – | – | – | – | – | – | bestanden |
| AMRC | 23489 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 107 | 18.54 | 1.71 | 6.58 | 0 | – | – | – | – | – | – | abgelehnt |
| AOA | 24875 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 47 | -1.51 | 0.64 | 3.09 | 0 | – | – | – | – | – | – | abgelehnt |
| AOD | 29538 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AON | 24735 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 117 | -2.34 | 0.87 | 6.23 | 0 | – | – | – | – | – | – | abgelehnt |
| AOR | 24974 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AOS | 35619 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 94 | -2.90 | 0.79 | 9.70 | 0 | – | – | – | – | – | – | abgelehnt |
| AOSL | 23821 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| APD | 35657 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 137 | 11.86 | 1.67 | 3.53 | 0 | – | – | – | – | – | – | bestanden |
| APH | 35643 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 176 | 12.47 | 1.51 | 8.09 | 0 | – | – | – | – | – | – | bestanden |
| APLE | 15160 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 67 | 3.91 | 1.33 | 5.75 | 0 | – | – | – | – | – | – | bestanden |
| APPF | 14716 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 76 | 6.79 | 1.43 | 7.60 | 0 | – | – | – | – | – | – | bestanden |
| ARB | 20297 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ARCB | 16964 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ARCC | 33739 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 78 | -1.33 | 0.91 | 9.12 | 0 | – | – | – | – | – | – | abgelehnt |
| ARCT | 11921 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 73 | -13.20 | 0.58 | 17.32 | 0 | – | – | – | – | – | – | abgelehnt |
| ARE | 35643 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 141 | 4.41 | 1.22 | 7.04 | 0 | – | – | – | – | – | – | bestanden |
| ARKK | 13199 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ARKQ | 13209 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ARLO | 9503 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 47 | -0.69 | 0.95 | 6.64 | 0 | – | – | – | – | – | – | abgelehnt |
| ARRY | 33472 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 124 | -9.08 | 0.79 | 11.51 | 0 | – | – | – | – | – | – | abgelehnt |
| ASC | 18183 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ASPN | 15885 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 77 | -4.75 | 0.81 | 13.05 | 0 | – | – | – | – | – | – | abgelehnt |
| ASTE | 35524 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 153 | 5.09 | 1.14 | 11.13 | 0 | – | – | – | – | – | – | abgelehnt |
| ASUR | 22236 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ATEC | 30132 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ATEN | 17163 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ATO | 35615 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 152 | 6.50 | 1.37 | 4.23 | 0 | – | – | – | – | – | – | bestanden |
| AVA | 35603 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 90 | -1.19 | 0.90 | 4.17 | 0 | – | – | – | – | – | – | abgelehnt |
| AVD | 35377 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 108 | -10.02 | 0.54 | 11.33 | 0 | – | – | – | – | – | – | abgelehnt |
| AVGO | 25305 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 93 | -2.59 | 0.83 | 6.40 | 0 | – | – | – | – | – | – | abgelehnt |
| AVT | 35644 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 171 | 2.27 | 1.08 | 8.03 | 0 | – | – | – | – | – | – | abgelehnt |
| AVTR | 22349 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 84 | 17.72 | 2.14 | 3.45 | 0 | – | – | – | – | – | – | bestanden |
| AVXL | 14332 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 95 | -6.29 | 0.77 | 8.91 | 0 | – | – | – | – | – | – | abgelehnt |
| AVY | 35642 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| AWI | 30086 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 129 | 11.15 | 1.58 | 4.03 | 0 | – | – | – | – | – | – | bestanden |
| AWR | 35591 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 152 | -3.02 | 0.84 | 6.79 | 0 | – | – | – | – | – | – | abgelehnt |
| AXON | 11607 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 42 | 3.69 | 1.45 | 5.33 | 0 | – | – | – | – | – | – | abgelehnt |
| AXS | 35619 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 79 | 5.09 | 1.49 | 3.56 | 0 | – | – | – | – | – | – | bestanden |
| AXTA | 16028 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | 6.09 | 1.55 | 2.72 | 0 | – | – | – | – | – | – | bestanden |
| AZN | 35613 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 21 | 1.69 | 1.86 | 1.90 | 0 | – | – | – | – | – | – | abgelehnt |
| AZZ | 33550 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 179 | 9.18 | 1.35 | 5.59 | 0 | – | – | – | – | – | – | bestanden |
| BABA | 16346 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 89 | -0.03 | 1.00 | 6.04 | 0 | – | – | – | – | – | – | abgelehnt |
| BAC | 35752 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BAK | 34491 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 83 | 2.07 | 1.11 | 11.50 | 0 | – | – | – | – | – | – | abgelehnt |
| BAP | 34718 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 158 | 7.29 | 1.30 | 3.99 | 0 | – | – | – | – | – | – | bestanden |
| BATRK | 13464 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BAX | 35677 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BBCA | 9459 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 42 | -1.50 | 0.61 | 3.47 | 0 | – | – | – | – | – | – | abgelehnt |
| BBD | 35642 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BBH | 34097 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 127 | -4.59 | 0.74 | 6.76 | 0 | – | – | – | – | – | – | abgelehnt |
| BBJP | 9631 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 41 | 0.62 | 1.19 | 2.53 | 0 | – | – | – | – | – | – | abgelehnt |
| BBSI | 33489 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 135 | 7.80 | 1.30 | 12.73 | 0 | – | – | – | – | – | – | abgelehnt |
| BBVA | 24575 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BBY | 35708 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BC | 35622 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 181 | 10.99 | 1.36 | 5.40 | 0 | – | – | – | – | – | – | bestanden |
| BCE | 35565 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BCH | 32246 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 52 | -1.60 | 0.77 | 5.08 | 0 | – | – | – | – | – | – | abgelehnt |
| BCRX | 35580 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | -0.76 | 0.99 | 18.20 | 0 | – | – | – | – | – | – | abgelehnt |
| BCX | 22232 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BDJ | 32215 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BDX | 35662 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 144 | -3.90 | 0.80 | 4.10 | 0 | – | – | – | – | – | – | abgelehnt |
| BEN | 35663 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BFLY | 16738 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BG | 35635 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 128 | -3.93 | 0.83 | 10.91 | 0 | – | – | – | – | – | – | abgelehnt |
| BGB | 19588 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BGS | 29215 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| BHC | 9603 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 48 | 2.02 | 1.18 | 5.04 | 0 | – | – | – | – | – | – | bestanden |
| BHK | 35364 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BIIB | 35347 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 74 | -1.95 | 0.79 | 3.58 | 0 | – | – | – | – | – | – | abgelehnt |
| BIL | 28887 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 31 | 0.08 | 1.30 | 0.20 | 0 | – | – | – | – | – | – | bestanden |
| BIS | 19237 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 27 | 5.75 | 1.98 | 4.95 | 0 | – | – | – | – | – | – | abgelehnt |
| BITI | 12796 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BIZD | 18173 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BKLN | 22400 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BKR | 24112 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 169 | -12.12 | 0.66 | 15.07 | 0 | – | – | – | – | – | – | abgelehnt |
| BLDP | 35402 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BLES | 8388 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 22 | -0.35 | 0.85 | 1.81 | 0 | – | – | – | – | – | – | abgelehnt |
| BLK | 35639 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BLMN | 19978 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BLNK | 10287 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 70 | 4.47 | 1.20 | 9.56 | 0 | – | – | – | – | – | – | abgelehnt |
| BMRN | 35630 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 269 | -0.63 | 0.98 | 6.10 | 0 | – | – | – | – | – | – | abgelehnt |
| BMY | 35704 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 198 | 0.57 | 1.02 | 5.47 | 0 | – | – | – | – | – | – | abgelehnt |
| BND | 29243 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BNDW | 8860 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BNDX | 18441 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BNL | 9177 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BNO | 22616 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 27 | -10.53 | 0.12 | 10.68 | 0 | – | – | – | – | – | – | abgelehnt |
| BOX | 25011 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | -2.20 | 0.81 | 7.53 | 0 | – | – | – | – | – | – | abgelehnt |
| BR | 33882 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BRX | 17926 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 66 | 9.47 | 2.08 | 3.68 | 0 | – | – | – | – | – | – | bestanden |
| BSCR | 9528 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BTI | 35520 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 198 | -8.43 | 0.74 | 10.22 | 0 | – | – | – | – | – | – | abgelehnt |
| BTM | 15308 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 78 | -5.03 | 0.76 | 12.71 | 0 | – | – | – | – | – | – | abgelehnt |
| BTO | 35358 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 161 | -4.16 | 0.86 | 10.20 | 0 | – | – | – | – | – | – | abgelehnt |
| BTT | 19677 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BTU | 33959 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 144 | 34.15 | 1.65 | 19.78 | 0 | – | – | – | – | – | – | abgelehnt |
| BUFF | 9792 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 13 | 0.10 | 1.19 | 0.61 | 0 | – | – | – | – | – | – | abgelehnt |
| BUR | 9995 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BVN | 35584 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 149 | -3.96 | 0.89 | 11.26 | 0 | – | – | – | – | – | – | abgelehnt |
| BW | 28014 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 86 | -10.00 | 0.66 | 14.62 | 0 | – | – | – | – | – | – | abgelehnt |
| BWX | 28258 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BWZ | 22239 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BX | 29009 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 89 | 5.20 | 1.23 | 6.08 | 0 | – | – | – | – | – | – | abgelehnt |
| BYND | 8219 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| BZ | 18081 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 87 | 43.84 | 2.50 | 7.47 | 0 | – | – | – | – | – | – | abgelehnt |
| BZH | 35587 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CACC | 33291 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 122 | -7.34 | 0.78 | 13.66 | 0 | – | – | – | – | – | – | abgelehnt |
| CACI | 25658 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 102 | -1.35 | 0.92 | 6.93 | 0 | – | – | – | – | – | – | abgelehnt |
| CAG | 35680 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 32 | -0.97 | 0.74 | 2.76 | 0 | – | – | – | – | – | – | abgelehnt |
| CAKE | 35656 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 119 | 0.76 | 1.04 | 6.41 | 0 | – | – | – | – | – | – | abgelehnt |
| CAL | 27482 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 114 | 24.89 | 1.80 | 9.47 | 0 | – | – | – | – | – | – | abgelehnt |
| CALM | 35515 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 116 | 5.35 | 1.32 | 4.97 | 0 | – | – | – | – | – | – | abgelehnt |
| CAR | 30423 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 140 | 24.89 | 1.58 | 10.72 | 0 | – | – | – | – | – | – | abgelehnt |
| CASH | 24366 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 95 | 8.51 | 1.37 | 6.61 | 0 | – | – | – | – | – | – | bestanden |
| CAT | 35719 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 139 | 8.58 | 1.41 | 5.75 | 0 | – | – | – | – | – | – | bestanden |
| CATH | 9590 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 30 | -1.84 | 0.58 | 1.89 | 0 | – | – | – | – | – | – | abgelehnt |
| CBON | 15971 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CBSH | 35625 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CCI | 35643 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 63 | -7.43 | 0.32 | 7.48 | 0 | – | – | – | – | – | – | abgelehnt |
| CCS | 27037 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 61 | 3.10 | 1.22 | 8.41 | 0 | – | – | – | – | – | – | abgelehnt |
| CDE | 35695 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CDLX | 10321 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 15 | -6.69 | 0.00 | 7.50 | 0 | – | – | – | – | – | – | abgelehnt |
| CEF | 35453 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CELH | 12806 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CENTA | 29624 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 67 | 2.23 | 1.18 | 6.46 | 0 | – | – | – | – | – | – | abgelehnt |
| CENX | 35661 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 243 | 10.86 | 1.15 | 11.37 | 0 | – | – | – | – | – | – | abgelehnt |
| CEW | 18070 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CF | 34003 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 143 | -8.01 | 0.73 | 12.87 | 0 | – | – | – | – | – | – | abgelehnt |
| CFA | 13355 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CFO | 16198 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CGBD | 11450 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 42 | -0.75 | 0.89 | 2.73 | 0 | – | – | – | – | – | – | abgelehnt |
| CHAU | 15000 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 54 | -7.85 | 0.41 | 9.69 | 0 | – | – | – | – | – | – | abgelehnt |
| CHDN | 35232 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 154 | 3.56 | 1.13 | 9.05 | 0 | – | – | – | – | – | – | abgelehnt |
| CHE | 34272 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 114 | -0.90 | 0.95 | 6.02 | 0 | – | – | – | – | – | – | abgelehnt |
| CHGG | 17761 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 106 | -9.49 | 0.62 | 12.90 | 0 | – | – | – | – | – | – | abgelehnt |
| CHI | 35390 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CHKP | 35671 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 143 | 1.91 | 1.10 | 3.99 | 0 | – | – | – | – | – | – | abgelehnt |
| CHRD | 13666 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 26 | 3.01 | 1.59 | 3.37 | 0 | – | – | – | – | – | – | abgelehnt |
| CHRW | 35535 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 65 | 6.48 | 1.76 | 5.14 | 0 | – | – | – | – | – | – | abgelehnt |
| CHT | 35048 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CHTR | 33084 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 190 | 13.26 | 1.50 | 6.70 | 0 | – | – | – | – | – | – | bestanden |
| CHY | 35408 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| CIB | 35364 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CIBR | 14770 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 78 | 5.23 | 1.58 | 2.37 | 0 | – | – | – | – | – | – | bestanden |
| CIGI | 14808 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 70 | 3.28 | 1.31 | 6.19 | 0 | – | – | – | – | – | – | bestanden |
| CLB | 35573 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 251 | -4.64 | 0.92 | 13.62 | 0 | – | – | – | – | – | – | abgelehnt |
| CLOU | 8232 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 39 | -2.93 | 0.48 | 4.53 | 0 | – | – | – | – | – | – | abgelehnt |
| CLX | 35641 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 107 | -1.35 | 0.92 | 6.91 | 0 | – | – | – | – | – | – | abgelehnt |
| CM | 32483 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CMC | 35622 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CMCSA | 35705 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 150 | -5.17 | 0.78 | 7.92 | 0 | – | – | – | – | – | – | abgelehnt |
| CMI | 35216 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 160 | 0.30 | 1.01 | 6.48 | 0 | – | – | – | – | – | – | abgelehnt |
| CMS | 35661 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 153 | 6.31 | 1.41 | 5.07 | 0 | – | – | – | – | – | – | bestanden |
| CNA | 35551 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 96 | -1.69 | 0.90 | 6.70 | 0 | – | – | – | – | – | – | abgelehnt |
| CNDT | 12286 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 62 | 3.46 | 1.22 | 6.45 | 0 | – | – | – | – | – | – | bestanden |
| CNNE | 10719 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CNS | 33897 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 127 | -3.10 | 0.88 | 8.65 | 0 | – | – | – | – | – | – | abgelehnt |
| CNX | 35651 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CNXC | 9564 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| COIN | 11623 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| COKE | 34426 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 55 | -0.58 | 0.94 | 4.07 | 0 | – | – | – | – | – | – | abgelehnt |
| COLB | 35593 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 204 | 7.28 | 1.22 | 6.44 | 0 | – | – | – | – | – | – | bestanden |
| COMB | 9889 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 50 | -6.77 | 0.37 | 8.62 | 0 | – | – | – | – | – | – | abgelehnt |
| COO | 35606 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 146 | 9.46 | 1.45 | 5.65 | 0 | – | – | – | – | – | – | bestanden |
| COP | 35715 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 173 | 9.39 | 1.29 | 7.20 | 0 | – | – | – | – | – | – | bestanden |
| COPX | 22855 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 88 | 9.91 | 1.66 | 3.99 | 0 | – | – | – | – | – | – | bestanden |
| COST | 35708 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 113 | 9.77 | 1.77 | 4.70 | 0 | – | – | – | – | – | – | bestanden |
| COTY | 18513 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CP | 35580 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 152 | 5.29 | 1.25 | 5.56 | 0 | – | – | – | – | – | – | bestanden |
| CPER | 11931 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 50 | 2.03 | 1.31 | 2.27 | 0 | – | – | – | – | – | – | abgelehnt |
| CPK | 34610 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 114 | 7.37 | 1.50 | 4.06 | 0 | – | – | – | – | – | – | bestanden |
| CPT | 35638 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 170 | 7.17 | 1.33 | 6.36 | 0 | – | – | – | – | – | – | bestanden |
| CRF | 34545 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 214 | -10.97 | 0.68 | 10.97 | 0 | – | – | – | – | – | – | abgelehnt |
| CRI | 35359 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 156 | -4.19 | 0.87 | 12.03 | 0 | – | – | – | – | – | – | abgelehnt |
| CRM | 34334 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 209 | 5.37 | 1.14 | 9.77 | 0 | – | – | – | – | – | – | abgelehnt |
| CROX | 31424 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CRSP | 12614 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 72 | -7.80 | 0.57 | 8.57 | 0 | – | – | – | – | – | – | abgelehnt |
| CRWD | 8020 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 38 | 4.18 | 1.45 | 4.20 | 0 | – | – | – | – | – | – | abgelehnt |
| CSB | 18137 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 65 | -1.57 | 0.81 | 4.30 | 0 | – | – | – | – | – | – | abgelehnt |
| CSD | 19937 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 53 | 9.05 | 2.44 | 4.64 | 0 | – | – | – | – | – | – | abgelehnt |
| CSM | 23632 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CSQ | 34454 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CSR | 17372 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 86 | -0.49 | 0.97 | 6.68 | 0 | – | – | – | – | – | – | abgelehnt |
| CSTM | 18574 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 81 | 7.41 | 1.31 | 12.35 | 0 | – | – | – | – | – | – | abgelehnt |
| CSWC | 29581 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 104 | 4.43 | 1.23 | 7.19 | 0 | – | – | – | – | – | – | abgelehnt |
| CTVA | 8063 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 38 | -0.48 | 0.91 | 3.66 | 0 | – | – | – | – | – | – | abgelehnt |
| CUT | 25558 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 75 | 0.21 | 1.02 | 7.15 | 0 | – | – | – | – | – | – | abgelehnt |
| CVE | 24609 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 85 | 11.44 | 1.52 | 6.27 | 0 | – | – | – | – | – | – | abgelehnt |
| CVNA | 11733 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 46 | -4.35 | 0.77 | 14.17 | 0 | – | – | – | – | – | – | abgelehnt |
| CVX | 35727 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 139 | -1.37 | 0.94 | 7.31 | 0 | – | – | – | – | – | – | abgelehnt |
| CVY | 27733 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CWEN | 9290 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CXSE | 11420 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CXW | 35620 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| CYRX | 14010 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 98 | -3.71 | 0.87 | 13.12 | 0 | – | – | – | – | – | – | abgelehnt |
| CZA | 19770 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 33 | -4.30 | 0.42 | 4.90 | 0 | – | – | – | – | – | – | abgelehnt |
| DAC | 28577 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 108 | 1.99 | 1.08 | 8.67 | 0 | – | – | – | – | – | – | abgelehnt |
| DAL | 32997 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | 14.81 | 1.55 | 5.12 | 0 | – | – | – | – | – | – | bestanden |
| DAVA | 9268 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 53 | 6.43 | 1.56 | 5.34 | 0 | – | – | – | – | – | – | bestanden |
| DAX | 10201 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 28 | -0.84 | 0.79 | 2.05 | 0 | – | – | – | – | – | – | abgelehnt |
| DBAW | 12111 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DBD | 35213 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 146 | 1615.68 | 21.13 | 29.31 | 0 | – | – | – | – | – | – | abgelehnt |
| DBE | 28566 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 88 | 9.69 | 1.67 | 5.17 | 0 | – | – | – | – | – | – | abgelehnt |
| DBP | 25302 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 44 | -1.24 | 0.66 | 2.85 | 0 | – | – | – | – | – | – | abgelehnt |
| DCI | 35609 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 133 | 3.70 | 1.21 | 5.07 | 0 | – | – | – | – | – | – | bestanden |
| DD | 32621 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| DDC | 8242 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 31 | 7.25 | 2.57 | 9.92 | 0 | – | – | – | – | – | – | bestanden |
| DDD | 33180 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 164 | -14.27 | 0.76 | 27.84 | 0 | – | – | – | – | – | – | abgelehnt |
| DE | 35687 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 167 | 14.26 | 1.54 | 4.70 | 0 | – | – | – | – | – | – | bestanden |
| DELL | 26644 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 111 | 6.82 | 1.29 | 7.03 | 0 | – | – | – | – | – | – | abgelehnt |
| DEO | 35534 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | -1.93 | 0.88 | 6.01 | 0 | – | – | – | – | – | – | abgelehnt |
| DFEN | 11571 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DFJ | 27685 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| DGII | 35472 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DGRO | 16569 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 104 | -1.12 | 0.87 | 3.54 | 0 | – | – | – | – | – | – | abgelehnt |
| DGRW | 18369 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 68 | 1.89 | 1.36 | 1.91 | 0 | – | – | – | – | – | – | bestanden |
| DGS | 27925 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 108 | -1.32 | 0.91 | 4.42 | 0 | – | – | – | – | – | – | abgelehnt |
| DGX | 35647 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 213 | -4.84 | 0.82 | 8.59 | 0 | – | – | – | – | – | – | abgelehnt |
| DHI | 35680 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 156 | 17.74 | 1.66 | 4.75 | 0 | – | – | – | – | – | – | bestanden |
| DHR | 35676 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 133 | -7.55 | 0.64 | 9.38 | 0 | – | – | – | – | – | – | abgelehnt |
| DHS | 30003 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 117 | 0.81 | 1.09 | 3.28 | 0 | – | – | – | – | – | – | abgelehnt |
| DHT | 31863 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DIAL | 10402 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DIN | 27286 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DIS | 35710 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 164 | -0.88 | 0.96 | 8.26 | 0 | – | – | – | – | – | – | abgelehnt |
| DIVO | 8711 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DK | 30957 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 168 | 12.38 | 1.25 | 13.96 | 0 | – | – | – | – | – | – | abgelehnt |
| DLB | 33049 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 124 | 10.51 | 1.65 | 5.04 | 0 | – | – | – | – | – | – | bestanden |
| DNN | 29155 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DOG | 30643 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DORM | 29115 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 112 | -2.83 | 0.89 | 5.63 | 0 | – | – | – | – | – | – | abgelehnt |
| DOV | 35643 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 153 | -3.71 | 0.85 | 11.60 | 0 | – | – | – | – | – | – | abgelehnt |
| DOW | 32924 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| DPZ | 34162 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 120 | 7.73 | 1.40 | 4.51 | 0 | – | – | – | – | – | – | bestanden |
| DRD | 22320 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 69 | -4.70 | 0.79 | 12.90 | 0 | – | – | – | – | – | – | abgelehnt |
| DRIV | 28965 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 91 | 9.44 | 1.54 | 6.18 | 0 | – | – | – | – | – | – | bestanden |
| DRN | 25120 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 97 | 9.28 | 1.32 | 13.95 | 0 | – | – | – | – | – | – | abgelehnt |
| DRV | 27141 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DTE | 35653 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 208 | 9.65 | 1.46 | 4.07 | 0 | – | – | – | – | – | – | bestanden |
| DTH | 29575 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DUK | 35688 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 178 | 2.02 | 1.10 | 7.41 | 0 | – | – | – | – | – | – | abgelehnt |
| DVA | 35641 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 218 | -0.38 | 0.99 | 8.98 | 0 | – | – | – | – | – | – | abgelehnt |
| DVYA | 11399 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DVYE | 20067 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DWX | 27147 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 130 | -3.55 | 0.73 | 5.44 | 0 | – | – | – | – | – | – | abgelehnt |
| DXC | 11860 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| DXJ | 27532 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| DXLG | 17638 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 57 | -7.70 | 0.54 | 11.47 | 0 | – | – | – | – | – | – | abgelehnt |
| E | 35454 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 135 | 16.36 | 1.81 | 5.72 | 0 | – | – | – | – | – | – | bestanden |
| EAGG | 8070 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EAT | 35620 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 120 | 1.01 | 1.03 | 12.02 | 0 | – | – | – | – | – | – | abgelehnt |
| EBAY | 35738 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 164 | -10.28 | 0.61 | 11.45 | 0 | – | – | – | – | – | – | abgelehnt |
| ECC | 16752 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 26 | -0.62 | 0.85 | 3.46 | 0 | – | – | – | – | – | – | abgelehnt |
| ECL | 35660 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | -5.07 | 0.73 | 10.84 | 0 | – | – | – | – | – | – | abgelehnt |
| ECNS | 13588 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ED | 35662 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EDC | 26260 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 108 | -7.99 | 0.79 | 15.79 | 0 | – | – | – | – | – | – | abgelehnt |
| EDIT | 13903 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EDOG | 8891 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 5 | 11.99 | 32.98 | 2.28 | 0 | – | – | – | – | – | – | abgelehnt |
| EELV | 19404 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EEMV | 21009 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EES | 26622 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EET | 19051 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 30 | 27.85 | 4.95 | 4.84 | 0 | – | – | – | – | – | – | bestanden |
| EFA | 35697 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| EFAV | 20743 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 110 | -0.29 | 0.97 | 3.79 | 0 | – | – | – | – | – | – | abgelehnt |
| EFV | 32115 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EFZ | 23318 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EGO | 35616 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 186 | -1.01 | 0.98 | 10.51 | 0 | – | – | – | – | – | – | abgelehnt |
| EGY | 34002 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 28 | -2.75 | 0.69 | 9.21 | 0 | – | – | – | – | – | – | abgelehnt |
| EHC | 12297 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | 2.44 | 1.28 | 4.32 | 0 | – | – | – | – | – | – | abgelehnt |
| EIDO | 23547 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EIX | 35664 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 243 | 0.28 | 1.01 | 9.64 | 0 | – | – | – | – | – | – | abgelehnt |
| ELD | 21503 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ELF | 12752 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 80 | 10.01 | 1.74 | 2.64 | 0 | – | – | – | – | – | – | bestanden |
| ELS | 33484 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 106 | 9.24 | 1.67 | 5.51 | 0 | – | – | – | – | – | – | bestanden |
| ELV | 12123 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 46 | 5.49 | 2.24 | 3.07 | 0 | – | – | – | – | – | – | bestanden |
| EMB | 27610 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EMCB | 10019 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EMD | 33547 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EMLP | 20013 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EMN | 35645 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 173 | 8.43 | 1.32 | 8.95 | 0 | – | – | – | – | – | – | bestanden |
| EMR | 35669 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| ENIC | 13439 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ENPH | 20583 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 86 | 6.30 | 1.24 | 7.54 | 0 | – | – | – | – | – | – | abgelehnt |
| ENR | 35619 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 182 | 10.53 | 1.31 | 10.66 | 0 | – | – | – | – | – | – | abgelehnt |
| ENS | 34017 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 134 | 1.96 | 1.08 | 8.04 | 0 | – | – | – | – | – | – | abgelehnt |
| EOLS | 10323 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EOS | 32978 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 74 | -5.47 | 0.41 | 7.72 | 0 | – | – | – | – | – | – | abgelehnt |
| EPAM | 20832 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 77 | 15.74 | 1.91 | 7.64 | 0 | – | – | – | – | – | – | bestanden |
| EPHE | 22875 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 78 | 4.48 | 1.60 | 1.95 | 0 | – | – | – | – | – | – | bestanden |
| EPM | 29555 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EPRT | 9704 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 44 | -0.89 | 0.84 | 2.31 | 0 | – | – | – | – | – | – | abgelehnt |
| EPU | 23704 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EQAL | 14114 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 100 | 4.59 | 1.59 | 1.57 | 0 | – | – | – | – | – | – | abgelehnt |
| EQH | 9904 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 29 | -1.36 | 0.79 | 4.07 | 0 | – | – | – | – | – | – | abgelehnt |
| EQIX | 35657 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 138 | -3.77 | 0.80 | 4.69 | 0 | – | – | – | – | – | – | abgelehnt |
| EQNR | 9866 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 31 | -1.82 | 0.73 | 4.90 | 0 | – | – | – | – | – | – | abgelehnt |
| EQT | 35641 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 189 | 0.82 | 1.02 | 13.18 | 0 | – | – | – | – | – | – | abgelehnt |
| ERII | 27123 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 170 | -7.92 | 0.78 | 11.72 | 0 | – | – | – | – | – | – | abgelehnt |
| ERY | 26472 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | 162.50 | 3.88 | 15.48 | 0 | – | – | – | – | – | – | abgelehnt |
| ESGD | 11492 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 76 | 2.58 | 1.37 | 2.38 | 0 | – | – | – | – | – | – | bestanden |
| ESGE | 11597 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 26 | -2.03 | 0.37 | 3.82 | 0 | – | – | – | – | – | – | abgelehnt |
| ESGU | 9778 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 16 | 0.51 | 1.53 | 0.75 | 0 | – | – | – | – | – | – | abgelehnt |
| ESLT | 32305 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 87 | 2.38 | 1.17 | 4.60 | 0 | – | – | – | – | – | – | abgelehnt |
| ESNT | 17797 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ESRT | 17971 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ETG | 34739 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ETH | 31407 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ETN | 35671 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 172 | 3.68 | 1.14 | 6.55 | 0 | – | – | – | – | – | – | abgelehnt |
| ETY | 29799 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 111 | 3.03 | 1.21 | 6.46 | 0 | – | – | – | – | – | – | abgelehnt |
| EUDG | 9372 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 35 | 1.47 | 1.35 | 2.08 | 0 | – | – | – | – | – | – | abgelehnt |
| EUFN | 22568 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 81 | 2.33 | 1.15 | 9.03 | 0 | – | – | – | – | – | – | abgelehnt |
| EVR | 30430 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 124 | 17.49 | 1.75 | 5.83 | 0 | – | – | – | – | – | – | bestanden |
| EWA | 35528 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 165 | -0.39 | 0.98 | 4.87 | 0 | – | – | – | – | – | – | abgelehnt |
| EWC | 35505 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 179 | 0.79 | 1.04 | 4.79 | 0 | – | – | – | – | – | – | abgelehnt |
| EWH | 35571 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EWJ | 35676 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EWN | 34205 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 76 | -4.23 | 0.59 | 7.07 | 0 | – | – | – | – | – | – | abgelehnt |
| EWU | 35472 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 146 | -0.95 | 0.96 | 8.77 | 0 | – | – | – | – | – | – | abgelehnt |
| EWZS | 20692 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 59 | -4.02 | 0.71 | 9.06 | 0 | – | – | – | – | – | – | abgelehnt |
| EXG | 29400 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EXI | 25462 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 58 | -2.65 | 0.62 | 3.37 | 0 | – | – | – | – | – | – | abgelehnt |
| EXPE | 32325 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 141 | -8.55 | 0.73 | 11.21 | 0 | – | – | – | – | – | – | abgelehnt |
| EXTR | 35630 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EZJ | 10282 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 15 | -2.28 | 0.59 | 4.06 | 0 | – | – | – | – | – | – | abgelehnt |
| EZM | 29922 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| EZPW | 35576 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| F | 35748 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FAAR | 9206 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FAB | 20639 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 28 | 2.66 | 1.81 | 3.06 | 0 | – | – | – | – | – | – | bestanden |
| FAD | 17459 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 34 | 1.81 | 1.28 | 3.82 | 0 | – | – | – | – | – | – | abgelehnt |
| FANG | 19664 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 77 | 18.85 | 1.99 | 7.38 | 0 | – | – | – | – | – | – | abgelehnt |
| FAST | 35685 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FAX | 35408 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FBK | 12981 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FBNC | 34630 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FBND | 15674 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FBP | 35603 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| FCAL | 12930 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 69 | -2.24 | 0.20 | 2.24 | 0 | – | – | – | – | – | – | abgelehnt |
| FCF | 35603 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FCOR | 13242 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FDIS | 17665 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FDM | 24596 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 84 | -1.31 | 0.89 | 4.98 | 0 | – | – | – | – | – | – | abgelehnt |
| FDMO | 11341 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 49 | 0.28 | 1.06 | 3.24 | 0 | – | – | – | – | – | – | abgelehnt |
| FDRR | 12565 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 71 | -1.13 | 0.84 | 3.39 | 0 | – | – | – | – | – | – | abgelehnt |
| FDS | 35604 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 143 | 0.55 | 1.03 | 4.10 | 0 | – | – | – | – | – | – | abgelehnt |
| FDUS | 21655 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FDX | 35678 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 171 | 7.56 | 1.26 | 9.37 | 0 | – | – | – | – | – | – | abgelehnt |
| FEMB | 11425 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FENY | 17708 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 85 | 2.52 | 1.20 | 4.99 | 0 | – | – | – | – | – | – | abgelehnt |
| FFC | 35412 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FGD | 25924 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 104 | 6.43 | 1.52 | 3.19 | 0 | – | – | – | – | – | – | bestanden |
| FGM | 10822 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 29 | 2.88 | 1.40 | 2.65 | 0 | – | – | – | – | – | – | bestanden |
| FICO | 25164 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 105 | 11.44 | 1.73 | 4.22 | 0 | – | – | – | – | – | – | bestanden |
| FIDU | 17631 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 81 | 4.17 | 1.54 | 1.76 | 0 | – | – | – | – | – | – | bestanden |
| FINX | 11753 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 56 | -4.90 | 0.55 | 6.67 | 0 | – | – | – | – | – | – | abgelehnt |
| FJP | 13635 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FLJP | 9054 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 46 | 0.76 | 1.17 | 2.15 | 0 | – | – | – | – | – | – | abgelehnt |
| FLN | 9069 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FLOT | 21642 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FLQL | 8982 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 23 | -0.96 | 0.44 | 1.11 | 0 | – | – | – | – | – | – | abgelehnt |
| FLS | 35629 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FLTB | 14010 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FLWS | 35558 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 206 | -6.73 | 0.89 | 18.72 | 0 | – | – | – | – | – | – | abgelehnt |
| FMAR | 12726 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 46 | 733.60 | 77.09 | 4.85 | 0 | – | – | – | – | – | – | bestanden |
| FMAT | 17410 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 62 | -0.81 | 0.89 | 3.94 | 0 | – | – | – | – | – | – | abgelehnt |
| FMB | 14176 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FMC | 35630 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 175 | 12.51 | 1.42 | 5.44 | 0 | – | – | – | – | – | – | bestanden |
| FMX | 35564 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 168 | 4.66 | 1.22 | 6.93 | 0 | – | – | – | – | – | – | bestanden |
| FNCL | 17703 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 97 | -0.51 | 0.95 | 4.94 | 0 | – | – | – | – | – | – | abgelehnt |
| FNK | 15275 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 31 | 2.77 | 1.74 | 2.89 | 0 | – | – | – | – | – | – | bestanden |
| FNX | 30127 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 105 | -3.55 | 0.75 | 6.28 | 0 | – | – | – | – | – | – | abgelehnt |
| FNY | 18624 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 48 | -3.42 | 0.60 | 5.29 | 0 | – | – | – | – | – | – | abgelehnt |
| FOR | 27817 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 20 | -1.78 | 0.79 | 6.01 | 0 | – | – | – | – | – | – | abgelehnt |
| FPA | 8780 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 3 | -0.12 | 0.37 | 0.24 | 0 | – | – | – | – | – | – | abgelehnt |
| FPEI | 10405 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FPX | 26290 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FPXI | 10924 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 78 | -5.71 | 0.37 | 7.13 | 0 | – | – | – | – | – | – | abgelehnt |
| FQAL | 11598 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 43 | 3.30 | 1.80 | 1.67 | 0 | – | – | – | – | – | – | bestanden |
| FR | 35623 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 171 | 12.27 | 1.62 | 4.22 | 0 | – | – | – | – | – | – | bestanden |
| FRA | 35059 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 74 | 1.35 | 1.26 | 3.37 | 0 | – | – | – | – | – | – | abgelehnt |
| FRI | 26021 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 79 | 3.92 | 1.39 | 4.02 | 0 | – | – | – | – | – | – | bestanden |
| FSLY | 8127 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FTA | 26193 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FTAI | 15071 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FTGC | 16972 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FTI | 35654 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 149 | 14.92 | 1.40 | 11.53 | 0 | – | – | – | – | – | – | abgelehnt |
| FTS | 13148 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FTSD | 10125 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FTSM | 15806 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 16 | -0.26 | 0.05 | 0.33 | 0 | – | – | – | – | – | – | abgelehnt |
| FTXL | 10016 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 40 | -4.01 | 0.53 | 5.34 | 0 | – | – | – | – | – | – | abgelehnt |
| FUTY | 17658 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 73 | 3.15 | 1.48 | 2.24 | 0 | – | – | – | – | – | – | bestanden |
| FVAL | 12048 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FVC | 12532 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 31 | -0.59 | 0.83 | 2.81 | 0 | – | – | – | – | – | – | abgelehnt |
| FVD | 35182 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 171 | -0.26 | 0.98 | 4.93 | 0 | – | – | – | – | – | – | abgelehnt |
| FWONK | 12180 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FXB | 26682 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FXD | 26461 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 100 | 6.02 | 1.45 | 5.07 | 0 | – | – | – | – | – | – | abgelehnt |
| FXE | 31449 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FXN | 27172 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 121 | 5.65 | 1.24 | 7.43 | 0 | – | – | – | – | – | – | abgelehnt |
| FXO | 26613 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 105 | -5.23 | 0.72 | 6.71 | 0 | – | – | – | – | – | – | abgelehnt |
| FXR | 25614 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 110 | 2.65 | 1.18 | 5.06 | 0 | – | – | – | – | – | – | abgelehnt |
| FXU | 26773 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 102 | -1.97 | 0.82 | 4.44 | 0 | – | – | – | – | – | – | abgelehnt |
| FXY | 29147 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| FYT | 16936 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 47 | -2.13 | 0.68 | 3.33 | 0 | – | – | – | – | – | – | abgelehnt |
| FYX | 26085 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 105 | 7.50 | 1.53 | 4.49 | 0 | – | – | – | – | – | – | bestanden |
| G | 32392 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 129 | 5.98 | 1.31 | 5.46 | 0 | – | – | – | – | – | – | abgelehnt |
| GAA | 9384 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GAB | 35451 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 122 | -0.63 | 0.97 | 10.45 | 0 | – | – | – | – | – | – | abgelehnt |
| GATX | 13145 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 54 | -3.85 | 0.55 | 6.43 | 0 | – | – | – | – | – | – | abgelehnt |
| GBCI | 35636 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GCC | 26798 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GCO | 35565 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 175 | 29.70 | 1.69 | 7.84 | 0 | – | – | – | – | – | – | bestanden |
| GDOT | 23558 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GDV | 35050 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 176 | -2.78 | 0.87 | 7.70 | 0 | – | – | – | – | – | – | abgelehnt |
| GDXJ | 24845 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 193 | 7.15 | 1.22 | 8.75 | 0 | – | – | – | – | – | – | bestanden |
| GE | 35758 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 113 | 0.78 | 1.05 | 5.26 | 0 | – | – | – | – | – | – | abgelehnt |
| GGAL | 35324 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GGG | 35596 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 165 | -2.40 | 0.90 | 6.39 | 0 | – | – | – | – | – | – | abgelehnt |
| GGN | 32711 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GHC | 16343 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 39 | 4.21 | 1.88 | 2.42 | 0 | – | – | – | – | – | – | bestanden |
| GHY | 19163 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GIGB | 9750 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GILD | 35709 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GKOS | 14944 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 96 | -2.20 | 0.89 | 7.70 | 0 | – | – | – | – | – | – | abgelehnt |
| GLD | 33641 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 124 | 0.73 | 1.07 | 3.21 | 0 | – | – | – | – | – | – | abgelehnt |
| GLL | 25853 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 120 | -1.75 | 0.91 | 5.60 | 0 | – | – | – | – | – | – | abgelehnt |
| GLNG | 35542 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 69 | 3.22 | 1.20 | 5.21 | 0 | – | – | – | – | – | – | abgelehnt |
| GLTR | 22440 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GM | 33147 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GMOM | 11321 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 20 | -1.63 | 0.47 | 2.20 | 0 | – | – | – | – | – | – | abgelehnt |
| GNRC | 24338 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 125 | 1.19 | 1.04 | 10.40 | 0 | – | – | – | – | – | – | abgelehnt |
| GNTX | 35654 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 68 | -3.19 | 0.64 | 4.49 | 0 | – | – | – | – | – | – | abgelehnt |
| GOAU | 10122 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 41 | -4.49 | 0.32 | 5.10 | 0 | – | – | – | – | – | – | abgelehnt |
| GOGL | 15320 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 56 | -6.59 | 0.63 | 15.70 | 0 | – | – | – | – | – | – | abgelehnt |
| GOLD | 35718 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 248 | 1.58 | 1.04 | 6.67 | 0 | – | – | – | – | – | – | abgelehnt |
| GOOG | 34088 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 201 | 17.15 | 1.63 | 4.33 | 0 | – | – | – | – | – | – | bestanden |
| GOVT | 20267 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GPRE | 30055 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | 10.12 | 1.45 | 6.31 | 0 | – | – | – | – | – | – | abgelehnt |
| GPRK | 16017 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GPRO | 32368 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 181 | 2.83 | 1.06 | 14.33 | 0 | – | – | – | – | – | – | abgelehnt |
| GQRE | 12355 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GRFS | 22004 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GRID | 13834 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 89 | 1.78 | 1.22 | 3.05 | 0 | – | – | – | – | – | – | bestanden |
| GRNB | 15758 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 97 | -2.20 | 0.53 | 2.73 | 0 | – | – | – | – | – | – | abgelehnt |
| GS | 35706 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GSAT | 27738 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 110 | 475.10 | 6.71 | 19.21 | 0 | – | – | – | – | – | – | abgelehnt |
| GSBD | 15349 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GSEW | 9542 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 36 | 2.04 | 1.63 | 1.47 | 0 | – | – | – | – | – | – | abgelehnt |
| GSY | 20662 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GT | 35674 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 187 | 4.92 | 1.12 | 12.02 | 0 | – | – | – | – | – | – | abgelehnt |
| GTES | 10403 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 69 | -0.10 | 0.99 | 3.22 | 0 | – | – | – | – | – | – | abgelehnt |
| GUNR | 20728 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 41 | 4.39 | 2.10 | 1.38 | 0 | – | – | – | – | – | – | abgelehnt |
| GURU | 13864 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 20 | 1.41 | 1.28 | 4.03 | 0 | – | – | – | – | – | – | abgelehnt |
| GVA | 35592 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 169 | -8.58 | 0.74 | 17.61 | 0 | – | – | – | – | – | – | abgelehnt |
| GVIP | 9041 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| GYLD | 15667 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| H | 25949 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 88 | 11.86 | 1.67 | 5.06 | 0 | – | – | – | – | – | – | bestanden |
| HAIN | 35642 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HAL | 35704 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HAP | 21381 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 47 | -1.00 | 0.86 | 4.42 | 0 | – | – | – | – | – | – | abgelehnt |
| HAWX | 8388 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HBAN | 35687 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HCM | 22081 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 104 | 0.05 | 1.00 | 13.00 | 0 | – | – | – | – | – | – | abgelehnt |
| HDB | 35533 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 192 | -1.21 | 0.95 | 6.03 | 0 | – | – | – | – | – | – | abgelehnt |
| HDEF | 9198 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 21 | -1.66 | 0.37 | 1.92 | 0 | – | – | – | – | – | – | abgelehnt |
| HDV | 22206 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 134 | -3.96 | 0.69 | 4.54 | 0 | – | – | – | – | – | – | abgelehnt |
| HE | 35610 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 80 | 0.01 | 1.00 | 6.40 | 0 | – | – | – | – | – | – | abgelehnt |
| HEI | 35554 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 126 | 5.45 | 1.26 | 6.77 | 0 | – | – | – | – | – | – | abgelehnt |
| HEWJ | 16093 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HFRO | 10730 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HGV | 12265 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 70 | -5.22 | 0.56 | 5.93 | 0 | – | – | – | – | – | – | abgelehnt |
| HIPS | 8687 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HLF | 33380 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 211 | -9.33 | 0.78 | 21.84 | 0 | – | – | – | – | – | – | abgelehnt |
| HLI | 14702 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 63 | 4.70 | 1.55 | 4.74 | 0 | – | – | – | – | – | – | abgelehnt |
| HMC | 35567 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HMN | 35575 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 204 | 0.67 | 1.03 | 5.62 | 0 | – | – | – | – | – | – | abgelehnt |
| HMY | 35614 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HNDL | 8359 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HOG | 30518 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 60 | 3.28 | 1.33 | 6.10 | 0 | – | – | – | – | – | – | abgelehnt |
| HON | 35685 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | -2.18 | 0.87 | 5.88 | 0 | – | – | – | – | – | – | abgelehnt |
| HP | 35651 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 170 | 17.56 | 1.41 | 7.13 | 0 | – | – | – | – | – | – | abgelehnt |
| HPQ | 35723 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HQH | 35364 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 152 | -0.64 | 0.96 | 6.70 | 0 | – | – | – | – | – | – | abgelehnt |
| HRI | 13145 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HRTX | 17435 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 118 | -14.71 | 0.63 | 19.39 | 0 | – | – | – | – | – | – | abgelehnt |
| HRZN | 22785 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 61 | -4.28 | 0.56 | 7.22 | 0 | – | – | – | – | – | – | abgelehnt |
| HSIC | 35671 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 163 | 6.24 | 1.26 | 5.08 | 0 | – | – | – | – | – | – | bestanden |
| HTGC | 32051 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HTH | 28776 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | -0.36 | 0.97 | 4.02 | 0 | – | – | – | – | – | – | abgelehnt |
| HTHT | 24019 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 103 | 15.75 | 1.64 | 6.59 | 0 | – | – | – | – | – | – | bestanden |
| HUBB | 14062 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HUBG | 35483 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | -10.94 | 0.37 | 11.96 | 0 | – | – | – | – | – | – | abgelehnt |
| HUBS | 16185 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 70 | 5.19 | 1.28 | 6.35 | 0 | – | – | – | – | – | – | abgelehnt |
| HUN | 33143 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 179 | 1.73 | 1.05 | 13.29 | 0 | – | – | – | – | – | – | abgelehnt |
| HYGH | 10924 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HYLB | 11501 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| HYLS | 18458 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IAI | 29790 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 102 | 2.61 | 1.20 | 4.77 | 0 | – | – | – | – | – | – | abgelehnt |
| IAT | 29837 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 146 | -7.70 | 0.66 | 8.20 | 0 | – | – | – | – | – | – | abgelehnt |
| IAU | 33189 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IBB | 35584 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 241 | -2.53 | 0.92 | 8.07 | 0 | – | – | – | – | – | – | abgelehnt |
| IBD | 9417 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 14 | 0.76 | 2.75 | 0.55 | 0 | – | – | – | – | – | – | abgelehnt |
| IBDR | 11758 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IBKR | 29229 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| IBND | 21589 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ICE | 31795 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 60 | -3.78 | 0.54 | 4.84 | 0 | – | – | – | – | – | – | abgelehnt |
| ICLN | 25721 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ICLR | 35302 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 109 | 0.71 | 1.03 | 7.27 | 0 | – | – | – | – | – | – | abgelehnt |
| IDA | 35594 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | 9.77 | 1.70 | 3.37 | 0 | – | – | – | – | – | – | bestanden |
| IDCC | 35489 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 39 | -1.06 | 0.82 | 4.40 | 0 | – | – | – | – | – | – | abgelehnt |
| IDEV | 20428 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | -1.21 | 0.84 | 3.46 | 0 | – | – | – | – | – | – | abgelehnt |
| IDHQ | 11615 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IDLV | 19596 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IDT | 35504 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| IDU | 35304 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | 11.47 | 2.14 | 3.70 | 0 | – | – | – | – | – | – | bestanden |
| IDX | 22846 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IDXX | 35620 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | 1.94 | 1.07 | 7.42 | 0 | – | – | – | – | – | – | abgelehnt |
| IEF | 35592 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IEFA | 19402 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 95 | 1.71 | 1.18 | 2.94 | 0 | – | – | – | – | – | – | abgelehnt |
| IEMG | 19542 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 154 | -0.48 | 0.97 | 5.09 | 0 | – | – | – | – | – | – | abgelehnt |
| IEO | 30726 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 138 | 18.62 | 1.67 | 8.29 | 0 | – | – | – | – | – | – | bestanden |
| IEUR | 16487 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IEX | 35600 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 255 | -0.78 | 0.97 | 6.40 | 0 | – | – | – | – | – | – | abgelehnt |
| IEZ | 30651 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 238 | 12.88 | 1.28 | 7.22 | 0 | – | – | – | – | – | – | bestanden |
| IFF | 35612 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 192 | -0.75 | 0.97 | 8.23 | 0 | – | – | – | – | – | – | abgelehnt |
| IFGL | 26609 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 76 | 2.85 | 1.27 | 4.64 | 0 | – | – | – | – | – | – | abgelehnt |
| IFV | 15867 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 54 | -1.21 | 0.88 | 3.60 | 0 | – | – | – | – | – | – | abgelehnt |
| IG | 15938 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 21 | -1.68 | 0.01 | 1.71 | 0 | – | – | – | – | – | – | abgelehnt |
| IGE | 35444 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 141 | 18.60 | 1.89 | 5.69 | 0 | – | – | – | – | – | – | bestanden |
| IGF | 27882 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 155 | 4.00 | 1.26 | 4.54 | 0 | – | – | – | – | – | – | bestanden |
| IGOV | 24717 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IGRO | 9593 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IGV | 35413 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 173 | -1.30 | 0.95 | 7.39 | 0 | – | – | – | – | – | – | abgelehnt |
| IHY | 17967 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IJH | 35611 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 146 | -4.16 | 0.77 | 8.28 | 0 | – | – | – | – | – | – | abgelehnt |
| IJJ | 35401 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 201 | -7.58 | 0.68 | 8.70 | 0 | – | – | – | – | – | – | abgelehnt |
| IJS | 35421 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 165 | -0.90 | 0.95 | 4.95 | 0 | – | – | – | – | – | – | abgelehnt |
| ILF | 35386 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| ILTB | 17891 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IMTM | 11967 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 60 | -0.55 | 0.92 | 2.73 | 0 | – | – | – | – | – | – | abgelehnt |
| IMXI | 9294 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 35 | -3.46 | 0.68 | 5.10 | 0 | – | – | – | – | – | – | abgelehnt |
| INCO | 14237 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 18 | -0.88 | 0.71 | 2.46 | 0 | – | – | – | – | – | – | abgelehnt |
| INCY | 35653 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 184 | -12.53 | 0.66 | 14.42 | 0 | – | – | – | – | – | – | abgelehnt |
| INDL | 22949 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 47 | 10.20 | 1.74 | 7.91 | 0 | – | – | – | – | – | – | bestanden |
| INDY | 24403 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 61 | 0.39 | 1.05 | 4.64 | 0 | – | – | – | – | – | – | abgelehnt |
| INFY | 35665 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 27 | 1.00 | 1.32 | 3.30 | 0 | – | – | – | – | – | – | abgelehnt |
| ING | 35599 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| INGR | 25957 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 134 | 1.45 | 1.07 | 5.63 | 0 | – | – | – | – | – | – | abgelehnt |
| INN | 22576 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 114 | 26.94 | 1.76 | 10.77 | 0 | – | – | – | – | – | – | abgelehnt |
| INO | 31955 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 187 | -11.83 | 0.82 | 23.93 | 0 | – | – | – | – | – | – | abgelehnt |
| INOD | 30991 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| INVH | 12145 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 54 | -1.92 | 0.79 | 6.40 | 0 | – | – | – | – | – | – | abgelehnt |
| IOO | 35085 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 60 | 0.63 | 1.13 | 3.56 | 0 | – | – | – | – | – | – | abgelehnt |
| IOSP | 31034 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IOT | 8108 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 37 | -6.07 | 0.46 | 7.89 | 0 | – | – | – | – | – | – | abgelehnt |
| IPO | 14321 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 59 | -5.47 | 0.63 | 8.29 | 0 | – | – | – | – | – | – | abgelehnt |
| IQDY | 8306 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 18 | -2.22 | 0.30 | 3.65 | 0 | – | – | – | – | – | – | abgelehnt |
| IQLT | 11685 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| IQM | 15845 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IRDM | 25012 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 113 | -1.61 | 0.93 | 9.26 | 0 | – | – | – | – | – | – | abgelehnt |
| IRM | 35657 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 107 | 0.86 | 1.07 | 2.99 | 0 | – | – | – | – | – | – | abgelehnt |
| IRT | 18073 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 53 | -3.34 | 0.60 | 6.39 | 0 | – | – | – | – | – | – | abgelehnt |
| ISMD | 8259 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ISTB | 18437 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ITOT | 19485 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ITT | 35616 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 263 | 3.86 | 1.10 | 6.77 | 0 | – | – | – | – | – | – | abgelehnt |
| IUSG | 16597 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 81 | -0.42 | 0.94 | 3.41 | 0 | – | – | – | – | – | – | abgelehnt |
| IVLU | 12465 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 50 | -1.69 | 0.76 | 5.15 | 0 | – | – | – | – | – | – | abgelehnt |
| IVOV | 17479 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IVV | 35690 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 168 | 2.38 | 1.11 | 5.46 | 0 | – | – | – | – | – | – | abgelehnt |
| IVW | 35481 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 42 | -2.58 | 0.51 | 3.64 | 0 | – | – | – | – | – | – | abgelehnt |
| IWC | 31811 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IWD | 35568 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IWL | 17711 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 40 | -0.97 | 0.74 | 2.11 | 0 | – | – | – | – | – | – | abgelehnt |
| IWN | 35548 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IWP | 35462 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 146 | -4.87 | 0.80 | 10.26 | 0 | – | – | – | – | – | – | abgelehnt |
| IWR | 35471 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 266 | -1.00 | 0.96 | 6.47 | 0 | – | – | – | – | – | – | abgelehnt |
| IWY | 23403 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IXG | 33334 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| IXJ | 35218 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IXN | 34054 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| IXP | 32559 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 40 | 0.39 | 1.09 | 3.62 | 0 | – | – | – | – | – | – | abgelehnt |
| IYF | 35427 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 184 | 0.05 | 1.00 | 5.69 | 0 | – | – | – | – | – | – | abgelehnt |
| IYH | 35329 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 125 | 1.63 | 1.13 | 4.89 | 0 | – | – | – | – | – | – | abgelehnt |
| IYR | 35679 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 206 | 1.04 | 1.05 | 5.36 | 0 | – | – | – | – | – | – | abgelehnt |
| IYZ | 35533 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 110 | 2.72 | 1.22 | 3.59 | 0 | – | – | – | – | – | – | abgelehnt |
| IZRL | 8650 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 45 | 2.25 | 1.36 | 2.91 | 0 | – | – | – | – | – | – | abgelehnt |
| JBHT | 35643 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 145 | 3.35 | 1.15 | 7.65 | 0 | – | – | – | – | – | – | bestanden |
| JBL | 35654 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 149 | 16.75 | 1.69 | 6.80 | 0 | – | – | – | – | – | – | bestanden |
| JFR | 34474 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | -3.70 | 0.58 | 5.90 | 0 | – | – | – | – | – | – | abgelehnt |
| JHML | 13065 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 34 | -1.94 | 0.50 | 3.42 | 0 | – | – | – | – | – | – | abgelehnt |
| JHMM | 13225 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| JIVE | 9599 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| JKS | 23856 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | 14.05 | 1.49 | 10.40 | 0 | – | – | – | – | – | – | abgelehnt |
| JMBS | 8075 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| JNJ | 35698 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| JPEM | 12300 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 41 | -1.23 | 0.71 | 2.30 | 0 | – | – | – | – | – | – | abgelehnt |
| JPIN | 14969 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| JPSE | 10284 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| JXI | 26877 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 37 | 6.30 | 2.17 | 2.69 | 0 | – | – | – | – | – | – | bestanden |
| KALU | 30432 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 164 | -3.11 | 0.91 | 12.52 | 0 | – | – | – | – | – | – | abgelehnt |
| KARS | 8313 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KBH | 35653 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 162 | 15.28 | 1.44 | 7.82 | 0 | – | – | – | – | – | – | abgelehnt |
| KBWB | 20552 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 99 | -0.54 | 0.96 | 6.75 | 0 | – | – | – | – | – | – | abgelehnt |
| KBWP | 13429 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 23 | 4.23 | 2.82 | 1.73 | 0 | – | – | – | – | – | – | abgelehnt |
| KDP | 9631 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KEX | 35591 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 142 | -1.73 | 0.94 | 12.25 | 0 | – | – | – | – | – | – | abgelehnt |
| KHC | 14944 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KKR | 23591 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KMPR | 21613 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 116 | -1.88 | 0.91 | 8.49 | 0 | – | – | – | – | – | – | abgelehnt |
| KMX | 35654 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 111 | -9.11 | 0.59 | 10.25 | 0 | – | – | – | – | – | – | abgelehnt |
| KNG | 8121 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KODK | 17764 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KOF | 35471 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 135 | -0.73 | 0.96 | 6.72 | 0 | – | – | – | – | – | – | abgelehnt |
| KOLD | 20169 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 90 | -10.64 | 0.77 | 16.81 | 0 | – | – | – | – | – | – | abgelehnt |
| KOS | 28548 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 83 | 4.58 | 1.16 | 9.35 | 0 | – | – | – | – | – | – | abgelehnt |
| KRC | 35627 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KREF | 11648 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KT | 27299 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| KTB | 9899 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 41 | 10.31 | 2.77 | 2.97 | 0 | – | – | – | – | – | – | bestanden |
| KTOS | 28368 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 159 | 11.25 | 1.33 | 8.33 | 0 | – | – | – | – | – | – | bestanden |
| KURA | 14017 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 82 | -0.04 | 1.00 | 9.36 | 0 | – | – | – | – | – | – | abgelehnt |
| L | 31934 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LAZ | 32688 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LBRT | 10471 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 11 | -0.36 | 0.92 | 3.29 | 0 | – | – | – | – | – | – | abgelehnt |
| LBTYK | 32154 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 153 | -3.51 | 0.87 | 9.11 | 0 | – | – | – | – | – | – | abgelehnt |
| LCII | 12262 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 54 | 0.85 | 1.08 | 3.24 | 0 | – | – | – | – | – | – | abgelehnt |
| LDP | 19814 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LDUR | 13015 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LEA | 34918 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| LECO | 35615 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 145 | 4.21 | 1.19 | 9.23 | 0 | – | – | – | – | – | – | abgelehnt |
| LEMB | 20122 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 114 | -1.16 | 0.81 | 3.48 | 0 | – | – | – | – | – | – | abgelehnt |
| LEN | 35679 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 161 | 19.25 | 1.66 | 5.19 | 0 | – | – | – | – | – | – | bestanden |
| LGIH | 17767 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 71 | -3.48 | 0.80 | 9.17 | 0 | – | – | – | – | – | – | abgelehnt |
| LILAK | 14919 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LIN | 15769 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 67 | 1.31 | 1.17 | 4.76 | 0 | – | – | – | – | – | – | abgelehnt |
| LLY | 35683 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 139 | 4.50 | 1.23 | 5.69 | 0 | – | – | – | – | – | – | bestanden |
| LMT | 35666 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LNT | 35648 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 142 | 3.82 | 1.23 | 4.46 | 0 | – | – | – | – | – | – | bestanden |
| LQD | 35583 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LQDH | 11225 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LRGF | 13728 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LSCC | 35628 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LSTR | 35633 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| LTC | 35599 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 59 | 3.52 | 1.37 | 6.47 | 0 | – | – | – | – | – | – | bestanden |
| LTPZ | 21891 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LU | 11260 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LULU | 28859 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 112 | 2.77 | 1.14 | 5.64 | 0 | – | – | – | – | – | – | abgelehnt |
| LVS | 33476 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 117 | -8.03 | 0.73 | 11.43 | 0 | – | – | – | – | – | – | abgelehnt |
| LXRX | 29248 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| LXU | 32756 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| M | 29177 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 180 | 2.46 | 1.05 | 13.13 | 0 | – | – | – | – | – | – | abgelehnt |
| MAA | 35620 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 156 | 6.18 | 1.34 | 5.72 | 0 | – | – | – | – | – | – | bestanden |
| MAC | 35643 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MAGS | 24607 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| MANU | 24577 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MAR | 35654 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 169 | 10.34 | 1.37 | 8.33 | 0 | – | – | – | – | – | – | bestanden |
| MAS | 35671 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 83 | -6.57 | 0.59 | 11.47 | 0 | – | – | – | – | – | – | abgelehnt |
| MATW | 35560 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MATX | 20134 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 63 | 1.01 | 1.09 | 6.31 | 0 | – | – | – | – | – | – | abgelehnt |
| MBI | 35618 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 137 | 1.81 | 1.05 | 7.65 | 0 | – | – | – | – | – | – | abgelehnt |
| MC | 25907 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 167 | 6.49 | 1.25 | 6.13 | 0 | – | – | – | – | – | – | bestanden |
| MCB | 10623 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 61 | 5.73 | 1.39 | 5.91 | 0 | – | – | – | – | – | – | abgelehnt |
| MCD | 35710 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 247 | 8.46 | 1.36 | 4.35 | 0 | – | – | – | – | – | – | bestanden |
| MCO | 35652 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | 1.93 | 1.10 | 7.91 | 0 | – | – | – | – | – | – | abgelehnt |
| MCS | 35529 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 143 | -12.17 | 0.52 | 16.34 | 0 | – | – | – | – | – | – | abgelehnt |
| MCY | 35575 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 135 | 1.46 | 1.07 | 8.04 | 0 | – | – | – | – | – | – | abgelehnt |
| MD | 26290 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 139 | 6.09 | 1.18 | 13.79 | 0 | – | – | – | – | – | – | abgelehnt |
| MDB | 10872 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 94 | -1.87 | 0.93 | 12.58 | 0 | – | – | – | – | – | – | abgelehnt |
| MDIV | 19732 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MEI | 28383 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 142 | -1.26 | 0.95 | 8.36 | 0 | – | – | – | – | – | – | abgelehnt |
| MEOH | 35553 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 180 | 1.99 | 1.05 | 15.07 | 0 | – | – | – | – | – | – | abgelehnt |
| MET | 35685 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 179 | 2.06 | 1.07 | 5.71 | 0 | – | – | – | – | – | – | abgelehnt |
| MFG | 29881 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MGA | 35592 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 130 | 20.38 | 1.88 | 5.82 | 0 | – | – | – | – | – | – | bestanden |
| MGEE | 35450 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MI | 14225 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 106 | 7.62 | 1.27 | 9.18 | 0 | – | – | – | – | – | – | bestanden |
| MIDD | 35593 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 156 | -2.16 | 0.92 | 7.45 | 0 | – | – | – | – | – | – | abgelehnt |
| MILN | 10979 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MKL | 35359 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 156 | -0.51 | 0.97 | 6.00 | 0 | – | – | – | – | – | – | abgelehnt |
| MKTX | 33563 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 241 | 1.84 | 1.05 | 8.66 | 0 | – | – | – | – | – | – | abgelehnt |
| MLI | 35597 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MLM | 35616 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 174 | -4.10 | 0.86 | 8.54 | 0 | – | – | – | – | – | – | abgelehnt |
| MLPA | 19886 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 70 | 9.19 | 2.06 | 2.90 | 0 | – | – | – | – | – | – | bestanden |
| MMM | 35682 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 183 | -3.95 | 0.83 | 7.34 | 0 | – | – | – | – | – | – | abgelehnt |
| MNST | 30125 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 206 | -5.16 | 0.81 | 8.15 | 0 | – | – | – | – | – | – | abgelehnt |
| MOMO | 15896 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 105 | 3.62 | 1.14 | 13.21 | 0 | – | – | – | – | – | – | abgelehnt |
| MOS | 33722 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MOV | 35528 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 173 | 22.65 | 1.59 | 9.47 | 0 | – | – | – | – | – | – | bestanden |
| MQY | 34873 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MRCY | 35582 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 127 | -2.60 | 0.89 | 14.86 | 0 | – | – | – | – | – | – | abgelehnt |
| MRK | 35703 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 262 | 15.42 | 1.66 | 3.24 | 0 | – | – | – | – | – | – | bestanden |
| MRNA | 14968 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 92 | 9.80 | 1.39 | 6.69 | 0 | – | – | – | – | – | – | abgelehnt |
| MRTN | 35503 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MRVL | 35715 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MS | 34721 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 171 | 3.00 | 1.11 | 8.03 | 0 | – | – | – | – | – | – | abgelehnt |
| MSI | 27987 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 88 | -0.02 | 1.00 | 4.26 | 0 | – | – | – | – | – | – | abgelehnt |
| MSTR | 35473 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MT | 33384 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| MTD | 35579 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 136 | 15.25 | 1.77 | 7.60 | 0 | – | – | – | – | – | – | bestanden |
| MTDR | 20891 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 143 | 0.09 | 1.00 | 9.55 | 0 | – | – | – | – | – | – | abgelehnt |
| MTH | 35594 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 169 | 25.31 | 1.89 | 5.79 | 0 | – | – | – | – | – | – | bestanden |
| MTN | 35587 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 165 | 4.52 | 1.18 | 5.69 | 0 | – | – | – | – | – | – | abgelehnt |
| MTRN | 22371 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 126 | 6.60 | 1.27 | 7.15 | 0 | – | – | – | – | – | – | abgelehnt |
| MTX | 35573 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 271 | 6.98 | 1.16 | 9.10 | 0 | – | – | – | – | – | – | bestanden |
| MWA | 30849 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 128 | -3.11 | 0.89 | 10.60 | 0 | – | – | – | – | – | – | abgelehnt |
| MYI | 35344 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NAD | 35233 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NAVI | 28354 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NCV | 35417 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 104 | -10.44 | 0.42 | 12.80 | 0 | – | – | – | – | – | – | abgelehnt |
| NCZ | 35415 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NDAQ | 33186 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 138 | -0.37 | 0.98 | 7.73 | 0 | – | – | – | – | – | – | abgelehnt |
| NEAR | 17832 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NEE | 23769 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 114 | 6.07 | 1.39 | 6.48 | 0 | – | – | – | – | – | – | abgelehnt |
| NEO | 19330 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 92 | -6.49 | 0.76 | 15.16 | 0 | – | – | – | – | – | – | abgelehnt |
| NEOG | 34724 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 162 | 3.76 | 1.13 | 8.91 | 0 | – | – | – | – | – | – | abgelehnt |
| NEWT | 25742 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NFE | 8576 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NFG | 35588 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 137 | 16.87 | 1.93 | 2.49 | 0 | – | – | – | – | – | – | bestanden |
| NFRA | 16863 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 86 | -3.88 | 0.50 | 4.81 | 0 | – | – | – | – | – | – | abgelehnt |
| NGVT | 13404 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 53 | 4.65 | 1.47 | 5.56 | 0 | – | – | – | – | – | – | bestanden |
| NINE | 21070 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 116 | 5.16 | 1.09 | 14.27 | 0 | – | – | – | – | – | – | abgelehnt |
| NJR | 35608 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 156 | 3.08 | 1.14 | 7.18 | 0 | – | – | – | – | – | – | abgelehnt |
| NLR | 18556 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 27 | -0.53 | 0.84 | 1.67 | 0 | – | – | – | – | – | – | abgelehnt |
| NMFC | 22035 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 131 | 11.70 | 1.74 | 1.91 | 0 | – | – | – | – | – | – | bestanden |
| NMR | 35488 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NMRK | 10601 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NOC | 35646 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 123 | -0.66 | 0.96 | 9.13 | 0 | – | – | – | – | – | – | abgelehnt |
| NOG | 27630 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 124 | 35.65 | 2.00 | 15.71 | 0 | – | – | – | – | – | – | abgelehnt |
| NOK | 35702 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 84 | -1.29 | 0.93 | 7.10 | 0 | – | – | – | – | – | – | abgelehnt |
| NORW | 21123 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NPO | 35495 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NRK | 27613 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NSC | 35667 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NSIT | 35612 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 130 | 20.68 | 1.79 | 8.28 | 0 | – | – | – | – | – | – | abgelehnt |
| NSP | 26015 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 70 | 2.05 | 1.24 | 3.52 | 0 | – | – | – | – | – | – | abgelehnt |
| NTB | 12760 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NTR | 15968 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NTRS | 35676 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 178 | 1.10 | 1.04 | 8.54 | 0 | – | – | – | – | – | – | abgelehnt |
| NTST | 11217 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 23 | -1.08 | 0.64 | 2.20 | 0 | – | – | – | – | – | – | abgelehnt |
| NU | 23676 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 98 | -5.13 | 0.78 | 11.30 | 0 | – | – | – | – | – | – | abgelehnt |
| NUE | 35681 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NVDA | 35741 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NVDQ | 9735 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 8 | -3.19 | 0.12 | 3.28 | 0 | – | – | – | – | – | – | abgelehnt |
| NVG | 34866 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NVGS | 17571 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NWG | 8550 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NYF | 21719 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NYT | 35625 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| NZF | 35171 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| O | 35655 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| OEC | 16515 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 25 | -4.22 | 0.25 | 5.92 | 0 | – | – | – | – | – | – | abgelehnt |
| OFG | 35557 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 126 | 19.49 | 1.86 | 5.01 | 0 | – | – | – | – | – | – | bestanden |
| OII | 35621 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | 30.93 | 1.75 | 10.48 | 0 | – | – | – | – | – | – | abgelehnt |
| OIS | 35603 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 127 | 1.39 | 1.04 | 11.82 | 0 | – | – | – | – | – | – | abgelehnt |
| OMAB | 28078 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | 16.14 | 2.05 | 4.95 | 0 | – | – | – | – | – | – | bestanden |
| ONB | 35613 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| OR | 13123 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 83 | 1.99 | 1.13 | 3.13 | 0 | – | – | – | – | – | – | abgelehnt |
| OSIS | 35538 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 169 | -0.50 | 0.98 | 6.76 | 0 | – | – | – | – | – | – | abgelehnt |
| PAC | 31025 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 108 | -0.99 | 0.96 | 8.52 | 0 | – | – | – | – | – | – | abgelehnt |
| PAR | 25129 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 121 | -3.93 | 0.88 | 13.23 | 0 | – | – | – | – | – | – | abgelehnt |
| PARR | 16523 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PATH | 10618 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 56 | 0.13 | 1.01 | 10.66 | 0 | – | – | – | – | – | – | abgelehnt |
| PBA | 20979 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 91 | -1.49 | 0.87 | 4.02 | 0 | – | – | – | – | – | – | abgelehnt |
| PBD | 25780 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PBH | 33111 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | 7.37 | 1.32 | 6.53 | 0 | – | – | – | – | – | – | abgelehnt |
| PBI | 35648 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 65 | -4.58 | 0.77 | 11.94 | 0 | – | – | – | – | – | – | abgelehnt |
| PBJ | 28529 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 75 | 4.36 | 1.57 | 3.09 | 0 | – | – | – | – | – | – | bestanden |
| PBP | 26315 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PBR | 35721 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 111 | 17.11 | 1.69 | 7.26 | 0 | – | – | – | – | – | – | bestanden |
| PCAR | 35688 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 146 | -1.10 | 0.95 | 9.85 | 0 | – | – | – | – | – | – | abgelehnt |
| PCN | 35380 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 127 | -0.54 | 0.97 | 8.31 | 0 | – | – | – | – | – | – | abgelehnt |
| PCY | 28199 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PDBC | 14486 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 66 | -3.36 | 0.73 | 4.83 | 0 | – | – | – | – | – | – | abgelehnt |
| PDSB | 8111 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| PEG | 35666 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PEJ | 28395 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 132 | -8.06 | 0.59 | 8.58 | 0 | – | – | – | – | – | – | abgelehnt |
| PETS | 34942 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 143 | -3.35 | 0.90 | 9.60 | 0 | – | – | – | – | – | – | abgelehnt |
| PEZ | 17645 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 50 | -0.06 | 0.99 | 3.75 | 0 | – | – | – | – | – | – | abgelehnt |
| PFE | 35732 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 153 | -3.85 | 0.78 | 5.72 | 0 | – | – | – | – | – | – | abgelehnt |
| PFIG | 13504 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PFM | 30562 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 69 | 3.71 | 1.79 | 1.26 | 0 | – | – | – | – | – | – | abgelehnt |
| PFN | 33430 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PFS | 35590 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| PFSI | 18611 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 128 | -6.91 | 0.67 | 9.27 | 0 | – | – | – | – | – | – | abgelehnt |
| PFXF | 19830 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 94 | -2.86 | 0.59 | 3.33 | 0 | – | – | – | – | – | – | abgelehnt |
| PGF | 30793 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PGHY | 16163 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PGR | 35672 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| PI | 13055 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PID | 31824 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 100 | -5.22 | 0.57 | 7.52 | 0 | – | – | – | – | – | – | abgelehnt |
| PINS | 8278 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 27 | 8.48 | 2.21 | 4.51 | 0 | – | – | – | – | – | – | abgelehnt |
| PIO | 30458 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 97 | 2.28 | 1.19 | 4.43 | 0 | – | – | – | – | – | – | abgelehnt |
| PJP | 30838 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 132 | 1.35 | 1.11 | 2.38 | 0 | – | – | – | – | – | – | abgelehnt |
| PK | 12267 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 59 | 6.21 | 1.51 | 6.03 | 0 | – | – | – | – | – | – | abgelehnt |
| PL | 23579 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 85 | 9.14 | 1.38 | 9.70 | 0 | – | – | – | – | – | – | abgelehnt |
| PLD | 35668 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 149 | 4.16 | 1.19 | 5.83 | 0 | – | – | – | – | – | – | bestanden |
| PLMR | 8238 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 35 | 7.57 | 1.90 | 6.07 | 0 | – | – | – | – | – | – | bestanden |
| PLTM | 14449 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 74 | -0.01 | 1.00 | 5.91 | 0 | – | – | – | – | – | – | abgelehnt |
| PM | 27710 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 88 | 3.52 | 1.30 | 6.16 | 0 | – | – | – | – | – | – | abgelehnt |
| PML | 35333 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 128 | -1.96 | 0.86 | 10.13 | 0 | – | – | – | – | – | – | abgelehnt |
| PNNT | 29179 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PNQI | 23867 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 68 | -3.63 | 0.69 | 4.31 | 0 | – | – | – | – | – | – | abgelehnt |
| PNR | 35633 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 142 | -6.99 | 0.76 | 14.11 | 0 | – | – | – | – | – | – | abgelehnt |
| PNW | 35621 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 87 | 9.47 | 1.89 | 4.16 | 0 | – | – | – | – | – | – | bestanden |
| POR | 31080 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 140 | 3.21 | 1.18 | 5.25 | 0 | – | – | – | – | – | – | bestanden |
| POWI | 34050 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PPA | 30993 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 56 | -0.47 | 0.93 | 3.73 | 0 | – | – | – | – | – | – | abgelehnt |
| PPC | 33368 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 199 | -8.36 | 0.75 | 15.06 | 0 | – | – | – | – | – | – | abgelehnt |
| PPH | 34779 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 152 | -0.86 | 0.94 | 5.83 | 0 | – | – | – | – | – | – | abgelehnt |
| PPL | 35676 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 172 | 3.20 | 1.15 | 7.07 | 0 | – | – | – | – | – | – | bestanden |
| PRI | 24216 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 96 | -0.30 | 0.98 | 7.47 | 0 | – | – | – | – | – | – | abgelehnt |
| PRLB | 20742 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PRNT | 11669 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 58 | -2.95 | 0.71 | 8.09 | 0 | – | – | – | – | – | – | abgelehnt |
| PRPL | 10358 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 78 | -11.40 | 0.64 | 18.72 | 0 | – | – | – | – | – | – | abgelehnt |
| PRU | 35663 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 253 | 11.24 | 1.31 | 7.55 | 0 | – | – | – | – | – | – | bestanden |
| PSCC | 12503 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 16 | -1.99 | 0.48 | 3.06 | 0 | – | – | – | – | – | – | abgelehnt |
| PSCE | 20136 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 99 | 6.85 | 1.29 | 5.48 | 0 | – | – | – | – | – | – | abgelehnt |
| PSCI | 13049 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 16 | 0.43 | 1.10 | 3.50 | 0 | – | – | – | – | – | – | abgelehnt |
| PSEC | 33856 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PSL | 20222 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 34 | 1.17 | 1.32 | 2.64 | 0 | – | – | – | – | – | – | abgelehnt |
| PSO | 35489 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 159 | 13.42 | 1.54 | 6.27 | 0 | – | – | – | – | – | – | bestanden |
| PSP | 29667 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 66 | -4.52 | 0.45 | 7.15 | 0 | – | – | – | – | – | – | abgelehnt |
| PSR | 13134 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 16 | 0.99 | 1.29 | 2.83 | 0 | – | – | – | – | – | – | abgelehnt |
| PSX | 20509 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PTA | 14234 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 85 | -4.78 | 0.45 | 5.06 | 0 | – | – | – | – | – | – | abgelehnt |
| PTCT | 18465 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 80 | 6.17 | 1.31 | 11.92 | 0 | – | – | – | – | – | – | abgelehnt |
| PTF | 28238 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 84 | -1.37 | 0.93 | 7.34 | 0 | – | – | – | – | – | – | abgelehnt |
| PTH | 25828 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 79 | 1.01 | 1.06 | 8.42 | 0 | – | – | – | – | – | – | abgelehnt |
| PUI | 23302 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 43 | -2.23 | 0.58 | 2.84 | 0 | – | – | – | – | – | – | abgelehnt |
| PULS | 15807 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PUMP | 14979 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PVI | 18808 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PWB | 31920 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| PXI | 26740 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 74 | 14.36 | 1.90 | 4.67 | 0 | – | – | – | – | – | – | bestanden |
| PXJ | 29999 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| QABA | 20353 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 69 | 5.61 | 1.55 | 3.72 | 0 | – | – | – | – | – | – | abgelehnt |
| QCLN | 26347 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 118 | 5.93 | 1.23 | 7.12 | 0 | – | – | – | – | – | – | bestanden |
| QDEF | 14444 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 38 | 2.02 | 1.83 | 1.44 | 0 | – | – | – | – | – | – | abgelehnt |
| QDF | 18386 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 14 | -0.64 | 0.46 | 0.81 | 0 | – | – | – | – | – | – | abgelehnt |
| QFIN | 8775 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| QQXT | 20037 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 29 | -1.88 | 0.52 | 2.66 | 0 | – | – | – | – | – | – | abgelehnt |
| QTEC | 28868 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 132 | 9.72 | 1.60 | 4.06 | 0 | – | – | – | – | – | – | bestanden |
| QTRX | 10589 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 28 | 7.01 | 2.09 | 3.80 | 0 | – | – | – | – | – | – | bestanden |
| QVAL | 12497 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 37 | -0.95 | 0.86 | 4.43 | 0 | – | – | – | – | – | – | abgelehnt |
| RAVI | 12859 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RBA | 35431 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 146 | -6.91 | 0.64 | 10.17 | 0 | – | – | – | – | – | – | abgelehnt |
| RBC | 33874 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 130 | 13.61 | 1.67 | 6.41 | 0 | – | – | – | – | – | – | bestanden |
| RCI | 33417 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 181 | 2.91 | 1.15 | 3.75 | 0 | – | – | – | – | – | – | bestanden |
| RCL | 35654 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 133 | -13.01 | 0.57 | 16.14 | 0 | – | – | – | – | – | – | abgelehnt |
| RDVY | 15161 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 84 | -0.19 | 0.98 | 2.48 | 0 | – | – | – | – | – | – | abgelehnt |
| RDY | 35542 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| REG | 35638 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 104 | 7.27 | 1.56 | 3.05 | 0 | – | – | – | – | – | – | bestanden |
| RELX | 14871 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RELY | 8547 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 60 | 7.08 | 1.63 | 5.93 | 0 | – | – | – | – | – | – | abgelehnt |
| REPL | 9365 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 40 | -9.91 | 0.25 | 10.12 | 0 | – | – | – | – | – | – | abgelehnt |
| RETL | 19439 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 136 | -0.05 | 1.00 | 14.82 | 0 | – | – | – | – | – | – | abgelehnt |
| RF | 35688 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 37 | -3.11 | 0.54 | 5.21 | 0 | – | – | – | – | – | – | abgelehnt |
| RH | 19564 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 94 | 0.61 | 1.03 | 7.43 | 0 | – | – | – | – | – | – | abgelehnt |
| RHP | 19727 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 78 | -1.71 | 0.89 | 5.18 | 0 | – | – | – | – | – | – | abgelehnt |
| RIG | 35701 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 173 | 24.66 | 1.37 | 10.23 | 0 | – | – | – | – | – | – | abgelehnt |
| RIGS | 19103 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RINF | 8310 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 19 | -1.57 | 0.28 | 2.02 | 0 | – | – | – | – | – | – | abgelehnt |
| RL | 35645 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 146 | -9.18 | 0.72 | 12.10 | 0 | – | – | – | – | – | – | abgelehnt |
| RMBS | 35643 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 181 | 6.39 | 1.18 | 7.66 | 0 | – | – | – | – | – | – | abgelehnt |
| RNP | 35412 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| ROBO | 18816 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 112 | -0.08 | 0.99 | 2.78 | 0 | – | – | – | – | – | – | abgelehnt |
| ROBT | 9495 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 46 | -1.59 | 0.72 | 3.36 | 0 | – | – | – | – | – | – | abgelehnt |
| ROK | 35650 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 176 | -12.62 | 0.60 | 13.72 | 0 | – | – | – | – | – | – | abgelehnt |
| ROM | 28265 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 119 | -0.79 | 0.98 | 6.99 | 0 | – | – | – | – | – | – | abgelehnt |
| ROP | 35643 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 152 | 8.54 | 1.41 | 5.41 | 0 | – | – | – | – | – | – | bestanden |
| ROUS | 9737 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RPM | 35605 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 255 | 10.35 | 1.37 | 4.26 | 0 | – | – | – | – | – | – | bestanden |
| RRC | 35657 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RSG | 35645 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RSP | 35460 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 158 | -3.21 | 0.84 | 7.65 | 0 | – | – | – | – | – | – | abgelehnt |
| RUN | 17598 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| RWM | 29316 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 197 | -10.57 | 0.54 | 11.79 | 0 | – | – | – | – | – | – | abgelehnt |
| RWT | 35607 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 141 | 1.28 | 1.04 | 11.70 | 0 | – | – | – | – | – | – | abgelehnt |
| RXD | 11800 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| RXI | 22070 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 49 | 7.03 | 1.99 | 2.52 | 0 | – | – | – | – | – | – | abgelehnt |
| RYAN | 9805 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 70 | 7.73 | 1.87 | 1.48 | 0 | – | – | – | – | – | – | bestanden |
| SA | 33984 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 151 | 1.94 | 1.06 | 8.34 | 0 | – | – | – | – | – | – | abgelehnt |
| SAA | 15756 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 18 | -1.66 | 0.72 | 5.72 | 0 | – | – | – | – | – | – | abgelehnt |
| SABA | 16019 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SAIC | 17969 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | 3.97 | 1.41 | 2.47 | 0 | – | – | – | – | – | – | bestanden |
| SAN | 35267 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SB | 27216 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 111 | -14.60 | 0.65 | 23.87 | 0 | – | – | – | – | – | – | abgelehnt |
| SBB | 17290 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SBLK | 30901 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SBND | 9986 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SCCO | 24354 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 83 | -0.72 | 0.96 | 9.36 | 0 | – | – | – | – | – | – | abgelehnt |
| SCHB | 24696 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SCHD | 21255 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SCHE | 24317 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 100 | 6.37 | 1.49 | 3.69 | 0 | – | – | – | – | – | – | bestanden |
| SCHF | 24646 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 110 | 7.67 | 1.54 | 4.64 | 0 | – | – | – | – | – | – | bestanden |
| SCHK | 11685 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SCHM | 22560 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 142 | -0.14 | 0.99 | 5.40 | 0 | – | – | – | – | – | – | abgelehnt |
| SCHO | 23120 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SCHV | 24437 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 175 | 2.32 | 1.14 | 4.44 | 0 | – | – | – | – | – | – | abgelehnt |
| SCHZ | 21680 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SCJ | 20343 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 36 | -0.11 | 0.97 | 2.26 | 0 | – | – | – | – | – | – | abgelehnt |
| SCO | 32853 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| SD | 27003 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SDS | 34137 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 277 | -6.79 | 0.78 | 14.89 | 0 | – | – | – | – | – | – | abgelehnt |
| SE | 32501 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 178 | 6.54 | 1.13 | 15.47 | 0 | – | – | – | – | – | – | abgelehnt |
| SF | 35148 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 142 | 22.16 | 1.94 | 5.01 | 0 | – | – | – | – | – | – | bestanden |
| SFD | 17627 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 71 | -0.03 | 1.00 | 5.47 | 0 | – | – | – | – | – | – | abgelehnt |
| SH | 30767 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SHAK | 15650 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 71 | -13.20 | 0.33 | 17.59 | 0 | – | – | – | – | – | – | abgelehnt |
| SHG | 34275 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 240 | -4.06 | 0.86 | 5.15 | 0 | – | – | – | – | – | – | abgelehnt |
| SHLD | 24289 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| SHO | 33687 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 94 | -3.52 | 0.79 | 4.82 | 0 | – | – | – | – | – | – | abgelehnt |
| SHOP | 16634 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 92 | -11.79 | 0.57 | 11.80 | 0 | – | – | – | – | – | – | abgelehnt |
| SHW | 35644 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 160 | 2.34 | 1.10 | 6.84 | 0 | – | – | – | – | – | – | abgelehnt |
| SHY | 35555 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SHYG | 17193 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 93 | -1.29 | 0.70 | 2.06 | 0 | – | – | – | – | – | – | abgelehnt |
| SIBN | 9083 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 34 | 4.93 | 1.43 | 3.74 | 0 | – | – | – | – | – | – | abgelehnt |
| SIG | 33060 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SIGI | 35613 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 108 | -3.85 | 0.76 | 11.63 | 0 | – | – | – | – | – | – | abgelehnt |
| SIL | 33226 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 261 | -6.57 | 0.83 | 11.56 | 0 | – | – | – | – | – | – | abgelehnt |
| SILJ | 16872 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 93 | -3.36 | 0.83 | 9.20 | 0 | – | – | – | – | – | – | abgelehnt |
| SILV | 9334 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 58 | 5.58 | 1.43 | 4.13 | 0 | – | – | – | – | – | – | bestanden |
| SIMO | 32272 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 154 | 18.80 | 1.68 | 5.23 | 0 | – | – | – | – | – | – | bestanden |
| SIVR | 25176 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 49 | -0.08 | 0.99 | 5.10 | 0 | – | – | – | – | – | – | abgelehnt |
| SIZE | 10607 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SJB | 20773 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SKOR | 10280 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SKY | 33694 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SKYY | 21722 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SLF | 35538 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 245 | 0.13 | 1.00 | 6.91 | 0 | – | – | – | – | – | – | abgelehnt |
| SLG | 35633 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 247 | -1.79 | 0.96 | 8.11 | 0 | – | – | – | – | – | – | abgelehnt |
| SLI | 17993 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 62 | 9.31 | 1.40 | 23.58 | 0 | – | – | – | – | – | – | abgelehnt |
| SLQD | 15619 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SLV | 31112 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SLVP | 18109 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 114 | 4.77 | 1.25 | 7.76 | 0 | – | – | – | – | – | – | bestanden |
| SLX | 28981 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 129 | 0.71 | 1.04 | 6.82 | 0 | – | – | – | – | – | – | abgelehnt |
| SM | 35617 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 166 | 27.65 | 1.51 | 15.99 | 0 | – | – | – | – | – | – | abgelehnt |
| SMDV | 14325 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 55 | -1.86 | 0.70 | 3.55 | 0 | – | – | – | – | – | – | abgelehnt |
| SMG | 35590 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| SMH | 35623 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SMMU | 15122 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SMMV | 10504 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SMPL | 14321 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 77 | -0.50 | 0.96 | 4.88 | 0 | – | – | – | – | – | – | abgelehnt |
| SNA | 35617 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 112 | 9.05 | 1.58 | 5.50 | 0 | – | – | – | – | – | – | bestanden |
| SNAP | 12028 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 54 | -5.58 | 0.60 | 11.05 | 0 | – | – | – | – | – | – | abgelehnt |
| SNOW | 11884 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 49 | -7.23 | 0.56 | 9.72 | 0 | – | – | – | – | – | – | abgelehnt |
| SNPS | 35678 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 67 | -10.61 | 0.33 | 11.35 | 0 | – | – | – | – | – | – | abgelehnt |
| SNSR | 12386 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 48 | -1.59 | 0.78 | 4.51 | 0 | – | – | – | – | – | – | abgelehnt |
| SNX | 35173 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 176 | -7.77 | 0.73 | 11.94 | 0 | – | – | – | – | – | – | abgelehnt |
| SNY | 35569 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 246 | 6.25 | 1.22 | 3.87 | 0 | – | – | – | – | – | – | abgelehnt |
| SO | 35685 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 242 | 4.15 | 1.17 | 4.14 | 0 | – | – | – | – | – | – | abgelehnt |
| SPB | 24104 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 109 | 0.08 | 1.00 | 10.15 | 0 | – | – | – | – | – | – | abgelehnt |
| SPFF | 19473 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 74 | -4.58 | 0.44 | 5.39 | 0 | – | – | – | – | – | – | abgelehnt |
| SPHQ | 20393 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SPLV | 22041 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 94 | 3.61 | 1.44 | 3.08 | 0 | – | – | – | – | – | – | abgelehnt |
| SPOK | 16527 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 52 | 10.13 | 2.10 | 4.47 | 0 | – | – | – | – | – | – | bestanden |
| SPOT | 11753 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 31 | 1.04 | 1.13 | 9.35 | 0 | – | – | – | – | – | – | abgelehnt |
| SPWH | 17006 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SPWR | 26302 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SPXU | 25552 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 199 | -16.40 | 0.50 | 16.81 | 0 | – | – | – | – | – | – | abgelehnt |
| SRE | 35662 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 154 | 1.17 | 1.06 | 5.34 | 0 | – | – | – | – | – | – | abgelehnt |
| SSL | 35530 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 200 | 7.51 | 1.14 | 13.32 | 0 | – | – | – | – | – | – | abgelehnt |
| SSRM | 11251 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SSYS | 35602 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| ST | 24658 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 119 | -8.92 | 0.62 | 10.29 | 0 | – | – | – | – | – | – | abgelehnt |
| STIP | 22381 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| STLD | 35668 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 204 | 12.27 | 1.29 | 11.93 | 0 | – | – | – | – | – | – | abgelehnt |
| STM | 35583 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 67 | -5.71 | 0.55 | 8.95 | 0 | – | – | – | – | – | – | abgelehnt |
| STN | 32775 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 86 | 9.43 | 1.99 | 2.71 | 0 | – | – | – | – | – | – | bestanden |
| SU | 35656 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 141 | 4.19 | 1.15 | 10.13 | 0 | – | – | – | – | – | – | abgelehnt |
| SUB | 25837 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SUI | 35612 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 113 | 4.03 | 1.27 | 7.31 | 0 | – | – | – | – | – | – | bestanden |
| SUSB | 9481 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SUSC | 9006 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SVM | 29871 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SWK | 35662 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 172 | 1.46 | 1.05 | 5.50 | 0 | – | – | – | – | – | – | abgelehnt |
| SWX | 35605 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | -7.16 | 0.66 | 9.16 | 0 | – | – | – | – | – | – | abgelehnt |
| SYF | 16560 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| SZK | 12746 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TAL | 31191 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 131 | -2.88 | 0.94 | 30.98 | 0 | – | – | – | – | – | – | abgelehnt |
| TALO | 9907 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TAN | 27413 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 150 | -6.06 | 0.80 | 14.67 | 0 | – | – | – | – | – | – | abgelehnt |
| TBF | 25051 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TBT | 27528 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TBX | 15379 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TCMD | 12952 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 67 | -0.25 | 0.99 | 11.82 | 0 | – | – | – | – | – | – | abgelehnt |
| TCPC | 20473 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TD | 35582 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 131 | -0.20 | 0.99 | 5.13 | 0 | – | – | – | – | – | – | abgelehnt |
| TDI | 18962 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 27 | 2.63 | 2.18 | 1.69 | 0 | – | – | – | – | – | – | bestanden |
| TDIV | 19723 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 46 | -1.80 | 0.57 | 2.05 | 0 | – | – | – | – | – | – | abgelehnt |
| TDS | 35568 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 196 | 4.02 | 1.12 | 6.76 | 0 | – | – | – | – | – | – | abgelehnt |
| TDTF | 18007 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TDV | 12208 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 61 | 1.64 | 1.28 | 2.90 | 0 | – | – | – | – | – | – | abgelehnt |
| TDW | 35588 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 158 | 6.29 | 1.16 | 13.45 | 0 | – | – | – | – | – | – | abgelehnt |
| TDY | 35589 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 193 | 0.89 | 1.03 | 6.17 | 0 | – | – | – | – | – | – | abgelehnt |
| TECH | 35600 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TECK | 12421 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 48 | 13.28 | 2.64 | 3.69 | 0 | – | – | – | – | – | – | bestanden |
| TER | 35651 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TEX | 35626 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 154 | 13.96 | 1.44 | 6.00 | 0 | – | – | – | – | – | – | bestanden |
| TFC | 17601 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TFLO | 11508 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 3 | -0.02 | 0.66 | 0.16 | 0 | – | – | – | – | – | – | abgelehnt |
| TGS | 33133 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TGT | 35698 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 74 | 0.99 | 1.08 | 4.43 | 0 | – | – | – | – | – | – | abgelehnt |
| TGTX | 18587 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 102 | -0.45 | 0.99 | 15.12 | 0 | – | – | – | – | – | – | abgelehnt |
| TH | 8338 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 49 | 2.04 | 1.18 | 4.51 | 0 | – | – | – | – | – | – | abgelehnt |
| THQ | 16410 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 72 | -3.07 | 0.61 | 5.87 | 0 | – | – | – | – | – | – | abgelehnt |
| THRM | 23921 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 89 | 5.02 | 1.24 | 5.63 | 0 | – | – | – | – | – | – | bestanden |
| TIP | 35067 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TIPZ | 16606 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 54 | -1.30 | 0.58 | 1.62 | 0 | – | – | – | – | – | – | abgelehnt |
| TLK | 35506 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 129 | -4.89 | 0.77 | 8.74 | 0 | – | – | – | – | – | – | abgelehnt |
| TMDX | 8147 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TMF | 25669 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TMFC | 10339 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 50 | 2.80 | 1.74 | 1.21 | 0 | – | – | – | – | – | – | bestanden |
| TNC | 35342 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 166 | -0.39 | 0.99 | 6.64 | 0 | – | – | – | – | – | – | abgelehnt |
| TOL | 35655 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 160 | 5.52 | 1.16 | 9.37 | 0 | – | – | – | – | – | – | abgelehnt |
| TOLZ | 12227 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 39 | -0.91 | 0.78 | 2.85 | 0 | – | – | – | – | – | – | abgelehnt |
| TPB | 13103 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 65 | 6.08 | 1.66 | 3.42 | 0 | – | – | – | – | – | – | bestanden |
| TPL | 31211 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 74 | 3.09 | 1.20 | 6.49 | 0 | – | – | – | – | – | – | abgelehnt |
| TRIN | 8461 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 24 | 2.81 | 1.85 | 2.55 | 0 | – | – | – | – | – | – | abgelehnt |
| TRND | 11086 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TRV | 29601 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 129 | 2.22 | 1.16 | 5.71 | 0 | – | – | – | – | – | – | abgelehnt |
| TSL | 20017 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TSLA | 23769 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 95 | 20.84 | 1.80 | 7.66 | 0 | – | – | – | – | – | – | bestanden |
| TSLX | 17094 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TSM | 35675 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 132 | -1.97 | 0.91 | 7.96 | 0 | – | – | – | – | – | – | abgelehnt |
| TTC | 35596 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 107 | -4.58 | 0.68 | 6.44 | 0 | – | – | – | – | – | – | abgelehnt |
| TTEC | 35507 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TV | 35584 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| TWLO | 13239 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 72 | -2.82 | 0.88 | 11.94 | 0 | – | – | – | – | – | – | abgelehnt |
| TYD | 13563 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 61 | -1.28 | 0.84 | 3.73 | 0 | – | – | – | – | – | – | abgelehnt |
| UBS | 35563 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 183 | -8.24 | 0.75 | 15.88 | 0 | – | – | – | – | – | – | abgelehnt |
| UBT | 21887 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| UDOW | 24288 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 134 | -1.69 | 0.95 | 11.53 | 0 | – | – | – | – | – | – | abgelehnt |
| UDR | 35659 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| ULE | 16700 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| UMDD | 18822 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 6 | -2.24 | 0.58 | 7.64 | 0 | – | – | – | – | – | – | abgelehnt |
| UNH | 35697 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 137 | 11.42 | 1.62 | 3.20 | 0 | – | – | – | – | – | – | bestanden |
| UNP | 35676 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 92 | -5.42 | 0.61 | 6.19 | 0 | – | – | – | – | – | – | abgelehnt |
| UPS | 35689 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 28 | -0.15 | 0.95 | 2.65 | 0 | – | – | – | – | – | – | abgelehnt |
| UPW | 17120 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| URG | 26425 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| URI | 35641 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 165 | -8.68 | 0.76 | 14.87 | 0 | – | – | – | – | – | – | abgelehnt |
| URTH | 16251 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| URTY | 24273 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 83 | 5.90 | 1.27 | 6.93 | 0 | – | – | – | – | – | – | abgelehnt |
| USA | 35460 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| USCI | 22851 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| USD | 26655 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | -1.09 | 0.96 | 13.37 | 0 | – | – | – | – | – | – | abgelehnt |
| USDU | 14888 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| USFR | 10617 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 9 | 0.17 | 4.22 | 0.10 | 0 | – | – | – | – | – | – | abgelehnt |
| USMV | 20894 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 105 | 0.05 | 1.01 | 4.05 | 0 | – | – | – | – | – | – | abgelehnt |
| USO | 31199 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| USRT | 12193 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 57 | -2.29 | 0.66 | 3.11 | 0 | – | – | – | – | – | – | abgelehnt |
| UST | 26062 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 80 | -0.16 | 0.98 | 3.82 | 0 | – | – | – | – | – | – | abgelehnt |
| UTF | 34435 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 130 | 4.33 | 1.32 | 5.57 | 0 | – | – | – | – | – | – | abgelehnt |
| UTHR | 35651 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 151 | -0.09 | 1.00 | 6.44 | 0 | – | – | – | – | – | – | abgelehnt |
| UVE | 29153 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 151 | -13.15 | 0.57 | 16.42 | 0 | – | – | – | – | – | – | abgelehnt |
| UVV | 35588 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| UWM | 29623 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| UXI | 15671 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 18 | -4.11 | 0.34 | 4.95 | 0 | – | – | – | – | – | – | abgelehnt |
| V | 32870 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 121 | 4.12 | 1.25 | 4.42 | 0 | – | – | – | – | – | – | abgelehnt |
| VALE | 25794 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 97 | -5.21 | 0.74 | 11.30 | 0 | – | – | – | – | – | – | abgelehnt |
| VAW | 33873 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 140 | 4.09 | 1.26 | 5.42 | 0 | – | – | – | – | – | – | bestanden |
| VCLT | 23761 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VCR | 32917 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 205 | 0.06 | 1.00 | 5.79 | 0 | – | – | – | – | – | – | abgelehnt |
| VEA | 28898 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 132 | 0.70 | 1.04 | 6.48 | 0 | – | – | – | – | – | – | abgelehnt |
| VET | 18802 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 143 | 17.37 | 1.46 | 8.75 | 0 | – | – | – | – | – | – | abgelehnt |
| VEU | 29349 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 171 | 5.09 | 1.29 | 5.32 | 0 | – | – | – | – | – | – | abgelehnt |
| VFC | 35658 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 144 | -7.18 | 0.77 | 14.39 | 0 | – | – | – | – | – | – | abgelehnt |
| VGK | 32871 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 132 | -3.00 | 0.85 | 6.07 | 0 | – | – | – | – | – | – | abgelehnt |
| VGLT | 22449 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VGT | 33503 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 219 | 7.50 | 1.27 | 5.51 | 0 | – | – | – | – | – | – | abgelehnt |
| VICI | 10389 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 49 | 4.10 | 1.63 | 4.43 | 0 | – | – | – | – | – | – | abgelehnt |
| VIDI | 13674 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 38 | 2.69 | 1.58 | 2.86 | 0 | – | – | – | – | – | – | abgelehnt |
| VIOG | 17791 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VIOV | 17952 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VIST | 11739 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| VKTX | 14793 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 84 | 2.73 | 1.11 | 8.26 | 0 | – | – | – | – | – | – | abgelehnt |
| VLUE | 15717 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VMBS | 23272 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VMO | 34729 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VNM | 27230 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| VNQ | 33740 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 175 | -3.67 | 0.81 | 7.35 | 0 | – | – | – | – | – | – | abgelehnt |
| VNQI | 22871 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VO | 34197 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 186 | -4.35 | 0.80 | 8.87 | 0 | – | – | – | – | – | – | abgelehnt |
| VOE | 30150 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 91 | -1.95 | 0.79 | 4.13 | 0 | – | – | – | – | – | – | abgelehnt |
| VONE | 20663 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VOO | 23357 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 48 | -1.07 | 0.80 | 3.69 | 0 | – | – | – | – | – | – | abgelehnt |
| VOOG | 21992 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 89 | -1.37 | 0.87 | 4.81 | 0 | – | – | – | – | – | – | abgelehnt |
| VPL | 32669 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VREX | 12155 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 73 | -2.79 | 0.80 | 6.35 | 0 | – | – | – | – | – | – | abgelehnt |
| VRSK | 24996 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 93 | 3.24 | 1.23 | 6.38 | 0 | – | – | – | – | – | – | abgelehnt |
| VRTS | 28230 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VRTX | 35676 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VSGX | 9044 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 43 | -1.09 | 0.77 | 2.28 | 0 | – | – | – | – | – | – | abgelehnt |
| VSH | 35608 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 178 | 22.15 | 1.75 | 9.62 | 0 | – | – | – | – | – | – | bestanden |
| VST | 11674 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 33 | 4.22 | 1.78 | 2.40 | 0 | – | – | – | – | – | – | bestanden |
| VT | 27049 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VTC | 9787 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VTEB | 14532 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VTI | 35631 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VTWG | 18946 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 68 | 2.47 | 1.23 | 4.77 | 0 | – | – | – | – | – | – | abgelehnt |
| VTWO | 22492 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VUG | 34140 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 41 | -0.20 | 0.95 | 2.50 | 0 | – | – | – | – | – | – | abgelehnt |
| VUSE | 13030 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VVR | 35423 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| VWO | 33004 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 134 | -5.43 | 0.73 | 6.50 | 0 | – | – | – | – | – | – | abgelehnt |
| VXUS | 22515 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 99 | 6.60 | 1.56 | 3.74 | 0 | – | – | – | – | – | – | bestanden |
| WAT | 35616 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 198 | -4.19 | 0.85 | 9.11 | 0 | – | – | – | – | – | – | abgelehnt |
| WBIY | 8110 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 12 | 0.51 | 1.30 | 1.40 | 0 | – | – | – | – | – | – | abgelehnt |
| WCN | 35616 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 153 | -0.17 | 0.99 | 6.42 | 0 | – | – | – | – | – | – | abgelehnt |
| WD | 22711 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 164 | 11.72 | 1.36 | 9.64 | 0 | – | – | – | – | – | – | abgelehnt |
| WEC | 35643 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 164 | 6.93 | 1.38 | 4.75 | 0 | – | – | – | – | – | – | bestanden |
| WH | 20182 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 82 | 10.70 | 1.84 | 3.94 | 0 | – | – | – | – | – | – | bestanden |
| WHD | 10340 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 29 | -5.37 | 0.30 | 8.52 | 0 | – | – | – | – | – | – | abgelehnt |
| WHR | 35643 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 0 | 0.00 | – | 0.00 | 0 | – | – | – | – | – | – | abgelehnt |
| WING | 15018 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 78 | 8.19 | 1.49 | 8.67 | 0 | – | – | – | – | – | – | bestanden |
| WIT | 35564 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| WIW | 34535 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| WM | 34171 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 84 | -0.84 | 0.89 | 3.40 | 0 | – | – | – | – | – | – | abgelehnt |
| WMT | 35713 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 141 | 0.59 | 1.04 | 4.44 | 0 | – | – | – | – | – | – | abgelehnt |
| WOOF | 29777 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| WRB | 27571 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 96 | 0.88 | 1.07 | 4.01 | 0 | – | – | – | – | – | – | abgelehnt |
| WTI | 33156 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 177 | 12.01 | 1.19 | 17.22 | 0 | – | – | – | – | – | – | abgelehnt |
| WTMF | 9223 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| WTTR | 11741 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 38 | 1.89 | 1.18 | 7.90 | 0 | – | – | – | – | – | – | abgelehnt |
| WTW | 30820 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 139 | -4.60 | 0.85 | 10.75 | 0 | – | – | – | – | – | – | abgelehnt |
| XAR | 17885 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| XEL | 35661 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 172 | 1.63 | 1.09 | 4.61 | 0 | – | – | – | – | – | – | abgelehnt |
| XHR | 15630 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| XIDE | 16044 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 75 | -4.01 | 0.88 | 17.35 | 0 | – | – | – | – | – | – | abgelehnt |
| XLC | 9705 | abstand_atr=1.0, lookback=20, stop_puffer_pct=0.001 | 85 | 2.02 | 1.24 | 2.05 | 0 | – | – | – | – | – | – | bestanden |
| XLG | 31700 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| XLP | 35649 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 93 | -1.09 | 0.85 | 3.26 | 0 | – | – | – | – | – | – | abgelehnt |
| XMPT | 17578 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| XNCR | 17641 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 96 | -7.59 | 0.57 | 8.23 | 0 | – | – | – | – | – | – | abgelehnt |
| XNTK | 10011 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 20 | -2.35 | 0.52 | 4.07 | 0 | – | – | – | – | – | – | abgelehnt |
| XOP | 30464 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 157 | 6.91 | 1.21 | 8.39 | 0 | – | – | – | – | – | – | bestanden |
| XSD | 29249 | abstand_atr=1.0, lookback=40, stop_puffer_pct=0.001 | 147 | 5.27 | 1.23 | 4.78 | 0 | – | – | – | – | – | – | bestanden |
| XSLV | 18054 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 76 | -2.44 | 0.68 | 5.33 | 0 | – | – | – | – | – | – | abgelehnt |
| XSOE | 11502 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 53 | 1.87 | 1.31 | 1.98 | 0 | – | – | – | – | – | – | abgelehnt |
| YCL | 10562 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| YOLO | 8195 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |
| YPF | 32904 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 74 | 5.35 | 1.28 | 5.19 | 0 | – | – | – | – | – | – | abgelehnt |
| YUM | 35675 | abstand_atr=1.0, lookback=55, stop_puffer_pct=0.001 | 96 | 2.72 | 1.27 | 2.78 | 0 | – | – | – | – | – | – | bestanden |
| ZG | 14706 | – | 0 | – | – | – | 0 | – | – | – | – | – | – | abgelehnt |

«K&H %» ist die rohe Marktrendite mit 100 % Kapital. «K&H nur Deckel %» skaliert sie mit dem Positionsdeckel, «K&H gedeckelt %» zusätzlich mit der Zeit im Markt. Der Abstand der beiden zeigt, wie viel ein Vorsprung aus weniger Exposure und wie viel aus Marktzeit kommt. Nur bei negativer Marktrendite kann ein Kandidat die reine Deckel-Referenz schlagen und die gedeckelte verfehlen; dann kommt der Vorsprung aus der Marktzeit. Das Richter-Gate nutzt weiter die rohe Zahl.


## Kostentest

Dieselben Walk-Forward-Testfenster mit 1×, 2×, 4× und 8× Kosten; der Holdout bleibt versiegelt. Die Parameter stammen aus der Wahl zu Ist-Kosten.

| Symbol | Faktor | WF Trades | WF Netto % | WF PF | Holdout Trades | Holdout Netto % | Holdout PF |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 1× | 64 | -5.48 | 0.51 | 0 | – | – |
| A | 2× | 64 | -6.13 | 0.48 | 0 | – | – |
| A | 4× | 64 | -7.42 | 0.42 | 0 | – | – |
| A | 8× | 64 | -9.99 | 0.34 | 0 | – | – |
| AA | 1× | 163 | -5.32 | 0.88 | 0 | – | – |
| AA | 2× | 163 | -7.84 | 0.83 | 0 | – | – |
| AA | 4× | 163 | -12.80 | 0.74 | 0 | – | – |
| AA | 8× | 163 | -22.50 | 0.61 | 0 | – | – |
| ABM | 1× | 151 | 12.64 | 1.47 | 0 | – | – |
| ABM | 2× | 152 | 10.55 | 1.37 | 0 | – | – |
| ABM | 4× | 153 | 6.38 | 1.20 | 0 | – | – |
| ABM | 8× | 154 | -1.94 | 0.95 | 0 | – | – |
| ABT | 1× | 85 | 0.63 | 1.06 | 0 | – | – |
| ABT | 2× | 85 | -0.22 | 0.98 | 0 | – | – |
| ABT | 4× | 85 | -1.91 | 0.84 | 0 | – | – |
| ABT | 8× | 85 | -5.25 | 0.65 | 0 | – | – |
| ACHC | 1× | 71 | 2.21 | 1.20 | 0 | – | – |
| ACHC | 2× | 71 | 1.40 | 1.12 | 0 | – | – |
| ACHC | 4× | 71 | -0.22 | 0.98 | 0 | – | – |
| ACHC | 8× | 71 | -3.44 | 0.78 | 0 | – | – |
| ACLS | 1× | 145 | -12.67 | 0.66 | 0 | – | – |
| ACLS | 2× | 145 | -14.77 | 0.62 | 0 | – | – |
| ACLS | 4× | 145 | -18.84 | 0.56 | 0 | – | – |
| ACLS | 8× | 145 | -26.94 | 0.46 | 0 | – | – |
| ADBE | 1× | 203 | -3.25 | 0.90 | 0 | – | – |
| ADBE | 2× | 203 | -5.21 | 0.85 | 0 | – | – |
| ADBE | 4× | 203 | -9.19 | 0.76 | 0 | – | – |
| ADBE | 8× | 203 | -17.08 | 0.61 | 0 | – | – |
| ADI | 1× | 133 | -0.83 | 0.96 | 0 | – | – |
| ADI | 2× | 134 | -2.16 | 0.91 | 0 | – | – |
| ADI | 4× | 134 | -4.83 | 0.82 | 0 | – | – |
| ADI | 8× | 134 | -10.13 | 0.68 | 0 | – | – |
| ADMA | 1× | 57 | -18.12 | 0.21 | 0 | – | – |
| ADMA | 2× | 57 | -23.44 | 0.16 | 0 | – | – |
| ADMA | 4× | 57 | -33.78 | 0.10 | 0 | – | – |
| ADMA | 8× | 57 | -53.27 | 0.05 | 0 | – | – |
| ADNT | 1× | 52 | 1.68 | 1.14 | 0 | – | – |
| ADNT | 2× | 52 | 0.98 | 1.08 | 0 | – | – |
| ADNT | 4× | 52 | -0.42 | 0.97 | 0 | – | – |
| ADNT | 8× | 52 | -3.22 | 0.80 | 0 | – | – |
| ADUS | 1× | 102 | -3.98 | 0.78 | 0 | – | – |
| ADUS | 2× | 103 | -5.04 | 0.74 | 0 | – | – |
| ADUS | 4× | 104 | -7.18 | 0.66 | 0 | – | – |
| ADUS | 8× | 106 | -11.55 | 0.53 | 0 | – | – |
| ADX | 1× | 57 | -1.12 | 0.83 | 0 | – | – |
| ADX | 2× | 57 | -2.25 | 0.69 | 0 | – | – |
| ADX | 4× | 57 | -4.51 | 0.51 | 0 | – | – |
| ADX | 8× | 58 | -9.09 | 0.31 | 0 | – | – |
| AEE | 1× | 188 | 1.81 | 1.09 | 0 | – | – |
| AEE | 2× | 188 | -0.18 | 0.99 | 0 | – | – |
| AEE | 4× | 188 | -4.16 | 0.84 | 0 | – | – |
| AEE | 8× | 188 | -12.02 | 0.62 | 0 | – | – |
| AEM | 1× | 273 | -7.86 | 0.82 | 0 | – | – |
| AEM | 2× | 273 | -11.08 | 0.75 | 0 | – | – |
| AEM | 4× | 273 | -17.46 | 0.65 | 0 | – | – |
| AEM | 8× | 274 | -30.05 | 0.50 | 0 | – | – |
| AEO | 1× | 37 | 0.82 | 1.11 | 0 | – | – |
| AEO | 2× | 37 | 0.02 | 1.00 | 0 | – | – |
| AEO | 4× | 37 | -1.57 | 0.83 | 0 | – | – |
| AEO | 8× | 37 | -4.68 | 0.61 | 0 | – | – |
| AEP | 1× | 174 | -5.74 | 0.71 | 0 | – | – |
| AEP | 2× | 174 | -7.53 | 0.65 | 0 | – | – |
| AEP | 4× | 174 | -11.10 | 0.54 | 0 | – | – |
| AEP | 8× | 174 | -18.12 | 0.40 | 0 | – | – |
| AFG | 1× | 112 | 1.56 | 1.10 | 0 | – | – |
| AFG | 2× | 112 | 0.42 | 1.03 | 0 | – | – |
| AFG | 4× | 112 | -1.86 | 0.90 | 0 | – | – |
| AFG | 8× | 112 | -6.35 | 0.72 | 0 | – | – |
| AFL | 1× | 261 | 0.49 | 1.02 | 0 | – | – |
| AFL | 2× | 262 | -2.64 | 0.92 | 0 | – | – |
| AFL | 4× | 262 | -8.80 | 0.77 | 0 | – | – |
| AFL | 8× | 264 | -21.09 | 0.55 | 0 | – | – |
| AGEN | 1× | 209 | -21.24 | 0.70 | 0 | – | – |
| AGEN | 2× | 209 | -23.67 | 0.67 | 0 | – | – |
| AGEN | 4× | 209 | -28.43 | 0.63 | 0 | – | – |
| AGEN | 8× | 209 | -37.83 | 0.55 | 0 | – | – |
| AGL | 1× | 129 | -2.12 | 0.93 | 0 | – | – |
| AGL | 2× | 129 | -4.28 | 0.87 | 0 | – | – |
| AGL | 4× | 129 | -8.55 | 0.77 | 0 | – | – |
| AGL | 8× | 129 | -16.96 | 0.61 | 0 | – | – |
| AGX | 1× | 188 | -2.86 | 0.90 | 0 | – | – |
| AGX | 2× | 188 | -5.27 | 0.83 | 0 | – | – |
| AGX | 4× | 189 | -10.12 | 0.71 | 0 | – | – |
| AGX | 8× | 189 | -19.60 | 0.54 | 0 | – | – |
| AIA | 1× | 107 | -1.89 | 0.89 | 0 | – | – |
| AIA | 2× | 107 | -3.08 | 0.83 | 0 | – | – |
| AIA | 4× | 107 | -5.41 | 0.74 | 0 | – | – |
| AIA | 8× | 108 | -10.11 | 0.59 | 0 | – | – |
| AIQ | 1× | 93 | 4.86 | 1.33 | 0 | – | – |
| AIQ | 2× | 93 | 3.16 | 1.20 | 0 | – | – |
| AIQ | 4× | 94 | -0.29 | 0.98 | 0 | – | – |
| AIQ | 8× | 100 | -7.86 | 0.68 | 0 | – | – |
| AIR | 1× | 106 | 8.61 | 1.41 | 0 | – | – |
| AIR | 2× | 106 | 7.23 | 1.33 | 0 | – | – |
| AIR | 4× | 106 | 4.45 | 1.18 | 0 | – | – |
| AIR | 8× | 107 | -1.13 | 0.96 | 0 | – | – |
| AIT | 1× | 127 | 11.28 | 1.55 | 0 | – | – |
| AIT | 2× | 127 | 9.88 | 1.45 | 0 | – | – |
| AIT | 4× | 128 | 7.04 | 1.29 | 0 | – | – |
| AIT | 8× | 128 | 1.44 | 1.05 | 0 | – | – |
| ALC | 1× | 92 | 9.05 | 1.81 | 0 | – | – |
| ALC | 2× | 93 | 8.03 | 1.67 | 0 | – | – |
| ALC | 4× | 93 | 6.01 | 1.44 | 0 | – | – |
| ALC | 8× | 93 | 1.97 | 1.12 | 0 | – | – |
| ALG | 1× | 178 | -6.97 | 0.76 | 0 | – | – |
| ALG | 2× | 179 | -8.75 | 0.71 | 0 | – | – |
| ALG | 4× | 180 | -12.28 | 0.63 | 0 | – | – |
| ALG | 8× | 183 | -19.47 | 0.51 | 0 | – | – |
| ALGT | 1× | 116 | 18.91 | 1.77 | 0 | – | – |
| ALGT | 2× | 116 | 17.68 | 1.69 | 0 | – | – |
| ALGT | 4× | 117 | 15.18 | 1.55 | 0 | – | – |
| ALGT | 8× | 117 | 10.30 | 1.33 | 0 | – | – |
| ALK | 1× | 176 | 8.10 | 1.24 | 0 | – | – |
| ALK | 2× | 176 | 5.98 | 1.17 | 0 | – | – |
| ALK | 4× | 176 | 1.77 | 1.04 | 0 | – | – |
| ALK | 8× | 176 | -6.52 | 0.86 | 0 | – | – |
| ALT | 1× | 106 | 38.46 | 1.83 | 0 | – | – |
| ALT | 2× | 106 | 34.04 | 1.68 | 0 | – | – |
| ALT | 4× | 106 | 25.33 | 1.44 | 0 | – | – |
| ALT | 8× | 107 | 8.12 | 1.11 | 0 | – | – |
| AM | 1× | 246 | -14.75 | 0.75 | 0 | – | – |
| AM | 2× | 246 | -21.81 | 0.66 | 0 | – | – |
| AM | 4× | 249 | -35.90 | 0.53 | 0 | – | – |
| AM | 8× | 249 | -62.34 | 0.35 | 0 | – | – |
| AMC | 1× | 134 | 28.11 | 1.48 | 0 | – | – |
| AMC | 2× | 134 | 24.02 | 1.39 | 0 | – | – |
| AMC | 4× | 134 | 15.93 | 1.24 | 0 | – | – |
| AMC | 8× | 134 | 0.32 | 1.00 | 0 | – | – |
| AMCR | 1× | 63 | -2.13 | 0.79 | 0 | – | – |
| AMCR | 2× | 63 | -3.79 | 0.67 | 0 | – | – |
| AMCR | 4× | 64 | -7.20 | 0.50 | 0 | – | – |
| AMCR | 8× | 64 | -13.83 | 0.32 | 0 | – | – |
| AME | 1× | 132 | 9.66 | 1.55 | 0 | – | – |
| AME | 2× | 132 | 8.27 | 1.44 | 0 | – | – |
| AME | 4× | 132 | 5.55 | 1.26 | 0 | – | – |
| AME | 8× | 133 | 0.05 | 1.00 | 0 | – | – |
| AMG | 1× | 250 | 1.73 | 1.04 | 0 | – | – |
| AMG | 2× | 250 | -0.81 | 0.98 | 0 | – | – |
| AMG | 4× | 251 | -5.94 | 0.87 | 0 | – | – |
| AMG | 8× | 251 | -16.03 | 0.71 | 0 | – | – |
| AMH | 1× | 85 | 8.56 | 1.76 | 0 | – | – |
| AMH | 2× | 85 | 7.37 | 1.61 | 0 | – | – |
| AMH | 4× | 85 | 5.00 | 1.36 | 0 | – | – |
| AMH | 8× | 85 | 0.30 | 1.02 | 0 | – | – |
| AMID | 1× | 58 | -8.67 | 0.50 | 0 | – | – |
| AMID | 2× | 58 | -10.66 | 0.44 | 0 | – | – |
| AMID | 4× | 58 | -14.59 | 0.35 | 0 | – | – |
| AMID | 8× | 58 | -22.33 | 0.24 | 0 | – | – |
| AMKR | 1× | 138 | -5.81 | 0.84 | 0 | – | – |
| AMKR | 2× | 138 | -9.05 | 0.76 | 0 | – | – |
| AMKR | 4× | 138 | -15.45 | 0.65 | 0 | – | – |
| AMKR | 8× | 138 | -27.97 | 0.49 | 0 | – | – |
| AMP | 1× | 163 | 7.00 | 1.28 | 0 | – | – |
| AMP | 2× | 163 | 5.37 | 1.21 | 0 | – | – |
| AMP | 4× | 163 | 2.08 | 1.07 | 0 | – | – |
| AMP | 8× | 164 | -4.45 | 0.87 | 0 | – | – |
| AMRC | 1× | 107 | 18.54 | 1.71 | 0 | – | – |
| AMRC | 2× | 107 | 17.12 | 1.63 | 0 | – | – |
| AMRC | 4× | 107 | 14.31 | 1.49 | 0 | – | – |
| AMRC | 8× | 108 | 8.65 | 1.26 | 0 | – | – |
| AOA | 1× | 47 | -1.51 | 0.64 | 0 | – | – |
| AOA | 2× | 47 | -2.02 | 0.56 | 0 | – | – |
| AOA | 4× | 47 | -3.05 | 0.44 | 0 | – | – |
| AOA | 8× | 49 | -5.26 | 0.30 | 0 | – | – |
| AON | 1× | 117 | -2.34 | 0.87 | 0 | – | – |
| AON | 2× | 119 | -3.54 | 0.82 | 0 | – | – |
| AON | 4× | 119 | -5.88 | 0.72 | 0 | – | – |
| AON | 8× | 119 | -10.53 | 0.58 | 0 | – | – |
| AOS | 1× | 94 | -2.90 | 0.79 | 0 | – | – |
| AOS | 2× | 95 | -3.98 | 0.73 | 0 | – | – |
| AOS | 4× | 96 | -6.12 | 0.63 | 0 | – | – |
| AOS | 8× | 96 | -10.32 | 0.49 | 0 | – | – |
| APD | 1× | 137 | 11.86 | 1.67 | 0 | – | – |
| APD | 2× | 137 | 10.45 | 1.56 | 0 | – | – |
| APD | 4× | 137 | 7.67 | 1.37 | 0 | – | – |
| APD | 8× | 137 | 2.18 | 1.09 | 0 | – | – |
| APH | 1× | 176 | 12.47 | 1.51 | 0 | – | – |
| APH | 2× | 176 | 9.73 | 1.37 | 0 | – | – |
| APH | 4× | 176 | 4.33 | 1.14 | 0 | – | – |
| APH | 8× | 176 | -6.30 | 0.84 | 0 | – | – |
| APLE | 1× | 67 | 3.91 | 1.33 | 0 | – | – |
| APLE | 2× | 67 | 2.50 | 1.19 | 0 | – | – |
| APLE | 4× | 67 | -0.31 | 0.98 | 0 | – | – |
| APLE | 8× | 68 | -6.01 | 0.69 | 0 | – | – |
| APPF | 1× | 76 | 6.79 | 1.43 | 0 | – | – |
| APPF | 2× | 76 | 6.05 | 1.37 | 0 | – | – |
| APPF | 4× | 76 | 4.49 | 1.26 | 0 | – | – |
| APPF | 8× | 77 | 1.35 | 1.07 | 0 | – | – |
| ARCC | 1× | 78 | -1.33 | 0.91 | 0 | – | – |
| ARCC | 2× | 78 | -2.83 | 0.82 | 0 | – | – |
| ARCC | 4× | 78 | -5.80 | 0.69 | 0 | – | – |
| ARCC | 8× | 78 | -11.65 | 0.50 | 0 | – | – |
| ARCT | 1× | 73 | -13.20 | 0.58 | 0 | – | – |
| ARCT | 2× | 73 | -14.46 | 0.56 | 0 | – | – |
| ARCT | 4× | 73 | -16.94 | 0.52 | 0 | – | – |
| ARCT | 8× | 73 | -21.88 | 0.44 | 0 | – | – |
| ARE | 1× | 141 | 4.41 | 1.22 | 0 | – | – |
| ARE | 2× | 141 | 2.98 | 1.14 | 0 | – | – |
| ARE | 4× | 141 | 0.15 | 1.01 | 0 | – | – |
| ARE | 8× | 141 | -5.53 | 0.80 | 0 | – | – |
| ARLO | 1× | 47 | -0.69 | 0.95 | 0 | – | – |
| ARLO | 2× | 47 | -2.69 | 0.82 | 0 | – | – |
| ARLO | 4× | 47 | -6.67 | 0.64 | 0 | – | – |
| ARLO | 8× | 47 | -14.50 | 0.42 | 0 | – | – |
| ARRY | 1× | 124 | -9.08 | 0.79 | 0 | – | – |
| ARRY | 2× | 124 | -11.95 | 0.74 | 0 | – | – |
| ARRY | 4× | 124 | -17.60 | 0.65 | 0 | – | – |
| ARRY | 8× | 124 | -28.52 | 0.52 | 0 | – | – |
| ASPN | 1× | 77 | -4.75 | 0.81 | 0 | – | – |
| ASPN | 2× | 77 | -6.58 | 0.75 | 0 | – | – |
| ASPN | 4× | 77 | -10.22 | 0.66 | 0 | – | – |
| ASPN | 8× | 77 | -17.39 | 0.52 | 0 | – | – |
| ASTE | 1× | 153 | 5.09 | 1.14 | 0 | – | – |
| ASTE | 2× | 153 | 3.17 | 1.08 | 0 | – | – |
| ASTE | 4× | 153 | -0.64 | 0.98 | 0 | – | – |
| ASTE | 8× | 153 | -8.16 | 0.83 | 0 | – | – |
| ATO | 1× | 152 | 6.50 | 1.37 | 0 | – | – |
| ATO | 2× | 152 | 4.94 | 1.26 | 0 | – | – |
| ATO | 4× | 152 | 1.88 | 1.09 | 0 | – | – |
| ATO | 8× | 152 | -4.22 | 0.84 | 0 | – | – |
| AVA | 1× | 90 | -1.19 | 0.90 | 0 | – | – |
| AVA | 2× | 90 | -2.35 | 0.82 | 0 | – | – |
| AVA | 4× | 90 | -4.63 | 0.69 | 0 | – | – |
| AVA | 8× | 90 | -9.15 | 0.51 | 0 | – | – |
| AVD | 1× | 108 | -10.02 | 0.54 | 0 | – | – |
| AVD | 2× | 108 | -12.23 | 0.49 | 0 | – | – |
| AVD | 4× | 108 | -16.59 | 0.40 | 0 | – | – |
| AVD | 8× | 108 | -25.10 | 0.29 | 0 | – | – |
| AVGO | 1× | 93 | -2.59 | 0.83 | 0 | – | – |
| AVGO | 2× | 93 | -3.76 | 0.76 | 0 | – | – |
| AVGO | 4× | 93 | -6.10 | 0.66 | 0 | – | – |
| AVGO | 8× | 93 | -10.73 | 0.51 | 0 | – | – |
| AVT | 1× | 171 | 2.27 | 1.08 | 0 | – | – |
| AVT | 2× | 171 | 0.02 | 1.00 | 0 | – | – |
| AVT | 4× | 171 | -4.43 | 0.87 | 0 | – | – |
| AVT | 8× | 171 | -13.22 | 0.69 | 0 | – | – |
| AVTR | 1× | 84 | 17.72 | 2.14 | 0 | – | – |
| AVTR | 2× | 85 | 16.31 | 1.98 | 0 | – | – |
| AVTR | 4× | 85 | 13.53 | 1.72 | 0 | – | – |
| AVTR | 8× | 85 | 8.05 | 1.35 | 0 | – | – |
| AVXL | 1× | 95 | -6.29 | 0.77 | 0 | – | – |
| AVXL | 2× | 95 | -9.00 | 0.70 | 0 | – | – |
| AVXL | 4× | 95 | -14.40 | 0.58 | 0 | – | – |
| AVXL | 8× | 95 | -24.97 | 0.44 | 0 | – | – |
| AWI | 1× | 129 | 11.15 | 1.58 | 0 | – | – |
| AWI | 2× | 129 | 9.76 | 1.48 | 0 | – | – |
| AWI | 4× | 129 | 6.98 | 1.31 | 0 | – | – |
| AWI | 8× | 129 | 1.50 | 1.06 | 0 | – | – |
| AWR | 1× | 152 | -3.02 | 0.84 | 0 | – | – |
| AWR | 2× | 152 | -4.62 | 0.78 | 0 | – | – |
| AWR | 4× | 153 | -7.83 | 0.67 | 0 | – | – |
| AWR | 8× | 153 | -14.12 | 0.51 | 0 | – | – |
| AXON | 1× | 42 | 3.69 | 1.45 | 0 | – | – |
| AXON | 2× | 42 | 3.27 | 1.38 | 0 | – | – |
| AXON | 4× | 42 | 2.43 | 1.26 | 0 | – | – |
| AXON | 8× | 43 | 0.71 | 1.07 | 0 | – | – |
| AXS | 1× | 79 | 5.09 | 1.49 | 0 | – | – |
| AXS | 2× | 79 | 4.15 | 1.37 | 0 | – | – |
| AXS | 4× | 79 | 2.27 | 1.18 | 0 | – | – |
| AXS | 8× | 79 | -1.44 | 0.91 | 0 | – | – |
| AXTA | 1× | 69 | 6.09 | 1.55 | 0 | – | – |
| AXTA | 2× | 69 | 5.02 | 1.42 | 0 | – | – |
| AXTA | 4× | 69 | 2.88 | 1.21 | 0 | – | – |
| AXTA | 8× | 69 | -1.35 | 0.92 | 0 | – | – |
| AZN | 1× | 21 | 1.69 | 1.86 | 0 | – | – |
| AZN | 2× | 21 | 1.45 | 1.67 | 0 | – | – |
| AZN | 4× | 21 | 0.99 | 1.39 | 0 | – | – |
| AZN | 8× | 21 | 0.06 | 1.02 | 0 | – | – |
| AZZ | 1× | 179 | 9.18 | 1.35 | 0 | – | – |
| AZZ | 2× | 179 | 6.89 | 1.24 | 0 | – | – |
| AZZ | 4× | 180 | 2.29 | 1.07 | 0 | – | – |
| AZZ | 8× | 180 | -6.70 | 0.83 | 0 | – | – |
| BABA | 1× | 89 | -0.03 | 1.00 | 0 | – | – |
| BABA | 2× | 89 | -0.92 | 0.96 | 0 | – | – |
| BABA | 4× | 90 | -2.78 | 0.88 | 0 | – | – |
| BABA | 8× | 91 | -6.58 | 0.75 | 0 | – | – |
| BAK | 1× | 83 | 2.07 | 1.11 | 0 | – | – |
| BAK | 2× | 83 | -0.16 | 0.99 | 0 | – | – |
| BAK | 4× | 83 | -4.54 | 0.81 | 0 | – | – |
| BAK | 8× | 83 | -12.99 | 0.58 | 0 | – | – |
| BAP | 1× | 158 | 7.29 | 1.30 | 0 | – | – |
| BAP | 2× | 158 | 5.74 | 1.23 | 0 | – | – |
| BAP | 4× | 158 | 2.53 | 1.09 | 0 | – | – |
| BAP | 8× | 158 | -3.74 | 0.89 | 0 | – | – |
| BBCA | 1× | 42 | -1.50 | 0.61 | 0 | – | – |
| BBCA | 2× | 42 | -1.98 | 0.54 | 0 | – | – |
| BBCA | 4× | 42 | -2.93 | 0.44 | 0 | – | – |
| BBCA | 8× | 43 | -4.92 | 0.30 | 0 | – | – |
| BBH | 1× | 127 | -4.59 | 0.74 | 0 | – | – |
| BBH | 2× | 127 | -5.84 | 0.68 | 0 | – | – |
| BBH | 4× | 129 | -8.41 | 0.59 | 0 | – | – |
| BBH | 8× | 131 | -13.61 | 0.45 | 0 | – | – |
| BBJP | 1× | 41 | 0.62 | 1.19 | 0 | – | – |
| BBJP | 2× | 41 | 0.12 | 1.03 | 0 | – | – |
| BBJP | 4× | 41 | -0.89 | 0.81 | 0 | – | – |
| BBJP | 8× | 41 | -2.89 | 0.55 | 0 | – | – |
| BBSI | 1× | 135 | 7.80 | 1.30 | 0 | – | – |
| BBSI | 2× | 135 | 5.15 | 1.18 | 0 | – | – |
| BBSI | 4× | 137 | -0.25 | 0.99 | 0 | – | – |
| BBSI | 8× | 138 | -10.85 | 0.74 | 0 | – | – |
| BC | 1× | 181 | 10.99 | 1.36 | 0 | – | – |
| BC | 2× | 181 | 8.94 | 1.28 | 0 | – | – |
| BC | 4× | 181 | 4.86 | 1.14 | 0 | – | – |
| BC | 8× | 181 | -3.18 | 0.92 | 0 | – | – |
| BCH | 1× | 52 | -1.60 | 0.77 | 0 | – | – |
| BCH | 2× | 52 | -2.46 | 0.67 | 0 | – | – |
| BCH | 4× | 52 | -4.16 | 0.53 | 0 | – | – |
| BCH | 8× | 52 | -7.50 | 0.36 | 0 | – | – |
| BCRX | 1× | 131 | -0.76 | 0.99 | 0 | – | – |
| BCRX | 2× | 131 | -6.75 | 0.88 | 0 | – | – |
| BCRX | 4× | 131 | -18.43 | 0.72 | 0 | – | – |
| BCRX | 8× | 131 | -40.66 | 0.51 | 0 | – | – |
| BDX | 1× | 144 | -3.90 | 0.80 | 0 | – | – |
| BDX | 2× | 144 | -5.34 | 0.74 | 0 | – | – |
| BDX | 4× | 144 | -8.13 | 0.65 | 0 | – | – |
| BDX | 8× | 144 | -13.76 | 0.51 | 0 | – | – |
| BG | 1× | 128 | -3.93 | 0.83 | 0 | – | – |
| BG | 2× | 128 | -5.29 | 0.78 | 0 | – | – |
| BG | 4× | 128 | -8.05 | 0.70 | 0 | – | – |
| BG | 8× | 129 | -13.54 | 0.57 | 0 | – | – |
| BGS | 1× | 0 | 0.00 | – | 0 | – | – |
| BGS | 2× | 0 | 0.00 | – | 0 | – | – |
| BGS | 4× | 0 | 0.00 | – | 0 | – | – |
| BGS | 8× | 0 | 0.00 | – | 0 | – | – |
| BHC | 1× | 48 | 2.02 | 1.18 | 0 | – | – |
| BHC | 2× | 48 | 0.36 | 1.03 | 0 | – | – |
| BHC | 4× | 48 | -2.96 | 0.81 | 0 | – | – |
| BHC | 8× | 48 | -9.52 | 0.56 | 0 | – | – |
| BIIB | 1× | 74 | -1.95 | 0.79 | 0 | – | – |
| BIIB | 2× | 74 | -2.66 | 0.73 | 0 | – | – |
| BIIB | 4× | 74 | -4.13 | 0.63 | 0 | – | – |
| BIIB | 8× | 74 | -6.97 | 0.50 | 0 | – | – |
| BIL | 1× | 31 | 0.08 | 1.30 | 0 | – | – |
| BIL | 2× | 31 | -0.23 | 0.51 | 0 | – | – |
| BIL | 4× | 31 | -0.86 | 0.09 | 0 | – | – |
| BIL | 8× | 31 | -2.12 | 0.00 | 0 | – | – |
| BIS | 1× | 27 | 5.75 | 1.98 | 0 | – | – |
| BIS | 2× | 27 | 5.26 | 1.85 | 0 | – | – |
| BIS | 4× | 28 | 4.20 | 1.61 | 0 | – | – |
| BIS | 8× | 28 | 2.18 | 1.26 | 0 | – | – |
| BKR | 1× | 169 | -12.12 | 0.66 | 0 | – | – |
| BKR | 2× | 169 | -14.89 | 0.60 | 0 | – | – |
| BKR | 4× | 169 | -20.37 | 0.52 | 0 | – | – |
| BKR | 8× | 169 | -31.14 | 0.39 | 0 | – | – |
| BLES | 1× | 22 | -0.35 | 0.85 | 0 | – | – |
| BLES | 2× | 22 | -0.66 | 0.74 | 0 | – | – |
| BLES | 4× | 22 | -1.28 | 0.59 | 0 | – | – |
| BLES | 8× | 22 | -2.53 | 0.39 | 0 | – | – |
| BLNK | 1× | 70 | 4.47 | 1.20 | 0 | – | – |
| BLNK | 2× | 70 | 1.85 | 1.07 | 0 | – | – |
| BLNK | 4× | 70 | -3.33 | 0.89 | 0 | – | – |
| BLNK | 8× | 70 | -13.47 | 0.65 | 0 | – | – |
| BMRN | 1× | 269 | -0.63 | 0.98 | 0 | – | – |
| BMRN | 2× | 269 | -3.38 | 0.92 | 0 | – | – |
| BMRN | 4× | 269 | -8.84 | 0.80 | 0 | – | – |
| BMRN | 8× | 269 | -19.59 | 0.63 | 0 | – | – |
| BMY | 1× | 198 | 0.57 | 1.02 | 0 | – | – |
| BMY | 2× | 198 | -1.67 | 0.93 | 0 | – | – |
| BMY | 4× | 198 | -6.11 | 0.79 | 0 | – | – |
| BMY | 8× | 198 | -14.89 | 0.60 | 0 | – | – |
| BNO | 1× | 27 | -10.53 | 0.12 | 0 | – | – |
| BNO | 2× | 27 | -11.19 | 0.11 | 0 | – | – |
| BNO | 4× | 28 | -12.58 | 0.10 | 0 | – | – |
| BNO | 8× | 28 | -15.23 | 0.08 | 0 | – | – |
| BOX | 1× | 69 | -2.20 | 0.81 | 0 | – | – |
| BOX | 2× | 69 | -3.25 | 0.75 | 0 | – | – |
| BOX | 4× | 69 | -5.33 | 0.63 | 0 | – | – |
| BOX | 8× | 69 | -9.47 | 0.48 | 0 | – | – |
| BRX | 1× | 66 | 9.47 | 2.08 | 0 | – | – |
| BRX | 2× | 66 | 8.31 | 1.86 | 0 | – | – |
| BRX | 4× | 66 | 5.99 | 1.52 | 0 | – | – |
| BRX | 8× | 66 | 1.39 | 1.09 | 0 | – | – |
| BTI | 1× | 198 | -8.43 | 0.74 | 0 | – | – |
| BTI | 2× | 198 | -10.98 | 0.68 | 0 | – | – |
| BTI | 4× | 198 | -16.04 | 0.59 | 0 | – | – |
| BTI | 8× | 198 | -25.98 | 0.44 | 0 | – | – |
| BTM | 1× | 78 | -5.03 | 0.76 | 0 | – | – |
| BTM | 2× | 78 | -7.45 | 0.68 | 0 | – | – |
| BTM | 4× | 78 | -12.22 | 0.56 | 0 | – | – |
| BTM | 8× | 79 | -21.62 | 0.39 | 0 | – | – |
| BTO | 1× | 161 | -4.16 | 0.86 | 0 | – | – |
| BTO | 2× | 161 | -6.45 | 0.79 | 0 | – | – |
| BTO | 4× | 163 | -11.12 | 0.68 | 0 | – | – |
| BTO | 8× | 164 | -20.29 | 0.52 | 0 | – | – |
| BTU | 1× | 144 | 34.15 | 1.65 | 0 | – | – |
| BTU | 2× | 144 | 28.35 | 1.50 | 0 | – | – |
| BTU | 4× | 144 | 17.07 | 1.26 | 0 | – | – |
| BTU | 8× | 144 | -4.29 | 0.95 | 0 | – | – |
| BUFF | 1× | 13 | 0.10 | 1.19 | 0 | – | – |
| BUFF | 2× | 13 | -0.07 | 0.90 | 0 | – | – |
| BUFF | 4× | 13 | -0.41 | 0.58 | 0 | – | – |
| BUFF | 8× | 13 | -1.10 | 0.29 | 0 | – | – |
| BVN | 1× | 149 | -3.96 | 0.89 | 0 | – | – |
| BVN | 2× | 150 | -7.99 | 0.80 | 0 | – | – |
| BVN | 4× | 150 | -15.88 | 0.66 | 0 | – | – |
| BVN | 8× | 150 | -31.12 | 0.48 | 0 | – | – |
| BW | 1× | 86 | -10.00 | 0.66 | 0 | – | – |
| BW | 2× | 86 | -13.75 | 0.58 | 0 | – | – |
| BW | 4× | 86 | -21.09 | 0.47 | 0 | – | – |
| BW | 8× | 86 | -35.12 | 0.33 | 0 | – | – |
| BX | 1× | 89 | 5.20 | 1.23 | 0 | – | – |
| BX | 2× | 89 | 4.25 | 1.18 | 0 | – | – |
| BX | 4× | 89 | 2.38 | 1.10 | 0 | – | – |
| BX | 8× | 89 | -1.36 | 0.95 | 0 | – | – |
| BZ | 1× | 87 | 43.84 | 2.50 | 0 | – | – |
| BZ | 2× | 87 | 41.98 | 2.37 | 0 | – | – |
| BZ | 4× | 87 | 38.22 | 2.15 | 0 | – | – |
| BZ | 8× | 87 | 30.86 | 1.80 | 0 | – | – |
| CACC | 1× | 122 | -7.34 | 0.78 | 0 | – | – |
| CACC | 2× | 122 | -8.55 | 0.75 | 0 | – | – |
| CACC | 4× | 122 | -11.00 | 0.70 | 0 | – | – |
| CACC | 8× | 122 | -15.65 | 0.61 | 0 | – | – |
| CACI | 1× | 102 | -1.35 | 0.92 | 0 | – | – |
| CACI | 2× | 102 | -2.40 | 0.86 | 0 | – | – |
| CACI | 4× | 102 | -4.39 | 0.77 | 0 | – | – |
| CACI | 8× | 104 | -8.59 | 0.62 | 0 | – | – |
| CAG | 1× | 32 | -0.97 | 0.74 | 0 | – | – |
| CAG | 2× | 32 | -1.42 | 0.65 | 0 | – | – |
| CAG | 4× | 32 | -2.30 | 0.53 | 0 | – | – |
| CAG | 8× | 32 | -4.05 | 0.37 | 0 | – | – |
| CAKE | 1× | 119 | 0.76 | 1.04 | 0 | – | – |
| CAKE | 2× | 119 | -0.83 | 0.96 | 0 | – | – |
| CAKE | 4× | 119 | -3.98 | 0.84 | 0 | – | – |
| CAKE | 8× | 119 | -10.20 | 0.66 | 0 | – | – |
| CAL | 1× | 114 | 24.89 | 1.80 | 0 | – | – |
| CAL | 2× | 114 | 22.45 | 1.68 | 0 | – | – |
| CAL | 4× | 114 | 17.62 | 1.48 | 0 | – | – |
| CAL | 8× | 114 | 8.13 | 1.18 | 0 | – | – |
| CALM | 1× | 116 | 5.35 | 1.32 | 0 | – | – |
| CALM | 2× | 116 | 3.84 | 1.22 | 0 | – | – |
| CALM | 4× | 116 | 0.86 | 1.04 | 0 | – | – |
| CALM | 8× | 116 | -5.04 | 0.80 | 0 | – | – |
| CAR | 1× | 140 | 24.89 | 1.58 | 0 | – | – |
| CAR | 2× | 140 | 23.03 | 1.52 | 0 | – | – |
| CAR | 4× | 140 | 19.35 | 1.41 | 0 | – | – |
| CAR | 8× | 140 | 12.07 | 1.23 | 0 | – | – |
| CASH | 1× | 95 | 8.51 | 1.37 | 0 | – | – |
| CASH | 2× | 96 | 7.16 | 1.30 | 0 | – | – |
| CASH | 4× | 96 | 4.47 | 1.17 | 0 | – | – |
| CASH | 8× | 96 | -0.83 | 0.97 | 0 | – | – |
| CAT | 1× | 139 | 8.58 | 1.41 | 0 | – | – |
| CAT | 2× | 140 | 7.14 | 1.32 | 0 | – | – |
| CAT | 4× | 140 | 4.33 | 1.18 | 0 | – | – |
| CAT | 8× | 140 | -1.38 | 0.95 | 0 | – | – |
| CATH | 1× | 30 | -1.84 | 0.58 | 0 | – | – |
| CATH | 2× | 32 | -2.24 | 0.53 | 0 | – | – |
| CATH | 4× | 32 | -3.00 | 0.45 | 0 | – | – |
| CATH | 8× | 32 | -4.50 | 0.34 | 0 | – | – |
| CCI | 1× | 63 | -7.43 | 0.32 | 0 | – | – |
| CCI | 2× | 63 | -8.03 | 0.30 | 0 | – | – |
| CCI | 4× | 63 | -9.22 | 0.27 | 0 | – | – |
| CCI | 8× | 63 | -11.59 | 0.21 | 0 | – | – |
| CCS | 1× | 61 | 3.10 | 1.22 | 0 | – | – |
| CCS | 2× | 61 | 2.38 | 1.17 | 0 | – | – |
| CCS | 4× | 61 | 0.97 | 1.06 | 0 | – | – |
| CCS | 8× | 61 | -1.86 | 0.90 | 0 | – | – |
| CDLX | 1× | 15 | -6.69 | 0.00 | 0 | – | – |
| CDLX | 2× | 15 | -6.90 | 0.00 | 0 | – | – |
| CDLX | 4× | 15 | -7.30 | 0.00 | 0 | – | – |
| CDLX | 8× | 15 | -8.13 | 0.00 | 0 | – | – |
| CENTA | 1× | 67 | 2.23 | 1.18 | 0 | – | – |
| CENTA | 2× | 67 | 1.36 | 1.10 | 0 | – | – |
| CENTA | 4× | 67 | -0.36 | 0.98 | 0 | – | – |
| CENTA | 8× | 67 | -3.77 | 0.78 | 0 | – | – |
| CENX | 1× | 243 | 10.86 | 1.15 | 0 | – | – |
| CENX | 2× | 243 | 3.28 | 1.04 | 0 | – | – |
| CENX | 4× | 243 | -11.47 | 0.87 | 0 | – | – |
| CENX | 8× | 243 | -39.50 | 0.65 | 0 | – | – |
| CF | 1× | 143 | -8.01 | 0.73 | 0 | – | – |
| CF | 2× | 143 | -9.74 | 0.69 | 0 | – | – |
| CF | 4× | 143 | -13.18 | 0.61 | 0 | – | – |
| CF | 8× | 143 | -19.97 | 0.50 | 0 | – | – |
| CGBD | 1× | 42 | -0.75 | 0.89 | 0 | – | – |
| CGBD | 2× | 42 | -1.69 | 0.77 | 0 | – | – |
| CGBD | 4× | 42 | -3.56 | 0.60 | 0 | – | – |
| CGBD | 8× | 42 | -7.27 | 0.39 | 0 | – | – |
| CHAU | 1× | 54 | -7.85 | 0.41 | 0 | – | – |
| CHAU | 2× | 54 | -8.79 | 0.38 | 0 | – | – |
| CHAU | 4× | 55 | -10.74 | 0.33 | 0 | – | – |
| CHAU | 8× | 56 | -14.67 | 0.26 | 0 | – | – |
| CHDN | 1× | 154 | 3.56 | 1.13 | 0 | – | – |
| CHDN | 2× | 154 | 1.84 | 1.06 | 0 | – | – |
| CHDN | 4× | 154 | -1.54 | 0.95 | 0 | – | – |
| CHDN | 8× | 154 | -8.32 | 0.77 | 0 | – | – |
| CHE | 1× | 114 | -0.90 | 0.95 | 0 | – | – |
| CHE | 2× | 114 | -1.95 | 0.89 | 0 | – | – |
| CHE | 4× | 115 | -4.20 | 0.78 | 0 | – | – |
| CHE | 8× | 115 | -8.73 | 0.62 | 0 | – | – |
| CHGG | 1× | 106 | -9.49 | 0.62 | 0 | – | – |
| CHGG | 2× | 106 | -11.36 | 0.57 | 0 | – | – |
| CHGG | 4× | 106 | -15.03 | 0.49 | 0 | – | – |
| CHGG | 8× | 106 | -22.28 | 0.38 | 0 | – | – |
| CHKP | 1× | 143 | 1.91 | 1.10 | 0 | – | – |
| CHKP | 2× | 143 | 0.47 | 1.02 | 0 | – | – |
| CHKP | 4× | 143 | -2.37 | 0.89 | 0 | – | – |
| CHKP | 8× | 143 | -8.03 | 0.70 | 0 | – | – |
| CHRD | 1× | 26 | 3.01 | 1.59 | 0 | – | – |
| CHRD | 2× | 26 | 2.75 | 1.52 | 0 | – | – |
| CHRD | 4× | 26 | 2.23 | 1.39 | 0 | – | – |
| CHRD | 8× | 26 | 1.18 | 1.18 | 0 | – | – |
| CHRW | 1× | 65 | 6.48 | 1.76 | 0 | – | – |
| CHRW | 2× | 65 | 5.82 | 1.64 | 0 | – | – |
| CHRW | 4× | 65 | 4.47 | 1.44 | 0 | – | – |
| CHRW | 8× | 65 | 1.82 | 1.15 | 0 | – | – |
| CHTR | 1× | 190 | 13.26 | 1.50 | 0 | – | – |
| CHTR | 2× | 190 | 11.36 | 1.40 | 0 | – | – |
| CHTR | 4× | 190 | 7.66 | 1.25 | 0 | – | – |
| CHTR | 8× | 191 | -0.04 | 1.00 | 0 | – | – |
| CHY | 1× | 0 | 0.00 | – | 0 | – | – |
| CHY | 2× | 0 | 0.00 | – | 0 | – | – |
| CHY | 4× | 0 | 0.00 | – | 0 | – | – |
| CHY | 8× | 0 | 0.00 | – | 0 | – | – |
| CIBR | 1× | 78 | 5.23 | 1.58 | 0 | – | – |
| CIBR | 2× | 78 | 4.24 | 1.43 | 0 | – | – |
| CIBR | 4× | 78 | 2.28 | 1.20 | 0 | – | – |
| CIBR | 8× | 79 | -1.72 | 0.88 | 0 | – | – |
| CIGI | 1× | 70 | 3.28 | 1.31 | 0 | – | – |
| CIGI | 2× | 70 | 2.57 | 1.23 | 0 | – | – |
| CIGI | 4× | 70 | 1.16 | 1.09 | 0 | – | – |
| CIGI | 8× | 71 | -1.73 | 0.88 | 0 | – | – |
| CLB | 1× | 251 | -4.64 | 0.92 | 0 | – | – |
| CLB | 2× | 251 | -8.35 | 0.87 | 0 | – | – |
| CLB | 4× | 252 | -15.76 | 0.77 | 0 | – | – |
| CLB | 8× | 252 | -30.14 | 0.63 | 0 | – | – |
| CLOU | 1× | 39 | -2.93 | 0.48 | 0 | – | – |
| CLOU | 2× | 39 | -3.68 | 0.42 | 0 | – | – |
| CLOU | 4× | 40 | -5.26 | 0.32 | 0 | – | – |
| CLOU | 8× | 41 | -8.48 | 0.20 | 0 | – | – |
| CLX | 1× | 107 | -1.35 | 0.92 | 0 | – | – |
| CLX | 2× | 107 | -2.41 | 0.87 | 0 | – | – |
| CLX | 4× | 107 | -4.55 | 0.78 | 0 | – | – |
| CLX | 8× | 107 | -8.74 | 0.64 | 0 | – | – |
| CMCSA | 1× | 150 | -5.17 | 0.78 | 0 | – | – |
| CMCSA | 2× | 150 | -7.08 | 0.71 | 0 | – | – |
| CMCSA | 4× | 150 | -10.88 | 0.61 | 0 | – | – |
| CMCSA | 8× | 151 | -18.48 | 0.47 | 0 | – | – |
| CMI | 1× | 160 | 0.30 | 1.01 | 0 | – | – |
| CMI | 2× | 160 | -1.31 | 0.95 | 0 | – | – |
| CMI | 4× | 160 | -4.45 | 0.85 | 0 | – | – |
| CMI | 8× | 160 | -10.76 | 0.69 | 0 | – | – |
| CMS | 1× | 153 | 6.31 | 1.41 | 0 | – | – |
| CMS | 2× | 154 | 4.50 | 1.27 | 0 | – | – |
| CMS | 4× | 154 | 0.97 | 1.05 | 0 | – | – |
| CMS | 8× | 155 | -6.11 | 0.76 | 0 | – | – |
| CNA | 1× | 96 | -1.69 | 0.90 | 0 | – | – |
| CNA | 2× | 96 | -2.90 | 0.83 | 0 | – | – |
| CNA | 4× | 96 | -5.29 | 0.72 | 0 | – | – |
| CNA | 8× | 96 | -10.02 | 0.56 | 0 | – | – |
| CNDT | 1× | 62 | 3.46 | 1.22 | 0 | – | – |
| CNDT | 2× | 62 | -0.25 | 0.99 | 0 | – | – |
| CNDT | 4× | 62 | -7.57 | 0.70 | 0 | – | – |
| CNDT | 8× | 62 | -21.88 | 0.42 | 0 | – | – |
| CNS | 1× | 127 | -3.10 | 0.88 | 0 | – | – |
| CNS | 2× | 127 | -4.50 | 0.83 | 0 | – | – |
| CNS | 4× | 127 | -7.29 | 0.74 | 0 | – | – |
| CNS | 8× | 127 | -12.81 | 0.61 | 0 | – | – |
| COKE | 1× | 55 | -0.58 | 0.94 | 0 | – | – |
| COKE | 2× | 55 | -1.10 | 0.89 | 0 | – | – |
| COKE | 4× | 55 | -2.16 | 0.80 | 0 | – | – |
| COKE | 8× | 55 | -4.27 | 0.66 | 0 | – | – |
| COLB | 1× | 204 | 7.28 | 1.22 | 0 | – | – |
| COLB | 2× | 204 | 4.29 | 1.12 | 0 | – | – |
| COLB | 4× | 204 | -1.59 | 0.96 | 0 | – | – |
| COLB | 8× | 205 | -13.27 | 0.74 | 0 | – | – |
| COMB | 1× | 50 | -6.77 | 0.37 | 0 | – | – |
| COMB | 2× | 50 | -7.56 | 0.34 | 0 | – | – |
| COMB | 4× | 50 | -9.12 | 0.30 | 0 | – | – |
| COMB | 8× | 50 | -12.24 | 0.23 | 0 | – | – |
| COO | 1× | 146 | 9.46 | 1.45 | 0 | – | – |
| COO | 2× | 146 | 7.98 | 1.36 | 0 | – | – |
| COO | 4× | 146 | 5.10 | 1.21 | 0 | – | – |
| COO | 8× | 146 | -0.79 | 0.97 | 0 | – | – |
| COP | 1× | 173 | 9.39 | 1.29 | 0 | – | – |
| COP | 2× | 173 | 7.37 | 1.22 | 0 | – | – |
| COP | 4× | 173 | 3.38 | 1.09 | 0 | – | – |
| COP | 8× | 173 | -4.53 | 0.90 | 0 | – | – |
| COPX | 1× | 88 | 9.91 | 1.66 | 0 | – | – |
| COPX | 2× | 88 | 8.56 | 1.53 | 0 | – | – |
| COPX | 4× | 88 | 5.86 | 1.32 | 0 | – | – |
| COPX | 8× | 89 | 0.42 | 1.02 | 0 | – | – |
| COST | 1× | 113 | 9.77 | 1.77 | 0 | – | – |
| COST | 2× | 114 | 8.62 | 1.64 | 0 | – | – |
| COST | 4× | 114 | 6.37 | 1.41 | 0 | – | – |
| COST | 8× | 116 | 1.58 | 1.08 | 0 | – | – |
| CP | 1× | 152 | 5.29 | 1.25 | 0 | – | – |
| CP | 2× | 152 | 3.50 | 1.16 | 0 | – | – |
| CP | 4× | 152 | -0.03 | 1.00 | 0 | – | – |
| CP | 8× | 152 | -7.04 | 0.77 | 0 | – | – |
| CPER | 1× | 50 | 2.03 | 1.31 | 0 | – | – |
| CPER | 2× | 50 | 1.19 | 1.16 | 0 | – | – |
| CPER | 4× | 51 | -0.54 | 0.94 | 0 | – | – |
| CPER | 8× | 51 | -3.91 | 0.66 | 0 | – | – |
| CPK | 1× | 114 | 7.37 | 1.50 | 0 | – | – |
| CPK | 2× | 114 | 6.19 | 1.39 | 0 | – | – |
| CPK | 4× | 115 | 3.83 | 1.22 | 0 | – | – |
| CPK | 8× | 115 | -0.86 | 0.96 | 0 | – | – |
| CPT | 1× | 170 | 7.17 | 1.33 | 0 | – | – |
| CPT | 2× | 170 | 5.41 | 1.23 | 0 | – | – |
| CPT | 4× | 170 | 1.95 | 1.08 | 0 | – | – |
| CPT | 8× | 170 | -4.86 | 0.85 | 0 | – | – |
| CRF | 1× | 214 | -10.97 | 0.68 | 0 | – | – |
| CRF | 2× | 214 | -16.77 | 0.56 | 0 | – | – |
| CRF | 4× | 214 | -28.14 | 0.41 | 0 | – | – |
| CRF | 8× | 214 | -49.99 | 0.24 | 0 | – | – |
| CRI | 1× | 156 | -4.19 | 0.87 | 0 | – | – |
| CRI | 2× | 156 | -5.79 | 0.82 | 0 | – | – |
| CRI | 4× | 157 | -8.99 | 0.75 | 0 | – | – |
| CRI | 8× | 157 | -15.31 | 0.63 | 0 | – | – |
| CRM | 1× | 209 | 5.37 | 1.14 | 0 | – | – |
| CRM | 2× | 209 | 3.29 | 1.08 | 0 | – | – |
| CRM | 4× | 209 | -0.88 | 0.98 | 0 | – | – |
| CRM | 8× | 210 | -9.23 | 0.81 | 0 | – | – |
| CRSP | 1× | 72 | -7.80 | 0.57 | 0 | – | – |
| CRSP | 2× | 72 | -8.63 | 0.55 | 0 | – | – |
| CRSP | 4× | 72 | -10.25 | 0.50 | 0 | – | – |
| CRSP | 8× | 72 | -13.49 | 0.43 | 0 | – | – |
| CRWD | 1× | 38 | 4.18 | 1.45 | 0 | – | – |
| CRWD | 2× | 38 | 3.81 | 1.40 | 0 | – | – |
| CRWD | 4× | 38 | 3.10 | 1.30 | 0 | – | – |
| CRWD | 8× | 38 | 1.64 | 1.14 | 0 | – | – |
| CSB | 1× | 65 | -1.57 | 0.81 | 0 | – | – |
| CSB | 2× | 66 | -2.34 | 0.74 | 0 | – | – |
| CSB | 4× | 66 | -3.86 | 0.63 | 0 | – | – |
| CSB | 8× | 67 | -6.98 | 0.47 | 0 | – | – |
| CSD | 1× | 53 | 9.05 | 2.44 | 0 | – | – |
| CSD | 2× | 53 | 8.39 | 2.23 | 0 | – | – |
| CSD | 4× | 53 | 7.08 | 1.91 | 0 | – | – |
| CSD | 8× | 54 | 4.35 | 1.44 | 0 | – | – |
| CSR | 1× | 86 | -0.49 | 0.97 | 0 | – | – |
| CSR | 2× | 87 | -1.44 | 0.90 | 0 | – | – |
| CSR | 4× | 88 | -3.35 | 0.80 | 0 | – | – |
| CSR | 8× | 90 | -7.25 | 0.63 | 0 | – | – |
| CSTM | 1× | 81 | 7.41 | 1.31 | 0 | – | – |
| CSTM | 2× | 81 | 5.65 | 1.23 | 0 | – | – |
| CSTM | 4× | 81 | 2.15 | 1.08 | 0 | – | – |
| CSTM | 8× | 81 | -4.77 | 0.86 | 0 | – | – |
| CSWC | 1× | 104 | 4.43 | 1.23 | 0 | – | – |
| CSWC | 2× | 104 | 2.48 | 1.12 | 0 | – | – |
| CSWC | 4× | 104 | -1.39 | 0.94 | 0 | – | – |
| CSWC | 8× | 104 | -9.05 | 0.71 | 0 | – | – |
| CTVA | 1× | 38 | -0.48 | 0.91 | 0 | – | – |
| CTVA | 2× | 38 | -0.92 | 0.83 | 0 | – | – |
| CTVA | 4× | 38 | -1.80 | 0.71 | 0 | – | – |
| CTVA | 8× | 39 | -3.65 | 0.54 | 0 | – | – |
| CUT | 1× | 75 | 0.21 | 1.02 | 0 | – | – |
| CUT | 2× | 76 | -0.95 | 0.92 | 0 | – | – |
| CUT | 4× | 79 | -3.39 | 0.75 | 0 | – | – |
| CUT | 8× | 82 | -8.41 | 0.54 | 0 | – | – |
| CVE | 1× | 85 | 11.44 | 1.52 | 0 | – | – |
| CVE | 2× | 85 | 8.81 | 1.37 | 0 | – | – |
| CVE | 4× | 85 | 3.62 | 1.13 | 0 | – | – |
| CVE | 8× | 85 | -6.51 | 0.82 | 0 | – | – |
| CVNA | 1× | 46 | -4.35 | 0.77 | 0 | – | – |
| CVNA | 2× | 46 | -4.89 | 0.74 | 0 | – | – |
| CVNA | 4× | 46 | -5.92 | 0.70 | 0 | – | – |
| CVNA | 8× | 46 | -7.98 | 0.63 | 0 | – | – |
| CVX | 1× | 139 | -1.37 | 0.94 | 0 | – | – |
| CVX | 2× | 139 | -2.73 | 0.88 | 0 | – | – |
| CVX | 4× | 139 | -5.51 | 0.78 | 0 | – | – |
| CVX | 8× | 139 | -10.99 | 0.62 | 0 | – | – |
| CYRX | 1× | 98 | -3.71 | 0.87 | 0 | – | – |
| CYRX | 2× | 98 | -5.30 | 0.82 | 0 | – | – |
| CYRX | 4× | 98 | -8.50 | 0.74 | 0 | – | – |
| CYRX | 8× | 98 | -14.81 | 0.61 | 0 | – | – |
| CZA | 1× | 33 | -4.30 | 0.42 | 0 | – | – |
| CZA | 2× | 35 | -4.70 | 0.39 | 0 | – | – |
| CZA | 4× | 35 | -5.44 | 0.35 | 0 | – | – |
| CZA | 8× | 36 | -7.00 | 0.28 | 0 | – | – |
| DAC | 1× | 108 | 1.99 | 1.08 | 0 | – | – |
| DAC | 2× | 108 | 0.08 | 1.00 | 0 | – | – |
| DAC | 4× | 108 | -3.72 | 0.88 | 0 | – | – |
| DAC | 8× | 108 | -11.20 | 0.70 | 0 | – | – |
| DAL | 1× | 131 | 14.81 | 1.55 | 0 | – | – |
| DAL | 2× | 131 | 13.05 | 1.46 | 0 | – | – |
| DAL | 4× | 131 | 9.58 | 1.31 | 0 | – | – |
| DAL | 8× | 131 | 2.67 | 1.07 | 0 | – | – |
| DAVA | 1× | 53 | 6.43 | 1.56 | 0 | – | – |
| DAVA | 2× | 53 | 5.82 | 1.49 | 0 | – | – |
| DAVA | 4× | 53 | 4.65 | 1.36 | 0 | – | – |
| DAVA | 8× | 53 | 2.24 | 1.15 | 0 | – | – |
| DAX | 1× | 28 | -0.84 | 0.79 | 0 | – | – |
| DAX | 2× | 28 | -1.27 | 0.71 | 0 | – | – |
| DAX | 4× | 30 | -2.28 | 0.57 | 0 | – | – |
| DAX | 8× | 30 | -4.14 | 0.41 | 0 | – | – |
| DBD | 1× | 146 | 1615.68 | 21.13 | 0 | – | – |
| DBD | 2× | 146 | 1504.78 | 18.02 | 0 | – | – |
| DBD | 4× | 146 | 1301.90 | 13.57 | 0 | – | – |
| DBD | 8× | 146 | 962.35 | 8.41 | 0 | – | – |
| DBE | 1× | 88 | 9.69 | 1.67 | 0 | – | – |
| DBE | 2× | 89 | 7.72 | 1.48 | 0 | – | – |
| DBE | 4× | 91 | 3.69 | 1.19 | 0 | – | – |
| DBE | 8× | 91 | -4.09 | 0.84 | 0 | – | – |
| DBP | 1× | 44 | -1.24 | 0.66 | 0 | – | – |
| DBP | 2× | 44 | -1.79 | 0.57 | 0 | – | – |
| DBP | 4× | 45 | -2.94 | 0.44 | 0 | – | – |
| DBP | 8× | 47 | -5.35 | 0.29 | 0 | – | – |
| DCI | 1× | 133 | 3.70 | 1.21 | 0 | – | – |
| DCI | 2× | 134 | 2.11 | 1.11 | 0 | – | – |
| DCI | 4× | 134 | -1.01 | 0.95 | 0 | – | – |
| DCI | 8× | 134 | -7.21 | 0.73 | 0 | – | – |
| DD | 1× | 0 | 0.00 | – | 0 | – | – |
| DD | 2× | 0 | 0.00 | – | 0 | – | – |
| DD | 4× | 0 | 0.00 | – | 0 | – | – |
| DD | 8× | 0 | 0.00 | – | 0 | – | – |
| DDC | 1× | 31 | 7.25 | 2.57 | 0 | – | – |
| DDC | 2× | 31 | 6.29 | 2.19 | 0 | – | – |
| DDC | 4× | 31 | 4.38 | 1.66 | 0 | – | – |
| DDC | 8× | 32 | 0.33 | 1.03 | 0 | – | – |
| DDD | 1× | 164 | -14.27 | 0.76 | 0 | – | – |
| DDD | 2× | 164 | -18.84 | 0.71 | 0 | – | – |
| DDD | 4× | 164 | -27.82 | 0.62 | 0 | – | – |
| DDD | 8× | 164 | -45.22 | 0.48 | 0 | – | – |
| DE | 1× | 167 | 14.26 | 1.54 | 0 | – | – |
| DE | 2× | 168 | 12.52 | 1.45 | 0 | – | – |
| DE | 4× | 168 | 9.12 | 1.30 | 0 | – | – |
| DE | 8× | 168 | 2.48 | 1.07 | 0 | – | – |
| DELL | 1× | 111 | 6.82 | 1.29 | 0 | – | – |
| DELL | 2× | 111 | 5.49 | 1.23 | 0 | – | – |
| DELL | 4× | 111 | 2.82 | 1.11 | 0 | – | – |
| DELL | 8× | 111 | -2.47 | 0.92 | 0 | – | – |
| DEO | 1× | 134 | -1.93 | 0.88 | 0 | – | – |
| DEO | 2× | 134 | -3.25 | 0.81 | 0 | – | – |
| DEO | 4× | 134 | -5.91 | 0.70 | 0 | – | – |
| DEO | 8× | 134 | -11.15 | 0.53 | 0 | – | – |
| DFJ | 1× | 0 | 0.00 | – | 0 | – | – |
| DFJ | 2× | 0 | 0.00 | – | 0 | – | – |
| DFJ | 4× | 0 | 0.00 | – | 0 | – | – |
| DFJ | 8× | 0 | 0.00 | – | 0 | – | – |
| DGRO | 1× | 104 | -1.12 | 0.87 | 0 | – | – |
| DGRO | 2× | 104 | -2.36 | 0.75 | 0 | – | – |
| DGRO | 4× | 104 | -4.82 | 0.58 | 0 | – | – |
| DGRO | 8× | 105 | -9.78 | 0.36 | 0 | – | – |
| DGRW | 1× | 68 | 1.89 | 1.36 | 0 | – | – |
| DGRW | 2× | 68 | 1.12 | 1.19 | 0 | – | – |
| DGRW | 4× | 68 | -0.40 | 0.94 | 0 | – | – |
| DGRW | 8× | 68 | -3.45 | 0.65 | 0 | – | – |
| DGS | 1× | 108 | -1.32 | 0.91 | 0 | – | – |
| DGS | 2× | 108 | -2.64 | 0.83 | 0 | – | – |
| DGS | 4× | 109 | -5.33 | 0.70 | 0 | – | – |
| DGS | 8× | 109 | -10.61 | 0.52 | 0 | – | – |
| DGX | 1× | 213 | -4.84 | 0.82 | 0 | – | – |
| DGX | 2× | 213 | -6.95 | 0.76 | 0 | – | – |
| DGX | 4× | 213 | -11.14 | 0.66 | 0 | – | – |
| DGX | 8× | 213 | -19.41 | 0.51 | 0 | – | – |
| DHI | 1× | 156 | 17.74 | 1.66 | 0 | – | – |
| DHI | 2× | 156 | 15.90 | 1.56 | 0 | – | – |
| DHI | 4× | 156 | 12.27 | 1.39 | 0 | – | – |
| DHI | 8× | 156 | 5.06 | 1.14 | 0 | – | – |
| DHR | 1× | 133 | -7.55 | 0.64 | 0 | – | – |
| DHR | 2× | 133 | -8.85 | 0.60 | 0 | – | – |
| DHR | 4× | 133 | -11.44 | 0.52 | 0 | – | – |
| DHR | 8× | 133 | -16.62 | 0.42 | 0 | – | – |
| DHS | 1× | 117 | 0.81 | 1.09 | 0 | – | – |
| DHS | 2× | 117 | -0.43 | 0.96 | 0 | – | – |
| DHS | 4× | 118 | -2.96 | 0.76 | 0 | – | – |
| DHS | 8× | 121 | -8.15 | 0.51 | 0 | – | – |
| DIS | 1× | 164 | -0.88 | 0.96 | 0 | – | – |
| DIS | 2× | 164 | -2.51 | 0.90 | 0 | – | – |
| DIS | 4× | 164 | -5.77 | 0.80 | 0 | – | – |
| DIS | 8× | 164 | -12.18 | 0.64 | 0 | – | – |
| DK | 1× | 168 | 12.38 | 1.25 | 0 | – | – |
| DK | 2× | 168 | 9.38 | 1.18 | 0 | – | – |
| DK | 4× | 168 | 3.43 | 1.06 | 0 | – | – |
| DK | 8× | 168 | -8.23 | 0.88 | 0 | – | – |
| DLB | 1× | 124 | 10.51 | 1.65 | 0 | – | – |
| DLB | 2× | 125 | 9.12 | 1.53 | 0 | – | – |
| DLB | 4× | 125 | 6.37 | 1.33 | 0 | – | – |
| DLB | 8× | 125 | 0.91 | 1.04 | 0 | – | – |
| DORM | 1× | 112 | -2.83 | 0.89 | 0 | – | – |
| DORM | 2× | 112 | -3.97 | 0.85 | 0 | – | – |
| DORM | 4× | 113 | -6.29 | 0.78 | 0 | – | – |
| DORM | 8× | 114 | -10.94 | 0.66 | 0 | – | – |
| DOV | 1× | 153 | -3.71 | 0.85 | 0 | – | – |
| DOV | 2× | 153 | -5.21 | 0.81 | 0 | – | – |
| DOV | 4× | 153 | -8.24 | 0.72 | 0 | – | – |
| DOV | 8× | 153 | -14.24 | 0.59 | 0 | – | – |
| DOW | 1× | 0 | 0.00 | – | 0 | – | – |
| DOW | 2× | 0 | 0.00 | – | 0 | – | – |
| DOW | 4× | 0 | 0.00 | – | 0 | – | – |
| DOW | 8× | 0 | 0.00 | – | 0 | – | – |
| DPZ | 1× | 120 | 7.73 | 1.40 | 0 | – | – |
| DPZ | 2× | 120 | 6.55 | 1.33 | 0 | – | – |
| DPZ | 4× | 121 | 4.18 | 1.19 | 0 | – | – |
| DPZ | 8× | 121 | -0.65 | 0.98 | 0 | – | – |
| DRD | 1× | 69 | -4.70 | 0.79 | 0 | – | – |
| DRD | 2× | 69 | -6.87 | 0.72 | 0 | – | – |
| DRD | 4× | 69 | -11.15 | 0.61 | 0 | – | – |
| DRD | 8× | 70 | -19.70 | 0.45 | 0 | – | – |
| DRIV | 1× | 91 | 9.44 | 1.54 | 0 | – | – |
| DRIV | 2× | 92 | 7.75 | 1.41 | 0 | – | – |
| DRIV | 4× | 94 | 4.30 | 1.20 | 0 | – | – |
| DRIV | 8× | 96 | -2.75 | 0.90 | 0 | – | – |
| DRN | 1× | 97 | 9.28 | 1.32 | 0 | – | – |
| DRN | 2× | 97 | 6.97 | 1.22 | 0 | – | – |
| DRN | 4× | 97 | 2.40 | 1.07 | 0 | – | – |
| DRN | 8× | 97 | -6.55 | 0.85 | 0 | – | – |
| DTE | 1× | 208 | 9.65 | 1.46 | 0 | – | – |
| DTE | 2× | 208 | 7.53 | 1.33 | 0 | – | – |
| DTE | 4× | 209 | 3.29 | 1.13 | 0 | – | – |
| DTE | 8× | 211 | -5.22 | 0.84 | 0 | – | – |
| DUK | 1× | 178 | 2.02 | 1.10 | 0 | – | – |
| DUK | 2× | 178 | 0.18 | 1.01 | 0 | – | – |
| DUK | 4× | 178 | -3.45 | 0.86 | 0 | – | – |
| DUK | 8× | 178 | -10.63 | 0.65 | 0 | – | – |
| DVA | 1× | 218 | -0.38 | 0.99 | 0 | – | – |
| DVA | 2× | 218 | -2.66 | 0.92 | 0 | – | – |
| DVA | 4× | 218 | -7.21 | 0.80 | 0 | – | – |
| DVA | 8× | 219 | -16.26 | 0.62 | 0 | – | – |
| DWX | 1× | 130 | -3.55 | 0.73 | 0 | – | – |
| DWX | 2× | 130 | -5.31 | 0.64 | 0 | – | – |
| DWX | 4× | 133 | -8.98 | 0.50 | 0 | – | – |
| DWX | 8× | 133 | -16.05 | 0.33 | 0 | – | – |
| DXJ | 1× | 0 | 0.00 | – | 0 | – | – |
| DXJ | 2× | 0 | 0.00 | – | 0 | – | – |
| DXJ | 4× | 0 | 0.00 | – | 0 | – | – |
| DXJ | 8× | 0 | 0.00 | – | 0 | – | – |
| DXLG | 1× | 57 | -7.70 | 0.54 | 0 | – | – |
| DXLG | 2× | 57 | -10.46 | 0.45 | 0 | – | – |
| DXLG | 4× | 57 | -15.91 | 0.34 | 0 | – | – |
| DXLG | 8× | 58 | -26.86 | 0.21 | 0 | – | – |
| E | 1× | 135 | 16.36 | 1.81 | 0 | – | – |
| E | 2× | 135 | 14.28 | 1.65 | 0 | – | – |
| E | 4× | 135 | 10.14 | 1.41 | 0 | – | – |
| E | 8× | 137 | 1.77 | 1.06 | 0 | – | – |
| EAT | 1× | 120 | 1.01 | 1.03 | 0 | – | – |
| EAT | 2× | 120 | -0.61 | 0.98 | 0 | – | – |
| EAT | 4× | 120 | -3.82 | 0.91 | 0 | – | – |
| EAT | 8× | 120 | -10.18 | 0.78 | 0 | – | – |
| EBAY | 1× | 164 | -10.28 | 0.61 | 0 | – | – |
| EBAY | 2× | 164 | -12.25 | 0.56 | 0 | – | – |
| EBAY | 4× | 164 | -16.18 | 0.48 | 0 | – | – |
| EBAY | 8× | 164 | -23.85 | 0.37 | 0 | – | – |
| ECC | 1× | 26 | -0.62 | 0.85 | 0 | – | – |
| ECC | 2× | 26 | -1.31 | 0.72 | 0 | – | – |
| ECC | 4× | 26 | -2.68 | 0.54 | 0 | – | – |
| ECC | 8× | 26 | -5.37 | 0.33 | 0 | – | – |
| ECL | 1× | 131 | -5.07 | 0.73 | 0 | – | – |
| ECL | 2× | 131 | -6.37 | 0.68 | 0 | – | – |
| ECL | 4× | 131 | -8.95 | 0.59 | 0 | – | – |
| ECL | 8× | 131 | -14.07 | 0.47 | 0 | – | – |
| EDC | 1× | 108 | -7.99 | 0.79 | 0 | – | – |
| EDC | 2× | 108 | -9.30 | 0.76 | 0 | – | – |
| EDC | 4× | 108 | -11.90 | 0.71 | 0 | – | – |
| EDC | 8× | 108 | -16.97 | 0.63 | 0 | – | – |
| EDOG | 1× | 5 | 11.99 | 32.98 | 0 | – | – |
| EDOG | 2× | 5 | 11.90 | 29.93 | 0 | – | – |
| EDOG | 4× | 5 | 11.70 | 24.06 | 0 | – | – |
| EDOG | 8× | 6 | 11.17 | 14.19 | 0 | – | – |
| EET | 1× | 30 | 27.85 | 4.95 | 0 | – | – |
| EET | 2× | 30 | 27.47 | 4.79 | 0 | – | – |
| EET | 4× | 30 | 26.80 | 4.50 | 0 | – | – |
| EET | 8× | 30 | 25.41 | 3.99 | 0 | – | – |
| EFA | 1× | 0 | 0.00 | – | 0 | – | – |
| EFA | 2× | 0 | 0.00 | – | 0 | – | – |
| EFA | 4× | 0 | 0.00 | – | 0 | – | – |
| EFA | 8× | 0 | 0.00 | – | 0 | – | – |
| EFAV | 1× | 110 | -0.29 | 0.97 | 0 | – | – |
| EFAV | 2× | 110 | -1.49 | 0.84 | 0 | – | – |
| EFAV | 4× | 110 | -3.87 | 0.66 | 0 | – | – |
| EFAV | 8× | 110 | -8.59 | 0.44 | 0 | – | – |
| EGO | 1× | 186 | -1.01 | 0.98 | 0 | – | – |
| EGO | 2× | 186 | -7.52 | 0.86 | 0 | – | – |
| EGO | 4× | 186 | -20.25 | 0.69 | 0 | – | – |
| EGO | 8× | 186 | -44.67 | 0.47 | 0 | – | – |
| EGY | 1× | 28 | -2.75 | 0.69 | 0 | – | – |
| EGY | 2× | 28 | -4.21 | 0.59 | 0 | – | – |
| EGY | 4× | 28 | -7.06 | 0.45 | 0 | – | – |
| EGY | 8× | 28 | -12.51 | 0.29 | 0 | – | – |
| EHC | 1× | 69 | 2.44 | 1.28 | 0 | – | – |
| EHC | 2× | 69 | 1.64 | 1.17 | 0 | – | – |
| EHC | 4× | 69 | 0.08 | 1.01 | 0 | – | – |
| EHC | 8× | 70 | -3.11 | 0.77 | 0 | – | – |
| EIX | 1× | 243 | 0.28 | 1.01 | 0 | – | – |
| EIX | 2× | 243 | -2.42 | 0.93 | 0 | – | – |
| EIX | 4× | 243 | -7.75 | 0.80 | 0 | – | – |
| EIX | 8× | 243 | -18.24 | 0.60 | 0 | – | – |
| ELF | 1× | 80 | 10.01 | 1.74 | 0 | – | – |
| ELF | 2× | 80 | 8.94 | 1.62 | 0 | – | – |
| ELF | 4× | 80 | 6.86 | 1.43 | 0 | – | – |
| ELF | 8× | 80 | 2.71 | 1.14 | 0 | – | – |
| ELS | 1× | 106 | 9.24 | 1.67 | 0 | – | – |
| ELS | 2× | 106 | 8.06 | 1.55 | 0 | – | – |
| ELS | 4× | 106 | 5.70 | 1.35 | 0 | – | – |
| ELS | 8× | 106 | 1.04 | 1.05 | 0 | – | – |
| ELV | 1× | 46 | 5.49 | 2.24 | 0 | – | – |
| ELV | 2× | 46 | 5.03 | 2.05 | 0 | – | – |
| ELV | 4× | 46 | 4.06 | 1.74 | 0 | – | – |
| ELV | 8× | 46 | 2.14 | 1.31 | 0 | – | – |
| EMN | 1× | 173 | 8.43 | 1.32 | 0 | – | – |
| EMN | 2× | 173 | 6.62 | 1.24 | 0 | – | – |
| EMN | 4× | 173 | 2.89 | 1.09 | 0 | – | – |
| EMN | 8× | 173 | -4.49 | 0.88 | 0 | – | – |
| EMR | 1× | 0 | 0.00 | – | 0 | – | – |
| EMR | 2× | 0 | 0.00 | – | 0 | – | – |
| EMR | 4× | 0 | 0.00 | – | 0 | – | – |
| EMR | 8× | 0 | 0.00 | – | 0 | – | – |
| ENPH | 1× | 86 | 6.30 | 1.24 | 0 | – | – |
| ENPH | 2× | 86 | 5.47 | 1.21 | 0 | – | – |
| ENPH | 4× | 86 | 3.70 | 1.13 | 0 | – | – |
| ENPH | 8× | 86 | 0.41 | 1.01 | 0 | – | – |
| ENR | 1× | 182 | 10.53 | 1.31 | 0 | – | – |
| ENR | 2× | 182 | 8.11 | 1.23 | 0 | – | – |
| ENR | 4× | 183 | 3.27 | 1.08 | 0 | – | – |
| ENR | 8× | 183 | -6.19 | 0.87 | 0 | – | – |
| ENS | 1× | 134 | 1.96 | 1.08 | 0 | – | – |
| ENS | 2× | 134 | 0.51 | 1.02 | 0 | – | – |
| ENS | 4× | 134 | -2.33 | 0.92 | 0 | – | – |
| ENS | 8× | 134 | -8.01 | 0.76 | 0 | – | – |
| EOS | 1× | 74 | -5.47 | 0.41 | 0 | – | – |
| EOS | 2× | 75 | -6.86 | 0.35 | 0 | – | – |
| EOS | 4× | 75 | -9.57 | 0.27 | 0 | – | – |
| EOS | 8× | 75 | -14.86 | 0.17 | 0 | – | – |
| EPAM | 1× | 77 | 15.74 | 1.91 | 0 | – | – |
| EPAM | 2× | 77 | 14.93 | 1.83 | 0 | – | – |
| EPAM | 4× | 77 | 13.44 | 1.70 | 0 | – | – |
| EPAM | 8× | 77 | 10.17 | 1.47 | 0 | – | – |
| EPHE | 1× | 78 | 4.48 | 1.60 | 0 | – | – |
| EPHE | 2× | 79 | 3.24 | 1.38 | 0 | – | – |
| EPHE | 4× | 79 | 0.80 | 1.08 | 0 | – | – |
| EPHE | 8× | 80 | -4.15 | 0.71 | 0 | – | – |
| EPRT | 1× | 44 | -0.89 | 0.84 | 0 | – | – |
| EPRT | 2× | 44 | -1.63 | 0.73 | 0 | – | – |
| EPRT | 4× | 44 | -3.10 | 0.58 | 0 | – | – |
| EPRT | 8× | 45 | -6.17 | 0.39 | 0 | – | – |
| EQAL | 1× | 100 | 4.59 | 1.59 | 0 | – | – |
| EQAL | 2× | 102 | 3.25 | 1.37 | 0 | – | – |
| EQAL | 4× | 102 | 0.63 | 1.06 | 0 | – | – |
| EQAL | 8× | 102 | -4.56 | 0.69 | 0 | – | – |
| EQH | 1× | 29 | -1.36 | 0.79 | 0 | – | – |
| EQH | 2× | 29 | -1.79 | 0.74 | 0 | – | – |
| EQH | 4× | 29 | -2.66 | 0.66 | 0 | – | – |
| EQH | 8× | 29 | -4.38 | 0.53 | 0 | – | – |
| EQIX | 1× | 138 | -3.77 | 0.80 | 0 | – | – |
| EQIX | 2× | 138 | -5.11 | 0.74 | 0 | – | – |
| EQIX | 4× | 140 | -7.83 | 0.64 | 0 | – | – |
| EQIX | 8× | 141 | -13.28 | 0.51 | 0 | – | – |
| EQNR | 1× | 31 | -1.82 | 0.73 | 0 | – | – |
| EQNR | 2× | 31 | -2.26 | 0.68 | 0 | – | – |
| EQNR | 4× | 31 | -3.14 | 0.61 | 0 | – | – |
| EQNR | 8× | 31 | -4.89 | 0.49 | 0 | – | – |
| EQT | 1× | 189 | 0.82 | 1.02 | 0 | – | – |
| EQT | 2× | 189 | -2.77 | 0.95 | 0 | – | – |
| EQT | 4× | 189 | -9.86 | 0.83 | 0 | – | – |
| EQT | 8× | 189 | -23.66 | 0.65 | 0 | – | – |
| ERII | 1× | 170 | -7.92 | 0.78 | 0 | – | – |
| ERII | 2× | 170 | -11.70 | 0.70 | 0 | – | – |
| ERII | 4× | 170 | -19.17 | 0.57 | 0 | – | – |
| ERII | 8× | 170 | -33.67 | 0.40 | 0 | – | – |
| ERY | 1× | 134 | 162.50 | 3.88 | 0 | – | – |
| ERY | 2× | 134 | 158.49 | 3.68 | 0 | – | – |
| ERY | 4× | 134 | 150.63 | 3.34 | 0 | – | – |
| ERY | 8× | 134 | 135.22 | 2.81 | 0 | – | – |
| ESGD | 1× | 76 | 2.58 | 1.37 | 0 | – | – |
| ESGD | 2× | 76 | 1.75 | 1.23 | 0 | – | – |
| ESGD | 4× | 76 | 0.09 | 1.01 | 0 | – | – |
| ESGD | 8× | 78 | -3.39 | 0.71 | 0 | – | – |
| ESGE | 1× | 26 | -2.03 | 0.37 | 0 | – | – |
| ESGE | 2× | 26 | -2.39 | 0.32 | 0 | – | – |
| ESGE | 4× | 26 | -3.10 | 0.25 | 0 | – | – |
| ESGE | 8× | 26 | -4.53 | 0.16 | 0 | – | – |
| ESGU | 1× | 16 | 0.51 | 1.53 | 0 | – | – |
| ESGU | 2× | 16 | 0.35 | 1.32 | 0 | – | – |
| ESGU | 4× | 16 | 0.02 | 1.02 | 0 | – | – |
| ESGU | 8× | 16 | -0.62 | 0.66 | 0 | – | – |
| ESLT | 1× | 87 | 2.38 | 1.17 | 0 | – | – |
| ESLT | 2× | 87 | 1.53 | 1.10 | 0 | – | – |
| ESLT | 4× | 88 | -0.27 | 0.98 | 0 | – | – |
| ESLT | 8× | 93 | -4.11 | 0.79 | 0 | – | – |
| ETN | 1× | 172 | 3.68 | 1.14 | 0 | – | – |
| ETN | 2× | 172 | 1.91 | 1.07 | 0 | – | – |
| ETN | 4× | 172 | -1.62 | 0.95 | 0 | – | – |
| ETN | 8× | 172 | -8.57 | 0.77 | 0 | – | – |
| ETY | 1× | 111 | 3.03 | 1.21 | 0 | – | – |
| ETY | 2× | 111 | 0.28 | 1.02 | 0 | – | – |
| ETY | 4× | 111 | -5.17 | 0.76 | 0 | – | – |
| ETY | 8× | 112 | -16.05 | 0.48 | 0 | – | – |
| EUDG | 1× | 35 | 1.47 | 1.35 | 0 | – | – |
| EUDG | 2× | 36 | 0.92 | 1.20 | 0 | – | – |
| EUDG | 4× | 36 | -0.14 | 0.98 | 0 | – | – |
| EUDG | 8× | 36 | -2.25 | 0.69 | 0 | – | – |
| EUFN | 1× | 81 | 2.33 | 1.15 | 0 | – | – |
| EUFN | 2× | 81 | 0.76 | 1.05 | 0 | – | – |
| EUFN | 4× | 81 | -2.35 | 0.88 | 0 | – | – |
| EUFN | 8× | 81 | -8.51 | 0.66 | 0 | – | – |
| EVR | 1× | 124 | 17.49 | 1.75 | 0 | – | – |
| EVR | 2× | 124 | 16.18 | 1.66 | 0 | – | – |
| EVR | 4× | 124 | 13.51 | 1.51 | 0 | – | – |
| EVR | 8× | 124 | 8.21 | 1.27 | 0 | – | – |
| EWA | 1× | 165 | -0.39 | 0.98 | 0 | – | – |
| EWA | 2× | 165 | -3.18 | 0.85 | 0 | – | – |
| EWA | 4× | 165 | -8.72 | 0.67 | 0 | – | – |
| EWA | 8× | 166 | -19.70 | 0.44 | 0 | – | – |
| EWC | 1× | 179 | 0.79 | 1.04 | 0 | – | – |
| EWC | 2× | 180 | -1.81 | 0.92 | 0 | – | – |
| EWC | 4× | 180 | -6.95 | 0.74 | 0 | – | – |
| EWC | 8× | 181 | -17.16 | 0.51 | 0 | – | – |
| EWN | 1× | 76 | -4.23 | 0.59 | 0 | – | – |
| EWN | 2× | 76 | -5.19 | 0.53 | 0 | – | – |
| EWN | 4× | 76 | -7.09 | 0.44 | 0 | – | – |
| EWN | 8× | 78 | -11.01 | 0.32 | 0 | – | – |
| EWU | 1× | 146 | -0.95 | 0.96 | 0 | – | – |
| EWU | 2× | 146 | -3.04 | 0.87 | 0 | – | – |
| EWU | 4× | 146 | -7.22 | 0.74 | 0 | – | – |
| EWU | 8× | 146 | -15.44 | 0.55 | 0 | – | – |
| EWZS | 1× | 59 | -4.02 | 0.71 | 0 | – | – |
| EWZS | 2× | 60 | -5.36 | 0.64 | 0 | – | – |
| EWZS | 4× | 60 | -7.97 | 0.53 | 0 | – | – |
| EWZS | 8× | 60 | -13.16 | 0.38 | 0 | – | – |
| EXI | 1× | 58 | -2.65 | 0.62 | 0 | – | – |
| EXI | 2× | 58 | -3.23 | 0.57 | 0 | – | – |
| EXI | 4× | 61 | -4.50 | 0.47 | 0 | – | – |
| EXI | 8× | 62 | -7.01 | 0.34 | 0 | – | – |
| EXPE | 1× | 141 | -8.55 | 0.73 | 0 | – | – |
| EXPE | 2× | 141 | -9.93 | 0.70 | 0 | – | – |
| EXPE | 4× | 141 | -12.68 | 0.64 | 0 | – | – |
| EXPE | 8× | 141 | -18.09 | 0.54 | 0 | – | – |
| EZJ | 1× | 15 | -2.28 | 0.59 | 0 | – | – |
| EZJ | 2× | 15 | -2.47 | 0.57 | 0 | – | – |
| EZJ | 4× | 15 | -2.86 | 0.52 | 0 | – | – |
| EZJ | 8× | 15 | -3.64 | 0.45 | 0 | – | – |
| FAB | 1× | 28 | 2.66 | 1.81 | 0 | – | – |
| FAB | 2× | 28 | 2.34 | 1.67 | 0 | – | – |
| FAB | 4× | 29 | 1.65 | 1.41 | 0 | – | – |
| FAB | 8× | 30 | 0.24 | 1.05 | 0 | – | – |
| FAD | 1× | 34 | 1.81 | 1.28 | 0 | – | – |
| FAD | 2× | 34 | 1.45 | 1.22 | 0 | – | – |
| FAD | 4× | 35 | 0.72 | 1.10 | 0 | – | – |
| FAD | 8× | 36 | -0.80 | 0.90 | 0 | – | – |
| FANG | 1× | 77 | 18.85 | 1.99 | 0 | – | – |
| FANG | 2× | 77 | 18.00 | 1.91 | 0 | – | – |
| FANG | 4× | 77 | 16.30 | 1.78 | 0 | – | – |
| FANG | 8× | 77 | 12.94 | 1.55 | 0 | – | – |
| FBP | 1× | 0 | 0.00 | – | 0 | – | – |
| FBP | 2× | 0 | 0.00 | – | 0 | – | – |
| FBP | 4× | 0 | 0.00 | – | 0 | – | – |
| FBP | 8× | 0 | 0.00 | – | 0 | – | – |
| FCAL | 1× | 69 | -2.24 | 0.20 | 0 | – | – |
| FCAL | 2× | 69 | -3.05 | 0.13 | 0 | – | – |
| FCAL | 4× | 69 | -4.68 | 0.06 | 0 | – | – |
| FCAL | 8× | 71 | -8.09 | 0.02 | 0 | – | – |
| FDM | 1× | 84 | -1.31 | 0.89 | 0 | – | – |
| FDM | 2× | 85 | -2.37 | 0.82 | 0 | – | – |
| FDM | 4× | 86 | -4.51 | 0.70 | 0 | – | – |
| FDM | 8× | 87 | -8.79 | 0.53 | 0 | – | – |
| FDMO | 1× | 49 | 0.28 | 1.06 | 0 | – | – |
| FDMO | 2× | 49 | -0.33 | 0.93 | 0 | – | – |
| FDMO | 4× | 50 | -1.58 | 0.72 | 0 | – | – |
| FDMO | 8× | 50 | -4.03 | 0.48 | 0 | – | – |
| FDRR | 1× | 71 | -1.13 | 0.84 | 0 | – | – |
| FDRR | 2× | 72 | -2.06 | 0.73 | 0 | – | – |
| FDRR | 4× | 73 | -3.96 | 0.58 | 0 | – | – |
| FDRR | 8× | 73 | -7.66 | 0.39 | 0 | – | – |
| FDS | 1× | 143 | 0.55 | 1.03 | 0 | – | – |
| FDS | 2× | 143 | -0.89 | 0.96 | 0 | – | – |
| FDS | 4× | 143 | -3.73 | 0.84 | 0 | – | – |
| FDS | 8× | 144 | -9.45 | 0.66 | 0 | – | – |
| FDX | 1× | 171 | 7.56 | 1.26 | 0 | – | – |
| FDX | 2× | 171 | 5.88 | 1.19 | 0 | – | – |
| FDX | 4× | 171 | 2.38 | 1.07 | 0 | – | – |
| FDX | 8× | 171 | -4.41 | 0.89 | 0 | – | – |
| FENY | 1× | 85 | 2.52 | 1.20 | 0 | – | – |
| FENY | 2× | 85 | 0.97 | 1.07 | 0 | – | – |
| FENY | 4× | 85 | -2.10 | 0.87 | 0 | – | – |
| FENY | 8× | 85 | -8.18 | 0.60 | 0 | – | – |
| FGD | 1× | 104 | 6.43 | 1.52 | 0 | – | – |
| FGD | 2× | 104 | 4.63 | 1.34 | 0 | – | – |
| FGD | 4× | 104 | 1.06 | 1.06 | 0 | – | – |
| FGD | 8× | 104 | -5.99 | 0.73 | 0 | – | – |
| FGM | 1× | 29 | 2.88 | 1.40 | 0 | – | – |
| FGM | 2× | 29 | 2.51 | 1.34 | 0 | – | – |
| FGM | 4× | 29 | 1.75 | 1.22 | 0 | – | – |
| FGM | 8× | 30 | 0.15 | 1.02 | 0 | – | – |
| FICO | 1× | 105 | 11.44 | 1.73 | 0 | – | – |
| FICO | 2× | 105 | 10.43 | 1.63 | 0 | – | – |
| FICO | 4× | 105 | 8.40 | 1.46 | 0 | – | – |
| FICO | 8× | 105 | 3.98 | 1.19 | 0 | – | – |
| FIDU | 1× | 81 | 4.17 | 1.54 | 0 | – | – |
| FIDU | 2× | 81 | 3.20 | 1.38 | 0 | – | – |
| FIDU | 4× | 82 | 1.22 | 1.12 | 0 | – | – |
| FIDU | 8× | 82 | -2.67 | 0.79 | 0 | – | – |
| FINX | 1× | 56 | -4.90 | 0.55 | 0 | – | – |
| FINX | 2× | 56 | -5.82 | 0.51 | 0 | – | – |
| FINX | 4× | 56 | -7.67 | 0.43 | 0 | – | – |
| FINX | 8× | 56 | -11.34 | 0.33 | 0 | – | – |
| FLJP | 1× | 46 | 0.76 | 1.17 | 0 | – | – |
| FLJP | 2× | 46 | 0.02 | 1.00 | 0 | – | – |
| FLJP | 4× | 46 | -1.47 | 0.76 | 0 | – | – |
| FLJP | 8× | 46 | -4.42 | 0.48 | 0 | – | – |
| FLQL | 1× | 23 | -0.96 | 0.44 | 0 | – | – |
| FLQL | 2× | 23 | -1.26 | 0.37 | 0 | – | – |
| FLQL | 4× | 23 | -1.85 | 0.27 | 0 | – | – |
| FLQL | 8× | 24 | -3.13 | 0.16 | 0 | – | – |
| FLWS | 1× | 206 | -6.73 | 0.89 | 0 | – | – |
| FLWS | 2× | 206 | -10.97 | 0.82 | 0 | – | – |
| FLWS | 4× | 206 | -19.29 | 0.72 | 0 | – | – |
| FLWS | 8× | 206 | -35.35 | 0.56 | 0 | – | – |
| FMAR | 1× | 46 | 733.60 | 77.09 | 0 | – | – |
| FMAR | 2× | 48 | 727.33 | 58.97 | 0 | – | – |
| FMAR | 4× | 48 | 715.18 | 40.60 | 0 | – | – |
| FMAR | 8× | 52 | 691.84 | 25.18 | 0 | – | – |
| FMAT | 1× | 62 | -0.81 | 0.89 | 0 | – | – |
| FMAT | 2× | 63 | -1.60 | 0.79 | 0 | – | – |
| FMAT | 4× | 63 | -3.17 | 0.65 | 0 | – | – |
| FMAT | 8× | 63 | -6.28 | 0.47 | 0 | – | – |
| FMC | 1× | 175 | 12.51 | 1.42 | 0 | – | – |
| FMC | 2× | 175 | 10.69 | 1.34 | 0 | – | – |
| FMC | 4× | 175 | 7.01 | 1.21 | 0 | – | – |
| FMC | 8× | 175 | -0.18 | 1.00 | 0 | – | – |
| FMX | 1× | 168 | 4.66 | 1.22 | 0 | – | – |
| FMX | 2× | 168 | 2.87 | 1.13 | 0 | – | – |
| FMX | 4× | 168 | -0.68 | 0.97 | 0 | – | – |
| FMX | 8× | 168 | -7.69 | 0.75 | 0 | – | – |
| FNCL | 1× | 97 | -0.51 | 0.95 | 0 | – | – |
| FNCL | 2× | 97 | -1.68 | 0.86 | 0 | – | – |
| FNCL | 4× | 97 | -4.00 | 0.71 | 0 | – | – |
| FNCL | 8× | 97 | -8.61 | 0.52 | 0 | – | – |
| FNK | 1× | 31 | 2.77 | 1.74 | 0 | – | – |
| FNK | 2× | 31 | 2.38 | 1.58 | 0 | – | – |
| FNK | 4× | 31 | 1.60 | 1.34 | 0 | – | – |
| FNK | 8× | 32 | -0.06 | 0.99 | 0 | – | – |
| FNX | 1× | 105 | -3.55 | 0.75 | 0 | – | – |
| FNX | 2× | 105 | -4.66 | 0.69 | 0 | – | – |
| FNX | 4× | 106 | -6.91 | 0.59 | 0 | – | – |
| FNX | 8× | 110 | -11.67 | 0.44 | 0 | – | – |
| FNY | 1× | 48 | -3.42 | 0.60 | 0 | – | – |
| FNY | 2× | 48 | -3.94 | 0.56 | 0 | – | – |
| FNY | 4× | 50 | -5.09 | 0.49 | 0 | – | – |
| FNY | 8× | 51 | -7.34 | 0.39 | 0 | – | – |
| FOR | 1× | 20 | -1.78 | 0.79 | 0 | – | – |
| FOR | 2× | 20 | -2.18 | 0.75 | 0 | – | – |
| FOR | 4× | 20 | -2.97 | 0.68 | 0 | – | – |
| FOR | 8× | 20 | -4.52 | 0.56 | 0 | – | – |
| FPA | 1× | 3 | -0.12 | 0.37 | 0 | – | – |
| FPA | 2× | 3 | -0.15 | 0.26 | 0 | – | – |
| FPA | 4× | 3 | -0.21 | 0.17 | 0 | – | – |
| FPA | 8× | 3 | -0.34 | 0.08 | 0 | – | – |
| FPXI | 1× | 78 | -5.71 | 0.37 | 0 | – | – |
| FPXI | 2× | 78 | -6.70 | 0.32 | 0 | – | – |
| FPXI | 4× | 79 | -8.73 | 0.25 | 0 | – | – |
| FPXI | 8× | 80 | -12.81 | 0.17 | 0 | – | – |
| FQAL | 1× | 43 | 3.30 | 1.80 | 0 | – | – |
| FQAL | 2× | 44 | 2.74 | 1.61 | 0 | – | – |
| FQAL | 4× | 44 | 1.67 | 1.32 | 0 | – | – |
| FQAL | 8× | 46 | -0.67 | 0.91 | 0 | – | – |
| FR | 1× | 171 | 12.27 | 1.62 | 0 | – | – |
| FR | 2× | 171 | 10.00 | 1.47 | 0 | – | – |
| FR | 4× | 171 | 5.53 | 1.22 | 0 | – | – |
| FR | 8× | 171 | -3.32 | 0.90 | 0 | – | – |
| FRA | 1× | 74 | 1.35 | 1.26 | 0 | – | – |
| FRA | 2× | 74 | -0.44 | 0.93 | 0 | – | – |
| FRA | 4× | 74 | -3.97 | 0.58 | 0 | – | – |
| FRA | 8× | 74 | -10.89 | 0.28 | 0 | – | – |
| FRI | 1× | 79 | 3.92 | 1.39 | 0 | – | – |
| FRI | 2× | 79 | 2.67 | 1.24 | 0 | – | – |
| FRI | 4× | 81 | 0.02 | 1.00 | 0 | – | – |
| FRI | 8× | 81 | -5.07 | 0.70 | 0 | – | – |
| FTI | 1× | 149 | 14.92 | 1.40 | 0 | – | – |
| FTI | 2× | 149 | 11.24 | 1.28 | 0 | – | – |
| FTI | 4× | 149 | 3.97 | 1.09 | 0 | – | – |
| FTI | 8× | 149 | -10.22 | 0.82 | 0 | – | – |
| FTSM | 1× | 16 | -0.26 | 0.05 | 0 | – | – |
| FTSM | 2× | 16 | -0.43 | 0.01 | 0 | – | – |
| FTSM | 4× | 16 | -0.78 | 0.00 | 0 | – | – |
| FTSM | 8× | 16 | -1.48 | 0.00 | 0 | – | – |
| FTXL | 1× | 40 | -4.01 | 0.53 | 0 | – | – |
| FTXL | 2× | 40 | -4.45 | 0.50 | 0 | – | – |
| FTXL | 4× | 40 | -5.33 | 0.45 | 0 | – | – |
| FTXL | 8× | 42 | -7.26 | 0.36 | 0 | – | – |
| FUTY | 1× | 73 | 3.15 | 1.48 | 0 | – | – |
| FUTY | 2× | 73 | 2.23 | 1.30 | 0 | – | – |
| FUTY | 4× | 73 | 0.36 | 1.04 | 0 | – | – |
| FUTY | 8× | 73 | -3.33 | 0.72 | 0 | – | – |
| FVC | 1× | 31 | -0.59 | 0.83 | 0 | – | – |
| FVC | 2× | 31 | -1.02 | 0.74 | 0 | – | – |
| FVC | 4× | 31 | -1.88 | 0.59 | 0 | – | – |
| FVC | 8× | 31 | -3.59 | 0.40 | 0 | – | – |
| FVD | 1× | 171 | -0.26 | 0.98 | 0 | – | – |
| FVD | 2× | 171 | -2.59 | 0.85 | 0 | – | – |
| FVD | 4× | 171 | -7.22 | 0.66 | 0 | – | – |
| FVD | 8× | 172 | -16.45 | 0.42 | 0 | – | – |
| FXD | 1× | 100 | 6.02 | 1.45 | 0 | – | – |
| FXD | 2× | 100 | 4.81 | 1.33 | 0 | – | – |
| FXD | 4× | 100 | 2.40 | 1.15 | 0 | – | – |
| FXD | 8× | 101 | -2.46 | 0.88 | 0 | – | – |
| FXN | 1× | 121 | 5.65 | 1.24 | 0 | – | – |
| FXN | 2× | 121 | 2.33 | 1.09 | 0 | – | – |
| FXN | 4× | 122 | -4.40 | 0.86 | 0 | – | – |
| FXN | 8× | 123 | -17.54 | 0.60 | 0 | – | – |
| FXO | 1× | 105 | -5.23 | 0.72 | 0 | – | – |
| FXO | 2× | 105 | -6.65 | 0.66 | 0 | – | – |
| FXO | 4× | 106 | -9.53 | 0.57 | 0 | – | – |
| FXO | 8× | 108 | -15.37 | 0.44 | 0 | – | – |
| FXR | 1× | 110 | 2.65 | 1.18 | 0 | – | – |
| FXR | 2× | 110 | 1.32 | 1.09 | 0 | – | – |
| FXR | 4× | 110 | -1.32 | 0.93 | 0 | – | – |
| FXR | 8× | 111 | -6.65 | 0.70 | 0 | – | – |
| FXU | 1× | 102 | -1.97 | 0.82 | 0 | – | – |
| FXU | 2× | 103 | -3.48 | 0.72 | 0 | – | – |
| FXU | 4× | 105 | -6.58 | 0.56 | 0 | – | – |
| FXU | 8× | 105 | -12.59 | 0.38 | 0 | – | – |
| FYT | 1× | 47 | -2.13 | 0.68 | 0 | – | – |
| FYT | 2× | 47 | -2.69 | 0.63 | 0 | – | – |
| FYT | 4× | 49 | -3.93 | 0.53 | 0 | – | – |
| FYT | 8× | 49 | -6.29 | 0.40 | 0 | – | – |
| FYX | 1× | 105 | 7.50 | 1.53 | 0 | – | – |
| FYX | 2× | 105 | 6.34 | 1.42 | 0 | – | – |
| FYX | 4× | 106 | 3.98 | 1.24 | 0 | – | – |
| FYX | 8× | 107 | -0.72 | 0.96 | 0 | – | – |
| G | 1× | 129 | 5.98 | 1.31 | 0 | – | – |
| G | 2× | 129 | 4.26 | 1.21 | 0 | – | – |
| G | 4× | 129 | 0.86 | 1.04 | 0 | – | – |
| G | 8× | 130 | -6.00 | 0.79 | 0 | – | – |
| GAB | 1× | 122 | -0.63 | 0.97 | 0 | – | – |
| GAB | 2× | 122 | -5.75 | 0.77 | 0 | – | – |
| GAB | 4× | 122 | -15.83 | 0.53 | 0 | – | – |
| GAB | 8× | 122 | -35.29 | 0.30 | 0 | – | – |
| GATX | 1× | 54 | -3.85 | 0.55 | 0 | – | – |
| GATX | 2× | 54 | -4.38 | 0.52 | 0 | – | – |
| GATX | 4× | 54 | -5.44 | 0.46 | 0 | – | – |
| GATX | 8× | 54 | -7.56 | 0.37 | 0 | – | – |
| GCO | 1× | 175 | 29.70 | 1.69 | 0 | – | – |
| GCO | 2× | 176 | 27.11 | 1.60 | 0 | – | – |
| GCO | 4× | 177 | 21.91 | 1.45 | 0 | – | – |
| GCO | 8× | 179 | 11.52 | 1.20 | 0 | – | – |
| GDV | 1× | 176 | -2.78 | 0.87 | 0 | – | – |
| GDV | 2× | 176 | -5.80 | 0.77 | 0 | – | – |
| GDV | 4× | 177 | -11.86 | 0.60 | 0 | – | – |
| GDV | 8× | 177 | -23.65 | 0.41 | 0 | – | – |
| GDXJ | 1× | 193 | 7.15 | 1.22 | 0 | – | – |
| GDXJ | 2× | 193 | 4.61 | 1.14 | 0 | – | – |
| GDXJ | 4× | 193 | -0.42 | 0.99 | 0 | – | – |
| GDXJ | 8× | 194 | -10.43 | 0.77 | 0 | – | – |
| GE | 1× | 113 | 0.78 | 1.05 | 0 | – | – |
| GE | 2× | 113 | -0.37 | 0.98 | 0 | – | – |
| GE | 4× | 113 | -2.66 | 0.85 | 0 | – | – |
| GE | 8× | 113 | -7.15 | 0.67 | 0 | – | – |
| GGG | 1× | 165 | -2.40 | 0.90 | 0 | – | – |
| GGG | 2× | 166 | -4.31 | 0.83 | 0 | – | – |
| GGG | 4× | 166 | -8.09 | 0.71 | 0 | – | – |
| GGG | 8× | 166 | -15.54 | 0.55 | 0 | – | – |
| GHC | 1× | 39 | 4.21 | 1.88 | 0 | – | – |
| GHC | 2× | 39 | 3.84 | 1.76 | 0 | – | – |
| GHC | 4× | 39 | 3.10 | 1.55 | 0 | – | – |
| GHC | 8× | 39 | 1.60 | 1.24 | 0 | – | – |
| GKOS | 1× | 96 | -2.20 | 0.89 | 0 | – | – |
| GKOS | 2× | 97 | -3.36 | 0.84 | 0 | – | – |
| GKOS | 4× | 97 | -5.65 | 0.75 | 0 | – | – |
| GKOS | 8× | 97 | -10.18 | 0.62 | 0 | – | – |
| GLD | 1× | 124 | 0.73 | 1.07 | 0 | – | – |
| GLD | 2× | 124 | -0.51 | 0.96 | 0 | – | – |
| GLD | 4× | 124 | -2.95 | 0.78 | 0 | – | – |
| GLD | 8× | 124 | -7.87 | 0.55 | 0 | – | – |
| GLL | 1× | 120 | -1.75 | 0.91 | 0 | – | – |
| GLL | 2× | 120 | -3.41 | 0.84 | 0 | – | – |
| GLL | 4× | 121 | -6.77 | 0.72 | 0 | – | – |
| GLL | 8× | 122 | -13.47 | 0.55 | 0 | – | – |
| GLNG | 1× | 69 | 3.22 | 1.20 | 0 | – | – |
| GLNG | 2× | 69 | 1.90 | 1.11 | 0 | – | – |
| GLNG | 4× | 69 | -0.71 | 0.96 | 0 | – | – |
| GLNG | 8× | 69 | -5.83 | 0.75 | 0 | – | – |
| GMOM | 1× | 20 | -1.63 | 0.47 | 0 | – | – |
| GMOM | 2× | 20 | -1.93 | 0.42 | 0 | – | – |
| GMOM | 4× | 20 | -2.53 | 0.34 | 0 | – | – |
| GMOM | 8× | 21 | -3.85 | 0.23 | 0 | – | – |
| GNRC | 1× | 125 | 1.19 | 1.04 | 0 | – | – |
| GNRC | 2× | 125 | -0.12 | 1.00 | 0 | – | – |
| GNRC | 4× | 125 | -2.58 | 0.92 | 0 | – | – |
| GNRC | 8× | 125 | -7.56 | 0.80 | 0 | – | – |
| GNTX | 1× | 68 | -3.19 | 0.64 | 0 | – | – |
| GNTX | 2× | 68 | -4.16 | 0.57 | 0 | – | – |
| GNTX | 4× | 68 | -6.06 | 0.47 | 0 | – | – |
| GNTX | 8× | 68 | -9.82 | 0.33 | 0 | – | – |
| GOAU | 1× | 41 | -4.49 | 0.32 | 0 | – | – |
| GOAU | 2× | 41 | -5.33 | 0.28 | 0 | – | – |
| GOAU | 4× | 41 | -7.00 | 0.22 | 0 | – | – |
| GOAU | 8× | 43 | -10.63 | 0.14 | 0 | – | – |
| GOGL | 1× | 56 | -6.59 | 0.63 | 0 | – | – |
| GOGL | 2× | 56 | -8.26 | 0.57 | 0 | – | – |
| GOGL | 4× | 56 | -11.58 | 0.47 | 0 | – | – |
| GOGL | 8× | 56 | -18.12 | 0.35 | 0 | – | – |
| GOLD | 1× | 248 | 1.58 | 1.04 | 0 | – | – |
| GOLD | 2× | 248 | -2.82 | 0.94 | 0 | – | – |
| GOLD | 4× | 248 | -11.47 | 0.78 | 0 | – | – |
| GOLD | 8× | 248 | -28.30 | 0.57 | 0 | – | – |
| GOOG | 1× | 201 | 17.15 | 1.63 | 0 | – | – |
| GOOG | 2× | 201 | 14.94 | 1.52 | 0 | – | – |
| GOOG | 4× | 201 | 10.62 | 1.33 | 0 | – | – |
| GOOG | 8× | 201 | 2.05 | 1.05 | 0 | – | – |
| GPRE | 1× | 82 | 10.12 | 1.45 | 0 | – | – |
| GPRE | 2× | 83 | 8.82 | 1.38 | 0 | – | – |
| GPRE | 4× | 83 | 6.29 | 1.25 | 0 | – | – |
| GPRE | 8× | 83 | 1.28 | 1.04 | 0 | – | – |
| GPRO | 1× | 181 | 2.83 | 1.06 | 0 | – | – |
| GPRO | 2× | 181 | -5.58 | 0.90 | 0 | – | – |
| GPRO | 4× | 181 | -21.93 | 0.69 | 0 | – | – |
| GPRO | 8× | 182 | -53.14 | 0.46 | 0 | – | – |
| GRID | 1× | 89 | 1.78 | 1.22 | 0 | – | – |
| GRID | 2× | 89 | 0.86 | 1.10 | 0 | – | – |
| GRID | 4× | 91 | -1.03 | 0.90 | 0 | – | – |
| GRID | 8× | 93 | -4.87 | 0.64 | 0 | – | – |
| GRNB | 1× | 97 | -2.20 | 0.53 | 0 | – | – |
| GRNB | 2× | 97 | -3.74 | 0.37 | 0 | – | – |
| GRNB | 4× | 97 | -6.79 | 0.20 | 0 | – | – |
| GRNB | 8× | 100 | -13.20 | 0.07 | 0 | – | – |
| GSAT | 1× | 110 | 475.10 | 6.71 | 0 | – | – |
| GSAT | 2× | 110 | 443.92 | 5.59 | 0 | – | – |
| GSAT | 4× | 110 | 387.92 | 4.16 | 0 | – | – |
| GSAT | 8× | 110 | 295.88 | 2.71 | 0 | – | – |
| GSEW | 1× | 36 | 2.04 | 1.63 | 0 | – | – |
| GSEW | 2× | 37 | 1.61 | 1.45 | 0 | – | – |
| GSEW | 4× | 37 | 0.77 | 1.18 | 0 | – | – |
| GSEW | 8× | 38 | -1.00 | 0.83 | 0 | – | – |
| GT | 1× | 187 | 4.92 | 1.12 | 0 | – | – |
| GT | 2× | 187 | 0.70 | 1.02 | 0 | – | – |
| GT | 4× | 187 | -7.63 | 0.85 | 0 | – | – |
| GT | 8× | 187 | -23.86 | 0.62 | 0 | – | – |
| GTES | 1× | 69 | -0.10 | 0.99 | 0 | – | – |
| GTES | 2× | 69 | -1.81 | 0.88 | 0 | – | – |
| GTES | 4× | 69 | -5.21 | 0.70 | 0 | – | – |
| GTES | 8× | 69 | -11.93 | 0.49 | 0 | – | – |
| GUNR | 1× | 41 | 4.39 | 2.10 | 0 | – | – |
| GUNR | 2× | 41 | 3.85 | 1.88 | 0 | – | – |
| GUNR | 4× | 41 | 2.78 | 1.53 | 0 | – | – |
| GUNR | 8× | 41 | 0.64 | 1.09 | 0 | – | – |
| GURU | 1× | 20 | 1.41 | 1.28 | 0 | – | – |
| GURU | 2× | 20 | 1.14 | 1.22 | 0 | – | – |
| GURU | 4× | 20 | 0.62 | 1.11 | 0 | – | – |
| GURU | 8× | 20 | -0.43 | 0.93 | 0 | – | – |
| GVA | 1× | 169 | -8.58 | 0.74 | 0 | – | – |
| GVA | 2× | 170 | -10.83 | 0.69 | 0 | – | – |
| GVA | 4× | 170 | -15.29 | 0.60 | 0 | – | – |
| GVA | 8× | 170 | -24.01 | 0.47 | 0 | – | – |
| H | 1× | 88 | 11.86 | 1.67 | 0 | – | – |
| H | 2× | 88 | 10.90 | 1.59 | 0 | – | – |
| H | 4× | 88 | 9.07 | 1.46 | 0 | – | – |
| H | 8× | 88 | 5.39 | 1.24 | 0 | – | – |
| HAP | 1× | 47 | -1.00 | 0.86 | 0 | – | – |
| HAP | 2× | 47 | -1.59 | 0.79 | 0 | – | – |
| HAP | 4× | 48 | -2.83 | 0.67 | 0 | – | – |
| HAP | 8× | 49 | -5.34 | 0.50 | 0 | – | – |
| HCM | 1× | 104 | 0.05 | 1.00 | 0 | – | – |
| HCM | 2× | 104 | -1.89 | 0.94 | 0 | – | – |
| HCM | 4× | 104 | -5.75 | 0.84 | 0 | – | – |
| HCM | 8× | 104 | -13.35 | 0.68 | 0 | – | – |
| HDB | 1× | 192 | -1.21 | 0.95 | 0 | – | – |
| HDB | 2× | 192 | -3.40 | 0.87 | 0 | – | – |
| HDB | 4× | 192 | -7.76 | 0.74 | 0 | – | – |
| HDB | 8× | 193 | -16.42 | 0.56 | 0 | – | – |
| HDEF | 1× | 21 | -1.66 | 0.37 | 0 | – | – |
| HDEF | 2× | 21 | -2.03 | 0.32 | 0 | – | – |
| HDEF | 4× | 21 | -2.77 | 0.25 | 0 | – | – |
| HDEF | 8× | 21 | -4.24 | 0.16 | 0 | – | – |
| HDV | 1× | 134 | -3.96 | 0.69 | 0 | – | – |
| HDV | 2× | 135 | -5.32 | 0.61 | 0 | – | – |
| HDV | 4× | 135 | -8.02 | 0.50 | 0 | – | – |
| HDV | 8× | 135 | -13.35 | 0.36 | 0 | – | – |
| HE | 1× | 80 | 0.01 | 1.00 | 0 | – | – |
| HE | 2× | 80 | -1.10 | 0.91 | 0 | – | – |
| HE | 4× | 81 | -3.33 | 0.77 | 0 | – | – |
| HE | 8× | 81 | -7.70 | 0.58 | 0 | – | – |
| HEI | 1× | 126 | 5.45 | 1.26 | 0 | – | – |
| HEI | 2× | 126 | 4.14 | 1.19 | 0 | – | – |
| HEI | 4× | 126 | 1.59 | 1.07 | 0 | – | – |
| HEI | 8× | 126 | -3.42 | 0.88 | 0 | – | – |
| HGV | 1× | 70 | -5.22 | 0.56 | 0 | – | – |
| HGV | 2× | 70 | -6.10 | 0.52 | 0 | – | – |
| HGV | 4× | 70 | -7.86 | 0.45 | 0 | – | – |
| HGV | 8× | 70 | -11.34 | 0.35 | 0 | – | – |
| HLF | 1× | 211 | -9.33 | 0.78 | 0 | – | – |
| HLF | 2× | 211 | -12.53 | 0.73 | 0 | – | – |
| HLF | 4× | 211 | -18.86 | 0.63 | 0 | – | – |
| HLF | 8× | 212 | -31.27 | 0.49 | 0 | – | – |
| HLI | 1× | 63 | 4.70 | 1.55 | 0 | – | – |
| HLI | 2× | 63 | 4.06 | 1.45 | 0 | – | – |
| HLI | 4× | 63 | 2.76 | 1.27 | 0 | – | – |
| HLI | 8× | 63 | 0.21 | 1.02 | 0 | – | – |
| HMN | 1× | 204 | 0.67 | 1.03 | 0 | – | – |
| HMN | 2× | 205 | -2.02 | 0.93 | 0 | – | – |
| HMN | 4× | 205 | -7.34 | 0.77 | 0 | – | – |
| HMN | 8× | 205 | -17.76 | 0.56 | 0 | – | – |
| HOG | 1× | 60 | 3.28 | 1.33 | 0 | – | – |
| HOG | 2× | 60 | 2.45 | 1.23 | 0 | – | – |
| HOG | 4× | 60 | 0.81 | 1.07 | 0 | – | – |
| HOG | 8× | 60 | -2.44 | 0.83 | 0 | – | – |
| HON | 1× | 131 | -2.18 | 0.87 | 0 | – | – |
| HON | 2× | 131 | -3.46 | 0.80 | 0 | – | – |
| HON | 4× | 131 | -6.03 | 0.70 | 0 | – | – |
| HON | 8× | 131 | -11.15 | 0.55 | 0 | – | – |
| HP | 1× | 170 | 17.56 | 1.41 | 0 | – | – |
| HP | 2× | 170 | 15.07 | 1.34 | 0 | – | – |
| HP | 4× | 170 | 10.13 | 1.21 | 0 | – | – |
| HP | 8× | 170 | 0.43 | 1.01 | 0 | – | – |
| HQH | 1× | 152 | -0.64 | 0.96 | 0 | – | – |
| HQH | 2× | 152 | -3.37 | 0.83 | 0 | – | – |
| HQH | 4× | 152 | -8.78 | 0.64 | 0 | – | – |
| HQH | 8× | 153 | -19.57 | 0.42 | 0 | – | – |
| HRTX | 1× | 118 | -14.71 | 0.63 | 0 | – | – |
| HRTX | 2× | 118 | -22.80 | 0.52 | 0 | – | – |
| HRTX | 4× | 118 | -38.44 | 0.38 | 0 | – | – |
| HRTX | 8× | 118 | -67.68 | 0.23 | 0 | – | – |
| HRZN | 1× | 61 | -4.28 | 0.56 | 0 | – | – |
| HRZN | 2× | 61 | -5.69 | 0.48 | 0 | – | – |
| HRZN | 4× | 62 | -8.58 | 0.37 | 0 | – | – |
| HRZN | 8× | 62 | -14.19 | 0.24 | 0 | – | – |
| HSIC | 1× | 163 | 6.24 | 1.26 | 0 | – | – |
| HSIC | 2× | 164 | 4.43 | 1.17 | 0 | – | – |
| HSIC | 4× | 164 | 0.85 | 1.03 | 0 | – | – |
| HSIC | 8× | 164 | -6.20 | 0.82 | 0 | – | – |
| HTH | 1× | 69 | -0.36 | 0.97 | 0 | – | – |
| HTH | 2× | 69 | -1.36 | 0.90 | 0 | – | – |
| HTH | 4× | 69 | -3.35 | 0.78 | 0 | – | – |
| HTH | 8× | 69 | -7.28 | 0.61 | 0 | – | – |
| HTHT | 1× | 103 | 15.75 | 1.64 | 0 | – | – |
| HTHT | 2× | 103 | 14.31 | 1.55 | 0 | – | – |
| HTHT | 4× | 104 | 11.38 | 1.40 | 0 | – | – |
| HTHT | 8× | 104 | 5.68 | 1.17 | 0 | – | – |
| HUBG | 1× | 69 | -10.94 | 0.37 | 0 | – | – |
| HUBG | 2× | 69 | -12.04 | 0.34 | 0 | – | – |
| HUBG | 4× | 69 | -14.22 | 0.30 | 0 | – | – |
| HUBG | 8× | 69 | -18.49 | 0.24 | 0 | – | – |
| HUBS | 1× | 70 | 5.19 | 1.28 | 0 | – | – |
| HUBS | 2× | 70 | 4.52 | 1.23 | 0 | – | – |
| HUBS | 4× | 70 | 3.17 | 1.15 | 0 | – | – |
| HUBS | 8× | 70 | 0.47 | 1.02 | 0 | – | – |
| HUN | 1× | 179 | 1.73 | 1.05 | 0 | – | – |
| HUN | 2× | 179 | -1.16 | 0.97 | 0 | – | – |
| HUN | 4× | 179 | -6.89 | 0.84 | 0 | – | – |
| HUN | 8× | 179 | -18.15 | 0.65 | 0 | – | – |
| IAI | 1× | 102 | 2.61 | 1.20 | 0 | – | – |
| IAI | 2× | 103 | 1.52 | 1.11 | 0 | – | – |
| IAI | 4× | 105 | -0.73 | 0.95 | 0 | – | – |
| IAI | 8× | 106 | -5.21 | 0.73 | 0 | – | – |
| IAT | 1× | 146 | -7.70 | 0.66 | 0 | – | – |
| IAT | 2× | 146 | -9.49 | 0.61 | 0 | – | – |
| IAT | 4× | 146 | -13.02 | 0.52 | 0 | – | – |
| IAT | 8× | 146 | -19.98 | 0.40 | 0 | – | – |
| IBB | 1× | 241 | -2.53 | 0.92 | 0 | – | – |
| IBB | 2× | 241 | -4.91 | 0.85 | 0 | – | – |
| IBB | 4× | 242 | -9.65 | 0.73 | 0 | – | – |
| IBB | 8× | 242 | -19.02 | 0.56 | 0 | – | – |
| IBD | 1× | 14 | 0.76 | 2.75 | 0 | – | – |
| IBD | 2× | 14 | 0.53 | 1.96 | 0 | – | – |
| IBD | 4× | 14 | 0.06 | 1.07 | 0 | – | – |
| IBD | 8× | 14 | -0.87 | 0.43 | 0 | – | – |
| IBKR | 1× | 0 | 0.00 | – | 0 | – | – |
| IBKR | 2× | 0 | 0.00 | – | 0 | – | – |
| IBKR | 4× | 0 | 0.00 | – | 0 | – | – |
| IBKR | 8× | 0 | 0.00 | – | 0 | – | – |
| ICE | 1× | 60 | -3.78 | 0.54 | 0 | – | – |
| ICE | 2× | 60 | -4.37 | 0.50 | 0 | – | – |
| ICE | 4× | 60 | -5.56 | 0.43 | 0 | – | – |
| ICE | 8× | 60 | -7.91 | 0.33 | 0 | – | – |
| ICLR | 1× | 109 | 0.71 | 1.03 | 0 | – | – |
| ICLR | 2× | 109 | -0.39 | 0.98 | 0 | – | – |
| ICLR | 4× | 109 | -2.49 | 0.89 | 0 | – | – |
| ICLR | 8× | 109 | -6.74 | 0.75 | 0 | – | – |
| IDA | 1× | 134 | 9.77 | 1.70 | 0 | – | – |
| IDA | 2× | 134 | 8.39 | 1.55 | 0 | – | – |
| IDA | 4× | 134 | 5.64 | 1.32 | 0 | – | – |
| IDA | 8× | 134 | 0.12 | 1.01 | 0 | – | – |
| IDCC | 1× | 39 | -1.06 | 0.82 | 0 | – | – |
| IDCC | 2× | 39 | -1.50 | 0.76 | 0 | – | – |
| IDCC | 4× | 39 | -2.38 | 0.66 | 0 | – | – |
| IDCC | 8× | 39 | -4.10 | 0.51 | 0 | – | – |
| IDEV | 1× | 69 | -1.21 | 0.84 | 0 | – | – |
| IDEV | 2× | 69 | -1.99 | 0.76 | 0 | – | – |
| IDEV | 4× | 69 | -3.54 | 0.63 | 0 | – | – |
| IDEV | 8× | 69 | -6.63 | 0.46 | 0 | – | – |
| IDT | 1× | 0 | 0.00 | – | 0 | – | – |
| IDT | 2× | 0 | 0.00 | – | 0 | – | – |
| IDT | 4× | 0 | 0.00 | – | 0 | – | – |
| IDT | 8× | 0 | 0.00 | – | 0 | – | – |
| IDU | 1× | 131 | 11.47 | 2.14 | 0 | – | – |
| IDU | 2× | 131 | 10.12 | 1.91 | 0 | – | – |
| IDU | 4× | 131 | 7.37 | 1.56 | 0 | – | – |
| IDU | 8× | 132 | 1.90 | 1.11 | 0 | – | – |
| IDXX | 1× | 131 | 1.94 | 1.07 | 0 | – | – |
| IDXX | 2× | 131 | 0.64 | 1.02 | 0 | – | – |
| IDXX | 4× | 131 | -1.92 | 0.94 | 0 | – | – |
| IDXX | 8× | 131 | -7.02 | 0.79 | 0 | – | – |
| IEFA | 1× | 95 | 1.71 | 1.18 | 0 | – | – |
| IEFA | 2× | 95 | 0.65 | 1.06 | 0 | – | – |
| IEFA | 4× | 95 | -1.44 | 0.88 | 0 | – | – |
| IEFA | 8× | 95 | -5.61 | 0.64 | 0 | – | – |
| IEMG | 1× | 154 | -0.48 | 0.97 | 0 | – | – |
| IEMG | 2× | 154 | -2.28 | 0.87 | 0 | – | – |
| IEMG | 4× | 154 | -5.87 | 0.71 | 0 | – | – |
| IEMG | 8× | 156 | -13.13 | 0.49 | 0 | – | – |
| IEO | 1× | 138 | 18.62 | 1.67 | 0 | – | – |
| IEO | 2× | 138 | 16.89 | 1.58 | 0 | – | – |
| IEO | 4× | 138 | 13.44 | 1.42 | 0 | – | – |
| IEO | 8× | 138 | 6.68 | 1.18 | 0 | – | – |
| IEX | 1× | 255 | -0.78 | 0.97 | 0 | – | – |
| IEX | 2× | 255 | -3.31 | 0.90 | 0 | – | – |
| IEX | 4× | 255 | -8.34 | 0.77 | 0 | – | – |
| IEX | 8× | 255 | -18.26 | 0.58 | 0 | – | – |
| IEZ | 1× | 238 | 12.88 | 1.28 | 0 | – | – |
| IEZ | 2× | 238 | 7.73 | 1.16 | 0 | – | – |
| IEZ | 4× | 238 | -2.41 | 0.96 | 0 | – | – |
| IEZ | 8× | 238 | -22.03 | 0.69 | 0 | – | – |
| IFF | 1× | 192 | -0.75 | 0.97 | 0 | – | – |
| IFF | 2× | 192 | -2.69 | 0.91 | 0 | – | – |
| IFF | 4× | 192 | -6.53 | 0.81 | 0 | – | – |
| IFF | 8× | 192 | -14.13 | 0.65 | 0 | – | – |
| IFGL | 1× | 76 | 2.85 | 1.27 | 0 | – | – |
| IFGL | 2× | 76 | 1.60 | 1.14 | 0 | – | – |
| IFGL | 4× | 77 | -0.94 | 0.93 | 0 | – | – |
| IFGL | 8× | 79 | -6.18 | 0.67 | 0 | – | – |
| IFV | 1× | 54 | -1.21 | 0.88 | 0 | – | – |
| IFV | 2× | 54 | -2.19 | 0.79 | 0 | – | – |
| IFV | 4× | 54 | -4.13 | 0.66 | 0 | – | – |
| IFV | 8× | 55 | -8.12 | 0.48 | 0 | – | – |
| IG | 1× | 21 | -1.68 | 0.01 | 0 | – | – |
| IG | 2× | 21 | -2.05 | 0.00 | 0 | – | – |
| IG | 4× | 21 | -2.78 | 0.00 | 0 | – | – |
| IG | 8× | 21 | -4.24 | 0.00 | 0 | – | – |
| IGE | 1× | 141 | 18.60 | 1.89 | 0 | – | – |
| IGE | 2× | 141 | 16.48 | 1.74 | 0 | – | – |
| IGE | 4× | 142 | 12.22 | 1.47 | 0 | – | – |
| IGE | 8× | 142 | 3.87 | 1.12 | 0 | – | – |
| IGF | 1× | 155 | 4.00 | 1.26 | 0 | – | – |
| IGF | 2× | 156 | 2.03 | 1.12 | 0 | – | – |
| IGF | 4× | 157 | -1.90 | 0.91 | 0 | – | – |
| IGF | 8× | 157 | -9.62 | 0.63 | 0 | – | – |
| IGV | 1× | 173 | -1.30 | 0.95 | 0 | – | – |
| IGV | 2× | 173 | -2.98 | 0.89 | 0 | – | – |
| IGV | 4× | 173 | -6.42 | 0.79 | 0 | – | – |
| IGV | 8× | 173 | -13.12 | 0.63 | 0 | – | – |
| IJH | 1× | 146 | -4.16 | 0.77 | 0 | – | – |
| IJH | 2× | 146 | -5.60 | 0.71 | 0 | – | – |
| IJH | 4× | 146 | -8.44 | 0.61 | 0 | – | – |
| IJH | 8× | 146 | -14.11 | 0.47 | 0 | – | – |
| IJJ | 1× | 201 | -7.58 | 0.68 | 0 | – | – |
| IJJ | 2× | 202 | -9.58 | 0.62 | 0 | – | – |
| IJJ | 4× | 202 | -13.52 | 0.53 | 0 | – | – |
| IJJ | 8× | 202 | -21.36 | 0.40 | 0 | – | – |
| IJS | 1× | 165 | -0.90 | 0.95 | 0 | – | – |
| IJS | 2× | 165 | -2.57 | 0.87 | 0 | – | – |
| IJS | 4× | 165 | -5.84 | 0.75 | 0 | – | – |
| IJS | 8× | 165 | -12.31 | 0.56 | 0 | – | – |
| ILF | 1× | 0 | 0.00 | – | 0 | – | – |
| ILF | 2× | 0 | 0.00 | – | 0 | – | – |
| ILF | 4× | 0 | 0.00 | – | 0 | – | – |
| ILF | 8× | 0 | 0.00 | – | 0 | – | – |
| IMTM | 1× | 60 | -0.55 | 0.92 | 0 | – | – |
| IMTM | 2× | 60 | -1.41 | 0.81 | 0 | – | – |
| IMTM | 4× | 60 | -3.12 | 0.66 | 0 | – | – |
| IMTM | 8× | 60 | -6.52 | 0.46 | 0 | – | – |
| IMXI | 1× | 35 | -3.46 | 0.68 | 0 | – | – |
| IMXI | 2× | 35 | -4.03 | 0.64 | 0 | – | – |
| IMXI | 4× | 35 | -5.20 | 0.57 | 0 | – | – |
| IMXI | 8× | 35 | -7.50 | 0.46 | 0 | – | – |
| INCO | 1× | 18 | -0.88 | 0.71 | 0 | – | – |
| INCO | 2× | 18 | -1.11 | 0.65 | 0 | – | – |
| INCO | 4× | 18 | -1.56 | 0.56 | 0 | – | – |
| INCO | 8× | 18 | -2.47 | 0.42 | 0 | – | – |
| INCY | 1× | 184 | -12.53 | 0.66 | 0 | – | – |
| INCY | 2× | 184 | -14.43 | 0.63 | 0 | – | – |
| INCY | 4× | 184 | -18.19 | 0.56 | 0 | – | – |
| INCY | 8× | 185 | -25.74 | 0.47 | 0 | – | – |
| INDL | 1× | 47 | 10.20 | 1.74 | 0 | – | – |
| INDL | 2× | 47 | 9.59 | 1.67 | 0 | – | – |
| INDL | 4× | 47 | 8.43 | 1.55 | 0 | – | – |
| INDL | 8× | 47 | 6.09 | 1.36 | 0 | – | – |
| INDY | 1× | 61 | 0.39 | 1.05 | 0 | – | – |
| INDY | 2× | 61 | -0.38 | 0.95 | 0 | – | – |
| INDY | 4× | 61 | -1.90 | 0.79 | 0 | – | – |
| INDY | 8× | 61 | -4.92 | 0.57 | 0 | – | – |
| INFY | 1× | 27 | 1.00 | 1.32 | 0 | – | – |
| INFY | 2× | 27 | 0.47 | 1.13 | 0 | – | – |
| INFY | 4× | 27 | -0.59 | 0.87 | 0 | – | – |
| INFY | 8× | 27 | -2.67 | 0.56 | 0 | – | – |
| INGR | 1× | 134 | 1.45 | 1.07 | 0 | – | – |
| INGR | 2× | 134 | 0.07 | 1.00 | 0 | – | – |
| INGR | 4× | 134 | -2.65 | 0.88 | 0 | – | – |
| INGR | 8× | 135 | -8.17 | 0.70 | 0 | – | – |
| INN | 1× | 114 | 26.94 | 1.76 | 0 | – | – |
| INN | 2× | 114 | 22.70 | 1.58 | 0 | – | – |
| INN | 4× | 114 | 14.35 | 1.32 | 0 | – | – |
| INN | 8× | 114 | -1.94 | 0.97 | 0 | – | – |
| INO | 1× | 187 | -11.83 | 0.82 | 0 | – | – |
| INO | 2× | 187 | -15.11 | 0.78 | 0 | – | – |
| INO | 4× | 187 | -21.62 | 0.71 | 0 | – | – |
| INO | 8× | 187 | -34.12 | 0.60 | 0 | – | – |
| INVH | 1× | 54 | -1.92 | 0.79 | 0 | – | – |
| INVH | 2× | 54 | -2.66 | 0.73 | 0 | – | – |
| INVH | 4× | 54 | -4.14 | 0.62 | 0 | – | – |
| INVH | 8× | 54 | -7.10 | 0.47 | 0 | – | – |
| IOO | 1× | 60 | 0.63 | 1.13 | 0 | – | – |
| IOO | 2× | 60 | -0.02 | 1.00 | 0 | – | – |
| IOO | 4× | 60 | -1.31 | 0.80 | 0 | – | – |
| IOO | 8× | 60 | -3.88 | 0.56 | 0 | – | – |
| IOT | 1× | 37 | -6.07 | 0.46 | 0 | – | – |
| IOT | 2× | 37 | -6.81 | 0.43 | 0 | – | – |
| IOT | 4× | 38 | -8.38 | 0.38 | 0 | – | – |
| IOT | 8× | 38 | -11.42 | 0.30 | 0 | – | – |
| IPO | 1× | 59 | -5.47 | 0.63 | 0 | – | – |
| IPO | 2× | 59 | -6.25 | 0.59 | 0 | – | – |
| IPO | 4× | 59 | -7.81 | 0.53 | 0 | – | – |
| IPO | 8× | 59 | -10.89 | 0.44 | 0 | – | – |
| IQDY | 1× | 18 | -2.22 | 0.30 | 0 | – | – |
| IQDY | 2× | 18 | -2.50 | 0.27 | 0 | – | – |
| IQDY | 4× | 19 | -3.13 | 0.21 | 0 | – | – |
| IQDY | 8× | 19 | -4.31 | 0.13 | 0 | – | – |
| IQLT | 1× | 0 | 0.00 | – | 0 | – | – |
| IQLT | 2× | 0 | 0.00 | – | 0 | – | – |
| IQLT | 4× | 0 | 0.00 | – | 0 | – | – |
| IQLT | 8× | 0 | 0.00 | – | 0 | – | – |
| IRDM | 1× | 113 | -1.61 | 0.93 | 0 | – | – |
| IRDM | 2× | 113 | -3.13 | 0.88 | 0 | – | – |
| IRDM | 4× | 113 | -6.16 | 0.78 | 0 | – | – |
| IRDM | 8× | 113 | -12.16 | 0.63 | 0 | – | – |
| IRM | 1× | 107 | 0.86 | 1.07 | 0 | – | – |
| IRM | 2× | 107 | -0.50 | 0.96 | 0 | – | – |
| IRM | 4× | 107 | -3.20 | 0.79 | 0 | – | – |
| IRM | 8× | 107 | -8.49 | 0.56 | 0 | – | – |
| IRT | 1× | 53 | -3.34 | 0.60 | 0 | – | – |
| IRT | 2× | 53 | -4.35 | 0.53 | 0 | – | – |
| IRT | 4× | 53 | -6.36 | 0.43 | 0 | – | – |
| IRT | 8× | 53 | -10.32 | 0.30 | 0 | – | – |
| ITT | 1× | 263 | 3.86 | 1.10 | 0 | – | – |
| ITT | 2× | 263 | 0.97 | 1.02 | 0 | – | – |
| ITT | 4× | 265 | -4.85 | 0.89 | 0 | – | – |
| ITT | 8× | 265 | -16.16 | 0.69 | 0 | – | – |
| IUSG | 1× | 81 | -0.42 | 0.94 | 0 | – | – |
| IUSG | 2× | 81 | -1.24 | 0.84 | 0 | – | – |
| IUSG | 4× | 81 | -2.87 | 0.69 | 0 | – | – |
| IUSG | 8× | 81 | -6.11 | 0.49 | 0 | – | – |
| IVLU | 1× | 50 | -1.69 | 0.76 | 0 | – | – |
| IVLU | 2× | 50 | -2.49 | 0.68 | 0 | – | – |
| IVLU | 4× | 50 | -4.10 | 0.55 | 0 | – | – |
| IVLU | 8× | 51 | -7.44 | 0.39 | 0 | – | – |
| IVV | 1× | 168 | 2.38 | 1.11 | 0 | – | – |
| IVV | 2× | 168 | 0.68 | 1.03 | 0 | – | – |
| IVV | 4× | 168 | -2.63 | 0.90 | 0 | – | – |
| IVV | 8× | 168 | -9.28 | 0.70 | 0 | – | – |
| IVW | 1× | 42 | -2.58 | 0.51 | 0 | – | – |
| IVW | 2× | 42 | -3.03 | 0.47 | 0 | – | – |
| IVW | 4× | 42 | -3.90 | 0.40 | 0 | – | – |
| IVW | 8× | 42 | -5.63 | 0.30 | 0 | – | – |
| IWL | 1× | 40 | -0.97 | 0.74 | 0 | – | – |
| IWL | 2× | 40 | -1.37 | 0.66 | 0 | – | – |
| IWL | 4× | 40 | -2.17 | 0.54 | 0 | – | – |
| IWL | 8× | 40 | -3.75 | 0.37 | 0 | – | – |
| IWP | 1× | 146 | -4.87 | 0.80 | 0 | – | – |
| IWP | 2× | 147 | -6.34 | 0.75 | 0 | – | – |
| IWP | 4× | 147 | -9.25 | 0.67 | 0 | – | – |
| IWP | 8× | 148 | -15.13 | 0.54 | 0 | – | – |
| IWR | 1× | 266 | -1.00 | 0.96 | 0 | – | – |
| IWR | 2× | 266 | -3.90 | 0.87 | 0 | – | – |
| IWR | 4× | 266 | -9.63 | 0.71 | 0 | – | – |
| IWR | 8× | 267 | -20.95 | 0.51 | 0 | – | – |
| IXG | 1× | 0 | 0.00 | – | 0 | – | – |
| IXG | 2× | 0 | 0.00 | – | 0 | – | – |
| IXG | 4× | 0 | 0.00 | – | 0 | – | – |
| IXG | 8× | 0 | 0.00 | – | 0 | – | – |
| IXP | 1× | 40 | 0.39 | 1.09 | 0 | – | – |
| IXP | 2× | 40 | -0.05 | 0.99 | 0 | – | – |
| IXP | 4× | 40 | -0.91 | 0.82 | 0 | – | – |
| IXP | 8× | 42 | -2.80 | 0.58 | 0 | – | – |
| IYF | 1× | 184 | 0.05 | 1.00 | 0 | – | – |
| IYF | 2× | 184 | -1.82 | 0.92 | 0 | – | – |
| IYF | 4× | 185 | -5.56 | 0.78 | 0 | – | – |
| IYF | 8× | 185 | -12.90 | 0.58 | 0 | – | – |
| IYH | 1× | 125 | 1.63 | 1.13 | 0 | – | – |
| IYH | 2× | 125 | 0.38 | 1.03 | 0 | – | – |
| IYH | 4× | 125 | -2.09 | 0.87 | 0 | – | – |
| IYH | 8× | 125 | -7.03 | 0.65 | 0 | – | – |
| IYR | 1× | 206 | 1.04 | 1.05 | 0 | – | – |
| IYR | 2× | 206 | -1.06 | 0.95 | 0 | – | – |
| IYR | 4× | 206 | -5.29 | 0.80 | 0 | – | – |
| IYR | 8× | 206 | -13.63 | 0.60 | 0 | – | – |
| IYZ | 1× | 110 | 2.72 | 1.22 | 0 | – | – |
| IYZ | 2× | 110 | 0.98 | 1.07 | 0 | – | – |
| IYZ | 4× | 110 | -2.46 | 0.85 | 0 | – | – |
| IYZ | 8× | 110 | -9.25 | 0.58 | 0 | – | – |
| IZRL | 1× | 45 | 2.25 | 1.36 | 0 | – | – |
| IZRL | 2× | 45 | 1.39 | 1.20 | 0 | – | – |
| IZRL | 4× | 47 | -0.49 | 0.94 | 0 | – | – |
| IZRL | 8× | 47 | -4.06 | 0.65 | 0 | – | – |
| JBHT | 1× | 145 | 3.35 | 1.15 | 0 | – | – |
| JBHT | 2× | 145 | 1.88 | 1.08 | 0 | – | – |
| JBHT | 4× | 145 | -1.04 | 0.96 | 0 | – | – |
| JBHT | 8× | 145 | -6.71 | 0.78 | 0 | – | – |
| JBL | 1× | 149 | 16.75 | 1.69 | 0 | – | – |
| JBL | 2× | 149 | 14.72 | 1.57 | 0 | – | – |
| JBL | 4× | 150 | 10.68 | 1.37 | 0 | – | – |
| JBL | 8× | 150 | 2.70 | 1.08 | 0 | – | – |
| JFR | 1× | 82 | -3.70 | 0.58 | 0 | – | – |
| JFR | 2× | 83 | -6.21 | 0.45 | 0 | – | – |
| JFR | 4× | 83 | -11.08 | 0.30 | 0 | – | – |
| JFR | 8× | 83 | -20.54 | 0.16 | 0 | – | – |
| JHML | 1× | 34 | -1.94 | 0.50 | 0 | – | – |
| JHML | 2× | 35 | -2.35 | 0.44 | 0 | – | – |
| JHML | 4× | 36 | -3.20 | 0.36 | 0 | – | – |
| JHML | 8× | 37 | -4.94 | 0.25 | 0 | – | – |
| JIVE | 1× | 0 | 0.00 | – | 0 | – | – |
| JIVE | 2× | 0 | 0.00 | – | 0 | – | – |
| JIVE | 4× | 0 | 0.00 | – | 0 | – | – |
| JIVE | 8× | 0 | 0.00 | – | 0 | – | – |
| JKS | 1× | 82 | 14.05 | 1.49 | 0 | – | – |
| JKS | 2× | 82 | 13.01 | 1.45 | 0 | – | – |
| JKS | 4× | 82 | 10.90 | 1.35 | 0 | – | – |
| JKS | 8× | 82 | 6.73 | 1.20 | 0 | – | – |
| JPEM | 1× | 41 | -1.23 | 0.71 | 0 | – | – |
| JPEM | 2× | 41 | -1.72 | 0.63 | 0 | – | – |
| JPEM | 4× | 42 | -2.73 | 0.51 | 0 | – | – |
| JPEM | 8× | 42 | -4.72 | 0.36 | 0 | – | – |
| JXI | 1× | 37 | 6.30 | 2.17 | 0 | – | – |
| JXI | 2× | 37 | 5.84 | 2.03 | 0 | – | – |
| JXI | 4× | 38 | 4.91 | 1.77 | 0 | – | – |
| JXI | 8× | 39 | 3.00 | 1.38 | 0 | – | – |
| KALU | 1× | 164 | -3.11 | 0.91 | 0 | – | – |
| KALU | 2× | 165 | -4.83 | 0.87 | 0 | – | – |
| KALU | 4× | 166 | -8.30 | 0.79 | 0 | – | – |
| KALU | 8× | 166 | -15.07 | 0.66 | 0 | – | – |
| KBH | 1× | 162 | 15.28 | 1.44 | 0 | – | – |
| KBH | 2× | 162 | 12.88 | 1.35 | 0 | – | – |
| KBH | 4× | 162 | 8.10 | 1.20 | 0 | – | – |
| KBH | 8× | 162 | -1.29 | 0.97 | 0 | – | – |
| KBWB | 1× | 99 | -0.54 | 0.96 | 0 | – | – |
| KBWB | 2× | 99 | -1.73 | 0.88 | 0 | – | – |
| KBWB | 4× | 99 | -4.06 | 0.76 | 0 | – | – |
| KBWB | 8× | 99 | -8.71 | 0.58 | 0 | – | – |
| KBWP | 1× | 23 | 4.23 | 2.82 | 0 | – | – |
| KBWP | 2× | 23 | 3.98 | 2.60 | 0 | – | – |
| KBWP | 4× | 23 | 3.50 | 2.24 | 0 | – | – |
| KBWP | 8× | 23 | 2.53 | 1.72 | 0 | – | – |
| KEX | 1× | 142 | -1.73 | 0.94 | 0 | – | – |
| KEX | 2× | 142 | -3.32 | 0.89 | 0 | – | – |
| KEX | 4× | 143 | -6.51 | 0.81 | 0 | – | – |
| KEX | 8× | 143 | -12.79 | 0.67 | 0 | – | – |
| KMPR | 1× | 116 | -1.88 | 0.91 | 0 | – | – |
| KMPR | 2× | 116 | -3.20 | 0.86 | 0 | – | – |
| KMPR | 4× | 116 | -5.86 | 0.77 | 0 | – | – |
| KMPR | 8× | 116 | -11.08 | 0.63 | 0 | – | – |
| KMX | 1× | 111 | -9.11 | 0.59 | 0 | – | – |
| KMX | 2× | 111 | -10.22 | 0.56 | 0 | – | – |
| KMX | 4× | 112 | -12.46 | 0.51 | 0 | – | – |
| KMX | 8× | 112 | -16.84 | 0.42 | 0 | – | – |
| KOF | 1× | 135 | -0.73 | 0.96 | 0 | – | – |
| KOF | 2× | 135 | -2.25 | 0.90 | 0 | – | – |
| KOF | 4× | 136 | -5.37 | 0.78 | 0 | – | – |
| KOF | 8× | 136 | -11.49 | 0.62 | 0 | – | – |
| KOLD | 1× | 90 | -10.64 | 0.77 | 0 | – | – |
| KOLD | 2× | 90 | -12.34 | 0.74 | 0 | – | – |
| KOLD | 4× | 90 | -15.67 | 0.68 | 0 | – | – |
| KOLD | 8× | 90 | -22.25 | 0.60 | 0 | – | – |
| KOS | 1× | 83 | 4.58 | 1.16 | 0 | – | – |
| KOS | 2× | 83 | 0.08 | 1.00 | 0 | – | – |
| KOS | 4× | 83 | -8.69 | 0.78 | 0 | – | – |
| KOS | 8× | 84 | -25.74 | 0.51 | 0 | – | – |
| KTB | 1× | 41 | 10.31 | 2.77 | 0 | – | – |
| KTB | 2× | 41 | 9.78 | 2.56 | 0 | – | – |
| KTB | 4× | 41 | 8.69 | 2.22 | 0 | – | – |
| KTB | 8× | 41 | 6.53 | 1.74 | 0 | – | – |
| KTOS | 1× | 159 | 11.25 | 1.33 | 0 | – | – |
| KTOS | 2× | 159 | 7.95 | 1.21 | 0 | – | – |
| KTOS | 4× | 159 | 1.42 | 1.03 | 0 | – | – |
| KTOS | 8× | 160 | -11.51 | 0.78 | 0 | – | – |
| KURA | 1× | 82 | -0.04 | 1.00 | 0 | – | – |
| KURA | 2× | 82 | -1.99 | 0.92 | 0 | – | – |
| KURA | 4× | 83 | -5.95 | 0.79 | 0 | – | – |
| KURA | 8× | 83 | -13.67 | 0.62 | 0 | – | – |
| LBRT | 1× | 11 | -0.36 | 0.92 | 0 | – | – |
| LBRT | 2× | 11 | -0.60 | 0.87 | 0 | – | – |
| LBRT | 4× | 11 | -1.07 | 0.79 | 0 | – | – |
| LBRT | 8× | 11 | -1.98 | 0.65 | 0 | – | – |
| LBTYK | 1× | 153 | -3.51 | 0.87 | 0 | – | – |
| LBTYK | 2× | 153 | -6.09 | 0.79 | 0 | – | – |
| LBTYK | 4× | 153 | -11.22 | 0.67 | 0 | – | – |
| LBTYK | 8× | 153 | -21.29 | 0.50 | 0 | – | – |
| LCII | 1× | 54 | 0.85 | 1.08 | 0 | – | – |
| LCII | 2× | 54 | 0.31 | 1.03 | 0 | – | – |
| LCII | 4× | 54 | -0.78 | 0.94 | 0 | – | – |
| LCII | 8× | 54 | -2.94 | 0.80 | 0 | – | – |
| LEA | 1× | 0 | 0.00 | – | 0 | – | – |
| LEA | 2× | 0 | 0.00 | – | 0 | – | – |
| LEA | 4× | 0 | 0.00 | – | 0 | – | – |
| LEA | 8× | 0 | 0.00 | – | 0 | – | – |
| LECO | 1× | 145 | 4.21 | 1.19 | 0 | – | – |
| LECO | 2× | 145 | 2.74 | 1.12 | 0 | – | – |
| LECO | 4× | 146 | -0.25 | 0.99 | 0 | – | – |
| LECO | 8× | 146 | -6.16 | 0.79 | 0 | – | – |
| LEMB | 1× | 114 | -1.16 | 0.81 | 0 | – | – |
| LEMB | 2× | 116 | -2.71 | 0.63 | 0 | – | – |
| LEMB | 4× | 116 | -5.75 | 0.42 | 0 | – | – |
| LEMB | 8× | 117 | -11.87 | 0.22 | 0 | – | – |
| LEN | 1× | 161 | 19.25 | 1.66 | 0 | – | – |
| LEN | 2× | 161 | 17.42 | 1.57 | 0 | – | – |
| LEN | 4× | 161 | 13.78 | 1.41 | 0 | – | – |
| LEN | 8× | 162 | 6.47 | 1.17 | 0 | – | – |
| LGIH | 1× | 71 | -3.48 | 0.80 | 0 | – | – |
| LGIH | 2× | 71 | -4.21 | 0.77 | 0 | – | – |
| LGIH | 4× | 72 | -5.66 | 0.71 | 0 | – | – |
| LGIH | 8× | 72 | -8.49 | 0.61 | 0 | – | – |
| LIN | 1× | 67 | 1.31 | 1.17 | 0 | – | – |
| LIN | 2× | 67 | 0.66 | 1.08 | 0 | – | – |
| LIN | 4× | 67 | -0.69 | 0.93 | 0 | – | – |
| LIN | 8× | 67 | -3.31 | 0.71 | 0 | – | – |
| LLY | 1× | 139 | 4.50 | 1.23 | 0 | – | – |
| LLY | 2× | 139 | 3.08 | 1.15 | 0 | – | – |
| LLY | 4× | 139 | 0.33 | 1.01 | 0 | – | – |
| LLY | 8× | 139 | -5.21 | 0.81 | 0 | – | – |
| LNT | 1× | 142 | 3.82 | 1.23 | 0 | – | – |
| LNT | 2× | 142 | 2.10 | 1.12 | 0 | – | – |
| LNT | 4× | 142 | -1.32 | 0.94 | 0 | – | – |
| LNT | 8× | 142 | -8.09 | 0.70 | 0 | – | – |
| LSTR | 1× | 0 | 0.00 | – | 0 | – | – |
| LSTR | 2× | 0 | 0.00 | – | 0 | – | – |
| LSTR | 4× | 0 | 0.00 | – | 0 | – | – |
| LSTR | 8× | 0 | 0.00 | – | 0 | – | – |
| LTC | 1× | 59 | 3.52 | 1.37 | 0 | – | – |
| LTC | 2× | 59 | 2.79 | 1.27 | 0 | – | – |
| LTC | 4× | 59 | 1.32 | 1.12 | 0 | – | – |
| LTC | 8× | 59 | -1.59 | 0.88 | 0 | – | – |
| LULU | 1× | 112 | 2.77 | 1.14 | 0 | – | – |
| LULU | 2× | 112 | 1.65 | 1.08 | 0 | – | – |
| LULU | 4× | 112 | -0.55 | 0.98 | 0 | – | – |
| LULU | 8× | 112 | -4.99 | 0.81 | 0 | – | – |
| LVS | 1× | 117 | -8.03 | 0.73 | 0 | – | – |
| LVS | 2× | 117 | -9.40 | 0.70 | 0 | – | – |
| LVS | 4× | 117 | -12.12 | 0.64 | 0 | – | – |
| LVS | 8× | 117 | -17.49 | 0.55 | 0 | – | – |
| M | 1× | 180 | 2.46 | 1.05 | 0 | – | – |
| M | 2× | 181 | -1.72 | 0.97 | 0 | – | – |
| M | 4× | 181 | -9.89 | 0.83 | 0 | – | – |
| M | 8× | 181 | -25.71 | 0.64 | 0 | – | – |
| MAA | 1× | 156 | 6.18 | 1.34 | 0 | – | – |
| MAA | 2× | 156 | 4.64 | 1.24 | 0 | – | – |
| MAA | 4× | 156 | 1.50 | 1.07 | 0 | – | – |
| MAA | 8× | 156 | -4.68 | 0.83 | 0 | – | – |
| MAGS | 1× | 0 | 0.00 | – | 0 | – | – |
| MAGS | 2× | 0 | 0.00 | – | 0 | – | – |
| MAGS | 4× | 0 | 0.00 | – | 0 | – | – |
| MAGS | 8× | 0 | 0.00 | – | 0 | – | – |
| MAR | 1× | 169 | 10.34 | 1.37 | 0 | – | – |
| MAR | 2× | 169 | 8.62 | 1.29 | 0 | – | – |
| MAR | 4× | 169 | 5.21 | 1.16 | 0 | – | – |
| MAR | 8× | 170 | -1.68 | 0.95 | 0 | – | – |
| MAS | 1× | 83 | -6.57 | 0.59 | 0 | – | – |
| MAS | 2× | 83 | -7.61 | 0.55 | 0 | – | – |
| MAS | 4× | 83 | -9.66 | 0.49 | 0 | – | – |
| MAS | 8× | 83 | -13.72 | 0.39 | 0 | – | – |
| MATX | 1× | 63 | 1.01 | 1.09 | 0 | – | – |
| MATX | 2× | 63 | 0.33 | 1.03 | 0 | – | – |
| MATX | 4× | 64 | -1.10 | 0.91 | 0 | – | – |
| MATX | 8× | 64 | -3.88 | 0.74 | 0 | – | – |
| MBI | 1× | 137 | 1.81 | 1.05 | 0 | – | – |
| MBI | 2× | 137 | -2.15 | 0.94 | 0 | – | – |
| MBI | 4× | 137 | -9.94 | 0.77 | 0 | – | – |
| MBI | 8× | 137 | -25.05 | 0.56 | 0 | – | – |
| MC | 1× | 167 | 6.49 | 1.25 | 0 | – | – |
| MC | 2× | 167 | 4.35 | 1.16 | 0 | – | – |
| MC | 4× | 167 | 0.07 | 1.00 | 0 | – | – |
| MC | 8× | 167 | -8.34 | 0.78 | 0 | – | – |
| MCB | 1× | 61 | 5.73 | 1.39 | 0 | – | – |
| MCB | 2× | 61 | 5.01 | 1.33 | 0 | – | – |
| MCB | 4× | 61 | 3.60 | 1.22 | 0 | – | – |
| MCB | 8× | 61 | 0.79 | 1.04 | 0 | – | – |
| MCD | 1× | 247 | 8.46 | 1.36 | 0 | – | – |
| MCD | 2× | 247 | 5.94 | 1.24 | 0 | – | – |
| MCD | 4× | 247 | 0.98 | 1.03 | 0 | – | – |
| MCD | 8× | 247 | -8.80 | 0.75 | 0 | – | – |
| MCO | 1× | 134 | 1.93 | 1.10 | 0 | – | – |
| MCO | 2× | 134 | 0.59 | 1.03 | 0 | – | – |
| MCO | 4× | 134 | -2.12 | 0.91 | 0 | – | – |
| MCO | 8× | 134 | -7.35 | 0.73 | 0 | – | – |
| MCS | 1× | 143 | -12.17 | 0.52 | 0 | – | – |
| MCS | 2× | 143 | -14.63 | 0.47 | 0 | – | – |
| MCS | 4× | 143 | -19.48 | 0.39 | 0 | – | – |
| MCS | 8× | 143 | -28.99 | 0.29 | 0 | – | – |
| MCY | 1× | 135 | 1.46 | 1.07 | 0 | – | – |
| MCY | 2× | 135 | -0.22 | 0.99 | 0 | – | – |
| MCY | 4× | 135 | -3.57 | 0.85 | 0 | – | – |
| MCY | 8× | 135 | -10.19 | 0.66 | 0 | – | – |
| MD | 1× | 139 | 6.09 | 1.18 | 0 | – | – |
| MD | 2× | 139 | 3.43 | 1.10 | 0 | – | – |
| MD | 4× | 139 | -1.83 | 0.95 | 0 | – | – |
| MD | 8× | 139 | -12.18 | 0.75 | 0 | – | – |
| MDB | 1× | 94 | -1.87 | 0.93 | 0 | – | – |
| MDB | 2× | 94 | -2.77 | 0.90 | 0 | – | – |
| MDB | 4× | 94 | -4.59 | 0.84 | 0 | – | – |
| MDB | 8× | 94 | -8.27 | 0.74 | 0 | – | – |
| MEI | 1× | 142 | -1.26 | 0.95 | 0 | – | – |
| MEI | 2× | 142 | -3.22 | 0.87 | 0 | – | – |
| MEI | 4× | 142 | -7.14 | 0.75 | 0 | – | – |
| MEI | 8× | 142 | -14.93 | 0.58 | 0 | – | – |
| MEOH | 1× | 180 | 1.99 | 1.05 | 0 | – | – |
| MEOH | 2× | 180 | -0.37 | 0.99 | 0 | – | – |
| MEOH | 4× | 180 | -5.07 | 0.88 | 0 | – | – |
| MEOH | 8× | 180 | -14.31 | 0.72 | 0 | – | – |
| MET | 1× | 179 | 2.06 | 1.07 | 0 | – | – |
| MET | 2× | 179 | -0.09 | 1.00 | 0 | – | – |
| MET | 4× | 179 | -4.39 | 0.87 | 0 | – | – |
| MET | 8× | 179 | -12.85 | 0.68 | 0 | – | – |
| MGA | 1× | 130 | 20.38 | 1.88 | 0 | – | – |
| MGA | 2× | 130 | 18.78 | 1.77 | 0 | – | – |
| MGA | 4× | 130 | 15.57 | 1.58 | 0 | – | – |
| MGA | 8× | 130 | 9.26 | 1.29 | 0 | – | – |
| MI | 1× | 106 | 7.62 | 1.27 | 0 | – | – |
| MI | 2× | 106 | 6.35 | 1.21 | 0 | – | – |
| MI | 4× | 106 | 3.78 | 1.12 | 0 | – | – |
| MI | 8× | 106 | -1.32 | 0.96 | 0 | – | – |
| MIDD | 1× | 156 | -2.16 | 0.92 | 0 | – | – |
| MIDD | 2× | 156 | -3.72 | 0.87 | 0 | – | – |
| MIDD | 4× | 156 | -6.82 | 0.78 | 0 | – | – |
| MIDD | 8× | 156 | -12.95 | 0.64 | 0 | – | – |
| MKL | 1× | 156 | -0.51 | 0.97 | 0 | – | – |
| MKL | 2× | 157 | -1.97 | 0.90 | 0 | – | – |
| MKL | 4× | 157 | -4.97 | 0.78 | 0 | – | – |
| MKL | 8× | 157 | -11.02 | 0.60 | 0 | – | – |
| MKTX | 1× | 241 | 1.84 | 1.05 | 0 | – | – |
| MKTX | 2× | 241 | -0.52 | 0.99 | 0 | – | – |
| MKTX | 4× | 242 | -5.28 | 0.87 | 0 | – | – |
| MKTX | 8× | 244 | -14.89 | 0.70 | 0 | – | – |
| MLM | 1× | 174 | -4.10 | 0.86 | 0 | – | – |
| MLM | 2× | 175 | -5.81 | 0.81 | 0 | – | – |
| MLM | 4× | 176 | -9.25 | 0.72 | 0 | – | – |
| MLM | 8× | 176 | -16.05 | 0.59 | 0 | – | – |
| MLPA | 1× | 70 | 9.19 | 2.06 | 0 | – | – |
| MLPA | 2× | 70 | 8.22 | 1.87 | 0 | – | – |
| MLPA | 4× | 71 | 6.24 | 1.57 | 0 | – | – |
| MLPA | 8× | 71 | 2.36 | 1.17 | 0 | – | – |
| MMM | 1× | 183 | -3.95 | 0.83 | 0 | – | – |
| MMM | 2× | 183 | -5.75 | 0.77 | 0 | – | – |
| MMM | 4× | 183 | -9.30 | 0.67 | 0 | – | – |
| MMM | 8× | 183 | -16.39 | 0.52 | 0 | – | – |
| MNST | 1× | 206 | -5.16 | 0.81 | 0 | – | – |
| MNST | 2× | 206 | -7.79 | 0.73 | 0 | – | – |
| MNST | 4× | 206 | -13.02 | 0.61 | 0 | – | – |
| MNST | 8× | 206 | -23.29 | 0.44 | 0 | – | – |
| MOMO | 1× | 105 | 3.62 | 1.14 | 0 | – | – |
| MOMO | 2× | 105 | -0.10 | 1.00 | 0 | – | – |
| MOMO | 4× | 105 | -7.44 | 0.78 | 0 | – | – |
| MOMO | 8× | 105 | -21.72 | 0.52 | 0 | – | – |
| MOV | 1× | 173 | 22.65 | 1.59 | 0 | – | – |
| MOV | 2× | 173 | 19.59 | 1.48 | 0 | – | – |
| MOV | 4× | 174 | 13.46 | 1.30 | 0 | – | – |
| MOV | 8× | 175 | 1.38 | 1.03 | 0 | – | – |
| MRCY | 1× | 127 | -2.60 | 0.89 | 0 | – | – |
| MRCY | 2× | 128 | -4.10 | 0.84 | 0 | – | – |
| MRCY | 4× | 130 | -7.14 | 0.75 | 0 | – | – |
| MRCY | 8× | 130 | -13.05 | 0.61 | 0 | – | – |
| MRK | 1× | 262 | 15.42 | 1.66 | 0 | – | – |
| MRK | 2× | 262 | 12.58 | 1.49 | 0 | – | – |
| MRK | 4× | 262 | 6.95 | 1.23 | 0 | – | – |
| MRK | 8× | 262 | -4.11 | 0.89 | 0 | – | – |
| MRNA | 1× | 92 | 9.80 | 1.39 | 0 | – | – |
| MRNA | 2× | 92 | 8.87 | 1.34 | 0 | – | – |
| MRNA | 4× | 92 | 6.92 | 1.25 | 0 | – | – |
| MRNA | 8× | 92 | 2.93 | 1.10 | 0 | – | – |
| MS | 1× | 171 | 3.00 | 1.11 | 0 | – | – |
| MS | 2× | 171 | 1.03 | 1.04 | 0 | – | – |
| MS | 4× | 172 | -2.94 | 0.91 | 0 | – | – |
| MS | 8× | 172 | -10.69 | 0.72 | 0 | – | – |
| MSI | 1× | 88 | -0.02 | 1.00 | 0 | – | – |
| MSI | 2× | 88 | -0.87 | 0.93 | 0 | – | – |
| MSI | 4× | 88 | -2.63 | 0.81 | 0 | – | – |
| MSI | 8× | 88 | -6.07 | 0.63 | 0 | – | – |
| MTD | 1× | 136 | 15.25 | 1.77 | 0 | – | – |
| MTD | 2× | 136 | 13.84 | 1.66 | 0 | – | – |
| MTD | 4× | 136 | 11.02 | 1.48 | 0 | – | – |
| MTD | 8× | 137 | 5.60 | 1.21 | 0 | – | – |
| MTDR | 1× | 143 | 0.09 | 1.00 | 0 | – | – |
| MTDR | 2× | 143 | -2.03 | 0.95 | 0 | – | – |
| MTDR | 4× | 143 | -6.27 | 0.86 | 0 | – | – |
| MTDR | 8× | 143 | -14.61 | 0.72 | 0 | – | – |
| MTH | 1× | 169 | 25.31 | 1.89 | 0 | – | – |
| MTH | 2× | 169 | 22.87 | 1.75 | 0 | – | – |
| MTH | 4× | 169 | 18.01 | 1.53 | 0 | – | – |
| MTH | 8× | 170 | 8.29 | 1.20 | 0 | – | – |
| MTN | 1× | 165 | 4.52 | 1.18 | 0 | – | – |
| MTN | 2× | 166 | 2.84 | 1.11 | 0 | – | – |
| MTN | 4× | 166 | -0.36 | 0.99 | 0 | – | – |
| MTN | 8× | 168 | -7.02 | 0.80 | 0 | – | – |
| MTRN | 1× | 126 | 6.60 | 1.27 | 0 | – | – |
| MTRN | 2× | 126 | 5.22 | 1.21 | 0 | – | – |
| MTRN | 4× | 126 | 2.47 | 1.09 | 0 | – | – |
| MTRN | 8× | 127 | -3.10 | 0.90 | 0 | – | – |
| MTX | 1× | 271 | 6.98 | 1.16 | 0 | – | – |
| MTX | 2× | 272 | 3.84 | 1.08 | 0 | – | – |
| MTX | 4× | 274 | -2.48 | 0.95 | 0 | – | – |
| MTX | 8× | 275 | -14.87 | 0.75 | 0 | – | – |
| MWA | 1× | 128 | -3.11 | 0.89 | 0 | – | – |
| MWA | 2× | 128 | -6.30 | 0.79 | 0 | – | – |
| MWA | 4× | 128 | -12.60 | 0.64 | 0 | – | – |
| MWA | 8× | 128 | -24.95 | 0.45 | 0 | – | – |
| NCV | 1× | 104 | -10.44 | 0.42 | 0 | – | – |
| NCV | 2× | 104 | -15.89 | 0.31 | 0 | – | – |
| NCV | 4× | 104 | -26.46 | 0.19 | 0 | – | – |
| NCV | 8× | 104 | -46.35 | 0.09 | 0 | – | – |
| NDAQ | 1× | 138 | -0.37 | 0.98 | 0 | – | – |
| NDAQ | 2× | 138 | -2.09 | 0.91 | 0 | – | – |
| NDAQ | 4× | 138 | -5.53 | 0.79 | 0 | – | – |
| NDAQ | 8× | 138 | -12.31 | 0.61 | 0 | – | – |
| NEE | 1× | 114 | 6.07 | 1.39 | 0 | – | – |
| NEE | 2× | 114 | 4.82 | 1.29 | 0 | – | – |
| NEE | 4× | 114 | 2.34 | 1.12 | 0 | – | – |
| NEE | 8× | 115 | -2.65 | 0.89 | 0 | – | – |
| NEO | 1× | 92 | -6.49 | 0.76 | 0 | – | – |
| NEO | 2× | 92 | -8.35 | 0.71 | 0 | – | – |
| NEO | 4× | 92 | -12.03 | 0.62 | 0 | – | – |
| NEO | 8× | 92 | -19.27 | 0.50 | 0 | – | – |
| NEOG | 1× | 162 | 3.76 | 1.13 | 0 | – | – |
| NEOG | 2× | 162 | 1.25 | 1.04 | 0 | – | – |
| NEOG | 4× | 163 | -3.79 | 0.89 | 0 | – | – |
| NEOG | 8× | 163 | -13.61 | 0.69 | 0 | – | – |
| NFG | 1× | 137 | 16.87 | 1.93 | 0 | – | – |
| NFG | 2× | 137 | 15.18 | 1.78 | 0 | – | – |
| NFG | 4× | 137 | 11.81 | 1.54 | 0 | – | – |
| NFG | 8× | 137 | 5.15 | 1.19 | 0 | – | – |
| NFRA | 1× | 86 | -3.88 | 0.50 | 0 | – | – |
| NFRA | 2× | 86 | -4.88 | 0.44 | 0 | – | – |
| NFRA | 4× | 86 | -6.87 | 0.35 | 0 | – | – |
| NFRA | 8× | 86 | -10.82 | 0.24 | 0 | – | – |
| NGVT | 1× | 53 | 4.65 | 1.47 | 0 | – | – |
| NGVT | 2× | 53 | 4.04 | 1.39 | 0 | – | – |
| NGVT | 4× | 54 | 2.81 | 1.24 | 0 | – | – |
| NGVT | 8× | 54 | 0.35 | 1.03 | 0 | – | – |
| NINE | 1× | 116 | 5.16 | 1.09 | 0 | – | – |
| NINE | 2× | 116 | -5.44 | 0.92 | 0 | – | – |
| NINE | 4× | 116 | -25.86 | 0.68 | 0 | – | – |
| NINE | 8× | 116 | -63.81 | 0.43 | 0 | – | – |
| NJR | 1× | 156 | 3.08 | 1.14 | 0 | – | – |
| NJR | 2× | 156 | 1.06 | 1.05 | 0 | – | – |
| NJR | 4× | 156 | -2.91 | 0.89 | 0 | – | – |
| NJR | 8× | 156 | -10.79 | 0.68 | 0 | – | – |
| NLR | 1× | 27 | -0.53 | 0.84 | 0 | – | – |
| NLR | 2× | 27 | -0.85 | 0.76 | 0 | – | – |
| NLR | 4× | 27 | -1.47 | 0.63 | 0 | – | – |
| NLR | 8× | 27 | -2.71 | 0.46 | 0 | – | – |
| NMFC | 1× | 131 | 11.70 | 1.74 | 0 | – | – |
| NMFC | 2× | 131 | 8.48 | 1.47 | 0 | – | – |
| NMFC | 4× | 131 | 2.11 | 1.09 | 0 | – | – |
| NMFC | 8× | 131 | -10.37 | 0.67 | 0 | – | – |
| NOC | 1× | 123 | -0.66 | 0.96 | 0 | – | – |
| NOC | 2× | 123 | -1.86 | 0.90 | 0 | – | – |
| NOC | 4× | 123 | -4.26 | 0.80 | 0 | – | – |
| NOC | 8× | 123 | -9.09 | 0.64 | 0 | – | – |
| NOG | 1× | 124 | 35.65 | 2.00 | 0 | – | – |
| NOG | 2× | 124 | 32.89 | 1.87 | 0 | – | – |
| NOG | 4× | 124 | 27.41 | 1.65 | 0 | – | – |
| NOG | 8× | 125 | 16.53 | 1.33 | 0 | – | – |
| NOK | 1× | 84 | -1.29 | 0.93 | 0 | – | – |
| NOK | 2× | 84 | -5.50 | 0.74 | 0 | – | – |
| NOK | 4× | 84 | -13.65 | 0.51 | 0 | – | – |
| NOK | 8× | 85 | -29.35 | 0.29 | 0 | – | – |
| NSIT | 1× | 130 | 20.68 | 1.79 | 0 | – | – |
| NSIT | 2× | 130 | 19.17 | 1.70 | 0 | – | – |
| NSIT | 4× | 130 | 16.12 | 1.54 | 0 | – | – |
| NSIT | 8× | 131 | 10.07 | 1.29 | 0 | – | – |
| NSP | 1× | 70 | 2.05 | 1.24 | 0 | – | – |
| NSP | 2× | 70 | 1.36 | 1.15 | 0 | – | – |
| NSP | 4× | 70 | -0.04 | 1.00 | 0 | – | – |
| NSP | 8× | 70 | -2.85 | 0.78 | 0 | – | – |
| NTRS | 1× | 178 | 1.10 | 1.04 | 0 | – | – |
| NTRS | 2× | 178 | -0.70 | 0.98 | 0 | – | – |
| NTRS | 4× | 178 | -4.27 | 0.87 | 0 | – | – |
| NTRS | 8× | 179 | -11.50 | 0.71 | 0 | – | – |
| NTST | 1× | 23 | -1.08 | 0.64 | 0 | – | – |
| NTST | 2× | 24 | -1.59 | 0.53 | 0 | – | – |
| NTST | 4× | 24 | -2.57 | 0.39 | 0 | – | – |
| NTST | 8× | 24 | -4.49 | 0.23 | 0 | – | – |
| NU | 1× | 98 | -5.13 | 0.78 | 0 | – | – |
| NU | 2× | 98 | -7.87 | 0.69 | 0 | – | – |
| NU | 4× | 98 | -13.30 | 0.56 | 0 | – | – |
| NU | 8× | 98 | -23.89 | 0.40 | 0 | – | – |
| NVDQ | 1× | 8 | -3.19 | 0.12 | 0 | – | – |
| NVDQ | 2× | 8 | -3.34 | 0.10 | 0 | – | – |
| NVDQ | 4× | 8 | -3.64 | 0.06 | 0 | – | – |
| NVDQ | 8× | 8 | -4.22 | 0.02 | 0 | – | – |
| OEC | 1× | 25 | -4.22 | 0.25 | 0 | – | – |
| OEC | 2× | 25 | -4.66 | 0.23 | 0 | – | – |
| OEC | 4× | 25 | -5.54 | 0.20 | 0 | – | – |
| OEC | 8× | 25 | -7.29 | 0.15 | 0 | – | – |
| OFG | 1× | 126 | 19.49 | 1.86 | 0 | – | – |
| OFG | 2× | 126 | 17.14 | 1.70 | 0 | – | – |
| OFG | 4× | 126 | 12.49 | 1.45 | 0 | – | – |
| OFG | 8× | 126 | 3.34 | 1.10 | 0 | – | – |
| OII | 1× | 134 | 30.93 | 1.75 | 0 | – | – |
| OII | 2× | 134 | 27.47 | 1.63 | 0 | – | – |
| OII | 4× | 134 | 20.61 | 1.42 | 0 | – | – |
| OII | 8× | 134 | 7.27 | 1.12 | 0 | – | – |
| OIS | 1× | 127 | 1.39 | 1.04 | 0 | – | – |
| OIS | 2× | 127 | -2.59 | 0.94 | 0 | – | – |
| OIS | 4× | 127 | -10.40 | 0.79 | 0 | – | – |
| OIS | 8× | 127 | -25.49 | 0.58 | 0 | – | – |
| OMAB | 1× | 82 | 16.14 | 2.05 | 0 | – | – |
| OMAB | 2× | 82 | 15.14 | 1.94 | 0 | – | – |
| OMAB | 4× | 82 | 13.17 | 1.75 | 0 | – | – |
| OMAB | 8× | 82 | 9.24 | 1.45 | 0 | – | – |
| OR | 1× | 83 | 1.99 | 1.13 | 0 | – | – |
| OR | 2× | 83 | -0.05 | 1.00 | 0 | – | – |
| OR | 4× | 83 | -4.11 | 0.79 | 0 | – | – |
| OR | 8× | 83 | -12.11 | 0.53 | 0 | – | – |
| OSIS | 1× | 169 | -0.50 | 0.98 | 0 | – | – |
| OSIS | 2× | 170 | -2.27 | 0.92 | 0 | – | – |
| OSIS | 4× | 170 | -5.73 | 0.82 | 0 | – | – |
| OSIS | 8× | 170 | -12.58 | 0.67 | 0 | – | – |
| PAC | 1× | 108 | -0.99 | 0.96 | 0 | – | – |
| PAC | 2× | 109 | -2.09 | 0.92 | 0 | – | – |
| PAC | 4× | 110 | -4.33 | 0.85 | 0 | – | – |
| PAC | 8× | 113 | -8.98 | 0.72 | 0 | – | – |
| PAR | 1× | 121 | -3.93 | 0.88 | 0 | – | – |
| PAR | 2× | 121 | -5.56 | 0.84 | 0 | – | – |
| PAR | 4× | 121 | -8.83 | 0.76 | 0 | – | – |
| PAR | 8× | 121 | -15.24 | 0.64 | 0 | – | – |
| PATH | 1× | 56 | 0.13 | 1.01 | 0 | – | – |
| PATH | 2× | 56 | -1.03 | 0.95 | 0 | – | – |
| PATH | 4× | 56 | -3.36 | 0.84 | 0 | – | – |
| PATH | 8× | 56 | -7.97 | 0.68 | 0 | – | – |
| PBA | 1× | 91 | -1.49 | 0.87 | 0 | – | – |
| PBA | 2× | 91 | -2.85 | 0.77 | 0 | – | – |
| PBA | 4× | 91 | -5.55 | 0.62 | 0 | – | – |
| PBA | 8× | 91 | -10.87 | 0.43 | 0 | – | – |
| PBH | 1× | 134 | 7.37 | 1.32 | 0 | – | – |
| PBH | 2× | 134 | 5.65 | 1.23 | 0 | – | – |
| PBH | 4× | 134 | 2.22 | 1.08 | 0 | – | – |
| PBH | 8× | 134 | -4.54 | 0.86 | 0 | – | – |
| PBI | 1× | 65 | -4.58 | 0.77 | 0 | – | – |
| PBI | 2× | 65 | -8.18 | 0.65 | 0 | – | – |
| PBI | 4× | 65 | -15.16 | 0.49 | 0 | – | – |
| PBI | 8× | 65 | -28.32 | 0.31 | 0 | – | – |
| PBJ | 1× | 75 | 4.36 | 1.57 | 0 | – | – |
| PBJ | 2× | 77 | 3.31 | 1.39 | 0 | – | – |
| PBJ | 4× | 77 | 1.26 | 1.12 | 0 | – | – |
| PBJ | 8× | 78 | -2.90 | 0.79 | 0 | – | – |
| PBR | 1× | 111 | 17.11 | 1.69 | 0 | – | – |
| PBR | 2× | 111 | 14.27 | 1.53 | 0 | – | – |
| PBR | 4× | 111 | 8.65 | 1.27 | 0 | – | – |
| PBR | 8× | 112 | -2.49 | 0.94 | 0 | – | – |
| PCAR | 1× | 146 | -1.10 | 0.95 | 0 | – | – |
| PCAR | 2× | 147 | -2.83 | 0.88 | 0 | – | – |
| PCAR | 4× | 147 | -6.26 | 0.76 | 0 | – | – |
| PCAR | 8× | 147 | -13.03 | 0.58 | 0 | – | – |
| PCN | 1× | 127 | -0.54 | 0.97 | 0 | – | – |
| PCN | 2× | 127 | -3.22 | 0.84 | 0 | – | – |
| PCN | 4× | 127 | -8.52 | 0.65 | 0 | – | – |
| PCN | 8× | 127 | -18.94 | 0.43 | 0 | – | – |
| PDBC | 1× | 66 | -3.36 | 0.73 | 0 | – | – |
| PDBC | 2× | 66 | -4.71 | 0.65 | 0 | – | – |
| PDBC | 4× | 66 | -7.40 | 0.53 | 0 | – | – |
| PDBC | 8× | 67 | -12.90 | 0.38 | 0 | – | – |
| PDSB | 1× | 0 | 0.00 | – | 0 | – | – |
| PDSB | 2× | 0 | 0.00 | – | 0 | – | – |
| PDSB | 4× | 0 | 0.00 | – | 0 | – | – |
| PDSB | 8× | 0 | 0.00 | – | 0 | – | – |
| PEJ | 1× | 132 | -8.06 | 0.59 | 0 | – | – |
| PEJ | 2× | 133 | -9.74 | 0.54 | 0 | – | – |
| PEJ | 4× | 133 | -13.06 | 0.46 | 0 | – | – |
| PEJ | 8× | 134 | -19.71 | 0.34 | 0 | – | – |
| PETS | 1× | 143 | -3.35 | 0.90 | 0 | – | – |
| PETS | 2× | 143 | -5.89 | 0.83 | 0 | – | – |
| PETS | 4× | 143 | -10.91 | 0.73 | 0 | – | – |
| PETS | 8× | 144 | -20.88 | 0.57 | 0 | – | – |
| PEZ | 1× | 50 | -0.06 | 0.99 | 0 | – | – |
| PEZ | 2× | 50 | -0.61 | 0.94 | 0 | – | – |
| PEZ | 4× | 50 | -1.70 | 0.83 | 0 | – | – |
| PEZ | 8× | 51 | -3.98 | 0.66 | 0 | – | – |
| PFE | 1× | 153 | -3.85 | 0.78 | 0 | – | – |
| PFE | 2× | 153 | -5.79 | 0.70 | 0 | – | – |
| PFE | 4× | 153 | -9.64 | 0.57 | 0 | – | – |
| PFE | 8× | 153 | -17.18 | 0.41 | 0 | – | – |
| PFM | 1× | 69 | 3.71 | 1.79 | 0 | – | – |
| PFM | 2× | 69 | 2.76 | 1.51 | 0 | – | – |
| PFM | 4× | 69 | 0.88 | 1.13 | 0 | – | – |
| PFM | 8× | 69 | -2.82 | 0.70 | 0 | – | – |
| PFS | 1× | 0 | 0.00 | – | 0 | – | – |
| PFS | 2× | 0 | 0.00 | – | 0 | – | – |
| PFS | 4× | 0 | 0.00 | – | 0 | – | – |
| PFS | 8× | 0 | 0.00 | – | 0 | – | – |
| PFSI | 1× | 128 | -6.91 | 0.67 | 0 | – | – |
| PFSI | 2× | 128 | -8.34 | 0.62 | 0 | – | – |
| PFSI | 4× | 128 | -11.18 | 0.54 | 0 | – | – |
| PFSI | 8× | 129 | -16.90 | 0.43 | 0 | – | – |
| PFXF | 1× | 94 | -2.86 | 0.59 | 0 | – | – |
| PFXF | 2× | 94 | -4.61 | 0.46 | 0 | – | – |
| PFXF | 4× | 94 | -8.10 | 0.31 | 0 | – | – |
| PFXF | 8× | 96 | -15.28 | 0.17 | 0 | – | – |
| PGR | 1× | 0 | 0.00 | – | 0 | – | – |
| PGR | 2× | 0 | 0.00 | – | 0 | – | – |
| PGR | 4× | 0 | 0.00 | – | 0 | – | – |
| PGR | 8× | 0 | 0.00 | – | 0 | – | – |
| PID | 1× | 100 | -5.22 | 0.57 | 0 | – | – |
| PID | 2× | 100 | -7.29 | 0.47 | 0 | – | – |
| PID | 4× | 100 | -11.38 | 0.34 | 0 | – | – |
| PID | 8× | 100 | -19.39 | 0.20 | 0 | – | – |
| PINS | 1× | 27 | 8.48 | 2.21 | 0 | – | – |
| PINS | 2× | 27 | 8.02 | 2.09 | 0 | – | – |
| PINS | 4× | 27 | 7.11 | 1.88 | 0 | – | – |
| PINS | 8× | 27 | 5.30 | 1.56 | 0 | – | – |
| PIO | 1× | 97 | 2.28 | 1.19 | 0 | – | – |
| PIO | 2× | 97 | 0.88 | 1.07 | 0 | – | – |
| PIO | 4× | 98 | -1.97 | 0.87 | 0 | – | – |
| PIO | 8× | 100 | -7.82 | 0.61 | 0 | – | – |
| PJP | 1× | 132 | 1.35 | 1.11 | 0 | – | – |
| PJP | 2× | 133 | -0.12 | 0.99 | 0 | – | – |
| PJP | 4× | 133 | -3.02 | 0.81 | 0 | – | – |
| PJP | 8× | 135 | -8.94 | 0.57 | 0 | – | – |
| PK | 1× | 59 | 6.21 | 1.51 | 0 | – | – |
| PK | 2× | 59 | 4.90 | 1.37 | 0 | – | – |
| PK | 4× | 59 | 2.30 | 1.15 | 0 | – | – |
| PK | 8× | 59 | -2.87 | 0.86 | 0 | – | – |
| PL | 1× | 85 | 9.14 | 1.38 | 0 | – | – |
| PL | 2× | 85 | 5.02 | 1.18 | 0 | – | – |
| PL | 4× | 85 | -3.03 | 0.91 | 0 | – | – |
| PL | 8× | 85 | -18.37 | 0.61 | 0 | – | – |
| PLD | 1× | 149 | 4.16 | 1.19 | 0 | – | – |
| PLD | 2× | 149 | 2.64 | 1.12 | 0 | – | – |
| PLD | 4× | 149 | -0.43 | 0.98 | 0 | – | – |
| PLD | 8× | 150 | -6.56 | 0.78 | 0 | – | – |
| PLMR | 1× | 35 | 7.57 | 1.90 | 0 | – | – |
| PLMR | 2× | 35 | 7.16 | 1.82 | 0 | – | – |
| PLMR | 4× | 35 | 6.35 | 1.68 | 0 | – | – |
| PLMR | 8× | 35 | 4.71 | 1.45 | 0 | – | – |
| PLTM | 1× | 74 | -0.01 | 1.00 | 0 | – | – |
| PLTM | 2× | 74 | -2.17 | 0.84 | 0 | – | – |
| PLTM | 4× | 74 | -6.46 | 0.63 | 0 | – | – |
| PLTM | 8× | 74 | -14.92 | 0.40 | 0 | – | – |
| PM | 1× | 88 | 3.52 | 1.30 | 0 | – | – |
| PM | 2× | 88 | 2.62 | 1.21 | 0 | – | – |
| PM | 4× | 88 | 0.83 | 1.06 | 0 | – | – |
| PM | 8× | 88 | -2.72 | 0.84 | 0 | – | – |
| PML | 1× | 128 | -1.96 | 0.86 | 0 | – | – |
| PML | 2× | 128 | -5.23 | 0.69 | 0 | – | – |
| PML | 4× | 128 | -11.65 | 0.48 | 0 | – | – |
| PML | 8× | 128 | -24.01 | 0.28 | 0 | – | – |
| PNQI | 1× | 68 | -3.63 | 0.69 | 0 | – | – |
| PNQI | 2× | 68 | -4.30 | 0.65 | 0 | – | – |
| PNQI | 4× | 70 | -5.68 | 0.57 | 0 | – | – |
| PNQI | 8× | 70 | -8.38 | 0.46 | 0 | – | – |
| PNR | 1× | 142 | -6.99 | 0.76 | 0 | – | – |
| PNR | 2× | 142 | -8.72 | 0.72 | 0 | – | – |
| PNR | 4× | 143 | -12.19 | 0.64 | 0 | – | – |
| PNR | 8× | 144 | -19.09 | 0.52 | 0 | – | – |
| PNW | 1× | 87 | 9.47 | 1.89 | 0 | – | – |
| PNW | 2× | 87 | 8.54 | 1.75 | 0 | – | – |
| PNW | 4× | 87 | 6.71 | 1.52 | 0 | – | – |
| PNW | 8× | 87 | 3.07 | 1.19 | 0 | – | – |
| POR | 1× | 140 | 3.21 | 1.18 | 0 | – | – |
| POR | 2× | 140 | 1.49 | 1.08 | 0 | – | – |
| POR | 4× | 141 | -1.95 | 0.91 | 0 | – | – |
| POR | 8× | 141 | -8.74 | 0.68 | 0 | – | – |
| PPA | 1× | 56 | -0.47 | 0.93 | 0 | – | – |
| PPA | 2× | 56 | -1.07 | 0.86 | 0 | – | – |
| PPA | 4× | 56 | -2.24 | 0.73 | 0 | – | – |
| PPA | 8× | 56 | -4.58 | 0.56 | 0 | – | – |
| PPC | 1× | 199 | -8.36 | 0.75 | 0 | – | – |
| PPC | 2× | 199 | -11.66 | 0.68 | 0 | – | – |
| PPC | 4× | 199 | -18.17 | 0.56 | 0 | – | – |
| PPC | 8× | 200 | -31.06 | 0.41 | 0 | – | – |
| PPH | 1× | 152 | -0.86 | 0.94 | 0 | – | – |
| PPH | 2× | 154 | -2.57 | 0.84 | 0 | – | – |
| PPH | 4× | 155 | -5.98 | 0.69 | 0 | – | – |
| PPH | 8× | 157 | -12.83 | 0.48 | 0 | – | – |
| PPL | 1× | 172 | 3.20 | 1.15 | 0 | – | – |
| PPL | 2× | 172 | 0.61 | 1.03 | 0 | – | – |
| PPL | 4× | 172 | -4.49 | 0.84 | 0 | – | – |
| PPL | 8× | 172 | -14.55 | 0.60 | 0 | – | – |
| PRI | 1× | 96 | -0.30 | 0.98 | 0 | – | – |
| PRI | 2× | 96 | -1.25 | 0.92 | 0 | – | – |
| PRI | 4× | 96 | -3.17 | 0.81 | 0 | – | – |
| PRI | 8× | 96 | -6.97 | 0.65 | 0 | – | – |
| PRNT | 1× | 58 | -2.95 | 0.71 | 0 | – | – |
| PRNT | 2× | 58 | -3.90 | 0.65 | 0 | – | – |
| PRNT | 4× | 60 | -5.92 | 0.54 | 0 | – | – |
| PRNT | 8× | 64 | -10.31 | 0.39 | 0 | – | – |
| PRPL | 1× | 78 | -11.40 | 0.64 | 0 | – | – |
| PRPL | 2× | 78 | -17.87 | 0.52 | 0 | – | – |
| PRPL | 4× | 78 | -30.47 | 0.37 | 0 | – | – |
| PRPL | 8× | 78 | -54.35 | 0.23 | 0 | – | – |
| PRU | 1× | 253 | 11.24 | 1.31 | 0 | – | – |
| PRU | 2× | 253 | 8.58 | 1.22 | 0 | – | – |
| PRU | 4× | 254 | 3.26 | 1.08 | 0 | – | – |
| PRU | 8× | 254 | -7.18 | 0.86 | 0 | – | – |
| PSCC | 1× | 16 | -1.99 | 0.48 | 0 | – | – |
| PSCC | 2× | 16 | -2.18 | 0.45 | 0 | – | – |
| PSCC | 4× | 16 | -2.55 | 0.40 | 0 | – | – |
| PSCC | 8× | 18 | -3.50 | 0.32 | 0 | – | – |
| PSCE | 1× | 99 | 6.85 | 1.29 | 0 | – | – |
| PSCE | 2× | 99 | 3.45 | 1.13 | 0 | – | – |
| PSCE | 4× | 99 | -3.29 | 0.90 | 0 | – | – |
| PSCE | 8× | 100 | -16.69 | 0.61 | 0 | – | – |
| PSCI | 1× | 16 | 0.43 | 1.10 | 0 | – | – |
| PSCI | 2× | 16 | 0.27 | 1.06 | 0 | – | – |
| PSCI | 4× | 17 | -0.10 | 0.98 | 0 | – | – |
| PSCI | 8× | 17 | -0.80 | 0.85 | 0 | – | – |
| PSL | 1× | 34 | 1.17 | 1.32 | 0 | – | – |
| PSL | 2× | 34 | 0.80 | 1.20 | 0 | – | – |
| PSL | 4× | 35 | 0.03 | 1.01 | 0 | – | – |
| PSL | 8× | 36 | -1.57 | 0.73 | 0 | – | – |
| PSO | 1× | 159 | 13.42 | 1.54 | 0 | – | – |
| PSO | 2× | 159 | 8.71 | 1.30 | 0 | – | – |
| PSO | 4× | 159 | -0.58 | 0.98 | 0 | – | – |
| PSO | 8× | 159 | -18.60 | 0.63 | 0 | – | – |
| PSP | 1× | 66 | -4.52 | 0.45 | 0 | – | – |
| PSP | 2× | 66 | -6.01 | 0.37 | 0 | – | – |
| PSP | 4× | 67 | -9.00 | 0.27 | 0 | – | – |
| PSP | 8× | 68 | -15.02 | 0.16 | 0 | – | – |
| PSR | 1× | 16 | 0.99 | 1.29 | 0 | – | – |
| PSR | 2× | 17 | 0.82 | 1.23 | 0 | – | – |
| PSR | 4× | 17 | 0.50 | 1.13 | 0 | – | – |
| PSR | 8× | 18 | -0.22 | 0.95 | 0 | – | – |
| PTA | 1× | 85 | -4.78 | 0.45 | 0 | – | – |
| PTA | 2× | 85 | -6.31 | 0.38 | 0 | – | – |
| PTA | 4× | 85 | -9.36 | 0.28 | 0 | – | – |
| PTA | 8× | 85 | -15.39 | 0.17 | 0 | – | – |
| PTCT | 1× | 80 | 6.17 | 1.31 | 0 | – | – |
| PTCT | 2× | 80 | 5.12 | 1.24 | 0 | – | – |
| PTCT | 4× | 80 | 3.02 | 1.13 | 0 | – | – |
| PTCT | 8× | 80 | -1.14 | 0.96 | 0 | – | – |
| PTF | 1× | 84 | -1.37 | 0.93 | 0 | – | – |
| PTF | 2× | 85 | -2.30 | 0.88 | 0 | – | – |
| PTF | 4× | 85 | -4.10 | 0.80 | 0 | – | – |
| PTF | 8× | 85 | -7.66 | 0.68 | 0 | – | – |
| PTH | 1× | 79 | 1.01 | 1.06 | 0 | – | – |
| PTH | 2× | 80 | 0.16 | 1.01 | 0 | – | – |
| PTH | 4× | 80 | -1.54 | 0.91 | 0 | – | – |
| PTH | 8× | 82 | -5.06 | 0.75 | 0 | – | – |
| PUI | 1× | 43 | -2.23 | 0.58 | 0 | – | – |
| PUI | 2× | 43 | -2.84 | 0.51 | 0 | – | – |
| PUI | 4× | 43 | -4.07 | 0.41 | 0 | – | – |
| PUI | 8× | 44 | -6.63 | 0.28 | 0 | – | – |
| PXI | 1× | 74 | 14.36 | 1.90 | 0 | – | – |
| PXI | 2× | 76 | 13.18 | 1.78 | 0 | – | – |
| PXI | 4× | 76 | 10.88 | 1.59 | 0 | – | – |
| PXI | 8× | 78 | 6.10 | 1.27 | 0 | – | – |
| QABA | 1× | 69 | 5.61 | 1.55 | 0 | – | – |
| QABA | 2× | 69 | 4.72 | 1.44 | 0 | – | – |
| QABA | 4× | 70 | 2.92 | 1.24 | 0 | – | – |
| QABA | 8× | 72 | -0.80 | 0.95 | 0 | – | – |
| QCLN | 1× | 118 | 5.93 | 1.23 | 0 | – | – |
| QCLN | 2× | 119 | 4.48 | 1.16 | 0 | – | – |
| QCLN | 4× | 119 | 1.59 | 1.05 | 0 | – | – |
| QCLN | 8× | 119 | -4.13 | 0.88 | 0 | – | – |
| QDEF | 1× | 38 | 2.02 | 1.83 | 0 | – | – |
| QDEF | 2× | 38 | 1.57 | 1.57 | 0 | – | – |
| QDEF | 4× | 40 | 0.57 | 1.16 | 0 | – | – |
| QDEF | 8× | 40 | -1.32 | 0.74 | 0 | – | – |
| QDF | 1× | 14 | -0.64 | 0.46 | 0 | – | – |
| QDF | 2× | 14 | -0.80 | 0.40 | 0 | – | – |
| QDF | 4× | 15 | -1.17 | 0.31 | 0 | – | – |
| QDF | 8× | 15 | -1.85 | 0.20 | 0 | – | – |
| QQXT | 1× | 29 | -1.88 | 0.52 | 0 | – | – |
| QQXT | 2× | 29 | -2.19 | 0.47 | 0 | – | – |
| QQXT | 4× | 29 | -2.81 | 0.39 | 0 | – | – |
| QQXT | 8× | 31 | -4.22 | 0.26 | 0 | – | – |
| QTEC | 1× | 132 | 9.72 | 1.60 | 0 | – | – |
| QTEC | 2× | 132 | 8.38 | 1.49 | 0 | – | – |
| QTEC | 4× | 132 | 5.67 | 1.30 | 0 | – | – |
| QTEC | 8× | 132 | 0.30 | 1.01 | 0 | – | – |
| QTRX | 1× | 28 | 7.01 | 2.09 | 0 | – | – |
| QTRX | 2× | 29 | 6.52 | 1.97 | 0 | – | – |
| QTRX | 4× | 29 | 5.58 | 1.75 | 0 | – | – |
| QTRX | 8× | 29 | 3.71 | 1.43 | 0 | – | – |
| QVAL | 1× | 37 | -0.95 | 0.86 | 0 | – | – |
| QVAL | 2× | 37 | -1.45 | 0.80 | 0 | – | – |
| QVAL | 4× | 37 | -2.46 | 0.70 | 0 | – | – |
| QVAL | 8× | 37 | -4.48 | 0.55 | 0 | – | – |
| RBA | 1× | 146 | -6.91 | 0.64 | 0 | – | – |
| RBA | 2× | 146 | -8.68 | 0.59 | 0 | – | – |
| RBA | 4× | 146 | -12.20 | 0.49 | 0 | – | – |
| RBA | 8× | 147 | -19.23 | 0.36 | 0 | – | – |
| RBC | 1× | 130 | 13.61 | 1.67 | 0 | – | – |
| RBC | 2× | 133 | 12.15 | 1.57 | 0 | – | – |
| RBC | 4× | 134 | 9.32 | 1.39 | 0 | – | – |
| RBC | 8× | 136 | 3.49 | 1.12 | 0 | – | – |
| RCI | 1× | 181 | 2.91 | 1.15 | 0 | – | – |
| RCI | 2× | 181 | 0.68 | 1.03 | 0 | – | – |
| RCI | 4× | 181 | -3.76 | 0.85 | 0 | – | – |
| RCI | 8× | 183 | -12.71 | 0.61 | 0 | – | – |
| RCL | 1× | 133 | -13.01 | 0.57 | 0 | – | – |
| RCL | 2× | 133 | -14.34 | 0.54 | 0 | – | – |
| RCL | 4× | 133 | -16.97 | 0.49 | 0 | – | – |
| RCL | 8× | 134 | -22.30 | 0.42 | 0 | – | – |
| RDVY | 1× | 84 | -0.19 | 0.98 | 0 | – | – |
| RDVY | 2× | 84 | -1.22 | 0.88 | 0 | – | – |
| RDVY | 4× | 84 | -3.28 | 0.72 | 0 | – | – |
| RDVY | 8× | 84 | -7.38 | 0.51 | 0 | – | – |
| REG | 1× | 104 | 7.27 | 1.56 | 0 | – | – |
| REG | 2× | 104 | 6.07 | 1.44 | 0 | – | – |
| REG | 4× | 104 | 3.70 | 1.23 | 0 | – | – |
| REG | 8× | 104 | -0.98 | 0.95 | 0 | – | – |
| RELY | 1× | 60 | 7.08 | 1.63 | 0 | – | – |
| RELY | 2× | 60 | 5.77 | 1.47 | 0 | – | – |
| RELY | 4× | 60 | 3.15 | 1.22 | 0 | – | – |
| RELY | 8× | 60 | -2.04 | 0.89 | 0 | – | – |
| REPL | 1× | 40 | -9.91 | 0.25 | 0 | – | – |
| REPL | 2× | 40 | -10.66 | 0.24 | 0 | – | – |
| REPL | 4× | 40 | -12.15 | 0.21 | 0 | – | – |
| REPL | 8× | 40 | -15.10 | 0.17 | 0 | – | – |
| RETL | 1× | 136 | -0.05 | 1.00 | 0 | – | – |
| RETL | 2× | 137 | -3.53 | 0.93 | 0 | – | – |
| RETL | 4× | 137 | -10.41 | 0.82 | 0 | – | – |
| RETL | 8× | 137 | -23.79 | 0.65 | 0 | – | – |
| RF | 1× | 37 | -3.11 | 0.54 | 0 | – | – |
| RF | 2× | 37 | -3.82 | 0.48 | 0 | – | – |
| RF | 4× | 37 | -5.21 | 0.40 | 0 | – | – |
| RF | 8× | 37 | -7.95 | 0.28 | 0 | – | – |
| RH | 1× | 94 | 0.61 | 1.03 | 0 | – | – |
| RH | 2× | 94 | -0.43 | 0.98 | 0 | – | – |
| RH | 4× | 94 | -2.29 | 0.90 | 0 | – | – |
| RH | 8× | 94 | -6.04 | 0.77 | 0 | – | – |
| RHP | 1× | 78 | -1.71 | 0.89 | 0 | – | – |
| RHP | 2× | 78 | -2.49 | 0.85 | 0 | – | – |
| RHP | 4× | 78 | -4.07 | 0.77 | 0 | – | – |
| RHP | 8× | 78 | -7.22 | 0.65 | 0 | – | – |
| RIG | 1× | 173 | 24.66 | 1.37 | 0 | – | – |
| RIG | 2× | 173 | 14.01 | 1.19 | 0 | – | – |
| RIG | 4× | 173 | -6.51 | 0.93 | 0 | – | – |
| RIG | 8× | 174 | -45.06 | 0.62 | 0 | – | – |
| RINF | 1× | 19 | -1.57 | 0.28 | 0 | – | – |
| RINF | 2× | 19 | -1.84 | 0.24 | 0 | – | – |
| RINF | 4× | 19 | -2.37 | 0.19 | 0 | – | – |
| RINF | 8× | 19 | -3.42 | 0.12 | 0 | – | – |
| RL | 1× | 146 | -9.18 | 0.72 | 0 | – | – |
| RL | 2× | 146 | -10.63 | 0.68 | 0 | – | – |
| RL | 4× | 146 | -13.47 | 0.63 | 0 | – | – |
| RL | 8× | 146 | -19.11 | 0.53 | 0 | – | – |
| RMBS | 1× | 181 | 6.39 | 1.18 | 0 | – | – |
| RMBS | 2× | 182 | 2.57 | 1.07 | 0 | – | – |
| RMBS | 4× | 182 | -4.92 | 0.89 | 0 | – | – |
| RMBS | 8× | 182 | -19.50 | 0.66 | 0 | – | – |
| RNP | 1× | 0 | 0.00 | – | 0 | – | – |
| RNP | 2× | 0 | 0.00 | – | 0 | – | – |
| RNP | 4× | 0 | 0.00 | – | 0 | – | – |
| RNP | 8× | 0 | 0.00 | – | 0 | – | – |
| ROBO | 1× | 112 | -0.08 | 0.99 | 0 | – | – |
| ROBO | 2× | 112 | -1.38 | 0.89 | 0 | – | – |
| ROBO | 4× | 112 | -3.95 | 0.73 | 0 | – | – |
| ROBO | 8× | 112 | -9.05 | 0.52 | 0 | – | – |
| ROBT | 1× | 46 | -1.59 | 0.72 | 0 | – | – |
| ROBT | 2× | 46 | -2.19 | 0.65 | 0 | – | – |
| ROBT | 4× | 47 | -3.44 | 0.54 | 0 | – | – |
| ROBT | 8× | 47 | -5.87 | 0.39 | 0 | – | – |
| ROK | 1× | 176 | -12.62 | 0.60 | 0 | – | – |
| ROK | 2× | 176 | -14.31 | 0.56 | 0 | – | – |
| ROK | 4× | 176 | -17.69 | 0.51 | 0 | – | – |
| ROK | 8× | 176 | -24.38 | 0.41 | 0 | – | – |
| ROM | 1× | 119 | -0.79 | 0.98 | 0 | – | – |
| ROM | 2× | 119 | -2.22 | 0.94 | 0 | – | – |
| ROM | 4× | 120 | -5.11 | 0.86 | 0 | – | – |
| ROM | 8× | 122 | -10.98 | 0.74 | 0 | – | – |
| ROP | 1× | 152 | 8.54 | 1.41 | 0 | – | – |
| ROP | 2× | 152 | 6.97 | 1.32 | 0 | – | – |
| ROP | 4× | 153 | 3.91 | 1.16 | 0 | – | – |
| ROP | 8× | 153 | -2.15 | 0.93 | 0 | – | – |
| RPM | 1× | 255 | 10.35 | 1.37 | 0 | – | – |
| RPM | 2× | 256 | 7.55 | 1.25 | 0 | – | – |
| RPM | 4× | 256 | 2.03 | 1.06 | 0 | – | – |
| RPM | 8× | 256 | -8.86 | 0.79 | 0 | – | – |
| RSP | 1× | 158 | -3.21 | 0.84 | 0 | – | – |
| RSP | 2× | 158 | -4.78 | 0.77 | 0 | – | – |
| RSP | 4× | 158 | -7.89 | 0.67 | 0 | – | – |
| RSP | 8× | 159 | -14.15 | 0.51 | 0 | – | – |
| RUN | 1× | 0 | 0.00 | – | 0 | – | – |
| RUN | 2× | 0 | 0.00 | – | 0 | – | – |
| RUN | 4× | 0 | 0.00 | – | 0 | – | – |
| RUN | 8× | 0 | 0.00 | – | 0 | – | – |
| RWM | 1× | 197 | -10.57 | 0.54 | 0 | – | – |
| RWM | 2× | 197 | -13.49 | 0.47 | 0 | – | – |
| RWM | 4× | 198 | -19.35 | 0.37 | 0 | – | – |
| RWM | 8× | 199 | -30.93 | 0.25 | 0 | – | – |
| RWT | 1× | 141 | 1.28 | 1.04 | 0 | – | – |
| RWT | 2× | 141 | -2.66 | 0.92 | 0 | – | – |
| RWT | 4× | 141 | -10.45 | 0.74 | 0 | – | – |
| RWT | 8× | 141 | -25.64 | 0.51 | 0 | – | – |
| RXI | 1× | 49 | 7.03 | 1.99 | 0 | – | – |
| RXI | 2× | 49 | 6.55 | 1.88 | 0 | – | – |
| RXI | 4× | 49 | 5.53 | 1.69 | 0 | – | – |
| RXI | 8× | 50 | 3.47 | 1.37 | 0 | – | – |
| RYAN | 1× | 70 | 7.73 | 1.87 | 0 | – | – |
| RYAN | 2× | 70 | 6.83 | 1.72 | 0 | – | – |
| RYAN | 4× | 70 | 5.03 | 1.47 | 0 | – | – |
| RYAN | 8× | 70 | 1.45 | 1.11 | 0 | – | – |
| SA | 1× | 151 | 1.94 | 1.06 | 0 | – | – |
| SA | 2× | 151 | -1.55 | 0.96 | 0 | – | – |
| SA | 4× | 152 | -8.56 | 0.79 | 0 | – | – |
| SA | 8× | 152 | -22.14 | 0.58 | 0 | – | – |
| SAA | 1× | 18 | -1.66 | 0.72 | 0 | – | – |
| SAA | 2× | 18 | -1.94 | 0.68 | 0 | – | – |
| SAA | 4× | 18 | -2.50 | 0.61 | 0 | – | – |
| SAA | 8× | 18 | -3.61 | 0.51 | 0 | – | – |
| SAIC | 1× | 82 | 3.97 | 1.41 | 0 | – | – |
| SAIC | 2× | 82 | 3.13 | 1.30 | 0 | – | – |
| SAIC | 4× | 84 | 1.38 | 1.11 | 0 | – | – |
| SAIC | 8× | 84 | -2.02 | 0.87 | 0 | – | – |
| SB | 1× | 111 | -14.60 | 0.65 | 0 | – | – |
| SB | 2× | 111 | -26.15 | 0.50 | 0 | – | – |
| SB | 4× | 111 | -48.29 | 0.32 | 0 | – | – |
| SB | 8× | 112 | -89.29 | 0.16 | 0 | – | – |
| SCCO | 1× | 83 | -0.72 | 0.96 | 0 | – | – |
| SCCO | 2× | 83 | -1.66 | 0.91 | 0 | – | – |
| SCCO | 4× | 83 | -3.57 | 0.82 | 0 | – | – |
| SCCO | 8× | 83 | -7.34 | 0.69 | 0 | – | – |
| SCHE | 1× | 100 | 6.37 | 1.49 | 0 | – | – |
| SCHE | 2× | 100 | 4.80 | 1.34 | 0 | – | – |
| SCHE | 4× | 100 | 1.68 | 1.10 | 0 | – | – |
| SCHE | 8× | 101 | -4.62 | 0.79 | 0 | – | – |
| SCHF | 1× | 110 | 7.67 | 1.54 | 0 | – | – |
| SCHF | 2× | 110 | 6.11 | 1.39 | 0 | – | – |
| SCHF | 4× | 110 | 3.02 | 1.17 | 0 | – | – |
| SCHF | 8× | 110 | -3.09 | 0.87 | 0 | – | – |
| SCHM | 1× | 142 | -0.14 | 0.99 | 0 | – | – |
| SCHM | 2× | 142 | -1.70 | 0.91 | 0 | – | – |
| SCHM | 4× | 143 | -4.85 | 0.78 | 0 | – | – |
| SCHM | 8× | 143 | -11.03 | 0.59 | 0 | – | – |
| SCHV | 1× | 175 | 2.32 | 1.14 | 0 | – | – |
| SCHV | 2× | 175 | 0.35 | 1.02 | 0 | – | – |
| SCHV | 4× | 175 | -3.57 | 0.83 | 0 | – | – |
| SCHV | 8× | 176 | -11.40 | 0.58 | 0 | – | – |
| SCJ | 1× | 36 | -0.11 | 0.97 | 0 | – | – |
| SCJ | 2× | 37 | -0.53 | 0.88 | 0 | – | – |
| SCJ | 4× | 37 | -1.33 | 0.74 | 0 | – | – |
| SCJ | 8× | 37 | -2.94 | 0.53 | 0 | – | – |
| SCO | 1× | 0 | 0.00 | – | 0 | – | – |
| SCO | 2× | 0 | 0.00 | – | 0 | – | – |
| SCO | 4× | 0 | 0.00 | – | 0 | – | – |
| SCO | 8× | 0 | 0.00 | – | 0 | – | – |
| SDS | 1× | 277 | -6.79 | 0.78 | 0 | – | – |
| SDS | 2× | 277 | -11.73 | 0.66 | 0 | – | – |
| SDS | 4× | 277 | -21.44 | 0.51 | 0 | – | – |
| SDS | 8× | 279 | -40.51 | 0.34 | 0 | – | – |
| SE | 1× | 178 | 6.54 | 1.13 | 0 | – | – |
| SE | 2× | 178 | 4.32 | 1.08 | 0 | – | – |
| SE | 4× | 178 | -0.15 | 1.00 | 0 | – | – |
| SE | 8× | 178 | -8.84 | 0.86 | 0 | – | – |
| SF | 1× | 142 | 22.16 | 1.94 | 0 | – | – |
| SF | 2× | 142 | 20.33 | 1.81 | 0 | – | – |
| SF | 4× | 142 | 16.63 | 1.60 | 0 | – | – |
| SF | 8× | 142 | 9.34 | 1.28 | 0 | – | – |
| SFD | 1× | 71 | -0.03 | 1.00 | 0 | – | – |
| SFD | 2× | 71 | -1.27 | 0.88 | 0 | – | – |
| SFD | 4× | 71 | -3.73 | 0.71 | 0 | – | – |
| SFD | 8× | 72 | -8.75 | 0.49 | 0 | – | – |
| SHAK | 1× | 71 | -13.20 | 0.33 | 0 | – | – |
| SHAK | 2× | 71 | -13.95 | 0.32 | 0 | – | – |
| SHAK | 4× | 71 | -15.42 | 0.29 | 0 | – | – |
| SHAK | 8× | 71 | -18.35 | 0.25 | 0 | – | – |
| SHG | 1× | 240 | -4.06 | 0.86 | 0 | – | – |
| SHG | 2× | 240 | -7.49 | 0.77 | 0 | – | – |
| SHG | 4× | 241 | -14.33 | 0.62 | 0 | – | – |
| SHG | 8× | 243 | -27.88 | 0.43 | 0 | – | – |
| SHLD | 1× | 0 | 0.00 | – | 0 | – | – |
| SHLD | 2× | 0 | 0.00 | – | 0 | – | – |
| SHLD | 4× | 0 | 0.00 | – | 0 | – | – |
| SHLD | 8× | 0 | 0.00 | – | 0 | – | – |
| SHO | 1× | 94 | -3.52 | 0.79 | 0 | – | – |
| SHO | 2× | 94 | -5.99 | 0.69 | 0 | – | – |
| SHO | 4× | 94 | -10.85 | 0.53 | 0 | – | – |
| SHO | 8× | 94 | -20.19 | 0.35 | 0 | – | – |
| SHOP | 1× | 92 | -11.79 | 0.57 | 0 | – | – |
| SHOP | 2× | 92 | -12.82 | 0.55 | 0 | – | – |
| SHOP | 4× | 92 | -14.86 | 0.51 | 0 | – | – |
| SHOP | 8× | 92 | -18.90 | 0.44 | 0 | – | – |
| SHW | 1× | 160 | 2.34 | 1.10 | 0 | – | – |
| SHW | 2× | 160 | 0.75 | 1.03 | 0 | – | – |
| SHW | 4× | 160 | -2.41 | 0.91 | 0 | – | – |
| SHW | 8× | 161 | -8.77 | 0.73 | 0 | – | – |
| SHYG | 1× | 93 | -1.29 | 0.70 | 0 | – | – |
| SHYG | 2× | 93 | -2.46 | 0.53 | 0 | – | – |
| SHYG | 4× | 93 | -4.79 | 0.34 | 0 | – | – |
| SHYG | 8× | 93 | -9.41 | 0.17 | 0 | – | – |
| SIBN | 1× | 34 | 4.93 | 1.43 | 0 | – | – |
| SIBN | 2× | 34 | 4.28 | 1.35 | 0 | – | – |
| SIBN | 4× | 34 | 3.00 | 1.23 | 0 | – | – |
| SIBN | 8× | 34 | 0.46 | 1.03 | 0 | – | – |
| SIGI | 1× | 108 | -3.85 | 0.76 | 0 | – | – |
| SIGI | 2× | 108 | -4.98 | 0.71 | 0 | – | – |
| SIGI | 4× | 109 | -7.28 | 0.62 | 0 | – | – |
| SIGI | 8× | 110 | -11.85 | 0.48 | 0 | – | – |
| SIL | 1× | 261 | -6.57 | 0.83 | 0 | – | – |
| SIL | 2× | 261 | -10.32 | 0.75 | 0 | – | – |
| SIL | 4× | 261 | -17.72 | 0.63 | 0 | – | – |
| SIL | 8× | 261 | -32.17 | 0.46 | 0 | – | – |
| SILJ | 1× | 93 | -3.36 | 0.83 | 0 | – | – |
| SILJ | 2× | 93 | -5.80 | 0.74 | 0 | – | – |
| SILJ | 4× | 93 | -10.66 | 0.60 | 0 | – | – |
| SILJ | 8× | 93 | -20.22 | 0.42 | 0 | – | – |
| SILV | 1× | 58 | 5.58 | 1.43 | 0 | – | – |
| SILV | 2× | 58 | 3.03 | 1.20 | 0 | – | – |
| SILV | 4× | 58 | -2.04 | 0.89 | 0 | – | – |
| SILV | 8× | 58 | -12.02 | 0.57 | 0 | – | – |
| SIMO | 1× | 154 | 18.80 | 1.68 | 0 | – | – |
| SIMO | 2× | 154 | 16.92 | 1.58 | 0 | – | – |
| SIMO | 4× | 154 | 13.13 | 1.41 | 0 | – | – |
| SIMO | 8× | 155 | 5.58 | 1.15 | 0 | – | – |
| SIVR | 1× | 49 | -0.08 | 0.99 | 0 | – | – |
| SIVR | 2× | 49 | -0.98 | 0.89 | 0 | – | – |
| SIVR | 4× | 50 | -2.84 | 0.73 | 0 | – | – |
| SIVR | 8× | 50 | -6.44 | 0.52 | 0 | – | – |
| SLF | 1× | 245 | 0.13 | 1.00 | 0 | – | – |
| SLF | 2× | 245 | -2.95 | 0.90 | 0 | – | – |
| SLF | 4× | 246 | -9.08 | 0.73 | 0 | – | – |
| SLF | 8× | 246 | -21.05 | 0.52 | 0 | – | – |
| SLG | 1× | 247 | -1.79 | 0.96 | 0 | – | – |
| SLG | 2× | 247 | -4.64 | 0.90 | 0 | – | – |
| SLG | 4× | 247 | -10.31 | 0.79 | 0 | – | – |
| SLG | 8× | 247 | -21.36 | 0.64 | 0 | – | – |
| SLI | 1× | 62 | 9.31 | 1.40 | 0 | – | – |
| SLI | 2× | 62 | 5.58 | 1.21 | 0 | – | – |
| SLI | 4× | 62 | -1.75 | 0.95 | 0 | – | – |
| SLI | 8× | 62 | -15.80 | 0.64 | 0 | – | – |
| SLVP | 1× | 114 | 4.77 | 1.25 | 0 | – | – |
| SLVP | 2× | 114 | 1.82 | 1.08 | 0 | – | – |
| SLVP | 4× | 114 | -4.03 | 0.85 | 0 | – | – |
| SLVP | 8× | 114 | -15.49 | 0.57 | 0 | – | – |
| SLX | 1× | 129 | 0.71 | 1.04 | 0 | – | – |
| SLX | 2× | 130 | -0.92 | 0.96 | 0 | – | – |
| SLX | 4× | 133 | -4.27 | 0.82 | 0 | – | – |
| SLX | 8× | 137 | -11.17 | 0.62 | 0 | – | – |
| SM | 1× | 166 | 27.65 | 1.51 | 0 | – | – |
| SM | 2× | 166 | 22.99 | 1.40 | 0 | – | – |
| SM | 4× | 166 | 13.82 | 1.22 | 0 | – | – |
| SM | 8× | 166 | -3.81 | 0.95 | 0 | – | – |
| SMDV | 1× | 55 | -1.86 | 0.70 | 0 | – | – |
| SMDV | 2× | 55 | -2.48 | 0.64 | 0 | – | – |
| SMDV | 4× | 55 | -3.71 | 0.53 | 0 | – | – |
| SMDV | 8× | 56 | -6.24 | 0.39 | 0 | – | – |
| SMG | 1× | 0 | 0.00 | – | 0 | – | – |
| SMG | 2× | 0 | 0.00 | – | 0 | – | – |
| SMG | 4× | 0 | 0.00 | – | 0 | – | – |
| SMG | 8× | 0 | 0.00 | – | 0 | – | – |
| SMPL | 1× | 77 | -0.50 | 0.96 | 0 | – | – |
| SMPL | 2× | 77 | -1.53 | 0.90 | 0 | – | – |
| SMPL | 4× | 77 | -3.59 | 0.79 | 0 | – | – |
| SMPL | 8× | 77 | -7.69 | 0.62 | 0 | – | – |
| SNA | 1× | 112 | 9.05 | 1.58 | 0 | – | – |
| SNA | 2× | 112 | 7.96 | 1.48 | 0 | – | – |
| SNA | 4× | 112 | 5.71 | 1.31 | 0 | – | – |
| SNA | 8× | 112 | 1.24 | 1.06 | 0 | – | – |
| SNAP | 1× | 54 | -5.58 | 0.60 | 0 | – | – |
| SNAP | 2× | 54 | -6.64 | 0.55 | 0 | – | – |
| SNAP | 4× | 54 | -8.74 | 0.47 | 0 | – | – |
| SNAP | 8× | 54 | -12.87 | 0.35 | 0 | – | – |
| SNOW | 1× | 49 | -7.23 | 0.56 | 0 | – | – |
| SNOW | 2× | 49 | -7.73 | 0.54 | 0 | – | – |
| SNOW | 4× | 49 | -8.64 | 0.51 | 0 | – | – |
| SNOW | 8× | 49 | -10.54 | 0.45 | 0 | – | – |
| SNPS | 1× | 67 | -10.61 | 0.33 | 0 | – | – |
| SNPS | 2× | 67 | -11.26 | 0.32 | 0 | – | – |
| SNPS | 4× | 67 | -12.49 | 0.29 | 0 | – | – |
| SNPS | 8× | 67 | -15.01 | 0.25 | 0 | – | – |
| SNSR | 1× | 48 | -1.59 | 0.78 | 0 | – | – |
| SNSR | 2× | 48 | -2.28 | 0.71 | 0 | – | – |
| SNSR | 4× | 49 | -3.72 | 0.59 | 0 | – | – |
| SNSR | 8× | 49 | -6.52 | 0.44 | 0 | – | – |
| SNX | 1× | 176 | -7.77 | 0.73 | 0 | – | – |
| SNX | 2× | 176 | -9.50 | 0.68 | 0 | – | – |
| SNX | 4× | 177 | -13.02 | 0.61 | 0 | – | – |
| SNX | 8× | 177 | -19.96 | 0.49 | 0 | – | – |
| SNY | 1× | 246 | 6.25 | 1.22 | 0 | – | – |
| SNY | 2× | 246 | 3.20 | 1.10 | 0 | – | – |
| SNY | 4× | 246 | -2.84 | 0.92 | 0 | – | – |
| SNY | 8× | 246 | -14.68 | 0.67 | 0 | – | – |
| SO | 1× | 242 | 4.15 | 1.17 | 0 | – | – |
| SO | 2× | 242 | 1.38 | 1.05 | 0 | – | – |
| SO | 4× | 243 | -4.16 | 0.87 | 0 | – | – |
| SO | 8× | 243 | -14.99 | 0.62 | 0 | – | – |
| SPB | 1× | 109 | 0.08 | 1.00 | 0 | – | – |
| SPB | 2× | 109 | -1.10 | 0.95 | 0 | – | – |
| SPB | 4× | 109 | -3.43 | 0.84 | 0 | – | – |
| SPB | 8× | 109 | -8.05 | 0.69 | 0 | – | – |
| SPFF | 1× | 74 | -4.58 | 0.44 | 0 | – | – |
| SPFF | 2× | 74 | -6.56 | 0.33 | 0 | – | – |
| SPFF | 4× | 74 | -10.49 | 0.20 | 0 | – | – |
| SPFF | 8× | 75 | -18.44 | 0.08 | 0 | – | – |
| SPLV | 1× | 94 | 3.61 | 1.44 | 0 | – | – |
| SPLV | 2× | 94 | 2.53 | 1.28 | 0 | – | – |
| SPLV | 4× | 94 | 0.38 | 1.04 | 0 | – | – |
| SPLV | 8× | 94 | -3.89 | 0.73 | 0 | – | – |
| SPOK | 1× | 52 | 10.13 | 2.10 | 0 | – | – |
| SPOK | 2× | 52 | 8.59 | 1.83 | 0 | – | – |
| SPOK | 4× | 52 | 5.52 | 1.44 | 0 | – | – |
| SPOK | 8× | 52 | -0.54 | 0.97 | 0 | – | – |
| SPOT | 1× | 31 | 1.04 | 1.13 | 0 | – | – |
| SPOT | 2× | 31 | 0.75 | 1.09 | 0 | – | – |
| SPOT | 4× | 31 | 0.14 | 1.02 | 0 | – | – |
| SPOT | 8× | 32 | -1.16 | 0.88 | 0 | – | – |
| SPXU | 1× | 199 | -16.40 | 0.50 | 0 | – | – |
| SPXU | 2× | 199 | -20.84 | 0.44 | 0 | – | – |
| SPXU | 4× | 199 | -29.60 | 0.35 | 0 | – | – |
| SPXU | 8× | 200 | -46.74 | 0.24 | 0 | – | – |
| SRE | 1× | 154 | 1.17 | 1.06 | 0 | – | – |
| SRE | 2× | 154 | -0.51 | 0.98 | 0 | – | – |
| SRE | 4× | 154 | -3.88 | 0.83 | 0 | – | – |
| SRE | 8× | 154 | -10.55 | 0.64 | 0 | – | – |
| SSL | 1× | 200 | 7.51 | 1.14 | 0 | – | – |
| SSL | 2× | 200 | 2.84 | 1.05 | 0 | – | – |
| SSL | 4× | 200 | -6.34 | 0.90 | 0 | – | – |
| SSL | 8× | 200 | -24.14 | 0.70 | 0 | – | – |
| ST | 1× | 119 | -8.92 | 0.62 | 0 | – | – |
| ST | 2× | 119 | -10.38 | 0.58 | 0 | – | – |
| ST | 4× | 119 | -13.27 | 0.51 | 0 | – | – |
| ST | 8× | 119 | -19.01 | 0.41 | 0 | – | – |
| STLD | 1× | 204 | 12.27 | 1.29 | 0 | – | – |
| STLD | 2× | 204 | 9.60 | 1.22 | 0 | – | – |
| STLD | 4× | 204 | 4.37 | 1.09 | 0 | – | – |
| STLD | 8× | 206 | -6.18 | 0.89 | 0 | – | – |
| STM | 1× | 67 | -5.71 | 0.55 | 0 | – | – |
| STM | 2× | 67 | -6.53 | 0.51 | 0 | – | – |
| STM | 4× | 67 | -8.14 | 0.45 | 0 | – | – |
| STM | 8× | 67 | -11.30 | 0.35 | 0 | – | – |
| STN | 1× | 86 | 9.43 | 1.99 | 0 | – | – |
| STN | 2× | 88 | 8.17 | 1.78 | 0 | – | – |
| STN | 4× | 89 | 5.70 | 1.46 | 0 | – | – |
| STN | 8× | 89 | 0.83 | 1.05 | 0 | – | – |
| SU | 1× | 141 | 4.19 | 1.15 | 0 | – | – |
| SU | 2× | 141 | 2.08 | 1.07 | 0 | – | – |
| SU | 4× | 141 | -2.13 | 0.93 | 0 | – | – |
| SU | 8× | 142 | -10.51 | 0.73 | 0 | – | – |
| SUI | 1× | 113 | 4.03 | 1.27 | 0 | – | – |
| SUI | 2× | 113 | 2.94 | 1.19 | 0 | – | – |
| SUI | 4× | 113 | 0.70 | 1.04 | 0 | – | – |
| SUI | 8× | 114 | -3.80 | 0.82 | 0 | – | – |
| SWK | 1× | 172 | 1.46 | 1.05 | 0 | – | – |
| SWK | 2× | 172 | -0.25 | 0.99 | 0 | – | – |
| SWK | 4× | 172 | -3.71 | 0.89 | 0 | – | – |
| SWK | 8× | 172 | -10.50 | 0.73 | 0 | – | – |
| SWX | 1× | 134 | -7.16 | 0.66 | 0 | – | – |
| SWX | 2× | 134 | -8.57 | 0.62 | 0 | – | – |
| SWX | 4× | 134 | -11.43 | 0.54 | 0 | – | – |
| SWX | 8× | 134 | -17.06 | 0.43 | 0 | – | – |
| TAL | 1× | 131 | -2.88 | 0.94 | 0 | – | – |
| TAL | 2× | 131 | -7.32 | 0.86 | 0 | – | – |
| TAL | 4× | 131 | -15.98 | 0.73 | 0 | – | – |
| TAL | 8× | 131 | -32.55 | 0.54 | 0 | – | – |
| TAN | 1× | 150 | -6.06 | 0.80 | 0 | – | – |
| TAN | 2× | 150 | -7.68 | 0.76 | 0 | – | – |
| TAN | 4× | 150 | -10.89 | 0.69 | 0 | – | – |
| TAN | 8× | 150 | -17.25 | 0.57 | 0 | – | – |
| TCMD | 1× | 67 | -0.25 | 0.99 | 0 | – | – |
| TCMD | 2× | 67 | -1.76 | 0.92 | 0 | – | – |
| TCMD | 4× | 67 | -4.75 | 0.81 | 0 | – | – |
| TCMD | 8× | 67 | -10.68 | 0.65 | 0 | – | – |
| TD | 1× | 131 | -0.20 | 0.99 | 0 | – | – |
| TD | 2× | 132 | -1.74 | 0.91 | 0 | – | – |
| TD | 4× | 132 | -4.79 | 0.78 | 0 | – | – |
| TD | 8× | 132 | -10.80 | 0.59 | 0 | – | – |
| TDI | 1× | 27 | 2.63 | 2.18 | 0 | – | – |
| TDI | 2× | 27 | 2.20 | 1.88 | 0 | – | – |
| TDI | 4× | 27 | 1.34 | 1.43 | 0 | – | – |
| TDI | 8× | 27 | -0.38 | 0.91 | 0 | – | – |
| TDIV | 1× | 46 | -1.80 | 0.57 | 0 | – | – |
| TDIV | 2× | 46 | -2.33 | 0.50 | 0 | – | – |
| TDIV | 4× | 47 | -3.45 | 0.39 | 0 | – | – |
| TDIV | 8× | 47 | -5.63 | 0.26 | 0 | – | – |
| TDS | 1× | 196 | 4.02 | 1.12 | 0 | – | – |
| TDS | 2× | 196 | 0.28 | 1.01 | 0 | – | – |
| TDS | 4× | 196 | -7.13 | 0.84 | 0 | – | – |
| TDS | 8× | 196 | -21.56 | 0.61 | 0 | – | – |
| TDV | 1× | 61 | 1.64 | 1.28 | 0 | – | – |
| TDV | 2× | 61 | 0.95 | 1.15 | 0 | – | – |
| TDV | 4× | 62 | -0.48 | 0.94 | 0 | – | – |
| TDV | 8× | 62 | -3.29 | 0.66 | 0 | – | – |
| TDW | 1× | 158 | 6.29 | 1.16 | 0 | – | – |
| TDW | 2× | 158 | 3.43 | 1.08 | 0 | – | – |
| TDW | 4× | 158 | -2.19 | 0.95 | 0 | – | – |
| TDW | 8× | 158 | -13.05 | 0.76 | 0 | – | – |
| TDY | 1× | 193 | 0.89 | 1.03 | 0 | – | – |
| TDY | 2× | 193 | -1.05 | 0.96 | 0 | – | – |
| TDY | 4× | 193 | -4.81 | 0.85 | 0 | – | – |
| TDY | 8× | 193 | -12.41 | 0.68 | 0 | – | – |
| TECK | 1× | 48 | 13.28 | 2.64 | 0 | – | – |
| TECK | 2× | 48 | 12.61 | 2.46 | 0 | – | – |
| TECK | 4× | 48 | 11.28 | 2.16 | 0 | – | – |
| TECK | 8× | 48 | 8.62 | 1.73 | 0 | – | – |
| TEX | 1× | 154 | 13.96 | 1.44 | 0 | – | – |
| TEX | 2× | 154 | 11.79 | 1.35 | 0 | – | – |
| TEX | 4× | 154 | 7.44 | 1.20 | 0 | – | – |
| TEX | 8× | 155 | -1.21 | 0.97 | 0 | – | – |
| TFLO | 1× | 3 | -0.02 | 0.66 | 0 | – | – |
| TFLO | 2× | 3 | -0.06 | 0.28 | 0 | – | – |
| TFLO | 4× | 3 | -0.13 | 0.00 | 0 | – | – |
| TFLO | 8× | 3 | -0.27 | 0.00 | 0 | – | – |
| TGT | 1× | 74 | 0.99 | 1.08 | 0 | – | – |
| TGT | 2× | 74 | 0.22 | 1.02 | 0 | – | – |
| TGT | 4× | 74 | -1.32 | 0.90 | 0 | – | – |
| TGT | 8× | 74 | -4.35 | 0.73 | 0 | – | – |
| TGTX | 1× | 102 | -0.45 | 0.99 | 0 | – | – |
| TGTX | 2× | 102 | -2.95 | 0.92 | 0 | – | – |
| TGTX | 4× | 102 | -7.92 | 0.81 | 0 | – | – |
| TGTX | 8× | 102 | -17.67 | 0.65 | 0 | – | – |
| TH | 1× | 49 | 2.04 | 1.18 | 0 | – | – |
| TH | 2× | 49 | 0.93 | 1.07 | 0 | – | – |
| TH | 4× | 49 | -1.28 | 0.91 | 0 | – | – |
| TH | 8× | 49 | -5.65 | 0.69 | 0 | – | – |
| THQ | 1× | 72 | -3.07 | 0.61 | 0 | – | – |
| THQ | 2× | 72 | -4.36 | 0.52 | 0 | – | – |
| THQ | 4× | 72 | -6.93 | 0.40 | 0 | – | – |
| THQ | 8× | 74 | -12.29 | 0.26 | 0 | – | – |
| THRM | 1× | 89 | 5.02 | 1.24 | 0 | – | – |
| THRM | 2× | 89 | 3.98 | 1.19 | 0 | – | – |
| THRM | 4× | 89 | 1.89 | 1.08 | 0 | – | – |
| THRM | 8× | 90 | -2.37 | 0.91 | 0 | – | – |
| TIPZ | 1× | 54 | -1.30 | 0.58 | 0 | – | – |
| TIPZ | 2× | 55 | -1.93 | 0.47 | 0 | – | – |
| TIPZ | 4× | 55 | -3.17 | 0.33 | 0 | – | – |
| TIPZ | 8× | 55 | -5.64 | 0.19 | 0 | – | – |
| TLK | 1× | 129 | -4.89 | 0.77 | 0 | – | – |
| TLK | 2× | 129 | -6.86 | 0.70 | 0 | – | – |
| TLK | 4× | 129 | -10.77 | 0.59 | 0 | – | – |
| TLK | 8× | 130 | -18.57 | 0.44 | 0 | – | – |
| TMFC | 1× | 50 | 2.80 | 1.74 | 0 | – | – |
| TMFC | 2× | 50 | 2.12 | 1.49 | 0 | – | – |
| TMFC | 4× | 50 | 0.75 | 1.14 | 0 | – | – |
| TMFC | 8× | 51 | -2.07 | 0.73 | 0 | – | – |
| TNC | 1× | 166 | -0.39 | 0.99 | 0 | – | – |
| TNC | 2× | 167 | -2.22 | 0.93 | 0 | – | – |
| TNC | 4× | 168 | -5.88 | 0.83 | 0 | – | – |
| TNC | 8× | 171 | -13.29 | 0.67 | 0 | – | – |
| TOL | 1× | 160 | 5.52 | 1.16 | 0 | – | – |
| TOL | 2× | 160 | 3.48 | 1.10 | 0 | – | – |
| TOL | 4× | 160 | -0.55 | 0.99 | 0 | – | – |
| TOL | 8× | 161 | -8.61 | 0.81 | 0 | – | – |
| TOLZ | 1× | 39 | -0.91 | 0.78 | 0 | – | – |
| TOLZ | 2× | 39 | -1.39 | 0.69 | 0 | – | – |
| TOLZ | 4× | 41 | -2.46 | 0.55 | 0 | – | – |
| TOLZ | 8× | 41 | -4.48 | 0.38 | 0 | – | – |
| TPB | 1× | 65 | 6.08 | 1.66 | 0 | – | – |
| TPB | 2× | 65 | 5.04 | 1.50 | 0 | – | – |
| TPB | 4× | 65 | 2.99 | 1.25 | 0 | – | – |
| TPB | 8× | 65 | -1.09 | 0.93 | 0 | – | – |
| TPL | 1× | 74 | 3.09 | 1.20 | 0 | – | – |
| TPL | 2× | 74 | 2.33 | 1.15 | 0 | – | – |
| TPL | 4× | 74 | 0.77 | 1.05 | 0 | – | – |
| TPL | 8× | 77 | -2.38 | 0.88 | 0 | – | – |
| TRIN | 1× | 24 | 2.81 | 1.85 | 0 | – | – |
| TRIN | 2× | 24 | 2.25 | 1.61 | 0 | – | – |
| TRIN | 4× | 24 | 1.12 | 1.24 | 0 | – | – |
| TRIN | 8× | 24 | -1.11 | 0.83 | 0 | – | – |
| TRV | 1× | 129 | 2.22 | 1.16 | 0 | – | – |
| TRV | 2× | 129 | 0.94 | 1.06 | 0 | – | – |
| TRV | 4× | 131 | -1.72 | 0.90 | 0 | – | – |
| TRV | 8× | 131 | -6.89 | 0.66 | 0 | – | – |
| TSLA | 1× | 95 | 20.84 | 1.80 | 0 | – | – |
| TSLA | 2× | 95 | 19.86 | 1.74 | 0 | – | – |
| TSLA | 4× | 95 | 17.84 | 1.63 | 0 | – | – |
| TSLA | 8× | 96 | 13.78 | 1.44 | 0 | – | – |
| TSM | 1× | 132 | -1.97 | 0.91 | 0 | – | – |
| TSM | 2× | 132 | -3.44 | 0.85 | 0 | – | – |
| TSM | 4× | 132 | -6.31 | 0.75 | 0 | – | – |
| TSM | 8× | 132 | -12.07 | 0.60 | 0 | – | – |
| TTC | 1× | 107 | -4.58 | 0.68 | 0 | – | – |
| TTC | 2× | 107 | -5.68 | 0.63 | 0 | – | – |
| TTC | 4× | 108 | -7.90 | 0.54 | 0 | – | – |
| TTC | 8× | 108 | -12.27 | 0.42 | 0 | – | – |
| TWLO | 1× | 72 | -2.82 | 0.88 | 0 | – | – |
| TWLO | 2× | 72 | -3.57 | 0.85 | 0 | – | – |
| TWLO | 4× | 72 | -5.00 | 0.81 | 0 | – | – |
| TWLO | 8× | 72 | -7.93 | 0.72 | 0 | – | – |
| TYD | 1× | 61 | -1.28 | 0.84 | 0 | – | – |
| TYD | 2× | 64 | -2.23 | 0.75 | 0 | – | – |
| TYD | 4× | 66 | -4.13 | 0.60 | 0 | – | – |
| TYD | 8× | 67 | -7.92 | 0.42 | 0 | – | – |
| UBS | 1× | 183 | -8.24 | 0.75 | 0 | – | – |
| UBS | 2× | 183 | -12.05 | 0.67 | 0 | – | – |
| UBS | 4× | 183 | -19.54 | 0.54 | 0 | – | – |
| UBS | 8× | 183 | -33.98 | 0.38 | 0 | – | – |
| UDOW | 1× | 134 | -1.69 | 0.95 | 0 | – | – |
| UDOW | 2× | 134 | -3.16 | 0.91 | 0 | – | – |
| UDOW | 4× | 134 | -6.06 | 0.85 | 0 | – | – |
| UDOW | 8× | 134 | -11.86 | 0.73 | 0 | – | – |
| UDR | 1× | 0 | 0.00 | – | 0 | – | – |
| UDR | 2× | 0 | 0.00 | – | 0 | – | – |
| UDR | 4× | 0 | 0.00 | – | 0 | – | – |
| UDR | 8× | 0 | 0.00 | – | 0 | – | – |
| UMDD | 1× | 6 | -2.24 | 0.58 | 0 | – | – |
| UMDD | 2× | 6 | -2.31 | 0.58 | 0 | – | – |
| UMDD | 4× | 6 | -2.43 | 0.56 | 0 | – | – |
| UMDD | 8× | 6 | -2.66 | 0.53 | 0 | – | – |
| UNH | 1× | 137 | 11.42 | 1.62 | 0 | – | – |
| UNH | 2× | 137 | 10.05 | 1.51 | 0 | – | – |
| UNH | 4× | 137 | 7.25 | 1.33 | 0 | – | – |
| UNH | 8× | 138 | 1.69 | 1.06 | 0 | – | – |
| UNP | 1× | 92 | -5.42 | 0.61 | 0 | – | – |
| UNP | 2× | 92 | -6.32 | 0.57 | 0 | – | – |
| UNP | 4× | 92 | -8.09 | 0.50 | 0 | – | – |
| UNP | 8× | 92 | -11.63 | 0.40 | 0 | – | – |
| UPS | 1× | 28 | -0.15 | 0.95 | 0 | – | – |
| UPS | 2× | 28 | -0.43 | 0.87 | 0 | – | – |
| UPS | 4× | 28 | -0.99 | 0.74 | 0 | – | – |
| UPS | 8× | 29 | -2.17 | 0.54 | 0 | – | – |
| UPW | 1× | 0 | 0.00 | – | 0 | – | – |
| UPW | 2× | 0 | 0.00 | – | 0 | – | – |
| UPW | 4× | 0 | 0.00 | – | 0 | – | – |
| UPW | 8× | 0 | 0.00 | – | 0 | – | – |
| URI | 1× | 165 | -8.68 | 0.76 | 0 | – | – |
| URI | 2× | 165 | -10.29 | 0.73 | 0 | – | – |
| URI | 4× | 165 | -13.42 | 0.67 | 0 | – | – |
| URI | 8× | 165 | -19.79 | 0.57 | 0 | – | – |
| URTY | 1× | 83 | 5.90 | 1.27 | 0 | – | – |
| URTY | 2× | 83 | 4.91 | 1.22 | 0 | – | – |
| URTY | 4× | 83 | 2.89 | 1.12 | 0 | – | – |
| URTY | 8× | 83 | -1.04 | 0.96 | 0 | – | – |
| USD | 1× | 82 | -1.09 | 0.96 | 0 | – | – |
| USD | 2× | 82 | -2.21 | 0.92 | 0 | – | – |
| USD | 4× | 82 | -4.45 | 0.86 | 0 | – | – |
| USD | 8× | 83 | -8.95 | 0.74 | 0 | – | – |
| USFR | 1× | 9 | 0.17 | 4.22 | 0 | – | – |
| USFR | 2× | 9 | 0.06 | 1.57 | 0 | – | – |
| USFR | 4× | 9 | -0.16 | 0.35 | 0 | – | – |
| USFR | 8× | 9 | -0.59 | 0.00 | 0 | – | – |
| USMV | 1× | 105 | 0.05 | 1.01 | 0 | – | – |
| USMV | 2× | 105 | -1.07 | 0.89 | 0 | – | – |
| USMV | 4× | 106 | -3.37 | 0.71 | 0 | – | – |
| USMV | 8× | 106 | -7.87 | 0.48 | 0 | – | – |
| USRT | 1× | 57 | -2.29 | 0.66 | 0 | – | – |
| USRT | 2× | 57 | -2.95 | 0.60 | 0 | – | – |
| USRT | 4× | 57 | -4.29 | 0.50 | 0 | – | – |
| USRT | 8× | 57 | -6.94 | 0.37 | 0 | – | – |
| UST | 1× | 80 | -0.16 | 0.98 | 0 | – | – |
| UST | 2× | 80 | -1.08 | 0.86 | 0 | – | – |
| UST | 4× | 81 | -2.95 | 0.69 | 0 | – | – |
| UST | 8× | 82 | -6.72 | 0.47 | 0 | – | – |
| UTF | 1× | 130 | 4.33 | 1.32 | 0 | – | – |
| UTF | 2× | 130 | 2.21 | 1.15 | 0 | – | – |
| UTF | 4× | 130 | -1.99 | 0.89 | 0 | – | – |
| UTF | 8× | 130 | -10.18 | 0.61 | 0 | – | – |
| UTHR | 1× | 151 | -0.09 | 1.00 | 0 | – | – |
| UTHR | 2× | 151 | -1.61 | 0.95 | 0 | – | – |
| UTHR | 4× | 151 | -4.60 | 0.86 | 0 | – | – |
| UTHR | 8× | 151 | -10.58 | 0.72 | 0 | – | – |
| UVE | 1× | 151 | -13.15 | 0.57 | 0 | – | – |
| UVE | 2× | 151 | -16.10 | 0.51 | 0 | – | – |
| UVE | 4× | 151 | -21.94 | 0.43 | 0 | – | – |
| UVE | 8× | 153 | -33.75 | 0.31 | 0 | – | – |
| UXI | 1× | 18 | -4.11 | 0.34 | 0 | – | – |
| UXI | 2× | 19 | -4.37 | 0.32 | 0 | – | – |
| UXI | 4× | 20 | -4.90 | 0.29 | 0 | – | – |
| UXI | 8× | 20 | -5.93 | 0.24 | 0 | – | – |
| V | 1× | 121 | 4.12 | 1.25 | 0 | – | – |
| V | 2× | 121 | 2.91 | 1.17 | 0 | – | – |
| V | 4× | 121 | 0.50 | 1.03 | 0 | – | – |
| V | 8× | 121 | -4.27 | 0.82 | 0 | – | – |
| VALE | 1× | 97 | -5.21 | 0.74 | 0 | – | – |
| VALE | 2× | 98 | -7.27 | 0.66 | 0 | – | – |
| VALE | 4× | 98 | -11.31 | 0.55 | 0 | – | – |
| VALE | 8× | 98 | -19.21 | 0.40 | 0 | – | – |
| VAW | 1× | 140 | 4.09 | 1.26 | 0 | – | – |
| VAW | 2× | 140 | 2.66 | 1.16 | 0 | – | – |
| VAW | 4× | 140 | -0.12 | 0.99 | 0 | – | – |
| VAW | 8× | 140 | -5.71 | 0.76 | 0 | – | – |
| VCR | 1× | 205 | 0.06 | 1.00 | 0 | – | – |
| VCR | 2× | 206 | -2.04 | 0.92 | 0 | – | – |
| VCR | 4× | 207 | -6.15 | 0.80 | 0 | – | – |
| VCR | 8× | 207 | -14.27 | 0.62 | 0 | – | – |
| VEA | 1× | 132 | 0.70 | 1.04 | 0 | – | – |
| VEA | 2× | 132 | -0.97 | 0.95 | 0 | – | – |
| VEA | 4× | 132 | -4.28 | 0.80 | 0 | – | – |
| VEA | 8× | 133 | -10.94 | 0.60 | 0 | – | – |
| VET | 1× | 143 | 17.37 | 1.46 | 0 | – | – |
| VET | 2× | 143 | 13.15 | 1.32 | 0 | – | – |
| VET | 4× | 143 | 4.85 | 1.10 | 0 | – | – |
| VET | 8× | 145 | -11.64 | 0.80 | 0 | – | – |
| VEU | 1× | 171 | 5.09 | 1.29 | 0 | – | – |
| VEU | 2× | 171 | 3.04 | 1.16 | 0 | – | – |
| VEU | 4× | 171 | -1.04 | 0.95 | 0 | – | – |
| VEU | 8× | 171 | -9.08 | 0.68 | 0 | – | – |
| VFC | 1× | 144 | -7.18 | 0.77 | 0 | – | – |
| VFC | 2× | 144 | -9.05 | 0.72 | 0 | – | – |
| VFC | 4× | 144 | -12.72 | 0.64 | 0 | – | – |
| VFC | 8× | 144 | -19.94 | 0.52 | 0 | – | – |
| VGK | 1× | 132 | -3.00 | 0.85 | 0 | – | – |
| VGK | 2× | 132 | -4.51 | 0.78 | 0 | – | – |
| VGK | 4× | 132 | -7.52 | 0.68 | 0 | – | – |
| VGK | 8× | 133 | -13.55 | 0.52 | 0 | – | – |
| VGT | 1× | 219 | 7.50 | 1.27 | 0 | – | – |
| VGT | 2× | 219 | 5.25 | 1.18 | 0 | – | – |
| VGT | 4× | 219 | 0.87 | 1.03 | 0 | – | – |
| VGT | 8× | 221 | -7.84 | 0.80 | 0 | – | – |
| VICI | 1× | 49 | 4.10 | 1.63 | 0 | – | – |
| VICI | 2× | 49 | 3.39 | 1.48 | 0 | – | – |
| VICI | 4× | 49 | 1.98 | 1.24 | 0 | – | – |
| VICI | 8× | 50 | -0.95 | 0.91 | 0 | – | – |
| VIDI | 1× | 38 | 2.69 | 1.58 | 0 | – | – |
| VIDI | 2× | 40 | 2.00 | 1.39 | 0 | – | – |
| VIDI | 4× | 40 | 0.70 | 1.11 | 0 | – | – |
| VIDI | 8× | 41 | -2.03 | 0.75 | 0 | – | – |
| VIST | 1× | 0 | 0.00 | – | 0 | – | – |
| VIST | 2× | 0 | 0.00 | – | 0 | – | – |
| VIST | 4× | 0 | 0.00 | – | 0 | – | – |
| VIST | 8× | 0 | 0.00 | – | 0 | – | – |
| VKTX | 1× | 84 | 2.73 | 1.11 | 0 | – | – |
| VKTX | 2× | 84 | -1.49 | 0.95 | 0 | – | – |
| VKTX | 4× | 84 | -9.79 | 0.73 | 0 | – | – |
| VKTX | 8× | 84 | -25.85 | 0.48 | 0 | – | – |
| VNM | 1× | 0 | 0.00 | – | 0 | – | – |
| VNM | 2× | 0 | 0.00 | – | 0 | – | – |
| VNM | 4× | 0 | 0.00 | – | 0 | – | – |
| VNM | 8× | 0 | 0.00 | – | 0 | – | – |
| VNQ | 1× | 175 | -3.67 | 0.81 | 0 | – | – |
| VNQ | 2× | 175 | -5.45 | 0.74 | 0 | – | – |
| VNQ | 4× | 175 | -9.01 | 0.63 | 0 | – | – |
| VNQ | 8× | 175 | -16.07 | 0.47 | 0 | – | – |
| VO | 1× | 186 | -4.35 | 0.80 | 0 | – | – |
| VO | 2× | 187 | -6.19 | 0.73 | 0 | – | – |
| VO | 4× | 187 | -9.90 | 0.62 | 0 | – | – |
| VO | 8× | 187 | -17.14 | 0.46 | 0 | – | – |
| VOE | 1× | 91 | -1.95 | 0.79 | 0 | – | – |
| VOE | 2× | 91 | -2.85 | 0.72 | 0 | – | – |
| VOE | 4× | 91 | -4.65 | 0.60 | 0 | – | – |
| VOE | 8× | 92 | -8.28 | 0.44 | 0 | – | – |
| VOO | 1× | 48 | -1.07 | 0.80 | 0 | – | – |
| VOO | 2× | 48 | -1.55 | 0.73 | 0 | – | – |
| VOO | 4× | 48 | -2.50 | 0.62 | 0 | – | – |
| VOO | 8× | 48 | -4.36 | 0.47 | 0 | – | – |
| VOOG | 1× | 89 | -1.37 | 0.87 | 0 | – | – |
| VOOG | 2× | 90 | -2.26 | 0.80 | 0 | – | – |
| VOOG | 4× | 91 | -4.08 | 0.68 | 0 | – | – |
| VOOG | 8× | 91 | -7.62 | 0.52 | 0 | – | – |
| VREX | 1× | 73 | -2.79 | 0.80 | 0 | – | – |
| VREX | 2× | 74 | -4.07 | 0.73 | 0 | – | – |
| VREX | 4× | 74 | -6.59 | 0.61 | 0 | – | – |
| VREX | 8× | 74 | -11.58 | 0.45 | 0 | – | – |
| VRSK | 1× | 93 | 3.24 | 1.23 | 0 | – | – |
| VRSK | 2× | 94 | 2.30 | 1.16 | 0 | – | – |
| VRSK | 4× | 94 | 0.44 | 1.03 | 0 | – | – |
| VRSK | 8× | 94 | -3.29 | 0.83 | 0 | – | – |
| VSGX | 1× | 43 | -1.09 | 0.77 | 0 | – | – |
| VSGX | 2× | 43 | -1.60 | 0.70 | 0 | – | – |
| VSGX | 4× | 43 | -2.63 | 0.57 | 0 | – | – |
| VSGX | 8× | 43 | -4.68 | 0.41 | 0 | – | – |
| VSH | 1× | 178 | 22.15 | 1.75 | 0 | – | – |
| VSH | 2× | 178 | 18.76 | 1.58 | 0 | – | – |
| VSH | 4× | 178 | 12.08 | 1.32 | 0 | – | – |
| VSH | 8× | 178 | -1.02 | 0.98 | 0 | – | – |
| VST | 1× | 33 | 4.22 | 1.78 | 0 | – | – |
| VST | 2× | 34 | 3.63 | 1.62 | 0 | – | – |
| VST | 4× | 34 | 2.51 | 1.37 | 0 | – | – |
| VST | 8× | 34 | 0.28 | 1.03 | 0 | – | – |
| VTWG | 1× | 68 | 2.47 | 1.23 | 0 | – | – |
| VTWG | 2× | 69 | 1.76 | 1.16 | 0 | – | – |
| VTWG | 4× | 69 | 0.37 | 1.03 | 0 | – | – |
| VTWG | 8× | 70 | -2.45 | 0.83 | 0 | – | – |
| VUG | 1× | 41 | -0.20 | 0.95 | 0 | – | – |
| VUG | 2× | 41 | -0.60 | 0.85 | 0 | – | – |
| VUG | 4× | 41 | -1.41 | 0.70 | 0 | – | – |
| VUG | 8× | 41 | -3.00 | 0.51 | 0 | – | – |
| VWO | 1× | 134 | -5.43 | 0.73 | 0 | – | – |
| VWO | 2× | 135 | -7.13 | 0.67 | 0 | – | – |
| VWO | 4× | 135 | -10.50 | 0.57 | 0 | – | – |
| VWO | 8× | 136 | -17.27 | 0.42 | 0 | – | – |
| VXUS | 1× | 99 | 6.60 | 1.56 | 0 | – | – |
| VXUS | 2× | 99 | 5.43 | 1.42 | 0 | – | – |
| VXUS | 4× | 99 | 3.11 | 1.21 | 0 | – | – |
| VXUS | 8× | 99 | -1.51 | 0.92 | 0 | – | – |
| WAT | 1× | 198 | -4.19 | 0.85 | 0 | – | – |
| WAT | 2× | 198 | -6.18 | 0.79 | 0 | – | – |
| WAT | 4× | 198 | -10.09 | 0.69 | 0 | – | – |
| WAT | 8× | 198 | -17.76 | 0.55 | 0 | – | – |
| WBIY | 1× | 12 | 0.51 | 1.30 | 0 | – | – |
| WBIY | 2× | 12 | 0.32 | 1.18 | 0 | – | – |
| WBIY | 4× | 12 | -0.05 | 0.97 | 0 | – | – |
| WBIY | 8× | 12 | -0.80 | 0.70 | 0 | – | – |
| WCN | 1× | 153 | -0.17 | 0.99 | 0 | – | – |
| WCN | 2× | 153 | -1.71 | 0.91 | 0 | – | – |
| WCN | 4× | 154 | -4.83 | 0.77 | 0 | – | – |
| WCN | 8× | 154 | -11.01 | 0.58 | 0 | – | – |
| WD | 1× | 164 | 11.72 | 1.36 | 0 | – | – |
| WD | 2× | 165 | 9.86 | 1.29 | 0 | – | – |
| WD | 4× | 165 | 6.23 | 1.17 | 0 | – | – |
| WD | 8× | 166 | -1.02 | 0.98 | 0 | – | – |
| WEC | 1× | 164 | 6.93 | 1.38 | 0 | – | – |
| WEC | 2× | 164 | 5.19 | 1.26 | 0 | – | – |
| WEC | 4× | 164 | 1.77 | 1.08 | 0 | – | – |
| WEC | 8× | 164 | -5.04 | 0.82 | 0 | – | – |
| WH | 1× | 82 | 10.70 | 1.84 | 0 | – | – |
| WH | 2× | 82 | 9.79 | 1.73 | 0 | – | – |
| WH | 4× | 82 | 7.97 | 1.54 | 0 | – | – |
| WH | 8× | 82 | 4.36 | 1.25 | 0 | – | – |
| WHD | 1× | 29 | -5.37 | 0.30 | 0 | – | – |
| WHD | 2× | 29 | -5.72 | 0.29 | 0 | – | – |
| WHD | 4× | 29 | -6.39 | 0.26 | 0 | – | – |
| WHD | 8× | 29 | -7.77 | 0.22 | 0 | – | – |
| WHR | 1× | 0 | 0.00 | – | 0 | – | – |
| WHR | 2× | 0 | 0.00 | – | 0 | – | – |
| WHR | 4× | 0 | 0.00 | – | 0 | – | – |
| WHR | 8× | 0 | 0.00 | – | 0 | – | – |
| WING | 1× | 78 | 8.19 | 1.49 | 0 | – | – |
| WING | 2× | 78 | 7.43 | 1.43 | 0 | – | – |
| WING | 4× | 78 | 5.88 | 1.32 | 0 | – | – |
| WING | 8× | 79 | 2.64 | 1.12 | 0 | – | – |
| WM | 1× | 84 | -0.84 | 0.89 | 0 | – | – |
| WM | 2× | 84 | -1.68 | 0.80 | 0 | – | – |
| WM | 4× | 84 | -3.35 | 0.65 | 0 | – | – |
| WM | 8× | 84 | -6.69 | 0.45 | 0 | – | – |
| WMT | 1× | 141 | 0.59 | 1.04 | 0 | – | – |
| WMT | 2× | 142 | -1.23 | 0.93 | 0 | – | – |
| WMT | 4× | 142 | -4.83 | 0.76 | 0 | – | – |
| WMT | 8× | 142 | -11.95 | 0.54 | 0 | – | – |
| WRB | 1× | 96 | 0.88 | 1.07 | 0 | – | – |
| WRB | 2× | 96 | -0.45 | 0.97 | 0 | – | – |
| WRB | 4× | 97 | -3.13 | 0.81 | 0 | – | – |
| WRB | 8× | 97 | -8.40 | 0.60 | 0 | – | – |
| WTI | 1× | 177 | 12.01 | 1.19 | 0 | – | – |
| WTI | 2× | 177 | 1.13 | 1.02 | 0 | – | – |
| WTI | 4× | 177 | -19.87 | 0.78 | 0 | – | – |
| WTI | 8× | 177 | -59.03 | 0.52 | 0 | – | – |
| WTTR | 1× | 38 | 1.89 | 1.18 | 0 | – | – |
| WTTR | 2× | 38 | 0.58 | 1.05 | 0 | – | – |
| WTTR | 4× | 38 | -2.03 | 0.85 | 0 | – | – |
| WTTR | 8× | 38 | -7.20 | 0.60 | 0 | – | – |
| WTW | 1× | 139 | -4.60 | 0.85 | 0 | – | – |
| WTW | 2× | 139 | -6.66 | 0.79 | 0 | – | – |
| WTW | 4× | 139 | -10.72 | 0.70 | 0 | – | – |
| WTW | 8× | 139 | -18.69 | 0.56 | 0 | – | – |
| XEL | 1× | 172 | 1.63 | 1.09 | 0 | – | – |
| XEL | 2× | 172 | -0.31 | 0.98 | 0 | – | – |
| XEL | 4× | 172 | -4.19 | 0.82 | 0 | – | – |
| XEL | 8× | 173 | -11.92 | 0.60 | 0 | – | – |
| XIDE | 1× | 75 | -4.01 | 0.88 | 0 | – | – |
| XIDE | 2× | 75 | -11.38 | 0.71 | 0 | – | – |
| XIDE | 4× | 75 | -25.50 | 0.50 | 0 | – | – |
| XIDE | 8× | 75 | -51.48 | 0.31 | 0 | – | – |
| XLC | 1× | 85 | 2.02 | 1.24 | 0 | – | – |
| XLC | 2× | 85 | 1.03 | 1.11 | 0 | – | – |
| XLC | 4× | 86 | -0.97 | 0.91 | 0 | – | – |
| XLC | 8× | 86 | -4.90 | 0.65 | 0 | – | – |
| XLP | 1× | 93 | -1.09 | 0.85 | 0 | – | – |
| XLP | 2× | 93 | -2.09 | 0.74 | 0 | – | – |
| XLP | 4× | 93 | -4.09 | 0.58 | 0 | – | – |
| XLP | 8× | 93 | -8.02 | 0.39 | 0 | – | – |
| XNCR | 1× | 96 | -7.59 | 0.57 | 0 | – | – |
| XNCR | 2× | 96 | -9.03 | 0.53 | 0 | – | – |
| XNCR | 4× | 96 | -11.88 | 0.45 | 0 | – | – |
| XNCR | 8× | 96 | -17.53 | 0.35 | 0 | – | – |
| XNTK | 1× | 20 | -2.35 | 0.52 | 0 | – | – |
| XNTK | 2× | 20 | -2.54 | 0.50 | 0 | – | – |
| XNTK | 4× | 20 | -2.94 | 0.46 | 0 | – | – |
| XNTK | 8× | 21 | -3.81 | 0.39 | 0 | – | – |
| XOP | 1× | 157 | 6.91 | 1.21 | 0 | – | – |
| XOP | 2× | 157 | 4.84 | 1.14 | 0 | – | – |
| XOP | 4× | 157 | 0.72 | 1.02 | 0 | – | – |
| XOP | 8× | 157 | -7.41 | 0.84 | 0 | – | – |
| XSD | 1× | 147 | 5.27 | 1.23 | 0 | – | – |
| XSD | 2× | 147 | 3.80 | 1.16 | 0 | – | – |
| XSD | 4× | 147 | 0.82 | 1.03 | 0 | – | – |
| XSD | 8× | 148 | -5.16 | 0.84 | 0 | – | – |
| XSLV | 1× | 76 | -2.44 | 0.68 | 0 | – | – |
| XSLV | 2× | 77 | -3.40 | 0.60 | 0 | – | – |
| XSLV | 4× | 78 | -5.36 | 0.47 | 0 | – | – |
| XSLV | 8× | 78 | -9.18 | 0.32 | 0 | – | – |
| XSOE | 1× | 53 | 1.87 | 1.31 | 0 | – | – |
| XSOE | 2× | 53 | 1.07 | 1.16 | 0 | – | – |
| XSOE | 4× | 53 | -0.52 | 0.93 | 0 | – | – |
| XSOE | 8× | 54 | -3.81 | 0.64 | 0 | – | – |
| YPF | 1× | 74 | 5.35 | 1.28 | 0 | – | – |
| YPF | 2× | 74 | 3.52 | 1.17 | 0 | – | – |
| YPF | 4× | 74 | -0.10 | 1.00 | 0 | – | – |
| YPF | 8× | 74 | -7.12 | 0.75 | 0 | – | – |
| YUM | 1× | 96 | 2.72 | 1.27 | 0 | – | – |
| YUM | 2× | 97 | 1.73 | 1.16 | 0 | – | – |
| YUM | 4× | 97 | -0.25 | 0.98 | 0 | – | – |
| YUM | 8× | 97 | -4.14 | 0.74 | 0 | – | – |

## Urteile und Gründe

### ABM · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ACHC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AIT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ALK · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AME · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AMP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### APD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### APH · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### APLE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### APPF · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ARE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ATO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AVTR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AWI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AXS · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AXTA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### AZZ · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### BAP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### BC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### BHC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### BIL · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### BRX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CASH · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CAT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CHTR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CIBR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CIGI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CMS · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CNDT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### COLB · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### COO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### COP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### COPX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### COST · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CPK · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### CPT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DAL · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DAVA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DCI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DDC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DGRW · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DHI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DLB · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DPZ · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DRIV · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### DTE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### E · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### EET · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ELF · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ELS · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ELV · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### EMN · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### EPAM · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### EPHE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ESGD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### EVR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FAB · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FGD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FGM · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FICO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FIDU · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FMAR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FMC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FMX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FNK · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FQAL · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FRI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FUTY · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### FYX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### GCO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### GDXJ · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### GHC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### GOOG · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### GRID · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### H · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### HSIC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### HTHT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### IDA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### IDU · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### IEO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### IEZ · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### IGE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### IGF · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### INDL · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### JBHT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### JBL · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### JXI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### KTB · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### KTOS · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### LEN · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### LLY · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### LNT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### LTC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MAA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MAR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MCD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MGA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MLPA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MOV · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MRK · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MTD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MTH · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### MTX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### NFG · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### NGVT · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### NMFC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### OFG · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### OMAB · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PBJ · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PBR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PLD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PLMR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PNW · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### POR · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PPL · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PRU · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PSO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### PXI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### QCLN · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### QTEC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### QTRX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### RBC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### RCI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### REG · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### ROP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### RPM · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### RYAN · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SAIC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SCHE · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SCHF · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SF · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SILV · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SIMO · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SLVP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SNA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SPOK · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### STN · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### SUI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### TDI · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### TECK · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### TEX · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### THRM · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### TMFC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### TPB · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### TSLA · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### UNH · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### VAW · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### VSH · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### VST · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### VXUS · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### WEC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### WH · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### WING · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### XLC · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### XOP · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### XSD · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### YUM · bestanden (WF-Entwicklung)

- Keine Ablehnungsgründe.

### A · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5480.21
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.51
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.36
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### AA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -5324.08
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.13 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.23
- Monte-Carlo: 95 % der Pfade erreichen 25.3 % Drawdown (Grenze 15.0 %)

### AAL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5989.13 USD)

### AAOI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10072.83 USD)

### ABEV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17206.77 USD)

### ABT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.06
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.18
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ACCO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5813.59 USD)

### ACES · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5920.80 USD)

### ACIW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1463.78 USD)

### ACLS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -12667.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.38 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.93
- Monte-Carlo: 95 % der Pfade erreichen 27.76 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### ACT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -22351.82 USD)

### ACWI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3891.80 USD)

### ADBE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3247.22
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.9
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.31
- Monte-Carlo: 95 % der Pfade erreichen 17.33 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ADI · abgelehnt

- Walk-Forward-Netto positiv — Netto -825.23
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.06
- Monte-Carlo: 95 % der Pfade erreichen 15.22 % Drawdown (Grenze 15.0 %)

### ADMA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -18116.46
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.21
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 18.67 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.83
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 24.94 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### ADNT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ADP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1478.37 USD)

### ADT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -11283.55 USD)

### ADUS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3981.20
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.80 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.42

### ADX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1116.62
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.55

### AEE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.28

### AEG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -16065.71 USD)

### AEM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7856.17
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.82
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.33 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.78
- Monte-Carlo: 95 % der Pfade erreichen 20.86 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### AEO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.11
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### AEP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5738.09
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.71
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.80 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.86

### AFG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.16

### AFL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.02
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1025.22
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.09

### AGEN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -21240.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.7
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 25.70 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.85
- Monte-Carlo: 95 % der Pfade erreichen 46.86 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### AGI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -12055.45 USD)

### AGL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2116.39
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.93
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.15 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.18
- Monte-Carlo: 95 % der Pfade erreichen 20.13 % Drawdown (Grenze 15.0 %)

### AGO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -964.87 USD)

### AGX · abgelehnt

- Walk-Forward-Netto positiv — Netto -2857.74
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.9
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.35
- Monte-Carlo: 95 % der Pfade erreichen 15.78 % Drawdown (Grenze 15.0 %)

### AGYS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8121.11 USD)

### AGZD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -12976.00 USD)

### AIA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1891.22
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.24
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### AIG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -15109.69 USD)

### AIQ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### AIR · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.58 %

### ALC · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ALG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6971.66
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.66 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.84
- Monte-Carlo: 95 % der Pfade erreichen 17.56 % Drawdown (Grenze 15.0 %)

### ALGT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### ALLE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -182.30 USD)

### ALLO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5520.23 USD)

### ALT · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 24.76 % Drawdown (Grenze 15.0 %)

### AM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -14746.05
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.75
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 23.33 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.79
- Monte-Carlo: 95 % der Pfade erreichen 37.83 % Drawdown (Grenze 15.0 %)

### AMAT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7592.75 USD)

### AMC · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.91 %
- Monte-Carlo: 95 % der Pfade erreichen 29.74 % Drawdown (Grenze 15.0 %)

### AMCR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2133.11
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.63
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### AMG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.27 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17
- Monte-Carlo: 95 % der Pfade erreichen 17.84 % Drawdown (Grenze 15.0 %)

### AMGN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4840.18 USD)

### AMH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### AMID · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8668.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.5
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.91 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.17
- Monte-Carlo: 95 % der Pfade erreichen 16.79 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### AMKR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5810.29
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.22 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.35
- Monte-Carlo: 95 % der Pfade erreichen 25.98 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### AMRC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### AOA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1509.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.64
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.04
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### AOD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -11384.34 USD)

### AON · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2339.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.31

### AOR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3414.57 USD)

### AOS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2901.41
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.47
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### AOSL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3931.14 USD)

### ARB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2628.30 USD)

### ARCB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -914.10 USD)

### ARCC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1329.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.2
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ARCT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -13201.37
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.58
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 17.32 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.45
- Monte-Carlo: 95 % der Pfade erreichen 30.15 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### ARKK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7209.42 USD)

### ARKQ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8382.91 USD)

### ARLO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -685.79
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1649.00
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.11
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ARRY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -9075.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.51 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.8
- Monte-Carlo: 95 % der Pfade erreichen 29.97 % Drawdown (Grenze 15.0 %)

### ASC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8309.13 USD)

### ASPN · abgelehnt

- Walk-Forward-Netto positiv — Netto -4751.16
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.81
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.05 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.48
- Monte-Carlo: 95 % der Pfade erreichen 21.3 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### ASTE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.13 %
- Monte-Carlo: 95 % der Pfade erreichen 21.68 % Drawdown (Grenze 15.0 %)

### ASUR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10964.86 USD)

### ATEC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6846.57 USD)

### ATEN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5622.21 USD)

### AVA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1188.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.9
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.21

### AVD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10022.69
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.54
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.33 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.54
- Monte-Carlo: 95 % der Pfade erreichen 18.26 % Drawdown (Grenze 15.0 %)

### AVGO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2590.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.43

### AVT · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.08
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.27
- Monte-Carlo: 95 % der Pfade erreichen 15.09 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### AVXL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6285.08
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.53
- Monte-Carlo: 95 % der Pfade erreichen 24.1 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### AVY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6130.31 USD)

### AWR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3015.99
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.39
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### AXON · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### AZN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Mindestens 25 Walk-Forward-Trades — 21 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### BABA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -25.46
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 195.81
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.05
- Monte-Carlo: 95 % der Pfade erreichen 17.64 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BAC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9732.13 USD)

### BAK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.11
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.50 %
- Monte-Carlo: 95 % der Pfade erreichen 15.47 % Drawdown (Grenze 15.0 %)

### BATRK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -590.99 USD)

### BAX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -388.40 USD)

### BBCA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1502.74
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.61
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.07
- Zufallsvergleich: p = 0.800 — auch zufällige Kurse sind so gut (max. 0.1)

### BBD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -15801.26 USD)

### BBH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4590.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.74
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.66

### BBJP · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BBSI · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.73 %

### BBVA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -16855.22 USD)

### BBY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -499.25 USD)

### BCE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1365.04 USD)

### BCH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1603.56
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.59
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### BCRX · abgelehnt

- Walk-Forward-Netto positiv — Netto -760.84
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 18.20 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 4616.72
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.05
- Monte-Carlo: 95 % der Pfade erreichen 36.91 % Drawdown (Grenze 15.0 %)

### BCX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1956.94 USD)

### BDJ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6294.01 USD)

### BDX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3898.20
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.48

### BEN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3752.92 USD)

### BFLY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -33619.59 USD)

### BG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3932.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.91 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.26
- Monte-Carlo: 95 % der Pfade erreichen 16.41 % Drawdown (Grenze 15.0 %)

### BGB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6440.18 USD)

### BGS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### BHK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8971.67 USD)

### BIIB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1946.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.49

### BIS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### BITI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -709.55 USD)

### BIZD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4224.98 USD)

### BKLN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5455.73 USD)

### BKR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -12115.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.07 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.45
- Monte-Carlo: 95 % der Pfade erreichen 22.91 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### BLDP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -32729.71 USD)

### BLES · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -345.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Mindestens 25 Walk-Forward-Trades — 22 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.27
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### BLK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8223.23 USD)

### BLMN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -781.93 USD)

### BLNK · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 18.22 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BMRN · abgelehnt

- Walk-Forward-Netto positiv — Netto -630.70
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 633.06
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.04
- Monte-Carlo: 95 % der Pfade erreichen 15.14 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BMY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.02
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 663.24
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.09

### BND · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4648.66 USD)

### BNDW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1843.28 USD)

### BNDX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4489.16 USD)

### BNL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3694.62 USD)

### BNO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10526.09
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.12
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.68 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -5.85
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### BOX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2195.54
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.81
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.54
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1558.54 USD)

### BSCR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3240.08 USD)

### BTI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8425.54
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.74
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.22 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.81
- Monte-Carlo: 95 % der Pfade erreichen 19.7 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### BTM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5028.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.71 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.58
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 21.12 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BTO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4160.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.86
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.20 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.3
- Monte-Carlo: 95 % der Pfade erreichen 18.73 % Drawdown (Grenze 15.0 %)

### BTT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -440.00 USD)

### BTU · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 19.78 %
- Monte-Carlo: 95 % der Pfade erreichen 22.34 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BUFF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Mindestens 25 Walk-Forward-Trades — 13 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BUR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1525.89 USD)

### BVN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3955.34
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.26 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.25
- Monte-Carlo: 95 % der Pfade erreichen 21.68 % Drawdown (Grenze 15.0 %)

### BW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -9998.33
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.62 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.13
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 25.6 % Drawdown (Grenze 15.0 %)

### BWX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10165.82 USD)

### BWZ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4792.61 USD)

### BX · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### BYND · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -16113.94 USD)

### BZ · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 16.61 % Drawdown (Grenze 15.0 %)

### BZH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4117.01 USD)

### CACC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7341.21
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.66 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.48
- Monte-Carlo: 95 % der Pfade erreichen 24.06 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### CACI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1347.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.2
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### CAG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -973.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.74
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.91
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### CAKE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.11

### CAL · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 15.84 % Drawdown (Grenze 15.0 %)

### CALM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %

### CAR · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.72 %
- Monte-Carlo: 95 % der Pfade erreichen 24.31 % Drawdown (Grenze 15.0 %)

### CATH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1839.76
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.58
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.61
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.900 — auch zufällige Kurse sind so gut (max. 0.1)

### CBON · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5419.25 USD)

### CBSH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3698.73 USD)

### CCI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -7426.90
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.32
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.42
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.900 — auch zufällige Kurse sind so gut (max. 0.1)

### CCS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### CDE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -34593.94 USD)

### CDLX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -6685.98
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.0
- Mindestens 25 Walk-Forward-Trades — 15 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -4.13
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### CEF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3202.76 USD)

### CELH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5309.13 USD)

### CENTA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### CENX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.37 %
- Monte-Carlo: 95 % der Pfade erreichen 24.59 % Drawdown (Grenze 15.0 %)

### CEW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5831.85 USD)

### CF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8009.34
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.87 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.87
- Monte-Carlo: 95 % der Pfade erreichen 21.0 % Drawdown (Grenze 15.0 %)

### CFA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5228.68 USD)

### CFO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1872.33 USD)

### CGBD · abgelehnt

- Walk-Forward-Netto positiv — Netto -750.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.28
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### CHAU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -7850.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.41
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.05
- Zufallsvergleich: p = 1.000 — auch zufällige Kurse sind so gut (max. 0.1)

### CHDN · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13

### CHE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -896.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.1
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### CHGG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -9494.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.62
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.90 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.42
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 21.99 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### CHI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6731.04 USD)

### CHKP · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1

### CHRD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### CHRW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### CHT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1602.87 USD)

### CHY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### CIB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7378.27 USD)

### CLB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4637.69
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.62 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.2
- Monte-Carlo: 95 % der Pfade erreichen 30.32 % Drawdown (Grenze 15.0 %)

### CLOU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2930.40
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.48
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.32
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### CLX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1349.94
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.15
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### CM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4475.25 USD)

### CMC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9890.21 USD)

### CMCSA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -5165.34
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.62
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 16.16 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### CMI · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.01
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 320.00
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.06
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### CNA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1694.08
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.9
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.22
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### CNNE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2865.73 USD)

### CNS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3102.42
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.33
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.23 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### CNX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -12039.48 USD)

### CNXC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1351.18 USD)

### COIN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -31490.14 USD)

### COKE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -575.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.94
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.12

### COMB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6770.26
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.37
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.75
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.16 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### COTY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -21154.75 USD)

### CPER · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### CRF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -10972.04
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.68
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.97 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.32
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 21.7 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### CRI · abgelehnt

- Walk-Forward-Netto positiv — Netto -4186.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.03 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.33
- Monte-Carlo: 95 % der Pfade erreichen 18.62 % Drawdown (Grenze 15.0 %)

### CRM · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14

### CROX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8666.72 USD)

### CRSP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7804.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.25
- Monte-Carlo: 95 % der Pfade erreichen 17.59 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### CRWD · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### CSB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1565.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.81
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.48
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### CSD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %

### CSM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -583.34 USD)

### CSQ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9371.64 USD)

### CSR · abgelehnt

- Walk-Forward-Netto positiv — Netto -485.38
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.08
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### CSTM · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.35 %

### CSWC · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 15.71 % Drawdown (Grenze 15.0 %)

### CTVA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -484.09
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.25
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### CUT · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.02
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 518.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.06
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### CVE · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 16.6 % Drawdown (Grenze 15.0 %)

### CVNA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4354.47
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.17 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.75
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 16.72 % Drawdown (Grenze 15.0 %)

### CVX · abgelehnt

- Walk-Forward-Netto positiv — Netto -1365.71
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.94
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.12

### CVY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1884.26 USD)

### CWEN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2653.18 USD)

### CXSE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2213.25 USD)

### CXW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4910.91 USD)

### CYRX · abgelehnt

- Walk-Forward-Netto positiv — Netto -3704.97
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.12 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.45
- Monte-Carlo: 95 % der Pfade erreichen 21.37 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### CZA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4304.58
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.42
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.41
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### DAC · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.08
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.19
- Monte-Carlo: 95 % der Pfade erreichen 15.22 % Drawdown (Grenze 15.0 %)

### DAX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -837.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.52
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### DBAW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3495.89 USD)

### DBD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 29.31 %
- Monte-Carlo: 95 % der Pfade erreichen 63.84 % Drawdown (Grenze 15.0 %)

### DBE · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### DBP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1238.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.45
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### DD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### DDD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -14274.21
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 27.84 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.52
- Monte-Carlo: 95 % der Pfade erreichen 45.63 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### DELL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### DEO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1925.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.28
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### DFEN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14082.02 USD)

### DFJ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### DGII · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8253.48 USD)

### DGRO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1122.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.6

### DGS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1320.67
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.23
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### DGX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4838.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.82
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.6
- Monte-Carlo: 95 % der Pfade erreichen 15.13 % Drawdown (Grenze 15.0 %)

### DHR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7554.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.64
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.04
- Monte-Carlo: 95 % der Pfade erreichen 15.97 % Drawdown (Grenze 15.0 %)

### DHS · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.22
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### DHT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2921.55 USD)

### DIAL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2219.49 USD)

### DIN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4180.82 USD)

### DIS · abgelehnt

- Walk-Forward-Netto positiv — Netto -878.08
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.06

### DIVO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1336.02 USD)

### DK · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.96 %
- Monte-Carlo: 95 % der Pfade erreichen 29.65 % Drawdown (Grenze 15.0 %)

### DNN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -37639.64 USD)

### DOG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6897.64 USD)

### DORM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2826.05
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.2
- Monte-Carlo: 95 % der Pfade erreichen 17.69 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### DOV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3706.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.60 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.31
- Monte-Carlo: 95 % der Pfade erreichen 19.14 % Drawdown (Grenze 15.0 %)

### DOW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### DRD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4702.81
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.90 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.62
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 19.48 % Drawdown (Grenze 15.0 %)

### DRN · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.95 %
- Monte-Carlo: 95 % der Pfade erreichen 17.48 % Drawdown (Grenze 15.0 %)

### DRV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -24308.18 USD)

### DTH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5425.17 USD)

### DUK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.28

### DVA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -376.50
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 551.59
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.0

### DVYA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1006.47 USD)

### DVYE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4644.66 USD)

### DWX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3552.11
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.89
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### DXC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6376.58 USD)

### DXJ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### DXLG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -7699.61
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.54
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.47 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.68
- Monte-Carlo: 95 % der Pfade erreichen 16.39 % Drawdown (Grenze 15.0 %)

### EAGG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3116.00 USD)

### EAT · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.03
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.02 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.11
- Monte-Carlo: 95 % der Pfade erreichen 23.77 % Drawdown (Grenze 15.0 %)

### EBAY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10276.39
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.61
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.45 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.68
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 18.32 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### ECC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -622.99
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.36

### ECL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5070.79
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.84 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ECNS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2277.02 USD)

### ED · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -575.01 USD)

### EDC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7991.59
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.79 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.52
- Monte-Carlo: 95 % der Pfade erreichen 28.97 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### EDIT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -20196.28 USD)

### EDOG · abgelehnt

- Mindestens 25 Walk-Forward-Trades — 5 Trades

### EELV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6180.65 USD)

### EEMV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -258.66 USD)

### EES · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -11326.92 USD)

### EFA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### EFAV · abgelehnt

- Walk-Forward-Netto positiv — Netto -289.50
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 326.27
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.11
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### EFV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5621.01 USD)

### EFZ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7656.72 USD)

### EGO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1011.60
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.51 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 5075.73
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.01
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 25.46 % Drawdown (Grenze 15.0 %)

### EGY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -2749.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.69
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.74
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### EHC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### EIDO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13876.74 USD)

### EIX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.01
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 784.74
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.06

### ELD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6889.04 USD)

### EMB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3268.30 USD)

### EMCB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3681.70 USD)

### EMD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14718.88 USD)

### EMLP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2142.71 USD)

### EMR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ENIC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -18652.59 USD)

### ENPH · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 16.05 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ENR · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.66 %

### ENS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.08
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.2

### EOLS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1329.67 USD)

### EOS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5469.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.41
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.08
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### EPM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8452.57 USD)

### EPRT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -886.51
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.39
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### EPU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7958.21 USD)

### EQAL · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### EQH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1360.41
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72

### EQIX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3770.16
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.44
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### EQNR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1816.18
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.91

### EQT · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.02
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.18 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1996.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.1
- Monte-Carlo: 95 % der Pfade erreichen 25.92 % Drawdown (Grenze 15.0 %)

### ERII · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7919.78
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.72 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.79
- Monte-Carlo: 95 % der Pfade erreichen 21.91 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ERY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.48 %
- Monte-Carlo: 95 % der Pfade erreichen 41.45 % Drawdown (Grenze 15.0 %)

### ESGE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -2027.49
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.37
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.07
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ESGU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Mindestens 25 Walk-Forward-Trades — 16 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### ESLT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### ESNT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3640.89 USD)

### ESRT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -15427.00 USD)

### ETG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1794.58 USD)

### ETH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3847.00 USD)

### ETN · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14

### ETY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### EUDG · abgelehnt

- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### EUFN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.27

### EWA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -393.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1487.13
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.02

### EWC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1159.05
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.14

### EWH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8958.78 USD)

### EWJ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4083.51 USD)

### EWN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4231.95
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.59
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.64
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### EWU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -948.59
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 949.03
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.1
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### EWZS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4018.22
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.71
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.7
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### EXG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17727.91 USD)

### EXI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2649.52
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.62
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.16

### EXPE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8553.41
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.21 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.83
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 22.48 % Drawdown (Grenze 15.0 %)

### EXTR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6835.85 USD)

### EZJ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2276.92
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.59
- Mindestens 25 Walk-Forward-Trades — 15 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### EZM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2851.91 USD)

### EZPW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -23185.31 USD)

### F · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17650.54 USD)

### FAAR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2362.64 USD)

### FAD · abgelehnt

- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### FANG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### FAST · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3696.25 USD)

### FAX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17209.06 USD)

### FBK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8579.57 USD)

### FBNC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -223.24 USD)

### FBND · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2978.89 USD)

### FBP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### FCAL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -2236.39
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.2
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.04
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.900 — auch zufällige Kurse sind so gut (max. 0.1)

### FCF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -18545.11 USD)

### FCOR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3729.34 USD)

### FDIS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -458.85 USD)

### FDM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1310.27
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.25
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### FDMO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.06
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### FDRR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1126.26
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.71
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### FDS · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.03
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.1
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### FDUS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8587.38 USD)

### FDX · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 15.14 % Drawdown (Grenze 15.0 %)

### FEMB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6906.27 USD)

### FENY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### FFC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4872.32 USD)

### FINX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4897.04
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.55
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.67
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### FJP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2209.47 USD)

### FLJP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### FLN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1570.25 USD)

### FLOT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2035.05 USD)

### FLQL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -963.25
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.44
- Mindestens 25 Walk-Forward-Trades — 23 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.33
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.800 — auch zufällige Kurse sind so gut (max. 0.1)

### FLS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2875.52 USD)

### FLTB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1555.85 USD)

### FLWS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6730.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 18.72 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.37
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 33.47 % Drawdown (Grenze 15.0 %)

### FMAT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -806.48
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.27

### FMB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5931.11 USD)

### FNCL · abgelehnt

- Walk-Forward-Netto positiv — Netto -513.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.17
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### FNX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3545.12
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.75
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.69
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### FNY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3424.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.6
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.54
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### FOR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1783.27
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Mindestens 25 Walk-Forward-Trades — 20 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.65
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### FPA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -117.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.37
- Mindestens 25 Walk-Forward-Trades — 3 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.54
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### FPEI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1045.24 USD)

### FPX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1054.95 USD)

### FPXI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5714.25
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.37
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.01
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### FRA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### FSLY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13699.06 USD)

### FTA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7849.49 USD)

### FTAI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3601.55 USD)

### FTGC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7415.90 USD)

### FTI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.53 %
- Monte-Carlo: 95 % der Pfade erreichen 15.49 % Drawdown (Grenze 15.0 %)

### FTS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -909.13 USD)

### FTSD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1471.07 USD)

### FTSM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -256.42
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.05
- Mindestens 25 Walk-Forward-Trades — 16 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.85
- Zufallsvergleich: p = 1.000 — auch zufällige Kurse sind so gut (max. 0.1)

### FTXL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4010.38
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.53
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.03
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### FVAL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2497.95 USD)

### FVC · abgelehnt

- Walk-Forward-Netto positiv — Netto -593.28
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.41
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### FVD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -256.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 971.26
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.03
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### FWONK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3584.56 USD)

### FXB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1007.49 USD)

### FXD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### FXE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5444.20 USD)

### FXN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### FXO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -5229.39
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.72
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.84
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### FXR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### FXU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1968.06
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.82
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.41
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### FXY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7105.38 USD)

### FYT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2125.27
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.68
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.69
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### G · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### GAA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -61.26 USD)

### GAB · abgelehnt

- Walk-Forward-Netto positiv — Netto -626.81
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.45 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 4212.76
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.03
- Monte-Carlo: 95 % der Pfade erreichen 15.31 % Drawdown (Grenze 15.0 %)

### GATX · abgelehnt

- Walk-Forward-Netto positiv — Netto -3846.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.55
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.01
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### GBCI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -781.86 USD)

### GCC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5568.43 USD)

### GDOT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10291.60 USD)

### GDV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2782.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.32
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### GE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.24
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### GGAL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -24712.95 USD)

### GGG · abgelehnt

- Walk-Forward-Netto positiv — Netto -2395.01
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.9
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.25
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### GGN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -16142.87 USD)

### GHY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2078.40 USD)

### GIGB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1975.61 USD)

### GILD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2999.33 USD)

### GKOS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2200.61
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.35
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### GLD · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.21
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### GLL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1747.94
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.19
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### GLNG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### GLTR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6286.29 USD)

### GM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8958.72 USD)

### GMOM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1632.62
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.47
- Mindestens 25 Walk-Forward-Trades — 20 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.28
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### GNRC · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.40 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.16
- Monte-Carlo: 95 % der Pfade erreichen 17.24 % Drawdown (Grenze 15.0 %)

### GNTX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3192.92
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.64
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.96
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### GOAU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4487.56
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.32
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.69

### GOGL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -6587.97
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.63
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.70 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.07
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.33 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### GOLD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2418.37
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17
- Monte-Carlo: 95 % der Pfade erreichen 16.29 % Drawdown (Grenze 15.0 %)

### GOVT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4496.36 USD)

### GPRE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### GPRK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -21786.21 USD)

### GPRO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.06
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.33 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 6972.27
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.21
- Monte-Carlo: 95 % der Pfade erreichen 29.09 % Drawdown (Grenze 15.0 %)

### GQRE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1671.15 USD)

### GRFS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7770.80 USD)

### GRNB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2199.47
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.53
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.55
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.750 — auch zufällige Kurse sind so gut (max. 0.1)

### GS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1354.74 USD)

### GSAT · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 19.21 %
- Monte-Carlo: 95 % der Pfade erreichen 54.77 % Drawdown (Grenze 15.0 %)

### GSBD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4840.19 USD)

### GSEW · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### GSY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -875.05 USD)

### GT · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.12
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.02 %
- Monte-Carlo: 95 % der Pfade erreichen 18.07 % Drawdown (Grenze 15.0 %)

### GTES · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -101.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1159.30
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.01
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### GUNR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### GURU · abgelehnt

- Mindestens 25 Walk-Forward-Trades — 20 Trades
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### GVA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -8575.77
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.74
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 17.61 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.76
- Monte-Carlo: 95 % der Pfade erreichen 21.36 % Drawdown (Grenze 15.0 %)

### GVIP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2500.08 USD)

### GYLD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13051.84 USD)

### HAIN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -11462.74 USD)

### HAL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -11573.84 USD)

### HAP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -999.73
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.86
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.34
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### HAWX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1960.88 USD)

### HBAN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13666.19 USD)

### HCM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.00 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1119.00
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.06
- Monte-Carlo: 95 % der Pfade erreichen 20.62 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### HDB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1214.54
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.13
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### HDEF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1659.66
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.37
- Mindestens 25 Walk-Forward-Trades — 21 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.68
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### HDV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3957.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.69
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.2
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### HE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 477.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.04
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### HEI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### HEWJ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2514.22 USD)

### HFRO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6053.87 USD)

### HGV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -5224.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.56
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.22

### HIPS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -20.62 USD)

### HLF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -9332.77
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 21.84 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.57
- Monte-Carlo: 95 % der Pfade erreichen 28.95 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### HLI · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### HMC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1412.30 USD)

### HMN · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.03
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1051.53
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.11

### HMY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -50559.32 USD)

### HNDL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2436.08 USD)

### HOG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### HON · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2181.37
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.22
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### HP · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 15.9 % Drawdown (Grenze 15.0 %)

### HPQ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1658.08 USD)

### HQH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -636.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1523.15
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.08
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### HRI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2293.98 USD)

### HRTX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -14713.66
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.63
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 19.39 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.3
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 34.6 % Drawdown (Grenze 15.0 %)

### HRZN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4276.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.56
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.13

### HTGC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1750.99 USD)

### HTH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -362.17
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 450.26
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.04
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### HUBB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2099.76 USD)

### HUBG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10938.84
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.37
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.96 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.32
- Monte-Carlo: 95 % der Pfade erreichen 17.17 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### HUBS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### HUN · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.29 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.19
- Monte-Carlo: 95 % der Pfade erreichen 18.26 % Drawdown (Grenze 15.0 %)

### HYGH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3100.45 USD)

### HYLB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4234.25 USD)

### HYLS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3725.47 USD)

### IAI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### IAT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7698.33
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.99
- Monte-Carlo: 95 % der Pfade erreichen 16.79 % Drawdown (Grenze 15.0 %)

### IAU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3062.22 USD)

### IBB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2532.61
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.36
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IBD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Mindestens 25 Walk-Forward-Trades — 14 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IBDR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2526.19 USD)

### IBKR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IBND · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6643.21 USD)

### ICE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3776.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.54
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.9
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### ICLN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14604.76 USD)

### ICLR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.03
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.11
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IDCC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1060.84
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.82
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.36

### IDEV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1208.25
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.43
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### IDHQ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -439.03 USD)

### IDLV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2039.45 USD)

### IDT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IDX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -631.09 USD)

### IDXX · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.24

### IEF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5543.88 USD)

### IEFA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### IEMG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -481.98
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 578.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.12
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IEUR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -154.39 USD)

### IEX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -777.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.08
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IFF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -745.25
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.03

### IFGL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %

### IFV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1208.26
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.3
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### IG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1678.91
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.01
- Mindestens 25 Walk-Forward-Trades — 21 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.88
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IGOV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8205.77 USD)

### IGRO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -196.94 USD)

### IGV · abgelehnt

- Walk-Forward-Netto positiv — Netto -1303.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.15
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IHY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8150.64 USD)

### IJH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4160.49
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.75
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IJJ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7575.38
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.68
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.18
- Monte-Carlo: 95 % der Pfade erreichen 15.79 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### IJS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -900.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.16
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ILF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### ILTB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -861.16 USD)

### IMTM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -549.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.23
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### IMXI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3457.16
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.68
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.04
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### INCO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -878.12
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.71
- Mindestens 25 Walk-Forward-Trades — 18 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### INCY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -12534.06
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.42 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.01
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 28.9 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### INDY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.14
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### INFY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ING · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2158.78 USD)

### INGR · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.21

### INN · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.77 %
- Monte-Carlo: 95 % der Pfade erreichen 20.05 % Drawdown (Grenze 15.0 %)

### INO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -11832.06
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.82
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 23.93 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.5
- Monte-Carlo: 95 % der Pfade erreichen 40.27 % Drawdown (Grenze 15.0 %)

### INOD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -26367.84 USD)

### INVH · abgelehnt

- Walk-Forward-Netto positiv — Netto -1920.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.59
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### IOO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IOSP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14707.77 USD)

### IOT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -6065.23
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.46
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.13
- Zufallsvergleich: p = 0.800 — auch zufällige Kurse sind so gut (max. 0.1)

### IPO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5474.57
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.63
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.32
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### IQDY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2220.76
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.3
- Mindestens 25 Walk-Forward-Trades — 18 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.98
- Zufallsvergleich: p = 0.900 — auch zufällige Kurse sind so gut (max. 0.1)

### IQLT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades

### IQM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -360.69 USD)

### IRDM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1606.27
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.93
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.16
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 15.63 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### IRM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.28

### IRT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3336.52
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.6
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.73
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### ISMD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2561.08 USD)

### ISTB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2191.86 USD)

### ITOT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2665.76 USD)

### ITT · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IUSG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -424.29
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.94
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.17

### IVLU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1685.63
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.75
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### IVOV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2807.89 USD)

### IVV · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.11

### IVW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -2581.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.51
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.49
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IWC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6271.56 USD)

### IWD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -379.60 USD)

### IWL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -970.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.74
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.83

### IWN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5132.69 USD)

### IWP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4869.93
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.26 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.55
- Monte-Carlo: 95 % der Pfade erreichen 16.25 % Drawdown (Grenze 15.0 %)

### IWR · abgelehnt

- Walk-Forward-Netto positiv — Netto -997.65
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.13
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IWY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3196.25 USD)

### IXG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### IXJ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7222.46 USD)

### IXN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1869.67 USD)

### IXP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.18

### IYF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 400.82
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.03

### IYH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.28

### IYR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17

### IYZ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### IZRL · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### JFR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3700.07
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.58
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.39
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### JHML · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1940.79
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.5
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.25
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### JHMM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3500.85 USD)

### JIVE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades

### JKS · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.40 %
- Monte-Carlo: 95 % der Pfade erreichen 19.51 % Drawdown (Grenze 15.0 %)

### JMBS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2539.97 USD)

### JNJ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4362.99 USD)

### JPEM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1232.55
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.71
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72
- Zufallsvergleich: p = 0.750 — auch zufällige Kurse sind so gut (max. 0.1)

### JPIN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1847.55 USD)

### JPSE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1907.14 USD)

### KALU · abgelehnt

- Walk-Forward-Netto positiv — Netto -3106.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.52 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.19
- Monte-Carlo: 95 % der Pfade erreichen 19.94 % Drawdown (Grenze 15.0 %)

### KARS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2718.49 USD)

### KBH · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 17.03 % Drawdown (Grenze 15.0 %)

### KBWB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -542.98
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.08

### KBWP · abgelehnt

- Mindestens 25 Walk-Forward-Trades — 23 Trades

### KDP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -299.64 USD)

### KEX · abgelehnt

- Walk-Forward-Netto positiv — Netto -1733.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.94
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.25 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.11
- Monte-Carlo: 95 % der Pfade erreichen 18.14 % Drawdown (Grenze 15.0 %)

### KHC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5498.88 USD)

### KKR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1395.30 USD)

### KMPR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1881.06
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.24
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### KMX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -9109.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.59
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.25 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.14
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 18.91 % Drawdown (Grenze 15.0 %)

### KNG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2271.96 USD)

### KODK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -30562.69 USD)

### KOF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -725.32
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05

### KOLD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -10642.25
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 16.81 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.44
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 40.08 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### KOS · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 16.51 % Drawdown (Grenze 15.0 %)

### KRC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7312.17 USD)

### KREF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3284.67 USD)

### KT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1241.83 USD)

### KURA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -37.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1300.67
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.06
- Monte-Carlo: 95 % der Pfade erreichen 19.85 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### L · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5444.35 USD)

### LAZ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -931.17 USD)

### LBRT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -362.10
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Mindestens 25 Walk-Forward-Trades — 11 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.26
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### LBTYK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3510.88
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.32
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.63 % Drawdown (Grenze 15.0 %)

### LCII · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.08
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.23

### LDP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1308.98 USD)

### LDUR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1302.27 USD)

### LEA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### LECO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### LEMB · abgelehnt

- Walk-Forward-Netto positiv — Netto -1159.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.81
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.64
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### LGIH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3484.84
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.55
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### LILAK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10559.07 USD)

### LIN · abgelehnt

- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### LMT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3757.02 USD)

### LQD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3960.11 USD)

### LQDH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3103.98 USD)

### LRGF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -559.26 USD)

### LSCC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5059.96 USD)

### LSTR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### LTPZ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1631.98 USD)

### LU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3756.83 USD)

### LULU · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### LVS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8031.50
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.43 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.68
- Monte-Carlo: 95 % der Pfade erreichen 22.21 % Drawdown (Grenze 15.0 %)

### LXRX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14547.74 USD)

### LXU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3460.07 USD)

### M · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.13 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2694.00
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.21
- Monte-Carlo: 95 % der Pfade erreichen 25.45 % Drawdown (Grenze 15.0 %)

### MAC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -25425.89 USD)

### MAGS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades

### MANU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9207.52 USD)

### MAS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -6573.66
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.59
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.47 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.18

### MATW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8879.75 USD)

### MATX · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.22

### MBI · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2822.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.19
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 19.66 % Drawdown (Grenze 15.0 %)

### MCB · abgelehnt

- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### MCO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.26
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### MCS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -12174.88
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.52
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 16.34 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.39
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 22.17 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### MCY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.18

### MD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.79 %
- Monte-Carlo: 95 % der Pfade erreichen 21.07 % Drawdown (Grenze 15.0 %)

### MDB · abgelehnt

- Walk-Forward-Netto positiv — Netto -1869.17
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.93
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.58 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.25
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 18.33 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### MDIV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -352.70 USD)

### MEI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1256.46
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.1
- Monte-Carlo: 95 % der Pfade erreichen 16.15 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### MEOH · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.07 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.19
- Monte-Carlo: 95 % der Pfade erreichen 19.14 % Drawdown (Grenze 15.0 %)

### MET · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.23
- Monte-Carlo: 95 % der Pfade erreichen 15.26 % Drawdown (Grenze 15.0 %)

### MFG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -18487.04 USD)

### MGEE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -182.57 USD)

### MIDD · abgelehnt

- Walk-Forward-Netto positiv — Netto -2163.54
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.92
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.16
- Monte-Carlo: 95 % der Pfade erreichen 16.63 % Drawdown (Grenze 15.0 %)

### MILN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2413.41 USD)

### MKL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -512.98
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.02

### MKTX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.25

### MLI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7987.18 USD)

### MLM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4100.09
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.86
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.4
- Monte-Carlo: 95 % der Pfade erreichen 17.33 % Drawdown (Grenze 15.0 %)

### MMM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3951.48
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.42
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### MNST · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5155.53
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.81
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.71
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### MOMO · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.21 %

### MOS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -162.60 USD)

### MQY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5510.36 USD)

### MRCY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2604.18
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.86 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.19
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.01 % Drawdown (Grenze 15.0 %)

### MRNA · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 18.52 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### MRTN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13450.79 USD)

### MRVL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6391.62 USD)

### MS · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.11

### MSI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -15.68
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 176.00
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.02
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### MSTR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14849.05 USD)

### MT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -18521.25 USD)

### MTDR · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 978.25
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.06
- Monte-Carlo: 95 % der Pfade erreichen 20.47 % Drawdown (Grenze 15.0 %)

### MTN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### MTRN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### MWA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3111.24
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.60 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.22
- Monte-Carlo: 95 % der Pfade erreichen 20.35 % Drawdown (Grenze 15.0 %)

### MYI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13452.59 USD)

### NAD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6859.31 USD)

### NAVI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13840.12 USD)

### NCV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10443.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.42
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.80 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.35
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.02 % Drawdown (Grenze 15.0 %)

### NCZ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9626.96 USD)

### NDAQ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -372.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 632.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.02
- Monte-Carlo: 95 % der Pfade erreichen 16.08 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### NEAR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1261.14 USD)

### NEE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### NEO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -6485.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.16 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.69
- Monte-Carlo: 95 % der Pfade erreichen 22.44 % Drawdown (Grenze 15.0 %)

### NEOG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13

### NEWT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17305.75 USD)

### NFE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6402.14 USD)

### NFRA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3878.80
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.5
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.24
- Zufallsvergleich: p = 0.750 — auch zufällige Kurse sind so gut (max. 0.1)

### NINE · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.09
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.27 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 9681.07
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 31.37 % Drawdown (Grenze 15.0 %)

### NJR · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14

### NLR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -534.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.35
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### NMR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -22590.70 USD)

### NMRK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7887.53 USD)

### NOC · abgelehnt

- Walk-Forward-Netto positiv — Netto -661.19
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### NOG · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.71 %

### NOK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1293.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.93
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 3545.60
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.2
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### NORW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -228.94 USD)

### NPO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1266.49 USD)

### NRK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14737.46 USD)

### NSC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -383.82 USD)

### NSIT · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 15.33 % Drawdown (Grenze 15.0 %)

### NSP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### NTB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1056.09 USD)

### NTR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4183.39 USD)

### NTRS · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.13
- Monte-Carlo: 95 % der Pfade erreichen 15.09 % Drawdown (Grenze 15.0 %)

### NTST · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1076.14
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.64
- Mindestens 25 Walk-Forward-Trades — 23 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.92
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### NU · abgelehnt

- Walk-Forward-Netto positiv — Netto -5130.33
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.30 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.46
- Monte-Carlo: 95 % der Pfade erreichen 18.65 % Drawdown (Grenze 15.0 %)

### NUE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6473.77 USD)

### NVDA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -38458.47 USD)

### NVDQ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3194.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.12
- Mindestens 25 Walk-Forward-Trades — 8 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.33
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### NVG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3498.73 USD)

### NVGS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2350.49 USD)

### NWG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5876.27 USD)

### NYF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3590.97 USD)

### NYT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7847.50 USD)

### NZF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8511.18 USD)

### O · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6946.31 USD)

### OEC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -4216.24
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.25
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.75
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### OII · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.48 %
- Monte-Carlo: 95 % der Pfade erreichen 15.47 % Drawdown (Grenze 15.0 %)

### OIS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.82 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2923.92
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.14
- Monte-Carlo: 95 % der Pfade erreichen 24.93 % Drawdown (Grenze 15.0 %)

### ONB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -362.20 USD)

### OR · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13

### OSIS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -498.57
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.02
- Monte-Carlo: 95 % der Pfade erreichen 18.43 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### PAC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -989.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05
- Monte-Carlo: 95 % der Pfade erreichen 19.0 % Drawdown (Grenze 15.0 %)

### PAR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3932.01
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.23 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.26
- Monte-Carlo: 95 % der Pfade erreichen 23.47 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### PARR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3749.78 USD)

### PATH · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.01
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.66 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 721.58
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.08
- Monte-Carlo: 95 % der Pfade erreichen 16.08 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### PBA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1486.51
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.6
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### PBD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3782.83 USD)

### PBH · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### PBI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4584.93
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.94 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.54
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 19.26 % Drawdown (Grenze 15.0 %)

### PBP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7992.26 USD)

### PCAR · abgelehnt

- Walk-Forward-Netto positiv — Netto -1095.69
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.09
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### PCN · abgelehnt

- Walk-Forward-Netto positiv — Netto -541.08
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1679.68
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.04

### PCY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -800.54 USD)

### PDBC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3359.30
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.88
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### PDSB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### PEG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9703.39 USD)

### PEJ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8055.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.59
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.48
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 16.83 % Drawdown (Grenze 15.0 %)

### PETS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3347.19
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.9
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.23
- Monte-Carlo: 95 % der Pfade erreichen 19.26 % Drawdown (Grenze 15.0 %)

### PEZ · abgelehnt

- Walk-Forward-Netto positiv — Netto -61.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 148.65
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.0
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### PFE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3850.24
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.74

### PFIG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3884.10 USD)

### PFM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### PFN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14791.69 USD)

### PFS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### PFSI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6913.10
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.67
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.36
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### PFXF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -2857.03
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.59
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.48
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### PGF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -286.51 USD)

### PGHY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6068.03 USD)

### PGR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades

### PI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3864.87 USD)

### PID · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5216.13
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.56
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### PINS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### PIO · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### PJP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.11
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.29
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### PK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### PL · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 17.33 % Drawdown (Grenze 15.0 %)

### PLTM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -12.48
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1563.58
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.02

### PM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### PML · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1959.69
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.86
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.13 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2323.11
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.28
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### PNNT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6331.19 USD)

### PNQI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3631.30
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.69
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.24
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### PNR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6991.10
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.11 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.44
- Monte-Carlo: 95 % der Pfade erreichen 27.23 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### POWI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13762.45 USD)

### PPA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -471.54
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.93
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.22
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### PPC · abgelehnt

- Walk-Forward-Netto positiv — Netto -8359.63
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.75
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.06 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.77
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 22.0 % Drawdown (Grenze 15.0 %)

### PPH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -860.80
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.94
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.15
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### PRI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -303.31
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.03

### PRLB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5335.41 USD)

### PRNT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2953.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.71
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.86
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### PRPL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -11398.57
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.64
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 18.72 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.3
- Monte-Carlo: 95 % der Pfade erreichen 27.8 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### PSCC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1994.47
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.48
- Mindestens 25 Walk-Forward-Trades — 16 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.27
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### PSCE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### PSCI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1
- Mindestens 25 Walk-Forward-Trades — 16 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17

### PSEC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8720.53 USD)

### PSL · abgelehnt

- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### PSP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4523.40
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.45
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.4
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### PSR · abgelehnt

- Mindestens 25 Walk-Forward-Trades — 16 Trades
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### PSX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -274.34 USD)

### PTA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4780.87
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.45
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.0
- Zufallsvergleich: p = 0.850 — auch zufällige Kurse sind so gut (max. 0.1)

### PTCT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.92 %
- Monte-Carlo: 95 % der Pfade erreichen 15.27 % Drawdown (Grenze 15.0 %)

### PTF · abgelehnt

- Walk-Forward-Netto positiv — Netto -1372.19
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.93
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.16
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### PTH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.06
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17

### PUI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2228.86
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.58
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.62
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### PULS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9370.15 USD)

### PUMP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -16358.52 USD)

### PVI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -174.73 USD)

### PWB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -757.13 USD)

### PXJ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9843.96 USD)

### QABA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### QDEF · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### QDF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -640.48
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.46
- Mindestens 25 Walk-Forward-Trades — 14 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.35

### QFIN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13743.68 USD)

### QQXT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1881.02
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.52
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.76
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### QVAL · abgelehnt

- Walk-Forward-Netto positiv — Netto -945.59
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.86
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.3
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### RAVI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -66.32 USD)

### RBA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -6906.84
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.64
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.17 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.29

### RCL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -13009.14
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 16.14 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.45
- Monte-Carlo: 95 % der Pfade erreichen 26.93 % Drawdown (Grenze 15.0 %)

### RDVY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -187.32
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 363.40
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05

### RDY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9791.48 USD)

### RELX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3182.02 USD)

### RELY · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### REPL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -9914.24
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.25
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.12 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.49
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### RETL · abgelehnt

- Walk-Forward-Netto positiv — Netto -54.04
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.82 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2405.59
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.08
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 27.41 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### RF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3107.94
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.54
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.15
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### RH · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.03
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.12
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 15.37 % Drawdown (Grenze 15.0 %)

### RHP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1706.20
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.29

### RIG · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.23 %
- Monte-Carlo: 95 % der Pfade erreichen 27.91 % Drawdown (Grenze 15.0 %)

### RIGS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4806.21 USD)

### RINF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1571.26
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.28
- Mindestens 25 Walk-Forward-Trades — 19 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.0
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### RL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -9177.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.72
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 12.10 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.67
- Monte-Carlo: 95 % der Pfade erreichen 23.75 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### RMBS · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 16.7 % Drawdown (Grenze 15.0 %)

### RNP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ROBO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -83.48
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 400.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.01
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### ROBT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1588.38
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.72
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.79
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### ROK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -12623.47
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.6
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.72 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.22
- Monte-Carlo: 95 % der Pfade erreichen 24.12 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### ROM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -794.77
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.02
- Monte-Carlo: 95 % der Pfade erreichen 18.34 % Drawdown (Grenze 15.0 %)

### ROUS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2579.91 USD)

### RRC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -842.47 USD)

### RSG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -88.58 USD)

### RSP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3214.48
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.48

### RUN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### RWM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10566.61
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.54
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.79 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.77
- Monte-Carlo: 95 % der Pfade erreichen 18.24 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### RWT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.70 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2787.20
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.12
- Monte-Carlo: 95 % der Pfade erreichen 22.38 % Drawdown (Grenze 15.0 %)

### RXD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10427.80 USD)

### RXI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### SA · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.06
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 2294.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.19
- Monte-Carlo: 95 % der Pfade erreichen 17.0 % Drawdown (Grenze 15.0 %)

### SAA · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1662.09
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.72
- Mindestens 25 Walk-Forward-Trades — 18 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.53
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### SABA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6547.35 USD)

### SAN · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -20403.95 USD)

### SB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -14603.42
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.65
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 23.87 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.83
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 31.33 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### SBB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4122.54 USD)

### SBLK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -9722.91 USD)

### SBND · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13489.55 USD)

### SCCO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -724.12
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.08
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### SCHB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8752.97 USD)

### SCHD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -354.61 USD)

### SCHK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3265.68 USD)

### SCHM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -137.49
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 433.67
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.0
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SCHO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3897.31 USD)

### SCHV · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### SCHZ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3147.83 USD)

### SCJ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -114.35
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.97
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### SCO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -18589.23 USD)

### SDS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6789.93
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.89 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.68
- Monte-Carlo: 95 % der Pfade erreichen 18.24 % Drawdown (Grenze 15.0 %)

### SE · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.47 %
- Monte-Carlo: 95 % der Pfade erreichen 22.9 % Drawdown (Grenze 15.0 %)

### SFD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -29.17
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 676.14
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.02
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### SH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17040.02 USD)

### SHAK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -13198.60
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.33
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 17.59 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.34
- Monte-Carlo: 95 % der Pfade erreichen 20.35 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### SHG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4059.45
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.86
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.51
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 15.04 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### SHLD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SHO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -3515.93
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.87
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SHOP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -11788.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.80 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.61
- Monte-Carlo: 95 % der Pfade erreichen 23.51 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### SHW · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.1
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.29

### SHY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4110.25 USD)

### SHYG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1287.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.7
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.28
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SIBN · abgelehnt

- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### SIG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3912.77 USD)

### SIGI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3847.61
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.63 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.73

### SIL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -6573.38
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.56 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.68
- Monte-Carlo: 95 % der Pfade erreichen 19.75 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### SILJ · abgelehnt

- Walk-Forward-Netto positiv — Netto -3356.66
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.83
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.44
- Monte-Carlo: 95 % der Pfade erreichen 15.53 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### SIVR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -78.24
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 514.75
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.0

### SIZE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3692.30 USD)

### SJB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4233.07 USD)

### SKOR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -864.67 USD)

### SKY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1648.94 USD)

### SKYY · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3246.06 USD)

### SLF · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1129.77
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.04

### SLG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1793.27
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.1
- Monte-Carlo: 95 % der Pfade erreichen 20.07 % Drawdown (Grenze 15.0 %)

### SLI · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 23.58 %
- Monte-Carlo: 95 % der Pfade erreichen 19.27 % Drawdown (Grenze 15.0 %)

### SLQD · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3836.07 USD)

### SLV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4105.62 USD)

### SLX · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.13

### SM · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.99 %
- Monte-Carlo: 95 % der Pfade erreichen 20.73 % Drawdown (Grenze 15.0 %)

### SMDV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1863.54
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.7
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.0
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### SMG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SMH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1516.72 USD)

### SMMU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3077.06 USD)

### SMMV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2742.52 USD)

### SMPL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -496.73
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.09

### SNAP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5575.25
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.6
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.05 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.41
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### SNOW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -7229.69
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.56
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.1
- Monte-Carlo: 95 % der Pfade erreichen 17.33 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### SNPS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -10612.46
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.33
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.35 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.38
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 16.86 % Drawdown (Grenze 15.0 %)

### SNSR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1589.20
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.48
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### SNX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -7767.05
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.94 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72
- Monte-Carlo: 95 % der Pfade erreichen 19.9 % Drawdown (Grenze 15.0 %)

### SNY · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### SPB · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.15 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 303.37
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.04

### SPFF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4575.64
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.44
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.75
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### SPHQ · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1865.66 USD)

### SPLV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### SPOT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.13

### SPWH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7566.45 USD)

### SPWR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -26376.17 USD)

### SPXU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -16397.68
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.5
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 16.81 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.67
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 27.07 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### SRE · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.06
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.18
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### SSL · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.14
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.32 %
- Monte-Carlo: 95 % der Pfade erreichen 28.78 % Drawdown (Grenze 15.0 %)

### SSRM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8675.69 USD)

### SSYS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -19555.12 USD)

### ST · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -8917.55
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.62
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.29 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.27
- Monte-Carlo: 95 % der Pfade erreichen 19.47 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### STIP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2710.97 USD)

### STLD · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.93 %
- Monte-Carlo: 95 % der Pfade erreichen 17.1 % Drawdown (Grenze 15.0 %)

### STM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5707.28
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.55
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -2.47
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### SU · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.13 %
- Monte-Carlo: 95 % der Pfade erreichen 16.01 % Drawdown (Grenze 15.0 %)

### SUB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3001.76 USD)

### SUSB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2482.08 USD)

### SUSC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2267.68 USD)

### SVM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -30900.05 USD)

### SWK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.05
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.18

### SWX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7157.34
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.97
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### SYF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4788.84 USD)

### SZK · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -751.67 USD)

### TAL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2884.59
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.94
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 30.98 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 3338.94
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.06
- Monte-Carlo: 95 % der Pfade erreichen 31.41 % Drawdown (Grenze 15.0 %)

### TALO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -192.34 USD)

### TAN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -6057.75
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.67 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.7
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 18.56 % Drawdown (Grenze 15.0 %)

### TBF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8657.12 USD)

### TBT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -12627.58 USD)

### TBX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2209.04 USD)

### TCMD · abgelehnt

- Walk-Forward-Netto positiv — Netto -253.58
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.82 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 966.45
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.03
- Monte-Carlo: 95 % der Pfade erreichen 18.73 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### TCPC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6723.51 USD)

### TD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -200.95
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 481.78
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.0

### TDIV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1796.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.61
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### TDS · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.12

### TDTF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2278.47 USD)

### TDV · abgelehnt

- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### TDW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.45 %
- Monte-Carlo: 95 % der Pfade erreichen 18.84 % Drawdown (Grenze 15.0 %)

### TDY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.03
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.13

### TECH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2514.52 USD)

### TER · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1299.55 USD)

### TFC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -7199.27 USD)

### TFLO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -23.88
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Mindestens 25 Walk-Forward-Trades — 3 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.28

### TGS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1543.17 USD)

### TGT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.08
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.24

### TGTX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -446.31
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.12 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 1651.12
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.05
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 27.78 % Drawdown (Grenze 15.0 %)

### TH · abgelehnt

- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### THQ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3068.89
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.61
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.35
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### TIP · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3504.88 USD)

### TIPZ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1298.23
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.58
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.19
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### TLK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4889.63
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.44
- Monte-Carlo: 95 % der Pfade erreichen 17.17 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.500 — auch zufällige Kurse sind so gut (max. 0.1)

### TMDX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6829.44 USD)

### TMF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6493.27 USD)

### TNC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -391.42
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 489.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.01
- Monte-Carlo: 95 % der Pfade erreichen 15.81 % Drawdown (Grenze 15.0 %)

### TOL · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 15.42 % Drawdown (Grenze 15.0 %)

### TOLZ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -908.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.78
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.72
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### TPL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %

### TRIN · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Mindestens 25 Walk-Forward-Trades — 24 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### TRND · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6307.67 USD)

### TRV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %

### TSL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4396.17 USD)

### TSLX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5077.09 USD)

### TSM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1974.32
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.21
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### TTC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -4575.85
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.68
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.88

### TTEC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -19963.81 USD)

### TV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14708.92 USD)

### TWLO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2822.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.94 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.22
- Monte-Carlo: 95 % der Pfade erreichen 24.19 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### TYD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1284.56
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.84
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.58
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### UBS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -8237.29
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.75
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 15.88 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.78
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 21.93 % Drawdown (Grenze 15.0 %)

### UBT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5996.95 USD)

### UDOW · abgelehnt

- Walk-Forward-Netto positiv — Netto -1693.91
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.53 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.07
- Monte-Carlo: 95 % der Pfade erreichen 22.32 % Drawdown (Grenze 15.0 %)

### UDR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### ULE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2747.39 USD)

### UMDD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -2239.47
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.58
- Mindestens 25 Walk-Forward-Trades — 6 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.65
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.750 — auch zufällige Kurse sind so gut (max. 0.1)

### UNP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5424.16
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.61
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.23
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### UPS · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -152.23
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.15
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### UPW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### URG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -34014.08 USD)

### URI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -8679.08
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.76
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.87 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.68
- Monte-Carlo: 95 % der Pfade erreichen 23.88 % Drawdown (Grenze 15.0 %)

### URTH · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -346.22 USD)

### URTY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### USA · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10033.42 USD)

### USCI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5568.04 USD)

### USD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1086.51
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.96
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 13.37 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05
- Monte-Carlo: 95 % der Pfade erreichen 21.52 % Drawdown (Grenze 15.0 %)

### USDU · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -6552.44 USD)

### USFR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Mindestens 25 Walk-Forward-Trades — 9 Trades

### USMV · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.01
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 292.42
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.03
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### USO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4271.48 USD)

### USRT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2287.02
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.66
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.1
- Zufallsvergleich: p = 0.600 — auch zufällige Kurse sind so gut (max. 0.1)

### UST · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -162.72
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.98
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 277.56
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.05
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### UTF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### UTHR · abgelehnt

- Walk-Forward-Netto positiv — Netto -91.16
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 310.94
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.03

### UVE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -13151.83
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 16.42 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.95
- Monte-Carlo: 95 % der Pfade erreichen 23.16 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.750 — auch zufällige Kurse sind so gut (max. 0.1)

### UVV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5664.63 USD)

### UWM · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14686.37 USD)

### UXI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4106.16
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.34
- Mindestens 25 Walk-Forward-Trades — 18 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.54
- Zufallsvergleich: p = 0.850 — auch zufällige Kurse sind so gut (max. 0.1)

### V · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### VALE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5207.92
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.74
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 11.30 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.95
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### VCLT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4363.19 USD)

### VCR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.0
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 410.00
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.03

### VEA · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.14
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### VET · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### VEU · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### VFC · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -7176.80
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 14.39 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.71
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 22.78 % Drawdown (Grenze 15.0 %)

### VGK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -3003.36
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.4
- Zufallsvergleich: p = 0.400 — auch zufällige Kurse sind so gut (max. 0.1)

### VGLT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5290.16 USD)

### VGT · abgelehnt

- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### VICI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### VIDI · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### VIOG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2327.57 USD)

### VIOV · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5278.36 USD)

### VIST · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### VKTX · abgelehnt

- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.11
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 3546.64
- Monte-Carlo: 95 % der Pfade erreichen 19.18 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### VLUE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1834.95 USD)

### VMBS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4422.93 USD)

### VMO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -13564.57 USD)

### VNM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### VNQ · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -3665.52
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.81
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.59
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### VNQI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5541.21 USD)

### VO · abgelehnt

- Walk-Forward-Netto positiv — Netto -4352.06
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.71
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### VOE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -1946.77
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.79
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.76
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.250 — auch zufällige Kurse sind so gut (max. 0.1)

### VONE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2366.18 USD)

### VOO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1071.96
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.67
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### VOOG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1373.57
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.87
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.35

### VPL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -627.35 USD)

### VREX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -2789.06
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.8
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.61
- Zufallsvergleich: p = 0.150 — auch zufällige Kurse sind so gut (max. 0.1)

### VRSK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %

### VRTS · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3016.97 USD)

### VRTX · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10488.50 USD)

### VSGX · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -1085.45
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.77
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.8
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### VT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4926.02 USD)

### VTC · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -3526.27 USD)

### VTEB · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1420.21 USD)

### VTI · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2179.32 USD)

### VTWG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### VTWO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -8830.09 USD)

### VUG · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -195.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.95
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.21
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### VUSE · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5543.89 USD)

### VVR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -17514.89 USD)

### VWO · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -5425.49
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.73
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.87
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### WAT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -4194.43
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.44
- Monte-Carlo: 95 % der Pfade erreichen 16.1 % Drawdown (Grenze 15.0 %)

### WBIY · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Mindestens 25 Walk-Forward-Trades — 12 Trades
- Zufallsvergleich: p = 0.350 — auch zufällige Kurse sind so gut (max. 0.1)

### WCN · abgelehnt

- Walk-Forward-Netto positiv — Netto -174.05
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.99
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 332.26
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.0
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### WD · abgelehnt

- Monte-Carlo: 95 % der Pfade erreichen 17.04 % Drawdown (Grenze 15.0 %)

### WHD · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto -5369.34
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.3
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -3.15
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Zufallsvergleich: p = 0.550 — auch zufällige Kurse sind so gut (max. 0.1)

### WHR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 0 %
- Walk-Forward-Netto positiv — Netto 0.00
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor –
- Mindestens 25 Walk-Forward-Trades — 0 Trades
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### WIT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -10907.24 USD)

### WIW · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -12644.57 USD)

### WM · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -837.22
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.89
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.3
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### WMT · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.04
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 675.83
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.1

### WOOF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1322.89 USD)

### WRB · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.07
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.17
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### WTI · abgelehnt

- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 17.22 %
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 29.27 % Drawdown (Grenze 15.0 %)

### WTMF · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -1152.44 USD)

### WTTR · abgelehnt

- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### WTW · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4604.60
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 10.75 %
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.35
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 20.6 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### XAR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -793.77 USD)

### XEL · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 1.09
- Sharpe Walk-Forward ≥ 0.3 — Sharpe 0.26

### XHR · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -4410.67 USD)

### XIDE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Walk-Forward-Netto positiv — Netto -4011.70
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.88
- Drawdown Walk-Forward ≤ 10.0 % — Drawdown 17.35 %
- Gebühren durch Walk-Forward-Netto gedeckt — Gebühren 7057.91
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.29
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 26.84 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.300 — auch zufällige Kurse sind so gut (max. 0.1)

### XLG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2791.10 USD)

### XLP · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -1090.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.85
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.43
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)

### XMPT · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -2076.00 USD)

### XNCR · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -7593.57
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.57
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.27
- Nicht robust: nur 0 % der Nachbar-Parameter sind profitabel (min. 50 %)
- Monte-Carlo: 95 % der Pfade erreichen 15.82 % Drawdown (Grenze 15.0 %)
- Zufallsvergleich: p = 0.650 — auch zufällige Kurse sind so gut (max. 0.1)

### XNTK · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2352.53
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.52
- Mindestens 25 Walk-Forward-Trades — 20 Trades
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -0.84
- Zufallsvergleich: p = 0.700 — auch zufällige Kurse sind so gut (max. 0.1)

### XSLV · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %
- Walk-Forward-Netto positiv — Netto -2436.15
- Profit Factor Walk-Forward ≥ 1.15 — Profit Factor 0.68
- Sharpe Walk-Forward ≥ 0.3 — Sharpe -1.02
- Zufallsvergleich: p = 0.450 — auch zufällige Kurse sind so gut (max. 0.1)

### XSOE · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 40 %
- Zufallsvergleich: p = 0.200 — auch zufällige Kurse sind so gut (max. 0.1)

### YCL · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -5262.19 USD)

### YOLO · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -14306.92 USD)

### YPF · abgelehnt

- Walk-Forward-Fenster profitabel ≥ 60 % — 20 %

### ZG · abgelehnt

- Im Trainingsfenster blieb jeder Parameter mit mindestens 5 Trades netto negativ (bester: -16384.47 USD)

## Grenzen

- Order-Flow-Absorption ist mit Kerzen nicht messbar. Die Bestätigung ist der Schluss über dem Level; ein Orderbuch wird nicht nachgebildet.
- Das Ziel wird über den Schlusskurs erkannt und zur folgenden Eröffnung verkauft, nicht als Limitorder im Bar.
- Die Strategie ist wie `h1_retest` an H1 gebunden und im Paper-Takt (M15) nicht aktiv.

