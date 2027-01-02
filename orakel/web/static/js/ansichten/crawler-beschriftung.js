/* Beschriftungen im Crawler-Netz ohne Überlappung platzieren.

   Reine Funktion ohne DOM: Kandidaten kommen nach Wichtigkeit sortiert herein
   (Auswahl, Startseite, weitergeleitet, zuletzt abgerufen). Jede Beschriftung
   versucht zuerst rechts, links, oben und unten direkt am Knoten Platz zu
   finden, danach in zwei weiteren Ringen (acht Richtungen) mit einer feinen
   Führungslinie. Kollidiert jede Lage mit einer schon gesetzten Beschriftung,
   einem Hindernis-Knoten oder dem Rand, entfällt sie. Lieber weniger Text, dafür
   lesbar. Weggelassene Namen zeigt ein Klick auf den Knoten. */

const ABSTAND = 4, POLSTER_X = 4, HOEHE = 15, RINGE = [30, 58];
const RICHTUNGEN = [0, 180, -45, 45, 135, -135, -90, 90].map(g => g * Math.PI / 180);

function ueberlappt(a, b){
  return a.x < b.x + b.b && b.x < a.x + a.b && a.y < b.y + b.h && b.y < a.y + a.h;
}

/** Bereinigt einen Namen für die Beschriftung, ohne ihn abzuschneiden. */
export function beschriftungName(text){
  return String(text ?? '').replace(/\s+[–-]\s+Wikipedia$/u, '').replace(/\s+/g, ' ').trim();
}

/** Kürzt einen Namen auf höchstens ``max`` Zeichen mit Auslassungszeichen. */
export function kuerzen(text, max = 28){
  const sauber = beschriftungName(text);
  return sauber.length > max ? sauber.slice(0, max - 1).trimEnd() + '…' : sauber;
}

/**
 * kandidaten: [{id, x, y, r, text}] nach Wichtigkeit sortiert.
 * knoten: [{x, y, r}] Hindernis-Punkte (werden nicht überdeckt).
 * messen: text -> Breite in Pixeln.
 * Rückgabe: [{id, text, x, y, b, h, von, linie?}] mit x/y oben links des
 * Kastens; ``linie`` ist der Endpunkt der Führungslinie ab ``von``.
 */
export function platziereBeschriftungen(kandidaten, knoten, messen, breite, hoehe, max = 18){
  const gesetzt = [];
  const punkte = knoten.map(k => ({x: k.x - k.r, y: k.y - k.r, b: 2 * k.r, h: 2 * k.r}));
  for(const k of kandidaten){
    if(gesetzt.length >= max) break;
    if(!k.text) continue;
    const b = messen(k.text) + 2 * POLSTER_X, h = HOEHE;
    const lagen = [
      {x: k.x + k.r + ABSTAND, y: k.y - h / 2},
      {x: k.x - k.r - ABSTAND - b, y: k.y - h / 2},
      {x: k.x - b / 2, y: k.y - k.r - ABSTAND - h},
      {x: k.x - b / 2, y: k.y + k.r + ABSTAND},
    ];
    for(const ring of RINGE){
      for(const w of RICHTUNGEN){
        // Kasten so an den Endpunkt hängen, dass er vom Knoten weg zeigt.
        const ex = k.x + Math.cos(w) * ring, ey = k.y + Math.sin(w) * ring;
        const cos = Math.cos(w);
        const x = cos > 0.3 ? ex : cos < -0.3 ? ex - b : ex - b / 2;
        const sin = Math.sin(w);
        const y = sin > 0.3 ? ey : sin < -0.3 ? ey - h : ey - h / 2;
        lagen.push({x, y, linie: {x: ex, y: ey}});
      }
    }
    for(const lage of lagen){
      const kasten = {...lage, b, h};
      if(kasten.x < 2 || kasten.y < 2 || kasten.x + b > breite - 2 || kasten.y + h > hoehe - 2) continue;
      if(gesetzt.some(g => ueberlappt(kasten, g))) continue;
      const eigener = p => Math.abs(p.x + p.b / 2 - k.x) < 0.01 && Math.abs(p.y + p.h / 2 - k.y) < 0.01;
      if(punkte.some(p => !eigener(p) && ueberlappt(kasten, p))) continue;
      gesetzt.push({id: k.id, text: k.text, von: {x: k.x, y: k.y}, ...kasten});
      break;
    }
  }
  return gesetzt;
}
