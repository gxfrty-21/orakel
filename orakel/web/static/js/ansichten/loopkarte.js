/* Loop-Karte in Research: MT5-Demo-Konto, liegende Acht mit sechs Stationen,
   Loop-Gewichte und Lernfortschritt. Konto und Trades kommen aus demselben
   MT5-Block wie /api/report; die Gewichte aus SQLite. Fehlt eine Grundlage,
   steht «–» oder der Leerzustand, es gibt keine Ersatzzahlen. */
import { R } from '../kern/daten.js?v=197';
import { $, esc, num } from '../kern/helfer.js?v=197';
import { lernZustand } from './lernen.js?v=197';

const LP_NS = 'http://www.w3.org/2000/svg';
const LP_A = 132, LP_B = 72, LP_MX = 180, LP_MY = 120;

/* Inline-Symbole, alle im 24er-Raster, Strichstärke 2, runde Enden. */
const LP_ICONS = {
  kerze: '<path d="M8 2v4M8 18v4M16 2v3M16 13v9"/><rect x="5" y="6" width="6" height="12" rx="1"/><rect x="13" y="5" width="6" height="8" rx="1"/>',
  wecker: '<circle cx="12" cy="13" r="7"/><path d="M12 9.5V13l2.5 1.5M5 5.5l2.5 2M19 5.5l-2.5 2M4.5 13h-2M21.5 13h-2M7.3 18.6L5.8 20.8M16.7 18.6l1.5 2.2"/>',
  dokument: '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h6M10 16h6"/>',
  dokumente: '<path d="M8 6h9.5a2 2 0 0 1 2 2v11"/><rect x="4" y="8" width="12" height="13" rx="2"/><path d="M8 13h4M8 17h4"/>',
  chart: '<path d="M4 20h16"/><rect x="5.5" y="12" width="3" height="6" rx=".6"/><rect x="10.5" y="8" width="3" height="10" rx=".6"/><rect x="15.5" y="4" width="3" height="14" rx=".6"/>',
  gehirn: '<path d="M12 5.2A2.7 2.7 0 0 0 7.3 4.4 2.9 2.9 0 0 0 4.2 8.6a2.9 2.9 0 0 0 .7 4.7A2.9 2.9 0 0 0 8 18.9a2.8 2.8 0 0 0 4 1.6zM12 5.2a2.7 2.7 0 0 1 4.7-.8 2.9 2.9 0 0 1 3.1 4.2 2.9 2.9 0 0 1-.7 4.7 2.9 2.9 0 0 1-3.1 5.6 2.8 2.8 0 0 1-4 1.6z"/><path d="M8.2 9.6c1 0 1.5.5 1.5 1.5M15.8 9.6c-1 0-1.5.5-1.5 1.5M8.2 14.4c1 0 1.5.5 1.5 1.5M15.8 14.4c-1 0-1.5.5-1.5 1.5"/>',
};

/* Reihenfolge im Lauf der Acht: rechte Schleife (mint) im Uhrzeigersinn,
   danach linke Schleife (violett) gegen den Uhrzeigersinn. */
const LP_STATIONEN = [
  { lobe: 'm', frac: 0.25, icon: 'kerze', label: 'Markt beobachten' },
  { lobe: 'm', frac: 0.50, icon: 'wecker', label: 'Signal prüfen' },
  { lobe: 'm', frac: 0.75, icon: 'dokument', label: 'Trade erfassen' },
  { lobe: 'v', frac: 0.25, icon: 'gehirn', label: 'Trades auswerten' },
  { lobe: 'v', frac: 0.50, icon: 'chart', label: 'Gewichte bilden' },
  { lobe: 'v', frac: 0.75, icon: 'dokumente', label: 'Gewichte anwenden' },
];

let lpRaf = null;

const lpHat = v => v !== null && v !== undefined && v !== '' && Number.isFinite(Number(v));
const lpHtmlZahl = v => `<span class="lp-zahl-inline">${esc(String(v))}</span>`;

function lpDatum(iso, mitJahr = false) {
  const d = new Date(iso || '');
  if (!iso || isNaN(d.getTime())) return '–';
  const opt = { day: '2-digit', month: '2-digit', timeZone: 'Europe/Zurich' };
  if (mitJahr) opt.year = 'numeric';
  return d.toLocaleDateString('de-CH', opt);
}

function lpDatumZeit(iso) {
  const d = new Date(iso || '');
  if (!iso || isNaN(d.getTime())) return '–';
  return d.toLocaleString('de-CH', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Europe/Zurich',
  });
}

function lpVorzeichen(v, einheit) {
  const n = Number(v);
  const vz = n > 0 ? '+' : n < 0 ? '-' : '';
  return vz + num(Math.abs(n), 2) + (einheit ? ' ' + einheit : '');
}

function lpStand(iso) {
  const d = new Date(iso || '');
  if (!iso || isNaN(d.getTime())) return null;
  const alter = (Date.now() - d.getTime()) / 1000;
  const frisch = alter <= 300;
  const titel = alter < 60 ? 'gerade gelesen' : `vor ${Math.max(1, Math.floor(alter / 60))} Min. gelesen`;
  return {
    datum: lpDatumZeit(iso),
    label: frisch ? 'frisch' : 'älter',
    klasse: frisch ? 'is-frisch' : 'is-aelter',
    titel,
  };
}

/* Mini-Chart nur für abgeschlossene Demo-Trades. Der Verlauf wird aus dem
   aktuellen MT5-Kontostand und den Netto-Werten der Trades gebildet; die
   Paper-Buchhaltung wird nie verwendet. */
function lpVerlaufHtml(L, waehrung, trades) {
  if (!lpHat(trades) || Number(trades) <= 0) return '';
  const punkte = (Array.isArray(L.verlauf) ? L.verlauf : [])
    .map(p => [p && p[0], Number(p && p[1])])
    .filter(p => p[0] && Number.isFinite(p[1]));
  if (punkte.length < 2) return '';
  const werte = punkte.map(p => p[1]);
  const min = Math.min(...werte), max = Math.max(...werte);
  const W = 240, H = 72, PX = 6, PY = 8;
  const span = max - min;
  const punkteXY = punkte.map((p, i) => {
    const x = PX + i / (punkte.length - 1) * (W - 2 * PX);
    const anteil = span === 0 ? 0.5 : (p[1] - min) / span;
    const y = H - PY - anteil * (H - 2 * PY);
    return [x, y];
  });
  const linie = punkteXY.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
  const flaeche = `${linie} L${(W - PX).toFixed(1)} ${H - PY} L${PX} ${H - PY} Z`;
  const letzter = punkteXY[punkteXY.length - 1];
  const zeitraum = (L && L.zeitraum) || {};
  const start = lpHat(zeitraum.start) ? Number(zeitraum.start) : punkte[0][1];
  const teile = [];
  if (lpHat(zeitraum.betrag)) teile.push(lpVorzeichen(zeitraum.betrag, waehrung));
  if (lpHat(zeitraum.pct)) teile.push(lpVorzeichen(zeitraum.pct, '%'));
  const spitze = punkte.reduce((a, p) => (p[1] > a[1] ? p : a), punkte[0]);
  return `<figure class="lp-chart-box">
    <svg class="lp-chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Verlauf des MT5-Demo-Kontos aus geschlossenen Demo-Trades">
      <path class="lp-chart-flaeche" d="${flaeche}"></path>
      <path class="lp-chart-linie" d="${linie}"></path>
      <circle class="lp-chart-punkt" cx="${letzter[0].toFixed(1)}" cy="${letzter[1].toFixed(1)}" r="3"></circle>
    </svg>
    <figcaption>
      <div class="lp-chartfuss">
        <span>Start ${esc(num(start, 2))} ${esc(waehrung)} · seit ${esc(lpDatum(punkte[0][0], true))}</span>
        <span class="lp-delta">${esc(teile.join(' · ') || 'keine Veränderung')}</span>
      </div>
      <div class="lp-spitze">Höchststand ${esc(num(spitze[1], 2))} ${esc(waehrung)} am ${esc(lpDatum(spitze[0], true))} · Spitze = höchster Stand im Zeitraum</div>
    </figcaption>
  </figure>`;
}

/* Liegende Acht: zwei Schleifen, die sich in der Mitte kreuzen. */
function lpLobe(seite) {
  const n = 72, punkte = [];
  const start = seite === 'm' ? -Math.PI / 2 : Math.PI / 2;
  for (let i = 0; i <= n; i++) {
    const t = start + Math.PI * i / n;
    const x = LP_MX + LP_A * Math.cos(t);
    const y = LP_MY + LP_B * Math.sin(2 * t);
    punkte.push(`${x.toFixed(2)} ${y.toFixed(2)}`);
  }
  return 'M' + punkte.join(' L');
}

/* Ein Zustand für Statustext, Indikatorfarbe und aktive Station. */
function lpZustand(L) {
  if (!L) return { text: 'Loop wird geladen …', klasse: 'is-leer', station: 0 };
  const konto = L.konto || {};
  const trades = lpHat(L.geschlossene_trades) ? Number(L.geschlossene_trades) : null;
  const gewichte = Array.isArray(L.gewichte) ? L.gewichte : [];
  const anteil = L.fortschritt && lpHat(L.fortschritt.prozent)
    ? Number(L.fortschritt.prozent) : null;
  if (trades === null) {
    return {
      text: lpHat(konto.wert) ? 'Anzahl Trades nicht lesbar' : 'Keine MT5-Demo-Daten',
      klasse: 'is-leer', station: 0,
    };
  }
  if (trades === 0) return { text: 'Wartet auf abgeschlossene Demo-Trades', klasse: 'is-wartet', station: 0 };
  if (!gewichte.length) {
    if (anteil === null) return { text: 'Wartet auf eine aktive Strategie', klasse: 'is-wartet', station: 0 };
    return { text: 'Demo-Trades werden ausgewertet', klasse: 'is-aktiv', station: 3 };
  }
  if (anteil !== null && anteil < 100) return { text: 'Loop bildet Gewichte', klasse: 'is-aktiv', station: 4 };
  return { text: 'Loop wendet Gewichte an', klasse: 'is-aktiv', station: 5 };
}

function lpAchtHtml(L, aktiv) {
  const dM = lpLobe('m'), dV = lpLobe('v');
  const dAcht = `${dM} ${dV.replace(/^M/, 'L')} Z`;
  const li = (s, i) =>
    `<li class="${s.lobe}${i === aktiv ? ' is-aktiv' : ''}" data-station="${i + 1}"><span class="lp-leg-nr" aria-hidden="true">${i + 1}</span><span>${esc(s.label)}</span></li>`;
  const legende = `<ul class="lp-legende-gruppe lp-gruppe-m" aria-label="Stationen 1 bis 3">${LP_STATIONEN.slice(0, 3).map(li).join('')}</ul>
    <ul class="lp-legende-gruppe lp-gruppe-v" aria-label="Stationen 4 bis 6">${LP_STATIONEN.slice(3).map((s, i) => li(s, i + 3)).join('')}</ul>`;
  const namen = LP_STATIONEN.map(s => s.label).join(', ');
  const zustand = lpZustand(L);
  return `<div class="lp-buehne">
    <svg class="lp-acht" viewBox="0 -14 360 254" role="img" aria-label="Liegende Acht als Loop mit sechs Stationen: ${esc(namen)}">
      <g aria-hidden="true">
        <path class="lp-linie lp-linie-m" d="${dM}"></path>
        <path class="lp-linie lp-linie-v" d="${dV}"></path>
        <path class="lp-linie-lauf" d="${dAcht}" fill="none" stroke="none"></path>
        <g class="lp-pfeile" data-lp-pfeile="m"></g>
        <g class="lp-pfeile" data-lp-pfeile="v"></g>
        <path class="lp-schweif" d=""></path>
        <g class="lp-komet">
          <circle class="lp-komet-halo" r="11"></circle>
          <circle class="lp-kern" r="3.4"></circle>
        </g>
        <g class="lp-knoten">
          <circle class="lp-knoten-hof" cx="${LP_MX}" cy="${LP_MY}" r="9"></circle>
          <circle class="lp-knoten-punkt" cx="${LP_MX}" cy="${LP_MY}" r="4.5"></circle>
        </g>
      </g>
      <g class="lp-stationen" data-lp-stationen></g>
    </svg>
    <div class="lp-status ${zustand.klasse}" id="lpStatus" role="status">${esc(zustand.text)}</div>
    <div class="lp-legende" role="group" aria-label="Stationen im Loop, Reihenfolge 1 bis 6">${legende}</div>
  </div>`;
}

function lpSchweifD(pfad, laenge, s, len) {
  const n = 9;
  let d = '';
  for (let i = 0; i <= n; i++) {
    const pos = ((s - len + (len * i / n)) % laenge + laenge) % laenge;
    const p = pfad.getPointAtLength(pos);
    d += `${i ? 'L' : 'M'}${p.x.toFixed(2)} ${p.y.toFixed(2)}`;
  }
  return d;
}

function lpStarteAcht(svg, aktiv) {
  if (!svg) return;
  const q = s => svg.querySelector(s);
  const pfade = { v: q('.lp-linie-v'), m: q('.lp-linie-m') };
  const lauf = q('.lp-linie-lauf');
  const schweif = q('.lp-schweif');
  const komet = q('.lp-komet');
  const pfeile = { v: q('[data-lp-pfeile="v"]'), m: q('[data-lp-pfeile="m"]') };
  const stationenBox = q('[data-lp-stationen]');
  if (!pfade.v || !pfade.m || !lauf || !schweif || !komet || !stationenBox) return;

  const laengen = { v: pfade.v.getTotalLength(), m: pfade.m.getTotalLength() };
  if (!(laengen.v > 0) || !(laengen.m > 0)) return;
  const gesamt = lauf.getTotalLength();
  if (!(gesamt > 0)) return;

  LP_STATIONEN.forEach((st, i) => {
    const p = pfade[st.lobe].getPointAtLength(laengen[st.lobe] * st.frac);
    const g = document.createElementNS(LP_NS, 'g');
    const istStart = i === 0;
    g.setAttribute('class', `lp-station lp-station-${st.lobe}${i === aktiv ? ' is-aktiv' : ''}${istStart ? ' lp-station-start' : ''}`);
    g.setAttribute('transform', `translate(${p.x.toFixed(2)} ${p.y.toFixed(2)})`);
    g.setAttribute('data-station', i + 1);
    const start = istStart
      ? '<g class="lp-start" transform="translate(0 -46)"><line class="lp-start-strich" x1="0" y1="9" x2="0" y2="17"></line><rect x="-26" y="-9" width="52" height="18" rx="9"></rect><text y="4.5" text-anchor="middle">Start</text></g>'
      : '';
    const rHalo = istStart ? 29 : 24;
    const rKreis = istStart ? 23 : 19;
    const nrPos = istStart ? 'translate(19 -19)' : 'translate(16 -16)';
    const icon = istStart
      ? `<g transform="scale(1.12)"><g class="lp-station-icon" transform="translate(-12 -12)">${LP_ICONS[st.icon]}</g></g>`
      : `<g class="lp-station-icon" transform="translate(-12 -12)">${LP_ICONS[st.icon]}</g>`;
    g.innerHTML = `<circle class="lp-station-halo" r="${rHalo}"></circle>
      <circle class="lp-station-kreis" r="${rKreis}"></circle>
      ${icon}
      <g class="lp-station-nr" transform="${nrPos}"><circle r="10.5"></circle><text y="4.5" text-anchor="middle">${i + 1}</text></g>${start}`;
    stationenBox.appendChild(g);
  });

  for (const lobe of ['v', 'm']) {
    const box = pfeile[lobe];
    if (!box) continue;
    const L = laengen[lobe];
    for (const frac of [0.125, 0.375, 0.625, 0.875]) {
      const p = pfade[lobe].getPointAtLength(L * frac);
      const davor = pfade[lobe].getPointAtLength(L * frac - 1);
      const winkel = Math.atan2(p.y - davor.y, p.x - davor.x) * 180 / Math.PI;
      const a = document.createElementNS(LP_NS, 'path');
      a.setAttribute('class', `lp-pfeil lp-pfeil-${lobe}`);
      a.setAttribute('d', 'M-7 -6.5 L3.5 0 L-7 6.5');
      a.setAttribute('transform', `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)}) rotate(${winkel.toFixed(1)})`);
      box.appendChild(a);
    }
  }

  const ruhig = Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const TEMPO = 0.045;   // Pixel pro Millisekunde: ruhiger Lauf
  const SCHWEIF = 42;    // Länge des Schweifs in Pixeln
  const stAktiv = LP_STATIONEN[Math.max(0, Math.min(LP_STATIONEN.length - 1, aktiv))];
  const sRuhe = stAktiv.lobe === 'm'
    ? laengen.m * stAktiv.frac
    : laengen.m + laengen.v * stAktiv.frac;
  const sStart = laengen.m * LP_STATIONEN[0].frac;

  function zeichne(zeit) {
    const s = ruhig ? sRuhe : (zeit * TEMPO + sStart) % gesamt;
    const kopf = lauf.getPointAtLength(s);
    schweif.setAttribute('d', lpSchweifD(lauf, gesamt, s, SCHWEIF));
    komet.setAttribute('transform', `translate(${kopf.x.toFixed(2)} ${kopf.y.toFixed(2)})`);
    if (!ruhig) lpRaf = requestAnimationFrame(zeichne);
  }
  if (ruhig) zeichne(0);
  else lpRaf = requestAnimationFrame(zeichne);
}

function lpLinksHtml(L) {
  const konto = (L && L.konto) || {};
  const hatWert = lpHat(konto.wert);
  const waehrung = konto.waehrung || '';
  const wertHtml = hatWert
    ? `<span class="lp-zahl">${esc(num(Number(konto.wert), 2))}</span><span class="lp-waehrung">${esc(waehrung)}</span>`
    : '<span class="lp-wert-leer">–</span>';
  const trades = L && lpHat(L.geschlossene_trades) ? Number(L.geschlossene_trades) : null;
  const kontoId = L && lpHat(konto.konto_id) ? String(konto.konto_id) : '';
  const stand = L && konto.zeit ? lpStand(konto.zeit) : null;
  let lage;
  if (!L) lage = 'Wird geladen …';
  else if (!hatWert) lage = (kontoId || stand) ? 'Kontostand nicht lesbar' : 'Keine MT5-Demo-Daten';
  else if (trades === null) lage = 'Anzahl Trades nicht lesbar';
  else if (trades === 0) lage = `${lpHtmlZahl(0)} geschlossene Trades · keine Veränderung`;
  else {
    const z = L.zeitraum || {};
    const teile = [];
    if (lpHat(z.betrag)) teile.push(`<span class="lp-zahl-inline">${esc(lpVorzeichen(z.betrag, waehrung))}</span>`);
    if (lpHat(z.pct)) teile.push(`<span class="lp-zahl-inline">${esc(lpVorzeichen(z.pct, '%'))}</span>`);
    lage = `${lpHtmlZahl(trades)} geschlossene Trades` + (teile.length ? ` · ${teile.join(' · ')}` : '');
  }
  const kontoHtml = kontoId
    ? `<div class="lp-meta-row"><span>Konto</span><b class="lp-mono lp-meta-rechts">${esc(kontoId)}</b></div>`
    : '';
  const standHtml = stand
    ? `<div class="lp-meta-row"><span>Stand</span><span class="lp-meta-rechts"><time class="lp-mono" title="${esc(stand.titel)}">${esc(stand.datum)}</time><span class="lp-frisch ${stand.klasse}">${esc(stand.label)}</span></span></div>`
    : '';
  const info = (kontoHtml || standHtml)
    ? `<div class="lp-konto-info">${kontoHtml}${standHtml}</div>` : '';
  return `<article class="lp-karte lp-links" aria-label="MT5-Demo-Konto, Kontostand">
    <header class="lp-kopf">
      <div><span class="lp-kicker">MT5-Demo-Konto</span><h2 class="lp-titel">Kontostand</h2></div>
    </header>
    <div class="lp-wert">${wertHtml}</div>
    <div class="lp-meta">${lage}</div>
    ${info}
    ${lpVerlaufHtml(L, waehrung, trades)}
  </article>`;
}

function lpRechtsHtml(L) {
  const gewichte = Array.isArray(L && L.gewichte) ? L.gewichte : [];
  let inhalt;
  if (!L) {
    inhalt = '<div class="lp-leer"><p>Wird geladen …</p></div>';
  } else if (gewichte.length) {
    const balken = gewichte.map((g, i) => {
      const proz = Math.max(0, Number(g.prozent) || 0);
      const breite = Math.min(100, proz > 0 ? Math.max(proz, 1.5) : 0);
      const trades = Number(g.trades) || 0;
      return `<div class="lp-balken">
        <div class="lp-balken-kopf"><span class="lp-name" title="${esc(g.strategie)}">${esc(g.strategie || '–')}</span><b>${esc(num(proz, 1))} %</b></div>
        <div class="lp-spur" aria-hidden="true"><span class="lp-fuell lp-fuell-${i % 2 ? 'm' : 'v'}" style="width:${breite.toFixed(1)}%"></span></div>
        <div class="lp-balken-fuss">${trades} ${trades === 1 ? 'Trade' : 'Trades'}${g.berechnet_at ? ' · ' + esc(lpDatum(g.berechnet_at, true)) : ''}</div>
      </div>`;
    }).join('');
    inhalt = `<div class="lp-balkenliste">${balken}</div>
      <p class="lp-fuss">${L.berechnet_at ? 'Berechnet ' + esc(lpDatumZeit(L.berechnet_at)) : 'Gespeicherte Loop-Gewichte'}</p>`;
  } else {
    const trades = lpHat(L.geschlossene_trades) ? Number(L.geschlossene_trades) : null;
    let leerText = 'Noch keine Lerngrundlage. Sobald abgeschlossene Demo-Trades vorliegen, kann der Loop erste Gewichte bilden.';
    if (trades === null) leerText = 'Keine MT5-Demo-Daten. Sobald Kontostand und Trades lesbar sind, kann der Loop erste Gewichte bilden.';
    else if (trades > 0) leerText = 'Demo-Trades liegen vor. Die Auswertung steht noch aus; danach kann der Loop erste Gewichte bilden.';
    inhalt = `<div class="lp-leer">
      <svg class="lp-leer-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h16"></path><path d="M7 20v-5M12 20V9M17 20V5"></path></svg>
      <div>
        <p>${esc(leerText)}</p>
        <small>${gewichte.length} gespeicherte Gewichte</small>
      </div>
    </div>`;
  }
  return `<article class="lp-karte lp-rechts" aria-label="Loop-Gewichte">
    <header class="lp-kopf">
      <div><span class="lp-kicker">Loop</span><h2 class="lp-titel">Gewichte</h2></div>
    </header>
    ${inhalt}
  </article>`;
}

function lpFortHtml(L) {
  const f = (L && L.fortschritt) || {};
  const anteil = lpHat(f.prozent) ? Math.max(0, Math.min(100, Number(f.prozent))) : null;
  const prozText = anteil === null ? '–' : `${esc(num(anteil, Number.isInteger(anteil) ? 0 : 1))} %`;
  let sub;
  if (!L) {
    sub = 'Wird geladen …';
  } else if (anteil === null) {
    sub = 'Keine aktive Auswahl: der Fortschritt hat noch keine Grundlage.';
  } else {
    const mit = Number(f.mit_gewicht) || 0, von = Number(f.strategien) || 0;
    sub = `${lpHtmlZahl(mit)} von ${lpHtmlZahl(von)} Strategien mit gespeicherten Loop-Gewichten`;
    if (lpHat(L.geschlossene_trades)) {
      sub += ` · ${lpHtmlZahl(Number(L.geschlossene_trades))} abgeschlossene Demo-Trades`;
    }
  }
  const aria = anteil === null ? '' : ` aria-valuenow="${anteil}"`;
  const zustand = lernZustand();
  return `<div class="lp-fort">
    <div class="lp-fort-kopf">
      <div><span class="lp-kicker">Lernstand</span><h2 class="lp-titel">Loop-Gewichte</h2></div>
      <div class="lp-fort-rechts">
        <span class="si-state is-${esc(zustand.state)}" id="siState">${esc(zustand.text)}</span>
        <b class="lp-fort-wert">${prozText}</b>
      </div>
    </div>
    <div class="lp-fort-spur" role="progressbar" aria-label="Anteil aktiver Strategien mit gespeichertem Loop-Gewicht" aria-valuemin="0" aria-valuemax="100"${aria}>
      <span style="width:${anteil === null ? 0 : anteil}%"></span>
    </div>
    <div class="lp-fort-sub">${sub}</div>
    <p class="lp-fort-erklaerung">100 % = jede aktive Strategie hat ein gespeichertes Loop-Gewicht.</p>
  </div>`;
}

export function stoppeLoopkarte() {
  if (lpRaf !== null) { cancelAnimationFrame(lpRaf); lpRaf = null; }
}

export function renderLoopkarte() {
  const el = $('#loopKarte');
  if (!el) return;
  stoppeLoopkarte();
  const L = R && R.loop;
  const aktiv = lpZustand(L).station;
  el.innerHTML = `<div class="lp-grid">
      ${lpLinksHtml(L)}
      <div class="lp-mitte" role="group" aria-label="Loop aus sechs Stationen">${lpAchtHtml(L, aktiv)}</div>
      ${lpRechtsHtml(L)}
    </div>
    ${lpFortHtml(L)}`;
  lpStarteAcht(el.querySelector('.lp-acht'), aktiv);
}
