#!/usr/bin/env node
/**
 * Prüft, dass die Betriebsansicht die Datenvorwarnung sichtbar macht.
 *
 * Der Lauf braucht keinen Browser und keinen Server: Er setzt ein minimales
 * DOM und eine feste /api/betrieb-Antwort, importiert die echte Ansicht und
 * prüft den gerenderten Hinweisbereich. Die Warnungslogik selbst bleibt
 * unberührt; geprüft wird nur der zusätzliche Vorwarnungs-Block.
 *
 * Aufruf:
 *   node scripts/pruefe-betrieb-vorwarnung.mjs
 */
import assert from 'node:assert/strict';

const elemente = new Map();
for (const id of [
  '#betriebKpis', '#betriebTag', '#betriebJobs', '#betriebRes',
  '#betriebLog', '#betriebHinweise', '#betriebRefresh',
]) {
  elemente.set(id, {id, innerHTML: '', textContent: '', onclick: null});
}

globalThis.document = {querySelector: (auswahl) => elemente.get(auswahl) || null};
globalThis.fetch = async () => ({
  ok: true,
  json: async () => ({
    ok: true,
    takt: {status: 'laeuft', letzter: null, dauer_ms: 0},
    jobs: [],
    ressourcen: {db_mb: 1, freier_speicher_mb: 350,
      limits: {max_db_mb: 512, min_freier_speicher_mb: 256,
               warn_freier_speicher_mb: 320}},
    statistik: {gesamt: 0, fehler: 0, uebersprungen: 0},
    letzte_laeufe: [],
    warnungen: [],
    datenfrische: [{
      symbol: 'EURUSD', zeitrahmen: 'M15', juengste: '2026-12-03T10:00:00Z',
      alter_stunden: 2.5, max_alter_stunden: 4.0, frisch: true,
    }],
    daten_vorwarnung: {
      grenze_stunden: 2.0,
      aktiv: true,
      reihen: [{
        symbol: 'EURUSD', zeitrahmen: 'M15', juengste: '2026-12-03T10:00:00Z',
        alter_stunden: 2.5, max_alter_stunden: 4.0,
      }],
    },
  }),
});

const {ladeBetrieb} = await import('../orakel/web/static/js/ansichten/betrieb.js');

try {
  await ladeBetrieb();
  const hinweise = elemente.get('#betriebHinweise').innerHTML;
  assert.match(hinweise, /vorwarnung/, 'Vorwarnung fehlt im Hinweisbereich');
  assert.match(hinweise, /EURUSD M15/, 'Reihe fehlt in der Vorwarnung');
  assert.match(hinweise, /2[.,]5 h alt/, 'Alter fehlt in der Vorwarnung');
  assert.match(hinweise, /Sperre bei 4 h/, 'Sperre fehlt in der Vorwarnung');
  const ressourcen = elemente.get('#betriebRes').innerHTML;
  assert.match(ressourcen, /Warnung 320 MB/, 'Speicherwarnschwelle fehlt in den Ressourcen');

  globalThis.fetch = async () => ({
    ok: true,
    json: async () => ({
      ok: true, takt: {status: 'aus', letzter: null, dauer_ms: 0}, jobs: [],
      ressourcen: {db_mb: 1, limits: {max_db_mb: 512}},
      statistik: {gesamt: 0, fehler: 0, uebersprungen: 0},
      letzte_laeufe: [], warnungen: [], datenfrische: [],
      daten_vorwarnung: {grenze_stunden: 2.0, aktiv: false, reihen: []},
    }),
  });
  await ladeBetrieb();
  const leer = elemente.get('#betriebHinweise').innerHTML;
  assert.doesNotMatch(leer, /vorwarnung/, 'Leerzustand meldet fälschlich eine Vorwarnung');
  assert.match(leer, /Keine Warnungen/, 'Leerzustand fehlt');

  console.log('OK: Betriebsansicht rendert die Datenvorwarnung und ihren Leerzustand.');
} catch (fehler) {
  console.error(fehler);
  process.exit(1);
}
