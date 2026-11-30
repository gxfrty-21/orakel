#!/usr/bin/env node
/**
 * Synthetische Messung der 2D-Weltkugel.
 *
 * Die Messung baut eine eigene Testbühne im Browser auf und speist
 * IntelligenceGlobe.setData() mit deterministischen Graphen. Produktivcode
 * und Produktivdaten werden weder verändert noch gelesen.
 *
 * Gemessen werden pro Matrixzelle:
 *   - Zeichnen: direkte Dauer von _zeichnen() nach dem Aufwärmen,
 *   - Ziehen: Dauer eines Pointermove-Ereignisses bis zum fertigen Frame,
 *   - Zoom: Dauer eines Wheel-Ereignisses bis zum fertigen Frame,
 *   - reale Frame-Abstände, verworfene Frames und Long Animation Frames
 *     während laufender Animation, Ziehen und Zoom.
 *
 * Die synthetischen Zeiten sind CPU-/Canvas-Zeiten ohne Compositor. Die
 * realen Frame-Zeiten laufen über requestAnimationFrame und können optional
 * per CDP-CPU-Drosselung gebremst werden. Das SLO steht in
 * docs/PERFORMANCE-SLO.md; nur die realen Frame-Zeiten bewerten es. Die
 * Messung wartet vor dem Aufwärmen auf die lokalen Landpunkte und bricht ab,
 * wenn nur der Fallback geladen wurde.
 *
 * Aufruf:
 *   node scripts/messe-globe-synthetisch.mjs [--url http://127.0.0.1:3000]
 *     [--breiten 390,1100] [--dprs 1,2] [--groessen 14,50,100,200,400,800]
 *     [--wiederholungen 80] [--interaktionen 50] [--echt-sekunden 1.5]
 *     [--cpu-drosselungen 1,4] [--ziel-hz 60,120] [--dpr-cap 2]
 *     [--drift-toleranz 10] [--streng] [--ergebnis DATEI]
 *
 * Vor und nach jeder Messmatrix einer Breite/dpr-Kombination läuft eine feste,
 * vom Renderer unabhängige 2D-Kontrolllast. Ihre Drift muss innerhalb der
 * Toleranz bleiben; sonst ist der Lauf nicht referenzfähig. Die Messwerte
 * werden zusätzlich als Verhältnis zum Kontroll-p50 ausgewiesen, damit
 * 300/600 Knoten über Sessions vergleichbar bleiben.
 */

import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { chromium } from 'playwright';

const opts = {
  url: 'http://127.0.0.1:3000',
  breiten: [390, 1100],
  dprs: [1, 2],
  groessen: [14, 50, 100, 200, 400, 800],
  wiederholungen: 80,
  interaktionen: 50,
  echtSekunden: 1.5,
  cpuDrosselungen: [1, 4],
  zielHz: [60, 120],
  // Produktivstandard der Kugel; --dpr-cap 2 misst die alte Vergleichsbasis.
  dprCap: 1,
  driftToleranzProzent: 10,
  streng: false,
  ergebnis: null,
};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--url') opts.url = argv[++i];
  else if (argv[i] === '--breiten') opts.breiten = argv[++i].split(',').map(Number);
  else if (argv[i] === '--dprs') opts.dprs = argv[++i].split(',').map(Number);
  else if (argv[i] === '--groessen') opts.groessen = argv[++i].split(',').map(Number);
  else if (argv[i] === '--wiederholungen') opts.wiederholungen = Number(argv[++i]);
  else if (argv[i] === '--interaktionen') opts.interaktionen = Number(argv[++i]);
  else if (argv[i] === '--echt-sekunden') opts.echtSekunden = Number(argv[++i]);
  else if (argv[i] === '--cpu-drosselungen') opts.cpuDrosselungen = argv[++i].split(',').map(Number);
  else if (argv[i] === '--ziel-hz') opts.zielHz = argv[++i].split(',').map(Number);
  else if (argv[i] === '--dpr-cap') opts.dprCap = Number(argv[++i]);
  else if (argv[i] === '--drift-toleranz') opts.driftToleranzProzent = Number(argv[++i]);
  else if (argv[i] === '--streng') opts.streng = true;
  else if (argv[i] === '--ergebnis') opts.ergebnis = argv[++i];
  else if (argv[i] === '--hilfe' || argv[i] === '-h') {
    console.log('Aufruf: node scripts/messe-globe-synthetisch.mjs [--url URL] [--breiten 390,1100] [--dprs 1,2] [--groessen 14,50,100,200,400,800] [--wiederholungen 80] [--interaktionen 50] [--echt-sekunden 1.5] [--cpu-drosselungen 1,4] [--ziel-hz 60,120] [--dpr-cap 2] [--drift-toleranz 10] [--streng] [--ergebnis DATEI]');
    console.log('Die Grössen werden numerisch sortiert. Die 8-ms-Grenze gilt erst ab mindestens zwei aufeinanderfolgenden Grössen >8 ms, alle grösseren ebenfalls >8.');
    console.log('Die Kontrolllast läuft vor und nach jeder Breite/dpr-Matrix bei CPU 1x; Drift über der Toleranz markiert den Lauf als nicht referenzfähig. --streng setzt dann Exitcode 1.');
    console.log('Das reale Frame-SLO steht in docs/PERFORMANCE-SLO.md; CPU 1x ist Abnahme, 4x/6x sind Stressdiagnose.');
    process.exit(0);
  } else {
    console.error(`Unbekannte Option: ${argv[i]}`);
    process.exit(2);
  }
}
opts.url = opts.url.replace(/\/$/, '');
if (!opts.breiten.length || opts.breiten.some(b => !Number.isFinite(b) || b < 240)) {
  console.error('Die Breiten müssen Zahlen ab 240 sein.');
  process.exit(2);
}
if (!opts.dprs.length || opts.dprs.some(d => !Number.isFinite(d) || d <= 0 || d > 2)) {
  console.error('Die dpr-Werte müssen Zahlen grösser 0 bis 2 sein.');
  process.exit(2);
}
if (!opts.groessen.length || opts.groessen.some(g => !Number.isFinite(g) || g < 1)) {
  console.error('Die Graphgrössen müssen positive Zahlen sein.');
  process.exit(2);
}
if (!Number.isFinite(opts.wiederholungen) || opts.wiederholungen < 10) {
  console.error('Die Wiederholungen müssen mindestens 10 betragen.');
  process.exit(2);
}
if (!Number.isFinite(opts.interaktionen) || opts.interaktionen < 10) {
  console.error('Die Interaktionen müssen mindestens 10 betragen.');
  process.exit(2);
}
if (!Number.isFinite(opts.echtSekunden) || opts.echtSekunden < 0.5) {
  console.error('Die reale Messdauer muss mindestens 0,5 Sekunden betragen.');
  process.exit(2);
}
if (!opts.cpuDrosselungen.length
  || opts.cpuDrosselungen.some(c => !Number.isFinite(c) || c < 1 || c > 20)) {
  console.error('Die CPU-Drosselungen müssen Zahlen von 1 bis 20 sein.');
  process.exit(2);
}
if (!opts.zielHz.length || opts.zielHz.some(hz => !Number.isFinite(hz) || hz <= 0 || hz > 240)) {
  console.error('Die Ziel-Hz müssen Zahlen grösser 0 bis 240 sein.');
  process.exit(2);
}
if (!Number.isFinite(opts.dprCap) || opts.dprCap <= 0 || opts.dprCap > 2) {
  console.error('Der DPR-Cap muss eine Zahl grösser 0 bis 2 sein.');
  process.exit(2);
}
if (!Number.isFinite(opts.driftToleranzProzent)
  || opts.driftToleranzProzent <= 0 || opts.driftToleranzProzent > 50) {
  console.error('Die Drift-Toleranz muss eine Zahl grösser 0 bis 50 Prozent sein.');
  process.exit(2);
}

// Die Reihenfolge der CLI-Argumente darf die Messmatrix und die Auswertung
// nicht verändern. Gleiche Werte werden nur einmal gemessen.
opts.breiten = [...new Set(opts.breiten)].sort((a, b) => a - b);
opts.dprs = [...new Set(opts.dprs)].sort((a, b) => a - b);
opts.groessen = [...new Set(opts.groessen)].sort((a, b) => a - b);
opts.cpuDrosselungen = [...new Set(opts.cpuDrosselungen)].sort((a, b) => a - b);
opts.zielHz = [...new Set(opts.zielHz)].sort((a, b) => a - b);

function quantil(werte, p) {
  if (!werte.length) return 0;
  const sortiert = [...werte].sort((a, b) => a - b);
  return sortiert[Math.min(sortiert.length - 1, Math.ceil(sortiert.length * p) - 1)];
}

function runde(wert) {
  return Math.round(wert * 100) / 100;
}

function statistik(werte) {
  if (!werte.length) return { mittel: 0, median: 0, p95: 0, p99: 0, max: 0 };
  const summe = werte.reduce((a, b) => a + b, 0);
  return {
    mittel: runde(summe / werte.length),
    median: runde(quantil(werte, 0.5)),
    p95: runde(quantil(werte, 0.95)),
    p99: runde(quantil(werte, 0.99)),
    max: runde(Math.max(...werte)),
  };
}

const MIN_BESTAETIGUNGEN = 2;
const SLO_DROPPED_FAKTOR = 1.5;
const SLO_DROPPED_PROZENT = 5;
const SLO_LOAF_MS = 50;
// requestAnimationFrame-Zeitstempel liegen auf dem VSync-Raster: 60 Hz wird
// als 16,7 ms statt 16,666… ms gemeldet. Ohne Toleranz gälte ein perfekter
// 60-Hz-Lauf als verfehlt, obwohl kein Frame verworfen wurde.
const SLO_TOLERANZ_MS = 0.5;

function bildrate(zeiten) {
  if (zeiten.length < 2) return 0;
  return (zeiten.length - 1) * 1000 / (zeiten.at(-1) - zeiten[0]);
}

function relevanteLoaf(eintraege, start, ende) {
  return (eintraege || []).filter(e => e.duration > SLO_LOAF_MS
    && e.startTime + e.duration >= start && e.startTime <= ende + 100);
}

function loafStatistik(eintraege) {
  const sortiert = [...eintraege].sort((a, b) => b.duration - a.duration);
  const blockingMs = eintraege.reduce((summe, e) => summe + Number(e.blockingDuration || 0), 0);
  return {
    anzahl: eintraege.length,
    maxMs: runde(sortiert[0] ? sortiert[0].duration : 0),
    blockingMs: runde(blockingMs),
    beispiele: sortiert.slice(0, 3).map(e => {
      const skript = (e.scripts || []).find(s => s.sourceURL) || {};
      return {
        dauerMs: runde(e.duration),
        blockingMs: runde(Number(e.blockingDuration || 0)),
        quelle: skript.sourceURL || null,
        funktion: skript.functionName || null,
      };
    }),
  };
}

function realStatistik(roh) {
  const zeiten = [...new Set((roh.zeiten || []).map(Number))].sort((a, b) => a - b);
  const intervalle = zeiten.slice(1).map((zeit, i) => zeit - zeiten[i]);
  const frameMs = statistik(intervalle);
  // Mehrere rAF-Callbacks können denselben Frame-Zeitstempel tragen. Ihre
  // Dauern addieren sich zur JS-Zeit dieses Frames; der Rest des Abstands ist
  // VSync-Warten plus Rasterisierung/Compositing.
  const jsProFrame = new Map();
  for (const frame of roh.frames || []) {
    const zeit = Number(frame.zeit);
    const dauer = Number(frame.dauer);
    if (!Number.isFinite(zeit) || !Number.isFinite(dauer)) continue;
    jsProFrame.set(zeit, (jsProFrame.get(zeit) || 0) + dauer);
  }
  const jsWerte = [...jsProFrame.values()];
  const restWerte = intervalle
    .map((abstand, i) => {
      const js = jsProFrame.get(zeiten[i]);
      return js === undefined ? null : Math.max(0, abstand - js);
    })
    .filter(wert => wert !== null);
  const loaf = relevanteLoaf(roh.loaf, roh.start, roh.ende);
  return {
    frames: zeiten.length,
    beobachteteHz: runde(bildrate(zeiten)),
    frameMs,
    intervalle,
    jsProFrameMs: statistik(jsWerte),
    restMs: statistik(restWerte),
    restDefinition: 'Frame-Abstand minus JS-Zeit; enthält VSync-Warten und Rasterisierung',
    verworfeneDefinition: 'Frame-Abstand > 1,5 × Budget',
    loaf: loafStatistik(loaf),
    loafUnterstuetzt: Boolean(roh.loafUnterstuetzt),
  };
}

function sloBewertung(real, zielHz, umgebungMaxHz) {
  const budgetMs = 1000 / zielHz;
  const intervalle = real.intervalle || [];
  const verworfen = intervalle.filter(wert => wert > budgetMs * SLO_DROPPED_FAKTOR).length;
  const verworfenProzent = intervalle.length
    ? runde(verworfen / intervalle.length * 100)
    : 100;
  const basis = {
    zielHz,
    budgetMs: runde(budgetMs),
    toleranzMs: SLO_TOLERANZ_MS,
    p95FrameMs: real.frameMs.p95,
    p99FrameMs: real.frameMs.p99,
    beobachteteHz: real.beobachteteHz,
    verworfeneFrames: verworfen,
    verworfeneProzent: verworfenProzent,
    loafAnzahl: real.loaf.anzahl,
    loafMaxMs: real.loaf.maxMs,
  };

  if (!real.loafUnterstuetzt) {
    return { ...basis, status: 'nicht_bewertbar', grund: 'LoAF wird vom Browser nicht unterstützt.' };
  }
  if (real.frames < 3) {
    return { ...basis, status: 'nicht_bewertbar', grund: 'Zu wenige reale Frames im Messfenster.' };
  }
  if (!Number.isFinite(umgebungMaxHz) || umgebungMaxHz < zielHz * 0.85) {
    return {
      ...basis,
      status: 'nicht_anwendbar',
      grund: `Messumgebung erreicht ${runde(umgebungMaxHz || 0)} Hz statt mindestens ${runde(zielHz * 0.85)} Hz.`,
    };
  }

  const gruende = [];
  if (real.frameMs.p95 > budgetMs + SLO_TOLERANZ_MS) gruende.push('p95 über Budget');
  if (real.frameMs.p99 > 2 * budgetMs + SLO_TOLERANZ_MS) gruende.push('p99 über 2× Budget');
  if (verworfenProzent > SLO_DROPPED_PROZENT) gruende.push('zu viele verworfene Frames');
  if (real.loaf.anzahl > 0) gruende.push('LoAF über 50 ms');

  return {
    ...basis,
    status: gruende.length ? 'verfehlt' : 'bestanden',
    gruende,
  };
}

function pruefeCanvasUndDpr(stand, angefordert, dprCap, zelle) {
  const dprAbweichung = Math.abs(stand.dpr - angefordert);
  if (dprAbweichung > 1e-9) {
    throw new Error(
      `${zelle}: window.devicePixelRatio ist ${stand.dpr}, angefordert war ${angefordert}.`,
    );
  }
  if (Math.abs(stand.dprCap - dprCap) > 1e-9) {
    throw new Error(
      `${zelle}: DPR-Cap ist ${stand.dprCap}, angefordert war ${dprCap}.`,
    );
  }
  const canvasDpr = Math.min(dprCap, stand.dpr);
  if (Math.abs(stand.canvasDpr - canvasDpr) > 1e-9) {
    throw new Error(
      `${zelle}: Canvas nutzt dpr ${stand.canvasDpr}, erwartet war ${canvasDpr}.`,
    );
  }
  const erwarteteBreite = Math.round(stand.cssBreite * canvasDpr);
  const erwarteteHoehe = Math.round(stand.cssHoehe * canvasDpr);
  if (Math.abs(stand.internBreite - erwarteteBreite) > 1
    || Math.abs(stand.internHoehe - erwarteteHoehe) > 1) {
    throw new Error(
      `${zelle}: Canvas-Innenmass ${stand.internBreite}x${stand.internHoehe} passt nicht `
      + `zu ${stand.cssBreite}x${stand.cssHoehe} CSS-px bei dpr ${canvasDpr} `
      + `(erwartet ${erwarteteBreite}x${erwarteteHoehe}).`,
    );
  }
}

/**
 * Vergleicht die feste Kontrolllast vor und nach einer Messmatrix. Die Drift
 * ist relativ, damit sie unabhängig von der absoluten Maschinengeschwindigkeit
 * lesbar bleibt. Nur Läufe innerhalb der Toleranz sind referenzfähig.
 */
function kontrolleAuswertung(vorher, nachher, toleranzProzent) {
  const vorherMs = Number(vorher && vorher.p50);
  const nachherMs = Number(nachher && nachher.p50);
  const driftProzent = vorherMs > 0 ? (nachherMs - vorherMs) / vorherMs * 100 : 0;
  return {
    vorherMs: runde(vorherMs),
    nachherMs: runde(nachherMs),
    vorherP95Ms: runde(Number(vorher && vorher.p95)),
    nachherP95Ms: runde(Number(nachher && nachher.p95)),
    mittelMs: runde((vorherMs + nachherMs) / 2),
    driftProzent: runde(driftProzent),
    toleranzProzent,
    gueltig: vorherMs > 0 && nachherMs > 0
      && Math.abs(driftProzent) <= toleranzProzent,
  };
}

/**
 * Sucht nicht den ersten p95-Ausreisser, sondern den Beginn eines stabilen
 * Suffixes: mindestens zwei aufeinanderfolgende gemessene Grössen müssen über
 * 8 ms liegen, und alle grösseren Messpunkte ebenfalls. Der letzte Messpunkt
 * davor begrenzt den Übergangsbereich nach unten.
 */
function robusteGrenze(ergebnisse, filter, feld) {
  const werte = ergebnisse
    .filter(filter)
    .map(e => ({ graphKnoten: e.graphKnoten, p95: e[feld].p95 }))
    .sort((a, b) => a.graphKnoten - b.graphKnoten);
  const ueber8 = werte.filter(w => w.p95 > 8).map(w => w.graphKnoten);
  let start = -1;
  for (let i = 0; i < werte.length; i++) {
    if (werte.slice(i).every(w => w.p95 > 8)) {
      start = i;
      break;
    }
  }

  if (start === -1) {
    return {
      status: ueber8.length ? 'nicht_belastbar' : 'nicht_erreicht',
      maxGraphKnoten: werte.length ? werte[werte.length - 1].graphKnoten : null,
      ueber8,
      werte,
    };
  }

  const bestaetigungen = werte.length - start;
  if (bestaetigungen < MIN_BESTAETIGUNGEN) {
    return {
      status: 'nicht_belastbar',
      abGraphKnoten: werte[start].graphKnoten,
      bestaetigungen,
      ueber8,
      werte,
    };
  }

  const vorher = start > 0 ? werte[start - 1] : null;
  return {
    status: 'belastbar',
    vonGraphKnoten: vorher ? vorher.graphKnoten : null,
    bisGraphKnoten: werte[start].graphKnoten,
    abGraphKnoten: werte[start].graphKnoten,
    bestaetigtBisGraphKnoten: werte[werte.length - 1].graphKnoten,
    bestaetigungen,
    ueber8,
    werte,
  };
}

const ergebnisse = [];
const kontrolleKontexte = [];
let browser;
try {
  browser = await chromium.launch({
    headless: true,
    args: ['--disable-background-timer-throttling'],
  });
  const version = browser.version();

  for (const breite of opts.breiten) {
    const hoehe = breite < 600 ? 844 : 800;
    const stage = breite < 600
      ? { breite: 356, hoehe: 520 }
      : { breite: 458, hoehe: 650 };

    for (const dpr of opts.dprs) {
      const context = await browser.newContext({
        viewport: { width: breite, height: hoehe },
        deviceScaleFactor: dpr,
        reducedMotion: 'no-preference',
      });
      const page = await context.newPage();
      await page.addInitScript(() => {
        const original = window.requestAnimationFrame.bind(window);
        window.__globeReal = { frames: [], loaf: [], loafUnterstuetzt: false };
        window.requestAnimationFrame = (callback) => original((zeit) => {
          const start = performance.now();
          try {
            callback(zeit);
          } finally {
            window.__globeReal.frames.push({ zeit, dauer: performance.now() - start });
          }
        });
        try {
          const observer = new PerformanceObserver((liste) => {
            for (const eintrag of liste.getEntries()) {
              window.__globeReal.loaf.push({
                startTime: eintrag.startTime,
                duration: eintrag.duration,
                blockingDuration: eintrag.blockingDuration,
                scripts: (eintrag.scripts || []).slice(0, 5).map(s => ({
                  sourceURL: s.sourceURL || null,
                  functionName: s.functionName || null,
                })),
              });
            }
          });
          observer.observe({ type: 'long-animation-frame', buffered: true });
          window.__globeReal.loafUnterstuetzt = true;
        } catch (_) {}
      });

      await page.goto(`${opts.url}/?messung=globe-synthetisch#/overview`, {
        waitUntil: 'domcontentloaded',
      });

      await page.evaluate(({ stageBreite, stageHoehe, dprCap }) => {
        window.__globeDprCap = dprCap;
        document.body.innerHTML = `
          <div style="position:fixed;right:8px;top:8px;z-index:10;padding:4px 8px;background:#3a1020;color:#ffb3d1;border:1px solid #ff63b0;font:12px system-ui,sans-serif">TESTDATEN · synthetische Graphmessung · keine Produktivdaten</div>
          <div id="bench" style="display:flex;align-items:flex-start;font:12px system-ui,sans-serif;margin:0">
            <div id="globeSources" style="width:120px;height:${stageHoehe}px;overflow:hidden"></div>
            <div id="globeStage" style="position:relative;flex:0 0 auto;width:${stageBreite}px;height:${stageHoehe}px">
              <canvas id="globeCanvas" style="display:block;width:100%;height:100%"></canvas>
            </div>
            <div id="globeDepartments" style="width:120px;height:${stageHoehe}px;overflow:hidden"></div>
          </div>
          <div hidden>
            <span id="globeSourceTotal"></span>
            <span id="globeSourceCount"></span>
            <span id="globeMessageCount"></span>
            <span id="globeDeptTotal"></span>
            <span id="globeActivity"></span>
            <span id="globeActivityDetail"></span>
            <span id="globeNodeCount"></span>
            <span id="globeEdgeCount"></span>
            <span id="globeSourceCountTop"></span>
            <span id="globeMessageCountTop"></span>
            <span id="globeMarketCountTop"></span>
            <span id="globeMeta"></span>
            <div id="globeDetail"></div>
            <div id="globeTooltip"></div>
            <div id="globeEmpty"></div>
            <div id="globeLegend"></div>
            <div id="globeMode"><b>SYNTHETISCH</b></div>
            <div id="globeModeDetail"></div>
            <div id="globeHint"></div>
            <button id="globeReset" type="button">Reset</button>
            <button id="globeToggleSpin" type="button">Rotation</button>
          </div>`;
        document.body.style.margin = '0';
      }, { stageBreite: stage.breite, stageHoehe: stage.hoehe, dprCap: opts.dprCap });

      await page.evaluate(async () => {
        const mod = await import('/static/globe2d.js?messung=globe-synthetisch');
        const globe = new mod.IntelligenceGlobe(document.getElementById('globeStage'), {
          maxDpr: Number(window.__globeDprCap) || 2,
        });
        await globe.landBereit;
        if (!globe.landGeladen || globe.kugel.length < 1000) {
          throw new Error('Landdaten nicht geladen');
        }
        globe.setActive(false);

        window.__globeBench = {
          globe,
          canvas: document.getElementById('globeCanvas'),
          land: { geladen: globe.landGeladen, punkte: globe.kugel.length },
          datenFuer(anzahl) {
            const farben = ['#38e8ff', '#e8c46a', '#ff63b0', '#8ffcff', '#c58cff'];
            const quellen = Array.from({ length: 6 }, (_, i) => ({
              id: `q${i}`,
              name: `TESTDATEN · Quelle ${i + 1}`,
              color: farben[i % farben.length],
              count: i % 3,
              messages: i % 3,
              market_symbols: 0,
              demo: true,
              testdaten: true,
            }));
            const abteilungen = Array.from({ length: 6 }, (_, i) => ({
              id: `d${i}`,
              name: `TESTDATEN · Abteilung ${i + 1}`,
              color: farben[(i + 2) % farben.length],
              agent_runs: i % 4,
              active: i % 3 === 0,
              demo: true,
              testdaten: true,
            }));
            const graph = Array.from({ length: anzahl }, (_, i) => ({
              id: `k${i}`,
              type: 'claim',
              category: i % 3 === 0 ? 'Signal' : 'Claim',
              title: `TESTDATEN · Knoten ${i + 1}`,
              summary: 'Rein synthetische Testdaten; nicht aus SQLite oder dem Produktivgraph.',
              source: quellen[i % quellen.length].name,
              department: abteilungen[i % abteilungen.length].name,
              relevance: 0.2 + (i % 8) * 0.1,
              active: i % 17 === 0,
              color: farben[i % farben.length],
              demo: true,
              testdaten: true,
            }));
            const nodes = [
              { id: 'hub', type: 'hub', title: 'TESTDATEN · Hub', color: '#38e8ff', demo: true, testdaten: true },
              ...quellen.map(q => ({ ...q, id: `source:${q.id}`, type: 'source', title: q.name })),
              ...abteilungen.map(a => ({ ...a, id: `dept:${a.id}`, type: 'department', title: a.name })),
              ...graph,
            ];
            const kantenProSeite = Math.max(1, Math.round(anzahl / 14));
            const edges = [];
            for (let i = 0; i < anzahl; i++) {
              edges.push({
                from: `k${i}`,
                to: `k${(i + 1) % anzahl}`,
                active: i % 19 === 0,
              });
            }
            for (let i = 0; i < Math.min(anzahl, kantenProSeite); i++) {
              edges.push({
                from: `source:${quellen[i % quellen.length].id}`,
                to: `k${i}`,
                active: i % 5 === 0,
              });
            }
            for (let i = 0; i < Math.min(anzahl, kantenProSeite); i++) {
              edges.push({
                from: `k${anzahl - 1 - i}`,
                to: `dept:${abteilungen[i % abteilungen.length].id}`,
                active: i % 7 === 0,
              });
            }
            const data = {
              nodes,
              edges,
              sources: quellen,
              departments: abteilungen,
              counts: { nodes: nodes.length, edges: edges.length },
              activity: { label: 'TESTDATEN · synthetische Messung', detail: 'Keine Produktivdaten' },
              window: { label: 'TESTDATEN · synthetisch' },
              generated_at: '2026-11-29T00:00:00Z',
              legend: farben.map((color, i) => ({ color, label: `TESTDATEN · Typ ${i + 1}` })),
              demo: true,
              testdaten: true,
              datenquelle: 'messe-globe-synthetisch',
              demo_hinweis: 'TESTDATEN · ausschliesslich synthetische Messdaten',
            };
            return { data, knoten: anzahl, knotenGesamt: nodes.length, kanten: edges.length };
          },
          pointer(typ, cx, cy, buttons) {
            return new PointerEvent(typ, {
              bubbles: true,
              cancelable: true,
              pointerId: 1,
              pointerType: 'mouse',
              isPrimary: true,
              button: 0,
              buttons,
              clientX: cx,
              clientY: cy,
            });
          },
          messeZeichnen(wiederholungen) {
            for (let i = 0; i < 8; i++) this.globe._zeichnen();
            const werte = [];
            for (let i = 0; i < wiederholungen; i++) {
              const start = performance.now();
              this.globe._zeichnen();
              werte.push(performance.now() - start);
            }
            return werte;
          },
          messeKontrolle(wiederholungen = 21) {
            if (!this._kontrolle) {
              const canvas = document.createElement('canvas');
              canvas.width = 712;
              canvas.height = 1040;
              // Der Readback erzwingt die Rasterisierung. willReadFrequently
              // hält den Kontrollpfad auf einem stabilen Software-Backend;
              // ohne den Hinweis wechselt Chromium nach den ersten Readbacks
              // die Rasterung und die "Drift" wäre ein Backendwechsel.
              const ctx = canvas.getContext('2d', { willReadFrequently: true });
              const sprite = document.createElement('canvas');
              sprite.width = 128;
              sprite.height = 128;
              const sctx = sprite.getContext('2d');
              const gradient = sctx.createRadialGradient(64, 64, 0, 64, 64, 64);
              gradient.addColorStop(0, 'rgba(56,232,255,.5)');
              gradient.addColorStop(0.55, 'rgba(56,232,255,.16)');
              gradient.addColorStop(1, 'rgba(56,232,255,0)');
              sctx.fillStyle = gradient;
              sctx.fillRect(0, 0, 128, 128);
              this._kontrolle = { ctx, sprite };
            }
            const { ctx, sprite } = this._kontrolle;
            const median = (liste) => {
              const sortiert = [...liste].sort((a, b) => a - b);
              return sortiert[Math.floor((sortiert.length - 1) / 2)];
            };
            const werte = [];
            for (let lauf = 0; lauf < wiederholungen + 8; lauf++) {
              const start = performance.now();
              ctx.clearRect(0, 0, 712, 1040);
              // Feste, rendererunabhängige Last: 540 Halos, 600 Rauten,
              // 120 Linien. Sie approximiert die Fillrate der Kugel, nicht
              // deren Code oder Daten; die Grösse hält die Laufzeit über der
              // Rundungs- und Rauschschwelle.
              for (let i = 0; i < 540; i++) {
                const x = 13 + (i % 27) * 26;
                const y = 26 + Math.floor(i / 27) * 52;
                const s = 28 + (i % 5) * 6;
                ctx.drawImage(sprite, x - s / 2, y - s / 2, s, s);
              }
              for (let i = 0; i < 600; i++) {
                const x = 8 + (i * 97) % 696;
                const y = 8 + (i * 53) % 1024;
                const s = 3 + (i % 4) * 1.5;
                ctx.save();
                ctx.translate(x, y);
                ctx.rotate(Math.PI / 4);
                ctx.fillStyle = i % 3 ? 'rgba(191,244,255,.6)' : 'rgba(255,99,176,.55)';
                ctx.fillRect(-s / 2, -s / 2, s, s);
                ctx.restore();
              }
              ctx.beginPath();
              for (let i = 0; i < 120; i++) {
                const y = 10 + i * 8.5;
                ctx.moveTo(10, y);
                ctx.lineTo(702, y + Math.sin(i) * 6);
              }
              ctx.strokeStyle = 'rgba(56,232,255,.22)';
              ctx.lineWidth = 1;
              ctx.stroke();
              // Readback erzwingt die Rasterisierung; ohne ihn könnte der
              // Browser die Zeichenbefehle nur sammeln.
              ctx.getImageData(0, 0, 1, 1);
              const dauer = performance.now() - start;
              if (lauf >= 8) werte.push(dauer);
            }
            const sortiert = [...werte].sort((a, b) => a - b);
            return {
              p50: median(werte),
              p95: sortiert[Math.min(sortiert.length - 1, Math.ceil(sortiert.length * 0.95) - 1)] || 0,
              werte: werte.map(w => Math.round(w * 100) / 100),
            };
          },
          messeZiehen(anzahl) {
            this.globe._zuruecksetzen();
            const rect = this.canvas.getBoundingClientRect();
            const x = rect.left + rect.width / 2;
            const y = rect.top + rect.height / 2;
            const ereignis = (typ, cx, buttons) => this.pointer(typ, cx, y, buttons);
            this.canvas.dispatchEvent(ereignis('pointerdown', x, 1));
            const werte = [];
            for (let i = 0; i < anzahl; i++) {
              const start = performance.now();
              this.canvas.dispatchEvent(ereignis('pointermove', x + (i + 1) * 2, 1));
              werte.push(performance.now() - start);
            }
            this.canvas.dispatchEvent(ereignis('pointerup', x + anzahl * 2, 0));
            return werte;
          },
          messeZoom(anzahl) {
            this.globe._zuruecksetzen();
            const werte = [];
            for (let i = 0; i < anzahl; i++) {
              const start = performance.now();
              this.canvas.dispatchEvent(new WheelEvent('wheel', {
                bubbles: true,
                cancelable: true,
                deltaY: i % 2 ? 120 : -120,
              }));
              werte.push(performance.now() - start);
            }
            return werte;
          },
          async messeBildtakt(dauerMs) {
            this.globe.setActive(false);
            const zeiten = [];
            await new Promise(resolve => {
              const start = performance.now();
              const tick = (zeit) => {
                zeiten.push(zeit);
                if (performance.now() - start >= dauerMs) resolve();
                else requestAnimationFrame(tick);
              };
              requestAnimationFrame(tick);
            });
            return zeiten;
          },
          async messeEcht(art, dauerMs) {
            const g = this.globe;
            g.setActive(false);
            g._zuruecksetzen();
            const rect = this.canvas.getBoundingClientRect();
            const x0 = rect.left + rect.width / 2;
            const y0 = rect.top + rect.height / 2;
            const ereignis = (typ, cx, buttons) => this.pointer(typ, cx, y0, buttons);
            let gedrueckt = false;
            if (art === 'ziehen') {
              this.canvas.dispatchEvent(ereignis('pointerdown', x0, 1));
              gedrueckt = true;
            }
            window.__globeReal.frames = [];
            window.__globeReal.loaf = [];
            const start = performance.now();
            let frame = 0;
            g.setActive(true);
            await new Promise(resolve => {
              const tick = () => {
                const jetzt = performance.now();
                if (art === 'ziehen') {
                  this.canvas.dispatchEvent(ereignis('pointermove', x0 + ((frame % 40) + 1) * 2, 1));
                } else if (art === 'zoom' && frame % 2 === 0) {
                  this.canvas.dispatchEvent(new WheelEvent('wheel', {
                    bubbles: true,
                    cancelable: true,
                    deltaY: frame % 4 === 0 ? 120 : -120,
                  }));
                }
                frame += 1;
                if (jetzt - start >= dauerMs) {
                  if (gedrueckt) this.canvas.dispatchEvent(ereignis('pointerup', x0 + frame * 2, 0));
                  g.setActive(false);
                  setTimeout(resolve, 150);
                  return;
                }
                requestAnimationFrame(tick);
              };
              requestAnimationFrame(tick);
            });
            const frames = window.__globeReal.frames.slice();
            const zeiten = [...new Set(frames.map(f => f.zeit))].sort((a, b) => a - b);
            return {
              start,
              ende: performance.now(),
              zeiten,
              frames,
              loaf: window.__globeReal.loaf.slice(),
              loafUnterstuetzt: window.__globeReal.loafUnterstuetzt,
            };
          },
        };
      });

      const cdp = await context.newCDPSession(page);
      // Ein verworfener Vorlauf stabilisiert JIT und Canvas-Pipeline; erst der
      // zweite Lauf ist die Vergleichsbasis.
      await page.evaluate(() => window.__globeBench.messeKontrolle());
      const kontrolleVorher = await page.evaluate(() => window.__globeBench.messeKontrolle());
      const umgebungZeiten = await page.evaluate(
        (dauerMs) => window.__globeBench.messeBildtakt(dauerMs),
        800,
      );
      const umgebungMaxHz = bildrate([...new Set(umgebungZeiten)].sort((a, b) => a - b));
      const loafUnterstuetzt = await page.evaluate(
        () => Boolean(window.__globeReal && window.__globeReal.loafUnterstuetzt),
      );
      const ergebnisStart = ergebnisse.length;

      for (const cpuDrosselung of opts.cpuDrosselungen) {
        await cdp.send('Emulation.setCPUThrottlingRate', { rate: cpuDrosselung });
        await page.waitForTimeout(100);
        for (const anzahl of opts.groessen) {
        const graph = await page.evaluate(({ anzahl }) => {
          const d = window.__globeBench.datenFuer(anzahl);
          window.__globeBench.globe.setData(d.data);
          return d;
        }, { anzahl });

        const stand = await page.evaluate(() => {
          const canvas = document.getElementById('globeCanvas');
          const rect = canvas.getBoundingClientRect();
          return {
            dpr: window.devicePixelRatio || 1,
            dprCap: window.__globeBench.globe.maxDpr,
            canvasDpr: window.__globeBench.globe.dpr,
            cssBreite: rect.width,
            cssHoehe: rect.height,
            internBreite: canvas.width,
            internHoehe: canvas.height,
            land: window.__globeBench.land,
          };
        });
        pruefeCanvasUndDpr(stand, dpr, opts.dprCap, `${anzahl} Knoten bei ${breite}px`);

        const roh = await page.evaluate(({ wiederholungen, interaktionen }) => ({
          zeichnen: window.__globeBench.messeZeichnen(wiederholungen),
          ziehen: window.__globeBench.messeZiehen(interaktionen),
          zoom: window.__globeBench.messeZoom(interaktionen),
        }), {
          wiederholungen: opts.wiederholungen,
          interaktionen: opts.interaktionen,
        });

        const echtRoh = await page.evaluate(async ({ dauerMs }) => ({
          zeichnen: await window.__globeBench.messeEcht('zeichnen', dauerMs),
          ziehen: await window.__globeBench.messeEcht('ziehen', dauerMs),
          zoom: await window.__globeBench.messeEcht('zoom', dauerMs),
        }), { dauerMs: Math.round(opts.echtSekunden * 1000) });
        const echt = {};
        for (const art of ['zeichnen', 'ziehen', 'zoom']) {
          echt[art] = realStatistik(echtRoh[art]);
        }
        const slo = {};
        for (const hz of opts.zielHz) {
          slo[hz] = {
            zeichnen: sloBewertung(echt.zeichnen, hz, umgebungMaxHz),
            ziehen: sloBewertung(echt.ziehen, hz, umgebungMaxHz),
            zoom: sloBewertung(echt.zoom, hz, umgebungMaxHz),
          };
        }

        const ergebnis = {
          breite,
          hoehe,
          stage: { breite: stage.breite, hoehe: stage.hoehe },
          testdaten: true,
          dprAngefordert: dpr,
          dprCap: opts.dprCap,
          dpr: stand.dpr,
          dprCanvas: stand.canvasDpr,
          dprGeprueft: Math.abs(stand.dpr - dpr) <= 1e-9,
          canvasDprGeprueft: Math.abs(stand.canvasDpr - Math.min(opts.dprCap, stand.dpr)) <= 1e-9,
          canvas: {
            cssBreite: stand.cssBreite,
            cssHoehe: stand.cssHoehe,
            internBreite: stand.internBreite,
            internHoehe: stand.internHoehe,
            erwarteteInternBreite: Math.round(stand.cssBreite * Math.min(opts.dprCap, stand.dpr)),
            erwarteteInternHoehe: Math.round(stand.cssHoehe * Math.min(opts.dprCap, stand.dpr)),
          },
          graphKnoten: graph.knoten,
          knotenGesamt: graph.knotenGesamt,
          kanten: graph.kanten,
          land: stand.land,
          wiederholungen: opts.wiederholungen,
          interaktionen: opts.interaktionen,
          echtSekunden: opts.echtSekunden,
          cpuDrosselung,
          umgebungMaxHz: runde(umgebungMaxHz),
          loafUnterstuetzt,
          zeichnen: statistik(roh.zeichnen),
          ziehen: statistik(roh.ziehen),
          zoom: statistik(roh.zoom),
          real: echt,
          slo,
        };
        ergebnis.ueber8 = {
          zeichnen: ergebnis.zeichnen.p95 > 8,
          ziehen: ergebnis.ziehen.p95 > 8,
          zoom: ergebnis.zoom.p95 > 8,
        };
        ergebnisse.push(ergebnis);

        const marke = Object.values(ergebnis.ueber8).some(Boolean) ? ' *' : '';
        const sloKurz = opts.zielHz
          .map(hz => `${hz}Hz ${slo[hz].zeichnen.status}/${slo[hz].ziehen.status}/${slo[hz].zoom.status}`)
          .join(' · ');
        console.log(
          `[TESTDATEN] ${String(anzahl).padStart(4)} Knoten (${String(graph.knotenGesamt).padStart(4)} gesamt, `
          + `${String(graph.kanten).padStart(4)} Kanten) · dpr ${stand.dpr} (angefordert ${dpr}, Cap ${opts.dprCap}) · ${breite}px · CPU ${cpuDrosselung}x · Canvas ${stand.internBreite}x${stand.internHoehe}: `
          + `Zeichnen p95 ${ergebnis.zeichnen.p95} ms, `
          + `Ziehen p95 ${ergebnis.ziehen.p95} ms, `
          + `Zoom p95 ${ergebnis.zoom.p95} ms${marke}`,
        );
        console.log(
          `  real: Zeichnen ${echt.zeichnen.frameMs.p95} ms p95, Ziehen ${echt.ziehen.frameMs.p95} ms, `
          + `Zoom ${echt.zoom.frameMs.p95} ms; JS ${echt.zeichnen.jsProFrameMs.p95}/${echt.ziehen.jsProFrameMs.p95}/${echt.zoom.jsProFrameMs.p95} ms; `
          + `LoAF ${echt.zeichnen.loaf.anzahl}/${echt.ziehen.loaf.anzahl}/${echt.zoom.loaf.anzahl}; `
          + `SLO ${sloKurz}`,
        );
      }
      }

      // Die Kontrolllast läuft nach der Matrix wieder bei CPU 1x, damit die
      // Drift nicht die zuletzt eingestellte Drosselung misst.
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 });
      await page.waitForTimeout(150);
      await page.evaluate(() => window.__globeBench.messeKontrolle());
      const kontrolleNachher = await page.evaluate(() => window.__globeBench.messeKontrolle());
      const kontrolle = kontrolleAuswertung(
        kontrolleVorher,
        kontrolleNachher,
        opts.driftToleranzProzent,
      );
      const neueErgebnisse = ergebnisse.slice(ergebnisStart);
      const verhaeltnis = (wert) => kontrolle.mittelMs > 0
        ? runde(wert / kontrolle.mittelMs)
        : null;
      for (const e of neueErgebnisse) {
        e.kontrolle = kontrolle;
        e.referenzfaehig = kontrolle.gueltig;
        e.verhaeltnis = {
          synthetisch: {
            zeichnen: verhaeltnis(e.zeichnen.p95),
            ziehen: verhaeltnis(e.ziehen.p95),
            zoom: verhaeltnis(e.zoom.p95),
          },
          realFrame: {
            zeichnen: verhaeltnis(e.real.zeichnen.frameMs.p95),
            ziehen: verhaeltnis(e.real.ziehen.frameMs.p95),
            zoom: verhaeltnis(e.real.zoom.frameMs.p95),
          },
        };
      }
      kontrolleKontexte.push({
        breite,
        dpr,
        dprCap: opts.dprCap,
        ...kontrolle,
        roh: { vorher: kontrolleVorher, nachher: kontrolleNachher },
      });
      console.log(
        `Kontrolle ${breite}px / dpr ${dpr} / Cap ${opts.dprCap}: `
        + `p50 ${kontrolle.vorherMs} → ${kontrolle.nachherMs} ms, `
        + `Drift ${kontrolle.driftProzent > 0 ? '+' : ''}${kontrolle.driftProzent} % `
        + `(Toleranz ±${kontrolle.toleranzProzent} %) – ${kontrolle.gueltig ? 'referenzfähig' : 'NICHT referenzfähig'}`,
      );
      if (!kontrolle.gueltig) {
        console.log('  WARNUNG: Kontrolllast driftet; Rohwerte dieses Laufs nicht mit anderen Sessions vergleichen.');
      }

      await context.close();
    }
  }

  const grenzen = {};
  for (const feld of ['zeichnen', 'ziehen', 'zoom']) {
    grenzen[feld] = [];
    for (const breite of opts.breiten) {
      for (const dpr of opts.dprs) {
        for (const cpuDrosselung of opts.cpuDrosselungen) {
          grenzen[feld].push({
            breite,
            dpr,
            cpuDrosselung,
            dprGemessen: [...new Set(
              ergebnisse
                .filter(e => e.breite === breite && e.dprAngefordert === dpr && e.cpuDrosselung === cpuDrosselung)
                .map(e => e.dpr),
            )],
            ...robusteGrenze(
              ergebnisse,
              e => e.breite === breite && e.dprAngefordert === dpr && e.cpuDrosselung === cpuDrosselung,
              feld,
            ),
          });
        }
      }
    }
  }

  console.log('\n8-ms-Grenze (synthetische Diagnose; belastbar erst ab mindestens zwei aufeinanderfolgenden Grössen >8 ms, alle grösseren ebenfalls):');
  for (const feld of ['zeichnen', 'ziehen', 'zoom']) {
    console.log(`  ${feld}:`);
    for (const eintrag of grenzen[feld]) {
      let text;
      if (eintrag.status === 'belastbar') {
        text = eintrag.vonGraphKnoten === null
          ? `ab ${eintrag.bisGraphKnoten} Graphknoten (bestätigt bis ${eintrag.bestaetigtBisGraphKnoten})`
          : `zwischen ${eintrag.vonGraphKnoten} und ${eintrag.bisGraphKnoten} Graphknoten (bestätigt bis ${eintrag.bestaetigtBisGraphKnoten})`;
      } else if (eintrag.status === 'nicht_erreicht') {
        text = `bis ${eintrag.maxGraphKnoten} Graphknoten nicht erreicht`;
      } else {
        text = `nicht belastbar (p95 >8 bei ${eintrag.ueber8.join(', ')} Graphknoten; keine stabile Folge)`;
      }
      const roh = eintrag.werte.map(w => `${w.graphKnoten}→${w.p95}`).join(', ');
      console.log(`    ${eintrag.breite}px / dpr ${eintrag.dpr} / CPU ${eintrag.cpuDrosselung}x: ${text}; p95 ${roh}`);
    }
  }

  const sloZellen = ergebnisse.filter(e => e.cpuDrosselung === 1
    && e.dprAngefordert === 2
    && e.graphKnoten === 600
    && (e.breite === 390 || e.breite === 1100));
  const sloCaps = [...new Set(sloZellen.map(e => e.dprCap))];
  console.log(`\nReales Frame-SLO (CPU 1x = Abnahme, 600 Graphknoten, dpr 2 angefordert, Canvas-Cap ${sloCaps.length ? sloCaps.join('/') : opts.dprCap}):`);
  if (!sloZellen.length) {
    console.log('  keine SLO-Zelle gemessen (600 Graphknoten, dpr 2, 390/1100 px erforderlich)');
  }
  for (const e of sloZellen) {
    for (const hz of opts.zielHz) {
      const s = e.slo[hz];
      console.log(
        `  ${e.breite}px / ${e.graphKnoten} Knoten / Cap ${e.dprCap} / Canvas-dpr ${e.dprCanvas} / ${hz}Hz: `
        + `Zeichnen ${s.zeichnen.status}, Ziehen ${s.ziehen.status}, Zoom ${s.zoom.status}; `
        + `p95 Frame ${s.zeichnen.p95FrameMs}/${s.ziehen.p95FrameMs}/${s.zoom.p95FrameMs} ms, `
        + `verworfen ${s.zeichnen.verworfeneProzent}/${s.ziehen.verworfeneProzent}/${s.zoom.verworfeneProzent} %, `
        + `LoAF ${s.zeichnen.loafAnzahl}/${s.ziehen.loafAnzahl}/${s.zoom.loafAnzahl}`,
      );
    }
  }
  const abnahmeHz = opts.zielHz.includes(60) ? 60 : opts.zielHz[0];
  const abnahmeBestanden = sloZellen.length > 0 && sloZellen.every(e =>
    e.referenzfaehig
    && ['zeichnen', 'ziehen', 'zoom'].every(art => e.slo[abnahmeHz][art].status === 'bestanden'));
  const nichtReferenz = sloZellen.filter(e => !e.referenzfaehig).length;
  console.log(`  Abnahme ${abnahmeHz}Hz: ${abnahmeBestanden ? 'bestanden' : 'nicht bestanden'}`);
  if (nichtReferenz) {
    console.log(`  ${nichtReferenz} SLO-Zelle(n) wegen Kontrolldrift nicht abnahmefähig.`);
  }

  const jsZellen = ergebnisse.filter(e => e.cpuDrosselung === 1 && e.dprAngefordert === 2
    && (e.graphKnoten === 300 || e.graphKnoten === 600));
  if (jsZellen.length) {
    const namen = { zeichnen: 'Zeichnen', ziehen: 'Ziehen', zoom: 'Zoom' };
    console.log('\nJS-Zeit pro Frame vs. Rest (CPU 1x, dpr 2, Canvas-Cap; Rest = Frame-Abstand minus JS, enthält VSync-Warten und Rasterisierung):');
    for (const e of jsZellen) {
      const teile = Object.keys(namen).map(art => {
        const real = e.real[art];
        return `${namen[art]} JS ${real.jsProFrameMs.p95}, Rest ${real.restMs.p95} (Frame ${real.frameMs.p95}) ms`;
      });
      console.log(`  ${e.breite}px / ${e.graphKnoten} Knoten / Cap ${e.dprCap}: ${teile.join(' · ')}`);
    }
  }

  const vergleich = ergebnisse.filter(e => e.cpuDrosselung === 1 && e.dprAngefordert === 2);
  if (vergleich.length) {
    const namen = { zeichnen: 'Zeichnen', ziehen: 'Ziehen', zoom: 'Zoom' };
    console.log('\nSynthetisch vs. real (CPU 1x, dpr 2, Canvas-Cap): synthetischer p95 → realer Frame-p95 (Faktor):');
    for (const e of vergleich) {
      const teile = Object.keys(namen).map(art => {
        const realMs = e.real[art].frameMs.p95;
        const faktor = e[art].p95 > 0 ? `${runde(realMs / e[art].p95)}×` : 'n/a';
        return `${namen[art]} ${e[art].p95}→${realMs} ms (${faktor})`;
      });
      console.log(`  ${e.breite}px / ${e.graphKnoten} Knoten / Cap ${e.dprCap}: ${teile.join(', ')}`);
    }
  }

  const referenzfaehig = ergebnisse.length > 0 && ergebnisse.every(e => e.referenzfaehig);
  const ungueltigeKontrollen = kontrolleKontexte.filter(k => !k.gueltig);
  console.log(
    `\nKalibrierung: ${kontrolleKontexte.length - ungueltigeKontrollen.length}/${kontrolleKontexte.length} `
    + `Kontexte innerhalb ±${opts.driftToleranzProzent} % Drift.`,
  );
  if (ungueltigeKontrollen.length) {
    console.log('WARNUNG: mindestens ein Kontext ist nicht referenzfähig; Rohwerte nicht sessionsübergreifend vergleichen.');
    if (opts.streng) process.exitCode = 1;
  }

  if (opts.ergebnis) {
    mkdirSync(dirname(opts.ergebnis), { recursive: true });
    writeFileSync(opts.ergebnis, JSON.stringify({
      meta: {
        schwellenregel: 'Belastbar erst ab mindestens zwei aufeinanderfolgenden gemessenen Graphgrössen >8 ms; alle grösseren ebenfalls >8. Einzelne p95-Ausreisser gelten nicht als Grenze.',
        zeit: new Date().toISOString(),
        url: opts.url,
        browser: version,
        headless: true,
        breiten: opts.breiten,
        dprs: opts.dprs,
        dprCap: opts.dprCap,
        dprGemessen: [...new Set(ergebnisse.map(e => e.dpr))],
        dprCanvasGemessen: [...new Set(ergebnisse.map(e => e.dprCanvas))],
        dprGeprueft: ergebnisse.every(e => e.dprGeprueft),
        canvasDprGeprueft: ergebnisse.every(e => e.canvasDprGeprueft),
        groessen: opts.groessen,
        wiederholungen: opts.wiederholungen,
        interaktionen: opts.interaktionen,
        echtSekunden: opts.echtSekunden,
        cpuDrosselungen: opts.cpuDrosselungen,
        umgebungMaxHz: [...new Set(ergebnisse.map(e => e.umgebungMaxHz))],
        loafUnterstuetzt: ergebnisse.length > 0 && ergebnisse.every(e => e.loafUnterstuetzt),
        testdaten: true,
        datenquelle: 'synthetisch+real',
        minBestaetigungen: MIN_BESTAETIGUNGEN,
        slo: {
          version: 2,
          datei: 'docs/PERFORMANCE-SLO.md',
          zielHz: opts.zielHz,
          referenzGraphKnoten: 600,
          referenzDpr: 2,
          referenzBreiten: [390, 1100],
          abnahmeCpuDrosselung: 1,
          abnahmeHz: 60,
          kriterien: 'p95 Frame <= Budget, p99 <= 2x Budget, verworfene Frames <= 5 %, LoAF > 50 ms = 0',
          toleranzMs: SLO_TOLERANZ_MS,
        },
        kontrolle: {
          methode: 'Feste, rendererunabhängige 2D-Kontrolllast (540 Halos, 600 Rauten, 120 Linien) auf 712x1040; p50 aus 21 Läufen nach 8 Aufwärmläufen; vor und nach jeder Breite/dpr-Matrix bei CPU 1x.',
          toleranzProzent: opts.driftToleranzProzent,
          vergleichswert: 'Messwert / Kontroll-p50 (dimensionslos); Rohwerte nur bei referenzfähigem Lauf vergleichen.',
          gueltig: referenzfaehig,
          kontexte: kontrolleKontexte,
        },
        hinweis: 'TESTDATEN: synthetische Daten; reale Frame-Zeiten, verworfene Frames und LoAF ohne echte GPU-/Display-Hardware.',
      },
      grenzen,
      ergebnisse,
    }, null, 2));
  }
} catch (fehler) {
  console.error(`FEHLER: ${fehler.message}`);
  process.exitCode = 1;
} finally {
  if (browser) await browser.close();
}
