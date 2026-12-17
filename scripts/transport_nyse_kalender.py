#!/usr/bin/env python3
"""Gleicht den US500-Frühschlusskalender mit der offiziellen NYSE-Seite ab.

Der Abgleich ruft die NYSE-Seite zu Handelszeiten und Feiertagen ab, liest
Feiertage aus der Tabelle und Frühschlüsse aus den Absätzen „Each market will
close early“ und vergleicht die Termine ab einem Stichtag mit
``[export.fruehschluss.US500]``. Die Konfiguration wird nicht verändert.
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parent))
import transport_client as client  # noqa: E402

URL = "https://www.nyse.com/markets/hours-calendars"
MAX_SEITE_BYTES = 2_000_000
MONATE = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11,
    "December": 12,
}
_MONAT_RE = "(?:" + "|".join(MONATE) + ")"
_TABELLEN_DATUM = re.compile(
    rf"(?P<monat>{_MONAT_RE})\s+(?P<tag>[12]\d|3[01]|[1-9])(?!\d)"
)
_PARA_DATUM = re.compile(
    rf"(?:(?P<monat>{_MONAT_RE})\s+)?(?P<tag>[12]\d|3[01]|[1-9]),\s*(?P<jahr>20\d\d)"
)


class KalenderFehler(Exception):
    """NYSE-Seite oder Kalender konnte nicht geprüft werden."""


class _SeitenParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.tables: list[list[list[str]]] = []
        self.paras: list[str] = []
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self._para: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("th", "td") and self._row is not None:
            self._cell = []
        elif tag == "p":
            self._para = []
        elif tag == "sup":
            if self._cell is not None:
                self._cell.append(" ")
            elif self._para is not None:
                self._para.append(" ")
        elif tag == "br":
            if self._cell is not None:
                self._cell.append(" ")
            elif self._para is not None:
                self._para.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            if self.skip:
                self.skip -= 1
            return
        if self.skip:
            return
        if tag in ("th", "td") and self._cell is not None:
            if self._row is not None:
                self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._table is not None and self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.tables.append(self._table)
            self._table = None
        elif tag == "p" and self._para is not None:
            text = " ".join("".join(self._para).split())
            if text:
                self.paras.append(text)
            self._para = None

    def handle_data(self, data: str) -> None:
        if self.skip:
            return
        if self._cell is not None:
            self._cell.append(data)
        elif self._para is not None:
            self._para.append(data)


def _datum_aus_zelle(text: str, jahr: int) -> date | None:
    treffer = _TABELLEN_DATUM.search(text)
    if treffer is None:
        return None
    try:
        return date(jahr, MONATE[treffer.group("monat")], int(treffer.group("tag")))
    except ValueError as exc:
        raise KalenderFehler(f"Ungültiges Datum in NYSE-Tabelle: {text!r}") from exc


def parse_nyse_seite(html: str) -> dict[date, set[str]]:
    parser = _SeitenParser()
    parser.feed(html)
    parser.close()

    termine: dict[date, set[str]] = {}
    tabellen_gefunden = False
    for tabelle in parser.tables:
        header_index: int | None = None
        spalten: dict[int, int] = {}
        for index, zeile in enumerate(tabelle):
            jahre = {
                spalte: int(zelle.strip())
                for spalte, zelle in enumerate(zeile)
                if re.fullmatch(r"20\d\d", zelle.strip())
            }
            if len(jahre) >= 2:
                header_index = index
                spalten = jahre
                break
        if header_index is None:
            continue
        tabellen_gefunden = True
        for zeile in tabelle[header_index + 1:]:
            for spalte, jahr in spalten.items():
                if spalte >= len(zeile):
                    continue
                datum = _datum_aus_zelle(zeile[spalte], jahr)
                if datum is not None:
                    termine.setdefault(datum, set()).add("feiertag")
    if not tabellen_gefunden:
        raise KalenderFehler("Keine NYSE-Jahrestabelle auf der Seite erkannt.")
    if not any("feiertag" in arten for arten in termine.values()):
        raise KalenderFehler("Keine Feiertage in der NYSE-Tabelle erkannt.")

    frueh_gefunden = False
    for absatz in parser.paras:
        if "close early" not in absatz.lower():
            continue
        letzter_monat: int | None = None
        anzahl = 0
        for treffer in _PARA_DATUM.finditer(absatz):
            monat = treffer.group("monat")
            if monat:
                letzter_monat = MONATE[monat]
            if letzter_monat is None:
                continue
            try:
                datum = date(int(treffer.group("jahr")), letzter_monat,
                             int(treffer.group("tag")))
            except ValueError as exc:
                raise KalenderFehler(
                    f"Ungültiges Frühschluss-Datum auf der NYSE-Seite: {treffer.group(0)!r}"
                ) from exc
            termine.setdefault(datum, set()).add("fruehschluss")
            anzahl += 1
        if anzahl:
            frueh_gefunden = True
    if not frueh_gefunden:
        raise KalenderFehler("Keine Frühschluss-Termine auf der NYSE-Seite erkannt.")
    return termine


def hole_seite(url: str = URL, timeout: float = 20.0) -> str:
    geparst = urlparse(url)
    if geparst.scheme != "https" or geparst.hostname not in {"www.nyse.com", "nyse.com"}:
        raise KalenderFehler("NYSE-Abgleich ruft nur die offizielle HTTPS-Seite ab.")
    anfrage = Request(  # noqa: S310 - feste NYSE-URL
        url, headers={"User-Agent": "orakel-transport-kalender/1"}
    )
    opener = build_opener(HTTPRedirectHandler)
    try:
        with opener.open(anfrage, timeout=timeout) as antwort:  # noqa: S310 - feste NYSE-URL
            ziel = urlparse(antwort.geturl())
            if ziel.scheme != "https" or ziel.hostname not in {"www.nyse.com", "nyse.com"}:
                raise KalenderFehler("NYSE-Seite leitete auf ein anderes Ziel um.")
            roh = antwort.read(MAX_SEITE_BYTES + 1)
    except KalenderFehler:
        raise
    except (OSError, ValueError) as exc:
        raise KalenderFehler(f"NYSE-Seite nicht abrufbar: {exc}") from exc
    if len(roh) > MAX_SEITE_BYTES:
        raise KalenderFehler("NYSE-Seite ist grösser als erwartet.")
    try:
        return roh.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise KalenderFehler("NYSE-Seite ist nicht UTF-8.") from exc


def _kalender_daten(kalender: Mapping[str, Any]) -> set[date]:
    daten: set[date] = set()
    for schluessel in kalender:
        try:
            daten.add(date.fromisoformat(str(schluessel)))
        except ValueError as exc:
            raise KalenderFehler(
                f"Ungültiges Kalenderdatum in der Konfiguration: {schluessel!r}"
            ) from exc
    return daten


def vergleiche_kalender(offiziell: Mapping[date, set[str]],
                        kalender: Mapping[str, Any], ab_datum: date) -> dict[str, Any]:
    offiziell_ab = {tag for tag in offiziell if tag >= ab_datum}
    konfiguriert_ab = {tag for tag in _kalender_daten(kalender) if tag >= ab_datum}
    return {
        "ab_datum": ab_datum.isoformat(),
        "geprueft": len(offiziell_ab),
        "fehlend": [tag.isoformat() for tag in sorted(offiziell_ab - konfiguriert_ab)],
        "zusaetzlich": [tag.isoformat() for tag in sorted(konfiguriert_ab - offiziell_ab)],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Pfad zur TOML-Konfiguration")
    parser.add_argument("--symbol", default="US500", help="Symbol im Frühschluss-Kalender")
    parser.add_argument("--ab-datum", default=None, metavar="YYYY-MM-DD",
                        help="Stichtag; frühere Termine werden nicht verglichen")
    args = parser.parse_args(argv)

    ab_datum: date | None = None
    if args.ab_datum is not None:
        try:
            ab_datum = datetime.strptime(args.ab_datum, "%Y-%m-%d").date()
        except ValueError:
            print("FEHLER --ab-datum muss ein gültiges Datum im Format YYYY-MM-DD sein.",
                  file=sys.stderr)
            return 2
        if ab_datum.isoformat() != args.ab_datum:
            print("FEHLER --ab-datum muss im Format YYYY-MM-DD mit führenden Nullen sein.",
                  file=sys.stderr)
            return 2

    try:
        cfg = client.load_config(args.config)
        symbol = args.symbol.strip().upper()
        kalender = cfg.export.fruehschluss.get(symbol)
        if not kalender:
            raise KalenderFehler(f"Kein Kalender [export.fruehschluss.{symbol}] in der Konfiguration.")
        if ab_datum is None:
            ab_datum = datetime.now(timezone.utc).astimezone(client._zone(cfg)).date()
        offiziell = parse_nyse_seite(hole_seite())
        ergebnis = vergleiche_kalender(offiziell, kalender, ab_datum)
    except client.KonfigurationsFehler as exc:
        print(f"FEHLER {exc.text}", file=sys.stderr)
        return 2
    except KalenderFehler as exc:
        print(f"FEHLER {exc}", file=sys.stderr)
        return 2

    if ergebnis["fehlend"]:
        print("FEHLEND im Kalender: " + ", ".join(ergebnis["fehlend"]))
    if ergebnis["zusaetzlich"]:
        print("ZUSÄTZLICH im Kalender (nicht auf der NYSE-Seite): "
              + ", ".join(ergebnis["zusaetzlich"]))
    if ergebnis["fehlend"] or ergebnis["zusaetzlich"]:
        print("Abgleich unvollständig; Kalender manuell pflegen und erneut prüfen.")
        return 1
    print(f"NYSE-Kalender OK: {ergebnis['geprueft']} offizielle Termine ab "
          f"{ergebnis['ab_datum']} im Kalender [export.fruehschluss.{symbol}].")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
