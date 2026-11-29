# Automatisierte Touch-Emulation: Chromium

**Stand:** 29. November 2026\
**Ergebnis:** Chromium bestanden; **kein Safari-Hardwaretest**\
**Prüfling:** Schiffsansicht `#v-ship` mit 25 Schauplätzen und 103 Agenten in elf Abteilungen\
**Daten:** frische Kopie von `seed/orakel-seed.db`

## Umgebung

| Feld | Eintrag |
|---|---|
| Browser | Playwright Chromium, headless |
| Betriebssystem | Windows, lokale Seed-Kopie |
| Server | `python -m orakel serve`, Port 3000 |
| Testart | emulierte Touch-Events über das Chromium-DevTools-Protokoll |
| Testskript | [`scripts/pruefe-touch.mjs`](../../scripts/pruefe-touch.mjs) |

Der Lauf prüft sechs Viewports mit `deviceScaleFactor: 3`, `isMobile` und
`hasTouch`: 390 × 844, 360 × 800, 844 × 390 (Querformat), 320 × 700 sowie
1100 × 800 und 1100 × 1400. Die beiden breiten Ansichten prüfen dieselbe
1024-px-Bildbühne; einen separaten Grossmodus gibt es nicht mehr. Die
Raumgrössen werden nach «Fit» gemessen; der Test schlägt fehl, wenn Räume oder
Abteilungsräume ausserhalb des Schiffsviewports liegen.

## Ergebnis

```text
Touch OK: Pan 52 px · Pinch 33 % → 82 % · 11 Abteilungen / 103 Agenten ohne Doppelung · Tippen öffnet HAUPTZENTRALE · Filter A 10 Agenten / gelöst · Fit 390 px 33 % · min. 79.7×30.0 px · 25/25 sichtbar · Porträt 360×800 30 % · min. 72.9×27.5 px · 25/25 sichtbar · Querformat 844×390 36 % · min. 88.7×33.4 px · 25/25 sichtbar · Breit 1100×800 37 % · min. 89.9×33.9 px · 25/25 sichtbar · Breit 1100×1400 49 % · min. 119.2×45.0 px · 25/25 sichtbar · Fit 320 px 26 % · min. 63.9×24.1 px · 25/25 sichtbar
```

Damit bestanden:

- Ein-Finger-Pan verschiebt das Schiff um 52 px, ohne den Zoom zu verändern.
- Zwei-Finger-Pinch zoomt von 33 % auf 82 %.
- Elf Abteilungsräume zählen zusammen 103 Agenten ohne doppelte Abteilung.
- Ein Tap auf die Hauptzentrale öffnet die Ops-Details und markiert genau
  einen Raum.
- Der Legendenfilter für Abteilung A hebt genau einen Raum mit zehn Agenten
  hervor, dimmt die übrigen 24 Räume und lässt sich wieder lösen.
- «Fit» zeigt in allen sechs Viewports 25 von 25 Räumen. Der kleinste Raum ist
  bei 390 px 79,7 × 30,0 px gross; bei 320 px bleibt er 63,9 × 24,1 px.
- Die Bühne bleibt bei 1100 px eine 1024-px-Bildbühne; es gibt keinen
  Moduswechsel und keinen `px-gross`-Zustand.

## Kompakte Abteilungslegende im Querformat

Der Lauf bei 844 × 390 prüft zusätzlich die kompakte Abteilungslegende:

- Die Legende ist im breiten Querformat standardmässig offen.
- Der Kopf nennt «SEKTOREN», «FILTER» und «11 ABTEILUNGEN».
- Alle elf Abteilungen sind sichtbar.
- Der Legendenkasten, seine Einträge und die Seite selbst laufen nach dem
  Aufklappen nicht horizontal über.

Dieselbe Kopf- und Überlaufprüfung besteht im Porträt bei 360 × 800, nachdem
die Legende per Tap aufgeklappt wurde.

## Grenzen

Der Lauf ist eine **Chromium-Emulation auf Windows**, kein Test auf einem
iPhone oder iPad und **kein Safari-Hardwaretest**. Nicht abgedeckt sind echtes
Safari-Verhalten, Safari-Seitenzoom, die Safari-Werkzeugleiste, das Drehen
eines physischen Geräts und das Trefferhalten mit einem echten Finger. Diese
Punkte bleiben der [manuellen Safari-Checkliste](IPHONE-SAFARI-CHECKLISTE.md)
vorbehalten.

Die früheren WebKit-Messungen bezogen sich auf den alten Pixel-Querschnitt mit
1500-/2400-px-Bühne und sind für die heutige Bildansicht nicht mehr
aussagekräftig. Für diese Fassung wurde WebKit nicht erneut ausgeführt.

Der Lauf ist read-only: Es werden keine schreibenden Aktionen wie «Lauf
starten» ausgelöst.

## Reproduktion

```bash
cp seed/orakel-seed.db /tmp/orakel-touch.db
ORAKEL_DB_PFAD=/tmp/orakel-touch.db python -m orakel serve --port 3000
node scripts/pruefe-touch.mjs --url http://127.0.0.1:3000
```

Der Touch-Test schreibt bei einem Fehler optional einen Screenshot nach
`--bilder <verzeichnis>`; im Erfolgsfall bleiben keine Dateien zurück.
