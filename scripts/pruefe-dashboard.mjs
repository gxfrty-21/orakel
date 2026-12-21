#!/usr/bin/env node
/**
 * Browser-Check für das Dashboard.
 *
 * Der Lauf legt eine isolierte SQLite-Testdatenbank im System-Temp-Verzeichnis
 * an, startet damit den Orakel-Server nur auf 127.0.0.1, öffnet die Übersicht
 * in Chromium (Playwright), prüft das Laden ohne JavaScript-Fehler, speichert
 * einen Screenshot und vergleicht die sichtbaren Zahlen mit den Werten, die
 * direkt aus der Test-SQLite gelesen werden. Weder `daten/`, `orakel.db` noch
 * `seed/` werden benutzt.
 *
 * Aufruf:
 *   node scripts/pruefe-dashboard.mjs [--screenshot PFAD] [--ergebnis PFAD]
 */

import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createServer as netServer } from 'node:net';
import { tmpdir } from 'node:os';
import { delimiter, dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const opts = {
  screenshot: resolve(ROOT, 'artifacts', 'dashboard-check', 'dashboard.png'),
  ergebnis: null,
};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  const arg = argv[i];
  if (arg === '--screenshot' || arg === '--ergebnis') {
    const wert = argv[++i];
    if (!wert) {
      console.error(`Wert fehlt für ${arg}`);
      process.exit(2);
    }
    if (arg === '--screenshot') opts.screenshot = resolve(wert);
    else opts.ergebnis = resolve(wert);
  } else if (arg === '--hilfe' || arg === '-h') {
    console.log('Aufruf: node scripts/pruefe-dashboard.mjs [--screenshot PFAD] [--ergebnis PFAD]');
    process.exit(0);
  } else {
    console.error(`Unbekannte Option: ${arg}`);
    process.exit(2);
  }
}

let pruefungen = 0;
function pruefe(bedingung, meldung) {
  pruefungen += 1;
  if (!bedingung) throw new Error(meldung);
}

function zahlAus(text) {
  const roh = String(text ?? '')
    .replace(/[’'\s]/g, '')
    .replace(/USD/gi, '')
    .replace(/%/g, '')
    .replace(/^\+/, '');
  if (!/^-?\d+(?:\.\d+)?$/.test(roh)) return null;
  const wert = Number(roh);
  return Number.isFinite(wert) ? wert : null;
}

function extrahiereZahl(text, muster) {
  const treffer = String(text ?? '').match(muster);
  return treffer ? zahlAus(treffer[1]) : null;
}

function pruefeGleich(ist, soll, name, toleranz = 0.005) {
  pruefungen += 1;
  if (soll === null || soll === undefined) {
    if (ist !== null) {
      throw new Error(`${name}: Anzeige «${ist}» statt «–» (SQLite ohne Grundlage)`);
    }
    return;
  }
  if (ist === null || !Number.isFinite(ist) || Math.abs(ist - Number(soll)) > toleranz) {
    throw new Error(`${name}: Anzeige «${ist}» weicht von SQLite «${soll}» ab`);
  }
}

function erwarteFehler(funktion, teil) {
  try {
    funktion();
  } catch (fehler) {
    const text = fehler instanceof Error ? fehler.message : String(fehler);
    if (text.includes(teil)) return;
    throw new Error(`Negativprobe: falscher Fehler «${text}», erwartet «${teil}»`);
  }
  throw new Error(`Negativprobe: erwarteter Fehler «${teil}» blieb aus`);
}

function anzeigePfad(pfad) {
  const rel = relative(ROOT, resolve(pfad));
  return rel && !rel.startsWith('..') ? rel : resolve(pfad);
}

const SEED_SKRIPT = `
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from orakel.kern.db import Facts

db = Facts(Path(sys.argv[1]))
now = datetime.now(timezone.utc).replace(microsecond=0)

def iso(dt):
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()

def konto(zeit, equity, cash):
    with db.conn() as c:
        c.execute(
            "INSERT INTO konto(zeit,equity,cash,positionen,hoechststand) VALUES (?,?,?,?,?)",
            (iso(zeit), equity, cash, 2, 104000.0),
        )

def kerze(symbol, zeitrahmen, zeit, close):
    with db.conn() as c:
        c.execute(
            "INSERT INTO kerzen(symbol,zeitrahmen,ts,open,high,low,close,volume)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (symbol, zeitrahmen, iso(zeit), close, close, close, close, 1.0),
        )

konto(now - timedelta(days=40), 95000.0, 30000.0)
konto(now - timedelta(days=10), 100000.0, 26000.0)
konto(now - timedelta(days=2), 102000.0, 24000.0)
konto(now, 103000.0, 23000.0)
# Gleicher Stand kurz in der Zukunft: haelt den Heute-Vergleich auch bei
# einem Mitternachtswechsel zwischen Seed und Abfrage stabil.
konto(now + timedelta(minutes=30), 103000.0, 23000.0)

db.position_setzen("AAPL", 10.0, 100.0, 90.0, "ema_cross",
                   iso(now - timedelta(days=2)))
db.position_setzen("MSFT", 5.0, 200.0, 180.0, "trend_regime",
                   iso(now - timedelta(days=1)))
kerze("AAPL", "M15", now - timedelta(hours=2), 105.0)
kerze("AAPL", "M15", now - timedelta(minutes=15), 110.0)
kerze("AAPL", "M5", now, 999.0)
kerze("MSFT", "M15", now - timedelta(hours=1), 205.0)
kerze("MSFT", "M15", now - timedelta(minutes=15), 190.0)
kerze("MSFT", "M5", now, 777.0)

vid = db.validierung_speichern(
    "AAPL", "ema_cross", "ema_cross|fast=10,slow=50", {"fast": 10, "slow": 50},
    "bestanden", "Browser-Check",
    {"schluessel": "ema_cross|fast=10,slow=50",
     "out_of_sample": {"profit_factor": 1.42}, "gruende": []},
    lauf="dashboard-check",
)
db.validierung_speichern(
    "MSFT", "trend_regime", "trend_regime|lookback=20", {"lookback": 20},
    "bestanden", "Browser-Check",
    {"schluessel": "trend_regime|lookback=20",
     "out_of_sample": {"profit_factor": 1.18}, "gruende": []},
    lauf="dashboard-check",
)
db.validierung_speichern(
    "NVDA", "ema_cross", "ema_cross|fast=20,slow=100", {"fast": 20, "slow": 100},
    "abgelehnt", "Browser-Check",
    {"schluessel": "ema_cross|fast=20,slow=100",
     "out_of_sample": {}, "gruende": ["Zu wenig Trades"]},
    lauf="dashboard-check",
)
db.auswahl_setzen("AAPL", "ema_cross|fast=10,slow=50", vid)
db.zustand_setzen("letzter_lauf_id", "dashboard-check")
db.zustand_setzen("paper_konto", {"cash": 23000.0, "hoechststand": 103000.0})
db.zustand_setzen("paper_letzter_tick", iso(now))
print("OK")
`;

const ERWARTUNG_SKRIPT = `
import json
import sqlite3
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

pfad = Path(sys.argv[1])
with open(sys.argv[2], "rb") as konfig_datei:
    konfig = tomllib.load(konfig_datei)
takt_sekunden = int((konfig.get("paper") or {}).get("takt_sekunden", 60) or 60)
verbindung = sqlite3.connect(str(pfad))
verbindung.row_factory = sqlite3.Row
verbindung.execute("PRAGMA query_only=ON")

def zeilen(sql, parameter=()):
    return [dict(z) for z in verbindung.execute(sql, parameter)]

def zeit(text):
    d = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

now = datetime.now(timezone.utc)
kontoverlauf = sorted(
    ((zeit(z["zeit"]), float(z["equity"])) for z in
     zeilen("SELECT zeit, equity FROM konto ORDER BY zeit, id")),
    key=lambda p: p[0],
)
letztes = zeilen("SELECT equity, cash, hoechststand FROM konto ORDER BY id DESC LIMIT 1")
equity = float(letztes[0]["equity"]) if letztes else None
cash = float(letztes[0]["cash"]) if letztes else None

ab30 = now - timedelta(days=30)
lokal = now.astimezone(ZoneInfo("Europe/Zurich"))
tagesbeginn = lokal.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
fenster = [p for p in kontoverlauf if p[0] >= ab30]
davor = [p for p in kontoverlauf if p[0] < ab30]
referenz30 = davor[-1][1] if davor else None

def gewinn_fenster(ab):
    seit = [p for p in fenster if p[0] >= ab]
    if equity is None or not seit:
        return {"betrag": None, "pct": None}
    vorher = [p for p in fenster if p[0] < ab]
    referenz = vorher[-1][1] if vorher else referenz30
    if referenz is None:
        return {"betrag": None, "pct": None}
    betrag = equity - referenz
    return {
        "betrag": round(betrag, 2),
        "pct": round(betrag / referenz * 100, 2) if referenz else None,
    }

gewinn = {
    "heute": gewinn_fenster(tagesbeginn),
    "7t": gewinn_fenster(now - timedelta(days=7)),
    "1m": gewinn_fenster(ab30),
}

positionen = []
for p in zeilen(
    "SELECT symbol, menge, einstieg, stop, strategie, eroeffnet"
    " FROM positionen ORDER BY symbol"
):
    kurs_zeile = zeilen(
        "SELECT close FROM kerzen WHERE symbol=? AND zeitrahmen='M15'"
        " ORDER BY ts DESC LIMIT 1",
        (p["symbol"],),
    )
    kurs = float(kurs_zeile[0]["close"]) if kurs_zeile else None
    einstieg = float(p["einstieg"])
    menge = float(p["menge"])
    ergebnis = round((kurs - einstieg) * menge, 2) if kurs is not None else None
    pct = round((kurs / einstieg - 1) * 100, 2) if kurs is not None and einstieg else None
    positionen.append({
        "symbol": p["symbol"],
        "strategie": p["strategie"],
        "menge": menge,
        "einstieg": einstieg,
        "kurs": kurs,
        "stop": float(p["stop"]),
        "ergebnis": ergebnis,
        "ergebnis_pct": pct,
    })

offen = [p["ergebnis"] for p in positionen if p["ergebnis"] is not None]
zustand = {
    z["schluessel"]: json.loads(z["wert"])
    for z in zeilen("SELECT schluessel, wert FROM zustand")
}
lauf = zustand.get("letzter_lauf_id")
if lauf:
    urteile = [z["urteil"] for z in zeilen(
        "SELECT urteil FROM validierungen WHERE lauf=?", (lauf,))]
else:
    urteile = [z["urteil"] for z in zeilen(
        "SELECT urteil FROM validierungen WHERE id IN"
        " (SELECT MAX(id) FROM validierungen GROUP BY symbol, schluessel)")]
auswahl = []
for a in zeilen(
    "SELECT a.symbol, a.schluessel, v.bericht FROM auswahl a"
    " LEFT JOIN validierungen v ON v.id = a.validierung_id ORDER BY a.symbol"
):
    bericht = json.loads(a["bericht"]) if a["bericht"] else {}
    auswahl.append({
        "symbol": a["symbol"],
        "schluessel": a["schluessel"],
        "profit_factor": (bericht.get("out_of_sample") or {}).get("profit_factor"),
    })
stopp = zustand.get("risiko_stopp")
if stopp:
    risiko = {
        "status": "gestoppt",
        "drawdown_pct": round(float(stopp.get("drawdown_pct", 0.0)), 2),
    }
else:
    drawdown = 0.0
    if letztes:
        hoechst = float(letztes[0]["hoechststand"]) or equity
        if hoechst:
            drawdown = round(max(0.0, (hoechst - equity) / hoechst * 100), 2)
    risiko = {"status": "aktiv", "drawdown_pct": drawdown}
bot_tick = zustand.get("paper_letzter_tick")
if stopp:
    bot = "gestoppt"
elif bot_tick is None:
    bot = "nie"
else:
    alter = (now - zeit(bot_tick)).total_seconds()
    bot = "laeuft" if alter <= max(3 * takt_sekunden, 180) else "steht"

print(json.dumps({
    "konto": {"equity": equity, "cash": cash},
    "risiko": risiko,
    "gewinn": gewinn,
    "positionen": positionen,
    "positionen_ergebnis": round(sum(offen), 2) if offen else None,
    "validierung": {
        "bestanden": sum(1 for u in urteile if u == "bestanden"),
        "gesamt": len(urteile),
    },
    "auswahl": auswahl,
    "bot": bot,
}, ensure_ascii=False))
`;

const SERVER_SKRIPT = `
import sys
import uvicorn
from orakel.web import create_app

app = create_app(sys.argv[1], host="127.0.0.1", hintergrund=False)
uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[2]), log_level="warning")
`;

function umgebung(zusatz = {}) {
  return {
    ...process.env,
    PYTHONUTF8: '1',
    PYTHONIOENCODING: 'utf-8',
    PYTHONPATH: [ROOT, process.env.PYTHONPATH].filter(Boolean).join(delimiter),
    ...zusatz,
  };
}

function findePython() {
  const kandidaten = [];
  if (process.env.ORAKEL_PYTHON) kandidaten.push(process.env.ORAKEL_PYTHON);
  const venv = process.platform === 'win32'
    ? join(ROOT, '.venv', 'Scripts', 'python.exe')
    : join(ROOT, '.venv', 'bin', 'python');
  if (existsSync(venv)) kandidaten.push(venv);
  kandidaten.push('python', 'python3');
  for (const kandidat of kandidaten) {
    if ((kandidat.includes('/') || kandidat.includes('\\')) && !existsSync(kandidat)) continue;
    const lauf = spawnSync(kandidat, ['--version'], { encoding: 'utf8' });
    if (!lauf.error && lauf.status === 0) return kandidat;
  }
  throw new Error('Python nicht gefunden; .venv anlegen oder ORAKEL_PYTHON setzen.');
}

function rufePython(python, skript, args = []) {
  const lauf = spawnSync(python, ['-', ...args], {
    cwd: ROOT,
    input: skript,
    encoding: 'utf8',
    env: umgebung(),
    maxBuffer: 10 * 1024 * 1024,
  });
  if (lauf.error) throw new Error(`Python konnte nicht gestartet werden: ${lauf.error.message}`);
  if (lauf.status !== 0) {
    throw new Error(
      `Python-Helfer fehlgeschlagen (Exit ${lauf.status}): `
      + `${(lauf.stderr || lauf.stdout || '').trim()}`,
    );
  }
  return lauf.stdout.trim();
}

function freierPort() {
  return new Promise((erfuellt, abgelehnt) => {
    const server = netServer();
    server.unref();
    server.on('error', abgelehnt);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => erfuellt(port));
    });
  });
}

async function warteAufServer(url, server, logStand) {
  const ende = Date.now() + 30000;
  while (Date.now() < ende) {
    if (logStand.fehler) {
      throw new Error(`Serverstart fehlgeschlagen: ${logStand.fehler.message}`);
    }
    if (server.exitCode !== null) {
      throw new Error(`Server beendete sich mit Code ${server.exitCode}:\n${logStand.text}`);
    }
    try {
      const antwort = await fetch(`${url}/api/health`, { signal: AbortSignal.timeout(1500) });
      if (antwort.ok) return;
    } catch {
      // Der Server startet noch.
    }
    await new Promise(erfuellt => setTimeout(erfuellt, 150));
  }
  throw new Error(`Server nicht bereit:\n${logStand.text}`);
}

async function beendeServer(server) {
  if (!server || server.exitCode !== null || server.signalCode !== null) return;
  server.kill();
  await Promise.race([
    new Promise(erfuellt => server.once('exit', erfuellt)),
    new Promise(erfuellt => setTimeout(erfuellt, 5000)),
  ]);
  if (server.exitCode === null && server.signalCode === null) {
    try { server.kill('SIGKILL'); } catch { /* Prozess ist bereits weg. */ }
  }
}

async function leseDom(page) {
  return page.evaluate(() => {
    const txt = sel => (document.querySelector(sel)?.textContent || '')
      .replace(/\s+/g, ' ').trim();
    const kacheln = [...document.querySelectorAll('#cockpit .cpKachel')];
    const kontoKachel = kacheln[1];
    const posKachel = kacheln[3];
    const gewinnWert = document.querySelector('.cpGewinn .v');
    const gewinnBetrag = gewinnWert
      ? [...gewinnWert.childNodes]
        .filter(knoten => knoten.nodeType === Node.TEXT_NODE)
        .map(knoten => knoten.textContent).join('').trim()
      : '';
    const gewinnPct = gewinnWert?.querySelector('small')?.textContent?.trim() || '';
    const zeilen = [...document.querySelectorAll('#cpPos tbody tr')].map(tr => {
      const zellen = [...tr.querySelectorAll('td')];
      const ergebnisZelle = zellen[5];
      return {
        symbol: zellen[0]?.querySelector('b')?.textContent?.trim() || '',
        strategie: zellen[0]?.querySelector('small')?.textContent?.trim() || '',
        menge: (zellen[1]?.textContent || '').trim(),
        einstieg: (zellen[2]?.textContent || '').trim(),
        kurs: (zellen[3]?.textContent || '').trim(),
        stop: (zellen[4]?.textContent || '').trim(),
        ergebnis: ergebnisZelle
          ? [...ergebnisZelle.childNodes]
            .filter(knoten => knoten.nodeType === Node.TEXT_NODE)
            .map(knoten => knoten.textContent).join('').trim()
          : '',
        ergebnisPct: ergebnisZelle?.querySelector('small')?.textContent?.trim() || '',
      };
    });
    const kpis = [...document.querySelectorAll('#ovKpis .kpi')].map(el => ({
      label: (el.querySelector('.l')?.textContent || '').trim(),
      wert: (el.querySelector('.v')?.textContent || '').trim(),
      notiz: (el.querySelector('.n')?.textContent || '').replace(/\s+/g, ' ').trim(),
    }));
    const overview = document.querySelector('#v-overview');
    const sichtbar = Boolean(overview) && !overview.hidden
      && getComputedStyle(overview).display !== 'none'
      && getComputedStyle(overview).visibility !== 'hidden'
      && overview.getBoundingClientRect().height > 0;
    const posPanel = document.querySelector('#cpPosPanel');
    return {
      titel: document.title,
      ueberschrift: txt('#v-overview h1'),
      sichtbar,
      bot: {
        zustand: (document.querySelector('.cpBot .v')?.textContent || '')
          .replace(/\s+/g, ' ').trim(),
        text: txt('.cpBot .n'),
      },
      konto: {
        wert: kontoKachel
          ? (kontoKachel.querySelector('.v')?.textContent || '').trim()
          : '',
        notiz: kontoKachel
          ? (kontoKachel.querySelector('.n')?.textContent || '').replace(/\s+/g, ' ').trim()
          : '',
      },
      gewinn: {
        betrag: gewinnBetrag,
        pct: gewinnPct,
        aktiv: document.querySelector('.cpGewinn .tab.on')?.dataset.cpz || '',
      },
      positionen: {
        anzahlText: posKachel ? (posKachel.querySelector('.v')?.textContent || '').trim() : '',
        summeText: posKachel
          ? (posKachel.querySelector('.n')?.textContent || '').replace(/\s+/g, ' ').trim()
          : '',
        tag: txt('#cpPosTag'),
        panelSichtbar: Boolean(posPanel) && !posPanel.hidden
          && getComputedStyle(posPanel).display !== 'none',
        zeilen,
      },
      kpis,
      selTag: txt('#selTag'),
      selListe: txt('#selList'),
    };
  });
}

const BOT_LABEL = {
  laeuft: 'Läuft',
  steht: 'Steht',
  gestoppt: 'Gestoppt',
  nie: 'Noch nie gelaufen',
};

function pruefeKontostand(dom, soll) {
  pruefeGleich(zahlAus(dom.konto.wert), soll.konto.equity, 'Kontostand');
  const bargeld = extrahiereZahl(dom.konto.notiz, /Bargeld\s+USD\s+([^\s·]+)/i);
  pruefeGleich(bargeld, soll.konto.cash, 'Bargeld');
}

function pruefeGewinn(dom, soll, name) {
  pruefeGleich(zahlAus(dom.gewinn.betrag), soll.betrag, `Gewinn ${name} Betrag`);
  pruefeGleich(zahlAus(dom.gewinn.pct), soll.pct, `Gewinn ${name} Prozent`);
}

function pruefePositionen(dom, soll) {
  const anzahl = zahlAus(dom.positionen.anzahlText);
  pruefe(
    anzahl === soll.positionen.length,
    `Offene Positionen: Anzeige «${anzahl}» statt SQLite «${soll.positionen.length}»`,
  );
  if (soll.positionen.length) {
    const summe = extrahiereZahl(
      dom.positionen.summeText,
      /nicht realisiert\s+([+-]?[\d’'.,]+)/i,
    );
    pruefeGleich(summe, soll.positionen_ergebnis, 'Unrealisiertes Ergebnis');
    pruefe(
      dom.positionen.panelSichtbar,
      'Positionspanel ist trotz offener Positionen ausgeblendet',
    );
    const tag = extrahiereZahl(dom.positionen.tag, /^(\d+)\s+offen$/);
    pruefe(
      tag === soll.positionen.length,
      `Positionstag «${dom.positionen.tag}» passt nicht zu ${soll.positionen.length}`,
    );
  } else {
    pruefe(!dom.positionen.panelSichtbar, 'Positionspanel ist ohne offene Positionen sichtbar');
  }
  pruefe(
    dom.positionen.zeilen.length === soll.positionen.length,
    `Positionstabelle: ${dom.positionen.zeilen.length} Zeilen statt ${soll.positionen.length}`,
  );
  soll.positionen.forEach((p, i) => {
    const z = dom.positionen.zeilen[i] || {};
    pruefe(z.symbol === p.symbol, `Position ${i + 1}: Symbol «${z.symbol}» statt «${p.symbol}»`);
    pruefe(
      z.strategie === p.strategie,
      `Position ${p.symbol}: Strategie «${z.strategie}» statt «${p.strategie}»`,
    );
    pruefeGleich(zahlAus(z.menge), p.menge, `Position ${p.symbol} Menge`);
    pruefeGleich(zahlAus(z.einstieg), p.einstieg, `Position ${p.symbol} Einstieg`);
    pruefeGleich(zahlAus(z.kurs), p.kurs, `Position ${p.symbol} Kurs (letzter M15)`);
    pruefeGleich(zahlAus(z.stop), p.stop, `Position ${p.symbol} Stop`);
    pruefeGleich(zahlAus(z.ergebnis), p.ergebnis, `Position ${p.symbol} Ergebnis`);
    pruefeGleich(zahlAus(z.ergebnisPct), p.ergebnis_pct, `Position ${p.symbol} Ergebnis %`);
  });
}

function pruefeValidierung(dom, soll) {
  const kpi = dom.kpis.find(eintrag => eintrag.label === 'Validierung');
  pruefe(Boolean(kpi), 'KPI «Validierung» fehlt in der Übersicht');
  const treffer = (kpi?.wert || '').match(/^(\d+)\s*\/\s*(\d+)$/);
  pruefe(Boolean(treffer), `Validierungs-KPI unlesbar: «${kpi?.wert || ''}»`);
  const bestanden = treffer ? Number(treffer[1]) : null;
  const gesamt = treffer ? Number(treffer[2]) : null;
  if (treffer) {
    pruefeGleich(bestanden, soll.validierung.bestanden, 'Validierung bestanden');
    pruefeGleich(gesamt, soll.validierung.gesamt, 'Validierung gesamt');
  }
  const modus = dom.kpis.find(eintrag => eintrag.label === 'Modus');
  const kandidaten = extrahiereZahl(modus?.notiz || '', /(\d+)\s+Kandidaten geprüft/);
  pruefeGleich(kandidaten, soll.validierung.gesamt, 'Kandidatenzahl');
  const auswahlAnzahl = extrahiereZahl(dom.selTag, /^(\d+)\s+ausgewählt$/);
  pruefeGleich(auswahlAnzahl, soll.auswahl.length, 'Ausgewählte Strategien');
  for (const eintrag of soll.auswahl) {
    pruefe(
      dom.selListe.includes(`★ ${eintrag.symbol}`),
      `Auswahl «${eintrag.symbol}» fehlt in der Strategieliste`,
    );
    const pf = eintrag.profit_factor == null
      ? '–'
      : Number(eintrag.profit_factor).toLocaleString('de-CH', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
    pruefe(
      dom.selListe.includes(`PF ${pf}`),
      `Auswahl «${eintrag.symbol}»: PF ${pf} fehlt in «${dom.selListe}»`,
    );
  }
  return { bestanden, gesamt, auswahl: auswahlAnzahl };
}

function pruefeRisiko(dom, soll) {
  const kpi = dom.kpis.find(eintrag => eintrag.label === 'Risiko');
  pruefe(Boolean(kpi), 'KPI «Risiko» fehlt in der Übersicht');
  const erwartet = soll.status === 'gestoppt' ? 'GESTOPPT' : 'aktiv';
  pruefe(kpi?.wert === erwartet, `Risiko-Status «${kpi?.wert}» statt «${erwartet}»`);
  if (soll.status !== 'gestoppt') {
    const dd = extrahiereZahl(kpi?.notiz || '', /^Drawdown\s+([+-]?[\d’'.,]+)\s*%/i);
    pruefeGleich(dd, soll.drawdown_pct, 'Risiko Drawdown');
  }
}

function pruefeBot(dom, soll) {
  const erwartet = BOT_LABEL[soll.bot] || soll.bot;
  pruefe(
    dom.bot.zustand === erwartet,
    `Bot-Zustand «${dom.bot.zustand}» statt SQLite «${erwartet}»`,
  );
  if (soll.bot === 'laeuft') {
    pruefe(
      dom.bot.text.includes('Paper-Takt aktiv'),
      `Bot-Text nennt den laufenden Takt nicht: «${dom.bot.text}»`,
    );
  }
}

async function main() {
  const tempDir = mkdtempSync(join(tmpdir(), 'orakel-dashboard-'));
  const dbPfad = join(tempDir, 'orakel.db');
  const serverLog = { text: '', fehler: null };
  const seitenfehler = [];
  const lokaleFehler = [];
  const konsole = [];
  let server = null;
  let browser = null;
  let erwartet = null;
  let dom = null;
  let gemessen = null;
  let negativprobe = false;

  try {
    const python = findePython();
    rufePython(python, SEED_SKRIPT, [dbPfad]);
    erwartet = JSON.parse(rufePython(
      python,
      ERWARTUNG_SKRIPT,
      [dbPfad, join(ROOT, 'config.toml')],
    ));

    const port = await freierPort();
    const url = `http://127.0.0.1:${port}`;
    mkdirSync(join(tempDir, 'daten'), { recursive: true });
    mkdirSync(join(tempDir, 'vault'), { recursive: true });
    const serverEnv = umgebung({
      ORAKEL_DB_PFAD: dbPfad,
      ORAKEL_DATEN_ORDNER: join(tempDir, 'daten'),
      ORAKEL_VAULT_ORDNER: join(tempDir, 'vault'),
    });
    delete serverEnv.ORAKEL_AUTH_USER;
    delete serverEnv.ORAKEL_AUTH_PASS;
    delete serverEnv.ORAKEL_TAKT;
    delete serverEnv.SENTRY_DSN;
    server = spawn(
      python,
      ['-c', SERVER_SKRIPT, join(ROOT, 'config.toml'), String(port)],
      { cwd: ROOT, env: serverEnv, stdio: ['ignore', 'pipe', 'pipe'] },
    );
    const sammle = daten => {
      serverLog.text = (serverLog.text + daten.toString()).slice(-12000);
    };
    server.stdout.on('data', sammle);
    server.stderr.on('data', sammle);
    server.on('error', fehler => { serverLog.fehler = fehler; });
    await warteAufServer(url, server, serverLog);

    try {
      browser = await chromium.launch({ headless: true });
    } catch (fehler) {
      throw new Error(
        'Chromium konnte nicht starten; zuerst `npm ci --prefix scripts` und '
        + '`npm --prefix scripts exec playwright install chromium` ausfuehren: '
        + fehler.message,
      );
    }
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      locale: 'de-CH',
    });
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on('pageerror', fehler => seitenfehler.push(String(fehler)));
    page.on('console', nachricht => {
      if (nachricht.type() !== 'error') return;
      const text = nachricht.text();
      // Fehlgeschlagene externe Schriftarten sind kein JavaScript-Fehler;
      // lokale Ladefehler werden unten separat erfasst.
      if (!/^Failed to load resource:/i.test(text)) konsole.push(text);
    });
    page.on('requestfailed', anfrage => {
      const ziel = anfrage.url();
      if (ziel.startsWith(url)) {
        lokaleFehler.push(`${ziel}: ${anfrage.failure()?.errorText || 'fehlgeschlagen'}`);
      }
    });
    page.on('response', antwort => {
      const ziel = antwort.url();
      if (ziel.startsWith(url) && antwort.status() >= 400) {
        lokaleFehler.push(`${ziel}: HTTP ${antwort.status()}`);
      }
    });

    const antwort = await page.goto(`${url}/`, {
      waitUntil: 'domcontentloaded',
      timeout: 30000,
    });
    pruefe(
      Boolean(antwort) && antwort.status() === 200,
      `Dashboard / antwortete mit HTTP ${antwort?.status()}`,
    );
    try {
      await page.waitForFunction(() => {
        const kpis = document.querySelectorAll('#ovKpis .kpi');
        const kacheln = document.querySelectorAll('#cockpit .cpKachel');
        return kpis.length === 3 && kacheln.length === 4
          && Boolean(document.querySelector('#cpPosPanel'))
          && (document.querySelector('#selTag')?.textContent || '').trim().length > 0;
      }, null, { timeout: 15000 });
    } catch {
      const banner = await page.textContent('#banner').catch(() => '');
      throw new Error(
        `Dashboard lud nicht vollständig: ${(banner || '').trim() || 'KPI/Cockpit fehlen'}`,
      );
    }
    await page.evaluate(() => Promise.race([
      document.fonts.ready,
      new Promise(erfuellt => setTimeout(erfuellt, 2000)),
    ]));

    dom = await leseDom(page);
    pruefe(dom.titel === 'Übersicht · Orakel', `Seitentitel «${dom.titel}»`);
    pruefe(dom.ueberschrift === 'Übersicht', `Überschrift «${dom.ueberschrift}»`);
    pruefe(dom.sichtbar, 'Übersicht ist nicht sichtbar');
    pruefe(dom.kpis.length === 3, `${dom.kpis.length} statt 3 KPI-Kacheln`);
    pruefe(dom.gewinn.aktiv === 'heute', `Aktiver Zeitraum «${dom.gewinn.aktiv}» statt «heute»`);
    pruefeKontostand(dom, erwartet);
    pruefeGewinn(dom, erwartet.gewinn.heute, 'Heute');
    pruefePositionen(dom, erwartet);
    const validierungGemessen = pruefeValidierung(dom, erwartet);
    pruefeRisiko(dom, erwartet.risiko);
    pruefeBot(dom, erwartet);

    const gewinnGemessen = {
      heute: {
        betrag: zahlAus(dom.gewinn.betrag),
        pct: zahlAus(dom.gewinn.pct),
      },
    };
    for (const tab of ['7t', '1m', 'heute']) {
      await page.locator(`[data-cpz="${tab}"]`).click();
      await page.waitForFunction(
        ziel => document.querySelector('.cpGewinn .tab.on')?.dataset.cpz === ziel
          && document.querySelector(`[data-cpz="${ziel}"]`)?.getAttribute('aria-pressed') === 'true',
        tab,
        { timeout: 5000 },
      );
      const aktuell = await leseDom(page);
      pruefe(aktuell.gewinn.aktiv === tab, `Zeitraum «${tab}» ist nicht aktiv`);
      const name = tab === 'heute' ? 'Heute' : tab === '7t' ? '7 Tage' : '1 Monat';
      pruefeGewinn(aktuell, erwartet.gewinn[tab], name);
      gewinnGemessen[tab] = {
        betrag: zahlAus(aktuell.gewinn.betrag),
        pct: zahlAus(aktuell.gewinn.pct),
      };
      if (tab === 'heute') dom = aktuell;
    }

    await page.waitForTimeout(100);
    pruefe(seitenfehler.length === 0, `JavaScript-Fehler: ${seitenfehler.join(' | ')}`);
    pruefe(lokaleFehler.length === 0, `Lokale Ladefehler: ${lokaleFehler.join(' | ')}`);
    pruefe(konsole.length === 0, `JavaScript-Konsolenfehler: ${konsole.join(' | ')}`);

    mkdirSync(dirname(opts.screenshot), { recursive: true });
    await page.screenshot({
      path: opts.screenshot,
      fullPage: true,
      animations: 'disabled',
    });
    pruefe(
      existsSync(opts.screenshot) && statSync(opts.screenshot).size > 0,
      `Screenshot ${opts.screenshot} fehlt oder ist leer`,
    );

    // Negativprobe am echten DOM: derselbe Leser und Vergleich muss den
    // verfälschten Kontostand gegen den SQLite-Wert ablehnen.
    await page.evaluate(() => {
      const ziel = document.querySelectorAll('#cockpit .cpKachel')[1]?.querySelector('.v');
      if (ziel) ziel.textContent = 'USD 999’999.99';
    });
    const domManipuliert = await leseDom(page);
    erwarteFehler(() => pruefeKontostand(domManipuliert, erwartet), 'Kontostand');
    negativprobe = true;

    gemessen = {
      konto: {
        equity: zahlAus(dom.konto.wert),
        cash: extrahiereZahl(dom.konto.notiz, /Bargeld\s+USD\s+([^\s·]+)/i),
      },
      gewinn: gewinnGemessen,
      positionen: dom.positionen.zeilen.length,
      validierung: {
        bestanden: validierungGemessen.bestanden,
        gesamt: validierungGemessen.gesamt,
      },
      auswahl: validierungGemessen.auswahl,
      bot: dom.bot.zustand,
    };
    const ergebnis = {
      schema: 'dashboard-check-result.v1',
      ok: true,
      screenshot: anzeigePfad(opts.screenshot),
      pruefungen,
      seitenfehler: seitenfehler.length,
      lokaleFehler: lokaleFehler.length,
      konsoleFehler: konsole.length,
      gewinnTabs: 3,
      positionen: erwartet.positionen.length,
      validierungBestanden: erwartet.validierung.bestanden,
      validierungGesamt: erwartet.validierung.gesamt,
      negativprobe,
      gemessen,
      sqlite: erwartet,
    };
    if (opts.ergebnis) {
      mkdirSync(dirname(opts.ergebnis), { recursive: true });
      writeFileSync(opts.ergebnis, `${JSON.stringify(ergebnis, null, 2)}\n`, 'utf8');
    }
    console.log(
      `Dashboard-Check OK: ${pruefungen} Prüfungen, 0 JS-Fehler, 0 lokale Ladefehler`,
    );
    const zahlText = (wert, stellen = 2) => Number(wert).toLocaleString('de-CH', {
      minimumFractionDigits: stellen,
      maximumFractionDigits: stellen,
    });
    console.log(
      `Angezeigt zu SQLite passend: Kontostand ${dom.konto.wert}, `
      + `Gewinn Heute ${dom.gewinn.betrag} (${dom.gewinn.pct}), `
      + `7 Tage ${zahlText(gewinnGemessen['7t'].betrag)} USD `
      + `(${zahlText(gewinnGemessen['7t'].pct)} %), `
      + `1 Monat ${zahlText(gewinnGemessen['1m'].betrag)} USD `
      + `(${zahlText(gewinnGemessen['1m'].pct)} %), `
      + `${dom.positionen.zeilen.length} offene Positionen, `
      + `Validierung ${validierungGemessen.bestanden} / ${validierungGemessen.gesamt}`,
    );
    console.log(`Screenshot: ${anzeigePfad(opts.screenshot)}`);
    console.log(`Negativprobe OK: verfälschter Kontostand wurde erkannt`);
  } catch (fehler) {
    const nachricht = fehler instanceof Error ? fehler.message : String(fehler);
    if (opts.ergebnis) {
      try {
        mkdirSync(dirname(opts.ergebnis), { recursive: true });
        writeFileSync(
          opts.ergebnis,
          `${JSON.stringify({
            schema: 'dashboard-check-result.v1',
            ok: false,
            fehler: nachricht,
            pruefungen,
            seitenfehler: seitenfehler.length,
            lokaleFehler: lokaleFehler.length,
            konsoleFehler: konsole.length,
          }, null, 2)}\n`,
          'utf8',
        );
      } catch {
        // Der ursprüngliche Fehler bleibt die wirksame Meldung.
      }
    }
    throw fehler;
  } finally {
    if (browser) {
      try { await browser.close(); } catch { /* Browser ist bereits beendet. */ }
    }
    await beendeServer(server);
    try {
      rmSync(tempDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    } catch (fehler) {
      console.error(`Warnung: Temp-Verzeichnis bleibt liegen: ${tempDir} (${fehler.message})`);
    }
  }
}

main().catch(fehler => {
  console.error(fehler instanceof Error ? fehler.message : String(fehler));
  process.exit(1);
});
