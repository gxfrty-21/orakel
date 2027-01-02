/* Research: Selbstlernschleife, Strategie-Brain, Gewichte, Heatmap und Stufen.
   Die Daten sind rein lesend; geschrieben wird nur über den Neuberechnen-Knopf. */
import { $, esc, num, toast } from '../kern/helfer.js?v=197';

let lernDaten = null, lernFehler = null, ladeVersprechen = null;
let brainAnsicht = null, brainVersprechen = null;

export function getLernDaten(){ return lernDaten; }

/** Einheitlicher Zustand für Loop-Karte und Lernwerte-Bereich. */
export function lernZustand(){
  const state = lernFehler ? 'fehler' : (lernDaten || {}).data_state || 'laden';
  const text = lernFehler ? 'API-FEHLER' : state === 'live' ? 'LERNGRUNDLAGE DA'
    : state === 'partial' ? 'TEILSTAND' : state === 'empty' ? 'OHNE LERNGRUNDLAGE' : 'LÄDT';
  return { state, text };
}

export function lernZahl(wert, stellen = 0){
  const n = Number(wert);
  return Number.isFinite(n) ? num(n, stellen) : '–';
}

function lernPct(wert, stellen = 0){
  const n = Number(wert);
  return Number.isFinite(n) ? (n * 100).toFixed(stellen) + ' %' : '–';
}

function backtestLauf(iso){
  const d = new Date(iso || '');
  if(!iso || isNaN(d.getTime())) return String(iso || '');
  return d.toLocaleString('de-CH', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Europe/Zurich',
  });
}

/** Lädt den Lernstand. `neu` erzwingt einen frischen Aufruf für Research. */
export async function ladeLernen({ neu = false } = {}){
  if(ladeVersprechen) return ladeVersprechen;
  if(!neu && lernDaten) return lernDaten;
  ladeVersprechen = (async () => {
    try{
      const antwort = await fetch('/api/company/learning', {cache:'no-store'});
      const daten = await antwort.json().catch(() => ({}));
      if(!antwort.ok || !daten.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
      lernDaten = daten;
      lernFehler = null;
      return daten;
    }catch(e){
      lernFehler = String((e && e.message) || e);
      return null;
    }
  })();
  try{
    return await ladeVersprechen;
  }finally{
    ladeVersprechen = null;
  }
}

export async function aktualisiereLernen(){
  const knopf = $('#lernRefresh');
  if(knopf){ knopf.disabled = true; knopf.textContent = 'Berechnet …'; }
  try{
    const antwort = await fetch('/api/company/learning/refresh', {method:'POST'});
    const daten = await antwort.json().catch(() => ({}));
    if(!antwort.ok || !daten.ok) throw new Error(daten.fehler || ('HTTP ' + antwort.status));
    lernDaten = daten;
    lernFehler = null;
    const hatGewichte = Array.isArray(daten.strategien) && daten.strategien.length > 0;
    toast(hatGewichte
      ? 'Strategiegewichte aus echten Trades gespeichert.'
      : 'Keine Gewichte gespeichert: Grundlage fehlt.');
  }catch(e){
    lernFehler = String((e && e.message) || e);
  }finally{
    if(knopf){ knopf.disabled = false; knopf.textContent = 'Neu berechnen'; }
    renderLernPanel();
    starteBrain();
  }
}

/* Backtest-P&L in Research: der letzte abgeschlossene Lauf als Hauptzahl,
   daneben die Gesamtsumme aller Trades und ihr kumulierter Verlauf. Alle
   Werte kommen aus /api/company/learning; ohne Lauf bleibt die Hauptzahl leer. */
function renderPnlKurve(verlauf, gesamtTrades, zustand = ''){
  const svg = $('#siPnlKurve');
  if(!svg) return;
  const text = $('#siPnlKurveText');
  const nullLinie = $('#siPnlNull');
  const nullText = $('#siPnlNullLabel');
  const ende = $('#siPnlEnde');
  const werte = verlauf.map(t => Number(t.kumuliert)).filter(Number.isFinite);
  if(werte.length < 2){
    svg.setAttribute('hidden', '');
    nullLinie?.setAttribute('hidden', '');
    nullText?.setAttribute('hidden', '');
    ende?.setAttribute('hidden', '');
    svg.classList.remove('is-pos', 'is-neg');
    if(text) text.textContent = zustand === 'laedt' ? 'Wird geladen …'
      : zustand === 'fehler' ? 'Keine Daten' : 'Noch kein Verlauf';
    return;
  }
  const breite = 320, hoehe = 72, rand = 6;
  // Die Null gehört zum Wertebereich, damit die Null-Linie immer sichtbar ist.
  const min = Math.min(0, ...werte), max = Math.max(0, ...werte);
  const spanne = max - min || 1;
  const x = i => rand + (i / (werte.length - 1)) * (breite - rand * 2);
  const y = wert => hoehe - rand - ((wert - min) / spanne) * (hoehe - rand * 2);
  const nullY = y(0);
  const linie = werte.map((wert, i) =>
    `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(wert).toFixed(1)}`).join(' ');
  const flaeche = `${linie} L${x(werte.length - 1).toFixed(1)},${nullY.toFixed(1)} L${x(0).toFixed(1)},${nullY.toFixed(1)} Z`;
  $('#siPnlLinie')?.setAttribute('d', linie);
  $('#siPnlFlaeche')?.setAttribute('d', flaeche);
  if(nullLinie){
    nullLinie.setAttribute('x1', rand);
    nullLinie.setAttribute('x2', breite - rand);
    nullLinie.setAttribute('y1', nullY.toFixed(1));
    nullLinie.setAttribute('y2', nullY.toFixed(1));
    nullLinie.removeAttribute('hidden');
  }
  if(nullText){
    nullText.setAttribute('x', rand);
    nullText.setAttribute('y', (nullY < 18 ? nullY + 16 : nullY - 5).toFixed(1));
    nullText.removeAttribute('hidden');
  }
  if(ende){
    ende.setAttribute('cx', x(werte.length - 1).toFixed(1));
    ende.setAttribute('cy', y(werte[werte.length - 1]).toFixed(1));
    ende.removeAttribute('hidden');
  }
  svg.removeAttribute('hidden');
  // Die Werte sind kumuliert; die Beschriftung nennt die gezeigten Trades.
  if(text) text.innerHTML = gesamtTrades > werte.length
    ? `Kumuliert · letzte <span class="si-mono">${lernZahl(werte.length)}</span> Trades`
    : `Kumuliert · <span class="si-mono">${lernZahl(werte.length)}</span> Trades`;
}

function renderPnl(){
  const box = $('#siPnl');
  if(!box) return;
  const l = lernDaten || {};
  const hud = l.hud || {};
  const q = l.quellen || {};
  const laedt = !lernDaten && !lernFehler;
  const ohneDaten = Boolean(lernFehler) && !lernDaten;
  const veraltet = Boolean(lernFehler) && Boolean(lernDaten);
  const abgeschlossen = hud.status === 'abgeschlossen';
  const unvollstaendig = hud.status === 'unvollstaendig';
  const nettoGueltig = hud.netto_summe != null && hud.netto_summe !== ''
    && Number.isFinite(Number(hud.netto_summe));
  const fertig = !ohneDaten && abgeschlossen && nettoGueltig;
  const pnl = Number(hud.netto_summe);
  box.classList.toggle('is-leer', !fertig);
  box.classList.toggle('is-fehler', Boolean(lernFehler));
  box.classList.toggle('is-pos', fertig && pnl > 0);
  box.classList.toggle('is-neg', fertig && pnl < 0);
  const wert = $('#siPnlWert');
  if(wert) wert.textContent = fertig ? (pnl > 0 ? '+' : '') + num(pnl, 2) : '–';
  const basis = $('#siPnlBasis');
  if(basis) basis.textContent = ohneDaten ? 'Lern-API nicht erreichbar'
    : laedt ? 'Lernstand wird geladen'
    : veraltet ? 'Letzter geladener Stand · Aktualisierung fehlgeschlagen'
    : fertig ? 'Letzter abgeschlossener Lauf'
    : unvollstaendig ? 'Unvollständiger Lauf'
    : abgeschlossen ? 'Lauf ohne gültige Netto-Summe'
    : 'Kein abgeschlossener Lauf';
  const meta = $('#siPnlMeta');
  const lauf = hud.lauf ? backtestLauf(hud.lauf) : '';
  if(meta) meta.innerHTML = ohneDaten
    ? 'Die Lern-API antwortet nicht; es gibt keine Zahlen zum Anzeigen.'
    : laedt ? 'Die Karte füllt sich, sobald der Lernstand antwortet.'
    : fertig ? `<span class="si-mono">${lernZahl(hud.trades)}</span> Backtest-Trades${lauf ? ` · Lauf <span class="si-mono">${esc(lauf)}</span>` : ''}`
    : unvollstaendig
      ? 'Der markierte Lauf hat keine passenden Validierungen; die P&L bleibt leer.'
    : abgeschlossen
      ? 'Der Lauf meldet keine gültige Netto-Summe; die P&L bleibt leer.'
      : 'Sobald ein Lauf abgeschlossen ist, steht hier sein Netto.';
  const gesamtWert = Number(q.netto_summe);
  const hatGesamt = !ohneDaten && !laedt && Number.isFinite(gesamtWert) && Number(q.trades) > 0;
  const gesamt = $('#siPnlGesamt');
  if(gesamt){
    gesamt.textContent = hatGesamt ? (gesamtWert > 0 ? '+' : '') + num(gesamtWert, 2) : '–';
    gesamt.classList.toggle('is-pos', hatGesamt && gesamtWert > 0);
    gesamt.classList.toggle('is-neg', hatGesamt && gesamtWert < 0);
  }
  const split = $('#siPnlSplit');
  if(split){
    if(ohneDaten) split.textContent = 'Keine Daten';
    else if(laedt) split.textContent = 'Wird geladen …';
    else if(hatGesamt){
      const quote = Number(q.trades) > 0 && Number.isFinite(Number(q.gewinn_trades))
        ? num(Number(q.gewinn_trades) / Number(q.trades) * 100, 1) + ' %' : '–';
      split.innerHTML = `<div class="si-zahl"><span>Trades</span><b>${lernZahl(q.trades)}</b></div>
        <div class="si-zahl"><span>Gewinn</span><b>${lernZahl(q.gewinn_trades)}</b></div>
        <div class="si-zahl"><span>Verlust</span><b>${lernZahl(q.verlust_trades)}</b></div>
        <div class="si-zahl"><span>Trefferquote</span><b>${quote}</b></div>`;
    } else split.textContent = 'Noch keine geschlossenen Trades';
  }
  renderPnlKurve(ohneDaten || laedt ? [] : (Array.isArray(l.verlauf) ? l.verlauf : []),
    Number(q.trades) || 0, laedt ? 'laedt' : ohneDaten ? 'fehler' : '');
}

/* Echte MT5-Demo-Trades sind die Grundlage des Loops. Ohne Trades, ohne
   lesbare Historie oder ohne Zuordnung darf kein Gewicht entstehen. */
function echteBasis(daten){
  const e = (daten && daten.echte_trades) || {};
  const status = String(e.status || '');
  const anzahl = Number(e.anzahl) || 0;
  const zugeordnet = Number(e.zugeordnet) || 0;
  const lesbar = status === 'live' || status === 'leer';
  return {
    e, status, anzahl, zugeordnet, lesbar,
    leer: status === 'leer',
    grundlage: lesbar && anzahl > 0 && zugeordnet > 0,
    fehler: e.fehler || (status === 'nicht_geprueft' ? 'MT5-Demo-Trades wurden nicht gelesen.' : status === '' ? 'Grundlage nicht gemeldet' : ''),
  };
}

export function renderLernPanel(){
  const box = $('#lernPanel');
  if(!box) return;
  const l = lernDaten || {};
  const liste = Array.isArray(l.strategien) ? l.strategien : [];
  const { state, text: stateText } = lernZustand();
  const badge = $('#siState');
  if(badge){ badge.className = 'si-state is-' + state; badge.textContent = stateText; }
  const brainTag = $('#siBrainTag');
  if(brainTag) brainTag.textContent = `${liste.length} STRATEGIEN`;
  const basis = echteBasis(lernDaten);
  const weightsTag = $('#siWeightsTag');
  const stand = l.speicherstand || {};
  const gespeichertAnzahl = Number((l.wirkung || {}).gewichte_gespeichert) || 0;
  if(weightsTag) weightsTag.textContent = !lernDaten ? '–'
    : basis.grundlage
      ? (gespeichertAnzahl > 0 && stand.aktuell ? 'GESPEICHERT' : 'BERECHNET · NICHT GESPEICHERT')
      : 'OHNE GRUNDLAGE';
  const heatTag = $('#siHeatTag');
  if(heatTag) heatTag.textContent = `${(l.heatmap && l.heatmap.symbole || []).length} MÄRKTE`;
  const backtestTag = $('#siBacktestTag');
  if(backtestTag) backtestTag.textContent = `Backtest 2024 · ${lernZahl(l.quellen && l.quellen.trades)} Trades`;
  const stages = $('#siStages');
  if(stages) stages.innerHTML = (l.loop || []).map(s => `<div class="si-stage is-${esc(s.status || 'leer')}"><i></i><b>${esc(s.schritt)}</b><span>${esc(s.detail)}</span></div>`).join('');
  const hint = $('#siHint');
  if(hint) hint.textContent = lernFehler ? `Lern-API nicht erreichbar: ${lernFehler}` : (l.hinweis || 'Die Schleife lernt aus geschlossenen echten MT5-Demo-Trades; der Backtest 2024 dient nur als Vergleich.');
  const knopf = $('#lernRefresh');
  if(knopf) knopf.onclick = aktualisiereLernen;
  renderPnl();
  renderWeights();
  renderHeatmap();
  starteBrain();
}

function renderWeights(){
  const box = $('#siWeights');
  if(!box) return;
  const liste = (lernDaten && lernDaten.strategien) || [];
  const basis = echteBasis(lernDaten);
  const waehrung = (lernDaten && lernDaten.echte_trades && lernDaten.echte_trades.waehrung) || '';
  if(!liste.length){
    const leer = !lernDaten
      ? 'Noch keine Loop-Gewichte. Die Grundlage wird geladen.'
      : basis.anzahl > 0
        ? 'Noch keine Loop-Gewichte. Die echten Trades lassen sich keiner aktiven Strategie zuordnen; eine Zuordnung entsteht über die Auswahl je Symbol.'
        : basis.leer
          ? 'Noch keine Loop-Gewichte. Die Grundlage fehlt: 0 geschlossene echte MT5-Demo-Trades. Backtest-Werte ersetzen sie nicht.'
          : 'Noch keine Loop-Gewichte. Echte MT5-Demo-Trades sind nicht lesbar. Backtest-Werte ersetzen sie nicht.';
    box.innerHTML = `<div class="si-empty">${esc(leer)}</div>`;
    return;
  }
  box.innerHTML = `<div class="weight-list">${liste.map(s => {
    const w = Math.max(0, Math.min(1, Number(s.gewicht) || 0));
    const pct = (w * 100).toFixed(1);
    const win = s.win_rate === null || s.win_rate === undefined ? '–' : lernPct(s.win_rate);
    const pf = s.profit_factor === null || s.profit_factor === undefined ? '–' : num(s.profit_factor, 2);
    const netto = s.netto_summe === null || s.netto_summe === undefined ? '–' : num(s.netto_summe, 2) + (waehrung ? ' ' + waehrung : '');
    return `<div class="weight-row" title="${esc(s.quelle || '')} · Treffer ${win} · PF ${pf} · Netto ${esc(netto)}">
      <div class="weight-kopf"><b>${esc(s.strategie)}</b><span>${pct} %</span></div>
      <div class="weight-bar"><i style="width:${pct}%"></i></div>
      <small>${lernZahl(s.trades)} echte Trades · Netto ${esc(netto)} · PF ${pf}</small>
    </div>`;
  }).join('')}</div>`;
}

function renderHeatmap(){
  const box = $('#siHeat');
  if(!box) return;
  const h = (lernDaten && lernDaten.heatmap) || {};
  const waehrung = h.waehrung || '';
  const symbole = (h.symbole || []).slice(0, 6);
  const werte = h.werte || [];
  const strategien = [...new Set(werte.map(w => w.strategie))].slice(0, 6);
  if(!symbole.length || !strategien.length){
    box.innerHTML = '<div class="si-empty">Noch keine Trefferquoten. Sie entstehen aus geschlossenen echten MT5-Demo-Trades je Strategie und Markt; Live-Signale werden nicht vorgetäuscht. Backtest-Werte erscheinen hier nicht als Ersatz.</div>';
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
    const netto = w.netto === null || w.netto === undefined ? '–' : num(w.netto, 2) + (waehrung ? ' ' + waehrung : '');
    return `<span class="heat-cell ${pos ? 'is-pos' : 'is-neg'}" style="--heat:${intens.toFixed(2)}" title="${esc(st)} · ${esc(sym)} · ${w.trades} Trades · Treffer ${lernPct(win)} · Netto ${esc(netto)}">${Math.round(win * 100)}%</span>`;
  }).join('')}</div>`).join('');
  box.innerHTML = `<div class="heat-grid" style="grid-template-columns:minmax(max-content,1.2fr) repeat(${symbole.length},minmax(max-content,1fr))">${kopf}${zeilen}</div>
    <p class="heat-note">${esc(h.hinweis || 'Trefferquoten je Strategie und Markt aus geschlossenen echten MT5-Demo-Trades; keine Live-Signale.')}</p>`;
}

export async function starteBrain(){
  const cv = document.getElementById('brainCanvas');
  if(!cv) return;
  if(!brainAnsicht){
    try{
      if(!brainVersprechen){
        brainVersprechen = import('/static/brain2d.js?v=197')
          .then(modul => new modul.StrategyBrain(cv));
      }
      brainAnsicht = await brainVersprechen;
    }catch(e){
      const ziel = $('#siStages');
      if(ziel) ziel.innerHTML = `<div class="si-empty">Brain-Engine nicht geladen: ${esc((e && e.message) || e)}</div>`;
      return;
    }finally{
      brainVersprechen = null;
    }
  }
  brainAnsicht.setData(lernDaten);
  const bereich = document.querySelector('#v-research');
  brainAnsicht.setActive(!!bereich && !bereich.hidden);
}

export async function lernAktiviere(){
  renderLernPanel();
  await ladeLernen({neu:true});
  renderLernPanel();
}

export function lernDeaktiviere(){
  if(brainAnsicht) brainAnsicht.setActive(false);
}
