"""Read-only Paper-Diagnose je Strategie.

Die Diagnose beantwortet die Frage, ob der Edge einer Strategie im Paper-Trading
noch lebt. Sie liest ausschliesslich:

- geschlossene Paper-Runden aus ``entscheide`` (Kauf -> Verkauf),
- die gespeicherten Walk-Forward-Trades der Validierungen als Referenz.

Sie öffnet die SQLite-Datei mit ``mode=ro`` und legt damit weder Tabellen noch
Positionen, Orders, Risikostopps oder Zustände an. Bei einer WAL-Datenbank kann
SQLite leere ``-wal``/``-shm``-Sidecars anlegen; die Datenbank selbst und alle
Handelsdaten bleiben unverändert. Die Werte bleiben leer, solange zu wenige
Paper-Trades, zu wenige Backtest-Referenztrades oder keine zehn rollierenden
Kalibrierungsfenster vorhanden sind. Schwellen werden nicht aus dem Reel
übernommen, sondern aus der Verteilung der Backtest-Trades kalibriert.

Die Datei liegt bewusst ausserhalb von ``orakel/kern``: Sie ist eine
Auswertung wie ``strategiebericht.py`` und kein Teil der Handelsregeln.
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Sequence

from .kern.db import jetzt
from .kern.paper import PAPER_ZEITRAHMEN

# Ein Paper-Trade ist eine geschlossene Runde. 30 Trades sind die kleinste
# Stichprobe, für die PSR, CUSUM und Bayes hier gemeinsam ausgegeben werden.
FENSTER = 30
MIN_TRADES = 30
# Schwellen: 5-%-Quantil für PSR/Bayes (niedriger ist schlechter),
# 95-%-Quantil für CUSUM (höher ist schlechter).
KALIBRIERUNGS_QUANTIL = 0.05
MIN_KALIBRIERUNGSFENSTER = 10
CUSUM_K = 0.5


@dataclass(frozen=True, slots=True)
class PaperTrade:
    """Eine geschlossene Paper-Runde aus der Entscheidungshistorie."""

    symbol: str
    strategie: str
    schluessel: str
    validierung_id: int | None
    einstieg: str
    ausstieg: str
    menge: float
    netto: float
    rendite_pct: float
    grund: str


def _normal_cdf(wert: float) -> float:
    """Standardnormal-Verteilung ohne zusätzliche Abhängigkeit."""
    return 0.5 * (1.0 + math.erf(wert / math.sqrt(2.0)))


def _mittel_sigma(werte: Sequence[float]) -> tuple[float, float]:
    if not werte:
        return 0.0, 0.0
    mittel = sum(werte) / len(werte)
    varianz = sum((wert - mittel) ** 2 for wert in werte) / len(werte)
    return mittel, math.sqrt(max(0.0, varianz))


def _quantil(werte: Sequence[float], quantil: float) -> float | None:
    if not werte:
        return None
    sortiert = sorted(float(wert) for wert in werte)
    position = (len(sortiert) - 1) * quantil
    unten = int(math.floor(position))
    oben = min(unten + 1, len(sortiert) - 1)
    anteil = position - unten
    return sortiert[unten] * (1.0 - anteil) + sortiert[oben] * anteil


def _rund(wert: float | None, stellen: int) -> float | None:
    return None if wert is None else round(float(wert), stellen)


def _renditen(werte: Sequence[float]) -> list[float]:
    """Endliche Renditen in Dezimalform; Prozentwerte werden vorher geteilt."""
    return [float(wert) for wert in werte if math.isfinite(float(wert))]


def psr(renditen: Sequence[float]) -> float | None:
    """Probabilistic Sharpe Ratio für eine Renditereihe.

    Die Formel folgt Bailey/López de Prado: Sie berücksichtigt Stichprobenlänge,
    Schiefe und Kurtosis. ``None`` bedeutet: zu wenige Werte, keine Streuung
    oder eine Verteilung, für die der Nenner nicht positiv ist.
    """
    n = len(renditen)
    if n < 4:
        return None
    mittel, sigma = _mittel_sigma(renditen)
    if sigma <= 0:
        return None
    sharpe = mittel / sigma
    schiefe = sum((wert - mittel) ** 3 for wert in renditen) / n / sigma ** 3
    kurtosis = sum((wert - mittel) ** 4 for wert in renditen) / n / sigma ** 4
    nenner = 1.0 - schiefe * sharpe + (kurtosis - 1.0) / 4.0 * sharpe ** 2
    if nenner <= 0:
        return None
    return _normal_cdf(sharpe * math.sqrt(n - 1) / math.sqrt(nenner))


def cusum(
    renditen: Sequence[float],
    referenz_mittel: float,
    referenz_sigma: float,
    *,
    k: float = CUSUM_K,
) -> float | None:
    """Einseitiger CUSUM gegen eine Referenz aus dem Backtest.

    Standardisierte Renditen unter der Backtest-Erwartung erhöhen den Zähler;
    bessere Renditen setzen ihn zurück. Ausgegeben wird das Maximum, damit ein
    zwischenzeitlicher Verfall nicht durch eine späte Erholung verschwindet.
    """
    if not renditen or referenz_sigma <= 0:
        return None
    summe = 0.0
    maximum = 0.0
    for rendite in renditen:
        standardisiert = (float(rendite) - referenz_mittel) / referenz_sigma
        summe = max(0.0, summe - standardisiert - k)
        maximum = max(maximum, summe)
    return maximum


def bayes_wahrscheinlichkeit(
    renditen: Sequence[float],
    referenz_sigma: float,
    *,
    prior_mittel: float = 0.0,
) -> float | None:
    """P(Edge > 0) unter einem Normalmodell mit skeptischem Prior.

    Der Prior ist ``N(0, referenz_sigma^2)``; die Breite kommt aus dem
    Backtest, der Mittelwert bleibt bewusst bei null. Damit muss die
    Paper-Stichprobe den Edge selbst tragen und erbt keinen positiven
    Backtest-Mittelwert. Das Modell behandelt die Backtest-Streuung als bekannte
    Breite; es ist eine Orientierung, kein Signifikanztest.
    """
    n = len(renditen)
    if n < 1 or referenz_sigma <= 0:
        return None
    mittel = sum(float(wert) for wert in renditen) / n
    prior_varianz = referenz_sigma ** 2
    praezision = 1.0 / prior_varianz + n / (referenz_sigma ** 2)
    posterior_mittel = (
        prior_mittel / prior_varianz + n * mittel / (referenz_sigma ** 2)
    ) / praezision
    posterior_sigma = math.sqrt(1.0 / praezision)
    return _normal_cdf(posterior_mittel / posterior_sigma)


def _fenster(werte: Sequence[float], groesse: int) -> list[list[float]]:
    if groesse < 1 or len(werte) < groesse:
        return []
    return [list(werte[start:start + groesse])
            for start in range(0, len(werte) - groesse + 1)]


def kalibriere(
    backtest_renditen: Sequence[float],
    *,
    fenster: int = FENSTER,
    paper_n: int = MIN_TRADES,
    quantil: float = KALIBRIERUNGS_QUANTIL,
) -> dict[str, Any]:
    """Kalibriert die drei Schwellen aus den Backtest-Trades.

    PSR und Bayes vergleichen gegen das untere Quantil (5 %), CUSUM gegen das
    obere Quantil (95 %). Für PSR werden Fenster der festen Länge ``fenster``
    verwendet; CUSUM und Bayes werden auf Fenstern der Paper-Länge
    ``paper_n`` ausgewertet. Ohne genügend Backtest-Fenster bleibt die
    jeweilige Schwelle ``None``.
    """
    if fenster < 4 or paper_n < 1:
        raise ValueError("fenster muss mindestens 4 und paper_n mindestens 1 sein")
    if not 0 < quantil < 0.5:
        raise ValueError("quantil muss zwischen 0 und 0.5 liegen")
    referenz_mittel, referenz_sigma = _mittel_sigma(backtest_renditen)
    psr_werte = [
        wert for wert in (
            psr(fenster_werte) for fenster_werte in _fenster(backtest_renditen, fenster)
        ) if wert is not None
    ]
    cusum_werte = [
        wert for wert in (
            cusum(fenster_werte, referenz_mittel, referenz_sigma)
            for fenster_werte in _fenster(backtest_renditen, paper_n)
        ) if wert is not None
    ]
    bayes_werte = [
        wert for wert in (
            bayes_wahrscheinlichkeit(fenster_werte, referenz_sigma)
            for fenster_werte in _fenster(backtest_renditen, paper_n)
        ) if wert is not None
    ]

    def untere_schwelle(werte: list[float]) -> float | None:
        if len(werte) < MIN_KALIBRIERUNGSFENSTER:
            return None
        return _quantil(werte, quantil)

    def obere_schwelle(werte: list[float]) -> float | None:
        if len(werte) < MIN_KALIBRIERUNGSFENSTER:
            return None
        return _quantil(werte, 1.0 - quantil)

    return {
        "backtest_trades": len(backtest_renditen),
        "referenz_mittel_pct": _rund(referenz_mittel * 100.0, 4),
        "referenz_sigma_pct": _rund(referenz_sigma * 100.0, 4),
        "psr_schwelle": _rund(untere_schwelle(psr_werte), 4),
        "cusum_schwelle": _rund(obere_schwelle(cusum_werte), 2),
        "bayes_schwelle": _rund(untere_schwelle(bayes_werte), 4),
        "quantil": quantil,
        "fenster": fenster,
        "paper_n": paper_n,
        "psr_fenster": len(psr_werte),
        "cusum_fenster": len(cusum_werte),
        "bayes_fenster": len(bayes_werte),
    }


@contextmanager
def _lese_verbindung(pfad: str | Path) -> Iterator[sqlite3.Connection]:
    """Öffnet eine vorhandene SQLite-Datei ausschliesslich lesend.

    ``mode=ro`` verhindert nicht nur Schreibbefehle, sondern auch das Anlegen
    einer fehlenden Datei oder das Anwenden von Migrationen. Die Verbindung
    wird nach dem Lesen geschlossen, damit Windows die Datei freigibt.
    """
    datei = Path(pfad)
    try:
        vorhanden = datei.is_file()
    except OSError:
        vorhanden = False
    if not vorhanden:
        raise FileNotFoundError(f"Datenbank nicht gefunden: {datei}")
    uri = f"file:{datei.resolve().as_posix()}?mode=ro"
    try:
        verbindung = sqlite3.connect(uri, uri=True, timeout=30)
    except sqlite3.Error as fehler:
        raise ValueError(f"Datenbank kann nicht read-only geöffnet werden: {fehler}") from fehler
    verbindung.row_factory = sqlite3.Row
    try:
        yield verbindung
    finally:
        verbindung.close()


def _lese(pfad: str | Path, sql: str, parameter: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    try:
        with _lese_verbindung(pfad) as c:
            return list(c.execute(sql, parameter))
    except sqlite3.Error as fehler:
        raise ValueError(
            f"Datenbank nicht lesbar oder ohne erwartete Tabellen: {fehler}"
        ) from fehler


def _netto_aus_gruenden(text: Any) -> float | None:
    """Liest den gebuchten Netto-Wert aus ``entscheide.gruende``.

    ``paper._verkauf`` schreibt dort ``["...", "Netto 12.34"]``. Der Wert wird
    nicht neu geschätzt; fehlt er, ist die Runde für die Diagnose unbrauchbar.
    """
    if isinstance(text, str):
        try:
            inhalt = json.loads(text)
        except (TypeError, ValueError):
            inhalt = [text]
    else:
        inhalt = text
    kandidaten = inhalt if isinstance(inhalt, list) else [inhalt]
    for kandidat in kandidaten:
        treffer = re.search(r"Netto\s+(-?\d+(?:\.\d+)?)", str(kandidat))
        if treffer:
            try:
                return float(treffer.group(1))
            except ValueError:
                return None
    return None


def _verkauf_metadaten(text: Any) -> tuple[str, int | None]:
    """Liest Schlüssel und Validierung aus dem JSON der Verkaufsentscheidung."""
    try:
        inhalt = json.loads(str(text))
    except (TypeError, ValueError):
        return "", None
    if not isinstance(inhalt, dict):
        return "", None
    schluessel = str(inhalt.get("schluessel") or "").strip()
    try:
        validierung_id = int(inhalt.get("validierung_id") or 0)
    except (TypeError, ValueError):
        validierung_id = 0
    return schluessel, validierung_id or None


def _strategie_name(schluessel: str) -> str:
    return schluessel.split("|", 1)[0].strip() or "unbekannt"


def paper_trades(pfad: str | Path) -> list[PaperTrade]:
    """Rekonstruiert geschlossene Paper-Runden aus ``entscheide``.

    Es wird pro Symbol eine offene Runde gehalten. Ein Kauf eröffnet sie, ein
    Verkauf schliesst sie. Nicht ausgeführtes, abgelehntes oder unpaariges
    Material wird übersprungen; offene Runden erscheinen nicht als Trade.
    """
    zeilen = _lese(
        pfad,
        "SELECT id,zeit,symbol,aktion,menge,kurs,strategie,status,genehmigt,gruende"
        " FROM entscheide ORDER BY id",
    )

    offen: dict[str, dict[str, Any]] = {}
    ergebnis: list[PaperTrade] = []
    for zeile in zeilen:
        if not int(zeile["genehmigt"]):
            continue
        aktion = str(zeile["aktion"])
        status = str(zeile["status"])
        symbol = str(zeile["symbol"])
        if not status.startswith("ausgeführt (Paper"):
            continue

        if aktion == "kaufen":
            if symbol in offen:
                # Der Paper-Takt hält höchstens eine Position je Symbol. Eine
                # zweite Ausführung wäre kein sauberer neuer Trade.
                continue
            try:
                menge = float(zeile["menge"])
                kurs = float(zeile["kurs"])
            except (TypeError, ValueError):
                continue
            schluessel = str(zeile["strategie"] or "").strip()
            if menge <= 0 or kurs <= 0 or not schluessel:
                continue
            offen[symbol] = {
                "zeit": str(zeile["zeit"] or ""),
                "menge": menge,
                "kurs": kurs,
                "schluessel": schluessel,
            }
            continue

        if aktion != "verkaufen":
            continue
        runde = offen.pop(symbol, None)
        if runde is None:
            continue
        netto = _netto_aus_gruenden(zeile["gruende"])
        if netto is None or not math.isfinite(netto):
            continue
        try:
            menge = float(zeile["menge"]) if zeile["menge"] is not None else float(runde["menge"])
        except (TypeError, ValueError):
            continue
        if menge <= 0:
            continue
        schluessel, validierung_id = _verkauf_metadaten(zeile["strategie"])
        schluessel = schluessel or str(runde["schluessel"])
        notional = menge * float(runde["kurs"])
        if notional <= 0:
            continue
        grund = status.removeprefix("ausgeführt (Paper, ").removesuffix(")") or "Paper"
        ergebnis.append(PaperTrade(
            symbol=symbol,
            strategie=_strategie_name(schluessel),
            schluessel=schluessel,
            validierung_id=validierung_id,
            einstieg=str(runde["zeit"]),
            ausstieg=str(zeile["zeit"] or ""),
            menge=menge,
            netto=netto,
            rendite_pct=netto / notional * 100.0,
            grund=grund,
        ))
    return ergebnis


def backtest_renditen(
    pfad: str | Path,
    *,
    zeitrahmen: str = PAPER_ZEITRAHMEN,
    validierung_ids: Sequence[int] | None = None,
) -> dict[str, list[float]]:
    """Sammelt Walk-Forward-Renditen je Strategie.

    Ohne ``validierung_ids`` ist die Referenz die neueste Validierung je Symbol
    und Schlüssel, die tatsächlich auswertbare Trades enthält. Eine spätere
    Validierung ohne Trades löscht damit keine ältere Referenz. Mit IDs werden
    genau die Validierungen verwendet, die die Paper-Verkäufe autorisiert
    haben. Es wird keine neue Parameterwahl vorgenommen. Prozentwerte werden in
    Dezimalform zurückgegeben.

    Der Richter kann auf H1 laufen, Paper aber bleibt M15. Validierungen
    speichern ihren Zeitrahmen im Bericht; bei einem anderen Richter-Zeitrahmen
    oder bei alten Zeilen ohne Marker wird bewusst keine Referenz geliefert,
    statt H1- und M15-Renditen zu mischen.
    """
    tf = str(zeitrahmen).strip().upper()
    if tf != PAPER_ZEITRAHMEN:
        return {}
    if validierung_ids is None:
        sql = (
            "SELECT v.strategie AS strategie, t.rendite_pct AS rendite_pct"
            " FROM trades t JOIN validierungen v ON v.id=t.validierung_id"
            " WHERE json_extract(v.bericht,'$.zeitrahmen') = ?"
            " AND v.id IN ("
            "   SELECT MAX(v2.id) FROM validierungen v2"
            "   JOIN trades t2 ON t2.validierung_id=v2.id"
            "   WHERE t2.rendite_pct IS NOT NULL"
            "   AND json_extract(v2.bericht,'$.zeitrahmen') = ?"
            "   GROUP BY v2.symbol,v2.schluessel"
            " )"
            " ORDER BY t.einstieg,t.id"
        )
        parameter: tuple[Any, ...] = (tf, tf)
    else:
        ids = sorted({int(wert) for wert in validierung_ids if int(wert) > 0})
        if not ids:
            return {}
        platzhalter = ",".join("?" for _ in ids)
        sql = (
            "SELECT v.strategie AS strategie, t.rendite_pct AS rendite_pct"  # noqa: S608
            " FROM trades t JOIN validierungen v ON v.id=t.validierung_id"
            " WHERE json_extract(v.bericht,'$.zeitrahmen') = ?"
            f" AND v.id IN ({platzhalter})"
            " ORDER BY t.einstieg,t.id"
        )
        parameter = (tf, *ids)
    zeilen = _lese(pfad, sql, parameter)
    gruppen: dict[str, list[float]] = {}
    for zeile in zeilen:
        if zeile["rendite_pct"] is None:
            continue
        try:
            wert = float(zeile["rendite_pct"]) / 100.0
        except (TypeError, ValueError):
            continue
        if not math.isfinite(wert):
            continue
        gruppen.setdefault(str(zeile["strategie"]), []).append(wert)
    return gruppen


def diagnose(
    pfad: str | Path,
    *,
    fenster: int = FENSTER,
    min_trades: int = MIN_TRADES,
    zeitrahmen: str = PAPER_ZEITRAHMEN,
) -> dict[str, Any]:
    """Erzeugt die vollständige, read-only Paper-Diagnose."""
    if fenster < 4:
        raise ValueError("fenster muss mindestens 4 sein")
    if min_trades < fenster:
        raise ValueError("min_trades darf nicht kleiner als fenster sein")

    zeitrahmen_text = str(zeitrahmen).strip().upper() or "UNBEKANNT"
    zeitrahmen_hinweis = ""
    if zeitrahmen_text != PAPER_ZEITRAHMEN:
        zeitrahmen_hinweis = (
            f"Richter-Zeitrahmen {zeitrahmen_text} weicht vom Paper-Zeitrahmen "
            f"{PAPER_ZEITRAHMEN} ab; keine Backtest-Referenz."
        )

    trades = paper_trades(pfad)
    referenz = backtest_renditen(pfad, zeitrahmen=zeitrahmen_text)
    ids_by_strategy: dict[str, set[int]] = {}
    for trade in trades:
        if trade.validierung_id is not None:
            ids_by_strategy.setdefault(trade.strategie, set()).add(trade.validierung_id)
    alle_ids = set().union(*ids_by_strategy.values()) if ids_by_strategy else set()
    referenz_ids = (
        backtest_renditen(pfad, zeitrahmen=zeitrahmen_text, validierung_ids=sorted(alle_ids))
        if alle_ids else {}
    )
    gruppen: dict[str, list[PaperTrade]] = {}
    for trade in trades:
        gruppen.setdefault(trade.strategie, []).append(trade)

    zeilen: list[dict[str, Any]] = []
    for strategie in sorted(set(gruppen) | set(referenz) | set(referenz_ids)):
        eigene = gruppen.get(strategie, [])
        renditen = _renditen([trade.rendite_pct / 100.0 for trade in eigene])
        if ids_by_strategy.get(strategie):
            backtest = _renditen(referenz_ids.get(strategie, []))
        else:
            backtest = _renditen(referenz.get(strategie, []))
        eintrag: dict[str, Any] = {
            "strategie": strategie,
            "paper_trades": len(renditen),
            "psr": None,
            "cusum": None,
            "bayes": None,
            "psr_fenster": fenster,
            "schwellen": {"psr": None, "cusum": None, "bayes": None},
            "kalibrierung": {
                "backtest_trades": len(backtest),
                "fenster": fenster,
                "paper_n": len(renditen),
                "quantil": KALIBRIERUNGS_QUANTIL,
                "paper_zeitrahmen": PAPER_ZEITRAHMEN,
                "backtest_zeitrahmen": zeitrahmen_text,
            },
            "psr_verlauf": [],
            "status": "zu_wenig_daten",
            "grund": "",
            "hinweise": [],
            "von": eigene[0].einstieg if eigene else "",
            "bis": eigene[-1].ausstieg if eigene else "",
        }

        if not renditen:
            eintrag["grund"] = "Keine geschlossenen Paper-Trades."
            zeilen.append(eintrag)
            continue
        if len(renditen) < min_trades:
            eintrag["grund"] = (
                f"Nur {len(renditen)} Paper-Trades; mindestens {min_trades} nötig."
            )
            zeilen.append(eintrag)
            continue
        min_backtest = max(fenster, len(renditen)) + MIN_KALIBRIERUNGSFENSTER - 1
        if len(backtest) < min_backtest:
            eintrag["grund"] = zeitrahmen_hinweis or (
                f"Backtest-Referenz hat nur {len(backtest)} Trades; "
                f"mindestens {min_backtest} für {MIN_KALIBRIERUNGSFENSTER} "
                "Kalibrierungsfenster nötig."
            )
            zeilen.append(eintrag)
            continue

        referenz_mittel, referenz_sigma = _mittel_sigma(backtest)
        psr_wert = psr(renditen[-fenster:])
        psr_verlauf = [
            wert for wert in (
                psr(renditen[start:start + fenster])
                for start in range(0, len(renditen) - fenster + 1)
            ) if wert is not None
        ]
        cusum_wert = cusum(renditen, referenz_mittel, referenz_sigma)
        bayes_wert = bayes_wahrscheinlichkeit(renditen, referenz_sigma)
        kal = kalibriere(backtest, fenster=fenster, paper_n=len(renditen))
        eintrag.update({
            "psr": _rund(psr_wert, 4),
            "psr_verlauf": [_rund(wert, 4) for wert in psr_verlauf],
            "cusum": _rund(cusum_wert, 2),
            "bayes": _rund(bayes_wert, 4),
            "schwellen": {
                "psr": kal["psr_schwelle"],
                "cusum": kal["cusum_schwelle"],
                "bayes": kal["bayes_schwelle"],
            },
            "kalibrierung": {
                "backtest_trades": len(backtest),
                "fenster": fenster,
                "paper_n": len(renditen),
                "quantil": KALIBRIERUNGS_QUANTIL,
                "paper_zeitrahmen": PAPER_ZEITRAHMEN,
                "backtest_zeitrahmen": zeitrahmen_text,
                "psr_fenster_anzahl": kal["psr_fenster"],
                "cusum_fenster_anzahl": kal["cusum_fenster"],
                "bayes_fenster_anzahl": kal["bayes_fenster"],
                "referenz_mittel_pct": kal["referenz_mittel_pct"],
                "referenz_sigma_pct": kal["referenz_sigma_pct"],
            },
        })

        fehlende_werte = [
            name for name, wert in (
                ("PSR", psr_wert), ("CUSUM", cusum_wert), ("Bayes", bayes_wert),
            ) if wert is None
        ]
        if len(fehlende_werte) == 3:
            eintrag["status"] = "nicht_berechenbar"
            eintrag["grund"] = "Die Renditereihe hat keine auswertbare Streuung."
            zeilen.append(eintrag)
            continue

        schwellen = eintrag["schwellen"]
        if all(schwellen[wert] is None for wert in ("psr", "cusum", "bayes")):
            eintrag["status"] = "keine_kalibrierung"
            eintrag["grund"] = (
                "Zu wenige Backtest-Fenster für eine belastbare Schwelle."
            )
            zeilen.append(eintrag)
            continue

        hinweise: list[str] = []
        if (psr_wert is not None and schwellen["psr"] is not None
                and psr_wert < float(schwellen["psr"])):
            hinweise.append(
                f"PSR {psr_wert:.3f} unter Backtest-Schwelle {float(schwellen['psr']):.3f}."
            )
        if (cusum_wert is not None and schwellen["cusum"] is not None
                and cusum_wert > float(schwellen["cusum"])):
            hinweise.append(
                f"CUSUM {cusum_wert:.2f} über Backtest-Schwelle "
                f"{float(schwellen['cusum']):.2f}."
            )
        if (bayes_wert is not None and schwellen["bayes"] is not None
                and bayes_wert < float(schwellen["bayes"])):
            hinweise.append(
                f"Bayes {bayes_wert:.3f} unter Backtest-Schwelle "
                f"{float(schwellen['bayes']):.3f}."
            )
        eintrag["hinweise"] = hinweise
        if hinweise:
            eintrag["status"] = "beobachten"
        elif fehlende_werte:
            eintrag["status"] = "teilweise_berechenbar"
            eintrag["grund"] = (
                "Nicht berechenbar: " + ", ".join(fehlende_werte) + "."
            )
        elif any(schwellen[wert] is None for wert in ("psr", "cusum", "bayes")):
            eintrag["status"] = "teilweise_kalibriert"
        else:
            eintrag["status"] = "unauffaellig"
        zeilen.append(eintrag)

    hinweis = (
        "Read-only: ändert keine Orders, Stopps, Positionen oder Zustände und "
        "legt keine Tabellen an. Leere Werte bedeuten zu wenige Trades oder "
        "keine belastbare Backtest-Kalibrierung."
    )
    if zeitrahmen_hinweis:
        hinweis += " " + zeitrahmen_hinweis
    return {
        "schema": "paper-diagnose.v1",
        "read_only": True,
        "erstellt": jetzt(),
        "parameter": {
            "fenster": fenster,
            "min_trades": min_trades,
            "kalibrierungs_quantil": KALIBRIERUNGS_QUANTIL,
            "min_kalibrierungsfenster": MIN_KALIBRIERUNGSFENSTER,
            "cusum_k": CUSUM_K,
            "paper_zeitrahmen": PAPER_ZEITRAHMEN,
            "backtest_zeitrahmen": zeitrahmen_text,
        },
        "hinweis": hinweis,
        "strategien": zeilen,
    }
