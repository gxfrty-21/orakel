# Performance-SLO für die 2D-Weltkugel

**Version 2 · 29. November 2026**

**Änderung in Version 2:** Der Canvas-DPR-Cap 1,0 ist Produktivstandard;
Abnahmelast und Budgets bleiben unverändert.

Dieses Dokument definiert das verbindliche Performance-Ziel für die
2D-Weltkugel (`IntelligenceGlobe`). Es trennt die synthetische
Vergleichsmessung von der realen Frame-Messung. Nur reale Frame-Zeiten
entscheiden über die Einhaltung des SLO.

## 1. Geltungsbereich

Das SLO gilt für die drei Nutzungsszenarien:

- **Zeichnen:** laufende Animation ohne Eingabe
- **Ziehen:** kontinuierliches Pointer-Ziehen
- **Zoom:** kontinuierliches Wheel-Zoomen

Referenzlast:

- **600 Graphknoten** (ohne Quellen- und Abteilungsanker)
- dpr 2 angefordert, **Canvas-DPR-Cap 1,0** (Produktivstandard)
- Viewports **390 × 844** und **1100 × 800**
- Chromium, Headless, ohne Compositor-Hardwarebeschleunigung

Die Größen 100, 300 und 1000 Graphknoten sind Diagnosewerte. Sie werden
berichtet, sind aber nicht die Abnahmelast. Weitere dpr-Werte und der Cap 2
sind ebenfalls diagnostisch.

## 2. Refresh-Profile

Das Frame-Budget ergibt sich aus der Ziel-Bildwiederholrate:

`B = 1000 / Ziel-Hz`

| Profil | Budget B | p95 Frame-Abstand | p99 Frame-Abstand | verworfene Frames | LoAF > 50 ms |
|---|---:|---:|---:|---:|---:|
| **60 Hz (Mindestprofil)** | 16,67 ms | ≤ 16,67 ms | ≤ 33,33 ms | ≤ 5 % | 0 |
| **120 Hz (Zielprofil)** | 8,33 ms | ≤ 8,33 ms | ≤ 16,67 ms | ≤ 5 % | 0 |

Die Budgets gelten mit einer Messtoleranz von 0,5 ms (siehe Definitionen).

Die Kriterien gelten für jedes der drei Szenarien separat.

### Definitionen

- **Frame-Abstand:** Differenz eindeutiger `requestAnimationFrame`-
  Zeitstempel. Doppelte Callbacks im selben Frame zählen nur einmal.
- **Verworfener Frame:** Frame-Abstand grösser als `1,5 × B`.
- **LoAF:** Long Animation Frame mit `duration > 50 ms` gemäss
  `PerformanceObserver` (`long-animation-frame`).
- **p95/p99:** Perzentile der Frame-Abstände im Messfenster.
- **JS-Zeit pro Frame:** Summe der instrumentierten rAF-Callback-Dauern je
  Frame-Zeitstempel. Sie enthält die Zeichenbefehle, aber keine
  Rasterisierung.
- **Rest pro Frame:** Frame-Abstand minus JS-Zeit desselben Frames. Bei
  gesättigter Bildrate ist das überwiegend Rasterisierung/Compositing, bei
  voller Bildrate überwiegend VSync-Warten. Der Wert trennt die beiden
  Anteile nur dort, wo die Zielrate nicht erreicht wird, und ist reine
  Diagnose, kein SLO-Kriterium.
- **Messtoleranz:** p95 und p99 werden mit **0,5 ms** Toleranz gegen das
  Budget verglichen. `requestAnimationFrame`-Zeitstempel liegen auf dem
  VSync-Raster; ein perfekter 60-Hz-Lauf meldet 16,7 ms statt 16,666… ms
  und würde sonst fälschlich als verfehlt gelten. Die Toleranz hebt das
  Budget nicht auf zwei Frames: 33,3 ms bei 60 Hz bleibt ein verworfener
  Frame und damit ein Befund.

## 3. Verhältnis zur synthetischen Messung

Die synthetische Messung erfasst weiterhin die direkte Dauer von
`_zeichnen()` sowie die synchrone Ereignisbehandlung für Ziehen und Zoom.
Diese Werte sind eine schnelle Vergleichsbasis und werden im Ergebnis
mitgeführt. Sie erfüllen oder verletzen das SLO nicht.

Das SLO wird ausschliesslich aus der **realen Frame-Messung** bewertet:

- laufende `requestAnimationFrame`-Schleife
- aktive Rotation und Partikel
- kontinuierliche Pointer-/Wheel-Ereignisse
- Frame-Abstände, verworfene Frames und LoAF

Damit wird geprüft, ob die synthetischen Werte tatsächlich sichtbares
Ruckeln abbilden.

### 3.1 Kalibrierung und Drift-Toleranz

Absolute Millisekunden sind zwischen Sessions nur vergleichbar, wenn die
Maschine gleich schnell arbeitet. Deshalb läuft in
`scripts/messe-globe-synthetisch.mjs` vor und nach jeder Messmatrix einer
Breite/dpr-Kombination eine feste, vom Globe-Code unabhängige Kontrolllast.
Die Messung nutzt standardmässig den Produktiv-Cap 1,0; `--dpr-cap 2` misst
die alte Vergleichsbasis.

- 712 × 1040 Pixel, 540 Halos, 600 Rauten und 120 Linien
- p50 aus 21 Läufen nach 8 Aufwärmläufen
- Ausführung bei CPU 1×, auch wenn die Matrix zuvor gedrosselt wurde

Die **Drift** ist die relative Änderung des Kontroll-p50 zwischen Start und
Ende:

`Drift = (p50_nachher − p50_vorher) / p50_vorher × 100 %`

Die Standardtoleranz beträgt **±10 %** und ist über `--drift-toleranz`
einstellbar. Liegt die Drift ausserhalb, setzt die Messung
`referenzfaehig: false`, markiert den Lauf als nicht referenzfähig und
verweigert die sessionsübergreifende Rohwertung. Mit `--streng` endet der
Lauf zusätzlich mit Exitcode 1.

Für den Vergleich über Sessions wird jeder Messwert zusätzlich als
**Verhältnis** ausgegeben:

`Verhältnis = Messwert / Kontroll-p50`

Das Verhältnis ist dimensionslos und bleibt lesbar, wenn die Maschine
insgesamt langsamer oder schneller ist. 300/600 Knoten werden deshalb über
ihr Verhältnis verglichen; rohe Millisekunden nur innerhalb eines
referenzfähigen Laufs. Die Kontrolllast verändert weder SLO-Status noch
Budget und ersetzt keinen Safari-Hardwaretest.

## 4. CPU-Profile

| Profil | Verwendung |
|---|---|
| **1× (ungebremst)** | Abnahme-SLO |
| **4×** | Stressdiagnose, keine Abnahme |
| **6×** | Optionale Stressdiagnose, keine Abnahme |

Eine CPU-Drosselung ist eine Laborannäherung an schwächere Geräte. Sie
ersetzt keine echte Hardwareprüfung. Stressergebnisse werden mit denselben
Kriterien berichtet, aber nicht als Abnahme gewertet.

## 5. Statuswerte

| Status | Bedeutung |
|---|---|
| `bestanden` | Alle Kriterien des Profils sind erfüllt. |
| `verfehlt` | Mindestens ein Kriterium ist nicht erfüllt. |
| `nicht_anwendbar` | Die Messumgebung erreicht die Zielrate nicht, z. B. 120 Hz auf einem 60-Hz-Headless-Display. |
| `nicht_bewertbar` | Zu wenige Frames oder LoAF wird vom Browser nicht unterstützt. |

Für 120 Hz gilt das Profil nur als anwendbar, wenn die ungebremste
Umgebung mindestens 85 % der Zielrate erreicht. Wird auf einem 60-Hz-Display
gemessen, bleibt der 120-Hz-Status `nicht_anwendbar`; die synthetischen
Vergleichswerte werden trotzdem gegen das 120-Hz-Budget ausgewiesen.

## 6. Abnahmeregel

Ein Referenzlauf ist bestanden, wenn für **Zeichnen, Ziehen und Zoom** bei
600 Graphknoten, dpr 2 angefordert, Canvas-Cap 1,0 und beiden
Referenz-Viewports jeweils das 60-Hz-Profil `bestanden` ist. Das
120-Hz-Profil wird zusätzlich berichtet; auf 60-Hz-Hardware ist es nicht
abnehmbar. Der aktuelle Messbericht steht in
[performance/GLOBE-DPR-CAP-2026-11-29.md](performance/GLOBE-DPR-CAP-2026-11-29.md).

Die 1000-Knoten-Messung und die CPU-Stressprofile sind Diagnose und dürfen
nicht als Produktivlastnachweis interpretiert werden.

## 7. Grenzen

- Headless Chromium ohne echte GPU-, Compositor- und Display-Hardware.
- Keine Aussage über Safari, iPad oder iPhone; dafür gilt die separate
  Hardware-Checkliste.
- Die Referenzlast 600 Graphknoten ist ein Startwert aus der bisherigen
  synthetischen Messung und keine Produktgarantie.
- Das SLO misst Frame-Kadenz und LoAF, nicht die vollständige
  Eingabelatenz vom Finger bis zum sichtbaren Pixel.
- Eine Renderer-Optimierung ist nicht Teil dieser SLO-Definition.

## 8. Änderungskontrolle

Änderungen an Budgets, Referenzlast oder Kriterien benötigen eine neue
Version dieses Dokuments und eine entsprechende Anpassung der Messausgabe.
Die synthetische 8-ms-Schwelle bleibt eine diagnostische Grösse und ist
nicht mit dem SLO gleichzusetzen.
