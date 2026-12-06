/* Strategien: bestandene Kandidaten und der Trade-Marker des Paper-Kontos.
   Der Marker zeigt ausschliesslich Buchungen des Bots; Backtest-Trades aus
   Validierungen erscheinen hier nicht mehr. */
import { wfoFoldsBlock } from './lab.js';
import { R } from '../kern/daten.js';
import { $, cls, esc, kurzZeit, money, num, params, pct } from '../kern/helfer.js';

let stratSel = 0;

export function renderStrat(){
  renderStratTrades();
  const v = (R.validierungen||[]).filter(x=>x.urteil==='bestanden');
  const sel = new Set((R.auswahl||[]).map(a=>a.symbol+'|'+a.schluessel));
  if(!v.length){
    $('#stratList').innerHTML = '<div class="empty">Keine bestandene Strategie.</div>';
    $('#stratDetail').innerHTML = '<div class="empty">Der Richter hat keine Strategie freigegeben. Deshalb wird nicht gehandelt.<br><br>Die Gründe stehen im Lab bei jedem Kandidaten.</div>';
    return;
  }
  stratSel = Math.min(stratSel, v.length-1);
  $('#stratList').innerHTML = v.map((o,k)=>`<button class="li ${k===stratSel?'on':''}" data-k="${k}">
    <span><b>${sel.has(o.symbol+'|'+o.schluessel)?'★ ':''}${esc(o.symbol)} · ${esc(o.strategie)}</b><small>${esc(params(o.parameter))}</small></span>
    <span class="r">PF ${num((o.out_of_sample||{}).profit_factor,2)}</span></button>`).join('');
  document.querySelectorAll('#stratList .li').forEach(b=>b.onclick=()=>{stratSel=+b.dataset.k;renderStrat();});
  const d = v[stratSel], O = d.out_of_sample||{}, G = d.gesamt||{}, Hk=(d.holdout||{}).kennzahlen||{};
  const gewaehlt = sel.has(d.symbol+'|'+d.schluessel);
  $('#stratDetail').innerHTML = `<div class="card"><span>${gewaehlt?'<span class="pill">AUSGEWÄHLT FÜR '+esc(d.symbol)+'</span>':'<span class="pill g">BESTANDEN, NICHT AUSGEWÄHLT</span>'}</span>
    <h2>${esc(d.symbol)} · ${esc(d.strategie)}</h2><p class="sub" style="margin:0">${esc(d.beschreibung)}</p></div>
    <div class="kpis" style="padding:0 16px 14px">
    ${[['Profit Factor Walk-Forward',num(O.profit_factor,2)],['Trefferquote Walk-Forward',pct(O.trefferquote_pct)],
       ['Max. Drawdown Walk-Forward',pct(O.max_drawdown_pct)],['Trades Walk-Forward',O.trades??'–'],
       ['Profit Factor Holdout',num(Hk.profit_factor,2)]]
      .map(q=>`<div class="kpi"><div class="l">${q[0]}</div><div class="v">${q[1]}</div></div>`).join('')}</div>
    <div class="tw"><table class="tbl tblKey"><tbody>
    <tr><td>Nettogewinn gesamt</td><td class="m ${cls(G.netto)}">${money(G.netto)}</td></tr>
    <tr><td>Rendite gesamt</td><td class="m ${cls(G.rendite_pct)}">${pct(G.rendite_pct,1)}</td></tr>
    <tr><td>Kaufen und Halten (ungesehen)</td><td class="m">${pct(d.kaufen_halten_oos_pct,1)}</td></tr>
    <tr><td>Gebühren gesamt</td><td class="m">${money(G.gebuehren)}</td></tr>
    <tr><td>Finanzierung gesamt</td><td class="m">${money(G.finanzierung)}</td></tr>
    <tr><td>Zeit im Markt</td><td class="m">${pct(G.zeit_im_markt_pct,0)}</td></tr></tbody></table></div>
    ${wfoFoldsBlock(d)}`;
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

function zahlwert(v){
  if(v === null || v === undefined || v === '') return null;
  const wert = Number(v);
  return Number.isFinite(wert) ? wert : null;
}

// Der Status kommt aus cockpit.bot, derselben Quelle wie die Bot-Kachel im
// Cockpit. Die UI erfindet keine eigene Frischegrenze; sie übersetzt nur den
// Backend-Zustand und fängt einen Takt aus der Zukunft als veraltet ab.
function paperStatus(bot, tick, hatKonto){
  const fallback = { text: tick ? 'TAKT VORHANDEN'
    : hatKonto ? 'KONTO OHNE TAKT' : 'NOCH KEIN TAKT', klasse: 'is-idle' };
  if(!bot) return fallback;
  if(bot.zustand === 'gestoppt') return { text: 'GESTOPPT', klasse: 'is-stale' };
  if(bot.zustand === 'laeuft'){
    if(!tick) return { text: hatKonto ? 'KONTO OHNE TAKT' : 'NOCH KEIN TAKT', klasse: 'is-idle' };
    const alter = Number(bot.alter_sekunden);
    if(Number.isFinite(alter) && alter < 0){
      return { text: 'TAKT VERALTET', klasse: 'is-stale' };
    }
    if(Number.isFinite(alter)) return { text: 'TAKT AKTUELL', klasse: 'is-live' };
    return { text: 'TAKT VORHANDEN', klasse: 'is-idle' };
  }
  if(bot.zustand === 'steht') return { text: 'TAKT VERALTET', klasse: 'is-stale' };
  return fallback;
}

function renderPaperKonto(offen){
  const konto = R && R.konto;
  const paper = R && R.paper;
  const bot = R && R.cockpit && R.cockpit.bot;
  const tick = (bot && bot.letzter_takt) || (paper && paper.letzter_tick);
  const equity = zahlwert(konto && konto.equity);
  const cash = zahlwert(konto && konto.cash)
    ?? zahlwert(paper && paper.konto && paper.konto.cash);
  const hatKonto = equity !== null || cash !== null;
  const status = paperStatus(bot, tick, hatKonto);
  const kpi = (label, wert, klasse = '') =>
    `<div class="trade-paper-kpi"><small>${label}</small><b class="${klasse}">${wert}</b></div>`;
  return `<div class="trade-paper" aria-label="Paper-Konto, nur Bot-Buchungen">
    <div class="trade-paper-head"><span>PAPER-KONTO</span><b class="${status.klasse}">${status.text}</b></div>
    <div class="trade-paper-kpis">
      ${kpi('EQUITY (USD)', equity === null ? '–' : num(equity, 2))}
      ${kpi('CASH (USD)', cash === null ? '–' : num(cash, 2))}
      ${kpi('OFFEN', offen === null ? '–' : offen)}
      ${kpi('LETZTER TAKT', tick ? (kurzZeit(tick) || '–') : '–')}
    </div>
    <p class="trade-paper-note">Hier erscheinen nur offene Paper-Positionen und Kontozahlen des Bots. Historische Testläufe werden nicht mehr angezeigt.${!tick && offen === 0 && !hatKonto ? ' Der Bot hat noch keinen Paper-Trade ausgeführt.' : ''}</p>
  </div>`;
}

function renderOffenePositionen(positionen){
  if(positionen === undefined){
    return `<div class="trade-open"><div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>–</b></div>
      <div class="trade-open-empty"><b>Offene Paper-Positionen werden geladen …</b><span>Der nächste Bericht liefert den Stand des Paper-Kontos.</span></div></div>`;
  }
  if(positionen === null){
    return `<div class="trade-open"><div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>–</b></div>
      <div class="trade-open-empty"><b>Keine Positionsdaten im Bericht.</b><span>Die Ansicht erfindet keine Positionen.</span></div></div>`;
  }
  if(!positionen.length){
    return `<div class="trade-open is-empty"><div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>0</b></div>
      <div class="trade-open-empty"><b>Keine offenen Paper-Positionen.</b><span>Aktuell hält der Bot keine Position im Paper-Konto.</span></div></div>`;
  }
  const zeilen = positionen.map(p => {
    const richtung = Number(p.menge) < 0 ? 'SHORT' : 'LONG';
    return `<tr title="seit ${esc(kurzZeit(p.eroeffnet) || '–')}">
      <td><b>${esc(p.symbol || '–')}</b><small>${richtung} · Menge ${num(p.menge,2)} · ${esc(p.strategie || '–')}</small></td>
      <td class="m" data-label="Einstieg">${num(p.einstieg,5)}</td>
      <td class="m" data-label="Kurs">${num(p.kurs,5)}</td>
      <td class="m" data-label="Stop">${num(p.stop,5)}</td>
      <td class="m trade-pct ${tradeKlasse(p.ergebnis_pct)}" data-label="%">${p.ergebnis_pct == null ? '–' : tradeVz(p.ergebnis_pct) + ' %'}</td>
      <td class="m ${tradeKlasse(p.ergebnis)}" data-label="P&amp;L">${tradeVz(p.ergebnis)}</td>
    </tr>`;
  }).join('');
  return `<div class="trade-open">
    <div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>${positionen.length}</b></div>
    <div class="trade-open-scroll"><table class="trade-open-tbl" aria-label="Offene Paper-Positionen">
      <thead><tr><th>Symbol / Position</th><th class="m">Einstieg</th><th class="m">Kurs</th><th class="m">Stop</th><th class="m">%</th><th class="m">P&amp;L</th></tr></thead>
      <tbody>${zeilen}</tbody></table></div>
    <p class="trade-open-note">Unrealisiert aus dem letzten Schlusskurs · USD · Paper-only.</p>
  </div>`;
}

function renderStratTrades(){
  const box = $('#stratTradesInhalt');
  if(!box) return;
  const positionen = offenePositionen();
  const offen = Array.isArray(positionen) ? positionen.length : null;
  const tag = $('#stratTradesTag');
  if(tag) tag.textContent = offen === null
    ? 'PAPER-KONTO · – OFFEN'
    : `PAPER-KONTO · ${offen} OFFEN`;
  box.innerHTML = `${renderPaperKonto(offen)}${renderOffenePositionen(positionen)}`;
}
