"""Paper-Nachweis: vorab registrierte SPRT-Prüfung der Paper-Ergebnisse.

Die Regeln stehen in ``docs/EVIDENZ-SCHEMA.md``, Abschnitt 8. Das Modul liest
ausschliesslich gespeicherte Paper-Trades (``entscheide``) und schreibt nur die
Evidenztabelle ``paper_nachweis``. Es ändert keine Order, keinen Stop, keine
Menge, keinen Kontostand und keine Risikogrenze; ``order_freigabe`` bleibt
unberührt.

Kern der Glaubwürdigkeit ist die **Vorab-Registrierung**: Alpha, Beta,
Mindesteffekt, Mindeststichprobe, Sigma und die SPRT-Grenzen stehen fest, bevor
der erste Paper-Trade gebucht ist. Eine Registrierung nach dem ersten Trade
lehnt das Modul ab (N1). Damit lässt sich das Auswertefenster nicht nachträglich
wählen.
"""

from __future__ import annotations

import json
import math
from datetime import datetime
from typing import Any, Sequence

from .evidenz import monate_spaeter
from .kern.db import Facts, jetzt
from .paper_diagnose import PaperTrade, paper_trades

# Einseitiger Test: Alpha ist der Fehler erster Art, Beta der zweite.
ALPHA_STANDARD = 0.05
BETA_STANDARD = 0.20
# Die kleinste zulässige Stichprobe aus Abschnitt 8.1.
MIN_TRADES = 25
# Die zweite Untergrenze der Mindeststichprobe: sechs Monate ab dem ersten
# Paper-Trade. Die absolute Untergrenze bleibt sechs; neue Registrierungen
# frieren diesen Wert ein.
MINDEST_MONATE_FEST = 6
MINDEST_MONATE = MINDEST_MONATE_FEST
SCHEMA = "paper-nachweis.v1"


def grenzen(alpha: float, beta: float) -> dict[str, float]:
    """SPRT-Grenzen A und B aus Alpha und Beta.

    Die Formel folgt Abschnitt 8.1.1: ``A = ln((1-beta)/alpha)`` und
    ``B = ln(beta/(1-alpha))``. A ist die Grenze für H1, B die für H0.
    """
    try:
        a = float(alpha)
        b = float(beta)
    except (TypeError, ValueError) as fehler:
        raise ValueError("alpha und beta müssen Zahlen sein") from fehler
    if not math.isfinite(a) or not 0.0 < a < 1.0:
        raise ValueError("alpha muss zwischen 0 und 1 liegen")
    if not math.isfinite(b) or not 0.0 < b < 1.0:
        raise ValueError("beta muss zwischen 0 und 1 liegen")
    return {"a": math.log((1.0 - b) / a), "b": math.log(b / (1.0 - a))}


def log_likelihood(
    renditen: Sequence[float],
    *,
    mindest_effekt: float,
    sigma: float,
) -> float | None:
    """Log-Likelihood-Ratio des SPRT nach n Trades.

    ``mu0 = 0``, ``mu1 = mindest_effekt`` und ``sigma`` sind der eingefrorene
    Backtest-Streuungswert. Nicht endliche Werte liefern ``None`` statt einer
    erfundenen Zahl.
    """
    try:
        effekt = float(mindest_effekt)
        streuung = float(sigma)
    except (TypeError, ValueError):
        return None
    if (not math.isfinite(effekt) or effekt <= 0
            or not math.isfinite(streuung) or streuung <= 0):
        return None
    summe = 0.0
    for wert in renditen:
        try:
            x = float(wert)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(x):
            return None
        summe += effekt / streuung ** 2 * (x - effekt / 2.0)
    return summe


def _positive_zahl(wert: Any, name: str) -> float:
    try:
        zahl = float(wert)
    except (TypeError, ValueError) as fehler:
        raise ValueError(f"{name} muss eine Zahl sein") from fehler
    if not math.isfinite(zahl) or zahl <= 0.0:
        raise ValueError(f"{name} muss positiv und endlich sein")
    return zahl


def _zeitpunkt(wert: Any) -> datetime | None:
    """Liest einen Zeitstempel mit UTC-Offset; ohne Offset gibt es keinen Wert."""
    if isinstance(wert, datetime):
        zeit = wert
    else:
        try:
            zeit = datetime.fromisoformat(str(wert))
        except (TypeError, ValueError):
            return None
    if zeit.tzinfo is None:
        return None
    return zeit


def frist_ende(start: Any, monate: int | None = MINDEST_MONATE) -> str | None:
    """Ende der Mindestdauer ab dem ersten Paper-Trade.

    ``None`` heisst: Der Start ist nicht lesbar oder die Dauer ist ungültig.
    """
    beginn = _zeitpunkt(start)
    if beginn is None or monate is None:
        return None
    try:
        return monate_spaeter(beginn, int(monate)).isoformat(timespec="seconds")
    except (OverflowError, ValueError):
        return None


def _mindest_monate(eintrag: dict[str, Any]) -> int | None:
    """Gespeicherte Mindestdauer; ein Wert unter sechs ist ungültig."""
    roh = eintrag.get("min_monate")
    if roh is None:
        return MINDEST_MONATE
    try:
        monate = int(roh)
    except (TypeError, ValueError):
        return None
    if monate < MINDEST_MONATE_FEST:
        return None
    return monate


def _dauer_erreicht(frist: str | None, jetzt_wert: str) -> bool | None:
    """True, wenn der Auswertezeitpunkt die Frist erreicht hat."""
    if frist is None:
        return None
    ende = _zeitpunkt(frist)
    aktuell = _zeitpunkt(jetzt_wert)
    if ende is None or aktuell is None:
        return None
    return aktuell >= ende


def _erster_einstieg(trades: Sequence[PaperTrade]) -> datetime | None:
    """Frühester Einstieg der geschlossenen Runden; ``None`` heisst nicht lesbar."""
    zeiten: list[datetime] = []
    for trade in trades:
        zeit = _zeitpunkt(trade.einstieg)
        if zeit is None:
            return None
        zeiten.append(zeit)
    return min(zeiten) if zeiten else None


def _frist_satz(frist: str | None) -> str:
    if frist is None:
        return " Die Sechs-Monats-Untergrenze ist nicht berechenbar; kein Stop."
    return (
        f" Die Sechs-Monats-Untergrenze endet am {frist}; "
        "vorher ist kein Stop zulässig."
    )


def _grenze_text(wert: float, grenze: float, name: str, frist: str) -> str:
    """Meldung für eine erreichte SPRT-Grenze vor dem Ende der Mindestdauer."""
    return (
        f"LLR {wert:.4f} erreicht Grenze {name} {grenze:.4f}, aber die "
        f"Sechs-Monats-Untergrenze endet erst am {frist}; kein Stop vorher."
    )


def _strategie_name(schluessel: str) -> str:
    """Name vor dem Parameterteil des Paper-Schlüssels."""
    return schluessel.split("|", 1)[0].strip() or "unbekannt"


def _grenzen_aus_text(text: Any) -> dict[str, float] | None:
    """Liest die gespeicherten Grenzen; ``None`` heisst nicht lesbar.

    Ein kaputter Datensatz darf nie als Grenze 0 gelten: Das würde aus
    beschädigter Evidenz einen scheinbaren ``stop`` machen.
    """
    try:
        daten = json.loads(str(text))
    except (TypeError, ValueError):
        return None
    if not isinstance(daten, dict):
        return None
    try:
        return {"a": float(daten["a"]), "b": float(daten["b"])}
    except (KeyError, TypeError, ValueError):
        return None


def _zeile(
    eintrag: dict[str, Any], trades: int, *,
    frist: str | None = None, dauer_erreicht: bool | None = None,
) -> dict[str, Any]:
    """Formatiert eine gespeicherte Registrierung für Bericht und CLI."""
    werte = _grenzen_aus_text(eintrag.get("grenzen"))
    llr = eintrag.get("llr")
    monate = _mindest_monate(eintrag)
    return {
        "id": int(eintrag["id"]),
        "strategie": str(eintrag.get("strategie") or ""),
        "schluessel": str(eintrag.get("schluessel") or ""),
        "symbol": str(eintrag.get("symbol") or ""),
        "registriert_am": str(eintrag.get("registriert_am") or ""),
        "trades": int(eintrag.get("trades") or trades),
        "min_trades": int(eintrag.get("min_trades") or MIN_TRADES),
        "min_monate": monate,
        "frist_ende": frist,
        "mindestdauer_erreicht": dauer_erreicht,
        "alpha": float(eintrag.get("alpha") or ALPHA_STANDARD),
        "beta": float(eintrag.get("beta") or BETA_STANDARD),
        "mindest_effekt_pct": round(float(eintrag.get("mindest_effekt") or 0.0) * 100.0, 4),
        "sigma_pct": round(float(eintrag.get("sigma") or 0.0) * 100.0, 4),
        "grenzen": None if werte is None else {
            "a": round(werte["a"], 4), "b": round(werte["b"], 4)},
        "teststatistik": str(eintrag.get("teststatistik") or "SPRT"),
        "hypothese": str(eintrag.get("hypothese") or ""),
        "llr": None if llr is None else round(float(llr), 4),
        "status": str(eintrag.get("status") or "unklar"),
        "entscheidung": str(eintrag.get("entscheidung") or ""),
        "abgeschlossen_am": eintrag.get("abgeschlossen_am") or None,
        "begruendung": str(eintrag.get("begruendung") or ""),
    }


def registriere(
    db: Facts,
    *,
    schluessel: str,
    symbol: str,
    mindest_effekt: float,
    sigma: float,
    min_trades: int = MIN_TRADES,
    alpha: float = ALPHA_STANDARD,
    beta: float = BETA_STANDARD,
) -> dict[str, Any]:
    """Friert den Nachweis vor dem ersten Paper-Trade ein.

    ``schluessel`` ist der vollständige Paper-Schlüssel (``name|parameter``),
    damit keine Parameterwahl nachträglich gemischt wird. Die Registrierung
    wird abgelehnt, wenn für dasselbe Symbol bereits ein Nachweis oder bereits
    ein Paper-Trade vorliegt (N1). Die Mindestdauer von sechs Monaten wird mit
    der Registrierung eingefroren; sie beginnt mit dem ersten Paper-Trade.
    """
    schluessel = str(schluessel or "").strip()
    symbol = str(symbol or "").strip().upper()
    if not schluessel:
        raise ValueError("strategie/schluessel fehlt")
    if "|" not in schluessel:
        raise ValueError(
            "strategie/schluessel muss der vollständige Paper-Schlüssel "
            "'name|parameter' sein"
        )
    if not symbol:
        raise ValueError("symbol fehlt")
    effekt = _positive_zahl(mindest_effekt, "mindest_effekt")
    streuung = _positive_zahl(sigma, "sigma")
    try:
        stichprobe = int(min_trades)
    except (TypeError, ValueError) as fehler:
        raise ValueError("min_trades muss eine ganze Zahl sein") from fehler
    if stichprobe < MIN_TRADES:
        raise ValueError(f"min_trades muss mindestens {MIN_TRADES} sein")
    werte = grenzen(alpha, beta)

    for vorhanden in db.paper_nachweis_liste():
        if vorhanden["schluessel"] == schluessel and vorhanden["symbol"] == symbol:
            raise ValueError(
                "Für diesen Paper-Schlüssel und dieses Symbol ist bereits ein "
                "Nachweis registriert."
            )
    if db.paper_kauf_vorhanden(schluessel, symbol):
        raise ValueError(
            "Es gibt bereits Paper-Trades für diesen Schlüssel und dieses Symbol; "
            "eine nachträgliche Registrierung ist ungültig (N1)."
        )
    vorher = [
        trade for trade in paper_trades(db.pfad)
        if trade.schluessel == schluessel and trade.symbol == symbol
    ]
    if vorher:
        raise ValueError(
            "Es gibt bereits Paper-Trades für diesen Schlüssel und dieses Symbol; "
            "eine nachträgliche Registrierung ist ungültig (N1)."
        )

    hypothese = (
        "H0: Erwartung je Trade <= 0; "
        f"H1: Erwartung je Trade >= {effekt:.6f} (Dezimalanteil)"
    )
    nachweis_id = db.paper_nachweis_anlegen(
        registriert_am=jetzt(),
        strategie=_strategie_name(schluessel),
        schluessel=schluessel,
        symbol=symbol,
        hypothese=hypothese,
        alpha=float(alpha),
        beta=float(beta),
        mindest_effekt=effekt,
        min_trades=stichprobe,
        min_monate=MINDEST_MONATE,
        sigma=streuung,
        grenzen=werte,
    )
    for eintrag in db.paper_nachweis_liste():
        if int(eintrag["id"]) == nachweis_id:
            return _zeile(eintrag, 0, frist=None, dauer_erreicht=None)
    raise ValueError("Registrierung wurde nicht gespeichert")


def bewerte(
    db: Facts, eintrag: dict[str, Any], *, jetzt_wert: str | None = None,
) -> dict[str, Any]:
    """Bewertet einen Nachweis anhand der gespeicherten Paper-Trades.

    Ein bereits abgeschlossener Nachweis bleibt unverändert: ``stop`` beendet
    die Phase. Neue Zeilen, Stopps oder Positionen entstehen nicht. Ein Stop
    ist erst zulässig, wenn ``min_trades`` Trades vorliegen **und** die
    Sechs-Monats-Untergrenze ab dem ersten Paper-Trade erreicht ist.
    """
    trades = [
        trade for trade in paper_trades(db.pfad)
        if trade.schluessel == eintrag["schluessel"] and trade.symbol == eintrag["symbol"]
    ]
    aktuell = jetzt_wert or jetzt()
    monate = _mindest_monate(eintrag)
    start = _erster_einstieg(trades)
    frist = frist_ende(start, monate) if start is not None else None
    dauer = _dauer_erreicht(frist, aktuell)
    if eintrag.get("abgeschlossen_am"):
        return _zeile(eintrag, len(trades), frist=frist, dauer_erreicht=dauer)

    renditen = [
        float(trade.rendite_pct) / 100.0
        for trade in trades
        if math.isfinite(float(trade.rendite_pct))
    ]
    mindest = int(eintrag.get("min_trades") or MIN_TRADES)
    werte = _grenzen_aus_text(eintrag.get("grenzen"))
    effekt = float(eintrag.get("mindest_effekt") or 0.0)
    streuung = float(eintrag.get("sigma") or 0.0)
    wert = log_likelihood(renditen, mindest_effekt=effekt, sigma=streuung)

    abschluss: str | None = None
    entscheidung = ""
    if not renditen:
        status = "unklar"
        begruendung = (
            "Keine Paper-Trades nach der Registrierung. Die Sechs-Monats-Frist "
            "beginnt mit dem ersten Paper-Trade."
        )
    elif wert is None:
        status = "unklar"
        begruendung = "Die Paper-Renditen sind nicht auswertbar (sigma oder Werte)."
    elif werte is None:
        status = "unklar"
        begruendung = (
            "Die gespeicherten SPRT-Grenzen sind nicht lesbar; keine Entscheidung."
        )
    elif len(renditen) < mindest:
        status = "unklar"
        begruendung = (
            f"Nur {len(renditen)} von mindestens {mindest} Paper-Trades; "
            "kein Stop vor der Mindeststichprobe." + _frist_satz(frist)
        )
    elif monate is None:
        status = "unklar"
        begruendung = (
            "Die gespeicherte Mindestdauer ist ungültig; kein Stop."
        )
    elif _zeitpunkt(eintrag.get("registriert_am")) is None:
        status = "unklar"
        begruendung = (
            "Der Registrierungszeitpunkt ist nicht lesbar; kein Stop vor der "
            "Sechs-Monats-Untergrenze."
        )
    elif frist is None:
        status = "unklar"
        begruendung = (
            "Der Einstiegszeitpunkt des ersten Paper-Trades ist nicht lesbar; "
            "kein Stop vor der Sechs-Monats-Untergrenze."
        )
    elif not dauer:
        status = "weiter"
        if wert >= werte["a"]:
            begruendung = _grenze_text(wert, werte["a"], "A", str(frist))
        elif wert <= werte["b"]:
            begruendung = _grenze_text(wert, werte["b"], "B", str(frist))
        else:
            begruendung = (
                f"LLR {wert:.4f} liegt zwischen B {werte['b']:.4f} und "
                f"A {werte['a']:.4f}; die Phase läuft weiter. Die "
                f"Sechs-Monats-Untergrenze endet am {frist}."
            )
    elif wert >= werte["a"]:
        status = "stop"
        entscheidung = "H1"
        abschluss = aktuell
        begruendung = (
            f"LLR {wert:.4f} erreicht Grenze A {werte['a']:.4f}; "
            "H1: Erwartung mindestens der Mindesteffekt."
        )
    elif wert <= werte["b"]:
        status = "stop"
        entscheidung = "H0"
        abschluss = aktuell
        begruendung = (
            f"LLR {wert:.4f} erreicht Grenze B {werte['b']:.4f}; "
            "H0: kein Edge nachgewiesen."
        )
    else:
        status = "weiter"
        begruendung = (
            f"LLR {wert:.4f} liegt zwischen B {werte['b']:.4f} und "
            f"A {werte['a']:.4f}; die Phase läuft weiter."
        )

    db.paper_nachweis_aktualisieren(
        int(eintrag["id"]),
        llr=wert,
        trades=len(renditen),
        status=status,
        entscheidung=entscheidung,
        begruendung=begruendung,
        abgeschlossen_am=abschluss,
    )
    neu = {
        **eintrag,
        "llr": wert,
        "trades": len(renditen),
        "status": status,
        "entscheidung": entscheidung,
        "begruendung": begruendung,
        "abgeschlossen_am": abschluss,
    }
    return _zeile(neu, len(renditen), frist=frist, dauer_erreicht=dauer)


def bericht(db: Facts) -> dict[str, Any]:
    """Bewertet alle registrierten Nachweise und liefert den Bericht."""
    aktuell = jetzt()
    zeilen = [
        bewerte(db, eintrag, jetzt_wert=aktuell)
        for eintrag in db.paper_nachweis_liste()
    ]
    return {
        "schema": SCHEMA,
        "erstellt": aktuell,
        "schreibt": "nur paper_nachweis (Ergebnis der Prüfung)",
        "hinweis": (
            "SPRT-Auswertung gespeicherter Paper-Trades. Keine Order, kein Stop, "
            "keine Positionsgröße, kein Kontostand und keine Risikogrenze wird "
            "geändert; ein stop ist eine Aussage über die Evidenz (N5). Ein stop "
            "ist erst nach min_trades Paper-Trades und sechs Monaten ab dem "
            "ersten Paper-Trade zulässig; ist ein Zeitstempel nicht lesbar, "
            "bleibt der Nachweis unklar."
        ),
        "nachweise": zeilen,
    }
