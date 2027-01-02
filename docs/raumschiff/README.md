# Orakel Raumschiff — Planung und 2D-Umsetzung

**Status:** Phase 1 umgesetzt (Company-Schicht); 2D-Agenten-Querschnitt umgesetzt und aktuelle Raumschiff-Ansicht `#v-ship` mit 103 Räumen in elf Abteilungen; Selbstlernschleife in Research, Trade-Marker in Strategien, HUD und Comms im Schiff; 3D zurückgestellt<br>
**Stand:** 26. Dezember 2026
**Grundlage:** bestehendes Orakel-Projekt in diesem Repository  
**Entscheidung des Owners:** Phase 1 freigegeben; 2D-Ausbau umgesetzt und aktuelle Darstellung; 3D zurückgestellt

Dieses Dossier beantwortet den ersten Auftrag des Masterprompts: zuerst das bestehende
Projekt untersuchen, einen vollständigen Grundriss, eine technische Architektur, die
Agentenstruktur, das Management, die Sekretäre, die Kommunikation, die
Mitternachtskonferenz, den Ressourcenplan und einen realistischen Entwicklungsplan
vorlegen. Phase 1 ist inzwischen als additive Company-Schicht umgesetzt: 103 Profile,
SQLite-Queue, Policy-Engine, Audit-Kette und CLI. Ein begehbarer 3D-Prototyp des
Hauptzentrale existierte kurzzeitig und wurde am 12. November 2026 wieder
entfernt. Die aktuelle Umsetzung ist der 2D-Agenten-Querschnitt: 103 Company-Agenten,
jeder mit einem eigenen Raum, gruppiert nach elf Abteilungen (A–J mit je zehn
Fachagenten und S mit drei Sekretären). Agentenraum und Konferenz liegen als
Gemeinschaftsräume direkt im Schiff; Meetingraum und Sekretariat bleiben unter einem
eingeklappten Bereich erhalten. Die Company-API für Übersicht, Agentenstatus, Aufgaben, Detailprofile,
Nachrichten, Raumstatus und die letzte Konferenz ist umgesetzt. Agenten können
strukturierte Nachrichten mit Threads, Evidence und Quittung austauschen; jeder
Agent besitzt persönliche, nach Scope und Schlüssel getrennte Erinnerungen.
Management- und Konferenzlogik bleiben offen. Die unveränderlichen Grenzen sind
unter [Betriebsgrenzen](#betriebsgrenzen) zusammengefasst.

## Kurzfassung

Das Orakel ist bereits ein funktionierendes Paper-Trading-System mit echter
Fakten-Datenbank, Richter, Risikomanager, Spider Intelligence, Obsidian-Vault,
80 historischen Lauf-Agenten in acht Abteilungen, einer automatischen
Mitternachtskonferenz und einem Dashboard. Die „Weltkugel“ ist eine
2D-Datenvisualisierung des Intelligence-Graphen. Die „Raumschiff“-Ansicht ist der
2D-Agenten-Querschnitt mit 103 Company-Agentenräumen in elf Abteilungen; die 80
Lauf-Rollen bleiben die Datenbasis für Aktivitäten, die 103 Company-Profile sind die
sichtbare Schiffsbelegung. Ein begehbarer 3D-Prototyp wurde am 12. November 2026
entfernt.

Der vorgeschlagene Ausbau ist deshalb **kein Neubau neben dem Projekt**, sondern eine
Erweiterung in drei Schichten:

1. **Unternehmensschicht:** 103 Agenten (100 Fachagenten + 3 Sekretäre), Aufgabenqueue,
   Rollen, Gedächtnis, Kommunikation, Policy-Engine und autonome Entscheidungswege.
2. **Raumschiffschicht (Planung, zurückgestellt):** acht Decks, 49 Räume (inkl. acht
   Serviceräumen), zentrale Liftschächte, begehbare 3D-Navigation und eine
   holografische Übersichtskarte.
3. **Präsentationsschicht:** die aktuelle `#v-ship`-Ansicht ist der
   2D-Agenten-Querschnitt; die Weltkugel bleibt die 2D-Datenansicht der Global
   Intelligence Observatory. Das restliche Dashboard bleibt erhalten.

Die wichtigste Empfehlung aus der Planungsphase — **nicht mit der 3D-Welt beginnen** —
ist mit der aktuellen 2D-Umsetzung umgesetzt. Eine 3D-Hülle ohne echte Agentenarbeit
wäre die im Masterprompt verbotene Dekoration. 3D ist derzeit nicht freigegeben.

## Ist-Analyse des bestehenden Projekts

### Was bereits echt funktioniert

| Baustein | Ist-Zustand | Relevanz für das Raumschiff |
|---|---|---|
| Fakten-DB | SQLite mit WAL, Kerzen, Validierungen, Trades, Entscheiden, Ereignissen, Konten, Agentenläufen, Konferenzen | Bleibt die einzige Wahrheit; wird um Aufgaben, Nachrichten und Raumstatus erweitert |
| Paper-Trading | Direkte SQLite-Simulation aus Kerzen; kein Codepfad zu Echtgeld-Orders. Demo-Orders nur über die verifizierte Demo-Freigabe (`demo.toml`) | Echtgeld bleibt unverhandelbar gesperrt; Demo-Freigabe nur für Konto 5060216872 auf MetaQuotes-Demo |
| Richter | Training/OOS, Walk-Forward, Monte-Carlo, Nachbarparameter, Zufallstest | Kein Agent darf diese Regeln umgehen |
| Risiko | 1 % je Trade, 10 % Not-Stop, 15 Positionen, Engagement, Korrelation | Bleibt hart; Risikomanagement erhält Vetorecht |
| Spider | RSS-Quellen, robots.txt, Quellenprüfung, Artikel, Volltext, Weiterleitungen | Liefert die realen Daten für Intelligence und Observatory |
| Agenten | 80 deterministische Lauf-Rollen in acht Abteilungen, je zehn Agenten, echte Ergebnisse je Lauf | Datenbasis für Aktivitäten; nicht die sichtbare Schiffsbelegung |
| Company-Profile | 103 Agenten in elf Abteilungen (A–J mit je zehn, S mit drei Sekretären); im 2D-Querschnitt als Räume sichtbar | Sichtbare Agentenbasis des Schiffs; Kommunikation und persönliche Gedächtnisse sind umgesetzt, Management bleibt offen |
| Konferenz | 00:00 Europe/Zurich, Nachholen, Protokoll, Massnahmen, Vault | Wird zum echten autonomen Führungsgremium ausgebaut |
| Vault | Obsidian-kompatibel, Frontmatter, Tags, `[[Links]]` | Gemeinsames Langzeitgedächtnis und Konferenzarchiv |
| Dashboard | FastAPI, 12 Ansichten, Live-Polling, 2D-Weltkugel, 2D-Agenten-Querschnitt | Aktuelle Darstellung; 3D ist zurückgestellt |
| Tests | 1.904 bestandene Tests (Stand 26.12.2026, siehe Haupt-README), unter anderem Risiko, Backtest, Daten, Spider, Globe, Web-Auth, Agentenkommunikation, Gedächtnisse und 250-%-Layout | Jede neue Phase muss diese Suite grün halten |
| Deployment | Railway, Docker, SQLite-Volume, Basic-Auth | 2D läuft im Browser; der Server bleibt schlank |

### Was heute noch fehlt

- 3D-Welt und begehbare Decks sind nicht umgesetzt; der Prototyp wurde am
  12. November 2026 entfernt. Die 2D-Ansicht ist bewusst die aktuelle Stufe.
- Die Company-Schicht ist additiv und mit `[unternehmen] aktiv = false` nicht in den
  laufenden Takt eingebunden; die Company-API und die strukturierte
  Agentenkommunikation sind da, die Managementlogik fehlt.
- Die Abteilungsleiter-Ratssitzung als Ebene 2 fehlt; die Konferenz protokolliert
  Validierungszahlen, statt autonom zu führen.
- Die 103 Company-Profile sind im 2D-Querschnitt sichtbar; ihre durchgängige
  autonome Aufgabenführung und die Managementebene fehlen weiterhin. Die 80
  historischen Lauf-Rollen bleiben getrennt.
- Keine unternehmensweite Echtzeitübertragung; das Dashboard pollt.
- Kein LLM und keine Echtgeld-Broker-Orders. Paper-only bleibt die harte Grenze
  für Echtgeld; die ausdrückliche Demo-Freigabe in `demo.toml` öffnet Orders
  ausschliesslich für das verifizierte MT5-Demo-Konto 5060216872 auf
  MetaQuotes-Demo (Prüfung vor jedem `order_send`).
- Die Selbstlernschleife lernt aus geschlossenen echten Trades des MT5-Demo-Kontos und ordnet sie über die aktive Auswahl je Symbol ab Auswahlzeit zu. Der Bot kann diese Trades über den Demo-Takt (`orakel demo-handel`, im Dauerbetrieb Job `demo`) nach den bestehenden Regeln selbst eröffnen, sobald ein gültiges Signal und ein handelbares Symbol vorliegen. Solange 0 echte Trades da sind, speichert sie keine Gewichte und nennt die Grundlage klar fehlend; Backtest 2024 bleibt reiner Vergleich. Manuelle Trades auf demselben Symbol zählen mit.

### Wichtige technische Ist-Entscheidungen

- Python 3.12, FastAPI und SQLite; eine Instanz, ein Volume.
- Frontend ohne React-Build: klassisches JavaScript; die aktuelle Darstellung ist 2D.
  Der Agenten-Querschnitt ist eine SVG/CSS-Illustration ohne 3D-Framework.
- Die Weltkugel ist eine 2D-Datenansicht, kein Spiel.
- Die Agenten sind heute deterministische Handler, keine 80 unabhängigen LLMs.
- Der Scheduler ist ein Daemon-Thread im Webprozess; die Konferenz läuft auch ohne
  geöffnetes Dashboard, solange der Server läuft.

### Betriebsbefund außerhalb dieses Auftrags

Der Railway-Health-Endpunkt meldet am 14. November 2026 `artikel: 59`, sechs laufende
Jobs und keine Warnungen; die Produktion läuft auf Commit `e82c60e`. Für eine
Live-Demonstration mit mehr echten Daten müssen Artikel, Kurse und Vault-Notizen
weiter gepflegt werden; dieser Plan erfindet keine Daten.

## Die zehn angeforderten Ergebnisse

| # | Ergebnis | Dokument |
|---|---|---|
| 1 | Vollständiger Grundriss des Raumschiffs | [RAUMBUCH.md](RAUMBUCH.md) |
| 2 | Detaillierte Beschreibung sämtlicher Räume | [RAUMBUCH.md](RAUMBUCH.md) |
| 3 | Technischer Architekturplan | [MASTERPLAN.md](MASTERPLAN.md) |
| 4 | Vollständige Agentenstruktur | [AGENTEN.md](AGENTEN.md) |
| 5 | Autonomes Managementkonzept | [MASTERPLAN.md](MASTERPLAN.md) |
| 6 | Beschreibung der drei Sekretäre | [AGENTEN.md](AGENTEN.md) und [MASTERPLAN.md](MASTERPLAN.md) |
| 7 | Konzept der Agentenkommunikation | [MASTERPLAN.md](MASTERPLAN.md) |
| 8 | Konzept der Mitternachtskonferenz | [MASTERPLAN.md](MASTERPLAN.md) |
| 9 | Hardware- und Ressourcenplan | [MASTERPLAN.md](MASTERPLAN.md) |
| 10 | Realistischer Entwicklungsplan | [MASTERPLAN.md](MASTERPLAN.md) |

## Empfohlene Grundsatzentscheidungen

Diese Entscheidungen stammen aus der Planungsphase. Umgesetzt sind die 2D-Ansicht,
Paper-only, SQLite und die Company-Phase 1; die 3D-Punkte sind zurückgestellt.

1. **Acht Decks, 49 Räume (Planung, nicht die aktuelle 2D-Ansicht).** Executive,
   Command, Research, Intelligence, Trading, Engineering, Security und Knowledge.
   Zentraler Liftschacht und Atrium verbinden alle Ebenen. Der Grundriss steht in
   `RAUMBUCH.md`; der umgesetzte 2D-Querschnitt nutzt stattdessen 103 Agentenräume.
2. **Zehn Fachabteilungen mit je zehn Agenten, plus drei Sekretäre.** Insgesamt 103
   Agenten in elf Abteilungsgruppen (A–J und S). Die neuen Abteilungen sind Globale
   Intelligence (I) und Sicherheit (J); S ist das Executive-Sekretariat. Die
   bestehenden A–H werden in die neue Struktur überführt.
3. **Kein React-Umbau.** Das Dashboard bleibt ohne Bundler gebaut. Die aktuelle
   2D-Darstellung kommt ohne 3D-Framework aus; Three.js ist für eine spätere
   3D-Stufe optional, aber nicht im Einsatz.
4. **Der Server bleibt autoritativ.** Die Darstellung liest Zustand und schreibt nur
   über klar definierte Interaktionen. Kein Agent und kein Browser darf die Datenbank
   direkt verändern.
5. **SQLite bleibt zunächst die einzige Datenhaltung.** Eine Aufgabenqueue in SQLite
   reicht für 103 Agenten bei diesem Takt. Redis/Postgres werden erst eingeführt,
   wenn Messungen einen echten Engpass zeigen.
6. **Keine LLM-Pflicht.** Die 100 Fachagenten arbeiten standardmäßig deterministisch
   und datengebunden. Ein lokales Open-Source-Modell ist optional für Formulierung,
   Zusammenfassung und CEO-Dialog; es trifft keine Handelsentscheidung und läuft
   nicht auf Railway. Keine kostenpflichtigen APIs.
7. **Die `#v-ship`-Ansicht ist der aktuelle 2D-Agenten-Querschnitt.** Sie zeigt 103
   Räume in elf Abteilungen mit Zoom, Verschieben und Detailspalte. Ein begehbarer
   Command-Center-Prototyp wurde am 12. November 2026 entfernt; 3D ist zurückgestellt
   und braucht eine neue Freigabe.
8. **Die Weltkugel bleibt.** Sie wird zum zentralen Exponat der Global Intelligence
   Observatory und behält ihren Zeitfilter.
9. **Paper-only und Sicherheitsgrenzen sind unantastbar.** Kein Agent darf Broker,
   Risikogrenzen, Auth, Secrets oder Produktionsdeployments eigenmächtig ändern.
10. **Phase 1 ist umgesetzt; der 2D-Ausbau ist umgesetzt und die aktuelle Darstellung.** Die Unternehmensschicht
    ist zuerst entstanden, damit die sichtbare Welt echte Aufgaben und Ergebnisse
    zeigt. 3D ist nicht Teil dieser Stufe.

## Umsetzungsstand

**Phase 1 — umgesetzt:** additive Migration ohne Änderung bestehender Tabellen,
103 Profile, Task-Queue mit Lease/Retry/Dead-Letter, Policy-Engine, Audit-Hash-Kette,
CLI `python -m orakel unternehmen` und sieben neue Tests. Die Scheduler-Anbindung
ist vorhanden, aber mit `[unternehmen] aktiv = false` standardmäßig aus.

**2D-Agenten-Querschnitt — umgesetzt (Stand 14.11.2026, seither erweitert):** Im Dashboard gibt es
`#v-ship` als zoombaren, verschiebbaren Querschnitt mit 103 Company-Agentenräumen,
gruppiert nach elf Abteilungen: A–J mit je zehn Fachagenten und S (Executive
Secretariat) mit drei Sekretären. Die genaue Zusammensetzung steht in der
[Abteilungsübersicht der Agentendoku](AGENTEN.md#2-abteilungsübersicht). Jede
Abteilung hat eine eigene Farbe und Beschriftung; jeder Raum zeigt Name, Rolle,
Status und offene Aufgaben. Fehlende Werte bleiben leer; es gibt keine
Ersatzzahlen.

Über den Abteilungen liegen die Gemeinschaftsräume **Agentenraum** und **Konferenz**.
Der Agentenraum führt die elf Abteilungen mit Agentenzahl; die Konferenz zeigt
Beschluss, Kennzahlen zu Berichten und Diskussion sowie die wichtigsten Massnahmen.
Beide sind aus der Hauptnavigation entfernt und nur noch im Schiff erreichbar. Die
bisherigen Panels für Lage, Meetingraum und Sekretariat bleiben unter
«Lage, Meetingraum und Sekretariat» eingeklappt erhalten.

Ein Klick auf einen Raum öffnet rechts Rolle, Status, offene und laufende Aufgaben,
Mission, letzte Aufgabe und Berichtslinie. `+`/`−`, Mausrad, Zwei-Finger-Gesten und
`Fit` steuern den Zoom; Ziehen verschiebt das Schiff, wobei an jedem Rand
mindestens 72 px des Schiffskörpers im Viewport bleiben; der Innenabstand
der Bühne zählt dabei nicht als sichtbares Schiff. Die Zoom-/Fit-Leiste liegt in jedem Zoom über
dem Schiffsinhalt. Die Darstellung ist Pixel-Art auf Canvas ohne 3D-Framework und
bleibt bei 250 % Schrift in zwölf Ansichten und drei Breiten ohne Überläufe.

Die Schiffsbühne ist responsiv: Bis 1099 px Viewportbreite gilt die kompakte
1500-px-Fassung. Ab 1100 px aktiviert sich der 2400-px-Grossmodus mit 150 px hohen
Agentenräumen, 180 px hohen Gemeinschaftsräumen, 270 px hohen Hangar-/Warp-Räumen
und 18 px breiten Türen. Die reichere Kunst aus dem 2400-px-Anhang liegt im
eigenen Modul `ship-gross.js`; der kompakte Modus behält seine bisherige Kunst.
Beim Überschreiten der Grenze werden DOM, Kunst und Zoom neu aufgebaut. Auf
Desktop startet die Ansicht als grosser, lesbarer Ausschnitt (ca. 64–78 %);
der «Fit»-Knopf setzt weiterhin den vollständigen Überblick.

### Selbstlernschleife und Video-Add-ons (28.11.2026)

Die Schleife ist kein simuliertes Lernversprechen. `orakel/company/learning.py`
lernt aus abgeschlossenen echten Trades des MT5-Demo-Kontos. Die echten Trades
kommen aus dem lesenden MT5-Block (`hole_mt5_block`, erwartetes Demo-Konto
5060216872 auf MetaQuotes-Demo) oder aus den Demo-Orders, die der Bot über den
Demo-Takt (`orakel demo-handel`, Job `demo`) nach den bestehenden Regeln selbst
eröffnet und schliesst, und werden über die aktive Auswahl je Symbol
(`auswahl`) der gewählten Strategie zugeordnet. Massgeblich ist die Auswahlzeit:
Nur Trades, die am oder nach ihr geschlossen wurden, zählen; ältere Trades
erhalten keine rückwirkende Zuordnung. Die Zuordnung läuft nur über das Symbol,
daher zählen manuelle Trades auf demselben Symbol mit. Fehlen echte Trades, ist die
Historie nicht lesbar, gehört das Konto nicht zum erwarteten Demo-Konto oder
lässt sich kein Trade zuordnen, liefert die API `data_state: empty` bzw.
`partial` und keine Gewichte; es werden keine Ersatzwerte oder Signale
erfunden. Der Backtest 2024 bleibt reine Vergleichsanzeige (`hud`, `quellen`,
`verlauf`) und fließt nicht in die Gewichte ein. Die Migration
`0007_lernen.sql` legt dafür nur zwei additive Tabellen an:
`strategie_gewichte` (aktuelle Momentaufnahme) und `lern_laeufe` (Audit der
letzten 50 Berechnungen). Beide werden nur geschrieben, wenn Gewichte aus
echten Trades entstehen. Bestehende Trades, Validierungen, Richterregeln und
Risikogrenzen bleiben unverändert.

Formel je Strategie: `Rohwert = 0,15 + 0,85 × Trade-Score`. Der Trade-Score
besteht aus Trefferquote, auf das mittlere absolute Netto normiertem mittleren
Netto und Profit-Faktor, gedämpft durch die Zahl der echten Trades. Das Gewicht
ist der Anteil am Rohwert aller Strategien mit echten Trades (Summe 100 %). Ein
einzelner Trade kann die Rangfolge nicht dominieren; mit wachsender Stichprobe
nähert sie sich der tatsächlichen Leistung im Demo-Konto.

Die Pipeline nutzt das gelernte Gewicht nur als **Rangfolge unter Kandidaten,
die den Richter bereits bestanden haben**. Ohne gespeicherte Gewichte gilt
neutral 1,0; ein einzelnes fehlendes Gewicht erhält das mittlere Gewicht der
gespeicherten Strategien. Der versiegelte Holdout, die Richter-Schwellen und alle
Risikogrenzen werden nicht abgeschwächt. Die Pipeline liest den MT5-Block
lesend (`hole_mt5_block`, im Test injizierbar) und aktualisiert nur bei
evidenzgedeckter Grundlage; ohne echte Trades bleibt der Speicherstand
unverändert. Fehler protokolliert die Pipeline als Ereignis, ohne den
Handelslauf zu verändern.

API (nur lesend bzw. neu berechnend, `Cache-Control: no-store`):

- `GET /api/company/learning` liefert den Block `echte_trades` (Status, Anzahl,
  Zuordnung, Netto-Summe, Konto und Fehler), die daraus berechneten
  `strategien`, die Trefferquoten-Heatmap, die Schleifenstufen und den Hinweis.
  Die Heatmap trägt `art: trefferquote` und `basis: geschlossene echte
  MT5-Demo-Trades`; sie ist keine Signalquelle. `speicherstand` meldet die
gespeicherten Gewichte samt Zeitpunkt und ob sie zum aktuell berechneten
Stand passen (`aktuell`). Die UI kennzeichnet Gewichte daher als «GESPEICHERT»
oder «BERECHNET · NICHT GESPEICHERT». `wirkung.nachher` misst die Veränderung
des Paper-Kontos seit dem Speichern (neue Kontozeile oder Paper-Entscheide)
und meldet `verfuegbar: false`, solange nichts Neues vorliegt. `hud`, `quellen`
und `verlauf` bleiben die Backtest-Vergleichswerte von 2024. Fehlen zum markierten Lauf
  passende Validierungen, meldet `hud.status` `unvollstaendig`; die P&L-Karte in
  Research nennt den Lauf dann «Unvollständiger Lauf» statt einer Ersatzsumme.
- `POST /api/company/learning/refresh` liest den MT5-Block, berechnet die
  Gewichte aus echten Trades und speichert sie nur, wenn eine Zuordnung
  existiert. Ohne Grundlage bleibt der Speicherstand unverändert. Beim
  Speichern merkt sich der Loop den Paper-Stand (`zustand.loop_vorher`) für
  Vorher/Nachher; Audit-Läufe tragen `validierungen = 0`, weil
  Richter-Ergebnisse nicht in die Gewichte einfliessen. Der Knopf
  «Neu berechnen» in Research ruft genau diese Route auf.

Beim Öffnen von Research lädt `orakel/web/static/js/ansichten/lernen.js` den Lernstand frisch von
`/api/company/learning`; HUD und Comms lesen denselben Cache. Der Trade-Marker
in Strategien liest dagegen ausschliesslich das Paper-Konto aus `/api/report`.
In Research steht oben die Loop-Karte mit MT5-Demo-Konto, liegender Acht,
Loop-Gewichten und Lernfortschritt; darunter bleiben der Backtest 2024 mit
32 px Abstand als reiner Vergleich, der Knopf «Neu berechnen», die Details mit
Brain, Gewichten und Heatmap sowie der Hinweis erhalten. Kontostand, Währung,
Konto-Nummer und geschlossene Trades kommen aus demselben MT5-Demo-Block wie
`/api/report`; die Paper-Buchhaltung ist kein Ersatz. Ohne geschlossene
Demo-Trades bleiben Verlauf und Zeitraum ausgeblendet. Ohne Grundlage nennt die
Seite klar «Noch keine Lerngrundlage» und «0 geschlossene echte
MT5-Demo-Trades». Strategien zeigen den Trade-Marker, das Schiff behält HUD
und Comms. Die P&L-Karte nennt beim Laden «Lernstand wird geladen», bei einem
API-Fehler «Lern-API nicht erreichbar» oder markiert den letzten geladenen
Stand als veraltet. Die Kurve ist auf die letzten 200 Trades begrenzt, die
Werte bleiben über alle Backtest-Trades kumuliert und zeigen eine Null-Linie.

Fünf der sechs Add-ons aus Video 5 sind umgesetzt und auf Research,
Strategien und das Schiff verteilt:

1. **Trefferquoten-Heatmap:** in Research. Anteil der Gewinn-Trades an den
   geschlossenen echten MT5-Demo-Trades je Strategie und Markt. Die Zellen
   zeigen Prozentwerte; leere Zellen bleiben leer. Es werden keine
   Live-Signale eingespeist oder vorgetäuscht.
2. **Strategy-Gewichte:** in Research. Balken, echte Trades, Netto und
   Profit-Faktor je Strategie; die Reihenfolge ist die gelernte Rangfolge.
3. **Strategy Brain und Lernstufen:** in Research. 2D-Canvas-Kugel mit Partikeln,
   Orbitalringen und einem beschrifteten Strategieorbit; ohne Daten dimmt sie
   und schreibt «KEINE LERNDATEN». Die Lernstufen stehen als umbrechendes
   Raster unter der Kugel, auf schmalen Viewports einspaltig. Die drei
   Research-Karten sind auf grössere Schrift und besser lesbare Heatmap-Werte
   ausgelegt; bei sehr grosser Schrift scrollt die Heatmap innerhalb ihrer Karte.
4. **Agenten-Aktivitätsstrom:** «SHIP COMMS» bleibt im Schiff und zeigt offene
   Aufgaben und die letzten Backtest-Trades; die Trade-Zeilen sind als
   «BACKTEST-TRADE» markiert. Der Kopf nennt den Datenstatus samt Zeitpunkt
   statt «LIVE»; ohne Aktivität bleibt der Strom leer.
5. **Trade-Marker:** in Strategien. Er zeigt ausschliesslich das Paper-Konto
   des Bots: Status, Equity, Cash, offene Positionen und letzten Takt aus
   `/api/report`; darunter die offenen Paper-Positionen aus
   `cockpit.positionen` mit Einstieg, letztem Schlusskurs, Stop, unrealisiertem
   Ergebnis in Prozent und USD sowie einer ehrlichen Leerzeile ohne Position.
   Der Status kommt aus `cockpit.bot`: «TAKT AKTUELL», wenn das Backend den
   Takt als laufend meldet, «TAKT VERALTET», wenn es steht oder der Takt aus
   der Zukunft kommt, «GESTOPPT» beim Risikostopp, «KONTO OHNE TAKT» bei
   vorhandenem Konto ohne Takt und «NOCH KEIN TAKT» ohne beides. Backtest-Trades aus
   Validierungen erscheinen hier nicht mehr. Sie bleiben Thema von Lab und
   Research; der frühere Chart mit 120 historischen Punkten, die
   Kürzelleisten und die Backtest-KPI-Zeile sind entfernt. Alle Werte stammen
   aus SQLite; fehlt ein Kurs oder ein Paper-Takt, bleibt die Zelle «–», statt
   einen Wert zu erfinden. Unter 520 px werden die Positionen zu Karten mit
   Beschriftung je Wert; bei 240 px ist kein Text beschnitten.

Der dauerhafte Browser-Test dafür ist `scripts/pruefe-trade-panel.mjs`; er
vergleicht eine leere, eine Backtest-Kopie mit genau einem geschlossenen
Backtest-Trade und eine mit zwei Paper-Positionen bestückte Seed-Kopie. Die
Backtest-Kopie darf im Panel weder Zahl noch Chart, Kürzel oder Liste
rendern. Die belegte Kopie enthält zusätzlich 134 Backtest-Trades; geprüft
werden die Trade-Marker unter `#/strat`, dabei das Paper-Konto mit Status und
vier Kennzahlen, die Tabelle gegen `cockpit.positionen`, lesbare
Schriftgrössen und kein Backtest-Rest, ein gestubbter Paper-Konto-Zustand mit
Equity, Cash sowie frischem, 23 h altem, zukünftigem, 2020er und fehlendem
Takt, die 240-px-Karten ohne Beschnitt samt langem Symbol und langer Strategie,
den Positionskopf ohne Wortriss bei 280 px/250 %, die Heatmap unter `#/research`, bei 1099 px das
Ausblenden von HUD und Comms im Schiff bei sichtbarer Trade-Tabelle sowie bei
1100 px alle sechs Spalten und den horizontalen Überlauf der Tabelle. Bei
1100 px prüft er zusätzlich das HUD mit vier Zellen ohne P&L,
`PAPER-KONTO · 2 OFFEN` im Trade-Panel, «BACKTEST-TRADE» in den Comms und
den Datenstatus statt «LIVE». In Research prüft er die Karte
«BACKTEST-P&L (USD)» mit der Netto-Summe des letzten abgeschlossenen Laufs,
der Gesamtsumme aller Trades, der Gewinn-/Verlust-Aufteilung und dem
kumulierten Verlauf; Beschriftung, Basis, Wert, Meta, Gesamtsumme, Aufteilung
und Kurven-Caption dürfen nicht beschnitten werden. Beim verzögerten Lernstand
prüft er den Ladezustand, bei HTTP 500 den Fehlerzustand und nach einem
fehlgeschlagenen Neuberechnen den veralteten Stand. Zusätzlich prüft er,
dass `/` mit `Cache-Control: no-cache` antwortet und die versionierten
Asset-URLs geladen werden. Er ist als CI-Job
`Trade- und Lern-Panel-Test` verdrahtet. HUD und Comms sind ab 1100 px sichtbar;
Research und Strategien bleiben auch darunter ihre eigenen, responsiven
Ansichten. Das HUD zeigt Crew, aktive Agenten, offene Aufgaben und den
Schleifenstatus. Die P&L des letzten abgeschlossenen, deduplizierten Laufs
steht in Research über den Strategie-Panels, zusammen mit der Gesamtsumme
aller Trades, der Gewinn-/Verlust-Aufteilung und dem kumulierten Verlauf; die
Wertebasis bleibt `/api/company/learning` und `hud-pnl`. Die
Weltkugel zeigt jetzt echte Landpunkte aus Natural Earth 1:110m (Public
Domain, lokal unter `orakel/web/static/data/world-land.json`); es gibt keinen
externen Kartenabruf. Die Datenanbindung bleibt `/api/globe`.
Die Quellenliste der Weltkugel führt Scientific Research (ScienceDaily),
Books & Publications (Guardian Books), Video Intelligence (Vimeo Staff Picks)
und External Research (NBER) über eigene RSS-Feeds und zeigt ihren
Datenstatus statt «kein Feed konfiguriert». Kopfzeile, Fußzeile und HUD
trennen Quellenkanäle von Meldungen: Die Kopfzeile zählt die Kanäle, die
Zeilen zeigen die Meldungen je Kanal. Marktsymbole erscheinen im Markt-Kanal
separat; Fußzeile und HUD nennen nur die Meldungssumme, das HUD zusätzlich
die Marktsymbole. Bis 1000 px ist die Fußzeile ausgeblendet; die Einheiten
stehen dort im HUD. Ab 1001 px ist sie wieder sichtbar. Bis 1220 px bleibt die
Quellenleiste schmal; die Aktivitätsanzeige ist ab 1001 px auf 38 % der Bühne
begrenzt, damit auch lange Meldungen an den Grenzen 1051 und 1221 px nicht mit
dem HUD kollidieren.

### Verworfener 3-Spalten-Stand

Ein unversionierter Entwurf mit drei Abteilungen pro Reihe, vier Schächten, Gang je
Reihe, Schirmraum je Abteilung und Kiel sowie einem lesbaren Start-Zoom (90–125 %,
erste Abteilung zentriert) ist verworfen und soll nicht ohne neue Entscheidung zu den
Prüfregeln neu gebaut werden.

Vergleichsmessung auf derselben Bühne (Fenster 1600×1200, Bühnenhöhe 860 px):
3 Spalten Fit 27 %, Welt 2400×3100, Abteilung 190 px, 227 Canvases; 2 Spalten
Fit 31 %, Welt 2400×2743, Abteilung 335 px, 195 Canvases. Der Start-Zoom zeigte
bei 432 px 97 % (Abteilung 387 px), bei 390 und 320 px 90 %; bei 320 px war die
erste Abteilung seitlich angeschnitten.

Die Pflichtprüfungen lehnten den Stand ab:

- `text250`: sechs Befunde bei 360/320/280 px – Viewport-Inhalt 1237>342 px und
  Schiffsrand rechts 1246>360 px, weil jede Zoomstufe über «Fit» die pannbare Bühne
  über den Viewport hinauslaufen lässt.
- `Touch-Test`: bei 390 px war der kleinste Raum 14,8 px breit statt mindestens
  24 px, weil drei Spalten à fünf Räumen bei «Fit» zu dicht stehen.

Beides wäre nur durch Abschwächen der Pflichtprüfungen grün geworden; deshalb bleibt
die 2-Spalten-Fassung. Auf ihr gemessen (Fenster 1600×900, Bühnenhöhe 720 px):
320 px Fit 19 % (kleinster Raum 19,6×20,4 px), 390 px 24 % (24,4×25,5 px),
432 px 26 % (27,3×28,5 px), 1600 px 26 % (37,9×38,3 px). «Fit» ist das Minimum
aus Breiten- und Höhenfaktor; die flachere 900-px-Bühne begrenzt hier die Höhe und
ergibt deshalb 26 % statt der 31 % aus der 860-px-Vergleichsbühne. Die 27 % der
3-Spalten-Fassung und die 31 % der 2-Spalten-Fassung sind dagegen direkt
vergleichbar, weil beide auf derselben 860-px-Bühne gemessen wurden.

Die Anzeigen lesen `/api/report`, `/api/betrieb`, `/api/sekretariat` sowie
`/api/company/overview`, `/api/company/agents` und `/api/company/tasks`; fehlende
Werte bleiben leer. Die Form von Bericht und Übersicht prüfen
`scripts/report-api-pruefung.mjs` und `scripts/company-api-pruefung.mjs` mit
`--url` gegen eine laufende API, ohne Browser. Agentenstatus und offene Aufgaben aktualisieren sich alle
30 Sekunden, solange die Ansicht geöffnet ist. Die Ansicht ist eine Darstellung,
keine neue Datenquelle und keine Automation.

Geprüft wird der Querschnitt mit der vollständigen pytest-Suite (laut Haupt-README 1.904 bestandene Tests, Stand 26.12.2026), dem 250-%-Lauf über zwölf
Ansichten und drei Breiten sowie dem Negativtest, der sechzehn absichtliche
Fehler — darunter ein fehlender Abteilungstab, ein fehlender und ein
zusätzlicher Agent, eine doppelte Agenten-ID bei gleicher Agentenzahl, ein
fehlender Widerspruchsgrund, eine fehlende Widerspruchssicherheit sowie
abgeschnittener Inhalt, überlappende statische Steuerelemente und ein
fehlender Fokusring — erkennen muss. Der sichtbare
Agenten-Querschnitt und die Detailspalte werden zusätzlich im Browser auf 103
Räume, elf Abteilungen, zwei Gemeinschaftsräume und Zoom ohne Seitenfehler geprüft.

**Noch nicht umgesetzt:** 3D-Welt und begehbare Decks (zurückgestellt),
autonomes Management, Mitternachtskonferenz als Führungsgremium, LLM und
Echtgeld-Broker-Orders (bewusst kein Codepfad). Demo-Orders laufen nur über die
verifizierte Demo-Freigabe für Konto 5060216872 auf MetaQuotes-Demo.
Agentenkommunikation und persönliche Gedächtnisse sind als Detailspalte und API
umgesetzt.

Der Agenten-Querschnitt ist der aktuelle sichtbare Teil des 2D-Ausbaus. Die
Company-API für Übersicht, Agentenstatus, Aufgaben, Detailprofile, Nachrichten,
Raumstatus, die letzte Konferenz und SSE-Snapshots ist umgesetzt. Agenten-
kommunikation mit Threads/Quittung und persönliche Gedächtnisse sind ergänzt; die
Detailspalte im Raumschiff zeigt Nachrichten und Erinnerungen und erlaubt Senden
sowie Quittieren. Broadcasts werden pro Absender durch einen persistenten
Cooldown und ein 24-Stunden-Limit gebremst; offene Quittungen erzeugen nach
Frist eine nicht quittungspflichtige Erinnerung im selben Thread. Als
Nächstes folgt die inhaltliche Vertiefung der Agentenarbeit — weiterhin ohne
Echtgeld-Orders; Demo-Orders nur über den freigegebenen Demo-Weg. Ein 3D-Ausbau
ist nicht freigegeben.

<h2 id="betriebsgrenzen">Betriebsgrenzen</h2>

Paper-only bleibt für Echtgeld eine harte Grenze: Es gibt keinen Codepfad zu
Echtgeld-Broker-Orders, keine freie Shell für Agenten und keine automatische
Änderung von Risikogrenzen, Auth oder Secrets. Demo-Orders sind nur für das
verifizierte MT5-Demo-Konto 5060216872 auf MetaQuotes-Demo freigegeben. Die 2D-Darstellung ist eine Ansicht auf SQLite
und den Vault; sie erzeugt weder Daten noch Beschäftigung. 3D und begehbare Decks
sind nicht freigegeben.

## Offene Entscheidungen für die nächsten Phasen

Die Freigabe für Phase 1 wurde erteilt; die 2D-Ansicht ist umgesetzt. Die früheren
3D-Fragen sind damit **zurückgestellt, nicht beantwortet**:

1. Die 8-Deck-/49-Raum-Planung bleibt Planung. Die aktuelle 2D-Ansicht hat 103
   Agentenräume in elf Abteilungen und ist keine 3D-Umsetzung.
2. 3D (First-Person, Three.js, restliche Decks) ist nicht freigegeben.
3. Keine LLM-Pflicht: Die Agenten arbeiten deterministisch und datengebunden.
4. Offen bleiben autonomes Management und die Konferenz als Führungsgremium;
   Agentenkommunikation und persönliche Gedächtnisse sind umgesetzt.

Der aktuelle Arbeitsstand liegt in `orakel/company/` und
`orakel/migrations/0002_company.sql`; der 2D-Agenten-Querschnitt liegt in
`orakel/web/static/`. Phase 1 ist implementiert, getestet und committet.
