from __future__ import annotations

import argparse
import json
import math
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

from .config import RisikoGrenzen, load_config
from .kern.data import (
    ZEITRAHMEN,
    ZEITRAHMEN_MINUTEN,
    df_aus_bloecken,
    df_aus_db,
    pruefe_daten,
    synthetische_kerzen,
    zerlege_dateiname,
)
from .kern.datenimport import (
    ParallelerImport,
    frische_text,
    importiere_datei,
    internes_symbol,
    vorhandener_import,
)
from .kern.db import Facts, Kerzenkonflikte, jetzt
from .kern.judge import HoldoutProtokollFehler
from .paper_diagnose import FENSTER as DIAGNOSE_FENSTER, MIN_TRADES as DIAGNOSE_MIN_TRADES
from .paper_nachweis import ALPHA_STANDARD as NACHTWEIS_ALPHA
from .paper_nachweis import BETA_STANDARD as NACHTWEIS_BETA
from .paper_nachweis import MIN_TRADES as NACHTWEIS_MIN_TRADES
from .paper_nachweis import SCHEMA as NACHTWEIS_SCHEMA
from .kern.robustheit import STANDARD_LAEUFE, STANDARD_SEED
from .knowledge import Vault
from .monitoring import initialisiere_sentry


def _cfg(pfad: str):
    return load_config(pfad)


def _versatz(text: str) -> float:
    """Parst einen festen Broker-Versatz wie ``+03:00`` oder ``-05:00``."""
    treffer = re.fullmatch(r"([+-])(\d{2}):(\d{2})", text.strip())
    if not treffer:
        raise argparse.ArgumentTypeError(
            "Erwartet wird ein Versatz wie +03:00 oder -05:00."
        )
    stunden, minuten = int(treffer.group(2)), int(treffer.group(3))
    if minuten > 59 or stunden > 14 or (stunden == 14 and minuten):
        raise argparse.ArgumentTypeError(
            "Der Versatz muss zwischen -14:00 und +14:00 liegen."
        )
    wert = stunden + minuten / 60
    return -wert if treffer.group(1) == "-" else wert


def _schema_pruefen(konfig) -> int | None:
    """Prüft das Schema vor dem Lauf; bei altem Bestand Meldung und Exit 2.

    Gilt für jeden Befehl, der die Datenbank anfasst, nicht nur für ``serve``:
    Auch ``pruefen``, ``konferenz``, ``unternehmen`` und ``daten`` würden sonst
    mit einem ``no such column`` aus dem Traceback abbrechen.
    """
    from .kern.db import initialisiere
    from .kern.migrationen import AltesSchemaFehler, startmeldung

    try:
        # Schema und Migrationen vor dem Lauf prüfen: Ein alter Bestand endet so
        # als eigene Meldung statt als Traceback mitten im Ablauf.
        initialisiere(konfig.db_pfad)
    except AltesSchemaFehler as fehler:
        print(startmeldung(fehler, konfig.db_pfad), file=sys.stderr)
        return 2
    return None


def _pipeline_lauf(**kwargs) -> dict | None:
    """Führt die Pipeline aus und übersetzt einen DatenFehler in Exit-Code 1."""
    from .pipeline import DatenFehler, lauf

    try:
        return lauf(**kwargs)
    except DatenFehler as exc:
        print(f"FEHLER {exc}", file=sys.stderr)
        return None


def _importiere_csv(cfg, db: Facts, args: argparse.Namespace) -> int:
    """Importiert beliebig viele MT5-Dateien und prüft danach die ganze Reihe.

    Jede Datei darf ein Teilzeitraum sein (MT5 exportiert oft blockweise);
    doppelte Zeitstempel ersetzt die Datenbank. Geprüft wird die
    zusammengeführte Reihe, sonst würde jeder kleine Block als «zu wenig
    Kerzen» gelten. Für jedes bearbeitete Paar wird die Datenakte neu gebaut,
    damit das Daten-Gate nach dem Import nicht bis zum manuellen Aufruf sperrt.
    """
    from .datenakte import aktualisiere_datenakte_nach_import

    dateien = [Path(p) for p in args.csv]
    max_alter = getattr(args, "max_alter_stunden", None)
    if max_alter is not None and (not math.isfinite(max_alter) or max_alter <= 0):
        print("FEHLER --max-alter-stunden muss grösser als 0 sein.", file=sys.stderr)
        return 2
    frisch = bool(getattr(args, "frisch", False)) or max_alter is not None
    zeitzone = args.server_zeitzone or cfg["daten"].get("server_zeitzone") or None
    if args.server_versatz is not None and args.server_versatz_stunden is not None:
        print("FEHLER --server-versatz und --server-versatz-stunden schliessen sich aus — "
              "nur eine Versatzangabe.", file=sys.stderr)
        return 2
    versatz = args.server_versatz
    if versatz is None:
        versatz = args.server_versatz_stunden
    if versatz is None:
        versatz = cfg["daten"].get("server_versatz_stunden")
    if zeitzone and versatz is not None:
        print("FEHLER server_zeitzone und ein fester Broker-Versatz schliessen sich aus — "
              "entweder eine IANA-Zone oder --server-versatz/--server-versatz-stunden.",
              file=sys.stderr)
        return 2
    vorgabe = args.symbol[0].upper() if args.symbol else None
    if vorgabe and len(dateien) > 1:
        print("--symbol gilt nur bei einer Datei; sonst kommt das Symbol aus dem Dateinamen.",
              file=sys.stderr)
        return 2

    fehler = 0
    uebersprungen = 0
    geprueft: list[tuple[str, str]] = []
    for datei in dateien:
        try:
            symbol, zeitrahmen = zerlege_dateiname(datei)
        except ValueError as exc:
            print(f"FEHLER {datei.name}: {exc}", file=sys.stderr)
            db.ereignis("fehler", "Daten", f"{datei.name}: {exc}")
            return 2
        symbol = internes_symbol(vorgabe or symbol, cfg["daten"])
        zeitrahmen = args.zeitrahmen or zeitrahmen
        konflikte = Kerzenkonflikte()
        try:
            ergebnis = importiere_datei(
                db, datei, symbol, zeitrahmen,
                daten_cfg=cfg["daten"], zeitzone=zeitzone, versatz=versatz,
                max_alter_stunden=max_alter, frisch=frisch,
                konflikte=konflikte)
        except ParallelerImport as exc:
            # Zwei Prozesse dürfen dieselbe Datei gleichzeitig anliefern. Der
            # zweite verliert das Rennen um den eindeutigen Prüfsummen-Schlüssel;
            # seine Kerzen wurden mit der Transaktion zurückgerollt.
            try:
                ergebnis = vorhandener_import(
                    db, exc.sha256, symbol, zeitrahmen,
                    daten_cfg=cfg["daten"], zeitzone=zeitzone, versatz=versatz,
                    max_alter_stunden=max_alter, frisch=frisch)
            except (OSError, ValueError) as exc2:
                print(f"FEHLER {datei.name}: {exc2}", file=sys.stderr)
                db.ereignis("fehler", "Daten", f"{datei.name}: {exc2}")
                fehler += 1
                continue
            if ergebnis is None:
                print(f"FEHLER {datei.name}: doppelter Importeintrag konnte "
                      "nicht zugeordnet werden.", file=sys.stderr)
                db.ereignis("fehler", "Daten",
                            f"{datei.name}: doppelter Importeintrag")
                fehler += 1
                continue
        except (OSError, ValueError) as exc:
            print(f"FEHLER {datei.name}: {exc}", file=sys.stderr)
            db.ereignis("fehler", "Daten", f"{datei.name}: {exc}")
            fehler += 1
            continue
        if ergebnis.uebersprungen:
            print(f"{datei.name}: bereits importiert "
                  f"(SHA-256 {ergebnis.sha256[:12]}…), übersprungen.")
            if ergebnis.kennzahl:
                print(f"  Frische: {frische_text(ergebnis.kennzahl)}")
            uebersprungen += 1
            if (symbol, zeitrahmen) not in geprueft:
                geprueft.append((symbol, zeitrahmen))
            continue
        db.ereignis("info", "Daten",
                    f"{datei.name}: {ergebnis.kerzen} Kerzen für {symbol} "
                    f"{zeitrahmen} importiert")
        print(f"{datei.name}: {ergebnis.kerzen} Kerzen gelesen")
        if ergebnis.kennzahl:
            print(f"  Frische: {frische_text(ergebnis.kennzahl)} — "
                  f"{'frisch' if ergebnis.kennzahl['frisch'] else 'veraltet'}")
        if ergebnis.konflikte.anzahl:
            probe = ergebnis.konflikte.beispiele[0]
            print(f"  Warnung: abweichende Kerzen: {ergebnis.konflikte.anzahl} "
                  f"(z. B. {probe}); gespeicherte Werte werden ersetzt.")
            db.ereignis("warnung", "Daten",
                        f"{datei.name}: {ergebnis.konflikte.anzahl} abweichende "
                        "Kerzen ersetzt, "
                        f"z. B. {probe}")
        if (symbol, zeitrahmen) not in geprueft:
            geprueft.append((symbol, zeitrahmen))

    if not geprueft:
        if uebersprungen:
            print("Alle Dateien waren bereits importiert.")
            return 0
        print("Nichts importiert.", file=sys.stderr)
        return 1
    if versatz is not None:
        print(f"Serverzeit UTC{versatz:+g} h → UTC")
    elif zeitzone:
        print(f"Serverzeit {zeitzone} → UTC")
    db.zustand_setzen("datenquelle", "csv")

    for symbol, zeitrahmen in geprueft:
        df = df_aus_bloecken(db.kerzen_bloecke(symbol, zeitrahmen))
        q = pruefe_daten(df, symbol, cfg, timeframe=zeitrahmen)
        print(f"{'OK' if q.ok else 'FEHLER'} {symbol} {zeitrahmen}: {q.kerzen} Kerzen, "
              f"{q.von or '–'} bis {q.bis or '–'}")
        if len(q.jahre) > 1:
            print("  Abdeckung: " + ", ".join(
                f"{jahr}: {anzahl}" for jahr, anzahl in q.jahre.items()))
        for text in q.fehler:
            print("  Fehler: " + text)
        for text in q.warnungen:
            print("  Warnung: " + text)
            db.ereignis("warnung", "Daten", f"{symbol} {zeitrahmen}: {text}")
        if not q.ok:
            fehler += 1
        try:
            akte = aktualisiere_datenakte_nach_import(db, cfg, symbol, zeitrahmen)
        except (OSError, ValueError) as exc:
            print(f"  FEHLER Datenakte {symbol} {zeitrahmen}: {exc}", file=sys.stderr)
            db.ereignis("fehler", "Daten",
                        f"Datenakte {symbol} {zeitrahmen}: {exc}")
            fehler += 1
        else:
            if akte.get("status") == "frei":
                print(f"  Datenakte {symbol} {zeitrahmen}: frei")
            else:
                qualitaet = akte.get("qualitaet")
                fehler_liste = (qualitaet.get("fehler")
                                if isinstance(qualitaet, dict) else None)
                gruende = "; ".join(
                    str(eintrag) for eintrag in fehler_liste
                ) if isinstance(fehler_liste, list) else ""
                zusatz = f" ({gruende})" if gruende else ""
                print(f"  Datenakte {symbol} {zeitrahmen}: gesperrt{zusatz}")
        if zeitrahmen not in {"M15", cfg.richter_zeitrahmen}:
            print(f"  Hinweis: Paper liest M15, der Richter {cfg.richter_zeitrahmen}; "
                  f"{zeitrahmen} wird gespeichert, aber nicht bewertet.")
    return 1 if fehler else 0


def cmd_daten(args: argparse.Namespace) -> int:
    cfg = _cfg(args.config)
    if (code := _schema_pruefen(cfg)) is not None:
        return code
    db = Facts(cfg.db_pfad)
    cfg.daten_ordner.mkdir(parents=True, exist_ok=True)

    if args.csv:
        return _importiere_csv(cfg, db, args)

    zeitrahmen = args.zeitrahmen or "M15"
    for i, symbol in enumerate(args.symbol or ["EURUSD", "US500"]):
        df = synthetische_kerzen(symbol, kerzen=args.kerzen, seed=7 + i * 13,
                                 timeframe_minuten=ZEITRAHMEN_MINUTEN[zeitrahmen])
        n = db.kerzen_speichern_df(symbol, zeitrahmen, df)
        print(f"{n} synthetische Kerzen erzeugt: {symbol}")
    db.zustand_setzen("datenquelle", "synthetisch")
    db.ereignis("warnung", "Daten", "Synthetische Kerzen erzeugt — nur zum Testen der Abläufe")
    return 0


def _datenakte_paare(
    db: Facts, symbole: list[str] | None, zeitrahmen: str | None,
) -> list[tuple[str, str]]:
    """Wählt die Paare für ``datenakte`` aus dem Bestand oder der Anfrage.

    Ein explizites Paar aus Symbol und Zeitrahmen wird auch ohne Kerzen
    gewählt, damit eine gesperrte Leerakte entstehen kann. Filtert nur Symbol
    oder nur Zeitrahmen, wählen sie aus dem vorhandenen Kerzenbestand.
    """
    verfuegbar = [
        (str(zeile["symbol"]), str(zeile["zeitrahmen"]))
        for zeile in db.kerzen_uebersicht()
    ]
    if symbole and zeitrahmen:
        namen = [str(s).strip().upper() for s in symbole if str(s).strip()]
        return [(name, zeitrahmen.upper()) for name in dict.fromkeys(namen)]
    if symbole:
        namen = {str(s).strip().upper() for s in symbole if str(s).strip()}
        return [(symbol, tf) for symbol, tf in verfuegbar if symbol in namen]
    if zeitrahmen:
        return [(symbol, tf) for symbol, tf in verfuegbar if tf == zeitrahmen.upper()]
    return verfuegbar


def cmd_datenakte(args: argparse.Namespace) -> int:
    """Baut Datenakten je Symbol und Zeitrahmen und prüft das Daten-Gate."""
    from .datenakte import daten_gate

    cfg = _cfg(args.config)
    if (code := _schema_pruefen(cfg)) is not None:
        return code
    db = Facts(cfg.db_pfad)
    paare = _datenakte_paare(db, args.symbol, args.zeitrahmen)
    if not paare:
        print("Keine Kerzen für eine Datenakte gefunden.", file=sys.stderr)
        return 1
    ergebnisse: list[dict] = []
    for symbol, tf in paare:
        try:
            ergebnis = daten_gate(
                db, cfg, symbol, tf,
                aktualisiere=not args.nur_pruefen,
            )
        except ValueError as fehler:
            print(f"FEHLER {symbol} {tf}: {fehler}", file=sys.stderr)
            return 2
        ergebnisse.append(ergebnis)
        if not args.json:
            if ergebnis["frei"]:
                akte = ergebnis.get("akte") or {}
                print(
                    f"FREI {symbol} {tf}: {akte.get('kerzen', 0)} Kerzen, "
                    f"Hash {str(akte.get('daten_hash') or '')[:12]}…"
                )
            else:
                text = "; ".join(
                    str(grund["text"]) for grund in ergebnis["gruende"]
                )
                print(f"GESPERRT {symbol} {tf}: {text}")
    if args.json:
        print(json.dumps({
            "schema": "daten-gate-liste.v1",
            "ergebnisse": ergebnisse,
        }, ensure_ascii=False, indent=2))
    return 0 if all(ergebnis["frei"] for ergebnis in ergebnisse) else 1


def cmd_transport_bootstrap(args: argparse.Namespace) -> int:
    """Setzt den Bootstrap-Marker nach dem kontrollierten CLI-Import."""
    from . import transport

    cfg = _cfg(args.config)
    if (code := _schema_pruefen(cfg)) is not None:
        return code
    db = Facts(cfg.db_pfad)
    fehler = 0
    for symbol in args.symbol:
        try:
            marker = transport.bootstrap_freigeben(
                db, cfg, symbol, args.zeitrahmen, quelle="cli")
        except ValueError as exc:
            print(f"FEHLER {symbol} {args.zeitrahmen}: {exc}", file=sys.stderr)
            fehler += 1
            continue
        print(
            f"Bootstrap-Marker gesetzt: {marker['symbol']} {marker['zeitrahmen']}, "
            f"{marker['kerzen']} Kerzen von {marker['von']} bis {marker['bis']}",
        )
    return 1 if fehler else 0


def cmd_pruefen(args: argparse.Namespace) -> int:
    if (code := _schema_pruefen(_cfg(args.config))) is not None:
        return code
    bericht = _pipeline_lauf(cfg_pfad=args.config, modus=args.modus, quelle=args.quelle,
                             bericht_pfad=args.bericht,
                             mit_konferenz=not args.ohne_konferenz,
                             mit_spider=args.mit_spider,
                             frisch=bool(getattr(args, "frisch", False)),
                             max_alter_stunden=getattr(args, "max_alter_stunden", None))
    if bericht is None:
        return 1
    bestanden = sum(1 for v in bericht["validierungen"] if v["urteil"] == "bestanden")
    print(f"Modus: {bericht['modus']} · Datenquelle: {bericht['datenquelle']}")
    print(f"Geprüft: {len(bericht['validierungen'])} · bestanden: {bestanden} · "
          f"Auswahl: {len(bericht['auswahl'])} · Plan: {len(bericht['plan'])}")
    print(f"Bericht: {args.bericht} ({bericht['dauer_sekunden']} s)")
    if bestanden == 0:
        print("Keine Strategie hat den Richter bestanden — es wird nicht gehandelt.")
    return 0


def cmd_strategie_bericht(args: argparse.Namespace) -> int:
    from .strategiebericht import erstelle_bericht, schreibe_bericht
    from .evidenz import code_commit
    from .datenakte import daten_gate_grund, lade_freie_reihe

    cfg = _cfg(args.config)
    db = Facts(Path(args.db) if args.db else cfg.db_pfad)
    grenzen = RisikoGrenzen.aus_config(cfg)
    symbole = args.symbol or db.symbole()
    zeitrahmen = cfg.richter_zeitrahmen
    # Dieselbe Reihe, Jahresbasis und Mindestzahl wie im Richter, nicht fest M15.
    urteil_cfg = cfg.fuer_zeitrahmen(zeitrahmen)
    mindestens = cfg.min_kerzen_fuer(zeitrahmen)
    daten: dict[str, pd.DataFrame] = {}
    for symbol in symbole:
        df, gate = lade_freie_reihe(db, cfg, symbol, zeitrahmen)
        if df is None:
            grund = daten_gate_grund(gate)
            text = f"{symbol} {zeitrahmen}: Daten-Gate gesperrt — {grund}"
            print(f"FEHLER {text}", file=sys.stderr)
            db.ereignis("warnung", "Strategiebericht", text)
            continue
        if len(df) >= mindestens:
            daten[symbol] = df
    if not daten:
        print(f"Keine {zeitrahmen}-Kerzen mit mindestens {mindestens} Bars — "
              "Bericht nicht erstellt.")
        return 1

    quelle = args.quelle or (f"{args.db} (Datenbank)" if args.db else str(cfg.db_pfad))
    try:
        bericht = erstelle_bericht(daten, urteil_cfg, grenzen, quelle=quelle,
                                   commit=code_commit(), db=db, lauf=jetzt())
    except HoldoutProtokollFehler as exc:
        # H3: ohne Protokollzeile kein Bericht, der eine Öffnung verschweigt.
        db.ereignis("fehler", "Strategiebericht", str(exc))
        print(f"FEHLER Holdout-Protokoll nicht schreibbar: {exc}", file=sys.stderr)
        return 2
    json_pfad, md_pfad = schreibe_bericht(bericht, args.ausgabe)
    z = bericht["zusammenfassung"]
    print(f"Strategie-Bericht: {z['kandidaten']} Kandidaten · bestanden {z['bestanden']} · "
          f"abgelehnt {z['abgelehnt']} · ohne Daten {z['ohne_ausreichende_daten']}")
    print(f"Geschrieben: {json_pfad} und {md_pfad}")
    return 0


def _kennzahl_text(wert: float | None) -> str:
    return "–" if wert is None else f"{float(wert):.2f}"


def _anteil_text(wert: float | None) -> str:
    return "–" if wert is None else f"{float(wert) * 100:.1f} %"


def cmd_robustheit(args: argparse.Namespace) -> int:
    """Prüft einen festgelegten Kandidaten aus ``validierungen``.

    Der Kandidat wird nicht neu ausgewählt: Symbol, Strategie und Parameter
    stammen aus der gespeicherten Validierung. Der Test liest nur Kerzen und
    schreibt weder Urteil noch Auswahl zurück.
    """
    from .kern.robustheit import perturbationstest
    from .kern.strategies import strategien

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2

    db = Facts(db_pfad)
    zeile = db.validierung(int(args.kandidat))
    if zeile is None:
        print(f"FEHLER Kandidat {args.kandidat} nicht gefunden.", file=sys.stderr)
        return 2

    try:
        parameter = json.loads(zeile["parameter"])
    except (TypeError, ValueError):
        print(f"FEHLER Kandidat {args.kandidat}: Parameter sind kein gültiges JSON.",
              file=sys.stderr)
        return 2
    if not isinstance(parameter, dict):
        print(f"FEHLER Kandidat {args.kandidat}: Parameter müssen ein Objekt sein.",
              file=sys.stderr)
        return 2

    zeitrahmen = cfg.richter_zeitrahmen
    strategie = strategien(cfg, zeitrahmen=zeitrahmen).get(str(zeile["strategie"]))
    if strategie is None:
        print(f"FEHLER Kandidat {args.kandidat}: unbekannte Strategie "
              f"{zeile['strategie']!r}.", file=sys.stderr)
        return 2

    symbol = str(zeile["symbol"])
    from .datenakte import daten_gate_grund, lade_freie_reihe

    df, gate = lade_freie_reihe(db, cfg, symbol, zeitrahmen)
    if df is None:
        print(f"FEHLER {symbol} {zeitrahmen}: Daten-Gate gesperrt — "
              f"{daten_gate_grund(gate)}", file=sys.stderr)
        return 2
    mindestens = cfg.min_kerzen_fuer(zeitrahmen)
    if len(df) < mindestens:
        print(f"FEHLER {symbol} {zeitrahmen}: {len(df)} Kerzen, "
              f"mindestens {mindestens} erwartet.", file=sys.stderr)
        return 2

    urteil_cfg = cfg.fuer_zeitrahmen(zeitrahmen)
    try:
        ergebnis = perturbationstest(
            df, strategie, parameter, urteil_cfg,
            RisikoGrenzen.aus_config(urteil_cfg),
            laeufe=int(args.laeufe), seed=int(args.seed), symbol=symbol,
        )
    except (KeyError, TypeError, ValueError) as fehler:
        print(f"FEHLER Robustheitstest: {fehler}", file=sys.stderr)
        return 2

    parameter_text = ", ".join(f"{k}={v}" for k, v in sorted(parameter.items()))
    print(f"Kandidat {args.kandidat}: {symbol} · {strategie.name} · {parameter_text}")
    print(f"Urteil: {zeile['urteil']} · Zeitrahmen: {zeitrahmen} · "
          f"{ergebnis.laeufe} Läufe ({ergebnis.laeufe_mit_trades} mit Trades)")
    print(f"Basis: Drawdown {_kennzahl_text(ergebnis.basis_drawdown_pct)} % · "
          f"Profit Factor {_kennzahl_text(ergebnis.basis_profit_factor)}")
    print(f"Drawdown: p50 {_kennzahl_text(ergebnis.drawdown_p50_pct)} % · "
          f"p95 {_kennzahl_text(ergebnis.drawdown_p95_pct)} % · "
          f"max {_kennzahl_text(ergebnis.drawdown_max_pct)} %")
    print(f"Profit Factor: p50 {_kennzahl_text(ergebnis.profit_factor_p50)} · "
          f"p05 {_kennzahl_text(ergebnis.profit_factor_p05)} · "
          f"über 1: {_anteil_text(ergebnis.profit_factor_ueber_1_anteil)}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .taktplan import lade_taktplan, takt_erlaubt
    from .web import create_app

    konfig = _cfg(args.config)
    # Vor dem Serverstart, damit ein alter Bestand nicht als Lifespan-Traceback
    # von uvicorn endet.
    if (code := _schema_pruefen(konfig)) is not None:
        return code

    takt_plan = lade_taktplan(konfig)
    takt = (bool(args.takt)
            or os.environ.get("ORAKEL_TAKT", "").strip().lower() in {
                "1", "true", "yes", "on",
            }
            or bool(takt_plan["vorhanden"]))
    _, plan = takt_erlaubt(konfig)
    if plan["zustand"] == "fehler":
        print(f"orakel: Taktplan ungültig ({plan['fehler']}); der Takt bleibt aus.",
              flush=True)
    elif plan["zustand"] == "geplant":
        print(f"orakel: Dauerbetriebstakt geplant ab {plan['aktiv_ab']} "
              f"({plan['zeitzone']}); vorher läuft kein Takt.", flush=True)
    app = create_app(args.config, takt=takt, host=args.host,
                     taktplan_erforderlich=bool(takt_plan["vorhanden"]))
    login = "aktiv" if os.environ.get("ORAKEL_AUTH_USER", "").strip() else "aus (nur Loopback)"
    print(f"orakel: Dashboard auf {args.host}:{args.port}, Login {login}", flush=True)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


def cmd_konferenz(args: argparse.Namespace) -> int:
    if (code := _schema_pruefen(_cfg(args.config))) is not None:
        return code
    bericht = _pipeline_lauf(
        cfg_pfad=args.config, modus="backtest", mit_konferenz=True,
        frisch=bool(getattr(args, "frisch", False)),
        max_alter_stunden=getattr(args, "max_alter_stunden", None))
    if bericht is None:
        return 1
    protokoll = bericht.get("konferenz") or {}
    print(protokoll.get("beschluss", "Keine Konferenz erzeugt"))
    for m in protokoll.get("massnahmen", []):
        print(f"- {m['beschreibung']} ({m['verantwortlich']})")
    return 0


def cmd_unternehmen(args: argparse.Namespace) -> int:
    from .company.runtime import CompanyRuntime
    from .company.store import CompanyStore

    cfg = _cfg(args.config)
    if (code := _schema_pruefen(cfg)) is not None:
        return code
    db = Facts(cfg.db_pfad)
    store = CompanyStore(db)
    store.sync_roster()
    if args.status:
        s = store.stats()
        print(f"Profile: {s['profile']}")
        print("Abteilungen: " + ", ".join(f"{k}:{v}" for k, v in s['abteilungen'].items()))
        print("Tasks: " + ", ".join(f"{k}:{v}" for k, v in sorted(s['tasks'].items())))
        print(f"Audit-Kette: {'ok' if s['audit_ok'] else 'defekt'}")
        return 0
    ergebnis = CompanyRuntime(cfg, db, store=store).run(max_tasks=args.max_tasks)
    print(f"Company-Lauf {ergebnis['tag']}: {ergebnis['profile']} Profile, "
          f"{ergebnis['tasks_erzeugt']} Tagesaufgaben, "
          f"{ergebnis['tasks_verarbeitet']} verarbeitet, "
          f"{ergebnis['dauer_sekunden']} s")
    print("Status: " + ", ".join(f"{k}:{v}" for k, v in sorted(ergebnis['states'].items())))
    print(f"Audit-Kette: {'ok' if ergebnis['audit_ok'] else 'defekt'} · "
          f"Paper-only: {'ja' if ergebnis['paper_only'] else 'NEIN'}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    cfg = _cfg(args.config)
    db = Facts(cfg.db_pfad)
    print(f"Datenbank: {cfg.db_pfad}")
    print(f"Symbole:   {', '.join(db.symbole()) or 'keine'}")
    print(f"Letzter Lauf: {db.zustand('letzter_lauf')}")
    stopp = db.zustand("risiko_stopp")
    print(f"Risikostatus: {'GESTOPPT — ' + stopp.get('grund', '') if stopp else 'aktiv'}")
    konf = db.letzte_konferenz()
    if konf:
        print(f"Letzte Konferenz: {konf['zeit']} — {konf['protokoll'].get('beschluss', '')}")
    vault = Vault(cfg.vault_ordner)
    print(f"Vault:     {sum(vault.zaehle().values())} Notizen in {cfg.vault_ordner}")
    return 0


def cmd_validierung(args: argparse.Namespace) -> int:
    """Rechnet den Prüfpass einer gespeicherten Validierung nach.

    Der Befehl liest nur: Er öffnet die Datenbank, holt die Kerzen im
    gespeicherten Zeitraum und vergleicht den Fingerabdruck. Urteil, Auswahl,
    Risiko und Paper-Sperre bleiben unberührt. Die Regeln stehen in
    ``docs/EVIDENZ-SCHEMA.md``.
    """
    from .evidenz import (
        PRUEFPASS_SCHEMA, EvidenzFehler, EvidenzLeser, code_commit,
        config_hash_fuer_lauf, kerzen_fingerabdruck,
    )

    try:
        cfg = _cfg(args.config)
    except (OSError, ValueError) as exc:
        # Eine fehlende oder kaputte Konfiguration ist ein Lesefehler, kein
        # Absturz: §5.2 des Schemas sagt für "nicht lesbar" Exitcode 2 zu.
        print(f"FEHLER Konfiguration nicht lesbar: {exc}", file=sys.stderr)
        return 2
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2

    try:
        with EvidenzLeser(db_pfad) as leser:
            zeile = leser.validierung(int(args.pruefen))
            if zeile is None:
                print(f"FEHLER Validierung {args.pruefen} nicht gefunden.",
                      file=sys.stderr)
                return 2

            verfuegbar = set(zeile.keys())
            felder = ("daten_fingerabdruck", "daten_von", "daten_bis", "kerzen",
                      "config_hash", "code_commit", "strategie_version")
            gespeichert = {
                feld: (zeile[feld] if feld in verfuegbar else "")
                for feld in felder
            }
            gespeichert["kerzen"] = int(gespeichert["kerzen"] or 0)
            symbol = str(zeile["symbol"] if "symbol" in verfuegbar else "")
            strategie = str(zeile["strategie"] if "strategie" in verfuegbar else "")
            try:
                bericht = json.loads(
                    (zeile["bericht"] if "bericht" in verfuegbar else "") or "{}"
                )
            except (TypeError, ValueError):
                bericht = {}
            zeitrahmen = str(bericht.get("zeitrahmen") or cfg.richter_zeitrahmen).upper()

            gruende: list[str] = []
            nachgerechnet: dict[str, Any] = {
                "daten_fingerabdruck": "", "daten_von": "", "daten_bis": "",
                "kerzen": 0,
            }
            if not gespeichert["daten_fingerabdruck"]:
                gruende.append(
                    "Prüfpass fehlt (Zeile aus der Zeit vor Migration 0015 "
                    "oder ohne Richter)."
                )
            else:
                zeilen = leser.kerzen_bereich(
                    symbol, zeitrahmen,
                    str(gespeichert["daten_von"] or ""),
                    str(gespeichert["daten_bis"] or ""),
                )
                nachgerechnet = kerzen_fingerabdruck(symbol, zeitrahmen, zeilen)
                if not zeilen:
                    gruende.append("Keine Kerzen im gespeicherten Zeitraum gefunden.")
                else:
                    if nachgerechnet["daten_fingerabdruck"] != gespeichert["daten_fingerabdruck"]:
                        gruende.append("Datenfingerabdruck weicht ab: Die Kerzen im Zeitraum wurden verändert.")
                    if int(nachgerechnet["kerzen"]) != int(gespeichert["kerzen"]):
                        gruende.append(
                            f"Kerzenzahl weicht ab: gespeichert {gespeichert['kerzen']}, "
                            f"nachgerechnet {nachgerechnet['kerzen']}."
                        )
                    if nachgerechnet["daten_von"] != str(gespeichert["daten_von"] or ""):
                        gruende.append("Erster Zeitstempel weicht ab.")
                    if nachgerechnet["daten_bis"] != str(gespeichert["daten_bis"] or ""):
                        gruende.append("Letzter Zeitstempel weicht ab.")
    except EvidenzFehler as exc:
        print(f"FEHLER {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        # Ein Zeitstempel, den weder SQLite noch der Fingerabdruck parst, ist
        # ein Lesefehler und kein Absturz: §5.2 sagt für "nicht lesbar"
        # Exitcode 2 zu.
        print(f"FEHLER Daten nicht lesbar: {exc}", file=sys.stderr)
        return 2

    hinweise: list[str] = []
    aktuell_config = config_hash_fuer_lauf(cfg)
    if gespeichert["config_hash"] and gespeichert["config_hash"] != aktuell_config:
        hinweise.append(
            "Konfiguration weicht ab; die Bewertung ist nur mit dem damaligen "
            "Stand vollständig reproduzierbar."
        )
    aktueller_commit = code_commit()
    if (gespeichert["code_commit"] and aktueller_commit
            and gespeichert["code_commit"] != aktueller_commit):
        hinweise.append(
            f"Code weicht ab: gespeichert {gespeichert['code_commit'][:12]}, "
            f"aktuell {aktueller_commit[:12]}."
        )

    bestanden = not gruende
    ergebnis = {
        "schema": PRUEFPASS_SCHEMA,
        "id": int(args.pruefen),
        "symbol": symbol,
        "strategie": strategie,
        "zeitrahmen": zeitrahmen,
        "bestanden": bestanden,
        "status": "bestanden" if bestanden else "nicht_bestanden",
        "gruende": gruende,
        "hinweise": hinweise,
        "gespeichert": gespeichert,
        "nachgerechnet": nachgerechnet,
        "aktueller_config_hash": aktuell_config,
        "aktueller_commit": aktueller_commit,
    }
    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0 if bestanden else 1

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    print(f"Prüfpass Validierung {args.pruefen}: {symbol} · {strategie} · {zeitrahmen}")
    print(f"Gespeichert: {gespeichert['kerzen']} Kerzen, "
          f"{gespeichert['daten_von'] or '—'} bis {gespeichert['daten_bis'] or '—'}")
    print(f"Nachgerechnet: {nachgerechnet['kerzen']} Kerzen, "
          f"{nachgerechnet['daten_von'] or '—'} bis {nachgerechnet['daten_bis'] or '—'}")
    print(f"Fingerabdruck: {gespeichert['daten_fingerabdruck'][:16] or '—'}"
          f" (nachgerechnet {nachgerechnet['daten_fingerabdruck'][:16] or '—'})")
    if bestanden:
        print("Ergebnis: bestanden — die Datenbasis ist unverändert.")
    else:
        print("Ergebnis: NICHT bestanden")
        for grund in gruende:
            print(f"- {grund}")
    for hinweis in hinweise:
        print(f"Hinweis: {hinweis}")
    if bestanden and not hinweise:
        print("Konfiguration und Commit stimmen ebenfalls überein.")
    return 0 if bestanden else 1


def cmd_hud_pnl(args: argparse.Namespace) -> int:
    """Zeigt die HUD-P&L-Aufteilung, ohne die Datenbank zu verändern."""
    from .company.learning import HudPnlFehler, validierungs_pnl

    cfg = _cfg(args.config)
    pfad = Path(args.db) if args.db else Path(cfg.db_pfad)
    try:
        daten = validierungs_pnl(pfad)
    except HudPnlFehler as exc:
        print(f"FEHLER {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(daten, ensure_ascii=False, indent=2))
        return 0

    hud = daten["hud"]
    if hud.get("status") == "abgeschlossen":
        print(f"HUD-P&L (letzter abgeschlossener Lauf: {hud['lauf']}): "
              f"{hud['trades']} Trades · {hud['netto_summe']:+.2f} USD")
    else:
        print(f"HUD-P&L (letzter abgeschlossener Lauf): keine Daten "
              f"({hud.get('status', 'unbekannt')})")
    gesamt = daten["gesamt"]
    print(f"Gesamt (alle Trades, nicht HUD): {gesamt['trades']} Trades · "
          f"{gesamt['netto_summe']:+.2f} USD")
    print(f"Validierungen: {daten['validierungen']} · mit Trades: {daten['mit_trades']} · "
          f"ohne Trades: {daten['ohne_trades']} · Läufe: {len(daten['laeufe'])}")
    print(f"HUD-Basis: {hud['validierungen']} Validierungen · "
          f"{hud['dedupliziert']} Duplikate entfernt · "
          f"{hud['nicht_im_hud']} Trades nicht in der HUD-Summe")
    print("Hinweis: Die HUD-P&L zeigt nur den letzten abgeschlossenen Lauf; "
          "Alt/doppelt/verwaist markierte Trades sind nicht automatisch enthalten.")

    gezeigt = [zeile for zeile in daten["zeilen"] if args.alle or zeile["im_hud"]]
    print()
    print(f"{'ID':>5}  {'Lauf':<25}  {'Symbol':<8}  {'Strategie':<16}  "
          f"{'Schluessel':<32}  {'Trades':>6}  {'Netto':>10}  Flaggen")
    for zeile in gezeigt:
        ident = "—" if zeile["id"] is None else str(zeile["id"])
        lauf = str(zeile["lauf"] or "—")[:25]
        symbol = str(zeile["symbol"] or "—")[:8]
        strategie = str(zeile["strategie"] or "—")[:16]
        schluessel = str(zeile["schluessel"] or "—")[:32]
        flaggen = ", ".join(str(flag).upper() for flag in zeile["flags"]) or "—"
        print(f"{ident:>5}  {lauf:<25}  {symbol:<8}  {strategie:<16}  "
              f"{schluessel:<32}  {zeile['trades']:>6}  "
              f"{float(zeile['netto_summe']):>10.2f}  {flaggen}")
    if not gezeigt:
        print("Keine HUD-Zeilen im letzten abgeschlossenen Lauf."
              if not args.alle else "Keine Validierungen gespeichert.")

    for flag in ("alt", "doppelt", "verwaist"):
        summe = daten["flaggen"][flag]
        if summe["zeilen"]:
            print(f"  {flag.upper()}: {summe['zeilen']} Zeilen · {summe['trades']} Trades · "
                  f"{summe['netto_summe']:+.2f} USD")
    if daten["doppelte_gruppen"]:
        gruppen = "; ".join(",".join(str(i) for i in gruppe["ids"])
                            for gruppe in daten["doppelte_gruppen"])
        print(f"  Doppelte Gruppen: {gruppen}")
    if daten["ohne_trades"]:
        ids = ", ".join(str(i) for i in daten["ohne_trades_ids"])
        print(f"  Ohne Trades (nicht in HUD): {daten['ohne_trades']} Validierungen"
              + (f" (IDs {ids})" if ids else ""))
    if daten["verwaist"]["trades"]:
        ids = ", ".join(str(i) for i in daten["verwaist"]["trade_ids"])
        print(f"  Verwaiste Trades: IDs {ids}")

    abgleich = daten["abgleich"]
    hud_abgleich = daten["hud_abgleich"]
    if hud["status"] == "abgeschlossen":
        print(f"HUD-Abgleich: {hud_abgleich['trades']} Trades · "
              f"{hud_abgleich['netto_summe']:+.2f} USD "
              f"-> {'OK' if hud_abgleich['stimmt'] else 'ABWEICHUNG'}")
    else:
        print(f"HUD-Abgleich: kein abgeschlossener Lauf ({hud['status']})")
    print(f"Gesamt-Abgleich: {abgleich['trades']} Trades · "
          f"{abgleich['netto_summe']:+.2f} USD "
          f"-> {'OK' if abgleich['stimmt'] else 'ABWEICHUNG'}")
    return 0


def cmd_spider(args: argparse.Namespace) -> int:
    from .spider import Spider

    cfg = _cfg(args.config)
    db = Facts(cfg.db_pfad)
    ergebnis = Spider(cfg, db, Vault(cfg.vault_ordner)).lauf()
    db.zustand_setzen("spider_letzter_lauf", ergebnis)
    print(f"Quellen: {ergebnis['quellen']} · gelesen: {ergebnis['gelesen']} · "
          f"neu: {ergebnis['neu']} · analysiert: {ergebnis.get('analysiert', 0)} · "
          f"Notizen: {ergebnis['notizen']}")
    for f in ergebnis.get("fehler") or []:
        print(f"  Fehler: {f}")
    for a in ergebnis.get("top") or []:
        print(f"  [{a['qualitaet']:.2f}] {a['quelle']}: {a['titel'][:90]}")
    return 0


def cmd_crawler(args: argparse.Namespace) -> int:
    """Spider-Crawler: starten, fortsetzen, Stand zeigen, Freigaben beantworten,
    Entschiedenes an die Abteilungen weiterleiten."""
    from .crawler.einstellungen import aus_config, max_laeufe_aus_config
    from .crawler.lauf import Crawler
    from .crawler.speicher import Speicher
    from .crawler.weiterleitung import weiterleiten

    cfg = _cfg(args.config)
    db = Facts(cfg.db_pfad)
    speicher = Speicher(db)

    def zeige(lauf_id: int) -> None:
        lauf = speicher.lauf(lauf_id)
        if lauf is None:
            print(f"Crawler-Lauf {lauf_id} gibt es nicht.")
            return
        zaehler = speicher.zaehler(lauf_id)
        print(f"Lauf {lauf_id} · Status: {lauf['status']} · gestartet: {lauf['gestartet_am']}"
              f" · beendet: {lauf['beendet_am'] or '—'}")
        print("  " + " · ".join(f"{name}: {wert}" for name, wert in sorted(zaehler.items())))
        regeln = Crawler.einstellungen_des_laufs(db, lauf_id).regeln
        print(f"  Routing: regel_version {regeln.regel_version} · kalibriert: "
              f"{'ja' if regeln.kalibriert else 'nein'}")

    def weiterleiten_und_melden(lauf_id: int) -> None:
        ergebnis = weiterleiten(db, lauf_id)
        if ergebnis["kennungen"]:
            print(f"Weitergeleitet: {ergebnis['seiten']} Seite(n) in "
                  f"{', '.join(ergebnis['kennungen'])}")
        else:
            print("Weitergeleitet: nichts Neues (nur übernommene oder freigegebene Seiten).")

    def melden(ereignis: dict) -> None:
        if args.ausfuehrlich and ereignis.get("art") == "seite":
            grund = f" ({ereignis['grund']})" if ereignis.get("grund") else ""
            print(f"  [{ereignis['status']}] {ereignis['url']}{grund}")

    if args.aktion == "freigaben":
        offen = speicher.freigaben(args.lauf)
        if not offen:
            print("Keine offenen Freigaben.")
            return 0
        for f in offen:
            print(f"#{f['id']} · Lauf {f['lauf_id']} · {f['gegenstand']} · p {f['konfidenz']:.3f}")
            print(f"    {f['frage']} {f['bezug']}")
            print(f"    Grund: {f['begruendung']}")
        print("Beantworten: python -m orakel crawler freigabe --id N --antwort ja|nein --von NAME")
        return 0
    if args.aktion == "freigabe":
        if args.id is None or args.antwort is None or not args.von:
            print("orakel: freigabe braucht --id, --antwort ja|nein und --von", file=sys.stderr)
            return 2
        try:
            zeile = speicher.freigabe_entscheiden(args.id, args.antwort == "ja", args.von,
                                                  args.notiz or "")
        except ValueError as fehler:
            print(f"orakel: {fehler}", file=sys.stderr)
            return 2
        print(f"Freigabe #{zeile['id']}: {zeile['status']} (von {zeile['entschieden_von']})")
        weiterleiten_und_melden(int(zeile["lauf_id"]))
        return 0
    if args.aktion == "weiterleiten":
        zeile = speicher.lauf(args.lauf) if args.lauf else speicher.letzter_lauf()
        if zeile is None:
            print("Noch kein Crawler-Lauf vorhanden.")
            return 1
        weiterleiten_und_melden(int(zeile["id"]))
        return 0
    if args.aktion == "stand":
        zeile = speicher.lauf(args.lauf) if args.lauf else speicher.letzter_lauf()
        if zeile is None:
            print("Noch kein Crawler-Lauf vorhanden.")
            return 1
        zeige(int(zeile["id"]))
        return 0
    try:
        if args.aktion == "fortsetzen":
            zeile = speicher.lauf(args.lauf) if args.lauf else speicher.letzter_lauf(nur_offen=True)
            if zeile is None:
                print("Kein offener Crawler-Lauf zum Fortsetzen.")
                return 1
            einst = Crawler.einstellungen_des_laufs(db, int(zeile["id"])).mit(
                max_laeufe=max_laeufe_aus_config(cfg.abschnitt("crawler")))
            ergebnis = Crawler(einst, db, ereignis=melden).fortsetzen(int(zeile["id"]))
        else:
            abschnitt = dict(cfg.abschnitt("crawler") or {})
            for name, wert in (("start_urls", args.start_url), ("max_seiten", args.max_seiten),
                               ("max_tiefe", args.max_tiefe)):
                if wert is not None:
                    abschnitt[name] = wert
            einst = aus_config(abschnitt)
            ergebnis = Crawler(einst, db, ereignis=melden).starten()
    except ValueError as fehler:
        print(f"orakel: {fehler}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Abgebrochen. Weiter mit: python -m orakel crawler fortsetzen")
        return 130
    zeige(ergebnis.lauf_id)
    weiterleiten_und_melden(ergebnis.lauf_id)
    return 0


def cmd_paper(args: argparse.Namespace) -> int:
    from .kern.paper import tick

    cfg = _cfg(args.config)
    db = Facts(cfg.db_pfad)
    ergebnis = tick(cfg, db)
    print(f"Paper-Takt: Equity {ergebnis['konto']['equity']:.2f} · "
          f"Bargeld {ergebnis['konto']['cash']:.2f} · Positionen {ergebnis['konto']['positionen']}")
    if ergebnis["gestoppt"]:
        print("Handelsstopp aktiv — neue Käufe blockiert.")
    for e in ergebnis["ereignisse"]:
        print(f"  {e}")
    return 0


def cmd_demo_handel(args: argparse.Namespace) -> int:
    """Demo-Takt auf dem verifizierten MT5-Demo-Konto plus Lernschleife."""
    from .demo_handel import demo_takt

    cfg = _cfg(args.config)
    if (code := _schema_pruefen(cfg)) is not None:
        return code
    db = Facts(cfg.db_pfad)
    ergebnis = demo_takt(cfg, db)
    lernen: dict | None = None
    lernen_fehler: str | None = None
    if not args.ohne_lernen:
        try:
            from .company.learning import aktualisiere as lernen_aktualisiere
            from .mt5_konto import hole_mt5_block

            lernen = lernen_aktualisiere(
                cfg.db_pfad, mt5_block=hole_mt5_block(cfg)
            )
        except Exception as exc:  # noqa: BLE001 - Fehler wird ausgegeben
            lernen_fehler = str(exc)
            print(f"FEHLER Selbstlernen: {exc}", file=sys.stderr)

    if args.json:
        print(json.dumps(
            {**ergebnis, "lernen": lernen, "lernen_fehler": lernen_fehler},
            ensure_ascii=True, indent=2,
        ))
    else:
        konto = ergebnis.get("konto") or {}
        print(
            f"Demo-Handel: Modus {ergebnis.get('handelsmodus')} · Konto "
            f"{konto.get('konto_id') or '–'} · {konto.get('server') or '–'} · "
            "Echtgeld gesperrt"
        )
        for eintrag in ergebnis.get("auswahl") or []:
            print(f"  {eintrag.get('symbol')}: {eintrag.get('status')}")
        for auftrag in ergebnis.get("auftraege") or []:
            art = "Kauf" if auftrag.get("aktion") == "kaufen" else "Verkauf"
            stand = "ok" if auftrag.get("ok") else "nicht ausgeführt"
            print(
                f"  Auftrag {art} {auftrag.get('symbol')} "
                f"{auftrag.get('volumen')} Lots: {stand} "
                f"(retcode {auftrag.get('retcode')})"
            )
        for grund in ergebnis.get("gruende") or []:
            print(f"  Grund: {grund}")
        if lernen is not None:
            stand = lernen.get("speicherstand") or {}
            print(
                f"  Selbstlernen: data_state={lernen.get('data_state')} · "
                f"{len(lernen.get('strategien') or [])} Strategie(n) mit Grundlage · "
                f"Gewichte aktuell: {bool(stand.get('aktuell'))}"
            )
    if not ergebnis.get("ok"):
        return 1
    return 2 if lernen_fehler else 0


def _diag_zahl(wert: float | None, stellen: int) -> str:
    return "-" if wert is None else f"{float(wert):.{stellen}f}"


def cmd_paper_diagnose(args: argparse.Namespace) -> int:
    """Gibt die read-only Paper-Diagnose aus; ändert keine Order oder Grenze."""
    from .paper_diagnose import diagnose

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2
    try:
        ergebnis = diagnose(
            db_pfad,
            fenster=int(args.fenster),
            min_trades=int(args.min_trades),
            zeitrahmen=cfg.richter_zeitrahmen,
        )
    except (OSError, ValueError) as fehler:
        print(f"FEHLER Paper-Diagnose: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        # ASCII-Escapes halten die JSON-Ausgabe auch in einer cp1252-Konsole
        # unversehrt; der Parser liest daraus wieder normales UTF-8.
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0

    # Die Tabellenausgabe enthält deutsche Begriffe aus den Begründungen.
    # Git Bash ist UTF-8, Pythons Windows-Standardausgabe oft cp1252; ohne
    # diese Umschaltung würden Umlaute als Ersatzzeichen erscheinen.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    print("Paper-Diagnose (read-only) - keine Orders, Stopps oder Positionen werden geaendert")
    parameter = ergebnis["parameter"]
    if parameter["backtest_zeitrahmen"] != parameter["paper_zeitrahmen"]:
        print(
            f"Hinweis: Richter-Zeitrahmen {parameter['backtest_zeitrahmen']} weicht "
            f"vom Paper-Zeitrahmen {parameter['paper_zeitrahmen']} ab; "
            "keine Backtest-Referenz."
        )
    zeilen = ergebnis["strategien"]
    if not zeilen:
        print("Keine geschlossenen Paper-Trades und keine Backtest-Referenz vorhanden.")
        return 0
    print(f"Fenster {ergebnis['parameter']['fenster']} Trades | "
          f"Mindeststichprobe {ergebnis['parameter']['min_trades']} | "
          "Kalibrierung: PSR/Bayes 5 %, CUSUM 95 %")
    print(f"{'Strategie':<16} {'Trades':>6} {'PSR':>7} {'CUSUM':>8} {'Bayes':>7} "
          f"{'PSR/CUSUM/Bayes-Schwelle':<30} Status")
    for zeile in zeilen:
        schwelle = zeile["schwellen"]
        schwelle_text = (
            f"{_diag_zahl(schwelle['psr'], 3)} / "
            f"{_diag_zahl(schwelle['cusum'], 2)} / "
            f"{_diag_zahl(schwelle['bayes'], 3)}"
        )
        print(f"{zeile['strategie']:<16} {zeile['paper_trades']:>6} "
              f"{_diag_zahl(zeile['psr'], 3):>7} {_diag_zahl(zeile['cusum'], 2):>8} "
              f"{_diag_zahl(zeile['bayes'], 3):>7} {schwelle_text:<30} {zeile['status']}")
        if zeile["grund"]:
            print(f"  {zeile['grund']}")
        for hinweis in zeile["hinweise"]:
            print(f"  {hinweis}")
    print("Hinweis: Die Diagnose ist beobachtend; sie loest keinen Risikostopp aus.")
    return 0


def _utf8_ausgabe() -> None:
    """Umlaute in der Konsole auch unter cp1252 lesbar halten."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def cmd_paper_nachweis(args: argparse.Namespace) -> int:
    """Registriert oder bewertet den vorab festgelegten SPRT-Nachweis."""
    from .paper_nachweis import bericht, registriere

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2
    db = Facts(db_pfad)

    if args.registrieren:
        if (not args.strategie or not args.symbol
                or args.mindest_effekt is None or args.sigma is None):
            print(
                "FEHLER --registrieren braucht --strategie, --symbol, "
                "--mindest-effekt und --sigma.",
                file=sys.stderr,
            )
            return 1
        try:
            eintrag = registriere(
                db, schluessel=args.strategie, symbol=args.symbol,
                mindest_effekt=float(args.mindest_effekt),
                sigma=float(args.sigma), min_trades=int(args.min_trades),
                alpha=float(args.alpha), beta=float(args.beta),
            )
        except (ValueError, sqlite3.Error) as fehler:
            print(f"FEHLER Registrierung: {fehler}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"schema": NACHTWEIS_SCHEMA,
                              "registriert": eintrag},
                             ensure_ascii=True, indent=2))
            return 0
        _utf8_ausgabe()
        print(f"Paper-Nachweis registriert: {eintrag['strategie']} / "
              f"{eintrag['symbol']}")
        print(f"  Grenzen A {eintrag['grenzen']['a']:.4f} / "
              f"B {eintrag['grenzen']['b']:.4f}; mindestens "
              f"{eintrag['min_trades']} Trades und sechs Monate ab dem "
              "ersten Paper-Trade.")
        return 0

    try:
        ergebnis = bericht(db)
    except (OSError, ValueError, sqlite3.Error) as fehler:
        print(f"FEHLER Paper-Nachweis: {fehler}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    print("Paper-Nachweis (SPRT) - Registrierung vor dem ersten Trade, "
          "keine Orderaenderung")
    zeilen = ergebnis["nachweise"]
    if not zeilen:
        print("Kein Paper-Nachweis registriert.")
        print("Registrieren: python -m orakel paper-nachweis --registrieren "
              "--strategie '<name|parameter>' --symbol SYMBOL "
              "--mindest-effekt 0.002 --sigma 0.01")
        return 0
    print(f"{'Strategie':<20} {'Symbol':<8} {'Trades':>6} {'LLR':>9} "
          f"{'A':>8} {'B':>8} {'Status':<8} Entscheidung")
    for zeile in zeilen:
        grenzen = zeile["grenzen"]
        a_text = "-" if grenzen is None else f"{grenzen['a']:.4f}"
        b_text = "-" if grenzen is None else f"{grenzen['b']:.4f}"
        print(f"{zeile['strategie'][:20]:<20} {zeile['symbol'][:8]:<8} "
              f"{zeile['trades']:>6} {_diag_zahl(zeile['llr'], 4):>9} "
              f"{a_text:>8} {b_text:>8} "
              f"{zeile['status']:<8} {zeile['entscheidung'] or '-'}")
        if zeile["begruendung"]:
            print(f"  {zeile['begruendung']}")
    print("Hinweis: stop beendet die Evidenzphase; Orders und Grenzen "
          "bleiben unveraendert.")
    return 0


def cmd_familie(args: argparse.Namespace) -> int:
    """Wertet die Familien aus den gespeicherten Validierungen aus."""
    from .familie import bericht

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2
    try:
        ergebnis = bericht(Facts(db_pfad))
    except (OSError, ValueError, sqlite3.Error) as fehler:
        print(f"FEHLER Familienregister: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    print("Familienregister - Auswertung aus gespeicherten Validierungen, "
          "keine Orderaenderung")
    print(f"Familien {z['familien']}: {z['validierungen']} Validierungen, "
          f"{z['bestanden']} bestanden, {z['abgelehnt']} abgelehnt, "
          f"{z['sonstige']} sonstige; ohne Pruefpass {z['ohne_pruefpass']}, "
          f"ohne Zeitrahmen {z['ohne_zeitrahmen']}")
    if not ergebnis["familien"]:
        print("Keine belegte Familie in der Datenbank.")
        return 0
    print(f"{'Symbol':<8} {'TF':<4} {'Daten von':<19} {'bis':<19} {'Kand.':>6} "
          f"{'Strat.':>6} {'OK':>4} {'Abw.':>5} {'Sonst.':>6} {'o.P.':>4} "
          f"{'Mix':<4} {'max PF':>7}")
    for familie in ergebnis["familien"]:
        pf = familie["hoechster_profit_factor"]
        print(f"{familie['symbol'][:8]:<8} {familie['zeitrahmen'][:4]:<4} "
              f"{familie['daten_von'][:19]:<19} {familie['daten_bis'][:19]:<19} "
              f"{familie['kandidaten']:>6} {familie['strategien']:>6} "
              f"{familie['bestanden']:>4} {familie['abgelehnt']:>5} "
              f"{familie['sonstige']:>6} {familie['ohne_parameter']:>4} "
              f"{'ja' if familie['gemischt'] else '-':<4} "
              f"{'-' if pf is None else f'{pf:.2f}':>7}")
    print("Hinweis: Eine Familie ist Symbol x Zeitrahmen x Datenzeitraum. Mix ja "
          "= mehrere Datenfingerabdruecke; dann bleibt max PF leer. Die "
          "Auswertung liest nur validierungen; Orders, Auswahl und Grenzen "
          "bleiben unveraendert.")
    return 0


def cmd_holdout(args: argparse.Namespace) -> int:
    """Zeigt Holdout-Öffnungen je Familie; rein lesend."""
    from .holdout_bericht import bericht

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2
    try:
        ergebnis = bericht(db_pfad)
    except (OSError, ValueError) as fehler:
        print(f"FEHLER Holdout-Bericht: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    print("Holdout-Bericht - nur lesend, keine Orderaenderung")
    print(f"Familien {z['familien']}: {z['oeffnungen']} Oeffnungen "
          f"({z['pipeline']} pipeline, {z['bericht']} bericht), "
          f"{z['kandidaten']} Kandidaten; ohne Familie "
          f"{z['ohne_familie_oeffnungen']}")
    print(f"Warnung ab {ergebnis['warnung_ab_oeffnungen']} Oeffnungen je "
          "Familie; die Schwelle blockiert nichts und korrigiert nichts.")
    if not ergebnis["familien"] and not ergebnis["ohne_familie"]:
        print("Keine Holdout-Oeffnung in der Datenbank.")
        return 0
    if ergebnis["familien"]:
        print(f"{'Symbol':<8} {'TF':<4} {'Daten von':<19} {'bis':<19} "
              f"{'Oeffn.':>6} {'Pipe':>4} {'Ber.':>4} {'Kand.':>5} "
              f"{'zuletzt':<19} {'Warnung':<7}")
        for familie in ergebnis["familien"]:
            print(f"{familie['symbol'][:8]:<8} "
                  f"{familie['zeitrahmen'][:4]:<4} "
                  f"{familie['daten_von'][:19]:<19} "
                  f"{familie['daten_bis'][:19]:<19} "
                  f"{familie['oeffnungen']:>6} "
                  f"{familie['pipeline']:>4} {familie['bericht']:>4} "
                  f"{familie['kandidaten']:>5} "
                  f"{familie['letzte_oeffnung'][:19]:<19} "
                  f"{'ja' if familie['warnung'] else '-':<7}")
    if ergebnis["ohne_familie"]:
        print("")
        print("Ohne belegte Familie (Fingerabdruck ohne vollstaendigen Pruefpass):")
        print(f"{'Symbol':<8} {'Fingerabdruck':<13} {'Oeffn.':>6} "
              f"{'Kand.':>5} {'zuletzt':<19} {'Warnung':<7} Grund")
        for eintrag in ergebnis["ohne_familie"]:
            basis = (eintrag["daten_fingerabdruecke"] or [""])[0]
            print(f"{eintrag['symbol'][:8]:<8} {basis[:13]:<13} "
                  f"{eintrag['oeffnungen']:>6} {eintrag['kandidaten']:>5} "
                  f"{eintrag['letzte_oeffnung'][:19]:<19} "
                  f"{'ja' if eintrag['warnung'] else '-':<7} "
                  f"{eintrag['grund']}")
    for eintrag in ergebnis["familien"] + ergebnis["ohne_familie"]:
        if not eintrag["warnung"]:
            continue
        zeitraum = (
            f"{eintrag['daten_von'][:19]}..{eintrag['daten_bis'][:19]}"
            if not eintrag.get("grund") else "Zeitraum unbekannt"
        )
        print(f"WARNUNG {eintrag['symbol']} {zeitraum}: "
              f"{eintrag['warnung_text']}")
    print("Hinweis: Je Oeffnung prueft das Protokoll genau einen Kandidaten. "
          "Kand. zaehlt verschiedene Strategie-Parameter-Kombinationen; "
          "wiederholte Oeffnungen desselben Kandidaten zeigt die Warnung. Die "
          "Datenbank wird mit mode=ro geoeffnet; der Bericht wendet keine "
          "Migration an und aendert keine Order, keine Auswahl und keine Grenze.")
    return 0


def cmd_familie_bestaetigung(args: argparse.Namespace) -> int:
    """Wertet die Familienbestätigung nach § 7 nur lesend aus."""
    from .familienbestaetigung import bericht

    try:
        ergebnis = bericht(args.entwicklung, args.holdout)
    except (OSError, ValueError) as fehler:
        print(f"FEHLER Familienbestaetigung: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    print("Familienbestaetigung OF-1/OF-2 (§ 7) - nur lesend, diese Auswertung "
          "oeffnet kein Holdout")
    print(
        f"Entwicklungsgewinner {z['entwicklungsgewinner']}: n={z['n']} geoeffnete, "
        f"k={z['k']} bestandene; bestaetigte Familien {z['bestaetigt']} "
        f"von {z['familien']}"
    )
    print(
        f"{'Familie':<8} {'Gewinner':>8} {'n':>5} {'k':>5} {'Symbole':>7} "
        f"{'Quote':>8} {'Wilson':>8} Status"
    )
    anzeige = {
        "keine_holdout_zahlen": "keine Holdout-Zahlen",
        "protokollverletzung": "Protokollverletzung",
        "nicht_bestaetigt": "nicht bestaetigt",
        "bestaetigt": "bestaetigt",
    }
    for familie in ergebnis["familien"]:
        quote = familie["bestehensquote"]
        wilson = familie["wilson_untergrenze"]
        quote_text = "-" if quote is None else f"{quote * 100:.2f} %"
        wilson_text = "-" if wilson is None else f"{wilson * 100:.2f} %"
        print(
            f"{familie['familie']:<8} {familie['entwicklungsgewinner']:>8} "
            f"{familie['n']:>5} {familie['k']:>5} "
            f"{familie['symbole_bestanden']:>7} {quote_text:>8} "
            f"{wilson_text:>8} {anzeige[familie['status']]}"
        )
    for familie in ergebnis["familien"]:
        for kandidat in familie["mehrfach_geoeffnete_kandidaten"]:
            print(
                f"WARNUNG {familie['familie']} {kandidat['symbol']} "
                f"{kandidat['variante']}: {kandidat['holdout_oeffnungen']} "
                "Holdout-Oeffnungen; nicht in n und k"
            )
    print(
        "Hinweis: n = Entwicklungsgewinner mit genau einer Holdout-Oeffnung; "
        "k = zusaetzlich Richter-Gates und 2x/4x/8x bestanden. Je Familie "
        "muessen 10 verschiedene Symbole, k/n >= 5 % und die Wilson-Untergrenze "
        ">= 2,5 % erfuellt sein. Diese Auswertung oeffnet kein Holdout und "
        "aendert keine Datei."
    )
    return 0


def cmd_holdout_ergebnisse(args: argparse.Namespace) -> int:
    """Erzeugt den Holdout-Ergebnisbericht aus gelieferten JSON-Rohdaten."""
    from .holdout_ergebnisse import bericht_aus_dateien, schreibe_bericht

    try:
        ergebnis = bericht_aus_dateien(args.entwicklung, args.roh)
        if args.ausgabe:
            schreibe_bericht(args.ausgabe, ergebnis)
    except (OSError, ValueError) as fehler:
        print(f"FEHLER Holdout-Ergebnisse: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    print("Holdout-Ergebnisse OF-1/OF-2 - Erzeuger, Holdout nicht geoeffnet")
    print(
        f"Kandidaten {z['kandidaten']}: genau eine Oeffnung "
        f"{z['genau_eine_oeffnung']}, keine {z['keine_oeffnung']}, "
        f"mehrfach {z['mehrfach_geoeffnet']}; "
        f"Holdout-Oeffnungen {z['holdout_oeffnungen']}"
    )
    print(
        f"Richter-Gates bestanden {z['richter_gates_bestanden']}, "
        f"Kostenbedingung 2x/4x/8x {z['kosten_bedingung_2x_4x_8x_erfuellt']}, "
        f"beides {z['beide_bedingungen_erfuellt']}"
    )
    if args.ausgabe:
        print(f"Geschrieben: {args.ausgabe}")
    else:
        print(
            "Hinweis: mit --ausgabe PFAD wird der Bericht gespeichert; "
            "--json zeigt ihn auf stdout."
        )
    print(
        "Hinweis: Dieser Erzeuger liest nur JSON-Berichte, oeffnet kein "
        "Holdout und keine Datenbank und legt keine Order an."
    )
    return 0


def cmd_stufe2_trockenlauf(args: argparse.Namespace) -> int:
    """Prüft den Stufe-2-Holdout-Trockenlauf OF-1/OF-2 rein lesend."""
    from . import stufe2_trockenlauf as stufe2
    from .experimente import gates_aus_config, gates_hash

    cfg = _cfg(args.config)
    manifest_pfad = (
        Path(args.manifest)
        if args.manifest
        else Path(__file__).resolve().parents[1]
        / "artifacts" / "paper-testplan" / "a-fenster-2024-2026-manifest.json"
    )
    db_pfad = Path(args.db) if args.db else Path(cfg.db_pfad)
    try:
        ergebnis = stufe2.trockenlauf(
            args.entwicklung,
            manifest_pfad=manifest_pfad,
            db_pfad=db_pfad,
            erwartete_entwicklung_sha256=stufe2.ENTWICKLUNGSBERICHT_SHA,
            erwartete_manifest_sha256=stufe2.A_FENSTER_MANIFEST_SHA,
            erwartete_gewinner=stufe2.ERWARTETE_ENTWICKLUNGSGEWINNER,
            erwartete_gewinner_je_familie=(
                stufe2.ERWARTETE_GEWINNER_JE_FAMILIE
            ),
            gates_hash_erwartet=gates_hash(gates_aus_config(cfg)),
        )
    except (OSError, ValueError) as fehler:
        print(f"FEHLER Stufe-2-Trockenlauf: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    je = z["je_familie"]
    print(
        "Stufe-2-Trockenlauf OF-1/OF-2 - nur lesend, Holdout nicht "
        "geoeffnet, Datenbank nicht geaendert"
    )
    print(f"Status: {ergebnis['status']}")
    print(
        f"Entwicklungsgewinner {z['entwicklungsgewinner']} "
        f"(OF-1: {je['OF-1']['entwicklungsgewinner']}, "
        f"OF-2: {je['OF-2']['entwicklungsgewinner']}); "
        f"Registrierungen ok {z['registrierungen_ok']}; "
        f"Budget {z['budget_je_kandidat']} je Kandidat; "
        f"Holdout-Oeffnungen {z['holdout_oeffnungen']}"
    )
    a = ergebnis["pruefungen"]["a_fenster"]
    print(
        "A-Fenster: Manifest "
        f"{ergebnis['bindung']['a_fenster_manifest']['sha256']} gebunden; "
        f"{a['a_fenster_von_utc']} bis {a['a_fenster_bis_utc']}, "
        f"versiegelt; Universum {a['universum_symbole']} Symbole; "
        f"{a['gewinner_im_universum']} Gewinner gebunden"
    )
    print(
        f"Erwartete Kandidaten ({ergebnis['plan']['kandidaten']}), "
        "je genau eine Holdout-Oeffnung im A-Fenster:"
    )
    print(
        f"{'Symbol':<8} {'Familie':<7} {'Variante':<10} "
        f"{'Reg-ID':>6} {'Budget':>6} {'Oeffn.':>6} Parameter"
    )
    for k in ergebnis["kandidaten"]:
        parameter = ", ".join(
            f"{key}={value}" for key, value in sorted(k["parameter"].items())
        )
        print(
            f"{k['symbol']:<8} {k['familie']:<7} {k['variante']:<10} "
            f"{k['registrierung_id']:>6} {k['holdout_budget']:>6} "
            f"{k['erwartete_oeffnungen']:>6} {parameter}"
        )
    print(
        "Hinweis: Dieser Trockenlauf oeffnet kein Holdout, liest keine Kerzen "
        "und schreibt keine Datei oder Datenbankzeile. Die Datenbank wurde "
        "nur mit mode=ro gelesen."
    )
    return 0


def cmd_schattenbuch(args: argparse.Namespace) -> int:
    """Wertet eingefrorene Schattenkandidaten vorwärts aus."""
    from .schattenbuch import bewerte_alle, bericht

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2
    db = Facts(db_pfad)
    try:
        bewerte_alle(db, cfg)
        ergebnis = bericht(db)
    except (OSError, ValueError, sqlite3.Error) as fehler:
        print(f"FEHLER Schattenbuch: {fehler}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    print("Schattenbuch - eingefrorene Kandidaten, keine Orderaenderung")
    print(f"Kandidaten {z['kandidaten']}: offen {z['offen']}, "
          f"weiter {z['weiter']}, fertig {z['fertig']}, "
          f"ohne Parameter {z['ohne_parameter']}")
    rate = z["falschnegativrate_pct"]
    print("Falschnegativrate: " + (
        "noch nicht berechenbar" if rate is None else f"{rate:.1f} %"
    ))
    if not ergebnis["kandidaten"]:
        print("Kein Schattenkandidat eingefroren.")
        return 0
    print(f"{'Symbol':<8} {'Strategie':<16} {'Eingefroren':<12} {'Trades':>6} "
          f"{'PF':>6} {'Rendite':>8} {'Benchmark':>9} {'Status':<16} FN")
    for kandidat in ergebnis["kandidaten"]:
        kz = kandidat["kennzahlen"]
        pf = kz.get("profit_factor")
        rendite = kz.get("rendite_pct")
        benchmark = kandidat["benchmark_pct"]
        fn = kandidat["falschnegativ"]
        print(f"{kandidat['symbol'][:8]:<8} {kandidat['strategie'][:16]:<16} "
              f"{kandidat['eingefroren_am'][:10]:<12} {kandidat['trades']:>6} "
              f"{'-' if pf is None else f'{float(pf):.2f}':>6} "
              f"{'-' if rendite is None else f'{float(rendite):.2f}':>8} "
              f"{'-' if benchmark is None else f'{float(benchmark):.2f}':>9} "
              f"{kandidat['status']:<16} "
              f"{'ja' if fn else ('nein' if fn is False else '-')}")
    print("Hinweis: Das Schattenbuch schreibt nur schatten_kandidaten und "
          "schatten_trades; Orders, Stops und Grenzen bleiben unveraendert. "
          "Kandidaten ohne Parameter werden nicht vorwaerts ausgewertet.")
    return 0


def cmd_experiment(args: argparse.Namespace) -> int:
    """Registriert ein Experiment oder zeigt das Evidenzregister."""
    from .experimente import SCHEMA, bericht, registriere

    cfg = _cfg(args.config)
    db_pfad = Path(args.db) if args.db else cfg.db_pfad
    if not db_pfad.is_file():
        print(f"FEHLER Datenbank nicht gefunden: {db_pfad}", file=sys.stderr)
        return 2
    db = Facts(db_pfad)

    if args.registrieren:
        if (not args.symbol or not args.strategie
                or args.parameter is None or args.holdout_budget is None):
            print(
                "FEHLER --registrieren braucht --symbol, --strategie, "
                "--parameter und --holdout-budget.",
                file=sys.stderr,
            )
            return 1
        try:
            parameter = json.loads(args.parameter)
            eintrag = registriere(
                db, cfg, symbol=args.symbol, strategie=args.strategie,
                parameter=parameter, holdout_budget=args.holdout_budget,
                zeitrahmen=args.zeitrahmen, titel=args.titel,
                hypothese=args.hypothese,
            )
        except (TypeError, ValueError, sqlite3.Error) as fehler:
            print(f"FEHLER Registrierung: {fehler}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"schema": SCHEMA, "registriert": eintrag},
                             ensure_ascii=True, indent=2))
            return 0
        _utf8_ausgabe()
        print(f"Experiment registriert: #{eintrag['id']} {eintrag['symbol']} "
              f"{eintrag['strategie']} ({eintrag['paper_schluessel']}, "
              f"{eintrag['zeitrahmen']})")
        print(f"  Gates eingefroren: {len(eintrag['gates']) - 1} Schwellen, "
              f"Hash {eintrag['gates_hash'][:16]}...; Status {eintrag['status']}")
        print(f"  Holdout-Budget {eintrag['holdout_budget']} Oeffnung(en)")
        for grund in eintrag["pruefung"]["gruende"]:
            print(f"  {grund['text']}")
        return 0

    try:
        ergebnis = bericht(db, cfg)
    except (OSError, TypeError, ValueError, sqlite3.Error) as fehler:
        print(f"FEHLER Experimentregister: {fehler}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=True, indent=2))
        return 0
    _utf8_ausgabe()
    z = ergebnis["zusammenfassung"]
    print("Experiment- und Evidenzregister - keine Orderaenderung; Bericht schreibt keine Anwendungszeile")
    print(f"Experimente {z['experimente']}: gueltig {z['gueltig']}, "
          f"gesperrt {z['gesperrt']}; Holdout {z['holdout_oeffnungen']} "
          f"Oeffnungen bei Budget {z['holdout_budget']}; Schatten "
          f"{z['schatten_kandidaten']}, Paper {z['paper_nachweise']}")
    zeilen = ergebnis["experimente"]
    if not zeilen:
        print("Kein Experiment registriert.")
        print("Registrieren: python -m orakel experiment --registrieren "
              "--symbol SYMBOL --strategie NAME --parameter '{\"fast\":10}' "
              "--holdout-budget 1")
        return 0
    print(f"{'ID':>3} {'Symbol':<8} {'Strategie':<18} {'TF':<4} {'Budget':>6} "
          f"{'Oeffn.':>6} {'Status':<8} {'Schatten':>8} {'Paper':>5}")
    for eintrag in zeilen:
        print(f"{eintrag['id']:>3} {eintrag['symbol'][:8]:<8} "
              f"{eintrag['strategie'][:18]:<18} "
              f"{eintrag['zeitrahmen'][:4]:<4} "
              f"{eintrag['holdout_budget']:>6} "
              f"{eintrag['holdout']['oeffnungen']:>6} "
              f"{eintrag['status']:<8} "
              f"{eintrag['schattenbuch']['kandidaten']:>8} "
              f"{eintrag['paper_nachweis']['nachweise']:>5}")
        for grund in eintrag["pruefung"]["gruende"]:
            print(f"  {grund['text']}")
    print("Hinweis: Gates und Holdout-Budget sind bei der Registrierung "
          "eingefroren; das Budget sperrt keine Holdout-Oeffnung im Richter- "
          "oder Protokollpfad. Der Bericht aendert keine Richter-Regel, keine "
          "Order, keine Auswahl, keine Grenze und nicht order_freigabe.")
    return 0


def cmd_daemon(args: argparse.Namespace) -> int:
    from .arbeiter_lock import ArbeiterLock
    from .betrieb import Betrieb
    from .lauf_queue import verarbeite_einen, verwerfe_haengende, zuruecksetzen
    from .taktplan import takt_erlaubt

    cfg = _cfg(args.config)
    db = Facts(cfg.db_pfad)
    lock = ArbeiterLock(db.pfad)
    if not lock.erwerben():
        print("FEHLER: Ein anderer Prozess hält den Hintergrund-Arbeiter; "
              "dieser Start beginnt keinen zweiten Lauf.")
        return 1
    try:
        betrieb = Betrieb(cfg, db)
        betrieb.verwaisten_takt_raeumen()
        zuruecksetzen(db)
        intervall = betrieb.takt_sekunden
        erlaubt, plan = takt_erlaubt(cfg)
        if plan["zustand"] == "fehler":
            print(f"Dauerbetrieb: Taktplan ungültig ({plan['fehler']}); der Takt bleibt aus.")
        elif plan["zustand"] == "geplant":
            print(f"Dauerbetrieb: Takt geplant ab {plan['aktiv_ab']} "
                  f"({plan['zeitzone']}); vorher läuft kein Takt.")
        print(f"Dauerbetrieb: Takt alle {intervall} s. Beenden mit Strg+C.")
        erster = True
        try:
            while True:
                erlaubt, _plan = takt_erlaubt(cfg)
                if not erlaubt:
                    time.sleep(intervall)
                    continue
                ergebnis = betrieb.takt(
                    erzwungen={"spider"} if erster and args.mit_spider else None)
                erster = False
                konto = ergebnis.get("paper", {}).get("konto", {})
                if konto:
                    print(f"[{ergebnis.get('paper', {}).get('zeit', '')}] Equity "
                          f"{konto.get('equity', '–')} · Positionen "
                          f"{konto.get('positionen', '–')}")
                b = ergebnis.get("betrieb", {})
                print(f"  Takt {b.get('takt_nummer', '–')}: "
                      f"{b.get('status', '–')} · {b.get('dauer_ms', 0)} ms")
                # Der Daemon ist der eine Hintergrund-Arbeiter, wenn kein
                # Web-Prozess den Lock hält. Er muss deshalb auch die
                # Warteschlange bedienen; sonst bliebe ein über die API
                # eingereihter Auftrag für immer offen.
                try:
                    verwerfe_haengende(db)
                    verarbeite_einen(db, args.config)
                except Exception:  # noqa: BLE001 - Daemon läuft nach dem Fehler weiter
                    print("FEHLER: Warteschlange im Dauerbetrieb abgebrochen.",
                          file=sys.stderr)
                    db.ereignis("fehler", "Lauf",
                                "Warteschlange im Dauerbetrieb abgebrochen: "
                                "interner Fehler")
                time.sleep(intervall)
        except KeyboardInterrupt:
            print("Dauerbetrieb beendet.")
        return 0
    finally:
        lock.freigeben()


def _ms_text(wert: object) -> str:
    if wert is None:
        return "–"
    try:
        zahl = float(wert)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "–"
    return f"{zahl / 1000:.2f} s" if zahl >= 1000 else f"{zahl:.1f} ms"


def cmd_betrieb(args: argparse.Namespace) -> int:
    from .betrieb import betrieb_status

    cfg = _cfg(args.config)
    daten = betrieb_status(cfg, Facts(cfg.db_pfad))
    if args.json:
        print(json.dumps(daten, ensure_ascii=False, indent=2))
        return 0
    takt = daten["takt"]
    res = daten["ressourcen"]
    grenzen = res["limits"]
    print(f"Takt: {takt['status']} · zuletzt {takt['letzter'] or 'nie'} · "
          f"alle {takt['intervall_sekunden']} s")
    print(f"Ressourcen: DB {res['db_mb']:.1f}/{grenzen['max_db_mb']:g} MB · "
          f"RSS {res['rss_mb'] if res['rss_mb'] is not None else '–'}/"
          f"{grenzen['max_rss_mb']:g} MB · frei {res['freier_speicher_mb'] or '–'} MB")
    for job in daten["jobs"]:
        naechster = job["naechster_versuch"] or 'sofort'
        print(f"  {job['name']:<12} {job['zustand']:<10} "
              f"Intervall {job['intervall_sekunden']:>6} s · nächster {naechster}"
              + (f" · Fehler {job['fehlschluesse']}" if job["fehlschluesse"] else ""))
    latenz = daten.get("latenz") or {}
    if latenz.get("stufen"):
        kopf = f"Latenz ({latenz.get('fenster_stunden', 24)} h, echte Messungen"
        if latenz.get("gekuerzt"):
            kopf += (f", gekürzt auf {int(latenz.get('messungen') or 0)} von "
                     f"{int(latenz.get('anzahl_gesamt') or 0)}")
        print(kopf + "):")
        for stufe in latenz["stufen"]:
            print(f"  {str(stufe.get('titel') or stufe.get('stufe')):<34} "
                  f"n={int(stufe.get('anzahl') or 0):>5} · "
                  f"p50 {_ms_text(stufe.get('p50_ms'))} · "
                  f"p95 {_ms_text(stufe.get('p95_ms'))}")
        for kette in latenz.get("ketten") or []:
            titel = str(kette.get("titel") or kette.get("name"))
            if kette.get("messbar") is False:
                print(f"  {titel:<58} nicht messbar")
                continue
            print(f"  {titel:<58} n={int(kette.get('anzahl') or 0):>5} · "
                  f"p50 {_ms_text(kette.get('p50_ms'))} · "
                  f"p95 {_ms_text(kette.get('p95_ms'))}")
        if latenz.get("hinweis"):
            print(f"  Hinweis: {latenz['hinweis']}")
    for warnung in daten["warnungen"]:
        print(f"  [{warnung['stufe']}] {warnung['text']}")
    print(f"Letzte 24 h: {daten['statistik']['gesamt']} Läufe · "
          f"{daten['statistik']['fehler']} Fehler · "
          f"{daten['statistik']['uebersprungen']} übersprungen")
    return 0


def cmd_stopp_aufheben(args: argparse.Namespace) -> int:
    if not args.bestaetigen:
        print("Nur nach Prüfung: --bestaetigen anhängen.")
        return 1
    cfg = _cfg(args.config)
    db = Facts(cfg.db_pfad)
    db.zustand_loeschen("risiko_stopp")
    db.ereignis("warnung", "Risiko", "Handelsstopp manuell aufgehoben")
    print("Handelsstopp aufgehoben. Neue Käufe werden wieder geprüft.")
    return 0


def _migrationsstaende(nummern: list[int], bekannt: dict[int, object]) -> str:
    """Nummern als lesbare Liste, mit Name, wo die Migration bekannt ist."""
    if not nummern:
        return "keine"
    return ", ".join(
        f"{nummer:04d}_{getattr(bekannt[nummer], 'name', '')}" if nummer in bekannt
        else f"{nummer:04d}"
        for nummer in nummern)


def cmd_migration(args: argparse.Namespace) -> int:
    """Stand der Schema-Migrationen zeigen oder bis zu einer Nummer zurückrollen.

    ``--status`` liest nur. ``--zurueck N`` rollt alles über ``N`` zurück und
    verlangt ``--bestaetigen``; ohne den Schalter wird nur der Plan gezeigt und
    nichts geändert. Der Datenbankpfad kommt aus ``config.toml``;
    ``ORAKEL_DB_PFAD`` sticht ihn. Die Funktion fasst bewusst kein ``Facts`` an:
    Das würde beim Öffnen die Migrationen sofort wieder anwenden.
    """
    from .kern import migrationen

    if args.status and args.zurueck is not None:
        print("--status und --zurueck schliessen sich aus.", file=sys.stderr)
        return 1
    if not args.status and args.zurueck is None:
        print("Bitte --status oder --zurueck N angeben.", file=sys.stderr)
        return 1

    pfad = Path(_cfg(args.config).db_pfad)
    if not pfad.exists():
        # Rein lesend: ``angewendet()`` würde die Datei per sqlite3 anlegen.
        print(f"orakel: Keine Datenbank unter {pfad} — keine Migrationen angewendet.",
              file=sys.stderr)
        return 1

    bekannt = {m.nummer: m for m in migrationen.dateien()}
    stand = migrationen.angewendet(pfad)
    print(f"orakel: Datenbank {pfad}")
    print(f"orakel: Stand {_migrationsstaende(stand, bekannt)}")

    if args.status:
        offen = [nummer for nummer in sorted(bekannt) if nummer not in stand]
        print(f"orakel: Offen {_migrationsstaende(offen, bekannt)}")
        return 0

    zurueck = sorted((nummer for nummer in stand if nummer > args.zurueck),
                     reverse=True)
    if not zurueck:
        print(f"orakel: Nichts zu tun — der Stand ist nicht über {args.zurueck:04d}.")
        return 0
    print(f"orakel: Geplant {_migrationsstaende(zurueck, bekannt)} "
          f"(zurückrollen bis {args.zurueck:04d})")
    ohne_down = [nummer for nummer in zurueck
                 if bekannt.get(nummer) is None or bekannt[nummer].runter is None]
    if ohne_down:
        print("orakel: Kein Downgrade hinterlegt für "
              + ", ".join(f"{nummer:04d}" for nummer in ohne_down), file=sys.stderr)
        print("orakel: Nichts geändert.", file=sys.stderr)
        return 1
    if not args.bestaetigen:
        print("orakel: Nichts geändert — nur nach Prüfung mit --bestaetigen ausführen.",
              file=sys.stderr)
        return 1

    try:
        ergebnis = migrationen.zurueckrollen(pfad, bis=args.zurueck)
    except migrationen.MigrationsFehler as fehler:
        # Jeder Schritt committet einzeln; ein Abbruch mitten im Lauf kann den
        # Stand also bereits verändert haben. Deshalb kein «nichts geändert».
        print(f"orakel: Rückrollen abgebrochen: {fehler}", file=sys.stderr)
        print("orakel: Stand bitte mit «orakel migration --status» prüfen.",
              file=sys.stderr)
        return 1

    zurueckgerollt = [int(nummer) for nummer in ergebnis["zurueckgerollt"] or []]
    print(f"orakel: Zurückgerollt {_migrationsstaende(zurueckgerollt, bekannt)}")
    print(f"orakel: Sicherung {ergebnis['backup']}")
    print(f"orakel: Neuer Stand "
          f"{_migrationsstaende(migrationen.angewendet(pfad), bekannt)}")
    return 0


def _normalisiere_server_versatz(argv: list[str]) -> list[str]:
    """Verbinde ``--server-versatz`` mit einem negativen Wert ohne ``=``.

    argparse hält ``-05:00`` sonst für eine Option. Nur die exakte negative
    Kurzform wird umgeschrieben; ``--server-versatz +03:00`` und
    ``--server-versatz=-05:00`` bleiben unverändert.
    """
    ergebnis: list[str] = []
    i = 0
    while i < len(argv):
        if (argv[i] == "--server-versatz" and i + 1 < len(argv)
                and re.fullmatch(r"-\d{2}:\d{2}", argv[i + 1])):
            ergebnis.append(f"--server-versatz={argv[i + 1]}")
            i += 2
            continue
        ergebnis.append(argv[i])
        i += 1
    return ergebnis


def baue_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="orakel", description="Orakel Trading-Engine (Paper only)")
    p.add_argument("--config", default="config.toml")
    sub = p.add_subparsers(dest="befehl", required=True)

    d = sub.add_parser("daten", help="CSV importieren oder synthetische Kerzen erzeugen")
    d.add_argument("--csv", nargs="+", help="eine oder mehrere MT5-CSV-Dateien")
    d.add_argument("--symbol", nargs="*")
    d.add_argument("--zeitrahmen", choices=ZEITRAHMEN, default=None,
                   help="Standard: aus dem Dateinamen (z. B. EURUSD_M15.csv), sonst M15")
    versatz = d.add_mutually_exclusive_group()
    versatz.add_argument("--server-zeitzone", default=None, metavar="IANA-ZONE",
                         help="Zeitzone der MT5-Serverzeit, z. B. Europe/Athens; Standard: UTC; "
                              "nicht mit einem festen Versatz kombinierbar")
    versatz.add_argument("--server-versatz", type=_versatz, default=None, metavar="±HH:MM",
                         help="fester Broker-Versatz als +03:00 oder -05:00 "
                              "(auch --server-versatz=-05:00); nicht mit "
                              "--server-zeitzone oder --server-versatz-stunden kombinierbar")
    versatz.add_argument("--server-versatz-stunden", type=float, default=None, metavar="STUNDEN",
                         help="fester Broker-Versatz der MT5-Serverzeit in Stunden, z. B. 3 oder -5; "
                              "nicht mit --server-zeitzone oder --server-versatz kombinierbar")
    d.add_argument("--kerzen", type=int, default=6000)
    d.add_argument("--frisch", action="store_true",
                   help="Import ablehnen, wenn die jüngste Kerze älter als die "
                        "Frischegrenze ist; historische Blöcke ohne diese Option importieren")
    d.add_argument("--max-alter-stunden", type=float, default=None, metavar="STUNDEN",
                   help="Frischegrenze überschreiben (impliziert --frisch)")
    d.set_defaults(func=cmd_daten)

    dak = sub.add_parser(
        "datenakte",
        help="Datenakte je Symbol und Zeitrahmen bauen und das Daten-Gate prüfen",
    )
    dak.add_argument("--symbol", nargs="+", default=None,
                     help="nur diese Symbole; mit --zeitrahmen auch ohne Kerzen "
                          "als Paar; ohne Angabe alle vorhandenen Kerzenreihen")
    dak.add_argument("--zeitrahmen", choices=ZEITRAHMEN, default=None,
                     help="nur dieser Zeitrahmen; ohne Angabe alle vorhandenen")
    dak.add_argument("--nur-pruefen", action="store_true",
                     help="Datenakte nicht neu bauen, nur das Gate prüfen")
    dak.add_argument("--json", action="store_true", help="Ergebnisse als JSON ausgeben")
    dak.set_defaults(func=cmd_datenakte)

    tb = sub.add_parser(
        "transport-bootstrap",
        help="Bootstrap-Marker für den HTTPS-Transport nach dem CLI-Import setzen",
    )
    tb.add_argument("--symbol", nargs="+", required=True,
                    help="ein oder mehrere bereits importierte Symbole")
    tb.add_argument("--zeitrahmen", choices=ZEITRAHMEN, default="M15",
                    help="Zeitrahmen der bereits importierten Reihe (Standard: M15)")
    tb.set_defaults(func=cmd_transport_bootstrap)

    pr = sub.add_parser("pruefen", help="Vollständigen Lauf ausführen (Research, Richter, Plan)")
    pr.add_argument("--modus", default="backtest", choices=["backtest", "paper", "simulation"])
    pr.add_argument("--quelle", default=None)
    pr.add_argument("--bericht", default="dashboard.json")
    pr.add_argument("--ohne-konferenz", action="store_true")
    pr.add_argument("--mit-spider", action="store_true", help="Recherche mitlaufen lassen")
    pr.add_argument("--frisch", action="store_true",
                    help="CSV-Ordner nur importieren, wenn die jüngste Kerze je Datei "
                         "frisch ist; historische Ordner ohne diese Option importieren")
    pr.add_argument("--max-alter-stunden", type=float, default=None, metavar="STUNDEN",
                    help="Frischegrenze für den CSV-Ordner überschreiben (impliziert --frisch)")
    pr.set_defaults(func=cmd_pruefen)

    sb = sub.add_parser("strategie-bericht",
                        help="Alle Strategien je Symbol prüfen und Bericht schreiben")
    sb.add_argument("--config", default="config.toml")
    sb.add_argument("--db", default=None, help="Datenbank mit Kerzen (Standard: config.toml)")
    sb.add_argument("--quelle", default=None, help="Bezeichnung der Datenquelle im Bericht")
    sb.add_argument("--symbol", nargs="*", default=None, help="Nur diese Symbole prüfen")
    sb.add_argument("--ausgabe", default="artifacts/strategie-bericht")
    sb.set_defaults(func=cmd_strategie_bericht)

    rb = sub.add_parser("robustheit",
                        help="Monte-Carlo-Perturbation für einen festgelegten Kandidaten")
    rb.add_argument("--db", default=None,
                    help="Datenbank mit Kandidat und Kerzen (Standard: config.toml)")
    rb.add_argument("--kandidat", type=int, required=True,
                    help="ID des Kandidaten aus der Tabelle validierungen")
    rb.add_argument("--laeufe", type=int, default=STANDARD_LAEUFE,
                    help=f"Anzahl der Perturbationsläufe (Standard: {STANDARD_LAEUFE})")
    rb.add_argument("--seed", type=int, default=STANDARD_SEED,
                    help=f"Zufallsseed (Standard: {STANDARD_SEED})")
    rb.set_defaults(func=cmd_robustheit)

    va = sub.add_parser("validierung",
                        help="Prüfpass einer gespeicherten Validierung nachrechnen")
    va.add_argument("--pruefen", type=int, required=True, metavar="ID",
                    help="ID des Kandidaten aus der Tabelle validierungen")
    va.add_argument("--db", default=None,
                    help="Datenbank mit Validierung und Kerzen (Standard: config.toml)")
    va.add_argument("--config", default=argparse.SUPPRESS,
                    help="Konfiguration für den Hash-Vergleich (Standard: config.toml)")
    va.add_argument("--json", action="store_true", help="vollständiges Ergebnis als JSON")
    va.set_defaults(func=cmd_validierung)

    s = sub.add_parser("serve", help="Dashboard im Browser starten")
    # Ohne Zugangsdaten nur Loopback; Container setzen 0.0.0.0 ausdruecklich
    # (docker-entrypoint.sh) und brauchen dafuer ORAKEL_AUTH_USER/PASS.
    s.add_argument("--host", default="127.0.0.1",
                   help="Bindeadresse (Standard 127.0.0.1; Container: 0.0.0.0)")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--takt", action="store_true", help="Paper-Takt im Hintergrund starten")
    s.set_defaults(func=cmd_serve)

    sp = sub.add_parser("spider", help="Spider Intelligence: Quellen abrufen und prüfen")
    sp.set_defaults(func=cmd_spider)

    cr = sub.add_parser("crawler", help="Spider-Crawler: Seiten der Whitelist abrufen")
    cr.add_argument("aktion", choices=("start", "fortsetzen", "stand", "freigaben", "freigabe",
                                         "weiterleiten"),
                    help="start: neuer Lauf · fortsetzen: offenen Lauf weiterführen"
                         " · stand: Zähler eines Laufs · freigaben: offene Fälle für"
                         " Menschen · freigabe: einen Fall mit ja/nein beantworten"
                         " · weiterleiten: Entschiedenes an die Abteilungen")
    cr.add_argument("--lauf", type=int, help="Lauf-ID (Standard: letzter bzw. letzter offener)")
    cr.add_argument("--start-url", action="append",
                    help="Start-URL statt [crawler] start_urls (mehrfach möglich)")
    cr.add_argument("--max-seiten", type=int, help="Seitenbudget dieses Laufs")
    cr.add_argument("--max-tiefe", type=int, help="Linktiefe dieses Laufs")
    cr.add_argument("-v", "--ausfuehrlich", action="store_true", help="jede Seite ausgeben")
    cr.add_argument("--id", type=int, help="Freigabe-ID (für «freigabe»)")
    cr.add_argument("--antwort", choices=("ja", "nein"), help="Antwort auf die Freigabe")
    cr.add_argument("--von", help="Wer die Freigabe beantwortet")
    cr.add_argument("--notiz", help="Begründung zur Freigabe (optional)")
    cr.set_defaults(func=cmd_crawler)

    pa = sub.add_parser("paper", help="Einen Paper-Takt ausführen")
    pa.set_defaults(func=cmd_paper)

    dh = sub.add_parser(
        "demo-handel",
        help="Demo-Takt nur für das verifizierte MT5-Demo-Konto (bestehende Regeln)",
    )
    dh.add_argument("--json", action="store_true", help="Ergebnis als JSON")
    dh.add_argument("--ohne-lernen", action="store_true",
                    help="Loop-Gewichte nach dem Takt nicht neu berechnen")
    dh.set_defaults(func=cmd_demo_handel)

    pd = sub.add_parser(
        "paper-diagnose",
        help="Read-only Paper-Diagnose: PSR, CUSUM und Bayes je Strategie",
    )
    pd.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    pd.add_argument("--fenster", type=int, default=DIAGNOSE_FENSTER,
                    help=f"Rollierendes PSR-Fenster in Trades (Standard: {DIAGNOSE_FENSTER})")
    pd.add_argument("--min-trades", type=int, default=DIAGNOSE_MIN_TRADES,
                    help=f"Mindestzahl Paper-Trades (Standard: {DIAGNOSE_MIN_TRADES})")
    pd.add_argument("--json", action="store_true", help="vollständige Diagnose als JSON")
    pd.set_defaults(func=cmd_paper_diagnose)

    pn = sub.add_parser(
        "paper-nachweis",
        help="Vorab registrierter SPRT-Nachweis der Paper-Ergebnisse",
    )
    pn.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    pn.add_argument("--registrieren", action="store_true",
                    help="Nachweis vor dem ersten Paper-Trade einfrieren")
    pn.add_argument("--strategie", default=None,
                    help="Vollständiger Paper-Schlüssel (Name|Parameter)")
    pn.add_argument("--symbol", default=None, help="Symbol")
    pn.add_argument("--mindest-effekt", type=float, default=None,
                    help="Erwartung je Trade als Dezimalanteil, z. B. 0.002")
    pn.add_argument("--sigma", type=float, default=None,
                    help="Streuung der Backtest-Handelsrenditen als Dezimalanteil")
    pn.add_argument("--min-trades", type=int, default=NACHTWEIS_MIN_TRADES,
                    help=f"Mindeststichprobe (mindestens {NACHTWEIS_MIN_TRADES})")
    pn.add_argument("--alpha", type=float, default=NACHTWEIS_ALPHA,
                    help="Fehler erster Art, einseitig")
    pn.add_argument("--beta", type=float, default=NACHTWEIS_BETA,
                    help="Fehler zweiter Art")
    pn.add_argument("--json", action="store_true",
                    help="vollständige Ausgabe als JSON")
    pn.set_defaults(func=cmd_paper_nachweis)

    fa = sub.add_parser(
        "familie",
        help="Familien aus gespeicherten Validierungen auswerten",
    )
    fa.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    fa.add_argument("--json", action="store_true",
                    help="vollständige Ausgabe als JSON")
    fa.set_defaults(func=cmd_familie)

    fb = sub.add_parser(
        "familie-bestaetigung",
        help="Familienbestaetigung OF-1/OF-2 nach § 7 read-only auswerten",
    )
    fb.add_argument(
        "--entwicklung", required=True, metavar="PFAD",
        help="Entwicklungsbericht als JSON (of-entwicklung-walk-forward.json)",
    )
    fb.add_argument(
        "--holdout", default=None, metavar="PFAD",
        help="Holdout-Ergebnisbericht als JSON; ohne Angabe n=0 (kein Holdout-Zugriff)",
    )
    fb.add_argument("--json", action="store_true",
                    help="vollständige Ausgabe als JSON")
    fb.set_defaults(func=cmd_familie_bestaetigung)

    hb = sub.add_parser(
        "holdout-ergebnisse",
        help="Holdout-Ergebnisbericht OF-1/OF-2 aus JSON-Rohdaten erzeugen",
    )
    hb.add_argument(
        "--entwicklung", required=True, metavar="PFAD",
        help="Entwicklungsbericht als JSON (of-entwicklung-walk-forward.json)",
    )
    hb.add_argument(
        "--roh", required=True, metavar="PFAD",
        help="Rohdatenbericht der Holdout-Auswertung als JSON",
    )
    hb.add_argument(
        "--ausgabe", default=None, metavar="PFAD",
        help="Zielpfad für den Holdout-Ergebnisbericht als JSON",
    )
    hb.add_argument("--json", action="store_true",
                    help="Bericht als JSON auf stdout ausgeben")
    hb.set_defaults(func=cmd_holdout_ergebnisse)

    st2 = sub.add_parser(
        "stufe2-trockenlauf",
        help="Stufe-2-Holdout-Trockenlauf OF-1/OF-2 nur lesend pruefen",
    )
    st2.add_argument(
        "--entwicklung", required=True, metavar="PFAD",
        help="Entwicklungsbericht als JSON (of-entwicklung-walk-forward.json)",
    )
    st2.add_argument(
        "--manifest", default=None, metavar="PFAD",
        help=(
            "A-Fenster-Manifest als JSON (Standard: "
            "artifacts/paper-testplan/a-fenster-2024-2026-manifest.json)"
        ),
    )
    st2.add_argument(
        "--db", default=None,
        help=(
            "Datenbank (Standard: config.toml/ORAKEL_DB_PFAD; wird nur mit "
            "mode=ro gelesen)"
        ),
    )
    st2.add_argument("--json", action="store_true",
                     help="vollständige Ausgabe als JSON")
    st2.set_defaults(func=cmd_stufe2_trockenlauf)

    ho = sub.add_parser(
        "holdout",
        help="Holdout-Öffnungen je Familie anzeigen (nur lesend)",
    )
    # Der Schalter ist die dokumentierte Aufrufform; der Bericht ist immer
    # der Standard, damit ein Aufruf ohne ihn nichts anderes auslöst.
    ho.add_argument("--bericht", action="store_true",
                    help="Bericht ausgeben (Standard)")
    ho.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    ho.add_argument("--json", action="store_true",
                    help="vollständige Ausgabe als JSON")
    ho.set_defaults(func=cmd_holdout)

    sb = sub.add_parser(
        "schattenbuch",
        help="Eingefrorene Schattenkandidaten vorwärts auswerten",
    )
    sb.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    sb.add_argument("--json", action="store_true",
                    help="vollständige Ausgabe als JSON")
    sb.set_defaults(func=cmd_schattenbuch)

    ex = sub.add_parser(
        "experiment",
        help="Experiment- und Evidenzregister: vorab Gates, Holdout-Budget und Evidenz je Kandidat",
    )
    ex.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    ex.add_argument("--registrieren", action="store_true",
                    help="Gates und Holdout-Budget fuer einen Kandidaten vorab einfrieren")
    ex.add_argument("--symbol", default=None, help="Symbol des Kandidaten")
    ex.add_argument("--strategie", default=None,
                    help="Strategiename ohne Parameter")
    ex.add_argument("--parameter", default=None, metavar="JSON",
                    help="Parameter als JSON-Objekt, z. B. '{\"fast\":10,\"slow\":50}'")
    ex.add_argument("--zeitrahmen", choices=ZEITRAHMEN, default="M15",
                    help="Zeitrahmen (Standard: M15)")
    ex.add_argument("--holdout-budget", type=int, default=None,
                    help="erlaubte Holdout-Oeffnungen fuer diesen Kandidaten (>= 0)")
    ex.add_argument("--titel", default="", help="Titel des Experiments")
    ex.add_argument("--hypothese", default="", help="Hypothese des Experiments")
    ex.add_argument("--json", action="store_true",
                    help="vollständige Ausgabe als JSON")
    ex.set_defaults(func=cmd_experiment)

    da = sub.add_parser("daemon", help="Dauerbetrieb: Paper-Takt und Mitternachtskonferenz")
    da.add_argument("--mit-spider", action="store_true")
    da.set_defaults(func=cmd_daemon)

    be = sub.add_parser("betrieb", help="Betriebsplan, Backoff und Ressourcen anzeigen")
    be.add_argument("--json", action="store_true", help="vollständige Monitoringdaten")
    be.set_defaults(func=cmd_betrieb)

    k = sub.add_parser("konferenz", help="Mitternachtskonferenz jetzt abhalten")
    k.add_argument("--frisch", action="store_true",
                   help="CSV-Ordner nur importieren, wenn die jüngste Kerze je Datei frisch ist")
    k.add_argument("--max-alter-stunden", type=float, default=None, metavar="STUNDEN",
                   help="Frischegrenze für den CSV-Ordner überschreiben (impliziert --frisch)")
    k.set_defaults(func=cmd_konferenz)

    st = sub.add_parser("status", help="Zustand aus der Fakten-Datenbank")
    st.set_defaults(func=cmd_status)

    hp = sub.add_parser("hud-pnl",
                        help="HUD-P&L und Gesamtsumme schreibgeschützt prüfen")
    hp.add_argument("--db", default=None,
                    help="Datenbank (Standard: config.toml/ORAKEL_DB_PFAD)")
    hp.add_argument("--alle", action="store_true",
                    help="auch Validierungen ohne Trades anzeigen")
    hp.add_argument("--json", action="store_true", help="vollständige Auswertung als JSON")
    hp.set_defaults(func=cmd_hud_pnl)

    u = sub.add_parser("unternehmen", help="Company-Schicht: 103 Profile, Queue, Policy")
    u.add_argument("--status", action="store_true", help="nur Profile und Queue anzeigen")
    u.add_argument("--max-tasks", type=int, default=None, help="Lauf begrenzen (Test/Demo)")
    u.set_defaults(func=cmd_unternehmen)

    sa = sub.add_parser("stopp-aufheben", help="Handelsstopp nach Prüfung aufheben")
    sa.add_argument("--bestaetigen", action="store_true")
    sa.set_defaults(func=cmd_stopp_aufheben)

    mi = sub.add_parser("migration", help="Schema-Migrationen anzeigen oder zurückrollen")
    mi.add_argument("--status", action="store_true",
                    help="Stand und offene Migrationen anzeigen (ändert nichts)")
    mi.add_argument("--zurueck", type=int, metavar="N",
                    help="Migrationen über Nummer N zurückrollen")
    mi.add_argument("--bestaetigen", action="store_true",
                    help="Rückrollen wirklich ausführen")
    mi.set_defaults(func=cmd_migration)

    return p


def main(argv: list[str] | None = None) -> int:
    initialisiere_sentry()
    p = baue_parser()
    werte = sys.argv[1:] if argv is None else argv
    args = p.parse_args(_normalisiere_server_versatz(list(werte)))
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
