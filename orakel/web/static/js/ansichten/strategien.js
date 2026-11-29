/* Strategien: bestandene Kandidaten und die Trade-Marker aus Paper-Trades. */
import { wfoFoldsBlock } from './lab.js';
import { R } from '../kern/daten.js';
import { $, cls, esc, kurzZeit, money, num, params, pct } from '../kern/helfer.js';
import { getLernDaten, ladeLernen, lernZahl } from './lernen.js?v=2';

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

export function stratAktiviere(){
  ladeLernen({neu:true}).then(() => renderStratTrades());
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

function renderStratTrades(){
  const box = $('#stratTradesInhalt');
  if(!box) return;
  const positionen = offenePositionen();
  const posHtml = renderOffenePositionen(positionen);
  const lern = getLernDaten() || {};
  const verlauf = (lern.verlauf || []).slice(-120);
  const tradesTag = $('#stratTradesTag');
  if(tradesTag){
    const offenZahl = positionen === undefined || positionen === null ? '–' : positionen.length;
    tradesTag.textContent = `${lernZahl(lern.quellen && lern.quellen.trades)} GESCHLOSSEN · ${offenZahl} OFFEN`;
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
