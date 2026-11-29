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
 * docs/PERFORMANCE-SLO.md; nur die realen Frame-Zeiten bewerten es.
 *
 * Aufruf:
 *   node scripts/messe-globe-synthetisch.mjs [--url http://127.0.0.1:3000]
 *     [--breiten 390,1100] [--dprs 1,2] [--groessen 14,50,100,200,400,800]
 *     [--wiederholungen 80] [--interaktionen 50] [--echt-sekunden 1.5]
 *     [--cpu-drosselungen 1,4] [--ziel-hz 60,120] [--ergebnis DATEI]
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
  else if (argv[i] === '--ergebnis') opts.ergebnis = argv[++i];
  else if (argv[i] === '--hilfe' || argv[i] === '-h') {
    console.log('Aufruf: node scripts/messe-globe-synthetisch.mjs [--url URL] [--breiten 390,1100] [--dprs 1,2] [--groessen 14,50,100,200,400,800] [--wiederholungen 80] [--interaktionen 50] [--echt-sekunden 1.5] [--cpu-drosselungen 1,4] [--ziel-hz 60,120] [--ergebnis DATEI]');
    console.log('Die Grössen werden numerisch sortiert. Die 8-ms-Grenze gilt erst ab mindestens zwei aufeinanderfolgenden Grössen >8 ms, alle grösseren ebenfalls >8.');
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

function istReferenzzelle(ergebnis) {
  return ergebnis.cpuDrosselung === 1
    && ergebnis.dprAngefordert === 2
    && ergebnis.graphKnoten === 600
    && (ergebnis.breite === 390 || ergebnis.breite === 1100);
}

function pruefeCanvasUndDpr(stand, angefordert, zelle) {
  const dprAbweichung = Math.abs(stand.dpr - angefordert);
  if (dprAbweichung > 1e-9) {
    throw new Error(
      `${zelle}: window.devicePixelRatio ist ${stand.dpr}, angefordert war ${angefordert}.`,
    );
  }
  const canvasDpr = Math.min(2, stand.dpr);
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

      await page.evaluate(({ stageBreite, stageHoehe }) => {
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
            <span id="globeDeptTotal"></span>
            <span id="globeActivity"></span>
            <span id="globeActivityDetail"></span>
            <span id="globeNodeCount"></span>
            <span id="globeEdgeCount"></span>
            <span id="globeSourceCountTop"></span>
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
      }, { stageBreite: stage.breite, stageHoehe: stage.hoehe });

      await page.evaluate(async () => {
        const mod = await import('/static/globe2d.js?messung=globe-synthetisch');
        const globe = new mod.IntelligenceGlobe(document.getElementById('globeStage'));
        globe.setActive(false);

        window.__globeBench = {
          globe,
          canvas: document.getElementById('globeCanvas'),
          datenFuer(anzahl) {
            const farben = ['#38e8ff', '#e8c46a', '#ff63b0', '#8ffcff', '#c58cff'];
            const quellen = Array.from({ length: 6 }, (_, i) => ({
              id: `q${i}`,
              name: `TESTDATEN · Quelle ${i + 1}`,
              color: farben[i % farben.length],
              count: i % 3,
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
      const umgebungZeiten = await page.evaluate(
        (dauerMs) => window.__globeBench.messeBildtakt(dauerMs),
        800,
      );
      const umgebungMaxHz = bildrate([...new Set(umgebungZeiten)].sort((a, b) => a - b));
      const loafUnterstuetzt = await page.evaluate(
        () => Boolean(window.__globeReal && window.__globeReal.loafUnterstuetzt),
      );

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
            cssBreite: rect.width,
            cssHoehe: rect.height,
            internBreite: canvas.width,
            internHoehe: canvas.height,
          };
        });
        pruefeCanvasUndDpr(stand, dpr, `${anzahl} Knoten bei ${breite}px`);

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
          dpr: stand.dpr,
          dprGeprueft: Math.abs(stand.dpr - dpr) <= 1e-9,
          canvas: {
            cssBreite: stand.cssBreite,
            cssHoehe: stand.cssHoehe,
            internBreite: stand.internBreite,
            internHoehe: stand.internHoehe,
            erwarteteInternBreite: Math.round(stand.cssBreite * Math.min(2, stand.dpr)),
            erwarteteInternHoehe: Math.round(stand.cssHoehe * Math.min(2, stand.dpr)),
          },
          graphKnoten: graph.knoten,
          knotenGesamt: graph.knotenGesamt,
          kanten: graph.kanten,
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
        ergebnis.referenz = istReferenzzelle(ergebnis);
        ergebnisse.push(ergebnis);

        const marke = Object.values(ergebnis.ueber8).some(Boolean) ? ' *' : '';
        const sloKurz = opts.zielHz
          .map(hz => `${hz}Hz ${slo[hz].zeichnen.status}/${slo[hz].ziehen.status}/${slo[hz].zoom.status}`)
          .join(' · ');
        console.log(
          `[TESTDATEN] ${String(anzahl).padStart(4)} Knoten (${String(graph.knotenGesamt).padStart(4)} gesamt, `
          + `${String(graph.kanten).padStart(4)} Kanten) · dpr ${stand.dpr} (angefordert ${dpr}) · ${breite}px · CPU ${cpuDrosselung}x · Canvas ${stand.internBreite}x${stand.internHoehe}: `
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

  const referenz = ergebnisse.filter(e => e.cpuDrosselung === 1 && e.referenz);
  console.log('\nReales Frame-SLO (CPU 1x = Abnahme, Referenz 600 Graphknoten, dpr 2):');
  if (!referenz.length) {
    console.log('  keine Referenzzelle gemessen (600 Graphknoten, dpr 2, 390/1100 px erforderlich)');
  }
  for (const e of referenz) {
    for (const hz of opts.zielHz) {
      const s = e.slo[hz];
      console.log(
        `  ${e.breite}px / ${e.graphKnoten} Knoten / ${hz}Hz: `
        + `Zeichnen ${s.zeichnen.status}, Ziehen ${s.ziehen.status}, Zoom ${s.zoom.status}; `
        + `p95 Frame ${s.zeichnen.p95FrameMs}/${s.ziehen.p95FrameMs}/${s.zoom.p95FrameMs} ms, `
        + `verworfen ${s.zeichnen.verworfeneProzent}/${s.ziehen.verworfeneProzent}/${s.zoom.verworfeneProzent} %, `
        + `LoAF ${s.zeichnen.loafAnzahl}/${s.ziehen.loafAnzahl}/${s.zoom.loafAnzahl}`,
      );
    }
  }
  const abnahmeHz = opts.zielHz.includes(60) ? 60 : opts.zielHz[0];
  const abnahmeBestanden = referenz.length > 0 && referenz.every(e =>
    ['zeichnen', 'ziehen', 'zoom'].every(art => e.slo[abnahmeHz][art].status === 'bestanden'));
  console.log(`  Abnahme ${abnahmeHz}Hz: ${abnahmeBestanden ? 'bestanden' : 'nicht bestanden'}`);

  const jsZellen = ergebnisse.filter(e => e.cpuDrosselung === 1 && e.dprAngefordert === 2
    && (e.graphKnoten === 300 || e.graphKnoten === 600));
  if (jsZellen.length) {
    const namen = { zeichnen: 'Zeichnen', ziehen: 'Ziehen', zoom: 'Zoom' };
    console.log('\nJS-Zeit pro Frame vs. Rest (CPU 1x, dpr 2; Rest = Frame-Abstand minus JS, enthält VSync-Warten und Rasterisierung):');
    for (const e of jsZellen) {
      const teile = Object.keys(namen).map(art => {
        const real = e.real[art];
        return `${namen[art]} JS ${real.jsProFrameMs.p95}, Rest ${real.restMs.p95} (Frame ${real.frameMs.p95}) ms`;
      });
      console.log(`  ${e.breite}px / ${e.graphKnoten} Knoten: ${teile.join(' · ')}`);
    }
  }

  const vergleich = ergebnisse.filter(e => e.cpuDrosselung === 1 && e.dprAngefordert === 2);
  if (vergleich.length) {
    const namen = { zeichnen: 'Zeichnen', ziehen: 'Ziehen', zoom: 'Zoom' };
    console.log('\nSynthetisch vs. real (CPU 1x, dpr 2): synthetischer p95 → realer Frame-p95 (Faktor):');
    for (const e of vergleich) {
      const teile = Object.keys(namen).map(art => {
        const realMs = e.real[art].frameMs.p95;
        const faktor = e[art].p95 > 0 ? `${runde(realMs / e[art].p95)}×` : 'n/a';
        return `${namen[art]} ${e[art].p95}→${realMs} ms (${faktor})`;
      });
      console.log(`  ${e.breite}px / ${e.graphKnoten} Knoten: ${teile.join(', ')}`);
    }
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
        dprGemessen: [...new Set(ergebnisse.map(e => e.dpr))],
        dprGeprueft: ergebnisse.every(e => e.dprGeprueft),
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
          version: 1,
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
