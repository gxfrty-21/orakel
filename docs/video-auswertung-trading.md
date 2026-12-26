# Video-Auswertung: Trading und Markt

**Stand:** 24. Dezember 2026

**Grundlage:** Zwei Lieferungen. **Teil 1 (22. Dezember 2026):** 16
bereitgestellte Links (11 Instagram, 5 TikTok); die übrigen 6 Videos stehen in
[Video-Auswertung Millionaire](video-auswertung-millionaire.md).
**Teil 2 (24. Dezember 2026):** 12 neue Links in dieser Datei; die übrigen 15
stehen in [Video-Auswertung Millionaire](video-auswertung-millionaire.md).

**Wichtige Hinweise:**

- Dieses Projekt handelt ausschliesslich **Paper**. Die Auswertung ist keine
  Anlageberatung und keine Aufforderung zu echten Trades, Prop-Firm-Käufen
  oder Ausgaben.
- Alle Zahlen, Gewinne, Trefferquoten und Produktangaben sind Angaben der
  jeweiligen Creator. Sie sind nicht unabhängig nachgerechnet, sofern nicht
  ausdrücklich etwas anderes steht.
- In Teil 1 waren bei Instagram Seitentext, Caption, Kommentare und
  Vorschaubild abrufbar, aber kein Transkript und kein Bewegtbild-Audio; bei
  TikTok waren Seite, Beschreibung und automatische Untertitel (WebVTT)
  abrufbar. In Teil 2 wurden alle 8 Reels zusätzlich als Video geladen, mit
  einer lokalen Spracherkennung (faster-whisper, Modell small) transkribiert
  und über 9 Standbilder geprüft; die 4 Foto-/Karussellbeiträge wurden über
  Caption, Kommentare und Bilder in voller Auflösung ausgewertet. Die
  Quellenlage steht in jedem Eintrag.

## Themenüberblick

| Themenfeld | Videos |
| --- | --- |
| Prop-Firm-Mathematik und Risikogeometrie | 3 TikTok: deltatrendtrading, thetradersimple, mulhamtrading_1 |
| Orderflow, Absorption und HVN/LVN | 6 Instagram: ayaantrades, dr1bex (5 Beiträge) |
| Optionen, GEX, IV Walls und Volatilität | 2 TikTok: aleks_rosme, thatonequant; 3 Instagram: atraintrades, chaser_nq, derivativesguy |
| Methodik, Chartbegriffe und Agenten-Desk | 2 Instagram: traders.flow, italian_founder |

## 1. Prop-Firm-Mathematik und Risikogeometrie

### 1.1 deltatrendtrading — „Prop-Firm-Konten als strukturiertes Produkt“ (TikTok YNWu7t8Ua)

**Link:** [TikTok-Kurzlink](https://vm.tiktok.com/YNWu7t8Ua/) ·
[kanonische URL](https://www.tiktok.com/@deltatrendtrading/video/7614624974267059486)

**Format und öffentliche Zahlen:** 9:07 min (547 s), 362.200 Plays,
30.800 Likes, 2.969 Shares, 357 Kommentare, 15.427 Saves.

**Quellenlage:** TikTok-Seite und Beschreibung abrufbar; automatisches
Untertitel-Transkript (ASR) über die WebVTT-Untertitel der Seite vollständig
geladen. Der Kurzlink war über den ersten Web-Abruf vorübergehend nicht
erreichbar; die kanonische URL und das Seiten-JSON wurden anschliessend
erfolgreich abgerufen.

**Kernaussagen und Daten:**

- Prop-Firm-Konten sollen wie ein **strukturiertes Produkt** über Challenge,
  Finanzierung und Auszahlung modelliert werden. Der Verlust sei auf die
  bezahlten Challenge- und Aktivierungsgebühren begrenzt; Gewinne auf dem
  finanzierten Konto seien dagegen realisierbar. Das nennt er eine **konvexe
  Auszahlungsstruktur**.
- Auf sehr liquiden Futures sei echtes Alpha selten. Positive Netto-Erwartung
  über den gesamten Prop-Firm-Zyklus sei trotzdem möglich, auch mit einer
  Strategie mit null oder niedriger Erwartung pro Trade.
- Falsches Risikoprofil für diese Konten: Top-/Bottom-Tick-Ansätze mit sehr
  engem Stop, weitem Ziel und niedriger Trefferquote.
- Monte-Carlo-Simulation mit Null-EW-Spielstrategien: 4R bei 20 % Trefferquote
  führt zu **37 % Bestehen und 63 % Scheitern**; 3R bei 25 % verbessert die
  Passquote um etwa 1 Prozentpunkt, 2R bei 33 % um etwa 2 Prozentpunkte.
  Höhere Trefferquote mit kleinerem R und breiterem Stop erhöht die
  Bestehensquote deutlich; ein noch breiterer Stop mit 75 % Trefferquote
  bleibt nahezu gleich.
- Eine Opening-Range-Breakout-Strategie mit hoher Trefferquote und leicht
  positivem EW erreichte im Modell etwa **50 % Passquote**. Als Vergleich nennt
  er eine Topstep-Statistik von 2024 mit **12,4 %** bestehenden Tradern. Er
  behauptet, damit live über die API etwa 50 % der Challenges bestanden zu
  haben; seine eigene Challenge habe er im ersten Versuch in der minimalen
  Anzahl Tage bestanden, mit einer modellierten Bestehenswahrscheinlichkeit
  von über 90 %.
- Für die finanzierte Phase müsse die Risikogeometrie anders gewählt werden.
  Im Beispiel nennt er etwa **9.000 $ durchschnittliche Auszahlung pro
  bestandenem Konto**. Im pessimistischen Fall kosteten Challenge und
  Aktivierung im Schnitt etwa **300 $** bis zu einem aktiven Konto; bei rund
  8.900 $ Auszahlung bleiben rund **8.600 $ netto** nach Gebühren.
- Am Ende bewirbt er die Warteliste von „Quant PAD“.

**Nutzen und Übertrag:**

- Challenge, Aktivierung und finanzierte Phase als **einen** Simulationslauf
  modellieren, nicht nur die Passquote der Challenge.
- Risikogeometrie getrennt optimieren: in der Challenge eher hohe Trefferquote
  und geringe Varianz; auf dem finanzierten Konto die Auszahlungsstruktur und
  das Risiko pro Trade prüfen.
- Gebühren, Fehlversuche, Aktivierung und Regeln in die Netto-EW-Rechnung
  aufnehmen. Für Orakel als Paper-Simulation mit klar dokumentierten
  Annahmen umsetzbar; keine Broker-Anbindung.

**Grenzen:**

- Weder Code noch Simulationsdaten noch die exakten Kontoregeln werden
  gezeigt. Die 8.600 $ netto sind ein Creator-Beispiel, kein unabhängiger
  Nachweis.
- Prop-Firmen können Regeln, Auszahlungsgrenzen oder Gegenparteirisiken
  ändern; Modellannahmen müssen dagegen stressgetestet werden.
- Die Schlussaussage ist zugleich Werbung für ein eigenes Produkt.

### 1.2 thetradersimple — Risiko am Drawdown statt an der Kontogrösse (TikTok YN7uL211R)

**Link:** [TikTok-Kurzlink](https://vm.tiktok.com/YN7uL211R/) ·
[kanonische URL](https://www.tiktok.com/@thetradersimple/video/7512940227955084575)

**Format und öffentliche Zahlen:** 1:19 min (79 s), 292.500 Plays,
13.900 Likes, 984 Shares, 295 Kommentare, 6.084 Saves.

**Quellenlage:** TikTok-Seite, Beschreibung und automatisches
Untertitel-Transkript (ASR) vollständig geladen; der Kurzlink war beim ersten
Web-Abruf vorübergehend nicht erreichbar und wurde über die kanonische URL
nachgeholt.

**Kernaussagen und Daten:**

- Viele kaufen ein 50.000-$-Challenge-Konto (Beispiel: Apex Trader Funding)
  und denken, sie hätten 50.000 $ Risikokapital. Der maximale Drawdown liege
  aber bei etwa **2.500 bis 3.000 $**. Wer 2.500 $ verliert, verliert das
  Konto.
- Wer 1 % des Nominalkontos riskiert, riskiert **500 $ pro Trade** und kann
  nur etwa **4 Verluste in Folge** verkraften.
- Er riskiert stattdessen **5 % des maximalen Drawdowns**, also **125 $ pro
  Trade**, und kann damit rechnerisch **20 Verluste in Folge** aushalten,
  bevor das Konto fällt.

**Nutzen und Übertrag:**

- Die Risikoeinheit aus dem **Drawdown** ableiten, nicht aus der beworbenen
  Kontogrösse. Formel: Risiko pro Trade = gewünschter Prozentsatz des
  Drawdowns; maximale Verlustserie = 1 / Risikoanteil.
- Diese Sicht in Risikokennzahlen und Warnschwellen für Paper-Konten
  übernehmen. Zusätzlich Daily-Loss-Limits und trailing Drawdown prüfen.

**Grenzen:**

- Einfache Faustregel; sie macht eine Strategie nicht profitabel. 20 Verluste
  in Folge sind bei negativer Erwartung möglich.
- Die Zahlen unterscheiden sich je nach Prop-Firma, Kontotyp und Regelwerk.

### 1.3 mulhamtrading_1 — Die fünf Teile der Prop-Firm-Mathematik (TikTok YN7uFwByA)

**Link:** [TikTok-Kurzlink](https://vm.tiktok.com/YN7uFwByA/) ·
[kanonische URL](https://www.tiktok.com/@mulhamtrading_1/video/7684413459735399702)

**Format und öffentliche Zahlen:** 22:52 min (1372 s), 191.400 Plays,
14.700 Likes, 1.541 Shares, 75 Kommentare, 9.777 Saves.

**Quellenlage:** TikTok-Seite und Hashtag-Beschreibung abrufbar; automatisches
Untertitel-Transkript (ASR) vollständig geladen. Das Video bewirbt am Ende
seine Community (im ASR-Transkript ungefähr als „Age School“ zu verstehen;
Schreibweise unsicher) und ein Ein-Wochen-Setup.

**Kernaussagen und Daten:**

1. **Konto:** Bei einem 50.000-$-Futures-Konto seien nur **2.000 $ Drawdown**
   das echte Risikokapital, nicht 50.000 $. Ziel seien +3.000 $ (6 %), also
   müsse man **1,50 $ gewinnen für jeden 1 $ erlaubten Verlust**. Bei einem
   100.000-$-Forex-Konto seien 10.000 $ Drawdown der reale Spielraum; dort
   gebe es oft zwei Phasen, Daily-Loss-Limits und andere Regeln. Statischer
   Drawdown bleibt fest; trailing Drawdown wandert mit; intraday trailing ist
   aggressiver als End-of-Day-Trailing.
2. **Edge:** Die Reihenfolge der Trades entscheidet. Derselbe Trade-Satz mit
   6 Gewinnern und 4 Verlierern kann bestehen oder scheitern, je nachdem, ob
   zuerst die Gewinner oder die Verlierer kommen. Erwartungswert = Trefferquote
   × durchschnittlicher Gewinn − Verlustquote × durchschnittlicher Verlust.
   Break-even-Trefferquote: 50 % bei 1:1, 33 % bei 2:1, 25 % bei 3:1.
   Drei Strategien mit gleichem EW bestehen im Beispiel zu **68 %, 57 % und
   42 %**. Die Wahrscheinlichkeit für vier Verluste in Folge beträgt bei 45 %
   Trefferquote rund **9,2 %**, bei 55 % rund **4,1 %**, bei 65 % rund
   **1,5 %** (jeweils (1 − Trefferquote)^4).
3. **Grösse:** Zu kleines Risiko erreicht das Ziel nie, zu grosses Risiko
   zerstört das Konto vor dem Edge. Beispiele aus dem Video: 40 %
   Trefferquote mit 4 % Risiko pro Trade führt zu nur **3 % Passquote**; 50 %
   Trefferquote mit 0,5 % Risiko zu **41 %**; selbst 90 % Trefferquote mit 4 %
   Risiko bestehen nur zu **56 %**. Bei 55 % Trefferquote und 1:1 sind mit
   0,75 % Risiko unter 50 Trades bis zur Grenze nötig, ab etwa 1,75 % fast
   keine mehr. Tabelle: 60 % Trefferquote und 3:1 bestehen zu 100 %, 95 % und
   79 % bei 0,5 %, 1 % und 2 % Risiko. Eine Break-even-Strategie mit 50 % und
   1:1 besteht in allen Risikogrössen zu etwa 40 %; Risikogrösse kann keinen
   Edge erzeugen. Bei 40 % und 1:1 steigt die Passquote mit dem Risiko von
   1 % auf 7 % auf 19 % – reines Glückstempo, keine Profitabilität.
4. **Regeln:** Daily Loss, maximaler Drawdown, Consistency-/Verteilungsregeln
   und trailing Drawdown senken die Passwahrscheinlichkeit schrittweise.
   Jede zusätzliche Regelgrenze verändert die erlaubten Pfade.
5. **Echter Return:** Beispiel mit 100 gekauften Challenges à 150 $ =
   15.000 $ Gebühren (das Transkript nennt akustisch „$50“, die Gesamtsumme
   von 15.000 $ ergibt aber 150 $ pro Challenge). 86 scheitern vor dem
   Funding, 14 erreichen die finanzierte Phase, 8 davon erreichen keine
   Auszahlung, nur 6 zahlen aus: 6 × 2.000 $ = 12.000 $. Unterm Strich
   **−3.000 $ bzw. −30 $ pro gekaufter Challenge**. Payout-Screenshots zeigen
   nicht die Kosten aller Fehlversuche.

**Nutzen und Übertrag:**

- Sehr gutes Prüfraster für Prop-Firm-Strategien: zuerst Konto und Regeln in
  Grenzen übersetzen, dann Trefferquote/Verhältnis, Positionsgrösse und
  Verteilungsregeln simulieren.
- Bestehenswahrscheinlichkeit und Profitabilität getrennt ausweisen. Eine
  hohe Passquote allein ist kein Edge.
- Die Endabrechnung (alle Challenges, alle Gebühren, alle Auszahlungen) als
  Pflichtkennzahl in eine Paper-Auswertung aufnehmen.

**Grenzen:**

- Alle Zahlen sind Creator-Beispiele ohne offenen Code oder unabhängige
  Prüfung; die ASR-Zahlen sind teils akustisch unklar.
- Das Video ist zugleich Werbung für die eigene Community. Deren Ergebnisse
  sind nicht unabhängig belegt.
- Die Regeln variieren stark zwischen Prop-Firmen; das Modell muss auf die
  konkreten Kontoregeln angepasst werden.

## 2. Orderflow, Absorption und HVN/LVN

### 2.1 ayaantrades — 720.000 Orderflow-Signale im Holdout-Test (Instagram DehPC_zgcrI)

**Link:** [Instagram](https://www.instagram.com/reel/DehPC_zgcrI/)

**Quellenlage:** Instagram-Seite, vollständige Caption und Vorschaubild
abrufbar; kein Transkript. Die Caption enthält die vollständige
Ergebnisliste. Veröffentlichung: 15. Oktober 2026.

**Kernaussagen und Daten:**

- **720.000 Signale** über **339 Tage** NQ-Futures-Daten. Die Regeln wurden in
  den ersten drei Monaten festgelegt (Vorschaubild: Januar bis März 2025) und
  auf **279 ungesehenen Tagen** getestet. Jedes Setup nutzte denselben
  **±10-Punkte-Exit**, zahlte **0,75 Punkte Kosten pro Trade** und musste eine
  Münzwurf-Baseline schlagen.
- Ergebnisse der getesteten Signale:

| Signal / Test | Trefferquote | Ergebnis laut Caption |
| --- | --- | --- |
| Delta-Divergenz | 48 % | – |
| Big Delta | 49 % | – |
| Stacked Imbalances | 49,8 % | −711.185 $ |
| Liquidity Sweeps | 49,6 % | −1,2 Mio. $ |
| Volume Bubbles (Whales folgen) | 48 % | – |
| Absorption | 49 % | – |
| Exhaustion Prints | 49,9 % | – |
| Fading des gestrigen POC | 51,7 % | verlor trotzdem Geld |

- Die **80-%-Regel** trat nur zu **41 %** auf, nicht zu 80 %. Unfinished Highs
  wurden zu **91 %** erneut besucht, Finished Highs zu **92 %**.
- **25 Signale: 24 verloren Geld nach Kosten.** Das eine profitable Signal
  machte **355 $ in 279 Tagen**.
- **142 Confluence-Kombinationen: 0 hielten stand.**
- Delta und Preis korrelieren in derselben Minute mit **0,63**; für die
  **nächste Minute** nur mit **0,01**.
- Fazit: Orderflow sagt die Bewegung nicht voraus, er **ist** die Bewegung.
  Orderflow sei ein Werkzeug, nicht allein eine Handelsstrategie.

**Nutzen und Übertrag:**

- Methodisch das wichtigste Video der Gruppe: Holdout strikt trennen,
  Transaktionskosten einrechnen, Münzwurf-Baseline verwenden und alle
  Kombinationen zählen. 142 Kombinationen mit 0 Treffern sind ein Warnsignal
  gegen Multiple Testing.
- Delta allein ist kein Prognosesignal. Orderflow sollte nur als Kontext für
  Preisreaktion, Level und Folgeverhalten dienen.
- Für Orakel: Testsample vorab festlegen, Kombinationen vorab registrieren,
  Kosten und Exit-Regeln fixieren und Ergebnisse ungefiltert berichten.

**Grenzen:**

- Ein Instrument (NQ), rund ein Jahr Daten, ein fester Exit und ein Creator-
  Bericht ohne offenen Code. Kommentare weisen auf die kurze Datenhistorie
  hin.
- Die Trefferquoten nahe 50 % zeigen, wie leicht man ohne Kosten und Holdout
  einen falschen Edge sieht; die Ergebnisse sind nicht unabhängig geprüft.

### 2.2 dr1bex — LVN: schneller Durchlauf oder Dreh an der Kante (Instagram DhJh5YCMA46)

**Link:** [Instagram](https://www.instagram.com/reel/DhJh5YCMA46/)

**Quellenlage:** Instagram-Seite und vollständige Caption abrufbar; kein
Transkript. Veröffentlichung: 19. Dezember 2026.

**Kernaussagen und Daten:**

- **LVN = Low Volume Node**: ein Preisbereich, in dem sehr wenig gehandelt
  wurde. Der Preis bleibt dort nicht gern: Er läuft entweder schnell durch
  oder dreht an der Kante.
- **9. Dezember, 09:48 ET:** 137 verkauft an der Kante des LVN auf seinem
  Chart, danach drehte der Preis. Long mit 1 NQ, Stop unter dem Level.
- **23 Minuten später: +3.710 $.**

**Nutzen und Übertrag:**

- LVN als Reaktionszone behandeln, nicht als Selbstläufer: schnelle
  Bewegung durch die Zone oder Umkehr an der Kante mit definiertem Stop
  darunter.
- Für Orakel als Hypothese formulieren und mit Orderflow-/Volumenprofil-Daten
  testen: Reaktion an LVN-Kanten, Invalidation unterhalb der Kante,
  realistische Kosten.

**Grenzen:**

- Ein einzelner Trade, keine R-Angabe, keine Kosten, kein Regelwerk. Am Ende
  bewirbt er seine Indikatoren („link in bio“).

### 2.3 dr1bex — Falscher Short im HVN: echte Käufer steigen höher (Instagram DhMCP9agbkL)

**Link:** [Instagram](https://www.instagram.com/reel/DhMCP9agbkL/)

**Quellenlage:** Instagram-Seite und vollständige Caption abrufbar; kein
Transkript. Veröffentlichung: 20. Dezember 2026.

**Kernaussagen und Daten:**

- **9. Dezember:** 146 gekauft in einen HVN, der Preis stockte, daraufhin
  Short. Danach kauften **313 höher** und der Preis ging mit ihnen. Das sei
  keine Absorption gewesen, sondern **echte Käufer**.
- Stop: **−350 $ auf 1 NQ**. **44 Minuten später** erreichte der Preis sein
  Ziel – ohne ihn.
- Lehre: Das Level war richtig, der Moment nicht. „When they keep buying
  higher, get out.“

**Nutzen und Übertrag:**

- Absorption und Initiative-Kauf sauber unterscheiden: Wenn nach dem
  anfänglichen Stocken höhere Käufe folgen und der Preis steigt, ist die
  Short-These invalidiert.
- Als konkrete Abbruchregel für ein Paper-Trade-Journal notieren: bei
  weitersteigenden Käufern über dem Level raus, bevor der Stop getriggert
  wird.

**Grenzen:**

- Ein Trade, keine Statistik, kein vollständiges Regelwerk; Indikator-Werbung.

### 2.4 dr1bex — 824 Lots am Hoch waren keine Absorption (Instagram DhD1_OigINn)

**Link:** [Instagram](https://www.instagram.com/reel/DhD1_OigINn/)

**Quellenlage:** Instagram-Seite, vollständige Caption und Vorschaubild
abrufbar; kein Transkript. Veröffentlichung: 17. Dezember 2026.

**Kernaussagen und Daten:**

- 824 Lots hoben das Hoch; er las das als Absorption. Seine Antwort im
  Video: **„I was wrong.“**
- **121 und 140 kauften oberhalb**, der Stop wurde ausgelöst: **−505 $**.
- **13 Minuten später** kauften **243 dasselbe Level**, und diesmal kam kein
  grosser Käufer darüber: erneut Short, **+905 $ auf 1 NQ**.

**Nutzen und Übertrag:**

- Grosses Volumen am Hoch ist nicht automatisch Absorption. Entscheidend ist,
  ob danach weiter oberhalb gekauft wird.
- Derselbe Preisbereich kann später funktionieren, wenn die Reaktion
  darüber ausbleibt. Stop-Disziplin und ein sauberer Wiedereinstieg sind Teil
  der Lehre.

**Grenzen:**

- Ein einzelner Fall; die Formulierung „121 und 140“ ist ohne Transkript
  nicht näher erklärt. Keine Level, kein Zeitrahmen, keine Kosten; Indikator-
  Werbung.

### 2.5 dr1bex — Delta +172, aber Kerze schliesst am Tief (Instagram DhGaxmizP67)

**Link:** [Instagram](https://www.instagram.com/reel/DhGaxmizP67/)

**Quellenlage:** Instagram-Seite und vollständige Caption abrufbar; kein
Transkript. Veröffentlichung: 18. Dezember 2026.

**Kernaussagen und Daten:**

- **17. August, 09:31 ET:** Delta **+172**, also mehr Kauf als Verkauf – aber
  die Kerze schloss am Tief.
- **843 Käufer** kauften in einen HVN, und jemand verkaufte an jeden von
  ihnen. Das sei Absorption gewesen.
- Short auf **1 NQ**, **+650 $ in etwa einer Minute**.
- Merksatz: **Delta zeigt, wer drückt; der Preis zeigt, wer gewinnt.** Am Ende
  wirbt er für einen kostenlosen NQ-Orderflow-Kurs mit 10 Lektionen.

**Nutzen und Übertrag:**

- Delta-Signal allein reicht nicht: Kerzenschluss, Level und Reaktion der
  Gegenseite sind entscheidend. Wenn viele Käufer den Preis nicht heben,
  absorbiert die Gegenseite.
- Als Feature-Idee für Orakel: Delta, Preisänderung, Kerzenlage und
  Level-Nähe gemeinsam prüfen; nicht aus einem einzelnen Delta-Wert handeln.

**Grenzen:**

- Ein Trade, keine Statistik, keine Kosten, kein Stop; Kurs-Werbung.
  Die Studie von ayaantrades zeigt, dass Absorption allein im Holdout keinen
  Edge lieferte.

### 2.6 dr1bex — Delta −127, aber Kerze schliesst nahe Hoch (Instagram DhMJBu-tYjM)

**Link:** [Instagram](https://www.instagram.com/reel/DhMJBu-tYjM/)

**Quellenlage:** Instagram-Seite und vollständige Caption abrufbar; kein
Transkript. Veröffentlichung: 20. Dezember 2026.

**Kernaussagen und Daten:**

- **21. September:** Delta **−127**, mehr Verkauf als Kauf – aber die Kerze
  schloss nahe ihrem Hoch.
- **253 verkauft in einen HVN in den ersten zwei Sekunden**, und jemand kaufte
  jeden einzelnen davon. Das sei Absorption gewesen.
- Long auf **1 NQ**: **+1.110 $ in 10 Minuten**. Erneut: Delta zeigt, wer
  drückt; Preis zeigt, wer gewinnt.

**Nutzen und Übertrag:**

- Spiegelbild zum vorherigen Fall: Wenn viele Verkäufe den Preis nicht nach
  unten bringen und die Kerze hoch schliesst, kann Absorption vorliegen.
- Als Hypothese für ein systematisches Paper-Testing formulieren: hohes
  Volumen in HVN, starkes negatives Delta, aber stabile oder steigende
  Kerze; danach Follow-through prüfen.

**Grenzen:**

- Ein Trade, keine Statistik, keine Kosten; Indikator-Werbung. Die Aussage
  „Preis zeigt, wer gewinnt“ ist plausibel, aber ohne Holdout-Test kein Edge.

## 3. Optionen, GEX, IV Walls und Volatilität

### 3.1 aleks_rosme — GEX, SPX-Reclaim und 3,74R auf NQ (TikTok YNWuWvpDp)

**Link:** [TikTok-Kurzlink](https://vm.tiktok.com/YNWuWvpDp/) ·
[kanonische URL](https://www.tiktok.com/@aleks_rosme/video/7721794085563976982)

**Format und öffentliche Zahlen:** 44 s, 6.740 Plays, 760 Likes, 57 Shares,
32 Kommentare, 141 Saves. Titel: „12/21 678QQQ GEX + Sold Puts SPX Reclaim =
3.74R Trade on NQ“.

**Quellenlage:** TikTok-Seite, Beschreibung und automatisches
Untertitel-Transkript (WebVTT) vollständig geladen.

**Kernaussagen und Daten:**

- SPX eröffnete in **negativer Gamma-Zone** mit grossen positiven GEX-Levels.
  Danach hielt der **7350-Pivot**.
- Aus dem Pre-Market-Plan: verkaufte Kunden-Puts; NDX-Calls wurden verkauft,
  was auf bearishe Stimmung hindeutete (Formulierungen aus dem Transkript,
  teilweise akustisch unklar).
- Nach dem **Bruch von 678 auf QQQ** zusammen mit der **täglichen Value Area**
  trat ein grosser aggressiver Verkäufer auf – das war seine Bestätigung für
  den Trade. Vorher hatte er einen kleinen Verlust genommen.

**Nutzen und Übertrag:**

- Mehrstufige Checkliste: Optionspositionierung (Gamma/GEX, Put-/Call-Flow),
  Index-Pivot, technischer Bruch mit Value Area und Tape-Bestätigung.
  Nicht sofort handeln, sondern auf die Bestätigung warten.
- Ein kleiner Verlust vor dem eigentlichen Setup ist psychologisch und
  risikoseitig getrennt zu behandeln.
- Für Orakel: GEX-/Gamma-Kontext als Filter oder Feature aufnehmen, aber
  Datenlizenz, Datenqualität und Holdout-Test zuerst klären.

**Grenzen:**

- 44-Sekunden-Anekdote mit einem Trade. Entry, Stop und Ziel werden im Text
  nicht genannt; nur die 3,74R stehen im Titel.
- Transkriptstellen sind unklar („sold customer puts“, „NDX calls got sold“);
  daraus keine festen Regeln ableiten.

### 3.2 thatonequant — Wie weit läuft der Preis? (TikTok YNWHFhbWr)

**Link:** [TikTok-Kurzlink](https://vm.tiktok.com/YNWHFhbWr/) ·
[kanonische URL](https://www.tiktok.com/@thatonequant/video/7720587866308398350)

**Format und öffentliche Zahlen:** 1:52 min (112 s), 49.500 Plays,
3.275 Likes, 434 Shares, 50 Kommentare, 1.746 Saves. Titel: „How Far Will
Price Go?“.

**Quellenlage:** TikTok-Seite, Beschreibung und automatisches
Untertitel-Transkript (ASR) vollständig geladen.

**Kernaussagen und Daten:**

- 4.150 ES-Stunden wurden mit der jeweils nächsten Stunde verglichen. Die
  **Richtung** war fast flach; nach den grössten Stunden schwankte die nächste
  etwa **doppelt so weit**.
- Normale Stunde: Über die letzten 60 Tage wurden die quadrierten Bewegungen
  gemittelt und die Wurzel gezogen – **19 Punkte**. Die aktuelle 46-Punkte-
  Bewegung war **2,42-mal normal**.
- Modell in Anlehnung an eine Nobelpreis-Idee aus der Quant-Finanz: Die
  quadrierte nächste Stundenbewegung = Basis + Gewicht × quadrierte aktuelle
  Bewegung. An alle bisherigen Stunden gefittet ergab das **1,82-mal die
  übliche Lunchtime-Bewegung**, also etwa **23 Punkte in beide Richtungen**.
- Für Wahrscheinlichkeiten wurden die letzten **600 Stunden** auf die heutige
  Breite skaliert: **21 %** schlossen über **6.795**. Ein Level zu **berühren**,
  sei etwa **doppelt so wahrscheinlich**, wie es zu **durchbrechen und dort zu
  schliessen**; jede Bahn, die ein Level berührt und darunter endet, habe ein
  Spiegelbild, das darüber endet.
- Karte für die nächste Stunde: **43 %** berühren 6.795, **37 %** berühren
  6.770; jeweils die Hälfte davon schliesst darüber. Szenario: Drop auf
  6.770, Rücklauf auf 6.795, Schluss dazwischen.
- Kalibrierung an **25.200 Calls**: Eine Gruppe mit modellierten **24 %** traf
  tatsächlich in **24 %** der Fälle ein.
- Lehre: Nach einem starken Move nicht nach der Richtung fragen, sondern
  nach der erwarteten Reichweite; Berühren und nachhaltiges Durchbrechen
  sind zwei verschiedene Ereignisse.

**Nutzen und Übertrag:**

- Volatilitäts-Clustering nutzen: grosse Bewegung erhöht die erwartete
  Bandbreite der nächsten Stunde, ohne eine Richtung zu prognostizieren.
- Getrennte Wahrscheinlichkeiten für **Touch** und **Close beyond** modellieren;
  das ist direkt für Ziele, Stop-Puffer und Erwartungswerte nutzbar.
- Kalibrierung (vorhergesagte vs. eingetretene Trefferquote) als Prüfschritt
  in Orakel aufnehmen, etwa mit rollierenden Quadratrenditen und einem
  ARCH-artigen Modell.

**Grenzen:**

- Ein Markt (ES), ein Beispieltag, keine offengelegte Formel oder Codebasis.
  Die Touch-/Close-Symmetrie ist eine Modellannahme, kein Naturgesetz.
- Kein Handelsregel-Backtest mit Kosten; die Werte 6.770/6.795 sind
  tagesaktuell und keine Prognose.

### 3.3 atraintrades — IV Walls im Turnier (Instagram DhGuTVbpjSb)

**Link:** [Instagram](https://www.instagram.com/reel/DhGuTVbpjSb/)

**Quellenlage:** Instagram-Seite, Caption und Vorschaubild abrufbar; kein
Transkript. Caption: „IV Walls were too good in the tournament“. Das
Vorschaubild zeigt „3rd out of 60.000+ people“ und eine Turnierrangliste.
Veröffentlichung: 18. Dezember 2026.

**Kernaussagen und Daten:**

- Laut Caption waren **IV Walls** im Turnier „zu gut“; das Vorschaubild nennt
  Platz **3 von über 60.000** Teilnehmern. Kommentare wiederholen meist nur
  „IV Walls“; ein Kommentar ist skeptisch gegenüber öffentlich geteilten
  Strategien.
- Im Beitrag selbst werden keine Regeln, Instrumente, Zeiträume oder Zahlen
  zur Trefferquote genannt.

**Externe Begriffseinordnung (nicht aus diesem Reel):**

- Andere öffentliche Beiträge von atraintrades verweisen auf „IV Walls“ als
  Indikator bzw. kostenlosen Guide, z. B.
  [dieser Beitrag](https://www.instagram.com/reel/Db90QKUADcM/). Ein externer
  Artikel von [TradeWellX](https://tradewellx.substack.com/p/iv-walls-peaks-density-graph-hacks)
  beschreibt IV Walls als optionsimplizierte Grenzen, an denen der Preis oft
  dreht, während ein Ausbruch darüber in eine Fortsetzung münden kann; IV
  Peaks wirken dort als Magnete. Das ist eine externe Erklärung und keine
  Bestätigung der Strategie des Reels.

**Nutzen und Übertrag:**

- Optionsimplizierte IV-Level als Kandidaten für Support/Resistenz und als
  Testhypothese für Orakel: Reaktion an der Wand vs. Ausbruch mit Trend-
  fortsetzung.
- Turnierplatz als social proof nur mit Vorbehalt; erst Regeln und Daten
  anfordern, dann backtesten.

**Grenzen:**

- Keine Strategie-Regeln, kein Track-Record, keine Kosten; der Turnierplatz
  ist nicht unabhängig geprüft. Es handelt sich zugleich um Werbung für einen
  Guide/Indikator.

### 3.4 chaser_nq — GEX-Levels in DeepCharts importieren (Instagram Db8tRm1P2bn)

**Link:** [Instagram](https://www.instagram.com/reel/Db8tRm1P2bn/)

**Quellenlage:** Instagram-Seite und Caption abrufbar; kein Transkript.
Veröffentlichung: 12. August 2026. Öffentliche Interaktion: 1.400 Likes,
100 Kommentare.

**Kernaussagen und Daten:**

- Viele Nutzer fragten, wie man **GEX-Levels in DeepCharts importiert**;
  deshalb erklärt er es in einem kurzen Video.
- Der Prompt sei in seinem kostenlosen Discord-Server **„THE PIT“** angepinnt
  (Link im Profil). Er kündigt an, möglicherweise auch die XML-Datei
  hochzuladen („@9:30“).
- Hashtags: DeepCharts, GEXRadar, GEX, Optionsflow, Daytrading. In den
  Kommentaren fragt jemand nach dem Lizenzschlüssel und ein Kommentar wirft
  ein, er lease Optionsdaten für die GEX-Berechnung auf einer
  Non-Professional-Lizenz (Vorwurf, nicht geprüft).

**Nutzen und Übertrag:**

- Idee: Externe GEX-Level aus einem Analysewerkzeug erzeugen und über
  Prompt/XML in die Charting-Plattform importieren. Für Orakel wäre ein
  sauberer GEX-Level-Import mit Datenquelle und Zeitstempel denkbar.
- Vor jeder Nutzung die **Datenlizenz** und die Berechnungsmethode klären;
  kostenloses Community-Prompt ist kein Ersatz für dokumentierte Daten.

**Grenzen:**

- Prompt und XML sind im Beitrag nicht enthalten; ohne Discord-Link im Profil
  nicht abrufbar. Keine Prüfung der GEX-Methodik oder Datenlizenz.

### 3.5 derivativesguy — Optionsressourcen und Lerndisziplin (Instagram DhDuE6QtbtY)

**Link:** [Instagram](https://www.instagram.com/reel/DhDuE6QtbtY/)

**Quellenlage:** Instagram-Seite, Caption und Vorschaubild abrufbar; kein
Transkript. Caption: „Everything I used to get proficient with options, which
allowed me to trade them with actual reasoning and purpose compared to
blindly buying/selling.“ Vorschaubild: „The options resources I actually
used“. Veröffentlichung: 17. Dezember 2026.

**Kernaussagen und Daten:**

- Der Beitrag verspricht die Ressourcen, mit denen er Optionshandel gelernt
  hat, um Optionsstrategien mit Begründung statt blindem Kaufen/Verkaufen
  einzusetzen. Die eigentliche Liste wird im Video genannt oder eingeblendet;
  ob gesprochen oder gezeigt, war über Seitentext, Embed und HTML nicht
  abrufbar, weil kein Transkript vorliegt.
- In den Kommentaren: „Resources“; ausserdem der Ratschlag, die **Griechen
  einzeln** mit kleiner Grösse zu lernen und zu **journalieren**, warum man
  jede Struktur gewählt hat, bevor man sich um P&L kümmert. Ein Kommentar
  kritisiert, dass Kalender-Payoff-Graphen schlecht dargestellt seien.

**Nutzen und Übertrag:**

- Lernprinzip übernehmen: erst Verständnis der Griechen und der Struktur,
  dann Positionsgrösse und P&L. Jede Optionsstruktur mit Begründung im
  Journal festhalten.
- Keine Ressourcenliste erfinden: Bücher, Kurse oder Tools werden in der
  abrufbaren Quelle nicht genannt.

**Grenzen:**

- Die angekündigte Ressourcenliste fehlt in allen abrufbaren Textquellen.
  Der Beitrag ist daher nur als Lernprinzip, nicht als Liste auswertbar.

## 4. Methodik, Chartbegriffe und Agenten-Desk

### 4.1 traders.flow — Aus gescheiterten Levels werden Einstiege (Instagram DhISA3ZAOBO)

**Link:** [Instagram](https://www.instagram.com/reel/DhISA3ZAOBO/)

**Quellenlage:** Instagram-Seite und Caption abrufbar; kein Transkript.
Veröffentlichung: 19. Dezember 2026.

**Kernaussagen und Daten:**

- Drei Zuordnungen, ein Prinzip:
  - **Order Block hält nicht → Breaker Block.**
  - **Fair Value Gap wird durchbrochen → Inverse Fair Value Gap.**
  - **Strukturelles Hoch wird abgeholt, Schlusskurs darunter → Liquidity Sweep.**
- Botschaft: Ein gescheitertes Level ist noch kein verlorener Trade; aus dem
  Scheitern kann ein Einstieg werden.

**Nutzen und Übertrag:**

- Saubere Begriffstaxonomie für Chartanalyse und Backtest-Hypothesen:
  Breaker, Inverse FVG und Liquidity Sweep als abgeleitete Zustände eines
  fehlgeschlagenen Levels formulieren.
- Für Orakel: Jeden Begriff mit objektiven Regeln (Level, Bruch, Schlusskurs,
  Volumen) definieren und getrennt testen; nicht als allgemeine Wahrheit
  übernehmen.

**Grenzen:**

- Keine Einstiegs-, Stop- oder Zielregeln, keine Trefferquoten, keine Daten.
  Reines Lehr-/Marketing-Reel.

### 4.2 italian_founder — Open-Source-Agenten-Desk „ath-quant-desk“ (Instagram DhFxAAFITbW)

**Link:** [Instagram](https://www.instagram.com/reel/DhFxAAFITbW/)

**Quellenlage:** Instagram-Seite und vollständige Caption abrufbar; kein
Transkript. Veröffentlichung: 18. Dezember 2026. Zusätzlich wurde das im
Beitrag genannte Open-Source-Repository am 22. Dezember 2026 auf GitHub
geprüft.

**Kernaussagen und Daten aus der Caption:**

- „99 % der Ideen, die du testest, scheitern.“ Die Aufgabe sei, genug Ideen
  schnell und ehrlich zu testen, um die wenigen zu finden, die halten.
- `ath-quant-desk` verteilt die Arbeit auf KI-Agenten:
  - **Scout, Designer, Analyst:** Idee aus Paper, Buch oder Notizen zu einer
    Strategie mit geschriebenen Regeln machen.
  - **Builder:** setzt die Regeln in Code um.
  - **Verifier:** prüft, dass Backtest-Trades den Regeln entsprechen und
    spätere Demo-Trades dem Backtest entsprechen.
  - **Quant:** führt alle Validierungsstufen aus, den Holdout zuletzt.
  - **Portfolio Manager:** hält neue Strategien zuerst in Demo, baut dann
    unkorrelierte Portfolios, die zur Margin passen.
  - **Prop Strategist:** vergleicht Prop-Firm-Pläne nach Netto-Erwartungswert.
  - **Head of Desk:** entscheidet, was als Nächstes erforscht wird, und
    schreibt den Wochenbericht.
- Open Source: Jeder Schritt lesbar, Rollen, Regeln und Risikolimits
  veränderbar. Kommentar „DESK“ liefert laut Caption Repo und Claude-Setup-
  Guide. Hinweis: Educational Content, keine Finanzberatung.

**Zusatzprüfung auf GitHub (22.12.2026):**

- Repository: [GiacomoGhi/ath-quant-desk](https://github.com/GiacomoGhi/ath-quant-desk),
  MIT-Lizenz, 179 Stars, angelegt am 10. November 2026, letzter Push am
  20. November 2026; Status laut README „early“.
- Das Repo enthält keine Trading-Engine, sondern Rollen, Playbooks,
  Ordnerprotokoll und Regeln als Markdown; gebaut auf AlgoTradingHub (MCP).
  Laut README gibt es neun Rollen; die Caption fasst sie in sieben Zeilen
  zusammen.
- Zentrale Regeln aus dem README: Die Plattform berechnet alle Statistiken;
  keine Rolle bewertet die eigene Arbeit; **Kriterien vor Ergebnissen**
  festschreiben; **Holdout versiegelt** (erste 80 % Entwicklung/Optimierung,
  letzte 20 % Holdout, einmal ausführen, bei Scheitern stilllegen); Forschung
  statt Brute-Force-Indikator-Mining; eine Idee = eine Strategie, jede
  Variante wird gezählt; nur Demo-Konten, echtes Geld entscheidet der Owner;
  Zahlen präzise berichten; alles loggen; Pipeline und Einstellungen nicht
  committen.

**Nutzen und Übertrag:**

- Sehr gutes Vorbild für Arbeitsteilung und Governance in Orakel: getrennte
  Rollen für Bauen, Prüfen, Validieren, Portfolio und Leitung; niemand
  bewertet die eigene Arbeit.
- Die Regeln „Kriterien vor Ergebnissen“ und „versiegelter Holdout“ sind
  direkt auf die Paper-Forschung übertragbar; die bestehende Paper-Sperre
  bleibt unangetastet.
- Prop-Strategist-Idee (Netto-EW-Vergleich von Prop-Plänen) passt zur
  Auswertung der Prop-Firm-Videos, darf aber nur in Papier/Simulation laufen.

**Grenzen:**

- Die Video-Caption ist eine Produkt-/Repo-Ankündigung; das Repo ist jung und
  nutzt einen externen MCP-Dienst. Die Architektur allein erzeugt keinen Edge.
- Keine Broker- oder Live-Handelsanbindung für Orakel übernehmen; die
  Projektgrenze bleibt Paper.

## 5. Was wir daraus konkret für Orakel mitnehmen

Der daraus abgeleitete Arbeitsplan steht in
[Paper-Testplan Trading-Videos](PAPER-TESTPLAN-TRADING-VIDEOS.md).

1. **Prop-Firm-Rechner als Paper-Simulation:** Drawdown statt Nominalkontogrösse
   als Risikobasis; Monte-Carlo über Challenge, Aktivierung und finanzierte
   Phase; Gebühren, Fehlversuche, Daily-Loss-, Consistency- und
   Trailing-Regeln sowie Auszahlungsgrenzen abbilden. Passquote und
   Profitabilität getrennt ausweisen.
2. **Holdout- und Disziplinregeln:** Kriterien vor jedem Test festschreiben;
   Holdout versiegelt und nur einmal auswerten; Kosten und feste Exits
   vorab definieren; alle Kombinationen und Fehlschläge zählen. Das Beispiel
   mit 142 Kombinationen und 0 Treffern ist die Messlatte gegen Overfitting.
3. **Orderflow nur als Kontext:** Delta, Absorption, HVN/LVN und
   Kerzenreaktion gemeinsam prüfen. Die Holdout-Studie zeigt: Einzelne
   Orderflow-Signale haben nach Kosten keinen belastbaren Vorteil; gleiche
   Minute korreliert Delta mit Preis (0,63), die Folgeminute praktisch nicht
   (0,01).
4. **Absorption und Moment unterscheiden:** Wenn Käufer weiter höher kaufen
   bzw. Verkäufer weiter tiefer drücken, ist die Absorptions-These invalidiert.
   Das als Regel für Paper-Trade-Abbruch und Journal dokumentieren.
5. **Volatilität statt Richtung prognostizieren:** Quadrierte Stundenrenditen
   für die erwartete nächste Bandbreite nutzen; Touch- und Close-beyond-
   Wahrscheinlichkeiten getrennt schätzen und regelmässig gegen die Realität
   kalibrieren. Das ist ein Kandidat für Risiko-, Ziel- und Stop-Puffer, nicht
   für ein Richtungssignal.
6. **Options-/GEX-Daten sauber anbinden:** GEX-, Gamma- und IV-Level als
   Filter oder Chartzonen nur mit dokumentierter Datenquelle, Lizenz und
   Zeitstempel nutzen. IV Walls und verkaufte Puts/Calls sind Hypothesen, die
   erst ein Holdout bestehen müssen.
7. **Agenten-Desk-Regeln:** Rollen trennen (Builder, Verifier, Quant,
   Portfolio Manager, Head of Desk), niemand bewertet eigene Arbeit,
   Kriterien vor Ergebnissen, Holdout versiegeln, nur Demo, alles loggen.
   Keine Broker-Anbindung; die Paper-Sperre bleibt unverändert.
8. **Trade-Journal:** Pro Trade Level, These, Bestätigung, Gegenbeweis,
   tatsächlichen Ausstiegsgrund und „rechter Level, falscher Moment“
   dokumentieren. Die dr1bex-Beispiele sind dafür gute Fallstudien, aber
   keine statistische Evidenz.

## 6. Quellenlage und nicht auswertbare Inhalte

- **Keine nicht erreichbaren Links in dieser Datei.** Alle 16 Videos wurden
  inhaltlich abgerufen. Die zwei TikTok-Kurzlinks `YNWu7t8Ua` und
  `YN7uL211R` waren über den ersten Web-Abruf vorübergehend nicht erreichbar;
  die kanonischen Seiten und die WebVTT-Untertitel wurden anschliessend
  erfolgreich geladen.
- **TikTok:** Alle 5 Videos wurden über Seite, Beschreibung und vollständige
  automatische Untertitel ausgewertet.
- **Instagram:** Alle 11 Beiträge wurden über Seitentext/Caption, Kommentare
  und Vorschaubild ausgewertet. Ein Transkript oder Bewegtbild-Audio war über
  Seite, Embed und HTML nicht abrufbar. Besonders dünn sind die textlichen
  Inhalte bei `DhGuTVbpjSb` (nur Caption plus Turnier-Cover), `DhDuE6QtbtY`
  (Ressourcenliste nicht als Transkript abrufbar), `Db8tRm1P2bn` (Prompt/XML
  nicht im Beitrag) und `DhISA3ZAOBO` (nur Begriffstaxonomie). Dort wurde
  nichts ergänzt oder erfunden; externe Hinweise sind ausdrücklich als solche
  markiert.
- Die Zahlen der Creator sind nicht unabhängig nachgerechnet. Die einzige
  externe Faktenprüfung in dieser Datei betrifft das GitHub-Repository
  `GiacomoGhi/ath-quant-desk` (Existenz, Lizenz, Rollen/Regeln im README);
  die TradeWellX-Erklärung zu IV Walls ist eine markierte externe
  Begriffseinordnung.

---

# Teil 2: Trading- und Markt-Videos vom 24. Dezember 2026

**Grundlage:** 12 bereitgestellte Links (8 Reels, 3 Foto-Beiträge, 1 Karussell
mit 5 Bildern). Alle 12 waren erreichbar. Die 8 Reels wurden als Video geladen,
mit faster-whisper (Modell small, CPU, int8) automatisch transkribiert und über
9 gleichmässig verteilte Standbilder geprüft; die Bildbeiträge wurden in voller
Auflösung gelesen. Captions, Kommentare und öffentliche Zahlen wurden am
24. Dezember 2026 abgerufen. Die Transkripte sind Maschinenoutput; einzelne
Hörfehler sind möglich und werden nur dort genannt, wo sie für die Aussage
wichtig sind. Alle Zahlen der Creator sind Angaben der Creator und nicht
unabhängig nachgerechnet, ausser sie sind ausdrücklich als extern geprüft
markiert.

## Themenüberblick

| Themenfeld | Beiträge |
| --- | --- |
| ICT/SMC-Chartmuster und Indikator-Setups | zoom_trader, some_icy_tea, ________jmw, atraintrades |
| Datenbeschaffung, Backtest-Praxis und Bots | show_the_working, matfinog, ladynwealth, erickjablonski |
| Quant-Methoden und Ausbildung | aryanbuildsai, quantguy_usa |
| Wettbewerb, Marktbeobachtung und Saisonalität | realdealzach, uniqunits.trading |

## 1. ICT/SMC-Chartmuster und Indikator-Setups

### 1.1 zoom_trader — ICT/SMC-Chartbeispiel mit Liquidity Sweep und HTF Order Block (Instagram DgaREbRTnow)

**Link:** [Instagram](https://www.instagram.com/p/DgaREbRTnow/)

**Format und öffentliche Zahlen:** Foto-Beitrag, 1. Dezember 2026; 1.080 ×
1.080 px; 4.985 Likes, 2 Kommentare (Seitenanzeige 24.12.2026).

**Quellenlage:** Seite, Caption, Kommentare und Bild in voller Auflösung
gelesen; kein Video/Transkript. Die Caption ist Werbung für eine Analysegruppe
und einen Kanal („Learn ICT and SMC“, Link im Profil).

**Kernaussagen und Daten:**

- Im Chart beschriftet: `Liquidity`, `Liq Swip`, `Mss`, `OF` (zweimal), `Liq`,
  `Idm`, `HTF Order Block`, `Bos`. Gemeint ist ein Short-Ablauf: Liquidität
  abholen, dann Strukturwechsel (MSS), Orderflow-/Order-Block-Zone, Einstieg
  im Retracement, Ziele an HTF-Order-Block und BOS.
- Eingezeichnet: Einstieg 1.30805, Stop 1.30928–1.30937 (rund 12–13 Pips),
  Zielzone 1.30150–1.30200 (rund 60–66 Pips). Aus den Linien ergibt sich ein
  R:R von etwa 4,6:1 bis 5:1. Das Währungspaar nennt der Beitrag nicht; die
  Skala um 1,30 passt zu EURUSD oder GBPUSD.
- Keine Trefferquote, keine Trade-Anzahl, kein Backtest.

**Nutzen und Übertrag auf Orakel:**

- Als Lehrbeispiel für die Reihenfolge „Sweep → Strukturwechsel → Retracement
  → Ziel“ brauchbar, aber kein Signal.
- Für Orakel nur als Paper-Hypothese testbar, wenn Zeiteinheit, Definition von
  MSS/BOS/Order Block, Entry-Trigger, Stop-Puffer und Ziel vorab feststehen.
  Das Bild ist ein einzelnes, nachträglich ausgewähltes Beispiel.

**Grenzen:**

- Lead-Magnet für eine kostenpflichtige Analysegruppe; keine Statistik.
- Begriffe wie `Idm` und `OF` sind nicht einheitlich definiert. Ohne Definition
  ist der Ablauf nicht reproduzierbar.

### 1.2 some_icy_tea — EURUSD-1-Minuten-Trade mit Sellside Run, Displacement und IRL/ERL (Instagram DhOMeQbRMNx)

**Link:** [Instagram](https://www.instagram.com/p/DhOMeQbRMNx/)

**Format und öffentliche Zahlen:** Foto-Beitrag, 21. Dezember 2026; 1.080 ×
983 px; 1.172 Likes, 12 Kommentare (Seitenanzeige 24.12.2026).

**Quellenlage:** Seite, Caption, Kommentare und Bild in voller Auflösung; kein
Video/Transkript.

**Kernaussagen und Daten:**

- Caption: „E R L — EURUSD 1min … Sellside ran, displacement up creating a LTF
  imbalance. With IRL and ERL as targets. New York Session Trade Entry using
  ICT Concepts.“
- Gemeint: Sellside-Liquidität wird abgeholt, dann Aufwärts-Displacement mit
  einer LTF-Imbalance (FVG); Ziele sind IRL (Internal Range Liquidity) und ERL
  (External Range Liquidity). Einstieg in der New-York-Session.
- Kommentare: Ein Nutzer fasst zusammen: „Sellside taken, displacement up,
  entry on the FVG retrace, IRL then ERL as targets.“ Andere fragen nach
  Scaling-out/Halten bis ERL. Ein Kommentar warnt, EURUSD sei nahe 1,0706 in
  mean-reverting Chop; das Displacement brauche Akzeptanz über der Range. Ein
  Broker-Werbekommentar ist nicht vom Creator.

**Nutzen und Übertrag auf Orakel:**

- Sauber beschreibbare ICT-Long-Hypothese: Sellside-Sweep → bullisches
  Displacement → FVG-Retracement → Teilziel IRL, Hauptziel ERL; Session-Filter
  New York. Als Paper-Testkandidat mit klaren FVG-/IRL-/ERL-Regeln geeignet.
- Der Warnhinweis aus den Kommentaren (Range/Chop) gehört als Filter in den
  Test: nur handeln, wenn Displacement die Range akzeptiert.

**Grenzen:**

- Ein einzelner Chart, keine Statistik, keine Exit-/Risikoregeln. Ob IRL/ERL
  vorher erkennbar waren, zeigt der Screenshot nicht.

### 1.3 ________jmw — Vier-Bausteine-Setup: Liquidity Sweep, BOS, FVG, Fibonacci (Instagram DhNpszpBtDf)

**Link:** [Instagram](https://www.instagram.com/reel/DhNpszpBtDf/)

**Format und öffentliche Zahlen:** Reel, 34,4 s, 21. Dezember 2026; 1.982
Likes, 301 Kommentare (Metadaten 24.12.2026).

**Quellenlage:** Seite, Caption, Kommentare, Video (720p) und 9 Standbilder;
Audio automatisch transkribiert. Caption und Video nennen den Rabattcode
unterschiedlich (`JMWXMAS` in Caption/Bild, ASR im Audio `JMWXMS`); als richtig
gilt die Schreibweise `JMWXMAS`.

**Kernaussagen und Daten:**

- Caption und Video beschreiben vier Bausteine:
  1. **Liquidity Sweep:** Der Docht nimmt das vorherige Tief (bzw. Hoch) und
     die Kerze schliesst wieder darüber (bzw. darunter).
  2. **Break of Structure (BOS):** Preis schliesst über dem vorherigen Hoch.
  3. **Fair Value Gap (FVG):** Lücke zwischen Kerze 1 und Kerze 3.
  4. **Fibonacci:** Vom Swing-Tief zum Swing-Hoch; Rücklauf in den Golden
     Pocket (üblich 0,618–0,65).
- These: Nicht den Breakout kaufen, sondern auf den Rücklauf warten. Sein
  Indikator prüft die vier Teile und druckt ein Signal.
- Im Bild: Signalpanel mit „4/4 criteria“ (Liquidity Sweep, BOS, FVG, OTE
  Retracement), Zone Discount, HTF Bull, Signal. Caption bewirbt 25 % Rabatt
  mit Code `JMWXMAS` bis Monatsende; „Not financial advice“.

**Nutzen und Übertrag auf Orakel:**

- Als Vier-Filter-Checkliste für Pullback-Einstiege nach BOS direkt in eine
  Paper-Regel übersetzbar. Wichtig: Golden-Pocket-Bereich, FVG-Definition,
  BOS-Swing-Länge und Zeiteinheit vorab festlegen.
- Prüfbar, ob der vierte Filter (Fibonacci) gegenüber den ersten drei einen
  messbaren Zusatznutzen hat – auch gegen eine Variante ohne Indikator.

**Grenzen:**

- Verkaufsbeitrag für einen Indikator (Kommentar-Trigger „INDICATOR“, Rabatt).
  Keine unabhängige Trefferquote, keine Trade-Liste, kein Backtest.
- Golden Pocket ist eine Konvention, kein Naturgesetz; ohne klare Regeln ist
  die Auswertung subjektiv.

### 1.4 atraintrades — Market-Maker-Ceiling-und-Floor-Zonen (Instagram DhOctZhJ3m5)

**Link:** [Instagram](https://www.instagram.com/reel/DhOctZhJ3m5/)

**Format und öffentliche Zahlen:** Reel, 30,7 s, 21. Dezember 2026; 109 Likes,
5 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Caption: „Trading with market makers with ceiling and floor“.
- Video: Ein „Market Maker Tool“ zeige die Exposure der Market Maker; daraus
  leitet er ein **Ceiling** und einen **Floor** ab. Steigt der Preis über das
  Ceiling, verlieren Market Maker laut Video Geld – deshalb nehme er dort
  Reversals. Die Zonen sollen täglich auf NQ, QQQ, GC und anderen Symbolen
  vorkommen. Kostenloser Guide in der Bio (u. a. „Ceiling and Floor Playbook“;
  Linktree).
- Kommentare sind skeptisch: „Didn't you lose the live accounts?“; „seems
  oddly too good to be true“; die Frage, ob das Konfluenz allein genutzt wird.

**Nutzen und Übertrag auf Orakel:**

- Konzeptionell dasselbe wie GEX-/Dealer-Exposure-Levels: Aus Options-Open-
  Interest und Dealer-Hedging lassen sich Widerstands-/Unterstützungszonen
  schätzen. Extern als Konzept bestätigt (Options-Marktmaker-Hedging erzeugt
  mechanische Levels; siehe Abschnitt 6).
- Für Orakel nur als Paper-Hypothese mit klarer Datenquelle prüfbar: Welche
  Optionskette, welche Verfallstage, welche Exposure-Formel? Vergleich der
  Reversal-Häufigkeit an solchen Zonen mit Zufallsniveaus.

**Grenzen:**

- Kein Tool-Name, keine Formel, keine Datenquelle, kein Backtest, kein
  Stop-/Zielsystem. Lead-Magnet für einen Guide/Account.
- Die Aussage „Market Maker verlieren oberhalb des Ceilings“ ist eine
  vereinfachte Modellannahme; Dealer-Positionierung ist nicht direkt
  beobachtbar. Prop-Firmen können solche Tools laut Video einschränken.

## 2. Datenbeschaffung, Backtest-Praxis und Bots

### 2.1 show_the_working — Kostenlose 1-Minuten-Historie mit Qualitätsprüfung (Instagram DhGNUmwo8Tr)

**Link:** [Instagram](https://www.instagram.com/reel/DhGNUmwo8Tr/)

**Format und öffentliche Zahlen:** Reel, 25,4 s, 18. Dezember 2026; 694 Likes,
587 Kommentare (viele „script“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert. Im Audio sagt er „back to 2010“, das Standbild der
Website zeigt aber HistData.com mit Daten ab 2000; die konkreten Angaben unten
stammen aus dem Bild.

**Kernaussagen und Daten:**

- HistData.com: kostenlose 1-Minuten-Historie, laut Bild 66 Märkte (u. a.
  Forex-Paare, Gold, Rohöl, Nasdaq, S&P 500), Daten teils ab 2000.
- Jedes Jahr wird einzeln heruntergeladen. Sein Skript lädt alle Jahre, prüft
  jede Datei und kombiniert sie zu einer CSV. Im Bild:
  `EURUSD_1min_2000-2024.csv` mit **8.252.272** Ein-Minuten-Kerzen.
- Qualitätsprüfung im Bild: Zeilen mit offensichtlich defekten Preisen werden
  entfernt, z. B. `08.06.2001 03:32 1965.0001` und
  `12.09.2001 00:12 -0.0001`.
- Kommentar-Trigger „script“ für das Skript.

**Nutzen und Übertrag auf Orakel:**

- Direkt als kostenlose FX-/Index-Prototypendaten nutzbar, aber nur mit
  Datengate: nichtpositive/absurde Kurse entfernen, Duplikate und Lücken
  prüfen, Zeitzone und Handelstage dokumentieren, Quelle und Abrufdatum
  festhalten. Die Kombination mehrerer Jahre muss reproduzierbar sein
  (Prüfsumme, Zeilenzahl, Zeitstempel).
- Für Orakel als Datenquelle für erste Paper-Hypothesen und Data-QA-Tests
  geeignet; nicht als Ersatz für lizenzierte Exchange-Daten.

**Grenzen:**

- HistData sind meist Bid-Kurse aus Broker-/CFD-Feeds, keine echten
  Futures-Orderflow-Daten; Volumen fehlt bei FX, Zeitzone oft EST, Feiertage
  und Rollover sind anders. Lizenz und Nutzungsbedingungen vor Nutzung prüfen.
- Keine Aussage zur Datenqualität nach der Bereinigung; die zwei Beispiele
  zeigen nur offensichtliche Ausreisser.

### 2.2 matfinog — Prop-Firm-Evaluation als billiger Datenfeed (Instagram Dg9u5x2slzL)

**Link:** [Instagram](https://www.instagram.com/reel/Dg9u5x2slzL/)

**Format und öffentliche Zahlen:** Reel, 16,4 s, 15. Dezember 2026; 801 Likes,
9 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- These: „The best way of using prop firms is using them as a data feed.“ Man
  kaufe eine sehr günstige Evaluation-Challenge, verbinde den Datenanbieter mit
  einer Backtesting-Software und nutze ihn als Datenfeed, um Strategien zu
  entwickeln, zu testen und zu validieren.
- Im Bild: 25K-Evaluation für 76 $ statt 109 $ (Einmalzahlung), Rithmic als
  Datenfeed, MultiCharts und eine weitere Backtesting-Plattform.
- Kommentare (Meinungen, nicht geprüft): Databento habe für 5 Jahre
  1-Minuten-OHLCV oft das bessere Preis-Leistungs-Verhältnis und eigne sich
  für vieles ausser Orderflow; man brauche mindestens 5 Jahre Historie für
  Train/Test/Holdout; Sierra Chart koste 32 $/Monat und enthalte ein Jahr
  Daten; Roboquant sei benutzerfreundlicher; Lucid biete Daten; vieles sei
  nur Level-1-Feed.

**Nutzen und Übertrag auf Orakel:**

- Interessante Kostenidee für Datenzugang, aber für Orakel nicht empfohlen:
  Evaluation-Konten sind keine Datenlizenz. Vorher prüfen, ob die
  Nutzungsbedingungen automatisierte Backtests/Datennutzung erlauben; oft
  drohen Sperre oder Datenlücken.
- Besser: lizenzierte Daten (Databento, Sierra Chart, Broker-Feed mit
  Freigabe) vergleichen; der Kommentar-Hinweis auf 5 Jahre für
  Train/Test/Holdout passt zur bestehenden Holdout-Disziplin. Keine bezahlten
  Eval-Konten für Orakel anlegen (Paper, kein Geld).

**Grenzen:**

- Kurzvideo ohne Tests; Datenqualität, Latenz und Vertragsbedingungen der
  Prop-Firm-Feeds unbekannt. Kommentarpreise sind ungeprüfte Meinungen.

### 2.3 ladynwealth — Der Aufwand hinter Trading-Bot und Indikator (Instagram DhPumH1RarI)

**Link:** [Instagram](https://www.instagram.com/reel/DhPumH1RarI/)

**Format und öffentliche Zahlen:** Reel, 45,8 s, 22. Dezember 2026; 12 Likes,
8 Kommentare. Deutsch.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert (deutsch).

**Kernaussagen und Daten:**

- Caption: „Hintergrund von einem profitablen Trading Roboter / Indikator 😅“
  (#trading #ki #indikatoren #Claude).
- Video zeigt den Arbeitsaufwand hinter einem Trading-Bot/Indikator: Er
  erstellt PDF-Seiten mit Entry-Modellen und Trades. „Alleine heute 47 Seiten“;
  „Übersichtsseiten“; „verschiedene Limit-Varianten gerade am Testen“; ein
  Backtest mit verschiedenen Einstellungen; „Spread alles mit drin, Risiko …
  gefiltert“; „hier 34 Varianten jetzt schon gemacht“.
- Ein Kommentar: „Bin auch dabei seit 2 Monaten. Das ist echt anstrengend.“
- Im Bild: PDF-Seiten mit Regeln und Trade-Listen, eine Vergleichstabelle über
  viele Varianten (Trades, Winrate, R) und die Einblendung „POV: profitable
  Trading Roboter sind möglich, erfordern aber diese Arbeit mindestens“.

**Nutzen und Übertrag auf Orakel:**

- Ehrlicher Blick auf Betriebsaufwand: Jede Variante, jeder Trade und jeder
  Backtest muss versioniert und nachvollziehbar dokumentiert werden. Für
  Orakel spricht das für ein Research-Ledger mit Varianten-Zähler und
  automatisch erzeugten Reports.
- Genau die 34 Varianten sind aber auch die Hauptgefahr: multiples Testen
  ohne Vorab-Festlegung erzeugt Scheinfunde. Kriterien vorher festschreiben,
  alle Varianten zählen, Holdout versiegeln.

**Grenzen:**

- Keine Ergebnisse, keine Profitabilität belegt; die 47 Seiten/34 Varianten
  zeigen Aufwand, nicht Edge. Geringe Reichweite (12 Likes) und kein
  nachprüfbarer Bot.

### 2.4 erickjablonski — 15-Minuten-Opening-Range-Breakout für Fünfjährige (Instagram DaBGzpnBKIn)

**Link:** [Instagram](https://www.instagram.com/reel/DaBGzpnBKIn/)

**Format und öffentliche Zahlen:** Reel, 42,8 s, 25. Juni 2026; 29.409 Likes,
238 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Strategie-Claim: 15-Minuten-Chart; die ersten zwei Kerzen nehmen und deren
  Hoch/Tief als Range markieren (also erste 30 Minuten). Warten, bis eine
  15-Minuten-Kerze über oder unter der Range schliesst. Schluss darüber →
  kaufen, darunter → verkaufen. Stop am gegenüberliegenden Range-Ende,
  Take-Profit 10 Punkte, Trade laufen lassen.
- Behauptung: **81 % Trefferquote**, profitabel; er habe die Strategie in einen
  Trading-Bot programmiert und viele manuelle Backtests gemacht; es sei eine
  Variante einer profitablen Strategie von Tom Hougaard. Gewinne seien klein,
  die hohe Trefferquote solle grosse Verluste ausgleichen.
- Kommentare: „Wild stop loss“; „Did 8-year-backtest it's dead 😂“; einige
  positive Rückmeldungen.
- Im Bild: TSLA-15m-Chart mit Trade-Rechner (Ziel 9,53 / Stop 9,02,
  Risk/Reward 1,06) und eine Tabelle mit Backtest-Zeilen.

**Nutzen und Übertrag auf Orakel:**

- Konkreter, einfach testbarer ORB-Kandidat für die Paper-Forschung:
  Session-Eröffnung definieren, erste zwei 15-Minuten-Kerzen, Close ausserhalb
  der Range als Trigger, Stop am gegenüberliegenden Range-Ende, Ziel 10 Punkte
  oder festes R. Kosten und Slippage einrechnen.
- Zuerst klären: Welches Instrument (Aktien? Index-Futures?), welche Session
  (RTH/ETH, Zeitzone), was an Halbtagen/Feiertagen? 10 Punkte sind je nach
  Instrument und Stop-Abstand ein anderes R:R.

**Grenzen:**

- 81 % Trefferquote ist nicht belegt; kein Code, keine Daten, kein Zeitraum,
  keine Kosten. Ein Kommentar berichtet von einem 8-Jahres-Backtest mit
  negativem Ergebnis – auch das ist nur ein Kommentar. Das R:R im Beispielbild
  ist mit 1,06 nahe 1:1; die Trefferquote müsste nach Kosten deutlich über
  50 % liegen. Ein einzelner viraler Reel von Juni 2026, kein Nachweis
  aktueller Funktion.

## 3. Quant-Methoden und Ausbildung

### 3.1 aryanbuildsai — Vier Quant-Projekte mit echten Daten (Instagram DhK9bHykXcF)

**Link:** [Instagram](https://www.instagram.com/p/DhK9bHykXcF/)

**Format und öffentliche Zahlen:** Karussell mit 5 Bildern (1.080 × 1.080 px),
20. Dezember 2026; 438 Likes, 4 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare und alle 5 Bilder in voller
Auflösung gelesen; kein Video. Caption = Teil 3 einer Reihe; Teil 1 und 2
liegen laut Creator auf dem Profil.

**Kernaussagen und Daten:**

- Vier Quant-Projekte mit echten Daten, die Lehrbuchwissen überspringen:
  1. **HAR-Volatilität (Corsi-Modell):** Morgen-Volatilität aus drei
     Durchschnitten realisierter Volatilität prognostizieren: gestern, letzte
     Woche (5 Tage), letzter Monat (22 Tage). Formel:
     `RV_{t+1} = β0 + βd·RV_t + βw·RV_t^w + βm·RV_t^m + ε_{t+1}`, mit
     `RV_t^w = (1/5)·Σ RV_{t−i}` (i = 0…4) und `RV_t^m = (1/22)·Σ RV_{t−i}`
     (i = 0…21). Lineare Regression, schlägt laut Bild oft GARCH, weil sie
     Reaktionen unterschiedlicher Horizonte abbildet. Realisierte Volatilität
     braucht Intraday-Renditen; mit Tagesdaten Parkinson-Range-Schätzer als
     Proxy; auf Log-Volatilität fitten.
  2. **Hierarchical Risk Parity (HRP):** Portfolio ohne Invertierung der
     Kovarianzmatrix; Assets nach Korrelation clustern, so umordnen, dass
     ähnliche zusammenliegen, Kapital von oben nach unten per inverser Varianz
     aufteilen. Distanz `d_ij = sqrt(1/2·(1 − ρ_ij))`, Split
     `α = 1 − σ_L²/(σ_L²+σ_R²)`. Stabilere Gewichte als Markowitz; gegen
     Markowitz und Equal Weight out-of-sample testen.
  3. **Copula-Tail-Dependence:** Korrelation zeigt durchschnittliche
     Mitbewegung, nicht gemeinsame Crashs. Copula trennt Randverteilungen von
     der Abhängigkeit: `F(x,y) = C(F_X(x), F_Y(y))`. Gauß- vs. t-Copula; untere
     Tail-Abhängigkeit der t-Copula:
     `λ_L = 2·t_{ν+1}(−sqrt((ν+1)(1−ρ)/(1+ρ)))`. Gauß-Copula unterschätzt
     gemeinsame Crashs (Annahme, die 2008 platzte); Renditen zuerst in Ränge
     umwandeln.
  4. **SVI-Volatilitätsfläche:** Echte Optionskette ziehen, Smile je Verfall
     fitten, zur Fläche stapeln. Das Slide leitet mit Heston ein (Varianz als
     Zufallsprozess, negative Preis-Varianz-Korrelation erzeugt Abwärts-Skew,
     semi-closed-form Preis) und zeigt dann die SVI-Formel
     `w(k) = a + b(ρ(k−m) + sqrt((k−m)² + σ²))` mit `w(k) = σ_imp²(k)·T`
     und `k = ln(K/F)`. Funktioniert gut für längere Laufzeiten, kämpft mit
     steilem Skew bei kurzen Laufzeiten; freie Kurse sind unsauber, Fit muss
     arbitragefrei bleiben.
- Caption-Tipps: mit echten Daten bauen, jeden Parameter erklären können,
  „tell me what breaks“; an Freund schicken, der „nächstes Semester“ ein
  Projekt starten will.

**Nutzen und Übertrag auf Orakel:**

- Gute Roadmap für Quant-Module in Orakel, klar getrennt von Richtungssignalen:
  HAR-RV für erwartete Bandbreite/Stop-Puffer, HRP für risikobasierte
  Allokation, Copula für Crash-/Klumpenrisiko, SVI für Optionskontext.
- Priorität: HAR-RV ist am leichtesten testbar (Daten vorhanden, lineare
  Regression, klare Baselines GARCH/RW); HRP als zweites. Immer gegen einfache
  Baselines und out-of-sample prüfen, Kosten einrechnen.

**Grenzen:**

- Kein Code, keine Daten, keine Ergebnisse; „schlägt oft GARCH“ ist eine
  Literatur-/Allgemeinaussage, kein Nachweis. Formeln sind Standard-Lehrbuch;
  Details (Schätzer, Regularisierung, Arbitragebedingungen) fehlen.
- Slide 5 mischt Heston-Einleitung und SVI-Formel; wer das nachbaut, muss
  beides trennen. Optionsdaten sind für Orakel derzeit nicht vorhanden.

### 3.2 quantguy_usa — Quant-Finance-Interview-Roadmap (Instagram DhMaSY3yzD4)

**Link:** [Instagram](https://www.instagram.com/p/DhMaSY3yzD4/)

**Format und öffentliche Zahlen:** Foto-Beitrag, 20. Dezember 2026;
1.080 × 1.080 px; 3 Likes, 4 Kommentare; als „AI content“ markiert.

**Quellenlage:** Seite, Caption, Kommentare und Bild in voller Auflösung;
kein Video. Caption nur: „Quant finance interview roadmap.“

**Kernaussagen und Daten:**

- Mindmap „Quant Finance Interview“ mit sichtbaren Zweigen:
  - **Markets & Products:** Equities, Bonds, FX; Futures & Forwards; Options &
    Greeks; Swaps; Payoff intuition.
  - **Programming:** Python; C++; Data Structures; Numerical Methods;
    Debugging.
  - **Quant Methods:** Black-Scholes; Binomial/Monte Carlo; VaR/Expected
    Shortfall; Time Series; Backtesting.
  - **Data & Tools:** SQL; Excel; Data Visualization; Large Datasets.
  - **Problem Solving:** Brainteasers; Fermi Problems; Logic; Clear
    Communication.
  - **Behavioral & Fit:** Why Quant?; Why This Firm?; Projects/Research;
    Teamwork; Handling Pressure.
  - **Projects:** Option Pricing Model; Trading Strategy Backtest; Risk Model
    (weitere Knoten unten abgeschnitten).
  - Oben angeschnitten: „Optimization“ und „Stochastic Processes“ (vermutlich
    ein Mathematik-Zweig, nicht vollständig sichtbar).
- Keine Erklärungen, Quellen oder Beispiele im Beitrag.

**Nutzen und Übertrag auf Orakel:**

- Brauchbare Checkliste für Rollen-/Skill-Abdeckung in einem Paper-Quant-
  Projekt: Marktverständnis, Programmierung, Methoden, Datenwerkzeuge,
  Problemlösen, Kommunikation, Projekte.
- Als Projektliste für Orakel: (a) kleines Optionspreismodell nur als
  Lernmodul, (b) Backtest mit Kosten und Holdout, (c) Risikomodell mit VaR/ES.
  Alle drei sind Lern-/Prüfprojekte, keine Handelssignale.

**Grenzen:**

- Reine Grafik ohne Inhalt; oben/unten angeschnitten; KI-markiert; geringe
  Interaktion. Generische Interview-Themen, kein neuer Datenpunkt.

## 4. Wettbewerb und Marktbeobachtung

### 4.1 realdealzach — 1. Platz im Robbins Cup Q4 2026 (Instagram DhNqrtggYYH)

**Link:** [Instagram](https://www.instagram.com/reel/DhNqrtggYYH/)

**Format und öffentliche Zahlen:** Reel, 43,9 s, 21. Dezember 2026; 120 Likes,
13 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert. Ergebnis extern gegen die offizielle Turnierseite
geprüft (siehe unten).

**Kernaussagen und Daten:**

- Creator-Angaben: aktuell 1. Platz im „Robbins Cup“ (World Cup Trading
  Championships), Q4-Futures, mit über 160 % Rendite auf einem echten,
  CFTC-regulierten Brokerkonto; im Q3 mit über 100 % auf der Bestenliste;
  ausserdem Prop-Firmen (Futures, Perpetual-Futures-Props, Options-Props)
  „gerinst“; über 26 Auszahlungen von einem einzigen Live-Konto; über 6 Monate live
  auf YouTube; kostenloser Orderflow-Kurs auf YouTube (Link in Bio).
- Caption enthält Disclaimer: Trading riskant, die meisten verlieren, kein
  Anlageberater, affiliate/partnerschaftlich verbunden, keine typischen
  Ergebnisse, nur Unterhaltung.
- **Externe Prüfung (24.12.2026):** Die offizielle Seite
  `worldcupchampionships.com` führt für die „2026 4th Quarter Futures Day
  Trading Championship“ (1. Oktober bis 22. Dezember 2026) auf Platz 1
  **Zach Boyajian mit 163,7 %**, vor Timothy Maxwell (141,3 %), Neerav Vadera
  (50,7 %), Kasper Consultancies (22,5 %) und Piotr Gut (11,6 %). Die Wertung
  ist vorläufig und wird am 31. Dezember 2026 final geprüft. Für Q3 2026
  führt eine externe Turnierseite ihn mit 116,1 % auf Platz 5 („final pending
  audit“).

**Nutzen und Übertrag auf Orakel:**

- Der Turnierplatz ist echt und die Renditeangabe (>160 %) stimmt mit der
  offiziellen Zwischenwertung überein. Das ist ein sauberer Beispielbeleg
  dafür, dass Creator-Angaben nicht pauschal erfunden sind – zugleich aber
  kein Beleg für einen wiederholbaren Edge.
- Für Orakel nützlich als Anschauung, wie man **Champion-Ergebnisse richtig
  einordnet**: prozentuale Rendite ohne Drawdown, Kontogrösse, Zeitraum,
  Risiko pro Trade und Anzahl Trades sagt wenig aus. Solche Zahlen nie als
  Strategiebeweis oder Prognose behandeln.

**Grenzen:**

- Ein Quartal, laufender Wettbewerb, keine Auditzahlen, keine Drawdown-/
  Risikoangaben im Video. Hohe Prozentrenditen in kurzen Wettbewerben können
  aus hohem Risiko/Volatilität stammen. Die Angabe „über 26 Auszahlungen“ und
  die Prop-Angaben sind nicht unabhängig geprüft. Der Creator ist affiliiert und
  bewirbt seinen YouTube-Kurs/Prop-Firmen; Interessenkonflikt im Disclaimer
  genannt.

### 4.2 uniqunits.trading — USD/CAD um den Jahreswechsel 2023/24 (Instagram DhQQ2LBIyFl)

**Link:** [Instagram](https://www.instagram.com/reel/DhQQ2LBIyFl/)

**Format und öffentliche Zahlen:** Reel, 40,9 s, 22. Dezember 2026; 32 Likes,
1 Kommentar.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- These: Viele Trader pausieren um den Jahreswechsel wegen geringer Liquidität
  und Manipulationsangst; systematische Trader folgen dagegen echten
  Marktdaten.
- Beispiel 29. Dezember 2023, USD/CAD, wenige Stunden vor der
  Jahresendpause: Fünf Kauf-Faktoren liefen zusammen: (1) Quartals-Tiefs,
  (2) Rückgang unter die tägliche ATR-Range, (3) Fehlausbruch unter das
  Vortagestief, (4) extremes CME-Reversal-Volumen, (5) Volume-Level mit
  Maximal-Rating.
- Wer den Einstieg verpasste, bekam am 2. Januar 2024 eine zweite Chance an
  diesem Volume-Level; der Preis stieg fast 200 Pips. Bewerbung der UniqUnits-
  App (Link in Bio).
- Im Bild: USD/CAD-Chart mit „Open Long“-Markierung und grüner Zielzone.

**Nutzen und Übertrag auf Orakel:**

- Die fünf Faktoren sind einzeln und kombiniert testbar: Quartalsende/
  Saisonalität, ATR-Stretch, Vortagestief-Fehlausbruch, Reversal-Volumen-
  Spike, High-Volume-Level. Als Paper-Studie über mehrere Jahre und Währungen
  anlegen statt als Einzelhandels-Idee.
- Besonders prüfenswert: Ist der „Jahreswechsel-Effekt“ nach Kosten und über
  viele Jahre stabil, oder nur ein schöner Einzelfall aus 2023?

**Grenzen:**

- Ein einziger historischer Trade (Dezember 2023/Januar 2024), mit hindsight
  ausgewählt; keine Statistik, keine Trefferquote, keine Verlustbeispiele.
  App-Werbung. „Extremes CME-Reversal-Volumen“ und „Maximal-Rating“ sind ohne
  Datenquelle/Definition nicht reproduzierbar. Geringe Liquidität um den
  Jahreswechsel bleibt ein echtes Risiko.

## 5. Was wir daraus konkret für Orakel mitnehmen

1. **Datenbeschaffung mit Qualitätstor:** HistData-Muster (Jahresdateien
   laden, defekte Zeilen entfernen, Zeilenzahl/Zeitraum protokollieren,
   kombinieren) als Vorlage für einen lokalen Datenimport nehmen. Vorher
   Lizenz/Zeitzone/Volumen prüfen. Prop-Firm-Evaluationen nicht als
   Datenquelle missbrauchen; stattdessen lizenzierte Anbieter vergleichen.
2. **Vier konkrete Paper-Hypothesen (vorab festgeschrieben, mit Kosten,
   Slippage, Holdout):**
   - ORB-15m: erste zwei 15-Minuten-Kerzen der Session, Close ausserhalb,
     Stop am Range-Ende, Ziel 10 Punkte oder festes R.
   - ICT/SMC-Konfluenz: Liquidity Sweep + BOS/MSS + FVG/Order Block +
     Fibonacci-Golden-Pocket; Einstieg im Retracement, Ziele IRL/ERL.
   - Market-Maker-Ceiling/Floor: Options-Exposure-Zonen gegen Zufallsniveaus
     testen (nur wenn eine belastbare Optionsdatenquelle vorliegt).
   - Jahreswechsel-USD/CAD: ATR-Stretch + Vortagestief-Fehlausbruch +
     Reversal-Volumen über mehrere Jahre/Währungen.
3. **Overfitting-Bremse:** Das Ladynwealth-Beispiel (47 PDF-Seiten an einem Tag,
   34 Varianten) ist Warnung und Vorbild zugleich. Jede Variante zählen,
   Kriterien vor jedem Test festlegen, Holdout versiegeln, alle Fehlschläge
   dokumentieren. Keine 81-%-Trefferquote übernehmen, ohne eigenen
   Out-of-Sample-Test mit Kosten.
4. **Risiko- und Portfoliomodule statt Richtungssignale:** HAR-RV für
   erwartete Bandbreite/Stop-Puffer, HRP für Allokation, Copula für
   Crash-Risiko, SVI für Optionskontext. Jeweils gegen einfache Baselines
   (Random Walk, GARCH, Equal Weight, Markowitz) out-of-sample prüfen.
5. **Champion-Zahlen richtig lesen:** Realdealzachs Robbins-Cup-Platz ist
   extern bestätigt (163,7 % Zwischenstand), sagt aber nichts über Drawdown,
   Risiko oder Wiederholbarkeit. Solche Ergebnisse nur als Kontext, nie als
   Signal oder Werbeversprechen behandeln.
6. **Keine Live-/Prop-Aktionen:** Keine Evaluation-Konten kaufen, keine
   Broker-Verbindung, kein echtes Geld. Alle neuen Ideen bleiben Paper-
   Simulationen mit festen Regeln.

## 6. Quellenlage und nicht auswertbare Inhalte

- **Keine nicht erreichbaren Links in Teil 2.** Alle 12 Beiträge wurden
  inhaltlich abgerufen: 8 Reels mit Seite, Caption, Kommentaren, Video,
  automatischem Transkript (faster-whisper small) und 9 Standbildern; 3
  Foto-Beiträge und 1 Karussell (5 Bilder) mit Caption, Kommentaren und
  Bildern in 1.080 px.
- **Maschinen-Transkripte:** Einzelne Wörter können falsch erkannt sein. Dort,
  wo es für Zahlen oder Regeln wichtig war, wurden Caption und Standbilder
  gegengelesen (z. B. Rabattcode `JMWXMAS`, HistData ab 2000 statt „2010“ im
  Audio, SVI-Formel im Bild).
- **Externe Prüfungen (24.12.2026):** offizielle Robbins-Cup-/World-Cup-
  Zwischenstände (`worldcupchampionships.com`) für Zach Boyajian; Konzept
  Market-Maker-Ceiling/Floor über Options-Hedging (Whitman Trading,
  Draconic). YouTube-Policy nur im Millionaire-Dokument. Kommentarpreise zu
  Datenfeeds (Databento, Sierra Chart, Roboquant) sind ungeprüfte Meinungen.
- **Nicht im Video enthalten und deshalb nicht ergänzt:** konkrete
  Backtest-Ergebnisse, Code oder Daten der Strategie-Claims; genaue
  Tool-Namen/Formeln bei atraintrades und zoom_trader; Statistik zur
  81-%-Behauptung; nähere Regeln zu IRL/ERL, Golden Pocket und Entry-Triggern.
