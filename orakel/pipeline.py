"""Der vollständige Lauf: Daten → Research → Richter → Risiko → Auswahl → Bericht."""

from __future__ import annotations

import math
import time
from dataclasses import replace
from typing import Any

import pandas as pd

from . import agents as agenten
from . import schattenbuch
from .config import Config, RisikoGrenzen, load_config
from .datenakte import (
    aktualisiere_datenakte_nach_import, daten_gate_grund, lade_freie_reihe,
)
from .evidenz import (
    Pruefpass, code_commit, config_hash_fuer_lauf, fingerabdruck_aus_df,
    strategie_version,
)
from .holdout import HoldoutProtokoll
from .kern.datenimport import (
    ImportErgebnis, ParallelerImport, frische_text, importiere_datei,
)
from .kern.data import (
    ZEITRAHMEN_MINUTEN, df_aus_db, frische_kennzahl, pruefe_daten,
    synthetische_kerzen, zerlege_dateiname,
)
from .kern.db import Facts, jetzt
from .intel import IntelNetz
from .kern.judge import beurteile_walk_forward, pruefe_holdout
from .knowledge import Vault
from .kern.markt import korrelation_max, markt_uebersicht
from .report import baue_bericht, schreibe_bericht
from .kern.risk import KontoZustand, Order, Risikomanager, positionsgroesse
from .kern.strategies import Signalplan, atr, strategien

SYMBOLE_STANDARD = ["EURUSD", "US500"]


class DatenFehler(RuntimeError):
    """Die konfigurierte CSV-Quelle liefert keine verwendbaren Kerzen."""


def sicherstellen_daten(
    cfg: Config, db: Facts, quelle: str | None = None, *,
    frisch: bool = False, max_alter_stunden: float | None = None,
) -> tuple[list[str], str]:
    """Lädt CSV-Dateien aus daten/ oder erzeugt synthetische Kerzen."""
    if max_alter_stunden is not None and (
            not math.isfinite(max_alter_stunden) or max_alter_stunden <= 0):
        raise DatenFehler("--max-alter-stunden muss grösser als 0 sein.")
    quelle = quelle or str(cfg["basis"].get("datenquelle", "synthetisch"))
    ordner = cfg.daten_ordner
    ordner.mkdir(parents=True, exist_ok=True)
    symbole: list[str] = []

    gebraucht = {"M15", cfg.richter_zeitrahmen}
    zeitraeume = " und ".join(["M15", *sorted(gebraucht - {"M15"})])
    if quelle == "csv":
        zeitzone = cfg["daten"].get("server_zeitzone") or None
        versatz = cfg["daten"].get("server_versatz_stunden")
        gesehen: list[str] = []
        geplant: list[tuple[Any, str, str]] = []
        for datei in sorted(ordner.glob("*.csv")):
            gesehen.append(datei.name)
            try:
                symbol, zeitrahmen = zerlege_dateiname(datei)
            except ValueError as exc:
                grund = f"CSV-Ordner {ordner}: {exc}"
                db.ereignis("fehler", "Daten", grund)
                raise DatenFehler(
                    f"{grund} Es werden keine Kerzen importiert."
                ) from exc
            if zeitrahmen not in gebraucht:
                # Gebraucht werden M15 (Paper) und der Richter-Zeitrahmen; alles
                # andere als M15 abzulegen würde Zeitrahmen und Kennzahlen verfälschen.
                db.ereignis(
                    "warnung", "Daten",
                    f"{datei.name}: {zeitrahmen} übersprungen — gebraucht werden "
                    f"{zeitraeume}",
                )
                continue
            geplant.append((datei, symbol, zeitrahmen))

        # Vor dem ersten Schreibvorgang prüfen: Eine fehlende Zeitrahmen-Datei
        # darf keine bereits importierten Reihen als Teilimport zurücklassen.
        vorhanden = {(symbol, zeitrahmen) for _, symbol, zeitrahmen in geplant}
        fehlend = [
            f"{symbol} {zeitrahmen}"
            for symbol in sorted({symbol for symbol, _ in vorhanden})
            for zeitrahmen in sorted(gebraucht)
            if (symbol, zeitrahmen) not in vorhanden
        ]
        if fehlend:
            grund = (
                f"Unvollständige CSV-Quelle in {ordner}: Für "
                f"{', '.join(fehlend)} fehlen Kerzen; gebraucht werden "
                f"{zeitraeume}. Es werden keine "
                "synthetischen Kerzen erzeugt."
            )
            db.ereignis("fehler", "Daten", grund)
            raise DatenFehler(grund)

        importiert: list[ImportErgebnis] = []
        try:
            # Alle Dateien laufen in einer gemeinsamen Transaktion. Erst die
            # abschließende Reihenprüfung setzt den Quellzustand; jeder Fehler
            # rollt sämtliche Dateien zurück, statt einen Teilimport zu lassen.
            with db.conn() as c:
                for datei, symbol, zeitrahmen in geplant:
                    try:
                        ergebnis = importiere_datei(
                            db, datei, symbol, zeitrahmen,
                            daten_cfg=cfg["daten"], zeitzone=zeitzone,
                            versatz=versatz,
                            c=c)
                    except (OSError, ValueError, ParallelerImport) as exc:
                        raise DatenFehler(f"{datei.name}: {exc}") from exc
                    symbole.append(symbol)
                    if not ergebnis.uebersprungen:
                        importiert.append(ergebnis)

                if symbole:
                    fehlend = [
                        f"{symbol} {zeitrahmen}"
                        for symbol in sorted(set(symbole))
                        for zeitrahmen in sorted(gebraucht)
                        if not db.hat_kerzen(symbol, zeitrahmen, c=c)
                    ]
                    if fehlend:
                        raise DatenFehler(
                            f"Unvollständige CSV-Quelle in {ordner}: Für "
                            f"{', '.join(fehlend)} fehlen Kerzen; gebraucht werden "
                            f"{zeitraeume}. Es werden keine "
                            "synthetischen Kerzen erzeugt."
                        )
                    if frisch or max_alter_stunden is not None:
                        # Das Gate gilt für die zusammengeführte Reihe, nicht für
                        # jede Datei: Ein alter, bereits importierter Block darf
                        # eine frische Datei nicht blockieren.
                        for symbol in sorted(set(symbole)):
                            for tf in sorted(gebraucht):
                                juengste = db.juengste_kerze(symbol, tf, c=c)
                                if juengste is None:
                                    continue
                                kennzahl = frische_kennzahl(
                                    juengste, cfg["daten"], tf,
                                    max_alter_stunden=max_alter_stunden)
                                if kennzahl and not kennzahl["frisch"]:
                                    raise DatenFehler(
                                        f"{symbol} {tf}: {frische_text(kennzahl)} — "
                                        "Daten veraltet; Import abgelehnt.")
                    db.zustand_setzen("datenquelle", "csv", c=c)
        except DatenFehler as exc:
            db.ereignis("fehler", "Daten", str(exc))
            raise

        for ergebnis in importiert:
            db.ereignis("info", "Daten",
                        f"{ergebnis.datei}: {ergebnis.kerzen} Kerzen importiert")
        for symbol, zeitrahmen in sorted(
                {(ergebnis.symbol, ergebnis.zeitrahmen)
                 for ergebnis in importiert}):
            aktualisiere_datenakte_nach_import(db, cfg, symbol, zeitrahmen)
        try:
            letzte = {(zeile["symbol"], zeile["zeitrahmen"]): zeile["juengste"]
                      for zeile in db.kerzen_uebersicht()}
            for symbol in sorted(set(symbole)):
                for tf in sorted(gebraucht):
                    juengste = letzte.get((symbol, tf))
                    if juengste is None:
                        continue
                    kennzahl = frische_kennzahl(
                        juengste, cfg["daten"], tf,
                        max_alter_stunden=max_alter_stunden)
                    if kennzahl and not kennzahl["frisch"]:
                        db.ereignis(
                            "warnung", "Daten",
                            f"{symbol} {tf}: {frische_text(kennzahl)}",
                        )
        except Exception as exc:  # noqa: BLE001 - Frische ist nur eine Warnung
            db.ereignis("warnung", "Daten", f"Frischeprüfung nicht möglich: {exc}")
        if symbole:
            return sorted(set(symbole)), "csv"
        if not gesehen:
            # Ein leerer, aber ausdrücklich als CSV-Quelle konfigurierter Ordner
            # darf nicht still synthetische Kerzen erzeugen. Ein vorhandener
            # Datenbestand bleibt nutzbar; sonst ist die Quelle nicht verfügbar.
            vorhanden = db.symbole()
            if vorhanden:
                db.ereignis(
                    "warnung", "Daten",
                    f"Keine CSV-Datei in {ordner}; verwende vorhandene Datenbankkerzen.",
                )
                return vorhanden, str(db.zustand("datenquelle", "datenbank"))
            grund = (
                f"Keine CSV-Datei in {ordner}, obwohl die Datenquelle \"csv\" "
                "gewählt ist. Es werden keine synthetischen Kerzen erzeugt."
            )
            db.ereignis("fehler", "Daten", grund)
            raise DatenFehler(grund)
        # Eine bestückte Quelle, die nichts Verwertbares liefert, darf nicht
        # still auf synthetische Kerzen ausweichen.
        grund = (
            f"Keine verwendbare CSV in {ordner}: {len(gesehen)} Datei(en) "
            f"({', '.join(sorted(gesehen)[:5])}); gebraucht werden "
            f"{zeitraeume}. Keine davon liefert einen "
            "gebrauchten Zeitrahmen, oder alle sind fehlerhaft. Es werden keine "
            "synthetischen Kerzen erzeugt."
        )
        db.ereignis("fehler", "Daten", grund)
        raise DatenFehler(grund)

    if db.symbole():
        # Herkunft der vorhandenen Kerzen — entscheidet über den Dashboard-Modus
        return db.symbole(), str(db.zustand("datenquelle", "datenbank"))

    for i, symbol in enumerate(SYMBOLE_STANDARD):
        for zeitrahmen in sorted(gebraucht):
            df = synthetische_kerzen(symbol, kerzen=12000, seed=7 + i * 13,
                                     timeframe_minuten=ZEITRAHMEN_MINUTEN[zeitrahmen])
            db.kerzen_speichern_df(symbol, zeitrahmen, df)
        symbole.append(symbol)
    db.zustand_setzen("datenquelle", "synthetisch")
    db.ereignis("warnung", "Daten", "Synthetische Kerzen erzeugt — keine Aussage über echte Märkte")
    return symbole, "synthetisch"


def _stop_fuer_plan(signale: Any, kurs: float, atr_wert: float,
                    grenzen: RisikoGrenzen) -> tuple[float, str]:
    """Stop und Quelle für den Auftragsentwurf des Laufs.

    Der Entwurf läuft auf dem Richter-Zeitrahmen. Liefert die ausgewählte
    Strategie einen Signalplan mit gültigem Stop, gilt dieser für Grösse und
    Begründung; sonst bleibt es beim bisherigen ATR-Stop. Der M15-Paper-Takt
    liest den Entwurf nicht und setzt seinen Stop weiterhin selbst.
    """
    if isinstance(signale, Signalplan) and signale.stop is not None:
        wert = float(signale.stop[-1])
        if math.isfinite(wert) and 0 < wert < kurs:
            return wert, "Signalplan"
    if atr_wert > 0:
        return (kurs - grenzen.atr_stop_multiple * atr_wert,
                f"{grenzen.atr_stop_multiple} × ATR")
    return 0.0, ""


def _bericht_abschliessen(
    db: Facts,
    *,
    bericht: dict[str, Any],
    bericht_pfad: str,
    bericht_modus: str,
    datenquelle: str,
    qualitaet: list[dict[str, Any]],
    plan: list[dict[str, Any]],
    fehler: list[str],
    markt: dict[str, Any],
    agenten: list[dict[str, Any]],
    konferenz: dict[str, Any] | None,
    spider: Any,
    spider_ergebnis: dict[str, Any] | None,
    start: float,
) -> dict[str, Any]:
    """Gemeinsamer Abschluss für normalen und datengestoppten Lauf."""
    bericht["markt"] = markt
    bericht["agenten"] = agenten
    bericht["konferenz"] = konferenz
    bericht["spider"] = spider
    bericht["dauer_sekunden"] = round(time.perf_counter() - start, 2)
    db.zustand_setzen("bericht_basis", {
        "modus": bericht_modus, "datenquelle": datenquelle, "qualitaet": qualitaet,
        "plan": plan, "fehler": fehler, "agenten": agenten,
        "konferenz": konferenz, "markt": markt,
    })
    if spider_ergebnis is not None:
        db.zustand_setzen("spider_letzter_lauf", spider_ergebnis)
    schreibe_bericht(bericht, bericht_pfad)
    db.zustand_setzen("letzter_lauf", {"zeit": jetzt(), "modus": bericht_modus,
                                       "dauer": bericht["dauer_sekunden"]})
    return bericht


def lauf(
    cfg_pfad: str = "config.toml",
    modus: str = "backtest",
    quelle: str | None = None,
    bericht_pfad: str = "dashboard.json",
    mit_agenten: bool = True,
    mit_konferenz: bool = True,
    mit_spider: bool = False,
    frisch: bool = False,
    max_alter_stunden: float | None = None,
    mt5_leser: Any = None,
) -> dict[str, Any]:
    start = time.perf_counter()
    lauf_id = jetzt()
    cfg = load_config(cfg_pfad)
    db = Facts(cfg.db_pfad)
    grenzen = RisikoGrenzen.aus_config(cfg)
    vault = Vault(cfg.vault_ordner)
    fehler: list[str] = []
    # Einmal je Lauf laden: Die Selbstlernschleife wirkt nur als Rangfolge
    # unter bereits bestandenen Kandidaten.
    from .company.learning import gewichte as lernen_gewichte
    from .company.learning import neutralgewicht as lernen_neutralgewicht

    strategie_gewichte = lernen_gewichte(cfg.db_pfad)
    neutral_gewicht = lernen_neutralgewicht(strategie_gewichte)

    zeitrahmen = cfg.richter_zeitrahmen
    # Sharpe und Mindestkerzen skalieren mit dem Raster; die Basis gilt für M15.
    urteil_cfg = cfg.fuer_zeitrahmen(zeitrahmen)
    if zeitrahmen != "M15":
        db.ereignis("info", "Daten",
                    f"Richter bewertet {zeitrahmen}; der Paper-Takt liest weiterhin M15")

    symbole, datenquelle = sicherstellen_daten(
        cfg, db, quelle, frisch=frisch, max_alter_stunden=max_alter_stunden)
    qualitaet: list[dict[str, Any]] = []
    daten: dict[str, pd.DataFrame] = {}
    fingerabdruecke: dict[str, dict[str, Any]] = {}
    lauf_commit = code_commit()
    lauf_config = config_hash_fuer_lauf(cfg)

    for symbol in symbole:
        df, gate = lade_freie_reihe(db, cfg, symbol, zeitrahmen)
        if df is None:
            grund = daten_gate_grund(gate)
            text = f"{symbol} {zeitrahmen}: Daten-Gate gesperrt — {grund}"
            akte = gate.get("akte") or {}
            qualitaet.append({
                "symbol": symbol, "ok": False,
                "kerzen": int(akte.get("kerzen") or 0),
                "von": akte.get("von"), "bis": akte.get("bis"),
                "fehler": [f"Daten-Gate gesperrt: {grund}"],
                "warnungen": [], "jahre": {},
                "gate": gate,
            })
            db.ereignis("fehler", "Daten", text)
            fehler.append(text)
            vault.notiz("fehler", f"Datenfehler {symbol}", f"- {text}",
                        tags=["daten", "fehler", "gate"])
            continue
        daten[symbol] = df
        fingerabdruecke[symbol] = fingerabdruck_aus_df(df, symbol, zeitrahmen)
        q = pruefe_daten(df, symbol, cfg, timeframe=zeitrahmen)
        eintrag = q.als_dict()
        eintrag["gate"] = gate
        qualitaet.append(eintrag)
        if not q.ok:
            db.ereignis("fehler", "Daten", f"{symbol}: {'; '.join(q.fehler)}")
            fehler.append(f"{symbol}: {'; '.join(q.fehler)}")
            vault.notiz("fehler", f"Datenfehler {symbol}",
                        "\n".join(f"- {f}" for f in q.fehler), tags=["daten", "fehler"])

    # Datenfehler stoppen im Paper-Modus den Handel (Sicherheitsgrenzen).
    # Danach wird der Lauf sofort beendet: keine Research, kein Holdout, keine
    # Auswahländerung, kein Plan und keine Agenten; die bestehende Auswahl
    # bleibt unangetastet.
    if modus == "paper" and fehler:
        db.zustand_setzen("risiko_stopp", {"grund": "Datenfehler: " + fehler[0],
                                           "seit": jetzt(), "drawdown_pct": 0.0,
                                           "tagesverlust_pct": 0.0})
        db.ereignis("fehler", "Risiko", "Handelsstopp wegen Datenfehlern")
        bericht_modus = (
            "simulation" if (datenquelle == "synthetisch" and modus != "paper") else modus
        )
        db.zustand_setzen("letzter_lauf_id", lauf_id)
        markt = markt_uebersicht(daten)
        bericht = baue_bericht(cfg, db, modus=bericht_modus, datenquelle=datenquelle,
                               qualitaet=qualitaet, plan=[], fehler=fehler)
        bericht = _bericht_abschliessen(
            db, bericht=bericht, bericht_pfad=bericht_pfad,
            bericht_modus=bericht_modus, datenquelle=datenquelle,
            qualitaet=qualitaet, plan=[], fehler=fehler, markt=markt,
            agenten=[], konferenz=None,
            spider=db.zustand("spider_letzter_lauf", {}),
            spider_ergebnis=None, start=start,
        )
        db.ereignis("info", "Engine", f"Lauf beendet in {bericht['dauer_sekunden']} s "
                                      "(Datenfehler, 0 Prüfungen, Auswahl unverändert)")
        return bericht

    # ---------- Research + Richter: rollierender Walk-Forward ----------
    roh: dict[str, list[tuple[Any, Any]]] = {}
    for symbol, df in daten.items():
        if len(df) < int(urteil_cfg["daten"]["min_kerzen"]):
            continue
        for strategie in strategien(cfg, zeitrahmen=zeitrahmen).values():
            try:
                u = beurteile_walk_forward(df, symbol, strategie, urteil_cfg, grenzen)
            except Exception as exc:
                db.ereignis("fehler", "Richter", f"{symbol} {strategie.name}: {exc}")
                fehler.append(f"{symbol} {strategie.name}: {exc}")
                continue
            roh.setdefault(symbol, []).append((u, strategie))

    # Der Holdout wird nur für den besten Walk-Forward-Kandidaten je Symbol geöffnet.
    # Das Protokoll schreibt jede Öffnung sofort; die Validierungs-ID wird nach
    # dem Speichern nachgetragen.
    holdout_protokoll = HoldoutProtokoll(db, lauf_id, "pipeline", fingerabdruecke)
    beste_urteile: dict[str, Any] = {}
    for symbol, kandidaten in roh.items():
        bestanden = [(u, s) for u, s in kandidaten if u.urteil == "bestanden"]
        if not bestanden:
            continue
        # Ohne gespeichertes Gewicht gilt das mittlere Gewicht (bei N
        # Strategien 1/N); Richter, Holdout und Risikogrenzen bleiben
        # unverändert.
        bester, strategie = max(
            bestanden,
            key=lambda paar: (
                strategie_gewichte.get(paar[1].name, neutral_gewicht),
                ((paar[0].out_of_sample or {}).get("profit_factor") or 0.0),
                ((paar[0].out_of_sample or {}).get("netto") or 0.0),
            ),
        )
        try:
            pruefe_holdout(bester, daten[symbol], strategie, urteil_cfg, grenzen,
                           protokoll=holdout_protokoll)
        except Exception as exc:
            bester.urteil = "abgelehnt"
            bester.gruende.append(f"Versiegelter Holdout konnte nicht geprüft werden: {exc}")
            db.ereignis("fehler", "Richter", f"{symbol} Holdout: {exc}")
            fehler.append(f"{symbol} Holdout: {exc}")
        if bester.urteil == "bestanden":
            beste_urteile[symbol] = bester
        for u, _ in bestanden:
            if u is bester:
                continue
            u.urteil = "abgelehnt"
            u.gruende.append(
                "Nicht die beste Walk-Forward-Leistung — der versiegelte Holdout "
                "wird nur für den besten Kandidaten je Symbol geöffnet."
            )

    # Ohne neue Freigabe darf keine alte Auswahl weiterlaufen — auch nicht für
    # Symbole, die mangels Daten gar nicht erst geprüft werden konnten.
    for symbol in symbole:
        if symbol not in beste_urteile:
            db.auswahl_loeschen(symbol)

    urteil_liste: list[dict[str, Any]] = []
    beste: dict[str, dict[str, Any]] = {}
    for symbol, liste in roh.items():
        for u, strategie in liste:
            d = u.als_dict()
            pruefpass = Pruefpass.aus_teilen(
                fingerabdruecke.get(symbol, {}), lauf_config, lauf_commit,
                strategie_version(strategie),
            ).als_dict()
            vid = db.validierung_speichern(
                symbol, strategie.name, u.schluessel, u.parameter, u.urteil,
                strategie.beschreibung, d, u.trades, lauf=lauf_id,
                zeitrahmen=cfg.richter_zeitrahmen, pruefpass=pruefpass,
            )
            d["validierung_id"] = vid
            # S1: Jede gespeicherte Bewertung wird im Urteilszeitpunkt
            # eingefroren. Ohne gewählten Parameter entsteht ein Eintrag mit
            # Status ohne_parameter; er wird nicht vorwärts ausgewertet.
            # Ein Fehler hier darf den Handelslauf nicht ändern; er bleibt eine
            # Warnung und das Schattenbuch meldet den Kandidaten als fehlend.
            try:
                schattenbuch.friere_ein(
                    db, validierung_id=vid, symbol=symbol,
                    strategie=strategie.name, parameter=u.parameter,
                    urteil=u.urteil, pruefpass=pruefpass,
                    zeitrahmen=cfg.richter_zeitrahmen,
                )
            except Exception as exc:  # noqa: BLE001 - Schattenbuch ist beobachtend
                db.ereignis(
                    "warnung", "Schattenbuch",
                    f"{symbol} {strategie.name}: {exc}",
                )
            if u.holdout_zugriff_id:
                try:
                    holdout_protokoll.verknuepfe(u.holdout_zugriff_id, vid)
                except Exception as exc:
                    db.ereignis("fehler", "Richter",
                                f"{symbol} Holdout-Protokoll: {exc}")
                    fehler.append(f"{symbol} Holdout-Protokoll: {exc}")
            urteil_liste.append(d)
            if beste_urteile.get(symbol) is u:
                beste[symbol] = d
            if u.urteil == "bestanden":
                db.ereignis("info", "Richter",
                            f"{symbol} {strategie.name} bestanden (PF Walk-Forward "
                            f"{(u.out_of_sample.get('profit_factor') or 0):.2f}, Holdout "
                            f"{(u.holdout.get('kennzahlen') or {}).get('profit_factor') or 0:.2f})")
                vault.notiz(
                    "validierungen", f"{symbol} {strategie.name} {u.schluessel}",
                    f"**Urteil:** bestanden\n\n**Parameter:** `{u.parameter}`\n\n"
                    f"**Walk-Forward-Fenster:** {u.walk_forward_bestanden * 100:.0f} % profitabel\n\n"
                    f"**Profit Factor Walk-Forward:** {u.out_of_sample.get('profit_factor')}\n\n"
                    f"**Profit Factor Holdout:** {(u.holdout.get('kennzahlen') or {}).get('profit_factor')}\n\n"
                    f"**Trades Walk-Forward:** {len(u.trades)}\n\n**Zeit im Markt:** "
                    f"{u.gesamt.get('zeit_im_markt_pct')} %",
                    tags=["validierung", "bestanden", symbol.lower(), strategie.name, "holdout"],
                )
            elif u.urteil == "abgelehnt":
                vault.notiz(
                    "validierungen", f"Abgelehnt {symbol} {strategie.name} {u.schluessel}",
                    "**Gründe:**\n" + "\n".join(f"- {g}" for g in u.gruende),
                    tags=["validierung", "abgelehnt", symbol.lower(), strategie.name],
                )

    for symbol, d in beste.items():
        db.auswahl_setzen(symbol, d["schluessel"], int(d["validierung_id"]))

    # ---------- Risiko + Plan ----------
    manager = Risikomanager(grenzen)
    konto_row = db.letztes_konto()
    equity = float(konto_row["equity"]) if konto_row else cfg.start_kapital
    hoechst = float(konto_row["hoechststand"]) if konto_row else cfg.start_kapital
    offene = [{"menge": float(p["menge"]), "kurs": float(p["einstieg"])}
              for p in db.positionen()]
    konto = KontoZustand(equity=equity, cash=equity, hoechststand=max(hoechst, equity),
                         tagesstart_equity=equity, positionen=offene)

    plan: list[dict[str, Any]] = []
    for symbol, d in beste.items():
        df = daten.get(symbol)
        if df is None or len(df) < 60:
            continue
        strat = strategien(cfg, zeitrahmen=zeitrahmen).get(d["strategie"])
        if strat is None:
            continue
        signale = strat.signale(df, d["parameter"])
        signal = signale[-1]
        kurs = float(df["close"].iloc[-1])

        if signal > 0:
            atr_wert = float(atr(df, 14).iloc[-1] or 0.0)
            stop, stop_quelle = _stop_fuer_plan(signale, kurs, atr_wert, grenzen)
            menge = positionsgroesse(equity, equity, kurs, stop, grenzen)
            order = Order(symbol=symbol, aktion="kaufen", menge=menge, kurs=kurs,
                          strategie=d["schluessel"], stop=stop)
            # Klumpenrisiko: Korrelation des geplanten Symbols zu offenen Positionen
            offene_symbole = [p["symbol"] for p in db.positionen()]
            k = korrelation_max(symbol, daten, offene_symbole, grenzen.correlation_lookback)
            pruefung = manager.pruefe(order, replace(konto, letzte_korrelation=k)
                                      if k is not None else konto)
            status = "Probelauf (keine Order gesendet)" if pruefung.genehmigt else \
                "vom Risiko abgelehnt"
            gruende = list(pruefung.gruende)
            if stop:
                gruende.append(f"Stop bei {stop:.5f} ({stop_quelle})")
            plan.append({
                "symbol": symbol, "aktion": "kaufen", "menge": menge, "kurs": round(kurs, 5),
                "strategie": d["schluessel"], "status": status,
                "genehmigt": pruefung.genehmigt, "gruende": gruende,
            })
            db.entscheid_speichern(symbol, "kaufen", menge, kurs, d["schluessel"], status,
                                   pruefung.genehmigt, pruefung.gruende)
        else:
            plan.append({
                "symbol": symbol, "aktion": "halten", "menge": 0, "kurs": round(kurs, 5),
                "strategie": d["schluessel"], "status": "keine Aktion (kein Signal)",
                "genehmigt": True, "gruende": ["Signal der ausgewählten Strategie ist neutral"],
            })

    # ---------- Marktbild für die Weltkugel ----------
    markt = markt_uebersicht(daten)

    # ---------- Spider (optional, Netzwerk) ----------
    spider_ergebnis: dict[str, Any] | None = None
    if mit_spider:
        from .spider import Spider

        try:
            spider_ergebnis = Spider(cfg, db, vault).lauf()
        except Exception as exc:
            db.ereignis("fehler", "Spider", f"Recherche fehlgeschlagen: {exc}")
            fehler.append(f"Spider: {exc}")

    # ---------- Intelligence: Weiterleitung, Aufträge, Lernschleife ----------
    intel_ergebnis: dict[str, Any] = {}
    try:
        netz = IntelNetz(cfg, db, vault)
        intel_ergebnis = netz.verarbeite((spider_ergebnis or {}).get("neue_ids") or [], markt=markt)
        intel_ergebnis.update(netz.lernschleife(markt=markt))
        intel_ergebnis["hypothesen"] = netz.hypothesen_aus_lage(markt=markt)
    except Exception as exc:
        db.ereignis("fehler", "Intel", f"Intelligence fehlgeschlagen: {exc}")
        fehler.append(f"Intel: {exc}")

    # Synthetische Kurse sind keine Marktaussage: Dashboard zeigt dann SIMULATION.
    bericht_modus = "simulation" if (datenquelle == "synthetisch" and modus != "paper") else modus
    db.zustand_setzen("letzter_lauf_id", lauf_id)

    # ---------- Agenten + Konferenz ----------
    ctx = {
        "cfg": cfg, "grenzen": grenzen, "validierungen": urteil_liste,
        "qualitaet": qualitaet,
        "konto": {"equity": equity, "positionen": len(offene),
                  "drawdown_pct": konto.drawdown_pct},
        "plan": plan, "modus": modus, "db": db, "markt": markt,
        "intel": intel_ergebnis,
        "bericht": baue_bericht(cfg, db, modus=bericht_modus, datenquelle=datenquelle,
                                qualitaet=qualitaet, plan=plan, fehler=fehler),
    }
    agenten_ergebnisse: list[dict[str, Any]] = []
    protokoll: dict[str, Any] | None = None
    if mit_agenten:
        try:
            agenten_ergebnisse = agenten.lauf(db, ctx)
        except Exception as exc:  # Agenten dürfen den Lauf nie abbrechen
            db.ereignis("fehler", "Agenten", f"Agentenlauf fehlgeschlagen: {exc}")
            fehler.append(f"Agentenlauf: {exc}")
    if mit_konferenz:
        try:
            protokoll = agenten.konferenz(db, ctx)
        except Exception as exc:
            db.ereignis("fehler", "Konferenz", f"Konferenz fehlgeschlagen: {exc}")
            fehler.append(f"Konferenz: {exc}")

    # Selbstlernschleife: Gewichte aus geschlossenen echten Trades des
    # MT5-Demo-Kontos aktualisieren (nur lesend). Ein Fehler hier darf den
    # Handelslauf nicht verändern, wird aber im Bericht und als Ereignis
    # sichtbar protokolliert.
    selbstlernen: dict[str, Any] | None = None
    try:
        from .company.learning import aktualisiere as lernen_aktualisieren
        from .mt5_konto import hole_mt5_block

        mt5_block = hole_mt5_block(cfg, leser=mt5_leser)
        selbstlernen = lernen_aktualisieren(cfg.db_pfad, mt5_block=mt5_block)
    except Exception as exc:
        db.ereignis("fehler", "Lernen", f"Selbstlernschleife fehlgeschlagen: {exc}")
        fehler.append(f"Lernen: {exc}")

    bericht = ctx["bericht"]
    bericht["ereignisse"] = [
        {"zeit": r["zeit"], "stufe": r["stufe"], "quelle": r["quelle"], "text": r["text"]}
        for r in db.ereignisse(40)
    ]
    bericht["fehler"] = fehler
    if selbstlernen is not None:
        bericht["selbstlernen"] = {
            "data_state": selbstlernen["data_state"],
            "strategien": len(selbstlernen["strategien"]),
            "trades": int(
                (selbstlernen.get("echte_trades") or {}).get("anzahl") or 0
            ),
            "validierungen": selbstlernen["quellen"]["validierungen"],
            "hinweis": selbstlernen["hinweis"],
        }
    bericht = _bericht_abschliessen(
        db, bericht=bericht, bericht_pfad=bericht_pfad,
        bericht_modus=bericht_modus, datenquelle=datenquelle,
        qualitaet=qualitaet, plan=plan, fehler=fehler, markt=markt,
        agenten=agenten_ergebnisse, konferenz=protokoll,
        spider=spider_ergebnis or db.zustand("spider_letzter_lauf", {}),
        spider_ergebnis=spider_ergebnis, start=start,
    )
    db.ereignis("info", "Engine", f"Lauf beendet in {bericht['dauer_sekunden']} s "
                                  f"({len(urteil_liste)} Prüfungen, {len(beste)} ausgewählt)")
    return bericht
