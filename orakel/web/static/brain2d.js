/**
 * Strategy Brain — 2D-Canvas-Kugel ohne WebGL.
 *
 * Die Kugel zeigt ausschliesslich die Strategien und Gewichte aus
 * /api/company/learning. Fehlen Daten, bleibt sie dim und schreibt
 * «KEINE LERNDATEN»; sie erfindet keine Knoten.
 */
const PUNKTE = 1400;
const TILT = -0.18;
const SPIN = 0.0022;

function fibonacci(n) {
  const punkte = [];
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < n; i++) {
    const y = 1 - (i / (n - 1)) * 2;
    const radius = Math.sqrt(Math.max(0, 1 - y * y));
    const theta = golden * i;
    punkte.push({ x: Math.cos(theta) * radius, y, z: Math.sin(theta) * radius });
  }
  return punkte;
}

function clamp(wert, min, max) {
  return Math.max(min, Math.min(max, wert));
}

function hash(text) {
  let h = 2166136261;
  for (const c of String(text)) {
    h ^= c.charCodeAt(0);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

export class StrategyBrain {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.data = null;
    this.strategien = [];
    this.punkte = fibonacci(PUNKTE);
    this.yaw = 0.4;
    this.tilt = TILT;
    this.aktiv = false;
    this.raf = null;
    this.w = 1;
    this.h = 1;
    this.dpr = 1;
    this.ruhig = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this._tick = this._tick.bind(this);
    this._resize = this._resize.bind(this);
    if (window.ResizeObserver) {
      this.ro = new ResizeObserver(this._resize);
      this.ro.observe(canvas);
    } else {
      window.addEventListener('resize', this._resize);
    }
    this._resize();
  }

  setData(data) {
    this.data = data || null;
    const liste = (data && Array.isArray(data.strategien)) ? data.strategien : [];
    this.strategien = liste
      .filter(s => Number(s.gewicht) > 0)
      .slice(0, 8)
      .map((s, i) => ({
        ...s,
        index: i,
        // stabile, aber unterschiedliche Position auf der Kugel
        lat: -0.65 + (hash(s.strategie) % 1000) / 1000 * 1.3,
        lon: (hash(s.strategie + ':lon') % 1000) / 1000 * Math.PI * 2,
      }));
    if (!this.raf) this._draw();
  }

  setActive(aktiv) {
    this.aktiv = Boolean(aktiv);
    if (this.aktiv && !this.raf) this.raf = requestAnimationFrame(this._tick);
    if (!this.aktiv && this.raf) {
      cancelAnimationFrame(this.raf);
      this.raf = null;
    }
    if (!this.aktiv) this._draw();
  }

  _resize() {
    const breite = Math.max(1, Math.round(this.canvas.clientWidth || 1));
    const hoehe = Math.max(1, Math.round(this.canvas.clientHeight || 1));
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    this.w = breite;
    this.h = hoehe;
    this.dpr = dpr;
    if (this.canvas.width !== Math.round(breite * dpr)) this.canvas.width = Math.round(breite * dpr);
    if (this.canvas.height !== Math.round(hoehe * dpr)) this.canvas.height = Math.round(hoehe * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this._draw();
  }

  _tick() {
    this.raf = null;
    if (!this.aktiv) return;
    if (!this.ruhig) this.yaw += SPIN;
    this._draw();
    this.raf = requestAnimationFrame(this._tick);
  }

  _projekt(x, y, z, cx, cy, r) {
    const cy1 = Math.cos(this.yaw), sy1 = Math.sin(this.yaw);
    const x1 = x * cy1 + z * sy1;
    const z1 = -x * sy1 + z * cy1;
    const ct = Math.cos(this.tilt), st = Math.sin(this.tilt);
    const y1 = y * ct - z1 * st;
    const z2 = y * st + z1 * ct;
    return { x: cx + r * x1, y: cy - r * y1, z: z2 };
  }

  _draw() {
    const ctx = this.ctx;
    const w = this.w, h = this.h;
    const cx = w / 2, cy = h * 0.46;
    const r = Math.min(w, h) * 0.4;
    ctx.clearRect(0, 0, w, h);

    // Halo
    const halo = ctx.createRadialGradient(cx, cy, r * 0.1, cx, cy, r * 1.55);
    halo.addColorStop(0, 'rgba(56,232,255,.14)');
    halo.addColorStop(0.52, 'rgba(255,63,164,.07)');
    halo.addColorStop(1, 'rgba(5,3,10,0)');
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, w, h);

    // Orbitalringe
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-0.28);
    for (let i = 0; i < 3; i++) {
      ctx.beginPath();
      ctx.ellipse(0, 0, r * (1.08 + i * 0.12), r * (0.34 + i * 0.07), i * 0.42, 0, Math.PI * 2);
      ctx.strokeStyle = i === 1 ? 'rgba(255,63,164,.24)' : 'rgba(56,232,255,.16)';
      ctx.lineWidth = i === 0 ? 1 : 0.7;
      ctx.setLineDash(i === 2 ? [2, 5] : []);
      ctx.stroke();
    }
    ctx.restore();
    ctx.setLineDash([]);

    // Kugelpunkte
    const dim = !this.strategien.length;
    for (const p of this.punkte) {
      const q = this._projekt(p.x, p.y, p.z, cx, cy, r);
      const tiefe = (q.z + 1) / 2;
      if (tiefe < 0.25) continue;
      const alpha = (dim ? 0.24 : 0.48) * tiefe;
      const groesse = tiefe > 0.82 ? 1.8 : 1.25;
      ctx.fillStyle = dim
        ? `rgba(148,134,170,${alpha})`
        : `rgba(${Math.round(120 + 135 * tiefe)},${Math.round(225 + 30 * tiefe)},255,${alpha})`;
      ctx.fillRect(q.x, q.y, groesse, groesse);
    }

    // Strategieknoten auf einem lesbaren Orbit vor der Kugel. Die Kugel
    // dreht im Hintergrund; die Namen bleiben stehen und sind immer lesbar.
    if (this.strategien.length) {
      const n = this.strategien.length;
      const knoten = this.strategien.map((s, i) => {
        const a = -Math.PI * 0.72 + i * (Math.PI * 2 / n);
        const rr = r * 1.08;
        return {
          ...s,
          winkel: a,
          q: {
            x: cx + Math.cos(a) * rr,
            y: cy + Math.sin(a) * rr * 0.62,
            z: Math.sin(a) * 0.5 + 0.5,
          },
        };
      });
      // Netz aus Knoten und Mitte: sichtbare Kanten statt Zufallspunkte.
      ctx.lineWidth = 0.9;
      for (const s of knoten) {
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.quadraticCurveTo((cx + s.q.x) / 2 + Math.sin(s.winkel) * 14, (cy + s.q.y) / 2, s.q.x, s.q.y);
        ctx.strokeStyle = 'rgba(120,235,255,.16)';
        ctx.stroke();
      }
      for (let i = 0; i < knoten.length; i++) {
        const a = knoten[i], b = knoten[(i + 1) % knoten.length];
        ctx.beginPath();
        ctx.moveTo(a.q.x, a.q.y);
        ctx.quadraticCurveTo(cx, cy, b.q.x, b.q.y);
        ctx.strokeStyle = 'rgba(255,63,164,.11)';
        ctx.stroke();
      }
      const klein = n > 5;
      const nameFont = `${klein ? 8 : 9.5}px ui-monospace, SFMono-Regular, Consolas, monospace`;
      const pctFont = '6.5px ui-monospace, SFMono-Regular, Consolas, monospace';
      for (const s of knoten) {
        const groesse = 2.8 + Math.sqrt(Math.max(0.01, Number(s.gewicht) || 0.01)) * 12;
        const farbe = Math.cos(s.winkel) > 0 ? '#7ef9ff' : '#ff62b8';
        ctx.save();
        ctx.shadowColor = farbe;
        ctx.shadowBlur = 15;
        ctx.beginPath();
        ctx.arc(s.q.x, s.q.y, groesse, 0, Math.PI * 2);
        ctx.fillStyle = farbe;
        ctx.globalAlpha = 0.94;
        ctx.fill();
        ctx.beginPath();
        ctx.arc(s.q.x, s.q.y, groesse + 4, 0, Math.PI * 2);
        ctx.strokeStyle = farbe;
        ctx.globalAlpha = 0.28;
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.restore();
        ctx.globalAlpha = 1;
        const links = Math.cos(s.winkel) < 0;
        const name = String(s.strategie || '').toUpperCase();
        const pct = `${(Number(s.gewicht) * 100).toFixed(1)} %`;
        const abstand = groesse + 7;
        ctx.save();
        ctx.font = nameFont;
        const nameBreite = ctx.measureText(name).width;
        ctx.font = pctFont;
        const textBreite = Math.max(nameBreite, ctx.measureText(pct).width);
        let align = links ? 'right' : 'left';
        let lx = s.q.x + (links ? -abstand : abstand);
        if (align === 'right' && lx - textBreite < 6) {
          align = 'left';
          lx = s.q.x + abstand;
        }
        if (align === 'left' && lx + textBreite > w - 6) {
          align = 'right';
          lx = s.q.x - abstand;
        }
        lx = align === 'right'
          ? Math.min(w - 6, Math.max(6 + textBreite, lx))
          : Math.max(6, Math.min(w - 6 - textBreite, lx));
        ctx.textAlign = align;
        ctx.font = nameFont;
        ctx.fillStyle = 'rgba(235,255,252,.97)';
        ctx.shadowColor = farbe;
        ctx.shadowBlur = 6;
        ctx.fillText(name, lx, s.q.y + 1);
        ctx.font = pctFont;
        ctx.fillStyle = 'rgba(180,210,220,.72)';
        ctx.shadowBlur = 0;
        ctx.fillText(pct, lx, s.q.y + 15);
        ctx.restore();
      }
    } else {
      ctx.textAlign = 'center';
      ctx.font = '10px ui-monospace, SFMono-Regular, Consolas, monospace';
      ctx.fillStyle = 'rgba(148,134,170,.6)';
      ctx.fillText('KEINE LERNDATEN', cx, cy - 2);
      ctx.font = '8px ui-monospace, SFMono-Regular, Consolas, monospace';
      ctx.fillStyle = 'rgba(148,134,170,.35)';
      ctx.fillText('WARTET AUF PAPER-TRADES', cx, cy + 12);
    }
  }
}
