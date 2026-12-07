#!/usr/bin/env node
/**
 * Prüflauf für 250 % Textskalierung im Orakel-Dashboard.
 *
 * Für jede Ansicht werden die berechneten Schriftgrössen und Zeilenhöhen in
 * `main` mit 2,5 multipliziert — so wie es eine Browser-Textskalierung tut.
 * Danach wird geprüft, ob Inhalte seitlich aus ihrem Kasten oder aus dem
 * Viewport laufen. Tabellen werden zusätzlich mit langen deutschen Komposita
 * belastet und als Karten geprüft. Im Spider-Tab rendert der Lauf
 * deterministische Claim-Metadaten samt Widerspruchsgrund, Sicherheit,
 * normalisierten Vergleichswerten und beteiligten Quellen und prüft deren
 * horizontale Grenzen.
 *
 * Voraussetzung: laufendes Dashboard mit Daten, z. B.:
 *   cp seed/orakel-seed.db /tmp/orakel-text250.db
 *   ORAKEL_DB_PFAD=/tmp/orakel-text250.db python -m orakel serve --port 3000
 *   npm ci --prefix scripts && npm --prefix scripts exec playwright install chromium
 *   node scripts/pruefe-text250.mjs
 *
 * Optionen:
 *   --url <adresse>        Standard http://127.0.0.1:3000
 *   --breiten 360,320,280  Standard 360,320,280
 *   --ansichten lab,kb     Standard alle zwölf Ansichten
 *   --ohne-tabellen        Nur Seitenüberläufe prüfen, Tabellen überspringen
 *   --bilder <verzeichnis> Schreibt bei Befunden je Ansicht und Breite Screenshot und HTML
 *   Die Seite samt Kopf und Navigation wird zusätzlich bei 240 px auf Umbruch
 *   und horizontalen Überlauf geprüft.
 *   --bild-praefix <name>  Gibt Screenshots und HTML einen eindeutigen Namenspräfix
 *   --ergebnis <json>      Schreibt das maschinenlesbare Text250-Ergebnis
 *   --selbsttest-cluster   Prüft mehrere gleichzeitige Cluster-Fehler und eindeutige Screenshotnamen
 *   --selbsttest-agent      Prüft einen fehlenden Agenten samt Screenshotpfad
 *
 * Zusätzlich wird die Kopfzeile bei 1024 px auf horizontalen Überlauf und
 * einen sichtbaren «Lauf starten»-Button geprüft. Bei 1440 px wird die
 * kompakte Abteilungslegende auf vollständige, überlauffreie Darstellung
 * geprüft. Der Auto-Refresh der Lab-Kurve wird über eine echte
 * /api/report-Antwort mit HTTP 200 und getrennten Kopf- und Datenmarkern
 * geprüft; Fokus, Tooltip, Live-Region und Zeiger müssen unverändert bleiben.
 * Ein Negativtest blockiert den Acht-Sekunden-Aufruf und erzwingt ein Re-Render:
 * Beide Fehlerbilder muss der Guard melden, sonst ist er wirkungslos. Zusätzliche
 * Regressionstests fokussieren einen Lab-Knopf und ein ausgeblendetes Lab; in
 * beiden Fällen muss der Auto-Refresh weiter rendern.
 */

import { appendFileSync, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { chromium } from 'playwright';

const LANGS = 'Donaudampfschifffahrtsgesellschaftskapitänsmützenhalterungsverordnung';
const LANGES_LABEL = 'Bevölkerungsentwicklungsprognoseberechnungsgrundlagenverordnung';
const STANDARD_ANSICHTEN = ['overview', 'risk', 'lab', 'strat', 'research', 'globe', 'betrieb', 'ship', 'spider', 'kb', 'agents', 'konf'];

/* #/spider zeigt vier Unteransichten als Reiter. Gemessen wird jeder Reiter
   einzeln, weil ein verborgener Reiter keine Geometrie hat. Fehlt die
   Reiterleiste, bleibt es beim alten Verhalten (nur die sichtbare Ansicht). */
const SPIDER_REITER = ['ueberblick', 'crawler', 'analyse', 'auftraege'];

async function oeffneSpiderReiter(page, reiter) {
  const knopf = page.locator(`#spiderTabs [data-spider-tab="${reiter}"]`);
  if (!(await knopf.count())) return false;
  await knopf.click();
  await page.waitForTimeout(120);
  return true;
}
// Der Lab-Refresh-Test läuft als eigener 360px/lab-Lauf, unabhängig von
// Reihenfolge oder Inhalt von --breiten.
const LAB_FOKUS_BREITE = 360;
const WARTEZEIT = {
  overview: 300, risk: 350, lab: 400, strat: 500, research: 500, globe: 1300,
  betrieb: 750, ship: 1500, spider: 650, kb: 1500, agents: 500, konf: 500,
};
const ERGEBNIS_SCHEMA = 'text250-result.v2';
const STEUER_SELECTOR = 'button, a[href], summary, select, textarea, input';
const BAUSTEIN_SELECTOR = '.panel, .card, .kpi, .head, .tabs, .side, .top';
const ergebnisFaelle = new Map();

/**
 * Hält das maschinenlesbare Ergebnis unabhängig von den Log-Zählern. Die IDs
 * werden aus dem Pflichtmanifest in scripts/text250-required-checks.json
 * referenziert; CI wertet diese IDs aus, nicht die Zeilen im Klartextlog.
 */
function meldeFall(id, bestanden, details = '') {
  const status = bestanden === 'skipped' ? 'skipped' : bestanden ? 'passed' : 'failed';
  const eintrag = { id, status };
  if (status !== 'passed' && details) eintrag.details = details;
  ergebnisFaelle.set(id, eintrag);
}

/**
 * Schreibt Fälle und tatsächliche Zähler. Das Pflichtmanifest in
 * scripts/text250-required-checks.json nennt die erwarteten Zähler je Profil;
 * CI vergleicht beide Werte und scheitert auch an unerwarteten Skips.
 */
function schreibeErgebnis(opts, zaehler = {}) {
  if (!opts.ergebnis) return;
  const faelle = [...ergebnisFaelle.values()].sort((a, b) => a.id.localeCompare(b.id));
  const daten = {
    schema: ERGEBNIS_SCHEMA,
    generated_at: new Date().toISOString(),
    source_commit: process.env.GITHUB_SHA || null,
    url: opts.url,
    breiten: opts.breiten,
    ansichten: opts.ansichten,
    cases: faelle,
    counters: zaehler,
    summary: {
      total: faelle.length,
      passed: faelle.filter(fall => fall.status === 'passed').length,
      failed: faelle.filter(fall => fall.status === 'failed').length,
      skipped: faelle.filter(fall => fall.status === 'skipped').length,
    },
  };
  mkdirSync(dirname(opts.ergebnis), { recursive: true });
  writeFileSync(opts.ergebnis, JSON.stringify(daten, null, 2) + '\n');
  console.log(`Ergebnis geschrieben: ${opts.ergebnis} (${daten.summary.passed}/${daten.summary.total} Fälle bestanden)`);
}

// Deterministische Browser-Testdaten für die Claim-Karte. Der Seed enthält
// keine Claims; die Daten werden nur im Browser gerendert und nie in SQLite
// geschrieben. Die langen Metadaten belasten die schmalen Viewports.
const CLAIM_TESTDATEN = {
  claims: {
    top: [
      {
        id: 900001,
        kernaussage: 'Test-Claim: Die Inflation sinkt im Juli 2026, falls die Konjunktur nicht einbricht.',
        thema: 'makro',
        quellen: 2,
        belege: 3,
        zeitraum: '2026-07',
        bedingung: 'falls die Konjunktur nicht einbricht und die Notenbank den Kurs bestätigt',
        sicherheit: 0.8,
        status: 'widersprüchlich',
        bestaetigungsgrad: 0.42,
      },
      {
        id: 900002,
        kernaussage: 'Test-Claim ohne Bedingung mit einem langen Titel für den schmalen Viewport',
        thema: 'markt',
        quellen: 1,
        belege: 1,
        zeitraum: '',
        bedingung: '',
        sicherheit: 0.9,
        status: 'teilweise',
        bestaetigungsgrad: 0.55,
      },
    ],
    widersprueche: [{
      claim_id: 900001,
      grund: 'Richtung steigt gegen sinkt (Bedingung gegen unbedingte Aussage)',
      sicherheit: 0.7,
      quelle_a: 'a.example',
      quelle_b: 'b.example',
    }, {
      claim_id: 900001,
      grund: 'Abweichender Zahlenwert bei gleicher Einheit',
      sicherheit: 0.65,
      quelle_a: 'c.example',
      quelle_b: 'd.example',
      wert_a_bp: 450,
      wert_b_bp: 440,
    }],
    statistik: {
      gesamt: 2,
      belege: 4,
      nach_status: { bestätigt: 0, teilweise: 1, widersprüchlich: 1 },
      widersprueche: 2,
    },
  },
  reputation: [],
};

// Zusätzliche Daten für den Umbruchtest mit bewusst überlangen Quellenhosts.
// Sie werden ebenfalls nur im Browser gerendert; die normalen Claim-Erwartungen
// bleiben unverändert.
const LANGHOST_114 = 'quellenhostohnebindestrichundohnepunkt'.repeat(3);
let langhost114Pruefungen = 0;
const LANGE_QUELLEN_TESTDATEN = JSON.parse(JSON.stringify(CLAIM_TESTDATEN));
for (const [index, widerspruch] of LANGE_QUELLEN_TESTDATEN.claims.widersprueche.entries()) {
  widerspruch.quelle_a = index === 0
    ? 'sehr-lange-quellen-domain-mit-vielen-segmenten.nachrichtenagentur.example.com'
    : 'a'.repeat(140) + '.example.net';
  widerspruch.quelle_b = 'noch-laengere-quellen-domain-mit-subdomain-und-hyphen.nachrichtenarchiv.example.org';
}
// Zusätzliche Fälle mit genau einem sehr langen Host und einer kurzen
// Gegenseite. Sie belasten die Zeile bei 280 und 320 px unabhängig vom
// bisherigen Langhost-Paar.
LANGE_QUELLEN_TESTDATEN.claims.widersprueche.push({
  claim_id: 900001,
  grund: 'Einzelner sehr langer Host gegen kurze Quelle',
  sicherheit: 0.6,
  quelle_a: 'ein-sehr-langer-hostname-mit-vielen-subdomains-und-hyphen.nachrichtenagentur.example.net',
  quelle_b: 'kurz.example',
});
// Extremfall ohne jeden Punkt oder Bindestrich: Der Host darf nur an
// beliebigen Zeichen umbrechen, nicht an DNS-Trennern.
LANGE_QUELLEN_TESTDATEN.claims.widersprueche.push({
  claim_id: 900001,
  grund: 'Host ohne Punkt oder Bindestrich gegen kurze Quelle',
  sicherheit: 0.6,
  quelle_a: LANGHOST_114,
  quelle_b: 'kurz.example',
});

/** Prüft die Claim-Metadaten und horizontale Überläufe auf einer eigenen Seite. */
async function pruefeClaimMetadaten(browser, url, breite) {
  const page = await browser.newPage({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
  const seitenfehler = [];
  page.on('pageerror', err => seitenfehler.push(`Seite: ${err}`));
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.locator('.nav[data-v="spider"]').click();
    await page.waitForTimeout(WARTEZEIT.spider);
    // Die Kernaussagen stehen im Reiter «Analyse»; nur dort gibt es Geometrie.
    await oeffneSpiderReiter(page, 'analyse');
    return [...seitenfehler, ...await pruefeClaimMetadatenAufSeite(page, breite)];
  } finally {
    await page.close();
  }
}

/**
 * Geometrie-Prüfung ohne Screenshot-Goldens: Beschriftungen müssen in ihrem
 * Steuerelement bleiben, statische Steuerelemente dürfen sich nicht
 * überlappen, und der Tastaturfokus muss einen sichtbaren Ring zeigen.
 */
async function pruefeGeometrie(page, ansicht) {
  // Ein Tastendruck schaltet Chromium auf die Tastatur-Modalität, damit
  // :focus-visible auch bei programmatischem Fokus greift.
  await page.keyboard.press('Tab');
  return page.evaluate(({ ansicht, steuerSelector, bausteinSelector }) => {
    const befunde = [];
    const wurzel = document.querySelector(`#v-${ansicht}`);
    if (!wurzel || wurzel.hidden) return [`Ansicht ${ansicht} ist nicht sichtbar`];
    const sichtbar = el => {
      const b = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return b.width > 0.5 && b.height > 0.5 && !el.disabled
        && cs.visibility !== 'hidden' && cs.display !== 'none';
    };
    const name = el => {
      const cls = String(el.className || '').trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.');
      return `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${cls ? '.' + cls : ''}`;
    };
    const text = el => (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 45);
    const rectText = r => [r.left, r.top, r.right, r.bottom].map(Math.round).join(',');
    const steuerbar = [...wurzel.querySelectorAll(steuerSelector)].filter(sichtbar);
    // Ansichten ohne Steuerelemente (etwa Übersicht oder Konferenz) haben
    // nichts zu prüfen; der Zähler belegt trotzdem, dass die Prüfung lief.
    if (!steuerbar.length) return [];

    // 1. Clipping: Ein Steuerelement mit verstecktem Überlauf darf seinen
    //    Inhalt nicht abschneiden. Scrollbare Felder und sichtbarer Überlauf
    //    sind kein Clipping; sie werden an anderer Stelle geprüft.
    for (const el of steuerbar) {
      const cs = getComputedStyle(el);
      if (!(/hidden|clip/.test(cs.overflowX) || /hidden|clip/.test(cs.overflowY))) continue;
      if (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1) {
        befunde.push(`Inhalt von ${name(el)} wird abgeschnitten (${el.scrollWidth}×${el.scrollHeight} in ${el.clientWidth}×${el.clientHeight})`);
      }
    }

    // 2. Überlappung: Statisch positionierte Steuerelemente dürfen sich nicht
    //    schneiden. Absolute Overlays sind bewusst positioniert und bleiben aus;
    //    verglichen werden nur Steuerelemente im selben Baustein, weil getrennte
    //    Panels auf schmalen Breiten absichtlich gestapelt werden.
    const gruppe = el => el.closest(bausteinSelector) || wurzel;
    const statisch = steuerbar.filter(el => getComputedStyle(el).position === 'static');
    // Gruppe und Rechteck je Steuerelement nur einmal lesen; die Paarschleife
    // braucht dieselben Werte sonst für jedes Paar erneut.
    const baustein = new Map(statisch.map(el => [el, gruppe(el)]));
    const kasten = new Map(statisch.map(el => [el, el.getBoundingClientRect()]));
    for (let i = 0; i < statisch.length; i++) {
      for (let j = i + 1; j < statisch.length; j++) {
        const a = statisch[i], b = statisch[j];
        if (a.contains(b) || b.contains(a)) continue;
        if (baustein.get(a) !== baustein.get(b)) continue;
        const ra = kasten.get(a), rb = kasten.get(b);
        const x = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
        const y = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
        if (x > 2 && y > 2) {
          befunde.push(`Steuerelemente überlappen: ${name(a)} [${rectText(ra)}] und ${name(b)} [${rectText(rb)}] (${Math.round(x)}×${Math.round(y)})`);
        }
      }
    }

    // 3. Fokusring: Nach dem Fokussieren muss sich der Ring gegenüber dem
    //    unveränderten Zustand sichtbar ändern (Outline oder Box-Shadow).
    for (const el of steuerbar.slice(0, 4)) {
      if (document.activeElement === el) el.blur();
      const vorher = getComputedStyle(el);
      const vorherRing = `${vorher.outlineStyle}|${vorher.outlineWidth}|${vorher.outlineColor}|${vorher.boxShadow}`;
      el.focus();
      const cs = getComputedStyle(el);
      const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0
        && cs.outlineColor !== 'rgba(0, 0, 0, 0)') || cs.boxShadow !== 'none';
      const nachherRing = `${cs.outlineStyle}|${cs.outlineWidth}|${cs.outlineColor}|${cs.boxShadow}`;
      if (!ring || nachherRing === vorherRing) {
        befunde.push(`Fokusring fehlt bei ${name(el)} («${text(el)}»)`);
      }
    }
    return befunde;
  }, { ansicht, steuerSelector: STEUER_SELECTOR, bausteinSelector: BAUSTEIN_SELECTOR });
}

async function leseLabListe(page) {
  return page.evaluate(() => {
    const liste = document.querySelector('#labList');
    const zeilen = [...(liste?.querySelectorAll('.li') || [])];
    const daten = zeilen.map(li => {
      const links = li.firstElementChild?.getBoundingClientRect();
      const rechts = li.lastElementChild?.getBoundingClientRect();
      const rahmen = li.getBoundingClientRect();
      const rand = parseFloat(getComputedStyle(li).paddingRight) || 0;
      const pill = li.querySelector('.pill');
      const score = li.querySelector('span.r:not(.pill)');
      const titel = (li.querySelector('b')?.textContent || '').trim();
      let pillRisse = 0;
      if (pill && pill.firstChild) {
        const range = document.createRange();
        range.selectNodeContents(pill);
        pillRisse = range.getClientRects().length > 1 ? 1 : 0;
      }
      const statusSichtbar = pill && score
        && pill.textContent.trim() && score.textContent.trim()
        && pill.getClientRects().length && score.getClientRects().length;
      return {
        abstand: rechts ? Math.round(rahmen.right - rand - rechts.right) : null,
        flex: getComputedStyle(li).flexWrap,
        pillRisse,
        // Ein leerer Parameterblock ist bei Strategien ohne Parameter gültig.
        inhaltFehlt: links && links.width > 1 && titel ? 0 : 1,
        statusFehlt: statusSichtbar ? 0 : 1,
        statusUnten: links && rechts && rechts.top > links.top + 2 ? 1 : 0,
      };
    });
    const erwartet = Number((document.querySelector('#labKpis .kpi .v')?.textContent || '').trim()) || 0;
    return {
      anzahl: daten.length,
      erwartet,
      anzahlAbweichend: erwartet && daten.length !== erwartet ? 1 : 0,
      nichtRechts: daten.filter(d => d.abstand == null || Math.abs(d.abstand) > 2).length,
      umbruch: daten.filter(d => d.flex !== 'nowrap').length,
      pillRisse: daten.filter(d => d.pillRisse).length,
      inhaltFehlt: daten.filter(d => d.inhaltFehlt).length,
      statusFehlt: daten.filter(d => d.statusFehlt).length,
      statusUnten: daten.filter(d => d.statusUnten).length,
    };
  });
}

/** Prüft bei 240 px alle gewählten Ansichten in normaler Schrift. */
async function pruefe240Ansichten(browser, url, ansichten) {
  const page = await browser.newPage({ viewport: { width: 240, height: 900 }, deviceScaleFactor: 1 });
  const befund = [];
  const ergebnisse = [];
  const seitenfehler = [];
  const geometrieBefunde = [];
  let geometrieAnzahl = 0;
  page.on('pageerror', err => seitenfehler.push(String(err)));
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.waitForTimeout(250);
    for (const ansicht of ansichten) {
      const nav = page.locator(`.nav[data-v="${ansicht}"]`);
      if (await nav.count()) await nav.click();
      else await page.evaluate(v => zeige(v), ansicht);
      await page.waitForTimeout(WARTEZEIT[ansicht]);
      if (ansicht === 'ship') {
        await page.waitForFunction(() => {
          const text = document.querySelector('#companyTag')?.textContent || '';
          return /live|API-FEHLER|keine Daten/.test(text);
        }, null, { timeout: 5000 });
      }
      const reiterFolge = ansicht === 'spider' ? SPIDER_REITER : [null];
      const ansichtBefund = [];
      let stand = null;
      for (const reiter of reiterFolge) {
        if (reiter) await oeffneSpiderReiter(page, reiter);
        const vorne = reiter ? `${reiter}: ` : '';
        stand = await page.evaluate(() => {
          const top = document.querySelector('.top');
          const side = document.querySelector('.side');
          const sideKasten = side?.getBoundingClientRect();
          const navs = side ? [...side.querySelectorAll('.nav')] : [];
          return {
            viewport: innerWidth,
            doc: document.documentElement.scrollWidth,
            top: top?.scrollWidth || 0,
            topClient: top?.clientWidth || 0,
            side: side?.scrollWidth || 0,
            sideClient: side?.clientWidth || 0,
            navAnzahl: navs.length,
            navAussen: sideKasten ? navs.filter(n => {
              const kasten = n.getBoundingClientRect();
              return kasten.left < sideKasten.left - 1 || kasten.right > sideKasten.right + 1;
            }).length : 0,
          };
        });
        if (stand.doc > stand.viewport + 1) {
          ansichtBefund.push(`${vorne}Seite ${stand.doc}>${stand.viewport}`);
        }
        if (stand.top > stand.topClient + 1) {
          ansichtBefund.push(`${vorne}Kopf ${stand.top}>${stand.topClient}`);
        }
        if (stand.side > stand.sideClient + 1) {
          ansichtBefund.push(`${vorne}Navigation ${stand.side}>${stand.sideClient}`);
        }
        if (stand.navAnzahl !== 10) {
          ansichtBefund.push(`${vorne}Navigationspunkte ${stand.navAnzahl} statt 10`);
        }
        if (stand.navAussen) {
          ansichtBefund.push(`${vorne}Navigationspunkte ausserhalb ${stand.navAussen}`);
        }
        const geometrie = await pruefeGeometrie(page, ansicht);
        geometrieAnzahl++;
        ansichtBefund.push(...geometrie.map(text => `${vorne}${text}`));
        if (geometrie.length) {
          geometrieBefunde.push(...geometrie.map(text => `240px/${ansicht}: ${vorne}${text}`));
        }
        if (ansicht === 'lab') {
          // Jede Kandidatenzeile hält Urteil und Profit Factor rechts. Die
          // linke Spalte darf schrumpfen, aber die Statusspalte nicht unter
          // den Titel rutschen; sonst sehen die Zeilen unterschiedlich aus.
          const labListe = await leseLabListe(page);
          if (labListe.anzahl && labListe.nichtRechts) {
            ansichtBefund.push(`Lab: ${labListe.nichtRechts} von ${labListe.anzahl} Statusspalten nicht rechts`);
          }
          if (labListe.anzahl && labListe.pillRisse) {
            ansichtBefund.push(`Lab: ${labListe.pillRisse} Status-Badges brechen im Wort`);
          }
          if (labListe.anzahl && labListe.statusFehlt) {
            ansichtBefund.push(`Lab: ${labListe.statusFehlt} Zeilen ohne Urteil oder Profit Factor`);
          }
          if (labListe.anzahl && labListe.statusUnten) {
            ansichtBefund.push(`Lab: ${labListe.statusUnten} Statusspalten sitzen unter dem Titel`);
          }
          if (!labListe.anzahl) {
            ansichtBefund.push('Lab: keine Kandidaten in #labList');
          }
          if (labListe.anzahlAbweichend) {
            ansichtBefund.push(`Lab: ${labListe.anzahl} von ${labListe.erwartet} Kandidaten gelistet`);
          }
          if (labListe.inhaltFehlt) {
            ansichtBefund.push(`Lab: ${labListe.inhaltFehlt} Zeilen ohne sichtbaren Titel oder Parameter`);
          }
        }
      }
      ergebnisse.push({ ansicht, ...stand, ok: ansichtBefund.length === 0 });
      if (ansichtBefund.length) {
        befund.push(`240px/${ansicht}: ${ansichtBefund.join(', ')}`);
      } else {
        console.log(`240px/${ansicht}: OK · Seite ${stand.doc}px · Kopf ${stand.top}/${stand.topClient} · Navigation ${stand.side}/${stand.sideClient}`);
      }
    }
    if (seitenfehler.length) befund.push(`240px/Seitenfehler: ${seitenfehler.join('; ')}`);
    const ok = ergebnisse.filter(e => e.ok).length;
    console.log(`240px: ${ok}/${ergebnisse.length} Ansichten ohne horizontalen Überlauf`);
    return { befund, ergebnisse, geometrie: { anzahl: geometrieAnzahl, befunde: geometrieBefunde } };
  } finally {
    await page.close();
  }
}

/**
 * Prüft die Lab-Kandidatenzeilen bei der Breite aus dem Screenshot (352 px)
 * in normaler Schrift. Die Statusspalte muss rechts bleiben und das Badge
 * einzeilig lesbar sein; sonst sehen die Zeilen wieder unterschiedlich aus.
 */
async function pruefeLabListeNormal(browser, url) {
  const page = await browser.newPage({ viewport: { width: 352, height: 900 } });
  const fehler = [];
  page.on('pageerror', f => fehler.push(String(f)));
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    const nav = page.locator('.nav[data-v="lab"]');
    if (await nav.count()) await nav.click();
    else await page.evaluate(() => zeige('lab'));
    await page.waitForFunction(() => {
      const liste = document.querySelector('#labList');
      return liste && (liste.querySelectorAll('.li').length > 0 || liste.querySelector('.empty'));
    }, null, { timeout: 15000 });
    const labListe = await leseLabListe(page);
    const befund = [];
    if (labListe.anzahl && labListe.nichtRechts) {
      befund.push(`${labListe.nichtRechts} von ${labListe.anzahl} Statusspalten nicht rechts`);
    }
    if (labListe.anzahl && labListe.umbruch) {
      befund.push(`${labListe.umbruch} Kandidatenzeilen brechen um`);
    }
    if (labListe.anzahl && labListe.pillRisse) {
      befund.push(`${labListe.pillRisse} Status-Badges brechen im Wort`);
    }
    if (labListe.anzahl && labListe.statusFehlt) {
      befund.push(`${labListe.statusFehlt} Zeilen ohne Urteil oder Profit Factor`);
    }
    if (labListe.anzahl && labListe.statusUnten) {
      befund.push(`${labListe.statusUnten} Statusspalten sitzen unter dem Titel`);
    }
    if (!labListe.anzahl) befund.push('keine Kandidaten in #labList');
    if (labListe.anzahlAbweichend) befund.push(`${labListe.anzahl} von ${labListe.erwartet} Kandidaten gelistet`);
    if (labListe.inhaltFehlt) befund.push(`${labListe.inhaltFehlt} Zeilen ohne sichtbaren Titel oder Parameter`);
    return { breite: 352, anzahl: labListe.anzahl, befund };
  } finally {
    await page.close();
  }
}

/**
 * Prüft die Lab-Zeilen am schmalsten Rand: 240 px und 250 % Text. Dort darf
 * die Statusspalte kontrolliert unter den Text rücken, aber nicht seitlich
 * aus der Liste laufen oder ihr Urteil verlieren.
 */
async function pruefeLabListeSchmal(browser, url) {
  const page = await browser.newPage({ viewport: { width: 240, height: 900 } });
  const fehler = [];
  page.on('pageerror', f => fehler.push(String(f)));
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    const nav = page.locator('.nav[data-v="lab"]');
    if (await nav.count()) await nav.click();
    else await page.evaluate(() => zeige('lab'));
    await page.waitForFunction(() => {
      const liste = document.querySelector('#labList');
      return liste && liste.querySelectorAll('.li').length > 0;
    }, null, { timeout: 15000 });
    await skaliere(page, 2.5);
    await page.waitForTimeout(150);
    const labListe = await leseLabListe(page);
    const befund = [];
    if (!labListe.anzahl) befund.push('keine Kandidaten in #labList');
    if (labListe.nichtRechts) befund.push(`${labListe.nichtRechts} Statusspalten nicht rechts`);
    if (labListe.statusFehlt) befund.push(`${labListe.statusFehlt} Zeilen ohne Urteil oder Profit Factor`);
    if (labListe.anzahlAbweichend) befund.push(`${labListe.anzahl} von ${labListe.erwartet} Kandidaten gelistet`);
    if (labListe.inhaltFehlt) befund.push(`${labListe.inhaltFehlt} Zeilen ohne sichtbaren Titel oder Parameter`);
    const ueberlauf = await page.evaluate(() =>
      Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth));
    if (ueberlauf > 1) befund.push(`Seite ${ueberlauf}px breiter als der Viewport`);
    return { breite: 240, skalierung: 250, anzahl: labListe.anzahl, befund };
  } finally {
    await page.close();
  }
}

/**
 * Prüft den Textlauf im Reiter «Crawler» bei 240 px: die eine gemeinsame
 * Steuerleiste muss umbrechen statt seitlich herauszuragen, Canvas und
 * Kennzahlen-Streifen müssen vorhanden sein. Seitenüberlauf und Geometrie
 * messen bereits die 240-px-Schleife und die Geometrieprüfung je Reiter; hier
 * bleiben nur die Bausteine, die sonst niemand sieht.
 */
async function pruefeTextlaufPanel(browser, url) {
  const page = await browser.newPage({ viewport: { width: 240, height: 900 }, deviceScaleFactor: 1 });
  const befunde = [];
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    const nav = page.locator('.nav[data-v="spider"]');
    if (await nav.count()) await nav.click();
    else await page.evaluate(v => zeige(v), 'spider');
    await page.waitForTimeout(WARTEZEIT.spider);
    await oeffneSpiderReiter(page, 'crawler');
    if (!(await page.locator('#textlaufPanel').count())) return ['Textlauf-Panel fehlt in #/spider'];
    await page.waitForFunction(() => {
      const tag = document.querySelector('#textlaufTag')?.textContent?.trim();
      return Boolean(tag) && tag !== '–';
    }, null, { timeout: 5000 });
    await page.evaluate(() => document.querySelector('#spiderSteuerung')?.scrollIntoView({ block: 'center' }));
    await page.waitForTimeout(200);
    const stand = await page.evaluate(async () => {
      const leiste = document.querySelector('#spiderSteuerung');
      const canvas = document.querySelector('#textlaufCanvas');
      const wrap = canvas?.closest('.netzWrap');
      const streifen = document.querySelector('#spiderNetzKpis');
      const presets = document.querySelector('#textlaufPresets');
      const tag = document.querySelector('#textlaufTag')?.textContent?.trim() || '';
      const teile = ['crawlerLauf', 'textlaufSeite', 'crawlerAbspielen', 'textlaufPause',
        'spiderNeu', 'textlaufTempo', 'textlaufPresets'];
      const vorher = canvas?.toDataURL();
      await new Promise(resolve => setTimeout(resolve, 300));
      const nachher = canvas?.toDataURL();
      return {
        canvas: !!canvas,
        steuerung: !!leiste,
        teileFehlen: leiste ? teile.filter(id => !document.getElementById(id)) : teile,
        presetsAuswahl: presets?.tagName === 'SELECT',
        presetsAnzahl: presets?.options.length || 0,
        streifen: !!streifen && !!streifen.querySelector('#netzKpis') && !!streifen.querySelector('#crawlerKpis'),
        leisteUeberlauf: leiste ? leiste.scrollWidth > leiste.clientWidth + 1 : false,
        canvasPasst: !canvas || !wrap || canvas.getBoundingClientRect().width <= wrap.getBoundingClientRect().width + 1,
        fehler: tag.startsWith('Fehler:'),
        keineDaten: tag === 'kein Text',
        deaktiviert: ['crawlerLauf', 'textlaufSeite', 'crawlerAbspielen', 'textlaufPause',
          'textlaufTempo', 'textlaufPresets']
          .filter(id => !document.getElementById(id)?.disabled),
        canvasLabel: canvas?.getAttribute('aria-label') || '',
        stillstand: !vorher || vorher === nachher,
        optionenAktiv: [...document.querySelectorAll('#spiderSteuerung [data-opt]')]
          .filter(knopf => !knopf.disabled).length,
      };
    });
    if (!stand.canvas) return ['Textlauf-Canvas fehlt'];
    if (!stand.steuerung) befunde.push('gemeinsame Steuerleiste fehlt');
    if (stand.teileFehlen.length) befunde.push(`Steuerleiste ohne ${stand.teileFehlen.join(', ')}`);
    if (!stand.presetsAuswahl) befunde.push('Presets sind keine Auswahl');
    if (stand.presetsAnzahl < 2) befunde.push(`Presets nur ${stand.presetsAnzahl} Einträge`);
    if (!stand.streifen) befunde.push('Kennzahlen-Streifen ohne Netz- und Crawler-Zahlen');
    if (stand.leisteUeberlauf) befunde.push('Bedienleiste läuft seitlich über');
    if (!stand.canvasPasst) befunde.push('Canvas breiter als sein Rahmen');
    if (stand.fehler) befunde.push('Textlauf meldet einen Ladefehler statt eines Leerzustands');
    if (stand.keineDaten) {
      if (stand.deaktiviert.length) befunde.push(`Ohne Crawler-Lauf aktiv: ${stand.deaktiviert.join(', ')}`);
      if (stand.optionenAktiv) befunde.push(`Ohne Crawler-Lauf ${stand.optionenAktiv} Netz-Optionen aktiv`);
      if (!stand.canvasLabel.includes('Kein Text gespeichert')) befunde.push('Leerer Textlauf nennt keinen Leerzustand');
      if (!stand.stillstand) befunde.push('Leerer Textlauf animiert ohne Text');
    }
  } finally {
    await page.close();
  }
  return befunde;
}

/**
 * Belegt, dass die vier Spider-Reiter wirklich umschalten: je Reiter genau ein
 * sichtbares Panel, stimmige `aria-selected`-/`tabindex`-Werte und Fokus auf dem
 * gewählten Reiter – per Klick und per Pfeiltaste. Danach wird die Reiterleiste
 * entfernt: ohne sie muss wie früher alles sichtbar bleiben, ohne Überlauf.
 */
async function pruefeSpiderReiter(browser, url) {
  const page = await browser.newPage({ viewport: { width: 360, height: 900 }, deviceScaleFactor: 1 });
  const befunde = [];
  const reiter = {
    ueberblick: 'spiderReiterUeberblick',
    crawler: 'spiderReiterCrawler',
    analyse: 'spiderReiterAnalyse',
    auftraege: 'spiderReiterAuftraege',
  };
  const zustand = () => page.evaluate(() => {
    const alle = [...document.querySelectorAll('#v-spider .spider-reiter')];
    const sichtbar = alle.filter(r => !r.hidden && r.getClientRects().length > 0);
    const knoepfe = [...document.querySelectorAll('#spiderTabs [data-spider-tab]')];
    return {
      sichtbar: sichtbar.map(r => r.id),
      versteckt: alle.filter(r => r.hidden || r.getClientRects().length === 0).length,
      gewaehlt: knoepfe.filter(k => k.getAttribute('aria-selected') === 'true').map(k => k.dataset.spiderTab),
      tabindex: Object.fromEntries(knoepfe.map(k => [k.dataset.spiderTab, k.tabIndex])),
      fokus: document.activeElement?.dataset?.spiderTab || document.activeElement?.id || '',
      doc: document.documentElement.scrollWidth,
      viewport: innerWidth,
    };
  });
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    const nav = page.locator('.nav[data-v="spider"]');
    if (await nav.count()) await nav.click();
    else await page.evaluate(v => zeige(v), 'spider');
    await page.waitForTimeout(WARTEZEIT.spider);

    // Ein Markup ohne Reiterleiste wird wie der entfernte Balken geprüft:
    // dann muss das alte Verhalten mit allen sichtbaren Panels gelten. Der
    // Umschalt-Teil läuft nur, wenn es eine Leiste zu bedienen gibt.
    const hatLeiste = (await page.locator('#spiderTabs').count()) > 0;
    if (hatLeiste) {
      for (const name of Object.keys(reiter)) {
        const knopf = page.locator(`#spiderTabs [data-spider-tab="${name}"]`);
        if (!(await knopf.count())) {
          befunde.push(`Reiter ${name}: Knopf fehlt`);
          continue;
        }
        await knopf.click();
        await page.waitForTimeout(200);
        const stand = await zustand();
        if (stand.sichtbar.length !== 1) {
          befunde.push(`Reiter ${name}: ${stand.sichtbar.length} Panels sichtbar (${stand.sichtbar.join(', ') || 'keine'})`);
        } else if (stand.sichtbar[0] !== reiter[name]) {
          befunde.push(`Reiter ${name}: sichtbar ist ${stand.sichtbar[0]} statt ${reiter[name]}`);
        }
        if (stand.versteckt !== 3) befunde.push(`Reiter ${name}: ${stand.versteckt} Panels versteckt statt 3`);
        if (stand.gewaehlt.length !== 1 || stand.gewaehlt[0] !== name) {
          befunde.push(`Reiter ${name}: aria-selected auf ${stand.gewaehlt.join(', ') || 'keinem Knopf'}`);
        }
        for (const [anderer, wert] of Object.entries(stand.tabindex)) {
          const soll = anderer === name ? 0 : -1;
          if (wert !== soll) befunde.push(`Reiter ${name}: tabindex ${anderer} ist ${wert}, erwartet ${soll}`);
        }
        if (stand.fokus !== name) befunde.push(`Reiter ${name}: Fokus auf ${stand.fokus || 'nichts'}`);
        if (stand.doc > stand.viewport + 1) befunde.push(`Reiter ${name}: Seite ${stand.doc}>${stand.viewport}`);
      }

      // Pfeiltaste: Auswahl, Fokus und Panel wandern gemeinsam weiter.
      await page.locator('#spiderTabs [data-spider-tab="ueberblick"]').focus();
      await page.keyboard.press('ArrowRight');
      await page.waitForTimeout(250);
      const pfeil = await zustand();
      if (pfeil.gewaehlt[0] !== 'crawler' || pfeil.fokus !== 'crawler' || pfeil.sichtbar[0] !== 'spiderReiterCrawler') {
        befunde.push('Pfeiltaste: Auswahl ' + (pfeil.gewaehlt.join(', ') || 'keine')
          + `, Fokus ${pfeil.fokus || 'nichts'}, sichtbar ${pfeil.sichtbar.join(', ') || 'keine'}`);
      }

      await page.evaluate(() => document.querySelector('#spiderTabs')?.remove());
      await page.evaluate(v => zeige(v), 'spider');
      await page.waitForTimeout(400);
    }

    // Ohne Reiterleiste bleibt das alte Verhalten: alles sichtbar, kein Überlauf.
    const ohne = await page.evaluate(() => {
      const alle = [...document.querySelectorAll('#v-spider .spider-reiter')];
      return {
        anzahl: alle.length,
        versteckt: alle.filter(r => r.hidden || r.getClientRects().length === 0).length,
        doc: document.documentElement.scrollWidth,
        viewport: innerWidth,
      };
    });
    if (ohne.anzahl !== 4) befunde.push(`ohne Reiterleiste: ${ohne.anzahl} Reiter statt 4`);
    if (ohne.versteckt) befunde.push(`ohne Reiterleiste: ${ohne.versteckt} Panels versteckt`);
    if (ohne.doc > ohne.viewport + 1) befunde.push(`ohne Reiterleiste: Seite ${ohne.doc}>${ohne.viewport}`);
  } finally {
    await page.close();
  }
  return befunde;
}

/** Prüft Widerspruchsgrund und -sicherheit in der gerenderten Claim-Karte. */
async function pruefeClaimWiderspruchsdetails(page) {
  return page.evaluate(() => {
    const details = [...document.querySelectorAll('#bewertungClaims .claimWiderspruch')];
    if (!details.length) return ['Widerspruchsdetails fehlen'];
    const befunde = [];
    details.forEach((detail, index) => {
      const grund = detail.querySelector('.claimWiderspruchGrund');
      if (!grund || !grund.textContent.trim()) {
        befunde.push(`Widerspruch ${index + 1}: Widerspruchsgrund fehlt`);
      }
      const sicherheit = detail.querySelector('.claimWiderspruchSicherheit');
      const text = (sicherheit?.textContent || '').replace(/\s+/g, ' ').trim();
      if (!/^Widerspruchssicherheit:\s*\d(?:[.,]\d+)?$/.test(text)) {
        befunde.push(`Widerspruch ${index + 1}: Widerspruchssicherheit fehlt`);
      }
    });
    return befunde;
  });
}

/** Prüft den Umbruch der Quellenzeile mit sehr langen Hostnamen. */
async function pruefeLangeQuellen(page, breite) {
  await page.evaluate(daten => window.zeichneBewertung(daten), LANGE_QUELLEN_TESTDATEN);
  await page.waitForTimeout(80);
  const langhosts = LANGE_QUELLEN_TESTDATEN.claims.widersprueche.map(widerspruch => widerspruch.quelle_a);
  const befund = await page.evaluate((erwarteteLanghosts) => {
    const befund = [];
    const liste = document.querySelector('#bewertungClaims');
    if (!liste) return ['Claim-Liste #bewertungClaims fehlt'];
    const panel = document.querySelector('#bewertungPanel');
    const panelKasten = panel?.getBoundingClientRect();
    const quellen = [...liste.querySelectorAll('.claimWiderspruchQuellen')];
    if (quellen.length !== erwarteteLanghosts.length) {
      befund.push(`Quellenzeilen mit Langhosts: ${quellen.length} statt ${erwarteteLanghosts.length}`);
    }
    for (const [index, q] of quellen.entries()) {
      if (!q.getClientRects().length) {
        befund.push(`Quellenzeile ${index + 1}: nicht sichtbar`);
        continue;
      }
      if (erwarteteLanghosts[index] && !q.textContent.includes(erwarteteLanghosts[index])) {
        befund.push(`Quellenzeile ${index + 1}: Langhost fehlt`);
      }
      if (q.scrollWidth > q.clientWidth + 1) {
        befund.push(`Quellenzeile ${index + 1}: horizontaler Überlauf (${q.scrollWidth}>${q.clientWidth})`);
      }
      const pfeil = q.querySelector('.claimWiderspruchPfeil');
      if (!pfeil) {
        befund.push(`Quellenzeile ${index + 1}: Trenner fehlt`);
      } else {
        const pfeilKasten = pfeil.getBoundingClientRect();
        const quellSpans = [...q.querySelectorAll('.claimWiderspruchQuelle')];
        const pfeilAufQuellzeile = quellSpans.some(s => [...s.getClientRects()].some(r =>
          r.bottom > pfeilKasten.top + 1 && r.top < pfeilKasten.bottom - 1
        ));
        if (!pfeilAufQuellzeile) befund.push(`Quellenzeile ${index + 1}: Trenner steht allein`);
      }
      if (panelKasten) {
        const kasten = q.getBoundingClientRect();
        if (kasten.left < panelKasten.left - 1 || kasten.right > panelKasten.right + 1) {
          befund.push(`Quellenzeile ${index + 1}: ausserhalb des Panels`);
        }
      }
    }
    const viewport = document.documentElement.clientWidth;
    if (document.documentElement.scrollWidth > viewport + 1) {
      befund.push(`Seite mit Langhosts: horizontaler Überlauf (${document.documentElement.scrollWidth}>${viewport})`);
    }
    return befund;
  }, langhosts);
  const hat114 = langhosts.includes(LANGHOST_114);
  if (hat114) langhost114Pruefungen++;
  meldeFall(`text250.langhost114.${breite}`, hat114 && befund.length === 0,
    hat114 ? befund.join('; ') : 'LANGHOST_114 fehlt in den Testdaten');
  return befund;
}

/** Misst die bereits geöffnete Spider-Seite mit den Claim-Testdaten. */
async function pruefeClaimMetadatenAufSeite(page, breite) {
  if (!await page.evaluate(() => typeof window.zeichneBewertung === 'function')) {
    return ['Claim-Renderer zeichneBewertung fehlt'];
  }
  await page.evaluate(daten => window.zeichneBewertung(daten), CLAIM_TESTDATEN);
  await page.waitForTimeout(80);
  const befund = await page.evaluate(() => {
    const befund = [];
    const liste = document.querySelector('#bewertungClaims');
    if (!liste) return ['Claim-Liste #bewertungClaims fehlt'];
    const karten = [...liste.querySelectorAll('.li')];
    const metas = [...liste.querySelectorAll('.claimMeta')];
    const widersprueche = [...liste.querySelectorAll('.claimWiderspruch')];
    if (karten.length !== 2) befund.push(`Claim-Karten: ${karten.length} statt 2`);
    if (metas.length !== 2) befund.push(`Claim-Metadaten: ${metas.length} statt 2`);
    for (const [index, meta] of metas.entries()) {
      const text = meta.textContent.replace(/\s+/g, ' ').trim();
      for (const label of ['Zeitraum:', 'Bedingung:', 'Extraktionssicherheit:']) {
        if (!text.includes(label)) befund.push(`Claim ${index + 1}: ${label} fehlt`);
      }
    }
    if (metas[0] && !metas[0].textContent.includes('2026-07')) {
      befund.push('Claim 1: Zeitraumwert 2026-07 fehlt');
    }
    if (metas[0] && !metas[0].textContent.includes('0.80')) {
      befund.push('Claim 1: Extraktionssicherheit 0.80 fehlt');
    }
    if (widersprueche.length !== 2) {
      befund.push(`Widerspruchsdetails: ${widersprueche.length} statt 2`);
    } else {
      const erwarteteGruende = [
        'Richtung steigt gegen sinkt (Bedingung gegen unbedingte Aussage)',
        'Abweichender Zahlenwert bei gleicher Einheit',
      ];
      const erwarteteSicherheit = ['0.70', '0.65'];
      const erwarteteQuellen = [['a.example', 'b.example'], ['c.example', 'd.example']];
      const erwarteteVergleiche = [null, ['450.00 bp', '440.00 bp']];
      for (const [index, detail] of widersprueche.entries()) {
        const text = detail.textContent.replace(/\s+/g, ' ').trim();
        if (!text.includes(erwarteteGruende[index])) {
          befund.push(`Widerspruch ${index + 1}: Widerspruchsgrund fehlt`);
        }
        if (!text.includes('Widerspruchssicherheit:')) {
          befund.push(`Widerspruch ${index + 1}: Widerspruchssicherheit fehlt`);
        }
        if (!text.includes(erwarteteSicherheit[index])) {
          befund.push(`Widerspruch ${index + 1}: Widerspruchssicherheit ${erwarteteSicherheit[index]} fehlt`);
        }
        const [quelleA, quelleB] = erwarteteQuellen[index] || [];
        if (!quelleA || !quelleB || !text.includes(`Quellen: ${quelleA}`) || !text.includes(quelleB)) {
          befund.push(`Widerspruch ${index + 1}: beteiligte Quellen fehlen`);
        }
        const vergleich = detail.querySelector('.claimWiderspruchWerte');
        const erwarteterVergleich = erwarteteVergleiche[index];
        if (erwarteterVergleich) {
          if (!vergleich) {
            befund.push(`Widerspruch ${index + 1}: normalisierte Vergleichswerte fehlen`);
          } else {
            const vergleichText = vergleich.textContent.replace(/\s+/g, ' ').trim();
            for (const wert of erwarteterVergleich) {
              if (!vergleichText.includes(wert)) {
                befund.push(`Widerspruch ${index + 1}: Vergleichswert ${wert} fehlt`);
              }
            }
          }
        } else if (vergleich) {
          befund.push(`Widerspruch ${index + 1}: unerwartete Vergleichswerte`);
        }
      }
    }

    const viewport = document.documentElement.clientWidth;
    if (document.documentElement.scrollWidth > viewport + 1) {
      befund.push(`Seite hat horizontalen Überlauf (${document.documentElement.scrollWidth}>${viewport})`);
    }
    if (innerWidth <= 260) {
      const top = document.querySelector('.top');
      const side = document.querySelector('.side');
      if (!top) {
        befund.push('Kopfzeile fehlt');
      } else if (top.scrollWidth > top.clientWidth + 1) {
        befund.push(`Kopfzeile läuft horizontal über (${top.scrollWidth}>${top.clientWidth})`);
      }
      if (!side) {
        befund.push('Navigationsleiste fehlt');
      } else {
        if (side.scrollWidth > side.clientWidth + 1) {
          befund.push(`Navigationsleiste läuft horizontal über (${side.scrollWidth}>${side.clientWidth})`);
        }
        const rahmen = side.getBoundingClientRect();
        const navs = [...side.querySelectorAll('.nav')];
        if (navs.length !== 10) befund.push(`Navigationspunkte: ${navs.length} statt 10`);
        const ausserhalb = navs.filter(nav => {
          const kasten = nav.getBoundingClientRect();
          return kasten.left < rahmen.left - 1 || kasten.right > rahmen.right + 1;
        });
        if (ausserhalb.length) {
          befund.push(`Navigationspunkte ausserhalb der Leiste: ${ausserhalb.length}`);
        }
      }
    }
    const panel = document.querySelector('#bewertungPanel');
    if (innerWidth <= 260 && panel) {
      for (const [name, selector] of [
        ['KPI-Grid', '#bewertungKpis'],
        ['Claim-Grid', '.grid2'],
      ]) {
        const grid = panel.querySelector(selector);
        if (!grid) {
          befund.push(`${name} fehlt`);
          continue;
        }
        const spalten = getComputedStyle(grid).gridTemplateColumns.trim().split(/\s+/).filter(Boolean).length;
        if (spalten !== 1) befund.push(`${name}: ${spalten} statt 1 Spalte bei 240 px`);
      }
    }
    const flaechen = panel ? [panel, ...panel.querySelectorAll('*')] : [liste];
    for (const el of flaechen) {
      if (!el.getClientRects().length) continue;
      const kasten = el.getBoundingClientRect();
      const name = el.tagName.toLowerCase()
        + (el.id ? '#' + el.id : '')
        + (el.className ? '.' + String(el.className).trim().split(/\s+/).join('.') : '');
      if (kasten.left < -1 || kasten.right > viewport + 1) {
        befund.push(`${name}: außerhalb des Viewports (${Math.round(kasten.left)}–${Math.round(kasten.right)} bei ${viewport})`);
      }
      if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
        befund.push(`${name}: Inhalt ${el.scrollWidth}>${el.clientWidth}`);
      }
    }
    return befund.slice(0, 20);
  });
  return [...befund, ...await pruefeLangeQuellen(page, breite)];
}

function argumente(argv) {
  const opts = {
    url: process.env.ORAKEL_URL || 'http://127.0.0.1:3000',
    breiten: [360, 320, 280],
    ansichten: [...STANDARD_ANSICHTEN],
    tabellen: true,
    bilder: null,
    bildPraefix: '',
    ergebnis: null,
    negativtest: false,
    selbsttestCluster: false,
    selbsttestAgent: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--url') opts.url = argv[++i];
    else if (arg === '--breiten') opts.breiten = argv[++i].split(',').map(Number).filter(n => n >= 200);
    else if (arg === '--ansichten') opts.ansichten = argv[++i].split(',').map(s => s.trim()).filter(Boolean);
    else if (arg === '--ohne-tabellen') opts.tabellen = false;
    else if (arg === '--bilder') opts.bilder = argv[++i];
    else if (arg === '--ergebnis') opts.ergebnis = argv[++i];
    else if (arg === '--bild-praefix') {
      opts.bildPraefix = artefaktSlug(argv[++i] || '').slice(0, 40);
      if (!opts.bildPraefix) { console.error('--bild-praefix benötigt einen Namen.'); process.exit(2); }
    }
    else if (arg === '--negativtest') opts.negativtest = true;
    else if (arg === '--selbsttest-cluster') opts.selbsttestCluster = true;
    else if (arg === '--selbsttest-agent') opts.selbsttestAgent = true;
    else if (arg === '--hilfe' || arg === '-h') {
      console.log('Aufruf: node scripts/pruefe-text250.mjs [--url URL] [--breiten 360,320,280]\n' +
        '       [--ansichten overview,risk,lab,strat,research,globe,betrieb,ship,spider,kb,agents,konf] [--ohne-tabellen]\n' +
        '       [--bilder <verzeichnis>] [--bild-praefix <name>] [--ergebnis <json>] [--negativtest] [--selbsttest-cluster] [--selbsttest-agent]\n' +
        '       Die Seite samt Kopf und Navigation wird zusätzlich bei 240 px geprüft.');
      process.exit(0);
    }
    else { console.error(`Unbekannte Option: ${arg}`); process.exit(2); }
  }
  opts.url = opts.url.replace(/\/$/, '');
  if (!opts.breiten.length) { console.error('Keine gültigen Breiten angegeben.'); process.exit(2); }
  if (!opts.ansichten.length) { console.error('Keine Ansichten angegeben.'); process.exit(2); }
  for (const ansicht of opts.ansichten) {
    if (!(ansicht in WARTEZEIT)) { console.error(`Unbekannte Ansicht: ${ansicht}`); process.exit(2); }
  }
  return opts;
}

async function pruefeServer(url) {
  let antwort;
  try {
    antwort = await fetch(`${url}/api/report`);
  } catch (fehler) {
    throw new Error(`Dashboard unter ${url} nicht erreichbar (${fehler.message}).\n` +
      'Starte es z. B. mit: ORAKEL_DB_PFAD=/tmp/orakel-text250.db python -m orakel serve --port 3000');
  }
  if (!antwort.ok) throw new Error(`${url}/api/report antwortet mit HTTP ${antwort.status}`);
  const bericht = await antwort.json();
  const validierungen = Array.isArray(bericht.validierungen) ? bericht.validierungen.length : 0;
  if (!validierungen) {
    // Ohne Validierungen würden die Inhaltsprüfungen null gegen null
    // vergleichen und leer bestehen. Das ist ein harter Fehler, kein Hinweis.
    throw new Error(`Der Bericht unter ${url}/api/report enthält keine Validierungen. `
      + 'Die Inhaltsprüfung würde leer bestehen; Seed-Datenbank und ORAKEL_DB_PFAD prüfen.');
  }
  return { validierungen };
}

/**
 * Prüft die neuen Company-Schreibwege über die Web-API im Browserkontext:
 * direkte Nachricht senden, als Empfänger quittieren und einen persönlichen
 * Gedächtniseintrag anlegen bzw. aktualisieren. Die Werte sind pro Lauf
 * eindeutig; geschrieben wird ausschliesslich in die Datenbank des laufenden
 * Testservers.
 */
async function pruefeCompanySchreibwege(page) {
  const lauf = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
  const subject = `Web-Schreibtest ${lauf}`;
  const body = `Automatischer Schreibtest ${lauf}.`;
  const key = `web-schreibtest-${lauf}`;
  const wert = { quelle: 'pruefe-text250', lauf };
  const aktualisiert = { ...wert, status: 'aktualisiert' };

  const ergebnis = await page.evaluate(async ({ subject, body, key, wert, aktualisiert }) => {
    const befunde = [];
    const anfrage = async (pfad, optionen = {}) => {
      try {
        const antwort = await fetch(pfad, {
          cache: 'no-store',
          ...optionen,
          headers: { 'Content-Type': 'application/json', ...(optionen.headers || {}) },
        });
        const inhalt = await antwort.json().catch(() => ({}));
        return { status: antwort.status, ok: antwort.ok, inhalt };
      } catch (fehler) {
        return { status: 0, ok: false, inhalt: {}, fehler: String(fehler) };
      }
    };

    const memoryPost = await anfrage('/api/company/agents/A1/memories', {
      method: 'POST',
      body: JSON.stringify({ scope: 'profile', key, value: wert }),
    });
    if (!memoryPost.ok || !memoryPost.inhalt.ok) {
      befunde.push(`Gedächtnis anlegen: HTTP ${memoryPost.status}${memoryPost.fehler ? ` (${memoryPost.fehler})` : ''}`);
    } else {
      const eintrag = memoryPost.inhalt.erinnerung || {};
      if (eintrag.agent_id !== 'A1' || eintrag.scope !== 'profile' || eintrag.key !== key
          || !eintrag.value || eintrag.value.lauf !== wert.lauf) {
        befunde.push('Gedächtnis anlegen liefert den falschen Eintrag zurück');
      }
    }

    const memoryUpdate = await anfrage('/api/company/agents/A1/memories', {
      method: 'POST',
      body: JSON.stringify({ scope: 'profile', key, value: aktualisiert }),
    });
    if (!memoryUpdate.ok || !memoryUpdate.inhalt.ok) {
      befunde.push(`Gedächtnis aktualisieren: HTTP ${memoryUpdate.status}`);
    }
    const memoryGet = await anfrage('/api/company/agents/A1/memories?scope=profile');
    if (!memoryGet.ok || !memoryGet.inhalt.ok) {
      befunde.push(`Gedächtnis lesen: HTTP ${memoryGet.status}`);
    } else {
      const treffer = (memoryGet.inhalt.erinnerungen || []).filter(e => e.key === key);
      if (treffer.length !== 1) {
        befunde.push(`Gedächtnis-Upsert hinterlässt ${treffer.length} statt 1 Eintrag`);
      } else if (!treffer[0].value || treffer[0].value.status !== 'aktualisiert') {
        befunde.push('Gedächtnis-Upsert hat den Wert nicht aktualisiert');
      }
    }

    const messagePost = await anfrage('/api/company/messages', {
      method: 'POST',
      body: JSON.stringify({
        from_agent: 'A1', to_agent: 'A2', kind: 'status', subject, body,
        evidence: [`web:${key}`], requires_ack: true,
      }),
    });
    let messageId = null;
    if (!messagePost.ok || !messagePost.inhalt.ok) {
      befunde.push(`Nachricht senden: HTTP ${messagePost.status}${messagePost.fehler ? ` (${messagePost.fehler})` : ''}`);
    } else {
      const ids = messagePost.inhalt.message_ids || [];
      messageId = ids.length === 1 ? Number(ids[0]) : null;
      if (!Number.isInteger(messageId) || messageId <= 0) {
        befunde.push(`Nachricht senden liefert ${ids.length} statt 1 gültige Nachricht`);
        messageId = null;
      } else {
        const nachricht = (messagePost.inhalt.messages || [])[0] || {};
        if (nachricht.id !== messageId || nachricht.from_agent !== 'A1'
            || nachricht.to_agent !== 'A2' || nachricht.subject !== subject
            || nachricht.requires_ack !== true || nachricht.ack_at !== null
            || JSON.stringify(nachricht.evidence) !== JSON.stringify([`web:${key}`])) {
          befunde.push('Gesendete Nachricht hat nicht die erwarteten Felder');
        }
      }
    }

    if (messageId === null) {
      befunde.push('Quittung konnte ohne gültige Nachrichten-ID nicht geprüft werden');
    } else {
      const ack = await anfrage(`/api/company/messages/${messageId}/ack`, {
        method: 'POST',
        body: JSON.stringify({ agent_id: 'A2' }),
      });
      if (!ack.ok || !ack.inhalt.ok) {
        befunde.push(`Nachricht quittieren: HTTP ${ack.status}${ack.fehler ? ` (${ack.fehler})` : ''}`);
      } else if (!ack.inhalt.nachricht || !ack.inhalt.nachricht.ack_at) {
        befunde.push('Quittung liefert keinen Quittungszeitpunkt zurück');
      }

      const offen = await anfrage('/api/company/messages?agent=A2&nur_offen=true');
      if (!offen.ok || !offen.inhalt.ok) {
        befunde.push(`Offene Nachrichten lesen: HTTP ${offen.status}`);
      } else if ((offen.inhalt.nachrichten || []).some(m => Number(m.id) === messageId)) {
        befunde.push('Quittierte Nachricht erscheint weiterhin als offen');
      }

      const detail = await anfrage(`/api/company/messages/${messageId}`);
      if (!detail.ok || !detail.inhalt.ok) {
        befunde.push(`Nachricht nach Quittung lesen: HTTP ${detail.status}`);
      } else if (!detail.inhalt.nachricht || !detail.inhalt.nachricht.ack_at) {
        befunde.push('Quittung ist nicht persistent gespeichert');
      }
    }

    return { befunde, geprueft: befunde.length ? 0 : 3 };
  }, { subject, body, key, wert, aktualisiert });
  return ergebnis;
}

/** Setzt die Textskalierung zurück und wendet den Faktor auf alle Elemente an. */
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

/** Meldet Elemente, die seitlich aus dem Kasten oder dem Viewport laufen. */
async function messeAnsicht(page, ansicht, breite) {
  return page.evaluate(({ ansicht, breite }) => {
    const bereich = document.querySelector('#v-' + ansicht);
    const befunde = [];
    if (!bereich) return { befunde: ['Ansicht nicht gefunden'], gerendert: false };
    const gerendert = bereich.querySelectorAll('.kpi, .panel, .card, .globe-rail-item').length > 0;

    const imScrollbereich = el => {
      for (let p = el.parentElement; p && p !== bereich; p = p.parentElement) {
        if (['auto', 'scroll'].includes(getComputedStyle(p).overflowX)) return true;
      }
      return false;
    };

    for (const el of bereich.querySelectorAll('*')) {
      if (!el.getClientRects().length) continue;
      if (el.closest('table.tbl')) continue;            // Tabellen werden separat belastet.
      if (el.closest('.vault-zoom')) continue;          // Unsichtbares 44-px-Trefferziel.
      if (el.closest('.px-ship')) continue;             // Pixel-Art ist eine feste Zeichnung; Agentendetails skalieren rechts.
      const cs = getComputedStyle(el);
      if (['auto', 'scroll'].includes(cs.overflowX)) continue;
      if (cs.textOverflow === 'ellipsis') continue;     // Absichtlich gekürzt.
      const thead = el.closest('thead');
      if (thead) {
        const ts = getComputedStyle(thead);
        // Der mobile Positionskopf ist absichtlich nur für Screenreader da.
        if (ts.position === 'absolute' && parseFloat(ts.width) <= 1.5
          && parseFloat(ts.height) <= 1.5) continue;
      }

      const kasten = el.getBoundingClientRect();
      if (kasten.right > innerWidth + 1) {
        // In bewusst scrollbaren Bereichen ist der Inhalt erreichbar; der
        // Scroller selbst bleibt als eigener Kasten aussen vor.
        if (imScrollbereich(el)) continue;
        befunde.push(`${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${el.className ? '.' + String(el.className).trim().split(/\s+/).join('.') : ''} – rechts ${Math.round(kasten.right)}>${breite}`);
      } else if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
        if (imScrollbereich(el)) continue;
        befunde.push(`${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${el.className ? '.' + String(el.className).trim().split(/\s+/).join('.') : ''} – inhalt ${el.scrollWidth}>${el.clientWidth}`);
      }
    }
    return { befunde: befunde.slice(0, 20), gerendert };
  }, { ansicht, breite });
}

/** Belastet Tabellen mit langen Komposita und prüft Karten und Zellen. */
async function stresseTabellen(page, ansicht, breite) {
  await page.evaluate(({ ansicht, lang }) => {
    for (const tabelle of document.querySelectorAll(`#v-${ansicht} table.tbl`)) {
      if (!tabelle.getClientRects().length) continue;
      [...tabelle.querySelectorAll('tbody td')].forEach((td, i) => {
        if (i === 0) td.textContent = `${lang} ${td.textContent}`;
        else if (i === 1) td.textContent = lang;
      });
    }
  }, { ansicht, lang: LANGS });
  await page.waitForTimeout(150);
  return page.evaluate(({ ansicht, breite, langesLabel }) => {
    const befunde = [];
    let tabellen = 0, zellen = 0;
    for (const tabelle of document.querySelectorAll(`#v-${ansicht} table.tbl`)) {
      if (!tabelle.getClientRects().length) continue;
      tabellen++;
      const umlauf = tabelle.closest('.tw');
      if (umlauf && umlauf.scrollWidth > umlauf.clientWidth + 1) {
        befunde.push(`tabelle ${tabellen}: Behälter ${umlauf.scrollWidth}>${umlauf.clientWidth}`);
      }
      if (tabelle.scrollWidth > tabelle.clientWidth + 1) {
        befunde.push(`tabelle ${tabellen}: ${tabelle.scrollWidth}>${tabelle.clientWidth}`);
      }
      for (const zeile of tabelle.querySelectorAll('tbody tr')) {
        const zweite = zeile.children[1];
        if (zweite) zweite.setAttribute('data-label', langesLabel);
        if (zeile.scrollWidth > zeile.clientWidth + 1) {
          befunde.push(`tabelle ${tabellen}: Zeile ${zeile.scrollWidth}>${zeile.clientWidth}`);
        }
      }
      for (const zelle of tabelle.querySelectorAll('tbody td')) {
        zellen++;
        if (zelle.getClientRects().length && zelle.scrollWidth > zelle.clientWidth + 1) {
          befunde.push(`tabelle ${tabellen}: Zelle ${Math.round(zelle.getBoundingClientRect().width)} px, Inhalt ${zelle.scrollWidth}>${zelle.clientWidth}`);
        }
      }
    }
    return { befunde: befunde.slice(0, 20), tabellen, zellen, breite };
  }, { ansicht, breite, langesLabel: LANGES_LABEL });
}

/** Wählt im Lab einen Kandidaten, der eine Kapitalkurve zeigt. */
async function waehleKurvenKandidat(page) {
  const kurve = page.locator('#labDetail .wfoKurveFlaeche svg');
  if (await kurve.count()) return true;
  const eintraege = page.locator('#labList .li');
  for (let i = 0, n = await eintraege.count(); i < n; i++) {
    await eintraege.nth(i).click();
    await page.waitForTimeout(120);
    if (await kurve.count()) return true;
  }
  return false;
}

/** Prüft, ob der Tooltip im Chart-Kasten und im Viewport bleibt. */
function lageBefunde(stand) {
  const befunde = [];
  if (stand.links < stand.kastenLinks - 1 || stand.rechts > stand.kastenRechts + 1) {
    befunde.push(`Tooltip läuft aus dem Kasten (${Math.round(stand.links)}–${Math.round(stand.rechts)} statt ${Math.round(stand.kastenLinks)}–${Math.round(stand.kastenRechts)})`);
  }
  if (stand.oben < stand.kastenOben - 1 || stand.unten > stand.kastenUnten + 1) {
    befunde.push(`Tooltip läuft senkrecht aus dem Kasten (${Math.round(stand.oben)}–${Math.round(stand.unten)} statt ${Math.round(stand.kastenOben)}–${Math.round(stand.kastenUnten)})`);
  }
  if (stand.links < -1 || stand.rechts > stand.viewportBreite + 1 || stand.oben < -1 || stand.unten > stand.viewportHoehe + 1) {
    befunde.push(`Tooltip läuft aus dem Viewport (${Math.round(stand.links)}–${Math.round(stand.rechts)} × ${Math.round(stand.oben)}–${Math.round(stand.unten)} bei ${stand.viewportBreite}×${stand.viewportHoehe})`);
  }
  return befunde;
}

/** Überfährt die Kapitalkurve und prüft den Tooltip samt Lage im Kasten. */
async function pruefeKurvenTooltip(page, ansicht, breite) {
  const svg = page.locator(`#v-${ansicht} .wfoKurveFlaeche svg`);
  if (!(await svg.count())) return null;
  await svg.evaluate(el => el.scrollIntoView({ block: 'center' }));
  await page.waitForTimeout(120);
  const r = await svg.boundingBox();
  if (!r || !r.width) return ['Kurve hat keine sichtbare Fläche'];
  const befunde = [];
  for (const anteil of [0.5, 0.98]) {
    await page.mouse.move(r.x + r.width * anteil, r.y + r.height / 2);
    await page.waitForTimeout(120);
    const stand = await page.evaluate((ansicht) => {
      const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
      const tipp = box.querySelector('.wfoKurveTipp');
      const cs = getComputedStyle(tipp);
      const tr = tipp.getBoundingClientRect();
      const br = box.getBoundingClientRect();
      return {
        sichtbar: cs.visibility === 'visible' && Number(cs.opacity) > 0.9,
        text: tipp.innerText.replace(/\s+/g, ' ').trim(),
        live: box.querySelector('.wfoKurveLive').textContent.trim(),
        links: tr.left, rechts: tr.right, oben: tr.top, unten: tr.bottom,
        kastenLinks: br.left, kastenRechts: br.right, kastenOben: br.top, kastenUnten: br.bottom,
        viewportBreite: innerWidth, viewportHoehe: innerHeight,
      };
    }, ansicht);
    const bei = Math.round(anteil * 100);
    if (!stand.sichtbar) befunde.push(`Tooltip erscheint bei ${bei} % der Breite nicht`);
    if (!/USD\s/.test(stand.text)) befunde.push(`Tooltip ohne Kapitalstand: «${stand.text}»`);
    if (!/\d{2}\.\d{2}\.\d{4}/.test(stand.text)) befunde.push(`Tooltip ohne Datum: «${stand.text}»`);
    if (!/USD\s/.test(stand.live)) befunde.push(`Live-Region bleibt bei ${bei} % der Breite leer`);
    befunde.push(...lageBefunde(stand));
  }

  // Zeiger vom Chart weg: Anzeige muss verschwinden.
  await page.mouse.move(1, 1);
  await page.waitForTimeout(120);
  const versteckt = await page.evaluate((ansicht) => {
    const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
    const tipp = box.querySelector('.wfoKurveTipp');
    const cs = getComputedStyle(tipp);
    return {
      sichtbar: cs.visibility === 'visible' && Number(cs.opacity) > 0.9,
      aktiv: box.classList.contains('an'),
      inhalt: tipp.innerText.trim(),
      live: box.querySelector('.wfoKurveLive').textContent.trim(),
    };
  }, ansicht);
  if (versteckt.sichtbar) befunde.push('Tooltip bleibt nach dem Verlassen der Kurve sichtbar');
  if (versteckt.aktiv) befunde.push('Führungslinie bleibt nach dem Verlassen der Kurve eingeblendet');
  if (versteckt.inhalt) befunde.push('Tooltip-Inhalt bleibt nach dem Verlassen der Kurve stehen');
  if (versteckt.live) befunde.push('Live-Region bleibt nach dem Verlassen der Kurve gefüllt');

  // Erneut überfahren: Anzeige und Ansage müssen wiederkommen.
  await page.mouse.move(r.x + r.width / 2, r.y + r.height / 2);
  await page.waitForTimeout(120);
  const zurueck = await page.evaluate((ansicht) => {
    const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
    const tipp = box.querySelector('.wfoKurveTipp');
    const cs = getComputedStyle(tipp);
    return {
      sichtbar: cs.visibility === 'visible' && Number(cs.opacity) > 0.9,
      text: tipp.innerText.replace(/\s+/g, ' ').trim(),
      live: box.querySelector('.wfoKurveLive').textContent.trim(),
    };
  }, ansicht);
  const betrag = t => {
    const m = String(t).match(/USD\s([0-9'’]+)/);
    return m ? `USD ${m[1]}` : '';
  };
  const kapital = t => {
    const m = String(t).match(/Kapital USD\s([0-9'’]+)/);
    return m ? `USD ${m[1]}` : '';
  };
  const datum = t => (String(t).match(/\b\d{2}\.\d{2}\.\d{4}\b/) || [''])[0];
  const prozent = t => {
    const m = String(t).match(/([+-]?\d+(?:[.,]\d+)?)\s*%/);
    return m ? String(Number(m[1].replace(',', '.'))) : '';
  };
  const liveProzent = t => {
    if (/unverändert seit Start/.test(t)) return '0';
    const m = String(t).match(/(plus|minus)\s+([0-9'’]+(?:[.,][0-9]+)?)\s+Prozent/);
    if (!m) return '';
    const v = Number(m[2].replace(/['’]/g, '').replace(',', '.'));
    return String(m[1] === 'minus' ? -v : v);
  };
  if (!zurueck.sichtbar) befunde.push('Tooltip erscheint nach erneutem Überfahren nicht');
  if (!betrag(zurueck.text)) befunde.push('Tooltip nennt nach erneutem Überfahren keinen Kapitalstand');
  if (!/Kapital USD\s/.test(zurueck.live)) befunde.push('Live-Region bleibt nach erneutem Überfahren ohne Kapitalstand');
  else if (betrag(zurueck.text) && kapital(zurueck.live) !== betrag(zurueck.text)) befunde.push(`Live-Region nennt nach erneutem Überfahren nicht den Wert des Tooltips («${zurueck.live}» statt «${betrag(zurueck.text)}»)`);
  if (!datum(zurueck.text)) befunde.push('Tooltip nennt nach erneutem Überfahren kein Datum');
  else if (datum(zurueck.live) !== datum(zurueck.text)) befunde.push(`Live-Region nennt nach erneutem Überfahren nicht das Datum des Tooltips (${datum(zurueck.live) || '—'} statt ${datum(zurueck.text)})`);
  if (!prozent(zurueck.text) || !liveProzent(zurueck.live)) befunde.push(`Prozentwert nach erneutem Überfahren nicht lesbar (Tooltip «${zurueck.text}», Live «${zurueck.live}»)`);
  else if (liveProzent(zurueck.live) !== prozent(zurueck.text)) befunde.push(`Live-Region nennt nach erneutem Überfahren nicht den Prozentwert des Tooltips (${liveProzent(zurueck.live)} statt ${prozent(zurueck.text)})`);
  const hoch = t => (String(t).match(/Hoch bis hier USD\s([0-9'’]+)/) || [''])[1] || '';
  const liveHoch = t => (String(t).match(/bisherigen Hoch von USD\s([0-9'’]+)/) || [''])[1] || '';
  const abstand = t => {
    if (/\bam Hoch\b/.test(t)) return '0';
    const m = String(t).match(/([0-9'’]+(?:[.,][0-9]+)?)\s*%\s*darunter/);
    return m ? String(Number(m[1].replace(/['’]/g, '').replace(',', '.'))) : '';
  };
  const liveAbstand = t => {
    if (/\bam bisherigen Hoch\b/.test(t)) return '0';
    const m = String(t).match(/([0-9'’]+(?:[.,][0-9]+)?)\s+Prozent unter dem bisherigen Hoch/);
    return m ? String(Number(m[1].replace(/['’]/g, '').replace(',', '.'))) : '';
  };
  if (hoch(zurueck.text) && liveHoch(zurueck.live) && hoch(zurueck.text) !== liveHoch(zurueck.live)) befunde.push(`Live-Region nennt nach erneutem Überfahren nicht den Hochstand des Tooltips (USD ${liveHoch(zurueck.live)} statt USD ${hoch(zurueck.text)})`);
  if (abstand(zurueck.text) === '' || liveAbstand(zurueck.live) === '') befunde.push(`Abstand zum Hoch nach erneutem Überfahren nicht lesbar (Tooltip «${zurueck.text}», Live «${zurueck.live}»)`);
  else if (liveAbstand(zurueck.live) !== abstand(zurueck.text)) befunde.push(`Live-Region nennt nach erneutem Überfahren nicht den Abstand zum Hoch des Tooltips (${liveAbstand(zurueck.live)} % statt ${abstand(zurueck.text)} %)`);

  // Zusätzlich einen Punkt unter dem Hoch prüfen: der Abstand muss positiv sein.
  let unterHoch = null;
  for (const anteil of [0.25, 0.75, 0.1, 0.9, 0.02, 0.98]) {
    await page.mouse.move(r.x + r.width * anteil, r.y + r.height / 2);
    await page.waitForTimeout(120);
    const s = await page.evaluate((ansicht) => {
      const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
      const tipp = box.querySelector('.wfoKurveTipp');
      const cs = getComputedStyle(tipp);
      return {
        sichtbar: cs.visibility === 'visible' && Number(cs.opacity) > 0.9,
        text: tipp.innerText.replace(/\s+/g, ' ').trim(),
        live: box.querySelector('.wfoKurveLive').textContent.trim(),
      };
    }, ansicht);
    if (abstand(s.text) !== '' && Number(abstand(s.text)) > 0) { unterHoch = s; break; }
  }
  if (!unterHoch) {
    befunde.push('Kein Punkt unter dem Hoch mit positivem Abstand gefunden');
  } else {
    if (!unterHoch.sichtbar) befunde.push('Tooltip erscheint am Punkt unter dem Hoch nicht');
    const liveWert = liveAbstand(unterHoch.live);
    if (liveWert === '') befunde.push(`Abstand am Punkt unter dem Hoch nicht lesbar (Live «${unterHoch.live}»)`);
    else if (liveWert !== abstand(unterHoch.text)) befunde.push(`Live-Region nennt am Punkt unter dem Hoch nicht den Abstand des Tooltips (${liveWert} % statt ${abstand(unterHoch.text)} %)`);
    else if (!(Number(liveWert) > 0)) befunde.push('Abstand am Punkt unter dem Hoch ist nicht positiv');
    const kapitalText = betrag(unterHoch.text), hochText = hoch(unterHoch.text);
    if (!kapitalText || !hochText) {
      befunde.push('Kapitalstand oder Hochstand am Punkt unter dem Hoch nicht lesbar');
    } else {
      const zahl = s => Number(String(s).replace(/['’]/g, ''));
      const kapitalWert = zahl(kapitalText.replace(/^USD\s/, ''));
      const hochWert = zahl(hochText);
      const gerechnet = Math.round(Math.abs((kapitalWert - hochWert) / hochWert * 100) * 10) / 10;
      if (gerechnet !== Number(abstand(unterHoch.text))) befunde.push(`Abstand am Punkt unter dem Hoch passt nicht zu Kapitalstand und Hochstand (${gerechnet} % statt ${abstand(unterHoch.text)} %)`);
    }
  }

  // Am gezeichneten Hochpunkt muss der Abstand rechnerisch 0 % sein.
  const hochPunkt = await page.evaluate((ansicht) => {
    const svg = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche svg`);
    const points = (svg?.querySelector('polyline')?.getAttribute('points') || '').trim();
    if (!points) return null;
    const punkte = points.split(/\s+/).map(p => p.split(',').map(Number)).filter(p => p.length === 2 && p.every(Number.isFinite));
    if (!punkte.length) return null;
    const hoch = punkte.reduce((a, b) => b[1] < a[1] ? b : a);
    return { x: hoch[0], breite: svg.viewBox.baseVal.width };
  }, ansicht);
  if (!hochPunkt) {
    befunde.push('Hochpunkt der Kurve nicht gefunden');
  } else {
    await page.mouse.move(r.x + r.width * (hochPunkt.x / hochPunkt.breite), r.y + r.height / 2);
    await page.waitForTimeout(120);
    const amHoch = await page.evaluate((ansicht) => {
      const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
      const tipp = box.querySelector('.wfoKurveTipp');
      const cs = getComputedStyle(tipp);
      return {
        sichtbar: cs.visibility === 'visible' && Number(cs.opacity) > 0.9,
        text: tipp.innerText.replace(/\s+/g, ' ').trim(),
        live: box.querySelector('.wfoKurveLive').textContent.trim(),
      };
    }, ansicht);
    if (!amHoch.sichtbar) befunde.push('Tooltip erscheint am Hochpunkt nicht');
    else if (!/\bam Hoch\b/.test(amHoch.text)) befunde.push(`Tooltip am Hochpunkt nennt keinen Hochstand («${amHoch.text}»)`);
    const kapitalText = betrag(amHoch.text), hochText = hoch(amHoch.text);
    if (!kapitalText || !hochText) {
      befunde.push('Kapitalstand oder Hochstand am Hochpunkt nicht lesbar');
    } else {
      const zahl = s => Number(String(s).replace(/['’]/g, ''));
      const kapitalWert = zahl(kapitalText.replace(/^USD\s/, ''));
      const hochWert = zahl(hochText);
      const gerechnet = Math.round(Math.abs((kapitalWert - hochWert) / hochWert * 100) * 10) / 10;
      if (gerechnet !== 0) befunde.push(`Abstand am Hochpunkt ist nicht 0 (${gerechnet} % aus Kapitalstand und Hochstand)`);
      if (abstand(amHoch.text) !== '0') befunde.push(`Abstand am Hochpunkt wird nicht als 0 % angezeigt («${abstand(amHoch.text) || '—'} %»)`);
      if (liveAbstand(amHoch.live) !== '0') befunde.push(`Live-Region nennt am Hochpunkt nicht 0 % («${amHoch.live}»)`);
    }
  }
  return befunde;
}

/** Jede Kapitalkurve braucht genau eine Live-Region, keine mehr und keine weniger. */
async function pruefeLiveRegionen(page) {
  return page.evaluate(() => {
    const flaechen = [...document.querySelectorAll('.wfoKurveFlaeche')];
    if (!flaechen.length) return ['Keine Kapitalkurve für die Live-Region-Prüfung gefunden'];
    const befunde = [];
    flaechen.forEach((flaeche, i) => {
      const anzahl = flaeche.querySelectorAll('.wfoKurveLive').length;
      if (anzahl !== 1) befunde.push(`Kapitalkurve ${i + 1} hat ${anzahl} Live-Regionen statt einer`);
    });
    const alle = [...document.querySelectorAll('.wfoKurveLive')];
    if (alle.length !== flaechen.length) befunde.push(`${alle.length} Live-Regionen für ${flaechen.length} Kapitalkurven`);
    alle.forEach((live, i) => {
      const rolle = live.getAttribute('role');
      const modus = live.getAttribute('aria-live');
      if (rolle !== 'status') befunde.push(`Live-Region ${i + 1} hat role="${rolle || '—'}" statt "status"`);
      if (modus !== 'polite') befunde.push(`Live-Region ${i + 1} hat aria-live="${modus || '—'}" statt "polite"`);
      let el = live, versteckt = null;
      while (el) {
        if ((el.getAttribute('aria-hidden') || '').toLowerCase() === 'true') { versteckt = el; break; }
        el = el.parentElement;
      }
      if (versteckt) befunde.push(`Live-Region ${i + 1} ist aria-hidden${versteckt === live ? '' : ` (über ${versteckt.tagName.toLowerCase()})`}`);
      const beschreibe = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : ''}`;
      let vorfahr = live.parentElement;
      while (vorfahr) {
        const cs = getComputedStyle(vorfahr);
        if (cs.display === 'none') { befunde.push(`Live-Region ${i + 1} liegt in einem display:none-Vorfahren (${beschreibe(vorfahr)})`); break; }
        if (cs.visibility === 'hidden') { befunde.push(`Live-Region ${i + 1} liegt in einem visibility:hidden-Vorfahren (${beschreibe(vorfahr)})`); break; }
        vorfahr = vorfahr.parentElement;
      }
    });
    return befunde;
  });
}

/** Die vier Eckwerte im aria-label müssen zur sichtbaren Fusszeile passen. */
async function pruefeAriaWerte(page, ansicht) {
  return page.evaluate((ansicht) => {
    const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
    const fuss = box && box.closest('.wfoKurve').querySelector('.wfoKurveFuss');
    const aria = (box && box.querySelector('svg') && box.querySelector('svg').getAttribute('aria-label')) || '';
    const text = fuss ? fuss.innerText.replace(/\s+/g, ' ').trim() : '';
    const wert = (t, name) => (t.match(new RegExp(`${name}\\s+USD\\s+([0-9'’]+)`)) || [])[1] || '';
    const befunde = [];
    for (const name of ['Start', 'Tief', 'Hoch', 'Ende']) {
      const a = wert(aria, name);
      const f = wert(text, name);
      if (!a) befunde.push(`aria-label nennt ${name} nicht mit USD-Betrag`);
      else if (!f) befunde.push(`Fusszeile nennt ${name} nicht mit USD-Betrag`);
      else if (a !== f) befunde.push(`aria-label nennt ${name} USD ${a}, Fusszeile USD ${f}`);
    }
    return befunde;
  }, ansicht);
}

/** Der Hinweis unter der Kurve zeigt ← und → als echte kbd-Tasten. */
async function pruefeKurvenHinweis(page, ansicht) {
  return page.evaluate((ansicht) => {
    const svg = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche svg`);
    const box = svg && svg.closest('.wfoKurve');
    const hinweis = box && box.querySelector('.wfoKurveHinweis');
    if (!hinweis) return ['Kurven-Hinweis fehlt'];
    const tasten = [...hinweis.querySelectorAll('kbd')];
    const texte = tasten.map(k => k.textContent.trim());
    const ohneTasten = hinweis.cloneNode(true);
    ohneTasten.querySelectorAll('kbd').forEach(k => k.remove());
    const rest = ohneTasten.textContent.replace(/\s+/g, ' ').trim();
    const befunde = [];
    if (!texte.includes('←') || !texte.includes('→')) befunde.push(`Kurven-Hinweis ohne kbd-Tasten für ← und → («${hinweis.textContent.replace(/\s+/g, ' ').trim()}», kbd: ${texte.join(' ') || 'keine'})`);
    if (/[←→]/.test(rest)) befunde.push(`Pfeile stehen im Hinweis ausserhalb von kbd («${rest}»)`);
    tasten.forEach((k, i) => {
      const r = k.getBoundingClientRect();
      if (!r.width || !r.height || getComputedStyle(k).visibility === 'hidden') befunde.push(`kbd-Taste «${texte[i]}» ist nicht sichtbar`);
    });
    return befunde;
  }, ansicht);
}

/** Die Live-Region muss für Screenreader da, aber visuell verborgen sein. */
async function pruefeLiveVerborgen(page, ansicht) {
  const stand = await page.evaluate((ansicht) => {
    const live = document.querySelector(`#v-${ansicht} .wfoKurveLive`);
    const cs = getComputedStyle(live);
    const r = live.getBoundingClientRect();
    return {
      text: live.textContent.trim(),
      breite: r.width,
      hoehe: r.height,
      display: cs.display,
      visibility: cs.visibility,
      overflow: cs.overflow,
    };
  }, ansicht);
  const befunde = [];
  if (!/USD\s/.test(stand.text)) befunde.push('Live-Region ist beim Fokus nicht gefüllt');
  if (stand.display === 'none' || stand.visibility === 'hidden') befunde.push('Live-Region ist auch für Screenreader ausgeblendet');
  if (stand.breite > 1.5 || stand.hoehe > 1.5) befunde.push(`Live-Region ist sichtbar gross (${Math.round(stand.breite)}×${Math.round(stand.hoehe)} px)`);
  if (stand.overflow !== 'hidden') befunde.push(`Live-Region schneidet ihren Text nicht ab (overflow: ${stand.overflow})`);
  return befunde;
}

/** Tabbt von oben durch die Seite, bis die Kapitalkurve den Fokus hat. */
async function tabbeZurKurve(page, ansicht) {
  await page.evaluate(() => {
    if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur();
    window.scrollTo(0, 0);
  });
  await page.waitForTimeout(80);
  const grenze = 160;
  let schritte = 0;
  let letzter = '';
  let wiederholt = 0;
  for (let i = 0; i < grenze; i++) {
    await page.keyboard.press('Tab');
    schritte++;
    const info = await page.evaluate((ansicht) => {
      const a = document.activeElement;
      const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
      const svg = box && box.querySelector('svg');
      if (a && a !== svg) window.__text250VorKurve = a;
      const klasse = a && a.className ? String(a.className.baseVal ?? a.className).split(' ')[0] : '';
      return {
        kurve: !!svg && a === svg,
        name: a ? `${a.tagName}${klasse ? '.' + klasse : ''}«${(a.innerText || a.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 30)}»` : 'nichts',
      };
    }, ansicht);
    if (info.kurve) return { erreicht: true, schritte, letzter: info.name };
    if (info.name === letzter) wiederholt++; else wiederholt = 0;
    letzter = info.name;
    if (wiederholt >= 3) break;
  }
  return { erreicht: false, schritte, letzter };
}

/** Tabbt zur Kurve und prüft Pfeiltasten, Home/Ende und die Live-Region. */
async function pruefeKurvenTastatur(page, ansicht) {
  const svg = page.locator(`#v-${ansicht} .wfoKurveFlaeche svg`);
  if (!(await svg.count())) return null;
  const befunde = [];
  befunde.push(...await pruefeLiveRegionen(page));
  await page.mouse.move(0, 0);
  await page.waitForTimeout(80);
  const lese = () => page.evaluate((ansicht) => {
    const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
    const svg = box.querySelector('svg');
    const tipp = box.querySelector('.wfoKurveTipp');
    const live = box.querySelector('.wfoKurveLive');
    const zeiger = box.querySelector('.wfoKurveZeiger');
    const cs = getComputedStyle(tipp);
    const csSvg = getComputedStyle(svg);
    const tr = tipp.getBoundingClientRect();
    const br = box.getBoundingClientRect();
    return {
      fokus: document.activeElement === svg,
      fokussierbar: svg.getAttribute('tabindex') === '0',
      ring: csSvg.outlineStyle !== 'none' && parseFloat(csSvg.outlineWidth) > 0 && csSvg.outlineColor !== 'rgba(0, 0, 0, 0)',
      outline: `${csSvg.outlineStyle} ${csSvg.outlineWidth} ${csSvg.outlineColor}`,
      aria: svg.getAttribute('aria-label') || '',
      sichtbar: cs.visibility === 'visible' && Number(cs.opacity) > 0.9,
      text: tipp.innerText.replace(/\s+/g, ' ').trim(),
      live: live.textContent.trim(),
      zeiger: zeiger.getAttribute('x1'),
      scrollY: Math.round(scrollY),
      links: tr.left, rechts: tr.right, oben: tr.top, unten: tr.bottom,
      kastenLinks: br.left, kastenRechts: br.right, kastenOben: br.top, kastenUnten: br.bottom,
      viewportBreite: innerWidth, viewportHoehe: innerHeight,
    };
  }, ansicht);

  const tab = await tabbeZurKurve(page, ansicht);
  if (!tab.erreicht) {
    befunde.push(`Kapitalkurve nach ${tab.schritte} Tab-Schritten nicht erreicht (zuletzt: ${tab.letzter})`);
    await svg.evaluate(el => el.focus());
  }
  await page.waitForTimeout(100);
  let stand = await lese();
  if (!stand.fokussierbar) befunde.push('Kurve ist nicht per Tab erreichbar (tabindex fehlt)');
  if (!stand.fokus) befunde.push('Kurve lässt sich nicht per Tastatur fokussieren');
  if (tab.erreicht && !stand.ring) befunde.push(`Fokusring der Kapitalkurve fehlt (outline ${stand.outline})`);
  if (!/Pfeiltasten/.test(stand.aria)) befunde.push('aria-label der Kurve nennt die Pfeiltasten nicht');
  if (!/Home[^.]{0,40}Ende/.test(stand.aria)) befunde.push('aria-label der Kurve nennt Home und Ende nicht');
  befunde.push(...await pruefeAriaWerte(page, ansicht));
  if (!stand.sichtbar) befunde.push('Tooltip erscheint beim Fokus nicht');
  if (!/USD\s/.test(stand.text) || !/\d{2}\.\d{2}\.\d{4}/.test(stand.text)) befunde.push(`Tooltip beim Fokus unvollständig: «${stand.text}»`);
  if (!/USD\s/.test(stand.live)) befunde.push('Live-Region bleibt beim Fokus leer');
  if (!/\d{2}\.\d{2}\.\d{4}/.test(stand.live)) befunde.push('Live-Region ohne Datum beim Fokus');
  const a11y = await page.locator(`#v-${ansicht} .wfoKurveFlaeche`).ariaSnapshot();
  const statusZeile = a11y.split('\n').find(z => /^\s*-\s+status:/.test(z)) || '';
  if (stand.live && !statusZeile) befunde.push('Live-Region fehlt im Accessibility-Baum (kein status-Knoten)');
  else if (stand.live && !statusZeile.includes(stand.live)) befunde.push(`Live-Region erscheint im Accessibility-Baum nicht mit ihrem Text («${statusZeile.trim()}» statt «${stand.live}»)`);
  befunde.push(...await pruefeKurvenHinweis(page, ansicht));
  befunde.push(...await pruefeLiveVerborgen(page, ansicht));
  befunde.push(...lageBefunde(stand));
  const betrag = t => (String(t).match(/USD\s[0-9'’.,]+/) || [''])[0];
  const betragZahl = t => (String(t).match(/USD\s([0-9'’]+)/) || [''])[1] || '';
  const alsZahl = s => Number(String(s).replace(/['’]/g, ''));
  const ariaWert = name => ((stand.aria.split(name + ' USD ')[1] || '').match(/^[0-9'’]+/) || [''])[0];
  const startZeiger = stand.zeiger;
  const startLive = stand.live;
  const scrollStart = stand.scrollY;

  await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(80);
  stand = await lese();
  if (stand.zeiger === startZeiger) befunde.push('Pfeil rechts bewegt den Zeiger nicht');
  if (!/USD\s/.test(stand.live)) befunde.push('Live-Region bleibt nach Pfeil rechts leer');
  else if (betrag(stand.text) && !stand.live.includes(betrag(stand.text))) befunde.push(`Live-Region nennt nicht den Wert des Tooltips («${stand.live}» statt «${betrag(stand.text)}»)`);
  const a11yNach = await page.locator(`#v-${ansicht} .wfoKurveFlaeche`).ariaSnapshot();
  const statusNach = a11yNach.split('\n').find(z => /^\s*-\s+status:/.test(z)) || '';
  if (!statusNach) befunde.push('Status-Knoten fehlt nach Pfeil rechts im Accessibility-Baum');
  else if (!stand.live || !statusNach.includes(stand.live)) befunde.push(`Status-Knoten nennt nach Pfeil rechts nicht den Text der Live-Region («${statusNach.trim()}» statt «${stand.live}»)`);
  else if (stand.live !== startLive && statusNach === statusZeile) befunde.push('Status-Knoten bleibt trotz geändertem Live-Text nach Pfeil rechts unverändert');
  if (stand.scrollY !== scrollStart) befunde.push(`Pfeil rechts scrollt die Seite (${scrollStart} → ${stand.scrollY})`);
  befunde.push(...lageBefunde(stand));

  await page.keyboard.press('End');
  await page.waitForTimeout(80);
  const ende = await lese();
  if (ende.zeiger === startZeiger) befunde.push('Ende springt nicht an den letzten Punkt');
  if (ende.live === startLive) befunde.push('Live-Region bleibt bei Ende unverändert');
  else if (betrag(ende.text) && !ende.live.includes(betrag(ende.text))) befunde.push(`Live-Region nennt bei Ende nicht den Wert des Tooltips («${ende.live}» statt «${betrag(ende.text)}»)`);
  if (ende.scrollY !== scrollStart) befunde.push(`Ende scrollt die Seite (${scrollStart} → ${ende.scrollY})`);
  befunde.push(...lageBefunde(ende));

  // Extremwerte direkt aus den API-Daten des gewählten Kandidaten bestimmen.
  let apiPunkte = [];
  const api = await page.evaluate(async () => {
    const antwort = await fetch('/api/report');
    const bericht = antwort.ok ? await antwort.json() : null;
    const li = document.querySelector('#labList .li.on');
    return {
      ok: Boolean(bericht),
      status: antwort.status,
      validierungen: bericht?.validierungen || [],
      name: li?.querySelector('b')?.textContent.trim() || '',
      parameter: li?.querySelector('small')?.textContent.trim() || '',
    };
  });
  const parameterText = p => Object.entries(p || {}).map(([a, b]) => `${a}=${b}`).join(', ');
  const kandidat = api.validierungen.find(c => `${c.symbol} · ${c.strategie}` === api.name && parameterText(c.parameter) === api.parameter);
  if (!api.ok) {
    befunde.push(`API-Daten für die Extremwerte nicht lesbar (HTTP ${api.status})`);
  } else if (!kandidat) {
    befunde.push(`Gewählter Kandidat «${api.name}» nicht in den API-Daten gefunden`);
  } else {
    const roh = (kandidat.kapitalkurve || []).filter(p => Array.isArray(p) && Number.isFinite(Number(p[1])));
    const schritt = Math.max(1, Math.ceil(roh.length / 240));
    const punkte = roh.filter((_, i) => i % schritt === 0);
    if (punkte.length && punkte[punkte.length - 1] !== roh[roh.length - 1]) punkte.push(roh[roh.length - 1]);
    apiPunkte = punkte;
    const gezeichnet = await page.evaluate((ansicht) => {
      const verlauf = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche polyline`);
      const points = verlauf?.getAttribute('points')?.trim() || '';
      return points ? points.split(/\s+/).length : 0;
    }, ansicht);
    if (gezeichnet !== punkte.length) befunde.push(`Kurve zeichnet ${gezeichnet} Punkte, die API-Ausdünnung ergibt ${punkte.length}`);
    const werte = punkte.map(p => Number(p[1]));
    if (werte.length < 2) {
      befunde.push('Extremwerte der API-Punkte liessen sich nicht ermitteln');
    } else {
      const tief = ariaWert('Tief'), hoch = ariaWert('Hoch');
      const tiefWert = Math.round(Math.min(...werte)), hochWert = Math.round(Math.max(...werte));
      if (tief && alsZahl(tief) !== tiefWert) befunde.push(`aria-label Tief USD ${tief} stimmt nicht mit dem Minimum der API-Punkte (USD ${tiefWert}) überein`);
      if (hoch && alsZahl(hoch) !== hochWert) befunde.push(`aria-label Hoch USD ${hoch} stimmt nicht mit dem Maximum der API-Punkte (USD ${hochWert}) überein`);
    }
  }

  await page.keyboard.press('Home');
  await page.waitForTimeout(80);
  const anfang = await lese();
  if (anfang.zeiger !== startZeiger) befunde.push(`Home kehrt nicht zum ersten Punkt zurück (${anfang.zeiger} statt ${startZeiger})`);
  if (anfang.live !== startLive) befunde.push(`Live-Region kehrt bei Home nicht zur Startansage zurück («${anfang.live}» statt «${startLive}»)`);
  befunde.push(...lageBefunde(anfang));

  const ariaStart = ariaWert('Start'), ariaEnde = ariaWert('Ende');
  const tippStart = betragZahl(anfang.text), tippEnde = betragZahl(ende.text);
  if (ariaStart && tippStart && ariaStart !== tippStart) befunde.push(`aria-label Start USD ${ariaStart} stimmt nicht mit Tooltip bei Home (USD ${tippStart}) überein`);
  if (ariaEnde && tippEnde && ariaEnde !== tippEnde) befunde.push(`aria-label Ende USD ${ariaEnde} stimmt nicht mit Tooltip bei Ende (USD ${tippEnde}) überein`);

  // Start, Viertel, Mitte, Dreiviertel und Ende gegen die API-Zeitstempel prüfen.
  if (apiPunkte.length >= 2) {
    const apiDatum = t => String(t || '').slice(0, 10).split('-').reverse().join('.');
    const apiWert = p => Math.round(Number(p[1]));
    const tooltipDatum = t => (String(t).match(/\b\d{2}\.\d{2}\.\d{4}\b/) || [''])[0];
    const tooltipWert = t => alsZahl(betragZahl(t));
    const tooltipProzent = t => {
      const m = String(t).match(/([+-]?\d+(?:[.,]\d+)?)\s*%/);
      return m ? Number(m[1].replace(',', '.')) : null;
    };
    const liveProzent = t => {
      if (/unverändert seit Start/.test(t)) return 0;
      const m = String(t).match(/(plus|minus)\s+([0-9'’]+(?:[.,]\d+)?)\s+Prozent/);
      return m ? Number(m[2].replace(/['’]/g, '').replace(',', '.')) * (m[1] === 'minus' ? -1 : 1) : null;
    };
    const tooltipAbstand = t => {
      if (/\bam Hoch\b/.test(t)) return 0;
      const m = String(t).match(/([0-9'’]+(?:[.,]\d+)?)\s*%\s*darunter/);
      return m ? Number(m[1].replace(/['’]/g, '').replace(',', '.')) : null;
    };
    const liveAbstand = t => {
      if (/\bam bisherigen Hoch\b/.test(t)) return 0;
      const m = String(t).match(/([0-9'’]+(?:[.,]\d+)?)\s+Prozent unter dem bisherigen Hoch/);
      return m ? Number(m[1].replace(/['’]/g, '').replace(',', '.')) : null;
    };
    const tooltipHoch = t => {
      const m = String(t).match(/Hoch bis hier USD\s*([0-9'’]+)/);
      return m ? Number(m[1].replace(/['’]/g, '')) : null;
    };
    const liveHoch = t => {
      const m = String(t).match(/Hoch von USD\s*([0-9'’]+)/);
      return m ? Number(m[1].replace(/['’]/g, '')) : null;
    };
    const startWert = Number(apiPunkte[0][1]);
    const erwarteterProzent = p => Math.abs(startWert) > 1e-9 ? Math.round((Number(p[1]) - startWert) / startWert * 100 * 10) / 10 || 0 : 0;
    let spitze = -Infinity;
    const hochWerte = apiPunkte.map(p => {
      spitze = Math.max(spitze, Number(p[1]));
      return spitze;
    });
    const erwarteterAbstand = (p, hoch) => Math.abs(Number(hoch)) > 1e-9 ? Math.round((Number(hoch) - Number(p[1])) / Number(hoch) * 100 * 10) / 10 || 0 : 0;
    const pruefeApi = (name, text, p, live, hoch) => {
      if (tooltipDatum(text) !== apiDatum(p[0])) befunde.push(`${name}: Tooltip-Datum ${tooltipDatum(text) || '—'} statt API ${apiDatum(p[0])}`);
      if (tooltipWert(text) !== apiWert(p)) befunde.push(`${name}: Tooltip-Kapital USD ${tooltipWert(text)} statt API USD ${apiWert(p)}`);
      const berechnet = erwarteterProzent(p);
      const tProzent = tooltipProzent(text);
      if (tProzent == null) befunde.push(`${name}: Tooltip-Prozent nicht lesbar`);
      else if (tProzent !== berechnet) befunde.push(`${name}: Tooltip-Prozent ${tProzent} statt berechnet ${berechnet} % ab Start`);
      const erwartetesHoch = Math.round(Number(hoch));
      const tHoch = tooltipHoch(text);
      if (tHoch == null) befunde.push(`${name}: Tooltip-Hochstand nicht lesbar`);
      else if (tHoch !== erwartetesHoch) befunde.push(`${name}: Tooltip-Hochstand USD ${tHoch} statt fortgeschriebenem API-Hoch USD ${erwartetesHoch}`);
      const abstand = erwarteterAbstand(p, hoch);
      const tAbstand = tooltipAbstand(text);
      if (tAbstand == null) befunde.push(`${name}: Tooltip-Abstand nicht lesbar`);
      else if (tAbstand !== abstand) befunde.push(`${name}: Tooltip-Abstand ${tAbstand} statt berechnet ${abstand} % zum Hoch`);
      if (live) {
        if (tooltipDatum(live) !== apiDatum(p[0])) befunde.push(`${name}: Live-Datum ${tooltipDatum(live) || '—'} statt API ${apiDatum(p[0])}`);
        if (tooltipWert(live) !== apiWert(p)) befunde.push(`${name}: Live-Kapital USD ${tooltipWert(live)} statt API USD ${apiWert(p)}`);
        const lProzent = liveProzent(live);
        if (lProzent == null) befunde.push(`${name}: Live-Prozent nicht lesbar`);
        else if (lProzent !== berechnet) befunde.push(`${name}: Live-Prozent ${lProzent} statt berechnet ${berechnet} % ab Start`);
        const lHoch = liveHoch(live);
        if (lHoch == null) befunde.push(`${name}: Live-Hochstand nicht lesbar`);
        else if (lHoch !== erwartetesHoch) befunde.push(`${name}: Live-Hochstand USD ${lHoch} statt fortgeschriebenem API-Hoch USD ${erwartetesHoch}`);
        const lAbstand = liveAbstand(live);
        if (lAbstand == null) befunde.push(`${name}: Live-Abstand nicht lesbar`);
        else if (lAbstand !== abstand) befunde.push(`${name}: Live-Abstand ${lAbstand} statt berechnet ${abstand} % zum Hoch`);
      }
    };
    pruefeApi('Startpunkt', anfang.text, apiPunkte[0], anfang.live, hochWerte[0]);
    pruefeApi('Endpunkt', ende.text, apiPunkte[apiPunkte.length - 1], ende.live, hochWerte[hochWerte.length - 1]);
    const n = apiPunkte.length - 1;
    const proben = [
      ['Viertelpunkt', Math.floor(n * 0.25)],
      ['Mittelpunkt', Math.floor(n / 2)],
      ['Dreiviertelpunkt', Math.floor(n * 0.75)],
    ];
    const kasten = await svg.boundingBox();
    if (!kasten) {
      befunde.push('Kurve für die Stichprobenpunkte nicht sichtbar');
    } else {
      for (const [name, index] of proben) {
        await page.mouse.move(kasten.x + kasten.width * (index / n), kasten.y + kasten.height / 2);
        await page.waitForTimeout(120);
        const stand = await lese();
        pruefeApi(name, stand.text, apiPunkte[index], stand.live, hochWerte[index]);
      }
      // Dieselben fünf Stichproben per Tastatur ansteuern: Home, dann mit
      // Pfeil rechts bis Viertel, Mitte und Dreiviertel, zuletzt Ende.
      await svg.evaluate(el => el.focus());
      await page.keyboard.press('Home');
      await page.waitForTimeout(80);
      let tastaturIndex = 0;
      let tastaturStand = await lese();
      pruefeApi('Tastatur-Startpunkt', tastaturStand.text, apiPunkte[0], tastaturStand.live, hochWerte[0]);
      for (const [name, index] of [...proben, ['Endpunkt', n]]) {
        while (tastaturIndex < index) {
          await page.keyboard.press('ArrowRight');
          tastaturIndex++;
        }
        await page.waitForTimeout(60);
        tastaturStand = await lese();
        pruefeApi(`Tastatur-${name}`, tastaturStand.text, apiPunkte[index], tastaturStand.live, hochWerte[index]);
      }
    }
  }

  if (tab.erreicht) {
    await page.keyboard.press('Shift+Tab');
    await page.waitForTimeout(80);
    const zurueck = await page.evaluate((ansicht) => {
      const name = e => {
        const klasse = e && e.className ? String(e.className.baseVal ?? e.className).split(' ')[0] : '';
        return e ? `${e.tagName}${klasse ? '.' + klasse : ''}«${(e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 30)}»` : 'nichts';
      };
      const vor = window.__text250VorKurve;
      return { korrekt: !!vor && document.activeElement === vor, vor: name(vor), jetzt: name(document.activeElement) };
    }, ansicht);
    if (!zurueck.korrekt) befunde.push(`Shift+Tab springt nicht zum vorherigen Element (erwartet ${zurueck.vor}, fokussiert ${zurueck.jetzt})`);
  }

  await svg.evaluate(el => el.focus());
  await page.waitForTimeout(60);
  const leseWeiter = () => page.evaluate((ansicht) => {
    const a = document.activeElement;
    const svg = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche svg`);
    const klasse = a && a.className ? String(a.className.baseVal ?? a.className).split(' ')[0] : '';
    const cs = a ? getComputedStyle(a) : null;
    const r = a ? a.getBoundingClientRect() : null;
    return {
      kurve: a === svg,
      body: !a || a === document.body,
      sichtbar: !!a && a !== document.body && r.width > 0 && r.height > 0 && cs.visibility !== 'hidden',
      ring: !!cs && cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0 && cs.outlineColor !== 'rgba(0, 0, 0, 0)',
      outline: cs ? `${cs.outlineStyle} ${cs.outlineWidth} ${cs.outlineColor}` : '—',
      name: a ? `${a.tagName}${klasse ? '.' + klasse : ''}«${(a.innerText || a.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 30)}»` : 'nichts',
    };
  }, ansicht);
  await page.keyboard.press('Tab');
  await page.waitForTimeout(80);
  let weiter = await leseWeiter();
  if (weiter.kurve) befunde.push('Tab bleibt auf der Kapitalkurve');
  else if (weiter.body) {
    // Am Ende der Tab-Reihenfolge springt der Browser auf body; der nächste Tab muss weiterführen.
    await page.keyboard.press('Tab');
    await page.waitForTimeout(80);
    weiter = await leseWeiter();
    if (weiter.kurve || weiter.body) befunde.push('Tab führt von der Kapitalkurve zu keinem nächsten Element');
  }
  if (!weiter.kurve && !weiter.body) {
    if (!weiter.sichtbar) befunde.push(`Fokussiertes Element nach Tab ist nicht sichtbar (${weiter.name})`);
    else if (!weiter.ring) befunde.push(`Fokusring fehlt nach Tab-Wechsel (${weiter.name}: outline ${weiter.outline})`);
  }

  await svg.evaluate(el => el.blur());
  await page.waitForTimeout(80);
  const nach = await lese();
  if (nach.sichtbar) befunde.push('Tooltip bleibt nach dem Verlassen sichtbar');
  if (nach.live) befunde.push('Live-Region bleibt nach dem Verlassen gefüllt');
  if (nach.ring) befunde.push(`Fokusring der Kapitalkurve bleibt nach dem Verlassen sichtbar (outline ${nach.outline})`);
  return befunde;
}

/** Eine frische Lab-Seite mit installierter Playwright-Uhr. */
async function oeffneLabSeite(browser, url, breite, initSkript = null) {
  const page = await browser.newPage({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
  const seitenfehler = [];
  page.on('pageerror', err => seitenfehler.push(String(err)));
  try {
    await page.clock.install();
    if (initSkript) await page.addInitScript(initSkript);
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.locator('.nav[data-v="lab"]').click();
    await page.locator('#labList .li').first().waitFor({ state: 'visible', timeout: 5000 });
    return { page, seitenfehler };
  } catch (fehler) {
    await page.close();
    throw fehler;
  }
}

/**
 * Der Auto-Refresh darf eine fokussierte Lab-Kurve nicht neu aufbauen: Sonst
 * gehen Fokus, Tooltip und Live-Region mitten in der Tastaturbedienung
 * verloren. Der echte 8-Sekunden-Callback wird unter der Playwright-Uhr
 * gezielt ausgelöst; so hängt dieser Test nicht an einem echten Zeitfenster.
 * Ein einziger Marker belegt beides: Er erscheint nach `R = neu` sichtbar in
 * der Kopfzeile und darf in der fokussierten Lab-Liste nicht auftauchen.
 */
async function pruefeLabAutoRefreshAufSeite(page, ansicht, optionen = {}) {
  const befunde = [];
  if (!await waehleKurvenKandidat(page)) return ['Auto-Refresh-Prüfung ohne Kapitalkurve'];

  const svg = page.locator(`#v-${ansicht} .wfoKurveFlaeche svg`);
  if (!(await svg.count())) return ['Auto-Refresh-Prüfung ohne Kapitalkurve'];
  await page.mouse.move(0, 0);
  await svg.evaluate(el => el.focus());
  const lese = () => page.evaluate((ansicht) => {
    const box = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche`);
    const svg = box.querySelector('svg');
    return {
      fokus: document.activeElement === svg,
      text: box.querySelector('.wfoKurveTipp').innerText.replace(/\s+/g, ' ').trim(),
      live: box.querySelector('.wfoKurveLive').textContent.trim(),
      zeiger: box.querySelector('.wfoKurveZeiger').getAttribute('x1'),
    };
  }, ansicht);
  const vorher = await lese();
  if (!vorher.fokus || !vorher.text || !vorher.live) {
    befunde.push('Auto-Refresh-Prüfung konnte die Kapitalkurve nicht fokussieren');
    return befunde;
  }

  const stempel = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  const marker = `refresh-${stempel}`;
  const timeout = Symbol('refresh-timeout');
  let meldeRefresh;
  let routeFehler = null;
  const antwortVersprechen = new Promise(resolve => { meldeRefresh = resolve; });
  const handler = async route => {
    try {
      const antwort = await route.fetch();
      if (!antwort.ok()) {
        await route.fulfill({ response: antwort });
        meldeRefresh({ status: antwort.status(), ok: false });
        return;
      }
      const daten = await antwort.json();
      if (!daten || typeof daten !== 'object' || Array.isArray(daten)) {
        throw new Error('Bericht ist kein JSON-Objekt');
      }
      if (!Array.isArray(daten.validierungen) || daten.validierungen.length === 0) {
        throw new Error('Bericht enthält keine Validierungen');
      }
      for (const kandidat of daten.validierungen) {
        if (kandidat && typeof kandidat === 'object') kandidat.symbol = marker;
      }
      daten.datenquelle = marker;
      await route.fulfill({ response: antwort, json: daten });
      meldeRefresh({ status: antwort.status(), ok: true });
    } catch (fehler) {
      routeFehler = fehler instanceof Error ? fehler.message : String(fehler);
      await route.abort().catch(() => {});
      meldeRefresh(null);
    }
  };
  await page.route('**/api/report', handler);
  if (optionen.erzwingeRerender) {
    // Negativfall: Fokus verlassen, damit der Guard den Ansichts-Render nicht
    // mehr pausiert und die Lab-Liste den Datenmarker sichtbar zeichnet.
    await svg.evaluate(el => el.blur());
    await page.mouse.move(0, 0);
  }
  await page.clock.runFor(8000);
  let timeoutId;
  const timeoutVersprechen = new Promise(resolve => {
    timeoutId = setTimeout(() => resolve(timeout), 5000);
  });
  const antwort = await Promise.race([antwortVersprechen, timeoutVersprechen]);
  clearTimeout(timeoutId);
  if (antwort === timeout) {
    befunde.push('Auto-Refresh lieferte nach dem Vorspulen keine Antwort');
  } else if (!antwort) {
    befunde.push(`Auto-Refresh-Antwort konnte nicht geprüft werden${routeFehler ? ` (${routeFehler})` : ''}`);
  } else if (!antwort.ok || antwort.status !== 200) {
    befunde.push(`Auto-Refresh antwortet mit HTTP ${antwort.status}`);
  } else {
    const kopfSichtbar = await page.waitForFunction(
      m => {
        const banner = document.querySelector('#banner');
        if (!banner || !banner.textContent.includes(m)) return false;
        const stil = getComputedStyle(banner);
        const kasten = banner.getBoundingClientRect();
        return stil.display !== 'none' && stil.visibility !== 'hidden'
          && kasten.width > 0 && kasten.height > 0;
      },
      marker, { timeout: 3000 },
    ).then(() => true).catch(() => false);
    if (!kopfSichtbar) befunde.push('Auto-Refresh zeigt den Kopfmarker nicht sichtbar in der Kopfzeile');

    const listeNachher = await page.locator('#labList').innerText();
    if (listeNachher.includes(marker)) {
      befunde.push('Auto-Refresh zeichnet die Lab-Liste trotz fokussierter Kurve neu');
    }
  }
  await page.unroute('**/api/report', handler).catch(() => {});

  const nachher = await lese();
  if (!nachher.fokus) befunde.push('Auto-Refresh nimmt der Kapitalkurve den Fokus');
  if (nachher.text !== vorher.text) befunde.push(`Auto-Refresh verändert den Tooltip («${nachher.text || 'leer'}» statt «${vorher.text}»)`);
  if (nachher.live !== vorher.live) befunde.push(`Auto-Refresh verändert die Live-Region («${nachher.live || 'leer'}» statt «${vorher.live}»)`);
  if (nachher.zeiger !== vorher.zeiger) befunde.push(`Auto-Refresh verschiebt den Zeiger (${nachher.zeiger} statt ${vorher.zeiger})`);

  // Nach dem Verlassen des Lab-Fokus muss der nächste Refresh die Kurve
  // wieder rendern. Ein zweiter Marker belegt das, ohne den Nachweis der
  // unveränderten Ansicht oben abzuschwächen.
  if (!optionen.ohneNachFokus) {
    const nachMarker = `refresh-nach-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    let meldeNach;
    const nachAntwort = new Promise(resolve => { meldeNach = resolve; });
    const nachHandler = async route => {
      try {
        const antwort = await route.fetch();
        if (!antwort.ok()) {
          await route.fulfill({ response: antwort });
          meldeNach({ status: antwort.status(), ok: false });
          return;
        }
        const daten = await antwort.json();
        for (const kandidat of (Array.isArray(daten.validierungen) ? daten.validierungen : [])) {
          if (kandidat && typeof kandidat === 'object') kandidat.symbol = nachMarker;
        }
        daten.datenquelle = nachMarker;
        await route.fulfill({ response: antwort, json: daten });
        meldeNach({ status: antwort.status(), ok: true });
      } catch (fehler) {
        routeFehler = fehler instanceof Error ? fehler.message : String(fehler);
        await route.abort().catch(() => {});
        meldeNach(null);
      }
    };
    await page.route('**/api/report', nachHandler);
    await svg.evaluate(el => el.blur());
    await page.mouse.move(0, 0);
    await page.clock.runFor(8000);
    let nachTimeoutId;
    const nachTimeout = new Promise(resolve => {
      nachTimeoutId = setTimeout(() => resolve(timeout), 5000);
    });
    const nach = await Promise.race([nachAntwort, nachTimeout]);
    clearTimeout(nachTimeoutId);
    if (nach === timeout) {
      befunde.push('Auto-Refresh nach dem Verlassen des Lab-Fokus lieferte keine Antwort');
    } else if (!nach) {
      befunde.push(`Auto-Refresh nach dem Verlassen des Lab-Fokus nicht prüfbar${routeFehler ? ` (${routeFehler})` : ''}`);
    } else if (!nach.ok || nach.status !== 200) {
      befunde.push(`Auto-Refresh nach dem Verlassen des Lab-Fokus antwortet mit HTTP ${nach.status}`);
    } else {
      const gerendert = await page.waitForFunction(
        m => (document.querySelector('#labList')?.innerText || '').includes(m),
        nachMarker, { timeout: 3000 },
      ).then(() => true).catch(() => false);
      if (!gerendert) befunde.push('Nach dem Verlassen des Lab-Fokus rendert der nächste Refresh die Kurve nicht');
      const kurveSichtbar = await page.evaluate((ansicht) => {
        const svg = document.querySelector(`#v-${ansicht} .wfoKurveFlaeche svg`);
        const linie = svg?.querySelector('polyline');
        const kasten = svg?.getBoundingClientRect();
        return Boolean(linie && (linie.getAttribute('points') || '').trim()
          && kasten && kasten.width > 0 && kasten.height > 0);
      }, ansicht);
      if (!kurveSichtbar) befunde.push('Nach dem Verlassen des Lab-Fokus ist die Kapitalkurve nicht sichtbar');
    }
    await page.unroute('**/api/report', nachHandler).catch(() => {});
  }
  return befunde;
}

async function pruefeLabAutoRefresh(browser, url, ansicht, breite = LAB_FOKUS_BREITE) {
  const { page, seitenfehler } = await oeffneLabSeite(browser, url, breite);
  try {
    const befunde = await pruefeLabAutoRefreshAufSeite(page, ansicht);
    if (seitenfehler.length) befunde.push(`Lab-Seitenfehler: ${seitenfehler.join('; ')}`);
    return befunde;
  } finally {
    await page.close();
  }
}

/**
 * Negativtest für den Refresh-Guard: Er muss ausbleibenden Refresh und ein
 * erzwungenes Re-Render der Lab-Liste erkennen. Beide Fehlerbilder werden
 * gezielt injiziert; nur wenn der Guard sie meldet, ist er wirksam.
 */
async function pruefeLabAutoRefreshNegativ(browser, url, breite) {
  const befunde = [];

  // 1. Ausbleibender Refresh: Der Acht-Sekunden-Aufruf wird vor dem Laden
  //    blockiert. Der Guard darf nicht stillschweigend bestehen.
  const ohne = await oeffneLabSeite(browser, url, breite, () => {
    const original = window.setInterval;
    window.setInterval = (fn, ms, ...rest) => {
      if (ms === 8000) return 0;
      return original(fn, ms, ...rest);
    };
  });
  try {
    const ohneBefunde = await pruefeLabAutoRefreshAufSeite(ohne.page, 'lab', { ohneNachFokus: true });
    if (!ohneBefunde.some(text => /keine Antwort/.test(text))) {
      befunde.push(`Negativtest erkennt ausbleibenden Refresh nicht («${ohneBefunde.join('; ') || 'keine Befunde'}»)`);
    }
  } finally {
    await ohne.page.close();
  }

  // 2. Erzwungenes Re-Render: Der Guard muss den Datenmarker in der neu
  //    gezeichneten Lab-Liste sehen.
  const mit = await oeffneLabSeite(browser, url, breite);
  try {
    const mitBefunde = await pruefeLabAutoRefreshAufSeite(mit.page, 'lab', { erzwingeRerender: true, ohneNachFokus: true });
    if (!mitBefunde.some(text => /zeichnet die Lab-Liste/.test(text))) {
      befunde.push(`Negativtest erkennt erzwungenes Re-Render nicht («${mitBefunde.join('; ') || 'keine Befunde'}»)`);
    }
  } finally {
    await mit.page.close();
  }

  return befunde;
}

/**
 * Zwei Regressionstests für den Lab-Guard: Fokus auf einem Lab-Knopf und in
 * einem ausgeblendeten Lab darf den Ansichts-Render nicht blockieren. Die
 * API-Antwort erhält einen eindeutigen Marker in allen Kandidatensymbolen; ein
 * Rückfall auf den breiten #v-lab-Guard überspringt den Render und der Marker
 * fehlt anschliessend in #labList.
 */
const LAB_FOKUS_VARIANTEN = [
  {
    id: 'knopf',
    label: 'einen Lab-Knopf',
    fokussiere: async (page) => {
      const eintrag = page.locator('#labList button.li').first();
      if (!(await eintrag.count())) return ['Lab-Fokus-Prüfung ohne Lab-Knopf'];
      await eintrag.focus();
      const stand = await page.evaluate(() => {
        const a = document.activeElement;
        const li = a?.closest?.('#labList button.li');
        return {
          treffer: Boolean(li),
          detail: Boolean(a?.closest?.('#labDetail')),
          tag: a ? a.tagName : '',
          text: li ? li.innerText.replace(/\s+/g, ' ').trim().slice(0, 60) : '',
        };
      });
      if (!stand.treffer || stand.detail) {
        return [`Lab-Fokus-Prüfung konnte keinen Lab-Knopf ausserhalb von #labDetail fokussieren (${stand.tag}, «${stand.text}»)`];
      }
      return [];
    },
  },
  {
    id: 'ausgeblendet',
    label: 'das ausgeblendete Lab',
    fokussiere: async (page) => {
      const stand = await page.evaluate(() => {
        const detail = document.querySelector('#labDetail');
        if (!detail) return { fehlt: true };
        // Der Fokus liegt direkt im Detail. Auch dann darf der Guard nur bei
        // sichtbarem #v-lab blockieren.
        detail.tabIndex = -1;
        detail.focus();
        const fokussiert = document.activeElement === detail;
        const lab = document.querySelector('#v-lab');
        lab.hidden = true;
        // Chromium kann den Fokus beim Ausblenden asynchron auf body setzen.
        // Der Guard soll aber auch dann nicht blockieren, wenn der Fokus im
        // ausgeblendeten Lab verbleibt; diesen Zustand fixieren wir hier.
        Object.defineProperty(document, 'activeElement', {
          configurable: true,
          get: () => detail,
        });
        return {
          fokussiert,
          hidden: lab.hidden === true,
          imDetail: Boolean(document.activeElement?.closest?.('#labDetail')),
          tag: detail.tagName,
        };
      });
      if (stand.fehlt) return ['Lab-Fokus-Prüfung ohne #labDetail'];
      if (!stand.fokussiert) return ['Lab-Fokus-Prüfung konnte das Lab-Detail nicht fokussieren'];
      if (!stand.hidden) return ['Lab-Fokus-Prüfung konnte das Lab nicht ausblenden'];
      if (!stand.imDetail) {
        return [`Lab-Fokus-Prüfung verlor den Detail-Fokus beim Ausblenden des Labs (${stand.tag})`];
      }
      return [];
    },
  },
];

async function pruefeLabFokusAutoRefresh(browser, url, breite, variante) {
  const befunde = [];
  let page;
  let seitenfehler = [];
  try {
    const geoeffnet = await oeffneLabSeite(browser, url, breite);
    page = geoeffnet.page;
    seitenfehler = geoeffnet.seitenfehler;

    const fokusBefunde = await variante.fokussiere(page);
    if (fokusBefunde.length) return [...befunde, ...fokusBefunde];

    const marker = `refresh-${variante.id}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const timeout = Symbol('lab-fokus-refresh-timeout');
    let meldeRefresh;
    let routeFehler = null;
    const antwortVersprechen = new Promise(resolve => { meldeRefresh = resolve; });
    const handler = async route => {
      try {
        const antwort = await route.fetch();
        if (!antwort.ok()) {
          await route.fulfill({ response: antwort });
          meldeRefresh({ status: antwort.status(), ok: false });
          return;
        }
        const daten = await antwort.json();
        if (!daten || typeof daten !== 'object' || Array.isArray(daten)) {
          throw new Error('Bericht ist kein JSON-Objekt');
        }
        if (!Array.isArray(daten.validierungen) || daten.validierungen.length === 0) {
          throw new Error('Bericht enthält keine Validierungen');
        }
        for (const kandidat of daten.validierungen) {
          if (kandidat && typeof kandidat === 'object') kandidat.symbol = marker;
        }
        daten.datenquelle = marker;
        await route.fulfill({ response: antwort, json: daten });
        meldeRefresh({ status: antwort.status(), ok: true });
      } catch (fehler) {
        routeFehler = fehler instanceof Error ? fehler.message : String(fehler);
        await route.abort().catch(() => {});
        meldeRefresh(null);
      }
    };
    await page.route('**/api/report', handler);
    await page.clock.runFor(8000);
    let timeoutId;
    const timeoutVersprechen = new Promise(resolve => {
      timeoutId = setTimeout(() => resolve(timeout), 5000);
    });
    const antwort = await Promise.race([antwortVersprechen, timeoutVersprechen]);
    clearTimeout(timeoutId);
    if (antwort === timeout) {
      befunde.push(`Lab-Fokus-Auto-Refresh (${variante.label}) lieferte nach dem Vorspulen keine Antwort`);
    } else if (!antwort) {
      befunde.push(`Lab-Fokus-Auto-Refresh-Antwort (${variante.label}) konnte nicht geprüft werden${routeFehler ? ` (${routeFehler})` : ''}`);
    } else if (!antwort.ok || antwort.status !== 200) {
      befunde.push(`Lab-Fokus-Auto-Refresh (${variante.label}) antwortet mit HTTP ${antwort.status}`);
    } else {
      const bannerSichtbar = await page.waitForFunction(
        m => (document.querySelector('#banner')?.textContent || '').includes(m),
        marker, { timeout: 3000 },
      ).then(() => true).catch(() => false);
      const listeSichtbar = await page.waitForFunction(
        m => (document.querySelector('#labList')?.textContent || '').includes(m),
        marker, { timeout: 3000 },
      ).then(() => true).catch(() => false);
      if (!bannerSichtbar) befunde.push(`Lab-Fokus-Auto-Refresh-Daten (${variante.label}) wurden nicht verarbeitet`);
      if (!listeSichtbar) {
        befunde.push(`Auto-Refresh hält die Lab-Liste bei Fokus auf ${variante.label} an (breiter #v-lab-Guard?)`);
      }
    }
    await page.unroute('**/api/report', handler).catch(() => {});
  } catch (fehler) {
    befunde.push(`Lab-Fokus-Prüfung (${variante.label}) fehlgeschlagen: ${fehler instanceof Error ? fehler.message : fehler}`);
  } finally {
    if (seitenfehler.length) befunde.push(`Lab-Fokus-Seitenfehler (${variante.label}): ${seitenfehler.join('; ')}`);
    if (page) await page.close();
  }
  return befunde;
}

/**
 * Legt bei Befunden einen Screenshot und einen Playwright-Trace ab, damit sich
 * Fokusverlust und versteckte Marker nachvollziehen lassen. Ohne Befund wird
 * der Trace verworfen und nichts geschrieben.
 */
async function schreibeFehlerbeleg(context, page, befunde, bilderPfad, name) {
  if (!befunde.length || !bilderPfad) {
    await context.tracing.stop().catch(() => {});
    return;
  }
  mkdirSync(bilderPfad, { recursive: true });
  const basis = join(bilderPfad, `text250-${name}`);
  await page.screenshot({ path: `${basis}.png`, fullPage: true }).catch(() => {});
  await context.tracing.stop({ path: `${basis}-trace.zip` }).catch(() => {});
  console.log(`Belege (${name}): ${basis}.png, ${basis}-trace.zip`);
}

/**
 * Prüft die Guard-Regel direkt statt nur über den Fokusverlauf: Liste, Tab und
 * body dürfen den Render nicht blockieren, das Lab-Detail samt Inhalt schon.
 * Der ausgeblendete Fall wird über den echten DOM-Zustand (#v-lab hidden) und
 * einen explizit übergebenen Knoten geprüft; document.activeElement bleibt
 * unangetastet. Zusätzlich muss die Regel am echten Fokus dasselbe liefern.
 */
async function pruefeLabGuardLogik(browser, url, breite, bilderPfad = null) {
  const befunde = [];
  const context = await browser.newContext({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.on('pageerror', err => befunde.push(`Lab-Guard-Seitenfehler: ${err}`));
  await context.tracing.start({ screenshots: true, snapshots: true });
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.locator('.nav[data-v="lab"]').click();
    const listeSichtbar = await page.locator('#labList .li').first()
      .waitFor({ state: 'visible', timeout: 5000 }).then(() => true).catch(() => false);
    if (!listeSichtbar) {
      befunde.push('Lab-Guard-Prüfung: die Lab-Liste ist nicht sichtbar (versteckte Knoten zählen nicht)');
      return befunde;
    }
    if (!await waehleKurvenKandidat(page)) befunde.push('Lab-Guard-Prüfung ohne Kapitalkurve');

    const stand = await page.evaluate(() => {
      const guard = window.pausiertRenderWegenLabDetail;
      if (typeof guard !== 'function') return { guard: false };
      const teile = {
        liste: document.querySelector('#labList .li'),
        tab: document.querySelector('#labTabs .tab'),
        detail: document.querySelector('#labDetail'),
        vLab: document.querySelector('#v-lab'),
      };
      const fehlend = Object.entries(teile).filter(([, el]) => !el).map(([name]) => name);
      if (fehlend.length) return { guard: true, fehlend };
      const { liste, tab, detail, vLab } = teile;
      const innen = detail.firstElementChild || detail;
      const ergebnis = {
        guard: true,
        direkt: {
          liste: guard(liste),
          tab: guard(tab),
          detail: guard(detail),
          innen: guard(innen),
          body: guard(document.body),
          leer: guard(null),
        },
      };
      // Ausgeblendetes Lab: echter DOM-Zustand, kein activeElement-Eingriff.
      const vorherHidden = vLab.hidden;
      vLab.hidden = true;
      ergebnis.versteckt = { detail: guard(detail), innen: guard(innen) };
      vLab.hidden = vorherHidden;
      // Default-Parameter am echten Fokus prüfen: das fokussierbare SVG der
      // Kapitalkurve im Detail, kein synthetischer tabindex am Panel.
      liste.focus();
      ergebnis.aktivListe = guard();
      const kurve = detail.querySelector('.wfoKurveFlaeche svg[tabindex]')
        || detail.querySelector('[tabindex="0"], button, a[href]');
      ergebnis.fokussierbar = Boolean(kurve);
      if (kurve) {
        kurve.focus();
        ergebnis.aktivDetail = guard();
      }
      return ergebnis;
    });

    if (!stand.guard) {
      befunde.push('Guard-Funktion pausiertRenderWegenLabDetail fehlt');
    } else if (stand.fehlend) {
      befunde.push(`Lab-Guard-Prüfung ohne Knoten: ${stand.fehlend.join(', ')}`);
    } else {
      for (const [name, wert] of Object.entries(stand.direkt)) {
        const erwartet = name === 'detail' || name === 'innen';
        if (wert !== erwartet) befunde.push(`Guard(${name}) liefert ${wert}, erwartet ${erwartet}`);
      }
      for (const [name, wert] of Object.entries(stand.versteckt)) {
        if (wert !== false) befunde.push(`Guard(${name}) blockiert bei ausgeblendetem Lab (${wert}), erwartet false`);
      }
      if (stand.aktivListe !== false) befunde.push('Guard blockiert bei Fokus auf der Lab-Liste');
      if (!stand.fokussierbar) {
        befunde.push('Lab-Guard-Prüfung ohne fokussierbares Element im Detail (Guard am echten Fokus nicht geprüft)');
      } else if (stand.aktivDetail !== true) {
        befunde.push('Guard blockiert nicht bei Fokus im sichtbaren Lab-Detail');
      }
    }
  } catch (fehler) {
    befunde.push(`Lab-Guard-Prüfung fehlgeschlagen: ${fehler instanceof Error ? fehler.message : fehler}`);
  } finally {
    await schreibeFehlerbeleg(context, page, befunde, bilderPfad, `lab-guard-${breite}px`).catch(() => {});
    await context.close();
  }
  return befunde;
}

/**
 * Pausiert der Ansichts-Render wegen Fokus im sichtbaren Lab-Detail, müssen
 * neue Daten sichtbar und für Screenreader angekündigt werden (#labNeu als
 * höfliche Live-Region). Beim Verlassen des Details wird sofort gezeichnet,
 * ohne den nächsten Acht-Sekunden-Takt abzuwarten.
 */
async function pruefeLabPauseHinweis(browser, url, breite, bilderPfad = null) {
  const befunde = [];
  const context = await browser.newContext({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.on('pageerror', err => befunde.push(`Lab-Pause-Seitenfehler: ${err}`));
  await context.tracing.start({ screenshots: true, snapshots: true });
  try {
    await page.clock.install();
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.locator('.nav[data-v="lab"]').click();
    const listeSichtbar = await page.locator('#labList .li').first()
      .waitFor({ state: 'visible', timeout: 5000 }).then(() => true).catch(() => false);
    if (!listeSichtbar) {
      befunde.push('Lab-Pause-Prüfung: die Lab-Liste ist nicht sichtbar (versteckte Knoten zählen nicht)');
      return befunde;
    }
    // Ein Kandidat mit Kapitalkurve liefert das fokussierbare SVG im Detail.
    if (!await waehleKurvenKandidat(page)) befunde.push('Lab-Pause-Prüfung ohne Kapitalkurve');

    const hinweisVorher = await page.evaluate(() => {
      const el = document.querySelector('#labNeu');
      if (!el) return { vorhanden: false };
      return {
        vorhanden: true,
        hidden: el.hidden,
        text: el.textContent.trim(),
        role: el.getAttribute('role'),
        live: el.getAttribute('aria-live'),
      };
    });
    if (!hinweisVorher.vorhanden) return [...befunde, 'Lab-Pause-Prüfung ohne Statuselement #labNeu'];
    if (hinweisVorher.role !== 'status' || hinweisVorher.live !== 'polite') {
      befunde.push(`Status ist keine höfliche Live-Region (role=${hinweisVorher.role}, aria-live=${hinweisVorher.live})`);
    }
    if (!hinweisVorher.hidden || hinweisVorher.text) befunde.push('Status ist ohne ausstehende Daten bereits sichtbar');

    // Echter Fokus auf ein vorhandenes Bedienelement im Detail (SVG der
    // Kapitalkurve oder ein Knopf), kein synthetischer tabindex am Panel.
    const fokusDetail = await page.evaluate(() => {
      const detail = document.querySelector('#labDetail');
      if (!detail) return 'ohne_detail';
      const ziel = detail.querySelector('.wfoKurveFlaeche svg[tabindex]')
        || detail.querySelector('[tabindex="0"], button, a[href]');
      if (!ziel) return 'ohne_ziel';
      ziel.focus();
      return document.activeElement?.closest?.('#labDetail') ? 'ok' : 'ohne_fokus';
    });
    if (fokusDetail === 'ohne_detail') return [...befunde, 'Lab-Pause-Prüfung ohne Lab-Detail'];
    if (fokusDetail === 'ohne_ziel') return [...befunde, 'Lab-Pause-Prüfung ohne fokussierbares Element im Detail'];
    if (fokusDetail !== 'ok') return [...befunde, 'Fokus liess sich nicht ins sichtbare Lab-Detail setzen'];

    const marker = `pause-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const handler = async route => {
      try {
        const antwort = await route.fetch();
        const daten = await antwort.json();
        if (!daten || typeof daten !== 'object' || !Array.isArray(daten.validierungen)) {
          throw new Error('Bericht enthält keine Validierungen');
        }
        for (const kandidat of daten.validierungen) {
          if (kandidat && typeof kandidat === 'object') kandidat.symbol = marker;
        }
        daten.datenquelle = marker;
        await route.fulfill({ response: antwort, json: daten });
      } catch {
        await route.abort().catch(() => {});
      }
    };
    await page.route('**/api/report', handler);
    await page.clock.runFor(8000);
    // Auf den Endzustand warten statt feste Pausen: Daten übernommen und
    // Status sichtbar. Schlägt die Pause fehl, läuft das in den Timeout.
    // Sichtbarkeitshelfer einmal definieren und in Warten und Auslesen nutzen.
    await page.evaluate(() => {
      window.__sichtbar = el => {
        if (!el || el.closest('[hidden]')) return false;
        const r = el.getBoundingClientRect();
        const s = getComputedStyle(el);
        return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
      };
    });
    await page.waitForFunction(
      m => {
        const banner = document.querySelector('#banner');
        const el = document.querySelector('#labNeu');
        return Boolean(banner && (banner.textContent || '').includes(m))
          && window.__sichtbar(el) && (el.textContent || '').includes('Neue Daten');
      },
      marker, { timeout: 3000 },
    ).catch(() => {});

    const leseStand = m => page.evaluate(stand => {
      const liste = document.querySelector('#labList');
      const el = document.querySelector('#labNeu');
      return {
        banner: (document.querySelector('#banner')?.textContent || '').includes(stand),
        listeMarker: [...liste.querySelectorAll('.li')]
          .some(li => window.__sichtbar(li) && (li.textContent || '').includes(stand)),
        hinweisSichtbar: window.__sichtbar(el) && (el.textContent || '').includes('Neue Daten'),
        hinweisText: (el.textContent || '').trim(),
        fokusInListe: Boolean(document.activeElement?.closest?.('#labList .li')),
      };
    }, m);
    const pausiert = await leseStand(marker);
    if (!pausiert.banner) befunde.push('Pausierter Render: neue Daten wurden nicht übernommen');
    if (pausiert.listeMarker) befunde.push('Pausierter Render: die Lab-Liste wurde trotz Fokus im Detail neu gezeichnet');
    if (!pausiert.hinweisSichtbar) befunde.push(`Pausierter Render: kein sichtbarer Status «neue Daten» (${pausiert.hinweisText || 'leer'})`);

    // Verlassen des Details: sofortiges Neuzeichnen ohne Zeitsprung. Der
    // Marker muss sichtbar in der Liste stehen und der Status verschwunden sein.
    await page.locator('#labList .li').first().focus();
    await page.waitForFunction(
      m => {
        const liste = document.querySelector('#labList');
        const el = document.querySelector('#labNeu');
        return [...liste.querySelectorAll('.li')]
          .some(li => window.__sichtbar(li) && (li.textContent || '').includes(m))
          && el.hidden === true && !(el.textContent || '').trim();
      },
      marker, { timeout: 3000 },
    ).catch(() => {});
    const danach = await leseStand(marker);
    if (!danach.listeMarker) befunde.push('Nach dem Verlassen des Details wurde nicht sofort neu gezeichnet');
    if (danach.hinweisSichtbar || danach.hinweisText) befunde.push('Status bleibt nach dem Neuzeichnen stehen');
    if (!danach.fokusInListe) befunde.push('Neuzeichnen nach dem Verlassen des Details verliert den Fokus');
  } catch (fehler) {
    befunde.push(`Lab-Pause-Prüfung fehlgeschlagen: ${fehler instanceof Error ? fehler.message : fehler}`);
  } finally {
    await schreibeFehlerbeleg(context, page, befunde, bilderPfad, `lab-pause-${breite}px`).catch(() => {});
    await context.close();
  }
  return befunde;
}

/**
 * Der Refresh darf die Lab-Liste nicht unter dem Nutzer neu aufbauen. Der Test
 * kehrt die Kandidatenreihenfolge um (neue Profit-Factor-Werte, gleiche
 * Kennungen) und verlangt, dass derselbe Kandidat ausgewählt bleibt, der Fokus
 * auf demselben DOM-Knoten sitzt (Marke überlebt) und die Scrollposition steht.
 */
async function pruefeListenUmsortierung(browser, url, breite, bilderPfad = null) {
  const befunde = [];
  const context = await browser.newContext({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.on('pageerror', err => befunde.push(`Listen-Umsortierung-Seitenfehler: ${err}`));
  await context.tracing.start({ screenshots: true, snapshots: true });
  try {
    await page.clock.install();
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.locator('.nav[data-v="lab"]').click();
    const listeSichtbar = await page.locator('#labList .li').first()
      .waitFor({ state: 'visible', timeout: 5000 }).then(() => true).catch(() => false);
    if (!listeSichtbar) {
      befunde.push('Listen-Umsortierung: die Lab-Liste ist nicht sichtbar');
      return befunde;
    }

    const vorher = await page.evaluate(() => {
      const liste = document.querySelector('#labList');
      let lis = [...liste.querySelectorAll('.li')];
      if (lis.length < 2) return { genug: false };
      // Auswahl auf den zweiten Kandidaten, Fokus auf den ersten: beide müssen
      // nach der Umsortierung bei ihrem Kandidaten bleiben.
      lis[1].click();
      lis = [...liste.querySelectorAll('.li')];
      lis[0].focus();
      liste.scrollTop = Math.min(80, Math.max(0, liste.scrollHeight - liste.clientHeight));
      const fokus = document.activeElement?.closest?.('#labList .li');
      const auswahl = liste.querySelector('.li.on');
      if (!fokus || !auswahl) return { genug: false };
      fokus.__testMarke = 'vorher';
      return {
        genug: true,
        fokusId: fokus.dataset.id,
        auswahlId: auswahl.dataset.id,
        scroll: liste.scrollTop,
        reihenfolge: [...liste.querySelectorAll('.li')].map(el => el.dataset.id),
      };
    });
    if (!vorher.genug) {
      befunde.push('Listen-Umsortierung: weniger als zwei Kandidaten in der Liste');
      return befunde;
    }

    const handler = async route => {
      try {
        const antwort = await route.fetch();
        const daten = await antwort.json();
        if (!Array.isArray(daten.validierungen) || daten.validierungen.length < 2) {
          throw new Error('zu wenige Kandidaten');
        }
        // Umgekehrte Reihenfolge mit eindeutigen Profit-Factor-Werten: die
        // Kennungen bleiben gleich, nur die Sortierung ändert sich.
        daten.validierungen = [...daten.validierungen].reverse().map((k, i) => ({
          ...k,
          out_of_sample: { ...(k.out_of_sample || {}), profit_factor: 1000 - i },
        }));
        await route.fulfill({ response: antwort, json: daten });
      } catch {
        await route.abort().catch(() => {});
      }
    };
    await page.route('**/api/report', handler);
    await page.clock.runFor(8000);
    await page.waitForTimeout(400);

    const nachher = await page.evaluate(() => {
      const liste = document.querySelector('#labList');
      const fokus = document.activeElement?.closest?.('#labList .li');
      return {
        fokusId: fokus?.dataset.id ?? null,
        marke: fokus?.__testMarke ?? null,
        auswahlId: liste.querySelector('.li.on')?.dataset.id ?? null,
        scroll: liste.scrollTop,
        reihenfolge: [...liste.querySelectorAll('.li')].map(el => el.dataset.id),
      };
    });
    await page.unroute('**/api/report', handler).catch(() => {});

    const gleich = nachher.reihenfolge.length === vorher.reihenfolge.length
      && nachher.reihenfolge.every((id, i) => id === vorher.reihenfolge[i]);
    if (gleich) befunde.push('Listen-Umsortierung: die Reihenfolge änderte sich nicht, der Test belegt nichts');
    if (nachher.fokusId !== vorher.fokusId) {
      befunde.push(`Listen-Umsortierung verliert den Fokus (${vorher.fokusId} → ${nachher.fokusId})`);
    }
    if (nachher.marke !== 'vorher') {
      befunde.push('Listen-Umsortierung baut die Einträge neu auf (der fokussierte Knoten wurde ersetzt)');
    }
    if (nachher.auswahlId !== vorher.auswahlId) {
      befunde.push(`Listen-Umsortierung wechselt die Auswahl (${vorher.auswahlId} → ${nachher.auswahlId})`);
    }
    if (nachher.scroll !== vorher.scroll) {
      befunde.push(`Listen-Umsortierung setzt die Scrollposition zurück (${vorher.scroll} → ${nachher.scroll})`);
    }
  } catch (fehler) {
    befunde.push(`Listen-Umsortierung fehlgeschlagen: ${fehler instanceof Error ? fehler.message : fehler}`);
  } finally {
    await schreibeFehlerbeleg(context, page, befunde, bilderPfad, `listen-umsortierung-${breite}px`).catch(() => {});
    await context.close();
  }
  return befunde;
}

/**
 * Der Acht-Sekunden-Takt darf sich bei langsamen Antworten nicht überlappen,
 * im Hintergrundtab nicht laden und beim Zurückkehren sofort nachladen. Der
 * Takt läuft über die Playwright-Uhr; die Sichtbarkeit wird über document.hidden
 * und ein echtes visibilitychange-Event gesteuert.
 */
async function pruefeRefreshTakt(browser, url, breite) {
  const befunde = [];
  const page = await browser.newPage({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
  page.on('pageerror', err => befunde.push(`Seitenfehler: ${err}`));
  let anfragen = 0;
  let halten = false;
  const offen = [];
  const freigeben = () => offen.splice(0).forEach(loesen => loesen());
  try {
    await page.clock.install();
    await page.route('**/api/report', async route => {
      anfragen++;
      try {
        const antwort = await route.fetch();
        if (halten) await new Promise(resolve => offen.push(resolve));
        await route.fulfill({ response: antwort });
      } catch {
        // Seite wird geschlossen oder die Route abgebrochen; kein Befund.
      }
    });
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    const start = anfragen;

    // 1. Single-flight: Die erste Antwort bleibt offen; zwei weitere Takte
    //    dürfen keinen zweiten Aufruf starten.
    halten = true;
    await page.clock.runFor(8000);
    await page.waitForTimeout(50);
    if (anfragen !== start + 1) befunde.push(`Takt startet keinen Aufruf (${anfragen - start} statt 1)`);
    await page.clock.runFor(16000);
    await page.waitForTimeout(50);
    if (anfragen !== start + 1) befunde.push(`Überlappender Refresh: ${anfragen - start} parallele Aufrufe`);

    // 2. Nach dem Auflösen lädt der nächste Takt wieder. Ab hier werden
    //    Antworten nicht mehr gehalten, damit der Takt deterministisch läuft;
    //    die Überlappungsfreiheit ist oben bereits belegt.
    halten = false;
    freigeben();
    await page.waitForTimeout(300);
    const nachAufloesen = anfragen;
    let taktAufrufe = 0;
    for (let i = 0; i < 3 && taktAufrufe === 0; i++) {
      await page.clock.runFor(8000);
      await page.waitForTimeout(150);
      taktAufrufe = anfragen - nachAufloesen;
    }
    if (taktAufrufe !== 1) befunde.push(`Takt lädt nach aufgelöster Antwort nicht weiter (${taktAufrufe} Aufrufe)`);
    freigeben();
    await page.waitForTimeout(300);

    // 3. Hintergrundtab: kein Aufruf; Zurückkehren lädt sofort nach.
    const versteckt = await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
      document.dispatchEvent(new Event('visibilitychange'));
      return document.hidden;
    });
    if (!versteckt) befunde.push('Sichtbarkeit liess sich nicht auf «versteckt» setzen');
    const vorHintergrund = anfragen;
    await page.clock.runFor(24000);
    await page.waitForTimeout(50);
    if (anfragen !== vorHintergrund) befunde.push(`Refresh läuft im Hintergrundtab weiter (${anfragen - vorHintergrund} Aufrufe)`);
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await page.waitForTimeout(50);
    if (anfragen !== vorHintergrund + 1) befunde.push(`Beim Zurückkehren fehlt das sofortige Nachladen (${anfragen - vorHintergrund} Aufrufe)`);
  } catch (fehler) {
    befunde.push(`Takt-Prüfung fehlgeschlagen: ${fehler instanceof Error ? fehler.message : fehler}`);
  } finally {
    freigeben();
    await page.waitForTimeout(100).catch(() => {});
    await page.unroute('**/api/report').catch(() => {});
    await page.close();
  }
  return befunde;
}

/** Die Zoom-Knöpfe dürfen ihre Symbole nicht abschneiden. */
async function pruefeZoom(page, ansicht) {
  return page.evaluate((ansicht) => {
    return [...document.querySelectorAll(`#v-${ansicht} .vault-zoom button`)].map(btn => {
      const cs = getComputedStyle(btn);
      const bereich = document.createRange();
      bereich.selectNodeContents(btn);
      const textBreite = bereich.getBoundingClientRect().width;
      const innen = btn.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      return { text: btn.textContent, textBreite: Math.round(textBreite), innen: Math.round(innen), passt: textBreite <= innen + 0.5 };
    }).filter(x => !x.passt).map(x => `Zoom-Knopf «${x.text}» schneidet ab (${x.textBreite}>${x.innen})`);
  }, ansicht);
}

/**
 * Prüft, ob alle elf sichtbaren Abteilungscluster des Raumschiffs gerendert
 * sind. Die Cluster kommen aus der Company-API und werden asynchron geladen;
 * ein fehlender oder doppelter Buchstabe sowie ein Agent in mehreren Clustern
 * müssen auffallen.
 */
async function pruefeSchiffCluster(page) {
  await page.waitForFunction(() => {
    const tag = document.querySelector('#companyTag')?.textContent || '';
    return document.querySelectorAll('#shipWorld .px-dept').length > 0
      || /API-FEHLER|keine Daten/.test(tag);
  }, null, { timeout: 5000 }).catch(() => {});

  const stand = await page.evaluate(() => {
    const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
    const gruppen = cluster.map(el => ({
      code: (el.querySelector('.px-dept-head b')?.textContent || '').trim(),
      agenten: el.querySelectorAll('.px-room[data-agent]').length,
      ids: [...el.querySelectorAll('.px-room[data-agent]')].map(raum => raum.dataset.agent).filter(Boolean),
    })).filter(g => g.code);
    return {
      anzahl: cluster.length,
      sichtbar: cluster.filter(el => el.getClientRects().length > 0).length,
      codes: gruppen.map(g => g.code),
      agenten: Object.fromEntries(gruppen.map(g => [g.code, g.agenten])),
      ids: gruppen.flatMap(g => g.ids),
      doppeltImCluster: gruppen.flatMap(g => {
        const gesehen = new Set();
        return g.ids.filter(id => {
          if (gesehen.has(id)) return true;
          gesehen.add(id);
          return false;
        }).map(id => ({ id, code: g.code }));
      }),
    };
  });

  const erwartet = { A:10, B:10, C:10, D:10, E:10, F:10, G:10, H:10, I:10, J:10, S:3 };
  const codes = Object.keys(erwartet);
  const erwarteteAgenten = Object.values(erwartet).reduce((summe, anzahl) => summe + anzahl, 0);
  const befunde = [];
  if (stand.doppeltImCluster.length) {
    const beschreibung = stand.doppeltImCluster.map(e => `${e.id} (${e.code})`).join(', ');
    befunde.push(`Raumschiff: Agent ${beschreibung} erscheint doppelt im selben Cluster`);
  }
  if (stand.ids.length !== erwarteteAgenten) {
    befunde.push(`Raumschiff: ${stand.ids.length} statt ${erwarteteAgenten} Agenten insgesamt`);
  }
  const eindeutigeIds = new Set(stand.ids).size;
  if (eindeutigeIds !== erwarteteAgenten) {
    befunde.push(`Raumschiff: ${eindeutigeIds} statt ${erwarteteAgenten} eindeutige Agenten-IDs`);
  }
  if (stand.anzahl !== codes.length) befunde.push(`Raumschiff: ${stand.anzahl} statt ${codes.length} Abteilungscluster`);
  if (stand.sichtbar !== codes.length) befunde.push(`Raumschiff: ${stand.sichtbar} statt ${codes.length} sichtbare Abteilungscluster`);
  const fehlend = codes.filter(code => !stand.codes.includes(code));
  if (fehlend.length) befunde.push(`Raumschiff: Abteilung ${fehlend.join(', ')} fehlt`);
  const unbekannt = stand.codes.filter(code => !codes.includes(code));
  if (unbekannt.length) befunde.push(`Raumschiff: unbekannte Abteilung ${unbekannt.join(', ')}`);
  const doppelteImCluster = new Set(stand.doppeltImCluster.map(e => e.id));
  const mehrfach = [...new Set(stand.ids.filter((id, i) => stand.ids.indexOf(id) !== i))]
    .filter(id => !doppelteImCluster.has(id));
  if (mehrfach.length) befunde.push(`Raumschiff: Agent ${mehrfach.join(', ')} erscheint in mehreren Clustern`);
  for (const [code, soll] of Object.entries(erwartet)) {
    if (!(code in stand.agenten)) continue;
    if (stand.agenten[code] !== soll) {
      befunde.push(`Raumschiff: Abteilung ${code} hat ${stand.agenten[code]} statt ${soll} Agenten`);
    }
  }
  return befunde;
}

/**
 * Misst die geöffnete Ops-Abteilungslegende auf horizontale Überläufe.
 * Geprüft werden der Legendenkasten selbst und die Positionen der
 * Abteilungseinträge relativ zu seinem Rahmen.
 */
async function pruefeLegendeUeberlauf(page) {
  const stand = await page.evaluate(() => {
    const el = document.querySelector('#shipLegend');
    if (!el || !el.open || !el.getClientRects().length) return null;
    const rahmen = el.getBoundingClientRect();
    const eintraege = [...el.querySelectorAll('[data-dept]')].map(b => {
      const r = b.getBoundingClientRect();
      return { code: (b.dataset.dept || '').trim(), links: r.left, rechts: r.right, breite: r.width };
    });
    return {
      scrollWidth: el.scrollWidth,
      clientWidth: el.clientWidth,
      ausserhalb: eintraege.filter(e => e.breite > 0 && (e.links < rahmen.left - 1 || e.rechts > rahmen.right + 1)),
      rahmen: { links: rahmen.left, rechts: rahmen.right },
    };
  });
  if (!stand) return [];
  const befunde = [];
  if (stand.scrollWidth > stand.clientWidth + 1) {
    befunde.push(`Raumschiff: geöffnete Ops-Abteilungslegende läuft horizontal über (${stand.scrollWidth}>${stand.clientWidth})`);
  }
  if (stand.ausserhalb.length) {
    const codes = stand.ausserhalb.map(e => e.code || '?').join(', ');
    befunde.push(`Raumschiff: geöffnete Ops-Abteilungslegende hat Einträge ausserhalb des Rahmens (${codes})`);
  }
  return befunde;
}

/**
 * Prüft die Ops-Abteilungslegende im Schiff: elf Einträge, kompakter Kopf,
 * auf schmalen Seed-Breiten eingeklappt sowie per Tastatur aufklappbar und
 * ohne horizontale Überläufe.
 */
async function pruefeOpsLegende(page) {
  const stand = await page.evaluate(() => {
    const el = document.querySelector('#shipLegend');
    if (!el) return null;
    const kopf = el.querySelector('summary');
    const depts = [...el.querySelectorAll('[data-dept]')];
    return {
      sichtbar: !el.hidden && el.getClientRects().length > 0,
      schmal: window.matchMedia('(max-width:760px)').matches,
      offen: el.open,
      kopf: (kopf?.innerText || '').replace(/\s+/g, ' ').trim(),
      anzahl: depts.length,
      codes: depts.map(b => (b.querySelector('b')?.textContent || '').trim().split('·')[0].trim()),
    };
  });
  if (!stand) return ['Raumschiff: Ops-Abteilungslegende fehlt'];

  const befunde = [];
  if (!stand.sichtbar) {
    befunde.push('Raumschiff: Ops-Abteilungslegende ist nicht sichtbar');
    return befunde;
  }
  const erwartet = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'S'];
  if (stand.anzahl !== erwartet.length) {
    befunde.push(`Raumschiff: Ops-Abteilungslegende zeigt ${stand.anzahl} statt ${erwartet.length} Abteilungen`);
  }
  const fehlend = erwartet.filter(code => !stand.codes.includes(code));
  const unbekannt = stand.codes.filter(code => !erwartet.includes(code));
  if (fehlend.length) befunde.push(`Raumschiff: Ops-Abteilungslegende ohne Abteilung ${fehlend.join(', ')}`);
  if (unbekannt.length) befunde.push(`Raumschiff: Ops-Abteilungslegende mit unbekannter Abteilung ${unbekannt.join(', ')}`);
  if (!/SEKTOREN/.test(stand.kopf)) befunde.push('Raumschiff: Ops-Abteilungslegende ohne «SEKTOREN» im Kopf');
  if (!/FILTER/.test(stand.kopf)) befunde.push('Raumschiff: Ops-Abteilungslegende ohne «FILTER» im Kopf');
  if (!/11 ABTEILUNGEN/.test(stand.kopf)) befunde.push(`Raumschiff: Ops-Abteilungslegende ohne «11 ABTEILUNGEN» im Kopf («${stand.kopf}»)`);

  if (!stand.schmal) {
    if (!stand.offen) befunde.push('Raumschiff: Ops-Abteilungslegende ist auf breiten Bildschirmen eingeklappt');
    if (stand.offen) befunde.push(...await pruefeLegendeUeberlauf(page));
    return befunde;
  }
  if (stand.offen) befunde.push('Raumschiff: Ops-Abteilungslegende startet auf schmalen Bildschirmen offen');

  const kopf = page.locator('#shipLegend > summary');
  if (!(await kopf.count())) {
    befunde.push('Raumschiff: Ops-Abteilungslegende hat keinen aufklappbaren Kopf');
    return befunde;
  }
  await kopf.focus();
  await page.keyboard.press('Enter');
  await page.waitForTimeout(150);
  const auf = await page.evaluate(() => {
    const el = document.querySelector('#shipLegend');
    const depts = [...el.querySelectorAll('[data-dept]')];
    return {
      offen: el.open,
      sichtbar: depts.filter(b => b.getClientRects().length > 0).length,
    };
  });
  if (!auf.offen) befunde.push('Raumschiff: Ops-Abteilungslegende lässt sich per Tastatur nicht aufklappen');
  if (auf.sichtbar !== erwartet.length) {
    befunde.push(`Raumschiff: aufgeklappte Ops-Abteilungslegende zeigt ${auf.sichtbar} statt ${erwartet.length} Abteilungen`);
  }
  if (auf.offen) {
    befunde.push(...await pruefeLegendeUeberlauf(page));
    await page.keyboard.press('Enter');
    await page.waitForTimeout(100);
    const zu = await page.evaluate(() => document.querySelector('#shipLegend').open);
    if (zu) befunde.push('Raumschiff: Ops-Abteilungslegende lässt sich per Tastatur nicht wieder einklappen');
  }
  return befunde;
}

/**
 * Prüft die Kerndaten der inhaltlichen Ansichten gegen /api/report.
 * Layout wird separat gemessen; hier zählt, dass die richtigen Zahlen und
 * Datensätze aus dem Bericht tatsächlich in der Ansicht ankommen.
 */
async function pruefeInhalte(page, ansicht) {
  if (ansicht === 'ship') return pruefeSchiffCluster(page);
  if (!['strat', 'research', 'agents', 'konf'].includes(ansicht)) return null;

  const daten = await page.evaluate(async (ansicht) => {
    let antwort;
    try {
      antwort = await fetch('/api/report', { cache: 'no-store' });
    } catch (fehler) {
      return { fehler: `API-Bericht nicht erreichbar (${fehler.message})` };
    }
    if (!antwort.ok) return { fehler: `API-Bericht antwortet mit HTTP ${antwort.status}` };
    const d = await antwort.json();
    const v = d.validierungen || [];
    if (ansicht === 'strat') {
      return {
        bestanden: v.filter(x => x.urteil === 'bestanden')
          .map(x => ({
            symbol: x.symbol,
            strategie: x.strategie,
            out_of_sample: x.out_of_sample || {},
            holdout_kennzahlen: (x.holdout || {}).kennzahlen || {},
          })),
        auswahl: (d.auswahl || []).map(x => ({ symbol: x.symbol, schluessel: x.schluessel })),
      };
    }
    if (ansicht === 'research') {
      const dq = d.datenqualitaet || [], plan = d.plan || [], wissen = d.wissen || {};
      return {
        dqGesamt: dq.length,
        dqOk: dq.filter(q => q.ok).length,
        validierungen: v.length,
        bestanden: v.filter(x => x.urteil === 'bestanden').length,
        abgelehnt: v.filter(x => x.urteil === 'abgelehnt').length,
        planJa: plan.filter(p => p.genehmigt).length,
        planNein: plan.filter(p => !p.genehmigt).length,
        probelauf: plan.filter(p => String(p.status || '').startsWith('Probelauf')).length,
        wissenTypen: (wissen.typen || []).length,
        entscheide: (d.entscheide || []).length,
      };
    }
    if (ansicht === 'agents') {
      return { runs: (d.agenten || []).map(r => ({ abteilung: r.abteilung, agent: r.agent, aufgabe: r.aufgabe, ok: r.ok })) };
    }
    return { konferenz: d.konferenz || null };
  }, ansicht);

  if (daten.fehler) return [daten.fehler];
  if (ansicht === 'agents') return pruefeAgentenInhalte(page, daten.runs);

  return page.evaluate(({ ansicht, daten }) => {
    const befunde = [];
    const sauber = el => (el && el.textContent || '').replace(/\s+/g, ' ').trim();
    const txt = wert => String(wert ?? '').replace(/\s+/g, ' ').trim();
    const alle = sel => [...document.querySelectorAll(sel)];
    const eins = sel => document.querySelector(sel);

    if (ansicht === 'strat') {
      const liste = alle('#stratList .li');
      const detail = eins('#stratDetail');
      if (!daten.bestanden.length) {
        if (!/Keine bestandene Strategie/.test(sauber(eins('#stratList')))) befunde.push('Leerer Strategienzustand fehlt in der Liste');
        if (!/keine Strategie freigegeben/i.test(sauber(detail))) befunde.push('Leerer Strategienzustand fehlt im Detail');
        return befunde;
      }
      if (liste.length !== daten.bestanden.length) {
        befunde.push(`Strategienliste: ${liste.length} statt ${daten.bestanden.length} bestandene Einträge`);
      }
      for (const v of daten.bestanden) {
        const name = `${v.symbol} · ${v.strategie}`;
        if (!liste.some(li => sauber(li.querySelector('b')).replace(/^★\s*/, '') === name)) {
          befunde.push(`Bestandene Strategie «${name}» fehlt in der Liste`);
        }
      }
      const aktiv = eins('#stratList .li.on');
      const detailName = sauber(eins('#stratDetail h2'));
      if (!aktiv) befunde.push('Keine aktive Strategie in der Liste markiert');
      else if (detailName !== sauber(aktiv.querySelector('b')).replace(/^★\s*/, '')) {
        befunde.push(`Strategiedetail zeigt «${detailName}» statt der markierten Strategie`);
      }
      const kpiLabels = alle('#stratDetail .kpis .kpi .l').map(sauber);
      const erwarteteKpis = ['Profit Factor Walk-Forward', 'Trefferquote Walk-Forward', 'Max. Drawdown Walk-Forward', 'Trades Walk-Forward', 'Profit Factor Holdout'];
      if (kpiLabels.length !== erwarteteKpis.length || kpiLabels.some((x, i) => x !== erwarteteKpis[i])) {
        befunde.push(`Strategie-KPIs unvollständig (${kpiLabels.join(', ') || 'keine'})`);
      }
      const num = (wert, stellen = 2) => (wert == null || isNaN(wert)) ? '–'
        : Number(wert).toLocaleString('de-CH', { minimumFractionDigits: stellen, maximumFractionDigits: stellen });
      const pct = (wert, stellen = 1) => wert == null ? '–' : num(wert, stellen) + ' %';
      const gewaehlt = daten.bestanden.find(x => `${x.symbol} · ${x.strategie}` === detailName);
      if (!gewaehlt) {
        befunde.push(`Strategiedetail «${detailName}» nicht in den bestandenen Berichtsdaten gefunden`);
      } else {
        const o = gewaehlt.out_of_sample || {}, h = gewaehlt.holdout_kennzahlen || {};
        const erwarteteWerte = [num(o.profit_factor), pct(o.trefferquote_pct), pct(o.max_drawdown_pct), String(o.trades ?? '–'), num(h.profit_factor)];
        const werte = alle('#stratDetail .kpis .kpi .v').map(sauber);
        if (werte.length !== erwarteteWerte.length || werte.some((x, i) => x !== erwarteteWerte[i])) {
          befunde.push(`Strategie-KPI-Werte weichen ab (${werte.join(' · ') || 'keine'} statt ${erwarteteWerte.join(' · ')})`);
        }
      }
      const tabelle = eins('#stratDetail table.tbl');
      const zeilen = tabelle ? [...tabelle.querySelectorAll('tbody tr')].map(tr => sauber(tr.cells[0])) : [];
      const erwarteteZeilen = ['Nettogewinn gesamt', 'Rendite gesamt', 'Kaufen und Halten (ungesehen)', 'Gebühren gesamt', 'Finanzierung gesamt', 'Zeit im Markt'];
      if (zeilen.length !== erwarteteZeilen.length || zeilen.some((x, i) => x !== erwarteteZeilen[i])) {
        befunde.push(`Strategie-Kerntabelle unvollständig (${zeilen.join(', ') || 'keine'})`);
      }
      if (daten.auswahl.length && !liste.some(li => sauber(li.querySelector('b')).startsWith('★'))) {
        befunde.push('Ausgewählte Strategie ist in der Liste nicht mit ★ markiert');
      }
      return befunde;
    }

    if (ansicht === 'research') {
      const stationen = alle('#flow .station');
      const erwarteteNamen = ['Daten', 'Research', 'Validierung', 'Risiko', 'Ausführung', 'Wissensbank'];
      if (stationen.length !== erwarteteNamen.length) befunde.push(`Research-Ablauf: ${stationen.length} statt ${erwarteteNamen.length} Stationen`);
      stationen.forEach((station, i) => {
        if (sauber(station.querySelector('.nr')) !== String(i + 1).padStart(2, '0')) befunde.push(`Station ${i + 1}: Nummer fehlt oder ist falsch`);
        if (sauber(station.querySelector('b')) !== erwarteteNamen[i]) befunde.push(`Station ${i + 1}: «${sauber(station.querySelector('b'))}» statt «${erwarteteNamen[i]}»`);
        if (station.querySelectorAll('small').length < 2) befunde.push(`Station ${i + 1}: Beschreibung fehlt`);
      });
      const texte = stationen.map(sauber);
      const erwartet = [
        `${daten.dqOk}/${daten.dqGesamt} Symbole`,
        `${daten.validierungen} Kandidaten`,
        `${daten.bestanden} bestanden · ${daten.abgelehnt} abgelehnt`,
        `${daten.planJa} genehmigt · ${daten.planNein} abgelehnt`,
        `${daten.probelauf} Probelauf`,
        `${daten.wissenTypen} Typen · ${daten.entscheide} Entscheide`,
      ];
      erwartet.forEach((text, i) => {
        if (!texte[i] || !texte[i].includes(text)) befunde.push(`Station ${i + 1}: erwartet «${text}», angezeigt «${texte[i] || 'nichts'}»`);
      });
      const prinzipien = alle('#principles .reasons');
      if (prinzipien.length !== 6) befunde.push(`Research-Grundsätze: ${prinzipien.length} statt 6`);
      if (!/Paper-Trading/.test(sauber(eins('#principles')))) befunde.push('Research-Grundsätze nennen Paper-Trading nicht');
      return befunde;
    }

    const k = daten.konferenz;
    const body = eins('#konfBody');
    if (!k) {
      if (!/Noch keine Konferenz abgehalten/.test(sauber(body))) befunde.push('Leerer Konferenzzustand fehlt');
      return befunde;
    }
    const panels = alle('#konfBody .panel');
    if (panels.length !== 4) befunde.push(`Konferenz: ${panels.length} statt 4 Panels`);
    const titel = panels.map(p => sauber(p.querySelector('.ph')?.firstChild || p.querySelector('.ph')));
    const erwarteteTitel = ['Protokoll', 'Berichte der Abteilungen', 'Diskussion', 'Massnahmen'];
    if (titel.join('|') !== erwarteteTitel.join('|')) befunde.push(`Konferenz-Panels: «${titel.join(' · ')}»`);
    const beschluss = sauber(eins('#konfBody .card h2'));
    if (beschluss !== txt(k.beschluss)) befunde.push(`Konferenz-Beschluss «${beschluss}» statt «${txt(k.beschluss)}»`);
    const modus = sauber(eins('#konfBody .card .sub'));
    if (!modus.includes(`Modus: ${txt(k.modus)}`)) befunde.push(`Konferenz-Modus fehlt («${modus}»)`);
    const panelMit = name => panels.find(p => sauber(p.querySelector('.ph')?.firstChild || p.querySelector('.ph')).startsWith(name));
    const berichtePanel = panelMit('Berichte der Abteilungen');
    const diskussionPanel = panelMit('Diskussion');
    const massnahmenPanel = panelMit('Massnahmen');
    const berichte = berichtePanel ? [...berichtePanel.querySelectorAll('.li')] : [];
    const diskussion = diskussionPanel ? [...diskussionPanel.querySelectorAll('.li')] : [];
    const berichteApi = k.berichte || [], diskussionApi = k.diskussion || [];
    if (berichte.length !== berichteApi.length) befunde.push(`Konferenz-Berichte: ${berichte.length} statt ${berichteApi.length}`);
    if (diskussion.length !== diskussionApi.length) befunde.push(`Konferenz-Diskussion: ${diskussion.length} statt ${diskussionApi.length}`);
    berichte.forEach((li, i) => {
      const b = berichteApi[i] || {};
      if (sauber(li.querySelector('b')) !== txt(b.name)) befunde.push(`Konferenz-Bericht ${i + 1}: Name «${sauber(li.querySelector('b'))}» statt «${txt(b.name)}»`);
      if (!sauber(li.querySelector('small')).includes(txt(b.text))) befunde.push(`Konferenz-Bericht ${i + 1}: Text fehlt oder weicht ab`);
      if (sauber(li.querySelector('.pill')) !== txt(b.abteilung)) befunde.push(`Konferenz-Bericht ${i + 1}: Abteilung «${sauber(li.querySelector('.pill'))}» statt «${txt(b.abteilung)}»`);
    });
    diskussion.forEach((li, i) => {
      const d = diskussionApi[i] || {};
      if (sauber(li.querySelector('b')) !== `${txt(d.von)} → ${txt(d.an)}`) befunde.push(`Konferenz-Diskussion ${i + 1}: Absender/Empfänger weicht ab`);
      if (!sauber(li.querySelector('small')).includes(txt(d.text))) befunde.push(`Konferenz-Diskussion ${i + 1}: Text fehlt oder weicht ab`);
    });
    const tabelle = massnahmenPanel?.querySelector('table.tbl');
    if (!tabelle) befunde.push('Konferenz-Massnahmentabelle fehlt');
    else {
      const kopf = [...tabelle.querySelectorAll('thead th')].map(sauber);
      const erwarteterKopf = ['Massnahme', 'Begründung', 'Testplan', 'Verantwortlich'];
      if (kopf.join('|') !== erwarteterKopf.join('|')) befunde.push(`Massnahmen-Kopf: «${kopf.join(' · ')}»`);
      const zeilen = [...tabelle.querySelectorAll('tbody tr')];
      const massnahmen = k.massnahmen || [];
      if (zeilen.length !== massnahmen.length) befunde.push(`Konferenz-Massnahmen: ${zeilen.length} statt ${massnahmen.length}`);
      const felder = ['beschreibung', 'begruendung', 'testplan', 'verantwortlicher'];
      zeilen.forEach((tr, i) => {
        const masse = massnahmen[i] || {};
        if (tr.cells.length !== 4) { befunde.push(`Konferenz-Massnahme ${i + 1}: ${tr.cells.length} statt 4 Spalten`); return; }
        felder.forEach((feld, spalte) => {
          if (sauber(tr.cells[spalte]) !== txt(masse[feld])) {
            befunde.push(`Konferenz-Massnahme ${i + 1}: ${feld} «${sauber(tr.cells[spalte])}» statt «${txt(masse[feld])}»`);
          }
        });
      });
    }
    return befunde;
  }, { ansicht, daten });
}

async function pruefeAgentenInhalte(page, runs) {
  const befunde = [];
  const erwartet = [
    ['A', 'Hauptzentrale'], ['B', 'Spider Intelligence'], ['C', 'Labor'], ['D', 'Trading Floor'],
    ['E', 'Forschungsabteilung'], ['F', 'Risikomanagement'], ['G', 'Wissenszentrum'], ['H', 'Entwicklungsabteilung'],
  ];
  const tabs = page.locator('#depTabs .tab');
  const tabAnzahl = await tabs.count();
  if (tabAnzahl !== erwartet.length) befunde.push(`Agentenraum: ${tabAnzahl} statt ${erwartet.length} Abteilungstabs`);
  const tabTexte = (await tabs.allTextContents()).map(t => t.replace(/\s+/g, ' ').trim());
  erwartet.forEach(([key, name], i) => {
    if (tabTexte[i] !== `${key} · ${name}`) befunde.push(`Abteilungstab ${i + 1}: «${tabTexte[i] || 'fehlt'}» statt «${key} · ${name}»`);
  });
  const aktiverTab = await page.locator('#depTabs .tab.on').first().textContent();
  const aktiverKey = (aktiverTab || '').split('·')[0].trim();
  const aktiveRuns = runs.filter(r => r.abteilung === aktiverKey);
  const startTag = await page.locator('#agTag').textContent();
  if (!(startTag || '').includes(`${aktiveRuns.length} Agenten`)) {
    befunde.push(`Agenten-Kopfzeile «${(startTag || '').trim()}» nennt nicht ${aktiveRuns.length} Agenten der aktiven Abteilung`);
  }
  const aktivitaet = await page.locator('#agRuns .li').count();
  if (aktivitaet !== Math.min(runs.length, 40)) befunde.push(`Agenten-Aktivität: ${aktivitaet} statt ${Math.min(runs.length, 40)} Einträge`);

  for (let i = 0; i < Math.min(tabAnzahl, erwartet.length); i++) {
    const [key, name] = erwartet[i];
    await tabs.nth(i).click();
    await page.waitForTimeout(80);
    const meine = runs.filter(r => r.abteilung === key);
    const stand = await page.evaluate(() => {
      const sauber = el => (el && el.textContent || '').replace(/\s+/g, ' ').trim();
      return {
        tag: sauber(document.querySelector('#agTag')),
        anzahl: document.querySelectorAll('#agList .li').length,
        leer: !!document.querySelector('#agList .empty'),
        namen: [...document.querySelectorAll('#agList .li b')].map(sauber).filter(Boolean),
      };
    });
    if (stand.anzahl !== meine.length) befunde.push(`${key} ${name}: ${stand.anzahl} statt ${meine.length} Agenten`);
    if (!meine.length && !stand.leer) befunde.push(`${key} ${name}: Leerzustand fehlt`);
    if (meine.length && stand.leer) befunde.push(`${key} ${name}: Liste zeigt trotz ${meine.length} Läufen einen Leerzustand`);
    if (!stand.tag.includes(`${meine.length} Agenten`)) befunde.push(`${key} ${name}: Kopfzahl «${stand.tag}» nennt nicht ${meine.length} Agenten`);
    for (const lauf of meine.slice(0, 5)) {
      const agentName = String(lauf.agent || '').split(':')[1] || lauf.agent;
      if (agentName && !stand.namen.includes(agentName)) befunde.push(`${key} ${name}: Agent «${agentName}» fehlt in der Liste`);
    }
  }
  if (tabAnzahl) await tabs.first().click();
  return befunde;
}

/**
 * Injiziert genau einen Geometriefehler in die gewählte Ansicht. Die
 * Selektor- und Bausteinwahl kommt aus denselben Konstanten wie
 * `pruefeGeometrie`, damit Prüfung und Gegenprobe nicht auseinanderlaufen.
 */
async function mutiereGeometrie(page, ansicht, art) {
  return page.evaluate(({ ansicht, art, steuerSelector, bausteinSelector }) => {
    const wurzel = document.querySelector(`#v-${ansicht}`);
    if (!wurzel) throw new Error(`Ansicht ${ansicht} nicht gefunden`);
    const sichtbar = el => {
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return r.width > 0.5 && r.height > 0.5 && !el.disabled
        && cs.visibility !== 'hidden' && cs.display !== 'none';
    };
    const steuerbar = [...wurzel.querySelectorAll(steuerSelector)].filter(sichtbar);
    if (!steuerbar.length) throw new Error(`Keine sichtbaren Steuerelemente in ${ansicht}`);
    const gruppe = el => el.closest(bausteinSelector) || wurzel;

    if (art === 'abgeschnitten') {
      const el = steuerbar[0];
      el.style.setProperty('overflow', 'hidden', 'important');
      el.style.setProperty('width', '1px', 'important');
      el.style.setProperty('min-width', '0', 'important');
      el.style.setProperty('max-width', '1px', 'important');
      el.style.setProperty('white-space', 'nowrap', 'important');
      el.textContent = 'ABGESCHNITTENER-INHALT-MIT-VIEL-TEXT';
      return;
    }

    if (art === 'ueberlappung') {
      const statisch = steuerbar.filter(el => getComputedStyle(el).position === 'static');
      const gleicheGruppe = (a, b) => !a.contains(b) && !b.contains(a)
        && gruppe(a) === gruppe(b);
      const a = statisch.find(kandidat => statisch.some(other =>
        other !== kandidat && gleicheGruppe(kandidat, other)));
      const b = a && statisch.find(other => other !== a && gleicheGruppe(a, other));
      if (!a || !b) throw new Error('Kein Paar statischer Steuerelemente für Überlappung gefunden');
      const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
      b.style.transform = `translate(${ra.left - rb.left + 2}px, ${ra.top - rb.top + 2}px)`;
      return;
    }

    if (art === 'fokusring') {
      const el = steuerbar[0];
      el.style.setProperty('outline', 'none', 'important');
      el.style.setProperty('box-shadow', 'none', 'important');
      return;
    }

    throw new Error(`Unbekannte Geometrie-Mutation: ${art}`);
  }, { ansicht, art, steuerSelector: STEUER_SELECTOR, bausteinSelector: BAUSTEIN_SELECTOR });
}

/**
 * Schreibt absichtlich falsche Kerndaten ins DOM und verlangt, dass
 * pruefeInhalte sie erkennt. So kann die Inhaltsprüfung nicht stillschweigend
 * leer laufen, wenn eine Ansicht oder ein Selektor einmal wegfällt.
 */
async function pruefeNegativtest(opt) {
  const url = opt.url;
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
  const seitenfehler = [];
  page.on('pageerror', err => seitenfehler.push(String(err)));

  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.waitForTimeout(250);

    const faelle = [
      {
        ansicht: 'strat',
        id: 'text250.negativtest.strategie-kpi',
        name: 'Strategie-KPI',
        mutieren: () => page.evaluate(() => {
          const el = document.querySelector('#stratDetail .kpis .kpi .v');
          if (el) { el.textContent = '999.999'; return; }
          // Ohne bestandene Strategie fehlt der KPI. Dann muss derselbe Fall
          // belegen, dass eine erfundene Strategie in der Liste auffällt.
          const liste = document.querySelector('#stratList');
          if (!liste) throw new Error('Strategieliste nicht gefunden');
          liste.innerHTML = '<button class="li on" type="button"><span><b>EURUSD · momentum</b>'
            + '<small>fast=20</small></span><span class="r">PF 999.999</span></button>';
        }),
      },
      {
        ansicht: 'research',
        id: 'text250.negativtest.research-zahl',
        name: 'Research-Zahl',
        mutieren: () => page.evaluate(() => {
          const el = document.querySelector('#flow .station:nth-child(2) small');
          if (!el) throw new Error('Research-Zahl nicht gefunden');
          el.textContent = '9999 Kandidaten';
        }),
      },
      {
        ansicht: 'agents',
        id: 'text250.negativtest.agenten-kopfzahl',
        name: 'Agenten-Kopfzahl',
        mutieren: () => page.evaluate(() => {
          const el = document.querySelector('#agTag');
          if (!el) throw new Error('Agenten-Kopfzeile nicht gefunden');
          el.textContent = '999 Agenten · 0 ohne Befund';
        }),
      },
      {
        ansicht: 'agents',
        id: 'text250.negativtest.agenten-abteilungstab',
        name: 'Agenten-Abteilungstab',
        mutieren: () => page.evaluate(() => {
          const tabs = [...document.querySelectorAll('#depTabs .tab')];
          if (!tabs.length) throw new Error('Abteilungstabs nicht gefunden');
          tabs[tabs.length - 1].remove();
        }),
      },
      {
        ansicht: 'ship',
        id: 'text250.negativtest.raumschiff-abteilungscluster',
        name: 'Raumschiff-Abteilungscluster',
        mutieren: () => page.evaluate(() => {
          const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
          if (cluster.length !== 11) throw new Error('Schiffscluster nicht vollständig gefunden');
          const s = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'S');
          if (!s) throw new Error('Schiffscluster S nicht gefunden');
          s.remove();
        }),
      },
      {
        ansicht: 'ship',
        id: 'text250.negativtest.raumschiff-abteilung-leer',
        name: 'Raumschiff-Abteilung leer',
        mutieren: () => page.evaluate(() => {
          const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
          const a = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
          if (!a) throw new Error('Schiffscluster A nicht gefunden');
          const raeume = [...a.querySelectorAll('.px-room[data-agent]')];
          if (!raeume.length) throw new Error('Agentenräume in Cluster A nicht gefunden');
          raeume.forEach(el => el.remove());
        }),
      },
      {
        ansicht: 'ship',
        id: 'text250.negativtest.raumschiff-agent-fehlt',
        name: 'Raumschiff-Agent fehlt',
        mutieren: () => page.evaluate(() => {
          const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
          const a = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
          if (!a) throw new Error('Schiffscluster A nicht gefunden');
          const raeume = [...a.querySelectorAll('.px-room[data-agent]')];
          if (raeume.length !== 10) throw new Error(`Schiffscluster A hat ${raeume.length} statt 10 Agentenräume`);
          raeume[0].remove();
        }),
      },
      {
        ansicht: 'ship',
        id: 'text250.negativtest.raumschiff-agent-zusaetzlich',
        name: 'Raumschiff-Agent zusätzlich',
        mutieren: () => page.evaluate(() => {
          const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
          const a = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
          const b = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'B');
          if (!a || !b) throw new Error('Schiffscluster A und B nicht gefunden');
          const raum = a.querySelector('.px-room[data-agent]');
          const ziel = b.querySelector('.px-floor');
          if (!raum || !ziel) throw new Error('Agentenraum oder Zielcluster nicht gefunden');
          ziel.appendChild(raum.cloneNode(true));
        }),
      },
      {
        ansicht: 'ship',
        id: 'text250.negativtest.raumschiff-agent-doppelt',
        name: 'Raumschiff-Agent doppelt',
        mutieren: () => page.evaluate(() => {
          const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
          const a = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
          const b = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'B');
          if (!a || !b) throw new Error('Schiffscluster A und B nicht gefunden');
          const raumA = a.querySelector('.px-room[data-agent]');
          const raumB = b.querySelector('.px-room[data-agent]');
          if (!raumA || !raumB) throw new Error('Agentenräume in A oder B nicht gefunden');
          const id = raumA.dataset.agent;
          if (!id || raumB.dataset.agent === id) throw new Error('Keine unterschiedlichen Agenten-IDs gefunden');
          raumB.dataset.agent = id;
          const raeume = document.querySelectorAll('#shipWorld .px-room[data-agent]');
          if (raeume.length !== 103) throw new Error(`Doppelte ID hat die Agentenzahl auf ${raeume.length} verändert`);
        }),
      },
      {
        ansicht: 'ship',
        id: 'text250.negativtest.raumschiff-agent-doppelt-im-selben-cluster',
        name: 'Raumschiff-Agent doppelt im selben Cluster',
        mutieren: () => page.evaluate(() => {
          const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
          const a = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
          if (!a) throw new Error('Schiffscluster A nicht gefunden');
          const raeume = [...a.querySelectorAll('.px-room[data-agent]')];
          if (raeume.length < 2) throw new Error(`Schiffscluster A hat ${raeume.length} statt mindestens 2 Agentenräume`);
          const id = raeume[0].dataset.agent;
          if (!id || raeume[1].dataset.agent === id) throw new Error('Keine unterschiedlichen Agenten-IDs im selben Cluster gefunden');
          raeume[1].dataset.agent = id;
          const alle = document.querySelectorAll('#shipWorld .px-room[data-agent]');
          if (alle.length !== 103) throw new Error(`Doppelte ID im selben Cluster hat die Agentenzahl auf ${alle.length} verändert`);
        }),
      },
      {
        ansicht: 'konf',
        id: 'text250.negativtest.konferenz-leerzustand',
        name: 'Konferenz-Leerzustand',
        erwarte: 'Leerer Konferenzzustand fehlt',
        mutieren: () => page.evaluate(() => {
          const body = document.querySelector('#konfBody');
          if (!body) throw new Error('Konferenzbereich nicht gefunden');
          body.textContent = 'FALSCH 9999';
        }),
      },
      // Beide Claim-Fälle injizieren zuerst dieselben Testdaten. So wird
      // jeweils genau ein fehlendes Detail geprüft, nicht ein gemeinsamer Fehler.
      {
        ansicht: 'spider',
        id: 'text250.negativtest.widerspruchsgrund-fehlt',
        name: 'Widerspruchsgrund fehlt',
        vorbereiten: () => page.evaluate(daten => window.zeichneBewertung(daten), CLAIM_TESTDATEN),
        pruefen: () => pruefeClaimWiderspruchsdetails(page),
        mutieren: () => page.evaluate(() => {
          const el = document.querySelector('#bewertungClaims .claimWiderspruchGrund');
          if (!el) throw new Error('Widerspruchsgrund nicht gefunden');
          el.remove();
        }),
      },
      {
        ansicht: 'spider',
        id: 'text250.negativtest.widerspruchssicherheit-fehlt',
        name: 'Widerspruchssicherheit fehlt',
        vorbereiten: () => page.evaluate(daten => window.zeichneBewertung(daten), CLAIM_TESTDATEN),
        pruefen: () => pruefeClaimWiderspruchsdetails(page),
        mutieren: () => page.evaluate(() => {
          const el = document.querySelector('#bewertungClaims .claimWiderspruchSicherheit');
          if (!el) throw new Error('Widerspruchssicherheit nicht gefunden');
          el.remove();
        }),
      },
      // Drei gezielte Gegenproben für die Geometrie-Prüfung. Sie injizieren
      // je genau eines der drei Kriterien und verlangen den passenden Befund,
      // nicht nur irgendeinen Geometriefehler.
      {
        ansicht: 'agents',
        id: 'text250.negativtest.geometrie-abgeschnitten',
        name: 'Geometrie abgeschnittener Inhalt',
        erwarte: 'wird abgeschnitten',
        pruefen: () => pruefeGeometrie(page, 'agents'),
        mutieren: () => mutiereGeometrie(page, 'agents', 'abgeschnitten'),
      },
      {
        ansicht: 'agents',
        id: 'text250.negativtest.geometrie-ueberlappung',
        name: 'Geometrie überlappende Steuerelemente',
        erwarte: 'Steuerelemente überlappen',
        pruefen: () => pruefeGeometrie(page, 'agents'),
        mutieren: () => mutiereGeometrie(page, 'agents', 'ueberlappung'),
      },
      {
        ansicht: 'agents',
        id: 'text250.negativtest.geometrie-fokusring',
        name: 'Geometrie fehlender Fokusring',
        erwarte: 'Fokusring fehlt',
        pruefen: () => pruefeGeometrie(page, 'agents'),
        mutieren: () => mutiereGeometrie(page, 'agents', 'fokusring'),
      },
    ];

    const erkannt = [];
    const verfehlt = [];
    let negativFehler = 0;
    const fallIds = new Set();
    for (const fall of faelle) {
      if (typeof fall.id !== 'string' || !fall.id) {
        throw new Error(`Negativtest: Fall «${fall.name || fall.ansicht || '?'}» ohne stabile Fall-ID`);
      }
      if (fallIds.has(fall.id)) {
        throw new Error(`Negativtest: doppelte Fall-ID «${fall.id}»`);
      }
      fallIds.add(fall.id);
    }

    for (const [index, fall] of faelle.entries()) {
      const fallName = fall.name || fall.ansicht;
      const fallId = fall.id;
      // Jeder Fall startet auf einer frischen Seite: Der Acht-Sekunden-Refresh
      // darf eine absichtliche DOM-Mutation nicht zwischenzeitlich zurücksetzen.
      if (index > 0) {
        await page.reload({ waitUntil: 'domcontentloaded' });
        await page.waitForFunction(
          () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
          null, { timeout: 15000 },
        );
        await page.waitForTimeout(250);
      }
      const nav = page.locator(`.nav[data-v="${fall.ansicht}"]`);
      if (await nav.count()) await nav.click();
      else await page.evaluate(v => zeige(v), fall.ansicht);
      await page.waitForTimeout(WARTEZEIT[fall.ansicht] || 500);
      if (fall.vorbereiten) await fall.vorbereiten();
      const pruefe = fall.pruefen || (() => pruefeInhalte(page, fall.ansicht));
      const sauber = await pruefe();
      if (!sauber || sauber.length) {
        // Der unveränderte Zustand muss ohne Befund bleiben. Meldet der
        // Prüfer hier etwas, ist das ein Fehler des Negativtests und wird
        // separat gezählt, statt den Lauf stillschweigend zu beenden.
        negativFehler += sauber.length;
        const text = `${fallName}: unveränderter Zustand meldet Befunde: ${sauber.join('; ')}`;
        verfehlt.push(text);
        meldeFall(fallId, false, text);
        continue;
      }

      await fall.mutieren();
      const befund = await pruefe();
      if (!befund || !befund.length) {
        const text = `${fallName}: absichtlich falscher Inhalt wurde nicht erkannt`;
        verfehlt.push(text);
        meldeFall(fallId, false, text);
        continue;
      }
      if (fall.erwarte && !befund.some(text => text.includes(fall.erwarte))) {
        const text = `${fallName}: erwarteter Befund «${fall.erwarte}» fehlt `
          + `(${befund.join('; ')})`;
        verfehlt.push(text);
        meldeFall(fallId, false, text);
        continue;
      }
      erkannt.push(fallId);
      meldeFall(fallId, true);
      console.log(`Negativtest ${fallName}: erkannt – ${befund[0]}`);
    }

    schreibeErgebnis(opt, { negativtest: erkannt.length, negativFehler });
    console.log(`Negativtest: ${erkannt.length}/${faelle.length} Fälle erkannt, `
      + `${negativFehler} Befunde im unveränderten Zustand`);
    if (seitenfehler.length || verfehlt.length) {
      throw new Error([...seitenfehler, ...verfehlt].join('; '));
    }
    console.log(`Negativtest OK: ${erkannt.length}/${faelle.length} falsche Inhalte erkannt`);
  } finally {
    await browser.close();
  }
}

function artefaktSlug(text) {
  return String(text)
    .toLowerCase()
    .replace(/ä/g, 'ae')
    .replace(/ö/g, 'oe')
    .replace(/ü/g, 'ue')
    .replace(/ß/g, 'ss')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80)
    .replace(/-+$/g, '');
}

function schiffsclusterBildName(breite, nummer, meldung, praefix = '') {
  const detail = meldung
    .replace(/^\d+px\/[^:]+:\s*/, '')
    .replace(/^Raumschiff:\s*/, '');
  return `${praefix}${breite}px-ship-cluster-${String(nummer).padStart(2, '0')}-${artefaktSlug(detail) || 'befund'}.png`;
}


function befundTextPfad(opt) {
  const praefix = opt.bildPraefix ? `${opt.bildPraefix}-` : '';
  return join(opt.bilder, `${praefix}text250-befunde.txt`);
}

async function schreibeDiagnose(page, opt, breite, ansicht, neue) {
  if (!opt.bilder || !neue.length) return { bilder: [], html: null };
  const praefix = opt.bildPraefix ? `${opt.bildPraefix}-` : '';
  const html = join(opt.bilder, `${praefix}${breite}px-${ansicht}.html`);
  writeFileSync(html, await page.content());
  console.log(`HTML: ${html}`);

  const bilder = [];
  const clusterFehler = ansicht === 'ship'
    ? neue.filter(text => /\/ship:\s*Raumschiff:/.test(text))
    : [];
  if (clusterFehler.length) {
    for (const [index, meldung] of clusterFehler.entries()) {
      const datei = join(opt.bilder, schiffsclusterBildName(breite, index + 1, meldung, praefix));
      if (bilder.includes(datei)) throw new Error(`Doppelter Screenshot-Name: ${datei}`);
      await page.screenshot({ path: datei, fullPage: true });
      bilder.push(datei);
      console.log(`Screenshot: ${datei}`);
    }
    const weitere = neue.filter(text => !clusterFehler.includes(text));
    if (weitere.length) {
      const datei = join(opt.bilder,
        `${praefix}${breite}px-ship-layout-${artefaktSlug(weitere[0]) || 'befund'}.png`);
      await page.screenshot({ path: datei, fullPage: true });
      bilder.push(datei);
      console.log(`Screenshot: ${datei}`);
    }
  } else {
    const datei = join(opt.bilder, `${praefix}${breite}px-${ansicht}.png`);
    await page.screenshot({ path: datei, fullPage: true });
    bilder.push(datei);
    console.log(`Screenshot: ${datei}`);
  }
  const befundDatei = befundTextPfad(opt);
  const kopf = existsSync(befundDatei) && statSync(befundDatei).size > 0
    ? ''
    : `# Text250-Befunde\n\nURL: ${page.url()}\n\n`;
  const eintrag = [
    `## ${breite}px / ${ansicht}`,
    `Zeit: ${new Date().toISOString()}`,
    `Befunde: ${neue.length}`,
    ...neue.map((text, index) => `${index + 1}. ${text}`),
    `HTML: ${html}`,
    `Screenshots: ${bilder.length ? bilder.join(', ') : 'keine'}`,
    '',
    '',
  ].join('\n');
  appendFileSync(befundDatei, kopf + eintrag);
  console.log(`Befunde: ${befundDatei}`);
  return { bilder, html };
}

async function pruefeScreenshotSelbsttest(url, bilderPfad, bildPraefix = '', opt = null) {
  if (!bilderPfad) throw new Error('--selbsttest-cluster benötigt --bilder <verzeichnis>');
  mkdirSync(bilderPfad, { recursive: true });
  writeFileSync(befundTextPfad({ bilder: bilderPfad, bildPraefix }), '');
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 360, height: 900 }, deviceScaleFactor: 1 });
    await page.goto(`${url}/?v=selbsttest-cluster`, { waitUntil: 'domcontentloaded' });
    await page.locator('.nav[data-v="ship"]').click();
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 10000 },
    );
    await page.waitForFunction(() => document.querySelectorAll('#shipWorld .px-dept').length === 11,
      null, { timeout: 10000 });
    // Der erste Datenrender darf den absichtlich entfernten Cluster nicht
    // gleich wieder einsetzen; danach bleibt das DOM bis zum 8-s-Refresh stabil.
    await page.waitForTimeout(1000);
    await page.evaluate(() => {
      const cluster = [...document.querySelectorAll('#shipWorld .px-dept')];
      const s = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'S');
      const a = cluster.find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
      if (!s || !a) throw new Error('Schiffscluster S oder A nicht gefunden');
      s.remove();
      const raeume = [...a.querySelectorAll('.px-room[data-agent]')];
      if (raeume.length !== 10) throw new Error(`Schiffscluster A hat ${raeume.length} statt 10 Agentenräume`);
      raeume[0].remove();
    });
    const befunde = await pruefeSchiffCluster(page);
    const fehlend = befunde.find(text => text.includes('Abteilung S fehlt'));
    if (!fehlend) throw new Error(`Fehlender Cluster S wurde nicht gemeldet: ${befunde.join('; ')}`);
    if (befunde.length < 2) {
      throw new Error(`Mehrfachbefund wurde nicht erzeugt: ${befunde.join('; ')}`);
    }
    const neue = befunde.map(text => `360px/ship: ${text}`);
    const { bilder, html } = await schreibeDiagnose(page, { bilder: bilderPfad, bildPraefix }, 360, 'ship', neue);
    if (bilder.length !== neue.length) {
      throw new Error(`Nicht für jeden Befund ein Screenshot: ${neue.length} Befunde, ${bilder.length} Bilder`);
    }
    if (new Set(bilder).size !== bilder.length) {
      throw new Error(`Doppelte Screenshot-Namen: ${bilder.join(', ')}`);
    }
    const sBild = bilder.find(datei => datei.includes('abteilung-s-fehlt'));
    if (!sBild) {
      throw new Error(`Screenshot für fehlenden Cluster S fehlt: ${bilder.join(', ')}`);
    }
    for (const datei of bilder) {
      if (!existsSync(datei) || statSync(datei).size === 0) {
        throw new Error(`Screenshot ist leer oder fehlt: ${datei}`);
      }
    }
    if (!html || !existsSync(html) || statSync(html).size === 0) {
      throw new Error(`HTML-Diagnose ist leer oder fehlt: ${html}`);
    }
    const befundDatei = befundTextPfad({ bilder: bilderPfad, bildPraefix });
    if (!existsSync(befundDatei) || statSync(befundDatei).size === 0) {
      throw new Error(`Befunddatei ist leer oder fehlt: ${befundDatei}`);
    }
    const befundText = readFileSync(befundDatei, 'utf8');
    for (const erwartet of ['Abteilung S fehlt', '99 statt 103', 'Screenshots:']) {
      if (!befundText.includes(erwartet)) {
        throw new Error(`Befunddatei enthält ${erwartet} nicht: ${befundDatei}`);
      }
    }
    meldeFall('text250.selbsttest.cluster', true);
    if (opt) schreibeErgebnis(opt, { selbsttestBefunde: befunde.length, selbsttestScreenshots: bilder.length });
    console.log(`Selbsttest OK: fehlender Schiffscluster S · ${bilder.length} gleichzeitige Cluster-Befunde · eindeutige Screenshotnamen · ${sBild} · ${befundDatei}`);
  } finally {
    await browser.close();
  }
}

async function pruefeAgentScreenshotSelbsttest(url, bilderPfad, bildPraefix = '', opt = null) {
  if (!bilderPfad) throw new Error('--selbsttest-agent benötigt --bilder <verzeichnis>');
  mkdirSync(bilderPfad, { recursive: true });
  writeFileSync(befundTextPfad({ bilder: bilderPfad, bildPraefix }), '');
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 360, height: 900 }, deviceScaleFactor: 1 });
    await page.goto(`${url}/?v=selbsttest-agent`, { waitUntil: 'domcontentloaded' });
    await page.locator('.nav[data-v="ship"]').click();
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 10000 },
    );
    await page.waitForFunction(() => document.querySelectorAll('#shipWorld .px-dept').length === 11,
      null, { timeout: 10000 });
    await page.waitForTimeout(1000);
    await page.evaluate(() => {
      const a = [...document.querySelectorAll('#shipWorld .px-dept')]
        .find(el => (el.querySelector('.px-dept-head b')?.textContent || '').trim() === 'A');
      if (!a) throw new Error('Schiffscluster A nicht gefunden');
      const raeume = [...a.querySelectorAll('.px-room[data-agent]')];
      if (raeume.length !== 10) throw new Error(`Schiffscluster A hat ${raeume.length} statt 10 Agentenräume`);
      raeume[0].remove();
    });
    const befunde = await pruefeSchiffCluster(page);
    const fehlend = befunde.find(text => text.includes('Abteilung A hat 9 statt 10 Agenten'));
    if (!fehlend) throw new Error(`Fehlender Agent in Cluster A wurde nicht gemeldet: ${befunde.join('; ')}`);
    const neue = [`360px/ship: ${fehlend}`];
    const { bilder, html } = await schreibeDiagnose(page, { bilder: bilderPfad, bildPraefix }, 360, 'ship', neue);
    const praefix = bildPraefix ? `${bildPraefix}-` : '';
    const erwartet = join(bilderPfad, `${praefix}360px-ship-cluster-01-abteilung-a-hat-9-statt-10-agenten.png`);
    if (!bilder.includes(erwartet)) {
      throw new Error(`Screenshotpfad fehlt: erwartet ${erwartet}, erhalten ${bilder.join(', ')}`);
    }
    if (!existsSync(erwartet) || statSync(erwartet).size === 0) {
      throw new Error(`Screenshot ist leer oder fehlt: ${erwartet}`);
    }
    if (!html || !existsSync(html) || statSync(html).size === 0) {
      throw new Error(`HTML-Diagnose ist leer oder fehlt: ${html}`);
    }
    const befundDatei = befundTextPfad({ bilder: bilderPfad, bildPraefix });
    if (!existsSync(befundDatei) || !readFileSync(befundDatei, 'utf8').includes('Abteilung A hat 9 statt 10 Agenten')) {
      throw new Error(`Befunddatei enthält den fehlenden Agenten nicht: ${befundDatei}`);
    }
    meldeFall('text250.selbsttest.agent', true);
    if (opt) schreibeErgebnis(opt, { selbsttestAgentBefunde: befunde.length, selbsttestAgentScreenshots: bilder.length });
    console.log(`Selbsttest OK: fehlender Agent in Cluster A · ${erwartet} · ${befundDatei}`);
  } finally {
    await browser.close();
  }
}

async function pruefeKopfzeile(browser, url) {
  const page = await browser.newPage({ viewport: { width: 1024, height: 900 }, deviceScaleFactor: 1 });
  const befunde = [];
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.waitForTimeout(250);
    const stand = await page.evaluate(() => {
      const top = document.querySelector('.top');
      const button = document.querySelector('#runBtn');
      const r = button.getBoundingClientRect();
      return {
        topScroll: top.scrollWidth,
        topClient: top.clientWidth,
        documentScroll: document.documentElement.scrollWidth,
        viewport: innerWidth,
        button: { links: r.left, rechts: r.right, oben: r.top, unten: r.bottom },
      };
    });
    if (stand.topScroll > stand.topClient + 1) {
      befunde.push(`Kopfzeile läuft horizontal über (${stand.topScroll}>${stand.topClient})`);
    }
    if (stand.documentScroll > stand.viewport + 1) {
      befunde.push(`Seite hat horizontalen Überlauf (${stand.documentScroll}>${stand.viewport})`);
    }
    const b = stand.button;
    if (b.links < 0 || b.rechts > stand.viewport || b.oben < 0 || b.unten > 900) {
      befunde.push(`«Lauf starten» ist nicht sichtbar (${Math.round(b.links)}–${Math.round(b.rechts)})`);
    }
  } finally {
    await page.close();
  }
  return befunde;
}

async function pruefeLegendeDesktop(browser, url) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const befunde = [];
  try {
    await page.goto(`${url}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(
      () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
      null, { timeout: 15000 },
    );
    await page.locator('.nav[data-v="ship"]').click();
    await page.waitForFunction(
      () => document.querySelectorAll('#shipWorld .px-dept').length === 11
        && document.querySelector('#shipLegend')?.hidden === false,
      null, { timeout: 10000 },
    );
    await page.waitForTimeout(500);
    const stand = await page.evaluate(() => {
      const el = document.querySelector('#shipLegend');
      if (!el) return null;
      const side = document.querySelector('#shipSide');
      const rahmen = el.getBoundingClientRect();
      const seite = side?.getBoundingClientRect();
      return {
        sichtbar: el.getClientRects().length > 0,
        imPanel: !!seite && rahmen.left >= seite.left - 1 && rahmen.right <= seite.right + 1,
        seitenScroll: document.documentElement.scrollWidth,
        viewport: innerWidth,
      };
    });
    if (!stand) {
      befunde.push('Raumschiff: Ops-Abteilungslegende fehlt');
      return befunde;
    }
    if (!stand.sichtbar) befunde.push('Raumschiff: Ops-Abteilungslegende ist nicht sichtbar');
    if (!stand.imPanel) befunde.push('Raumschiff: Ops-Abteilungslegende steht nicht in der Ops-Konsole');
    if (stand.seitenScroll > stand.viewport + 1) {
      befunde.push(`Raumschiff: Seite hat horizontalen Überlauf (${stand.seitenScroll}>${stand.viewport})`);
    }
    befunde.push(...await pruefeOpsLegende(page));
  } finally {
    await page.close();
  }
  return befunde;
}

async function main() {
  const opt = argumente(process.argv.slice(2));
  const claimBreiten = [...new Set([...opt.breiten, 240])];
  const { validierungen } = await pruefeServer(opt.url);
  if (opt.selbsttestCluster) {
    await pruefeScreenshotSelbsttest(opt.url, opt.bilder, opt.bildPraefix, opt);
    return;
  }
  if (opt.selbsttestAgent) {
    await pruefeAgentScreenshotSelbsttest(opt.url, opt.bilder, opt.bildPraefix, opt);
    return;
  }
  if (opt.negativtest) {
    await pruefeNegativtest(opt);
    return;
  }
  console.log(`250-%-Prüflauf: ${opt.ansichten.length} Ansichten × ${opt.breiten.length} Breiten · ${validierungen} Validierungen im Bericht`);
  if (opt.bilder) {
    mkdirSync(opt.bilder, { recursive: true });
    writeFileSync(befundTextPfad(opt), '');
  }

  const browser = await chromium.launch({ headless: true });
  const fehler = [];
  const hinweise = new Set();
  let tabellenGesamt = 0, zellenGesamt = 0, bilderGesamt = 0, tooltipGesamt = 0, tastaturGesamt = 0, refreshGesamt = 0, refreshNegativGesamt = 0, labFokusGesamt = 0, inhaltGesamt = 0, agentenPruefungen = 0, legendeGesamt = 0, legendeDesktopGeprueft = 0, kopfGeprueft = 0, schmaleAnsichten = 0, schreibwegeGesamt = 0, claimPruefungen = 0, geometrieGesamt = 0, labGuardGesamt = 0, labPauseGesamt = 0, listenUmsortierungGesamt = 0, taktGesamt = 0, textlaufGeprueft = 0, reiterGeprueft = 0;
  const geometrieNachBreite = new Map([[240, []], [280, []], [360, []]]);

  try {
    const kopfBefunde = await pruefeKopfzeile(browser, opt.url);
    meldeFall('text250.header.1024', kopfBefunde.length === 0, kopfBefunde.join('; '));
    kopfGeprueft++;
    for (const text of kopfBefunde) fehler.push(`1024px/kopf: ${text}`);

    const schmaleErgebnis = await pruefe240Ansichten(browser, opt.url, opt.ansichten);
    schmaleAnsichten = schmaleErgebnis.ergebnisse.length;
    for (const eintrag of schmaleErgebnis.ergebnisse) {
      meldeFall(`text250.240.${eintrag.ansicht}`, eintrag.ok);
    }
    geometrieGesamt += schmaleErgebnis.geometrie.anzahl;
    geometrieNachBreite.get(240).push(...schmaleErgebnis.geometrie.befunde);
    for (const text of schmaleErgebnis.befund) fehler.push(text);

    const desktopLegendeBefunde = await pruefeLegendeDesktop(browser, opt.url);
    meldeFall('text250.legend.1440', desktopLegendeBefunde.length === 0, desktopLegendeBefunde.join('; '));
    legendeDesktopGeprueft++;
    for (const text of desktopLegendeBefunde) fehler.push(`1440px/legende: ${text}`);

    if (opt.ansichten.includes('lab')) {
      for (const breite of [LAB_FOKUS_BREITE, 280]) {
        const refreshBefunde = await pruefeLabAutoRefresh(browser, opt.url, 'lab', breite);
        const id = breite === LAB_FOKUS_BREITE ? 'text250.refresh' : `text250.refresh.${breite}`;
        meldeFall(id, refreshBefunde.length === 0, refreshBefunde.join('; '));
        refreshGesamt++;
        for (const text of refreshBefunde) fehler.push(`${breite}px/lab: ${text}`);
      }
      const refreshNegativBefunde = await pruefeLabAutoRefreshNegativ(browser, opt.url, LAB_FOKUS_BREITE);
      meldeFall('text250.refresh-negativ', refreshNegativBefunde.length === 0, refreshNegativBefunde.join('; '));
      refreshNegativGesamt++;
      for (const text of refreshNegativBefunde) fehler.push(`${LAB_FOKUS_BREITE}px/lab: ${text}`);
      for (const variante of LAB_FOKUS_VARIANTEN) {
        const labFokusBefunde = await pruefeLabFokusAutoRefresh(browser, opt.url, LAB_FOKUS_BREITE, variante);
        meldeFall(`text250.lab-focus.${variante.id}`, labFokusBefunde.length === 0, labFokusBefunde.join('; '));
        labFokusGesamt++;
        for (const text of labFokusBefunde) fehler.push(`${LAB_FOKUS_BREITE}px/lab: ${text}`);
      }
      const labGuardBefunde = await pruefeLabGuardLogik(browser, opt.url, LAB_FOKUS_BREITE, opt.bilder);
      meldeFall('text250.lab-guard', labGuardBefunde.length === 0, labGuardBefunde.join('; '));
      labGuardGesamt++;
      for (const text of labGuardBefunde) fehler.push(`${LAB_FOKUS_BREITE}px/lab: ${text}`);
      const labPauseBefunde = await pruefeLabPauseHinweis(browser, opt.url, LAB_FOKUS_BREITE, opt.bilder);
      meldeFall('text250.lab-pause', labPauseBefunde.length === 0, labPauseBefunde.join('; '));
      labPauseGesamt++;
      for (const text of labPauseBefunde) fehler.push(`${LAB_FOKUS_BREITE}px/lab: ${text}`);
      const umsortierBefunde = await pruefeListenUmsortierung(browser, opt.url, LAB_FOKUS_BREITE, opt.bilder);
      meldeFall('text250.listen-umsortierung', umsortierBefunde.length === 0, umsortierBefunde.join('; '));
      listenUmsortierungGesamt++;
      for (const text of umsortierBefunde) fehler.push(`${LAB_FOKUS_BREITE}px/lab: ${text}`);
      const taktBefunde = await pruefeRefreshTakt(browser, opt.url, opt.breiten[0]);
      meldeFall('text250.refresh-takt', taktBefunde.length === 0, taktBefunde.join('; '));
      taktGesamt++;
      for (const text of taktBefunde) fehler.push(`${opt.breiten[0]}px: ${text}`);
      const labNormal = await pruefeLabListeNormal(browser, opt.url);
      meldeFall('text250.lab-liste.352', labNormal.befund.length === 0, labNormal.befund.join('; '));
      for (const text of labNormal.befund) fehler.push(`352px/lab: ${text}`);
      const labSchmal = await pruefeLabListeSchmal(browser, opt.url);
      meldeFall('text250.lab-liste.240-250', labSchmal.befund.length === 0, labSchmal.befund.join('; '));
      for (const text of labSchmal.befund) fehler.push(`240px/lab (250 %): ${text}`);
    }

    for (const breite of opt.breiten) {
      const page = await browser.newPage({ viewport: { width: breite, height: 900 }, deviceScaleFactor: 1 });
      page.on('pageerror', err => fehler.push(`${breite}px: ${err}`));
      await page.goto(`${opt.url}/`, { waitUntil: 'domcontentloaded' });
      await page.waitForFunction(
        () => (document.querySelector('#cMode')?.textContent || '').trim().length > 2,
        null, { timeout: 15000 },
      );
      await page.waitForTimeout(250);

      for (const ansicht of opt.ansichten) {
        const nav = page.locator(`.nav[data-v="${ansicht}"]`);
        if (await nav.count()) await nav.click();
        else await page.evaluate(v => zeige(v), ansicht);
        await page.waitForTimeout(WARTEZEIT[ansicht]);
        if (ansicht === 'ship') {
          // Die Company-API wird beim Öffnen asynchron geladen. Auf ihren
          // Endzustand warten, damit die Messung nicht die Ladeansicht trifft.
          await page.waitForFunction(() => {
            const text = document.querySelector('#companyTag')?.textContent || '';
            return /live|API-FEHLER|keine Daten/.test(text);
          }, null, { timeout: 5000 });
        }
        let kurveGefunden = null;
        if (ansicht === 'lab') kurveGefunden = await waehleKurvenKandidat(page);

        const vorher = fehler.length;
        await skaliere(page, 2.5);
        await page.waitForTimeout(150);

        const reiterFolge = ansicht === 'spider' ? SPIDER_REITER : [null];
        for (const reiter of reiterFolge) {
          if (reiter) await oeffneSpiderReiter(page, reiter);
          const vorne = reiter ? `${reiter}: ` : '';
          const ansichtBefund = await messeAnsicht(page, ansicht, breite);
          if (!ansichtBefund.gerendert) ansichtBefund.befunde.push('Ansicht wurde nicht gerendert');
          for (const text of ansichtBefund.befunde) fehler.push(`${breite}px/${ansicht}: ${vorne}${text}`);
          if (ansicht === 'lab' && !reiter) {
            const labSkaliert = await leseLabListe(page);
            if (labSkaliert.anzahl && labSkaliert.nichtRechts) {
              fehler.push(`${breite}px/lab: ${labSkaliert.nichtRechts} von ${labSkaliert.anzahl} Statusspalten bei 250 % nicht rechts`);
            }
            if (labSkaliert.anzahl && labSkaliert.statusFehlt) {
              fehler.push(`${breite}px/lab: ${labSkaliert.statusFehlt} Zeilen ohne Urteil oder Profit Factor bei 250 %`);
            }
            // Bei 280 px und 250 % ist das kontrollierte Untereinanderer
            // (rechtsbündig) gewollt; ab 320 px muss die Statusspalte oben
            // neben dem Text bleiben.
            if (breite > 280 && labSkaliert.anzahl && labSkaliert.statusUnten) {
              fehler.push(`${breite}px/lab: ${labSkaliert.statusUnten} Statusspalten sitzen bei 250 % unter dem Titel`);
            }
            if (labSkaliert.anzahlAbweichend) {
              fehler.push(`${breite}px/lab: ${labSkaliert.anzahl} von ${labSkaliert.erwartet} Kandidaten bei 250 % gelistet`);
            }
            if (labSkaliert.inhaltFehlt) {
              fehler.push(`${breite}px/lab: ${labSkaliert.inhaltFehlt} Zeilen ohne sichtbaren Titel oder Parameter bei 250 %`);
            }
          }

          if (!reiter) {
            const inhaltsBefunde = await pruefeInhalte(page, ansicht);
            if (inhaltsBefunde) {
              inhaltGesamt++;
              for (const text of inhaltsBefunde) fehler.push(`${breite}px/${ansicht}: ${text}`);
            }
            if (ansicht === 'ship') {
              agentenPruefungen++;
              legendeGesamt++;
              for (const text of await pruefeOpsLegende(page)) fehler.push(`${breite}px/${ansicht}: ${text}`);
            }

            if (ansicht === 'lab') {
              if (kurveGefunden) {
                const kurvenBefunde = await pruefeKurvenTooltip(page, ansicht, breite);
                if (kurvenBefunde) tooltipGesamt++;
                for (const text of kurvenBefunde || []) fehler.push(`${breite}px/${ansicht}: ${text}`);
                const tastaturBefunde = await pruefeKurvenTastatur(page, ansicht);
                if (tastaturBefunde) tastaturGesamt++;
                for (const text of tastaturBefunde || []) fehler.push(`${breite}px/${ansicht}: ${text}`);
              } else {
                hinweise.add('Keine Kapitalkurve im Lab gefunden – Tooltip und Tastatur nicht geprüft.');
              }
            }
          }

          if (opt.tabellen) {
            const tabellenBefund = await stresseTabellen(page, ansicht, breite);
            tabellenGesamt += tabellenBefund.tabellen;
            zellenGesamt += tabellenBefund.zellen;
            for (const text of tabellenBefund.befunde) fehler.push(`${breite}px/${ansicht}: ${vorne}${text}`);
          }
          for (const text of await pruefeZoom(page, ansicht)) fehler.push(`${breite}px/${ansicht}: ${vorne}${text}`);

          if (breite === 280 || breite === 360) {
            const geometrie = await pruefeGeometrie(page, ansicht);
            geometrieGesamt++;
            if (geometrie.length) {
              geometrieNachBreite.get(breite).push(...geometrie.map(text => `${breite}px/${ansicht}: ${vorne}${text}`));
              for (const text of geometrie) fehler.push(`${breite}px/${ansicht}: ${vorne}${text}`);
            }
          }
        }

        if (opt.bilder && fehler.length > vorher) {
          const { bilder } = await schreibeDiagnose(page, opt, breite, ansicht, fehler.slice(vorher));
          bilderGesamt += bilder.length;
        }
      }
      await page.close();

    }

    for (const breite of [240, 280, 360]) {
      const geometrie = geometrieNachBreite.get(breite);
      meldeFall(`text250.geometrie.${breite}`, geometrie.length === 0, geometrie.join('; '));
    }

    if (opt.ansichten.includes('spider')) {
      for (const breite of claimBreiten) {
        const claimBefunde = await pruefeClaimMetadaten(browser, opt.url, breite);
        meldeFall(`text250.claims.${breite}`, claimBefunde.length === 0, claimBefunde.join('; '));
        claimPruefungen++;
        for (const text of claimBefunde) fehler.push(`${breite}px/spider: ${text}`);
      }
      const textlaufBefunde = await pruefeTextlaufPanel(browser, opt.url);
      meldeFall('text250.240.spider-textlauf', textlaufBefunde.length === 0, textlaufBefunde.join('; '));
      textlaufGeprueft++;
      for (const text of textlaufBefunde) fehler.push(`240px/spider-textlauf: ${text}`);
      const reiterBefunde = await pruefeSpiderReiter(browser, opt.url);
      meldeFall('text250.spider-reiter', reiterBefunde.length === 0, reiterBefunde.join('; '));
      reiterGeprueft++;
      for (const text of reiterBefunde) fehler.push(`360px/spider-reiter: ${text}`);
    }

    const schreibPage = await browser.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 });
    schreibPage.on('pageerror', err => fehler.push(`schreibwege: ${err}`));
    await schreibPage.goto(`${opt.url}/`, { waitUntil: 'domcontentloaded' });
    const schreibBefunde = await pruefeCompanySchreibwege(schreibPage);
    schreibwegeGesamt += schreibBefunde.geprueft;
    for (const text of schreibBefunde.befunde) fehler.push(`schreibwege: ${text}`);
    await schreibPage.close();
  } finally {
    await browser.close();
  }

  for (const text of hinweise) console.warn(`Hinweis: ${text}`);

  if (fehler.length) meldeFall('text250.ueberlauf', false, fehler.slice(0, 5).join('; '));
  schreibeErgebnis(opt, {
    kopf: kopfGeprueft,
    schmaleAnsichten,
    claims: claimPruefungen,
    langhost114: langhost114Pruefungen,
    refresh: refreshGesamt,
    refreshNegativ: refreshNegativGesamt,
    labFokus: labFokusGesamt,
    tooltip: tooltipGesamt,
    tastatur: tastaturGesamt,
    inhalte: inhaltGesamt,
    agenten: agentenPruefungen,
    legende: legendeGesamt,
    legendeDesktop: legendeDesktopGeprueft,
    schreibwege: schreibwegeGesamt,
    geometrie: geometrieGesamt,
    labGuard: labGuardGesamt,
    labPause: labPauseGesamt,
    listenUmsortierung: listenUmsortierungGesamt,
    takt: taktGesamt,
    textlauf: textlaufGeprueft,
    spiderReiter: reiterGeprueft,
  });
  if (fehler.length) {
    console.error(`\nBefunde: ${fehler.length}`);
    for (const zeile of fehler.slice(0, 120)) console.error(`  ✗ ${zeile}`);
    if (fehler.length > 120) console.error(`  … und ${fehler.length - 120} weitere`);
    process.exit(1);
  }
  // Ergebniszeile aus Teilen bauen: gleiche Reihenfolge und Wortlaute wie
  // bisher, aber ohne verschachtelte Bedingung je Zähler. Der Langhost-Zähler
  // steht wie die übrigen in dieser Zeile; die Zeichenzahl gehört zum Fall.
  const teile = ['OK: keine Überläufe'];
  const zaehle = (anzahl, beschriftung, zusatz = '') => {
    if (anzahl) teile.push(`${beschriftung} ${anzahl}× geprüft${zusatz}`);
  };
  if (kopfGeprueft) teile.push(`Kopfzeile ${kopfGeprueft}× geprüft`);
  if (schmaleAnsichten) teile.push(`240px ${schmaleAnsichten} Ansichten geprüft`);
  if (opt.tabellen) teile.push(`${tabellenGesamt} Tabellen mit ${zellenGesamt} Zellen geprüft`);
  zaehle(inhaltGesamt, 'Inhalte');
  zaehle(claimPruefungen, 'Claims');
  zaehle(langhost114Pruefungen, `Langhost 114 (${LANGHOST_114.length} Zeichen)`);
  zaehle(agentenPruefungen, 'Agenten');
  zaehle(legendeGesamt, 'Legende');
  zaehle(legendeDesktopGeprueft, 'Desktop-Legende');
  zaehle(tooltipGesamt, 'Tooltip');
  zaehle(tastaturGesamt, 'Tastatur');
  zaehle(refreshGesamt, 'Refresh', ' (HTTP 200, Kopf- und Datenmarker)');
  zaehle(refreshNegativGesamt, 'Refresh-Negativ');
  zaehle(labFokusGesamt, 'Lab-Fokus');
  zaehle(labGuardGesamt, 'Lab-Guard');
  zaehle(labPauseGesamt, 'Lab-Pause');
  zaehle(listenUmsortierungGesamt, 'Listen-Umsortierung');
  zaehle(taktGesamt, 'Refresh-Takt');
  zaehle(reiterGeprueft, 'Spider-Reiter');
  zaehle(schreibwegeGesamt, 'Schreibwege');
  zaehle(geometrieGesamt, 'Geometrie');
  if (bilderGesamt) teile.push(`${bilderGesamt} Screenshots`);
  console.log(teile.join(' · '));
}

main().catch(fehler => {
  console.error(fehler instanceof Error ? fehler.message : fehler);
  process.exit(1);
});
