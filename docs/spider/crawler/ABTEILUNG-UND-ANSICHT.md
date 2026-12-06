# Spider-Crawler – Abteilung B und Ansicht „Spider"

Fachliche Grundlage: [SPEZIFIKATION.md](SPEZIFIKATION.md). Reihenfolge und
Tests: [BAUPLAN.md](BAUPLAN.md).

Der Crawler gehört zur Abteilung **B Spider Intelligence** (B1–B10,
`docs/raumschiff/AGENTEN.md`) und bekommt **keinen eigenen Menüpunkt**: Er wird
Teil der bestehenden Dashboard-Ansicht `#/spider` („Quellen und Erkenntnisse").

## 1. Bestand (aus dem Code)

| Baustein | Fundstelle | Verhalten heute |
|---|---|---|
| Spider-Lauf | `orakel/spider.py` | RSS/Atom, `robots.txt` je Host, 1,5 s Mindestabstand, 2 MB Limit, Dubletten über URL + Titel-Hash, Quellenbewertung, Symbolzuordnung |
| Nexus | `orakel/nexus/` | 46 Quellen mit ETag-Cache, Fehlerbudget |
| Ansicht | `orakel/web/static/js/main.js` → `renderSpider` in `…/ansichten/spider.js` | Quellen, Artikel, Kernaussagen, Missionen, Kalibrierung |
| Daten | `GET /api/report`, Block `spider` | Artikel, `quellen_status`, `statistik`, `intervall_minuten` |
| Lauf starten | `POST /api/spider` | `Spider(...).lauf()`, Ergebnis in `spider_letzter_lauf` |
| Prüfungen | `text250.240.spider`, `scripts/pruefe-sidebar-navigation.mjs`, `tests/test_web_vertrag.py` | 240 px/250 % ohne Querüberlauf; Deep-Link, `aria-current`, Fokus; jede Route in `docs/WEB-ROUTEN.md` |

Der neue Crawler ersetzt das **nicht**. Er ergänzt Breiten-Crawl mit Tiefe,
Kanten/Zitate als eigene Daten, Live-Ansicht und kalibriertes Routing.

## 2. Aufgaben der Abteilung B

| ID | Rolle | Was der Crawler liefern muss | Anforderung |
|---|---|---|---|
| B1 Lyra | Nachrichten-Spinne, Leitung | Seiten mit Quelle, Zeitstempel, Symbolbezug | FR-7, FR-12 |
| B2 Falk | Studien-Spinne | Volltext plus Referenzliste als `zitat`-Kanten | FR-7 |
| B3 Nia | Bücher-Spinne | absatzgenaue Zitate mit Position | FR-7 |
| B4 Silas | Video-Spinne | Notizen/Transkripte als Seiten mit Quelle, ohne Deutung | FR-7 |
| B5 Ines | Quellenprüfer | `ankertext`, Ziel-URL und Herkunftsseite an jeder Kante | §6 |
| B6 Argo | Dublettenprüfer | `inhalt_hash`, stabile Normalisierung | FR-3 |
| B7 Yara | Widerspruchsprüfer | Zitate mit Position im Dokument | FR-7 |
| B8 Emil | Aktualitätsprüfer | `geholt_am`, Änderung über `inhalt_hash` | FR-2, FR-12 |
| B9 Noor | Weiterleiter | Entscheidung `daten_uebernehmen` mit Begründung | FR-9, §8 |
| B10 Juno | Limitwächter | `robots.txt`, Abstände, Budgets, Whitelist – hart, nicht abschaltbar | FR-4, FR-5 |

Übergabe an die Abteilung: Seiten (Artikelgrundlage), Kanten (Prüfgrundlage),
Entscheidungen (Grundlage für Weiterleitungen), offene Freigaben (dürfen Agenten
nicht schliessen). Der Crawler trifft keine Handelsentscheidung.

## 3. Grenzen aus dem Repo

Paper-only, kein Pfad zu Ordern/Konten; Quellenpflicht (fehlt sie, wird der
Datensatz verworfen, nicht ergänzt); „kalibriert" nur nach Messung; `robots.txt`
gilt auch für Agenten; kein automatisches Veröffentlichen oder Versenden; keine
Bewertung von Personen; kein LLM-Zugriff ohne Budget und Protokoll.

## 4. Einbau in `#/spider`

Zielbild: oben die Unteransichten als Reiter, darunter je Reiter die Panels.
Bestehende Inhalte bleiben vollständig erhalten; die Blöcke kommen additiv dazu
und werden nur gruppiert.

| Reiter | Inhalt |
|---|---|
| Überblick | Kennzahlen, Quellen-Netz, Nachtbetrieb, Zuletzt gelesen, Quellenqualität |
| Crawler | Crawler-Netz (Lauf, Filter, Knoten-Details, offene Freigaben), Textlauf |
| Analyse | Kernaussagen mit Widersprüchen, Wissensgraph, Prognosekontrolle |
| Aufträge | Missionen, Forschungsaufträge, Weiterleitungen |

Die Reiter nutzen das vorhandene Muster des Wissensgraphs (`.tabs`/`.tab`,
`role="tablist"/"tab"/"tabpanel"`, Pfeiltasten, `aria-selected`, `tabindex`).
Ein verborgener Reiter nimmt keinen Platz ein; sein Canvas wird erst beim
Öffnen gezeichnet, weil es vorher die Breite 0 hätte. In der Liste «Zuletzt
gelesen» bleiben Wichtig/normal und Punktzahl rechts; lange Titel und Metadaten
werden einzeilig mit Ellipse gekürzt, damit ein langer Titel die Statusspalte
nicht verdrängt. Der vollständige Titel bleibt als `title`-Attribut erreichbar.
Reicht die Breite nicht (240 und 320 px bei 250 % Text), darf die Statusspalte
unter den Text rücken, bleibt aber rechtsbündig; ab 352 px steht sie auch bei
250 % neben dem Text. Bei 240 px in normaler Schrift kann das längere Wort
«unbekannt» je nach Plattform unter den Text rücken; wichtig/normal bleiben
in der Zeile.
`scripts/pruefe-spider-liste.mjs` prüft 1264, 800, 352, 320 und 240 px sowie
1264/352/320/240 px bei 250 %. Das Netz zeichnet beim
Wechsel neu, der Textlauf behält Lesefortschritt und Zähler. `text250` misst
jeden Reiter einzeln bei 240 px und 250 % Schrift: `Textlauf` öffnet den Reiter
«Crawler», Claim- und Langhost-Prüfungen den Reiter «Analyse»; ohne
Reiterleiste bleibt das alte Verhalten.

**Eine Steuerzeile, ein Kennzahlen-Streifen.** Crawler-Netz und Textlauf teilen
sich eine Bedienleiste im Reiter «Crawler»: `Lauf` und `Seite` als Auswahl,
`Abspielen`, `Pause`, `Neu`, `Tempo` (1–350 Wörter je Sekunde mit Wertanzeige)
und `Presets` als Auswahl (Langsam/Normal/Schnell/Ultra/Overdrive) statt fünf
einzelner Knöpfe; die Filter `Spinne`, `Zitate`, `Frontier` bleiben Knöpfe.
`Neu` lädt beide Panels (`GET /api/spider/crawler` und
`GET /api/spider/crawler/text`), weil jede Funktion genau einen Auslöser hat.
Die Kennzahlen beider Canvas-Panels stehen in einem Streifen
(`#spiderNetzKpis`) über der Reiterleiste, je Gruppe mit eigenem Kopf; der
Textlauf führt keine Kennzahlen. Ohne geladenen Crawler-Lauf ist die
Crawler-Gruppe ganz ausgeblendet — kein leerer Kopf, den das Grid auf die
Höhe der Netz-Gruppe zieht — und der Streifen bleibt einspaltig. Ab 900 px
teilen sich beide Gruppen die Breite, darunter stapeln sie. Ihr Kopf heisst
«Crawler-Kennzahlen», damit er nicht den Panel-Titel «Crawler-Netz»
doppelt. Bei 240 px bricht die Zeile um, statt seitlich herauszuragen;
`text250` prüft genau das im Fall «spider-textlauf» mitsamt den acht
Bedienelementen und den sechs Preset-Einträgen.

**Reiter-Prüfung.** Der Fall `text250.spider-reiter` belegt, dass jeder Reiter
wirklich umschaltet: je Reiter genau ein sichtbares Panel, `aria-selected` und
`tabindex` stimmen, der Fokus bleibt nach Klick und Pfeiltaste auf dem
gewählten Reiter. Danach entfernt der Fall die Reiterleiste im Browser und
prüft, dass alle vier Unteransichten sichtbar bleiben (altes Verhalten, ohne
Überlauf). Dafür hat `renderSpider()` einen Rückfallpfad: fehlt `#spiderTabs`,
hebt es `hidden` von allen Unteransichten auf und zeichnet Crawler-Netz und
Textlauf. Weil jeder der vier Reiter einzeln gemessen wird, zählt der
Voll-Lauf 45 Geometrieprüfungen statt 36; die erwarteten Zähler stehen im
Profil `voll` von `scripts/text250-required-checks.json`.

`GET /api/report` → `spider` behält alle Felder und bekommt zusätzlich `lauf`
(Status, Zähler), `netz` (Knoten/Kanten-Snapshot mit `gekuerzt`), `routen`,
`freigaben_offen`, `kalibriert`. Neue Endpunkte, alle hinter dem bestehenden
Basic-Login: `POST /api/spider/lauf`, `POST /api/spider/lauf/stopp`,
`GET /api/spider/stand`, `GET /api/spider/entscheidungen`,
`GET /api/spider/freigaben`, `POST /api/spider/freigaben/{id}`.

**Textlauf (umgesetzt, Reiter «Crawler»):** Das Panel «Textlauf» zeigt den gespeicherten
Haupttext einer Seite (`crawler_texte`) und markiert ausschliesslich
wörtliche Zitate mit Zeichenstelle (`crawler_zitate`, `art = 'woertlich'`);
Belege ohne Textstelle werden nur gezählt. Quelle ist
`GET /api/spider/crawler/text` (`textlauf` in `orakel/crawler/netz.py`),
höchstens 12.000 Zeichen je Seite, an der Wortgrenze gekürzt. Die Spinne ist
reine Darstellung: Lesetempo 1–350 Wörter je Sekunde (Schieber und Presets),
Pause, Seitenwechsel, bei `prefers-reduced-motion` ohne Bewegung. Keine Zufallszahlen, keine
geschätzten Kennzahlen.

**Sicherheit:** Starlettes HTTP-Basic-Middleware greift beim WebSocket nicht –
der Live-Kanal muss die Anmeldung selbst prüfen, sonst wäre das Netz ohne Login
lesbar. Kein Ereignis enthält Kopfzeilen, Cookies oder personenbezogene Daten.

Bestehende Prüfungen: `text250.240.spider` bleibt grün (Canvas `max-width:100%`,
feste Höhe, Tabellen in scrollbarem Container); neue Blöcke brauchen eigene
Fälle in `scripts/text250-required-checks.json`; Deep-Link/`aria-current`/Fokus
bleiben; jede neue Route gehört in `docs/WEB-ROUTEN.md`.

Umsetzungsreihenfolge: (1) Zähler und Lauf-Status aus bestehenden Daten,
(2) Netz als Snapshot ohne Live-Kanal, (3) authentifizierter WebSocket,
(4) Reiter „Entscheidungen"/„Freigaben", Freigabe erst nach getestetem `POST`.

Abnahme: bisherige Inhalte unverändert; Lauf start-/stoppbar; Netz wächst live
und der Snapshot nach Neuladen zeigt denselben Graphen; ohne Login 401 bzw.
Socket-Abbruch; 240 px/250 % ohne Querüberlauf; offene Freigaben bleiben ohne
Klick offen.

## 5. Offene Punkte vor einer Umsetzung im Repo

1. **Ort:** eigener Ordner `spider_crawler/` neben `spider/` statt Eingriff in
   `orakel/spider.py`; Anbindung über eine dünne Schnittstelle in
   `orakel/intel.py`.
2. **Keine doppelte Wahrheit:** eigene Tabellen (`laeufe`, `seiten`, `kanten`, …),
   keine Schreibzugriffe auf die Handels-DB; Übergabe an den Vault über den
   bestehenden Schreibpfad.
3. **Messstand:** Nach einem echten Lauf werden Testzahl, Statements, Zeilen und
   Dateizahlen im Dossier neu gemessen, nicht geschätzt.

## 6. Auswertung eines Laufs (Skript)

`python scripts/crawler_auswertung.py --db orakel.db [--lauf N] [--json]` liest
einen Lauf **nur lesend** und nennt: Frontier (gesamt und offen), **geholt**
(`status = 'ok'`, darunter Duplikate), **verworfen** (`uebersprungen` = gar nicht
abgerufen, `fehler` = Abruf gescheitert) mit den gespeicherten Gründen,
Weiterleitungen sowie die HTTP-Abrufe je Art aus `crawler_abrufe`. Tiefe und
Budget des Crawlers ändert das Skript nicht.

**Listen statt Artikel** ist eine Näherung aus gespeicherten Daten, keine Messung
der Absicht einer Seite: Eine geholte Seite gilt als Listenseite, wenn sie
mindestens 8 gespeicherte ausgehende Verweise hat und ihr Ankertext mindestens
50 % des Haupttexts ausmacht. `--min-verweise` und `--anker-anteil` ändern die
Schwellen, beide stehen im Bericht. Die Zeilen der Listenseiten nennen Tiefe,
Verweise, Zeichen und Ankeranteil, damit jede Einordnung nachprüfbar bleibt;
Seiten ohne Haupttext werden getrennt gezählt und nie als Artikel ausgegeben.

Prüfung: `tests/test_crawler_auswertung.py` (Fixture-Lauf, einstellbare
Schwellen, Kommandozeile, fehlende Crawler-Tabellen).
