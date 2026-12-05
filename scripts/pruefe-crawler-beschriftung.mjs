#!/usr/bin/env node
/**
 * Prüft die Platzierung der Beschriftungen im Crawler-Netz.
 *
 * Reine Logik ohne Browser: Beschriftungen überlappen sich nie, überdecken
 * keine Hindernis-Knoten, bleiben im Bild, die wichtigste kommt zuerst und
 * weiter entfernte Lagen bekommen eine Führungslinie.
 *
 * Aufruf:
 *   node scripts/pruefe-crawler-beschriftung.mjs
 */
import assert from 'node:assert/strict';
import { kuerzen, platziereBeschriftungen } from '../orakel/web/static/js/ansichten/crawler-beschriftung.js';

const messen = (text) => text.length * 6;
const ueberlappt = (a, b) => a.x < b.x + b.b && b.x < a.x + a.b && a.y < b.y + b.h && b.y < a.y + a.h;

assert.equal(kuerzen('Leitzins – Wikipedia'), 'Leitzins');
assert.equal(kuerzen('x'.repeat(40)).length, 28);
assert.ok(kuerzen('x'.repeat(40)).endsWith('…'));
assert.equal(kuerzen(null), '');

// Dichter Haufen: zehn Knoten auf engem Raum, wie beim echten Probelauf.
const knoten = Array.from({length: 10}, (_, i) => ({
  id: `k${i}`, x: 400 + (i % 4) * 9, y: 200 + Math.floor(i / 4) * 9, r: 3.4, text: `Seite Nummer ${i}`,
}));
const gesetzt = platziereBeschriftungen(knoten, knoten, messen, 800, 420, 20);
assert.ok(gesetzt.length >= 8, `zu wenige Beschriftungen: ${gesetzt.length}`);
assert.equal(gesetzt[0].id, 'k0', 'die wichtigste kommt zuerst');
for (const [i, a] of gesetzt.entries()) {
  assert.ok(a.x >= 2 && a.y >= 2 && a.x + a.b <= 798 && a.y + a.h <= 418, 'im Bild');
  for (const b of gesetzt.slice(i + 1)) assert.ok(!ueberlappt(a, b), `${a.id} überlappt ${b.id}`);
  for (const k of knoten) {
    const punkt = {x: k.x - k.r, y: k.y - k.r, b: 2 * k.r, h: 2 * k.r};
    assert.ok(!ueberlappt(a, punkt), `${a.id} verdeckt Knoten ${k.id}`);
  }
}
assert.ok(gesetzt.some(g => g.linie), 'entfernte Lagen haben eine Führungslinie');

// Obergrenze und Rand: am rechten Rand wandert die Beschriftung nach links.
assert.equal(platziereBeschriftungen(knoten, knoten, messen, 800, 420, 3).length, 3);
const amRand = platziereBeschriftungen([{id: 'r', x: 790, y: 100, r: 3, text: 'Am Rand'}], [], messen, 800, 420);
assert.ok(amRand[0].x + amRand[0].b < 790, 'links vom Knoten');

console.log(`Crawler-Beschriftung OK: ${gesetzt.length} von ${knoten.length} im dichten Haufen, keine Überlappung.`);
