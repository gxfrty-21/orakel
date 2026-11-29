#!/usr/bin/env node
/**
 * Misst die Frame-Zeiten der 2D-Weltkugel bei mehreren Viewportbreiten.
 *
 * Gemessen werden pro Breite:
 *   - die rAF-Taktzeit (Abstand eindeutiger Frame-Zeitstempel),
 *   - die Dauer der rAF-Callbacks (Zeichenaufwand inklusive Browser-Overhead).
 *
 * Die Werte sind eine lokale Vergleichsbasis, keine Aussage über andere
 * Geräte oder Browser. Der Test verwendet dieselbe Seed-Oberfläche wie die
 * übrigen Browserprüfungen.
 *
 * Aufruf:
 *   node scripts/messe-globe-frames.mjs [--url http://127.0.0.1:3000] [--breiten 390,1100] [--sekunden 3] [--ergebnis DATEI]
 */

import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { chromium } from 'playwright';

const opts = {
  url: 'http://127.0.0.1:3000',
  breiten: [390, 1100],
  sekunden: 3,
  ergebnis: null,
};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--url') opts.url = argv[++i];
  else if (argv[i] === '--breiten') opts.breiten = argv[++i].split(',').map(Number);
  else if (argv[i] === '--sekunden') opts.sekunden = Number(argv[++i]);
  else if (argv[i] === '--ergebnis') opts.ergebnis = argv[++i];
  else if (argv[i] === '--hilfe' || argv[i] === '-h') {
    console.log('Aufruf: node scripts/messe-globe-frames.mjs [--url URL] [--breiten 390,1100] [--sekunden 3] [--ergebnis DATEI]');
    process.exit(0);
  } else {
    console.error(`Unbekannte Option: ${argv[i]}`);
    process.exit(2);
  }
}
opts.url = opts.url.replace(/\/$/, '');
if (opts.breiten.some(b => !Number.isFinite(b) || b < 240)) {
  console.error('Die Breiten müssen Zahlen ab 240 sein.');
  process.exit(2);
}
if (!Number.isFinite(opts.sekunden) || opts.sekunden < 1) {
  console.error('Die Messdauer muss mindestens eine Sekunde betragen.');
  process.exit(2);
}

function quantil(werte, p) {
  if (!werte.length) return 0;
  const sortiert = [...werte].sort((a, b) => a - b);
  return sortiert[Math.min(sortiert.length - 1, Math.ceil(sortiert.length * p) - 1)];
}

function runde(wert) {
  return Math.round(wert * 100) / 100;
}

const ergebnisse = [];
let browser;
try {
  browser = await chromium.launch({
    headless: true,
    args: ['--disable-background-timer-throttling'],
  });

  for (const breite of opts.breiten) {
    const hoehe = breite < 600 ? 844 : 800;
    const context = await browser.newContext({
      viewport: { width: breite, height: hoehe },
      deviceScaleFactor: 1,
      reducedMotion: 'no-preference',
    });
    const page = await context.newPage();
    await page.addInitScript(() => {
      const original = window.requestAnimationFrame;
      window.__globeFrameLog = [];
      window.requestAnimationFrame = function (callback) {
        return original.call(window, (zeit) => {
          const start = performance.now();
          try {
            callback(zeit);
          } finally {
            window.__globeFrameLog.push({ zeit, dauer: performance.now() - start });
          }
        });
      };
    });

    await page.goto(`${opts.url}/?messung=globe-frames#/globe`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => {
      const ansicht = document.getElementById('v-globe');
      const canvas = document.getElementById('globeCanvas');
      const knoten = document.getElementById('globeNodeCount');
      return ansicht && !ansicht.hidden && canvas && canvas.width > 1
        && knoten && /^\d+$/.test(knoten.textContent.trim());
    }, null, { timeout: 15000 });
    await page.waitForTimeout(1500);
    const canvasStand = await page.evaluate(() => {
      const canvas = document.getElementById('globeCanvas');
      const stage = document.getElementById('globeStage');
      const c = canvas.getBoundingClientRect();
      const s = stage.getBoundingClientRect();
      return {
        stageBreite: s.width,
        stageHoehe: s.height,
        canvasBreite: c.width,
        canvasHoehe: c.height,
        canvasInternBreite: canvas.width,
        canvasInternHoehe: canvas.height,
        dpr: window.devicePixelRatio || 1,
        knoten: document.getElementById('globeNodeCount').textContent.trim(),
        kanten: document.getElementById('globeEdgeCount').textContent.trim(),
      };
    });

    await page.evaluate(() => { window.__globeFrameLog = []; });
    await page.waitForTimeout(opts.sekunden * 1000);
    const log = await page.evaluate(() => window.__globeFrameLog.slice());

    const zeiten = [...new Set(log.map(e => e.zeit))].sort((a, b) => a - b);
    const intervalle = zeiten.slice(1).map((zeit, i) => zeit - zeiten[i]);
    const dauern = log.map(e => e.dauer);
    const fps = zeiten.length > 1 ? (zeiten.length - 1) * 1000 / (zeiten.at(-1) - zeiten[0]) : 0;
    const ergebnis = {
      breite,
      hoehe,
      canvas: canvasStand,
      dauerSekunden: opts.sekunden,
      bilder: zeiten.length,
      callbacks: log.length,
      fps: runde(fps),
      frameMs: {
        mittel: runde(intervalle.reduce((a, b) => a + b, 0) / Math.max(1, intervalle.length)),
        median: runde(quantil(intervalle, 0.5)),
        p95: runde(quantil(intervalle, 0.95)),
      },
      zeichenMs: {
        mittel: runde(dauern.reduce((a, b) => a + b, 0) / Math.max(1, dauern.length)),
        median: runde(quantil(dauern, 0.5)),
        p95: runde(quantil(dauern, 0.95)),
      },
    };
    ergebnisse.push(ergebnis);
    console.log(
      `${breite}x${hoehe}: Canvas ${canvasStand.canvasBreite}x${canvasStand.canvasHoehe} px ` +
      `(Bühne ${canvasStand.stageBreite}x${canvasStand.stageHoehe}, ${canvasStand.knoten} Knoten) · ` +
      `${ergebnis.fps} fps, Frame median ${ergebnis.frameMs.median} ms ` +
      `(p95 ${ergebnis.frameMs.p95} ms), Zeichnen median ${ergebnis.zeichenMs.median} ms ` +
      `(p95 ${ergebnis.zeichenMs.p95} ms), ${ergebnis.bilder} Bilder`,
    );
    await context.close();
  }

  if (opts.ergebnis) {
    mkdirSync(dirname(opts.ergebnis), { recursive: true });
    writeFileSync(opts.ergebnis, JSON.stringify({ ergebnisse }, null, 2));
  }
} catch (fehler) {
  console.error(`FEHLER: ${fehler.message}`);
  process.exitCode = 1;
} finally {
  if (browser) await browser.close();
}
