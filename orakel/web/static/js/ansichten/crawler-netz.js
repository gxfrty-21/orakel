/* Crawler-Netz in #/spider: Seiten als Knoten, Verweise als Fäden, eine Spinne
   am aktiven Knoten. Daten nur aus GET /api/spider/crawler (gespeicherter Stand);
   läuft ein Lauf, wird alle 2,5 s nachgeladen und neue Fäden werden gesponnen.
   «Abspielen» spinnt einen gespeicherten Lauf in Abrufreihenfolge nach.
   Bei prefers-reduced-motion gibt es keine Animation. */
import { $, esc, kurzZeit, num } from '../kern/helfer.js';
import { kuerzen, platziereBeschriftungen } from './crawler-beschriftung.js?v=1';

const FPS = 30, SPINNDAUER = 220, ABSTAND_ABSPIELEN = 260, NACHLADEN_MS = 2500;
const FARBE = {
  uebernehmen: '#62d68a', offen: '#e8b45a', verwerfen: '#5d6b80', fehler: '#e2616b',
  uebersprungen: '#55606d', weiterleitung: '#c9a7ff', ok: '#8fb8ff', wartend: '#8fb8ff',
};
const FADEN = {
  link: {farbe: 'rgba(143,184,255,.38)', breite: 0.8, strich: []},
  zitat: {farbe: 'rgba(232,180,90,.75)', breite: 1.6, strich: []},
  canonical: {farbe: 'rgba(201,167,255,.55)', breite: 0.9, strich: [4, 3]},
  weiterleitung: {farbe: 'rgba(201,167,255,.7)', breite: 1.0, strich: [1, 3]},
};

const zustand = {
  daten: null, laufId: null, pos: new Map(), sichtbar: new Set(), warteschlange: [],
  animation: null, spinne: {x: 0, y: 0, ziel: null, phase: 0, spur: []},
  zoom: 1, verschiebung: {x: 0, y: 0}, zieht: null, auswahl: null,
  optionen: {spinne: true, zitate: true, frontier: true}, timer: null, letzterFrame: 0,
  fehler: null,
};

const ruhig = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

function streuung(text){
  let h = 2166136261;
  for(const z of String(text)){ h ^= z.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; }
  return h / 4294967295;
}

/* ---------- Laden ---------- */
let laedt = false;
async function ladeCrawlerNetz(){
  if(laedt) return;
  laedt = true;
  const url = '/api/spider/crawler' + (zustand.laufId ? `?lauf=${encodeURIComponent(zustand.laufId)}` : '');
  try{
    const antwort = await fetch(url, {credentials: 'same-origin', cache: 'no-store'});
    if(!antwort.ok) throw new Error(`HTTP ${antwort.status}`);
    uebernehmen(await antwort.json());
    zustand.fehler = null;
  }catch(err){
    zustand.fehler = String(err.message || err);
  }finally{
    laedt = false;
  }
  zeichneRahmen();
  planeNachladen();
}

function uebernehmen(daten){
  const neuerLauf = !zustand.daten || zustand.daten.lauf?.id !== daten.lauf?.id;
  zustand.daten = daten;
  // Ohne geladenen Lauf kein leerer Kopf im Streifen (das Grid zieht ihn sonst hoch).
  const kpiGruppe = $('#crawlerKpiGruppe');
  if(kpiGruppe) kpiGruppe.hidden = !daten.lauf;
  if(neuerLauf){
    zustand.pos.clear(); zustand.sichtbar.clear(); zustand.warteschlange = [];
    zustand.auswahl = null; zustand.zoom = 1; zustand.verschiebung = {x: 0, y: 0};
  }
  layout(daten);
  const neu = daten.knoten.filter(k => !zustand.sichtbar.has(k.id));
  if(neuerLauf || ruhig()){
    // Erster Snapshot oder ohne Bewegung: sofort alles zeigen, nichts nachspinnen.
    neu.forEach(k => zustand.sichtbar.add(k.id));
    const letzter = aktiverKnoten(daten);
    if(letzter) setzeSpinne(zustand.pos.get(letzter.id));
  }else{
    // Live: neue Knoten in Abrufreihenfolge spinnen, Frontier sofort zeigen.
    for(const k of neu.sort((a, b) => (a.nr ?? 1e9) - (b.nr ?? 1e9))){
      if(k.nr == null) zustand.sichtbar.add(k.id);
      else zustand.warteschlange.push(k.id);
    }
    starteAnimation();
  }
}

function aktiverKnoten(daten){
  return daten.knoten.filter(k => k.nr != null).sort((a, b) => b.nr - a.nr)[0] || null;
}

function planeNachladen(){
  clearTimeout(zustand.timer);
  const laeuft = zustand.daten?.lauf?.status === 'laeuft';
  // Nur nachladen, solange die Ansicht und der Crawler-Reiter offen sind.
  const offen = !$('#v-spider')?.hidden && !$('#crawlerPanel')?.closest('[hidden]');
  if(laeuft && offen) zustand.timer = setTimeout(ladeCrawlerNetz, NACHLADEN_MS);
}

/* ---------- Layout: deterministisch, nur neue Knoten bewegen sich ---------- */
function eltern(daten){
  const map = new Map();
  const nr = new Map(daten.knoten.map(k => [k.id, k.nr ?? 1e9]));
  for(const k of daten.kanten){
    const bisher = map.get(k.nach);
    if(k.von !== k.nach && (!bisher || nr.get(k.von) < nr.get(bisher))) map.set(k.nach, k.von);
  }
  return map;
}

function layout(daten){
  const vater = eltern(daten);
  const neu = [];
  const reihenfolge = [...daten.knoten].sort((a, b) => a.tiefe - b.tiefe || (a.nr ?? 1e9) - (b.nr ?? 1e9));
  for(const k of reihenfolge){
    if(zustand.pos.has(k.id)) continue;
    const v = zustand.pos.get(vater.get(k.id));
    const winkel = streuung(k.id) * Math.PI * 2;
    const laenge = 40 + 26 * (k.tiefe || 0) + 30 * streuung(k.id + 'l');
    const basis = v || {x: 0, y: 0};
    zustand.pos.set(k.id, {x: basis.x + Math.cos(winkel) * (v ? laenge : 0),
                           y: basis.y + Math.sin(winkel) * (v ? laenge : 0)});
    neu.push(k.id);
  }
  if(!neu.length) return;
  const beweglich = new Set(neu);
  const ids = daten.knoten.map(k => k.id);
  const runden = Math.max(15, Math.min(160, Math.floor(6e6 / Math.max(1, ids.length * ids.length))));
  const ideal = 46;
  for(let r = 0; r < runden; r++){
    const kuehlung = 1 - r / runden;
    const kraft = new Map(neu.map(id => [id, {x: 0, y: 0}]));
    for(const a of neu){
      const pa = zustand.pos.get(a), f = kraft.get(a);
      for(const b of ids){
        if(a === b) continue;
        const pb = zustand.pos.get(b);
        let dx = pa.x - pb.x, dy = pa.y - pb.y;
        let d2 = dx * dx + dy * dy;
        if(d2 < 0.01){ dx = streuung(a + b) - 0.5; dy = streuung(b + a) - 0.5; d2 = 0.5; }
        const abstossung = (ideal * ideal) / d2;
        f.x += dx * abstossung * 0.5; f.y += dy * abstossung * 0.5;
      }
    }
    for(const k of daten.kanten){
      const a = zustand.pos.get(k.von), b = zustand.pos.get(k.nach);
      if(!a || !b) continue;
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
      const zug = (d - ideal) / d * 0.08;
      if(beweglich.has(k.von)){ const f = kraft.get(k.von); f.x += dx * zug * d / ideal; f.y += dy * zug * d / ideal; }
      if(beweglich.has(k.nach)){ const f = kraft.get(k.nach); f.x -= dx * zug * d / ideal; f.y -= dy * zug * d / ideal; }
    }
    for(const id of neu){
      const p = zustand.pos.get(id), f = kraft.get(id);
      const betrag = Math.hypot(f.x, f.y) || 1, max = 9 * kuehlung + 0.5;
      p.x += f.x / betrag * Math.min(betrag, max);
      p.y += f.y / betrag * Math.min(betrag, max);
    }
  }
}

/* ---------- Animation ---------- */
function starteAnimation(){
  if(ruhig()){ zustand.warteschlange.forEach(id => zustand.sichtbar.add(id)); zustand.warteschlange = []; zeichneRahmen(); return; }
  if(zustand.animation) return;
  const schritt = zeit => {
    zustand.animation = requestAnimationFrame(schritt);
    if(zeit - zustand.letzterFrame < 1000 / FPS) return;
    zustand.letzterFrame = zeit;
    weiterspinnen(zeit);
    zeichneRahmen(zeit);
    const ruhend = !zustand.warteschlange.length && !zustand.spinne.ziel && !zustand.spinne.spur.length;
    if(ruhend){ cancelAnimationFrame(zustand.animation); zustand.animation = null; }
  };
  zustand.animation = requestAnimationFrame(schritt);
}

function weiterspinnen(zeit){
  const s = zustand.spinne;
  if(!s.ziel && zustand.warteschlange.length){
    // Ab 30 wartenden Fäden gebündelt: mehrere Knoten je Schritt.
    const buendel = zustand.warteschlange.length > 30 ? Math.ceil(zustand.warteschlange.length / 30) : 1;
    const ids = zustand.warteschlange.splice(0, buendel);
    ids.slice(0, -1).forEach(id => zustand.sichtbar.add(id));
    const id = ids[ids.length - 1];
    const ziel = zustand.pos.get(id);
    s.ziel = {id, start: zeit, von: {x: s.x, y: s.y}, nach: ziel};
  }
  if(s.ziel){
    const t = Math.min(1, (zeit - s.ziel.start) / SPINNDAUER);
    const x = s.ziel.von.x + (s.ziel.nach.x - s.ziel.von.x) * t;
    const y = s.ziel.von.y + (s.ziel.nach.y - s.ziel.von.y) * t;
    s.phase += Math.hypot(x - s.x, y - s.y) * 0.35;
    s.x = x; s.y = y;
    s.spur.push({x, y, zeit});
    if(t >= 1){ zustand.sichtbar.add(s.ziel.id); s.ziel = null; }
  }
  s.spur = s.spur.filter(p => zeit - p.zeit < 1000);
}

function setzeSpinne(p){
  if(!p) return;
  zustand.spinne.x = p.x; zustand.spinne.y = p.y;
}

function abspielen(){
  const daten = zustand.daten;
  if(!daten?.knoten?.length) return;
  const geholt = daten.knoten.filter(k => k.nr != null).sort((a, b) => a.nr - b.nr);
  zustand.sichtbar = new Set();
  zustand.warteschlange = geholt.map(k => k.id);
  const start = zustand.pos.get(geholt[0]?.id);
  setzeSpinne(start);
  zustand.spinne.spur = [];
  if(ruhig()){ starteAnimation(); return; }
  // Gleichmässiges Tempo beim Abspielen: ein Knoten je ABSTAND_ABSPIELEN.
  const alle = [...zustand.warteschlange];
  zustand.warteschlange = [];
  let i = 0;
  const takt = () => {
    if(i >= alle.length){
      daten.knoten.forEach(k => zustand.sichtbar.add(k.id));
      zeichneRahmen();
      return;
    }
    zustand.warteschlange.push(alle[i++]);
    starteAnimation();
    setTimeout(takt, alle.length > 120 ? 60 : ABSTAND_ABSPIELEN);
  };
  takt();
}

/* ---------- Zeichnen ---------- */
function transform(breite, hoehe){
  const punkte = [...zustand.pos.values()];
  if(!punkte.length) return {s: 1, x: breite / 2, y: hoehe / 2};
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for(const p of punkte){ minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x); minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y); }
  const s = Math.min((breite - 40) / Math.max(1, maxX - minX), (hoehe - 40) / Math.max(1, maxY - minY), 2.2) * zustand.zoom;
  return {s, x: breite / 2 - (minX + maxX) / 2 * s + zustand.verschiebung.x,
          y: hoehe / 2 - (minY + maxY) / 2 * s + zustand.verschiebung.y};
}

function knotenFarbe(k){
  if(k.status === 'fehler') return FARBE.fehler;
  if(k.status === 'uebersprungen') return FARBE.uebersprungen;
  if(k.status === 'weiterleitung') return FARBE.weiterleitung;
  if(k.status === 'wartend' || k.status === 'in_arbeit') return FARBE.wartend;
  return FARBE[k.daten] || FARBE.ok;
}

function zeichneSpinne(ctx, x, y, phase, s){
  const g = Math.max(0.7, Math.min(1.6, s));
  ctx.save();
  ctx.translate(x, y);
  ctx.strokeStyle = '#e6edf3'; ctx.lineWidth = 1.1;
  for(let seite of [-1, 1]){
    for(let i = 0; i < 4; i++){
      const schwung = Math.sin(phase + i * 1.3 + (seite > 0 ? Math.PI : 0)) * 2.2;
      const basisY = (-3 + i * 2) * g;
      const knieX = seite * (7 + i * 0.8) * g, knieY = basisY - (5 - i) * g + schwung;
      const fussX = seite * (12 + i * 1.5) * g, fussY = basisY + (2 + i * 2.2) * g - schwung;
      ctx.beginPath();
      ctx.moveTo(0, basisY);
      ctx.quadraticCurveTo(knieX * 0.6, knieY - 2 * g, knieX, knieY);
      ctx.quadraticCurveTo(fussX * 0.95, knieY, fussX, fussY);
      ctx.stroke();
    }
  }
  ctx.fillStyle = '#e6edf3';
  ctx.beginPath(); ctx.ellipse(0, -3 * g, 3.2 * g, 2.8 * g, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#c9d2dc';
  ctx.beginPath(); ctx.ellipse(0, 4 * g, 4.4 * g, 5.4 * g, 0, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function zeichneRahmen(zeit = performance.now()){
  const canvas = $('#crawlerCanvas');
  if(!canvas) return;
  zeichneTexte();
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const breite = (canvas.clientWidth || 320), hoehe = 420;
  if(canvas.width !== Math.round(breite * dpr)){ canvas.width = Math.round(breite * dpr); canvas.height = Math.round(hoehe * dpr); }
  const ctx = canvas.getContext('2d');
  if(!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, breite, hoehe);
  const daten = zustand.daten;
  if(!daten?.knoten?.length){
    const hatLauf = Boolean(daten?.lauf);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#a8a4c0';
    ctx.font = 'bold 13px ui-monospace, monospace';
    ctx.fillText(zustand.fehler ? 'CRAWLER-NETZ NICHT GELADEN'
      : hatLauf ? 'LAUF OHNE SEITEN' : 'KEIN CRAWLER-LAUF', breite / 2, hoehe / 2 - 8);
    ctx.font = '11px ui-monospace, monospace';
    ctx.fillStyle = '#6f7288';
    ctx.fillText(zustand.fehler ? 'Daten konnten nicht geladen werden.'
      : hatLauf ? 'Der Lauf hat keine gespeicherten Seiten.' : 'Nur gespeicherte Crawler-Daten.', breite / 2, hoehe / 2 + 14);
    ctx.textAlign = 'start';
    return;
  }
  const t = transform(breite, hoehe);
  const bild = p => ({x: t.x + p.x * t.s, y: t.y + p.y * t.s});
  const nachId = new Map(daten.knoten.map(k => [k.id, k]));
  const opt = zustand.optionen;

  for(const k of daten.kanten){
    if(!zustand.sichtbar.has(k.von) || !zustand.sichtbar.has(k.nach)) continue;
    const ziel = nachId.get(k.nach);
    if(!opt.frontier && ziel?.status === 'wartend') continue;
    if(!opt.zitate && k.art === 'zitat') continue;
    const stil = FADEN[k.art] || FADEN.link;
    const a = bild(zustand.pos.get(k.von)), b = bild(zustand.pos.get(k.nach));
    const bogen = (streuung(k.von + k.nach) - 0.5) * (k.art === 'zitat' ? 10 : 22);
    const mx = (a.x + b.x) / 2 - (b.y - a.y) * bogen / 100, my = (a.y + b.y) / 2 + (b.x - a.x) * bogen / 100;
    ctx.strokeStyle = ziel?.status === 'wartend' ? 'rgba(143,184,255,.16)' : stil.farbe;
    ctx.lineWidth = stil.breite; ctx.setLineDash(stil.strich);
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(mx, my, b.x, b.y); ctx.stroke();
  }
  ctx.setLineDash([]);

  // Faden, der gerade gesponnen wird, und verblassender Saum der Spinne.
  const s = zustand.spinne;
  if(s.spur.length > 1){
    for(let i = 1; i < s.spur.length; i++){
      const alter = (zeit - s.spur[i].zeit) / 1000;
      const a = bild(s.spur[i - 1]), b = bild(s.spur[i]);
      ctx.strokeStyle = `rgba(230,237,243,${Math.max(0, 0.7 - alter * 0.7)})`;
      ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    }
  }

  const punkte = [];
  for(const k of daten.knoten){
    if(!zustand.sichtbar.has(k.id)) continue;
    if(!opt.frontier && k.status === 'wartend') continue;
    const p = bild(zustand.pos.get(k.id));
    const wartend = k.status === 'wartend' || k.status === 'in_arbeit';
    const r = wartend ? 1.8 : (k.tiefe === 0 ? 5.5 : 3.4);
    ctx.globalAlpha = wartend ? 0.45 : 1;
    ctx.fillStyle = knotenFarbe(k);
    ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
    if(k.duplikat_von){ ctx.strokeStyle = ctx.fillStyle; ctx.lineWidth = 1.2; ctx.stroke(); }
    else ctx.fill();
    ctx.globalAlpha = 1;
    if(zustand.auswahl === k.id){
      ctx.strokeStyle = '#5fe0c8'; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(p.x, p.y, r + 4, 0, Math.PI * 2); ctx.stroke();
    }
    punkte.push({id: k.id, x: p.x, y: p.y, r, k});
  }
  if(breite > 420) zeichneBeschriftungen(ctx, punkte, breite, hoehe);
  if(opt.spinne && (s.ziel || s.spur.length || zustand.sichtbar.size)){
    const p = bild(s);
    zeichneSpinne(ctx, p.x, p.y, s.phase, t.s);
  }
}

/* Wichtigste zuerst: Auswahl, Startseite, weitergeleitet, dann zuletzt
   abgerufen. Wartende Frontier-Seiten bekommen keinen Text (ausser Auswahl). */
function wichtigkeit(k){
  if(zustand.auswahl === k.id) return 0;
  if(k.tiefe === 0) return 1;
  if(k.weitergeleitet) return 2;
  return 3;
}

function zeichneBeschriftungen(ctx, punkte, breite, hoehe){
  const kandidaten = punkte
    .filter(p => zustand.auswahl === p.id || (p.k.status !== 'wartend' && p.k.status !== 'in_arbeit'))
    .sort((a, b) => wichtigkeit(a.k) - wichtigkeit(b.k) || (b.k.nr ?? -1) - (a.k.nr ?? -1))
    .map(p => ({id: p.id, x: p.x, y: p.y, r: p.r, text: kuerzen(kurzerName(p.k))}));
  ctx.font = '10px Geist, sans-serif';
  // Hindernisse sind nur abgerufene Seiten; die kleinen Frontier-Punkte darf Text überdecken.
  const hindernisse = punkte.filter(p => p.k.status !== 'wartend' && p.k.status !== 'in_arbeit');
  const kaesten = platziereBeschriftungen(kandidaten, hindernisse, t => ctx.measureText(t).width,
                                          breite, hoehe, Math.round(10 * Math.max(1, zustand.zoom)));
  for(const k of kaesten){
    const ausgewaehlt = k.id === zustand.auswahl;
    if(k.linie){
      ctx.strokeStyle = ausgewaehlt ? 'rgba(95,224,200,.6)' : 'rgba(230,237,243,.35)'; ctx.lineWidth = 0.8;
      ctx.beginPath(); ctx.moveTo(k.von.x, k.von.y); ctx.lineTo(k.linie.x, k.linie.y); ctx.stroke();
    }
    ctx.fillStyle = 'rgba(16,10,30,.82)';
    ctx.beginPath();
    if(ctx.roundRect) ctx.roundRect(k.x, k.y, k.b, k.h, 4); else ctx.rect(k.x, k.y, k.b, k.h);
    ctx.fill();
    ctx.strokeStyle = ausgewaehlt ? 'rgba(95,224,200,.7)' : 'rgba(143,184,255,.22)'; ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = ausgewaehlt ? '#5fe0c8' : 'rgba(230,237,243,.86)';
    ctx.fillText(k.text, k.x + 4, k.y + k.h - 4);
  }
}

function kurzerName(k){
  if(k.titel) return k.titel;
  try{ return decodeURIComponent(new URL(k.url).pathname.split('/').filter(Boolean).pop() || k.host); }
  catch{ return k.url; }
}

/* ---------- Texte, Zähler, Detail, Freigaben ---------- */
function zeichneTexte(){
  const daten = zustand.daten;
  const lauf = daten?.lauf;
  const z = lauf?.zaehler || {};
  $('#crawlerTag').textContent = zustand.fehler ? `Fehler: ${zustand.fehler}`
    : lauf ? `Lauf ${lauf.id} · ${lauf.status}` : 'kein Lauf';
  const auswahl = $('#crawlerLauf');
  if(auswahl && daten){
    const html = (daten.laeufe || []).map(l => `<option value="${l.id}"${l.id === lauf?.id ? ' selected' : ''}>Lauf ${l.id} · ${esc(l.status)}</option>`).join('')
      || '<option value="">Kein Lauf</option>';
    if(auswahl.dataset.html !== html){ auswahl.innerHTML = html; auswahl.dataset.html = html; }
  }
  $('#crawlerKpis').innerHTML = !lauf ? '' : [
    ['Status', esc(lauf.status), lauf.beendet_am ? 'beendet ' + kurzZeit(lauf.beendet_am) : 'gestartet ' + kurzZeit(lauf.gestartet_am)],
    ['Geholt', num(z.abgerufen ?? 0, 0), `${num(z.ok ?? 0, 0)} ok · ${num(z.fehler ?? 0, 0)} Fehler`],
    ['Frontier', num(z.wartend ?? 0, 0), 'noch wartend'],
    ['Fäden', num(daten.kanten.length, 0), `${num(daten.extern ?? 0, 0)} ohne Zielseite`],
    ['Routen', num(z.route_deterministic ?? 0, 0), `regelbasiert · ${num(z.route_human ?? 0, 0)} Mensch`],
    ['Freigaben', num(z.freigaben_offen ?? 0, 0), 'offen'],
    ['Kalibriert', daten.kalibriert ? 'ja' : 'nein', esc(daten.regel_version || '–')],
  ].map(q => `<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');
  $('#crawlerHinweis').textContent = zustand.fehler
    ? `Crawler-Netz nicht geladen: ${zustand.fehler}`
    : !lauf
      ? 'Noch kein Crawler-Lauf. «Recherche starten» startet nur den RSS-Spider; Crawler: python -m orakel crawler start'
    : `${num(daten.knoten.length, 0)} Seiten aus gespeicherten Daten${daten.gekuerzt ? ' (gekürzt)' : ''}.`
      + (lauf.status === 'laeuft' ? ' Lauf aktiv: neue Fäden erscheinen live.' : '');
  $('#crawlerCanvas')?.setAttribute('aria-label', zustand.fehler
    ? 'Crawler-Netz nicht geladen; die Daten konnten nicht abgerufen werden.'
    : lauf ? `Crawler-Netz von Lauf ${lauf.id}: ${daten.knoten.length} Seiten, ${daten.kanten.length} Fäden` : 'Kein Crawler-Netz');
  const fr = daten?.freigaben || [];
  $('#crawlerFreigaben').innerHTML = fr.length ? fr.map(f => `<div class="li"><span><b style="font-weight:400">#${f.id} · ${esc(f.frage)}</b>
    <small class="crawlerUrl">${esc(f.bezug)}</small><small>${esc(f.begruendung)}</small></span>
    <span class="pill w">p ${num(f.konfidenz, 2)}</span></div>`).join('')
    + '<div class="nacht-status">Beantworten: <code>python -m orakel crawler freigabe --id N --antwort ja|nein --von NAME</code></div>'
    : '<div class="empty">Keine offenen Freigaben.</div>';
  const abspielen = $('#crawlerAbspielen');
  if(abspielen) abspielen.disabled = !daten?.knoten?.length;
  const laufWahl = $('#crawlerLauf');
  if(laufWahl) laufWahl.disabled = !(daten?.laeufe || []).length;
  document.querySelectorAll('#spiderSteuerung [data-opt]').forEach(knopf => {
    const hatGraph = Boolean(daten?.knoten?.length);
    const an = Boolean(zustand.optionen[knopf.dataset.opt]);
    knopf.disabled = !hatGraph;
    knopf.classList.toggle('on', hatGraph && an);
    knopf.setAttribute('aria-pressed', String(hatGraph && an));
  });
  zeichneDetail();
}

function zeichneDetail(){
  const ziel = $('#crawlerDetail');
  if(!ziel) return;
  const k = zustand.daten?.knoten.find(x => x.id === zustand.auswahl);
  if(!k){
    ziel.innerHTML = zustand.fehler
      ? `<div class="empty">Crawler-Netz nicht geladen: ${esc(zustand.fehler)}</div>`
      : zustand.daten?.knoten?.length
      ? '<div class="empty">Knoten anklicken für Details.</div>'
      : zustand.daten?.lauf
        ? '<div class="empty">Dieser Lauf hat keine Seiten.</div>'
        : '<div class="empty">Kein Crawler-Lauf gespeichert.</div>';
    return;
  }
  const kanten = zustand.daten.kanten;
  ziel.innerHTML = `<div class="li"><span><b style="font-weight:400">${esc(kurzerName(k))}</b>
    <small class="crawlerUrl"><a href="${esc(k.url)}" target="_blank" rel="noopener noreferrer">${esc(k.url)}</a></small>
    <small>Status ${esc(k.status)}${k.grund ? ' · ' + esc(k.grund) : ''} · Tiefe ${k.tiefe} · Priorität ${num(k.prioritaet, 3)}</small>
    <small>${k.zeichenzahl != null ? num(k.zeichenzahl, 0) + ' Zeichen · ' : ''}${esc(k.sprache || 'Sprache –')} · Daten: ${esc(k.daten || '–')}
    · ${kanten.filter(x => x.von === k.id).length} ausgehend · ${kanten.filter(x => x.nach === k.id).length} eingehend</small>
    <small>${k.weitergeleitet ? `Weitergeleitet an ${esc(k.abteilung)} (${esc(k.weitergeleitet)})` : 'Nicht weitergeleitet'}</small></span></div>`;
}

/* ---------- Bedienung ---------- */
function canvasPunkt(ereignis){
  const r = $('#crawlerCanvas').getBoundingClientRect();
  return {x: ereignis.clientX - r.left, y: ereignis.clientY - r.top};
}

function knotenBei(punkt){
  const canvas = $('#crawlerCanvas');
  const t = transform((canvas.clientWidth || 320), 420);
  let bester = null, abstand = 14;
  for(const k of zustand.daten?.knoten || []){
    if(!zustand.sichtbar.has(k.id)) continue;
    const p = zustand.pos.get(k.id);
    const d = Math.hypot(t.x + p.x * t.s - punkt.x, t.y + p.y * t.s - punkt.y);
    if(d < abstand){ abstand = d; bester = k.id; }
  }
  return bester;
}

let verbunden = false;
function verbinde(){
  if(verbunden || !$('#crawlerCanvas')) return;
  verbunden = true;
  const canvas = $('#crawlerCanvas');
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    zustand.zoom = Math.min(8, Math.max(0.2, zustand.zoom * (e.deltaY < 0 ? 1.15 : 1 / 1.15)));
    zeichneRahmen();
  }, {passive: false});
  canvas.addEventListener('pointerdown', e => { zustand.zieht = {start: canvasPunkt(e), basis: {...zustand.verschiebung}, bewegt: false}; });
  canvas.addEventListener('pointermove', e => {
    if(!zustand.zieht) return;
    const p = canvasPunkt(e), z = zustand.zieht;
    if(Math.hypot(p.x - z.start.x, p.y - z.start.y) > 3) z.bewegt = true;
    zustand.verschiebung = {x: z.basis.x + p.x - z.start.x, y: z.basis.y + p.y - z.start.y};
    if(z.bewegt) zeichneRahmen();
  });
  canvas.addEventListener('pointerup', e => {
    const z = zustand.zieht; zustand.zieht = null;
    if(z && !z.bewegt){ zustand.auswahl = knotenBei(canvasPunkt(e)); zeichneRahmen(); }
  });
  $('#crawlerAbspielen')?.addEventListener('click', abspielen);
  // «Neu» teilt sich Crawler-Netz und Textlauf; beide Module binden den Knopf.
  $('#spiderNeu')?.addEventListener('click', ladeCrawlerNetz);
  $('#crawlerLauf')?.addEventListener('change', e => { zustand.laufId = Number(e.target.value) || null; ladeCrawlerNetz(); });
  document.querySelectorAll('#spiderSteuerung [data-opt]').forEach(knopf => {
    knopf.addEventListener('click', () => {
      const name = knopf.dataset.opt;
      zustand.optionen[name] = !zustand.optionen[name];
      knopf.classList.toggle('on', zustand.optionen[name]);
      knopf.setAttribute('aria-pressed', String(zustand.optionen[name]));
      zeichneRahmen();
    });
  });
  window.addEventListener('resize', () => zeichneRahmen());
}

function renderCrawlerNetz(){
  verbinde();
  ladeCrawlerNetz();
}

export { renderCrawlerNetz, uebernehmen as _uebernehmenFuerTests };
