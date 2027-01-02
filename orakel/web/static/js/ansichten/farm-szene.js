/* Prop Farm: echte Pixel-Art auf 320x180, hart hochskaliert.
   Ruhige Bewegung nur auf dem Canvas; bei prefers-reduced-motion ein Standbild. */
import {
  F, r, p, ell, linie, poly, kuh, schaf, huhn, katze, traktor,
  heuballen, kuerbis, laterne, vogelscheuche,
} from './farm-pixel.js?v=197';

export const FARM_BREITE = 320;
export const FARM_HOEHE = 180;

let timer = null;
let start = 0;
let mq = null;
let mqHandler = null;

const STERNE = [
  [12, 8, 0.2, 0], [30, 20, 1.4, 1], [48, 6, 2.2, 0], [64, 16, 0.7, 1], [78, 28, 1.9, 0],
  [92, 9, 0.4, 0], [110, 22, 2.6, 0], [126, 5, 1.1, 1], [138, 38, 0.9, 0], [184, 10, 2.0, 0],
  [198, 30, 1.6, 1], [214, 14, 0.3, 0], [230, 40, 2.4, 0], [246, 8, 1.2, 0], [262, 24, 0.6, 1],
  [276, 6, 1.7, 0], [290, 34, 2.8, 0], [304, 12, 0.5, 0], [314, 28, 1.5, 1], [72, 44, 2.1, 0],
  [170, 44, 0.8, 0], [22, 38, 2.9, 0], [198, 52, 1.3, 0], [116, 52, 0.2, 0], [286, 50, 1.0, 1],
];
const GLITZER = [
  [64, 124, 0.1], [80, 132, 1.4], [96, 126, 2.3], [110, 136, 0.7], [58, 136, 1.9],
  [88, 142, 2.8], [122, 129, 1.1], [74, 118, 2.0], [102, 118, 0.4], [116, 121, 2.5],
];
const GLUEHWUERMER = [[44, 112, 0.2], [152, 102, 1.8], [238, 92, 3.1], [300, 136, 4.4]];
const PFAD = [[92, 108], [118, 114], [142, 123], [166, 131], [196, 136], [228, 143], [262, 150], [292, 155], [322, 160]];

function h32(n) {
  let h = Math.imul((n | 0) + 0x9e3779b9, 0x85ebca6b);
  h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function pfadY(x) {
  if (x <= PFAD[0][0]) return PFAD[0][1];
  for (let i = 0; i + 1 < PFAD.length; i++) {
    const [x0, y0] = PFAD[i], [x1, y1] = PFAD[i + 1];
    if (x <= x1) {
      const u = (x - x0) / (x1 - x0);
      const s = u * u * (3 - 2 * u);
      return y0 + (y1 - y0) * s;
    }
  }
  return PFAD[PFAD.length - 1][1];
}

function pfadBreite(x) {
  const u = Math.max(0, Math.min(1, (x - 92) / 230));
  return 5 + u * 4;
}

/* ---------- Himmel ---------- */
function himmel(ctx, t, still) {
  r(ctx, 0, 0, 320, 14, F.sky0); r(ctx, 0, 14, 320, 14, F.sky1);
  r(ctx, 0, 28, 320, 14, F.sky2); r(ctx, 0, 42, 320, 14, F.sky3); r(ctx, 0, 56, 320, 22, F.sky4);
  for (let x = 0; x < 320; x += 4) { p(ctx, x, 13, F.sky1); p(ctx, x + 2, 27, F.sky2); p(ctx, x, 41, F.sky3); }
  // Sterne: feste helle Punkte, wenige langsam funkelnd
  for (const [x, y, ph, art] of STERNE) {
    const w = still ? 1 : 0.55 + 0.45 * Math.sin(t * 0.5 + ph);
    if (art === 1) {
      const c = ph > 2 ? F.mint : F.star;
      p(ctx, x, y, c, 0.45 + 0.55 * w);
      if (w > 0.72) { p(ctx, x - 1, y, c, 0.55); p(ctx, x + 1, y, c, 0.55); p(ctx, x, y - 1, c, 0.55); p(ctx, x, y + 1, c, 0.55); }
    } else {
      p(ctx, x, y, F.star, 0.35 + 0.6 * w);
      if (x % 3 === 0) p(ctx, x + 1, y, F.starDim, 0.5);
    }
  }
  // Mond mit Kratern und hartem Schein
  ell(ctx, 158, 23, 15, 15, F.magentaHi, 0.05);
  ell(ctx, 158, 23, 11, 11, F.moonSh, 0.16);
  ell(ctx, 158, 23, 9, 9, F.moon);
  ell(ctx, 160, 25, 5, 5, F.moonSh);
  ell(ctx, 157, 21, 6, 6, F.moon);
  r(ctx, 152, 20, 2, 2, F.crater); r(ctx, 156, 26, 2, 2, F.crater); p(ctx, 161, 19, F.crater);
  p(ctx, 154, 27, F.moonSh); p(ctx, 155, 18, F.creamHi);
  // Ziehende Wolken
  const wolken = [[20, 12, 44, 0.9], [188, 24, 54, 1.25], [94, 38, 34, 0.55]];
  for (const [bx, by, bw, sp] of wolken) {
    const x = still ? bx : ((bx + t * sp + 70) % 400) - 70;
    wolke(ctx, Math.round(x), by, bw);
  }
}

function wolke(ctx, x, y, w) {
  const h = Math.round(w * 0.22);
  r(ctx, x + 4, y + h, w - 8, 1, F.cloudLo);
  r(ctx, x + 2, y + 4, w - 4, Math.max(2, h - 3), F.cloud);
  r(ctx, x + 8, y, w * 0.28, 4, F.cloud);
  r(ctx, x + Math.round(w * 0.38), y - 3, w * 0.3, 6, F.cloud);
  r(ctx, x + Math.round(w * 0.68), y + 1, w * 0.22, 4, F.cloud);
  r(ctx, x + 9, y, Math.round(w * 0.2), 1, F.cloudHi);
  r(ctx, x + Math.round(w * 0.4), y - 3, Math.round(w * 0.2), 1, F.cloudHi);
  r(ctx, x + Math.round(w * 0.7), y + 1, Math.round(w * 0.14), 1, F.cloudHi);
  r(ctx, x + 6, y + h, w - 14, 1, F.cloudLo, 0.7);
}

/* ---------- Hügel und Hintergrund ---------- */
function huegel(ctx) {
  for (let x = 0; x < 320; x++) {
    const y = Math.round(56 + 7 * Math.sin(x * 0.026) + 4 * Math.sin(x * 0.061 + 1.3));
    r(ctx, x, y, 1, 96 - y, F.hillFar);
    r(ctx, x, y, 1, 2, F.hillFarHi);
    r(ctx, x, y + 12 + (x % 7 === 0 ? 1 : 0), 1, 96 - y, F.hillFarLo);
  }
  for (let x = 0; x < 320; x++) {
    const y = Math.round(70 + 6 * Math.sin(x * 0.032 + 2.1) + 3 * Math.sin(x * 0.08));
    r(ctx, x, y, 1, 102 - y, F.hillNear);
    r(ctx, x, y, 1, 1, F.hillFarHi, 0.45);
    if (x % 5 === 0) p(ctx, x, y + 5 + (x % 3), F.hillNearLo);
    r(ctx, x, y + 14, 1, 102 - y, F.hillNearLo);
  }
  // Hinteres Feldband mit Reihen
  r(ctx, 0, 84, 320, 18, F.fieldBack);
  for (let y = 87; y < 100; y += 4) {
    for (let x = ((y / 4) | 0) % 2 * 3; x < 320; x += 7) {
      r(ctx, x, y, 3, 1, F.fieldRow);
      p(ctx, x + 4, y - 1, F.fieldHi);
    }
  }
  // Ferne Baumreihe
  for (let i = 0; i < 11; i++) {
    const x = 12 + i * 30 + Math.round(h32(i) * 8);
    const rr = 5 + Math.round(h32(i + 20) * 3);
    ell(ctx, x, 84 - Math.round(rr * 0.4), rr, rr, F.hillNearLo);
    ell(ctx, x - 1, 84 - Math.round(rr * 0.6), rr - 2, rr - 2, F.wood);
    p(ctx, x - 2, 80, F.magentaLo);
  }
}

function nebel(ctx, t, still, y, alpha, tempo, seed) {
  for (let i = 0; i < 34; i++) {
    const basis = h32(i + seed) * 380;
    const x = still ? (basis % 320) - 20 : ((basis + t * tempo + 40) % 380) - 30;
    const yy = y + Math.round(h32(i + seed + 90) * 5);
    const ww = 6 + Math.round(h32(i + seed + 40) * 16);
    r(ctx, Math.round(x), yy, ww, 1, F.moonSh, alpha * (0.6 + 0.4 * h32(i + 7)));
    r(ctx, Math.round(x + 4), yy + 1, Math.max(2, ww - 6), 1, F.moonSh, alpha * 0.5);
  }
}

function baum(ctx, cx, basis, rad, variante = 0) {
  const stammH = Math.round(rad * 0.7);
  r(ctx, cx - 2, basis - stammH, 5, stammH + 6, F.outline);
  r(ctx, cx - 1, basis - stammH, 2, stammH + 6, F.wood);
  r(ctx, cx + 1, basis - stammH + 2, 1, stammH + 2, F.woodHi);
  const cy = basis - stammH - Math.round(rad * 0.35);
  const dunkel = variante ? F.wood : F.barnLo;
  ell(ctx, cx - Math.round(rad * 0.38), cy + 2, Math.round(rad * 0.7), Math.round(rad * 0.62), F.outline);
  ell(ctx, cx + Math.round(rad * 0.42), cy + 2, Math.round(rad * 0.65), Math.round(rad * 0.6), F.outline);
  ell(ctx, cx, cy - 1, Math.round(rad * 0.78), Math.round(rad * 0.68), F.outline);
  ell(ctx, cx - Math.round(rad * 0.34), cy + 2, Math.round(rad * 0.62), Math.round(rad * 0.54), dunkel);
  ell(ctx, cx + Math.round(rad * 0.38), cy + 2, Math.round(rad * 0.58), Math.round(rad * 0.52), F.wood);
  ell(ctx, cx, cy - 2, Math.round(rad * 0.66), Math.round(rad * 0.56), F.barnLo);
  ell(ctx, cx - Math.round(rad * 0.2), cy - Math.round(rad * 0.3), Math.round(rad * 0.42), Math.round(rad * 0.32), F.roofHi);
  ell(ctx, cx + Math.round(rad * 0.34), cy - Math.round(rad * 0.12), Math.round(rad * 0.28), Math.round(rad * 0.2), F.magentaLo);
  for (let i = 0; i < Math.round(rad * 0.9); i++) {
    const a = h32(i + cx * 3) * Math.PI * 2, d = h32(i + cx * 5 + 9) * rad * 0.66;
    const x = Math.round(cx + Math.cos(a) * d), y = Math.round(cy - 2 + Math.sin(a) * d * 0.8);
    p(ctx, x, y, i % 4 === 0 ? F.magentaLo : i % 5 === 0 ? F.mintLo : F.woodHi);
  }
}

/* ---------- Boden, Teich, Weg, Felder ---------- */
function boden(ctx) {
  r(ctx, 0, 86, 320, 94, F.ground);
  for (let i = 0; i < 190; i++) {
    const x = Math.floor(h32(i + 300) * 320), y = 92 + Math.floor(h32(i + 500) * 88);
    p(ctx, x, y, i % 5 === 0 ? F.ground2 : i % 7 === 0 ? F.grassLo : F.soil);
  }
  ell(ctx, 102, 128, 96, 38, F.grassLo, 0.42);
  ell(ctx, 250, 144, 82, 34, F.ground2, 0.55);
  // Grasbüschel
  for (let i = 0; i < 60; i++) {
    const x = Math.floor(h32(i + 700) * 316), y = 104 + Math.floor(h32(i + 800) * 72);
    if (x > 34 && x < 136 && y > 112 && y < 148) continue;
    const c = i % 3 === 0 ? F.grassHi : i % 3 === 1 ? F.grass : F.grassLo;
    p(ctx, x, y, c); p(ctx, x + 1, y - 1, c); if (i % 4 === 0) p(ctx, x - 1, y - 1, F.mintLo);
  }
}

function teich(ctx) {
  ell(ctx, 86, 131, 52, 18, F.outline);
  ell(ctx, 86, 131, 50, 16, F.grassLo);
  ell(ctx, 84, 130, 48, 15, F.teal1);
  ell(ctx, 84, 131, 43, 12, F.teal2);
  ell(ctx, 80, 129, 30, 8, F.teal3);
  // Wasserbänder
  for (let y = 121; y < 142; y += 3) {
    for (let x = 40; x < 130; x += 5) {
      if (h32(x * 3 + y) > 0.56) {
        const dx = (x - 84) / 47, dy = (y - 130) / 15;
        if (dx * dx + dy * dy < 0.86) p(ctx, x, y, y < 130 ? F.tealHi : F.teal1, 0.7);
      }
    }
  }
  // Uferkante
  for (let x = 36; x < 134; x += 2) {
    const dx = (x - 86) / 51;
    if (Math.abs(dx) < 1) {
      const dy = Math.round(17 * Math.sqrt(1 - dx * dx));
      p(ctx, x, 131 - dy + 2, x % 4 === 0 ? F.grassHi : F.mintLo);
      p(ctx, x, 131 + dy - 1, F.teal0);
    }
  }
  // Schilf und Seerosen
  for (const [rx, ry, hh] of [[134, 138, 13], [138, 140, 16], [130, 141, 11], [38, 137, 9], [42, 139, 12]]) {
    r(ctx, rx, ry - hh, 1, hh, F.mintLo); p(ctx, rx, ry - hh, F.mint);
    r(ctx, rx + 1, ry - hh + 2, 1, 2, F.goldLo);
  }
  ell(ctx, 66, 135, 5, 2, F.teal0); ell(ctx, 64, 134, 3, 1, F.teal3);
  ell(ctx, 112, 139, 4, 2, F.teal0); p(ctx, 111, 138, F.mint);
  ell(ctx, 120, 125, 4, 2, F.teal0); p(ctx, 121, 124, F.tealHi);
}

function teichGlitzer(ctx, t, still) {
  // Mondspiegelung als harte Pixelstriche
  for (let i = 0; i < 7; i++) {
    const y = 122 + i * 2, x = 82 + (i % 2) * 3;
    r(ctx, x, y, 8 - i, 1, i % 2 ? F.moonSh : F.creamHi, 0.25 + 0.4 * (still ? 1 : 0.5 + 0.5 * Math.sin(t * 0.8 - i * 0.7)));
  }
  for (const [x, y, ph] of GLITZER) {
    const w = still ? 1 : 0.5 + 0.5 * Math.sin(t * 1.05 + ph);
    if (w < 0.28) continue;
    const c = w > 0.78 ? F.tealFoam : F.tealHi;
    p(ctx, x, y, c, 0.35 + 0.65 * w);
    if (w > 0.74) { p(ctx, x - 1, y, c, 0.6); p(ctx, x + 1, y, c, 0.6); p(ctx, x, y - 1, c, 0.45); }
  }
  // Zwei Enten als kleine ruhige Pixel-Sprites
  const bob = still ? 0 : Math.round(Math.sin(t * 1.1) * 0.6);
  for (const [dx, dy, flip] of [[60, 128, 1], [104, 132, -1]]) {
    const x = dx + (flip > 0 ? 0 : 1), y = dy + bob;
    r(ctx, x, y, 6, 3, F.outline); r(ctx, x + 1, y - 1, 4, 3, F.creamSh);
    r(ctx, x + 2, y - 2, 3, 2, F.cream); p(ctx, x + (flip > 0 ? 5 : 0), y - 1, F.gold);
    p(ctx, x + (flip > 0 ? 3 : 2), y - 1, F.outline);
    r(ctx, x - 1, y + 2, 8, 1, F.teal0, 0.7);
  }
}

function weg(ctx) {
  for (let x = 90; x < 320; x++) {
    const y = pfadY(x), hb = pfadBreite(x);
    r(ctx, x, Math.round(y - hb), 1, Math.round(hb * 2), F.path);
    p(ctx, x, Math.round(y - hb), F.pathEdge);
    p(ctx, x, Math.round(y + hb), F.pathEdge);
    if (x % 3 === 0) p(ctx, x, Math.round(y - hb) + 1, F.pathLo);
    if (h32(x + 44) > 0.8) p(ctx, x, Math.round(y - hb * 0.4 + h32(x) * hb), F.pathHi);
    if (h32(x + 99) > 0.9) p(ctx, x, Math.round(y + hb * 0.5), F.fenceHi);
  }
}

function zaun(ctx, x0, y0, x1, y1, abstand, hoehe = 9, farbe = F.fence) {
  const n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / abstand));
  for (let i = 0; i <= n; i++) {
    const u = i / n, x = Math.round(x0 + (x1 - x0) * u), y = Math.round(y0 + (y1 - y0) * u);
    r(ctx, x, y - hoehe, 2, hoehe, F.outline);
    r(ctx, x, y - hoehe, 1, hoehe, farbe);
    p(ctx, x, y - hoehe, F.fenceHi);
  }
  for (const [o, c] of [[-Math.round(hoehe * 0.72), farbe], [-Math.round(hoehe * 0.4), F.outline]]) {
    linie(ctx, x0, y0 + o, x1, y1 + o, c);
    linie(ctx, x0, y0 + o - 1, x1, y1 + o - 1, F.fenceHi, 0.5);
  }
}

/* Vier ehrliche Wachstumsstufen im Feld: Saat, Setzling, reif, geerntet.
   Ohne Challenge-Daten bleiben alle vier neutral und mit «–» markiert. */
function wachstumsBeete(ctx, x0, y0) {
  for (let i = 0; i < 4; i++) {
    const x = x0 + i * 15;
    r(ctx, x, y0, 13, 11, F.outline);
    r(ctx, x + 1, y0 + 1, 11, 9, F.soilLo);
    r(ctx, x + 1, y0 + 1, 11, 1, F.soilHi);
    const ix = x + 4, iy = y0 + 2;
    if (i === 0) {
      p(ctx, ix + 2, iy + 2, F.creamSh); p(ctx, ix + 3, iy + 2, F.creamLo); p(ctx, ix + 2, iy + 3, F.creamLo);
    } else if (i === 1) {
      r(ctx, ix + 2, iy + 2, 1, 3, F.teal2); p(ctx, ix + 1, iy + 1, F.teal2); p(ctx, ix + 3, iy + 2, F.teal3); p(ctx, ix + 1, iy + 2, F.teal3);
    } else if (i === 2) {
      r(ctx, ix + 2, iy, 1, 5, F.goldLo); p(ctx, ix + 1, iy, F.gold); p(ctx, ix + 3, iy, F.gold); p(ctx, ix + 1, iy + 2, F.goldLo); p(ctx, ix + 3, iy + 2, F.goldLo);
    } else {
      r(ctx, ix, iy + 1, 5, 4, F.outline); r(ctx, ix + 1, iy + 2, 3, 2, F.magentaLo); p(ctx, ix + 2, iy + 2, F.creamSh); p(ctx, ix + 1, iy + 1, F.creamLo);
    }
    r(ctx, x + 4, y0 + 8, 5, 1, F.cream);
    p(ctx, x + 2, y0 + 9, F.fenceHi); p(ctx, x + 10, y0 + 9, F.fenceHi);
  }
}

function felder(ctx) {
  // Nordfeld: brach, ohne Challenge; Schild zeigt «–»
  r(ctx, 156, 140, 76, 33, F.outline);
  r(ctx, 158, 142, 72, 29, F.soil);
  for (let y = 145; y < 170; y += 5) {
    r(ctx, 160, y, 68, 3, F.soilHi);
    r(ctx, 160, y + 3, 68, 1, F.soilLo);
    for (let x = 163; x < 226; x += 7) p(ctx, x + (y % 3), y + 1, F.fieldHi);
    for (let x = 167; x < 224; x += 14) r(ctx, x, y + 1, 2, 2, F.soilLo);
  }
  wachstumsBeete(ctx, 162, 158);
  zaun(ctx, 154, 140, 234, 140, 16, 8);
  zaun(ctx, 154, 140, 154, 172, 11, 8);
  zaun(ctx, 234, 140, 234, 172, 11, 8);
  // Schild mit Strich
  r(ctx, 163, 139, 1, 8, F.outline); r(ctx, 163, 139, 1, 7, F.woodHi);
  r(ctx, 158, 132, 14, 9, F.outline); r(ctx, 159, 133, 12, 7, F.creamSh);
  r(ctx, 162, 136, 5, 1, F.outline); p(ctx, 160, 134, F.creamHi); p(ctx, 169, 138, F.creamHi);

  // Südfeld: große Ackerfläche im Vordergrund, ebenfalls ohne Pflanze
  poly(ctx, [[236, 122], [319, 127], [319, 180], [236, 180]], F.outline);
  poly(ctx, [[239, 126], [318, 131], [318, 179], [239, 179]], F.soil);
  for (let i = 0; i < 7; i++) {
    const yl = 130 + i * 7, yr = 134 + i * 7;
    poly(ctx, [[241, yl], [317, yr], [317, yr + 3], [241, yl + 3]], F.soilHi);
    poly(ctx, [[241, yl + 3], [317, yr + 3], [317, yr + 5], [241, yl + 5]], F.soilLo);
    for (let x = 246; x < 314; x += 9) {
      const yy = Math.round(yl + (x - 241) * (yr - yl) / 76);
      r(ctx, x, yy + 2, 2, 2, F.soilLo);
      r(ctx, x + 1, yy, 2, 1, F.fieldHi);
      if (h32(x + i * 17) > 0.82) p(ctx, x + 1, yy + 1, F.mintLo);
      if (h32(x + i * 31) > 0.86) p(ctx, x + 2, yy + 1, F.fieldHi);
    }
  }
  zaun(ctx, 235, 123, 304, 128, 15, 8);
  wachstumsBeete(ctx, 246, 156);
  // Schild «–» im Feld, frei von der Beschriftung
  r(ctx, 279, 128, 1, 13, F.outline); r(ctx, 279, 128, 1, 12, F.woodHi);
  r(ctx, 272, 124, 14, 9, F.outline); r(ctx, 273, 125, 12, 7, F.creamSh);
  r(ctx, 276, 128, 5, 1, F.outline); p(ctx, 274, 126, F.creamHi); p(ctx, 283, 130, F.creamHi); r(ctx, 273, 131, 12, 1, F.soilLo);
}

/* ---------- Gebäude ---------- */
function scheune(ctx, t, still) {
  // Wand mit senkrechten Holzbrettern und Giebel
  for (let x = 58; x <= 134; x++) {
    const top = Math.round(44 + Math.abs(x - 96) * (32 / 36));
    for (let y = top; y <= 110; y++) {
      let c = F.barn;
      if (x % 4 === 0) c = F.barnLo;
      else if (x % 4 === 1) c = F.barnLo;
      else if (x % 4 === 2) c = F.barn;
      else if (x % 4 === 3) c = F.barn;
      if (x > 126) c = x % 2 ? F.barnLo : F.plank;
      p(ctx, x, y, c);
    }
  }
  for (const x of [58, 62, 70, 78, 114, 122, 130, 134]) r(ctx, x, 78, 1, 33, F.barnOut, 0.5);
  linie(ctx, 58, 78, 58, 110, F.barnOut); linie(ctx, 134, 78, 134, 110, F.outline);
  // Steinfundament
  r(ctx, 57, 107, 78, 4, F.outline); r(ctx, 58, 107, 76, 3, F.fenceLo);
  for (let x = 60; x < 134; x += 6) { p(ctx, x, 108, F.fenceHi); p(ctx, x + 3, 109, F.outline); }
  // Dach mit Schiefertafeln, Ziegelreihen und sichtbarer Traufe
  poly(ctx, [[96, 31], [38, 66], [48, 77], [96, 50]], '#3a265c');
  poly(ctx, [[96, 31], [152, 66], [142, 77], [96, 50]], '#2b1b46');
  for (const f of [0.22, 0.46, 0.7, 0.92]) {
    const ly0 = 31 + 19 * f, ly1 = 77 - 11 * f, lx1 = 48 - 10 * f;
    const ry0 = 31 + 19 * f, ry1 = 66 + 11 * f, rx1 = 152 - 10 * f;
    linie(ctx, 96, ly0, lx1, ly1, f === 0.92 ? F.roofLo : F.roofHi, 0.95);
    linie(ctx, 96, ry0, rx1, ry1, f === 0.46 ? F.roofHi : F.roofLo, 0.95);
    for (let u = 0.1; u < 0.95; u += 0.13) {
      const lx = Math.round(96 + (lx1 - 96) * u), ly = Math.round(ly0 + (ly1 - ly0) * u);
      p(ctx, lx, ly - 1, F.fence); p(ctx, lx, ly, F.roofLo);
      const rx = Math.round(96 + (rx1 - 96) * u), ry = Math.round(ry0 + (ry1 - ry0) * u);
      p(ctx, rx, ry - 1, F.roofHi); p(ctx, rx, ry, F.roofLo);
    }
  }
  linie(ctx, 96, 31, 38, 66, F.fenceHi); linie(ctx, 96, 32, 152, 66, F.fence);
  linie(ctx, 39, 66, 49, 77, F.magenta); linie(ctx, 39, 67, 49, 78, F.magentaLo);
  linie(ctx, 49, 78, 96, 51, F.magentaLo); linie(ctx, 48, 77, 96, 50, F.magenta);
  linie(ctx, 152, 66, 142, 77, F.magentaLo); linie(ctx, 152, 67, 142, 78, F.barnLo);
  r(ctx, 52, 75, 36, 1, F.barnOut); r(ctx, 106, 75, 36, 1, F.barnOut);
  for (let k = 0; k < 8; k++) { r(ctx, 47 + k * 6, 74 - Math.round(k * 2.8), 2, 1, F.magenta); }
  // Schornstein
  r(ctx, 111, 43, 10, 18, F.outline); r(ctx, 112, 45, 8, 16, F.barnLo);
  r(ctx, 112, 48, 8, 1, F.barnOut); r(ctx, 112, 54, 8, 1, F.barnOut);
  r(ctx, 113, 46, 2, 2, F.barn); r(ctx, 117, 51, 2, 2, F.barn);
  r(ctx, 110, 42, 12, 3, F.outline); r(ctx, 111, 42, 10, 2, F.fenceHi); r(ctx, 112, 41, 8, 1, F.fence);
  // Heubodenfenster mit warmem Licht
  r(ctx, 88, 53, 16, 15, F.outline); r(ctx, 90, 55, 12, 11, F.barnOut);
  r(ctx, 91, 56, 10, 9, F.goldHi); r(ctx, 95, 56, 2, 9, F.outline); r(ctx, 91, 60, 10, 1, F.outline);
  r(ctx, 83, 52, 26, 17, F.goldHi, 0.07);
  // Fenster links und rechts
  for (const [wx, wy, ww, wh] of [[64, 84, 12, 12], [116, 82, 11, 11]]) {
    r(ctx, wx, wy, ww, wh, F.outline); r(ctx, wx + 2, wy + 2, ww - 4, wh - 4, F.goldHi);
    r(ctx, wx + Math.floor(ww / 2), wy + 2, 1, wh - 4, F.outline);
    r(ctx, wx + 2, wy + Math.floor(wh / 2), ww - 4, 1, F.outline);
    r(ctx, wx - 2, wy, 2, wh, F.barnLo); r(ctx, wx + ww, wy, 2, wh, F.barnLo);
    r(ctx, wx - 4, wy - 2, ww + 8, wh + 4, F.goldHi, 0.08);
    p(ctx, wx + 3, wy + 3, F.creamHi);
  }
  // Große Scheunentür mit Z-Brettern und Beschlägen
  r(ctx, 82, 84, 28, 27, F.outline); r(ctx, 84, 86, 24, 24, F.woodEdge);
  r(ctx, 86, 87, 20, 22, F.wood);
  for (const x of [86, 90, 94, 100, 104]) r(ctx, x, 87, 1, 22, F.barnOut);
  r(ctx, 87, 88, 2, 20, F.plank); r(ctx, 96, 88, 2, 20, F.plank); r(ctx, 103, 88, 2, 20, F.plank);
  linie(ctx, 86, 88, 105, 108, F.woodHi); linie(ctx, 105, 88, 86, 108, F.woodHi);
  r(ctx, 95, 86, 2, 24, F.outline);
  p(ctx, 92, 98, F.mint); p(ctx, 100, 98, F.mint); p(ctx, 91, 102, F.gold); p(ctx, 101, 102, F.gold);
  // Laternen neben der Tür
  laterne(ctx, 79, 109, 0.75); laterne(ctx, 113, 109, 0.75);
  // Lichtschein an der Tür
  r(ctx, 84, 108, 24, 3, F.goldHi, 0.12);
}

function silo(ctx) {
  r(ctx, 240, 33, 42, 79, F.outline);
  r(ctx, 242, 36, 38, 74, F.silo);
  r(ctx, 246, 36, 6, 74, F.siloHi, 0.5);
  r(ctx, 272, 36, 8, 74, F.siloLo);
  for (let y = 46; y < 110; y += 12) {
    r(ctx, 242, y, 38, 2, F.siloBand);
    r(ctx, 242, y + 2, 38, 1, F.siloHi, 0.35);
  }
  for (const x of [255, 266, 274]) r(ctx, x, 36, 1, 74, F.siloBand, 0.6);
  // Lukenfenster
  r(ctx, 255, 56, 8, 11, F.outline); r(ctx, 257, 58, 4, 7, F.goldHi);
  r(ctx, 258, 58, 1, 7, F.outline); r(ctx, 257, 61, 4, 1, F.outline);
  r(ctx, 252, 53, 14, 17, F.goldHi, 0.07);
  // Bodenluke
  r(ctx, 250, 90, 20, 20, F.outline); r(ctx, 252, 92, 16, 17, F.woodEdge);
  r(ctx, 253, 93, 14, 2, F.magentaLo); r(ctx, 253, 97, 1, 11, F.plank); r(ctx, 258, 95, 1, 13, F.plank); r(ctx, 264, 95, 1, 13, F.plank);
  p(ctx, 262, 101, F.mint); p(ctx, 262, 102, F.mint);
  // Kuppeldach
  for (let y = 18; y <= 35; y++) {
    const u = (y - 18) / 17;
    const span = Math.round(21 * Math.sqrt(Math.max(0, 1 - Math.pow(1 - u, 2))));
    r(ctx, 261 - span, y, span * 2 + 1, 1, F.outline);
    r(ctx, 261 - span + 1, y, Math.max(0, span * 2 - 1), 1, F.roof);
    if (span > 5) {
      r(ctx, 261 - span + 2, y, Math.max(2, Math.round(span * 0.55)), 1, F.roofHi, 0.65);
      r(ctx, 261 + Math.round(span * 0.35), y, Math.max(1, Math.round(span * 0.5)), 1, F.roofLo);
    }
  }
  for (const x of [255, 261, 267]) r(ctx, x, 22, 1, 13, F.siloBand, 0.55);
  r(ctx, 240, 34, 42, 3, F.outline); r(ctx, 241, 34, 40, 1, F.magenta); r(ctx, 241, 35, 40, 1, F.magentaLo);
  r(ctx, 259, 16, 4, 4, F.outline); r(ctx, 260, 17, 2, 2, F.mint); p(ctx, 260, 15, F.mintHi);
  // Leiter
  r(ctx, 282, 31, 1, 79, F.fenceHi); r(ctx, 286, 31, 1, 79, F.woodHi);
  for (let y = 34; y < 110; y += 4) r(ctx, 282, y, 5, 1, F.fence);
  r(ctx, 281, 31, 7, 1, F.outline);
}

function huehnerstall(ctx) {
  r(ctx, 146, 96, 24, 15, F.outline);
  r(ctx, 148, 98, 20, 12, F.barnLo);
  for (const x of [150, 154, 158, 162, 166]) r(ctx, x, 98, 1, 12, F.barnOut, 0.6);
  poly(ctx, [[145, 98], [158, 87], [171, 98], [168, 101], [158, 91], [148, 101]], F.roof);
  poly(ctx, [[158, 87], [171, 98], [168, 101], [158, 91]], F.roofLo);
  linie(ctx, 158, 87, 145, 98, F.roofHi); linie(ctx, 145, 98, 148, 101, F.magenta);
  r(ctx, 157, 87, 2, 2, F.mint);
  r(ctx, 154, 101, 8, 9, F.outline); r(ctx, 155, 102, 6, 8, F.goldHi);
  r(ctx, 155, 102, 6, 1, F.outline); r(ctx, 158, 103, 1, 7, F.outline);
  r(ctx, 156, 110, 5, 4, F.outline); r(ctx, 157, 110, 3, 4, F.woodHi);
  r(ctx, 149, 102, 3, 3, F.outline); r(ctx, 150, 103, 1, 1, F.goldHi);
  r(ctx, 165, 110, 3, 2, F.gold);
  r(ctx, 151, 109, 16, 2, F.goldHi, 0.1);
}

/* ---------- Tiefe, Licht, Leben ---------- */
function lichterkette(ctx, a, b, t, still, idx) {
  const [ax, ay] = a, [bx, by] = b;
  const n = Math.max(4, Math.round(Math.hypot(bx - ax, by - ay) / 8));
  for (let i = 0; i <= 40; i++) {
    const u = i / 40;
    const x = ax + (bx - ax) * u, y = ay + (by - ay) * u + Math.sin(u * Math.PI) * 8;
    p(ctx, x, y, F.woodEdge);
  }
  for (let i = 1; i < n; i++) {
    const u = i / n;
    const x = Math.round(ax + (bx - ax) * u), y = Math.round(ay + (by - ay) * u + Math.sin(u * Math.PI) * 8);
    const w = still ? 0.85 : 0.5 + 0.5 * Math.sin(t * 0.65 + i * 0.85 + idx * 1.7);
    const c = i % 4 === 0 ? F.goldHi : F.mintHi;
    r(ctx, x - 2, y, 5, 5, F.mint, 0.08 + 0.16 * w);
    r(ctx, x, y + 1, 2, 2, c, 0.45 + 0.55 * w);
    p(ctx, x, y, F.outline); p(ctx, x + 1, y, F.outline);
    if (w > 0.62) p(ctx, x + 1, y + 2, F.mint, 0.85);
  }
}

function rauch(ctx, t, still) {
  for (let i = 0; i < 6; i++) {
    const age = still ? (0.08 + i * 0.15) : ((t * 0.075 + i / 6) % 1);
    const x = 116 + age * 17 + Math.sin(age * 7 + i) * 2.5;
    const y = 40 - age * 27;
    const gr = 2 + Math.round(age * 4);
    const alpha = (still ? 0.42 : 0.5 * (1 - age)) + 0.08;
    ell(ctx, Math.round(x), Math.round(y), gr, gr - 1, F.creamSh, alpha);
    ell(ctx, Math.round(x - 1), Math.round(y - 1), Math.max(1, gr - 2), Math.max(1, gr - 2), F.cloudHi, alpha * 0.8);
  }
}

function gluehwurm(ctx, x, y) {
  r(ctx, x - 2, y - 2, 5, 5, F.mint, 0.05);
  r(ctx, x - 1, y - 1, 3, 3, F.mint, 0.12);
  p(ctx, x, y, F.mintHi, 0.95);
}

function tiere(ctx, t, still) {
  // Ruhige Kühe und Schafe
  kuh(ctx, 174, 114, false);
  kuh(ctx, 204, 127, true);
  kuh(ctx, 132, 174, false);
  kuh(ctx, 286, 120, true);
  schaf(ctx, 40, 113, false);
  schaf(ctx, 262, 121, true);
  schaf(ctx, 58, 178, true);
  // Kater auf dem Zaun, Schweif schwingt langsam
  katze(ctx, 31, 102, still ? 0.6 : t * 0.9);
  // Hühner; eines hüpft ruhig
  const phase = still ? 0.35 : (t * 0.7) % 4.2;
  const hupf = !still && phase < 0.75 ? Math.round(Math.sin((phase / 0.75) * Math.PI) * 4) : 0;
  huhn(ctx, 173, 114, { schritt: false });
  huhn(ctx, 182, 115, { schritt: hupf > 0 });
  huhn(ctx, 44, 160, { schritt: false });
  huhn(ctx, 116, 175 - hupf, { fluegel: hupf > 1, schritt: hupf > 0 });
  huhn(ctx, 228, 124, { schritt: false });
  // Vogelscheuche im Nordfeld
  vogelscheuche(ctx, 224, 142);
  // Heuballen
  heuballen(ctx, 137, 111, 14, 9);
  heuballen(ctx, 142, 112, 11, 7);
  heuballen(ctx, 294, 121, 13, 8);
  heuballen(ctx, 8, 179, 16, 10);
  // Kürbisse im Vordergrund und am Hof
  kuerbis(ctx, 20, 178, true);
  kuerbis(ctx, 32, 180, false);
  kuerbis(ctx, 42, 176, true);
  kuerbis(ctx, 176, 121, false);
  kuerbis(ctx, 234, 124, true);
  // Laternen am Weg
  for (const x of [128, 158, 236, 270, 302]) {
    const gl = still ? 0.8 : 0.55 + 0.35 * Math.sin(t * 0.8 + x * 0.07);
    const basis = Math.round(pfadY(x) + pfadBreite(x) + 3);
    laterne(ctx, x, basis, gl);
  }
}

function vordergrund(ctx, t, still) {
  // Großer Rahmenbaum links
  baum(ctx, 8, 150, 22, 0);
  r(ctx, 2, 144, 10, 36, F.outline); r(ctx, 4, 144, 4, 36, F.wood); r(ctx, 7, 146, 2, 32, F.woodHi);
  r(ctx, 0, 164, 6, 16, F.woodEdge); r(ctx, 12, 170, 6, 10, F.woodEdge);
  ell(ctx, 10, 172, 18, 11, F.outline);
  ell(ctx, 9, 172, 15, 8, F.barnLo);
  ell(ctx, 5, 168, 7, 4, F.roofHi);
  ell(ctx, 16, 174, 6, 3, F.wood);
  for (let i = 0; i < 20; i++) {
    const x = Math.round(h32(i + 60) * 28), y = 164 + Math.round(h32(i + 90) * 15);
    p(ctx, x, y, i % 4 ? F.woodHi : F.magentaLo);
  }
  // Hohes Gras und Blumen am unteren Rand
  for (let x = 0; x < 320; x += 2) {
    if (x > 156 && x < 236) continue;
    const hh = 2 + Math.floor(h32(x + 37) * 7);
    const sway = still ? 0 : Math.round(Math.sin(t * 1.1 + x * 0.12));
    r(ctx, x, 180 - hh, 1, hh, x % 6 === 0 ? F.grassHi : x % 3 === 0 ? F.grass : F.grassLo);
    if (x % 9 === 0) p(ctx, x + sway, 179 - hh, x % 18 === 0 ? F.mint : F.magentaLo);
    if (x % 23 === 0) { p(ctx, x, 178 - hh, F.cream); p(ctx, x + 1, 179 - hh, F.creamSh); }
  }
  // Ein paar Blüten und Steine am Wegrand
  for (const [x, y, c] of [[22, 158, F.mint], [64, 156, F.cream], [144, 170, F.mint], [236, 174, F.magentaHi], [310, 142, F.cream]]) {
    p(ctx, x, y, c); p(ctx, x + 1, y + 1, F.grassHi); p(ctx, x - 1, y + 1, F.grassLo);
  }
  ell(ctx, 114, 179, 6, 2, F.outline); ell(ctx, 113, 178, 4, 1, F.fence); p(ctx, 112, 178, F.fenceHi);
  ell(ctx, 222, 176, 5, 2, F.outline); ell(ctx, 221, 175, 3, 1, F.fence);
}

function traktorFahrt(ctx, t, still) {
  if (still) {
    const x = 186, y = Math.round(pfadY(x)) + 5;
    r(ctx, x - 1, y - 1, 31, 3, F.outline, 0.5);
    traktor(ctx, x, y);
    return;
  }
  // Genau eine Fahrt über den Weg: danach bleibt der Traktor weg.
  if (t >= 25) return;
  const x = 92 + (t / 25) * 240;
  if (x > 335) return;
  const y = Math.round(pfadY(x)) + 5;
  r(ctx, Math.round(x), y - 1, 32, 2, F.outline, 0.45);
  traktor(ctx, Math.round(x), y);
}

/* ---------- Gesamtbild ---------- */
function zeichne(ctx, t, still) {
  ctx.globalAlpha = 1;
  ctx.imageSmoothingEnabled = false;
  r(ctx, 0, 0, 320, 180, F.sky0);
  himmel(ctx, t, still);
  huegel(ctx);
  nebel(ctx, t, still, 85, 0.13, 1.6, 11);
  // Mittlere Bäume hinter der Farm
  baum(ctx, 154, 101, 13, 0);
  baum(ctx, 178, 102, 10, 1);
  baum(ctx, 300, 103, 14, 0);
  baum(ctx, 218, 99, 8, 1);
  boden(ctx);
  // Hinterer Hofzaun, dahinter der Kater
  zaun(ctx, 14, 109, 176, 109, 18, 9);
  teich(ctx);
  weg(ctx);
  felder(ctx);
  silo(ctx);
  huehnerstall(ctx);
  scheune(ctx, t, still);
  // Lichterketten zwischen Scheune, Silo und Baum
  lichterkette(ctx, [146, 68], [241, 54], t, still, 1);
  lichterkette(ctx, [171, 52], [281, 58], t, still, 2);
  lichterkette(ctx, [70, 52], [102, 52], t, still, 3);
  lichterkette(ctx, [287, 58], [319, 76], t, still, 4);
  nebel(ctx, t, still, 137, 0.055, 0.9, 53);
  rauch(ctx, t, still);
  tiere(ctx, t, still);
  teichGlitzer(ctx, t, still);
  // Glühwürmchen treiben langsam
  for (const [gx, gy, ph] of GLUEHWUERMER) {
    const x = still ? gx : gx + Math.sin(t * 0.45 + ph) * 5;
    const y = still ? gy : gy + Math.cos(t * 0.6 + ph * 2) * 2;
    gluehwurm(ctx, Math.round(x), Math.round(y));
  }
  traktorFahrt(ctx, t, still);
  vordergrund(ctx, t, still);
  // Harter Pixel-Rahmen gegen das Weichzeichnen
  r(ctx, 0, 0, 320, 1, F.outline); r(ctx, 0, 179, 320, 1, F.outline);
  r(ctx, 0, 0, 1, 180, F.outline); r(ctx, 319, 0, 1, 180, F.outline);
}

export function zeichneFarm(canvas, t, still = false) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, FARM_BREITE, FARM_HOEHE);
  zeichne(ctx, t, still);
}

export function stoppeFarmSzene() {
  if (timer) { clearInterval(timer); timer = null; }
}

export function starteFarmSzene(canvas) {
  stoppeFarmSzene();
  if (!canvas) return;
  if (!start) start = performance.now();
  if (!mq && typeof window !== 'undefined' && window.matchMedia) {
    mq = window.matchMedia('(prefers-reduced-motion: reduce)');
  }
  const ruhig = () => !!(mq && mq.matches);
  const mal = () => {
    if (!canvas.isConnected) { stoppeFarmSzene(); return; }
    const view = canvas.closest('#v-farm');
    if (!view || view.hidden || document.hidden) return;
    const still = ruhig();
    const t = still ? 0 : (performance.now() - start) / 1000;
    zeichneFarm(canvas, t, still);
  };
  mal();
  if (!ruhig()) timer = setInterval(mal, 100);
  if (mq && !mqHandler && mq.addEventListener) {
    mqHandler = () => {
      const cv = document.querySelector('#v-farm .farmCanvas');
      if (cv) starteFarmSzene(cv);
    };
    mq.addEventListener('change', mqHandler);
  }
}
