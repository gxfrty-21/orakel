/* Prop Farm: Pixel-Pinsel, begrenzte Orakel-Palette und Pixel-Sprites.
   Alle Formen sind harte Rechtecke auf 320x180; keine Glättung, keine Verläufe. */

export const F = {
  sky0:'#070312', sky1:'#0d0620', sky2:'#160a2c', sky3:'#21103d', sky4:'#30174f',
  cloud:'#261643', cloudHi:'#452b6c', cloudLo:'#180d2e',
  star:'#f2e6c8', starDim:'#8a72b8', moon:'#f2e6c8', moonSh:'#c9b6dd', crater:'#b29cc9',
  hillFar:'#6a48a1', hillFarHi:'#8a67c2', hillFarLo:'#4c307e',
  hillNear:'#3a2166', hillNearLo:'#29154f',
  fieldBack:'#291243', fieldRow:'#4a1f60', fieldHi:'#6a3384',
  ground:'#1f1238', ground2:'#291848', grass:'#1a4748', grassHi:'#2a7565', grassLo:'#123238',
  soil:'#321540', soilHi:'#56225e', soilLo:'#1f0c2b',
  wood:'#2a123f', woodHi:'#4a2a62', woodEdge:'#150a24',
  fence:'#48295e', fenceHi:'#8a63a8', fenceLo:'#281438',
  path:'#c2a074', pathHi:'#e8cf9a', pathLo:'#8a6a52', pathEdge:'#573b42',
  barn:'#8f1a68', barnHi:'#c22a86', barnLo:'#5a1048', barnOut:'#2a0a2e', plank:'#6a1254',
  roof:'#2e1d4c', roofHi:'#4d3678', roofLo:'#1c1033', roofTile:'#3d2a62',
  silo:'#4a326e', siloHi:'#7658a2', siloLo:'#2e1c4a', siloBand:'#231238',
  teal0:'#0a2a34', teal1:'#0f4d55', teal2:'#157a7e', teal3:'#21b3b0', tealHi:'#6ff0e0', tealFoam:'#b8fff4',
  mint:'#5ef2c0', mintHi:'#c8ffe8', mintLo:'#1b7a68',
  magenta:'#ff3fa4', magentaHi:'#ff9bd2', magentaLo:'#a81b72', magentaDeep:'#4a0f3a',
  cream:'#f2e6c8', creamHi:'#fff8e6', creamSh:'#c9b48c', creamLo:'#8f744c',
  gold:'#e8b45a', goldHi:'#ffe08a', goldLo:'#a06a3c', orange:'#d9783f', orangeHi:'#f2a85a',
  dark:'#07030d', outline:'#120818', white:'#ffffff'
};

export function r(ctx, x, y, w, h, c, alpha = 1) {
  if (w <= 0 || h <= 0) return;
  const a = ctx.globalAlpha;
  if (alpha !== 1) ctx.globalAlpha = a * alpha;
  ctx.fillStyle = c;
  // Positive Breiten/Höhen zeichnen mindestens einen Pixel; kleine Werte
  // verschwinden nicht durch einzelne Rundung auf 0.
  ctx.fillRect(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
  if (alpha !== 1) ctx.globalAlpha = a;
}

export function p(ctx, x, y, c, alpha = 1) {
  r(ctx, x, y, 1, 1, c, alpha);
}

export function ell(ctx, cx, cy, rx, ry, c, alpha = 1) {
  if (rx <= 0 || ry <= 0) return;
  const a = ctx.globalAlpha;
  if (alpha !== 1) ctx.globalAlpha = a * alpha;
  ctx.fillStyle = c;
  for (let y = -ry; y <= ry; y++) {
    const yy = (y * y) / (ry * ry);
    if (yy > 1) continue;
    const span = Math.round(rx * Math.sqrt(1 - yy));
    ctx.fillRect(Math.round(cx - span), Math.round(cy + y), span * 2 + 1, 1);
  }
  if (alpha !== 1) ctx.globalAlpha = a;
}

export function linie(ctx, x0, y0, x1, y1, c, alpha = 1) {
  x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
  const dx = Math.abs(x1 - x0), sx = x0 < x1 ? 1 : -1;
  const dy = -Math.abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
  let fehler = dx + dy;
  for (let i = 0; i <= Math.max(dx, Math.abs(y1 - y0)); i++) {
    p(ctx, x0, y0, c, alpha);
    if (x0 === x1 && y0 === y1) break;
    const e2 = 2 * fehler;
    if (e2 >= dy) { fehler += dy; x0 += sx; }
    if (e2 <= dx) { fehler += dx; y0 += sy; }
  }
}

export function poly(ctx, punkte, c, alpha = 1) {
  let minY = Infinity, maxY = -Infinity;
  for (const q of punkte) { minY = Math.min(minY, q[1]); maxY = Math.max(maxY, q[1]); }
  const a = ctx.globalAlpha;
  if (alpha !== 1) ctx.globalAlpha = a * alpha;
  ctx.fillStyle = c;
  for (let y = Math.ceil(minY); y <= Math.floor(maxY); y++) {
    const ys = y + 0.5, xs = [];
    for (let i = 0; i < punkte.length; i++) {
      const [x1, y1] = punkte[i], [x2, y2] = punkte[(i + 1) % punkte.length];
      if ((y1 <= ys && y2 > ys) || (y2 <= ys && y1 > ys)) {
        xs.push(x1 + ((ys - y1) / (y2 - y1)) * (x2 - x1));
      }
    }
    xs.sort((m, n) => m - n);
    for (let i = 0; i + 1 < xs.length; i += 2) {
      const xa = Math.ceil(xs[i]), xb = Math.floor(xs[i + 1]);
      if (xb >= xa) ctx.fillRect(xa, y, xb - xa + 1, 1);
    }
  }
  if (alpha !== 1) ctx.globalAlpha = a;
}

/* ---------- Sprites (Basis = untere Kante, Blick nach rechts) ---------- */

export function kuh(ctx, x, basis, flip = false) {
  ctx.save();
  if (flip) { ctx.translate(x + 18, 0); ctx.scale(-1, 1); ctx.translate(-x, 0); }
  const q = (dx, dy, w, h, c) => r(ctx, x + dx, basis + dy, w, h, c);
  // Beine
  q(2, -3, 2, 3, F.cream); q(5, -3, 2, 3, F.cream); q(11, -3, 2, 3, F.cream); q(14, -3, 2, 3, F.cream);
  q(2, -1, 2, 1, F.outline); q(5, -1, 2, 1, F.outline); q(11, -1, 2, 1, F.outline); q(14, -1, 2, 1, F.outline);
  // Körper mit Umriss
  q(0, -10, 17, 8, F.outline); q(1, -9, 15, 6, F.cream);
  q(1, -9, 5, 4, F.outline); q(10, -8, 4, 4, F.outline); q(12, -9, 3, 1, F.cream);
  q(9, -5, 3, 2, F.magentaLo);
  // Kopf
  q(13, -12, 6, 7, F.outline); q(14, -11, 4, 5, F.cream);
  q(14, -11, 2, 2, F.outline); q(17, -8, 1, 2, F.magenta);
  q(15, -13, 1, 1, F.creamHi); q(13, -10, 2, 2, F.outline);
  q(15, -10, 1, 1, F.outline);
  // Schweif
  q(-1, -9, 1, 4, F.outline); q(-2, -8, 1, 2, F.creamSh);
  ctx.restore();
}

export function schaf(ctx, x, basis, flip = false) {
  ctx.save();
  if (flip) { ctx.translate(x + 15, 0); ctx.scale(-1, 1); ctx.translate(-x, 0); }
  const q = (dx, dy, w, h, c) => r(ctx, x + dx, basis + dy, w, h, c);
  q(2, -3, 2, 3, F.outline); q(5, -3, 2, 3, F.outline); q(10, -3, 2, 3, F.outline);
  q(1, -9, 12, 6, F.outline); q(2, -10, 3, 8, F.creamSh); q(4, -11, 5, 2, F.creamSh); q(8, -10, 4, 7, F.creamSh);
  q(2, -10, 7, 1, F.cream); q(2, -9, 3, 3, F.cream); q(4, -11, 4, 1, F.cream); q(8, -10, 3, 3, F.cream);
  q(3, -7, 2, 2, F.creamSh);
  // Kopf dunkel mit Ohr
  q(10, -9, 5, 5, F.outline); q(11, -8, 3, 3, F.woodHi);
  q(11, -8, 1, 1, F.mint); q(14, -8, 2, 1, F.fence); q(15, -7, 1, 2, F.wood);
  q(7, -11, 1, 1, F.creamSh);
  ctx.restore();
}

export function huhn(ctx, x, basis, opt = {}) {
  const { schritt = 0, fluegel = false } = opt;
  const q = (dx, dy, w, h, c) => r(ctx, x + dx, basis + dy, w, h, c);
  // Beine
  q(3, -2, 1, 2, F.gold); q(5, -2, 1, 2, F.gold);
  if (schritt) { q(2, -1, 2, 1, F.gold); }
  // Körper
  q(1, -7, 7, 6, F.outline); q(2, -6, 5, 4, F.cream);
  q(2, -6, 2, 2, F.creamSh); q(6, -5, 1, 2, F.creamHi);
  // Kopf oben rechts
  q(5, -10, 4, 4, F.outline); q(6, -9, 2, 2, F.cream);
  q(6, -11, 1, 1, F.magenta); q(7, -11, 1, 1, F.magenta); q(8, -10, 1, 1, F.magenta);
  q(8, -8, 2, 1, F.gold); q(9, -8, 1, 1, F.creamHi);
  q(7, -9, 1, 1, F.outline);
  // Schweif
  q(0, -8, 2, 1, F.creamSh); q(0, -7, 1, 2, F.creamSh);
  if (fluegel) { q(2, -8, 4, 1, F.creamHi); q(1, -9, 3, 1, F.cream); }
}

export function katze(ctx, x, basis, phase = 0) {
  const q = (dx, dy, w, h, c) => r(ctx, x + dx, basis + dy, w, h, c);
  // Sitzender Körper in hellem Lavendel, Blick nach rechts
  q(2, -4, 6, 4, F.outline); q(3, -3, 4, 2, F.fenceHi);
  q(1, -8, 6, 5, F.outline); q(2, -7, 4, 3, F.fenceHi);
  q(2, -7, 2, 2, F.cream); q(4, -7, 2, 2, F.fenceHi);
  q(2, -5, 4, 1, F.magenta);
  // Kopf mit Ohren
  q(1, -12, 5, 5, F.outline); q(2, -11, 3, 3, F.fenceHi);
  q(2, -11, 1, 1, F.cream);
  q(1, -13, 1, 2, F.outline); q(5, -13, 1, 2, F.outline);
  q(2, -13, 1, 1, F.magenta); q(4, -13, 1, 1, F.magenta);
  q(4, -10, 1, 1, F.mint); q(5, -9, 1, 1, F.creamHi);
  // Schweif langsam schwingend
  const s = Math.round(Math.sin(phase) * 1.5);
  q(0, -2, 1, 1, F.outline); q(-1, -4, 1, 2, F.outline);
  q(-1 + (s < 0 ? -1 : 0), -7, 1, 3, F.outline);
  q(-2 + s, -9, 1, 2, F.fenceHi);
  q(-2 + s, -10, 1, 1, F.cream); q(-2 + s, -8, 1, 1, F.magenta);
}

export function traktor(ctx, x, basis) {
  const q = (dx, dy, w, h, c) => r(ctx, x + dx, basis + dy, w, h, c);
  // Räder
  ell(ctx, x + 7, basis - 4, 4, 4, F.outline);
  ell(ctx, x + 7, basis - 4, 3, 3, F.wood); ell(ctx, x + 7, basis - 4, 1, 1, F.cream);
  ell(ctx, x + 24, basis - 3, 3, 3, F.outline);
  ell(ctx, x + 24, basis - 3, 2, 2, F.wood); p(ctx, x + 24, basis - 3, F.gold);
  // Karosserie
  q(3, -11, 24, 6, F.outline); q(4, -10, 20, 4, F.magentaLo);
  q(5, -12, 9, 8, F.outline); q(6, -11, 7, 6, F.magentaLo);
  q(8, -10, 4, 3, F.teal2); q(8, -10, 2, 2, F.tealHi);
  q(5, -13, 10, 1, F.magenta);
  // Motorhaube vorn
  q(15, -9, 10, 3, F.magenta); q(15, -9, 10, 1, F.magentaHi); q(25, -8, 2, 2, F.magenta);
  q(22, -14, 2, 5, F.outline); q(22, -15, 2, 1, F.fenceHi);
  q(27, -8, 2, 2, F.creamHi); q(29, -8, 1, 2, F.goldHi);
  // Sitz und Lenkrad
  q(10, -13, 2, 2, F.outline); q(13, -12, 3, 1, F.outline);
  // Kotflügel, Tritt
  q(14, -6, 4, 1, F.magentaHi); q(3, -6, 3, 1, F.magentaDeep);
}

export function heuballen(ctx, x, basis, breit = 14, hoch = 9) {
  r(ctx, x, basis - hoch, breit, hoch, F.outline);
  r(ctx, x + 1, basis - hoch + 1, breit - 2, hoch - 2, F.gold);
  r(ctx, x + 1, basis - hoch + 1, breit - 2, 2, F.goldHi);
  r(ctx, x + 1, basis - 3, breit - 2, 2, F.goldLo);
  r(ctx, x + Math.round(breit * 0.3), basis - hoch + 1, 1, hoch - 2, F.plank);
  r(ctx, x + Math.round(breit * 0.68), basis - hoch + 1, 1, hoch - 2, F.plank);
  p(ctx, x + 2, basis - hoch + 2, F.creamHi); p(ctx, x + breit - 3, basis - 3, F.goldLo);
}

export function kuerbis(ctx, x, basis, gross = false) {
  const b = gross ? 11 : 8, h = gross ? 8 : 6;
  r(ctx, x, basis - h, b, h, F.outline);
  r(ctx, x + 1, basis - h + 1, b - 2, h - 2, F.orange);
  r(ctx, x + 2, basis - h + 1, 2, h - 2, F.orangeHi);
  r(ctx, x + Math.floor(b / 2), basis - h + 1, 1, h - 2, F.goldLo);
  r(ctx, x + b - 3, basis - h + 1, 1, h - 2, F.goldLo);
  r(ctx, x + Math.floor(b / 2) - 1, basis - h - 2, 2, 2, F.mintLo);
  p(ctx, x + Math.floor(b / 2) + 1, basis - h - 2, F.mint);
}

export function laterne(ctx, x, basis, gluehen = 0.5) {
  // Pfosten
  r(ctx, x, basis - 13, 2, 13, F.outline);
  r(ctx, x, basis - 13, 1, 13, F.fence);
  // Gehäuse
  r(ctx, x - 2, basis - 20, 6, 7, F.outline);
  r(ctx, x - 1, basis - 19, 4, 5, gluehen > 0.55 ? F.goldHi : F.cream);
  r(ctx, x, basis - 18, 2, 3, F.creamHi);
  r(ctx, x - 2, basis - 21, 6, 1, F.outline);
  r(ctx, x - 1, basis - 20, 4, 1, F.fenceHi);
  // Pixel-Glühen (harte Blöcke, kein Weichzeichner)
  const g = 0.08 + gluehen * 0.10;
  r(ctx, x - 5, basis - 20, 12, 7, F.goldHi, g);
  r(ctx, x - 3, basis - 23, 8, 2, F.goldHi, g * 0.7);
  r(ctx, x - 3, basis - 14, 8, 2, F.goldHi, g * 0.6);
}

export function vogelscheuche(ctx, x, basis) {
  // Pfosten und Querbalken
  r(ctx, x, basis - 26, 2, 26, F.outline);
  r(ctx, x, basis - 26, 1, 26, F.woodHi);
  r(ctx, x - 8, basis - 20, 18, 2, F.outline);
  r(ctx, x - 7, basis - 20, 16, 1, F.woodHi);
  // Stroh an den Händen
  r(ctx, x - 9, basis - 21, 2, 3, F.gold); r(ctx, x + 9, basis - 21, 2, 3, F.gold);
  p(ctx, x - 10, basis - 19, F.goldHi); p(ctx, x + 11, basis - 19, F.goldHi);
  // Hemd mit Flecken
  r(ctx, x - 4, basis - 19, 10, 8, F.outline);
  r(ctx, x - 3, basis - 18, 8, 6, F.magenta);
  r(ctx, x - 3, basis - 18, 3, 2, F.cream); p(ctx, x + 3, basis - 14, F.mintHi);
  r(ctx, x - 1, basis - 16, 4, 1, F.magentaHi);
  r(ctx, x - 3, basis - 12, 8, 1, F.outline);
  // Kopf und Hut
  r(ctx, x - 2, basis - 25, 6, 6, F.outline);
  r(ctx, x - 1, basis - 24, 4, 4, F.cream);
  p(ctx, x, basis - 23, F.outline); p(ctx, x + 2, basis - 23, F.outline);
  r(ctx, x - 3, basis - 26, 8, 1, F.outline);
  r(ctx, x - 2, basis - 31, 6, 5, F.outline);
  r(ctx, x - 1, basis - 30, 4, 4, F.roofHi);
  r(ctx, x - 2, basis - 27, 4, 1, F.creamHi);
  r(ctx, x - 1, basis - 30, 2, 1, F.fenceHi); p(ctx, x + 1, basis - 29, F.creamHi);
}
