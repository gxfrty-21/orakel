#!/usr/bin/env node
/**
 * Bericht-Vertrag des Dashboards – ohne Browser prüfbar.
 *
 * ``--url`` holt ``/api/report`` und prüft die Form, auf die sich Cockpit,
 * Papier- und Spider-Ansicht verlassen. Eine leere Datenbank liefert ``null``
 * bei Beträgen und Equity; geprüft wird deshalb die Struktur, nicht ein
 * bestimmter Wert. So deckt die browsorfreie Prüfung neben dem Widerspruch
 * auch den Bericht ab, aus dem die Oberfläche ihre Kennzahlen zieht.
 *
 * Aufruf:
 *   node scripts/report-api-pruefung.mjs --url http://127.0.0.1:3300
 */

import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const FENSTER = ['heute', '7t', '1m'];

function objekt(wert, pfad) {
  if (!wert || typeof wert !== 'object' || Array.isArray(wert)) {
    throw new Error(`${pfad} fehlt oder ist kein Objekt`);
  }
  return wert;
}

function liste(wert, pfad) {
  if (!Array.isArray(wert)) {
    throw new Error(`${pfad} fehlt oder ist keine Liste`);
  }
  return wert;
}

function zahlOderNull(wert, pfad) {
  if (wert === null) return wert;
  if (typeof wert !== 'number' || !Number.isFinite(wert)) {
    const darstellung = typeof wert === 'number' ? String(wert) : JSON.stringify(wert);
    throw new Error(`${pfad} ist weder endliche Zahl noch null: ${darstellung}`);
  }
  return wert;
}

/**
 * Prüft eine ``/api/report``-Antwort gegen den Vertrag der Oberfläche.
 * Gibt ``{schema, modus, positionen, artikel}`` zurück und wirft bei
 * Vertragsverletzungen einen ``Error`` mit sprechender Meldung.
 */
export function reportBefund(bericht) {
  const d = objekt(bericht, 'Bericht');
  if (typeof d.schema !== 'number') {
    throw new Error(`Bericht-Schema fehlt oder ist keine Zahl: ${JSON.stringify(d.schema)}`);
  }
  if (typeof d.modus !== 'string' || !d.modus) {
    throw new Error('Bericht ohne Modus');
  }
  if (typeof d.erstellt !== 'string' || !d.erstellt) {
    throw new Error('Bericht ohne Erstellungszeit');
  }

  const cockpit = objekt(d.cockpit, 'cockpit');
  const konto = objekt(cockpit.konto, 'cockpit.konto');
  zahlOderNull(konto.equity, 'cockpit.konto.equity');
  if (typeof konto.start_kapital !== 'number') {
    throw new Error('cockpit.konto.start_kapital ist keine Zahl');
  }
  const gewinn = objekt(cockpit.gewinn, 'cockpit.gewinn');
  for (const fenster of FENSTER) {
    const teil = objekt(gewinn[fenster], `cockpit.gewinn.${fenster}`);
    zahlOderNull(teil.betrag, `cockpit.gewinn.${fenster}.betrag`);
    zahlOderNull(teil.pct, `cockpit.gewinn.${fenster}.pct`);
    liste(teil.verlauf, `cockpit.gewinn.${fenster}.verlauf`);
  }
  const positionen = liste(cockpit.positionen, 'cockpit.positionen');
  zahlOderNull(cockpit.positionen_ergebnis, 'cockpit.positionen_ergebnis');

  const loop = objekt(d.loop, 'loop');
  const loopKonto = objekt(loop.konto, 'loop.konto');
  zahlOderNull(loopKonto.wert, 'loop.konto.wert');
  if (loopKonto.wert !== null && (typeof loopKonto.waehrung !== 'string' || !loopKonto.waehrung)) {
    throw new Error('loop.konto.waehrung fehlt beim Kontostand');
  }
  if (loopKonto.waehrung !== null && typeof loopKonto.waehrung !== 'string') {
    throw new Error('loop.konto.waehrung ist weder Text noch null');
  }
  if (loopKonto.konto_id !== null && !Number.isInteger(loopKonto.konto_id)) {
    throw new Error('loop.konto.konto_id ist weder ganze Zahl noch null');
  }
  if (loopKonto.server !== null && typeof loopKonto.server !== 'string') {
    throw new Error('loop.konto.server ist weder Text noch null');
  }
  if (loopKonto.zeit !== null && typeof loopKonto.zeit !== 'string') {
    throw new Error('loop.konto.zeit ist weder Text noch null');
  }
  const loopVerlauf = liste(loop.verlauf, 'loop.verlauf');
  loopVerlauf.forEach((punkt, i) => {
    if (!Array.isArray(punkt) || punkt.length !== 2 || typeof punkt[0] !== 'string'
        || typeof punkt[1] !== 'number' || !Number.isFinite(punkt[1])) {
      throw new Error(`loop.verlauf[${i}] ist kein [Zeit, Wert]-Paar`);
    }
  });
  const loopZeitraum = objekt(loop.zeitraum, 'loop.zeitraum');
  zahlOderNull(loopZeitraum.betrag, 'loop.zeitraum.betrag');
  zahlOderNull(loopZeitraum.pct, 'loop.zeitraum.pct');
  zahlOderNull(loopZeitraum.start, 'loop.zeitraum.start');
  if (loop.geschlossene_trades === 0 && loopVerlauf.length) {
    throw new Error('loop.verlauf muss ohne geschlossene Demo-Trades leer sein');
  }
  const gewichte = liste(loop.gewichte, 'loop.gewichte');
  gewichte.forEach((eintrag, i) => {
    const g = objekt(eintrag, `loop.gewichte[${i}]`);
    if (typeof g.strategie !== 'string') {
      throw new Error(`loop.gewichte[${i}].strategie ist kein Text`);
    }
    if (typeof g.gewicht !== 'number' || !Number.isFinite(g.gewicht)
        || typeof g.prozent !== 'number' || !Number.isFinite(g.prozent)) {
      throw new Error(`loop.gewichte[${i}] hat kein endliches Zahlen-Gewicht`);
    }
    if (!Number.isInteger(g.trades)) {
      throw new Error(`loop.gewichte[${i}].trades ist keine ganze Zahl`);
    }
  });
  if (loop.berechnet_at !== null && typeof loop.berechnet_at !== 'string') {
    throw new Error('loop.berechnet_at ist weder Text noch null');
  }
  if (loop.geschlossene_trades !== null && !Number.isInteger(loop.geschlossene_trades)) {
    throw new Error('loop.geschlossene_trades ist weder ganze Zahl noch null');
  }
  const fortschritt = objekt(loop.fortschritt, 'loop.fortschritt');
  if (!Number.isInteger(fortschritt.strategien) || !Number.isInteger(fortschritt.mit_gewicht)) {
    throw new Error('loop.fortschritt.strategien oder mit_gewicht ist keine ganze Zahl');
  }
  zahlOderNull(fortschritt.prozent, 'loop.fortschritt.prozent');

  const paper = objekt(d.paper, 'paper');
  const papierPositionen = liste(paper.positionen, 'paper.positionen');
  if (paper.letzter_tick !== null && typeof paper.letzter_tick !== 'string') {
    throw new Error('paper.letzter_tick ist weder Text noch null');
  }
  // Ein Lauf ohne Paper-Tick hat noch kein Konto; dann ist null erlaubt.
  if (paper.konto === null && paper.letzter_tick !== null) {
    throw new Error('paper.konto fehlt, obwohl ein Paper-Tick gespeichert ist');
  }
  if (paper.konto !== null) objekt(paper.konto, 'paper.konto');

  const spider = objekt(d.spider, 'spider');
  const artikel = liste(spider.artikel, 'spider.artikel');
  if (typeof spider.quellen !== 'number') {
    throw new Error('spider.quellen ist keine Zahl');
  }

  return {
    schema: d.schema,
    modus: d.modus,
    positionen: positionen.length,
    papierPositionen: papierPositionen.length,
    artikel: artikel.length,
  };
}

function argumente(argv) {
  const opts = { url: '' };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--url') {
      const wert = argv[i + 1];
      if (wert === undefined || wert === '' || wert.startsWith('--')) {
        throw new Error('--url braucht eine URL');
      }
      opts.url = wert;
      i++;
    } else if (arg === '--hilfe' || arg === '-h') {
      console.log('Aufruf: node scripts/report-api-pruefung.mjs --url URL');
      process.exit(0);
    } else {
      throw new Error(`Unbekannte Option: ${arg}`);
    }
  }
  if (!opts.url) throw new Error('--url fehlt');
  return opts;
}

async function ladeBericht(url) {
  const basis = String(url).replace(/\/$/, '');
  let antwort;
  try {
    antwort = await fetch(`${basis}/api/report`, { cache: 'no-store' });
  } catch (fehler) {
    throw new Error(`Bericht-Abruf ${basis} fehlgeschlagen: ${fehler.message}`);
  }
  if (!antwort.ok) {
    throw new Error(`Bericht-Abruf ${basis}/api/report lieferte HTTP ${antwort.status}`);
  }
  try {
    return await antwort.json();
  } catch (fehler) {
    throw new Error(`Bericht-Antwort von ${basis} ist kein JSON: ${fehler.message}`);
  }
}

async function main() {
  const opt = argumente(process.argv.slice(2));
  const befund = reportBefund(await ladeBericht(opt.url));
  console.log(
    `Report-API OK: Schema ${befund.schema}, Modus ${befund.modus}, ` +
    `${befund.positionen} Positionen, ${befund.papierPositionen} Papier-Positionen, ` +
    `${befund.artikel} Artikel`
  );
}

if (resolve(process.argv[1] || '') === fileURLToPath(import.meta.url)) {
  try {
    await main();
  } catch (fehler) {
    console.error(fehler instanceof Error ? fehler.message : fehler);
    process.exit(1);
  }
}
