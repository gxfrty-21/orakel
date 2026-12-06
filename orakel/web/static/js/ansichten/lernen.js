/* Research: Selbstlernschleife, Strategie-Brain, Gewichte, Heatmap und Stufen.
   Die Daten sind rein lesend; geschrieben wird nur über den Neuberechnen-Knopf. */
import { $, esc, kurzZeit, num, toast } from '../kern/helfer.js';

let lernDaten = null, lernFehler = null, ladeVersprechen = null;
let brainAnsicht = null, brainVersprechen = null;

export function getLernDaten(){ return lernDaten; }

export function lernZahl(wert, stellen = 0){
  const n = Number(wert);
  return Number.isFinite(n) ? num(n, stellen) : '–';
}

function lernPct(wert, stellen = 0){
  const n = Number(wert);
  return Number.isFinite(n) ? (n * 100).toFixed(stellen) + ' %' : '–';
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
    toast('Strategiegewichte neu berechnet.');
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
  const werte = verlauf.map(t => Number(t.kumuliert)).filter(Number.isFinite);
  if(werte.length < 2){
    svg.setAttribute('hidden', '');
    svg.classList.remove('is-pos', 'is-neg');
    if(text) text.textContent = zustand === 'laedt' ? 'Wird geladen …'
      : zustand === 'fehler' ? 'Keine Daten' : 'Noch kein Verlauf';
    return;
  }
  const breite = 320, hoehe = 64, rand = 3;
  const min = Math.min(...werte), max = Math.max(...werte);
  const spanne = max - min || 1;
  const x = i => rand + (i / (werte.length - 1)) * (breite - rand * 2);
  const y = wert => hoehe - rand - ((wert - min) / spanne) * (hoehe - rand * 2);
  const linie = werte.map((wert, i) =>
    `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(wert).toFixed(1)}`).join(' ');
  const flaeche = `${linie} L${x(werte.length - 1).toFixed(1)},${hoehe - rand} L${x(0).toFixed(1)},${hoehe - rand} Z`;
  $('#siPnlLinie')?.setAttribute('d', linie);
  $('#siPnlFlaeche')?.setAttribute('d', flaeche);
  svg.removeAttribute('hidden');
  // Die Kurve gehört zur Gesamtsumme, nicht zum letzten Lauf: ihre Farbe folgt
  // dem letzten kumulierten Wert.
  const letzter = werte[werte.length - 1];
  svg.classList.toggle('is-pos', letzter > 0);
  svg.classList.toggle('is-neg', letzter < 0);
  // Die Werte sind kumuliert, auch wenn die API nur die letzten 200 Punkte
  // liefert; die Beschriftung nennt deshalb ausdrücklich alle Trades.
  if(text) text.textContent = gesamtTrades > werte.length
    ? `Alle Trades · kumuliert · letzte ${lernZahl(werte.length)} Punkte`
    : `Alle ${lernZahl(werte.length)} Trades · kumuliert`;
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
  const fertig = !ohneDaten && hud.status === 'abgeschlossen'
    && Number.isFinite(Number(hud.netto_summe));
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
    : hud.status === 'unvollstaendig' || hud.status === 'abgeschlossen'
      ? 'Unvollständiger Lauf' : 'Kein abgeschlossener Lauf';
  const meta = $('#siPnlMeta');
  const lauf = hud.lauf && /^\d{4}-\d{2}-\d{2}T/.test(String(hud.lauf))
    ? kurzZeit(hud.lauf) : hud.lauf;
  if(meta) meta.textContent = ohneDaten
    ? 'Die Lern-API antwortet nicht; es gibt keine Zahlen zum Anzeigen.'
    : laedt ? 'Die Karte füllt sich, sobald der Lernstand antwortet.'
    : fertig ? `${lernZahl(hud.trades)} Backtest-Trades${lauf ? ` · Lauf ${esc(lauf)}` : ''}`
    : hud.status === 'unvollstaendig' || hud.status === 'abgeschlossen'
      ? 'Der markierte Lauf hat keine passenden Validierungen; die P&L bleibt leer.'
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
  if(split) split.textContent = ohneDaten ? 'Keine Daten'
    : laedt ? 'Wird geladen …'
    : hatGesamt ? `${lernZahl(q.trades)} Trades · ${lernZahl(q.gewinn_trades)} Gewinn · ${lernZahl(q.verlust_trades)} Verlust`
    : 'Noch keine geschlossenen Trades';
  renderPnlKurve(ohneDaten || laedt ? [] : (Array.isArray(l.verlauf) ? l.verlauf : []),
    Number(q.trades) || 0, laedt ? 'laedt' : ohneDaten ? 'fehler' : '');
}

export function renderLernPanel(){
  const box = $('#lernPanel');
  if(!box) return;
  const l = lernDaten || {};
  const liste = Array.isArray(l.strategien) ? l.strategien : [];
  const state = lernFehler ? 'fehler' : (l.data_state || 'laden');
  const stateText = lernFehler ? 'API-FEHLER' : state === 'live' ? 'LIVE'
    : state === 'partial' ? 'TEILSTAND' : state === 'empty' ? 'LEER' : 'LÄDT';
  const badge = $('#siState');
  if(badge){ badge.className = 'si-state is-' + state; badge.textContent = stateText; }
  const brainTag = $('#siBrainTag');
  if(brainTag) brainTag.textContent = `${liste.length} STRATEGIEN`;
  const weightsTag = $('#siWeightsTag');
  if(weightsTag) weightsTag.textContent = `${lernZahl(l.quellen && l.quellen.trades)} TRADES`;
  const heatTag = $('#siHeatTag');
  if(heatTag) heatTag.textContent = `${(l.heatmap && l.heatmap.symbole || []).length} MÄRKTE`;
  const stages = $('#siStages');
  if(stages) stages.innerHTML = (l.loop || []).map(s => `<div class="si-stage is-${esc(s.status || 'leer')}"><i></i><b>${esc(s.schritt)}</b><span>${esc(s.detail)}</span></div>`).join('');
  const hint = $('#siHint');
  if(hint) hint.textContent = lernFehler ? `Lern-API nicht erreichbar: ${lernFehler}` : (l.hinweis || 'Die Schleife liest ausschliesslich Backtest-Trades aus Validierungen und Richter-Ergebnisse.');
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
  if(!liste.length){
    box.innerHTML = '<div class="si-empty">Noch keine Gewichte. Die Schleife startet mit dem ersten geschlossenen Backtest-Trade oder Richter-Ergebnis.</div>';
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
    box.innerHTML = '<div class="si-empty">Noch keine Trefferquoten. Sie entstehen aus geschlossenen Backtest-Trades je Strategie und Markt; Live-Signale werden nicht vorgetäuscht.</div>';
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
  box.innerHTML = `<div class="heat-grid" style="grid-template-columns:minmax(max-content,1.2fr) repeat(${symbole.length},minmax(max-content,1fr))">${kopf}${zeilen}</div>
    <p class="heat-note">${esc(h.hinweis || 'Trefferquote je Strategie und Markt aus geschlossenen Backtest-Trades; keine Live-Signale.')}</p>`;
}

export async function starteBrain(){
  const cv = document.getElementById('brainCanvas');
  if(!cv) return;
  if(!brainAnsicht){
    try{
      if(!brainVersprechen){
        brainVersprechen = import('/static/brain2d.js?v=8')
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
