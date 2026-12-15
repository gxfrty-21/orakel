"""Schattenbuch: eingefrorene Kandidaten und ihre Vorwärtsauswertung.

Die Regeln stehen in ``docs/EVIDENZ-SCHEMA.md``, Abschnitt 7. Jede im
Richter-Lauf bewertete Strategie erhält beim Speichern der Validierung einen
Eintrag mit Parameter, Strategieversion und Datenfingerabdruck. Ohne gewählten
Parameter entsteht der Eintrag mit Status ``ohne_parameter``; er wird nie
vorwärts ausgewertet. Der Strategie-Bericht friert seine Kandidaten ebenfalls
ein, ohne eine Validierung zu speichern. Die Auswertung verwendet
ausschliesslich Kerzen **nach** dem Urteilszeitpunkt und schreibt nur
in ``schatten_kandidaten`` und ``schatten_trades``. Sie bucht nie eine Order,
gibt nichts an das Risiko und schreibt nie in ``trades``, ``entscheide`` oder
``auswahl`` (S2).

Die Prüfregeln sind fest verdrahtet und werden je Kandidat mitgespeichert:
mindestens 25 Schatten-Trades oder sechs Monate Datenfenster, Profit-Factor
1,15 für die Falschnegativrate, Benchmark Kaufen und Halten (S3).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

import pandas as pd

from .config import Config, RisikoGrenzen
from .datenakte import daten_gate_grund, lade_freie_reihe
from .evidenz import (
    config_hash_fuer_lauf, fingerabdruck_aus_df, monate_spaeter, strategie_version,
)
from .holdout import parameter_hash
from .kern.backtest import backtest
from .kern.data import df_aus_db
from .kern.db import Facts, jetzt
from .kern.strategies import Strategie, strategien

MIN_TRADES = 25
PF_SCHWELLE = 1.15
FENSTER_MONATE = 6
STATUS_OHNE_PARAMETER = "ohne_parameter"
SCHEMA = "schattenbuch.v1"


def regeln() -> dict[str, Any]:
    """Die vor dem ersten Schatten-Trade festgelegten Prüfregeln (S3)."""
    return {
        "min_trades": MIN_TRADES,
        "pf_schwelle": PF_SCHWELLE,
        "fenster_monate": FENSTER_MONATE,
        "benchmark": "kaufen_halten",
        "quelle": "schatten",
    }


def _regeln_text() -> str:
    return json.dumps(regeln(), ensure_ascii=False, sort_keys=True)


def _regeln_fuer(kandidat: dict[str, Any]) -> dict[str, Any]:
    """Die je Kandidat gespeicherten Regeln; fehlende Werte aus den Konstanten."""
    werte = regeln()
    try:
        daten = json.loads(str(kandidat.get("regeln") or "{}"))
    except (TypeError, ValueError):
        return werte
    if not isinstance(daten, dict):
        return werte
    for name in ("min_trades", "fenster_monate"):
        wert = daten.get(name)
        if isinstance(wert, int) and not isinstance(wert, bool) and wert > 0:
            werte[name] = wert
    schwelle = daten.get("pf_schwelle")
    if isinstance(schwelle, (int, float)) and not isinstance(schwelle, bool) and schwelle > 0:
        werte["pf_schwelle"] = float(schwelle)
    return werte


def _zeitpunkt(text: Any) -> datetime | None:
    try:
        wert = datetime.fromisoformat(str(text))
    except (TypeError, ValueError):
        return None
    if wert.tzinfo is None:
        wert = wert.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return wert


def _zeit_index(df: pd.DataFrame, daten_bis: str) -> int | None:
    """Erste Kerze strikt nach dem eingefrorenen Datenstand (S5)."""
    if df.empty or not daten_bis:
        return None
    grenze = pd.Timestamp(daten_bis)
    if grenze.tzinfo is None:
        grenze = grenze.tz_localize("UTC")
    else:
        grenze = grenze.tz_convert("UTC")
    nach = (pd.to_datetime(df["ts"], utc=True) > grenze).to_numpy()
    treffer = nach.nonzero()[0]
    return int(treffer[0]) if len(treffer) else None


def _letzte_kerze(df: pd.DataFrame) -> datetime | None:
    if df.empty:
        return None
    return pd.Timestamp(df["ts"].iloc[-1]).to_pydatetime()


def fenster_fertig(start_text: str, letzte_kerze: datetime | None, trades: int,
                   *, min_trades: int = MIN_TRADES,
                   monate: int = FENSTER_MONATE) -> bool:
    """25 Trades oder sechs Monate Datenfenster, je nachdem was zuerst kommt."""
    if int(trades) >= int(min_trades):
        return True
    start = _zeitpunkt(start_text)
    if start is None or letzte_kerze is None:
        return False
    if letzte_kerze.tzinfo is None:
        letzte_kerze = letzte_kerze.replace(
            tzinfo=datetime.now().astimezone().tzinfo
        )
    return letzte_kerze >= monate_spaeter(start, int(monate))


def _ende_fuer_zeitraum(df: pd.DataFrame, index: int, start_text: str,
                        monate: int) -> int:
    """Letzte Kerze bis zum Sechs-Monats-Fensterende, als exklusives Ende.

    Reicht die Datenbasis nicht bis dorthin, bleibt das Fenster offen; das
    prüft ``fenster_fertig`` anhand der letzten vorhandenen Kerze.
    """
    start = _zeitpunkt(start_text)
    if start is None or df.empty:
        return min(len(df), index + 1)
    grenze = monate_spaeter(start, int(monate))
    zeiten = pd.to_datetime(df["ts"], utc=True)
    ziel = pd.Timestamp(grenze)
    ziel = ziel.tz_localize("UTC") if ziel.tzinfo is None else ziel.tz_convert("UTC")
    bis = (zeiten <= ziel).to_numpy().nonzero()[0]
    if not len(bis) or int(bis[-1]) < index:
        return min(len(df), index + 1)
    return int(bis[-1]) + 1


def _index_von_ts(df: pd.DataFrame, text: Any) -> int | None:
    """Index der Kerze mit diesem Zeitstempel (auf Sekunden gekürzt)."""
    ziel = str(text)[:19]
    if not ziel:
        return None
    treffer = (df["ts"].astype(str).str[:19] == ziel).to_numpy().nonzero()[0]
    return int(treffer[0]) if len(treffer) else None


def _beleg(pruefpass: dict[str, Any]) -> tuple[str, str, str]:
    """Fingerabdruck, Datenstand und Strategieversion aus dem Prüfpass."""
    fingerabdruck = str(pruefpass.get("daten_fingerabdruck") or "")
    daten_bis = str(pruefpass.get("daten_bis") or "")
    version = str(pruefpass.get("strategie_version") or "")
    if not fingerabdruck or not daten_bis or not version:
        raise ValueError(
            "Prüfpass unvollständig: Fingerabdruck, Datenstand und "
            "Strategieversion müssen vorliegen"
        )
    return fingerabdruck, daten_bis, version


def _friere(
    db: Facts, *, validierung_id: int | None, herkunft: str, symbol: str,
    strategie: str, parameter: dict[str, Any], urteil: str,
    pruefpass: dict[str, Any], zeitrahmen: str,
) -> int:
    """Legt einen Schattenkandidaten an; der Aufrufer prüft die Identität."""
    parameter = dict(parameter or {})
    if not symbol or not strategie:
        raise ValueError("symbol und strategie fehlen")
    fingerabdruck, daten_bis, version = _beleg(pruefpass)
    status = STATUS_OHNE_PARAMETER if not parameter else "offen"
    return db.schatten_kandidat_anlegen(
        validierung_id=validierung_id,
        herkunft=herkunft,
        eingefroren_am=jetzt(),
        symbol=str(symbol),
        strategie=str(strategie),
        zeitrahmen=str(zeitrahmen or "M15"),
        parameter=json.dumps(parameter, ensure_ascii=False, sort_keys=True),
        parameter_hash=parameter_hash(parameter),
        strategie_version=version,
        daten_fingerabdruck=fingerabdruck,
        daten_bis=daten_bis,
        urteil=str(urteil),
        regeln=_regeln_text(),
        status=status,
    )


def friere_ein(
    db: Facts, *, validierung_id: int, symbol: str, strategie: str,
    parameter: dict[str, Any], urteil: str, pruefpass: dict[str, Any],
    zeitrahmen: str = "M15",
) -> int | None:
    """Friert eine bewertete Strategie im Urteilszeitpunkt ein (S1).

    ``parameter`` ist die tatsächlich gewählte Parameterkombination. Ohne
    gewählten Parameter, etwa bei einem Urteil vor der Parameterwahl, entsteht
    ein Eintrag mit Status ``ohne_parameter``; er wird nie vorwärts ausgewertet.
    Eine zweite Bewertung derselben Validierung ändert den ersten Eintrag
    nicht: Der Einfrierzeitpunkt bleibt der frühere. Eine spätere Validierung
    mit derselben Daten- und Logikbasis verknüpft nur einen vorhandenen
    Berichtskandidaten, statt einen zweiten Eintrag anzulegen.
    """
    vid = int(validierung_id)
    if vid <= 0:
        raise ValueError("validierung_id fehlt")
    vorhanden = db.schatten_kandidat_nach_validierung(vid)
    if vorhanden is not None:
        return int(vorhanden["id"])
    if not symbol or not strategie:
        raise ValueError("symbol und strategie fehlen")
    parameter = dict(parameter or {})
    fingerabdruck, _daten_bis, version = _beleg(pruefpass)
    treffer = db.schatten_kandidat_nach_schluessel(
        str(symbol), str(strategie), fingerabdruck,
        parameter_hash(parameter), version,
    )
    if treffer is not None:
        if (treffer.get("herkunft") == "bericht"
                and treffer.get("validierung_id") is None):
            db.schatten_kandidat_verknuepfen(int(treffer["id"]), vid)
        return int(treffer["id"])
    return _friere(
        db, validierung_id=vid, herkunft="pipeline", symbol=symbol,
        strategie=strategie, parameter=parameter, urteil=urteil,
        pruefpass=pruefpass, zeitrahmen=zeitrahmen,
    )


def friere_im_bericht(
    db: Facts, *, symbol: str, strategie: str, parameter: dict[str, Any],
    urteil: str, pruefpass: dict[str, Any], zeitrahmen: str = "M15",
) -> int | None:
    """Friert einen Kandidaten des Strategie-Berichts ohne Validierung ein.

    Der Bericht speichert keine Validierung. Der Kandidat wird über Symbol,
    Strategie, Datenfingerabdruck, Parameter-Hash und Strategieversion
    identifiziert; ein zweiter Lauf auf derselben Basis erzeugt keinen neuen
    Eintrag. Der erste Einfrierzeitpunkt und das erste Urteil bleiben stehen.
    """
    if not symbol or not strategie:
        raise ValueError("symbol und strategie fehlen")
    parameter = dict(parameter or {})
    fingerabdruck, _daten_bis, version = _beleg(pruefpass)
    vorhanden = db.schatten_kandidat_nach_schluessel(
        str(symbol), str(strategie), fingerabdruck,
        parameter_hash(parameter), version,
    )
    if vorhanden is not None:
        return int(vorhanden["id"])
    return _friere(
        db, validierung_id=None, herkunft="bericht", symbol=symbol,
        strategie=strategie, parameter=parameter, urteil=urteil,
        pruefpass=pruefpass, zeitrahmen=zeitrahmen,
    )


def _kennzahlen_text(kennzahlen: dict[str, Any]) -> str:
    return json.dumps(kennzahlen, ensure_ascii=False, sort_keys=True)


def _benchmark(df: pd.DataFrame, start: int, ende: int) -> float:
    if ende <= start:
        return 0.0
    basis = float(df["close"].iloc[start])
    if basis <= 0:
        return 0.0
    return round((float(df["close"].iloc[ende - 1]) / basis - 1) * 100, 2)


def bewerte_kandidat(
    db: Facts, kandidat: dict[str, Any], cfg: Config, grenzen: RisikoGrenzen,
    strategie: Strategie | None = None,
) -> dict[str, Any]:
    """Rechnet einen Kandidaten auf den Kerzen nach seinem Urteil nach.

    Ein ``fertig``-Kandidat wird nicht neu gerechnet: Das Fenster und seine
    Kennzahlen stehen fest (S3/S4). Ein ``ohne_parameter``-Kandidat wird nie
    gerechnet. Die Schatten-Trades werden bei jeder Auswertung ersetzt; sie
    werden nie als echte Trades gebucht (S2).
    """
    aktuell = db.schatten_kandidat_nach_validierung(
        int(kandidat.get("validierung_id") or 0)
    )
    if aktuell is not None:
        kandidat = aktuell
    if kandidat.get("status") in ("fertig", STATUS_OHNE_PARAMETER):
        return _zeile(kandidat)
    symbol = str(kandidat.get("symbol") or "")
    zeitrahmen = str(kandidat.get("zeitrahmen") or "M15")
    regeln = _regeln_fuer(kandidat)
    try:
        parameter = json.loads(str(kandidat.get("parameter") or "{}"))
    except (TypeError, ValueError):
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Parameter nicht lesbar; keine Auswertung.")
    if not isinstance(parameter, dict):
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Parameter nicht lesbar; keine Auswertung.")
    if not parameter:
        return _ohne_parameter(
            db, kandidat,
            "Ohne gewählten Parameter; keine Vorwärtsauswertung.",
        )

    df, gate = lade_freie_reihe(db, cfg, symbol, zeitrahmen)
    if df is None:
        return _gate_gesperrt(
            db, kandidat,
            f"Daten-Gate gesperrt: {daten_gate_grund(gate)}; keine Auswertung.",
        )
    index = _zeit_index(df, str(kandidat.get("daten_bis") or ""))
    if index is None:
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Keine Kerze nach dem Urteilszeitpunkt.")

    if strategie is None:
        strategie = strategien(cfg, zeitrahmen=zeitrahmen).get(
            str(kandidat.get("strategie") or "")
        )
    if strategie is None:
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Strategie ist nicht mehr im Raster.")
    if strategie_version(strategie) != str(kandidat.get("strategie_version") or ""):
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Strategieversion weicht ab; keine Auswertung.")

    vorlauf = df.iloc[:index].reset_index(drop=True)
    ist_fingerabdruck = (
        fingerabdruck_aus_df(vorlauf, symbol, zeitrahmen)["daten_fingerabdruck"]
        if not vorlauf.empty else ""
    )
    if ist_fingerabdruck != str(kandidat.get("daten_fingerabdruck") or ""):
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Datenbasis vor dem Urteil weicht ab; keine Auswertung.")

    ende = _ende_fuer_zeitraum(
        df, index, str(kandidat.get("daten_bis") or ""),
        int(regeln["fenster_monate"]),
    )
    if ende <= index + 1:
        return _aktualisiere(db, kandidat, "offen", [], None, None,
                             "Keine Kerze nach dem Urteilszeitpunkt.")

    def lauf(bis: int):
        return backtest(
            df, strategie.signale(df, parameter), cfg, grenzen,
            start=index, ende=bis, symbol=symbol,
        )

    erg = lauf(ende)
    trades = list(erg.trades or [])
    mindest = int(regeln["min_trades"])
    if len(trades) >= mindest:
        # Das Fenster endet mit dem Schluss des Mindest-Trades. Alles danach
        # ist nicht Teil der Evidenz, auch wenn später ausgewertet wird.
        schnitt = _index_von_ts(df, trades[mindest - 1].get("ausstieg"))
        if schnitt is not None and index < schnitt + 1 < ende:
            erg = lauf(schnitt + 1)
            trades = list(erg.trades or [])
            ende = schnitt + 1
        status = "fertig"
    elif fenster_fertig(
        str(kandidat.get("daten_bis") or ""), _letzte_kerze(df), len(trades),
        min_trades=mindest, monate=int(regeln["fenster_monate"]),
    ):
        status = "fertig"
    else:
        status = "weiter"
    benchmark = _benchmark(df, index, ende)
    kennzahlen = dict(erg.kennzahlen or {})
    kennzahlen["benchmark_pct"] = benchmark
    kennzahlen["config_hash"] = config_hash_fuer_lauf(cfg)
    begruendung = (
        f"{len(trades)} Schatten-Trades; Fenster "
        f"{'vollständig' if status == 'fertig' else 'läuft'}."
    )
    return _aktualisiere(db, kandidat, status, trades, kennzahlen, benchmark,
                         begruendung)


def _ohne_parameter(
    db: Facts, kandidat: dict[str, Any], begruendung: str,
) -> dict[str, Any]:
    """Markiert einen Kandidaten ohne Parameter; er wird nie ausgewertet."""
    neu = {
        **kandidat,
        "status": STATUS_OHNE_PARAMETER,
        "trades": 0,
        "kennzahlen": "{}",
        "benchmark_pct": None,
        "ausgewertet_am": None,
        "begruendung": begruendung,
    }
    db.schatten_trades_ersetzen(int(kandidat["id"]), [])
    db.schatten_kandidat_aktualisieren(
        int(kandidat["id"]),
        status=STATUS_OHNE_PARAMETER,
        trades=0,
        kennzahlen="{}",
        benchmark_pct=None,
        begruendung=begruendung,
        ausgewertet_am=None,
    )
    return _zeile(neu)


def _gate_gesperrt(
    db: Facts, kandidat: dict[str, Any], begruendung: str,
) -> dict[str, Any]:
    """Hält eine Gate-Sperre fest, ohne bestehende Schatten-Evidenz zu löschen."""
    db.schatten_kandidat_aktualisieren(
        int(kandidat["id"]),
        status=str(kandidat.get("status") or "offen"),
        trades=int(kandidat.get("trades") or 0),
        kennzahlen=str(kandidat.get("kennzahlen") or "{}"),
        benchmark_pct=kandidat.get("benchmark_pct"),
        begruendung=begruendung,
        ausgewertet_am=kandidat.get("ausgewertet_am"),
    )
    return _zeile({**kandidat, "begruendung": begruendung})


def _aktualisiere(
    db: Facts, kandidat: dict[str, Any], status: str,
    trades: list[dict[str, Any]], kennzahlen: dict[str, Any] | None,
    benchmark: float | None, begruendung: str,
) -> dict[str, Any]:
    db.schatten_trades_ersetzen(int(kandidat["id"]), trades)
    db.schatten_kandidat_aktualisieren(
        int(kandidat["id"]),
        status=status,
        trades=len(trades),
        kennzahlen=_kennzahlen_text(kennzahlen or {}),
        benchmark_pct=benchmark,
        begruendung=begruendung,
        ausgewertet_am=jetzt(),
    )
    neu = {
        **kandidat,
        "status": status,
        "trades": len(trades),
        "kennzahlen": _kennzahlen_text(kennzahlen or {}),
        "benchmark_pct": benchmark,
        "begruendung": begruendung,
    }
    return _zeile(neu)


@dataclass(frozen=True, slots=True)
class Schattenlauf:
    """Ergebnis eines Auswertungslaufs über Schattenkandidaten.

    ``gesamt`` zählt alle eingefrorenen Kandidaten mit ihren gespeicherten
    Trades, ``rest`` die in diesem Lauf nicht mehr geprüften offenen
    Kandidaten. ``rest == 0`` bedeutet: der Durchgang ist vollständig.
    """

    zeilen: list[dict[str, Any]]
    gesamt: int
    trades: int
    rest: int

    @property
    def vollstaendig(self) -> bool:
        return self.rest == 0


def _bewerte_reihe(
    db: Facts, cfg: Config, kandidaten: list[dict[str, Any]], *,
    frist_sekunden: float | None, max_kandidaten: int | None,
    uhr: Callable[[], float],
) -> tuple[list[dict[str, Any]], int]:
    """Bewertet eine Reihe und hält zwischen zwei Kandidaten das Budget ein."""
    grenzen = RisikoGrenzen.aus_config(cfg)
    zeilen: list[dict[str, Any]] = []
    rest = len(kandidaten)
    beginn = uhr()
    for kandidat in kandidaten:
        if max_kandidaten is not None and len(zeilen) >= max_kandidaten:
            break
        # Mindestens ein Kandidat je Aufruf: Ein aufgebrauchtes Budget soll
        # den Fortschritt über die Takte hinweg nicht ganz anhalten.
        if (frist_sekunden is not None and zeilen
                and uhr() - beginn >= frist_sekunden):
            break
        try:
            zeilen.append(bewerte_kandidat(db, kandidat, cfg, grenzen))
        except Exception as exc:  # noqa: BLE001 - ein Kandidat darf den Lauf nicht stoppen
            db.ereignis(
                "warnung", "Schattenbuch",
                f"Kandidat {kandidat.get('id')}: {exc}",
            )
            zeilen.append(_zeile(kandidat))
        rest -= 1
    return zeilen, rest


def bewerte_alle(db: Facts, cfg: Config) -> list[dict[str, Any]]:
    """Bewertet alle Kandidaten; ein Fehler stoppt die anderen nicht."""
    zeilen, _rest = _bewerte_reihe(
        db, cfg, db.schatten_kandidaten(), frist_sekunden=None,
        max_kandidaten=None, uhr=time.monotonic,
    )
    return zeilen


def bewerte_offene(
    db: Facts, cfg: Config, *,
    frist_sekunden: float | None = None,
    max_kandidaten: int | None = None,
    uhr: Callable[[], float] | None = None,
) -> Schattenlauf:
    """Bewertet offene Kandidaten mit Zeit- und Mengenbudget.

    ``fertig``- und ``ohne_parameter``-Kandidaten stehen fest und werden
    übersprungen. Die übrigen laufen in der Reihenfolge der ältesten
    Auswertung, damit bei knappem Budget über die Takte hinweg jede Auswahl
    drankommt. Die Frist greift zwischen zwei Kandidaten; ein bereits
    laufender Backtest wird nicht unterbrochen. Mindestens ein Kandidat wird
    je Aufruf bewertet.
    """
    alle = db.schatten_kandidaten()
    offene = [
        kandidat for kandidat in alle
        if str(kandidat.get("status") or "")
        not in ("fertig", STATUS_OHNE_PARAMETER)
    ]
    offene.sort(key=lambda k: (str(k.get("ausgewertet_am") or ""), int(k["id"])))
    menge = None if max_kandidaten is None else max(1, int(max_kandidaten))
    frist = None if frist_sekunden is None else max(0.0, float(frist_sekunden))
    zeilen, rest = _bewerte_reihe(
        db, cfg, offene, frist_sekunden=frist, max_kandidaten=menge,
        uhr=uhr or time.monotonic,
    )
    # Nach dem Lauf neu lesen: Die aktualisierten Trade-Zahlen stehen in der
    # Datenbank, und die Summe soll den ganzen Bestand abdecken, nicht nur den
    # gerade geprüften Teil.
    trades = sum(int(k.get("trades") or 0) for k in db.schatten_kandidaten())
    return Schattenlauf(
        zeilen=zeilen, gesamt=len(alle), trades=trades, rest=rest,
    )


def _zeile(kandidat: dict[str, Any]) -> dict[str, Any]:
    """Formatiert einen gespeicherten Kandidaten für Bericht und CLI."""
    try:
        parameter = json.loads(str(kandidat.get("parameter") or "{}"))
    except (TypeError, ValueError):
        parameter = {}
    try:
        kennzahlen = json.loads(str(kandidat.get("kennzahlen") or "{}"))
    except (TypeError, ValueError):
        kennzahlen = {}
    trades = int(kandidat.get("trades") or 0)
    benchmark = kandidat.get("benchmark_pct")
    regeln = _regeln_fuer(kandidat)
    pf = kennzahlen.get("profit_factor")
    rendite = kennzahlen.get("rendite_pct")
    falschnegativ: bool | None = None
    if str(kandidat.get("status")) == "fertig":
        falschnegativ = bool(
            str(kandidat.get("urteil")) != "bestanden"
            and pf is not None and float(pf) >= float(regeln["pf_schwelle"])
            and trades >= int(regeln["min_trades"])
            and benchmark is not None and rendite is not None
            and float(rendite) > float(benchmark)
        )
    vid = kandidat.get("validierung_id")
    return {
        "id": int(kandidat["id"]),
        "validierung_id": None if vid is None else int(vid),
        "herkunft": str(kandidat.get("herkunft") or "pipeline"),
        "eingefroren_am": str(kandidat.get("eingefroren_am") or ""),
        "symbol": str(kandidat.get("symbol") or ""),
        "strategie": str(kandidat.get("strategie") or ""),
        "zeitrahmen": str(kandidat.get("zeitrahmen") or ""),
        "parameter": parameter if isinstance(parameter, dict) else {},
        "parameter_hash": str(kandidat.get("parameter_hash") or ""),
        "strategie_version": str(kandidat.get("strategie_version") or ""),
        "daten_fingerabdruck": str(kandidat.get("daten_fingerabdruck") or ""),
        "daten_bis": str(kandidat.get("daten_bis") or ""),
        "urteil": str(kandidat.get("urteil") or ""),
        "regeln": regeln,
        "status": str(kandidat.get("status") or "offen"),
        "trades": trades,
        "kennzahlen": kennzahlen if isinstance(kennzahlen, dict) else {},
        "benchmark_pct": None if benchmark is None else round(float(benchmark), 2),
        "falschnegativ": falschnegativ,
        "ausgewertet_am": kandidat.get("ausgewertet_am") or None,
        "begruendung": str(kandidat.get("begruendung") or ""),
    }


def bericht(db: Facts) -> dict[str, Any]:
    """Zusammenfassung inklusive Falschnegativrate nach vollständigem Fenster."""
    kandidaten = [_zeile(k) for k in db.schatten_kandidaten()]
    abgelehnt_fertig = [
        k for k in kandidaten
        if k["status"] == "fertig" and k["urteil"] != "bestanden"
    ]
    falschnegativ = sum(1 for k in abgelehnt_fertig if k["falschnegativ"])
    rate = (
        round(falschnegativ / len(abgelehnt_fertig) * 100, 1)
        if abgelehnt_fertig else None
    )
    return {
        "schema": SCHEMA,
        "erstellt": jetzt(),
        "schreibt": (
            "schatten_kandidaten und schatten_trades; Warnungen nur in ereignisse"
        ),
        "hinweis": (
            "Vorwärtsauswertung eingefrorener Kandidaten. Keine Order, kein Stop, "
            "keine Menge, keine Auswahl und keine Risikogrenze wird geändert. Die "
            "Prüfregeln standen vor dem ersten Schatten-Trade fest; ein fertiger "
            "Kandidat wird nicht neu gerechnet. Ein Kandidat ohne gewählten "
            "Parameter wird nicht vorwärts ausgewertet. Kandidaten des "
            "Strategie-Berichts haben keine Validierung."
        ),
        "regeln": regeln(),
        "zusammenfassung": {
            "kandidaten": len(kandidaten),
            "offen": sum(1 for k in kandidaten if k["status"] == "offen"),
            "ohne_parameter": sum(
                1 for k in kandidaten if k["status"] == STATUS_OHNE_PARAMETER
            ),
            "pipeline_kandidaten": sum(
                1 for k in kandidaten if k["herkunft"] == "pipeline"
            ),
            "bericht_kandidaten": sum(
                1 for k in kandidaten if k["herkunft"] == "bericht"
            ),
            "weiter": sum(1 for k in kandidaten if k["status"] == "weiter"),
            "fertig": sum(1 for k in kandidaten if k["status"] == "fertig"),
            "abgelehnt_fertig": len(abgelehnt_fertig),
            "falschnegativ": falschnegativ,
            "falschnegativrate_pct": rate,
        },
        "kandidaten": kandidaten,
    }
