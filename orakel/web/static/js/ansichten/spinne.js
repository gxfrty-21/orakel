/* Gemeinsame Spinne, Web-Hintergrund und Farbpalette für alle Spider-Ansichten.
   Netz, Spinne und Textlauf nutzen dieselben Farben: Metall (Silber/Stahl),
   rote Beingelenke und Cyan-Augen. So sind die Netze untereinander und mit der
   Spinne nachvollziehbar. */

export const SPINNE = {
  silber: '#e8edf5',
  hell: '#ffffff',
  stahl: '#9aa6ba',
  stahlDunkel: '#5c687c',
  anthrazit: '#22242f',
  dunkel: '#14151c',
  rot: '#e11d3a',
  rotHell: '#ff6b78',
  cyan: '#38e8ff',
  cyanHell: '#9ffcff',
  tuerkis: '#2ad4c4',
  panel: '#0b0d15',
  text: '#e8edf5',
  muted: '#9aa6ba',
};

export const NETZ_FARBEN = {
  quelle: SPINNE.cyan,
  artikel: SPINNE.silber,
  symbol: SPINNE.tuerkis,
  kante: 'rgba(154,166,186,.42)',
  kanteSymbol: 'rgba(42,212,196,.62)',
  kanteAktiv: SPINNE.cyanHell,
  kanteGedimmt: 'rgba(154,166,186,.1)',
  knotenGedimmt: 'rgba(154,166,186,.24)',
  labelBg: 'rgba(11,13,21,.9)',
};

function metall(ctx, x0, y0, x1, y1, stellen) {
  const g = ctx.createLinearGradient(x0, y0, x1, y1);
  for (const [ort, farbe] of stellen) g.addColorStop(ort, farbe);
  return g;
}

/* Achtbeinige Metallspinne: Silberkörper, Stahlbeine, rote Gelenke, Cyan-Augen.
   `phase` bewegt die Beine, `ruhend` friert sie ein (reduzierte Bewegung). */
export function zeichneMetallspinne(ctx, x, y, { phase = 0, s = 1, ruhend = false } = {}) {
  const g = Math.max(0.55, Math.min(2.4, Number(s) || 1));
  ctx.save();
  ctx.translate(x, y);
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  // Zuerst die Beine, damit der Körper darüber liegt.
  for (const seite of [-1, 1]) {
    for (let i = 0; i < 4; i++) {
      const takt = ruhend ? 0 : Math.sin(phase * 1.1 + i * 1.25 + (seite > 0 ? Math.PI : 0));
      const neigung = (-0.62 + i * 0.42) + takt * 0.1;
      const hx = seite * 4.5 * g;
      const hy = (-2.5 + i * 1.7) * g;
      const laenge1 = (12 + (i === 1 || i === 2 ? 3 : 0)) * g;
      const laenge2 = (16 + (i === 1 || i === 2 ? 5 : 0)) * g;
      const kx = hx + seite * Math.cos(neigung + 0.55) * laenge1;
      const ky = hy + Math.sin(neigung - 0.55) * laenge1 - (ruhend ? 0 : takt * 1.2 * g);
      const fx = hx + seite * Math.cos(neigung) * (laenge1 + laenge2);
      const fy = hy + Math.sin(neigung) * (laenge1 + laenge2) + 3.5 * g;
      ctx.lineWidth = 2.1 * g;
      ctx.strokeStyle = metall(ctx, hx, hy, fx, fy, [
        [0, SPINNE.stahlDunkel],
        [0.42, SPINNE.silber],
        [1, SPINNE.stahl],
      ]);
      ctx.beginPath();
      ctx.moveTo(hx, hy);
      ctx.lineTo(kx, ky);
      ctx.lineTo(fx, fy);
      ctx.stroke();
      // Rotes Kniegelenk
      ctx.fillStyle = SPINNE.rot;
      ctx.beginPath();
      ctx.arc(kx, ky, 2.3 * g, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = SPINNE.rotHell;
      ctx.beginPath();
      ctx.arc(kx - 0.5 * g, ky - 0.6 * g, 0.75 * g, 0, Math.PI * 2);
      ctx.fill();
      // Cyan-Fussspitze
      ctx.fillStyle = SPINNE.cyan;
      ctx.beginPath();
      ctx.arc(fx, fy, 1.35 * g, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Hinterleib (Abdomen) mit Stahl-Glanz und roter Zeichnung.
  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,.6)';
  ctx.shadowBlur = 8 * g;
  ctx.shadowOffsetY = 3 * g;
  ctx.beginPath();
  ctx.ellipse(-2 * g, 7.5 * g, 7.6 * g, 9.2 * g, (ruhend ? 0 : Math.sin(phase * 0.7) * 0.08), 0, Math.PI * 2);
  ctx.fillStyle = metall(ctx, -9 * g, -2 * g, 6 * g, 17 * g, [
    [0, '#7f8aa0'],
    [0.3, SPINNE.anthrazit],
    [0.68, SPINNE.dunkel],
    [1, '#3a4152'],
  ]);
  ctx.fill();
  ctx.restore();
  ctx.strokeStyle = 'rgba(232,237,245,.55)';
  ctx.lineWidth = 1.1 * g;
  ctx.beginPath();
  ctx.ellipse(-2 * g, 7.5 * g, 7.6 * g, 9.2 * g, 0, Math.PI * 0.92, Math.PI * 1.75);
  ctx.stroke();
  // Rote Längsstreifen auf dem Hinterleib
  ctx.strokeStyle = SPINNE.rot;
  ctx.lineWidth = 1.3 * g;
  ctx.beginPath();
  ctx.moveTo(-2 * g, 1.6 * g);
  ctx.lineTo(-2 * g, 14.2 * g);
  ctx.stroke();
  ctx.fillStyle = SPINNE.cyan;
  ctx.beginPath();
  ctx.arc(-2 * g, 8.2 * g, 1.9 * g, 0, Math.PI * 2);
  ctx.fill();

  // Vorderkörper (Cephalothorax)
  ctx.beginPath();
  ctx.ellipse(0, -4.4 * g, 5.6 * g, 5.2 * g, 0, 0, Math.PI * 2);
  ctx.fillStyle = metall(ctx, -6 * g, -10 * g, 6 * g, 2 * g, [
    [0, SPINNE.hell],
    [0.4, '#b9c3d4'],
    [1, '#4d5769'],
  ]);
  ctx.fill();
  ctx.strokeStyle = 'rgba(20,21,28,.65)';
  ctx.lineWidth = 1 * g;
  ctx.stroke();

  // Augen: zwei grosse Cyan-Augen mit Glanzpunkt
  ctx.save();
  ctx.shadowColor = SPINNE.cyan;
  ctx.shadowBlur = 7 * g;
  for (const seite of [-1, 1]) {
    ctx.fillStyle = SPINNE.cyan;
    ctx.beginPath();
    ctx.arc(seite * 2.2 * g, -6.6 * g, 1.35 * g, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
  for (const seite of [-1, 1]) {
    ctx.fillStyle = SPINNE.hell;
    ctx.beginPath();
    ctx.arc(seite * 2.2 * g - 0.4 * g, -7 * g, 0.45 * g, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

function zeichneWeb(ctx, cx, cy, radius, phase = 0, alpha = 1) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.strokeStyle = `rgba(154,166,186,${0.16 * alpha})`;
  ctx.lineWidth = 0.8;
  const speichen = 12;
  ctx.beginPath();
  for (let i = 0; i < speichen; i++) {
    const a = (i / speichen) * Math.PI * 2;
    ctx.moveTo(Math.cos(a) * radius * 0.12, Math.sin(a) * radius * 0.12);
    ctx.lineTo(Math.cos(a) * radius, Math.sin(a) * radius);
  }
  ctx.stroke();
  for (let ring = 1; ring <= 5; ring++) {
    const r = radius * (ring / 5);
    ctx.strokeStyle = `rgba(154,166,186,${(0.1 + ring * 0.025) * alpha})`;
    ctx.beginPath();
    for (let i = 0; i <= speichen; i++) {
      const a = (i / speichen) * Math.PI * 2;
      const rr = r * (1 + Math.sin(i * 2.1 + ring * 1.3 + phase * 0.35) * 0.035);
      const x = Math.cos(a) * rr, y = Math.sin(a) * rr;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  ctx.restore();
}

/* Ehrlicher Leerzustand für ein Netz: Web-Hintergrund, ruhende Spinne,
   klarer Titel und Erklärung. Wird von Übersicht und Crawler genutzt. */
export function zeichneNetzLeer(ctx, breite, hoehe, titel, text, phase = 0) {
  ctx.save();
  const bg = ctx.createRadialGradient(breite * 0.5, hoehe * 0.44, 20, breite * 0.5, hoehe * 0.5, Math.max(breite, hoehe) * 0.72);
  bg.addColorStop(0, '#111827');
  bg.addColorStop(0.55, SPINNE.panel);
  bg.addColorStop(1, '#07080d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, breite, hoehe);
  const cx = breite / 2, cy = hoehe * 0.43;
  zeichneWeb(ctx, cx, cy, Math.min(breite, hoehe) * 0.34, phase, 1);
  zeichneMetallspinne(ctx, cx, cy, { phase, s: 1.25, ruhend: false });
  ctx.textAlign = 'center';
  ctx.textBaseline = 'alphabetic';
  ctx.font = '600 15px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
  ctx.fillStyle = SPINNE.silber;
  ctx.fillText(titel, cx, hoehe - 62);
  ctx.font = '12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
  ctx.fillStyle = SPINNE.muted;
  const zeilen = String(text || '').split('\n').slice(0, 2);
  zeilen.forEach((zeile, i) => ctx.fillText(zeile, cx, hoehe - 40 + i * 17));
  ctx.restore();
}

export { metall };
