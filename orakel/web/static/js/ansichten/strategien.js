/* Strategien: bestandene Kandidaten, offene Paper-Positionen und Backtest-Trades aus Validierungen. */
import { wfoFoldsBlock } from './lab.js';
import { R } from '../kern/daten.js';
import { $, cls, esc, kurzZeit, money, num, params, pct } from '../kern/helfer.js';
import { getLernDaten, ladeLernen, lernZahl } from './lernen.js?v=4';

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

const marktnamen = {US500: 'S&P 500'};

function marktName(symbol){
  const roh = String(symbol || '–').trim();
  const name = marktnamen[roh.toUpperCase()];
  return name ? `${roh} · ${name}` : roh;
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

/* Kein Filter «ab Kontoeröffnung»: `trades` enthält Marktzeiten aus
   Backtests, keinen Buchungszeitpunkt und keine Konto-ID. Ein Datumsfilter
   würde historische Validierungen abschneiden, nicht das Kontoalter abbilden. */
function herkunftHinweis(){
  return `<div class="trade-origin" role="note" aria-label="Datenherkunft der geschlossenen Trades"><b>BACKTEST / VALIDIERUNG</b><span>Geschlossene Trades und Kurve stammen aus historischen Backtests (Validierungen), nicht aus dem Paper-Konto. Die offenen Positionen oben sind Paper-Buchungen.</span></div>`;
}

function bindeTradeTooltip(box, verlauf){
  const svg = box.querySelector('.trade-chart');
  const tip = box.querySelector('.trade-tooltip');
  if(!svg || !tip) return;
  const marker = [...svg.querySelectorAll('.trade-marker')];
  const zeige = event => {
    const rect = svg.getBoundingClientRect();
    if(!rect.width) return;
    const relX = Math.max(0, Math.min(620, (event.clientX - rect.left) / rect.width * 620));
    const index = Math.max(0, Math.min(verlauf.length - 1,
      Math.round((relX - 6) / 608 * (verlauf.length - 1))));
    const t = verlauf[index];
    marker.forEach(m => m.classList.remove('is-aktiv'));
    if(marker[index]) marker[index].classList.add('is-aktiv');
    tip.innerHTML = `<div class="trade-tip-head"><b>${esc(marktName(t.symbol))}</b><span class="${Number(t.netto) < 0 ? 'is-neg' : 'is-pos'}">${tradeVz(t.netto, 2)} USD</span></div>
      <div class="trade-tip-meta">${esc(t.strategie || '–')} · ${esc(kurzZeit(t.zeit) || 'ohne Zeit')}</div>
      <div class="trade-tip-meta">Kumuliert ${tradeVz(t.kumuliert, 2)} USD</div>`;
    tip.classList.add('is-visible');
  };
  svg.addEventListener('pointermove', zeige);
  svg.addEventListener('pointerleave', () => {
    tip.classList.remove('is-visible');
    marker.forEach(m => m.classList.remove('is-aktiv'));
  });
}

function renderStratTrades(){
  const box = $('#stratTradesInhalt');
  if(!box) return;
  const positionen = offenePositionen();
  const posHtml = renderOffenePositionen(positionen);
  const lern = getLernDaten() || {};
  const herkunft = herkunftHinweis();
  const verlauf = (lern.verlauf || []).slice(-120);
  const tradesTag = $('#stratTradesTag');
  if(tradesTag){
    const offenZahl = positionen === undefined || positionen === null ? '–' : positionen.length;
    tradesTag.textContent = `${lernZahl(lern.quellen && lern.quellen.trades)} BACKTEST-TRADES · ${offenZahl} OFFEN`;
  }
  if(verlauf.length < 2){
    box.innerHTML = `${posHtml}${herkunft}<div class="si-empty">Noch kein Backtest-Verlauf. Die Linie entsteht aus geschlossenen Trades der Validierung.</div>`;
    return;
  }
  const gesamt = Number(verlauf[verlauf.length - 1].kumuliert) || 0;
  const fensterNetto = verlauf.reduce((summe, t) => summe + (Number(t.netto) || 0), 0);
  const werte = verlauf.map(t => Number(t.kumuliert) || 0);
  const rohMin = Math.min(...werte), rohMax = Math.max(...werte);
  const spanne = rohMax - rohMin;
  const rand = spanne > 0 ? spanne * 0.08 : Math.max(Math.abs(rohMax) * 0.01, 1);
  const min = rohMin - rand, max = rohMax + rand;
  const mitte = min + (max - min) / 2;
  const x = i => 6 + (i / (verlauf.length - 1)) * 608;
  const y = v => 8 + (max - v) / (max - min) * 124;
  const pfad = verlauf.map((t, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(Number(t.kumuliert) || 0).toFixed(1)}`).join(' ');
  const flaeche = `${pfad} L${x(verlauf.length - 1).toFixed(1)},132 L6,132 Z`;
  const punkte = verlauf.map((t, i) => {
    const cy = y(Number(t.kumuliert) || 0);
    return `<line x1="${x(i).toFixed(1)}" y1="${(cy - 1.5).toFixed(1)}" x2="${x(i).toFixed(1)}" y2="${(cy + 1.5).toFixed(1)}" class="trade-marker ${Number(t.netto) < 0 ? 'is-neg' : 'is-pos'}" vector-effect="non-scaling-stroke"><title>${esc(marktName(t.symbol))} · ${esc(t.strategie)} · ${tradeVz(t.netto, 2)} USD · ${esc(kurzZeit(t.zeit) || 'ohne Zeit')}</title></line>`;
  }).join('');
  const letzte = verlauf.slice(-4).reverse().map(t => `<div class="trade-row"><b>${esc(t.strategie)}</b><span>${esc(t.symbol)}</span><em class="${Number(t.netto) < 0 ? 'is-neg' : 'is-pos'}">${Number(t.netto) >= 0 ? '+' : ''}${num(t.netto, 2)}</em></div>`).join('');
  const treffer = Math.round(verlauf.filter(t => Number(t.netto) > 0).length / verlauf.length * 1000) / 10;
  let spitze = werte[0], drawdown = 0;
  for(const wert of werte){ spitze = Math.max(spitze, wert); drawdown = Math.min(drawdown, wert - spitze); }
  const kpi = (etikett, wert, klasse = '') => `<div class="trade-kpi"><small>${etikett}</small><b class="${klasse}">${wert}</b></div>`;
  const xAchse = [verlauf[0], verlauf[Math.floor((verlauf.length - 1) / 2)], verlauf[verlauf.length - 1]]
    .map(t => `<span>${esc(kurzZeit(t.zeit) || 'ohne Zeit')}</span>`).join('');
  const symbolZaehler = new Map();
  for(const t of verlauf){
    const symbol = String(t.symbol || '').trim();
    if(symbol) symbolZaehler.set(symbol, (symbolZaehler.get(symbol) || 0) + 1);
  }
  const symbolLeiste = symbolZaehler.size
    ? `<div class="trade-symbols is-fenster" aria-label="Instrumentkürzel im sichtbaren Fenster"><span>KÜRZEL IM FENSTER</span>${[...symbolZaehler]
        .map(([symbol, anzahl]) => `<b title="${esc(marktName(symbol))}">${esc(symbol)}<i>${anzahl}</i></b>`).join('')}</div>`
    : '';
  const bestandZaehler = new Map();
  for(const eintrag of (lern.heatmap && lern.heatmap.werte) || []){
    const symbol = String(eintrag.symbol || '').trim();
    if(!symbol) continue;
    bestandZaehler.set(symbol, (bestandZaehler.get(symbol) || 0) + (Number(eintrag.trades) || 0));
  }
  for(const symbol of (lern.heatmap && lern.heatmap.symbole) || []){
    const kuerzel = String(symbol || '').trim();
    if(kuerzel && !bestandZaehler.has(kuerzel)) bestandZaehler.set(kuerzel, 0);
  }
  const weitereSymbole = [...bestandZaehler].filter(([symbol]) => !symbolZaehler.has(symbol));
  const bestandLeiste = weitereSymbole.length
    ? `<div class="trade-symbols is-bestand" aria-label="Weitere Instrumentkürzel im Gesamtbestand"><span>WEITERE KÜRZEL IM BESTAND</span>${weitereSymbole
        .map(([symbol, anzahl]) => `<b title="${esc(marktName(symbol))}">${esc(symbol)}${anzahl ? `<i>${anzahl}</i>` : ''}</b>`).join('')}</div>`
    : '';
  box.innerHTML = `${posHtml}${herkunft}
    <div class="trade-kpis">
      ${kpi('BACKTEST KUMULIERT', `${tradeVz(gesamt, 0)} USD`, tradeKlasse(gesamt))}
      ${kpi(`FENSTER · ${verlauf.length} BACKTEST`, `${tradeVz(fensterNetto, 0)} USD`, tradeKlasse(fensterNetto))}
      ${kpi('TREFFERQUOTE FENSTER', `${num(treffer, 1)} %`)}
      ${kpi('MAX. DRAWDOWN FENSTER', `${num(Math.abs(drawdown), 0)} USD`, drawdown < 0 ? 'is-neg' : '')}
    </div>
    <div class="trade-chart-frame">
      <div class="trade-y-axis"><span>${num(max, 0)} USD</span><span>${num(mitte, 0)} USD</span><span>${num(min, 0)} USD</span></div>
      <div class="trade-plot">
        <svg class="trade-chart" viewBox="0 0 620 140" preserveAspectRatio="none" role="img" aria-label="Kumulierter Backtest-Verlauf der letzten ${verlauf.length} geschlossenen Validierungs-Trades in USD; jeder Punkt ist ein Backtest-Trade, kein Trade des Paper-Kontos">
          <line x1="6" y1="8" x2="614" y2="8" class="trade-grid" vector-effect="non-scaling-stroke"></line>
          <line x1="6" y1="70" x2="614" y2="70" class="trade-grid" vector-effect="non-scaling-stroke"></line>
          <line x1="6" y1="132" x2="614" y2="132" class="trade-grid" vector-effect="non-scaling-stroke"></line>
          <path d="${flaeche}" class="trade-area"></path><path d="${pfad}" class="trade-line" vector-effect="non-scaling-stroke"></path>${punkte}
          <rect x="6" y="8" width="608" height="124" class="trade-hit"></rect>
        </svg>
        <div class="trade-tooltip" aria-hidden="true"></div>
        <div class="trade-x-axis">${xAchse}</div>
      </div>
    </div>
    <p class="trade-chart-note">Jeder Punkt ist ein geschlossener Backtest-Trade aus einer Validierung – kein Trade des Paper-Kontos. Zeigen für Kürzel, Markt, Betrag und Zeit.</p>
    ${symbolLeiste}
    ${bestandLeiste}
    <div class="trade-list" aria-label="Letzte Backtest-Trades aus Validierungen">${letzte}</div>`;
  bindeTradeTooltip(box, verlauf);
}
