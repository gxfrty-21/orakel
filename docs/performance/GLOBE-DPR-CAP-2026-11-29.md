# Globe: DPR-Cap 1,0 als Produktivstandard

**Datum:** 29. November 2026

**Gegenstand:** 2D-Weltkugel (`IntelligenceGlobe`) mit 300 und 600
Graphknoten auf 390 und 1100 px, DPR 2 angefordert und Canvas-Cap 1,0.
Cap 2 bleibt als Vergleichsbasis.

**Nicht Teil:** Safari-, iPad- oder iPhone-Hardware. Die Messung läuft in
Headless Chromium ohne echte GPU-, Compositor- und Display-Hardware.

## Methode

- Messung: `scripts/messe-globe-synthetisch.mjs`
- 40 synthetische Zeichenwiederholungen, 30 Interaktionen, 1,5 s reale
  Frame-Messung je Szenario
- CPU 1×, Ziel 60 Hz
- Kalibrierung: feste Kontrolllast vor/nach jeder Breite/dpr-Matrix,
  Standardtoleranz ±10 %; nur `referenzfaehig: true` wird gewertet
- Cap 1,0: `--dpr-cap 1`; Vergleichsbasis: `--dpr-cap 2`

```bash
node scripts/messe-globe-synthetisch.mjs \
  --breiten 390,1100 --dprs 2 --groessen 300,600 \
  --wiederholungen 40 --interaktionen 30 --echt-sekunden 1.5 \
  --cpu-drosselungen 1 --ziel-hz 60 --dpr-cap 1 \
  --drift-toleranz 10 --ergebnis artifacts/globe-final-cap1b.json
```

## Ergebnis

`Z/Zi/Zo` = Zeichnen/Ziehen/Zoom. Frame-p95 in ms; verworfene Frames in %.
LoAF war in allen Zellen 0.

| Breite | Knoten | Cap | Canvas | Frame-p95 Z/Zi/Zo | verworfen Z/Zi/Zo | SLO 60 Hz |
|---:|---:|---:|---:|---|---|---|
| 390 | 300 | 1,0 | 356×520 | 16,7 / 16,7 / 16,7 | 0 / 0 / 0 | bestanden |
| 390 | 600 | 1,0 | 356×520 | 16,7 / 16,7 / 16,7 | 0 / 0 / 0 | bestanden |
| 1100 | 300 | 1,0 | 458×650 | 16,8 / 16,7 / 16,7 | 0 / 0 / 0 | bestanden |
| 1100 | 600 | 1,0 | 458×650 | 16,8 / 16,7 / 16,8 | 0 / 0 / 0 | bestanden |
| 390 | 300 | 2,0 | 712×1040 | 16,8 / 16,7 / 16,7 | 3,45 / 2,25 / 1,12 | bestanden |
| 390 | 600 | 2,0 | 712×1040 | 33,4 / 33,4 / 33,4 | 66,67 / 69,81 / 61,82 | verfehlt |
| 1100 | 300 | 2,0 | 916×1300 | 33,3 / 33,3 / 33,3 | 8,54 / 9,76 / 5,88 | verfehlt |
| 1100 | 600 | 2,0 | 916×1300 | 33,4 / 33,4 / 33,5 | 76,00 / 83,67 / 72,55 | verfehlt |

Kontrolldrift:

| Cap | Breite | p50 vorher → nachher | Drift | referenzfähig |
|---:|---:|---|---:|---|
| 1,0 | 390 | 5,2 → 4,9 ms | −5,77 % | ja |
| 1,0 | 1100 | 4,9 → 5,0 ms | +2,04 % | ja |
| 2,0 | 390 | 5,4 → 4,9 ms | −9,26 % | ja |
| 2,0 | 1100 | 5,1 → 5,5 ms | +7,84 % | ja |

Ein erster Cap-1,0-Lauf wurde wegen −15,25 % Drift im 390-px-Kontext
verworfen. Die Tabelle verwendet den vollständig gültigen
Wiederholungslauf.

### Normierte Vergleichswerte

`Verhältnis = realer Frame-p95 / Kontroll-p50`; damit sind 300/600 auch
über Sessions vergleichbar, wenn die Maschine insgesamt langsamer oder
schneller ist.

| Cap | Breite | 300 Knoten | 600 Knoten |
|---:|---:|---:|---:|
| 1,0 | 390 | 3,31 | 3,31 |
| 1,0 | 1100 | 3,37–3,39 | 3,37–3,39 |
| 2,0 | 390 | 3,24–3,26 | 6,49 |
| 2,0 | 1100 | 6,28 | 6,30–6,32 |

Mit Cap 1,0 bleibt das Verhältnis bei 600 Knoten auf dem Niveau von 300
Knoten. Mit Cap 2,0 verdoppelt es sich bei 600 Knoten.

## Visueller Vergleich

Fester synthetischer 600-Knoten-Graph, 356 × 520 CSS-Bühne, `yaw = 0`,
`tilt = -0.38`, `zoom = 1`, Ausschnitt 1:1 um die Kugel. Gezeigt sind die
Caps 2,0, 1,5, 1,25 und 1,0.

![DPR-Cap-Vergleich bei 600 Knoten](globe-dpr-cap-vergleich.png)

Cap 1,0 ist sichtbar weicher: dünne Sterne und Kanten verlieren Schärfe,
Halos wirken breiter. Knoten, Kantenverläufe und die Diamantstruktur
bleiben klar erkennbar; es fehlen keine Strukturen.

## Einordnung

Cap 1,0 ist der einzige getestete Cap, der bei 600 Knoten auf beiden
Referenzbreiten 60 Hz erreicht. Cap 2,0 verfehlt das 60-Hz-SLO bei 600
Knoten deutlich; 1,5 und 1,25 lagen in der Voruntersuchung ebenfalls bei
33,4 ms. Der Produktivstandard ist deshalb `STANDARD_MAX_DPR = 1`.

Die Werte gelten für diese Maschine, diesen Stand und Headless Chromium.
Sie sind keine Laufzeitgarantie und kein Safari-Hardwarenachweis. Die
Rohdaten der beiden Läufe liegen lokal unter `artifacts/globe-final-cap1b.json`
und `artifacts/globe-final-cap2.json`.
