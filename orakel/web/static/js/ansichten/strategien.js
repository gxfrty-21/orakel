/* Strategien: bestandene Kandidaten und der Trade-Marker des MT5-Demo-Kontos.
   Der Marker zeigt ausschliesslich gelesene MT5-Daten: Kontozahlen, offene
   Positionen und geschlossene Trades. Paper-Zahlen und Backtest-Trades aus
   Validierungen erscheinen hier nicht. */
import { wfoFoldsBlock } from './lab.js?v=197';
import { R } from '../kern/daten.js?v=197';
import { $, cls, esc, money, num, params, pct } from '../kern/helfer.js?v=197';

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

function tradeKlasse(v){
  if(v === null || v === undefined || Number.isNaN(Number(v))) return '';
  return Number(v) > 0 ? 'is-pos' : Number(v) < 0 ? 'is-neg' : '';
}

function tradeVz(v,stellen=2){
  if(v === null || v === undefined || Number.isNaN(Number(v))) return '–';
  return (Number(v) > 0 ? '+' : '') + num(v,stellen);
}

function zahlwert(v){
  if(v === null || v === undefined || v === '') return null;
  const wert = Number(v);
  return Number.isFinite(wert) ? wert : null;
}

function zeitText(iso){
  if(!iso) return '–';
  const d = new Date(iso);
  if(Number.isNaN(d.getTime())) return String(iso);
  return new Intl.DateTimeFormat('de-CH',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'}).format(d);
}

function geldText(wert, waehrung, mitVorzeichen = false){
  const zahl = zahlwert(wert);
  if(zahl === null) return '–';
  const text = mitVorzeichen
    ? tradeVz(zahl)
    : num(zahl, 2);
  return (waehrung ? esc(waehrung) + ' ' : '') + text;
}

function mt5Status(m){
  if(!m || m.ok !== true || !m.konto){
    return {text: 'NICHT VERFÜGBAR', klasse: 'is-fehler'};
  }
  if(m.konto_pruefung && m.konto_pruefung.ok === false){
    return {text: 'KONTO ABWEICHEND', klasse: 'is-warn'};
  }
  return {text: 'VERBUNDEN', klasse: 'is-live'};
}

function renderMt5Konto(m, offen){
  if(!m){
    return `<div class="trade-mt5 is-leer" aria-label="MetaTrader-Demo-Konto, wird geladen">
      <div class="trade-mt5-head"><span>METATRADER-DEMO-KONTO</span><b>WIRD GELADEN</b></div>
      <div class="trade-open-empty"><b>MT5-Kontodaten werden geladen …</b><span>Die Ansicht zeigt nur gelesene Werte aus dem MT5-Terminal.</span></div>
    </div>`;
  }
  const ok = m.ok === true && Boolean(m.konto);
  const status = mt5Status(m);
  if(!ok){
    return `<div class="trade-mt5 is-fehler" role="alert" aria-label="MetaTrader-Demo-Konto nicht verfügbar">
      <div class="trade-mt5-head"><span>METATRADER-DEMO-KONTO</span><b class="${status.klasse}">${status.text}</b></div>
      <div class="trade-mt5-fehler">
        <b>${esc(m.fehler || 'MT5-Kontodaten nicht verfügbar.')}</b>
        <span>Es werden keine Paper- oder Ersatzwerte angezeigt. Prüfe das MT5-Terminal und lade die Seite neu.</span>
        ${m.gelesen ? `<small>Letzter Leseversuch: ${esc(zeitText(m.gelesen))}</small>` : ''}
      </div>
    </div>`;
  }
  const konto = m.konto;
  const waehrung = konto.waehrung || '';
  const kpi = (label, wert, klasse = '') =>
    `<div class="trade-mt5-kpi"><small>${label}</small><b class="${klasse}">${wert}</b></div>`;
  const pruefung = m.konto_pruefung;
  const warnungen = [];
  if(pruefung && pruefung.ok === false){
    warnungen.push(pruefung.hinweis || 'Das MT5-Terminal ist nicht mit dem erwarteten Konto auf dem erwarteten Server verbunden.');
  }
  if(konto.demo === false){
    warnungen.push(`Achtung: Das MT5-Konto ist kein Demo-Konto (${konto.kontotyp_text || konto.kontotyp || 'unbekannt'}).`);
  }
  return `<div class="trade-mt5" aria-label="MetaTrader-Demo-Konto, nur gelesene MT5-Daten">
    <div class="trade-mt5-head"><span>METATRADER-DEMO-KONTO</span><b class="${status.klasse}">${status.text}</b></div>
    <div class="trade-mt5-kpis">
      ${kpi('BALANCE', geldText(konto.balance, waehrung))}
      ${kpi('EQUITY', geldText(konto.equity, waehrung))}
      ${kpi('FREIE MARGIN', geldText(konto.margin_free, waehrung))}
      ${kpi('GEWINN / VERLUST', geldText(konto.profit, waehrung, true), tradeKlasse(konto.profit))}
      ${kpi('OFFENE POSITIONEN', offen === null ? '–' : offen)}
    </div>
    <p class="trade-mt5-note">Konto ${esc(konto.konto_id ?? '–')} · ${esc(konto.server || 'Server unbekannt')} · ${esc(konto.kontotyp_text || 'Kontotyp unbekannt')} · gelesen ${esc(zeitText(m.gelesen))} · Quelle ${esc(m.quelle || 'MetaTrader5')}. Nur gelesene Daten, keine Order.</p>
    ${warnungen.map(w => `<p class="trade-mt5-warnung" role="alert">${esc(w)}</p>`).join('')}
  </div>`;
}

function renderOffenePositionen(m){
  if(!m || m.ok !== true || !m.konto){
    return '';
  }
  const positionen = m.positionen;
  if(!Array.isArray(positionen)){
    return `<div class="trade-open"><div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>–</b></div>
      <div class="trade-open-empty"><b>Positionsdaten nicht verfügbar.</b><span>Die Ansicht erfindet keine Positionen.</span></div></div>`;
  }
  const waehrung = (m.konto && m.konto.waehrung) || '';
  if(!positionen.length){
    return `<div class="trade-open is-empty"><div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>0</b></div>
      <div class="trade-open-empty"><b>Keine offenen Positionen im MT5-Demo-Konto.</b><span>Sobald im Terminal eine Position offen ist, erscheint sie hier.</span></div></div>`;
  }
  const zeilen = positionen.map(p => {
    const richtung = p.richtung === 'verkauf' ? 'SHORT' : p.richtung === 'kauf' ? 'LONG' : '–';
    const gewinn = zahlwert(p.gewinn);
    return `<tr title="Ticket ${esc(p.ticket ?? '–')} · eröffnet ${esc(zeitText(p.eroeffnet))}">
      <td><b>${esc(p.symbol || '–')}</b><small>${richtung} · Volumen ${num(p.volumen,2)} · Ticket ${esc(p.ticket ?? '–')}</small></td>
      <td class="m" data-label="Einstieg">${num(p.einstieg,5)}</td>
      <td class="m" data-label="Kurs">${num(p.kurs,5)}</td>
      <td class="m" data-label="Stop">${p.stop == null ? '–' : num(p.stop,5)}</td>
      <td class="m" data-label="Volumen">${num(p.volumen,2)}</td>
      <td class="m ${tradeKlasse(gewinn)}" data-label="Gewinn">${geldText(gewinn, waehrung, true)}</td>
    </tr>`;
  }).join('');
  return `<div class="trade-open">
    <div class="trade-open-head"><span>OFFENE POSITIONEN</span><b>${positionen.length}</b></div>
    <div class="trade-open-scroll"><table class="trade-open-tbl" aria-label="Offene Positionen im MT5-Demo-Konto">
      <thead><tr><th>Symbol / Position</th><th class="m">Einstieg</th><th class="m">Kurs</th><th class="m">Stop</th><th class="m">Volumen</th><th class="m">Gewinn</th></tr></thead>
      <tbody>${zeilen}</tbody></table></div>
    <p class="trade-open-note">Live aus MT5 gelesen · Gewinn = unrealisierter Gewinn laut MT5 (ohne Swap) · ${esc(waehrung || 'Kontowährung')}.</p>
  </div>`;
}

function renderTradeHistorie(m){
  if(!m || m.ok !== true || !m.konto) return '';
  const waehrung = (m.konto && m.konto.waehrung) || '';
  const trades = m.trades;
  if(!Array.isArray(trades)){
    return `<div class="trade-open" role="status"><div class="trade-open-head"><span>AUSGEFÜHRTE TRADES</span><b>–</b></div>
      <div class="trade-open-empty"><b>Trade-Historie nicht verfügbar.</b><span>${esc(m.trades_fehler || 'MT5 hat keine Historie geliefert.')} Es werden keine Backtest- oder Paper-Trades als Ersatz gezeigt.</span></div></div>`;
  }
  if(!trades.length){
    return `<div class="trade-open is-empty"><div class="trade-open-head"><span>AUSGEFÜHRTE TRADES</span><b>0</b></div>
      <div class="trade-open-empty"><b>Keine ausgeführten Trades in diesem MT5-Konto.</b><span>Nur geschlossene Trades aus der MT5-Historie erscheinen hier; Einzahlungen zählen nicht als Trade.</span></div></div>`;
  }
  const sichtbar = trades.slice(0, 25);
  const zeilen = sichtbar.map(t => {
    const richtung = t.richtung === 'kauf' ? 'LONG' : t.richtung === 'verkauf' ? 'SHORT' : '–';
    const netto = zahlwert(t.netto);
    return `<tr title="Position ${esc(t.position_id ?? '–')}">
      <td><b>${esc(t.symbol || '–')}</b><small>${richtung} · Volumen ${num(t.volumen,2)} · Position ${esc(t.position_id ?? '–')}</small></td>
      <td class="m" data-label="Eröffnet">${esc(zeitText(t.eroeffnet))}</td>
      <td class="m" data-label="Geschlossen">${esc(zeitText(t.geschlossen))}</td>
      <td class="m" data-label="Einstieg">${num(t.einstieg,5)}</td>
      <td class="m" data-label="Ausstieg">${num(t.ausstieg,5)}</td>
      <td class="m ${tradeKlasse(netto)}" data-label="Netto">${geldText(netto, waehrung, true)}</td>
    </tr>`;
  }).join('');
  return `<div class="trade-open">
    <div class="trade-open-head"><span>AUSGEFÜHRTE TRADES</span><b>${trades.length}</b></div>
    <div class="trade-open-scroll"><table class="trade-open-tbl" aria-label="Ausgeführte Trades im MT5-Demo-Konto">
      <thead><tr><th>Symbol / Position</th><th class="m">Eröffnet</th><th class="m">Geschlossen</th><th class="m">Einstieg</th><th class="m">Ausstieg</th><th class="m">Netto</th></tr></thead>
      <tbody>${zeilen}</tbody></table></div>
    <p class="trade-open-note">Geschlossene Trades aus der MT5-Historie, neueste zuerst${trades.length > sichtbar.length ? ` (${trades.length - sichtbar.length} ältere nicht dargestellt)` : ''}. Netto = Gewinn + Swap + Kosten${waehrung ? ' · ' + esc(waehrung) : ''}.</p>
  </div>`;
}

function renderStratTrades(){
  const box = $('#stratTradesInhalt');
  if(!box) return;
  const m = R ? R.mt5 : null;
  const ok = m && m.ok === true && m.konto;
  const offen = ok && Array.isArray(m.positionen) ? m.positionen.length : null;
  const tag = $('#stratTradesTag');
  if(tag) tag.textContent = !m ? 'MT5-DEMO · – OFFEN'
    : !ok ? 'MT5 · NICHT VERFÜGBAR'
    : `MT5-DEMO · ${offen === null ? '–' : offen} OFFEN`;
  box.innerHTML = `${renderMt5Konto(m, offen)}${ok ? renderOffenePositionen(m) + renderTradeHistorie(m) : ''}`;
}
