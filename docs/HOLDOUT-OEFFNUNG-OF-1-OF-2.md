# Holdout-Öffnung OF-1 / OF-2: einmalige Öffnung der 44 ausgewählten Kandidaten

**Status:** Einmalige, freigegebene Holdout-Öffnung auf dem gebundenen
A-Fenster, abgeschlossen am 25.12.2026. Geöffnet wurden ausschließlich die 44
vorab festgeschriebenen Entwicklungsgewinner mit bestandener
2×/4×/8×-Kostenbedingung. Regeln, Parameter, Schwellen, Risikogrenzen und
Sperren sind unverändert; nichts wurde nachgezogen, kein neuer Kandidat
aufgenommen, Seite B und der alte 8-Symbol-Holdout blieben zu,
`order_freigabe = false`, Paper only, kein Commit/Push. Bericht:
`artifacts/paper-testplan/of-holdout-oeffnung.json` und
`artifacts/paper-testplan/of-holdout-oeffnung.md`.

## 1. Auswahl vor der Öffnung

Die Vorprüfung war read-only und hat keine A-Fenster-Preise gelesen und keine
Holdout-Protokollzeile geschrieben. Auswahlregel und Familienverhältnis wurden
vor dem ersten Blick in Abschnitt 12 der
`docs/PRAEREGISTRIERUNG-OF-1.md` und `docs/PRAEREGISTRIERUNG-OF-2.md`
nachgezogen; die gebundenen JSON-Präregistrierungen blieben unverändert.

- **Auswahlregel:** Von den 165 Entwicklungsgewinnern (`entwicklung_bestanden =
  true`, `finaler_parameter` vorhanden) wurden genau die 44 mit bestandener
  zusätzlicher Kostenbedingung 2×/4×/8× geöffnet
  (`kosten_bedingung_2x_4x_8x_erfuellt = true`, Gebühren je Stufe durch
  `|Netto|` gedeckt). Keine Ersetzung, kein Nachrücken.
- **Familienverhältnis:** 44 = **24 OF-1 : 20 OF-2** (6:5; 54,55 % : 45,45 %)
  auf **34 Symbolen**; 165 Entwicklungsgewinner = 100 OF-1 : 65 OF-2;
  ausgeschlossen 121 = 76 OF-1 : 45 OF-2.
- **Varianten:** OF-1-L20 6, OF-1-L40 10, OF-1-L55 8, OF-2-N20 8, OF-2-N40 7,
  OF-2-N80 5.
- **Festgeschriebenes Auswahlartefakt:** `artifacts/paper-testplan/of-holdout-auswahl.json`
  SHA-256 `ab820ee30a76beacc8a48176224f9c6dca2b449b43e510709d8c6d5896332cc7`,
  `artifacts/paper-testplan/of-holdout-auswahl.md` SHA-256
  `00dbdaf0513ef52ed77b7affb3a070b5ce9c4acbdc0216a24610a25a7c5e2748`.
- **Unveränderte Richter-Gates (Holdout):** Netto > 0, Profit Factor ≥ 1,15,
  Drawdown ≤ 10 %, Sharpe ≥ 0,3, mindestens 10 Trades, Gebühren durch Netto
  gedeckt, Rendite ≥ Kaufen-und-Halten (Marke ≤ 0 gilt als bestanden), im
  Übrigen die unveränderten Entwicklungs- und Robustheitsgates. Die
  Kostenbedingung 2×/4×/8× ist eine Planbedingung, kein Richter-Gate.

## 2. Ergebnis der einmaligen Öffnung

| Kennzahl | Entwicklung (gebunden) | Holdout (einmalig) | Differenz |
|---|---:|---:|---:|
| Trades | 3 380 | 3 778 | +398 |
| Netto USD | +169 350,32 | −11 511,62 | −180 861,94 |
| Gebühren USD | 7 757,03 | 9 230,78 | +1 473,75 |
| Erwartungswert je Trade USD | +50,10 | −3,05 | −53,15 |
| Trefferquote je Kandidat (Mittel) | – | 31,34 % | – |

- **Bestanden (alle Richter-Gates und Kostenbedingung):** **2 von 44**
  Kandidaten, und zwar **HUBS (OF-2-N20)** und **ROP (OF-1-L40)**.
- **Nicht bestanden:** **42 von 44** Kandidaten. 35 der 44 erfüllten die
  Kostenbedingung 2×/4×/8×, 9 nicht (AMP, CMI OF-1-L55, IDXX, JKS, PCAR,
  ROK OF-1-L20, ROK OF-1-L40, SHW, STLD OF-1-L55). 20 der 44 hatten ein
  positives Holdout-Netto, aber nur 2 bestanden alle Richter-Gates.
- **Öffnungsverbrauch:** **1 Öffnungswelle = 1 verbrauchte Öffnung**, 44
  Protokollzeilen (genau eine je Kandidat, je Budget 1, Restbudget 0). Weitere
  Öffnungen sind gesperrt; Seite B wurde nicht geöffnet, der alte
  8-Symbol-Holdout nicht berührt.

### Kennzahlen je Kandidat

Alle Kandidaten handeln ein Symbol; Zeitraum je Kandidat: Beginn
2024-01-02 14:00:00 UTC, Ende 2026-12-11 20:00:00 oder 21:00:00 UTC (Spalte
Ende). G = Richter-Gates bestanden, K = Kostenbedingung 2×/4×/8× erfüllt,
Gesamt = bestanden. Alle Beträge in USD, Trefferquote in %, Drawdown in %.

| Symbol | Familie | Variante | Parameter | Trades | Treffer % | EW | Netto | Rendite % | PF | DD % | Gebühren | G | K | Gesamt | Ende |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|
| ADBE | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 32 | 21,9 | −84,19 | −2 693,97 | −2,69 | 0,59 | 3,80 | 64,00 | nein | ja | nicht bestanden | 21:00 |
| ADI | OF-1 | OF-1-L40 | L=40 | 118 | 33,1 | +5,48 | +646,72 | +0,65 | 1,03 | 5,36 | 236,00 | nein | ja | nicht bestanden | 21:00 |
| AMP | OF-1 | OF-1-L40 | L=40 | 89 | 39,3 | +22,53 | +2 005,48 | +2,01 | 1,16 | 2,64 | 178,00 | nein | nein | nicht bestanden | 20:00 |
| AOS | OF-1 | OF-1-L55 | L=55 | 107 | 30,8 | +1,89 | +202,37 | +0,20 | 1,02 | 2,85 | 310,53 | nein | ja | nicht bestanden | 20:00 |
| APPF | OF-1 | OF-1-L20 | L=20 | 189 | 28,6 | −10,02 | −1 893,68 | −1,89 | 0,95 | 7,56 | 378,00 | nein | ja | nicht bestanden | 21:00 |
| CMI | OF-1 | OF-1-L55 | L=55 | 92 | 42,4 | +78,50 | +7 222,31 | +7,22 | 1,58 | 3,93 | 184,00 | nein | nein | nicht bestanden | 20:00 |
| CMI | OF-2 | OF-2-N80 | profil_fenster=80, zone_atr=0.75 | 30 | 43,3 | +96,66 | +2 899,91 | +2,90 | 1,66 | 1,69 | 60,00 | nein | ja | nicht bestanden | 20:00 |
| DOV | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 59 | 28,8 | −6,48 | −382,23 | −0,38 | 0,94 | 2,36 | 118,00 | nein | ja | nicht bestanden | 20:00 |
| DOV | OF-2 | OF-2-N80 | profil_fenster=80, zone_atr=0.75 | 27 | 25,9 | −34,46 | −930,44 | −0,93 | 0,71 | 1,54 | 54,00 | nein | ja | nicht bestanden | 20:00 |
| EVR | OF-1 | OF-1-L40 | L=40 | 107 | 33,6 | −1,74 | −186,20 | −0,19 | 0,99 | 5,52 | 214,00 | nein | ja | nicht bestanden | 20:00 |
| EVR | OF-2 | OF-2-N80 | profil_fenster=80, zone_atr=0.75 | 26 | 46,2 | +113,94 | +2 962,54 | +2,96 | 1,80 | 1,48 | 52,00 | nein | ja | nicht bestanden | 20:00 |
| FICO | OF-1 | OF-1-L20 | L=20 | 174 | 28,7 | −45,23 | −7 870,22 | −7,87 | 0,77 | 10,20 | 348,00 | nein | ja | nicht bestanden | 20:00 |
| FICO | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 46 | 30,4 | −155,12 | −7 135,73 | −7,14 | 0,46 | 9,10 | 92,00 | nein | ja | nicht bestanden | 20:00 |
| GATX | OF-1 | OF-1-L55 | L=55 | 97 | 30,9 | −32,51 | −3 153,36 | −3,15 | 0,76 | 5,81 | 194,00 | nein | ja | nicht bestanden | 20:00 |
| GGG | OF-1 | OF-1-L55 | L=55 | 99 | 29,3 | −13,94 | −1 380,35 | −1,38 | 0,88 | 3,06 | 244,15 | nein | ja | nicht bestanden | 20:00 |
| HLI | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 56 | 25,0 | −10,65 | −596,19 | −0,60 | 0,93 | 2,73 | 112,00 | nein | ja | nicht bestanden | 20:00 |
| HUBS | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 41 | 39,0 | +150,86 | +6 185,27 | +6,19 | 1,75 | 2,44 | 82,00 | ja | ja | **bestanden** | 20:00 |
| HUBS | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 31 | 22,6 | −73,76 | −2 286,47 | −2,29 | 0,71 | 2,78 | 62,00 | nein | ja | nicht bestanden | 20:00 |
| ICE | OF-2 | OF-2-N80 | profil_fenster=80, zone_atr=0.75 | 18 | 27,8 | −4,44 | −79,93 | −0,08 | 0,95 | 1,04 | 36,00 | nein | ja | nicht bestanden | 20:00 |
| IDXX | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 43 | 34,9 | +10,15 | +436,36 | +0,44 | 1,08 | 1,79 | 86,00 | nein | nein | nicht bestanden | 21:00 |
| JKS | OF-1 | OF-1-L55 | L=55 | 105 | 35,2 | +7,91 | +830,37 | +0,83 | 1,03 | 6,61 | 1 276,28 | nein | nein | nicht bestanden | 20:00 |
| KMX | OF-1 | OF-1-L40 | L=40 | 129 | 30,2 | −46,53 | −6 002,74 | −6,00 | 0,74 | 6,24 | 423,90 | nein | ja | nicht bestanden | 20:00 |
| KMX | OF-1 | OF-1-L55 | L=55 | 101 | 30,7 | −41,87 | −4 229,29 | −4,23 | 0,78 | 6,59 | 342,21 | nein | ja | nicht bestanden | 20:00 |
| LCII | OF-1 | OF-1-L20 | L=20 | 195 | 23,6 | −39,16 | −7 635,33 | −7,64 | 0,75 | 10,25 | 396,15 | nein | ja | nicht bestanden | 20:00 |
| MLM | OF-1 | OF-1-L20 | L=20 | 168 | 26,2 | −0,24 | −40,14 | −0,04 | 1,00 | 5,40 | 336,00 | nein | ja | nicht bestanden | 20:00 |
| MLM | OF-1 | OF-1-L55 | L=55 | 87 | 32,2 | +49,72 | +4 325,35 | +4,33 | 1,41 | 3,47 | 174,00 | nein | ja | nicht bestanden | 20:00 |
| MTN | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 32 | 31,2 | −23,48 | −751,29 | −0,75 | 0,86 | 3,02 | 64,00 | nein | ja | nicht bestanden | 20:00 |
| NTRS | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 55 | 23,6 | −18,64 | −1 025,08 | −1,03 | 0,83 | 1,82 | 114,16 | nein | ja | nicht bestanden | 21:00 |
| PCAR | OF-2 | OF-2-N80 | profil_fenster=80, zone_atr=0.75 | 35 | 40,0 | +22,68 | +793,92 | +0,79 | 1,20 | 2,22 | 70,67 | nein | nein | nicht bestanden | 21:00 |
| PM | OF-1 | OF-1-L40 | L=40 | 94 | 30,9 | −11,65 | −1 095,43 | −1,10 | 0,91 | 5,40 | 189,23 | nein | ja | nicht bestanden | 20:00 |
| PNW | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 52 | 26,9 | −31,57 | −1 641,82 | −1,64 | 0,69 | 1,68 | 115,68 | nein | ja | nicht bestanden | 20:00 |
| RBA | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 34 | 20,6 | −71,88 | −2 443,88 | −2,44 | 0,46 | 3,17 | 73,56 | nein | ja | nicht bestanden | 20:00 |
| ROK | OF-1 | OF-1-L20 | L=20 | 175 | 33,7 | +8,45 | +1 478,34 | +1,48 | 1,07 | 4,23 | 350,00 | nein | nein | nicht bestanden | 20:00 |
| ROK | OF-1 | OF-1-L40 | L=40 | 117 | 33,3 | +14,07 | +1 646,41 | +1,65 | 1,10 | 3,72 | 234,00 | nein | nein | nicht bestanden | 20:00 |
| ROP | OF-1 | OF-1-L20 | L=20 | 179 | 30,2 | +2,11 | +377,60 | +0,38 | 1,02 | 4,36 | 358,00 | nein | ja | nicht bestanden | 21:00 |
| ROP | OF-1 | OF-1-L40 | L=40 | 121 | 33,9 | +17,33 | +2 096,97 | +2,10 | 1,17 | 2,91 | 242,00 | ja | ja | **bestanden** | 21:00 |
| SHW | OF-1 | OF-1-L40 | L=40 | 119 | 32,8 | +12,71 | +1 512,53 | +1,51 | 1,12 | 2,35 | 238,00 | nein | nein | nicht bestanden | 20:00 |
| STLD | OF-1 | OF-1-L40 | L=40 | 110 | 30,9 | +21,41 | +2 355,41 | +2,36 | 1,13 | 3,81 | 220,00 | nein | ja | nicht bestanden | 21:00 |
| STLD | OF-1 | OF-1-L55 | L=55 | 89 | 28,1 | +9,91 | +882,21 | +0,88 | 1,06 | 3,60 | 178,00 | nein | nein | nicht bestanden | 21:00 |
| TDIV | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 27 | 25,9 | −19,25 | −519,88 | −0,52 | 0,78 | 1,39 | 60,34 | nein | ja | nicht bestanden | 20:00 |
| TSLA | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 66 | 30,3 | +43,36 | +2 861,70 | +2,86 | 1,18 | 6,66 | 132,00 | nein | ja | nicht bestanden | 21:00 |
| VOE | OF-2 | OF-2-N20 | profil_fenster=20, zone_atr=0.75 | 41 | 29,3 | −17,59 | −721,02 | −0,72 | 0,69 | 0,78 | 82,00 | nein | ja | nicht bestanden | 20:00 |
| XEL | OF-1 | OF-1-L40 | L=40 | 126 | 31,7 | −2,78 | −349,76 | −0,35 | 0,97 | 2,80 | 371,17 | nein | ja | nicht bestanden | 21:00 |
| XLC | OF-2 | OF-2-N40 | profil_fenster=40, zone_atr=0.75 | 40 | 45,0 | +45,28 | +1 811,04 | +1,81 | 1,66 | 0,94 | 84,75 | nein | ja | nicht bestanden | 21:00 |

### Die zwei bestandenen Kandidaten im Detail

- **HUBS, OF-2-N20** (`of2_lvn`, `profil_fenster=20`, `zone_atr=0.75`):
  41 Trades, Trefferquote 39,0 %, Erwartungswert +150,86 USD, Netto
  +6 185,27 USD, Rendite +6,19 %, PF 1,75, Sharpe 1,49, max. Drawdown 2,44 %,
  Gebühren 82,00 USD. Gegen Kaufen-und-Halten −70,17 % bestanden. Auch unter
  8×-Kosten blieb das Netto mit +3 250,08 USD positiv (Gebühren 656,00 USD,
  gedeckt); 2× +5 778,80 USD, 4× +4 941,01 USD.
- **ROP, OF-1-L40** (`of1_sweep`, `L=40`): 121 Trades, Trefferquote 33,9 %,
  Erwartungswert +17,33 USD, Netto +2 096,97 USD, Rendite +2,10 %, PF 1,17,
  Sharpe 0,66, max. Drawdown 2,91 %, Gebühren 242,00 USD. Gegen
  Kaufen-und-Halten −13,72 % bestanden. Die Gebührenbedingung 2×/4×/8× ist
  erfüllt (Gebühren 484,00/968,00/1 936,00 USD, jeweils durch `|Netto|`
  gedeckt), das Netto selbst wird bei 4× und 8× aber negativ (−1 586,30 bzw.
  −6 203,13 USD). Beide Kandidaten bestanden die Rentabilitätsmarke gegen ein
  negatives Kaufen-und-Halten; das ist kein Nachweis für einen positiven Markt.

## 3. Familienbild

| Familie | n | k | Symbole mit bestandenem Kandidaten | Bestehensquote | Wilson-Untergrenze 95 % | Bedingungen (≥10 Symbole / ≥5 % / Wilson ≥2,5 %) | Status |
|---|---:|---:|---:|---:|---:|---|---|
| OF-1 | 24 | 1 | 1 | 4,17 % | 0,74 % | nein / nein / nein | **nicht bestätigt** |
| OF-2 | 20 | 1 | 1 | 5,00 % | 0,89 % | nein / ja / nein | **nicht bestätigt** |
| **Gesamt** | **44** | **2** | **2** | **4,55 %** | – | – | **beide Familien nicht bestätigt** |

| Familie | Trades Entwicklung | Netto Entwicklung | EW Entwicklung | Trades Holdout | Netto Holdout | EW Holdout | ΔNetto | ΔEW |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OF-1 | 2 624 | +120 061,59 | +45,76 | 2 987 | −8 254,43 | −2,76 | −128 316,02 | −48,52 |
| OF-2 | 756 | +49 288,73 | +65,20 | 791 | −3 257,19 | −4,12 | −52 545,92 | −69,31 |
| **Gesamt** | **3 380** | **+169 350,32** | **+50,10** | **3 778** | **−11 511,62** | **−3,05** | **−180 861,94** | **−53,15** |

- **Was die Öffnung über die Familien aussagt:** Beide Familien verfehlen die
  vorab festgelegte Bestätigungsschwelle deutlich. OF-1 kommt auf 1 bestandenen
  von 24 Kandidaten (1 Symbol), verfehlt alle drei Bedingungen; OF-2 erreicht
  mit 1 von 20 zwar die 5-%-Quote, scheitert aber an mindestens 10 Symbolen und
  an der Wilson-Untergrenze (0,89 % < 2,5 %). Ein einzelner Treffer je Familie
  ist kein Familienbeleg.
- **Entwicklung gegen Holdout:** Der gebundene Entwicklungsvorsprung dreht im
  Holdout vollständig ins Negative: +169 350,32 USD auf −11 511,62 USD, der
  Erwartungswert je Trade von +50,10 USD auf −3,05 USD. 20 der 44 Kandidaten
  hatten ein positives Holdout-Netto, aber nur 2 erfüllten alle Richter-Gates;
  die Kostenbedingung allein (35 von 44 bestanden) ist kein Qualitätsnachweis.

## 4. Schattenbuch

Das Schattenbuch wurde für die 44 Kandidaten wie im Testplan vorgesehen
eingefroren (OF-1 24, OF-2 20; Regeln unverändert: mindestens 25 Trades, PF
≥ 1,15, 6 Monate, Benchmark Kaufen-und-Halten). Alle 44 wurden bewertet und
stehen auf **Status `offen`**, mit **0 Schatten-Trades**, ohne Order. Das
Daten-Gate ist gesperrt, weil für die H1-Kandidaten keine H1-Kerzendatei in der
Datenbank vorliegt (Beispielmeldung: „Daten-Gate gesperrt: Für ADBE H1 fehlt
eine Datenakte.; keine Auswertung.“). Es wurden keine Daten, Regeln oder
Risikogrenzen dafür verändert.

## 5. Verbrauchte Öffnungen und Zwischenfall

- **Verbrauch:** 1 Öffnungswelle; 44 Protokollzeilen, je Kandidat genau 1
  (Budget 1, Rest 0); keine Mehrfachöffnung; weitere Öffnungen gesperrt.
  Datenbank nach Abschluss (read-only geprüft): 44 Holdout-Zugriffe (alle OF,
  alle mit Validierung verknüpft, 1 Lauf), 49 Validierungen (5 alt + 44 neu),
  49 Schattenkandidaten (5 alt + 44 neu), 3 354 Experimente unverändert.
- **Zwischenfall beim ersten Lauf (transparent):** Der erste Öffnungslauf
  schrieb 3 Protokollzeilen (ADBE, ADI, AMP). ADBE und ADI wurden vollständig
  validiert und ins Schattenbuch aufgenommen; bei AMP war die Richterrechnung
  bereits „abgelehnt“, aber die Validierung fehlte noch, als der Lauf an einer
  zu strengen Annahme im Kostentest abbrach (Tradezahl bei 8×-Kosten weicht
  ab; die Annahme gleicher Tradezahlen war unzulässig, der Kostentest wurde
  korrigiert). Die verbleibenden 41 Kandidaten waren zu diesem Zeitpunkt noch
  nicht geöffnet. Der zweite Lauf setzte dieselbe Welle fort, ohne ADBE, ADI
  oder AMP erneut über `pruefe_holdout` zu öffnen: AMP wurde aus der
  vorhandenen Protokollzeile und dem deterministischen Backtest auf demselben
  Holdout-Fenster nachvalidiert, die übrigen 41 erhielten je genau eine neue
  Protokollzeile. Ein dritter Lauf erzeugte nur noch die Berichte aus den
  vorhandenen 44 Zeilen (0 neue Öffnungen). Ergebnis: 44 Kandidaten, je genau
  1 Protokollzeile und 1 Validierung, 0 Mehrfachöffnungen; die eine
  Öffnungswelle ist verbraucht. Dieser Ablauf und die Korrektur sind im
  Öffnungsbericht und im Rohdatenbericht strukturiert unter
  `verlauf.historische_phasen` (Erstlauf, Fortsetzung, Berichtslauf) sowie in
  der Öffnungs-Markdowndatei festgehalten; die konkreten Richter-Ablehnungsgründe
  je Kandidat stehen dort zusätzlich in einer eigenen Tabelle.

## 6. Folgerung

Die einmalige Holdout-Öffnung bestätigt **keine** der beiden Familien. Nur
HUBS (OF-2-N20) und ROP (OF-1-L40) bestehen alle Richter-Gates und die
Kostenbedingung; das sind 2 von 44 Kandidaten auf 2 Symbolen, zu wenig für die
Familienbestätigung und für OF-1/OF-2 insgesamt ein deutlicher Rückschritt
gegenüber der Entwicklung. Die Familien sind damit für diese Datenbasis
geschlossen: keine Regel- oder Parameteränderung, kein Nachziehen, keine neuen
Kandidaten, Seite B bleibt zu. Das Schattenbuch läuft für die 44 Kandidaten
weiter als reine Beobachtung (Status offen, 0 Trades, Daten-Gate gesperrt);
Paper only, `order_freigabe = false`. Die eine freigegebene Öffnung ist
verbraucht.

## 7. Bindungen und Artefakte

- Auswahl: `artifacts/paper-testplan/of-holdout-auswahl.json`
  (`ab820ee3…`) und `.md` (`00dbdaf0…`), Sidecar
  `artifacts/paper-testplan/of-holdout-auswahl.sha256`.
- Rohdaten: `artifacts/paper-testplan/of-holdout-rohdaten.json` SHA-256
  `1d95e4ffa15cd4726476e0396d1a218b5d591ec6200454e475684c3c08789881`
  (165 Gewinner geführt: 44 geöffnet, 121 nicht geöffnet).
- Holdout-Ergebnisse: `artifacts/paper-testplan/of-holdout-ergebnisse.json`
  SHA-256 `1940171a76df4dc07227c8744ff839aff8c8f88199b75a79fd196343049af4cb`.
- Familienbestätigung: `artifacts/paper-testplan/of-holdout-familienbestaetigung.json`
  SHA-256 `b79654363da93e3cfb22ee81c11fd1408bbd4f8af1afc94b0b44da53d1db85a7`
  und `.md` SHA-256
  `ec1cc8f54ee833707863642a2a7a013e6df6fa9027393d36276696d5d565e2cf`.
- Öffnungsbericht: `artifacts/paper-testplan/of-holdout-oeffnung.json`
  SHA-256 `f9074b856e29b05dce24879533f3f1186cac53d33e1d6e1a4551efcaabef0725`
  und `.md` SHA-256
  `1f28b4b52288a1dbb50e8657f1f469f86c885e422cb0b652a4898561ebfa77dd`.
- Werkzeug: `scripts/of_holdout.py` (Vorprüfung, einmalige Öffnung,
  Fortsetzung derselben Welle, Schattenbuchstart, Berichte), fokussierte
  Tests: `tests/test_of_holdout.py`.
- Unveränderte Bausteine: `orakel/holdout.py`, `orakel/holdout_ergebnisse.py`,
  `orakel/familienbestaetigung.py`, `orakel/schattenbuch.py`,
  `orakel/kern/judge.py`, `config.toml`; Seite B und alter 8-Symbol-Holdout
  unberührt.
