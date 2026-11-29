#!/usr/bin/env node
/**
 * Regressionstest für die Robustheitsfälle und die Quellenkennzeichnung der
 * 2D-Weltkugel:
 *
 *   - Eine Bühne schmaler als 320 px behält ihre echte CSS-Breite; die
 *     interne Canvas-Breite wird nicht mehr auf 320 px aufgeblasen.
 *   - Der Produktiv-Cap 1,0 begrenzt auch bei dpr 2 die Canvas-Auflösung.
 *   - slerp() bleibt bei exakt gegenüberliegenden Punkten endlich und
 *     normalisiert; die klassische sin(w)-Division würde dort durch fast
 *     null teilen.
 *   - Quellen-Links werden nur für http(s) gerendert; javascript:- und
 *     data:-URLs erzeugen keinen anklickbaren Link.
 *   - Kanäle ohne Feed zeigen «kein Feed konfiguriert» statt einer 0.
 *
 * Der Test braucht nur die statische Oberfläche und die Seed-Datenbank.
 *
 * Aufruf:
 *   node scripts/pruefe-globe-robustheit.mjs [--url http://127.0.0.1:3000] [--ergebnis DATEI]
 */

import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { chromium } from 'playwright';

const opts = {
  url: 'http://127.0.0.1:3000',
  ergebnis: null,
};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--url') opts.url = argv[++i];
  else if (argv[i] === '--ergebnis') opts.ergebnis = argv[++i];
  else if (argv[i] === '--hilfe' || argv[i] === '-h') {
    console.log('Aufruf: node scripts/pruefe-globe-robustheit.mjs [--url URL] [--ergebnis DATEI]');
    process.exit(0);
  } else {
    console.error(`Unbekannte Option: ${argv[i]}`);
    process.exit(2);
  }
}
opts.url = opts.url.replace(/\/$/, '');

let pruefungen = 0;
function pruefe(bedingung, meldung) {
  pruefungen += 1;
  if (!bedingung) throw new Error(meldung);
  console.log(`OK: ${meldung}`);
}

function einheitsvektoren(werte) {
  return werte.every(p => p.every(Number.isFinite)
    && Math.abs(Math.hypot(...p) - 1) < 1e-9);
}

let browser;
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({
    viewport: { width: 1280, height: 900 },
    deviceScaleFactor: 2,
  });
  await page.goto(`${opts.url}/?pruefung=globe-robustheit#/overview`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#globeDetail', { state: 'attached' });

  const stand = await page.evaluate(async () => {
    const stage = document.createElement('div');
    stage.style.cssText = 'position:absolute;left:-10000px;top:0;width:280px;height:280px;';
    stage.innerHTML = '<canvas id="globeCanvas" style="width:100%;height:100%;display:block"></canvas>';
    document.body.appendChild(stage);

    const mod = await import('/static/globe2d.js?pruefung=globe-robustheit');
    const globe = new mod.IntelligenceGlobe(stage);
    const canvas = stage.querySelector('#globeCanvas');
    const dpr = globe.dpr;

    const a = [1, 0, 0];
    const slerpPunkte = b => [0.25, 0.5, 0.75].map(t => mod.slerp(a, b, t));
    const slerp = {
      gegenpol: slerpPunkte([-1, 0, 0]),
      fastGegenpol: slerpPunkte([-1, 1e-8, 0]),
      normal: [mod.slerp(a, [0, 1, 0], 0.5)],
    };

    const detail = document.getElementById('globeDetail');
    const linkFuer = url => {
      globe._detail({ id: 'test-quelle', title: 'Quelle', url });
      return detail.querySelector('a.gd-link');
    };
    const javascriptLink = linkFuer('javascript:alert(1)');
    const dataLink = linkFuer('data:text/html,<b>x</b>');
    const sichererLink = linkFuer('https://example.test/quelle');

    const quellenTest = [
      { id: 'science', name: 'Scientific Research', count: 0, color: '#9fb7ff', feed_configured: false },
      { id: 'news', name: 'News Intelligence', count: 2, color: '#6fd9ff', feed_configured: true },
    ];
    globe.setData({
      sources: quellenTest,
      departments: [], nodes: [], edges: [], counts: {},
      activity: { label: 'TEST' }, window: { label: '24 h' },
      generated_at: '2026-11-29T12:00:00+00:00',
    });
    const scienceRail = document.querySelector('#globeSources [data-node="source:science"]');
    const newsRail = document.querySelector('#globeSources [data-node="source:news"]');
    const quellen = {
      scienceLabel: scienceRail?.querySelector('.globe-rail-name small')?.textContent || '',
      scienceCount: scienceRail?.querySelector('.globe-rail-count')?.textContent.trim() || '',
      newsLabel: newsRail?.querySelector('.globe-rail-name small')?.textContent || '',
      newsCount: newsRail?.querySelector('.globe-rail-count')?.textContent.trim() || '',
    };

    const ergebnis = {
      canvas: {
        cssBreite: canvas.getBoundingClientRect().width,
        cssHoehe: canvas.getBoundingClientRect().height,
        windowDpr: window.devicePixelRatio,
        canvasDpr: dpr,
        maxDpr: globe.maxDpr,
        internBreite: canvas.width / dpr,
        internHoehe: canvas.height / dpr,
      },
      slerp,
      quellen,
      url: {
        javascriptLink: Boolean(javascriptLink),
        dataLink: Boolean(dataLink),
        sichererHref: sichererLink ? sichererLink.getAttribute('href') : null,
      },
    };
    stage.remove();
    return ergebnis;
  });

  pruefe(stand.canvas.cssBreite > 0 && stand.canvas.cssHoehe > 0,
    'Die Testbühne hat eine messbare CSS-Grösse.');
  pruefe(
    Math.abs(stand.canvas.internBreite - stand.canvas.cssBreite) <= 1
      && Math.abs(stand.canvas.internHoehe - stand.canvas.cssHoehe) <= 1,
    `Canvas-Innenmass ${stand.canvas.internBreite}x${stand.canvas.internHoehe} folgt der CSS-Grösse ${stand.canvas.cssBreite}x${stand.canvas.cssHoehe} unter 320 px.`,
  );
  pruefe(
    stand.canvas.windowDpr === 2
      && stand.canvas.maxDpr === 1
      && stand.canvas.canvasDpr === 1,
    `Produktiv-Cap 1,0 rendert bei window.dpr ${stand.canvas.windowDpr} mit Canvas-dpr ${stand.canvas.canvasDpr}.`,
  );
  pruefe(einheitsvektoren(stand.slerp.gegenpol),
    'slerp() bleibt bei gegenüberliegenden Punkten endlich und normalisiert.');
  pruefe(einheitsvektoren(stand.slerp.fastGegenpol),
    'slerp() bleibt auch bei fast gegenüberliegenden Punkten endlich und normalisiert.');
  pruefe(einheitsvektoren(stand.slerp.normal),
    'slerp() bleibt auch im Normalfall normalisiert.');
  pruefe(!stand.url.javascriptLink && !stand.url.dataLink,
    'Die Detailansicht rendert für javascript:- und data:-URLs keinen Quellen-Link.');
  pruefe(
    stand.url.sichererHref === 'https://example.test/quelle',
    'Die Detailansicht rendert für https:-URLs den Quellen-Link.',
  );
  pruefe(stand.quellen.scienceLabel === 'kein Feed konfiguriert',
    `Quelle ohne Feed nennt «${stand.quellen.scienceLabel}» statt «kein Feed konfiguriert».`);
  pruefe(stand.quellen.scienceCount === '–',
    `Quelle ohne Feed zeigt «${stand.quellen.scienceCount}» statt «–».`);
  pruefe(stand.quellen.newsLabel === '', 'Quelle mit Feed erhält keinen Ohne-Feed-Hinweis.');
  pruefe(stand.quellen.newsCount === '2',
    `Quelle mit Feed zeigt «${stand.quellen.newsCount}» statt «2».`);

  if (opts.ergebnis) {
    mkdirSync(dirname(opts.ergebnis), { recursive: true });
    writeFileSync(opts.ergebnis, JSON.stringify({ ok: true, pruefungen, ...stand }, null, 2));
  }
  console.log(`\n${pruefungen} Prüfungen bestanden.`);
} catch (fehler) {
  console.error(`FEHLER: ${fehler.message}`);
  process.exitCode = 1;
} finally {
  if (browser) await browser.close();
}
