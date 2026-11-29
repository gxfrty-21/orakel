/* Raumschiff: 2.5D-Querschnitt, Räume, Agentenpanel und Pixelbühne. */
import { ladeSitzung } from './sitzung.js';
import { R } from '../kern/daten.js';
import { $, DEP, auswahl, dauerText, esc, kurzZeit, num, toast } from '../kern/helfer.js';

let companyDaten = null, companyFehler = null, companyTimer = null, companyLaden = false;
let shipAuswahl = { typ: 'overview' }, shipDeptFilter = null, shipZoom = 1, shipX = 0, shipY = 0, shipZoomInit = false;
let shipStartNoch = true, shipStartZeit = 0;
const SHIP_MINDEST_SICHTBAR = 72;
let shipDetail = null, shipDetailFehler = null, shipDetailLaden = false;
let shipDetailFuer = null, shipDetailAnfrage = 0, shipNachrichtStatus = null, shipDraft = null;

const DECK_A = ['A','B','E','C'];

const DECK_B = ['D','F','G','H'];

function companyAbteilung(k){
  return ((companyDaten && companyDaten.overview && companyDaten.overview.abteilungen) || [])
    .find(d => d.code === k) || null;
}

function companyAgentenDept(k){
  return ((companyDaten && companyDaten.agents && companyDaten.agents.agenten) || [])
    .filter(a => a.dept === k);
}

function hatCompanyDaten(){
  return !!(companyDaten && companyDaten.agents && Number(companyDaten.agents.gesamt) > 0);
}

function shipRaum(k, breit, proAbteilung){
  const liste = proAbteilung[k] || [];
  const befunde = liste.filter(r=>!r.ok).length;
  const on = k === auswahl.depSel;
  const company = hatCompanyDaten();
  const cdept = companyAbteilung(k);
  const cagenten = companyAgentenDept(k);
  const offen = company && cdept ? Number(cdept.offen) || 0 : 0;
  const laeuft = company && cdept ? Number(cdept.laeuft) || 0 : 0;
  const blockiert = company && cdept ? Number(cdept.blockiert) || 0 : 0;
  const zustand = company ? (blockiert ? 'befund' : 'ok')
    : (liste.length ? (befunde ? 'befund' : 'ok') : 'leer');
  const anzahl = company ? cagenten.length : liste.length;
  const meta = company
    ? `${anzahl} Agenten · ${offen} offen${laeuft ? ` · ${laeuft} läuft` : ''}${blockiert ? ` · ${blockiert} blockiert` : ''}`
    : (liste.length ? `${liste.length} Agenten` : 'KEINE DATEN') + (befunde ? ` · ${befunde} Befund` : '');
  const punkte = company
    ? cagenten.slice(0,10).map(a=>`<i class="${a.status==='blockiert'?'warn':a.status==='laeuft'?'ok':a.status==='wartet'?'wait':'free'}"></i>`).join('')
    : liste.slice(0,10).map(r=>`<i class="${r.ok?'ok':'warn'}"></i>`).join('');
  const aria = company
    ? `${anzahl} Agenten, ${offen} offen${blockiert?`, ${blockiert} blockiert`:''}`
    : `${liste.length} Agenten${befunde?`, ${befunde} Befund`:''}`;
  return `<button class="ship-room is-${zustand}${on?' on':''}${breit?' is-wide':''}" data-d="${k}" aria-pressed="${on?'true':'false'}"
    aria-label="${esc(DEP[k])}: ${aria}">
    <span class="ship-room-code">${k}</span>
    <span class="ship-room-name">${esc(DEP[k])}</span>
    <span class="ship-room-meta">${meta}</span>
    <span class="dots">${punkte}</span>
  </button>`;
}

let sekAktiv = 'S1', sekDaten = null;

async function ladeSekretariat(){
  try{
    const r = await fetch('/api/sekretariat', {cache:'no-store'});
    sekDaten = await r.json();
  }catch(e){
    sekDaten = null;
  }
  renderSekretariat();
}

let agSuche = '', agEntscheid = '', agArt = '';

function renderAgenda(){
  const box = $('#sekAgenda');
  if(!box) return;
  const a = sekDaten && sekDaten.agenda;
  if(!a || !a.themen || !a.themen.length){
    box.innerHTML = '<div class="empty">Noch keine Agenda gesammelt.</div>';
    return;
  }
  if(!$('#agListe')){
    box.innerHTML = `<div class="sekStand" id="agZahl"></div>
      <div class="protoTools">
        <input id="agSuche" placeholder="Agenda durchsuchen …">
        <select id="agEntscheid">
          ${[['', 'alle Entscheide'], ['offen', 'offen'], ['vertagt', 'vertagt']]
            .map(([v, l]) => `<option value="${v}">${l}</option>`).join('')}
        </select>
        <select id="agArt">
          ${[['', 'alle Arten'], ['muster', 'Muster'], ['verlust', 'Verlust'], ['gewinn', 'Gewinn'], ['befund', 'Befund'], ['fehler', 'Fehler'], ['beschluss', 'Beschluss']]
            .map(([v, l]) => `<option value="${v}">${l}</option>`).join('')}
        </select>
      </div>
      <div id="agListe"></div>`;
    $('#agSuche').oninput = () => { agSuche = $('#agSuche').value; agendaListe(); };
    $('#agEntscheid').onchange = () => { agEntscheid = $('#agEntscheid').value; agendaListe(); };
    $('#agArt').onchange = () => { agArt = $('#agArt').value; agendaListe(); };
  }
  $('#agSuche').value = agSuche;
  $('#agEntscheid').value = agEntscheid;
  $('#agArt').value = agArt;
  agendaListe();
}

function agendaListe(){
  const box = $('#agListe');
  const a = sekDaten && sekDaten.agenda;
  if(!box || !a) return;
  const namen = {'S1': 'Mira', 'S2': 'Jonas', 'S3': 'Lea'};
  const text = (agSuche || '').trim().toLowerCase();
  const themen = a.themen.filter(t => {
    if(agEntscheid === 'vertagt' && !t.vertagt) return false;
    if(agEntscheid === 'offen' && t.vertagt) return false;
    if(agArt && t.art !== agArt) return false;
    if(!text) return true;
    return [t.thema, t.gemacht, t.besser, t.gelernt, t.ausstieg_grund]
      .join(' ').toLowerCase().includes(text);
  });
  const zahl = $('#agZahl');
  if(zahl){
    const namenArt = {muster: 'Muster', verlust: 'Verlust', gewinn: 'Gewinn',
      befund: 'Befund', fehler: 'Fehler', beschluss: 'Beschluss'};
    const verteilung = {};
    a.themen.forEach(t => { const k = t.art || 'sonstig'; verteilung[k] = (verteilung[k] || 0) + 1; });
    const textArt = Object.entries(verteilung)
      .map(([k, n]) => (namenArt[k] || k) + ' ' + n).join(' · ');
    const vorlauf = a.termin_tage
      ? ' · Termin-Vorlauf ' + a.termin_tage + (a.termin_tage === 1 ? ' Tag' : ' Tage') : '';
    zahl.textContent = kurzZeit(a.zeit) + ' · ' + themen.length + ' / ' + a.themen.length +
      ' Themen · ' + textArt + vorlauf;
  }
  box.innerHTML = themen.map(t => `
    <div class="sekThema">
      <small>${esc(namen[t.leiter] || t.leiter)} leitet · ${esc(t.art)}${t.termin ? ' · Termin ' + esc(t.termin) : ''}${t.vertagt ? ' · vertagt' : ''}</small>
      <b>${esc(t.thema)}</b>
      <span><i>Gemacht</i>${esc(t.gemacht)}</span>
      ${t.dauer_minuten !== undefined && t.dauer_minuten !== null ? `<span><i>Dauer</i>${esc(dauerText(t.dauer_minuten))}</span>` : ''}
      ${t.ausstieg_grund ? `<span><i>Ausstieg</i>${esc(t.ausstieg_grund)}</span>` : ''}
      ${t.trades && t.trades.length ? `<span><i>Trades</i>${t.trades.length}</span>` : ''}
      <span><i>Besser</i>${esc(t.besser)}</span>
      <span><i>Gelernt</i>${esc(t.gelernt)}</span>
    </div>`).join('') + (themen.length ? '' : '<div class="empty">Kein Thema passt zu Suche und Filter.</div>');
}

function renderSekretariat(){
  const box = $('#sekTabs');
  if(!box) return;
  const sekt = (sekDaten && sekDaten.sekretaere) || [];
  box.innerHTML = sekt.map(s=>`<button type="button" class="${s.id===sekAktiv?'on':''}" data-sek="${s.id}">${esc(s.name)} · ${esc(s.rolle)}</button>`).join('');
  box.querySelectorAll('[data-sek]').forEach(b=>b.onclick=()=>{ sekAktiv = b.dataset.sek; renderSekretariat(); });
  renderAgenda();
  const th = $('#sekThread');
  if(!th) return;
  const verlauf = ((sekDaten && sekDaten.chat) || []).filter(m=>m.sekretaer===sekAktiv);
  th.innerHTML = verlauf.length ? verlauf.map(m=>{
    const name = (sekt.find(s=>s.id===m.sekretaer)||{}).name || 'SEKRETARIAT';
    return `<div class="sekMsg ich"><small>DU · ${esc(kurzZeit(m.zeit))}</small>${esc(m.frage)}</div>
      <div class="sekMsg"><small>${esc(name)} · ${esc(kurzZeit(m.zeit))}</small>${esc(m.antwort)}</div>`;
  }).join('') : '<div class="empty">Noch kein Gespräch. Frag nach Befunden, Artikeln, Konferenz, Konto oder Status.</div>';
  th.scrollTop = th.scrollHeight;
  const inp = $('#sekInput');
  if(inp) inp.placeholder = `Frage an ${(sekt.find(s=>s.id===sekAktiv)||{}).name || 'Sekretariat'} …`;
}

$('#sekAgendaBtn') && ($('#sekAgendaBtn').onclick = async () => {
  const btn = $('#sekAgendaBtn');
  btn.disabled = true;
  try{
    const r = await fetch('/api/sekretariat/agenda', {method:'POST'});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Agenda fehlgeschlagen');
    sekDaten = {...(sekDaten || {}), agenda: {zeit: d.zeit, themen: d.themen}};
    renderAgenda();
    toast('Agenda gesammelt: ' + ((d.themen || []).length) + ' Themen.');
  }catch(err){
    const box = $('#sekAgenda');
    if(box) box.insertAdjacentHTML('afterbegin', `<div class="sekMsg"><small>FEHLER</small>${esc(err.message)}</div>`);
    toast('Agenda fehlgeschlagen.');
  }finally{
    btn.disabled = false;
  }
});

$('#sekForm') && ($('#sekForm').onsubmit = async e => {
  e.preventDefault();
  const inp = $('#sekInput');
  const text = (inp.value || '').trim();
  if(!text) return;
  inp.value = '';
  try{
    const r = await fetch('/api/sekretariat/chat', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({sekretaer: sekAktiv, text})});
    const d = await r.json();
    if(!d.ok) throw new Error(d.fehler || 'Antwort fehlgeschlagen');
    sekDaten = {...(sekDaten || {}), chat: d.verlauf};
    renderSekretariat();
  }catch(err){
    const th = $('#sekThread');
    if(th) th.insertAdjacentHTML('beforeend', `<div class="sekMsg"><small>FEHLER</small>${esc(err.message)}</div>`);
  }
});

function renderCEO(runs){
  const box = $('#deckC');
  if(!box) return;
  const konto = (R.paper && R.paper.konto) || {};
  const konf = R.konferenz || {};
  const markt = (R.markt && R.markt.symbole) || [];
  const sp = R.spider || {};
  const befunde = runs.filter(r=>!r.ok).length;
  const cash = Number.isFinite(Number(konto.cash)) ? num(konto.cash, 0) : null;
  const meldungen = runs.slice(-3).reverse();
  box.innerHTML = `
    <div class="exec-room">
      <span class="exec-code">CEO</span>
      <b>Büro · Gianluca</b>
      <div class="exec-kpis">
        <span><small>KONTO</small>${cash !== null ? cash : '–'}</span>
        <span><small>LÄUFE</small>${runs.length || 0}</span>
        <span><small>BEFUNDE</small>${befunde}</span>
      </div>
      <small class="exec-note">Paper only · keine Broker-Orders</small>
    </div>
    <div class="exec-room">
      <span class="exec-code">SEC</span>
      <b>Empfang &amp; Sekretariat</b>
      <div class="exec-list">${meldungen.length ? meldungen.map(r=>`<span><b>${esc((r.agent||'').split(':')[1] || r.agent)}</b><small>${esc(r.ergebnis)}</small></span>`).join('') : '<span class="exec-empty">KEINE MELDUNGEN</span>'}</div>
    </div>
    <div class="exec-room">
      <span class="exec-code">BRD</span>
      <b>Privater Besprechungsraum</b>
      <div class="exec-list">
        <span><b>Letzte Konferenz</b><small>${konf.zeit ? kurzZeit(konf.zeit) : 'KEINE DATEN'}</small></span>
        <span><b>Beschluss</b><small>${esc(konf.beschluss || 'KEINE DATEN')}</small></span>
      </div>
    </div>
    <div class="exec-room exec-obs">
      <span class="exec-code">OBS</span>
      <b>Lounge &amp; Beobachtungsdeck</b>
      <div class="exec-stars" aria-hidden="true"></div>
      <div class="exec-list">
        <span><b>Märkte</b><small>${markt.length} Symbole</small></span>
        <span><b>Spinne</b><small>${sp.stand ? 'Abruf ' + kurzZeit(sp.stand) : 'KEINE DATEN'}</small></span>
      </div>
    </div>`;
}

function proAbteilungAusRuns(){
  const runs = (R && R.agenten) || [];
  const proAbteilung = {};
  runs.forEach(r => { (proAbteilung[r.abteilung] = proAbteilung[r.abteilung] || []).push(r); });
  return proAbteilung;
}

function renderDeckRooms(){
  const proAbteilung = proAbteilungAusRuns();
  $('#deckA').innerHTML = DECK_A.map(k=>shipRaum(k, false, proAbteilung)).join('');
  $('#deckB').innerHTML = DECK_B.map(k=>shipRaum(k, k==='D', proAbteilung)).join('');
  document.querySelectorAll('#v-ship .ship-room').forEach(b => b.onclick = () => { auswahl.depSel = b.dataset.d; renderShip(); });
}

async function ladeCompany(){
  if(companyLaden) return;
  companyLaden = true;
  try{
    const antworten = await Promise.all([
      fetch('/api/company/overview', {cache:'no-store'}),
      fetch('/api/company/agents', {cache:'no-store'}),
      fetch('/api/company/tasks?limit=12', {cache:'no-store'}),
    ]);
    if(antworten.some(r => !r.ok)) throw new Error('HTTP ' + antworten.find(r => !r.ok).status);
    const [overview, agents, tasks] = await Promise.all(antworten.map(r=>r.json()));
    companyDaten = {overview, agents:{...agents, agenten:Array.isArray(agents.agenten) ? agents.agenten : []}, tasks};
    companyFehler = null;
  }catch(e){
    companyDaten = null;
    companyFehler = String((e && e.message) || e);
  }finally{
    companyLaden = false;
  }
  renderCompany();
}

function renderCompany(){
  if(!$('#companyPanel')) return;
  renderShipWorld();
  const detail = $('#shipModeDetail'), tag = $('#companyTag');
  const kpis = $('#companyKpis'), liste = $('#companyTasks'), taskTag = $('#companyTaskTag');
  if(!companyDaten){
    if(detail) detail.textContent = companyFehler ? 'Company-API nicht erreichbar' : 'Company-API wird geladen …';
    if(tag) tag.textContent = companyFehler ? 'API-FEHLER' : 'lädt';
    if(taskTag) taskTag.textContent = '–';
    if(kpis) kpis.innerHTML = `<div class="kpi"><div class="l">Company-API</div><div class="v">–</div><div class="n">${companyFehler?esc(companyFehler):'wird geladen'}</div></div>`;
    if(liste) liste.innerHTML = `<div class="empty">${companyFehler?'Company-API nicht erreichbar.':'Offene Aufgaben werden geladen …'}</div>`;
    renderShipHud();
    renderShipComms();
    renderShipIntel();
    return;
  }
  const o = companyDaten.overview || {}, a = companyDaten.agents || {}, t = companyDaten.tasks || {};
  const s = o.agenten_status || {}, p = o.profile || {};
  const offen = Number((o.aufgaben && o.aufgaben.offen) || 0);
  const agenten = Number(a.gesamt || p.gesamt || 0);
  if(detail) detail.textContent = `${agenten} Agenten · ${s.aktiv||0} aktiv · ${s.blockiert||0} blockiert · ${offen} offen`;
  if(tag) tag.textContent = o.data_state === 'empty' ? 'keine Daten' : `live · ${kurzZeit(o.generated_at) || 'Stand unbekannt'}`;
  if(kpis) kpis.innerHTML = [
    ['Agenten', agenten, `${s.frei||0} frei`],
    ['aktiv', s.aktiv||0, 'laufende Aufgaben'],
    ['blockiert', s.blockiert||0, 'brauchen Aufmerksamkeit'],
    ['offene Aufgaben', offen, `${s.wartend||0} wartend`],
  ].map(([l,v,n])=>`<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="n">${n}</div></div>`).join('');
  renderShipHud();
  renderShipComms();
  renderShipIntel();
  const aufgaben = t.aufgaben || [];
  if(taskTag) taskTag.textContent = `${Number(t.gesamt)||0} offen${aufgaben.length < (Number(t.gesamt)||0) ? ` · ${aufgaben.length} gezeigt` : ''}`;
  if(liste) liste.innerHTML = aufgaben.length ? aufgaben.map(task=>{
    const pill = task.state === 'blocked' ? 'r' : task.state === 'running' ? 'b' : 'w';
    const frist = task.due_at ? ` · fällig ${kurzZeit(task.due_at)}` : '';
    return `<div class="li"><span><b>${esc(task.title)}</b><small>${esc(task.rufname||task.assigned_to)} · ${esc(task.dept_name||task.dept)} · ${esc(task.state_text)}${frist}</small></span><span class="pill ${pill}">${esc(task.state_text)}</span></div>`;
  }).join('') : '<div class="empty">Keine offenen Aufgaben.</div>';
}

/* ---------- Selbstlernen, HUD und die sechs Add-ons ---------- */

let lernDaten = null, lernFehler = null, lernLaden = false, brainAnsicht = null;

function lernZahl(wert, stellen = 0){
  const n = Number(wert);
  return Number.isFinite(n) ? num(n, stellen) : '–';
}

function lernPct(wert, stellen = 0){
  const n = Number(wert);
  return Number.isFinite(n) ? (n * 100).toFixed(stellen) + ' %' : '–';
}

async function ladeLernen(){
  if(lernLaden) return;
  lernLaden = true;
  try{
    const antwort = await fetch('/api/company/learning', {cache:'no-store'});
    const daten = await antwort.json().catch(() => ({}));
    if(!antwort.ok || !daten.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
    lernDaten = daten;
    lernFehler = null;
  }catch(e){
    lernFehler = String((e && e.message) || e);
  }finally{
    lernLaden = false;
  }
  renderShipHud();
  renderShipComms();
  renderShipIntel();
  starteBrain();
}

function renderShipHud(){
  const box = $('#shipHud');
  if(!box) return;
  const o = (companyDaten && companyDaten.overview) || {};
  const a = (companyDaten && companyDaten.agents) || {};
  const s = o.agenten_status || {};
  const auf = o.aufgaben || {};
  const l = lernDaten || {};
  const q = l.quellen || {};
  const pnl = Number(q.netto_summe);
  const pnlText = Number.isFinite(pnl) ? (pnl >= 0 ? '+' : '') + num(pnl, 2) : '–';
  const strategien = Array.isArray(l.strategien) ? l.strategien.length : null;
  box.innerHTML = `
    <div class="hud-cell hud-brand"><small>ORAKEL // DECK 07</small><b>SHIP COMMAND</b><span><i></i>${lernZahl(a.gesamt)} CREW · ${shipDeptList().length || 11} SEKTOREN</span></div>
    <div class="hud-cell"><small>AKTIV</small><b>${lernZahl(s.aktiv)}</b><span>von ${lernZahl(a.gesamt)}</span></div>
    <div class="hud-cell"><small>OFFEN</small><b>${lernZahl(auf.offen)}</b><span>${lernZahl(s.wartend)} wartend</span></div>
    <div class="hud-cell"><small>LOOP</small><b>${strategien === null ? '–' : strategien}</b><span>${l.data_state === 'live' ? 'GEWICHTET' : l.data_state === 'partial' ? 'TEILSTAND' : 'WARTET'}</span></div>
    <div class="hud-cell hud-pnl ${Number.isFinite(pnl) && pnl < 0 ? 'is-neg' : ''}"><small>P&amp;L PAPER</small><b>${pnlText}</b><span>${lernZahl(q.trades)} TRADES</span></div>`;
}

function renderShipComms(){
  const box = $('#shipComms');
  if(!box) return;
  const aufgaben = ((companyDaten && companyDaten.tasks && companyDaten.tasks.aufgaben) || []).slice(0, 3);
  const trades = ((lernDaten && lernDaten.verlauf) || []).slice(-2).reverse();
  const zeilen = [
    ...aufgaben.map(t => `<div class="comms-row"><span class="comms-art">TASK</span><b>${esc(t.rufname || t.assigned_to || '–')}</b><span>${esc(t.title || '')}</span><em>${esc(t.state_text || t.state || '')}</em></div>`),
    ...trades.map(t => `<div class="comms-row"><span class="comms-art is-trade">TRADE</span><b>${esc(t.strategie || '–')}</b><span>${esc(t.symbol || '')}</span><em class="${Number(t.netto) < 0 ? 'is-neg' : 'is-pos'}">${Number(t.netto) >= 0 ? '+' : ''}${num(t.netto, 2)}</em></div>`),
  ];
  box.innerHTML = `<div class="comms-head"><span><i></i>SHIP COMMS</span><small>${aufgaben.length + trades.length ? 'LIVE' : 'KEINE AKTIVITÄT'}</small></div>
    <div class="comms-liste">${zeilen.join('') || '<div class="comms-row is-empty">Wartet auf Aufgaben oder geschlossene Trades.</div>'}</div>`;
}

function renderShipIntel(){
  const box = $('#shipIntel');
  if(!box) return;
  const l = lernDaten || {};
  const liste = Array.isArray(l.strategien) ? l.strategien : [];
  const state = lernFehler ? 'fehler' : (l.data_state || 'laden');
  const stateText = lernFehler ? 'API-FEHLER' : state === 'live' ? 'LIVE' : state === 'partial' ? 'TEILSTAND' : state === 'empty' ? 'LEER' : 'LÄDT';
  const badge = $('#siState');
  if(badge){ badge.className = 'si-state is-' + state; badge.textContent = stateText; }
  const brainTag = $('#siBrainTag');
  if(brainTag) brainTag.textContent = `${liste.length} STRATEGIEN`;
  const weightsTag = $('#siWeightsTag');
  if(weightsTag) weightsTag.textContent = `${lernZahl(l.quellen && l.quellen.trades)} TRADES`;
  const heatTag = $('#siHeatTag');
  if(heatTag) heatTag.textContent = `${(l.heatmap && l.heatmap.symbole || []).length} MÄRKTE`;
  const meshTag = $('#siMeshTag');
  if(meshTag) meshTag.textContent = `${lernZahl(companyDaten && companyDaten.agents && companyDaten.agents.gesamt)} AGENTEN`;
  const stages = $('#siStages');
  if(stages) stages.innerHTML = (l.loop || []).map(s => `<div class="si-stage is-${esc(s.status || 'leer')}"><i></i><b>${esc(s.schritt)}</b><span>${esc(s.detail)}</span></div>`).join('');
  const hint = $('#siHint');
  if(hint) hint.textContent = lernFehler ? `Lern-API nicht erreichbar: ${lernFehler}` : (l.hinweis || 'Die Schleife liest ausschliesslich echte Paper-Trades und Richter-Ergebnisse.');
  const knopf = $('#shipLearnRefresh');
  if(knopf) knopf.onclick = aktualisiereLernen;
  renderWeights();
  renderHeatmap();
  renderTrades();
  renderMesh();
  starteBrain();
}

async function aktualisiereLernen(){
  const knopf = $('#shipLearnRefresh');
  if(knopf){ knopf.disabled = true; knopf.textContent = 'Berechnet …'; }
  try{
    const antwort = await fetch('/api/company/learning/refresh', {method:'POST'});
    const daten = await antwort.json().catch(() => ({}));
    if(!antwort.ok || !daten.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
    lernDaten = daten;
    lernFehler = null;
    toast('Strategiegewichte neu berechnet.');
  }catch(e){
    lernFehler = String((e && e.message) || e);
  }finally{
    if(knopf){ knopf.disabled = false; knopf.textContent = 'Neu berechnen'; }
    renderShipHud();
    renderShipComms();
    renderShipIntel();
    starteBrain();
  }
}

function renderWeights(){
  const box = $('#siWeights');
  if(!box) return;
  const liste = (lernDaten && lernDaten.strategien) || [];
  if(!liste.length){
    box.innerHTML = '<div class="si-empty">Noch keine Gewichte. Die Schleife startet mit dem ersten geschlossenen Trade oder Richter-Ergebnis.</div>';
    return;
  }
  box.innerHTML = `<div class="weight-list">${liste.map(s => {
    const w = Math.max(0, Math.min(1, Number(s.gewicht) || 0));
    const pct = (w * 100).toFixed(1);
    const win = s.win_rate === null || s.win_rate === undefined ? '–' : lernPct(s.win_rate);
    const pf = s.profit_factor === null || s.profit_factor === undefined ? '–' : num(s.profit_factor, 2);
    return `<div class="weight-row" title="${esc(s.quelle || '')} · Treffer ${win} · PF ${pf}">
      <div class="weight-kopf"><b>${esc(s.strategie)}</b><span>${pct} %</span></div>
      <div class="weight-bar"><i style="width:${pct}%"></i></div>
      <small>${lernZahl(s.trades)} Trades · ${lernZahl(s.validierungen)} Richter · PF ${pf}</small>
    </div>`;
  }).join('')}</div>`;
}

function renderHeatmap(){
  const box = $('#siHeat');
  if(!box) return;
  const h = (lernDaten && lernDaten.heatmap) || {};
  const symbole = (h.symbole || []).slice(0, 6);
  const werte = h.werte || [];
  const strategien = [...new Set(werte.map(w => w.strategie))].slice(0, 6);
  if(!symbole.length || !strategien.length){
    box.innerHTML = '<div class="si-empty">Noch keine Trefferquoten. Sie entstehen aus geschlossenen Paper-Trades je Strategie und Markt; Live-Signale werden nicht vorgetäuscht.</div>';
    return;
  }
  const map = new Map(werte.map(w => [w.strategie + '|' + w.symbol, w]));
  const kopf = `<div class="heat-row heat-head"><span></span>${symbole.map(s => `<b title="${esc(s)}">${esc(s)}</b>`).join('')}</div>`;
  const zeilen = strategien.map(st => `<div class="heat-row"><b title="${esc(st)}">${esc(st)}</b>${symbole.map(sym => {
    const w = map.get(st + '|' + sym);
    if(!w || !w.trades){ return '<span class="heat-cell is-leer">–</span>'; }
    const win = Number(w.win_rate) || 0;
    const pos = win >= 0.5;
    const intens = Math.min(1, Math.abs(win - 0.5) * 2);
    return `<span class="heat-cell ${pos ? 'is-pos' : 'is-neg'}" style="--heat:${intens.toFixed(2)}" title="${esc(st)} · ${esc(sym)} · ${w.trades} Trades · Treffer ${lernPct(win)} · Erwartung ${lernPct(w.expectancy, 2)}">${Math.round(win * 100)}%</span>`;
  }).join('')}</div>`).join('');
  box.innerHTML = `<div class="heat-grid" style="grid-template-columns:minmax(74px,1.2fr) repeat(${symbole.length},minmax(30px,1fr))">${kopf}${zeilen}</div>
    <p class="heat-note">${esc(h.hinweis || 'Trefferquote je Strategie und Markt aus geschlossenen Paper-Trades; keine Live-Signale.')}</p>`;
}

function offenePositionen(){
  if(!R) return undefined;
  const c = R.cockpit && R.cockpit.positionen;
  if(Array.isArray(c)) return c;
  const p = R.paper && R.paper.positionen;
  if(Array.isArray(p)){
    return p.map(x => ({...x, kurs:null, kurs_ts:null, wert:null, ergebnis:null, ergebnis_pct:null}));
  }
  return null;
}

function tradeKlasse(v){
  if(v === null || v === undefined || Number.isNaN(Number(v))) return '';
  return Number(v) > 0 ? 'is-pos' : Number(v) < 0 ? 'is-neg' : '';
}

function tradeVz(v,d=2){
  if(v === null || v === undefined || Number.isNaN(Number(v))) return '–';
  return (Number(v) > 0 ? '+' : '') + num(v,d);
}

function renderOffenePositionen(positionen){
  if(positionen === undefined){
    return `<div class="trade-open"><div class="trade-open-head"><span>OFFENE PAPER-POSITIONEN</span><b>–</b></div>
      <div class="trade-open-empty"><b>Positionsdaten werden geladen …</b><span>Der nächste Bericht liefert die offenen Paper-Positionen.</span></div></div>`;
  }
  if(positionen === null){
    return `<div class="trade-open"><div class="trade-open-head"><span>OFFENE PAPER-POSITIONEN</span><b>–</b></div>
      <div class="trade-open-empty"><b>Keine Positionsdaten im Bericht.</b><span>Die Ansicht erfindet keine Positionen.</span></div></div>`;
  }
  if(!positionen.length){
    return `<div class="trade-open is-empty"><div class="trade-open-head"><span>OFFENE PAPER-POSITIONEN</span><b>0</b></div>
      <div class="trade-open-empty"><b>Keine offenen Paper-Positionen.</b><span>Der Paper-Takt eröffnet erst nach bestandener Strategie und freigegebenem Signal.</span></div></div>`;
  }
  const zeilen = positionen.map(p => {
    const richtung = Number(p.menge) < 0 ? 'SHORT' : 'LONG';
    return `<tr title="seit ${esc(kurzZeit(p.eroeffnet) || '–')}">
      <td><b>${esc(p.symbol || '–')}</b><small>${richtung} · Menge ${num(p.menge,2)} · ${esc(p.strategie || '–')}</small></td>
      <td class="m">${num(p.einstieg,5)}</td>
      <td class="m">${num(p.kurs,5)}</td>
      <td class="m">${num(p.stop,5)}</td>
      <td class="m trade-pct ${tradeKlasse(p.ergebnis_pct)}">${p.ergebnis_pct == null ? '–' : tradeVz(p.ergebnis_pct) + ' %'}</td>
      <td class="m ${tradeKlasse(p.ergebnis)}">${tradeVz(p.ergebnis)}</td>
    </tr>`;
  }).join('');
  return `<div class="trade-open">
    <div class="trade-open-head"><span>OFFENE PAPER-POSITIONEN</span><b>${positionen.length}</b></div>
    <div class="trade-open-scroll"><table class="trade-open-tbl">
      <thead><tr><th>Symbol / Position</th><th class="m">Einstieg</th><th class="m">Kurs</th><th class="m">Stop</th><th class="m">%</th><th class="m">P&amp;L</th></tr></thead>
      <tbody>${zeilen}</tbody></table></div>
    <p class="trade-open-note">Unrealisiert aus dem letzten Schlusskurs · USD · keine Broker-Order.</p>
  </div>`;
}

function renderTrades(){
  const box = $('#siTrades');
  if(!box) return;
  const positionen = offenePositionen();
  const posHtml = renderOffenePositionen(positionen);
  const verlauf = ((lernDaten && lernDaten.verlauf) || []).slice(-120);
  const tradesTag = $('#siTradesTag');
  if(tradesTag){
    const offenZahl = positionen === undefined || positionen === null ? '–' : positionen.length;
    tradesTag.textContent = `${lernZahl(lernDaten && lernDaten.quellen && lernDaten.quellen.trades)} GESCHLOSSEN · ${offenZahl} OFFEN`;
  }
  if(verlauf.length < 2){
    box.innerHTML = `${posHtml}<div class="si-empty">Noch kein Trade-Verlauf. Die Linie entsteht aus geschlossenen Paper-Trades.</div>`;
    return;
  }
  const werte = verlauf.map(t => Number(t.kumuliert) || 0);
  const min = Math.min(0, ...werte), max = Math.max(0, ...werte);
  const spanne = max - min || 1;
  const x = i => 12 + (i / (verlauf.length - 1)) * 596;
  const y = v => 12 + (max - v) / spanne * 112;
  const pfad = verlauf.map((t, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(Number(t.kumuliert) || 0).toFixed(1)}`).join(' ');
  const flaeche = `${pfad} L${x(verlauf.length - 1).toFixed(1)},128 L12,128 Z`;
  const punkte = verlauf.map((t, i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(Number(t.kumuliert) || 0).toFixed(1)}" r="1.8" class="${Number(t.netto) < 0 ? 'is-neg' : 'is-pos'}"><title>${esc(t.strategie)} · ${esc(t.symbol)} · ${Number(t.netto) >= 0 ? '+' : ''}${num(t.netto, 2)}</title></circle>`).join('');
  const letzte = verlauf.slice(-4).reverse().map(t => `<div class="trade-row"><b>${esc(t.strategie)}</b><span>${esc(t.symbol)}</span><em class="${Number(t.netto) < 0 ? 'is-neg' : 'is-pos'}">${Number(t.netto) >= 0 ? '+' : ''}${num(t.netto, 2)}</em></div>`).join('');
  box.innerHTML = `${posHtml}<svg class="trade-chart" viewBox="0 0 620 140" role="img" aria-label="Kumulierter Paper-Gewinn aus geschlossenen Trades">
    <path d="${flaeche}" class="trade-area"></path><path d="${pfad}" class="trade-line"></path>${punkte}
    <text x="610" y="16" class="trade-axis" text-anchor="end">${num(max, 0)}</text>
    <text x="610" y="132" class="trade-axis" text-anchor="end">${num(min, 0)}</text></svg>
    <div class="trade-list">${letzte}</div>`;
}

function renderMesh(){
  const box = $('#siMesh');
  if(!box) return;
  const depts = shipDeptList();
  const agenten = (companyDaten && companyDaten.agents && companyDaten.agents.agenten) || [];
  if(!depts.length || !agenten.length){
    box.innerHTML = '<div class="si-empty">Noch keine Agenten. Der Mesh entsteht aus den 103 Company-Profilen.</div>';
    return;
  }
  const cx = 170, cy = 104, radius = 70;
  const farbe = st => st === 'laeuft' ? '#54f7ff' : st === 'blockiert' ? '#ff5470' : st === 'wartet' ? '#ffb84d' : '#6f6688';
  const knoten = depts.map((d, i) => {
    const winkel = -Math.PI / 2 + i * Math.PI * 2 / depts.length;
    const x = cx + Math.cos(winkel) * radius;
    const y = cy + Math.sin(winkel) * radius;
    const eigene = agenten.filter(a => a.dept === d.code).slice(0, 3);
    const kinder = eigene.map((a, j) => {
      const wa = winkel + (j - (eigene.length - 1) / 2) * 0.38;
      return { a, x: x + Math.cos(wa) * 16, y: y + Math.sin(wa) * 16 };
    });
    return { d, x, y, kinder };
  });
  const linien = knoten.map(k => `<line x1="${cx}" y1="${cy}" x2="${k.x.toFixed(1)}" y2="${k.y.toFixed(1)}" class="mesh-line"/>${k.kinder.map(c => `<line x1="${k.x.toFixed(1)}" y1="${k.y.toFixed(1)}" x2="${c.x.toFixed(1)}" y2="${c.y.toFixed(1)}" class="mesh-line is-kind"/>`).join('')}`).join('');
  const deptKnoten = knoten.map(k => `<circle cx="${k.x.toFixed(1)}" cy="${k.y.toFixed(1)}" r="8" class="mesh-dept" style="--dept:${shipDeptFarbe(k.d.code)}"/><text x="${k.x.toFixed(1)}" y="${(k.y + 3).toFixed(1)}" class="mesh-code" text-anchor="middle">${esc(k.d.code)}</text>`).join('');
  const agentKnoten = knoten.flatMap(k => k.kinder.map(c => `<circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="2.2" class="mesh-agent" style="--status:${farbe(c.a.status)}"><title>${esc(c.a.rufname)} · ${esc(c.a.role)} · ${esc(c.a.status_text || c.a.status)}</title></circle>`)).join('');
  box.innerHTML = `<svg class="mesh-chart" viewBox="0 0 340 210" role="img" aria-label="Agenten-Mesh aus 11 Abteilungen und ihren Agenten">${linien}<circle cx="${cx}" cy="${cy}" r="12" class="mesh-core"/><text x="${cx}" y="${cy + 3}" class="mesh-code" text-anchor="middle">OPS</text>${deptKnoten}${agentKnoten}</svg>`;
}

async function starteBrain(){
  const cv = document.getElementById('brainCanvas');
  if(!cv) return;
  if(!brainAnsicht){
    try{
      const modul = await import('/static/brain2d.js?v=6');
      brainAnsicht = new modul.StrategyBrain(cv);
    }catch(e){
      const ziel = $('#siStages');
      if(ziel) ziel.innerHTML = `<div class="si-empty">Brain-Engine nicht geladen: ${esc((e && e.message) || e)}</div>`;
      return;
    }
  }
  brainAnsicht.setData(lernDaten);
  const bereich = document.querySelector('#v-ship');
  brainAnsicht.setActive(!!bereich && !bereich.hidden);
}

function renderAbteilung(){
  const proAbteilung = proAbteilungAusRuns();
  const meine = proAbteilung[auswahl.depSel] || [];
  const company = hatCompanyDaten();
  const cagenten = companyAgentenDept(auswahl.depSel);
  if(company && cagenten.length){
    const offen = cagenten.reduce((n,a)=>n+(Number(a.offene_aufgaben)||0), 0);
    const laeuft = cagenten.filter(a=>a.status==='laeuft').length;
    $('#roomTag').textContent = `${cagenten.length} Agenten · ${offen} offen${laeuft?` · ${laeuft} läuft`:''}`;
    $('#roomAgents').innerHTML = cagenten.map(a=>{
      const pill = a.status==='blockiert'?'r':a.status==='laeuft'?'b':a.status==='wartet'?'w':'g';
      const letzte = a.letzte_task && a.letzte_task.title && a.letzte_task.title !== a.role ? a.letzte_task.title : '';
      const teile = [esc(a.role)];
      if(a.offene_aufgaben) teile.push(`${a.offene_aufgaben} offen`);
      if(letzte) teile.push(esc(letzte));
      return `<div class="li"><span><b>${esc(a.rufname)}</b><small>${teile.join(' · ')}</small></span><span class="pill ${pill}">${esc(a.status_text)}</span></div>`;
    }).join('');
  }else{
    $('#roomTag').textContent = `${meine.length} Agenten · ${meine.filter(r=>r.ok).length} ohne Befund`;
    $('#roomAgents').innerHTML = meine.length ? meine.map(r=>`<div class="li"><span><b>${esc((r.agent||'').split(':')[1]||r.agent)}</b>
      <small>${esc(r.aufgabe)}</small></span><span class="pill ${r.ok?'':'r'}">${r.ok?'OK':'BEFUND'}</span></div>`).join('')
      : '<div class="empty">Noch kein Lauf für diese Abteilung.</div>';
  }
  $('#roomRuns').innerHTML = meine.length ? meine.map(r=>`<div class="li"><span><b style="font-weight:400">${esc(r.ergebnis)}</b>
    <small>${esc((r.agent||'').split(':')[1]||r.agent)}</small></span></div>`).join('')
    : '<div class="empty">Keine Rohrpost.</div>';
}

function renderShip(){
  if(!companyDaten && !companyLaden) ladeCompany();
  renderCompany();
  ladeLernen();
  ladeSekretariat();
  ladeSitzung();
  if(!shipZoomInit) setTimeout(() => fitShip(true), 250);
}

const SHIP_FARBEN = ['#38e8ff','#ff3fa4','#ffb84d','#9b6cff','#55e6a5','#ff7a59','#5aa9ff','#ff5edb','#c6ff5e','#ff9f43','#74ffd0'];

const SHIP_DEPT_NAMEN = { A:'Hauptzentrale', B:'Spider Intelligence', C:'Labor', D:'Trading Floor',
  E:'Forschungsabteilung', F:'Risikomanagement', G:'Wissenszentrum', H:'Entwicklungsabteilung',
  I:'Globale Intelligence', J:'Sicherheit', S:'Executive-Sekretariat' };

function shipDeptList(){
  const o = (companyDaten && companyDaten.overview) || {};
  const agenten = (companyDaten && companyDaten.agents && companyDaten.agents.agenten) || [];
  const depts = (o.abteilungen || []).slice();
  const seen = new Set(depts.map(d => d.code));
  agenten.forEach(a => {
    if(!seen.has(a.dept)){
      seen.add(a.dept);
      depts.push({ code:a.dept, name:a.dept_name || a.dept, agenten:0 });
    }
  });
  return depts.sort((a,b) => (a.code === 'S' ? 999 : a.code.charCodeAt(0)) - (b.code === 'S' ? 999 : b.code.charCodeAt(0)))
    .map(d => ({ ...d, name:SHIP_DEPT_NAMEN[d.code] || d.name, liste: agenten.filter(a => a.dept === d.code) }));
}

function shipStatusKey(a){
  return a.status === 'laeuft' ? 'laeuft' : a.status === 'blockiert' ? 'blockiert' : a.status === 'wartet' ? 'wartet' : 'frei';
}

const SHIP_ROOM_TYPEN = { A:'command', B:'server', C:'lab', D:'trading', E:'research', F:'risk',
  G:'archive', H:'workshop', I:'observatory', J:'security', S:'meeting' };

function shipDeptFarbe(code){
  const depts = shipDeptList();
  const i = depts.findIndex(d => d.code === code);
  return SHIP_FARBEN[(i >= 0 ? i : 0) % SHIP_FARBEN.length];
}

function shipDeptKnoepfe(depts, kompakt = false, filter = false){
  const titel = filter ? 'Abteilung im Schiff hervorheben' : 'Ersten Agenten dieser Abteilung öffnen';
  const gedrueckt = filter ? ' aria-controls="shipWorld" aria-pressed="false"' : '';
  return `<div class="sd-depts${kompakt ? ' sd-legend' : ''}">${depts.map(d => `<button type="button" class="sd-dept" data-dept="${esc(d.code)}" style="--dept:${shipDeptFarbe(d.code)}" title="${titel}"${gedrueckt}>
    <span class="sw"></span><b>${esc(d.code)} · ${esc(d.name)}</b><small>${d.liste.length}</small></button>`).join('')}</div>`;
}

function bindeShipDeptKnoepfe(side, agenten){
  side.querySelectorAll('[data-dept]').forEach(b => b.onclick = () => {
    const a = agenten.find(x => x.dept === b.dataset.dept);
    if(a) setShipSelection('agent', a.agent_id);
  });
}

function shipGewaehlteAbteilung(){
  if(shipDeptFilter) return shipDeptFilter;
  if(shipAuswahl.typ === 'dept') return shipAuswahl.id;
  if(shipAuswahl.typ !== 'agent') return null;
  const f = bgAgenten.get(shipAuswahl.id);
  return f ? f.a.dept : null;
}

function syncShipDeptFilter(){
  const world = $('#shipWorld');
  const legend = $('#shipLegend');
  const depts = world ? [...world.querySelectorAll('.bg-room[data-dept]')] : [];
  if(shipDeptFilter && depts.length && !depts.some(el => el.dataset.dept === shipDeptFilter)) shipDeptFilter = null;
  const aktiv = shipDeptFilter;
  const gewaehlt = shipGewaehlteAbteilung();
  if(world){
    world.classList.toggle('filter-aktiv', !!aktiv);
    depts.forEach(el => el.classList.toggle('is-filter-active', !!aktiv && el.dataset.dept === aktiv));
  }
  if(legend){
    legend.querySelectorAll('[data-dept]').forEach(b => {
      const on = !!aktiv && b.dataset.dept === aktiv;
      b.classList.toggle('is-active', on);
      b.classList.toggle('is-selected', !on && !!gewaehlt && b.dataset.dept === gewaehlt);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.title = on ? 'Filter lösen' : 'Abteilung im Schiff hervorheben';
    });
  }
}

function setShipDeptFilter(code){
  shipDeptFilter = shipDeptFilter === code ? null : code;
  syncShipDeptFilter();
}

function bindeShipFilterKnoepfe(box){
  box.querySelectorAll('[data-dept]').forEach(b => {
    b.onclick = () => setShipDeptFilter(b.dataset.dept);
  });
}

function syncShipLegend(){
  const box = $('#shipLegend');
  if(!box) return;
  const schmal = window.matchMedia('(max-width:760px)').matches;
  const zustand = String(schmal);
  if(box.dataset.schmal !== zustand){
    box.open = !schmal;
    box.dataset.schmal = zustand;
  }
}

function renderShipLegend(depts, agenten){
  const box = $('#shipLegend');
  if(!box) return;
  box.hidden = false;
  box.innerHTML = `<summary class="sl-head"><small>SEKTOREN · FILTER</small><b>${depts.length} ABTEILUNGEN</b><i class="sl-pfeil" aria-hidden="true"></i></summary>${shipDeptKnoepfe(depts, true, true)}`;
  syncShipLegend();
  bindeShipFilterKnoepfe(box);
  syncShipDeptFilter();
}

/* ==========================================================================
   BILD-RAUMSCHIFF
   Hintergrund ist das gemalte Schiff (static/raumschiff-bg.png, 1024 x 1536).
   Darüber liegen: anklickbare Räume mit eigenen Schildern, eine Canvas mit
   den animierten Agenten (Pixel-Figuren) und kleinen Effekten.
   Alle Koordinaten sind Bildpixel.
   ========================================================================== */

const BG_BILD = '/static/raumschiff-bg.png?v=2';
const BG_W = 1024, BG_H = 1536;
const BG_S = 2;                      // 1 Figuren-Pixel = 2 Bildpixel
const BG_LIFT_X = 158;               // Mitte des Liftschachts
const BG_LIFT_OBEN = 300, BG_LIFT_UNTEN = 1146;

/* Böden (Fusslinie) je Etage: 0 = Kommandodeck, 1..8 = Decks, 9 = Hangar */
const BG_BODEN = [305, 412, 512, 620, 738, 845, 947, 1040, 1142, 1265];
const BG_SCHILD_Y = [182, 340, 439, 545, 657, 765, 873, 970, 1067, 1171];
const BG_SPALTE = { L:[194, 438], M:[450, 694], R:[704, 958] };

/* rolle: dept = Abteilung, common = Gemeinschaftsraum, pause = Pausenraum, deko = nur Bild */
const BG_RAEUME = [
  { id:'deck',      r:0, x1:200, x2:920, sx:510, sw:212, bild:'ORAKEL',            rolle:'dept',   dept:'A' },
  { id:'trading',   r:1, s:'L', sx:308, sw:130, bild:'DAYTRADING BOT',             rolle:'dept',   dept:'D' },
  { id:'markt',     r:1, s:'M', sx:525, sw:152, bild:'MARKET ANALYSIS',            rolle:'dept',   dept:'I' },
  { id:'risiko',    r:1, s:'R', sx:782, sw:110, bild:'RISK CONTROL',               rolle:'dept',   dept:'F' },
  { id:'datalab',   r:2, s:'L', sx:302, sw:70,  bild:'DATA LAB',                   rolle:'dept',   dept:'C' },
  { id:'server',    r:2, s:'M', sx:560, sw:104, bild:'SERVER ROOM',                rolle:'dept',   dept:'J' },
  { id:'radio',     r:2, s:'R', sx:806, sw:106, bild:'RADIO & NEWS',               rolle:'dept',   dept:'B' },
  { id:'research',  r:3, s:'L', sx:316, sw:114, bild:'RESEARCH LAB',               rolle:'dept',   dept:'E' },
  { id:'aitrain',   r:3, s:'M', sx:562, sw:90,  bild:'AI TRAINING',                rolle:'deko' },
  { id:'archiv',    r:3, s:'R', sx:814, sw:76,  bild:'ARCHIVE',                    rolle:'dept',   dept:'G' },
  { id:'meeting',   r:4, s:'L', sx:305, sw:104, bild:'MEETING ROOM',               rolle:'common', common:'konf' },
  { id:'command',   r:4, s:'M', sx:545, sw:124, bild:'COMMAND SUPPORT',            rolle:'dept',   dept:'S' },
  { id:'quarters1', r:4, s:'R', sx:810, sw:114, bild:'LIVING QUARTERS',            rolle:'pause',  pause:'schlafen' },
  { id:'quarters2', r:5, s:'L', sx:302, sw:108, bild:'LIVING QUARTERS',            rolle:'pause',  pause:'schlafen' },
  { id:'lounge',    r:5, s:'M', sx:557, sw:56,  bild:'LOUNGE',                     rolle:'common', common:'agents', pause:'lounge' },
  { id:'kitchen',   r:5, s:'R', sx:813, sw:62,  bild:'KITCHEN',                    rolle:'pause',  pause:'kaffee' },
  { id:'canteen',   r:6, s:'L', sx:303, sw:62,  bild:'CANTEEN',                    rolle:'pause',  pause:'kaffee' },
  { id:'gym',       r:6, s:'M', sx:563, sw:36,  bild:'GYM',                        rolle:'pause',  pause:'sport' },
  { id:'medical',   r:6, s:'R', sx:815, sw:90,  bild:'MEDICAL BAY',                rolle:'deko' },
  { id:'greenhouse',r:7, s:'L', sx:308, sw:84,  bild:'GREENHOUSE',                 rolle:'pause',  pause:'lounge' },
  { id:'workshop',  r:7, s:'M', sx:560, sw:74,  bild:'WORKSHOP',                   rolle:'dept',   dept:'H' },
  { id:'charging',  r:7, s:'R', sx:817, sw:158, bild:'ROBOT CHARGING STATION',     rolle:'deko' },
  { id:'maint',     r:8, s:'L', sx:303, sw:90,  bild:'MAINTENANCE',                rolle:'deko' },
  { id:'engine',    r:8, s:'M', sx:564, sw:86,  bild:'ENGINE ROOM',                rolle:'deko' },
  { id:'reactor',   r:8, s:'R', sx:819, sw:62,  bild:'REACTOR',                    rolle:'deko' },
].map(rm => {
  const [x1, x2] = rm.s ? BG_SPALTE[rm.s] : [rm.x1, rm.x2];
  return { ...rm, x1, x2, y1:BG_SCHILD_Y[rm.r] - 16, y2:BG_BODEN[rm.r] + 6, boden:BG_BODEN[rm.r], sy:BG_SCHILD_Y[rm.r] };
});
const BG_RAUM = Object.fromEntries(BG_RAEUME.map(r => [r.id, r]));
const BG_PAUSE = BG_RAEUME.filter(r => r.pause);
const BG_PAUSE_TEXT = { schlafen:'Ruhequartier', lounge:'Erholung', kaffee:'Kaffeepause', sport:'Training' };

/* Gemeinschaftsräume tragen eigene deutsche Namen */
const BG_COMMON_NAME = { konf:'KONFERENZ', agents:'AGENTENRAUM' };

let bgAgenten = new Map();           // agent_id -> Figur mit Position und Ziel
let bgCanvas = null, bgCtx = null, bgTimer = null, bgLetzte = 0, bgTakt = 0, bgTaktZeit = 0;
let bgHover = null, bgErsterAufbau = true, bgBildOk = true;
let bgLiftKabine = { y: 520, ziel: 900 };

const PX_HAUT = ['#f4cfa6','#e2ad7f','#c88a58','#91603c','#5e3b25'];
const PX_HAAR = ['#2b1b12','#5a3a1e','#d6a94e','#141414','#a0522d','#e9e2d4','#ff5fb0','#3fd0ff','#7b4bff'];
const PX_HOSE = ['#24223a','#1d2b3c','#30263a','#262626'];

function pxHash(s){ let h = 2166136261; for(const c of String(s)){ h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }

function pxN(a, b, c){ let h = (a * 374761393 + b * 668265263 + c * 1442695041) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return (h ^ (h >>> 16)) >>> 0; }

function pxMix(a, b, f){
  const p = h => [1,3,5].map(i => parseInt(h.slice(i, i+2), 16));
  const x = p(a), y = p(b);
  return '#' + x.map((v,i) => Math.round(v + (y[i]-v) * f).toString(16).padStart(2,'0')).join('');
}

function pxPinsel(ctx){
  return {
    ctx,
    r(x, y, w, h, c){ if(w <= 0 || h <= 0) return; ctx.fillStyle = c; ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); },
    p(x, y, c){ ctx.fillStyle = c; ctx.fillRect(Math.round(x), Math.round(y), 1, 1); },
    a(alpha, fn){ const alt = ctx.globalAlpha; ctx.globalAlpha = alt * alpha; fn(); ctx.globalAlpha = alt; },
  };
}

/* Figur in Figuren-Pixeln: Füsse auf fy, ca. 7 x 12 Pixel gross */
function pxFigur(g, x, fy, look, pose, t, rechts){
  const { haut, haar, hemd, hose } = look;
  const auge = '#140c1c';
  const kante = pxMix(hemd, '#000000', .35), licht = pxMix(hemd, '#ffffff', .3);
  if(pose === 'sitzt'){
    const y = fy - 12, tipp = (t & 1) ? 1 : 0;
    g.r(x + 1, y, 3, 1, haar); g.r(x + 1, y + 1, 3, 2, haut); g.p(x + 1, y + 1, haar); g.p(x + 3, y + 1, auge);
    g.r(x, y + 3, 4, 4, hemd); g.p(x, y + 3, kante); g.p(x + 3, y + 3, licht);
    g.r(x + 4, y + 4 + tipp, 2, 1, hemd); g.p(x + 6, y + 4 + tipp, haut);
    g.r(x + 1, y + 7, 5, 1, hose); g.r(x + 5, y + 8, 1, 3, hose); g.r(x + 5, y + 11, 2, 1, '#0d0b12');
    return;
  }
  const y = fy - 12, schritt = pose === 'geht' ? (t & 1) : 0;
  const bob = (pose === 'wartet' && (t % 10 < 5)) || (pose === 'sport' && (t & 1)) ? 1 : 0;
  g.r(x + 1, y + bob, 3, 1, haar); g.r(x + 1, y + 1 + bob, 3, 2, haut);
  g.p(rechts ? x + 1 : x + 3, y + 1 + bob, haar); g.p(rechts ? x + 3 : x + 1, y + 1 + bob, auge);
  g.r(x, y + 3 + bob, 5, 4, hemd); g.p(x + 2, y + 3 + bob, licht); g.p(x, y + 6 + bob, haut); g.p(x + 4, y + 6 + bob, haut);
  if(pose === 'sport' && (t & 1)){ g.p(x - 1, y + 2, haut); g.p(x + 5, y + 2, haut); }
  g.r(x + 1, y + 7 + bob, 3, 1, kante); g.r(x + 1, y + 8, 3, 1, hose);
  if(schritt){ g.r(x, y + 9, 1, 2, hose); g.r(x + 4, y + 9, 1, 2, hose); g.p(x, y + 11, '#0d0b12'); g.p(x + 4, y + 11, '#0d0b12'); }
  else{ g.r(x + 1, y + 9, 1, 2, hose); g.r(x + 3, y + 9, 1, 2, hose); g.p(x + 1, y + 11, '#0d0b12'); g.p(x + 3, y + 11, '#0d0b12'); }
}

function pxBlase(g, x, y, art, t){
  if(art === 'alarm'){
    if(t % 4 >= 2) return;
    g.r(x, y, 5, 6, '#ff3355'); g.r(x + 1, y - 1, 3, 1, '#ff3355'); g.r(x + 1, y + 6, 3, 1, '#ff3355');
    g.r(x + 2, y + 1, 1, 3, '#ffffff'); g.p(x + 2, y + 5, '#ffffff');
    return;
  }
  g.r(x - 1, y + 1, 7, 5, '#f3ecff'); g.r(x, y, 5, 1, '#f3ecff'); g.p(x + 1, y + 6, '#f3ecff');
  if(art === 'zzz'){
    const k = (t >> 2) % 3;
    g.r(x + 1, y + 2, 3, 1, '#7b4bff'); g.p(x + 3, y + 3, '#7b4bff'); g.p(x + 2, y + 3, k ? '#7b4bff' : '#f3ecff'); g.r(x + 1, y + 4, 3, 1, '#7b4bff');
  }else if(art === 'kaffee'){
    g.r(x + 1, y + 3, 3, 2, '#8a5a3c'); g.p(x + 4, y + 3, '#8a5a3c'); g.p(x + 2, y + 2 - ((t >> 1) & 1), '#c9bfd8');
  }else if(art === 'herz'){
    g.p(x + 1, y + 2, '#ff5fb0'); g.p(x + 3, y + 2, '#ff5fb0'); g.r(x + 1, y + 3, 3, 1, '#ff5fb0'); g.p(x + 2, y + 4, '#ff5fb0');
  }else{
    for(let i = 0; i < 3; i++) g.p(x + i * 2, y + 3, i <= (t >> 1) % 3 ? '#e8a53a' : '#c9bfd8');
  }
}

/* Stuhl und kleiner Holo-Bildschirm für arbeitende Agenten */
function pxArbeitsplatz(g, x, fy, farbe, t){
  g.r(x - 1, fy - 9, 1, 6, '#3b3550'); g.r(x - 1, fy - 4, 5, 1, '#4d4666'); g.r(x + 1, fy - 3, 1, 2, '#2a2433'); g.r(x, fy - 1, 3, 1, '#1b1825');
  const hell = pxMix(farbe, '#ffffff', .4);
  g.a(.85, () => {
    g.r(x + 7, fy - 12, 4, 3, pxMix(farbe, '#000000', .45));
    g.r(x + 7, fy - 12, 4, 1, hell);
    g.p(x + 8 + (t % 3), fy - 10, '#ffffff');
  });
  g.a(.25, () => g.r(x + 6, fy - 13, 6, 5, farbe));
}

/* ---------- Zuordnung Agent -> Raum ---------- */

function bgHeimRaum(dept){
  return BG_RAEUME.find(r => r.rolle === 'dept' && r.dept === dept) || BG_RAUM.aitrain;
}

function bgPauseRaum(a){
  return BG_PAUSE[pxHash('pause' + a.agent_id) % BG_PAUSE.length];
}

function bgSitzplatz(raum, index, anzahl){
  const rand = raum.id === 'deck' ? 30 : 16;
  const breite = raum.x2 - raum.x1 - rand * 2;
  const schritt = breite / Math.max(1, anzahl);
  return raum.x1 + rand + (index + .5) * schritt;
}

function bgZufallX(raum, seed){
  const rand = 18;
  return raum.x1 + rand + (seed % 1000) / 1000 * (raum.x2 - raum.x1 - rand * 2);
}

/* Route: auf gleicher Etage direkt, sonst über den Lift */
function bgRoute(f, ziel){
  const wege = [];
  if(f.r === ziel.r){
    wege.push({ x:ziel.x, r:ziel.r });
  }else{
    wege.push({ x:BG_LIFT_X, r:f.r });
    wege.push({ x:BG_LIFT_X, r:ziel.r, lift:true });
    wege.push({ x:ziel.x, r:ziel.r });
  }
  return wege;
}

function bgPlane(f, sofort){
  let raum, x, modus;
  if(f.st === 'frei'){
    raum = bgPauseRaum(f.a);
    x = bgZufallX(raum, pxHash(f.id + bgTakt));
    modus = 'pause';
  }else{
    raum = f.heim;
    x = f.platz;
    modus = f.st === 'laeuft' ? 'arbeit' : 'steht';
  }
  f.raum = raum; f.modus = modus;
  const ziel = { x, r:raum.r };
  if(sofort){
    f.x = x; f.r = raum.r; f.y = BG_BODEN[raum.r]; f.wege = [];
  }else{
    f.wege = bgRoute(f, ziel);
  }
}

function bgSyncAgenten(agenten){
  const neu = new Map();
  const proRaum = {};
  agenten.forEach(a => { const id = bgHeimRaum(a.dept).id; (proRaum[id] = proRaum[id] || []).push(a); });
  agenten.forEach(a => {
    const heim = bgHeimRaum(a.dept);
    const geschwister = proRaum[heim.id];
    const idx = geschwister.indexOf(a);
    const platz = bgSitzplatz(heim, idx, geschwister.length);
    const st = shipStatusKey(a);
    let f = bgAgenten.get(a.agent_id);
    if(!f){
      f = { id:a.agent_id, a, look:pxLook(a), seed:pxHash(a.agent_id), heim, platz, st, x:0, y:0, r:0, wege:[], rechts:true, warte:0 };
      neu.set(a.agent_id, f);
      bgPlane(f, true);
      return;
    }
    const statusNeu = f.st !== st, heimNeu = f.heim !== heim || Math.abs(f.platz - platz) > 1;
    f.a = a; f.heim = heim; f.platz = platz; f.look = pxLook(a);
    if(statusNeu || heimNeu){ f.st = st; bgPlane(f, false); }
    neu.set(a.agent_id, f);
  });
  bgAgenten = neu;
}

/* ---------- Bewegung ---------- */

function bgBewege(f, dt){
  const tempo = 34, liftTempo = 95;
  if(f.wege.length){
    const w = f.wege[0];
    if(w.lift){
      const zielY = BG_BODEN[w.r];
      const d = zielY - f.y;
      const s = Math.sign(d) * Math.min(Math.abs(d), liftTempo * dt);
      f.y += s; f.imLift = true;
      if(Math.abs(zielY - f.y) < .5){ f.y = zielY; f.r = w.r; f.imLift = false; f.wege.shift(); }
      return;
    }
    const d = w.x - f.x;
    f.rechts = d >= 0;
    f.x += Math.sign(d) * Math.min(Math.abs(d), tempo * dt);
    f.y = BG_BODEN[f.r]; f.geht = true;
    if(Math.abs(w.x - f.x) < .5){ f.x = w.x; f.wege.shift(); }
    return;
  }
  f.geht = false; f.imLift = false;
  if(f.modus === 'pause'){
    f.warte -= dt;
    if(f.warte <= 0){
      const zufall = pxN(f.seed, Math.floor(bgTaktZeit), 3);
      if(zufall % 3 === 0){
        const nx = bgZufallX(f.raum, zufall >> 3);
        f.wege = [{ x:nx, r:f.r }];
      }
      f.warte = 3 + (zufall % 7);
    }
  }else if(f.modus === 'arbeit' || f.modus === 'steht'){
    f.rechts = true;
  }
}

/* ---------- Zeichnen ---------- */

function bgFigurZeichnen(ctx, g, f, t, dim){
  const x = Math.round(f.x), fy = Math.round(f.y);
  ctx.save();
  if(dim) ctx.globalAlpha = .22;
  const gewaehlt = shipAuswahl.typ === 'agent' && shipAuswahl.id === f.id;
  const hover = bgHover === f.id;
  if(gewaehlt || hover){
    ctx.fillStyle = gewaehlt ? 'rgba(255,63,164,.55)' : 'rgba(56,232,255,.45)';
    ctx.beginPath(); ctx.ellipse(x, fy + 1, 9, 2.5, 0, 0, Math.PI * 2); ctx.fill();
  }
  ctx.setTransform(BG_S, 0, 0, BG_S, x - 3 * BG_S, fy);
  if(f.imLift){
    // Kabine um die fahrende Figur
    g.a(.9, () => { g.r(-6, -16, 19, 17, '#1b2a44'); g.r(-6, -16, 19, 1, '#7af6ff'); g.r(-6, 0, 19, 1, '#7af6ff'); });
    g.a(.22, () => g.r(-5, -15, 17, 15, '#38e8ff'));
    pxFigur(g, 0, 0, f.look, 'steht', t, true);
  }else if(f.geht){
    pxFigur(g, 0, 0, f.look, 'geht', t, f.rechts);
  }else if(f.modus === 'arbeit'){
    pxArbeitsplatz(g, 0, 0, shipDeptFarbe(f.a.dept), t + (f.seed & 7));
    pxFigur(g, 0, 0, f.look, 'sitzt', t + (f.seed & 3), true);
  }else if(f.modus === 'steht'){
    pxFigur(g, 0, 0, f.look, f.st === 'wartet' ? 'wartet' : 'steht', t, true);
    pxBlase(g, 0, -20, f.st === 'blockiert' ? 'alarm' : 'denkt', t);
  }else{
    const art = f.raum.pause;
    pxFigur(g, 0, 0, f.look, art === 'sport' ? 'sport' : 'steht', t + (f.seed & 7), (f.seed & 1) === 0);
    if(((t + (f.seed % 40)) % 40) < 12){
      pxBlase(g, 0, -20, art === 'schlafen' ? 'zzz' : art === 'kaffee' ? 'kaffee' : art === 'sport' ? 'herz' : 'denkt', t);
    }
  }
  ctx.restore();
}

function bgEffekte(ctx, zeit){
  // Triebwerke flackern
  [[268, 1430, 26], [512, 1460, 30], [755, 1432, 26]].forEach(([x, y, r], i) => {
    const flacker = .55 + .25 * Math.sin(zeit * 9 + i * 2) + .12 * Math.sin(zeit * 23 + i);
    const grad = ctx.createRadialGradient(x, y - 20, 2, x, y, r * 2.2);
    grad.addColorStop(0, `rgba(220,255,255,${.55 * flacker})`);
    grad.addColorStop(.35, `rgba(56,232,255,${.35 * flacker})`);
    grad.addColorStop(1, 'rgba(56,232,255,0)');
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.ellipse(x, y + 10, r, r * 2.6, 0, 0, Math.PI * 2); ctx.fill();
  });
  // Hologramm-Globus pulsiert
  const puls = .1 + .08 * Math.sin(zeit * 2.2);
  const glob = ctx.createRadialGradient(510, 262, 8, 510, 262, 70);
  glob.addColorStop(0, `rgba(120,220,255,${puls + .08})`);
  glob.addColorStop(1, 'rgba(56,160,255,0)');
  ctx.fillStyle = glob;
  ctx.beginPath(); ctx.arc(510, 262, 70, 0, Math.PI * 2); ctx.fill();
  // Leerlauf-Kabine im Liftschacht
  const k = bgLiftKabine;
  const d = k.ziel - k.y;
  if(Math.abs(d) < 1){ k.ziel = BG_BODEN[1 + (pxN(Math.floor(zeit), 7, 1) % 8)]; }
  else k.y += Math.sign(d) * Math.min(Math.abs(d), 1.2);
  ctx.fillStyle = 'rgba(20,40,70,.85)'; ctx.fillRect(BG_LIFT_X - 19, k.y - 30, 38, 30);
  ctx.fillStyle = 'rgba(122,246,255,.9)'; ctx.fillRect(BG_LIFT_X - 19, k.y - 30, 38, 2); ctx.fillRect(BG_LIFT_X - 19, k.y - 2, 38, 2);
  ctx.fillStyle = 'rgba(56,232,255,.18)'; ctx.fillRect(BG_LIFT_X - 17, k.y - 28, 34, 26);
  // Blockierte Abteilungen: Raum pulsiert rot
  BG_RAEUME.forEach(raum => {
    if(raum.rolle !== 'dept') return;
    const block = [...bgAgenten.values()].some(f => f.heim === raum && f.st === 'blockiert');
    if(!block) return;
    ctx.fillStyle = `rgba(255,31,75,${.07 + .07 * Math.sin(zeit * 5)})`;
    ctx.fillRect(raum.x1, raum.y1 + 18, raum.x2 - raum.x1, raum.y2 - raum.y1 - 18);
  });
}

function bgZeichne(jetzt){
  if(!bgCtx) return;
  const ctx = bgCtx, g = pxPinsel(ctx);
  const zeit = jetzt / 1000;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, BG_W, BG_H);
  ctx.imageSmoothingEnabled = false;
  bgEffekte(ctx, zeit);
  const filter = shipDeptFilter;
  const liste = [...bgAgenten.values()].sort((a, b) => a.y - b.y);
  liste.forEach(f => bgFigurZeichnen(ctx, g, f, bgTakt, !!filter && f.a.dept !== filter));
  bgLabel();
}

function bgSchleife(jetzt){
  bgTimer = requestAnimationFrame(bgSchleife);
  const bereich = $('#v-ship');
  if(document.hidden || !bereich || bereich.hidden || !bgCtx) { bgLetzte = jetzt; return; }
  if(jetzt - bgLetzte < 50) return;          // ca. 20 Bilder pro Sekunde
  const dt = Math.min(.2, (jetzt - (bgLetzte || jetzt)) / 1000);
  bgLetzte = jetzt;
  bgTaktZeit += dt;
  if(Math.floor(bgTaktZeit / .17) !== bgTakt) bgTakt = Math.floor(bgTaktZeit / .17);
  bgAgenten.forEach(f => bgBewege(f, dt));
  bgZeichne(jetzt);
}

function bgStarteAnimation(){
  if(bgTimer) return;
  const ruhig = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(ruhig){ bgZeichne(performance.now()); return; }
  bgTimer = requestAnimationFrame(bgSchleife);
}

/* ---------- Treffer, Hover, Namensschild ---------- */

function bgPunktImBild(clientX, clientY){
  if(!bgCanvas) return null;
  const r = bgCanvas.getBoundingClientRect();
  if(!r.width) return null;
  return { x:(clientX - r.left) / r.width * BG_W, y:(clientY - r.top) / r.height * BG_H };
}

function bgAgentAmPunkt(clientX, clientY){
  const p = bgPunktImBild(clientX, clientY);
  if(!p) return null;
  let best = null, bestD = 1e9;
  bgAgenten.forEach(f => {
    if(shipDeptFilter && f.a.dept !== shipDeptFilter) return;
    const dx = Math.abs(p.x - f.x), dy = f.y - p.y;
    if(dx <= 9 && dy >= -3 && dy <= 28){
      const d = dx + Math.abs(dy - 12) * .5;
      if(d < bestD){ bestD = d; best = f; }
    }
  });
  return best ? best.id : null;
}

function bgLabel(){
  const el = $('#bgLabel');
  if(!el) return;
  const id = bgHover || (shipAuswahl.typ === 'agent' ? shipAuswahl.id : null);
  const f = id && bgAgenten.get(id);
  if(!f){ el.hidden = true; return; }
  const text = `${f.a.rufname} · ${f.a.status_text || f.st}`;
  if(el.dataset.text !== text){ el.textContent = text; el.dataset.text = text; }
  el.hidden = false;
  el.style.setProperty('--dept', shipDeptFarbe(f.a.dept));
  el.style.transform = `translate(${Math.round(f.x)}px, ${Math.round(f.y - 34)}px) translateX(-50%)`;
}

/* ---------- Aufbau ---------- */

function bgRaumZaehler(raum){
  const liste = [...bgAgenten.values()];
  if(raum.rolle === 'dept') return liste.filter(f => f.heim === raum).length;
  return liste.filter(f => f.raum === raum && f.modus === 'pause').length;
}

function bgRaumName(raum, depts){
  if(raum.rolle === 'dept'){
    const d = depts.find(x => x.code === raum.dept);
    return ((d && d.name) || SHIP_DEPT_NAMEN[raum.dept] || raum.dept).toUpperCase();
  }
  if(raum.rolle === 'common') return BG_COMMON_NAME[raum.common];
  return raum.bild;
}

function bgRaumHtml(raum, depts){
  const name = bgRaumName(raum, depts);
  const farbe = raum.rolle === 'dept' ? shipDeptFarbe(raum.dept) : raum.rolle === 'common' ? (raum.common === 'konf' ? '#ffb84d' : '#38e8ff') : '#9b8bb8';
  const klickbar = raum.rolle !== 'deko';
  const attr = raum.rolle === 'dept' ? `data-dept="${esc(raum.dept)}" data-bgraum="dept"`
    : raum.rolle === 'common' ? `data-common="${esc(raum.common)}" data-bgraum="common"`
    : raum.rolle === 'pause' ? `data-pause="${esc(raum.id)}" data-bgraum="pause"` : 'data-bgraum="deko"';
  const stil = `left:${raum.x1}px;top:${raum.y1}px;width:${raum.x2 - raum.x1}px;height:${raum.y2 - raum.y1}px;--dept:${farbe}`;
  const schild = raum.rolle === 'deko' || raum.rolle === 'pause' ? ''
    : `<span class="bg-schild" style="left:${raum.sx - raum.x1}px;top:${raum.sy - raum.y1}px;min-width:${raum.sw + 14}px">
        <i></i><b>${esc(name)}</b><em data-zahl="${esc(raum.id)}"></em></span>`;
  const tag = klickbar ? 'button type="button"' : 'span';
  const ende = klickbar ? 'button' : 'span';
  return `<${tag} class="bg-room is-${raum.rolle}" ${attr} data-raum="${esc(raum.id)}" style="${stil}" ${klickbar ? `aria-label="${esc(name)}"` : 'aria-hidden="true"'}>${schild}</${ende}>`;
}

function bgZaehlerAktualisieren(){
  BG_RAEUME.forEach(raum => {
    const el = document.querySelector(`#shipWorld [data-zahl="${raum.id}"]`);
    const n = bgRaumZaehler(raum);
    if(el) el.textContent = n ? String(n) : '';
    const knopf = document.querySelector(`#shipWorld [data-raum="${raum.id}"]`);
    if(knopf && raum.rolle === 'dept'){
      const liste = [...bgAgenten.values()].filter(f => f.heim === raum);
      knopf.classList.toggle('has-block', liste.some(f => f.st === 'blockiert'));
      knopf.classList.toggle('has-wait', liste.some(f => f.st === 'wartet'));
      knopf.classList.toggle('has-run', liste.some(f => f.st === 'laeuft'));
    }
  });
}

function pxLook(a){
  const h = pxHash(a.agent_id || a.rufname);
  return { haut:PX_HAUT[h % 5], haar:PX_HAAR[(h >> 4) % PX_HAAR.length], hemd:shipDeptFarbe(a.dept), hose:PX_HOSE[(h >> 8) % 4] };
}

function renderShipWorld(){
  const box = $('#shipWorld');
  if(!box) return;
  box.classList.remove('px-world', 'px-gross');
  box.classList.add('bg-world');
  if(!companyDaten){
    const legend = $('#shipLegend');
    if(legend){ legend.hidden = true; legend.innerHTML = ''; }
    bgCanvas = null; bgCtx = null;
    box.innerHTML = `<div class="empty">${companyFehler ? 'Company-API nicht erreichbar: ' + esc(companyFehler) : 'Agentenräume werden geladen …'}</div>`;
    renderShipDetail();
    return;
  }
  const depts = shipDeptList();
  const agenten = (companyDaten.agents && companyDaten.agents.agenten) || [];
  if(shipAuswahl.typ === 'agent' && !agenten.some(a => a.agent_id === shipAuswahl.id)) shipAuswahl = { typ:'overview' };
  bgSyncAgenten(agenten);

  // Das Grundgerüst nur einmal bauen, damit Figuren und Zoom beim 30-s-Refresh weiterlaufen.
  if(!box.querySelector('.bg-ship')){
    box.innerHTML = `
      <div class="bg-ship">
        <img class="bg-bild" src="${BG_BILD}" width="${BG_W}" height="${BG_H}" alt="" draggable="false">
        <div class="bg-fehlt" hidden>Bild fehlt: <code>static/raumschiff-bg.png</code></div>
        <canvas class="bg-cv" width="${BG_W}" height="${BG_H}" aria-hidden="true"></canvas>
        <div class="bg-rooms">${BG_RAEUME.map(r => bgRaumHtml(r, depts)).join('')}</div>
        <div class="bg-label" id="bgLabel" hidden></div>
        <div class="bg-status" id="bgStatus"></div>
      </div>`;
    const bild = box.querySelector('.bg-bild');
    bild.onerror = () => { bgBildOk = false; box.querySelector('.bg-fehlt').hidden = false; };
    bgCanvas = box.querySelector('.bg-cv');
    bgCtx = bgCanvas.getContext('2d');
    box.querySelectorAll('.bg-room[data-dept]').forEach(b => b.onclick = () => setShipSelection('dept', b.dataset.dept));
    box.querySelectorAll('.bg-room[data-common]').forEach(b => b.onclick = () => setShipSelection(b.dataset.common));
    box.querySelectorAll('.bg-room[data-pause]').forEach(b => b.onclick = () => setShipSelection('pause', b.dataset.pause));
    applyShipTransform();
    setTimeout(() => { if(!shipZoomInit) fitShip(true); }, 0);
  }
  const s = (companyDaten.overview && companyDaten.overview.agenten_status) || {};
  const aufgaben = (companyDaten.overview && companyDaten.overview.aufgaben) || {};
  const status = $('#bgStatus');
  if(status) status.innerHTML = `<i></i>${agenten.length} CREW · ${Number(s.aktiv) || 0} AKTIV · ${Number(s.blockiert) || 0} BLOCKIERT · ${Number(aufgaben.offen) || 0} OFFEN`;
  bgZaehlerAktualisieren();
  syncShipRaumAuswahl();
  renderShipLegend(depts, agenten);
  bgStarteAnimation();
  renderShipDetail();
  bgErsterAufbau = false;
}

function syncShipRaumAuswahl(){
  document.querySelectorAll('#shipWorld .bg-room').forEach(b => {
    const on = (shipAuswahl.typ === 'dept' && b.dataset.dept === shipAuswahl.id)
      || (shipAuswahl.typ === 'pause' && b.dataset.pause === shipAuswahl.id)
      || ((shipAuswahl.typ === 'agents' || shipAuswahl.typ === 'konf') && b.dataset.common === shipAuswahl.typ);
    b.classList.toggle('on', on);
    if(b.tagName === 'BUTTON') b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}

function shipWertText(wert){
  if(wert === null || wert === undefined) return '–';
  const roh = typeof wert === 'string' ? wert : JSON.stringify(wert);
  const text = String(roh ?? '–');
  return text.length > 220 ? text.slice(0, 217) + '…' : text;
}

function shipStandardEmpfaenger(a){
  const agenten = ((companyDaten && companyDaten.agents && companyDaten.agents.agenten) || [])
    .filter(x => x.agent_id !== a.agent_id && x.active !== false);
  const berichtet = agenten.find(x => x.agent_id === a.reports_to);
  return (berichtet || agenten.find(x => x.dept === a.dept) || agenten[0] || {}).agent_id || '';
}

function shipEmpfaengerOptionen(a, gewaehlt){
  const agenten = ((companyDaten && companyDaten.agents && companyDaten.agents.agenten) || [])
    .filter(x => x.agent_id !== a.agent_id && x.active !== false);
  const direkt = agenten.map(x => {
    const sel = x.agent_id === gewaehlt ? ' selected' : '';
    const deptName = SHIP_DEPT_NAMEN[x.dept] || x.dept_name || x.dept;
    return `<option value="${esc(x.agent_id)}"${sel}>${esc(x.rufname)} · ${esc(x.dept)} ${esc(deptName)}</option>`;
  }).join('');
  let html = direkt ? `<optgroup label="Direkt">${direkt}</optgroup>` : '';
  if(a.rank === 'leitung' || a.rank === 'sekretariat'){
    const depts = shipDeptList().filter(d => a.rank === 'sekretariat' || d.code === a.dept);
    const opt = depts.map(d => {
      const wert = 'dept:' + d.code;
      const sel = wert === gewaehlt ? ' selected' : '';
      return `<option value="${esc(wert)}"${sel}>Abteilung ${esc(d.code)} · ${esc(d.name)}</option>`;
    }).join('');
    if(opt) html += `<optgroup label="Abteilung">${opt}</optgroup>`;
  }
  if(['A1','S1','S2','S3'].includes(a.agent_id)){
    const sel = gewaehlt === 'all' ? ' selected' : '';
    html += `<optgroup label="Broadcast"><option value="all"${sel}>Alle aktiven Agenten</option></optgroup>`;
  }
  return html;
}

function shipDraftNeu(a){
  return { fuer:a.agent_id, an:shipStandardEmpfaenger(a), art:'status', betreff:'', text:'', belege:'', quittung:true };
}

function shipNachrichtHtml(m, a){
  const eingehend = String(m.to_agent) === String(a.agent_id);
  const partner = eingehend ? (m.from_rufname || m.from_agent) : (m.to_rufname || m.to_agent);
  const quittung = m.ack_at
    ? 'quittiert ' + esc(kurzZeit(m.ack_at) || '')
    : (eingehend ? 'offen' : 'ausgehend');
  const ack = eingehend && !m.ack_at
    ? `<button type="button" class="sd-msg-ack" data-ship-ack="${Number(m.id)}">Quittieren</button>` : '';
  const belege = Array.isArray(m.evidence) && m.evidence.length
    ? `<small class="sd-msg-evidence">Belege: ${m.evidence.map(x => esc(x)).join(' · ')}</small>` : '';
  return `<article class="sd-msg ${eingehend ? 'ist-eingang' : 'ist-ausgang'}">
    <div class="sd-msg-kopf"><b>${esc(m.subject || '(ohne Betreff)')}</b><span>${esc(m.kind || 'status')}</span></div>
    <small class="sd-msg-meta">${eingehend ? 'von' : 'an'} ${esc(partner || '–')} · ${esc(kurzZeit(m.created_at) || '–')} · ${quittung}</small>
    <p class="sd-msg-body">${esc(m.body || '')}</p>${belege}${ack}</article>`;
}

function shipKommunikationHtml(a){
  const detail = shipDetail && shipDetail.profil && shipDetail.profil.agent_id === a.agent_id ? shipDetail : null;
  const nachrichten = detail && Array.isArray(detail.nachrichten) ? detail.nachrichten : [];
  const erinnerungen = detail && Array.isArray(detail.erinnerungen) ? detail.erinnerungen : [];
  if(!shipDraft || shipDraft.fuer !== a.agent_id) shipDraft = shipDraftNeu(a);
  const draft = shipDraft;
  const arten = [['status','Status'],['handoff','Übergabe'],['question','Frage'],['answer','Antwort'],['task_request','Auftrag'],['task_result','Ergebnis'],['review_request','Review'],['review_result','Review-Ergebnis'],['alert','Alarm'],['decision','Entscheid']];
  const artOptionen = arten.map(([wert, text]) => `<option value="${wert}"${draft.art === wert ? ' selected' : ''}>${text}</option>`).join('');
  const formular = detail ? `<form class="sd-form" data-ship-form>
    <label>Empfänger<select name="an" data-ship-feld="an" required>${shipEmpfaengerOptionen(a, draft.an)}</select></label>
    <div class="sd-form-zeile">
      <label>Art<select name="art" data-ship-feld="art">${artOptionen}</select></label>
      <label class="sd-check"><input type="checkbox" name="quittung" data-ship-feld="quittung"${draft.quittung ? ' checked' : ''}> Quittung anfordern</label>
    </div>
    <label>Betreff<input name="betreff" maxlength="200" value="${esc(draft.betreff)}" data-ship-feld="betreff" required autocomplete="off"></label>
    <label>Nachricht<textarea name="text" rows="3" maxlength="8000" data-ship-feld="text" required>${esc(draft.text)}</textarea></label>
    <label>Belege <span>(kommagetrennt)</span><input name="belege" maxlength="2000" value="${esc(draft.belege)}" data-ship-feld="belege" placeholder="task:12, article:4821" autocomplete="off"></label>
    <button type="submit" class="sd-send">Nachricht senden</button>
  </form>` : '';
  const liste = nachrichten.length
    ? `<div class="sd-msg-liste">${nachrichten.map(m => shipNachrichtHtml(m, a)).join('')}</div>`
    : '<p class="sd-leer">Keine Nachrichten.</p>';
  const memory = erinnerungen.length ? `<div class="sd-memory-liste">${erinnerungen.map(e => `
    <div class="sd-memory"><div><b>${esc(e.scope)} · ${esc(e.key)}</b><small>${esc(kurzZeit(e.updated_at) || '–')}</small></div><code>${esc(shipWertText(e.value))}</code></div>`).join('')}</div>`
    : '<p class="sd-leer">Noch keine persönlichen Erinnerungen.</p>';
  const status = shipNachrichtStatus
    ? `<p class="sd-hinweis ${shipNachrichtStatus.typ}" role="status">${esc(shipNachrichtStatus.text)}</p>` : '';
  const fehler = shipDetailFehler
    ? `<p class="sd-hinweis fehler" role="status">${esc(shipDetailFehler)}</p>` : '';
  const laden = !detail
    ? (shipDetailLaden ? '<p class="sd-leer">Nachrichten und Erinnerungen werden geladen …</p>' : '')
    : '';
  return `<div class="sd-kommunikation" data-ship-kommunikation>
    <div class="sd-block">
      <div class="sd-block-kopf"><small>NACHRICHTEN${nachrichten.length ? ` · ${nachrichten.length}` : ''}</small>
        <button type="button" class="sd-mini" data-ship-detail-refresh${shipDetailLaden ? ' disabled' : ''}>${shipDetailLaden ? 'lädt …' : 'Aktualisieren'}</button></div>
      ${fehler}${status}${laden}${detail ? liste + formular : ''}
    </div>
    <div class="sd-block"><small>ERINNERUNGEN${erinnerungen.length ? ` · ${erinnerungen.length}` : ''}</small>
      ${detail ? memory : (shipDetailLaden ? '<p class="sd-leer">Wird geladen …</p>' : '')}</div>
  </div>`;
}

function ladeShipDetail(agentId, erzwingen = false){
  if(!erzwingen && shipDetailFuer === agentId && (shipDetailLaden || shipDetail)) return;
  const token = ++shipDetailAnfrage;
  shipDetailFuer = agentId;
  shipDetailLaden = true;
  shipDetailFehler = null;
  renderShipDetail(true);
  fetch(`/api/company/agents/${encodeURIComponent(agentId)}`, {cache:'no-store'})
    .then(async antwort => {
      const daten = await antwort.json().catch(() => ({}));
      if(!antwort.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
      return daten;
    })
    .then(daten => {
      if(token !== shipDetailAnfrage) return;
      shipDetail = daten;
    })
    .catch(e => {
      if(token !== shipDetailAnfrage) return;
      shipDetailFehler = String((e && e.message) || e);
    })
    .finally(() => {
      if(token !== shipDetailAnfrage) return;
      shipDetailLaden = false;
      renderShipDetail(true);
    });
}

function bindeShipKommunikation(side, a){
  const form = side.querySelector('[data-ship-form]');
  if(form){
    form.onsubmit = ev => { ev.preventDefault(); sendeShipNachricht(a, form); };
    form.querySelectorAll('[data-ship-feld]').forEach(el => {
      const key = el.dataset.shipFeld;
      const merken = () => {
        if(shipDraft && shipDraft.fuer === a.agent_id) shipDraft[key] = el.type === 'checkbox' ? el.checked : el.value;
      };
      el.addEventListener('input', merken);
      el.addEventListener('change', merken);
    });
  }
  side.querySelectorAll('[data-ship-ack]').forEach(btn => {
    btn.onclick = () => quittiereShipNachricht(a, Number(btn.dataset.shipAck), btn);
  });
  const refresh = side.querySelector('[data-ship-detail-refresh]');
  if(refresh) refresh.onclick = () => ladeShipDetail(a.agent_id, true);
}

async function sendeShipNachricht(a, form){
  const fuer = a.agent_id;
  const knopf = form.querySelector('button[type="submit"]');
  const wert = name => {
    const feld = form.querySelector(`[name="${name}"]`);
    return feld ? feld.value : '';
  };
  const an = wert('an');
  const belege = wert('belege').split(',').map(x => x.trim()).filter(Boolean);
  if(!an){
    shipNachrichtStatus = {typ:'fehler', text:'Bitte einen Empfänger wählen.'};
    renderShipDetail(true);
    return;
  }
  if(knopf){ knopf.disabled = true; knopf.textContent = 'Sendet …'; }
  try{
    const antwort = await fetch('/api/company/messages', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({
      from_agent:a.agent_id, to_agent:an, subject:wert('betreff'), body:wert('text'),
      kind:wert('art'), evidence:belege,
      requires_ack:Boolean(form.querySelector('[name="quittung"]')?.checked),
    })});
    const daten = await antwort.json().catch(() => ({}));
    if(!antwort.ok || !daten.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
    if(shipAuswahl.typ !== 'agent' || shipAuswahl.id !== fuer) return;
    const neue = Array.isArray(daten.messages) ? daten.messages : [];
    if(shipDetail){
      const ids = new Set(neue.map(m => Number(m.id)));
      shipDetail.nachrichten = [...neue, ...(shipDetail.nachrichten || []).filter(m => !ids.has(Number(m.id)))].slice(0, 25);
    }
    shipNachrichtStatus = {typ:'ok', text:`Nachricht an ${Number((daten.to_agents || []).length) || 1} Empfänger gesendet.`};
    shipDraft = shipDraftNeu(a);
    renderShipDetail(true);
  }catch(e){
    if(shipAuswahl.typ === 'agent' && shipAuswahl.id === fuer){
      shipNachrichtStatus = {typ:'fehler', text:String((e && e.message) || e)};
      renderShipDetail(true);
    }
  }
}

async function quittiereShipNachricht(a, id, knopf){
  const fuer = a.agent_id;
  if(knopf){ knopf.disabled = true; knopf.textContent = 'Quittiere …'; }
  try{
    const antwort = await fetch(`/api/company/messages/${id}/ack`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({agent_id:a.agent_id})});
    const daten = await antwort.json().catch(() => ({}));
    if(!antwort.ok || !daten.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
    if(shipAuswahl.typ !== 'agent' || shipAuswahl.id !== fuer) return;
    const m = (shipDetail && shipDetail.nachrichten || []).find(x => Number(x.id) === id);
    if(m) m.ack_at = (daten.nachricht && daten.nachricht.ack_at) || new Date().toISOString();
    shipNachrichtStatus = {typ:'ok', text:'Nachricht quittiert.'};
    renderShipDetail(true);
  }catch(e){
    if(shipAuswahl.typ === 'agent' && shipAuswahl.id === fuer){
      shipNachrichtStatus = {typ:'fehler', text:String((e && e.message) || e)};
      renderShipDetail(true);
    }
  }
}

function setShipSelection(typ, id){
  if(shipDeptFilter){
    const f = typ === 'agent' ? bgAgenten.get(id) : null;
    const passt = (f && f.a.dept === shipDeptFilter) || (typ === 'dept' && id === shipDeptFilter);
    if(!passt){
      shipDeptFilter = null;
      syncShipDeptFilter();
    }
  }
  shipAuswahl = (typ === 'agent' || typ === 'dept' || typ === 'pause') ? { typ, id } : { typ };
  if(typ === 'agent'){
    const a = ((companyDaten && companyDaten.agents && companyDaten.agents.agenten) || []).find(x => x.agent_id === id);
    if(shipDetailFuer !== id || !shipDetail){
      shipDetail = null;
      shipDetailFehler = null;
      shipNachrichtStatus = null;
      shipDraft = a ? shipDraftNeu(a) : null;
      ladeShipDetail(id);
    }
  }else{
    shipDetailAnfrage++;
    shipDetail = null;
    shipDetailFehler = null;
    shipDetailLaden = false;
    shipDetailFuer = null;
    shipNachrichtStatus = null;
    shipDraft = null;
  }
  syncShipRaumAuswahl();
  syncShipDeptFilter();
  renderShipDetail();
  const side = $('#shipSideInhalt'); if(side) side.scrollTop = 0;
}

function renderShipDetail(force = false){
  const side = $('#shipSideInhalt');
  if(!side) return;
  if(!companyDaten){
    side.innerHTML = `<span class="sd-kicker">RAUMSCHIFF</span><h2>Verbindung</h2><p>${companyFehler ? 'Company-API nicht erreichbar: ' + esc(companyFehler) : 'Agentenlage wird geladen …'}</p>`;
    return;
  }
  if(!force && shipAuswahl.typ === 'agent' && shipDetail && shipDetail.profil
     && shipDetail.profil.agent_id === shipAuswahl.id
     && side.querySelector('[data-ship-kommunikation]')) return;
  const depts = shipDeptList();
  const agenten = (companyDaten.agents && companyDaten.agents.agenten) || [];
  const s = (companyDaten.overview && companyDaten.overview.agenten_status) || {};
  const aufgaben = (companyDaten.overview && companyDaten.overview.aufgaben) || {};

  if(shipAuswahl.typ === 'agents'){
    side.innerHTML = `<span class="sd-kicker">GEMEINSCHAFTSRAUM</span><h2>Agentenraum</h2>
      <p>${agenten.length} Agenten in ${depts.length} Abteilungen. Eine Abteilung wählen, um ihren ersten Agenten zu öffnen.</p>
      <div class="sd-kpis"><div class="sd-kpi"><small>GESAMT</small><b>${agenten.length}</b></div>
        <div class="sd-kpi"><small>AKTIV</small><b>${Number(s.aktiv)||0}</b></div><div class="sd-kpi"><small>OFFEN</small><b>${Number(aufgaben.offen)||0}</b></div></div>
      <div class="sd-block"><small>ABTEILUNGEN</small>${shipDeptKnoepfe(depts)}</div>`;
    bindeShipDeptKnoepfe(side, agenten);
    return;
  }

  if(shipAuswahl.typ === 'dept'){
    const d = depts.find(x => x.code === shipAuswahl.id);
    if(d){
      const farbe = shipDeptFarbe(d.code);
      const raum = bgHeimRaum(d.code);
      const offen = d.liste.reduce((n, a) => n + (Number(a.offene_aufgaben) || 0), 0);
      const zahl = st => d.liste.filter(a => shipStatusKey(a) === st).length;
      const pill = st => st === 'blockiert' ? 'r' : st === 'laeuft' ? 'b' : st === 'wartet' ? 'w' : 'g';
      side.innerHTML = `<span class="sd-kicker">ABTEILUNG ${esc(d.code)} · ${esc(raum.bild)}</span>
        <div class="sd-head"><span class="sd-avatar" style="--dept:${farbe}">${esc(d.code)}</span>
          <span class="sd-head-txt"><small>${d.liste.length} CREW · ${offen} OFFEN</small><b>${esc(d.name)}</b></span></div>
        <div class="sd-kpis"><div class="sd-kpi"><small>LÄUFT</small><b>${zahl('laeuft')}</b></div>
          <div class="sd-kpi"><small>BLOCKIERT</small><b>${zahl('blockiert')}</b></div><div class="sd-kpi"><small>IN PAUSE</small><b>${zahl('frei')}</b></div></div>
        <div class="sd-block"><small>CREW · AGENT ANTIPPEN</small>
          <div class="sd-crew">${d.liste.map(a => {
            const st = shipStatusKey(a);
            return `<button type="button" class="sd-crew-row" data-crew="${esc(a.agent_id)}" style="--dept:${farbe}">
              <span class="sd-crew-av">${esc((a.rufname || '?').slice(0, 1).toUpperCase())}</span>
              <span class="sd-crew-txt"><b>${esc(a.rufname)}</b><small>${esc(a.role || '')}</small></span>
              <span class="pill ${pill(st)}">${esc(a.status_text || st)}</span></button>`;
          }).join('') || '<p class="sd-leer">Keine Agenten.</p>'}</div></div>`;
      side.querySelectorAll('[data-crew]').forEach(b => b.onclick = () => setShipSelection('agent', b.dataset.crew));
      return;
    }
    shipAuswahl = { typ:'overview' };
  }

  if(shipAuswahl.typ === 'pause'){
    const raum = BG_RAUM[shipAuswahl.id];
    if(raum){
      const gaeste = [...bgAgenten.values()].filter(f => f.raum === raum && f.modus === 'pause');
      side.innerHTML = `<span class="sd-kicker">PAUSENRAUM · ${esc(BG_PAUSE_TEXT[raum.pause] || 'Pause')}</span><h2>${esc(raum.bild)}</h2>
        <p>Hier erholen sich freie Agenten. Sobald ein Agent eine Aufgabe bekommt, fährt er mit dem Lift zurück in seine Abteilung.</p>
        <div class="sd-kpis"><div class="sd-kpi"><small>HIER</small><b>${gaeste.length}</b></div>
          <div class="sd-kpi"><small>FREI GESAMT</small><b>${Number(s.frei) || [...bgAgenten.values()].filter(f => f.st === 'frei').length}</b></div><div class="sd-kpi"><small>AKTIV</small><b>${Number(s.aktiv) || 0}</b></div></div>
        <div class="sd-block"><small>GÄSTE</small>
          <div class="sd-crew">${gaeste.map(f => `<button type="button" class="sd-crew-row" data-crew="${esc(f.id)}" style="--dept:${shipDeptFarbe(f.a.dept)}">
            <span class="sd-crew-av">${esc((f.a.rufname || '?').slice(0, 1).toUpperCase())}</span>
            <span class="sd-crew-txt"><b>${esc(f.a.rufname)}</b><small>${esc(f.a.dept)} · ${esc(SHIP_DEPT_NAMEN[f.a.dept] || f.a.dept_name || '')}</small></span></button>`).join('') || '<p class="sd-leer">Gerade niemand in Pause.</p>'}</div></div>`;
      side.querySelectorAll('[data-crew]').forEach(b => b.onclick = () => setShipSelection('agent', b.dataset.crew));
      return;
    }
    shipAuswahl = { typ:'overview' };
  }

  if(shipAuswahl.typ === 'konf'){
    const k = R && R.konferenz;
    if(!k){
      side.innerHTML = `<span class="sd-kicker">GEMEINSCHAFTSRAUM</span><h2>Konferenz</h2><p>Noch keine Konferenz abgehalten.</p>`;
      return;
    }
    side.innerHTML = `<span class="sd-kicker">GEMEINSCHAFTSRAUM</span><h2>Konferenz</h2>
      <p>${esc(k.beschluss || 'Kein Beschluss gespeichert.')}</p>
      <div class="sd-kpis"><div class="sd-kpi"><small>BERICHTE</small><b>${(k.berichte || []).length}</b></div>
        <div class="sd-kpi"><small>DISKUSSION</small><b>${(k.diskussion || []).length}</b></div><div class="sd-kpi"><small>MASSNAHMEN</small><b>${(k.massnahmen || []).length}</b></div></div>
      <div class="sd-block"><small>MODUS · ${esc(k.zeit ? kurzZeit(k.zeit) : '–')}</small><b>${esc(k.modus || '–')}</b></div>
      <div class="sd-block"><small>MASSNAHMEN</small>${(k.massnahmen || []).slice(0,4).map(m => `<div class="sd-measure"><b>${esc(m.beschreibung || '–')}</b>${esc(m.verantwortlicher || 'Nicht zugewiesen')}</div>`).join('') || '<p>Keine Massnahmen.</p>'}</div>`;
    return;
  }

  if(shipAuswahl.typ === 'agent'){
    const a = agenten.find(x => x.agent_id === shipAuswahl.id);
    if(a){
      const farbe = shipDeptFarbe(a.dept);
      const st = shipStatusKey(a);
      const letzte = a.letzte_task || null;
      if(!shipDraft || shipDraft.fuer !== a.agent_id) shipDraft = shipDraftNeu(a);
      side.innerHTML = `<span class="sd-kicker">AGENTENRAUM · ${esc(a.dept)}</span>
        <div class="sd-head"><span class="sd-avatar" style="--dept:${farbe}">${esc((a.rufname || '?').slice(0,1).toUpperCase())}</span>
          <span class="sd-head-txt"><small>${esc(a.agent_id)} · ${esc(a.station || '–')}</small><b>${esc(a.rufname)}</b></span></div>
        <p>${esc(a.role)} · ${esc(a.dept_name)}</p>
        <div class="sd-status ${st}"><span class="p"></span>${esc(a.status_text || a.status)}${a.active ? ' · an Bord' : ' · inaktiv'}</div>
        <div class="sd-kpis"><div class="sd-kpi"><small>OFFEN</small><b>${Number(a.offene_aufgaben)||0}</b></div>
          <div class="sd-kpi"><small>LÄUFT</small><b>${Number(a.davon_laufend)||0}</b></div><div class="sd-kpi"><small>BLOCKIERT</small><b>${Number(a.davon_blockiert)||0}</b></div></div>
        <div class="sd-block"><small>AUFTRAG</small><p>${esc(a.mission || 'Keine Mission hinterlegt.')}</p></div>
        <div class="sd-block"><small>LETZTE AUFGABE</small><b>${esc(letzte && letzte.title ? letzte.title : 'Keine Aufgabe')}</b><p>${esc(letzte && letzte.state_text ? letzte.state_text : '–')}</p></div>
        <div class="sd-block"><small>BERICHTET AN</small><b>${esc(a.reports_to || '–')}</b><p>Autonomie ${esc(a.autonomy ?? '–')} · Abteilung ${esc(a.dept)}</p></div>
        ${shipKommunikationHtml(a)}`;
      bindeShipKommunikation(side, a);
      return;
    }
    shipAuswahl = { typ:'overview' };
  }

  side.innerHTML = `<span class="sd-kicker">SCHIFFSLAGE</span><h2>${agenten.length} Agenten an Bord</h2>
    <p>${depts.length} Abteilungen auf ${BG_RAEUME.length} Räumen verteilt.</p>
    <div class="sd-kpis"><div class="sd-kpi"><small>AKTIV</small><b>${Number(s.aktiv)||0}</b></div>
      <div class="sd-kpi"><small>BLOCKIERT</small><b>${Number(s.blockiert)||0}</b></div><div class="sd-kpi"><small>OFFEN</small><b>${Number(aufgaben.offen)||0}</b></div></div>
    <div class="sd-block"><small>BEDIENUNG</small><b>Figur oder Raum antippen</b><p>Eine Figur öffnet den Agenten, ein Raum die ganze Abteilung. Freie Agenten machen Pause in Kitchen, Lounge, Gym und Quartieren. Ziehen verschiebt das Schiff. Mit +/−, Mausrad oder zwei Fingern zoomen; «Fit» zeigt alles.</p></div>
    <div class="sd-block"><small>COMMON ROOMS</small><p>Agentenraum und Konferenz liegen als eigene Räume oben im Querschnitt.</p></div>`;
}

function applyShipTransform(){
  const vp = $('#shipViewport'), w = $('#shipWorld');
  if(!w) return;
  /* Mindestens 72 px des Schiffskörpers bleiben an jedem Rand im Viewport;
     der Innenabstand der Welt zählt nicht als Schiff. Gilt für
     Ziehen, Pinch, Mausrad, +/− und Fit, weil alle über diese Funktion laufen. */
  const schiff = w.querySelector('.bg-ship');
  if(vp && vp.clientWidth && schiff && schiff.offsetWidth && schiff.offsetHeight){
    const breite = schiff.offsetWidth * shipZoom;
    const hoehe = schiff.offsetHeight * shipZoom;
    const links = schiff.offsetLeft * shipZoom;
    const oben = schiff.offsetTop * shipZoom;
    const sichtbarX = Math.min(SHIP_MINDEST_SICHTBAR, breite);
    const sichtbarY = Math.min(SHIP_MINDEST_SICHTBAR, hoehe);
    shipX = Math.max(sichtbarX - links - breite,
                     Math.min(vp.clientWidth - sichtbarX - links, shipX));
    shipY = Math.max(sichtbarY - oben - hoehe,
                     Math.min(vp.clientHeight - sichtbarY - oben, shipY));
  }
  w.style.transform = `translate(${shipX}px, ${shipY}px) scale(${shipZoom})`;
  const z = $('#shipZoomWert'); if(z) z.textContent = `${Math.round(shipZoom * 100)} %`;
}

function fitShip(start = false){
  const vp = $('#shipViewport'), w = $('#shipWorld');
  if(!vp || !w || !vp.clientWidth || !w.offsetWidth) return;
  if(!w.querySelector('.bg-ship')) return;
  const faktor = Math.min((vp.clientWidth - 18) / w.offsetWidth, (vp.clientHeight - 18) / w.offsetHeight, 1);
  /* Bei 240 px ist der feste Mindestzoom 0,16 breiter als der Viewport.
     Dort darf der Fit-Zoom bis auf den tatsächlichen Faktor sinken. */
  const mindestZoom = vp.clientWidth <= 260 ? 0.1 : 0.16;
  /* Desktop startet bewusst als grosser, lesbarer Ausschnitt statt als
     winziger Gesamtüberblick. Der Fit-Knopf setzt weiterhin den echten Fit. */
  const startAnsicht = vp.clientWidth >= 900 && (start || shipStartNoch);
  const startZoom = !startAnsicht ? faktor
    : Math.max(faktor, Math.min(0.78, Math.max(0.64, faktor * 1.5)));
  shipZoom = Math.max(mindestZoom, Math.min(2.5, startZoom));
  shipX = (vp.clientWidth - w.offsetWidth * shipZoom) / 2;
  shipY = startAnsicht ? 76 : (vp.clientHeight - w.offsetHeight * shipZoom) / 2;
  shipZoomInit = true;
  if(startAnsicht){ shipStartNoch = false; shipStartZeit = performance.now(); }
  applyShipTransform();
}

function zoomShip(faktor){
  const vp = $('#shipViewport');
  if(!vp) return;
  const alt = shipZoom;
  const neu = Math.max(0.22, Math.min(2.5, shipZoom * faktor));
  if(neu === alt) return;
  const mx = vp.clientWidth / 2, my = vp.clientHeight / 2;
  shipX = mx - (mx - shipX) * (neu / alt);
  shipY = my - (my - shipY) * (neu / alt);
  shipZoom = neu;
  applyShipTransform();
}

function initShipControls(){
  const vp = $('#shipViewport');
  if(!vp) return;
  vp.querySelectorAll('[data-ship-zoom]').forEach(b => b.onclick = () => {
    if(b.dataset.shipZoom === 'in') zoomShip(1.18);
    else if(b.dataset.shipZoom === 'out') zoomShip(0.85);
    else fitShip();
  });
  vp.addEventListener('wheel', e => {
    if(e.target.closest('.ship-zoom')) return;
    e.preventDefault();
    zoomShip(e.deltaY < 0 ? 1.12 : 0.89);
  }, { passive:false });

  // Maus und Touch teilen sich denselben Pointerpfad. Ein zweiter Finger
  // zoomt um den Berührungsmittelpunkt; ein einzelner Finger verschiebt.
  const zeiger = new Map();
  let drag = null, pinch = null, klickGesperrt = false, sperrTimer = null;
  const abstand = (a,b) => Math.hypot(a.x-b.x, a.y-b.y);
  const sperreKlick = () => {
    klickGesperrt = true;
    clearTimeout(sperrTimer);
    sperrTimer = setTimeout(() => { klickGesperrt = false; }, 400);
  };
  const startePinch = () => {
    if(zeiger.size < 2) return;
    const [a,b] = [...zeiger.values()];
    const mx = (a.x+b.x)/2, my = (a.y+b.y)/2;
    pinch = {
      abstand: Math.max(1, abstand(a,b)),
      zoom: shipZoom,
      mx, my,
      wx: (mx - shipX) / shipZoom,
      wy: (my - shipY) / shipZoom,
    };
    drag = null;
  };
  vp.addEventListener('click', e => {
    if(!klickGesperrt) return;
    e.preventDefault();
    e.stopPropagation();
    klickGesperrt = false;
    clearTimeout(sperrTimer);
  }, true);

  vp.addEventListener('pointerdown', e => {
    klickGesperrt = false;
    clearTimeout(sperrTimer);
    if(e.target.closest('.ship-zoom')) return;
    if(e.pointerType === 'mouse' && e.button !== 0) return;
    zeiger.set(e.pointerId, { x:e.clientX, y:e.clientY });
    try { vp.setPointerCapture(e.pointerId); } catch {}
    if(zeiger.size === 1){
      drag = { x:e.clientX, y:e.clientY, sx:shipX, sy:shipY, bewegt:false };
      pinch = null;
    }else if(zeiger.size === 2){
      startePinch();
      sperreKlick();
    }
  }, { passive:true });

  vp.addEventListener('pointermove', e => {
    if(e.pointerType === 'mouse' && !drag){
      const id = bgAgentAmPunkt(e.clientX, e.clientY);
      if(id !== bgHover){
        bgHover = id;
        vp.classList.toggle('ist-figur', !!id);
      }
    }
    if(!zeiger.has(e.pointerId)) return;
    zeiger.set(e.pointerId, { x:e.clientX, y:e.clientY });
    if(pinch && zeiger.size >= 2){
      const [a,b] = [...zeiger.values()];
      const faktor = Math.max(1, abstand(a,b)) / pinch.abstand;
      const neu = Math.max(0.22, Math.min(2.5, pinch.zoom * faktor));
      const mx = (a.x+b.x)/2, my = (a.y+b.y)/2;
      shipZoom = neu;
      shipX = mx - pinch.wx * neu;
      shipY = my - pinch.wy * neu;
      applyShipTransform();
      sperreKlick();
      e.preventDefault();
      return;
    }
    if(!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if(!drag.bewegt && Math.hypot(dx,dy) > 8){
      drag.bewegt = true;
      sperreKlick();
    }
    if(!drag.bewegt) return;
    shipX = drag.sx + dx;
    shipY = drag.sy + dy;
    applyShipTransform();
    e.preventDefault();
  }, { passive:false });

  const beenden = e => {
    const warDrag = !!(drag && drag.bewegt);
    // Pointer-Capture leitet den Klick auf den Viewport um. Für einen echten
    // Mausklick ohne Ziehen wählen wir deshalb den Raum unter dem Zeiger.
    if(e.type === 'pointerup' && !warDrag && !pinch && !e.target.closest('.ship-zoom')){
      // Zuerst eine Figur unter dem Zeiger, sonst der Raum darunter.
      const agentId = bgAgentAmPunkt(e.clientX, e.clientY);
      const ziel = agentId ? null : document.elementFromPoint(e.clientX, e.clientY)
        ?.closest('#shipWorld .bg-room[data-bgraum]:not([data-bgraum="deko"])');
      if(agentId){
        sperreKlick();
        setShipSelection('agent', agentId);
      }else if(ziel){
        sperreKlick();
        if(ziel.dataset.dept) setShipSelection('dept', ziel.dataset.dept);
        else if(ziel.dataset.pause) setShipSelection('pause', ziel.dataset.pause);
        else if(ziel.dataset.common) setShipSelection(ziel.dataset.common);
      }
    }
    zeiger.delete(e.pointerId);
    if(zeiger.size < 2) pinch = null;
    if(zeiger.size === 1){
      const p = [...zeiger.values()][0];
      drag = { x:p.x, y:p.y, sx:shipX, sy:shipY, bewegt:false };
    }else if(zeiger.size === 0){
      drag = null;
    }
  };
  vp.addEventListener('pointerup', beenden);
  vp.addEventListener('pointercancel', beenden);
  let resizeTimer = null;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      const bereich = $('#v-ship');
      syncShipLegend();
      if(bereich && !bereich.hidden && performance.now() - shipStartZeit > 1200) fitShip();
    }, 160);
  });
}

initShipControls();

export function shipAktiviere(){
  if(!companyTimer){ ladeCompany(); companyTimer = setInterval(() => { ladeCompany(); ladeLernen(); }, 30000); }
  ladeLernen();
  starteBrain();
}

export function shipDeaktiviere(){
  if(companyTimer){ clearInterval(companyTimer); companyTimer = null; }
  if(brainAnsicht) brainAnsicht.setActive(false);
}

export { ladeCompany, renderShip };
