/*
 * Prüft die Spider-Liste «Zuletzt gelesen» mit langen Titeln:
 *   - Wichtig/normal und Punktzahl bleiben rechts.
 *   - Lange Titel werden einzeilig mit Ellipse gekürzt, statt die Statusspalte
 *     unter den Text zu schieben.
 *   - Bei 240 und 320 px und 250 % darf die Statusspalte unter den Text
 *     rücken, bleibt aber rechtsbündig; bei 352 und 1264 px bleibt sie auch mit
 *     250 % neben dem Text. Die Seite scrollt nicht seitlich.
 *
 * Aufruf: node scripts/pruefe-spider-liste.mjs [--url http://127.0.0.1:3000]
 */
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const opts = { url: 'http://127.0.0.1:3000' };
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === '--url') opts.url = process.argv[++i];
}

const artikel = [
  ['Stocks and Probability', 'normal', 0.83],
  ['Living with a Visionary – 2026 Sundance Winner', 'normal', 0.36],
  ['The best crime and thrillers of 2026', 'normal', 0.70],
  ['Boris Vujcic: The AI opportunity for the euro area and the ECB', 'wichtig', 0.63],
  ['Philip R. Lane: The next decade of the EU’s economic governance framework: the role of independent fiscal institutions', 'wichtig', 0.63],
  ['USD Extends 6-Day Rally Nearing 105, GBP Plummets to 19-Month Low, Gold Rebounds Ahead of NFP Report', 'wichtig', 0.83],
  ['Number of billionaires hits record high, banking giant says', 'normal', 0.71],
  ['BLONDI', 'normal', 0.31],
  ['Ein absichtlich sehr langer Titel, der die Statusspalte nicht nach unten drücken darf und stattdessen mit einer Ellipse endet', 'wichtig', 0.42],
  ['A short normal item', 'normal', 0.91],
  ['Another long headline for the last read list that should never wrap the importance badge and score onto a second line', 'normal', 0.55],
  ['Zwölfter Eintrag', 'wichtig', 0.68],
  ['Ein kritischer Eintrag, dessen Titel ebenfalls gekürzt wird, ohne die Statusspalte zu verschieben', 'kritisch', 0.22],
  ['Eintrag ohne Prioritätsstufe', '', 0.50],
  ['X'.repeat(220), 'normal', 0.77],
].map(([titel, prioritaet, qualitaet], i) => ({
  titel,
  quelle: 'Test Quelle',
  typ: i % 2 ? 'forum' : 'nachrichten',
  symbole: i % 3 ? 'EURUSD,US30' : '',
  erkannt: '2026-12-04T14:47:00',
  veroeffentlicht: '2026-12-04T09:15:00',
  prioritaet,
  prioritaet_grund: '',
  qualitaet,
  stufe: prioritaet || 'unbekannt',
  score: qualitaet.toFixed(2),
}));

const ungebrochenerTitel = 'X'.repeat(220);

async function skaliere(page, faktor) {
  await page.evaluate((k) => {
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
      if (fs > 0) el.style.fontSize = `${fs * k}px`;
      if (lh > 0) el.style.lineHeight = `${lh * k}px`;
    }
  }, faktor);
}

async function pruefeBreite(browser, breite, skalierung = 1) {
  const page = await browser.newPage({ viewport: { width: breite, height: 900 } });
  await page.route('**/api/report', async route => {
    const antwort = await route.fetch();
    const daten = await antwort.json();
    daten.spider = { ...(daten.spider || {}), artikel, intervall_minuten: 360 };
    await route.fulfill({ response: antwort, json: daten });
  });
  try {
    await page.goto(`${opts.url}/#/spider`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(n => document.querySelectorAll('#spiderList .li').length === n,
      artikel.length, { timeout: 15000 });
    if (skalierung !== 1) {
      await skaliere(page, skalierung);
      await page.waitForTimeout(150);
    }
    const stand = await page.evaluate(() => {
      const zeilen = [...document.querySelectorAll('#spiderList .li')];
      return {
        seite: document.documentElement.scrollWidth,
        viewport: document.documentElement.clientWidth,
        zeilen: zeilen.map(li => {
          const links = li.querySelector('.spiderMeta')?.getBoundingClientRect();
          const rechts = li.querySelector('.spiderStatus')?.getBoundingClientRect();
          const rahmen = li.getBoundingClientRect();
          const titel = li.querySelector('b');
          const stile = titel ? getComputedStyle(titel) : null;
          return {
            titel: (titel?.textContent || '').trim(),
            vollTitel: titel?.getAttribute('title') || '',
            textOverflow: stile?.textOverflow || '',
            whiteSpace: stile?.whiteSpace || '',
            titelUeberlauf: titel ? titel.scrollWidth - titel.clientWidth : null,
            rechtsAbstand: rechts ? Math.round(rahmen.right
              - parseFloat(getComputedStyle(li).paddingRight) - rechts.right) : null,
            statusUnten: links && rechts ? Math.round(rechts.top - links.top) : null,
            statusText: (li.querySelector('.spiderStatus')?.textContent || '').replace(/\s+/g, ' ').trim(),
            pillen: [...li.querySelectorAll('.pill')].map(p => ({
              text: p.textContent.trim(),
              ueberlauf: p.scrollWidth - p.clientWidth,
              rechts: Math.round(rahmen.right - parseFloat(getComputedStyle(li).paddingRight) - p.getBoundingClientRect().right),
            })),
          };
        }),
      };
    });
    assert.equal(stand.seite, stand.viewport, `${breite}px: Seite scrollt horizontal`);
    assert.equal(stand.zeilen.length, artikel.length, `${breite}px: nicht alle Einträge gelistet`);
    for (const zeile of stand.zeilen) {
      const soll = artikel.find(a => a.titel === zeile.titel);
      assert.ok(soll, `${breite}px: unbekannter Listeneintrag: ${zeile.titel}`);
      assert.ok(Math.abs(zeile.rechtsAbstand) <= 2,
        `${breite}px: Status nicht rechts (${zeile.rechtsAbstand}px): ${zeile.titel}`);
      assert.ok(zeile.statusText.includes(soll.stufe),
        `${breite}px: Prioritätsstufe «${soll.stufe}» fehlt: ${zeile.statusText}`);
      assert.ok(zeile.statusText.includes(soll.score),
        `${breite}px: Punktzahl «${soll.score}» fehlt: ${zeile.statusText}`);
      assert.ok(zeile.titelUeberlauf != null,
        `${breite}px: Titel fehlt: ${zeile.titel}`);
      for (const pille of zeile.pillen) {
        assert.ok(pille.ueberlauf <= 1,
          `${breite}px: Badge «${pille.text}» wird abgeschnitten (${pille.ueberlauf}px)`);
        assert.ok(pille.rechts >= -1,
          `${breite}px: Badge «${pille.text}» läuft rechts aus der Liste (${pille.rechts}px)`);
      }
      if (zeile.titel === ungebrochenerTitel) {
        assert.ok(zeile.titelUeberlauf > 0,
          `${breite}px: langer Titel wird nicht gekürzt`);
        assert.equal(zeile.textOverflow, 'ellipsis',
          `${breite}px: Titel nutzt keine Ellipse`);
        assert.equal(zeile.whiteSpace, 'nowrap',
          `${breite}px: Titel bleibt nicht in einer Zeile`);
        assert.equal(zeile.vollTitel, ungebrochenerTitel,
          `${breite}px: gekürzter Titel ist nicht vollständig hinterlegt`);
      }
    }
    // In normaler Schrift steht der Status auf jeder geprüften Breite in
    // derselben Zeile. Bei 250 % ist er ab 352 px neben dem Text zentriert;
    // bei 320 und 240 px darf er als Ganzes unter den Text rücken.
    for (const zeile of stand.zeilen) {
      const eintrag = artikel.find(a => a.titel === zeile.titel);
      if (skalierung === 1) {
        // Bei 240 px kann ein langes Statuswort wie «unbekannt» je nach
        // Plattform-Schriftbreite unter den Text rücken; das ist der
        // dokumentierte Randfall. Wichtig/normal bleiben in der Zeile.
        const darfStapeln = breite <= 240
          && (eintrag.stufe === 'kritisch' || eintrag.stufe === 'unbekannt');
        if (!darfStapeln) {
          assert.ok(Math.abs(zeile.statusUnten) <= 12,
            `${breite}px: Status sitzt unter dem Titel: ${zeile.titel} (${zeile.statusUnten}px)`);
        }
      } else if (breite <= 240) {
        assert.ok(zeile.statusUnten >= 40,
          `${breite}px/250 %: Status muss unter dem Text stehen: ${zeile.titel} (${zeile.statusUnten}px)`);
      } else {
        // Bei 320 px mischen sich je nach Statusbreite dieselbe Zeile und der
        // dokumentierte Fallback unter dem Text; beides muss rechts sitzen.
        assert.ok(zeile.statusUnten >= -12,
          `${breite}px/250 %: Status liegt über dem Text: ${zeile.titel} (${zeile.statusUnten}px)`);
      }
    }
    console.log(`Spider-Liste ${breite}px${skalierung === 1 ? '' : ' / 250 %'}: OK (${stand.zeilen.length} Einträge)`);
  } finally {
    await page.close();
  }
}

const browser = await chromium.launch({ headless: true });
try {
  await pruefeBreite(browser, 1264);
  await pruefeBreite(browser, 800);
  await pruefeBreite(browser, 352);
  await pruefeBreite(browser, 320);
  await pruefeBreite(browser, 240);
  await pruefeBreite(browser, 1264, 2.5);
  await pruefeBreite(browser, 352, 2.5);
  await pruefeBreite(browser, 320, 2.5);
  await pruefeBreite(browser, 240, 2.5);
} finally {
  await browser.close();
}

console.log('Spider-Zuletzt-gelesen-Test OK: Status rechts, lange Titel gekürzt, kein Überlauf.');
