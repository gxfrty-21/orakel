#!/usr/bin/env node
/**
 * Regressionstest für die drei Robustheitsfälle der 2D-Weltkugel:
 *
 *   - Eine Bühne schmaler als 320 px behält ihre echte CSS-Breite; die
 *     interne Canvas-Breite wird nicht mehr auf 320 px aufgeblasen.
 *   - slerp() bleibt bei exakt gegenüberliegenden Punkten endlich und
 *     normalisiert; die klassische sin(w)-Division würde dort durch fast
 *     null teilen.
 *   - Quellen-Links werden nur für http(s) gerendert; javascript:- und
 *     data:-URLs erzeugen keinen anklickbaren Link.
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

let browser;
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await page.goto(`${opts.url}/?pruefung=globe-robustheit#/overview`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#globeDetail', { state: 'attached' });

  const stand = await page.evaluate(async () => {
    const stage = document.createElement('div');
    stage.style.cssText = 'position:absolute;left:-10000px;top:0;width:280px;height:320px;';
    stage.innerHTML = '<canvas id="globeCanvas" style="width:100%;height:100%;display:block"></canvas>';
    document.body.appendChild(stage);

    const mod = await import('/static/globe2d.js?pruefung=globe-robustheit');
    const globe = new mod.IntelligenceGlobe(stage);
    const canvas = stage.querySelector('#globeCanvas');
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const cssBreite = canvas.getBoundingClientRect().width;
    const internBreite = canvas.width / dpr;

    const a = [1, 0, 0];
    const b = [-1, 0, 0];
    const slerpWerte = [0.25, 0.5, 0.75].map(t => mod.slerp(a, b, t));
    const slerpLaengen = slerpWerte.map(p => Math.hypot(...p));
    const fastGegenüber = [-1, 1e-8, 0];
    const slerpFastWerte = [0.25, 0.5, 0.75].map(t => mod.slerp(a, fastGegenüber, t));
    const slerpFastLaengen = slerpFastWerte.map(p => Math.hypot(...p));
    const normal = mod.slerp([1, 0, 0], [0, 1, 0], 0.5);

    const detail = document.getElementById('globeDetail');
    globe._detail({ id: 'test-unsicher', title: 'Unsichere Quelle', url: 'javascript:alert(1)' });
    const unsichererLink = detail.querySelector('a.gd-link');
    globe._detail({ id: 'test-sicher', title: 'Sichere Quelle', url: 'https://example.test/quelle' });
    const sichererLink = detail.querySelector('a.gd-link');

    const ergebnis = {
      canvas: {
        cssBreite,
        internBreite,
      },
      slerp: {
        werte: slerpWerte,
        laengen: slerpLaengen,
        fastWerte: slerpFastWerte,
        fastLaengen: slerpFastLaengen,
        normalLaenge: Math.hypot(...normal),
      },
      url: {
        unsichererLink: Boolean(unsichererLink),
        sichererHref: sichererLink ? sichererLink.getAttribute('href') : null,
        javascript: mod.sichereUrl('javascript:alert(1)'),
        data: mod.sichereUrl('data:text/html,<b>x</b>'),
        https: mod.sichereUrl('https://example.test/quelle'),
      },
    };
    stage.remove();
    return ergebnis;
  });

  pruefe(stand.canvas.cssBreite > 0, 'Die Testbühne hat eine messbare CSS-Breite.');
  pruefe(
    Math.abs(stand.canvas.internBreite - stand.canvas.cssBreite) <= 1,
    `Canvas-Innenbreite ${stand.canvas.internBreite} folgt der CSS-Breite ${stand.canvas.cssBreite} unter 320 px.`,
  );
  pruefe(
    stand.slerp.werte.every(p => p.every(Number.isFinite)),
    'slerp() liefert bei gegenüberliegenden Punkten nur endliche Werte.',
  );
  pruefe(
    stand.slerp.laengen.every(l => Math.abs(l - 1) < 1e-9),
    `slerp() bleibt bei gegenüberliegenden Punkten normalisiert (Längen ${stand.slerp.laengen.join(', ')}).`,
  );
  pruefe(
    stand.slerp.fastWerte.every(p => p.every(Number.isFinite))
      && stand.slerp.fastLaengen.every(l => Math.abs(l - 1) < 1e-9),
    'slerp() bleibt auch bei fast gegenüberliegenden Punkten endlich und normalisiert.',
  );
  pruefe(
    Math.abs(stand.slerp.normalLaenge - 1) < 1e-9,
    'slerp() bleibt auch im Normalfall normalisiert.',
  );
  pruefe(stand.url.javascript === null, 'sichereUrl() lehnt javascript:-URLs ab.');
  pruefe(stand.url.data === null, 'sichereUrl() lehnt data:-URLs ab.');
  pruefe(stand.url.https === 'https://example.test/quelle', 'sichereUrl() lässt https:-URLs unverändert.');
  pruefe(!stand.url.unsichererLink, 'Die Detailansicht rendert für javascript:-URLs keinen Quellen-Link.');
  pruefe(
    stand.url.sichererHref === 'https://example.test/quelle',
    'Die Detailansicht rendert für https:-URLs den Quellen-Link.',
  );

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
