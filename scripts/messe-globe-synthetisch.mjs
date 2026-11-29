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
 *   - Zoom: Dauer eines Wheel-Ereignisses bis zum fertigen Frame.
 *
 * Die Zeiten sind CPU-/Canvas-Zeiten im Headless-Chromium. Der Compositor
 * und echte Geräte sind nicht enthalten.
 *
 * Aufruf:
 *   node scripts/messe-globe-synthetisch.mjs [--url http://127.0.0.1:3000]
 *     [--breiten 390,1100] [--dprs 1,2] [--groessen 14,50,100,200,400,800]
 *     [--wiederholungen 80] [--interaktionen 50] [--ergebnis DATEI]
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
  else if (argv[i] === '--ergebnis') opts.ergebnis = argv[++i];
  else if (argv[i] === '--hilfe' || argv[i] === '-h') {
    console.log('Aufruf: node scripts/messe-globe-synthetisch.mjs [--url URL] [--breiten 390,1100] [--dprs 1,2] [--groessen 14,50,100,200,400,800] [--wiederholungen 80] [--interaktionen 50] [--ergebnis DATEI]');
    console.log('Die Grössen werden numerisch sortiert. Die 8-ms-Grenze gilt erst ab mindestens zwei aufeinanderfolgenden Grössen >8 ms, alle grösseren ebenfalls >8.');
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

// Die Reihenfolge der CLI-Argumente darf die Messmatrix und die Auswertung
// nicht verändern. Gleiche Werte werden nur einmal gemessen.
opts.breiten = [...new Set(opts.breiten)].sort((a, b) => a - b);
opts.dprs = [...new Set(opts.dprs)].sort((a, b) => a - b);
opts.groessen = [...new Set(opts.groessen)].sort((a, b) => a - b);

function quantil(werte, p) {
  if (!werte.length) return 0;
  const sortiert = [...werte].sort((a, b) => a - b);
  return sortiert[Math.min(sortiert.length - 1, Math.ceil(sortiert.length * p) - 1)];
}

function runde(wert) {
  return Math.round(wert * 100) / 100;
}

function statistik(werte) {
  const summe = werte.reduce((a, b) => a + b, 0);
  return {
    mittel: runde(summe / Math.max(1, werte.length)),
    median: runde(quantil(werte, 0.5)),
    p95: runde(quantil(werte, 0.95)),
    max: runde(Math.max(...werte)),
  };
}

const MIN_BESTAETIGUNGEN = 2;

/**
 * Sucht nicht den ersten p95-Ausreisser, sondern den Beginn eines stabilen
 * Suffixes: mindestens zwei aufeinanderfolgende gemessene Grössen müssen über
 * 8 ms liegen, und alle grösseren Messpunkte ebenfalls. Der letzte Messpunkt
 * davor begrenzt den Übergangsbereich nach unten.
 */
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
            const ereignis = (typ, cx, buttons) => new PointerEvent(typ, {
              bubbles: true,
              cancelable: true,
              pointerId: 1,
              pointerType: 'mouse',
              isPrimary: true,
              button: 0,
              buttons,
              clientX: cx,
              clientY: y,
            });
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
        };
      });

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
          zeichnen: statistik(roh.zeichnen),
          ziehen: statistik(roh.ziehen),
          zoom: statistik(roh.zoom),
        };
        ergebnis.ueber8 = {
          zeichnen: ergebnis.zeichnen.p95 > 8,
          ziehen: ergebnis.ziehen.p95 > 8,
          zoom: ergebnis.zoom.p95 > 8,
        };
        ergebnisse.push(ergebnis);

        const marke = Object.values(ergebnis.ueber8).some(Boolean) ? ' *' : '';
        console.log(
          `[TESTDATEN] ${String(anzahl).padStart(4)} Knoten (${String(graph.knotenGesamt).padStart(4)} gesamt, `
          + `${String(graph.kanten).padStart(4)} Kanten) · dpr ${stand.dpr} (angefordert ${dpr}) · ${breite}px · Canvas ${stand.internBreite}x${stand.internHoehe}: `
          + `Zeichnen p95 ${ergebnis.zeichnen.p95} ms, `
          + `Ziehen p95 ${ergebnis.ziehen.p95} ms, `
          + `Zoom p95 ${ergebnis.zoom.p95} ms${marke}`,
        );
      }

      await context.close();
    }
  }

  const grenzen = {};
  for (const feld of ['zeichnen', 'ziehen', 'zoom']) {
    grenzen[feld] = [];
    for (const breite of opts.breiten) {
      for (const dpr of opts.dprs) {
        grenzen[feld].push({
          breite,
          dpr,
          dprGemessen: [...new Set(
            ergebnisse
              .filter(e => e.breite === breite && e.dprAngefordert === dpr)
              .map(e => e.dpr),
          )],
          ...robusteGrenze(
            ergebnisse,
            e => e.breite === breite && e.dprAngefordert === dpr,
            feld,
          ),
        });
      }
    }
  }

  console.log('\n8-ms-Grenze (belastbar erst ab mindestens zwei aufeinanderfolgenden Grössen >8 ms, alle grösseren ebenfalls):');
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
      console.log(`    ${eintrag.breite}px / dpr ${eintrag.dpr}: ${text}; p95 ${roh}`);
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
        testdaten: true,
        datenquelle: 'synthetisch',
        minBestaetigungen: MIN_BESTAETIGUNGEN,
        hinweis: 'TESTDATEN: synthetische Daten, direkte _zeichnen()- und Ereigniszeiten ohne Compositor.',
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
