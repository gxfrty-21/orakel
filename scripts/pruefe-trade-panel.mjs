#!/usr/bin/env node
/**
 * Browser-Test für Trade-Marker, Heatmap und die HUD/Comms-Grenze.
 *
 * Der Lauf prüft drei echte Datenstände gegen drei laufende Dashboards:
 *   - leer: Seed-Kopie ohne Positionen; die Tabelle darf keine Zeile zeigen
 *     und muss den ehrlichen Leerzustand nennen.
 *   - chartLeer: Seed-Kopie mit genau einem geschlossenen Backtest-Trade und
 *     ohne Positionen; der Chart-Zweig «Noch kein Backtest-Verlauf» muss
 *     erscheinen, ohne SVG, KPI-Zeile oder Trade-Liste.
 *   - belegt: Seed-Kopie mit zwei Paper-Positionen, 134 geschlossenen
 *     Backtest-Trades aus Validierungen, drei älteren Testtrades für
 *     GER40/AAPL/XAUUSD und einem jüngsten Trade ohne Einstieg/Ausstieg aus
 *     ``scripts/seed_trade_panel.py``; die Zeilen werden mit ``/api/report``
 *     -> ``cockpit.positionen`` verglichen, das Chart zeigt nur die letzten
 *     120 Trades und die Zeitachse muss «ohne Zeit» zeigen.
 *
 * Zusätzlich sichert der Test die Datenherkunft ab: Die geschlossene Kurve
 * ist als Backtest/Validierung gekennzeichnet, nicht als Paper-Konto; offene
 * Positionen bleiben getrennt als Paper-Positionen benannt.
 *
 * Die Trade-Marker liegen in der Strategien-Ansicht (``#/strat``), die
 * Trefferquoten-Heatmap in Research (``#/research``). Der Grenzlauf prüft bei
 * 1099 px, dass HUD und Comms im Raumschiff ausgeblendet sind, während die
 * Trade-Tabelle in Strategien sichtbar bleibt. Bei 1100 px müssen HUD und Comms
 * sichtbar sein und die sechs Tabellenspalten ohne Überlappung und horizontalen
 * Überlauf passen.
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

async function ladeStrategien(page, url, erwarteteZeilen) {
  await page.goto(`${url}/?pruefung=trade-panel#/strat`, {
    waitUntil: 'domcontentloaded',
  });
  await warteAufAnsicht(page, '#v-strat');
  await page.waitForFunction(() => {
    const tag = document.querySelector('#stratTradesTag')?.textContent || '';
    return /\d+ BACKTEST-TRADES/.test(tag)
      && Boolean(document.querySelector('.trade-origin'))
      && Boolean(document.querySelector('.trade-open'));
  }, null, { timeout: 15000 });
  await page.waitForFunction(
    (anzahl) => {
      if (anzahl === 0) return Boolean(document.querySelector('.trade-open.is-empty'));
      return document.querySelectorAll('.trade-open-tbl tbody tr').length === anzahl;
    },
    erwarteteZeilen,
    { timeout: 15000 },
  );
  await page.waitForFunction(
    () => Boolean(document.querySelector('.trade-chart'))
      && document.querySelectorAll('.trade-kpi').length === 4,
    null,
    { timeout: 15000 },
  );
}

async function ladeLeerenChart(page, url) {
  await page.goto(`${url}/?pruefung=trade-panel#/strat`, {
    waitUntil: 'domcontentloaded',
  });
  await warteAufAnsicht(page, '#v-strat');
  await page.waitForFunction(() => {
    const tag = document.querySelector('#stratTradesTag')?.textContent || '';
    const leer = document.querySelector('#stratTradesInhalt > .si-empty')?.innerText || '';
    return /\b1 BACKTEST-TRADES\b/.test(tag)
      && /\b0 OFFEN\b/.test(tag)
      && Boolean(document.querySelector('.trade-origin'))
      && leer.includes('Noch kein Backtest-Verlauf.');
  }, null, { timeout: 15000 });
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
    const pnlLabel = document.querySelector('.hud-pnl small');
    const tradeLabel = document.querySelector('.hud-pnl span');
    return {
      hud: sichtbar('.ship-hud'),
      comms: sichtbar('.ship-comms'),
      hudPnlLabel: (pnlLabel?.textContent || '').trim(),
      hudTradeLabel: (tradeLabel?.textContent || '').trim(),
      hudPnlLabelBreite: pnlLabel ? {
        clientWidth: pnlLabel.clientWidth,
        scrollWidth: pnlLabel.scrollWidth,
      } : null,
      hudTradeLabelBreite: tradeLabel ? {
        clientWidth: tradeLabel.clientWidth,
        scrollWidth: tradeLabel.scrollWidth,
      } : null,
      commsStatus: (document.querySelector('.comms-head small')?.textContent || '').trim(),
      commsTradeLabels: [...document.querySelectorAll('.comms-art.is-trade')].map(el => ({
        text: (el.textContent || '').trim(),
        clientWidth: el.clientWidth,
        scrollWidth: el.scrollWidth,
      })),
    };
  });
}

async function leseTradePanel(page) {
  return page.evaluate(() => {
    const chart = document.querySelector('.trade-chart');
    return {
      tag: (document.querySelector('#stratTradesTag')?.textContent || '').trim(),
      herkunft: (document.querySelector('.trade-origin')?.innerText || '')
        .replace(/\s+/g, ' ').trim(),
      sectionAria: document.querySelector('.strat-trades')?.getAttribute('aria-label') || '',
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
      kpis: [...document.querySelectorAll('.trade-kpi')].map(eintrag => ({
        label: (eintrag.querySelector('small')?.textContent || '').trim(),
        wert: (eintrag.querySelector('b')?.textContent || '').trim(),
      })),
      hatChart: Boolean(chart),
      chartHoehe: chart ? chart.getBoundingClientRect().height : 0,
      chartAria: chart?.getAttribute('aria-label') || '',
      chartLeerText: (document.querySelector('#stratTradesInhalt > .si-empty')?.innerText || '')
        .replace(/\s+/g, ' ').trim(),
      yAchse: [...document.querySelectorAll('.trade-y-axis span')]
        .map(eintrag => (eintrag.textContent || '').trim()),
      xAchse: [...document.querySelectorAll('.trade-x-axis span')]
        .map(eintrag => (eintrag.textContent || '').trim()),
      chartGrid: document.querySelectorAll('.trade-grid').length,
      chartPunkte: document.querySelectorAll('.trade-chart .trade-marker').length,
      chartHinweis: (document.querySelector('.trade-chart-note')?.textContent || '').trim(),
      symbole: [...document.querySelectorAll('.trade-symbols.is-fenster b')].map(eintrag => ({
        kuerzel: (eintrag.childNodes[0]?.textContent || '').trim(),
        anzahl: (eintrag.querySelector('i')?.textContent || '').trim(),
      })),
      bestandSymbole: [...document.querySelectorAll('.trade-symbols.is-bestand b')].map(eintrag => ({
        kuerzel: (eintrag.childNodes[0]?.textContent || '').trim(),
        anzahl: (eintrag.querySelector('i')?.textContent || '').trim(),
      })),
      tooltipSichtbar: Boolean(document.querySelector('.trade-tooltip.is-visible')),
      tooltipText: (document.querySelector('.trade-tooltip')?.innerText || '').trim(),
    };
  });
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

async function holeBericht(url) {
  const antwort = await fetch(`${url}/api/report`, { cache: 'no-store' });
  if (!antwort.ok) throw new Error(`${url}/api/report antwortet mit HTTP ${antwort.status}`);
  const bericht = await antwort.json();
  const positionen = bericht?.cockpit?.positionen;
  if (!Array.isArray(positionen)) {
    throw new Error(`${url}: cockpit.positionen fehlt im Bericht`);
  }
  return positionen;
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

async function holeIndex(url) {
  const antwort = await fetch(`${url}/`, { cache: 'no-store' });
  if (!antwort.ok) throw new Error(`${url}/ antwortet mit HTTP ${antwort.status}`);
  return {
    cacheControl: (antwort.headers.get('cache-control') || '').toLowerCase(),
  };
}

function erwarteteChartwerte(lern) {
  const verlauf = (lern.verlauf || []).slice(-120);
  if (verlauf.length < 2) return null;
  const werte = verlauf.map(eintrag => Number(eintrag.kumuliert) || 0);
  const gesamt = werte[werte.length - 1];
  const fensterNetto = verlauf.reduce((summe, eintrag) => summe + (Number(eintrag.netto) || 0), 0);
  const treffer = Math.round(
    verlauf.filter(eintrag => Number(eintrag.netto) > 0).length / verlauf.length * 1000,
  ) / 10;
  let spitze = werte[0], drawdown = 0;
  for (const wert of werte) {
    spitze = Math.max(spitze, wert);
    drawdown = Math.min(drawdown, wert - spitze);
  }
  const mitVorzeichen = wert => `${Number(wert) > 0 ? '+' : ''}${formatiere(wert, 0)} USD`;
  const rohMin = Math.min(...werte), rohMax = Math.max(...werte);
  const spanne = rohMax - rohMin;
  const rand = spanne > 0 ? spanne * 0.08 : Math.max(Math.abs(rohMax) * 0.01, 1);
  const min = rohMin - rand, max = rohMax + rand;
  const mitte = min + (max - min) / 2;
  return {
    kpis: [
      { label: 'BACKTEST KUMULIERT', wert: mitVorzeichen(gesamt) },
      { label: `FENSTER · ${verlauf.length} BACKTEST`, wert: mitVorzeichen(fensterNetto) },
      { label: 'TREFFERQUOTE FENSTER', wert: `${formatiere(treffer, 1)} %` },
      { label: 'MAX. DRAWDOWN FENSTER', wert: `${formatiere(Math.abs(drawdown), 0)} USD` },
    ],
    yAchse: [
      `${formatiere(max, 0)} USD`,
      `${formatiere(mitte, 0)} USD`,
      `${formatiere(min, 0)} USD`,
    ],
    xAchse: [
      verlauf[0],
      verlauf[Math.floor((verlauf.length - 1) / 2)],
      verlauf[verlauf.length - 1],
    ].map(eintrag => kurzZeit(eintrag.zeit) || 'ohne Zeit'),
  };
}

function pruefeHerkunft(panel) {
  const herkunft = panel.herkunft || '';
  pruefe(herkunft.includes('BACKTEST / VALIDIERUNG'),
    `Trade-Panel nennt die Datenherkunft nicht: «${herkunft}»`);
  pruefe(herkunft.includes('nicht aus dem Paper-Konto'),
    `Trade-Panel grenzt den Backtest nicht vom Paper-Konto ab: «${herkunft}»`);
  pruefe(herkunft.includes('Paper-Buchungen'),
    `Trade-Panel erklärt die offenen Paper-Positionen nicht: «${herkunft}»`);
  pruefe(panel.sectionAria.includes('Backtest-Trades')
    && panel.sectionAria.includes('Paper-Positionen'),
  `Trade-Marker-Aria nennt Backtest oder Paper-Positionen nicht: «${panel.sectionAria}»`);
  pruefe(panel.tag.includes('BACKTEST-TRADES'),
    `Trade-Marker-Tag nennt keine Backtest-Trades: «${panel.tag}»`);
  pruefe(!panel.tag.includes('GESCHLOSSEN'),
    `Trade-Marker-Tag verwendet weiterhin «GESCHLOSSEN»: «${panel.tag}»`);
}

function pruefeChart(panel, lern) {
  pruefeHerkunft(panel);
  const erwartet = erwarteteChartwerte(lern);
  pruefe(Boolean(erwartet), 'Chart: weniger als zwei Verlaufspunkte im Lernstand');
  pruefe(panel.kpis.length === 4, `Chart: ${panel.kpis.length} statt 4 KPI-Zellen`);
  erwartet.kpis.forEach((soll, index) => {
    const ist = panel.kpis[index] || {};
    pruefe(ist.label === soll.label,
      `KPI ${index + 1} heisst «${ist.label}» statt «${soll.label}»`);
    pruefe(ist.wert === soll.wert,
      `KPI «${soll.label}» zeigt «${ist.wert}» statt «${soll.wert}»`);
  });
  pruefe(panel.chartHoehe >= 170 && panel.chartHoehe <= 200.5,
    `Chart-Höhe ${panel.chartHoehe.toFixed(1)} px liegt nicht zwischen 170 und 200 px`);
  pruefe(panel.yAchse.length === 3, `Y-Achse hat ${panel.yAchse.length} statt 3 Werte`);
  pruefe(JSON.stringify(panel.yAchse) === JSON.stringify(erwartet.yAchse),
    `Y-Achse zeigt «${panel.yAchse.join(' · ')}» statt «${erwartet.yAchse.join(' · ')}»`);
  pruefe(panel.xAchse.length === 3, `Zeitachse hat ${panel.xAchse.length} statt 3 Werte`);
  pruefe(JSON.stringify(panel.xAchse) === JSON.stringify(erwartet.xAchse),
    `Zeitachse zeigt «${panel.xAchse.join(' · ')}» statt «${erwartet.xAchse.join(' · ')}»`);
  pruefe(panel.chartGrid === 3, `Chart zeichnet ${panel.chartGrid} statt 3 Gitterlinien`);
  const fenster = Math.min((lern.verlauf || []).length, 120);
  pruefe(panel.chartPunkte === fenster,
    `Chart zeichnet ${panel.chartPunkte} statt ${fenster} Fensterpunkte`);
  pruefe(panel.chartAria.includes(`letzten ${fenster} geschlossenen Validierungs-Trades`),
    `Chart-Aria nennt nicht die letzten ${fenster} geschlossenen Validierungs-Trades: «${panel.chartAria}»`);
  pruefe(/USD/.test(panel.chartAria),
    `Chart-Aria nennt USD nicht: «${panel.chartAria}»`);
  pruefe(panel.chartAria.includes('Backtest') && panel.chartAria.includes('Paper-Konto'),
    `Chart-Aria trennt Backtest und Paper-Konto nicht: «${panel.chartAria}»`);
  pruefe(panel.chartHinweis.includes('Jeder Punkt ist ein geschlossener Backtest-Trade'),
    `Chart-Hinweis erklärt die Punkte nicht als Backtest-Trades: «${panel.chartHinweis}»`);
  pruefe(panel.chartHinweis.includes('kein Trade des Paper-Kontos'),
    `Chart-Hinweis grenzt den Backtest nicht vom Paper-Konto ab: «${panel.chartHinweis}»`);
  pruefe(!panel.chartHinweis.includes('geschlossener Paper-Trade'),
    `Chart-Hinweis nennt Backtest-Trades weiterhin Paper-Trades: «${panel.chartHinweis}»`);
  const verlauf = (lern.verlauf || []).slice(-120);
  const erwarteteSymbole = new Map();
  for (const eintrag of verlauf) {
    const symbol = String(eintrag.symbol || '').trim();
    if (symbol) erwarteteSymbole.set(symbol, (erwarteteSymbole.get(symbol) || 0) + 1);
  }
  pruefe(panel.symbole.length === erwarteteSymbole.size,
    `Kürzelleiste zeigt ${panel.symbole.length} statt ${erwarteteSymbole.size} Instrumente`);
  for (const [symbol, anzahl] of erwarteteSymbole) {
    const chip = panel.symbole.find(eintrag => eintrag.kuerzel === symbol);
    pruefe(Boolean(chip), `Kürzelleiste enthält «${symbol}» nicht`);
    pruefe(chip.anzahl === String(anzahl),
      `Kürzel «${symbol}» zählt ${chip.anzahl} statt ${anzahl} Trades`);
  }
  const bestand = new Map();
  for (const eintrag of (lern.heatmap && lern.heatmap.werte) || []) {
    const symbol = String(eintrag.symbol || '').trim();
    if (symbol) bestand.set(symbol, (bestand.get(symbol) || 0) + (Number(eintrag.trades) || 0));
  }
  for (const symbol of (lern.heatmap && lern.heatmap.symbole) || []) {
    const kuerzel = String(symbol || '').trim();
    if (kuerzel && !bestand.has(kuerzel)) bestand.set(kuerzel, 0);
  }
  const weitere = [...bestand].filter(([symbol]) => !erwarteteSymbole.has(symbol));
  pruefe(panel.bestandSymbole.length === weitere.length,
    `Bestandsleiste zeigt ${panel.bestandSymbole.length} statt ${weitere.length} weitere Kürzel`);
  for (const [symbol, anzahl] of weitere) {
    const chip = panel.bestandSymbole.find(eintrag => eintrag.kuerzel === symbol);
    pruefe(Boolean(chip), `Bestandsleiste enthält «${symbol}» nicht`);
    pruefe(chip.anzahl === (anzahl ? String(anzahl) : ''),
      `Bestandskürzel «${symbol}» zählt ${chip.anzahl} statt ${anzahl ? anzahl : 'ohne Zahl'}`);
  }
}

async function tooltipAn(page, verlauf, index){
  await page.locator('.trade-chart').scrollIntoViewIfNeeded();
  const box = await page.locator('.trade-chart').boundingBox();
  pruefe(Boolean(box), 'Tooltip: Chart hat keine Bounding-Box');
  const relX = (6 + index / (verlauf.length - 1) * 608) / 620;
  await page.mouse.move(box.x + box.width * relX, box.y + box.height / 2);
  const symbol = verlauf[index].symbol;
  await page.waitForFunction(erwartet => {
    const tip = document.querySelector('.trade-tooltip');
    return Boolean(tip) && tip.classList.contains('is-visible')
      && (tip.innerText || '').includes(erwartet);
  }, symbol, { timeout: 5000 });
  return (await page.locator('.trade-tooltip').innerText()).replace(/\s+/g, ' ').trim();
}

async function pruefeTooltip(page, lern){
  const verlauf = (lern.verlauf || []).slice(-120);
  const kandidaten = ['US500', 'EURUSD']
    .map(symbol => ({ symbol, index: verlauf.findIndex(eintrag => String(eintrag.symbol).toUpperCase() === symbol) }))
    .filter(eintrag => eintrag.index >= 0);
  pruefe(kandidaten.length === 2,
    `Tooltip: erwartet US500 und EURUSD im Fenster, gefunden ${kandidaten.map(eintrag => eintrag.symbol).join(', ') || 'keine'}`);
  const texte = {};
  for (const { symbol, index } of kandidaten) {
    const text = await tooltipAn(page, verlauf, index);
    const trade = verlauf[index];
    const fremd = kandidaten.filter(eintrag => eintrag.symbol !== symbol && text.includes(eintrag.symbol));
    pruefe(fremd.length === 0,
      `Tooltip für ${symbol} nennt fremdes Kürzel ${fremd.map(eintrag => eintrag.symbol).join(', ')}: «${text}»`);
    pruefe(text.includes(trade.symbol), `Tooltip nennt das Kürzel «${trade.symbol}» nicht: «${text}»`);
    if (symbol === 'US500') pruefe(text.includes('S&P 500'), `Tooltip nennt den Marktnamen nicht: «${text}»`);
    pruefe(text.includes(trade.strategie), `Tooltip nennt die Strategie nicht: «${text}»`);
    pruefe(text.includes('USD') && text.includes('Kumuliert'),
      `Tooltip nennt Betrag oder kumulierten Wert nicht: «${text}»`);
    texte[symbol] = text;
  }
  console.log(`Trade-Tooltips OK: ${Object.values(texte).join(' || ')}`);
  return texte;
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

async function pruefeLeer(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const [api, lern] = await Promise.all([
      holeBericht(opts.urlLeer),
      holeLernstand(opts.urlLeer),
    ]);
    pruefe(api.length === 0, `Leerer Lauf liefert ${api.length} statt 0 Positionen`);
    await ladeStrategien(page, opts.urlLeer, 0);
    const panel = await leseTradePanel(page);
    pruefeChart(panel, lern);
    pruefe(panel.tag.includes('0 OFFEN'), `Leerer Lauf: Tag «${panel.tag}» nennt nicht 0 OFFEN`);
    pruefe(panel.leerText.includes('Keine offenen Paper-Positionen.'),
      `Leerer Zustand fehlt: «${panel.leerText}»`);
    pruefe(panel.leerText.includes('Paper-Takt eröffnet erst'),
      `Leerer Zustand erklärt die Eröffnungsbedingung nicht: «${panel.leerText}»`);
    pruefe(panel.zeilen.length === 0, `Leerer Lauf rendert ${panel.zeilen.length} Tabellenzeilen`);
    await ladeResearch(page, opts.urlLeer);
    const heat = await leseHeatmap(page);
    pruefeHeatmap(heat);
    pruefe(seitenfehler.length === 0, `Seitenfehler im Leerzustand: ${seitenfehler.join('; ')}`);
    console.log(`Trade-Panel leer OK: ${panel.tag} · ${panel.herkunft} · ${panel.leerText}`);
    return {
      offen: 0, zeilen: 0, tag: panel.tag, herkunft: true,
      heatmap: heat.heatTitle,
    };
  } finally {
    await page.close();
  }
}

async function pruefeLeerenChart(browser) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const seitenfehler = [];
  page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
  try {
    const [api, lern] = await Promise.all([
      holeBericht(opts.urlChart),
      holeLernstand(opts.urlChart),
    ]);
    pruefe(api.length === 0, `Chart-Leerfall liefert ${api.length} statt 0 Positionen`);
    pruefe(lern.verlauf.length === 1,
      `Chart-Leerfall hat ${lern.verlauf.length} statt 1 Verlaufspunkt`);
    pruefe(Number(lern.quellen?.trades) === 1,
      `Chart-Leerfall meldet ${lern.quellen?.trades} statt 1 Backtest-Trade`);
    await ladeLeerenChart(page, opts.urlChart);
    const panel = await leseTradePanel(page);
    pruefe(panel.tag.includes('1 BACKTEST-TRADES'),
      `Chart-Leerfall: Tag «${panel.tag}» nennt nicht 1 BACKTEST-TRADES`);
    pruefe(panel.tag.includes('0 OFFEN'), `Chart-Leerfall: Tag «${panel.tag}» nennt nicht 0 OFFEN`);
    pruefe(panel.herkunft.includes('BACKTEST / VALIDIERUNG'),
      `Chart-Leerfall nennt die Datenherkunft nicht: «${panel.herkunft}»`);
    pruefe(panel.sectionAria.includes('Backtest-Trades')
      && panel.sectionAria.includes('Paper-Positionen'),
    `Chart-Leerfall-Aria nennt Backtest oder Paper-Positionen nicht: «${panel.sectionAria}»`);
    pruefe(panel.leerText.includes('Keine offenen Paper-Positionen.'),
      `Chart-Leerfall zeigt den offenen Leerzustand nicht: «${panel.leerText}»`);
    pruefe(panel.chartLeerText.includes('Noch kein Backtest-Verlauf.'),
      `Chart-Leerfall zeigt nicht den Chart-Leertext: «${panel.chartLeerText}»`);
    pruefe(panel.chartLeerText.includes('geschlossenen Trades der Validierung'),
      `Chart-Leerfall erklärt die fehlende Linie nicht: «${panel.chartLeerText}»`);
    pruefe(!panel.hatChart, 'Chart-Leerfall rendert trotzdem ein Chart-SVG');
    pruefe(panel.kpis.length === 0,
      `Chart-Leerfall rendert ${panel.kpis.length} statt 0 KPI-Zellen`);
    pruefe(panel.zeilen.length === 0,
      `Chart-Leerfall rendert ${panel.zeilen.length} statt 0 Tabellenzeilen`);
    pruefe(seitenfehler.length === 0,
      `Seitenfehler im Chart-Leerfall: ${seitenfehler.join('; ')}`);
    console.log(`Chart-Leer OK: ${panel.tag} · ${panel.herkunft} · ${panel.chartLeerText}`);
    return { trades: 1, offen: 0, herkunft: true, leer: true, kpis: 0, chart: false };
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
    const [api, lern, index] = await Promise.all([
      holeBericht(opts.urlPositionen),
      holeLernstand(opts.urlPositionen),
      holeIndex(opts.urlPositionen),
    ]);
    pruefe(api.length === 2, `Belegter Lauf liefert ${api.length} statt 2 Positionen`);
    pruefe(lern.verlauf.length > 120,
      `Belegter Lauf hat nur ${lern.verlauf.length} statt mehr als 120 Verlaufspunkte`);
    pruefe(Number(lern.quellen?.trades) === 134,
      `Belegter Lauf meldet ${lern.quellen?.trades} statt 134 Backtest-Trades`);
    pruefe(index.cacheControl === 'no-cache',
      `HTML-Einstieg ist ohne «Cache-Control: no-cache»: «${index.cacheControl || 'fehlt'}»`);
    await ladeStrategien(page, opts.urlPositionen, api.length);
    const ressourcen = seitenRessourcen.join('\n');
    // Bei einer Erhöhung der Cache-Buster diese Erwartungen mitziehen: Der Test
    // prüft die gelieferte Kette exakt, nicht nur irgendeine Versionszahl.
    const erwarteteAssets = [
      [/\/static\/style\.css\?v=120(?![0-9])/, 'style.css?v=120'],
      [/\/static\/css\/raumschiff\.css\?v=112(?![0-9])/, 'raumschiff.css?v=112'],
      [/\/static\/js\/main\.js\?v=28(?![0-9])/, 'main.js?v=28'],
      [/\/static\/js\/ansichten\/strategien\.js\?v=5(?![0-9])/, 'strategien.js?v=5'],
      [/\/static\/js\/ansichten\/lernen\.js\?v=4(?![0-9])/, 'lernen.js?v=4'],
      [/\/static\/js\/ansichten\/research\.js\?v=5(?![0-9])/, 'research.js?v=5'],
      [/\/static\/js\/ansichten\/raumschiff\.js\?v=17(?![0-9])/, 'raumschiff.js?v=17'],
    ];
    for (const [muster, name] of erwarteteAssets) {
      pruefe(muster.test(ressourcen), `Asset ${name} wurde nicht in der erwarteten Version geladen`);
    }
    const panel = await leseTradePanel(page);
    pruefeChart(panel, lern);
    const tooltip = await pruefeTooltip(page, lern);
    const ohneZeit = lern.verlauf.filter(eintrag => !eintrag.zeit);
    pruefe(ohneZeit.length === 1,
      `Belegter Lauf hat ${ohneZeit.length} statt 1 Verlaufspunkt ohne Zeit`);
    pruefe(lern.verlauf[lern.verlauf.length - 1].zeit === '',
      'Belegter Lauf führt den zeitlosen Trade nicht am Ende des Verlaufs');
    pruefe(panel.xAchse[panel.xAchse.length - 1] === 'ohne Zeit',
      `Zeitachse endet auf «${panel.xAchse[panel.xAchse.length - 1]}» statt «ohne Zeit»`);
    pruefe(panel.tag.includes('134 BACKTEST-TRADES'),
      `Belegter Lauf: Tag «${panel.tag}» nennt nicht 134 BACKTEST-TRADES`);
    pruefe(panel.tag.includes('2 OFFEN'), `Belegter Lauf: Tag «${panel.tag}» nennt nicht 2 OFFEN`);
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
    pruefe(seitenfehler.length === 0, `Seitenfehler im belegten Zustand: ${seitenfehler.join('; ')}`);
    console.log(`Trade-Panel belegt OK: ${panel.tag} · ${panel.herkunft} · ${panel.zeilen.length} Zeilen · ${api.map(p => p.symbol).join(', ')} · Zeitachse ohne Zeit`);
    return {
      offen: api.length, zeilen: panel.zeilen.length, tag: panel.tag,
      herkunft: true, cacheKopf: true, assets: true, tooltip, heatmap: heat.heatTitle,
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
    const [api, lern] = await Promise.all([
      holeBericht(opts.urlPositionen),
      holeLernstand(opts.urlPositionen),
    ]);
    pruefe(api.length === 2, `1100-px-Lauf liefert ${api.length} statt 2 Positionen`);
    const erwarteteTrades = Number(lern.quellen?.trades);
    pruefe(Number.isInteger(erwarteteTrades) && erwarteteTrades > 120,
      `1100-px-Lauf erwartet mehr als 120 Backtest-Trades, API meldet ${erwarteteTrades}`);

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
    pruefe(ship.hudPnlLabel === 'BACKTEST-P&L (USD)',
      `HUD-P&L heisst «${ship.hudPnlLabel}» statt «BACKTEST-P&L (USD)»`);
    pruefe(ship.hudTradeLabel === `${erwarteteTrades} BACKTEST-TRADES`,
      `HUD-Trade-Zeile heisst «${ship.hudTradeLabel}» statt «${erwarteteTrades} BACKTEST-TRADES»`);
    pruefe(!ship.hudTradeLabel.includes('GESCHLOSSEN'),
      `HUD-Trade-Zeile verwendet weiterhin «GESCHLOSSEN»: «${ship.hudTradeLabel}»`);
    const hudPnlPasst = Boolean(ship.hudPnlLabelBreite)
      && ship.hudPnlLabelBreite.scrollWidth <= ship.hudPnlLabelBreite.clientWidth + 1;
    const hudTradePasst = Boolean(ship.hudTradeLabelBreite)
      && ship.hudTradeLabelBreite.scrollWidth <= ship.hudTradeLabelBreite.clientWidth + 1;
    pruefe(hudPnlPasst,
      `HUD-P&L-Label ist beschnitten: ${ship.hudPnlLabelBreite?.scrollWidth} px Inhalt bei ${ship.hudPnlLabelBreite?.clientWidth} px Breite`);
    pruefe(hudTradePasst,
      `HUD-Trade-Zeile ist beschnitten: ${ship.hudTradeLabelBreite?.scrollWidth} px Inhalt bei ${ship.hudTradeLabelBreite?.clientWidth} px Breite`);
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
      hudPnlPasst,
      hudTradePasst,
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
    const chartLeer = await pruefeLeerenChart(browser);
    const positionen = await pruefePositionen(browser);
    const breite1099 = await pruefe1099(browser);
    const breite1100 = await pruefe1100(browser);
    const ergebnis = {
      ok: true,
      pruefungen,
      herkunft: 'backtest-validierung',
      leer,
      chartLeer,
      positionen,
      breite1099,
      breite1100,
      heatmap: { prozent: true, hinweis: true, titel: true },
    };
    if (opts.ergebnis) {
      mkdirSync(dirname(opts.ergebnis), { recursive: true });
      writeFileSync(opts.ergebnis, JSON.stringify(ergebnis, null, 2) + '\n');
    }
    console.log(`Trade- und Lern-Panel-Browser-Test OK: ${pruefungen} Prüfungen, Datenherkunft Backtest/Validierung, Chart-Leer 1 Trade, leer + ${positionen.offen} offene Positionen, ohne Zeit in der belegten Kopie, Grenze 1099/1100 px`);
  } finally {
    await browser.close();
  }
}

main().catch(fehler => {
  console.error(fehler instanceof Error ? fehler.message : fehler);
  process.exit(1);
});
