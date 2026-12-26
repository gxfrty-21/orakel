# Video-Auswertung: Stadt, Roboter, Bots und Spielideen

**Stand:** 24. Dezember 2026

**Grundlage:** Zwei Lieferungen. **Teil 1 (22. Dezember 2026):** 6
Instagram-Beiträge (5 Reels, 1 Foto-Beitrag); die 16 Trading- und Marktvideos
stehen in [Video-Auswertung Trading](video-auswertung-trading.md).
**Teil 2 (24. Dezember 2026):** 15 neue Beiträge (14 Reels, 1 Foto-Beitrag);
die übrigen 12 stehen in [Video-Auswertung Trading](video-auswertung-trading.md).

**Wichtige Hinweise:**

- Dieses Projekt handelt ausschliesslich **Paper**. Die Auswertung ist keine
  Anlage-, Rechts- oder Steuerberatung und keine Aufforderung, Geld
  auszugeben, Konten anzulegen oder Produkte zu kaufen.
- Alle Reichweiten-, Umsatz-, Star- und Verkaufszahlen sind Angaben der
  jeweiligen Creator, sofern nicht ausdrücklich eine externe Prüfung steht.
- Alle Beiträge sind Instagram-Inhalte. In Teil 1 waren Seitentext, Caption,
  Kommentare und Vorschaubild abrufbar, aber kein Transkript und kein
  Bewegtbild-Audio. In Teil 2 wurden die 14 Reels zusätzlich als Video geladen,
  mit einer lokalen Spracherkennung (faster-whisper, Modell small) transkribiert
  und über 9 Standbilder geprüft; der Foto-Beitrag wurde in voller Auflösung
  gelesen. Wo Zusatzinformationen von einer externen Website, aus der
  GitHub-API oder aus einer offiziellen YouTube-Hilfeseite stammen, ist das
  klar markiert.

## Kurzüberblick

| Nr. | Video / ID | Creator | Thema | Quellenlage |
| --- | --- | --- | --- | --- |
| 1 | DhEB0vlO1Bb | ai.lution | Side-Project-Stack für 0 $ statt 112,95 $/Monat | Caption vollständig, Cover |
| 2 | Df8t1G_Om6s | aisenseii | GTA-6-Clips aus Live-Videos mit Claude Code | Caption, Cover, Kommentare |
| 3 | DgjJc3YNUMP | felipe.sf.insider | Design-Systeme in Markdown für AI-Coding-Agenten | Foto-Beitrag, Caption, GitHub geprüft |
| 4 | Dgh0T2_KxNa | many.talks.biz | Story-Dopamin-Loop und Claude-Skill | Caption, Cover, Kommentare |
| 5 | Dgn0n57uWdN | segmentzerostories | Coded Shorts Studio für 3D-Shorts | Caption vollständig, Cover |
| 6 | DhDXZ5wOkro | getripping | Claude/Ripping für Instagram-zu-SaaS-Content | Caption dünn, Cover, Produktwebsite als Zusatzkontext |

## 1. ai.lution — Side-Project-Stack für 0 $ statt 112,95 $/Monat (Instagram DhEB0vlO1Bb)

**Link:** [Instagram](https://www.instagram.com/reel/DhEB0vlO1Bb/)

**Quellenlage:** Instagram-Seite, vollständige Caption und Vorschaubild
abrufbar; kein Transkript. Der Creator gibt an, Preise und Limits am
17. Dezember 2026 auf den Anbieterseiten geprüft zu haben. Veröffentlichung:
17. Dezember 2026.

**Kernaussagen und Daten:**

Der Beitrag nennt vier Kostenblöcke und kostenlose Alternativen:

1. **E-Mail:** SendGrid Essentials (19,95 $) → **Resend Free**: 3.000 E-Mails
   pro Monat, 100 pro Tag. Über 100 an einem Tag schlägt der Versand fehl;
   dann für den nächsten Tag in eine Queue legen.
2. **Hosting:** Vercel Pro (20 $) → **Cloudflare**: statische Seiten kostenlos
   und unbegrenzt; Workers liefern 100.000 Requests pro Tag mit jeweils 10 ms
   CPU-Zeit. **Vercel Hobby** ist nur für persönliche, nicht-kommerzielle
   Nutzung erlaubt.
3. **Datenbank:** Supabase Pro (25 $) → **Supabase Free** mit 500 MB reicht
   bei täglicher Nutzung; pausiert nach 7 Tagen Leerlauf. **Neon Free** schläft
   nach 5 Minuten und wacht bei der nächsten Abfrage auf.
4. **Server:** DigitalOcean 8 GB (48 $) → **Oracle Always Free**: 2 Arm-Kerne
   und 12 GB RAM, nur in der Home-Region; Kapazität kann ausgehen.

Die Summe der vier bezahlten Dienste beträgt 112,95 $ pro Monat. In den
Kommentaren kommen weitere Vorbehalte: Oracle sei nicht garantiert und könne
OOM-Fehler werfen; ein 6–10-$-VPS bei Contabo, OVH oder DigitalOcean sei
robuster; Cloudflare könne auch Datenbank und Hosting übernehmen; für Email
werde alternativ mailcow genannt. Das sind Kommentar-Meinungen, keine
Aussagen des Creators.

**Nutzen und Übertrag auf Stadt, Roboter, Bots und Spielideen:**

- **Prototypen-Stack:** Für kleine Bots, Spielprototypen, Simulations-
  Dashboards oder eine Stadt-Demo können Cloudflare Static/Workers, Resend,
  Supabase/Neon und Oracle ARM die Startkosten senken.
- **Architektur-Fragen zuerst klären:** Workers mit 10 ms CPU eignen sich
  nicht für schwere Simulationen oder dauerhafte Spielserver. Oracle ARM mit
  12 GB RAM ist für Bots/Simulationen interessanter, aber region- und
  kapazitätsabhängig. Schlafende Datenbanken brauchen Aufwachlogik oder
  einen Cron-Ping; das ist Betriebsaufwand.
- **Für Orakel als Kosten-Checkliste:** Limits, ToS, Backups, Monitoring und
  Ausfallverhalten vor einem Wechsel prüfen; kostenlose Tiers sind keine
  Garantie für dauerhaften Betrieb.

**Grenzen:**

- Preise und Free-Tier-Limits ändern sich; die Angaben sind ein Creator-Stand
  vom 17. Dezember 2026 und nicht erneut bei jedem Anbieter geprüft.
- 0 $ gilt nur, solange Limits, Region und nicht-kommerzielle Bedingungen
  passen. Migrations-, Wartungs- und Ausfallkosten sind nicht eingerechnet.

## 2. aisenseii — GTA-6-Clips aus Live-Videos mit Claude Code (Instagram Df8t1G_Om6s)

**Link:** [Instagram](https://www.instagram.com/reel/Df8t1G_Om6s/)

**Quellenlage:** Instagram-Seite, Caption und Kommentare abrufbar; kein
Transkript. Öffentliche Interaktion: 2.200 Likes, 576 Kommentare. Die
Kommentare bestehen überwiegend aus dem Wort „Clipper“.

**Kernaussagen und Daten:**

- Aussage: „Make GTA 6 Clips from live videos using Claude Code.“ GTA 6 sei
  ein „generational goldrush“; man solle es nicht verpassen.
- Das Video selbst sei ebenfalls **von KI erstellt**. Man könne auch andere
  KI-Agenten wie ChatGPT zur Videoerstellung nutzen.
- Es werden keine Zahlen zu Reichweite, Umsatz oder Conversion genannt und
  kein konkreter Workflow gezeigt.
- **Externe Einordnung (22.12.2026):** GTA 6 ist laut
  [Rockstar Newswire](https://www.rockstargames.com/newswire/article/39akk424a9oo53/grand-theft-auto-vi-now-available)
  am 19. November 2026 weltweit für PlayStation 5 und Xbox Series X|S
  erschienen. Das Reel bezieht sich damit auf ein aktuelles Release, nicht auf
  ein kommendes Spiel.

**Nutzen und Übertrag auf Stadt, Roboter, Bots und Spielideen:**

- **Clip-Fabrik als Idee:** Bei einem grossen Spiele-Release Live-Streams
  oder Gameplay-Videos nach Highlights durchsuchen, vertikal schneiden,
  untertiteln und plattformgerecht veröffentlichen. Das lässt sich als
  wiederholbare Pipeline mit Claude Code oder anderen Agenten bauen.
- **Für Spielideen und Stadtprojekte:** Derselbe Ansatz lässt sich für
  eigene 3D-Szenen, Simulationsläufe oder Devlogs nutzen: automatisch
  Highlights aus langen Aufnahmen ziehen und als Kurzvideo aufbereiten.
- **Trendfenster prüfen:** Der Beitrag setzt auf das aktuelle GTA-6-Release
  und Trends; eigene Inhalte, Rechte und Plattformregeln sind vorher zu
  klären.

**Grenzen:**

- Reine Hype- und Ideen-Caption ohne Workflow, Zahlen oder Ergebnis. Der
  Hinweis auf KI-Erstellung des eigenen Videos ist ein Qualitäts- und
  Transparenzhinweis.
- Gameplay-, Live-Video- und Musikrechte, YouTube-/TikTok-Regeln zu
  wiederverwendeten Inhalten sowie KI-Kennzeichnung sind nicht behandelt und
  müssen eigenständig geprüft werden.

## 3. felipe.sf.insider — Design-Systeme in Markdown für AI-Agenten (Instagram DgjJc3YNUMP)

**Link:** [Instagram](https://www.instagram.com/p/DgjJc3YNUMP/)

**Quellenlage:** Foto-Beitrag, Caption, Kommentare und Vorschaubild abrufbar;
kein Video/Transkript. Veröffentlichung: 4. Dezember 2026. Das verlinkte
GitHub-Repository wurde am 22. Dezember 2026 über die GitHub-API geprüft.

**Kernaussagen und Daten:**

- Caption: Das Repo habe **100.000+ Stars** überschritten. Es sei eine
  Bibliothek mit **100+ Design-Systemen in reinem Markdown**, die jeder
  AI-Coding-Agent lesen und befolgen könne. Der Agent könne „design slop“
  vermeiden, indem er an Design-Systemen grosser Unternehmen ausgerichtet
  werde.
- Verlinktes Repo: [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md).
- **GitHub-Prüfung 22.12.2026:** 144.076 Stars, 15.481 Forks, MIT-Lizenz;
  Beschreibung: Sammlung von DESIGN.md-Analysen populärer Marken-Design-
  systeme, die man ins Projekt legt, damit Coding-Agenten eine passende UI
  erzeugen. Kommentare im Post zweifelten die 100.000 Stars an („100k huh“);
  die API bestätigt sie zum Prüfzeitpunkt.
- Hashtags: Startups, Tech, AI, San Francisco.

**Nutzen und Übertrag auf Stadt, Roboter, Bots und Spielideen:**

- **UI-Konsistenz für Agenten-Produkte:** Für Dashboards, Stadt- oder
  Roboter-Steueroberflächen und Bot-Tools lassen sich Design-Tokens,
  Komponentenregeln und Beispiel-Layouts als Markdown im Repo ablegen. Dann
  erzeugen Coding-Agenten eher konsistente statt zufälliger Oberflächen.
- **Als Benchmark nutzen:** Erst einige Referenz-Design-Systeme auswählen,
  daraus eigene kompakte `DESIGN.md` ableiten und mit Screenshot-Tests prüfen.
- **Mögliche Produktidee:** Kuratierte Design-System-Pakete für Nischen
  (z. B. Industrie-, Stadtplanungs- oder Spiele-UI) als eigene Markdown-
  Sammlung anbieten.

**Grenzen:**

- Die Sternzahl ist Popularität, kein Qualitäts- oder Passgenauigkeitsbeweis.
  Fremde Marken- und Designinhalte können urheber- oder markenrechtlich
  relevant sein; Lizenz und Attribution des Repos vor Übernahme prüfen.
- Markdown-Designregeln ersetzen keine visuelle Prüfung mit echten Nutzern.

## 4. many.talks.biz — Story-Dopamin-Loop und Claude-Skill (Instagram Dgh0T2_KxNa)

**Link:** [Instagram](https://www.instagram.com/reel/Dgh0T2_KxNa/)

**Quellenlage:** Instagram-Seite, Caption, Kommentare und Vorschaubild
abrufbar; kein Transkript. Vorschaubild: „Storytelling so addictive they
can’t skip – 4 steps“ mit Claude- und Instagram-Symbol, „The dopamine loop“
und „Free skill“. Öffentliche Interaktion: 842 Likes, 677 Kommentare,
davon viele „Loop“. Veröffentlichung: 4. Dezember 2026.

**Kernaussagen und Daten:**

- Der Beitrag nennt vier Schritte eines „dopamine addiction loop“, den er mit
  der Psychologie von Casinos vergleicht:
  1. **Stakes:** eine Figur, mit der man mitfiebert, etwas, das auf dem Spiel
     steht, und Dringlichkeit.
  2. **Die grosse Frage:** genug Kontext geben, damit im Kopf des Zuschauers
     eine Frage entsteht.
  3. **Der Head Fake:** Erwartung A aufbauen und die Geschichte dann auf B
     schnappen lassen.
  4. **Der Re-Hook:** den nächsten Loop öffnen, sobald der letzte schliesst.
- Gute Geschichten liefen einen Loop, grossartige mehrere hintereinander.
- Der **Story-Loop-Skill** führe alle vier Schritte an jedem Skript in Claude
  aus; das **Pozy-Plugin** postet das Video. Kommentar „LOOP“ liefert laut
  Caption Skill, Einrichtungsguide und Plugin.
- Die Formulierung „wissenschaftlich unmöglich zu überspringen“ ist eine
  Werbeaussage. Ein wissenschaftlicher Beleg oder eine Studie wird im
  Beitrag nicht genannt; der Begriff „Dopamin-Loop“ wird hier als
  Copywriting-Framework verwendet.

**Nutzen und Übertrag auf Stadt, Roboter, Bots und Spielideen:**

- **Content- und Skriptvorlage:** Die vier Schritte sind auch für Game-
  Trailer, Devlogs, Spielideen-Pitches, Demo-Videos von Robotern oder
  Stadtprojekten nutzbar: Figur/Risiko/Dringlichkeit → offene Frage →
  überraschende Wendung → neuer Hook.
- **Interaktive Bots und Spiele:** Offene Fragen und überraschende Wendungen
  als Quest- oder Dialogstruktur einsetzen; nach dem Auflösen sofort die
  nächste Frage aufbauen.
- **Als Claude-Skill kapselbar:** Ein wiederverwendbares Skill mit Prüfschritten
  für Stakes, grosse Frage, Head Fake und Re-Hook ist eine kleine, direkt
  testbare Automatisierungsidee.

**Grenzen:**

- Keine unabhängige Evidenz für die Wirkung; Plattform-Marketing für Skill und
  Plugin. Ein Kommentar wirft „Content stoling“ vor – der Vorwurf ist nicht
  geprüft.
- Casinovergleiche und Clickbait-Mechaniken können manipulativ wirken;
  Wahrheitsgehalt, Einwilligung und Plattformregeln sind zu beachten.

## 5. segmentzerostories — Coded Shorts Studio für 3D-Shorts (Instagram Dgn0n57uWdN)

**Link:** [Instagram](https://www.instagram.com/reel/Dgn0n57uWdN/)

**Quellenlage:** Instagram-Seite, vollständige Caption, Kommentare und
Vorschaubild abrufbar; kein Transkript. Vorschaubild: „STUDIO! 0“ und
„Follow first so the DM can reach you“. Öffentliche Interaktion: 2.300 Likes,
3.600 Kommentare (überwiegend „Studio“). Veröffentlichung: 6. Dezember 2026.

**Kernaussagen und Daten:**

- Beworben wird **Coded Shorts Studio**, ein Paket für 3D-Shorts mit Claude
  Code; der Beitrag ist ein Time-Lapse: „Ein neuer Film dauert mit deinem
  eigenen Claude Code Stunden.“ Der Link sei im Profil.
- **Voraussetzungen:** Computer, Chrome oder Edge, Node und ein bezahlter
  Claude-Plan.
- **Eigene Ergebnisse laut Caption:** YouTube-Kanal mit **12,3 Mio. Views**
  im Zeitraum **29. November bis 5. Dezember 2026** (Quelle laut Creator:
  YouTube Studio), ausdrücklich „meine Ergebnisse, kein Versprechen“.
  **350+ Käufer in 70+ Ländern** über Gumroad im Zeitraum **28. November bis
  6. Dezember 2026**.
- Die **Festung**, der **Tunnel** und die **Personen** stammen aus der
  Bibliothek des Packs; der **Host** ist nicht im Pack enthalten.
- Hashtags: Claude Code, 3D-Animation, YouTube Shorts, Faceless Content,
  Animation.

**Nutzen und Übertrag auf Stadt, Roboter, Bots und Spielideen:**

- **Produktisierte 3D-Pipeline:** Ein wiederverwendbares Claude-Code-Setup,
  das aus Code 3D-Szenen und Kurzfilme erzeugt, lässt sich als Paket
  verkaufen oder intern für Stadt-, Roboter- und Spielwelten nutzen.
- **Asset-Bibliothek als Produkt:** Festung, Tunnel und Figuren sind
  wiederverwendbare Bausteine. Der fehlende Host zeigt eine Lücke bzw. ein
  Upselling-Potenzial für ein eigenes Character-/Host-Paket.
- **Vertriebskanal YouTube Shorts:** Faceless-3D-Shorts sind ein testbarer
  Kanal für Spielideen, Weltaufbau und Storytelling. Die Zeitangabe „Stunden
  pro Film“ hilft bei der Aufwandsschätzung.
- **Für Bots/Roboter:** Das Muster – Code erzeugt Visuals, ein Agent rendert
  und vertont – lässt sich auf Simulations-Demos und Roboter-Erklärvideos
  übertragen.

**Grenzen:**

- Die Erfolgszahlen sind selbst berichtet (YouTube Studio, Gumroad) und nicht
  unabhängig geprüft; „kein Versprechen“ steht ausdrücklich in der Caption.
- Der Beitrag zeigt nur ein Time-Lapse, keine Schritt-für-Schritt-Anleitung.
  Kaufpreis, Lizenzumfang und tatsächliche Qualität des Packs gehen aus der
  abrufbaren Quelle nicht hervor.
- 3D-Rendering, Hosting, Musik-/Stimmlizenzen und YouTube-Monetarisierungs-
  regeln für wiederverwendete/künstliche Inhalte sind offene Punkte.

## 6. getripping — Claude, 2.000 Nutzer und das Ripping-System (Instagram DhDXZ5wOkro)

**Link:** [Instagram](https://www.instagram.com/reel/DhDXZ5wOkro/)

**Quellenlage:** Instagram-Seite und Caption abrufbar; kein Transkript. Die
Caption lautet nur: „Claude got me 2,000 users, then fired me“. Die Kommentare
bestehen fast alle aus „Rip“. Das Vorschaubild zeigt eine animierte Figur vor
einem Ripping-Dashboard mit Traffic-Spike und neuen Nutzern. Veröffentlichung:
17. Dezember 2026. Der Beitrag ist ein Teaser; die Produktdetails stammen
von der Anbieter-Website [getripping.com](https://www.getripping.com/) (Abruf
22. Dezember 2026) und aus gleichlautenden Kampagnen-Beiträgen, nicht aus dem
Video selbst.

**Kernaussagen und Daten:**

- **Aus dem Reel:** Nur der Hook „Claude got me 2.000 Nutzer, dann hat mich
  Claude gefeuert“ sowie die Aufforderung zur Kommentierung in Varianten
  derselben Kampagne („Just Comment RIP, and I'll send you the system!“).
  Laut Web-Suche haben andere getripping-Beiträge genau diesen Zusatz, z. B.
  [dieser Beitrag](https://www.instagram.com/reel/DgJs4lHqJnY/) und
  [dieser Beitrag](https://www.instagram.com/reel/DgahKU-h7D2/); das wurde
  nicht im aktuellen Reel-Text gefunden.
- **Aus der Produktwebsite (Anbieterangaben, nicht unabhängig geprüft):**
  Ripping positioniert sich als „Turn Instagram Into A Money Printer For Your
  SaaS“: kurze Inhalte, die eine Zielgruppe aufbauen und zum Kauf führen.
  Voraussetzung ist **Claude Code** (Max empfohlen). Ablauf: Account anlegen,
  Claude und Instagram verbinden, Inhalte erzeugen.
- **Workflow laut Website:** Gewinner-Reels finden → Skript in eigenen Worten
  → fertiges Video mit eigener Stimme, Gesicht und Motion Graphics → Posting
  bzw. Trial Reels planen → Analytics auswerten → Gewinner in neue Hooks,
  Videos und Carousels verwandeln. Zusätzlich „Virality Brain“ zur Bewertung
  von Reels vor dem Posten und eigene Stile.
- **Preise laut Website:** Growth **99 $/Monat** (zuvor 199 $), 7 Tage Test,
  bis zu 250 Videos pro Monat, 10 Sub-Accounts und 10 Instagram-Accounts,
  Nutzung des eigenen Claude-Kontos. Done-For-You **2.500 $/Monat** mit 30–120
  Videos und wöchentlichem Sync (Warteliste).
- **Behauptungen des Anbieters:** 100+ Solo-Gründer hätten 10.000 $/Monat
  erreicht, 4 Exits, über 8 Mio. $ Umsatz und 251.000 Follower; ein Beispiel-
  Dashboard nennt für @getripping in 30 Tagen 2,9 Mio. Views, 974.000 erreichte
  Konten, +13.358 Follower und Top-Reels mit 550.000, 387.000 und 333.000
  Views. Auch „Official Meta Partner“ und „v2.1.2“ stehen auf der Seite.

**Nutzen und Übertrag auf Stadt, Roboter, Bots und Spielideen:**

- **Produktisiertes Agenten-Team:** Ripping ist ein Beispiel dafür, wie ein
  Claude-Code-Workflow mit Daten, Studio und Verteilung als Abo-Produkt
  verkauft wird. Für eigene Tools (Stadt-Simulation, Roboter-Dashboard,
  Spiel-Ideengenerator) ist vor allem das Muster interessant: wiederholbarer
  Workflow plus Vorlagen plus Distribution.
- **Lead-Magnet-Mechanik:** Ein Kommentar-Trigger („RIP“) und eine DM mit dem
  System ist eine einfache Funnel-Idee. Sie darf nicht als Spam oder gegen
  Plattformregeln automatisiert werden.
- **Content für eigene Spiele/Bots:** Gewinner-Inhalte analysieren, in eigene
  Worte übersetzen, in wiederverwendbare Hooks und kurze Videos verwandeln –
  als manueller oder halb-automatischer Prozess testbar.

**Grenzen:**

- Das Reel enthält im abrufbaren Text **kein System, keine Zahlen und keine
  Anleitung**; alles Weitere ist Anbieter-Marketing. Umsatz-, Kunden- und
  Reichweitenaussagen sind nicht unabhängig belegt.
- Laufende Kosten (Abo plus Claude-Nutzung), Plattformabhängigkeit von
  Instagram und KI-Kennzeichnungspflichten sind nicht bewertet. Keine
  Konten anlegen, keine DMs automatisch versenden und kein Geld ausgeben.

## 7. Querschnitt: Muster für Stadt, Roboter, Bots und Spielideen

| Muster | Beispiele | Übertrag und nächster Prüfschritt |
| --- | --- | --- |
| Produktisierte Claude-Code-Workflows | Coded Shorts Studio, Story Loop + Pozy, Ripping, awesome-design-md | Wiederholbare Pipelines als Skill, Plugin, Asset-Paket oder Abo bauen. Vorher prüfen: echte Nutzernachfrage, Lizenzumfang, Wartungsaufwand, klare Grenzen. |
| Content als Distributionskanal | Ripping, Story-Loop, 3D-Shorts, GTA-6-Clips | Kurzvideos für Spielideen, Devlogs, Stadt- und Roboterdemos nutzen. Rechte an Footage/Musik/Stimme, KI-Kennzeichnung und Plattformregeln klären; keine Erfolgsversprechen übernehmen. |
| Günstige Infrastruktur | Cloudflare, Resend, Supabase/Neon, Oracle ARM | Für Prototypen und Bots geeignet, aber CPU-/Request-Limits, schlafende Datenbanken, Regionkapazität, Backups und ToS beachten. Kein Ersatz für Produktions-SLAs. |
| 3D-Welten und Asset-Packs | Coded Shorts Studio, GTA-6-Clips | Bibliotheken aus Festung, Tunnel, Figuren und Host-Lücke als Vorbild für eigene Stadt-/Spielwelt-Pakete. Code-generierte 3D-Szenen mit klaren Lizenzen und Qualitätsprüfung. |
| Story- und Quest-Strukturen | Story-Loop | Stakes, grosse Frage, Head Fake und Re-Hook für Spielquests, Dialoge und Trailer nutzen. Nicht manipulativ oder irreführend einsetzen; Wirkung messen statt behaupten. |
| UI-/Designsysteme für Agenten | awesome-design-md | Eigene kompakte Designregeln als Markdown für Dashboards und Simulationsoberflächen anlegen; mit Screenshot-Tests prüfen. Marken- und Lizenzrechte beachten. |

**Wichtigste Erkenntnis:** Keines der sechs Videos belegt einen belastbaren
finanziellen Erfolg unabhängig. Der Wert liegt in übertragbaren Mustern:
Automatisierung mit Claude Code, Produktisierung von Skills und Assets,
niedrige Prototypkosten, Content-Distribution und wiederverwendbare
Design- und Story-Bausteine. Für Orakel und eigene Projekte gilt: klein testen,
Rechte und Limits prüfen, keine Ausgaben und keine echten Konten ohne
ausdrückliche Entscheidung.

## 8. Quellenlage und nicht auswertbare Inhalte

- **Keine nicht erreichbaren Links in dieser Datei.** Alle 6 Beiträge wurden
  inhaltlich abgerufen.
- **Instagram:** Alle 6 Beiträge wurden über Seitentext/Caption, Kommentare
  und Vorschaubild ausgewertet. Ein Transkript oder Bewegtbild-Audio war über
  Seite, Embed und HTML nicht abrufbar.
- **Besonders dünn:** `DhDXZ5wOkro` enthält nur den Hook und ist ein Teaser;
  die Produktdetails stammen von der Anbieter-Website und gleichlautenden
  Kampagnen-Beiträgen. `DgjJc3YNUMP` ist ein Foto-Beitrag; die Starzahl wurde
  extern über die GitHub-API bestätigt. Bei `Df8t1G_Om6s`, `Dgh0T2_KxNa` und
  `Dgn0n57uWdN` sind die Captions selbst die Hauptquelle; Details aus dem
  Video (etwa ein Workflow oder genannte Werkzeuge) waren nicht als Transkript
  zugänglich und wurden nicht ergänzt.
- Alle Produkt-, Umsatz-, Reichweiten- und Verkaufszahlen sind Creator- bzw.
  Anbieterangaben, sofern nicht ausdrücklich die GitHub-Prüfung genannt ist.

---

# Teil 2: Stadt, Roboter, Bots, Spiele und Creator-Ideen vom 24. Dezember 2026

**Grundlage:** 15 bereitgestellte Links (14 Reels, 1 Foto-Beitrag). Alle 15
waren erreichbar. Die 14 Reels wurden als Video geladen, mit faster-whisper
(Modell small, CPU, int8) automatisch transkribiert und über 9 gleichmässig
verteilte Standbilder geprüft; der Foto-Beitrag wurde in voller Auflösung
gelesen. Captions, Kommentare und öffentliche Zahlen: Abruf 24. Dezember 2026.
Transkripte sind Maschinenoutput; Hörfehler sind möglich. Creator-Zahlen sind
nicht unabhängig geprüft, ausser sie sind ausdrücklich als extern geprüft
markiert.

## Kurzüberblick

| Nr. | ID | Creator | Thema | Quelle |
| --- | --- | --- | --- | --- |
| 1 | DgsS4GAv73V | timdanilovhi | 9 Gründe für Demonetarisierung von Faceless-Kanälen | Reel, Transkript, 9 Bilder |
| 2 | DhK_AAPtJky | davenickdaily | 468 demonetisierte Kanäle analysiert, 4 Muster | Reel, Transkript, 9 Bilder |
| 3 | DgbF-fPyEt2 | blakefakhoury | Demonetarisierung vermeiden: Website, Gesicht, viele Kanäle | Reel, Transkript, 9 Bilder |
| 4 | DgUJBZsPGK1 | blakefakhoury | Höhere Ad-Einnahmen mit langen Videos und Ad-Plätzen | Reel, Transkript, 9 Bilder |
| 5 | DgpmBULh3je | jet_zhong | Warnung vor KI-Roblox-Shorts, Longform und Body-Cam | Reel, Transkript, 9 Bilder |
| 6 | DgpwAgcOwm_ | segmentzerostories | Coded Shorts Studio: 1,2 Mio. Views, 8.976 $ | Reel, Transkript, 9 Bilder |
| 7 | DgmtV3ZtQ7e | leogrundstrom | PurffleShorts: kostenlose YouTube-Automation | Reel, Transkript, 9 Bilder |
| 8 | Df0oXvCiXka | cookin.code | YouTube Agent Skill mit 11 Skills und 21 Hook-Formeln | Reel, Transkript, 9 Bilder |
| 9 | DgXuxA9NkNn | davenickdaily | 9 Faceless-Nischen | Reel, Transkript, 9 Bilder |
| 10 | DgWWKm1yvIK | reelsuniai | Claude-Skill für „In This Town“-Videos | Reel, Transkript, 9 Bilder |
| 11 | DhGIGmgtbHV | sabodominik_ | Minecraft-Shorts mit Claude | Reel, Musik, 9 Bilder |
| 12 | DhSxmKTgkhD | dannybuildsai | Everything Claude Code (ECC) | Reel, Transkript, 9 Bilder |
| 13 | DhGCqCKytJB | gen.ai.works | 9 ML-Formeln | Foto, 1.080 px |
| 14 | DhSCD86tbrs | twentyai.xyz | Kirschblüten-Tal in three.js mit 9 Keywords | Reel, Transkript, 9 Bilder |
| 15 | DhBF-n2sW9Y | gecko_dark_mind | The Last Chairlift, 3D-Horror-Story mit Community-Vote | Reel, Transkript, 9 Bilder |

## 1. YouTube-Monetarisierung, Regeln und Geschäftsmodelle

### 1.1 timdanilovhi — „9 Gründe, warum YouTube Faceless-Kanäle demonetarisiert“ (Instagram DgsS4GAv73V)

**Link:** [Instagram](https://www.instagram.com/reel/DgsS4GAv73V/)

**Format und öffentliche Zahlen:** Reel, 25,7 s, 8. Dezember 2026; 1.900
Likes, 2.631 Kommentare (überwiegend „demonetization“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Video: YouTube demonetarisiere „Faceless-Kanäle einen nach dem anderen“;
  über 150 Kanäle hätten kürzlich die Monetarisierung verloren; er nennt
  „9 fundamentale Gründe“; Zuschauer sollen „demonetization“ kommentieren, um
  sein Prüf-Tool zu bekommen.
- Auf der Folie stehen in den geprüften Standbildern **acht** Gründe:
  1. immer dasselbe Skript, dieselben Zeilen;
  2. keine Meinung, der Erzähler nimmt nie eine Seite ein;
  3. immer dieselbe Titelformel;
  4. ein Thumbnail-Look, nicht unterscheidbar;
  5. ein Format, gleiche Länge, gleiche Struktur;
  6. Fabrik-Tempo, mehr als ein langes Video pro Tag;
  7. keine Marke, niemand weiss, wer dahintersteht;
  8. keine echte Person, kein Mensch im Video.
  Ein neunter Grund war in den geprüften Bildern nicht lesbar (vermutlich
  Köder für das Tool).
- Im Bild u. a. Beispielkanäle („Born History“, „Escape Stories“, „WW2 Escape
  Stories“) und ein Dashboard „Is Your Channel About To Get Demonetized?“.
- **Externe Einordnung (24.12.2026):** YouTube hat am 15. Juli 2025 die Policy
  „repetitious content“ in „inauthentic content“ umbenannt und klargestellt,
  dass massenproduzierte, generische, repetitive oder manipulative Inhalte
  nicht monetarisierbar sind; KI ist nicht pauschal verboten, entscheidend
  sind Originalität und Authentizität (YouTube-Hilfeseite 1311392).

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Checkliste für jedes Content-Projekt (Devlogs zu Stadt-/Roboter-/Spielideen):
  Skripte, Titel, Thumbnails und Formate variieren; Haltung zeigen;
  wiedererkennbare Marke/Person; nicht im Akkord produzieren. Das ist auch
  für YouTube-Automationsbots nützlich: Qualitätsregeln vor Menge.
- Der Kern ist ernst zu nehmen; das Tool selbst ist ein Lead-Magnet, keine
  neutrale Studie.

**Grenzen:**

- Die Liste ist unvollständig (8 statt 9 sichtbar); „150 Kanäle“ und die
  Wirkung des Tools sind nicht belegt. Demonetarisierung hat viele Ursachen;
  die Liste ist eine beobachtete Korrelation, keine Kausalität.

### 1.2 davenickdaily — 468 demonetisierte Kanäle und vier Muster (Instagram DhK_AAPtJky)

**Link:** [Instagram](https://www.instagram.com/reel/DhK_AAPtJky/)

**Format und öffentliche Zahlen:** Reel, 110,2 s, 20. Dezember 2026; 1.000
Likes, 176 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Behauptung: Er habe **468 demonetisierte Kanäle** analysiert; nur **28 %**
  hätten KI genutzt. KI sei nicht das Problem; YouTube baue selbst KI-Tools.
  Er habe einen Faceless-Kanal mit über **1.000 $ pro Tag**, der zu 99 % aus
  KI bestehe, und kenne Hunderte andere monetarisierte KI-Faceless-Kanäle.
- Vier Muster bei den demonetisierten Kanälen:
  1. **68 %** nutzten immer dieselbe Titelformel, z. B. ein Kanal mit 190.000
     Abonnenten, bei dem jedes Video „Evolution of …“ hiess. Empfehlung:
     mindestens 5–10 Titelformate rotieren.
  2. Dieselbe Geschichte mit anderem Hintergrund, z. B. ein Kanal mit 140.000
     Abonnenten: erst „gefangen im Walmart“, dann „im Target“, dann „in der
     Schule“ – im Kern dasselbe Video.
  3. Im Titel/Thumbnail etwas Krasses versprechen, das Video löst es nicht
     ein („the payoff never comes“).
  4. Realistische KI-Avatare, die sich als Ärzte oder Finanzberater ausgeben
     und auf sensiblen Themen Ratschläge geben.
- Fazit des Creators: YouTube entferne Konkurrenz; seine Kanäle seien voll
  monetarisiert; Liste mit über 1.000 monetarisierten Kanälen; kostenloser
  Kurs in seiner School-Community („OBF“, Kommentar „OBF“ oder Bio-Link).

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Konkretes Qualitätstor für jede Video-Pipeline: variierende Titelformate,
  eigenständige Story pro Video, Versprechen einlösen, keine KI-Persona als
  Experte für Gesundheit/Geld/Recht/Politik. Vor Automatisierung die Regeln
  prüfen, nicht danach.
- Die vier Muster decken sich mit den offiziellen YouTube-Kategorien
  „generic/repetitive“, „unsatisfying/off-putting“ und „AI personas on
  sensitive topics“ (externe Prüfung 24.12.2026).

**Grenzen:**

- Stichprobe, Methode und Kanalliste werden nicht gezeigt; die 468 Kanäle
  sind nicht nachprüfbar. Der Beitrag bewirbt die eigene kostenlose
  Community. „1.000 $/Tag“ ist eine Selbstangabe.

### 1.3 blakefakhoury — Demonetarisierung vermeiden mit Website, Gesicht und vielen Kanälen (Instagram DgbF-fPyEt2)

**Link:** [Instagram](https://www.instagram.com/reel/DgbF-fPyEt2/)

**Format und öffentliche Zahlen:** Reel, 67,7 s, 1. Dezember 2026; 222 Likes,
74 Kommentare (viele „Create“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Hook/Behauptung: „This is how I avoid getting demonetized, making 200 grand
  a month with faceless content.“ Er poste täglich „What if …“-Anime-Videos
  (Beispiel: „What if Obito were on team seven?“); ein gezeigter Kanal mache
  etwa **6.000 $/Monat**, über 90 Tage knapp **21.000 $**.
- Drei Massnahmen:
  1. **Publishing-Website:** Für den Kanal „The Amagi“ (Bild: 2,23 Mio.
     Abonnenten) gebe es `amagipublishing.com`; eine per Claude „vibe-codierte“
     Website gebe dem Kanal mehr Seriosität.
  2. **Gesicht in den Inhalt:** Z. B. „Harry Potter Theory“ zeigt am Anfang
     Gesicht/Intro und dann Fakten-Slideshows; dafür könne man auf
     Fiverr/Upwork einen UGC-Creator anheuern.
  3. **Viele Kanäle:** Selbst wenn einer demonetarisiert werde, spiele das
     keine Rolle. Seine eigene Software übernehme Generierung,
     Motion-Design und ElevenLabs-Stimmen („11 labs voices“).
- Kommentar-Trigger „create“ für Tool und Playbook.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Als Ideensammlung für Markenbildung und Diversifikation: eigene Website,
  menschliches Intro, mehrere Formate/Kanäle. Für eigene Projekte aktuell
  nicht als Massen-Kanalnetz geeignet – kein Budget, keine Konten, kein
  Spam.
- Wichtiger Lerneffekt: Ein Website-Link oder ein Intro-Gesicht ändert nichts
  an den YouTube-Regeln für Originalität. Wenn die Videos austauschbar
  bleiben, helfen die Tricks nicht.

**Grenzen:**

- „200.000 $/Monat“ ist nicht belegt und unklar (Umsatz? Gewinn? über wie
  viele Kanäle?). Die Screenshots wirken wie Studio-Zahlen, sind aber nicht
  auditiert. Die Taktik „viele Kanäle“ ist ausdrücklich ein Ausweichmanöver
  gegen Plattformrisiken und kann selbst gegen Regeln zu Massenproduktion
  verstossen. Der Beitrag verkauft ein Tool/Playbook.

### 1.4 blakefakhoury — Mehr Ad-Einnahmen mit langen Videos und Ad-Plätzen (Instagram DgUJBZsPGK1)

**Link:** [Instagram](https://www.instagram.com/reel/DgUJBZsPGK1/)

**Format und öffentliche Zahlen:** Reel, 54,8 s, 29. November 2026; 1.386
Likes, 326 Kommentare (viele „Create“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Behauptung: Er verdreifache die Ad-Einnahmen; ein Kanal habe im letzten
  Jahr **123.000 $** gemacht und zahle **26 $ pro 1.000 Views**, weil die
  Videos 1–2 Stunden lang seien.
- Tipp 1: In den Einstellungen unter Ad-Kategorien seien standardmässig
  Glücksspiel und Alkohol blockiert; wer beide erlaube, bekomme **30 %
  höheres RPM**.
- Tipp 2: Das kostenlose Tool „YouTube Ad Placer“ erlaube, die Zahl der Ad-
  Slots zu steuern. Statt YouTube-Default solle man „eine Ad alle 30 Sekunden“
  setzen; das verdreifache das RPM. Er räumt ein, YouTube werde nicht wörtlich
  alle 30 Sekunden eine Ad setzen, sondern so oft wie erlaubt.
- Kommentar-Trigger „create“ für Playbook/Community.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Für lange Devlogs/Dokumentationen (Stadt-Simulation, Roboter-Projekt, Bot-
  Bau) sind zwei Hebel notierbar: Video-Länge/ad-Slots und Ad-Kategorien.
  Wichtiger als Ad-Dichte ist aber Zuschauerbindung; zu viele Mid-Rolls
  können die Retention senken.
- Vor Änderungen im eigenen Kanal (falls später einer betrieben wird):
  RPM, Retention und Zuschauerzufriedenheit messen; Ad-Kategorien bewusst
  nach Markenrisiko wählen (Glücksspiel/Alkohol können unpassend sein).

**Grenzen:**

- Alle Zahlen sind Selbstangaben; Screenshots nicht auditiert. RPM.
  Einstellungen hängen von Land, Kanal-Art und YouTube-Regeln ab. Das
  „YouTube Ad Placer“-Tool wurde nicht unabhängig geprüft. „30 %“ und
  „Verdreifachung“ sind unbelegte Einzelangaben.

### 1.5 jet_zhong — Warnung vor KI-Roblox-Shorts, Longform und Body-Cam (Instagram DgpmBULh3je)

**Link:** [Instagram](https://www.instagram.com/reel/DgpmBULh3je/)

**Format und öffentliche Zahlen:** Reel, 48,2 s, 7. Dezember 2026; 216 Likes,
14 Kommentare (überwiegend kritisch: „LARP“, „Don't follow this scam follow
mine“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Er kritisiert einen anderen Creator, der behauptet, „Roblox“-Kurz­videos mit
  KI zu machen: Dessen YouTube-Analytics seien „sketchy“ und gefälscht; es
  zeige **42.000 $ aus 2 Mio. Views**. Shorts zahlten „in keiner Welt“ so
  viel, das müsse Longform sein.
- Gegenbeispiel: Sein eigener Faceless-Longform-Kanal habe **7,2 Mio. Views**
  und über **52.000 $** gemacht; das echte YouTube-Studio-Dashboard sehe
  anders aus als das gezeigte.
- Rat: Nicht mit solchen KI-Roblox-Short-Kanälen anfangen (wirke wie ein
  schnelles Geldschema, koste Geld und Zeit); besser einen Longform-Kanal
  starten. „If you want a really good niche start body cam.“
- Kommentare werfen ihm vor, selbst einen Kurs zu verkaufen und dasselbe zu
  tun.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Nützliche Warnung vor Analytics-Screenshots als Verkaufsargument: immer
  prüfen, ob Shorts- oder Longform-Einnahmen, Zeitraum und RPM zusammenpassen.
  Für eigene Spiel-/Stadt-Content-Ideen: Longform-Devlogs oder
  Dokumentationen haben oft höhere Monetarisierung, brauchen aber mehr
  Substanz.
- „Body Cam“ ist nur ein genanntes Beispiel für eine gefragte Longform-Nische,
  keine Empfehlung zum Nachbauen; Rechte, Gewaltdarstellung und echte
  Aufnahmen sind heikel.

**Grenzen:**

- Seinerseits keine Beweise außer einem Ausschnitt; die 52.000 $ sind nicht
  auditiert, und er bewirbt selbst eine Community/einen Kurs. Die Aussage
  „Shorts zahlen nie so viel“ ist zu absolut. Der Beitrag ist ein
  Konkurrenz-/Werbevideo, keine neutrale Prüfung.

## 2. Faceless-Video-Produktion und Automatisierung

### 2.1 segmentzerostories — Coded Shorts Studio: 1,2 Mio. Views und 8.976 $ (Instagram DgpwAgcOwm_)

**Link:** [Instagram](https://www.instagram.com/reel/DgpwAgcOwm_/)

**Format und öffentliche Zahlen:** Reel, 57,9 s, 7. Dezember 2026; 20.505
Likes, 10.463 Kommentare (viele „Zero“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Caption: „This Short got 1.2M views. Here’s what you didn’t see: two months
  of building with Claude Code … Hundreds of scripts, hundreds of test videos,
  thousands of checks. Now you can skip all of it.“ Genannt werden: **1,2 Mio.
  YouTube-Views** (6. Dezember 2026), **8.976 $ geschätzte Einnahmen**
  (YouTube Studio, 1.–30. November 2026), **235 Skripte**, **203 Testvideos**,
  **4.672 Check-Bilder** im Projektordner. Ausdrücklich: „My results, not a
  promise. The Studio skips the learning, not the work.“
- Video: Beispiel-Short „The Doormat“ (ein britischer Panzer ohne Turm und
  Kanone im Italienfeldzug; die Besatzung nennt ihn „Doormat“, er rollt in
  einen Panzergraben und kommt später doch durch). Der Short habe 1,2 Mio.
  Views. Hinter den Kulissen: grobe Blöcke → Claude Code baut → er reisst es
  auseinander → hunderte Skripte, Testvideos, Checks, Nächte; „last month they
  paid me almost nine grand“.
- Angebot: „The Studio“ (Desktop-App), „The Skill“ (`/sz-start` für Claude
  Code), „Full Guide“ (kompletter Prozess + Videokurs); Kommentar „ZERO“
  schickt den Link. Musik im Short: „Impossible Theory“ von Rachel Sandy
  (Epidemic Sound). Auffällig: Im Standbild zur Einnahmen-Einblendung stehen
  **4.428 $**, während die Erzählung „almost nine grand“ sagt und die Caption
  8.976 $ für November nennt.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Stärkstes konkretes Workflow-Beispiel der Lieferung: Code-generierte
  3D-Szenen mit Claude Code, massenhaft automatische Checks (4.672 Bilder),
  menschliche Qualitätskontrolle („I tear it apart“) und danach
  Produktisierung als App + Skill + Guide. Das Muster passt auf Stadt-/Spiel-
  Szenen und animierte Devlogs.
- QA-Idee für eigene 3D-Pipelines: pro Szene/Kamera Referenzbilder erzeugen
  und automatisch gegen Fehler prüfen (Kamera in Wand/Baum, fehlende
  Texturen, falsche Figuren) – erst danach rendern.

**Grenzen:**

- Die 8.976 $ sind laut Caption die geschätzten Einnahmen des gesamten Monats
  November (nicht dieses Shorts); im Video-Standbild steht dagegen 4.428 $,
  während die Erzählung „almost nine grand“ sagt. Shorts-RPM und
  Gesamteinnahmen sind nicht getrennt ausgewiesen; die Abweichung wird nicht
  erklärt. 1,2 Mio. Views für einen einzelnen viralen Short belegen keinen
  dauerhaften Erfolg; KI-/Claude-Kosten und Produktpreis fehlen. Umsatz ist
  Creator-Angabe aus YouTube Studio, nicht auditiert.

### 2.2 leogrundstrom — PurffleShorts: kostenlose YouTube-Automation (Instagram DgmtV3ZtQ7e)

**Link:** [Instagram](https://www.instagram.com/reel/DgmtV3ZtQ7e/)

**Format und öffentliche Zahlen:** Reel, 47,4 s, 6. Dezember 2026; 814 Likes,
1.232 Kommentare (überwiegend „AUTOPILOT“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert. Tool extern über GitHub und Produktseite geprüft.

**Kernaussagen und Daten:**

- Video: „Claude just killed YouTube. Free agents that upload videos.“ Das
  kostenlose GitHub-Tool heisse **PurffleShorts**; Anthropic teste angeblich
  schon Opus 5.6; Faceless-Kanäle hätten mit nur 15 Videos 10 Mio. Views
  erreicht. Ablauf: Claude Code plant 10 Ideen aus YouTube-Suchanfragen;
  schreibt Skript; zweiter KI-Durchgang benotet und überarbeitet schwache
  Zeilen; vertont; sucht einen Clip je Szene; wortgenaue Captions; wählt
  Thumbnail; lädt hoch oder plant den nächsten freien Slot. Zweimal täglich
  werden Views gelesen, damit gute Videos die nächsten Skripte steuern.
  Nische wählen, 3 Upload-Zeiten pro Tag, laufen lassen; Kommentar
  „AUTOPILOT“ für das System.
- Im Bild: MCP-Tool `plan_ideas` liefert 10 Ideen zu „ancient Rome“ (z. B.
  „The real reason Rome fell“, „Why Roman concrete outlasts ours“); ein
  „Script Doctor“ bewertet „Why Roman Concrete Actually Heals Itself“ mit 9/10;
  Szenenplan; Beispielkanal „ZelvaStudio“ mit 35,9K Abos, 17 Videos und
  11.092.438 Views (Joined Apr 9, 2026).
- **Externe Prüfung (24.12.2026):** GitHub-Repo
  `Chamanrajragu/purffle-shorts` existiert, MIT-Lizenz, aktuell v3.1.0
  (November 2026); es ist ein lokaler Python-Workflow für vertikale Videos
  (jeder LLM-Anbieter oder Ollama, freie Neural-TTS, Stock-Footage oder
  KI-Bilder, ffmpeg, wortgenaue Captions, YouTube-Upload/Planung, MCP-Server
  mit `make_short`, `draft_script`, `clip_video`, `plan_ideas`,
  `list_videos`, `upload_video`). Voraussetzungen: Python 3.10+ (Badge
  3.10–3.13), ffmpeg (sonst mitgeliefertes imageio-ffmpeg), API-Keys für
  LLM/Stock/Google-Cloud/OAuth für YouTube. Uploads gehen auf YouTube, optional
  auch auf TikTok und Instagram (`PUBLISH_TO`; über Upload-Post bzw.
  Instagram-API). `YT_DAILY_LIMIT=6` Uploads/Tag ist ein Tool-Default, nicht
  die API-Grenze: Die YouTube Data API gibt `videos.insert` seit 15.09.2026
  einen eigenen Bucket von 100 Uploads/Tag zu je 1 Unit; für die übrigen
  Endpunkte gelten 10.000 Units/Tag (Google-Quotentabelle).

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Konkreter Kandidat für eine lokale Faceless-Video-Pipeline im Sandkasten:
  Skript-Pipeline mit zweitem Review-Pass, wortgenaue Captions, Thumbnail-
  Auswahl und MCP-Steuerung. Das Muster „zweiter KI-Pass bewertet/überarbeitet“
  und „Analytics steuern nächste Ideen“ ist auf Devlogs/Spielideen übertragbar.
- Für Orakel/Eigenprojekte zunächst read-only testen: nur Skript/Storyboard
  erzeugen, **kein** Auto-Upload, keine Konten, keine Keys im Repo.

**Grenzen:**

- „Kostenlos“ gilt für die Software; LLM-, TTS-, Stock- und Google-Cloud-
  Konten kosten Zeit/Geld bzw. haben Quotas. Die API-Quota kann sich ändern.
  „Opus 5.6“ ist eine unbelegte Behauptung/Gerücht. Der Beispielkanal mit
  11,09 Mio. Views ist ein vom Creator ausgewähltes Beispiel (Capture sagt
  10 Mio./15 Videos, Bild 11,09 Mio./17 Videos). Automatisierte, austauschbare
  Videos fallen leicht unter YouTubes Regeln zu „inauthentic content“;
  Musik-/Footage-Lizenzen und KI-Kennzeichnung beachten.

### 2.3 cookin.code — YouTube Agent Skill: 11 Skills und 21 Hook-Formeln (Instagram Df0oXvCiXka)

**Link:** [Instagram](https://www.instagram.com/reel/Df0oXvCiXka/)

**Format und öffentliche Zahlen:** Reel, 26,2 s, Metadaten: 17. November 2026;
4.720 Likes, 8.293 Kommentare (Bildschirmfoto der Seite zeigte einen älteren
Zwischenstand; Abruf 24.12.2026).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Caption: „Comment YOUTUBE and i’ll send over the 14 YT Automation skills!“
  Video sagt dagegen **11 Skills**, das Standbild zeigt **8** Skill-Icons.
- Video: Ein kostenloses Claude-Code-Plugin „YouTube Agent Skill“ solle den
  ganzen YouTube-Kanal automatisieren: 11 Skills mit je einer Aufgabe; ein
  Skill schreibt Hooks mit **21 bewährten Hook-Formeln**; dazu Script Writer,
  Scene Director, Editor und mehr; ein Skill plant den ganzen Monat.
- Im Bild: `/yt-script`, `/yt-title`, `/yt-thumbnail`, `/yt-edit`,
  `/yt-comments`, `/yt-calendar`, `/yt-viral`, `/yt-hooks`. Hook-Beispiele:
  The Statistic, Someone Else’s Result, The Mistake, Contrarian Flip, The
  Reveal, The Superlative, The Clock, „I Tried It“.
- **Externe Einordnung (24.12.2026):** Ein verbreitetes „YouTube Agent Skill“
  ist als Open-Source-Skill-Sammlung dokumentiert; öffentliche Übersichten
  nennen 11 Skills (Script, Package, Edit, Comment, Plan, Viral, Retention,
  Shorts, SEO, Chapters, Audit) und 21 Hook-Formeln; manche Forks ergänzen
  Upload/Scheduling. Welches Repo cookin.code genau bewirbt, ist im Reel
  nicht verlinkt (nur Kommentar-Trigger).

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Die 21 Hook-Formeln und die Aufteilung in klare Skill-Aufgaben (Hook, Titel,
  Thumbnail, Schnittliste, Kommentare, Plan, Retention, SEO) sind direkt
  nutzbare Bausteine für Devlogs, Spiel-Trailer und Bot-Demos – auch ohne
  YouTube-Upload.
- Gute Vorlage für eigene „Skill-Pakete“: erst nur Hook-, Script- und
  Titel-Skill umsetzen, mit Beispieltexten testen, dann erweitern.

**Grenzen:**

- Widersprüchliche Skill-Zahl (14 in Caption, 11 im Video, 8 im Bild); kein
  Repo-Link; Kommentar-Funnel. „Bewährte“ Hook-Formeln sind Marketing, keine
  belegte Studiendaten. Plugin-Qualität und Lizenz vor Nutzung prüfen;
  dieselben YouTube-Regeln wie oben gelten.

### 2.4 davenickdaily — 9 Faceless-Nischen (Instagram DgXuxA9NkNn)

**Link:** [Instagram](https://www.instagram.com/reel/DgXuxA9NkNn/)

**Format und öffentliche Zahlen:** Reel, 86,8 s, 30. November 2026; 2.473
Likes, 349 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert; zusätzlich 18 gezielte Einzelbilder aus dem Video
geprüft, um Kanalnamen, Nummerierung 1/9–9/9 und Screenshot-Zahlen zu lesen.

**Kernaussagen und Daten:**

- Caption: „9 New Faceless YouTube Niches Nobody Talks About“; Video: „nine new
  YouTube niches nobody talks about“; am Ende zeigt er, wie man sie kopiert:
  ein Gratis-Skill in seiner kostenlosen School-Community (`skool.com/obf`, im
  Bild ein „Stickman Explainer“-Setup für Claude Code mit Node.js, ffmpeg, uv
  und Remotion) und ein Gratis-Tutorial auf seinem YouTube-Kanal „One Person
  Business“ (Kommentar „OPB“).
- Die neun Nischen sind im Video von 1/9 bis 9/9 durchnummeriert. Sichtbar sind
  (Creator-Auswahl; Zahlen = YouTube-/Solo-Data-Screenshots, nicht auditiert):
  1. **„What if“-Cartoon-Stories (1/9):** Kanal „Zack Mils“, 49,5K Abos,
     17 Videos, 6,82 Mio. Views, gestartet am 2. November 2026; Thumbnails wie
     „What if You Had Two Wives?“; Solo-Data-Schätzung 26.839 $/Monat. Zur
     Einordnung blendet er einen Analytics-Screenshot ein (+85,8K Abos,
     32.812,33 $ in 28 Tagen) und sagt, das sei die Bezahlung für rund 5 Mio.
     Views gewesen.
  2. **Game-Charakter-„What if“ (2/9):** Kanal „Born in Lore“, 60,5K Abos,
     12 Videos, 12,4 Mio. Views in 30 Tagen, Solo-Data-Schätzung 40.844 $/Monat;
     „What if you were born as your favorite video game character?“.
  3. **Was-wäre-wenn-Cartoons mit Claude und Blender (3/9):** Kanal
     „Hypothtica“ (so im Bild; Banner „What if … everything?“), 166K Abos,
     12 Videos, millionenfache Views; Beispielvideo „What If You Earned 1$
     Every Quectosecond?“ (1,1 Mio. Views in 2 Tagen).
  4. **Cineastischer „Human Potential“-Stil (4/9):** ruhige, dunkle
     KI-Thumbnails („The Highest State a Human Can Reach“, „The Act of Not
     Trying“); Kanalname im Bild nicht lesbar; 4,3 Mio. Views in 30 Tagen;
     Verkauf einer eigenen School-Community.
  5. **Food-/Vergleichskanäle (5/9):** Thumbnails wie „That’s my Chips“, „It
     Sucks now“, „imploded.“, „banned.“, „The Deadliest Snacks Ever Sold“;
     wenige Videos, sofort millionenfache Views.
  6. **Soldaten-/Kriegsgeschichten mit KI-Bildern (6/9):** Kanal „Legacy of
     Steel“; Thumbnails „THEY EAT THIS?!“, „DEATH PENALTY“; Solo-Data-Schätzung
     im niedrigen vierstelligen Bereich (Zahl teils verdeckt).
  7. **Psychologie/Denken (7/9):** Kanal „The Human Mind“; startete vor etwa
     einem Monat; Thumbnails „THINK ABOUT THINKING“, „YOUR BRAIN IS FAILING
     YOU“; Solo-Data-Schätzung 5.742 $/Monat.
  8. **Selbsthilfe-Essays mit Strichfiguren (8/9):** „UnordinaryMind“, 1,46
     Mio. Abos, 55 Videos, 6 Mio. Views in 30 Tagen, Solo-Data-Schätzung
     29.171 $/Monat; Thumbnails wie „SO MANY IDEAS, BUT I CAN'T START“.
  9. **Geschichts-„Why so tall / Why so short?“ (9/9):** Kanal „Mazaika“,
     904 Abos, 12 Videos; „Why American Colonists Were Way Taller Than British
     Soldiers“ mit 746K Views in 13 Tagen (im Audio „700,000 views in 13
     days“); Stil: einfache Cartoon-Figuren, kontrastierende Farben.
- **Externe Prüfung (24.12.2026):** Der YouTube-Kanal „One Person Business“
  existiert (58K Abonnenten; ein Video „I Just Found 18 NEW YouTube Niches
  Nobody Talks About“, September 2026). Die Screenshots, Reichweiten und
  Solo-Data-Schätzungen im Reel sind nicht auditiert.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Liefert ein Ideen-Repertoire für kurze Erklär-/Story-Formate: Was-wäre-
  wenn-Szenarien für Spiel-/Stadtideen, Food-/Vergleichsformate für Bots,
  Kriegs-/Psychologie-Stories eher nicht für unsere Marke. Besonders
  übertragbar: „Was wäre, wenn …?“ als Erzählmuster für Spielideen und
  Simulationen.
- Methodisch nützlich: neue Kanäle mit schnellem Wachstum beobachten, Formate
  abstrahieren, aber eigene Inhalte/Assets bauen; Analytics-Screenshots nicht
  als Wahrheit nehmen.

**Grenzen:**

- Auswahl-/Survivorship-Bias: gezeigt werden nur Gewinner; viele ähnliche
  Kanäle sterben. ASR ungenau (Kanalnamen wie „Zack Mils“, „Born in Lore“,
  „Hypothtica“ werden falsch erkannt). Solo-Data-Zahlen sind Schätzungen
  Dritter, keine echten Einnahmen; die Screenshots sind nicht auditiert, und
  die eigene kostenlose School-Community dient als Funnel. Keine
  Umsatzattribution; Massenproduktion kann gegen YouTube-Regeln verstossen.
  Der Creator bewirbt eigene Community/Kurs.

### 2.5 reelsuniai — Claude-Skill für „In This Town“-Videos (Instagram DgWWKm1yvIK)

**Link:** [Instagram](https://www.instagram.com/reel/DgWWKm1yvIK/)

**Format und öffentliche Zahlen:** Reel, 18,7 s, 30. November 2026; 4.513
Likes, 11.563 Kommentare (überwiegend „TOWN“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert. Externe Prüfung über öffentliche Skill-Repos.

**Kernaussagen und Daten:**

- Caption/Video: Der Claude-Skill mache „unlimited In This Town videos, in any
  style“. Von Hand sei das schwer (Keyframes, Renders, Stunden Schnitt); er
  habe drei Tage gebraucht, um den Skill zu bauen. Jetzt frage man Claude,
  und es mache das ganze Video in einem Chat; Kommentar „TOWN“ für den Link.
- Im Bild: „One Claude skill“; „Three Days: Tag 1 Install + Voice, Tag 2 Styles
  + Scenes, Tag 3 Sound + Export“; Claude-Chat „make an In This Town video
  about my city“ → Script, Voiceover, Scenes, Render; „No editing app, one
  chat“. Laut Metadatenbeschreibung ist der Skill über den Bio-Link
  erhältlich; Preis nicht genannt.
- **Externe Einordnung (24.12.2026):** Das Format „In this town, …“ ist ein
  virales Roblox-/3D-Story-Format (eine seltsame Regel, Figuren spielen sie
  durch, Twist am Ende). Mehrere kostenlose Claude-Skills existieren, z. B.
  `laSenu/roblox-in-this-town` (Claude baut Roblox-Studio-Welten, Figuren,
  Kameras und rendert; ~75 gelöste Fallen) und `playlikemen/roblox-reels-skill`
  (MIT; three.js/Remotion, u. a. `roblox-in-this-town`, `minecraft-story`).

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Das Format ist eine gute Schablone für Stadt-/Spielideen: eine Regel für
  die Welt, drei Beweise/Gags, ein Bruch der Regel, überraschende Auflösung,
  Schlussfrage. Lässt sich als kurze 3D-Szene oder interaktives Story-Skript
  umsetzen.
- „Skill als Produkt“: Ein klar abgegrenzter Workflow (Install, Stimme, Stile,
  Szenen, Sound, Export) lässt sich als Claude-Skill verpacken. Da gratis
  Repos existieren, ist der Moat gering; eigener Wert liegt in Stil, Story,
  Qualität.

**Grenzen:**

- Keine Ergebniszahlen im Reel; der Skill ist nicht offen verlinkt und wird
  über Kommentare/Bio vertrieben. „Unlimited“ ist Werbung. Roblox-/
  Markenrechte, Musik, KI-Stimmen und Plattformregeln sind unklar; kein
  Hinweis auf Preis oder Lizenz.

### 2.6 sabodominik_ — Minecraft-Shorts mit Claude (Instagram DhGIGmgtbHV)

**Link:** [Instagram](https://www.instagram.com/reel/DhGIGmgtbHV/)

**Format und öffentliche Zahlen:** Reel, 20,0 s, 18. Dezember 2026; 265 Likes,
142 Kommentare („Minecraft“, „How“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
enthält nur Musik/Lyrics, kein gesprochenes Tutorial. Ergänzende
Außenprüfung über öffentliche Claude-Skills.

**Kernaussagen und Daten:**

- Caption: „how to make minecraft shorts with claude“. Video-Text: Minecraft-
  Shorts bekämen Millionen Views und Leute verdienten „thousands of $“ damit;
  Beispiele: „How to Survive on a Minecraft Raft“, „How to X-Ray the legal way
  on Minecraft?“, „Is Steve the strongest character ever?“, „What if you're
  stuck in the Nether roof …“; Kanal-Insights-Screenshots.
- Danach: Es sei „never been easier to make them – just use my claude skill“;
  zu sehen ist Claude Code beim Erstellen einer Szene („Short 1“, Caption-
  Stil, Minecraft-Szenen); Kommentar „MINECRAFT“ für den Skill.
- **Externe Einordnung (24.12.2026):** Mehrere öffentliche Minecraft-Skills
  existieren, z. B. `tenaxtime/claude-mc-shorts` (Schreibt faktengeprüftes
  Skript, filmt Szenen in echtem Minecraft per Mod + Flashback, schneidet mit
  Minecraft-Schrift-Captions; braucht Java, Fabric, Flashback, ffmpeg,
  whisper.cpp, ~1 GB Minecraft), `MidazAi/minecraft-shorts` (17-Schritte-
  Workflow, Remotion + Three.js, 60–90 s, 1080×1920) und
  `fahniazz/claude-shorts-skills` (three.js in Remotion, ohne KI-Video- und
  ohne Blender). Welchen Skill sabodominik_ vertreibt, ist nicht verlinkt.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Zeigt, dass Code-gesteuerte 3D-Szenen (Minecraft-Stil) mit Faktencheck und
  automatischem Schnitt machbar sind. Für eigene Spiel-/Stadtideen:
  „Was-wäre-wenn“-Fragen als kurze Szenen bauen, Figuren/Kameras per Code
  animieren, Captions wortgenau setzen.
- Die externen Skills sind gute Referenzen für Pipelines (In-Game-Test statt
  Behauptung, feste Kamera-Checks, Render-Gates).

**Grenzen:**

- Das Reel zeigt keinen Workflow und keine Zahlen, die belegt wären; der
  Sound ist nur Musik. „Thousands of $“ ist unbelegt. Minecraft ist Marke von
  Mojang/Microsoft: Namens-/Asset-Richtlinien und Fan-Policy beachten; keine
  offiziellen Assets als eigene ausgeben. Hardware- und Mod-Aufwand nicht
  unterschätzen.

## 3. Coding-Agenten, Skills und ML-Grundlagen

### 3.1 dannybuildsai — Everything Claude Code (ECC): Team aus Agenten und Skills (Instagram DhSxmKTgkhD)

**Link:** [Instagram](https://www.instagram.com/reel/DhSxmKTgkhD/)

**Format und öffentliche Zahlen:** Reel, 45,7 s, 23. Dezember 2026; 1.791
Likes, 789 Kommentare (viele „UPGRADE“).

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert. Repo und Kritiken extern geprüft (24.12.2026).

**Kernaussagen und Daten:**

- Caption: „Everything Claude Code (ECC) macht aus Claude ein ganzes Team:
  Planer, Reviewer, Security und über 300 Skills. Kostenlos und Open Source.“
- Video: Ein Entwickler habe Anthropic auf GitHub „geschlagen“; über 300.000
  Sterne (Claude Code selbst etwa die Hälfte). ECC enthalte **72 KI-Agenten,
  über 300 Skills und 99 Befehle**; ein Agent plant, einer reviewed Code, einer
  jagt Sicherheitslücken; Skills für SEO, Marketing, Videoschnitt. Der
  Entwickler sei von Anthropic mit über **15.000 $ in Tokens** belohnt worden
  (unbelegt); alles kostenlos/open source; Installation mit einem Befehl;
  Kommentar „UPGRADE“ für Link + Setup-Guide.
- Im Bild: GitHub-Vergleich „Everything Claude Code 326.648 Sterne“ vs.
  „claude-code 160.405“; 72 Agents, 300+ Skills, 99 Commands; „Install in 1
  command“ (`npx ecc-univ…`); kompatibel mit Claude Code, Cursor, Codex,
  OpenCode; AgentShield/Security, Code Review, Planning, Architecture,
  Build Fixing.
- **Externe Prüfung (24.12.2026):** Offizielles Repo ist inzwischen
  `github.com/affaan-m/ECC` (umbenannt von `everything-claude-code`), MIT-Lizenz.
  Aktuelle Zählungen: **72 Agents, 329 Skills, 99 Command-Shims**, dazu Hooks,
  Rules, Memory und der Scanner AgentShield; GitHub-API am 24.12.2026:
  317.345 Sterne (Video-Standbild: 326.648). README nennt als
  Installationswege das offizielle Plugin `ecc@ecc`
  oder npm `ecc-universal` und warnt vor Kopien aus anderen Quellen
  (Malware-Risiko). Kritische Tests berichten: voller Install erhöht den
  Startkontext stark (ein Test: 44.439 vs. 18.907 Tokens, 2,35×; 2,8× Nutzung
  bei fünf Aufgaben, keiner der Skills genutzt); eine Analyse empfiehlt, mit
  4 Workflow-Skills + `rules/common` zu starten statt allem.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Gutes Vorbild für einen „Agenten-Harness“: Prozess
  plan → test → implement → review → verify → remember → improve; getrennte
  Rollen für Planung, Review und Security; Hooks/Rules als Leitplanken. Für
  Orakel passen Rollen wie Reviewer/Security und unveränderliche Regeln gut.
- Wenn später testen: nur aus offizieller Quelle, in isolierter Umgebung,
  kleine Auswahl, Hooks/MCP-Konfiguration prüfen, keine Secrets. Voller
  Install ist wegen Kontextbloat, Tokenkosten und Angriffsfläche nicht
  empfehlenswert. Jetzt nichts installieren.

**Grenzen:**

- Sternezahlen und „Anthropic hat 15.000 $ geschenkt“ sind teils unbelegt
  (letzteres in unseren Quellen nicht bestätigt). Popularität ist kein
  Qualitätsbeweis; Tests zeigen gemischte Ergebnisse und hohen
  Kontextverbrauch. Repo und Zahlen ändern sich schnell; Rechte (MIT) und
  offizielle Quelle beachten.

### 3.2 gen.ai.works — 9 ML-Formeln für KI-Ingenieure (Instagram DhGCqCKytJB)

**Link:** [Instagram](https://www.instagram.com/p/DhGCqCKytJB/)

**Format und öffentliche Zahlen:** Foto-Beitrag, 20. Dezember 2026;
1.080 × 1.080 px; 3 Likes, 0 Kommentare.

**Quellenlage:** Seite, Caption und Bild in voller Auflösung gelesen; kein
Video.

**Kernaussagen und Daten:**

- Neun Standardformeln mit Kurz-Intuition:
  1. **Naive Bayes:** `P(c|x) ∝ P(c) · Π P(x_i|c)` – kombiniert unabhängige
     Merkmalswahrscheinlichkeiten.
  2. **Perceptron:** `f(x) = sign(Σ w_i x_i + w_0)` – linearer Klassifikator,
     findet eine Entscheidungsgrenze.
  3. **Lineare Regression:** `f(x) = Σ w_i x_i + b` – sagt einen stetigen Wert
     durch Geradenanpassung voraus.
  4. **Nearest Neighbors:** euklidische Distanz `d(x_i,x_j) = sqrt(Σ (x_ik −
     x_jk)²)`, Klassifikation über die nächsten Datenpunkte (Beispiel k=3).
  5. **Neuronale Netze:** `a^(l) = σ(W^(l) a^(l−1) + b^(l))` – lernt komplexe
     Muster durch geschichtete nichtlineare Transformationen.
  6. **Principal Component Analysis:** `Σ v = λ v` – reduziert Dimensionen
     und behält die meiste Varianz.
  7. **Support Vector Machine:** `f(x) = sign(Σ α_i y_i K(x_i,x) + b)` mit
     RBF-Kernel `K(x_i,x_j) = exp(−||x_i − x_j||²/(2σ²))` – Maximum-Margin-
     Klassifikator mit Kernel-Trick.
  8. **Gradient Descent:** `θ_{t+1} = θ_t − α ∇_θ L(θ_t)` – aktualisiert
     Parameter schrittweise in Richtung kleinerem Loss.
  9. **Logistische Regression:** `P(y=1|x) = 1/(1 + e^{−θ^T x})` – sagt eine
     Wahrscheinlichkeit über eine S-Kurve voraus.
- Caption: „9 machine learning formulas every AI engineer should know“;
  nennt lineare Regression, Naive Bayes, neuronale Netze, PCA und Gradient
  Descent; „Save this ML cheat sheet“.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Kompakte Spickzettel-/Lehrvorlage für Bot-/KI-Bausteine: von Klassifikation
  über Regression bis Dimensionsreduktion. Für eigene Bots als Einstieg in
  ML-Grundlagen und für Erklärtexte geeignet.
- Als Prüffrage für eigene Modelle: Welche Annahmen (Unabhängigkeit, Linea-
  rität, Skalierung) gelten? Baseline zuerst (logistische Regression, lineare
  Regression), dann komplexere Modelle.

**Grenzen:**

- Reine Lehrbuchgrafik ohne Quellen, Code oder Daten; untere Intuitionstexte
  für SVM, Gradient Descent und logistische Regression sind im Bild
  abgeschnitten. Formeln sind vereinfacht (z. B. Naive Bayes als
  Proportionalität, kNN mit k=3); kein Bezug zu Trading oder konkreten Bots.
  Kein neuer strategischer Inhalt, nur Grundlagenwiederholung.

## 4. 3D-Szene, Welt und interaktive Spiele

### 4.1 twentyai.xyz — Kirschblüten-Tal in three.js mit 9 Keywords (Instagram DhSCD86tbrs)

**Link:** [Instagram](https://www.instagram.com/reel/DhSCD86tbrs/)

**Format und öffentliche Zahlen:** Reel, 54,7 s, 23. Dezember 2026; 3.708
Likes, 66 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert.

**Kernaussagen und Daten:**

- Caption: „I asked AI to make a cherry blossom valley, and this is what I got.
  Then I tried 9 keywords 👇“ – danach die neun Keywords mit Erklärung:
  1. Space colonization + instanced blossoms: trees with real branches and
     flowers;
  2. Shape grammar: turns plain boxes into a Japanese temple;
  3. Instancing + procedural PBR textures: real roof tiles, wood and stone;
  4. Translucency + lantern light: light glows through the paper;
  5. Soft shadows + ambient occlusion: makes it look less flat;
  6. Refractive water: you can see into the pond;
  7. Caustics + koi animation: wavy light, and fish that swim;
  8. Volumetric light + petals: sunbeams, mist and falling petals;
  9. Cinematic finish: makes it look like a movie.
  Caption-Schluss: „Same valley, one keyword at a time. Built in three.js, with
  everything made in code. Which keyword made the biggest difference? Comment
  the number. Save this for your next prompt, and follow for more.“
- Video: Er zeigt zuerst das Ausgangsbild und führt dann Keyword für Keyword
  vor: Äste und Blüten, ein Tempel aus einfachen Quadern, Dachziegel/Holz/Stein,
  Licht im Papier der Laterne, weichere Schatten, klares Wasser,
  Kaustik-Lichtmuster mit Kois, Sonnenstrahlen/Nebel/fallende Blütenblätter,
  Film-Look. Die Keywords sind Konzepte für Prompts, keine kopierbare
  Anleitung; Code, Repo und der genaue Prompt werden nicht gezeigt.

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Direkt als Stichwort-Vorlage für eine browserbasierte 3D-Stadt- oder
  Park-Szene (three.js) geeignet: Bäume per Space Colonization, Häuser/Dächer
  per Shape Grammar, viele Blüten/Blätter per Instancing, Wasser mit
  Refraktion und Caustics, Lichtstimmung per volumetrischem Licht und Bloom.
- Praktischer Tipp aus dem Format: Effekt für Effekt einzeln im Bild prüfen
  und erst dann kombinieren; so bleiben Szenen beherrschbar und lauffähig.
  Als Prompt-Schablone für eigene Render-/Szenen-Experimente notieren.

**Grenzen:**

- Inspirations-/Werbe-Reel, kein Tutorial; keine Angabe zu FPS, Hardware,
  Dateigrösse oder Lizenzen. „Everything made in code“ ist eine
  Creator-Angabe; neun Stichwörter ersetzen keine Implementierung. Blüten-/
  Koi-Assets und Schriftarten können Rechte haben. Kein Ergebnis für
  Monetarisierung.

### 4.2 gecko_dark_mind — The Last Chairlift: 3D-Horror-Story mit Community-Vote (Instagram DhBF-n2sW9Y)

**Link:** [Instagram](https://www.instagram.com/reel/DhBF-n2sW9Y/)

**Format und öffentliche Zahlen:** Reel, 65,0 s, 16. Dezember 2026; 25.209
Likes, 747 Kommentare.

**Quellenlage:** Seite, Caption, Kommentare, Video und 9 Standbilder; Audio
automatisch transkribiert (gesprochener Text im Video). Caption nennt
„Original story · 3D animation & AI-generated voice“; Musik wird nicht genannt.

**Kernaussagen und Daten:**

- Caption: „The Last Chairlift · Part 2 🚡“; „You actually chose to start
  yodeling.“ – „Something in the forest answered.“ – „Now what do you do?“;
  Optionen: **A — Keep yodeling**, **B — Follow the man in yellow**, **C — Start
  beatboxing**; „Comment A, B or C. The most voted option decides Part 3.“;
  „Follow to see if you survive.“; Hashtags `#skiing #interactivestory
  #scarystories #horror #ps1horror`.
- Video (Story in PS1-Retro-Horror-Optik): Der Zuschauer hat in Part 1
  „Yodeling“ gewählt. Die Hauptfigur jodelt; alle Gestalten im Schnee erstarren.
  Kurz glaubt man, es habe funktioniert – dann jodelt eine nach der anderen
  zurück. „Ski Patrol“ schreibt: „Please tell me you didn't make any noise.“ Die
  Gestalten klettern die Liftmasten hoch. Der Mann in der gelben Jacke sagt:
  „You weren't supposed to teach them that.“ Er zieht die Kapuze ab – er sieht
  aus wie die Hauptfigur. Das Handy klingelt, die Anrufer-ID zeigt den eigenen
  Namen; die Stimme am Telefon: „Whatever you do, don't stop singing.“ Dann
  die Frage „What do you do?“ mit A, B, C.
- Im Bild: verschneite Seilbahn, Gondel, dunkle Gestalten mit blassen Gesichtern
  an den Liftmasten, der Mann in gelber Jacke, das eigene Gesicht als
  Cliffhanger. Keine Angabe, ob die Entscheidung technisch interaktiv im
  Video wirkt; die Abstimmung läuft über Kommentare, Part 3 erscheint laut
  Caption später (ohne Termin).

**Nutzen und Übertrag auf Stadt, Roboter, Bots, Spielideen:**

- Serialisierter „Choose-your-own-adventure“-Content mit Community-Vote: Der
  Cliffhanger („Was passiert als Nächstes?“) erzeugt Wiederkommen und
  Diskussion; die Optionen sind einfach und kontrastreich. Für Stadt-/Roboter-/
  Spielideen übertragbar: A/B/C zur nächsten Folge (Stadtviertel,
  Bot-Verhalten, Spielmodus) zur Abstimmung stellen und das Ergebnis im
  nächsten Teil sichtbar einlösen.
- Die Retro-PS1-Optik und der Direkt-Vote sind mit KI-Video/3D schnell
  produzierbar; als Format für Storytelling und Community-Aufbau interessant,
  weniger für kommerzielle YouTube-Pipelines.

**Grenzen:**

- Unterhaltung, keine geprüfte Qualität oder Zahlen; 25,2K Likes zeigen nur
  Reichweite. Die Abstimmung ist kein sauberes Experiment (Mehrfachstimmen,
  Kommentar-Rauschen); im Reel ist nur die Auswahlgrafik „interactive“, keine
  echte Verzweigung im Player gezeigt. Ein Termin für Part 3 wird nicht
  genannt. Rechte an KI-Assets und eventueller Musik unklar.

## 5. Was wir daraus mitnehmen

1. **Plattformregeln als Designvorgabe:** YouTubes „inauthentic content“-Regeln
   treffen genau die Muster, die timdanilovhi, davenickdaily und jet_zhong
   beschreiben: gleiche Skripte, gleiche Titel, austauschbare Storys,
   Versprechen ohne Einlösung, KI-„Experten“ auf sensiblen Themen, Akkord-
   produktion. Für jedes eigene Content- oder Bot-Projekt gilt deshalb ein
   vierstufiges Qualitätstor vor Veröffentlichung: (a) eigenständige Story,
   (b) variierende Titel/Thumbnails, (c) Versprechen einlösen, (d) keine
   KI-Persona als Arzt/Finanzberater. Keine Massenkanäle, keine
   Ausweichmanöver („einfach viele Kanäle“).
2. **Lokale Video-Pipeline als Baustein, nicht als Geldmaschine:** PurffleShorts
   (MIT, Python 3.10+, ffmpeg, MCP; Auto-Upload optional auf YouTube, TikTok
   und Instagram; `YT_DAILY_LIMIT=6` als Tool-Default, YouTube-API-Bucket für
   Uploads bis 100/Tag), die „In This Town“-/Minecraft-Skills und die
   Hook-/Skill-Aufteilung des YouTube Agent Skill sind konkrete Vorlagen.
   Reihenfolge für ein Experiment:
   Ideenliste → Skript → zweiter Review-Pass → Storyboard/Szenen → wortgenaue
   Captions → Thumbnail → manuelle Freigabe. **Kein Auto-Upload, keine
   Konten, keine API-Keys im Repo**; zuerst nur lokal oder read-only testen.
3. **Content-Ideen für Stadt, Roboter, Spiele:**
   - „In This Town“-Schablone für Stadtgeschichten: eine seltsame Regel, drei
     Beweise/Gags, Regelbruch, Twist, Schlussfrage (Kurzvideo oder
     interaktive Szene).
   - „Was wäre, wenn …?“-Szenen (Minecraft, KI-Cartoons) für Spielideen; nur
     mit eigenen Assets/Mods und Namensrichtlinien der Spielemarken.
   - three.js-Effektliste (Space Colonization, Shape Grammar, Instancing + PBR,
     Translucency + Lantern, Soft Shadows + AO, Refractive Water, Caustics +
     Koi, Volumetric Light + Falling Petals, Cinematic Finish) als
     Prompt-/Bausteinschablone für eine Stadt-, Park- oder Roboter-Szene.
   - Serialisierung mit Community-Vote („The Last Chairlift“): A/B/C-Frage zum
     nächsten Stadtviertel, Roboter-Verhalten oder Spielmodus; Ergebnis in der
     nächsten Folge einlösen.
   - Longform-Devlogs für ernste Projekte (Stadt-Simulation, Roboter-Bau, Bot-
     Entwicklung): höhere Monetarisierung möglich, aber nur mit Substanz;
     Zahlen von jet_zhong und blakefakhoury sind Selbstangaben.
4. **Coding-Agenten mit Maß:** ECC ist als Rollenmodell interessant (Planer,
   Reviewer, Security, Hooks, Rules), aber der Voll-Install bläht den Kontext
   auf und gilt als risikoanfällig. Falls später getestet: nur offizielle
   Quelle, kleine Auswahl (z. B. 4 Workflow-Skills + `rules/common`), isolierte
   Umgebung, keine Secrets. Jetzt nichts installieren.
5. **ML-Grundlagen für Bots:** Die 9-Formeln-Grafik ist eine brauchbare
   Spickzettel-/Lehrvorlage (Naive Bayes, Perceptron, lineare/logistische
   Regression, kNN, neuronale Netze, PCA, SVM, Gradient Descent). Erst simple
   Baselines, dann komplexere Modelle; Formeln sind vereinfacht.
6. **Skepsis bei Creator-Zahlen:** Fast alle Umsatz-, RPM-, View- und
   Kanalzahlen sind Selbstangaben aus Screenshots oder Schätzungen Dritter
   (Solo Data) und nicht auditiert. Auffällig sind Abweichungen innerhalb
   desselben Beitrags (8 vs. 9 Gründe bei timdanilovhi; 14 vs. 11 vs. 8 Skills
   bei cookin.code; bei segmentzerostories zeigt das Video-Standbild 4.428 $,
   während die Erzählung „almost nine grand“ sagt und die Caption 8.976 $ für
   November nennt). Solche Zahlen nur als Anlass für eigene Tests nutzen, nie
   als Versprechen.

## 6. Quellenlage und nicht auswertbare Inhalte

- **Keine nicht erreichbaren Links in Teil 2.** Alle 15 Beiträge wurden
  inhaltlich abgerufen: 14 Reels mit Seite, Caption, Kommentaren, Video,
  automatischem Transkript (faster-whisper small) und 9 Standbildern sowie 1
  Foto-Beitrag in 1.080 px. Über beide Teile dieser Datei sind damit alle
  bereitgestellten Beiträge abgedeckt; Teil 1 (22.12.2026) enthielt 6 andere
  Beiträge.
- **Maschinen-Transkripte:** Einzelne Wörter können falsch erkannt sein. Für
  Zahlen, Namen und Regeln wurden Caption und Standbilder gegengelesen
  (z. B. 11 Skills vs. 14 in der Caption; 8 sichtbare Gründe von 9; Formeln
  im Foto-Bild). Bei DhGIGmgtbHV enthält das Video nur Musik; die Einordnung
  stützt sich auf Caption, Kommentare, Bildschirmfotos und externe Skill-Repos.
- **Externe Prüfungen (24.12.2026):** YouTube-Hilfeseite 1311392 zur Policy
  „inauthentic content“ (Umbenennung von „repetitious content“ am 15.07.2025;
  KI nicht pauschal verboten, aber massenproduzierte, generische, repetitive
  oder manipulative Inhalte und KI-„Experten“ zu sensiblen Themen nicht
  monetarisierbar); GitHub-Repo `affaan-m/ECC` (MIT, 72 Agents, 329 Skills, 99
  Commands, Plugin `ecc@ecc`/npm `ecc-universal`, 317.345 Sterne laut
  GitHub-API am 24.12.2026; Kritik an Kontextgrösse und gemischten
  Testergebnissen); GitHub-Repo `Chamanrajragu/purffle-shorts` (MIT, Python
  3.10+, ffmpeg, API-Keys, Auto-Upload YouTube/TikTok/Instagram möglich;
  YouTube-Upload-Bucket 100/Tag zu je 1 Unit, übrige Endpunkte 10.000 Units/Tag
  laut Google-Quotentabelle); GitHub-Repos `laSenu/roblox-in-this-town`,
  `playlikemen/roblox-reels-skill`, `tenaxtime/claude-mc-shorts`,
  `MidazAi/minecraft-shorts`, `fahniazz/claude-shorts-skills`; YouTube-Kanal
  „One Person Business“. Zusätzlich bei DgXuxA9NkNn 18 gezielte Einzelbilder
  aus dem Video geprüft (Kanalnamen, Nummerierung 1/9–9/9, Screenshot-Zahlen).
- **Nicht im Video enthalten und deshalb nicht ergänzt:** Code/Skripte oder
  Preise der beworbenen Produkte (The Studio, In-This-Town-Skill,
  Minecraft-Skill, ECC-Installation), nachprüfbare Stichprobe der 468 Kanäle,
  getrennte Shorts-/Longform-Einnahmen, genaue RPM-/Einnahmen-Aufteilung,
  Belege für „1.000 $/Tag“, „200.000 $/Monat“, „123.000 $/Jahr“,
  „11,09 Mio. Views“, „Opus 5.6“ und die 15.000-$-Token-Belohnung. Diese
  Punkte sind in den Einträgen als unbelegt markiert.
