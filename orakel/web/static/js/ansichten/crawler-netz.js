/* Crawler-Netz in #/spider: Seiten als Knoten, Verweise als Fäden, eine Spinne
   am aktiven Knoten. Daten nur aus GET /api/spider/crawler (gespeicherter Stand);
   läuft ein Lauf, wird alle 2,5 s nachgeladen und neue Fäden werden gesponnen.
   «Abspielen» spinnt einen gespeicherten Lauf in Abrufreihenfolge nach.
   Bei prefers-reduced-motion gibt es keine Animation. */
import { $, esc, kurzZeit, num } from '../kern/helfer.js?v=197';
import { beschriftungName, platziereBeschriftungen } from './crawler-beschriftung.js?v=197';
import { SPINNE, NETZ_FARBEN, zeichneMetallspinne, zeichneNetzLeer } from './spinne.js?v=197';

const FPS = 30, SPINNDAUER = 220, ABSTAND_ABSPIELEN = 260, NACHLADEN_MS = 2500;
/* Gleiche Farben wie die Spinne: Silber/Stahl, Rot, Cyan und Türkis. */
const FARBE = {
  uebernehmen: SPINNE.tuerkis, offen: SPINNE.silber, verwerfen: SPINNE.stahlDunkel,
  fehler: SPINNE.rot, uebersprungen: SPINNE.stahlDunkel, weiterleitung: SPINNE.rotHell,
  ok: SPINNE.cyan, wartend: SPINNE.stahl,
};
const FADEN = {
  link: {farbe: NETZ_FARBEN.kante, breite: 0.9, strich: []},
  zitat: {farbe: 'rgba(56,232,255,.8)', breite: 1.5, strich: []},
  canonical: {farbe: 'rgba(232,237,245,.6)', breite: 1.0, strich: [4, 3]},
  weiterleitung: {farbe: 'rgba(225,29,58,.66)', breite: 1.1, strich: [1, 3]},
};
const FOKUS_HOEHE = 260;

const zustand = {
  daten: null, laufId: null, pos: new Map(), sichtbar: new Set(), warteschlange: [],
  animation: null, spinne: {x: 0, y: 0, ziel: null, phase: 0, spur: []},
  zoom: 1, verschiebung: {x: 0, y: 0}, zieht: null, auswahl: null, hover: null,
  optionen: {spinne: true, zitate: true, frontier: true}, timer: null, letzterFrame: 0,
  fokusPos: new Map(), fokusMitte: null, fehler: null,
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
  zeichneTexte();
  zeichneRahmen();
  // Auch der Leerzustand zeigt die Spinne im Web und bewegt sie leicht.
  if(!zustand.daten?.knoten?.length || zustand.optionen.spinne) starteAnimation();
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
  if(daten.knoten?.length) starteAnimation();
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
    const sichtbar = !$('#v-spider')?.hidden && !$('#crawlerPanel')?.closest('[hidden]');
    const leer = !zustand.daten?.knoten?.length;
    const ruhend = !zustand.warteschlange.length && !zustand.spinne.ziel && !zustand.spinne.spur.length;
    if(ruhend && (!sichtbar || ruhig())){
      cancelAnimationFrame(zustand.animation);
      zustand.animation = null;
      return;
    }
    if(ruhend && leer){ zeichneRahmen(zeit); return; }
    if(ruhend && (!zustand.optionen.spinne || !zustand.daten?.knoten?.length)){
      cancelAnimationFrame(zustand.animation);
      zustand.animation = null;
      return;
    }
    if(ruhend) zustand.spinne.phase += 0.05;
    weiterspinnen(zeit);
    zeichneRahmen(zeit);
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
  zeichneMetallspinne(ctx, x, y, {phase, s: Math.max(0.95, Math.min(1.9, s * 1.1)), ruhend: ruhig()});
}

function zeichneRahmen(zeit = performance.now()){
  const canvas = $('#crawlerCanvas');
  if(!canvas) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const breite = (canvas.clientWidth || 320), hoehe = 420;
  if(canvas.width !== Math.round(breite * dpr) || canvas.height !== Math.round(hoehe * dpr)){
    canvas.width = Math.round(breite * dpr); canvas.height = Math.round(hoehe * dpr);
  }
  const ctx = canvas.getContext('2d');
  if(!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, breite, hoehe);
  const daten = zustand.daten;
  if(!daten?.knoten?.length){
    const hatLauf = Boolean(daten?.lauf);
    const titel = zustand.fehler ? 'NETZ NICHT GELADEN'
      : hatLauf ? 'LAUF OHNE SEITEN' : 'KEIN CRAWLER-LAUF';
    const text = zustand.fehler ? 'Daten konnten nicht geladen werden.'
      : hatLauf ? 'Der Lauf hat keine gespeicherten Seiten.'
      : 'Nur gespeicherte Crawler-Daten.\nEin Lauf startet mit: python -m orakel crawler start';
    zeichneNetzLeer(ctx, breite, hoehe, titel, text, zeit * 0.001);
    zeichneFokus(zeit);
    return;
  }
  const bg = ctx.createRadialGradient(breite/2, hoehe/2, 16, breite/2, hoehe/2, Math.max(breite, hoehe) * 0.7);
  bg.addColorStop(0, '#111624');
  bg.addColorStop(0.6, '#0c0f18');
  bg.addColorStop(1, '#07080d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, breite, hoehe);
  const t = transform(breite, hoehe);
  const bild = p => ({x: t.x + p.x * t.s, y: t.y + p.y * t.s});
  const nachId = new Map(daten.knoten.map(k => [k.id, k]));
  const opt = zustand.optionen;
  const fokus = zustand.hover || zustand.auswahl;
  const nachbarn = new Set();
  if(fokus){
    nachbarn.add(fokus);
    for(const k of daten.kanten){
      if(k.von === fokus) nachbarn.add(k.nach);
      if(k.nach === fokus) nachbarn.add(k.von);
    }
  }

  for(const k of daten.kanten){
    if(!zustand.sichtbar.has(k.von) || !zustand.sichtbar.has(k.nach)) continue;
    const ziel = nachId.get(k.nach);
    if(!opt.frontier && ziel?.status === 'wartend') continue;
    if(!opt.zitate && k.art === 'zitat') continue;
    const stil = FADEN[k.art] || FADEN.link;
    const a = bild(zustand.pos.get(k.von)), b = bild(zustand.pos.get(k.nach));
    const bogen = (streuung(k.von + k.nach) - 0.5) * (k.art === 'zitat' ? 10 : 22);
    const mx = (a.x + b.x) / 2 - (b.y - a.y) * bogen / 100, my = (a.y + b.y) / 2 + (b.x - a.x) * bogen / 100;
    const aktiv = fokus && (k.von === fokus || k.nach === fokus);
    if(fokus && !aktiv) ctx.globalAlpha = 0.13;
    ctx.strokeStyle = aktiv ? NETZ_FARBEN.kanteAktiv
      : (ziel?.status === 'wartend' ? 'rgba(154,166,186,.32)' : stil.farbe);
    ctx.lineWidth = aktiv ? stil.breite + 1 : stil.breite;
    ctx.setLineDash(stil.strich);
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(mx, my, b.x, b.y); ctx.stroke();
    ctx.globalAlpha = 1;
    if(aktiv){
      ctx.fillStyle = SPINNE.cyanHell;
      ctx.beginPath(); ctx.arc(mx, my, 2.2, 0, Math.PI * 2); ctx.fill();
    }
  }
  ctx.setLineDash([]);

  // Faden, der gerade gesponnen wird, und verblassender Saum der Spinne.
  const s = zustand.spinne;
  if(s.spur.length > 1){
    for(let i = 1; i < s.spur.length; i++){
      const alter = (zeit - s.spur[i].zeit) / 1000;
      const a = bild(s.spur[i - 1]), b = bild(s.spur[i]);
      ctx.strokeStyle = `rgba(232,237,245,${Math.max(0, 0.75 - alter * 0.7)})`;
      ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    }
  }

  const punkte = [];
  for(const k of daten.knoten){
    if(!zustand.sichtbar.has(k.id)) continue;
    if(!opt.frontier && k.status === 'wartend') continue;
    const p = bild(zustand.pos.get(k.id));
    const wartend = k.status === 'wartend' || k.status === 'in_arbeit';
    const istHover = k.id === zustand.hover;
    const istAuswahl = k.id === zustand.auswahl;
    const start = k.tiefe === 0;
    const r = wartend ? 2.2 : (start ? 7 : 4.4);
    const farbe = start ? FARBE.ok : knotenFarbe(k);
    const gedimmt = fokus && !nachbarn.has(k.id);
    ctx.save();
    if(gedimmt) ctx.globalAlpha = 0.24;
    else if(wartend) ctx.globalAlpha = 0.55;
    ctx.shadowColor = farbe;
    ctx.shadowBlur = istHover ? 20 : istAuswahl ? 14 : (wartend ? 0 : 7);
    ctx.fillStyle = farbe;
    ctx.beginPath(); ctx.arc(p.x, p.y, istHover ? r + 1.5 : r, 0, Math.PI * 2);
    if(k.duplikat_von){ ctx.strokeStyle = farbe; ctx.lineWidth = 1.3; ctx.stroke(); }
    else ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = start ? SPINNE.silber : 'rgba(11,13,21,.88)';
    ctx.lineWidth = start ? 2 : 1.2;
    if(!k.duplikat_von) ctx.stroke();
    if(istHover || istAuswahl){
      ctx.strokeStyle = istHover ? SPINNE.cyanHell : SPINNE.cyan;
      ctx.lineWidth = istHover ? 2.2 : 1.7;
      ctx.beginPath(); ctx.arc(p.x, p.y, r + (istHover ? 6 : 4.5), 0, Math.PI * 2); ctx.stroke();
    }
    ctx.restore();
    punkte.push({id: k.id, x: p.x, y: p.y, r, k});
  }
  let spinneP = null;
  if(opt.spinne && (s.ziel || s.spur.length || zustand.sichtbar.size)) spinneP = bild(s);
  if(breite > 340) zeichneBeschriftungen(ctx, punkte, breite, hoehe, spinneP);
  if(spinneP) zeichneSpinne(ctx, spinneP.x, spinneP.y, s.phase, t.s);
  zeichneFokus(zeit);
}

/* Wichtigste zuerst: Auswahl, Startseite, weitergeleitet, dann zuletzt
   abgerufen. Wartende Frontier-Seiten bekommen keinen Text (ausser Auswahl). */
function wichtigkeit(k){
  if(zustand.hover === k.id) return -1;
  if(zustand.auswahl === k.id) return 0;
  if(k.tiefe === 0) return 1;
  if(k.weitergeleitet) return 2;
  return 3;
}

function zeichneBeschriftungen(ctx, punkte, breite, hoehe, spinneP = null){
  const sichtbar = punkte.filter(p => p.k.status !== 'wartend' && p.k.status !== 'in_arbeit');
  const zoom = zustand.zoom;
  const fokus = zustand.hover || zustand.auswahl;
  const nachbarn = new Set();
  if(fokus){
    for(const kante of zustand.daten.kanten){
      if(kante.von === fokus) nachbarn.add(kante.nach);
      if(kante.nach === fokus) nachbarn.add(kante.von);
    }
  }
  const alle = sichtbar.length <= 24;
  const zeigenAlle = zoom >= 1.35;
  const kandidaten = punkte
    .filter(p => {
      const istFokus = p.id === zustand.hover || p.id === zustand.auswahl;
      const wartend = p.k.status === 'wartend' || p.k.status === 'in_arbeit';
      if(istFokus) return true;
      if(wartend) return false;
      if(zeigenAlle || alle) return true;
      if(nachbarn.has(p.id) && zoom >= 1.25) return true;
      return false;
    })
    .sort((a, b) => {
      const rang = p => p.id === zustand.hover ? -2 : p.id === zustand.auswahl ? -1 : wichtigkeit(p.k);
      return rang(a) - rang(b) || (b.k.nr ?? -1) - (a.k.nr ?? -1);
    })
    .map(p => ({id: p.id, x: p.x, y: p.y, r: p.r, text: beschriftungName(kurzerName(p.k))}));
  if(!kandidaten.length) return;
  ctx.font = '12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
  // Hindernisse sind abgerufene Seiten und die Spinne selbst; die kleinen
  // Frontier-Punkte darf Text nicht verdecken, sie bekommen keinen Text.
  const hindernisse = sichtbar.map(p => ({x: p.x, y: p.y, r: p.r}));
  if(spinneP) hindernisse.push({x: spinneP.x, y: spinneP.y, r: 38});
  const max = zeigenAlle ? Math.round(18 * Math.max(1, Math.min(1.6, zoom))) : (alle ? 10 : 2);
  const kaesten = platziereBeschriftungen(kandidaten, hindernisse, t => ctx.measureText(t).width,
                                          breite, hoehe, max);
  for(const k of kaesten){
    const ausgewaehlt = k.id === zustand.auswahl || k.id === zustand.hover;
    if(k.linie){
      ctx.strokeStyle = ausgewaehlt ? 'rgba(56,232,255,.7)' : 'rgba(232,237,245,.35)'; ctx.lineWidth = 0.8;
      ctx.beginPath(); ctx.moveTo(k.von.x, k.von.y); ctx.lineTo(k.linie.x, k.linie.y); ctx.stroke();
    }
    ctx.fillStyle = NETZ_FARBEN.labelBg;
    ctx.beginPath();
    if(ctx.roundRect) ctx.roundRect(k.x, k.y, k.b, k.h, 4); else ctx.rect(k.x, k.y, k.b, k.h);
    ctx.fill();
    ctx.strokeStyle = ausgewaehlt ? 'rgba(56,232,255,.8)' : 'rgba(154,166,186,.28)'; ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = ausgewaehlt ? '#ffffff' : SPINNE.silber;
    if(ausgewaehlt) ctx.font = '600 12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
    else ctx.font = '12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
    ctx.fillText(k.text, k.x + 4, k.y + k.h - 4);
  }
}

/* ---------- Fokus-Ausschnitt: große Spinne am aktiven Knoten ---------- */
function fokusKnoten(daten){
  if(!daten?.knoten?.length) return null;
  const gesucht = zustand.auswahl;
  let k = gesucht ? daten.knoten.find(x => x.id === gesucht) : null;
  if(!k) k = daten.knoten.find(x => x.id === zustand.spinne?.ziel?.id) || aktiverKnoten(daten);
  return k || daten.knoten[0];
}

function fokusNachbarn(daten, k){
  const ids = new Set();
  for(const e of daten.kanten || []){
    if(e.von === k.id) ids.add(e.nach);
    else if(e.nach === k.id) ids.add(e.von);
  }
  ids.delete(k.id);
  return [...ids].map(id => daten.knoten.find(x => x.id === id)).filter(Boolean)
    .sort((a, b) => (a.nr ?? 1e9) - (b.nr ?? 1e9));
}

function kantenArt(daten, a, b){
  for(const e of daten.kanten || []){
    if((e.von === a && e.nach === b) || (e.von === b && e.nach === a)) return e.art;
  }
  return 'link';
}

function zeichneFokus(zeit = performance.now()){
  const canvas = $('#crawlerFokusCanvas');
  if(!canvas) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const breite = Math.max(240, canvas.clientWidth || 640);
  const hoehe = FOKUS_HOEHE;
  if(canvas.width !== Math.round(breite * dpr) || canvas.height !== Math.round(hoehe * dpr)){
    canvas.width = Math.round(breite * dpr); canvas.height = Math.round(hoehe * dpr);
  }
  const ctx = canvas.getContext('2d');
  if(!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, breite, hoehe);
  zustand.fokusPos.clear();
  zustand.fokusMitte = null;
  const daten = zustand.daten;
  if(!daten?.knoten?.length){
    const hatLauf = Boolean(daten?.lauf);
    const titel = zustand.fehler ? 'NETZ NICHT GELADEN'
      : hatLauf ? 'LAUF OHNE SEITEN' : 'KEIN CRAWLER-LAUF';
    const text = zustand.fehler ? 'Daten konnten nicht geladen werden.'
      : hatLauf ? 'Der Lauf hat keine gespeicherten Seiten.'
      : 'Nur gespeicherte Crawler-Daten.';
    zeichneNetzLeer(ctx, breite, hoehe, titel, text, zeit * 0.001);
    const tag = $('#crawlerFokusTag');
    if(tag) tag.textContent = 'kein Knoten';
    return;
  }
  const k = fokusKnoten(daten);
  if(!k) return;
  const nachbarn = fokusNachbarn(daten, k);
  const liste = nachbarn.slice(0, 16);
  const bg = ctx.createRadialGradient(breite / 2, hoehe / 2, 18, breite / 2, hoehe / 2, Math.max(breite, hoehe) * 0.7);
  bg.addColorStop(0, '#111624'); bg.addColorStop(0.6, '#0c0f18'); bg.addColorStop(1, '#07080d');
  ctx.fillStyle = bg; ctx.fillRect(0, 0, breite, hoehe);
  const cx = breite / 2, cy = hoehe / 2;
  const rx = Math.max(118, Math.min(breite * 0.31, 330));
  const ry = Math.max(62, Math.min(hoehe * 0.34, 86));
  // Ruhiger Web-Ring hinter der Spinne.
  ctx.save();
  ctx.strokeStyle = 'rgba(154,166,186,.14)'; ctx.lineWidth = 1;
  for(let i = 0; i < 16; i++){
    const a = (i / 16) * Math.PI * 2;
    ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * 54, cy + Math.sin(a) * 42);
    ctx.lineTo(cx + Math.cos(a) * rx * 0.94, cy + Math.sin(a) * ry * 0.94); ctx.stroke();
  }
  ctx.strokeStyle = 'rgba(154,166,186,.1)';
  ctx.beginPath(); ctx.ellipse(cx, cy, 92, 66, 0, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath(); ctx.ellipse(cx, cy, rx * 0.78, ry * 0.86, 0, 0, Math.PI * 2); ctx.stroke();
  ctx.restore();
  const hoverId = zustand.hover || zustand.auswahl || null;
  const posMap = new Map();
  liste.forEach((n, i) => {
    const winkel = -Math.PI / 2 + (i / Math.max(1, liste.length)) * Math.PI * 2;
    const wobble = 1 + (streuung(n.id) - 0.5) * 0.12;
    posMap.set(n.id, {x: cx + Math.cos(winkel) * rx * wobble, y: cy + Math.sin(winkel) * ry * wobble, k: n});
  });
  for(const n of liste){
    const p = posMap.get(n.id);
    const stil = FADEN[kantenArt(daten, k.id, n.id)] || FADEN.link;
    const aktiv = hoverId === n.id || hoverId === k.id;
    ctx.strokeStyle = aktiv ? NETZ_FARBEN.kanteAktiv : stil.farbe;
    ctx.lineWidth = aktiv ? stil.breite + 1.3 : stil.breite;
    ctx.setLineDash(stil.strich);
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(p.x, p.y); ctx.stroke();
    if(aktiv){
      ctx.setLineDash([]);
      ctx.fillStyle = SPINNE.cyanHell;
      ctx.beginPath(); ctx.arc((cx + p.x) / 2, (cy + p.y) / 2, 2.4, 0, Math.PI * 2); ctx.fill();
    }
  }
  ctx.setLineDash([]);
  for(const n of liste){
    const p = posMap.get(n.id);
    const farbe = knotenFarbe(n);
    const istHover = hoverId === n.id;
    ctx.save();
    ctx.shadowColor = farbe;
    ctx.shadowBlur = istHover ? 16 : 7;
    ctx.fillStyle = farbe;
    ctx.beginPath(); ctx.arc(p.x, p.y, istHover ? 8.5 : 6.5, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = 'rgba(11,13,21,.88)'; ctx.lineWidth = 1.2; ctx.stroke();
    if(istHover){
      ctx.strokeStyle = SPINNE.cyanHell; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(p.x, p.y, 12, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.restore();
    zustand.fokusPos.set(n.id, {x: p.x, y: p.y, r: 16, k: n});
  }
  zustand.fokusMitte = {x: cx, y: cy, r: 92, k};
  if(zustand.optionen.spinne){
    // Große Metallspinne, gut sichtbar über den Verbindungen.
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(1.28, 1.28);
    zeichneMetallspinne(ctx, 0, 0, {phase: ruhig() ? 0.4 : zustand.spinne.phase, s: 2.1, ruhend: ruhig()});
    ctx.restore();
  }else{
    const farbe = k.tiefe === 0 ? FARBE.ok : knotenFarbe(k);
    ctx.save(); ctx.shadowColor = farbe; ctx.shadowBlur = 16; ctx.fillStyle = farbe;
    ctx.beginPath(); ctx.arc(cx, cy, 11, 0, Math.PI * 2); ctx.fill();
    if(k.tiefe === 0){ ctx.shadowBlur = 0; ctx.strokeStyle = SPINNE.silber; ctx.lineWidth = 2; ctx.stroke(); }
    ctx.restore();
  }
  const kontext = hoverId && (posMap.has(hoverId) || hoverId === k.id)
    ? (hoverId === k.id ? k : posMap.get(hoverId).k) : k;
  const tag = $('#crawlerFokusTag');
  if(tag){
    const text = anzeigeName(kontext);
    if(tag.textContent !== text) tag.textContent = text;
    tag.title = text;
  }
  const hinweis = $('#crawlerFokusHinweis');
  if(hinweis){
    const seiten = nachbarn.length > liste.length
      ? `${liste.length} von ${nachbarn.length} Nachbarseiten`
      : `${liste.length} ${liste.length === 1 ? 'Nachbarseite' : 'Nachbarseiten'}`;
    const text = `${anzeigeName(k)} · ${seiten} dargestellt. Zeiger auf einen Punkt hebt seine Verbindung hervor; Namen stehen im Tooltip.`;
    if(hinweis.textContent !== text) hinweis.textContent = text;
  }
  canvas.setAttribute('aria-label', `Große Spinne am Knoten ${anzeigeName(k)} mit ${nachbarn.length} Nachbarseiten.`);
}

function kurzerName(k){
  if(k.titel) return k.titel;
  try{ return decodeURIComponent(new URL(k.url).pathname.split('/').filter(Boolean).pop() || k.host); }
  catch{ return k.url; }
}

function anzeigeName(k){
  return beschriftungName(kurzerName(k)) || 'Knoten';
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
  const canvas = $('#crawlerCanvas');
  const r = canvas.getBoundingClientRect();
  const sx = r.width ? (canvas.clientWidth || 320) / r.width : 1;
  const sy = r.height ? 420 / r.height : 1;
  return {x: (ereignis.clientX - r.left) * sx, y: (ereignis.clientY - r.top) * sy};
}

function zeigeCrawlerTip(id, ereignis){
  const tip = $('#crawlerTip'), canvas = $('#crawlerCanvas');
  if(!tip || !canvas) return;
  const k = id ? (zustand.daten?.knoten || []).find(x => x.id === id) : null;
  if(!k){ tip.hidden = true; return; }
  const kanten = zustand.daten?.kanten || [];
  const ausgehend = kanten.filter(x => x.von === k.id).length;
  const eingehend = kanten.filter(x => x.nach === k.id).length;
  tip.innerHTML = `<b>${esc(anzeigeName(k))}</b><span>${esc(k.status)} · Tiefe ${esc(k.tiefe)} · ${ausgehend} ausgehend · ${eingehend} eingehend</span>`;
  if(!ereignis){ tip.hidden = true; return; }
  const wrap = canvas.parentElement;
  if(!wrap) return;
  tip.hidden = false;
  const wr = wrap.getBoundingClientRect();
  const x = ereignis.clientX - wr.left, y = ereignis.clientY - wr.top;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  tip.style.left = Math.max(4, Math.min(wr.width - tw - 4, x + 14)) + 'px';
  tip.style.top = Math.max(4, Math.min(wr.height - th - 4, y + 14)) + 'px';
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

function fokusPunkt(ereignis){
  const canvas = $('#crawlerFokusCanvas');
  const r = canvas.getBoundingClientRect();
  const sx = r.width ? (canvas.clientWidth || 640) / r.width : 1;
  const sy = r.height ? FOKUS_HOEHE / r.height : 1;
  return {x: (ereignis.clientX - r.left) * sx, y: (ereignis.clientY - r.top) * sy};
}

function fokusKnotenBei(punkt){
  let bester = null, abstand = 22;
  for(const [id, eintrag] of zustand.fokusPos){
    const d = Math.hypot(eintrag.x - punkt.x, eintrag.y - punkt.y);
    if(d <= eintrag.r && d < abstand){ abstand = d; bester = id; }
  }
  if(bester) return bester;
  const m = zustand.fokusMitte;
  if(m && Math.hypot(m.x - punkt.x, m.y - punkt.y) <= m.r) return m.k.id;
  return null;
}

function zeigeFokusTip(id, ereignis){
  const tip = $('#crawlerFokusTip'), canvas = $('#crawlerFokusCanvas');
  if(!tip || !canvas) return;
  const k = id ? (zustand.daten?.knoten || []).find(x => x.id === id) : null;
  if(!k){ tip.hidden = true; return; }
  const kanten = zustand.daten?.kanten || [];
  const ausgehend = kanten.filter(x => x.von === k.id).length;
  const eingehend = kanten.filter(x => x.nach === k.id).length;
  tip.innerHTML = `<b>${esc(anzeigeName(k))}</b><span>${esc(k.status)} · Tiefe ${esc(k.tiefe)} · ${ausgehend} ausgehend · ${eingehend} eingehend</span>`;
  if(!ereignis){ tip.hidden = true; return; }
  const wrap = canvas.parentElement;
  if(!wrap) return;
  tip.hidden = false;
  const wr = wrap.getBoundingClientRect();
  const x = ereignis.clientX - wr.left, y = ereignis.clientY - wr.top;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  tip.style.left = Math.max(4, Math.min(wr.width - tw - 4, x + 14)) + 'px';
  tip.style.top = Math.max(4, Math.min(wr.height - th - 4, y + 14)) + 'px';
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
  canvas.addEventListener('pointerdown', e => { zustand.zieht = {start: canvasPunkt(e), basis: {...zustand.verschiebung}, bewegt: false}; zeigeCrawlerTip(null); });
  canvas.addEventListener('pointermove', e => {
    if(zustand.zieht){
      const p = canvasPunkt(e), z = zustand.zieht;
      if(Math.hypot(p.x - z.start.x, p.y - z.start.y) > 3) z.bewegt = true;
      zustand.verschiebung = {x: z.basis.x + p.x - z.start.x, y: z.basis.y + p.y - z.start.y};
      if(z.bewegt){ zustand.hover = null; zeigeCrawlerTip(null); zeichneRahmen(); }
      return;
    }
    if(e.pointerType === 'touch') return;
    const id = knotenBei(canvasPunkt(e));
    if(id !== zustand.hover){
      zustand.hover = id;
      canvas.style.cursor = id ? 'pointer' : 'grab';
      zeichneRahmen();
    }
    zeigeCrawlerTip(id, e);
  });
  canvas.addEventListener('pointerleave', () => {
    if(zustand.hover !== null){ zustand.hover = null; zeichneRahmen(); }
    canvas.style.cursor = 'grab';
    zeigeCrawlerTip(null);
  });
  canvas.addEventListener('pointerup', e => {
    const z = zustand.zieht; zustand.zieht = null;
    if(z && !z.bewegt){
      const vorher = zustand.auswahl;
      zustand.auswahl = knotenBei(canvasPunkt(e));
      zustand.hover = null;
      zeigeCrawlerTip(null);
      if(vorher !== zustand.auswahl) zeichneDetail();
      zeichneRahmen();
    }
  });
  const fokusCanvas = $('#crawlerFokusCanvas');
  if(fokusCanvas){
    fokusCanvas.addEventListener('pointermove', e => {
      if(e.pointerType === 'touch') return;
      const id = fokusKnotenBei(fokusPunkt(e));
      if(id !== zustand.hover){
        zustand.hover = id;
        fokusCanvas.style.cursor = id ? 'pointer' : 'default';
        zeichneRahmen();
      }
      zeigeFokusTip(id, e);
    });
    fokusCanvas.addEventListener('pointerleave', () => {
      if(zustand.hover !== null){ zustand.hover = null; zeichneRahmen(); }
      fokusCanvas.style.cursor = 'default';
      zeigeFokusTip(null);
    });
    fokusCanvas.addEventListener('pointerdown', e => {
      const id = fokusKnotenBei(fokusPunkt(e));
      if(!id) return;
      zustand.auswahl = id;
      zustand.hover = id;
      zeichneDetail();
      zeichneRahmen();
      zeigeFokusTip(id, e);
    });
  }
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
