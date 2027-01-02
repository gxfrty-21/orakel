/* Spider: Quellen, Claims, Nachtbetrieb, Graph und Kalibrierung. */
import { R, lade } from '../kern/daten.js?v=197';
import { $, esc, kurzZeit, num, pct } from '../kern/helfer.js?v=197';
import { renderCrawlerNetz } from './crawler-netz.js?v=197';
import { renderTextlauf } from './crawler-textlauf.js?v=197';
import { beschriftungName, platziereBeschriftungen } from './crawler-beschriftung.js?v=197';
import { zeichneNetzLeer, SPINNE, NETZ_FARBEN } from './spinne.js?v=197';

let nachtDaten = null, nachtFehler = null;
let graphWindow = '7d', graphDaten = null, kalibrierungDaten = null;

/* ---------- Unteransichten ---------- */
/* Vier Reiter in derselben Ansicht; kein neuer Menüpunkt. Kennzahlen und
   Quellen-Netz stehen im Überblick, der Crawler mit Freigaben und Textlauf
   getrennt, Analyse und Aufträge je für sich. Reihenfolge und Ziel stehen im
   Markup (data-spider-tab, aria-controls) – keine zweite Liste zu pflegen. */
let aktiverReiter = 'ueberblick';

const reiterKnoepfe = () => [...document.querySelectorAll('#spiderTabs [data-spider-tab]')];

function zeigeSpiderReiter(name){
  const knoepfe = reiterKnoepfe();
  const knopf = knoepfe.find(k => k.dataset.spiderTab === name) || knoepfe[0];
  if(!knopf) return;
  aktiverReiter = knopf.dataset.spiderTab;
  for(const k of knoepfe){
    const aktiv = k === knopf;
    k.classList.toggle('on', aktiv);
    k.setAttribute('aria-selected', String(aktiv));
    k.tabIndex = aktiv ? 0 : -1;
  }
  const panel = document.getElementById(knopf.getAttribute('aria-controls'));
  for(const reiter of document.querySelectorAll('#v-spider .spider-reiter')) reiter.hidden = reiter !== panel;
  // Canvas-Inhalte entstehen erst im sichtbaren Reiter; vorher hätte der
  // Zeichenbereich die Breite 0.
  if(aktiverReiter === 'crawler'){
    stoppeNetzLeer();
    renderCrawlerNetz();
    renderTextlauf();
  } else if(aktiverReiter === 'ueberblick'){
    zeichneNetzCanvas();
    starteNetzLeer();
  } else {
    stoppeNetzLeer();
  }
}

function verdrahteReiter(){
  const leiste = $('#spiderTabs');
  if(!leiste || leiste.dataset.gebunden) return;
  leiste.dataset.gebunden = '1';
  leiste.addEventListener('click', e => {
    const knopf = e.target.closest('[data-spider-tab]');
    if(knopf) zeigeSpiderReiter(knopf.dataset.spiderTab);
  });
  // Pfeiltasten wie bei einer Reiterleiste üblich; der Fokus bleibt sichtbar.
  leiste.addEventListener('keydown', e => {
    const knoepfe = reiterKnoepfe();
    const stelle = knoepfe.indexOf(e.target.closest('[data-spider-tab]'));
    if(stelle < 0) return;
    const schritt = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    const ziel = schritt ? knoepfe[(stelle + schritt + knoepfe.length) % knoepfe.length]
      : e.key === 'Home' ? knoepfe[0]
      : e.key === 'End' ? knoepfe[knoepfe.length - 1]
      : null;
    if(!ziel) return;
    e.preventDefault();
    zeigeSpiderReiter(ziel.dataset.spiderTab);
    ziel.focus();
  });
}

async function ladeNacht(){
  if(!$('#nachtKpis')) return;
  try {
    const r = await fetch('/api/nexus/status', {cache:'no-store'});
    if(!r.ok) throw new Error('HTTP ' + r.status);
    nachtDaten = await r.json();
    nachtFehler = null;
  } catch(e) {
    nachtDaten = null;
    nachtFehler = String(e.message || e);
  }
  zeichneNacht();
  zeichneBewertung(nachtDaten);
  zeichneMissionen(nachtDaten);
}

const zeitKurz = s => esc(String(s || '').replace('T',' ').slice(0,16)) || '–';

const groesse = b => b == null ? '–' : (Number(b) >= 1048576
  ? num(Number(b)/1048576,2) + ' MB' : num(Number(b)/1024,0) + ' KB');

function zeichneNacht(){
  if(!$('#nachtKpis')) return;
  if(nachtFehler){
    $('#nachtTag').innerHTML = '<span class="dn">nicht erreichbar</span>';
    $('#nachtKpis').innerHTML = '';
    $('#nachtDetail').innerHTML = `<div class="nacht-status">Status nicht geladen: ${esc(nachtFehler)}.</div>`;
    return;
  }
  const n = nachtDaten?.nacht;
  if(!n){
    $('#nachtTag').textContent = 'kein Lauf';
    $('#nachtKpis').innerHTML = '';
    $('#nachtDetail').innerHTML = '<div class="nacht-status">Noch kein Nachtlauf gespeichert. Einrichtung: <span class="code">docs/spider/NACHTBETRIEB.md</span></div>';
    return;
  }
  const ok = n.ok === true;
  const b = n.backup || {};
  $('#nachtTag').innerHTML = ok ? '<span class="up">OK</span>' : '<span class="dn">WARNUNG</span>';
  const kp = [
    ['Status', ok ? '<span class="up">OK</span>' : '<span class="dn">Warnung</span>', 'Lauf ' + zeitKurz(n.zeit)],
    ['Quellen', num(n.faellig,0), `${num(n.abgerufen,0)} abgerufen · ${num(n.unveraendert,0)} unverändert`],
    ['Meldungen', num(n.meldungen,0), `${num(n.gespeichert,0)} gespeichert · ${num(n.dubletten,0)} Kopien · ${num(n.fehler,0)} Fehler`],
    ['Backup', b.erstellt ? zeitKurz(b.erstellt) : '–', b.integrity ? `Integrität ${esc(b.integrity)} · ${groesse(b.bytes)}` : 'kein Backup'],
  ];
  $('#nachtKpis').innerHTML = kp.map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');

  const teile = [];
  if(ok){
    teile.push('<span class="pill">OK</span> Alle fälligen Quellen ohne Fehler.');
  } else {
    const w = n.warnung || {};
    teile.push('<span class="pill r">WARNUNG</span>');
    if(w.gesendet) teile.push('Warnung gesendet.');
    else if(w.grund) teile.push('Nicht gesendet: ' + esc(w.grund) + '.');
    else if(w.fehler) teile.push('Nicht gesendet: ' + esc(w.fehler) + '.');
  }
  if(n.ping) teile.push(n.ping.gesendet ? 'Ping gesendet.' : 'Ping nicht gesendet' + (n.ping.fehler ? ' (' + esc(n.ping.fehler) + ')' : '') + '.');
  if(b.pfad) teile.push(`Backup: <span class="code">${esc(String(b.pfad).split('/').pop())}</span>`);
  if(b.entfernt?.length) teile.push(`${b.entfernt.length} alte Backups entfernt.`);
  if(n.domain) teile.push(`Domain: ${n.domain.ok ? 'ok' : esc(n.domain.fehler || 'Fehler')}${n.domain.tage_rest != null ? ' · Zertifikat ' + num(n.domain.tage_rest,0) + ' Tage' : ''}.`);
  if(n.bewertung?.fehler) teile.push(`<span class="pill r">Bewertung</span> ${esc(n.bewertung.fehler)}.`);
  else if(n.bewertung) teile.push(`Kernaussagen: ${num(n.bewertung.kernaussagen,0)} · Widersprüche: ${num(n.bewertung.widersprueche,0)}.`);
  $('#nachtDetail').innerHTML = `<div class="nacht-status">${teile.join(' ')}</div>`;
}

function widerspruchsVergleich(w){
  if(w?.wert_a_bp == null || w?.wert_b_bp == null) return '';
  return `<span class="claimWiderspruchWerte">Vergleich: ${num(w.wert_a_bp,2)} bp <span aria-hidden="true">↔</span> ${num(w.wert_b_bp,2)} bp</span>`;
}

function zeichneBewertung(d){
  if(!$('#bewertungKpis')) return;
  const c = d?.claims?.statistik || {};
  const top = d?.claims?.top || [];
  const wid = d?.claims?.widersprueche || [];
  const widJeClaim = new Map();
  for(const w of wid){
    const id = Number(w.claim_id);
    if(!widJeClaim.has(id)) widJeClaim.set(id, []);
    widJeClaim.get(id).push(w);
  }
  const reps = d?.reputation || [];
  const ns = c.nach_status || {};
  $('#bewertungTag').textContent = `${num(c.gesamt,0)} Kernaussagen`;
  $('#bewertungKpis').innerHTML = [
    ['Kernaussagen', num(c.gesamt,0), `${num(c.belege,0)} Belege`],
    ['Bestätigt', num(ns['bestätigt'],0), '≥ 2 unabhängige Quellen'],
    ['Teilweise', num(ns['teilweise'],0), 'nur eine Quelle oder wenig Belege'],
    ['Widersprüchlich', num(c.widersprueche,0), 'erkannte Konflikte'],
  ].map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');

  const pill = s => s==='bestätigt' ? 'g' : (s==='widersprüchlich' ? 'r' : (s==='teilweise' ? 'w' : ''));
  $('#bewertungClaims').innerHTML = top.length ? top.map(k=>`
    <div class="li"><span><b style="font-weight:400">${esc(k.kernaussage)}</b>
      <small>${esc(k.thema)} · ${num(k.quellen,0)} Quellen · ${num(k.belege,0)} Belege</small>
      <small class="claimMeta"><span>Zeitraum: ${esc(k.zeitraum || '–')}</span><span>Bedingung: ${esc(k.bedingung || '–')}</span><span>Extraktionssicherheit: ${num(k.sicherheit,2)}</span></small>${(widJeClaim.get(Number(k.id)) || []).map(w=>`<small class="claimWiderspruch"><span class="pill r">Widerspruch</span><span class="claimWiderspruchGrund">${esc(w.grund)}</span><span class="claimWiderspruchSicherheit">Widerspruchssicherheit: ${num(w.sicherheit,2)}</span>${widerspruchsVergleich(w)}<span class="claimWiderspruchQuellen">Quellen: <span class="claimWiderspruchQuelle">${esc(w.quelle_a || '–')}</span><span class="claimWiderspruchPfeil" aria-hidden="true">↔</span><span class="claimWiderspruchQuelle">${esc(w.quelle_b || '–')}</span></span></small>`).join('')}</span>
      <span class="pill ${pill(k.status)}">${num(k.bestaetigungsgrad,2)}</span></div>`).join('')
    + (wid.length ? `<div class="nacht-status"><span class="pill r">Widerspruch</span> ${esc(wid[0].grund)} <span>Widerspruchssicherheit: ${num(wid[0].sicherheit,2)}</span> <span class="code">${esc(wid[0].quelle_a)} ↔ ${esc(wid[0].quelle_b)}</span></div>` : '')
    : '<div class="empty">Noch keine Kernaussage. Der Nachtlauf bewertet Titel mit prüfbaren Zahlen, Richtungen oder Verneinungen.</div>';

  $('#bewertungQuellen').innerHTML = reps.length ? `<table class="tbl"><thead><tr><th>Quelle</th><th class="m">Reputation</th><th class="m">belegt</th><th class="m">verworfen</th></tr></thead><tbody>
    ${reps.map(q=>`<tr><td>${esc(q.name)}<small>${esc(q.vertrauen)}</small></td><td class="m">${num(q.reputation,2)}</td>
    <td class="m up">${num(q.bestaetigt,0)}</td><td class="m dn">${num(q.widerlegt,0)}</td></tr>`).join('')}</tbody></table>`
    : '<div class="empty">Noch keine Quellenreputation.</div>';
}

function zeichneMissionen(d){
  if(!$('#missionKpis')) return;
  if(!d){
    $('#missionTag').textContent = 'nicht erreichbar';
    $('#missionKpis').innerHTML = '';
    $('#missionList').innerHTML = '<div class="empty">Status nicht geladen.</div>';
    return;
  }
  const st = d?.missionen?.statistik || {};
  const liste = d?.missionen?.liste || [];
  const ns = st.nach_status || {};
  $('#missionTag').textContent = `${num(st.gesamt,0)} Missionen`;
  $('#missionKpis').innerHTML = [
    ['Missionen', num(st.gesamt,0), `${num(st.tasks?.erledigt,0)} Aufgaben erledigt`],
    ['Offen / laufend', num((ns.offen ?? 0) + (ns.laufend ?? 0),0), `${num(ns.laufend ?? 0,0)} laufend`],
    ['Abgeschlossen', num(ns.abgeschlossen,0), 'mit Bericht'],
    ['Fortschritt', `${num(st.fortschritt,0)} %`, 'Durchschnitt aller Missionen'],
  ].map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');
  const pill = s => s==='abgeschlossen' ? 'g' : (s==='fehlgeschlagen' ? 'r' : (s==='laufend' ? 'b' : 'w'));
  $('#missionList').innerHTML = liste.length ? liste.map(m=>{
    const p = Math.max(0, Math.min(100, Number(m.fortschritt)||0));
    const datum = String(m.erstellt || '').replace('T',' ').slice(0,16);
    return `<div class="li mission" data-kennung="${esc(m.kennung)}">
      <div class="wlTop"><span><b style="font-weight:400">${esc(m.titel)}</b>
        <small>${esc(m.kennung)} · ${esc(m.prioritaet)} · ${datum}</small></span>
        <span class="pill ${pill(m.status)}">${esc(m.status)}</span></div>
      <div class="mission-bar"><i style="width:${p}%"></i></div>
      <div class="mission-meta"><small>${num(m.erledigt,0)} / ${num(m.tasks,0)} Aufgaben${m.fehlgeschlagen ? ' · ' + num(m.fehlgeschlagen,0) + ' fehlgeschlagen' : ''}</small>
        <span class="mission-actions">
          ${m.status !== 'abgeschlossen' ? `<button class="toggle" data-mission-lauf="1">Weiterarbeiten</button>` : ''}
          ${m.bericht_vorhanden ? `<button class="toggle" data-mission-bericht="1" aria-expanded="false">Bericht</button>` : ''}
        </span></div>
      <pre class="mission-report" hidden></pre>
    </div>`;
  }).join('') : '<div class="empty">Noch keine Mission. Eine Mission prüft gespeicherte Kernaussagen und schreibt einen Bericht mit offenen Fragen.</div>';
}

const phase6Fehler = text => {
  $('#banner').className = 'banner b-sim';
  $('#banner').innerHTML = '<b>FEHLER</b>' + esc(text);
};

async function ladeGraph(){
  if(!$('#graphNodes')) return;
  try {
    const r = await fetch('/api/nexus/graph?zeitraum=' + encodeURIComponent(graphWindow), {cache:'no-store'});
    const d = await r.json();
    if(!r.ok || !d.ok) throw new Error(d.fehler || 'Graph konnte nicht geladen werden');
    graphDaten = d;
    zeichneGraph();
  } catch(e) {
    graphDaten = null;
    if($('#graphTag')) $('#graphTag').innerHTML = '<span class="dn">nicht erreichbar</span>';
    if($('#graphKpis')) $('#graphKpis').innerHTML = '';
    if($('#graphNodes')) $('#graphNodes').innerHTML = `<div class="empty">Graph nicht geladen: ${esc(e.message)}</div>`;
    if($('#graphEdges')) $('#graphEdges').innerHTML = '';
  }
}

function zeichneGraph(){
  const d = graphDaten;
  if(!d || !$('#graphNodes')) return;
  const st = d.statistik || {}, typen = st.typen || {};
  const knoten = d.knoten || [], kanten = d.kanten || [];
  $('#graphTag').textContent = `${num(st.knoten,0)} Knoten · ${num(st.kanten,0)} Kanten`;
  $('#graphKpis').innerHTML = [
    ['Knoten', num(st.knoten,0), `${num(typen.claim,0)} Kernaussagen`],
    ['Kanten', num(st.kanten,0), `${num(typen.quelle,0)} Quellen · ${num(typen.thema,0)} Themen`],
    ['Zeitraum', d.zeitraum || graphWindow, 'aus gespeicherten Zeitstempeln'],
    ['Beziehungen', `${num((st.arten||{}).belegt_durch,0)} Belege`, `${num((st.arten||{}).widerspruch,0)} Widersprüche`],
  ].map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');
  const typName = {claim:'Kernaussage', quelle:'Quelle', thema:'Thema'};
  $('#graphNodes').innerHTML = knoten.length ? knoten.map(n=>`
    <div class="li"><span><b style="font-weight:400">${esc(n.label)}</b>
      <small>${esc(typName[n.typ] || n.typ)}${n.status ? ' · ' + esc(n.status) : ''}</small></span>
      <span class="pill ${n.typ==='claim'?'b':n.typ==='thema'?'w':'g'}">${esc(n.typ)}</span></div>`).join('')
    : `<div class="empty">${esc(d.hinweis || 'Noch keine Knoten.')}</div>`;
  const label = id => (knoten.find(n=>n.id===id) || {}).label || id;
  $('#graphEdges').innerHTML = kanten.length ? `<table class="tbl"><thead><tr><th>Von</th><th>Nach</th><th>Art</th><th class="m">Sicherheit</th></tr></thead><tbody>
    ${kanten.map(k=>`<tr><td style="white-space:normal">${esc(label(k.von))}</td><td style="white-space:normal">${esc(label(k.nach))}</td>
      <td>${esc(k.art)}</td><td class="m">${num(k.sicherheit,2)}</td></tr>`).join('')}</tbody></table>`
    : (knoten.length ? `<div class="empty">${esc(d.hinweis || 'Noch keine Kanten.')}</div>` : '');
}

async function ladeKalibrierung(){
  if(!$('#kalibrierungList')) return;
  try {
    const r = await fetch('/api/nexus/kalibrierung', {cache:'no-store'});
    const d = await r.json();
    if(!r.ok || !d.ok) throw new Error(d.fehler || 'Kalibrierung konnte nicht geladen werden');
    kalibrierungDaten = d;
    zeichneKalibrierung();
  } catch(e) {
    kalibrierungDaten = null;
    if($('#kalibrierungTag')) $('#kalibrierungTag').innerHTML = '<span class="dn">nicht erreichbar</span>';
    if($('#kalibrierungKpis')) $('#kalibrierungKpis').innerHTML = '';
    if($('#kalibrierungList')) $('#kalibrierungList').innerHTML = `<div class="empty">Kalibrierung nicht geladen: ${esc(e.message)}</div>`;
    if($('#kalibrierungKlassen')) $('#kalibrierungKlassen').innerHTML = '';
    if($('#kalibrierungHinweis')) $('#kalibrierungHinweis').textContent = '';
  }
}

function zeichneKalibrierung(){
  const d = kalibrierungDaten;
  if(!d || !$('#kalibrierungList')) return;
  const quote = d.trefferquote == null ? '–' : pct(d.trefferquote*100, 1);
  const brier = d.brier == null ? '–' : num(d.brier, 4);
  $('#kalibrierungTag').textContent = `${num(d.gesamt,0)} Prognosen · ${num(d.auto,0)} automatisch`;
  $('#kalibrierungKpis').innerHTML = [
    ['Prognosen', num(d.gesamt,0), `${num(d.offen,0)} offen · ${num(d.unpruefbar,0)} unprüfbar`],
    ['Geprüft', num(d.geprueft,0), `${num(d.manuell,0)} manuell · ${num(d.auto,0)} Intel`],
    ['Trefferquote', quote, `${num(d.treffer,0)} Treffer aus geprüften`],
    ['Brier-Score', brier, '0 = sicher richtig, 1 = sicher falsch'],
  ].map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');
  const statusText = f => {
    const e = f.ergebnis;
    if(e && e.eingetreten === 1) return 'eingetreten';
    if(e && e.eingetreten === 0) return 'nicht eingetreten';
    return f.status || 'offen';
  };
  const statusPill = f => {
    const e = f.ergebnis;
    if(e && e.eingetreten === 1) return 'g';
    if(e && e.eingetreten === 0) return 'r';
    return f.status === 'unpruefbar' ? 'g' : 'w';
  };
  const liste = d.letzte || [];
  $('#kalibrierungList').innerHTML = liste.length ? liste.map(f=>`
    <div class="li"><span><b style="font-weight:400">${esc(f.aussage)}</b>
      <small>${esc(f.kennung)} · ${esc(f.symbol || 'ohne Symbol')} · ${num(f.konfidenz,2)} Konfidenz</small></span>
      <span class="pill ${statusPill(f)}">${esc(statusText(f))}</span></div>`).join('')
    : '<div class="empty">Noch keine Prognose. Neue Marktprognosen erscheinen hier.</div>';
  const klassen = d.kalibrierungsklassen || [];
  $('#kalibrierungKlassen').innerHTML = klassen.some(k=>k.n) ? `<table class="tbl"><thead><tr><th>Konfidenz</th><th class="m">n</th><th class="m">Treffer</th><th class="m">Quote</th><th class="m">Brier</th></tr></thead><tbody>
    ${klassen.map(k=>`<tr><td>${esc(k.klasse)}</td><td class="m">${num(k.n,0)}</td><td class="m">${num(k.treffer,0)}</td><td class="m">${k.quote==null?'–':pct(k.quote*100,1)}</td><td class="m">${k.brier==null?'–':num(k.brier,4)}</td></tr>`).join('')}</tbody></table>`
    : '<div class="empty">Noch keine Kalibrierungsklassen. Sie füllen sich erst mit geprüften Prognosen.</div>';
  $('#kalibrierungHinweis').textContent = d.hinweis || '';
}

document.querySelectorAll('#graphWindow [data-w]').forEach(btn => {
  btn.addEventListener('click', () => {
    graphWindow = btn.dataset.w || '7d';
    document.querySelectorAll('#graphWindow [data-w]').forEach(b=>b.classList.toggle('on', b===btn));
    ladeGraph();
  });
});

let netzDaten = null;
let netzHover = null;
let netzPositionen = new Map();
let netzCanvasGebunden = false;
let netzLeerRaf = null;
let netzLeerPhase = 0.6;

function stoppeNetzLeer(){
  if(netzLeerRaf){ cancelAnimationFrame(netzLeerRaf); netzLeerRaf = null; }
}

/* Ohne gespeicherte Artikel bleibt das Netz leer; die Spinne im Web bewegt
   sich trotzdem ruhig, solange der Überblick sichtbar ist. */
function starteNetzLeer(){
  stoppeNetzLeer();
  if(!netzDaten || netzDaten.knoten.length) return;
  if(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
  if($('#v-spider')?.hidden || $('#spiderReiterUeberblick')?.hidden) return;
  const schritt = () => {
    if($('#v-spider')?.hidden || $('#spiderReiterUeberblick')?.hidden
      || !netzDaten || netzDaten.knoten.length){ netzLeerRaf = null; return; }
    netzLeerPhase += 0.045;
    zeichneNetzCanvas();
    netzLeerRaf = requestAnimationFrame(schritt);
  };
  netzLeerRaf = requestAnimationFrame(schritt);
}

const netzKennung = wert => {
  let h = 0;
  const s = String(wert ?? '');
  for(let i=0;i<s.length;i++) h = (h*31 + s.charCodeAt(i)) % 360;
  return h;
};

function zeichneNetz(){
  if(!$('#netzKpis')) return;
  const sp = R.spider || {};
  const netz = sp.netz || {};
  const knoten = netz.knoten || [];
  const kanten = netz.kanten || [];
  const lauf = sp.lauf || {};
  const a = netz.anzahl || {};
  $('#netzTag').textContent = knoten.length
    ? `${num(knoten.length,0)} Knoten · ${num(kanten.length,0)} Kanten` : 'kein Netz';
  $('#netzKpis').innerHTML = [
    ['Lauf', esc(lauf.status || 'kein Lauf'),
      lauf.stand ? 'Stand ' + zeitKurz(lauf.stand) : 'noch nicht gelaufen'],
    ['Gelesen', num(lauf.gelesen,0), `${num(lauf.quellen,0)} Quellen · ${num(lauf.fehler,0)} Fehler`],
    ['Neu', num(lauf.neu,0), `${num(lauf.analysiert,0)} analysiert`],
    ['Netz', num(knoten.length,0),
      `${num(a.quellen,0)} Quellen · ${num(a.artikel,0)} Artikel · ${num(a.symbole,0)} Symbole`],
    ['Kanten', num(kanten.length,0), netz.gekuerzt ? 'gekürzt' : 'aus gespeicherten Daten'],
  ].map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');
  $('#netzHinweis').textContent = knoten.length
    ? 'Netz aus gespeicherten Quellen, Artikeln und Symbolen. Zeiger auf einen Punkt hebt seine Verbindungen und Namen hervor; bei vielen Knoten erscheinen nur diese Beschriftungen. Es wird nichts geschätzt.'
    : 'Noch kein Netz: Sobald Artikel gespeichert sind, erscheinen Quelle, Artikel und Symbol als Knoten.';
  netzDaten = {knoten, kanten};
  netzHover = null;
  verdrahteNetzCanvas();
  zeichneNetzCanvas();
  if(!knoten.length) starteNetzLeer();
}

function netzName(k){
  return String(k.label || k.id || '').replace(/\s+/g, ' ').trim() || 'Knoten';
}


/* Netz aus Quellen, Artikeln und Symbolen in der Farbwelt der Spinne:
   Cyan für Quellen, Silber für Artikel, Türkis für Symbole, Stahl für Fäden.
   Hover hebt einen Knoten samt Verbindungen hervor, der Rest tritt zurück. */
function zeichneNetzCanvas(){
  const canvas = $('#netzCanvas');
  if(!canvas || !netzDaten) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const breite = Math.max(240, canvas.clientWidth || 320);
  const hoehe = 360;
  if(canvas.width !== Math.round(breite * dpr) || canvas.height !== Math.round(hoehe * dpr)){
    canvas.width = Math.round(breite * dpr);
    canvas.height = Math.round(hoehe * dpr);
  }
  const ctx = canvas.getContext('2d');
  if(!ctx) return;
  ctx.setTransform(dpr,0,0,dpr,0,0);
  ctx.clearRect(0,0,breite,hoehe);
  const {knoten, kanten} = netzDaten;
  netzPositionen = new Map();
  if(!knoten.length){
    netzHover = null;
    const ruhig = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    zeichneNetzLeer(ctx, breite, hoehe, 'NOCH KEIN NETZ',
      'Sobald Artikel gespeichert sind, erscheinen Quelle,\nArtikel und Symbol als Knoten.', ruhig ? 0.6 : netzLeerPhase);
    return;
  }
  const bg = ctx.createRadialGradient(breite/2, hoehe/2, 12, breite/2, hoehe/2, Math.max(breite, hoehe) * 0.72);
  bg.addColorStop(0, '#111624');
  bg.addColorStop(0.6, '#0c0f18');
  bg.addColorStop(1, '#07080d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, breite, hoehe);

  /* Breite Ellipsenbahnen nutzen die ganze Zeichenfläche: Quelle innen,
     Artikel in der Mitte, Symbole aussen. */
  const mitte = {x: breite/2, y: hoehe/2};
  const rxMax = Math.max(80, breite/2 - 62);
  const ryMax = Math.max(60, hoehe/2 - 46);
  const gruppen = {quelle: [], artikel: [], symbol: []};
  for(const k of knoten) (gruppen[k.typ] || gruppen.artikel).push(k);
  const ring = {quelle: 0.34, artikel: 0.68, symbol: 0.96};
  const pos = new Map();
  for(const typ of ['quelle', 'artikel', 'symbol']){
    const liste = [...gruppen[typ]].sort((a, b) => String(a.id).localeCompare(String(b.id)));
    const n = liste.length;
    if(!n) continue;
    const faktor = typ === 'quelle' && n === 1 ? 0 : ring[typ];
    const basis = typ === 'quelle' ? -Math.PI/2 : typ === 'artikel' ? -Math.PI/2 + 0.35 : -Math.PI/2 + 0.15;
    liste.forEach((k, i) => {
      const winkel = n === 1 ? basis : basis + (i / n) * Math.PI * 2;
      pos.set(k.id, {x: mitte.x + Math.cos(winkel) * rxMax * faktor,
                     y: mitte.y + Math.sin(winkel) * ryMax * faktor});
    });
  }

  // Web-Ringe und Speichen als ruhiger Hintergrund.
  ctx.save();
  ctx.strokeStyle = 'rgba(154,166,186,.1)';
  ctx.lineWidth = 1;
  for(const typ of ['quelle', 'artikel', 'symbol']){
    if(typ === 'quelle' && gruppen.quelle.length < 2) continue;
    if(!gruppen[typ].length) continue;
    ctx.beginPath();
    ctx.ellipse(mitte.x, mitte.y, rxMax * ring[typ], ryMax * ring[typ], 0, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.strokeStyle = 'rgba(154,166,186,.055)';
  for(let i = 0; i < 12; i++){
    const a = (i / 12) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(mitte.x + Math.cos(a) * 14, mitte.y + Math.sin(a) * 14);
    ctx.lineTo(mitte.x + Math.cos(a) * rxMax * 1.06, mitte.y + Math.sin(a) * ryMax * 1.06);
    ctx.stroke();
  }
  ctx.restore();

  const hoverId = netzHover && pos.has(netzHover) ? netzHover : null;
  const nachbarn = new Set();
  if(hoverId){
    nachbarn.add(hoverId);
    for(const k of kanten){
      if(k.von === hoverId) nachbarn.add(k.nach);
      if(k.nach === hoverId) nachbarn.add(k.von);
    }
  }

  // Kanten: verbunden mit dem Hover-Knoten leuchten, alle anderen treten zurück.
  for(const k of kanten){
    const a = pos.get(k.von), b = pos.get(k.nach);
    if(!a || !b) continue;
    const typFarbe = k.art === 'symbol' ? NETZ_FARBEN.kanteSymbol : NETZ_FARBEN.kante;
    const aktiv = hoverId && (k.von === hoverId || k.nach === hoverId);
    ctx.strokeStyle = hoverId
      ? (aktiv ? NETZ_FARBEN.kanteAktiv : NETZ_FARBEN.kanteGedimmt)
      : typFarbe;
    ctx.lineWidth = aktiv ? 2 : (k.art === 'symbol' ? 1.05 : 0.9);
    const bogen = (netzKennung(k.von + k.nach) / 360 - 0.5) * 20;
    const mx = (a.x + b.x) / 2 - (b.y - a.y) * bogen / 100;
    const my = (a.y + b.y) / 2 + (b.x - a.x) * bogen / 100;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.quadraticCurveTo(mx, my, b.x, b.y);
    ctx.stroke();
    if(aktiv){
      ctx.fillStyle = SPINNE.cyanHell;
      ctx.beginPath();
      ctx.arc(mx, my, 2.3, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  const stil = {
    quelle: [NETZ_FARBEN.quelle, 7.4],
    artikel: [NETZ_FARBEN.artikel, 5.2],
    symbol: [NETZ_FARBEN.symbol, 4.1],
  };
  const skala = knoten.length > 90 ? 0.72 : knoten.length > 45 ? 0.86 : 1;
  for(const k of knoten){
    const p = pos.get(k.id);
    if(!p) continue;
    const [farbe, rBasis] = stil[k.typ] || [SPINNE.stahl, 4.4];
    const r = rBasis * skala;
    const istHover = k.id === hoverId;
    const istNachbar = hoverId && !istHover && nachbarn.has(k.id);
    const gedimmt = hoverId && !nachbarn.has(k.id);
    ctx.save();
    if(gedimmt) ctx.globalAlpha = 0.24;
    ctx.shadowColor = farbe;
    ctx.shadowBlur = istHover ? 24 : istNachbar ? 13 : 8;
    const grad = ctx.createRadialGradient(p.x - r * 0.35, p.y - r * 0.35, 0, p.x, p.y, r * 1.2);
    grad.addColorStop(0, '#ffffff');
    grad.addColorStop(0.34, farbe);
    grad.addColorStop(1, farbe);
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(p.x, p.y, istHover ? r + 2.2 : r, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = 'rgba(11,13,21,.88)';
    ctx.lineWidth = 1.3;
    ctx.stroke();
    if(istHover || istNachbar){
      ctx.strokeStyle = istHover ? SPINNE.cyanHell : 'rgba(159,252,255,.42)';
      ctx.lineWidth = istHover ? 2 : 1.2;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r + (istHover ? 6.5 : 4), 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
    netzPositionen.set(k.id, {x: p.x, y: p.y, r: r + 4, k});
  }

  // Beschriftungen: ganze Namen, kollisionsfrei platziert und nie abgeschnitten.
  // Bei vielen Knoten nur Hover + Nachbarn; bei wenigen Knoten alle, sofern sie
  // ohne Überlappung Platz finden. Was nicht passt, steht im Tooltip.
  const alleZeigen = knoten.length <= 14 && breite >= 520;
  const kandidaten = [];
  for(const k of knoten){
    const p = pos.get(k.id);
    const eintrag = netzPositionen.get(k.id);
    if(!p || !eintrag) continue;
    const istHover = k.id === hoverId;
    const istNachbar = hoverId && nachbarn.has(k.id);
    if(!istHover && !istNachbar && !alleZeigen) continue;
    kandidaten.push({id: k.id, x: p.x, y: p.y, r: eintrag.r, text: beschriftungName(netzName(k)),
      vorrang: istHover ? 0 : istNachbar ? 1 : 2});
  }
  kandidaten.sort((a, b) => a.vorrang - b.vorrang || String(a.id).localeCompare(String(b.id)));
  ctx.font = '12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
  const kaesten = platziereBeschriftungen(
    kandidaten,
    [...netzPositionen.values()].map(e => ({x: e.x, y: e.y, r: e.r})),
    t => ctx.measureText(t).width,
    breite, hoehe, hoverId ? 12 : 18,
  );
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  for(const k of kaesten){
    const istHover = k.id === hoverId;
    if(k.linie){
      ctx.strokeStyle = istHover ? 'rgba(56,232,255,.72)' : 'rgba(232,237,245,.32)';
      ctx.lineWidth = 0.8;
      ctx.beginPath();
      ctx.moveTo(k.von.x, k.von.y);
      ctx.lineTo(k.linie.x, k.linie.y);
      ctx.stroke();
    }
    ctx.fillStyle = NETZ_FARBEN.labelBg;
    ctx.beginPath();
    if(ctx.roundRect) ctx.roundRect(k.x, k.y, k.b, k.h, 5); else ctx.rect(k.x, k.y, k.b, k.h);
    ctx.fill();
    ctx.strokeStyle = istHover ? SPINNE.cyan : 'rgba(154,166,186,.32)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = istHover ? '#ffffff' : SPINNE.silber;
    if(istHover) ctx.font = '600 12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
    else ctx.font = '12px "Geist", ui-sans-serif, system-ui, "Segoe UI", sans-serif';
    ctx.fillText(k.text, k.x + 4, k.y + k.h / 2 + 0.5);
  }
  ctx.textAlign = 'start';
  ctx.textBaseline = 'alphabetic';
}

function netzPunkt(e){
  const canvas = $('#netzCanvas');
  if(!canvas) return null;
  const r = canvas.getBoundingClientRect();
  const sx = r.width ? Math.max(240, canvas.clientWidth || 320) / r.width : 1;
  return {x: (e.clientX - r.left) * sx, y: (e.clientY - r.top) * sx};
}

function netzKnotenBei(p){
  if(!p) return null;
  let bester = null, abstand = Infinity;
  for(const [id, eintrag] of netzPositionen){
    const d = Math.hypot(eintrag.x - p.x, eintrag.y - p.y);
    if(d <= eintrag.r + 8 && d < abstand){ abstand = d; bester = id; }
  }
  return bester;
}

function zeigeNetzTip(id, e){
  const tip = $('#netzTip'), canvas = $('#netzCanvas');
  if(!tip || !canvas) return;
  const k = (netzDaten?.knoten || []).find(x => x.id === id);
  if(!k){ tip.hidden = true; return; }
  const typ = {quelle: 'Quelle', artikel: 'Artikel', symbol: 'Symbol'}[k.typ] || 'Knoten';
  const verbindungen = (netzDaten?.kanten || []).filter(x => x.von === id || x.nach === id).length;
  tip.innerHTML = `<b>${esc(netzName(k))}</b><span>${typ} · ${verbindungen} ${verbindungen === 1 ? 'Verbindung' : 'Verbindungen'}${k.tiefe != null ? ' · Tiefe ' + esc(k.tiefe) : ''}</span>`;
  const wrap = canvas.parentElement;
  if(!wrap) return;
  tip.hidden = false;
  const wr = wrap.getBoundingClientRect();
  const x = e.clientX - wr.left, y = e.clientY - wr.top;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  tip.style.left = Math.max(4, Math.min(wr.width - tw - 4, x + 14)) + 'px';
  tip.style.top = Math.max(4, Math.min(wr.height - th - 4, y + 14)) + 'px';
}

function verdrahteNetzCanvas(){
  const canvas = $('#netzCanvas');
  if(!canvas || netzCanvasGebunden) return;
  netzCanvasGebunden = true;
  canvas.addEventListener('pointermove', e => {
    if(e.pointerType === 'touch') return;
    const id = netzKnotenBei(netzPunkt(e));
    if(id !== netzHover){
      netzHover = id;
      canvas.style.cursor = id ? 'pointer' : 'default';
      zeichneNetzCanvas();
    }
    if(id) zeigeNetzTip(id, e);
    else { const tip = $('#netzTip'); if(tip) tip.hidden = true; }
  });
  canvas.addEventListener('pointerleave', () => {
    if(netzHover !== null){ netzHover = null; canvas.style.cursor = 'default'; zeichneNetzCanvas(); }
    const tip = $('#netzTip'); if(tip) tip.hidden = true;
  });
  canvas.addEventListener('pointerdown', e => {
    const id = netzKnotenBei(netzPunkt(e));
    if(id){ netzHover = id; zeichneNetzCanvas(); zeigeNetzTip(id, e); }
  });
}

let netzBreite = 0;
window.addEventListener('resize', () => {
  if(!netzDaten || !$('#netzCanvas')) return;
  const breite = $('#netzCanvas').clientWidth || 0;
  if(breite === netzBreite) return;
  netzBreite = breite;
  zeichneNetzCanvas();
  if(!netzDaten.knoten.length) starteNetzLeer();
});

function renderSpider(){
  // Ohne Reiterleiste bleibt es beim alten Verhalten: alle Unteransichten
  // sichtbar, kein Inhalt hinter einer fehlenden Bedienung.
  const hatLeiste = !!$('#spiderTabs');
  if(!hatLeiste) for(const reiter of document.querySelectorAll('#v-spider .spider-reiter')) reiter.hidden = false;
  verdrahteReiter();
  ladeNacht();
  // Die Kennzahlen beider Netze stehen im Streifen über den Reitern; das
  // Crawler-Netz lädt deshalb immer. Der Textlauf folgt seinem Reiter.
  renderCrawlerNetz();
  if(!hatLeiste || aktiverReiter === 'crawler'){
    renderTextlauf();
  }
  const sp = R.spider || {};
  const stat = sp.statistik || {};
  const artikel = sp.artikel || [];
  const it = R.intel || {};
  const is = it.statistik || {};
  const nachStatus = is.nach_status || {};
  const auftraege = it.auftraege || [];
  const weiter = it.weiterleitungen || [];
  const quellen = it.quellen || [];
  const offen = nachStatus['offen'] ?? 0;

  $('#spiderKpis').innerHTML = [
    ['Quellen', sp.quellen ?? 0, 'RSS-Feeds im Lauf'],
    ['Gelesen', sp.gelesen ?? 0, 'Artikel im Lauf'],
    ['Analysiert', is.analysiert ?? sp.analysiert ?? 0, 'Volltext geprüft'],
    ['Neu', sp.neu ?? 0, 'in die Datenbank'],
    ['Aufträge', is.auftraege ?? 0, `${offen} offen`],
    ['Bestätigt', nachStatus['bestätigt'] ?? 0, 'Hypothesen belegt'],
    ['Widerlegt', nachStatus['widerlegt'] ?? 0, 'Hypothesen verworfen'],
    ['Weiterleitungen', is.weiterleitungen ?? 0, `${is.weiterleitungen_offen ?? 0} offen`],
  ].map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div><div class="n">${q[2]}</div></div>`).join('');

  const quelStatus = Object.fromEntries((sp.quellen_status||[]).map(q=>[q.name,q]));
  const intervall = sp.intervall_minuten;
  $('#spiderTag').textContent = intervall
    ? `${artikel.length} Einträge · Abruf alle ${intervall} min`
    : `${artikel.length} Einträge`;
  $('#spiderList').innerHTML = artikel.length ? artikel.map(a=>{
    const stufe = String(a.prioritaet||'').toLowerCase();
    const stufePill = stufe==='kritisch' ? 'r' : (stufe==='wichtig' ? 'w' : 'g');
    const zeiten = [`erkannt ${kurzZeit(a.erkannt||a.geholt) || '–'}`];
    if(a.veroeffentlicht) zeiten.push(`veröffentlicht ${kurzZeit(a.veroeffentlicht)}`);
    return `<div class="li"${a.prioritaet_grund?` title="${esc(a.prioritaet_grund)}"`:''}>
    <span class="spiderMeta"><b style="font-weight:400" title="${esc(a.titel)}">${esc(a.titel)}</b>
    <small>${esc(a.quelle)} · ${esc(a.typ)}${a.symbole?` · ${esc(a.symbole)}`:''} · ${zeiten.join(' · ')}</small></span>
    <span class="spiderStatus"><span class="pill ${stufePill}">${esc(stufe||'unbekannt')}</span>
    <span class="pill ${a.qualitaet>=0.7?'':'w'}">${num(a.qualitaet,2)}</span></span></div>`;
  }).join('')
    : '<div class="empty">Noch keine Artikel. Auf «Recherche starten» klicken.</div>';

  const intelQuelle = Object.fromEntries(quellen.map(q=>[q.quelle,q]));
  const quellListe = (sp.quellen_status||[]).length ? sp.quellen_status.map(q=>q.name) : quellen.map(q=>q.quelle);
  const quellZeile = name => {
    const s = quelStatus[name] || {};
    const i = intelQuelle[name] || {};
    const letzte = s.letzter_abruf ? kurzZeit(s.letzter_abruf) : '–';
    let status = '<span class="pill w">noch nicht abgerufen</span>';
    if(s.status === 'fehler') status = '<span class="pill r">Fehler</span>';
    else if(s.letzter_abruf) status = `<span class="pill g">${s.gelesen ?? 0} gelesen</span>`;
    return `<tr><td>${esc(name)}</td><td class="m">${i.artikel ?? 0}</td><td class="m">${i.qualitaet != null ? num(i.qualitaet,2) : '–'}</td>
    <td class="m up">${i.bestaetigt ?? 0}</td><td class="m dn">${i.widerlegt ?? 0}</td>
    <td class="m">${letzte}</td><td class="m">${status}</td></tr>`;
  };
  $('#spiderQuellen').innerHTML = quellListe.length ? `<table class="tbl"><thead><tr><th>Quelle</th><th class="m">Artikel</th><th class="m">Ø Qualität</th><th class="m">belegt</th><th class="m">verworfen</th><th class="m">letzter Abruf</th><th class="m">Status</th></tr></thead><tbody>
    ${quellListe.map(quellZeile).join('')}</tbody></table>`
    : '<div class="empty">Keine Quelle konfiguriert.</div>';

  const pill = s => s==='bestätigt' ? 'g' : (s==='widerlegt' ? 'r' : (s==='offen' ? 'w' : 'g'));
  const auftragStatus = it.auftrag_status || [];
  $('#intelTag').textContent = `${auftraege.length} · ${offen} offen`;
  $('#intelAuftraege').innerHTML = auftraege.length ? auftraege.map(a=>{
    const st = auftragStatus.includes(a.status) ? auftragStatus : [a.status, ...auftragStatus];
    return `<div class="li ord" data-kennung="${esc(a.kennung)}">
    <div class="wlTop"><span><b style="font-weight:400">${esc(a.titel)}</b>
      <small>${esc(a.kennung)} · Abt. ${esc(a.abteilung)}</small></span>
      <span class="pill ${pill(a.status)}">${esc(a.status)}</span></div>
    ${a.ergebnis?`<div class="ordErg">${esc(a.ergebnis)}</div>`:''}
    <details class="ordEdit"><summary>Status und Ergebnis bearbeiten</summary>
      <div class="ordCtl">
        <label>Status<select data-a="status">${st.map(s=>`<option value="${esc(s)}"${s===a.status?' selected':''}>${esc(s)}</option>`).join('')}</select></label>
        <label>Ergebnis<textarea data-a="ergebnis" rows="2" placeholder="Beleg, Messung oder Begründung">${esc(a.ergebnis || '')}</textarea></label>
        <button type="button" class="toggle" data-save>Speichern</button>
      </div>
    </details></div>`;}).join('')
    : '<div class="empty">Noch keine Forschungsaufträge.</div>';

  const wlStatus = it.weiterleitung_status || [];
  const abteilungen = it.abteilungen || [];
  $('#intelWeiter').innerHTML = weiter.length ? weiter.map(w=>{
    const abt = abteilungen.includes(w.an) ? abteilungen : [w.an, ...abteilungen];
    const st = wlStatus.includes(w.status) ? wlStatus : [w.status, ...wlStatus];
    const wlPill = w.status==='neu' ? 'w' : (w.status==='erledigt' ? 'g' : 'b');
    return `<div class="li wl" data-kennung="${esc(w.kennung)}">
    <div class="wlTop"><span><b style="font-weight:400">${esc(w.betreff)}</b>
      <small>${esc(w.kennung)} · ${esc(w.von)}</small></span>
      <span class="pill ${wlPill}">${esc(w.status)}</span></div>
    <div class="wlCtl">
      <label>Abteilung<select data-wl="an">${abt.map(a=>`<option value="${esc(a)}"${a===w.an?' selected':''}>${esc(a)}</option>`).join('')}</select></label>
      <label>Status<select data-wl="status">${st.map(s=>`<option value="${esc(s)}"${s===w.status?' selected':''}>${esc(s)}</option>`).join('')}</select></label>
    </div></div>`;}).join('')
    : '<div class="empty">Noch keine Weiterleitungen.</div>';

  zeichneNetz();
  ladeGraph();
  ladeKalibrierung();
}

$('#spiderBtn') && ($('#spiderBtn').onclick = async () => {
  const b = $('#spiderBtn'); b.disabled = true; b.textContent = 'Recherche läuft …';
  try{
    const r = await fetch('/api/spider', {method:'POST'});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Recherche fehlgeschlagen');
    await lade();
  }catch(e){
    $('#banner').className = 'banner b-sim';
    $('#banner').innerHTML = '<b>FEHLER</b>' + esc(e.message);
  }finally{
    b.disabled = false; b.textContent = 'Recherche starten';
  }
});

$('#intelAuftraege').addEventListener('click', async e => {
  const b = e.target.closest('button[data-save]');
  if(!b) return;
  const box = b.closest('[data-kennung]');
  const status = box.querySelector('select[data-a="status"]').value;
  const ergebnis = box.querySelector('textarea[data-a="ergebnis"]').value.trim();
  if(status !== 'offen' && !ergebnis){
    $('#banner').className = 'banner b-sim';
    $('#banner').innerHTML = '<b>FEHLER</b>Ein abgeschlossener Auftrag braucht ein Ergebnis.';
    return;
  }
  box.querySelectorAll('select, textarea, button').forEach(el=>el.disabled = true);
  try{
    const r = await fetch('/api/intel/auftrag', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({kennung: box.dataset.kennung, status, ergebnis})});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Auftrag konnte nicht gespeichert werden');
    await lade();
  }catch(err){
    box.querySelectorAll('select, textarea, button').forEach(el=>el.disabled = false);
    $('#banner').className = 'banner b-sim';
    $('#banner').innerHTML = '<b>FEHLER</b>' + esc(err.message);
  }
});

$('#intelWeiter').addEventListener('change', async e => {
  const sel = e.target.closest('select[data-wl]');
  if(!sel) return;
  const box = sel.closest('[data-kennung]');
  const abt = box.querySelector('select[data-wl="an"]');
  const st = box.querySelector('select[data-wl="status"]');
  // Neue Abteilung heisst: dort ist die Weiterleitung noch nicht übernommen.
  if(sel.dataset.wl === 'an') st.value = 'neu';
  box.querySelectorAll('select').forEach(s=>s.disabled = true);
  try{
    const q = new URLSearchParams({kennung: box.dataset.kennung,
      abteilung: abt.value, status: st.value});
    const r = await fetch('/api/intel/weiterleitung?' + q, {method:'POST'});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Weiterleitung konnte nicht gespeichert werden');
    await lade();
  }catch(err){
    box.querySelectorAll('select').forEach(s=>s.disabled = false);
    $('#banner').className = 'banner b-sim';
    $('#banner').innerHTML = '<b>FEHLER</b>' + esc(err.message);
  }
});

const missionFehler = text => {
  $('#banner').className = 'banner b-sim';
  $('#banner').innerHTML = '<b>FEHLER</b>' + esc(text);
};

const missionBtn = $('#missionBtn');

if (missionBtn) missionBtn.onclick = async () => {
  const titel = $('#missionTitel').value.trim();
  const auftrag = $('#missionAuftrag').value.trim();
  const prioritaet = $('#missionPrio').value;
  if(titel.length < 3 || auftrag.length < 10){
    missionFehler('Titel (min. 3 Zeichen) und Auftrag (min. 10 Zeichen) sind Pflicht.');
    return;
  }
  missionBtn.disabled = true;
  missionBtn.textContent = 'Mission läuft …';
  try{
    const r = await fetch('/api/nexus/mission', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({titel, auftrag, prioritaet})});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Mission konnte nicht angelegt werden');
    const kennung = d.mission?.kennung;
    if(kennung){
      const r2 = await fetch('/api/nexus/mission/' + encodeURIComponent(kennung) + '/lauf?max_tasks=10', {method:'POST'});
      const d2 = await r2.json();
      if(!d2.ok) throw new Error(d2.fehler || 'Mission konnte nicht laufen');
    }
    $('#missionTitel').value = '';
    $('#missionAuftrag').value = '';
    await ladeNacht();
  }catch(e){
    missionFehler(e.message);
  }finally{
    missionBtn.disabled = false;
    missionBtn.textContent = 'Mission anlegen & starten';
  }
};

const missionList = $('#missionList');

if (missionList) missionList.addEventListener('click', async e => {
  const box = e.target.closest('[data-kennung]');
  if(!box) return;
  const kennung = box.dataset.kennung;
  if(e.target.closest('[data-mission-lauf]')){
    const b = e.target.closest('button');
    b.disabled = true;
    try{
      const r = await fetch('/api/nexus/mission/' + encodeURIComponent(kennung) + '/lauf?max_tasks=10', {method:'POST'});
      const d = await r.json();
      if(!d.ok) throw new Error(d.fehler || 'Mission konnte nicht laufen');
      await ladeNacht();
    }catch(err){
      missionFehler(err.message);
      b.disabled = false;
    }
    return;
  }
  const berichtBtn = e.target.closest('[data-mission-bericht]');
  if(!berichtBtn) return;
  const pre = box.querySelector('.mission-report');
  if(pre && !pre.hidden){
    pre.hidden = true;
    pre.textContent = '';
    berichtBtn.textContent = 'Bericht';
    berichtBtn.setAttribute('aria-expanded', 'false');
    return;
  }
  berichtBtn.disabled = true;
  try{
    const r = await fetch('/api/nexus/mission/' + encodeURIComponent(kennung), {cache:'no-store'});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Bericht konnte nicht geladen werden');
    const bericht = d.mission?.bericht || {};
    if(pre){
      pre.textContent = bericht.text || bericht.fehler || 'Kein Bericht gespeichert.';
      pre.hidden = false;
      berichtBtn.textContent = 'Schließen';
      berichtBtn.setAttribute('aria-expanded', 'true');
    }
  }catch(err){
    missionFehler(err.message);
  }finally{
    berichtBtn.disabled = false;
  }
});

const forecastBtn = $('#forecastBtn');

if (forecastBtn) forecastBtn.onclick = async () => {
  const aussage = $('#forecastAussage').value.trim();
  const symbol = $('#forecastSymbol').value.trim().toUpperCase();
  const erwartung = $('#forecastErwartung').value;
  const zeithorizont = $('#forecastHorizont').value.trim() || '24h';
  const konfidenz = Number($('#forecastKonfidenz').value);
  if(aussage.length < 5 || !symbol){
    phase6Fehler('Aussage (min. 5 Zeichen) und Symbol sind Pflicht.');
    return;
  }
  if(!Number.isFinite(konfidenz) || konfidenz < 0 || konfidenz > 1){
    phase6Fehler('Konfidenz muss zwischen 0 und 1 liegen.');
    return;
  }
  forecastBtn.disabled = true;
  forecastBtn.textContent = 'Wird angelegt …';
  try {
    const r = await fetch('/api/nexus/prognose', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({aussage, erwartung, symbol, zeithorizont, konfidenz})});
    const d = await r.json();
    if(!r.ok || !d.ok) throw new Error(d.fehler || 'Prognose konnte nicht angelegt werden');
    $('#forecastAussage').value = '';
    $('#forecastSymbol').value = '';
    await ladeKalibrierung();
    await ladeNacht();
  } catch(e) {
    phase6Fehler(e.message);
  } finally {
    forecastBtn.disabled = false;
    forecastBtn.textContent = 'Prognose anlegen';
  }
};

export { renderSpider, zeichneBewertung };
