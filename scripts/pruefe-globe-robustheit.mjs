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
 *   - Die lokale Natural-Earth-Landdatei wird geladen; der Globus bleibt ohne
 *     externen Abruf.
 *   - Bei blockierter Landdatei bleibt die 2400-Punkte-Fallback-Kugel aktiv.
 *   - Kopfzeile, Fußzeile und HUD trennen Quellenkanäle von Meldungen.
 *   - Marktsymbole zählen nicht als Meldungen; das HUD weist sie separat aus.
 *   - Die Anzeige bleibt bei 360, 768, 1001, 1024, 1051 und 1221 px ohne
 *     Überlappung und Überlauf, auch mit langer Aktivitätsmeldung.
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
      { id: 'science', name: 'Scientific Research', count: 0, messages: 0, market_symbols: 0, color: '#9fb7ff', feed_configured: false },
      { id: 'news', name: 'News Intelligence', count: 6, messages: 6, market_symbols: 0, color: '#6fd9ff', feed_configured: true },
      { id: 'market', name: 'Market Intelligence', count: 2, messages: 0, market_symbols: 2, color: '#5fe0c8', feed_configured: true },
    ];
    globe.setData({
      sources: quellenTest,
      departments: [{
        id: 'D', name: 'Trading Floor', items: 3, agent_runs: 60,
        active_agents: 10, color: '#5fe0c8', active: true,
      }],
      nodes: [], edges: [], counts: {},
      activity: { label: 'TEST' }, window: { label: '24 h', short: '24 h' },
      generated_at: '2026-11-29T12:00:00+00:00',
    });
    await Promise.race([
      globe.landBereit,
      new Promise(resolve => setTimeout(resolve, 3000)),
    ]);
    const land = { geladen: globe.landGeladen, punkte: globe.kugel.length };
    const scienceRail = document.querySelector('#globeSources [data-node="source:science"]');
    const newsRail = document.querySelector('#globeSources [data-node="source:news"]');
    const marketRail = document.querySelector('#globeSources [data-node="source:market"]');
    const deptRail = document.querySelector('#globeDepartments [data-node="dept:D"]');
    const quellen = {
      scienceLabel: scienceRail?.querySelector('.globe-rail-name small')?.textContent || '',
      scienceCount: scienceRail?.querySelector('.globe-rail-count-number')?.textContent.trim() || '',
      newsLabel: newsRail?.querySelector('.globe-rail-name small')?.textContent || '',
      newsCount: newsRail?.querySelector('.globe-rail-count-number')?.textContent.trim() || '',
      marketNumber: marketRail?.querySelector('.globe-rail-count-number')?.textContent.trim() || '',
      marketSymbols: marketRail?.querySelector('.globe-rail-count small')?.textContent.trim() || '',
    };
    const abteilung = {
      count: deptRail?.querySelector('.globe-rail-count-number')?.textContent.trim() || '',
      klein: deptRail?.querySelector('.globe-rail-count small')?.textContent.trim() || '',
      titel: deptRail?.getAttribute('title') || '',
      kopf: document.querySelector('.globe-rail-right .globe-rail-head span')?.textContent.trim() || '',
      kopfZahl: document.getElementById('globeDeptTotal')?.textContent.trim() || '',
      kopfTitel: document.getElementById('globeDeptTotal')?.getAttribute('title') || '',
      tabindex: deptRail?.getAttribute('tabindex') || '',
      rolle: deptRail?.getAttribute('role') || '',
    };
    deptRail?.click();
    const detailNachKlick = {
      hidden: document.getElementById('globeDetail')?.hidden,
      text: document.getElementById('globeDetail')?.textContent.replace(/\s+/g, ' ').trim() || '',
    };
    const einheiten = {
      railHead: document.querySelector('.globe-rail-head span')?.textContent.trim() || '',
      railFoot: document.querySelector('.globe-rail-foot')?.textContent.replace(/\s+/g, ' ').trim() || '',
      sourceTotal: document.getElementById('globeSourceTotal')?.textContent.trim() || '',
      sourceCount: document.getElementById('globeSourceCount')?.textContent.trim() || '',
      messageCount: document.getElementById('globeMessageCount')?.textContent.trim() || '',
      sourceCountTop: document.getElementById('globeSourceCountTop')?.textContent.trim() || '',
      messageCountTop: document.getElementById('globeMessageCountTop')?.textContent.trim() || '',
      marketCountTop: document.getElementById('globeMarketCountTop')?.textContent.trim() || '',
      hudLabels: [...document.querySelectorAll('.globe-hud-stats small')]
        .map(el => el.textContent.trim()),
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
      land,
      quellen,
      abteilung,
      detailNachKlick,
      einheiten,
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
  pruefe(stand.land.geladen && stand.land.punkte >= 1000,
    `Lokale Landdaten geladen: ${stand.land.punkte} Punkte.`);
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
  pruefe(stand.quellen.newsCount === '6',
    `Quelle mit Feed zeigt «${stand.quellen.newsCount}» statt «6».`);
  pruefe(stand.quellen.marketNumber === '0' && stand.quellen.marketSymbols === '2 Marktsymbole',
    `Marktzeile zeigt «${stand.quellen.marketNumber}» Meldungen und «${stand.quellen.marketSymbols}».`);
  pruefe(stand.abteilung.count === '3' && stand.abteilung.klein === '',
    `Abteilungszeile zeigt «${stand.abteilung.count}» Einträge ohne separate Laufzeile.`);
  pruefe(stand.abteilung.kopf === 'ABTEILUNGEN · EINTRÄGE',
    `Abteilungsleiste ist als «Einträge» ausgewiesen («${stand.abteilung.kopf}»).`);
  pruefe(stand.abteilung.kopfZahl === '3'
    && stand.abteilung.kopfTitel.includes('1 Abteilung · 3 Einträge'),
  `Kopfzahl summiert die Einträge («${stand.abteilung.kopfZahl}», «${stand.abteilung.kopfTitel}»).`);
  pruefe(stand.abteilung.tabindex === '0' && stand.abteilung.rolle === 'button'
    && stand.detailNachKlick.hidden === false
    && stand.detailNachKlick.text.includes('Trading Floor')
    && stand.detailNachKlick.text.includes('3') && stand.detailNachKlick.text.includes('60'),
  `Abteilungszeile öffnet per Klick das Detail mit Einträgen, Agenten und Läufen («${stand.detailNachKlick.text}»).`);
  pruefe(stand.abteilung.titel.includes('3 Einträge im Zeitraum 24 h')
    && stand.abteilung.titel.includes('10 aktive Agenten'),
  `Abteilungs-Tooltip nennt Einträge, Läufe und aktive Agenten («${stand.abteilung.titel}»).`);
  pruefe(stand.einheiten.railHead === 'QUELLENKANÄLE',
    `Kopfzeile nennt «${stand.einheiten.railHead}» statt «QUELLENKANÄLE».`);
  pruefe(stand.einheiten.sourceTotal === '3' && stand.einheiten.messageCount === '6',
    `Kopfzeile zählt ${stand.einheiten.sourceTotal} Kanäle; die Meldungssumme beträgt ${stand.einheiten.messageCount}.`);
  pruefe(stand.einheiten.railFoot === '3 Kanäle · 6 Meldungen',
    `Fußzeile zeigt «${stand.einheiten.railFoot}» statt «3 Kanäle · 6 Meldungen».`);
  pruefe(stand.einheiten.sourceCountTop === '3' && stand.einheiten.messageCountTop === '6'
    && stand.einheiten.marketCountTop === '2',
  `HUD zeigt ${stand.einheiten.sourceCountTop} Kanäle, ${stand.einheiten.messageCountTop} Meldungen und ${stand.einheiten.marketCountTop} Marktsymbole.`);
  pruefe(stand.einheiten.hudLabels.includes('KANÄLE')
    && stand.einheiten.hudLabels.includes('MELDUNGEN')
    && stand.einheiten.hudLabels.includes('SYMBOLE'),
  `HUD-Labels: ${stand.einheiten.hudLabels.join(', ')}.`);

  const quellenResponsiv = [
    { id: 'news', name: 'News Intelligence', count: 6, messages: 6, market_symbols: 0, color: '#6fd9ff' },
    { id: 'market', name: 'Market Intelligence', count: 2, messages: 0, market_symbols: 2, color: '#5fe0c8' },
    { id: 'science', name: 'Scientific Research', count: 2, messages: 2, market_symbols: 0, color: '#9fb7ff' },
    { id: 'books', name: 'Books & Publications', count: 2, messages: 2, market_symbols: 0, color: '#c6a8ff' },
    { id: 'video', name: 'Video Intelligence', count: 2, messages: 2, market_symbols: 0, color: '#ff9e8a' },
    { id: 'macro', name: 'Economic Data', count: 0, messages: 0, market_symbols: 0, color: '#e8c46a' },
    { id: 'external', name: 'External Research', count: 2, messages: 2, market_symbols: 0, color: '#83e6b0' },
  ];
  const globeAntwort = {
    schema: 1,
    window: { key: '24h', label: '24 Stunden', short: '24 h', detail: '24 h' },
    mode: 'live', demo: false, demo_hinweis: null,
    generated_at: '2026-11-30T12:00:00+00:00',
    sources: quellenResponsiv.map((q, slot) => ({
      ...q, slot, short: q.id, hint: '', active: true, status: 'aktiv',
      feed_configured: true, last_seen: '2026-11-30T11:00:00+00:00',
    })),
    departments: [], nodes: [], edges: [], flows: [], legend: [],
    counts: { nodes: 0, edges: 0, articles: 14, markets: 2 },
    activity: {
      label: 'AKTIV', state: 'aktiv',
      detail: '14 neue Informationen · 3 Agentenläufe · 2 Ereignisse in 24 h – '
        + 'Quellenprüfung, Marktbeobachtung und Routing abgeschlossen',
    },
  };
  await page.route('**/api/globe*', route => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify(globeAntwort),
  }));
  await page.goto(`${opts.url}/?pruefung=globe-responsiv#/globe`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#v-globe:not([hidden])', { state: 'visible' });
  await page.waitForFunction(() => document.querySelectorAll('#globeSources .globe-rail-item').length === 7);

  const responsiv = [];
  for (const breite of [360, 768, 1001, 1024, 1051, 1221]) {
    await page.setViewportSize({ width: breite, height: 1200 });
    await page.waitForTimeout(120);
    const messung = await page.evaluate(() => {
      const rechteck = el => {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return { x: r.x, y: r.y, right: r.right, bottom: r.bottom, width: r.width, height: r.height };
      };
      const schneidet = (a, b) => Boolean(a && b
        && !(a.right <= b.x || a.x >= b.right || a.bottom <= b.y || a.y >= b.bottom));
      const stage = document.querySelector('#globeStage');
      const panel = document.querySelector('#globePanel');
      const hud = document.querySelector('.globe-hud-stats');
      const activity = document.querySelector('.globe-hud-top');
      const rail = document.querySelector('.globe-rail');
      const foot = document.querySelector('.globe-rail-foot');
      const marketRail = document.querySelector('#globeSources [data-node="source:market"]');
      const stats = [...hud.querySelectorAll(':scope > span')].map(el => ({
        label: el.querySelector('small')?.textContent.trim() || '',
        value: el.querySelector('b')?.textContent.trim() || '',
        rect: rechteck(el),
      }));
      const stageRect = rechteck(stage);
      const hudRect = rechteck(hud);
      const activityRect = rechteck(activity);
      const railRect = rechteck(rail);
      const footRect = rechteck(foot);
      const panelRect = rechteck(panel);
      const footStil = foot ? getComputedStyle(foot) : null;
      return {
        viewport: innerWidth,
        stage: stageRect,
        hud: hudRect,
        activity: activityRect,
        hudLabels: stats.map(s => s.label),
        hudWerte: Object.fromEntries(stats.map(s => [s.label, s.value])),
        hudWithinStage: Boolean(hudRect && stageRect
          && hudRect.x >= stageRect.x - 1 && hudRect.right <= stageRect.right + 1
          && hudRect.y >= stageRect.y - 1 && hudRect.bottom <= stageRect.bottom + 1),
        hudActivityOverlap: schneidet(hudRect, activityRect),
        statsOverlap: stats.some((s, i) => stats.slice(i + 1).some(t => schneidet(s.rect, t.rect))),
        panelOverflow: Boolean(panelRect && (panelRect.left < -1 || panelRect.right > innerWidth + 1)),
        railOverflow: Boolean(railRect && rail && rail.scrollWidth > rail.clientWidth + 1),
        foot: {
          display: footStil ? footStil.display : 'fehlt',
          text: foot ? foot.textContent.replace(/\s+/g, ' ').trim() : '',
          clipped: Boolean(foot && foot.scrollWidth > foot.clientWidth + 1),
          withinRail: Boolean(footRect && railRect
            && footRect.x >= railRect.x - 1 && footRect.right <= railRect.right + 1),
        },
        marketNumber: marketRail?.querySelector('.globe-rail-count-number')?.textContent.trim() || '',
        marketSymbols: marketRail?.querySelector('.globe-rail-count small')?.textContent.trim() || '',
      };
    });
    responsiv.push(messung);
    pruefe(messung.hudLabels.includes('KANÄLE')
      && messung.hudLabels.includes('MELDUNGEN')
      && messung.hudLabels.includes('SYMBOLE'),
    `${breite}px HUD-Labels: ${messung.hudLabels.join(', ')}.`);
    pruefe(messung.hudWerte.KANÄLE === '7' && messung.hudWerte.MELDUNGEN === '14'
      && messung.hudWerte.SYMBOLE === '2',
    `${breite}px HUD-Werte: ${messung.hudWerte.KANÄLE} Kanäle, ${messung.hudWerte.MELDUNGEN} Meldungen, ${messung.hudWerte.SYMBOLE} Marktsymbole.`);
    pruefe(messung.hudWithinStage && !messung.hudActivityOverlap && !messung.statsOverlap,
      `${breite}px HUD bleibt in der Bühne und überlagert weder Aktivität noch eigene Werte `
      + `(in Bühne: ${messung.hudWithinStage}, Aktivität: ${messung.hudActivityOverlap}, `
      + `Werte: ${messung.statsOverlap}).`);
    pruefe(!messung.panelOverflow && !messung.railOverflow,
      `${breite}px Quellenleiste und Panel laufen nicht horizontal über.`);
    pruefe(messung.marketNumber === '0' && messung.marketSymbols === '2 Marktsymbole',
      `${breite}px Marktzeile: ${messung.marketNumber} Meldungen, ${messung.marketSymbols}.`);
    if (breite >= 1000) {
      pruefe(messung.foot.display !== 'none', `${breite}px Fußzeile ist sichtbar.`);
      pruefe(messung.foot.text === '7 Kanäle · 14 Meldungen',
        `${breite}px Fußzeile: «${messung.foot.text}».`);
      pruefe(!messung.foot.clipped && messung.foot.withinRail,
        `${breite}px Fußzeile bleibt vollständig in der Quellenleiste.`);
    } else {
      pruefe(messung.foot.display === 'none',
        `${breite}px Fußzeile ist wie vorgesehen ausgeblendet; das HUD trägt die Einheiten.`);
    }
  }

  // Eigene Seite, damit die blockierte Landdatei nicht aus dem HTTP-Cache der Hauptseite kommt.
  const fallbackPage = await browser.newPage();
  await fallbackPage.route('**/static/data/world-land.json*', route => route.abort());
  await fallbackPage.goto(`${opts.url}/?pruefung=globe-robustheit-fallback#/overview`, { waitUntil: 'domcontentloaded' });
  const fallback = await fallbackPage.evaluate(async () => {
    const stage = document.createElement('div');
    stage.style.cssText = 'position:absolute;left:-10000px;top:0;width:280px;height:280px;';
    stage.innerHTML = '<canvas id="globeCanvas" style="width:100%;height:100%;display:block"></canvas>';
    document.body.appendChild(stage);
    const mod = await import('/static/globe2d.js?pruefung=globe-robustheit-fallback');
    const globe = new mod.IntelligenceGlobe(stage);
    await Promise.race([
      globe.landBereit,
      new Promise(resolve => setTimeout(resolve, 3000)),
    ]);
    const canvas = stage.querySelector('#globeCanvas');
    const ergebnis = {
      geladen: globe.landGeladen,
      punkte: globe.kugel.length,
      canvasBreite: canvas.width,
      canvasHoehe: canvas.height,
    };
    stage.remove();
    return ergebnis;
  });
  await fallbackPage.close();
  pruefe(!fallback.geladen && fallback.punkte === 2400
    && fallback.canvasBreite > 0 && fallback.canvasHoehe > 0,
  `Fallback bei blockierter Landdatei: ${fallback.punkte} Punkte, Canvas ${fallback.canvasBreite}x${fallback.canvasHoehe}.`);

  if (opts.ergebnis) {
    mkdirSync(dirname(opts.ergebnis), { recursive: true });
    writeFileSync(opts.ergebnis, JSON.stringify({ ok: true, pruefungen, ...stand, fallback, responsiv }, null, 2));
  }
  console.log(`\n${pruefungen} Prüfungen bestanden.`);
} catch (fehler) {
  console.error(`FEHLER: ${fehler.message}`);
  process.exitCode = 1;
} finally {
  if (browser) await browser.close();
}
