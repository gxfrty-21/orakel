/* Prop Farm: Pixel-Art-Nachthof im Orakel-Look.
   Alle Zahlen kommen aus /api/report der Kopie. Challenge-Fortschritt und
   Payouts sind dort nicht gespeichert; diese Stellen bleiben bewusst «–». */
import { R } from '../kern/daten.js?v=197';
import { $, esc, num, money, kurzZeit } from '../kern/helfer.js?v=197';
import { starteFarmSzene, stoppeFarmSzene, FARM_BREITE, FARM_HOEHE } from './farm-szene.js?v=197';

const ORTE = [
  { id: 'scheune', name: 'Scheune', art: 'Stall', text: 'Stall am Haupthof mit warmem Fensterlicht', tag: 'SCHEUNE', x: 11.9, y: 16.7, w: 35.6, h: 45.6 },
  { id: 'silo', name: 'Silo', art: 'Speicher', text: 'Silo am Feldrand mit Leiter und Kuppeldach', tag: 'SILO', x: 71.9, y: 8.9, w: 20.0, h: 53.3 },
  { id: 'nordfeld', name: 'Nordfeld', art: 'Feld', text: 'Feld südlich des Wegs, zwischen Teich und Silo', tag: 'NORDFELD', x: 48.1, y: 77.8, w: 25.0, h: 18.3, feld: true },
  { id: 'suedfeld', name: 'Südfeld', art: 'Feld', text: 'Großes Feld im Vordergrund rechts', tag: 'SÜDFELD', x: 73.75, y: 65.6, w: 25.9, h: 33.9, feld: true },
];

const ORT_FEHLT = 'Keine Challenge-Daten in dieser Kopie: Phase, Ziel und Regeln sind nicht gespeichert. Es werden keine Werte geschätzt.';
let farmAuswahl = null;
let letzterFokus = null;
let escapeAktiv = false;

function hatZahl(v) {
  return v !== null && v !== undefined && v !== '' && Number.isFinite(Number(v));
}

function geld(v, w) {
  return hatZahl(v) ? `${w ? esc(String(w)) + ' ' : ''}${num(Number(v), 2)}` : '–';
}

function farmWerte() {
  const konto = R?.konto || null;
  const paper = R?.paper?.konto || null;
  const positionen = Array.isArray(R?.paper?.positionen) ? R.paper.positionen : null;
  const paperWert = hatZahl(konto?.equity) ? Number(konto.equity)
    : hatZahl(paper?.cash) ? Number(paper.cash) : null;
  const paperCash = hatZahl(paper?.cash) ? Number(paper.cash)
    : hatZahl(konto?.cash) ? Number(konto.cash) : null;
  const start = hatZahl(R?.cockpit?.konto?.start_kapital) ? Number(R.cockpit.konto.start_kapital) : null;
  const tick = R?.paper?.letzter_tick || R?.cockpit?.konto?.zeit || '';
  const mt5ok = R?.mt5?.ok === true && R.mt5.konto;
  const mk = mt5ok ? R.mt5.konto : null;
  const h = R?.handel || {};
  return {
    paper: { wert: paperWert, cash: paperCash, start, tick },
    paperPos: positionen ? positionen.length : null,
    mt5: mk ? {
      balance: mk.balance,
      waehrung: mk.waehrung,
      server: mk.server,
      demo: mk.demo === true,
      positionen: Array.isArray(R.mt5.positionen) ? R.mt5.positionen.length : null,
      trades: Array.isArray(R.mt5.trades) ? R.mt5.trades.length : null,
    } : null,
    handel: {
      paperOnly: h.paper_only === true && h.paper_sperre === true,
      modus: h.handelsmodus ?? null,
      freigabe: h.order_freigabe,
      demoFreigabe: h.demo_order_freigabe === true,
      demoAktiv: h.handelsmodus === 'demo' && h.echte_orders === false && h.echtgeld_gesperrt === true
        && h.demo_order?.konto_demo === true && h.demo_order?.konto_erwartet === true && h.demo_order?.freigabe === true,
      echtgeldGesperrt: h.echtgeld_gesperrt === true,
    },
  };
}

function kopfHtml() {
  return `
    <div class="farm-head">
      <div>
        <span class="farm-kicker">ORAKEL / PROP FARM · NACHTHOF</span>
        <h1>Prop Farm</h1>
        <p class="sub">Echte Pixel-Art: ein Nachthof mit Scheune, Silo, Teich, Tieren, Laternen und Nebel. Felder und Ställe öffnen die Challenge-Details. Alle Zahlen sind Demo- oder Simulationsdaten aus dieser Kopie; ein Prop-Firm-Konto ist nicht verbunden.</p>
      </div>
    </div>
    <div class="farm-honest" role="note"><b>DEMO</b><span>Demo-Zahlen, kein Prop-Firm-Konto verbunden, keine echten Orders</span></div>`;
}

function pillsHtml(H) {
  const paper = H.paper.wert == null ? '–' : money(H.paper.wert);
  return `
    <div class="farm-pills" aria-label="Status der Prop Farm">
      <span class="farm-pill farm-pill-warn" title="Keine Prop-Farm-Daten in der Kopie"><i class="dot farm-dot-warn" aria-hidden="true"></i>–/– funded · – evals</span>
      <span class="farm-pill farm-pill-good" title="Paper-Kontostand aus dem Paper-Konto der Kopie"><i class="dot farm-dot-good" aria-hidden="true"></i>Paper-Konto ${esc(paper)}</span>
    </div>`;
}

function harvestHtml() {
  return `
    <article class="cpKachel farmHarvest" aria-label="Harvest-Kiste">
      <div class="farmCrateKopf">
        <span class="farm-kicker">HARVEST-KISTE</span>
        <span class="farmCrateTag">– geerntet</span>
      </div>
      <div class="farmCrate" role="img" aria-label="Leere Erntekiste, keine Payouts in der Kopie">
        <div class="farmCratePlanke oben" aria-hidden="true"></div>
        <div class="farmCrateInnen">
          <span class="farmCrateDash" aria-hidden="true">–</span>
          <span class="farmCrateTxt"><b>Harvest</b><small>Payouts als geerntete Früchte</small></span>
        </div>
        <div class="farmCratePlanke unten" aria-hidden="true"></div>
      </div>
      <dl class="farmHarvestZeilen">
        <div><dt>Prozent vom Einsatz</dt><dd>–</dd></div>
        <div><dt>Anzahl Evaluierungen</dt><dd>–</dd></div>
      </dl>
      <p class="farmCrateHinweis">Keine Payout-Daten in der Kopie: Die Erntekiste zeigt keine Früchte, Payouts stehen auf «–». Es werden keine Früchte oder Zahlen erfunden.</p>
    </article>`;
}

function hotHtml() {
  return ORTE.map(o => `<button type="button" class="farm-hot${farmAuswahl === o.id ? ' is-selected' : ''}" data-farm="${o.id}"
      style="--x:${o.x}%;--y:${o.y}%;--w:${o.w}%;--h:${o.h}%"
      aria-label="${esc(o.name)} – ${esc(o.art)}, Detailkarte öffnen" aria-controls="farmDetail" aria-pressed="${farmAuswahl === o.id}">
      <span class="farm-hot-rahmen" aria-hidden="true"></span>
      <span class="farm-hot-tag" aria-hidden="true">${esc(o.tag)}</span>
    </button>`).join('');
}

function orteHtml() {
  return `
    <div class="farm-orte" role="group" aria-label="Orte auf der Farm">
      ${ORTE.map(o => `<button type="button" class="farmOrt${farmAuswahl === o.id ? ' on' : ''}" data-farm-btn="${o.id}" aria-controls="farmDetail" aria-pressed="${farmAuswahl === o.id}">${esc(o.name)}</button>`).join('')}
    </div>
    <p class="farm-hinweis">Scheune, Silo oder ein Feld anklicken für Phase, Ziel und Regeln. Die Felder liegen brach, weil keine Challenge-Daten verbunden sind. Der Teich ist reine Landschaft.</p>`;
}

function phasenHtml() {
  const stufen = ['Saat', 'Setzling', 'reif', 'geerntet'];
  return `<div class="farmPhasen" aria-label="Wachstumsstufen ohne Challenge-Daten">
      ${stufen.map((s, i) => `<span class="farmPhase"><i aria-hidden="true" class="farmPhasePunkt p${i}"></i>${s} <b>–</b></span>`).join('')}
    </div>`;
}

function detailHtml() {
  if (!farmAuswahl) {
    return `
      <div class="ph">Challenge-Details<span class="sp"></span><span class="tag">Feld oder Stall wählen</span></div>
      <div class="farmDetailBody farmDetailLeer">
        <span class="farm-kicker">CHALLENGE</span>
        <h2>Noch kein Ort gewählt</h2>
        <p>Ein Klick auf ein Feld oder einen Stall öffnet hier Phase, Ziel und Regeln der Challenge.</p>
        <p class="farmDetailHinweis">In dieser Kopie sind keine Challenge-Daten gespeichert; die Felder liegen brach und alle Angaben bleiben «–».</p>
      </div>`;
  }
  const o = ORTE.find(x => x.id === farmAuswahl);
  return `
    <div class="ph">Challenge-Details<span class="sp"></span><button type="button" class="toggle farmClose" id="farmClose" aria-label="Detailkarte schliessen">Schliessen</button></div>
    <div class="farmDetailBody">
      <span class="farm-kicker">DETAILKARTE · ${esc(o.art.toUpperCase())}</span>
      <h2>${esc(o.name)}</h2>
      <p class="farmDetailOrt">${esc(o.text)}</p>
      <span class="pill w farmDetailStatus">Keine Challenge verbunden</span>
      ${o.feld ? phasenHtml() : ''}
      <dl class="farmDetailListe">
        <div><dt>Phase</dt><dd>–</dd></div>
        <div><dt>Ziel</dt><dd>–</dd></div>
        <div><dt>Regeln</dt><dd>–</dd></div>
      </dl>
      <p class="farmDetailHinweis">${ORT_FEHLT}</p>
    </div>`;
}

function faktenHtml(H) {
  const paperWert = money(H.paper.wert);
  const paperNotiz = H.paper.wert == null
    ? 'Paper-Konto nicht verfügbar'
    : `Bargeld ${money(H.paper.cash)} · Start ${money(H.paper.start)}${H.paper.tick ? ' · Stand ' + esc(kurzZeit(H.paper.tick)) : ''}`;
  const mt5 = H.mt5;
  const mt5Wert = mt5 ? geld(mt5.balance, mt5.waehrung) : '–';
  const mt5Notiz = mt5
    ? `${esc(mt5.server || 'Server unbekannt')} · ${mt5.demo ? 'Demo-Konto' : 'kein Demo-Konto'} · ${mt5.positionen ?? '–'} Positionen · ${mt5.trades ?? '–'} Trades · nur Lesen`
    : 'MT5-Kontodaten nicht verfügbar';
  const schutzWert = H.handel.demoAktiv ? '<span class="up">Demo-only</span>'
    : H.handel.paperOnly ? '<span class="up">Paper-only</span>' : '–';
  const schutzNotiz = `Handelsmodus ${esc(H.handel.modus ?? '–')} · Demo-Freigabe ${H.handel.demoFreigabe ? 'aktiv' : 'aus'} · order_freigabe (Paper) = ${esc(String(H.handel.freigabe ?? '–'))} · Echtgeld ${H.handel.echtgeldGesperrt ? 'gesperrt' : 'nicht bestätigt'}`;
  const karten = [
    ['Paper-Kontostand', esc(paperWert), esc(paperNotiz)],
    ['Paper-Positionen', H.paperPos == null ? '–' : String(H.paperPos), H.paperPos == null ? 'Paper-Positionen nicht verfügbar' : 'offene Positionen im Paper-Konto'],
    ['MT5-Demo-Konto', mt5Wert, mt5Notiz],
    ['Schutz', schutzWert, schutzNotiz],
  ];
  return `
    <div class="ph">Konten in der Kopie<span class="sp"></span><span class="tag">echte Werte, nur lesend</span></div>
    <div class="farmFaktenGrid">
      ${karten.map(k => `<div class="kpi"><div class="l">${esc(k[0])}</div><div class="v">${k[1]}</div><div class="n">${k[2]}</div></div>`).join('')}
    </div>`;
}

function aktualisiereAuswahl(scroll = false) {
  const view = $('#v-farm');
  if (!view) return;
  view.querySelectorAll('.farm-hot').forEach(el => {
    const an = el.dataset.farm === farmAuswahl;
    el.classList.toggle('is-selected', an);
    el.setAttribute('aria-pressed', String(an));
  });
  view.querySelectorAll('.farmOrt').forEach(btn => {
    const an = btn.dataset.farmBtn === farmAuswahl;
    btn.classList.toggle('on', an);
    btn.setAttribute('aria-pressed', String(an));
  });
  const detail = $('#farmDetail');
  if (detail) {
    detail.innerHTML = detailHtml();
    const zu = detail.querySelector('#farmClose');
    if (zu) zu.addEventListener('click', schliesseDetail);
  }
  if (scroll) zeigeDetail();
}

function zeigeDetail() {
  if (!window.matchMedia('(max-width: 1100px)').matches) return;
  const detail = $('#farmDetail');
  if (!detail) return;
  const sanft = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  detail.scrollIntoView({ behavior: sanft ? 'smooth' : 'auto', block: 'nearest' });
}

function waehleOrt(id, { scroll = false, quelle = 'hot' } = {}) {
  if (!ORTE.some(o => o.id === id)) return;
  farmAuswahl = id;
  letzterFokus = quelle === 'btn'
    ? `.farmOrt[data-farm-btn="${id}"]`
    : `.farm-hot[data-farm="${id}"]`;
  aktualisiereAuswahl(scroll);
}

function schliesseDetail() {
  farmAuswahl = null;
  aktualisiereAuswahl();
  if (!letzterFokus) return;
  const ziel = document.querySelector('#v-farm ' + letzterFokus);
  if (ziel) ziel.focus();
}

function bindeAnsicht(view) {
  view.querySelectorAll('.farm-hot').forEach(el => {
    el.addEventListener('click', () => waehleOrt(el.dataset.farm, { scroll: true, quelle: 'hot' }));
  });
  view.querySelectorAll('.farmOrt').forEach(btn => {
    btn.addEventListener('click', () => waehleOrt(btn.dataset.farmBtn, { scroll: true, quelle: 'btn' }));
  });
  const zu = view.querySelector('#farmClose');
  if (zu) zu.addEventListener('click', schliesseDetail);
}

function escapeHandler(ev) {
  if (ev.key !== 'Escape' || !farmAuswahl) return;
  const view = document.querySelector('#v-farm');
  if (!view || view.hidden) return;
  ev.preventDefault();
  schliesseDetail();
}

export function renderFarm() {
  const view = $('#v-farm');
  if (!view || !R) return;
  if (!escapeAktiv) {
    escapeAktiv = true;
    document.addEventListener('keydown', escapeHandler);
  }
  const H = farmWerte();
  // Auto-Refresh ersetzt die Ansicht; Fokus auf Ort, Knopf oder Schliessen erhalten.
  const aktiv = document.activeElement;
  let fokusNachher = null;
  if (aktiv && view.contains(aktiv)) {
    if (aktiv.id === 'farmClose') fokusNachher = '#farmClose';
    else if (aktiv.classList?.contains('farm-hot')) fokusNachher = `.farm-hot[data-farm="${aktiv.dataset.farm}"]`;
    else if (aktiv.classList?.contains('farmOrt')) fokusNachher = `.farmOrt[data-farm-btn="${aktiv.dataset.farmBtn}"]`;
  }
  view.innerHTML = `
    ${kopfHtml()}
    <div class="farm-grid">
      <div class="farm-scene">
        ${pillsHtml(H)}
        <div class="farm-buehne" id="farmBuehne">
          <canvas class="farmCanvas" width="${FARM_BREITE}" height="${FARM_HOEHE}" role="img" aria-label="Pixel-Art-Nachthof: magenta Scheune mit Schornstein, Silo, Teich mit Enten, Kühe, Schafe, Hühner, Kater auf dem Zaun, Traktor auf dem Weg, Laternen, Lichterketten, Nebel und zwei brachliegende Felder"></canvas>
          <div class="farm-hot-layer">${hotHtml()}</div>
        </div>
        ${orteHtml()}
      </div>
      <aside class="farm-side" aria-label="Harvest und Challenge-Details">
        ${harvestHtml()}
        <section class="panel farm-detail" id="farmDetail" aria-live="polite">${detailHtml()}</section>
      </aside>
    </div>
    <section class="panel farm-fakten" id="farmFaktenPanel" aria-label="Konten in der Kopie">
      ${faktenHtml(H)}
    </section>`;
  bindeAnsicht(view);
  starteFarmSzene(view.querySelector('.farmCanvas'));
  if (fokusNachher) {
    const ziel = view.querySelector(fokusNachher);
    if (ziel) ziel.focus({ preventScroll: true });
  }
}

export function deaktiviereFarm() {
  stoppeFarmSzene();
}
