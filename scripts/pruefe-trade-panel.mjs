#!/usr/bin/env node
/**
 * Browser-Test für Trade-Marker, Heatmap und die HUD/Comms-Grenze.
 *
 * Der Lauf prüft drei echte Datenstände gegen drei laufende Dashboards:
 *   - leer: Seed-Kopie ohne Positionen; die Tabelle darf keine Zeile zeigen
 *     und muss den ehrlichen Leerzustand nennen.
 *   - nur Backtest: Seed-Kopie mit genau einem geschlossenen Backtest-Trade
 *     und ohne Positionen; der Trade-Marker darf daraus weder Zahl noch
 *     Chart, Kürzel oder Liste rendern.
 *   - belegt: Seed-Kopie mit zwei Paper-Positionen und 134 Backtest-Trades
 *     aus ``scripts/seed_trade_panel.py``; die Tabelle wird mit
 *     ``/api/report`` -> ``cockpit.positionen`` verglichen, der Marker zeigt
 *     aber nur das Paper-Konto.
 *
 * Zusätzlich prüft der Test das Paper-Konto mit gestubtem Kontostand und
 * letztem Takt sowie, dass keine Backtest-Zahlen mehr im Panel stehen.
 *
 * Die Trade-Marker liegen in der Strategien-Ansicht (``#/strat``), die
 * Trefferquoten-Heatmap und die Backtest-P&L in Research (``#/research``).
 * Der Grenzlauf prüft bei 1099 px, dass HUD und Comms im Raumschiff
 * ausgeblendet sind, während die Trade-Tabelle in Strategien sichtbar bleibt.
 * Bei 1100 px müssen HUD und Comms sichtbar sein und die sechs
 * Tabellenspalten ohne Überlappung und horizontalen Überlauf passen. Das HUD
 * trägt Crew-, Aufgaben- und Loop-Zahlen, keine P&L; die P&L-Karte steht in
 * Research mit letztem Lauf, Gesamtsumme und kumuliertem Verlauf.
 *
 * Aufruf:
 *   node scripts/pruefe-trade-panel.mjs \
 *     --url-leer http://127.0.0.1:3400 \
 *     --url-chart http://127.0.0.1:3402 \
 *     --url-positionen http://127.0.0.1:3401 \
 *     --ergebnis artifacts/trade-panel/ergebnis.json
 */

import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { chromium } from 'playwright';

const opts = {
  urlLeer: 'http://127.0.0.1:3400',
  urlChart: 'http://127.0.0.1:3402',
  urlPositionen: 'http://127.0.0.1:3401',
  ergebnis: null,
};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--url-leer') opts.urlLeer = argv[++i];
  else if (argv[i] === '--url-chart') opts.urlChart = argv[++i];
  else if (argv[i] === '--url-positionen') opts.urlPositionen = argv[++i];
  else if (argv[i] === '--ergebnis') opts.ergebnis = argv[++i];
  else if (argv[i] === '--hilfe' || argv[i] === '-h') {
    console.log('Aufruf: node scripts/pruefe-trade-panel.mjs [--url-leer URL] [--url-chart URL] [--url-positionen URL] [--ergebnis DATEI]');
    process.exit(0);
  } else {
    console.error(`Unbekannte Option: ${argv[i]}`);
    process.exit(2);
  }
}
opts.urlLeer = opts.urlLeer.replace(/\/$/, '');
opts.urlChart = opts.urlChart.replace(/\/$/, '');
opts.urlPositionen = opts.urlPositionen.replace(/\/$/, '');

let pruefungen = 0;

function pruefe(bedingung, meldung) {
  pruefungen += 1;
  if (!bedingung) throw new Error(meldung);
}

function zahl(text) {
  const roh = String(text || '')
    .replace(/[’'\s]/g, '')
    .replace(/USD/gi, '')
    .replace(/%/g, '')
    .replace(/^\+/, '');
  const wert = Number(roh);
  return Number.isFinite(wert) ? wert : null;
}

function formatiere(wert, stellen = 0) {
  return Number(wert).toLocaleString('de-CH', {
    minimumFractionDigits: stellen,
    maximumFractionDigits: stellen,
  });
}

function kurzZeit(wert) {
  if (!wert) return '';
  const datum = new Date(wert);
  if (Number.isNaN(datum.getTime())) return String(wert).slice(0, 16).replace('T', ' ');
  return new Intl.DateTimeFormat('de-CH', {
    day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
  }).format(datum);
}

async function warteAufAnsicht(page, id) {
  await page.waitForFunction((bereichId) => {
    const bereich = document.querySelector(bereichId);
    return Boolean(bereich) && !bereich.hidden;
  }, id, { timeout: 15000 });
}

async function warteAufHud(page) {
  await page.waitForFunction(
    () => document.querySelectorAll('#shipHud .hud-cell').length >= 3,
    null,
    { timeout: 15000 },
  );
}

async function ladeStrategien(page, url, erwarteteZeilen, marke = '') {
  const zusatz = marke ? `&fall=${encodeURIComponent(marke)}` : '';
  await page.goto(`${url}/?pruefung=trade-panel${zusatz}#/strat`, {
    waitUntil: 'domcontentloaded',
  });
  await warteAufAnsicht(page, '#v-strat');
  await page.waitForFunction(() => {
    const tag = document.querySelector('#stratTradesTag')?.textContent || '';
    return /^PAPER-KONTO · (\d+|–) OFFEN$/.test(tag)
      && Boolean(document.querySelector('.trade-paper'))
      && Boolean(document.querySelector('.trade-open'))
      && document.querySelectorAll('.trade-paper-kpi').length === 4;
  }, null, { timeout: 15000 });
  await page.waitForFunction(
    (anzahl) => {
      if (anzahl === 0) return Boolean(document.querySelector('.trade-open.is-empty'));
      return document.querySelectorAll('.trade-open-tbl tbody tr').length === anzahl;
    },
    erwarteteZeilen,
    { timeout: 15000 },
  );
}

async function ladeResearch(page, url) {
  await page.goto(`${url}/?pruefung=trade-panel#/research`, {
    waitUntil: 'domcontentloaded',
  });
  await warteAufAnsicht(page, '#v-research');
  await page.waitForFunction(() => {
    const state = document.querySelector('#siState')?.textContent || '';
    return /LIVE|TEILSTAND|LEER|API-FEHLER/.test(state);
  }, null, { timeout: 15000 });
}

async function leseShipPanels(page) {
  return page.evaluate(() => {
    const sichtbar = selektor => {
      const element = document.querySelector(selektor);
      if (!element) return false;
      const style = getComputedStyle(element);
      const rect = element.getBoundingClientRect();
      return style.display !== 'none' && style.visibility !== 'hidden'
        && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0;
    };
    const hudZellen = [...document.querySelectorAll('#shipHud .hud-cell')];
    return {
      hud: sichtbar('.ship-hud'),
      comms: sichtbar('.ship-comms'),
      hudZellen: hudZellen.length,
      hudLabels: hudZellen.map(zelle => (zelle.querySelector('small')?.textContent || '').trim()),
      hatHudPnl: Boolean(document.querySelector('#shipHud .hud-pnl')),
      commsStatus: (document.querySelector('.comms-head small')?.textContent || '').trim(),
      commsTradeLabels: [...document.querySelectorAll('.comms-art.is-trade')].map(el => ({
        text: (el.textContent || '').trim(),
        clientWidth: el.clientWidth,
        scrollWidth: el.scrollWidth,
      })),
    };
  });
}

async function leseResearchPnl(page) {
  return page.evaluate(() => {
    const box = document.querySelector('#siPnl');
    const style = box ? getComputedStyle(box) : null;
    const rect = box?.getBoundingClientRect();
    const breite = element => element ? {
      clientWidth: element.clientWidth,
      scrollWidth: element.scrollWidth,
    } : null;
    const linie = document.querySelector('#siPnlLinie')?.getAttribute('d') || '';
    const kurve = document.querySelector('#siPnlKurve');
    return {
      sichtbar: Boolean(box) && style.display !== 'none' && style.visibility !== 'hidden'
        && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0,
      label: (document.querySelector('.si-pnl-kicker')?.textContent || '').trim(),
      basis: (document.querySelector('#siPnlBasis')?.textContent || '').trim(),
      wert: (document.querySelector('#siPnlWert')?.textContent || '').trim(),
      meta: (document.querySelector('#siPnlMeta')?.textContent || '').trim(),
      gesamt: (document.querySelector('#siPnlGesamt')?.textContent || '').trim(),
      split: (document.querySelector('#siPnlSplit')?.textContent || '').trim(),
      kurveSichtbar: Boolean(kurve) && !kurve.hasAttribute('hidden'),
      kurvePunkte: linie ? (linie.match(/L/g) || []).length + 1 : 0,
      kurveText: (document.querySelector('#siPnlKurveText')?.textContent || '').trim(),
      breiten: {
        label: breite(document.querySelector('.si-pnl-kicker')),
        basis: breite(document.querySelector('#siPnlBasis')),
        wert: breite(document.querySelector('#siPnlWert')),
        meta: breite(document.querySelector('#siPnlMeta')),
        gesamt: breite(document.querySelector('#siPnlGesamt')),
        split: breite(document.querySelector('#siPnlSplit')),
        kurveText: breite(document.querySelector('#siPnlKurveText')),
      },
      ueberlauf: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
    };
  });
}

async function pruefePnlZustaende(browser, url) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const lern = await holeLernstand(url);
    let freigeben;
    const tor = new Promise(resolve => { freigeben = resolve; });
    await page.route('**/api/company/learning', async route => {
      await tor;
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(lern) });
    });
    await page.goto(`${url}/?pruefung=pnl-laden#/research`, { waitUntil: 'domcontentloaded' });
    await warteAufAnsicht(page, '#v-research');
    await page.waitForFunction(
      () => document.querySelector('#siPnlBasis')?.textContent.trim() === 'Lernstand wird geladen',
      null, { timeout: 5000 });
    const laden = await leseResearchPnl(page);
    pruefe(laden.basis === 'Lernstand wird geladen',
      `P&L-Ladezustand heisst «${laden.basis}» statt «Lernstand wird geladen»`);
    pruefe(laden.wert === '–', `P&L zeigt beim Laden «${laden.wert}» statt «–»`);
    pruefe(!laden.kurveSichtbar, 'P&L zeigt beim Laden bereits eine Kurve');
    pruefe(laden.kurveText === 'Wird geladen …',
      `P&L-Kurve behauptet beim Laden «${laden.kurveText}» statt «Wird geladen …»`);
    freigeben();
    await page.waitForFunction(
      () => (document.querySelector('#siPnlWert')?.textContent || '').trim() !== '–',
      null, { timeout: 15000 });

    const geladen = await leseResearchPnl(page);
    await page.route('**/api/company/learning/refresh', route => route.fulfill({
      status: 500, contentType: 'application/json', body: '{"ok":false}',
    }));
    await page.click('#lernRefresh');
    await page.waitForFunction(
      () => (document.querySelector('#siPnlBasis')?.textContent || '').startsWith('Letzter geladener Stand'),
      null, { timeout: 15000 });
    const veraltet = await leseResearchPnl(page);
    pruefe(veraltet.basis.startsWith('Letzter geladener Stand'),
      `P&L-Veraltet-Zustand heisst «${veraltet.basis}»`);
    pruefe(veraltet.wert === geladen.wert,
      `P&L behält im Veraltet-Zustand «${veraltet.wert}» statt «${geladen.wert}»`);
    pruefe(veraltet.kurveSichtbar, 'P&L verliert im Veraltet-Zustand die Kurve');
    const badge = await page.textContent('#siState');
    pruefe(/API-FEHLER/.test(badge || ''),
      `P&L-Veraltet-Zustand meldet im Badge «${badge}» statt API-FEHLER`);

    await page.unroute('**/api/company/learning');
    await page.unroute('**/api/company/learning/refresh');
    await page.route('**/api/company/learning', route => route.fulfill({
      status: 500, contentType: 'application/json', body: '{"ok":false}',
    }));
    await page.goto(`${url}/?pruefung=pnl-fehler#/research`, { waitUntil: 'domcontentloaded' });
    await warteAufAnsicht(page, '#v-research');
    await page.waitForFunction(
      () => /API-FEHLER/.test(document.querySelector('#siState')?.textContent || ''),
      null, { timeout: 15000 });
    const fehler = await leseResearchPnl(page);
    pruefe(fehler.basis === 'Lern-API nicht erreichbar',
      `P&L-Fehlerzustand heisst «${fehler.basis}» statt «Lern-API nicht erreichbar»`);
    pruefe(fehler.meta.includes('keine Zahlen'),
      `P&L-Fehlerzustand erklärt fehlende Zahlen nicht: «${fehler.meta}»`);
    pruefe(fehler.wert === '–', `P&L zeigt bei API-Fehler «${fehler.wert}» statt «–»`);
    pruefe(fehler.split === 'Keine Daten', `P&L-Aufteilung bei API-Fehler: «${fehler.split}»`);
    pruefe(fehler.kurveText === 'Keine Daten',
      `P&L-Kurve bei API-Fehler: «${fehler.kurveText}» statt «Keine Daten»`);
    pruefe(seitenfehler.length === 0, `Seitenfehler in P&L-Zuständen: ${seitenfehler.join('; ')}`);
    return { laden: true, fehler: true, veraltet: true };
  } finally {
    await page.close();
  }
}

async function leseTradePanel(page) {
  return page.evaluate(() => {
    const box = document.querySelector('#stratTradesInhalt');
    const text = selektor => (document.querySelector(selektor)?.textContent || '').trim();
    const masse = element => element ? {
      clientWidth: element.clientWidth,
      scrollWidth: element.scrollWidth,
    } : null;
    const sichtbar = [...document.querySelectorAll('#stratTradesInhalt *, .trade-panel > header *')]
      .filter(element => (element.textContent || '').trim() && element.getClientRects().length);
    return {
      tag: text('#stratTradesTag'),
      openHeadText: text('.trade-open-head span'),
      kopfWortRisse: (() => {
        const span = document.querySelector('.trade-open-head span');
        if (!span || !span.firstChild) return 0;
        const wort = span.textContent || '';
        let risse = 0;
        for (const treffer of wort.matchAll(/\S+/g)) {
          const range = document.createRange();
          range.setStart(span.firstChild, treffer.index);
          range.setEnd(span.firstChild, treffer.index + treffer[0].length);
          if (range.getClientRects().length > 1) risse++;
        }
        return risse;
      })(),
      sectionAria: document.querySelector('.strat-trades')?.getAttribute('aria-label') || '',
      paperAria: document.querySelector('.trade-paper')?.getAttribute('aria-label') || '',
      status: text('.trade-paper-head b'),
      note: text('.trade-paper-note'),
      kpis: [...document.querySelectorAll('.trade-paper-kpi')].map(eintrag => ({
        label: (eintrag.querySelector('small')?.textContent || '').trim(),
        wert: (eintrag.querySelector('b')?.textContent || '').trim(),
      })),
      leerText: (document.querySelector('.trade-open.is-empty')?.innerText || '')
        .replace(/\s+/g, ' ').trim(),
      zeilen: [...document.querySelectorAll('.trade-open-tbl tbody tr')].map(tr => {
        const zellen = [...tr.querySelectorAll('td')];
        return {
          symbol: (zellen[0]?.querySelector('b')?.textContent || '').trim(),
          detail: (zellen[0]?.querySelector('small')?.textContent || '').trim(),
          einstieg: (zellen[1]?.textContent || '').trim(),
          kurs: (zellen[2]?.textContent || '').trim(),
          stop: (zellen[3]?.textContent || '').trim(),
          pct: (zellen[4]?.textContent || '').trim(),
          pnl: (zellen[5]?.textContent || '').trim(),
          pctKlasse: zellen[4]?.className || '',
        };
      }),
      hatChart: Boolean(document.querySelector('.trade-chart')),
      hatBacktest: Boolean(document.querySelector('.trade-origin, .trade-kpis, .trade-symbols, .trade-list, .trade-tooltip')),
      bodyText: (box?.innerText || '').replace(/\s+/g, ' ').trim(),
      beschnitten: sichtbar
        .filter(element => !element.closest('thead')
          && element.scrollWidth > element.clientWidth + 1
          && getComputedStyle(element).overflowX !== 'auto')
        .map(element => `${element.tagName} «${(element.textContent || '').trim().slice(0, 40)}» `
          + `${element.scrollWidth}>${element.clientWidth}`),
      schrift: sichtbar.map(element => parseFloat(getComputedStyle(element).fontSize)).filter(Number.isFinite),
      breiten: {
        status: masse(document.querySelector('.trade-paper-head b')),
        note: masse(document.querySelector('.trade-paper-note')),
        openHead: masse(document.querySelector('.trade-open-head span')),
        empty: masse(document.querySelector('.trade-open-empty b')),
      },
      ueberlauf: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
    };
  });
}

function pruefePaperOnly(panel) {
  pruefe(/^PAPER-KONTO · (\d+|–) OFFEN$/.test(panel.tag),
    `Trade-Marker-Tag «${panel.tag}» nennt nicht das Paper-Konto und die offenen Positionen`);
  pruefe(!/BACKTEST/i.test(panel.tag),
    `Trade-Marker-Tag «${panel.tag}» nennt weiterhin Backtest-Zahlen`);
  pruefe(panel.sectionAria.includes('Paper') && !/Backtest/i.test(panel.sectionAria),
    `Trade-Marker-Aria nennt nicht nur das Paper-Konto: «${panel.sectionAria}»`);
  pruefe(panel.paperAria.includes('Paper-Konto'),
    `Paper-Konto ist nicht als solches ausgezeichnet: «${panel.paperAria}»`);
  pruefe(!panel.hatChart, 'Trade-Marker rendert weiterhin einen Backtest-Chart');
  pruefe(!panel.hatBacktest,
    'Trade-Marker enthält weiterhin Backtest-Elemente (Herkunft, KPI-Zeile, Kürzel oder Trade-Liste)');
  pruefe(!/BACKTEST|VALIDIERUNG/i.test(panel.bodyText),
    `Trade-Marker nennt weiterhin Backtest- oder Validierungszahlen: «${panel.bodyText}»`);
  pruefe(panel.note.includes('Paper-Positionen') && panel.note.includes('nicht mehr angezeigt'),
    `Paper-Hinweis erklärt die Abgrenzung nicht: «${panel.note}»`);
  pruefe(panel.kpis.length === 4,
    `Paper-Konto zeigt ${panel.kpis.length} statt 4 Kennzahlen`);
  for (const [name, kasten] of Object.entries(panel.breiten)) {
    if (kasten) {
      pruefe(kasten.scrollWidth <= kasten.clientWidth + 1,
        `Trade-Marker-${name} ist beschnitten (${kasten.scrollWidth} px Inhalt bei ${kasten.clientWidth} px Breite)`);
    }
  }
  pruefe(panel.beschnitten.length === 0,
    `Trade-Marker beschneidet sichtbaren Text: ${panel.beschnitten.join('; ')}`);
  pruefe(panel.kopfWortRisse === 0,
    `Trade-Marker bricht den Positionskopf mitten im Wort (${panel.kopfWortRisse} Stellen)`);
  pruefe(panel.schrift.length > 0 && Math.min(...panel.schrift) >= 9.4,
    `Trade-Marker enthält noch zu kleine Schrift (${Math.min(...panel.schrift)} px)`);
  pruefe(panel.ueberlauf === 0,
    `Trade-Marker lässt die Seite ${panel.ueberlauf} px horizontal überlaufen`);
}

function paperKpis(panel) {
  return Object.fromEntries(panel.kpis.map(eintrag => [eintrag.label, eintrag.wert]));
}

async function leseHeatmap(page) {
  return page.evaluate(() => {
    const lern = document.querySelector('#lernPanel');
    const lernStyle = lern ? getComputedStyle(lern) : null;
    const lernRect = lern?.getBoundingClientRect();
    return {
      state: (document.querySelector('#siState')?.textContent || '').trim(),
      lernSichtbar: Boolean(lern) && lernStyle.display !== 'none' && lernStyle.visibility !== 'hidden'
        && Number(lernStyle.opacity) > 0 && lernRect.width > 0 && lernRect.height > 0,
      brainCanvas: Boolean(document.querySelector('#brainCanvas')),
      weightsInhalt: Boolean(document.querySelector('#siWeights')?.children.length),
      refreshText: (document.querySelector('#lernRefresh')?.textContent || '').trim(),
      heatTitle: (document.querySelector('.si-heat header span')?.textContent || '').trim(),
      heatNote: (document.querySelector('.heat-note')?.textContent || '').trim(),
      heatZellen: [...document.querySelectorAll('.heat-cell')]
        .map(zelle => ({ text: (zelle.textContent || '').trim(), leer: zelle.classList.contains('is-leer') })),
      heatLeer: (document.querySelector('.si-heat .si-empty')?.textContent || '')
        .replace(/\s+/g, ' ').trim(),
    };
  });
}

async function holeReport(url) {
  const antwort = await fetch(`${url}/api/report`, { cache: 'no-store' });
  if (!antwort.ok) throw new Error(`${url}/api/report antwortet mit HTTP ${antwort.status}`);
  const bericht = await antwort.json();
  if (!Array.isArray(bericht?.cockpit?.positionen)) {
    throw new Error(`${url}: cockpit.positionen fehlt im Bericht`);
  }
  return bericht;
}

async function holeBericht(url) {
  return (await holeReport(url)).cockpit.positionen;
}

async function holeLernstand(url) {
  const antwort = await fetch(`${url}/api/company/learning`, { cache: 'no-store' });
  if (!antwort.ok) throw new Error(`${url}/api/company/learning antwortet mit HTTP ${antwort.status}`);
  const lern = await antwort.json();
  if (!lern?.ok || !Array.isArray(lern.verlauf)) {
    throw new Error(`${url}: verlauf fehlt im Lernstand`);
  }
  return lern;
}

async function holeStyle(url) {
  const antwort = await fetch(`${url}/static/style.css`, { cache: 'no-store' });
  if (!antwort.ok) throw new Error(`${url}/static/style.css antwortet mit HTTP ${antwort.status}`);
  return antwort.text();
}

async function holeIndex(url) {
  const antwort = await fetch(`${url}/`, { cache: 'no-store' });
  if (!antwort.ok) throw new Error(`${url}/ antwortet mit HTTP ${antwort.status}`);
  return {
    cacheControl: (antwort.headers.get('cache-control') || '').toLowerCase(),
  };
}

function pruefeHeatmap(panel){
  pruefe(panel.state !== 'API-FEHLER', 'Research meldet einen API-Fehler statt Lerndaten');
  pruefe(panel.lernSichtbar, 'Research zeigt den Selbstlern-Block nicht sichtbar');
  pruefe(panel.brainCanvas, 'Research zeigt keine Brain-Canvas');
  pruefe(panel.weightsInhalt, 'Gewichte-Panel ist leer');
  pruefe(panel.refreshText === 'Neu berechnen',
    `Research-Knopf heisst «${panel.refreshText}» statt «Neu berechnen»`);
  pruefe(panel.heatTitle === 'TREFFERQUOTEN-HEATMAP',
    `Heatmap-Titel «${panel.heatTitle}» statt «TREFFERQUOTEN-HEATMAP»`);
  if (panel.heatZellen.length > 0) {
    pruefe(panel.heatNote.includes('keine Live-Signale'),
      `Heatmap-Hinweis nennt keine Live-Signale: «${panel.heatNote}»`);
  } else {
    pruefe(/Trefferquoten/.test(panel.heatLeer),
      `Heatmap enthält weder Zellen noch den ehrlichen Leerzustand: «${panel.heatLeer}»`);
    pruefe(/Live-Signale/.test(panel.heatLeer),
      `Heatmap-Leerzustand nennt Live-Signale nicht: «${panel.heatLeer}»`);
  }
  for (const zelle of panel.heatZellen) {
    pruefe(zelle.leer || zelle.text.endsWith('%'),
      `Heatmap-Zelle «${zelle.text}» ist weder leer noch ein Prozentwert`);
  }
}

async function pruefePaperKonto(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const bericht = await holeReport(opts.urlPositionen);
    const konto = { equity: 12_345.67, cash: 10_000.5 };
    const jetzt = Date.now();
    const tickFrisch = new Date(jetzt - 5 * 60 * 1000).toISOString();
    const tick23h = new Date(jetzt - 23 * 60 * 60 * 1000).toISOString();
    const tickZukunft = new Date(jetzt + 60 * 60 * 1000).toISOString();
    const tickAlt = '2020-01-01T00:00:00Z';
    let stubbed = bericht;
    await page.route('**/api/report', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(stubbed),
    }));
    const faelle = [
      { name: 'frisch', tick: tickFrisch, status: 'TAKT AKTUELL',
        bot: { zustand: 'laeuft', alter_sekunden: 300 } },
      { name: '23h', tick: tick23h, status: 'TAKT VERALTET',
        bot: { zustand: 'steht', alter_sekunden: 23 * 3600 } },
      { name: 'zukunft', tick: tickZukunft, status: 'TAKT VERALTET',
        bot: { zustand: 'laeuft', alter_sekunden: -3600 } },
      { name: 'veraltet', tick: tickAlt, status: 'TAKT VERALTET',
        bot: { zustand: 'steht', alter_sekunden: 200_000_000 } },
      { name: 'gestoppt', tick: tickFrisch, status: 'GESTOPPT',
        bot: { zustand: 'gestoppt', alter_sekunden: 300 } },
      { name: 'laeuftOhneTakt', tick: null, status: 'KONTO OHNE TAKT',
        bot: { zustand: 'laeuft', alter_sekunden: null } },
      { name: 'unbekannt', tick: tickFrisch, status: 'TAKT VORHANDEN',
        bot: { zustand: 'fremd', alter_sekunden: 300 } },
      { name: 'ohneTakt', tick: null, status: 'KONTO OHNE TAKT',
        bot: { zustand: 'nie', alter_sekunden: null } },
    ];
    for (const fall of faelle) {
      const paper = {
        ...(bericht.paper || {}),
        konto: { ...(bericht.paper?.konto || {}), cash: konto.cash },
      };
      if (fall.tick) paper.letzter_tick = fall.tick;
      else delete paper.letzter_tick;
      const bot = {
        zustand: fall.bot.zustand,
        text: fall.bot.zustand === 'laeuft' ? 'Paper-Takt aktiv'
          : fall.bot.zustand === 'steht' ? 'Kein Takt seit mehr als 3 Minuten'
            : 'Der Paper-Takt ist noch nie gelaufen',
        letzter_takt: fall.tick,
        alter_sekunden: fall.bot.alter_sekunden,
        takt_sekunden: 60,
      };
      stubbed = {
        ...bericht,
        konto,
        paper,
        cockpit: { ...bericht.cockpit, bot },
      };
      await ladeStrategien(page, opts.urlPositionen, bericht.cockpit.positionen.length, fall.name);
      const panel = await leseTradePanel(page);
      pruefePaperOnly(panel);
      pruefe(panel.status === fall.status,
        `Paper-Konto «${fall.name}» meldet «${panel.status}» statt «${fall.status}»`);
      const kpis = paperKpis(panel);
      pruefe(kpis['EQUITY (USD)'] === formatiere(konto.equity, 2),
        `Paper-Equity «${kpis['EQUITY (USD)']}» statt «${formatiere(konto.equity, 2)}»`);
      pruefe(kpis['CASH (USD)'] === formatiere(konto.cash, 2),
        `Paper-Cash «${kpis['CASH (USD)']}» statt «${formatiere(konto.cash, 2)}»`);
      pruefe(kpis['OFFEN'] === String(bericht.cockpit.positionen.length),
        `Paper-Positionen «${kpis['OFFEN']}» statt ${bericht.cockpit.positionen.length}`);
      pruefe(kpis['LETZTER TAKT'] === (fall.tick ? kurzZeit(fall.tick) : '–'),
        `Letzter Paper-Takt «${kpis['LETZTER TAKT']}» statt «${fall.tick ? kurzZeit(fall.tick) : '–'}»`);
      pruefe(panel.zeilen.length === bericht.cockpit.positionen.length,
        `Paper-Konto «${fall.name}» rendert ${panel.zeilen.length} statt ${bericht.cockpit.positionen.length} Positionen`);
    }
    pruefe(seitenfehler.length === 0,
      `Seitenfehler im Paper-Konto-Zustand: ${seitenfehler.join('; ')}`);
    console.log(`Paper-Konto OK: frisch · 23 h · Zukunft · 2020 · gestoppt · laeuft ohne Takt · unbekannt · Konto ohne Takt · ${bericht.cockpit.positionen.length} Positionen`);
    return { frisch: true, alt23: true, zukunft: true, veraltet: true, gestoppt: true,
      laeuftOhneTakt: true, unbekannt: true, ohneTakt: true, kpis: 4 };
  } finally {
    await page.close();
  }
}

async function pruefeKopf250(browser) {
  const page = await browser.newPage({ viewport: { width: 280, height: 900 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    await ladeStrategien(page, opts.urlPositionen, 2);
    await page.evaluate(() => {
      const elemente = [...document.querySelectorAll('main, main *')]
        .filter(el => !['CANVAS', 'SCRIPT', 'STYLE'].includes(el.tagName));
      for (const el of elemente) {
        el.style.removeProperty('font-size');
        el.style.removeProperty('line-height');
      }
      const werte = elemente.map(el => {
        const cs = getComputedStyle(el);
        return [el, parseFloat(cs.fontSize), parseFloat(cs.lineHeight)];
      });
      for (const [el, fs, lh] of werte) {
        if (fs > 0) el.style.fontSize = `${fs * 2.5}px`;
        if (lh > 0) el.style.lineHeight = `${lh * 2.5}px`;
      }
    });
    await page.waitForTimeout(120);
    const panel = await leseTradePanel(page);
    pruefePaperOnly(panel);
    pruefe(panel.openHeadText === 'OFFENE POSITIONEN',
      `280 px/250 %: Kopf «${panel.openHeadText}» statt «OFFENE POSITIONEN»`);
    pruefe(seitenfehler.length === 0,
      `Seitenfehler bei 280 px/250 %: ${seitenfehler.join('; ')}`);
    console.log('280 OK/250 %: Positionskopf und Karten ohne Wortbruch oder Überlauf');
    return { wortRisse: panel.kopfWortRisse, ueberlauf: panel.ueberlauf,
      beschnitten: panel.beschnitten.length };
  } finally {
    await page.close();
  }
}

async function pruefeLangeWerte(browser) {
  const page = await browser.newPage({ viewport: { width: 240, height: 900 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const bericht = await holeReport(opts.urlPositionen);
    const position = bericht.cockpit.positionen[0];
    const stubbed = {
      ...bericht,
      cockpit: {
        ...bericht.cockpit,
        positionen: [{
          ...position,
          symbol: 'X'.repeat(40),
          strategie: 'lang'.repeat(15),
        }],
      },
    };
    await page.route('**/api/report', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(stubbed),
    }));
    await ladeStrategien(page, opts.urlPositionen, 1, 'lange-werte');
    const panel = await leseTradePanel(page);
    pruefePaperOnly(panel);
    pruefe(panel.tag === 'PAPER-KONTO · 1 OFFEN',
      `Lange Werte: Tag «${panel.tag}» statt «PAPER-KONTO · 1 OFFEN»`);
    pruefe(panel.zeilen.length === 1,
      `Lange Werte: ${panel.zeilen.length} statt 1 Positionszeile`);
    pruefe(panel.zeilen[0]?.symbol === 'X'.repeat(40),
      'Lange Werte: das lange Symbol steht nicht vollständig im Panel');
    pruefe(panel.zeilen[0]?.detail.includes('lang'.repeat(15)),
      'Lange Werte: die lange Strategie steht nicht vollständig im Panel');
    pruefe(seitenfehler.length === 0,
      `Seitenfehler bei langen Werten: ${seitenfehler.join('; ')}`);
    console.log('240 OK: langes Symbol und lange Strategie ohne Beschnitt');
    return { lang: true, zeilen: 1, beschnitten: panel.beschnitten.length };
  } finally {
    await page.close();
  }
}

async function pruefe240(browser) {
  const page = await browser.newPage({ viewport: { width: 240, height: 900 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    await ladeStrategien(page, opts.urlPositionen, 2);
    const panel = await leseTradePanel(page);
    pruefePaperOnly(panel);
    pruefe(panel.tag === 'PAPER-KONTO · 2 OFFEN',
      `240-px-Lauf: Tag «${panel.tag}» statt «PAPER-KONTO · 2 OFFEN»`);
    const layout = await page.evaluate(() => {
      const tabelle = document.querySelector('.trade-open-tbl');
      const zeile = document.querySelector('.trade-open-tbl tbody tr');
      const kopf = document.querySelector('.trade-open-tbl thead');
      const scroll = document.querySelector('.trade-open-scroll');
      return {
        tabelle: tabelle ? getComputedStyle(tabelle).display : '',
        zeile: zeile ? getComputedStyle(zeile).display : '',
        kopfHoehe: kopf ? kopf.getBoundingClientRect().height : -1,
        scrollUeberlauf: scroll ? Math.max(0, scroll.scrollWidth - scroll.clientWidth) : -1,
        labels: document.querySelectorAll('.trade-open-tbl tbody td[data-label]').length,
      };
    });
    pruefe(layout.tabelle === 'block',
      `240-px-Lauf: Tabelle ist «${layout.tabelle}» statt Kartenblock`);
    pruefe(layout.zeile === 'block',
      `240-px-Lauf: Positionszeile ist «${layout.zeile}» statt Kartenblock`);
    pruefe(layout.kopfHoehe >= 0 && layout.kopfHoehe <= 1.5,
      `240-px-Lauf: Tabellenkopf ist mit ${layout.kopfHoehe} px sichtbar statt nur für Screenreader`);
    pruefe(layout.scrollUeberlauf === 0,
      `240-px-Lauf: Positionsbereich läuft ${layout.scrollUeberlauf} px horizontal über`);
    pruefe(layout.labels === 10,
      `240-px-Lauf: ${layout.labels} statt 10 Zellbeschriftungen`);
    pruefe(panel.ueberlauf === 0,
      `240-px-Lauf: Seite läuft ${panel.ueberlauf} px horizontal über`);
    pruefe(seitenfehler.length === 0,
      `Seitenfehler im 240-px-Lauf: ${seitenfehler.join('; ')}`);
    console.log(`240 OK: Paper-Karten ohne Beschnitt · 10 Zellbeschriftungen · kein Überlauf`);
    return { breite: 240, papierOnly: true, karten: true, beschnitten: 0, ueberlauf: 0 };
  } finally {
    await page.close();
  }
}

async function pruefeLeer(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const [api] = await Promise.all([
      holeBericht(opts.urlLeer),
    ]);
    pruefe(api.length === 0, `Leerer Lauf liefert ${api.length} statt 0 Positionen`);
    await ladeStrategien(page, opts.urlLeer, 0);
    const panel = await leseTradePanel(page);
    pruefePaperOnly(panel);
    pruefe(panel.tag.includes('0 OFFEN'), `Leerer Lauf: Tag «${panel.tag}» nennt nicht 0 OFFEN`);
    pruefe(panel.status === 'NOCH KEIN TAKT',
      `Leerer Lauf: Paper-Status «${panel.status}» statt «NOCH KEIN TAKT»`);
    pruefe(panel.leerText.includes('Keine offenen Paper-Positionen.'),
      `Leerer Zustand fehlt: «${panel.leerText}»`);
    pruefe(panel.leerText.includes('keine Position im Paper-Konto'),
      `Leerer Zustand erklärt das Paper-Konto nicht: «${panel.leerText}»`);
    pruefe(panel.note.includes('noch keinen Paper-Trade ausgeführt'),
      `Leerer Zustand nennt den fehlenden Bot-Trade nicht: «${panel.note}»`);
    const kpis = paperKpis(panel);
    pruefe(kpis['EQUITY (USD)'] === '–', `Leerer Lauf zeigt eine erfundene Equity: «${kpis['EQUITY (USD)']}»`);
    pruefe(kpis['CASH (USD)'] === '–', `Leerer Lauf zeigt einen erfundenen Cash: «${kpis['CASH (USD)']}»`);
    pruefe(kpis['OFFEN'] === '0',
      `Leerer Lauf zählt «${kpis['OFFEN']}» statt 0 offene Positionen`);
    pruefe(kpis['LETZTER TAKT'] === '–', `Leerer Lauf erfindet einen letzten Takt: «${kpis['LETZTER TAKT']}»`);
    pruefe(panel.zeilen.length === 0, `Leerer Lauf rendert ${panel.zeilen.length} Tabellenzeilen`);
    await ladeResearch(page, opts.urlLeer);
    const heat = await leseHeatmap(page);
    pruefeHeatmap(heat);
    pruefe(seitenfehler.length === 0, `Seitenfehler im Leerzustand: ${seitenfehler.join('; ')}`);
    console.log(`Trade-Panel leer OK: ${panel.tag} · ${panel.note} · ${panel.leerText}`);
    return {
      offen: 0, zeilen: 0, tag: panel.tag, paperOnly: true,
      heatmap: heat.heatTitle,
    };
  } finally {
    await page.close();
  }
}

async function pruefeNurBacktest(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const [api, lern] = await Promise.all([
      holeBericht(opts.urlChart),
      holeLernstand(opts.urlChart),
    ]);
    pruefe(api.length === 0, `Backtest-Kopie liefert ${api.length} statt 0 Paper-Positionen`);
    pruefe(lern.verlauf.length === 1,
      `Backtest-Kopie hat ${lern.verlauf.length} statt 1 Verlaufspunkt`);
    pruefe(Number(lern.quellen?.trades) === 1,
      `Backtest-Kopie meldet ${lern.quellen?.trades} statt 1 Backtest-Trade`);
    await ladeStrategien(page, opts.urlChart, 0);
    const panel = await leseTradePanel(page);
    pruefePaperOnly(panel);
    pruefe(panel.tag.includes('0 OFFEN'),
      `Backtest-Kopie: Tag «${panel.tag}» nennt nicht 0 OFFEN`);
    pruefe(panel.leerText.includes('Keine offenen Paper-Positionen.'),
      `Backtest-Kopie zeigt den offenen Leerzustand nicht: «${panel.leerText}»`);
    const kpis = paperKpis(panel);
    pruefe(kpis['OFFEN'] === '0',
      `Backtest-Kopie zählt «${kpis['OFFEN']}» statt 0 offene Positionen`);
    pruefe(kpis['EQUITY (USD)'] === '–' && kpis['CASH (USD)'] === '–',
      'Backtest-Kopie zeigt erfundene Kontozahlen');
    pruefe(panel.zeilen.length === 0,
      `Backtest-Kopie rendert ${panel.zeilen.length} statt 0 Tabellenzeilen`);
    pruefe(seitenfehler.length === 0,
      `Seitenfehler in der Backtest-Kopie: ${seitenfehler.join('; ')}`);
    console.log(`Nur-Backtest OK: ${panel.tag} · ${panel.note} · ${panel.leerText}`);
    return { trades: 1, offen: 0, paperOnly: true, leer: true, kpis: 4, chart: false };
  } finally {
    await page.close();
  }
}

async function pruefePositionen(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  const seitenRessourcen = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  page.on('request', anfrage => {
    const url = anfrage.url();
    if (url.includes('/static/')) seitenRessourcen.push(url);
  });
  try {
    const [api, lern, index, style] = await Promise.all([
      holeBericht(opts.urlPositionen),
      holeLernstand(opts.urlPositionen),
      holeIndex(opts.urlPositionen),
      holeStyle(opts.urlPositionen),
    ]);
    pruefe(api.length === 2, `Belegter Lauf liefert ${api.length} statt 2 Positionen`);
    pruefe(lern.verlauf.length > 120,
      `Belegter Lauf hat nur ${lern.verlauf.length} statt mehr als 120 Verlaufspunkte`);
    pruefe(Number(lern.quellen?.trades) === 134,
      `Belegter Lauf meldet ${lern.quellen?.trades} statt 134 Backtest-Trades`);
    pruefe(index.cacheControl === 'no-cache',
      `HTML-Einstieg ist ohne «Cache-Control: no-cache»: «${index.cacheControl || 'fehlt'}»`);
    pruefe(style.includes('raumschiff.css?v=197'),
      'style.css importiert nicht die erwartete raumschiff.css?v=197');
    await ladeStrategien(page, opts.urlPositionen, api.length);
    const ressourcen = seitenRessourcen.join('\n');
    // Bei einer Erhöhung der Cache-Buster diese Erwartungen mitziehen: Der Test
    // prüft die gelieferte Kette exakt, nicht nur irgendeine Versionszahl.
    const erwarteteAssets = [
      [/\/static\/style\.css\?v=197(?![0-9])/, 'style.css?v=197'],
      [/\/static\/css\/raumschiff\.css\?v=197(?![0-9])/, 'raumschiff.css?v=197'],
      [/\/static\/js\/main\.js\?v=197(?![0-9])/, 'main.js?v=197'],
      [/\/static\/js\/ansichten\/strategien\.js\?v=197(?![0-9])/, 'strategien.js?v=197'],
      [/\/static\/js\/ansichten\/lernen\.js\?v=197(?![0-9])/, 'lernen.js?v=197'],
      [/\/static\/js\/ansichten\/research\.js\?v=197(?![0-9])/, 'research.js?v=197'],
      [/\/static\/js\/ansichten\/raumschiff\.js\?v=197(?![0-9])/, 'raumschiff.js?v=197'],
    ];
    for (const [muster, name] of erwarteteAssets) {
      pruefe(muster.test(ressourcen), `Asset ${name} wurde nicht in der erwarteten Version geladen`);
    }
    const panel = await leseTradePanel(page);
    pruefePaperOnly(panel);
    pruefe(panel.tag === 'PAPER-KONTO · 2 OFFEN',
      `Belegter Lauf: Tag «${panel.tag}» statt «PAPER-KONTO · 2 OFFEN»`);
    pruefe(panel.status === 'NOCH KEIN TAKT',
      `Belegter Lauf: Paper-Status «${panel.status}» statt «NOCH KEIN TAKT»`);
    const kpis = paperKpis(panel);
    pruefe(kpis['EQUITY (USD)'] === '–' && kpis['CASH (USD)'] === '–',
      'Belegter Lauf zeigt Kontozahlen, obwohl der Bericht kein Paper-Konto enthält');
    pruefe(kpis['OFFEN'] === '2',
      `Belegter Lauf zählt «${kpis['OFFEN']}» statt 2 offene Positionen`);
    pruefe(kpis['LETZTER TAKT'] === '–',
      `Belegter Lauf erfindet einen letzten Takt: «${kpis['LETZTER TAKT']}»`);
    pruefe(panel.zeilen.length === api.length,
      `Belegter Lauf rendert ${panel.zeilen.length} statt ${api.length} Zeilen`);
    pruefe(!panel.leerText, 'Belegter Lauf zeigt zusätzlich den Leerzustand');
    for (const soll of api) {
      const ist = panel.zeilen.find(zeile => zeile.symbol === soll.symbol);
      pruefe(Boolean(ist), `Position ${soll.symbol} fehlt in der Tabelle`);
      pruefe(ist.detail.includes('LONG') && ist.detail.includes('Menge')
        && ist.detail.includes(soll.strategie),
        `Positionsdetail für ${soll.symbol} unvollständig: «${ist.detail}»`);
      pruefe(Math.abs(zahl(ist.einstieg) - soll.einstieg) < 0.00001,
        `${soll.symbol}: Einstieg «${ist.einstieg}» statt ${soll.einstieg}`);
      pruefe(Math.abs(zahl(ist.kurs) - soll.kurs) < 0.00001,
        `${soll.symbol}: Kurs «${ist.kurs}» statt ${soll.kurs}`);
      pruefe(Math.abs(zahl(ist.stop) - soll.stop) < 0.00001,
        `${soll.symbol}: Stop «${ist.stop}» statt ${soll.stop}`);
      pruefe(Math.abs(zahl(ist.pct) - soll.ergebnis_pct) < 0.011,
        `${soll.symbol}: Prozent «${ist.pct}» statt ${soll.ergebnis_pct}`);
      pruefe(Math.abs(zahl(ist.pnl) - soll.ergebnis) < 0.011,
        `${soll.symbol}: P&L «${ist.pnl}» statt ${soll.ergebnis}`);
      pruefe(!ist.pctKlasse.includes('is-leer'), `${soll.symbol}: Prozentzelle ist leer`);
    }
    await ladeResearch(page, opts.urlPositionen);
    const heat = await leseHeatmap(page);
    pruefeHeatmap(heat);
    const pnl = await leseResearchPnl(page);
    const erwartetePnl = Number(lern.hud?.netto_summe);
    pruefe(lern.hud?.status === 'abgeschlossen',
      `Belegter Lauf: Lernstand meldet P&L-Status «${lern.hud?.status}» statt «abgeschlossen»`);
    pruefe(pnl.sichtbar, 'Research: die Backtest-P&L-Karte fehlt oder ist unsichtbar');
    pruefe(pnl.label === 'BACKTEST-P&L (USD)',
      `Research: P&L-Karte heisst «${pnl.label}» statt «BACKTEST-P&L (USD)»`);
    pruefe(pnl.basis === 'Letzter abgeschlossener Lauf',
      `Research: P&L-Basis heisst «${pnl.basis}» statt «Letzter abgeschlossener Lauf»`);
    pruefe(pnl.wert === `${erwartetePnl > 0 ? '+' : ''}${formatiere(erwartetePnl, 2)}`,
      `Research: P&L zeigt «${pnl.wert}» statt «${formatiere(erwartetePnl, 2)}»`);
    const erwarteteHudTrades = Number(lern.hud?.trades);
    pruefe(pnl.meta.includes(`${formatiere(erwarteteHudTrades)} Backtest-Trades`),
      `Research: P&L-Meta «${pnl.meta}» nennt nicht ${formatiere(erwarteteHudTrades)} Backtest-Trades`);
    const lauf = lern.hud?.lauf && /^\d{4}-\d{2}-\d{2}T/.test(String(lern.hud.lauf))
      ? kurzZeit(lern.hud.lauf) : lern.hud?.lauf;
    pruefe(!lauf || pnl.meta.includes(`Lauf ${lauf}`),
      `Research: P&L-Meta «${pnl.meta}» nennt den Lauf «${lauf}» nicht`);
    const erwarteteGesamt = Number(lern.quellen?.netto_summe);
    pruefe(pnl.gesamt === `${erwarteteGesamt > 0 ? '+' : ''}${formatiere(erwarteteGesamt, 2)}`,
      `Research: Gesamtsumme «${pnl.gesamt}» statt «${formatiere(erwarteteGesamt, 2)}»`);
    const gewinn = Number(lern.quellen?.gewinn_trades);
    const verlust = Number(lern.quellen?.verlust_trades);
    pruefe(pnl.split.includes(`${formatiere(gewinn)} Gewinn`) && pnl.split.includes(`${formatiere(verlust)} Verlust`),
      `Research: P&L-Aufteilung «${pnl.split}» statt ${formatiere(gewinn)} Gewinn / ${formatiere(verlust)} Verlust`);
    pruefe(pnl.kurveSichtbar && pnl.kurvePunkte >= 2,
      `Research: P&L-Kurve fehlt (${pnl.kurvePunkte} Punkte)`);
    pruefe(/^Alle .*kumuliert/.test(pnl.kurveText),
      `Research: P&L-Kurve nennt nicht alle Trades und kumuliert: «${pnl.kurveText}»`);
    for (const [name, masse] of Object.entries(pnl.breiten)) {
      pruefe(Boolean(masse) && masse.scrollWidth <= masse.clientWidth + 1,
        `Research: P&L-${name} ist beschnitten (${masse?.scrollWidth} px Inhalt bei ${masse?.clientWidth} px Breite)`);
    }
    pruefe(pnl.ueberlauf === 0, `Research: Seite läuft ${pnl.ueberlauf} px horizontal über`);
    pruefe(seitenfehler.length === 0, `Seitenfehler im belegten Zustand: ${seitenfehler.join('; ')}`);
    console.log(`Trade-Panel belegt OK: ${panel.tag} · ${panel.zeilen.length} Paper-Zeilen · ${api.map(p => p.symbol).join(', ')} · P&L ${pnl.wert} USD`);
    return {
      offen: api.length, zeilen: panel.zeilen.length, tag: panel.tag,
      paperOnly: true, cacheKopf: true, assets: true, heatmap: heat.heatTitle,
      researchPnl: true, researchPnlKurve: pnl.kurveSichtbar,
      researchPnlOhneUeberlauf: pnl.ueberlauf === 0,
    };
  } finally {
    await page.close();
  }
}

async function pruefe1099(browser) {
  const page = await browser.newPage({ viewport: { width: 1099, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    await page.goto(`${opts.urlPositionen}/?pruefung=trade-panel#/ship`, {
      waitUntil: 'domcontentloaded',
    });
    await warteAufAnsicht(page, '#v-ship');
    await warteAufHud(page);
    const ship = await leseShipPanels(page);
    pruefe(!ship.hud, '1099-px-Lauf: Das HUD ist sichtbar');
    pruefe(!ship.comms, '1099-px-Lauf: Comms ist sichtbar');

    await ladeStrategien(page, opts.urlPositionen, 2);
    const panel = await leseTradePanel(page);
    const layout = await page.evaluate(() => {
      const panelEl = document.querySelector('.trade-panel');
      const table = document.querySelector('.trade-open-tbl');
      if (!panelEl || !table) return null;
      const style = getComputedStyle(panelEl);
      const rect = panelEl.getBoundingClientRect();
      const tableStyle = getComputedStyle(table);
      const tableRect = table.getBoundingClientRect();
      return {
        breite: window.innerWidth,
        panelSichtbar: style.display !== 'none' && style.visibility !== 'hidden'
          && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0,
        tabelleSichtbar: tableStyle.display !== 'none' && tableStyle.visibility !== 'hidden'
          && Number(tableStyle.opacity) > 0 && tableRect.width > 0 && tableRect.height > 0,
        tabelleSpalten: table.querySelectorAll('thead th').length,
        ueberlauf: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
      };
    });
    pruefe(Boolean(layout), '1099-px-Lauf: Trade-Panel oder Tabelle fehlt');
    pruefe(layout.breite === 1099, `1099-px-Lauf: Viewport ist ${layout.breite} statt 1099 px breit`);
    pruefe(layout.panelSichtbar, '1099-px-Lauf: Das Trade-Panel in Strategien ist nicht sichtbar');
    pruefe(layout.tabelleSichtbar, '1099-px-Lauf: Die Trade-Tabelle ist nicht sichtbar');
    pruefe(layout.tabelleSpalten === 6, `1099-px-Lauf: ${layout.tabelleSpalten} statt 6 Spalten`);
    pruefe(layout.ueberlauf === 0, `1099-px-Lauf: Seite läuft ${layout.ueberlauf} px horizontal über`);
    pruefe(panel.tag.includes('2 OFFEN'), `1099-px-Lauf: Tag «${panel.tag}» nennt nicht 2 OFFEN`);
    pruefe(seitenfehler.length === 0, `Seitenfehler bei 1099 px: ${seitenfehler.join('; ')}`);
    console.log('1099 OK: HUD und Comms im Schiff ausgeblendet · Trade-Tabelle in Strategien sichtbar');
    return {
      breite: layout.breite,
      panelsSichtbar: false,
      tabelleSichtbar: true,
      spalten: layout.tabelleSpalten,
    };
  } finally {
    await page.close();
  }
}

async function pruefe1100(browser) {
  const page = await browser.newPage({ viewport: { width: 1100, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const api = await holeBericht(opts.urlPositionen);
    pruefe(api.length === 2, `1100-px-Lauf liefert ${api.length} statt 2 Positionen`);

    await page.goto(`${opts.urlPositionen}/?pruefung=trade-panel#/ship`, {
      waitUntil: 'domcontentloaded',
    });
    await warteAufAnsicht(page, '#v-ship');
    await warteAufHud(page);
    await page.waitForFunction(() => {
      const status = document.querySelector('.comms-head small')?.textContent || '';
      return status.startsWith('DATEN:')
        && document.querySelectorAll('.comms-art.is-trade').length === 2;
    }, null, { timeout: 15000 });
    const ship = await leseShipPanels(page);
    pruefe(ship.hud, '1100-px-Lauf: Das HUD ist nicht sichtbar');
    pruefe(ship.comms, '1100-px-Lauf: Comms ist nicht sichtbar');
    pruefe(ship.hudZellen === 4, `1100-px-Lauf: HUD hat ${ship.hudZellen} statt 4 Zellen`);
    pruefe(ship.hudLabels.join('|') === 'ORAKEL // DECK 07|AKTIV|OFFEN|LOOP',
      `1100-px-Lauf: HUD-Labels «${ship.hudLabels.join(' · ')}» statt Crew, Aktiv, Offen, Loop`);
    pruefe(!ship.hatHudPnl,
      '1100-px-Lauf: Das HUD zeigt weiterhin eine Backtest-P&L-Zelle');
    pruefe(/^DATEN: (GELADEN|TEILSTAND|KEINE DATEN|NICHT GELADEN)(?: · .+)?$/.test(ship.commsStatus),
      `Comms-Datenstatus «${ship.commsStatus}» ist nicht ehrlich benannt`);
    pruefe(!/\bLIVE\b/.test(ship.commsStatus),
      `Comms-Datenstatus «${ship.commsStatus}» behauptet weiterhin LIVE`);
    pruefe(ship.commsTradeLabels.length === 2,
      `Comms zeigt ${ship.commsTradeLabels.length} statt 2 Backtest-Trades`);
    for (const label of ship.commsTradeLabels) {
      pruefe(label.text === 'BACKTEST-TRADE',
        `Comms-Trade-Badge heisst «${label.text}» statt «BACKTEST-TRADE»`);
      pruefe(!label.text.includes('GESCHLOSSEN'),
        `Comms-Trade-Badge verwendet weiterhin «GESCHLOSSEN»: «${label.text}»`);
      pruefe(label.scrollWidth <= label.clientWidth + 1,
        `Comms-Trade-Badge ist beschnitten: ${label.scrollWidth} px Inhalt bei ${label.clientWidth} px Breite`);
    }

    await ladeStrategien(page, opts.urlPositionen, api.length);
    await page.locator('.trade-panel').scrollIntoViewIfNeeded();

    const panel = await leseTradePanel(page);
    const layout = await page.evaluate(() => {
      const scroll = document.querySelector('.trade-open-scroll');
      const table = document.querySelector('.trade-open-tbl');
      const panelEl = document.querySelector('.trade-panel');
      if (!scroll || !table || !panelEl) return null;

      const scrollRect = scroll.getBoundingClientRect();
      const tableRect = table.getBoundingClientRect();
      const panelRect = panelEl.getBoundingClientRect();
      const panelStyle = getComputedStyle(panelEl);
      const headers = [...table.querySelectorAll('thead th')].map(th => {
        const rect = th.getBoundingClientRect();
        const style = getComputedStyle(th);
        return {
          text: (th.textContent || '').trim(),
          left: rect.left,
          right: rect.right,
          top: rect.top,
          bottom: rect.bottom,
          width: rect.width,
          clientWidth: th.clientWidth,
          scrollWidth: th.scrollWidth,
          sichtbar: style.display !== 'none' && style.visibility !== 'hidden'
            && Number(style.opacity) > 0 && rect.width > 0 && rect.height > 0,
        };
      });
      const zeilen = [...table.querySelectorAll('tbody tr')].map(tr =>
        [...tr.querySelectorAll('td')].map(td => {
          const rect = td.getBoundingClientRect();
          return { left: rect.left, right: rect.right, width: rect.width };
        }));
      return {
        breite: window.innerWidth,
        hoehe: window.innerHeight,
        panelSichtbar: panelStyle.display !== 'none' && panelStyle.visibility !== 'hidden'
          && Number(panelStyle.opacity) > 0 && panelRect.width > 0 && panelRect.height > 0,
        seitenBreite: document.documentElement.clientWidth,
        seitenScrollBreite: document.documentElement.scrollWidth,
        scrollLinks: scrollRect.left,
        scrollRechts: scrollRect.right,
        scrollClient: scroll.clientWidth,
        scrollWidth: scroll.scrollWidth,
        scrollLeft: scroll.scrollLeft,
        tableLeft: tableRect.left,
        tableRight: tableRect.right,
        tableWidth: tableRect.width,
        headers,
        zeilen,
      };
    });

    pruefe(Boolean(layout), '1100-px-Lauf: Tabelle, Panel oder Scrollbereich fehlt');
    pruefe(layout.breite === 1100, `Viewport ist ${layout.breite} statt 1100 px breit`);
    pruefe(layout.panelSichtbar, '1100-px-Lauf: Das Trade-Panel ist nicht sichtbar');
    pruefe(layout.headers.length === 6, `1100-px-Lauf: ${layout.headers.length} statt 6 Spalten`);
    const namen = ['Symbol / Position', 'Einstieg', 'Kurs', 'Stop', '%', 'P&L'];
    layout.headers.forEach((header, index) => {
      pruefe(header.text === namen[index],
        `Spalte ${index + 1} heisst «${header.text}» statt «${namen[index]}»`);
      pruefe(header.sichtbar, `Spalte «${header.text}» ist nicht sichtbar`);
      pruefe(header.width >= 20,
        `Spalte «${header.text}» ist mit ${header.width.toFixed(1)} px kollabiert`);
      pruefe(header.scrollWidth <= header.clientWidth + 1,
        `Spalte «${header.text}» ist beschnitten: ${header.scrollWidth} px Inhalt bei ${header.clientWidth} px Breite`);
      pruefe(header.left >= 0 && header.right <= layout.breite + 0.5,
        `Spalte «${header.text}» liegt mit ${header.left.toFixed(1)}–${header.right.toFixed(1)} px ausserhalb des Viewports`);
      pruefe(header.top < layout.hoehe && header.bottom > 0,
        `Spalte «${header.text}» liegt ausserhalb des sichtbaren Bereichs`);
      pruefe(header.left >= layout.scrollLinks - 0.5 && header.right <= layout.scrollRechts + 0.5,
        `Spalte «${header.text}» liegt ausserhalb des Tabellen-Scrollbereichs`);
      if (index > 0) {
        pruefe(layout.headers[index - 1].right <= header.left + 0.5,
          `Spalten «${layout.headers[index - 1].text}» und «${header.text}» überlappen`);
      }
    });
    pruefe(layout.zeilen.length === 2, `1100-px-Lauf: ${layout.zeilen.length} statt 2 Tabellenzeilen`);
    for (const [index, zellen] of layout.zeilen.entries()) {
      pruefe(zellen.length === 6, `Zeile ${index + 1} hat ${zellen.length} statt 6 Zellen`);
      for (const [spalte, zelle] of zellen.entries()) {
        pruefe(zelle.width > 0, `Zeile ${index + 1}, Spalte ${spalte + 1} hat keine Breite`);
        pruefe(zelle.left >= layout.scrollLinks - 0.5 && zelle.right <= layout.scrollRechts + 0.5,
          `Zeile ${index + 1}, Spalte ${spalte + 1} liegt ausserhalb des Tabellen-Scrollbereichs`);
      }
    }
    pruefe(layout.scrollWidth <= layout.scrollClient + 1,
      `Tabelle läuft horizontal über: ${layout.scrollWidth} px Inhalt bei ${layout.scrollClient} px Breite`);
    pruefe(layout.scrollLeft === 0, `Tabelle ist horizontal verschoben: scrollLeft=${layout.scrollLeft}`);
    pruefe(layout.tableLeft >= layout.scrollLinks - 1,
      `Tabelle beginnt links ausserhalb des Scrollbereichs: ${layout.tableLeft} < ${layout.scrollLinks}`);
    pruefe(layout.tableRight <= layout.scrollRechts + 1,
      `Tabelle endet rechts ausserhalb des Scrollbereichs: ${layout.tableRight} > ${layout.scrollRechts}`);
    pruefe(layout.tableWidth <= layout.scrollClient + 1,
      `Tabelle ist ${layout.tableWidth} px breit, Scrollbereich nur ${layout.scrollClient} px`);
    pruefe(layout.seitenScrollBreite <= layout.seitenBreite + 1,
      `Seite läuft horizontal über: ${layout.seitenScrollBreite} px bei ${layout.seitenBreite} px`);
    pruefe(panel.tag.includes('2 OFFEN'), `1100-px-Lauf: Tag «${panel.tag}» nennt nicht 2 OFFEN`);
    pruefe(panel.zeilen.length === 2, `1100-px-Lauf: Panel liest ${panel.zeilen.length} statt 2 Zeilen`);
    pruefe(seitenfehler.length === 0, `Seitenfehler bei 1100 px: ${seitenfehler.join('; ')}`);
    const ueberlauf = Math.max(0, layout.scrollWidth - layout.scrollClient);
    console.log(`1100 OK: HUD und Comms sichtbar · 6 Spalten · Tabelle ${layout.tableWidth.toFixed(1)} px in ${layout.scrollClient} px · kein Überlauf`);
    return {
      breite: layout.breite,
      panelsSichtbar: ship.hud && ship.comms,
      spalten: layout.headers.length,
      sichtbar: true,
      beschriftungen: true,
      hudZellen: ship.hudZellen,
      hudOhnePnl: !ship.hatHudPnl,
      ueberlauf,
      tabellenbreite: Number(layout.tableWidth.toFixed(1)),
      tag: panel.tag,
    };
  } finally {
    await page.close();
  }
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  try {
    const leer = await pruefeLeer(browser);
    const nurBacktest = await pruefeNurBacktest(browser);
    const positionen = await pruefePositionen(browser);
    const paperKonto = await pruefePaperKonto(browser);
    const breite240 = await pruefe240(browser);
    const langeWerte = await pruefeLangeWerte(browser);
    const kopf250 = await pruefeKopf250(browser);
    const breite1099 = await pruefe1099(browser);
    const breite1100 = await pruefe1100(browser);
    const pnlZustaende = await pruefePnlZustaende(browser, opts.urlPositionen);
    const ergebnis = {
      ok: true,
      pruefungen,
      herkunft: 'paper-konto',
      leer,
      nurBacktest,
      positionen,
      paperKonto,
      pnlZustaende,
      breite240: { ...breite240, langeWerte, kopf250 },
      breite1099,
      breite1100,
      heatmap: { prozent: true, hinweis: true, titel: true },
    };
    if (opts.ergebnis) {
      mkdirSync(dirname(opts.ergebnis), { recursive: true });
      writeFileSync(opts.ergebnis, JSON.stringify(ergebnis, null, 2) + '\n');
    }
    console.log(`Trade- und Lern-Panel-Browser-Test OK: ${pruefungen} Prüfungen, nur Paper-Konto, Backtest-Kopie ohne Panel-Inhalt, leer + ${positionen.offen} offene Positionen, Grenze 1099/1100 px`);
  } finally {
    await browser.close();
  }
}

main().catch(fehler => {
  console.error(fehler instanceof Error ? fehler.message : fehler);
  process.exit(1);
});
