/* Textlauf in #/spider: eine Metallspinne läuft über den gespeicherten
   Haupttext einer gecrawlten Seite. Chips sitzen ausschliesslich auf echten
   Zitaten (Zeichenstelle aus ``crawler_zitate``), alle Zähler kommen aus GET
   /api/spider/crawler/text. Keine Zufallszahlen und keine erfundenen Größen;
   bei prefers-reduced-motion steht das Bild still. */
import { $, num } from '../kern/helfer.js?v=197';
import { SPINNE, zeichneMetallspinne } from './spinne.js?v=197';

const SCHRIFT = '15px Georgia, "Palatino Linotype", serif';
const ZEILE = 24;
const RAND = 26;
const HOEHE = 440;
const PX_PRO_WORT = 6.2;
/* Farben der Spinne: Cyan für Zitate, Silber/Stahl für Text und Beine, Rot für Gelenke. */
const CHIP = SPINNE.cyan;
const FARBE_UNGELESEN = SPINNE.stahl;
const FARBE_GELESEN = SPINNE.silber;
const CYAN = SPINNE.cyan;
const HUD = '#0e1320';
const PRESETS = [[5, 'LANGSAM'], [15, 'NORMAL'], [45, 'SCHNELL'], [140, 'ULTRA'], [350, 'OVERDRIVE']];

/* Acht Beine als Zwei-Knochen-Kette: Hüfte am Körper, Ruheposition am Text. */
const BEINE = [
  { hx: -22, hy: -11, rx: -62, ry: -46, l1: 38, l2: 44, beuge: 1, gruppe: 0 },
  { hx: -24, hy: -4, rx: -78, ry: -14, l1: 40, l2: 46, beuge: 1, gruppe: 1 },
  { hx: -24, hy: 4, rx: -76, ry: 20, l1: 40, l2: 46, beuge: -1, gruppe: 0 },
  { hx: -22, hy: 11, rx: -58, ry: 50, l1: 38, l2: 48, beuge: -1, gruppe: 1 },
  { hx: 22, hy: -11, rx: 62, ry: -46, l1: 38, l2: 44, beuge: -1, gruppe: 1 },
  { hx: 24, hy: -4, rx: 78, ry: -14, l1: 40, l2: 46, beuge: -1, gruppe: 0 },
  { hx: 24, hy: 4, rx: 76, ry: 20, l1: 40, l2: 46, beuge: 1, gruppe: 1 },
  { hx: 22, hy: 11, rx: 58, ry: 50, l1: 38, l2: 48, beuge: -1, gruppe: 0 },
];

const zustand = {
  daten: null, fehler: null, ctx: null, breite: 0, hoehe: HOEHE,
  woerter: [], startY: 0, scroll: 0, naechstes: 0, gelesen: 0, chips: 0,
  tempo: 15, laeuft: true, fertig: false, ruecklauf: false, seiteId: null,
  spinne: { x: 0, y: 0 }, fuesse: [], leerPhase: 0,
  raf: null, letzterFrame: 0, hinweisTakt: 0,
};

const ruhig = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

const hatText = () => Boolean(zustand.daten?.text && zustand.woerter.length);

const istSichtbar = () => Boolean($('#textlaufCanvas')
  && !$('#v-spider')?.hidden && !$('#textlaufPanel')?.closest('[hidden]') && !document.hidden);

/* Die Seitenauswahl hängt nur an der Liste, nicht am Text der aktuellen
   Seite: Auch eine leere Seite darf den Wechsel zu einer Textseite öffnen. */
function setzeSeitenwahl() {
  const wahl = $('#textlaufSeite');
  if (wahl) wahl.disabled = !(zustand.daten?.seiten || []).length;
}

/* Ohne gespeicherten Text gibt es nichts zu lesen und nichts zu bewegen.
   Die Steuerung wird dann sichtbar deaktiviert, statt einen laufenden Bot
   vorzutäuschen. */
function setzeSteuerung() {
  const aktiv = hatText();
  const pause = $('#textlaufPause');
  if (pause) {
    pause.disabled = !aktiv;
    pause.textContent = aktiv && !zustand.laeuft ? 'Fortsetzen' : 'Pause';
    pause.classList.toggle('on', aktiv && zustand.laeuft);
    pause.setAttribute('aria-pressed', String(aktiv && zustand.laeuft));
  }
  for (const id of ['textlaufTempo', 'textlaufPresets']) {
    const el = document.getElementById(id);
    if (el) el.disabled = !aktiv;
  }
  setzeSeitenwahl();
}

function groesse() {
  const canvas = $('#textlaufCanvas');
  if (!canvas) return null;
  const breite = Math.max(240, canvas.clientWidth || 320);
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  if (canvas.width !== Math.round(breite * dpr) || canvas.height !== Math.round(HOEHE * dpr)) {
    canvas.width = Math.round(breite * dpr);
    canvas.height = Math.round(HOEHE * dpr);
  }
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  zustand.ctx = ctx;
  zustand.breite = breite;
  zustand.hoehe = HOEHE;
  return ctx;
}

/* ---------- Laden ---------- */
let laedt = false;
async function ladeTextlauf(seite) {
  if (laedt || !$('#textlaufCanvas')) return;
  laedt = true;
  try {
    const q = new URLSearchParams();
    if (seite) q.set('seite', seite);
    const ziel = '/api/spider/crawler/text' + (q.toString() ? '?' + q : '');
    const antwort = await fetch(ziel, { credentials: 'same-origin', cache: 'no-store' });
    if (!antwort.ok) throw new Error(`HTTP ${antwort.status}`);
    uebernehmen(await antwort.json());
    zustand.fehler = null;
  } catch (err) {
    zustand.fehler = String(err?.message || err);
    zustand.daten = null;
    zustand.woerter = [];
  } finally {
    laedt = false;
  }
  zeichneTexte();
  starte();
}

function uebernehmen(daten) {
  zustand.daten = daten;
  zustand.seiteId = daten?.seite?.id ?? null;
  zustand.fertig = false;
  zustand.ruecklauf = false;
  zustand.gelesen = 0;
  zustand.chips = 0;
  zustand.naechstes = 0;
  zustand.scroll = 0;
  zustand.laeuft = true;
  baueSzene();
}

/* ---------- Szene aus echtem Text ---------- */
function baueWortliste(text, breite) {
  const ctx = zustand.ctx;
  ctx.font = SCHRIFT;
  const rand = breite > 520 ? RAND + 34 : RAND;
  const spalte = Math.max(180, Math.min(720, breite - rand * 2));
  const links = Math.round((breite - spalte) / 2);
  const leer = ctx.measureText(' ').width;
  const woerter = [];
  let x = links;
  let y = ZEILE;
  for (const treffer of text.matchAll(/\S+/g)) {
    const wort = treffer[0];
    let b = ctx.measureText(wort).width;
    if (x + b > links + spalte && x > links) { x = links; y += ZEILE; }
    if (b > spalte) b = spalte;
    woerter.push({
      t: wort, x, y, b, anfang: treffer.index, ende: treffer.index + wort.length,
      zitat: null, zitatStart: false, gelesen: false,
    });
    x += b + leer;
  }
  for (const z of zustand.daten?.zitate || []) {
    if (z.von == null || z.bis == null) continue;
    let erster = null;
    for (const w of woerter) {
      if (w.ende <= z.von || w.anfang >= z.bis) continue;
      if (!w.zitat) w.zitat = z.art;
      if (!erster) erster = w;
    }
    // Ein Zitat zählt einmal, nicht je markiertem Wort.
    if (erster) erster.zitatStart = true;
  }
  return woerter;
}

/* Erste Zeile startet knapp unter der Leselinie, damit nichts vorab als
   gelesen gilt; passt die ganze Seite darunter, wird sie dort zentriert. */
function startYFuer(woerter) {
  const ersterY = woerter[0]?.y ?? ZEILE;
  const letzterY = woerter[woerter.length - 1]?.y ?? ersterY;
  const oben = zustand.spinne.y + 26;
  const zone = zustand.hoehe - oben - 16;
  const textHoehe = letzterY - ersterY + ZEILE;
  return textHoehe < zone
    ? oben + (zone - textHoehe) / 2 - ersterY
    : zustand.spinne.y + 18 - ersterY + 8;
}

function baueSzene() {
  if (!groesse()) return;
  zustand.woerter = zustand.daten?.text ? baueWortliste(zustand.daten.text, zustand.breite) : [];
  zustand.naechstes = 0;
  zustand.gelesen = 0;
  zustand.chips = 0;
  zustand.scroll = 0;
  zustand.fertig = false;
  zustand.ruecklauf = false;
  zustand.spinne = { x: zustand.breite / 2, y: zustand.hoehe * 0.32 };
  zustand.startY = startYFuer(zustand.woerter);
  zustand.fuesse = BEINE.map((b, i) => ({
    x: zustand.spinne.x + b.rx,
    y: zustand.spinne.y + b.ry + ((i % 3) - 1) * 3,
    sx: 0, sy: 0, zx: 0, zy: 0, schritt: false, t: 0,
  }));
  const wahl = $('#textlaufSeite');
  if (wahl) {
    const seiten = zustand.daten?.seiten || [];
    wahl.innerHTML = seiten.length
      ? seiten.map((s, i) => `<option value="${s.id}"${s.id === zustand.seiteId ? ' selected' : ''}>${i + 1}. ${kurzTitel(s)}</option>`).join('')
      : '<option value="">keine Seite mit Text</option>';
    setzeSeitenwahl();
  }
  synchronisiereTempo();
}

function kurzTitel(s) {
  const roh = s.titel || (() => { try { return new URL(s.url).pathname || s.url; } catch { return s.url; } })();
  const text = String(roh).replace(/[\s<>]/g, ' ').trim();
  return text.length > 44 ? text.slice(0, 43) + '…' : text;
}

/* ---------- Zeichnen ---------- */
function metall(ctx, x0, y0, x1, y1, stellen) {
  const g = ctx.createLinearGradient(x0, y0, x1, y1);
  for (const [ort, farbe] of stellen) g.addColorStop(ort, farbe);
  return g;
}

function rundRechteck(ctx, x, y, b, h, r) {
  ctx.beginPath();
  if (ctx.roundRect) ctx.roundRect(x, y, b, h, r);
  else ctx.rect(x, y, b, h);
}

/* Zwei-Knochen-IK: Knie liegt auf dem Kreis um die Hüfte, Fuss wird auf
   Reichweite geklemmt. Deterministisch, ohne Zufall. */
function zweiKnochen(hx, hy, fx, fy, l1, l2, beuge) {
  const dx = fx - hx;
  const dy = fy - hy;
  const max = (l1 + l2) * 0.98;
  const min = Math.abs(l1 - l2) + 2;
  const d = Math.max(min, Math.min(max, Math.hypot(dx, dy)));
  const basis = Math.atan2(dy, dx);
  const cos = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d);
  const winkel = Math.acos(Math.max(-1, Math.min(1, cos)));
  const kx = hx + Math.cos(basis + beuge * winkel) * l1;
  const ky = hy + Math.sin(basis + beuge * winkel) * l1;
  return { kx, ky, fx: hx + Math.cos(basis) * d, fy: hy + Math.sin(basis) * d };
}

function zeichneBeine(ctx, s) {
  const bx = zustand.spinne.x;
  const by = zustand.spinne.y;
  const laufend = !zustand.fertig && zustand.laeuft && !ruhig();
  const steigend = [false, false];
  for (const f of zustand.fuesse) if (f.schritt) steigend[BEINE[zustand.fuesse.indexOf(f)].gruppe] = true;
  zustand.fuesse.forEach((fuss, i) => {
    const bein = BEINE[i];
    const hx = bx + bein.hx * s;
    const hy = by + bein.hy * s;
    const rx = bx + bein.rx * s;
    const ry = by + bein.ry * s + 24;
    if (laufend) {
      if (fuss.schritt) {
        const rate = Math.max(4.5, Math.min(15, 4 + zustand.tempo * 0.14));
        fuss.t += Math.min(0.05, 1 / 30) * rate;
        if (fuss.t >= 1) {
          fuss.schritt = false;
          fuss.x = fuss.zx;
          fuss.y = fuss.zy;
        } else {
          const t = fuss.t;
          const leicht = t * t * (3 - 2 * t);
          fuss.x = fuss.sx + (fuss.zx - fuss.sx) * leicht;
          fuss.y = fuss.sy + (fuss.zy - fuss.sy) * leicht - Math.sin(t * Math.PI) * 14 * s;
        }
      } else if (Math.hypot(fuss.x - rx, fuss.y - ry) > 30 * s && !steigend[1 - bein.gruppe]) {
        fuss.schritt = true;
        fuss.t = 0;
        fuss.sx = fuss.x;
        fuss.sy = fuss.y;
        fuss.zx = rx + ((i % 3) - 1) * 5;
        fuss.zy = ry;
      }
    }
    const ik = zweiKnochen(hx, hy, fuss.x, fuss.y, bein.l1 * s, bein.l2 * s, bein.beuge);
    ctx.strokeStyle = metall(ctx, hx, hy, fuss.x, fuss.y,
      [[0, SPINNE.hell], [0.45, SPINNE.stahl], [1, SPINNE.stahlDunkel]]);
    ctx.lineWidth = 2.6 * s;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(hx, hy);
    ctx.lineTo(ik.kx, ik.ky);
    ctx.lineTo(ik.fx, ik.fy);
    ctx.stroke();
    const gelenk = ctx.createRadialGradient(ik.kx, ik.ky, 0.5, ik.kx, ik.ky, 4 * s);
    gelenk.addColorStop(0, SPINNE.rotHell);
    gelenk.addColorStop(0.6, SPINNE.rot);
    gelenk.addColorStop(1, '#55000c');
    ctx.fillStyle = gelenk;
    ctx.beginPath();
    ctx.arc(ik.kx, ik.ky, 3.4 * s, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = fuss.schritt ? CYAN : '#0b0b10';
    ctx.strokeStyle = fuss.schritt ? '#ffffff' : CYAN;
    ctx.lineWidth = 1.6 * s;
    ctx.beginPath();
    ctx.arc(ik.fx, ik.fy, 2.8 * s, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  });
}

/* Organischer Metallkörper: dunkler Hinterleib mit roter Zeichnung, silberner
   Vorderkörper, Cyan-Augen – dieselbe Farbwelt wie Netz und Netz-Spinne. */
function zeichneKoerper(ctx, x, y, neigung, s) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(neigung);
  ctx.scale(s, s);
  ctx.shadowColor = 'rgba(0,0,0,0.8)';
  ctx.shadowBlur = 12;
  ctx.shadowOffsetY = 6;
  // Hinterleib
  ctx.beginPath();
  ctx.ellipse(0, 10, 20, 16, 0, 0, Math.PI * 2);
  ctx.fillStyle = metall(ctx, -18, -4, 16, 26,
    [[0, '#7f8aa0'], [0.32, SPINNE.anthrazit], [0.68, SPINNE.dunkel], [1, '#3a4152']]);
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;
  ctx.lineWidth = 1.6;
  ctx.strokeStyle = 'rgba(232,237,245,.6)';
  ctx.stroke();
  ctx.strokeStyle = SPINNE.rot;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.moveTo(0, -2);
  ctx.lineTo(0, 23);
  ctx.stroke();
  ctx.fillStyle = CYAN;
  ctx.shadowColor = CYAN;
  ctx.shadowBlur = 8;
  ctx.beginPath();
  ctx.arc(0, 11, 3.4, 0, Math.PI * 2);
  ctx.fill();
  ctx.shadowBlur = 0;
  // Vorderkörper
  ctx.beginPath();
  ctx.ellipse(0, -11, 14.5, 12, 0, 0, Math.PI * 2);
  ctx.fillStyle = metall(ctx, -14, -22, 14, 0,
    [[0, SPINNE.hell], [0.38, '#b9c3d4'], [1, '#4d5769']]);
  ctx.fill();
  ctx.lineWidth = 1.2;
  ctx.strokeStyle = 'rgba(20,21,28,.65)';
  ctx.stroke();
  // Cyan-Augen mit Glanzpunkt
  ctx.save();
  ctx.shadowColor = CYAN;
  ctx.shadowBlur = 7;
  ctx.fillStyle = CYAN;
  for (const seite of [-1, 1]) {
    ctx.beginPath();
    ctx.arc(seite * 5.2, -13.5, 2.2, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
  ctx.fillStyle = SPINNE.hell;
  for (const seite of [-1, 1]) {
    ctx.beginPath();
    ctx.arc(seite * 5.2 - 0.7, -14.2, 0.7, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
  // Label ausserhalb der Drehung, damit es waagrecht und lesbar bleibt.
  const labelB = 96 * Math.max(0.85, s);
  const labelH = 34 * Math.max(0.85, s);
  const rechts = x + 46 * s + labelB < zustand.breite - 8;
  const lx = rechts ? x + 46 * s : x - 46 * s - labelB;
  const ly = y - 22 * s;
  ctx.fillStyle = HUD;
  rundRechteck(ctx, lx, ly, labelB, labelH, 5);
  ctx.fill();
  ctx.strokeStyle = 'rgba(56,232,255,.45)';
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.font = `bold ${Math.max(11, Math.round(12 * Math.max(0.85, s)))}px "Geist Mono", ui-monospace, monospace`;
  ctx.fillStyle = '#ffffff';
  ctx.fillText('CRAWLER/01', lx + 7, ly + labelH * 0.42);
  ctx.fillStyle = CYAN;
  ctx.fillText(`${zustand.tempo} w/s`, lx + 7, ly + labelH * 0.82);
}

function zeichneWorte(ctx, zeit) {
  const { breite, hoehe, startY, woerter, scroll } = zustand;
  const scanY = zustand.spinne.y + 18;
  const oben = scanY - ZEILE;
  const unten = hoehe + ZEILE;
  ctx.font = SCHRIFT;
  ctx.textBaseline = 'alphabetic';
  const chips = [];
  for (let i = 0; i < woerter.length; i++) {
    const w = woerter[i];
    const y = startY + w.y - scroll;
    if (y < oben - ZEILE) continue;
    if (y > unten) break;
    if (w.zitat && w.gelesen) chips.push({ x: w.x + w.b / 2, y, w });
  }
  if (chips.length > 1) {
    ctx.strokeStyle = 'rgba(56,232,255,0.35)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i < chips.length; i++) {
      const a = chips[i];
      const b = chips[(i + 1) % chips.length];
      if (i + 1 >= chips.length) break;
      ctx.moveTo(a.x, a.y - 4);
      ctx.quadraticCurveTo((a.x + b.x) / 2, (a.y + b.y) / 2 - 26, b.x, b.y - 4);
    }
    ctx.stroke();
  }
  for (let i = 0; i < woerter.length; i++) {
    const w = woerter[i];
    const y = startY + w.y - scroll;
    if (y < oben - ZEILE) continue;
    if (y > unten) break;
    if (w.zitat && w.gelesen) {
      ctx.fillStyle = CHIP;
      ctx.shadowColor = CHIP;
      ctx.shadowBlur = 8;
      rundRechteck(ctx, w.x - 3, y - 13, w.b + 6, 17, 2);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.fillStyle = '#050508';
      ctx.fillText(w.t, w.x, y);
    } else {
      ctx.fillStyle = w.gelesen ? FARBE_GELESEN : FARBE_UNGELESEN;
      ctx.fillText(w.t, w.x, y);
    }
  }
  return zeit;
}

function zeichneRahmen(zeit) {
  const ctx = zustand.ctx;
  if (!ctx) return;
  const { breite, hoehe, spinne } = zustand;
  const bg = ctx.createRadialGradient(breite / 2, hoehe * 0.34, 16, breite / 2, hoehe * 0.5, Math.max(breite, hoehe) * 0.72);
  bg.addColorStop(0, '#121725');
  bg.addColorStop(0.58, '#0b0d15');
  bg.addColorStop(1, '#07080d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, breite, hoehe);
  const scanY = spinne.y + 18;
  const band = ctx.createLinearGradient(0, scanY - 12, 0, scanY + 12);
  band.addColorStop(0, 'rgba(56,232,255,0)');
  band.addColorStop(0.5, 'rgba(56,232,255,0.11)');
  band.addColorStop(1, 'rgba(56,232,255,0)');
  ctx.fillStyle = band;
  ctx.fillRect(0, scanY - 12, breite, 24);
  ctx.strokeStyle = 'rgba(56,232,255,.32)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, scanY);
  ctx.lineTo(breite, scanY);
  ctx.stroke();
  if (zustand.woerter.length) zeichneWorte(ctx, zeit);
  const s = Math.max(0.95, Math.min(1.35, breite / 640));
  zeichneBeine(ctx, s);
  zeichneKoerper(ctx, spinne.x, spinne.y, Math.cos(zeit * 0.0015) * 2.2, s);
  zeichneHud(ctx);
}

function zeichneHud(ctx) {
  const seite = zustand.daten?.seite;
  const seiten = zustand.daten?.seiten?.length || 0;
  const nr = (zustand.daten?.seiten || []).findIndex(s => s.id === seite?.id) + 1;
  const zeilen = [
    seite ? `SEITE ${nr} / ${seiten}` : 'KEINE SEITE',
    `GELESEN ${num(zustand.gelesen, 0)} WÖRTER${zustand.fertig ? ' · FERTIG' : ''}`,
    `ZITATE ${num(zustand.chips, 0)}${zustand.daten?.gekuerzt ? ' · TEXT GEKÜRZT' : ''}`,
  ];
  ctx.font = 'bold 12px "Geist Mono", ui-monospace, monospace';
  const zeilenH = 17;
  const breite = Math.max(...zeilen.map(z => ctx.measureText(z).width)) + 20;
  const hoehe = zeilen.length * zeilenH + 10;
  ctx.fillStyle = HUD;
  rundRechteck(ctx, 14, zustand.hoehe - 14 - hoehe, breite, hoehe, 5);
  ctx.fill();
  ctx.strokeStyle = 'rgba(56,232,255,.35)';
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.fillStyle = '#ffffff';
  zeilen.forEach((z, i) => ctx.fillText(z, 23, zustand.hoehe - 20 - (zeilen.length - 1 - i) * zeilenH));
}

/* ---------- Ablauf ---------- */
function leseFort(dt) {
  if (zustand.fertig || !zustand.laeuft) return;
  const px = zustand.tempo * PX_PRO_WORT * dt;
  zustand.scroll += px;
  const scanY = zustand.spinne.y + 18;
  zustand.fuesse.forEach(f => { if (!f.schritt) f.y -= px; });
  while (zustand.naechstes < zustand.woerter.length) {
    const w = zustand.woerter[zustand.naechstes];
    const y = zustand.startY + w.y - zustand.scroll;
    if (y > scanY) break;
    w.gelesen = true;
    zustand.gelesen += 1;
    if (w.zitatStart) zustand.chips += 1;
    zustand.naechstes += 1;
  }
  if (zustand.naechstes >= zustand.woerter.length && zustand.woerter.length) {
    // Am Ende zurück an den Seitenanfang: der ganze Text bleibt lesbar.
    zustand.fertig = true;
    zustand.ruecklauf = true;
    zeichneTexte();
  }
}

function schleife(zeit) {
  if (!zustand.ctx && !groesse()) return;
  const dt = Math.min(0.05, Math.max(0, (zeit - zustand.letzterFrame) / 1000));
  zustand.letzterFrame = zeit;
  // Ansicht oder Reiter zu: Schleife anhalten; das Einblenden startet sie neu.
  if (!hatText() || !zustand.laeuft || !istSichtbar()) {
    zustand.raf = null;
    if (!hatText()) starte();
    return;
  }
  zustand.spinne.x = zustand.breite / 2 + Math.sin(zeit * 0.0015) * 16;
  zustand.spinne.y = zustand.hoehe * 0.32 + Math.cos(zeit * 0.0022) * 3;
  if (zustand.ruecklauf) {
    zustand.scroll *= 0.84;
    if (zustand.scroll < 1) { zustand.scroll = 0; zustand.ruecklauf = false; }
  } else {
    leseFort(dt);
  }
  zeichneRahmen(zeit);
  if (zeit - zustand.hinweisTakt > 250) { zustand.hinweisTakt = zeit; zeichneTexte(); }
  zustand.raf = requestAnimationFrame(schleife);
}

function starte() {
  stoppe();
  zustand.letzterFrame = performance.now();
  const canvas = $('#textlaufCanvas');
  // War der Reiter beim Laden unsichtbar, ist das Canvas jetzt breiter: Text neu umbrechen.
  if (canvas && canvas.clientWidth > 0 && zustand.daten
      && Math.abs(canvas.clientWidth - zustand.breite) > 1) {
    zustand.breite = Math.max(240, canvas.clientWidth);
    if (zustand.daten.text) {
      zustand.woerter = baueWortliste(zustand.daten.text, zustand.breite);
      zustand.startY = startYFuer(zustand.woerter);
    }
  }
  if (!groesse()) return;
  if (!hatText()) {
    zustand.laeuft = false;
    setzeSteuerung();
    if (!ruhig() && istSichtbar()) {
      zustand.raf = requestAnimationFrame(leerSchleife);
    } else {
      zeichneLeer(performance.now());
    }
    return;
  }
  setzeSteuerung();
  if (!zustand.laeuft) { zeichneRahmen(performance.now()); return; }
  if (ruhig()) { zeichneRahmen(performance.now()); return; }
  zustand.raf = requestAnimationFrame(schleife);
}

/* Ruhe-Animation ohne Text: die Spinne sitzt im Web und bewegt die Beine.
   Sie täuscht keinen Lesevorgang vor und startet keinen Crawl. */
function leerSchleife(zeit) {
  if (!istSichtbar()) { zustand.raf = null; return; }
  if (hatText()) { zustand.raf = null; starte(); return; }
  zustand.leerPhase = zeit * 0.001;
  zustand.letzterFrame = zeit;
  zeichneLeer(zeit);
  zustand.raf = requestAnimationFrame(leerSchleife);
}

function zeichneLeer(zeit = performance.now()) {
  const ctx = zustand.ctx || groesse();
  if (!ctx) return;
  const { breite, hoehe } = zustand;
  ctx.clearRect(0, 0, breite, hoehe);
  const bg = ctx.createRadialGradient(breite / 2, hoehe * 0.42, 20, breite / 2, hoehe * 0.5, Math.max(breite, hoehe) * 0.72);
  bg.addColorStop(0, '#111624');
  bg.addColorStop(0.58, SPINNE.panel);
  bg.addColorStop(1, '#07080d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, breite, hoehe);
  const cx = breite / 2, cy = hoehe * 0.4;
  const rad = Math.min(breite, hoehe) * 0.3;
  const phase = ruhig() ? 0.4 : (zustand.leerPhase || zeit * 0.001);
  ctx.save();
  ctx.strokeStyle = 'rgba(154,166,186,.15)';
  ctx.lineWidth = 1;
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * rad * 0.14, cy + Math.sin(a) * rad * 0.14);
    ctx.lineTo(cx + Math.cos(a) * rad, cy + Math.sin(a) * rad);
    ctx.stroke();
  }
  for (let ring = 1; ring <= 4; ring++) {
    ctx.strokeStyle = `rgba(154,166,186,${0.09 + ring * 0.02})`;
    ctx.beginPath();
    for (let i = 0; i <= 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const rr = rad * (ring / 4) * (1 + Math.sin(i * 2.1 + ring * 1.3 + phase * 0.35) * 0.04);
      const x = cx + Math.cos(a) * rr, y = cy + Math.sin(a) * rr;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  ctx.restore();
  const s = Math.max(1.15, Math.min(1.9, breite / 500));
  zeichneMetallspinne(ctx, cx, cy, { phase, s, ruhend: ruhig() });
  ctx.textAlign = 'center';
  ctx.fillStyle = SPINNE.silber;
  ctx.font = '600 15px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
  ctx.fillText(zustand.fehler ? 'TEXT NICHT GELADEN' : 'KEIN TEXT GESPEICHERT', cx, hoehe - 74);
  ctx.font = '12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
  ctx.fillStyle = SPINNE.muted;
  const zeilen = zustand.fehler
    ? ['Daten konnten nicht geladen werden.']
    : ['Der Textlauf startet keinen Crawl.', 'Gespeicherter Seitentext erscheint nach einem Crawler-Lauf.'];
  zeilen.forEach((zeile, i) => ctx.fillText(zeile, cx, hoehe - 50 + i * 18));
  ctx.textAlign = 'start';
  const canvas = $('#textlaufCanvas');
  if (canvas) canvas.setAttribute('aria-label', zustand.fehler
    ? 'Textlauf nicht geladen; die Daten konnten nicht abgerufen werden.'
    : 'Kein Text gespeichert; der Textlauf startet keinen Crawl.');
}

function stoppe() {
  if (zustand.raf != null) cancelAnimationFrame(zustand.raf);
  zustand.raf = null;
}

function zeichneTexte() {
  if (!$('#textlaufTag')) return;
  const seite = zustand.daten?.seite;
  const seiten = zustand.daten?.seiten || [];
  const zitate = (zustand.daten?.zitate || []).filter(z => z.von != null).length;
  const belege = (zustand.daten?.zitate || []).length - zitate;
  $('#textlaufTag').textContent = zustand.fehler ? `Fehler: ${zustand.fehler}`
    : seite ? `${zitate} Zitate · ${belege} Belege` : 'kein Text';
  const zeichen = zustand.daten?.zeichen ?? 0;
  const teile = [];
  if (zustand.fehler) teile.push(`Text nicht geladen: ${zustand.fehler}.`);
  else if (!zustand.daten?.lauf) teile.push('Noch kein Crawler-Lauf. Der Textlauf zeigt den gespeicherten Haupttext gecrawlter Seiten; die Spinne startet keinen Crawl.');
  else if (!seite) teile.push('Dieser Lauf hat keinen gespeicherten Seitentext. Er entsteht beim Crawlen freigegebener Seiten; die Spinne startet keinen Crawl.');
  else {
    teile.push(`„${kurzTitel(seite)}“ · ${num(zeichen, 0)} Zeichen${zustand.daten.gekuerzt ? ' (gekürzt)' : ''} · Tiefe ${seite.tiefe}.`);
    teile.push(zitate ? `${zitate} wörtliche Zitate sind im Text markiert.` : 'Keine wörtlichen Zitate auf dieser Seite.');
    if (belege) teile.push(`${belege} Belege ohne Textstelle.`);
    if (ruhig()) teile.push('Bewegung ist aus (prefers-reduced-motion).');
    else if (zustand.fertig) teile.push('Seite vollständig gelesen. «Neu» startet sie noch einmal.');
  }
  $('#textlaufHinweis').textContent = teile.join(' ');
  const canvas = $('#textlaufCanvas');
  if (canvas) {
    canvas.setAttribute('aria-label', seite
      ? `Textlauf der Seite „${kurzTitel(seite)}“: gespeicherter Haupttext und Zitate.`
      : zustand.fehler
        ? 'Textlauf nicht geladen; die Daten konnten nicht abgerufen werden.'
        : 'Kein Text gespeichert; der Textlauf startet keinen Crawl.');
  }
  setzeSteuerung();
  const wahl = $('#textlaufSeite');
  if (wahl) {
    const optionen = seiten.length
      ? seiten.map((s, i) => `<option value="${s.id}"${s.id === zustand.seiteId ? ' selected' : ''}>${i + 1}. ${kurzTitel(s)}</option>`).join('')
      : '<option value="">keine Seite mit Text</option>';
    if (wahl.innerHTML !== optionen) wahl.innerHTML = optionen;
  }
}

function synchronisiereTempo() {
  const schieber = $('#textlaufTempo');
  if (schieber) schieber.value = String(zustand.tempo);
  const wert = $('#textlaufTempoWert');
  if (wert) wert.textContent = `${zustand.tempo} w/s`;
  const presets = $('#textlaufPresets');
  if (presets) {
    const werte = [...presets.options].map(o => o.value);
    presets.value = werte.includes(String(zustand.tempo)) ? String(zustand.tempo) : '';
  }
}

function setzeTempo(wert) {
  zustand.tempo = Math.max(1, Math.min(350, Math.round(Number(wert) || 15)));
  synchronisiereTempo();
}

function verdrahten() {
  const schieber = $('#textlaufTempo');
  if (schieber && !schieber.dataset.gebunden) {
    schieber.dataset.gebunden = '1';
    schieber.addEventListener('input', e => setzeTempo(e.target.value));
  }
  /* Presets als Auswahl statt fünf Knöpfen: die Zeile bleibt auch bei 240 px
     einzeilig, das Tempo steht weiterhin am Schieber und in «15 w/s». */
  const presets = $('#textlaufPresets');
  if (presets && !presets.dataset.gefüllt) {
    presets.dataset.gefüllt = '1';
    presets.innerHTML = '<option value="">Preset</option>' + PRESETS
      .map(([w, name]) => `<option value="${w}">${name} · ${w} w/s</option>`).join('');
  }
  if (presets && !presets.dataset.gebunden) {
    presets.dataset.gebunden = '1';
    presets.addEventListener('change', e => {
      if (e.target.value) setzeTempo(e.target.value);
    });
  }
  const neu = $('#spiderNeu');
  if (neu && !neu.dataset.gebundenTextlauf) {
    neu.dataset.gebundenTextlauf = '1';
    neu.addEventListener('click', () => ladeTextlauf(zustand.seiteId));
  }
  const pause = $('#textlaufPause');
  if (pause && !pause.dataset.gebunden) {
    pause.dataset.gebunden = '1';
    pause.addEventListener('click', () => {
      if (!hatText()) return;
      zustand.laeuft = !zustand.laeuft;
      pause.textContent = zustand.laeuft ? 'Pause' : 'Fortsetzen';
      pause.setAttribute('aria-pressed', zustand.laeuft ? 'true' : 'false');
      pause.classList.toggle('on', zustand.laeuft);
      if (!zustand.laeuft) zeichneRahmen(performance.now());
      else starte();
      setzeSteuerung();
    });
  }
  const wahl = $('#textlaufSeite');
  if (wahl && !wahl.dataset.gebunden) {
    wahl.dataset.gebunden = '1';
    wahl.addEventListener('change', e => ladeTextlauf(Number(e.target.value) || null));
  }
  if (!verdrahten.breite) {
    verdrahten.breite = true;
    let timer = null;
    window.addEventListener('resize', () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        if (!$('#textlaufCanvas')) return;
        if (zustand.daten?.text) neuLayouten();
        else starte();
      }, 160);
    });
  }
  synchronisiereTempo();
}

/* Neues Fenstermass: Text neu umbrechen, aber Lesefortschritt und Zähler
   behalten. Der Lauf beginnt dabei nicht von vorn. */
function neuLayouten() {
  const ctx = groesse();
  if (!ctx) return;
  const gelesen = zustand.naechstes;
  const zitate = zustand.chips;
  const fertig = zustand.fertig;
  zustand.woerter = baueWortliste(zustand.daten.text, zustand.breite);
  zustand.startY = startYFuer(zustand.woerter);
  for (let i = 0; i < Math.min(gelesen, zustand.woerter.length); i += 1) {
    zustand.woerter[i].gelesen = true;
  }
  zustand.naechstes = Math.min(gelesen, zustand.woerter.length);
  zustand.gelesen = gelesen;
  zustand.chips = zitate;
  zustand.fertig = fertig;
  zustand.ruecklauf = false;
  const naechstes = zustand.woerter[zustand.naechstes];
  zustand.scroll = fertig || !naechstes
    ? 0
    : zustand.startY + naechstes.y - (zustand.spinne.y + 18) - 2;
  zustand.fuesse = BEINE.map((b, i) => ({
    x: zustand.spinne.x + b.rx,
    y: zustand.spinne.y + b.ry + ((i % 3) - 1) * 3,
    sx: 0, sy: 0, zx: 0, zy: 0, schritt: false, t: 0,
  }));
  zeichneTexte();
  zeichneRahmen(performance.now());
  if (zustand.raf == null && !ruhig()) starte();
}

function renderTextlauf() {
  if (!$('#textlaufCanvas')) return;
  verdrahten();
  // Die Spider-Ansicht wird bei jeder Datenaktualisierung neu gezeichnet. Ein
  // fertiger oder laufender Textlauf darf dabei nicht von vorn beginnen.
  const passt = Boolean(zustand.daten) && (zustand.daten.seite?.id ?? null) === (zustand.seiteId ?? null);
  if (!passt) { ladeTextlauf(zustand.seiteId); return; }
  zeichneTexte();
  if (zustand.raf == null) starte();
}

export { renderTextlauf };
