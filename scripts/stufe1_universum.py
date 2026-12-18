"""Baut das Prüfuniversum aus den Stufe-1-H1-Reihen.

Der Filter folgt dem Prüfplan (``docs/STRATEGIENSATZ-STUFE1-PRUEFPLAN.md``):
Kurs-Median mindestens 1 USD und Median-Tagesumsatz mindestens 1 Mio. USD aus
``real_volume × close``, beides über die letzten 2.000 H1-Kerzen vor dem
01.01.2024 (rund ein Jahr), dazu mindestens 8.000 H1-Kerzen vor dem 01.01.2024
und mindestens 1.500 im versiegelten Fenster. Die Symbole aus Abschnitt 3
(verbrauchte Fenster) fallen raus. Danach teilt ein Hash über den Symbolnamen
die Symbole in A und B.

Die Handelsbarkeit (``trade_mode = 4``) kommt aus ``--handelbar``: eine Liste,
eine Zuordnung Symbol → trade_mode oder ``daten/stufe1/symbols.json``. Ohne
Liste bricht der Filter ab.

Der Lauf startet nur, wenn der H1-Teil des Stufe-1-Abrufs fertig ist
(``h1_fertig >= h1_gesamt``, Phase ``m1`` oder ``fertig``). Den Fortschritt
sucht ``finde_lauf_ordner`` über ``--daten``. So entsteht kein gemischter
Datenstand. Die Datenqualitätsprüfung nach den bestehenden Datenregeln
(Lücken, Sprünge, doppelte oder unmögliche Kerzen) für Seite A übernimmt
``scripts/stufe1_qualitaet.py``; dieser Filter prüft nur die Aufnahmekriterien
des Prüfplans.

Der Filter rechnet keine Strategie, öffnet keinen Holdout und ändert keine
Konfiguration. Er schreibt ``universum.json`` mit allen Entscheidungen und
``kandidaten-A.json`` mit den Symbolen der Seite A. Jeder Eintrag behält seinen
Dateidigest (``datei_sha256``) und Reihendigest (``reihen_sha256``); ``daten_hash``
hasht beide Digests aller Reihen, ``symbolliste_sha256`` die Handelsliste. Die
Paarliste mit Strategie und Parameter schreibt eine spätere Stufe als
``paare-A.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ENDUNG = ".csv.gz"
STICHTAG = "2024-01-01T00:00:00Z"
ENDE = "2026-12-12T00:00:00Z"
MINDEST_PREIS = 1.0
MINDEST_UMSATZ = 1_000_000.0
MINDEST_KERZEN_DEV = 8000
MINDEST_KERZEN_HOLDOUT = 1500
FENSTER_KERZEN = 2000

# Abschnitt 3: ihr Fenster ab 08.08.2023 ist verbraucht.
AUSGESCHLOSSEN = frozenset(
    {"AAPL", "AMD", "AMZN", "CSCO", "INTC", "IWM", "JPM", "KO"}
)


def zeige_zeit(text: str) -> pd.Timestamp:
    """Zeitpunkt in UTC; ein Text ohne Zone gilt als UTC."""
    wert = pd.Timestamp(text)
    return wert.tz_localize("UTC") if wert.tzinfo is None else wert.tz_convert("UTC")


def symbol_aus_datei(pfad: Path) -> str:
    if not pfad.name.endswith(ENDUNG):
        raise ValueError(f"{pfad}: erwartet eine Datei auf {ENDUNG}")
    return pfad.name[: -len(ENDUNG)]


def finde_reihen(ordner: Path, klasse: str) -> list[tuple[str, Path]]:
    """Alle H1-Dateien einer Klasse, nach Symbol sortiert."""
    basis = ordner / klasse
    if not basis.is_dir():
        raise SystemExit(f"Klasse nicht gefunden: {basis}")
    treffer = sorted((symbol_aus_datei(p), p) for p in basis.glob(f"*{ENDUNG}"))
    if not treffer:
        raise SystemExit(f"Keine H1-Dateien in {basis}")
    return treffer


def lade_reihe(pfad: Path) -> pd.DataFrame:
    """Liest nur die Spalten, die der Filter braucht (Umsatz aus real_volume)."""
    df = pd.read_csv(pfad, usecols=["ts", "close", "real_volume"])
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df = df.dropna(subset=["ts", "close"])
    return df.sort_values("ts").reset_index(drop=True)


def datei_hash(pfad: Path) -> str:
    """SHA-256 über die unveränderten Dateibytes einer H1-Reihe."""
    h = hashlib.sha256()
    with pfad.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def reihen_hash(df: pd.DataFrame) -> str:
    """Inhaltshash der Spalten, die in die Filterentscheidung eingehen."""
    h = hashlib.sha256()
    for spalte in ("ts", "close", "real_volume"):
        werte = pd.util.hash_pandas_object(df[spalte], index=False).to_numpy()
        h.update(werte.tobytes())
    return h.hexdigest()


def handelsliste_hash(handelbar: dict[str, int | None]) -> str:
    """SHA-256 über die kanonisch sortierte Handelsliste (Symbol → trade_mode)."""
    text = json.dumps(
        sorted(handelbar.items()), ensure_ascii=False, separators=(",", ":"),
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _leer() -> dict[str, Any]:
    return {
        "kerzen_dev": 0, "kerzen_holdout": 0,
        "preis_median_usd": None, "umsatz_median_usd": None,
        "von": "", "bis": "",
    }


def kennzahlen(
    df: pd.DataFrame, stichtag: pd.Timestamp, ende: pd.Timestamp,
    fenster: int = FENSTER_KERZEN,
) -> dict[str, Any]:
    """Kerzen gesamt, Preis und Umsatz aus den letzten ``fenster`` Kerzen."""
    if df.empty:
        return _leer()
    df = df[df["ts"] < ende].reset_index(drop=True)
    if df.empty:
        return _leer()
    dev = df[df["ts"] < stichtag]
    holdout = df[df["ts"] >= stichtag]
    preis = None
    umsatz = None
    nahe = dev.tail(fenster)
    if not nahe.empty:
        preis = float(nahe["close"].median())
        tage = nahe.assign(
            tag=nahe["ts"].dt.date,
            umsatz=nahe["real_volume"].fillna(0.0) * nahe["close"],
        ).groupby("tag")["umsatz"].sum()
        if not tage.empty:
            umsatz = float(tage.median())
    return {
        "kerzen_dev": int(len(dev)),
        "kerzen_holdout": int(len(holdout)),
        "preis_median_usd": preis,
        "umsatz_median_usd": umsatz,
        "von": str(df["ts"].iloc[0])[:19],
        "bis": str(df["ts"].iloc[-1])[:19],
    }


def seite(symbol: str) -> str:
    """A oder B aus den ersten acht Hexziffern des SHA-256 über das Symbol."""
    wert = int(hashlib.sha256(symbol.encode("utf-8")).hexdigest()[:8], 16)
    return "A" if wert % 2 == 0 else "B"


def regeln_hash(regeln: dict[str, Any]) -> str:
    """SHA-256 der inhaltlichen Regeln ohne Herkunfts- und Aufrufpfade."""
    inhalt = {
        schluessel: wert for schluessel, wert in regeln.items()
        if schluessel not in ("daten", "handelbar_datei")
    }
    text = json.dumps(inhalt, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def pruefe_datei(
    symbol: str, df: pd.DataFrame, stichtag: pd.Timestamp, ende: pd.Timestamp,
    *, mindest_preis: float, mindest_umsatz: float,
    mindest_kerzen_dev: int, mindest_kerzen_holdout: int,
    handelbar: dict[str, int | None],
    fenster: int = FENSTER_KERZEN,
) -> dict[str, Any]:
    """Entscheidung je Symbol mit allen Kennzahlen und Gründen."""
    k = kennzahlen(df, stichtag, ende, fenster)
    gruende: list[dict[str, str]] = []

    def ablehnen(code: str, text: str) -> None:
        gruende.append({"code": code, "text": text})

    if symbol in AUSGESCHLOSSEN:
        ablehnen("ausgeschlossen", "verbrauchtes Fenster (Abschnitt 3)")
    if symbol not in handelbar:
        ablehnen("handelsliste", "nicht in der Handelsliste")
    elif handelbar[symbol] is not None and handelbar[symbol] != 4:
        ablehnen("trade_mode", f"trade_mode {handelbar[symbol]} statt 4")
    if k["kerzen_dev"] < mindest_kerzen_dev:
        ablehnen("kerzen_dev", f"zu wenige Kerzen vor dem Stichtag ({k['kerzen_dev']})")
    if k["kerzen_holdout"] < mindest_kerzen_holdout:
        ablehnen(
            "kerzen_holdout",
            f"zu wenige Kerzen im versiegelten Fenster ({k['kerzen_holdout']})",
        )
    if k["preis_median_usd"] is None or k["preis_median_usd"] < mindest_preis:
        ablehnen("kurs", f"Median-Kurs unter {mindest_preis:g} USD")
    if k["umsatz_median_usd"] is None or k["umsatz_median_usd"] < mindest_umsatz:
        ablehnen("umsatz", f"Median-Umsatz unter {mindest_umsatz:g} USD")
    return {
        "symbol": symbol,
        "aufgenommen": not gruende,
        "gruende": gruende,
        "seite": seite(symbol) if not gruende else None,
        **k,
    }


def baue_universum(
    ordner: Path, ausgabe: Path, *, klasse: str = "Nasdaq",
    handelbar: dict[str, int | None],
    handelbar_pfad: str,
    datenstand: dict[str, Any],
) -> dict[str, Any]:
    """Filtert die Reihen, teilt A/B und schreibt beide Berichte."""
    if not datenstand.get("frei"):
        raise SystemExit(
            "Datenstand nicht freigegeben: der Lauf braucht einen fertigen "
            "H1-Teil und einen freien Fortschritt."
        )
    if not handelbar:
        raise SystemExit(
            "Handelsliste fehlt: ohne trade_mode-Prüfung läuft der Filter nicht."
        )
    stichtag_ts = zeige_zeit(STICHTAG)
    ende_ts = zeige_zeit(ENDE)
    reihen = finde_reihen(ordner, klasse)

    eintraege: list[dict[str, Any]] = []
    for nummer, (symbol, pfad) in enumerate(reihen, start=1):
        try:
            df = lade_reihe(pfad)
            roh_hash = datei_hash(pfad)
        except (OSError, ValueError, pd.errors.ParserError) as fehler:
            eintraege.append({
                "symbol": symbol, "aufgenommen": False, "seite": None,
                "gruende": [{"code": "nicht_lesbar", "text": f"nicht lesbar: {fehler}"}],
                "datei_sha256": None, "reihen_sha256": None, **_leer(),
            })
            continue
        eintrag = pruefe_datei(
            symbol, df, stichtag_ts, ende_ts,
            mindest_preis=MINDEST_PREIS, mindest_umsatz=MINDEST_UMSATZ,
            mindest_kerzen_dev=MINDEST_KERZEN_DEV,
            mindest_kerzen_holdout=MINDEST_KERZEN_HOLDOUT,
            handelbar=handelbar, fenster=FENSTER_KERZEN,
        )
        eintrag["datei_sha256"] = roh_hash
        eintrag["reihen_sha256"] = reihen_hash(df)
        eintraege.append(eintrag)
        if nummer % 500 == 0:
            print(f"{nummer} von {len(reihen)} Reihen geprüft …", flush=True)

    daten_hash = hashlib.sha256()
    for eintrag in eintraege:
        datei_digest = eintrag.get("datei_sha256")
        inhalt_digest = eintrag.get("reihen_sha256")
        daten_hash.update(
            f"{eintrag['symbol']}\t{datei_digest or 'nicht lesbar'}\t"
            f"{inhalt_digest or 'nicht lesbar'}\n".encode()
        )
    daten_hash_text = daten_hash.hexdigest()
    symbolliste_hash = handelsliste_hash(handelbar)

    aufgenommen = [e for e in eintraege if e["aufgenommen"]]
    zaehler: dict[str, int] = {}
    for eintrag in eintraege:
        for grund in eintrag["gruende"]:
            zaehler[grund["code"]] = zaehler.get(grund["code"], 0) + 1

    regeln = {
        "daten": str(ordner),
        "klasse": klasse,
        "stichtag": STICHTAG,
        "ende": ENDE,
        "mindest_preis_usd": MINDEST_PREIS,
        "mindest_umsatz_usd": MINDEST_UMSATZ,
        "mindest_kerzen_dev": MINDEST_KERZEN_DEV,
        "mindest_kerzen_holdout": MINDEST_KERZEN_HOLDOUT,
        "fenster_kerzen": FENSTER_KERZEN,
        "preis": "Median des Schlusskurses der letzten Fensterkerzen vor dem Stichtag",
        "umsatz": (
            "real_volume * close, Summe je UTC-Tag im Fenster, Median über "
            "die Fenstertage"
        ),
        "teilung": "sha256(symbol), erste 8 Hexziffern, gerade = A, ungerade = B",
        "ausgeschlossen": sorted(AUSGESCHLOSSEN),
        "handelbar_datei": handelbar_pfad,
    }
    kandidaten = [
        {
            "symbol": e["symbol"],
            "kerzen_dev": e["kerzen_dev"],
            "kerzen_holdout": e["kerzen_holdout"],
            "preis_median_usd": round(e["preis_median_usd"], 2),
            "umsatz_median_usd": round(e["umsatz_median_usd"]),
        }
        for e in aufgenommen if e["seite"] == "A"
    ]
    kandidaten_text = json.dumps(
        kandidaten, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    )
    kandidaten_hash = hashlib.sha256(kandidaten_text.encode("utf-8")).hexdigest()
    stand = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    bericht = {
        "schema": "stufe1-universum.v1",
        "stand": stand,
        "regeln": regeln,
        "datenstand": datenstand,
        "daten_hash": daten_hash_text,
        "symbolliste_sha256": symbolliste_hash,
        "regeln_hash": regeln_hash(regeln),
        "kandidaten_a_sha256": kandidaten_hash,
        "zusammenfassung": {
            "reihen": len(reihen),
            "aufgenommen": len(aufgenommen),
            "a": sum(1 for e in aufgenommen if e["seite"] == "A"),
            "b": sum(1 for e in aufgenommen if e["seite"] == "B"),
            "abgelehnt": len(reihen) - len(aufgenommen),
            "gruende": dict(sorted(zaehler.items())),
        },
        "symbole": eintraege,
    }

    ausgabe.mkdir(parents=True, exist_ok=True)
    universum_pfad = ausgabe / "universum.json"
    kandidaten_pfad = ausgabe / "kandidaten-A.json"
    kandidaten_bericht = {
        "schema": "stufe1-kandidaten.v1",
        "phase": "universum",
        "stand": stand,
        "regeln_hash": bericht["regeln_hash"],
        "daten_hash": daten_hash_text,
        "symbolliste_sha256": symbolliste_hash,
        "kandidaten_sha256": kandidaten_hash,
        "hinweis": (
            "Nur die Symbole der Seite A. Die Paarliste mit Strategie und "
            "Parameter schreibt die nächste Stufe als paare-A.json, nachdem der "
            "Walk-Forward im Entwicklungsteil lief."
        ),
        "kandidaten": kandidaten,
    }
    universum_pfad.write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    kandidaten_pfad.write_text(
        json.dumps(kandidaten_bericht, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    z = bericht["zusammenfassung"]
    print(
        f"Fertig: {z['reihen']} Reihen · aufgenommen {z['aufgenommen']} "
        f"(A {z['a']}, B {z['b']}) · abgelehnt {z['abgelehnt']}"
    )
    for code, anzahl in z["gruende"].items():
        print(f"  {code}: {anzahl}")
    print(f"Geschrieben: {universum_pfad} und {kandidaten_pfad}")
    return bericht


def lade_handelbar(pfad: Path) -> dict[str, int | None]:
    """Liest eine Liste, eine Zuordnung oder ``symbols.json`` aus Stufe 1."""
    try:
        roh = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"Handelsliste nicht lesbar: {pfad}: {fehler}") from fehler
    werte: dict[str, int | None]
    if isinstance(roh, dict) and isinstance(roh.get("symbole"), list):
        werte = {}
        for eintrag in roh["symbole"]:
            name = eintrag.get("name") if isinstance(eintrag, dict) else None
            wert = eintrag.get("trade_mode") if isinstance(eintrag, dict) else None
            if not isinstance(name, str) or not name.strip():
                raise SystemExit(f"{pfad}: Eintrag ohne gültigen Symbolnamen")
            if not isinstance(wert, int) or isinstance(wert, bool):
                raise SystemExit(f"{pfad}: trade_mode fehlt oder ist keine Zahl: {name}")
            werte[str(name)] = wert
    elif isinstance(roh, list):
        werte = {}
        for symbol in roh:
            if not isinstance(symbol, str) or not symbol.strip():
                raise SystemExit(f"{pfad}: kein gültiger Symbolname: {symbol!r}")
            werte[symbol] = None
    elif isinstance(roh, dict):
        werte = {}
        for symbol, wert in roh.items():
            if not symbol.strip():
                raise SystemExit(f"{pfad}: leerer Symbolname")
            werte[symbol] = wert
    else:
        raise SystemExit(f"{pfad}: erwartet eine Liste, eine Zuordnung oder symbols.json")
    if not werte:
        raise SystemExit(f"{pfad}: die Handelsliste ist leer")
    for name, wert in werte.items():
        if wert is not None and (not isinstance(wert, int) or isinstance(wert, bool)):
            raise SystemExit(f"{pfad}: trade_mode für {name} ist keine Zahl: {wert!r}")
    return werte


def finde_lauf_ordner(daten: Path) -> Path:
    """Der Ordner des Abrufs: der nächste Vorfahr mit ``progress.json``."""
    basis = daten.resolve()
    for ordner in (basis, *basis.parents):
        if (ordner / "progress.json").is_file():
            return ordner
    raise SystemExit(
        f"Kein Fortschritt über {daten} gefunden. Der Datenstand ist unbekannt; "
        "der Filter startet nicht."
    )


def _zahl(wert: Any) -> int:
    """Zählerwert als int; alles andere gilt als 0."""
    return wert if isinstance(wert, int) and not isinstance(wert, bool) else 0


def pruefe_datenstand(lauf_ordner: Path) -> dict[str, Any]:
    """Gibt den Lauf frei, wenn der H1-Teil des Abrufs fertig ist.

    Der H1-Teil gilt als fertig, wenn ``h1_fertig >= h1_gesamt`` ist und die
    Phase ``m1`` oder ``fertig`` lautet. Ein Überhang über ``h1_gesamt``
    blockiert nicht; der Zählerstand meldet den H1-Teil dann als abgeschlossen.
    Fehlgeschlagene Symbole haben keine H1-Reihe und laufen nicht in den Filter.
    In der Phase ``h1`` schreibt der Abruf noch, oder er ist abgebrochen und
    unvollständig. Beides sperrt den Filter.
    """
    fortschritt = lauf_ordner / "progress.json"
    if not fortschritt.is_file():
        raise SystemExit(
            f"Fortschritt fehlt: {fortschritt}. Der Datenstand ist unbekannt; "
            "der Filter startet nicht."
        )
    try:
        zustand = json.loads(fortschritt.read_text(encoding="utf-8"))
    except (OSError, ValueError) as fehler:
        raise SystemExit(f"Fortschritt nicht lesbar: {fortschritt}: {fehler}") from fehler
    if not isinstance(zustand, dict):
        raise SystemExit(f"Fortschritt nicht lesbar: {fortschritt}")
    zaehler = zustand.get("zaehler") or {}
    if not isinstance(zaehler, dict):
        zaehler = {}
    h1_fertig = _zahl(zaehler.get("h1_fertig"))
    h1_gesamt = _zahl(zaehler.get("h1_gesamt"))
    phase = zustand.get("phase")
    status = zustand.get("status")
    komplett = h1_gesamt > 0 and h1_fertig >= h1_gesamt
    if not komplett or phase not in ("m1", "fertig"):
        raise SystemExit(
            "Der Stufe-1-Abruf ist nicht fertig "
            f"(Status {status}, Phase {phase}, H1 {h1_fertig}/{h1_gesamt}). "
            "Der Filter läuft erst, wenn der H1-Teil steht."
        )
    return {
        "frei": True,
        "lauf_ordner": str(lauf_ordner),
        "status": status,
        "phase": phase,
        "h1_fertig": h1_fertig,
        "h1_gesamt": h1_gesamt,
        "aktualisiert_utc": zustand.get("aktualisiert_utc"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daten", default="daten/stufe1/prepared/h1")
    parser.add_argument("--klasse", default="Nasdaq")
    parser.add_argument("--ausgabe", default="artifacts/stufe1-pruefung")
    parser.add_argument(
        "--handelbar", required=True,
        help="Pflicht: JSON mit Liste, Zuordnung oder symbols.json aus Stufe 1",
    )
    args = parser.parse_args()

    lauf_ordner = finde_lauf_ordner(Path(args.daten))
    datenstand = pruefe_datenstand(lauf_ordner)
    pfad = Path(args.handelbar)
    if not pfad.is_file():
        raise SystemExit(f"Handelsliste nicht gefunden: {pfad}")
    handelbar = lade_handelbar(pfad)

    baue_universum(
        Path(args.daten), Path(args.ausgabe), klasse=args.klasse,
        handelbar=handelbar, handelbar_pfad=str(pfad), datenstand=datenstand,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
