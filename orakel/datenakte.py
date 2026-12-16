"""Datenakte und Daten-Gate je Symbol und Zeitrahmen.

Die Datenakte hält den Prüfstand einer Kerzenreihe fest: Symbol, Zeitrahmen,
Kerzen-Hash, Qualitätsblock nach ``pruefe_daten``, die angewandten Regeln aus
``[daten]`` und die Importquellen aus dem Ledger. Das Gate gibt eine Reihe nur
frei, wenn eine Akte vorhanden ist, sie zum aktuellen Datenstand und zu den
aktuellen Regeln passt und die Qualitätsprüfung bestanden wurde.

Das Modul ist additiv: Es ändert keine Risiko-, Paper- oder Order-Regel, legt
keine Orders an und verwendet keine Zugangsdaten. Warnungen aus
``pruefe_daten`` (etwa eine alte jüngste Kerze, Lücken oder Kurssprünge)
sperren nicht, weil die bestehenden Datenregeln sie ebenfalls nur als Warnung
führen. Die Frischeregeln des Paper-Takts bleiben unverändert.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from .config import Config
from .evidenz import fingerabdruck_aus_df
from .kern.data import (
    ZEITRAHMEN,
    df_aus_bloecken,
    frische_grenze_stunden,
    frische_kennzahl,
    kerzen_minimum,
    pruefe_daten,
)
from .kern.db import Facts

DATENAKTE_SCHEMA = "datenakte.v1"
DATEN_GATE_SCHEMA = "daten-gate.v1"
STATUS_FREI = "frei"
STATUS_GESPERRT = "gesperrt"

LOGGER = logging.getLogger(__name__)


def normalisiere(symbol: Any, zeitrahmen: Any) -> tuple[str, str]:
    """Symbol und Zeitrahmen in der Form der Datenbank."""
    sym = str(symbol or "").strip().upper()
    tf = str(zeitrahmen or "").strip().upper()
    if not sym:
        raise ValueError("Symbol fehlt.")
    if tf not in ZEITRAHMEN:
        raise ValueError(f"Unbekannter Zeitrahmen: {zeitrahmen}")
    return sym, tf


def daten_regeln(cfg: Config, zeitrahmen: str) -> dict[str, Any]:
    """Die Regeln, mit denen ``pruefe_daten`` diese Reihe bewertet."""
    _, tf = normalisiere("X", zeitrahmen)
    grenzen = cfg["daten"]
    min_kerzen = int(grenzen["min_kerzen"])
    return {
        "min_kerzen": min_kerzen,
        "mindest_kerzen": kerzen_minimum(min_kerzen, tf),
        "max_luecke_pct": float(grenzen["max_luecke_pct"]),
        "max_sprung_pct": float(grenzen["max_sprung_pct"]),
        "max_alter_stunden": round(frische_grenze_stunden(grenzen, tf), 6),
    }


def regeln_hash(regeln: dict[str, Any]) -> str:
    """SHA-256 über die Regeln in kanonischer JSON-Form."""
    text = json.dumps(regeln, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def daten_hash(df: pd.DataFrame, symbol: str, zeitrahmen: str) -> str:
    """Inhaltshash der Kerzenreihe im Evidenz-Schema."""
    sym, tf = normalisiere(symbol, zeitrahmen)
    return str(fingerabdruck_aus_df(df, sym, tf)["daten_fingerabdruck"])


def _iso_zeit(wert: Any) -> str:
    stamp = pd.Timestamp(wert) if wert is not None else pd.Timestamp(
        datetime.now(timezone.utc)
    )
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.isoformat(timespec="seconds")


def _importe_fuer(db: Facts, symbol: str, zeitrahmen: str) -> list[dict[str, Any]]:
    """Ledger-Buchungen, die zu genau diesem Paar gehören."""
    eintraege: list[dict[str, Any]] = []
    for zeile in db.datenimporte():
        if (str(zeile["symbol"]).upper() != symbol
                or str(zeile["zeitrahmen"]).upper() != zeitrahmen):
            continue
        eintraege.append({
            "sha256": str(zeile["sha256"]),
            "datei": str(zeile["datei"]),
            "zeitzone": str(zeile["zeitzone"]),
            "versatz": str(zeile["versatz"]),
            "kerzen": int(zeile["kerzen"]),
            "von": str(zeile["von"]),
            "bis": str(zeile["bis"]),
            "importiert_am": str(zeile["importiert_am"]),
        })
    return eintraege


def _lade_reihe(db: Facts, symbol: str, zeitrahmen: str) -> pd.DataFrame:
    return df_aus_bloecken(db.kerzen_bloecke(symbol, zeitrahmen))


def _baue_akte(
    db: Facts, cfg: Config, symbol: str, zeitrahmen: str, df: pd.DataFrame, *,
    jetzt: Any = None, quelle: str | None = None,
) -> dict[str, Any]:
    q = pruefe_daten(df, symbol, cfg, timeframe=zeitrahmen, jetzt=jetzt)
    regeln = daten_regeln(cfg, zeitrahmen)
    frische = (
        frische_kennzahl(df["ts"].iloc[-1], cfg["daten"], zeitrahmen, jetzt=jetzt)
        if not df.empty else None
    )
    quelle_text = str(
        quelle if quelle is not None else (db.zustand("datenquelle", "") or "")
    ).strip() or "unbekannt"
    return {
        "schema": DATENAKTE_SCHEMA,
        "symbol": symbol,
        "zeitrahmen": zeitrahmen,
        "erstellt_am": _iso_zeit(jetzt),
        "status": STATUS_FREI if q.ok else STATUS_GESPERRT,
        "quelle": quelle_text,
        "daten_hash": daten_hash(df, symbol, zeitrahmen),
        "kerzen": int(q.kerzen),
        "von": q.von,
        "bis": q.bis,
        "frische": frische,
        "qualitaet": q.als_dict(),
        "regeln": regeln,
        "regeln_hash": regeln_hash(regeln),
        "importe": _importe_fuer(db, symbol, zeitrahmen),
    }


def _speichere_akte(db: Facts, symbol: str, zeitrahmen: str, akte: dict[str, Any]) -> dict[str, Any]:
    db.datenakte_speichern(akte)
    gespeichert = db.datenakte(symbol, zeitrahmen)
    return gespeichert if gespeichert is not None else akte


def erstelle_datenakte(
    db: Facts, cfg: Config, symbol: str, zeitrahmen: str, *,
    jetzt: Any = None, quelle: str | None = None,
) -> dict[str, Any]:
    """Prüft eine Kerzenreihe und speichert ihre Datenakte in SQLite."""
    sym, tf = normalisiere(symbol, zeitrahmen)
    df = _lade_reihe(db, sym, tf)
    akte = _baue_akte(db, cfg, sym, tf, df, jetzt=jetzt, quelle=quelle)
    return _speichere_akte(db, sym, tf, akte)


def aktualisiere_datenakte_nach_import(
    db: Facts, cfg: Config, symbol: str, zeitrahmen: str, *,
    jetzt: Any = None,
) -> dict[str, Any]:
    """Baut die Datenakte nach einem erfolgreichen Import automatisch neu.

    Der Import ist an dieser Stelle bereits gebucht. Die Akte wird mit dem
    neuen Kerzenstand, den Regeln und den Importbuchungen gespeichert und
    ersetzt die alte Zeile desselben Paars. Die Qualitätsprüfung bleibt
    unverändert: Ein Befund sperrt das Paar weiterhin, statt es freizugeben.
    Das Ergebnis wird als Ereignis protokolliert, damit ein gesperrtes Paar
    einen nachvollziehbaren Grund hat.
    """
    akte = erstelle_datenakte(db, cfg, symbol, zeitrahmen, jetzt=jetzt)
    if akte.get("status") == STATUS_FREI:
        text = (
            f"Datenakte {akte['symbol']} {akte['zeitrahmen']} "
            "nach Import neu gebaut: frei"
        )
        stufe = "info"
    else:
        qualitaet = akte.get("qualitaet")
        fehler = qualitaet.get("fehler") if isinstance(qualitaet, dict) else None
        gruende = [str(f) for f in fehler] if isinstance(fehler, list) else []
        grund = "; ".join(gruende) if gruende else "Status gesperrt"
        text = (
            f"Datenakte {akte['symbol']} {akte['zeitrahmen']} "
            f"nach Import neu gebaut: gesperrt ({grund})"
        )
        stufe = "warnung"
    try:
        db.ereignis(stufe, "Daten", text)
    except Exception:  # noqa: BLE001 - die Akte ist bereits gespeichert
        LOGGER.exception("Datenakte-Ereignis konnte nicht geschrieben werden")
    return akte


def _ergebnis(
    symbol: str, zeitrahmen: str, frei: bool,
    gruende: list[dict[str, str]], akte: dict[str, Any] | None,
    daten_hash_wert: str | None, regeln_hash_wert: str,
    jetzt: Any,
) -> dict[str, Any]:
    return {
        "schema": DATEN_GATE_SCHEMA,
        "symbol": symbol,
        "zeitrahmen": zeitrahmen,
        "frei": frei,
        "status": STATUS_FREI if frei else STATUS_GESPERRT,
        "geprueft_am": _iso_zeit(jetzt),
        "daten_hash": daten_hash_wert,
        "regeln_hash": regeln_hash_wert,
        "gruende": gruende,
        "akte": akte,
    }


def _gate_berechnen(
    db: Facts, cfg: Config, symbol: str, zeitrahmen: str, *,
    jetzt: Any = None, aktualisiere: bool = False,
) -> tuple[dict[str, Any], pd.DataFrame | None]:
    """Prüft das Gate und hält die dabei geladene Kerzenreihe fest."""
    sym, tf = normalisiere(symbol, zeitrahmen)
    regeln_aktuell = daten_regeln(cfg, tf)
    regeln_hash_aktuell = regeln_hash(regeln_aktuell)
    df: pd.DataFrame | None = None
    akte: dict[str, Any] | None = None
    if aktualisiere:
        df = _lade_reihe(db, sym, tf)
        akte = _baue_akte(db, cfg, sym, tf, df, jetzt=jetzt)
        _speichere_akte(db, sym, tf, akte)
    try:
        akte = db.datenakte(sym, tf)
    except (ValueError, TypeError) as fehler:
        return (_ergebnis(
            sym, tf, False,
            [{"code": "akte_ungueltig", "text": str(fehler)}],
            None, None, regeln_hash_aktuell, jetzt,
        ), None)
    if akte is None:
        return (_ergebnis(
            sym, tf, False,
            [{"code": "keine_datenakte",
              "text": f"Für {sym} {tf} fehlt eine Datenakte."}],
            None, None, regeln_hash_aktuell, jetzt,
        ), None)

    gruende: list[dict[str, str]] = []

    def ablehnen(code: str, text: str) -> None:
        gruende.append({"code": code, "text": text})

    if akte.get("schema") != DATENAKTE_SCHEMA:
        ablehnen(
            "akte_ungueltig",
            f"Datenakte hat Schema {akte.get('schema')!r} statt "
            f"{DATENAKTE_SCHEMA!r}.",
        )
    if (str(akte.get("symbol") or "") != sym
            or str(akte.get("zeitrahmen") or "") != tf):
        ablehnen("akte_ungueltig",
                 "Symbol oder Zeitrahmen der Datenakte passt nicht zur Abfrage.")
    qualitaet_blockiert = False
    qualitaet = akte.get("qualitaet")
    if not isinstance(qualitaet, dict):
        ablehnen("akte_ungueltig", "Qualitätsblock der Datenakte fehlt.")
        qualitaet_blockiert = True
    else:
        roh_fehler = qualitaet.get("fehler")
        fehler_liste: list[str] = []
        if (isinstance(roh_fehler, list)
                and all(isinstance(fehler, str) and bool(fehler)
                        for fehler in roh_fehler)):
            fehler_liste = [str(fehler) for fehler in roh_fehler]
        else:
            ablehnen(
                "akte_ungueltig",
                "Qualitätsblock der Datenakte hat keine gültige Fehlerliste.",
            )
            qualitaet_blockiert = True
        if (akte.get("status") != STATUS_FREI
                or qualitaet.get("ok") is not True or fehler_liste):
            if fehler_liste:
                ablehnen(
                    "datenqualitaet",
                    "Datenqualität nicht freigegeben: " + "; ".join(fehler_liste),
                )
            else:
                ablehnen(
                    "datenqualitaet",
                    f"Datenakte ist {akte.get('status')!r} statt {STATUS_FREI!r}.",
                )
            qualitaet_blockiert = True
        if (qualitaet.get("symbol") != sym
                or qualitaet.get("kerzen") != akte.get("kerzen")
                or qualitaet.get("von") != akte.get("von")
                or qualitaet.get("bis") != akte.get("bis")):
            ablehnen("akte_ungueltig",
                     "Datenakte und Qualitätsblock widersprechen sich.")

    if df is None:
        df = _lade_reihe(db, sym, tf)
    qualitaet_aktuell = pruefe_daten(df, sym, cfg, timeframe=tf, jetzt=jetzt)
    if not qualitaet_aktuell.ok and not qualitaet_blockiert:
        ablehnen(
            "datenqualitaet",
            "Datenqualität der aktuellen Reihe nicht freigegeben: "
            + "; ".join(qualitaet_aktuell.fehler),
        )
    aktueller_hash = daten_hash(df, sym, tf)
    aktuell_von = str(df["ts"].iloc[0])[:19] if not df.empty else None
    aktuell_bis = str(df["ts"].iloc[-1])[:19] if not df.empty else None
    if (str(akte.get("daten_hash") or "") != aktueller_hash
            or akte.get("kerzen") != len(df)
            or akte.get("von") != aktuell_von
            or akte.get("bis") != aktuell_bis):
        ablehnen(
            "daten_geaendert",
            "Kerzenreihe weicht von der Datenakte ab; Datenakte neu bauen.",
        )
    if (str(akte.get("regeln_hash") or "") != regeln_hash_aktuell
            or akte.get("regeln") != regeln_aktuell):
        ablehnen(
            "regeln_geaendert",
            "Qualitätsregeln weichen von der Datenakte ab; Datenakte neu bauen.",
        )

    frei = not gruende
    ergebnis = _ergebnis(sym, tf, frei, gruende, akte, aktueller_hash,
                         regeln_hash_aktuell, jetzt)
    return ergebnis, df


def daten_gate(
    db: Facts, cfg: Config, symbol: str, zeitrahmen: str, *,
    jetzt: Any = None, aktualisiere: bool = False,
) -> dict[str, Any]:
    """Prüft das Gate für ein Paar; ``aktualisiere`` baut die Akte vorher neu."""
    ergebnis, _ = _gate_berechnen(
        db, cfg, symbol, zeitrahmen, jetzt=jetzt, aktualisiere=aktualisiere,
    )
    return ergebnis


def daten_gate_grund(gate: dict[str, Any]) -> str:
    """Lesbarer Grund eines gesperrten Gates für Ereignisse und Berichte."""
    gruende = gate.get("gruende")
    if not isinstance(gruende, list):
        return "unbekannter Grund"
    teile: list[str] = []
    for grund in gruende:
        if isinstance(grund, dict):
            text = str(grund.get("text") or grund.get("code") or "").strip()
        else:
            text = str(grund).strip()
        if text:
            teile.append(text)
    return "; ".join(teile) if teile else "unbekannter Grund"


def lade_freie_reihe(
    db: Facts, cfg: Config, symbol: str, zeitrahmen: str, *,
    jetzt: Any = None,
) -> tuple[pd.DataFrame | None, dict[str, Any]]:
    """Liefert die Kerzenreihe nur, wenn das Daten-Gate sie freigibt.

    Rückgabe ist ``(df, gate)``. Bei gesperrtem Gate ist ``df`` ``None``;
    die Reihe wird dann von keinem Verbraucher mehr für Entscheidungen,
    Validierungen oder Auswertungen verwendet.
    """
    ergebnis, df = _gate_berechnen(db, cfg, symbol, zeitrahmen, jetzt=jetzt)
    if not ergebnis.get("frei") or df is None:
        return None, ergebnis
    return df, ergebnis
