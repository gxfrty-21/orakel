/* Cockpit: Bot-Zustand und das echte MT5-Demo-Konto.
   Balance, Equity, Freie Margin, Gewinn/Verlust und offene Positionen kommen
   ausschliesslich aus dem MT5-Block des Berichts. Fehlt MT5, steht «–»; es
   gibt keinen Rückfall auf Paper-Zahlen. */
import { R } from '../kern/daten.js?v=197';
import { $, COL, cls, esc, num } from '../kern/helfer.js?v=197';

const CP_ZEITRAUM = { heute:'Heute', '7t':'7 Tage', '1m':'1 Monat' };
let cpZeitraum = 'heute';
try { const g = localStorage.getItem('orakel.cpZeitraum'); if (g && CP_ZEITRAUM[g]) cpZeitraum = g; } catch(e) {}

const CP_ZONE = 'Europe/Zurich';

const cpHat = v => v !== null && v !== undefined && v !== '' && Number.isFinite(Number(v));
const cpGeld = (v, w) => cpHat(v) ? (w ? esc(String(w)) + ' ' : '') + num(Number(v), 2) : '–';
const cpVz = (v, w) => {
  if(!cpHat(v)) return '–';
  const n = Number(v);
  return (n > 0 ? '+' : n < 0 ? '-' : '') + cpGeld(Math.abs(n), w);
};

function cpSeitText(sek){
  if(sek==null) return 'noch kein Takt';
  if(sek < 90) return 'vor ' + Math.max(0,Math.round(sek)) + ' Sek.';
  if(sek < 5400) return 'vor ' + Math.round(sek/60) + ' Min.';
  if(sek < 172800) return 'vor ' + Math.round(sek/3600) + ' Std.';
  return 'vor ' + Math.round(sek/86400) + ' Tagen';
}

function cpZeitteile(d, zone = CP_ZONE){
  const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  });
  const t = {};
  for(const p of fmt.formatToParts(d)) if(p.type !== 'literal') t[p.type] = Number(p.value);
  return t;
}

function cpZonenVersatz(ms, zone = CP_ZONE){
  const t = cpZeitteile(new Date(ms), zone);
  return Date.UTC(t.year, t.month - 1, t.day, t.hour, t.minute, t.second) - Math.floor(ms / 1000) * 1000;
}

/* Wandzeit in Europe/Zurich als Date; auch für die Sommerzeitumstellung eindeutig. */
function cpZonenZeit(jahr, monat, tag, stunde = 0, minute = 0, sekunde = 0, zone = CP_ZONE){
  const ms = Date.UTC(jahr, monat - 1, tag, stunde, minute, sekunde);
  const zeit = ms - cpZonenVersatz(ms, zone);
  const versatz = cpZonenVersatz(zeit, zone);
  return new Date(ms - versatz);
}

/* Zeitstempel ohne Zeitzone gelten als Schweizer Wandzeit, nicht als Browserzeit. */
function cpZeitpunkt(wert){
  if(wert instanceof Date) return wert;
  if(typeof wert === 'number') return new Date(wert);
  if(typeof wert !== 'string' || !wert.trim()) return new Date(NaN);
  const text = wert.trim();
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d+))?)?)?$/.exec(text);
  if(!m) return new Date(text);
  const [, j, mo, ta, st = '0', mi = '0', se = '0', bruch = '0'] = m;
  const d = cpZonenZeit(+j, +mo, +ta, +st, +mi, +se);
  const ms = Number((bruch + '000').slice(0, 3));
  return new Date(d.getTime() + ms);
}

function cpTagesbeginn(jetzt){
  const t = cpZeitteile(jetzt);
  return cpZonenZeit(t.year, t.month, t.day);
}

function cpZeit(iso, mitJahr = false){
  if(!iso) return '–';
  const d = cpZeitpunkt(iso);
  if(isNaN(d)) return '–';
  const opt = {day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:CP_ZONE};
  if(mitJahr) opt.year = 'numeric';
  return d.toLocaleString('de-CH', opt);
}

function cpSparkline(verlauf, farbe){
  const w = (verlauf||[]).map(p=>Number(p[1])).filter(v=>!isNaN(v));
  if(w.length < 2) return '<div class="cpSpark leer">Noch kein Verlauf</div>';
  const min = Math.min(...w), max = Math.max(...w), span = (max-min) || 1;
  const pkt = w.map((v,i)=>`${(i/(w.length-1)*100).toFixed(2)},${(34-(v-min)/span*30).toFixed(2)}`).join(' ');
  return `<svg class="cpSpark" viewBox="0 0 100 36" preserveAspectRatio="none" role="img" aria-label="Kumulierter Gewinn/Verlust im Zeitraum">
    <polyline points="${pkt}" fill="none" stroke="${farbe}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`;
}

/* Realisiertes Ergebnis der geschlossenen MT5-Trades im gewählten Zeitraum. */
function cpTradesImZeitraum(trades, zeitraum){
  if(!Array.isArray(trades)) return null;
  const jetzt = new Date();
  // «heute» beginnt um 00:00 Uhr Europe/Zurich, unabhängig von der Browserzeitzone.
  const ab = zeitraum === 'heute'
    ? cpTagesbeginn(jetzt)
    : new Date(jetzt.getTime() - (zeitraum === '7t' ? 7 : 30) * 86400000);
  const liste = trades
    .map(t => ({ t, d: t && cpZeitpunkt(t.geschlossen) }))
    .filter(p => p.t && cpHat(p.t.netto) && p.d instanceof Date
      && !isNaN(p.d.getTime()) && p.d >= ab)
    .sort((a,b) => a.d - b.d)
    .map(p => p.t);
  let summe = 0;
  const verlauf = liste.map(t => {
    summe += Number(t.netto);
    return [t.geschlossen, summe];
  });
  return { liste, summe: Math.round(summe * 100) / 100, verlauf };
}

function cpSumme(P, feld){
  const werte = (P||[]).map(p => p && p[feld])
    .filter(v => cpHat(v))
    .map(Number);
  return werte.length ? werte.reduce((a,b) => a+b, 0) : null;
}

function cpPosErgebnis(P, konto){
  if(!P || !P.length) return null;
  const gewinn = cpSumme(P, 'gewinn');
  if(gewinn == null) return cpHat(konto && konto.profit) ? Number(konto.profit) : null;
  const swap = cpSumme(P, 'swap') || 0;
  return Math.round((gewinn + swap) * 100) / 100;
}

export function renderCockpit(){
  const el = $('#cockpit');
  if(!el) return;
  const M = R && R.mt5;
  const H = (R && R.handel) || {};
  const C = R && R.cockpit;
  const konto = M && M.ok === true && M.konto ? M.konto : null;
  const ok = Boolean(konto);
  const w = ok ? (konto.waehrung || '') : '';
  const P = ok && Array.isArray(M.positionen) ? M.positionen : null;
  const trades = ok && Array.isArray(M.trades) ? M.trades : null;
  const pruefung = ok && M.konto_pruefung ? M.konto_pruefung : null;
  const kontoAbweichung = Boolean(pruefung && pruefung.ok === false);

  const quelle = $('#cpQuelle');
  if(quelle){
    if(ok){
      const quelltext = `Quelle: MetaTrader5 · ${esc(konto.server || 'Server unbekannt')} · Konto ${esc(String(konto.konto_id ?? '–'))} · ${esc(konto.kontotyp_text || 'Kontotyp unbekannt')} · nur Lesen · Stand ${esc(cpZeit(M.gelesen, true))}`;
      const hinweise = [];
      if(konto.demo !== true) hinweise.push(`<b>ACHTUNG · KEIN DEMO-KONTO</b> ${esc(konto.kontotyp_text || 'Kontotyp unbekannt')} statt Demo-Konto; der Demo-Order-Weg bleibt gesperrt.`);
      if(kontoAbweichung){
        const erwartet = pruefung.erwartet || {}, ist = pruefung.ist || {};
        hinweise.push(`<b>ACHTUNG · MT5-KONTO WEICHT AB</b> ${esc(pruefung.hinweis || `MT5-Terminal ist nicht mit dem erwarteten Konto ${erwartet.konto_id ?? '–'} auf ${erwartet.server ?? '–'} verbunden: Konto ${ist.konto_id ?? konto.konto_id ?? '–'} auf ${ist.server ?? konto.server ?? '–'}.`)}`);
      }
      if(!pruefung) hinweise.push('<b>ACHTUNG · MT5-KONTOPRÜFUNG FEHLT</b> Die Verbindung mit Konto 5060216872 auf MetaQuotes-Demo kann nicht bestätigt werden.');
      const demoAktiv = H.handelsmodus === 'demo' && H.echte_orders === false && H.echtgeld_gesperrt === true
        && H.demo_order?.konto_demo === true && H.demo_order?.konto_erwartet === true && H.demo_order?.freigabe === true;
      if(!(H.handelsmodus === 'aus' || demoAktiv) || H.echte_orders !== false || H.echtgeld_gesperrt !== true){
        hinweise.push('<b>ACHTUNG · HANDELSMODUS PRÜFEN</b> Es dürfen nur freigegebene Demo-Orders laufen; Echtgeld bleibt gesperrt.');
      }
      const handelstext = demoAktiv
        ? `Demo-Handel aktiv · nur verifiziertes Demo-Konto ${esc(String(konto.konto_id ?? '–'))} auf ${esc(konto.server || '–')} · Echtgeld gesperrt · Paper-Sperre ${H.paper_only === true ? 'aktiv' : 'nicht aktiv'} · order_freigabe (Paper) = ${esc(String(H.order_freigabe))}`
        : `Handelsmodus aus · keine Orders · Paper-Sperre ${H.paper_only === true ? 'aktiv' : 'nicht aktiv'} · order_freigabe = ${esc(String(H.order_freigabe))}`;
      if(hinweise.length){
        quelle.className = 'cpQuelle cpQuelleWarnung';
        quelle.setAttribute('role', 'alert');
        quelle.innerHTML = `${hinweise.join(' ')} ${quelltext} · ${handelstext}`;
      } else {
        quelle.className = 'cpQuelle';
        quelle.removeAttribute('role');
        quelle.innerHTML = `${quelltext} · ${handelstext}`;
      }
    } else if(!M){
      quelle.className = 'cpQuelle';
      quelle.removeAttribute('role');
      quelle.textContent = 'Quelle: MetaTrader5 · Kontodaten werden geladen …';
    } else {
      quelle.className = 'cpQuelle cpQuelleFehler';
      quelle.setAttribute('role', 'alert');
      quelle.innerHTML = `<b>MT5-Kontodaten nicht verfügbar:</b> ${esc(M.fehler || 'Das MT5-Terminal liefert keine Kontodaten.')} Es werden keine Paper- oder Ersatzwerte angezeigt. Prüfe das MT5-Terminal und lade die Seite neu.`;
    }
  }

  const bot = (C && C.bot) || {};
  const BOT = { laeuft:['Läuft','g',COL.good], geplant:['Geplant','w',COL.blue], steht:['Steht','w',COL.amber], gestoppt:['Gestoppt','r',COL.bad], nie:['Noch nie gelaufen','n',COL.dim] };
  const b = BOT[bot.zustand] || ['Unbekannt','n',COL.dim];
  const botText = String(bot.text || '').replace(/Paper-Takt/g, 'Takt');

  const g = cpTradesImZeitraum(trades, cpZeitraum);
  const gvSumme = g ? g.summe : null;
  const basis = ok && cpHat(konto.balance) && Number(konto.balance) > 0 ? Number(konto.balance) : null;
  const gvPct = g && basis ? gvSumme / basis * 100 : null;
  const gFarbe = gvSumme > 0 ? COL.good : gvSumme < 0 ? COL.bad : COL.dim;
  const floating = ok && cpHat(konto.profit) ? Number(konto.profit) : null;
  const gvNotiz = !ok ? 'MT5-Kontodaten nicht verfügbar'
    : !trades ? (M.trades_fehler || 'MT5-Trade-Historie nicht lesbar.')
    : g.liste.length
      ? `realisiert aus MT5-Trades · ${g.liste.length} ${g.liste.length === 1 ? 'Trade' : 'Trades'} · Floating ${cpVz(floating, w)}`
      : `keine geschlossenen Trades im Zeitraum · Floating ${cpVz(floating, w)}`;

  const posAnzahl = ok && P ? P.length : null;
  const posWert = posAnzahl == null ? '–' : String(posAnzahl);
  const posErg = cpPosErgebnis(P, konto);
  const posNotiz = !ok || !P ? 'MT5-Kontodaten nicht verfügbar'
    : !P.length ? 'keine offene Position'
    : `nicht realisiert <span class="${cls(posErg)}">${cpVz(posErg, w)}</span>`;

  el.innerHTML = `
    <div class="cpKachel cpBot cp-${b[1]}">
      <div class="l">Bot</div>
      <div class="v"><span class="cpDot" style="background:${b[2]}"></span>${b[0]}</div>
      <div class="n">${esc(botText || 'Kein Taktstand')}${bot.alter_sekunden != null ? ' · letzter Takt ' + cpSeitText(bot.alter_sekunden) : ''}</div>
    </div>
    <div class="cpKachel" title="Balance (Kontostand) laut MT5">
      <div class="l">Kontostand</div>
      <div class="v">${ok ? cpGeld(konto.balance, w) : '–'}</div>
      <div class="n">${ok ? `Equity ${cpGeld(konto.equity, w)} · Freie Margin ${cpGeld(konto.margin_free, w)}` : 'MT5-Kontodaten nicht verfügbar'}</div>
    </div>
    <div class="cpKachel cpGewinn">
      <div class="cpKopf"><span class="l">Gewinn / Verlust</span>
        <span class="tabs" role="group" aria-label="Zeitraum">${Object.entries(CP_ZEITRAUM).map(([k,t])=>
          `<button type="button" class="tab ${k===cpZeitraum?'on':''}" data-cpz="${k}" aria-pressed="${k===cpZeitraum}">${t}</button>`).join('')}</span></div>
      <div class="v ${cls(gvSumme)}">${gvSumme == null ? '–' : cpVz(gvSumme, w)}<small>${gvPct == null ? '' : ' ' + (gvPct>0?'+':'') + num(gvPct,2) + ' %'}</small></div>
      ${g ? cpSparkline(g.verlauf, gFarbe) : '<div class="cpSpark leer">Keine Trade-Historie</div>'}
      <div class="n">${esc(gvNotiz)}</div>
    </div>
    <div class="cpKachel">
      <div class="l">Offene Positionen</div>
      <div class="v">${posWert}</div>
      <div class="n">${posNotiz}</div>
    </div>`;
  el.querySelectorAll('[data-cpz]').forEach(t => t.onclick = () => {
    cpZeitraum = t.dataset.cpz;
    try { localStorage.setItem('orakel.cpZeitraum', cpZeitraum); } catch(e) {}
    renderCockpit();
    const neu = el.querySelector(`[data-cpz="${cpZeitraum}"]`);
    if (neu) neu.focus();
  });

  const panel = $('#cpPosPanel');
  const tag = $('#cpPosTag');
  const box = $('#cpPos');
  const zeigen = Boolean(ok && P && P.length);
  if(panel) panel.hidden = !zeigen;
  if(tag) tag.textContent = zeigen ? P.length + ' offen' : '';
  if(!box) return;
  box.innerHTML = zeigen ? `<table class="tbl"><thead><tr><th>Symbol</th><th class="m">Menge</th><th class="m">Einstieg</th><th class="m">Kurs</th><th class="m">Stop</th><th class="m">Ergebnis</th><th>Seit</th></tr></thead><tbody>
    ${P.map(p => {
      const richtung = p.richtung === 'kauf' ? 'Kauf' : p.richtung === 'verkauf' ? 'Verkauf' : 'Richtung unbekannt';
      const stop = [cpHat(p.stop) ? 'SL ' + num(p.stop,5) : null,
        cpHat(p.take_profit) ? 'TP ' + num(p.take_profit,5) : null].filter(Boolean).join(' · ') || '–';
      const swap = cpHat(p.swap) && Math.abs(Number(p.swap)) > 1e-9
        ? `<br><small class="na">Swap ${cpVz(p.swap, w)}</small>` : '';
      return `<tr>
        <td><b>${esc(p.symbol || '–')}</b><br><small class="na">${esc(richtung)} · Ticket ${esc(String(p.ticket ?? '–'))}</small></td>
        <td class="m">${num(p.volumen, 2)}</td>
        <td class="m">${num(p.einstieg, 5)}</td>
        <td class="m">${num(p.kurs, 5)}</td>
        <td class="m">${stop}</td>
        <td class="m ${cls(p.gewinn)}">${cpVz(p.gewinn, w)}${swap}</td>
        <td>${esc(cpZeit(p.eroeffnet))}</td>
      </tr>`;
    }).join('')}</tbody></table>` : '';
}
